"""
Testes da camada de dados (S02).

Fixtures em tests/fixtures/ sao escritas para teste (nao sao instancias
oficiais). Os testes que dependem de ``vrplib`` sao pulados quando o pacote
nao esta instalado; a CI instala requirements-research.txt.
"""

import dataclasses
import hashlib
import http.server
import os
import socket
import sys
import threading

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from data_layer import (  # noqa: E402
    BestKnown,
    BestKnownKind,
    CostConvention,
    IncomparableBKSError,
    InstanceError,
    MatrixOrigin,
    Nature,
    ProblemInstance,
    ProblemType,
    Provenance,
)
from data_layer.download import (  # noqa: E402
    DownloadError,
    HashMismatchError,
    MissingHashError,
    download_verified,
    sha256_file,
)
from data_layer.loggibud import InstanceFormatError, read_loggibud_cvrp  # noqa: E402
from data_layer.sources import SOURCES  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures")
SHA = "a" * 64


def _prov(license_="CC BY-NC-SA 4.0 (fixture do projeto)", nature=Nature.SYNTHETIC):
    return Provenance(
        source_name="fixture de teste",
        url="file:tests/fixtures",
        version="1",
        license=license_,
        sha256=SHA,
        nature=nature,
        retrieved_at="2026-12-17",
    )


# ---------------------------------------------------------------- Provenance
def test_provenance_exige_sha256_valido():
    with pytest.raises(InstanceError):
        dataclasses.replace(_prov(), sha256="xyz")
    with pytest.raises(InstanceError):
        dataclasses.replace(_prov(), retrieved_at="17/12/2026")


def test_provenance_transformacoes_sao_acumuladas_sem_mutar():
    p = _prov()
    q = p.with_transformation("passo 1")
    assert p.transformations == () and q.transformations == ("passo 1",)
    with pytest.raises(dataclasses.FrozenInstanceError):
        p.version = "2"  # type: ignore[misc]


# ---------------------------------------------------------------- CVRPLIB
def test_cvrplib_preserva_matriz_arredondamento_capacidade_demanda():
    pytest.importorskip("vrplib")
    from data_layer.cvrplib import read_cvrplib

    inst = read_cvrplib(os.path.join(FIX, "tiny_cvrp.vrp"), _prov())
    assert inst.problem_type is ProblemType.CVRP
    assert inst.instance_id == "TINY-n5-k2"
    assert inst.depot == 0 and inst.capacity == 10
    assert inst.demands == (0, 4, 5, 6, 3)
    cc = inst.cost_convention
    assert cc.matrix_origin is MatrixOrigin.ORIGINAL
    assert cc.distance_type == "EUC_2D" and cc.rounding == "nint"
    m = inst.matrix
    # (0,0)-(3,4)=5 ; (0,0)-(6,8)=10 ; (0,0)-(1,1)=1.414->1 ;
    # (3,4)-(1,1)=3.606->4 ; (3,4)-(0,5)=3.162->3 ; (6,8)-(0,5)=6.708->7
    assert m[0][1] == 5 and m[0][2] == 10 and m[0][4] == 1
    assert m[1][4] == 4 and m[1][3] == 3 and m[2][3] == 7
    assert all(m[i][j] == m[j][i] for i in range(5) for j in range(5))
    assert all(m[i][i] == 0 for i in range(5))
    assert any("read_cvrplib" in t for t in inst.provenance.transformations)
    assert inst.time_windows is None


def test_cvrplib_rounding_override_registrado():
    pytest.importorskip("vrplib")
    from data_layer.cvrplib import read_cvrplib

    inst = read_cvrplib(
        os.path.join(FIX, "tiny_cvrp.vrp"), _prov(), rounding_override="none"
    )
    assert inst.cost_convention.rounding == "none"
    assert abs(inst.matrix[0][4] - 2 ** 0.5) < 1e-9


def test_vrptw_solomon_classificado_e_preserva_janelas():
    pytest.importorskip("vrplib")
    from data_layer.cvrplib import read_cvrplib

    inst = read_cvrplib(
        os.path.join(FIX, "tiny_solomon.txt"), _prov(), instance_format="solomon"
    )
    assert inst.problem_type is ProblemType.VRPTW
    assert inst.time_windows == ((0, 100), (10, 50), (20, 80), (0, 100))
    assert inst.service_times == (0, 10, 10, 10)
    assert inst.num_vehicles == 2 and inst.capacity == 20
    assert inst.cost_convention.rounding == "none"


