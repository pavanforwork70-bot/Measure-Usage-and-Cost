"""
SWYNEX Cloud Computing Internship — Task 03: Measure Usage and Cost
Original-to-Output Cost Estimation, Budget Check & Validation Script
(Zero External Dependencies)

Purpose:
  1. Read practice-data.csv (24 fictional records) without silently replacing
     missing or blank values.
  2. Calculate estimated_cost = storage_gb * unit_cost for every record.
  3. Group usage and cost by environment (local, preview) and component
     (network, compute, storage), and compare against documented budget limits
     with an 80% early-warning threshold.
  4. Write deliverables:
       - cost-worksheet.csv
       - working-output.json
       - validation-template.csv (T01, T02, T03)

Usage:
  python measure_cost.py
"""

import csv
import json
from collections import defaultdict
from pathlib import Path

REQUIRED_FIELDS = ["component", "environment", "requests", "storage_gb", "unit_cost"]
ALLOWED_COMPONENTS = {"network", "compute", "storage"}
ALLOWED_ENVIRONMENTS = {"local", "preview"}

# Documented budget assumptions (~20% headroom above baseline, rounded cleanly)
BUDGET_LIMITS = {
    "local": 2000,    # 80% warning at 1,600
    "preview": 3500,  # 80% warning at 2,800
    "total": 5000,    # 80% warning at 4,000
}
WARNING_RATIO = 0.80


def budget_status(spend: int, limit: int) -> tuple[str, float]:
    """Return (status_label, pct_of_limit) for a given spend and budget limit."""
    pct = round((spend / limit) * 100, 1)
    warning_threshold = limit * WARNING_RATIO
    if spend > limit:
        return "OVER_BUDGET", pct
    if spend >= warning_threshold:
        return "WARNING", pct
    return "OK", pct


def validate_and_price(row: dict, row_num: int) -> tuple[bool, str, dict | None]:
    """Validate a single record and compute estimated_cost without silent defaults."""
    for field in REQUIRED_FIELDS:
        val = row.get(field)
        if val is None or str(val).strip() == "":
            return False, f"Row {row_num}: Missing or empty value for '{field}'", None

    component = str(row["component"]).strip().lower()
    environment = str(row["environment"]).strip().lower()

    if component not in ALLOWED_COMPONENTS:
        return False, f"Row {row_num}: Invalid component '{component}'", None
    if environment not in ALLOWED_ENVIRONMENTS:
        return False, f"Row {row_num}: Disallowed environment '{environment}'", None

    try:
        requests = int(row["requests"])
        storage_gb = int(row["storage_gb"])
        unit_cost = int(row["unit_cost"])
    except ValueError as exc:
        return False, f"Row {row_num}: Non-integer numeric value ({exc})", None

    if requests < 0:
        return False, f"Row {row_num}: Constraint violation: requests ({requests}) cannot be negative", None
    if storage_gb <= 0:
        return False, f"Row {row_num}: Constraint violation: storage_gb ({storage_gb}) must be > 0", None
    if unit_cost <= 0:
        return False, f"Row {row_num}: Constraint violation: unit_cost ({unit_cost}) must be > 0", None

    estimated_cost = storage_gb * unit_cost
    env_limit = BUDGET_LIMITS[environment]
    row_share_pct = round((estimated_cost / env_limit) * 100, 1)

    priced = {
        "row_id": row_num,
        "component": component,
        "environment": environment,
        "requests": requests,
        "storage_gb": storage_gb,
        "unit_cost": unit_cost,
        "estimated_cost": estimated_cost,
        "env_budget_limit": env_limit,
        "pct_of_env_budget": row_share_pct,
        "row_status": "OVER_BUDGET" if estimated_cost > env_limit else "WITHIN_LIMIT",
    }
    return True, "OK", priced


