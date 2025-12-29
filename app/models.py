import uuid
from enum import Enum

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, JSON
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from .db import Base


class RunStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class Run(Base):
    __tablename__ = "runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    objective = Column(String, nullable=False)
    seeds = Column(JSON, nullable=False)
    filters = Column(JSON, nullable=False)
    
    plan = Column(JSON, nullable=False)
      
    status = Column(String, nullable=False, default="PENDING")
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )
    completed_at = Column(DateTime)
    
    molecules = relationship("Molecule", back_populates="run", cascade="all, delete-orphan")
    traces = relationship("Trace", back_populates="run", cascade="all, delete-orphan")


class Molecule(Base):
    __tablename__ = "molecules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("runs.id"), nullable=False)
    
    smiles = Column(String, nullable=False)
    
    mw = Column(Float)
    logp = Column(Float)
    hbd = Column(Integer)
    hba = Column(Integer)
    tpsa = Column(Float)
    rotatable_bonds = Column(Integer)
    qed = Column(Float)
    
    violations = Column(Integer, default=0, nullable=False)
    score = Column(Float)
    is_passed = Column(Boolean, default=False, nullable=False)
    
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    run = relationship("Run", back_populates="molecules")

class Trace(Base):
    __tablename__ = "run_traces"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("runs.id"), nullable=False)
    
    agent_name = Column(String, nullable=False)
    action = Column(String, nullable=False)
    payload = Column(JSON)
    
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    
    run = relationship("Run", back_populates="traces")