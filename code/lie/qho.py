"""Notebook lie: vom harmonischen Oszillator zu den Gattern, und die Leiter der Grade.

Ein Gatter ist ein Exponential U = exp(−iGθ) eines hermiteschen Erzeugers G. Beim Oszillator sind die Erzeuger
Polynome in Ort Q und Impuls P (in Schritt 7: x und p), und ihr Grad entscheidet, was das Gatter kann: Grad 1 verschiebt, Grad 2 dreht und
quetscht, ab Grad 3 wird die Wirkung auf (Q, P) nichtlinear. Dieses Modul prüft das an einem kohärenten Zustand,
zeigt, dass die Vierteldrehung des Oszillators die Fourier-Transformation ist, baut auf einem Gitter aus d Punkten
Shift und Clock als Exponentiale von Impuls und Ort und rechnet den Oszillator auf dem Gitter. Für die Leiter zählt
es, wie groß die Lie-Algebra wird, die eine Menge von Erzeugern unter der Klammer erzeugt: Polynome in x und p mit
der Regel p·x = x·p − i (genau gerechnet), Fermionen als Produkte von Majorana-Operatoren (Matrizen).
Dazu die Stufen der Clifford-Hierarchie für diagonale Gatter und die Größen zur Simulation.
Schritte 8 und 13. Keine Daten von außen.
"""
import itertools
import math

import numpy as np
import pandas as pd
from scipy.linalg import expm, sinm

import clifford
import oscillator
import su2
import weyl
from brackets import de


# ----- Schritt 8: Exponentiale der Erzeuger, geprüft an einem kohärenten Zustand -----
def _paar(werte):
    return f"({de(werte[0], '.3f')}; {de(werte[1], '.3f')})"


def gates(n, strecke, stoss, winkel, r, gamma):
    """Die fünf Gatter des Vergleichs: Name, Grad des Erzeugers, Matrix auf n Niveaus und Vorhersage für (⟨x⟩, ⟨p⟩)."""
    x, p = oscillator.quadratures(n)
    c, s = np.cos(winkel), np.sin(winkel)
    return [
        (f"exp(−i·{de(strecke, 'g')}·P)", 1, expm(-1j * strecke * p), lambda m, x2: (m[0] + strecke, m[1]), "Q → Q + s: Ort verschoben"),
        (f"exp(i·{de(stoss, 'g')}·Q)", 1, expm(1j * stoss * x), lambda m, x2: (m[0], m[1] + stoss), "P → P + s: Impuls gestoßen"),
        (f"exp(−i·{de(np.degrees(winkel), '.0f')}°·H)", 2, oscillator.rotate(winkel, n),
         lambda m, x2: (c * m[0] + s * m[1], c * m[1] - s * m[0]), "(Q, P) gedreht"),
        (f"Quetschen, r = {de(r, 'g')}", 2, oscillator.squeeze(r, n), lambda m, x2: (np.exp(-r) * m[0], np.exp(r) * m[1]),
         "Q gestaucht, P gestreckt"),
        (f"exp(−i·{de(gamma, 'g')}·Q³)", 3, expm(-1j * gamma * x @ x @ x), lambda m, x2: (m[0], m[1] - 3 * gamma * x2),
         "P → P − 3γQ²: nicht linear"),
    ]


