"""Notebook lie: Rechnen in einer Lie-Algebra aus Matrizen.

Eine Lie-Algebra ist ein Vektorraum von Matrizen, der unter der Klammer [A, B] = AB − BA abgeschlossen ist. Dieses
Modul bildet Klammern und schreibt das Ergebnis wieder in der Basis (Strukturkonstanten). Schritt 3.
Keine Daten von außen.
"""
import itertools

import numpy as np
import pandas as pd

BODEN = 1e-12                                      # darunter liegt ein Fehler am Rundungsboden von expm und logm


def de(wert, fmt=".2f"):
    """Zahl als Text mit Dezimalkomma und echtem Minuszeichen."""
    text = format(wert, fmt).replace(".", ",")
    return "−" + text[1:] if text.startswith("-") else text


def comm(a, b):
    """Die Lie-Klammer zweier Matrizen."""
    return a @ b - b @ a


def _reell(m):
    """Matrix als reeller Vektor (Realteile, dann Imaginärteile): Die Algebren hier sind reelle Vektorräume."""
    m = np.asarray(m, dtype=complex)
    return np.concatenate([m.real.ravel(), m.imag.ravel()])


def coefficients(m, basis):
    """Schreibt M als reelle Kombination der Basis. Gibt die Koeffizienten und den größten Rest (0, wenn M im
    aufgespannten Raum liegt)."""
    a = np.array([_reell(b) for b in basis]).T
    c, *_ = np.linalg.lstsq(a, _reell(m), rcond=None)
    return c, float(np.abs(a @ c - _reell(m)).max())


def structure_constants(basis):
    """f[i, j, k] mit [B_i, B_j] = Σ_k f[i, j, k] B_k, dazu der größte Rest über alle Paare."""
    n = len(basis)
    f, rest = np.zeros((n, n, n)), 0.0
    for i, j in itertools.product(range(n), repeat=2):
        f[i, j], r = coefficients(comm(basis[i], basis[j]), basis)
        rest = max(rest, r)
    return f, rest


def term(koeffizienten, namen, tol=1e-9):
    """Eine Kombination als Text: '−L_y', 'L_x + 2 L_y − L_z', '0'."""
    text = ""
    for c, name in zip(koeffizienten, namen):
        if abs(c) < tol:
            continue
        betrag = "" if abs(abs(c) - 1) < tol else de(abs(c), "g") + " "
        if not text:
            text = ("−" if c < 0 else "") + betrag + name
        else:
            text += (" − " if c < 0 else " + ") + betrag + name
    return text or "0"


def bracket_frame(basis, namen):
    """Tafel der Klammern: Zeile A, Spalte B, Eintrag [A, B] in der Basis geschrieben."""
    f, _ = structure_constants(basis)
    zellen = [[term(f[i, j], namen) for j in range(len(basis))] for i in range(len(basis))]
    return pd.DataFrame(zellen, index=pd.Index(namen, name="[Zeile, Spalte]"), columns=namen)


# ----- Baker-Campbell-Hausdorff -----
def slope(xs, fehler, boden=BODEN):
    """Steigung im doppelt logarithmischen Bild, nur aus Punkten über dem Rundungsboden."""
    xs, fehler = np.asarray(xs, dtype=float), np.asarray(fehler, dtype=float)
    gut = fehler > boden
    if gut.sum() < 2:
        return float("nan")
    return float(np.polyfit(np.log(xs[gut]), np.log(fehler[gut]), 1)[0])
