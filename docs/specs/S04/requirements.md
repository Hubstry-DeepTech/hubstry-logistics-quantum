# S04 — Validação matemática do QUBO

## Objetivo
Demonstrar correção em instâncias pequenas antes de escala: equivalência entre problema, QUBO e solução decodificada, com verificação independente de viabilidade.

## Entregáveis
- Modelo exato de referência (CP-SAT, HiGHS ou enumeração) para casos pequenos.
- Verificador independente do decodificador, para cobertura, unicidade, capacidade, depósito, rota e, quando aplicável, janelas de tempo.
- Enumeração completa das configurações QUBO em instâncias pequenas e relatório de energia, viabilidade, contraexemplos e divergências.
- Derivação de penalidades, incluindo desigualdade de capacidade com folga ou técnica equivalente documentada.

## Critérios de aceite testáveis
1. O verificador independente rejeita omissão, duplicação, excesso de capacidade, rota desconexa e violação de janela, inclusive quando o decodificador produz uma rota aparentemente completa.
2. Em cada instância enumerável, todas as atribuições/configurações QUBO são enumeradas, sem amostragem; o relatório identifica mínimos globais, soluções decodificadas e o ótimo do modelo exato.
3. Os mínimos globais do QUBO correspondem a ótimos viáveis do modelo exato sob a mesma instância, matriz, convenções e objetivo. Qualquer divergência é falha explícita.
4. Há separação energética estrita: `min E(x)` entre configurações inviáveis é **estritamente maior** que `min E(x)` entre configurações viáveis. Empate viável/inviável no mínimo global é falha de validação.
5. Não há reparo silencioso de amostra inviável. A amostra, a decisão de rejeição do verificador e o contraexemplo ficam registrados.
6. Para CVRP, capacidade é `Σ_i d_i x_{v,i} ≤ C`; não é aceita penalidade de igualdade sem folga. A técnica adotada deve usar `s_v≥0` em `Σ_i d_i x_{v,i}+s_v=C` ou alternativa provada para desigualdade.
7. Demandas são inteiras e não negativas na unidade declarada, ou a discretização, escala e erro de arredondamento estão documentados. Em codificação binária convencional, a folga usa `⌈log₂(C+1)⌉` bits por veículo e trata códigos acima de `C`.
8. Cobertura exata e capacidade são obrigatórias; balanceamento é objetivo opcional. Na Trilha A, qualquer objetivo adicional que altere o problema original impede comparação direta com sua BKS.
9. CVRP e VRPTW têm modelos/validadores distintos; janelas nunca são descartadas. Nenhum benchmark de escala começa sem as regressões de correção verdes.

## Dependências, riscos e proprietário
- **Dependências:** S02. S04 antecede S03 na sequência operacional; usa instâncias com matriz original da Trilha A e fixtures pequenas, sem OSRM.
- **Riscos:** formulação atual pode exigir reescrita substancial; enumeração cresce exponencialmente; solver exato pode expor inviabilidade.
- **Estimativa:** 5–8 dias.
- **Ação do proprietário:** aprovar a formulação-alvo ao fim da especificação; não requer serviço externo.
