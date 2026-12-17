# S05 — Design

O protocolo é arquivo versionado e imutável por rodada: catálogo de instâncias, modalidade, seeds, limites, versões, hardware e métricas. Um adaptador comum normaliza a saída de cada solver, mas nunca mascara timeout/erro/inviabilidade. O verificador é a porta obrigatória antes de calcular custo/gap.

Trilha A mede custo na matriz original e compara à BKS publicada somente sem modificação. Trilha B mede matriz OSRM e compara aos baselines/melhor experimental. Resultados brutos em JSONL/CSV mais manifesto permitem reanálise. CI executa conjunto mínimo determinístico, enquanto campanhas pesadas ficam em infraestrutura autorizada.
