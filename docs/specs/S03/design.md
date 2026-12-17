# S03 — Design

Pipeline: obter extrato OSM público licenciado → registrar hash/recorte → `osrm-extract` com perfil versionado → particionar/customizar → subir serviço local em container → consultar tabela em lotes → persistir matriz e manifesto. Todo processamento pesado ocorre em runner/ambiente autorizado, nunca na máquina do proprietário.

A API interna recebe pares ordenados e devolve distância/duração com `distance_source=osrm`. Cache é indexado por hash do extrato, perfil, versão OSRM, coordenadas e parâmetros. Haversine só é uma estratégia selecionada explicitamente, devolvendo rótulo de fallback e motivo. Instâncias CVRPLIB nunca passam por esse adaptador na Trilha A.
