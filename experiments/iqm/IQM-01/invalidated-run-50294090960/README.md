# Execução invalidada (run 50294090960)

Esta pasta preserva, sem alteração de conteúdo, os artefatos da primeira execução do IQM-01. Ela está **invalidada** e não deve ser citada como resultado. A execução válida está em `../` (rodada 2).

## Motivo

Em `noiseless_probabilities` (`tools/iqm01_qaoa_offline.py`), os índices eram `np.uint32`. Com isso `1 - 2*bit` resultava em 4294967295 em vez de −1 quando o bit valia 1, e as energias de Ising do simulador de vetor de estado ficaram erradas. A correção usa `np.int64`, e o teste E8 compara o simulador com o `Statevector` do Qiskit.

## O que foi afetado

- A seleção dos pares de ângulos `oracle_P_opt` e `energy`. Pares antigos (índices γ, β): F0 oracle (17, 12) e energy (15, 22); F1 oracle (8, 43) e energy (8, 45).
- Todos os valores sem ruído (`results/statevector_grid.json`, `p_opt` da grade).
- Consequentemente H1, H2 e o portão desta execução, calculados sobre ângulos mal escolhidos.

## O que continua válido

As contagens com ruído (`results/noisy_counts.json`, `results/control_counts.json`) continuam sendo medições dos circuitos de fato executados, com os ângulos que foram de fato usados. Elas não representam a seleção correta dos ângulos. Além disso, `IQMFakeBackend.run` descarta `seed_simulator`; as sementes 101, 202 e 303 não foram aplicadas nessa execução, e essas contagens não são reproduzíveis por semente.

## Observação sobre `SHA256SUMS`

O `SHA256SUMS` desta pasta é o original e usa caminhos relativos à antiga raiz `IQM-01/` (antes da movimentação). A verificação íntegra dos arquivos movidos é feita pelo `SHA256SUMS` da raiz `IQM-01/` da execução nova, que cobre esta pasta.
