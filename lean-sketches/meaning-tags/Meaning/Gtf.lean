
/-! # Sketch: what a GTF row means (dependent table, restriction, projection) -/
namespace Meaning.Gtf

inductive Release | v19 | v38

section
-- Per release: its transcript IDs, gene IDs, and exons (abstract; Lean never sees them).
variable (TxId GeneId : Release → Type) (Exon : Release → Type)

/-- The key of a GTF row: one of three kinds of feature (a disjoint union). -/
inductive Feature (r : Release) where
  | gene (g : GeneId r)
  | transcript (t : TxId r)
  | exon (t : TxId r) (e : Exon r)

/-- The attributes a row carries DEPEND on which kind of feature it is. -/
def Attrs (r : Release) : Feature TxId GeneId Exon r → Type
  | .gene _ => Unit
  | .transcript _ => GeneId r              -- a transcript row names its gene
  | .exon _ _ => GeneId r × Nat            -- gene and exon number

/-- A table whose value type may depend on the key, tagged by its meaning. -/
structure DTable (K : Type) (V : K → Type) (den : (k : K) → V k) where
  ref : String

/-- Filter to `feature == "transcript"`: restrict the key to one case.
After this the value type no longer varies from row to row. -/
def onlyTranscripts {r : Release}
    {den : (f : Feature TxId GeneId Exon r) → Attrs TxId GeneId Exon r f}
    (t : DTable (Feature TxId GeneId Exon r) (Attrs TxId GeneId Exon r) den) :
    DTable (TxId r) (fun _ => GeneId r) (fun tx => den (.transcript tx)) :=
  ⟨t.ref⟩

-- What release `r` itself asserts about each feature. The GTF file is the
-- authoritative record of this, so the loaded table's meaning is `annot r`.
variable (annot : (r : Release) → (f : Feature TxId GeneId Exon r) → Attrs TxId GeneId Exon r f)

/-- The tx-to-gene map of release `r`, DEFINED from the annotation. -/
def geneOf (r : Release) : TxId r → GeneId r := fun tx => annot r (.transcript tx)

/-- Deriving tx2gene from the GTF gives a table whose meaning is `geneOf r`,
with the release inherited from the file. No hand labeling, no proof needed. -/
example {r : Release}
    (gtf : DTable (Feature TxId GeneId Exon r) (Attrs TxId GeneId Exon r) (annot r)) :
    DTable (TxId r) (fun _ => GeneId r) (geneOf TxId GeneId Exon annot r) :=
  onlyTranscripts TxId GeneId Exon gtf

end
end Meaning.Gtf
