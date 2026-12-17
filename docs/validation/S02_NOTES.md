# S02 — Notas de validação e limitações

## O que foi testado (tests/test_data_layer.py)
- Provenance e ProblemInstance imutáveis; SHA-256, data e licença validados.
- CVRP lido do formato CVRPLIB: matriz, demanda, capacidade, depósito e arredondamento `nint` preservados.
- VRPTW lido do formato Solomon: janelas e tempos de serviço preservados; CVRP com janelas e VRPTW sem janelas são rejeitados (nunca descartadas em silêncio).
- BKS lida de `.sol` é `BKS`, não `otimo_comprovado`; `with_matrix` (ex.: OSRM) remove a BKS e `gap_vs_bks` passa a falhar.
- LoggiBUD: leitor MIT, sem matriz, com coordenadas (lng, lat); licença diferente de MIT e esquema inválido são recusados.
- Download: recusa sem hash; descarta arquivo com hash divergente; falha com mensagem clara sem rede (servidor HTTP local de teste).

## Limitações registradas
1. **Aquisição CVRPLIB concluída por espelho MIT.** O bootstrap Actions `50093404334` mediu e fixou SHA-256 de A-n32-k5, P-n16-k8 e X-n101-k25 (e `.sol`) no commit `309f18900f54a91ec3aeaf8b840c0db351aa8c5d` de `PyVRP/VRPLIB`. Runs seguintes usam `download_verified`. O catálogo CVRPLIB direto retornou 404; a proveniência declara o espelho. `E-n22-k4` não existe nesse espelho e ficou ausente, sem substituição silenciosa.
2. **LoggiBUD Rio não adquirido.** O workflow alcançou o repositório, mas não achou JSON RJ <=30 MiB no commit descoberto. A API não expôs SPDX; o README declara MIT. O leitor segue testado por fixture. **Atualização (E2-C):** o repositório oficial `loggi/loggibud` é inacessível (404), a cópia `thnery/loggibud` não tem LICENSE nem dados e o link do dataset retorna 404; a limitação está registrada e a Trilha B usa instância derivada do OpenStreetMap, não LoggiBUD (ver `docs/audit/PROVENANCE.md` e `VALIDATION_REPORT.md`). Nenhum hash LoggiBUD foi inventado. Isso não bloqueia Trilha A.
3. **Licença do catálogo CVRPLIB original.** Não foi encontrada licença verificável no catálogo original; o espelho é MIT. O uso dos bytes permanece restrito a pesquisa e não há redistribuição no Git.
4. **Natureza dos dados.** CVRPLIB X/A/P: sintéticas. LoggiBUD: derivada (sintetizada de fontes públicas segundo o projeto), não real.
5. **Convenção Solomon.** O arquivo não impõe arredondamento; o leitor usa distância euclidiana sem arredondamento. Uma BKS de VRPTW deve declarar a sua convenção; não há BKS de VRPTW associada nesta etapa.
