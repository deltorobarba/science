"""Notebook algebra: Ringe und endliche Körper.

Die Reste modulo n kann man addieren und multiplizieren (ein Ring). Teilen kann man nur, wenn n eine Primzahl ist
(ein Körper). Körper mit p^k Elementen entstehen anders: als Polynome über GF(p), gerechnet modulo einem Polynom
vom Grad k, das sich nicht zerlegen lässt. Dieses Modul zählt Nullteiler, sucht unzerlegbare Polynome durch
Probedivision, baut die Körper als Additions- und Multiplikationstafel und prüft sie durch Abzählen. Der Körper mit
256 Elementen ist der, in dem die Verschlüsselung AES rechnet. Schritt 9 des Notebooks. Keine Daten von außen.
"""
import itertools
from math import gcd

import numpy as np
import pandas as pd

import groups

HOCH = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


# ----- Die Ringe Z_n -----
def mul_table(n):
    """Multiplikationstafel der Reste modulo n."""
    a = np.arange(n)
    return np.outer(a, a) % n


def zero_divisors(n):
    """Reste a ≠ 0, zu denen es ein b ≠ 0 mit a·b = 0 gibt."""
    t = mul_table(n)
    return [a for a in range(1, n) if (t[a, 1:] == 0).any()]


def ring_frame(zahlen):
    """Für jedes n: wie viele Reste ein Inverses haben, wie viele Nullteiler sind, und ob Z_n ein Körper ist."""
    zeilen = {}
    for n in zahlen:
        t = mul_table(n)
        einheiten = int((t == 1).any(axis=1).sum())
        zeilen[n] = {"Reste ≠ 0": n - 1, "mit Inversem": einheiten, "Nullteiler": len(zero_divisors(n)),
                     "Körper": "ja" if einheiten == n - 1 else "nein",
                     "n ist": "Primzahl" if all(n % t for t in range(2, n)) else " · ".join(map(str, _faktoren(n)))}
    return pd.DataFrame(zeilen).T.rename_axis("n")


def _faktoren(n):
    teile, t = [], 2
    while n > 1:
        while n % t == 0:
            teile.append(t)
            n //= t
        t += 1
    return teile


# ----- Polynome über GF(p): Tupel der Koeffizienten, der niedrigste Grad zuerst -----
def poly_trim(a):
    a = list(a)
    while a and a[-1] == 0:
        a.pop()
    return tuple(a)


def poly_mul(a, b, p):
    if not a or not b:
        return ()
    c = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            c[i + j] = (c[i + j] + x * y) % p
    return poly_trim(c)


def poly_mod(a, m, p):
    """Rest von a bei Division durch m."""
    a, inv = list(a), pow(m[-1], -1, p)
    while len(a) >= len(m):
        faktor = a[-1] * inv % p
        if faktor:
            for i, x in enumerate(m):
                a[len(a) - len(m) + i] = (a[len(a) - len(m) + i] - faktor * x) % p
        a.pop()
    return poly_trim(a)


def monic(p, grad):
    """Alle Polynome dieses Grades mit Leitkoeffizient 1."""
    return [tuple(c) + (1,) for c in itertools.product(range(p), repeat=grad)]


