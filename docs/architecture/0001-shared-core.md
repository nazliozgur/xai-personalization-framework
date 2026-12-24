# ADR 1: One small core, modules as data and functions

**Status:** Accepted for the first release
**Date:** 24 December 2026

## Context

The code that lists reasons, tries the fixes and runs the decision again lived inside the claims module. The draft profitability module had its own copy in JavaScript. Two copies of the main idea can drift apart.

## Decision

`src/core/explain.py` holds that logic once. A module gives it four things:

| Field | Meaning |
|---|---|
| `name` | Name used in tests and reports |
| `decide(case)` | Returns a decision with a list called `reasons`; an empty list means the case is not blocked |
| `apply_fix(case, code)` | Returns a changed copy of the case, or `None` if the reason has no fix |
| `fix_order` | Order in which fixes are applied |

The core imports nothing from a module, and a test checks this. Every module runs through the same tests in `tests/core/test_module_contract.py`.

## Options considered

| Option | Why not, or why |
|---|---|
| Base class that modules inherit from | More structure than two modules need |
| A rule engine or DMN tool as the core | Useful for editing rules, but it does not try a fix and decide again. It would also add a server or a large dependency |
| A small record of functions | Chosen. The existing rules did not have to be rewritten |

## Consequences

- A new module needs a decision, fixes and sample cases. It then gets the shared tests by being added to one list.
- Reasons must be complete. If a module returns only the first match, as a DMN table with the "First" hit policy does, the core cannot find the rest.
- The browser demo still has its own JavaScript copy of the claims rules and the core. `python -m tests.claims.parity` compares the two on 10,000 claims.
- The core applies all fixes together. It does not yet look for a smaller set that would be enough. On the synthetic data a smaller set was enough in 32 of 2,692 claims and in 822 of 2,350 customers.
