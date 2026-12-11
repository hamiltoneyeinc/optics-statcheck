#!/usr/bin/env python3
"""End-to-end JATS XML mutation calibration benchmark (20 planted-fault XMLs + 20 tricky clean XMLs)."""
import json
import xml.etree.ElementTree as ET
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "src"))
from audit_pmc_corpus import audit_article_element


def make_xml(title: str, caption: str, headers: list[str], rows: list[list[str]], foot: str = "") -> ET.Element:
    th_xml = "".join(f"<th>{h}</th>" for h in headers)
    tr_xml = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    xml_str = f"""<article>
      <article-meta>
        <title-group><article-title>{title}</article-title></title-group>
        <abstract><p>Clinical ophthalmology cohort study.</p></abstract>
      </article-meta>
      <body>
        <table-wrap id="t1"><label>Table 1</label>
          <caption><p>{caption}</p></caption>
          <table><thead><tr>{th_xml}</tr></thead><tbody>{tr_xml}</tbody></table>
          <table-wrap-foot><p>{foot}</p></table-wrap-foot>
        </table-wrap>
      </body>
    </article>"""
    return ET.fromstring(xml_str)


def run_xml_calibration() -> dict:
    # 20 planted-fault JATS XML articles (7 SE, 7 Diagnostic 2x2, 6 Bland-Altman)
    faults = [
        ("XF01_SE_row_0.50D", make_xml("Refraction study", "Preop refraction", ["Parameter", "Group A"], [["Sphere (D)", "-3.00 ± 1.20"], ["Cylinder (D)", "-1.00 ± 0.50"], ["Spherical equivalent (D)", "-4.00 ± 1.30"]])),
        ("XF02_SE_col_0.40D", make_xml("LASIK outcomes", "Postop data", ["Cohort", "Sphere", "Cylinder", "SE"], [["Myopic", "-1.20 ± 0.80", "-0.80 ± 0.40", "-2.00 ± 0.90"]])),
        ("XF03_SE_mean_col", make_xml("Cataract study", "Refraction means", ["Metric", "Mean", "SD"], [["Sphere", "-2.50", "1.10"], ["Cylinder", "-1.20", "0.40"], ["Spherical equivalent", "-2.50", "1.15"]])),
        ("XF04_SE_plus_cyl", make_xml("Hyperopia study", "Refraction", ["Param", "All eyes"], [["Sphere", "+2.00 ± 1.00"], ["Cylinder", "+1.00 ± 0.50"], ["MRSE", "+3.20 ± 1.10"]])),
        ("XF05_SE_subtle_0.08", make_xml("SMILE study", "Refraction", ["Param", "1 month"], [["Sphere", "-4.12 ± 1.05"], ["Cylinder", "-0.84 ± 0.42"], ["Spherical equivalent", "-4.62 ± 1.09"]])),
        ("XF06_SE_forgot_half", make_xml("Toric IOL", "Refraction", ["Group", "Sphere", "Cylinder", "SEQ"], [["Toric", "-0.50 ± 0.30", "-2.00 ± 0.50", "-2.50 ± 0.45"]])),
        ("XF07_SE_spaced_sign_bad", make_xml("ICL study", "Refraction", ["Param", "Postop"], [["Sphere", "+ 0.50 ± 0.40"], ["Cylinder", "- 1.00 ± 0.30"], ["SE", "- 0.50 ± 0.45"]])),
        ("XF08_2x2_oct_ai", make_xml("AI OCT detection", "Diagnostic accuracy", ["Disease", "Sensitivity", "Specificity", "PPV", "NPV"], [["Wet AMD", "91.4%", "79.8%", "81.5%", "75.0%"]])),
        ("XF09_2x2_dr_screen", make_xml("DR screening", "Performance", ["Model", "Sensitivity (%)", "Specificity (%)", "PPV (%)", "NPV (%)"], [["CNN-v1", "85.0 (80.1-89.2)", "80.0 (75.0-84.5)", "95.0 (90.0-98.0)", "60.0 (55.0-65.0)"]])),
        ("XF10_2x2_glaucoma", make_xml("Glaucoma screening", "Accuracy", ["Test", "Sens", "Spec", "PPV", "NPV"], [["RNFL", "95.0", "95.0", "70.0", "70.0"]])),
        ("XF11_2x2_kc_prop", make_xml("Keratoconus AI", "Metrics", ["Metric", "Sensitivity", "Specificity", "PPV", "NPV"], [["D-Index", "0.82", "0.98", "0.94", "0.84"]])),
        ("XF12_2x2_vf_prop", make_xml("VF progression", "Model metrics", ["Model", "Sensitivity", "Specificity", "PPV", "NPV"], [["Hybrid", "0.59", "0.53", "0.15", "0.96"]])),
        ("XF13_2x2_perim", make_xml("Perimetry", "Accuracy", ["Param", "Sensitivity", "Specificity", "PPV", "NPV"], [["PSL", "60", "83", "75", "87"]])),
        ("XF14_2x2_biomarker", make_xml("PDR biomarkers", "ROC metrics", ["Marker", "Sensitivity", "Specificity", "PPV", "NPV"], [["VEGF", "76.43", "85.19", "88.42", "71.90"]])),
        ("XF15_BA_asym", make_xml("Biometer agreement", "Bland-Altman", ["Param", "Mean difference", "SD", "95% LoA"], [["AL (mm)", "0.10", "0.50", "-0.50 to 1.50"]])),
        ("XF16_BA_split_asym", make_xml("Tomography agreement", "Agreement", ["Param", "Mean bias", "Lower LoA", "Upper LoA"], [["Kmax", "-0.25", "-1.10", "0.45"]])),
        ("XF17_BA_width_1sd", make_xml("IOP agreement", "Agreement", ["Param", "Mean difference", "SD", "95% LoA"], [["IOP", "0.10", "0.50", "-0.40 to 0.60"]])),
        ("XF18_BA_width_3sd", make_xml("Pachymetry", "Bland-Altman", ["Param", "Bias", "SD", "Limits of agreement"], [["CCT", "0.00", "0.40", "-1.20, 1.20"]])),
        ("XF19_BA_split_width", make_xml("OCT agreement", "Agreement", ["Param", "Mean difference", "SD", "Lower LoA", "Upper LoA"], [["RNFL", "0.20", "1.00", "0.00", "0.40"]])),
        ("XF20_BA_inline_sd_asym", make_xml("Refraction agreement", "Bland-Altman", ["Param", "Mean difference ± SD", "95% LoA"], [["SE", "0.50 ± 0.40", "-1.20 to 3.20"]])),
    ]

    # 20 tricky clean JATS XML controls (must produce ZERO hard UNSAT flags!)
    controls = [
        ("XC01_SE_spaced_minus_valid", make_xml("Refraction", "Preop", ["Param", "Preop"], [["Sphere", "+ 0.14 ± 3.82"], ["Cylinder", "- 1.59 ± 0.91"], ["Spherical equivalent", "- 0.66 ± 3.86"]])),
        ("XC02_SE_SD_col_ignored", make_xml("IOL study", "Postop", ["Param", "Mean", "SD"], [["Sphere", "-0.50", "0.52"], ["Cylinder", "-0.40", "0.36"], ["SE", "-0.70", "0.47"]])),
        ("XC03_SE_ICC_ignored", make_xml("Repeatability", "ICC", ["Param", "ICC", "Correlation rs"], [["Sphere", "0.97", "0.97"], ["Cylinder", "0.82", "0.82"], ["SE", "0.97", "0.97"]])),
        ("XC04_SE_minmax_ignored", make_xml("Refraction", "Range", ["Stat", "Sphere", "Cylinder", "SE"], [["Minimum", "-0.50", "0.00", "0.25"], ["Maximum", "0.25", "0.50", "-0.50"]])),
        ("XC05_SE_median_ignored", make_xml("Refraction", "Median (IQR) values", ["Param", "Group 1"], [["Sphere", "-2.00 ± 1.00"], ["Cylinder", "-1.50 ± 0.50"], ["SE", "-3.50 ± 1.20"]])),
        ("XC06_SE_unsigned_cyl", make_xml("Astigmatism", "Refraction", ["Param", "All"], [["Sphere", "-3.00 ± 1.00"], ["Cylinder", "1.00 ± 0.50"], ["SE", "-3.50 ± 1.10"]])),
        ("XC07_SE_boundary_round", make_xml("Myopia", "Refraction", ["Param", "All"], [["Sphere", "-1.00 ± 0.50"], ["Cylinder", "-0.50 ± 0.25"], ["SE", "-1.26 ± 0.52"]])),
        ("XC08_SE_corneal_cyl_ignored", make_xml("Keratometry", "Corneal data", ["Param", "All"], [["Sphere", "-2.00 ± 1.00"], ["Corneal astigmatism", "-1.50 ± 0.50"], ["SE", "-3.50 ± 1.10"]])),
        ("XC09_2x2_exact_valid", make_xml("DR AI", "Accuracy", ["Model", "Sensitivity", "Specificity", "PPV", "NPV"], [["AI", "87.4 (82.0-91.5)", "90.7 (88.1-93.0)", "74.9 (69.0-80.2)", "95.7 (93.8-97.1)"]])),
        ("XC10_2x2_meta_ignored", make_xml("Systematic review and meta-analysis of DR AI", "Pooled accuracy", ["Subgroup", "Sensitivity", "Specificity", "PPV", "NPV"], [["All studies", "90.0", "90.0", "90.0", "50.0"]])),
        ("XC11_2x2_kfold_ignored", make_xml("5-fold cross-validation of glaucoma AI", "Fold mean accuracy", ["Model", "Sensitivity", "Specificity", "PPV", "NPV"], [["CNN", "85.0", "80.0", "95.0", "60.0"]])),
        ("XC12_2x2_macro_ignored", make_xml("Multi-class OCT AI", "Macro-average metrics", ["Row", "Sensitivity", "Specificity", "PPV", "NPV"], [["Macro-average", "90.0", "90.0", "90.0", "50.0"]])),
        ("XC13_2x2_prop_valid", make_xml("Glaucoma test", "Accuracy", ["Test", "Sensitivity", "Specificity", "PPV", "NPV"], [["OCT", "0.800", "0.900", "0.889", "0.818"]])),
        ("XC14_2x2_100pct_skip", make_xml("Small cohort", "Accuracy", ["Test", "Sensitivity", "Specificity", "PPV", "NPV"], [["Test", "100.0", "95.0", "80.0", "100.0"]])),
        ("XC15_BA_inline_ci_valid", make_xml("Refraction agreement", "Bland-Altman", ["Param", "Mean difference", "SD", "95% LoA"], [["J0", "0.033", "0.285", "-0.526 (-0.590, -0.462) to 0.591 (0.527, 0.656)"]])),
        ("XC16_BA_split_valid", make_xml("Biometry", "Agreement", ["Param", "Bias", "SD", "Lower LoA", "Upper LoA"], [["AL", "0.12", "0.50", "-0.86", "1.10"]])),
        ("XC17_BA_mult2_valid", make_xml("Keratometry", "Agreement", ["Param", "Bias", "SD", "95% LoA"], [["K1", "-0.20", "0.45", "-1.10 to 0.70"]])),
        ("XC18_BA_small_t_valid", make_xml("Pachymetry", "Agreement", ["Param", "Bias", "SD", "95% LoA"], [["CCT", "0.05", "0.40", "-0.81 to 0.91"]])),
        ("XC19_BA_nonparam_ignored", make_xml("Tonometry", "Nonparametric percentile LoA", ["Param", "Mean bias", "95% LoA"], [["IOP", "0.10", "-0.50 to 1.50"]], foot="2.5th and 97.5th percentile LoA")),
        ("XC20_BA_ci_not_loa", make_xml("Agreement", "Bias and 95% CI", ["Param", "Mean difference", "95% CI"], [["SE", "0.10", "-0.50 to 1.50"]])),
    ]

    meta = {"doi": "10.0000/test", "journal": "Synthetic", "year": "2026"}
    f_caught = 0
    f_details = []
    for cid, el in faults:
        r = audit_article_element(el, cid, meta)["counts"]
        hit = (r["se_hard_unsat"] + r["diag_hard_unsat"] + r["ba_hard_unsat"]) > 0
        f_caught += int(hit)
        f_details.append({"id": cid, "caught": hit, "counts": r})

    c_fp = 0
    c_details = []
    for cid, el in controls:
        r = audit_article_element(el, cid, meta)["counts"]
        fp = (r["se_hard_unsat"] + r["diag_hard_unsat"] + r["ba_hard_unsat"]) > 0
        c_fp += int(fp)
        c_details.append({"id": cid, "flagged": fp, "counts": r})

    out = {
        "xml_faults_total": len(faults),
        "xml_faults_caught": f_caught,
        "xml_recall": f_caught / len(faults),
        "xml_controls_total": len(controls),
        "xml_controls_false_positives": c_fp,
        "xml_false_positive_rate": c_fp / len(controls),
        "gate_passed": (f_caught >= 18 and c_fp <= 1),
        "fault_details": f_details,
        "control_details": c_details,
    }
    (BASE / "results" / "xml_calibration_receipt.json").write_text(json.dumps(out, indent=2))
    print(f"[XML E2E CALIBRATION] Recall: {f_caught}/{len(faults)} ({out['xml_recall']:.1%}), FP: {c_fp}/{len(controls)} ({out['xml_false_positive_rate']:.1%}), GATE_PASSED={out['gate_passed']}")
    for d in f_details:
        if not d["caught"]:
            print("  MISSED:", d["id"])
    for d in c_details:
        if d["flagged"]:
            print("  FP:", d["id"])


if __name__ == "__main__":
    run_xml_calibration()
