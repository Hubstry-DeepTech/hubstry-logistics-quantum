# S04 — Validação matemática do QUBO

## Objetivo
Demonstrar correção em instâncias pequenas antes de escala: equivalência entre problema, QUBO e solução decodificada, com verificação independente de viabilidade.

## Entregáveis
- Modelo exato de referência (CP-SAT, HiGHS ou enumeração) para casos pequenos.
- Verificador independente de cobertura, unicidade, capacidade, depósito, rota e, quando aplicável, janelas de tempo.
- Testes de equivalência QUBO↔problema, calibração de penalidades e contraexemplos/regressões.
- Relatório de limitações e casos onde a equivalência não é demonstrada.

## Critérios de aceite testáveis
1. O verificador rejeita omissão, duplicação, excesso de capacidade, rota desconexa e violação de janela.
2. Em conjunto pequeno enumerável, solução QUBO válida tem o mesmo objetivo/convenções da referência ou a divergência é falha explícita.
3. Penalties são derivados/documentados; não há coeficientes não usados.
4. CVRP e VRPTW têm modelos/validadores distintos; janelas nunca são descartadas.
5. Nenhum benchmark de escala começa sem regressões verdes de correção.

## Dependências, riscos e proprietário
- **Dependências:** S02; S03 apenas para instâncias da Trilha B.
- **Riscos:** formulação atual pode exigir reescrita substancial; solver exato pode expor inviabilidade.
- **Estimativa:** 5–8 dias.
- **Ação do proprietário:** aprovar a formulação-alvo ao fim da especificação; não requer serviço externo.
