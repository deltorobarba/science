"""Notebook analysis: Funktionalanalysis am Stab und am Oszillator.

Funktionen auf dem Stab [0, L] sind Vektoren eines Hilbertraums: Das Skalarprodukt ist ⟨f, g⟩ = ∫ f g dx, die Moden
der Wärmeleitung mit isolierten Enden bilden eine Orthonormalbasis e₀ = 1/√L, eₙ = √(2/L) cos(nπx/L). Dieses Modul
zerlegt eine Kastenfunktion in dieser Basis (Koeffizienten, Satz von Parseval, Teilsumme als beste Näherung,
Überschwingen am Sprung), baut den Operator d²/dx² als Matrix auf einem Gitter (Spektrum, größter Eigenwert,
Randterm der partiellen Integration, e^(tA) vorwärts und rückwärts) und prüft die Vertauschungsrelation [Q, P] = i:
an abgeschnittenen Matrizen des Oszillators, als Weyl-Relation der Exponentiale und an Clock und Shift.
Schritte 7 bis 9 des Notebooks. Keine Daten von außen.
"""
import numpy as np
import pandas as pd
from scipy.integrate import trapezoid
from scipy.linalg import expm

import oscillator                                    # oscillator und brackets: aus dem Ordner des Notebooks quotients
from brackets import comm, de
from diffeq import ROD_L

TIEF = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
HOCH = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


def _klein(wert):
    """Kleine Abweichung als Text mit einer geltenden Stelle. Werte an der Rundungsgrenze hängen vom Rechner ab und
    erscheinen deshalb nur als Schranke."""
    return "unter 1e-14" if wert < 1e-14 else de(wert, ".0e")


def _fach(wert):
    """Faktor als Text: bis 1000 mit drei geltenden Stellen, darüber als Zehnerpotenz."""
    if wert < 1000:
        return de(wert, ".3g")
    exponent = int(np.floor(np.log10(wert)))
    return de(wert / 10.0 ** exponent, ".1f") + "·10" + str(exponent).translate(HOCH)


# ----- Schritt 7: Funktionen als Vektoren (Skalarprodukt, Orthonormalbasis, Parseval, beste Näherung) -----
def box(x, kasten):
    """Kastenfunktion auf dem Stab: f = 1 zwischen a·L und b·L, sonst 0; kasten = (a, b) als Anteile der Länge L."""
    x = np.asarray(x, dtype=float)
    return ((x >= kasten[0] * ROD_L) & (x <= kasten[1] * ROD_L)).astype(float)


def cosine_basis(n_max, x):
    """Die ersten n_max Funktionen der Orthonormalbasis an den Orten x, als Zeilen: e₀ = 1/√L, eₙ = √(2/L) cos(nπx/L)."""
    x = np.atleast_1d(np.asarray(x, dtype=float))
    basis = np.sqrt(2.0 / ROD_L) * np.cos(np.outer(np.arange(n_max), x) * np.pi / ROD_L)
    basis[0] = 1.0 / np.sqrt(ROD_L)
    return basis


def inner(f, g, x):
    """Skalarprodukt ⟨f, g⟩ = ∫ f g dx zweier reeller Funktionen, gegeben durch ihre Werte auf dem Gitter x."""
    return float(trapezoid(f * g, x))


def box_coefficients(kasten, n_max):
    """Koeffizienten cₙ = ⟨eₙ, f⟩ der Kastenfunktion in geschlossener Form:
    c₀ = (b − a)·L/√L, cₙ = √(2/L) · (L/(nπ)) · (sin(nπb) − sin(nπa))."""
    a, b = kasten
    n = np.arange(1, n_max)
    return np.concatenate([[(b - a) * np.sqrt(ROD_L)], np.sqrt(2.0 / ROD_L) * ROD_L / (n * np.pi) * (np.sin(n * np.pi * b) - np.sin(n * np.pi * a))])


