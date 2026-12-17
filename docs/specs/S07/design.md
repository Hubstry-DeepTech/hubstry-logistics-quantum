# S07 — Design

O esquema de saída contém quatro campos não intercambiáveis: `distance_calculated`, `fuel_estimated`, `co2e_estimated`, `co2e_measured`. Estimativa exige perfil de veículo, combustível, unidade, taxa de consumo, fator de emissão, fonte e escopo. Medição exige medidor/fonte operacional ainda inexistente.

A baseline, quando houver, é objeto explícito com período, escopo, método e hash. A camada de apresentação proíbe converter automaticamente distância poupada em emissão poupada. Fontes têm versão/URL/data e testes de unidade verificam conversões.
