# Modelo de emissões ESTIMADAS (E2-D)

Substitui o KPI legado de "redução de emissões" do MVP (`core_layer/sustainability_calc.py`, agora marcado LEGACY e não usado pelo MVP). Implementação: `core_layer/emissions.py`; registro de fatores: `config/emission_factors.json`.

## O que é calculado

`CO2 fóssil (kg) = distância (km) × consumo (L/100 km) / 100 × kg CO2 por litro`, com
`kg CO2/L = EF (kg CO2/TJ) × PCI (TJ/Gg) × densidade (kg/L) / 1e6`.

Resultado sempre rotulado **ESTIMADO (não medido)**, em faixa baixa/central/alta de consumo.

## Fatores, fontes e natureza

| Parâmetro | Valor | Unidade | Natureza | Fonte |
|---|---|---|---|---|
| EF diesel (Gas/Diesel Oil) | 74 100 | kg CO2/TJ | fator publicado (IPCC 2006, Tier 1) | IPCC 2006 GL, Vol. 2, Cap. 3, Tab. 3.2.1; valor conferido no Reg. (UE) 601/2012, Anexo VI |
| PCI diesel | 43,0 | TJ/Gg | fator publicado (IPCC 2006) | IPCC 2006 GL, Vol. 2, Cap. 1, Tab. 1.2; idem Reg. 601/2012 |
| Densidade diesel | 0,84 (0,815–0,850) | kg/L | **hipótese do projeto** | sem fonte verificada |
| EF gasolina | 69 300 | kg CO2/TJ | fator publicado (IPCC) | idem |
| PCI gasolina | 44,3 | TJ/Gg | fator publicado (IPCC) | idem |
| Consumo `van_diesel` | 9 / 12 / 15 | L/100 km | **hipótese de cenário** (central herdado do código legado, sem fonte) | nenhuma |
| Consumo `motorcycle_gasoline` | 2,0 / 2,5 / 3,5 | L/100 km | **hipótese de cenário** | nenhuma |
| Acréscimo por carga | 0 (desativado) | – | sem dado | – |

Derivado: diesel ≈ 2,6765 kg CO2/L (testado em `tests/test_e2c_emissions.py`).

## Limites

- Só CO2 fóssil de combustão no veículo. CH4 e N2O fora: **não é CO2e completo**. Sem ciclo de vida, sem biocombustível, sem medição.
- Os fatores IPCC foram conferidos no trecho público do Regulamento (UE) 601/2012; o PDF primário do IPCC não pôde ser aberto no ambiente. Conferência contra o PDF primário permanece pendente.
- Consumo e densidade são hipóteses; o resultado é proporcional à distância e **não** prova redução de emissões. Não há linha de base: o projeto não declara percentual de redução nem progresso contra metas da UE.
- Redução de distância entre dois solvers não é redução medida de emissões.
