from jare.benchmark_runner import _print_summary


def test_summary_omits_localization_column(capsys):
    rows = [
        {
            "task": "sample",
            "candidate": "good",
            "expected": "good",
            "jare_correct": "True",
            "jare_localized": "False",
            "baseline_correct": "True",
        }
    ]

    _print_summary(rows)

    out = capsys.readouterr().out
    assert "JARE correct" in out
    assert "Baseline correct" in out
    assert "JARE localized" not in out
    assert "localized" not in out.lower()
