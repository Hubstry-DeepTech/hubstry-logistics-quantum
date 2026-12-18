# IQM-01 — Algoritmo Quântico de Otimização Aproximada (QAOA) offline, rodada 2

## Objetivo e escopo

O IQM-01 verifica, apenas em simulação local, se o QUBO (Quadratic Unconstrained Binary Optimization, otimização binária quadrática sem restrições) validado no S04 pode alimentar QAOA de profundidade p=1 nas instâncias F0 e F1, e registra o veredito pré-registrado para a elegibilidade ao IQM-02 (primeira execução em QPU, Quantum Processing Unit). Usa só o perfil local `IQMFakeGarnet`. Não houve hardware, créditos, credenciais ou serviço quântico remoto. O pré-registro (commit `3da63b73206b662ff2980ed8150d3d2a15f385a4`) não foi alterado nesta rodada.

## O que foi e não foi feito

Foram feitos: conversão QUBO→Ising, grade 64×64 de ângulos em vetor de estado sem ruído, transpilação com cinco sementes, simulação com ruído (3×4.000 medições por circuito), controle de ângulos aleatórios, baseline de simulated annealing (SA) interno, H1, H2, portão e diagnósticos de ruído D1 a D3. Não foram feitos: execução em QPU, IQM-01b, IQM-02, ajuste de penalidade ou novas instâncias.

## Desvio da execução

A execução anterior (run 50294090960) tinha um defeito em `noiseless_probabilities`: os índices eram `np.uint32`, e `1 - 2*bit` resultava em 4294967295 em vez de −1 quando o bit valia 1. As energias de Ising do simulador de vetor de estado ficaram erradas, e a seleção dos pares `oracle_P_opt` e `energy` foi feita sobre esse simulador. Correção: índices e `z` em `np.int64` (com verificação de tipo). O teste E8 compara o simulador NumPy com o `Statevector` do Qiskit; ele falhou no código antigo (run 50310050854) e passa no corrigido. Os artefatos antigos foram preservados em `invalidated-run-50294090960/` (ver o `README.md` da pasta). Segundo desvio, descoberto durante a correção: `IQMFakeBackend.run` repassa só `shots` ao simulador e descarta `seed_simulator`, então as sementes de ruído pré-registradas (101, 202, 303) não eram aplicadas e as contagens com ruído da execução invalidada não são reproduzíveis por semente. Agora a simulação usa o mesmo `AerSimulator` com o modelo de ruído do `IQMFakeGarnet` e passa a semente (função `run_noisy`; teste E9 de reprodutibilidade). Isso torna efetivas as sementes pré-registradas e não as altera. Esta execução usa o mesmo `preregistration.json`; critérios, limiares, sementes, grade e família de hipóteses não mudaram.

## Aceite de engenharia (E1 a E8)

O workflow executa os testes antes do experimento, e o gerador só roda se `pytest` retornar sucesso. Portanto E1 (equivalência QUBO–Ising), E2 (decodificação e verificador nos ótimos), E3 (multiplicidade `m` e `p0`), E4 (ordem dos bits, inclusive após transpilação), E5 (estado uniforme com γ=β=0), E6 (busca estática de termos proibidos), E7 (guarda de sockets do Python) e E8 (simulador NumPy contra Qiskit, caso analítico e instâncias reais) passaram nesta execução, assim como E9 (sementes da simulação com ruído efetivas, teste adicional desta rodada). A guarda cobre conexões feitas pelo Python, não é isolamento integral de rede no sistema operacional (código nativo ou subprocessos podem contorná-lo).

## Registro científico

A seleção `oracle_P_opt` é uma calibração orientada por oráculo: usa o ótimo conhecido e não estaria disponível num problema real. H2 compara pipelines completos de execução (ângulos, transpilação, layout e ruído) e não isola o efeito dos ângulos. Alfa por teste: 0,0025.

| Instância | m | p0 | P(ótimo) sem ruído (oracle) | P(ótimo) com ruído (oracle) | H1 p-valor | H1 | H2 p-valor | H2 |
|---|--:|--:|--:|--:|--:|:--|--:|:--|
| F0 | 1 | 0.015625 | 0.0907 | 0.0958 | < 1e-300 (abaixo do limite numérico) | passa | 0.999 | não passa |
| F1 | 1 | 0.000244141 | 0.0112 | 0.0095 | 2.13e-135 | passa | 1.23e-18 | passa |

