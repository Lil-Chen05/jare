import pytest
from jare import llm_client, load_task

def test_available_false_when_no_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert llm_client.available() is False

def test_baseline_judge_raises_offline(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    task = load_task("tasks.passwords")
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        llm_client.baseline_judge(task, task.candidates[0])

def test_suggest_repair_raises_offline(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    # Construct a minimal SpecAudit to pass to suggest_repair.
    from jare import audit
    task = load_task("tasks.passwords")
    a = audit(task, "under")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        llm_client.suggest_repair(task, a)
