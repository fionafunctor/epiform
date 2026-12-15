# Prior-art check: the Lean / formal side of Epiform

*December 10, 2026. Time-boxed (about two hours) for the toy-prototype spec's open question (`docs/specs/2026-12-10-toy-prototype.md`). Python-library prior art is in vision §9 and was not redone. Each item says whether I **read** a primary source (paper, repo page, spec) or am going **from memory**. "Read" here often means an abstract, a README or a fetched summary of the paper, not the whole paper: see the last section.*

## Short answer for the spec

Nothing found blocks the prototype, and nothing found does the whole Epiform path (a run record turned into a generated Lean file, with typed ID joins and a leakage property checked there). But the **leakage-by-dependency part is not new**. Two research lines already detect train/test leakage in notebooks statically, at scale, and one of them proves its analysis sound against a semantic, non-interference-style property. The pitch and the vision doc should cite them and say how Epiform differs. The differences I can support from what I read are listed per item below; whether they are enough to matter is a question for Jane, not a conclusion here.

## 1. Leakage as information flow

**Yang, Brower-Sinning, Lewis, Kästner, "Data Leakage in Notebooks: Static Detection and Better Processes", ASE 2022** (read: paper PDF summary, repo README).
- Static data-flow analysis in Datalog (Soufflé), on top of a pointer analysis and pyright type inference. Code is SSA-converted first. pandas / numpy / sklearn APIs are labeled **by hand** as map, reduce or duplicate edges.
- Detects overlap leakage, multi-test leakage and preprocessing leakage. Reports leakage in 29.6% of about 107,600 GitHub notebooks; precision 97.6%, recall 67.8% on a 94-notebook sample.
- Out of scope by their own statement: label leakage, **group-dependent split leakage** (time series, patients), anything through files or meta-programming.
- MIT-licensed repo: https://github.com/malusamayo/leakage-analysis
- Closeness: this is very close to the Dec 3 Python sketch and to "R as reachability over per-operation rules". Their map/reduce/duplicate edge labels play the role of Epiform's narrowing rules vs. the catch-all.

**Drobnjaković, Subotić, Urban, "Abstract interpretation-based data leakage static analysis"** (TASE 2024; arXiv 2211.16073) and the extended journal version **Urban, Subotić, Drobnjaković, "Static Analysis by Abstract Interpretation Against Data Leakage in Machine Learning"** (preprint submitted to *Science of Computer Programming*, May 2025) (read: abstract and a fetched summary of the SCP preprint).
- States absence of leakage as a **semantic property**, described as a relaxed non-interference: for every input row r, changing r cannot change *both* the training-side and the test-side data. Lemma 1 turns this into a checkable form: no input row feeds both a training variable and a test variable. This is the same move as vision §6.2's R (reachability) standing in for non-interference.
- The analysis is derived from a collecting semantics by abstract interpretation and **proved sound on paper** (no proof assistant mentioned). Row-level: column labels paired with row intervals. Implemented in NBLyzer (Microsoft); 2,111 Kaggle notebooks, about 93% precision.
- `aggregate` and `normalize` are modeled as "tainting": a mean before the split taints everything downstream. There is **no value tracking**, so an algebraic cancellation (vision §6.5 candidate 1) would be flagged by their analysis. My reading, not checked against their equations: their *semantic* property would count candidate 1's good twin as leak-free, so it would be a false alarm of the abstraction, not of the property.
- Out of scope by their own statement: target leakage and **group leakage**; join is "rather imprecise"; shuffling in `train_test_split` is not tracked.
- The theory builds on Urban & Müller, "An abstract interpretation framework for input data usage" (ESOP 2018), and Cousot's abstract semantic dependency (SAS 2019) (cited there; I did not read either).

