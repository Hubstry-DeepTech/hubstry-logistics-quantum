# S08 — Design

Interface `SolverRun` declara modalidade obrigatória: `classical_simulated_annealing`, `managed_hybrid` ou `direct_qpu`. Cada execução persiste solver ID, versão, parâmetros, seed quando suportado, tempo parede, tempo de acesso QPU quando aplicável, embedding/chains e status. Segredos jamais entram em arquivo, log ou CI; a variável de ambiente é apenas documentada.

O adaptador QPU deve ser opt-in, exigir confirmação de autorização no procedimento humano e limitar instâncias pequenas validadas em S04. O relatório compara modalidades sem atribuir causalidade à QPU no híbrido.
