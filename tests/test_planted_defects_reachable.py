import importlib
import pytest
from jare import audit

TASK_MODULES = [
    "tasks.passwords", "tasks.usernames", "tasks.email_allowlist",
    "tasks.url_allowlist", "tasks.path_sanitizer", "tasks.role_access",
    "tasks.token_expiry", "tasks.rate_limit", "tasks.session_timeout",
]


@pytest.mark.parametrize("module_path", TASK_MODULES)
def test_each_planted_defect_is_reachable(module_path):
    task = importlib.import_module(module_path).TASK
    for cs in task.candidates:
        if cs.expected_diagnosis == "good":
            continue
        result = audit(task, cs.name)
        has_disagreement = bool(result.violated_under or result.violated_over)
        assert has_disagreement, (
            f"{module_path}/{cs.name}: planted defect unreachable by probe set. "
            f"diagnosis={result.diagnosis}, n_probes={result.n_probes}")
