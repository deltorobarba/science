"""Notebook lie: vom harmonischen Oszillator zu den Gattern, und die Leiter der Grade.

Ein Gatter ist ein Exponential U = exp(−iGθ) eines hermiteschen Erzeugers G. Beim Oszillator sind die Erzeuger
Polynome in Ort Q und Impuls P, und ihr Grad entscheidet, was das Gatter kann: Grad 1 verschiebt, Grad 2 dreht und
quetscht, ab Grad 3 wird die Wirkung auf (Q, P) nichtlinear. Dieses Modul rechnet die Zeitentwicklung eines
kohärenten Zustands (Schritt 6), wendet exp(−isP), exp(isQ) und die Vierteldrehung auf ein Wellenpaket an und
vergleicht die Vierteldrehung mit der Fourier-Transformation (Schritt 7), baut auf einem Gitter aus d Punkten Shift
und Clock als Exponentiale von Impuls und Ort und rechnet den Oszillator auf dem Gitter (Schritt 8). Für die Leiter
(Schritt 9) bestimmt es den Grad von Klammern: Polynome in x und p mit der Regel p·x = x·p − i (genau gerechnet).
Dazu die Stufen der Clifford-Hierarchie für diagonale Gatter und die Größen zur Simulation.
Keine Daten von außen.
"""
import math

import numpy as np
import pandas as pd
from scipy.linalg import expm

import clifford
import oscillator
import weyl
from brackets import de


# ----- Schritt 6: der Oszillator und seine Zeitentwicklung -----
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


# ----- Schritt 7: Gatter als Exponentiale der Erzeuger P, Q und H -----
def densities(zustand, werte):
    """Ortsverteilung |ψ(x)|² und Impulsverteilung |ψ̃(p)|² an denselben Stellen. Die Wellenfunktion im Impuls ist
    die Fourier-Transformierte; sie entsteht aus der Vierteldrehung des Zustands."""
    viertel = oscillator.rotate(np.pi / 2, len(zustand)) @ zustand
    return np.abs(oscillator.wavefunction(zustand, werte)) ** 2, np.abs(oscillator.wavefunction(viertel, werte)) ** 2


def three_gates(n, strecke, stoss):
    """Die drei Gatter des Schritts: Name, Erzeuger G, Wirkung U†(Q, P)U und Matrix auf n Niveaus."""
    q, p = oscillator.quadratures(n)
    return [(f"exp(−i·{de(strecke, 'g')}·P)", "P (Impuls)", "Q → Q + s: verschiebt den Ort", expm(-1j * strecke * p)),
            (f"exp(i·{de(stoss, 'g')}·Q)", "Q (Ort)", "P → P + s: stößt den Impuls", expm(1j * stoss * q)),
            ("exp(−i·π/2·H)", "H = ½(P² + Q²)", "Q → P, P → −Q: Vierteldrehung", np.exp(-1j * np.pi / 4) * oscillator.rotate(np.pi / 2, n))]


def gate_frame(alpha, n, strecke=1.2, stoss=0.8, r=0.5):
    """Mittelwerte und Breiten von Ort und Impuls vor und nach den drei Gattern. P verschiebt nur den Ort, Q nur den
    Impuls; die Vierteldrehung tauscht Mittelwerte und Breiten."""
    zustand = packet(alpha, n, r)

    def zeile(z, erzeuger, wirkung):
        (mq, mp), v = oscillator.moments(z)
        return {"Erzeuger G": erzeuger, "Wirkung": wirkung, "⟨Q⟩": de(mq + 0.0, ".3f"), "⟨P⟩": de(mp + 0.0, ".3f"),
                "Breite ΔQ": de(np.sqrt(v[0, 0]), ".3f"), "Breite ΔP": de(np.sqrt(v[1, 1]), ".3f")}
    zeilen = {"Startzustand": zeile(zustand, "–", "–")}
    for name, erzeuger, wirkung, u in three_gates(n, strecke, stoss):
        zeilen[name] = zeile(u @ zustand, erzeuger, wirkung)
    tabelle = pd.DataFrame(zeilen).T
    tabelle.index.name = "Gatter U = exp(−iGθ)"
    return tabelle


def fourier_text(alpha, n, r=0.5, rand=14.0, punkte=5601):
    """Die Vierteldrehung exp(−i(π/2)·a†a) ist die Fourier-Transformation: Vergleich mit dem Fourier-Integral."""
    zustand = packet(alpha, n, r)
    xs, us = np.linspace(-rand, rand, punkte), np.linspace(-5, 5, 41)
    psi = oscillator.wavefunction(zustand, xs)
    fourier = np.array([np.trapz(psi * np.exp(-1j * u * xs), xs) for u in us]) / np.sqrt(2 * np.pi)
    viertel = oscillator.wavefunction(oscillator.rotate(np.pi / 2, n) @ zustand, us)
    halb = oscillator.wavefunction(oscillator.rotate(np.pi, n) @ zustand, us)
    ganz = oscillator.rotate(2 * np.pi, n) @ zustand
    return (f"Vierteldrehung exp(−i·π/2·a†a) gegen das Fourier-Integral von ψ: größte Abweichung {de(np.abs(fourier - viertel).max(), '.0e')}. "
            f"Zwei Vierteldrehungen geben ψ(−x) (Abweichung {de(np.abs(halb - oscillator.wavefunction(zustand, -us)).max(), '.0e')}), "
            f"vier geben ψ (Abweichung {de(np.abs(ganz - zustand).max(), '.0e')}).")


