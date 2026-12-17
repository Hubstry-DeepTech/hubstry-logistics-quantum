# S04 — Tasks (HOLD até merge manual de S02)

- [ ] Especificar CVRP e VRPTW como problemas distintos, com matriz e objetivo preservados.
- [ ] Implementar verificador independente do decodificador e testes negativos de cobertura, capacidade, rota e janelas.
- [ ] Implementar referência exata para instâncias pequenas.
- [ ] Definir formulação QUBO com decisão de rota, cobertura e desigualdade de capacidade provadas; documentar folga/discretização e códigos inválidos.
- [ ] Enumerar integralmente as configurações QUBO de cada fixture pequena e registrar energia, decisão, veredito e custo.
- [ ] Comparar mínimos globais QUBO com ótimos exatos e exigir separação energética estrita entre inviáveis e melhor viável.
- [ ] Registrar contraexemplos/divergências; proibir reparo silencioso e bloquear escala enquanto houver falha.
- [ ] Tratar balanceamento somente como objetivo opcional, fora da comparação direta com BKS da Trilha A quando modificar o problema.

**Portão:** correção demonstrada por enumeração e verificador independente antes de S03 ou de qualquer alegação de desempenho.
