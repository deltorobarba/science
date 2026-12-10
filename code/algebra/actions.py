"""Notebook algebra: Gruppen, die auf etwas wirken (Ecken, Flächen, Färbungen).

Eine Gruppe wirkt auf einer Menge von Punkten, wenn jedes Element die Punkte vertauscht. Dieses Modul bestimmt
Bahnen und Stabilisatoren durch Abzählen, zählt Färbungen bis auf Symmetrie einmal direkt (alle Färbungen in Bahnen
sortieren) und einmal mit dem Lemma von Burnside (Fixpunkte mitteln) und baut die 24 Drehungen des Würfels als
Permutationen seiner Ecken, Kanten und Flächen. Schritt 6 des Notebooks. Keine Daten von außen.
"""
import itertools

import numpy as np
import pandas as pd

import groups


# ----- Bahnen und Stabilisatoren -----
def orbit(perms, punkt):
    """Alle Punkte, auf die der Punkt von irgendeinem Gruppenelement geschoben wird."""
    return sorted({p[punkt] for p in perms})


def orbits(perms):
    """Zerlegung aller Punkte in Bahnen."""
    offen, bahnen = set(range(len(perms[0]))), []
    while offen:
        bahn = orbit(perms, min(offen))
        offen -= set(bahn)
        bahnen.append(bahn)
    return bahnen


def stabilizer(perms, punkt):
    """Die Gruppenelemente, die den Punkt festlassen."""
    return [p for p in perms if p[punkt] == punkt]


def orbit_stabilizer_frame(wirkungen):
    """Bahnensatz zum Nachzählen: Für jede Wirkung ist Bahn × Stabilisator = Zahl der Gruppenelemente.

    wirkungen: Dict Name -> Liste von Permutationen (dieselbe Gruppe, verschiedene Punktmengen)."""
    zeilen = {}
    for name, perms in wirkungen.items():
        bahn, stab = len(orbit(perms, 0)), len(stabilizer(perms, 0))
        zeilen[name] = {"Punkte": len(perms[0]), "Bahn eines Punktes": bahn, "Stabilisator": stab,
                        "Bahn × Stabilisator": bahn * stab, "Gruppe": len(perms)}
    return pd.DataFrame(zeilen).T


# ----- Färbungen zählen -----
def act_on_coloring(perm, faerbung):
    """Die Symmetrie trägt die Farbe von Punkt i auf den Platz perm[i]."""
    neu = [None] * len(perm)
    for i, ziel in enumerate(perm):
        neu[ziel] = faerbung[i]
    return tuple(neu)


def colorings(perms, farben):
    """Alle Färbungen der Punkte mit so vielen Farben, in Bahnen sortiert (das direkte Abzählen).

    Gibt eine Liste von Bahnen; jede Bahn ist eine sortierte Liste von Färbungen (Tupel aus Farbnummern)."""
    offen = set(itertools.product(range(farben), repeat=len(perms[0])))
    bahnen = []
    for f in sorted(offen, key=lambda t: (sum(t), t)):
        if f in offen:
            bahn = sorted({act_on_coloring(p, f) for p in perms})
            offen -= set(bahn)
            bahnen.append(bahn)
    return bahnen


def fixed_colorings(perm, farben):
    """Eine Färbung bleibt unter der Symmetrie gleich, wenn jeder Zyklus einfarbig ist: farben hoch Zahl der Zyklen."""
    return farben ** len(groups.cycles(perm))


def burnside(perms, farben):
    """Lemma von Burnside: Zahl der Bahnen = Mittel der Fixpunktzahlen über die Gruppe."""
    summe = sum(fixed_colorings(p, farben) for p in perms)
    assert summe % len(perms) == 0
    return summe // len(perms)


