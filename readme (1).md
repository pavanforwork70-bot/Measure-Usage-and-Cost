# Measure Usage and Cost (SWYNEX Cloud Computing Internship — Task 03)

## 1. Project Overview
This project completes **Task 03 (Measure usage and cost)** using the 24 fictional practice records from `practice-data.csv`. It calculates estimated usage costs, evaluates spending against documented **budget limits** with an **80% early-warning threshold**, and outputs a **Cost worksheet** (`cost-worksheet.csv`) plus validation evidence (`validation-template.csv`).

---

## 2. Cost Summary & Budget Limits

**Formula:** `estimated_cost = storage_gb × unit_cost` *(fictional cost units)*

| Scope | Records | Requests | Storage (GB) | Estimated Cost | Budget Limit | 80% Warning | % Used | Status |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| **`local`** | 11 | 51,163 | 62 | **1,468** | 2,000 | 1,600 | 73.4% | **OK** |
| **`preview`** | 13 | 60,594 | 102 | **2,941** | 3,500 | 2,800 | 84.0% | **WARNING** |
| **Grand Total** | **24** | **111,757** | **164** | **4,409** | **5,000** | **4,000** | **88.2%** | **WARNING** |

### Cost Breakdown by Component
| Component | Records | Requests | Storage (GB) | Estimated Cost |
| :--- | ---: | ---: | ---: | ---: |
| **`storage`** | 10 | 48,852 | 71 | **1,988** |
| **`network`** | 7 | 29,699 | 54 | **1,448** |
| **`compute`** | 7 | 33,206 | 39 | **973** |

---

## 3. Documented Assumptions & Rules
- **Budget buffer (~20%):** Limits were set by adding ~20% headroom above measured baseline spend and rounding cleanly (`local`: `1,468 → 2,000`; `preview`: `2,941 → 3,500`; `total`: `4,409 → 5,000`).
- **80% Warning Threshold:** Standard early-alert rule (`0.80 × budget_limit`):
  - `< 80%` → `OK`
  - `80% – 100%` → `WARNING`
  - `> 100%` → `OVER_BUDGET`
- **No silent defaults:** Blank or missing values are rejected rather than replaced with `0`.
- **Allowed inputs:** `component` in `{network, compute, storage}`, `environment` in `{local, preview}`, `requests >= 0`, `storage_gb > 0`, `unit_cost > 0`.

---

## 4. Original-to-Output Workflow (How to Reproduce)
Put `measure_cost.py` and `practice-data.csv` in the same folder, then run:
```bash
python measure_cost.py
```
This script generates:
1. `cost-worksheet.csv` — All 24 priced rows plus `SUBTOTAL_LOCAL`, `SUBTOTAL_PREVIEW`, and `GRAND_TOTAL`.
2. `working-output.json` — Structured summary totals and budget status.
3. `validation-template.csv` — Filled `T01`, `T02`, and `T03` validation results.

---

## 5. Validation Evidence (`validation-template.csv`)

| Test ID | Test Case | Expected Result | Observed Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **T01** | Normal input | All 24 records priced with 0 errors; budget status evaluated. | Priced 24/24 records (`local`: 1,468 OK, `preview`: 2,941 WARNING, `total`: 4,409 WARNING). | **PASS** |
| **T02** | Missing or empty input *(synthetic)* | Blank `storage_gb` or `unit_cost` rejected without defaulting to `0`. | Rejected 2/2 synthetic rows (`storage_gb=''`, `unit_cost=''`). | **PASS** |
| **T03** | Constraint violation *(synthetic)* | Negative `storage_gb` rejected; cost spike above 3,500 flagged `OVER_BUDGET`. | Blocked negative `storage_gb=-5`; flagged `150 × 30 = 4,500` as `OVER_BUDGET` (128.6% of `preview` limit). | **PASS** |

*(Note: Synthetic test cases for T02 and T03 are explicitly labeled inside `measure_cost.py`.)*

---

## 6. Limitations
- **Fictional units:** `unit_cost` and `estimated_cost` represent simulated practice units, not real currency or live cloud pricing.
- **Usage formula:** Cost is modeled as `storage_gb × unit_cost` only; real cloud billing also charges separately for compute hours, requests, and egress bandwidth.
- **Static check:** Runs locally against `practice-data.csv` without connecting to live cloud billing APIs.
