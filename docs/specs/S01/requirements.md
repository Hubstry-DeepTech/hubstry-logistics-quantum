# S01 — Integridade documental e saneamento

## Objetivo
Alinhar README, badges, dados de exemplo e artefatos ao estado comprovado em S00, sem criar métricas substitutas ou alterar o motor de otimização.

## Entregáveis
- README sem badge/afirmação de redução de 48,6%; sem alegação de TRL 4–5, QPU exercitada, produção ou dados Porto reais não comprovados.
- `data/porto_taxi_sample.csv` rotulado explicitamente como **amostra ilustrativa de proveniência não verificada**, com limitações.
- Remoção justificada de `fix_readme_accents.py`, `update_readme.py` e da duplicata de resultados, ou migração documentada para um único artefato canônico.
- Inventário de mudanças e atualização da proveniência.

## Critérios de aceite testáveis
1. Busca por `48.6`, `48,6`, `CO₂ Reduction`, `TRL-4_to_5` e equivalentes não encontra promessa quantitativa no README.
2. README declara que a amostra do Porto é uma amostra ilustrativa de proveniência não verificada, não representa trajetórias reais comprovadas e não é classificada como sintética sem evidência.
3. Só existe um formato canônico de resultado de benchmark, com produtor e consumidor documentados.
4. Scripts avulsos foram removidos ou possuem comando documentado, teste e responsabilidade clara.
5. Não há novo número de desempenho, emissões ou TRL sem execução reproduzível.

## Dependências, riscos e proprietário
- **Dependência:** S00 aceito.
- **Riscos:** redução de atratividade do pitch; links/screenshot ainda propagarem textos antigos.
- **Estimativa:** 1–2 dias de fundador solo com agentes.
- **Ação do proprietário:** aprovar linguagem pública e autorizar remoções de arquivos versionados. Sem serviços externos.
