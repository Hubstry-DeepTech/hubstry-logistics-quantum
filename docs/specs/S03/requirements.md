# S03 — Matriz viária OSRM

## Objetivo
Construir matriz viária local reprodutível para a Trilha B, deixando Haversine apenas como fallback explicitamente rotulado.

## Entregáveis
- OSRM em Docker com extrato OSM delimitado para a região autorizada, por exemplo bounding box do Rio.
- Job em GitHub Actions, Codespaces ou nuvem autorizada para pré-processamento/matriz pesada.
- Cache de matriz e manifesto de extrato, perfil, versão, hash, parâmetros e cobertura.
- Política de fallback Haversine visível ao usuário e ao relatório.

## Critérios de aceite testáveis
1. Nenhuma chamada de volume usa servidor público OSRM.
2. Dado o mesmo extrato/perfil/pares, cache reproduz a mesma matriz ou invalida por hash.
3. Falha do OSRM só permite Haversine quando opção explícita estiver ativada e o resultado traz `distance_source=haversine_fallback`.
4. Execução pesada não roda no notebook do proprietário.
5. Não se usa BKS CVRPLIB após substituir a matriz original por OSRM.

## Dependências, riscos e proprietário
- **Dependências:** S02 e S04, nesta ordem operacional; S04 valida o núcleo em instâncias pequenas antes de introduzir matriz viária na Trilha B.
- **Riscos:** tamanho do extrato, tempo de pré-processamento, cobertura/roteabilidade e crédito de CI/nuvem.
- **Estimativa:** 4–6 dias.
- **Ação do proprietário:** autorizar ambiente/limites de crédito e região de dados. Nenhuma conta ou serviço pago novo.
