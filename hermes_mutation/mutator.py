"""AST-based code mutator for synthesizing behavioral fault injections."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Mutant:
    mutant_id: str
    mutation_type: str
    description: str
    line_number: int
    original_code: str
    mutated_code: str


class ComparisonMutator(ast.NodeTransformer):
    """Mutate comparison operators (<, >, ==, !=, <=, >=)."""

    OP_MAP = {
        ast.Eq: ast.NotEq,
        ast.NotEq: ast.Eq,
        ast.Lt: ast.GtE,
        ast.GtE: ast.Lt,
        ast.Gt: ast.LtE,
        ast.LtE: ast.Gt,
        ast.In: ast.NotIn,
        ast.NotIn: ast.In,
    }

    def __init__(self, target_node_idx: int):
        self.target_node_idx = target_node_idx
        self.current_idx = 0
        self.applied = False
        self.mutated_line = -1

    def visit_Compare(self, node: ast.Compare) -> ast.AST:
        if self.current_idx == self.target_node_idx and not self.applied:
            new_ops = []
            for op in node.ops:
                op_cls = type(op)
                if op_cls in self.OP_MAP:
                    new_ops.append(self.OP_MAP[op_cls]())
                else:
                    new_ops.append(op)
            node.ops = new_ops
            self.applied = True
            self.mutated_line = getattr(node, "lineno", -1)
        self.current_idx += 1
        return self.generic_visit(node)


class BooleanMutator(ast.NodeTransformer):
    """Mutate Boolean operators (and -> or, or -> and, not inversion)."""

    def __init__(self, target_node_idx: int):
        self.target_node_idx = target_node_idx
        self.current_idx = 0
        self.applied = False
        self.mutated_line = -1

    def visit_BoolOp(self, node: ast.BoolOp) -> ast.AST:
        if self.current_idx == self.target_node_idx and not self.applied:
            if isinstance(node.op, ast.And):
                node.op = ast.Or()
            elif isinstance(node.op, ast.Or):
                node.op = ast.And()
            self.applied = True
            self.mutated_line = getattr(node, "lineno", -1)
        self.current_idx += 1
        return self.generic_visit(node)


class ReturnMutator(ast.NodeTransformer):
    """Mutate return values (e.g. replace expression with None or empty)."""

    def __init__(self, target_node_idx: int):
        self.target_node_idx = target_node_idx
        self.current_idx = 0
        self.applied = False
        self.mutated_line = -1

    def visit_Return(self, node: ast.Return) -> ast.AST:
        if self.current_idx == self.target_node_idx and not self.applied:
            if node.value is not None:
                node.value = ast.Constant(value=None)
                self.applied = True
                self.mutated_line = getattr(node, "lineno", -1)
        self.current_idx += 1
        return self.generic_visit(node)


def generate_mutants_for_source(source_code: str, file_prefix: str = "E") -> List[Mutant]:
    """Analyze source_code and generate a comprehensive catalog of realistic mutants."""
    mutants: List[Mutant] = []
    
    try:
        base_tree = ast.parse(source_code)
    except SyntaxError:
        return mutants

    # 1. Comparison mutations
    compare_count = sum(1 for node in ast.walk(base_tree) if isinstance(node, ast.Compare))
    for i in range(compare_count):
        tree_copy = ast.parse(source_code)
        mutator = ComparisonMutator(target_node_idx=i)
        mutated_tree = mutator.visit(tree_copy)
        ast.fix_missing_locations(mutated_tree)
        if mutator.applied:
            mutants.append(
                Mutant(
                    mutant_id=f"{file_prefix}{len(mutants) + 1}",
                    mutation_type="COMPARISON_FLIP",
                    description=f"Inverted comparison operator at line {mutator.mutated_line}",
                    line_number=mutator.mutated_line,
                    original_code=source_code,
                    mutated_code=ast.unparse(mutated_tree),
                )
            )

    # 2. Boolean logic mutations
    bool_count = sum(1 for node in ast.walk(base_tree) if isinstance(node, ast.BoolOp))
    for i in range(bool_count):
        tree_copy = ast.parse(source_code)
        mutator = BooleanMutator(target_node_idx=i)
        mutated_tree = mutator.visit(tree_copy)
        ast.fix_missing_locations(mutated_tree)
        if mutator.applied:
            mutants.append(
                Mutant(
                    mutant_id=f"{file_prefix}{len(mutants) + 1}",
                    mutation_type="BOOLEAN_LOGIC",
                    description=f"Swapped boolean operator (and/or) at line {mutator.mutated_line}",
                    line_number=mutator.mutated_line,
                    original_code=source_code,
                    mutated_code=ast.unparse(mutated_tree),
                )
            )

    # 3. Return value mutations
    return_count = sum(1 for node in ast.walk(base_tree) if isinstance(node, ast.Return) and node.value is not None)
    for i in range(return_count):
        tree_copy = ast.parse(source_code)
        mutator = ReturnMutator(target_node_idx=i)
        mutated_tree = mutator.visit(tree_copy)
        ast.fix_missing_locations(mutated_tree)
        if mutator.applied:
            mutants.append(
                Mutant(
                    mutant_id=f"{file_prefix}{len(mutants) + 1}",
                    mutation_type="RETURN_DROPPED",
                    description=f"Substituted return value with None at line {mutator.mutated_line}",
                    line_number=mutator.mutated_line,
                    original_code=source_code,
                    mutated_code=ast.unparse(mutated_tree),
                )
            )

    return mutants
