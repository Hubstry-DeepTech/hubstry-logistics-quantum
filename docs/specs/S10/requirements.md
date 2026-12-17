# S10 — Integração e validação TRL 4

## Objetivo
Integrar criticamente dados, matriz, solvers, verificador, métricas e relatório em ambiente de laboratório reproduzível, declarando TRL por subsistema.

## Entregáveis
- `docs/VALIDATION_REPORT.md` com metodologia, instâncias, resultados positivos/negativos, limites e comando único de reprodução.
- Matriz requisitos→testes→evidências→critério de maturidade.
- Declaração TRL separada para núcleo, quântico, segurança e sistema integrado.
- README sem promessa de vantagem quântica.

## Critérios de aceite testáveis
1. Um terceiro pode executar o comando documentado com dados/versões declaradas e obter artefatos verificáveis.
2. Fluxo dados→matriz→solvers→verificador→métricas→relatório é exercitado em laboratório.
3. Todas as métricas identificam seed, ambiente, instância, método e limitação; falhas/negativos permanecem no relatório.
4. TRL 4 só é declarado para subsistema que atende critérios; TRL do núcleo não se estende ao quântico não exercitado.
5. O relatório não reivindica superioridade, vantagem quântica, emissão medida ou segurança produtiva sem evidência específica.

## Dependências, riscos e proprietário
- **Dependências:** S01–S07; S08/S09 somente se autorizados e executados.
- **Riscos:** resultado negativo impedir TRL 4, ambiente não reproduzível e evidência incompleta.
- **Estimativa:** 4–6 dias.
- **Ação do proprietário:** revisão final de alegações/TRL e autorização de execução em ambiente de laboratório existente.
