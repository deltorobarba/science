"""Notebook algebra: Ringe und endliche Körper.

Die Reste modulo n kann man addieren und multiplizieren (ein Ring). Teilen kann man nur, wenn n eine Primzahl ist
(ein Körper). Körper mit p^k Elementen entstehen anders: als Polynome über GF(p), gerechnet modulo einem Polynom
vom Grad k, das sich nicht zerlegen lässt. Dieses Modul zählt Nullteiler, sucht unzerlegbare Polynome durch
Probedivision, baut die Körper als Additions- und Multiplikationstafel und prüft sie durch Abzählen. Der Körper mit
256 Elementen ist der, in dem die Verschlüsselung AES rechnet. Schritte 9, 10 und 11 des Notebooks. Keine Daten von außen.
"""
import itertools
from math import gcd

import numpy as np
import pandas as pd

import groups

HOCH = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
TIEF = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


# ----- Die Ringe Z_n -----
def mul_table(n):
    """Multiplikationstafel der Reste modulo n."""
    a = np.arange(n)
    return np.outer(a, a) % n


def zero_divisors(n):
    """Reste a ≠ 0, zu denen es ein b ≠ 0 mit a·b = 0 gibt."""
    t = mul_table(n)
    return [a for a in range(1, n) if (t[a, 1:] == 0).any()]


def ideals_frame(n):
    """Alle echten Ideale I = (d) in ℤ_n: Elemente, Zahl der Nebenklassen, Faktorring ℤ_n/I und ob dieser ein Körper
    ist (genau dann, wenn I maximal, also d eine Primzahl ist)."""
    zeilen = []
    for d in range(2, n):
        if n % d == 0:
            elem = ", ".join(str(x) for x in range(0, n, d))
            null = zero_divisors(d)
            zeilen.append({
                "Ideal I": f"({d}) = {{{elem}}}",
                "Nebenklassen": d,
                "Faktorring ℤₙ/I": f"≅ ℤ{str(d).translate(TIEF)}",
                "Nullteiler in ℤₙ/I": ", ".join(map(str, null)) if null else "keine",
                "Faktorring ist": "Körper (I maximal)" if not null else "Ring mit Nullteilern",
            })
    return pd.DataFrame(zeilen).set_index("Ideal I")


def matrix_ring_text():
    """Kleines Beispiel für einen nicht-kommutativen Ring mit Nullteilern: 2×2-Matrizen."""
    a, b = np.array([[1, 0], [0, 0]]), np.array([[0, 0], [1, 0]])
    zeige = lambda m: "[[" + "], [".join(", ".join(str(int(x)) for x in zeile) for zeile in m) + "]]"
    return (f"Nicht-kommutativer Ring (2×2-Matrizen): A = {zeige(a)}, B = {zeige(b)}. A·B = {zeige(a @ b)} = 0, obwohl "
            f"A ≠ 0 und B ≠ 0 (Nullteiler). B·A = {zeige(b @ a)} ≠ 0, also A·B ≠ B·A.")


def zero_divisor_text(moduln):
    """Je Modul n die Einheiten (ggT(a, n) = 1) und die Nullteiler (ggT(a, n) > 1), jeder Nullteiler mit dem Faktor
    n/ggT, der ihn zu einem Vielfachen von n macht. Beides wird gegen die Multiplikationstafel geprüft."""
    zeilen = []
    for n in moduln:
        t = mul_table(n)
        einheiten = [a for a in range(1, n) if gcd(a, n) == 1]
        teiler = [a for a in range(1, n) if gcd(a, n) > 1]
        assert teiler == zero_divisors(n) and einheiten == [a for a in range(1, n) if (t[a] == 1).any()]
        produkte = ", ".join(f"{a}·{n // gcd(a, n)} = {a * n // gcd(a, n)}" for a in teiler)
        zeilen.append(f"ℤ{str(n).translate(TIEF)}: Einheiten {', '.join(map(str, einheiten))} (ggT mit {n} ist 1). Nullteiler "
                      f"{', '.join(map(str, teiler))} (ggT mit {n} größer als 1): {produkte}; jedes Produkt ist ein Vielfaches von {n}, also 0.")
    return "\n".join(zeilen)


def _faktoren(n):
    teile, t = [], 2
    while n > 1:
        while n % t == 0:
            teile.append(t)
            n //= t
        t += 1
    return teile


# ----- Die Ideale von ℤ über (n): Teilbarkeit als Enthaltensein -----
def ideal_lattice(n):
    """Die Ideale (d) von ℤ, die (n) enthalten: eines je Teiler d von n. Rückgabe: die Teiler, je Teiler die Zahl
    seiner Primfaktoren (Stufe im Hasse-Diagramm) und die Kanten (a, b): (b) liegt direkt in (a), b = a · Primzahl."""
    teiler = [d for d in range(1, n + 1) if n % d == 0]
    stufe = {d: len(_faktoren(d)) for d in teiler}
    kanten = [(a, b) for a in teiler for b in teiler if b % a == 0 and stufe[b] == stufe[a] + 1]
    return teiler, stufe, kanten


