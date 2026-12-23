"""Notebooks multilinear und quotients: die Tensoralgebra und ihre Quotienten nach einer einzigen Relation.

Ein Element der Tensoralgebra T(V) ist eine Summe von Monomen (Produkten von Basisvektoren, im Code 'wort');
multipliziert wird durch Hintereinanderschreiben. Jeder Quotient fügt eine Relation für zwei benachbarte Faktoren hinzu:

    e_j e_i = s · e_i e_j + Rest(j, i)   für j > i,          e_i e_i = Quadrat(i)   (nur für s = −1)

mit s = −1 (antikommutativ) oder s = +1 (kommutativ). Ohne Rest sind das die äußere und die symmetrische Algebra, mit
einer Zahl als Rest die Clifford-Algebra (symmetrische Form) und die Weyl-Algebra (antisymmetrische Form), mit einem
Vektor als Rest die einhüllende Algebra einer Lie-Algebra. Das Modul sortiert die Faktoren jedes Monoms mit dieser
Relation aufsteigend (Normalform) und rechnet damit Produkte. Es zählt außerdem die Monome je Grad (Dimensionen von T(V),
S(V) und Λ(V)) und rechnet in der Weyl-Algebra über a = d/dx und b = x Kommutatoren in symmetrischer Ordnung.
Für U(so(3)) stellt es die Darstellungen Spin j auf und wertet das Casimir-Element aus.
Für Schritt 2 in quotients stellt es die Erzeuger des Ideals jeder Algebra auf, zerlegt ein Produkt in Rest und Teil im Ideal und
zählt die Dimension des Ideals je Grad.
Rechenkern für beide Notebooks: Schritte 7 und 9 in multilinear, Schritte 1, 2, 3, 4, 9 und 10 in quotients. Keine Daten von außen.
"""
import itertools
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
        return self.text()

    def text(self, absteigend=False):
        """Die Summe als Text, nach Grad geordnet; absteigend=True beginnt mit dem höchsten Grad (aa − 1 statt −1 + aa)."""
        if not self.teile:
            return "0"
        text = ""
        for w, c in sorted(self.teile.items(), key=lambda t: (-len(t[0]) if absteigend else len(t[0]), t[0])):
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


# ----- Dimensionen nach der Normalform -----
def dimension(alg, grad):
    return len(alg.basis(grad))


# ----- quotients, Schritt 1: die fünf Algebren über zwei Basisvektoren -----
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


# ----- quotients, Schritt 3: der Grad 2 der Algebren mit Form -----
def quadratics(alg):
    """Der Teil vom Grad 2, den die Form nicht zu einer Zahl macht: ¼(e_i·e_j − e_j·e_i) mit i < j in der
    Clifford-Algebra (antisymmetrisch), ½(e_i·e_j + e_j·e_i) mit i ≤ j in der Weyl-Algebra (symmetrisch).
    Die Vorfaktoren sind so gewählt, dass der Kommutator mit einem Basisvektor wieder ein Basisvektor ist."""
    if alg.s == -1:
        return {(i, j): Fraction(1, 4) * (alg.e(i, j) - alg.e(j, i)) for i, j in itertools.combinations(range(alg.n), 2)}
    return {(i, j): Fraction(1, 2) * (alg.e(i, j) + alg.e(j, i)) for i, j in itertools.combinations_with_replacement(range(alg.n), 2)}


# ----- quotients, Schritte 1 und 10: einhüllende Algebra -----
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


# ----- quotients, Schritt 2: Ideale -----
def generators(alg):
    """Die Erzeuger des Ideals von alg als Elemente der Tensoralgebra über denselben Basisvektoren: die Relation, auf
    eine Seite gebracht. Je Paar i < j das Element e_i e_j − s·e_j e_i mit dem Rest der Relation, bei s = −1 dazu
    e_i e_i − Quadrat. Die Tensoralgebra selbst hat keine Erzeuger (Nullideal)."""
    t = tensor(alg.n, alg.namen)
    liste = []
    if alg.s is None:
        return liste
    for i in range(alg.n):
        if alg.s == -1:
            liste.append(t.element({(i, i): 1, (): -alg.quadrat.get(i, 0)}))
        for j in range(i + 1, alg.n):
            teile = {(i, j): 1, (j, i): -alg.s}
            _dazu(teile, alg.rest.get((j, i), {}), alg.s)
            liste.append(t.element(teile))
    return liste


