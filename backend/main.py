import json
import os
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from fastapi.responses import Response

from database import Base, engine, get_db
from models import Brief, Requirement, Ambiguity, Dependency, Question, Decision, BriefVersion
from engine import analyze

Base.metadata.create_all(bind=engine)
app = FastAPI(title="BriefReady API", version="1.0.0")
origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


class AnalyzeRequest(BaseModel):
    request: str = Field(min_length=10, max_length=10000)
    title: str = Field(default="", max_length=200)
    category: str = Field(default="", max_length=100)


class BriefUpdate(BaseModel):
    edited_brief: str
    title: str | None = None
    status: str | None = None


class DecisionRequest(BaseModel):
    requirement_id: str
    selected: str = Field(min_length=1, max_length=500)


class CompareRequest(BaseModel):
    updated_request: str = Field(min_length=10, max_length=10000)


def create_persisted_brief(db: Session, payload: dict) -> Brief:
    brief = Brief(
        title=payload["title"],
        category=payload["category"],
        original_request=payload["original_request"],
        generated_brief=json.dumps(payload["brief"]),
        edited_brief=json.dumps(payload["brief"]),
    )
    db.add(brief)
    db.flush()
    for item in payload["requirements"]:
        db.add(Requirement(brief_id=brief.id, uid=item["id"], text=item["text"], category=item["category"],
                           status=item["status"], evidence=item["evidence"], explanation=item["explanation"],
                           confidence=int(item["confidence"] * 100)))
    for item in payload["ambiguities"]:
        db.add(Ambiguity(brief_id=brief.id, phrase=item["phrase"], why=item["why"], needed=item["needed"],
                         impact=item["impact"], question=item["question"], severity=item["severity"]))
    for item in payload["dependencies"]:
        db.add(Dependency(brief_id=brief.id, decision=item["decision"], affected=item["affected"],
                          reason=item["reason"], question=item["question"], impact=item["impact"]))
    for item in payload["questions"]:
        db.add(Question(brief_id=brief.id, text=item["text"], related=item["related"], priority=item["priority"],
                        reason=item["reason"], answered=1 if item["answered"] else 0))
    db.commit()
    db.refresh(brief)
    return brief


def brief_response(db: Brief, dbs: Session) -> dict:
    return {
        "id": db.id,
        "title": db.title,
        "category": db.category,
        "status": db.status,
        "original_request": db.original_request,
        "generated_brief": json.loads(db.generated_brief),
        "edited_brief": json.loads(db.edited_brief),
        "created_at": db.created_at.isoformat(),
        "updated_at": db.updated_at.isoformat(),
        "requirements": [{
            "id": r.uid, "text": r.text, "category": r.category, "status": r.status,
            "evidence": r.evidence, "explanation": r.explanation, "confidence": r.confidence / 100
        } for r in db.requirements],
        "ambiguities": [{
            "id": str(a.id), "phrase": a.phrase, "why": a.why, "needed": a.needed,
            "impact": a.impact, "question": a.question, "severity": a.severity
        } for a in db.ambiguities],
        "dependencies": [{
            "id": str(d.id), "decision": d.decision, "affected": d.affected,
            "reason": d.reason, "question": d.question, "impact": d.impact
        } for d in db.dependencies],
        "questions": [{
            "id": str(q.id), "text": q.text, "related": q.related, "priority": q.priority,
            "reason": q.reason, "answered": bool(q.answered)
        } for q in db.questions],
        "decisions": [{"id": d.id, "requirement_id": d.requirement_id, "selected": d.selected,
                       "source": d.source, "created_at": d.created_at.isoformat()} for d in db.decisions],
        "versions": [{"id": v.id, "content": json.loads(v.content), "note": v.note,
                      "created_at": v.created_at.isoformat()} for v in db.versions],
    }


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(__import__("sqlalchemy").text("SELECT 1"))
    return {"status": "healthy", "database": "connected", "demo_mode_available": True}


@app.post("/api/analyze")
def api_analyze(payload: AnalyzeRequest, db: Session = Depends(get_db)):
    analysis = analyze(payload.request, payload.title, payload.category)
    brief = create_persisted_brief(db, analysis)
    return {"brief": brief_response(brief, db), "mode": analysis["mode"], "summary": analysis["summary"]}


