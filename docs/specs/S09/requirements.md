# S09 — Criptografia pós-quântica (condicionada)

## Objetivo
Definir finalidade e modelo de ameaças para experimento de PQC, ou retirar a camada do pitch se não houver justificativa.

## Entregáveis
- Modelo de ameaças e decisão de finalidade: confidencialidade de manifestos com ML-KEM e/ou integridade de registros com ML-DSA.
- Avaliação experimental de `liboqs-python`, interoperabilidade futura com Hubstry Security sem alterar aquele repositório e aviso de não produção.
- Decisão explícita de manter experimentalmente ou retirar a camada da apresentação.

## Critérios de aceite testáveis
1. Documento define ativos, adversários, limites de confiança e não objetivos.
2. Código experimental não é marcado produção, seguro ou FIPS; registra que Open Quantum Safe não recomenda `liboqs-python` para dados sensíveis em produção.
3. Testes usam apenas dados sintéticos e verificam falhas de encapsulamento/assinatura.
4. Não há modificação em Hubstry Security nem troca de credenciais.
5. README/pitch reflete a decisão e não confunde placeholder com PQC.

## Dependências, riscos e proprietário
- **Dependências:** S07; decisão de finalidade e consulta de compatibilidade/licença. S09 é independente de S08, mas só inicia após S07.
- **Riscos:** biblioteca experimental, interoperabilidade, cadeia de suprimentos e alegação de certificação.
- **Estimativa:** 3–5 dias após aprovação, ou 1 dia para retirada do pitch.
- **Ação do proprietário:** escolher finalidade e autorizar experimento; nenhum dado sensível/segredo.
