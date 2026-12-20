"""Notebook algebra: Abbildungen (Landkarte der Strukturen, Symmetrien des Quadrats, Untergruppen, Potenzen,
Nebenklassen, Färbungen, Eigenwerte vor und nach dem Mitteln, Molekül mit Achsen und Orbitalen,
Multiplikationstafeln, Verband der Ideale, Periode und Fourier-Spektrum, Galois-Theorie).

Farben: Blau = erste Sorte (Drehungen, Normalteiler, zyklisch, besetzt), Orange = zweite Sorte (Spiegelungen, kein
Normalteiler, nicht zyklisch, Nullteiler), Grün = Hervorhebung (Produkt 1, π-Niveaus), Grau = Hilfslinien.
"""
import itertools
from math import gcd

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import characters
import fields
import groups
import modular
import molecules
import structures

BLAU, ORANGE, GRUEN, TINTE, GRAU = "#257de0", "#f47230", "#00b894", "#1a2028", "#56616f"
HELL = "#d9dee4"
BLAU_HELL, ORANGE_HELL, GRUEN_HELL = "#d6e6f9", "#fde0d1", "#c9f0e6"
PALETTE = ["#d6e6f9", "#fde0d1", "#c9f0e6", "#ece3f7", "#fdf1c7", "#e3e7ec", "#f9d9e5", "#d5eef5"]


def _achse(ax, titel, x, y):
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
    ax.set_xlabel(x), ax.set_ylabel(y)
    ax.grid(True, color=HELL, linewidth=0.6)
    ax.set_axisbelow(True)
    for seite in ("top", "right"):
        ax.spines[seite].set_visible(False)


def _tafel(ax, farbnummern, texte, zeilen, spalten, titel, x, y, farben=PALETTE, schrift=8.5):
    """Tafel als Raster: Farbe je Zelle aus farbnummern, Text je Zelle aus texte."""
    n, m = np.shape(farbnummern)
    ax.imshow(farbnummern, cmap=ListedColormap(farben), vmin=-0.5, vmax=len(farben) - 0.5, aspect="equal")
    for i in range(n):
        for j in range(m):
            ax.text(j, i, texte[i][j], ha="center", va="center", fontsize=schrift, color=TINTE)
    ax.set_xticks(range(m), spalten, fontsize=schrift), ax.set_yticks(range(n), zeilen, fontsize=schrift)
    ax.xaxis.tick_top(), ax.xaxis.set_label_position("top")
    ax.set_xticks(np.arange(m + 1) - 0.5, minor=True), ax.set_yticks(np.arange(n + 1) - 0.5, minor=True)
    ax.grid(which="minor", color="white", linewidth=1.2)
    ax.tick_params(which="both", length=0)
    for seite in ax.spines.values():
        seite.set_visible(False)
    ax.set_xlabel(x), ax.set_ylabel(y)
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left", pad=10)


# ----- Schritt 1 -----
def structure_figure(eine, zwei):
    """Landkarte der Strukturen als drei Leitern: eine Verknüpfung, zwei Verknüpfungen, dazu Skalare. Am Pfeil steht
    die Regel, die zur nächsten Stufe dazukommt. Im Kasten stehen der Name (englisch in Klammern), ein Beispiel und
    rechts der Schritt des Notebooks; links und in der Mitte stammt das Beispiel aus dem Abzählen und verletzt die
    nächste Regel. Gestrichelt: Verbindungen zwischen den Leitern und was neben ihnen steht."""
    def kurz(tabelle, name, platz=44):
        text = ""
        for b in sorted(structures.examples(tabelle, name), key=len):
            text = b if not text else (f"{text}; {b}" if len(text) + len(b) + 2 <= platz else text)
        return text
    # je Stufe: Zeile, Name, Regel am Pfeil davor, Beispiel, Schritt, Teil der Leiter
    leitern = [
        ("Eine Verknüpfung", "das Ergebnis liegt wieder in der Menge", BLAU, BLAU_HELL, [
            (0, "Magma", "", kurz(eine, "Magma"), "", True),
            (1, "Halbgruppe", "+ assoziativ", kurz(eine, "Halbgruppe"), "", True),
            (2, "Monoid", "+ neutrales Element", kurz(eine, "Monoid"), "", True),
            (3, "Gruppe", "+ Inverse", kurz(eine, "Gruppe"), "Schritte 2 bis 8", True),
            (4, "abelsche Gruppe", "+ kommutativ", kurz(eine, "abelsche Gruppe"), "Schritt 4", True)]),
        ("Zwei Verknüpfungen, + und ·", "mit + abelsche Gruppe, mit · Monoid, · distributiv über +", ORANGE, ORANGE_HELL, [
            (0, "Ring", "", kurz(zwei, "Ring"), "", True),
            (1, "kommutativer Ring", "+ · ist kommutativ", kurz(zwei, "kommutativer Ring"), "Schritt 9", True),
            (2, "Integritätsbereich", "+ keine Nullteiler", kurz(zwei, "Integritätsbereich"), "", True),
            (4, "Körper", "+ Inverse außer für 0", kurz(zwei, "Körper"), "Schritte 11 und 12", True)]),
        ("Dazu Skalare, die Elemente strecken", "abelsche Gruppe mit Skalaren aus einem Ring", GRUEN, GRUEN_HELL, [
            (0, "Modul", "", "Z₆ über den ganzen Zahlen", "", True),
            (1, "Vektorraum", "+ Skalare aus einem Körper", "Bitvektoren über GF(2)", "Schritte 11 und 12", True),
            (2, "Algebra", "+ Produkt zweier Vektoren", "Matrizen, Polynome", "", True),
            (3, "Darstellung", "", "Gruppe wirkt auf einem Vektorraum", "Schritte 7 und 8", False)])]
    fig, ax = plt.subplots(figsize=(13, 7.0))
    breite, hoehe = 0.86, 0.56

    def kasten(spalte, oben, tief, farbe, hell, fest=True):
        ax.add_patch(Rectangle((spalte + (1 - breite) / 2, oben - tief), breite, tief, facecolor=hell, edgecolor=farbe,
                               linewidth=1.1, linestyle="-" if fest else (0, (4, 3))))

    def pfeil(spalte, von, nach, farbe, text=""):
        ax.annotate("", (spalte + 0.5, nach + 0.005), (spalte + 0.5, von - 0.005),
                    arrowprops={"arrowstyle": "-|>", "color": farbe, "linewidth": 1.3})
        ax.text(spalte + 0.53, (von + nach) / 2, text, ha="left", va="center", fontsize=8.8, color=farbe, fontweight="bold")

    for spalte, (titel, grund, farbe, hell, stufen) in enumerate(leitern):
        links = spalte + (1 - breite) / 2
        ax.text(spalte + 0.5, 5.36, titel, ha="center", va="bottom", fontsize=11, color=farbe, fontweight="bold")
        ax.text(spalte + 0.5, 5.19, grund, ha="center", va="center", fontsize=8.5, color=GRAU)
        for zeile, name, regel, beispiel, schritt, teil_der_leiter in stufen:
            oben = 5.0 - zeile
            kasten(spalte, oben, hoehe, farbe, hell if teil_der_leiter else "white", teil_der_leiter)
            kopf = ax.text(links + 0.03, oben - 0.09, name, ha="left", va="top", fontsize=10.5, color=TINTE, fontweight="bold")
            if structures.bilingual(name) != name:
                ax.annotate(f"({structures.ENGLISCH[name]})", (1, 0), xycoords=kopf, xytext=(4, 0.8), textcoords="offset points",
                            ha="left", va="bottom", fontsize=9, color=GRAU)
            ax.text(links + 0.03, oben - 0.34, beispiel, ha="left", va="top", fontsize=8.5, color=TINTE)
            ax.text(links + breite - 0.02, oben - hoehe + 0.04, schritt, ha="right", va="bottom", fontsize=8, color=farbe,
                    fontstyle="italic")
            if regel and zeile < 4:
                pfeil(spalte, oben + 1 - hoehe, oben, farbe, regel)

    # zwischen Integritätsbereich und Körper: drei Stufen, die das Notebook nicht rechnet
    oben, tief = 2.19, 0.82
    kasten(1, oben, tief, ORANGE, "white", False)
    ax.text(1.10, oben - 0.07, "drei Zwischenstufen zur Teilbarkeit, hier ohne Rechnung:", ha="left", va="top",
            fontsize=7.7, color=GRAU)
    ax.text(1.10, oben - 0.23, "+ Primzerlegung eindeutig: faktorieller Ring (UFD)\n"
            "+ jedes Ideal von einem Element erzeugt: Hauptidealring (PID)\n"
            "+ Division mit Rest: euklidischer Ring (Euclidean domain)\n"
            "Die ganzen Zahlen erfüllen alle drei.", ha="left", va="top", fontsize=7.7, color=TINTE,
            linespacing=1.4)
    pfeil(1, 3.0 - hoehe, oben, ORANGE)
    pfeil(1, oben - tief, 1.0, ORANGE, leitern[1][4][3][2])

    # Verbindungen zwischen den Leitern
    for von, nach, text in (((0.93, 0.72), (1.07, 4.72), "zweite Verknüpfung · dazu"), ((1.93, 0.72), (2.07, 3.72), "als Skalare")):
        ax.annotate("", nach, von, arrowprops={"arrowstyle": "-|>", "color": GRAU, "linewidth": 1.1, "linestyle": (0, (4, 3))})
        ax.text((von[0] + nach[0]) / 2 - 0.036, (von[1] + nach[1]) / 2, text, rotation=90, ha="center", va="center",
                fontsize=8, color=GRAU)

    # Legende im freien Feld rechts unten
    ax.add_patch(Rectangle((2.07, 0.44), breite, hoehe, facecolor="white", edgecolor=HELL, linewidth=1.0))
    ax.annotate("", (2.115, 0.80), (2.115, 0.93), arrowprops={"arrowstyle": "-|>", "color": GRAU, "linewidth": 1.2})
    ax.text(2.14, 0.865, "eine Regel mehr; die Regeln darüber gelten weiter", ha="left", va="center", fontsize=8, color=GRAU)
    ax.text(2.10, 0.70, "Beispiele links und Mitte: gezählt; nächste Regel verletzt", ha="left", va="center", fontsize=8, color=GRAU)
    ax.text(2.10, 0.54, "gestrichelt: Verbindung; Stufe ohne Rechnung", ha="left", va="center", fontsize=8, color=GRAU)

    ax.set_xlim(0, 3), ax.set_ylim(0.34, 5.66)
    ax.axis("off")
    ax.set_title("Die Strukturen der Algebra als Leitern: am Pfeil steht die Regel, die dazukommt", fontsize=11, color=TINTE, loc="left")
    plt.tight_layout()
    plt.show()


