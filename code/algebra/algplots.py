"""Notebook algebra: Abbildungen (Landkarte der Strukturen, Symmetrien des Quadrats, Untergruppen, Potenzen,
Nebenklassen, Färbungen, Eigenwerte vor und nach dem Mitteln, Molekül mit Achsen und Orbitalenergien, Würfel von
Diamant, Multiplikationstafeln, Periode und Fourier-Spektrum, Stabilizer-Code).

Farben: Blau = erste Sorte (Drehungen, Normalteiler, zyklisch, X, besetzt), Orange = zweite Sorte (Spiegelungen, kein
Normalteiler, nicht zyklisch, Z, Nullteiler), Grün = Hervorhebung (Produkt 1, Schraubenachse), Grau = Hilfslinien.
"""
import itertools

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon, Rectangle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import groups
import modular
import molecules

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
    """Landkarte der Strukturen als drei Leitern: eine Verknüpfung, zwei Verknüpfungen, dazu Skalare. Jede Stufe
    verlangt eine Regel mehr (grau im Kasten). Darunter stehen die Beispiele, die die Tabellen so eingeordnet haben,
    und rechts unten der Schritt des Notebooks. Gestrichelt: was neben den Leitern steht."""
    def beispiele(tabelle, name):
        return [str(z).split(" (Stichprobe")[0].split(" (Polynome")[0] for z in tabelle.index[tabelle["also"] == name]]
    leitern = [
        ("Eine Verknüpfung", BLAU, BLAU_HELL, [
            ("Magma", "Ergebnis liegt wieder in der Menge", beispiele(eine, "Magma"), "", True),
            ("Halbgruppe", "dazu: assoziativ", beispiele(eine, "Halbgruppe"), "", True),
            ("Monoid", "dazu: neutrales Element", beispiele(eine, "Monoid"), "", True),
            ("Gruppe", "dazu: jedes Element hat ein Inverses", beispiele(eine, "Gruppe"), "Schritte 2 bis 8", True),
            ("abelsche Gruppe", "dazu: kommutativ", beispiele(eine, "abelsche Gruppe"), "Schritte 4 und 10", True)]),
        ("Zwei Verknüpfungen, + und ·", ORANGE, ORANGE_HELL, [
            ("Ring", "+ abelsche Gruppe, · assoziativ, distributiv", beispiele(zwei, "Ring"), "", True),
            ("kommutativer Ring", "dazu: · kommutativ", beispiele(zwei, "kommutativer Ring"), "Schritt 9", True),
            ("Integritätsbereich", "dazu: keine Nullteiler", beispiele(zwei, "Integritätsbereich"), "", True),
            ("Körper", "dazu: teilen durch alles außer 0", beispiele(zwei, "Körper"), "Schritte 9 bis 11", True),
            ("Verband", "kein Ring: ∪ lässt sich nicht umkehren", beispiele(zwei, "kein Ring"), "", False)]),
        ("Dazu Skalare, die Elemente strecken", GRUEN, GRUEN_HELL, [
            ("Modul", "Skalare aus einem Ring", ["Z₆ über den ganzen Zahlen"], "", True),
            ("Vektorraum", "Skalare aus einem Körper", ["Bitvektoren über GF(2)"], "Schritt 11", True),
            ("Algebra", "Vektorraum mit einem Produkt", ["Matrizen, Polynome"], "", True),
            ("Darstellung", "eine Gruppe wirkt auf einem Vektorraum", ["Symmetrien als Matrizen"], "Schritte 7 und 8", False)])]
    fig, ax = plt.subplots(figsize=(13, 6.4))
    breite, hoehe, abstand = 0.86, 0.8, 1.0
    for spalte, (titel, farbe, hell, stufen) in enumerate(leitern):
        links = spalte + (1 - breite) / 2
        ax.text(spalte + 0.5, 5.12, titel, ha="center", va="bottom", fontsize=11, color=farbe, fontweight="bold")
        for zeile, (name, regel, liste, schritt, teil_der_leiter) in enumerate(stufen):
            oben = 5.0 - zeile * abstand
            ax.add_patch(Rectangle((links, oben - hoehe), breite, hoehe, facecolor=hell if teil_der_leiter else "white",
                                   edgecolor=farbe, linewidth=1.1, linestyle="-" if teil_der_leiter else (0, (4, 3))))
            ax.text(links + 0.03, oben - 0.07, name, ha="left", va="top", fontsize=10.5, color=TINTE, fontweight="bold")
            ax.text(links + 0.03, oben - 0.29, regel, ha="left", va="top", fontsize=8.5, color=GRAU)
            ax.text(links + 0.03, oben - 0.47, "\n".join(liste[:2]) or "kein Beispiel in der Tabelle", ha="left", va="top",
                    fontsize=8.5, color=TINTE, linespacing=1.25)
            ax.text(links + breite - 0.02, oben - hoehe + 0.04, schritt, ha="right", va="bottom", fontsize=8, color=farbe,
                    fontstyle="italic")
            if zeile and teil_der_leiter:
                ax.annotate("", (spalte + 0.5, oben + 0.005), (spalte + 0.5, oben + abstand - hoehe - 0.005),
                            arrowprops={"arrowstyle": "-|>", "color": farbe, "linewidth": 1.3})
    for von, nach, text in (((0.93, 0.6), (1.07, 4.6), "zweite Verknüpfung dazu"), ((1.93, 1.6), (2.07, 3.6), "als Skalare")):
        ax.annotate("", nach, von, arrowprops={"arrowstyle": "-|>", "color": GRAU, "linewidth": 1.1, "linestyle": (0, (4, 3))})
        ax.text((von[0] + nach[0]) / 2 - 0.035, (von[1] + nach[1]) / 2, text, rotation=90, ha="center", va="center",
                fontsize=8, color=GRAU)
    ax.set_xlim(0, 3), ax.set_ylim(0.1, 5.45)
    ax.axis("off")
    ax.set_title("Die Strukturen der Algebra als Leitern: jede Stufe verlangt eine Regel mehr", fontsize=11, color=TINTE, loc="left")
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


