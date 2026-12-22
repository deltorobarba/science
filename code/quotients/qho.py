"""Notebook lie: vom harmonischen Oszillator zu den Gattern, und die Leiter der Grade.

Ein Gatter ist ein Exponential U = exp(−iGθ) eines hermiteschen Erzeugers G. Beim Oszillator sind die Erzeuger
Polynome in Ort Q und Impuls P, und ihr Grad entscheidet, was das Gatter kann: Grad 1 verschiebt, Grad 2 dreht und
quetscht, ab Grad 3 wird die Wirkung auf (Q, P) nichtlinear. Dieses Modul rechnet die Zeitentwicklung eines
kohärenten Zustands (Schritt 4). Keine Daten von außen.
"""
import numpy as np
import pandas as pd

import oscillator
from brackets import de


# ----- Schritt 4: der Oszillator und seine Zeitentwicklung -----
def packet(alpha, n, r=0.0):
    """Wellenpaket D(α)S(r)|0⟩ mit den Mittelwerten (⟨Q⟩, ⟨P⟩) = √2·(Re α, Im α). Für r = 0 der kohärente Zustand;
    für r > 0 ist es im Ort um e^(−r) schmaler und im Impuls um e^r breiter."""
    return oscillator.displacement(alpha, n) @ oscillator.squeeze(r, n) @ oscillator.vacuum(n)


def _komplex(z):
    return f"{de(z.real + 0.0, '.3f')} {'+' if z.imag >= 0 else '−'} {de(abs(z.imag), '.3f')}i"


def orbit_frame(alpha, n, viertel=(0, 1, 2, 3, 4)):
    """Der kohärente Zustand nach 0, 1, 2, … Viertelperioden: Die Zeitentwicklung e^(−iHt) dreht die Amplitude,
    α(t) = e^(−it)·α. Ort und Impuls tauschen nach jeder Viertelperiode die Rollen, die Energie bleibt."""
    q, p = oscillator.quadratures(n)
    h = (p @ p + q @ q) / 2
    zustand = packet(alpha, n)
    namen = {0: "t = 0", 1: "t = π/2 (Viertelperiode)", 2: "t = π", 3: "t = 3π/2", 4: "t = 2π (eine Periode)"}
    zeilen = {}
    for k in viertel:
        jetzt = oscillator.rotate(k * np.pi / 2, n) @ zustand
        (mq, mp), _ = oscillator.moments(jetzt)
        zeilen[namen.get(k, f"t = {k}·π/2")] = {"α(t) = (⟨Q⟩ + i⟨P⟩)/√2": _komplex((mq + 1j * mp) / np.sqrt(2)),
                                              "⟨Q⟩": de(mq + 0.0, ".3f"), "⟨P⟩": de(mp + 0.0, ".3f"),
                                              "Energie ⟨H⟩": de((jetzt.conj() @ h @ jetzt).real, ".3f")}
    return pd.DataFrame(zeilen).T


def oscillator_text(alpha, n):
    """Energien von H = ½(P² + Q²), mittlere Zahl der Quanten im kohärenten Zustand und die Probe α(t) = e^(−it)·α."""
    q, p = oscillator.quadratures(n)
    energien = np.linalg.eigvalsh((p @ p + q @ q) / 2)[:4]
    zustand = packet(alpha, n)
    quanten = (np.abs(zustand) ** 2 * np.arange(n)).sum()
    zeit = np.pi / 2
    gedreht = packet(alpha * np.exp(-1j * zeit), n)
    treue = abs(np.vdot(gedreht, oscillator.rotate(zeit, n) @ zustand))
    return (f"H = ½(P² + Q²) mit {n} Niveaus: unterste Energien {', '.join(de(e, '.1f') for e in energien)}, also n + ½. "
            f"Der kohärente Zustand D(α)|0⟩ hat im Mittel {de(quanten, '.2f')} Quanten (|α|² = {de(abs(alpha) ** 2, '.2f')}). "
            f"Nach der Viertelperiode ist er der kohärente Zustand zu e^(−iπ/2)·α = −i·α: Überlappung {de(treue, '.6f')}.")