**Classical information flow** (from memory unless marked).
- Denning (1976–77) lattices; Volpano–Smith–Irvine (1996) type system for non-interference; Goguen–Meseguer (1982) non-interference. Already in vision §9 as unchecked.
- **Abadi, Banerjee, Heintze, Riecke, "A Core Calculus of Dependency"** (POPL 1999; read: the paper's first page). Shows that information flow, binding-time analysis, **slicing** and call-tracking all translate into one calculus with a type constructor per lattice level (a family of monads), and gets non-interference for each as a corollary. Relevant to the wrapper-monad hunch notes and to "R as reachability".
- Type-based and taint analyses are syntactic: they cannot see that x − x does not depend on x. Proving that needs a **relational** (2-safety) argument, as in relational Hoare logic (Benton 2004) or product programs (Barthe et al.) (from memory). Candidate 1 is exactly such a relational proof.
- Sterling & Harper, "Sheaf semantics of termination-insensitive noninterference" (arXiv 2204.09421; seen in a search result only, not read).
- Lean 4 work on non-interference: a search found Coq and Iris formalizations (e.g. logical relations for termination-insensitive non-interference, POPL 2021) and a Bologna thesis, but **no Lean library for non-interference** turned up. Not a thorough search.

## 2. Formal or Lean-based verification of data pipelines and dataframes

- **SeQLean** (Gadgil, Gupta, Nair; arXiv 2611.33181; listed at NeurIPS 2026) (read: paper summary). SQL modeled in Lean 4 as relational algebra over typed rows, **set semantics** (bags are future work), `Option` for nulls without full NULL semantics. Proves query equivalence and containment, with Mathlib for aggregate identities (variance, covariance). No dataframes, provenance or leakage. This resolves the vision §9 item "SeQLean (NeurIPS 2026)": it exists. Code link not found in the text read.
- **Senellart, `provenance` Lean 4 library** (read: Reservoir page). Semiring provenance (K-relations, m-semirings), annotated relational algebra with difference and aggregation, ProvSQL's rewriting, about fifteen semirings. MIT, Lean v4.36.0, v1.4.0, updated Dec 1, 2026, sorry-free per CI. Companion paper: ProvSQL, ICDE 2026. Relevant to §5.6 risk profiles (semiring provenance) more than to leakage.
- **Relational algebra and its equivalence to FOL in Lean** (TU Eindhoven master's thesis, Reservoir `@Rickerd1234/RelationalAlgebra`, Apache-2.0, Lean v4.24.0) (read: Reservoir page).
- **Older Coq/Lean SQL work** (from memory; only search hits seen): HoTTSQL / Cosette (UW, 2016–17), Benzaken & Contejean's SQL semantics in Coq.
- **AI4SLT / `lean-stat-learning-theory`** (Zhang, Lee, Liu; ICML 2026; Apache-2.0) (read: README). Empirical processes and statistical learning theory in Lean 4, no `sorry` or `axiom`. Resolves the vision §9 item "FormalSLT/AI4SLT (ICML 2026)". It is about learning-theory bounds, not pipelines.
- **MLCert** (Bagnall & Stewart, AAAI 2019; Coq) (search hit only): verified generalization bounds for trained models. Not about data handling.
- **Provenance capture for ML pipelines, not formal:** mlinspect / ArgusEyes (Schelter, Grafberger et al., CIDR 2022) (read: abstract). Instruments native pandas / sklearn / Keras pipelines, records provenance polynomials, checks best practices from templates. The text read does not say it checks train/test leakage specifically.

## 3. Typed joins and ID-system typing in scientific data

- **Bioconductor `Seqinfo` genome tags** (read: a Bioconductor support thread). Ranges carry a genome tag per sequence, and combining objects with different tags fails at run time: *"sequence chr2 has incompatible genomes: in 'x': hg19, in 'y': GRCh38"*. This is a dynamic, per-object version of the ID-mismatch check: it covers genome builds on ranges, not transcript/gene ID releases in a table join.
- **tximeta** (Love et al., *PLoS Comput Biol* 2020; read: vignette). Identifies the transcriptome a Salmon index was built from by a SHA-256 digest of the reference sequences (headers stripped), matches it against pre-computed GENCODE / Ensembl / RefSeq digests, and attaches source, release and genome. It detects "not quantified against release 98". From the vignette, it reports mismatches as messages and warnings; I saw no refusal to combine releases. This is direct prior art for Epiform's tier-1 identification by checksum, in the same domain.
- **GA4GH refget Sequence Collections (seqcol) v1.0.0** (read: spec page; paper "Taming the reference genome jungle", 2025, seen in search). Digests for collections of sequences (genomes, **transcriptomes**, proteomes) and a comparison function that reports, per attribute (names, sequences, lengths), what is shared and whether order matches. A candidate standard for how Epiform names and compares reference releases.
- **Typesafe coordinate systems for HTS** (arXiv 2209.06603, 2022; read: abstract). Types for 0/1-based and open/closed intervals (D, with Rust/OCaml/Python sketches). Not about builds or ID versions.
- **Grain Theory: type-level granularity correctness in data pipelines** (Karayannidis, arXiv 2601.00995; read: fetched summary, truncated). Types a table by its *grain*, roughly "what one row represents" (e.g. CustomerId × Date); on product types a grain is a candidate key. Gives a typing rule per relational operation, including an exact equi-join theorem, and says the theory is **mechanized in Lean 4**. No scientific data. This is relevant to Jane's open schemas-as-signatures hunch (`(sample, cell, tx) → tpm`); see the question below.
- **Typed dataframes in general-purpose languages** (search hits only): Haskell `dataframe` (DataFrame.Typed), Frames, `strictly-typed-pandas`, `typedframes`, and an IEEE Access 2022 paper on column type checking by abstract interpretation. These type column *storage* types; none I saw types ID systems or releases.

## 4. Anything close to "a generated Lean model of a notebook run"

- **Lean4Agent** (Wang et al., UIUC, 2026; code on GitHub) (read: fetched summary). Formalizes LLM-agent workflows in Lean (typed nodes and edges, read/write sets) and checks recorded trajectories against step postconditions. The Lean model is written **before** the run from the workflow, with LLM-annotated conditions, not generated from a run record.
- **PySem / "Certifying existing Python in Lean 4"** (Brunswic et al., JP Morgan, arXiv 2612.07467, Dec 2026) (read: fetched summary). An executable Lean semantics of Python 3.13 written from the language reference; faithfulness to CPython is an explicit assumption, **tested, not proved** (1,200 of 1,730 probe programs agreed at their snapshot). No dataframes or numeric libraries. Relevant to vision open question 7 (faithfulness): it is a worked example of labeling the Python-to-Lean gap as a tested assumption.
- **Runtime-refined notebook provenance** (Deo, Glavic, Kennedy, TaPP 2022, Vizier) (read: paper summary). Static read/write sets per cell, refined by observing the run; cell-level, used for scheduling. Not formal.
- noWorkflow, MLProvLab, ProvBook and similar record notebook provenance (search hits; vision §9 already covers the Python side).
- I found **no** system that turns a recorded data-analysis run into a proof-assistant file and checks a property there.

## Questions for Jane

1. Urban et al.'s property and Epiform's leakage property look like the same idea (row-level non-interference, checked through reachability). Where do you see Epiform's property differing from theirs, and is that difference something the toy prototype shows?
2. Both static-analysis lines list group leakage (patients, families, sites) as out of scope. How central do you want entity-level non-interference (vision §5.9, "Roles and ID systems") to be in how Epiform is described?
3. Their tools detect leakage on 100,000+ notebooks without running them; Epiform records runs and generates Lean. What would you say the run-record route buys over a static analysis, and what does it cost?
4. Grain Theory types tables by "what one row represents" and is mechanized in Lean 4. Reading it against your schemas-as-signatures hunch, what do you see as the same and what as different?
5. tximeta and seqcol already identify transcriptome releases by digest. Should Epiform's identification tier use their digests, or does it need its own?

## What I could not verify

**Checked (primary source opened, though often via an abstract, README or a fetched summary rather than a full reading):** the authors, venues and headline numbers for Yang et al. (ASE 2022) and for the Urban et al. SCP preprint; the stated out-of-scope items in both; SeQLean's set semantics and scope; Senellart's Lean provenance library (license, version, date); the TU/e relational-algebra thesis page; AI4SLT's venue and license; tximeta's SHA-256 digest; the Bioconductor incompatible-genomes error text; seqcol v1.0.0 comparison output and transcriptome scope; Lean4Agent's design; PySem's tested-not-proved faithfulness; Grain Theory's Lean 4 claim (as stated by the author, not checked in code).

**Likely, not checked:**
- That Urban et al.'s semantic property counts candidate 1's good twin as leak-free. I read a summary of their Eq. 5, not the equation.
- The exact formal statement in the TASE 2024 paper, and whether NBLyzer's leakage analysis is public.
- That no Lean 4 non-interference library exists. My search was short.
- Whether ArgusEyes / mlinspect checks train/test leakage directly.
- Grain Theory's aggregation rule (my fetch was truncated) and whether its Lean code is public.
- Whether tximeta ever refuses, rather than warns, on mixed releases.
- From memory, not re-checked: Denning, Volpano–Smith, Goguen–Meseguer, relational Hoare logic and product programs, HoTTSQL/Cosette, Benzaken–Contejean, the Urban–Müller and Cousot papers' content.
- Not searched at all: differential-privacy type systems (Fuzz and successors), which track how much an output can change when one row changes, a quantitative cousin of the leakage property; dimension/unit type systems; DataLad and OpenLineage on the formal side.