# ----- Schritt 8: Ort, Impuls und Oszillator auf einem Gitter aus d Punkten -----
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


# ----- Schritt 8: Shift und Clock als Exponentiale von Impuls und Ort -----
def lattice_text(d):
    """Shift und Clock auf d Gitterpunkten gegen die Exponentiale von Impuls und Ort, dazu Weyl-Relation und Fourier."""
    q, p, x, z, f, a = lattice(d)
    exponential = max(np.abs(x - expm(-1j * a * p)).max(), np.abs(z - expm(1j * a * q)).max())
    regel = max(np.abs(z @ x - np.exp(1j * a * a) * x @ z).max(), np.abs(f.conj().T @ z @ f - x).max())
    return (f"Gitter aus d = {d} Punkten im Abstand a = √(2π/d) = {de(a, '.4f')}: X − e^(−iaP) und Z − e^(iaQ) haben höchstens "
            f"den Eintrag {de(exponential, '.0e')}. ZX = ζXZ mit ζ = e^(ia²) = e^(2πi/{d}) und X = F†ZF gelten bis {de(regel, '.0e')}.")


def kinetic_text(d, niveaus=3):
    """Die Energieterme auf dem Gitter: Hüpfen (2 − X − X†)/a² gegen P², und die Niveaus des Gitter-Oszillators."""
    a = lattice(d)[5]
    huepfen = (2 - 2 * np.cos(a * a)) / a ** 2                           # Eigenwert beim kleinsten Impuls p = a
    werte, _, vertauscht = harper_levels(d, niveaus)
    return (f"d = {d}: (2 − X − X†)/a² hat beim kleinsten Impuls p = a den Eigenwert {de(huepfen, '.4f')}, P² hat dort {de(a * a, '.4f')}. "
            f"Der Oszillator auf dem Gitter, ½[(2 − X − X†) + (2 − Z − Z†)]/a², hat die untersten Niveaus "
            f"{'; '.join(de(w, '.3f') for w in werte)} (im Kontinuum {'; '.join(de(k + 0.5, '.1f') for k in range(niveaus))}) "
            f"und vertauscht mit der Fourier-Matrix F (größter Eintrag von FH − HF: {de(vertauscht, '.0e')}).")


def qubit_text():
    """d = 2: Shift und Clock sind die Paulis X und Z, die Fourier-Matrix ist das Hadamard-Gatter, τXZ ist Y."""
    x, z, _ = weyl.clock_shift(2)
    paulis = max(np.abs(x - clifford.PAULI["X"]).max(), np.abs(z - clifford.PAULI["Z"]).max())
    hadamard = np.abs(weyl.fourier(2) - clifford.H).max()
    y = np.abs(weyl_point(1, 1, 2) - clifford.PAULI["Y"]).max()
    return (f"d = 2 (Qubit): Shift und Clock sind die Paulis X und Z (Abweichung {de(paulis, '.0e')}), die Fourier-Matrix ist das "
            f"Hadamard-Gatter ({de(hadamard, '.0e')}), und die Verschiebung um den Gitterpunkt (1, 1) ist τXZ = iXZ = Y ({de(y, '.0e')}).")


# ----- Schritt 9: Welche Lie-Algebra erzeugt eine Menge von Erzeugern? -----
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
            "Nur bis Grad 2 bleibt man unter sich.")


# ----- Schritt 9, zweites Paar: Stufen der Clifford-Hierarchie und Kosten -----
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


def simulation_text(qubits=(1, 2, 3), gross=50, t=100, exponent=0.396):
    """Größen zur Simulation als Text: Zahl der Clifford-Gatter bis auf Paulis und Phase, Bits des Tableaus gegen
    Amplituden des Zustandsvektors, und die Zahl der Stabilizer-Zustände für t Gatter T (etwa 2^(0,396·t); Qassim,
    Pashayan, Gosset 2021)."""
    ordnungen = "; ".join(f"{clifford.sp_order(n):,}".replace(",", " ") for n in qubits)
    mantisse, zehner = f"{2 ** (exponent * t):.0e}".split("e")
    bits = f"{2 * gross * (2 * gross + 1):,}".replace(",", " ")
    return (f"Clifford-Gatter bis auf Paulis und Phase, |Sp(2n, 2)|, für n = {', '.join(str(n) for n in qubits)}: {ordnungen} "
            f"(etwa 2^(2n² + n)). Für {gross} Qubits hat das Tableau {bits} Bits, der Zustandsvektor 2^{gross} Amplituden. "
            f"{t} Gatter T kosten etwa 2^{de(exponent * t, '.1f')} ≈ {mantisse}·10^{int(zehner)} Stabilizer-Zustände statt 2^{t}.")