def partial_sum(koeffizienten, x):
    """Die Funktion Σ cₙ eₙ(x) zu den gegebenen Koeffizienten."""
    return np.asarray(koeffizienten) @ cosine_basis(len(koeffizienten), x)


def distance(kasten, koeffizienten, n=3000):
    """Abstand ‖f − Σ cₙ eₙ‖ zwischen Kasten und einer Summe von Basisfunktionen. Integriert wird getrennt links vom
    Kasten, im Kasten und rechts davon, weil der Integrand dort jeweils glatt ist."""
    grenzen = [0.0, kasten[0] * ROD_L, kasten[1] * ROD_L, ROD_L]
    summe = 0.0
    for k in range(3):
        if grenzen[k + 1] > grenzen[k]:
            x = np.linspace(grenzen[k], grenzen[k + 1], n + 1)
            summe += trapezoid((float(k == 1) - partial_sum(koeffizienten, x)) ** 2, x)
    return float(np.sqrt(summe))


def largest_mode(kasten, n_max):
    """Die Mode n ≥ 1 mit dem größten Betrag des Koeffizienten unter den ersten n_max."""
    return 1 + int(np.argmax(np.abs(box_coefficients(kasten, max(n_max, 2))[1:])))


def riemann_product(kasten, mode, punkte):
    """Skalarprodukt als Summe über ein Gitter aus punkte Zellen: Orte der Zellmitten, Werte von f und e, und
    Σ f(xᵢ) e(xᵢ) Δx."""
    dx = ROD_L / punkte
    x = (np.arange(punkte) + 0.5) * dx
    f, e = box(x, kasten), cosine_basis(mode + 1, x)[mode]
    return x, f, e, float(np.sum(f * e) * dx)


def overshoot(kasten, n_max, n=20001):
    """Größter Wert der Teilsumme aus n_max Moden über dem Wert 1 des Kastens (Überschwingen am Sprung)."""
    x = np.linspace(0.0, ROD_L, n)
    return float(partial_sum(box_coefficients(kasten, n_max), x).max() - 1.0)


def best_approximation(kasten, terme, versuche=200, groesse=0.02, seed=3):
    """Fehler ‖f − f_N‖ der Teilsumme aus terme Moden und der kleinste und größte Fehler, wenn man ihre Koeffizienten
    zufällig ändert (jeden um höchstens groesse)."""
    c = box_coefficients(kasten, terme)
    rng = np.random.default_rng(seed)
    andere = [distance(kasten, c + rng.uniform(-groesse, groesse, terme), n=600) for _ in range(versuche)]
    return distance(kasten, c), min(andere), max(andere)


def basis_text(kasten=(0.3, 0.6), terme=16):
    """Fünf Zeilen: Orthonormalität der Basis, ein Koeffizient als Integral, Parseval, die beste Näherung und das
    Überschwingen am Sprung."""
    x = np.linspace(0.0, ROD_L, 4001)
    basis = cosine_basis(terme, x)
    gram = np.array([[inner(basis[m], basis[n], x) for n in range(terme)] for m in range(terme)])
    mode = largest_mode(kasten, terme)
    name = str(mode).translate(TIEF)
    c = box_coefficients(kasten, 2000)
    norm2 = (kasten[1] - kasten[0]) * ROD_L
    innen = np.linspace(kasten[0] * ROD_L, kasten[1] * ROD_L, 4001)
    integral = inner(np.ones_like(innen), cosine_basis(mode + 1, innen)[mode], innen)
    fehler, kleinster, groesster = best_approximation(kasten, terme)
    anteil = lambda n: de(100 * float(np.sum(c[:n] ** 2)) / norm2, ".2f") + " %"
    return "\n".join([
        f"Basis: größte Abweichung von ⟨eₘ, eₙ⟩ = δₘₙ für m, n < {terme}: {_klein(float(np.abs(gram - np.eye(terme)).max()))}.",
        f"Kasten f = 1 von {de(kasten[0], 'g')}·L bis {de(kasten[1], 'g')}·L: c{name} = ⟨e{name}, f⟩ = {de(c[mode], '.4f')} aus der Formel, "
        f"{de(integral, '.4f')} als Integral auf dem Gitter.",
        f"Parseval: ‖f‖² = {de(norm2, '.4f')}. Σ cₙ² der ersten {terme} Moden gibt {anteil(terme)} davon, der ersten {4 * terme} "
        f"{anteil(4 * terme)}, der ersten 2000 {anteil(2000)}.",
        f"Beste Näherung: ‖f − f_N‖ = {de(fehler, '.4f')} mit N = {terme}; 200 zufällige Änderungen der Koeffizienten geben "
        f"{de(kleinster, '.4f')} bis {de(groesster, '.4f')}.",
        "Überschwingen am Sprung: " + ", ".join(f"{de(overshoot(kasten, n), '.3f')} (N = {n})" for n in (terme, 4 * terme, 16 * terme)) + ".",
    ])


