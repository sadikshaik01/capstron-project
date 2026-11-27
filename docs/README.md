# Study Guide & Complete Project Documentation (`docs/`)

Welcome! This documentation is written specifically for a **final-year B.Tech CSE student** to understand every concept, file, formula, graph, test, and viva question in **KLCAP-2026-00160** from the ground up.

> **Note:** Existing deliverable reports (`D1_*` through `D7_*`, `architecture.md`, `dataset_card.md`, etc.) are preserved untouched.

---

## Recommended Study Order

### Stage 1 — Big Picture & Concepts (Read First)
1. [01_Project_Overview.md](01_Project_Overview.md) — Plain-English summary of what this project does and why it matters.
2. [02_Problem_Statement_and_Objectives.md](02_Problem_Statement_and_Objectives.md) — Why traditional ML fails under budgets and our O1–O5 objectives.
3. [03_Project_Title_Explanation.md](03_Project_Title_Explanation.md) — Word-by-word breakdown of the official title mapped to code.
4. [04_System_Architecture.md](04_System_Architecture.md) — Layered architecture and how all modules connect.

### Stage 2 — Data & Algorithms
5. [05_Dataset_Explanation.md](05_Dataset_Explanation.md) — UCI Bank Marketing (`45,211 × 17`), every feature, and `duration` leakage.
6. [06_Data_Preprocessing.md](06_Data_Preprocessing.md) — `64/16/20` stratified split, train-only `ColumnTransformer`, and 50 encoded features.
7. [07_Algorithms_and_Methodology.md](07_Algorithms_and_Methodology.md) — Random Forest, Extra Trees, Logistic Regression, and FLAML baseline.
8. [08_Multi_Fidelity_Optimization.md](08_Multi_Fidelity_Optimization.md) — Successive Halving (`12.5% → 25% → 50% → 100%`) and early stopping.
9. [09_Pareto_and_Model_Selection.md](09_Pareto_and_Model_Selection.md) — Pareto dominance, feasibility constraints, and knee-point selection.
10. [10_Explainability_and_Carbon_Analysis.md](10_Explainability_and_Carbon_Analysis.md) — Permutation importance, F1 threshold tuning, and TDP energy/carbon proxy.

### Stage 3 — Engineering, Math & Results
11. [11_Source_Code_Walkthrough.md](11_Source_Code_Walkthrough.md) — File-by-file walkthrough of `src/`, `scripts/`, and `configs/`.
12. [12_Backend_Frontend_API_Database.md](12_Backend_Frontend_API_Database.md) — REST API endpoints, SQLite tables, and 14-page dashboard.
13. [13_Results_and_Graph_Explanation.md](13_Results_and_Graph_Explanation.md) — How to read every dashboard graph and honest KPI-1..6 status.
14. [14_Mathematical_Concepts.md](14_Mathematical_Concepts.md) — Every formula with symbols, numerical examples, and code locations.

### Stage 4 — Testing, Live Demo & Viva Prep
15. [15_Testing_and_Troubleshooting.md](15_Testing_and_Troubleshooting.md) — 20-step practical testing checklist and common fixes.
16. [16_Project_Demonstration_Guide.md](16_Project_Demonstration_Guide.md) — Exact click-by-click faculty demo script.
17. [17_Viva_Questions_and_Answers.md](17_Viva_Questions_and_Answers.md) — Basic, intermediate, and tough faculty questions with spoken & technical answers.
18. [18_Limitations_and_Future_Scope.md](18_Limitations_and_Future_Scope.md) — Honest limitations (KPI-1, RAPL on Windows, single-run latency) and next steps.
19. [19_Complete_Project_Workflow.md](19_Complete_Project_Workflow.md) — End-to-end 20-stage trace from raw CSV to live prediction.
