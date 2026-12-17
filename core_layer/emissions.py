"""
Estimativa de emissoes (E2-C): distancia -> combustivel -> CO2 fossil, por perfil
de veiculo e combustivel, com fatores, fontes, unidades e hipoteses declarados em
config/emission_factors.json.

Regras:
  * tudo aqui e ESTIMADO; nada e medido. O resultado traz banda low/central/high
    (sensibilidade do consumo) e a lista de limitacoes;
  * escopo: CO2 FOSSIL no veiculo. CH4 e N2O nao entram (nao e CO2e completo);
  * reducao de distancia NAO e reducao medida de emissao: nao ha linha de base
    nem percentual de reducao neste modulo;
  * todo fator tem fonte/tipo (publicado ou hipotese). A carga so entra se a
    hipotese de uplift for ativada (padrao 0, sem fonte).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

DEFAULT_PATH = Path(__file__).resolve().parents[1] / "config" / "emission_factors.json"
SCHEMA = "hlq.emission-factors/1"

LIMITATIONS = (
    "Estimativa, nao medicao: consumo por perfil e HIPOTESE de cenario (sem modelo de veiculo).",
    "Somente CO2 fossil no veiculo; CH4 e N2O nao incluidos (nao e CO2e completo); sem ciclo de vida.",
    "Combustiveis tratados como 100% fosseis (sem biodiesel/etanol); densidade e hipotese do projeto.",
    "Fatores IPCC 2006 (Tier 1) sao padroes globais, nao fatores nacionais medidos.",
    "Distancia menor nao e emissao menor medida: este modulo nao calcula reducao nem linha de base.",
)


class EmissionConfigError(ValueError):
    """Registro de fatores incompleto ou inconsistente."""


def load_factors(path: Path = DEFAULT_PATH) -> Dict[str, Any]:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_factors(doc)
    return doc


def validate_factors(doc: Dict[str, Any]) -> None:
    if doc.get("schema") != SCHEMA:
        raise EmissionConfigError(f"schema deve ser {SCHEMA}")
    for key in ("version", "scope", "units", "fuels", "vehicle_profiles"):
        if key not in doc:
            raise EmissionConfigError(f"secao ausente: {key}")
    for name, fuel in doc["fuels"].items():
        for fld in ("ef_kg_co2_per_tj", "ncv_tj_per_gg", "density_kg_per_l"):
            item = fuel.get(fld)
            if not isinstance(item, dict) or not isinstance(item.get("value"), (int, float)) or item["value"] <= 0:
                raise EmissionConfigError(f"{name}.{fld}: valor positivo obrigatorio")
            for meta in ("kind", "source"):
                if not item.get(meta):
                    raise EmissionConfigError(f"{name}.{fld}: '{meta}' obrigatorio")
        if "url" not in fuel["ef_kg_co2_per_tj"] or "url" not in fuel["ncv_tj_per_gg"]:
            raise EmissionConfigError(f"{name}: fatores publicados exigem url")
    for name, prof in doc["vehicle_profiles"].items():
        if prof.get("fuel") not in doc["fuels"]:
            raise EmissionConfigError(f"{name}: combustivel desconhecido")
        c = prof.get("consumption_l_per_100km", {})
        if not all(isinstance(c.get(k), (int, float)) and c[k] > 0 for k in ("low", "central", "high")):
            raise EmissionConfigError(f"{name}: consumo low/central/high obrigatorio")
        if not (c["low"] <= c["central"] <= c["high"]):
            raise EmissionConfigError(f"{name}: esperado low <= central <= high")
        if not c.get("kind") or not c.get("source"):
            raise EmissionConfigError(f"{name}: consumo exige kind e source")
        if prof.get("load_uplift_at_full_load", {}).get("value", 0.0) < 0:
            raise EmissionConfigError(f"{name}: uplift de carga nao pode ser negativo")


def kg_co2_per_liter(doc: Dict[str, Any], fuel: str) -> float:
    f = doc["fuels"][fuel]
    return (f["ef_kg_co2_per_tj"]["value"] * f["ncv_tj_per_gg"]["value"]
            * f["density_kg_per_l"]["value"] / 1e6)


def estimate(
    distance_km: float,
    profile: str = "van_diesel",
    *,
    factors: Optional[Dict[str, Any]] = None,
    load_fraction: float = 0.0,
) -> Dict[str, Any]:
    """Estima combustivel e CO2 fossil para ``distance_km`` com o perfil dado."""
    if distance_km < 0:
        raise ValueError("distancia negativa")
    if not 0.0 <= load_fraction <= 1.0:
        raise ValueError("load_fraction deve estar em [0, 1]")
    doc = factors or load_factors()
    prof = doc["vehicle_profiles"][profile]
    fuel = prof["fuel"]
    uplift = prof.get("load_uplift_at_full_load", {}).get("value", 0.0) * load_fraction
    per_l = kg_co2_per_liter(doc, fuel)
    cons = prof["consumption_l_per_100km"]
    fuel_l = {k: distance_km * cons[k] / 100.0 * (1.0 + uplift) for k in ("low", "central", "high")}
    return {
        "kind": "ESTIMADO (nao medido)",
        "profile": profile,
        "fuel": fuel,
        "factors_version": doc["version"],
        "distance_km": distance_km,
        "fuel_l_estimated": fuel_l,
        "co2_fossil_kg_estimated": {k: v * per_l for k, v in fuel_l.items()},
        "kg_co2_per_l": per_l,
        "assumptions": {
            "consumption_l_per_100km": {k: cons[k] for k in ("low", "central", "high")},
            "consumption_kind": cons["kind"],
            "density_kg_per_l": doc["fuels"][fuel]["density_kg_per_l"]["value"],
            "density_kind": doc["fuels"][fuel]["density_kg_per_l"]["kind"],
            "load_uplift_applied": uplift,
        },
        "limitations": list(LIMITATIONS),
    }
