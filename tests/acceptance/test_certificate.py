"""Record and Lean outcome to certificate (spec M7, M9, P16; interfaces section 7)."""

import json

import pytest

from epiform.verify import LeanOutcome, Origin, ProvedStatement, RowsCovered, build_certificate

from .conftest import CASES, GOLDEN, golden_text

STANDARD = ("Classical.choice", "Quot.sound", "propext")
# Where Lean says the three standard axioms are declared (added with the certificate's `origins`).
STANDARD_ORIGINS = (
    Origin("propext", "axiom", "Init.Core", "lean"),
    Origin("Classical.choice", "axiom", "Init.Prelude", "lean"),
    Origin("Quot.sound", "axiom", "Init.Prelude", "lean"),
)
ROWS = (
    RowsCovered(
        goal="Study.tx2gene_demo.Goal_claim",
        of="(Study.tx2gene_demo.t_with_columns G W quant gtf).dom",
        lean=(
            "fun (k' : Sample × G.GeneId 38) => ∃ (k : Sample × G.TxId 38),"
            " True ∧ (k.1, G.geneOf 38 k.2) = k'"
        ),
    ),
)
OUTCOMES = {
    "a1": LeanOutcome(
        ok=True,
        output="",
        statements=(
            ProvedStatement(
                name="Study.tx2gene_demo.goal_claim",
                shape="goal",
                goal="Study.tx2gene_demo.Goal_claim",
                condition=None,
                meaning_theorems=("Epiform.RnaMolecules.groupSum_txTPM_eq_geneTPM",),
                known_wrong_theorems=(),
                axioms=STANDARD,
                origins=(
                    Origin("Study.tx2gene_demo.goal_claim", "theorem",
                           "Study_tx2gene_demo_Proof", "proof-file"),
                    Origin("Study.tx2gene_demo.Goal_claim", "definition",
                           "Study_tx2gene_demo", "generated-file"),
                    Origin("Epiform.RnaMolecules.groupSum_txTPM_eq_geneTPM", "theorem",
                           "Epiform.Domain.Rna.Tpm", "epiform-library"),
                    *STANDARD_ORIGINS,
                ),
            ),
        ),
        failed_definition=None,
        rows_covered=ROWS,
    ),
    "a2": LeanOutcome(
        ok=True,
        output="",
        statements=(
            ProvedStatement(
                name="Study.tx2gene_demo.claim_characterized",
                shape="characterizes",
                goal=None,
                condition=(
                    "fun p => {t | G.geneOf 38 t = p.2}.ncard = 1"
                    " ∨ W.geneTPM (G.geneOf 38) p = 0"
                ),
                meaning_theorems=(),
                known_wrong_theorems=("Epiform.KnownWrong.log1p_mean_txTPM_eq_log1p_geneTPM_iff",),
                axioms=STANDARD,
                origins=(
                    Origin("Study.tx2gene_demo.claim_characterized", "theorem",
                           "Study_tx2gene_demo_Proof", "proof-file"),
                    Origin("Epiform.KnownWrong.log1p_mean_txTPM_eq_log1p_geneTPM_iff", "theorem",
                           "Epiform.Domain.Rna.Tpm", "epiform-library"),
                    *STANDARD_ORIGINS,
                ),
            ),
        ),
        failed_definition=None,
        rows_covered=ROWS,
    ),
    "a3": LeanOutcome(
        ok=False,
        output=(GOLDEN / "a3" / "lean_output.txt").read_text(encoding="utf-8"),
        statements=(),
        failed_definition="t_join",
        rows_covered=(),
    ),
}


def proof_text(case: str) -> str | None:
    path = GOLDEN / case / "lean" / "Study_tx2gene_demo_Proof.lean"
    return path.read_text(encoding="utf-8") if path.exists() else None


@pytest.mark.parametrize("case", sorted(CASES))
def test_certificate_equals_golden(case: str) -> None:
    certificate = build_certificate(
        golden_text(case, "run.jsonld"),
        golden_text(case, "lean/Study_tx2gene_demo.lean"),
        proof_text(case),
        OUTCOMES[case],
    )
    assert certificate == json.loads(golden_text(case, "certificate.json"))


@pytest.mark.parametrize("case,verdict", [("a1", "certified"), ("a2", "contingent"), ("a3", "failed")])
def test_verdict(case: str, verdict: str) -> None:
    certificate = build_certificate(
        golden_text(case, "run.jsonld"),
        golden_text(case, "lean/Study_tx2gene_demo.lean"),
        proof_text(case),
        OUTCOMES[case],
    )
    assert json.dumps(certificate).count(f'"verdict": "{verdict}"') == 1
