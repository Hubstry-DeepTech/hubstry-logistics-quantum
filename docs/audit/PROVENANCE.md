# S00 — Proveniência, natureza e licenças

## Regra de separação

A licença do repositório (`CC BY-NC-SA 4.0`) não prova nem substitui licença para dados, APIs, modelos ou bibliotecas. Cada ativo deve ter origem, versão, hash, transformação e licença próprios.

## Estado encontrado no S00

| Ativo | Natureza | Origem/evidência local | Licença/status | Transformações / hash no S00 |
|---|---|---|---|---|
| `data/porto_taxi_sample.csv` | **amostra ilustrativa de proveniência não verificada**; contém coordenadas, zonas e parcelas. Não há evidência para classificá-la como dado Porto Taxi real, sintético ou derivado. | introduzido em `5378137`; não há URL de download, script, ID de táxi, timestamp ou metadado de extração | **não verificada**; não deve ser declarado “Porto Taxi real” nem redistribuído como tal | seleção de seis linhas com seed 42 no `IoTBridge`; SHA-256 `ab74496668dc9e9c826e687c47d90acbc00caea17bd9cc173cf441ee14bff36c` |
| Matriz de distância atual | derivada | calculada em execução a partir do CSV por Haversine | segue a situação do dado-fonte e do código; não é matriz viária | sem arquivo persistido/reprodução de instância |
| `benchmark_results.json` | derivada/publicada, sem execução revalidada | gravado por `benchmark.py` | sem licença/dados de execução separados | SHA-256 `455f48851f0fc3d327dc5a2f9859929e8e23d3f537c612aceb7d85f98e7e362a` |
| `dashboard/data/benchmark_results.json` | derivada/hardcoded e incompatível no esquema com o JSON raiz | leitura direta do dashboard | sem procedência/execução | SHA-256 `a1533853c2e3046e5c90364e26ea2f7a8abdf97572649597ed743f69c3dda220` |
| Screenshots do dashboard | derivada, não revalidada | `docs/screenshots/` | não inventariada | sem comando, ambiente ou hash de origem documentados |
| Bibliotecas Python | software de terceiros | arquivos `requirements*.txt` | licença deve ser conferida por pacote/versão; não há SBOM/lock | versões mínimas, sem hashes |

## Estado após o S01

O S01 executou saneamento documental, de literais de apresentação e, por decisão posterior do proprietário em 17/12/2026, atualizou a matriz da CI e a versão mínima requerida para Python 3.11. A CI do PR S01 aprovou Python 3.11 e 3.15 na execução `50060890526`. O conteúdo de `data/porto_taxi_sample.csv`, `benchmark_results.json` e `dashboard/data/benchmark_results.json` não foi alterado; portanto, os SHA-256 históricos acima permanecem aplicáveis e não existe novo resultado experimental.

O produtor do JSON da raiz é `benchmark.py`, que grava o envelope `version`, `timestamp`, `dataset`, `deliveries` e `results`. Não há consumidor de código para esse arquivo. O dashboard consome outro arquivo, `dashboard/data/benchmark_results.json`, cujo envelope exige `benchmark_version`, `locations` e `solvers`; ele é um artefato legado de apresentação e também tem fallback embutido. Os esquemas são incompatíveis, e executar `benchmark.py` não atualiza o consumidor do dashboard.

A documentação de ambos foi saneada para explicitar sua natureza legada e não reproduzida. Não houve reexecução de benchmark, transformação experimental, alteração de campos JSON ou novo hash de artefato. A unificação definitiva de produtor, consumidor e esquema é tarefa de S05.

## Ausências relevantes

Não há manifesto de dados, arquivo de licença de dataset, checksum de download, URL/versionamento fixo, script de obtenção, registro de transformação, política de retenção ou declaração de direitos de redistribuição.

## Requisito para S02 em diante

Cada dataset deve declarar URL, versão, data de obtenção, SHA-256, licença, finalidade permitida, natureza (`real`, `sintética`, `derivada` ou `proveniência não verificada`), transformações e responsável. Downloads devem ser scripts reexecutáveis; dados grandes ficam fora do Git. Para CVRPLIB, preservar instância e convenções originais. Para LoggiBUD, registrar a licença MIT. Amazon Last Mile, se considerado, deve ser marcado CC BY-NC e estritamente pesquisa, nunca produto.

## Estado após o S02 (Etapa 1, PR A)

