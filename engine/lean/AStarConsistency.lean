/-
  M6 — Lean 4 formalization of T2 (A* heuristic consistency => admissibility).
  No `sorry`, no custom `axiom`. Checked with `lean engine/lean/AStarConsistency.lean`.
-/

namespace HolaRoute.AStar

/-- A finite directed edge step in a path with non-negative integer weight. -/
structure PathStep (V : Type) where
  src : V
  dst : V
  weight : Nat

/-- Total weight of a sequence of edges. -/
def pathCost {V : Type} : List (PathStep V) → Nat
  | [] => 0
  | s :: rest => s.weight + pathCost rest

/-- Structural validity of a path from `start` to `goal`. -/
def ValidPath {V : Type} : List (PathStep V) → V → V → Prop
  | [], start, goal => start = goal
  | s :: rest, start, goal => s.src = start ∧ ValidPath rest s.dst goal

/-- Heuristic consistency (triangle inequality): h(u) <= w(u, v) + h(v). -/
def Consistent {V : Type} (h : V → Nat) (edges : List (PathStep V)) : Prop :=
  ∀ s ∈ edges, h s.src ≤ s.weight + h s.dst

/-- Theorem T2 (part 1): consistent heuristic with h(goal) = 0 is admissible
    along every valid path from `start` to `goal`: h(start) <= pathCost(p). -/
theorem consistent_implies_admissible {V : Type} (h : V → Nat) (goal : V)
    (h_goal : h goal = 0) :
    ∀ (p : List (PathStep V)) (start : V),
      ValidPath p start goal →
      Consistent h p →
      h start ≤ pathCost p
  | [], start, hv, _ => by
      subst hv
      simp [pathCost, h_goal]
  | s :: rest, start, hv, hc => by
      rcases hv with ⟨hsrc, hrest⟩
      have hs : h s.src ≤ s.weight + h s.dst := hc s (List.mem_cons_self ..)
      have hc_rest : Consistent h rest := fun e he => hc e (List.mem_cons_of_mem _ he)
      have ih : h s.dst ≤ pathCost rest :=
        consistent_implies_admissible h goal h_goal rest s.dst hrest hc_rest
      rw [← hsrc]
      simpa [pathCost, Nat.add_assoc] using Nat.le_trans hs (Nat.add_le_add_left ih s.weight)

/-- Theorem T2 (part 2): for any consistent edge, the A* reduced cost
    w(u, v) + h(v) - h(u) satisfies h(u) <= w(u, v) + h(v), so Dijkstra
    on reduced weights has strictly non-negative edge costs. -/
theorem reduced_cost_nonneg {V : Type} (h : V → Nat) (s : PathStep V)
    (hs : h s.src ≤ s.weight + h s.dst) :
    (s.weight + h s.dst) - h s.src + h s.src = s.weight + h s.dst :=
  Nat.sub_add_cancel hs

end HolaRoute.AStar
