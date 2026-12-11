import Mathlib.Data.Real.Basic
import Mathlib.Tactic

namespace OpticsStatcheck

/-- Exact integer-linear rounding soundness for any published proportion p_hat ≈ a / b.
Validates the linear constraints used by our Z3/CP-SAT GRIM-2x2 solver. -/
theorem ratio_rounding_bounds (a b : ℕ) (p_hat eps : ℝ) (hb : 0 < b)
    (h : |(a : ℝ) / (b : ℝ) - p_hat| ≤ eps) :
    (p_hat - eps) * (b : ℝ) ≤ (a : ℝ) ∧ (a : ℝ) ≤ (p_hat + eps) * (b : ℝ) := by
  have hb_pos : (0 : ℝ) < (b : ℝ) := Nat.cast_pos.mpr hb
  obtain ⟨h1, h2⟩ := abs_le.mp h
  constructor
  · have h3 : p_hat - eps ≤ (a : ℝ) / (b : ℝ) := by linarith
    exact (le_div_iff₀ hb_pos).mp h3
  · have h4 : (a : ℝ) / (b : ℝ) ≤ p_hat + eps := by linarith
    exact (div_le_iff₀ hb_pos).mp h4

/-- Exact algebraic consistency of a 2x2 diagnostic contingency table:
cross-product identity tying Sensitivity, Specificity, PPV, and NPV independently of prevalence. -/
theorem diagnostic_2x2_cross_identity (tp fn fp tn : ℝ)
    (h_pos : tp + fn ≠ 0) (h_neg : tn + fp ≠ 0)
    (h_pp : tp + fp ≠ 0) (h_np : tn + fn ≠ 0) :
    let sens := tp / (tp + fn)
    let spec := tn / (tn + fp)
    let ppv  := tp / (tp + fp)
    let npv  := tn / (tn + fn)
    sens * spec * (1 - ppv) * (1 - npv) = (1 - sens) * (1 - spec) * ppv * npv := by
  dsimp only
  field_simp [h_pos, h_neg, h_pp, h_np]
  ring

/-- Bland-Altman symmetry soundness: regardless of whether k = 1.96, 2.0, or Student t,
the midpoint of exact 95% Limits of Agreement equals the mean bias. -/
theorem bland_altman_symmetry_soundness (mu sigma k mu_hat lo_hat hi_hat e_mu e_lo e_hi : ℝ)
    (h_mu : |mu - mu_hat| ≤ e_mu)
    (h_lo : |(mu - k * sigma) - lo_hat| ≤ e_lo)
    (h_hi : |(mu + k * sigma) - hi_hat| ≤ e_hi) :
    |(hi_hat + lo_hat) / 2 - mu_hat| ≤ e_mu + (e_hi + e_lo) / 2 := by
  obtain ⟨hm1, hm2⟩ := abs_le.mp h_mu
  obtain ⟨hl1, hl2⟩ := abs_le.mp h_lo
  obtain ⟨hh1, hh2⟩ := abs_le.mp h_hi
  rw [abs_le]
  constructor <;> linarith

/-- Bland-Altman width soundness across any admissible multiplier range k ∈ [k_min, k_max]. -/
theorem bland_altman_width_soundness
    (mu sigma k k_min k_max sigma_hat lo_hat hi_hat e_sigma e_lo e_hi : ℝ)
    (hsig_nonneg : 0 ≤ sigma)
    (hk_lo : k_min ≤ k) (hk_hi : k ≤ k_max)
    (hk_min_nn : 0 ≤ k_min) (hk_max_nn : 0 ≤ k_max)
    (h_sig : |sigma - sigma_hat| ≤ e_sigma)
    (h_lo : |(mu - k * sigma) - lo_hat| ≤ e_lo)
    (h_hi : |(mu + k * sigma) - hi_hat| ≤ e_hi) :
    k_min * (sigma_hat - e_sigma) - (e_hi + e_lo) / 2 ≤ (hi_hat - lo_hat) / 2 ∧
    (hi_hat - lo_hat) / 2 ≤ k_max * (sigma_hat + e_sigma) + (e_hi + e_lo) / 2 := by
  obtain ⟨hs1, hs2⟩ := abs_le.mp h_sig
  obtain ⟨hl1, hl2⟩ := abs_le.mp h_lo
  obtain ⟨hh1, hh2⟩ := abs_le.mp h_hi
  have hks_lo : k_min * sigma ≤ k * sigma := mul_le_mul_of_nonneg_right hk_lo hsig_nonneg
  have hks_hi : k * sigma ≤ k_max * sigma := mul_le_mul_of_nonneg_right hk_hi hsig_nonneg
  have hks_lo2 : k_min * (sigma_hat - e_sigma) ≤ k_min * sigma :=
    mul_le_mul_of_nonneg_left (by linarith) hk_min_nn
  have hks_hi2 : k_max * sigma ≤ k_max * (sigma_hat + e_sigma) :=
    mul_le_mul_of_nonneg_left (by linarith) hk_max_nn
  constructor <;> linarith

end OpticsStatcheck
