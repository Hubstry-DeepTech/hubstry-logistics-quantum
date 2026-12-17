# S05 — Benchmark multissolver

## Objetivo
Executar comparação científica e logística com solvers equivalentes e protocolo pré-registrado, registrando inclusive resultados negativos.

## Entregáveis
- Baselines guloso, OR-Tools, PyVRP (somente após validar licença/compatibilidade), exato pequeno e QUBO+`neal`.
- Protocolo: instâncias, seeds, orçamento, versões, hardware, critérios de viabilidade, métricas e tratamento de timeout.
- Contrato canônico de artefato de benchmark, com produtor e consumidor compatíveis; migração documentada dos dois JSONs legados de S01.
- Resultados por execução e agregados; CI roda subconjunto pequeno.

## Critérios de aceite testáveis
1. Cada resultado registra comando, commit, seed, versões, SO/hardware, instância/hash e orçamento.
2. Apenas soluções aprovadas pelo verificador entram em métricas de qualidade.
3. Timeout, erro e solução inviável ficam registrados, não descartados.
4. Trilha A usa matriz/convenções originais e gap contra BKS publicada, distinguindo-a de ótimo provado.
5. Trilha B usa melhor solução experimental/baselines, não BKS da instância alterada.
6. O produtor e todos os consumidores usam o contrato canônico ou registram incompatibilidade explicitamente; nenhum artefato legado é apresentado como resultado validado.

## Dependências, riscos e proprietário
- **Dependências:** S02 → S04 → S03; decisão de licença PyVRP. S03 é necessário para a Trilha B e preserva a ordem operacional autorizada.
- **Riscos:** custo/tempo, heterogeneidade de solvers, comparação indevida e migração incompatível dos artefatos legados.
- **Estimativa:** 5–8 dias.
- **Ação do proprietário:** aprovar orçamento computacional e licença PyVRP antes do uso; infraestrutura pesada autorizada somente fora do notebook.
