# S06 — Design

A decomposição recebe instância e limites, produz clusters com demanda/identificadores auditáveis e cria subinstâncias no mesmo contrato de S02. Após resolver clusters, um integrador soma custo na matriz global e chama o verificador global. Qualquer reparo de fronteira deve ser uma modalidade experimental própria.

Ablations mínimas: sem decomposição vs. clusterização; QUBO de referência vs. alteração proposta; `neal` vs. baseline selecionado. Todas usam a mesma entrada, seed/orçamento quando aplicável e reportam viabilidade antes de qualidade. Não usar termos como “escalável” sem curva medida.
