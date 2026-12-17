# S00 — Autoria, integração e hipóteses de inovação

## Limite da análise

O histórico Git registra autoria declarada de commits, não prova originalidade, titularidade exclusiva, ausência de cópia, patenteabilidade nem direitos sobre dados de terceiros. No commit auditado há 31 commits com duas identidades nominais de Guilherme Gonçalves Machado. O primeiro núcleo do projeto aparece em `5fff11f` (2026-05-30); isso é rastreabilidade interna, não prova de inovação científica.

## O que o repositório efetivamente contém

| Categoria | Constatação |
|---|---|
| Código próprio observável | Orquestração Python do demonstrador, adaptadores locais, SA simples, construção BQM, KPI de sustentabilidade, interface Streamlit e documentação. |
| Formulação matemática | Uma formulação de atribuição BQM própria no código, mas sem evidência de correção para CVRP/VRP e sem base para afirmar originalidade. |
| Heurísticas | Ordenação por vizinho mais próximo e SA local são técnicas conhecidas. A combinação atual não demonstra contribuição nova. |
| Decomposição | Não existe decomposição no commit auditado. |
| Integrações de terceiros | Python; `dimod`/`neal` da D-Wave; OR-Tools; Streamlit/Plotly/Folium/Pandas/Numpy. São integrações de bibliotecas, não autoria das bibliotecas ou dos métodos subjacentes. |
| Dados/referências | CSV sem procedência demonstrada; links e referências não conferem direito de redistribuição nem autoria de dados. |

Menções a “IoT Protocol Hubstry”, “Gurudev Core” e “Hubstry Security” não são implementações disponíveis neste repositório e não podem ser auditadas aqui.

## Afirmações que não podem ser feitas hoje

- “Formulação QUBO original/proprietária” ou “moat” técnico.
- Superioridade sobre OR-Tools, benchmark de mercado ou vantagem quântica.
- Titularidade exclusiva de todos os ativos e dados.
- Segurança pós-quântica, certificação ou maturidade produtiva.

A licença CC BY-NC-SA do repositório também deve ser avaliada com qualquer discurso de exclusividade; direitos de código, dependências e dados são camadas diferentes.

## Hipóteses de inovação que só podem ser testadas por ablação

| Hipótese | Comparação necessária | Evidência de benefício |
|---|---|---|
| Decomposição capacitada melhora escalabilidade | mesmo modelo/solver, com e sem clusterização | taxa de viabilidade, custo, tempo e tamanho resolvível em protocolo fixo |
| Formulação QUBO tem valor além de heurística simples | QUBO validado vs. guloso/NN/SA no mesmo orçamento | métricas por instância, seeds e intervalos; também reportar resultados negativos |
| Seleção de solver altera resultado de forma útil | mesma instância/QUBO, `neal`, exato pequeno, híbrido/QPU se autorizado | solução viável e qualidade/tempo segregados por modalidade |
| Pipeline viário gera valor logístico | Haversine explícito vs. OSRM em mesma demanda | impacto na decisão e no custo, sem usar BKS de instância modificada |

## Posição recomendada até S06

Descrever o projeto como integração experimental/demonstrador e tratar cada hipótese como aberta. Uma alegação científica requer formulação correta, protocolo pré-registrado, dados com proveniência, baselines equivalentes, código/resultados reproduzíveis e análise de ablação.
