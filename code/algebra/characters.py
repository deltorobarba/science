"""Notebook algebra: Charaktere endlicher Gruppen und was sie über Matrizen mit Symmetrie sagen.

Eine Darstellung ordnet jedem Gruppenelement eine Matrix zu, ihr Charakter ist die Spur dieser Matrix. Dieses Modul
berechnet die Charaktertafel einer Gruppe aus ihrer Verknüpfungstafel (Verfahren von Burnside: gemeinsame
Eigenvektoren der Klassenmatrizen), zerlegt den Charakter einer Wirkung in irreduzible Anteile, mittelt eine Matrix
über eine Gruppe und liest die Vielfachheiten ihrer Eigenwerte ab. Für zyklische Gruppen ist die Charaktertafel die
diskrete Fourier-Transformation. Schritte 7 und 8 des Notebooks. Keine Daten von außen.
"""
import itertools

import numpy as np
import pandas as pd


# ----- Charaktertafel -----
def class_matrices(g):
    """Klassen und Klassenmatrizen: M[i][j, k] zählt die Paare (x aus Klasse i, y aus Klasse j) mit x·y = z für ein
    festes z aus Klasse k."""
    klassen = g.conjugacy_classes()
    wo = np.empty(g.order, dtype=int)
    for nr, klasse in enumerate(klassen):
        wo[klasse] = nr
    m = np.zeros((len(klassen),) * 3)
    for i, ci in enumerate(klassen):
        for k, ck in enumerate(klassen):
            z = ck[0]
            for x in ci:                                   # x·y = z  heißt  y = x⁻¹·z
                m[i, wo[g.table[g.inv[x], z]], k] += 1
    return klassen, m


def character_table(g, seed=0):
    """Charaktertafel: Zeile = irreduzible Darstellung, Spalte = Klasse, Eintrag = Spur der Matrix.

    Die Klassensummen vertauschen mit allem, wirken also in jeder irreduziblen Darstellung als Zahl. Diese Zahlen
    sind die gemeinsamen Eigenwerte der Klassenmatrizen; aus den Eigenvektoren folgen die Charaktere."""
    klassen, m = class_matrices(g)
    groesse = np.array([len(k) for k in klassen])
    rng = np.random.default_rng(seed)
    gemischt = np.tensordot(rng.normal(size=len(klassen)), m, axes=1)      # zufällige Mischung trennt die Eigenwerte
    _, vektoren = np.linalg.eig(gemischt)
    zeilen = []
    for w in vektoren.T:
        w = w / w[0]                                                        # Klasse des neutralen Elements auf 1
        dim = np.sqrt(g.order / (np.abs(w) ** 2 / groesse).sum())
        zeilen.append(np.round(dim * w / groesse, 9) + 0)
    zeilen.sort(key=lambda z: (round(z[0].real), [(-round(x.real, 6), -round(x.imag, 6)) for x in z]))
    return klassen, np.array(zeilen)


def orthogonality(g, klassen, tafel):
    """Zeilen der Tafel sind orthonormal, gewichtet mit den Klassengrößen. Gibt die größte Abweichung von der
    Einheitsmatrix und die Summe der Quadrate der Dimensionen (muss die Gruppenordnung sein)."""
    groesse = np.array([len(k) for k in klassen])
    produkt = (tafel * groesse) @ tafel.conj().T / g.order
    return float(np.abs(produkt - np.eye(len(tafel))).max()), int(round((tafel[:, 0].real ** 2).sum()))


def _zahl(x):
    """Ganze Zahlen ohne Komma, komplexe Einheitswurzeln mit zwei Stellen."""
    if abs(x.imag) < 1e-6:
        return str(int(round(x.real))) if abs(x.real - round(x.real)) < 1e-6 else f"{x.real:.2f}".replace(".", ",")
    if abs(x.real) < 1e-6 and abs(abs(x.imag) - 1) < 1e-6:
        return "i" if x.imag > 0 else "-i"
    return f"{x.real:.2f}{x.imag:+.2f}i".replace(".", ",")


def character_frame(g, klassen=None, tafel=None):
    """Die Tafel als Tabelle: Spalten = Klassen (ein Vertreter, davor die Größe), erste Spalte = Dimension."""
    if tafel is None:
        klassen, tafel = character_table(g)
    spalten = [f"{len(k)}× {g.names[k[0]]}" if len(k) > 1 else g.names[k[0]] for k in klassen]
    index = pd.Index([f"χ{str(i + 1).translate(str.maketrans('0123456789', '₀₁₂₃₄₅₆₇₈₉'))}" for i in range(len(tafel))],
                     name="Darstellung")
    return pd.DataFrame([[_zahl(x) for x in zeile] for zeile in tafel], index=index, columns=spalten)


