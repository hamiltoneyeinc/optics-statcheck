#!/usr/bin/env python3
"""Hardened JATS XML table parser and formal Z3/CP-SAT auditor for PMC OA eye papers (v2).

Zero-false-positive discipline:
- Expands rowspan/colspan into exact 2D grids.
- Handles optional whitespace after +/- signs (e.g. "- 1.59 ± 0.91").
- Restricts SE linearity strictly to explicit Mean±SD or Mean-labeled rows/cols,
  rejecting SD, Stdev, Min, Max, Median, IQR, ICC, Correlation, p-value, and deltas.
- Rejects meta-analyses, systematic reviews, k-fold/cross-validation averages, and
  pooled/macro-averaged diagnostic tables from GRIM-2x2 (Jensen's inequality guard).
- Strips parenthetical 95% CIs before parsing Bland-Altman LoAs and supports both
  combined 95% LoA columns and split Lower/Upper LoA columns.
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from typing import Optional
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from optics_checker import (
    normalize_minus,
    parse_printed_number,
    check_se_z3,
    check_diagnostic_2x2,
    check_bland_altman_z3,
)

BASE = Path(__file__).resolve().parent.parent
RAW_DIR = BASE / "data" / "raw_xml"

NONPARAM_RE = re.compile(
    r"\b(median|iqr|interquartile|percentile|min\b|minimum|max\b|maximum|range\b|"
    r"geometric|log[- ]?transform|ratio|wilcoxon|mann[- ]?whitney|kruskal)\b",
    re.I,
)
SUMMARY_STAT_REJECT_RE = re.compile(
    r"\b(sd\b|stdev|std\.?\s*dev|standard\s+deviation|variance|var\b|sem\b|"
    r"standard\s+error|icc|iccc|correlation|pearson|spearman|r2|r²|rs\b|"
    r"p[- ]?value|sig\.?\b|skew|kurtosis|ci\b|95%\s*ci|confidence\s+interval|"
    r"min\b|minimum|max\b|maximum|median|iqr|range|diff|difference|change|delta|error)\b",
    re.I,
)
MEAN_LABEL_RE = re.compile(r"\b(mean|average|avg)\b", re.I)
MEAN_PM_SD_RE = re.compile(
    r"([+-]?\s*\d+(?:\.\d+)?)\s*(?:±|\+/-|\+-)\s*(\d+(?:\.\d+)?)"
)
PLAIN_NUM_RE = re.compile(r"^\s*([+-]?\s*\d+(?:\.\d+)?)\s*%?\s*(?:\([^)]*\))?\s*$")
PAREN_RE = re.compile(r"\([^)]*\)|\[[^\]]*\]")
LOA_PAIR_RE = re.compile(
    r"([+-]?\s*\d+(?:\.\d+)?)\s*(?:to|,|;|~|–|—)\s*([+-]?\s*\d+(?:\.\d+)?)",
    re.I,
)
POOLED_OR_FOLD_RE = re.compile(
    r"\b(meta[- ]?analysis|systematic\s+review|pooled|bivariate\s+random|"
    r"hierarchical\s+summary|hsroc|sroc|macro[- ]?avg|macro[- ]?average|"
    r"micro[- ]?avg|weighted\s+average|cross[- ]?validation|k[- ]?fold|"
    r"5[- ]?fold|10[- ]?fold|bootstrap\s+mean|mean\s+across\s+folds|"
    r"average\s+across|mean\s*\(\s*sd\s*\))\b",
    re.I,
)


def compact_sign(s: str) -> str:
    return re.sub(r"([+-])\s+(\d)", r"\1\2", s.strip())


def cell_text(el: Optional[ET.Element]) -> str:
    if el is None:
        return ""
    txt = "".join(el.itertext())
    txt = re.sub(r"\s+", " ", txt).strip()
    return normalize_minus(txt)


def expand_table_grid(table_el: ET.Element) -> tuple[list[list[str]], list[list[str]]]:
    def expand_section(sec_el: Optional[ET.Element]) -> list[list[str]]:
        if sec_el is None:
            return []
        rows: list[list[str]] = []
        occupied: dict[tuple[int, int], str] = {}
        for r_idx, tr in enumerate(sec_el.findall("./tr")):
            row_vals: list[str] = []
            c_idx = 0
            for cell in list(tr):
                if cell.tag not in ("td", "th"):
                    continue
                while (r_idx, c_idx) in occupied:
                    row_vals.append(occupied.pop((r_idx, c_idx)))
                    c_idx += 1
                txt = cell_text(cell)
                try:
                    rs = max(1, int(cell.attrib.get("rowspan", "1")))
                except ValueError:
                    rs = 1
                try:
                    cs = max(1, int(cell.attrib.get("colspan", "1")))
                except ValueError:
                    cs = 1
                for dr in range(rs):
                    for dc in range(cs):
                        if dr == 0:
                            row_vals.append(txt)
                        else:
                            occupied[(r_idx + dr, c_idx + dc)] = txt
                c_idx += cs
            while (r_idx, c_idx) in occupied:
                row_vals.append(occupied.pop((r_idx, c_idx)))
                c_idx += 1
            rows.append(row_vals)
        if not rows:
            return []
        max_c = max(len(r) for r in rows)
        return [r + [""] * (max_c - len(r)) for r in rows]

    thead = expand_section(table_el.find(".//thead"))
    tbody = expand_section(table_el.find(".//tbody"))
    if not thead and tbody:
        thead = [tbody[0]]
        tbody = tbody[1:]
    if thead and tbody:
        max_c = max(max(len(r) for r in thead), max(len(r) for r in tbody))
        thead = [r + [""] * (max_c - len(r)) for r in thead]
        tbody = [r + [""] * (max_c - len(r)) for r in tbody]
    return thead, tbody


def col_headers(thead: list[list[str]]) -> list[str]:
    if not thead:
        return []
    n_cols = len(thead[0])
    out = []
    for c in range(n_cols):
        parts = []
        for r in thead:
            val = r[c].strip()
            if val and (not parts or parts[-1] != val):
                parts.append(val)
        out.append(" | ".join(parts))
    return out


def extract_mean_sd(txt: str) -> tuple[Optional[str], Optional[str], bool]:
    if NONPARAM_RE.search(txt):
        return None, None, False
    m = MEAN_PM_SD_RE.search(txt)
    if m:
        return compact_sign(m.group(1)), compact_sign(m.group(2)), True
    m2 = PLAIN_NUM_RE.match(txt)
    if m2:
        return compact_sign(m2.group(1)), None, False
    return None, None, False


def extract_point_est(txt: str) -> Optional[str]:
    s = txt.strip()
    if not s or "±" in s or "+/-" in s or "+-" in s:
        return None
    m = re.match(r"^\s*([+-]?\s*\d+(?:\.\d+)?)\s*%?\s*(?:\(|\[|$|\*)", s)
    if not m:
        return None
    rest = s[m.end(1):].lstrip()
    if rest.startswith("%"):
        rest = rest[1:].lstrip()
    if rest and not (rest.startswith("(") or rest.startswith("[") or rest.startswith("*")):
        return None
    return compact_sign(m.group(1))


def classify_refraction_label(lbl: str) -> Optional[str]:
    low = lbl.lower()
    if re.search(
        r"\b(error|change|diff|difference|delta|target|predict|corneal|kerato|"
        r"anterior|posterior|aberration|axis|sia|tia|induced|residual|j0|j45|"
        r"vector|median|iqr|range|ratio|iol|add|within|percent|%|p[- ]?value|"
        r"age|axial|al\b|standard\s+error|sd\b|stdev|icc|corr|simk|k1|k2|km)\b",
        low,
    ):
        return None
    if re.search(r"\b(spherical\s+equivalent|mrse|seq|ser)\b", low) or re.match(
        r"^\s*se\s*(\(d\)|\(diopter|,|\s|$)", low
    ):
        return "SE"
    if re.search(r"\b(sphere|spherical\s+refraction|spherical\s+power|sph)\b", low) and "equivalent" not in low:
        return "S"
    if re.search(r"\b(cylinder|cylindrical\s+power|cylindrical\s+refraction|refractive\s+astigmatism|cyl)\b", low):
        return "C"
    return None


def is_axis_row(lbl: str, table_ctx: str) -> bool:
    low = lbl.lower()
    if not re.search(r"\baxis\b", low):
        return False
    if re.search(
        r"\b(axial|shift|rotat|misalign|error|diff|difference|change|delta|tilt|"
        r"vector|circular|j0|j45|median|iqr|range|short|long|visual\s+axis|"
        r"optical\s+axis|pupillary|kappa|alpha|antero|x-axis|y-axis|z-axis|"
        r"abs|absolute|deviation)\b",
        low,
    ):
        return False
    if re.search(r"(°|deg|astig|cyl|toric|refract|kerato|steep|flat)", low + " " + table_ctx.lower()):
        return True
    return False


def classify_diag_header(h: str) -> Optional[str]:
    low = h.lower()
    if re.search(r"\b(p[- ]?value|auc|auroc|roc|f1|kappa|threshold|cutoff|cut-off)\b", low) and not re.search(
        r"\b(sensitivity|specificity|ppv|npv|accuracy|positive\s+predictive|negative\s+predictive)\b", low
    ):
        return None
    if re.search(r"\b(sensitivity|sens\.?)\b", low) and "specificity" not in low:
        return "sens"
    if re.search(r"\b(specificity|spec\.?)\b", low) and "sensitivity" not in low:
        return "spec"
    if re.search(r"\b(ppv|positive\s+predictive\s+value)\b", low) and "npv" not in low and "negative" not in low:
        return "ppv"
    if re.search(r"\b(npv|negative\s+predictive\s+value)\b", low) and "ppv" not in low and "positive" not in low:
        return "npv"
    if re.search(r"\b(accuracy|acc\.?)\b", low) and not re.search(r"(sensitivity|specificity|ppv|npv|balanced)", low):
        return "acc"
    return None


def classify_ba_header(h: str) -> Optional[str]:
    low = h.lower()
    if re.search(r"\b(95%\s*ci|confidence\s+interval|p[- ]?value|icc|pearson|spearman|r2|r²|correlation)\b", low) and not re.search(
        r"\b(loa|limits?\s+of\s+agreement)\b", low
    ):
        return None
    if re.search(r"\b(loa|limits?\s+of\s+agreement)\b", low):
        if re.search(r"\b(width|span|range)\b", low) and not re.search(r"(lower|upper|95%)", low):
            return None
        if re.search(r"\b(lower|low|min)\b", low) and not re.search(r"\b(upper|high|max)\b", low):
            return "loa_lo"
        if re.search(r"\b(upper|high|max)\b", low) and not re.search(r"\b(lower|low|min)\b", low):
            return "loa_hi"
        return "loa"
    if re.search(r"\b(mean\s+diff(?:erence)?s?|mean\s+bias|bias|md\b|mean\s+error|difference\s*\(mean)\b", low) and not re.search(
        r"\b(absolute|mae|median|95%\s*ci|ci\b)\b", low
    ):
        return "bias"
    if re.search(r"(?:^|\|\s*)(sd\b|sd\s+of\s+diff|standard\s+deviation)", low):
        return "sd"
    return None


def parse_loa_cell(txt: str) -> Optional[tuple[str, str]]:
    if NONPARAM_RE.search(txt):
        return None
    # Strip parenthetical 95% CIs like "-0.526 (-0.590, -0.462) to 0.591 (0.527, 0.656)"
    stripped = PAREN_RE.sub(" ", txt)
    stripped = re.sub(r"\s+", " ", stripped).strip()
    m = LOA_PAIR_RE.search(stripped)
    if m:
        return compact_sign(m.group(1)), compact_sign(m.group(2))
    # Fallback for spaced hyphen between two numbers: "-0.86 - 1.10"
    m2 = re.search(r"([+-]?\s*\d+(?:\.\d+)?)\s+-\s+([+-]?\s*\d+(?:\.\d+)?)", stripped)
    if m2:
        return compact_sign(m2.group(1)), compact_sign(m2.group(2))
    return None


def compute_implied_npv_exact(sens: float, spec: float, ppv: float, npv: float, is_pct: bool) -> tuple[Optional[float], Optional[float]]:
    """Return (implied_npv_display, signed_gap_pp = (implied - printed) in pp) computed BEFORE rounding."""
    sc = 100.0 if is_pct else 1.0
    s, p, v, n = sens / sc, spec / sc, ppv / sc, npv / sc
    if not (0 < s < 1 and 0 < p < 1 and 0 < v < 1 and 0 < n < 1):
        return None, None
    odds_prev = (v / (1.0 - v)) * ((1.0 - p) / s)
    npv_imp = p / (p + (1.0 - s) * odds_prev)
    signed_gap_pp = (npv_imp - n) * 100.0
    return round(npv_imp * sc, 4 if not is_pct else 2), round(signed_gap_pp, 2)


def audit_article_element(root: ET.Element, pmcid: str, meta: dict) -> dict:
    title_el = root.find(".//article-meta/title-group/article-title")
    title = cell_text(title_el)
    abstract_el = root.find(".//article-meta/abstract")
    abstract = cell_text(abstract_el)
    article_pooled = bool(POOLED_OR_FOLD_RE.search(title + " " + abstract[:1200]))

    authors = []
    for contrib in root.findall(".//article-meta/contrib-group/contrib[@contrib-type='author']"):
        sn = contrib.findtext(".//surname") or ""
        gn = contrib.findtext(".//given-names") or ""
        if sn:
            authors.append(f"{sn} {gn}".strip())
    first_author = authors[0] if authors else "Unknown"

    se_findings = []
    axis_findings = []
    diag_findings = []
    ba_findings = []
    counts = {
        "se_checked": 0, "se_pass": 0, "se_unsigned_cyl": 0, "se_hard_unsat": 0,
        "axis_param_mean_flagged": 0,
        "diag_checked": 0, "diag_pass": 0, "diag_hard_unsat": 0,
        "ba_checked": 0, "ba_pass": 0, "ba_sign_flip": 0, "ba_hard_unsat": 0,
    }

    for t_idx, tw in enumerate(root.findall(".//table-wrap")):
        tid = tw.attrib.get("id", f"t{t_idx+1}")
        label = cell_text(tw.find("./label")) or tid
        caption = cell_text(tw.find("./caption"))
        foot = " ".join(cell_text(f) for f in tw.findall(".//table-wrap-foot"))
        table_ctx = f"{label} {caption} {foot}"
        tbl = tw.find(".//table")
        if tbl is None:
            continue
        thead, tbody = expand_table_grid(tbl)
        if not tbody:
            continue
        headers = col_headers(thead)
        table_nonparam = bool(NONPARAM_RE.search(caption + " " + foot))
        table_pooled = article_pooled or bool(POOLED_OR_FOLD_RE.search(table_ctx))

        # --- 1) SE Linearity Check (Layout A: Row-wise S, C, SE across columns) ---
        if not table_nonparam:
            row_map: dict[str, list[int]] = {"S": [], "C": [], "SE": []}
            for r_i, row in enumerate(tbody):
                kind = classify_refraction_label(row[0])
                if kind and not NONPARAM_RE.search(row[0]) and not SUMMARY_STAT_REJECT_RE.search(row[0]):
                    row_map[kind].append(r_i)
            if len(row_map["S"]) == 1 and len(row_map["C"]) == 1 and len(row_map["SE"]) == 1:
                rS, rC, rSE = row_map["S"][0], row_map["C"][0], row_map["SE"][0]
                for c_i in range(1, len(headers)):
                    ch = headers[c_i]
                    if NONPARAM_RE.search(ch) or SUMMARY_STAT_REJECT_RE.search(ch):
                        continue
                    s_m, _, s_pm = extract_mean_sd(tbody[rS][c_i])
                    c_m, _, c_pm = extract_mean_sd(tbody[rC][c_i])
                    se_m, _, se_pm = extract_mean_sd(tbody[rSE][c_i])
                    # Strict mean gate: either ALL 3 have explicit ± OR header explicitly says Mean
                    is_valid_mean = (s_pm and c_pm and se_pm) or (
                        (not s_pm and not c_pm and not se_pm) and bool(MEAN_LABEL_RE.search(ch))
                    )
                    if s_m and c_m and se_m and is_valid_mean:
                        ps, pc, pse = parse_printed_number(s_m), parse_printed_number(c_m), parse_printed_number(se_m)
                        if ps and pc and pse and abs(float(ps.value)) <= 30 and abs(float(pc.value)) <= 15 and abs(float(pse.value)) <= 30:
                            res = check_se_z3(s_m, c_m, se_m)
                            counts["se_checked"] += 1
                            if res["status"] == "PASS_EXACT":
                                counts["se_pass"] += 1
                            elif res["status"] == "UNSIGNED_CYL_CONVENTION":
                                counts["se_unsigned_cyl"] += 1
                            elif res["status"] == "HARD_UNSAT_SE":
                                counts["se_hard_unsat"] += 1
                                se_findings.append({
                                    "pmcid": pmcid, "doi": meta.get("doi"), "journal": meta.get("journal"), "year": meta.get("year"),
                                    "first_author": first_author, "title": title,
                                    "table_label": label, "table_id": tid, "caption": caption[:260], "foot": foot[:200],
                                    "layout": "row_metrics", "col_header": ch,
                                    "row_labels": {"S": tbody[rS][0], "C": tbody[rC][0], "SE": tbody[rSE][0]},
                                    "raw_cells": {"S": tbody[rS][c_i], "C": tbody[rC][c_i], "SE": tbody[rSE][c_i]},
                                    "check": res,
                                })

            # --- Layout B: Column-wise S, C, SE across rows ---
            col_map: dict[str, list[int]] = {"S": [], "C": [], "SE": []}
            for c_i, h in enumerate(headers):
                kind = classify_refraction_label(h)
                if kind and not NONPARAM_RE.search(h) and not SUMMARY_STAT_REJECT_RE.search(h):
                    col_map[kind].append(c_i)
            if len(col_map["S"]) == 1 and len(col_map["C"]) == 1 and len(col_map["SE"]) == 1:
                cS, cC, cSE = col_map["S"][0], col_map["C"][0], col_map["SE"][0]
                for r_i, row in enumerate(tbody):
                    rl = row[0]
                    if NONPARAM_RE.search(rl) or SUMMARY_STAT_REJECT_RE.search(rl):
                        continue
                    s_m, _, s_pm = extract_mean_sd(row[cS])
                    c_m, _, c_pm = extract_mean_sd(row[cC])
                    se_m, _, se_pm = extract_mean_sd(row[cSE])
                    is_valid_mean = (s_pm and c_pm and se_pm) or (
                        (not s_pm and not c_pm and not se_pm) and bool(MEAN_LABEL_RE.search(rl))
                    )
                    if s_m and c_m and se_m and is_valid_mean:
                        ps, pc, pse = parse_printed_number(s_m), parse_printed_number(c_m), parse_printed_number(se_m)
                        if ps and pc and pse and abs(float(ps.value)) <= 30 and abs(float(pc.value)) <= 15 and abs(float(pse.value)) <= 30:
                            res = check_se_z3(s_m, c_m, se_m)
                            counts["se_checked"] += 1
                            if res["status"] == "PASS_EXACT":
                                counts["se_pass"] += 1
                            elif res["status"] == "UNSIGNED_CYL_CONVENTION":
                                counts["se_unsigned_cyl"] += 1
                            elif res["status"] == "HARD_UNSAT_SE":
                                counts["se_hard_unsat"] += 1
                                se_findings.append({
                                    "pmcid": pmcid, "doi": meta.get("doi"), "journal": meta.get("journal"), "year": meta.get("year"),
                                    "first_author": first_author, "title": title,
                                    "table_label": label, "table_id": tid, "caption": caption[:260], "foot": foot[:200],
                                    "layout": "col_metrics", "row_label": rl,
                                    "col_headers": {"S": headers[cS], "C": headers[cC], "SE": headers[cSE]},
                                    "raw_cells": {"S": row[cS], "C": row[cC], "SE": row[cSE]},
                                    "check": res,
                                })

        # --- 2) Astigmatism Axis Arithmetic-Mean Fallacy ---
        for r_i, row in enumerate(tbody):
            if is_axis_row(row[0], table_ctx):
                for c_i in range(1, len(row)):
                    ch = headers[c_i]
                    if NONPARAM_RE.search(ch) or SUMMARY_STAT_REJECT_RE.search(ch):
                        continue
                    m = MEAN_PM_SD_RE.search(row[c_i])
                    if m:
                        mv = float(compact_sign(m.group(1)))
                        sdv = float(compact_sign(m.group(2)))
                        if 0.0 <= mv <= 180.0 and sdv > 0.0:
                            counts["axis_param_mean_flagged"] += 1
                            axis_findings.append({
                                "pmcid": pmcid, "doi": meta.get("doi"), "journal": meta.get("journal"), "year": meta.get("year"),
                                "first_author": first_author, "title": title,
                                "table_label": label, "table_id": tid, "caption": caption[:220],
                                "row_label": row[0], "col_header": ch, "raw_cell": row[c_i],
                                "mean_deg": mv, "sd_deg": sdv,
                            })
                            break

        # --- 3) Diagnostic Accuracy GRIM-2x2 (Strict single-cohort guard: NO pooled/k-fold/meta!) ---
        if not table_pooled:
            d_cols: dict[str, list[int]] = {"sens": [], "spec": [], "ppv": [], "npv": [], "acc": []}
            for c_i, h in enumerate(headers):
                dk = classify_diag_header(h)
                if dk:
                    d_cols[dk].append(c_i)
            if all(len(d_cols[k]) == 1 for k in ("sens", "spec", "ppv", "npv")):
                c_sens, c_spec, c_ppv, c_npv = d_cols["sens"][0], d_cols["spec"][0], d_cols["ppv"][0], d_cols["npv"][0]
                c_acc = d_cols["acc"][0] if len(d_cols["acc"]) == 1 else None
                for r_i, row in enumerate(tbody):
                    if POOLED_OR_FOLD_RE.search(row[0]) or re.search(r"\b(p[- ]?value|mean|average|overall\s+mean|macro|weighted|fold)\b", row[0], re.I):
                        continue
                    vs = extract_point_est(row[c_sens])
                    vp = extract_point_est(row[c_spec])
                    vv = extract_point_est(row[c_ppv])
                    vn = extract_point_est(row[c_npv])
                    va = extract_point_est(row[c_acc]) if c_acc is not None else None
                    if not (vs and vp and vv and vn):
                        continue
                    vals = [float(vs), float(vp), float(vv), float(vn)]
                    if all(0.0 < v < 1.0 for v in vals):
                        is_pct = False
                    elif all(1.0 < v < 100.0 for v in vals):
                        is_pct = True
                    else:
                        continue
                    res = check_diagnostic_2x2(
                        sens_raw=vs, spec_raw=vp, ppv_raw=vv, npv_raw=vn, acc_raw=va, is_percent=is_pct
                    )
                    counts["diag_checked"] += 1
                    if res["status"] == "PASS_EXACT":
                        counts["diag_pass"] += 1
                    elif res["status"] == "HARD_UNSAT_2X2":
                        counts["diag_hard_unsat"] += 1
                        imp_npv, npv_signed_pp = compute_implied_npv_exact(vals[0], vals[1], vals[2], vals[3], is_pct)
                        diag_findings.append({
                            "pmcid": pmcid, "doi": meta.get("doi"), "journal": meta.get("journal"), "year": meta.get("year"),
                            "first_author": first_author, "title": title,
                            "table_label": label, "table_id": tid, "caption": caption[:260], "foot": foot[:200],
                            "row_label": row[0],
                            "col_headers": {"sens": headers[c_sens], "spec": headers[c_spec], "ppv": headers[c_ppv], "npv": headers[c_npv]},
                            "raw_cells": {"sens": row[c_sens], "spec": row[c_spec], "ppv": row[c_ppv], "npv": row[c_npv]},
                            "is_percent": is_pct,
                            "implied_npv": imp_npv,
                            "implied_npv_signed_gap_pp": npv_signed_pp,
                            "implied_npv_abs_gap_pp": abs(npv_signed_pp) if npv_signed_pp is not None else None,
                            "check": res,
                        })

        # --- 4) Bland-Altman 95% LoA Symmetry & Width (combined OR split LoA columns!) ---
        if not table_nonparam:
            b_cols: dict[str, list[int]] = {"bias": [], "sd": [], "loa": [], "loa_lo": [], "loa_hi": []}
            for c_i, h in enumerate(headers):
                bk = classify_ba_header(h)
                if bk:
                    b_cols[bk].append(c_i)
            has_combined = len(b_cols["bias"]) == 1 and len(b_cols["loa"]) == 1
            has_split = len(b_cols["bias"]) == 1 and len(b_cols["loa_lo"]) == 1 and len(b_cols["loa_hi"]) == 1
            if has_combined or has_split:
                c_b = b_cols["bias"][0]
                c_sd = b_cols["sd"][0] if len(b_cols["sd"]) == 1 else None
                for r_i, row in enumerate(tbody):
                    if NONPARAM_RE.search(row[0]):
                        continue
                    b_m, b_sd_inline, _ = extract_mean_sd(row[c_b])
                    sd_m = b_sd_inline
                    if sd_m is None and c_sd is not None:
                        sd_m, _, _ = extract_mean_sd(row[c_sd])
                    if has_combined:
                        loa_pair = parse_loa_cell(row[b_cols["loa"][0]])
                        loa_raw_dict = {"bias": row[c_b], "loa": row[b_cols["loa"][0]], "sd": row[c_sd] if c_sd is not None else None}
                        loa_hdr_dict = {"bias": headers[c_b], "loa": headers[b_cols["loa"][0]], "sd": headers[c_sd] if c_sd is not None else None}
                    else:
                        lo_m, _, _ = extract_mean_sd(PAREN_RE.sub(" ", row[b_cols["loa_lo"][0]]).strip())
                        hi_m, _, _ = extract_mean_sd(PAREN_RE.sub(" ", row[b_cols["loa_hi"][0]]).strip())
                        loa_pair = (lo_m, hi_m) if (lo_m and hi_m) else None
                        loa_raw_dict = {"bias": row[c_b], "loa_lo": row[b_cols["loa_lo"][0]], "loa_hi": row[b_cols["loa_hi"][0]], "sd": row[c_sd] if c_sd is not None else None}
                        loa_hdr_dict = {"bias": headers[c_b], "loa_lo": headers[b_cols["loa_lo"][0]], "loa_hi": headers[b_cols["loa_hi"][0]], "sd": headers[c_sd] if c_sd is not None else None}
                    if not (b_m and loa_pair):
                        continue
                    lo_s, hi_s = loa_pair
                    res = check_bland_altman_z3(bias_raw=b_m, lo_raw=lo_s, hi_raw=hi_s, sd_raw=sd_m)
                    if res["status"] in ("PARSE_ERROR", "INVALID_ORDER", "MALFORMED_TOKEN"):
                        if res["status"] == "MALFORMED_TOKEN":
                            counts["ba_malformed_token"] = counts.get("ba_malformed_token", 0) + 1
                        continue
                    counts["ba_checked"] += 1
                    if res["status"] == "PASS_EXACT":
                        counts["ba_pass"] += 1
                    elif res["status"] == "SIGN_FLIPPED_BIAS_LOA":
                        counts["ba_sign_flip"] += 1
                    elif res["status"].startswith("HARD_UNSAT_BA"):
                        counts["ba_hard_unsat"] += 1
                        ba_findings.append({
                            "pmcid": pmcid, "doi": meta.get("doi"), "journal": meta.get("journal"), "year": meta.get("year"),
                            "first_author": first_author, "title": title,
                            "table_label": label, "table_id": tid, "caption": caption[:260], "foot": foot[:200],
                            "row_label": row[0],
                            "col_headers": loa_hdr_dict,
                            "raw_cells": loa_raw_dict,
                            "check": res,
                        })

    return {
        "pmcid": pmcid,
        "counts": counts,
        "se_findings": se_findings,
        "axis_findings": axis_findings,
        "diag_findings": diag_findings,
        "ba_findings": ba_findings,
    }


def main():
    manifest = json.loads((BASE / "data" / "corpus_manifest.json").read_text())
    totals = {
        "articles_scanned": 0,
        "articles_with_any_checked_item": 0,
        "articles_with_se_checked": 0,
        "articles_with_se_hard_unsat": 0,
        "articles_with_se_unsigned_cyl": 0,
        "articles_with_axis_param_mean": 0,
        "articles_with_diag_checked": 0,
        "articles_with_diag_hard_unsat": 0,
        "articles_with_ba_checked": 0,
        "articles_with_ba_hard_unsat": 0,
        "articles_with_ba_sign_flip": 0,
        "articles_with_any_hard_unsat": 0,
        "items": {},
    }
    all_se, all_axis, all_diag, all_ba = [], [], [], []
    item_keys = [
        "se_checked", "se_pass", "se_unsigned_cyl", "se_hard_unsat",
        "axis_param_mean_flagged",
        "diag_checked", "diag_pass", "diag_hard_unsat",
        "ba_checked", "ba_pass", "ba_sign_flip", "ba_hard_unsat",
    ]
    for k in item_keys:
        totals["items"][k] = 0

    for pmcid, meta in sorted(manifest["articles"].items()):
        p = RAW_DIR / f"{pmcid}.xml"
        if not p.exists():
            continue
        try:
            root = ET.fromstring(p.read_bytes())
        except Exception:
            continue
        res = audit_article_element(root, pmcid, meta)
        totals["articles_scanned"] += 1
        c = res["counts"]
        for k in item_keys:
            totals["items"][k] += c[k]
        if c["se_checked"] + c["diag_checked"] + c["ba_checked"] + c["axis_param_mean_flagged"] > 0:
            totals["articles_with_any_checked_item"] += 1
        if c["se_checked"] > 0:
            totals["articles_with_se_checked"] += 1
        if c["se_hard_unsat"] > 0:
            totals["articles_with_se_hard_unsat"] += 1
        if c["se_unsigned_cyl"] > 0:
            totals["articles_with_se_unsigned_cyl"] += 1
        if c["axis_param_mean_flagged"] > 0:
            totals["articles_with_axis_param_mean"] += 1
        if c["diag_checked"] > 0:
            totals["articles_with_diag_checked"] += 1
        if c["diag_hard_unsat"] > 0:
            totals["articles_with_diag_hard_unsat"] += 1
        if c["ba_checked"] > 0:
            totals["articles_with_ba_checked"] += 1
        if c["ba_hard_unsat"] > 0:
            totals["articles_with_ba_hard_unsat"] += 1
        if c["ba_sign_flip"] > 0:
            totals["articles_with_ba_sign_flip"] += 1
        if c["se_hard_unsat"] + c["diag_hard_unsat"] + c["ba_hard_unsat"] > 0:
            totals["articles_with_any_hard_unsat"] += 1

        all_se.extend(res["se_findings"])
        all_axis.extend(res["axis_findings"])
        all_diag.extend(res["diag_findings"])
        all_ba.extend(res["ba_findings"])

    out = {
        "totals": totals,
        "se_findings": all_se,
        "axis_findings": all_axis,
        "diag_findings": all_diag,
        "ba_findings": all_ba,
    }
    (BASE / "data" / "processed" / "raw_audit_results_v2.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    main()
