import Epiform.Core.Table
import Epiform.Core.Tags

/-!
# GENCODE annotation files

A GTF file's rows are of several kinds (gene, transcript, exon), and what a
row carries depends on its kind. So the key is an inductive type and the value
type depends on the key.

Releases are told apart by the *types* of their IDs: `G.TxId 38` and
`G.TxId 19` are different types, so a table keyed by one cannot be joined to a
table keyed by the other.
-/

namespace Epiform

noncomputable section

/-- A GENCODE release number, e.g. `19` or `38`. -/
abbrev Release := ℕ

/-- The key of a GTF row: which feature the row describes. -/
inductive Feature (T G E : Type) where
  /-- A gene row. -/
  | gene (g : G)
  /-- A transcript row. -/
  | transcript (t : T)
  /-- An exon row of a transcript. -/
  | exon (t : T) (e : E)

/-- What a GTF row carries, depending on its kind. A transcript row carries
the ID of its gene. -/
def Attrs {T G E : Type} : Feature T G E → Type
  | .gene _ => Unit
  | .transcript _ => G
  | .exon _ _ => G × ℕ

/-- What we take as given about GENCODE: for each release, its ID types and
what the release says about each feature. Everything is proved for an
arbitrary `G : Gencode`, so nothing here depends on the actual contents. -/
structure Gencode where
  /-- Transcript IDs of a release. -/
  TxId : Release → Type
  /-- Gene IDs of a release. -/
  GeneId : Release → Type
  /-- Exon IDs of a release. -/
  ExonId : Release → Type
  /-- A release has finitely many transcripts. -/
  [finTx : ∀ r, Fintype (TxId r)]
  /-- What release `r` states about each feature. -/
  annot : ∀ r, (f : Feature (TxId r) (GeneId r) (ExonId r)) → Attrs f

attribute [instance] Gencode.finTx

attribute [words "transcript of GENCODE release {r}" "_ r"] Gencode.TxId
attribute [words "gene of GENCODE release {r}" "_ r"] Gencode.GeneId

namespace Gencode

variable (G : Gencode)

/-- The transcript-to-gene map of release `r`, *defined from* the annotation. -/
@[words "gene of transcript {t} in GENCODE release {r}" "_ r t"]
def geneOf (r : Release) : G.TxId r → G.GeneId r :=
  fun t => G.annot r (.transcript t)

/-- **Load guarantee for a GTF file of release `r`.** It has a row for every
feature of the release, and its values are what the release states. -/
abbrev Gtf (r : Release) : Type :=
  DTable (Feature (G.TxId r) (G.GeneId r) (G.ExonId r)) Attrs (fun _ => True) (G.annot r)

variable {G}

/-- **Keep the transcript rows**, keyed by transcript ID, with the gene ID as
the value. This is the transcript-to-gene table. Its release comes from the
GTF it was derived from. -/
def Gtf.transcripts {r : Release} (gtf : G.Gtf r) :
    Table (G.TxId r) (G.GeneId r) (fun _ => True) (G.geneOf r) :=
  (gtf.reindex Feature.transcript (fun _ _ h => Feature.transcript.inj h)).toTable

end Gencode

end

end Epiform
