"""Für calibration.ipynb: ein fSim-Gatter mit kleinen Schaltkreisen vermessen.

Drei Messungen, alle über einen `cirq.Sampler` (hier der Prüfstand aus `bench.py`, auf einem Prozessor sein
Sampler): das Echo aus Gatter und Inversem (`echo`), die Vermessung mit acht Schaltkreisen (`tomography`: Tauschwinkel
theta, Phasenwinkel phi und die Z-Drehung auf jedem der beiden Qubits) und die Wiederholung desselben Gatters
(`floquet`: der Tauschwinkel aus der Frequenz, mit der eine Anregung zwischen den Qubits pendelt). Fehlerbalken stammen
aus dem Schussrauschen (Bootstrap über die gezählten Bitfolgen bzw. Kovarianz des Fits).
"""
import cirq
import numpy as np
from scipy.optimize import curve_fit


def inverse(gate):
    """Das Inverse eines fSim-Gatters ist wieder ein fSim-Gatter, mit umgekehrten Winkeln."""
    return cirq.FSimGate(-gate.theta, -gate.phi)


# ---- Echo ---------------------------------------------------------------------------------------------------------
def echo_circuit(pair, gate, n):
    """Qubit a in |+>, dann n-mal Gatter und Inverses, am Ende <X> auf a. Ohne Fehler kommt genau 1 heraus."""
    a, b = pair
    circuit = cirq.Circuit(cirq.H(a))
    for _ in range(n):
        circuit.append([cirq.Moment(gate.on(a, b)), cirq.Moment(inverse(gate).on(a, b))])
    circuit.append([cirq.Moment(cirq.H(a)), cirq.Moment(cirq.measure(a, key="m"))])
    return circuit


def echo(sampler, pair, gate, depths, shots=2000):
    """<X> nach n Paaren aus Gatter und Inversem, mit Standardfehler aus dem Schussrauschen."""
    results = sampler.run_batch([echo_circuit(pair, gate, n) for n in depths], repetitions=shots)
    x = np.array([1 - 2 * r[0].measurements["m"].mean() for r in results])
    return x, np.sqrt(np.maximum(1 - x ** 2, 1 / shots) / shots)


# ---- Vermessung mit acht Schaltkreisen ----------------------------------------------------------------------------
def tomography_circuits(pair, gate, together_with=()):
    """Eines der Qubits in |+>, das andere in 0 oder 1; nach dem Gatter beide entlang X und entlang Y messen.

    `together_with`: Operationen, die im selben Moment wie das Gatter laufen (Gatter auf Nachbarpaaren).
    """
    a, b = pair
    circuits = []
    for plus, other in ((a, b), (b, a)):
        for bit in (0, 1):
            for basis in "XY":
                circuit = cirq.Circuit(cirq.Moment([cirq.H(plus)] + ([cirq.X(other)] if bit else [])),
                                       cirq.Moment([gate.on(a, b), *together_with]))
                if basis == "Y":
                    circuit.append(cirq.Moment(cirq.S(a) ** -1, cirq.S(b) ** -1))
                circuit.append([cirq.Moment(cirq.H(a), cirq.H(b)), cirq.Moment(cirq.measure(a, b, key="m"))])
                circuits.append(circuit)
    return circuits


def _estimate(counts):
    """Aus den Zählungen der acht Schaltkreise (je vier Bitfolgen 00, 01, 10, 11) die vier Zahlen des Gatters."""
    p = counts / counts.sum(axis=1, keepdims=True)
    on_a = p[:, 0] + p[:, 1] - p[:, 2] - p[:, 3]              # <X> oder <Y> auf Qubit a
    on_b = p[:, 0] - p[:, 1] + p[:, 2] - p[:, 3]
    xa, ya, xb, yb = on_a[0::2], on_a[1::2], on_b[0::2], on_b[1::2]
    # A: Kohärenz, die auf dem Qubit in |+> geblieben ist; B: Kohärenz, die auf das andere gewandert ist
    A1, B1 = xa[0] + 1j * ya[0], xb[0] + 1j * yb[0]           # a in |+>, b in 0
    A2, B2 = xa[1] + 1j * ya[1], xb[1] + 1j * yb[1]           # a in |+>, b in 1
    A3, B3 = xb[2] + 1j * yb[2], xa[2] + 1j * ya[2]           # b in |+>, a in 0
    A4, B4 = xb[3] + 1j * yb[3], xa[3] + 1j * ya[3]           # b in |+>, a in 1
    z0 = np.angle(A1 + 1j * B3)                               # beide Terme tragen die Phase z0
    z1 = np.angle(A3 + 1j * B1)
    phi = np.angle((A1 + 1j * B3) * np.conj(A2 - 1j * B4) + (A3 + 1j * B1) * np.conj(A4 - 1j * B2))
    theta = np.arctan2(np.mean(np.abs([B1, B2, B3, B4])), np.mean(np.abs([A1, A2, A3, A4])))
    return np.array([theta, phi, z0, z1])


