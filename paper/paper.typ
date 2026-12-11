#import "opto_paper.typ": opto_paper, R

#let D = json("paper_data.json")

#show: opto_paper.with(
  title: [Formal Verification of Published Eye-Care Calculations: Lean-Proved Optical and Diagnostic Invariants Uncover Rounding-Impossible Tables Across Nearly One in Four Retained Open-Access Papers],
  header_title: [Optics Statcheck: Formal Audit of Published Eye-Care Tables],
  subtitle: [Preprint (not yet peer reviewed) — Machine-Checked Lean 4 Soundness Proofs, Exact Z3/CP-SAT Rounding Audits, and Symmetrically Filtered Meta-Research Screening Across 1,939 Primary Open-Access Studies],
  authors: ("Christopher Hamilton, O.D.",),
  affiliations: ("Hamilton Eye, Brandon & Plant City, FL, USA", "christopherhamiltonresearch@gmail.com"),
  date: "December 10, 2026",
  abstract: [
    Clinical decisions in ophthalmology, optometry, and retinal artificial intelligence depend on numerical consistency inside published refraction, diagnostic-accuracy, and device-agreement tables. Generic statistical checkers audit _p_-values, but no domain-specific instrument checks the algebraic laws of clinical optics, contingency tables, and parametric agreement while accounting exhaustively for printed rounding intervals. We introduce _Optics Statcheck_, an open-source formal auditing pipeline combining #R(D, "lean_theorems") Lean 4.33.1 soundness theorems, a passing compositional verification artifact (#R(D, "fg_theorems") theorems; digest #raw(R(D, "fg_cert_sha16")), standard axioms only) generated from our specification using unmodified upstream FormalGen (tool commit #raw(R(D, "fg_commit"))), and exact rational/integer solvers (Z3 #R(D, "z3_ver") and OR-Tools CP-SAT #R(D, "ortools_ver")). Across an 88-case planted-fault calibration suite, the checker achieved 100% recall (#R(D, "unit_caught") unit cases, 95% Clopper–Pearson lower bound #R(D, "unit_rec_lo")%; #R(D, "xml_caught") end-to-end JATS XML articles, lower bound #R(D, "xml_rec_lo")%) with 0% false positives on designed controls (#R(D, "xml_fp") full-pipeline XML controls, 95% upper bound #R(D, "xml_fp_hi")%; #R(D, "pooled_fp") pooled controls, upper bound #R(D, "pooled_fp_hi")%). From a PubMed Central Open Access retrieval of #R(D, "n_fetched") articles (2015–2026; #R(D, "n_eye") eligible primary eye-care studies after excluding #R(D, "n_excl_rev") reviews and #R(D, "n_excl_noneye") non-ophthalmic records; #R(D, "n_eye_tbl") table-bearing articles with #R(D, "n_tables") XML tables), #R(D, "n_raw_union") articles had parseable algebraic tables; symmetrically excluding study designs whose full text indicated cross-validation/pooled averaging (#R(D, "diag_excl") diagnostic papers) or non-parametric/secondary limits of agreement (#R(D, "ba_excl") agreement papers) left #R(D, "n_ret_union") retained primary articles (#R(D, "n_checks") checks; conditional on shared same-sample denominators across rows, and for agreement-width flags on an intended multiplier $k in [1.88, 2.27]$). Rounding-impossible contradictions occurred in #R(D, "any_k")/#R(D, "any_n") retained articles (#R(D, "any_pct")%, nominal 95% Wilson CI #R(D, "any_ci")): #R(D, "se_k")/#R(D, "se_n") (#R(D, "se_pct")%) in spherical-equivalent linearity, #R(D, "diag_k")/#R(D, "diag_n") (#R(D, "diag_pct")%) in scale-free 2#sym.times;2 diagnostic-accuracy identities, and #R(D, "ba_k")/#R(D, "ba_n") (#R(D, "ba_pct")%) in Bland–Altman 95% limits of agreement. Separately, #R(D, "axis_k")/#R(D, "n_eye") eligible primary articles (#R(D, "axis_all_pct")%; #R(D, "axis_k")/#R(D, "n_eye_tbl") table-bearing articles, #R(D, "axis_tbl_pct")%; #R(D, "axis_in_se_k")/#R(D, "se_n") within refraction-checked articles) reported parametric arithmetic means (#sym.plus.minus; SD) of circular 0°–180° astigmatism axes. Under strict materiality criteria, #R(D, "mat_total") unique primary studies (#R(D, "mat_authors") distinct first-author strings) exhibited major discrepancies, including diagnostic odds ratios on opposite sides of 1 in general-medical venues. Public cases are coarsened and pseudonymized while verbatim primary-source records remain held offline for direct author courtesy verification prior to any public naming.
  ],
  keywords: (
    "Meta-research",
    "Formal verification",
    "Lean 4",
    "Ophthalmology",
    "Optometry",
    "Diagnostic accuracy",
    "Bland–Altman limits of agreement",
    "Power vectors",
  ),
  epistemic_note: [
    Preprint — not yet peer reviewed. Lean 4 theorems verify mathematical properties of the stated optical, statistical, and rounding models under standard axioms only; they do not formally verify the XML parser, solver bindings, or individual Z3/CP-SAT UNSAT verdicts (which are trusted without proof replay in Lean). Every corpus flag is conditional on the compared table cells sharing the same underlying sample and weighting; Bland–Altman width flags additionally assume the authors' intended multiplier lies in $k in [1.88, 2.27]$ (excluding $n <= 9$ Student-$t$ cohorts or $n <= 12$ cohorts mixing sample- and population-denominator SDs). An algebraic contradiction establishes mathematical incompatibility of printed digits under exact arithmetic, not research misconduct, clinical harm, or which column contains the typographical or analytical fault. Original patient-level datasets are not held by the author; definitive root-cause confirmation requires direct author review.
  ],
  coi_note: [
    No external funding and no author affiliation with FormalGen. Open-source verification pipeline (Apache-2.0). The author is a practicing optometrist and clinic owner. No patient health information (PHI) or human-subjects intervention was involved; no IRB review was required for public PubMed Central Open Access JATS XML files.
  ],
)

