# S02 — Notas de validação e limitações

## O que foi testado (tests/test_data_layer.py)
- Provenance e ProblemInstance imutáveis; SHA-256, data e licença validados.
- CVRP lido do formato CVRPLIB: matriz, demanda, capacidade, depósito e arredondamento `nint` preservados.
- VRPTW lido do formato Solomon: janelas e tempos de serviço preservados; CVRP com janelas e VRPTW sem janelas são rejeitados (nunca descartadas em silêncio).
- BKS lida de `.sol` é `BKS`, não `otimo_comprovado`; `with_matrix` (ex.: OSRM) remove a BKS e `gap_vs_bks` passa a falhar.
- LoggiBUD: leitor MIT, sem matriz, com coordenadas (lng, lat); licença diferente de MIT e esquema inválido são recusados.
- Download: recusa sem hash; descarta arquivo com hash divergente; falha com mensagem clara sem rede (servidor HTTP local de teste).

## Limitações registradas
1. **Dados oficiais não baixados.** Neste ambiente o acesso de rede aos hospedeiros do CVRPLIB e ao repositório oficial do LoggiBUD está bloqueado (HTTP 403/404/sem conexão). Os leitores foram testados somente com fixtures mínimas escritas para teste (`tests/fixtures/`), classificadas como sintéticas. Nenhum SHA-256 de arquivo oficial foi medido; `sources.py` mantém `expected_sha256 = None` e o downloader recusa o download até que o hash seja informado. **Ação do proprietário/ambiente com rede:** baixar, conferir e registrar o hash.
2. **Esquema LoggiBUD.** O leitor segue o esquema JSON documentado publicamente (name, region, origin, vehicle_capacity, deliveries[id, point, size]). Não foi validado contra um arquivo oficial real.
3. **Licença do CVRPLIB.** O site não declara licença verificável; o uso fica restrito a pesquisa, sem redistribuir instâncias (cache ignorado pelo git). Não impede o uso desta etapa.
4. **Natureza dos dados.** CVRPLIB X/Solomon: gerados por gerador publicado (`sintetica`). LoggiBUD: sintetizado de fontes públicas conforme o próprio projeto (`derivada`), não `real`.
5. **Convenção Solomon.** O arquivo não impõe arredondamento; o leitor usa distância euclidiana sem arredondamento. Uma BKS de VRPTW deve declarar a sua convenção; não há BKS de VRPTW associada nesta etapa.
