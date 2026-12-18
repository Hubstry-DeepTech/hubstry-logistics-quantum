# IQM-01 — Tasks

## Concluídas

- [x] Fixar o pré-registro em commit exclusivo, com arquivo imutável e teste de histórico/bytes.
- [x] Criar F0 e confirmar por enumeração os tamanhos, termos, ótimos, multiplicidades e `p0` de F0 e F1.
- [x] Implementar a conversão QUBO → Ising em stdlib e E1 de equivalência exaustiva.
- [x] Implementar E2 para todas as configurações mínimas, usando decodificação estrita e verificador independente.
- [x] Implementar o circuito QAOA p=1, a grade sem ruído, as escolhas `oracle_P_opt` e `energy`, e os controles de semente 7.
- [x] Implementar E4 para ordem de bits antes e depois da transpilaçao e E5 para estado uniforme em ângulos zero.
- [x] Transpilar cada circuito por cinco sementes e registrar layout, CZ, profundidades e semente escolhida.
- [x] Executar as três sementes de ruído, agregar 12.000 medições por circuito e avaliar viabilidade, energia, gap e probabilidade de ótimo.
- [x] Executar o baseline SA interno com 12.000 leituras e a mesma avaliação de amostras.
- [x] Implementar H1, H2, Wilson e o portão IQM-02 sem alterar o pré-registro após os resultados.
- [x] Implementar E6 e E7, incluindo a declaração explícita do limite da guarda de sockets Python.
- [x] Adicionar workflow isolado, manifesto `hubstry.qpu-run/1`, relatório, circuitos e `SHA256SUMS`.
- [x] Baixar o artefato de um run bem-sucedido, verificar as somas SHA-256 e registrá-lo em commit separado.

## Rodada 2 (correção após revisão independente do PR #12)

- [x] Corrigir `noiseless_probabilities` para `np.int64` (o `uint32` fazia `1 - 2*bit` valer 4294967295).
- [x] Teste E8 (NumPy contra Qiskit `Statevector`): casos aleatórios, caso analítico e instâncias reais; falhou no código antigo (run 50310050854) e passa no corrigido.
- [x] Tornar efetivas as sementes de ruído pré-registradas (`IQMFakeBackend.run` descarta `seed_simulator`) e testar (E9).
- [x] Preservar a execução invalidada em `experiments/iqm/IQM-01/invalidated-run-50294090960/`, com README.
- [x] Diagnósticos exploratórios D1 (só medição), D2 (Hadamard) e D3 (QAOA seguido do inverso), e tabela de controles sem e com ruído.
- [x] Registrar a limitação da métrica decodificada contra `p0` (E3b e relatório), sem alterar H1, H2 nem o portão.
- [x] Nova execução por `workflow_dispatch` na branch (run 50315261845), artefatos em commit separado.

## Evidência registrada (rodada 2)

- [x] E1–E9 aprovados no workflow offline.
- [x] Resultados pré-registrados e leitura completa estão em `experiments/iqm/IQM-01/REPORT.md` e `results/metrics.json`. A evidência da execução invalidada não deve ser citada.
- [x] O veredito mecânico do portão é registrado separadamente da interpretação científica e da recomendação sobre hardware. Hardware permanece bloqueado até nova deliberação do fundador, independentemente do veredito mecânico.

## Ações humanas pendentes

- [ ] Revisor independente decide se a métrica decodificada de `P(ótimo)` deve ser mantida ou substituída por novo pré-registro (ver limitação no relatório).
- [ ] Revisor independente confere o SHA do pré-registro, histórico unitário, manifesto, `SHA256SUMS`, commit gerador e commit de artefatos.
- [ ] Revisor avalia separadamente o aceite de engenharia e o registro científico, sem usar H1, H2 ou o portão como critério de merge.
- [ ] Fundador decide manualmente sobre o merge do PR. Nenhuma chamada a QPU, IQM-01b ou IQM-02 é autorizada por esta tarefa.
