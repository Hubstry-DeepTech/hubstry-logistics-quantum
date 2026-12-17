# HLQ-GPU-POC-01 — NVIDIA cuOpt (GPU) no benchmark

**Estado: preparado, NÃO executado.** Nenhum resultado de GPU existe ainda; a execução é do proprietário (NVIDIA Brev como alvo principal, Google Colab como alternativa) e os resultados entram em PR posterior. Nenhum número neste documento vem de cuOpt.

## O que foi preparado

| Item | Arquivo |
|---|---|
| Notebook único (instruções de Brev e Colab no topo) | `experiments/cuopt/hlq_cuopt_benchmark.ipynb` (gerado por `tools/build_cuopt_notebook.py`) |
| Solver cuOpt (API Python `cuopt.routing`) | `core_layer/cuopt_solver.py`; tipo `cuopt` em `hlq_bench/runner.py` |
| Protocolo Trilha A (A-n32-k5, P-n16-k8, X-n101-k25; mesmas instâncias e SHA-256 do E2-B) | `benchmarks/protocol_gpu_cuopt_trackA.json` |
| Protocolo Trilha B (instância OSM + OSRM já versionada em `results/trackb_prepared_instance.json`) | `benchmarks/protocol_gpu_cuopt_trackB.json` |
| Testes sem GPU (módulos falsos `cudf`/`cuopt`) | `tests/test_gpu_cuopt.py` |

O notebook: confere Python ≥ 3.11 e GPU (`nvidia-smi`, compute capability ≥ 7.0), clona o repositório público no `REPO_REF` escolhido, instala `cuopt-cu12==26.10.*` (pula se já houver cuOpt, por exemplo no container `nvidia/cuopt`), roda uma fumaça do cuOpt, executa os dois protocolos, valida os JSONs contra o contrato `hlq.benchmark-results/1`, mostra o resumo e gera `artifacts/hlq_cuopt_results.zip` para download.

Mesmo verificador independente, mesmas métricas e mesmo contrato. O custo reportado é **recalculado pelo verificador** sobre a matriz inteira; o objetivo em float32 do cuOpt fica só em `meta`. O ambiente (GPU, driver, plataforma, versões de cuOpt/cuDF, commit) é gravado em `run.environment` e `run.versions`.

Protocolo (pré-registrado): `cuopt_gpu_10s` e `cuopt_gpu_60s`, 5 repetições cada, por instância. Na Trilha B roda também `pyvrp_hgs_10s` na mesma instância de GPU, como referência de hardware; a referência da Trilha B é a melhor solução viável entre os solvers do protocolo (sem BKS). Trilhas A e B não se misturam.

## Custo

Apenas créditos do Brev (ou o plano gratuito do Colab). Sem credenciais e sem outros serviços pagos. O notebook lembra de parar/apagar a instância ao final. Duração estimada: 35 a 50 min (instalação + 25 min de solvers), **sem medição**.

## O que NÃO está verificado (riscos da primeira execução)

1. **Nada foi rodado em GPU.** A API foi escrita a partir do código-fonte do repositório `NVIDIA/cuopt` (branch de release 26.12) e testada só com módulos falsos. A série fixada (26.10) pode ter diferenças de API; a célula de fumaça falha rápido.
2. Os passos de interface do Brev (criar instância com JupyterLab ou *Launchable* a partir da URL pública do notebook) seguem a documentação pública, mas não foram exercitados. Confira os nomes dos botões no momento do uso.
3. A instalação `pip install cuopt-cu12==26.10.*` depende de roda compatível com o Python e o driver do ambiente (o pacote exige Python ≥ 3.11). No Colab pode ser necessário reiniciar a sessão após instalar.
4. cuOpt não expõe semente: as "sementes" são repetições rotuladas, sem garantia de determinismo. Tempos de GPU não são comparáveis aos do GitHub Actions nem entre plataformas.
5. Colab gratuito pode interromper sessões longas; reexecute se necessário.

## Segurança

Sem credenciais no repositório nem no notebook. O clone usa HTTPS público. O notebook instala pacotes do PyPI (`cuopt-cu12`, `vrplib`, `pyvrp`, `numpy`) sem índice extra.

## Limites de interpretação

cuOpt é um solver **clássico** acelerado por GPU. Esta PoC não executa QAOA, D-Wave, PQC nem hardware quântico, e não sustenta alegação de vantagem quântica. Os resultados, quando existirem, não alteram o TRL proposto em `VALIDATION_REPORT.md`; a decisão é do proprietário.