# ----- Schritt 2 -----
def square_figure(g):
    """Links die acht Symmetrien des Quadrats: wo die Ecken 1 bis 4 nach der Bewegung liegen (Ecke 1 hervorgehoben,
    gestrichelt die Spiegelachse). Rechts die Verknüpfungstafel, Drehungen blau, Spiegelungen orange."""
    n = g.order // 2
    winkel = np.pi / 4 + 2 * np.pi * np.arange(n) / n
    platz = np.column_stack([np.cos(winkel), np.sin(winkel)])
    fig = plt.figure(figsize=(13, 4.6))
    raster = fig.add_gridspec(2, n + 4, width_ratios=[1] * n + [0.02] + [1.15 * n / 4] * 3)
    for nr, perm in enumerate(g.perms):
        ax = fig.add_subplot(raster[nr // n, nr % n])
        farbe = BLAU if nr < n else ORANGE
        ax.add_patch(Polygon(platz, closed=True, facecolor=BLAU_HELL if nr < n else ORANGE_HELL, edgecolor=farbe, linewidth=1.6))
        for ecke, ziel in enumerate(perm):
            ax.text(*(1.32 * platz[ziel]), str(ecke + 1), ha="center", va="center", fontsize=10,
                    color="white" if ecke == 0 else TINTE, fontweight="bold" if ecke == 0 else "normal",
                    bbox=dict(boxstyle="circle,pad=0.25", facecolor=TINTE if ecke == 0 else "white", edgecolor=GRAU, linewidth=0.6))
        if nr >= n:                                            # Spiegelachse: durch die Mitte zwischen Platz i und seinem Bild
            mitte = next(platz[i] + platz[perm[i]] for i in range(n) if np.hypot(*(platz[i] + platz[perm[i]])) > 1e-9)
            mitte = 1.75 * mitte / np.hypot(*mitte)
            ax.plot([-mitte[0], mitte[0]], [-mitte[1], mitte[1]], color=GRAU, linewidth=1.0, linestyle="--")
        ax.set_xlim(-1.9, 1.9), ax.set_ylim(-1.9, 1.9), ax.set_aspect("equal"), ax.axis("off")
        zusatz = (f"{360 * nr // n}°" if nr else "nichts tun") if nr < n else "Spiegelung"
        ax.set_title(f"{g.names[nr]}  ({zusatz})", fontsize=9.5, color=TINTE)
    ax = fig.add_subplot(raster[:, n + 1:])
    sorte = (g.table >= n).astype(int)
    _tafel(ax, sorte, np.array(g.names)[g.table], g.names, g.names,
           "Verknüpfungstafel a·b (erst b, dann a)", "b", "a", [BLAU_HELL, ORANGE_HELL])
    form = "Quadrats" if n == 4 else f"regelmäßigen {n}-Ecks"
    fig.suptitle(f"Die {g.order} Symmetrien des {form}: blau Drehungen, orange Spiegelungen", fontsize=11, color=TINTE, x=0.01, ha="left")
    plt.tight_layout()
    plt.show()


# ----- Schritt 3 -----
def lattice_figure(g, andere):
    """Links alle Untergruppen von g, nach Größe gestapelt; eine Linie heißt "liegt direkt darin". Blau gefüllt:
    Normalteiler. Rechts für die Gruppe andere: wie viele Untergruppen es zu jedem Teiler der Gruppenordnung gibt."""
    untergruppen = g.subgroups()
    stufen = sorted({len(h) for h in untergruppen})
    kanten = [(a, b) for a in untergruppen for b in untergruppen
              if a < b and not any(a < c < b for c in untergruppen)]
    reihen = {s: [h for h in untergruppen if len(h) == s] for s in stufen}
    x = {}

    def setze(stufe):
        for i, h in enumerate(reihen[stufe]):
            x[h] = (i + 0.5) / len(reihen[stufe])
    def laenge():
        return sum((x[u] - x[o]) ** 2 for u, o in kanten)
    for s in stufen:
        setze(s)
    for _ in range(3):                                         # Reihenfolge je Stufe so, dass die Linien kurz werden
        for s in stufen[::-1]:
            if len(reihen[s]) <= 7:
                beste = min(itertools.permutations(reihen[s]),
                            key=lambda folge: (reihen.__setitem__(s, list(folge)), setze(s), round(laenge(), 9))[2])
                reihen[s] = list(beste)
                setze(s)
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 4.4), width_ratios=[2.3, 1])
    hoehe = {s: i for i, s in enumerate(stufen)}
    for u, o in kanten:
        a.plot([x[u], x[o]], [hoehe[len(u)], hoehe[len(o)]], color=GRAU, linewidth=0.9, zorder=1)
    for h in untergruppen:
        normal = g.is_normal(h)
        a.text(x[h], hoehe[len(h)], g.text(h), ha="center", va="center", fontsize=8.5, color=TINTE, zorder=3,
               bbox=dict(boxstyle="round,pad=0.35", facecolor=BLAU_HELL if normal else "white",
                         edgecolor=BLAU if normal else ORANGE, linewidth=1.3))
    a.set_yticks(range(len(stufen)), [f"Ordnung {s}" for s in stufen])
    a.set_xticks([]), a.set_xlim(-0.02, 1.02), a.set_ylim(-0.4, len(stufen) - 0.6)
    a.plot([], [], "s", color=BLAU_HELL, markeredgecolor=BLAU, label="Normalteiler")
    a.plot([], [], "s", color="white", markeredgecolor=ORANGE, label="kein Normalteiler")
    a.legend(frameon=False, fontsize=8.5, loc="lower right", bbox_to_anchor=(1.0, -0.02), ncol=2)
    _achse(a, f"Die {len(untergruppen)} Untergruppen von {g.name}: jede Ordnung teilt {g.order}", "", "")
    a.grid(False)
    for seite in ("bottom", "left"):
        a.spines[seite].set_visible(False)
    a.tick_params(length=0)
    zahl = groups.subgroup_counts(andere).iloc[0]
    b.bar([str(d) for d in zahl.index], zahl.values, color=[ORANGE if v == 0 else BLAU for v in zahl.values], width=0.65)
    for i, v in enumerate(zahl.values):
        b.text(i, v + 0.08, str(v) if v else "keine", ha="center", fontsize=9, color=ORANGE if v == 0 else TINTE)
    b.set_ylim(0, zahl.max() + 0.8)
    _achse(b, f"{andere.name} ({andere.order} Elemente): nicht zu jedem Teiler", "Ordnung der Untergruppe (Teiler von "
           f"{andere.order})", "Zahl der Untergruppen")
    b.grid(axis="x", visible=False)
    plt.tight_layout()
    plt.show()


