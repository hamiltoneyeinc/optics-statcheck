#!/usr/bin/env python3
"""Generate Figures 1-4 of paper/paper.typ as vector PDFs with matching 300-DPI PNGs.

Every plotted corpus value is read from results/b2_results.json and
results/figure_distributions.json. check_receipts() stops the run if the two files disagree.
Figures are drawn at their placed width, so font sizes print at true size.
Figure 4 is a mathematical witness and uses no corpus data.
"""
import json
import math
import re
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Circle
from matplotlib.ticker import NullFormatter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "paper" / "figures"
RESULTS_PATH = ROOT / "results" / "b2_results.json"
DIST_PATH = ROOT / "results" / "figure_distributions.json"
PAPER_DATA_PATH = ROOT / "paper" / "paper_data.json"

results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
dist = json.loads(DIST_PATH.read_text(encoding="utf-8"))
pdata = json.loads(PAPER_DATA_PATH.read_text(encoding="utf-8"))

families = results["stage_flow"]["per_family"]
material = results["materiality_strict_excess"]
cases = results["pseudonymized_cases"]
K_LO, K_HI = results["formal_verification"]["ba_multiplier_band"]

se_excess = dist["se_max_excess_D_sorted"]
ba_k = dist["ba_implied_k_nonnull_sorted"]
ba_asym = dist["ba_rel_asym_pct_sorted"]
diag = dist["diag_flagged_papers_sorted"]

# Materiality thresholds of the protocol. They are inputs to the study rather than results,
# and check_receipts() confirms that they reproduce the stored counts.
SE_THRESHOLDS = (0.25, 0.50)  # D
NPV_THRESHOLDS = (5.0, 10.0)  # percentage points
SHIFT_THRESHOLDS = (2.0, 5.0)  # percentage points
ASYM_THRESHOLD = 25.0  # % of the printed half-width

WIDTH = 6.80  # placed width in inches (letter page, 0.85 in side margins)
WITNESS_WIDTH = 5.40  # placed width of Figure 4 in inches

BLACK = "#000000"
GRID = "#5a6772"
# Okabe-Ito colors
BLUE = "#0072B2"
SKY = "#56B4E9"
ORANGE = "#E69F00"
VERMILLION = "#D55E00"
GREEN = "#009E73"
NEUTRAL = "#BBBBBB"
# Light background tints
QUADRANT_TINT = "#fbe9dd"
BAND_TINT = "#d3e8f6"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Liberation Sans", "DejaVu Sans"],
    "font.size": 8.5,
    "axes.titlesize": 9,
    "axes.titlepad": 5,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "legend.fontsize": 8.5,
    "text.color": BLACK,
    "axes.edgecolor": BLACK,
    "axes.labelcolor": BLACK,
    "xtick.color": BLACK,
    "ytick.color": BLACK,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.major.size": 3,
    "ytick.major.size": 3,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.axisbelow": True,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "svg.fonttype": "none",
})


def require(condition, message):
    if not condition:
        raise ValueError(f"Receipt check failed: {message}")


def close(a, b, tolerance):
    return abs(a - b) <= tolerance + 1e-9


def count_at_least(values, threshold):
    return sum(value >= threshold for value in values)


def is_exact_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def is_canonical_decimal(value, digits):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and round(value, digits) == value
    )


def wilson_bounds_pct(k, n, z=1.959963984540054):
    if n <= 0:
        return 0.0, 0.0, 0.0
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return p * 100.0, max(0.0, center - half) * 100.0, min(1.0, center + half) * 100.0


