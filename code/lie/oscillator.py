"""Notebook lie: der harmonische Oszillator und die Heisenberg-Algebra, gerechnet mit endlich vielen Niveaus.

Ort x und Impuls p erfüllen [x, p] = i (mit ħ = 1), die Leiteroperatoren a = (x + ip)/√2 und a† erfüllen
[a, a†] = 1. Dieses Modul baut a als N×N-Matrix (N Niveaus), zeigt, wo die Regel in endlicher Größe bricht, baut
die Heisenberg-Algebra aus 3×3-Matrizen, bildet Verschiebungen D(α) = exp(αa† − ᾱa), kohärente und gequetschte
Zustände und rechnet die Wigner-Funktion aus der Wellenfunktion. Schritte 7, 8 und 12. Keine Daten von außen.
"""
import math

import numpy as np
import pandas as pd
from scipy.linalg import expm

import brackets
import rotations
from brackets import de


def ladder(n):
    """Absteiger a auf den Niveaus 0 … n − 1: a|k⟩ = √k |k − 1⟩."""
    return np.diag(np.sqrt(np.arange(1, n)), 1).astype(complex)


def quadratures(n):
    """Ort und Impuls aus dem Absteiger: x = (a + a†)/√2, p = (a − a†)/(i√2)."""
    a = ladder(n)
    return (a + a.conj().T) / np.sqrt(2), (a - a.conj().T) / (1j * np.sqrt(2))


# ----- Die Regel [a, a†] = 1 in endlicher Größe -----
def defect_frame(groessen):
    """Die Diagonale von [a, a†] für N Niveaus. Die Spur einer Klammer ist immer 0, die Spur der Einheitsmatrix
    ist N: Beides zugleich geht nicht, also muss ein Eintrag die übrigen ausgleichen."""
    zeilen = {}
    for n in groessen:
        a = ladder(n)
        k = brackets.comm(a, a.conj().T)
        x, p = quadratures(n)
        falsch = np.abs(brackets.comm(x, p) - 1j * np.eye(n)) > 1e-12
        zeilen[n] = {"Diagonale von [a, a†]": f"{n - 1} mal {de(k[0, 0].real, 'g')}, dann {de(k[-1, -1].real, 'g')}",
                     "Spur": de(np.trace(k).real + 0.0, "g"), "Einträge außerhalb der Diagonale": int((np.abs(k - np.diag(np.diag(k))) > 1e-12).sum()),
                     "falsche Einträge in [x, p] = i": int(falsch.sum())}
    return pd.DataFrame(zeilen).T.rename_axis("Niveaus N")


def spectrum_text(n):
    """Energien von H = (p² + x²)/2 in N Niveaus gegen k + ½, und die Unschärfe im Grundzustand."""
    x, p = quadratures(n)
    h = (p @ p + x @ x) / 2
    energien = np.diag(h).real                                           # H ist in dieser Basis schon diagonal
    richtig = int((np.abs(energien - (np.arange(n) + 0.5)) < 1e-9).sum())
    grund = np.zeros(n)
    grund[0] = 1
    dx = np.sqrt((grund @ x @ x @ grund).real - (grund @ x @ grund).real ** 2)
    dp = np.sqrt((grund @ p @ p @ grund).real - (grund @ p @ grund).real ** 2)
    return (f"H = (p² + x²)/2 mit {n} Niveaus: {richtig} von {n} Energien sind k + ½, die oberste ist "
            f"{de(energien[-1], '.1f')} statt {de(n - 0.5, '.1f')}. "
            f"Grundzustand: Δx · Δp = {de(dx * dp, '.3f')}.")


def heisenberg3():
    """Die Heisenberg-Algebra aus 3×3-Matrizen: X, P und Z = [X, P]. Z vertauscht mit allem."""
    x, p, z = np.zeros((3, 3)), np.zeros((3, 3)), np.zeros((3, 3))
    x[0, 1], p[1, 2], z[0, 2] = 1, 1, 1
    return x, p, z


