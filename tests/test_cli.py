from typer.testing import CliRunner
from jare.models import LabeledProbe
from jare.cli import app

runner = CliRunner()

def test_audit_writes_report(tmp_path):
    out = tmp_path / "r.md"
    result = runner.invoke(app, ["audit", "tasks.passwords", "under",
                                  "--out", str(out), "--reproducible"])
    assert result.exit_code == 0, result.stdout
    text = out.read_text()
    assert "UNDERCONSTRAINED" in text
    for rid in ("R2", "R3", "R5", "R6"):
        assert rid in text

def test_audit_spec_uses_human_confirmed_llm_labels(monkeypatch):
    def fake_proposer(requirement, spec_source, *, n=6):
        return [
            LabeledProbe(
                inputs=("abcdefgh",),
                intended_label=False,
                name="missing_digit",
                rationale="A password without a digit should be rejected.",
            ),
            LabeledProbe(
                inputs=("abc12345",),
                intended_label=True,
                name="basic_valid",
                rationale="A long password with letters and digits should be accepted.",
            ),
        ]

    monkeypatch.setattr("jare.llm_client.propose_labeled_probes", fake_proposer)

    result = runner.invoke(
        app,
        [
            "audit-spec",
            "--requirement",
            "Passwords must be at least 8 characters and contain a digit.",
            "--spec",
            "lambda p: len(p) >= 8",
            "--reproducible",
        ],
        input="y\ny\n",
    )

    assert result.exit_code == 0, result.stdout
    assert "UNDERCONSTRAINED" in result.stdout
    assert "missing_digit" in result.stdout
    assert "Candidate verdict: ACCEPT" in result.stdout
    assert "Intended verdict: REJECT (under-constraint)" in result.stdout
    assert (
        "Labels in this report were proposed by an LLM and confirmed by a human (you), "
        "not by a trusted oracle."
    ) in result.stdout

def test_audit_spec_requires_at_least_one_confirmed_probe(monkeypatch):
    def fake_proposer(requirement, spec_source, *, n=6):
        return [
            LabeledProbe(
                inputs=("abcdefgh",),
                intended_label=False,
                name="missing_digit",
                rationale="A password without a digit should be rejected.",
            )
        ]

    monkeypatch.setattr("jare.llm_client.propose_labeled_probes", fake_proposer)

    result = runner.invoke(
        app,
        [
            "audit-spec",
            "--requirement",
            "Passwords must be at least 8 characters and contain a digit.",
            "--spec",
            "lambda p: len(p) >= 8",
        ],
        input="n\n",
    )

    assert result.exit_code != 0
    assert "No probes were confirmed" in result.stdout
