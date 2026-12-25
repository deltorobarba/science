"""Notebook quotients: von der Weyl-Algebra zu Qubit und Qudit.

Shift X und Clock Z auf d Zuständen erfüllen ZX = ζ·XZ mit ζ = e^(2πi/d) und X^d = Z^d = 1. Das ist die Relation
QP − PQ = i der Weyl-Algebra, geschrieben für die Exponentiale X = e^(−iℓP) und Z = e^(iℓQ) auf einem Gitter mit
ℓ² = 2π/d. Dieses Modul baut X und Z als Matrizen, prüft die Relationen, zählt die unabhängigen Monome XˢZᵗ und
bestimmt die Phase beim Vertauschen zweier Monome (Vergleich mit der antisymmetrischen Form ω). Für d = 2 prüft es
die Relationen der Clifford-Algebra, für n Qubits die Majorana-Operatoren nach Jordan und Wigner und am Oszillator
(endlich viele Niveaus) die Phase zwischen den beiden Reihenfolgen von Shift und Clock. Schritt 14. Keine Daten von außen.
"""
import itertools

import numpy as np
import pandas as pd
from scipy.linalg import expm

import oscillator
import quotients
from brackets import de

GENAU = 1e-9                                       # Schranke für "gleich" bei Matrizen aus Exponentialen
HOCH = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


def _ja(wahr):
    return "ja" if wahr else "nein"


def _komplex(z, fmt=".3f"):
    """Komplexe Zahl als Text; 1, −1, i, −i ohne Nachkommastellen, reelle Zahlen ohne Imaginärteil."""
    for wert, name in ((1, "1"), (-1, "−1"), (1j, "i"), (-1j, "−i")):
        if abs(z - wert) < 1e-12:
            return name
    if abs(z.imag) < 1e-12:
        return de(z.real + 0.0, fmt)
    return f"{de(z.real + 0.0, fmt)} {'+' if z.imag >= 0 else '−'} {de(abs(z.imag), fmt)}i"


# ----- Clock und Shift auf d Zuständen -----
def clock_shift(d):
    """Shift X|j⟩ = |j + 1 mod d⟩ und Clock Z|j⟩ = ζʲ|j⟩ als d×d-Matrizen, dazu ζ = e^(2πi/d)."""
    zeta = np.exp(2j * np.pi / d)
    return np.roll(np.eye(d), 1, axis=0).astype(complex), np.diag(zeta ** np.arange(d)), zeta


def lattice(d):
    """Die d² Gitterpunkte (s, t) der Monome XˢZᵗ in der Reihenfolge 1, X, X², …, Z, XZ, X²Z, …"""
    return [(s, t) for t in range(d) for s in range(d)]


def monomial(d, punkt):
    """Das Monom D_u = XˢZᵗ zum Gitterpunkt u = (s, t)."""
    x, z, _ = clock_shift(d)
    return np.linalg.matrix_power(x, punkt[0]) @ np.linalg.matrix_power(z, punkt[1])


def monomial_name(punkt):
    """Name des Monoms XˢZᵗ: 1, X, Z, XZ, X²Z, …"""
    teil = lambda buchstabe, k: "" if k == 0 else buchstabe if k == 1 else buchstabe + str(k).translate(HOCH)
    return (teil("X", punkt[0]) + teil("Z", punkt[1])) or "1"


def form(u, v, d):
    """Die antisymmetrische Form ω(u, v) = t·s' − s·t' modulo d für die Gitterpunkte u = (s, t) und v = (s', t')."""
    return (u[1] * v[0] - u[0] * v[1]) % d


def exchange(d):
    """Der Exponent k in D_u·D_v = ζᵏ·D_v·D_u für alle Paare von Monomen, an den Matrizen bestimmt. Gibt die Gitterpunkte,
    die Tafel der Exponenten und die Probe zurück, ob überall k = ω(u, v) gilt."""
    punkte, zeta = lattice(d), clock_shift(d)[2]
    tafel, probe = np.zeros((d * d, d * d), dtype=int), True
    for i, u in enumerate(punkte):
        for j, v in enumerate(punkte):
            links, rechts = monomial(d, u) @ monomial(d, v), monomial(d, v) @ monomial(d, u)
            phase = np.trace(links @ rechts.conj().T) / d      # links = Phase · rechts, rechts ist unitär
            tafel[i, j] = int(round(np.angle(phase) * d / (2 * np.pi))) % d
            probe = probe and np.allclose(links, zeta ** tafel[i, j] * rechts) and tafel[i, j] == form(u, v, d)
    return punkte, tafel, probe