def nilpotent_values(skalen, seed=2):
    """Abstand von X + Y + ½[X, Y] zum exakten log(e^X e^Y), je Skala: für zwei zufällige Elemente der
    Heisenberg-Algebra und für zwei gleich große Elemente von so(3)."""
    rng = np.random.default_rng(seed)
    basis = heisenberg3()
    a = sum(c * m for c, m in zip(rng.normal(size=3), basis))
    b = sum(c * m for c, m in zip(rng.normal(size=3), basis))
    c, d = rotations.hat(rng.normal(size=3)), rotations.hat(rng.normal(size=3))
    c, d = c * np.abs(a).max() / np.abs(c).max(), d * np.abs(b).max() / np.abs(d).max()
    heis = [np.abs(brackets.bch(s * a, s * b, 2) - brackets.log_product(s * a, s * b)).max() for s in skalen]
    dreh = [np.abs(brackets.bch(s * c, s * d, 2) - brackets.log_product(s * c, s * d)).max() for s in skalen]
    return np.array(heis), np.array(dreh)


def nilpotent_facts(seed=2):
    """Warum die Heisenberg-Algebra einfach ist: Jede doppelte Klammer ist 0, also endet die BCH-Reihe nach der
    ersten Klammer. Der Preis: Diese Matrizen sind nicht antihermitesch, ihre Exponentiale also nicht unitär."""
    x, p, z = heisenberg3()
    basis = [x, p, z]
    doppelt = max(np.abs(brackets.comm(a, brackets.comm(b, c))).max() for a in basis for b in basis for c in basis)
    heis, dreh = nilpotent_values([0.3, 3.0], seed)
    return pd.Series({
        "größte doppelte Klammer [A, [B, C]]": de(doppelt, "g"),
        "e^X e^Y gegen e^(X + Y + ½[X, Y]), Skala 0,3": de(heis[0], ".1e"),
        "dasselbe bei Skala 3": de(heis[1], ".1e"),
        "zum Vergleich so(3), Skala 0,3": de(dreh[0], ".1e"),
        "X + Xᵀ, größter Eintrag (0 hieße: e^X ist unitär)": de(np.abs(x + x.T).max(), "g"),
        "Killing-Form, Vorzeichen der Eigenwerte": brackets.killing(basis)[1],
    }, name="Heisenberg-Algebra aus 3×3-Matrizen")


# ----- Verschiebungen und kohärente Zustände -----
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


def kerr(staerke, n):
    """exp(−iχ (a†a)²): Die Frequenz hängt von der Energie ab. Der Erzeuger ist nicht mehr quadratisch in x und p."""
    return np.diag(np.exp(-1j * staerke * np.arange(n) ** 2))


def kerr_state(alpha, staerke, n):
    """Kohärenter Zustand nach der Zeitentwicklung unter dem Kerr-Effekt. Bei χ = π/2 wird daraus eine Überlagerung
    der beiden kohärenten Zustände zu α und −α."""
    return kerr(staerke, n) @ displacement(alpha, n) @ vacuum(n)


def moments(zustand):
    """Mittelwerte und Kovarianzmatrix von (x, p) in einem Zustand."""
    x, p = quadratures(len(zustand))

    def mittel(op):
        return (zustand.conj() @ op @ zustand).real
    mx, mp = mittel(x), mittel(p)
    v = np.array([[mittel(x @ x) - mx * mx, mittel(x @ p + p @ x) / 2 - mx * mp],
                  [mittel(x @ p + p @ x) / 2 - mx * mp, mittel(p @ p) - mp * mp]])
    return np.array([mx, mp]), v


def coherent_facts(alpha, n, zeit=0.8, strecke=1.2):
    """Der kohärente Zustand D(α)|0⟩ und zwei Bewegungen, die von p und von H erzeugt werden."""
    zustand = displacement(alpha, n) @ vacuum(n)
    mittel, v = moments(zustand)
    k = np.arange(n)
    poisson = np.exp(-abs(alpha) ** 2) * abs(alpha) ** (2 * k) / np.array([math.factorial(i) for i in k], dtype=float)
    x, p = quadratures(n)
    verschoben = expm(-1j * strecke * p) @ zustand
    spaeter = rotate(zeit, n) @ zustand
    ziel = displacement(alpha * np.exp(-1j * zeit), n) @ vacuum(n)
    return pd.Series({
        "mittlere Zahl der Quanten": f"{de((np.abs(zustand) ** 2 * k).sum(), '.4f')} (|α|² = {de(abs(alpha) ** 2, '.4f')})",
        "Zahl der Quanten gegen Poisson, größte Abweichung": de(np.abs(np.abs(zustand) ** 2 - poisson).max(), ".1e"),
        "⟨x⟩": f"{de(mittel[0], '.4f')} (√2·Re α = {de(np.sqrt(2) * alpha.real, '.4f')})",
        "⟨p⟩": f"{de(mittel[1], '.4f')} (√2·Im α = {de(np.sqrt(2) * alpha.imag, '.4f')})",
        "Δx · Δp": de(np.sqrt(v[0, 0] * v[1, 1]), ".4f"),
        f"exp(−i·{de(strecke, 'g')}·p) verschiebt ⟨x⟩ um": de(moments(verschoben)[0][0] - mittel[0], ".4f"),
        f"exp(−iH·{de(zeit, 'g')}) dreht α um {de(zeit, 'g')}: Überlappung": de(abs(np.vdot(ziel, spaeter)), ".6f"),
    }, name=f"α = {de(alpha.real, 'g')} {'+' if alpha.imag >= 0 else '−'} {de(abs(alpha.imag), 'g')}i, {n} Niveaus")


