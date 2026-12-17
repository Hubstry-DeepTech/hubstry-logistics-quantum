"""
Verificador independente de solucoes de roteamento (S04).

Independente do decodificador e da formulacao QUBO: este modulo recebe apenas
uma ``ProblemInstance`` (data_layer) e uma lista de rotas explicita, e nunca
repara, completa ou reordena nada. Rejeita:

  OMISSION          cliente nao visitado
  DUPLICATION       cliente visitado mais de uma vez
  UNKNOWN_NODE      no inexistente na instancia
  ROUTE_INVALID     rota vazia, deposito dentro da rota ou item nao inteiro
  CAPACITY          carga da rota maior que a capacidade
  TOO_MANY_ROUTES   mais rotas que o limite de veiculos
  TIME_WINDOW       (VRPTW) chegada apos o fim da janela, no cliente ou no
                    retorno ao deposito
  NO_MATRIX         (VRPTW) tempo de viagem indisponivel

Convencao VRPTW: tempo de viagem = custo da matriz (velocidade unitaria,
convencao Solomon); o veiculo sai do deposito no inicio da sua janela, espera
ate o inicio da janela do cliente, atende e segue.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

from data_layer.instance import ProblemInstance, ProblemType

_EPS = 1e-9


@dataclass(frozen=True)
class Violation:
    code: str
    message: str


@dataclass(frozen=True)
class VerificationResult:
    ok: bool
    violations: Tuple[Violation, ...]
    cost: Optional[float]
    n_routes: int

    @property
    def codes(self) -> Tuple[str, ...]:
        return tuple(sorted({v.code for v in self.violations}))


def _is_int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def check_route(inst: ProblemInstance, route: Sequence[int]) -> List[Violation]:
    """Verifica UMA rota (estrutura, capacidade e, se VRPTW, janelas)."""
    out: List[Violation] = []
    n = inst.n_nodes
    if len(route) == 0:
        return [Violation("ROUTE_INVALID", "rota vazia")]
    for node in route:
        if not _is_int(node):
            out.append(Violation("ROUTE_INVALID", f"item nao inteiro na rota: {node!r}"))
        elif node == inst.depot:
            out.append(Violation("ROUTE_INVALID", "deposito dentro da rota"))
        elif not (0 <= node < n):
            out.append(Violation("UNKNOWN_NODE", f"no {node} nao existe (n={n})"))
    if out:
        return out

    load = sum(inst.demands[i] for i in route)
    if load > inst.capacity + _EPS:
        out.append(
            Violation("CAPACITY", f"carga {load} > capacidade {inst.capacity} na rota {list(route)}")
        )

    if inst.problem_type is ProblemType.VRPTW:
        if inst.matrix is None:
            out.append(Violation("NO_MATRIX", "VRPTW sem matriz de tempos de viagem"))
            return out
        tws, sts = inst.time_windows, inst.service_times
        d = inst.depot
        t = tws[d][0]
        prev = d
        for node in route:
            arrive = t + inst.matrix[prev][node]
            start = max(arrive, tws[node][0])
            if start > tws[node][1] + _EPS:
                out.append(
                    Violation(
                        "TIME_WINDOW",
                        f"no {node}: inicio de servico {start} apos o fim da janela {tws[node][1]}",
                    )
                )
            t = start + sts[node]
            prev = node
        back = t + inst.matrix[prev][d]
        if back > tws[d][1] + _EPS:
            out.append(
                Violation("TIME_WINDOW", f"retorno ao deposito em {back} apos {tws[d][1]}")
            )
    return out


def verify_solution(
    inst: ProblemInstance,
    routes: Sequence[Sequence[int]],
    *,
    max_vehicles: Optional[int] = None,
) -> VerificationResult:
    """Verifica uma solucao completa. Nunca altera a entrada."""
    violations: List[Violation] = []
    routes = [list(r) for r in routes]

    limit = max_vehicles if max_vehicles is not None else inst.num_vehicles
    if limit is not None and len(routes) > limit:
        violations.append(
            Violation("TOO_MANY_ROUTES", f"{len(routes)} rotas > limite de {limit} veiculos")
        )

    structural_ok = True
    for r in routes:
        rv = check_route(inst, r)
        if any(v.code in ("ROUTE_INVALID", "UNKNOWN_NODE") for v in rv):
            structural_ok = False
        violations.extend(rv)

    # Cobertura: apenas sobre itens inteiros validos para nao mascarar erros.
    seen = {}
    for r in routes:
        for node in r:
            if _is_int(node) and 0 <= node < inst.n_nodes and node != inst.depot:
                seen[node] = seen.get(node, 0) + 1
    for c in inst.customers:
        k = seen.get(c, 0)
        if k == 0:
            violations.append(Violation("OMISSION", f"cliente {c} nao visitado"))
        elif k > 1:
            violations.append(Violation("DUPLICATION", f"cliente {c} visitado {k} vezes"))

    cost: Optional[float] = None
    if structural_ok and inst.matrix is not None:
        cost = sum(inst.route_cost(r) for r in routes)

    return VerificationResult(
        ok=not violations,
        violations=tuple(violations),
        cost=cost,
        n_routes=len(routes),
    )


def solution_cost(inst: ProblemInstance, routes: Sequence[Sequence[int]]) -> float:
    """Custo da solucao na matriz da instancia (sem verificar viabilidade)."""
    return sum(inst.route_cost(list(r)) for r in routes)