def test_cvrp_com_janelas_e_rejeitado_e_vrptw_sem_janelas_tambem():
    base = dict(
        instance_id="x",
        depot=0,
        demands=(0, 1),
        capacity=5,
        matrix=((0, 1), (1, 0)),
        cost_convention=CostConvention(MatrixOrigin.ORIGINAL, "EXPLICIT", "none", "min"),
        provenance=_prov(),
    )
    with pytest.raises(InstanceError):  # janelas nao podem ser descartadas
        ProblemInstance(
            problem_type=ProblemType.CVRP,
            time_windows=((0, 9), (0, 9)),
            service_times=(0, 0),
            **base,
        )
    with pytest.raises(InstanceError):
        ProblemInstance(problem_type=ProblemType.VRPTW, **base)


def test_bks_separada_de_otimo_comprovado():
    pytest.importorskip("vrplib")
    from data_layer.cvrplib import read_cvrplib, read_cvrplib_best_known

    bk = read_cvrplib_best_known(
        os.path.join(FIX, "tiny_cvrp.sol"), source="fixture (valor declarado)"
    )
    assert bk.kind is BestKnownKind.BKS and bk.kind is not BestKnownKind.PROVEN_OPTIMAL
    assert bk.cost == 22
    with pytest.raises(InstanceError):  # sem fonte da publicacao
        BestKnown(cost=1.0, kind=BestKnownKind.PROVEN_OPTIMAL, source="")
    inst = read_cvrplib(os.path.join(FIX, "tiny_cvrp.vrp"), _prov(), best_known=bk)
    assert inst.bks_comparable
    assert inst.gap_vs_bks(22) == 0.0
    assert inst.gap_vs_bks(24) == pytest.approx(100 * 2 / 22)


def test_trocar_matriz_invalida_bks():
    pytest.importorskip("vrplib")
    from data_layer.cvrplib import read_cvrplib, read_cvrplib_best_known

    bk = read_cvrplib_best_known(os.path.join(FIX, "tiny_cvrp.sol"), source="fixture")
    inst = read_cvrplib(os.path.join(FIX, "tiny_cvrp.vrp"), _prov(), best_known=bk)
    novo = inst.with_matrix(
        [[0, 7, 7, 7, 7]] + [[7, 0, 7, 7, 7]] * 4, MatrixOrigin.OSRM, "teste"
    )
    assert novo.best_known is None and novo.bks_invalidated_by
    assert not novo.bks_comparable
    with pytest.raises(IncomparableBKSError):
        novo.gap_vs_bks(10)
    assert inst.best_known is bk  # original intocado (imutavel)
    assert any("with_matrix(osrm)" in t for t in novo.provenance.transformations)
    # nao e possivel reanexar a BKS a uma matriz trocada
    with pytest.raises(InstanceError):
        dataclasses.replace(novo, best_known=bk)


# ---------------------------------------------------------------- LoggiBUD
def test_loggibud_le_fixture_rj_mit_sem_matriz():
    inst = read_loggibud_cvrp(
        os.path.join(FIX, "loggibud_tiny.json"), _prov(license_="MIT")
    )
    assert inst.problem_type is ProblemType.CVRP
    assert inst.depot == 0 and inst.n_nodes == 4
    assert inst.demands == (0, 4, 5, 3) and inst.capacity == 10
    assert inst.coordinate_system == "wgs84_lng_lat"
    assert inst.coordinates[0] == (-43.2096, -22.9035)
    assert inst.matrix is None
    assert inst.cost_convention.matrix_origin is MatrixOrigin.NONE
    assert inst.best_known is None and inst.region == "rj-fixture"
    assert inst.provenance.license == "MIT"
    assert any("matriz NAO fornecida" in t for t in inst.provenance.transformations)
    with pytest.raises(InstanceError):
        inst.route_cost([1, 2])  # sem matriz: custo indisponivel


