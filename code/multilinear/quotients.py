"""Notebook multilinear: die Tensoralgebra und ihre Quotienten nach einer einzigen Relation.

Ein Element der Tensoralgebra T(V) ist eine Summe von Monomen (Produkten von Basisvektoren, im Code 'wort');
multipliziert wird durch Hintereinanderschreiben. Jeder Quotient fügt eine Relation für zwei benachbarte Faktoren hinzu:

    e_j e_i = s · e_i e_j + Rest(j, i)   für j > i,          e_i e_i = Quadrat(i)   (nur für s = −1)

mit s = −1 (antikommutativ) oder s = +1 (kommutativ). Ohne Rest sind das die äußere und die symmetrische Algebra, mit
einer Zahl als Rest die Clifford-Algebra (symmetrische Form) und die Weyl-Algebra (antisymmetrische Form), mit einem
Vektor als Rest die einhüllende Algebra einer Lie-Algebra. Das Modul sortiert die Faktoren jedes Monoms mit dieser
Relation aufsteigend (Normalform) und rechnet damit Produkte. Geprüft wird auf einem zweiten Weg: Dimensionen über
den Rang des Ideals, Produkte über Matrizen. Schritte 4 bis 12. Keine Daten von außen.
"""
import itertools
import math
from fractions import Fraction

import numpy as np
import pandas as pd

HOCH = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
TIEF = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def de(wert, fmt=".2f"):
    """Zahl als Text mit Dezimalkomma und echtem Minuszeichen."""
    text = format(wert, fmt).replace(".", ",")
    return "−" + text[1:] if text.startswith("-") else text


def _null(c):
    """Koeffizient 0? Gleitkommazahlen mit Toleranz, alles andere (ganze Zahlen, Brüche, Symbole) genau."""
    if isinstance(c, (float, complex, np.floating, np.complexfloating)):
        return abs(c) < 1e-12
    return c == 0


def _py(x):
    """numpy-Zahl als Python-Zahl (ganze Zahlen bleiben genau)."""
    return x.item() if hasattr(x, "item") else x


def _zahl(c):
    """Koeffizient als Text: ganze Zahlen und Brüche genau, Gleitkommazahlen mit drei Stellen."""
    if isinstance(c, (int, np.integer)):
        return str(abs(int(c)))
    if isinstance(c, Fraction):
        return str(abs(c.numerator)) if c.denominator == 1 else f"{abs(c.numerator)}/{c.denominator}"
    if isinstance(c, (float, np.floating)):
        return de(abs(float(c)), ".3g")
    return f"({c})"


class Algebra:
    """Tensoralgebra über n Basisvektoren mit einer Relation für das Vertauschen zweier benachbarter Faktoren."""

    def __init__(self, name, n, vorzeichen=None, rest=None, quadrat=None, namen=None, regel=""):
        self.name, self.n, self.s, self.regel = name, n, vorzeichen, regel
        self.rest = rest or {}                     # {(j, i): {Wort: Koeffizient}} für j > i
        self.quadrat = quadrat or {}               # {i: Zahl}, nur für s = −1
        self.namen = list(namen) if namen else ["e" + str(i + 1).translate(TIEF) for i in range(n)]
        self._normal = {}

    # ----- Normalform -----
    def ordne(self, wort):
        """Schreibt ein Monom als Summe von Monomen mit aufsteigend sortierten Faktoren: {Monom: Koeffizient}."""
        if self.s is None:                         # Tensoralgebra ohne Relation: jedes Monom bleibt unverändert
            return {wort: 1}
        if wort in self._normal:
            return self._normal[wort]
        ergebnis = {wort: 1}
        for k in range(len(wort) - 1):
            j, i = wort[k], wort[k + 1]
            if j > i or (j == i and self.s == -1):
                links, rechts, ergebnis = wort[:k], wort[k + 2:], {}
                if j > i:                          # benachbarte Faktoren vertauschen, mit Vorzeichen
                    _dazu(ergebnis, self.ordne(links + (i, j) + rechts), self.s)
                    zusatz = self.rest.get((j, i), {})
                else:                              # e_i e_i wird eine Zahl (0 in der äußeren Algebra)
                    zusatz = {(): self.quadrat.get(i, 0)}
                for mitte, c in zusatz.items():
                    if not _null(c):
                        _dazu(ergebnis, self.ordne(links + mitte + rechts), c)
                break
        self._normal[wort] = ergebnis
        return ergebnis

    # ----- Elemente -----
    def element(self, teile):
        return Element(self, teile)

    def eins(self):
        return Element(self, {(): 1})

    def e(self, *nummern):
        """Das Produkt der Basisvektoren mit diesen Nummern (ab 0), in dieser Reihenfolge."""
        return Element(self, dict(self.ordne(tuple(nummern))))

    def vektor(self, komponenten):
        return Element(self, {(i,): c for i, c in enumerate(komponenten)})

    def basis(self, grad):
        """Die Monome vom Grad grad in Normalform: eine Basis des Teils vom Grad grad."""
        if self.s is None:
            return list(itertools.product(range(self.n), repeat=grad))
        if self.s == -1:
            return list(itertools.combinations(range(self.n), grad))
        return list(itertools.combinations_with_replacement(range(self.n), grad))

    def wort(self, w):
        """Ein Monom als Text: 'e₁e₂', bei kommutativen Algebren mit Potenzen ('a²b')."""
        if not w:
            return "1"
        if self.s == 1:
            gruppen = [(i, len(list(gruppe))) for i, gruppe in itertools.groupby(w)]
            return "".join(self.namen[i] + (str(anzahl).translate(HOCH) if anzahl > 1 else "") for i, anzahl in gruppen)
        return "".join(self.namen[i] for i in w)


