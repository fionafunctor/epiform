# Phase 0: three risk tests

Three throwaway experiments. Each answers a yes/no question that the design depends on. **The deliverable is the findings file, not the scripts.** Do not design or build anything for the real package.

## Ground rules for these tasks

- Work on a branch named `phase0-risk-tests`. Do the tasks in order, one commit per task.
- Scripts go in `spikes/phase0/`. They are exempt from `mypy --strict` and need no tests. Keep each under about 150 lines.
- Do not edit `pyproject.toml`. Run scripts with temporary dependencies, for example `uv run --with polars --with pyoxigraph python spikes/phase0/t1_polars.py`.
- Do not touch `python/epiform/`, `docs/specs/`, `docs/decisions.md` or `lean-sketches/`.
- Downloaded files go in `data/` (git-ignored). Never commit data.
- Write findings to `docs/findings/phase0-risk-tests.md`, one section per task. For every numbered question below give: the answer (yes / no / partly), the evidence (the relevant script output, pasted), and the exact library versions.
- **Report what happened, including failures.** If something does not work, say so and stop that question. Do not switch to a different library, add a workaround, or change the question in order to get a "yes". You may describe a possible workaround in one or two sentences under "Notes", clearly marked as untested.
- If a question is unclear, write down the reading you chose.

## Task 1: can Polars expressions be captured?

**Background.** Epiform will wrap an eager Polars `DataFrame`. The wrapper sees the arguments passed to `join` and `group_by(...).agg(...)`, and must record enough to pick a matching Lean operation later (lookup join; group-by sum; group-by mean). Arguments are often Polars expressions such as `pl.col("tpm").sum()`.

**Setup.** Two small synthetic eager frames: `quant` with columns `sample`, `tx_id`, `tpm`, and `tx2gene` with columns `tx_id`, `gene_id`. A few rows each.

**Questions.**

1. Given an expression object, can code determine **which aggregation it is** and **which input column(s) it reads**, using a public Polars API and structured output (not by parsing `str(expr)` or `repr(expr)`)? Try at least `expr.meta.serialize(format="json")`, `expr.meta.root_names()`, `expr.meta.output_name()`, and anything else `expr.meta` offers. Test on: `pl.col("tpm").sum()`, `pl.col("tpm").mean()`, `pl.sum("tpm")`, `pl.col("tpm").sum().alias("gene_tpm")`, `pl.col("tpm").log1p().sum()`, `(pl.col("tpm") + 1).log().sum()`.
2. Do `pl.col("tpm").sum()` and `pl.sum("tpm")` give the same structured form? Show both.
3. Is the structured form **byte-identical** across two separate Python processes for the same expression?
4. Does a literal inside an expression (for example `pl.col("tx_id").is_in(["a", "b"])` and `pl.col("tpm") > 1`) appear readably in the structured form, or as opaque bytes? Show both.
5. For `quant.join(tx2gene, on="tx_id", how="left")` and the same join written with `left_on` / `right_on`, can a wrapper function that receives the same arguments recover the key columns of each side and the join type? (This is plain argument inspection; confirm it and list the argument forms Polars accepts for `on`: string, list of strings, expression.)
6. For `df.group_by("sample", "gene_id").agg(pl.col("tpm").sum())`, list the argument forms Polars accepts for the group keys (positional strings, a list, expressions, keyword-named expressions) and say for each whether the key column names can be recovered.
7. After each operation, are the result's column names and dtypes available from `result.schema`?
8. Print `pl.__version__`. Does the documentation or any warning say the serialized expression format is unstable across versions, or deprecated?

## Task 2: does the graph store take JSON-LD named graphs?

**Background.** Each run writes a JSON-LD "staging record" that becomes one named graph in an RDF store (Oxigraph, through `pyoxigraph`). Core, study and run data are kept apart by named graph.

**Setup.** Write by hand a small JSON-LD document with an **inline** `@context` (no remote context URLs) using a few PROV-O terms: two `prov:Entity` nodes, one `prov:Activity`, `prov:used`, `prov:wasGeneratedBy`, and one literal property. Use made-up IRIs under `https://example.org/epiform/`.

**Questions.**

1. Can `pyoxigraph` parse this JSON-LD document directly into a `Store`? Show the call used.
2. Can the triples be placed in a chosen named graph (for example `https://example.org/epiform/run/R1`), either at load time or through `@graph` with an `@id` in the document? Show which ways work.
3. Load a second document into a second named graph. Does a SPARQL query with `GRAPH <...run/R1> { ... }` return only the first graph's triples? Does a query over the default graph see them or not?
4. Can the whole store be dumped as N-Quads, and after sorting the lines is the dump identical across two separate processes? Are blank nodes (if any) stable across processes?
5. Does an on-disk store (`Store(path)`) keep the data after the process exits and reopens it?
6. Does a JSON-LD document that refers to a **remote** `@context` URL load, fail, or try to reach the network? (One attempt; report the behaviour.)
7. Print the `pyoxigraph` version.

## Task 3: do the GENCODE files download, and do they keep the promise?

**Background.** The demo downloads two real annotation files. The Lean side will *assume* certain things about them ("load guarantees"). This task checks those assumptions against the real files.

**Files.**

- `https://ftp.ebi.ac.uk/pub/databases/gencode/Gencode_human/release_38/gencode.v38.annotation.gtf.gz`
- `https://ftp.ebi.ac.uk/pub/databases/gencode/Gencode_human/release_19/gencode.v19.annotation.gtf.gz`

**Questions.** Answer each for both releases.

1. Does the file download over plain HTTPS with no account? Record the size in bytes, the SHA-256 of the `.gz` file, and the download time.
2. Is there a published checksum file in the same directory (for example `MD5SUMS`)? If so, does the file match it?
3. Read the file with Polars (tab-separated, 9 columns, no header, lines starting with `#` are comments). How many rows are there per value of the feature column (gene, transcript, exon, and the rest)?
4. Does **every** row whose feature is `transcript` carry both a `gene_id` and a `transcript_id` attribute? Report the count of violations.
5. Do all `gene_id` and `transcript_id` values carry a version suffix (`.N`)? Report any other shapes found (for example a `_PAR_Y` suffix), with counts and two examples each.
6. Among `transcript` rows, is `transcript_id` unique? If not, how many IDs repeat, on which chromosomes, and do the repeats agree on `gene_id`?
7. Does each `transcript_id` map to exactly one `gene_id`? Report the count of violations.
8. What is the name of the attribute holding the gene's biotype (`gene_type` or something else), and is it present on every `transcript` row?
9. How many `transcript_id` values (with version) are in both releases? How many when the version suffix is removed? (Counts only.)
10. How long does parsing take, and roughly how much memory?