Pares escolhidos na grade (índices γ, β): F0: oracle (5, 56), energy (3, 56); F1: oracle (10, 41), energy (5, 55).

### Comparação oracle × energy × controle × SA — F0

| Circuito | P(ótimo) | Wilson 95% | Viáveis | Gap médio (viáveis) | CZ | Prof. 2q | Prof. total |
|---|--:|:--|--:|--:|--:|--:|--:|
| oracle_P_opt | 0.0958 | [0.0906, 0.1011] | 18.32% | 1.9090 | 34 | 30 | 55 |
| energy | 0.1047 | [0.0994, 0.1104] | 20.35% | 1.9410 | 34 | 30 | 54 |
| controle confirmatório | 0.1083 | [0.1029, 0.1140] | 22.77% | 2.0966 | 34 | 30 | 55 |
| SA interno (12.000 leituras) | 0.6294 | [0.6207, 0.6380] | 99.73% | 1.4756 | n/a | n/a | n/a |

### Comparação oracle × energy × controle × SA — F1

| Circuito | P(ótimo) | Wilson 95% | Viáveis | Gap médio (viáveis) | CZ | Prof. 2q | Prof. total |
|---|--:|:--|--:|--:|--:|--:|--:|
| oracle_P_opt | 0.0095 | [0.0079, 0.0114] | 4.08% | 4.7178 | 145 | 100 | 181 |
| energy | 0.0075 | [0.0061, 0.0092] | 4.03% | 4.7624 | 145 | 100 | 181 |
| controle confirmatório | 0.0015 | [0.0009, 0.0024] | 1.25% | 6.1667 | 145 | 100 | 181 |
| SA interno (12.000 leituras) | 0.2623 | [0.2545, 0.2703] | 99.88% | 4.0573 | n/a | n/a | n/a |

## Limitação do modelo de ruído

### Achado: a métrica decodificada e a referência p0 não medem a mesma coisa

O `P(ótimo)` pré-registrado das medições conta qualquer bitstring que `decode_strict` e o verificador aceitam com o custo ótimo. `decode_strict` lê somente as variáveis `x` e ignora as de ocupação `u`; assim, várias configurações de N bits decodificam para a mesma rota ótima. A referência `p0 = m / 2^N` conta a configuração exata de N bits que minimiza o QUBO, a mesma noção usada na grade sem ruído. Por isso uma distribuição uniforme, sem nenhuma informação do problema, já tem `P(ótimo)` decodificado maior que `p0`. Nada disto altera H1, H2 ou o portão, que seguem a regra pré-registrada; são métricas exploratórias adicionais (pós-hoc, não confirmatórias).

| Instância | N | p0 (configuração exata) | Uniforme sob a métrica decodificada | Razão | D2 decodificada | D2 configuração exata |
|---|--:|--:|--:|--:|--:|--:|
| F0 | 6 | 0.015625 | 0.0625 (4 de 64) | 4.0× | 0.06333 | 0.01825 |
| F1 | 12 | 0.000244141 | 0.00195312 (8 de 4096) | 8.0× | 0.00308 | 0.00008 |

### Diagnósticos D1, D2 e D3 (exploratórios, descritivos)

Mesmo layout físico do circuito oracle de cada instância, 12.000 medições por circuito, sem teste confirmatório.

| Instância | Circuito | P(ótimo) decodificada | P(configuração exata) | p0 | 5 bitstrings mais frequentes (frequência) |
|---|---|--:|--:|--:|---|
| F0 | D1 só medição | 0.00083 | 0.00000 | 0.015625 | 000000 (0.857), 001000 (0.024), 000010 (0.024), 100000 (0.022), 010000 (0.022) |
| F0 | D2 Hadamard | 0.06333 | 0.01825 | 0.015625 | 000011 (0.019), 111001* (0.018), 100010 (0.018), 001010 (0.018), 011010 (0.017) |
| F0 | D3 QAOA + inverso | 0.02233 | 0.00100 | 0.015625 | 000000 (0.388), 000010 (0.065), 000001 (0.055), 000100 (0.045), 100000 (0.038) |
| F1 | D1 só medição | 0.00000 | 0.00000 | 0.000244141 | 000000000000 (0.737), 010000000000 (0.023), 000000001000 (0.023), 000000000100 (0.022), 100000000000 (0.020) |
| F1 | D2 Hadamard | 0.00308 | 0.00008 | 0.000244141 | 011001001001 (0.002), 100010100011 (0.002), 000101100001 (0.001), 000110011000 (0.001), 010001011000 (0.001) |
| F1 | D3 QAOA + inverso | 0.00150 | 0.00000 | 0.000244141 | 000000000000 (0.017), 000000000100 (0.007), 000000000010 (0.007), 000000000001 (0.007), 000000001000 (0.006) |

