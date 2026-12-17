#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
echo "[1/3] Running 24+24 unit calibration suite..."
python3 benchmark/calibration.py
echo "[2/3] Running 20+20 end-to-end JATS XML mutation suite..."
python3 benchmark/xml_mutation_calibration.py
echo "[3/3] Checking live calibration receipts, public results, & hygiene invariants..."
python3 - <<'PY'
import json, re
from pathlib import Path

unit_rcpt = Path("results/calibration_receipt.json")
xml_rcpt = Path("results/xml_calibration_receipt.json")
unit = json.loads(unit_rcpt.read_text(encoding="utf-8"))
xml = json.loads(xml_rcpt.read_text(encoding="utf-8"))
assert unit["gate_passed"] is True and unit["planted_faults_caught"] == 24 and unit["clean_controls_false_positives"] == 0, f"Unit calibration failed: {unit}"
assert xml["gate_passed"] is True and xml["xml_faults_caught"] == 20 and xml["xml_controls_false_positives"] == 0, f"XML calibration failed: {xml}"
unit_rcpt.unlink()
xml_rcpt.unlink()

res = json.loads(Path("results/b2_results.json").read_text(encoding="utf-8"))
assert res["formal_verification"]["formalgen_passed"] is True
assert res["kill_gate_verdict"]["all_passed"] is True
assert res["stage_flow"]["per_family"]["overall_union"]["hard_unsat_k"] == 60
assert res["stage_flow"]["per_family"]["overall_union"]["retained_n"] == 244
assert res["materiality_strict_excess"]["total_material_unique_papers"] == 18
for path_str in ("results/b2_results.json", "results/figure_distributions.json"):
    raw = Path(path_str).read_text(encoding="utf-8")
    assert not re.search(r"PMC[0-9]{5,}", raw), f"PMCID leak detected in {path_str}"
print("ALL PUBLIC VERIFICATION CHECKS PASSED.")
PY
