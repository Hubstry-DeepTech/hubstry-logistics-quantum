"""
Formulacao QUBO do CVRP (S04) - substitui a formulacao legada de
``quantum_optimizer.QuboVRPOptimizer._build_bqm`` (que permanece, marcada
como legada/deprecada).

Derivacao completa e provas: docs/validation/S04_FORMULATION.md.

Variaveis binarias (K veiculos, P posicoes por rota, n clientes, b bits):
  x[v,p,i] = 1  se o veiculo v atende o cliente i na posicao p      (K*P*n)
  u[v,p]   = 1  se a posicao p do veiculo v esta ocupada            (K*P)
  y[v,j]   = bit j da folga s_v da capacidade                       (K*b)

  N = K*P*n + K*P + K*b          com  b = ceil(log2(C+1)),  P = max_positions

Funcao objetivo (todas as parcelas de custo sao >= 0 para qualquer x binario):
  Custo(x) = sum_v [ sum_i d(0,i) x[v,1,i]
                   + sum_{p<P} sum_{i,j} d(i,j) x[v,p,i] x[v,p+1,j]
                   + sum_p sum_i d(i,0) x[v,p,i] (1 - [p<P] u[v,p+1]) ]

Restricoes (cada uma vira um quadrado/produto inteiro e nao negativo, peso Pen):
  cobertura exata   : (sum_{v,p} x[v,p,i] - 1)^2                  para cada i
  ocupacao          : (u[v,p] - sum_i x[v,p,i])^2                 (<=1 cliente/slot)
  sem buracos       : u[v,p+1] (1 - u[v,p])                       (rota compacta)
  capacidade (<=)   : (sum_{p,i} d_i x[v,p,i] + s_v - C)^2,  s_v = sum_j c_j y[v,j]
                      com c_j = 2^j (j<b-1) e c_{b-1} = C - (2^(b-1) - 1), o que
                      torna alcancaveis EXATAMENTE os inteiros 0..C.

Penalidade: Pen = (n + K) * max(d) + 1  (> qualquer custo viavel, pois uma
solucao tem no maximo n + K arcos). Como Custo >= 0 e toda violacao soma >= Pen,
toda configuracao inviavel tem energia >= Pen > otimo. A energia de uma
configuracao consistente e EXATAMENTE o custo da solucao (offset incluido).

Decodificacao estrita (decode_strict): le somente x; slot com 2+ clientes ou
buraco => rejeita (routes=None) e lista os defeitos. NUNCA repara.
Omissao/duplicacao/capacidade ficam para o verificador independente.

Modo "none" (E2-B): omite o termo de capacidade e a folga (N = K*P*n + K*P).
So e construido quando a soma das demandas cabe na capacidade, ou seja, toda rota
e viavel por construcao (clusters da decomposicao). Validado por enumeracao em
tests/test_s04_equivalence.py; o verificador continua checando a capacidade.

Modos de contraexemplo (NAO usar em producao):
  capacity_mode="equality_no_slack"  forca carga == C (erro classico)
  penalty=<valor pequeno>            penalidade insuficiente
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from data_layer.instance import ProblemInstance, ProblemType

CAPACITY_SLACK = "slack"
CAPACITY_EQUALITY_NO_SLACK = "equality_no_slack"   # contraexemplo (errado)
CAPACITY_NONE = "none"   # sem termo de capacidade; so valido se TODA rota cabe (soma das demandas <= C)

Var = Tuple  # ("x", v, p, i) | ("u", v, p) | ("y", v, j)


class FormulationError(ValueError):
    """Instancia fora do dominio da formulacao."""


def _as_int(value, what: str) -> int:
    if float(value) != int(value):
        raise FormulationError(
            f"{what}={value!r} nao e inteiro: discretize/escale as demandas "
            "explicitamente antes de montar o QUBO (erro de arredondamento deve "
            "ser documentado)"
        )
    return int(value)


def max_positions(demands: Sequence[int], capacity: int) -> int:
    """Maior numero de clientes que cabem numa rota (soma das menores demandas)."""
    total, k = 0, 0
    for d in sorted(demands):
        if total + d > capacity:
            break
        total += d
        k += 1
    return k


def slack_coefficients(capacity: int) -> Tuple[int, ...]:
    """Coeficientes da folga: binario com ultimo termo truncado (alcanca 0..C)."""
    b = max(1, math.ceil(math.log2(capacity + 1)))
    coeffs = [2 ** j for j in range(b - 1)]
    coeffs.append(capacity - (2 ** (b - 1) - 1))
    return tuple(coeffs)


def variable_count(n: int, k: int, p: int, capacity: int) -> int:
    b = len(slack_coefficients(capacity))
    return k * p * n + k * p + k * b


@dataclass(frozen=True)
class CVRPQubo:
    variables: Tuple[Var, ...]
    index: Dict[Var, int]
    linear: Dict[int, float]
    quadratic: Dict[Tuple[int, int], float]      # i < j
    offset: float
    penalty: float
    n_customers: int
    n_vehicles: int
    n_positions: int
    capacity: int
    slack_coeffs: Tuple[int, ...]
    customers: Tuple[int, ...]
    demands: Tuple[int, ...]                      # por no (indice da instancia)
    capacity_mode: str

    @property
    def n_variables(self) -> int:
        return len(self.variables)

    @property
    def n_quadratic_terms(self) -> int:
        return sum(1 for v in self.quadratic.values() if v != 0)

    def energy(self, x: Sequence[int]) -> float:
        e = self.offset
        for i, c in self.linear.items():
            if x[i]:
                e += c
        for (i, j), c in self.quadratic.items():
            if x[i] and x[j]:
                e += c
        return e


class _Poly:
    """Polinomio quadratico em variaveis binarias (z^2 = z)."""

    def __init__(self) -> None:
        self.lin: Dict[int, float] = {}
        self.quad: Dict[Tuple[int, int], float] = {}
        self.const = 0.0

    def add_lin(self, i: int, c: float) -> None:
        self.lin[i] = self.lin.get(i, 0.0) + c

    def add_quad(self, i: int, j: int, c: float) -> None:
        if i == j:
            self.add_lin(i, c)
            return
        key = (i, j) if i < j else (j, i)
        self.quad[key] = self.quad.get(key, 0.0) + c

    def add_square(self, terms: Dict[int, float], const: float, weight: float) -> None:
        """weight * (sum_k a_k z_k + const)^2."""
        items = list(terms.items())
        for a, (i, ai) in enumerate(items):
            self.add_lin(i, weight * (ai * ai + 2.0 * const * ai))
            for (j, aj) in items[a + 1:]:
                self.add_quad(i, j, weight * 2.0 * ai * aj)
        self.const += weight * const * const


def build_cvrp_qubo(
    inst: ProblemInstance,
    *,
    penalty: Optional[float] = None,
    capacity_mode: str = CAPACITY_SLACK,
    num_positions: Optional[int] = None,
    include_cost: bool = True,
) -> CVRPQubo:
    """Monta o QUBO. ``include_cost=False`` devolve so as penalidades (usado na
    validacao para identificar as configuracoes consistentes, independentemente
    do valor da penalidade)."""
    if inst.problem_type is not ProblemType.CVRP:
        raise FormulationError("esta formulacao cobre somente CVRP (VRPTW exige janelas)")
    if inst.matrix is None:
        raise FormulationError("instancia sem matriz de custos")
    if inst.num_vehicles is None:
        raise FormulationError("num_vehicles deve ser declarado")
    if capacity_mode not in (CAPACITY_SLACK, CAPACITY_EQUALITY_NO_SLACK, CAPACITY_NONE):
        raise FormulationError(f"capacity_mode desconhecido: {capacity_mode}")

    if any(c < 0 for row in inst.matrix for c in row):
        raise FormulationError(
            "custos negativos nao sao suportados: a prova da penalidade exige "
            "Custo(x) >= 0 para todo x binario"
        )

    k = inst.num_vehicles
    cap = _as_int(inst.capacity, "capacity")
    dem = tuple(_as_int(d, "demanda") for d in inst.demands)
    customers = inst.customers
    n = len(customers)
    depot = inst.depot
    d = inst.matrix
    cust_dem = [dem[i] for i in customers]
    if capacity_mode == CAPACITY_NONE and sum(cust_dem) > cap:
        raise FormulationError(
            "capacity_mode='none' exige soma das demandas <= capacidade (a capacidade "
            "e garantida por quem chama, ex.: decomposicao); o verificador continua checando"
        )
    p_max = max_positions(cust_dem, cap)
    if p_max < 1:
        raise FormulationError("nenhum cliente cabe em um veiculo")
    p_cnt = p_max if num_positions is None else num_positions
    if p_cnt < 1:
        raise FormulationError("num_positions deve ser >= 1")

    coeffs = slack_coefficients(cap)

    # ----- variaveis ---------------------------------------------------
    variables: List[Var] = []
    for v in range(k):
        for p in range(1, p_cnt + 1):
            for i in customers:
                variables.append(("x", v, p, i))
    for v in range(k):
        for p in range(1, p_cnt + 1):
            variables.append(("u", v, p))
    if capacity_mode == CAPACITY_SLACK:
        for v in range(k):
            for j in range(len(coeffs)):
                variables.append(("y", v, j))
    index = {var: idx for idx, var in enumerate(variables)}

    dmax = max(max(row) for row in d)
    pen = float((n + k) * dmax + 1) if penalty is None else float(penalty)

    poly = _Poly()
    X = lambda v, p, i: index[("x", v, p, i)]  # noqa: E731
    U = lambda v, p: index[("u", v, p)]        # noqa: E731

    # ----- custo -------------------------------------------------------
    for v in range(k if include_cost else 0):
        for i in customers:
            poly.add_lin(X(v, 1, i), d[depot][i])
        for p in range(1, p_cnt):
            for i in customers:
                for j in customers:
                    poly.add_quad(X(v, p, i), X(v, p + 1, j), d[i][j])
        for p in range(1, p_cnt + 1):
            for i in customers:
                poly.add_lin(X(v, p, i), d[i][depot])
                if p < p_cnt:
                    poly.add_quad(X(v, p, i), U(v, p + 1), -d[i][depot])

    # ----- cobertura exata ---------------------------------------------
    for i in customers:
        terms = {X(v, p, i): 1.0 for v in range(k) for p in range(1, p_cnt + 1)}
        poly.add_square(terms, -1.0, pen)

    # ----- ocupacao e ausencia de buracos --------------------------------
    for v in range(k):
        for p in range(1, p_cnt + 1):
            terms = {X(v, p, i): -1.0 for i in customers}
            terms[U(v, p)] = 1.0
            poly.add_square(terms, 0.0, pen)
        for p in range(1, p_cnt):
            poly.add_lin(U(v, p + 1), pen)
            poly.add_quad(U(v, p + 1), U(v, p), -pen)

    # ----- capacidade -----------------------------------------------------
    for v in range(k if capacity_mode != CAPACITY_NONE else 0):
        terms: Dict[int, float] = {}
        for p in range(1, p_cnt + 1):
            for i in customers:
                if dem[i]:
                    terms[X(v, p, i)] = float(dem[i])
        if capacity_mode == CAPACITY_SLACK:
            for j, c in enumerate(coeffs):
                terms[index[("y", v, j)]] = float(c)
        poly.add_square(terms, -float(cap), pen)

    quad = {key: val for key, val in poly.quad.items() if val != 0.0}
    lin = {i: val for i, val in poly.lin.items() if val != 0.0}
    return CVRPQubo(
        variables=tuple(variables),
        index=index,
        linear=lin,
        quadratic=quad,
        offset=poly.const,
        penalty=pen,
        n_customers=n,
        n_vehicles=k,
        n_positions=p_cnt,
        capacity=cap,
        slack_coeffs=coeffs,
        customers=tuple(customers),
        demands=dem,
        capacity_mode=capacity_mode,
    )


# ---------------------------------------------------------------------------
# Codificacao / decodificacao
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class DecodeResult:
    routes: Optional[Tuple[Tuple[int, ...], ...]]   # None => rejeitada
    defects: Tuple[str, ...]


def decode_strict(q: CVRPQubo, x: Sequence[int]) -> DecodeResult:
    """Le x sem reparar. Slot com 2+ clientes ou buraco => rejeita."""
    defects: List[str] = []
    routes: List[Tuple[int, ...]] = []
    for v in range(q.n_vehicles):
        seq: List[int] = []
        seen_empty = False
        for p in range(1, q.n_positions + 1):
            here = [i for i in q.customers if x[q.index[("x", v, p, i)]]]
            if len(here) > 1:
                defects.append(f"slot (v={v},p={p}) com {len(here)} clientes: {here}")
            elif len(here) == 1:
                if seen_empty:
                    defects.append(f"buraco na rota do veiculo {v} antes da posicao {p}")
                seq.append(here[0])
            else:
                seen_empty = True
        if seq:
            routes.append(tuple(seq))
    if defects:
        return DecodeResult(None, tuple(defects))
    return DecodeResult(tuple(routes), ())


def encode_solution(q: CVRPQubo, routes: Sequence[Sequence[int]]) -> List[int]:
    """Constroi uma configuracao consistente para uma solucao viavel.

    Rota r -> veiculo r. Falha se a solucao nao cabe na formulacao.
    """
    if len(routes) > q.n_vehicles:
        raise FormulationError("mais rotas que veiculos")
    x = [0] * q.n_variables
    for v, route in enumerate(routes):
        if len(route) > q.n_positions:
            raise FormulationError("rota maior que o numero de posicoes")
        for p, i in enumerate(route, start=1):
            x[q.index[("x", v, p, i)]] = 1
            x[q.index[("u", v, p)]] = 1
        if q.capacity_mode == CAPACITY_SLACK:
            load = sum(q.demands[i] for i in route)
            slack = q.capacity - load
            if slack < 0:
                raise FormulationError("solucao excede a capacidade")
            bits = _slack_bits(q.slack_coeffs, slack)
            for j, bit in enumerate(bits):
                x[q.index[("y", v, j)]] = bit
    if q.capacity_mode == CAPACITY_SLACK:
        for v in range(len(routes), q.n_vehicles):
            for j, bit in enumerate(_slack_bits(q.slack_coeffs, q.capacity)):
                x[q.index[("y", v, j)]] = bit
    return x


def _slack_bits(coeffs: Sequence[int], value: int) -> List[int]:
    """Uma representacao de ``value`` nos coeficientes (busca exaustiva, b pequeno)."""
    b = len(coeffs)
    for mask in range(1 << b):
        if sum(coeffs[j] for j in range(b) if mask >> j & 1) == value:
            return [(mask >> j) & 1 for j in range(b)]
    raise FormulationError(f"folga {value} nao representavel")
