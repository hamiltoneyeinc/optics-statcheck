// House style for clinical and vision-science preprints: plain single column, no boxes.
#let VERSION = "1.1.0"
#let RELEASE_DATE = "December 17, 2026"
#let ZENODO_DOI = "10.5281/zenodo.25329481"
#let CONCEPT_DOI = "10.5281/zenodo.25076286"
#let V1_0_0_DOI = "10.5281/zenodo.25076287"

#let D = json("paper_data.json")

// R(data, key) binds a reported value to the verified receipts. A missing key aborts compilation.
#let R(data, key) = {
  if key not in data {
    panic("Missing receipt key in paper: " + key)
  }
  str(data.at(key))
}

#let accent = rgb("#0071BC")
#let email = link("mailto:christopherhamiltonresearch@gmail.com")[christopherhamiltonresearch\@gmail.com]
#let doi_link(doi) = link("https://doi.org/" + doi, doi)

#let optics_paper(title: [], subtitle: [], authors: (), author_note: [], date: [], abstract: [], keywords: (), body) = {
  set document(title: title, author: authors, keywords: keywords)
  set page(paper: "us-letter", margin: (x: 0.85in, y: 0.78in), numbering: "1", number-align: center)
  set text(font: "New Computer Modern", size: 10pt, lang: "en")
  set par(justify: true, leading: 0.54em, spacing: 0.84em)
  set heading(numbering: "1.1")
  show heading.where(level: 1): set text(size: 11.8pt)
  show heading.where(level: 1): set block(above: 1.2em, below: 0.55em)
  show heading.where(level: 2): set text(size: 10.4pt)
  show heading.where(level: 2): set block(above: 1.0em, below: 0.5em)
  show link: set text(fill: accent)
  show ref: set text(fill: accent)
  show cite: set text(fill: accent)
  set figure(gap: 0.6em)
  show figure.caption: it => block(width: 100%, {
    set align(left)
    set text(size: 8.6pt)
    set par(justify: false, leading: 0.5em)
    it
  })
  set table(stroke: none, inset: (x: 4pt, y: 3.4pt))
  show table: set text(size: 8.4pt)
  show table: set par(justify: false, leading: 0.5em)
  show bibliography: set text(size: 8.4pt)
  show bibliography: set par(leading: 0.42em, spacing: 0.6em)
  align(center)[
    #set par(justify: false)
    #text(size: 15.2pt, weight: "bold", hyphenate: false, title)
    #v(0.1em)
    #text(size: 11pt, style: "italic", hyphenate: false, subtitle)
    #v(0.45em)
    #text(size: 10.5pt)[*#authors.join(", ")*#footnote(author_note)]
    #v(0.22em)
    #text(size: 9pt, date)
  ]
  v(0.5em)
  align(center, text(size: 10.5pt, weight: "bold")[Abstract])
  pad(x: 0.25in)[
    #abstract
    #if keywords.len() > 0 [
      #parbreak()
      #text(size: 9pt)[*Keywords:* #keywords.join("; ")]
    ]
  ]
  body
}