def _dazu(ziel, teile, faktor=1):
    for w, c in teile.items():
        neu = ziel.get(w, 0) + faktor * c
        if _null(neu):
            ziel.pop(w, None)
        else:
            ziel[w] = neu


class Element:
    """Summe von Monomen in Normalform mit Koeffizienten; rechnet mit +, −, * und Zahlen."""
    __slots__ = ("alg", "teile")

    def __init__(self, alg, teile):
        self.alg, self.teile = alg, {w: c for w, c in teile.items() if not _null(c)}

    def __add__(self, anderes):
        if not isinstance(anderes, Element):
            anderes = Element(self.alg, {(): anderes})
        summe = dict(self.teile)
        _dazu(summe, anderes.teile)
        return Element(self.alg, summe)

    __radd__ = __add__

    def __neg__(self):
        return Element(self.alg, {w: -c for w, c in self.teile.items()})

    def __sub__(self, anderes):
        return self + (-anderes if isinstance(anderes, Element) else Element(self.alg, {(): -anderes}))

    def __rsub__(self, anderes):
        return (-self) + anderes

    def __mul__(self, anderes):
        if not isinstance(anderes, Element):
            return Element(self.alg, {w: c * anderes for w, c in self.teile.items()})
        produkt = {}
        for (w1, c1), (w2, c2) in itertools.product(self.teile.items(), anderes.teile.items()):
            _dazu(produkt, self.alg.ordne(w1 + w2), c1 * c2)
        return Element(self.alg, produkt)

    def __rmul__(self, zahl):
        return Element(self.alg, {w: zahl * c for w, c in self.teile.items()})

    def __truediv__(self, zahl):
        return Element(self.alg, {w: c / zahl for w, c in self.teile.items()})

    def __eq__(self, anderes):
        return not (self - anderes).teile

    def __hash__(self):
        return hash(frozenset(self.teile.items()))

    def grad(self, k):
        """Der Teil vom Grad k."""
        return Element(self.alg, {w: c for w, c in self.teile.items() if len(w) == k})

    def grade(self):
        return sorted({len(w) for w in self.teile})

    def skalar(self):
        return self.teile.get((), 0)

    def abbilden(self, f):
        """Wendet f auf jeden Koeffizienten an (runden, vereinfachen, ableiten)."""
        return Element(self.alg, {w: f(c) for w, c in self.teile.items()})

    def betrag(self):
        """Größter Betrag eines Koeffizienten (0 für das Nullelement)."""
        return max((abs(c) for c in self.teile.values()), default=0)

    def __repr__(self):
        if not self.teile:
            return "0"
        text = ""
        for w, c in sorted(self.teile.items(), key=lambda t: (len(t[0]), t[0])):
            negativ = not isinstance(c, complex) and getattr(c, "is_real", True) is not False and _negativ(c)
            zahl, wort = _zahl(c), self.alg.wort(w)
            stück = zahl if not w else wort if zahl == "1" else f"{zahl}·{wort}"
            text += (("−" if negativ else "") + stück) if not text else ((" − " if negativ else " + ") + stück)
        return text


