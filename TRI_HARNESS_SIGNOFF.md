# Tri-Harness Independent Sign-Off Record — B2 (Optics Statcheck)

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
