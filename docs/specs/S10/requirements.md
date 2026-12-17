# S10 — Integração e validação TRL 4

## Objetivo
Validar em laboratório o **núcleo logístico** integrado, com evidência reproduzível, e declarar maturidade por subsistema sem transferir TRL a capacidades não exercitadas.

## Entregáveis
- `docs/VALIDATION_REPORT.md` com metodologia, instâncias, resultados positivos/negativos, limites e comando único de reprodução.
- Matriz requisitos→testes→evidências→critério de maturidade.
- Declaração TRL separada para núcleo logístico, subsistema quântico, camada de segurança e, somente se todos os componentes críticos aplicáveis forem exercitados, sistema integrado completo.
- README sem promessa de vantagem quântica.

## Componentes tecnologicamente críticos

1. **Núcleo logístico:** dados públicos com proveniência, formato de instância, matriz aplicável à trilha, solvers/baselines, QUBO se validado, verificador independente, métricas e relatório reproduzível.
2. **Capacidade quântica:** integração real em modalidade claramente identificada, incluindo híbrido/QPU somente se S08 for autorizado e executado. `neal` permanece modalidade clássica de SA em CPU.
3. **Capacidade criptográfica:** finalidade, modelo de ameaças e experimento ML-KEM/ML-DSA somente se S09 for autorizado e executado; o placeholder atual não conta como capacidade validada.

## Critérios de aceite testáveis
1. Um terceiro pode executar o comando documentado com dados/versões declaradas e obter artefatos verificáveis para o núcleo logístico.
2. O fluxo dados→matriz→solvers→verificador→métricas→relatório é exercitado em laboratório, com resultados negativos preservados.
3. Todas as métricas identificam seed, ambiente, instância, método e limitação; falhas/negativos permanecem no relatório.
4. TRL 4 do núcleo logístico só é declarado se seus componentes críticos atenderem aos critérios. Isso não declara TRL 4 para capacidade quântica ou criptográfica.
5. Se S08 ou S09 não forem executados, a respectiva capacidade fica fora da declaração de TRL 4 e não pode ser apresentada como funcionalidade validada do sistema completo.
6. O relatório não reivindica superioridade, vantagem quântica, emissão medida ou segurança produtiva sem evidência específica.

## Dependências, riscos e proprietário
- **Dependências:** S01–S07. S08 e S09 são opcionais/condicionados e não bloqueiam a avaliação do núcleo logístico; bloqueiam apenas qualquer declaração do sistema completo que inclua essas capacidades.
- **Riscos:** resultado negativo impedir TRL 4 do núcleo, ambiente não reproduzível, evidência incompleta ou extrapolação de maturidade entre subsistemas.
- **Estimativa:** 4–6 dias.
- **Ação do proprietário:** revisão final de alegações/TRL e autorização de execução em ambiente de laboratório existente.
