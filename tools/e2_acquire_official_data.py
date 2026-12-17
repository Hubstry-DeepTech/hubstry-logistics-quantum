#!/usr/bin/env python3
"""Aquisição E2-A verificada — executada SOMENTE no GitHub Actions.

Baixa o subconjunto CVRPLIB fixado em ``data_layer.sources`` com
``download_verified``: cada arquivo precisa conferir o SHA-256 medido no
primeiro bootstrap Actions (run 50093404334) antes de entrar no cache. Também
redescobre LoggiBUD Rio e registra a limitação sem bloquear a Trilha A.

Dados ficam em data/cache/ (gitignored); o manifesto é artifact/Job Summary.
"""

from __future__ import annotations

import argparse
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

from data_layer.download import DownloadError, download_verified, sha256_file
from data_layer.sources import OFFICIAL_CVRPLIB_ASSETS

CACHE = ROOT / "data" / "cache" / "official-e2a"
MAX_LOGGIBUD_BYTES = 30 * 1024 * 1024
LOGGIBUD_REPO = "thnery/loggibud"


def _request(url: str, timeout: float = 120.0) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "hubstry-e2a-actions"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read()


def _github_json(url: str) -> Any:
    return json.loads(_request(url).decode("utf-8"))


def acquire_cvrplib_verified() -> dict[str, Any]:
    result: dict[str, Any] = {"status": "verified", "assets": {}, "catalog": "CVRPLIB"}
    for asset in OFFICIAL_CVRPLIB_ASSETS:
        try:
            path = download_verified(asset.url, asset.sha256, CACHE / "cvrplib")
            result["assets"][asset.key] = {
                "status": "verified_fixed_hash",
                "url": asset.url,
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
                "path": str(path.relative_to(ROOT)),
                "version": asset.version,
                "license": asset.license,
                "nature": asset.nature.value,
                "retrieved_at": asset.retrieved_at,
            }
        except DownloadError as exc:
            result["assets"][asset.key] = {"status": "failed", "error": str(exc), "url": asset.url}
            result["status"] = "failed"
    return result


def discover_loggibud() -> dict[str, Any]:
    result: dict[str, Any] = {"repo": LOGGIBUD_REPO, "status": "not_attempted"}
    try:
        meta = _github_json(f"https://api.github.com/repos/{LOGGIBUD_REPO}")
        branch = meta["default_branch"]
        commit = _github_json(f"https://api.github.com/repos/{LOGGIBUD_REPO}/commits/{urllib.parse.quote(branch)}")["sha"]
        tree = _github_json(f"https://api.github.com/repos/{LOGGIBUD_REPO}/git/trees/{commit}?recursive=1")["tree"]
        candidates = [
            {"path": e.get("path"), "size": e.get("size"), "sha": e.get("sha")}
            for e in tree
            if e.get("type") == "blob" and "rj" in e.get("path", "").lower() and e.get("path", "").lower().endswith(".json")
        ]
        candidates.sort(key=lambda x: (x["size"] is None, x["size"] or 10**99, x["path"]))
        result.update(default_branch=branch, commit=commit, license_spdx=(meta.get("license") or {}).get("spdx_id"), rj_json_candidates=candidates[:50])
        usable = next((c for c in candidates if c["size"] is not None and c["size"] <= MAX_LOGGIBUD_BYTES), None)
        if usable is None:
            result.update(status="no_small_rj_json", reason=f"nenhum JSON RJ <= {MAX_LOGGIBUD_BYTES} bytes")
            return result
        # Não adapta o esquema silenciosamente: apenas registra o candidato.
        result.update(status="candidate_available", selected=usable)
        return result
    except (KeyError, urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
        result.update(status="failed", error=str(exc))
        return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    cvrplib = acquire_cvrplib_verified()
    manifest = {
        "schema_version": 3,
        "mode": "verified_fixed_hash",
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "runner": os.environ.get("RUNNER_OS", "unknown"),
        "cvrplib": cvrplib,
        "loggibud": discover_loggibud(),
        "notes": [
            "Hashes CVRPLIB foram medidos no primeiro bootstrap Actions 50093404334 e fixados em data_layer/sources.py.",
            "Dados ficam somente no cache/artifact do Actions; nao sao adicionados ao Git.",
        ],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 1 if cvrplib["status"] == "failed" else 0


if __name__ == "__main__":
    raise SystemExit(main())
