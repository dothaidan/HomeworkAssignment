from typing import Dict, Optional, Tuple

from rdkit import Chem
from rdkit.Chem import Descriptors, Lipinski, QED


class ChemResult:
    """Result container for molecule validation and scoring.
    
    Attributes:
        valid: Whether the molecule is valid (can be parsed and sanitized).
        canonical_smile: Canonical SMILES string, or None if invalid.
        props: Dictionary of molecular properties (MW, LogP, HBD, HBA, TPSA, etc.).
        violations: Number of filter rule violations.
        score: Computed score (QED - penalty * violations), or None if invalid.
    """
    
    def __init__(
        self,
        valid: bool,
        canonical_smile: Optional[str],
        props: Optional[Dict],
        violations: int = 0,
        score: Optional[float] = None
    ):
        self.valid = valid
        self.canonical_smile = canonical_smile
        self.props = props
        self.violations = violations
        self.score = score


def sanitize_smiles(smile: str) -> Tuple[Optional[Chem.Mol], Optional[str]]:
    try:
        mol = Chem.MolFromSmiles(smile)
        if not mol:
            return None, None
        Chem.SanitizeMol(mol)
        canonical = Chem.MolToSmiles(mol, canonical=True)
        return mol, canonical
    except Exception:
        return None, None


def compute_properties(mol: Chem.Mol) -> Dict:
    return {
        "mw": float(Descriptors.ExactMolWt(mol)),
        "logp": float(Descriptors.MolLogP(mol)),
        "hbd": int(Lipinski.NumHDonors(mol)),
        "hba": int(Lipinski.NumHAcceptors(mol)),
        "tpsa": float(Descriptors.TPSA(mol)),
        "rotatable_bonds": int(Lipinski.NumRotatableBonds(mol)),
        "qed": float(QED.qed(mol)),
        "smiles": Chem.MolToSmiles(mol, canonical=True)
    }


def count_violations(props: Dict, filters: Dict, max_violations: int) -> int:
    rules = {
        "mw": lambda v, limit: v <= limit,
        "logp": lambda v, limit: v <= limit,
        "hbd": lambda v, limit: v <= limit,
        "hba": lambda v, limit: v <= limit,
        "tpsa": lambda v, limit: v <= limit
    }
    violations = 0
    for key, rule in rules.items():
        limit = filters.get(key)
        if limit is None:
            continue
        value = props.get(key)
        if value is None:
            continue
        if not rule(value, limit):
            violations += 1
    return violations if violations <= max_violations else violations


def score_molecule(qed: float, violations: int, penalty: float) -> float:
    return float(qed - penalty * violations)


def validate_and_score(
    smile: str, filters: Dict, max_violations: int, penalty: float
) -> ChemResult:
    """Validates SMILES, computes properties, and scores molecule.
    
    Args:
        smile: Input SMILES string.
        filters: Filter limits dictionary (MW, LogP, HBD, HBA, TPSA).
        max_violations: Maximum allowed filter violations.
        penalty: Penalty per violation for scoring.
        
    Returns:
        ChemResult with validation status, properties, violations, and score.
    """
    mol, canonical = sanitize_smiles(smile)
    if not mol:
        return ChemResult(valid=False, canonical_smile=None, props=None, violations=0, score=None)

    props = compute_properties(mol)
    violations = count_violations(props, filters, max_violations)
    score = score_molecule(props["qed"], violations, penalty)
    return ChemResult(
        valid=True,
        canonical_smile=canonical,
        props=props,
        violations=violations,
        score=score
    )


class ChemistryService:
    """Service wrapper for chemistry validation and scoring operations."""
    
    def validate_and_score(
        self, smile: str, filters: Dict, max_violations: int, penalty: float
    ) -> ChemResult:
        return validate_and_score(smile, filters, max_violations, penalty)

