"""Notebook lie: Gauß-Zustände und symplektische Matrizen über den reellen Zahlen.

Ein Hamiltonian, der in x und p höchstens quadratisch ist (Drehung im Phasenraum, Quetschen, Strahlteiler),
bewegt die Operatoren linear: (x, p) ↦ S·(x, p) mit einer Matrix S, die die Vertauschungsregel erhält
(S Ω Sᵀ = Ω, symplektisch). Ein Gauß-Zustand ist durch Mittelwerte und Kovarianzmatrix festgelegt und bleibt
dabei einer. Dieses Modul rechnet solche Zustände mit kleinen Matrizen und prüft sie gegen die Rechnung mit vielen
Niveaus aus dem Modul oscillator. Das ist die kontinuierliche Fassung von Clifford-Gattern und Tableau. Schritt 11.
Keine Daten von außen.
"""
import numpy as np
import pandas as pd
from scipy.linalg import expm

import brackets
import oscillator
from brackets import de


def omega(moden=1):
    """Die symplektische Form für die Reihenfolge (x₁, p₁, x₂, p₂, …): [r_j, r_k] = i·Ω_jk."""
    return np.kron(np.eye(moden), np.array([[0.0, 1.0], [-1.0, 0.0]]))


# H = ½ rᵀ G r erzeugt die Bewegung dr/dt = Ω G r, also S(t) = exp(t·Ω G)
G_DREHEN = np.eye(2)                                   # H = (x² + p²)/2: der Oszillator selbst
G_QUETSCHEN = -np.array([[0.0, 1.0], [1.0, 0.0]])      # H = −(xp + px)/2
G_DRITTE = np.diag([1.0, -1.0])                        # H = (x² − p²)/2
ERZEUGER = [omega() @ g for g in (G_DREHEN, G_QUETSCHEN, G_DRITTE)]
NAMEN = ["K_dreh", "K_quetsch", "K_3"]


def rotation(winkel):
    """Drehung im Phasenraum um den Winkel φ (Zeitentwicklung des Oszillators)."""
    return expm(winkel * ERZEUGER[0])


def squeezing(r):
    """Quetschen: x wird um e^(−r) gestaucht, p um e^r gestreckt."""
    return expm(r * ERZEUGER[1])


