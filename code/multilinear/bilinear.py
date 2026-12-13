"""Notebook multilinear: Linearformen, Bilinearformen und Multilinearformen.

Eine k-lineare Form nimmt k Vektoren und gibt eine Zahl, eine lineare Abbildung nimmt einen Vektor und gibt einen Vektor.
Beide stehen in einer Basis als Matrix, rechnen sich beim Basiswechsel aber verschieden um. Das Modul wertet Formen aus,
zählt die Signatur einer symmetrischen Form und stellt beides nebeneinander; dazu der Pullback. Schritte 3 und 4. Keine Daten von außen.
"""
import numpy as np
import pandas as pd

from quotients import de

FLAECHE = np.array([[0.0, 1.0], [-1.0, 0.0]])          # ω(u, v) = u₁v₂ − u₂v₁ in der Ebene


def value(matrix, u, v):
    """Wert der Bilinearform B(u, v) = uᵀ M v."""
    return float(np.asarray(u, float) @ np.asarray(matrix, float) @ np.asarray(v, float))


def signature(matrix):
    """Signatur (p, q) des symmetrischen Teils: Zahl der positiven und der negativen Eigenwerte."""
    m = np.asarray(matrix, float)
    werte = np.linalg.eigvalsh((m + m.T) / 2)
    return int(np.sum(werte > 1e-12)), int(np.sum(werte < -1e-12))


def _matrix(m):
    return "[" + "; ".join(" ".join(de(c, "g") for c in zeile) for zeile in np.round(m, 10) + 0.0) + "]"


def _werte(m):
    return " und ".join(de(round(c, 2) + 0.0, "g") for c in sorted(np.linalg.eigvals(m).real, reverse=True))


def transform_frame(matrix, a):
    """Dieselbe symmetrische Matrix M als lineare Abbildung und als Bilinearform, vor und nach dem Wechsel zur Basis A."""
    m, a = np.asarray(matrix, float), np.asarray(a, float)
    abbildung, form = np.linalg.solve(a, m @ a), a.T @ m @ a
    return pd.DataFrame({
        "Abbildung x ↦ M x": ["ein Vektor", "ein Vektor", "A⁻¹ M A", _matrix(abbildung), f"{_werte(m)} → {_werte(abbildung)}", "Eigenwerte, Spur, Determinante"],
        "Bilinearform B(x, y) = xᵀ M y": ["zwei Vektoren", "eine Zahl", "Aᵀ M A", _matrix(form), f"{_werte(m)} → {_werte(form)}",
                                         f"Symmetrie, Rang, Signatur {signature(m)} → {signature(form)}"],
    }, index=["Eingang", "Ergebnis", "in der Basis A", "Matrix in der Basis A", "Eigenwerte der Matrix", "bleibt gleich"])


# ----- Schritt 4: Pullback -----
class Network:
    """Kleines Netz x → a = W₁x → z = tanh(a) → y = W₂z → L = ½ |y − ziel|². Vorwärts laufen die Werte, rückwärts der Kovektor dL."""

    def __init__(self, w1=((1.0, 0.5), (-0.5, 1.0)), w2=((1.0, -1.0), (0.5, 1.0)), ziel=(0.0, 1.0)):
        self.w1, self.w2, self.ziel = (np.asarray(x, float) for x in (w1, w2, ziel))

    def forward(self, x):
        a = self.w1 @ np.asarray(x, float)
        z = np.tanh(a)
        y = self.w2 @ z
        return {"x": np.asarray(x, float), "a": a, "z": z, "y": y, "L": 0.5 * float(np.sum((y - self.ziel) ** 2))}

    def pullback(self, x):
        """dL an jeder Stelle des Netzes: Jede Schicht zieht den Kovektor mit der transponierten Jacobi-Matrix zurück."""
        w = self.forward(x)
        dy = w["y"] - self.ziel
        dz = self.w2.T @ dy
        da = (1 - w["z"] ** 2) * dz                     # Jacobi-Matrix von tanh: diagonal
        return {"y": dy, "z": dz, "a": da, "x": self.w1.T @ da}

    def difference(self, x, h=1e-6):
        """Ableitung von L nach x als Differenzenquotient, zum Vergleich."""
        x = np.asarray(x, float)
        return np.array([(self.forward(x + h * e)["L"] - self.forward(x - h * e)["L"]) / (2 * h) for e in np.eye(len(x))])


def pullback_text(x):
    netz = Network()
    zurueck, probe = netz.pullback(x)["x"], netz.difference(x)
    return (f"Backpropagation als Pullback: dL am Eingang = ({', '.join(de(c, '.4f') for c in zurueck)}); "
            f"Differenzenquotient ({', '.join(de(c, '.4f') for c in probe)}).")
