from typing import Any, Dict, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import Trace


class TraceLogger:
    """Service for logging pipeline agent actions and events."""
    
    def log(
        self,
        db: Session,
        run_id: UUID,
        agent_name: str,
        action: str,
        payload: Optional[Dict[str, Any]] = None
    ):
        trace = Trace(
            run_id=run_id,
            agent_name=agent_name,
            action=action,
            payload=payload
        )
        db.add(trace)
        db.commit()
