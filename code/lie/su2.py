"""Notebook lie: die Gruppe SU(2) der Qubit-Gatter, ihr Verhältnis zu den Drehungen und ihre Darstellungen (Spin).

SU(2) sind die unitären 2×2-Matrizen mit Determinante 1. Ihre Erzeuger T_k = −iσ_k/2 haben dieselben Klammern wie
die Erzeuger der Drehungen, die Gruppe selbst ist aber doppelt so groß: U und −U geben dieselbe Drehung. Dieses
Modul bildet die Abbildung SU(2) → SO(3), baut die Matrizen zum Spin j aus den Leiteroperatoren, findet
Verflechtungen zwischen zwei Darstellungen (Lemma von Schur) und zerlegt das Produkt zweier Spins auf drei Wegen.
Schritte 5, 6 und 13. Keine Daten von außen.
"""
from fractions import Fraction

import numpy as np
import pandas as pd
from scipy.linalg import det, expm

import brackets
import rotations
from brackets import de

SIGMA = [np.array([[0, 1], [1, 0]], dtype=complex), np.array([[0, -1j], [1j, 0]]), np.array([[1, 0], [0, -1]], dtype=complex)]
T = [-0.5j * s for s in SIGMA]                       # Erzeuger: antihermitesch, Spur 0
NAMEN = ["T_x", "T_y", "T_z"]


def unitary(achse, grad):
    """U = exp(θ n·T) = cos(θ/2) · 1 − i sin(θ/2) · n·σ: das Gatter zur Drehung um die Achse n."""
    n = np.asarray(achse, dtype=float) / np.linalg.norm(achse)
    theta = np.radians(grad)
    return np.cos(theta / 2) * np.eye(2) - 1j * np.sin(theta / 2) * sum(c * s for c, s in zip(n, SIGMA))


def to_rotation(u):
    """Die Drehung zu einem Gatter: U dreht den Bloch-Vektor, R_ij = ½ Spur(σ_i U σ_j U†)."""
    return np.array([[0.5 * np.trace(si @ u @ sj @ u.conj().T).real for sj in SIGMA] for si in SIGMA])


def random_unitary(rng):
    """Zufälliges Element von SU(2) mit seiner Achse und seinem Winkel."""
    achse, grad = rng.normal(size=3), rng.uniform(0, 360)
    return unitary(achse, grad), achse, grad


def cover_facts(seed=1, paare=200):
    """SU(2) liegt zweifach über SO(3): gleiche Klammern, Produkte bleiben erhalten, U und −U fallen zusammen."""
    rng = np.random.default_rng(seed)
    f_t, f_l = brackets.structure_constants(T)[0], brackets.structure_constants(rotations.L)[0]
    gleich, produkt, vorzeichen = 0.0, 0.0, 0.0
    for _ in range(paare):
        (u, achse, grad), (w, _, _) = random_unitary(rng), random_unitary(rng)
        gleich = max(gleich, np.abs(to_rotation(u) - rotations.rotation(achse, grad)).max())
        produkt = max(produkt, np.abs(to_rotation(u @ w) - to_rotation(u) @ to_rotation(w)).max())
        vorzeichen = max(vorzeichen, np.abs(to_rotation(-u) - to_rotation(u)).max())

    def bei(grad):
        u = unitary((0, 0, 1), grad)
        return "−1" if np.allclose(u, -np.eye(2)) else "+1" if np.allclose(u, np.eye(2)) else "weder noch"
    return pd.Series({
        "Strukturkonstanten von T gegen die von L": de(np.abs(f_t - f_l).max(), ".1e"),
        "Φ(U) gegen die Drehung zu Achse und Winkel von U": de(gleich, ".1e"),
        "Φ(U₁U₂) − Φ(U₁)Φ(U₂), größter Eintrag": de(produkt, ".1e"),
        "Φ(−U) − Φ(U), größter Eintrag": de(vorzeichen, ".1e"),
        "U nach 360°": bei(360),
        "U nach 720°": bei(720),
    }, name=f"{paare} zufällige Paare")


# ----- Spin j: die Darstellungen -----
def spin(j):
    """Die Matrizen J_x, J_y, J_z zum Spin j in der Basis m = j, j − 1, …, −j, gebaut aus den Leiteroperatoren
    J₊|m⟩ = √(j(j+1) − m(m+1)) |m+1⟩."""
    d = int(round(2 * j + 1))
    m = j - np.arange(d)
    plus = np.zeros((d, d), dtype=complex)
    for k in range(1, d):
        plus[k - 1, k] = np.sqrt(j * (j + 1) - m[k] * (m[k] + 1))
    minus = plus.conj().T
    return [(plus + minus) / 2, (plus - minus) / 2j, np.diag(m).astype(complex)]


def bruch(j):
    """Spin als Text: 1/2, 1, 3/2."""
    return str(Fraction(j).limit_denominator(2))


