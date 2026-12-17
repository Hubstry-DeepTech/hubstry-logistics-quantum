# E2-B — Resultados do benchmark multissolver (Trilha A)

**Fonte dos números:** workflow *E2-B Benchmark* no GitHub Actions, run [`50106406185`](https://github.com/Hubstry-DeepTech/hubstry-logistics-quantum/actions/runs/50106406185) (commit `04f0bb3950`, Python 3.11.18, Intel Xeon Platinum 8573C, 4 vCPU; versões em `run.versions` de cada JSON). Dados: `results/benchmark_results.json` (protocolo `e2b-trackA-v1`), `results/sensitivity_results.json` e `results/nocap_results.json` (exploratórios, pós-hoc). Contrato `hlq.benchmark-results/1`; protocolo e justificativas em [E2B_PROTOCOL.md](E2B_PROTOCOL.md). Os JSONs versionados guardam as rotas só da melhor execução por solver; o artifact do run tem todas.

Escopo: Trilha A (CVRPLIB, matriz original, gap contra BKS publicada). BKS **não** é ótimo comprovado. O “ótimo” só aparece quando o CP-SAT devolve `optimal` na própria execução. Instâncias: A-n32-k5, P-n16-k8 e a menor X (X-n101-k25), do espelho MIT com SHA-256 fixado. Cinco sementes para solvers estocásticos. Cada resultado vem de **uma** execução do protocolo.

## Conclusões (o que os números mostram e o que não mostram)

1. **Os solvers clássicos vencem.** PyVRP e OR-Tools alcançam a BKS em A-n32-k5 e P-n16-k8 (gap 0,00 %). Em X-n101-k25, PyVRP chega a 0,00 % (melhor) / 0,23 % (média) e OR-Tools a 5,68 %. O CP-SAT prova o ótimo só em P-n16-k8 (450, `optimal`, 5,6 s); em A-n32-k5 e X-n101-k25 estoura os 60 s com gaps de 9,18 % e 15,78 %.
2. **QUBO decomposto + SA clássico, protocolo pré-registrado: resultado negativo.** Só P-n16-k8 foi viável (5/5; gap 7,33 % melhor, 9,24 % médio, contra 0,00 % dos clássicos e 6,22 % da sequência exata nos mesmos clusters). Em A-n32-k5 e X-n101-k25: **0/5 viáveis**, porque clusters ficaram sem nenhuma amostra viável (4 de 5 clusters em A; 5–6 de 27 em X). A fração média de leituras viáveis foi ≈ 3 % (A), ≈ 6 % (X) e ≈ 32 % (P).
3. **Ablação.** (a) O agrupamento pesa muito: em P-n16-k8, `seeded_growth` 7,33 %/9,24 % (melhor/média), varredura 21,11 %/28,93 %, aleatório 23,78 %/30,27 %. (b) Nos mesmos clusters, a sequência exata (6,22 %) supera o QUBO+SA, que supera o vizinho mais próximo (10,00 %). (c) Sem decomposição, o QUBO global não produziu nenhuma leitura viável: 0 de 50 leituras em P-n16-k8 (N = 560 variáveis) e em A-n32-k5 (N = 2.275); em X-n101-k25 (N = 50.102) foi pulado pelo limite de 5.000.
4. **Sensibilidade (pós-hoc).** Clusters menores (4, 6) e 10.000 varreduras **não** tornaram A e X viáveis (0/5); com 10.000 varreduras, a fração média de leituras viáveis ficou entre 2,4 % e 10,7 %.
5. **Sem termo de capacidade no QUBO (pós-hoc, hipótese testada depois de ver 2 e 4).** O termo de capacidade com folga (demandas até 30, C = 100, 7 bits, penalidade grande) é a causa da inviabilidade: omitindo-o (capacidade garantida pela decomposição e checada pelo verificador), **54/54 execuções ficaram viáveis**. A qualidade, porém, piora com o tamanho do cluster: com ≤ 4 clientes o QUBO+SA iguala a sequência exata (A: 1175 = 1175; P: 478 = 478; X: 31.908 vs 31.902), mas com 6–8 clientes fica bem pior (A, s8: melhor 1219 / média 1356,6 contra 878 exato; X, s8: 34.544 / 35.303 contra 31.610).
6. **Nenhuma configuração QUBO+SA ficou perto dos solvers clássicos.** O melhor gap QUBO+SA foi 6,22 % em P-n16-k8 (igual à sequência exata dos mesmos clusters), 49,87 % em A-n32-k5 e 15,65 % em X-n101-k25 (modo sem capacidade, clusters de 4). Isto não indica vantagem quântica; também não indica uma limitação do hardware quântico, pois nada quântico foi executado.

## Limitações e cuidados
- Três instâncias e cinco sementes; sem intervalos de confiança. SA com 200 leituras × 1.000 varreduras por cluster (e as variações pós-hoc), sem ajuste fino; penalidade `(n+K)·max(d)+1` do S04. Outros orçamentos ou penalidades podem mudar os números.
- Os protocolos de sensibilidade e sem capacidade são **pós-hoc**: foram escritos depois de ver resultados, rotulados como exploratórios e não substituem o protocolo v1.
- Solvers limitados por tempo variam entre execuções e máquinas: PyVRP em X-n101-k25 (melhor / média de 5 sementes) deu 27.595 / 27.658,6 (run 50099536183, Intel Xeon 8573C), 27.610 / 27.678,8 (run 50102759264, AMD EPYC 7763) e 27.591 / 27.655,2 (run citado, Intel). O QUBO decomposto com `neal` e semente fixa deu resultados idênticos nos três runs (ex.: P-n16-k8, 483 / 491,6).
- E-n22-k4 estava no escopo original, mas não existe no espelho usado; ficou de fora, sem substituição silenciosa.
- Frota ilimitada (convenção CVRPLIB); OR-Tools, PyVRP e CP-SAT receberam o teto técnico `fleet_cap`, não pontuado.
- Tempos incluem a decomposição e a montagem do QUBO; não são comparáveis entre solvers de arquiteturas diferentes (C++ vs Python).
- Trilha B (LoggiBUD/OSRM) e emissões ficam para o E2-C.

## Reprodução
Workflow *E2-B Benchmark* (GitHub Actions; `workflow_dispatch` ou PR que toque `hlq_bench/`, `core_layer/`, `benchmarks/`). Equivalente local, em ambiente autorizado: `python benchmark.py --protocol benchmarks/protocol_e2b.json --out results.json`.

## Tabelas completas (geradas por `tools/e2b_summary.py` a partir dos JSONs)

###### Protocolo `e2b-trackA-v1`

commit `04f0bb3950` | run `50106406185` | 421.77 s | Python 3.11.18 | INTEL(R) XEON(R) PLATINUM 8573C (4 vCPU)

versoes: numpy 2.4.6, vrplib 2.2.0, ortools 9.15.6755, pyvrp 0.14.1, dimod 0.12.24, dwave-neal 0.6.0

##### A-n32-k5 (n=31, C=100, BKS=784 [BKS])

| grupo | solver | exec | viaveis | melhor | media | melhor gap % | gap medio % | tempo medio s | timeouts | erros |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| baseline | greedy_nn | 1 | 1 | 1145 | 1145.00 | 46.05 | 46.05 | 0.00 | 0 | 0 |
| baseline | ortools_gls_10s | 1 | 1 | 784 | 784.00 | 0.00 | 0.00 | 10.00 | 0 | 0 |
| baseline | pyvrp_hgs_10s | 5 | 5 | 784 | 784.00 | 0.00 | 0.00 | 10.00 | 0 | 0 |
| exact | cpsat_60s | 1 | 1 | 856 | 856.00 | 9.18 | 9.18 | 60.01 | 1 | 0 |
| qubo_decomposed | decomp_seeded_qubo_sa | 5 | 0 | - | - | - | - | 1.29 | 0 | 0 |
| ablation | abl_sweep_qubo_sa | 5 | 0 | - | - | - | - | 1.18 | 0 | 0 |
| ablation | abl_random_qubo_sa | 5 | 0 | - | - | - | - | 1.11 | 0 | 0 |
| ablation | abl_seeded_exact_seq | 1 | 1 | 878 | 878.00 | 11.99 | 11.99 | 0.05 | 0 | 0 |
| ablation | abl_seeded_nn_seq | 1 | 1 | 969 | 969.00 | 23.60 | 23.60 | 0.00 | 0 | 0 |
| ablation | abl_global_qubo_no_decomposition | 5 | 0 | - | - | - | - | 11.02 | 0 | 0 |

##### P-n16-k8 (n=15, C=35, BKS=450 [BKS])

| grupo | solver | exec | viaveis | melhor | media | melhor gap % | gap medio % | tempo medio s | timeouts | erros |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| baseline | greedy_nn | 1 | 1 | 497 | 497.00 | 10.44 | 10.44 | 0.00 | 0 | 0 |
| baseline | ortools_gls_10s | 1 | 1 | 450 | 450.00 | 0.00 | 0.00 | 10.00 | 0 | 0 |
| baseline | pyvrp_hgs_10s | 5 | 5 | 450 | 450.00 | 0.00 | 0.00 | 10.00 | 0 | 0 |
| exact | cpsat_60s | 1 | 1 | 450 | 450.00 | 0.00 | 0.00 | 5.59 | 0 | 0 |
| qubo_decomposed | decomp_seeded_qubo_sa | 5 | 5 | 483 | 491.60 | 7.33 | 9.24 | 0.29 | 0 | 0 |
| ablation | abl_sweep_qubo_sa | 5 | 5 | 545 | 580.20 | 21.11 | 28.93 | 0.30 | 0 | 0 |
| ablation | abl_random_qubo_sa | 5 | 5 | 557 | 586.20 | 23.78 | 30.27 | 0.30 | 0 | 0 |
| ablation | abl_seeded_exact_seq | 1 | 1 | 478 | 478.00 | 6.22 | 6.22 | 0.00 | 0 | 0 |
| ablation | abl_seeded_nn_seq | 1 | 1 | 495 | 495.00 | 10.00 | 10.00 | 0.00 | 0 | 0 |
| ablation | abl_global_qubo_no_decomposition | 5 | 0 | - | - | - | - | 0.63 | 0 | 0 |

##### X-n101-k25 (n=100, C=206, BKS=27591 [BKS])

| grupo | solver | exec | viaveis | melhor | media | melhor gap % | gap medio % | tempo medio s | timeouts | erros |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| baseline | greedy_nn | 1 | 1 | 41944 | 41944.00 | 52.02 | 52.02 | 0.00 | 0 | 0 |
| baseline | ortools_gls_10s | 1 | 1 | 29159 | 29159.00 | 5.68 | 5.68 | 10.00 | 0 | 0 |
| baseline | pyvrp_hgs_10s | 5 | 5 | 27591 | 27655.20 | 0.00 | 0.23 | 10.02 | 0 | 0 |
| exact | cpsat_60s | 1 | 1 | 31944 | 31944.00 | 15.78 | 15.78 | 60.11 | 1 | 0 |
| qubo_decomposed | decomp_seeded_qubo_sa | 5 | 0 | - | - | - | - | 2.52 | 0 | 0 |
| ablation | abl_sweep_qubo_sa | 5 | 0 | - | - | - | - | 2.13 | 0 | 0 |
| ablation | abl_random_qubo_sa | 5 | 0 | - | - | - | - | 2.12 | 0 | 0 |
| ablation | abl_seeded_exact_seq | 1 | 1 | 31610 | 31610.00 | 14.57 | 14.57 | 0.03 | 0 | 0 |
| ablation | abl_seeded_nn_seq | 1 | 1 | 31973 | 31973.00 | 15.88 | 15.88 | 0.00 | 0 | 0 |
| ablation | abl_global_qubo_no_decomposition | 5 | 0 | - | - | - | - | 0.00 | 0 | 0 |

Execucoes inviaveis/sem solucao: 45 de 90.

###### Protocolo `e2b-sensitivity-v1`

commit `04f0bb3950` | run `50106406185` | 348.76 s | Python 3.11.18 | INTEL(R) XEON(R) PLATINUM 8573C (4 vCPU)

versoes: numpy 2.4.6, vrplib 2.2.0, ortools 9.15.6755, pyvrp 0.14.1, dimod 0.12.24, dwave-neal 0.6.0

##### A-n32-k5 (n=31, C=100, BKS=784 [BKS])

| grupo | solver | exec | viaveis | melhor | media | melhor gap % | gap medio % | tempo medio s | timeouts | erros |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| sensitivity | sens_exact_s4 | 1 | 1 | 1175 | 1175.00 | 49.87 | 49.87 | 0.00 | 0 | 0 |
| sensitivity | sens_qubo_s4_sw1000 | 5 | 0 | - | - | - | - | 0.69 | 0 | 0 |
| sensitivity | sens_qubo_s4_sw10000 | 5 | 0 | - | - | - | - | 6.31 | 0 | 0 |
| sensitivity | sens_exact_s6 | 1 | 1 | 985 | 985.00 | 25.64 | 25.64 | 0.00 | 0 | 0 |
| sensitivity | sens_qubo_s6_sw1000 | 5 | 0 | - | - | - | - | 0.96 | 0 | 0 |
| sensitivity | sens_qubo_s6_sw10000 | 5 | 0 | - | - | - | - | 9.15 | 0 | 0 |

##### P-n16-k8 (n=15, C=35, BKS=450 [BKS])

| grupo | solver | exec | viaveis | melhor | media | melhor gap % | gap medio % | tempo medio s | timeouts | erros |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| sensitivity | sens_exact_s4 | 1 | 1 | 478 | 478.00 | 6.22 | 6.22 | 0.00 | 0 | 0 |
| sensitivity | sens_qubo_s4_sw1000 | 5 | 5 | 483 | 491.60 | 7.33 | 9.24 | 0.29 | 0 | 0 |
| sensitivity | sens_qubo_s4_sw10000 | 5 | 5 | 488 | 493.80 | 8.44 | 9.73 | 2.65 | 0 | 0 |
| sensitivity | sens_exact_s6 | 1 | 1 | 478 | 478.00 | 6.22 | 6.22 | 0.00 | 0 | 0 |
| sensitivity | sens_qubo_s6_sw1000 | 5 | 5 | 483 | 491.60 | 7.33 | 9.24 | 0.29 | 0 | 0 |
| sensitivity | sens_qubo_s6_sw10000 | 5 | 5 | 488 | 493.80 | 8.44 | 9.73 | 2.64 | 0 | 0 |

##### X-n101-k25 (n=100, C=206, BKS=27591 [BKS])

| grupo | solver | exec | viaveis | melhor | media | melhor gap % | gap medio % | tempo medio s | timeouts | erros |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| sensitivity | sens_exact_s4 | 1 | 1 | 31902 | 31902.00 | 15.62 | 15.62 | 0.00 | 0 | 0 |
| sensitivity | sens_qubo_s4_sw1000 | 5 | 0 | - | - | - | - | 2.10 | 0 | 0 |
| sensitivity | sens_qubo_s4_sw10000 | 5 | 0 | - | - | - | - | 19.74 | 0 | 0 |
| sensitivity | sens_exact_s6 | 1 | 1 | 32191 | 32191.00 | 16.67 | 16.67 | 0.00 | 0 | 0 |
| sensitivity | sens_qubo_s6_sw1000 | 5 | 0 | - | - | - | - | 2.38 | 0 | 0 |
| sensitivity | sens_qubo_s6_sw10000 | 5 | 0 | - | - | - | - | 22.53 | 0 | 0 |

Execucoes inviaveis/sem solucao: 40 de 66.

###### Protocolo `e2b-nocap-v1`

commit `04f0bb3950` | run `50106406185` | 30.06 s | Python 3.11.18 | INTEL(R) XEON(R) PLATINUM 8573C (4 vCPU)

versoes: numpy 2.4.6, vrplib 2.2.0, ortools 9.15.6755, pyvrp 0.14.1, dimod 0.12.24, dwave-neal 0.6.0

##### A-n32-k5 (n=31, C=100, BKS=784 [BKS])

| grupo | solver | exec | viaveis | melhor | media | melhor gap % | gap medio % | tempo medio s | timeouts | erros |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| sensitivity | nocap_qubo_s4_sw1000 | 5 | 5 | 1175 | 1180.20 | 49.87 | 50.54 | 0.41 | 0 | 0 |
| sensitivity | nocap_exact_s4 | 1 | 1 | 1175 | 1175.00 | 49.87 | 49.87 | 0.00 | 0 | 0 |
| sensitivity | nocap_qubo_s6_sw1000 | 5 | 5 | 1267 | 1289.80 | 61.61 | 64.52 | 0.55 | 0 | 0 |
| sensitivity | nocap_exact_s6 | 1 | 1 | 985 | 985.00 | 25.64 | 25.64 | 0.00 | 0 | 0 |
| sensitivity | nocap_qubo_s8_sw1000 | 5 | 5 | 1219 | 1356.60 | 55.48 | 73.04 | 0.66 | 0 | 0 |
| sensitivity | nocap_exact_s8 | 1 | 1 | 878 | 878.00 | 11.99 | 11.99 | 0.05 | 0 | 0 |

##### P-n16-k8 (n=15, C=35, BKS=450 [BKS])

| grupo | solver | exec | viaveis | melhor | media | melhor gap % | gap medio % | tempo medio s | timeouts | erros |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| sensitivity | nocap_qubo_s4_sw1000 | 5 | 5 | 478 | 478.00 | 6.22 | 6.22 | 0.14 | 0 | 0 |
| sensitivity | nocap_exact_s4 | 1 | 1 | 478 | 478.00 | 6.22 | 6.22 | 0.00 | 0 | 0 |
| sensitivity | nocap_qubo_s6_sw1000 | 5 | 5 | 478 | 478.00 | 6.22 | 6.22 | 0.15 | 0 | 0 |
| sensitivity | nocap_exact_s6 | 1 | 1 | 478 | 478.00 | 6.22 | 6.22 | 0.00 | 0 | 0 |
| sensitivity | nocap_qubo_s8_sw1000 | 5 | 5 | 478 | 478.00 | 6.22 | 6.22 | 0.14 | 0 | 0 |
| sensitivity | nocap_exact_s8 | 1 | 1 | 478 | 478.00 | 6.22 | 6.22 | 0.00 | 0 | 0 |

##### X-n101-k25 (n=100, C=206, BKS=27591 [BKS])

| grupo | solver | exec | viaveis | melhor | media | melhor gap % | gap medio % | tempo medio s | timeouts | erros |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| sensitivity | nocap_qubo_s4_sw1000 | 5 | 5 | 31908 | 31955.20 | 15.65 | 15.82 | 1.22 | 0 | 0 |
| sensitivity | nocap_exact_s4 | 1 | 1 | 31902 | 31902.00 | 15.62 | 15.62 | 0.00 | 0 | 0 |
| sensitivity | nocap_qubo_s6_sw1000 | 5 | 5 | 34260 | 34758.20 | 24.17 | 25.98 | 1.33 | 0 | 0 |
| sensitivity | nocap_exact_s6 | 1 | 1 | 32191 | 32191.00 | 16.67 | 16.67 | 0.00 | 0 | 0 |
| sensitivity | nocap_qubo_s8_sw1000 | 5 | 5 | 34544 | 35303.40 | 25.20 | 27.95 | 1.38 | 0 | 0 |
| sensitivity | nocap_exact_s8 | 1 | 1 | 31610 | 31610.00 | 14.57 | 14.57 | 0.03 | 0 | 0 |

Execucoes inviaveis/sem solucao: 0 de 54.