def multiples(d, grenze):
    """Die Elemente des Ideals (d) von −grenze bis grenze."""
    return {k for k in range(-grenze, grenze + 1) if k % d == 0}


def bezout(a, b):
    """Die kürzeste Darstellung ggT(a, b) = a·x + b·y, als Text mit dem positiven Glied zuerst (2 = 6 − 4)."""
    g = gcd(a, b)
    x, y = min(((x, y) for x in range(-b, b + 1) for y in range(-a, a + 1) if a * x + b * y == g),
               key=lambda t: (abs(t[0]) + abs(t[1]), -t[0]))
    glieder = sorted(((x, a), (y, b)), key=lambda t: -t[0])
    text = ""
    for faktor, zahl in glieder:
        if faktor:
            betrag = str(zahl) if abs(faktor) == 1 else f"{abs(faktor)}·{zahl}"
            text += (" − " if faktor < 0 else " + " if text else "") + betrag
    return f"{g} = {text}"


def lattice_text(n, paar):
    """Proben durch Abzählen: a teilt b genau dann, wenn (b) ⊆ (a); die maximalen Ideale; Summe und Schnitt des Paars."""
    a, b = paar
    teiler, stufe, _ = ideal_lattice(n)
    grenze = n * n
    passt = all((y % x == 0) == (multiples(y, grenze) <= multiples(x, grenze)) for x in teiler for y in teiler)
    prim = [d for d in teiler if stufe[d] == 1]
    g, k = gcd(a, b), a * b // gcd(a, b)
    weit = range(-grenze, grenze + 1)
    summe = {a * x + b * y for x in weit for y in weit if abs(a * x + b * y) <= grenze}
    assert summe == multiples(g, grenze) and multiples(a, grenze) & multiples(b, grenze) == multiples(k, grenze)
    return (f"Über ({n}) liegen {len(teiler)} Ideale von ℤ, eines je Teiler von {n}: {', '.join(f'({d})' for d in teiler)}. "
            f"Für alle {len(teiler) ** 2} Paare gilt „a teilt b genau dann, wenn (b) ⊆ (a)“: {'ja' if passt else 'nein'} "
            f"(verglichen an den Elementen von −{grenze} bis {grenze}).\n"
            f"Maximal sind {' und '.join(f'({p})' for p in prim)}, erzeugt von den Primteilern von {n}: "
            f"{' und '.join(f'ℤ/({p}) = ℤ{str(p).translate(TIEF)}' for p in prim)} sind Körper.\n"
            f"Summe ({a}) + ({b}) = ({g}), der ggT, denn {bezout(a, b)} liegt darin. Schnitt ({a}) ∩ ({b}) = ({k}), das kgV.")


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


def poly_text(f, variable="x"):
    """Polynom als Text, der höchste Grad zuerst: x³ + x + 1."""
    teile = []
    for grad in range(len(f) - 1, -1, -1):
        c = f[grad]
        if c:
            kern = "" if grad == 0 else variable + ("" if grad == 1 else str(grad).translate(HOCH))
            teile.append((str(c) if c != 1 or grad == 0 else "") + kern)
    return " + ".join(teile) or "0"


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


# ----- Für welche n gibt es einen Körper? -----
def field_frame(zahlen):
    """Für jedes n: die Nullteiler modulo n, ob die Reste modulo n ein Körper sind, und der Körper mit n Elementen.
    Für n = p^k mit k > 1 wird er aus Polynomen über GF(p) gebaut, modulo dem unzerlegbaren Polynom mit den kleinsten
    Koeffizienten; gezählt wird, ob darin jedes Element ungleich 0 ein Inverses hat."""
    zeilen = {}
    for n in zahlen:
        teiler = _faktoren(n)
        p, k = teiler[0], len(teiler)
        null = len(zero_divisors(n))
        koerper, polynom = "keiner", "–"
        if k == 1:
            koerper = f"Reste modulo {n}"
        elif len(set(teiler)) == 1:
            modulus = min(irreducible(p, k), key=lambda f: sum(c * p ** i for i, c in enumerate(f)))
            f = Field(p, modulus)
            assert (f.mul[1:, 1:] == 1).any(axis=1).all()
            koerper, polynom = f"GF({n})", poly_text(modulus)
        zeilen[n] = {"n ist": "Primzahl" if k == 1 else " · ".join(map(str, teiler)), "Nullteiler modulo n": null,
                     "Reste modulo n sind ein Körper": "nein" if null else "ja", "Körper mit n Elementen": koerper,
                     "gebaut modulo": polynom}
    return pd.DataFrame(zeilen).T.rename_axis("n")