def _negativ(c):
    try:
        return bool(c < 0)
    except TypeError:
        return False


# ----- die Tensoralgebra und ihre Quotienten -----
def tensor(n, namen=None):
    return Algebra("Tensoralgebra T(V)", n, None, namen=namen, regel="keine Relation")


def exterior(n, namen=None):
    return Algebra("Äußere Algebra Λ(V)", n, -1, namen=namen, regel="v·v = 0")


def symmetric(n, namen=None):
    return Algebra("Symmetrische Algebra S(V)", n, 1, namen=namen, regel="u·v − v·u = 0")


def clifford(form, namen=None):
    """Clifford-Algebra zu einer symmetrischen Form: Liste der Quadrate (Signatur) oder symmetrische Matrix."""
    g = np.diag(form) if np.ndim(form) == 1 else np.asarray(form)
    n = len(g)
    rest = {(j, i): {(): 2 * _py(g[j][i])} for j in range(n) for i in range(j) if g[j][i] != 0}
    return Algebra("Clifford-Algebra Cl(V, Q)", n, -1, rest, {i: _py(g[i][i]) for i in range(n)}, namen, "v·v = Q(v)")


def weyl(omega, namen=None):
    """Weyl-Algebra zu einer antisymmetrischen Form ω (Matrix): u·v − v·u = ω(u, v)."""
    w = np.asarray(omega)
    n = len(w)
    rest = {(j, i): {(): _py(w[j][i])} for j in range(n) for i in range(j) if w[j][i] != 0}
    return Algebra("Weyl-Algebra W(V, ω)", n, 1, rest, namen=namen, regel="u·v − v·u = ω(u, v)")


def enveloping(klammer, namen=None):
    """Einhüllende Algebra U(g): klammer[i][j] sind die Koeffizienten von [e_i, e_j] in der Basis (Liste der Länge n)."""
    c = np.asarray(klammer)
    n = len(c)
    rest = {(j, i): {(k,): _py(c[j][i][k]) for k in range(n) if c[j][i][k] != 0} for j in range(n) for i in range(j)}
    return Algebra("Einhüllende Algebra U(g)", n, 1, rest, namen=namen, regel="u·v − v·u = [u, v]")


# ----- Dimensionen: nach der Normalform und auf einem zweiten Weg -----
def dimension(alg, grad):
    return len(alg.basis(grad))


def ideal_dimension(n, grad, art):
    """Dimension von V^{⊗grad} modulo dem Ideal der Relation, über den Rang gezählt (ohne Normalform).

    art = 'außen': das Ideal wird von allen v ⊗ v erzeugt, art = 'symmetrisch': von allen u ⊗ v − v ⊗ u.
    """
    woerter = list(itertools.product(range(n), repeat=grad))
    platz = {w: k for k, w in enumerate(woerter)}
    zeilen = []
    for p in range(grad - 1):
        for w in woerter:
            i, j = w[p], w[p + 1]
            if i > j or (i == j and art == "symmetrisch"):
                continue
            zeile = np.zeros(len(woerter))
            zeile[platz[w]] += 1
            zeile[platz[w[:p] + (j, i) + w[p + 2:]]] += 1 if art == "außen" else -1
            zeilen.append(zeile)
    rang = np.linalg.matrix_rank(np.array(zeilen)) if zeilen else 0
    return len(woerter) - rang


def dimension_frame(n, grade):
    """Dimension je Grad für T, S und Λ über n Basisvektoren: Formel, Normalform und Rang des Ideals."""
    t, s, a = tensor(n), symmetric(n), exterior(n)
    zeilen = {}
    for k in grade:
        zeilen[k] = {"T(V): n^k": n ** k,
                     "S(V): Normalform": dimension(s, k), "S(V): Rang des Ideals": ideal_dimension(n, k, "symmetrisch"),
                     "Λ(V): Normalform": dimension(a, k), "Λ(V): Rang des Ideals": ideal_dimension(n, k, "außen")}
    tabelle = pd.DataFrame(zeilen).T
    tabelle.index.name = "Grad k"
    return tabelle


