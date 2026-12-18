# IQM-01 — Design: QAOA offline pré-registrado

## Decisão de desenho

IQM-01 é uma validação de engenharia e um registro científico **offline** para QAOA (Quantum Approximate Optimization Algorithm) de profundidade `p=1`. Ele não é uma execução em QPU (Quantum Processing Unit), não altera o Technology Readiness Level (TRL) e não satisfaz o portão da S08 para computação quântica real. O experimento usa somente o backend falso local `IQMFakeGarnet` como alvo de transpilaçao e perfil de ruído.

O aceite de engenharia e o resultado científico são separados. E1–E7 decidem a integridade do código e dos artefatos. H1, H2 e o portão para IQM-02 registram o resultado da simulação, inclusive quando negativo, e não decidem o merge.

## Limites e instâncias

O escopo contém exclusivamente F0 (`F0-n2-K1-asym`) e F1 (`F1-n3-K1-asym`), ambas no modo `capacity_mode="none"`. F0 deriva de F1 com os clientes 1 e 2. A pré-condição desse modo é que a soma das demandas caiba na capacidade. A formulação, o verificador, o SA interno, as fixtures S04 e os resultados existentes não são modificados.

A enumeração completa do QUBO estabelece, antes de qualquer circuito, o mínimo, a multiplicidade `m` e a referência uniforme `p0 = m / 2^N`. Cada configuração mínima passa por `decode_strict` e pelo verificador independente. No estado implementado, F0 tem `N=6`, 13 termos quadráticos, ótimo 10 e `m=1`; F1 tem `N=12`, 47 termos, ótimo 12 e `m=1`.

## Conversão, circuito e seleção de parâmetros

A conversão usa a convenção `x_i = (1 - z_i) / 2`, na qual `z_i=+1` representa o bit zero. Para preservar E1, `qubo_to_ising` devolve os coeficientes não normalizados e a constante:

```text
E(z) = const + Σ_i h_i z_i + Σ_(i<j) J_ij z_i z_j
```

A normalização por `max(|h|, |J|)` acontece somente ao construir a camada de custo QAOA. Isso preserva os mínimos, mas não é usada para a verificação de igualdade de energia.

Cada circuito prepara `|+>^N`, aplica `RZ(2γh_i)` e `RZZ(2γJ_ij)` para o custo normalizado, e `RX(2β)` para a mistura. A grade sem ruído contém 64 valores de `γ` em `[0, 2π)` e 64 valores de `β` em `[0, π)`. O desempate é menor `γ`, depois menor `β`.

`oracle_P_opt` é o par que maximiza a probabilidade de ótimo conhecida. É confirmatório apenas no sentido pré-registrado e deve ser sempre rotulado como calibração orientada por oráculo, indisponível em problema real. `energy` minimiza energia esperada e é apresentado apenas ao lado. O controle confirmatório é o primeiro de 20 pares aleatórios gerados com semente 7; os 19 restantes são exploratórios.

## Transpilaçao e simulação

Cada circuito é transpilado independentemente com cinco sementes de layout: 11, 23, 37, 41 e 53. A escolha minimiza, nessa ordem, número de CZ, profundidade de duas portas, profundidade total e valor da semente. Consequentemente, H2 compara pipelines completos, isto é, ângulos, transpilaçao, layout e ruído. Ela não isola efeito causal dos ângulos.

A simulação usa três sementes, 101, 202 e 303, com 4.000 shots por semente. As contagens são agregadas em 12.000 medições por circuito. A leitura inverte a ordem textual do Qiskit, pois o qubit clássico 0 aparece no caractere mais à direita. Cada amostra é avaliada por energia QUBO, `decode_strict`, verificador e custo independente. O baseline usa `sample_qubo(..., sampler="internal", num_reads=12000, seed=0)`.

H1 é binomial exato unilateral de `P(ótimo) > p0`; H2 é Fisher exato unilateral de `P(ótimo)_oracle > P(ótimo)_controle`. A família contém quatro testes e usa `α=0,0025` por teste. Intervalos de Wilson de 95% são descritivos.

## Isolamento e proveniência

Nenhum código IQM-01 cria provedor, cliente, token, segredo ou conexão com serviço quântico. E6 procura referências proibidas somente na lista explícita de executáveis `.py` e `.yml` criados para este PR; o próprio detector fica fora dessa lista. E7 bloqueia `socket.socket.connect` e `socket.create_connection` durante os testes IQM-01 e antes de qualquer import no processo do experimento.

A guarda cobre conexões feitas pelo Python, não é isolamento integral de rede no sistema operacional: código nativo ou subprocessos podem contorná-la. Essa limitação é registrada no manifesto e no relatório.

O primeiro commit contém apenas `experiments/iqm/IQM-01/preregistration.json`. O teste confirma criação única, histórico de uma linha e igualdade byte a byte. O manifesto registra commits fonte e executado, incluindo o merge sintético de eventos `pull_request`, versões, sementes, métricas, p-valores, `credits_consumed: 0`, `hardware_access: false` e `python_socket_guard_active: true`. `SHA256SUMS` cobre todos os artefatos, exceto ele próprio.

## Operação de CI e artefatos

`.github/workflows/iqm01-offline.yml` usa Python 3.11, checkout completo, permissões `contents: read` e timeout de 30 minutos. Ele instala a pilha quantum isolada, executa E1–E7 com a guarda, gera o experimento e publica `experiments/iqm/IQM-01/` como artefato. O CI padrão não instala dependências quânticas.

O artefato versionado vem de um run bem-sucedido e é incorporado em commit distinto do código gerador. Ele inclui QPY, OpenQASM quando suportado, contagens, grade, baseline, métricas, manifesto, relatório e somas SHA-256. A alteração direta `iqm-station-control-client==15.0.0` é fixada porque a linha 15.1.x não importa `IQMFakeGarnet` com `iqm-client==37.0.0`; essa escolha é técnica, não altera sementes, grade, critérios estatísticos ou regras de seleção.

## Revisão da rodada 2

- **Simulador de vetor de estado.** `noiseless_probabilities` usa `np.int64` com verificação de tipo e é validado contra o `Statevector` do Qiskit (E8). A seleção dos ângulos foi refeita sobre o simulador corrigido, com as mesmas regras e a mesma grade.
- **Sementes de ruído.** `IQMFakeBackend.run` repassa só `shots` ao `AerSimulator`. A função `run_noisy` usa o mesmo `AerSimulator` com o modelo de ruído do `IQMFakeGarnet` e passa `seed_simulator`; o teste E9 verifica a reprodutibilidade.
- **Diagnósticos.** D1, D2 e D3 usam o mesmo layout físico do circuito oracle. D3 anexa o inverso do circuito oracle já transpilado (sem as medições finais), após uma barreira, e não retranspila o composto.
- **Limitação da métrica.** `decode_strict` ignora as variáveis `u`, então várias configurações decodificam para a rota ótima, e uma distribuição uniforme já tem `P(ótimo)` decodificado igual a 4×`p0` em F0 e 8×`p0` em F1. H1 e o critério `noisy_ratio` seguem a regra pré-registrada e são marcados como não discriminantes; as métricas por configuração exata são exploratórias e pós-hoc.
