"""E2-D: modelo de emissoes ESTIMADAS (sem KPI de reducao)."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core_layer import emissions  # noqa: E402


def test_registro_valido_e_fator_por_litro():
    doc = emissions.load_factors()
    emissions.validate_factors(doc)
    assert emissions.kg_co2_per_liter(doc, "diesel") == pytest.approx(74100 * 43.0 * 0.84 / 1e6)
    assert emissions.kg_co2_per_liter(doc, "diesel") == pytest.approx(2.6765, abs=1e-3)


def test_estimativa_ordenada_rotulada_e_sem_reducao():
    est = emissions.estimate(100.0, "van_diesel")
    c = est["co2_fossil_kg_estimated"]
    assert c["low"] < c["central"] < c["high"]
    assert est["kind"].startswith("ESTIMADO") and est["limitations"]
    assert est["fuel_l_estimated"]["central"] == pytest.approx(12.0)
    assert not any("reduc" in k.lower() for k in est)
    assert emissions.estimate(0.0)["co2_fossil_kg_estimated"]["central"] == 0.0


def test_entradas_invalidas():
    with pytest.raises(ValueError):
        emissions.estimate(-1.0)
    with pytest.raises(ValueError):
        emissions.estimate(1.0, load_fraction=1.5)