def action_frame(alpha, n, strecke=1.2, stoss=0.8, winkel=np.pi / 2, r=0.5, gamma=0.05):
    """Was ein Gatter exp(−iGθ) mit den Mittelwerten (⟨x⟩, ⟨p⟩) eines kohärenten Zustands macht. Bis Grad 2 folgt das
    Ergebnis aus den Mittelwerten allein (lineare Abbildung), beim Grad 3 braucht man ⟨x²⟩."""
    zustand = oscillator.displacement(alpha, n) @ oscillator.vacuum(n)
    x, _ = oscillator.quadratures(n)
    mittel, _ = oscillator.moments(zustand)
    x2 = (zustand.conj() @ x @ x @ zustand).real
    zeilen = {}
    for name, grad, u, vorhersage, wirkung in gates(n, strecke, stoss, winkel, r, gamma):
        danach, _ = oscillator.moments(u @ zustand)
        nur_mittel = vorhersage(mittel, mittel[0] ** 2)                       # Rechnung nur mit ⟨x⟩ und ⟨p⟩
        zeilen[name] = {"Grad": grad, "Wirkung": wirkung, "(⟨Q⟩; ⟨P⟩) danach": _paar(danach),
                        "Vorhersage": _paar(vorhersage(mittel, x2)),
                        "nur aus ⟨Q⟩, ⟨P⟩": "dasselbe" if np.allclose(nur_mittel, vorhersage(mittel, x2)) else _paar(nur_mittel)}
    tabelle = pd.DataFrame(zeilen).T
    tabelle.index.name = f"Start (⟨Q⟩; ⟨P⟩) = {_paar(mittel)}"
    return tabelle


def fourier_facts(alpha, n, rand=14.0, punkte=5601):
    """Der Oszillator H = (x² + p²)/2 und seine Vierteldrehung exp(−i(π/2)·a†a): Sie ist die Fourier-Transformation."""
    zustand = oscillator.displacement(alpha, n) @ oscillator.vacuum(n)
    x, p = oscillator.quadratures(n)
    energien = np.linalg.eigvalsh((x @ x + p @ p) / 2)[:4]
    xs, us = np.linspace(-rand, rand, punkte), np.linspace(-5, 5, 41)
    psi = oscillator.wavefunction(zustand, xs)
    fourier = np.array([np.trapz(psi * np.exp(-1j * u * xs), xs) for u in us]) / np.sqrt(2 * np.pi)
    viertel = oscillator.wavefunction(oscillator.rotate(np.pi / 2, n) @ zustand, us)
    halb = oscillator.wavefunction(oscillator.rotate(np.pi, n) @ zustand, us)
    ganz = oscillator.rotate(2 * np.pi, n) @ zustand
    return pd.Series({
        "unterste Niveaus von H = (Q² + P²)/2": ", ".join(de(e, ".1f") for e in energien),
        "Vierteldrehung gegen Fourier-Integral von ψ": de(np.abs(fourier - viertel).max(), ".1e"),
        "zwei Vierteldrehungen gegen ψ(−x)": de(np.abs(halb - oscillator.wavefunction(zustand, -us)).max(), ".1e"),
        "vier Vierteldrehungen gegen ψ": de(np.abs(ganz - zustand).max(), ".1e"),
    }, name=f"{n} Niveaus")


