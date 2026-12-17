# S00 — Riscos técnicos, metodológicos, de licença e reputação

| Prioridade | Risco | Evidência | Mitigação planejada |
|---|---|---|---|
| Alta | Apresentar BQM como CVRP/VRP correto | não representa sequência, cobertura exata ou capacidade; `QUBO_REVIEW.md` | S04: modelo canônico, solver exato, enumeração completa e verificador independente antes de escala |
| Alta | Sugerir QPU/híbrido ou vantagem quântica | só `neal` clássico; sem integração/exercício QPU | S08 condicionado, modalidades separadas e execução pelo proprietário |
| Alta | Declarar “PQC”, GDPR/ETS ou segurança operacional | SHA3/XOR/MAC didático sem AEAD/KEM/DSA | S09 condicionado; ou retirar a camada do pitch |
| Alta | Alegar 48,6% CO₂ como ganho operacional | baseline sintética por viagens individuais, sem consumo/emissão medidos | S01 remove badge; S07 separa distância, estimativa e medição |
| Alta | Declarar TRL 4–5/produção sem evidência | somente demonstrador/smoke tests/interface | S10 aplica critérios e fronteiras de maturidade por subsistema |
| Alta | Dataset “Porto Taxi real” sem cadeia de custódia | CSV não tem licença, URL, hash de origem ou trajetória | S01 rotula como amostra ilustrativa de proveniência não verificada; S02 usa dados com licença/proveniência |
| Média-alta | Comparação injusta com OR-Tools | modelos e número de veículos diferentes; execução única | S05 pré-registra instâncias, orçamento, seeds e viabilidade |
| Média | Dashboard pode induzir decisão | dados hardcoded/divergentes, falha de rerun, CO₂ inconsistente | S01 saneia/removerá duplicatas após aceite |
| Média | Dependências e imagem não reproduzíveis | ranges sem lock/hashes, Docker vazio de opcionais | S02/S05 registrar versões; futura revisão de supply chain |
| Média | Licença de dados conflitar com licença do código | CC BY-NC-SA não cobre ativos de terceiros | inventário de licenças por ativo em S02 |
| Média | Afirmação de propriedade intelectual absoluta | Git não prova originalidade/titularidade; bibliotecas/dados de terceiros | S01 limita linguagem às evidências; S06 testa contribuição mensurável |
| Média | Processamento pesado no dispositivo do proprietário | OSRM/matrizes podem exceder recursos | S03 limita execução a Actions/Codespaces/nuvem autorizada |

## Critério de comunicação

Até existir medida reproduzível, escrever **“não medido”**. Nenhum número de distância, gap, tempo, consumo, CO₂e ou custo deve ser apresentado como resultado novo sem comando, seed, versões e hardware registrados.
