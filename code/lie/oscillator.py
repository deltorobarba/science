"""Notebook lie: der harmonische Oszillator, gerechnet mit endlich vielen Niveaus.

Ort x und Impuls p erfüllen [x, p] = i (mit ħ = 1), die Leiteroperatoren a = (x + ip)/√2 und a† erfüllen
[a, a†] = 1. Dieses Modul baut a als N×N-Matrix (N Niveaus), bildet Verschiebungen D(α) = exp(αa† − ᾱa), die
Quetschung und die Zeitentwicklung, rechnet Mittelwerte und Breiten von Ort und Impuls und die Wellenfunktion aus
den Amplituden der Niveaus. Schritte 6 und 7. Keine Daten von außen.
"""
import numpy as np
from scipy.linalg import expm


def ladder(n):
    """Absteiger a auf den Niveaus 0 … n − 1: a|k⟩ = √k |k − 1⟩."""
    return np.diag(np.sqrt(np.arange(1, n)), 1).astype(complex)


def quadratures(n):
    """Ort und Impuls aus dem Absteiger: x = (a + a†)/√2, p = (a − a†)/(i√2)."""
    a = ladder(n)
    return (a + a.conj().T) / np.sqrt(2), (a - a.conj().T) / (1j * np.sqrt(2))


# ----- Zustände und Gatter -----
def vacuum(n):
    v = np.zeros(n, dtype=complex)
    v[0] = 1
    return v


def displacement(alpha, n):
    """D(α) = exp(αa† − ᾱa): verschiebt den Zustand im Phasenraum um (√2 Re α, √2 Im α)."""
    a = ladder(n)
    return expm(alpha * a.conj().T - np.conj(alpha) * a)


def squeeze(r, n):
    """S(r) = exp(r(a² − a†²)/2): staucht x um e^(−r) und streckt p um e^r."""
    a = ladder(n)
    return expm(r * (a @ a - a.conj().T @ a.conj().T) / 2)


def rotate(winkel, n):
    """exp(−iφ a†a): Zeitentwicklung des Oszillators über die Zeit φ, eine Drehung im Phasenraum."""
    return np.diag(np.exp(-1j * winkel * np.arange(n)))


def moments(zustand):
    """Mittelwerte und Kovarianzmatrix von (x, p) in einem Zustand."""
    x, p = quadratures(len(zustand))

    def mittel(op):
        return (zustand.conj() @ op @ zustand).real
    mx, mp = mittel(x), mittel(p)
    v = np.array([[mittel(x @ x) - mx * mx, mittel(x @ p + p @ x) / 2 - mx * mp],
                  [mittel(x @ p + p @ x) / 2 - mx * mp, mittel(p @ p) - mp * mp]])
    return np.array([mx, mp]), v


# ----- Wellenfunktion -----
def hermite_functions(n, x):
    """Die ersten n Eigenfunktionen des Oszillators an den Stellen x (stabile Rekursion statt großer Fakultäten)."""
    x = np.asarray(x, dtype=float)
    phi = np.zeros((n,) + x.shape)
    phi[0] = np.pi ** -0.25 * np.exp(-x ** 2 / 2)
    if n > 1:
        phi[1] = np.sqrt(2) * x * phi[0]
    for k in range(1, n - 1):
        phi[k + 1] = np.sqrt(2 / (k + 1)) * x * phi[k] - np.sqrt(k / (k + 1)) * phi[k - 1]
    return phi


def wavefunction(zustand, x):
    """ψ(x) aus den Amplituden der Niveaus."""
    return np.tensordot(zustand, hermite_functions(len(zustand), x), axes=1)