# ----- Schritt 8: Operatoren (Matrix von d²/dx², Spektrum, Randterm, e^(tA) vorwärts und rückwärts) -----
def grid_laplacian(n, rand="isoliert"):
    """Matrix von d²/dx² auf n Zellen der Breite Δx = L/n, Werte in den Zellmitten: (T_{j+1} − 2T_j + T_{j−1})/Δx².
    Die Randbedingung steht in der ersten und letzten Zeile: 'isoliert' (kein Strom durch den Rand, Eckeintrag −1)
    oder 'fest' (T = 0 am Rand, Eckeintrag −3)."""
    mat = -2.0 * np.eye(n) + np.eye(n, k=1) + np.eye(n, k=-1)
    mat[0, 0] = mat[-1, -1] = -1.0 if rand == "isoliert" else -3.0
    return mat * (n / ROD_L) ** 2


def grid_spectrum(n, rand="isoliert"):
    """Eigenwerte der Gittermatrix, nach Betrag aufsteigend."""
    werte = np.linalg.eigvalsh(grid_laplacian(n, rand))
    return werte[np.argsort(np.abs(werte))]


def spectrum_frame(gitter=(10, 50, 200), alpha=0.15):
    """Je Gitter: Zellbreite, die drei Eigenwerte nach der 0, der größte Betrag eines Eigenwerts, 4/Δx² und die
    Schrittweite, bis zu der das Euler-Verfahren für T' = αAT stabil ist (h ≤ 2/(α |λ|max)). Letzte Zeile: der
    Operator selbst mit den Eigenwerten −(nπ/L)²."""
    zeilen = {}
    for n in gitter:
        werte = grid_spectrum(n)
        dx = ROD_L / n
        zeilen[f"{n} Zellen"] = [de(dx, ".4f"), de(werte[1], ".3f"), de(werte[2], ".3f"), de(werte[3], ".3f"),
                                 de(abs(werte[-1]), ".1f"), de(4.0 / dx ** 2, ".1f"), de(2.0 / (alpha * abs(werte[-1])), ".2g")]
    exakt = [de(-(k * np.pi / ROD_L) ** 2, ".3f") for k in (1, 2, 3)]
    zeilen["Operator d²/dx²"] = ["0"] + exakt + ["keine Schranke", "∞", "0"]
    return pd.DataFrame(zeilen, index=["Δx", "λ₁", "λ₂", "λ₃", "größtes |λ|", "4/Δx²", "Euler stabil bis h ="]).T


