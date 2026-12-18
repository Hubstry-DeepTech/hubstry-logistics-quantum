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

## Evidência registrada

- [x] E1–E7 aprovados no workflow offline.
- [x] H1 aprovado em F0 e F1 no artefato versionado.
- [x] H2 não aprovado em F0 nem F1 no artefato versionado; registrado como resultado científico negativo válido.
- [x] Portão mecânico IQM-02 marcou F0 e F1 elegíveis sob a heurística pré-registrada; isso não autoriza hardware, gasto ou alteração de TRL.

## Ações humanas pendentes

- [ ] Revisor independente confere o SHA do pré-registro, histórico unitário, manifesto, `SHA256SUMS`, commit gerador e commit de artefatos.
- [ ] Revisor avalia separadamente o aceite de engenharia e o registro científico, sem usar H1, H2 ou o portão como critério de merge.
- [ ] Fundador decide manualmente sobre o merge do PR. Nenhuma chamada a QPU, IQM-01b ou IQM-02 é autorizada por esta tarefa.
