# S00 — Revisão da formulação QUBO

**Método:** leitura de `core_layer/quantum_optimizer.py` no commit auditado. Este documento não altera código nem mede desempenho.

## Modelo implementado

Para `N` nós incluindo depósito `0` e `K` veículos, o código cria `x[v,i] ∈ {0,1}` para `v∈[0,K-1]`, `i∈[1,N-1]`: “veículo `v` visita nó `i`”. `K=max(2, ceil(sum(demandas)/20))` (`core_layer/quantum_optimizer.py:56-67`). A dimensão é **`K(N−1)` variáveis**.

O BQM acrescenta, por veículo, distância `2 A d(0,i)` para cada variável e `A d(i,j)` para cada par coatribuído (`:186-217`). Não há variáveis de arco, sucessor, posição ou tempo. Assim, não existe uma sequência de rota na energia. Depois da amostragem, `_order_route_nn` reordena os nós por vizinho mais próximo (`:77-91`); a distância reportada é de outra função que a energia otimizada.

Com `A=ALPHA_DISTANCE`, `B=ALPHA_TIMEWINDOW`, `P_A=10`, `P_C=8`, demanda `q_i` e capacidade `C=20`, a parte não constante construída é aproximadamente:

```text
E(x) = Σ(v,i) x_vi [2A d_0i + P_A + P_C q_i² − 2P_C C + B]
     + Σ(v,i<j) x_vi x_vj [A d_ij − 2P_C q_i q_j + 2B]
     + Σ(i,v<w) 2P_A x_vi x_wi.
```

`ALPHA_CAPACITY` não entra neste BQM. O valor usado é o literal `P_CAP=8.0`; `target_per_v` é calculado e não é usado (`:181-246`).

## Restrições e problemas matemáticos

### Cobertura / atribuição

A expansão esperada de `P_A(Σ_v x_vi−1)²` tem termo linear **`−P_A`** por variável, termos cruzados `+2P_A` e uma constante. O código aplica `+P_A` linear e `+2P_A` cruzado (`:190-194,221-228`). Ele penaliza múltiplas atribuições, porém não a omissão. Logo não implementa “cada entrega exatamente uma vez”.

### Capacidade: desigualdade e defeito auditado

No CVRP, capacidade é a desigualdade obrigatória `Σ_i d_i x_{v,i} ≤ C`, não uma meta de carga exata. Mesmo com os sinais corrigidos, usar somente `P_C(Σ_i d_i x_{v,i}−C)²` forçaria `Σ_i d_i x_{v,i}=C` e rejeitaria cargas viáveis menores que `C`.

A referência para essa expressão, usando `x_i²=x_i`, é:

```text
(Σ_i d_i x_i − C)²
= C² + Σ_i (d_i² − 2C d_i)x_i + 2Σ_{i<j} d_i d_j x_i x_j.
```

No commit auditado, `_build_bqm` introduz `P_CAP=8.0` em `core_layer/quantum_optimizer.py:181-183`, `P_CAP·d_i²` na linha 199, e erra os dois termos seguintes:

- linhas **208-211** usam `−2·P_CAP·d_i·d_j`, embora a expansão exija `+2·P_CAP·d_i·d_j`. O sinal negativo premia, em vez de penalizar, coatribuir demandas grandes;
- linhas **213-216** definem e aplicam `cap_linear = −2·P_CAP·C`, sem o fator `d_i`; a expansão exige `−2·P_CAP·C·d_i` para cada variável.

Não há variável de folga, e não existe verificador final de `carga ≤ C`.

Uma formulação futura documentada para a desigualdade pode introduzir, por veículo, `s_v≥0` tal que `Σ_i d_i x_{v,i}+s_v=C`, e penalizar `P_C(Σ_i d_i x_{v,i}+s_v−C)²`. Ela exige demandas inteiras e não negativas na unidade declarada, e capacidade inteira `C`. Demandas decimais só são admissíveis após discretização/escala explicitamente registrada, incluindo erro de arredondamento.

Em codificação binária convencional, `s_v` usa `b=⌈log₂(C+1)⌉` bits, garantindo representação de cada folga necessária de 0 a `C`. Como `b` bits também podem representar valores acima de `C` quando `C+1` não é potência de dois, a formulação deve restringir essas codificações inválidas ou usar codificação limitada equivalente; isso é parte da prova de correção, não reparo posterior.