def growth(n_werte=(1, 5, 25), n=40001):
    """‖eₙ″‖ / ‖eₙ‖ für die Basisfunktionen eₙ, mit der zweiten Ableitung aus Differenzen auf einem feinen Gitter."""
    x = np.linspace(0.0, ROD_L, n)
    dx = x[1] - x[0]
    basis = cosine_basis(max(n_werte) + 1, x)
    aus = []
    for k in n_werte:
        zweite = (basis[k, 2:] - 2.0 * basis[k, 1:-1] + basis[k, :-2]) / dx ** 2
        aus.append(float(np.sqrt(trapezoid(zweite ** 2, x[1:-1]) / trapezoid(basis[k, 1:-1] ** 2, x[1:-1]))))
    return aus


def boundary_term(rand_g="isoliert", n=20001):
    """Für f = cos(πx/L) (isolierte Enden) und g = cos(2πx/L) (isoliert) oder g = sin(2πx/L) (fest):
    ⟨f, g″⟩ − ⟨f″, g⟩ als Integral und der Randterm [f g′ − f′ g] zwischen 0 und L."""
    x = np.linspace(0.0, ROD_L, n)
    k = np.pi / ROD_L
    f, f1, f2 = np.cos(k * x), -k * np.sin(k * x), -k ** 2 * np.cos(k * x)
    if rand_g == "isoliert":
        g, g1, g2 = np.cos(2 * k * x), -2 * k * np.sin(2 * k * x), -4 * k ** 2 * np.cos(2 * k * x)
    else:
        g, g1, g2 = np.sin(2 * k * x), 2 * k * np.cos(2 * k * x), -4 * k ** 2 * np.sin(2 * k * x)
    rand = f * g1 - f1 * g
    return inner(f, g2, x) - inner(f2, g, x), float(rand[-1] - rand[0]), inner(f, g, x)


def heat_flow(kasten, alpha, t, n_max, x=None):
    """e^(tA) auf dem Kasten für A = α d²/dx² mit isolierten Enden, gerechnet mit den ersten n_max Moden: Die Mode n
    bekommt den Faktor e^(−α (nπ/L)² t). Rückgabe: die Norm des Ergebnisses und, wenn x gegeben ist, seine Werte."""
    c = box_coefficients(kasten, n_max) * np.exp(-alpha * (np.arange(n_max) * np.pi / ROD_L) ** 2 * t)
    return float(np.sqrt(np.sum(c ** 2))), None if x is None else partial_sum(c, x)


def spectrum_text(kasten=(0.3, 0.6), alpha=0.15, zeit=0.05, moden=(8, 16, 32, 64)):
    """Drei Zeilen: Wachstum von ‖eₙ″‖, Randterm für zwei Paare von Funktionen, Norm von e^(tA) f vorwärts und
    rückwärts."""
    n_werte = (1, 5, 25)
    norm = float(np.sqrt((kasten[1] - kasten[0]) * ROD_L))
    gleich, rand_gleich, _ = boundary_term("isoliert")
    fremd, rand_fremd, produkt = boundary_term("fest")
    rueck = [heat_flow(kasten, alpha, -zeit, n)[0] / norm for n in moden]
    null = lambda wert: de(0.0 if abs(wert) < 5e-4 else wert, ".3f")
    return "\n".join([
        "Unbeschränkt: ‖eₙ″‖ / ‖eₙ‖ für n = " + ", ".join(map(str, n_werte)) + ": " + ", ".join(de(w, ".4g") for w in growth(n_werte))
        + " (Formel (nπ/L)²: " + ", ".join(de((k * np.pi / ROD_L) ** 2, ".4g") for k in n_werte) + ").",
        f"Randterm für f = cos(πx/L): mit g = cos(2πx/L) (beide isolierte Enden) ist ⟨f, g″⟩ − ⟨f″, g⟩ = {null(gleich)} und "
        f"[f g′ − f′ g] = {null(rand_gleich)}; mit g = sin(2πx/L) (feste Enden) {null(fremd)} und {null(rand_fremd)}, und ⟨f, g⟩ = {null(produkt)}.",
        f"e^(tA) auf dem Kasten: Vorwärts bis t = {de(zeit, 'g')} fällt die Norm auf das {de(heat_flow(kasten, alpha, zeit, 4000)[0] / norm, '.3f')}-Fache. "
        f"Rückwärts (t = −{de(zeit, 'g')}) wächst sie mit " + ", ".join(map(str, moden)) + " Moden auf das "
        + ", ".join(_fach(w) for w in rueck) + "-Fache.",
    ])


