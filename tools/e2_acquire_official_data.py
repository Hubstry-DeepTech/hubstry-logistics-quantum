#!/usr/bin/env python3
"""Aquisição oficial E2-A — executada SOMENTE no GitHub Actions.

Modo bootstrap (primeira obtenção): adquire um subconjunto fixo de instâncias
CVRPLIB de um espelho público MIT (`PyVRP/VRPLIB`), fixado pelo commit obtido
via API, mede SHA-256 e grava um manifesto de evidência. O conteúdo é o das
instâncias CVRPLIB, mas a proveniência é declarada corretamente como espelho,
não como download direto do site CVRPLIB (cujos caminhos antigos retornaram
404 no run 50092845657). Os hashes medidos são fixados no repositório no mesmo
PR. Dados nunca entram no Git.

Também descobre candidatos Rio de Janeiro no repositório público LoggiBUD via
GitHub API e tenta baixar somente o menor JSON <= 30 MiB. Se não houver
candidato/URL acessível/arquivo compatível, a causa é gravada no manifesto sem
falhar a Trilha A.

Uso no Actions:
    python tools/e2_acquire_official_data.py --out artifacts/e2a-manifest.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from data_layer.download import sha256_file

CACHE = ROOT / "data" / "cache" / "official-e2a"
MAX_LOGGIBUD_BYTES = 30 * 1024 * 1024
CVRPLIB_MIRROR_REPO = "PyVRP/VRPLIB"
# Pequenas instâncias CVRPLIB presentes no espelho MIT: A, P e a menor X.
# E-n22-k4 não está nesse espelho; sua ausência é registrada, não mascarada.
CVRPLIB_MIRROR_PATHS = (
    "tests/data/cvrplib/A-n32-k5.vrp",
    "tests/data/cvrplib/A-n32-k5.sol",
    "tests/data/cvrplib/P-n16-k8.vrp",
    "tests/data/cvrplib/P-n16-k8.sol",
    "tests/data/cvrplib/X-n101-k25.vrp",
    "tests/data/cvrplib/X-n101-k25.sol",
)
LOGGIBUD_REPO = "thnery/loggibud"


class AcquireError(RuntimeError):
    pass


def _request(url: str, timeout: float = 120.0) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "hubstry-e2a-actions"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read()


def _github_json(url: str) -> Any:
    return json.loads(_request(url).decode("utf-8"))


def _download(url: str, dest: Path) -> dict[str, Any]:
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        data = _request(url)
        tmp.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_bytes(data)
        digest = sha256_file(tmp)
        os.replace(tmp, dest)
        return {
            "url": url,
            "sha256": digest,
            "bytes": dest.stat().st_size,
            "path": str(dest.relative_to(ROOT)),
            "status": "acquired_bootstrap",
        }
    except (OSError, urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as exc:
        raise AcquireError(f"{url}: {exc}") from exc
    finally:
        if tmp.exists():
            tmp.unlink()


def acquire_cvrplib() -> dict[str, Any]:
    """Adquire instâncias CVRPLIB de espelho MIT fixado em commit."""
    result: dict[str, Any] = {
        "catalog": "CVRPLIB",
        "mirror_repository": CVRPLIB_MIRROR_REPO,
        "mirror_license_spdx": "MIT",
        "official_cvrplib_note": (
            "URLs antigas vrp.galgos/vrp.atd retornaram 404 no bootstrap "
            "50092845657; este run usa espelho MIT e registra o commit."
        ),
        "missing_requested_family": "E-n22-k4 (ausente no espelho selecionado)",
        "assets": {},
    }
    try:
        meta = _github_json(f"https://api.github.com/repos/{CVRPLIB_MIRROR_REPO}")
        branch = meta["default_branch"]
        commit = _github_json(
            f"https://api.github.com/repos/{CVRPLIB_MIRROR_REPO}/commits/{urllib.parse.quote(branch)}"
        )["sha"]
        result.update(default_branch=branch, commit=commit)
        for repo_path in CVRPLIB_MIRROR_PATHS:
            name = Path(repo_path).name
            raw_url = f"https://raw.githubusercontent.com/{CVRPLIB_MIRROR_REPO}/{commit}/{repo_path}"
            dest = CACHE / "cvrplib" / name
            try:
                item = _download(raw_url, dest)
                item["repo_path"] = repo_path
                item["commit"] = commit
                result["assets"][name] = item
            except AcquireError as exc:
                result["assets"][name] = {"status": "failed", "error": str(exc), "url": raw_url}
    except (KeyError, urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
        result.update(status="failed", error=str(exc))
    return result


def discover_loggibud() -> dict[str, Any]:
    result: dict[str, Any] = {"repo": LOGGIBUD_REPO, "status": "not_attempted"}
    try:
        meta = _github_json(f"https://api.github.com/repos/{LOGGIBUD_REPO}")
        branch = meta["default_branch"]
        commit = _github_json(
            f"https://api.github.com/repos/{LOGGIBUD_REPO}/commits/{urllib.parse.quote(branch)}"
        )["sha"]
        license_spdx = (meta.get("license") or {}).get("spdx_id")
        tree = _github_json(
            f"https://api.github.com/repos/{LOGGIBUD_REPO}/git/trees/{commit}?recursive=1"
        )["tree"]
        candidates = []
        for entry in tree:
            path = entry.get("path", "")
            low = path.lower()
            if entry.get("type") == "blob" and "rj" in low and low.endswith(".json"):
                size = entry.get("size")
                candidates.append({"path": path, "size": size, "sha": entry.get("sha")})
        candidates.sort(key=lambda x: (x["size"] is None, x["size"] or 10**99, x["path"]))
        result.update(
            status="discovered",
            default_branch=branch,
            commit=commit,
            license_spdx=license_spdx,
            rj_json_candidates=candidates[:50],
        )
        usable = next((c for c in candidates if c["size"] is not None and c["size"] <= MAX_LOGGIBUD_BYTES), None)
        if usable is None:
            result["status"] = "no_small_rj_json"
            result["reason"] = f"nenhum JSON RJ <= {MAX_LOGGIBUD_BYTES} bytes"
            return result
        raw_url = f"https://raw.githubusercontent.com/{LOGGIBUD_REPO}/{commit}/{usable['path']}"
        dest = CACHE / "loggibud" / Path(usable["path"]).name
        info = _download(raw_url, dest)
        info["commit"] = commit
        info["repo_path"] = usable["path"]
        try:
            payload = json.loads(dest.read_text(encoding="utf-8"))
            required = {"name", "region", "origin", "vehicle_capacity", "deliveries"}
            missing = sorted(required - set(payload)) if isinstance(payload, dict) else required
            if missing:
                info["schema_status"] = "incompatible"
                info["schema_missing"] = missing
            else:
                info["schema_status"] = "compatible"
                info["deliveries"] = len(payload["deliveries"])
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            info["schema_status"] = "not_json_or_parse_error"
            info["schema_error"] = str(exc)
        result["sample"] = info
        result["status"] = "sample_acquired" if info.get("schema_status") == "compatible" else "sample_incompatible"
        return result
    except (KeyError, AcquireError, urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
        result.update(status="failed", error=str(exc))
        return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    cvrplib = acquire_cvrplib()
    manifest = {
        "schema_version": 2,
        "mode": "bootstrap_first_acquisition",
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "runner": os.environ.get("RUNNER_OS", "unknown"),
        "cvrplib": cvrplib,
        "loggibud": discover_loggibud(),
        "notes": [
            "SHA-256 medido nesta primeira obtencao deve ser fixado no manifesto versionado antes de qualquer benchmark.",
            "Os dados ficam somente no cache/artifact do Actions; nao sao adicionados ao Git.",
        ],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    failures = [v for v in cvrplib.get("assets", {}).values() if v.get("status") == "failed"]
    return 1 if failures or cvrplib.get("status") == "failed" else 0


if __name__ == "__main__":
    raise SystemExit(main())
