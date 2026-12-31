"""Indicators: stored data holds, and the checks catch what they should. No network."""
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from leyes_mx import indicators as ind  # noqa: E402


def test_stored_data():
    errors, _ = ind.validate()
    assert not errors, errors


def test_checks_catch_errors():
    inpc = ind.load("inpc")
    gap = copy.deepcopy(inpc)
    del gap["valores"]["2020-05"]
    assert any("continua" in e for e in ind.check(gap))
    typo = copy.deepcopy(inpc)
    typo["valores"]["2020-05"] = "160.162"
    assert any("2020-05" in e for e in ind.check(typo))
    wages = ind.load("salario-minimo")
    wages["valores"]["2027"]["general"]["diario"] = "384.12"
    assert any("365" in e for e in ind.check(wages))
    uma = ind.load("uma")
    uma["valores"]["2026"]["mensual"] = "3566.23"
    assert ind.check(uma)


def test_dof_table_ignores_years_in_the_text():
    text = "conforme a la nueva base, desde 2018 como sigue: 1969 1970 Enero 0.011594842385 0.012197614897 Febrero 0.011636457742 0.012196179885 1971 Enero 0.012798957579 Cabe destacar"
    assert ind.parse_dof_inpc(text) == {"1969-01": "0.011594842385", "1970-01": "0.012197614897", "1969-02": "0.011636457742",
                                        "1970-02": "0.012196179885", "1971-01": "0.012798957579"}


def test_next_period():
    assert ind.next_period("2025-12") == "2026-01" and ind.next_period("2026-01") == "2026-02"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