= Introduction

Published clinical tables sit directly upstream of systematic reviews, clinical guidelines, surgical nomograms, and medical artificial intelligence (AI) benchmarks. In psychology, automated verification tools such as `statcheck` @nuijten2016 and `GRIM` @brown2017 demonstrated that a notable share of peer-reviewed articles contain internal numerical inconsistencies that pass peer review undetected. Ophthalmology and visual optics are especially exposed to domain-specific calculation failures because routine clinical reporting blends signed spherocylindrical algebra, circular 0°–180° astigmatism geometry @thibos1997 @alpins1993, multi-metric $2 times 2$ diagnostic tables for automated screening AI, and parametric Bland–Altman device-interchangeability limits @bland1986.

Despite decades of methodological guidance—warning against arithmetic averaging of circular astigmatism axes @thibos1997 @alpins1993 and against substituting confidence intervals of the mean bias for 95% limits of agreement (LoA) @bland1986—no formally verified, open-source auditing instrument has systematically measured the prevalence of mathematically impossible eye-care tables in a sample of peer-reviewed open-access literature. Automated table auditing in clinical specialties must address two central design requirements: (1) preventing false flags triggered by rounding boundaries, unsigned cylinder notation, non-parametric summaries, or _k_-fold cross-validation averaging; and (2) avoiding premature public attribution before human context review and private author verification.

