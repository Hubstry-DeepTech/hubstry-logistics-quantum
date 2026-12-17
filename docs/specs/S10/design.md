# S10 — Design

Uma orquestração única do **núcleo logístico** recebe manifestos de dados e versões, constrói a matriz autorizada para cada trilha, executa solvers, valida rotas independentemente, calcula métricas e emite artefatos imutáveis. `VALIDATION_REPORT.md` referencia esses artefatos por hash e apresenta negativos/limites junto dos positivos.

A fronteira de maturidade é explícita. O núcleo avaliado inclui dados/proveniência, instância/matriz, solver(es), verificador, métricas e relatório. A capacidade quântica só entra em avaliação própria após S08 autorizado e executado, distinguindo SA clássico, híbrido e QPU. A capacidade criptográfica só entra em avaliação própria após S09 autorizado e executado; o stub atual não a satisfaz. Ausência de S08/S09 não reduz evidência do núcleo, mas impede declarar sistema completo com essas capacidades como TRL 4 ou validado.

A matriz de rastreabilidade liga requisito, teste, artefato e critério de maturidade por subsistema. O README é derivado da evidência disponível, não de meta comercial, e não transfere TRL entre núcleo, quântico e segurança.
