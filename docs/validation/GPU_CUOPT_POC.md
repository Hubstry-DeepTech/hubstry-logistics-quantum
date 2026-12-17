# HLQ-GPU-POC-01 — NVIDIA cuOpt (GPU) no benchmark

**Estado: preparado, NÃO executado.** Nenhum resultado de GPU existe ainda; a execução na GCP é do proprietário e os resultados entram em PR posterior. Nenhum número neste documento vem de cuOpt.

## O que foi preparado

| Item | Arquivo |
|---|---|
| Solver cuOpt (API Python `cuopt.routing`, container oficial `nvidia/cuopt`) | `core_layer/cuopt_solver.py`; tipo `cuopt` em `hlq_bench/runner.py` |
| Protocolo Trilha A (A-n32-k5, P-n16-k8, X-n101-k25, mesmas instâncias e SHA-256 do E2-B) | `benchmarks/protocol_gpu_cuopt_trackA.json` |
| Protocolo Trilha B (instância OSM + OSRM já versionada em `results/trackb_prepared_instance.json`) | `benchmarks/protocol_gpu_cuopt_trackB.json` |
| Script único do Cloud Shell | `tools/gcp/cuopt_poc.sh` (+ `tools/gcp/cuopt_in_container.sh`, que roda dentro do container) |
| Testes sem GPU (módulos falsos `cudf`/`cuopt`) | `tests/test_gpu_cuopt.py` |

Mesmo verificador independente, mesmas métricas e mesmo contrato `hlq.benchmark-results/1`. O custo reportado é **recalculado pelo verificador** sobre a matriz inteira; o objetivo em float32 do cuOpt fica só em `meta`.

Protocolo (pré-registrado): `cuopt_gpu_10s` e `cuopt_gpu_60s`, 5 repetições cada. Na Trilha B roda também `pyvrp_hgs_10s` na mesma VM, para referência de hardware; a referência da Trilha B é a melhor solução viável entre os solvers do protocolo (sem BKS). Trilhas A e B não se misturam.

## Como executar (proprietário, Cloud Shell)

```bash
curl -fsSL https://raw.githubusercontent.com/Hubstry-DeepTech/hubstry-logistics-quantum/main/tools/gcp/cuopt_poc.sh -o cuopt_poc.sh
less cuopt_poc.sh                 # revise
DRY_RUN=1 bash cuopt_poc.sh       # só imprime o plano e o teto de custo
bash cuopt_poc.sh                 # cria a VM, roda, grava no bucket, a VM se apaga
```

Antes do merge, rode a partir da branch: `REPO_REF=gpu-poc/cuopt bash cuopt_poc.sh` (baixe o script da mesma branch). Para reprodução exata use um SHA em `REPO_REF`.

A VM (`g2-standard-4`, 1× NVIDIA L4, **Spot**, imagem Deep Learning VM `common-cu129-ubuntu-2204-nvidia-580`) usa o startup-script para: conferir `nvidia-smi` e `docker --gpus`, clonar o repositório no commit pinado, rodar `tools/gcp/cuopt_in_container.sh` dentro de `nvidia/cuopt:26.10.1-cu12`, copiar os JSONs para `gs://BUCKET/RUN_ID/` (com `commit.txt`, `image_digest.txt`, `nvidia-smi.txt`, `startup.log`, marcador `DONE`) e apagar a própria VM.

Saídas esperadas no bucket: `gpu_cuopt_trackA_full.json`, `gpu_cuopt_trackA_results.json`, `gpu_cuopt_trackB_full.json`, `gpu_cuopt_trackB_results.json`.

## Cota de GPU L4

- Tela de cotas (substitua `SEU_PROJETO`): <https://console.cloud.google.com/iam-admin/quotas?project=SEU_PROJETO>. Filtre por **NVIDIA L4** e pela região `us-central1`. Preciso de limite ≥ 1 em `NVIDIA_L4_GPUS` ou `PREEMPTIBLE_NVIDIA_L4_GPUS` (Spot). Não consegui validar aqui um link já filtrado por métrica; o link acima abre a tela do projeto.
- Verificar pela linha de comando:

```bash
gcloud compute regions describe us-central1 --project SEU_PROJETO --flatten=quotas \
  --format='table(quotas.metric,quotas.limit,quotas.usage)' | grep -E 'NVIDIA_L4_GPUS'
gcloud compute project-info describe --project SEU_PROJETO --flatten=quotas \
  --format='table(quotas.metric,quotas.limit,quotas.usage)' | grep -E 'GPUS_ALL_REGIONS'
```

O script faz a primeira conferência sozinho e aborta se não houver cota (`SKIP_QUOTA_CHECK=1` pula). A cota global `GPUS_ALL_REGIONS` também precisa ser ≥ 1 e não é conferida pelo script.

## Teto de custo (US$ 5)

- Travas: (1) `--max-run-duration 3h` com `--instance-termination-action DELETE`, que apaga a VM no limite ou na preempção, mesmo que o script trave; (2) `timeout 100m` no benchmark; (3) a VM se apaga ao terminar; (4) o script aborta antes de criar nada se `MAX_RUN_HOURS × PRICE_USD_H` passar de `MAX_USD` (padrão 3 h × US$ 0,75/h = US$ 2,25 de pior caso).
- O preço por hora vem de sites de terceiros (g2-standard-4: de US$ 0,30 a 0,42 em Spot e cerca de US$ 0,71 sob demanda, conforme a fonte e a região); **não verifiquei no site oficial do Google Cloud**. O pior caso usa o preço sob demanda com folga. Disco de 100 GB, bucket e tráfego somam centavos. A estimativa de duração da execução é de 35 a 50 min (puxar a imagem de ~4 GB + 25 min de solvers), sem medição.
- Faturamento real: confira em Billing; o script não consulta custos.

## O que NÃO está verificado (riscos da primeira execução)

1. **Nada foi rodado em GPU.** A API foi escrita a partir do código-fonte do repositório `NVIDIA/cuopt` (branch de release 26.12) e testada só com módulos falsos. A tag fixada (`26.10.1-cu12`) pode ter diferenças de API; o `cuopt_in_container.sh` faz uma fumaça do cuOpt antes dos protocolos e falha rápido.
2. O Python do container que importa `cuopt` e `cudf` é procurado automaticamente; se o container usar outra instalação, a fumaça falha e o log aponta o motivo.
3. As flags `--max-run-duration` e `--instance-termination-action DELETE` e o nome da família de imagem foram conferidos na documentação, não executados.
4. Se a imagem do SO não tiver `docker`/toolkit da NVIDIA, o startup-script tenta instalá-los (caminho também não executado).
5. cuOpt não expõe semente: as "sementes" são repetições rotuladas, sem garantia de determinismo. Tempos de GPU (L4, VM Spot) não são comparáveis aos do GitHub Actions.

## Segurança

Sem credenciais no repositório nem no script. A VM usa a conta de serviço padrão do projeto com escopo `cloud-platform` para gravar no bucket e se apagar; use um projeto dedicado ou revise as permissões dessa conta. O script clona um repositório público por HTTPS.

## Limites de interpretação

cuOpt é um solver **clássico** acelerado por GPU. Esta PoC não executa QAOA, D-Wave, PQC nem hardware quântico, e não sustenta alegação de vantagem quântica. Os resultados, quando existirem, não alteram o TRL proposto em `VALIDATION_REPORT.md`; a decisão é do proprietário.
