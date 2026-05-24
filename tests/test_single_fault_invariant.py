import importlib
import pytest

TASK_MODULES = [
    "tasks.passwords", "tasks.usernames", "tasks.email_allowlist",
    "tasks.url_allowlist", "tasks.path_sanitizer", "tasks.role_access",
    "tasks.token_expiry", "tasks.rate_limit", "tasks.session_timeout",
]


@pytest.mark.parametrize("module_path", TASK_MODULES)
def test_authored_negative_probes_are_single_fault(module_path):
    task = importlib.import_module(module_path).TASK
    for p in task.authored_probes:
        if p.tag is None:
            continue
        results = {rid: c(*p.inputs) for rid, c in task.clauses.items()}
        target_ok = (results[p.tag] is False)
        others_ok = all(v for rid, v in results.items() if rid != p.tag)
        assert target_ok and others_ok, (
            f"{module_path}: probe {p.name!r} tagged {p.tag} is not single-fault. "
            f"Per-clause results: {results}")