# ----- Schritt 4 -----
def power_figure(n_zyklisch, n_nicht, uebersicht):
    """Links und Mitte die Potenzen a^k modulo n für jede Einheit a: Eine Zeile, in der alle Einheiten vorkommen,
    gehört zu einem Erzeuger (grün markiert). Rechts φ(n) für alle n der Übersicht, nach zyklisch oder nicht."""
    fig, achsen = plt.subplots(1, 3, figsize=(13, 3.9), width_ratios=[1.25, 0.95, 1.5])
    for ax, n in zip(achsen, (n_zyklisch, n_nicht)):
        einheiten, feld = modular.units(n), modular.powers(n)
        erzeuger = np.array([modular.order(a, n) == len(einheiten) for a in einheiten])
        farbe = np.where(feld == 1, 1, 0) + 2 * erzeuger[:, None] * (feld != 1)
        _tafel(ax, farbe, feld.astype(str), [str(a) for a in einheiten], [str(k) for k in range(1, len(einheiten) + 1)],
               f"a^k modulo {n}: " + (f"{erzeuger.sum()} Erzeuger" if erzeuger.any() else "kein Erzeuger"),
               "Exponent k", "Einheit a", ["#eef1f4", ORANGE_HELL, GRUEN_HELL], schrift=9.5)
    ax = achsen[2]
    for wert, farbe, name in ((True, BLAU, "zyklisch (ein Erzeuger)"), (False, ORANGE, "nicht zyklisch")):
        teil = uebersicht[uebersicht["zyklisch"] == wert]
        ax.plot(teil.index, teil["φ(n)"], "o" if wert else "s", color=farbe, markersize=4.2, label=f"{name}: {len(teil)}")
    ax.plot(uebersicht.index, uebersicht.index - 1, color=GRAU, linewidth=0.9, linestyle="--", label="n − 1 (Primzahlen)")
    _achse(ax, "Größe der Einheitengruppe und ob sie zyklisch ist", "n", "φ(n) = Zahl der Einheiten modulo n")
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    fig.suptitle("Potenzen der Einheiten: orange = 1 erreicht, grün = Zeile eines Erzeugers (alle Einheiten kommen vor)",
                 fontsize=11, color=TINTE, x=0.01, ha="left")
    plt.tight_layout()
    plt.show()


# ----- Schritt 5 -----
def coset_figure(g, normal, nicht_normal):
    """Die Verknüpfungstafel, die Elemente nach Nebenklassen einer Untergruppe sortiert und jedes Produkt nach seiner
    Nebenklasse gefärbt. Bei einem Normalteiler entstehen einfarbige Blöcke (die Tafel der Faktorgruppe), sonst nicht."""
    fig, achsen = plt.subplots(1, 2, figsize=(11.5, 5.0))
    for ax, h in zip(achsen, (normal, nicht_normal)):
        klassen = g.cosets(h)
        folge = [x for k in klassen for x in sorted(k)]
        wo = {x: i for i, k in enumerate(klassen) for x in k}
        teil = g.table[np.ix_(folge, folge)]
        namen = [g.names[x] for x in folge]
        art = "Normalteiler: Blöcke" if g.is_normal(h) else "kein Normalteiler: keine Blöcke"
        _tafel(ax, np.vectorize(wo.get)(teil), np.array(g.names)[teil], namen, namen,
               f"Nebenklassen von {g.text(h)}\n{art}", "b", "a")
        for i in range(1, len(klassen)):
            ax.axhline(i * len(h) - 0.5, color=TINTE, linewidth=1.1), ax.axvline(i * len(h) - 0.5, color=TINTE, linewidth=1.1)
    fig.suptitle(f"Tafel von {g.name}, sortiert nach Nebenklassen; Farbe = Nebenklasse des Produkts a·b", fontsize=11,
                 color=TINTE, x=0.01, ha="left")
    plt.tight_layout()
    plt.show()


# ----- Schritt 6 -----
def coloring_figure(bahnen, farben=("white", BLAU, ORANGE)):
    """Alle Färbungen der vier Ecken, nach Bahnen gruppiert: Färbungen in einem Kasten gehen durch Drehen oder
    Spiegeln ineinander über."""
    n = len(bahnen[0][0])
    winkel = np.pi / 4 + 2 * np.pi * np.arange(n) / n
    platz = 0.36 * np.column_stack([np.cos(winkel), np.sin(winkel)])
    spalten = 16
    zeilen, x, y, lage = 1, 0.0, 0, []
    for bahn in bahnen:                                       # Kästen nebeneinander, bei Bedarf neue Zeile
        if x + len(bahn) > spalten + 1e-9:
            x, y, zeilen = 0.0, y + 1, zeilen + 1
        lage.append((x, y))
        x += len(bahn) + 0.45
    breite = max(lx + len(b) for (lx, _), b in zip(lage, bahnen))
    fig, ax = plt.subplots(figsize=(13, 1.75 * zeilen + 0.5))
    for nr, (bahn, (lx, ly)) in enumerate(zip(bahnen, lage)):
        ax.add_patch(Rectangle((lx - 0.05, -1.55 * ly - 0.62), len(bahn) + 0.1, 1.22, facecolor="#f4f6f8", edgecolor=HELL, linewidth=1.0))
        ax.text(lx + len(bahn) / 2, -1.55 * ly + 0.72, f"Bahn {nr + 1}: {len(bahn)}", ha="center", fontsize=8.5, color=GRAU)
        for i, faerbung in enumerate(bahn):
            mitte = np.array([lx + i + 0.5, -1.55 * ly])
            ax.add_patch(Polygon(mitte + platz, closed=True, facecolor="none", edgecolor=GRAU, linewidth=1.0))
            ax.scatter(*(mitte + platz).T, s=95, c=[farben[f] for f in faerbung], edgecolors=TINTE, linewidths=0.9, zorder=3)
    ax.set_xlim(-0.2, breite + 0.2), ax.set_ylim(-1.55 * (zeilen - 1) - 0.75, 1.0)
    ax.set_aspect("equal"), ax.axis("off")
    ax.set_title(f"{sum(map(len, bahnen))} Färbungen der Ecken, {len(bahnen)} bis auf Symmetrie verschiedene",
                 fontsize=10.5, color=TINTE, loc="left")
    plt.tight_layout()
    plt.show()