def associator(alg, rng, versuche=200, grad=3):
    """Größte Abweichung von (xy)z = x(yz) für zufällige Elemente mit ganzen Koeffizienten."""
    def zufall():
        return Element(alg, {w: int(rng.integers(-3, 4)) for k in range(grad) for w in alg.basis(k)})
    schlimmste = 0
    for _ in range(versuche):
        x, y, z = zufall(), zufall(), zufall()
        schlimmste = max(schlimmste, ((x * y) * z - x * (y * z)).betrag())
    return schlimmste


def binomial(n, k):
    return math.comb(n, k) if 0 <= k <= n else 0


# ----- Schritt 4: die fünf Algebren über zwei Basisvektoren -----
def family(namen=("a", "b")):
    """Die Tensoralgebra und ihre vier Quotienten über zwei Basisvektoren (Form: a·a = b·b = 1 bzw. ω(a, b) = 1)."""
    return [tensor(2, namen), exterior(2, namen), symmetric(2, namen), clifford([1, 1], namen), weyl([[0, 1], [-1, 0]], namen)]


def family_frame(u, v):
    """Dasselbe Produkt u ⊗ v in T(V) und in den vier Quotienten: Wirkung der Relation auf die Produkte aa, ab, ba, bb."""
    zeilen = {}
    for alg in family():
        a, b, x, y = alg.e(0), alg.e(1), alg.vektor(u), alg.vektor(v)
        zeilen[alg.name] = {"Relation": alg.regel, "a·a": str(a * a), "b·a": str(b * a), "u·v": str(x * y), "u·v − v·u": str(x * y - y * x)}
    return pd.DataFrame(zeilen).T


def fate(element):
    """Was aus einem Teil geworden ist: 'wird 0', 'wird eine Zahl' oder 'bleibt'."""
    if not element.teile:
        return "wird 0"
    return "wird eine Zahl" if set(element.teile) == {()} else "bleibt"


def parts(alg, u, v):
    """Symmetrischer und antisymmetrischer Teil von u ⊗ v, in der Algebra ausgewertet: ½(u·v + v·u) und ½(u·v − v·u)."""
    x, y = alg.vektor(u), alg.vektor(v)
    return (x * y + y * x) / 2, (x * y - y * x) / 2


def parts_frame(u, v):
    """Symmetrisch und kommutativ: Jede Relation betrifft einen der beiden Teile von u ⊗ v. Ohne Form setzt sie
    ihn auf 0, mit Form ersetzt sie ihn durch eine Zahl; der andere Teil bleibt."""
    zeilen = {}
    for alg in family():
        sym, anti = parts(alg, u, v)
        zeilen[alg.name] = {"½(u·v + v·u)": str(sym), "symmetrischer Teil": fate(sym),
                            "½(u·v − v·u)": str(anti), "antisymmetrischer Teil": fate(anti)}
    return pd.DataFrame(zeilen).T


def polarization_text(u, v):
    """Warum aus v ⊗ v = 0 folgt, dass jeder symmetrische Tensor 0 ist: u ⊗ v + v ⊗ u ist eine Kombination von Quadraten."""
    t = tensor(2, ("a", "b"))
    x, y = t.vektor(u), t.vektor(v)
    stimmt = x * y + y * x == (x + y) * (x + y) - x * x - y * y
    return (f"Polarisation: u ⊗ v + v ⊗ u = (u + v) ⊗ (u + v) − u ⊗ u − v ⊗ v: {'stimmt' if stimmt else 'stimmt nicht'}. "
            "Sind alle Quadrate v ⊗ v gleich 0, ist deshalb auch jeder symmetrische Tensor vom Grad 2 gleich 0.")


def polynomial_check(rng, versuche=50):
    """Die symmetrische Algebra rechnet wie Polynome: Vergleich mit dem Ausmultiplizieren in sympy."""
    import sympy as sp
    alg, symbole = symmetric(3), sp.symbols("x1:4")
    als_polynom = lambda e: sum(c * sp.Mul(*[symbole[i] for i in w]) for w, c in e.teile.items())
    zufall = lambda: Element(alg, {w: int(rng.integers(-3, 4)) for k in range(3) for w in alg.basis(k)})
    return sum(sp.expand(als_polynom(x) * als_polynom(y) - als_polynom(x * y)) == 0 for x, y in ((zufall(), zufall()) for _ in range(versuche)))


