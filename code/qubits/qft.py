"""Notebook qubits: die 3-Qubit-Quanten-Fourier-Transformation (QFT) auf Basiszuständen, Gatter für Gatter gerechnet.

Auf einem Basiszustand verschränkt die QFT nicht. Jedes Qubit hat deshalb einen eigenen Pfad auf der Bloch-Kugel:
Hadamard vom Pol auf den Äquator, dann kontrollierte Phasendrehungen. qft_check_text vergleicht das Produkt der drei
Zustände mit der 8×8-Matrix der QFT. Schritt 9 des Notebooks; eine Rechnung ohne Rauschen und ohne Prozessor.
"""
import numpy as np


def qft_paths(bits):
    """Exakte Bloch-Pfade je Qubit für die 3-Qubit-QFT auf einem Basiszustand bits (vor dem abschließenden Wire-Swap):
    Start am Pol (|0⟩ = +z, |1⟩ = −z), Hadamard H zum Äquator, dann kontrollierte Phasendrehungen CR_k."""
    b = [int(c) for c in bits]
    pfade = []
    for i in range(len(b)):
        phi = 0.0 if b[i] == 0 else np.pi
        drehungen = []
        for j in range(i + 1, len(b)):
            if b[j] == 1:
                delta = 2 * np.pi / (2 ** (j - i + 1))
                drehungen.append((phi, phi + delta, f"CR{j - i + 1}"))
                phi += delta
        pfade.append({"bit": b[i], "start_pol": 1 if b[i] == 0 else -1, "phi_end": phi % (2 * np.pi), "rotations": drehungen})
    return pfade


def qft_check_text(zustaende):
    """Prüft das Produkt der Einzelqubit-Zustände (nach Bit-Umkehr) gegen die exakte 8×8-QFT-Matrix."""
    n = 8
    j = np.arange(n)[:, None]
    qft = np.exp(2j * np.pi * j * np.arange(n)[None, :] / n) / np.sqrt(n)
    max_err = 0.0
    for bits in zustaende:
        pfade = qft_paths(bits)
        # Produktzustand in umgekehrter Qubit-Reihenfolge (entspricht dem abschließenden Wire-Swap der Standard-QFT)
        psi = np.array([1.0 + 0j])
        for pfad in reversed(pfade):
            psi = np.kron(psi, np.array([1.0, np.exp(1j * pfad["phi_end"])]) / np.sqrt(2))
        e = np.zeros(n, dtype=complex)
        e[int(bits, 2)] = 1.0
        max_err = max(max_err, float(np.abs(psi - qft @ e).max()))
    return (f"Gegenprobe gegen die exakte 8×8-QFT-Matrix für {', '.join('|' + z + '⟩' for z in zustaende)}: "
            f"Abstand {max_err:.1e}".replace(".", ",") + " (Produktzustand, alle Bloch-Vektoren haben Länge 1).")
