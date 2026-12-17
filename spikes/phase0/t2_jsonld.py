"""Task 2 spike: does the graph store (pyoxigraph) take JSON-LD named graphs?

Answers the seven questions in docs/tasks/phase0-risk-tests.md, Task 2.
Run with:
    uv run --with pyoxigraph python spikes/phase0/t2_jsonld.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pyoxigraph as pox

PROV = "http://www.w3.org/ns/prov#"
RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
RDFS_LABEL = "http://www.w3.org/2000/01/rdf-schema#label"


def banner(title: str) -> None:
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def doc1() -> str:
    """Run R1: two entities, one activity, prov:used / prov:wasGeneratedBy, one literal.

    Note: `used` and `wasGeneratedBy` are declared `@type: @id` so that a JSON
    string value expands to an IRI object rather than a plain string literal.
    """
    return json.dumps(
        {
            "@context": {
                "prov": PROV,
                "Entity": "prov:Entity",
                "Activity": "prov:Activity",
                "used": {"@id": "prov:used", "@type": "@id"},
                "wasGeneratedBy": {"@id": "prov:wasGeneratedBy", "@type": "@id"},
                "label": RDFS_LABEL,
                "atTime": {"@id": "prov:atTime"},
            },
            "@graph": [
                {
                    "@id": "https://example.org/epiform/core/E1",
                    "@type": "Entity",
                    "label": "raw quantification matrix",
                },
                {
                    "@id": "https://example.org/epiform/core/E2",
                    "@type": "Entity",
                    "label": "tx2gene mapping",
                },
                {
                    "@id": "https://example.org/epiform/run/R1/activity/A1",
                    "@type": "Activity",
                    "used": [
                        "https://example.org/epiform/core/E1",
                        "https://example.org/epiform/core/E2",
                    ],
                },
            ],
        }
    )


def doc1_named_graph() -> str:
    """Same content, but with a top-level @id so JSON-LD turns it into a named graph."""
    return json.dumps(
        {
            "@context": {
                "prov": PROV,
                "Entity": "prov:Entity",
                "Activity": "prov:Activity",
                "used": {"@id": "prov:used", "@type": "@id"},
                "wasGeneratedBy": {"@id": "prov:wasGeneratedBy", "@type": "@id"},
                "label": RDFS_LABEL,
            },
            "@id": "https://example.org/epiform/run/R1",
            "@graph": [
                {
                    "@id": "https://example.org/epiform/core/E1",
                    "@type": "Entity",
                    "label": "raw quantification matrix",
                },
                {
                    "@id": "https://example.org/epiform/core/E2",
                    "@type": "Entity",
                    "label": "tx2gene mapping",
                },
                {
                    "@id": "https://example.org/epiform/run/R1/activity/A1",
                    "@type": "Activity",
                    "used": "https://example.org/epiform/core/E1",
                    "wasGeneratedBy": "https://example.org/epiform/run/R1/activity/A1",
                },
            ],
        }
    )


def doc2() -> str:
    """Run R2: a single entity with a literal, for the second named graph."""
    return json.dumps(
        {
            "@context": {
                "prov": PROV,
                "Entity": "prov:Entity",
                "label": RDFS_LABEL,
            },
            "@graph": [
                {
                    "@id": "https://example.org/epiform/study/S1",
                    "@type": "Entity",
                    "label": "study one",
                },
            ],
        }
    )


def blank_node_doc() -> str:
    """One entity whose value is a blank node carrying a literal."""
    return json.dumps(
        {
            "@context": {
                "prov": PROV,
                "Entity": "prov:Entity",
                "qualifiedValue": {"@id": "prov:value", "@type": "@id"},
                "label": RDFS_LABEL,
            },
            "@graph": [
                {
                    "@id": "https://example.org/epiform/run/RB/activity/A",
                    "@type": "Entity",
                    "qualifiedValue": {"label": "blank node value"},
                },
            ],
        }
    )


def nquads_sorted(store: pox.Store) -> str:
    raw = store.dump(format=pox.RdfFormat.N_QUADS)
    return "\n".join(sorted(raw.decode("utf-8").splitlines()))


def count_graph(store: pox.Store, graph_iri: str) -> int:
    q = f"SELECT (COUNT(*) AS ?c) WHERE {{ GRAPH <{graph_iri}> {{ ?s ?p ?o }} }}"
    return int(list(store.query(q))[0]["c"].value)


def count_default(store: pox.Store) -> int:
    q = "SELECT (COUNT(*) AS ?c) WHERE { ?s ?p ?o }"
    return int(list(store.query(q))[0]["c"].value)


def sample_quads(store: pox.Store, n: int = 12) -> None:
    for tri in list(store)[:n]:
        print("  ", tri)


def main() -> None:
    banner("Q1: parse JSON-LD directly into a Store")
    store = pox.Store()
    store.load(doc1(), format=pox.RdfFormat.JSON_LD, base_iri="https://example.org/epiform/")
    print("store after load, len:", len(store))
    print("triples in default graph:", count_default(store))
    sample_quads(store)

    banner("Q2: place triples in a chosen named graph")
    s_a = pox.Store()
    s_a.load(doc1(), format=pox.RdfFormat.JSON_LD, base_iri="https://example.org/epiform/",
             to_graph=pox.NamedNode("https://example.org/epiform/run/R1"))
    print("way A (to_graph arg): len=", len(s_a),
          "in graph R1:", count_graph(s_a, "https://example.org/epiform/run/R1"),
          "default:", count_default(s_a))

    s_b = pox.Store()
    s_b.load(doc1_named_graph(), format=pox.RdfFormat.JSON_LD, base_iri="https://example.org/epiform/")
    print("way B (@id + @graph, no to_graph): len=", len(s_b),
          "in graph R1:", count_graph(s_b, "https://example.org/epiform/run/R1"),
          "default:", count_default(s_b))

    banner("Q3: GRAPH query isolation vs default graph")
    s = pox.Store()
    s.load(doc1(), format=pox.RdfFormat.JSON_LD, base_iri="https://example.org/epiform/",
           to_graph=pox.NamedNode("https://example.org/epiform/run/R1"))
    s.load(doc2(), format=pox.RdfFormat.JSON_LD, base_iri="https://example.org/epiform/",
           to_graph=pox.NamedNode("https://example.org/epiform/run/R2"))
    print("total triples:", len(s))
    print("GRAPH R1 only:", count_graph(s, "https://example.org/epiform/run/R1"))
    print("GRAPH R2 only:", count_graph(s, "https://example.org/epiform/run/R2"))
    print("default graph (no named graph):", count_default(s))

    banner("Q4: N-Quads dump identical across processes after sorting?")
    here_nq = nquads_sorted(s)
    # A fresh process reproduces the *same* two documents and dumps them.
    code = (
        "import pyoxigraph as pox, json\n"
        f"doc1 = {doc1()!r}\n"
        f"doc2 = {doc2()!r}\n"
        "s = pox.Store()\n"
        "s.load(doc1, format=pox.RdfFormat.JSON_LD, base_iri='https://example.org/epiform/', "
        "to_graph=pox.NamedNode('https://example.org/epiform/run/R1'))\n"
        "s.load(doc2, format=pox.RdfFormat.JSON_LD, base_iri='https://example.org/epiform/', "
        "to_graph=pox.NamedNode('https://example.org/epiform/run/R2'))\n"
        "raw = s.dump(format=pox.RdfFormat.N_QUADS)\n"
        "print(chr(10).join(sorted(raw.decode('utf-8').splitlines())))\n"
    )
    sub = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    other_nq = sub.stdout.strip()
    print("this process sorted N-Quads:")
    print(here_nq)
    print("cross-process identical:", here_nq == other_nq)

    print("\nblank-node stability:")
    sb = pox.Store()
    sb.load(blank_node_doc(), format=pox.RdfFormat.JSON_LD, base_iri="https://example.org/epiform/",
            to_graph=pox.NamedNode("https://example.org/epiform/run/RB"))
    here_bn = nquads_sorted(sb)
    bcode = (
        "import pyoxigraph as pox\n"
        f"doc = {blank_node_doc()!r}\n"
        "s = pox.Store()\n"
        "s.load(doc, format=pox.RdfFormat.JSON_LD, base_iri='https://example.org/epiform/', "
        "to_graph=pox.NamedNode('https://example.org/epiform/run/RB'))\n"
        "raw = s.dump(format=pox.RdfFormat.N_QUADS)\n"
        "print(chr(10).join(sorted(raw.decode('utf-8').splitlines())))\n"
    )
    bsub = subprocess.run([sys.executable, "-c", bcode], capture_output=True, text=True, check=True)
    bn_other = bsub.stdout.strip()
    print("this process blank-node dump:")
    print(here_bn)
    print("other process blank-node dump:")
    print(bn_other)
    print("cross-process blank-node identical:", here_bn == bn_other)

    banner("Q5: on-disk store persists after reopen")
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "store"
        sdisk = pox.Store(path=str(p))
        sdisk.load(doc1(), format=pox.RdfFormat.JSON_LD, base_iri="https://example.org/epiform/",
                   to_graph=pox.NamedNode("https://example.org/epiform/run/R1"))
        del sdisk
        import gc

        gc.collect()
        reopened = pox.Store(path=str(p))
        print("reopened len:", len(reopened), "in graph R1:",
              count_graph(reopened, "https://example.org/epiform/run/R1"))
        del reopened
        gc.collect()

    banner("Q6: remote @context URL behaviour (one attempt)")
    remote = json.dumps({
        "@context": ["https://example.org/epiform/nonexistent/context.jsonld"],
        "@id": "https://example.org/epiform/core/E1",
        "label": "remote-context node",
    })
    try:
        sr = pox.Store()
        sr.load(remote, format=pox.RdfFormat.JSON_LD, base_iri="https://example.org/epiform/")
        print("remote context load succeeded; len =", len(sr))
    except Exception as exc:  # noqa: BLE001
        print("remote context load raised:", type(exc).__name__, ":", exc)

    banner("Q7: version")
    print("pyoxigraph version:", pox.__version__)


if __name__ == "__main__":
    main()
