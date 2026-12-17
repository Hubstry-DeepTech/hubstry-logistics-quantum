#!/usr/bin/env bash
# HLQ-GPU-POC-01 - benchmark NVIDIA cuOpt em VM Spot g2-standard-4 (1x L4) na GCP.
#
# USO (Cloud Shell, projeto ja selecionado):
#   curl -fsSL https://raw.githubusercontent.com/Hubstry-DeepTech/hubstry-logistics-quantum/main/tools/gcp/cuopt_poc.sh -o cuopt_poc.sh
#   less cuopt_poc.sh            # leia antes de rodar
#   bash cuopt_poc.sh
#
# O que faz: (1) confere cota de GPU L4 e teto de custo; (2) cria o bucket se faltar;
# (3) cria a VM Spot com startup-script; (4) a VM clona o repositorio (commit pinado),
# roda os protocolos benchmarks/protocol_gpu_cuopt_track{A,B}.json no container oficial
# nvidia/cuopt, grava os JSONs em gs://BUCKET/RUN_ID/ e APAGA A PROPRIA VM.
# Sem credenciais no script: usa a identidade do Cloud Shell e a conta de servico padrao da VM.
#
# Variaveis (todas opcionais):
#   PROJECT_ID  (padrao: projeto ativo do gcloud)     BUCKET     (padrao: PROJECT_ID-hlq-gpu-poc)
#   ZONES       (padrao: "us-central1-a us-central1-b us-central1-c"; tenta em ordem)
#   REPO_URL    (padrao: repositorio publico)         REPO_REF   (padrao: main; use um SHA para pinar)
#   IMAGE       (padrao: nvidia/cuopt:26.10.1-cu12)   MAX_USD    (padrao: 5)
#   MAX_RUN_HOURS (padrao: 3; trava dura da VM)       PRICE_USD_H (padrao: 0.75; preco conservador por hora)
#   WAIT=0      nao esperar o fim (a VM termina e se apaga sozinha)
#   DRY_RUN=1   so imprime o plano; nao chama o gcloud
#   SKIP_QUOTA_CHECK=1  pula a conferencia de cota
set -euo pipefail

PROJECT_ID="${PROJECT_ID:-$( [ "${DRY_RUN:-0}" = 1 ] && echo "SEU_PROJETO" || gcloud config get-value project 2>/dev/null )}"
[ -n "$PROJECT_ID" ] || { echo "Defina PROJECT_ID (gcloud config set project ...)"; exit 1; }
BUCKET="${BUCKET:-${PROJECT_ID}-hlq-gpu-poc}"
ZONES="${ZONES:-us-central1-a us-central1-b us-central1-c}"
REGION="$(echo "${ZONES%% *}" | sed 's/-[a-z]$//')"
REPO_URL="${REPO_URL:-https://github.com/Hubstry-DeepTech/hubstry-logistics-quantum.git}"
REPO_REF="${REPO_REF:-main}"
IMAGE="${IMAGE:-nvidia/cuopt:26.10.1-cu12}"
MAX_USD="${MAX_USD:-5}"
MAX_RUN_HOURS="${MAX_RUN_HOURS:-3}"
PRICE_USD_H="${PRICE_USD_H:-0.75}"
MACHINE="g2-standard-4"
RUN_ID="cuopt-$(date -u +%Y%m%dT%H%M%SZ)"
VM_NAME="hlq-cuopt-poc-$(date -u +%H%M%S)"
QUOTA_URL="https://console.cloud.google.com/iam-admin/quotas?project=${PROJECT_ID}"

# --- teto de custo (estimativa de PIOR CASO: VM viva durante MAX_RUN_HOURS ao preco informado) ---
EST_USD="$(awk -v h="$MAX_RUN_HOURS" -v p="$PRICE_USD_H" 'BEGIN{printf "%.2f", h*p}')"
if awk -v e="$EST_USD" -v m="$MAX_USD" 'BEGIN{exit !(e>m)}'; then
  echo "ABORTADO: pior caso estimado US\$ ${EST_USD} excede o teto MAX_USD=US\$ ${MAX_USD}."
  echo "Reduza MAX_RUN_HOURS (hoje ${MAX_RUN_HOURS}) ou revise PRICE_USD_H."
  exit 1
fi

cat <<PLAN
== HLQ-GPU-POC-01 - plano ==
projeto      : ${PROJECT_ID}
VM           : ${VM_NAME}  (${MACHINE}, 1x NVIDIA L4, Spot, zonas: ${ZONES})
imagem SO    : deeplearning-platform-release / common-cu129-ubuntu-2204-nvidia-580 (driver NVIDIA 580)
container    : ${IMAGE}
repositorio  : ${REPO_URL} @ ${REPO_REF}
saida        : gs://${BUCKET}/${RUN_ID}/
trava dura   : a VM se apaga em ${MAX_RUN_HOURS} h (max-run-duration + instance-termination-action=DELETE)
custo        : pior caso US\$ ${EST_USD} (= ${MAX_RUN_HOURS} h x US\$ ${PRICE_USD_H}/h) < teto US\$ ${MAX_USD}. Spot costuma custar menos; precos NAO verificados no site oficial.
cota         : ${QUOTA_URL}
PLAN

