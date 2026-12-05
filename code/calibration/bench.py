"""Für calibration.ipynb: ein Prüfstand, der einen Prozessor mit verstellten Zwei-Qubit-Gattern nachstellt.

Der Prüfstand ist ein `cirq.Sampler`. Jedes fSim-Gatter eines Schaltkreises ersetzt er durch das, was ein Gerät
wirklich spielen würde: Tauschwinkel und Phasenwinkel um einen festen Bruchteil falsch, danach auf jedem der beiden
Qubits eine ungewollte Z-Drehung, dazu ein zufälliger Fehler (depolarisierend). Laufen zwei Gatter auf benachbarten
Paaren im selben Moment, bekommen die beiden Qubits an der Grenze eine weitere Z-Drehung (Übersprechen). Vor der
Messung kippt jedes Bit mit kleiner Wahrscheinlichkeit.

Alle Fehler sind erfunden und über einen Seed festgelegt: Es sind keine Daten eines Prozessors. `calibration` ist
die Tabelle der Korrekturen, die die Steuerung gespeichert hat; kalibrieren heißt, gemessene Werte dort
einzutragen. `truth()` zeigt die versteckten Werte zum Vergleich; ein Labor hat diese Funktion nicht.
"""
from dataclasses import dataclass

import cirq
import numpy as np


@dataclass
class Hidden:
    """Was das Gerät an einem Paar falsch macht."""
    eps_theta: float           # relativer Fehler des Tauschwinkels: gespielt wird theta * (1 + eps_theta)
    eps_phi: float             # relativer Fehler des Phasenwinkels
    z: tuple                   # ungewollte Z-Drehung nach dem Gatter auf den beiden Qubits, in rad


