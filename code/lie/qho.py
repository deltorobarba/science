"""Notebook lie: vom harmonischen Oszillator zu den Gattern, und die Leiter der Grade.

Ein Gatter ist ein Exponential U = exp(−iGθ) eines hermiteschen Erzeugers G. Beim Oszillator sind die Erzeuger
Polynome in Ort Q und Impuls P, und ihr Grad entscheidet, was das Gatter kann: Grad 1 verschiebt, Grad 2 dreht und
quetscht, ab Grad 3 wird die Wirkung auf (Q, P) nichtlinear. Dieses Modul rechnet die Zeitentwicklung eines
kohärenten Zustands (Schritt 8). Für die Leiter (Schritt 11) bestimmt es den Grad von Klammern: Polynome in x und p mit
der Regel p·x = x·p − i (genau gerechnet). Keine Daten von außen.
"""
import math

import numpy as np
import pandas as pd
from scipy.linalg import expm

import oscillator
from brackets import de


# ----- Schritt 8: der Oszillator und seine Zeitentwicklung -----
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


# ----- Schritt 11: Grad der Klammern und Wirkung ab Grad 3 -----
def nonlinear_text(alpha, n, gamma=0.05):
    """Ein Erzeuger vom Grad 3 wirkt nicht mehr linear auf (Q, P): exp(−iγQ³) gibt P → P − 3γQ²."""
    zustand = packet(alpha, n)
    q, _ = oscillator.quadratures(n)
    (mq, mp), _ = oscillator.moments(zustand)
    q2 = (zustand.conj() @ q @ q @ zustand).real
    (_, danach), _ = oscillator.moments(expm(-1j * gamma * q @ q @ q) @ zustand)
    return (f"Grad 3 am kohärenten Zustand: exp(−i·{de(gamma, 'g')}·Q³) wirkt als P → P − 3γQ². ⟨P⟩ wird {de(danach, '.3f')} "
            f"(⟨P⟩ − 3γ⟨Q²⟩ = {de(mp - 3 * gamma * q2, '.3f')}); aus den Mittelwerten allein, ⟨P⟩ − 3γ⟨Q⟩², käme "
            f"{de(mp - 3 * gamma * mq ** 2, '.3f')}.")

def poly(*monome):
    """Polynom in x und p in der Schreibweise „x links von p“: poly((2, 0), (0, 2)) ist x² + p²; ein drittes Element
    je Monom ist der Koeffizient."""
    return {(m[0], m[1]): (m[2] if len(m) > 2 else 1) for m in monome}


def multiply(f, g):
    """Produkt zweier Polynome mit der Regel p·x = x·p − i (also [x, p] = i), wieder mit x links von p."""
    ergebnis = {}
    for (a, b), c1 in f.items():
        for (c, d), c2 in g.items():
            for k in range(min(b, c) + 1):
                faktor = (-1j) ** k * math.factorial(k) * math.comb(b, k) * math.comb(c, k)
                schluessel = (a + c - k, b + d - k)
                ergebnis[schluessel] = ergebnis.get(schluessel, 0) + c1 * c2 * faktor
    return {m: c for m, c in ergebnis.items() if abs(c) > 1e-12}


def commutator(f, g):
    fg, gf = multiply(f, g), multiply(g, f)
    ergebnis = {m: fg.get(m, 0) - gf.get(m, 0) for m in set(fg) | set(gf)}
    return {m: c for m, c in ergebnis.items() if abs(c) > 1e-12}


def degree(f):
    return max((a + b for a, b in f), default=0)


def bracket_text():
    """Zwei Klammern zum Nachlesen: Grad 2 mit Grad 2 bleibt Grad 2, Grad 3 mit Grad 2 bleibt Grad 3, Grad 3 mit Grad 3 gibt Grad 4."""
    xx, pp, xxx, ppp = poly((2, 0)), poly((0, 2)), poly((3, 0)), poly((0, 3))
    return (f"Grad der Klammern: [Q², P²] hat Grad {degree(commutator(xx, pp))}, [Q³, P²] hat Grad {degree(commutator(xxx, pp))}, "
            f"[Q³, P³] hat Grad {degree(commutator(xxx, ppp))}. Eine Klammer von Grad a mit Grad b hat höchstens Grad a + b − 2: "
            "Nur Erzeuger bis Grad 2 sind unter der Klammer abgeschlossen.")