def weyl_frame(alpha, beta, groessen):
    """Die Weyl-Relation D(α)D(β) = e^{i·Im(αβ̄)} D(α + β), geprüft am Grundzustand für wachsende Zahl von Niveaus.
    Vertauscht man die Reihenfolge, ändert sich nur die Phase: um 2·Im(αβ̄), die doppelte Fläche des Dreiecks aus
    α und β."""
    phase = (alpha * np.conj(beta)).imag
    zeilen = {}
    for n in groessen:
        v = vacuum(n)
        links = displacement(alpha, n) @ displacement(beta, n) @ v
        rechts = displacement(alpha + beta, n) @ v
        getauscht = displacement(beta, n) @ displacement(alpha, n) @ v
        zeilen[n] = {"Phase gemessen": de(float(np.angle(np.vdot(rechts, links))), ".4f"), "Im(αβ̄)": de(phase, ".4f"),
                     "|D(α)D(β)|0⟩ − e^{iφ}D(α + β)|0⟩|": de(np.linalg.norm(links - np.exp(1j * phase) * rechts), ".1e"),
                     "|D(α)D(β)|0⟩ − e^{2iφ}D(β)D(α)|0⟩|": de(np.linalg.norm(links - np.exp(2j * phase) * getauscht), ".1e")}
    return pd.DataFrame(zeilen).T.rename_axis("Niveaus N")


def weyl_errors(alpha, beta, groessen):
    """Nur die Abweichung von der Weyl-Relation je Zahl der Niveaus (für das Bild)."""
    phase = (alpha * np.conj(beta)).imag
    return np.array([np.linalg.norm(displacement(alpha, n) @ displacement(beta, n) @ vacuum(n)
                                    - np.exp(1j * phase) * displacement(alpha + beta, n) @ vacuum(n)) for n in groessen])


# ----- Wellenfunktion und Wigner-Funktion -----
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


def wigner(zustand, xs, ps, breite=9.0, punkte=361):
    """Wigner-Funktion W(x, p) = (1/π) ∫ ψ̄(x + y) ψ(x − y) e^{2ipy} dy: eine Verteilung im Phasenraum, deren
    Randverteilungen |ψ(x)|² und |ψ(p)|² sind. Sie darf negativ werden. Gibt ein Feld (Zeile = p, Spalte = x)."""
    y = np.linspace(-breite, breite, punkte)
    dy = y[1] - y[0]
    kern = wavefunction(zustand, xs[:, None] + y[None, :]).conj() * wavefunction(zustand, xs[:, None] - y[None, :])
    return ((kern @ np.exp(2j * np.outer(ps, y)).T).real * dy / np.pi).T


def wigner_facts(zustaende, gitter=121, rand=6.0):
    """Je Zustand: Integral der Wigner-Funktion (muss 1 sein), ihr kleinster Wert und der Anteil negativer Fläche."""
    xs = np.linspace(-rand, rand, gitter)
    d = (xs[1] - xs[0]) ** 2
    zeilen = {}
    for name, z in zustaende.items():
        w = wigner(z, xs, xs)
        zeilen[name] = {"Integral": de(w.sum() * d, ".3f"), "kleinster Wert": de(round(w.min(), 3) + 0.0, ".3f"),
                        "negative Fläche": de(round(-w[w < 0].sum() * d, 3) + 0.0, ".3f")}
    return pd.DataFrame(zeilen).T
