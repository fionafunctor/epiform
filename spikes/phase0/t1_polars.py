"""Task 1 spike: can Polars expressions be captured?

Answers the eight questions in docs/tasks/phase0-risk-tests.md, Task 1.
Run with:
    uv run --with polars python spikes/phase0/t1_polars.py
"""

from __future__ import annotations

import inspect
import json
import subprocess
import sys

import polars as pl


def banner(title: str) -> None:
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def setup_frames() -> tuple[pl.DataFrame, pl.DataFrame]:
    quant = pl.DataFrame(
        {
            "sample": ["s1", "s1", "s2", "s2"],
            "tx_id": ["t1", "t2", "t1", "t3"],
            "tpm": [1.0, 2.0, 3.0, 4.0],
        }
    )
    tx2gene = pl.DataFrame(
        {
            "tx_id": ["t1", "t2", "t3"],
            "gene_id": ["g1", "g1", "g2"],
        }
    )
    return quant, tx2gene


def ser(expr: pl.Expr) -> str:
    """Serialize an expression to a normalized, pretty JSON string."""
    return json.dumps(json.loads(expr.meta.serialize(format="json")), indent=2, sort_keys=True)


def main() -> None:
    quant, tx2gene = setup_frames()
    joined = quant.join(tx2gene, on="tx_id", how="left")

    banner("Q1: structured capture of aggregation + input columns")
    exprs = {
        "pl.col('tpm').sum()": pl.col("tpm").sum(),
        "pl.col('tpm').mean()": pl.col("tpm").mean(),
        "pl.sum('tpm')": pl.sum("tpm"),
        "pl.col('tpm').sum().alias('gene_tpm')": pl.col("tpm").sum().alias("gene_tpm"),
        "pl.col('tpm').log1p().sum()": pl.col("tpm").log1p().sum(),
        "(pl.col('tpm') + 1).log().sum()": (pl.col("tpm") + 1).log().sum(),
    }
    for label, e in exprs.items():
        print(f"\n--- {label} ---")
        print("root_names():", e.meta.root_names())
        print("output_name():", e.meta.output_name())
        print("serialize(json):")
        print(ser(e))

    banner("Q2 (continued): do col-sum and sum give the same structured form?")
    a = ser(pl.col("tpm").sum())
    b = ser(pl.sum("tpm"))
    print("col('tpm').sum():", a)
    print("sum('tpm'):", b)
    print("identical:", a == b)

    banner("Q3: byte-identical across two separate Python processes?")
    proc = subprocess.run(
        [sys.executable, "-c", "import polars as pl;print(pl.col('tpm').sum().meta.serialize(format='json'))"],
        capture_output=True,
        text=True,
        check=True,
    )
    same_proc = pl.col("tpm").sum().meta.serialize(format="json")
    other_proc = proc.stdout.strip()
    print("this process:", same_proc)
    print("other process:", other_proc)
    print("byte-identical:", same_proc == other_proc)

    banner("Q4: do literals in expressions appear readably?")
    for label, e in {
        "pl.col('tx_id').is_in(['a','b'])": pl.col("tx_id").is_in(["a", "b"]),
        "pl.col('tpm') > 1": pl.col("tpm") > 1,
    }.items():
        print(f"\n--- {label} ---")
        print(ser(e))

    banner("Q5: join arguments (on vs left_on/right_on) and 'on' argument forms")
    j_on = quant.join(tx2gene, on="tx_id", how="left")
    j_lr = quant.join(tx2gene, left_on="tx_id", right_on="tx_id", how="left")
    print("join(on='tx_id', how='left').schema:", j_on.schema)
    print("join(left_on='tx_id', right_on='tx_id', how='left').schema:", j_lr.schema)
    print("same schema:", j_on.schema == j_lr.schema)
    print("\njoin signature (subset):")
    for name, param in inspect.signature(pl.DataFrame.join).parameters.items():
        if name in ("on", "left_on", "right_on", "how"):
            print(f"  {name}: default={param.default!r}")


    def recover_join(
        other: pl.DataFrame,
        on: object = None,
        left_on: object = None,
        right_on: object = None,
        how: str = "inner",
    ) -> dict[str, object]:
        """Wrapper mirrors the (other, on, left_on, right_on, how) args DataFrame.join sees."""
        keys: dict[str, object]
        if on is not None:
            keys = {"on": on}
        elif left_on is not None and right_on is not None:
            keys = {"left_on": left_on, "right_on": right_on}
        else:
            keys = {"on": "?"}
        return {"other": other.columns, "keys": keys, "how": how}

    print("\nwrapper recovery for on-form:", recover_join(tx2gene, on="tx_id", how="left"))
    print(
        "wrapper recovery for left_on/right_on-form:",
        recover_join(tx2gene, left_on="tx_id", right_on="tx_id", how="left"),
    )

    banner("Q6: group_by key argument forms")
    forms = [
        ("positional strings", lambda: quant.group_by("sample", "tx_id")),
        ("list of strings", lambda: joined.group_by(["sample", "gene_id"])),
        ("positional expressions", lambda: joined.group_by(pl.col("sample"), pl.col("gene_id"))),
        ("keyword-named expressions", lambda: joined.group_by(sample=pl.col("sample"), gene_id=pl.col("gene_id"))),
        ("mixed expr + string", lambda: joined.group_by(pl.col("sample"), "gene_id")),
    ]
    for label, make in forms:
        try:
            gb = make()
            print(f"\n{label}:")
            print("  .by:", gb.by)
            print("  .named_by:", getattr(gb, "named_by", None))
            if gb.by:
                for e in gb.by:
                    if isinstance(e, pl.Expr):
                        print("    expr root_names:", e.meta.root_names(), "output_name:", e.meta.output_name())
                    else:
                        print("    plain value:", e)
            res = gb.agg(pl.col("tpm").sum())
            print("  result.schema:", res.schema)
        except Exception as exc:  # noqa: BLE001
            print(f"\n{label}: FAILED {type(exc).__name__}: {exc}")

    banner("Q7: result.schema columns + dtypes after each operation")
    results = {
        "join": j_on,
        "group_by(sample).agg(sum)": quant.group_by("sample").agg(pl.col("tpm").sum()),
        "group_by(sample).agg(mean)": quant.group_by("sample").agg(pl.col("tpm").mean()),
        "group_by(sample, tx_id).agg(alias)": quant.group_by("sample", "tx_id")
        .agg(pl.col("tpm").sum().alias("gene_tpm")),
    }
    for label, r in results.items():
        print(f"{label}: {r.schema}")

    banner("Q8: version")
    print("polars version:", pl.__version__)
    print("\nmeta namespace members (public API inventory):")
    print(sorted(m for m in dir(pl.Expr.meta) if not m.startswith("_")))


if __name__ == "__main__":
    main()
