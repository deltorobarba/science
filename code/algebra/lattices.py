"""Notebook algebra: Verbände (lattices), Ordnung mit Infimum und Supremum.

Ein Verband ist eine Halbordnung, in der je zwei Elemente ein Infimum a ∧ b (größte untere Schranke) und ein Supremum
a ∨ b (kleinste obere Schranke) haben. Dieses Modul baut drei Verbände als Elemente mit einer Ordnung: die Teilmengen
einer Menge (∩ und ∪), die Teiler einer Zahl (ggT und kgV) und die Untergruppen einer Gruppe (Schnitt und erzeugte
Untergruppe, Modul groups). ∧ und ∨ werden aus der Ordnung abgelesen; Absorption, Distributivgesetz und Komplemente
werden durch Abzählen geprüft. Schritt 12 des Notebooks. Keine Daten von außen.
"""
import itertools

TIEF = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


class Lattice:
    """Endliche Halbordnung: le[i][j] heißt Element i ≤ Element j. Die Namen dienen nur der Ausgabe."""

    def __init__(self, elemente, kleiner, namen, name, ops):
        self.elemente = list(elemente)
        self.n = len(self.elemente)
        self.le = [[kleiner(a, b) for b in self.elemente] for a in self.elemente]
        self.names = list(namen)
        self.name = name
        self.ops = ops                     # wie ∧ und ∨ hier heißen, etwa ("∩", "∪")

    def _extrem(self, kandidaten, oben):
        """Das größte (oben=False) bzw. kleinste (oben=True) Element einer Menge, falls es eines gibt."""
        for k in kandidaten:
            if all((self.le[k][m] if oben else self.le[m][k]) for m in kandidaten):
                return k
        return None

    def meet(self, i, j):
        """Infimum: die größte gemeinsame untere Schranke."""
        return self._extrem([k for k in range(self.n) if self.le[k][i] and self.le[k][j]], oben=False)

    def join(self, i, j):
        """Supremum: die kleinste gemeinsame obere Schranke."""
        return self._extrem([k for k in range(self.n) if self.le[i][k] and self.le[j][k]], oben=True)

    def bottom(self):
        return self._extrem(list(range(self.n)), oben=True)

    def top(self):
        return self._extrem(list(range(self.n)), oben=False)

    def covers(self):
        """Die Kanten des Hasse-Diagramms: (i, j) mit i < j und nichts dazwischen."""
        return [(i, j) for i in range(self.n) for j in range(self.n) if i != j and self.le[i][j]
                and not any(k not in (i, j) and self.le[i][k] and self.le[k][j] for k in range(self.n))]

    def rank(self):
        """Stufe im Hasse-Diagramm: die Länge der längsten Kette von unten bis zum Element."""
        stufe, kanten = {}, self.covers()
        for i in sorted(range(self.n), key=lambda i: sum(self.le[k][i] for k in range(self.n))):
            stufe[i] = max((stufe[a] + 1 for a, b in kanten if b == i), default=0)
        return stufe

    def is_lattice(self):
        return all(self.meet(i, j) is not None and self.join(i, j) is not None for i in range(self.n) for j in range(self.n))

    def absorption(self):
        """Zahl der Paare, für die a ∧ (a ∨ b) = a und a ∨ (a ∧ b) = a gelten."""
        return sum(self.meet(a, self.join(a, b)) == a and self.join(a, self.meet(a, b)) == a
                   for a in range(self.n) for b in range(self.n))

    def distributive_failures(self):
        """Alle Tripel (a, b, c) mit a ∧ (b ∨ c) ≠ (a ∧ b) ∨ (a ∧ c)."""
        return [(a, b, c) for a, b, c in itertools.product(range(self.n), repeat=3)
                if self.meet(a, self.join(b, c)) != self.join(self.meet(a, b), self.meet(a, c))]

    def example_failure(self):
        """Das kleinste scheiternde Tripel: möglichst tief im Diagramm, b und c verschieden und ungeordnet."""
        stufe = self.rank()
        tripel = [t for t in self.distributive_failures() if t[1] < t[2]]
        return min(tripel, key=lambda t: (sum(stufe[x] for x in t), stufe[self.join(t[1], t[2])], t), default=None)

    def complements(self):
        """Je Element die Komplemente b mit a ∧ b = unten und a ∨ b = oben."""
        u, o = self.bottom(), self.top()
        return {a: [b for b in range(self.n) if self.meet(a, b) == u and self.join(a, b) == o] for a in range(self.n)}