def spin_frame(werte):
    """Je Spin: Dimension, die Klammer, der Betrag des Drehimpulses und das Vorzeichen nach einer vollen Drehung."""
    zeilen = {}
    for j in werte:
        jx, jy, jz = spin(j)
        quadrat = jx @ jx + jy @ jy + jz @ jz
        voll = expm(-2j * np.pi * jz)
        zeilen[bruch(j)] = {"Dimension 2j + 1": len(jz), "[J_x, J_y] − iJ_z": de(np.abs(brackets.comm(jx, jy) - 1j * jz).max(), ".1e"),
                            "J² = j(j + 1)": de(quadrat[0, 0].real, "g") if np.allclose(quadrat, quadrat[0, 0] * np.eye(len(jz))) else "keine Zahl",
                            "Drehung um 360°": "+1" if np.allclose(voll, np.eye(len(jz))) else "−1" if np.allclose(voll, -np.eye(len(jz))) else "?"}
    return pd.DataFrame(zeilen).rename_axis("Spin j", axis=1)


def ladder_frame(oberste, stufen=6):
    """Die Leiter von oben nach unten, allein aus den Klammern: Mit [J₊, J₋] = 2J_z folgt für die Länge von
    J₋|m⟩ die Regel c(m) = c(m + 1) + 2m, und ganz oben ist c = 0. Die Leiter ist endlich, wenn c irgendwo genau 0
    wird; wird c negativ, gäbe es einen Zustand mit negativer Länge."""
    spalten = {}
    for oben in oberste:
        m, c, werte = oben, 0.0, []
        for _ in range(stufen):
            c = c + 2 * m
            werte.append("0 (Ende)" if abs(c) < 1e-9 else de(c, "g") + (" (unmöglich)" if c < 0 else ""))
            if c < 1e-9:
                break
            m -= 1
        spalten[f"oberstes m = {de(oben, 'g')}"] = werte + [""] * (stufen - len(werte))
    return pd.DataFrame(spalten, index=[f"|J₋|m⟩|² nach Stufe {k}" for k in range(1, stufen + 1)])


def intertwiners(erste, zweite, tol=1e-9):
    """Alle Matrizen V mit V·A_k = B_k·V für jedes k (Verflechtungen). Nach dem Lemma von Schur ist ihre Zahl die
    Vielfachheit, mit der eine irreduzible Darstellung in der anderen steckt. Gibt die Lösungen als Liste."""
    n, m = len(erste[0]), len(zweite[0])
    system = np.vstack([np.kron(a.T, np.eye(m)) - np.kron(np.eye(n), b) for a, b in zip(erste, zweite)])
    _, werte, vh = np.linalg.svd(system)
    werte = np.concatenate([werte, np.zeros(vh.shape[0] - len(werte))])
    return [vh[i].conj().reshape(n, m).T for i in range(len(werte)) if werte[i] < tol]


def vector_facts():
    """Spin 1 und die Drehungen des Raums sind dieselbe Darstellung in zwei Basen: Es gibt genau eine Verflechtung
    zwischen den Matrizen i·L_k und J_k, und sie ist unitär."""
    aus_l = [1j * m for m in rotations.L]
    loesungen = intertwiners(aus_l, spin(1))
    v = loesungen[0] / np.sqrt(np.abs(det(loesungen[0])) ** (2 / 3))       # auf Determinante vom Betrag 1 bringen
    rest = max(np.abs(v @ a @ v.conj().T - b).max() for a, b in zip(aus_l, spin(1)))
    return pd.Series({
        "Verflechtungen zwischen i·L und Spin 1": len(loesungen),
        "V unitär, größter Eintrag von V V† − 1": de(np.abs(v @ v.conj().T - np.eye(3)).max(), ".1e"),
        "V (i·L_k) V† − J_k, größter Eintrag": de(rest, ".1e"),
        "Verflechtungen zwischen Spin 1/2 und Spin 1": len(intertwiners(spin(0.5), spin(1))),
    }, name="Spin 1 = Vektoren im Raum")


def character(j, theta):
    """Charakter des Spins j: Spur der Drehung um den Winkel θ, Σ_m e^{−imθ} = sin((2j+1)θ/2) / sin(θ/2)."""
    m = j - np.arange(int(round(2 * j + 1)))
    return np.exp(-1j * np.outer(np.atleast_1d(theta), m)).sum(axis=1).real


def total(j1, j2):
    """Gesamtdrehimpuls zweier Spins: J_k ⊗ 1 + 1 ⊗ J_k."""
    a, b = spin(j1), spin(j2)
    return [np.kron(x, np.eye(len(b[0]))) + np.kron(np.eye(len(a[0])), y) for x, y in zip(a, b)]