`*` marca o bitstring ótimo (convenção Qiskit, qubit 0 à direita).

**F0.** Probabilidade de ler 1 por variável (índice 0 a N−1). D1: [0.024, 0.027, 0.025, 0.028, 0.025, 0.025]. D2: [0.499, 0.503, 0.494, 0.497, 0.494, 0.497]. D3: [0.233, 0.248, 0.207, 0.164, 0.142, 0.158]. Distância de variação total de D2 até a uniforme: 0.0325 (referência só por amostragem finita de uma uniforme ideal: 0.0313). D3: o circuito direto é o circuito oracle selecionado sem as medições finais (34 CZ; CZ do oracle selecionado: 34); o composto tem 68 CZ, o dobro, e não foi retranspilado (retranspilar com layout fixo daria 36 CZ, só como conferência). Probabilidade ideal de retorno ao estado inicial: 1.000000000000. Fração com ruído que lê o estado inicial: 0.3883.

**F1.** Probabilidade de ler 1 por variável (índice 0 a N−1). D1: [0.026, 0.02, 0.027, 0.032, 0.022, 0.026, 0.025, 0.023, 0.024, 0.02, 0.029, 0.027]. D2: [0.501, 0.497, 0.501, 0.501, 0.494, 0.505, 0.501, 0.487, 0.509, 0.495, 0.499, 0.503]. D3: [0.398, 0.395, 0.359, 0.42, 0.38, 0.329, 0.31, 0.32, 0.324, 0.141, 0.328, 0.2]. Distância de variação total de D2 até a uniforme: 0.3689 (referência só por amostragem finita de uma uniforme ideal: 0.2268). D3: o circuito direto é o circuito oracle selecionado sem as medições finais (145 CZ; CZ do oracle selecionado: 145); o composto tem 290 CZ, o dobro, e não foi retranspilado (retranspilar com layout fixo daria 145 CZ, só como conferência). Probabilidade ideal de retorno ao estado inicial: 1.000000000000. Fração com ruído que lê o estado inicial: 0.0174.

### Controles: P(ótimo) sem e com ruído

A coluna sem ruído vem do vetor de estado corrigido e conta a configuração exata. As duas colunas com ruído vêm da simulação no `IQMFakeGarnet`: configuração exata (comparável à coluna sem ruído) e decodificada (a métrica pré-registrada).

**F0** (20 pares sorteados, semente 7): média sem ruído 0.0148; com ruído, configuração exata 0.0143 e decodificada 0.0622. O ruído elevou P(configuração exata) em 12 de 20 pares. A P decodificada superou a P sem ruído em 20 de 20 pares, mas essa comparação mistura métricas diferentes. 17 de 20 controles passam o critério `noisy_ratio` (P decodificada ≥ 2·p0).

| Par | γ | β | Sem ruído (exata) | Com ruído (exata) | Com ruído (decodificada) |
|---|--:|--:|--:|--:|--:|
| controle confirmatório | 2.0347 | 0.4739 | 0.01852 | 0.01942 | 0.10833 |
| exploratório 1 | 4.0899 | 0.2276 | 0.01359 | 0.01392 | 0.07867 |
| exploratório 2 | 3.3670 | 1.1488 | 0.02639 | 0.02225 | 0.05508 |
| exploratório 3 | 0.3644 | 1.5942 | 0.01506 | 0.01442 | 0.05625 |
| exploratório 4 | 0.2356 | 1.3623 | 0.01816 | 0.01683 | 0.09425 |
| exploratório 5 | 0.4389 | 0.2850 | 0.00027 | 0.00233 | 0.02283 |
| exploratório 6 | 2.6673 | 2.5976 | 0.00436 | 0.00783 | 0.02192 |
| exploratório 7 | 0.7779 | 0.7013 | 0.00245 | 0.00608 | 0.06283 |
| exploratório 8 | 3.9423 | 2.9773 | 0.01166 | 0.01408 | 0.05067 |
| exploratório 9 | 3.6260 | 1.2462 | 0.01787 | 0.01642 | 0.06308 |
| exploratório 10 | 6.1340 | 0.1463 | 0.01544 | 0.01500 | 0.06292 |
| exploratório 11 | 5.3939 | 0.9098 | 0.00654 | 0.00767 | 0.04825 |
| exploratório 12 | 0.9064 | 0.3701 | 0.01005 | 0.01042 | 0.07825 |
| exploratório 13 | 1.9382 | 2.5639 | 0.00106 | 0.00467 | 0.03892 |
| exploratório 14 | 1.1355 | 1.8272 | 0.04435 | 0.03183 | 0.07292 |
| exploratório 15 | 4.0144 | 1.1699 | 0.00325 | 0.00625 | 0.04958 |
| exploratório 16 | 3.4416 | 0.1973 | 0.01810 | 0.01750 | 0.06575 |
| exploratório 17 | 0.3745 | 0.6470 | 0.00100 | 0.00375 | 0.03083 |
| exploratório 18 | 4.2751 | 1.3433 | 0.00726 | 0.01000 | 0.05667 |
| exploratório 19 | 1.9738 | 1.8396 | 0.06129 | 0.04567 | 0.12667 |
| oracle_P_opt | 0.4909 | 2.7489 | 0.09074 | 0.06375 | 0.09575 |
| energy | 0.2945 | 2.7489 | 0.07651 | 0.05400 | 0.10475 |

