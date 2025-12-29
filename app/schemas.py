from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, UUID4

DEFAULT_FILTERS = {
    "mw": 500,
    "logp": 5,
    "hbd": 5,
    "hba": 10,
    "tpsa": 140
}


class FilterConfig(BaseModel):
    mw: float = Field(default=DEFAULT_FILTERS["mw"], description="Molecular weight")
    logp: float = Field(default=DEFAULT_FILTERS["logp"], description="cLogP")
    hbd: int = Field(default=DEFAULT_FILTERS["hbd"], description="Hydrogen bond donor")
    hba: int = Field(default=DEFAULT_FILTERS["hba"], description="Hydrogen bond acceptors")
    tpsa: float = Field(default=DEFAULT_FILTERS["tpsa"], description="Topological polar surface area")


class StartRunRequest(BaseModel):
    objective: str 
    seeds: List[str] 
    filters: FilterConfig = Field(default_factory=FilterConfig)
    plan: Dict[str, Any] = Field(
        default_factory=lambda: {
            "rounds": 1,
            "candidates_per_round": 10,
            "max_violations": 1,
            "penalty": 0.1,
            "top_k": 5
        }
    )

class RunCreateResponse(BaseModel):
    id: UUID4
    status: str
    objective: str
    plan: Dict[str, Any]
    filters: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]
    


class RunStatusResponse(BaseModel):
    id: UUID4
    status: str
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]


class MoleculeResponse(BaseModel):
    smiles: str
    violations: int
    score: Optional[float]
    mw: Optional[float]
    logp: Optional[float]
    hbd: Optional[int]
    hba: Optional[int]
    tpsa: Optional[float]
    rotatable_bonds: Optional[int]
    qed: Optional[float]


class TraceResponse(BaseModel):
    agent_name: str
    action: str
    payload: Optional[Dict[str, Any]]
    created_at: datetime


