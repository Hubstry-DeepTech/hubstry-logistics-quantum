# IQM-01 — Algoritmo Quântico de Otimização Aproximada (QAOA) offline

## Objetivo e escopo

O IQM-01 verificou em simulação local se o QUBO (Quadratic Unconstrained Binary Optimization, otimização binária quadrática sem restrições) validado no S04 pode alimentar QAOA de profundidade p=1 nas instâncias F0 e F1. Foram usados somente o perfil local `IQMFakeGarnet`, transpilaçao local e simulação com ruído. Não houve unidade de processamento quântico (QPU), hardware, créditos, credenciais ou serviço quântico remoto.

## Aceite de engenharia

A integração contínua (CI) executa E1 a E7 antes deste gerador. Como este relatório só é criado após `pytest` retornar sucesso, E1 (equivalência QUBO–Ising), E2 (decodificação e verificador), E3 (multiplicidade e referência uniforme), E4 (ordem dos bits), E5 (estado uniforme), E6 (detector estático) e E7 (guarda de sockets Python) foram aprovados nesta execução. O guarda cobre conexões feitas pelo Python, não é isolamento integral de rede no sistema operacional (código nativo ou subprocessos podem contorná-lo).

## Registro científico pré-registrado

A seleção confirmatória `oracle_P_opt` maximiza a probabilidade do ótimo na grade sem ruído. É uma calibração orientada por oráculo: usa o ótimo conhecido e não estaria disponível em um problema real. O par `energy` minimiza a energia esperada sem usar o ótimo. H1 aplica binomial exato unilateral contra `p0`; H2 aplica Fisher exato unilateral contra o controle confirmatório, ambos com α=0,0025. Os controles exploratórios e `energy` recebem somente descrição e intervalos de Wilson.

H2 compara pipelines completos de execução, isto é, ângulos, transpilaçao, layout e ruído. Ela não isola nem atribui causalidade apenas aos ângulos. Os CZ e as profundidades dos pipelines comparados aparecem em `metrics.json`.

## Métricas, hipóteses e portão

