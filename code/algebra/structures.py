"""Notebook algebra: die Strukturen der abstrakten Algebra als Leiter von Regeln.

Eine Struktur ist eine Menge mit einer oder zwei Verknüpfungen. Dieses Modul prüft an kleinen Beispielen durch
Abzählen, welche Regeln gelten, und liest daraus den Namen ab: Magma, Halbgruppe, Monoid, Gruppe, abelsche Gruppe;
Ring, kommutativer Ring, Integritätsbereich, Körper. Dazu die Übersicht, welche Struktur welche Regeln verlangt.
Schritt 1 des Notebooks. Keine Daten von außen.
"""
import itertools

import pandas as pd

import fields
import groups

TIEF = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
LEITER_EINE = ["Magma", "Halbgruppe", "Monoid", "Gruppe", "abelsche Gruppe"]
LEITER_ZWEI = ["Ring", "kommutativer Ring", "Integritätsbereich", "Körper"]


# ----- Regeln einer Verknüpfung -----
def check(elemente, op, enthaelt=None):
    """Die Regeln einer Verknüpfung durch Abzählen über alle Paare und Tripel der Elemente.

    enthaelt sagt, ob ein Ergebnis zur Menge gehört (Vorgabe: steht in elemente). Für eine unendliche Menge sind
    elemente eine Stichprobe; dann gilt jede Aussage nur für die Stichprobe."""
    menge = set(elemente)
    drin = enthaelt or (lambda x: x in menge)
    geschlossen = all(drin(op(a, b)) for a in elemente for b in elemente)
    klammer = [(a, b, c) for a, b, c in itertools.product(elemente, repeat=3) if op(op(a, b), c) != op(a, op(b, c))] \
        if geschlossen else []
    neutral = [e for e in elemente if all(op(e, a) == a and op(a, e) == a for a in elemente)]
    e = neutral[0] if neutral else None
    ohne = [] if e is None else [a for a in elemente if not any(op(a, b) == e and op(b, a) == e for b in elemente)]
    tausch = sum(op(a, b) == op(b, a) for a in elemente for b in elemente)
    return {"abgeschlossen": geschlossen, "assoziativ": geschlossen and not klammer, "Tripel": len(klammer),
            "neutral": e, "ohne Inverses": ohne, "kommutativ": tausch == len(elemente) ** 2}


def classify(regeln):
    """Der Name auf der Leiter: jede Stufe verlangt eine Regel mehr."""
    if not regeln["abgeschlossen"]:
        return "keine Verknüpfung"
    if not regeln["assoziativ"]:
        return "Magma"
    if regeln["neutral"] is None:
        return "Halbgruppe"
    if regeln["ohne Inverses"]:
        return "Monoid"
    return "abelsche Gruppe" if regeln["kommutativ"] else "Gruppe"


def _ja(wert):
    return "ja" if wert else "nein"


# ----- Beispiele mit einer Verknüpfung -----
def maps(k):
    """Alle Abbildungen von k Punkten in sich, als Tupel der Bilder; verknüpft wird durch Hintereinanderausführen."""
    return list(itertools.product(range(k), repeat=k)), lambda f, g: tuple(f[g[i]] for i in range(len(g)))


def one_operation(n):
    """Fünf Mengen mit einer Verknüpfung, von wenigen zu vielen Regeln; n ist der Modul der Reste."""
    reste = list(range(n))
    abb, nach = maps(3)
    d4 = groups.dihedral(4)
    z = "Z" + str(n).translate(TIEF)
    return {f"{z} mit a − b": (reste, lambda a, b: (a - b) % n),
            "gerade Reste modulo 8 mit ·": ([0, 2, 4, 6], lambda a, b: a * b % 8),
            f"{z} mit ·": (reste, lambda a, b: a * b % n),
            "Abbildungen von 3 Punkten in sich": (abb, nach),
            "Symmetrien des Quadrats (D₄)": (list(range(8)), lambda a, b: int(d4.table[a, b])),
            f"{z} mit +": (reste, lambda a, b: (a + b) % n)}


def one_frame(n):
    """Tabelle: je Beispiel die Regeln und der Name, der daraus folgt."""
    zeilen = {}
    for name, (elemente, op) in one_operation(n).items():
        r = check(elemente, op)
        zeilen[name] = {"Elemente": len(elemente), "assoziativ": _ja(r["assoziativ"]),
                        "neutrales Element": _ja(r["neutral"] is not None),
                        "Inverse": "" if r["neutral"] is None else f"{len(elemente) - len(r['ohne Inverses'])} von {len(elemente)}",
                        "kommutativ": _ja(r["kommutativ"]), "also": classify(r)}
    return pd.DataFrame(zeilen).T


