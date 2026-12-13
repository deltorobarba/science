"""Notebook lie: Stabilizer-Codes der Quantenfehlerkorrektur als Bitvektoren.

Ein Pauli auf n Qubits ist bis auf Vorfaktoren ein Vektor aus 2n Bits (wo steht ein X, wo ein Z), und ob zwei Paulis
vertauschen, ist eine Rechnung über dem Körper GF(2). Ein Stabilizer-Code ist eine Untergruppe von Paulis, die alle
miteinander vertauschen. Dieses Modul rechnet Syndrome und zählt Nebenklassen und Abstand durch Ausprobieren aller
Paulis. Schritt 11 des Notebooks (Lauf des Steane-Codes im Tableau). Keine Daten von außen.
"""
import itertools

import numpy as np
import pandas as pd


PAULI = {"I": np.eye(2, dtype=complex), "X": np.array([[0, 1], [1, 0]], dtype=complex),
         "Y": np.array([[0, -1j], [1j, 0]]), "Z": np.array([[1, 0], [0, -1]], dtype=complex)}
BUCHSTABE = {(0, 0): "I", (1, 0): "X", (1, 1): "Y", (0, 1): "Z"}


# ----- Paulis auf n Qubits als Bitvektoren (x | z) -----
def from_text(text):
    """'XZZXI' -> Vektor aus 2n Bits: erst wo ein X steht, dann wo ein Z steht (Y = beides)."""
    x = [int(c in "XY") for c in text]
    z = [int(c in "ZY") for c in text]
    return np.array(x + z, dtype=np.uint8)


def to_text(v):
    n = len(v) // 2
    return "".join(BUCHSTABE[(int(v[i]), int(v[n + i]))] for i in range(n))


def commutes(a, b):
    """Zwei Paulis vertauschen, wenn sie an einer geraden Zahl von Stellen verschiedene Buchstaben (außer I) haben:
    x_a·z_b + z_a·x_b = 0 modulo 2."""
    n = len(a) // 2
    return int(a[:n] @ b[n:] + a[n:] @ b[:n]) % 2 == 0


def rank2(matrix):
    """Rang einer 0/1-Matrix über GF(2) (Gauß-Elimination, Addieren = XOR)."""
    m, rang = np.array(matrix, dtype=np.uint8) % 2, 0
    for spalte in range(m.shape[1]):
        zeilen = [z for z in range(rang, m.shape[0]) if m[z, spalte]]
        if zeilen:
            m[[rang, zeilen[0]]] = m[[zeilen[0], rang]]
            for z in range(m.shape[0]):
                if z != rang and m[z, spalte]:
                    m[z] ^= m[rang]
            rang += 1
    return rang


def all_paulis(n):
    """Alle 4^n Paulis ohne Vorfaktor als Zeilen einer Bitmatrix."""
    return np.array(list(itertools.product((0, 1), repeat=2 * n)), dtype=np.uint8)


def weight(v):
    """Auf wie vielen Qubits der Pauli nicht I ist."""
    n = v.shape[-1] // 2
    return (v[..., :n] | v[..., n:]).sum(axis=-1)


