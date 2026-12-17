# S04 — Design

Separar três contratos: modelo de problema, modelo QUBO e verificador. O verificador não chama o solver e recebe rotas explicitamente. Para CVRP testa depósito, cobertura exatamente uma vez, capacidade e custo na matriz definida. Para VRPTW acrescenta tempo de viagem, serviço e janelas. O modelo exato usa a mesma instância/custo e produz solução de referência em casos pequenos.

A formulação QUBO deve incluir decisão de rota (por exemplo arcos ou posição) e codificar desigualdade de capacidade com slack/alternativa provada. Cada termo possui derivação e teste de sinal. A equivalência é demonstrada por enumeração onde possível, comparando energia, decodificação, viabilidade e objetivo contra o modelo exato.
