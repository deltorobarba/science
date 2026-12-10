"""Notebook algebra: endliche Gruppen zum Nachrechnen.

Eine Gruppe ist hier ihre Verknüpfungstafel (ein Feld aus Nummern) mit den Namen der Elemente. Die meisten Gruppen
entstehen aus Permutationen: Ein Element ist ein Tupel, das zu jedem Punkt sein Bild nennt. Das Produkt a·b heißt
überall "erst b, dann a", wie bei Funktionen. Alles wird durch Abzählen bestimmt (Axiome, Untergruppen, Nebenklassen,
Klassen, Faktorgruppen, Isomorphie); das geht, weil die Gruppen klein sind. Schritte 2, 3 und 5 des Notebooks; die
Module structures, actions, characters, molecules, fields und stabilizer bauen darauf auf. Keine Daten von außen.
"""
import itertools
from collections import Counter

import numpy as np
import pandas as pd

HOCH = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
TIEF = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


# ----- Permutationen -----
def compose(a, b):
    """Produkt a·b zweier Permutationen: erst b, dann a."""
    return tuple(a[i] for i in b)


def cycles(perm):
    """Zerlegung in Zyklen, auch die der Länge 1."""
    offen, zyklen = set(range(len(perm))), []
    while offen:
        start = min(offen)
        zyklus, x = [], start
        while x in offen:
            offen.remove(x)
            zyklus.append(x)
            x = perm[x]
        zyklen.append(tuple(zyklus))
    return zyklen


def cycle_text(perm):
    """Zyklenschreibweise mit Punkten ab 1, zum Beispiel (1 2 3)(4 5); die Identität heißt e."""
    teile = ["(" + " ".join(str(x + 1) for x in z) + ")" for z in cycles(perm) if len(z) > 1]
    return "".join(teile) or "e"


def sign(perm):
    """Vorzeichen +1 oder -1: gerade oder ungerade Zahl von Vertauschungen."""
    return (-1) ** (len(perm) - len(cycles(perm)))


def closure(erzeuger):
    """Alle Permutationen, die sich aus den Erzeugern zusammensetzen lassen."""
    erzeuger = [tuple(g) for g in erzeuger]
    e = tuple(range(len(erzeuger[0])))
    gesehen, offen = {e}, [e]
    while offen:
        x = offen.pop()
        for g in erzeuger:
            y = compose(g, x)
            if y not in gesehen:
                gesehen.add(y)
                offen.append(y)
    return gesehen


