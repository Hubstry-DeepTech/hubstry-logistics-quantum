# S02 — Dados e proveniência

## Objetivo
Introduzir leitores reproduzíveis para CVRPLIB (Trilha A) e LoggiBUD (Trilha B), convertendo-os para um formato interno único e rastreável.

## Entregáveis
- Leitor `vrplib` que preserve matriz, demanda, capacidade, depósito, restrições, objetivo e regras de arredondamento originais.
- Leitor LoggiBUD, incluindo dados do Rio de Janeiro, e adaptador ao formato interno.
- Manifesto de proveniência com URL, versão, SHA-256, licença, natureza, transformações e data de obtenção.
- Scripts de download verificável; dados grandes ignorados pelo Git.

## Critérios de aceite testáveis
1. Uma instância CVRP e uma VRPTW são classificadas corretamente; VRPTW não perde janelas silenciosamente.
2. Instância CVRPLIB preserva os valores/matriz e convenções originais; BKS fica separada de ótimo comprovado.
3. LoggiBUD é identificado como MIT e cada transformação é registrada.
4. Cada download valida SHA-256 e falha claramente sem acesso ou hash esperado.
5. Formato interno contém tipo de problema e não permite comparar BKS após trocar matriz por OSRM.

## Dependências, riscos e proprietário
- **Dependências:** S01; acesso de leitura às fontes públicas.
- **Riscos:** licença/redistribuição, mudanças de URL/formato, volume de dados.
- **Estimativa:** 3–5 dias.
- **Ação do proprietário:** autorizar downloads públicos e revisar aceitação de licenças; nenhum dado grande no Git.
