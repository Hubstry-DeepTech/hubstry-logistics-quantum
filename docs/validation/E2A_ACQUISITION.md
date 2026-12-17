# E2-A — Aquisição oficial de dados no GitHub Actions

A obtenção de dados oficiais ocorre **somente** no workflow `E2-A Official Data Acquisition`, nunca no ambiente local do agente ou no notebook do proprietário.

## Bootstrap de primeira aquisição
1. O workflow baixa o subconjunto fixo CVRPLIB `A-n32-k5`, `E-n22-k4`, `P-n16-k8`, `X-n101-k25` e os respectivos `.sol` de origem oficial.
2. Mede SHA-256, registra URL efetiva, tamanho, data e runner em `e2a-bootstrap-manifest.json` e testa leitura com `vrplib`.
3. Descobre via GitHub API os JSONs Rio (`rj`) no repositório público `thnery/loggibud`, licença MIT; tenta somente o menor JSON até 30 MiB e registra êxito, incompatibilidade de esquema ou falha de acesso.
4. O manifesto é publicado como Job Summary e artifact. Dados não entram no Git.

Após a primeira execução bem-sucedida, os hashes medidos devem ser copiados para o manifesto versionado (`data_layer/sources.py`) e a aquisição seguinte deve usar `download_verified`, que exige hash prévio. Não se inventa hash.

## Critérios de bloqueio
- Falha CVRPLIB: o job falha, porque Trilha A é obrigatória.
- Falha/inacessibilidade LoggiBUD: o manifesto registra URL/causa; Trilha A segue, conforme a regra da etapa.
- Arquivo LoggiBUD com esquema diferente: registrar a incompatibilidade; não adaptar silenciosamente.