def same_table(g, h):
    """Haben zwei Gruppen dieselbe Charaktertafel (bis auf die Reihenfolge von Zeilen und Klassen)?"""
    (kg, tg), (kh, th) = character_table(g), character_table(h)
    if tg.shape != th.shape:
        return False
    gg, gh = [len(k) for k in kg], [len(k) for k in kh]
    zeilen_g = sorted(tuple(np.round(z, 6)) for z in tg)
    zeilen_g = sorted(zeilen_g, key=lambda z: [(x.real, x.imag) for x in z])
    for perm in itertools.permutations(range(len(kh))):
        if [gh[i] for i in perm] == gg:
            zeilen_h = sorted((tuple(np.round(z[list(perm)], 6)) for z in th), key=lambda z: [(x.real, x.imag) for x in z])
            if np.allclose(zeilen_g, zeilen_h, atol=1e-6):
                return True
    return False


# ----- Eine Wirkung zerlegen -----
def permutation_character(perms, klassen):
    """Charakter einer Wirkung auf Punkten: die Zahl der Punkte, die ein Vertreter jeder Klasse festlässt."""
    return np.array([sum(i == x for i, x in enumerate(perms[k[0]])) for k in klassen], dtype=float)


def multiplicities(g, klassen, tafel, charakter):
    """Wie oft jede irreduzible Darstellung in einem Charakter steckt: das gewichtete Skalarprodukt mit jeder Zeile."""
    groesse = np.array([len(k) for k in klassen])
    werte = (tafel.conj() * groesse) @ charakter / g.order
    return np.round(werte.real).astype(int)


def decomposition_frame(g, perms):
    """Vorhersage für eine symmetrische Matrix auf den Punkten: je irreduzibler Darstellung, die m-mal vorkommt,
    m Eigenwerte, jeder so oft wie die Dimension."""
    klassen, tafel = character_table(g)
    m = multiplicities(g, klassen, tafel, permutation_character(perms, klassen))
    df = character_frame(g, klassen, tafel)
    df.insert(0, "Dimension", tafel[:, 0].real.round().astype(int))
    df.insert(1, "kommt vor", m)
    return df[["Dimension", "kommt vor"]]


def predicted_levels(g, perms):
    """Die vorhergesagten Vielfachheiten der Eigenwerte, sortiert (zum Beispiel [1, 1, 2])."""
    df = decomposition_frame(g, perms)
    return sorted(int(d) for d, m in zip(df["Dimension"], df["kommt vor"]) for _ in range(m))


# ----- Über die Gruppe mitteln -----
def permutation_matrix(perm):
    """Matrix P mit P[perm[i], i] = 1: schiebt den Eintrag von Punkt i auf Punkt perm[i]."""
    p = np.zeros((len(perm), len(perm)))
    p[list(perm), range(len(perm))] = 1
    return p


def random_symmetric(n, seed):
    """Zufällige symmetrische Matrix ohne jede Symmetrie der Punkte."""
    a = np.random.default_rng(seed).normal(size=(n, n))
    return (a + a.T) / 2


def symmetrize(matrix, perms):
    """Mittel über die Gruppe: (1/|G|) Summe von P M Pᵀ. Das Ergebnis vertauscht mit jeder Symmetrie."""
    return sum(permutation_matrix(p) @ matrix @ permutation_matrix(p).T for p in perms) / len(perms)


def commutes_with(matrix, perms):
    """Größte Abweichung von P M = M P über alle Symmetrien."""
    return float(max(np.abs(permutation_matrix(p) @ matrix - matrix @ permutation_matrix(p)).max() for p in perms))


def levels(matrix, tol=1e-8):
    """Eigenwerte einer symmetrischen Matrix, zusammengefasst: Liste von (Wert, Vielfachheit)."""
    werte = np.linalg.eigvalsh(matrix)
    gruppen = [[werte[0]]]
    for w in werte[1:]:
        if w - gruppen[-1][-1] < tol:
            gruppen[-1].append(w)
        else:
            gruppen.append([w])
    return [(float(np.mean(gr)), len(gr)) for gr in gruppen]


def degeneracy_frame(faelle, seed=1):
    """Für jeden Fall (Name -> (Gruppe, Permutationen)): Vielfachheiten der Eigenwerte einer zufälligen Matrix vor
    und nach dem Mitteln, daneben die Vorhersage aus der Charaktertafel."""
    zeilen = {}
    for name, (g, perms) in faelle.items():
        zufall = random_symmetric(len(perms[0]), seed)
        mittel = symmetrize(zufall, perms)
        zeilen[name] = {"Symmetrien": len(perms),
                        "vorher": ", ".join(str(v) for _, v in levels(zufall)),
                        "nach dem Mitteln": ", ".join(str(v) for v in sorted(v for _, v in levels(mittel))),
                        "Vorhersage": ", ".join(map(str, predicted_levels(g, perms))),
                        "freie Zahlen": independent_entries(perms)}
    return pd.DataFrame(zeilen).T


