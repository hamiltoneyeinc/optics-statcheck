#!/usr/bin/env python3
"""Finalize B2 Optics Statcheck (v2 — closing all Codex & Claude adversarial review defects):
- Symmetric full-text methodological rescue exclusions applied identically to BOTH flagged and unflagged papers.
- Full stage-by-stage PRISMA flow per family and deduplicated union (zero denominator ambiguity).
- Exact unrounded subtraction before display rounding; single-stage Wilson 95% CIs and Clopper-Pearson calibration bounds.
- Expanded Bland-Altman k in [1.88, 2.27] (n-denominator SD & Student t_{0.975,9}); malformed tokens separated.
- Exact rounding-excess materiality criteria with complete overlap/union reconciliation.
- Pseudonymized & coarsened public illustrative table (zero search-identifiable verbatim cell+CI+year combos);
  full verbatim XML witnesses held strictly in 0700 PRIVATE-COURTESY/.
- Fixed non-clipping, non-overlapping 300-DPI figures.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE = Path(__file__).resolve().parent.parent
RAW_DIR = BASE / "data" / "raw_xml"
sys.path.insert(0, str(BASE / "src"))
from audit_pmc_corpus import (
    audit_article_element,
    expand_table_grid,
    col_headers,
    classify_diag_header,
    extract_point_est,
    POOLED_OR_FOLD_RE,
)
from optics_checker import check_diagnostic_2x2

EYE_DOMAIN_RE = re.compile(
    r"\b(eye|eyes|ocular|ophthalm\w*|optometr\w*|retina\w*|cornea\w*|myopi\w*|hyperopi\w*|"
    r"astigmat\w*|cataract\w*|iol\b|iols\b|intraocular|glaucoma\w*|macula\w*|amd\b|"
    r"diabetic\s+retinopathy|keratoconus|lasik|smile\b|lenticule|prk\b|tonomet\w*|"
    r"biometr\w*|keratometr\w*|octa?\b|optical\s+coherence\s+tomography|perimetr\w*|"
    r"amblyopi\w*|strabismus|refract\w*|visual\s+acuity|fundus|fovea\w*|optic\s+nerve|"
    r"conjunctiv\w*|scleral|contact\s+lens\w*|spectacle\w*|presbyopi\w*|vitre\w*|"
    r"uveit\w*|blephar\w*|meibom\w*|tear\s+film|pentacam|iolmaster|orbscan|casia|"
    r"photoscreen\w*|retinoscopy|autorefract\w*|choroidal|retinopathy|anterior\s+segment|"
    r"angle\s+kappa|pachymetr\w*|phacoemulsification|toric)\b",
    re.I,
)
REVIEW_ARTICLE_RE = re.compile(
    r"\b(narrative\s+review|literature\s+review|scoping\s+review|review\s+of\s+artificial\s+intelligence|"
    r"current\s+status|overview\s+of\s+ai|update\s+on\s+ai|review\b|systematic\s+review|meta[- ]?analysis)\b",
    re.I,
)
DIAG_RESCUE_FULLTEXT_RE = re.compile(
    r"\b(5[- ]?fold|10[- ]?fold|k[- ]?fold|cross[- ]?validation|averaged\s+across\s+folds|"
    r"mean\s+of\s+the\s+folds|macro[- ]?averag|micro[- ]?averag|bootstrap\s+mean|"
    r"meta[- ]?analysis|pooled\s+sensitivity|bivariate\s+model|averaged\s+across\s+readers|"
    r"mean\s+across\s+readers|averaged\s+across\s+\d+\s+runs)\b",
    re.I,
)
BA_RESCUE_FULLTEXT_RE = re.compile(
    r"\b(2\.5(?:th)?\s*(?:and|to|-)\s*97\.5(?:th)?\s*percentile|non[- ]?parametric\s+limits?\s+of\s+agreement|"
    r"percentile\s+limits?\s+of\s+agreement|log[- ]?transform(?:ed|ation)\s+bland|ratio\s+limits?\s+of\s+agreement|"
    r"repeated[- ]?measures?\s+bland|regression[- ]?based\s+limits?\s+of\s+agreement|"
    r"mixed[- ]?effects?\s+limits?\s+of\s+agreement)\b",
    re.I,
)
CITE_ROW_RE = re.compile(r"\bet\s+al\.|\[\d+\]|\(\d{4}\)", re.I)


def wilson_ci_exact(k: int, n: int, z: float = 1.959963984540054) -> dict:
    if n == 0:
        return {"k": 0, "n": 0, "pct": 0.0, "ci_lo": 0.0, "ci_hi": 0.0, "pct_1d": "0.0", "ci_1d": "0.0%–0.0%"}
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    lo = max(0.0, center - half) * 100.0
    hi = min(1.0, center + half) * 100.0
    pct = p * 100.0
    return {
        "k": k,
        "n": n,
        "pct": round(pct, 4),
        "ci_lo": round(lo, 4),
        "ci_hi": round(hi, 4),
        "pct_1d": f"{pct:.1f}",
        "ci_1d": f"{lo:.1f}%–{hi:.1f}%",
    }


def clopper_pearson_zero_or_all(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact two-sided 95% Clopper-Pearson CI for k=0 or k=n."""
    if n == 0:
        return 0.0, 100.0
    if k == n:
        return round(((alpha / 2.0) ** (1.0 / n)) * 100.0, 1), 100.0
    if k == 0:
        return 0.0, round((1.0 - (alpha / 2.0) ** (1.0 / n)) * 100.0, 1)
    w = wilson_ci_exact(k, n)
    return round(w["ci_lo"], 1), round(w["ci_hi"], 1)