def split(alg, u, v):
    """Zerlegt das Tensorprodukt u ⊗ v in den Rest (die Normalform in alg) und den Teil im Ideal, diesen als Summe von
    Vielfachen der Erzeuger. Gibt Produkt, Rest, die Liste (Koeffizient, Erzeuger) und die Probe zurück: Rest plus
    Teil im Ideal ist wieder das Tensorprodukt."""
    t = tensor(alg.n, alg.namen)
    produkt, rest = t.vektor(u) * t.vektor(v), alg.vektor(u) * alg.vektor(v)
    teil, glieder = produkt - t.element(rest.teile), []
    for g in generators(alg):
        wort = max(w for w in g.teile if len(w) == 2)          # e_j e_i mit j > i oder e_i e_i: steht in keinem anderen Erzeuger
        c = teil.teile.get(wort, 0) * g.teile[wort]            # der Koeffizient dieses Worts im Erzeuger ist ±1
        if not _null(c):
            glieder.append((c, g))
    summe = t.element(rest.teile)
    for c, g in glieder:
        summe = summe + c * g
    return dict(produkt=produkt, rest=rest, glieder=glieder, probe=summe == produkt)


def multiples_text(glieder):
    """Summe von Vielfachen der Erzeuger als Text: 2·(aa − 1) + (ab + ba) + 2·(bb − 1)."""
    text = ""
    for c, g in glieder:
        kern = g.text(absteigend=True)
        kern = f"({kern})" if len(g.teile) > 1 else kern
        stück = kern if _zahl(c) == "1" else f"{_zahl(c)}·{kern}"
        text += (("−" if _negativ(c) else "") + stück) if not text else ((" − " if _negativ(c) else " + ") + stück)
    return text or "0"


def ideal_dimensions(alg, grade):
    """Dimension eines homogenen Ideals (äußere, symmetrische Algebra) in jedem Grad k: der Rang aller Produkte
    Monom · Erzeuger · Monom vom Grad k. Je Grad: (k, dim T^k, dim I_k, Rest). Der Rest ist die Dimension des Quotienten."""
    t, erzeuger, zeilen = tensor(alg.n), generators(alg), []
    assert all(len(w) == 2 for g in erzeuger for w in g.teile), "nur für homogene Ideale"
    for k in grade:
        platz = {w: nr for nr, w in enumerate(t.basis(k))}
        vektoren = []
        for links in range(k - 1):                             # Länge des linken Faktors
            for x, y in itertools.product(t.basis(links), t.basis(k - 2 - links)):
                for g in erzeuger:
                    zeile = np.zeros(len(platz))
                    for w, c in g.teile.items():
                        zeile[platz[x + w + y]] += c
                    vektoren.append(zeile)
        rang = int(np.linalg.matrix_rank(np.array(vektoren))) if vektoren else 0
        zeilen.append((k, len(platz), rang, len(platz) - rang))
    return zeilen


def ideal_frame():
    """Je Algebra: die Relation, die Erzeuger des Ideals allgemein und über den Basisvektoren des Beispiels (a, b; für
    die einhüllende Algebra x, y, z von so(3)), die Grade in einem Erzeuger und die Art des Ideals."""
    zeilen = {}
    for alg in family() + [so3()]:
        erzeuger = generators(alg)
        links, _, rechts = alg.regel.partition(" = ")
        grade = sorted({len(w) for g in erzeuger for w in g.teile}, reverse=True)
        zeilen[alg.name] = {
            "Relation": alg.regel,
            "Erzeuger des Ideals I": "keine" if not erzeuger else f"alle {links}" + ("" if rechts == "0" else f" − {rechts}"),
            "im Beispiel": ", ".join(g.text(absteigend=True) for g in erzeuger) or "nur 0",
            "Grade im Erzeuger": " und ".join(str(k) for k in grade) or "–",
            "Ideal": "Nullideal {0}" if not erzeuger else "homogen" if len(grade) == 1 else "inhomogen",
        }
    return pd.DataFrame(zeilen).T


