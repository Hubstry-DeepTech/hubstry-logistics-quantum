"""
Contrato interno de instancia de roteamento (S02).

ProblemInstance e Provenance sao imutaveis (dataclasses congeladas, tuplas).
Somente biblioteca padrao: este modulo nao altera o caminho stdlib do MVP.

Regras de projeto (docs/specs/S02/design.md):
  - o tipo do problema (CVRP / VRPTW) e explicito e validado; janelas de
    tempo nunca sao descartadas em silencio;
  - a convencao de custo (origem da matriz, arredondamento) e registrada;
  - a BKS (melhor solucao conhecida) e separada de "otimo comprovado" e so
    pode ser comparada quando a matriz original foi preservada;
  - trocar a matriz (ex.: OSRM) invalida a BKS (ver ProblemInstance.with_matrix).
"""

from __future__ import annotations

import dataclasses
import enum
import re
from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class InstanceError(ValueError):
    """Instancia invalida ou inconsistente."""


class IncomparableBKSError(RuntimeError):
    """A comparacao com a BKS publicada nao e valida para esta instancia."""


class ProblemType(str, enum.Enum):
    CVRP = "CVRP"
    VRPTW = "VRPTW"


class Nature(str, enum.Enum):
    """Natureza do dado (docs/audit/PROVENANCE.md)."""

    REAL = "real"
    SYNTHETIC = "sintetica"
    DERIVED = "derivada"
    UNVERIFIED = "proveniencia_nao_verificada"


class BestKnownKind(str, enum.Enum):
    BKS = "BKS"
    PROVEN_OPTIMAL = "otimo_comprovado"


class MatrixOrigin(str, enum.Enum):
    """De onde vem a matriz de custos usada como funcao objetivo."""

    ORIGINAL = "original"      # a da instancia publicada (comparavel a BKS)
    NONE = "none"              # a instancia nao traz matriz (ex.: LoggiBUD)
    HAVERSINE = "haversine"    # linha reta; fallback explicito
    OSRM = "osrm"              # malha viaria (S03)
    OTHER = "other"


@dataclass(frozen=True)
class Provenance:
    """Origem rastreavel de um dado."""

    source_name: str
    url: str
    version: str
    license: str
    sha256: str
    nature: Nature
    retrieved_at: str                       # data ISO (AAAA-MM-DD)
    transformations: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.source_name or not self.url or not self.license:
            raise InstanceError("Provenance exige source_name, url e license")
        if not self.version:
            raise InstanceError("Provenance exige version")
        if not _SHA256_RE.match(self.sha256):
            raise InstanceError(
                "Provenance.sha256 deve ter 64 caracteres hexadecimais minusculos"
            )
        if not isinstance(self.nature, Nature):
            raise InstanceError("Provenance.nature deve ser um Nature")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", self.retrieved_at):
            raise InstanceError("Provenance.retrieved_at deve ser AAAA-MM-DD")
        object.__setattr__(self, "transformations", tuple(self.transformations))

    def with_transformation(self, step: str) -> "Provenance":
        """Retorna nova Provenance com mais um passo de transformacao."""
        if not step:
            raise InstanceError("passo de transformacao vazio")
        return dataclasses.replace(
            self, transformations=self.transformations + (step,)
        )


@dataclass(frozen=True)
class BestKnown:
    """Melhor custo publicado. 'BKS' nao e prova de otimalidade."""

    cost: float
    kind: BestKnownKind
    source: str

    def __post_init__(self) -> None:
        if not isinstance(self.kind, BestKnownKind):
            raise InstanceError("BestKnown.kind deve ser BestKnownKind")
        if not self.source:
            raise InstanceError("BestKnown exige a fonte da publicacao")
        if self.cost < 0:
            raise InstanceError("BestKnown.cost nao pode ser negativo")


@dataclass(frozen=True)
class CostConvention:
    """Como o custo de arco e definido."""

    matrix_origin: MatrixOrigin
    distance_type: str          # ex.: EUC_2D, EXPLICIT, EUC_2D_UNROUNDED, none
    rounding: str               # ex.: nint, ceil, floor, none
    objective: str              # ex.: min_total_distance

    def __post_init__(self) -> None:
        if not isinstance(self.matrix_origin, MatrixOrigin):
            raise InstanceError("matrix_origin deve ser MatrixOrigin")


Matrix = Tuple[Tuple[float, ...], ...]