def independent(d):
    """Rang der d² Monome XˢZᵗ als Vektoren: d², wenn sie eine Basis aller d×d-Matrizen sind."""
    return int(np.linalg.matrix_rank(np.array([monomial(d, u).ravel() for u in lattice(d)])))


def relations_frame(stufen=(2, 3, 4, 5, 8)):
    """Je Zahl d der Zustände: die Phase ζ, der Gitterabstand ℓ = √(2π/d), die Proben der Relationen und der Basis,
    und was nur für d = 2 gilt (hermitesch, Relationen der Clifford-Algebra). Die letzte Spalte zeigt den Grenzfall:
    (ζ − 1)/ℓ² geht für große d gegen i, den Kommutator QP − PQ."""
    namen, zeilen = {2: "d = 2 (Qubit)", 3: "d = 3 (Qutrit)"}, {}
    for d in stufen:
        x, z, zeta = clock_shift(d)
        eins = np.eye(d)
        relation = (np.allclose(z @ x, zeta * x @ z) and np.allclose(np.linalg.matrix_power(x, d), eins)
                    and np.allclose(np.linalg.matrix_power(z, d), eins))
        clifford = np.allclose(x @ x, eins) and np.allclose(z @ z, eins) and np.allclose(z @ x, -x @ z)
        zeilen[namen.get(d, f"d = {d}")] = {
            "Phase ζ = e^(2πi/d)": _komplex(zeta),
            "Gitterabstand ℓ": de(np.sqrt(2 * np.pi / d), ".2f"),
            "ZX = ζ·XZ, X^d = Z^d = 1": _ja(relation),
            "unabhängige Monome XˢZᵗ": f"{independent(d)} von {d * d}",
            "D_u·D_v = ζ^ω(u, v)·D_v·D_u": _ja(exchange(d)[2]),
            "X, Z hermitesch": _ja(np.allclose(x, x.conj().T) and np.allclose(z, z.conj().T)),
            "Clifford: X² = Z² = 1, ZX = −XZ": _ja(clifford),
            "(ζ − 1)/ℓ²": _komplex((zeta - 1) / (2 * np.pi / d), ".2f"),
        }
    return pd.DataFrame(zeilen).T


# ----- Weyl-Relation für Exponentiale, am Oszillator mit endlich vielen Niveaus -----
def weyl_phase(d, n):
    """Shift X = e^(−iℓP) und Clock Z = e^(iℓQ) am Oszillator mit n Niveaus und ℓ = √(2π/d). Vergleicht auf dem
    Grundzustand ZX mit ζ·XZ und das Produkt ZX mit dem einen Exponential e^(iℓQ − iℓP + iℓ²/2). Gibt die beiden
    größten Abweichungen zurück (0 bis auf Rundung, solange der Zustand weit unter dem obersten Niveau bleibt)."""
    q, p = oscillator.quadratures(n)
    ell = np.sqrt(2 * np.pi / d)
    x, z, grund = expm(-1j * ell * p), expm(1j * ell * q), oscillator.vacuum(n)
    zeta = np.exp(1j * ell ** 2)
    tausch = np.abs(z @ x @ grund - zeta * x @ z @ grund).max()
    eines = np.abs(z @ x @ grund - np.exp(1j * ell ** 2 / 2) * expm(1j * ell * (q - p)) @ grund).max()
    return tausch, eines


# ----- d = 2: Clifford-Algebra -----
def paulis():
    """Die Pauli-Matrizen X, Y, Z; X und Z sind Shift und Clock für d = 2, Y = i·XZ."""
    x, z, _ = clock_shift(2)
    return x, 1j * x @ z, z


def clifford_example(u, v):
    """Das Produkt u·v in der Clifford-Algebra Cl(2, 0) über a, b (Rechenkern aus Schritt 1) und dasselbe mit den
    Matrizen a = X, b = Z. Gibt das Element und die Probe zurück, ob beide Rechnungen übereinstimmen."""
    alg = quotients.clifford([1, 1], ("X", "Z"))
    produkt = alg.vektor(u) * alg.vektor(v)
    x, _, z = paulis()
    basis = {(): np.eye(2), (0,): x, (1,): z, (0, 1): x @ z}
    matrix = sum(complex(c) * basis[w] for w, c in produkt.teile.items())
    return produkt, np.allclose(matrix, (u[0] * x + u[1] * z) @ (v[0] * x + v[1] * z))