**F1** (20 pares sorteados, semente 7): média sem ruído 0.0010; com ruído, configuração exata 0.0003 e decodificada 0.0025. O ruído elevou P(configuração exata) em 1 de 20 pares. A P decodificada superou a P sem ruído em 18 de 20 pares, mas essa comparação mistura métricas diferentes. 15 de 20 controles passam o critério `noisy_ratio` (P decodificada ≥ 2·p0).

| Par | γ | β | Sem ruído (exata) | Com ruído (exata) | Com ruído (decodificada) |
|---|--:|--:|--:|--:|--:|
| controle confirmatório | 2.0347 | 0.4739 | 0.00128 | 0.00000 | 0.00150 |
| exploratório 1 | 4.0899 | 0.2276 | 0.00289 | 0.00025 | 0.00608 |
| exploratório 2 | 3.3670 | 1.1488 | 0.00056 | 0.00000 | 0.00208 |
| exploratório 3 | 0.3644 | 1.5942 | 0.00028 | 0.00025 | 0.00400 |
| exploratório 4 | 0.2356 | 1.3623 | 0.00005 | 0.00025 | 0.00100 |
| exploratório 5 | 0.4389 | 0.2850 | 0.00001 | 0.00000 | 0.00025 |
| exploratório 6 | 2.6673 | 2.5976 | 0.00189 | 0.00075 | 0.00333 |
| exploratório 7 | 0.7779 | 0.7013 | 0.00001 | 0.00000 | 0.00000 |
| exploratório 8 | 3.9423 | 2.9773 | 0.00000 | 0.00000 | 0.00050 |
| exploratório 9 | 3.6260 | 1.2462 | 0.00093 | 0.00025 | 0.00408 |
| exploratório 10 | 6.1340 | 0.1463 | 0.00001 | 0.00000 | 0.00125 |
| exploratório 11 | 5.3939 | 0.9098 | 0.00000 | 0.00000 | 0.00025 |
| exploratório 12 | 0.9064 | 0.3701 | 0.00000 | 0.00000 | 0.00025 |
| exploratório 13 | 1.9382 | 2.5639 | 0.00098 | 0.00000 | 0.00200 |
| exploratório 14 | 1.1355 | 1.8272 | 0.00356 | 0.00075 | 0.00900 |
| exploratório 15 | 4.0144 | 1.1699 | 0.00318 | 0.00075 | 0.00642 |
| exploratório 16 | 3.4416 | 0.1973 | 0.00164 | 0.00100 | 0.00433 |
| exploratório 17 | 0.3745 | 0.6470 | 0.00002 | 0.00000 | 0.00000 |
| exploratório 18 | 4.2751 | 1.3433 | 0.00159 | 0.00075 | 0.00283 |
| exploratório 19 | 1.9738 | 1.8396 | 0.00012 | 0.00000 | 0.00142 |
| oracle_P_opt | 0.9817 | 2.0126 | 0.01123 | 0.00425 | 0.00950 |
| energy | 0.4909 | 2.6998 | 0.00620 | 0.00125 | 0.00750 |

### Análise exploratória pós-hoc por configuração exata (não confirmatória)

