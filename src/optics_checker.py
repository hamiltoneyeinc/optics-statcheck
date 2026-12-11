#!/usr/bin/env python3
"""Exact Z3 + CP-SAT + Fraction formal checkers backing Optics Statcheck (B2).

Every check implements the exact mathematical soundness theorems proved in
lean/OpticsStatcheck/{SphericalEquivalent,AstigmatismVector,DiagnosticGrid}.lean.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from fractions import Fraction
from typing import Optional

from ortools.sat.python import cp_model
import z3


MINUS_CHARS = "\u2212\u2013\u2014\u2012\u2010\u2011"
NUM_RE = re.compile(r"^[+-]?(?:\d+(?:\.\d+)?|\.\d+)$")


@dataclass(frozen=True)
class PrintedNumber:
    raw: str
    value: Fraction
    decimals: int
    half_ulp: Fraction


def normalize_minus(s: str) -> str:
    for ch in MINUS_CHARS:
        s = s.replace(ch, "-")
    return s


def parse_printed_number(raw: str) -> Optional[PrintedNumber]:
    s = normalize_minus(raw.strip())
    s = s.replace(",", "")
    if s.endswith("%"):
        s = s[:-1].strip()
    if not NUM_RE.match(s):
        return None
    # Reject malformed multi-digit leading-zero tokens without decimal point (e.g. "008")
    unsigned = s[1:] if s[0] in "+-" else s
    if "." not in unsigned and len(unsigned) > 1 and unsigned.startswith("0"):
        return None
    if "." in s:
        dec = len(s.split(".", 1)[1])
    else:
        dec = 0
    val = Fraction(s)
    half_ulp = Fraction(1, 2 * (10 ** dec))
    return PrintedNumber(raw=raw.strip(), value=val, decimals=dec, half_ulp=half_ulp)


def _frac_to_z3(f: Fraction) -> z3.RatNumRef:
    return z3.Q(f.numerator, f.denominator)


def check_se_z3(s_raw: str, c_raw: str, se_raw: str) -> dict:
    """Exact Z3 QF_LRA check for SE = S + C/2 (and unsigned-cyl check SE = S - C/2)."""
    ps = parse_printed_number(s_raw)
    pc = parse_printed_number(c_raw)
    pse = parse_printed_number(se_raw)
    if not (ps and pc and pse):
        return {"status": "PARSE_ERROR"}

    def _solve(sign: int) -> bool:
        solver = z3.Solver()
        S, C, SE = z3.Reals("S C SE")
        solver.add(S >= _frac_to_z3(ps.value - ps.half_ulp), S <= _frac_to_z3(ps.value + ps.half_ulp))
        solver.add(C >= _frac_to_z3(pc.value - pc.half_ulp), C <= _frac_to_z3(pc.value + pc.half_ulp))
        solver.add(SE >= _frac_to_z3(pse.value - pse.half_ulp), SE <= _frac_to_z3(pse.value + pse.half_ulp))
        if sign == 1:
            solver.add(SE == S + C / 2)
        else:
            solver.add(SE == S - C / 2)
        return solver.check() == z3.sat

    sat_plus = _solve(1)
    sat_minus = _solve(-1)
    max_tol = pse.half_ulp + ps.half_ulp + pc.half_ulp / 2
    err_plus = abs(pse.value - (ps.value + pc.value / 2))
    err_minus = abs(pse.value - (ps.value - pc.value / 2))
    excess_plus = max(Fraction(0), err_plus - max_tol)
    excess_minus = max(Fraction(0), err_minus - max_tol)

    if sat_plus:
        status = "PASS_EXACT"
    elif sat_minus:
        status = "UNSIGNED_CYL_CONVENTION"
    else:
        status = "HARD_UNSAT_SE"

    return {
        "status": status,
        "sat_plus": sat_plus,
        "sat_minus": sat_minus,
        "printed": {"S": s_raw, "C": c_raw, "SE": se_raw},
        "max_rounding_tol_D": float(max_tol),
        "raw_discrepancy_plus_D": float(err_plus),
        "raw_discrepancy_minus_D": float(err_minus),
        "min_irreconcilable_excess_D": float(min(excess_plus, excess_minus)),
        "min_raw_discrepancy_D": float(min(err_plus, err_minus)),
    }


def check_diagnostic_2x2(
    sens_raw: Optional[str] = None,
    spec_raw: Optional[str] = None,
    ppv_raw: Optional[str] = None,
    npv_raw: Optional[str] = None,
    acc_raw: Optional[str] = None,
    n_total: Optional[int] = None,
    n_pos: Optional[int] = None,
    n_neg: Optional[int] = None,
    is_percent: bool = True,
) -> dict:
    """Exact GRIM-2x2 checker combining scale-free cross-identity (interval/Z3)
    and exact integer CP-SAT feasibility when N (or n_pos/n_neg) is known.
    """
    scale = Fraction(100) if is_percent else Fraction(1)
    metrics: dict[str, tuple[Fraction, Fraction, str]] = {}
    for name, raw in [
        ("sens", sens_raw),
        ("spec", spec_raw),
        ("ppv", ppv_raw),
        ("npv", npv_raw),
        ("acc", acc_raw),
    ]:
        if raw is None:
            continue
        pn = parse_printed_number(raw)
        if pn is None:
            return {"status": "PARSE_ERROR", "field": name}
        lo = max(Fraction(0), (pn.value - pn.half_ulp) / scale)
        hi = min(Fraction(1), (pn.value + pn.half_ulp) / scale)
        if pn.value / scale > 1 or pn.value / scale < 0:
            return {"status": "OUT_OF_RANGE", "field": name}
        metrics[name] = (lo, hi, raw)

    # 1) Scale-free exact algebraic cross-identity check when all 4 (sens, spec, ppv, npv) present:
    #    sens * spec * (1 - ppv) * (1 - npv) == (1 - sens) * (1 - spec) * ppv * npv
    cross_unsat = False
    cross_min_shift_pp = 0.0
    if all(k in metrics for k in ("sens", "spec", "ppv", "npv")):
        s_lo, s_hi, _ = metrics["sens"]
        p_lo, p_hi, _ = metrics["spec"]
        v_lo, v_hi, _ = metrics["ppv"]
        n_lo, n_hi, _ = metrics["npv"]
        # Exact monotone interval bounds on LHS and RHS:
        # LHS = s * p * (1 - v) * (1 - n)
        # RHS = (1 - s) * (1 - p) * v * n
        lhs_min = s_lo * p_lo * (1 - v_hi) * (1 - n_hi)
        lhs_max = s_hi * p_hi * (1 - v_lo) * (1 - n_lo)
        rhs_min = (1 - s_hi) * (1 - p_hi) * v_lo * n_lo
        rhs_max = (1 - s_lo) * (1 - p_lo) * v_hi * n_hi
        if lhs_max < rhs_min or rhs_max < lhs_min:
            cross_unsat = True
            # Compute minimal uniform percentage-point shift delta (in [0, 1]) that restores intersection
            lo_d, hi_d = 0.0, 1.0
            for _ in range(45):
                mid = (lo_d + hi_d) / 2.0
                d = Fraction(mid).limit_denominator(10**7)
                sl, sh = max(Fraction(0), s_lo - d), min(Fraction(1), s_hi + d)
                pl, ph = max(Fraction(0), p_lo - d), min(Fraction(1), p_hi + d)
                vl, vh = max(Fraction(0), v_lo - d), min(Fraction(1), v_hi + d)
                nl, nh = max(Fraction(0), n_lo - d), min(Fraction(1), n_hi + d)
                lmin = sl * pl * (1 - vh) * (1 - nh)
                lmax = sh * ph * (1 - vl) * (1 - nl)
                rmin = (1 - sh) * (1 - ph) * vl * nl
                rmax = (1 - sl) * (1 - pl) * vh * nh
                if not (lmax < rmin or rmax < lmin):
                    hi_d = mid
                else:
                    lo_d = mid
            cross_min_shift_pp = round(hi_d * 100.0, 4)

    # 2) Exact integer CP-SAT feasibility check when N (or n_pos & n_neg) is known and <= 50,000
    int_status = "NOT_RUN"
    witness = None
    if n_pos is not None and n_neg is not None:
        n_total = n_pos + n_neg
    if n_total is not None and 2 <= n_total <= 50000 and len(metrics) >= 2:
        model = cp_model.CpModel()
        tp = model.NewIntVar(0, n_total, "tp")
        fn = model.NewIntVar(0, n_total, "fn")
        fp = model.NewIntVar(0, n_total, "fp")
        tn = model.NewIntVar(0, n_total, "tn")
        model.Add(tp + fn + fp + tn == n_total)
        if n_pos is not None:
            model.Add(tp + fn == n_pos)
        if n_neg is not None:
            model.Add(tn + fp == n_neg)

        def add_ratio_bound(num_expr, den_expr, lo_f: Fraction, hi_f: Fraction):
            model.Add(den_expr >= 1)
            # lo_f.numerator * den <= lo_f.denominator * num
            model.Add(lo_f.numerator * den_expr <= lo_f.denominator * num_expr)
            # hi_f.denominator * num <= hi_f.numerator * den
            model.Add(hi_f.denominator * num_expr <= hi_f.numerator * den_expr)

        if "sens" in metrics:
            add_ratio_bound(tp, tp + fn, metrics["sens"][0], metrics["sens"][1])
        if "spec" in metrics:
            add_ratio_bound(tn, tn + fp, metrics["spec"][0], metrics["spec"][1])
        if "ppv" in metrics:
            add_ratio_bound(tp, tp + fp, metrics["ppv"][0], metrics["ppv"][1])
        if "npv" in metrics:
            add_ratio_bound(tn, tn + fn, metrics["npv"][0], metrics["npv"][1])
        if "acc" in metrics:
            add_ratio_bound(tp + tn, n_total, metrics["acc"][0], metrics["acc"][1])

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 3.0
        solver.parameters.num_search_workers = 1
        res = solver.Solve(model)
        if res in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            int_status = "SAT"
            witness = {
                "tp": solver.Value(tp),
                "fn": solver.Value(fn),
                "fp": solver.Value(fp),
                "tn": solver.Value(tn),
            }
        elif res == cp_model.INFEASIBLE:
            int_status = "UNSAT"
        else:
            int_status = "UNKNOWN"

    # Compute minimal uniform shift for integer UNSAT if cross_unsat wasn't already computed
    int_min_shift_pp = cross_min_shift_pp
    if int_status == "UNSAT" and not cross_unsat and n_total is not None and n_total <= 50000:
        # Check via binary search on tolerance delta (pp)
        lo_d, hi_d = 0.0, 50.0
        for _ in range(14):
            mid = (lo_d + hi_d) / 2.0
            d = Fraction(mid / 100.0).limit_denominator(10**5)
            model = cp_model.CpModel()
            tp = model.NewIntVar(0, n_total, "tp")
            fn = model.NewIntVar(0, n_total, "fn")
            fp = model.NewIntVar(0, n_total, "fp")
            tn = model.NewIntVar(0, n_total, "tn")
            model.Add(tp + fn + fp + tn == n_total)
            if n_pos is not None:
                model.Add(tp + fn == n_pos)
            if n_neg is not None:
                model.Add(tn + fp == n_neg)
            for name, (lo_f, hi_f, _) in metrics.items():
                lf = max(Fraction(0), lo_f - d)
                hf = min(Fraction(1), hi_f + d)
                if name == "sens":
                    num_e, den_e = tp, tp + fn
                elif name == "spec":
                    num_e, den_e = tn, tn + fp
                elif name == "ppv":
                    num_e, den_e = tp, tp + fp
                elif name == "npv":
                    num_e, den_e = tn, tn + fn
                else:
                    num_e, den_e = tp + tn, n_total
                if name != "acc":
                    model.Add(den_e >= 1)
                model.Add(lf.numerator * den_e <= lf.denominator * num_e)
                model.Add(hf.denominator * num_e <= hf.numerator * den_e)
            s2 = cp_model.CpSolver()
            s2.parameters.max_time_in_seconds = 1.0
            s2.parameters.num_search_workers = 1
            r2 = s2.Solve(model)
            if r2 in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                hi_d = mid
            else:
                lo_d = mid
        int_min_shift_pp = round(hi_d, 3)

    if cross_unsat or int_status == "UNSAT":
        status = "HARD_UNSAT_2X2"
    elif int_status == "SAT" or (not cross_unsat and all(k in metrics for k in ("sens", "spec", "ppv", "npv"))):
        status = "PASS_EXACT"
    else:
        status = "INCONCLUSIVE"

    return {
        "status": status,
        "cross_identity_unsat": cross_unsat,
        "integer_cpsat_status": int_status,
        "witness": witness,
        "min_uniform_shift_pp": max(cross_min_shift_pp, int_min_shift_pp),
        "n_total": n_total,
        "n_pos": n_pos,
        "n_neg": n_neg,
        "metrics_raw": {k: v[2] for k, v in metrics.items()},
    }


def check_bland_altman_z3(
    bias_raw: str,
    lo_raw: str,
    hi_raw: str,
    sd_raw: Optional[str] = None,
    k_min: Fraction = Fraction(188, 100),
    k_max: Fraction = Fraction(227, 100),
) -> dict:
    """Exact Z3 QF_LRA check for Bland-Altman symmetry (independent of k & SD)
    and optional width consistency across k ∈ [1.88, 2.27] (covering 1.96, 2.0,
    n-denominator SD 1.96*sqrt((n-1)/n) down to n=13, and Student t_{0.975,n-1} down to n=10).
    """
    pb = parse_printed_number(bias_raw)
    plo = parse_printed_number(lo_raw)
    phi = parse_printed_number(hi_raw)
    if sd_raw is not None:
        psd = parse_printed_number(sd_raw)
        if psd is None:
            return {"status": "MALFORMED_TOKEN", "raw_sd": sd_raw}
    else:
        psd = None
    if not (pb and plo and phi):
        return {"status": "PARSE_ERROR"}
    if plo.value >= phi.value:
        return {"status": "INVALID_ORDER"}

    # 1) Multiplier-independent symmetry check: (hi + lo)/2 == mu
    def _sym_sat(sign: int) -> bool:
        solver = z3.Solver()
        mu, lo, hi = z3.Reals("mu lo hi")
        bval = pb.value if sign == 1 else -pb.value
        solver.add(mu >= _frac_to_z3(bval - pb.half_ulp), mu <= _frac_to_z3(bval + pb.half_ulp))
        solver.add(lo >= _frac_to_z3(plo.value - plo.half_ulp), lo <= _frac_to_z3(plo.value + plo.half_ulp))
        solver.add(hi >= _frac_to_z3(phi.value - phi.half_ulp), hi <= _frac_to_z3(phi.value + phi.half_ulp))
        solver.add(hi + lo == 2 * mu)
        return solver.check() == z3.sat

    sym_sat = _sym_sat(1)
    sym_flip_sat = _sym_sat(-1)
    mid = (phi.value + plo.value) / 2
    sym_tol = pb.half_ulp + (phi.half_ulp + plo.half_ulp) / 2
    sym_err = abs(mid - pb.value)
    sym_excess = max(Fraction(0), sym_err - sym_tol)

    # 2) Width check if SD is provided (exact linear inequality via Lean bland_altman_width_soundness)
    width_unsat = False
    width_ratio = None
    if psd is not None and psd.value > 0:
        hw = (phi.value - plo.value) / 2
        width_ratio = float(hw / psd.value)
        w_lo_bound = k_min * max(Fraction(0), psd.value - psd.half_ulp) - (phi.half_ulp + plo.half_ulp) / 2
        w_hi_bound = k_max * (psd.value + psd.half_ulp) + (phi.half_ulp + plo.half_ulp) / 2
        if hw < w_lo_bound or hw > w_hi_bound:
            width_unsat = True

    if not sym_sat and sym_flip_sat:
        status = "SIGN_FLIPPED_BIAS_LOA"
    elif not sym_sat:
        status = "HARD_UNSAT_BA_ASYMMETRY"
    elif width_unsat:
        status = "HARD_UNSAT_BA_WIDTH"
    else:
        status = "PASS_EXACT"

    return {
        "status": status,
        "sym_sat": sym_sat,
        "sym_flip_sat": sym_flip_sat,
        "width_unsat": width_unsat,
        "midpoint": float(mid),
        "bias": float(pb.value),
        "symmetry_discrepancy": float(sym_err),
        "symmetry_excess": float(sym_excess),
        "implied_k": width_ratio,
        "printed": {"bias": bias_raw, "sd": sd_raw, "lo": lo_raw, "hi": hi_raw},
    }
