# Reading guide: Lean core, first version

For Jane's review of `lean/Epiform/`. About 600 lines of Lean across eight files, roughly half of them comments. Everything compiles with no `sorry`, and the theorems depend only on Lean's three standard axioms (`propext`, `Classical.choice`, `Quot.sound`).

## At a glance

- A table's **type** says four things: what identifies a row (`K`), what a row holds (`V`), which rows exist (`dom`), and what each value stands for (`den`).
- A table holds **no data**. It is an empty record. Only its type matters.
- Each **operation** is a function whose return type states the new `K`, `V`, `dom` and `den`. Lean computes that type. Nobody proves anything per step.
- **One proof at the end** says the computed meaning agrees with the claimed one on every row the table has.
- What is skippable on a first read: `Sums.lean` (bookkeeping), and the proof bodies everywhere. Read the *statements*.

## Layers (added Dec 17, after review)

Files are arranged so that each layer may import only the ones above it.

| Layer | Directory | Holds | May import |
|---|---|---|---|
| Core | `Core/` | Tables, verdicts, sum bookkeeping. No science. | Mathlib only |
| Quantity | `Quantity/` | Domain-free quantities and their theorems (relative abundance). | Core |
| Domain | `Domain/` | A field's names for those quantities (RNA: TPM). | Core, Quantity |
| Source | `Source/` | One database's ID systems and files (GENCODE). | Core, Quantity, Domain |
| Demo | `Demo/` | Hand-written example study. | Everything |

The sum theorem and the mean theorem are proved once, in `Quantity/Abundance`, for *entities matched to references* grouped by any map. `Domain/Rna/Tpm.lean` restates them with entities read as RNA molecules, references as transcripts, and groups as genes. The entity/reference split follows Reactome's distinction between a physical entity and the reference entity it is matched to.

## Suggested reading order

| Order | File | What to check |
|---|---|---|
| 1 | `Demo/Tx2Gene.lean` | Start here. Does each pipeline read like the analysis it stands for? |
| 2 | `Core/Table.lean` | **The most important file.** Does each operation's stated result match what the dataframe operation does? |
| 3 | `Core/Verdict.lean` | Are these the three verdicts you meant in M9? |
| 4 | `Quantity/Abundance/Basic.lean` | Is `abundance` your formula with the biology removed? Is the `SampledEntities` assumption acceptable? |
| 5 | `Domain/Rna/Tpm.lean` | Do `txTPM` and `geneTPM` say what you mean by TPM? |
| 6 | `Source/Gencode/Gtf.lean` | Is this your picture of a GTF? |
| 7 | `Quantity/Abundance/KnownWrong.lean` | Is the mean theorem stated the way a report should cite it? |
| 8 | `Core/Sums.lean` | Skippable. Re-indexing lemmas. |

## Lean ideas you will meet

**Phantom parameters.** In `structure Table (K V : Type) (dom : K → Prop) (den : K → V)`, the structure has no fields at all. `dom` and `den` appear only in the type. Two tables with different `den` are values of different types, so one cannot be passed where the other is expected. That is the whole mechanism.

**Private constructor.** `private mk ::` means code outside `Table.lean` cannot create a table from nothing. A table can only be *assumed* (a function parameter, such as `quant : TxQuant W`) or *derived* through the operations. Assumed tables are the load guarantees, and they are visible in every signature.

**Types that depend on values.** `G.TxId 38` and `G.TxId 19` are different types because `38` and `19` are different numbers. `Attrs f` is a type that depends on which kind of GTF row `f` is. `DTable` is a table whose value type depends on the key.

**Structures as bundles of assumptions.** `G : Gencode` bundles "whatever GENCODE's IDs and annotations are". `W : RnaMolecules Sample Tx` bundles "whatever RNA molecules are in the samples" (it is `SampledEntities` under its RNA name). Every theorem is proved for all `G` and all `W`, so nothing depends on their contents.

**Set notation.** `{k | P k}` is the set of `k` satisfying `P`. `∑ᶠ k ∈ s, f k` is the sum of `f` over the set `s`. `Set.ncard s` is the number of elements. By Mathlib's convention both are zero for infinite sets; the theorems assume finitely many transcripts, where that convention never applies.

**Reading a proof term.** `rintro ⟨s, γ⟩ -` means "take an arbitrary key, call its parts `s` and `γ`, and discard the hypothesis that it is in the domain". `exact T args` means "theorem `T`, applied to these arguments, is exactly the goal".

## Choices I made that you have not decided

Each is something I chose in order to get to compiling code. Each is yours to overrule.

1. **"Which rows exist" is part of the type** (`dom`). This is how I encoded your decision that a filter restricts the function's domain. A filter leaves `den` alone and shrinks `dom`.
2. **Certified means agreement on the rows that exist**, not equality of two functions. M3 in the spec says "computed meaning = goal meaning". With domains, the statement proved is `Agrees dom computed goal`. I did not change the spec. If you accept this, M3's wording needs an amendment.
3. **A certificate could be empty.** If a filter removed every row, `Agrees` holds trivially. The domain is in the certified table's type, so it can be reported, but nothing forces it to be non-empty.
4. **Two joins** (updated Dec 18). `lookupJoin` is an inner join. `leftJoin` is a left join that is accepted only where every key of the left table is known to be found in the right one; Lean tries to establish that automatically at the join and stops there if it cannot. `leftJoinRaw_covered` proves that a covered left join is the inner join. A left join that really leaves empty values is not modelled.
5. **Gene TPM is defined through the gene map.** `geneTPM g (s, γ)` counts molecules whose transcript `g` sends to `γ`. So "gene" means "what this release's annotation says".
6. **Every molecule is a copy of exactly one transcript of the release.** That is what `referenceOf` asserts. Molecules that match no annotated transcript are outside `Entity`. This follows TPM as computed in practice, but it is an assumption about the world.
7. **A quantification table has a row for every (sample, transcript) pair.** That is `TxQuant`'s `dom`.
8. **A GTF has three kinds of row.** Real files also have CDS, UTR, start and stop codon rows, per the phase 0 findings.
9. **Contingent, for the mean, is a characterization.** `a2_contingent` proves the output is right *exactly where* the gene has one transcript or zero TPM. A separate toy world shows the condition can fail. Nothing proves it fails in a given dataset, because that would need the data.
10. **The table no longer carries a reference string.** It did nothing in the sketches.
11. **Releases are numbers.** `Release := ℕ`.

## Three results worth seeing for yourself

- `Demo/Tx2Gene.lean`, A5: a filter on a property of the gene, placed before the sum, is still certified. The proof uses the fact that such a filter cannot remove part of a gene. A filter on a property of the transcript would leave `hP` unprovable, which is the A6 case.
- `Demo/Tx2Gene.lean`, A3: the expected error message is written into the file. The build fails if Lean's message stops naming both `G.TxId 19` and `G.TxId 38`.
- Run `#check @Epiform.Demo.a1` to see the meaning Lean computed for the good pipeline before any proof.

## Building

```
cd lean
lake exe cache get
lake build
```

## What I could not verify

- That the operations mean what Polars does (inner versus left join, nulls, duplicate keys, grouping on nulls). Nothing here was tested against Polars.
- That a generator can produce files of the shape in `Demo/Tx2Gene.lean`. That file was written by hand.
- That a cheaper model can write proofs like `a1_goal`. Each is two or three lines, but I wrote them.
- That "not provable" cases (A4, A6) are really not provable. Lean can show a proof exists, not that none does.
- Whether the A3 error text survives a Lean version change. It is pinned to this toolchain.
- The build on your machine. It compiled here on Lean 4.37.0-rc2.
