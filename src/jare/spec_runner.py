from typing import Callable

def run_predicate(pred: Callable[..., object], inputs: tuple) -> bool | None:
    """Run pred(*inputs). Returns bool, or None on any exception."""
    try:
        return bool(pred(*inputs))
    except Exception:
        return None
