"""Compute the node IDs used in this folder's files.

Not package code. It writes down the ID scheme in runnable form so the
IDs in the golden files can be re-derived. Run: ``uv run python node_ids.py``.

Scheme: an ID is the SHA-256 (hex) of a canonical JSON object: keys sorted, no
whitespace, UTF-8. Polars' raw expression tree is never part of a hashed
object; only the reduced form is.
"""

import hashlib
import json

GTF = "22020df0d3356e965868f4b193e89fa13e838b950a574349f7fcd461ac01c050"
QUANT = "1f43bc1612aefe75142efb8d9b271c14e237f73d3bae16efe131311e517a9b1f"

type Json = str | int | bool | None | list[Json] | dict[str, Json]


def digest(obj: Json) -> str:
    text = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def iri(kind: str, obj: Json) -> str:
    return f"urn:epiform:{kind}:{digest(obj)}"


def main() -> None:
    ids: dict[str, str] = {}

    m_tx2gene = iri("meaning", {
        "kind": "GencodeTranscriptToGene", "release": 38,
        "roles": {"transcript": "transcript_id", "gene": "gene_id"},
        "complete": True,
    })
    m_txquant = iri("meaning", {
        "kind": "TxQuant", "release": 38,
        "roles": {"sample": "sample", "transcript": "tx_id", "value": "tpm"},
        "complete": True,
    })
    m_genequant = iri("meaning", {
        "kind": "Log1pGeneQuant", "release": 38,
        "roles": {"sample": "sample", "gene": "gene_id", "value": "tpm"},
    })

    # An operation: its name, reduced parameters, inputs by role and, for a
    # load, the meaning attached to its output.
    load_gtf = digest({
        "op": "load_gtf",
        "params": {"features": ["transcript"], "keep_cols": ["transcript_id", "gene_id"]},
        "inputs": {"file": f"urn:epiform:file:sha256:{GTF}"},
        "meaning": m_tx2gene,
    })
    load_parquet = digest({
        "op": "load_parquet",
        "params": {},
        "inputs": {"file": f"urn:epiform:file:sha256:{QUANT}"},
        "meaning": m_txquant,
    })
    join = digest({
        "op": "join",
        "params": {"how": "left", "left_on": ["tx_id"], "right_on": ["transcript_id"]},
        "inputs": {
            "left": f"urn:epiform:table:{load_parquet}",
            "right": f"urn:epiform:table:{load_gtf}",
        },
    })
    group = digest({
        "op": "group_by_agg",
        "params": {
            "by": ["sample", "gene_id"],
            "aggs": [{"output": "tpm", "function": "mean", "column": "tpm"}],
        },
        "inputs": {"table": f"urn:epiform:table:{join}"},
    })
    log1p = digest({
        "op": "with_columns",
        "params": {"exprs": [{"output": "tpm", "function": "log1p", "column": "tpm"}]},
        "inputs": {"table": f"urn:epiform:table:{group}"},
    })

    # A table takes the hash of the operation that made it.
    ids["LOAD-GTF"], ids["LOAD-PARQUET"] = load_gtf, load_parquet
    ids["JOIN"], ids["GROUP"], ids["LOG1P"] = join, group, log1p
    ids["TX2GENE"] = m_tx2gene.rsplit(":", 1)[1]
    ids["TXQUANT"] = m_txquant.rsplit(":", 1)[1]
    ids["GENEQUANT"] = m_genequant.rsplit(":", 1)[1]

    def check(about: str, name: str, params: Json) -> str:
        return digest({"about": f"urn:epiform:op:{about}", "check": name, "params": params})

    ids["P8-QUANT"] = check(load_parquet, "ids-carry-version", {"column": "tx_id"})
    id_set = "urn:epiform:core:v1:idset:gencode-38-transcript-ids"
    ids["P3-QUANT"] = check(load_parquet, "ids-in-declared-set", {"column": "tx_id", "set": id_set})
    ids["P20-UNIQUE"] = check(load_parquet, "key-rows-unique", {"columns": ["sample", "tx_id"]})
    ids["P20-COMPLETE"] = check(load_parquet, "rows-complete", {"columns": ["sample", "tx_id"]})
    ids["P2-JOIN"] = check(join, "right-key-unique-and-non-null", {})
    ids["P3-JOIN"] = check(join, "left-keys-found-in-right", {})
    ids["CLAIM"] = digest({"table": f"urn:epiform:table:{log1p}", "meaning": m_genequant})

    for name, value in ids.items():
        print(name, value)


if __name__ == "__main__":
    main()
