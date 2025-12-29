# app/pipeline/pipeline.py
from datetime import datetime, timezone
from typing import Any, Dict

from app.db import SessionLocal
from app.models import Molecule, Run, RunStatus
from app.schemas import DEFAULT_FILTERS
from app.trace import TraceLogger
from app.agents import Planner, Generator, Ranker
from app.chem import ChemistryService


def merge_filters(filters: Dict[str, Any]) -> Dict[str, Any]:
    merged = DEFAULT_FILTERS.copy()
    merged.update(filters or {})
    return merged


class PipelineRunner:
    """Orchestrates the multi-round molecule generation and screening pipeline.
    
    Coordinates planner, generator, chemistry service, and ranker agents
    to execute end-to-end molecule design runs.
    """
    
    def __init__(
        self,
        db_session_factory,
        planner: Planner,
        generator: Generator,
        chem_service: ChemistryService,
        ranker: Ranker,
        tracer: TraceLogger
    ):
        self.db_session_factory = db_session_factory
        self.planner = planner
        self.generator = generator
        self.chem_service = chem_service
        self.ranker = ranker
        self.tracer = tracer

    def run(self, run_id):
        """Executes a pipeline run end-to-end.
        
        Processes run through: planner -> multi-round generation -> 
        validation/scoring -> ranking. Updates run status and logs traces.
        
        Args:
            run_id: UUID of the run to execute.
        """
        db = self.db_session_factory()
        run = None
        try:
            run = db.get(Run, run_id)
            if not run:
                return

            run.status = RunStatus.RUNNING.value
            db.commit()
            self.tracer.log(db, run.id, "system", "Run started")

            plan = self.planner.plan(run.plan)
            self.tracer.log(db, run.id, "planner", "Plan created", plan)

            num_rounds = plan.get("rounds", 1)
            candidates_per_round = plan.get("candidates_per_round", 10)
            max_violations = plan.get("max_violations", 1)
            penalty = plan.get("penalty", 0.1)
            top_k = plan.get("top_k", 5)

            filters = merge_filters(run.filters)
            all_molecules: list[dict] = []
            seen_smiles: set[str] = set()

            for round_idx in range(num_rounds):
                self.tracer.log(
                    db,
                    run.id,
                    "generator",
                    f"Start round {round_idx + 1}",
                    {"round": round_idx + 1}
                )

                smiles_list = self.generator.generate(
                    run.seeds,
                    candidates_per_round
                )

                for smiles in smiles_list:
                    result = self.chem_service.validate_and_score(
                        smiles,
                        filters,
                        max_violations,
                        penalty
                    )

                    if not result.valid or not result.canonical_smile:
                        continue

                    canonical = result.canonical_smile
                    if canonical in seen_smiles:
                        continue
                    seen_smiles.add(canonical)

                    molecule = Molecule(
                        run_id=run.id,
                        smiles=canonical,
                        mw=result.props["mw"],
                        logp=result.props["logp"],
                        hbd=result.props["hbd"],
                        hba=result.props["hba"],
                        tpsa=result.props["tpsa"],
                        rotatable_bonds=result.props["rotatable_bonds"],
                        qed=result.props["qed"],
                        violations=result.violations,
                        score=result.score,
                        is_passed=result.violations <= max_violations
                    )

                    db.add(molecule)

                    all_molecules.append(
                        {
                            "smiles": canonical,
                            "score": result.score,
                            "violations": result.violations,
                            "is_passed": molecule.is_passed
                        }
                    )

                db.commit()

            top = self.ranker.rank(all_molecules, top_k)
            self.tracer.log(
                db,
                run.id,
                "ranker",
                "Top molecules selected",
                {"count": len(top)}
            )

            run.status = RunStatus.COMPLETED.value
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
            self.tracer.log(db, run.id, "system", "Run completed")

        except Exception as exc:
            db.rollback()
            if run:
                run.status = RunStatus.FAILED.value
                db.commit()
            self.tracer.log(
                db,
                run_id,
                "error",
                "Pipeline failed",
                {"error": str(exc)}
            )
        finally:
            db.close()


planner = Planner()
generator = Generator()
ranker = Ranker()
chemistry_service = ChemistryService()
trace_logger = TraceLogger()
runner = PipelineRunner(
    SessionLocal,
    planner,
    generator,
    chemistry_service,
    ranker,
    trace_logger
)


def run_pipeline(run_id):
    runner.run(run_id)