# ----- Schritt 7 -----
def representation_figure(g, basis, elemente=("e", "r", "r²", "s")):
    """Oben die 4×4-Permutationsmatrizen P(g) auf den Ecken des Quadrats, unten dieselben Symmetrien nach demselben
    Basiswechsel Uᵀ P(g) U: Alle zerfallen gleichzeitig in drei irreduzible Blöcke (1×1 blau, 1×1 orange, 2×2 grün)."""
    ps, bs = characters.block_diagonalize(g, basis)
    fig, achsen = plt.subplots(2, len(elemente), figsize=(13.2, 6.2))
    ecken = ["E1", "E2", "E3", "E4"]
    neu = ["v₁", "v₂", "v₃", "v₄"]
    block_farben = np.zeros((4, 4), dtype=int)
    block_farben[0, 0] = 1
    block_farben[1, 1] = 2
    block_farben[2:4, 2:4] = 3
    labels = {"e": "e (0°)", "r": "r (90°)", "r²": "r² (180°)", "s": "s (Spiegelung)", "sr": "sr (Diagonale)"}
    fmt = lambda v: "0" if abs(v) < 1e-9 else f"{int(round(v))}" if abs(v - round(v)) < 1e-9 else f"{v:.1f}"

    for col, name in enumerate(elemente):
        idx = g.names.index(name)
        p, b = ps[idx], bs[idx]
        ax_o, ax_u = achsen[0, col], achsen[1, col]
        _tafel(ax_o, (np.abs(p) > 0.5).astype(int), [[fmt(x) for x in z] for z in p], ecken, ecken,
               f"P({labels.get(name, name)})", "", "Eckenbasis" if col == 0 else "", ["#eef1f4", BLAU_HELL], schrift=10)
        _tafel(ax_u, block_farben, [[fmt(x) for x in z] for z in b], neu, neu,
               f"Uᵀ·P({name})·U", "", "Blockbasis" if col == 0 else "", ["#eef1f4", BLAU_HELL, ORANGE_HELL, GRUEN_HELL], schrift=10)
        for (x0, y0, w, h, rand) in [(-0.48, -0.48, 0.96, 0.96, BLAU),
                                     (0.52, 0.52, 0.96, 0.96, ORANGE),
                                     (1.52, 1.52, 1.96, 1.96, GRUEN)]:
            ax_u.add_patch(Rectangle((x0, y0), w, h, fill=False, edgecolor=rand, linewidth=1.8))
        b1, b2, b3 = int(round(b[0, 0])), int(round(b[1, 1])), int(round(np.trace(b[2:4, 2:4])))
        s_txt = f"Spur = {b1 + b2 + b3}  ({b1} + {b2} + {b3})".replace("+ -", "− ")
        ax_u.set_xlabel(s_txt, fontsize=9, color=TINTE, labelpad=6)

    fig.suptitle("Darstellung von D₄: Oben 4×4-Permutationen auf Ecken, unten nach Basiswechsel U als Blöcke 1 + 1 + 2 (χ₁ blau, χ₃ orange, χ₅ grün)",
                 fontsize=10.8, color=TINTE, x=0.01, y=0.98, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()


# ----- Schritt 8 -----
def degeneracy_figure(zufall, mittel, stufen_vorher, stufen_nachher, name):
    """Links eine zufällige symmetrische Matrix, in der Mitte ihr Mittel über die Gruppe (nur wenige verschiedene
    Zahlen), rechts die Eigenwerte davor und danach; an jedem Strich steht, wie oft der Eigenwert vorkommt."""
    fig, (a, b, c, d) = plt.subplots(1, 4, figsize=(13, 3.7), width_ratios=[1.25, 1.25, 0.62, 0.62], layout="constrained")
    for ax, m, titel in ((a, zufall, "zufällige symmetrische Matrix"),
                         (b, mittel, f"gemittelt: {len(np.unique(mittel.round(9)))} verschiedene Zahlen")):
        grenze = np.abs(m).max()
        bild = ax.imshow(m, cmap="RdBu_r", vmin=-grenze, vmax=grenze)
        ax.set_xticks(range(len(m)), range(1, len(m) + 1)), ax.set_yticks(range(len(m)), range(1, len(m) + 1))
        ax.set_xlabel("Punkt"), ax.set_ylabel("Punkt")
        ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
        fig.colorbar(bild, ax=ax, shrink=0.82, pad=0.03, label="Matrixeintrag")
    for ax, stufen, farbe, titel in ((c, stufen_vorher, GRAU, "Eigenwerte davor"), (d, stufen_nachher, BLAU, "und danach")):
        werte = [w for w, _ in stufen]
        spanne = (max(werte) - min(werte)) or 1.0
        schrift, unten = [], -np.inf
        for wert, vielfach in stufen:                          # Beschriftungen auseinanderrücken, wenn Striche nah liegen
            ax.plot([0, 1], [wert, wert], color=farbe, linewidth=1.3 + 1.4 * (vielfach - 1), solid_capstyle="butt")
            unten = max(wert, unten + 0.075 * spanne)
            schrift.append((unten, wert, vielfach))
        for y, wert, vielfach in schrift:
            ax.plot([1.02, 1.16], [wert, y], color=HELL, linewidth=0.8)
            ax.text(1.2, y, f"{vielfach}-fach", va="center", fontsize=9, color=TINTE)
        ax.set_xlim(-0.15, 2.3), ax.set_xticks([])
        ax.set_ylim(min(werte) - 0.08 * spanne, max(werte) + 0.12 * spanne)
        _achse(ax, titel, f"{len(stufen)} verschiedene", "Eigenwert" if ax is c else "")
        ax.grid(axis="x", visible=False)
    fig.suptitle(f"Mitteln über die Symmetrien ({name}): gleiche Einträge, zusammenfallende Eigenwerte", fontsize=11,
                 color=TINTE, x=0.01, ha="left")
    plt.show()


# ----- Molekül (derzeit von keinem Schritt aufgerufen) -----
ACHSENFARBE = {2: GRAU, 3: ORANGE, 4: GRUEN, 5: "#8e5bd0", 6: BLAU}


def _drehachsen(ops):
    """Die Drehachsen eines Moleküls: Richtung und höchste Ordnung einer Drehung um sie."""
    achsen = {}
    for r in ops:
        if round(float(np.linalg.det(r))) != 1 or np.allclose(r, np.eye(3), atol=1e-6):
            continue
        werte, vektoren = np.linalg.eig(r)
        n = np.real(vektoren[:, int(np.argmin(np.abs(werte - 1)))])
        n = n / np.linalg.norm(n)
        n = n * np.sign(n[np.argmax(np.abs(n) > 1e-6)])
        schluessel = tuple(np.round(n, 3) + 0.0)
        achsen[schluessel] = max(achsen.get(schluessel, 0), molecules.rotation_order(r))
    return achsen


def _ebene(n):
    """Zwei Einheitsvektoren in der Ebene senkrecht zu n, fest gewählt (jeder Lauf gibt dasselbe Bild)."""
    e = np.eye(3)[int(np.argmin(np.abs(n)))]
    u = e - (e @ n) * n
    u = u / np.linalg.norm(u)
    return u, np.cross(n, u)


def _geruest(ax, flach, raum, symbole, farbe=TINTE, breite=2.2, punkt=60, zorder=3, wasserstoff=True):
    """Ein Molekül in der Zeichenebene: Bindungen (Atome näher als 1,75 Å, nicht H–H), schwere Atome gefüllt, H offen."""
    for i, j in itertools.combinations(range(len(raum)), 2):
        if np.linalg.norm(raum[i] - raum[j]) < 1.75 and not (symbole[i] == "H" and symbole[j] == "H") \
                and (wasserstoff or "H" not in (symbole[i], symbole[j])):
            ax.plot(*zip(flach[i], flach[j]), color=farbe, linewidth=breite, solid_capstyle="round", zorder=zorder)
    schwer = np.array([s != "H" for s in symbole])
    ax.scatter(*flach[schwer].T, s=punkt, color=farbe, zorder=zorder + 1, linewidths=0)
    if wasserstoff and (~schwer).any():
        ax.scatter(*flach[~schwer].T, s=punkt * 0.45, color="white", edgecolor=farbe, linewidth=1.0, zorder=zorder + 1)


def _leiter(ax, niveaus, schrift=True, marke=None):
    """Orbitalenergien als Leiter: ein Strich je Orbital, zusammenfallende nebeneinander, besetzte blau."""
    zeigen = niveaus[niveaus["Energie (eV)"] > -100]
    energien = zeigen["Energie (eV)"].to_numpy(dtype=float)
    spanne = (energien.max() - energien.min()) or 1.0
    unten, texte = -np.inf, []
    for energie, vielfach, name, elektronen in zip(energien, zeigen["Entartung"], zeigen["Darstellung"], zeigen["Elektronen"]):
        farbe = BLAU if elektronen else GRAU
        for k in range(vielfach):
            mitte = (k - (vielfach - 1) / 2) * 0.62
            ax.plot([mitte - 0.24, mitte + 0.24], [energie, energie], color=farbe, linewidth=2.4, solid_capstyle="butt")
            if elektronen and schrift:
                ax.text(mitte, energie + 0.012 * spanne, "↑↓", ha="center", va="bottom", fontsize=9, color=farbe)
        unten = max(energie, unten + (0.055 if len(zeigen) < 12 else 0.04) * spanne)
        texte.append((unten, energie, f"{name}, {vielfach}-fach" if vielfach > 1 else name))
        if marke is not None and np.abs(np.asarray(marke) - energie).min() < 0.02:
            ax.text(1.25, energie, "π", va="center", ha="left", fontsize=10, color=GRUEN, fontweight="bold")
    if schrift:
        for y, energie, text in texte:
            ax.plot([1.65, 1.85], [energie, y], color=HELL, linewidth=0.8)
            ax.text(1.9, y, text, va="center", fontsize=9, color=TINTE)
    ax.axhline(0, color=HELL, linewidth=0.8)
    ax.set_xlim((-2.2, 3.4) if schrift else (-1.3, 1.9)), ax.set_xticks([])
    ax.set_ylim(energien.min() - 0.08 * spanne, max(energien.max(), unten if schrift else -np.inf) + 0.1 * spanne)
    return len(niveaus) - len(zeigen)


def _name(mol):
    symbole = [mol.atom_symbol(i) for i in range(mol.natm)]
    return "".join(c.translate(molecules.TIEF) if c.isdigit() else c for c in _formel(symbole))


def molecule_figure(mol, rechnung, ops, niveaus):
    """Ebenes Molekül: links der Blick von oben mit Drehachsen und Spiegelebenen, in der Mitte die π-Orbitale aus
    Hartree-Fock auf ihrer Energie (Kreis je Atom: Fläche = Anteil, Farbe = Vorzeichen), rechts alle Niveaus.
    Anderes Molekül: links das Molekül im Raum mit seinen Drehachsen, rechts alle Niveaus mit ihrer Darstellung."""
    pi = molecules.pi_orbitals(mol, rechnung)
    if pi is None or not pi["Niveaus"]:
        return _raum_figure(mol, ops, niveaus)
    n = pi["Normale"]
    u, v = _ebene(n)
    raum = (mol.atom_coords() - mol.atom_coords().mean(axis=0)) * molecules.BOHR
    flach = raum @ np.column_stack([u, v])
    symbole = [mol.atom_symbol(i) for i in range(mol.natm)]
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13, 5.2), width_ratios=[1.0, 1.3, 0.55], layout="constrained")
    # links: Symmetrieelemente
    weite = 1.28 * np.linalg.norm(flach, axis=1).max()
    spiegel = [np.linalg.eigh((r + r.T) / 2)[1][:, 0] for r in ops if molecules.kind(r) == "σ"]      # Normalen der Spiegelebenen
    quer = [m for m in spiegel if abs(m @ n) < 1e-6]
    for m in quer:                                                     # Ebene senkrecht zum Bild: ihre Schnittlinie
        d = np.cross(n, m) @ np.column_stack([u, v])
        a.plot(*zip(-weite * d, weite * d), color=BLAU_HELL, linewidth=7, solid_capstyle="butt", zorder=0)
    achsen = _drehachsen(ops)
    liegend = [np.array(k) for k in achsen if abs(np.array(k) @ n) < 1e-3]
    for k in liegend:
        d = k @ np.column_stack([u, v])
        a.plot(*zip(-weite * d, weite * d), color=GRAU, linewidth=1.3, linestyle=(0, (5, 3)), zorder=1)
    _geruest(a, flach, raum, symbole, punkt=330, breite=2.6)
    for punkt, symbol in zip(flach, symbole):
        a.text(*punkt, symbol, ha="center", va="center", fontsize=8.5, color=TINTE if symbol == "H" else "white", zorder=6)
    haupt = max((o for k, o in achsen.items() if abs(abs(np.array(k) @ n) - 1) < 1e-3), default=0)
    marken = []
    if haupt:
        a.scatter([0], [0], s=70, color=ORANGE, zorder=7)
        marken.append(Line2D([], [], marker="o", linestyle="", color=ORANGE, markersize=7,
                             label=f"Drehachse C{str(haupt).translate(molecules.TIEF)} senkrecht zum Bild (um {360 // haupt}° drehen)"))
    if liegend:
        marken.append(Line2D([], [], color=GRAU, linewidth=1.3, linestyle=(0, (5, 3)),
                             label=f"{len(liegend)} Drehachse{'n' if len(liegend) > 1 else ''} C₂ im Bild (umklappen)"))
    if quer:
        marken.append(Line2D([], [], color=BLAU_HELL, linewidth=7,
                             label=f"{len(quer)} Spiegelebene{'n' if len(quer) > 1 else ''} senkrecht zum Bild"))
    rest = ["die Bildebene ist auch eine Spiegelebene"] if len(spiegel) > len(quer) else []
    rest += ["Inversion am Mittelpunkt"] if any(molecules.kind(r) == "i" for r in ops) else []
    if rest:
        marken.append(Line2D([], [], linestyle="", label="dazu: " + ", ".join(rest)))
    a.legend(handles=marken, loc="upper center", bbox_to_anchor=(0.5, -0.01), fontsize=8.5, frameon=False, handlelength=2.2)
    a.set_xlim(-weite, weite), a.set_ylim(-weite, weite), a.set_aspect("equal"), a.axis("off")
    a.set_title(f"{_name(mol)} von oben: Punktgruppe {mol.topgroup}, {len(ops)} Operationen", fontsize=10.5, color=TINTE, loc="left")
    # Mitte: π-Orbitale auf ihrer Energie
    energien = [float(np.mean(pi["Energie"][niveau])) for niveau in pi["Niveaus"]]
    spanne = max(energien) - min(energien) or 10.0
    unten, oben = min(energien) - 0.23 * spanne - 3, max(energien) + 0.23 * spanne + 3
    b.set_xlim(0, 1), b.set_ylim(unten, oben)
    schwer = np.array([s != "H" for s in symbole])
    rand = np.linalg.norm(flach[schwer], axis=1).max() + 1.05
    gross = np.abs(pi["Koeffizient"]).max()
    for niveau, energie in zip(pi["Niveaus"], energien):
        besetzt = bool(pi["besetzt"][niveau[0]])
        b.plot([0.0, 0.68], [energie, energie], color=BLAU if besetzt else GRAU, linewidth=1.2, zorder=1)
        b.text(0.7, energie, f"{len(niveau)} Orbital{'e' if len(niveau) > 1 else ''}, " + f"{energie:.1f} eV".replace(".", ",").replace("-", "−")
               + ("\nbesetzt ↑↓" if besetzt else "\nleer"), va="center", fontsize=9, color=TINTE, linespacing=1.25)
        for k, nummer in enumerate(niveau):
            mitte = 0.14 if len(niveau) == 1 else 0.33 + 0.24 * k
            bild = b.inset_axes([mitte - 0.11, (energie - unten) / (oben - unten) - 0.105, 0.22, 0.21], zorder=3)
            bild.patch.set_alpha(0.92)
            _geruest(bild, flach[schwer], raum[schwer], list(np.array(symbole)[schwer]), farbe=HELL, breite=1.4, punkt=10)
            for punkt, koeff in zip(flach, pi["Koeffizient"][nummer]):
                if abs(koeff) > 0.02 * gross:
                    bild.add_patch(plt.Circle(punkt, 0.78 * abs(koeff) / gross, facecolor=BLAU if koeff > 0 else ORANGE,
                                              edgecolor="white", linewidth=0.6, zorder=5))
            bild.set_xlim(-rand, rand), bild.set_ylim(-rand, rand), bild.set_aspect("equal")
            bild.set_xticks([]), bild.set_yticks([])
            for seite in bild.spines.values():
                seite.set_visible(False)
    b.set_xticks([])
    _achse(b, "π-Orbitale aus Hartree-Fock: Kreis = Anteil am Atom", "blau: positiv, orange: negativ, kein Kreis: Knoten", "Energie (eV)")
    b.grid(axis="x", visible=False)
    # rechts: alle Niveaus
    rumpf = _leiter(c, niveaus, schrift=False, marke=energien)
    _achse(c, "alle Niveaus", f"{rumpf} unter −100 eV\nnicht gezeigt" if rumpf else "ein Strich je Orbital", "Energie (eV)")
    c.grid(axis="x", visible=False)
    plt.show()