def majoranas(n):
    """Jordan und Wigner: 2n Operatoren auf n Qubits, γ₂ₖ₋₁ = Z…Z·Xₖ und γ₂ₖ = Z…Z·Yₖ (davor k − 1 Faktoren Z)."""
    x, y, z = paulis()
    eins, liste = np.eye(2), []
    for k in range(n):
        for pauli in (x, y):
            faktor = np.eye(1)
            for teil in [z] * k + [pauli] + [eins] * (n - k - 1):
                faktor = np.kron(faktor, teil)
            liste.append(faktor)
    return liste


def majorana_check(n):
    """Probe: Die 2n Operatoren antikommutieren paarweise und haben das Quadrat 1 (Relationen der Clifford-Algebra);
    der Rang ihrer 4ⁿ Produkte γ_S (S: Teilmenge der Nummern) ist 4ⁿ, wenn sie alle 2ⁿ×2ⁿ-Matrizen aufspannen."""
    g, eins = majoranas(n), np.eye(2 ** n)
    relation = all(np.allclose(g[a] @ g[b] + g[b] @ g[a], 2 * (a == b) * eins) for a in range(2 * n) for b in range(2 * n))
    produkte = []
    for k in range(2 * n + 1):
        for teilmenge in itertools.combinations(range(2 * n), k):
            m = eins.astype(complex)
            for a in teilmenge:
                m = m @ g[a]
            produkte.append(m.ravel())
    return relation, int(np.linalg.matrix_rank(np.array(produkte))), len(produkte)


# ----- Text zu Schritt 14 -----
def qudit_text(u, v, d=3, niveaus=80, qubits=3, grenzfall=(2, 8, 32, 128, 512)):
    """Die Proben zu Schritt 14 als Text: Weyl-Relation für Exponentiale am Oszillator, das Qubit als Clifford-Algebra
    (mit dem Beispiel u·v aus Schritt 2), ein Qudit mit d Zuständen, n Qubits nach Jordan und Wigner, der Grenzfall."""
    tausch, eines = weyl_phase(2, niveaus)
    x, y, z = paulis()
    eins = np.eye(2)
    produkt, gleich = clifford_example(u, v)
    clifford = (np.allclose(x @ x, eins) and np.allclose(z @ z, eins) and np.allclose(z @ x, -x @ z)
                and np.allclose(x @ z @ x @ z, -eins) and np.allclose(x @ z, -1j * y) and np.allclose(x @ y @ z, 1j * eins))
    xd, zd, zeta = clock_shift(d)
    summe = (xd + zd) @ (xd + zd)
    zahl = np.allclose(summe, summe[0, 0] * np.eye(d))
    formel = np.allclose(summe, xd @ xd + zd @ zd + (1 + zeta) * xd @ zd)
    invers = np.allclose(np.linalg.inv(xd), xd.conj().T) and np.allclose(xd.conj().T, np.linalg.matrix_power(xd, d - 1))
    relation, rang, anzahl = majorana_check(qubits)
    werte = ", ".join(_komplex((np.exp(2j * np.pi / k) - 1) / (2 * np.pi / k), ".3f") for k in grenzfall)
    return (f"Oszillator mit {niveaus} Niveaus, ℓ = √π: Auf dem Grundzustand ist Z·X = e^(iℓ²)·X·Z mit Z = e^(iℓQ) und X = e^(−iℓP): "
            f"{_ja(tausch < GENAU)}. Das Produkt ist ein einziges Exponential, Z·X = e^(iℓQ − iℓP + iℓ²/2): {_ja(eines < GENAU)}.\n"
            f"Qubit (d = 2): X² = Z² = 1, ZX = −XZ, (XZ)² = −1, XZ = −iY, XYZ = i·1: {_ja(clifford)}. Beispiel aus Schritt 2 mit "
            f"a = X, b = Z: (2X + Z)·(X + 2Z) = {produkt.text()}, als Matrizen dasselbe: {_ja(gleich)}.\n"
            f"Qudit (d = {d}): (X + Z)² = X² + Z² + (1 + ζ)·XZ: {_ja(formel)}; das ist ein Vielfaches der 1: {_ja(zahl)}. "
            f"X⁻¹ = X† = X{str(d - 1).translate(HOCH)}: {_ja(invers)}; X = X†: {_ja(np.allclose(xd, xd.conj().T))}.\n"
            f"{qubits} Qubits (Jordan und Wigner): Die {2 * qubits} Operatoren γ haben das Quadrat 1 und antikommutieren paarweise: "
            f"{_ja(relation)}. Von ihren {anzahl} Produkten sind {rang} linear unabhängig: alle {2 ** qubits}×{2 ** qubits}-Matrizen.\n"
            f"Grenzfall: (ζ − 1)/ℓ² für d = {', '.join(map(str, grenzfall))}: {werte}; der Grenzwert ist i, der Kommutator QP − PQ.")
