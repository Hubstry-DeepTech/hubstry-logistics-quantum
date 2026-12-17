#!/usr/bin/env python3
"""E2-C: descoberta de fontes (somente no GitHub Actions).

1. Repositorio OFICIAL loggi/loggibud: licenca, commit, arvore, JSONs RJ/CVRP,
   links de dados no README/docs (HEAD de cada .zip: status e tamanho).
2. Geofabrik (sudeste do Brasil): cabecalhos do .osm.pbf (tamanho, Last-Modified).
Grava manifesto JSON; nao baixa dados grandes.
"""

import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO = "loggi/loggibud"
GEOFABRIK = "https://download.geofabrik.de/south-america/brazil/sudeste-latest.osm.pbf"


def req(url, method="GET", timeout=60):
    headers = {"User-Agent": "hubstry-e2c-discover", "Accept": "application/vnd.github+json"}
    tok = os.environ.get("GITHUB_TOKEN")
    parsed = urllib.parse.urlparse(url)
    if tok and parsed.scheme == "https" and parsed.hostname == "api.github.com":
        headers["Authorization"] = f"Bearer {tok}"
    r = urllib.request.Request(url, headers=headers, method=method)
    return urllib.request.urlopen(r, timeout=timeout)


def gh(path):
    with req(f"https://api.github.com/{path}") as resp:
        return json.loads(resp.read().decode())


def head(url):
    try:
        with req(url, method="HEAD") as resp:
            return {"url": url, "status": resp.status, "final_url": resp.geturl(),
                    "length": resp.headers.get("Content-Length"), "type": resp.headers.get("Content-Type"),
                    "last_modified": resp.headers.get("Last-Modified")}
    except urllib.error.HTTPError as e:
        return {"url": url, "status": e.code, "error": str(e)}
    except Exception as e:  # noqa: BLE001
        return {"url": url, "status": None, "error": f"{type(e).__name__}: {e}"}


def loggibud(REPO):
    out = {"repo": REPO}
    try:
        meta = gh(f"repos/{REPO}")
        out.update(full_name=meta["full_name"], fork=meta["fork"], license_spdx=(meta.get("license") or {}).get("spdx_id"),
                   license_name=(meta.get("license") or {}).get("name"), default_branch=meta["default_branch"],
                   pushed_at=meta["pushed_at"], archived=meta["archived"], size_kb=meta["size"])
        commit = gh(f"repos/{REPO}/commits/{meta['default_branch']}")["sha"]
        out["commit"] = commit
        tree = gh(f"repos/{REPO}/git/trees/{commit}?recursive=1")["tree"]
        out["tree_truncated"] = bool(gh(f"repos/{REPO}/git/trees/{commit}?recursive=1").get("truncated"))
        files = [{"path": e["path"], "size": e.get("size")} for e in tree if e["type"] == "blob"]
        out["n_files"] = len(files)
        out["json_files"] = [f for f in files if f["path"].lower().endswith(".json")][:100]
        out["rj_or_cvrp_files"] = [f for f in files if re.search(r"(rj|cvrp)", f["path"].lower())][:200]
        out["license_files"] = [f for f in files if "license" in f["path"].lower()]
        out["doc_files"] = [f["path"] for f in files if f["path"].lower().endswith((".md", ".rst"))][:80]
        urls = set()
        for f in files:
            if f["path"].lower().endswith((".md", ".rst", ".txt")) and (f["size"] or 0) < 200000:
                try:
                    raw = req(f"https://raw.githubusercontent.com/{REPO}/{commit}/{f['path']}").read().decode("utf-8", "replace")
                except Exception:  # noqa: BLE001
                    continue
                for u in re.findall(r"https?://[^\s)>\"']+", raw):
                    if re.search(r"(zip|tar|gz|osrm|drive\.google|s3|storage|download|dataset)", u, re.I):
                        urls.add((f["path"], u.rstrip(".,;")))
        out["data_links"] = [{"found_in": p, **head(u)} for p, u in sorted(urls)][:40]
        if os.path.exists("LICENSE_loggibud"):  # nunca existe; so para clareza
            pass
        try:
            lic = req(f"https://raw.githubusercontent.com/{REPO}/{commit}/LICENSE").read().decode("utf-8", "replace")
            out["license_text_head"] = lic[:200]
        except Exception as e:  # noqa: BLE001
            out["license_text_head"] = f"indisponivel: {e}"
        out["status"] = "discovered"
    except Exception as e:  # noqa: BLE001
        out.update(status="failed", error=f"{type(e).__name__}: {e}")
    return out


def search_and_org():
    out = {}
    for name, path in (
        ("search_loggibud", "search/repositories?q=loggibud&per_page=30"),
        ("org_loggi_repos", "orgs/loggi/repos?per_page=100"),
        ("user_loggi_repos", "users/loggi/repos?per_page=100"),
        ("fork_thnery", "repos/thnery/loggibud"),
    ):
        try:
            d = gh(path)
            if name.startswith("search"):
                d = [{"full_name": r["full_name"], "fork": r["fork"], "stars": r["stargazers_count"],
                      "license": (r.get("license") or {}).get("spdx_id"), "pushed_at": r["pushed_at"],
                      "description": r.get("description")} for r in d.get("items", [])]
            elif isinstance(d, list):
                d = [{"full_name": r["full_name"], "fork": r["fork"], "license": (r.get("license") or {}).get("spdx_id"),
                      "pushed_at": r["pushed_at"]} for r in d]
            else:
                d = {k: d.get(k) for k in ("full_name", "fork", "default_branch", "pushed_at")} | {
                    "license": (d.get("license") or {}).get("spdx_id"),
                    "parent": (d.get("parent") or {}).get("full_name"), "source": (d.get("source") or {}).get("full_name")}
            out[name] = d
        except Exception as e:  # noqa: BLE001
            out[name] = f"{type(e).__name__}: {e}"
    return out


def main(path):
    doc = {"loggibud": loggibud("loggi/loggibud"), "loggibud_thnery": loggibud("thnery/loggibud"), "related": search_and_org(), "geofabrik_sudeste": head(GEOFABRIK)}
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(doc, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
