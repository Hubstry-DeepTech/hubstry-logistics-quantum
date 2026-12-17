# E2-A — Aquisição de dados no GitHub Actions

A obtenção ocorre **somente** no workflow `E2-A Official Data Acquisition`, nunca no ambiente local do agente ou no notebook do proprietário. Os dados ficam em cache/artifact Actions e não entram no Git.

## Evidência de primeira aquisição e hashes fixados
O bootstrap Actions **50093404334** (17/12/2026) baixou e mediu os hashes abaixo. Os hashes foram fixados em `data_layer/sources.py`; runs seguintes usam `download_verified`, que recusa conteúdo divergente antes de o teste ler os arquivos.

| Artefato CVRPLIB | SHA-256 |
|---|---|
| A-n32-k5.vrp | `2ebedd0631c4c56c08ba3b1476ac874a7d54cc448bd3795de534f43b2c099ce2` |
| A-n32-k5.sol | `a23da588e19d97533c94fb574ed42edfade007465d7448e4840885b0888404ca` |
| P-n16-k8.vrp | `122bf4349112f700d351def4ffee143f146346f2ec6e5618af07513d5cf8be7b` |
| P-n16-k8.sol | `e80109e94ee65cf026a0fb8f7431ac3945974f961e6ff8b573e7fba5b8396cce` |
| X-n101-k25.vrp | `38ba943084fc5ef2e7e681bfad2c926ec93c5870dbe2d180cc02b08f748113cb` |
| X-n101-k25.sol | `fe64a62947aa1c8379bb5a119ccdb774bb963ec50d13e5e00bee878d067e4f1c` |

## Proveniência exata
Os bytes vêm do espelho público MIT [`PyVRP/VRPLIB`](https://github.com/PyVRP/VRPLIB), commit `309f18900f54a91ec3aeaf8b840c0db351aa8c5d`, paths `tests/data/cvrplib/`. O conteúdo são instâncias CVRPLIB, mas o relatório **não** afirma download direto do catálogo oficial. Os caminhos tentados no catálogo antigo `vrp.galgos`/`vrp.atd-lab` retornaram HTTP 404 no bootstrap anterior **50092845657**. O espelho não contém `E-n22-k4`; a ausência está registrada, sem substituição silenciosa.

Os `.sol` são BKS publicadas: BKS não é ótimo comprovado. CVRP é lido com matriz/origem/convenção originais; BKS é usada somente enquanto essa matriz não for substituída.

## LoggiBUD Rio
A descoberta no GitHub Actions alcançou o repositório `thnery/loggibud`, commit `cda04c23750e20d9eae781e53753e345fae9b6d2`, mas não encontrou JSON Rio (`rj`) de até 30 MiB; `license_spdx` também veio ausente na API (o README do projeto declara MIT). Não houve amostra oficial compatível, portanto nenhum hash LoggiBUD foi inventado e a Trilha B continua bloqueada até haver arquivo publicamente acessível e licenciável. Isso **não bloqueia a Trilha A**.

## Verificação no workflow
O job instala `requirements-research.txt`, restaura cache indexado pelo hash de `sources.py`, baixa cada artefato com hash fixado e roda `tests/test_e2a_official_data.py`. O manifesto da execução contém URL, commit, hash, tamanho, data e resultado de descoberta LoggiBUD.