Na abstração atual de atribuição, essa abordagem eleva o total para `K(N−1+b)` variáveis. Só a parte de capacidade acrescenta, por veículo, `(N−1)b + binom(b,2)` interações `x`–folga e folga–folga, além dos pares `x`–`x`; com cobertura, rota e exclusividade, a ordem estrutural passa a `O(K(N+b)² + NK²)`, com `b=O(log C)`. Isso não é uma implementação nem uma medição de escala.

### Janelas de tempo e balanceamento

Não há tempos de deslocamento, serviço, início/fim, deadline ou dados de janela. O peso `ALPHA_TIMEWINDOW` é, portanto, nome enganoso neste BQM. O código calcula `target_per_v=(N−1)/K` na linha 228, mas não o usa: adiciona `+ALPHA_TIMEWINDOW` por variável nas linhas **229-231** e `+2·ALPHA_TIMEWINDOW` por par nas linhas **232-237**.

Para o objetivo opcional de balanceamento `P_B(Σ_i x_{v,i}−T_v)²`, a expansão de referência é:

```text
P_B T_v² + P_B(1−2T_v)Σ_i x_{v,i} + 2P_BΣ_{i<j}x_{v,i}x_{v,j}.
```

O termo linear dependente de `T_v` não existe no código. Cobertura exata e capacidade são restrições obrigatórias do CVRP; balanceamento é objetivo secundário opcional. Na Trilha A, inseri-lo na função objetivo sem registrar a modificação pode invalidar comparação direta com a BKS original.

### Objetivo de rota

A soma de ida-e-volta individuais e dos pares de nós não representa uma rota Hamiltoniana nem garante conectividade. A ordenação NN posterior pode mudar custo, mas não retroalimenta o BQM. Não há eliminação de subtours porque não há arco/rota codificada.

## Degenerescências e soluções inviáveis

- Todas as variáveis de um nó podem ser zero. Na decodificação, o vetor inicia em zero, de modo que a entrega omitida aparece atribuída ao veículo 0.
- Mais de um veículo pode ativar a mesma entrega. O loop sobrescreve a atribuição e descarta a violação.
- Nenhuma etapa compara a amostra BQM com as rotas reconstruídas nem verifica cobertura, unicidade e capacidade.
- Veículos vazios são removidos de `sorted_routes`; `n_vehicles_used` descreve listas resultantes, não a frota de decisão.
- O SA Python usa vetor inteiro e sempre escolhe um veículo, mas a capacidade é uma penalidade finita. Há ainda erro de estado: ao aceitar por Metropolis uma transição pior, `current_energy` não recebe `new_energy` (`:134-163`).

## Complexidade estrutural atual

O BQM atual cria `K(N−1)` variáveis. Antes de agregação, tem `K·C(N−1,2)` interações intraveículo e `(N−1)·C(K,2)` interações de exclusividade, ou `O(KN²+NK²)` em construção/memória. Se `K=Θ(N)` com capacidade fixa, são `Θ(N²)` variáveis e `Θ(N³)` interações. O SA Python faz aproximadamente `NUM_READS·SA_NUM_SWEEPS·(N−1)` propostas, cada avaliação reconstruindo/percorrendo rotas em `O(N)`, aproximadamente `O(NUM_READS·SA_NUM_SWEEPS·N²)`.

## Consequência científica

Não é válido chamar os valores atuais de solução de CVRP ou compará-los como solver equivalente ao OR-Tools. S04 deve começar com verificador independente, modelo canônico e enumeração completa em instâncias pequenas; deve demonstrar que todos os mínimos globais do QUBO são ótimos viáveis do modelo exato e que toda configuração inviável tem energia estritamente superior à melhor viável. Empate no mínimo global entre configuração viável e inviável é falha. Não são permitidos reparos silenciosos de amostras inviáveis.

## Atualização posterior (Etapa 1, S04)

Este documento registra o estado encontrado no S00 e não foi reescrito. Os achados acima sobre a formulação legada foram confirmados por enumeração (contraexemplo em [S04_RESULTS.md](../validation/S04_RESULTS.md)). A formulação corrigida, com folga de capacidade e cobertura exata, está em `core_layer/qubo_cvrp.py` e foi validada somente em instâncias minúsculas; a derivação está em [S04_FORMULATION.md](../validation/S04_FORMULATION.md). A atualização de estado do simulated annealing legado foi corrigida.