def units_text(k=3):
    """Die umkehrbaren Elemente eines Monoids bilden eine Gruppe: nachgezählt an den Abbildungen von k Punkten."""
    abb, nach = maps(k)
    eins = tuple(range(k))
    umkehrbar = [f for f in abb if any(nach(f, g) == eins and nach(g, f) == eins for g in abb)]
    r = check(umkehrbar, nach)
    wo = {f: i for i, f in enumerate(umkehrbar)}
    g = groups.Group([[wo[nach(a, b)] for b in umkehrbar] for a in umkehrbar], [str(f) for f in umkehrbar], "Einheiten")
    passt = groups.isomorphism(g, groups.symmetric(k)) is not None
    return (f"Von den {len(abb)} Abbildungen von {k} Punkten in sich sind {len(umkehrbar)} umkehrbar. Sie bilden für sich eine "
            f"{classify(r)}, isomorph zu S{str(k).translate(TIEF)}: {_ja(passt)}.")


def counterexample(n):
    """Ein Tripel, an dem die Klammerregel für a − b modulo n scheitert, ausgeschrieben."""
    for a, b, c in sorted(itertools.product(range(n), repeat=3), key=lambda t: not t[0] > t[1] > t[2] > 0):
        links, rechts = ((a - b) % n - c) % n, (a - (b - c) % n) % n
        if links != rechts:
            return f"Klammern zählen bei a − b modulo {n}: ({a} − {b}) − {c} = {links}, aber {a} − ({b} − {c}) = {rechts}."
    return f"a − b modulo {n} ist assoziativ."


# ----- Regeln für zwei Verknüpfungen -----
def check_two(elemente, plus, mal, enthaelt=None):
    """Regeln für + und · zusammen: (R, +) abelsche Gruppe, · assoziativ, · verteilt sich über + (distributiv); dazu
    Eins, Kommutativität von ·, Nullteiler und Inverse der Elemente ungleich 0."""
    p, m = check(elemente, plus, enthaelt), check(elemente, mal, enthaelt)
    drei = list(itertools.product(elemente, repeat=3))
    verteilt = all(mal(a, plus(b, c)) == plus(mal(a, b), mal(a, c)) and mal(plus(a, b), c) == plus(mal(a, c), mal(b, c))
                   for a, b, c in drei)
    null = p["neutral"]
    rest = [a for a in elemente if a != null]
    teiler = [a for a in rest if any(mal(a, b) == null or mal(b, a) == null for b in rest)]
    return {"plus": classify(p) == "abelsche Gruppe", "mal assoziativ": m["assoziativ"], "distributiv": verteilt,
            "Eins": m["neutral"], "mal kommutativ": m["kommutativ"], "Nullteiler": teiler,
            "umkehrbar": 0 if m["neutral"] is None else len(rest) - len([a for a in m["ohne Inverses"] if a != null]),
            "ungleich 0": len(rest)}


def classify_two(regeln):
    if not (regeln["plus"] and regeln["mal assoziativ"] and regeln["distributiv"]):
        return "kein Ring"
    if regeln["Eins"] is None:
        return "Ring ohne Eins"
    alle = regeln["umkehrbar"] == regeln["ungleich 0"]
    if not regeln["mal kommutativ"]:
        return "Schiefkörper" if alle else "Ring"
    if regeln["Nullteiler"]:
        return "kommutativer Ring"
    return "Körper" if alle else "Integritätsbereich"


def two_operations(n, p, fenster=6):
    """Sieben Mengen mit zwei Verknüpfungen: Teilmengen (zweimal), Matrizen, Reste modulo n und p, die ganzen Zahlen
    (als Stichprobe von −fenster bis fenster) und der Körper mit vier Elementen."""
    teilmengen = [frozenset(t) for k in range(4) for t in itertools.combinations((1, 2, 3), k)]
    matrizen = list(itertools.product(range(2), repeat=4))                       # (a, b, c, d) = [[a, b], [c, d]] über Z₂

    def mat_mal(x, y):
        return ((x[0] * y[0] + x[1] * y[2]) % 2, (x[0] * y[1] + x[1] * y[3]) % 2,
                (x[2] * y[0] + x[3] * y[2]) % 2, (x[2] * y[1] + x[3] * y[3]) % 2)
    f4 = fields.Field(2, (1, 1, 1))
    zn, zp = "Z" + str(n).translate(TIEF), "Z" + str(p).translate(TIEF)
    return {"Teilmengen von {1, 2, 3} mit ∪ und ∩": (teilmengen, lambda a, b: a | b, lambda a, b: a & b, None),
            "Teilmengen von {1, 2, 3} mit Δ und ∩": (teilmengen, lambda a, b: a ^ b, lambda a, b: a & b, None),
            "2×2-Matrizen über Z₂": (matrizen, lambda x, y: tuple((a + b) % 2 for a, b in zip(x, y)), mat_mal, None),
            zn: (list(range(n)), lambda a, b: (a + b) % n, lambda a, b: a * b % n, None),
            f"ganze Zahlen (Stichprobe −{fenster} … {fenster})": (list(range(-fenster, fenster + 1)), lambda a, b: a + b,
                                                                lambda a, b: a * b, lambda x: isinstance(x, int)),
            zp: (list(range(p)), lambda a, b: (a + b) % p, lambda a, b: a * b % p, None),
            f"{f4.name} (Polynome modulo 1 + x + x²)": (list(range(f4.q)), lambda a, b: int(f4.add[a, b]),
                                                        lambda a, b: int(f4.mul[a, b]), None)}