@app.get("/api/briefs")
def list_briefs(search: str = "", status: str = "", db: Session = Depends(get_db)):
    query = db.query(Brief)
    if search:
        query = query.filter(Brief.title.ilike(f"%{search}%"))
    if status:
        query = query.filter(Brief.status == status)
    briefs = query.order_by(Brief.updated_at.desc()).all()
    return [brief_response(b, db) for b in briefs]


@app.get("/api/briefs/{brief_id}")
def get_brief(brief_id: int, db: Session = Depends(get_db)):
    brief = db.get(Brief, brief_id)
    if not brief:
        raise HTTPException(404, "Brief not found")
    return brief_response(brief, db)


@app.put("/api/briefs/{brief_id}")
def update_brief(brief_id: int, payload: BriefUpdate, db: Session = Depends(get_db)):
    brief = db.get(Brief, brief_id)
    if not brief:
        raise HTTPException(404, "Brief not found")
    try:
        json.loads(payload.edited_brief)
    except json.JSONDecodeError:
        raise HTTPException(422, "Edited brief must be a JSON object")
    db.add(BriefVersion(brief_id=brief.id, content=payload.edited_brief, note="Manual edit"))
    brief.edited_brief = payload.edited_brief
    if payload.title:
        brief.title = payload.title
    if payload.status:
        brief.status = payload.status
    db.commit()
    db.refresh(brief)
    return brief_response(brief, db)


@app.delete("/api/briefs/{brief_id}")
def delete_brief(brief_id: int, db: Session = Depends(get_db)):
    brief = db.get(Brief, brief_id)
    if not brief:
        raise HTTPException(404, "Brief not found")
    db.delete(brief)
    db.commit()
    return {"deleted": True}


@app.post("/api/briefs/{brief_id}/decisions")
def add_decision(brief_id: int, payload: DecisionRequest, db: Session = Depends(get_db)):
    brief = db.get(Brief, brief_id)
    if not brief:
        raise HTTPException(404, "Brief not found")
    decision = Decision(brief_id=brief.id, requirement_id=payload.requirement_id,
                        selected=payload.selected, source="User-provided clarification")
    db.add(decision)
    db.commit()
    db.refresh(decision)
    return {"id": decision.id, "requirement_id": decision.requirement_id, "selected": decision.selected,
            "source": decision.source}


@app.post("/api/briefs/{brief_id}/compare")
def compare_request(brief_id: int, payload: CompareRequest, db: Session = Depends(get_db)):
    brief = db.get(Brief, brief_id)
    if not brief:
        raise HTTPException(404, "Brief not found")
    updated = analyze(payload.updated_request)
    original_words = set(brief.original_request.lower().split())
    updated_words = set(payload.updated_request.lower().split())
    return {
        "original_request": brief.original_request,
        "updated_request": payload.updated_request,
        "new_words": sorted(updated_words - original_words)[:20],
        "removed_words": sorted(original_words - updated_words)[:20],
        "new_requirements": [r["text"] for r in updated["requirements"] if r["status"] == "confirmed"],
        "remaining_uncertainties": [r["text"] for r in updated["requirements"] if r["status"] != "confirmed"],
        "potential_scope_expansion": len(updated_words - original_words) > 5,
    }


@app.post("/api/briefs/{brief_id}/export")
def export_brief(brief_id: int, format: str = "markdown", db: Session = Depends(get_db)):
    brief = db.get(Brief, brief_id)
    if not brief:
        raise HTTPException(404, "Brief not found")
    sections = json.loads(brief.edited_brief)
    lines = [f"# {brief.title}", "", "## Disclaimer", "AI-generated analysis is a draft. Review all requirements and confirm unresolved decisions before beginning development.", ""]
    for key, value in sections.items():
        lines += [f"## {key}", str(value), ""]
    lines += ["## Evidence and source", brief.original_request, ""]
    if format.lower() == "pdf":
        import io
        output = io.BytesIO()
        p = canvas.Canvas(output, pagesize=A4)
        y = 800
        for line in "\n".join(lines).split("\n"):
            p.drawString(40, y, line[:95])
            y -= 14
            if y < 40:
                p.showPage(); y = 800
        p.save()
        return Response(output.getvalue(), media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="brief-{brief.id}.pdf"'})
    return Response("\n".join(lines), media_type="text/markdown",
                    headers={"Content-Disposition": f'attachment; filename="brief-{brief.id}.md"'})