# ----- Schritt 8 -----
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


def molecule_figure(mol, ops, niveaus):
    """Links das Molekül mit seinen Drehachsen (Farbe nach Ordnung) und einer Spiegelebene. Rechts die Energien der
    Orbitale aus der Tabelle: ein Strich je Orbital, zusammenfallende nebeneinander, besetzte blau mit zwei Elektronen."""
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
    a.set_title(f"{''.join(c.translate(molecules.TIEF) if c.isdigit() else c for c in _formel(symbole))}: Punktgruppe {mol.topgroup}, "
                f"{len(ops)} Operationen", fontsize=10.5, color=TINTE, loc="left")
    b = fig.add_subplot(raster[1])
    zeigen = niveaus[niveaus["Energie (eV)"] > -100]
    energien = zeigen["Energie (eV)"].to_numpy(dtype=float)
    spanne = (energien.max() - energien.min()) or 1.0
    unten, schrift = -np.inf, []
    for energie, vielfach, name, elektronen in zip(energien, zeigen["Entartung"], zeigen["Darstellung"], zeigen["Elektronen"]):
        farbe = BLAU if elektronen else GRAU
        for k in range(vielfach):
            mitte = (k - (vielfach - 1) / 2) * 0.62
            b.plot([mitte - 0.24, mitte + 0.24], [energie, energie], color=farbe, linewidth=2.4, solid_capstyle="butt")
            if elektronen:
                b.text(mitte, energie + 0.012 * spanne, "↑↓", ha="center", va="bottom", fontsize=9, color=farbe)
        unten = max(energie, unten + (0.055 if len(zeigen) < 12 else 0.04) * spanne)
        schrift.append((unten, energie, f"{name}, {vielfach}-fach" if vielfach > 1 else name))
    for y, energie, text in schrift:
        b.plot([1.65, 1.85], [energie, y], color=HELL, linewidth=0.8)
        b.text(1.9, y, text, va="center", fontsize=9, color=TINTE)
    b.axhline(0, color=HELL, linewidth=0.8)
    b.set_xlim(-2.2, 3.4), b.set_xticks([])
    b.set_ylim(energien.min() - 0.08 * spanne, max(energien.max(), unten) + 0.1 * spanne)
    rumpf = len(niveaus) - len(zeigen)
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


