#!/usr/bin/env python3
"""Planted-fault FormalGen-style mutation calibration benchmark (24 faults + 24 clean controls)."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from optics_checker import check_se_z3, check_diagnostic_2x2, check_bland_altman_z3

BASE = Path(__file__).resolve().parent.parent


def run_calibration() -> dict:
    # 24 planted faults across all 3 exact Z3/CP-SAT checkers
    planted_faults = [
        # 8 SE faults (rounding-impossible under BOTH +C/2 and -C/2)
        ("F01_SE_0.50D_shift", "se", ("-3.00", "-1.00", "-4.00")),
        ("F02_SE_copy_sphere", "se", ("-2.50", "-1.20", "-2.50")),
        ("F03_SE_forgot_div2", "se", ("-1.00", "-2.00", "-3.00")),
        ("F04_SE_subtle_0.08D", "se", ("-4.12", "-0.84", "-4.62")),
        ("F05_SE_plus_cyl_bad", "se", ("+1.25", "+1.50", "+2.50")),
        ("F06_SE_typo_digit", "se", ("-5.25", "-1.50", "-5.00")),
        ("F07_SE_coarse_1dec_fail", "se", ("-2.1", "-1.4", "-3.0")),
        ("F08_SE_huge_shift", "se", ("-0.50", "-2.00", "-2.50")),
        # 8 GRIM-2x2 faults (4 scale-free cross-identity UNSAT, 4 integer-N CP-SAT UNSAT)
        ("F09_2x2_cross_1", "2x2", dict(sens_raw="90.0", spec_raw="90.0", ppv_raw="90.0", npv_raw="50.0")),
        ("F10_2x2_cross_2", "2x2", dict(sens_raw="85.0", spec_raw="80.0", ppv_raw="95.0", npv_raw="60.0")),
        ("F11_2x2_cross_3", "2x2", dict(sens_raw="95.0", spec_raw="95.0", ppv_raw="70.0", npv_raw="70.0")),
        ("F12_2x2_cross_4", "2x2", dict(sens_raw="88.5", spec_raw="92.1", ppv_raw="45.0", npv_raw="80.2")),
        ("F13_2x2_int_N100", "2x2", dict(sens_raw="87.3", spec_raw="91.4", ppv_raw="82.1", npv_raw="94.1", n_total=100)),
        ("F14_2x2_int_N40_acc", "2x2", dict(sens_raw="80.0", spec_raw="80.0", acc_raw="90.0", n_total=40)),
        ("F15_2x2_int_npos_bad", "2x2", dict(sens_raw="83.0", spec_raw="90.0", n_pos=10, n_neg=20)),
        ("F16_2x2_int_acc_contradict", "2x2", dict(sens_raw="92.0", spec_raw="88.0", acc_raw="75.0", n_total=200)),
        # 8 Bland-Altman faults (4 asymmetry UNSAT, 4 width UNSAT across all k in [1.95, 2.26])
        ("F17_BA_asym_0.40", "ba", dict(bias_raw="0.10", lo_raw="-0.50", hi_raw="1.50")),
        ("F18_BA_asym_subtle", "ba", dict(bias_raw="-0.25", lo_raw="-1.10", hi_raw="0.45")),
        ("F19_BA_asym_large", "ba", dict(bias_raw="0.50", lo_raw="-1.20", hi_raw="3.20")),
        ("F20_BA_asym_1dec", "ba", dict(bias_raw="0.2", lo_raw="-1.0", hi_raw="2.0")),
        ("F21_BA_width_1sd", "ba", dict(bias_raw="0.10", sd_raw="0.50", lo_raw="-0.40", hi_raw="0.60")),
        ("F22_BA_width_3sd", "ba", dict(bias_raw="0.00", sd_raw="0.40", lo_raw="-1.20", hi_raw="1.20")),
        ("F23_BA_width_sem_confuse", "ba", dict(bias_raw="0.20", sd_raw="1.00", lo_raw="0.00", hi_raw="0.40")),
        ("F24_BA_width_bad_mult", "ba", dict(bias_raw="-0.15", sd_raw="0.80", lo_raw="-2.95", hi_raw="2.65")),
    ]

    # 24 tricky clean controls (must NOT trigger HARD_UNSAT!)
    clean_controls = [
        # 8 clean SE controls (including exact boundary rounding & unsigned-cyl conventions)
        ("C01_SE_exact", "se", ("-3.00", "-1.00", "-3.50")),
        ("C02_SE_boundary_round", "se", ("-2.15", "-0.73", "-2.52")),
        ("C03_SE_boundary_maxtol", "se", ("-1.00", "-0.50", "-1.26")),  # diff=0.01 <= 0.005+0.005+0.0025=0.0125
        ("C04_SE_unsigned_cyl", "se", ("-3.00", "1.00", "-3.50")),  # UNSIGNED_CYL_CONVENTION, NOT HARD_UNSAT!
        ("C05_SE_plus_cyl_valid", "se", ("+1.25", "+0.50", "+1.50")),
        ("C06_SE_1dec_round", "se", ("-2.1", "-0.9", "-2.6")),
        ("C07_SE_zero_cyl", "se", ("-4.25", "0.00", "-4.25")),
        ("C08_SE_mixed_decimals", "se", ("-3.1", "-1.25", "-3.73")),
        # 8 clean GRIM-2x2 controls (exact matrices + rounded percentages)
        ("C09_2x2_exact_100", "2x2", dict(sens_raw="80.0", spec_raw="90.0", ppv_raw="88.9", npv_raw="81.8", acc_raw="85.0", n_total=100)),
        ("C10_2x2_IDxDR_like", "2x2", dict(sens_raw="87.4", spec_raw="90.7", ppv_raw="74.9", npv_raw="95.7", n_total=819)),
        ("C11_2x2_small_N35", "2x2", dict(sens_raw="85.7", spec_raw="90.5", ppv_raw="85.7", npv_raw="90.5", acc_raw="88.6", n_total=35)),
        ("C12_2x2_low_prev", "2x2", dict(sens_raw="90.0", spec_raw="95.0", ppv_raw="66.7", npv_raw="98.8", n_total=200)),
        ("C13_2x2_cross_only_valid", "2x2", dict(sens_raw="92.0", spec_raw="85.0", ppv_raw="75.4", npv_raw="95.5")),
        ("C14_2x2_integer_pct", "2x2", dict(sens_raw="88", spec_raw="91", ppv_raw="79", npv_raw="95", n_total=120)),
        ("C15_2x2_known_npos_nneg", "2x2", dict(sens_raw="86.7", spec_raw="92.0", n_pos=15, n_neg=25)),
        ("C16_2x2_decimal_prop", "2x2", dict(sens_raw="0.875", spec_raw="0.925", acc_raw="0.900", n_total=80, is_percent=False)),
        # 8 clean Bland-Altman controls (1.96, 2.0, small-sample t=2.14, boundary rounding, sign-flip bias)
        ("C17_BA_exact_196", "ba", dict(bias_raw="0.12", sd_raw="0.50", lo_raw="-0.86", hi_raw="1.10")),
        ("C18_BA_mult_200", "ba", dict(bias_raw="-0.20", sd_raw="0.45", lo_raw="-1.10", hi_raw="0.70")),
        ("C19_BA_small_n_t215", "ba", dict(bias_raw="0.05", sd_raw="0.40", lo_raw="-0.81", hi_raw="0.91")),
        ("C20_BA_boundary_round", "ba", dict(bias_raw="0.10", sd_raw="0.33", lo_raw="-0.55", hi_raw="0.75")),
        ("C21_BA_sign_flip_not_hard", "ba", dict(bias_raw="0.30", lo_raw="-1.28", hi_raw="0.68")),  # SIGN_FLIPPED_BIAS_LOA, NOT HARD_UNSAT!
        ("C22_BA_1dec_exact", "ba", dict(bias_raw="0.1", sd_raw="0.5", lo_raw="-0.9", hi_raw="1.1")),
        ("C23_BA_no_sd_sym", "ba", dict(bias_raw="-0.45", lo_raw="-1.90", hi_raw="1.00")),
        ("C24_BA_tight_zero", "ba", dict(bias_raw="0.00", sd_raw="0.12", lo_raw="-0.24", hi_raw="0.24")),
    ]

    def eval_case(kind, args):
        if kind == "se":
            return check_se_z3(*args)
        elif kind == "2x2":
            return check_diagnostic_2x2(**args)
        else:
            return check_bland_altman_z3(**args)

    fault_hits = 0
    fault_results = []
    for cid, kind, args in planted_faults:
        res = eval_case(kind, args)
        caught = res["status"].startswith("HARD_UNSAT")
        if caught:
            fault_hits += 1
        fault_results.append({"id": cid, "kind": kind, "caught": caught, "status": res["status"]})

    fp_hits = 0
    control_results = []
    for cid, kind, args in clean_controls:
        res = eval_case(kind, args)
        flagged = res["status"].startswith("HARD_UNSAT")
        if flagged:
            fp_hits += 1
        control_results.append({"id": cid, "kind": kind, "flagged": flagged, "status": res["status"]})

    out = {
        "planted_faults_total": len(planted_faults),
        "planted_faults_caught": fault_hits,
        "recall": fault_hits / len(planted_faults),
        "clean_controls_total": len(clean_controls),
        "clean_controls_false_positives": fp_hits,
        "false_positive_rate": fp_hits / len(clean_controls),
        "gate_passed": (fault_hits >= 22 and fp_hits <= 1),
        "fault_details": fault_results,
        "control_details": control_results,
    }
    (BASE / "results" / "calibration_receipt.json").write_text(json.dumps(out, indent=2))
    print(f"[CALIBRATION] Recall: {fault_hits}/{len(planted_faults)} ({out['recall']:.1%}), FP: {fp_hits}/{len(clean_controls)} ({out['false_positive_rate']:.1%}), GATE_PASSED={out['gate_passed']}")
    for r in fault_results:
        if not r["caught"]:
            print("  MISSED FAULT:", r)
    for r in control_results:
        if r["flagged"]:
            print("  FALSE POSITIVE:", r)
    return out


if __name__ == "__main__":
    run_calibration()