- Contrato `ProblemInstance`/`Provenance` em `data_layer/` registra URL, versão, licença, SHA-256, natureza, transformações e data.
- Rótulos "GPS real / Porto Taxi" removidos de `iot_layer/iot_bridge.py` e `config/settings.py` (apenas texto de apresentação; AST sem alteração funcional). O CSV e os JSONs históricos permanecem inalterados e mantêm os SHA-256 do S00. Efeito colateral esperado: execuções futuras gravam o novo rótulo no campo `data_source`/`dataset` dos resultados.
- Fontes públicas previstas (CVRPLIB: sintética; LoggiBUD: MIT, derivada) estão em `data_layer/sources.py`; nenhum SHA-256 oficial foi medido (rede indisponível). Ver `docs/validation/S02_NOTES.md`.

## Estado após E2-A — aquisição verificável da Trilha A

O bootstrap GitHub Actions `50093404334` em 2026-12-17 mediu os SHA-256 de A-n32-k5, P-n16-k8 e X-n101-k25 (e arquivos `.sol`) obtidos do espelho público MIT `PyVRP/VRPLIB`, commit `309f18900f54a91ec3aeaf8b840c0db351aa8c5d`. Os valores, URLs raw imutáveis, licença do espelho, natureza e data estão em `data_layer/sources.py`; `docs/validation/E2A_ACQUISITION.md` lista a evidência. Runs posteriores usam `download_verified` e falham por hash divergente. Dados não são versionados.

Os caminhos diretos antigos dos catálogos CVRPLIB retornaram 404 no bootstrap `50092845657`, portanto a proveniência não declara download direto do catálogo. O espelho não contém E-n22-k4; a ausência é explícita. A descoberta LoggiBUD alcançou o commit `cda04c23750e20d9eae781e53753e345fae9b6d2`, mas não achou JSON Rio até 30 MiB nem SPDX na API. Não há hash LoggiBUD inventado; Trilha B permanece pendente sem bloquear a Trilha A.

## Estado após E2-B — resultados e artefatos legados

- Os dois `benchmark_results.json` foram movidos **sem alteração** para `docs/legacy/` (SHA-256 idênticos aos do S00: `455f4885…e362a` e `a1533853…3dda220`; ver `docs/legacy/README.md`). Não foram regenerados nem editados.
- O resultado vigente é o contrato canônico `hlq.benchmark-results/1` (`results/benchmark_results.json`), gerado pelo workflow E2-B Benchmark. Cada instância carrega a URL imutável, o SHA-256, a licença e a natureza da fonte; a BKS vem do `.sol` do espelho e é rotulada `BKS` (não ótimo comprovado).
- O caminho do MVP agora constrói a instância com `data_layer.adapters.instance_from_matrix`: natureza `proveniencia_nao_verificada`, hash do conteúdo efetivamente usado.

## Estado após E2-C/E2-D — LoggiBUD, OSM/OSRM e fatores de emissão

- **LoggiBUD (limitação registrada).** O repositório oficial `loggi/loggibud` retornou HTTP 404 na API do GitHub a partir do Actions (execução `50115088605`) e não aparece na lista da organização. A única cópia encontrada, `thnery/loggibud` (commit `cda04c23750e20d9eae781e53753e345fae9b6d2`), não tem arquivo LICENSE nem dados (o README afirma MIT). O link do dataset documentado (`https://loggibud.s3.amazonaws.com/dataset.zip`) retorna 404. Portanto não existe SHA-256 de dados LoggiBUD e nenhum é declarado. O leitor `data_layer/loggibud.py` segue o esquema documentado (campo `region` opcional) e é testado com fixture sintética.
- **Trilha B usa instância DERIVADA do OpenStreetMap, não LoggiBUD.** Fonte: Geofabrik `sudeste-261216.osm.pbf`, licença ODbL 1.0, SHA-256 `64ef8e087cf26e3ff459867ee5e84fd661ac51eb4ad3189ef5b1f381030037cc` (medido no Actions, execução `50119074546`). Recorte por bbox (osmium), OSRM local em Docker no Actions. Demandas **sintéticas** (semente fixa). Arquivos datados do Geofabrik podem deixar de ser retidos: limite de reprodutibilidade.
- **Fatores de emissão**: ver `docs/validation/EMISSIONS_MODEL.md` (fatores IPCC publicados + hipóteses declaradas).