# ----- Die Gruppe -----
class Group:
    """Endliche Gruppe: table[i, j] ist die Nummer von (Element i)·(Element j). Element 0 ist das neutrale."""

    def __init__(self, table, names, name, perms=None):
        self.table = np.asarray(table)
        self.names = list(names)
        self.name = name
        self.perms = perms
        self.order = len(self.names)
        self.identity = 0
        self.inv = np.argmax(self.table == self.identity, axis=1)

    @classmethod
    def from_perms(cls, perms, name, names=None):
        """Gruppe aus einer Liste von Permutationen (die Identität zuerst)."""
        perms = [tuple(p) for p in perms]
        nummer = {p: i for i, p in enumerate(perms)}
        table = [[nummer[compose(a, b)] for b in perms] for a in perms]
        return cls(table, names or [cycle_text(p) for p in perms], name, perms)

    # --- Rechnen ---
    def element_order(self, i):
        """Kleinste Zahl k mit (Element i) hoch k = neutrales Element."""
        k, x = 1, i
        while x != self.identity:
            x, k = self.table[x, i], k + 1
        return k

    def order_profile(self):
        """Wie viele Elemente welche Ordnung haben, als Dict {Ordnung: Anzahl}."""
        return dict(sorted(Counter(self.element_order(i) for i in range(self.order)).items()))

    def is_abelian(self):
        return bool((self.table == self.table.T).all())

    def axioms(self):
        """Prüft die vier Gruppenaxiome durch Abzählen und sagt, wie viele Fälle es waren."""
        t, n = self.table, self.order
        return {"Produkte in der Menge": f"{int(((t >= 0) & (t < n)).sum())} von {n * n}",
                "Assoziativ, (ab)c = a(bc)": f"{int((t[t] == t[:, t]).sum())} von {n ** 3} Tripeln",
                "Neutrales Element": self.names[self.identity] if (t[0] == np.arange(n)).all() and (t[:, 0] == np.arange(n)).all() else "fehlt",
                "Inverse": f"{int((t[np.arange(n), self.inv] == 0).sum())} von {n} Elementen"}

    def commuting_pairs(self):
        """Zahl der geordneten Paare (a, b) mit ab = ba."""
        return int((self.table == self.table.T).sum())

    def center(self):
        """Elemente, die mit allen vertauschen."""
        return [i for i in range(self.order) if (self.table[i] == self.table[:, i]).all()]

    def conjugacy_classes(self):
        """Klassen konjugierter Elemente {g x g⁻¹}; die Klasse des neutralen Elements zuerst."""
        offen, klassen = set(range(self.order)), []
        for x in range(self.order):
            if x in offen:
                klasse = sorted({int(self.table[self.table[g, x], self.inv[g]]) for g in range(self.order)})
                offen -= set(klasse)
                klassen.append(klasse)
        return klassen

    # --- Untergruppen ---
    def generate(self, erzeuger):
        """Die von den Elementen erzeugte Untergruppe als Menge von Nummern."""
        erzeuger = list(erzeuger)
        gesehen, offen = {self.identity}, [self.identity]
        while offen:
            x = offen.pop()
            for g in erzeuger:
                y = int(self.table[g, x])
                if y not in gesehen:
                    gesehen.add(y)
                    offen.append(y)
        return frozenset(gesehen)

    def generators(self):
        """Eine kleine Menge von Erzeugern (gierig gewählt, Elemente hoher Ordnung zuerst)."""
        reihenfolge = sorted(range(self.order), key=lambda i: -self.element_order(i))
        erz, erzeugt = [], frozenset([self.identity])
        for g in reihenfolge:
            if g not in erzeugt:
                erz.append(g)
                erzeugt = self.generate(erz)
            if len(erzeugt) == self.order:
                break
        return erz

    def subgroups(self):
        """Alle Untergruppen, nach Größe sortiert. Gesucht wird, indem zu jeder gefundenen Untergruppe ein weiteres
        Element dazukommt und man schaut, was die beiden erzeugen."""
        start = frozenset([self.identity])
        gefunden, offen = {start: []}, [start]
        while offen:
            h = offen.pop()
            for g in range(self.order):
                if g not in h:
                    k = self.generate(gefunden[h] + [g])
                    if k not in gefunden:
                        gefunden[k] = gefunden[h] + [g]
                        offen.append(k)
        return sorted(gefunden, key=lambda u: (len(u), sorted(u)))

    def is_normal(self, h):
        """Normalteiler: g h g⁻¹ liegt für jedes g wieder in der Untergruppe."""
        return all(int(self.table[self.table[g, x], self.inv[g]]) in h for g in range(self.order) for x in h)

    def cosets(self, h):
        """Linksnebenklassen gH; die Untergruppe selbst zuerst."""
        offen, klassen = set(range(self.order)), []
        for g in range(self.order):
            if g in offen:
                klasse = frozenset(int(self.table[g, x]) for x in h)
                offen -= klasse
                klassen.append(klasse)
        return klassen

    def quotient(self, h):
        """Faktorgruppe G/H für einen Normalteiler H: Die Elemente sind die Nebenklassen."""
        klassen = self.cosets(h)
        wo = {g: i for i, k in enumerate(klassen) for g in k}
        table = [[wo[int(self.table[min(a), min(b)])] for b in klassen] for a in klassen]
        namen = ["{" + ", ".join(self.names[g] for g in sorted(k)) + "}" for k in klassen]
        return Group(table, namen, f"{self.name}/H")

    def text(self, menge):
        """Namen einer Menge von Elementen, zum Beispiel {e, r²}."""
        return "{" + ", ".join(self.names[g] for g in sorted(menge)) + "}"


# ----- Bekannte Gruppen -----
def cyclic(n):
    """Zyklische Gruppe Z_n: die Reste 0 … n-1 mit der Addition modulo n."""
    perms = [tuple((i + k) % n for i in range(n)) for k in range(n)]
    return Group.from_perms(perms, "Z" + str(n).translate(TIEF), [str(k) for k in range(n)])


