"""Notebook lie: Rechnen in einer Lie-Algebra aus Matrizen.

Eine Lie-Algebra ist ein Vektorraum von Matrizen, der unter der Klammer [A, B] = AB − BA abgeschlossen ist. Dieses
Modul bildet Klammern, schreibt das Ergebnis wieder in der Basis (Strukturkonstanten), prüft die Jacobi-Identität,
bildet die Killing-Form, sucht den kleinsten abgeschlossenen Raum zu gegebenen Erzeugern und vergleicht die
Baker-Campbell-Hausdorff-Reihe mit dem exakten Logarithmus. Schritte 2, 3, 5, 7 und 12. Keine Daten von außen.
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


def jacobi(basis):
    """Größter Eintrag von [A, [B, C]] + [B, [C, A]] + [C, [A, B]] über alle Tripel der Basis (muss 0 sein)."""
    return max(float(np.abs(comm(a, comm(b, c)) + comm(b, comm(c, a)) + comm(c, comm(a, b))).max())
               for a, b, c in itertools.product(basis, repeat=3))


def killing(basis):
    """Killing-Form K(A, B) = Spur(ad_A ad_B) in der Basis und die Vorzeichen ihrer Eigenwerte. Nur negative
    Eigenwerte: Die Gruppe ist kompakt (jede Bewegung kehrt zurück). Gemischte Vorzeichen: Es gibt Richtungen, in
    denen die Gruppe ins Unendliche läuft."""
    f, _ = structure_constants(basis)
    k = np.einsum("acd,bdc->ab", f, f)
    eigen = np.linalg.eigvalsh((k + k.T) / 2)
    zeichen = "".join("−" if e < -1e-9 else "+" if e > 1e-9 else "0" for e in eigen)
    return k, zeichen


def closure(erzeuger, tol=1e-9, grenze=400):
    """Der kleinste Raum, der die Erzeuger enthält und unter der Klammer abgeschlossen ist. Gibt eine Basis.

    Neue Klammern kommen dazu, solange sie von den vorhandenen linear unabhängig sind (Gram-Schmidt auf den
    reellen Vektoren)."""
    basis, orth = [], []

    def aufnehmen(m):
        v = _reell(m)
        for o in orth:
            v = v - (o @ v) * o
        if np.linalg.norm(v) > tol * max(1.0, np.linalg.norm(_reell(m))):
            orth.append(v / np.linalg.norm(v))
            basis.append(m)
            return True
        return False
    for g in erzeuger:
        aufnehmen(g)
    neu = list(range(len(basis)))
    while neu and len(basis) < grenze:
        naechste = []
        for i in neu:
            for j in range(len(basis)):
                if aufnehmen(comm(basis[i], basis[j])):
                    naechste.append(len(basis) - 1)
        neu = naechste
    return basis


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
