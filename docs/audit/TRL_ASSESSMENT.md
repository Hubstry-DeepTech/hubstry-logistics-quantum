# S00 — Avaliação conservadora de TRL

Escala adaptada NASA/ISO 16290 para software: TRL 1 (princípios observados), 2 (conceito formulado), 3 (prova de conceito experimental), 4 (componentes críticos integrados e validados funcionalmente em laboratório com evidência reproduzível). A existência de código, tarefas concluídas ou interface não eleva TRL por si só.

| Subsistema | TRL atual | Justificativa baseada em evidência | O que falta para TRL 4 |
|---|---:|---|---|
| Núcleo de otimização | **2** | Há conceito e código de SA/BQM, mas a revisão demonstra cobertura/capacidade/rota inválidas. Smoke tests não demonstram correção. | modelo validado por instâncias pequenas/exato, verificador independente, protocolo e resultados reproduzíveis em dados públicos realistas |
| Subsistema quântico | **2** | BQM e `neal` opcional existem; `neal` é simulador clássico. Não há solver híbrido/QPU, embedding, metadados ou execução real. | integração e execução autorizada, com modalidade e metadados explícitos; isso não presume vantagem quântica |
| Camada de segurança | **1** | O próprio código declara stub didático. Não há KEM/DSA reais, AEAD, gestão de chaves ou canal seguro. | modelo de ameaças, biblioteca experimental indicada, testes de interoperabilidade e limites de produção documentados |
| Sistema integrado | **2** | Pipeline local encadeia dados CSV, Haversine, solver, KPI e stub. Dados são estáticos, dashboard diverge e controles não são operacionais. | integração dados→matriz→solvers→verificador→métricas→relatório, validada em laboratório e reproduzível por terceiros |

## Critério de TRL 4 a aplicar em S10

O núcleo integrado só pode declarar TRL 4 quando os componentes críticos estiverem integrados e funcionalmente validados em ambiente de laboratório com dados públicos realistas e comando reproduzível. Superioridade competitiva não é requisito. Se o subsistema quântico não for exercitado, o TRL do núcleo não se estende a ele.

## Declarações proibidas no estado S00

Não declarar TRL 4 ou 5 do sistema, redução real de emissões, QPU integrada, vantagem quântica, segurança PQC ou prontidão produtiva.
