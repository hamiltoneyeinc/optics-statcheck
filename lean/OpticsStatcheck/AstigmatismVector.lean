import Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic
import Mathlib.Algebra.BigOperators.Group.Finset.Basic
import Mathlib.Tactic

namespace OpticsStatcheck

noncomputable def J0 (C α : ℝ) : ℝ := -(C / 2) * Real.cos (2 * α)
noncomputable def J45 (C α : ℝ) : ℝ := -(C / 2) * Real.sin (2 * α)

theorem pv_axis_pi_periodic (C α : ℝ) :
    J0 C (α + Real.pi) = J0 C α ∧ J45 C (α + Real.pi) = J45 C α := by
  unfold J0 J45
  rw [show 2 * (α + Real.pi) = 2 * α + 2 * Real.pi by ring,
      Real.cos_add_two_pi, Real.sin_add_two_pi]
  exact ⟨rfl, rfl⟩

theorem pv_norm_exact (C α : ℝ) : 4 * (J0 C α ^ 2 + J45 C α ^ 2) = C ^ 2 := by
  unfold J0 J45
  have h := Real.sin_sq_add_cos_sq (2 * α)
  nlinarith

/-- Witness proving naive arithmetic mean of axes 5° (π/36) and 175° (35π/36) yields 90° (π/2),
which is exactly orthogonal to the true Thibos power-vector mean orientation (J45 = 0, J0 opposite sign). -/
theorem axis_arithmetic_mean_orthogonal_witness (C : ℝ) :
    let α1 : ℝ := Real.pi / 36
    let α2 : ℝ := 35 * Real.pi / 36
    let α_arith : ℝ := (α1 + α2) / 2
    α_arith = Real.pi / 2 ∧
    (J45 C α1 + J45 C α2) / 2 = 0 ∧
    (J0 C α1 + J0 C α2) / 2 = -(C / 2) * Real.cos (Real.pi / 18) ∧
    J0 C α_arith = C / 2 := by
  dsimp only
  have h1 : (Real.pi / 36 + 35 * Real.pi / 36) / 2 = Real.pi / 2 := by ring
  have hsin : Real.sin (2 * (35 * Real.pi / 36)) = -Real.sin (2 * (Real.pi / 36)) := by
    rw [show 2 * (35 * Real.pi / 36) = 2 * Real.pi - 2 * (Real.pi / 36) by ring,
        Real.sin_two_pi_sub]
  have hcos : Real.cos (2 * (35 * Real.pi / 36)) = Real.cos (2 * (Real.pi / 36)) := by
    rw [show 2 * (35 * Real.pi / 36) = 2 * Real.pi - 2 * (Real.pi / 36) by ring,
        Real.cos_two_pi_sub]
  refine ⟨h1, ?_, ?_, ?_⟩
  · unfold J45; rw [hsin]; ring
  · unfold J0; rw [hcos, show 2 * (Real.pi / 36) = Real.pi / 18 by ring]; ring
  · unfold J0; rw [h1, show 2 * (Real.pi / 2) = Real.pi by ring, Real.cos_pi]; ring

/-- Cauchy-Schwarz vector-vs-scalar cylinder bound: for any cohort, the magnitude of the mean
Thibos vector 2*sqrt(mean_J0^2 + mean_J45^2) never exceeds the mean scalar cylinder magnitude. -/
theorem cohort_vector_cyl_le_scalar_mean {ι : Type*} (s : Finset ι) (C α : ι → ℝ) :
    4 * ((∑ i ∈ s, J0 (C i) (α i)) ^ 2 + (∑ i ∈ s, J45 (C i) (α i)) ^ 2) ≤
      (∑ i ∈ s, |C i|) ^ 2 := by
  have hterm : ∀ i j : ι,
      4 * (J0 (C i) (α i) * J0 (C j) (α j) + J45 (C i) (α i) * J45 (C j) (α j)) ≤ |C i| * |C j| := by
    intro i j
    unfold J0 J45
    have hcos_le : Real.cos (2 * α i - 2 * α j) ≤ 1 := Real.cos_le_one _
    have hcos_ge : -1 ≤ Real.cos (2 * α i - 2 * α j) := Real.neg_one_le_cos _
    have hsub : Real.cos (2 * α i) * Real.cos (2 * α j) + Real.sin (2 * α i) * Real.sin (2 * α j) =
        Real.cos (2 * α i - 2 * α j) := (Real.cos_sub (2 * α i) (2 * α j)).symm
    have hval : 4 * ((-(C i / 2) * Real.cos (2 * α i)) * (-(C j / 2) * Real.cos (2 * α j)) +
        (-(C i / 2) * Real.sin (2 * α i)) * (-(C j / 2) * Real.sin (2 * α j))) =
        C i * C j * Real.cos (2 * α i - 2 * α j) := by
      rw [← hsub]; ring
    rw [hval]
    have habs : |C i * C j * Real.cos (2 * α i - 2 * α j)| ≤ |C i| * |C j| := by
      rw [abs_mul, abs_mul]
      have h1 : |Real.cos (2 * α i - 2 * α j)| ≤ 1 := abs_le.mpr ⟨hcos_ge, hcos_le⟩
      exact mul_le_of_le_one_right (mul_nonneg (abs_nonneg (C i)) (abs_nonneg (C j))) h1
    exact le_trans (le_abs_self _) habs
  have h1 : (∑ i ∈ s, J0 (C i) (α i)) ^ 2 + (∑ i ∈ s, J45 (C i) (α i)) ^ 2 =
      ∑ i ∈ s, ∑ j ∈ s, (J0 (C i) (α i) * J0 (C j) (α j) + J45 (C i) (α i) * J45 (C j) (α j)) := by
    rw [sq, sq, Finset.sum_mul_sum, Finset.sum_mul_sum, ← Finset.sum_add_distrib]
    congr 1; ext i; rw [← Finset.sum_add_distrib]
  have h2 : (∑ i ∈ s, |C i|) ^ 2 = ∑ i ∈ s, ∑ j ∈ s, |C i| * |C j| := by
    rw [sq, Finset.sum_mul_sum]
  rw [h1, h2, Finset.mul_sum]
  apply Finset.sum_le_sum
  intro i _
  rw [Finset.mul_sum]
  apply Finset.sum_le_sum
  intro j _
  exact hterm i j

end OpticsStatcheck
