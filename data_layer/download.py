"""
Download verificado por SHA-256 (stdlib).

Regras (docs/specs/S02/requirements.md, criterio 4):
  * sem hash esperado (64 hex) o download NAO e tentado e a funcao falha;
  * sem acesso de rede, a funcao falha com mensagem clara;
  * hash divergente: o arquivo baixado e removido e a funcao falha;
  * somente URLs https/http explicitas; nenhum dado e versionado no git
    (cache em data/cache/, ignorado pelo .gitignore).

Uso (por quem tem acesso de rede e o hash esperado):
    python -m data_layer.download <url> <sha256-esperado> [destino]
"""

from __future__ import annotations

import hashlib
import os
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional

DEFAULT_CACHE = Path(__file__).resolve().parent.parent / "data" / "cache"
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class DownloadError(RuntimeError):
    """Falha de acesso/rede."""


class MissingHashError(DownloadError):
    """Hash esperado ausente ou malformado: o download e recusado."""


class HashMismatchError(DownloadError):
    """Conteudo baixado nao corresponde ao SHA-256 esperado."""


def sha256_file(path: str | Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def download_verified(
    url: str,
    expected_sha256: Optional[str],
    dest_dir: str | Path = DEFAULT_CACHE,
    *,
    timeout: float = 60.0,
) -> Path:
    """Baixa ``url`` para ``dest_dir`` e confere o SHA-256. Retorna o caminho."""
    if not expected_sha256 or not _SHA256_RE.match(expected_sha256.lower()):
        raise MissingHashError(
            "download recusado: informe o SHA-256 esperado (64 caracteres hex); "
            "dado sem hash verificavel nao entra no projeto"
        )
    expected = expected_sha256.lower()
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise DownloadError(f"URL invalida: {url!r}")

    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    name = os.path.basename(parsed.path) or "download.bin"
    final = dest_dir / name

    # Cache valido: reutiliza somente se o hash confere.
    if final.exists() and sha256_file(final) == expected:
        return final

    fd, tmp_name = tempfile.mkstemp(dir=dest_dir, suffix=".part")
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "hubstry-data-layer"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp, open(tmp, "wb") as out:
                for block in iter(lambda: resp.read(1 << 20), b""):
                    out.write(block)
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            raise DownloadError(
                f"sem acesso a {url}: {exc}. Verifique a rede ou execute em "
                "ambiente com acesso; nenhum dado foi gravado."
            ) from exc
        got = sha256_file(tmp)
        if got != expected:
            raise HashMismatchError(
                f"SHA-256 divergente para {url}: esperado {expected}, obtido {got}; "
                "arquivo descartado"
            )
        os.replace(tmp, final)
        return final
    finally:
        if tmp.exists():
            tmp.unlink()


def main(argv: Optional[list] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) < 2:
        print(__doc__)
        return 2
    url, sha = argv[0], argv[1]
    dest = argv[2] if len(argv) > 2 else DEFAULT_CACHE
    try:
        path = download_verified(url, sha, dest)
    except DownloadError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1
    print(f"OK {path} sha256={sha256_file(path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