def burnside_frame(g, perms, farben, klassennamen=None):
    """Je Klasse der Gruppe: wie viele Elemente, wie viele Zyklen auf den Punkten, wie viele Färbungen sie festlassen.

    g: die Gruppe (für die Klassen), perms: ihre Elemente als Permutationen der gefärbten Punkte, in derselben
    Reihenfolge. Die letzte Zeile summiert und teilt durch die Gruppenordnung."""
    zeilen = []
    for nr, klasse in enumerate(g.conjugacy_classes()):
        p = perms[klasse[0]]
        zyklen = sorted((len(z) for z in groups.cycles(p)), reverse=True)
        name = klassennamen[nr] if klassennamen else g.text(klasse)
        zeilen.append({"Klasse": name, "Elemente": len(klasse), "Zyklen": " + ".join(map(str, zyklen)),
                       "feste Färbungen je Element": fixed_colorings(p, farben),
                       "Beitrag": len(klasse) * fixed_colorings(p, farben)})
    df = pd.DataFrame(zeilen)
    summe = int(df["Beitrag"].sum())
    df.loc[len(df)] = {"Klasse": f"Summe {summe} / {g.order} Elemente = {summe // g.order} Bahnen", "Elemente": g.order,
                       "Zyklen": "", "feste Färbungen je Element": "", "Beitrag": summe}
    return df.set_index("Klasse")


def count_frame(wirkungen, farbzahlen):
    """Zahl der Färbungen bis auf Symmetrie, direkt gezählt und nach Burnside, für mehrere Wirkungen und Farbzahlen."""
    zeilen = []
    for name, perms in wirkungen.items():
        for k in farbzahlen:
            alle = k ** len(perms[0])
            direkt = len(colorings(perms, k)) if alle <= 200_000 else None
            zeilen.append({"Wirkung": name, "Farben": k, "Färbungen": alle,
                           "Bahnen (gezählt)": "" if direkt is None else direkt, "Bahnen (Burnside)": burnside(perms, k)})
    return pd.DataFrame(zeilen).set_index(["Wirkung", "Farben"])


# ----- Die Drehungen des Würfels -----
def cube():
    """Die 24 Drehungen des Würfels. Gibt die Gruppe (aus den Permutationen der Ecken), ein Dict mit den
    Permutationen der Ecken, Kanten, Flächen und Raumdiagonalen und die Namen der fünf Klassen.

    Eine Drehung ist eine 3×3-Matrix, die die Achsen vertauscht und Vorzeichen setzt, mit Determinante +1."""
    matrizen = []
    for perm in itertools.permutations(range(3)):
        for vz in itertools.product((1, -1), repeat=3):
            m = np.zeros((3, 3), dtype=int)
            for zeile, (spalte, v) in enumerate(zip(perm, vz)):
                m[zeile, spalte] = v
            if round(np.linalg.det(m)) == 1:
                matrizen.append(m)
    matrizen.sort(key=lambda m: (-int(np.trace(m)), m.flatten().tolist()))        # die Identität zuerst
    ecken = [np.array(v) for v in itertools.product((1, -1), repeat=3)]
    flaechen = [np.array(v) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    kanten = [np.array(v) for v in itertools.product((1, 0, -1), repeat=3) if sorted(map(abs, v)) == [0, 1, 1]]
    diagonalen = [e for e in ecken if e[0] == 1]                                     # je Diagonale eine Ecke

    def wirkung(punkte, bis_auf_vorzeichen=False):
        def nummer(v):
            for i, p in enumerate(punkte):
                if (p == v).all() or (bis_auf_vorzeichen and (p == -v).all()):
                    return i
        return [tuple(nummer(m @ p) for p in punkte) for m in matrizen]
    wirkungen = {"8 Ecken": wirkung(ecken), "12 Kanten": wirkung(kanten), "6 Flächen": wirkung(flaechen),
                 "4 Raumdiagonalen": wirkung(diagonalen, True)}
    g = groups.Group.from_perms(wirkungen["8 Ecken"], "O")
    namen = []
    for klasse in g.conjugacy_classes():                                             # Art der Drehung aus Spur und Form
        m = matrizen[klasse[0]]
        halb = "180° um eine Flächenachse" if (m == np.diag(np.diag(m))).all() else "180° um eine Kantenachse"
        namen.append({3: "nichts tun", 1: "90° um eine Flächenachse", 0: "120° um eine Raumdiagonale", -1: halb}[int(np.trace(m))])
    return g, wirkungen, namen