if [ "${DRY_RUN:-0}" = 1 ]; then
  echo "DRY_RUN=1: nada foi criado."
  exit 0
fi

# --- cota de GPU L4 na regiao ---
if [ "${SKIP_QUOTA_CHECK:-0}" != 1 ]; then
  Q="$(gcloud compute regions describe "$REGION" --project "$PROJECT_ID" --flatten=quotas \
        --format='value(quotas.metric,quotas.limit,quotas.usage)' | grep -E '^(PREEMPTIBLE_)?NVIDIA_L4_GPUS' || true)"
  echo "Cotas L4 em ${REGION} (metrica, limite, uso):"; echo "${Q:-<nenhuma linha L4 encontrada>}"
  if ! echo "$Q" | awk '$2 >= 1 {ok=1} END{exit !ok}'; then
    echo "ABORTADO: sem cota de GPU L4 (NVIDIA_L4_GPUS / PREEMPTIBLE_NVIDIA_L4_GPUS) em ${REGION}."
    echo "Peca aumento para 1 em: ${QUOTA_URL}  (filtre por 'NVIDIA L4' e pela regiao ${REGION})"
    exit 1
  fi
fi

# --- bucket (idempotente) ---
if ! gcloud storage buckets describe "gs://${BUCKET}" --project "$PROJECT_ID" >/dev/null 2>&1; then
  gcloud storage buckets create "gs://${BUCKET}" --project "$PROJECT_ID" --location "$REGION" \
    --uniform-bucket-level-access
fi

# --- startup-script da VM (grava em arquivo temporario; sem expansao local) ---
STARTUP="$(mktemp)"
cat > "$STARTUP" <<'STARTUP_EOF'
#!/bin/bash
# Startup-script da VM (executa como root). Sempre termina apagando a propria VM.
set -u
MD="http://metadata.google.internal/computeMetadata/v1/instance"
md() { curl -fs -H 'Metadata-Flavor: Google' "$MD/attributes/$1"; }
NAME="$(curl -fs -H 'Metadata-Flavor: Google' "$MD/name")"
ZONE="$(curl -fs -H 'Metadata-Flavor: Google' "$MD/zone" | awk -F/ '{print $NF}')"
BUCKET="$(md HLQ_BUCKET)"; RUN_ID="$(md HLQ_RUN_ID)"; REPO_URL="$(md HLQ_REPO_URL)"
REPO_REF="$(md HLQ_REPO_REF)"; IMAGE="$(md HLQ_IMAGE)"
OUT="gs://${BUCKET}/${RUN_ID}"
LOG=/var/log/hlq_cuopt.log
exec > >(tee -a "$LOG") 2>&1

finish() {
  echo "== finish: enviando logs e apagando a VM =="
  gcloud storage cp "$LOG" "${OUT}/startup.log" || true
  gcloud compute instances delete "$NAME" --zone "$ZONE" --quiet || shutdown -h now
}
trap finish EXIT

# reexecucao apos reboot: se ja ha resultado, so apaga
if gcloud storage ls "${OUT}/DONE" >/dev/null 2>&1; then exit 0; fi

echo "== $(date -u +%FT%TZ) inicio ${RUN_ID} em ${NAME} =="
for i in $(seq 1 30); do nvidia-smi >/dev/null 2>&1 && break; sleep 10; done
nvidia-smi | tee /tmp/nvidia-smi.txt || { echo "sem GPU/driver"; echo "sem GPU/driver" > /tmp/FAILED; }
gcloud storage cp /tmp/nvidia-smi.txt "${OUT}/nvidia-smi.txt" || true

command -v docker >/dev/null 2>&1 || { apt-get update -q && apt-get install -y -q docker.io; }
if [ ! -f /tmp/FAILED ]; then
  if ! docker run --rm --gpus all --entrypoint "" "$IMAGE" nvidia-smi -L >/tmp/docker-gpu.txt 2>&1; then
    echo "docker --gpus falhou; instalando nvidia-container-toolkit"
    cat /tmp/docker-gpu.txt
    curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
    curl -fsSL https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list \
      | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' \
      > /etc/apt/sources.list.d/nvidia-container-toolkit.list
    apt-get update -q && apt-get install -y -q nvidia-container-toolkit
    nvidia-ctk runtime configure --runtime=docker && systemctl restart docker
    docker run --rm --gpus all --entrypoint "" "$IMAGE" nvidia-smi -L || echo "docker --gpus segue falhando" > /tmp/FAILED
  fi
fi