def dihedral(n):
    """Diedergruppe D_n: die 2n Symmetrien eines regelmäßigen n-Ecks mit den Ecken 0 … n-1.

    r dreht um eine Ecke weiter (Ecke i geht auf den Platz von i+1), s spiegelt an der Achse durch Ecke 0.
    Die Elemente heißen e, r, r², … und s, sr, sr², … (sr: erst drehen, dann spiegeln)."""
    def name(basis, k):
        return basis if k == 1 else basis + str(k).translate(HOCH)
    drehungen = [tuple((i + k) % n for i in range(n)) for k in range(n)]
    spiegelungen = [tuple((-(i + k)) % n for i in range(n)) for k in range(n)]
    namen = ["e"] + [name("r", k) for k in range(1, n)] + ["s"] + [name("sr", k) for k in range(1, n)]
    return Group.from_perms(drehungen + spiegelungen, "D" + str(n).translate(TIEF), namen)


def symmetric(n):
    """Symmetrische Gruppe S_n: alle n! Permutationen von n Punkten."""
    perms = sorted(itertools.permutations(range(n)), key=lambda p: (sum(i != x for i, x in enumerate(p)), p))
    return Group.from_perms(perms, "S" + str(n).translate(TIEF))


def alternating(n):
    """Alternierende Gruppe A_n: die geraden Permutationen."""
    perms = [p for p in symmetric(n).perms if sign(p) == 1]
    return Group.from_perms(perms, "A" + str(n).translate(TIEF))


def quaternion():
    """Quaternionengruppe Q₈: ±1, ±i, ±j, ±k mit i² = j² = k² = ijk = -1."""
    namen = ["1", "-1", "i", "-i", "j", "-j", "k", "-k"]
    einheiten = {(1, 1): (-1, 0), (1, 2): (1, 3), (2, 1): (-1, 3), (2, 2): (-1, 0), (1, 3): (-1, 2), (3, 1): (1, 2),
                 (2, 3): (1, 1), (3, 2): (-1, 1), (3, 3): (-1, 0)}

    def mal(a, b):                                   # Element = (Vorzeichen, Einheit 0..3 für 1, i, j, k)
        (sa, ua), (sb, ub) = a, b
        s, u = (1, ua + ub) if 0 in (ua, ub) else einheiten[(ua, ub)]
        return (sa * sb * s, u)
    elemente = [(s, u) for u in range(4) for s in (1, -1)]
    nummer = {x: i for i, x in enumerate(elemente)}
    return Group([[nummer[mal(a, b)] for b in elemente] for a in elemente], namen, "Q₈")


def direct_product(g, h):
    """Direktes Produkt G × H: Paare, komponentenweise verknüpft."""
    paare = [(a, b) for a in range(g.order) for b in range(h.order)]
    nummer = {p: i for i, p in enumerate(paare)}
    table = [[nummer[(int(g.table[a, c]), int(h.table[b, d]))] for (c, d) in paare] for (a, b) in paare]
    return Group(table, [f"({g.names[a]}, {h.names[b]})" for a, b in paare], f"{g.name}×{h.name}")


# ----- Vergleichen -----
def isomorphism(g, h):
    """Sucht eine Abbildung G -> H, die eins zu eins ist und Produkte erhält. Gibt die Liste der Bilder oder None.

    Es reicht, die Bilder weniger Erzeuger zu raten (nur Elemente derselben Ordnung kommen in Frage) und den Rest
    daraus auszurechnen."""
    if g.order != h.order or g.order_profile() != h.order_profile():
        return None
    erz = g.generators()
    kandidaten = [[y for y in range(h.order) if h.element_order(y) == g.element_order(x)] for x in erz]
    for bilder in itertools.product(*kandidaten):
        phi, offen, ok = {g.identity: h.identity}, [g.identity], True
        while offen and ok:
            x = offen.pop()
            for a, b in zip(erz, bilder):
                y, z = int(g.table[a, x]), int(h.table[b, phi[x]])
                if y not in phi:
                    phi[y] = z
                    offen.append(y)
                elif phi[y] != z:
                    ok = False
                    break
        if ok and len(set(phi.values())) == g.order:
            liste = [phi[i] for i in range(g.order)]
            if is_homomorphism(g, h, liste):
                return liste
    return None


def is_homomorphism(g, h, phi):
    """Prüft phi(ab) = phi(a) phi(b) für alle Paare."""
    phi = np.asarray(phi)
    return bool((phi[g.table] == h.table[np.ix_(phi, phi)]).all())


def kernel(g, h, phi):
    """Alles, was auf das neutrale Element von H geht."""
    return frozenset(i for i in range(g.order) if phi[i] == h.identity)


