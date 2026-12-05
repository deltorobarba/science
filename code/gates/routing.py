"""Notebook gates: Routing auf einer Linie.

Auf einer Kette kann ein Zwei-Qubit-Gatter nur Nachbarn verbinden. Sollen alle Paare einmal wechselwirken, müssen die
Zustände wandern. Ein Swap-Netzwerk tut das planmäßig: In n Lagen tauschen abwechselnd die geraden und die ungeraden
Nachbarpaare; danach war jedes Paar genau einmal benachbart, und die Reihenfolge ist umgekehrt. Verglichen wird mit
dem automatischen Routing des Qiskit-Transpilers (Sabre). Schritt 4 des Notebooks.
"""
import cirq
import numpy as np
import pandas as pd


def swap_network(n):
    """Rückgabe: (lagen, ordnungen). lagen[l] = Liste von (Platz, Qubit a, Qubit b): In Lage l treffen sich die
    Qubits a und b auf den Plätzen Platz und Platz + 1 und tauschen. ordnungen[l] = wer vor Lage l auf welchem Platz
    sitzt (ordnungen[n] = Endzustand)."""
    ordnung = list(range(n))
    lagen, ordnungen = [], [list(ordnung)]
    for lage in range(n):
        treffen = []
        for platz in range(lage % 2, n - 1, 2):
            treffen.append((platz, ordnung[platz], ordnung[platz + 1]))
            ordnung[platz], ordnung[platz + 1] = ordnung[platz + 1], ordnung[platz]
        lagen.append(treffen)
        ordnungen.append(list(ordnung))
    return lagen, ordnungen


def check_network(n):
    """Jedes Paar genau einmal? Rückgabe: (Zahl der Treffen, Zahl der verschiedenen Paare, Endordnung umgekehrt?)."""
    lagen, ordnungen = swap_network(n)
    paare = [tuple(sorted((a, b))) for lage in lagen for _, a, b in lage]
    return len(paare), len(set(paare)), ordnungen[-1] == list(range(n))[::-1]


def _rzz(theta):
    return np.diag(np.exp(-0.5j * theta * np.array([1, -1, -1, 1])))


def angles(n, seed=0):
    """Ein eigener Winkel je Paar (a, b), damit die Prüfung jede Verwechslung bemerkt."""
    rng = np.random.default_rng(seed)
    return {(a, b): float(rng.uniform(0.1, 1.0)) for a in range(n) for b in range(a + 1, n)}


def network_circuit(n, winkel):
    """Das Swap-Netzwerk als Schaltkreis: Jedes Treffen ist ein einziges Zwei-Qubit-Gatter, Wechselwirkung und Tausch
    zusammen (SWAP mal RZZ)."""
    q = cirq.LineQubit.range(n)
    lagen, _ = swap_network(n)
    swap = cirq.unitary(cirq.SWAP)
    kreis = cirq.Circuit()
    for lage in lagen:
        kreis.append(cirq.Moment(cirq.MatrixGate(swap @ _rzz(winkel[tuple(sorted((a, b)))]), name="ZZ·SWAP")
                                 .on(q[platz], q[platz + 1]) for platz, a, b in lage))
    return kreis


def verify(n=6, seed=0):
    """Vergleicht das Netzwerk mit der direkten Rechnung: alle Paare wechselwirken, danach wird die Reihenfolge
    umgekehrt. Rückgabe: Unterschied der beiden Matrizen (null = gleich bis auf eine globale Phase)."""
    q = cirq.LineQubit.range(n)
    winkel = angles(n, seed)
    direkt = cirq.Circuit(cirq.ZZPowGate(exponent=t / np.pi, global_shift=-0.5).on(q[a], q[b])
                          for (a, b), t in winkel.items())
    direkt.append(cirq.QubitPermutationGate(list(range(n))[::-1]).on(*q))
    u, v = direkt.unitary(qubit_order=q), network_circuit(n, winkel).unitary(qubit_order=q)
    return float(abs(1 - abs(np.trace(u.conj().T @ v)) / 2 ** n))


def network_cost(n):
    """Kosten des Netzwerks in CZ: Jedes Treffen (SWAP mal RZZ) braucht drei CZ. Rückgabe: (Zahl der CZ, Tiefe in
    CZ-Lagen)."""
    return 3 * n * (n - 1) // 2, 3 * n


def sabre_cost(n, seeds=5, theta=0.3):
    """Kosten desselben Auftrags mit dem Transpiler: Der Schaltkreis nennt nur die Paare (je ein RZZ), das Routing
    auf die Linie sucht Sabre. Rückgabe: Liste von (Zahl der CZ, Tiefe in CZ-Lagen) je Startwert."""
    from qiskit import QuantumCircuit, transpile
    from qiskit.transpiler import CouplingMap
    kreis = QuantumCircuit(n)
    for a in range(n):
        for b in range(a + 1, n):
            kreis.rzz(theta, a, b)
    kosten = []
    for seed in range(seeds):
        t = transpile(kreis, coupling_map=CouplingMap.from_line(n), basis_gates=["cz", "rz", "sx", "x"],
                      optimization_level=3, seed_transpiler=seed)
        kosten.append((t.count_ops().get("cz", 0), t.depth(lambda inst: inst.operation.num_qubits == 2)))
    return kosten


def compare(groessen=range(3, 11), seeds=5):
    """Tabelle je Kettenlänge n: CZ und Tiefe des Swap-Netzwerks und des Transpilers (bester und mittlerer
    Startwert)."""
    zeilen = []
    for n in groessen:
        cz, tiefe = network_cost(n)
        sabre = np.array(sabre_cost(n, seeds))
        zeilen.append({"n": n, "Paare": n * (n - 1) // 2, "Netzwerk: CZ": cz, "Netzwerk: Tiefe": tiefe,
                       "Transpiler: CZ (bester)": int(sabre[:, 0].min()),
                       "Transpiler: CZ (Median)": float(np.median(sabre[:, 0])),
                       "Transpiler: Tiefe (bester)": int(sabre[:, 1].min()),
                       "Transpiler: Tiefe (Median)": float(np.median(sabre[:, 1]))})
    return pd.DataFrame(zeilen).set_index("n")
