import os
import sys
from pathlib import Path
from typing import Annotated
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
def audit_spec(
    requirement: Annotated[str, typer.Option("--requirement", help="Natural-language requirement.")],
    spec: Annotated[str, typer.Option("--spec", help="Python lambda predicate, e.g. 'lambda p: len(p) >= 8'.")],
    out: Path = typer.Option(None, "--out"),
    probes: int = typer.Option(6, "--probes", min=1, max=12),
    reproducible: bool = typer.Option(False, "--reproducible"),
):
    """Audit an inline predicate without a gold oracle, using human-confirmed LLM labels."""
    from . import llm_client
    from .no_gold import audit_confirmed_labels, load_lambda_spec

    try:
        predicate = load_lambda_spec(spec)
        proposed = llm_client.propose_labeled_probes(requirement, spec, n=probes)
    except Exception as exc:
        typer.echo(f"audit-spec failed: {exc}")
        raise typer.Exit(1) from exc

    confirmed = []
    for idx, probe in enumerate(proposed, start=1):
        verdict = "ACCEPT" if probe.intended_label else "REJECT"
        typer.echo(f"\nProbe {idx}: {probe.name or 'unnamed'}")
        typer.echo(f"  inputs: {probe.inputs!r}")
        typer.echo(f"  LLM-proposed intended verdict: {verdict}")
        if probe.rationale:
            typer.echo(f"  rationale: {probe.rationale}")
        if typer.confirm("Confirm this intended label?", default=True):
            confirmed.append(probe)

    if not confirmed:
        typer.echo("No probes were confirmed; audit-spec needs at least one human-confirmed label.")
        raise typer.Exit(1)

    result = audit_confirmed_labels(requirement, "inline_spec", predicate, confirmed)
    md = render(
        result,
        requirement=requirement,
        reproducible=reproducible,
        label_source="human_confirmed_llm",
    )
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
