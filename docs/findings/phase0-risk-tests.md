# Phase 0 risk-test findings

Three throwaway experiments from `docs/tasks/phase0-risk-tests.md`. One section per task; the deliverable is this file. Scripts live in `spikes/phase0/`.

## Task 1: can Polars expressions be captured?

**Reading I chose.** "Which aggregation it is and which input column(s) it reads" = the aggregation node is recoverable in structured form, and the set of input column names is recoverable. "Readably" (Q4) = the literal's value appears directly in the JSON, not as a byte array.

**Tested with:** Python 3.14.10, `polars == 2.2.0`. Script: `spikes/phase0/t1_polars.py`, run as `uv run --with polars python spikes/phase0/t1_polars.py`.

**Setup frames.** `quant` = columns `sample` (str), `tx_id` (str), `tpm` (f64), 4 rows. `tx2gene` = columns `tx_id` (str), `gene_id` (str), 3 rows. (`joined` = left join on `tx_id`.)

### Q1. Can code determine the aggregation and input columns from an expression object (public API, structured output)?

**Answer: yes.**

`expr.meta.serialize(format="json")` returns a structured JSON tree. `expr.meta.root_names()` returns the input column names and `expr.meta.output_name()` returns the produced column name. For the six test expressions:

```
--- pl.col('tpm').sum() ---
root_names(): ['tpm']
output_name(): tpm
serialize(json):
{ "Agg": { "Sum": { "Column": "tpm" } } }

--- pl.col('tpm').mean() ---
root_names(): ['tpm']
output_name(): tpm
serialize(json):
{ "Agg": { "Mean": { "Column": "tpm" } } }

--- pl.sum('tpm') ---
root_names(): ['tpm']
output_name(): tpm
serialize(json):
{ "Agg": { "Sum": { "Column": "tpm" } } }

--- pl.col('tpm').sum().alias('gene_tpm') ---
root_names(): ['tpm']
output_name(): gene_tpm
serialize(json):
{ "Alias": [ { "Agg": { "Sum": { "Column": "tpm" } } }, "gene_tpm" ] }

--- pl.col('tpm').log1p().sum() ---
root_names(): ['tpm']
output_name(): tpm
serialize(json):
{ "Agg": { "Sum": { "Function": { "function": "Log1p",
    "input": [ { "Column": "tpm" } ] } } } }

--- (pl.col('tpm') + 1).log().sum() ---
root_names(): ['tpm']
output_name(): tpm
serialize(json):
{ "Agg": { "Sum": { "Function": { "function": "Log",
    "input": [ { "BinaryExpr": { "left": { "Column": "tpm" }, "op": "Plus",
        "right": { "Literal": { "Dyn": { "Int": 1 } } } } },
      { "Literal": { "Dyn": { "Float": 2.718281828459045 } } } ] } } } }
```

The aggregation node (`Agg` with `Sum`/`Mean`) is at the root for the plain cases and directly under `Alias` when aliased, even when a per-row function (`Log1p`, `Log`, `+ 1`) is applied first. So the aggregation is reliably distinguishable from the pre-aggregation function nodes. `root_names()` and `output_name()` cover the column identity without touching the JSON.

The public `meta` namespace also exposes `is_column`, `is_literal`, `is_scalar`, `has_multiple_outputs`, `tree_format`, `undo_aliases`, `pop`, `serialize` (see Q8).

### Q2. Do `pl.col("tpm").sum()` and `pl.sum("tpm")` give the same structured form?

**Answer: yes**, byte-identical.

```
col('tpm').sum(): { "Agg": { "Sum": { "Column": "tpm" } } }
sum('tpm'):        { "Agg": { "Sum": { "Column": "tpm" } } }
identical: True
```

### Q3. Is the structured form byte-identical across two separate Python processes?

**Answer: yes** (for the JSON form).

```
this process:  {"Agg":{"Sum":{"Column":"tpm"}}}
other process: {"Agg":{"Sum":{"Column":"tpm"}}}
byte-identical: True
```

### Q4. Do literals inside an expression appear readably, or as opaque bytes?

**Answer: partly.** Scalar numeric literals are readable; list/series literals are opaque byte arrays.

`pl.col("tpm") > 1` — readable:

```
{ "BinaryExpr": { "left": { "Column": "tpm" }, "op": "Gt",
    "right": { "Literal": { "Dyn": { "Int": 1 } } } } }
```

`pl.col("tx_id").is_in(["a", "b"])` — **opaque bytes** (a 408-element list of small integers; the `["a","b"]` strings are not readable in the JSON):

