# Installation Guide

## Prerequisites

- Windows PowerShell and Python 3.11 or later.
- A local checkout containing the bundled `bank/bank-full.csv` file.
- Internet access only if packages are not already installed.

## Setup

```powershell
cd C:\bank+marketing
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Verify

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\run_acceptance.py --output results\acceptance\acceptance_report_current.json
```

The acceptance command currently returns a nonzero code because historical
evidence is not independent acceptance evidence. Do not treat that as a reason
to alter thresholds or skip tests.

## Run the application

```powershell
.\.venv\Scripts\python.exe scripts\run_dashboard.py
```

Open `http://127.0.0.1:8000/`. The dashboard should display live values and
explicit unavailable/error states; it must not be used to infer acceptance
status without the generated report.
