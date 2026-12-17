#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
trap 'rm -f results/calibration_receipt.json results/xml_calibration_receipt.json' EXIT
echo "[1/3] Running 24+24 unit calibration suite..."
python3 benchmark/calibration.py
echo "[2/3] Running 20+20 end-to-end JATS XML mutation suite..."
python3 benchmark/xml_mutation_calibration.py
echo "[3/3] Checking live calibration receipts, public results, & hygiene invariants..."
python3 - <<'PY'
import json, re
from pathlib import Path


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise SystemExit(f"VERIFICATION FAILED: {msg}")


unit_rcpt = Path("results/calibration_receipt.json")
xml_rcpt = Path("results/xml_calibration_receipt.json")
try:
    unit = json.loads(unit_rcpt.read_text(encoding="utf-8"))
    xml = json.loads(xml_rcpt.read_text(encoding="utf-8"))
    require(
        unit.get("gate_passed") is True
        and unit.get("planted_faults_total") == 24
        and unit.get("planted_faults_caught") == 24
        and unit.get("clean_controls_total") == 24
        and unit.get("clean_controls_false_positives") == 0,
        f"Unit calibration failed: {unit}",
    )
    require(
        xml.get("gate_passed") is True
        and xml.get("xml_faults_total") == 20
        and xml.get("xml_faults_caught") == 20
        and xml.get("xml_controls_total") == 20
        and xml.get("xml_controls_false_positives") == 0,
        f"XML calibration failed: {xml}",
    )
finally:
    for p in (unit_rcpt, xml_rcpt):
        if p.exists():
            p.unlink()

res = json.loads(Path("results/b2_results.json").read_text(encoding="utf-8"))
require(res["formal_verification"]["formalgen_passed"] is True, "formalgen_passed != True")
require(res["kill_gate_verdict"]["all_passed"] is True, "kill_gate_verdict.all_passed != True")
require(res["stage_flow"]["per_family"]["overall_union"]["hard_unsat_k"] == 60, "overall hard_unsat_k != 60")
require(res["stage_flow"]["per_family"]["overall_union"]["retained_n"] == 244, "overall retained_n != 244")
require(res["materiality_strict_excess"]["total_material_unique_papers"] == 18, "total_material_unique_papers != 18")
for path_str in ("results/b2_results.json", "results/figure_distributions.json", "paper/paper_data.json"):
    raw = Path(path_str).read_text(encoding="utf-8")
    require(not re.search(r"PMC[0-9]{5,}", raw), f"PMCID leak detected in {path_str}")
print("ALL PUBLIC VERIFICATION CHECKS PASSED.")
PY
