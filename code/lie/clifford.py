"""Notebook lie: die Clifford-Gruppe, also die Gatter, die Paulis auf Paulis abbilden.

Ein Pauli auf n Qubits ist bis auf das Vorzeichen ein Vektor aus 2n Bits (x | z). Ein Clifford-Gatter U bildet
jeden Pauli P auf einen Pauli U P U† ab; auf den Bitvektoren ist das eine 2n×2n-Matrix über GF(2), die erhält, ob
zwei Paulis vertauschen (symplektisch). Dieses Modul liest diese Matrizen aus den Gattern ab, zählt die
Clifford-Gruppe durch Aufbauen aus Erzeugern (als unitäre Matrizen und als Bitmatrizen) und vergleicht die Gatter
eines Qubits mit den Drehungen des Würfels. Die Gruppentafeln rechnen die Module groups und actions des Notebooks
algebra. Schritte 8, 10 und 13. Keine Daten von außen.
"""
import itertools

import numpy as np
import pandas as pd

import actions
import groups
import su2
import weyl
from brackets import de

PAULI = {"I": np.eye(2, dtype=complex), "X": su2.SIGMA[0], "Y": su2.SIGMA[1], "Z": su2.SIGMA[2]}
H = np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2)
S = np.diag([1, 1j])
T = np.diag([1, np.exp(1j * np.pi / 4)])
CNOT = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]], dtype=complex)      # Kontrolle: erstes Qubit
BUCHSTABE = {(0, 0): "I", (1, 0): "X", (1, 1): "Y", (0, 1): "Z"}


def pauli(text):
    """'XZ' ↦ X ⊗ Z."""
    m = np.eye(1, dtype=complex)
    for c in text:
        m = np.kron(m, PAULI[c])
    return m


def embed(gatter, qubits, n):
    """Ein Gatter auf einem oder zwei (benachbarten oder vertauschten) Qubits als Matrix auf n Qubits."""
    if len(qubits) == 1:
        teile = [gatter if k == qubits[0] else np.eye(2) for k in range(n)]
        m = np.eye(1, dtype=complex)
        for t in teile:
            m = np.kron(m, t)
        return m
    c, t = qubits                                                    # zwei Qubits: über die Wirkung auf Basiszustände
    m = np.zeros((2 ** n, 2 ** n), dtype=complex)
    for i in range(2 ** n):
        bits = [(i >> (n - 1 - k)) & 1 for k in range(n)]
        for a, b in itertools.product((0, 1), repeat=2):
            amplitude = gatter[2 * a + b, 2 * bits[c] + bits[t]]
            if amplitude:
                neu = list(bits)
                neu[c], neu[t] = a, b
                m[sum(v << (n - 1 - k) for k, v in enumerate(neu)), i] += amplitude
    return m


_BASIS = {}


def basis(n):
    """Alle 4ⁿ Paulis auf n Qubits: Namen und Matrizen (einmal gebaut, dann gemerkt)."""
    if n not in _BASIS:
        namen = ["".join(k) for k in itertools.product("IXYZ", repeat=n)]
        _BASIS[n] = (namen, np.array([pauli(k) for k in namen]))
    return _BASIS[n]


def image(u, text):
    """U P U† als Pauli mit Vorzeichen, z. B. ('Y', −1); None, wenn das Ergebnis kein Pauli ist."""
    n = len(text)
    namen, matrizen = basis(n)
    anteile = np.einsum("kij,ji->k", matrizen, u @ pauli(text) @ u.conj().T) / 2 ** n      # Spur(P_k · Bild) / 2ⁿ
    k = int(np.argmax(np.abs(anteile)))
    return (namen[k], int(round(anteile[k].real))) if abs(abs(anteile[k]) - 1) < 1e-9 else None


def bits(text):
    """Pauli-Text ↦ Bitvektor (x | z)."""
    return np.array([int(c in "XY") for c in text] + [int(c in "ZY") for c in text], dtype=np.uint8)


def form(n):
    """Die symplektische Form: v·Ω·w = 1 heißt, die beiden Paulis vertauschen nicht."""
    o = np.zeros((2 * n, 2 * n), dtype=np.uint8)
    o[:n, n:], o[n:, :n] = np.eye(n, dtype=np.uint8), np.eye(n, dtype=np.uint8)
    return o


