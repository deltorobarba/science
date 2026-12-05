"""Für calibration.ipynb: welche Fehler ein Echo an einem einzelnen Mess-Qubit sieht und welche nicht.

Fünf Qubits in einer Reihe. Qubit 0 ist das Mess-Qubit: Es startet in |+> und koppelt nur über eine bedingte Phase
an Qubit 1. Die Qubits 1 bis 4 tauschen Anregungen aus (fSim-Gatter mit kleinen Tauschwinkeln). Ein Schritt ist die
bedingte Phase, dann die Gatter auf (1,2) und (3,4), dann (2,3). Gemessen wird <X> auf Qubit 0 nach Hinweg und Rückweg
(Echo) und dasselbe mit einem X auf Qubit 4 in der Mitte (OTOC), gemittelt über alle 16 Anfangszustände der Kette.
Zwei Arten fester Fehler: Jeder Tauschwinkel ist um `delta` zu groß (das Inverse eines Gatters hat denselben Fehler
mit umgekehrtem Vorzeichen), oder jedes Gatter hinterlässt Z-Drehungen +z und -z auf seinen beiden Qubits (auf Hin-
und Rückweg mit demselben Vorzeichen). Alles exakt gerechnet, ohne zufällige Fehler.
"""
import cirq
import numpy as np
import pandas as pd

Q = cirq.LineQubit.range(5)
ANGLES = (0.45, 0.35, 0.50)          # Tauschwinkel der Gatter auf (1,2), (3,4), (2,3) in rad
COUPLING = 0.6 * np.pi               # bedingte Phase zwischen Mess-Qubit und Qubit 1


def half(steps, delta=0.0, z=0.0, sign=+1):
    """Hinweg (sign = +1) oder Rückweg (sign = -1) als Schaltkreis, so wie ein Gerät mit diesen Fehlern ihn spielt."""
    ops = []
    for _ in range(steps):
        ops += [(Q[0], Q[1], 0.0, COUPLING, 0.0), (Q[1], Q[2], ANGLES[0] + delta, 0.0, z),
                (Q[3], Q[4], ANGLES[1] + delta, 0.0, -z), (Q[2], Q[3], ANGLES[2] + delta, 0.0, z)]
    circuit = cirq.Circuit()
    for a, b, theta, phi, zz in (ops if sign > 0 else ops[::-1]):
        circuit.append(cirq.FSimGate(sign * theta, sign * phi).on(a, b))
        if zz:
            circuit.append([cirq.rz(zz).on(a), cirq.rz(-zz).on(b)])
    return circuit


def _on(gate, qubit):
    return cirq.Circuit(gate.on(qubit), [cirq.I(q) for q in Q]).unitary(qubit_order=Q)


def values(steps, delta=0.0, z=0.0):
    """Echo und OTOC am Mess-Qubit, gemittelt über die 16 Anfangszustände der Kette."""
    forward, back = (half(steps, delta, z, s).unitary(qubit_order=Q) for s in (+1, -1))
    x0, butterfly = _on(cirq.X, Q[0]), _on(cirq.X, Q[4])
    start = np.zeros((32, 16), complex)
    for i in range(16):
        start[i, i] = start[16 + i, i] = 1 / np.sqrt(2)          # Mess-Qubit in |+>, Kette in der Bitfolge i
    out = []
    for total in (back @ forward, back @ butterfly @ forward):
        end = total @ start
        out.append(float(np.mean(np.real(np.sum(end.conj() * (x0 @ end), axis=0)))))
    return out[0], out[1]


def scan(steps=range(1, 7), delta=0.030, z=0.08):
    """Echo und OTOC je Tiefe: ideal, mit Winkelfehler, mit Z-Phasen."""
    rows = []
    for s in steps:
        e0, o0 = values(s)
        ed, od = values(s, delta=delta)
        ez, oz = values(s, z=z)
        ideal = e0 - o0 if e0 - o0 > 1e-9 else np.nan             # nach einem Schritt ist die Störung noch nicht da
        rows.append({"Schritte": s, "Echo ideal": e0, "OTOC ideal": o0, "Echo, Winkel": ed, "OTOC, Winkel": od,
                     "Echo, Z-Phasen": ez, "OTOC, Z-Phasen": oz,
                     "Kontrast, Winkel (Anteil)": (ed - od) / ideal, "Kontrast, Z-Phasen (Anteil)": (ez - oz) / ideal})
    return pd.DataFrame(rows).set_index("Schritte")


def sensitivity(steps=4, deltas=np.linspace(-0.05, 0.05, 21), zs=np.linspace(0.0, 0.12, 13)):
    """Echo und Anteil am idealen Kontrast gegen die Größe des Fehlers, für beide Arten."""
    e0, o0 = values(steps)
    by_delta = np.array([values(steps, delta=d) for d in deltas])
    by_z = np.array([values(steps, z=z) for z in zs])
    return {"steps": steps, "deltas": deltas, "zs": zs, "echo_delta": by_delta[:, 0], "echo_z": by_z[:, 0],
            "share_delta": (by_delta[:, 0] - by_delta[:, 1]) / (e0 - o0), "share_z": (by_z[:, 0] - by_z[:, 1]) / (e0 - o0)}