def crystal_figure(zelle, gitter):
    """Links der Würfel von Diamant mit beiden Teilgittern und den Bindungen; grün eine Schraubenachse und die vier
    Atome, die sie nacheinander aufeinander legt. Rechts der Blick von oben, an jedem Atom seine Höhe."""
    atome, teil = molecules.cube_atoms(gitter)
    schraube = molecules.screw_path(zelle, gitter)
    farben = np.array([BLAU, ORANGE])[teil]
    fig = plt.figure(figsize=(13, 5.4))
    raster = fig.add_gridspec(1, 2, width_ratios=[1.1, 1.0])
    a = fig.add_subplot(raster[0], projection="3d", computed_zorder=False)
    for start, ende in itertools.combinations(itertools.product((0, gitter), repeat=3), 2):
        if sum(u != v for u, v in zip(start, ende)) == 1:
            a.plot(*zip(start, ende), color=HELL, linewidth=1.0, zorder=1)
    for i, j in itertools.combinations(range(len(atome)), 2):
        if abs(np.linalg.norm(atome[i] - atome[j]) - gitter * np.sqrt(3) / 4) < 1e-3:
            a.plot(*zip(atome[i], atome[j]), color=GRAU, linewidth=1.6, zorder=2)
    a.scatter(*atome.T, s=170, color=farben, depthshade=False, edgecolor="white", linewidth=0.8, zorder=3)
    if schraube:
        weg, achse = schraube["Weg"], schraube["Achse"]
        a.plot([achse[0]] * 2, [achse[1]] * 2, [-0.08 * gitter, 1.08 * gitter], color=GRUEN, linewidth=1.4, linestyle=(0, (5, 3)), zorder=4)
        a.plot(*weg.T, color=GRUEN, linewidth=2.6, zorder=5)
        a.scatter(*weg.T, s=250, facecolor="none", edgecolor=GRUEN, linewidth=2.0, depthshade=False, zorder=6)
    a.set_box_aspect((1, 1, 1)), a.set_axis_off(), a.view_init(elev=14, azim=-62)
    a.set_xlim(0, gitter), a.set_ylim(0, gitter), a.set_zlim(0, gitter)
    a.legend(handles=[Line2D([], [], marker="o", linestyle="", color=BLAU, markersize=8, label="Teilgitter 1 (Atom im Ursprung)"),
                      Line2D([], [], marker="o", linestyle="", color=ORANGE, markersize=8, label="Teilgitter 2 (um ¼ der Raumdiagonale verschoben)"),
                      Line2D([], [], color=GRUEN, linewidth=2.6, label="Schraubenachse: Vierteldrehung und ¼ Kante nach oben")],
             loc="lower left", fontsize=8.5, frameon=False, bbox_to_anchor=(-0.08, -0.1))
    a.set_title(f"Diamant: Würfel mit Kante a = {gitter:.3f} Å".replace(".", ","), fontsize=10.5, color=TINTE, loc="left")
    b = fig.add_subplot(raster[1])
    bruch = {0.0: "0", 0.25: "¼", 0.5: "½", 0.75: "¾", 1.0: "1"}
    orte = {}
    for punkt, sorte in zip(atome / gitter, teil):
        orte.setdefault((round(punkt[0], 3), round(punkt[1], 3), int(sorte)), []).append(round(float(punkt[2]), 2))
    for (x, y, sorte), hoehen in orte.items():
        b.scatter([x], [y], s=620, color=[BLAU_HELL, ORANGE_HELL][sorte], edgecolor=[BLAU, ORANGE][sorte], linewidth=1.5, zorder=3)
        b.text(x, y, ", ".join(bruch[h] for h in sorted(hoehen)), ha="center", va="center", fontsize=9.5, color=TINTE, zorder=4)
    if schraube:
        weg, achse = schraube["Weg"] / gitter, schraube["Achse"] / gitter
        b.scatter([achse[0]], [achse[1]], s=110, marker="x", color=GRUEN, linewidth=2.2, zorder=5)
        for start, ende in zip(weg[:-1], weg[1:]):
            b.annotate("", ende[:2], start[:2], zorder=2,
                       arrowprops={"arrowstyle": "-|>", "color": GRUEN, "linewidth": 2.0, "shrinkA": 13, "shrinkB": 13,
                                   "connectionstyle": f"arc3,rad={0.32 * np.sign(schraube['Winkel'])}"})
    b.set_xlim(-0.13, 1.13), b.set_ylim(-0.13, 1.13), b.set_aspect("equal")
    b.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0", "¼", "½", "¾", "1"]), b.set_yticks([0, 0.25, 0.5, 0.75, 1], ["0", "¼", "½", "¾", "1"])
    _achse(b, "Blick von oben: die Zahl am Atom ist seine Höhe (in Kanten)", "x in Würfelkanten", "y in Würfelkanten")
    plt.tight_layout()
    plt.show()


# ----- Schritt 9 -----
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


# ----- Schritt 10 -----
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


# ----- Schritt 11 -----
def code_figure(code):
    """Links die Erzeuger des Codes (Zeile = Erzeuger, Spalte = Qubit; blau X, orange Z, grün Y). Rechts das Syndrom
    jedes Fehlers auf einem Qubit: ein gefülltes Feld heißt, dieser Erzeuger schlägt an."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 3.6), width_ratios=[1, 2.6])
    nummer = {"I": 0, "X": 1, "Z": 2, "Y": 3}
    farbe = np.array([[nummer[c] for c in text] for text in code.texte])
    _tafel(a, farbe, [[c if c != "I" else "·" for c in text] for text in code.texte],
           [f"g{i + 1}" for i in range(len(code.texte))], range(1, code.n + 1),
           f"{code.name}: {len(code.texte)} Erzeuger", "Qubit", "", ["#eef1f4", BLAU_HELL, ORANGE_HELL, GRUEN_HELL], schrift=9.5)
    texte, fehler = code.single_errors()
    syndrom = code.syndrome(fehler).T
    kurz = [f"{t.strip('I')}{len(t) - len(t.lstrip('I')) + 1}" for t in texte]
    art = np.array([nummer[t.strip("I")] for t in texte])
    _tafel(b, syndrom * art[None, :], [["" for _ in texte] for _ in code.texte], [f"g{i + 1}" for i in range(len(code.texte))],
           kurz, f"Syndrome der {len(texte)} Fehler auf einem Qubit: {len({tuple(s) for s in syndrom.T})} verschiedene",
           "Fehler (Art und Qubit)", "", ["#eef1f4", BLAU, ORANGE, GRUEN], schrift=8)
    plt.tight_layout()
    plt.show()
