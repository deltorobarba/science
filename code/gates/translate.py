"""Notebook gates: derselbe Schaltkreis in Cirq und in Qiskit.

Beide Bibliotheken beschreiben dasselbe, zählen aber verschieden: Cirq schreibt Qubit 0 als erstes Bit einer Bitfolge
und ordnet Gatter in Momente, Qiskit schreibt Qubit 0 als letztes Bit und kennt nur die Reihenfolge der Gatter je
Qubit. Auch die Gatter heißen anders und haben andere Vorzeichen. Schritt 7 des Notebooks.
"""
import cirq
import numpy as np
import pandas as pd

THETA, PHI = 0.6, 0.8              # Winkel des fSim-Gatters im Beispiel


def in_cirq():
    """Beispiel mit drei Qubits: Hadamard, CNOT, ein fSim-Gatter, eine Z-Drehung, ein CZ."""
    q = cirq.LineQubit.range(3)
    return cirq.Circuit(cirq.H(q[0]), cirq.CNOT(q[0], q[1]), cirq.FSimGate(THETA, PHI).on(q[1], q[2]),
                        cirq.rz(0.3).on(q[2]), cirq.CZ(q[0], q[1]))


def in_qiskit():
    """Dasselbe von Hand in Qiskit. Ein fSim-Gatter gibt es dort nicht: fSim(theta, phi) ist XXPlusYY(2 theta)
    gefolgt von CPhase(-phi)."""
    from qiskit import QuantumCircuit
    from qiskit.circuit.library import XXPlusYYGate
    kreis = QuantumCircuit(3)
    kreis.h(0)
    kreis.cx(0, 1)
    kreis.append(XXPlusYYGate(2 * THETA), [1, 2])
    kreis.cp(-PHI, 1, 2)
    kreis.rz(0.3, 2)
    kreis.cz(0, 1)
    return kreis


def via_qasm(circuit):
    """Überträgt einen Cirq-Schaltkreis als OpenQASM-Text nach Qiskit."""
    from qiskit import QuantumCircuit
    return QuantumCircuit.from_qasm_str(circuit.to_qasm())


def _abstand(u, v):
    return float(abs(1 - abs(np.trace(u.conj().T @ v)) / len(u)))


def first_bit():
    """Ein X auf Qubit 0 von drei Qubits, dann messen: Welche Bitfolge erscheint? Rückgabe: (Cirq, Qiskit)."""
    from qiskit import QuantumCircuit
    from qiskit.quantum_info import Statevector
    q = cirq.LineQubit.range(3)
    c = cirq.Circuit(cirq.X(q[0]), cirq.measure(*q, key="m"))
    in_c = "".join(str(b) for b in cirq.Simulator(seed=0).run(c, repetitions=1).measurements["m"][0])
    k = QuantumCircuit(3)
    k.x(0)
    in_q = next(iter(Statevector(k).probabilities_dict()))
    return in_c, in_q


def checks():
    """Vergleicht die Matrizen der drei Fassungen (Cirq, Qiskit von Hand, Qiskit über OpenQASM) und zählt die Tiefe.
    Abstand null heißt: gleich bis auf eine globale Phase."""
    from qiskit.quantum_info import Operator
    c, hand = in_cirq(), in_qiskit()
    qasm = via_qasm(c)
    u = c.unitary(qubit_order=cirq.LineQubit.range(3))
    bits_c, bits_q = first_bit()
    zeilen = [
        ("X auf Qubit 0, gemessene Bitfolge", f"Cirq {bits_c}, Qiskit {bits_q}"),
        ("Abstand der Matrizen, wie sie sind", f"{_abstand(u, Operator(hand).data):.3f}"),
        ("Abstand nach Umkehren der Qubit-Reihenfolge", f"{_abstand(u, Operator(hand).reverse_qargs().data):.1e}"),
        ("Abstand der Fassung über OpenQASM (umgekehrt)", f"{_abstand(u, Operator(qasm).reverse_qargs().data):.1e}"),
        ("Tiefe", f"Cirq {len(c)} Momente, Qiskit {hand.depth()} Lagen"),
        ("Gatter nach der Übertragung über OpenQASM", ", ".join(f"{v} {k}" for k, v in qasm.count_ops().items())),
    ]
    return pd.DataFrame(zeilen, columns=["Prüfung", "Ergebnis"]).set_index("Prüfung")