# ----- Stabilizer-Code -----
class Code:
    """Stabilizer-Code aus einer Liste von Erzeugern wie ['XZZXI', 'IXZZX', …]."""

    def __init__(self, erzeuger, name):
        self.name, self.texte = name, list(erzeuger)
        self.n = len(self.texte[0])
        self.gen = np.array([from_text(t) for t in self.texte])
        self.m = rank2(self.gen)                                  # Zahl der unabhängigen Erzeuger
        self.k = self.n - self.m                                  # Zahl der logischen Qubits
        n = self.n
        self.tausch = np.concatenate([self.gen[:, n:], self.gen[:, :n]], axis=1)      # (z | x): für das Syndrom

    def abelian(self):
        """Vertauschen alle Erzeuger miteinander? Gibt die Zahl der Paare, die es tun, und die Zahl aller Paare."""
        paare = list(itertools.combinations(self.gen, 2))
        return sum(commutes(a, b) for a, b in paare), len(paare)

    def group(self):
        """Alle Elemente der Stabilizer-Gruppe (ohne Vorzeichen): jede Auswahl von Erzeugern, miteinander multipliziert."""
        auswahl = np.array(list(itertools.product((0, 1), repeat=len(self.gen))), dtype=np.uint8)
        return np.unique(auswahl @ self.gen % 2, axis=0)

    def syndrome(self, fehler):
        """Je Erzeuger ein Bit: 1, wenn der Fehler mit ihm nicht vertauscht. Auch für viele Fehler auf einmal."""
        return (np.atleast_2d(fehler) @ self.tausch.T) % 2

    def single_errors(self):
        """Alle Fehler auf einem einzelnen Qubit: X, Y oder Z an einer Stelle."""
        texte = ["I" * i + p + "I" * (self.n - i - 1) for p in "XYZ" for i in range(self.n)]
        return texte, np.array([from_text(t) for t in texte])

    def syndrome_frame(self):
        """Tabelle: Zeile = Fehlerart, Spalte = Qubit, Eintrag = Syndrom als Bitfolge."""
        texte, fehler = self.single_errors()
        bits = ["".join(map(str, s)) for s in self.syndrome(fehler)]
        werte = np.array(bits).reshape(3, self.n)
        return pd.DataFrame(werte, index=pd.Index(list("XYZ"), name="Fehler"), columns=[f"Qubit {i + 1}" for i in range(self.n)])

    def counts(self):
        """Die Zählung: Syndrome, Paulis ohne Syndrom, Abstand, und ob einfache Fehler behebbar sind."""
        alle = all_paulis(self.n)
        null = alle[~self.syndrome(alle).any(axis=1)]                      # vertauschen mit allen Erzeugern
        gruppe = {tuple(g) for g in self.group()}
        logisch = np.array([v for v in null if tuple(v) not in gruppe])  # ändern den gespeicherten Zustand unbemerkt
        texte, fehler = self.single_errors()
        syndrome = ["".join(map(str, s)) for s in self.syndrome(fehler)]
        behebbar = all(tuple(a ^ b) in gruppe for (a, sa), (b, sb) in itertools.combinations(zip(fehler, syndrome), 2)
                       if sa == sb) and "0" * len(self.gen) not in syndrome
        return {"Qubits n": self.n, "unabhängige Erzeuger": self.m, "logische Qubits k": self.k,
                "Stabilizer-Gruppe": len(gruppe), "mögliche Syndrome": 2 ** self.m,
                "Paulis ohne Syndrom": len(null), "davon logisch": len(logisch),
                "Abstand d": int(weight(logisch).min()), "einfache Fehler": len(texte),
                "verschiedene Syndrome": len(set(syndrome)), "einfache Fehler behebbar": "ja" if behebbar else "nein"}

    def lightest_logical(self):
        """Ein leichtester Pauli, der mit allen Erzeugern vertauscht, aber nicht in der Gruppe liegt."""
        alle = all_paulis(self.n)
        null = alle[~self.syndrome(alle).any(axis=1)]
        gruppe = {tuple(g) for g in self.group()}
        logisch = [v for v in null if tuple(v) not in gruppe]
        return to_text(min(logisch, key=lambda v: (weight(v), to_text(v))))

    # --- als Matrizen ---
    def matrix(self, text):
        m = np.eye(1, dtype=complex)
        for c in text:
            m = np.kron(m, PAULI[c])
        return m

    def projector(self):
        """Projektor auf den Code-Raum: das Mittel über die Stabilizer-Gruppe, hier als Produkt der (1 + g)/2."""
        p = np.eye(2 ** self.n, dtype=complex)
        for t in self.texte:
            p = p @ (np.eye(2 ** self.n) + self.matrix(t)) / 2
        return p

    def space_check(self):
        """Dimension des Code-Raums (Spur des Projektors) und die Zahl einfacher Fehler E mit P·E·P = 0: Sie schieben
        jeden Code-Zustand aus dem Code-Raum heraus, sind also messbar."""
        p = self.projector()
        texte, _ = self.single_errors()
        erkannt = sum(np.abs(p @ self.matrix(t) @ p).max() < 1e-12 for t in texte)
        return int(round(np.trace(p).real)), erkannt, len(texte)


# ----- Bekannte Codes -----
HAMMING = np.array([[0, 0, 0, 1, 1, 1, 1], [0, 1, 1, 0, 0, 1, 1], [1, 0, 1, 0, 1, 0, 1]])   # Spalte i = die Zahl i binär


def steane():
    """Steane-Code [[7,1,3]]: jede Zeile der Hamming-Matrix einmal als X-Prüfung und einmal als Z-Prüfung."""
    zeilen = ["".join(b if bit else "I" for bit in zeile) for b in "XZ" for zeile in HAMMING]
    return Code(zeilen, "Steane [[7,1,3]]")


def five_qubit():
    """Der kleinste Code, der jeden Fehler auf einem Qubit behebt: XZZXI und seine zyklischen Verschiebungen."""
    return Code(["XZZXI", "IXZZX", "XIXZZ", "ZXIXZ"], "Fünf-Qubit [[5,1,3]]")


def repetition():
    """Wiederholungscode gegen Bit-Flips: Z-Prüfungen auf Nachbarn. Gegen Phasenfehler schützt er nicht."""
    return Code(["ZZI", "IZZ"], "Wiederholung [[3,1,1]]")


def shor():
    """Shor-Code [[9,1,3]]: drei Blöcke aus je drei Qubits, ZZ in den Blöcken, XXXXXX über Nachbarblöcke."""
    zz = ["ZZIIIIIII", "IZZIIIIII", "IIIZZIIII", "IIIIZZIII", "IIIIIIZZI", "IIIIIIIZZ"]
    return Code(zz + ["XXXXXXIII", "IIIXXXXXX"], "Shor [[9,1,3]]")