def decompose(j1, j2):
    """Zerlegung von j1 ⊗ j2 aus den Eigenwerten von J² = J(J + 1): Jedes J trägt 2J + 1 gleiche Eigenwerte bei."""
    quadrat = sum(m @ m for m in total(j1, j2))
    werte = np.linalg.eigvalsh(quadrat)
    ergebnis = {}
    for w in werte:
        gesamt = round((np.sqrt(1 + 4 * w) - 1)) / 2                     # J aus J(J + 1), auf halbe Zahlen gerundet
        ergebnis[gesamt] = ergebnis.get(gesamt, 0) + 1
    return {g: n // int(round(2 * g + 1)) for g, n in sorted(ergebnis.items())}


def decompose_characters(j1, j2, punkte=4000):
    """Dieselbe Zerlegung aus den Charakteren: Vielfachheit von J = (1/π) ∫ χ₁ χ₂ χ_J sin²(θ/2) dθ über 0 … 2π.
    Das ist die Formel aus der Charaktertafel einer endlichen Gruppe, mit einem Integral statt einer Summe."""
    theta = (np.arange(punkte) + 0.5) * 2 * np.pi / punkte
    gewicht = np.sin(theta / 2) ** 2 * 2 / punkte                        # (1/π) · sin² · dθ
    produkt = character(j1, theta) * character(j2, theta)
    ergebnis = {}
    for doppelt in range(int(round(2 * (j1 + j2))) + 2):
        n = float((produkt * character(doppelt / 2, theta) * gewicht).sum())
        if abs(n) > 1e-6:
            ergebnis[doppelt / 2] = int(round(n))
    return ergebnis


def decompose_schur(j1, j2):
    """Dieselbe Zerlegung über Verflechtungen: Wie oft passt Spin J in das Produkt?"""
    produkt = total(j1, j2)
    ergebnis = {}
    for doppelt in range(int(round(2 * (j1 + j2))) + 1):
        n = len(intertwiners(spin(doppelt / 2), produkt))
        if n:
            ergebnis[doppelt / 2] = n
    return ergebnis


def clebsch_frame(paare):
    """Produkt zweier Spins zerlegt, auf drei Wegen. Erwartet (Clebsch-Gordan): jedes J von |j1 − j2| bis j1 + j2
    genau einmal."""
    def text(zerlegung):
        return " ⊕ ".join(bruch(g) if n == 1 else f"{n}·{bruch(g)}" for g, n in zerlegung.items())
    zeilen = {}
    for j1, j2 in paare:
        aus_j2 = decompose(j1, j2)
        zeilen[f"{bruch(j1)} ⊗ {bruch(j2)}"] = {
            "Dimension": int(round((2 * j1 + 1) * (2 * j2 + 1))), "aus J²": text(aus_j2),
            "aus Charakteren": text(decompose_characters(j1, j2)), "aus Verflechtungen": text(decompose_schur(j1, j2)),
            "Summe der 2J + 1": int(round(sum(n * (2 * g + 1) for g, n in aus_j2.items())))}
    return pd.DataFrame(zeilen).T.rename_axis("Produkt")


def singlet_text():
    """Zwei Spins 1/2: Der Zustand mit J = 0 ist der Singulett-Zustand, hier aus dem Eigenvektor von J² gelesen."""
    quadrat = sum(m @ m for m in total(0.5, 0.5))
    werte, vektoren = np.linalg.eigh(quadrat)
    v = vektoren[:, 0] / vektoren[:, 0][np.argmax(np.abs(vektoren[:, 0]))] / np.sqrt(2)
    namen = ["↑↑", "↑↓", "↓↑", "↓↓"]
    teile = [("− " if c.real < 0 else "+ ") + f"{de(abs(c.real), '.3f')}·|{n}⟩" for c, n in zip(v, namen) if abs(c) > 1e-9]
    teile[0] = teile[0].removeprefix("+ ").replace("− ", "−")
    return (f"Zwei Spins 1/2: J² hat die Eigenwerte {', '.join(de(w + 0.0, 'g') for w in np.round(werte, 9))}. Der Zustand mit "
            f"J = 0 ist {' '.join(teile)} (Singulett), die drei mit J(J + 1) = 2 bilden das Triplett.")


def interference_frame(spins, grad):
    """Die Intensität aus interference() als Tabelle: Zeile = Spin, Spalte = Drehwinkel."""
    return pd.DataFrame({f"{de(g, 'g')}°": [de(v + 0.0, ".2f") for v in np.round([interference(j, g)[0] for j in spins], 2)]
                         for g in grad}, index=[f"Spin {bruch(j)}" for j in spins]).rename_axis("Intensität")


def interference(j, grad):
    """Ein Strahl wird geteilt, eine Hälfte um den Winkel θ gedreht (um x, Spin anfangs entlang z), dann wieder
    überlagert. Intensität (1 + Re⟨ψ|U(θ)|ψ⟩)/2 für jeden Winkel. Bei halbzahligem Spin kehrt sie erst nach 720°
    zurück."""
    jx = spin(j)[0]
    werte, vektoren = np.linalg.eigh(jx)
    oben = vektoren.conj().T[:, 0]                                        # Zustand m = j in der Eigenbasis von J_x
    phasen = np.exp(-1j * np.outer(np.radians(np.atleast_1d(grad)), werte))
    return (1 + (phasen * np.abs(oben) ** 2).sum(axis=1).real) / 2