```
{ "Function": { "function": { "Boolean": { "IsIn": { "nulls_equal": false } } },
    "input": [
      { "Column": "tx_id" },
      { "Literal": { "Scalar": { "List": [255, 255, 255, 255, 168, 0, 0, 0, 4, 0,
        0, 0, 242, 255, ... <408 integers total> ... 0, 0, 0, 0] } } } ] } }
```

So: literals that fit in a scalar type (`Int`, `Float`, …) are readable; literal *collections* (here a list of strings) serialize as an opaque byte list.

### Q5. For join, can a wrapper receiving the same arguments recover key columns and join type?

**Answer: yes** — this is plain argument inspection. `left_on`/`right_on` and `on` produce the same result schema:

```
join(on='tx_id', how='left').schema:                        Schema({'sample': String, 'tx_id': String, 'tpm': Float64, 'gene_id': String})
join(left_on='tx_id', right_on='tx_id', how='left').schema: Schema({'sample': String, 'tx_id': String, 'tpm': Float64, 'gene_id': String})
same schema: True
wrapper recovery for on-form:             {'other': ['tx_id', 'gene_id'], 'keys': {'on': 'tx_id'}, 'how': 'left'}
wrapper recovery for left_on/right_on-form: {'other': ['tx_id', 'gene_id'], 'keys': {'left_on': 'tx_id', 'right_on': 'tx_id'}, 'how': 'left'}
```

Join signature subset (Polars 2.2.0): `on: default=None`, `how: default='inner'`, `left_on: default=None`, `right_on: default=None`.

Accepted forms for `on` (`IntoExpr`): a string, a list of strings, or an expression. In every form the key names are recoverable from the arguments themselves (strings are direct; a list is a list; an expression yields names via `meta.root_names()`).

### Q6. `group_by` key argument forms and recoverability.

**Answer: yes** — all forms are recoverable, but the keyword-named form is stored in `.named_by`, not `.by`.

```
positional strings group_by('sample','tx_id'):   .by = ('sample', 'tx_id')                 named_by = {}          -> recoverable (plain strings)
list group_by(['sample','gene_id']):             .by = (['sample', 'gene_id'],)            named_by = {}          -> recoverable (unwrap the 1-tuple)
positional expressions:                          .by = (Expr('sample'), Expr('gene_id'))   named_by = {}          -> recoverable via meta.root_names()/output_name()
keyword-named group_by(sample=..., gene_id=...): .by = ()                                  named_by = {'sample': Expr, 'gene_id': Expr}  -> recoverable from named_by
mixed group_by(expr, 'gene_id'):                 .by = (Expr('sample'), 'gene_id')         named_by = {}          -> recoverable (type check each element)
```

All five forms produce the same `result.schema`. The keyword-named form is the odd one out: its keys land in `named_by` (a dict) and `.by` is empty, so a wrapper must inspect both.

### Q7. Are the result's column names and dtypes available from `result.schema`?

**Answer: yes.**

```
join:                            Schema({'sample': String, 'tx_id': String, 'tpm': Float64, 'gene_id': String})
group_by(sample).agg(sum):       Schema({'sample': String, 'tpm': Float64})
group_by(sample).agg(mean):      Schema({'sample': String, 'tpm': Float64})
group_by(sample, tx_id).agg(alias): Schema({'sample': String, 'tx_id': String, 'gene_tpm': Float64})
```

### Q8. Version, and stability/deprecation of the serialized format.

**Answer:** `polars == 2.2.0`. The serialization format is **not stable across versions** (documented, not deprecated). `Expr.meta.serialize`'s docstring states:

> Serialization is not stable across Polars versions: a LazyFrame serialized in one Polars version may not be deserializable in another Polars version.

No deprecation warning is issued. The `serialize`/`deserialize` pair is round-trip safe within a single version; the format is not a stable cross-version contract.

### Task 1 conclusion

For the operations Epiform needs (lookup join; group-by sum; group-by mean), the aggregation and its input columns **can** be captured from expression objects using public APIs (`meta.serialize(format="json")`, `meta.root_names()`, `meta.output_name()`), with results byte-identical across processes. Two caveats for the wrapper design:

- **Literal collections are opaque** (Q4): `is_in([...])` boils down to a byte list, so literals can only be relied on where they remain scalar (`Dyn` Int/Float/etc.) in the JSON.
- **The format is version-unstable** (Q8): the wrapper must record the Polars version alongside every captured expression, since the JSON structure is not guaranteed to survive a Polars upgrade.

**What I could not verify:** whether the documented instability also applies in practice to the specific, tiny node shapes used here (plain `Agg` over `Column`/`Function`). The docstring forbids relying on cross-version stability; I did not test a second Polars version, so the claim "unstable" rests on the docstring, not on an observed break.