We designed _Optics Statcheck_ around four strict principles:
+ *Machine-checked algebraic foundations:* Every mathematical checking rule is proved in Lean 4.33.1 (#R(D, "lean_theorems") theorems; Appendix A) alongside a passing compositional proof artifact (#R(D, "fg_theorems") theorems, standard axioms only) compiled from our domain specification using the unmodified upstream FormalGen tool @marom2026 (commit #raw(R(D, "fg_commit"))). Cohort-table checks are restricted strictly to exact linear or prevalence-invariant identities, avoiding nonlinear formulas where Jensen's inequality invalidates group-mean checks.
+ *Zero-rounding-excuse satisfiability:* Exact rational (`Z3`) and integer (`OR-Tools CP-SAT`) solvers flag a table _only_ when no real or integer values inside every printed digit's exact $plus.minus 0.5 "ULP"$ rounding interval can satisfy the governing law.
+ *Dual planted-fault calibration and symmetric full-text filtering:* Before auditing the corpus, we calibrated both the solver core and full JATS XML extraction pipeline on 88 planted-fault and adversarial clean-control test cases. During corpus analysis, full-text methodological exclusions (cross-validation/pooled/reader-averaged diagnostic tables and non-parametric/log-ratio/repeated-measures/secondary Bland–Altman tables) were applied *symmetrically* to both flagged and unflagged papers so every denominator matches its exact estimand.
+ *Pseudonymized and coarsened public reporting:* Public examples report coarsened era, broad venue tier, and mathematical discrepancy magnitudes without search-identifiable verbatim cell combinations, while full SHA-256-pinned XML witnesses remain held in a controlled private courtesy archive for confidential editorial verification and direct private author notification.

= Formal Mathematical Foundations and Corpus Protocol

== Machine-Checked Optical and Statistical Invariants

We formalized four families of clinical-audit invariants in the Lean 4.33.1 theorem prover @demoura2021 under standard axioms only (`propext`, `Classical.choice`, `Quot.sound`; full declaration inventory in Appendix A). Using the unmodified upstream FormalGen tool @marom2026 (commit #raw(R(D, "fg_commit")), clean repository), we additionally compiled and verified our compositional transposition and Bland–Altman specification (#R(D, "fg_theorems") theorems, #R(D, "fg_decls") audited declarations, standard axioms only, passing digest #raw(R(D, "fg_cert_sha16"))). Individual corpus table UNSAT verdicts are computed by Z3 (#R(D, "z3_ver")) and OR-Tools CP-SAT (#R(D, "ortools_ver")) and are trusted rather than replayed inside Lean.

*1. Cohort Spherical Equivalent Linearity and Dual-Sign Rounding Soundness.* Because spherical equivalent $"SE"(S, C) = S + C / 2$ is strictly linear, expectation commutes across any finite cohort $s$ of size $n > 0$:
$ overline("SE") = 1/n sum_(i in s) (S_i + C_i / 2) = overline(S) + overline(C) / 2. $
Unlike nonlinear conversions (such as vertex transfer or Snellen-to-logMAR), no Jensen's-inequality bias arises on cohort means when all three means share the same underlying sample. If printed digits $(hat(S), hat(C), hat("SE"))$ have half-ULP rounding tolerances $(e_S, e_C, e_"SE")$, any consistent exact data must satisfy $|hat("SE") - (hat(S) + hat(C)/2)| <= e_"SE" + e_S + e_C / 2$. To avoid flagging authors who print unsigned cylinder magnitudes without a minus sign, our dual-sign soundness rule requires _both_ $"SE" = S + C/2$ and $"SE" = S - C/2$ to be unsatisfiable in Z3 before recording a hard contradiction; rows reconciled by $S - C/2$ are classified separately as unsigned-cylinder notation.

*2. Scale-Free $2 times 2$ Diagnostic Cross-Identity.* For any single-cohort, non-degenerate $2 times 2$ contingency table $("TP", "FN", "FP", "TN")$ with positive margins, exact algebra proves a prevalence- and sample-size-invariant identity linking Sensitivity ($"Sens"$), Specificity ($"Spec"$), Positive Predictive Value ($"PPV"$), and Negative Predictive Value ($"NPV"$):
$ "Sens" dot "Spec" dot (1 - "PPV") dot (1 - "NPV") = (1 - "Sens") dot (1 - "Spec") dot "PPV" dot "NPV". $
Equivalently, whenever all four probabilities lie strictly in $(0, 1)$, the Diagnostic Odds Ratio (DOR) implied by $("Sens", "Spec")$ must equal that implied by $("PPV", "NPV")$:
$ "DOR"_("Sens,Spec") = ("Sens" dot "Spec") / ((1 - "Sens")(1 - "Spec")) = ("PPV" dot "NPV") / ((1 - "PPV")(1 - "NPV")) = "DOR"_("PPV,NPV"). $
When exact interval arithmetic proves the left- and right-hand intervals disjoint across the printed $plus.minus 0.5 "ULP"$ box, _no_ $2 times 2$ table of any sample size $N$ or disease prevalence can generate the printed row. For diagnostic discrepancy magnitude, we report both (a) the exact minimum simultaneous uniform shift across all four metrics required to restore feasibility and (b) the single-metric signed NPV gap computed as exact implied NPV minus printed NPV *before* display rounding (conditional on Sensitivity, Specificity, and PPV being held fixed).

*3. Multiplier-Independent Bland–Altman Symmetry and Width Bounds.* For parametric limits $"LoA"_"lo" = mu - k sigma$ and $"LoA"_"hi" = mu + k sigma$, midpoint symmetry $|(hat(h) + hat(l))/2 - hat(mu)| <= e_mu + (e_h + e_l)/2$ holds for _every_ positive multiplier $k$—independently of whether authors used $1.96$, $2.0$, or Student-$t_(0.975, n-1)$. When the paired-difference SD $sigma$ is also printed, we distinguish the observed implied ratio $k_"imp" = (hat(h) - hat(l))/(2 hat(sigma))$ from the authors' intended multiplier $k$, and flag a width contradiction only when no intended multiplier $k in [1.88, 2.27]$ fits inside the printed rounding intervals. This widened admissible band explicitly accommodates both population-denominator SD ($1.96 sqrt((n-1)/n)$ down to $n = 13$) and small-sample Student-$t$ multipliers down to $n = 10$ ($t_(0.975, 9) approx 2.2622$). Width-based flags therefore assume the authors' intended multiplier lies in $[1.88, 2.27]$ (excluding $n <= 9$ Student-$t$ cohorts, where e.g. $t_(0.975, 8) approx 2.306 > 2.27$, or $n <= 12$ cohorts mixing sample- and population-denominator SDs, where e.g. $1.96 sqrt(11/12) approx 1.877 < 1.88$), whereas midpoint-symmetry contradictions require no multiplier assumption. Rows where $-hat(mu)$ restores symmetry are logged separately as bias/LoA sign reversals, and malformed tokens lacking decimal points (such as leading-zero integers like `"008"`) are excluded into a separate malformed-token count rather than evaluated as numeric SDs.

*4. Circular Astigmatism Axis Breakdown.* Because spherocylindrical axes satisfy $alpha equiv alpha + pi$, averaging two equal-magnitude astigmatic eyes at 5° and 175° yields an arithmetic mean of 90°—literally orthogonal to the true Thibos vector mean (0°, $J_45 = 0$). By the triangle inequality in double-angle Thibos space, vector-mean cylinder magnitude can never exceed the mean scalar cylinder magnitude.

== Planted-Fault Calibration and Symmetrically Filtered Corpus Protocol

Before scanning real papers, we evaluated the solver core on 24 planted faults and 24 tricky clean controls (boundary rounding, unsigned cylinder, small-sample $t$-multipliers, and sign-flipped Bland–Altman bias), obtaining #R(D, "unit_caught") recall (95% Clopper–Pearson lower bound #R(D, "unit_rec_lo")%) and #R(D, "unit_fp") false positives. We next tested the full JATS XML table-extraction pipeline on 20 fault-injected XML articles and 20 adversarial clean XML controls (including spaced minus signs such as `"- 1.59 ± 0.91"`, `SD`/`ICC`/`Min`/`Max` columns, embedded parenthetical 95% CIs inside LoA cells, non-parametric footnotes, and _k_-fold/meta-analysis abstracts), obtaining #R(D, "xml_caught") recall (95% lower bound #R(D, "xml_rec_lo")%) and #R(D, "xml_fp") false positives (full-pipeline 95% upper bound #R(D, "xml_fp_hi")%; pooled #R(D, "pooled_fp") controls, exact 95% upper bound #R(D, "pooled_fp_hi")%). Clean control accuracy bounds only the designed-control false-positive rate under the stated interval model and does not estimate corpus-wide positive predictive value.

Following a locked post-exploratory audit protocol (after an initial exploratory pass on this corpus and internal methodological audit, the $k$ band was widened to $[1.88, 2.27]$, malformed missing-decimal tokens were isolated, and strict materiality thresholds were fixed prior to final regeneration, so these refinements are post-exploratory rather than preregistered; SHA-256 prefix #raw(R(D, "protocol_sha")), Appendix A), we retrieved #R(D, "n_fetched") unique open-access JATS XML articles (2015–2026) from NCBI PubMed Central on December 10, 2026 across three ophthalmic search strata capped at 700 records per stratum under NCBI default relevance sorting (refraction/astigmatism/IOL: top 700 of 2,097 hits; diagnostic accuracy/AI: top 700 of 775 hits; Bland–Altman device agreement: all 683 of 683 hits; 14 cross-stratum duplicates). Deterministic eligibility screening excluded #R(D, "n_excl_rev") review/meta-analysis articles and #R(D, "n_excl_noneye") non-ophthalmic records, leaving #R(D, "n_eye") eligible primary eye-care papers (#R(D, "n_eye_tbl") containing #R(D, "n_tables") structured XML tables). Across all #R(D, "n_raw_union") papers with parseable algebraic tables (pre-exclusion raw flags: #R(D, "diag_raw_flagged")/#R(D, "diag_raw") diagnostic and #R(D, "ba_raw_flagged")/#R(D, "ba_raw") agreement), automated full-text methodological screening then *symmetrically* excluded studies mentioning cross-validation/pooled/reader-averaged metrics (#R(D, "diag_excl") of #R(D, "diag_raw") diagnostic papers) or non-parametric/log-ratio/repeated-measures/secondary LoAs (#R(D, "ba_excl") of #R(D, "ba_raw") agreement papers; #R(D, "n_sym_excl_union") unique excluded papers), retaining #R(D, "n_ret_union") unique primary papers (#R(D, "n_ret_fam_sum") family entries with #R(D, "n_ret_overlap") cross-family overlaps; #R(D, "n_checks") total checks). In addition to automated symmetric screening, the author manually audited verbatim JATS XML tables, captions, and footnotes for the top 18 material witnesses to confirm table structure and exclude parsing artifacts.

= Empirical Findings Across 1,939 Primary Eye-Care Papers

== Stage-by-Stage Audit Flow and Prevalence Rates

Among the #R(D, "n_ret_union") symmetrically retained primary eye-care papers, #R(D, "any_k") contained at least one rounding-impossible algebraic contradiction (*#R(D, "any_pct")%*, nominal 95% binomial Wilson CI #R(D, "any_ci")—exact proportion for this retained set, with Wilson bounds reported purely as nominal binomial-model intervals; @table_rates, @fig_rates). None of the #R(D, "n_ret_overlap") papers checked in two families was flagged in both (#R(D, "n_dual_flag") dual-flagged overlaps), so family counts sum directly: #R(D, "se_k") + #R(D, "diag_k") + #R(D, "ba_k") = #R(D, "any_k").

#figure(
  table(
    columns: (1.9fr, 0.72fr, 0.72fr, 0.78fr, 0.78fr, 0.78fr, 1.35fr),
    inset: 3.6pt,
    align: (left, right, right, right, right, right, left),
    stroke: (x: none, y: 0.4pt + luma(190)),
    table.header(
      [*Check Family*], [*Raw Papers*], [*Sym. Excl.*], [*Retained _n_*], [*Retained Checks*], [*Flagged Papers*#super[d]], [*Rate (Nominal 95% Wilson CI)*],
    ),
    [Spherical equivalent], [#R(D, "se_raw")], [#R(D, "se_excl")], [#R(D, "se_n")], [#R(D, "se_items")], [#R(D, "se_k")], [#R(D, "se_pct")% (#R(D, "se_ci"))#super[a]],
    [Diagnostic $2 times 2$], [#R(D, "diag_raw")], [#R(D, "diag_excl")], [#R(D, "diag_n")], [#R(D, "diag_items")], [#R(D, "diag_k")], [#R(D, "diag_pct")% (#R(D, "diag_ci"))],
    [Bland–Altman LoA], [#R(D, "ba_raw")], [#R(D, "ba_excl")], [#R(D, "ba_n")], [#R(D, "ba_items")], [#R(D, "ba_k")], [#R(D, "ba_pct")% (#R(D, "ba_ci"))#super[b]],
    [*Unique Union*], [*#R(D, "n_raw_union")*], [*#R(D, "n_sym_excl_union")*], [*#R(D, "n_ret_union")*#super[c]], [*#R(D, "n_checks")*], [*#R(D, "any_k")*#super[c]], [*#R(D, "any_pct")% (#R(D, "any_ci"))*],
    [Circular axis (table-bearing)], [—], [—], [#R(D, "n_eye_tbl")], [#R(D, "axis_rows") rows], [#R(D, "axis_k")], [#R(D, "axis_tbl_pct")% (#R(D, "axis_tbl_ci"))#super[d]],
    [Circular axis (all primary)], [—], [—], [#R(D, "n_eye")], [#R(D, "axis_rows") rows], [#R(D, "axis_k")], [#R(D, "axis_all_pct")% (#R(D, "axis_all_ci"))#super[d]],
    [Circular axis (in SE set)], [—], [—], [#R(D, "se_n")], [—], [#R(D, "axis_in_se_k")], [#R(D, "axis_in_se_pct")% (#R(D, "axis_in_se_ci"))#super[d]],
  ),
  caption: [Complete stage-by-stage audit flow across #R(D, "n_eye") eligible primary open-access eye-care papers (#R(D, "n_eye_tbl") table-bearing papers; #R(D, "n_tables") JATS XML tables). #super[a]Separately, #R(D, "se_unsigned") paper reconciled under unsigned cylinder notation. #super[b]Width flags assume intended $k in [1.88, 2.27]$; separately, #R(D, "ba_signflip") papers showed bias/LoA sign reversals and #R(D, "ba_malformed") paper contained a malformed missing-decimal SD token. #super[c]`102 + 88 + 56 − 2 = 244` retained unique papers (`305 − 61 = 244`); `0` dual-flagged overlaps so `31 + 19 + 10 = 60` unique UNSAT papers. #super[d]Top four rows count rounding-UNSAT algebraic contradictions; bottom three rows count circular-axis parametric reporting (`mean ± SD`) methodological flags (scanned across XML tables; both table-bearing `1,865` and all-primary `1,939` denominators shown).],
) <table_rates>

#figure(
  image("figures/fig1_prevalence_rates.png", width: 86%),
  caption: [Paper-level rounding-impossible contradiction rates across symmetrically retained primary open-access ophthalmology and optometry studies (error bars denote nominal 95% binomial Wilson intervals).],
) <fig_rates>

== Strict Materiality Accounting (18 Unique Studies)

To prevent rounding-edge artifacts from inflating headline counts, we defined strict materiality criteria across the three algebraic families (locked prior to final corpus regeneration):
+ *Spherical equivalent (rounding excess):* minimum irreconcilable excess $>= 0.50$ D after subtracting the full combined half-ULP tolerance (#R(D, "mat_se_050") papers; #R(D, "mat_se_025") papers, including these #R(D, "mat_se_050"), exceeded a secondary $>= 0.25$ D excess threshold).
+ *Diagnostic $2 times 2$ (point-estimate single-metric NPV gap among rounding-UNSAT rows):* exact unrounded single-metric $|"implied NPV" - "printed NPV"| >= 5.0$ percentage points (#R(D, "mat_diag_5") papers, of which #R(D, "mat_diag_10") exceeded $>= 10.0$ pp; note that this is a point-estimate gap rather than an excess beyond the rounding box, so we also report the minimum simultaneous uniform shift across all four metrics, where #R(D, "mat_diag_u2") papers exceeded $>= 2.0$ pp and #R(D, "mat_diag_u5") exceeded $>= 5.0$ pp).
+ *Bland–Altman LoA (rounding excess or narrow implied ratio):* relative midpoint asymmetry excess $>= 25\%$ of the printed half-width (a scale-free dimensionless metric avoiding mixing mmHg, D, mm, and #sym.mu;m; #R(D, "mat_ba_asym") papers) OR observed implied ratio $k_"imp" < 1.0$ excluding malformed tokens (#R(D, "mat_ba_k") papers; rounded displayed values $k_"imp" approx #R(D, "ba_k_min_val"), 0.824, #R(D, "ba_k_max_val")$, conditional on SD reporting), with #R(D, "mat_ba_ov") within-family overlap yielding #R(D, "mat_ba_union") unique agreement papers.

With #R(D, "mat_cross_ov") cross-family overlaps, the exact union equals #raw(R(D, "mat_formula")) unique primary studies spanning #R(D, "mat_authors") distinct first-author strings (@table_cases). Note that distinct first-author strings do not alone prove independent research groups without full co-author network matching.

#figure(
  image("figures/fig2_grim2x2_dor.png", width: 82%),
  caption: [Scale-free $2 times 2$ Diagnostic Odds Ratio audit across symmetrically retained primary ophthalmic diagnostic studies (#R(D, "dor_pass_n") exact passes; #R(D, "dor_fail_n") rounding-UNSAT rows). Red diamonds in the upper-left and lower-right quadrants indicate DORs on opposite sides of 1 (opposite-sign log-DORs).],
) <fig_dor>

== Four Recurring Incompatibility Signatures

*1. Opposite-Side Diagnostic Odds Ratios and Large Single-Metric Gaps.* Across #R(D, "diag_k")/#R(D, "diag_n") retained diagnostic papers (@fig_dor), the sharpest incompatibilities occurred when sensitivity and specificity implied $"DOR" > 1$ while PPV and NPV implied $"DOR" < 1$ (or vice versa), establishing opposite directions of association under any $2 times 2$ model. Two such discrepancies occurred in general-medical journals (`Case B2-2X2-01`: implied minus printed NPV `+57.52` pp, uniform shift `12.89` pp, opposite-side DORs `2.040` vs `0.147`; `Case B2-2X2-06`: implied minus printed NPV `−11.48` pp, uniform shift `4.06` pp, opposite-side DORs `0.741` vs `2.984`). Additional specialty studies showed `−27.96` pp (`Case B2-2X2-02`, uniform shift `5.77` pp) and `+15.50` pp (`Case B2-2X2-04`, uniform shift `3.88` pp) single-metric discrepancies. Possible explanations—such as column swaps, copied metric cells, or mismatched evaluation subsets—remain hypotheses pending author confirmation.

*2. Spherical Equivalent Excesses Beyond Half a Diopter.* Among #R(D, "se_k")/#R(D, "se_n") refraction papers (@fig_se_ba, left), #R(D, "mat_se_050") exceeded `0.50 D` irreconcilable excess across both cylinder signs (`8.175 D`, `7.6375 D`, and `0.5625 D`) and #R(D, "mat_se_025") (including these #R(D, "mat_se_050")) exceeded `0.25 D`. Notably, while the minimum irreconcilable excess across both cylinder-sign equations $S plus.minus C/2$ is `8.175 D` for `Case B2-SE-01` and `7.6375 D` for `Case B2-SE-02`, even hypothesizing an omitted minus sign on the printed *sphere* of `Case B2-SE-01` ($S arrow.r -S$, outside the cylinder-sign check) still leaves a computed `0.30 D` discrepancy against its `0.125 D` rounding allowance (and flipping the printed *SE* sign on `Case B2-SE-02` still leaves `0.15 D > 0.0125 D`), underscoring why hypothesized root causes cannot be asserted without raw author data.

*3. Narrow Bland–Altman Half-Widths and Off-Center Midpoints.* Among #R(D, "ba_k")/#R(D, "ba_n") retained agreement papers (@fig_se_ba, right), #R(D, "mat_ba_k") exhibited observed implied ratios $k_"imp" < 1.0$ (rounded values `0.286`, `0.824`, `0.971`), while #R(D, "mat_ba_asym") exhibited midpoint asymmetries exceeding 25% of the printed half-width—including two studies (`Case B2-BA-03`, `805.8%`; `Case B2-BA-06`, `190.9%`) whose printed mean bias lay completely outside its own 95% LoA interval. Width-based flags assume that `±` denotes the paired-difference SD and that the authors' intended multiplier lies in $k in [1.88, 2.27]$, whereas midpoint-asymmetry flags require no multiplier assumption. In `Case B2-BA-04` (displayed $k_"imp" approx 0.286$, unrounded `0.2857`), the printed half-width was $6.86 times$ narrower than $plus.minus 1.96 "SD"$, a pattern mathematically consistent with—though not proving—reporting a 95% CI of the mean bias under an LoA heading; if confirmed, such understatements distort device-interchangeability assessments used in clinical workflows.

#figure(
  image("figures/fig3_se_and_ba_severity.png", width: 86%),
  caption: [Left: Distribution of minimum irreconcilable spherical-equivalent excess (after rounding allowance) across #R(D, "se_k") flagged primary refraction studies. Right: Observed implied Bland–Altman ratio $k_"imp"$ relative to the admissible intended multiplier band $k in [1.88, 2.27]$, excluding malformed tokens.],
) <fig_se_ba>

*4. Parametric Averaging of Circular Astigmatism Axes.* Across all #R(D, "n_eye_tbl") table-bearing primary studies (#R(D, "n_eye") eligible primary studies overall), #R(D, "axis_k") articles (#R(D, "axis_tbl_pct")% of table-bearing, nominal 95% CI #R(D, "axis_tbl_ci")\; #R(D, "axis_all_pct")% of all primary, nominal 95% CI #R(D, "axis_all_ci")\; #R(D, "axis_rows") rows)—including #R(D, "axis_in_se_k")/#R(D, "se_n") (#R(D, "axis_in_se_pct")%, nominal 95% CI #R(D, "axis_in_se_ci")) strictly within the refraction-checked subset—reported raw parametric `mean ± SD` for circular 0°–180° astigmatism axes (@fig_axis).

#figure(
  image("figures/fig4_circular_axis_witness.png", width: 62%),
  caption: [Double-angle ($2 theta$) geometric witness of circular-axis breakdown: two equal-magnitude eyes at 5° and 175° have an exact Thibos vector mean of 0°, whereas naive arithmetic averaging yields 90° (orthogonal error).],
) <fig_axis>

#figure(
  table(
    columns: (1.05fr, 0.8fr, 1.35fr, 1.85fr, 1.75fr),
    inset: 3.4pt,
    align: (left, center, left, left, left),
    stroke: (x: none, y: 0.4pt + luma(190)),
    table.header(
      [*Case ID*], [*Era*], [*Broad Venue Tier*], [*Proved Mathematical Incompatibility*], [*Unconfirmed Hypotheses (Author Check Needed)*],
    ),
    [`B2-2X2-01`], [2021–2026], [General Medical], [Implied − printed NPV `+57.52` pp (uniform `12.89` pp); opposite-side DORs (`2.040` vs `0.147`)], [Formula/transcription fault or mismatched denominator],
    [`B2-2X2-02`], [2021–2026], [Ophthalmology / Vision], [Implied − printed NPV `−27.96` pp (uniform `5.77` pp)], [Duplicated metric column or subset mismatch],
    [`B2-2X2-03`], [2021–2026], [Multidisciplinary], [Implied − printed NPV `−16.06` pp (uniform `3.52` pp)], [Transcription error or non-identical sample],
    [`B2-2X2-04`], [2021–2026], [Ophthalmology / Vision], [Implied − printed NPV `+15.50` pp (uniform `3.88` pp)], [Multi-class aggregation or transcription error],
    [`B2-2X2-06`], [2021–2026], [General Medical], [Implied − printed NPV `−11.48` pp (uniform `4.06` pp); opposite-side DORs (`0.741` vs `2.984`)], [Column shift or sign/label inversion],
    [`B2-SE-01`], [2015–2020], [Ophthalmology / Vision], [Min SE excess `8.175 D` across $S plus.minus C/2$ (raw `8.30 D`; tol `0.125 D`); flipping sphere sign $S arrow.r -S$ still leaves `0.30 D > 0.125 D`], [Sphere sign omission plus secondary offset or sample mismatch],
    [`B2-SE-02`], [2021–2026], [Ophthalmology / Vision], [Min SE excess `7.6375 D` across $S plus.minus C/2$ (raw `7.65 D`; tol `0.0125 D`); flipping SE sign still leaves `0.15 D`], [SE sign omission plus secondary `0.15 D` offset],
    [`B2-SE-03`], [2021–2026], [Multidisciplinary], [Min SE excess `0.5625 D` across $S plus.minus C/2$ (raw `0.575 D`; tol `0.0125 D`)], [Possible sphere/SE cell duplication],
    [`B2-BA-02`], [2021–2026], [Multidisciplinary], [Midpoint excess `1.75` units (`74.5%` of half-width)], [LoA transcription error or non-standard bounds],
    [`B2-BA-03`], [2021–2026], [Ophthalmology / Vision], [Midpoint excess `0.765` units (`805.8%`; bias outside LoA)], [Decimal/sign transcription error or mismatched pair],
    [`B2-BA-04`], [2021–2026], [Ophthalmology / Vision], [Observed $k_"imp" approx 0.286$ (unrounded `0.2857`; $6.86 times$ narrower than $1.96 "SD"$; width flag assumes SD and intended $k in [1.88, 2.27]$)], [Possible 95% CI of mean reported under LoA label],
  ),
  caption: [Representative pseudonymized, coarsened primary-study witnesses. Exact printed tuples, PMCIDs, DOIs, and raw JATS XML slices are withheld from public tables to avoid casual public naming prior to private author courtesy notification (while recognizing that open-source code plus the public PMC search queries permit independent reproduction); full witnesses are available confidentially to journal editors and peer reviewers.],
) <table_cases>

= Discussion, Limitations, and Pre-Submission Workflow

In this checkable open-access sample, #R(D, "any_k")/#R(D, "any_n") retained primary papers (#R(D, "any_pct")%) printed table values mutually incompatible under exact arithmetic—conditional on shared same-sample denominators and, for Bland–Altman width flags, an intended multiplier in $[1.88, 2.27]$—with #R(D, "mat_total") meeting strict materiality criteria. Such tables can pass peer review; how frequently this occurs across the wider literature was not measured. Because our solver runs locally on a standard CPU without external API calls, ophthalmology, optometry, and medical-AI journals can offer _Optics Statcheck_ as a voluntary, non-punitive pre-submission author check to detect and reconcile incompatible refraction, $2 times 2$ diagnostic, and Bland–Altman tables before peer review begins, alongside recommending Thibos $(J_0, J_45)$ or Alpins vector summaries for astigmatism axes.

== Limitations and Verification Boundaries

@table_epistemic delineates the exact verification boundary across formal proofs, automated extraction, and empirical counts. Four limitations govern interpretation: (1) PMC Open Access JATS XML covers open-access publications only, and the refraction and diagnostic strata are fixed, relevance-ranked retrievals capped at 700 hits followed by deterministic filtering; observed proportions are exact for this retained set, and the reported Wilson intervals are nominal binomial-model intervals (assuming idealized simple random sampling) rather than design-based sampling-precision estimates for all published eye research; (2) only #R(D, "n_ret_union")/#R(D, "n_eye") (`12.6%`) of eligible primary articles had parseable, symmetrically retained tables matching our strict extraction schemas; (3) despite symmetric full-text exclusions for cross-validation, pooled metrics, reader averaging, non-parametric LoAs, log-ratios, and repeated-measures designs, undocumented differences in missing-data denominators across table rows, non-standard summary conventions (such as SEM reported under `±` without explicit notation), or Bland–Altman cohorts falling outside $k in [1.88, 2.27]$ ($n <= 9$ Student-$t$ cohorts or $n <= 12$ cohorts mixing sample- and population-denominator SDs) could still account for some flags and require raw author confirmation; and (4) manual XML verification covered the top 18 material witnesses rather than all #R(D, "any_k") flagged papers, so *corpus-wide positive predictive value (PPV) was not estimated* (the #R(D, "xml_fp") full-pipeline XML control bound of #R(D, "xml_fp_hi")% and pooled #R(D, "pooled_fp") bound of #R(D, "pooled_fp_hi")% bound only the designed-control false-positive rate under the stated interval model).

#figure(
  table(
    columns: (1.5fr, 3.1fr, 1.6fr),
    inset: 3.6pt,
    align: (left, left, left),
    stroke: (x: none, y: 0.4pt + luma(190)),
    table.header([*Epistemic Layer*], [*Specific Claim Established Here*], [*Verification Basis*]),
    [*Formally Proved*], [Cohort SE linearity, dual-sign rounding soundness, scale-free $2 times 2$ DOR identity, multiplier-independent BA midpoint symmetry, width bounds for intended $k in [1.88, 2.27]$, and circular-axis orthogonal breakdown.], [Lean 4.33.1 (#R(D, "lean_theorems") theorems) + passing FormalGen artifact (#R(D, "fg_theorems") theorems, tool commit #raw(R(D, "fg_commit")), digest #raw(R(D, "fg_cert_sha16"))), standard axioms only.],
    [*Software-Calibrated*], [`100%` recall (#R(D, "unit_caught") unit, #R(D, "xml_caught") XML) and `0%` designed-control FP (#R(D, "xml_fp") full-pipeline XML, 95% upper bound #R(D, "xml_fp_hi")%; #R(D, "pooled_fp") pooled, upper bound #R(D, "pooled_fp_hi")%); individual Z3/CP-SAT verdicts trusted without Lean replay.], [Deterministic Z3 #R(D, "z3_ver") / OR-Tools #R(D, "ortools_ver") + JATS XML mutation benchmark.],
    [*Empirically Observed*], [#R(D, "any_k")/#R(D, "any_n") (#R(D, "any_pct")%) symmetrically retained primary eye papers with rounding-UNSAT tables; #R(D, "mat_total") meeting strict materiality criteria; #R(D, "axis_k")/#R(D, "n_eye_tbl") table-bearing (#R(D, "axis_k")/#R(D, "n_eye") all primary) parametric circular-axis reports.], [SHA-256-pinned PMC OA JATS XML (Dec 10, 2026) + manual XML audit of top 18 witnesses.],
    [*Requires External Check*], [Corpus-wide positive predictive value, definitive root cause per flagged paper (typo, column swap, undocumented missingness, SEM notation, or $n <= 9$ Student-$t$ / $n <= 12$ mixed-SD LoA), and author-confirmed corrections.], [Private author courtesy notification and original dataset review.],
  ),
  caption: [Explicit separation of formally proved mathematical bounds, software calibration, empirical open-access observations, and claims requiring external author confirmation.],
) <table_epistemic>

= Appendix A: Formal Verification & Reproducibility Inventory
#set text(size: 7.9pt)
#set par(justify: false, leading: 0.46em)
- *Lean 4.33.1 Soundness Library (`OpticsStatcheck`, #R(D, "lean_theorems") theorems; axioms strictly `{propext, Classical.choice, Quot.sound}`):* `se_transpose_invariant`, `cohort_se_linear`, `se_rounding_soundness`, `se_rounding_unsat_implies_contradiction`, `se_unsigned_cyl_discrepancy`, `se_dual_sign_unsat`, `pv_axis_pi_periodic`, `pv_norm_exact`, `axis_arithmetic_mean_orthogonal_witness`, `cohort_vector_cyl_le_scalar_mean`, `ratio_rounding_bounds`, `diagnostic_2x2_cross_identity`, `bland_altman_symmetry_soundness`, `bland_altman_width_soundness`.
- *Passing FormalGen Compositional Artifact:* Compiled from this study's specification using unmodified upstream FormalGen (tool commit #raw(R(D, "fg_commit")), Apache-2.0, clean tree; `status: passed`, `accepted: true`, digest prefix #raw(R(D, "fg_cert_sha16")), axioms strictly `{propext, Classical.choice, Quot.sound}`), #R(D, "fg_theorems") theorems / #R(D, "fg_decls") audited declarations linking spherocylindrical transposition to spherical equivalent and Bland–Altman LoA (intended $k in [1.88, 2.27]$) to midpoint invariance.
- *Solvers, Protocol & Archive:* Z3 #R(D, "z3_ver") and OR-Tools CP-SAT #R(D, "ortools_ver") (verdicts trusted, not replayed inside Lean). Protocol SHA-256 prefix #raw(R(D, "protocol_sha")); corpus retrieved Dec 10, 2026 via NCBI E-utilities (`db=pmc`, `"open access"[Filter]`, `2015:2026[DP]`, NCBI default relevance sort, capped at 700/stratum: 700/2,097 refraction, 700/775 diagnostic, 683/683 agreement; 2,069 unique articles). Open-source code, Lean proofs, calibration suites, and pseudonymized results archive at `https://github.com/hamiltoneyeinc/optics-statcheck` (with a permanent Zenodo archive DOI to be minted upon public release); raw XML witnesses are held privately for confidential review and author courtesy notification.

#bibliography("references.bib", style: "american-medical-association")
