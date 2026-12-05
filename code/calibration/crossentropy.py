"""Für calibration.ipynb: Cross-Entropy Benchmarking (XEB) eines Zwei-Qubit-Gatters mit den Werkzeugen von Cirq.

Ablauf wie auf einem Prozessor: `generate_library_of_2q_circuits` baut Zufallsschaltkreise (Lagen aus zufälligen
Ein-Qubit-Gattern und dem Gatter), `sample_2q_xeb_circuits` lässt sie in mehreren Tiefen laufen (auf mehreren Paaren
gleichzeitig, wenn man mehrere nennt), `benchmark_2q_xeb_fidelities` vergleicht die gemessenen Häufigkeiten mit den
berechneten. Die Fidelity fällt mit der Tiefe wie a * p^m; daraus folgt der Pauli-Fehler je Zyklus. Drei Zahlen:
gegen das Zielgatter (`pauli`), nach Anpassen der Gatterwinkel an die Daten (`refit`) und aus der Reinheit des
Zustands allein (`pauli_purity`, „speckle purity“: nur der zufällige Anteil des Fehlers senkt die Reinheit).
"""
import cirq
import numpy as np
import pandas as pd
from cirq.experiments import random_quantum_circuit_generation as rqcg
from cirq.experiments import xeb_fitting, xeb_sampling
from scipy.optimize import curve_fit


def pauli_error(decay):
    """Pauli-Fehler je Zyklus aus der Zerfallskonstante p zweier Qubits: (1 - p) * 15/16."""
    return (1 - decay) * 15 / 16


def measure(sampler, pairs, gate, depths, n_circuits=20, shots=4000, seed=3):
    """XEB des Gatters auf einem Paar oder auf mehreren Paaren gleichzeitig (jedes Paar mit eigenen Schaltkreisen)."""
    pairs = [tuple(p) for p in pairs]
    circuits = rqcg.generate_library_of_2q_circuits(n_circuits, gate, max_cycle_depth=max(depths), random_state=seed)
    combos = rqcg.get_random_combinations_for_pairs(n_circuits, n_circuits, [pairs], random_state=seed + 1)
    sampled = xeb_sampling.sample_2q_xeb_circuits(sampler, circuits, depths, repetitions=shots, progress_bar=None,
                                                  combinations_by_layer=combos, shuffle=np.random.RandomState(seed + 2))
    fidelities = xeb_fitting.benchmark_2q_xeb_fidelities(sampled, circuits, depths)
    out = {"circuits": circuits, "sampled": sampled, "depths": np.asarray(depths), "shots": shots, "gate": gate,
           "pairs": pairs, "fidelity": {}, "purity": {}, "pauli": {}, "pauli_err": {}, "pauli_purity": {},
           "pauli_purity_err": {}, "amplitude": {}, "decay": {}}
    for pair in pairs:
        f = fidelities[fidelities["pair"] == pair].sort_values("cycle_depth")
        out["fidelity"][pair] = f["fidelity"].values
        (a, p), cov = curve_fit(lambda m, a, p: a * p ** m, out["depths"], f["fidelity"].values, p0=[1.0, 0.99],
                                bounds=([0.0, 0.0], [1.5, 1.0]))          # Fehler aus der Streuung um die Kurve
        out["pauli"][pair], out["pauli_err"][pair] = pauli_error(p), float(np.sqrt(cov[1, 1])) * 15 / 16
        out["amplitude"][pair], out["decay"][pair] = a, p
        # Reinheit: Streuung der vier Häufigkeiten gegen die eines reinen Zufallszustands, ohne den Anteil der Schüsse
        s = sampled[sampled["pair"] == pair]
        purity = s.groupby("cycle_depth")["sampled_probs"].apply(
            lambda col: np.mean([(np.var(q) - np.mean(q * (1 - q)) / shots) * 16 * 5 / 3 for q in col]))
        out["purity"][pair] = purity.reindex(depths).values
        deep = out["depths"] >= min(4, out["depths"].max() / 2)      # flache Schaltkreise sind noch nicht zufällig genug
        line, cov = np.polyfit(out["depths"][deep], 0.5 * np.log(np.maximum(out["purity"][pair][deep], 1e-4)), 1, cov=True)
        out["pauli_purity"][pair] = pauli_error(np.exp(line[0]))
        out["pauli_purity_err"][pair] = float(np.sqrt(cov[0, 0])) * 15 / 16
    return out


