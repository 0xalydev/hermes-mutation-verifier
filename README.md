# Hermes Mutation Verifier 🧬

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Built for](https://img.shields.io/badge/Built%20for-Nous%20Research%20Hermes-purple.svg)](https://nousresearch.com/)

An autonomous **mutation verification and falsification engine** built for developers, automated coding loops, and AI agents (such as **Nous Research Hermes Agent**).

---

## The Core Philosophy: "Line Coverage is an Illusion"

In high-stakes agentic systems, a 100% line-coverage test suite is often **silent on regression detection**. If a test runs a line without asserting the invariants that make that line load-bearing, an agent can corrupt the logic and the CI suite will still pass.

**Mutation testing introduces behavioral falsification:**
1. Deliberate semantic faults (mutants) are synthesized directly into the source AST:
   - Inverting comparison boundaries (`<` ↔ `>=`, `==` ↔ `!=`)
   - Swapping boolean logic (`and` ↔ `or`)
   - Dropping guard conditions and return contracts
2. The target test suite runs against each mutant:
   - 💀 **KILLED**: The test suite failed when the bug was introduced. **The test is sensitive and enforced.**
   - ⚠️ **SURVIVED**: The test suite passed *despite* the corrupted logic. **This is a false-success vulnerability.**
3. Generates an auditable **Mutation Resistance Matrix** directly formatted for GitHub PRs.

---

## Architecture Pipeline

```
 Source File (.py) ──────> AST Mutation Engine ──────> Synthesized Mutants [E1, E2, E3]
                                                             │
                                                             ▼
                                                    Atomic Patch Sandboxing
                                                             │
                                                             ▼
                                                    Test Suite Execution
                                                             │
                                                             ▼
                                             ┌───────────────────────────────┐
                                             │  Exit != 0 -> ✅ KILLED       │
                                             │  Exit == 0 -> ⚠️ SURVIVED     │
                                             └───────────────────────────────┘
                                                             │
                                                             ▼
                                                Audit Table & Score (MD/CLI)
```

---

## Installation & Quickstart

```bash
git clone https://github.com/0xalydev/hermes-mutation-verifier.git
cd hermes-mutation-verifier
pip install -e .
```

### Run an Audit

```bash
hermes-mutation audit --file agent/portal_tags.py --test "pytest tests/agent/test_portal_tags.py"
```

---

## Example Pull Request Audit Matrix

When attached to a PR, this table proves to maintainers that your fix is bulletproof:

| # | Mutation Description | Target Line | Result | Verdict |
|---|---|---|---|---|
| E1 | Inverted comparison operator at line 42 | `L42` | ✅ **KILLED** (detected) | Enforced |
| E2 | Swapped boolean operator (`and` → `or`) | `L58` | ✅ **KILLED** (detected) | Enforced |
| E3 | Substituted return value with `None` | `L88` | ✅ **KILLED** (detected) | Enforced |

> **Final Mutation Score**: `100.0%` (3/3 killed). All synthetic faults caught by test suite.

---

## Integration with Hermes Agent Loops

You can hook `hermes-mutation` into autonomous agentic workflows:
1. Agent plans fix and generates code patch.
2. Agent runs `hermes-mutation audit` to verify its own test suite.
3. If any mutant **SURVIVES**, the agent inspects the surviving line and autonomously synthesizes a dedicated assertion before opening the pull request.

---

## License

MIT License — Built by [@0xalydev](https://github.com/0xalydev) for the Nous Research ecosystem.