# ----- Schritt 9: [Q, P] = i (abgeschnittene Matrizen, Weyl-Relation, Clock und Shift) -----
def truncated_commutator(n):
    """Diagonale von −i [Q, P] für die Matrizen des Oszillators auf n Niveaus: (1, …, 1, −(n − 1)) statt (1, …, 1)."""
    q, p = oscillator.quadratures(n)
    return np.real(np.diag(-1j * comm(q, p)))


def operator_norm(mat):
    """Operatornorm: der größte Faktor, um den die Matrix einen Vektor verlängert (größter Singulärwert)."""
    return float(np.linalg.norm(mat, 2))


def position_norm(n):
    """‖Q‖ für den Ort auf n Niveaus: der größte Betrag eines Eigenwerts."""
    return float(np.abs(np.linalg.eigvalsh(oscillator.quadratures(n)[0])).max())


def weyl_error(n, a, b):
    """Abweichung von der Weyl-Relation e^(−iaP) e^(ibQ) = e^(−iab) e^(ibQ) e^(−iaP) auf n Niveaus: Norm der
    Differenz auf dem Grundzustand und als Operatornorm."""
    q, p = oscillator.quadratures(n)
    schieben, stossen = expm(-1j * a * p), expm(1j * b * q)
    differenz = schieben @ stossen - np.exp(-1j * a * b) * stossen @ schieben
    return float(np.linalg.norm(differenz[:, 0])), operator_norm(differenz)


def clock_shift(d):
    """Shift X|j⟩ = |j + 1 mod d⟩, Clock Z|j⟩ = ω^j |j⟩ und ω = e^(2πi/d)."""
    omega = np.exp(2j * np.pi / d)
    return np.roll(np.eye(d), 1, axis=0).astype(complex), np.diag(omega ** np.arange(d)), omega


def clock_shift_error(d):
    """Operatornorm von ZX − ωXZ."""
    shift, clock, omega = clock_shift(d)
    return operator_norm(clock @ shift - omega * shift @ clock)


def weyl_text(stufen=6, a=0.9, b=0.7, groessen=(6, 20, 60)):
    """Vier Zeilen: Kommutator der abgeschnittenen Matrizen, Wachstum der Norm, Weyl-Relation, Clock und Shift."""
    diagonale = truncated_commutator(stufen)
    fehler = [weyl_error(n, a, b) for n in groessen]
    dims = (2, 3, 8, 60)
    liste = ", ".join(map(str, groessen))
    return "\n".join([
        f"Auf {stufen} Niveaus: Diagonale von −i [Q, P] = (" + "; ".join(de(w, ".0f") for w in diagonale) + f"), Spur {de(abs(diagonale.sum()), '.0f')}.",
        f"Norm ‖Q‖ auf N = {liste} Niveaus: " + ", ".join(de(position_norm(n), ".2f") for n in groessen)
        + " (√(2N): " + ", ".join(de(float(np.sqrt(2 * n)), ".2f") for n in groessen) + ").",
        f"Weyl-Relation mit a = {de(a, 'g')}, b = {de(b, 'g')} auf N = {liste} Niveaus: Abweichung auf dem Grundzustand "
        + ", ".join(_klein(f0) for f0, _ in fehler) + "; als Operatornorm " + ", ".join(de(fn, ".2f") for _, fn in fehler) + ".",
        "Clock und Shift: ‖ZX − ωXZ‖ für d = " + ", ".join(map(str, dims)) + f": {_klein(max(clock_shift_error(d) for d in dims))}.",
    ])
