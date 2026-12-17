# S00 — Avaliação conservadora de TRL

Escala adaptada NASA/ISO 16290 para software: TRL 1 (princípios observados), 2 (conceito formulado), 3 (prova de conceito experimental), 4 (componentes críticos integrados e validados funcionalmente em laboratório com evidência reproduzível). A existência de código, tarefas concluídas ou interface não eleva TRL por si só.

| Subsistema | TRL atual | Justificativa baseada em evidência | O que falta para TRL 4 |
|---|---:|---|---|
| Núcleo logístico | **2** | Há conceito e código de SA/BQM, mas a revisão demonstra cobertura/capacidade/rota inválidas. Smoke tests não demonstram correção. | dados com proveniência, matriz da trilha, modelos validados por instâncias pequenas/exato, verificador independente, métricas e relatório reproduzíveis |
| Subsistema quântico | **2** | BQM e `neal` opcional existem; `neal` é simulador clássico. Não há solver híbrido/QPU, embedding, metadados ou execução real. | integração e execução autorizada, com modalidade e metadados explícitos; isso não presume vantagem quântica |
| Camada de segurança | **1** | O próprio código declara stub didático. Não há KEM/DSA reais, AEAD, gestão de chaves ou canal seguro. | modelo de ameaças, biblioteca experimental indicada, testes de interoperabilidade e limites de produção documentados |
| Sistema integrado completo | **2** | Pipeline local encadeia dados CSV, Haversine, solver, KPI e stub. Dados são estáticos, dashboard diverge e controles não são operacionais. | núcleo logístico validado e, se incluídas no escopo do sistema completo, capacidades quântica e criptográfica exercitadas separadamente |

## Fronteira de maturidade para S10

S10 avaliará como componentes tecnologicamente críticos do **núcleo logístico**: dados e proveniência, formato de instância, matriz aplicável, solvers, verificador independente, métricas e relatório reproduzível. Esse núcleo poderá ser declarado TRL 4 somente se todos eles forem integrados e validados funcionalmente em laboratório com dados públicos realistas e comando reproduzível. Superioridade competitiva não é requisito.

Capacidade quântica e camada criptográfica são subsistemas distintos. Se S08 ou S09 não forem executados, a capacidade correspondente fica fora da declaração de TRL 4, não pode ser apresentada como funcionalidade validada e não recebe TRL por transferência do núcleo. Consequentemente, não se declara TRL 4 do sistema completo com essas capacidades ausentes/não validadas.

## Declarações proibidas no estado S00

Não declarar TRL 4 ou 5 do sistema, redução real de emissões, QPU integrada, vantagem quântica, segurança PQC ou prontidão produtiva.
