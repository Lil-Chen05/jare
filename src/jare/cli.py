import os
import sys
from pathlib import Path
import typer
from . import audit as run_audit, load_task
from .report_writer import render

# The CLI evaluates user-supplied task modules (e.g. `tasks.passwords`) that live in
# the caller's working directory, not inside the installed `jare` package. Make CWD
# importable so `import tasks.foo` resolves whether the user is at the repo root or
# in their own benchmark dir.
_cwd = os.getcwd()
if _cwd not in sys.path:
    sys.path.insert(0, _cwd)

app = typer.Typer(add_completion=False)

@app.command()
def audit(task_module: str, candidate: str,
          out: Path = typer.Option(None, "--out"),
          reproducible: bool = typer.Option(False, "--reproducible"),
          repair: bool = typer.Option(False, "--repair")):
    """Audit a candidate spec from a task module (e.g. tasks.passwords)."""
    task = load_task(task_module)
    result = run_audit(task, candidate)
    if repair:
        from .llm_client import suggest_repair, available
        if available():
            result.repair_text = suggest_repair(task, result)
    md = render(result, requirement=task.requirement, reproducible=reproducible)
    if out:
        out.write_text(md)
    else:
        typer.echo(md)

@app.command()
def benchmark(out: Path = typer.Option(Path("benchmark/results.csv"), "--out"),
              baseline: bool = typer.Option(False, "--baseline")):
    """Run all task modules through the engine and (optionally) the LLM baseline."""
    from .benchmark_runner import run_all
    run_all(out, baseline)
