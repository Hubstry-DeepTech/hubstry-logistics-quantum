# S07 — Modelagem ambiental

## Objetivo
Separar cálculo de distância de estimativas de consumo/CO₂e e de futura medição, eliminando inferências ambientais não sustentadas.

## Entregáveis
- Modelo com parâmetros por veículo, combustível, consumo, carga e fator de emissão.
- Catálogo de fontes com unidade, escopo, hipótese e limitação.
- Saídas distintas: distância calculada, consumo estimado, CO₂e estimado e CO₂e medido.

## Critérios de aceite testáveis
1. Cada saída contém método e unidade e não se apresenta estimativa como medição.
2. Fatores possuem fonte/versionamento; falta de fonte resulta em “não medido”/erro explícito.
3. Alterar tipo de veículo/combustível altera apenas parâmetros pertinentes e é testado.
4. Relatório afirma que redução de distância não prova redução de emissões.
5. Nenhum percentual de redução é exibido sem baseline definida, dados e reprodução.

## Dependências, riscos e proprietário
- **Dependências:** S03/S05 para distâncias validadas.
- **Riscos:** fatores variam por país/escopo, dados de frota ausentes e interpretação indevida.
- **Estimativa:** 3–5 dias.
- **Ação do proprietário:** aprovar fontes/fatores e qualquer alegação externa; não requer conta paga.