def check_frame(seed=1, versuche=200):
    """Alle fünf Algebren sind assoziativ; daneben die Dimension je Grad (n = 4) und die Grade im Produkt Vektor mal Grad 2."""
    rng = np.random.default_rng(seed)
    omega = np.kron(np.eye(2, dtype=int), [[0, 1], [-1, 0]])
    algebren = [tensor(4), exterior(4), symmetric(4), clifford([1, 1, 1, 1]), weyl(omega)]
    zeilen = {}
    for alg in algebren:
        nach = step_grades(alg, rng)
        zeilen[alg.name] = {"Dimension je Grad 0 bis 5 (n = 4)": ", ".join(str(dimension(alg, k)) for k in range(6)),
                            "Dimension gesamt": "unendlich" if alg.s != -1 else 2 ** alg.n,
                            "Vektor mal Grad 2 gibt Grad": " und ".join(str(g) for g in nach),
                            f"(xy)z − x(yz), {versuche} Tripel": associator(alg, rng, versuche, grad=3 if alg.s is not None else 2)}
    return pd.DataFrame(zeilen).T


def step_grades(alg, rng, grad=2):
    """Grade im Produkt eines zufälligen Vektors mit einem zufälligen Element vom Grad grad."""
    vektor = alg.vektor([int(c) for c in rng.integers(1, 4, size=alg.n)])
    element = Element(alg, {w: int(rng.integers(1, 4)) for w in alg.basis(grad)})
    return (vektor * element).grade()


# ----- Schritt 11: der Grad 2 der Algebren mit Form -----
def quadratics(alg):
    """Der Teil vom Grad 2, den die Form nicht zu einer Zahl macht: ¼(e_i·e_j − e_j·e_i) mit i < j in der
    Clifford-Algebra (antisymmetrisch), ½(e_i·e_j + e_j·e_i) mit i ≤ j in der Weyl-Algebra (symmetrisch).
    Die Vorfaktoren sind so gewählt, dass der Kommutator mit einem Basisvektor wieder ein Basisvektor ist."""
    if alg.s == -1:
        return {(i, j): Fraction(1, 4) * (alg.e(i, j) - alg.e(j, i)) for i, j in itertools.combinations(range(alg.n), 2)}
    return {(i, j): Fraction(1, 2) * (alg.e(i, j) + alg.e(j, i)) for i, j in itertools.combinations_with_replacement(range(alg.n), 2)}


def action(alg, element):
    """Die Matrix M mit [element, e_k] = Σ M[l, k]·e_l; None, wenn ein Kommutator kein Vektor ist."""
    m = np.zeros((alg.n, alg.n))
    for k in range(alg.n):
        bild = element * alg.e(k) - alg.e(k) * element
        if any(len(w) != 1 for w in bild.teile):
            return None
        for (l,), c in bild.teile.items():
            m[l, k] = float(c)
    return m


def _im_spann(element, basis):
    """Ist element eine Kombination der Elemente in basis?"""
    woerter = sorted(set(element.teile) | {w for e in basis for w in e.teile})
    zeilen = np.array([[float(e.teile.get(w, 0)) for w in woerter] for e in basis])
    ziel = np.array([[float(element.teile.get(w, 0)) for w in woerter]])
    return np.linalg.matrix_rank(np.vstack([zeilen, ziel]), tol=1e-9) == np.linalg.matrix_rank(zeilen, tol=1e-9)


def _erhaltende(form):
    """Dimension des Raums aller Matrizen M mit MᵀF + FM = 0 (die Lie-Algebra der Abbildungen, die F erhalten)."""
    n = len(form)
    spalten = []
    for k in range(n * n):
        m = np.zeros(n * n)
        m[k] = 1
        m = m.reshape(n, n)
        spalten.append((m.T @ form + form @ m).ravel())
    return n * n - np.linalg.matrix_rank(np.array(spalten), tol=1e-9)


def _hoechster_grad(alg, ohne, rng, versuche):
    """Der Teil vom höchsten Grad eines Produkts mit Form gleicht dem Produkt ohne Form (wie oft von versuche)."""
    treffer = 0
    for _ in range(versuche):
        p, q = (int(g) for g in rng.integers(1, 4, size=2))
        x = {w: int(rng.integers(-3, 4)) for w in alg.basis(p)}
        y = {w: int(rng.integers(-3, 4)) for w in alg.basis(q)}
        mit = (Element(alg, x) * Element(alg, y)).grad(p + q)
        treffer += mit.teile == (Element(ohne, x) * Element(ohne, y)).teile
    return treffer


