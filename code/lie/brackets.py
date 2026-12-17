"""Notebook lie: Rechnen in einer Lie-Algebra aus Matrizen.

Eine Lie-Algebra ist ein Vektorraum von Matrizen, der unter der Klammer [A, B] = AB − BA abgeschlossen ist. Dieses
Modul bildet Klammern, schreibt das Ergebnis wieder in der Basis (Strukturkonstanten) und vergleicht die
Baker-Campbell-Hausdorff-Reihe und die Zerlegung in Scheiben (Trotter) mit dem exakten Ergebnis. Schritte 4, 6 und 7.
Keine Daten von außen.
"""
import itertools

import numpy as np
import pandas as pd
from scipy.linalg import expm, expm_frechet, logm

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
def bch(x, y, ordnung):
    """Z mit e^X e^Y = e^Z, abgebrochen nach der genannten Ordnung in X und Y (1 bis 4)."""
    z = x + y
    if ordnung >= 2:
        z = z + comm(x, y) / 2
    if ordnung >= 3:
        z = z + (comm(x, comm(x, y)) + comm(y, comm(y, x))) / 12
    if ordnung >= 4:
        z = z - comm(y, comm(x, comm(x, y))) / 24
    return z


def log_product(x, y):
    """Das exakte Z = log(e^X e^Y) (Hauptzweig)."""
    z = logm(expm(x) @ expm(y))
    return z.real if np.isrealobj(x) and np.isrealobj(y) else z


def slope(xs, fehler, boden=BODEN):
    """Steigung im doppelt logarithmischen Bild, nur aus Punkten über dem Rundungsboden."""
    xs, fehler = np.asarray(xs, dtype=float), np.asarray(fehler, dtype=float)
    gut = fehler > boden
    if gut.sum() < 2:
        return float("nan")
    return float(np.polyfit(np.log(xs[gut]), np.log(fehler[gut]), 1)[0])


def bch_errors(x, y, skalen):
    """Fehler der abgebrochenen Reihe je Ordnung (Spalten) und je Skala s (Zeilen): größter Eintrag von
    Z_k(sX, sY) − log(e^{sX} e^{sY})."""
    return np.array([[np.abs(bch(s * x, s * y, k) - log_product(s * x, s * y)).max() for k in (1, 2, 3, 4)] for s in skalen])


def bch_frame(x, y, skalen):
    """Tabelle der Fehler; die letzte Zeile ist die gefittete Steigung (erwartet: Ordnung + 1)."""
    fehler = bch_errors(x, y, skalen)
    spalten = ["X + Y", "+ ½[X, Y]", "+ Ordnung 3", "+ Ordnung 4"]
    tabelle = pd.DataFrame(fehler, index=[f"s = {de(s, 'g')}" for s in skalen], columns=spalten)
    tabelle = tabelle.map(lambda v: de(v, ".1e"))
    tabelle.loc["Steigung"] = [de(slope(skalen, fehler[:, k])) for k in range(4)]
    return tabelle.rename_axis("Skala")


def trotter_errors(x, y, schritte):
    """Fehler zweier Zerlegungen von e^{X+Y} in n Scheiben: einfach (e^{X/n} e^{Y/n})^n und symmetrisch
    (e^{X/2n} e^{Y/n} e^{X/2n})^n."""
    ziel = expm(x + y)
    einfach, symmetrisch = [], []
    for n in schritte:
        a, b, halb = expm(x / n), expm(y / n), expm(x / (2 * n))
        einfach.append(np.abs(np.linalg.matrix_power(a @ b, n) - ziel).max())
        symmetrisch.append(np.abs(np.linalg.matrix_power(halb @ b @ halb, n) - ziel).max())
    return np.array(einfach), np.array(symmetrisch)


def trotter_text(x, y, schritte):
    """Ein Satz: Fehler und Steigung beider Zerlegungen, und der führende Fehler aus der Klammer."""
    einfach, symmetrisch = trotter_errors(x, y, schritte)
    n = schritte[-1]
    # führender Fehler: die Klammer [X, Y]/(2n) als kleine Störung im Exponenten (Ableitung von expm in diese Richtung)
    vorhersage = np.abs(expm_frechet(x + y, comm(x, y) / (2 * n), compute_expm=False)).max()
    return (f"e^(X+Y) in n Scheiben: einfache Zerlegung bei n = {n} mit Fehler {de(einfach[-1], '.1e')} (Steigung "
            f"{de(slope(schritte, einfach))}; der Term [X, Y]/(2n) allein sagt {de(vorhersage, '.1e')} voraus), "
            f"symmetrische Zerlegung {de(symmetrisch[-1], '.1e')} (Steigung {de(slope(schritte, symmetrisch))}).")