def _raum_figure(mol, ops, niveaus):
    """Links das Molekül im Raum mit seinen Drehachsen (Farbe nach Ordnung) und einer Spiegelebene. Rechts die
    Energien der Orbitale: ein Strich je Orbital, zusammenfallende nebeneinander, besetzte blau mit zwei Elektronen."""
    ort = (mol.atom_coords() - mol.atom_coords().mean(axis=0)) * molecules.BOHR
    symbole = [mol.atom_symbol(i) for i in range(mol.natm)]
    weite = 1.45 * np.linalg.norm(ort, axis=1).max()
    fig = plt.figure(figsize=(13, 5.2))
    raster = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.15])
    a = fig.add_subplot(raster[0], projection="3d", computed_zorder=False)
    kurz = np.linalg.norm(ort[:, None] - ort[None], axis=2)
    for i, j in itertools.combinations(range(len(ort)), 2):
        if kurz[i, j] < 1.75 and not (symbole[i] == "H" and symbole[j] == "H"):
            a.plot(*zip(ort[i], ort[j]), color=TINTE, linewidth=2.6, solid_capstyle="round", zorder=2)
    achsen = _drehachsen(ops)
    for richtung, ordnung in achsen.items():
        n = np.array(richtung)
        a.plot(*zip(-weite * n, weite * n), color=ACHSENFARBE.get(ordnung, GRAU), linewidth=1.5,
               linestyle=(0, (5, 3)) if ordnung == 2 else "-", zorder=1)
    spiegel = [r for r in ops if molecules.kind(r) == "σ"]
    hoehe, seite = np.radians(17), np.radians(28)                     # Blickrichtung
    blick = np.array([np.cos(hoehe) * np.cos(seite), np.cos(hoehe) * np.sin(seite), np.sin(hoehe)])
    if spiegel:                                                       # die Ebene zeichnen, auf die man am steilsten schaut
        zerlegt = [np.linalg.eigh((r + r.T) / 2)[1] for r in spiegel]
        vektoren = max(zerlegt, key=lambda v: abs(v[:, 0] @ blick))
        u, v = vektoren[:, 1], vektoren[:, 2]                         # Eigenwert +1: Vektoren in der Ebene
        ecken = [weite * 0.62 * (s * u + t * v) for s, t in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
        a.add_collection3d(Poly3DCollection([ecken], facecolor=BLAU, edgecolor=BLAU, alpha=0.1, linewidth=0.6, zorder=0))
    schwer = np.array([s != "H" for s in symbole])
    a.scatter(*ort[schwer].T, s=520, color=TINTE, depthshade=False, zorder=3)
    a.scatter(*ort[~schwer].T, s=230, color="white", edgecolor=TINTE, linewidth=1.3, depthshade=False, zorder=3)
    for punkt, symbol in zip(ort, symbole):
        a.text(*punkt, symbol, ha="center", va="center", fontsize=8.5, color=TINTE if symbol == "H" else "white", zorder=4)
    a.set_xlim(-weite * 0.72, weite * 0.72), a.set_ylim(-weite * 0.72, weite * 0.72), a.set_zlim(-weite * 0.72, weite * 0.72)
    a.set_box_aspect((1, 1, 1)), a.set_axis_off(), a.view_init(elev=17, azim=28)
    zahl = {}
    for ordnung in achsen.values():
        zahl[ordnung] = zahl.get(ordnung, 0) + 1
    marken = [Line2D([], [], color=ACHSENFARBE.get(o, GRAU), linewidth=1.5, linestyle=(0, (5, 3)) if o == 2 else "-",
                     label=f"{n} Drehachse{'n' if n > 1 else ''} C{str(o).translate(molecules.TIEF)}") for o, n in sorted(zahl.items(), reverse=True)]
    if spiegel:
        marken.append(Rectangle((0, 0), 1, 1, facecolor=BLAU, alpha=0.2, label=f"{len(spiegel)} Spiegelebene{'n' if len(spiegel) > 1 else ''}"
                                + (" (eine gezeichnet)" if len(spiegel) > 1 else "")))
    a.legend(handles=marken, loc="lower left", fontsize=8.5, frameon=False, bbox_to_anchor=(-0.05, -0.04))
    a.set_title(f"{_name(mol)}: Punktgruppe {mol.topgroup}, {len(ops)} Operationen", fontsize=10.5, color=TINTE, loc="left")
    b = fig.add_subplot(raster[1])
    rumpf = _leiter(b, niveaus)
    _achse(b, "Orbitalenergien (Hartree-Fock): ein Strich je Orbital, blau = besetzt",
           f"{rumpf} Rumpfniveau{'s' if rumpf > 1 else ''} unter −100 eV nicht gezeigt" if rumpf else "", "Energie (eV)")
    b.grid(axis="x", visible=False)
    plt.tight_layout()
    plt.show()


def _formel(symbole):
    zahl = {}
    for s in symbole:
        zahl[s] = zahl.get(s, 0) + 1
    return "".join(s + (str(n) if n > 1 else "") for s, n in zahl.items())


# ----- Schritt 9 -----
def rings_figure(n=12, teiler=(3, 4)):
    """Links und Mitte die Multiplikationstafeln der Ringe Z_6 und Z_8 (orange: Nullteiler, grün: Einheiten mit Produkt 1).
    Rechts zwei Ideale (d) in Z_n und ihre Faktorringe Z_n/(d) ≅ Z_d: ein maximales Ideal gibt einen Körper, ein
    nicht-maximales einen Ring mit Nullteilern."""
    tief = lambda k: str(k).translate(fields.TIEF)
    fig = plt.figure(figsize=(13.5, 4.7))
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 1.05, 1.65], wspace=0.28, left=0.04, right=0.98, top=0.77, bottom=0.07)
    for idx, (name, m) in enumerate([("Z₆: Ring mit Nullteilern", 6), ("Z₈: Ring mit Nullteilern", 8)]):
        ax = fig.add_subplot(gs[idx])
        t = fields.mul_table(m)
        innen = np.zeros_like(t)
        innen[1:, 1:] = 1
        farbe = np.where((t == 0) & (innen == 1), 1, np.where(t == 1, 2, 0))
        _tafel(ax, farbe, t.astype(str), range(m), range(m), name, "b", "a", ["#eef1f4", ORANGE_HELL, GRUEN_HELL], schrift=8.5)

    ax = fig.add_subplot(gs[2])
    ax.set_xlim(0, 10), ax.set_ylim(0, 6.2), ax.axis("off")
    ax.set_title(f"Ideale und Faktorringe in Z{tief(n)}", fontsize=10.5, color=TINTE, loc="left", pad=12)
    for y0, d in zip((3.35, 0.25), teiler):
        null = fields.zero_divisors(d)
        elem = ", ".join(str(x) for x in range(0, n, d))
        hell, rand = (GRUEN_HELL, GRUEN) if not null else (ORANGE_HELL, ORANGE)
        kopf = f"Ideal I = ({d}) = {{{elem}}}  →  " + ("maximal" if not null else "nicht maximal")
        fuss = (f"Faktorring Z{tief(n)}/({d}) ≅ Z{tief(d)}: "
                + ("keine Nullteiler → Körper" if not null else f"Nullteiler {', '.join(map(str, null))} → kein Körper"))
        ax.add_patch(FancyBboxPatch((0.05, y0), 9.9, 2.55, boxstyle="round,pad=0.05,rounding_size=0.18",
                                    facecolor=hell, edgecolor=rand, linewidth=1.3))
        ax.text(0.35, y0 + 2.22, kopf, fontsize=9.2, fontweight="bold", color=TINTE, va="center")
        breit = 9.2 / d
        for r in range(d):
            klasse = ", ".join(str(x) for x in range(r, n, d))
            x0 = 0.4 + r * breit
            ax.add_patch(FancyBboxPatch((x0, y0 + 0.82), breit - 0.22, 1.05, boxstyle="round,pad=0.03,rounding_size=0.12",
                                        facecolor="white", edgecolor=rand, linewidth=1.0))
            ax.text(x0 + (breit - 0.22) / 2, y0 + 1.56, f"{r} + I", fontsize=8.8, fontweight="bold", color=TINTE, ha="center", va="center")
            ax.text(x0 + (breit - 0.22) / 2, y0 + 1.08, f"{{{klasse}}}", fontsize=7.6, color=GRAU, ha="center", va="center")
        ax.text(0.35, y0 + 0.34, fuss, fontsize=8.6, color=TINTE, va="center")

    fig.suptitle("Ringe, Nullteiler und Faktorringe: orange = Nullteiler (a·b = 0), grün = Einheit (a·b = 1) / Körper",
                 fontsize=11, color=TINTE, x=0.01, y=0.96, ha="left")
    plt.show()


