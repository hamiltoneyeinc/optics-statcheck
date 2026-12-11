import Mathlib.Algebra.BigOperators.Group.Finset.Basic
import Mathlib.Data.Real.Basic
import Mathlib.Tactic

namespace OpticsStatcheck

noncomputable def se (S C : ℝ) : ℝ := S + C / 2

theorem se_transpose_invariant (S C : ℝ) : se (S + C) (-C) = se S C := by
  unfold se; ring

theorem cohort_se_linear {ι : Type*} (s : Finset ι) (S C : ι → ℝ) (hn : (s.card : ℝ) ≠ 0) :
    (∑ i ∈ s, se (S i) (C i)) / (s.card : ℝ) =
      (∑ i ∈ s, S i) / (s.card : ℝ) + ((∑ i ∈ s, C i) / (s.card : ℝ)) / 2 := by
  unfold se
  rw [Finset.sum_add_distrib, ← Finset.sum_div]
  field_simp [hn]

theorem se_rounding_soundness (S C SE S_hat C_hat SE_hat eS eC eSE : ℝ)
    (h_exact : SE = se S C)
    (hS : |S - S_hat| ≤ eS)
    (hC : |C - C_hat| ≤ eC)
    (hSE : |SE - SE_hat| ≤ eSE) :
    |SE_hat - se S_hat C_hat| ≤ eSE + eS + eC / 2 := by
  unfold se at h_exact ⊢
  obtain ⟨hS1, hS2⟩ := abs_le.mp hS
  obtain ⟨hC1, hC2⟩ := abs_le.mp hC
  obtain ⟨hSE1, hSE2⟩ := abs_le.mp hSE
  rw [abs_le]
  constructor <;> linarith

theorem se_rounding_unsat_implies_contradiction (S_hat C_hat SE_hat eS eC eSE : ℝ)
    (h_viol : eSE + eS + eC / 2 < |SE_hat - se S_hat C_hat|) :
    ¬ ∃ S C SE : ℝ, SE = se S C ∧ |S - S_hat| ≤ eS ∧ |C - C_hat| ≤ eC ∧ |SE - SE_hat| ≤ eSE := by
  rintro ⟨S, C, SE, h_eq, hS, hC, hSE⟩
  have h := se_rounding_soundness S C SE S_hat C_hat SE_hat eS eC eSE h_eq hS hC hSE
  linarith

theorem se_unsigned_cyl_discrepancy (S C : ℝ) :
    se S (-C) - se S C = -C := by
  unfold se; ring

theorem se_dual_sign_unsat (S_hat C_hat SE_hat eS eC eSE : ℝ)
    (h_plus : eSE + eS + eC / 2 < |SE_hat - se S_hat C_hat|)
    (h_minus : eSE + eS + eC / 2 < |SE_hat - se S_hat (-C_hat)|) :
    (¬ ∃ S C SE : ℝ, SE = se S C ∧ |S - S_hat| ≤ eS ∧ |C - C_hat| ≤ eC ∧ |SE - SE_hat| ≤ eSE) ∧
    (¬ ∃ S C SE : ℝ, SE = se S (-C) ∧ |S - S_hat| ≤ eS ∧ |C - C_hat| ≤ eC ∧ |SE - SE_hat| ≤ eSE) := by
  refine ⟨se_rounding_unsat_implies_contradiction S_hat C_hat SE_hat eS eC eSE h_plus, ?_⟩
  rintro ⟨S, C, SE, h_eq, hS, hC, hSE⟩
  have hC' : |(-C) - (-C_hat)| ≤ eC := by
    rw [show -C - -C_hat = -(C - C_hat) by ring, abs_neg]
    exact hC
  have h := se_rounding_soundness S (-C) SE S_hat (-C_hat) SE_hat eS eC eSE h_eq hS hC' hSE
  linarith

end OpticsStatcheck
