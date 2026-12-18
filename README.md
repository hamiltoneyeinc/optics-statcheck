# Optics Statcheck

**Formal Verification of Published Eye-Care Calculations: Lean-Proved Optical and Diagnostic Invariants Uncover Rounding-Impossible Tables Across Nearly One in Four Retained Open-Access Papers**

Christopher Hamilton, O.D. (ORCID [0009-0007-5367-8615](https://orcid.org/0009-0007-5367-8615)), Hamilton Eye, Brandon & Plant City, FL, USA (christopherhamiltonresearch@gmail.com)

[Paper (PDF)](paper/paper.pdf) · [Typst source](paper/paper.typ) · [Figure script](src/make_figures.py) · [Results](results/b2_results.json) · [Lean proofs](lean/) · [License](LICENSE)

- **Status:** preprint v1.1.0, not yet peer reviewed. Apache-2.0 license.
- **Zenodo DOI (v1.1.0):** https://doi.org/10.5281/zenodo.25329481
- **Concept DOI:** https://doi.org/10.5281/zenodo.25076286 (historical v1.0.0: https://doi.org/10.5281/zenodo.25076287)

## Summary

We checked 244 open-access eye-care studies whose published tables could be tested mathematically. In 60 of them (24.6%, nominal 95% Wilson CI 19.6%–30.4%), at least one set of printed values cannot all be true under exact arithmetic. The check cannot tell which value is wrong, and it does not show misconduct or clinical harm.

- **Denominator.** The 244 studies are what remains of 2,069 PubMed Central Open Access articles retrieved on December 10, 2026. Of these, 1,939 are eligible primary eye-care studies, 305 contain tables the parser can test, and 244 remain after methodological exclusions. The 24.6% rate describes those 244 studies. It does not describe the eye-care literature as a whole.
- **Interpretation limits.** The positive predictive value of a flag across the corpus was not estimated. Each flag assumes that the compared cells share one sample. Public outputs are pseudonymized until the authors have been contacted.

Optics Statcheck tests whether the numbers printed in an eye-care table can all be true at once. It flags a table only when no values inside the printed rounding intervals can satisfy the governing law. It covers spherical equivalent, 2×2 diagnostic accuracy, and Bland–Altman limits of agreement (LoA). It also screens tables for circular astigmatism axis headers printed with `mean ± SD` formatting.

- **Flags by check family.** The 60 flagged papers divide as follows.

  | Check family | Flagged / retained papers | Rate |
  |---|---|---|
  | Spherical equivalent | 31/102 | 30.4% |
  | Diagnostic 2×2 | 19/88 | 21.6% |
  | Bland–Altman LoA | 10/56 | 17.9% |

  No paper is flagged in two families.
- **Some contradictions are large.** Strict materiality criteria are met by 18 unique primary studies (3 + 8 + (5 + 3 − 1) − 0 = 18).
- **Circular axes screen.** Automated screening of axis headers with printed `mean ± SD` formatting flagged 19/1,865 table-bearing primary studies (1.0%, 35 qualifying rows; also 19/1,939 eligible primary studies, and 4/102 in the spherical-equivalent subset).

## How It Was Checked

- **Proofs (`lean/`).** The `OpticsStatcheck` library contains 14 theorems across all four families in Lean 4.33.1 under standard axioms only (`propext`, `Classical.choice`, `Quot.sound`). The archived FormalGen summary (`results/formalgen_summary.json`, commit `84c9d2a5`, covering transposition/SE and Bland–Altman LoA) records `status: passed`, `accepted: true`, 25 theorems, 51 audited declarations, and digest prefix `6868f5ecd08a9743`; its exported `axioms_only` array was empty (`[]`), so confirming FormalGen's axiom list independently requires replaying `src/formalgen_b2.py` against upstream commit `84c9d2a5`.
- **Calibration (`benchmark/`).** The 88 cases contain planted faults and hand-designed clean controls (with some numeric test cases reused between unit and XML levels, so the Clopper–Pearson bounds are nominal binomial bounds assuming independent draws).

  | Test | Result | Nominal 95% Clopper–Pearson bound |
  |---|---|---|
  | Solver-core recall | 24/24 | ≥ 85.8% |
  | Full JATS XML pipeline recall | 20/20 | ≥ 83.2% |
  | Full-pipeline false positives | 0/20 | ≤ 16.8% |
  | Pooled false positives (with reused cases) | 0/44 | ≤ 8.0% |

- **Corpus (`results/b2_results.json`).** We retrieved 2,069 JATS XML articles (2015–2026) from PubMed Central Open Access on December 10, 2026. Of these, 1,939 are eligible primary eye-care studies, and 1,865 of them contain 6,391 tables. Parseable algebraic tables appear in 305 papers, and 244 remain (1,667 checks) after methodological exclusions: full-text design screening ran symmetrically on flagged and unflagged papers (`59/147` diagnostic plus non-parametric/log-ratio/repeated-measures Bland–Altman designs), while a Bland–Altman secondary-citation row filter (`CITE_ROW_RE` in `src/finalize_b2_pipeline.py`) inspected only flagged rows (affecting at most 2 of 58 agreement papers).
- **Solvers.** Z3 5.4.1 and exact rational interval arithmetic decide the algebraic corpus rows (circular-axis formatting is screened by regex pattern matching). OR-Tools CP-SAT 9.15.6755 tests integer counts in the calibration cases that supply a cohort size. Individual verdicts are trusted and are not replayed inside Lean.

## Scope and Responsible Disclosure

- **What a flag means.** A contradiction shows that printed digits are incompatible under exact arithmetic. It does not show misconduct, clinical harm, or which cell is wrong. Flags assume that the compared cells share one sample. Bland–Altman width flags also assume an intended multiplier from 1.88 to 2.27.
- **What was not measured.** The corpus-wide positive predictive value was not estimated. The Wilson intervals are nominal and do not describe all published eye research.
- **Pseudonymized cases.** Public outputs (`paper/paper.pdf`, `results/b2_results.json`, `results/figure_distributions.json`) use pseudonymized or anonymous values. Raw XML witnesses are held privately, pending direct courtesy verification with the authors before any public naming.
- **Interests and privacy.** The author is a practicing optometrist and clinic owner, received no external funding, and has no affiliation with FormalGen. The study used no protected health information, and no IRB review was required.
- **AI assistance.** AI tools assisted with software implementation, verification scripting, and manuscript preparation. Every reported result passed independent deterministic checks, and the author takes full responsibility for all claims.

## Reproduce

Run the calibration suites and release checks, regenerate Figures 1–4, and compile the paper from the repository root:

```bash
bash verify_b2.sh
python3 src/make_figures.py
typst compile --creation-timestamp 1797379200 paper/paper.typ paper/paper.pdf
```

Rebuild the Lean proofs separately:

```bash
cd lean && lake build
```

The figure script needs only Matplotlib. It reads every plotted corpus value from `results/b2_results.json` and `results/figure_distributions.json`, and its `check_receipts()` gate validates the plotted paper-level rates and 95% Wilson intervals, materiality threshold counts and reconciliation formula, diagnostic row split, and top-8 pseudonymized case consistency across `results/b2_results.json`, `results/figure_distributions.json`, and `paper/paper_data.json` (non-top-8 paper-level scalar values in `results/figure_distributions.json` were exported anonymously from the locked December 10 private ledger and cannot be re-derived from `results/b2_results.json` alone without the raw XML corpus). The historical v1.0.0 row-level scatter (`632` in-range passing rows and `61` failing rows) is preserved verbatim in `paper/figures/fig2_v1_0_row_level_dor_archive.png`. The pinned `--creation-timestamp 1797379200` reproduces the exact v1.1.0 PDF SHA-256 below.

The corpus code is in `src/fetch_pmc_corpus.py`, `src/audit_pmc_corpus.py`, and `src/finalize_b2_pipeline.py`. Full reconstruction also needs the raw PMC XML and the private build receipts, which this repository does not include (if re-running `src/finalize_b2_pipeline.py` against a local XML corpus, it writes fresh receipts to `receipts/b2_results.json` and `paper/paper_data.json` plus its own PNG plots; copy `receipts/b2_results.json` to `results/b2_results.json` and regenerate `results/figure_distributions.json` before re-running `src/make_figures.py` so the manuscript and vector figures stay synchronized). A new PMC search can return different articles.

| File | SHA-256 |
|---|---|
| Preprint v1.1.0, `paper/paper.pdf` | `69cc5113544f84bfb17b8beb0010a17d874fc78edbeba692aafcc887af04755d` |
| Public results, `results/b2_results.json` (unchanged since v1.0.0) | `ddcbe7051673dd1f210fb3ab259444f4912fa7f6e8aa4fef811ba353001b0569` |
| Historical v1.0.0 preprint PDF | `c8a91b053edc8c851d8840408936018a3f24340dd1daa14ad6ce91049286ef9e` |

## Release History

- **v1.1.0 (2026-12-17):** Rewrites the manuscript for clearer exposition and redraws Figures 1–4 as pure-vector PDFs with matching 300-DPI PNGs (preserving the historical v1.0.0 row-level scatter in `paper/figures/fig2_v1_0_row_level_dor_archive.png`). Adds `results/figure_distributions.json` (anonymous paper-level values) and `src/make_figures.py`; hardens `verify_b2.sh` to enforce live calibration gates; fixes a missing `import os` in `src/formalgen_b2.py`; and explicitly documents solver routing, the Bland–Altman cited-row exclusion branch, the FormalGen archived summary's empty `axioms_only` field, and nominal calibration bounds. The v1.0.0 audit data (`results/b2_results.json`), calibration benchmarks, and Lean 4 proofs are unchanged.
- **v1.0.0 (2026-12-10):** First public release.

## Citation

```bibtex
@misc{hamilton2026opticsstatcheck,
  author    = {Hamilton, Christopher},
  title     = {Optics Statcheck: Formal Verification of Published Eye-Care Calculations},
  year      = {2026},
  publisher = {Zenodo},
  version   = {1.1.0},
  doi       = {10.5281/zenodo.25329481}
}
```