def degree_two_frame(moden=2, seed=6, versuche=200):
    """Der Grad 2 der Clifford- und der Weyl-Algebra über m = 2·moden Erzeugern: welche Symmetrie er hat, wie er auf
    die Vektoren wirkt (Matrix M mit MᵀF + FM = 0 für die Form F) und ob er unter dem Kommutator abgeschlossen ist."""
    m, rng = 2 * moden, np.random.default_rng(seed)
    tief = lambda k: str(k).translate(TIEF)
    g = np.eye(m, dtype=int)
    omega = np.kron(np.eye(moden, dtype=int), [[0, 1], [-1, 0]])
    cl = clifford([1] * m)
    w = weyl(omega, [name + tief(k + 1) for k in range(moden) for name in ("∂", "x")])
    c4, w1 = clifford([1] * 4), weyl([[0, 1], [-1, 0]], ["∂", "x"])           # Grad 3 zum Vergleich, unabhängig von m
    drei_cl = c4.e(0, 1, 2) * c4.e(0, 1, 3) - c4.e(0, 1, 3) * c4.e(0, 1, 2)
    drei_w = w1.e(0, 0, 0) * w1.e(1, 1, 1) - w1.e(1, 1, 1) * w1.e(0, 0, 0)
    spalten = {}
    for alg, form, ohne, art in ((cl, g, exterior(m), "so"), (w, omega, symmetric(m), "sp")):
        basis = quadratics(alg)
        elemente = list(basis.values())
        matrizen = [action(alg, q) for q in elemente]
        vektor = sum(mat is not None and np.allclose(mat.T @ form + form @ mat, 0) for mat in matrizen)
        vorzeichen = {+1 if np.allclose((form @ mat).T, form @ mat) else -1 for mat in matrizen}
        rang = np.linalg.matrix_rank(np.array([mat.ravel() for mat in matrizen]), tol=1e-9)
        paare = list(itertools.combinations(range(len(elemente)), 2))
        zu = 0
        for i, j in paare:
            klammer = elemente[i] * elemente[j] - elemente[j] * elemente[i]
            zu += _im_spann(klammer, elemente) and np.allclose(action(alg, klammer), matrizen[i] @ matrizen[j] - matrizen[j] @ matrizen[i])
        anzahl = len(elemente)
        cliff = alg.s == -1
        q = basis[(0, 1)]
        spalten[alg.name] = {
            "Form F": "symmetrisch: eᵢ·eⱼ + eⱼ·eᵢ = 2δᵢⱼ" if cliff else "antisymmetrisch: ∂ₖ·xₖ − xₖ·∂ₖ = 1",
            "Teil vom Grad 2, den die Form nicht ersetzt": "¼(eᵢ·eⱼ − eⱼ·eᵢ): antisymmetrisch" if cliff else "½(rᵢ·rⱼ + rⱼ·rᵢ): symmetrisch",
            f"Anzahl bei m = {m} Erzeugern": f"{anzahl} = m(m − 1)/2" if cliff else f"{anzahl} = m(m + 1)/2",
            "[Grad 2, Vektor] = M·Vektor, MᵀF + FM = 0": f"{vektor} von {anzahl}",
            "F·M ist": "antisymmetrisch" if vorzeichen == {-1} else "symmetrisch" if vorzeichen == {+1} else "gemischt",
            "alle M mit MᵀF + FM = 0": f"Dimension {_erhaltende(form)}, Rang hier {rang}: {art}({m})",
            "[Grad 2, Grad 2] liegt wieder im Grad 2": f"{zu} von {len(paare)} Paaren",
            "Beispiel": (f"[½·e₁e₂, e₂] = {q * alg.e(1) - alg.e(1) * q} (dreht)" if cliff
                         else f"[½(∂₁x₁ + x₁∂₁), x₁] = {q * alg.e(1) - alg.e(1) * q} (streckt)"),
            "Grad 3 zum Vergleich": f"[e₁e₂e₃, e₁e₂e₄] = {drei_cl}" if cliff else f"[∂³, x³] = {drei_w}",
            "höchster Grad des Produkts = Produkt ohne Form": f"{_hoechster_grad(alg, ohne, rng, versuche)} von {versuche}",
        }
    return pd.DataFrame(spalten)