def is_irreducible(f, p):
    """Unzerlegbar: kein Polynom vom Grad 1 bis Grad/2 teilt f (Probedivision, wie beim Primzahltest)."""
    return all(poly_mod(f, t, p) != () for grad in range(1, (len(f) - 1) // 2 + 1) for t in monic(p, grad))


def irreducible(p, grad):
    """Alle unzerlegbaren Polynome dieses Grades über GF(p) mit Leitkoeffizient 1."""
    return [f for f in monic(p, grad) if is_irreducible(f, p)]


def count_formula(p, n):
    """Zahl der unzerlegbaren Polynome vom Grad n über GF(p) nach der Formel (1/n) Σ μ(d) p^(n/d) über die Teiler d."""
    def moebius(d):
        teile = _faktoren(d)
        return 0 if len(set(teile)) < len(teile) else (-1) ** len(teile)
    return sum(moebius(d) * p ** (n // d) for d in range(1, n + 1) if n % d == 0) // n


def poly_text(f, variable="x"):
    """Polynom als Text, der höchste Grad zuerst: x³ + x + 1."""
    teile = []
    for grad in range(len(f) - 1, -1, -1):
        c = f[grad]
        if c:
            kern = "" if grad == 0 else variable + ("" if grad == 1 else str(grad).translate(HOCH))
            teile.append((str(c) if c != 1 or grad == 0 else "") + kern)
    return " + ".join(teile) or "0"


def irreducible_frame(p, bis):
    """Je Grad: Zahl der Polynome, davon unzerlegbar (gezählt), die Formel, und das erste Beispiel."""
    zeilen = {}
    for n in range(1, bis + 1):
        liste = irreducible(p, n)
        zeilen[n] = {"Polynome": p ** n, "unzerlegbar (gezählt)": len(liste), "Formel": count_formula(p, n),
                     "Beispiel": poly_text(liste[0])}
    return pd.DataFrame(zeilen).T.rename_axis("Grad")


# ----- Der Körper GF(p^k) -----
class Field:
    """Körper mit p^k Elementen: Polynome über GF(p) vom Grad < k, gerechnet modulo einem unzerlegbaren Polynom.

    Ein Element ist eine Nummer 0 … p^k - 1; ihre Ziffern zur Basis p sind die Koeffizienten (für p = 2 die Bits,
    Element 0b101 ist x² + 1). Die Tafeln add und mul enthalten alle Summen und Produkte."""

    def __init__(self, p, modulus):
        self.p, self.modulus, self.k = p, tuple(modulus), len(modulus) - 1
        self.q = p ** self.k
        basis = p ** np.arange(self.k)
        ziffern = (np.arange(self.q)[:, None] // basis) % p                               # Koeffizienten je Element
        self.add = ((ziffern[:, None, :] + ziffern[None, :, :]) % p) @ basis
        mal_x = np.array([self._nummer(poly_mod((0,) + tuple(z), self.modulus, p)) for z in ziffern])
        potenz = [np.arange(self.q)]                                                      # x^i · b für alle b
        for _ in range(self.k - 1):
            potenz.append(mal_x[potenz[-1]])
        teile = ziffern[np.array(potenz)]                                                 # (i, b, Koeffizienten)
        self.mul = (np.einsum("ai,ibk->abk", ziffern, teile) % p) @ basis
        self.name = f"GF({self.q})"

    def _nummer(self, poly):
        return sum(c * self.p ** i for i, c in enumerate(poly))

    def poly(self, a):
        """Das Element als Polynom (Tupel der Koeffizienten)."""
        return poly_trim((a // self.p ** i) % self.p for i in range(self.k))

    def text(self, a):
        return poly_text(self.poly(a))

    def inverse(self, a):
        """Das b mit a·b = 1 (für a ≠ 0), aus der Tafel abgelesen."""
        return int(np.argmax(self.mul[a] == 1))

    def element_order(self, a):
        """Kleinstes r ≥ 1 mit a^r = 1."""
        r, x = 1, a
        while x != 1:
            x, r = int(self.mul[x, a]), r + 1
        return r

    def powers(self, a):
        """a, a², a³, … bis zur 1."""
        liste, x = [a], a
        while x != 1:
            x = int(self.mul[x, a])
            liste.append(x)
        return liste

    def primitive_elements(self):
        """Elemente, deren Potenzen alle Elemente außer 0 durchlaufen."""
        return [a for a in range(1, self.q) if self.element_order(a) == self.q - 1]

    def axioms(self):
        """Die Körperaxiome durch Abzählen: Inverse, Distributivgesetz, keine Nullteiler, (a+b)^p = a^p + b^p."""
        q, m, s = self.q, self.mul, self.add
        hoch_p = np.arange(q)
        for _ in range(self.p - 1):
            hoch_p = m[hoch_p, np.arange(q)]
        return {"Elemente ≠ 0 mit Inversem": f"{int((m[1:, 1:] == 1).any(axis=1).sum())} von {q - 1}",
                "Nullteiler": int((m[1:, 1:] == 0).any(axis=1).sum()),
                "a·(b+c) = a·b + a·c": f"{int((m[:, s] == s[m[:, :, None], m[:, None, :]]).sum())} von {q ** 3} Tripeln",
                f"(a+b)^{self.p} = a^{self.p} + b^{self.p}": f"{int((hoch_p[s] == s[np.ix_(hoch_p, hoch_p)]).sum())} von {q * q} Paaren"}

    def additive_group(self):
        """Die Elemente mit der Addition, als Gruppe."""
        return groups.Group(self.add, [self.text(a) for a in range(self.q)], f"({self.name}, +)")

    def multiplicative_group(self):
        """Die Elemente außer 0 mit der Multiplikation, als Gruppe (die 1 zuerst)."""
        return groups.Group(self.mul[1:, 1:] - 1, [self.text(a) for a in range(1, self.q)], f"({self.name} ohne 0, ·)")

    def frame(self):
        """Tabelle der Elemente: Nummer, Bits bzw. Ziffern, Polynom, Inverses, Ordnung."""
        zeilen = []
        for a in range(self.q):
            ziffern = "".join(str((a // self.p ** i) % self.p) for i in range(self.k - 1, -1, -1))
            zeilen.append({"Nummer": a, "Ziffern": ziffern, "Polynom": self.text(a),
                           "Inverses": "" if a == 0 else self.text(self.inverse(a)),
                           "Ordnung": "" if a == 0 else self.element_order(a)})
        return pd.DataFrame(zeilen).set_index("Nummer")


def order_counts(feld):
    """Wie viele Elemente ≠ 0 welche Ordnung haben. In einem Körper ist diese Gruppe zyklisch: Zu jedem Teiler d von
    q - 1 gibt es genau φ(d) Elemente der Ordnung d."""
    ordnungen = pd.Series([feld.element_order(a) for a in range(1, feld.q)]).value_counts().sort_index()
    phi = [sum(gcd(a, d) == 1 for a in range(1, d + 1)) for d in ordnungen.index]
    return pd.DataFrame({"Elemente": ordnungen.values, "φ(Ordnung)": phi}, index=pd.Index(ordnungen.index, name="Ordnung")).T


def facts(feld):
    """Was das Abzählen über den Körper sagt: Axiome, die beiden Gruppen, primitive Elemente."""
    werte = dict(feld.axioms())
    if feld.q <= 64:                                             # die Isomorphie-Suche lohnt nur für kleine Körper
        zp = groups.cyclic(feld.p)
        produkt = zp
        for _ in range(feld.k - 1):
            produkt = groups.direct_product(produkt, zp)
        werte[f"Addition isomorph zu {produkt.name}"] = "ja" if groups.isomorphism(feld.additive_group(), produkt) else "nein"
        zyklisch = groups.cyclic(feld.q - 1)
        werte[f"Multiplikation ohne 0 isomorph zu {zyklisch.name}"] = \
            "ja" if groups.isomorphism(feld.multiplicative_group(), zyklisch) else "nein"
    werte["primitive Elemente"] = len(feld.primitive_elements())
    return pd.Series(werte, name=feld.name)


def aes_text():
    """Der Körper, in dem AES rechnet: GF(256) mit dem Polynom x⁸ + x⁴ + x³ + x + 1."""
    aes = Field(2, (1, 1, 0, 1, 1, 0, 0, 0, 1))
    a = aes.axioms()
    return (f"GF(256) von AES: {a['Elemente ≠ 0 mit Inversem']} Elemente ≠ 0 haben ein Inverses. Das Inverse von 0x53 ist "
            f"{aes.inverse(0x53):#04x}; 0x57 · 0x83 = {int(aes.mul[0x57, 0x83]):#04x}. Ordnung von 0x02: {aes.element_order(2)}, "
            f"von 0x03: {aes.element_order(3)}; {len(aes.primitive_elements())} Elemente erzeugen alle 255.")