@dataclass(frozen=True)
class ProblemInstance:
    instance_id: str
    problem_type: ProblemType
    depot: int
    demands: Tuple[float, ...]
    capacity: float
    cost_convention: CostConvention
    provenance: Provenance
    num_vehicles: Optional[int] = None
    coordinates: Optional[Tuple[Tuple[float, float], ...]] = None
    coordinate_system: Optional[str] = None     # "euclidean" | "wgs84_lng_lat"
    matrix: Optional[Matrix] = None
    time_windows: Optional[Tuple[Tuple[float, float], ...]] = None
    service_times: Optional[Tuple[float, ...]] = None
    best_known: Optional[BestKnown] = None
    region: Optional[str] = None
    bks_invalidated_by: Optional[str] = None

    # ------------------------------------------------------------------
    def __post_init__(self) -> None:
        n = len(self.demands)
        object.__setattr__(self, "demands", tuple(self.demands))
        if n < 2:
            raise InstanceError("instancia precisa de deposito e ao menos 1 cliente")
        if not isinstance(self.problem_type, ProblemType):
            raise InstanceError("problem_type deve ser ProblemType")
        if not (0 <= self.depot < n):
            raise InstanceError("depot fora do intervalo de nos")
        if self.demands[self.depot] != 0:
            raise InstanceError("a demanda do deposito deve ser 0")
        if any(d < 0 for d in self.demands):
            raise InstanceError("demandas devem ser nao negativas")
        if self.capacity <= 0:
            raise InstanceError("capacity deve ser positiva")
        if any(d > self.capacity for d in self.demands):
            raise InstanceError("ha cliente com demanda maior que a capacidade")
        if self.num_vehicles is not None and self.num_vehicles < 1:
            raise InstanceError("num_vehicles deve ser >= 1 quando declarado")

        if self.coordinates is not None:
            coords = tuple(tuple(c) for c in self.coordinates)
            if len(coords) != n:
                raise InstanceError("coordinates deve ter um item por no")
            object.__setattr__(self, "coordinates", coords)
            if self.coordinate_system is None:
                raise InstanceError("coordinates exige coordinate_system")

        if self.matrix is not None:
            mat = tuple(tuple(row) for row in self.matrix)
            if len(mat) != n or any(len(r) != n for r in mat):
                raise InstanceError("matrix deve ser n x n")
            object.__setattr__(self, "matrix", mat)
            if self.cost_convention.matrix_origin is MatrixOrigin.NONE:
                raise InstanceError("matrix presente mas matrix_origin == none")
        elif self.cost_convention.matrix_origin is not MatrixOrigin.NONE:
            raise InstanceError(
                "matrix_origin declara matriz, mas nenhuma matriz foi fornecida"
            )

        # --- CVRP x VRPTW: nunca descartar janelas em silencio ---------
        has_tw = self.time_windows is not None
        has_st = self.service_times is not None
        if self.problem_type is ProblemType.VRPTW:
            if not has_tw or not has_st:
                raise InstanceError(
                    "VRPTW exige time_windows e service_times (janelas nao podem "
                    "ser omitidas)"
                )
        else:
            if has_tw or has_st:
                raise InstanceError(
                    "CVRP nao pode carregar janelas/servico: classifique como "
                    "VRPTW em vez de descartar as janelas"
                )
        if has_tw:
            tws = tuple(tuple(w) for w in self.time_windows)  # type: ignore[arg-type]
            if len(tws) != n:
                raise InstanceError("time_windows deve ter um item por no")
            if any(r > d for r, d in tws):
                raise InstanceError("janela com inicio maior que o fim")
            object.__setattr__(self, "time_windows", tws)
        if has_st:
            sts = tuple(self.service_times)  # type: ignore[arg-type]
            if len(sts) != n or any(s < 0 for s in sts):
                raise InstanceError("service_times invalido")
            object.__setattr__(self, "service_times", sts)

        if self.best_known is not None and not self.bks_comparable:
            raise InstanceError(
                "BKS so pode acompanhar a matriz original da instancia publicada"
            )

    # ------------------------------------------------------------------
    @property
    def n_nodes(self) -> int:
        return len(self.demands)

    @property
    def customers(self) -> Tuple[int, ...]:
        return tuple(i for i in range(self.n_nodes) if i != self.depot)

    @property
    def bks_comparable(self) -> bool:
        """True somente se a matriz e a convencao originais foram preservadas."""
        return (
            self.cost_convention.matrix_origin is MatrixOrigin.ORIGINAL
            and self.matrix is not None
        )

    def gap_vs_bks(self, cost: float) -> float:
        """Gap percentual contra a BKS publicada, somente se comparavel.

        Levanta IncomparableBKSError quando a matriz foi trocada, quando nao ha
        BKS ou quando o problema original foi modificado.
        """
        if self.best_known is None:
            raise IncomparableBKSError(
                "sem BKS associada"
                + (f" ({self.bks_invalidated_by})" if self.bks_invalidated_by else "")
            )
        if not self.bks_comparable:
            raise IncomparableBKSError(
                "a matriz original nao foi preservada; BKS nao comparavel"
            )
        ref = self.best_known.cost
        if ref == 0:
            raise IncomparableBKSError("BKS igual a zero")
        return 100.0 * (cost - ref) / ref

    def with_matrix(
        self, matrix: Sequence[Sequence[float]], origin: MatrixOrigin, note: str
    ) -> "ProblemInstance":
        """Troca a matriz (ex.: OSRM). A BKS publicada e INVALIDADA.

        O resultado nao carrega best_known; a razao e registrada em
        bks_invalidated_by e a transformacao entra na Provenance.
        """
        if origin is MatrixOrigin.ORIGINAL:
            raise InstanceError(
                "with_matrix nao aceita origin=original; use a instancia lida"
            )
        if origin is MatrixOrigin.NONE:
            raise InstanceError("with_matrix exige uma matriz real")
        reason = (
            f"matriz substituida por '{origin.value}': BKS da instancia original "
            "nao e aplicavel"
        )
        return dataclasses.replace(
            self,
            matrix=tuple(tuple(r) for r in matrix),
            cost_convention=dataclasses.replace(
                self.cost_convention,
                matrix_origin=origin,
                distance_type=origin.value,
                rounding="none",
            ),
            best_known=None,
            bks_invalidated_by=reason,
            provenance=self.provenance.with_transformation(
                f"with_matrix({origin.value}): {note}"
            ),
        )

    def route_cost(self, route: Sequence[int]) -> float:
        """Custo de uma rota (lista de clientes; deposito implicito nas pontas)."""
        if self.matrix is None:
            raise InstanceError("instancia sem matriz: custo indisponivel")
        if not route:
            return 0.0
        d = self.depot
        total = self.matrix[d][route[0]]
        for a, b in zip(route, route[1:]):
            total += self.matrix[a][b]
        total += self.matrix[route[-1]][d]
        return total