# ----- Tabellen für das Notebook -----
def cayley_frame(g):
    """Verknüpfungstafel mit Namen: Zeile a, Spalte b, Eintrag a·b (erst b, dann a)."""
    namen = np.array(g.names)
    return pd.DataFrame(namen[g.table], index=pd.Index(g.names, name="a·b"), columns=g.names)


def subgroup_frame(g):
    """Jede Untergruppe mit Ordnung, Index (Zahl der Nebenklassen) und ob sie Normalteiler ist."""
    zeilen = [{"Untergruppe": g.text(h), "Ordnung": len(h), "Index": g.order // len(h),
               "Ordnung × Index": len(h) * len(g.cosets(h)), "Normalteiler": "ja" if g.is_normal(h) else "nein"}
              for h in g.subgroups()]
    return pd.DataFrame(zeilen)


def subgroup_counts(g):
    """Zu jedem Teiler der Gruppenordnung: wie viele Untergruppen dieser Größe es gibt (0 ist möglich)."""
    zahl = Counter(len(h) for h in g.subgroups())
    teiler = [d for d in range(1, g.order + 1) if g.order % d == 0]
    return pd.DataFrame({"Untergruppen": [zahl.get(d, 0) for d in teiler]}, index=pd.Index(teiler, name="Ordnung")).T


def class_frame(g):
    """Die Klassen konjugierter Elemente mit Größe und Ordnung ihrer Elemente."""
    return pd.DataFrame([{"Klasse": g.text(k), "Größe": len(k), "Ordnung der Elemente": g.element_order(k[0])}
                         for k in g.conjugacy_classes()])


def compare_frame(gruppen):
    """Kennzahlen mehrerer Gruppen nebeneinander: Größe, abelsch, wie viele Elemente welche Ordnung haben, Klassen,
    Zentrum, Untergruppen."""
    ordnungen = sorted({o for g in gruppen for o in g.order_profile()})
    zeilen = {}
    for g in gruppen:
        profil = g.order_profile()
        zeilen[g.name] = {"Elemente": g.order, "abelsch": "ja" if g.is_abelian() else "nein",
                          **{f"mit Ordnung {o}": profil.get(o, 0) for o in ordnungen},
                          "Klassen": len(g.conjugacy_classes()), "Zentrum": len(g.center()),
                          "Untergruppen": len(g.subgroups())}
    return pd.DataFrame(zeilen).T


def isomorphism_frame(gruppen):
    """Tabelle "ja" oder "nein": Ist Gruppe i isomorph zu Gruppe j?"""
    namen = [g.name for g in gruppen]
    werte = [["ja" if isomorphism(a, b) is not None else "nein" for b in gruppen] for a in gruppen]
    return pd.DataFrame(werte, index=namen, columns=namen)


# ----- Homomorphismen -----
def sign_map(g):
    """Das Vorzeichen als Abbildung in Z₂: gerade Permutationen auf 0, ungerade auf 1."""
    return [0 if sign(p) == 1 else 1 for p in g.perms]


def homomorphism_facts(g, h, phi, name):
    """Der Homomorphiesatz zum Nachzählen: Kern, Bild, |G| = |Kern| · |Bild| und G/Kern isomorph zum Bild."""
    phi = [int(x) for x in phi]
    treu = int((np.asarray(phi)[g.table] == h.table[np.ix_(phi, phi)]).sum())
    kern, bild = kernel(g, h, phi), sorted(set(phi))
    wo = {x: i for i, x in enumerate(bild)}
    bildgruppe = Group([[wo[int(h.table[a, b])] for b in bild] for a in bild], [h.names[x] for x in bild], "Bild")
    return pd.Series({"erhält Produkte": f"{treu} von {g.order ** 2} Paaren",
                      "Kern": f"{len(kern)} Elemente, Normalteiler: " + ("ja" if g.is_normal(kern) else "nein"),
                      "Bild": f"{len(bild)} Elemente",
                      "|G| = |Kern| · |Bild|": f"{g.order} = {len(kern)} · {len(bild)}",
                      "G / Kern isomorph zum Bild": "ja" if isomorphism(g.quotient(kern), bildgruppe) else "nein"}, name=name)


def isomorphic_pairs(gruppen):
    """Zahl der Paare verschiedener Gruppen aus der Liste, die isomorph sind, und Zahl aller Paare."""
    paare = list(itertools.combinations(gruppen, 2))
    return sum(isomorphism(a, b) is not None for a, b in paare), len(paare)