# ----- Schritt 10 -----
def ideal_lattice_figure(n=12, paar=(4, 6)):
    """Links das Hasse-Diagramm der Ideale von ℤ, die (n) enthalten: eines je Teiler, eine Linie heißt "liegt direkt
    darin". Grün: maximale Ideale. Blau: Summe und Schnitt des Paars. Rechts dieselben Ideale als Punkte auf der
    Zahlengeraden: k liegt in (d), wenn d ein Teiler von k ist; darunter Summe und Schnitt des Paars. Die Anordnung
    ist für n mit zwei Primteilern gedacht (12, 18, 20); bei drei Primteilern rücken die Kästen eng zusammen."""
    teiler, stufe, kanten = fields.ideal_lattice(n)
    prim = [d for d in teiler if stufe[d] == 1]
    a, b = paar
    g, k = gcd(a, b), a * b // gcd(a, b)
    richtung = {p: 1.6 * (-1 + 2 * i / (len(prim) - 1) if len(prim) > 1 else 0.0) for i, p in enumerate(prim)}

    def hoch(d, p):
        return 0 if d % p else 1 + hoch(d // p, p)
    lage = {d: (sum(richtung[p] * hoch(d, p) for p in prim), -stufe[d]) for d in teiler}
    farbe = {d: ("white", GRAU) if d == 1 else (GRUEN_HELL, GRUEN) if d in prim else (ORANGE_HELL, ORANGE) for d in teiler}
    fig, (li, re) = plt.subplots(1, 2, figsize=(13.5, 5.8), width_ratios=[1.15, 1.4])

    # links: Hasse-Diagramm
    blau = {(g, a), (g, b), (a, k), (b, k)}
    for u, v in kanten:
        (x0, y0), (x1, y1) = lage[u], lage[v]
        li.plot([x0, x1], [y0, y1], color=BLAU if (u, v) in blau else GRAU, linewidth=2.2 if (u, v) in blau else 1.0, zorder=1)
        li.text((x0 + x1) / 2 + 0.3 * (1 if x1 >= x0 else -1), (y0 + y1) / 2 + 0.03, f"× {v // u}", fontsize=8, color=GRAU,
                ha="center", va="center")
    tief = max(stufe.values())
    xn = lage[n][0]
    li.plot([xn, xn], [-tief, -tief - 1.05], color=GRAU, linewidth=1.0, linestyle=(0, (4, 3)), zorder=1)
    li.text(xn + 0.15, -tief - 0.52, f"dazwischen ({2 * n}), ({3 * n}), …", fontsize=8, color=GRAU, ha="left", va="center")
    for d, (x, y) in list(lage.items()) + [(0, (xn, -tief - 1.05))]:
        hell, rand = farbe.get(d, ("white", GRAU))
        li.add_patch(FancyBboxPatch((x - 0.85, y - 0.25), 1.7, 0.5, boxstyle="round,pad=0.02,rounding_size=0.08",
                                    facecolor=hell, edgecolor=rand, linewidth=1.3, zorder=2))
        name = "(1) = ℤ" if d == 1 else f"({d})"
        menge = "{0}" if d == 0 else f"{{0, ±{d}, ±{2 * d}, …}}"
        li.text(x, y + 0.09, name, fontsize=10, fontweight="bold", color=TINTE, ha="center", va="center", zorder=3)
        li.text(x, y - 0.12, menge, fontsize=7.6, color=GRAU, ha="center", va="center", zorder=3)
    xm, ym = (lage[a][0] + lage[b][0]) / 2, (lage[a][1] + lage[b][1]) / 2
    li.text(xm, ym + 0.2, f"↑ Summe\n({a}) + ({b}) = ({g})", fontsize=8.3, color=BLAU, ha="center", va="center", linespacing=1.25)
    li.text(xm, ym - 0.2, f"({a}) ∩ ({b}) = ({k})\n↓ Schnitt", fontsize=8.3, color=BLAU, ha="center", va="center", linespacing=1.25)
    rechts = max(x for x, _ in lage.values())
    links = min(x for x, _ in lage.values()) - 1.3
    li.annotate("", (links, -tief + 0.1), (links, -0.1), arrowprops={"arrowstyle": "-|>", "color": TINTE, "linewidth": 1.2})
    li.text(links - 0.22, -tief / 2, "oben teilt unten  =  oben enthält unten", rotation=90, fontsize=8.8, color=TINTE,
            ha="center", va="center")
    li.plot([], [], "s", color=GRUEN_HELL, markeredgecolor=GRUEN, label="maximal, wie jedes (p) mit Primzahl p: ℤ/(p) ist ein Körper")
    li.plot([], [], "s", color=ORANGE_HELL, markeredgecolor=ORANGE, label="nicht maximal: Faktorring mit Nullteilern")
    li.legend(frameon=False, fontsize=8, loc="lower left", bbox_to_anchor=(-0.02, -0.05))
    li.set_xlim(links - 0.5, rechts + 1.15), li.set_ylim(-tief - 2.0, 0.42)
    li.axis("off")
    li.set_title(f"Hasse-Diagramm der Ideale über ({n}): Linie = liegt direkt darin", fontsize=10.5, color=TINTE, loc="left")

    # rechts: die Ideale als Punkte auf der Zahlengeraden
    zahlen = np.arange(0, 2 * n + 1)
    zeilen = [(f"({d})", d, farbe[d][1]) for d in teiler]
    unten = [(f"({a}) + ({b})", g, BLAU, f"= ({g}): ggT({a}, {b}) = {g}"), (f"({a}) ∩ ({b})", k, BLAU, f"= ({k}): kgV({a}, {b}) = {k}")]
    re.add_patch(Rectangle((b - 0.45, -len(teiler) + 0.55), 0.9, len(teiler) - 0.1, facecolor=BLAU_HELL, edgecolor="none", zorder=0))
    re.text(b, 0.62, f"{b} liegt in (d) genau für die Teiler d von {b}", fontsize=8.3, color=BLAU, ha="left", va="bottom")
    for i, (name, d, rand) in enumerate(zeilen):
        re.scatter(zahlen, np.full(len(zahlen), -i), s=7, color=HELL, zorder=1)
        drin = zahlen[zahlen % d == 0]
        re.scatter(drin, np.full(len(drin), -i), s=62, color=rand, zorder=2)
        re.text(-1.1, -i, name, fontsize=9.5, fontweight="bold", color=TINTE, ha="right", va="center")
    for j, (name, d, rand, text) in enumerate(unten):
        y = -len(zeilen) - 0.9 - 1.25 * j
        re.scatter(zahlen, np.full(len(zahlen), y), s=7, color=HELL, zorder=1)
        drin = zahlen[zahlen % d == 0]
        re.scatter(drin, np.full(len(drin), y), s=62, color=rand, zorder=2)
        re.text(-1.1, y, name, fontsize=9.5, fontweight="bold", color=TINTE, ha="right", va="center")
        re.text(2 * n + 1.1, y, text, fontsize=9, color=BLAU, ha="left", va="center")
    y = -len(zeilen) - 0.9
    for wert, text in ((g, fields.bezout(a, b)), (a + b, f"{a + b} = {a} + {b}"), (2 * a + b, f"{2 * a + b} = 2·{a} + {b}")):
        re.text(wert, y - 0.42, text, fontsize=7.6, color=GRAU, ha="center", va="center")
    re.axhline(-len(zeilen) + 0.05, color=HELL, linewidth=1.0)
    re.set_xticks(zahlen[::2]), re.set_yticks([])
    re.set_xlim(-4.6, 2 * n + 11.5), re.set_ylim(-len(zeilen) - 2.75, 1.25)
    re.tick_params(length=0, labelsize=8)
    for seite in re.spines.values():
        seite.set_visible(False)
    re.set_title("Dieselben Ideale als Punkte: Die Zahl k liegt in (d), wenn d ein Teiler von k ist", fontsize=10.5, color=TINTE, loc="left")
    fig.suptitle("Ideale von ℤ: a teilt b genau dann, wenn (b) in (a) liegt; die Summe gehört zum ggT, der Schnitt zum kgV",
                 fontsize=11, color=TINTE, x=0.01, y=0.985, ha="left")
    plt.tight_layout(rect=(0, 0, 1, 0.96))
    plt.show()


# ----- Schritt 11 -----
def ring_figure(tafeln):
    """Multiplikationstafeln nebeneinander. Orange: Produkt 0 aus zwei Faktoren ungleich 0 (Nullteiler). Grün:
    Produkt 1 (die beiden Faktoren sind zueinander invers). In einem Körper hat jede Zeile außer der ersten ein grünes
    Feld und kein oranges."""
    fig, achsen = plt.subplots(1, len(tafeln), figsize=(13, 3.9))
    for ax, (name, t) in zip(achsen, tafeln.items()):
        n = len(t)
        innen = np.zeros_like(t)
        innen[1:, 1:] = 1
        farbe = np.where((t == 0) & (innen == 1), 1, np.where(t == 1, 2, 0))
        koerper = bool((t[1:, 1:] == 1).any(axis=1).all())
        _tafel(ax, farbe, t.astype(str), range(n), range(n), f"{name}: " + ("Körper" if koerper else "kein Körper"),
               "b", "a", ["#eef1f4", ORANGE_HELL, GRUEN_HELL], schrift=8.5)
    fig.suptitle("Produkte a·b: orange = 0 aus zwei Faktoren ≠ 0 (Nullteiler), grün = 1 (a und b sind invers)",
                 fontsize=11, color=TINTE, x=0.01, y=0.99, ha="left")
    plt.tight_layout(rect=(0, 0, 1, 0.95))
    plt.show()


# ----- Order finding (derzeit von keinem Schritt aufgerufen) -----
def order_figure(a, n, t, erfolg):
    """Links die Folge a^x modulo n mit ihrer Periode, in der Mitte die Verteilung der Messwerte nach der
    Fourier-Transformation (Spitzen bei Vielfachen von Q/r), rechts der Anteil der a, mit denen die Zerlegung
    klappt, für viele Produkte zweier Primzahlen."""
    r, q = modular.order(a, n), 2 ** t
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(13, 3.8))
    x = np.arange(3 * r + 1)
    ax1.vlines(x, 0, modular.period(a, n, len(x)), color=BLAU, linewidth=1.6)
    ax1.plot(x, modular.period(a, n, len(x)), "o", color=BLAU, markersize=5)
    for k in range(4):
        ax1.axvline(k * r, color=GRAU, linewidth=0.9, linestyle="--")
    ax1.set_xticks(range(0, 3 * r + 1, max(1, r // 2)))
    _achse(ax1, f"{a}^x modulo {n} wiederholt sich nach r = {r}", "Exponent x", f"{a}^x modulo {n}")
    p = modular.fourier_spectrum(a, n, t)
    ax2.vlines(np.arange(q), 0, p, color=BLAU, linewidth=1.3)
    marken = [k * q / r for k in range(r + 1)]
    ax2.plot(marken, np.full(len(marken), -0.035 * p.max()), "^", color=ORANGE, markersize=6, label=f"Vielfache von Q/r = {q / r:.4g}".replace(".", ","))
    ax2.set_xlim(-q * 0.04, q * 1.04), ax2.set_ylim(-0.07 * p.max(), 1.25 * p.max())
    _achse(ax2, f"Nach der Fourier-Transformation (Q = {q})", "Messwert y", "Wahrscheinlichkeit")
    ax2.legend(frameon=False, fontsize=8.5, loc="upper right")
    ax3.plot(erfolg.index, 100 * erfolg["Anteil"], "o", color=BLAU, markersize=3.2, alpha=0.75)
    ax3.axhline(50, color=GRAU, linewidth=1.0, linestyle="--", label="50 %")
    ax3.set_ylim(40, 102)
    _achse(ax3, f"{len(erfolg)} Produkte N = p·q: Anteil brauchbarer a", "N", "Anteil der a, die N zerlegen (%)")
    ax3.legend(frameon=False, fontsize=8.5, loc="lower right")
    plt.tight_layout()
    plt.show()


# ----- Schritt 12 -----
def _galois_box(ax, x, y, w, h, titel, unter, farbe, hell):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.03,rounding_size=0.08",
                                facecolor=hell, edgecolor=farbe, linewidth=1.4, zorder=3))
    ax.text(x, y + 0.08, titel, ha="center", va="center", fontsize=9.1, fontweight="bold", color=TINTE, zorder=4)
    ax.text(x, y - 0.14, unter, ha="center", va="center", fontsize=7.8, color=GRAU, zorder=4)


def galois_correspondence_figure():
    """Links: die drei Nullstellen von x³ − 2 in der komplexen Ebene (gleichseitiges Dreieck, Drehung r und
    Spiegelung s). Rechts: der Hauptsatz der Galois-Theorie — links der Untergruppenverband von S₃ (groß oben, klein
    unten), rechts gespiegelt der Zwischenkörper-Turm von ℚ (oben) bis ℚ(∛2, ω) (unten)."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 5.2), width_ratios=[0.92, 1.38])

    r_rad = 2 ** (1 / 3)
    t = np.linspace(0, 2 * np.pi, 240)
    a.plot(r_rad * np.cos(t), r_rad * np.sin(t), color=HELL, linewidth=1.1, linestyle="--", zorder=1)
    a.axhline(0, color=HELL, linewidth=0.9, zorder=1), a.axvline(0, color=HELL, linewidth=0.9, zorder=1)
    a.plot([-1.65, 1.65], [0, 0], color=ORANGE, linewidth=1.3, linestyle=(0, (5, 3)), alpha=0.85, zorder=2)
    a.text(-0.82, 0.07, "Spiegelung s (kompl. Konjugation)", color=ORANGE, fontsize=8.0, ha="left", va="bottom")
    winkel = [0.0, 2 * np.pi / 3, 4 * np.pi / 3]
    pts = np.array([[r_rad * np.cos(w), r_rad * np.sin(w)] for w in winkel])
    tri = np.vstack([pts, pts[0]])
    a.plot(tri[:, 0], tri[:, 1], color="#c8d2de", linewidth=1.3, zorder=2)
    for w0 in winkel:
        arc = np.linspace(w0 + 0.16, w0 + 2 * np.pi / 3 - 0.16, 40)
        a.plot(1.10 * r_rad * np.cos(arc), 1.10 * r_rad * np.sin(arc), color=BLAU, linewidth=1.9, zorder=4)
        a.annotate("", (1.10 * r_rad * np.cos(arc[-1]), 1.10 * r_rad * np.sin(arc[-1])),
                   (1.10 * r_rad * np.cos(arc[-4]), 1.10 * r_rad * np.sin(arc[-4])),
                   arrowprops={"arrowstyle": "-|>", "color": BLAU, "linewidth": 1.9}, zorder=5)
    a.text(0.66, 1.30, "Drehung r (120°)\nα₁ → α₂ → α₃ → α₁", color=BLAU, fontsize=8.3, fontweight="bold", ha="left", va="center")
    a.annotate("", (pts[2, 0] - 0.16, pts[2, 1] + 0.18), (pts[1, 0] - 0.16, pts[1, 1] - 0.18),
               arrowprops={"arrowstyle": "<->", "color": ORANGE, "linewidth": 2.0, "connectionstyle": "arc3,rad=0.22"}, zorder=5)
    a.text(-0.22, -0.34, "s tauscht\nα₂ ↔ α₃", color=ORANGE, fontsize=8.2, fontweight="bold", ha="center", va="center")
    for p, txt, (dx, dy) in zip(pts, ["α₁ = ∛2\n(reell)", "α₂ = ω∛2", "α₃ = ω²∛2"], [(0.14, 0.22), (-0.08, 0.24), (-0.08, -0.26)]):
        a.scatter(p[0], p[1], color=TINTE, s=64, zorder=6)
        a.text(p[0] + dx, p[1] + dy, txt, fontsize=8.8, fontweight="bold", color=TINTE, ha="left" if dx > 0 else "center", va="center", zorder=7)
    a.set_xlim(-1.75, 1.95), a.set_ylim(-1.68, 1.68), a.set_aspect("equal")
    _achse(a, "Nullstellen von x³ − 2 in ℂ: Symmetriegruppe S₃", "Realteil", "Imaginärteil")

    ug_s3, ug_a3, ug_e = (1.9, 4.2), (0.95, 2.85), (1.9, 0.35)
    ug_sp = [(2.20, 1.65), (3.20, 1.65), (4.20, 1.65)]
    fk_q, fk_qw, fk_l = (7.25, 4.2), (6.20, 2.85), (7.25, 0.35)
    fk_kub = [(7.25, 1.65), (8.25, 1.65), (9.25, 1.65)]
    for p, q, col, lw in [(ug_s3, ug_a3, BLAU, 2.0), (ug_a3, ug_e, BLAU, 2.0), (fk_q, fk_qw, GRUEN, 2.2), (fk_qw, fk_l, GRUEN, 2.2)] + [
        (ende, mitte, HELL, 1.2) for ende, gruppe in ((ug_s3, ug_sp), (ug_e, ug_sp), (fk_q, fk_kub), (fk_l, fk_kub)) for mitte in gruppe]:
        b.plot([p[0], q[0]], [p[1], q[1]], color=col, linewidth=lw, zorder=1)
    for x1, x2, y, col in [(ug_s3[0] + 0.83, fk_q[0] - 0.65, 4.2, BLAU), (ug_a3[0] + 0.84, fk_qw[0] - 0.68, 2.85, BLAU),
                           (ug_sp[2][0] + 0.48, fk_kub[0][0] - 0.48, 1.65, ORANGE), (ug_e[0] + 0.83, fk_l[0] - 0.78, 0.35, BLAU)]:
        b.annotate("", (x2, y), (x1, y), arrowprops={"arrowstyle": "<->", "color": col, "linewidth": 1.3, "linestyle": (0, (3, 2))}, zorder=2)
    _galois_box(b, *ug_s3, 1.56, 0.56, "S₃", "|H| = 6 (normal)", BLAU, BLAU_HELL)
    _galois_box(b, *ug_a3, 1.56, 0.56, "A₃ = {e, r, r²}", "|H| = 3 (normal)", BLAU, BLAU_HELL)
    for pos, name in zip(ug_sp, ["{e, s}", "{e, sr}", "{e, sr²}"]):
        _galois_box(b, *pos, 0.88, 0.54, name, "|H| = 2", ORANGE, ORANGE_HELL)
    _galois_box(b, *ug_e, 1.56, 0.56, "{e}", "|H| = 1 (normal)", BLAU, BLAU_HELL)
    _galois_box(b, *fk_q, 1.20, 0.56, "ℚ", "Grad 1", BLAU, BLAU_HELL)
    _galois_box(b, *fk_qw, 1.28, 0.56, "ℚ(ω)", "Grad 2 (Galois)", BLAU, BLAU_HELL)
    for pos, name in zip(fk_kub, ["ℚ(∛2)", "ℚ(ω∛2)", "ℚ(ω²∛2)"]):
        _galois_box(b, *pos, 0.90, 0.54, name, "Grad 3", ORANGE, ORANGE_HELL)
    _galois_box(b, *fk_l, 1.48, 0.56, "ℚ(∛2, ω)", "Grad 6 (Galois)", BLAU, BLAU_HELL)
    b.text(5.32, 3.55, "S₃/A₃ ≅ Z₂\n(+ √−3)", color=GRUEN, fontsize=8.0, fontweight="bold", ha="center", va="center",
           bbox={"facecolor": "white", "edgecolor": GRUEN, "linewidth": 0.8, "pad": 2.0}, zorder=5)
    b.text(5.32, 1.05, "A₃/{e} ≅ Z₃\n(+ ∛2)", color=GRUEN, fontsize=8.0, fontweight="bold", ha="center", va="center",
           bbox={"facecolor": "white", "edgecolor": GRUEN, "linewidth": 0.8, "pad": 2.0}, zorder=5)
    b.text(2.4, 4.94, "Untergruppen H von S₃", ha="center", va="center", fontsize=9.8, fontweight="bold", color=TINTE)
    b.text(7.5, 4.94, "Fixkörper Lᴴ zwischen ℚ und L", ha="center", va="center", fontsize=9.8, fontweight="bold", color=TINTE)
    b.text(4.55, 4.52, "umgekehrte Inklusion:  |H| · [Lᴴ : ℚ] = 6", ha="center", va="center", fontsize=8.1, color=GRAU)
    b.text(0.06, 2.15, "größer ↑\nkleiner ↓", ha="center", va="center", fontsize=7.6, color=GRAU)
    b.text(9.95, 2.15, "kleiner ↑\ngrößer ↓", ha="center", va="center", fontsize=7.6, color=GRAU)
    griffe = [Line2D([], [], marker="s", linestyle="", markerfacecolor=BLAU_HELL, markeredgecolor=BLAU, markersize=8,
                     label="Normalteiler ↔ normale (Galois-)Erweiterung"),
              Line2D([], [], marker="s", linestyle="", markerfacecolor=ORANGE_HELL, markeredgecolor=ORANGE, markersize=8,
                     label="kein Normalteiler ↔ nicht normal (nur 1 Nullstelle)"),
              Line2D([], [], color=GRUEN, linewidth=2.2, label="Wurzelturm über abelsche Faktorgruppen")]
    b.legend(handles=griffe, loc="lower center", ncol=1, fontsize=8.0, frameon=False, bbox_to_anchor=(0.5, -0.17))
    b.set_xlim(-0.25, 10.35), b.set_ylim(-0.15, 5.24), b.axis("off")
    b.set_title("Hauptsatz der Galois-Theorie: Untergruppen ↔ Zwischenkörper", fontsize=10.5, color=TINTE, loc="left")
    plt.tight_layout()
    plt.show()