def ideal_text(u, v, grade=range(5)):
    """Zwei Proben als Text: Rest plus Teil im Ideal gibt in jeder Algebra wieder u ⊗ v, und die Dimension des Ideals
    je Grad lässt genau die Dimension des Quotienten übrig (Zahl der Monome in Normalform)."""
    alle = family()
    proben = all(split(alg, u, v)["probe"] for alg in alle[1:])
    zeilen = [f"u ⊗ v = {alle[0].vektor(u) * alle[0].vektor(v)}. Rest plus Teil im Ideal gibt in allen vier Quotienten wieder u ⊗ v: "
              f"{'ja' if proben else 'nein'}."]
    folge, passt = lambda werte: ", ".join(str(w) for w in werte), True
    for alg in alle[1:3]:
        dims = ideal_dimensions(alg, grade)
        passt = passt and all(rest == dimension(alg, k) for k, _, _, rest in dims)
        zeilen.append(f"{alg.name}, Grad {grade[0]} bis {grade[-1]}: von {folge(d[1] for d in dims)} Dimensionen liegen "
                      f"{folge(d[2] for d in dims)} im Ideal, es bleiben {folge(d[3] for d in dims)}.")
    zeilen.append(f"Was bleibt, ist je Grad die Zahl der Monome in Normalform: {'ja' if passt else 'nein'}.")
    return "\n".join(zeilen)


# ----- quotients, Schritt 4: symmetrische Algebra -----
def dimension_frame(n, grade):
    """Dimension je Grad über n Basisvektoren, gezählt an den Monomen in Normalform: Tensoralgebra, symmetrische und äußere Algebra."""
    algebren = {"T(V): nᵏ": tensor(n), "S(V): C(n+k−1, k)": symmetric(n), "Λ(V): C(n, k)": exterior(n)}
    tabelle = pd.DataFrame({name: [dimension(alg, k) for k in grade] for name, alg in algebren.items()}, index=list(grade))
    tabelle.index.name = "Grad k"
    return tabelle.T


# ----- quotients, Schritt 9: Weyl-Algebra über a = d/dx und b = x -----
def heisenberg():
    """Weyl-Algebra über zwei Erzeugern mit a·b − b·a = 1: a wirkt als d/dx, b als Multiplikation mit x."""
    return weyl([[0, 1], [-1, 0]], ("a", "b"))


def symmetrized(alg, j, k):
    """Das symmetrisch geordnete Monom {aʲbᵏ}: Mittel über alle Reihenfolgen der j + k Faktoren."""
    worte = sorted(set(itertools.permutations((0,) * j + (1,) * k)))
    summe = Element(alg, {})
    for w in worte:
        summe = summe + alg.e(*w)
    return summe * Fraction(1, len(worte))


def symmetric_order(alg, element):
    """Schreibt ein Element in symmetrisch geordneten Monomen: {(j, k): Koeffizient} mit element = Σ c·{aʲbᵏ}."""
    rest, teile = element, {}
    while rest.teile:
        wort = max(rest.teile, key=lambda w: (len(w), w))
        j, c = wort.count(0), rest.teile[wort]
        teile[(j, len(wort) - j)] = c
        rest = rest - symmetrized(alg, j, len(wort) - j) * c
    return teile


def quantum_correction(j, k):
    """Kommutator [aʲ, bᵏ] in der Weyl-Algebra, in symmetrischer Ordnung, getrennt in den klassischen Teil
    (Poisson-Klammer {aʲ, bᵏ} = j·k·aʲ⁻¹bᵏ⁻¹) und die Korrektur: zwei Wörterbücher {(Exponent a, Exponent b): Koeffizient}."""
    alg = heisenberg()
    a, b = alg.e(*(0,) * j), alg.e(*(1,) * k)
    teile = symmetric_order(alg, a * b - b * a)
    klassisch = {(j - 1, k - 1): teile.pop((j - 1, k - 1), 0)}
    return klassisch, teile


