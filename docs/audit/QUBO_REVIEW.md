# S00 — Revisão da formulação QUBO

**Método:** leitura de `core_layer/quantum_optimizer.py` no commit auditado. Este documento não altera código nem mede desempenho.

## Modelo implementado

Para `N` nós incluindo depósito `0` e `K` veículos, o código cria `x[v,i] ∈ {0,1}` para `v∈[0,K-1]`, `i∈[1,N-1]`: “veículo `v` visita nó `i`”. `K=max(2, ceil(sum(demandas)/20))` (`quantum_optimizer.py:56-67`). A dimensão é, portanto, **`K(N−1)` variáveis**.

O BQM acrescenta, por veículo, distância `2 A d(0,i)` para cada variável e `A d(i,j)` para cada par coatribuído (`:186-217`). Não há variáveis de arco, sucessor, posição ou tempo. Assim, não existe uma sequência de rota na energia. Depois da amostragem, `_order_route_nn` reordena os nós por vizinho mais próximo (`:77-91`); a distância reportada é de outra função que a energia otimizada.

Com `A=ALPHA_DISTANCE`, `B=ALPHA_TIMEWINDOW`, `P_A=10`, `P_C=8`, demanda `q_i` e capacidade `C=20`, a parte não constante construída é aproximadamente:

```text
E(x) = Σ(v,i) x_vi [2A d_0i + P_A + P_C q_i² − 2P_C C + B]
     + Σ(v,i<j) x_vi x_vj [A d_ij − 2P_C q_i q_j + 2B]
     + Σ(i,v<w) 2P_A x_vi x_wi.
```

`ALPHA_CAPACITY` não entra neste BQM. O valor usado é o literal `P_CAP=8.0`; `target_per_v` é calculado e não é usado (`:169-246`).

## Restrições e problemas matemáticos

### Cobertura / atribuição

A expansão esperada de `P_A(Σ_v x_vi−1)²` tem termo linear **`−P_A`** por variável, termos cruzados `+2P_A` e uma constante. O código aplica `+P_A` linear e `+2P_A` cruzado (`:190-194,221-228`). Ele penaliza múltiplas atribuições, porém não a omissão. Logo não implementa “cada entrega exatamente uma vez”.

### Capacidade

A capacidade é uma desigualdade `Σ_i q_i x_vi ≤ C`. Um QUBO correto exige slack ou mecanismo equivalente. Não há slack. O termo linear para uma igualdade quadrática deveria conter `−2P_C C q_i`; o código aplica `−2P_C C`, sem `q_i`. O termo cruzado da expansão de quadrado seria positivo, mas é `−2P_C q_iq_j` (`:197-215`). A energia pode diminuir ao coatribuir demandas grandes. Não existe verificador final de `carga ≤ C`.

### Janelas de tempo e balanceamento

Não há tempos de deslocamento, serviço, início/fim, deadline ou dados de janela. `ALPHA_TIMEWINDOW` penaliza apenas uma contagem de nós por veículo, e mesmo esse termo não usa `target_per_v` (`:114-122,231-245`). Portanto não há VRPTW.

### Objetivo de rota

A soma de ida-e-volta individuais e dos pares de nós não representa uma rota Hamiltoniana nem garante conectividade. A ordenação NN posterior pode mudar custo, mas não retroalimenta o BQM. Não há eliminação de subtours porque não há arco/rota codificada.

## Degenerescências e soluções inviáveis

- Todas as variáveis de um nó podem ser zero. Na decodificação, o vetor inicia em zero, de modo que a entrega omitida aparece atribuída ao veículo 0.
- Mais de um veículo pode ativar a mesma entrega. O loop sobrescreve a atribuição e descarta a violação.
- Nenhuma etapa compara a amostra BQM com as rotas reconstruídas nem verifica cobertura, unicidade e capacidade.
- Veículos vazios são removidos de `sorted_routes`; `n_vehicles_used` descreve listas resultantes, não a frota de decisão.
- O SA Python usa vetor inteiro e sempre escolhe um veículo, mas a capacidade é uma penalidade finita. Há ainda erro de estado: ao aceitar por Metropolis uma transição pior, `current_energy` não recebe `new_energy` (`:134-163`).

## Complexidade estrutural

O BQM cria `K(N−1)` variáveis. Antes de agregação, tem `K·C(N−1,2)` interações intraveículo e `(N−1)·C(K,2)` interações de exclusividade, ou `O(KN²+NK²)` em construção/memória. Se `K=Θ(N)` com capacidade fixa, são `Θ(N²)` variáveis e `Θ(N³)` interações. O SA Python faz aproximadamente `NUM_READS·SA_NUM_SWEEPS·(N−1)` propostas, cada avaliação reconstruindo/percorrendo rotas em `O(N)`, aproximadamente `O(NUM_READS·SA_NUM_SWEEPS·N²)`.

## Consequência científica

Não é válido chamar os valores atuais de solução de CVRP ou compará-los como solver equivalente ao OR-Tools. S04 deve começar com um verificador independente e um modelo canônico em instâncias pequenas, demonstrar equivalência do QUBO e calibrar penalidades antes de qualquer alegação de escala ou benchmark.
