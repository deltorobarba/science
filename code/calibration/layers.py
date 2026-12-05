"""Für calibration.ipynb: dasselbe Gatter allein und im Verbund mit einem Gatter auf dem Nachbarpaar.

`calibrate` wiederholt die Schritte 2 bis 4 des Notebooks für ein Paar (acht Schaltkreise, Z-Phasen eintragen,
Tauschwinkel aus der Wiederholung). `phases` vermisst die übrige Z-Phase einmal allein und einmal, während das
Nachbarpaar sein Gatter im selben Moment spielt. `matrix` misst den XEB-Fehler in allen vier Fällen: Korrektur allein
oder im Verbund gemessen, Gatter allein oder im Verbund gespielt.
"""
import numpy as np
import pandas as pd

import crossentropy
import gatefit


def calibrate(stand, pair, gate, shots=2000, depths=np.arange(1, 41)):
    """Z-Phasen aus acht Schaltkreisen, Tauschwinkel aus der Wiederholung; beides in die Tabelle der Korrekturen."""
    m = gatefit.tomography(stand, pair, gate, shots=shots)
    old = stand.calibration[tuple(pair)]
    stand.store(pair, z=(old["z"][0] + m["z0"], old["z"][1] + m["z1"]))
    f = gatefit.floquet(stand, pair, gate, depths, shots=shots, start=m["theta"])
    stand.store(pair, theta=old["theta"] * f["theta"] / gate.theta)
    return m, f


def phases(stand, pair, neighbour, gate, shots=8000):
    """Übrige Z-Phase beider Qubits: Gatter allein, und während das Nachbarpaar gleichzeitig spielt."""
    alone = gatefit.tomography(stand, pair, gate, shots=shots)
    together = gatefit.tomography(stand, pair, gate, shots=shots, together_with=[gate.on(*neighbour)])
    hidden = stand.truth(pair, together_with=[tuple(neighbour)])
    base = stand.truth(pair)
    rows = {}
    for i, q in enumerate(pair):
        rows[f"Z-Phase auf Qubit {q.x} (rad)"] = {
            "allein": f"{alone[f'z{i}']:+.3f} ± {alone[f'z{i}_err']:.3f}",
            "im Verbund": f"{together[f'z{i}']:+.3f} ± {together[f'z{i}_err']:.3f}",
            "Unterschied": f"{together[f'z{i}'] - alone[f'z{i}']:+.3f}",
            "versteckt (nachgesehen)": f"{hidden[f'z{i}'] - base[f'z{i}']:+.3f}"}
    return pd.DataFrame(rows).T, alone, together


def matrix(stand, pair, neighbour, gate, depths, shots=8000, n_circuits=60):
    """XEB-Fehler je Zyklus des Paars in vier Fällen. Am Ende gilt die im Verbund gemessene Korrektur.

    Ein fester Phasenfehler wirkt in jedem Zufallsschaltkreis anders: Erst viele Schaltkreise mitteln das aus."""
    pair, neighbour = tuple(pair), tuple(neighbour)
    cells, results = {}, {}
    for measured in ("allein gemessen", "im Verbund gemessen"):
        if measured == "im Verbund gemessen":                 # beide Paare im Verbund nachmessen und eintragen
            for p, other in ((pair, neighbour), (neighbour, pair)):
                m = gatefit.tomography(stand, p, gate, shots=shots, together_with=[gate.on(*other)])
                old = stand.calibration[p]["z"]
                stand.store(p, z=(old[0] + m["z0"], old[1] + m["z1"]))
        for played, pairs in (("Gatter allein", [pair]), ("Gatter im Verbund", [pair, neighbour])):
            r = crossentropy.measure(stand, pairs, gate, depths, n_circuits=n_circuits)
            results[(measured, played)] = r
            cells.setdefault(f"Korrektur {measured}", {})[played] = f"{100 * r['pauli'][pair]:.2f} ± {100 * r['pauli_err'][pair]:.2f}"
    return pd.DataFrame(cells).T, results
