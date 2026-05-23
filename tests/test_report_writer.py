from pathlib import Path
from jare import audit, load_task
from jare.report_writer import render

GOLDEN = Path(__file__).parent / "golden" / "passwords_under.md"

def test_report_matches_golden():
    task = load_task("tasks.passwords")
    a = audit(task, "under")
    rendered = render(a, requirement=task.requirement, reproducible=True)
    if not GOLDEN.exists():
        GOLDEN.parent.mkdir(parents=True, exist_ok=True)
        GOLDEN.write_text(rendered)
        raise AssertionError("Golden file written; re-run to confirm stability.")
    assert rendered == GOLDEN.read_text()

def test_unauditable_section_always_rendered():
    task = load_task("tasks.passwords")
    a = audit(task, "good")
    md = render(a, requirement="x", reproducible=True)
    assert "Unauditable requirements" in md