def monomial_text(teile):
    """Summe symmetrisch geordneter Monome als Text: 9·{a²b²} − 3/2."""
    text = ""
    for (j, k), c in sorted(teile.items(), key=lambda t: -(t[0][0] + t[0][1])):
        name = "".join(buchstabe + (str(hoch).translate(HOCH) if hoch > 1 else "") for buchstabe, hoch in (("a", j), ("b", k)) if hoch)
        name = f"{{{name}}}" if j and k else name
        stueck = _zahl(c) if not name else name if _zahl(c) == "1" else f"{_zahl(c)}·{name}"
        text += (("−" if c < 0 else "") + stueck) if not text else ((" − " if c < 0 else " + ") + stueck)
    return text or "0"


def polynomial_check(grade=range(7)):
    """(a·b − b·a) auf den Monomen xᵏ, mit a = d/dx und b = Multiplikation mit x: größte Abweichung von xᵏ."""
    x = np.polynomial.Polynomial([0, 1])
    fehler = 0.0
    for k in grade:
        p = x ** k
        q = (x * p).deriv() - x * p.deriv()
        fehler = max(fehler, np.abs((q - p).coef).max())
    return fehler


def weyl_text(u, v):
    """Die Relation an u und v, auf Polynomen und im Vergleich mit der Clifford-Algebra."""
    w, cl = heisenberg(), clifford([1, 1], ("a", "b"))
    x, y, p, q = w.vektor(u), w.vektor(v), cl.vektor(u), cl.vektor(v)
    klassisch, korrektur = quantum_correction(3, 3)
    return (f"Weyl-Algebra: u·v = {x * y}, v·u = {y * x}, also u·v − v·u = {x * y - y * x} = ω(u, v). "
            f"Symmetrischer Teil ½(u·v + v·u) = {(x * y + y * x) * Fraction(1, 2)}.\n"
            f"Clifford-Algebra zum Vergleich: u·v + v·u = {p * q + q * p} = 2·g(u, v). Antisymmetrischer Teil ½(u·v − v·u) = {(p * q - q * p) * Fraction(1, 2)}.\n"
            f"Auf Polynomen (a = d/dx, b = x): (a·b − b·a)·xᵏ = xᵏ für k = 0 bis 6: {'ja' if polynomial_check() < 1e-12 else 'nein'}.\n"
            f"[a³, b³] = {monomial_text({**klassisch, **korrektur})}: "
            f"Der erste Teil ist die Poisson-Klammer, der zweite die Korrektur.")


# ----- quotients, Schritt 10: einhüllende Algebra von so(3) -----
def so3(namen=("x", "y", "z")):
    """U(so(3)) mit [x, y] = z, [y, z] = x, [z, x] = y: Die Klammer zweier Vektoren ist ihr Kreuzprodukt."""
    return enveloping(so3_brackets(), list(namen))


def _raum(vektor):
    """Vektor der Ebene als Vektor des Raums (dritte Komponente 0)."""
    return list(vektor) + [0] * (3 - len(vektor))


def spin_matrices(j):
    """Darstellung Spin j von so(3): Matrizen X, Y, Z der Größe 2j + 1 mit [X, Y] = Z (X = −i·J_x und so weiter)."""
    m = np.arange(j, -j - 1, -1)
    hebt = np.diag(np.sqrt(j * (j + 1) - m[1:] * (m[1:] + 1)), 1)          # J₊: von m nach m + 1
    jx, jy, jz = (hebt + hebt.T) / 2, (hebt - hebt.T) / 2j, np.diag(m).astype(complex)
    return [-1j * jx, -1j * jy, -1j * jz]


def spin_text(j):
    """Spin als Text: 0, 1/2, 1, 3/2."""
    bruch = Fraction(j).limit_denominator(2)
    return str(bruch.numerator) if bruch.denominator == 1 else f"{bruch.numerator}/{bruch.denominator}"