Não substitui H1 nem H2. Usa a configuração exata de N bits, coerente com `p0`, sobre as mesmas 12.000 medições.

| Instância | P exata oracle | P exata controle | Binomial vs p0 (p-valor) | Fisher oracle > controle (p-valor) |
|---|--:|--:|--:|--:|
| F0 | 0.06375 | 0.01942 | 5.07e-225 | 1.18e-69 |
| F1 | 0.00425 | 0.00000 | 2.13e-44 | 4.21e-16 |

### Atribuição descritiva (sem inferência causal forte)

**F0.** (a) Ângulos: sem ruído, `oracle_P_opt` dá P(configuração exata) 0.0907 contra média 0.0148 dos 20 controles; com ruído, P decodificada 0.0958 (exata 0.0638) contra 0.1083 (exata 0.0194) do controle confirmatório. (b) Transpilação e layout: o pipeline oracle usa 34 CZ e o do controle confirmatório 34 CZ; como o layout é escolhido por circuito, essa diferença entra em H2. (c) Modelo de ruído e métrica: um circuito sem informação do problema (D2) tem P decodificada 0.06333 (exata 0.01825; p0 = 0.015625); só medição (D1), 0.00083 (exata 0.00000); QAOA seguido do inverso (D3), 0.02233 (exata 0.00100). A uniforme ideal sob a métrica decodificada já valeria 0.0625, 4.0× p0. Estes números descrevem associações e não isolam causas; as assimetrias de leitura do perfil de ruído são uma explicação possível para o desvio de D1 e D3, não demonstrada aqui.

**F1.** (a) Ângulos: sem ruído, `oracle_P_opt` dá P(configuração exata) 0.0112 contra média 0.0010 dos 20 controles; com ruído, P decodificada 0.0095 (exata 0.0043) contra 0.0015 (exata 0.0000) do controle confirmatório. (b) Transpilação e layout: o pipeline oracle usa 145 CZ e o do controle confirmatório 145 CZ; como o layout é escolhido por circuito, essa diferença entra em H2. (c) Modelo de ruído e métrica: um circuito sem informação do problema (D2) tem P decodificada 0.00308 (exata 0.00008; p0 = 0.000244141); só medição (D1), 0.00000 (exata 0.00000); QAOA seguido do inverso (D3), 0.00150 (exata 0.00000). A uniforme ideal sob a métrica decodificada já valeria 0.00195312, 8.0× p0. Estes números descrevem associações e não isolam causas; as assimetrias de leitura do perfil de ruído são uma explicação possível para o desvio de D1 e D3, não demonstrada aqui.

**Declaração.** Em F0, F1, H1 e o critério `noisy_ratio` do portão não são discriminantes neste modelo: uma distribuição uniforme, sem informação do problema, já satisfaz `P(ótimo) decodificada ≥ 2·p0` (razão F0 4.0×, F1 8.0×). Parte do aumento aparente de P(ótimo) com ruído vem de comparar a métrica decodificada (medições) com a configuração exata (vetor de estado). H2 compara duas medições com a mesma métrica e é o teste informativo.

## Registros separados do portão

**(a) Veredito mecânico do portão (regra pré-registrada, sem alteração).** F0: CZ passa, `noisy_ratio` passa; F1: CZ passa, `noisy_ratio` passa. Elegibilidade: F0 = True, F1 = True. O portão é uma heurística conservadora de triagem, não uma estimativa de fidelidade.

**(b) Interpretação científica da capacidade discriminante do portão.** Em F0, F1, o critério `noisy_ratio` é satisfeito por uma distribuição uniforme (ver Declaração), logo o veredito mecânico não distingue um benefício do QAOA de um artefato da métrica. O filtro de CZ (`0,994^n_cz ≥ 0,30`) depende só da contagem de portas e não mede qualidade da solução. H2, que compara pipelines completos com a mesma métrica, é o único teste confirmatório que contrasta o QAOA com um controle; seu resultado está na tabela de H1/H2.

**(c) Recomendação sobre hardware.** Permanece bloqueado até nova deliberação do fundador, independentemente de (a).

## Limites e o que este resultado não autoriza

A seleção confirmatória usa o ótimo conhecido (oráculo). As instâncias são mínimas (6 e 12 qubits lógicos), com p=1 e um único modelo de ruído simulado. Este resultado não autoriza execução em hardware, mudança de TRL (Technology Readiness Level) nem alegação de vantagem quântica.
