import TagUse
import Study_tx2gene_demo_Proof
open Lean Meta Elab Command

def moduleOf (env : Environment) (n : Name) : Option Name :=
  (env.getModuleIdxFor? n).map fun i => env.header.moduleNames[i.toNat]!

/-- Tagged theorems reachable from `n`, descending only through the study's
own modules and Epiform's, and stopping at a tagged theorem. -/
partial def taggedUsed (env : Environment) (tags : NameSet) (n : Name)
    (seen : NameSet) (acc : NameSet) : NameSet × NameSet := Id.run do
  let mut seen := seen
  let mut acc := acc
  let some info := env.find? n | return (seen, acc)
  let consts := match info.value? (allowOpaque := true) with
    | some v => v.getUsedConstants
    | none => #[]
  for c in consts do
    if seen.contains c then continue
    seen := seen.insert c
    if tags.contains c then
      acc := acc.insert c
    else
      let descend := match moduleOf env c with
        | some m => m.getRoot == `Epiform || (`Study_tx2gene_demo).isPrefixOf m || m.toString.startsWith "Study_"
        | none => true
      if descend then
        let (s, a) := taggedUsed env tags c seen acc
        seen := s; acc := a
  return (seen, acc)

run_cmd liftTermElabM do
  let env ← getEnv
  let meaning ← labelled `meaning_theorem
  let wrong ← labelled `known_wrong
  let tags : NameSet := (meaning ++ wrong).foldl (·.insert ·) {}
  let proofMod := `Study_tx2gene_demo_Proof
  let some idx := env.getModuleIdx? proofMod | throwError "no module"
  for n in env.header.moduleData[idx.toNat]!.constNames do
    let some info := env.find? n | continue
    unless info matches .thmInfo _ do continue
    if n.isInternal then continue
    let (kind, cond) ← forallTelescope info.type fun _ body => do
      let body ← whnfR body
      let fn := body.getAppFn
      if fn.isConstOf `Epiform.Characterizes then
        let c := body.getAppArgs.back!
        return ("contingent", some (toString (← ppExpr c)))
      else if fn.isConstOf `Epiform.Falsifies then return ("falsified", none)
      else if fn.isConstOf `Epiform.Agrees then return ("certified-shape", none)
      else return ("other", none)
    let goal? := (info.type.getForallBody.getAppFn.constName?)
    let (_, used) := taggedUsed env tags n {} {}
    let axioms ← Lean.collectAxioms n
    logInfo m!"{Json.mkObj [("theorem", toJson n), ("statement_head", toJson goal?), ("kind", kind), ("condition", toJson cond),
      ("meaning_theorems", toJson (used.toList.filter meaning.contains)),
      ("known_wrong", toJson (used.toList.filter wrong.contains)),
      ("axioms", toJson axioms)]}"