def two_frame(n, p):
    """Tabelle: je Beispiel die Regeln für + und · und der Name, der daraus folgt."""
    zeilen = {}
    for name, (elemente, plus, mal, enthaelt) in two_operations(n, p).items():
        r = check_two(elemente, plus, mal, enthaelt)
        zeilen[name] = {"Elemente": len(elemente) if enthaelt is None else "unendlich", "+ abelsche Gruppe": _ja(r["plus"]),
                        "distributiv": _ja(r["distributiv"]), "· kommutativ": _ja(r["mal kommutativ"]),
                        "Nullteiler": len(r["Nullteiler"]), "umkehrbar (≠ 0)": f"{r['umkehrbar']} von {r['ungleich 0']}",
                        "also": classify_two(r)}
    return pd.DataFrame(zeilen).T


def finite_domains(grenze):
    """Ein endlicher Integritätsbereich ist ein Körper: Unter den Resten modulo n bis zur Grenze wird gezählt, wie viele
    nullteilerfrei sind und wie viele davon Körper."""
    frei = koerper = 0
    for n in range(2, grenze + 1):
        r = check_two(list(range(n)), lambda a, b: (a + b) % n, lambda a, b: a * b % n)
        frei += not r["Nullteiler"]
        koerper += not r["Nullteiler"] and r["umkehrbar"] == r["ungleich 0"]
    return (f"Von den Ringen Z₂ bis Z{str(grenze).translate(TIEF)} sind {frei} nullteilerfrei, und alle {koerper} sind Körper: Ein "
            f"endlicher Integritätsbereich ist immer ein Körper. Die ganzen Zahlen sind es nicht, dort sind nur 1 und −1 umkehrbar.")


# ----- Übersicht: welche Struktur welche Regeln verlangt -----
ENGLISCH = {"Magma": "magma", "Halbgruppe": "semigroup", "Monoid": "monoid", "Gruppe": "group",
            "abelsche Gruppe": "abelian group", "Ring": "ring", "kommutativer Ring": "commutative ring",
            "Integritätsbereich": "integral domain", "Körper": "field", "Modul": "module",
            "Vektorraum": "vector space", "Algebra": "algebra", "Darstellung": "representation"}
# x = verlangt, in der Reihenfolge der Spalten von ladder_frame; bei zwei Verknüpfungen gelten die ersten vier für ·
VERLANGT = {"Magma": "----", "Halbgruppe": "x---", "Monoid": "xx--", "Gruppe": "xxx-", "abelsche Gruppe": "xxxx",
            "Ring": "xx--x-", "kommutativer Ring": "xx-xx-", "Integritätsbereich": "xx-xxx", "Körper": "xxxxxx"}


def bilingual(name):
    """Der deutsche Name mit dem englischen in Klammern, wenn er anders lautet."""
    englisch = ENGLISCH.get(name, name)
    return name if englisch.lower() == name.lower() else f"{name} ({englisch})"


def examples(tabelle, name):
    """Die Beispiele aus one_frame oder two_frame, die das Abzählen genau auf diese Stufe gesetzt hat."""
    return [str(z).split(" (Stichprobe")[0].split(" (Polynome")[0] for z in tabelle.index[tabelle["also"] == name]]


def ladder_frame(eine, zwei):
    """Tabelle: je Struktur die Regeln, die sie verlangt (✓) oder nicht verlangt (–, die Regel darf gelten), und die
    Beispiele, die das Abzählen auf diese Stufe gesetzt hat. Jedes Beispiel verletzt die nächste Regel seiner Leiter."""
    eins, zweite = "Regeln der Verknüpfung (bei zwei Verknüpfungen: für ·)", "nur bei zwei Verknüpfungen"
    spalten = [(eins, "assoziativ"), (eins, "neutrales Element"), (eins, "Inverse"), (eins, "kommutativ"),
               (zweite, "+ abelsche Gruppe, · distributiv"), (zweite, "keine Nullteiler"),
               ("gezählt", "Beispiel (verletzt die nächste Regel)")]
    zeilen = {}
    for name, marken in VERLANGT.items():
        zeichen = ["✓" if m == "x" else "–" for m in marken] + [""] * (6 - len(marken))
        if name == "Körper":
            zeichen[2] = "✓ (außer 0)"
        zeilen[bilingual(name)] = zeichen + ["; ".join(examples(eine if name in LEITER_EINE else zwei, name))]
    return pd.DataFrame(zeilen, index=pd.MultiIndex.from_tuples(spalten)).T
