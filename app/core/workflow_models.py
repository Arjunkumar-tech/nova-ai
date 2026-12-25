from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, JSON, Index
from sqlalchemy.orm import relationship
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class WorkflowRun(Base):
    __tablename__ = "nova_workflow_runs"
    id = __import__("sqlalchemy").Column(String(36), primary_key=True)
    user_id = __import__("sqlalchemy").Column(String(128), nullable=False, index=True)
    task = __import__("sqlalchemy").Column(Text, nullable=False)
    language = __import__("sqlalchemy").Column(String(2), nullable=False)
    agent_ids = __import__("sqlalchemy").Column(JSON, nullable=False)
    status = __import__("sqlalchemy").Column(String(20), nullable=False, default="running")
    manager_plan = __import__("sqlalchemy").Column(Text, nullable=True)
    final_result = __import__("sqlalchemy").Column(Text, nullable=True)
    created_at = __import__("sqlalchemy").Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = __import__("sqlalchemy").Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
    steps = relationship("WorkflowStep", back_populates="workflow", cascade="all, delete-orphan", order_by="WorkflowStep.position")


class WorkflowStep(Base):
    __tablename__ = "nova_workflow_steps"
    id = __import__("sqlalchemy").Column(Integer, primary_key=True, autoincrement=True)
    workflow_id = __import__("sqlalchemy").Column(String(36), ForeignKey("nova_workflow_runs.id", ondelete="CASCADE"), nullable=False)
    position = __import__("sqlalchemy").Column(Integer, nullable=False)
    agent_id = __import__("sqlalchemy").Column(String(64), nullable=False)
    task_id = __import__("sqlalchemy").Column(String(36), nullable=True)
    status = __import__("sqlalchemy").Column(String(20), nullable=False, default="pending")
    result = __import__("sqlalchemy").Column(Text, nullable=True)
    error_code = __import__("sqlalchemy").Column(String(64), nullable=True)
    created_at = __import__("sqlalchemy").Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = __import__("sqlalchemy").Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
    workflow = relationship("WorkflowRun", back_populates="steps")
    __table_args__ = (Index("ix_nova_workflow_step_unique", "workflow_id", "position", unique=True),)
