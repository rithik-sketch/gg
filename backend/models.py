from datetime import datetime
from sqlalchemy import Column, DateTime, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship
from database import Base


class Brief(Base):
    __tablename__ = "briefs"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    category = Column(String(100), default="")
    original_request = Column(Text, nullable=False)
    generated_brief = Column(Text, nullable=False)
    edited_brief = Column(Text, nullable=False)
    status = Column(String(30), default="Draft")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    requirements = relationship("Requirement", back_populates="brief", cascade="all, delete-orphan")
    ambiguities = relationship("Ambiguity", back_populates="brief", cascade="all, delete-orphan")
    dependencies = relationship("Dependency", back_populates="brief", cascade="all, delete-orphan")
    questions = relationship("Question", back_populates="brief", cascade="all, delete-orphan")
    decisions = relationship("Decision", back_populates="brief", cascade="all, delete-orphan")
    versions = relationship("BriefVersion", back_populates="brief", cascade="all, delete-orphan")


class Requirement(Base):
    __tablename__ = "requirements"
    id = Column(Integer, primary_key=True)
    brief_id = Column(Integer, ForeignKey("briefs.id", ondelete="CASCADE"))
    uid = Column(String(100), nullable=False)
    text = Column(Text, nullable=False)
    category = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False)
    evidence = Column(Text, default="")
    explanation = Column(Text, default="")
    confidence = Column(Integer, default=0)
    brief = relationship("Brief", back_populates="requirements")


class Ambiguity(Base):
    __tablename__ = "ambiguities"
    id = Column(Integer, primary_key=True)
    brief_id = Column(Integer, ForeignKey("briefs.id", ondelete="CASCADE"))
    phrase = Column(String(200), nullable=False)
    why = Column(Text, nullable=False)
    needed = Column(Text, nullable=False)
    impact = Column(Text, nullable=False)
    question = Column(Text, nullable=False)
    severity = Column(String(20), nullable=False)
    brief = relationship("Brief", back_populates="ambiguities")


class Dependency(Base):
    __tablename__ = "dependencies"
    id = Column(Integer, primary_key=True)
    brief_id = Column(Integer, ForeignKey("briefs.id", ondelete="CASCADE"))
    decision = Column(Text, nullable=False)
    affected = Column(Text, nullable=False)
    reason = Column(Text, nullable=False)
    question = Column(Text, nullable=False)
    impact = Column(String(20), nullable=False)
    brief = relationship("Brief", back_populates="dependencies")


class Question(Base):
    __tablename__ = "questions"
    id = Column(Integer, primary_key=True)
    brief_id = Column(Integer, ForeignKey("briefs.id", ondelete="CASCADE"))
    text = Column(Text, nullable=False)
    related = Column(Text, nullable=False)
    priority = Column(String(20), nullable=False)
    reason = Column(Text, nullable=False)
    answered = Column(Integer, default=0)
    brief = relationship("Brief", back_populates="questions")


class Decision(Base):
    __tablename__ = "decisions"
    id = Column(Integer, primary_key=True)
    brief_id = Column(Integer, ForeignKey("briefs.id", ondelete="CASCADE"))
    requirement_id = Column(String(100), nullable=False)
    selected = Column(Text, nullable=False)
    source = Column(String(50), default="User-provided clarification")
    created_at = Column(DateTime, default=datetime.utcnow)
    brief = relationship("Brief", back_populates="decisions")


class BriefVersion(Base):
    __tablename__ = "brief_versions"
    id = Column(Integer, primary_key=True)
    brief_id = Column(Integer, ForeignKey("briefs.id", ondelete="CASCADE"))
    content = Column(Text, nullable=False)
    note = Column(String(200), default="Saved version")
    created_at = Column(DateTime, default=datetime.utcnow)
    brief = relationship("Brief", back_populates="versions")
