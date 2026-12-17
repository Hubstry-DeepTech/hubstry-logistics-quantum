# data_layer (S02)

Contrato de dados da Etapa 1. Não altera o caminho stdlib de `run_mvp.py`.

| Módulo | Função |
|---|---|
| `instance.py` | `ProblemInstance` e `Provenance` imutáveis; `CVRP` x `VRPTW` validados; BKS separada de ótimo comprovado; `with_matrix` invalida a BKS |
| `cvrplib.py` | Leitor CVRPLIB/Solomon sobre `vrplib` (requer `requirements-research.txt`) |
| `loggibud.py` | Leitor LoggiBUD (JSON, MIT) em stdlib; sem matriz (S03) |
| `download.py` | Download com SHA-256 obrigatório; falha sem hash, sem rede ou com hash divergente |
| `sources.py` | Fontes, licenças e natureza; nenhum hash é inventado |

Convenções preservadas no leitor CVRPLIB: `EUC_2D` usa arredondamento `nint` (TSPLIB/CVRPLIB), `CEIL_2D`/`FLOOR_2D`/`EXACT_2D` como no `vrplib`, `EXPLICIT` sem alteração. Solomon: euclidiana sem arredondamento, janelas e serviço preservados.

Downloads gravam em `data/cache/` (ignorado pelo git). Uso, por quem tem rede e o hash esperado:

```bash
python -m data_layer.download <url> <sha256-esperado>
```

Limitações: ver [docs/validation/S02_NOTES.md](../docs/validation/S02_NOTES.md).