def symplectic(u, n):
    """Die Bitmatrix eines Clifford-Gatters: Spalte k ist das Bild des k-ten Erzeugers (X₁ … X_n, Z₁ … Z_n)."""
    spalten = []
    for k in range(2 * n):
        text = "".join(("X" if k < n else "Z") if q == k % n else "I" for q in range(n))
        bild = image(u, text)
        if bild is None:
            return None
        spalten.append(bits(bild[0]))
    return np.array(spalten).T


def is_symplectic(m):
    n = len(m) // 2
    return bool(((m.T @ form(n) @ m) % 2 == form(n)).all())


def gate_frame():
    """Wohin die Gatter H, S, CNOT und T die Erzeuger der Paulis schicken."""
    def text(bild):
        return "kein Pauli" if bild is None else ("−" if bild[1] < 0 else "") + bild[0]
    zeilen = {}
    for name, u in (("H", H), ("S", S), ("T", T)):
        zeilen[name] = {"X bzw. XI": text(image(u, "X")), "Z bzw. ZI": text(image(u, "Z")), "IX": "", "IZ": "",
                        "symplektisch": "ja" if symplectic(u, 1) is not None and is_symplectic(symplectic(u, 1)) else "–"}
    zeilen["CNOT"] = {"X bzw. XI": text(image(CNOT, "XI")), "Z bzw. ZI": text(image(CNOT, "ZI")), "IX": text(image(CNOT, "IX")),
                      "IZ": text(image(CNOT, "IZ")), "symplektisch": "ja" if is_symplectic(symplectic(CNOT, 2)) else "nein"}
    return pd.DataFrame(zeilen).T.loc[["H", "S", "CNOT", "T"]].rename_axis("Gatter")


def t_text():
    """Das T-Gatter verlässt die Paulis: T X T† in der Pauli-Basis."""
    bild = T @ PAULI["X"] @ T.conj().T
    anteile = {p: (np.trace(PAULI[p] @ bild) / 2).real for p in "XYZ"}
    return ("T X T† = " + " + ".join(f"{de(c, '.3f')}·{p}" for p, c in anteile.items() if abs(c) > 1e-9)
            + ": kein Pauli, also keine Bitmatrix. Mit T dazu erreichen die Gatter jede unitäre Matrix beliebig genau.")


# ----- Die Gruppe aufbauen -----
def _schluessel(u):
    """Matrix bis auf eine Phase: den ersten Eintrag ungleich 0 reell und positiv machen, runden."""
    flach = u.ravel()
    erster = flach[np.argmax(np.abs(flach) > 1e-9)]
    return (np.round(u * (abs(erster) / erster), 6) + 0.0).tobytes()


def generate_unitary(erzeuger, grenze=20000):
    """Alle Produkte der Erzeuger, bis auf eine Phase: Breitensuche, bis nichts Neues mehr entsteht."""
    start = np.eye(len(erzeuger[0]), dtype=complex)
    gefunden, rand = {_schluessel(start): start}, [start]
    while rand and len(gefunden) < grenze:
        neu = []
        for u in rand:
            for g in erzeuger:
                v = g @ u
                k = _schluessel(v)
                if k not in gefunden:
                    gefunden[k] = v
                    neu.append(v)
        rand = neu
    return list(gefunden.values())


def qubit_generators(n):
    """H und S auf jedem Qubit, CNOT auf jedem Paar: Erzeuger der Clifford-Gruppe."""
    einzeln = [embed(g, (q,), n) for g in (H, S) for q in range(n)]
    return einzeln + [embed(CNOT, (c, t), n) for c in range(n) for t in range(n) if c != t]


