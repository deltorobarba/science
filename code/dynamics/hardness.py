"""Notebook dynamics: Warum ist die Simulation klassisch schwer, und wann ist sie leicht?

Drei Sichten: (1) Speicher: Ein Zustand aus n Qubits hat 2^n Amplituden. (2) Verschränkung: Schneidet man die Kette
in der Mitte durch, sagt die Verschränkungsentropie, wie viele Zahlen eine geschickte Darstellung (Matrixprodukt-
zustand) mindestens braucht; sie wächst mit der Zeit. (3) Die Ausnahme: Schaltkreise, die nur aus Clifford-Gattern
bestehen (H, S, CNOT), lassen sich mit einer Tabelle aus etwa 4 n^2 Bits verfolgen, egal wie verschränkt der Zustand
ist. Schritt 9 des Notebooks.
"""
import time

import numpy as np
import pandas as pd

import scrambling
import spins


def _lesbar(byte):
    gesamt = byte
    for einheit in ("Byte", "KB", "MB", "GB", "TB", "PB", "EB"):
        if byte < 1024:
            return f"{byte:.0f} {einheit}"
        byte /= 1024
    return f"10^{np.log10(float(gesamt)):.0f} Byte"


def memory(groessen=(10, 20, 30, 40, 50, 100)):
    """Speicher für einen Zustand aus n Qubits (16 Byte je Amplitude) und für die Tabelle eines Clifford-Zustands
    (2n Zeilen mit je 2n + 1 Bits)."""
    zeilen = [{"Qubits": n, "Amplituden": f"{2 ** n:.1e}", "Zustandsvektor": _lesbar(16 * 2 ** n),
               "Clifford-Tabelle": _lesbar(2 * n * (2 * n + 1) / 8)} for n in groessen]
    return pd.DataFrame(zeilen).set_index("Qubits")


def entanglement(n, times, alpha=None, weight=1e-6):
    """Kette im Zustand 0101..., dann exakte Entwicklung. Für jede Zeit: Verschränkungsentropie zwischen linker und
    rechter Hälfte (in Bits) und die Zahl der Schmidt-Koeffizienten, die man behalten muss, um den Zustand bis auf
    `weight` zu treffen (die nötige Bond-Dimension eines Matrixproduktzustands). Rückgabe: Tabelle je Zeit."""
    ev = spins.Evolution(spins.hamiltonian(n, alpha))
    psi0 = scrambling.neel(n)
    links = 2 ** (n // 2)
    zeilen = []
    for t in times:
        s = np.linalg.svd(ev.state(psi0, t).reshape(links, -1), compute_uv=False) ** 2
        s = s[s > 1e-16]
        behalten = int(np.searchsorted(np.cumsum(s), 1 - weight) + 1)
        zeilen.append({"Zeit": t, "Entropie (Bits)": float(-(s * np.log2(s)).sum()), "Bond-Dimension": behalten})
    return pd.DataFrame(zeilen).set_index("Zeit")


def clifford_circuit(n, depth, seed=0):
    """Zufälliger Clifford-Schaltkreis: je Lage auf jedem Qubit H, S oder nichts, dann CNOT zwischen Nachbarn
    (abwechselnd gerade und ungerade Paare). Am Ende werden alle Qubits gemessen."""
    from qiskit import QuantumCircuit
    rng = np.random.default_rng(seed)
    kreis = QuantumCircuit(n)
    for lage in range(depth):
        for q, wahl in enumerate(rng.integers(0, 3, n)):
            if wahl == 0:
                kreis.h(q)
            elif wahl == 1:
                kreis.s(q)
        for q in range(lage % 2, n - 1, 2):
            kreis.cx(q, q + 1)
    kreis.measure_all()
    return kreis


def timing(methode, groessen, depth=20, shots=100, seed=0):
    """Rechenzeit (s) des Simulators für zufällige Clifford-Schaltkreise. methode "statevector": alle 2^n Amplituden;
    "stabilizer": die Clifford-Tabelle. Rückgabe: Dict {n: Sekunden}."""
    from qiskit_aer import AerSimulator
    simulator = AerSimulator(method=methode)
    zeiten = {}
    for n in groessen:
        kreis = clifford_circuit(n, depth, seed)
        start = time.perf_counter()
        simulator.run(kreis, shots=shots, seed_simulator=seed).result().get_counts()
        zeiten[n] = time.perf_counter() - start
    return zeiten


def same_statistics(n=10, depth=20, shots=20000, seed=0):
    """Geben beide Simulatoren dasselbe? Verglichen wird je Qubit der Anteil der 1. Rückgabe: (größter Unterschied
    zwischen den Methoden, statistischer Fehler eines solchen Unterschieds bei `shots` Schüssen)."""
    from qiskit_aer import AerSimulator
    kreis = clifford_circuit(n, depth, seed)
    anteile = []
    for k, methode in enumerate(("statevector", "stabilizer")):
        zaehlung = AerSimulator(method=methode).run(kreis, shots=shots, seed_simulator=seed + k).result().get_counts()
        einsen = np.zeros(n)
        for bits, anzahl in zaehlung.items():
            einsen += anzahl * np.array([int(b) for b in bits])
        anteile.append(einsen / shots)
    return float(abs(anteile[0] - anteile[1]).max()), float(np.sqrt(2 * 0.25 / shots))
