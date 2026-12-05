"""Notebook dynamics: Trotterisierung.

Ein Prozessor kann exp(-i H t) nicht direkt ausführen, wohl aber die Entwicklung unter einzelnen Kopplungen. Die
Kopplungen einer Kette zerfallen in zwei Gruppen, deren Glieder sich nicht überlappen: gerade Paare (0-1, 2-3, ...)
und ungerade Paare (1-2, 3-4, ...). Ein Trotter-Schritt entwickelt abwechselnd unter beiden Gruppen; der Fehler kommt
daher, dass die Gruppen nicht vertauschen. Schritt 2 des Notebooks.
"""
import numpy as np
import pandas as pd

import spins


def groups(n, delta=1.0):
    """Die beiden Gruppen des Hamiltonians der Kette mit Nachbar-Kopplung: (gerade Paare, ungerade Paare)."""
    gerade = sum(spins.bond(i, i + 1, n, 1.0, delta) for i in range(0, n - 1, 2))
    ungerade = sum(spins.bond(i, i + 1, n, 1.0, delta) for i in range(1, n - 1, 2))
    return gerade, ungerade


class Trotter:
    """Trotter-Schritte für eine Kette aus n Spins. order 1: exp(-i B dt) exp(-i A dt). order 2 (symmetrisch):
    exp(-i A dt/2) exp(-i B dt) exp(-i A dt/2)."""

    def __init__(self, n, delta=1.0):
        a, b = groups(n, delta)
        self.n = n
        self.a, self.b, self.voll = spins.Evolution(a), spins.Evolution(b), spins.Evolution(a + b)

    def step(self, dt, order):
        if order == 1:
            return self.b.u(dt) @ self.a.u(dt)
        halb = self.a.u(dt / 2)
        return halb @ self.b.u(dt) @ halb

    def error(self, t, steps, order):
        """Abstand zwischen exakter und Trotter-Entwicklung über die Zeit t in `steps` Schritten: größter Fehler,
        den die Näherung an irgendeinem Zustand macht (Spektralnorm der Differenz)."""
        naeherung = np.linalg.matrix_power(self.step(t / steps, order), steps)
        return float(np.linalg.norm(naeherung - self.voll.u(t), 2))

    def gates(self, steps, order):
        """Zahl der Zwei-Qubit-Gatter: je Schritt eines pro Kopplung; bei Ordnung 2 verschmelzen die halben Lagen
        benachbarter Schritte, es kommt nur eine Lage dazu."""
        je_schritt = self.n - 1
        return steps * je_schritt + (self.n // 2 if order == 2 else 0)


def scan(n=8, t=2.0, steps=(1, 2, 4, 8, 16, 32, 64, 128, 256), delta=1.0):
    """Fehler beider Ordnungen gegen die Schrittweite. Rückgabe: Tabelle je Schrittzahl."""
    tr = Trotter(n, delta)
    zeilen = [{"Schritte": s, "Schrittweite": t / s, "Fehler Ordnung 1": tr.error(t, s, 1),
               "Fehler Ordnung 2": tr.error(t, s, 2), "Gatter Ordnung 1": tr.gates(s, 1),
               "Gatter Ordnung 2": tr.gates(s, 2)} for s in steps]
    return pd.DataFrame(zeilen).set_index("Schritte")


def power_law(dt, fehler, bis=0.13):
    """Passt Fehler = c * dt^p an, nur an Punkte mit dt <= bis (der Bereich, in dem die Näherung gut ist).
    Rückgabe: (p, c)."""
    dt, fehler = np.asarray(dt, float), np.asarray(fehler, float)
    wahl = dt <= bis
    p, log_c = np.polyfit(np.log(dt[wahl]), np.log(fehler[wahl]), 1)
    return float(p), float(np.exp(log_c))


def steps_needed(n, t, ziel, order, delta=1.0, grenze=4096):
    """Kleinste Schrittzahl, mit der der Fehler unter `ziel` liegt (Suche durch Verdoppeln und Halbieren)."""
    tr = Trotter(n, delta)
    oben = 1
    while tr.error(t, oben, order) > ziel and oben < grenze:
        oben *= 2
    unten = oben // 2
    while oben - unten > 1:
        mitte = (oben + unten) // 2
        unten, oben = (unten, mitte) if tr.error(t, mitte, order) <= ziel else (mitte, oben)
    return oben, tr.gates(oben, order)
