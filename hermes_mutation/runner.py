"""Mutation test execution runner with atomic patch/revert rollback."""

from __future__ import annotations

import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional

from hermes_mutation.mutator import Mutant


@dataclass
class MutationResult:
    mutant: Mutant
    status: str  # "KILLED", "SURVIVED", "TIMEOUT", "ERROR"
    duration_seconds: float
    output_snippet: str


def run_single_mutant(
    target_file: Path,
    mutant: Mutant,
    test_command: str,
    cwd: Optional[Path] = None,
    timeout_seconds: int = 60,
) -> MutationResult:
    """Apply mutant, run test command, assert kill/survival, and restore target file."""
    original_bytes = target_file.read_text(encoding="utf-8")
    cwd_path = cwd or target_file.parent

    try:
        # 1. Apply mutation
        target_file.write_text(mutant.mutated_code, encoding="utf-8")

        # 2. Execute test command
        start_time = time.time()
        try:
            proc = subprocess.run(
                test_command,
                shell=True,
                cwd=str(cwd_path),
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )
            elapsed = time.time() - start_time

            # In mutation testing:
            # - Failure (exit != 0) means the test caught the bug -> MUTANT KILLED
            # - Success (exit == 0) means the test passed despite the bug -> MUTANT SURVIVED
            if proc.returncode != 0:
                status = "KILLED"
                snippet = (proc.stderr or proc.stdout).strip().splitlines()[-1] if (proc.stderr or proc.stdout) else "Tests failed as expected."
            else:
                status = "SURVIVED"
                snippet = "Suite passed without detecting behavioral fault."

            return MutationResult(
                mutant=mutant,
                status=status,
                duration_seconds=round(elapsed, 2),
                output_snippet=snippet,
            )

        except subprocess.TimeoutExpired:
            return MutationResult(
                mutant=mutant,
                status="TIMEOUT",
                duration_seconds=timeout_seconds,
                output_snippet=f"Test timed out after {timeout_seconds}s.",
            )

    finally:
        # Guarantee restoration of source file
        target_file.write_text(original_bytes, encoding="utf-8")


def run_mutation_suite(
    target_file: Path,
    mutants: List[Mutant],
    test_command: str,
    cwd: Optional[Path] = None,
    on_progress: Optional[Callable[[int, int, MutationResult], None]] = None,
) -> List[MutationResult]:
    """Run all mutants sequentially with progress callback."""
    results: List[MutationResult] = []
    total = len(mutants)

    for idx, mutant in enumerate(mutants, 1):
        res = run_single_mutant(target_file, mutant, test_command, cwd=cwd)
        results.append(res)
        if on_progress:
            on_progress(idx, total, res)

    return results
