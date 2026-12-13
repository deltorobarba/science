"""Notebook lie: ein Simulator für Clifford-Schaltkreise, der statt 2ⁿ Amplituden ein Tableau aus Bits führt.

Ein Stabilizer-Zustand auf n Qubits ist durch n Paulis festgelegt, die ihn unverändert lassen. Das Tableau
(Aaronson und Gottesman, 2004) speichert diese n Erzeuger und n Hilfszeilen (Destabilizer) als Bits: je Zeile wo
ein X steht, wo ein Z steht, und ein Vorzeichen. Die Gatter H, S und CNOT ändern nur Spalten; eine Messung ist eine
Zeilenrechnung. Dieses Modul enthält das Tableau, einen Zustandsvektor zum Nachprüfen an kleinen Schaltkreisen und
den Lauf eines Stabilizer-Codes (Modul stabilizer). Schritt 11. Keine Daten von außen.
"""
import time

import numpy as np
import pandas as pd

BUCHSTABE = {(0, 0): "I", (1, 0): "X", (1, 1): "Y", (0, 1): "Z"}


def _product(x1, z1, r1, x2, z2, r2):
    """Produkt zweier Paulis in Bitform (erster mal zweiter). Die Potenz von i, die beim Multiplizieren der
    Buchstaben entsteht, wird je Qubit gezählt; bei vertauschenden Paulis ist sie am Ende gerade und gibt das
    Vorzeichen."""
    x1, z1, x2, z2 = (v.astype(np.int64) for v in (x1, z1, x2, z2))
    g = np.where((x1 == 1) & (z1 == 1), z2 - x2, 0) + np.where((x1 == 1) & (z1 == 0), z2 * (2 * x2 - 1), 0) \
        + np.where((x1 == 0) & (z1 == 1), x2 * (1 - 2 * z2), 0)
    potenz = (2 * int(r1) + 2 * int(r2) + int(g.sum())) % 4
    return (x1 ^ x2).astype(np.uint8), (z1 ^ z2).astype(np.uint8), np.uint8(potenz // 2)


def pauli_bits(text):
    """'XZZXI' ↦ (x, z): wo ein X steht, wo ein Z steht (Y = beides)."""
    return (np.array([int(c in "XY") for c in text], dtype=np.uint8), np.array([int(c in "ZY") for c in text], dtype=np.uint8))


class Tableau:
    """Zustand |0…0⟩ auf n Qubits als Tableau. Zeilen 0 … n − 1: Destabilizer (anfangs X_i), Zeilen n … 2n − 1:
    Stabilizer (anfangs Z_i)."""

    def __init__(self, n, seed=0):
        self.n = n
        self.x = np.zeros((2 * n, n), dtype=np.uint8)
        self.z = np.zeros((2 * n, n), dtype=np.uint8)
        self.r = np.zeros(2 * n, dtype=np.uint8)
        self.x[np.arange(n), np.arange(n)] = 1
        self.z[n + np.arange(n), np.arange(n)] = 1
        self.rng = np.random.default_rng(seed)

    def copy(self):
        neu = Tableau(self.n)
        neu.x, neu.z, neu.r = self.x.copy(), self.z.copy(), self.r.copy()
        neu.rng = np.random.default_rng(self.rng.integers(1 << 30))
        return neu

    # --- Gatter: jede Zeile wird mit dem Gatter konjugiert, das sind Rechnungen auf ein oder zwei Spalten ---
    def h(self, a):
        self.r ^= self.x[:, a] & self.z[:, a]                        # Y ↦ −Y
        self.x[:, a], self.z[:, a] = self.z[:, a].copy(), self.x[:, a].copy()

    def s(self, a):
        self.r ^= self.x[:, a] & self.z[:, a]                        # Y ↦ −X
        self.z[:, a] ^= self.x[:, a]

    def cnot(self, a, b):
        self.r ^= self.x[:, a] & self.z[:, b] & (self.x[:, b] ^ self.z[:, a] ^ 1)
        self.x[:, b] ^= self.x[:, a]
        self.z[:, a] ^= self.z[:, b]

    def pauli(self, text):
        """Einen Pauli anwenden (z. B. einen Fehler): Er ändert nur die Vorzeichen der Zeilen, mit denen er nicht
        vertauscht."""
        px, pz = pauli_bits(text)
        self.r ^= self._anti(px, pz)

    def apply(self, gatter):
        for name, *qubits in gatter:
            getattr(self, name)(*qubits)
        return self

    # --- Messen ---
    def _anti(self, px, pz):
        """Je Zeile 1, wenn sie mit dem Pauli (px | pz) nicht vertauscht."""
        return (((self.x & pz).sum(axis=1) + (self.z & px).sum(axis=1)) % 2).astype(np.uint8)

    def _rowsum(self, ziel, quelle):
        self.x[ziel], self.z[ziel], self.r[ziel] = _product(self.x[quelle], self.z[quelle], self.r[quelle],
                                                            self.x[ziel], self.z[ziel], self.r[ziel])

    def peek(self, text):
        """Erwartungswert eines Paulis, ohne den Zustand zu ändern: +1 oder −1, wenn das Ergebnis feststeht, sonst 0."""
        px, pz = pauli_bits(text)
        anti = self._anti(px, pz)
        if anti[self.n:].any():
            return 0
        x, z, r = np.zeros(self.n, dtype=np.uint8), np.zeros(self.n, dtype=np.uint8), np.uint8(0)
        for i in np.flatnonzero(anti[:self.n]):                      # das Produkt der Stabilizer, das den Pauli ergibt
            x, z, r = _product(self.x[i + self.n], self.z[i + self.n], self.r[i + self.n], x, z, r)
        return 1 - 2 * int(r)

    def measure(self, text):
        """Einen Pauli messen. Gibt (Bit, zufällig?) zurück; Bit 0 heißt Messwert +1.

        Vertauscht der Pauli mit allen Stabilizern, steht das Ergebnis fest. Sonst ist es 50:50, und der Pauli
        ersetzt einen Stabilizer, mit dem er nicht vertauscht."""
        px, pz = pauli_bits(text)
        anti = self._anti(px, pz)
        treffer = np.flatnonzero(anti[self.n:])
        if not len(treffer):
            return (1 - self.peek(text)) // 2, False
        p = int(treffer[0]) + self.n
        for i in np.flatnonzero(anti):
            if i != p:
                self._rowsum(i, p)
        self.x[p - self.n], self.z[p - self.n], self.r[p - self.n] = self.x[p].copy(), self.z[p].copy(), self.r[p]
        bit = int(self.rng.integers(2))
        self.x[p], self.z[p], self.r[p] = px, pz, bit
        return bit, True

    def measure_z(self, a):
        return self.measure("".join("Z" if q == a else "I" for q in range(self.n)))

    # --- Lesen ---
    def row_text(self, i):
        return ("−" if self.r[i] else "+") + "".join(BUCHSTABE[(int(a), int(b))] for a, b in zip(self.x[i], self.z[i]))

    def stabilizers(self):
        return [self.row_text(i) for i in range(self.n, 2 * self.n)]


# ----- Zustandsvektor zum Nachprüfen -----
_H = np.array([[1, 1], [1, -1]]) / np.sqrt(2)
_S = np.diag([1, 1j])
_P = {"I": np.eye(2), "X": np.array([[0, 1], [1, 0]]), "Y": np.array([[0, -1j], [1j, 0]]), "Z": np.diag([1, -1])}


def _eins(psi, m, a):
    """Ein Gatter auf Qubit a eines Zustands mit der Form (2, 2, …, 2)."""
    return np.moveaxis(np.tensordot(m, psi, axes=(1, a)), 0, a)


def statevector(n, gatter):
    """Derselbe Schaltkreis mit allen 2ⁿ Amplituden."""
    psi = np.zeros((2,) * n, dtype=complex)
    psi[(0,) * n] = 1
    for name, *q in gatter:
        if name == "h":
            psi = _eins(psi, _H, q[0])
        elif name == "s":
            psi = _eins(psi, _S, q[0])
        else:                                                        # CNOT: wo die Kontrolle 1 ist, das Ziel umdrehen
            auswahl = [slice(None)] * n
            auswahl[q[0]] = 1
            ziel = q[1] if q[1] < q[0] else q[1] - 1
            psi[tuple(auswahl)] = np.flip(psi[tuple(auswahl)], axis=ziel)
    return psi


def expectation(psi, text):
    """⟨ψ|P|ψ⟩ für einen Pauli-Text mit Vorzeichen wie '+XZI'."""
    vorzeichen, phi = (-1 if text[0] == "−" else 1), psi
    for a, c in enumerate(text.lstrip("+−")):
        if c != "I":
            phi = _eins(phi, _P[c], a)
    return vorzeichen * float(np.vdot(psi, phi).real)


def random_circuit(n, laenge, rng):
    """Zufällige Folge aus H, S und CNOT."""
    gatter = []
    for _ in range(laenge):
        art = rng.integers(3)
        if art == 2 and n > 1:
            a, b = rng.choice(n, size=2, replace=False)
            gatter.append(("cnot", int(a), int(b)))
        else:
            gatter.append((("h", "s")[art % 2], int(rng.integers(n))))
    return gatter


def verify(n=6, laenge=60, versuche=50, seed=4):
    """Tableau gegen Zustandsvektor an zufälligen Schaltkreisen: Jeder Stabilizer muss im Zustandsvektor den
    Erwartungswert +1 haben, und ⟨Z⟩ jedes Qubits muss übereinstimmen (+1, −1 oder 0)."""
    rng = np.random.default_rng(seed)
    stab, stab_ok, z, z_ok = 0, 0, 0, 0
    for _ in range(versuche):
        gatter = random_circuit(n, laenge, rng)
        t = Tableau(n).apply(gatter)
        psi = statevector(n, gatter)
        for zeile in t.stabilizers():
            stab, stab_ok = stab + 1, stab_ok + (abs(expectation(psi, zeile) - 1) < 1e-9)
        for a in range(n):
            text = "".join("Z" if q == a else "I" for q in range(n))
            z, z_ok = z + 1, z_ok + (abs(expectation(psi, "+" + text) - t.peek(text)) < 1e-9)
    return pd.Series({"Schaltkreise": f"{versuche} mit je {laenge} Gattern auf {n} Qubits",
                      "Stabilizer mit Wert +1 im Zustandsvektor": f"{stab_ok} von {stab}",
                      "⟨Z⟩ je Qubit gleich": f"{z_ok} von {z}"}, name="Tableau gegen Zustandsvektor")


# ----- Große Schaltkreise -----
def ghz(n, seed=0):
    """GHZ-Zustand (|0…0⟩ + |1…1⟩)/√2: ein H, dann eine Kette von CNOTs."""
    return Tableau(n, seed).apply([("h", 0)] + [("cnot", 0, a) for a in range(1, n)])


def ghz_text(n, seed=0):
    """Alle Qubits eines großen GHZ-Zustands messen: Das erste Ergebnis ist zufällig, alle weiteren stehen fest."""
    t = ghz(n, seed)
    ergebnisse = [t.measure_z(a) for a in range(n)]
    bits = {b for b, _ in ergebnisse}
    groesse = f"{2 * n * (2 * n + 1):,}".replace(",", " ")
    return (f"GHZ-Zustand auf {n} Qubits ({n} Gatter), alle gemessen: {sum(z for _, z in ergebnisse)} Ergebnis zufällig, "
            f"{sum(not z for _, z in ergebnisse)} festgelegt, verschiedene Messwerte: {len(bits)}. Das Tableau hat "
            f"{groesse} Bits; ein Zustandsvektor hätte 2^{n} Amplituden.")


def cost_frame(groessen):
    """Was man speichern muss: Bits im Tableau gegen Amplituden im Zustandsvektor (16 Byte je Amplitude)."""
    einheiten = ["Byte", "kB", "MB", "GB", "TB", "PB", "EB"]
    zeilen = {}
    for n in groessen:
        byte, stufe = 16 * 2 ** n, 0
        while byte >= 1024 and stufe < len(einheiten) - 1:
            byte, stufe = byte / 1024, stufe + 1
        speicher = f"{byte:.0f} {einheiten[stufe]}" if byte < 1e6 else f"10^{len(str(16 * 2 ** n)) - 1} Byte"
        zeilen[n] = {"Bits im Tableau 2n(2n + 1)": f"{2 * n * (2 * n + 1):,}".replace(",", " "),
                     "Amplituden 2ⁿ": f"{2 ** n:,}".replace(",", " ") if n <= 40 else f"etwa 10^{len(str(2 ** n)) - 1}",
                     "Zustandsvektor": speicher}
    return pd.DataFrame(zeilen).T.rename_axis("Qubits n")


def timing(groessen, vektor_bis=18, seed=6):
    """Laufzeit für einen zufälligen Schaltkreis mit 10·n Gattern, Tableau und (für kleine n) Zustandsvektor. Nur
    für das Bild: Die Zeiten hängen vom Rechner ab."""
    rng = np.random.default_rng(seed)
    zeiten = []
    for n in groessen:
        gatter = random_circuit(n, 10 * n, rng)
        start = time.perf_counter()
        Tableau(n).apply(gatter)
        tab = time.perf_counter() - start
        vek = None
        if n <= vektor_bis:
            start = time.perf_counter()
            statevector(n, gatter)
            vek = time.perf_counter() - start
        zeiten.append((n, tab, vek))
    return zeiten


# ----- Ein Stabilizer-Code im Tableau -----
def code_run(code, seed=0):
    """Lässt einen Code aus dem Modul stabilizer laufen: Aus |0…0⟩ wird durch Messen der Erzeuger ein Code-Zustand,
    dann wird jeder einfache Fehler eingespielt und das Syndrom gemessen. Verglichen wird mit dem Syndrom, das
    das Modul stabilizer allein aus den Bitvektoren rechnet."""
    t = Tableau(code.n, seed)
    erst = [t.measure(g) for g in code.texte]
    zufall = sum(z for _, z in erst)
    nochmal = [t.measure(g) for g in code.texte]
    stabil = all(not z2 and b1 == b2 for (b1, _), (b2, z2) in zip(erst, nochmal))
    texte, fehler = code.single_errors()
    gleich = 0
    for text, vektor in zip(texte, fehler):
        kopie = t.copy()
        kopie.pauli(text)
        gemessen = [b ^ b0 for (b, _), (b0, _) in zip([kopie.measure(g) for g in code.texte], erst)]
        gleich += list(code.syndrome(vektor)[0]) == gemessen
    logisch = t.measure("Z" * code.n)
    return pd.Series({
        "Erzeuger gemessen": f"{len(code.texte)}, davon {zufall} mit zufälligem Ergebnis",
        "zweite Messung derselben Erzeuger": "fest und gleich" if stabil else "abweichend",
        "einfache Fehler mit demselben Syndrom wie aus den Bitvektoren": f"{gleich} von {len(texte)}",
        f"Messung von {'Z' * code.n}": ("fest" if not logisch[1] else "zufällig") + f", Wert {1 - 2 * logisch[0]:+d}",
    }, name=code.name)