```json
{
  "F0": {
    "oracle": {
      "shots": 12000,
      "optimal_count": 1193,
      "p_opt": 0.09941666666666667,
      "p_opt_wilson_95": [
        0.094190544628918,
        0.10489917735875325
      ],
      "feasible_count": 2613,
      "feasible_rate": 0.21775,
      "mean_qubo_energy": 66.7755,
      "mean_optimality_gap_feasible": 2.1737466513585915
    },
    "energy": {
      "shots": 12000,
      "optimal_count": 661,
      "p_opt": 0.05508333333333333,
      "p_opt_wilson_95": [
        0.0511419670124194,
        0.05930946333752376
      ],
      "feasible_count": 1343,
      "feasible_rate": 0.11191666666666666,
      "mean_qubo_energy": 77.52025,
      "mean_optimality_gap_feasible": 2.031273268801191
    },
    "control_confirmatory": {
      "shots": 12000,
      "optimal_count": 1213,
      "p_opt": 0.10108333333333333,
      "p_opt_wilson_95": [
        0.0958170168432486,
        0.10660497174734475
      ],
      "feasible_count": 2679,
      "feasible_rate": 0.22325,
      "mean_qubo_energy": 79.25283333333333,
      "mean_optimality_gap_feasible": 2.188876446435237
    },
    "controls_exploratory": {
      "control_exploratory_1": {
        "shots": 12000,
        "optimal_count": 867,
        "p_opt": 0.07225,
        "p_opt_wilson_95": [
          0.06775335818530184,
          0.07702041817473904
        ],
        "feasible_count": 1801,
        "feasible_rate": 0.15008333333333335,
        "mean_qubo_energy": 71.79608333333333,
        "mean_optimality_gap_feasible": 2.0744031093836757
      },
      "control_exploratory_2": {
        "shots": 12000,
        "optimal_count": 657,
        "p_opt": 0.05475,
        "p_opt_wilson_95": [
          0.05082037939805488,
          0.058964597631303864
        ],
        "feasible_count": 1432,
        "feasible_rate": 0.11933333333333333,
        "mean_qubo_energy": 77.46125,
        "mean_optimality_gap_feasible": 2.164804469273743
      },
      "control_exploratory_3": {
        "shots": 12000,
        "optimal_count": 679,
        "p_opt": 0.05658333333333333,
        "p_opt_wilson_95": [
          0.05258962296999067,
          0.060860847322582394
        ],
        "feasible_count": 1420,
        "feasible_rate": 0.11833333333333333,
        "mean_qubo_energy": 75.35866666666666,
        "mean_optimality_gap_feasible": 2.0873239436619717
      },
      "control_exploratory_4": {
        "shots": 12000,
        "optimal_count": 1139,
        "p_opt": 0.09491666666666666,
        "p_opt_wilson_95": [
          0.08980141350250367,
          0.10029118865727787
        ],
        "feasible_count": 2222,
        "feasible_rate": 0.18516666666666667,
        "mean_qubo_energy": 74.35791666666667,
        "mean_optimality_gap_feasible": 1.9495949594959496
      },
      "control_exploratory_5": {
        "shots": 12000,
        "optimal_count": 298,
        "p_opt": 0.024833333333333332,
        "p_opt_wilson_95": [
          0.02219740175637561,
          0.02777338975053129
        ],
        "feasible_count": 569,
        "feasible_rate": 0.04741666666666667,
        "mean_qubo_energy": 107.7695,
        "mean_optimality_gap_feasible": 1.9050966608084359
      },
      "control_exploratory_6": {
        "shots": 12000,
        "optimal_count": 245,
        "p_opt": 0.020416666666666666,
        "p_opt_wilson_95": [
          0.018035604727925342,
          0.023104680281237966
        ],
        "feasible_count": 632,
        "feasible_rate": 0.05266666666666667,
        "mean_qubo_energy": 63.673833333333334,
        "mean_optimality_gap_feasible": 2.449367088607595
      },
      "control_exploratory_7": {
        "shots": 12000,
        "optimal_count": 746,
        "p_opt": 0.06216666666666667,
        "p_opt_wilson_95": [
          0.05798504845834526,
          0.06662851495401687
        ],
        "feasible_count": 1503,
        "feasible_rate": 0.12525,
        "mean_qubo_energy": 90.40158333333333,
        "mean_optimality_gap_feasible": 2.014637391882901
      },
      "control_exploratory_8": {
        "shots": 12000,
        "optimal_count": 619,
        "p_opt": 0.051583333333333335,
        "p_opt_wilson_95": [
          0.04776745067629798,
          0.05568621980750876
        ],
        "feasible_count": 1325,
        "feasible_rate": 0.11041666666666666,
        "mean_qubo_energy": 77.69458333333333,
        "mean_optimality_gap_feasible": 2.131320754716981
      },
      "control_exploratory_9": {
        "shots": 12000,
        "optimal_count": 758,
        "p_opt": 0.06316666666666666,
        "p_opt_wilson_95": [
          0.0589524751518485,
          0.06766044822226686
        ],
        "feasible_count": 1548,
        "feasible_rate": 0.129,
        "mean_qubo_energy": 75.503,
        "mean_optimality_gap_feasible": 2.041343669250646
      },
      "control_exploratory_10": {
        "shots": 12000,
        "optimal_count": 763,
        "p_opt": 0.06358333333333334,
        "p_opt_wilson_95": [
          0.05935566152651727,
          0.06809032849832865
        ],
        "feasible_count": 1574,
        "feasible_rate": 0.13116666666666665,
        "mean_qubo_energy": 75.48708333333333,
        "mean_optimality_gap_feasible": 2.0609911054637866
      },
      "control_exploratory_11": {
        "shots": 12000,
        "optimal_count": 606,
        "p_opt": 0.0505,
        "p_opt_wilson_95": [
          0.04672395964609195,
          0.05456373754581542
        ],
        "feasible_count": 1064,
        "feasible_rate": 0.08866666666666667,
        "mean_qubo_energy": 87.13975,
        "mean_optimality_gap_feasible": 1.7218045112781954
      },
      "control_exploratory_12": {
        "shots": 12000,
        "optimal_count": 917,
        "p_opt": 0.07641666666666666,
        "p_opt_wilson_95": [
          0.071797811283199,
          0.08130663158414715
        ],
        "feasible_count": 1807,
        "feasible_rate": 0.15058333333333335,
        "mean_qubo_energy": 78.67941666666667,
        "mean_optimality_gap_feasible": 1.9701162147205313
      },
      "control_exploratory_13": {
        "shots": 12000,
        "optimal_count": 510,
        "p_opt": 0.0425,
        "p_opt_wilson_95": [
          0.03903473133763959,
          0.046258086160241664
        ],
        "feasible_count": 914,
        "feasible_rate": 0.07616666666666666,
        "mean_qubo_energy": 78.26058333333333,
        "mean_optimality_gap_feasible": 1.7680525164113785
      },
      "control_exploratory_14": {
        "shots": 12000,
        "optimal_count": 850,
        "p_opt": 0.07083333333333333,
        "p_opt_wilson_95": [
          0.06637924454839339,
          0.0755621051991637
        ],
        "feasible_count": 1708,
        "feasible_rate": 0.14233333333333334,
        "mean_qubo_energy": 75.35308333333333,
        "mean_optimality_gap_feasible": 2.009367681498829
      },
      "control_exploratory_15": {
        "shots": 12000,
        "optimal_count": 629,
        "p_opt": 0.05241666666666667,
        "p_opt_wilson_95": [
          0.048570466182829404,
          0.05654933760243839
        ],
        "feasible_count": 1096,
        "feasible_rate": 0.09133333333333334,
        "mean_qubo_energy": 82.33408333333334,
        "mean_optimality_gap_feasible": 1.7043795620437956
      },
      "control_exploratory_16": {
        "shots": 12000,
        "optimal_count": 820,
        "p_opt": 0.06833333333333333,
        "p_opt_wilson_95": [
          0.06395564221755631,
          0.07298730762561761
        ],
        "feasible_count": 1587,
        "feasible_rate": 0.13225,
        "mean_qubo_energy": 74.78291666666667,
        "mean_optimality_gap_feasible": 1.9332073093887838
      },
      "control_exploratory_17": {
        "shots": 12000,
        "optimal_count": 385,
        "p_opt": 0.03208333333333333,
        "p_opt_wilson_95": [
          0.029077082207724574,
          0.03538906902189348
        ],
        "feasible_count": 758,
        "feasible_rate": 0.06316666666666666,
        "mean_qubo_energy": 122.93416666666667,
        "mean_optimality_gap_feasible": 1.9683377308707124
      },
      "control_exploratory_18": {
        "shots": 12000,
        "optimal_count": 713,
        "p_opt": 0.059416666666666666,
        "p_opt_wilson_95": [
          0.05532628222070015,
          0.06378904129684049
        ],
        "feasible_count": 1272,
        "feasible_rate": 0.106,
        "mean_qubo_energy": 85.541,
        "mean_optimality_gap_feasible": 1.7578616352201257
      },
      "control_exploratory_19": {
        "shots": 12000,
        "optimal_count": 1510,
        "p_opt": 0.12583333333333332,
        "p_opt_wilson_95": [
          0.12001874832371247,
          0.13188739932027413
        ],
        "feasible_count": 2903,
        "feasible_rate": 0.24191666666666667,
        "mean_qubo_energy": 59.08775,
        "mean_optimality_gap_feasible": 1.919393730623493
      }
    },
    "statistics": {
      "alpha_per_test": 0.0025,
      "H1_p_value": 0.0,
      "H1_pass": true,
      "H2_p_value": 0.6741266213225697,
      "H2_pass": false
    },
    "gate": {
      "cz_screening": true,
      "noisy_ratio": true,
      "eligible_local": true
    },
    "pipeline_comparison": {
      "oracle": {
        "cz": 34,
        "two_qubit_depth": 30,
        "depth": 56
      },
      "energy": {
        "cz": 34,
        "two_qubit_depth": 30,
        "depth": 55
      },
      "control": {
        "cz": 34,
        "two_qubit_depth": 30,
        "depth": 55
      }
    }
  },
  "F1": {
    "oracle": {
      "shots": 12000,
      "optimal_count": 43,
      "p_opt": 0.0035833333333333333,
      "p_opt_wilson_95": [
        0.002661518846622998,
        0.004822873473027025
      ],
      "feasible_count": 228,
      "feasible_rate": 0.019,
      "mean_qubo_energy": 199.92616666666666,
      "mean_optimality_gap_feasible": 4.859649122807017
    },
    "energy": {
      "shots": 12000,
      "optimal_count": 31,
      "p_opt": 0.0025833333333333333,
      "p_opt_wilson_95": [
        0.0018206053568728495,
        0.003664427001023908
      ],
      "feasible_count": 169,
      "feasible_rate": 0.014083333333333333,
      "mean_qubo_energy": 190.48091666666667,
      "mean_optimality_gap_feasible": 5.005917159763314
    },
    "control_confirmatory": {
      "shots": 12000,
      "optimal_count": 23,
      "p_opt": 0.0019166666666666666,
      "p_opt_wilson_95": [
        0.001277563323877816,
        0.0028745623928500977
      ],
      "feasible_count": 190,
      "feasible_rate": 0.015833333333333335,
      "mean_qubo_energy": 297.6675833333333,
      "mean_optimality_gap_feasible": 5.11578947368421
    },
    "controls_exploratory": {
      "control_exploratory_1": {
        "shots": 12000,
        "optimal_count": 64,
        "p_opt": 0.005333333333333333,
        "p_opt_wilson_95": [
          0.004179109682410684,
          0.006804162570307552
        ],
        "feasible_count": 386,
        "feasible_rate": 0.03216666666666667,
        "mean_qubo_energy": 275.99266666666665,
        "mean_optimality_gap_feasible": 5.072538860103627
      },
      "control_exploratory_2": {
        "shots": 12000,
        "optimal_count": 28,
        "p_opt": 0.0023333333333333335,
        "p_opt_wilson_95": [
          0.0016149096696278793,
          0.003370282697830562
        ],
        "feasible_count": 160,
        "feasible_rate": 0.013333333333333334,
        "mean_qubo_energy": 306.173,
        "mean_optimality_gap_feasible": 4.93125
      },
      "control_exploratory_3": {
        "shots": 12000,
        "optimal_count": 21,
        "p_opt": 0.00175,
        "p_opt_wilson_95": [
          0.00114493820758441,
          0.002673960848851293
        ],
        "feasible_count": 154,
        "feasible_rate": 0.012833333333333334,
        "mean_qubo_energy": 307.1135,
        "mean_optimality_gap_feasible": 5.175324675324675
      },
      "control_exploratory_4": {
        "shots": 12000,
        "optimal_count": 17,
        "p_opt": 0.0014166666666666668,
        "p_opt_wilson_95": [
          0.0008847199065949998,
          0.0022677258292562816
        ],
        "feasible_count": 117,
        "feasible_rate": 0.00975,
        "mean_qubo_energy": 352.45283333333333,
        "mean_optimality_gap_feasible": 4.905982905982906
      },
      "control_exploratory_5": {
        "shots": 12000,
        "optimal_count": 4,
        "p_opt": 0.0003333333333333333,
        "p_opt_wilson_95": [
          0.0001296342180783187,
          0.0008568382258735926
        ],
        "feasible_count": 33,
        "feasible_rate": 0.00275,
        "mean_qubo_energy": 473.10108333333335,
        "mean_optimality_gap_feasible": 4.848484848484849
      },
      "control_exploratory_6": {
        "shots": 12000,
        "optimal_count": 31,
        "p_opt": 0.0025833333333333333,
        "p_opt_wilson_95": [
          0.0018206053568728495,
          0.003664427001023908
        ],
        "feasible_count": 163,
        "feasible_rate": 0.013583333333333333,
        "mean_qubo_energy": 303.44225,
        "mean_optimality_gap_feasible": 4.840490797546012
      },
      "control_exploratory_7": {
        "shots": 12000,
        "optimal_count": 3,
        "p_opt": 0.00025,
        "p_opt_wilson_95": [
          8.502612075945309e-05,
          0.0007348329930463527
        ],
        "feasible_count": 25,
        "feasible_rate": 0.0020833333333333333,
        "mean_qubo_energy": 577.743,
        "mean_optimality_gap_feasible": 5.88
      },
      "control_exploratory_8": {
        "shots": 12000,
        "optimal_count": 6,
        "p_opt": 0.0005,
        "p_opt_wilson_95": [
          0.00022917399417092017,
          0.0010905251100732018
        ],
        "feasible_count": 56,
        "feasible_rate": 0.004666666666666667,
        "mean_qubo_energy": 308.4080833333333,
        "mean_optimality_gap_feasible": 5.410714285714286
      },
      "control_exploratory_9": {
        "shots": 12000,
        "optimal_count": 39,
        "p_opt": 0.00325,
        "p_opt_wilson_95": [
          0.002378458339605126,
          0.004439480659460474
        ],
        "feasible_count": 228,
        "feasible_rate": 0.019,
        "mean_qubo_energy": 301.35591666666664,
        "mean_optimality_gap_feasible": 5.035087719298246
      },
      "control_exploratory_10": {
        "shots": 12000,
        "optimal_count": 24,
        "p_opt": 0.002,
        "p_opt_wilson_95": [
          0.0013444113556504364,
          0.0029743276912235833
        ],
        "feasible_count": 122,
        "feasible_rate": 0.010166666666666666,
        "mean_qubo_energy": 306.2629166666667,
        "mean_optimality_gap_feasible": 4.983606557377049
      },
      "control_exploratory_11": {
        "shots": 12000,
        "optimal_count": 1,
        "p_opt": 8.333333333333333e-05,
        "p_opt_wilson_95": [
          1.4710531040911548e-05,
          0.00047192192247268335
        ],
        "feasible_count": 10,
        "feasible_rate": 0.0008333333333333334,
        "mean_qubo_energy": 595.3615,
        "mean_optimality_gap_feasible": 5.4
      },
      "control_exploratory_12": {
        "shots": 12000,
        "optimal_count": 5,
        "p_opt": 0.0004166666666666667,
        "p_opt_wilson_95": [
          0.00017798781134267756,
          0.0009750979627553391
        ],
        "feasible_count": 28,
        "feasible_rate": 0.0023333333333333335,
        "mean_qubo_energy": 438.31466666666665,
        "mean_optimality_gap_feasible": 4.928571428571429
      },
      "control_exploratory_13": {
        "shots": 12000,
        "optimal_count": 17,
        "p_opt": 0.0014166666666666668,
        "p_opt_wilson_95": [
          0.0008847199065949998,
          0.0022677258292562816
        ],
        "feasible_count": 113,
        "feasible_rate": 0.009416666666666667,
        "mean_qubo_energy": 311.83158333333336,
        "mean_optimality_gap_feasible": 5.15929203539823
      },
      "control_exploratory_14": {
        "shots": 12000,
        "optimal_count": 67,
        "p_opt": 0.005583333333333333,
        "p_opt_wilson_95": [
          0.004399232860280222,
          0.00708387938287633
        ],
        "feasible_count": 395,
        "feasible_rate": 0.032916666666666664,
        "mean_qubo_energy": 252.76558333333332,
        "mean_optimality_gap_feasible": 4.934177215189873
      },
      "control_exploratory_15": {
        "shots": 12000,
        "optimal_count": 60,
        "p_opt": 0.005,
        "p_opt_wilson_95": [
          0.0038867221233238637,
          0.006430096808809951
        ],
        "feasible_count": 358,
        "feasible_rate": 0.029833333333333333,
        "mean_qubo_energy": 280.58816666666667,
        "mean_optimality_gap_feasible": 5.022346368715084
      },
      "control_exploratory_16": {
        "shots": 12000,
        "optimal_count": 27,
        "p_opt": 0.00225,
        "p_opt_wilson_95": [
          0.0015468533868072537,
          0.0032717256505050817
        ],
        "feasible_count": 191,
        "feasible_rate": 0.015916666666666666,
        "mean_qubo_energy": 301.97325,
        "mean_optimality_gap_feasible": 5.219895287958115
      },
      "control_exploratory_17": {
        "shots": 12000,
        "optimal_count": 3,
        "p_opt": 0.00025,
        "p_opt_wilson_95": [
          8.502612075945309e-05,
          0.0007348329930463527
        ],
        "feasible_count": 30,
        "feasible_rate": 0.0025,
        "mean_qubo_energy": 571.7926666666667,
        "mean_optimality_gap_feasible": 5.466666666666667
      },
      "control_exploratory_18": {
        "shots": 12000,
        "optimal_count": 36,
        "p_opt": 0.003,
        "p_opt_wilson_95": [
          0.0021678512684321525,
          0.004150247740195132
        ],
        "feasible_count": 218,
        "feasible_rate": 0.018166666666666668,
        "mean_qubo_energy": 294.3114166666667,
        "mean_optimality_gap_feasible": 4.931192660550459
      },
      "control_exploratory_19": {
        "shots": 12000,
        "optimal_count": 17,
        "p_opt": 0.0014166666666666668,
        "p_opt_wilson_95": [
          0.0008847199065949998,
          0.0022677258292562816
        ],
        "feasible_count": 107,
        "feasible_rate": 0.008916666666666666,
        "mean_qubo_energy": 304.29025,
        "mean_optimality_gap_feasible": 5.177570093457944
      }
    },
    "statistics": {
      "alpha_per_test": 0.0025,
      "H1_p_value": 1.0502187461211995e-34,
      "H1_pass": true,
      "H2_p_value": 0.00924837180419037,
      "H2_pass": false
    },
    "gate": {
      "cz_screening": true,
      "noisy_ratio": true,
      "eligible_local": true
    },
    "pipeline_comparison": {
      "oracle": {
        "cz": 145,
        "two_qubit_depth": 100,
        "depth": 182
      },
      "energy": {
        "cz": 145,
        "two_qubit_depth": 100,
        "depth": 182
      },
      "control": {
        "cz": 145,
        "two_qubit_depth": 100,
        "depth": 181
      }
    }
  },
  "gate_to_IQM02": {
    "F0": true,
    "F1": true
  }
}
```

O portão para IQM-02 é uma heurística conservadora de triagem, não uma estimativa de fidelidade. Resultado negativo de H1, H2 ou do portão permanece um resultado científico válido e não reprova o aceite de engenharia.

## Limites

Este resultado não autoriza execução em hardware, mudança de Technology Readiness Level (TRL, nível de maturidade tecnológica) nem alegação de vantagem quântica. O baseline clássico é o simulated annealing interno pré-registrado, não uma comparação de desempenho geral.
