# Optics Statcheck

**Formal Verification of Published Eye-Care Calculations: Lean-Proved Optical and Diagnostic Invariants Uncover Rounding-Impossible Tables Across Nearly One in Four Retained Open-Access Papers**

> **Preprint (not yet peer reviewed).** Author: Christopher Hamilton, O.D. (Hamilton Eye, Brandon & Plant City, FL, USA; `christopherhamiltonresearch@gmail.com`). Apache-2.0 License.

## Summary of Verified Results

- **Formal Soundness Library (`lean/`):** 14 machine-checked Lean 4.33.1 theorems (`OpticsStatcheck`) under standard axioms only (`propext`, `Classical.choice`, `Quot.sound`), paired with a passing compositional proof artifact (25 theorems, 51 audited declarations, digest prefix `6868f5ecd08a9743`, standard axioms only) compiled from our domain specification using unmodified upstream FormalGen (tool commit `84c9d2a5`).
- **88-Case Planted-Fault Calibration (`benchmark/`):** `24/24` unit recall (95% Clopper–Pearson lower bound `85.8%`), `20/20` end-to-end JATS XML recall (`≥ 83.2%`), `0/20` full-pipeline XML control false positives (`≤ 16.8%`), and `0/44` pooled control false positives (`≤ 8.0%`). Individual Z3 `5.4.1` and OR-Tools CP-SAT `9.15.6755` verdicts are trusted without proof replay inside Lean.
- **PubMed Central Open Access Audit (`results/b2_results.json`):** From `2,069` retrieved JATS XML articles (`2015–2026`, retrieved Dec 10, 2026) → `1,939` eligible primary eye-care studies (`1,865` table-bearing, `6,391` tables) → `305` raw parseable → `244` symmetrically retained primary articles (`1,667` checks):
  - **60/244 (`24.6%`, nominal 95% Wilson CI `19.6%–30.4%`)** contained at least one rounding-impossible algebraic contradiction (`31/102` spherical equivalent `30.4%`, `19/88` diagnostic `2×2` `21.6%`, `10/56` Bland–Altman LoA `17.9%`; `0` dual-flagged overlaps).
  - **18 unique primary studies (`3 + 8 + (5 + 3 − 1) − 0 = 18`)** met strict materiality criteria.
  - **19/1,865 (`1.0%`)** table-bearing primary studies (`19/1,939` all primary; `4/102` in the SE subset) reported parametric arithmetic `mean ± SD` for circular `0°–180°` astigmatism axes.
- **Responsible Disclosure:** Public outputs (`paper/paper.pdf`, `results/b2_results.json`) use pseudonymized, coarsened descriptors; raw XML witnesses are held privately pending direct author courtesy verification prior to any public naming.

## Quick Offline Verification

```bash
bash verify_b2.sh
```

- Locked Preprint PDF (`paper/paper.pdf`, 9 pages): SHA-256 `c8a91b053edc8c851d8840408936018a3f24340dd1daa14ad6ce91049286ef9e`
- Locked Public Results (`results/b2_results.json`): SHA-256 `ddcbe7051673dd1f210fb3ab259444f4912fa7f6e8aa4fef811ba353001b0569`
