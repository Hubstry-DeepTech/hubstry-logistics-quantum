# S06 — Decomposição e escalabilidade

## Objetivo
Avaliar se clusterização capacitada e QUBO por cluster trazem benefício mensurável, sob protocolo de ablação.

## Entregáveis
- Estratégia de clusterização que respeite capacidade e preserve rastreabilidade.
- Pipeline de subproblemas, reconciliação e verificação global.
- Experimentos de ablação para decomposição, formulação e seleção de solver.

## Critérios de aceite testáveis
1. Cada cluster respeita capacidade ou é rejeitado/reparado de forma registrada.
2. A solução reunida passa no mesmo verificador global de S04.
3. Cada comparação mantém instância, matriz, seeds e orçamento equivalentes.
4. Relatório mostra distribuições de qualidade, viabilidade e tempo, inclusive ausência de benefício.
5. Nenhuma conclusão de vantagem é feita sem melhora mensurada e reproduzível.

## Dependências, riscos e proprietário
- **Dependências:** S04 e S05.
- **Riscos:** clusterização mascara custo global, piora soluções ou cria viabilidade falsa.
- **Estimativa:** 4–7 dias.
- **Ação do proprietário:** aprovar orçamento de experimentos em ambiente autorizado.
