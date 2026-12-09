import re
import uuid
from typing import Any

VAGUE = {
    "modern": ("Design expectations are subjective.", "Define the desired visual style and reference examples.", "May significantly change design scope.", "CRITICAL"),
    "simple": ("The level of simplicity is subjective.", "Specify which workflows and features should be simplified.", "May affect scope and implementation.", "IMPORTANT"),
    "professional": ("Professional visual quality is not measurable.", "Provide visual references and acceptance criteria.", "May affect design cost.", "IMPORTANT"),
    "user-friendly": ("Usability is not concretely defined.", "Identify target users and usability acceptance criteria.", "May require additional UX work.", "IMPORTANT"),
    "fast": ("Performance targets are unspecified.", "Specify response or load-time targets.", "May require architecture and infrastructure work.", "CRITICAL"),
    "quickly": ("No measurable delivery target is given.", "Provide an exact deadline and milestone needs.", "May affect cost and delivery planning.", "CRITICAL"),
    "asap": ("ASAP is not an exact deadline.", "Provide a calendar date or expected delivery window.", "May affect scheduling and scope.", "CRITICAL"),
    "secure": ("Security requirements are unspecified.", "Specify authentication, data protection and compliance needs.", "May change architecture and testing scope.", "CRITICAL"),
    "advanced": ("Advanced functionality is undefined.", "Define the specific advanced capabilities.", "May significantly increase scope.", "CRITICAL"),
    "attractive": ("Visual appeal is subjective.", "Provide reference designs and a visual direction.", "May affect design effort.", "IMPORTANT"),
    "scalable": ("Scale targets are unspecified.", "Provide expected users, traffic and growth targets.", "May require infrastructure planning.", "CRITICAL"),
}