# ----- Drei Verbände -----
def subsets(k):
    """Die Teilmengen von {1, …, k}, geordnet durch ⊆."""
    menge = range(1, k + 1)
    teile = [frozenset(t) for r in range(k + 1) for t in itertools.combinations(menge, r)]
    namen = ["∅" if not t else "{" + ", ".join(map(str, sorted(t))) + "}" for t in teile]
    return Lattice(teile, lambda a, b: a <= b, namen, "Teilmengen von {" + ", ".join(map(str, menge)) + "}", ("∩", "∪"))


def divisors(n):
    """Die Teiler von n, geordnet durch „teilt“."""
    teiler = [d for d in range(1, n + 1) if n % d == 0]
    return Lattice(teiler, lambda a, b: b % a == 0, list(map(str, teiler)), f"Teiler von {n}", ("ggT", "kgV"))


def _erzeuger(g, h):
    """Ein kürzester Erzeuger einer Untergruppe als Name: ⟨r⟩, ⟨r², s⟩; {e} und die ganze Gruppe heißen so."""
    if len(h) == 1:
        return "{e}"
    if len(h) == g.order:
        return g.name
    for k in range(1, len(h) + 1):
        for erz in itertools.combinations(sorted(h), k):
            if g.generate(erz) == h:
                return "⟨" + ", ".join(g.names[x] for x in erz) + "⟩"


def subgroups(g):
    """Die Untergruppen einer Gruppe (Modul groups), geordnet durch ⊆; ∨ ist die erzeugte Untergruppe."""
    teile = g.subgroups()
    return Lattice(teile, lambda a, b: a <= b, [_erzeuger(g, h) for h in teile], f"Untergruppen von {g.name}",
                   ("Schnitt", "erzeugte Untergruppe"))


# ----- Sätze für das Notebook -----
def lattice_text(verbaende):
    """Je Verband eine Zeile: ∧ und ∨ vorhanden, Absorption, Distributivgesetz, Komplemente; dazu ein Gegenbeispiel."""
    zeilen = []
    for v in verbaende:
        paare, tripel = v.n ** 2, v.n ** 3
        fehler = v.distributive_failures()
        komp = v.complements()
        ohne = [v.names[a] for a in range(v.n) if not komp[a]]
        teil = (f"{v.name} ({v.ops[0]} und {v.ops[1]}): {v.n} Elemente, ∧ und ∨ für alle {paare} Paare: "
                f"{'ja' if v.is_lattice() else 'nein'}, Absorption für {v.absorption()} von {paare} Paaren. ")
        teil += ("Distributiv in allen " + f"{tripel} Tripeln" if not fehler
                 else f"Distributiv in {tripel - len(fehler)} von {tripel} Tripeln")
        teil += (", jedes Element hat ein Komplement." if not ohne
                 else f"; ohne Komplement: {', '.join(ohne)}.")
        zeilen.append(teil)
        if fehler:
            a, b, c = v.example_failure()
            n = v.names
            zeilen.append(f"  Gegenbeispiel: {n[a]} ∧ ({n[b]} ∨ {n[c]}) = {n[a]} ∧ {n[v.join(b, c)]} = "
                          f"{n[v.meet(a, v.join(b, c))]}, aber ({n[a]} ∧ {n[b]}) ∨ ({n[a]} ∧ {n[c]}) = "
                          f"{n[v.meet(a, b)]} ∨ {n[v.meet(a, c)]} = {n[v.join(v.meet(a, b), v.meet(a, c))]}.")
    return "\n".join(zeilen)