def check_receipts():
    """Stop if figure_distributions.json, b2_results.json, and paper_data.json disagree, or if any leaks an identifier."""
    for path in (RESULTS_PATH, DIST_PATH, PAPER_DATA_PATH):
        text = path.read_text(encoding="utf-8")
        require(not re.search(r"PMC\d{5,}|\b10\.\d{4,9}/", text), f"{path.name} contains an article identifier")

    # Enforce exact integer types (excluding booleans and floats) on all count fields across all three JSON files.
    for mat_count_key in (
        "se_excess_ge_050D",
        "se_excess_ge_025D_secondary",
        "diag_single_npv_gap_ge_5pp",
        "diag_single_npv_gap_ge_10pp",
        "diag_uniform_shift_ge_2pp",
        "diag_uniform_shift_ge_5pp",
        "ba_rel_asym_ge_25pct",
        "ba_k_lt_1_excl_malformed",
        "ba_within_overlap",
        "ba_material_union",
        "cross_family_material_overlap",
        "total_material_unique_papers",
        "distinct_first_author_strings",
    ):
        require(is_exact_int(material[mat_count_key]), f"material[{mat_count_key}] must be an integer")
    for dist_count_key in ("diag_exact_pass_rows", "diag_unsat_rows", "diag_retained_rows_total"):
        require(is_exact_int(dist[dist_count_key]), f"dist[{dist_count_key}] must be an integer")
    for pdata_int_key in (
        "lean_theorems", "fg_theorems", "fg_decls", "n_excl_rev", "n_excl_noneye",
        "n_raw_union", "n_sym_excl_union", "n_ret_union", "n_ret_fam_sum",
        "n_ret_overlap", "n_dual_flag", "any_k", "any_n", "se_raw", "se_excl",
        "se_n", "se_items", "se_k", "se_unsigned", "diag_raw", "diag_raw_flagged",
        "diag_excl", "diag_n", "diag_items", "diag_k", "ba_raw", "ba_raw_flagged",
        "ba_excl", "ba_n", "ba_items", "ba_k", "ba_signflip", "ba_malformed",
        "axis_k", "axis_in_se_k", "axis_rows", "mat_se_050", "mat_se_025",
        "mat_diag_5", "mat_diag_10", "mat_diag_u2", "mat_diag_u5", "mat_ba_asym",
        "mat_ba_k", "mat_ba_ov", "mat_ba_union", "mat_cross_ov", "mat_total",
        "mat_authors", "dor_pass_n", "dor_fail_n",
    ):
        require(is_exact_int(pdata[pdata_int_key]), f"paper_data[{pdata_int_key}] must be an integer")
    for sf_int_key in (
        "pmc_oa_fetched", "excluded_reviews", "excluded_non_eye",
        "eye_care_primary_eligible", "eye_care_with_xml_tables",
        "total_eye_xml_tables", "raw_checked_union", "sym_excluded_union",
        "retained_checked_union", "retained_family_sum",
        "retained_cross_family_overlap", "dual_flagged_overlap",
        "total_retained_quantitative_checks",
    ):
        require(is_exact_int(results["stage_flow"][sf_int_key]), f"stage_flow[{sf_int_key}] must be an integer")
    for fv_int_key in ("lean_theorems_proved", "formalgen_theorems", "formalgen_declarations_audited"):
        require(is_exact_int(results["formal_verification"][fv_int_key]), f"formal_verification[{fv_int_key}] must be an integer")
    for fam_name, fam_int_keys in (
        ("overall_union", ("retained_n", "hard_unsat_k")),
        ("se", ("raw_checked", "sym_excluded", "retained_n", "items_retained", "hard_unsat_k", "unsigned_cyl_articles")),
        ("diag_2x2", ("raw_checked", "sym_excluded_cv_pooled", "retained_n", "items_retained", "raw_flagged_before_excl", "hard_unsat_k")),
        ("bland_altman", ("raw_checked", "sym_excluded_nonparam_or_cited", "retained_n", "items_retained", "raw_flagged_before_excl", "hard_unsat_k", "sign_flip_articles", "malformed_token_articles")),
        ("circular_axis_parametric_mean", ("total_rows_flagged",)),
    ):
        for fam_int_key in fam_int_keys:
            require(is_exact_int(families[fam_name][fam_int_key]), f"families[{fam_name}][{fam_int_key}] must be an integer")

    # Circular-axis nested Wilson records and source denominator checks.
    sf = results["stage_flow"]
    fv = results["formal_verification"]
    ca = results["calibration"]
    axis_fam = families["circular_axis_parametric_mean"]
    require(axis_fam["total_rows_flagged"] == pdata["axis_rows"], "paper_data axis_rows")
    for sub_key, expected_n, p_k, p_pct, p_ci in (
        ("across_all_primary_eye", sf["eye_care_primary_eligible"], "axis_k", "axis_all_pct", "axis_all_ci"),
        ("across_table_bearing_eye", sf["eye_care_with_xml_tables"], "axis_k", "axis_tbl_pct", "axis_tbl_ci"),
        ("subset_within_se_checked", families["se"]["retained_n"], "axis_in_se_k", "axis_in_se_pct", "axis_in_se_ci"),
    ):
        rec = axis_fam[sub_key]
        require(is_exact_int(rec["k"]) and is_exact_int(rec["n"]), f"circular_axis[{sub_key}]: integer k/n")
        require(rec["n"] == expected_n, f"circular_axis[{sub_key}]: denominator mismatch")
        require(0 <= rec["k"] <= rec["n"] and rec["n"] > 0, f"circular_axis[{sub_key}]: valid k/n bounds")
        pct, ci_lo, ci_hi = wilson_bounds_pct(rec["k"], rec["n"])
        require(is_canonical_decimal(rec["pct"], 4) and round(pct, 4) == rec["pct"], f"circular_axis[{sub_key}]: pct")
        require(is_canonical_decimal(rec["ci_lo"], 4) and round(ci_lo, 4) == rec["ci_lo"], f"circular_axis[{sub_key}]: ci_lo")
        require(is_canonical_decimal(rec["ci_hi"], 4) and round(ci_hi, 4) == rec["ci_hi"], f"circular_axis[{sub_key}]: ci_hi")
        require(rec["pct_1d"] == f"{pct:.1f}", f"circular_axis[{sub_key}]: pct_1d")
        require(rec["ci_1d"] == f"{ci_lo:.1f}%\u2013{ci_hi:.1f}%", f"circular_axis[{sub_key}]: ci_1d")
        require(pdata[p_k] == rec["k"], f"paper_data {p_k}")
        require(pdata[p_pct] == rec["pct_1d"], f"paper_data {p_pct}")
        require(pdata[p_ci] == rec["ci_1d"], f"paper_data {p_ci}")

    # Paper-level rates and exact 95% Wilson bounds used in Figure 1 and paper_data.json.
    for name, prefix in (("overall_union", "any"), ("se", "se"), ("diag_2x2", "diag"), ("bland_altman", "ba")):
        rate = families[name]["rate"]
        require(is_exact_int(rate["k"]) and is_exact_int(rate["n"]), f"{name}: integer k/n")
        require(rate["k"] == families[name]["hard_unsat_k"], f"{name}: flagged count")
        require(rate["n"] == families[name]["retained_n"], f"{name}: retained count")
        require(0 <= rate["k"] <= rate["n"] and rate["n"] > 0, f"{name}: valid k/n bounds")
        pct, ci_lo, ci_hi = wilson_bounds_pct(rate["k"], rate["n"])
        require(is_canonical_decimal(rate["pct"], 4) and round(pct, 4) == rate["pct"], f"{name}: rate")
        require(is_canonical_decimal(rate["ci_lo"], 4) and round(ci_lo, 4) == rate["ci_lo"], f"{name}: Wilson ci_lo")
        require(is_canonical_decimal(rate["ci_hi"], 4) and round(ci_hi, 4) == rate["ci_hi"], f"{name}: Wilson ci_hi")
        require(rate["pct_1d"] == f"{pct:.1f}", f"{name}: formatted pct_1d")
        require(rate["ci_1d"] == f"{ci_lo:.1f}%\u2013{ci_hi:.1f}%", f"{name}: formatted ci_1d")
        require(pdata[f"{prefix}_k"] == rate["k"], f"paper_data {prefix}_k")
        require(pdata[f"{prefix}_n"] == rate["n"], f"paper_data {prefix}_n")
        require(pdata[f"{prefix}_pct"] == rate["pct_1d"], f"paper_data {prefix}_pct")
        require(pdata[f"{prefix}_ci"] == rate["ci_1d"], f"paper_data {prefix}_ci")

    # Top-8 pseudonymized case list cardinality and ordered identifiers.
    for family_key, tag in (("se", "SE"), ("diag_2x2", "2X2"), ("bland_altman", "BA")):
        expected_ids = [f"Case B2-{tag}-{i:02d}" for i in range(1, 9)]
        require([case["case_id"] for case in cases[family_key]] == expected_ids, f"published {family_key} top-8 case_ids")

    # Spherical equivalent.
    require(len(se_excess) == families["se"]["hard_unsat_k"], "number of flagged SE papers")
    for value in se_excess:
        require(is_canonical_decimal(value, 4), "canonical 4-decimal se_excess precision")
    require(count_at_least(se_excess, SE_THRESHOLDS[0]) == material["se_excess_ge_025D_secondary"], "SE papers >= 0.25 D")
    require(count_at_least(se_excess, SE_THRESHOLDS[1]) == material["se_excess_ge_050D"], "SE papers >= 0.50 D")
    for value, case in zip(se_excess, cases["se"]):
        require(is_canonical_decimal(case["min_irreconcilable_excess_D"], 4), f"{case['case_id']}: canonical 4-decimal excess")
        require(round(value, 4) == case["min_irreconcilable_excess_D"], case["case_id"])

    # Diagnostic 2x2 tables.
    gaps = [abs(paper["implied_npv_signed_gap_pp"]) for paper in diag]
    shifts = [paper["min_uniform_shift_pp"] for paper in diag]
    require(len(diag) == families["diag_2x2"]["hard_unsat_k"], "number of flagged diagnostic papers")
    require(count_at_least(gaps, NPV_THRESHOLDS[0]) == material["diag_single_npv_gap_ge_5pp"], "NPV gaps >= 5 pp")
    require(count_at_least(gaps, NPV_THRESHOLDS[1]) == material["diag_single_npv_gap_ge_10pp"], "NPV gaps >= 10 pp")
    require(count_at_least(shifts, SHIFT_THRESHOLDS[0]) == material["diag_uniform_shift_ge_2pp"], "shifts >= 2 pp")
    require(count_at_least(shifts, SHIFT_THRESHOLDS[1]) == material["diag_uniform_shift_ge_5pp"], "shifts >= 5 pp")
    for paper in diag:
        require(is_exact_int(paper["n_flagged_rows"]) and paper["n_flagged_rows"] > 0, "positive integer n_flagged_rows")
    require(sum(paper["n_flagged_rows"] for paper in diag) == dist["diag_unsat_rows"], "flagged diagnostic rows")
    require(dist["diag_exact_pass_rows"] + dist["diag_unsat_rows"] == dist["diag_retained_rows_total"], "diagnostic rows")
    require(dist["diag_retained_rows_total"] == families["diag_2x2"]["items_retained"], "retained diagnostic checks")
    require(dist["diag_retained_rows_total"] == pdata["diag_items"], "paper_data diag_items")
    for paper in diag:
        require(is_canonical_decimal(paper["implied_npv_signed_gap_pp"], 2), "canonical 2-decimal diag NPV gap")
        require(is_canonical_decimal(paper["min_uniform_shift_pp"], 4), "canonical 4-decimal diag uniform shift")
        require(is_canonical_decimal(paper["dor_sens_spec"], 3), "canonical 3-decimal dor_sens_spec")
        require(is_canonical_decimal(paper["dor_ppv_npv"], 3), "canonical 3-decimal dor_ppv_npv")
        require(paper["min_uniform_shift_pp"] > 0, "positive uniform shift")
        opposite = (paper["dor_sens_spec"] > 1) != (paper["dor_ppv_npv"] > 1)
        require(opposite == paper["opposite_side_of_dor_1"], "side of DOR = 1")
    require(dist["diag_exact_pass_rows"] == pdata["dor_pass_n"], "paper_data dor_pass_n")
    require(dist["diag_unsat_rows"] == pdata["dor_fail_n"], "paper_data dor_fail_n")
    for paper, case in zip(diag, cases["diag_2x2"]):
        for key in ("implied_npv_signed_gap_pp", "min_uniform_shift_pp"):
            require(is_canonical_decimal(case[key], 2), f"{case['case_id']}: canonical 2-decimal {key}")
            require(round(paper[key], 2) == case[key], f"{case['case_id']}: {key}")
        require(paper["opposite_side_of_dor_1"] == case["opposite_side_of_dor_1"], case["case_id"])

    # Bland-Altman limits of agreement (exact canonical finalizer precision + order-independent multiset matching).
    require(len(ba_asym) == families["bland_altman"]["hard_unsat_k"], "number of flagged Bland-Altman papers")
    for value in ba_asym:
        require(is_canonical_decimal(value, 1), "canonical 1-decimal ba_asym precision")
    for value in ba_k:
        require(is_canonical_decimal(value, 4), "canonical 4-decimal ba_k precision")
    for case in cases["bland_altman"]:
        asym = case["relative_asym_pct_of_halfwidth"]
        require(is_canonical_decimal(asym, 1), f"{case['case_id']}: canonical 1-decimal asymmetry precision")
        if case["implied_k"] is not None:
            require(is_canonical_decimal(case["implied_k"], 3), f"{case['case_id']}: canonical 3-decimal implied_k")
    ba_null_cases = sum(1 for case in cases["bland_altman"] if case["implied_k"] is None)
    require(
        len(ba_k) <= len(ba_asym) - ba_null_cases,
        "finite implied ratios <= flagged BA papers minus null-ratio published cases",
    )
    require(
        count_at_least([round(value, 1) for value in ba_asym], ASYM_THRESHOLD) == material["ba_rel_asym_ge_25pct"],
        "asymmetries >= 25%",
    )
    below_one = sorted(value for value in ba_k if value < 1.0)
    require(len(below_one) == material["ba_k_lt_1_excl_malformed"], "implied ratios below 1")
    require(len(material["ba_k_lt_1_values"]) == len(below_one), "ba_k_lt_1_values length")
    for value, stored in zip(below_one, material["ba_k_lt_1_values"]):
        require(is_canonical_decimal(stored, 3), "canonical 3-decimal ba_k_lt_1_values")
        require(round(value, 3) == stored, "implied ratios below 1")
    expected_ba_k_min = f"{below_one[0]:.3f}" if below_one else "N/A"
    expected_ba_k_max = f"{below_one[-1]:.3f}" if below_one else "N/A"
    require(pdata["ba_k_min_val"] == expected_ba_k_min, "paper_data ba_k_min_val")
    require(pdata["ba_k_max_val"] == expected_ba_k_max, "paper_data ba_k_max_val")

    asym_avail = Counter(round(value, 1) for value in ba_asym)
    asym_pub = Counter(round(case["relative_asym_pct_of_halfwidth"], 1) for case in cases["bland_altman"])
    require(all(asym_avail[key] >= cnt for key, cnt in asym_pub.items()), "BA published asymmetries subset of ba_asym")

    k_avail_lt1 = Counter(round(value, 3) for value in ba_k if value < 1.0)
    k_avail_ge1 = Counter(round(value, 3) for value in ba_k if value >= 1.0)
    k_avail = k_avail_lt1 + k_avail_ge1
    k_pub = Counter(round(case["implied_k"], 3) for case in cases["bland_altman"] if case["implied_k"] is not None)
    require(all(k_avail[key] >= cnt for key, cnt in k_pub.items()), "BA published implied_k subset of ba_k")

    # Exact BA overlap feasibility across published cases (handling 4-decimal ratios that round to 1.000)
    # and unpublished remaining-paper pigeonhole capacity.
    n_unpub = len(ba_asym) - len(cases["bland_altman"])
    unpub_finite_k = len(ba_k) - sum(1 for case in cases["bland_altman"] if case["implied_k"] is not None)
    pub_ba_asym = sum(1 for case in cases["bland_altman"] if round(case["relative_asym_pct_of_halfwidth"], 1) >= ASYM_THRESHOLD)
    unpub_ba_asym = material["ba_rel_asym_ge_25pct"] - pub_ba_asym
    require(0 <= unpub_ba_asym <= n_unpub, "unpublished BA asymmetry count bounds")

    strict_pub_k_hi = sum(
        1
        for case in cases["bland_altman"]
        if round(case["relative_asym_pct_of_halfwidth"], 1) >= ASYM_THRESHOLD
        and case["implied_k"] is not None
        and round(case["implied_k"], 3) < 1.0
    )
    strict_pub_k_lo = sum(
        1
        for case in cases["bland_altman"]
        if round(case["relative_asym_pct_of_halfwidth"], 1) < ASYM_THRESHOLD
        and case["implied_k"] is not None
        and round(case["implied_k"], 3) < 1.0
    )
    eq1_pub_hi = sum(
        1
        for case in cases["bland_altman"]
        if round(case["relative_asym_pct_of_halfwidth"], 1) >= ASYM_THRESHOLD
        and case["implied_k"] is not None
        and round(case["implied_k"], 3) == 1.0
    )
    eq1_pub_lo = sum(
        1
        for case in cases["bland_altman"]
        if round(case["relative_asym_pct_of_halfwidth"], 1) < ASYM_THRESHOLD
        and case["implied_k"] is not None
        and round(case["implied_k"], 3) == 1.0
    )
    avail_eq1_lt1 = k_avail_lt1[1.0]
    avail_eq1_ge1 = k_avail_ge1[1.0]
    overlap_feasible = False
    for x_hi in range(eq1_pub_hi + 1):
        for x_lo in range(eq1_pub_lo + 1):
            if x_hi + x_lo > avail_eq1_lt1:
                continue
            if (eq1_pub_hi - x_hi) + (eq1_pub_lo - x_lo) > avail_eq1_ge1:
                continue
            pub_k = strict_pub_k_hi + strict_pub_k_lo + x_hi + x_lo
            pub_ov = strict_pub_k_hi + x_hi
            unpub_k = material["ba_k_lt_1_excl_malformed"] - pub_k
            if not (0 <= unpub_k <= unpub_finite_k):
                continue
            unpub_ov = material["ba_within_overlap"] - pub_ov
            unpub_ov_lo = max(0, unpub_ba_asym + unpub_k - n_unpub)
            unpub_ov_hi = min(unpub_ba_asym, unpub_k)
            if unpub_ov_lo <= unpub_ov <= unpub_ov_hi:
                overlap_feasible = True
                break
        if overlap_feasible:
            break
    require(overlap_feasible, "BA material overlap feasible bounds")

    ba_union = material["ba_rel_asym_ge_25pct"] + material["ba_k_lt_1_excl_malformed"] - material["ba_within_overlap"]
    require(material["ba_material_union"] == ba_union, "BA material union reconciliation")
    require(material["cross_family_material_overlap"] >= 0, "cross-family material overlap")
    total_material = (
        material["se_excess_ge_050D"]
        + material["diag_single_npv_gap_ge_5pp"]
        + material["ba_material_union"]
        - material["cross_family_material_overlap"]
    )
    require(material["total_material_unique_papers"] == total_material, "total material unique papers reconciliation")
    expected_formula = (
        f"{material['se_excess_ge_050D']} + {material['diag_single_npv_gap_ge_5pp']} + "
        f"({material['ba_rel_asym_ge_25pct']} + {material['ba_k_lt_1_excl_malformed']} \u2212 {material['ba_within_overlap']}) "
        f"\u2212 {material['cross_family_material_overlap']} = {material['total_material_unique_papers']}"
    )
    require(material["reconciliation_formula"] == expected_formula, "b2_results reconciliation_formula")
    require(pdata["mat_formula"] == expected_formula, "paper_data mat_formula")
    # Full 88-key mirror check of paper/paper_data.json against results/b2_results.json and figure_distributions.json
    # (following src/finalize_b2_pipeline.py:557-652 verbatim so zero manuscript field can drift).
    expected_pdata = {
        "protocol_sha": results["protocol_sha256_16"],
        "z3_ver": results["solver_versions"]["z3"],
        "ortools_ver": results["solver_versions"]["ortools"],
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
        "any_k": families["overall_union"]["hard_unsat_k"],
        "any_n": families["overall_union"]["retained_n"],
        "any_pct": families["overall_union"]["rate"]["pct_1d"],
        "any_ci": families["overall_union"]["rate"]["ci_1d"],
        "se_raw": families["se"]["raw_checked"],
        "se_excl": families["se"]["sym_excluded"],
        "se_n": families["se"]["retained_n"],
        "se_items": families["se"]["items_retained"],
        "se_k": families["se"]["hard_unsat_k"],
        "se_pct": families["se"]["rate"]["pct_1d"],
        "se_ci": families["se"]["rate"]["ci_1d"],
        "se_unsigned": families["se"]["unsigned_cyl_articles"],
        "diag_raw": families["diag_2x2"]["raw_checked"],
        "diag_raw_flagged": families["diag_2x2"]["raw_flagged_before_excl"],
        "diag_excl": families["diag_2x2"]["sym_excluded_cv_pooled"],
        "diag_n": families["diag_2x2"]["retained_n"],
        "diag_items": families["diag_2x2"]["items_retained"],
        "diag_k": families["diag_2x2"]["hard_unsat_k"],
        "diag_pct": families["diag_2x2"]["rate"]["pct_1d"],
        "diag_ci": families["diag_2x2"]["rate"]["ci_1d"],
        "ba_raw": families["bland_altman"]["raw_checked"],
        "ba_raw_flagged": families["bland_altman"]["raw_flagged_before_excl"],
        "ba_excl": families["bland_altman"]["sym_excluded_nonparam_or_cited"],
        "ba_n": families["bland_altman"]["retained_n"],
        "ba_items": families["bland_altman"]["items_retained"],
        "ba_k": families["bland_altman"]["hard_unsat_k"],
        "ba_pct": families["bland_altman"]["rate"]["pct_1d"],
        "ba_ci": families["bland_altman"]["rate"]["ci_1d"],
        "ba_signflip": families["bland_altman"]["sign_flip_articles"],
        "ba_malformed": families["bland_altman"]["malformed_token_articles"],
        "axis_k": axis_fam["across_all_primary_eye"]["k"],
        "axis_all_pct": axis_fam["across_all_primary_eye"]["pct_1d"],
        "axis_all_ci": axis_fam["across_all_primary_eye"]["ci_1d"],
        "axis_tbl_pct": axis_fam["across_table_bearing_eye"]["pct_1d"],
        "axis_tbl_ci": axis_fam["across_table_bearing_eye"]["ci_1d"],
        "axis_in_se_k": axis_fam["subset_within_se_checked"]["k"],
        "axis_in_se_pct": axis_fam["subset_within_se_checked"]["pct_1d"],
        "axis_in_se_ci": axis_fam["subset_within_se_checked"]["ci_1d"],
        "axis_rows": axis_fam["total_rows_flagged"],
        "mat_se_050": material["se_excess_ge_050D"],
        "mat_se_025": material["se_excess_ge_025D_secondary"],
        "mat_diag_5": material["diag_single_npv_gap_ge_5pp"],
        "mat_diag_10": material["diag_single_npv_gap_ge_10pp"],
        "mat_diag_u2": material["diag_uniform_shift_ge_2pp"],
        "mat_diag_u5": material["diag_uniform_shift_ge_5pp"],
        "mat_ba_asym": material["ba_rel_asym_ge_25pct"],
        "mat_ba_k": material["ba_k_lt_1_excl_malformed"],
        "mat_ba_ov": material["ba_within_overlap"],
        "mat_ba_union": material["ba_material_union"],
        "mat_cross_ov": material["cross_family_material_overlap"],
        "mat_total": material["total_material_unique_papers"],
        "mat_authors": material["distinct_first_author_strings"],
        "mat_formula": expected_formula,
        "ba_k_min_val": expected_ba_k_min,
        "ba_k_max_val": expected_ba_k_max,
        "dor_pass_n": dist["diag_exact_pass_rows"],
        "dor_fail_n": dist["diag_unsat_rows"],
    }
    require(pdata.keys() == expected_pdata.keys(), "paper_data key set mismatch")
    for key, expected_val in expected_pdata.items():
        require(type(pdata[key]) is type(expected_val) and pdata[key] == expected_val, f"paper_data[{key}] mismatch")