#show: optics_paper.with(
  title: [Optics Statcheck: Formal Verification of Published Eye-Care Calculations],
  subtitle: [Lean-proved optical and diagnostic invariants uncover rounding-impossible tables across nearly one in four retained open-access papers],
  authors: ("Christopher Hamilton, O.D.",),
  author_note: [Hamilton Eye, Brandon & Plant City, FL, USA. ORCID 0009-0007-5367-8615. Correspondence: #email. *Preprint v#VERSION, not yet peer reviewed.* Zenodo DOI: #doi_link(ZENODO_DOI) (concept DOI: #doi_link(CONCEPT_DOI)). Released under the Apache-2.0 license. @sec-disclosures gives the full disclosures.],
  date: [#RELEASE_DATE],
  abstract: [
    Clinical decisions in eye care depend on published tables of refraction, diagnostic accuracy, and device agreement. Generic statistical checkers audit _p_-values, but they do not test the algebraic laws that these tables must obey. We introduce Optics Statcheck, an open-source pipeline that flags a table only when no values inside its printed rounding intervals can satisfy the governing law. Its rules rest on #R(D, "lean_theorems") theorems proved in Lean 4. In an 88-case planted-fault benchmark, the checker catches every fault (#R(D, "unit_caught") solver cases and #R(D, "xml_caught") full-article cases) and flags #R(D, "pooled_fp") clean controls (95% upper bound #R(D, "pooled_fp_hi")%). We then audit open-access papers from PubMed Central (2015–2026). Of #R(D, "n_eye") eligible primary eye-care studies, #R(D, "n_ret_union") have parseable tables that remain after symmetric study-design exclusions. Among these, #R(D, "any_k") (#R(D, "any_pct")%, nominal 95% Wilson CI #R(D, "any_ci")) contain at least one rounding-impossible contradiction: #R(D, "se_k")/#R(D, "se_n") in spherical equivalent, #R(D, "diag_k")/#R(D, "diag_n") in $2 times 2$ diagnostic metrics, and #R(D, "ba_k")/#R(D, "ba_n") in Bland–Altman limits of agreement. Strict materiality criteria are met by #R(D, "mat_total") studies, including two in general-medical journals whose diagnostic odds ratios fall on opposite sides of 1. Separately, #R(D, "axis_k") studies (#R(D, "axis_all_pct")%) report arithmetic means of circular astigmatism axes. Every flag assumes that the compared cells share one sample, and Bland–Altman width flags also assume an intended multiplier from 1.88 to 2.27. A contradiction shows that printed digits are incompatible. It does not show misconduct, clinical harm, or which cell is wrong. Public cases are pseudonymized pending private author review.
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
)

= Introduction

Published clinical tables sit directly upstream of systematic reviews, clinical guidelines, surgical nomograms, and benchmarks for medical artificial intelligence (AI). In psychology, automated tools such as statcheck @nuijten2016 and GRIM @brown2017 showed that a notable share of peer-reviewed articles contain internal numerical inconsistencies that pass review undetected.

Ophthalmology and visual optics are especially exposed to such errors because routine reporting blends several kinds of domain-specific arithmetic. These include signed spherocylindrical algebra, circular 0°–180° astigmatism axes @alpins1993 @thibos1997, multi-metric $2 times 2$ diagnostic tables for automated screening AI, and parametric Bland–Altman limits for device interchangeability @bland1986. Methodologists have warned for decades against averaging astigmatism axes arithmetically @alpins1993 @thibos1997. They have also warned against reporting a confidence interval (CI) of the mean bias in place of the 95% limits of agreement (LoA) @bland1986. To our knowledge, no formally verified, open-source instrument has systematically measured how often peer-reviewed open-access eye-care tables are mathematically impossible.

An automated audit of clinical tables must meet two requirements. First, it must prevent false flags caused by rounding boundaries, unsigned cylinder notation, non-parametric summaries, or _k_-fold cross-validation averages. Second, it must avoid public attribution before humans review the context and authors can verify the finding privately. We design Optics Statcheck around four principles:

+ *Machine-checked rules.* Every mathematical checking rule is proved in the Lean 4 theorem prover @demoura2021, alongside a compositional proof artifact compiled with the FormalGen tool @marom2026. Checks on cohort means use only exact linear or prevalence-invariant identities. We avoid nonlinear formulas, for which Jensen's inequality invalidates group-mean checks.
+ *No rounding excuse.* Exact solvers flag a table only when no real or integer values inside the rounding interval of every printed number can satisfy the governing law. Each interval is ±0.5 unit in the last printed place (ULP).
+ *Calibration and symmetric filtering.* We calibrate the solver core and the full table-extraction pipeline on planted faults and adversarial clean controls before the corpus audit. Study-design exclusions then apply identically to flagged and unflagged papers, so every denominator matches its exact estimand.
+ *Pseudonymized reporting.* Public examples give a coarsened era, a broad venue tier, and the size of the discrepancy, without search-identifiable cell combinations. Full witnesses, pinned by SHA-256, stay in a controlled private archive for confidential editorial verification and direct private author notification.

The paper makes two contributions: the formally verified instrument, and a first measurement of how often it finds a contradiction. At least one rounding-impossible contradiction appears in #R(D, "any_k") of #R(D, "any_n") retained primary papers (#R(D, "any_pct")%), or nearly one in four (@fig_rates).

#figure(
  image("figures/fig1_prevalence_rates.pdf", width: 100%),
  caption: [Share of symmetrically retained primary open-access ophthalmology and optometry papers with at least one rounding-impossible contradiction, by check family. Labels give the percentage and the flagged/retained paper counts. Error bars show nominal 95% binomial Wilson intervals. Two papers belong to two families, so the family denominators sum to #R(D, "n_ret_fam_sum") rather than #R(D, "n_ret_union"). LoA: limits of agreement.],
) <fig_rates>

= Exact Table Laws

We formalize four families of audit invariants in Lean 4.33.1 @demoura2021. The library contains #R(D, "lean_theorems") theorems under standard axioms only (`propext`, `Classical.choice`, `Quot.sound`). With the unmodified upstream FormalGen tool @marom2026 (commit #raw(R(D, "fg_commit")), clean repository), we also compile and verify a compositional specification of transposition and Bland–Altman agreement. That artifact passes with #R(D, "fg_theorems") theorems and #R(D, "fg_decls") audited declarations, again under standard axioms only (digest prefix #raw(R(D, "fg_cert_sha16"))). @app-verification lists every theorem.

Verdicts on individual tables are computed in software and are trusted rather than replayed inside Lean. Z3 #R(D, "z3_ver") and exact rational interval arithmetic decide every corpus row. OR-Tools CP-SAT #R(D, "ortools_ver") adds an exact integer test when a cohort size is supplied. The corpus extractor does not supply cohort sizes, so CP-SAT contributes to the calibration cases only.

== Spherical Equivalent

The spherical equivalent (SE) of a refraction with sphere $S$ and cylinder $C$ is $"SE"(S, C) = S + C / 2$. This formula is strictly linear, so expectation commutes across any finite cohort $s$ of size $n > 0$:

$ overline("SE") = 1/n sum_(i in s) (S_i + C_i / 2) = overline(S) + overline(C) / 2. $

Unlike nonlinear conversions such as vertex transfer or Snellen-to-logMAR, the cohort mean therefore carries no Jensen's-inequality bias, provided that all three means share the same underlying sample. If the printed values $(hat(S), hat(C), hat("SE"))$ have half-ULP rounding tolerances $(e_S, e_C, e_"SE")$, any consistent exact data must satisfy

$ |hat("SE") - (hat(S) + hat(C)/2)| <= e_"SE" + e_S + e_C / 2. $

Some authors print the cylinder magnitude without its minus sign. To avoid flagging them, our dual-sign rule records a hard contradiction only when both $"SE" = S + C/2$ and $"SE" = S - C/2$ are unsatisfiable in Z3. Rows reconciled by $S - C/2$ are classified separately as unsigned-cylinder notation.

== Diagnostic Accuracy

Consider any single-cohort, non-degenerate $2 times 2$ contingency table $("TP", "FN", "FP", "TN")$ with positive margins. Exact algebra links its sensitivity (Sens), specificity (Spec), positive predictive value (PPV), and negative predictive value (NPV) through an identity that does not depend on prevalence or sample size:

$ "Sens" dot "Spec" dot (1 - "PPV") dot (1 - "NPV") = (1 - "Sens") dot (1 - "Spec") dot "PPV" dot "NPV". $

Equivalently, whenever all four probabilities lie strictly in $(0, 1)$, the diagnostic odds ratio (DOR) implied by sensitivity and specificity must equal the one implied by the predictive values:

$ "DOR"_("Sens,Spec") = ("Sens" dot "Spec") / ((1 - "Sens")(1 - "Spec")) = ("PPV" dot "NPV") / ((1 - "PPV")(1 - "NPV")) = "DOR"_("PPV,NPV"). $

We flag a row when exact interval arithmetic proves that the two sides of the identity are disjoint across the printed ±0.5 ULP box. In that case, no $2 times 2$ table of any sample size $N$ or disease prevalence can generate the printed row.

We report the size of a diagnostic discrepancy in two ways. The minimum uniform shift is the smallest simultaneous shift of all four metrics, beyond their rounding intervals, that restores feasibility. The signed NPV gap is the exact implied NPV minus the printed NPV, computed before display rounding and conditional on sensitivity, specificity, and PPV being held fixed.

== Bland–Altman Agreement

Parametric limits of agreement are $"LoA"_"lo" = mu - k sigma$ and $"LoA"_"hi" = mu + k sigma$, where $mu$ is the mean bias and $sigma$ is the standard deviation (SD) of the paired differences. With printed limits $hat(l)$ and $hat(h)$, midpoint symmetry requires

$ |(hat(h) + hat(l))/2 - hat(mu)| <= e_mu + (e_h + e_l)/2. $

This bound holds for every positive multiplier $k$, whether the authors used 1.96, 2.0, or Student-$t_(0.975, n-1)$. Midpoint contradictions therefore require no multiplier assumption. Rows where $-hat(mu)$ restores symmetry are logged separately as bias/LoA sign reversals.

When the SD is also printed, we can check the width of the interval. We distinguish the observed implied ratio $k_"imp" = (hat(h) - hat(l))/(2 hat(sigma))$ from the multiplier $k$ that the authors intended. A width contradiction is flagged only when no intended multiplier $k in [1.88, 2.27]$ fits inside the printed rounding intervals. Malformed tokens that lack a decimal point, such as the leading-zero integer `008`, are counted separately and are not evaluated as numeric SDs.

The admissible band is deliberately wide. It accommodates the population-denominator SD ($1.96 sqrt((n-1)/n)$, down to $n = 13$) and small-sample Student-$t$ multipliers (down to $n = 10$, where $t_(0.975, 9) approx 2.2622$). It excludes two situations: Student-$t$ cohorts with $n <= 9$, where for example $t_(0.975, 8) approx 2.306 > 2.27$, and cohorts with $n <= 12$ that mix sample- and population-denominator SDs, where for example $1.96 sqrt(11/12) approx 1.877 < 1.88$.

== Circular Axes

Astigmatism axes are circular: they satisfy $alpha equiv alpha + pi$. Averaging two equal-magnitude astigmatic eyes at 5° and 175° gives an arithmetic mean of 90°. That mean is exactly orthogonal to the true Thibos vector mean, which lies at 0° with $J_45 = 0$. By the triangle inequality in double-angle Thibos space, the cylinder magnitude of the vector mean can never exceed the mean scalar cylinder magnitude.

= Audit Protocol

== Planted-Fault Calibration

We calibrate the checker at two levels before scanning real papers, for a total of 88 cases. The first level tests the solver core on 24 planted faults and 24 tricky clean controls, which cover boundary rounding, unsigned cylinder, small-sample $t$-multipliers, and sign-flipped Bland–Altman bias. It catches #R(D, "unit_caught") faults (recall 100%, 95% Clopper–Pearson lower bound #R(D, "unit_rec_lo")%) with #R(D, "unit_fp") false positives.

The second level tests the full extraction pipeline on articles in Journal Article Tag Suite (JATS) XML: 20 fault-injected articles and 20 adversarial clean controls. The controls include spaced minus signs such as `- 1.59 ± 0.91`, columns for SD, intraclass correlation (ICC), minimum, and maximum, parenthetical 95% CIs embedded inside LoA cells, non-parametric footnotes, and abstracts that mention _k_-fold validation or meta-analysis. The pipeline catches #R(D, "xml_caught") faults (95% lower bound #R(D, "xml_rec_lo")%) with #R(D, "xml_fp") false positives (95% upper bound #R(D, "xml_fp_hi")%).

Pooling both levels gives #R(D, "pooled_fp") false positives on clean controls (exact 95% upper bound #R(D, "pooled_fp_hi")%). This bound covers only the false-positive rate on designed controls under the stated interval model. It does not estimate the positive predictive value of a flag across the corpus.

== Corpus Retrieval

The audit protocol is locked but post-exploratory, not preregistered. After an initial exploratory pass on this corpus and an internal methodological audit, we widened the $k$ band to $[1.88, 2.27]$, isolated malformed tokens without decimal points, and fixed strict materiality thresholds. All three refinements preceded the final regeneration of the results (protocol SHA-256 prefix #raw(R(D, "protocol_sha"))).

On December 10, 2026, we retrieved #R(D, "n_fetched") unique open-access JATS XML articles (2015–2026) from NCBI PubMed Central (PMC). The search used three ophthalmic strata, each capped at 700 records under NCBI default relevance sorting:

- refraction, astigmatism, and intraocular lenses (IOL): the top 700 of 2,097 hits;
- diagnostic accuracy and AI: the top 700 of 775 hits;
- Bland–Altman device agreement: all 683 of 683 hits.

The strata share 14 duplicates. Deterministic eligibility screening then excluded #R(D, "n_excl_rev") review or meta-analysis articles and #R(D, "n_excl_noneye") non-ophthalmic records. This left #R(D, "n_eye") eligible primary eye-care papers, of which #R(D, "n_eye_tbl") contain #R(D, "n_tables") structured XML tables. @table_rates traces every later stage.

== Symmetric Exclusions

Parseable algebraic tables appear in #R(D, "n_raw_union") papers. Before any exclusion, the raw flags cover #R(D, "diag_raw_flagged")/#R(D, "diag_raw") diagnostic papers and #R(D, "ba_raw_flagged")/#R(D, "ba_raw") agreement papers. Automated full-text screening then removes study designs for which the checked identities need not hold. It applies the same rule to flagged and unflagged papers.

The screen excludes #R(D, "diag_excl") of #R(D, "diag_raw") diagnostic papers whose text mentions cross-validation, pooled, or reader-averaged metrics. It also excludes #R(D, "ba_excl") of #R(D, "ba_raw") agreement papers with non-parametric, log-ratio, repeated-measures, or secondary LoAs. In total, #R(D, "n_sym_excl_union") unique papers are excluded and #R(D, "n_ret_union") are retained. The retained set has #R(D, "n_ret_fam_sum") family entries, #R(D, "n_ret_overlap") cross-family overlaps, and #R(D, "n_checks") checks.

In addition to the automated screen, the author manually audited the verbatim JATS XML tables, captions, and footnotes of the top 18 material witnesses. This audit confirmed the table structure and excluded parsing artifacts.

#figure(
  table(
    columns: (1fr, auto, auto, auto, auto, auto, auto),
    align: (col, row) => (if col == 0 or col == 6 { left } else { right }) + (if row == 0 { bottom } else { horizon }),
    table.hline(stroke: 0.9pt),
    table.header(
      [*Check family*], [*Raw\ papers*], [*Symmetric\ exclusions*], [*Retained\ papers*], [*Retained\ checks*], [*Flagged\ papers*], [*Rate (nominal 95%\ Wilson CI)*],
    ),
    table.hline(stroke: 0.45pt),
    [Spherical equivalent#super[a]], [#R(D, "se_raw")], [#R(D, "se_excl")], [#R(D, "se_n")], [#R(D, "se_items")], [#R(D, "se_k")], [#R(D, "se_pct")% (#R(D, "se_ci"))],
    [Diagnostic $2 times 2$], [#R(D, "diag_raw")], [#R(D, "diag_excl")], [#R(D, "diag_n")], [#R(D, "diag_items")], [#R(D, "diag_k")], [#R(D, "diag_pct")% (#R(D, "diag_ci"))],
    [Bland–Altman LoA#super[b]], [#R(D, "ba_raw")], [#R(D, "ba_excl")], [#R(D, "ba_n")], [#R(D, "ba_items")], [#R(D, "ba_k")], [#R(D, "ba_pct")% (#R(D, "ba_ci"))],
    [*Unique union*#super[c]], [*#R(D, "n_raw_union")*], [*#R(D, "n_sym_excl_union")*], [*#R(D, "n_ret_union")*], [*#R(D, "n_checks")*], [*#R(D, "any_k")*], [*#R(D, "any_pct")% (#R(D, "any_ci"))*],
    table.hline(stroke: 0.45pt),
    [Circular axis, table-bearing#super[d]], [n/a], [n/a], [#R(D, "n_eye_tbl")], [#R(D, "axis_rows") rows], [#R(D, "axis_k")], [#R(D, "axis_tbl_pct")% (#R(D, "axis_tbl_ci"))],
    [Circular axis, all primary#super[d]], [n/a], [n/a], [#R(D, "n_eye")], [#R(D, "axis_rows") rows], [#R(D, "axis_k")], [#R(D, "axis_all_pct")% (#R(D, "axis_all_ci"))],
    [Circular axis, in the SE set#super[d]], [n/a], [n/a], [#R(D, "se_n")], [n/a], [#R(D, "axis_in_se_k")], [#R(D, "axis_in_se_pct")% (#R(D, "axis_in_se_ci"))],
    table.hline(stroke: 0.9pt),
  ),
  caption: [Stage-by-stage audit flow across #R(D, "n_eye") eligible primary open-access eye-care papers (#R(D, "n_eye_tbl") table-bearing papers, #R(D, "n_tables") JATS XML tables). The top four rows count rounding-impossible algebraic contradictions. #super[a] Separately, #R(D, "se_unsigned") paper reconciled under unsigned cylinder notation. #super[b] Width flags assume an intended $k in [1.88, 2.27]$. Separately, #R(D, "ba_signflip") papers showed bias/LoA sign reversals and #R(D, "ba_malformed") paper contained a malformed SD token without a decimal point. #super[c] Retained papers: 102 + 88 + 56 − 2 = 244, which equals 305 − 61. No paper is flagged in two families, so 31 + 19 + 10 = 60. #super[d] These three rows count a methodological flag, the reporting of mean ± SD for circular axes, scanned across XML tables. Both the table-bearing and the all-primary denominators are shown.],
) <table_rates>

= How Common Are Contradictions?

== Prevalence

Among the #R(D, "n_ret_union") retained primary papers, #R(D, "any_k") contain at least one rounding-impossible algebraic contradiction (#R(D, "any_pct")%, nominal 95% Wilson CI #R(D, "any_ci")). Spherical equivalent has the highest rate (#R(D, "se_k")/#R(D, "se_n"), #R(D, "se_pct")%), followed by $2 times 2$ diagnostic accuracy (#R(D, "diag_k")/#R(D, "diag_n"), #R(D, "diag_pct")%) and Bland–Altman agreement (#R(D, "ba_k")/#R(D, "ba_n"), #R(D, "ba_pct")%). @table_rates and @fig_rates give the intervals.

The proportion is exact for this retained set. The Wilson bounds are reported purely as nominal binomial-model intervals. Neither of the #R(D, "n_ret_overlap") papers checked in two families was flagged in both (#R(D, "n_dual_flag") dual-flagged overlaps), so the family counts sum directly: #R(D, "se_k") + #R(D, "diag_k") + #R(D, "ba_k") = #R(D, "any_k").

== Strict Materiality

Small rounding-edge artifacts should not inflate the headline count, so we defined strict materiality criteria for each family and locked them before the final corpus regeneration. Each paper is represented by its worst row. That is the row with the largest excess for SE, the largest minimum uniform shift for diagnostic tables, and the largest midpoint excess for Bland–Altman tables (a width-only flag ranks as an excess of 1.0 unit).

+ *Spherical equivalent (rounding excess).* The minimum irreconcilable excess is at least 0.50 diopters (D) after subtracting the full combined half-ULP tolerance. This criterion is met by #R(D, "mat_se_050") papers. A secondary threshold of at least 0.25 D is met by #R(D, "mat_se_025") papers, including these #R(D, "mat_se_050").
+ *Diagnostic $2 times 2$ (point-estimate NPV gap among rounding-impossible rows).* The exact unrounded gap $|"implied NPV" - "printed NPV"|$ is at least 5.0 percentage points (pp). This criterion is met by #R(D, "mat_diag_5") papers, and #R(D, "mat_diag_10") of them reach at least 10.0 pp. This gap is a point estimate rather than an excess beyond the rounding box, so we also report the minimum uniform shift across all four metrics. It is at least 2.0 pp in #R(D, "mat_diag_u2") papers and at least 5.0 pp in #R(D, "mat_diag_u5").
+ *Bland–Altman LoA (rounding excess or narrow implied ratio).* Either the midpoint excess is at least 25% of the printed half-width (#R(D, "mat_ba_asym") papers), or the observed implied ratio satisfies $k_"imp" < 1.0$, excluding malformed tokens (#R(D, "mat_ba_k") papers). The relative midpoint criterion is dimensionless, which avoids mixing mmHg, D, mm, and μm. The narrow ratios are #R(D, "ba_k_min_val"), 0.824, and #R(D, "ba_k_max_val") after display rounding, and they are conditional on SD reporting. With #R(D, "mat_ba_ov") paper meeting both criteria, #R(D, "mat_ba_union") unique agreement papers qualify.

There are #R(D, "mat_cross_ov") cross-family overlaps, so the exact union is #R(D, "mat_formula") unique primary studies. They span #R(D, "mat_authors") distinct first-author strings. Distinct strings alone do not prove independent research groups without full co-author network matching.

= What Goes Wrong?

Four incompatibility signatures recur across the flagged papers. @table_cases lists 11 representative cases in pseudonymized form. Its last column holds hypotheses only, because an algebraic contradiction does not reveal its own cause.

== Opposite-Side Odds Ratios

Contradictions appear in #R(D, "diag_k")/#R(D, "diag_n") retained diagnostic papers (@fig_dor). The sharpest occur when sensitivity and specificity imply $"DOR" > 1$ while PPV and NPV imply $"DOR" < 1$, or the reverse. The two metric pairs then describe opposite directions of association under any $2 times 2$ model.

Two such discrepancies come from general-medical journals. In case B2-2X2-01, the implied minus printed NPV is +57.52 pp, the uniform shift is 12.89 pp, and the DORs are 2.040 and 0.147. In case B2-2X2-06, the corresponding values are −11.48 pp, 4.06 pp, and DORs of 0.741 and 2.984.

Specialty studies also show large single-metric gaps on the same side of 1. The gap is −27.96 pp in case B2-2X2-02 (uniform shift 5.77 pp) and +15.50 pp in case B2-2X2-04 (uniform shift 3.88 pp). Column swaps, copied metric cells, or mismatched evaluation subsets could explain these rows, but such explanations remain hypotheses pending author confirmation.

#figure(
  {
    show table: set text(size: 8.2pt)
    table(
      columns: (auto, auto, 1.05fr, 2.5fr, 1.75fr),
      align: (_, row) => left + (if row == 0 { bottom } else { top }),
      table.hline(stroke: 0.9pt),
      table.header(
        [*Case*], [*Era*], [*Venue tier*], [*Proved mathematical incompatibility*], [*Unconfirmed hypothesis\ (author check needed)*],
      ),
      table.hline(stroke: 0.45pt),
      [B2-2X2-01], [2021–2026], [General medical], [Implied − printed NPV +57.52 pp (uniform shift 12.89 pp); opposite-side DORs (2.040 vs 0.147)], [Formula or transcription fault, or mismatched denominator],
      [B2-2X2-02], [2021–2026], [Ophthalmology / vision], [Implied − printed NPV −27.96 pp (uniform shift 5.77 pp)], [Duplicated metric column or subset mismatch],
      [B2-2X2-03], [2021–2026], [Multidisciplinary], [Implied − printed NPV −16.06 pp (uniform shift 3.52 pp)], [Transcription error or non-identical sample],
      [B2-2X2-04], [2021–2026], [Ophthalmology / vision], [Implied − printed NPV +15.50 pp (uniform shift 3.88 pp)], [Multi-class aggregation or transcription error],
      [B2-2X2-06], [2021–2026], [General medical], [Implied − printed NPV −11.48 pp (uniform shift 4.06 pp); opposite-side DORs (0.741 vs 2.984)], [Column shift or sign/label inversion],
      table.hline(stroke: 0.45pt),
      [B2-SE-01], [2015–2020], [Ophthalmology / vision], [Minimum SE excess 8.175 D across $S plus.minus C/2$ (raw 8.30 D, tolerance 0.125 D); flipping the sphere sign ($S arrow.r -S$) still leaves 0.30 D > 0.125 D], [Sphere sign omission plus secondary offset or sample mismatch],
      [B2-SE-02], [2021–2026], [Ophthalmology / vision], [Minimum SE excess 7.6375 D across $S plus.minus C/2$ (raw 7.65 D, tolerance 0.0125 D); flipping the SE sign still leaves 0.15 D > 0.0125 D], [SE sign omission plus secondary 0.15 D offset],
      [B2-SE-03], [2021–2026], [Multidisciplinary], [Minimum SE excess 0.5625 D across $S plus.minus C/2$ (raw 0.575 D, tolerance 0.0125 D)], [Possible sphere/SE cell duplication],
      table.hline(stroke: 0.45pt),
      [B2-BA-02], [2021–2026], [Multidisciplinary], [Midpoint excess 1.75 units (74.5% of half-width)], [LoA transcription error or non-standard bounds],
      [B2-BA-03], [2021–2026], [Ophthalmology / vision], [Midpoint excess 0.765 units (805.8% of half-width; bias outside its own LoA)], [Decimal or sign transcription error, or mismatched pair],
      [B2-BA-04], [2021–2026], [Ophthalmology / vision], [Observed $k_"imp" approx 0.286$ (unrounded 0.2857), $6.86 times$ narrower than 1.96 SD; the width flag assumes an SD and an intended $k in [1.88, 2.27]$], [Possible 95% CI of the mean reported under an LoA label],
      table.hline(stroke: 0.9pt),
    )
  },
  caption: [Representative pseudonymized and coarsened primary-study witnesses. Exact printed tuples, PMCIDs, DOIs, and raw JATS XML slices are withheld from public tables to avoid casual public naming before private author courtesy notification. Open-source code and the public PMC search queries nevertheless permit independent reproduction. Full witnesses are available confidentially to journal editors and peer reviewers.],
) <table_cases>

#figure(
  image("figures/fig2_grim2x2_dor.pdf", width: 100%),
  caption: [Scale-free $2 times 2$ audit of the #R(D, "diag_k") flagged diagnostic papers, each represented by its row with the largest minimum uniform shift. (a) DOR implied by sensitivity and specificity against DOR implied by PPV and NPV, on logarithmic axes. A consistent row lies on the identity line within its rounding bounds, as #R(D, "dor_pass_n") of the #R(D, "diag_items") retained rows do (not plotted). The other #R(D, "dor_fail_n") rows are rounding-impossible. In the shaded quadrants, the two DORs fall on opposite sides of 1 (opposite-sign log-DORs). One paper lies beyond the axes. (b) Minimum uniform shift against the absolute gap between implied and printed NPV, on square-root axes that keep small values visible. Dashed lines mark the thresholds of 2.0 and 5.0 pp (uniform shift) and of 5.0 and 10.0 pp (NPV gap).],
) <fig_dor>

== Half-Diopter Excesses

Contradictions appear in #R(D, "se_k")/#R(D, "se_n") retained refraction papers (@fig_se_ba, panel a). Of these, #R(D, "mat_se_050") exceed 0.50 D of irreconcilable excess across both cylinder signs: 8.175 D, 7.6375 D, and 0.5625 D. In total, #R(D, "mat_se_025") papers, including these #R(D, "mat_se_050"), exceed 0.25 D.

The two largest cases show why a root cause cannot be asserted without the raw author data. A plausible guess for case B2-SE-01 is an omitted minus sign on the printed sphere ($S arrow.r -S$), which lies outside the cylinder-sign check. That repair still leaves a discrepancy of 0.30 D against a rounding allowance of 0.125 D. Flipping the printed SE sign in case B2-SE-02 likewise leaves 0.15 D against an allowance of 0.0125 D.

== Misplaced Agreement Limits

Contradictions appear in #R(D, "ba_k")/#R(D, "ba_n") retained agreement papers (@fig_se_ba, panel b). Of these, #R(D, "mat_ba_k") have an observed implied ratio $k_"imp" < 1.0$ (rounded values 0.286, 0.824, and 0.971). Another signature is an off-center midpoint: #R(D, "mat_ba_asym") papers have a midpoint asymmetry above 25% of the printed half-width. In two of them, B2-BA-03 (805.8%) and B2-BA-06 (190.9%), the printed mean bias lies completely outside its own 95% LoA.

Width flags assume that ± denotes the SD of the paired differences and that the intended multiplier lies in $[1.88, 2.27]$. Midpoint flags require no multiplier assumption. In case B2-BA-04 (displayed $k_"imp" approx 0.286$, unrounded 0.2857), the printed half-width is $6.86 times$ narrower than $plus.minus 1.96 "SD"$. This pattern is consistent with reporting a 95% CI of the mean bias under an LoA heading, but it does not prove it. If confirmed, such understatements distort the device-interchangeability assessments used in clinical workflows.

#figure(
  image("figures/fig3_se_and_ba_severity.pdf", width: 100%),
  caption: [Severity of refraction and agreement contradictions, one worst row per paper. (a) Minimum irreconcilable SE excess after the rounding allowance for the #R(D, "se_k") flagged refraction papers, in bins of 0.125 D. The last bin collects the two papers above 2.0 D. Dashed lines mark the 0.25 D and 0.50 D thresholds. (b) Observed implied Bland–Altman ratio $k_"imp"$ for the seven flagged agreement papers with a finite value. Malformed tokens and rows without a printed SD are excluded. The shaded band is the admissible intended multiplier, $k in [1.88, 2.27]$. Papers inside the band are flagged for their midpoint, not their width.],
) <fig_se_ba>

== Averaged Axes

Raw parametric mean ± SD values for circular 0°–180° astigmatism axes appear in #R(D, "axis_k") articles and #R(D, "axis_rows") table rows. That is #R(D, "axis_tbl_pct")% of the #R(D, "n_eye_tbl") table-bearing primary studies (nominal 95% CI #R(D, "axis_tbl_ci")) and #R(D, "axis_all_pct")% of all #R(D, "n_eye") eligible primary studies (nominal 95% CI #R(D, "axis_all_ci")). Within the refraction-checked subset, the count is #R(D, "axis_in_se_k")/#R(D, "se_n") (#R(D, "axis_in_se_pct")%, nominal 95% CI #R(D, "axis_in_se_ci")). @fig_axis shows why such a mean can point in exactly the wrong direction.

#figure(
  image("figures/fig4_circular_axis_witness.pdf", width: 5.40in),
  caption: [Why astigmatism axes cannot be averaged arithmetically. In double-angle ($2 theta$) space, two equal-magnitude eyes at 5° and 175° point in nearly the same direction, and their exact Thibos vector mean is 0°. The naive arithmetic mean is 90°, which is an orthogonal error.],
) <fig_axis>

= Conclusion and Discussion

In this checkable open-access sample, #R(D, "any_k")/#R(D, "any_n") retained primary papers (#R(D, "any_pct")%) print table values that are mutually incompatible under exact arithmetic, and #R(D, "mat_total") meet strict materiality criteria. The result is conditional on shared same-sample denominators and, for Bland–Altman width flags, on an intended multiplier in $[1.88, 2.27]$. Such tables can pass peer review. How often this happens across the wider literature was not measured.

*A check before submission.* The solver runs locally on a standard CPU without external API calls. Ophthalmology, optometry, and medical-AI journals can therefore offer Optics Statcheck as a voluntary, non-punitive author check. Authors could find and reconcile incompatible refraction, $2 times 2$ diagnostic, and Bland–Altman tables before peer review begins. Journals can also recommend Thibos $(J_0, J_45)$ or Alpins vector summaries for astigmatism axes.

*What is established.* @table_epistemic separates what is proved, what is calibrated, what is observed, and what still needs an outside check. The Lean theorems verify properties of the stated optical, statistical, and rounding models. They do not formally verify the XML parser, the solver bindings, or individual solver verdicts.

#figure(
  table(
    columns: (auto, 2.9fr, 1.7fr),
    align: (_, row) => left + (if row == 0 { bottom } else { top }),
    table.hline(stroke: 0.9pt),
    table.header([*Epistemic layer*], [*Specific claim established here*], [*Verification basis*]),
    table.hline(stroke: 0.45pt),
    [Formally proved], [Cohort SE linearity, dual-sign rounding soundness, scale-free $2 times 2$ DOR identity, multiplier-independent Bland–Altman midpoint symmetry, width bounds for intended $k in [1.88, 2.27]$, and circular-axis orthogonal breakdown.], [Lean 4.33.1 (#R(D, "lean_theorems") theorems across all four families) and a passing FormalGen artifact (#R(D, "fg_theorems") theorems covering transposition/SE and Bland–Altman LoA, tool commit #raw(R(D, "fg_commit")), digest prefix #raw(R(D, "fg_cert_sha16"))), standard axioms only.],
    [Software-calibrated], [100% recall (#R(D, "unit_caught") unit, #R(D, "xml_caught") XML) and 0% false positives on designed controls (#R(D, "xml_fp") full-pipeline XML, 95% upper bound #R(D, "xml_fp_hi")%; #R(D, "pooled_fp") pooled, 95% upper bound #R(D, "pooled_fp_hi")%). Individual solver verdicts are trusted without Lean replay.], [Deterministic Z3 #R(D, "z3_ver") and exact rational interval arithmetic for corpus rows, plus OR-Tools CP-SAT #R(D, "ortools_ver") in integer-$N$ calibration, with a JATS XML mutation benchmark.],
    [Empirically observed], [#R(D, "any_k")/#R(D, "any_n") (#R(D, "any_pct")%) symmetrically retained primary eye papers with rounding-impossible tables; #R(D, "mat_total") meeting strict materiality criteria; parametric circular-axis reports in #R(D, "axis_k")/#R(D, "n_eye_tbl") table-bearing papers (#R(D, "axis_k")/#R(D, "n_eye") of all primary papers).], [SHA-256-pinned PMC Open Access JATS XML (December 10, 2026) and a manual XML audit of the top 18 witnesses.],
    [Requires external check], [Corpus-wide positive predictive value; the definitive root cause of each flag (typographical error, column swap, undocumented missingness, SEM notation, or LoA from Student-$t$ cohorts with $n <= 9$ or mixed-SD cohorts with $n <= 12$); and author-confirmed corrections.], [Private author courtesy notification and review of the original datasets.],
    table.hline(stroke: 0.9pt),
  ),
  caption: [Explicit separation of formally proved mathematical bounds, software calibration, empirical open-access observations, and claims that require external author confirmation. SEM: standard error of the mean.],
) <table_epistemic>

*Limitations.* Four limitations govern interpretation.

+ _Sampling._ PMC Open Access JATS XML covers open-access publications only. The refraction and diagnostic strata are fixed, relevance-ranked retrievals capped at 700 hits, followed by deterministic filtering. Observed proportions are exact for this retained set. The Wilson intervals are nominal binomial-model intervals that assume idealized simple random sampling. They are not design-based precision estimates for all published eye research.
+ _Coverage._ Only #R(D, "n_ret_union")/#R(D, "n_eye") (12.6%) of eligible primary articles have parseable, symmetrically retained tables that match our strict extraction schemas.
+ _Unstated conventions._ We symmetrically exclude cross-validation, pooled metrics, reader averaging, non-parametric LoAs, log-ratios, and repeated-measures designs. Some flags could still reflect undocumented differences in missing-data denominators across table rows, or non-standard summary conventions such as an SEM reported under ± without explicit notation. Others could come from Bland–Altman cohorts outside $k in [1.88, 2.27]$, namely Student-$t$ cohorts with $n <= 9$ or cohorts with $n <= 12$ that mix sample- and population-denominator SDs. These cases require raw author confirmation.
+ _Predictive value._ Manual XML verification covers the top 18 material witnesses rather than all #R(D, "any_k") flagged papers, so the corpus-wide positive predictive value was not estimated. The calibration bounds (#R(D, "xml_fp") full-pipeline XML controls, #R(D, "xml_fp_hi")%; #R(D, "pooled_fp") pooled controls, #R(D, "pooled_fp_hi")%) limit only the false-positive rate on designed controls under the stated interval model.

= Disclosures <sec-disclosures>

*Scope.* This is preprint v#VERSION and is not yet peer reviewed. Every corpus flag is conditional on the compared table cells sharing the same underlying sample and weighting. Bland–Altman width flags additionally assume that the intended multiplier lies in $k in [1.88, 2.27]$. An algebraic contradiction establishes that printed digits are mathematically incompatible under exact arithmetic. It does not establish research misconduct, clinical harm, or which column contains the typographical or analytical fault. The author does not hold the original patient-level datasets, so definitive root-cause confirmation requires direct author review.

*Competing interests and funding.* Christopher Hamilton, O.D. is a practicing optometrist and clinic owner. The study received no external funding, and the author has no affiliation with FormalGen.

*Privacy and ethics.* The study involved no protected health information (PHI) and no human-subjects intervention. No institutional review board (IRB) review was required for public PubMed Central Open Access JATS XML files.

*AI assistance disclosure.* Multi-model AI assistants (Google Gemini, OpenAI Codex, Anthropic Claude) assisted with software engineering, independent statistical and code auditing, and manuscript editing under full human author oversight.

#bibliography("references.bib", title: [References], style: "harvard-cite-them-right")

#counter(heading).update(0)
#set heading(numbering: "A.1", supplement: [Appendix])
#set text(size: 9.2pt)
#set par(leading: 0.50em, spacing: 0.48em)
#heading(numbering: none)[Appendix]

= Formal Verification <app-verification>

*Lean 4.33.1 soundness library.* `OpticsStatcheck` contains #R(D, "lean_theorems") theorems. Its axioms are strictly `{propext, Classical.choice, Quot.sound}`.

#[
  #set par(justify: false)
  - Spherical equivalent: `se_transpose_invariant`, `cohort_se_linear`, `se_rounding_soundness`, `se_rounding_unsat_implies_contradiction`, `se_unsigned_cyl_discrepancy`, `se_dual_sign_unsat`.
  - Astigmatism vectors: `pv_axis_pi_periodic`, `pv_norm_exact`, `axis_arithmetic_mean_orthogonal_witness`, `cohort_vector_cyl_le_scalar_mean`.
  - Diagnostic tables: `ratio_rounding_bounds`, `diagnostic_2x2_cross_identity`.
  - Bland–Altman agreement: `bland_altman_symmetry_soundness`, `bland_altman_width_soundness`.
]

*FormalGen compositional artifact.* We compile this study's specification with unmodified upstream FormalGen (Apache-2.0, tool commit #raw(R(D, "fg_commit")), clean tree). The artifact reports `status: passed` and `accepted: true`, with digest prefix #raw(R(D, "fg_cert_sha16")) and axioms strictly `{propext, Classical.choice, Quot.sound}`. Its #R(D, "fg_theorems") theorems and #R(D, "fg_decls") audited declarations link spherocylindrical transposition to spherical equivalent, and Bland–Altman LoA (intended $k in [1.88, 2.27]$) to midpoint invariance.

= Protocol and Archive

*Solvers and protocol.* Corpus rows are decided by Z3 #R(D, "z3_ver") and exact rational interval arithmetic, while OR-Tools CP-SAT #R(D, "ortools_ver") contributes to the integer-$N$ solver and calibration cases. Their verdicts are trusted, not replayed inside Lean. The protocol file has SHA-256 prefix #raw(R(D, "protocol_sha")).

*Retrieval.* The corpus was retrieved on December 10, 2026 through NCBI E-utilities with `db=pmc`, `"open access"[Filter]`, `2015:2026[DP]`, and the NCBI default relevance sort, capped at 700 records per stratum. The strata returned 700/2,097 refraction, 700/775 diagnostic, and 683/683 agreement records, for #R(D, "n_fetched") unique articles after removing 14 duplicates.

*Archive.* The open-source code, Lean proofs, calibration suites, and pseudonymized results are available on GitHub (#link("https://github.com/hamiltoneyeinc/optics-statcheck")) and Zenodo. The v#VERSION DOI is #doi_link(ZENODO_DOI), the concept DOI is #doi_link(CONCEPT_DOI), and the historical v1.0.0 DOI is #doi_link(V1_0_0_DOI). Version #VERSION revises the exposition and figures. It leaves the v1.0.0 audit data, calibration benchmarks, and proofs unchanged. Raw XML witnesses are held privately for confidential review and author courtesy notification.

*Reproduction.* Run the following commands from the repository root (the pinned `--creation-timestamp` reproduces the advertised PDF SHA-256; run `cd lean && lake build` to replay the Lean 4.33.1 proofs; if re-running `src/finalize_b2_pipeline.py` against a local XML corpus, run `src/make_figures.py` afterward to regenerate the v1.1.0 vector PDFs and matching PNGs).

```bash
bash verify_b2.sh
python3 src/make_figures.py
typst compile --creation-timestamp 1797379200 paper/paper.typ paper/paper.pdf
```
