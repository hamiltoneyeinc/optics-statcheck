#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
echo "[1/3] Running 24+24 unit calibration suite..."
python3 benchmark/calibration.py
echo "[2/3] Running 20+20 end-to-end JATS XML mutation suite..."
python3 benchmark/xml_mutation_calibration.py
echo "[3/3] Checking public results & hygiene invariants..."
python3 - <<'PY'
import json, re
from pathlib import Path
res = json.loads(Path("results/b2_results.json").read_text())
assert res["formal_verification"]["formalgen_passed"] is True
assert res["kill_gate_verdict"]["all_passed"] is True
assert res["stage_flow"]["per_family"]["overall_union"]["hard_unsat_k"] == 60
assert res["stage_flow"]["per_family"]["overall_union"]["retained_n"] == 244
assert res["materiality_strict_excess"]["total_material_unique_papers"] == 18
raw = Path("results/b2_results.json").read_text()
assert not re.search(r"PMC[0-9]{5,}", raw), "PMCID leak detected"
print("ALL PUBLIC VERIFICATION CHECKS PASSED.")
PY
