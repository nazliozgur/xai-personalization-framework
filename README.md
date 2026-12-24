# XAE-Frame

**Explanations that are tested, not just displayed.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)

XAE-Frame is an explainable AI project about one question: if a person does what an explanation tells them to do, does the decision actually change?

The core is separate from the subject it works on. A module supplies the data, rules and possible fixes; the core reports every reason, tries the fixes and shows what holds. The first module is health insurance claims. A draft module for bank customer profitability runs on the same core and passes the same tests.

It started as a graduation project for the M.Sc. in Management Information Systems at Istanbul University. The first chapter studied personalization on Amazon reviews. The second chapter applies what came out of it to health insurance claims, where a wrong or incomplete explanation costs someone time and money.

> **Status: working prototype.** Nothing here is production software, and nothing here has been certified against a standard or regulation. All insurance and bank data, rules, prices and people in this repository are fictional.

![Claim decision explainer](docs/figures/demo/claims_demo.png)

## Try the demo

No installation is needed. Download the repository and open `demo/index.html` in a browser. The interface is in Turkish.

The demo looks like the screen a claims expert would use:

- **Work list:** 14 sample claims with the suggested outcome, the findings and the payment.
- **Claim page:** eight checks with the value they are based on, the payment calculation and the letter to the insured person.
- **What if the blocks are cleared:** the result of fixing one reason, and the result of fixing all of them.
- **Decision:** the expert approves, forwards or rejects the suggestion and can add a note.

Claim fields are typed in, not read from documents. The history is lost when the page is closed.

## The problem

A claim can be blocked for several reasons at once: a missing document, a waiting period, an exhausted limit. An explanation that names only the first reason is true, but it can send the person back for a second denial.

XAE-Frame therefore does three things:

1. It reports **every** blocking reason, not only the first.
2. It applies the suggested fix and **runs the decision again** before showing it.
3. If no fix exists, it says so.

The system only suggests. A denial is always a suggestion for an expert to review.

## Results so far

### Chapter 2: synthetic health insurance claims

10,000 synthetic claims, seed 7. In 2,692 blocked claims, all the reasons could be fixed.

| Explanation | Followed | Blocked again |
|---|---:|---:|
| First reason only | 2,692 | 249 (9.2%) |
| All reasons, path re-run first | 2,692 | 0 |

In 752 other blocked claims at least one reason could not be fixed, and the system said so.

The zero is expected: only paths that pass the re-run are shown. The 9.2% depends on how often reasons overlap in the synthetic data, so it is **not** an estimate for real claims.

A small additive model also flags unusual amounts for expert review. On a later time period of 3,000 synthetic records it caught 108 of 119 inflated amounts and flagged 154 in total. The coverage rules are plain rules, not machine learning.

### Draft module: bank customer profitability

10,000 synthetic customers, seed 7, of which 3,360 lose money. Costs and rates are invented.

| Outcome after applying the suggested steps | Customers |
|---|---:|
| All steps together are enough | 2,350 |
| Of these, the first step alone is not enough | 658 (28%) |
| All steps applied, still a loss | 838 |
| No ready fix | 172 |

This module is not part of the demo and has not been reviewed by a banking expert.

### Chapter 1: Amazon reviews