def locate_input_csv(base_dir: Path) -> Path:
    candidates = [
        base_dir / "practice-data.csv",
        Path("/working_dir/c_b20a4b91df5c7ebf/user_uploaded_files/ttl=63d/user_uploaded/practice-data.csv"),
    ]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError("practice-data.csv not found in script folder.")


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    input_csv = locate_input_csv(base_dir)

    with open(input_csv, newline="", encoding="utf-8") as f:
        raw_rows = list(csv.DictReader(f))

    # --- T01: Normal input (24 records from practice-data.csv) ---
    priced_rows = []
    t01_errors = []
    for idx, row in enumerate(raw_rows, start=1):
        ok, msg, priced = validate_and_price(row, idx)
        if ok and priced is not None:
            priced_rows.append(priced)
        else:
            t01_errors.append(msg)

    # Summarize by environment and by component
    by_env = defaultdict(lambda: {"record_count": 0, "requests": 0, "storage_gb": 0, "estimated_cost": 0})
    by_comp = defaultdict(lambda: {"record_count": 0, "requests": 0, "storage_gb": 0, "estimated_cost": 0})

    for r in priced_rows:
        for group, key in ((by_env, r["environment"]), (by_comp, r["component"])):
            g = group[key]
            g["record_count"] += 1
            g["requests"] += r["requests"]
            g["storage_gb"] += r["storage_gb"]
            g["estimated_cost"] += r["estimated_cost"]

    grand_total_cost = sum(r["estimated_cost"] for r in priced_rows)
    grand_total_requests = sum(r["requests"] for r in priced_rows)
    grand_total_storage = sum(r["storage_gb"] for r in priced_rows)

    env_summary = {}
    for env in sorted(ALLOWED_ENVIRONMENTS):
        stats = dict(by_env[env])
        limit = BUDGET_LIMITS[env]
        status, pct = budget_status(stats["estimated_cost"], limit)
        stats.update({
            "budget_limit": limit,
            "warning_threshold_80pct": int(limit * WARNING_RATIO),
            "pct_of_budget": pct,
            "budget_status": status,
        })
        env_summary[env] = stats

    total_status, total_pct = budget_status(grand_total_cost, BUDGET_LIMITS["total"])

    # --- Write cost-worksheet.csv ---
    worksheet_path = base_dir / "cost-worksheet.csv"
    worksheet_fields = [
        "row_id",
        "component",
        "environment",
        "requests",
        "storage_gb",
        "unit_cost",
        "estimated_cost",
        "env_budget_limit",
        "pct_of_env_budget",
        "row_status",
    ]
    with open(worksheet_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=worksheet_fields)
        writer.writeheader()
        writer.writerows(priced_rows)
        # Summary rows at the bottom for easy spreadsheet review
        for env in sorted(ALLOWED_ENVIRONMENTS):
            s = env_summary[env]
            writer.writerow({
                "row_id": f"SUBTOTAL_{env.upper()}",
                "component": "ALL",
                "environment": env,
                "requests": s["requests"],
                "storage_gb": s["storage_gb"],
                "unit_cost": "",
                "estimated_cost": s["estimated_cost"],
                "env_budget_limit": s["budget_limit"],
                "pct_of_env_budget": s["pct_of_budget"],
                "row_status": s["budget_status"],
            })
        writer.writerow({
            "row_id": "GRAND_TOTAL",
            "component": "ALL",
            "environment": "ALL",
            "requests": grand_total_requests,
            "storage_gb": grand_total_storage,
            "unit_cost": "",
            "estimated_cost": grand_total_cost,
            "env_budget_limit": BUDGET_LIMITS["total"],
            "pct_of_env_budget": total_pct,
            "row_status": total_status,
        })

    # --- T02: Missing or empty input (clearly labeled synthetic example) ---
    synthetic_missing = [
        {"component": "storage", "environment": "preview", "requests": "6694", "storage_gb": "", "unit_cost": "30"},
        {"component": "compute", "environment": "local", "requests": "4130", "storage_gb": "3", "unit_cost": ""},
    ]
    t02_errors = []
    for idx, row in enumerate(synthetic_missing, start=1):
        ok, msg, _ = validate_and_price(row, idx)
        if not ok:
            t02_errors.append(msg)

    # --- T03: Constraint violation (clearly labeled synthetic example) ---
    # Case A: negative storage_gb; Case B: single preview row exceeding preview budget (3,500)
    synthetic_neg = {"component": "storage", "environment": "local", "requests": "500", "storage_gb": "-5", "unit_cost": "25"}
    ok_neg, msg_neg, _ = validate_and_price(synthetic_neg, 1)

    synthetic_over = {"component": "storage", "environment": "preview", "requests": "9000", "storage_gb": "150", "unit_cost": "30"}
    ok_over, _, priced_over = validate_and_price(synthetic_over, 2)
    over_status, over_pct = budget_status(priced_over["estimated_cost"], BUDGET_LIMITS["preview"]) if ok_over and priced_over else ("ERROR", 0.0)

    t03_pass = (not ok_neg) and (over_status == "OVER_BUDGET")

    validation_rows = [
        {
            "test_id": "T01",
            "test_case": "Normal input",
            "expected": "All 24 records priced (storage_gb * unit_cost) with 0 errors; budget status evaluated (local OK, preview & total WARNING at >=80%).",
            "observed": (
                f"Priced {len(priced_rows)}/24 records with {len(t01_errors)} errors. "
                f"local={env_summary['local']['estimated_cost']}/{BUDGET_LIMITS['local']} ({env_summary['local']['budget_status']}), "
                f"preview={env_summary['preview']['estimated_cost']}/{BUDGET_LIMITS['preview']} ({env_summary['preview']['budget_status']}), "
                f"total={grand_total_cost}/{BUDGET_LIMITS['total']} ({total_status})."
            ),
            "pass_fail": "PASS" if len(priced_rows) == 24 and len(t01_errors) == 0 else "FAIL",
            "evidence": "practice-data.csv -> measure_cost.py -> cost-worksheet.csv & working-output.json",
        },
        {
            "test_id": "T02",
            "test_case": "Missing or empty input",
            "expected": "Blank storage_gb or unit_cost is rejected without silently replacing missing values with 0.",
            "observed": f"Rejected {len(t02_errors)}/2 synthetic rows: {'; '.join(t02_errors)}",
            "pass_fail": "PASS" if len(t02_errors) == 2 else "FAIL",
            "evidence": "Synthetic missing-input test in measure_cost.py (storage_gb='', unit_cost='')",
        },
        {
            "test_id": "T03",
            "test_case": "Constraint violation",
            "expected": "Negative storage_gb is rejected and a preview cost exceeding 3,500 is flagged OVER_BUDGET.",
            "observed": (
                f"Negative storage blocked ({msg_neg}); "
                f"Synthetic spike (150 * 30 = {priced_over['estimated_cost']}) flagged {over_status} "
                f"({over_pct}% of {BUDGET_LIMITS['preview']} preview budget)."
            ),
            "pass_fail": "PASS" if t03_pass else "FAIL",
            "evidence": "Synthetic constraint & budget-spike test in measure_cost.py",
        },
    ]

    # --- Write working-output.json ---
    working_output = {
        "cost_formula": "estimated_cost = storage_gb * unit_cost (fictional cost units)",
        "warning_threshold_ratio": WARNING_RATIO,
        "budget_limits": BUDGET_LIMITS,
        "totals": {
            "total_records": len(priced_rows),
            "total_requests": grand_total_requests,
            "total_storage_gb": grand_total_storage,
            "total_estimated_cost": grand_total_cost,
            "budget_limit": BUDGET_LIMITS["total"],
            "warning_threshold_80pct": int(BUDGET_LIMITS["total"] * WARNING_RATIO),
            "pct_of_budget": total_pct,
            "budget_status": total_status,
        },
        "by_environment": env_summary,
        "by_component": {k: dict(v) for k, v in sorted(by_comp.items())},
        "validation_summary": {r["test_id"]: r["pass_fail"] for r in validation_rows},
    }
    with open(base_dir / "working-output.json", "w", encoding="utf-8") as f:
        json.dump(working_output, f, indent=2)

    # --- Write validation-template.csv ---
    with open(base_dir / "validation-template.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"],
        )
        writer.writeheader()
        writer.writerows(validation_rows)

    print("Task 3 cost analysis & validation complete!")
    print(f"  local   : {env_summary['local']['estimated_cost']} / {BUDGET_LIMITS['local']} ({env_summary['local']['pct_of_budget']}%) -> {env_summary['local']['budget_status']}")
    print(f"  preview : {env_summary['preview']['estimated_cost']} / {BUDGET_LIMITS['preview']} ({env_summary['preview']['pct_of_budget']}%) -> {env_summary['preview']['budget_status']}")
    print(f"  TOTAL   : {grand_total_cost} / {BUDGET_LIMITS['total']} ({total_pct}%) -> {total_status}")
    for r in validation_rows:
        print(f"  [{r['pass_fail']}] {r['test_id']} ({r['test_case']})")


if __name__ == "__main__":
    main()