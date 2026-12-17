# S04 — Resultados da validação matemática do QUBO

Fonte dos números: `python tools/s04_validate.py` → [`s04_results.json`](s04_results.json) (comando, versões e tempos registrados no JSON). Execução usada aqui: Python 3.11.15, numpy 2.4.6, OR-Tools 9.15.6755, dimod 0.12.24, Linux x86_64; 3,1 s no total. Derivação: [S04_FORMULATION.md](S04_FORMULATION.md). Testes: `tests/test_s04_*.py`.

## Resultado
**A formulação corrigida passou nos critérios E1, E2 e E3 nas quatro instâncias enumeradas por completo.** Isso vale somente para essas quatro instâncias minúsculas (≤ 22 variáveis). Não há alegação de desempenho, escala, vantagem quântica ou de qualidade de solução em instâncias reais.

Critérios (enumeração completa de todas as 2ᴺ configurações, sem amostragem):
* **E1** as configurações consistentes (todas as penalidades nulas) decodificam, pelo decodificador estrito e pelo verificador independente, exatamente no conjunto de **todas** as soluções viáveis da referência exata, e sua energia é igual ao custo;
* **E2** os mínimos globais do QUBO são exatamente os ótimos do modelo exato, e a energia mínima é igual ao custo ótimo;
* **E3** `min E(inviável) > min E(viável)` (empate seria falha). "Viável" = decodificador estrito aceita **e** verificador independente aceita.

| Instância | n | K | C | P | N | termos quad. | Pen | configurações | ótimo exato | viáveis / ótimos | mín. do QUBO | configs / soluções no mínimo | configs consistentes | min E viável | min E inviável | margem |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| F1-n3-K1-asym | 3 | 1 | 7 | 3 | 15 | 83 | 29 | 32.768 | 12 | 6 / 1 | 12 | 1 / 1 | 6 | 12 | 39 | 27 |
| F2-n2-K2-cap-binds | 2 | 2 | 5 | 1 | 12 | 26 | 25 | 4.096 | 18 | 1 / 1 | 18 | 4 / 1 | 4 | 18 | 32 | 14 |
| F2b-n2-K2-share | 2 | 2 | 7 | 2 | 18 | 64 | 25 | 262.144 | 11 | 3 / 1 | 11 | 2 / 1 | 6 | 11 | 32 | 21 |
| F3-n3-K2-sym-N22 | 3 | 2 | 5 | 2 | 22 | 104 | 31 | 4.194.304 | 18 | 4 / 2 | 18 | 8 / 2 | 16 | 18 | 40 | 22 |

Cada mínimo global decodifica numa solução aceita pelo verificador. A energia mínima coincide com o custo ótimo (F1: 12 conferido à mão pelas 6 permutações, com custos 12, 15, 16, 18, 20, 21). Mais configurações que soluções no mínimo = degenerescência esperada (simetria de veículos e código de folga não único; ver S04_FORMULATION §6). A enumeração por força bruta (referência exata) foi confirmada pelo **OR-Tools CP-SAT** nas quatro instâncias (ótimos 12, 18, 11 e 18).

## Controles negativos (a validação consegue falhar)
| Variante | Instância | Resultado | Evidência |
|---|---|---|---|
| penalidade insuficiente (`penalty=1`) | F1 | **falha** E2 e E3 | mínimo global do QUBO = 3 (< ótimo 12), configuração inviável (omissão) |
| penalidade insuficiente (`penalty=1`) | F3 | **falha** E2 e E3 | mínimo global = 3 (< ótimo 18), omissão |
| capacidade como igualdade, sem folga | F2b | **falha** E1, E2, E3 | 0 configurações consistentes; mínimo 72 ≠ ótimo 11 |
| capacidade como igualdade, sem folga | F3 | **falha** E1, E2, E3 | 0 configurações consistentes; mínimo 52 ≠ ótimo 18 |
| capacidade como igualdade, sem folga | F1 | **passa (falso positivo)** | a demanda total é 7 = C: a igualdade coincide com a desigualdade |

O último caso é uma limitação registrada: uma única instância não basta; é preciso instâncias em que o veículo não fecha a capacidade (F2b e F3).

## Formulação legada (contraexemplo)
Enumeração exata (dimod `ExactSolver`) do BQM legado em 6 variáveis (3 clientes, 2 veículos, capacidade legada 20, mesma matriz de F3): o **único** mínimo global (energia −2041) atribui **todos os clientes aos dois veículos**. O verificador independente rejeita (`DUPLICATION`). O decodificador legado sobrescreve a atribuição e produz um resultado aparentemente completo (reparo silencioso). Teste: `tests/test_s04_legacy_counterexample.py` (pulado se `dimod` não estiver instalado).

## Correção do simulated annealing legado
Bug: ao aceitar por Metropolis uma transição pior, `current_energy` não recebia `new_energy`. O teste de regressão `tests/test_sa_state_update.py` falhou **antes** da correção (sementes 8 e 30, entre 40) e passa **depois**. A correção não muda o consumo do gerador de números aleatórios; a trajetória pode mudar porque a referência de energia agora é correta. Nenhum resultado histórico foi regenerado.

## Limites e o que não foi feito
* Somente 4 instâncias minúsculas (≤ 22 variáveis). Sem benchmark, sem comparação de qualidade, sem sampler (neal/QPU) rodado sobre a nova formulação.
* O pipeline do MVP (`run_mvp.py`, `benchmark.py`) **ainda usa a formulação legada**; a nova ainda não foi integrada (S05+).
* A penalidade `Pen = (n+K)·max(d)+1` é suficiente e conservadora; seu impacto em annealing e a escala (`N = O(K·n²)`) não foram avaliados.
* VRPTW: o verificador cobre janelas, mas o QUBO cobre somente CVRP. Instâncias CVRPLIB/LoggiBUD reais não foram usadas (ver `S02_NOTES.md`).
* Os testes com OR-Tools e dimod só rodam onde esses pacotes estão instalados (CI: Python 3.11).
