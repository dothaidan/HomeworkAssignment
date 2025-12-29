import random
from typing import Any, Dict, List, Optional


class Planner:
    """Planner agent that processes run configuration plans.
    
    Returns plan configuration (defaults are already handled by schema validation).
    """
    
    def plan(self, config: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        return config or {}


class Generator:
    """Generator agent that creates candidate molecules from seed SMILES.
    
    Uses mutation strategies (atom replacement, addition, removal) to generate
    variants of seed molecules.
    """
    
    def __init__(self, rng: Any = None):
        self.rng = rng or random

    def _mutations(self, smiles: str) -> List[str]:
        variants = set[Any]()
        replacements = [("Cl", "F"), ("F", "Cl"), ("Br", "Cl"), ("N", "O"), ("O", "N")]
        for old, new in replacements:
            if old in smiles:
                variants.add(smiles.replace(old, new, 1))
        if "C" in smiles:
            variants.add(smiles + "C")
        if len(smiles) > 2:
            variants.add(smiles[:-1])
        variants.add(smiles)
        return list[str](variants)

    def generate(self, seeds: List[str], target_candidates: int) -> List[str]:
        if not seeds:
            raise ValueError("Seeds cannot be empty")

        candidates: List[str] = []

        while len(candidates) < target_candidates:
            seed = self.rng.choice(seeds)
            variants = self._mutations(seed)
            new_smiles = self.rng.choice(variants)
            candidates.append(new_smiles)
        return candidates


class Ranker:
    """Ranker agent that selects top-k molecules by score.
    
    Filters molecules that passed validation and sorts by score descending.
    """
    
    def rank(self, molecules: List[dict], top_k: int) -> List[dict]:
        if top_k <= 0:
            raise ValueError("Top k must be greater than 0")
        passed = [m for m in molecules if m.get("is_passed")]
        passed.sort(key=lambda m: m.get("score") or 0.0, reverse=True)
        return passed[:top_k]

