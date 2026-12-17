# S09 — Design

Antes de biblioteca, produzir modelo de ameaças: atores, ativos, canal, confiança, rotação, armazenamento, disponibilidade e exclusões. Só então escolher demonstração: ML-KEM para confidencialidade de manifestos ou ML-DSA para integridade de registros. `liboqs-python` fica isolado em adaptador experimental, com dados sintéticos e falha fechada.

A interoperabilidade com Hubstry Security é avaliada por contrato/documento, sem alterar o outro repositório. Não usar palavras “produção”, “FIPS”, “certificado” ou “seguro” para o experimento. Alternativa de design plenamente aceitável é remover o componente do pitch.
