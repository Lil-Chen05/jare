from typer.testing import CliRunner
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
