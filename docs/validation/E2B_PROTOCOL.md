# E2-B — Protocolo pré-registrado (Trilha A)

Arquivo executável: [`benchmarks/protocol_e2b.json`](../../benchmarks/protocol_e2b.json) (id `e2b-trackA-v1`). Foi fixado **antes** da primeira execução; nenhum parâmetro foi ajustado depois de ver resultados. O SHA-256 do protocolo vai em cada resultado (`run.protocol_sha256`).

## Escopo
- **Trilha A**: CVRPLIB, matriz e arredondamento originais (EUC_2D → `nint`), gap contra a **BKS publicada**. BKS ≠ ótimo comprovado. A Trilha B (LoggiBUD/OSRM) não entra neste documento.
- Instâncias (hash fixado em `data_layer/sources.py`): A-n32-k5 (31 clientes), P-n16-k8 (15), X-n101-k25 (100).
- Seeds: 1–5 para solvers estocásticos; solvers determinísticos rodam uma vez (seed 1).
- **Viabilidade**: sempre o verificador independente (`core_layer/verifier.py`), frota ilimitada (convenção CVRPLIB). Solvers que exigem número de veículos recebem um teto técnico (`fleet_cap` = ⌈1,5·kmin⌉+3, limitado a n), não pontuado.
- Nenhuma amostra é reparada. Timeouts, erros, inviáveis e itens pulados viram linhas do resultado.

## Solvers
| id | grupo | descrição | orçamento |
|---|---|---|---|
| `greedy_nn` | baseline | vizinho mais próximo com capacidade | determinístico |
| `ortools_gls_10s` | baseline | OR-Tools Routing, PATH_CHEAPEST_ARC + Guided Local Search | 10 s (determinístico) |
| `pyvrp_hgs_10s` | baseline | PyVRP (HGS), mesma matriz inteira | 10 s × 5 seeds |
| `cpsat_60s` | exato | CP-SAT (circuito múltiplo); “ótimo” só se status `optimal` | 60 s |
| `decomp_seeded_qubo_sa` | qubo_decomposed | decomposição `seeded_growth` → QUBO por posições (S04) em cada cluster → SA clássico (`dwave-neal`) → decodificador estrito → verificador | 200 leituras × 1000 varreduras por cluster, 5 seeds |

## Ablação mínima
| id | o que isola |
|---|---|
| `abl_sweep_qubo_sa` | método de agrupamento: varredura angular |
| `abl_random_qubo_sa` | controle negativo: agrupamento aleatório capacitado |
| `abl_seeded_exact_seq` | mesmos clusters, sequência exata por permutação (limite superior do que o QUBO+SA poderia alcançar naqueles clusters) |
| `abl_seeded_nn_seq` | mesmos clusters, vizinho mais próximo |
| `abl_global_qubo_no_decomposition` | **sem** decomposição: um QUBO global com K = nº de rotas da BKS (pulado se N > 5000 variáveis) |

## Escolha do método de agrupamento (padrão: `seeded_growth`)
Cluster-first/route-second com um veículo por cluster. `seeded_growth` semeia no cliente não atribuído mais distante do depósito e agrega o mais próximo (distância da matriz a qualquer membro) enquanto cabe na capacidade e no tamanho máximo (8 clientes, o que limita o QUBO por cluster a ~80 variáveis). Foi escolhido por usar **só a matriz**, portanto vale igualmente na Trilha A (matriz original) e na B (matriz OSRM, sem depender de geometria euclidiana), e por ser determinístico. A varredura angular (Gillett–Miller) é a alternativa clássica e fica na ablação; o agrupamento aleatório é o controle negativo. A escolha é justificativa de projeto, não resultado: a ablação existe para testá-la.

## Ambiente e reprodução
Roda somente no GitHub Actions (workflow **E2-B Benchmark**, timeout 55 min). Comando único: `python benchmark.py --protocol benchmarks/protocol_e2b.json --out results.json`. Hardware, versões dos pacotes, commit e run id ficam no próprio resultado (contrato `hlq.benchmark-results/1`).

## Protocolo exploratório de sensibilidade (pós-hoc)
[`benchmarks/protocol_e2b_sensitivity.json`](../../benchmarks/protocol_e2b_sensitivity.json) (id `e2b-sensitivity-v1`) foi escrito **depois** de ver o primeiro resultado do protocolo v1 (o QUBO decomposto com clusters de até 8 clientes não produziu amostra viável em A-n32-k5 e X-n101-k25). Ele varia o tamanho máximo do cluster (4, 6) e o número de varreduras do SA (1000, 10000) e compara com a sequência exata nos mesmos clusters. É exploratório: **não substitui nem reinterpreta o v1**, e os dois são publicados.

## Segundo protocolo exploratório (pós-hoc): sem termo de capacidade no QUBO
[`benchmarks/protocol_e2b_nocap.json`](../../benchmarks/protocol_e2b_nocap.json) (id `e2b-nocap-v1`). O protocolo de sensibilidade mostrou que reduzir o cluster (4 clientes) e aumentar as varreduras (10.000) **não** tornou o QUBO viável em A-n32-k5 e X-n101-k25. Hipótese formulada a seguir: a causa é o termo de capacidade com folga (faixa dinâmica de coeficientes: demandas até 30, C = 100, folga de 7 bits, penalidade grande), não o tamanho do cluster. Teste: `capacity_mode="none"`, que omite o termo e a folga e só é construído quando a soma das demandas cabe na capacidade (os clusters da decomposição garantem isso; o verificador continua checando). O modo foi validado por enumeração completa (E1–E3) em F1 e F2b antes do uso (`tests/test_s04_equivalence.py`) e a construção é recusada quando a capacidade limitaria (F3).

## Registro de alteração do executor após o primeiro run
Depois do primeiro run do v1, o executor passou a calcular o número de variáveis do QUBO global pela fórmula do S04 *antes* de montá-lo (antes, ele construía o modelo de 50.102 variáveis da X-n101-k25 e só então o pulava, gastando ~1 min por semente). Isso não altera nenhum resultado; o protocolo v1 permanece idêntico.
