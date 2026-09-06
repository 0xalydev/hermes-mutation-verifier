"""Unit tests for AST mutator and reporter."""

from hermes_mutation.mutator import generate_mutants_for_source
from hermes_mutation.reporter import generate_markdown_matrix
from hermes_mutation.runner import MutationResult, Mutant


def test_mutator_identifies_comparisons_and_booleans():
    code = """
def is_eligible(age: int, has_pass: bool) -> bool:
    if age >= 18 and has_pass:
        return True
    return False
"""
    mutants = generate_mutants_for_source(code)
    assert len(mutants) >= 3

    types = [m.mutation_type for m in mutants]
    assert "COMPARISON_FLIP" in types
    assert "BOOLEAN_LOGIC" in types
    assert "RETURN_DROPPED" in types


def test_reporter_computes_score_and_markdown():
    mutants = [
        Mutant(
            mutant_id="E1",
            mutation_type="COMPARISON_FLIP",
            description="Invert >=",
            line_number=3,
            original_code="pass",
            mutated_code="pass",
        ),
        Mutant(
            mutant_id="E2",
            mutation_type="BOOLEAN_LOGIC",
            description="Swap and/or",
            line_number=3,
            original_code="pass",
            mutated_code="pass",
        ),
    ]

    results = [
        MutationResult(mutant=mutants[0], status="KILLED", duration_seconds=0.5, output_snippet="pytest failed"),
        MutationResult(mutant=mutants[1], status="SURVIVED", duration_seconds=0.4, output_snippet="pytest passed"),
    ]

    md = generate_markdown_matrix(results, "auth.py", "pytest tests/test_auth.py")
    assert "50.0%" in md
    assert "KILLED" in md
    assert "SURVIVED" in md
    assert "E1" in md
    assert "E2" in md
