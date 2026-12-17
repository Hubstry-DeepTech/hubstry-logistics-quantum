# S04 — Formulação QUBO corrigida do CVRP: derivação

Implementação: `core_layer/qubo_cvrp.py`. A formulação legada (`QuboVRPOptimizer._build_bqm`) permanece, marcada como legada/deprecada (erros em [docs/audit/QUBO_REVIEW.md](../audit/QUBO_REVIEW.md)).

## 1. Problema modelado
CVRP com um depósito, **até** K veículos idênticos (veículo sem rota é permitido), capacidade inteira C, demandas inteiras e não negativas, matriz de custos `d` com entradas ≥ 0 (pode ser assimétrica). Cada cliente é visitado exatamente uma vez. Objetivo: minimizar a soma dos custos dos arcos. Fora do domínio: janelas de tempo (VRPTW), custos negativos e demandas não inteiras (devem ser discretizadas antes, com erro de arredondamento documentado; o construtor recusa).

## 2. Variáveis
Seja `n` o número de clientes, `P = max_positions` (maior número de clientes que cabem numa rota: soma das menores demandas ≤ C) e `b = ⌈log₂(C+1)⌉`.

| Variável | Significado | Quantidade |
|---|---|---|
| `x[v,p,i]` | veículo `v` atende o cliente `i` na posição `p` | `K·P·n` |
| `u[v,p]` | a posição `p` do veículo `v` está ocupada | `K·P` |
| `y[v,j]` | bit `j` da folga `s_v` da capacidade | `K·b` |

**Total: `N = K·P·n + K·P + K·b`** (com `P ≤ n`, `N ≤ K·n² + K·n + K·b`). Termos quadráticos, limite superior: `n·C(KP,2) + K·C(Pn+b,2) + K·P·C(n+1,2) + K(P−1)(n²+n+1)`; os números medidos estão em `s04_results.json`. Nenhuma alegação de escala é feita.

## 3. Função objetivo
Com o depósito `0`:

```
Custo(x) = Σ_v [ Σ_i d(0,i)·x[v,1,i]
               + Σ_{p<P} Σ_{i,j} d(i,j)·x[v,p,i]·x[v,p+1,j]
               + Σ_{p≤P} Σ_i d(i,0)·x[v,p,i]·(1 − [p<P]·u[v,p+1]) ]
```
O último termo cobra o retorno ao depósito apenas quando não há sucessor. Como `d ≥ 0` e `u` é binária, **toda parcela é ≥ 0: `Custo(x) ≥ 0` para qualquer x binário**. Para uma configuração consistente, `Custo(x)` é exatamente o custo da solução (rota = clientes por posição crescente).

## 4. Restrições e penalidades
Cada restrição vira uma expressão **inteira e não negativa** que vale 0 sse a restrição é satisfeita (peso `Pen`, mesmo valor para todas). Com `z² = z` para binárias, `(Σ aₖzₖ + c)² = Σ (aₖ² + 2c·aₖ)zₖ + 2Σ_{k<l} aₖaₗ zₖzₗ + c²`.

| Restrição | Expressão |
|---|---|
| cobertura exata | `(Σ_{v,p} x[v,p,i] − 1)²` para cada cliente `i` |
| ≤ 1 cliente por posição e ocupação | `(u[v,p] − Σ_i x[v,p,i])²` |
| rota compacta (sem buracos) | `u[v,p+1]·(1 − u[v,p])` |
| capacidade (desigualdade) | `(Σ_{p,i} dᵢ·x[v,p,i] + s_v − C)²`, `s_v = Σ_j c_j·y[v,j]` |

**Capacidade é desigualdade** `Σ dᵢx ≤ C`. Penalizar `(Σ dᵢx − C)²` sozinho forçaria carga **= C**. A folga `s_v ≥ 0` com `Σ dᵢx + s_v = C` resolve isso. Coeficientes: `c_j = 2^j` para `j < b−1` e `c_{b−1} = C − (2^{b−1} − 1)`. Esse truncamento do último termo faz com que os valores alcançáveis de `s_v` sejam **exatamente os inteiros 0…C** (verificado para C = 1…40 em `tests/test_s04_qubo.py`); a codificação binária convencional, sem truncar, representaria também valores acima de C.

## 5. Penalidade e prova de separação
`Pen = (n+K)·max(d) + 1`. Uma solução viável tem no máximo `n + K` arcos (cada rota com m clientes tem m+1 arcos; no máximo K rotas), logo o custo ótimo `c* ≤ (n+K)·max(d) < Pen`.

* **L1 (consistência ⇒ solução válida).** Se todas as penalidades são 0, então cada cliente aparece exatamente uma vez; `u = Σx ∈ {0,1}` (no máximo um cliente por posição); `u[p+1] ≤ u[p]` (sem buracos); a carga de cada veículo é ≤ C porque `s_v ∈ [0,C]`. A decodificação é uma solução viável com ≤ K rotas.
* **L2 (energia = custo).** Numa configuração consistente, `E(x) = Custo(x)` = custo da solução (o offset constante das penalidades cancela).
* **L3 (completude).** Toda solução viável (≤ K rotas, ≤ P clientes por rota) tem ao menos uma configuração consistente (o código de folga pode não ser único).
* **Separação.** Qualquer configuração inviável tem alguma penalidade ≥ 1 (inteiro não negativo) e `Custo ≥ 0`, logo `E ≥ Pen > c*`. Configurações que o decodificador aceita mas com `u` ou folga inconsistentes também têm penalidade ≥ 1, logo `E ≥ Pen`. Portanto `min E(inviável) ≥ Pen > c* = min E(viável)`, e todo mínimo global é uma solução ótima.

`Pen` é suficiente, não necessária; é conservadora e produz uma faixa de energia larga (relevante para annealing; não avaliado aqui).

## 6. Degenerescências (esperadas)
1. **Simetria de veículos:** permutar as rotas entre veículos gera configurações distintas com a mesma solução (até K! cópias).
2. **Código de folga não único:** valores de folga com mais de uma representação (ex.: C = 5 → coeficientes 1, 2, 2).
3. **Orientação:** com matriz simétrica, uma rota e sua inversa têm o mesmo custo e ambas são ótimas (soluções distintas na forma canônica).
Nenhuma quebra de simetria foi adicionada; a comparação usa a forma canônica `frozenset` de rotas.

## 7. Decodificação e verificação (sem reparo)
`decode_strict` lê somente `x`. Posição com 2+ clientes ou buraco ⇒ **rejeita** (`routes=None`) e lista os defeitos. Omissão, duplicação e excesso de capacidade passam pelo decodificador e são pegos pelo **verificador independente** (`core_layer/verifier.py`, que não importa o decodificador nem o QUBO).

## 8. Modos de contraexemplo (não usar fora da validação)
`capacity_mode="equality_no_slack"` (capacidade como igualdade, sem folga) e `penalty=<valor pequeno>`. Servem para mostrar que a validação consegue falhar (ver `S04_RESULTS.md`).
