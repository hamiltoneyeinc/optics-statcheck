# Tri-Harness Independent Sign-Off Record — B2 (Optics Statcheck)

## Version `v1.1.0` Rule 18 Presentation & Vector Figure Release Sign-Off (2026-12-17)

- **Manuscript (`v1.1.0`):** `paper/paper.pdf` (10 pages, compiled 0 warnings, deterministic `--creation-timestamp 1797379200`)
- **Locked `v1.1.0` PDF SHA-256:** `69cc5113544f84bfb17b8beb0010a17d874fc78edbeba692aafcc887af04755d`
- **Locked Public Results SHA-256 (unchanged since v1.0.0):** `ddcbe7051673dd1f210fb3ab259444f4912fa7f6e8aa4fef811ba353001b0569`
- **Zenodo DOI (`v1.1.0`):** `10.5281/zenodo.25329481` (evergreen concept DOI: `10.5281/zenodo.25076286`; historical `v1.0.0`: `10.5281/zenodo.25076287`)
- **Date:** 2026-12-17

| Independent Family | Model / Configuration | Verdict | Key Verification Scope |
|---|---|---|---|
| Anthropic Claude | Claude Fable 5.2 (`high`, editorial & figure lead) | `APPROVED` | Full Rule 18 prose/structure rewrite, pure sans-serif vector Figures 1–4 (`src/make_figures.py`), forensic audit distinguishing Z3/interval corpus routing vs. OR-Tools CP-SAT integer-N calibration |
| Google Gemini | Gemini 4 Neon (`XHigh`) | `APPROVED` | Typst `0.15.1` deterministic build (`10` pages, `0` raster images, `32/32` links), Rule 18 `check_paper_style` (`ok=True`, 0 violations), 10/10 pages visual inspection, live `verify_b2.sh` (`24/24` + `20/20` + `0/44` FP), historical scatter archive preserved byte-identical, `import os` fix in `src/formalgen_b2.py` |
| OpenAI Codex | Codex Astra (`xhigh`, stateless council R1–R9) | `VERDICT: APPROVED` | 18/18 protected v1.0.0 files byte-identical, 7/7 Wilson intervals & 87-key `paper_data.json` mirror exact, 1,288/1,288 precision mutations & 262/262 manuscript mutations rejected, zero PMCID leaks, 0 HIGH / 0 MED / 0 LOW |

**Unanimous Tri-Harness Verdict (`v1.1.0`): 3–0 `APPROVED`.**

---

## Historical v1.0.0 Release Sign-Off (2026-12-10)

- **Manuscript (v1.0.0):** `paper/paper.pdf` (9 pages, compiled 0 warnings)
- **Locked v1.0.0 PDF SHA-256:** `c8a91b053edc8c851d8840408936018a3f24340dd1daa14ad6ce91049286ef9e`
- **Locked Public Results SHA-256 (unchanged in v1.1.0):** `ddcbe7051673dd1f210fb3ab259444f4912fa7f6e8aa4fef811ba353001b0569`
- **Date:** 2026-12-10

| Independent Family | Model / Configuration | Verdict | Key Verification Scope |
|---|---|---|---|
| Google Gemini | Gemini 4 Neon (`XHigh`) | `SIGN_OFF_APPROVED` | Lean 4.33.1 build (`14/14`), FormalGen `84c9d2a5` pass (`25` theorems), live corpus pipeline, 88-case calibration, PDF visual inspection & hygiene |
| OpenAI Codex | Codex (`xhigh`, blind read-only) | `SIGN_OFF_APPROVED` | Full independent arithmetic, Wilson/Clopper–Pearson bounds, rounding-interval edge checks, epistemic boundaries & coarsening audit on v5 PDF extract |
| Anthropic Claude | Claude Opus 5.5 (`xhigh`, blind tool-free) | `SIGN_OFF_APPROVED` | Full independent arithmetic, denominator reconciliation, materiality audit, AMA citation hygiene & boundary audit on v5 PDF extract |

**Unanimous Tri-Harness Verdict: 3–0 `SIGN_OFF_APPROVED`.**
