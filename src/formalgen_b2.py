#!/usr/bin/env python3
"""B2 Optics Statcheck unmodified upstream FormalGen (84c9d2a5) static_maps certificate."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.environ.get("FORMALGEN_BRIDGE_DIR", "./vendor/formalgen_bridge"))
from fgo.verify import make_source_record, run_formalgen_verify

OUT_DIR = Path("./receipts/formalgen_cert")


def build_b2_formalgen_case() -> tuple[dict, dict, dict, dict]:
    excerpt = (
        "B2 Optics Statcheck Verification Kernel (SI Units: 1/m, 1): "
        "(1) Spherocylindrical transposition maps (S, C) in 1/m to transposed prescription "
        "(S_t, C_t) = (S + C, -C) in 1/m, preserving spherical equivalent SE = S + C/2. "
        "(2) Bland-Altman parametric 95% Limits of Agreement map mean bias mu (1/m), "
        "standard deviation sigma >= 0 (1/m), and multiplier k in [1.88, 2.27] (1) to lower and upper "
        "limits lo = mu - k*sigma and hi = mu + k*sigma, whose midpoint (lo + hi)/2 equals mu "
        "independently of k and sigma."
    )
    source = make_source_record("b2_optics_statcheck_kernels", excerpt)
    objects = [
        {
            "name": "rx_and_agreement_inputs",
            "scale": "Spherocylindrical refraction and Bland-Altman summary statistics",
            "fields": {"S": "1/m", "C": "1/m", "mu": "1/m", "sigma": "1/m"},
            "bounds": {"S": ["-inf", "inf"], "C": ["-inf", "inf"], "mu": ["-inf", "inf"], "sigma": [0, "inf"]},
            "conditions": ["sigma >= 0"],
        },
        {
            "name": "transposed_and_loa",
            "scale": "Transposed spherocylindrical form and parametric 95% limits of agreement",
            "fields": {"S_t": "1/m", "C_t": "1/m", "lo": "1/m", "hi": "1/m"},
            "bounds": {"S_t": ["-inf", "inf"], "C_t": ["-inf", "inf"], "lo": ["-inf", "inf"], "hi": ["-inf", "inf"]},
            "conditions": ["hi >= lo"],
        },
        {
            "name": "invariant_audit_targets",
            "scale": "Spherical equivalent and Bland-Altman midpoint invariants",
            "fields": {"SE": "1/m", "mid": "1/m"},
            "bounds": {"SE": ["-inf", "inf"], "mid": ["-inf", "inf"]},
            "conditions": [],
        },
    ]
    params = {
        "k": {"unit": "1", "bounds": [1.88, 2.27], "sign": "positive"},
    }
    param_conds = ["k >= 47/25", "k <= 227/100"]
    candidate = {
        "objects": objects,
        "params": params,
        "conditions": param_conds,
        "maps": [
            {
                "name": "f_transpose_and_loa",
                "src": "rx_and_agreement_inputs",
                "dst": "transposed_and_loa",
                "assignments": {
                    "S_t": "S + C",
                    "C_t": "-C",
                    "lo": "mu - k * sigma",
                    "hi": "mu + k * sigma",
                },
                "evidence": ["e_trans_loa"],
            },
            {
                "name": "f_audit_invariants",
                "src": "transposed_and_loa",
                "dst": "invariant_audit_targets",
                "assignments": {
                    "SE": "S_t + C_t / 2",
                    "mid": "(lo + hi) / 2",
                },
                "evidence": ["e_invariants"],
            },
        ],
        "path": ["f_transpose_and_loa", "f_audit_invariants"],
        "routes": [],
    }
    reference = {
        "objects": objects,
        "params": params,
        "conditions": param_conds,
        "src": "rx_and_agreement_inputs",
        "dst": "invariant_audit_targets",
        "path": ["f_transpose_and_loa", "f_audit_invariants"],
        "outputs": {
            "SE": "S + C / 2",
            "mid": "mu",
        },
    }
    proofs = {
        "helpers": [],
        "proofs": {
            "LeanStaticComposition.preserves_map_0": (
                "simp only [ValidParameters, ValidO1, ValidO2, map_0] at hp hx ⊢\n"
                "have hmul : 0 ≤ p.c0 * x.c3 := mul_nonneg (by linarith [hp.2.2.1]) hx.1\n"
                "linarith"
            ),
            "LeanStaticComposition.nonempty_O1": (
                "refine ⟨⟨196 / 100⟩, ⟨-1, -3, 1 / 10, 1 / 2⟩, ?_⟩\n"
                "norm_num [ValidParameters, ValidO1]"
            ),
            "LeanStaticComposition.candidate_equals_reference": (
                "simp only [Candidate, FrozenReference, map_0, map_1]\n"
                "ext <;> ring"
            ),
        },
    }
    return candidate, reference, source, proofs


def main():
    candidate, reference, source, proofs = build_b2_formalgen_case()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    res = run_formalgen_verify(candidate, reference, source, "static_maps", OUT_DIR, proofs=proofs)
    print(json.dumps(res, indent=2))
    assert res.get("status") == "passed" and res.get("accepted") is True, f"FormalGen verify failed: {res}"
    print("B2_FORMALGEN_CERT_ACCEPTED_OK")


if __name__ == "__main__":
    main()