def add_axes_inches(fig, left, bottom, width, height):
    """Add axes at a position given in inches."""
    fig_w, fig_h = fig.get_size_inches()
    return fig.add_axes([left / fig_w, bottom / fig_h, width / fig_w, height / fig_h])


def add_grid(ax, axis="y"):
    ax.grid(axis=axis, linestyle="--", linewidth=0.5, color=GRID, alpha=0.35)


def two_decimals(value):
    """Round half up, so that 8.175 prints as 8.18 regardless of its binary representation."""
    return str(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def save(fig, name):
    """Write the vector PDF (embedded in paper/paper.typ) and a matching 300-DPI PNG."""
    OUT.mkdir(parents=True, exist_ok=True)
    pdf_path = OUT / f"{name}.pdf"
    png_path = OUT / f"{name}.png"
    fig.savefig(pdf_path, metadata={"CreationDate": None})
    fig.savefig(png_path, dpi=300)
    plt.close(fig)
    print(f"Generated {pdf_path.relative_to(ROOT)} and {png_path.relative_to(ROOT)}")


def fig1_prevalence_rates():
    rows = [
        ("overall_union", "Any family (union)", NEUTRAL),
        ("se", "Spherical equivalent", SKY),
        ("diag_2x2", "Diagnostic 2×2", ORANGE),
        ("bland_altman", "Bland–Altman LoA", GREEN),
    ]
    fig = plt.figure(figsize=(WIDTH, 2.10))
    ax = add_axes_inches(fig, 1.45, 0.46, 5.20, 1.54)
    for y, (name, _, color) in enumerate(rows):
        rate = families[name]["rate"]
        ax.barh(y, rate["pct"], height=0.56, color=color, edgecolor=BLACK, linewidth=0.6, zorder=2)
        ax.errorbar(
            rate["pct"], y, xerr=[[rate["pct"] - rate["ci_lo"]], [rate["ci_hi"] - rate["pct"]]],
            fmt="none", ecolor=BLACK, elinewidth=1.0, capsize=3, capthick=1.0, zorder=3,
        )
        ax.text(rate["ci_hi"] + 1.2, y, f"{rate['pct_1d']}% ({rate['k']}/{rate['n']})", ha="left", va="center")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([label for _, label, _ in rows])
    ax.tick_params(axis="y", length=0)
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.set_xlim(0, 52)
    ax.set_xticks([0, 10, 20, 30, 40, 50])
    ax.set_xlabel("Retained papers with at least one rounding-impossible contradiction (%)")
    add_grid(ax, "x")
    save(fig, "fig1_prevalence_rates")


def fig2_grim2x2_dor():
    by_case = {case["case_id"].removeprefix("Case "): paper for case, paper in zip(cases["diag_2x2"], diag)}
    opposite = [paper for paper in diag if paper["opposite_side_of_dor_1"]]
    same = [paper for paper in diag if not paper["opposite_side_of_dor_1"]]
    same_style = dict(linestyle="none", marker="o", markersize=5, markerfacecolor=ORANGE, markeredgecolor=BLACK,
                      markeredgewidth=0.5)
    opposite_style = dict(linestyle="none", marker="D", markersize=5.2, markerfacecolor=VERMILLION,
                          markeredgecolor=BLACK, markeredgewidth=0.5)
    threshold_style = dict(linestyle="--", linewidth=0.9, color=BLUE)

    fig = plt.figure(figsize=(WIDTH, 3.20))
    fig.legend(
        handles=[
            Line2D([], [], label=f"DORs on the same side of 1 ({len(same)} papers)", **same_style),
            Line2D([], [], label=f"On opposite sides ({len(opposite)} papers)", **opposite_style),
            Line2D([], [], label="Materiality thresholds", **threshold_style),
        ],
        loc="center", bbox_to_anchor=(0.5, 3.08 / 3.20), ncol=3, frameon=False, handlelength=1.8, handletextpad=0.4,
        columnspacing=1.4, borderpad=0,
    )

    # (a) Odds ratios implied by the two metric pairs, one worst-case row per paper.
    low, high = 0.05, 500.0
    ax = add_axes_inches(fig, 0.55, 0.48, 2.70, 2.20)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.fill_between([low, 1.0], 1.0, high, color=QUADRANT_TINT, linewidth=0, zorder=0)
    ax.fill_between([1.0, high], low, 1.0, color=QUADRANT_TINT, linewidth=0, zorder=0)
    ax.plot([low, high], [low, high], color=BLACK, linewidth=0.9, zorder=2)
    ax.axhline(1.0, linestyle=":", linewidth=0.8, color=BLACK, zorder=1)
    ax.axvline(1.0, linestyle=":", linewidth=0.8, color=BLACK, zorder=1)

    def in_range(paper):
        return all(low <= paper[key] <= high for key in ("dor_sens_spec", "dor_ppv_npv"))

    for group, style in ((same, same_style), (opposite, opposite_style)):
        shown = [paper for paper in group if in_range(paper)]
        ax.plot([paper["dor_sens_spec"] for paper in shown], [paper["dor_ppv_npv"] for paper in shown], zorder=4, **style)
    for case_id, offset, align in (("B2-2X2-01", 6, "left"), ("B2-2X2-06", -6, "right")):
        paper = by_case[case_id]
        ax.annotate(case_id, (paper["dor_sens_spec"], paper["dor_ppv_npv"]), xytext=(offset, 0),
                    textcoords="offset points", ha=align, va="center", fontsize=8.5, zorder=5)
    beyond = [paper for paper in diag if not in_range(paper)]
    if beyond:
        points = ", ".join(f"({paper['dor_sens_spec']:,.0f}, {paper['dor_ppv_npv']:,.0f})" for paper in beyond)
        noun = "paper" if len(beyond) == 1 else "papers"
        ax.text(0.355, 0.98, f"{len(beyond)} {noun} beyond axes:\n{points}", transform=ax.transAxes,
                ha="left", va="top", fontsize=8.5, linespacing=1.15, zorder=5)
    ax.text(math.sqrt(low), 18, "Opposite\nsides of 1", ha="center", va="center", fontsize=8.5, linespacing=1.15)
    ax.text(math.sqrt(high), 0.45, "Opposite sides of 1", ha="center", va="center", fontsize=8.5)
    ax.text(0.85, 0.075, "Identity", ha="right", va="center", fontsize=8.5)
    ax.set_xlim(low, high)
    ax.set_ylim(low, high)
    ticks = [0.1, 1, 10, 100]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{tick:g}" for tick in ticks])
    ax.set_yticks(ticks)
    ax.set_yticklabels([f"{tick:g}" for tick in ticks])
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.tick_params(which="minor", length=0)
    ax.set_xlabel("DOR from sensitivity and specificity")
    ax.set_ylabel("DOR from PPV and NPV")
    ax.set_title("(a) Implied odds ratios, worst row per paper")

    # (b) Severity of every flagged paper. Coordinates are square roots, so papers near zero stay visible.
    ax = add_axes_inches(fig, 4.00, 0.48, 2.65, 2.20)
    x_max, y_max = 4.0, 8.7
    for value in SHIFT_THRESHOLDS:
        ax.axvline(math.sqrt(value), zorder=1, **threshold_style)
        ax.text(math.sqrt(value) + 0.05, y_max - 0.05, f"{value:g} pp", ha="left", va="top", fontsize=8.5)
    for value in NPV_THRESHOLDS:
        ax.axhline(math.sqrt(value), zorder=1, **threshold_style)
        ax.text(x_max - 0.03, math.sqrt(value) + 0.07, f"{value:g} pp", ha="right", va="bottom", fontsize=8.5)

    def position(paper):
        return math.sqrt(paper["min_uniform_shift_pp"]), math.sqrt(abs(paper["implied_npv_signed_gap_pp"]))

    for group, style in ((same, same_style), (opposite, opposite_style)):
        points = [position(paper) for paper in group]
        ax.plot([x for x, _ in points], [y for _, y in points], zorder=4, **style)
    for case_id, offset, align in (("B2-2X2-01", -6, "right"), ("B2-2X2-02", 6, "left")):
        ax.annotate(case_id, position(by_case[case_id]), xytext=(offset, 0), textcoords="offset points",
                    ha=align, va="center", fontsize=8.5, zorder=5)
    # These two cases have close neighbors, so their labels sit to the right with leader lines.
    for case_id, label_y in (("B2-2X2-04", 4.32), ("B2-2X2-06", 3.55)):
        ax.annotate(case_id, position(by_case[case_id]), xytext=(2.46, label_y), textcoords="data",
                    ha="left", va="center", fontsize=8.5, zorder=5,
                    arrowprops=dict(arrowstyle="-", linewidth=0.6, color=BLACK, shrinkA=1, shrinkB=3, relpos=(0, 0.5)))
    below = sum(
        paper["min_uniform_shift_pp"] < min(SHIFT_THRESHOLDS)
        and abs(paper["implied_npv_signed_gap_pp"]) < min(NPV_THRESHOLDS)
        for paper in diag
    )
    ax.text(2.46, 1.05, f"{below} papers below\nevery threshold", ha="left", va="center", fontsize=8.5, linespacing=1.15)
    x_ticks, y_ticks = [0, 1, 2, 5, 10], [0, 5, 10, 20, 40, 60]
    ax.set_xticks([math.sqrt(tick) for tick in x_ticks])
    ax.set_xticklabels([str(tick) for tick in x_ticks])
    ax.set_yticks([math.sqrt(tick) for tick in y_ticks])
    ax.set_yticklabels([str(tick) for tick in y_ticks])
    ax.set_xlim(-0.12, x_max)
    ax.set_ylim(-0.25, y_max)
    ax.set_xlabel("Minimum uniform shift (pp)")
    ax.set_ylabel("|Implied − printed NPV| (pp)")
    ax.set_title(f"(b) Severity, square-root axes ({len(diag)} papers)")
    save(fig, "fig2_grim2x2_dor")


def fig3_se_and_ba_severity():
    fig = plt.figure(figsize=(WIDTH, 2.72))

    # (a) Spherical-equivalent excess, with values above the cap collected in the last bin.
    cap, width = 2.0, 0.125
    ax = add_axes_inches(fig, 0.50, 0.48, 2.75, 1.96)
    edges = [i * width for i in range(int(cap / width) + 1)]
    ax.hist([min(value, cap) for value in se_excess], bins=edges, color=SKY, edgecolor=BLACK, linewidth=0.6, zorder=2)
    counts = (material["se_excess_ge_025D_secondary"], material["se_excess_ge_050D"])
    for threshold, count, color in zip(SE_THRESHOLDS, counts, (BLUE, VERMILLION)):
        ax.axvline(threshold, linestyle="--", linewidth=1.1, color=color, zorder=3,
                   label=f"≥{threshold:.2f} D ({count} papers)")
    capped = sorted(value for value in se_excess if value > cap)
    ax.annotate(
        f"{len(capped)} papers beyond {cap:.1f} D\n(" + " and ".join(f"{two_decimals(value)} D" for value in capped) + ")",
        xy=(cap - width / 2, len(capped) + 0.2), xytext=(cap, 7.6), ha="right", va="center", linespacing=1.15,
        arrowprops=dict(arrowstyle="-|>", linewidth=0.6, color=BLACK, mutation_scale=7, shrinkA=1, shrinkB=0,
                        relpos=(0.93, 0)),
    )
    ax.set_xlim(0, cap + 0.04)
    ax.set_xticks([0, 0.5, 1.0, 1.5, 2.0])
    ax.set_xticklabels(["0", "0.5", "1.0", "1.5", "≥2.0"])
    ax.set_ylim(0, 23)
    ax.set_yticks([0, 5, 10, 15, 20])
    ax.set_xlabel("Minimum SE excess beyond rounding (D)")
    ax.set_ylabel("Flagged papers")
    ax.set_title(f"(a) Spherical-equivalent excess ({len(se_excess)} papers)")
    add_grid(ax)
    ax.legend(loc="upper right", frameon=False, handlelength=1.8, handletextpad=0.5, borderaxespad=0.2, borderpad=0)

    # (b) Implied Bland-Altman ratio. The band label sits above every bar.
    ax = add_axes_inches(fig, 3.90, 0.48, 2.75, 1.96)
    edges = [i * 0.25 for i in range(18)]
    ax.axvspan(K_LO, K_HI, color=BAND_TINT, linewidth=0, zorder=0)
    ax.hist(ba_k, bins=edges, color=GREEN, edgecolor=BLACK, linewidth=0.6, zorder=2)
    ax.text((K_LO + K_HI) / 2, 2.58, f"Admissible multiplier\nk = {K_LO:.2f} to {K_HI:.2f}", ha="center", va="center",
            linespacing=1.15, zorder=4)
    ax.set_xlim(0, edges[-1])
    ax.set_xticks([0, 1, 2, 3, 4])
    ax.set_ylim(0, 3)
    ax.set_yticks([0, 1, 2])
    ax.set_xlabel("Implied ratio, (upper − lower) / (2 SD)")
    ax.set_ylabel("Flagged papers")
    ax.set_title(f"(b) Bland–Altman ratio ({len(ba_k)} of {len(ba_asym)} papers)")
    add_grid(ax)
    save(fig, "fig3_se_and_ba_severity")


def fig4_circular_axis_witness():
    """Double-angle plot of two equal-magnitude eyes. One data unit is one inch."""
    axes_deg = (5.0, 175.0)
    height = 2.70
    unit = [(math.cos(math.radians(2 * a)), math.sin(math.radians(2 * a))) for a in axes_deg]
    vector_mean = (sum(x for x, _ in unit) / len(unit), sum(y for _, y in unit) / len(unit))
    vector_axis = round(math.degrees(math.atan2(vector_mean[1], vector_mean[0])) / 2, 6) % 180
    naive_axis = sum(axes_deg) / len(axes_deg)
    naive = (math.cos(math.radians(2 * naive_axis)), math.sin(math.radians(2 * naive_axis)))
    require(close(vector_axis, 0.0, 1e-6) and close(naive_axis, 90.0, 1e-9), "circular-axis witness")

    fig = plt.figure(figsize=(WITNESS_WIDTH, height))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-WITNESS_WIDTH / 2, WITNESS_WIDTH / 2)
    ax.set_ylim(-height / 2, height / 2)
    ax.set_aspect("equal")
    ax.axis("off")

    ax.add_patch(Circle((0, 0), 1.0, facecolor="none", edgecolor=BLACK, linewidth=0.8, zorder=2))
    ax.add_patch(Circle((0, 0), 0.5, facecolor="none", edgecolor=GRID, linewidth=0.5, linestyle="--", alpha=0.5, zorder=1))
    for angle in range(0, 180, 45):
        x, y = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        ax.plot([-x, x], [-y, y], linestyle="--", linewidth=0.5, color=GRID, alpha=0.5, zorder=1)

    def arrow(tip, color, linewidth, linestyle="-"):
        ax.annotate("", xy=tip, xytext=(0, 0), zorder=4,
                    arrowprops=dict(arrowstyle="-|>", color=color, linewidth=linewidth, linestyle=linestyle,
                                    mutation_scale=10, shrinkA=0, shrinkB=0))

    for tip in unit:
        arrow(tip, BLUE, 1.5)
    arrow(vector_mean, GREEN, 2.0)
    arrow(naive, VERMILLION, 2.0, "--")

    # Labels stay outside the circle. Thin leader lines join the two eyes to their arrow tips.
    label_x = 1.24
    for number, (axis, tip, label_y) in enumerate(zip(axes_deg, unit, (0.58, -0.58)), start=1):
        ax.text(label_x, label_y, f"Eye {number}: axis {axis:.0f}°\n(2θ = {2 * axis:.0f}°)", ha="left", va="center",
                linespacing=1.2)
        ax.plot([1.03 * tip[0], label_x - 0.04], [1.03 * tip[1], label_y], linewidth=0.6, color=BLACK, zorder=3)
    ax.text(label_x, 0, f"Thibos vector mean:\naxis {vector_axis:.0f}° (2θ = {2 * vector_axis:.0f}°)", ha="left",
            va="center", linespacing=1.2)
    ax.text(-label_x + 0.10, 0, f"Arithmetic mean:\naxis {naive_axis:.0f}° (2θ = {2 * naive_axis:.0f}°)", ha="right",
            va="center", linespacing=1.2)
    ax.text(0, 1.08, "2θ = 90°", ha="center", va="bottom")
    ax.text(0, -1.08, "2θ = 270°", ha="center", va="top")
    save(fig, "fig4_circular_axis_witness")


if __name__ == "__main__":
    check_receipts()
    fig1_prevalence_rates()
    fig2_grim2x2_dor()
    fig3_se_and_ba_severity()
    fig4_circular_axis_witness()
