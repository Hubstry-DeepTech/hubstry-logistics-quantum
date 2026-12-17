# E2-A — Aquisição oficial de dados no GitHub Actions

A obtenção de dados ocorre **somente** no workflow `E2-A Official Data Acquisition`, nunca no ambiente local do agente ou no notebook do proprietário.

## Bootstrap de primeira aquisição
1. O workflow consulta o commit atual do espelho público MIT `PyVRP/VRPLIB` e baixa as instâncias CVRPLIB `A-n32-k5`, `P-n16-k8`, `X-n101-k25` e os respectivos `.sol`, por URL raw fixada no commit. O conteúdo continua sendo das instâncias CVRPLIB; a proveniência declara corretamente o espelho e sua licença MIT.
2. Mede SHA-256, registra URL efetiva, commit, tamanho, data e runner em `e2a-bootstrap-manifest.json` e testa leitura com `vrplib`.
3. `E-n22-k4` foi solicitado inicialmente, mas não existe no espelho selecionado e fica registrado como ausente, sem substituição silenciosa.
4. Descobre via GitHub API os JSONs Rio (`rj`) no repositório público `thnery/loggibud`; tenta somente o menor JSON até 30 MiB e registra êxito, incompatibilidade de esquema ou falha de acesso.
5. O manifesto é publicado como Job Summary e artifact. Dados não entram no Git.

O primeiro run contra os caminhos antigos diretos do CVRPLIB (`vrp.galgos`/`vrp.atd-lab`) retornou 404. Esta é a evidência para usar o espelho MIT, em vez de afirmar download direto do catálogo oficial.

Após a primeira execução bem-sucedida, os hashes medidos devem ser copiados para o manifesto versionado (`data_layer/sources.py`) e a aquisição seguinte deve usar `download_verified`, que exige hash prévio. Não se inventa hash.

## Critérios de bloqueio
- Falha do espelho CVRPLIB: o job falha, porque Trilha A é obrigatória.
- Falha/inacessibilidade LoggiBUD: o manifesto registra URL/causa; Trilha A segue, conforme a regra da etapa.
- Arquivo LoggiBUD com esquema diferente: registrar a incompatibilidade; não adaptar silenciosamente.