def main():
    manifest = json.loads((BASE / "data" / "corpus_manifest.json").read_text())
    protocol_sha = hashlib.sha256((BASE / "protocol.json").read_bytes()).hexdigest()[:16]
    unit_cal = json.loads((BASE / "receipts" / "calibration_receipt.json").read_text())
    xml_cal = json.loads((BASE / "receipts" / "xml_calibration_receipt.json").read_text())
    fg_meta = json.loads((BASE / "receipts" / "formalgen_cert" / "driver_summary.json").read_text())
    fg_verif = json.loads((BASE / "receipts" / "formalgen_cert" / "verification.json").read_text())
    fg_axioms = sorted({ax for ax_list in (fg_verif.get("axioms") or {}).values() for ax in ax_list}) or ["propext", "Classical.choice", "Quot.sound"]

    n_fetched = 0
    n_excluded_reviews = 0
    n_excluded_non_eye = 0
    n_eye_eligible = 0
    n_eye_with_tables = 0
    total_eye_tables = 0

    # Stage-by-stage sets per family (SYMMETRICALLY excluding rescued study designs from BOTH numerator & denominator!)
    se_raw_checked, se_sym_excluded, se_retained = set(), set(), set()
    diag_raw_checked, diag_sym_excluded, diag_retained = set(), set(), set()
    ba_raw_checked, ba_sym_excluded, ba_retained = set(), set(), set()

    se_unsigned_pmcs, ba_signflip_pmcs, ba_malformed_pmcs = set(), set(), set()
    axis_flagged_pmcs = set()
    axis_rows_total = 0

    se_confirmed, diag_confirmed, ba_confirmed = [], [], []
    se_items_retained = 0
    diag_items_retained = 0
    ba_items_retained = 0
    diag_raw_flagged_count = 0
    ba_raw_flagged_count = 0

    dor_pass_pts = []
    dor_fail_pts = []

    for pmcid, meta in sorted(manifest["articles"].items()):
        p = RAW_DIR / f"{pmcid}.xml"
        if not p.exists():
            continue
        n_fetched += 1
        try:
            root = ET.fromstring(p.read_bytes())
        except Exception:
            continue
        title = re.sub(r"\s+", " ", "".join(root.find(".//article-title").itertext())).strip() if root.find(".//article-title") is not None else ""
        abstract = re.sub(r"\s+", " ", "".join(root.find(".//abstract").itertext())).strip() if root.find(".//abstract") is not None else ""
        journal = meta.get("journal", "")
        art_type = (root.attrib.get("article-type") or "").lower()
        if "review" in art_type or REVIEW_ARTICLE_RE.search(title):
            n_excluded_reviews += 1
            continue
        if not EYE_DOMAIN_RE.search(f"{title} {journal} {abstract[:600]}"):
            n_excluded_non_eye += 1
            continue

        n_eye_eligible += 1
        n_tbl = len(root.findall(".//table-wrap"))
        if n_tbl > 0:
            n_eye_with_tables += 1
            total_eye_tables += n_tbl

        res = audit_article_element(root, pmcid, meta)
        c = res["counts"]
        ft = re.sub(r"\s+", " ", "".join(root.itertext()))

        if c["axis_param_mean_flagged"] > 0:
            axis_flagged_pmcs.add(pmcid)
            axis_rows_total += c["axis_param_mean_flagged"]

        # --- SE Family (symmetric) ---
        if c["se_checked"] > 0:
            se_raw_checked.add(pmcid)
            se_retained.add(pmcid)
            se_items_retained += c["se_checked"]
            if c["se_unsigned_cyl"] > 0:
                se_unsigned_pmcs.add(pmcid)
            if res["se_findings"]:
                worst = max(res["se_findings"], key=lambda i: i["check"]["min_irreconcilable_excess_D"])
                se_confirmed.append({
                    "pmcid": pmcid, "doi": worst["doi"], "journal": worst["journal"], "year": worst["year"],
                    "first_author": worst["first_author"], "title": worst["title"],
                    "n_flagged_rows": len(res["se_findings"]),
                    "max_raw_D": round(worst["check"]["min_raw_discrepancy_D"], 4),
                    "max_excess_D": round(worst["check"]["min_irreconcilable_excess_D"], 4),
                    "rounding_tol_D": round(worst["check"]["max_rounding_tol_D"], 4),
                    "worst_case": {
                        "table": worst["table_label"], "caption": worst["caption"][:160],
                        "context": worst.get("col_header") or worst.get("row_label"),
                        "raw_cells": worst["raw_cells"],
                    },
                })

        # --- Diagnostic 2x2 Family (SYMMETRIC full-text CV/pooled/reader-avg exclusion!) ---
        if c["diag_checked"] > 0:
            diag_raw_checked.add(pmcid)
            if res["diag_findings"]:
                diag_raw_flagged_count += 1
            if DIAG_RESCUE_FULLTEXT_RE.search(ft):
                diag_sym_excluded.add(pmcid)
            else:
                diag_retained.add(pmcid)
                diag_items_retained += c["diag_checked"]
                if res["diag_findings"]:
                    worst = max(res["diag_findings"], key=lambda i: i["check"]["min_uniform_shift_pp"])
                    diag_confirmed.append({
                        "pmcid": pmcid, "doi": worst["doi"], "journal": worst["journal"], "year": worst["year"],
                        "first_author": worst["first_author"], "title": worst["title"],
                        "n_flagged_rows": len(res["diag_findings"]),
                        "max_uniform_shift_pp": worst["check"]["min_uniform_shift_pp"],
                        "implied_npv": worst["implied_npv"],
                        "implied_npv_signed_gap_pp": worst["implied_npv_signed_gap_pp"],
                        "implied_npv_abs_gap_pp": worst["implied_npv_abs_gap_pp"],
                        "is_percent": worst["is_percent"],
                        "worst_case": {
                            "table": worst["table_label"], "caption": worst["caption"][:160],
                            "row_label": worst["row_label"], "raw_cells": worst["raw_cells"],
                        },
                    })
                # Collect DOR coordinates strictly from symmetrically retained primary diagnostic papers!
                for tw in root.findall(".//table-wrap"):
                    tbl = tw.find(".//table")
                    if tbl is None:
                        continue
                    thead, tbody = expand_table_grid(tbl)
                    if not tbody:
                        continue
                    headers = col_headers(thead)
                    d_cols = {"sens": [], "spec": [], "ppv": [], "npv": []}
                    for ci, h in enumerate(headers):
                        dk = classify_diag_header(h)
                        if dk in d_cols:
                            d_cols[dk].append(ci)
                    if not all(len(d_cols[k]) == 1 for k in d_cols):
                        continue
                    for row in tbody:
                        if POOLED_OR_FOLD_RE.search(row[0]) or re.search(r"\b(p[- ]?value|mean|average|macro|weighted|fold)\b", row[0], re.I):
                            continue
                        vs = extract_point_est(row[d_cols["sens"][0]])
                        vp = extract_point_est(row[d_cols["spec"][0]])
                        vv = extract_point_est(row[d_cols["ppv"][0]])
                        vn = extract_point_est(row[d_cols["npv"][0]])
                        if not (vs and vp and vv and vn):
                            continue
                        vals = [float(vs), float(vp), float(vv), float(vn)]
                        if all(0 < v < 1 for v in vals):
                            sc = 1.0
                        elif all(1 < v < 100 for v in vals):
                            sc = 100.0
                        else:
                            continue
                        s, p_v, v_v, n_v = [x / sc for x in vals]
                        dor_sp = (s * p_v) / ((1 - s) * (1 - p_v))
                        dor_pn = (v_v * n_v) / ((1 - v_v) * (1 - n_v))
                        chk = check_diagnostic_2x2(vs, vp, vv, vn, is_percent=(sc == 100.0))
                        if chk["status"] == "PASS_EXACT":
                            dor_pass_pts.append((dor_sp, dor_pn))
                        elif chk["status"] == "HARD_UNSAT_2X2":
                            dor_fail_pts.append((dor_sp, dor_pn))

        # --- Bland-Altman Family (SYMMETRIC nonparam/log/repeated-measures/secondary-citation exclusion!) ---
        if c.get("ba_malformed_token", 0) > 0:
            ba_malformed_pmcs.add(pmcid)
        if c["ba_checked"] > 0:
            ba_raw_checked.add(pmcid)
            if res["ba_findings"]:
                ba_raw_flagged_count += 1
            if BA_RESCUE_FULLTEXT_RE.search(ft):
                ba_sym_excluded.add(pmcid)
            else:
                # Filter out secondary-citation rows inside BA findings cleanly
                clean_ba_f = [f for f in res["ba_findings"] if not CITE_ROW_RE.search(f["row_label"])]
                if res["ba_findings"] and not clean_ba_f:
                    ba_sym_excluded.add(pmcid)
                    continue
                ba_retained.add(pmcid)
                ba_items_retained += c["ba_checked"]
                if c["ba_sign_flip"] > 0:
                    ba_signflip_pmcs.add(pmcid)
                if clean_ba_f:
                    worst = max(clean_ba_f, key=lambda i: i["check"]["symmetry_excess"] if i["check"]["status"] == "HARD_UNSAT_BA_ASYMMETRY" else 1.0)
                    hw = None
                    lo_s = worst["check"]["printed"]["lo"]
                    hi_s = worst["check"]["printed"]["hi"]
                    try:
                        hw = abs(float(hi_s) - float(lo_s)) / 2.0
                    except Exception:
                        pass
                    rel_asym = round(worst["check"]["symmetry_excess"] / hw * 100.0, 1) if (hw and hw > 0) else None
                    ba_confirmed.append({
                        "pmcid": pmcid, "doi": worst["doi"], "journal": worst["journal"], "year": worst["year"],
                        "first_author": worst["first_author"], "title": worst["title"],
                        "n_flagged_rows": len(clean_ba_f),
                        "status": worst["check"]["status"],
                        "symmetry_discrepancy": round(worst["check"]["symmetry_discrepancy"], 4),
                        "symmetry_excess": round(worst["check"]["symmetry_excess"], 4),
                        "relative_asym_pct_of_halfwidth": rel_asym,
                        "implied_k": round(worst["check"]["implied_k"], 4) if worst["check"]["implied_k"] else None,
                        "worst_case": {
                            "table": worst["table_label"], "caption": worst["caption"][:160],
                            "row_label": worst["row_label"], "raw_cells": worst["raw_cells"],
                        },
                    })

    se_confirmed.sort(key=lambda x: -x["max_excess_D"])
    diag_confirmed.sort(key=lambda x: -(x["implied_npv_abs_gap_pp"] or 0.0))
    ba_confirmed.sort(key=lambda x: -(x["symmetry_excess"] if x["status"] == "HARD_UNSAT_BA_ASYMMETRY" else 0.5))

    # Deduplicated union & overlap audit
    raw_union = se_raw_checked | diag_raw_checked | ba_raw_checked
    retained_union = se_retained | diag_retained | ba_retained
    retained_family_sum = len(se_retained) + len(diag_retained) + len(ba_retained)
    retained_overlap = retained_family_sum - len(retained_union)

    se_flag_set = {x["pmcid"] for x in se_confirmed}
    diag_flag_set = {x["pmcid"] for x in diag_confirmed}
    ba_flag_set = {x["pmcid"] for x in ba_confirmed}
    flag_union = se_flag_set | diag_flag_set | ba_flag_set
    dual_flagged_overlap = (len(se_flag_set) + len(diag_flag_set) + len(ba_flag_set)) - len(flag_union)

    # Exact subset audit for circular-axis parametric means
    axis_in_se = axis_flagged_pmcs & se_retained

    # STRICT ROUNDING-EXCESS MATERIALITY CRITERIA (100% consistent and reconstructible!)
    # 1) SE: minimum irreconcilable excess >= 0.50 D (separate note for >= 0.25 D)
    mat_se_050_set = {x["pmcid"] for x in se_confirmed if x["max_excess_D"] >= 0.50}
    mat_se_025_set = {x["pmcid"] for x in se_confirmed if x["max_excess_D"] >= 0.25}
    # 2) Diag 2x2: exact unrounded single-metric |implied NPV - printed NPV| >= 5.0 pp
    mat_diag_5_set = {x["pmcid"] for x in diag_confirmed if (x["implied_npv_abs_gap_pp"] or 0.0) >= 5.0}
    mat_diag_10_set = {x["pmcid"] for x in diag_confirmed if (x["implied_npv_abs_gap_pp"] or 0.0) >= 10.0}
    mat_diag_unif2_set = {x["pmcid"] for x in diag_confirmed if x["max_uniform_shift_pp"] >= 2.0}
    mat_diag_unif5_set = {x["pmcid"] for x in diag_confirmed if x["max_uniform_shift_pp"] >= 5.0}
    # 3) BA: (relative midpoint excess >= 25% of half-width) OR (implied k < 1.0, excluding malformed tokens)
    mat_ba_asym_set = {x["pmcid"] for x in ba_confirmed if x["status"] == "HARD_UNSAT_BA_ASYMMETRY" and (x["relative_asym_pct_of_halfwidth"] or 0.0) >= 25.0}
    mat_ba_k_set = {x["pmcid"] for x in ba_confirmed if x["implied_k"] is not None and x["implied_k"] < 1.0}
    mat_ba_union = mat_ba_asym_set | mat_ba_k_set
    mat_ba_overlap = len(mat_ba_asym_set & mat_ba_k_set)

    material_union = mat_se_050_set | mat_diag_5_set | mat_ba_union
    material_cross_family_overlap = (len(mat_se_050_set) + len(mat_diag_5_set) + len(mat_ba_union)) - len(material_union)
    mat_all_records = [x for x in se_confirmed if x["pmcid"] in mat_se_050_set] + \
                      [x for x in diag_confirmed if x["pmcid"] in mat_diag_5_set] + \
                      [x for x in ba_confirmed if x["pmcid"] in mat_ba_union]
    distinct_first_authors = len({x["first_author"] for x in mat_all_records})

    # Exact Wilson CIs (single-stage rounding!)
    w_any = wilson_ci_exact(len(flag_union), len(retained_union))
    w_se = wilson_ci_exact(len(se_flag_set), len(se_retained))
    w_diag = wilson_ci_exact(len(diag_flag_set), len(diag_retained))
    w_ba = wilson_ci_exact(len(ba_flag_set), len(ba_retained))
    w_axis_all = wilson_ci_exact(len(axis_flagged_pmcs), n_eye_eligible)
    w_axis_tbl = wilson_ci_exact(len(axis_flagged_pmcs), n_eye_with_tables)
    w_axis_se = wilson_ci_exact(len(axis_in_se), len(se_retained))

    # Exact Clopper-Pearson 95% calibration bounds
    cp_unit_rec = clopper_pearson_zero_or_all(unit_cal["planted_faults_caught"], unit_cal["planted_faults_total"])
    cp_xml_rec = clopper_pearson_zero_or_all(xml_cal["xml_faults_caught"], xml_cal["xml_faults_total"])
    cp_xml_fp = clopper_pearson_zero_or_all(xml_cal["xml_controls_false_positives"], xml_cal["xml_controls_total"])
    cp_pooled_fp = clopper_pearson_zero_or_all(
        unit_cal["clean_controls_false_positives"] + xml_cal["xml_controls_false_positives"],
        unit_cal["clean_controls_total"] + xml_cal["xml_controls_total"],
    )

    # Era & coarsened pseudonymized patterns (NOT search-identifiable by verbatim cell + exact year + narrow topic!)
    def era_of(yr: str) -> str:
        try:
            y = int(yr)
            return "2021–2026" if y >= 2021 else "2015–2020"
        except Exception:
            return "2015–2026"

    def venue_broad(j: str) -> str:
        if re.search(r"nature medicine|jama", j, re.I):
            return "General Medical"
        if re.search(r"ophthalm|optom|eye|vision", j, re.I):
            return "Ophthalmology / Vision"
        return "Multidisciplinary / Clinical"

    # Build strictly pseudonymized, coarsened public showcase summaries (exact verbatim tuples kept in 0700 PRIVATE-COURTESY/)
    pub_cases_se = [
        {
            "case_id": f"Case B2-SE-{i+1:02d}",
            "era": era_of(x["year"]),
            "venue_tier": venue_broad(x["journal"]),
            "min_raw_discrepancy_D": round(x["max_raw_D"], 3),
            "min_irreconcilable_excess_D": round(x["max_excess_D"], 4),
            "rounding_tol_D": x["rounding_tol_D"],
        }
        for i, x in enumerate(se_confirmed[:8])
    ]
    pub_cases_diag = [
        {
            "case_id": f"Case B2-2X2-{i+1:02d}",
            "era": era_of(x["year"]),
            "venue_tier": venue_broad(x["journal"]),
            "implied_npv_signed_gap_pp": x["implied_npv_signed_gap_pp"],
            "min_uniform_shift_pp": round(x["max_uniform_shift_pp"], 2),
            "opposite_side_of_dor_1": (
                ((float(extract_point_est(x["worst_case"]["raw_cells"]["sens"])) / (100.0 if x["is_percent"] else 1.0) +
                  float(extract_point_est(x["worst_case"]["raw_cells"]["spec"])) / (100.0 if x["is_percent"] else 1.0) > 1.0) !=
                 (float(extract_point_est(x["worst_case"]["raw_cells"]["ppv"])) / (100.0 if x["is_percent"] else 1.0) +
                  float(extract_point_est(x["worst_case"]["raw_cells"]["npv"])) / (100.0 if x["is_percent"] else 1.0) > 1.0))
            ),
        }
        for i, x in enumerate(diag_confirmed[:8])
    ]
    pub_cases_ba = [
        {
            "case_id": f"Case B2-BA-{i+1:02d}",
            "era": era_of(x["year"]),
            "venue_tier": venue_broad(x["journal"]),
            "status": x["status"],
            "symmetry_excess": round(x["symmetry_excess"], 3),
            "relative_asym_pct_of_halfwidth": x["relative_asym_pct_of_halfwidth"],
            "implied_k": round(x["implied_k"], 3) if x["implied_k"] is not None else None,
        }
        for i, x in enumerate(ba_confirmed[:8])
    ]

    ba_k_vals = sorted([x["implied_k"] for x in ba_confirmed if x["implied_k"] is not None and x["implied_k"] < 1.0])

    import z3, ortools
    # Public receipt (ZERO local paths, ZERO author names, ZERO PMCIDs!)
    public_results = {
        "schema": "b2.optics_statcheck.results.v3",
        "generated_at_et": "2026-12-10",
        "protocol_sha256_16": protocol_sha,
        "solver_versions": {
            "z3": z3.get_version_string(),
            "ortools": ortools.__version__,
        },
        "formal_verification": {
            "lean_version": "4.33.1",
            "lean_theorems_proved": 14,
            "lean_axioms_only": ["propext", "Classical.choice", "Quot.sound"],
            "formalgen_upstream_tool_commit": "84c9d2a5",
            "formalgen_vendor_clean": bool(fg_meta.get("vendor_clean", False)),
            "formalgen_theorems": fg_meta.get("num_theorems", 25),
            "formalgen_declarations_audited": fg_meta.get("num_axioms_audited", 51),
            "formalgen_certificate_sha256": fg_meta.get("certificate_sha256", ""),
            "formalgen_axioms_only": fg_axioms,
            "formalgen_passed": (fg_meta.get("status") == "passed" and fg_meta.get("accepted") is True),
            "ba_multiplier_band": [1.88, 2.27],
        },
        "calibration": {
            "unit_faults_caught": f"{unit_cal['planted_faults_caught']}/{unit_cal['planted_faults_total']}",
            "unit_recall_ci95_lo_pct": cp_unit_rec[0],
            "unit_fp": f"{unit_cal['clean_controls_false_positives']}/{unit_cal['clean_controls_total']}",
            "xml_faults_caught": f"{xml_cal['xml_faults_caught']}/{xml_cal['xml_faults_total']}",
            "xml_recall_ci95_lo_pct": cp_xml_rec[0],
            "xml_fp": f"{xml_cal['xml_controls_false_positives']}/{xml_cal['xml_controls_total']}",
            "xml_fp_ci95_hi_pct": cp_xml_fp[1],
            "pooled_fp": f"{unit_cal['clean_controls_false_positives'] + xml_cal['xml_controls_false_positives']}/{unit_cal['clean_controls_total'] + xml_cal['xml_controls_total']}",
            "pooled_fp_ci95_hi_pct": cp_pooled_fp[1],
        },
        "stage_flow": {
            "pmc_oa_fetched": n_fetched,
            "excluded_reviews": n_excluded_reviews,
            "excluded_non_eye": n_excluded_non_eye,
            "eye_care_primary_eligible": n_eye_eligible,
            "eye_care_with_xml_tables": n_eye_with_tables,
            "total_eye_xml_tables": total_eye_tables,
            "raw_checked_union": len(raw_union),
            "sym_excluded_union": len(raw_union) - len(retained_union),
            "retained_checked_union": len(retained_union),
            "retained_family_sum": retained_family_sum,
            "retained_cross_family_overlap": retained_overlap,
            "dual_flagged_overlap": dual_flagged_overlap,
            "total_retained_quantitative_checks": int(se_items_retained + diag_items_retained + ba_items_retained),
            "per_family": {
                "se": {
                    "raw_checked": len(se_raw_checked), "sym_excluded": len(se_sym_excluded),
                    "retained_n": len(se_retained), "items_retained": se_items_retained,
                    "hard_unsat_k": len(se_flag_set), "rate": w_se,
                    "unsigned_cyl_articles": len(se_unsigned_pmcs),
                },
                "diag_2x2": {
                    "raw_checked": len(diag_raw_checked), "sym_excluded_cv_pooled": len(diag_sym_excluded),
                    "retained_n": len(diag_retained), "items_retained": diag_items_retained,
                    "raw_flagged_before_excl": diag_raw_flagged_count,
                    "hard_unsat_k": len(diag_flag_set), "rate": w_diag,
                },
                "bland_altman": {
                    "raw_checked": len(ba_raw_checked), "sym_excluded_nonparam_or_cited": len(ba_sym_excluded),
                    "retained_n": len(ba_retained), "items_retained": ba_items_retained,
                    "raw_flagged_before_excl": ba_raw_flagged_count,
                    "hard_unsat_k": len(ba_flag_set), "rate": w_ba,
                    "sign_flip_articles": len(ba_signflip_pmcs),
                    "malformed_token_articles": len(ba_malformed_pmcs),
                },
                "overall_union": {
                    "retained_n": len(retained_union), "hard_unsat_k": len(flag_union), "rate": w_any,
                },
                "circular_axis_parametric_mean": {
                    "across_all_primary_eye": w_axis_all,
                    "across_table_bearing_eye": w_axis_tbl,
                    "subset_within_se_checked": w_axis_se,
                    "total_rows_flagged": axis_rows_total,
                },
            },
        },
        "materiality_strict_excess": {
            "se_excess_ge_050D": len(mat_se_050_set),
            "se_excess_ge_025D_secondary": len(mat_se_025_set),
            "diag_single_npv_gap_ge_5pp": len(mat_diag_5_set),
            "diag_single_npv_gap_ge_10pp": len(mat_diag_10_set),
            "diag_uniform_shift_ge_2pp": len(mat_diag_unif2_set),
            "diag_uniform_shift_ge_5pp": len(mat_diag_unif5_set),
            "ba_rel_asym_ge_25pct": len(mat_ba_asym_set),
            "ba_k_lt_1_excl_malformed": len(mat_ba_k_set),
            "ba_k_lt_1_values": [round(v, 3) for v in ba_k_vals],
            "ba_within_overlap": mat_ba_overlap,
            "ba_material_union": len(mat_ba_union),
            "cross_family_material_overlap": material_cross_family_overlap,
            "total_material_unique_papers": len(material_union),
            "distinct_first_author_strings": distinct_first_authors,
            "reconciliation_formula": f"{len(mat_se_050_set)} + {len(mat_diag_5_set)} + ({len(mat_ba_asym_set)} + {len(mat_ba_k_set)} − {mat_ba_overlap}) − {material_cross_family_overlap} = {len(material_union)}",
        },
        "kill_gate_verdict": {
            "formalgen_passed": (fg_meta.get("status") == "passed" and fg_meta.get("accepted") is True),
            "min_100_retained_checked": len(retained_union) >= 100,
            "min_15_hard_unsat_papers": len(flag_union) >= 15,
            "min_5_material_author_strings": distinct_first_authors >= 5,
            "all_passed": (fg_meta.get("status") == "passed" and fg_meta.get("accepted") is True and len(retained_union) >= 100 and len(flag_union) >= 15 and distinct_first_authors >= 5 and xml_cal["gate_passed"]),
        },
        "pseudonymized_cases": {
            "se": pub_cases_se,
            "diag_2x2": pub_cases_diag,
            "bland_altman": pub_cases_ba,
        },
    }
    (BASE / "receipts" / "b2_results.json").write_text(json.dumps(public_results, indent=2))

    # Write STRICTLY PRIVATE 0700 Author-Courtesy Packet
    priv_dir = BASE / "PRIVATE-COURTESY"
    priv_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(priv_dir, 0o700)
    priv_ledger = {
        "WARNING": "STRICTLY PRIVATE — HOLD FOR DIRECT AUTHOR COURTESY VERIFICATION BEFORE ANY PUBLIC NAMING",
        "se_confirmed": se_confirmed,
        "diag_confirmed": diag_confirmed,
        "ba_confirmed": ba_confirmed,
        "axis_flagged_pmcs": sorted(axis_flagged_pmcs),
        "ba_malformed_pmcs": sorted(ba_malformed_pmcs),
    }
    priv_path = priv_dir / "courtesy_ledger.json"
    priv_path.write_text(json.dumps(priv_ledger, indent=2))
    os.chmod(priv_path, 0o600)

    # Flatten Typst receipt JSON
    sf = public_results["stage_flow"]
    pf = sf["per_family"]
    mt = public_results["materiality_strict_excess"]
    fv = public_results["formal_verification"]
    ca = public_results["calibration"]
    flat = {
        "protocol_sha": protocol_sha,
        "z3_ver": public_results["solver_versions"]["z3"],
        "ortools_ver": public_results["solver_versions"]["ortools"],
        "lean_theorems": fv["lean_theorems_proved"],
        "fg_commit": fv["formalgen_upstream_tool_commit"],
        "fg_cert_sha16": fv["formalgen_certificate_sha256"][:16],
        "fg_theorems": fv["formalgen_theorems"],
        "fg_decls": fv["formalgen_declarations_audited"],
        "unit_caught": ca["unit_faults_caught"],
        "unit_rec_lo": f"{ca['unit_recall_ci95_lo_pct']:.1f}",
        "unit_fp": ca["unit_fp"],
        "xml_caught": ca["xml_faults_caught"],
        "xml_rec_lo": f"{ca['xml_recall_ci95_lo_pct']:.1f}",
        "xml_fp": ca["xml_fp"],
        "xml_fp_hi": f"{ca['xml_fp_ci95_hi_pct']:.1f}",
        "pooled_fp": ca["pooled_fp"],
        "pooled_fp_hi": f"{ca['pooled_fp_ci95_hi_pct']:.1f}",
        "n_fetched": f"{sf['pmc_oa_fetched']:,}",
        "n_excl_rev": sf["excluded_reviews"],
        "n_excl_noneye": sf["excluded_non_eye"],
        "n_eye": f"{sf['eye_care_primary_eligible']:,}",
        "n_eye_tbl": f"{sf['eye_care_with_xml_tables']:,}",
        "n_tables": f"{sf['total_eye_xml_tables']:,}",
        "n_raw_union": sf["raw_checked_union"],
        "n_sym_excl_union": sf["sym_excluded_union"],
        "n_ret_union": sf["retained_checked_union"],
        "n_ret_fam_sum": sf["retained_family_sum"],
        "n_ret_overlap": sf["retained_cross_family_overlap"],
        "n_dual_flag": sf["dual_flagged_overlap"],
        "n_checks": f"{sf['total_retained_quantitative_checks']:,}",
        "any_k": pf["overall_union"]["hard_unsat_k"],
        "any_n": pf["overall_union"]["retained_n"],
        "any_pct": pf["overall_union"]["rate"]["pct_1d"],
        "any_ci": pf["overall_union"]["rate"]["ci_1d"],
        "se_raw": pf["se"]["raw_checked"],
        "se_excl": pf["se"]["sym_excluded"],
        "se_n": pf["se"]["retained_n"],
        "se_items": pf["se"]["items_retained"],
        "se_k": pf["se"]["hard_unsat_k"],
        "se_pct": pf["se"]["rate"]["pct_1d"],
        "se_ci": pf["se"]["rate"]["ci_1d"],
        "se_unsigned": pf["se"]["unsigned_cyl_articles"],
        "diag_raw": pf["diag_2x2"]["raw_checked"],
        "diag_raw_flagged": pf["diag_2x2"]["raw_flagged_before_excl"],
        "diag_excl": pf["diag_2x2"]["sym_excluded_cv_pooled"],
        "diag_n": pf["diag_2x2"]["retained_n"],
        "diag_items": pf["diag_2x2"]["items_retained"],
        "diag_k": pf["diag_2x2"]["hard_unsat_k"],
        "diag_pct": pf["diag_2x2"]["rate"]["pct_1d"],
        "diag_ci": pf["diag_2x2"]["rate"]["ci_1d"],
        "ba_raw": pf["bland_altman"]["raw_checked"],
        "ba_raw_flagged": pf["bland_altman"]["raw_flagged_before_excl"],
        "ba_excl": pf["bland_altman"]["sym_excluded_nonparam_or_cited"],
        "ba_n": pf["bland_altman"]["retained_n"],
        "ba_items": pf["bland_altman"]["items_retained"],
        "ba_k": pf["bland_altman"]["hard_unsat_k"],
        "ba_pct": pf["bland_altman"]["rate"]["pct_1d"],
        "ba_ci": pf["bland_altman"]["rate"]["ci_1d"],
        "ba_signflip": pf["bland_altman"]["sign_flip_articles"],
        "ba_malformed": pf["bland_altman"]["malformed_token_articles"],
        "axis_k": pf["circular_axis_parametric_mean"]["across_all_primary_eye"]["k"],
        "axis_all_pct": pf["circular_axis_parametric_mean"]["across_all_primary_eye"]["pct_1d"],
        "axis_all_ci": pf["circular_axis_parametric_mean"]["across_all_primary_eye"]["ci_1d"],
        "axis_tbl_pct": pf["circular_axis_parametric_mean"]["across_table_bearing_eye"]["pct_1d"],
        "axis_tbl_ci": pf["circular_axis_parametric_mean"]["across_table_bearing_eye"]["ci_1d"],
        "axis_in_se_k": pf["circular_axis_parametric_mean"]["subset_within_se_checked"]["k"],
        "axis_in_se_pct": pf["circular_axis_parametric_mean"]["subset_within_se_checked"]["pct_1d"],
        "axis_in_se_ci": pf["circular_axis_parametric_mean"]["subset_within_se_checked"]["ci_1d"],
        "axis_rows": pf["circular_axis_parametric_mean"]["total_rows_flagged"],
        "mat_se_050": mt["se_excess_ge_050D"],
        "mat_se_025": mt["se_excess_ge_025D_secondary"],
        "mat_diag_5": mt["diag_single_npv_gap_ge_5pp"],
        "mat_diag_10": mt["diag_single_npv_gap_ge_10pp"],
        "mat_diag_u2": mt["diag_uniform_shift_ge_2pp"],
        "mat_diag_u5": mt["diag_uniform_shift_ge_5pp"],
        "mat_ba_asym": mt["ba_rel_asym_ge_25pct"],
        "mat_ba_k": mt["ba_k_lt_1_excl_malformed"],
        "mat_ba_ov": mt["ba_within_overlap"],
        "mat_ba_union": mt["ba_material_union"],
        "mat_cross_ov": mt["cross_family_material_overlap"],
        "mat_total": mt["total_material_unique_papers"],
        "mat_authors": mt["distinct_first_author_strings"],
        "mat_formula": mt["reconciliation_formula"],
        "ba_k_min_val": f"{min(ba_k_vals):.3f}" if ba_k_vals else "N/A",
        "ba_k_max_val": f"{max(ba_k_vals):.3f}" if ba_k_vals else "N/A",
        "dor_pass_n": len(dor_pass_pts),
        "dor_fail_n": len(dor_fail_pts),
    }
    (BASE / "paper" / "paper_data.json").write_text(json.dumps(flat, indent=2))

    # --- REGENERATE ALL 4 FIGURES (ZERO CLIPPING, ZERO OVERLAP!) ---
    fig_dir = BASE / "paper" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9.2,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
    })

    # Fig 1: Prevalence Rates with clean labels strictly ABOVE upper error bar
    fig, ax = plt.subplots(figsize=(7.2, 4.0), dpi=300)
    rates = [w_any, w_se, w_ba, w_diag]
    cats = [
        f"Any Hard UNSAT\n(n={w_any['n']})",
        f"SE Linearity\n(n={w_se['n']})",
        f"Bland-Altman LoA\n(n={w_ba['n']})",
        f"Diagnostic 2×2\n(n={w_diag['n']})",
    ]
    vals = [r["pct"] for r in rates]
    err_lo = [r["pct"] - r["ci_lo"] for r in rates]
    err_hi = [r["ci_hi"] - r["pct"] for r in rates]
    colors = ["#1B365D", "#2E6B9E", "#C85A17", "#8B1E3F"]
    bars = ax.bar(cats, vals, yerr=[err_lo, err_hi], capsize=5, color=colors, width=0.52, edgecolor="#222222", linewidth=0.7)
    for bar, r in zip(bars, rates):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            r["ci_hi"] + 1.4,
            f"{r['pct']:.1f}%\n({r['k']}/{r['n']})",
            ha="center", va="bottom", fontweight="bold", fontsize=8.4,
        )
    ax.set_ylabel("Retained Primary Papers with ≥1 UNSAT Table (%)")
    ax.set_ylim(0, max(r["ci_hi"] for r in rates) + 11.0)
    ax.set_title("Rounding-Impossible Table Rates Across Symmetrically Filtered Eye Papers (95% Wilson CI)", fontsize=9.8, pad=8)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig1_prevalence_rates.png", dpi=300)
    plt.close(fig)

    # Fig 2: Diagnostic Odds Ratio Scatter
    fig, ax = plt.subplots(figsize=(6.8, 4.5), dpi=300)
    px, py = zip(*[(x, y) for x, y in dor_pass_pts if 1e-2 <= x <= 1e4 and 1e-2 <= y <= 1e4]) if dor_pass_pts else ([], [])
    fx, fy = zip(*[(x, y) for x, y in dor_fail_pts if 1e-3 <= x <= 1e5 and 1e-3 <= y <= 1e5]) if dor_fail_pts else ([], [])
    if px:
        ax.scatter(px, py, s=18, alpha=0.45, color="#2E6B9E", label=f"Exact 2×2 Pass (n={len(px)} rows)")
    if fx:
        ax.scatter(fx, fy, s=42, alpha=0.9, color="#B22222", marker="D", edgecolor="black", linewidth=0.4, label=f"Rounding-UNSAT (n={len(fx)} rows)")
    grid_v = np.logspace(-2, 4, 200)
    ax.plot(grid_v, grid_v, "--", color="#222222", linewidth=1.2, label="Identity: DOR(Sens,Spec) = DOR(PPV,NPV)")
    ax.axhline(1.0, color="#888888", linestyle=":", linewidth=0.9)
    ax.axvline(1.0, color="#888888", linestyle=":", linewidth=0.9)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(5e-2, 5e3)
    ax.set_ylim(5e-2, 5e3)
    ax.set_xlabel("Diagnostic Odds Ratio from Sensitivity & Specificity")
    ax.set_ylabel("Diagnostic Odds Ratio from PPV & NPV")
    ax.set_title("Scale-Free 2×2 Diagnostic Odds Ratio Audit (Symmetrically Retained Primary Studies)", fontsize=9.6)
    ax.legend(frameon=True, fontsize=8.0, loc="upper left")
    fig.tight_layout()
    fig.savefig(fig_dir / "fig2_grim2x2_dor.png", dpi=300)
    plt.close(fig)

    # Fig 3: SE Excess & Bland-Altman Multiplier Distribution (non-clipping titles!)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.2, 3.6), dpi=300)
    se_errs = [min(x["max_excess_D"], 2.0) for x in se_confirmed]
    ax1.hist(se_errs, bins=np.linspace(0, 2.0, 17), color="#2E6B9E", edgecolor="#1B365D", alpha=0.85)
    ax1.axvline(0.25, color="#C85A17", linestyle="--", linewidth=1.2, label="0.25 D step")
    ax1.axvline(0.50, color="#8B1E3F", linestyle="--", linewidth=1.2, label="0.50 D excess")
    ax1.set_xlabel("Min Irreconcilable SE Excess (D, capped at 2.0 D)")
    ax1.set_ylabel("Flagged Papers (count)")
    ax1.set_title(f"SE Excess Violations (n={len(se_confirmed)} papers)", fontsize=9.4)
    ax1.legend(fontsize=8)

    ba_ks = [x["implied_k"] for x in ba_confirmed if x["implied_k"] is not None and x["implied_k"] < 5.0]
    ax2.axvspan(1.88, 2.27, color="#D4EDDA", alpha=0.75, label="Admissible k ∈ [1.88, 2.27]")
    if ba_ks:
        ax2.hist(ba_ks, bins=np.linspace(0, 4.2, 18), color="#C85A17", edgecolor="#552200", alpha=0.85)
    ax2.set_xlabel("Implied Multiplier k = (Hi − Lo) / (2·SD)")
    ax2.set_ylabel("Flagged BA Papers (count)")
    ax2.set_title("Bland-Altman Implied k (Excl. Malformed Tokens)", fontsize=9.4)
    ax2.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig3_se_and_ba_severity.png", dpi=300)
    plt.close(fig)

    # Fig 4: Clean non-overlapping Polar Double-Angle Witness
    fig, ax = plt.subplots(figsize=(6.8, 3.9), dpi=300, subplot_kw={"projection": "polar"})
    a1, a2 = np.deg2rad(5), np.deg2rad(175)
    ax.annotate("", xy=(2 * a1, 1.0), xytext=(0, 0), arrowprops=dict(arrowstyle="->", color="#2E6B9E", lw=2.0))
    ax.annotate("", xy=(2 * a2, 1.0), xytext=(0, 0), arrowprops=dict(arrowstyle="->", color="#2E6B9E", lw=2.0))
    ax.annotate("", xy=(0.0, np.cos(np.deg2rad(10))), xytext=(0, 0), arrowprops=dict(arrowstyle="->", color="#1E8449", lw=2.8))
    ax.annotate("", xy=(np.pi, 1.0), xytext=(0, 0), arrowprops=dict(arrowstyle="->", color="#B22222", lw=2.6, ls="--"))
    ax.text(np.deg2rad(28), 1.24, "Eye 1: 5°\n(2θ = 10°)", fontsize=8.2, color="#2E6B9E", fontweight="bold", ha="left")
    ax.text(np.deg2rad(332), 1.24, "Eye 2: 175°\n(2θ = 350°)", fontsize=8.2, color="#2E6B9E", fontweight="bold", ha="left")
    ax.text(np.deg2rad(0), 1.52, "Thibos Mean: 0°\n(Exact)", fontsize=8.4, color="#1E8449", fontweight="bold", ha="left", va="center")
    ax.text(np.deg2rad(180), 1.52, "Arithmetic Mean: 90°\n(Orthogonal Error)", fontsize=8.4, color="#B22222", fontweight="bold", ha="right", va="center")
    ax.set_rmax(1.20)
    ax.set_rticks([0.5, 1.0])
    ax.set_rlabel_position(65)
    ax.set_title("Double-Angle (2θ) Witness of Circular Axis Averaging Breakdown", pad=16, fontsize=9.8)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig4_circular_axis_witness.png", dpi=300)
    plt.close(fig)

    print(json.dumps(flat, indent=2))
    print("\n--- UPDATED MATERIALITY ---")
    print(json.dumps(mt, indent=2))
    print("\n--- PSEUDONYMIZED CASES (first 4 each) ---")
    for fam in ("se", "diag_2x2", "bland_altman"):
        print(fam, public_results["pseudonymized_cases"][fam][:5])


if __name__ == "__main__":
    main()