def bit_generators(n):
    """Dieselben Erzeuger als Bitmatrizen, in derselben Reihenfolge: H tauscht x und z, S addiert x auf z, CNOT
    addiert x der Kontrolle auf x des Ziels und z des Ziels auf z der Kontrolle."""
    liste = []
    for q in range(n):
        h = np.eye(2 * n, dtype=np.uint8)
        h[[q, n + q]] = h[[n + q, q]]
        liste.append(h)
    for q in range(n):
        s = np.eye(2 * n, dtype=np.uint8)
        s[n + q, q] = 1
        liste.append(s)
    for c in range(n):
        for t in range(n):
            if c != t:
                m = np.eye(2 * n, dtype=np.uint8)
                m[t, c], m[n + c, n + t] = 1, 1
                liste.append(m)
    return liste


def generators_agree(n=2):
    """Stimmen die Bitmatrizen aus der Regel mit denen überein, die man aus den Gattern abliest?"""
    return all((symplectic(u, n) == b).all() for u, b in zip(qubit_generators(n), bit_generators(n)))


def generate_bits(n):
    """Zahl der symplektischen 2n×2n-Bitmatrizen, die aus den Erzeugern entstehen (Breitensuche, alle Matrizen einer
    Runde auf einmal multipliziert; jede Matrix als eine ganze Zahl gespeichert)."""
    erzeuger = np.array(bit_generators(n))
    gewichte = (1 << np.arange(4 * n * n, dtype=np.int64)).reshape(2 * n, 2 * n)
    rand = np.eye(2 * n, dtype=np.uint8)[None]
    bekannt = np.array([int((rand[0].astype(np.int64) * gewichte).sum())], dtype=np.int64)
    while len(rand):
        produkte = (erzeuger[:, None] @ rand[None]) % 2                           # jeder Erzeuger mal jede Matrix am Rand
        produkte = produkte.reshape(-1, 2 * n, 2 * n)
        codes = (produkte.astype(np.int64) * gewichte).sum(axis=(1, 2))
        codes, erste = np.unique(codes, return_index=True)
        frisch = ~np.isin(codes, bekannt)
        rand = produkte[erste[frisch]].astype(np.uint8)
        bekannt = np.union1d(bekannt, codes[frisch])
    return len(bekannt)


def sp_order(n):
    """Ordnung der symplektischen Gruppe Sp(2n, 2): 2^{n²} · (4 − 1)(4² − 1) … (4ⁿ − 1)."""
    ordnung = 2 ** (n * n)
    for k in range(1, n + 1):
        ordnung *= 4 ** k - 1
    return ordnung


def count_frame(qubits=(1, 2, 3), unitaer_bis=2):
    """Je Zahl der Qubits: die Clifford-Gatter bis auf eine Phase (aufgebaut aus H, S, CNOT), die Paulis darin, und
    die symplektischen Bitmatrizen (aufgebaut und nach der Formel)."""
    def tausender(k):
        return f"{k:,}".replace(",", " ")
    zeilen = {}
    for n in qubits:
        gatter = len(generate_unitary(qubit_generators(n), 12000)) if n <= unitaer_bis else None
        zeilen[n] = {"Clifford-Gatter bis auf Phase": tausender(gatter) if gatter else tausender(sp_order(n) * 4 ** n) + " (Produkt)",
                     "Paulis 4ⁿ": tausender(4 ** n),
                     "Bitmatrizen aufgebaut": tausender(generate_bits(n)), "Formel für Sp(2n, 2)": tausender(sp_order(n))}
    return pd.DataFrame(zeilen).T.rename_axis("Qubits n")


def homomorphism_text(n=2):
    """Gatter ↦ Bitmatrix erhält Produkte; verschiedene Gatter mit derselben Bitmatrix unterscheiden sich um einen
    Pauli."""
    gatter = generate_unitary(qubit_generators(n), 12000)
    rng = np.random.default_rng(5)
    paare = [(gatter[i], gatter[j]) for i, j in rng.integers(0, len(gatter), size=(200, 2))]
    ok = sum(((symplectic(a, n) @ symplectic(b, n)) % 2 == symplectic(a @ b, n)).all() for a, b in paare)
    kern = sum((symplectic(u, n) == np.eye(2 * n, dtype=np.uint8)).all() for u in gatter)
    return (f"{n} Qubits: Regel und Gatter geben dieselben Bitmatrizen der Erzeuger: {'ja' if generators_agree(n) else 'nein'}. "
            f"Die Bitmatrix eines Produkts ist das Produkt der Bitmatrizen in {ok} von {len(paare)} zufälligen Paaren. "
            f"{kern} Gatter haben die Einheitsmatrix als Bitmatrix: die {4 ** n} Paulis. Sie ändern nur Vorzeichen.")