def defect(s):
    """Größter Eintrag von S Ω Sᵀ − Ω (0 für eine symplektische Matrix)."""
    o = omega(len(s) // 2)
    return float(np.abs(s @ o @ s.T - o).max())


def algebra_facts():
    """Die Lie-Algebra sp(2, ℝ) der quadratischen Hamiltonians, verglichen mit so(3)."""
    k, zeichen = brackets.killing(ERZEUGER)
    werte = np.linalg.eigvals(ERZEUGER[1])
    return pd.Series({
        "Dimension, erzeugt aus Drehen und Quetschen": len(brackets.closure(ERZEUGER[:2])),
        "Jacobi-Identität, größter Rest": de(brackets.jacobi(ERZEUGER), ".1e"),
        "Killing-Form, Vorzeichen der Eigenwerte": zeichen + " (so(3): −−−)",
        "Eigenwerte des Erzeugers der Drehung": ", ".join(de(w.imag, "g") + "i" for w in sorted(np.linalg.eigvals(ERZEUGER[0]), key=lambda w: w.imag)),
        "Eigenwerte des Erzeugers des Quetschens": ", ".join(de(w.real, "g") for w in sorted(werte.real)),
        "S Ω Sᵀ − Ω für Drehung, Quetschen, Produkt": ", ".join(de(defect(s), ".0e") for s in (rotation(0.7), squeezing(0.8), rotation(0.7) @ squeezing(0.8))),
    }, name="sp(2, ℝ)")


def evolve(mittel, kovarianz, s, schub=None):
    """Ein Gauß-Zustand unter einer symplektischen Matrix und einer Verschiebung."""
    mittel = s @ mittel + (0 if schub is None else np.asarray(schub, dtype=float))
    return mittel, s @ kovarianz @ s.T


def prepare(r, winkel, alpha):
    """Grundzustand quetschen, drehen, verschieben: Mittelwerte und Kovarianz aus 2×2-Matrizen."""
    mittel, v = evolve(np.zeros(2), np.eye(2) / 2, squeezing(r))
    mittel, v = evolve(mittel, v, rotation(winkel))
    return evolve(mittel, v, np.eye(2), np.sqrt(2) * np.array([alpha.real, alpha.imag]))


def prepare_fock(r, winkel, alpha, n):
    """Derselbe Zustand als Vektor aus n Amplituden."""
    return oscillator.displacement(alpha, n) @ oscillator.rotate(winkel, n) @ oscillator.squeeze(r, n) @ oscillator.vacuum(n)


def compare_frame(r, winkel, alpha, n):
    """Dieselben fünf Zahlen auf zwei Wegen: aus n Amplituden und aus Matrizen der Größe 2."""
    m_fock, v_fock = oscillator.moments(prepare_fock(r, winkel, alpha, n))
    m_sym, v_sym = prepare(r, winkel, alpha)
    werte = {"⟨x⟩": (m_fock[0], m_sym[0]), "⟨p⟩": (m_fock[1], m_sym[1]), "Var x": (v_fock[0, 0], v_sym[0, 0]),
             "Var p": (v_fock[1, 1], v_sym[1, 1]), "Cov(x, p)": (v_fock[0, 1], v_sym[0, 1]),
             "det V (¼ = kleinste Unschärfe)": (np.linalg.det(v_fock), np.linalg.det(v_sym))}
    return pd.DataFrame({k: {f"aus {n} Amplituden": de(a, ".5f"), "aus 2×2-Matrizen": de(b, ".5f"), "Abstand": de(abs(a - b), ".0e")}
                         for k, (a, b) in werte.items()}).T


def two_mode(r):
    """Zwei-Moden-Quetscher exp(r(a†b† − ab)) als 4×4-Matrix: H = r(x₁p₂ + p₁x₂)."""
    g = np.zeros((4, 4))
    g[0, 3] = g[3, 0] = g[1, 2] = g[2, 1] = r
    return expm(omega(2) @ g)


def two_mode_facts(r, n=24):
    """Zwei verschränkte Oszillatoren (EPR-Paar): x₁ − x₂ und p₁ + p₂ werden zugleich scharf, jeder Oszillator
    allein wird unschärfer. Aus der 4×4-Matrix und aus n² Amplituden."""
    v = two_mode(r) @ (np.eye(4) / 2) @ two_mode(r).T
    diff, summe = np.array([1.0, 0, -1.0, 0]), np.array([0, 1.0, 0, 1.0])
    a = np.kron(oscillator.ladder(n), np.eye(n))
    b = np.kron(np.eye(n), oscillator.ladder(n))
    psi = expm(r * (a.conj().T @ b.conj().T - a @ b))[:, 0]               # auf den gemeinsamen Grundzustand angewendet
    x1, x2 = (a + a.conj().T) / np.sqrt(2), (b + b.conj().T) / np.sqrt(2)
    d = x1 - x2
    var_fock = (psi.conj() @ d @ d @ psi).real - (psi.conj() @ d @ psi).real ** 2
    return pd.Series({
        "S Ω Sᵀ − Ω": de(defect(two_mode(r)), ".0e"),
        "Var(x₁ − x₂) aus der 4×4-Matrix": de(diff @ v @ diff, ".5f"),
        f"Var(x₁ − x₂) aus {n * n} Amplituden": de(var_fock, ".5f"),
        "e^(−2r) (ohne Quetschen: 1)": de(np.exp(-2 * r), ".5f"),
        "Var(p₁ + p₂)": de(summe @ v @ summe, ".5f"),
        "Var x₁ für einen Oszillator allein": de(v[0, 0], ".5f") + f" (Grundzustand: {de(0.5, '.1f')})",
    }, name=f"zwei Moden, r = {de(r, 'g')}")


def ellipse(mittel, kovarianz, punkte=200):
    """Für das Bild: die Linie, auf der die Gauß-Verteilung auf e^(−1/2) ihres Maximums gefallen ist."""
    werte, vektoren = np.linalg.eigh(kovarianz)
    t = np.linspace(0, 2 * np.pi, punkte)
    kreis = np.array([np.cos(t), np.sin(t)])
    return mittel[:, None] + vektoren @ (np.sqrt(werte)[:, None] * kreis)


def dictionary():
    """Dieselbe Mathematik zweimal: Qubits mit Bits modulo 2, Oszillatoren mit reellen Zahlen."""
    zeilen = [
        ("Verschiebungen", "Paulis X^a Z^b", "Displacements D(α)"),
        ("Vertauschen kostet", "ein Vorzeichen (−1)^{x·z' + z·x'}", "eine Phase e^{2i·Im(αβ̄)}"),
        ("Gatter, die Verschiebungen erhalten", "Clifford: H, S, CNOT", "Gauß: Drehen, Quetschen, Strahlteiler"),
        ("ihre Wirkung auf die Verschiebungen", "Bitmatrix in Sp(2n, 2)", "reelle Matrix in Sp(2n, ℝ)"),
        ("Zustände, die dabei einfach bleiben", "Stabilizer-Zustand: 2n(2n + 1) Bits", "Gauß-Zustand: 2n + n(2n + 1) Zahlen"),
        ("was hinausführt", "T-Gatter", "Kerr-Effekt, kubische Phase"),
        ("klassisch simulierbar nach", "Gottesman und Knill (1998)", "Bartlett, Sanders, Braunstein, Nemoto (2002)"),
    ]
    return pd.DataFrame(zeilen, columns=["", "n Qubits", "n Oszillatoren"]).set_index("")
