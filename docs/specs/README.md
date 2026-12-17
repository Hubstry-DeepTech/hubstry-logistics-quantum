# Planejamento pós-S00

Estas especificações são planejamento, não autorização de implementação. S01 está **em revisão** no PR próprio; S02–S10 permanecem em **HOLD** até revisão externa e merge manual do proprietário. Cada sprint requer branch e PR próprios; não há push direto para `main`, merge automático, uso de segredos ou serviço pago sem autorização humana.

## Sequência operacional autorizada

`S00 → S01 → S02 → S04 → S03 → S05 → S06 → S07 → S08/S09 (condicionados) → S10`

S04 precede S03 para provar a correção do núcleo em instâncias pequenas e matrizes originais antes de introduzir matriz viária. S08 e S09 só podem iniciar após S07, são independentes entre si e exigem as autorizações próprias descritas nas respectivas specs.

| Ordem | Sprint | Escopo | Estado |
|---:|---|---|---|
| 1 | S01 | Integridade documental e saneamento | Concluído (merge #5) |
| 2 | S02 | Dados e proveniência | Concluído (Etapa 1 #6; dados oficiais E2-A #8) |
| 3 | S04 | Validação matemática QUBO | Concluído na Etapa 1 (merge #7) |
| 4 | S03 | Matriz viária OSRM | Em revisão (PR #10; Trilha B, OSRM local no Actions)|
| 5 | S05 | Benchmark multissolver | Em revisão (Etapa 2, PR E2-B; Trilha A) |
| 6 | S06 | Decomposição e escalabilidade | Em revisão (Etapa 2, PR E2-B; ablação mínima) |
| 7 | S07 | Modelagem ambiental | Em revisão (PR #10; emissões ESTIMADAS, sem KPI de redução) |
| 8 | S08 | Computação quântica real | HOLD, condicionada |
| 8 | S09 | Criptografia pós-quântica | HOLD, condicionada |
| 9 | S10 | Integração e validação TRL 4 | Em revisão (PR #10; `docs/validation/VALIDATION_REPORT.md`) |

Cada diretório contém `requirements.md`, `design.md` e `tasks.md`.
## Compatibilidade Python e ciclo de vida

Por decisão do proprietário em 17/12/2026, a versão mínima requerida passa a ser **Python 3.11**. Python 3.8, 3.9 e 3.10 chegaram ao fim de suporte; o Dockerfile já usa `python:3.11-slim`. A CI mantém `ubuntu-latest`, com `fail-fast: false`, e executa Python 3.11 e 3.15. Os jobs de ambas as versões passaram na execução `50060890526` do PR S01; compatibilidade futura só deve ser declarada após novos jobs aprovados.

A versão mínima deve ser revista antes do fim do suporte oficial do Python 3.11, previsto para outubro de 2027. Esta regra não cria automação adicional.

### Pendências registradas

- ~~S02: rótulos de proveniência~~ feito na Etapa 1.
- ~~S04: formulação QUBO e atualização de estado do SA~~ feito na Etapa 1.
- ~~S05: contrato canônico, unificação dos JSONs, dashboard~~ feito no E2-B (`hlq_bench/`, `docs/legacy/`).
- ~~E2-C: matriz viária OSRM, emissões estimadas, Trilha B~~ feito no PR #10 (instância derivada de OSM; LoggiBUD inacessível, limitação registrada).