def tomography(sampler, pair, gate, shots=2000, together_with=(), seed=0, replicas=300):
    """Vermisst das Gatter: theta, phi, z0, z1 (rad) mit Standardfehlern aus dem Schussrauschen."""
    results = sampler.run_batch(tomography_circuits(pair, gate, together_with), repetitions=shots)
    counts = np.array([np.bincount(r[0].measurements["m"] @ [2, 1], minlength=4) for r in results])
    values = _estimate(counts)
    rng = np.random.default_rng(seed)
    boot = np.array([_estimate(np.array([rng.multinomial(shots, c / shots) for c in counts])) for _ in range(replicas)])
    spread = np.angle(np.exp(1j * (boot - values)))           # Winkel: Abstand über den Kreis messen
    names = ["theta", "phi", "z0", "z1"]
    return dict(zip(names, values)) | {f"{n}_err": e for n, e in zip(names, spread.std(axis=0))}


# ---- Wiederholung (Floquet) ---------------------------------------------------------------------------------------
def floquet_circuit(pair, gate, n):
    """Eine Anregung auf Qubit a, dann n-mal dasselbe Gatter, beide Qubits messen."""
    a, b = pair
    circuit = cirq.Circuit(cirq.X(a))
    circuit.append([cirq.Moment(gate.on(a, b)) for _ in range(n)])
    circuit.append(cirq.Moment(cirq.measure(a, b, key="m")))
    return circuit


def _oscillation(n, omega, decay, offset, amplitude):
    """Anteil der Anregung auf Qubit b nach n Gattern: pendelt mit sin²(n omega), gedämpft durch zufällige Fehler."""
    return 0.25 * (1 - decay ** n) + decay ** n * (offset + amplitude * np.sin(n * omega) ** 2)


def floquet(sampler, pair, gate, depths, shots=2000, start=None):
    """Tauschwinkel aus der Pendelfrequenz. `start`: grober Wert (aus `tomography`), legt den richtigen Ast fest."""
    depths = np.asarray(depths)
    results = sampler.run_batch([floquet_circuit(pair, gate, int(n)) for n in depths], repetitions=shots)
    moved = np.array([np.mean(r[0].measurements["m"] @ [2, 1] == 1) for r in results])     # Bitfolge 01
    start = gate.theta if start is None else start
    sigma = np.sqrt(np.maximum(moved * (1 - moved), 1 / shots) / shots)
    best, cov = curve_fit(_oscillation, depths, moved, p0=[start, 0.99, 0.0, 1.0], sigma=sigma, absolute_sigma=True,
                          bounds=([start - 0.08, 0.8, -0.1, 0.5], [start + 0.08, 1.0, 0.1, 1.1]))
    fine = np.linspace(0, depths.max(), 40 * int(depths.max()) + 1)
    return {"theta": best[0], "theta_err": float(np.sqrt(cov[0, 0])), "depths": depths, "moved": moved,
            "fit": _oscillation(depths, *best), "fine": fine, "fit_fine": _oscillation(fine, *best)}


def table(measured, gate, hidden=None):
    """Messwerte neben dem Ziel und, zum Nachsehen, neben dem, was der Prüfstand wirklich spielt."""
    import pandas as pd
    target = {"theta": gate.theta, "phi": gate.phi, "z0": 0.0, "z1": 0.0}
    names = {"theta": "Tauschwinkel θ (rad)", "phi": "Phasenwinkel φ (rad)", "z0": "Z-Phase Qubit a (rad)",
             "z1": "Z-Phase Qubit b (rad)"}
    rows = {}
    for key, name in names.items():
        rows[name] = {"Ziel": f"{target[key]:.4f}", "gemessen": f"{measured[key]:.4f} ± {measured[key + '_err']:.4f}"}
        if hidden is not None:
            rows[name]["versteckt (nachgesehen)"] = f"{hidden[key]:.4f}"
    return pd.DataFrame(rows).T


def echo_table(depths, curves):
    """<X> je Tiefe für mehrere Messreihen (Ausgabe von `echo`), als Tabelle."""
    import pandas as pd
    table = pd.DataFrame({name: np.round(values, 3) for name, (values, _) in curves.items()}, index=list(depths)).T
    table.columns.name = "Paare n"
    return table