def independent_entries(perms):
    """Wie viele Einträge einer symmetrischen Matrix man nach dem Mitteln noch frei wählen kann: die Zahl der Bahnen
    der Gruppe auf den ungeordneten Paaren von Punkten."""
    n = len(perms[0])
    offen, bahnen = {(i, j) for i in range(n) for j in range(i, n)}, 0
    while offen:
        i, j = min(offen)
        offen -= {tuple(sorted((p[i], p[j]))) for p in perms}
        bahnen += 1
    return bahnen


# ----- Zyklische Gruppe und Fourier -----
def dft_matrix(n):
    """Die Matrix der diskreten Fourier-Transformation, wie numpy sie rechnet: exp(-2πi jk/n)."""
    return np.fft.fft(np.eye(n))


def dft_check(g):
    """Vergleicht die Charaktertafel einer zyklischen Gruppe mit der Fourier-Matrix: Jede Zeile der Tafel muss genau
    einmal als Zeile der Fourier-Matrix vorkommen. Gibt die Zahl der gefundenen Zeilen und die größte Abweichung."""
    klassen, tafel = character_table(g)
    tafel = tafel[:, np.argsort([k[0] for k in klassen])]
    f = dft_matrix(g.order)
    abstand = np.abs(tafel[:, None, :] - f[None, :, :]).max(axis=2)
    return len(set(abstand.argmin(axis=1))), float(abstand.min(axis=1).max())


def circulant_check(n, seed=1):
    """Über die Drehungen gemittelt wird jede Matrix zirkulant: Jede Zeile ist die vorige, um eins verschoben (eine
    Faltung). Ihre Eigenwerte sind die Fourier-Transformierte der ersten Spalte. Gibt die Matrix und die Abweichung."""
    drehungen = [tuple((i + k) % n for i in range(n)) for k in range(n)]
    mittel = symmetrize(random_symmetric(n, seed), drehungen)
    fourier = np.sort(np.fft.fft(mittel[:, 0]).real)
    return mittel, float(np.abs(fourier - np.linalg.eigvalsh(mittel)).max())


# ----- Schritt 7: Darstellungstheorie und Blockdiagonalisierung -----
def d4_block_basis():
    """Orthonormale Basiswechsel-Matrix U (Spalten = neue Basisvektoren auf den vier Ecken des Quadrats):
    v₁ = (1, 1, 1, 1)/2 (χ₁, 1D), v₂ = (1, −1, 1, −1)/2 (χ₃, 1D), v₃ = (1, 0, −1, 0)/√2 und v₄ = (0, 1, 0, −1)/√2
    (χ₅, 2D-Block). Alle acht Permutationsmatrizen von D₄ werden unter Uᵀ P U gleichzeitig blockdiagonal (1 + 1 + 2)."""
    s2 = 1 / np.sqrt(2)
    return np.array([[0.5, 0.5, s2, 0.0],
                     [0.5, -0.5, 0.0, s2],
                     [0.5, 0.5, -s2, 0.0],
                     [0.5, -0.5, 0.0, -s2]])


def block_diagonalize(g, basis):
    """Zu jedem Gruppenelement g: Permutationsmatrix P(g) und transformierte Matrix B(g) = Uᵀ P(g) U."""
    ps = [permutation_matrix(p) for p in g.perms]
    bs = [np.round(basis.T @ p @ basis, 10) + 0.0 for p in ps]
    return ps, bs


def representation_text(g, basis):
    """Prüft für alle Paare (a, b) die Darstellungsregel ρ(ab) = ρ(a)ρ(b), die Spur-Invarianz Tr(P) = Tr(Uᵀ P U) und
    dass alle Einträge außerhalb der Blöcke (1, 1, 2) über die ganze Gruppe verschwinden."""
    ps, bs = block_diagonalize(g, basis)
    n = g.order
    hom_ok = sum(np.allclose(bs[g.table[i, j]], bs[i] @ bs[j]) for i in range(n) for j in range(n))
    spur_ok = sum(np.isclose(np.trace(p), np.trace(b)) for p, b in zip(ps, bs))
    mask = np.ones((4, 4), dtype=bool)
    mask[0:1, 0:1] = mask[1:2, 1:2] = mask[2:4, 2:4] = False
    max_ausser = max(float(np.abs(b[mask]).max()) for b in bs)
    return (f"{g.name} auf 4 Ecken: ρ(ab) = ρ(a)ρ(b) für {hom_ok} von {n * n} Paaren, "
            f"Spur Tr(P) = Tr(UᵀPU) für {spur_ok} von {n} Elementen; "
            f"größter Eintrag außerhalb der Blöcke (1 + 1 + 2): {max_ausser:.0e}.")