def test_loggibud_recusa_licenca_diferente_de_mit_e_esquema_invalido(tmp_path):
    with pytest.raises(InstanceError):
        read_loggibud_cvrp(os.path.join(FIX, "loggibud_tiny.json"), _prov())
    bad = tmp_path / "bad.json"
    bad.write_text('{"name": "x", "region": "r", "origin": {"lng": 0, "lat": 0},'
                   ' "deliveries": [{"id": "a", "point": {"lng": 0, "lat": 0}, "size": 1}]}')
    with pytest.raises(InstanceFormatError):  # falta vehicle_capacity
        read_loggibud_cvrp(str(bad), _prov(license_="MIT"))
    dup = tmp_path / "dup.json"
    dup.write_text('{"name": "x", "region": "r", "origin": {"lng": 0, "lat": 0},'
                   ' "vehicle_capacity": 5, "deliveries": ['
                   '{"id": "a", "point": {"lng": 0, "lat": 0}, "size": 1},'
                   '{"id": "a", "point": {"lng": 1, "lat": 1}, "size": 1}]}')
    with pytest.raises(InstanceFormatError):
        read_loggibud_cvrp(str(dup), _prov(license_="MIT"))


def test_loggibud_esquema_documentado_sem_region_deriva_regiao_do_nome():
    inst = read_loggibud_cvrp(
        os.path.join(FIX, "loggibud_documented_schema.json"), _prov(license_="MIT")
    )
    assert inst.instance_id == "rj-0-cvrp-0" and inst.region == "rj"
    assert inst.capacity == 120 and inst.demands == (0, 2, 8) and inst.matrix is None


def test_registro_de_fontes_nao_inventa_hash():
    assert "NAO VERIFICADA" in SOURCES["loggibud"].license     # sem LICENSE verificavel
    assert "404" in SOURCES["loggibud"].note and "NAO e LoggiBUD" in SOURCES["loggibud"].note
    assert SOURCES["loggibud"].nature is Nature.DERIVED
    assert SOURCES["cvrplib_x"].nature is Nature.SYNTHETIC
    assert all(s.expected_sha256 is None for s in SOURCES.values())


# ---------------------------------------------------------------- Download
class _Handler(http.server.BaseHTTPRequestHandler):
    BODY = b"conteudo de teste\n"

    def do_GET(self):  # noqa: N802
        self.send_response(200)
        self.send_header("Content-Length", str(len(self.BODY)))
        self.end_headers()
        self.wfile.write(self.BODY)

    def log_message(self, *args):  # silencia o log
        pass


@pytest.fixture()
def servidor_local():
    srv = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_port}/arquivo.txt"
    srv.shutdown()
    srv.server_close()


def test_download_recusa_sem_hash(tmp_path):
    with pytest.raises(MissingHashError):
        download_verified("http://127.0.0.1:9/x", None, tmp_path)
    with pytest.raises(MissingHashError):
        download_verified("http://127.0.0.1:9/x", "curto", tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_download_confere_hash_e_descarta_divergente(servidor_local, tmp_path):
    ok = hashlib.sha256(_Handler.BODY).hexdigest()
    path = download_verified(servidor_local, ok, tmp_path)
    assert path.read_bytes() == _Handler.BODY and sha256_file(path) == ok

    outro = tmp_path / "outro"
    with pytest.raises(HashMismatchError):
        download_verified(servidor_local, "0" * 64, outro)
    assert list(outro.iterdir()) == []  # nada permanece em disco


def test_download_sem_acesso_falha_com_mensagem_clara(tmp_path):
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    porta = s.getsockname()[1]
    s.close()  # porta fechada: conexao recusada
    with pytest.raises(DownloadError) as exc:
        download_verified(f"http://127.0.0.1:{porta}/x", "b" * 64, tmp_path, timeout=3)
    assert "sem acesso" in str(exc.value)
    assert list(tmp_path.iterdir()) == []


# ---------------------------------------------------------------- Rotulos S01
def test_rotulo_da_amostra_nao_afirma_gps_real():
    from iot_layer.iot_bridge import IoTBridge

    src = IoTBridge(seed=42).data_source
    assert "real GPS" not in src and "unverified" in src