if [ ! -f /tmp/FAILED ]; then
  rm -rf /opt/repo && git clone --quiet "$REPO_URL" /opt/repo \
    && git -C /opt/repo checkout --quiet "$REPO_REF" || echo "clone/checkout falhou" > /tmp/FAILED
fi

if [ ! -f /tmp/FAILED ]; then
  COMMIT="$(git -C /opt/repo rev-parse HEAD)"
  DIGEST="$(docker inspect --format '{{index .RepoDigests 0}}' "$IMAGE" 2>/dev/null || echo "$IMAGE (digest indisponivel)")"
  echo "commit=$COMMIT image=$DIGEST"
  mkdir -p /opt/repo/artifacts
  timeout 100m docker run --rm --gpus all --entrypoint "" \
    -v /opt/repo:/work -w /work \
    -e HLQ_GIT_COMMIT="$COMMIT" -e HLQ_CONTAINER_IMAGE="$DIGEST" \
    -e HLQ_CLOUD_MACHINE="g2-standard-4 / 1x NVIDIA L4 / Spot / ${ZONE}" \
    "$IMAGE" bash tools/gcp/cuopt_in_container.sh || echo "benchmark terminou com erro (rc=$?)" > /tmp/FAILED
  echo "$COMMIT" > /opt/repo/artifacts/commit.txt
  echo "$DIGEST" > /opt/repo/artifacts/image_digest.txt
  gcloud storage cp -r /opt/repo/artifacts/* "${OUT}/" || true
fi

if [ -f /tmp/FAILED ]; then gcloud storage cp /tmp/FAILED "${OUT}/FAILED" || true; fi
echo "done $(date -u +%FT%TZ)" > /tmp/DONE
gcloud storage cp /tmp/DONE "${OUT}/DONE" || true
STARTUP_EOF

# --- cria a VM (tenta cada zona ate conseguir capacidade Spot) ---
CREATED=""
for Z in $ZONES; do
  echo "Criando ${VM_NAME} em ${Z} ..."
  if gcloud compute instances create "$VM_NAME" \
      --project "$PROJECT_ID" --zone "$Z" --machine-type "$MACHINE" \
      --image-family common-cu129-ubuntu-2204-nvidia-580 --image-project deeplearning-platform-release \
      --boot-disk-size 100GB --boot-disk-type pd-balanced \
      --provisioning-model SPOT --instance-termination-action DELETE \
      --max-run-duration "${MAX_RUN_HOURS}h" --maintenance-policy TERMINATE \
      --scopes cloud-platform \
      --metadata "HLQ_BUCKET=${BUCKET},HLQ_RUN_ID=${RUN_ID},HLQ_REPO_URL=${REPO_URL},HLQ_REPO_REF=${REPO_REF},HLQ_IMAGE=${IMAGE}" \
      --metadata-from-file "startup-script=${STARTUP}"; then
    CREATED="$Z"; break
  fi
  echo "Sem capacidade/cota em ${Z}; tentando a proxima."
done
rm -f "$STARTUP"
[ -n "$CREATED" ] || { echo "Nao foi possivel criar a VM Spot em nenhuma zona (${ZONES})."; exit 1; }

cat <<INFO
VM criada em ${CREATED}. Ela roda o benchmark, grava em gs://${BUCKET}/${RUN_ID}/ e se apaga.
Acompanhar : gcloud compute instances get-serial-port-output ${VM_NAME} --zone ${CREATED} --project ${PROJECT_ID} | tail -40
Resultados : gcloud storage ls gs://${BUCKET}/${RUN_ID}/
Baixar     : gcloud storage cp -r gs://${BUCKET}/${RUN_ID}/ .
Confirmar que a VM sumiu: gcloud compute instances list --project ${PROJECT_ID} --filter="name=${VM_NAME}"
INFO

if [ "${WAIT:-1}" = 1 ]; then
  echo "Aguardando o marcador DONE (ate ${MAX_RUN_HOURS} h; Ctrl+C e seguro: a VM continua e se apaga sozinha)..."
  DEADLINE=$(( $(date +%s) + MAX_RUN_HOURS * 3600 ))
  while [ "$(date +%s)" -lt "$DEADLINE" ]; do
    if gcloud storage ls "gs://${BUCKET}/${RUN_ID}/DONE" >/dev/null 2>&1; then
      echo "Concluido."; gcloud storage ls "gs://${BUCKET}/${RUN_ID}/"
      gcloud storage ls "gs://${BUCKET}/${RUN_ID}/FAILED" 2>/dev/null && echo "ATENCAO: houve falha; veja startup.log"
      break
    fi
    gcloud compute instances describe "$VM_NAME" --zone "$CREATED" --project "$PROJECT_ID" >/dev/null 2>&1 \
      || { echo "VM nao existe mais (preempcao ou fim). Confira o bucket."; break; }
    sleep 60
  done
fi
echo "Lembrete: verifique que nao ha VM restante: gcloud compute instances list --project ${PROJECT_ID}"