# ----- Schritt 8, zweites Paar: dasselbe auf einem Gitter aus d Punkten -----
def lattice(d):
    """Gitter aus d Punkten im Abstand a = √(2π/d): Ort Q (diagonal), Impuls P = F Q F†, Shift X, Clock Z, die
    Fourier-Matrix F und a. Die Fläche einer Gitterzelle im Phasenraum ist a² = 2π/d."""
    x, z, _ = weyl.clock_shift(d)
    f = weyl.fourier(d)
    a = np.sqrt(2 * np.pi / d)
    j = np.arange(d)
    q = a * np.diag(((j + d // 2) % d) - d // 2).astype(complex)       # Plätze um 0 herum gezählt
    return q, f @ q @ f.conj().T, x, z, f, a


def weyl_point(q, p, d):
    """Verschiebung um den Gitterpunkt (q, p): D = τ^(qp) X^q Z^p mit der halben Phase τ = e^(iπ/d), τ² = ζ."""
    return np.exp(1j * np.pi * q * p / d) * weyl.operator(q, p, d)


def lattice_facts(d):
    """Shift und Clock sind die Exponentiale von Impuls und Ort; die Fourier-Matrix führt das eine in das andere über."""
    q, p, x, z, f, a = lattice(d)
    k = np.arange(-(d // 2), d - d // 2)
    huepfen = (2 - 2 * np.cos(a * a * k)) / a ** 2                       # Eigenwerte von (2 − X − X†)/a²
    eins = int(np.argmin(np.abs(k - 1)))
    hadamard = np.abs(weyl.fourier(2) - clifford.H).max()
    return pd.Series({
        "Gitterabstand a = √(2π/d)": de(a, ".4f"),
        "X − exp(−i·a·P), größter Eintrag": de(np.abs(x - expm(-1j * a * p)).max(), ".1e"),
        "Z − exp(i·a·Q), größter Eintrag": de(np.abs(z - expm(1j * a * q)).max(), ".1e"),
        "ZX − ζ·XZ mit ζ = e^(ia²), größter Eintrag": de(np.abs(z @ x - np.exp(1j * a * a) * x @ z).max(), ".1e"),
        "F† Z F − X, größter Eintrag": de(np.abs(f.conj().T @ z @ f - x).max(), ".1e"),
        "Spur von [Q, P] (i·d wäre nötig)": de(abs(np.trace(q @ p - p @ q)) + 0.0, ".1e"),
        "i(X − X†)/(2a) − sin(aP)/a, größter Eintrag": de(np.abs(1j * (x - x.conj().T) / (2 * a) - sinm(a * p) / a).max(), ".1e"),
        "(2 − X − X†)/a² beim kleinsten Impuls a": f"{de(huepfen[eins], '.4f')} (p² = {de(a * a, '.4f')})",
        "Fourier-Matrix für d = 2 gegen Hadamard": de(hadamard, ".1e"),
        "τ·XZ für d = 2 gegen Pauli Y": de(np.abs(weyl_point(1, 1, 2) - clifford.PAULI["Y"]).max(), ".1e"),
    }, name=f"d = {d}")


def harper(d):
    """Der Oszillator auf dem Gitter: p² wird (2 − X − X†)/a², x² wird (2 − Z − Z†)/a², zusammen mit dem Faktor 1/2."""
    _, _, x, z, _, a = lattice(d)
    return (2 * np.eye(d) - (x + x.conj().T) / 2 - (z + z.conj().T) / 2) / a ** 2


def harper_levels(d, niveaus):
    """Unterste Eigenwerte des Gitter-Oszillators und der Eigenwert der Fourier-Matrix auf jedem Eigenvektor."""
    h = harper(d)
    werte, vektoren = np.linalg.eigh(h)
    f = weyl.fourier(d)
    phasen = [np.vdot(vektoren[:, k], f @ vektoren[:, k]) for k in range(niveaus)]
    return werte[:niveaus], phasen, np.abs(f @ h - h @ f).max()


def _phase(c):
    for wert, name in ((1, "1"), (1j, "i"), (-1, "−1"), (-1j, "−i")):
        if abs(c - wert) < 1e-6:
            return name
    return "gemischt"


def harper_frame(groessen, niveaus=5):
    """Die Niveaus des Gitter-Oszillators nähern sich n + 1/2, und jeder Eigenvektor ist ein Eigenvektor der
    Fourier-Matrix: Sie vertauscht den kinetischen mit dem potentiellen Teil und lässt die Summe fest."""
    spalten = {"Oszillator: n + ½": [de(k + 0.5, ".1f") for k in range(niveaus)]}
    for d in groessen:
        werte, phasen, _ = harper_levels(d, niveaus)
        spalten[f"d = {d}"] = [de(w, ".3f") for w in werte]
    spalten[f"Eigenwert von F (d = {groessen[-1]})"] = [_phase(c) for c in phasen]
    tabelle = pd.DataFrame(spalten, index=[f"n = {k}" for k in range(niveaus)])
    return tabelle


def harper_text(d):
    _, _, vertauscht = harper_levels(d, 1)
    return (f"F H F† − H auf dem Gitter mit d = {d}: größter Eintrag {de(vertauscht, '.1e')}. Die Fourier-Matrix tauscht "
            "X + X† (kinetisch) gegen Z + Z† (potentiell); die Summe bleibt.")


# ----- Schritt 13: Welche Lie-Algebra erzeugt eine Menge von Erzeugern? -----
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


def _unabhaengig(vektoren, tol=1e-9):
    """Größte linear unabhängige Auswahl (über den komplexen Zahlen) aus einer Liste gleich langer Vektoren."""
    auswahl, orth = [], []
    for nummer, v in enumerate(vektoren):
        rest = np.array(v, dtype=complex)
        norm = np.linalg.norm(rest)
        if norm == 0:
            continue
        rest = rest / norm
        for o in orth:
            rest = rest - np.vdot(o, rest) * o
        if np.linalg.norm(rest) > tol:
            orth.append(rest / np.linalg.norm(rest))
            auswahl.append(nummer)
    return auswahl


def closure_rounds(erzeuger, klammer, vektor, runden):
    """Dimension des Raums nach 0, 1, 2, … Runden: In jeder Runde kommen alle Klammern von je zwei Elementen dazu.
    vektor macht aus einem Element und der Liste aller Elemente Koordinaten für den Test auf lineare Unabhängigkeit."""
    elemente = list(erzeuger)
    elemente = [elemente[i] for i in _unabhaengig([vektor(e, elemente) for e in elemente])]
    dimensionen = [len(elemente)]
    for _ in range(runden):
        kandidaten = elemente + [klammer(a, b) for a, b in itertools.combinations(elemente, 2)]
        elemente = [kandidaten[i] for i in _unabhaengig([vektor(e, kandidaten) for e in kandidaten])]
        dimensionen.append(len(elemente))
    return dimensionen


def _poly_vektor(f, alle):
    monome = sorted({m for g in alle for m in g})
    return [f.get(m, 0) for m in monome]


def boson_rounds(erzeuger, runden=3):
    return closure_rounds(erzeuger, commutator, _poly_vektor, runden)


def majoranas(moden):
    """2·moden Majorana-Operatoren als Pauli-Strings (Jordan-Wigner): γ_a γ_b + γ_b γ_a = 2δ_ab."""
    x, y, z = su2.SIGMA
    eins = np.eye(2, dtype=complex)

    def kette(faktoren):
        m = np.eye(1, dtype=complex)
        for f in faktoren:
            m = np.kron(m, f)
        return m
    liste = []
    for k in range(moden):
        for letzter in (x, y):
            liste.append(kette([z] * k + [letzter] + [eins] * (moden - k - 1)))
    return liste


def fermion_rounds(moden, mit_grad_4, runden=3):
    """Alle Produkte zweier Majoranas (Grad 2), wahlweise dazu ein Produkt von vieren (Grad 4)."""
    g = majoranas(moden)
    erzeuger = [g[a] @ g[b] for a, b in itertools.combinations(range(2 * moden), 2)]
    if mit_grad_4:
        erzeuger.append(1j * g[0] @ g[1] @ g[2] @ g[3])
    return closure_rounds(erzeuger, lambda a, b: a @ b - b @ a, lambda m, alle: m.ravel(), runden)


def _fermion_ergebnis(moden, runden):
    """Vergleich mit allen geraden Produkten von Majoranas außer der Identität und der Parität γ₁γ₂…γ₂ₙ."""
    if moden == 2:                                                      # γ₁γ₂γ₃γ₄ ist dann selbst die Parität
        return "die Parität vertauscht mit allem: nur 1 dazu"
    gerade = 2 ** (2 * moden - 1) - 2
    erreicht = fermion_rounds(moden, True, runden)[-1]
    if erreicht == gerade:
        return f"{erreicht} von {gerade}: alles Gerade außer 1 und Parität"
    return f"{erreicht} von {gerade} geraden Produkten, wächst noch"


def closure_frame(runden=3, moden=3):
    """Die Leiter als Rechnung: Erzeuger bis Grad 2 erzeugen eine kleine Lie-Algebra, die sich nach einer Runde nicht
    mehr ändert. Mit einem Erzeuger vom Grad 3 (Bosonen) oder 4 (Fermionen) wächst sie weiter."""
    x, p, xx, pp, xxx = poly((1, 0)), poly((0, 1)), poly((2, 0)), poly((0, 2)), poly((3, 0))
    faelle = [
        ("Oszillator: Q, P (Grad 1)", boson_rounds([x, p], runden), "schließt: Heisenberg-Algebra aus Q, P, 1"),
        ("Oszillator: Q², P² (Grad 2)", boson_rounds([xx, pp], runden), "schließt: sp(2, ℝ)"),
        ("Oszillator: Q, P, Q², P² (Grad ≤ 2)", boson_rounds([x, p, xx, pp], runden), "schließt: sp(2, ℝ) mit Heisenberg"),
        ("Oszillator: Q², P², Q³ (Grad 3 dazu)", boson_rounds([xx, pp, xxx], runden), "schließt nicht: wächst ohne Ende"),
        (f"Fermionen, {moden} Moden: alle γγ (Grad 2)", fermion_rounds(moden, False, runden), f"schließt: so({2 * moden})"),
        ("Fermionen: dazu γ₁γ₂γ₃γ₄ (Grad 4)", fermion_rounds(moden, True, runden), _fermion_ergebnis(moden, runden)),
    ]
    return pd.DataFrame({name: {"Dimension nach 0, 1, 2, … Runden von Klammern": ", ".join(str(d) for d in dims), "Ergebnis": ergebnis}
                         for name, dims, ergebnis in faelle}).T


def bracket_text():
    """Zwei Klammern zum Nachlesen: Grad 2 mit Grad 2 bleibt Grad 2, Grad 3 mit Grad 2 bleibt Grad 3, Grad 3 mit Grad 3 gibt Grad 4."""
    xx, pp, xxx, ppp = poly((2, 0)), poly((0, 2)), poly((3, 0)), poly((0, 3))
    return (f"Grad der Klammern: [Q², P²] hat Grad {degree(commutator(xx, pp))}, [Q³, P²] hat Grad {degree(commutator(xxx, pp))}, "
            f"[Q³, P³] hat Grad {degree(commutator(xxx, ppp))}. Eine Klammer von Grad a mit Grad b hat höchstens Grad a + b − 2: "
            "Nur bis Grad 2 bleibt man unter sich.")


# ----- Schritt 13, zweites Paar: Stufen der Clifford-Hierarchie und Kosten -----
def _ist_weyl(m, d):
    """Ist m bis auf eine Phase ein Weyl-Operator X^a Z^b?"""
    return any(abs(abs(np.trace(weyl.operator(a, b, d).conj().T @ m)) - d) < 1e-8 for a in range(d) for b in range(d))


def level(u, d, hoechste=4):
    """Stufe eines Gatters auf einem Qudit in der Clifford-Hierarchie: Stufe 1 sind die Weyl-Operatoren (Paulis),
    Stufe k die Gatter, die jeden Weyl-Operator auf ein Gatter der Stufe k − 1 abbilden. None: über der höchsten Stufe."""
    if _ist_weyl(u, d):
        return 1
    if hoechste == 1:
        return None
    stufen = [level(u @ weyl.operator(a, b, d) @ u.conj().T, d, hoechste - 1) for a, b in ((1, 0), (0, 1), (1, 1))]
    if hoechste > 3:                                                    # ab Stufe 3 keine Gruppe mehr: alle Operatoren prüfen
        stufen += [level(u @ weyl.operator(a, b, d) @ u.conj().T, d, hoechste - 1) for a in range(d) for b in range(d)]
    return None if any(s is None for s in stufen) else max(stufen) + 1


def hierarchy_frame(d=5, grade=(1, 2, 3, 4)):
    """Diagonale Gatter mit einer Phase, die ein Polynom im Platz k ist: Der Grad des Polynoms ist die Stufe der
    Hierarchie. Auf dem Qudit ζ^(k^g) (d prim und größer als g), auf dem Qubit die Reihe Z, S, T, √T."""
    k = np.arange(d)
    zeta = np.exp(2j * np.pi / d)
    namen = {1: "Z", 2: "S", 3: "T", 4: "√T"}
    hoch = {1: "k", 2: "k²", 3: "k³", 4: "k⁴"}
    zeilen = {}
    for g in grade:
        qudit = level(np.diag(zeta ** (k ** g)), d)
        qubit = level(np.diag([1, np.exp(1j * np.pi / 2 ** (g - 1))]), 2)
        zeilen[f"Grad {g}"] = {f"Qudit, d = {d}": f"|k⟩ → ζ^({hoch[g]})|k⟩: Stufe {qudit}",
                               "Qubit": f"{namen[g]} = diag(1, e^(iπ{'/' + str(2 ** (g - 1)) if g > 1 else ''})): Stufe {qubit}"}
    tabelle = pd.DataFrame(zeilen).T
    tabelle.index.name = "Phase als Polynom im Platz k"
    return tabelle


def hierarchy_text(d=3):
    """Warum die kubische Phase ein primes d ≥ 5 braucht: Für d = 3 ist k³ ≡ k, die Phase ζ^(k³) ist nur Z."""
    k = np.arange(d)
    zeta = np.exp(2j * np.pi / d)
    _, z, _ = weyl.clock_shift(d)
    x, y = clifford.PAULI["X"], clifford.PAULI["Y"]
    zweig = np.abs(clifford.T @ x @ clifford.T.conj().T - (x + y) / np.sqrt(2)).max()
    return (f"Für d = {d} ist ζ^(k³) − Z = {de(np.abs(np.diag(zeta ** (k ** 3)) - z).max() + 0.0, '.1e')} (k³ ≡ k modulo 3): Stufe "
            f"{level(np.diag(zeta ** (k ** 3)), d)}, keine kubische Phase. T X T† − (X + Y)/√2 = {de(zweig, '.1e')}: Aus einem Pauli werden zwei.")


def cost_frame(qubits=(1, 2, 3, 10, 50)):
    """Größen zur Simulation: Zahl der symplektischen Bitmatrizen (Clifford-Gatter bis auf Paulis und Phase), ihre
    Abschätzung 2^(2n² + n), Bits des Tableaus und Amplituden des Zustandsvektors."""
    zeilen = {}
    for n in qubits:
        ordnung = clifford.sp_order(n)
        zeilen[f"n = {n}"] = {"|Sp(2n, 2)|": f"{ordnung:,}".replace(",", " ") if ordnung < 10 ** 12 else f"2^{de(math.log2(ordnung), '.1f')}",
                              "Abschätzung 2^(2n² + n)": f"2^{2 * n * n + n}",
                              "Bits des Tableaus 2n(2n + 1)": f"{2 * n * (2 * n + 1):,}".replace(",", " "),
                              "Amplituden 2ⁿ": f"{2 ** n:,}".replace(",", " ") if n <= 30 else f"2^{n}"}
    return pd.DataFrame(zeilen).T


def magic_frame(t_gatter=(10, 20, 50, 100), exponent=0.396):
    """Kosten jenseits der Clifford-Gatter: Ein Zustand aus t Gattern T lässt sich als Summe von höchstens etwa
    2^(0,396·t) Stabilizer-Zuständen schreiben (Qassim, Pashayan, Gosset 2021); die Zahl der Qubits geht nur polynomial ein."""
    return pd.DataFrame({f"t = {t}": {"Stabilizer-Zustände, etwa 2^(0,396·t)": f"{2 ** (exponent * t):,.0f}".replace(",", " ") if exponent * t < 40
                                      else f"2^{de(exponent * t, '.1f')}",
                                      "zum Vergleich 2^t": f"{2 ** t:,}".replace(",", " ") if t <= 30 else f"2^{t}"}
                         for t in t_gatter}).T