def casimir_values(spins=(0, 0.5, 1, 1.5, 2)):
    """C = x² + y² + z² in der Darstellung Spin j: Größe der Matrizen, Wert c mit C = c·1, Abweichung von c·1 und
    größte Abweichung der drei Klammern [X, Y] = Z, [Y, Z] = X, [Z, X] = Y."""
    alg = so3()
    x, y, z = alg.e(0), alg.e(1), alg.e(2)
    casimir, zeilen = x * x + y * y + z * z, []
    for j in spins:
        m = spin_matrices(j)
        c = evaluate(casimir, m)
        wert = float(c[0, 0].real)
        klammer = max(float(np.abs(m[a] @ m[b] - m[b] @ m[a] - m[k]).max()) for a, b, k in ((0, 1, 2), (1, 2, 0), (2, 0, 1)))
        zeilen.append({"j": j, "dimension": len(c), "wert": wert, "rest": float(np.abs(c - wert * np.eye(len(c))).max()), "klammer": klammer})
    return zeilen


def orderings():
    """Die sechs Reihenfolgen von x, y, z in Normalform: [(Reihenfolge als Text, {Monom als Text: Koeffizient})]."""
    alg = so3()
    return [("·".join(alg.namen[i] for i in folge), {alg.wort(w): c for w, c in alg.e(*folge).teile.items()})
            for folge in itertools.permutations(range(3))]


def rest_rows(u, v):
    """Dasselbe Produkt u·v mit drei Arten von Rest in der Relation y·x = x·y − Rest: 0, eine Zahl, ein Vektor."""
    zeilen = []
    for alg, kurz, rest, relation in ((symmetric(2, ("x", "y")), "Symmetrische Algebra S(V)", "Rest 0", "y·x = x·y"),
                                      (weyl([[0, 1], [-1, 0]], ("x", "y")), "Weyl-Algebra W(V, ω)", "Rest ist eine Zahl", "y·x = x·y − 1"),
                                      (so3(), "Einhüllende Algebra U(so(3))", "Rest ist ein Vektor", "y·x = x·y − z")):
        a, b = alg.vektor(list(u) + [0] * (alg.n - len(u))), alg.vektor(list(v) + [0] * (alg.n - len(v)))
        zeilen.append({"name": kurz, "rest": rest, "relation": relation, "produkt": str(a * b), "kommutator": str(a * b - b * a)})
    return zeilen


def enveloping_text(u, v, spins=(0.5, 1, 1.5, 2)):
    """Vier Sätze zu U(so(3)): das Produkt u·v mit seinem Kommutator, Umordnen und Dimensionen, das Zentrum bis Grad 2
    und der Wert des Casimir-Elements in den Darstellungen Spin j."""
    alg = so3()
    x, y, z = alg.e(0), alg.e(1), alg.e(2)
    a, b = alg.vektor(_raum(u)), alg.vektor(_raum(v))
    kreuz = np.cross(_raum(u), _raum(v))
    casimir = x * x + y * y + z * z
    zentrum, groesse = center(alg, 2)
    vertauscht = all((casimir * e - e * casimir).betrag() == 0 for e in (x, y, z))
    allein = len(zentrum) == 2 and _parallel([e for e in zentrum if e.grade() != [0]], casimir)
    werte = casimir_values(spins)
    treu = max(max(w["rest"], w["klammer"]) for w in werte) < 1e-12
    return (f"U(so(3)) mit [x, y] = z, [y, z] = x, [z, x] = y: u·v = {a * b}, v·u = {b * a}, also u·v − v·u = {a * b - b * a} = [u, v], "
            f"das Kreuzprodukt u × v = ({', '.join(de(k, 'g') for k in kreuz)}).\n"
            f"Umordnen: z·y·x = {z * y * x}. Dimension je Grad 0 bis 4: {', '.join(str(dimension(alg, k)) for k in range(5))}, "
            f"wie bei den Polynomen in x, y, z.\n"
            f"C = x² + y² + z² vertauscht mit x, y und z: {'ja' if vertauscht else 'nein'}. Unter den {groesse} Monomen bis Grad 2 "
            f"vertauschen nur 1 und C mit allem: {'ja' if allein else 'nein'}.\n"
            f"In der Darstellung Spin j ist C = −j(j + 1)·1: " + ", ".join(f"j = {spin_text(w['j'])}: {de(w['wert'], 'g')}" for w in werte)
            + f". Die Matrizen erfüllen die drei Klammern: {'ja' if treu else 'nein'}.")
