import uuid
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import Base, engine, get_db
from .models import Molecule, Run, RunStatus, Trace
from .pipeline import run_pipeline
from .schemas import (
    MoleculeResponse,
    RunStatusResponse,
    StartRunRequest,
    RunCreateResponse,
    TraceResponse
)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="LIFE AI Agentic Molecule Pipeline", version="0.0.1")

@app.post("/runs", status_code=202, response_model=RunCreateResponse)
def start_run(request: StartRunRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    run_id = str(uuid.uuid4())
    run = Run(
        id=run_id,
        objective=request.objective,
        seeds=request.seeds,
        filters=request.filters.model_dump(),
        plan=request.plan,
        status=RunStatus.PENDING.value
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    background_tasks.add_task(run_pipeline, run_id)
    return RunCreateResponse(
        id=run.id,
        status=run.status,
        objective=run.objective,
        plan=run.plan,
        filters=run.filters,
        created_at=run.created_at,
        updated_at=run.updated_at,
        completed_at=run.completed_at
    )


@app.get("/runs/{run_id}", response_model=RunStatusResponse)
def get_run(run_id: str, db: Session = Depends(get_db)):
    run = db.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunStatusResponse(
        id=run.id,
        status=run.status,
        created_at=run.created_at,
        updated_at=run.updated_at,
        completed_at=run.completed_at    
    )


@app.get("/runs/{run_id}/results", response_model=list[MoleculeResponse])
def get_results(run_id: str, db: Session = Depends(get_db)):
    run = db.get(Run, run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    
    top_k = run.plan.get("top_k", 5)
    stmt = (
        select(Molecule)
        .where(Molecule.run_id == run_id, Molecule.is_passed == True)  
        .order_by(Molecule.score.desc().nullslast())
        .limit(top_k)
    )
    rows = db.scalars(stmt).all()
    return [
        MoleculeResponse(
            smiles=row.smiles,
            violations=row.violations,
            score=row.score,
            mw=row.mw,
            logp=row.logp,
            hbd=row.hbd,
            hba=row.hba,
            tpsa=row.tpsa,
            rotatable_bonds=row.rotatable_bonds,
            qed=row.qed
        )
        for row in rows
    ]


@app.get("/runs/{run_id}/trace", response_model=list[TraceResponse])
def get_trace(run_id: str, db: Session = Depends(get_db)):
    stmt = select(Trace).where(Trace.run_id == run_id).order_by(Trace.created_at.asc())
    rows = db.scalars(stmt).all()
    if not rows:
        if not db.get(Run, run_id):
            raise HTTPException(status_code=404, detail="Run not found")
    return [
        TraceResponse(
            agent_name=row.agent_name,
            action=row.action,
            payload=row.payload,
            created_at=row.created_at
        )
        for row in rows
    ]