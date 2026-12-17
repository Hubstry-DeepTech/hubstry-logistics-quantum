# S08 — Computação quântica real (condicionada)

## Objetivo
Distinguir de modo auditável SA clássico, solver híbrido gerenciado e QPU direta, sem prometer vantagem quântica.

## Entregáveis
- Interfaces e relatórios separados para `neal`/CPU, híbrido e QPU.
- Modelo de registro de solver, tempo total, acesso QPU, embedding, parâmetros, versão e metadados.
- Procedimento “EXECUÇÃO PELO PROPRIETÁRIO” para qualquer credencial/conta.

## Critérios de aceite testáveis
1. Sem autorização/custo/credencial do proprietário, nenhum serviço D-Wave é chamado.
2. `neal` é rotulado “simulated annealing clássico, CPU”.
3. Execução híbrida não é reportada como QPU isolada ou vantagem quântica.
4. Execução QPU pequena registra identificador, embedding, parâmetros, tempos e falhas.
5. Relatório nunca conclui vantagem quântica apenas por resultado híbrido/QPU.

## Dependências, riscos e proprietário
- **Dependências:** S04, S05 e S07; autorização expressa para serviço externo/custo. S08 só inicia após S07 na sequência operacional.
- **Riscos:** crédito, filas, variabilidade, limites de conectividade/embedding e interpretação enganosa.
- **Estimativa:** 2–4 dias após autorização; caso contrário, apenas documentação.
- **Ação do proprietário:** criar/usar credenciais localmente e executar; não compartilhar segredo.