class Bench(cirq.Sampler):
    """Eine Kette aus Qubits mit verstellten fSim-Gattern zwischen Nachbarn."""

    def __init__(self, n_qubits=5, seed=7, gate_error=0.004, readout_error=0.01, crosstalk=0.25):
        self.qubits = cirq.LineQubit.range(n_qubits)
        self.gate_error = gate_error                 # mittlerer Fehler r des zufälligen Anteils je Zwei-Qubit-Gatter
        self.readout_error = readout_error           # Wahrscheinlichkeit, ein Bit falsch zu lesen
        rng = np.random.default_rng(seed)
        self._hidden, self.calibration = {}, {}
        for a, b in zip(self.qubits[:-1], self.qubits[1:]):
            vorzeichen = rng.choice([-1, 1], size=4)
            self._hidden[(a, b)] = Hidden(eps_theta=vorzeichen[0] * rng.uniform(0.010, 0.020),
                                          eps_phi=vorzeichen[1] * rng.uniform(0.010, 0.025),
                                          z=(vorzeichen[2] * rng.uniform(0.5, 1.3), vorzeichen[3] * rng.uniform(0.3, 0.9)))
            self.calibration[(a, b)] = {"theta": 1.0, "phi": 1.0, "z": (0.0, 0.0)}
        self._crosstalk = {q: crosstalk * rng.uniform(0.7, 1.3) for q in self.qubits}   # Z-Drehung an einer Grenze, rad
        self._sim = cirq.DensityMatrixSimulator(seed=seed)

    # ---- was das Gerät spielt -------------------------------------------------------------------------------------
    def _pair(self, op):
        a, b = sorted(op.qubits)
        return (a, b)

    def _neighbours(self, q, other_pairs):
        """Zahl der Paare aus `other_pairs`, die direkt neben Qubit q liegen (jedes verschiebt seine Phase)."""
        return sum(1 for pair in other_pairs if q not in pair and min(abs(q.x - p.x) for p in pair) == 1)

    def played(self, circuit, noise=True):
        """Der Schaltkreis, den das Gerät wirklich spielt (mit den gespeicherten Korrekturen)."""
        out = cirq.Circuit()
        for moment in circuit:
            gates, phases, flips, errors = [], [], [], []
            fsim = [op for op in moment if isinstance(op.gate, cirq.FSimGate)]
            for op in moment:
                if op in fsim:
                    pair = self._pair(op)
                    h, c = self._hidden[pair], self.calibration[pair]
                    others = [self._pair(o) for o in fsim if o is not op]    # Gatter im selben Moment
                    theta = op.gate.theta * (1 + h.eps_theta) / c["theta"]
                    phi = op.gate.phi * (1 + h.eps_phi) / c["phi"]
                    gates.append(cirq.FSimGate(theta, phi).on(*op.qubits))
                    for q, z, z_cal in zip(pair, h.z, c["z"]):
                        rest = z - z_cal + self._neighbours(q, others) * self._crosstalk[q]     # Übersprechen
                        phases.append(cirq.rz(rest).on(q))
                    if noise and self.gate_error:
                        errors.append(cirq.depolarize(1.25 * self.gate_error, n_qubits=2).on(*op.qubits))
                elif cirq.is_measurement(op):
                    if noise and self.readout_error:
                        flips.extend(cirq.bit_flip(self.readout_error).on(q) for q in op.qubits)
                    gates.append(op)
                else:
                    gates.append(op)
            for ops in (flips, gates, phases, errors):
                if ops:
                    out.append(cirq.Moment(ops))
        return out

    # ---- messen ---------------------------------------------------------------------------------------------------
    def run_sweep(self, program, params, repetitions=1):
        """Schnittstelle von cirq.Sampler: Bitfolgen wie von einem Prozessor."""
        return [self._sim.run(self.played(cirq.resolve_parameters(program, r)), repetitions=repetitions)
                for r in cirq.to_resolvers(params)]

    def expectation(self, circuit, observable, noise=True):
        """Erwartungswert ohne Schussrauschen (ein Labor bräuchte dafür unendlich viele Schüsse)."""
        qubits = sorted(circuit.all_qubits())
        rho = self._sim.simulate(self.played(circuit, noise=noise), qubit_order=qubits).final_density_matrix
        return float(np.real(np.trace(rho @ observable.matrix(qubits))))

    # ---- nachsehen und kalibrieren --------------------------------------------------------------------------------
    def truth(self, pair, together_with=()):
        """Die versteckten Werte eines Paars; `together_with` nennt Paare, deren Gatter im selben Moment laufen."""
        pair = tuple(pair)
        h = self._hidden[pair]
        z = [z + self._neighbours(q, together_with) * self._crosstalk[q] for q, z in zip(pair, h.z)]
        return {"eps_theta": h.eps_theta, "eps_phi": h.eps_phi, "z0": z[0], "z1": z[1]}

    def hidden_gate(self, gate, pair):
        """Was der Prüfstand ohne Korrekturen statt `gate` spielt: beide Winkel und die Z-Phasen (zum Nachsehen)."""
        t = self.truth(pair)
        return {"theta": gate.theta * (1 + t["eps_theta"]), "phi": gate.phi * (1 + t["eps_phi"]), "z0": t["z0"],
                "z1": t["z1"]}

    def store(self, pair, theta=None, phi=None, z=None):
        """Trägt gemessene Werte in die Tabelle der Korrekturen ein (Faktoren für die Winkel, rad für die Z-Drehung)."""
        entry = self.calibration[tuple(pair)]
        if theta is not None:
            entry["theta"] = float(theta)
        if phi is not None:
            entry["phi"] = float(phi)
        if z is not None:
            entry["z"] = (float(z[0]), float(z[1]))

    def snapshot(self):
        """Eine Kopie der Tabelle der Korrekturen: der Stand der Kalibrierung zu diesem Zeitpunkt."""
        return {pair: dict(entry) for pair, entry in self.calibration.items()}

    def restore(self, snapshot):
        self.calibration = {pair: dict(entry) for pair, entry in snapshot.items()}

    def gate_error_of(self, gate, pair, together_with=()):
        """Mittlerer Fehler des gespielten Gatters gegen das Ziel, aus den versteckten Werten (zum Nachsehen)."""
        t, c = self.truth(pair, together_with), self.calibration[tuple(pair)]
        a, b = pair
        played = cirq.Circuit(cirq.FSimGate(gate.theta * (1 + t["eps_theta"]) / c["theta"],
                                            gate.phi * (1 + t["eps_phi"]) / c["phi"]).on(a, b),
                              cirq.rz(t["z0"] - c["z"][0]).on(a), cirq.rz(t["z1"] - c["z"][1]).on(b))
        return average_error(cirq.unitary(gate), played.unitary(qubit_order=[a, b])) + self.gate_error

    def error_against(self, candidate, gate, pair):
        """Mittlerer Fehler zwischen einem vermuteten Gatter `candidate` und dem, was der Prüfstand ohne Korrekturen
        statt `gate` spielt (zum Nachsehen; ohne den zufälligen Anteil)."""
        a, b = pair
        h = self.hidden_gate(gate, pair)
        played = cirq.Circuit(cirq.FSimGate(h["theta"], h["phi"]).on(a, b), cirq.rz(h["z0"]).on(a), cirq.rz(h["z1"]).on(b))
        return average_error(cirq.unitary(candidate), played.unitary(qubit_order=[a, b]))

    def without_miscalibration(self):
        """Derselbe Prüfstand ohne die festen Fehler: Es bleiben der zufällige Gatterfehler und der Auslesefehler."""
        clean = Bench(len(self.qubits), gate_error=self.gate_error, readout_error=self.readout_error, crosstalk=0.0)
        for pair in clean._hidden:
            clean._hidden[pair] = Hidden(0.0, 0.0, (0.0, 0.0))
        return clean


def average_error(target, played):
    """Mittlerer Fehler r = d/(d+1) * (1 - |Spur(U†V)|²/d²) zweier unitärer Matrizen."""
    d = target.shape[0]
    return d / (d + 1) * (1 - abs(np.trace(target.conj().T @ played)) ** 2 / d ** 2)
