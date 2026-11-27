# 01. Project Overview

## What Exactly Is This Project?
This project is a **Budget-Aware Automated Machine Learning (AutoML) Orchestrator** built for tabular binary classification on the **UCI Bank Marketing** dataset (`45,211` customer records). Its job is to automatically search through different machine learning models, stay strictly inside a user-defined time budget (such as `60` or `120` seconds), stop weak models early so compute is not wasted, and pick a final model that balances **prediction quality (ROC-AUC)** with **runtime / energy / carbon cost**.

## What Problem Does It Solve?
In traditional machine learning, a developer manually tries one model after another, guesses hyperparameters, trains every candidate on 100% of the data, and picks whichever has the highest accuracy—ignoring how long it took or how much electricity it estimatedly consumed. Under limited laptop/cloud budgets, training every weak model on the full dataset wastes time and compute.

## Real-World Analogy
Imagine hiring for a job with 12 applicants and only 60 minutes:
- **Traditional / Grid Search:** Give all 12 applicants a full 1-hour technical test (impossible in 60 minutes!).
- **Multi-Fidelity AutoML (Our Project):** Give all 12 applicants a quick 5-minute screening test (`12.5%` data), keep the top 6 for a 10-minute round (`25%` data), keep the top 3 for a deeper round (`50%` data), and evaluate the 3 finalists on the full test (`100%` data).

## Key Verified Numbers in This Repository
- **Dataset:** `bank/bank-full.csv` — `45,211` rows, `17` raw columns (`duration` excluded to prevent target leakage $\rightarrow$ `50` encoded features).
- **Split:** `64%` Train (`28,934`) / `16%` Validation (`7,234`) / `20%` Held-out Test (`9,043`).
- **Latest Controlled O3 Run (`ad02e245`, 60s budget):** `24` total evaluations (`12 → 6 → 3 → 3`), `54.82 s` runtime, Test ROC-AUC `0.79746`, TDP Energy Proxy `182.73 J`, Carbon Proxy `0.02411 gCO₂` (estimated, not measured).
- **Automated Tests:** `133` pytest tests passing.