# ----- Schritt 12: einhüllende Algebra -----
def so3_brackets():
    """Strukturkonstanten der Drehungen: [e_i, e_j] = ε_ijk e_k."""
    c = np.zeros((3, 3, 3), dtype=int)
    for i, j, k in [(0, 1, 2), (1, 2, 0), (2, 0, 1)]:
        c[i][j][k], c[j][i][k] = 1, -1
    return c


def evaluate(element, matrizen):
    """Setzt Matrizen für die Basisvektoren ein: jedes Monom wird ein Matrixprodukt."""
    n = len(matrizen[0])
    summe = np.zeros((n, n), dtype=complex)
    for wort, c in element.teile.items():
        teil = np.eye(n, dtype=complex)
        for i in wort:
            teil = teil @ matrizen[i]
        summe += c * teil
    return summe


def center(alg, grad):
    """Alle Elemente bis zum Grad grad, die mit jedem Basisvektor vertauschen: Basis des Lösungsraums."""
    woerter = [w for k in range(grad + 1) for w in alg.basis(k)]
    ziel = [w for k in range(grad + 2) for w in alg.basis(k)]
    platz = {w: k for k, w in enumerate(ziel)}
    bloecke = []
    for i in range(alg.n):
        block = np.zeros((len(ziel), len(woerter)))
        for spalte, w in enumerate(woerter):
            for bild, c in (alg.e(*w) * alg.e(i) - alg.e(i) * alg.e(*w)).teile.items():
                block[platz[bild], spalte] = c
        bloecke.append(block)
    _, werte, vt = np.linalg.svd(np.vstack(bloecke))
    rang = int((werte > 1e-9).sum())
    return [Element(alg, {w: c for w, c in zip(woerter, zeile)}) for zeile in vt[rang:]], len(woerter)


def enveloping_facts(seed=4):
    """U(so(3)): dieselbe Größe wie die Polynome, ein Element im Zentrum (Casimir), Werte in den Darstellungen."""
    u = enveloping(so3_brackets(), ["x", "y", "z"])
    x, y, z = u.e(0), u.e(1), u.e(2)
    casimir = x * x + y * y + z * z
    zentrum, groesse = center(u, 2)
    nicht_eins = [e for e in zentrum if e.grade() != [0]]
    drehung = [np.array([[0, 0, 0], [0, 0, -1], [0, 1, 0]]), np.array([[0, 0, 1], [0, 0, 0], [-1, 0, 0]]), np.array([[0, -1, 0], [1, 0, 0], [0, 0, 0]])]
    sigma = [np.array([[0, 1], [1, 0]]), np.array([[0, -1j], [1j, 0]]), np.array([[1, 0], [0, -1]])]
    halb = [-0.5j * s for s in sigma]
    rng = np.random.default_rng(seed)
    zufall = lambda: Element(u, {w: int(rng.integers(-2, 3)) for k in range(3) for w in u.basis(k)})
    darstellung = 0.0
    for _ in range(20):
        a, b = zufall(), zufall()
        darstellung = max(darstellung, *(np.abs(evaluate(a * b, m) - evaluate(a, m) @ evaluate(b, m)).max() for m in (drehung, halb)))
    return pd.Series({
        "y·x, umgeordnet": str(y * x),
        "z·y·x, umgeordnet": str(z * y * x),
        "Dimension je Grad 0 bis 4 (wie Polynome)": ", ".join(str(dimension(u, k)) for k in range(5)),
        "Elemente bis Grad 2, die mit x, y, z vertauschen": f"{len(zentrum)} von {groesse} Dimensionen: 1 und C",
        "C = x² + y² + z²: [C, x], [C, y], [C, z]": ", ".join(str(casimir * e - e * casimir) for e in (x, y, z)),
        "gefundenes Element: Vielfaches von C plus Zahl": "stimmt" if _parallel(nicht_eins, casimir) else "stimmt nicht",
        "[x², y] zum Vergleich": str(x * x * y - y * x * x),
        "C in der Darstellung Spin 1 (Drehmatrizen)": _vielfaches(evaluate(casimir, drehung)),
        "C in der Darstellung Spin 1/2": _vielfaches(evaluate(casimir, halb)),
        "Produkt in U gegen Matrixprodukt, 20 Paare": de(darstellung, ".1e"),
    }, name="U(so(3))")


