"""Case A4: log1p of transcript TPM, then a sum, claimed to be log1p of gene TPM.

The same checks the other acceptance files make for A1 to A3, for the fourth
golden set: notebook to record, record to generated Lean, Lean to certificate,
and the golden files' own consistency (spec case A4; M3, M9, P12).
"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from epiform.generate import generate_lean
from epiform.verify import build_certificate, check_lean

from .conftest import GOLDEN, LEAN_DIR, golden_text, quads
from .test_record import record_of, run_notebook

RUN = "a4-log1p"
GENERATED = "lean/Study_tx2gene_demo.lean"
PROOF = "lean/Study_tx2gene_demo_Proof.lean"


def test_notebook_writes_the_golden_record(study_dir: Path) -> None:
    run_notebook(golden_text("a4", "notebook.py"), study_dir)
    assert quads(record_of(study_dir, RUN)) == quads(golden_text("a4", "run.jsonld"))


def test_record_is_one_named_graph_without_blank_nodes() -> None:
    statements = quads(golden_text("a4", "run.jsonld"))
    assert statements
    assert all(s.endswith(f" <urn:epiform:run:tx2gene-demo:{RUN}>") for s in statements)
    assert not any("_:" in s for s in statements)


def test_node_ids_rederive() -> None:
    out = subprocess.run(
        [sys.executable, str(GOLDEN / "a4" / "node_ids.py")],
        check=True, capture_output=True, text=True,
    ).stdout
    record = golden_text("a4", "run.jsonld")
    ids = [line.split()[1] for line in out.splitlines()]
    assert len(ids) == 15  # one more than A1 to A3: the rewrite
    assert all(i in record for i in ids)


def test_a4_is_a1_with_the_log1p_step_moved_before_the_join() -> None:
    a1 = json.loads(golden_text("a1", "run.jsonld"))["@graph"]
    a4 = json.loads(golden_text("a4", "run.jsonld"))["@graph"]
    ops1 = {n["op"]: n["@id"] for n in a1 if n.get("@type") == "Operation"}
    ops4 = {n["op"]: n["@id"] for n in a4 if n.get("@type") == "Operation"}
    assert ops1["load_gtf"] == ops4["load_gtf"] and ops1["load_parquet"] == ops4["load_parquet"]
    assert ops1["join"] != ops4["join"] and ops1["group_by_agg"] != ops4["group_by_agg"]
    assert ops1["with_columns"] != ops4["with_columns"]
    used1 = {n["@id"]: n.get("used") for n in a1 if n.get("@type") == "Operation"}
    used4 = {n["@id"]: n.get("used") for n in a4 if n.get("@type") == "Operation"}
    loaded = ops1["load_parquet"].replace(":op:", ":table:")
    assert used4[ops4["with_columns"]] == loaded      # A4: log1p of the loaded values
    assert used1[ops1["with_columns"]] == ops1["group_by_agg"].replace(":op:", ":table:")  # A1: of the sums


def test_generated_file_is_byte_identical_to_golden() -> None:
    generated = generate_lean(golden_text("a4", "run.jsonld"))
    assert generated == golden_text("a4", GENERATED)
    for word in ("theorem", "lemma", ":= by", "sorry", "axiom"):
        assert word not in generated


def test_no_data_values_in_the_generated_file() -> None:
    generated = golden_text("a4", GENERATED)
    assert "parquet" not in generated.replace("t_load_parquet", "")
    assert "237012" not in generated


def test_record_to_certificate_with_lean_run_for_real() -> None:
    record = golden_text("a4", "run.jsonld")
    generated, proof = generate_lean(record), golden_text("a4", PROOF)
    outcome = check_lean(generated, proof, LEAN_DIR)
    assert outcome.ok and outcome.output == ""
    certificate = build_certificate(record, generated, proof, outcome)
    assert certificate == json.loads(golden_text("a4", "certificate.json"))


def test_the_certificate_is_contingent_on_the_log_condition() -> None:
    certificate = json.loads(golden_text("a4", "certificate.json"))
    output, = certificate["outputs"]
    assert output["verdict"] == "contingent" and output["proved"] == []
    found = output["characterization"]
    assert found["condition"]["lean"] == (
        "fun p => {t | G.geneOf 38 t = p.2 ∧ W.txTPM (p.1, t) ≠ 0}.ncard ≤ 1")
    assert found["known_wrong_theorems"] == [
        "Epiform.KnownWrong.sum_log1p_txTPM_eq_log1p_geneTPM_iff"]
    assert found["axioms"] == ["propext", "Classical.choice", "Quot.sound"]


def test_certificate_checksums_match_the_lean_files() -> None:
    certificate = golden_text("a4", "certificate.json")
    for name in (GENERATED, PROOF):
        assert hashlib.sha256((GOLDEN / "a4" / name).read_bytes()).hexdigest() in certificate


def test_a_proof_that_claims_the_goal_outright_is_rejected() -> None:
    """The goal itself must not be provable by restating or by a wrong proof."""
    wrong = golden_text("a4", PROOF).replace(
        "end Study.tx2gene_demo",
        "theorem goal_claim (quant : TxQuant W) (gtf : G.Gtf 38) : Goal_claim G W quant gtf := by\n"
        "  intro k _\n  rfl\n\nend Study.tx2gene_demo")
    outcome = check_lean(golden_text("a4", GENERATED), wrong, LEAN_DIR)
    assert not any(s.shape == "goal" for s in outcome.statements)