def _uid(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def validate_evidence(request: str, item: dict[str, Any]) -> dict[str, Any]:
    status = item.get("status", "").lower()
    evidence = item.get("evidence", "").strip()
    if status == "missing":
        item["evidence"] = ""
        item["explanation"] = item.get("explanation") or "This decision is absent from the source request."
        return item
    if not evidence or evidence.lower() not in request.lower():
        item["status"] = "missing"
        item["evidence"] = ""
        item["explanation"] = "The source evidence was unavailable or unsupported; classification is unresolved."
        return item
    # Quantitative and implementation details must appear in the evidence and source text.
    text = item.get("text", "").lower()
    if re.search(r"\b(one|two|three|four|five|six|seven|eight|nine|ten|\d+)[ -]?page", text):
        if not re.search(r"\b(one|two|three|four|five|six|seven|eight|nine|ten|\d+)[ -]?page", evidence.lower()):
            item["status"] = "missing"
            item["evidence"] = ""
            item["explanation"] = "The stated page count is not supported by the original request."
    return item


def analyze(request: str, title: str = "", category: str = "") -> dict[str, Any]:
    text = request.strip()
    lower = text.lower()
    requirements: list[dict[str, Any]] = []

    # Conservative extraction: only phrases actually present become confirmed or unclear.
    patterns = [
        ("website", "deliverable", "confirmed"),
        ("application", "deliverable", "confirmed"),
        ("system", "deliverable", "confirmed"),
        ("login", "feature", "confirmed"),
        ("payment", "feature", "confirmed"),
        ("admin dashboard", "feature", "confirmed"),
        ("restaurant listings", "feature", "confirmed"),
        ("ordering", "feature", "confirmed"),
        ("projects", "content", "confirmed"),
        ("contact details", "content", "confirmed"),
        ("students", "functional", "confirmed"),
        ("faculty", "functional", "confirmed"),
    ]
    for phrase, req_category, status in patterns:
        if phrase in lower:
            requirements.append({
                "id": _uid("req"),
                "text": f"{phrase.title()} is part of the requested solution",
                "category": req_category,
                "status": status,
                "evidence": phrase,
                "explanation": "Explicitly mentioned in the original request.",
                "confidence": 0.96,
            })

    ambiguities = []
    missing = []
    for phrase, (why, needed, impact, severity) in VAGUE.items():
        if phrase in lower:
            ambiguities.append({
                "id": _uid("amb"),
                "phrase": phrase,
                "why": why,
                "needed": needed,
                "impact": impact,
                "question": f"What do you mean by '{phrase}'?",
                "severity": severity,
            })
            requirements.append({
                "id": _uid("req"),
                "text": f"{phrase.title()} design or quality requirement",
                "category": "non-functional",
                "status": "unclear",
                "evidence": phrase,
                "explanation": "Mentioned, but its meaning is not measurable.",
                "confidence": 0.88,
            })

    missing_specs = []
    if any(w in lower for w in ("website", "application", "system", "solution")):
        missing_specs += ["Number of pages or screens", "Target users or audience", "Exact delivery deadline", "Content provider and responsibilities"]
    if "payment" in lower:
        missing_specs += ["Payment provider", "Supported currencies"]
    if "admin dashboard" in lower:
        missing_specs += ["Admin dashboard functionality", "User roles and permissions"]
    if "asap" in lower:
        missing_specs = [m for m in missing_specs if m != "Exact delivery deadline"]
        missing_specs.append("Exact delivery deadline")
    if "delivery" in lower:
        missing_specs.append("Delivery tracking")

    seen = set()
    for spec in missing_specs:
        if spec not in seen:
            seen.add(spec)
            missing.append(spec)
            requirements.append({
                "id": _uid("req"),
                "text": spec,
                "category": "missing decision",
                "status": "missing",
                "evidence": "",
                "explanation": "Not addressed in the original request.",
                "confidence": 0.80,
            })

    requirements = [validate_evidence(text, item) for item in requirements]

    dependencies = []
    if "payment" in lower:
        dependencies.append({
            "id": _uid("dep"),
            "decision": "Which payment provider should be supported?",
            "affected": "Checkout, security, fees and refund handling",
            "reason": "Provider choice determines integrations and supported payment flows.",
            "question": "Which payment provider should be used?",
            "impact": "HIGH",
        })
    if "login" in lower or "students" in lower or "faculty" in lower:
        dependencies.append({
            "id": _uid("dep"),
            "decision": "What authentication and account rules are required?",
            "affected": "Profiles, permissions and account management",
            "reason": "Identity features affect access control and user workflows.",
            "question": "Who can access the system and what permissions should each role have?",
            "impact": "HIGH",
        })

    questions = []
    priorities = ["High", "Medium", "Low"]
    for index, spec in enumerate(missing[:8]):
        questions.append({
            "id": _uid("q"),
            "text": f"What should be decided about: {spec.lower()}?",
            "related": spec,
            "priority": priorities[index % 3],
            "reason": "This information is needed before implementation.",
            "answered": False,
        })
    for amb in ambiguities[:4]:
        questions.append({
            "id": _uid("q"),
            "text": amb["question"],
            "related": amb["phrase"],
            "priority": "High" if amb["severity"] == "CRITICAL" else "Medium",
            "reason": amb["why"],
            "answered": False,
        })

    confirmed = [r for r in requirements if r["status"] == "confirmed"]
    unclear = [r for r in requirements if r["status"] == "unclear"]
    unresolved = [r for r in requirements if r["status"] == "missing"]
    generated_title = title.strip() or "Untitled Project Brief"
    brief_sections = {
        "Project title": generated_title,
        "Project overview": text,
        "Project objectives": "To be confirmed",
        "Confirmed deliverables": "\n".join(r["text"] for r in confirmed if r["category"] == "deliverable") or "To be confirmed",
        "Confirmed functional requirements": "\n".join(r["text"] for r in confirmed if r["category"] in ("feature", "functional")) or "To be confirmed",
        "Confirmed constraints": "To be confirmed",
        "Unclear requirements": "\n".join(r["text"] for r in unclear) or "To be confirmed",
        "Missing decisions": "\n".join(r["text"] for r in unresolved) or "To be confirmed",
        "Project responsibilities": "To be confirmed",
        "Timeline": "To be confirmed",
        "Definition of done": "To be confirmed",
        "Outstanding questions": "\n".join(f"- {q['text']}" for q in questions) or "To be confirmed",
    }

    return {
        "title": generated_title,
        "category": category,
        "mode": "DEMONSTRATION" if not __import__("os").getenv("GEMINI_API_KEY") else "AI",
        "original_request": text,
        "requirements": requirements,
        "ambiguities": ambiguities,
        "dependencies": dependencies,
        "questions": questions,
        "brief": brief_sections,
        "summary": {
            "confirmed": len(confirmed),
            "unclear": len(unclear),
            "missing": len(unresolved),
            "critical": sum(1 for a in ambiguities if a["severity"] == "CRITICAL"),
        },
    }
