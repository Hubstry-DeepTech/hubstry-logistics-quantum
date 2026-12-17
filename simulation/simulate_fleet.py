"""
Hubstry Quantum-Ready Sustainable Logistics Platform
====================================================
Fleet Simulation — End-to-end orchestration of the logistics pipeline.

Coordinates the full data flow:
  1. IoT Bridge  → generates fleet telemetry & delivery points
  2. QUBO Solver → optimizes vehicle routes
  3. Sustainability → computes CO2 KPIs
  4. Security    → encrypts & signs results

Provides a single run() method for the complete MVP demonstration.
"""

import time
from typing import Dict, Any

from config.settings import VEHICLE_CAPACITY
from core_layer.pipeline import solve_decomposed
from core_layer.qubo_sa import neal_available
from core_layer.quantum_optimizer import QuboVRPOptimizer  # LEGADO: so com legacy=True
from data_layer.adapters import instance_from_matrix
from iot_layer.iot_bridge import IoTBridge
from core_layer import emissions
from security_layer.security_bridge import SecurityBridge


class FleetSimulator:
    """
    Orchestrates the complete quantum-ready logistics pipeline.

    Usage:
        sim = FleetSimulator(seed=42)
        results = sim.run()
        sim.print_report(results)
    """

    def __init__(self, seed: int = 42):
        self.seed = seed
        self.iot = IoTBridge(seed=seed)
        self.security = SecurityBridge(seed=seed)

    def _optimize(self, distance_matrix, demands, num_reads, use_dwave, legacy):
        """Otimizacao: pipeline decomposto validado (padrao) ou motor LEGADO."""
        if legacy:
            optimizer = QuboVRPOptimizer(
                distance_matrix=distance_matrix, demands=demands, seed=self.seed,
            )
            res = optimizer.solve(num_reads=num_reads, use_dwave=use_dwave)
            res["solver"] = "LEGACY " + str(res.get("solver", ""))
            return res

        inst = instance_from_matrix(
            distance_matrix, demands, VEHICLE_CAPACITY,
            instance_id="mvp-local-sample", source_label=self.iot.data_source,
        )
        use_neal = neal_available() if use_dwave is None else bool(use_dwave) and neal_available()
        sampler = "neal" if use_neal else "internal"
        sweeps = 1000 if use_neal else 300
        res = solve_decomposed(
            inst, cluster_method="seeded_growth", max_cluster_size=6, sequencer="qubo_sa",
            sampler=sampler, num_reads=num_reads, num_sweeps=sweeps, seed=self.seed,
        )
        if not res.feasible:
            raise RuntimeError(
                "pipeline decomposto sem solucao viavel (nenhum reparo aplicado): "
                + "; ".join(res.violations)
            )
        qs = [c for c in res.clusters if c.sequencer == "qubo_sa"]
        return {
            "routes": res.routes,
            "total_distance": round(res.cost, 2),
            "best_energy": round(sum(c.best_energy for c in qs if c.best_energy is not None), 4),
            "n_vehicles_used": len(res.routes),
            "execution_time_sec": round(res.time_s, 4),
            "n_reads": num_reads,
            "solver": f"Decomposed QUBO + classical SA ({sampler})",
            "bqm_variables": max((c.n_variables for c in qs), default=0),
            "feasible_verified": True,
        }

    def run(self, num_reads: int = 100, use_dwave: bool = None,
            legacy: bool = False) -> Dict[str, Any]:
        """
        Execute the full pipeline and return all results.

        Args:
            num_reads: Number of SA samples for the QUBO solver.
            use_dwave: True/None -> dwave-neal (classical SA) if installed,
                       False -> built-in pure-Python SA.
            legacy: use the LEGACY QUBO engine (unvalidated; reference only).

        Returns:
            Comprehensive results dictionary.
        """
        t_start = time.perf_counter()

        # ---- 1. IoT: generate delivery network ----
        points = self.iot.get_delivery_points()
        distance_matrix = self.iot.compute_distance_matrix()
        demands = self.iot.get_demands()

        # ---- 2. Quantum: optimize routes ----
        solver_result = self._optimize(distance_matrix, demands, num_reads, use_dwave, legacy)

        # ---- 3. Emissions: ESTIMATED fossil CO2 (assumptions declared; not measured) ----
        kpis = emissions.estimate(solver_result["total_distance"], profile="van_diesel")

        # ---- 4. Security: encrypt route plan & sign report ----
        encrypted_routes = self.security.encrypt_route_plan(
            routes=solver_result["routes"],
            metadata={"n_reads": num_reads, "solver": "SA-QUBO"},
        )
        signed_report = self.security.sign_sustainability_report(kpis)

        t_end = time.perf_counter()

        return {
            "pipeline": {
                "total_time_sec": round(t_end - t_start, 4),
                "steps": ["iot_telemetry", "qubo_optimize",
                          "emissions_estimate", "security_sign"],
            },
            "iot": {
                "delivery_points": len(points),
                "depot": points[0],
                "fleet_size": 8,
                "data_source": self.iot.data_source,
            },
            "optimizer": solver_result,
            "emissions": kpis,
            "security": self.security.status(),
            "encrypted_routes": encrypted_routes,
            "signed_report": signed_report,
        }

    # ------------------------------------------------------------------
    # Reporting helpers
    # ------------------------------------------------------------------

    @staticmethod
    def print_report(results: Dict) -> None:
        """Print a human-readable summary to stdout."""
        print("\n" + "=" * 65)
        print("  HUBSTRY QUANTUM-READY SUSTAINABLE LOGISTICS — MVP RESULTS")
        print("=" * 65)

        pipe = results["pipeline"]
        iot = results["iot"]
        print(f"\n  Data Source:       {iot['data_source']}")
        print(f"  Pipeline:           {pipe['total_time_sec']:.4f} seconds")
        print(f"  Steps:             {' → '.join(pipe['steps'])}")

        opt = results["optimizer"]
        print(f"\n  QUBO Solver ({opt.get('solver', 'SA')})")
        if opt.get("bqm_variables", 0) > 0:
            print(f"    BQM variables:    {opt['bqm_variables']}")
        print(f"    Reads:            {opt['n_reads']}")
        print(f"    Best energy:      {opt['best_energy']}")
        print(f"    Vehicles used:    {opt['n_vehicles_used']}")
        print(f"    Total distance:   {opt['total_distance']} km")

        for i, route in enumerate(opt["routes"]):
            stops = " → ".join(f"N{n}" for n in route)
            print(f"    Route {i + 1}: Depot → {stops} → Depot")

        em = results["emissions"]
        co2, fuel = em["co2_fossil_kg_estimated"], em["fuel_l_estimated"]
        print(f"\n  Emissions ({em['kind']}):")
        print(f"    Distance:         {em['distance_km']:.2f} km (Haversine, linha reta)")
        print(f"    Profile:          {em['profile']} / {em['fuel']} "
              f"(consumo = hipotese de cenario)")
        print(f"    Fuel estimated:   {fuel['central']:.2f} L "
              f"[{fuel['low']:.2f} - {fuel['high']:.2f}]")
        print(f"    CO2 fossil est.:  {co2['central']:.2f} kg "
              f"[{co2['low']:.2f} - {co2['high']:.2f}]")
        print("    Escopo: CO2 fossil no veiculo; CH4/N2O nao incluidos; sem linha de base,")
        print("    sem reducao calculada. Fatores/fontes: config/emission_factors.json")

        sec = results["security"]
        print(f"\n  Security Layer:")
        print(f"    PQC Algorithm:    {sec['pqc']['kem_algorithm']} + "
              f"{sec['pqc']['sig_algorithm']}")
        print(f"    Fallback:         {sec['pqc']['fallback_cipher']}")
        print(f"    Encryption ops:  {sec['encrypt_operations']}")
        print(f"    Signature ops:   {sec['sign_operations']}")

        print("\n" + "=" * 65)