# ----- Ein Qubit: die Drehungen des Würfels -----
def cube_facts():
    """Die 24 Clifford-Gatter eines Qubits drehen die Bloch-Kugel so, dass die Achsen ±x, ±y, ±z auf Achsen
    fallen: Das sind die Drehungen eines Würfels."""
    gatter = generate_unitary([H, S])
    drehungen = [np.round(su2.to_rotation(u)).astype(int) for u in gatter]
    nur_achsen = all((np.abs(d).sum(axis=0) == 1).all() and round(np.linalg.det(d)) == 1 for d in drehungen)
    start = next(i for i, d in enumerate(drehungen) if (d == np.eye(3, dtype=int)).all())
    drehungen = [drehungen[start]] + drehungen[:start] + drehungen[start + 1:]          # Identität zuerst
    nummer = {d.tobytes(): i for i, d in enumerate(drehungen)}
    table = [[nummer[(a @ b).tobytes()] for b in drehungen] for a in drehungen]
    g = groups.Group(table, [str(i) for i in range(len(drehungen))], "Clifford-Gatter eines Qubits")
    wuerfel = actions.cube()[0]
    paulis = frozenset(i for i, d in enumerate(drehungen) if (d == np.diag(np.diag(d))).all())      # I, X, Y, Z: Drehungen um 180°
    quotient = g.quotient(paulis)
    return pd.Series({
        "Gatter aus H und S, bis auf Phase": len(gatter),
        "verschiedene Drehungen der Bloch-Kugel": len(nummer),
        "jede bildet Achsen auf Achsen ab": "ja" if nur_achsen else "nein",
        "isomorph zu den Drehungen des Würfels": "ja" if groups.isomorphism(g, wuerfel) else "nein",
        "Paulis darin (Drehungen um 180° um x, y, z)": len(paulis),
        "Gatter modulo Paulis": f"{quotient.order} Elemente, isomorph zu S₃: " + ("ja" if groups.isomorphism(quotient, groups.symmetric(3)) else "nein"),
        "symplektische 2×2-Bitmatrizen": generate_bits(1),
    }, name="ein Qubit")


def octahedron():
    """Für das Bild: je Gatter (H, S, T) das Bild der Achsen x, y, z als Vektoren auf der Bloch-Kugel."""
    return {name: su2.to_rotation(u) for name, u in (("H", H), ("S", S), ("T", T))}


# ----- Dasselbe für ein System mit d Zuständen -----
def qudit_text(d):
    """Clifford-Gruppe eines Systems mit d Zuständen (d ungerade Primzahl): erzeugt von der Fourier-Matrix und dem
    Phasengatter diag(ζ^{j(j−1)/2}). Bis auf Phase sind es d³(d² − 1) Gatter; modulo der d² Weyl-Operatoren bleibt
    SL(2, Z_d)."""
    zeta = np.exp(2j * np.pi / d)
    phase = np.diag(zeta ** (np.arange(d) * (np.arange(d) - 1) // 2))
    gatter = generate_unitary([weyl.fourier(d), phase])
    x, z, _ = weyl.clock_shift(d)
    alle = [weyl.operator(a, b, d) for a in range(d) for b in range(d)]

    def ist_weyl(m):
        return any(abs(abs(np.trace(w.conj().T @ m)) - d) < 1e-6 for w in alle)
    erhalten = all(ist_weyl(u @ p @ u.conj().T) for u in gatter[:50] for p in (x, z))
    return (f"d = {d}: aus Fourier-Matrix und Phasengatter entstehen {len(gatter)} Gatter bis auf Phase (erwartet d³(d² − 1) = "
            f"{d ** 3 * (d * d - 1)}); geteilt durch die {d * d} Weyl-Operatoren bleiben {len(gatter) // (d * d)} = |SL(2, Z_{d})|. "
            f"X und Z bleiben dabei Weyl-Operatoren: {'ja' if erhalten else 'nein'}.")