def _parallel(elemente, casimir):
    """Liegt casimir im Raum, den 1 und die gefundenen Elemente aufspannen?"""
    woerter = sorted(set(casimir.teile) | {w for e in elemente for w in e.teile} | {()})
    zeilen = [[e.teile.get(w, 0) for w in woerter] for e in elemente] + [[1 if w == () else 0 for w in woerter]]
    ziel = [casimir.teile.get(w, 0) for w in woerter]
    return np.linalg.matrix_rank(np.array(zeilen + [ziel], dtype=float), tol=1e-9) == np.linalg.matrix_rank(np.array(zeilen, dtype=float), tol=1e-9)


def _vielfaches(m):
    """Matrix als 'c · 1', wenn sie ein Vielfaches der Einheitsmatrix ist."""
    c = m[0, 0]
    if np.allclose(m, c * np.eye(len(m))):
        return f"{de(c.real, 'g')} · 1 = −j(j + 1)"
    return "kein Vielfaches der 1"


def special_cases(u, v, seed=5):
    """Die einhüllende Algebra enthält die kommutative Zeile als Sonderfälle: Klammer 0 gibt S(V), die Heisenberg-Algebra die Weyl-Algebra."""
    rng = np.random.default_rng(seed)
    abelsch, symm = enveloping(np.zeros((2, 2, 2), dtype=int), ["a", "b"]), symmetric(2, ["a", "b"])
    heis = np.zeros((3, 3, 3), dtype=int)
    heis[0][1][2], heis[1][0][2] = 1, -1                          # [∂, x] = z, z vertauscht mit allem
    h, w = enveloping(heis, ["∂", "x", "z"]), weyl([[0, 1], [-1, 0]], ["∂", "x"])
    gleich = 0
    for _ in range(50):
        teile_a = {wort: int(rng.integers(-3, 4)) for k in range(3) for wort in w.basis(k)}
        teile_b = {wort: int(rng.integers(-3, 4)) for k in range(3) for wort in w.basis(k)}
        in_h = Element(h, teile_a) * Element(h, teile_b)
        z_eins = Element(w, {})
        for wort, c in in_h.teile.items():                         # z = 1 setzen: den Faktor z streichen
            z_eins = z_eins + Element(w, {tuple(i for i in wort if i != 2): c})
        gleich += z_eins == Element(w, teile_a) * Element(w, teile_b)
    return pd.Series({
        "Klammer 0: u·v in U": str(abelsch.vektor(u) * abelsch.vektor(v)),
        "u·v in S(V)": str(symm.vektor(u) * symm.vektor(v)),
        "Heisenberg-Algebra [∂, x] = z: ∂x − x∂ in U": str(h.e(0) * h.e(1) - h.e(1) * h.e(0)),
        "x∂·x∂ in U": str(h.e(1, 0) * h.e(1, 0)),
        "mit z = 1 gleich dem Produkt in der Weyl-Algebra": f"{gleich} von 50 zufälligen Paaren",
    }, name="Sonderfälle")


# ----- Schritt 4: Größen zum Vergleich von Fermionen und Bosonen -----
def tower_frame(moden=(1, 2, 3, 4), grad=4):
    """Größen zu n Moden, also 2n Erzeugern, an den Basiselementen der Algebren gezählt: Die Clifford-Algebra hat die
    Dimension 4ⁿ (2ⁿ Zustände der Fermionen), die Dimension der Weyl-Algebra wächst mit dem Grad unbegrenzt. Dazu die Zahl der Elemente
    vom Grad 2, also die Dimension von so(2n) und sp(2n)."""
    zeilen = {}
    for n in moden:
        m = 2 * n
        cl, w = clifford([1] * m), weyl(np.kron(np.eye(n, dtype=int), [[0, 1], [-1, 0]]))
        zeilen[f"n = {n}"] = {
            "Erzeuger 2n": m,
            "Dimension von Cl (4ⁿ)": sum(dimension(cl, k) for k in range(m + 1)),
            "Zustände der Fermionen (2ⁿ)": sum(dimension(exterior(n), k) for k in range(n + 1)),
            "Grad 2 in Cl: so(2n)": len(quadratics(cl)),
            "Grad 2 in W: sp(2n)": len(quadratics(w)),
            f"Dimension von W bis Grad {grad}": sum(dimension(w, k) for k in range(grad + 1)),
            f"bis Grad {2 * grad}": sum(dimension(w, k) for k in range(2 * grad + 1)),
        }
    tabelle = pd.DataFrame(zeilen).T
    tabelle.index.name = "Moden"
    return tabelle
