# S02 — Design

Formato interno proposto: `ProblemInstance` imutável com `instance_id`, `problem_type` (`CVRP`/`VRPTW`), `depot`, demandas, capacidade, coordenadas opcionais, matriz opcional, janelas/serviço opcionais, convenção de custo e `Provenance`. `Provenance` contém URL, versão, licença, SHA-256, natureza, transformação e data. Validador impede ausência de janela em instância VRPTW.

Trilha A mantém matriz/custo/rounding da instância `vrplib`; BKS é metadado separado com origem e rótulo “BKS” ou “ótimo comprovado”. Trilha B converte LoggiBUD para o mesmo modelo e delega matriz a S03. Downloaders gravam em cache ignorado, validam hash e nunca versionam corpus grande.