All_Beauty category of [Amazon Reviews 2023](https://amazon-reviews-2023.github.io/), 701,528 rows, split by time. The target is a rating above 3.

| Information used | Test AUC |
|---|---:|
| Review title and text | 0.973 |
| User and product history, updated with every review | 0.675 |
| Product average, frozen at the end of training | 0.569 |

- 93.2% of users wrote a single review, so there is little personal history to learn from.
- The review text is written together with the rating. A model that reads it recognizes satisfaction after the fact; it does not recommend anything.
- The average rating falls from 4.04 in the training period to 3.75 in the test period.

This is why the project moved from recommending products to explaining decisions.

## How it works

The drawing shows the claims module. The two steps after "All reasons" belong to the shared core.

```mermaid
flowchart LR
    A[Claim file] --> B[Coverage rules]
    A --> C[Expected amount model]
    B --> D[Suggested decision]
    C --> D
    D --> E[All reasons]
    E --> F[Apply the fix and re-run]
    F --> G[Expert view]
    F --> H[Insured view]
```

| Part | File |
|---|---|
| Shared core: all reasons, fixes, re-run | `src/core/explain.py` |
| Claims rules, decision and fixes | `src/claims/engine.py` |
| Claims module connected to the core | `src/claims/explain.py` |
| Synthetic claims and price history | `src/claims/synthetic.py` |
| Expected amount model | `src/claims/amount_model.py` |
| Measurements | `src/claims/evaluate.py` |
| Browser demo, with a JavaScript copy of the claims engine | `demo/index.html`, `demo/engine.js` |
| Draft profitability module | `drafts/profitability.py` |
| Tests that every module must pass | `tests/core/test_module_contract.py` |
| Amazon analysis | `notebooks/01_EDA_v3.6_.ipynb`, `scripts/amazon_signal_check.py` |

### Adding a module

A module gives the core four things: a name, a function that decides, a function that applies a fix, and the order of the fixes.

```python
from src.core.explain import Module, explain

module = Module("claims", decide, apply_fix, ("belge", "mukerrer", "bekleme", "limit"))
result = explain(module, case)
result.decision.reasons   # every reason
result.path               # verified, insufficient, no_path or not_needed
```

The reasoning behind this split is in [`docs/architecture/0001-shared-core.md`](docs/architecture/0001-shared-core.md).

## Where the data goes

Claims contain health data, so the project follows one rule: the core must work without sending a claim to an outside service.

- The rules, the amount model and the demo run on the user's own machine. A test checks that the demo makes no outside requests.
- No language model is used today. If one is added, for example to read documents, it has to be optional and replaceable, so that an institution can run it inside its own environment.

This is a design rule, not a statement of legal compliance.

## Reproduce the results

```bash
git clone https://github.com/nazliozgur/xai-personalization-framework.git
cd xai-personalization-framework
pip install -r requirements-claims.txt

python -m pytest tests                 # core, modules, data and model
python -m src.claims.export_demo       # prints the numbers above, writes demo/data.js
python -m tests.claims.parity          # Python and browser engines agree (needs Node.js)
```

For the Amazon table, download `All_Beauty.jsonl` from the [dataset page](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023) and run `python scripts/amazon_signal_check.py All_Beauty.jsonl`.

## Where the v3.6 design stands

The original design was much wider than the current code. This table shows what exists today.

| v3.6 idea | Today |
|---|---|
| Separate views for experts and end users | Working in the claims demo |
| "What should change?" explanations | Working in the claims demo, checked by re-running the decision |
| Data analysis and proxy labels on Amazon reviews | Done; the risk scores in the notebook need a review |
| Feature engineering | Written and run on the full category; not published until the frequency features are fixed |
| SHAP fidelity, DiCE counterfactuals, decision tree baseline | Early code in `src/`, untested; the fidelity check omits the SHAP base value |
| Streamlit dashboard | Not runnable, two view files are missing; replaced by the browser demo for now |
| Bias and drift monitoring | Planned |
| Online feature store, automatic retraining, transfer between sectors | Postponed, not needed to answer the main question |

## Next steps

- [x] Claim rules, full explanations and browser demo on synthetic data
- [x] Work list, claim page, expert decision and history in the demo
- [x] Draft second module on the same core
- [x] Shared core moved out of the claims module, both modules pass the same tests
- [ ] Repair the Amazon chapter: frequency features, fidelity check, missing dashboard files
- [ ] Look for the smallest set of fixes that is enough
- [ ] Reading claim documents and showing the evidence behind each field
- [ ] Bias and drift checks
- [ ] A small test with people: do they understand the explanation and act on it correctly?

## Limits

- The explanation lists every reason and asks for all of them to be fixed. Sometimes fewer would do: in 32 of the 2,692 claims above, one fix also removed another reason.
- Synthetic data can show that the logic works. It cannot show an effect in real life.
- The insurance plan, bank costs and rules are simplified and do not represent any company's product.
- A waiting period in an explanation is never advice to delay treatment.

## References

- Phillips, P. J. et al. (2020). [Four Principles of Explainable Artificial Intelligence](https://www.nist.gov/publications/four-principles-explainable-artificial-intelligence). NIST IR 8312. Used as a guide for the design.
- [Right Reason, Wrong Advice](https://arxiv.org/abs/2611.21545) (2026), arXiv preprint. The reason for testing explanations by their outcome.
- Lundberg, S. M. and Lee, S.-I. (2017). [A Unified Approach to Interpreting Model Predictions](https://arxiv.org/abs/1705.07874). NeurIPS.
- Hou, Y. et al. (2024). [Bridging Language and Items for Retrieval and Recommendation](https://arxiv.org/abs/2403.03952). Source of the Amazon Reviews 2023 dataset.
- Zinkevich, M. [Rules of Machine Learning](https://developers.google.com/machine-learning/guides/rules-of-ml). Rule 32 is about training and serving skew.

The wider reading list is in [`docs/references`](docs/references/XAI_GLOBAL_FRAMEWORK_BIBLIOGRAPHY.md).

## Contact

**Nazlı Özgür**, business analyst working on explainable AI and data
[LinkedIn](https://www.linkedin.com/in/nazliozgurr/) · [GitHub](https://github.com/nazliozgur) · nazliozgurr@icloud.com

Questions and suggestions are welcome through GitHub issues. Released under the [MIT License](LICENSE).
