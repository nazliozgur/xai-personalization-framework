# ADR 2: Check decisions made by another system

**Status:** Accepted as the target. Only part of check 2 is built.
**Date:** 25 December 2026

## Context

Today each module in this repository makes the decision and explains it. Institutions already have systems that decide. A tool that can only explain its own decisions is of little use to them.

## Decision

XAE-Frame does not make the decision. It receives a decision and its reason from another system and checks them:

| Check | Question | Today |
|---|---|---|
| 1. Rules | Does the decision follow the institution's rules? | Not built |
| 2. Reason | If the condition named in the reason changes, does the decision change? | Built for modules inside this repository (`src/core/explain.py`) |
| 3. Consistency | Do similar cases, and different versions of the rules, get consistent decisions? | Not built |

Each check ends in one of three results: **holds**, **does not hold**, **not enough evidence**. The result is stored with its evidence and goes to an expert, who decides.

## Why "not enough evidence" is a result

If a value is missing, or the other system cannot be run again, neither "holds" nor "does not hold" would be true. The threshold checks in `src/compliance/governance.py` already work this way: a missing value used to be reported as a failed check and is now reported as not enough evidence.

## Consequences

- The core needs a way to call a decision system it does not own. The current `Module` record takes Python functions, so a separate service can sit behind `decide`, but this has not been tried.
- Evidence has to include what was changed, both decisions, and the version of the rules.
- Check 2 needs a system that can be run again without side effects.
- Rule engines and decision services come first. Machine learning models and AI agents come after the first release.
- The core stays free of sector terms. A test checks this.