def refit(result, pair):
    """Passt die fünf Zahlen des Gatters an die XEB-Daten an (Nelder-Mead über die Fidelity aller Schaltkreise).

    Cirq schreibt das Gatter als PhasedFSimGate(theta, zeta, chi, gamma, phi). Eine Z-Drehung z0, z1 nach dem Gatter
    entspricht gamma = -(z0 + z1)/2, zeta = (z0 - z1)/2 und chi = -zeta.
    """
    pair, gate = tuple(pair), result["gate"]
    options = xeb_fitting.XEBPhasedFSimCharacterizationOptions(
        characterize_theta=True, characterize_zeta=True, characterize_chi=True, characterize_gamma=True,
        characterize_phi=True, theta_default=gate.theta, zeta_default=0.0, chi_default=0.0, gamma_default=0.0,
        phi_default=gate.phi)
    parameterized = [xeb_fitting.parameterize_circuit(c, options) for c in result["circuits"]]
    sampled = result["sampled"][result["sampled"]["pair"] == pair]
    fitted = xeb_fitting.characterize_phased_fsim_parameters_with_xeb_by_pair(
        sampled, parameterized, list(result["depths"]), options, xatol=1e-3, fatol=1e-4)
    v = {str(k): float(x) for k, x in fitted.final_params[pair].items()}
    f = fitted.fidelities_df[fitted.fidelities_df["pair"] == pair].sort_values("cycle_depth")
    (a, p), _ = curve_fit(lambda m, a, p: a * p ** m, result["depths"], f["fidelity"].values, p0=[1.0, 0.99],
                          bounds=([0.0, 0.0], [1.5, 1.0]))
    return {"theta": v["theta"], "phi": v["phi"], "z0": v["zeta"] - v["gamma"], "z1": -v["gamma"] - v["zeta"],
            "zeta": v["zeta"], "chi": v["chi"], "gamma": v["gamma"], "pauli": pauli_error(p),
            "gate": cirq.PhasedFSimGate(**v),
            "fidelity": f["fidelity"].values}


def summary(results, refits=None):
    """Tabelle: je Stufe die drei Zahlen in Prozent je Zyklus (erstes Paar jeder Messung)."""
    rows = {}
    for name, r in results.items():
        pair = r["pairs"][0]
        rows[name] = {"gegen das Ziel (%)": f"{100 * r['pauli'][pair]:.2f} ± {100 * r['pauli_err'][pair]:.2f}",
                      "nach Anpassen der Winkel (%)": f"{100 * refits[name]['pauli']:.2f}" if refits and name in refits else "–",
                      "aus der Reinheit (%)": f"{100 * r['pauli_purity'][pair]:.2f} ± {100 * r['pauli_purity_err'][pair]:.2f}"}
    return pd.DataFrame(rows).T


def angles(fitted, hidden):
    """Die angepassten Winkel neben dem, was der Prüfstand spielt (zum Nachsehen), in rad."""
    names = {"theta": "Tauschwinkel θ", "phi": "Phasenwinkel φ", "z0": "Z-Phase Qubit a", "z1": "Z-Phase Qubit b"}
    wrap = lambda x: float(np.angle(np.exp(1j * x)))
    return pd.DataFrame({name: {"aus den XEB-Daten angepasst": round(wrap(fitted[key]), 4),
                                "versteckt (nachgesehen)": round(hidden[key], 4)} for key, name in names.items()}).T
