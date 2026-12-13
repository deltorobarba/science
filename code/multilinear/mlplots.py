"""Notebook multilinear: Abbildungen (ein Produkt in fünf Algebren, Tensorprodukt und Rang, Vektor und Kovektor,
Zerlegung nach Symmetrie, Linear-, Bilinear- und Multilinearformen, Pullback, Tensoralgebra mit ihren Quotienten, Form und Grad 2, Keilprodukt als
Fläche, Determinante und Permanente, lineare Abbildungen, Differentialformen, geometrisches Produkt, Spiegel und Rotor, Raumzeit).

Farben: Blau = erste Sorte (u, Vektor, Vorzeichen +, antikommutative Algebren), Orange = zweite Sorte (v, Kovektor,
Vorzeichen −, kommutative Algebren), Grün = Hervorhebung (Ergebnis, die Form), Grau = Hilfslinien.
"""
import math

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.patches import Arc, FancyArrowPatch, FancyBboxPatch, Polygon
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import bilinear
import exterior
import forms
import geometric
import quotients
import spacetime
import tensors
from quotients import de

BLAU, ORANGE, GRUEN, TINTE, GRAU = "#257de0", "#f47230", "#00b894", "#1a2028", "#56616f"
HELL, LEER = "#d9dee4", "#eef1f4"
BLAU_HELL, ORANGE_HELL, GRUEN_HELL = "#d6e6f9", "#fde0d1", "#c9f0e6"
BLAU_DUNKEL, ORANGE_DUNKEL, GRUEN_DUNKEL = "#1558a8", "#c2410c", "#008f72"      # für Schrift auf hellem Grund
VIOLETT, VIOLETT_HELL = "#8e6bd8", "#e6defa"


def _achse(ax, titel, x="", y=""):
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
    ax.set_xlabel(x), ax.set_ylabel(y)
    ax.grid(True, color=HELL, linewidth=0.6)
    ax.set_axisbelow(True)
    for seite in ("top", "right"):
        ax.spines[seite].set_visible(False)


def _leer(ax, titel=""):
    """Achse ohne Rahmen und Skalen, für Diagramme."""
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
    ax.set_xticks([]), ax.set_yticks([])
    for seite in ax.spines.values():
        seite.set_visible(False)


def _titel(fig, text):
    fig.suptitle(text, fontsize=11, color=TINTE, x=0.01, ha="left")


def _raster(ax, nummern, texte, zeilen, spalten, titel, farben, schrift=9, x="", y="", fuss=""):
    """Tabelle als Raster: Farbe je Zelle aus nummern, Text je Zelle aus texte; fuss ist eine Zeile unter dem Raster."""
    ax.text(0.5, -0.05, fuss, transform=ax.transAxes, ha="center", va="top", fontsize=9, color=GRAU)
    n, m = np.shape(nummern)
    ax.imshow(nummern, cmap=ListedColormap(farben), vmin=-0.5, vmax=len(farben) - 0.5, aspect="equal")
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


def _zahl(c):
    return de(c, "g")


def _pfeil(ax, start, ende, farbe, breite=2.2, stil="-|>", z=5, **kw):
    ax.add_patch(FancyArrowPatch(start, ende, arrowstyle=stil, mutation_scale=14, linewidth=breite, color=farbe, zorder=z,
                                 shrinkA=0, shrinkB=0, **kw))


def _vorzeichen(werte):
    """Farbnummer je Zelle: 0 = Null, 1 = positiv, 2 = negativ."""
    werte = np.asarray(werte, float)
    return np.where(np.abs(werte) < 1e-12, 0, np.where(werte > 0, 1, 2))


# ----- Schritt 7 -----
def _glied(c, name):
    """Ein Glied wie 2a, b oder −b (die 1 fällt weg)."""
    return name if c == 1 else f"−{name}" if c == -1 else f"{_zahl(c)}{name}"


def _zwei(c):
    """Vektor als Text: 2a + b oder 2a − b."""
    return f"{_glied(c[0], 'a')} {'+' if c[1] >= 0 else '−'} {_glied(abs(c[1]), 'b')}"


def _beitraege(alg, u, v):
    """Wirkung der Relation der Algebra auf die vier Produkte u_i v_j: je Zelle Farbnummer und Text, dazu je
    Basiselement des Ergebnisses die Koeffizienten, die sich dort addieren."""
    nummern, texte, sammeln = np.zeros((2, 2), dtype=int), [["", ""], ["", ""]], {}
    for i in range(2):
        for j in range(2):
            wort, bild = alg.namen[i] + alg.namen[j], alg.e(i) * alg.e(j)
            if not bild.teile:
                nummern[i, j], texte[i][j] = 0, f"{wort} = 0"
            elif () in bild.teile:
                nummern[i, j], texte[i][j] = 3, f"{wort} = {bild}"
            elif min(bild.teile.values()) < 0:
                nummern[i, j], texte[i][j] = 2, f"{wort} = {bild}"
            else:
                nummern[i, j], texte[i][j] = 1, (str(bild) if str(bild) == wort or i <= j else f"{wort} = {bild}")
            for w, c in bild.teile.items():
                sammeln.setdefault(w, []).append(c * u[i] * v[j])
    stuecke = []
    for w in sorted(sammeln, key=lambda w: (len(w), w)):
        zahlen = sammeln[w]
        summe = _zahl(zahlen[0]) + "".join((" + " if c > 0 else " − ") + _zahl(abs(c)) for c in zahlen[1:])
        summe = f"({summe})" if len(zahlen) > 1 and w else summe
        stuecke.append(f"{summe}·{alg.wort(w)}" if w else summe)
    return nummern, texte, " + ".join(stuecke).replace("+ −", "− ")


def example_figure(u, v):
    """Ein Produkt als Bild: die vier Produkte aus u (Zeilen) und v (Spalten) in jeder der fünf
    Algebren. Die Farbe zeigt die Wirkung der Relation auf das Produkt der Basisvektoren; darunter die Summe der Koeffizienten."""
    algebren = quotients.family()
    fig, achsen = plt.subplots(1, len(algebren), figsize=(13.5, 4.2))
    for ax, alg in zip(achsen, algebren):
        nummern, texte, rechnung = _beitraege(alg, u, v)
        zeilen, spalten = [_glied(u[i], alg.namen[i]) for i in range(2)], [_glied(v[j], alg.namen[j]) for j in range(2)]
        _raster(ax, nummern, [["", ""], ["", ""]], zeilen, spalten, alg.name, [LEER, BLAU_HELL, ORANGE_HELL, GRUEN_HELL], schrift=10)
        for i in range(2):
            for j in range(2):
                ax.text(j, i - 0.12, _zahl(u[i] * v[j]), ha="center", va="center", fontsize=15, color=TINTE, fontweight="bold")
                ax.text(j, i + 0.24, texte[i][j], ha="center", va="center", fontsize=9, color=TINTE)
        produkt = alg.vektor(u) * alg.vektor(v)
        ax.text(0.5, -0.07, rechnung, transform=ax.transAxes, ha="center", va="top", fontsize=8.5, color=GRAU)
        ax.text(0.5, -0.2, f"u·v = {produkt}", transform=ax.transAxes, ha="center", va="top", fontsize=10, color=TINTE, fontweight="bold")
    fig.text(0.01, 0.015, "Farbe: Wirkung der Relation auf das Produkt der Basisvektoren.   blau: bleibt (oder wird ohne Vorzeichen vertauscht)   "
             "orange: Vorzeichen −   grau: wird 0   grün: wird eine Zahl, oder eine Zahl kommt hinzu", fontsize=9, color=GRAU, ha="left")
    _titel(fig, f"Das Produkt u·v in fünf Algebren: u = {_zwei(u)} (Zeilen) mal v = {_zwei(v)} (Spalten)")
    fig.tight_layout(rect=(0, 0.2, 1, 0.93))
    plt.show()


# ----- Kästen mit Text, für die Schritte 7 und 12 -----
def _gemischt(ax, x, y, stuecke, schrift=10.0, ha="center"):
    """Eine Textzeile aus Stücken (Text, fett, Farbe), als Ganzes an x ausgerichtet ('center' oder 'left').
    Die Achse braucht vorher feste Grenzen und eine feste Lage (danach kein tight_layout)."""
    renderer = ax.figure.canvas.get_renderer()
    zurueck = ax.transData.inverted()

    def breite(text, fett):
        probe = ax.text(0, 0, text, fontsize=schrift, fontweight="bold" if fett else "normal")
        box = probe.get_window_extent(renderer)
        probe.remove()
        return zurueck.transform((box.x1, 0))[0] - zurueck.transform((box.x0, 0))[0]

    leer = breite("a a", False) - breite("aa", False)                  # Breite eines Leerzeichens
    masse = []
    for text, fett, farbe in stuecke:
        vorn, hinten = len(text) - len(text.lstrip(" ")), len(text) - len(text.rstrip(" "))
        masse.append((text.strip(" "), fett, farbe, vorn * leer, breite(text.strip(" "), fett), hinten * leer))
    ort = x - sum(v + b + h for *_, v, b, h in masse) / 2 if ha == "center" else x
    for kern, fett, farbe, vorn, b, hinten in masse:
        ax.text(ort + vorn, y, kern, fontsize=schrift, color=farbe, fontweight="bold" if fett else "normal", ha="left", va="center", zorder=5)
        ort += vorn + b + hinten


def _feld(ax, ecke, breite, hoehe, hell, rand, linie=1.3):
    """Abgerundeter Kasten mit linker unterer Ecke, Breite und Höhe."""
    ax.add_patch(FancyBboxPatch(ecke, breite, hoehe, boxstyle="round,pad=0.02,rounding_size=0.12", facecolor=hell, edgecolor=rand,
                                linewidth=linie, zorder=2))


# ----- Schritt 1 -----
def tensor_figure(u, v):
    """Links u ⊗ v als Tabelle aller Produkte, in der Mitte eine Summe zweier Produkttensoren, rechts die Zerlegung von
    Strassen: sieben Zeilen, je ein Produkt."""
    fig = plt.figure(figsize=(13.5, 3.8))
    gs = fig.add_gridspec(1, 9, width_ratios=[1.25, 0.25, 0.8, 0.8, 0.8, 0.3, 1, 1, 1])
    u, v = np.asarray(u), np.asarray(v)
    produkt = tensors.outer(u, v)
    ax = fig.add_subplot(gs[0])
    _raster(ax, np.ones_like(produkt), [[_zahl(c) for c in zeile] for zeile in produkt], [f"u = {_zahl(c)}" for c in u],
            [f"v = {_zahl(c)}" for c in v], "u ⊗ v: jedes Produkt uᵢ·vⱼ", [LEER, BLAU_HELL], schrift=11,
            fuss="Rang 1: Zeilen sind Vielfache von v")
    teile = [(produkt + produkt.T, "u ⊗ v + v ⊗ u"), (produkt, "= u ⊗ v"), (produkt.T, "+ v ⊗ u")]
    for k, (m, name) in enumerate(teile):
        ax = fig.add_subplot(gs[2 + k])
        _raster(ax, np.full_like(m, 2 if k == 0 else 1), [[_zahl(c) for c in zeile] for zeile in m], ["", ""], ["", ""], name,
                [LEER, BLAU_HELL, GRUEN_HELL], schrift=11, fuss="Rang 2" if k == 0 else "Rang 1")
    for k, (m, name) in enumerate([(tensors.STRASSEN_A, "A: Einträge von a"), (tensors.STRASSEN_B, "B: Einträge von b"),
                                   (tensors.STRASSEN_C, "C: Beitrag zu c")]):
        ax = fig.add_subplot(gs[6 + k])
        texte = [["+" if c > 0 else "−" if c < 0 else "" for c in zeile] for zeile in m]
        _raster(ax, _vorzeichen(m), texte, [f"M{str(r + 1).translate(quotients.TIEF)}" for r in range(7)] if k == 0 else [""] * 7,
                tensors.EINTRAEGE, name, [LEER, BLAU_HELL, ORANGE_HELL], schrift=9,
                fuss=["Mₖ = (Zeile · a)", "· (Zeile · b)", "c = Spalte · M"][k])
    _titel(fig, "Tensorprodukt und Rang: ein Produkt, eine Summe von zweien, und das 2×2-Matrixprodukt als Summe von sieben (Strassen)")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    plt.show()


# ----- Schritt 2 -----
def _linien(ax, alpha, werte, grenzen, farbe=ORANGE):
    """Höhenlinien des Kovektors alpha: alle Punkte x mit alpha(x) = c."""
    xs = np.array(grenzen[:2])
    for c in werte:
        if abs(alpha[1]) > 1e-12:
            ax.plot(xs, (c - alpha[0] * xs) / alpha[1], color=farbe, linewidth=1.1, alpha=0.9, zorder=2)
        else:
            ax.axvline(c / alpha[0], color=farbe, linewidth=1.1, zorder=2)


def dual_figure(v, alpha, a, h, b, start, rate=0.1):
    """Links ein Vektor (Pfeil) und ein Kovektor (Schar von Linien): α(v) ist die Zahl der Linien, die der Pfeil kreuzt. In der Mitte
    dieselben Objekte mit dem Gitter der neuen Basis. Rechts ein Schritt Gradientenabstieg in zwei Koordinaten."""
    v, alpha, a = np.asarray(v, float), np.asarray(alpha, float), np.asarray(a, float)
    fig, achsen = plt.subplots(1, 3, figsize=(13.5, 4.5))
    grenzen = (-0.6, 3.4, -0.6, 2.6)
    wert = alpha @ v
    for k, ax in enumerate(achsen[:2]):
        basis = np.eye(2) if k == 0 else a
        for m in range(-6, 8):                     # Gitter der Basis: Vielfache der Basisvektoren
            for richtung, andere in ((basis[:, 0], basis[:, 1]), (basis[:, 1], basis[:, 0])):
                p = m * andere
                ax.plot([p[0] - 9 * richtung[0], p[0] + 9 * richtung[0]], [p[1] - 9 * richtung[1], p[1] + 9 * richtung[1]],
                        color="#c4ccd6", linewidth=0.9, zorder=1)
        _linien(ax, alpha, np.arange(-3, 9), grenzen)
        _linien(ax, alpha, [0, wert], grenzen, farbe="#c2410c")
        quer = 1.3 * np.array([-alpha[1], alpha[0]]) / np.linalg.norm(alpha)
        for c in range(1, int(wert) + 1):          # Beschriftung der Linien α = c, seitlich vom Pfeil
            ort = c * alpha / (alpha @ alpha) + quer
            if grenzen[0] + 0.3 < ort[0] < grenzen[1] - 0.3 and grenzen[2] + 0.1 < ort[1] < grenzen[3] - 0.1:
                ax.text(*ort, f"α = {c}", color="#c2410c", fontsize=8.5, ha="center", va="center", zorder=7,
                        bbox=dict(facecolor="white", edgecolor="none", pad=1.2))
        _pfeil(ax, (0, 0), tuple(v), BLAU, 2.6)
        for i in range(2):
            _pfeil(ax, (0, 0), tuple(basis[:, i]), TINTE, 1.6, z=4)
            ax.text(*(basis[:, i] + np.array([-0.3, 0.1] if i else [-0.1, 0.12])), ("e" if k == 0 else "e′") + str(i + 1).translate(quotients.TIEF),
                    color=TINTE, fontsize=10.5)
        ax.text(v[0] + 0.08, v[1] + 0.08, "v", color=BLAU, fontsize=12, fontweight="bold")
        v_k, alpha_k = np.linalg.solve(basis, v), basis.T @ alpha
        ax.set_xlim(grenzen[:2]), ax.set_ylim(grenzen[2:]), ax.set_aspect("equal")
        _achse(ax, ("alte Basis" if k == 0 else "neue Basis") + f": v = ({_zahl(v_k[0])}, {_zahl(v_k[1])}), α = ({_zahl(alpha_k[0])}, {_zahl(alpha_k[1])})")
        ax.grid(False)
        ax.set_xlabel(f"α(v) = {_zahl(alpha_k[0])}·{_zahl(v_k[0])} + {_zahl(alpha_k[1])}·{_zahl(v_k[1])} = {_zahl(alpha_k @ v_k)}: "
                      f"v kreuzt {_zahl(wert)} Linien", fontsize=9, color=GRAU)
    ax = achsen[2]
    h, b, start = np.asarray(h, float), np.asarray(b, float), np.asarray(start, float)
    x, y = np.meshgrid(np.linspace(-2.6, 2.9, 200), np.linspace(-0.9, 2.9, 200))
    f = 0.5 * (h[0, 0] * x * x + 2 * h[0, 1] * x * y + h[1, 1] * y * y) - b[0] * x - b[1] * y
    ax.contour(x, y, f, levels=12, colors=HELL, linewidths=0.8)
    minimum = np.linalg.solve(h, b)
    eins = np.eye(2)
    ziele = [(tensors.descent(h, b, start, eins, rate), BLAU, "Schritt in x"),
             (tensors.descent(h, b, start, a, rate), ORANGE, "derselbe Schritt, in y gerechnet"),
             (tensors.descent(h, b, start, a, rate, True), GRUEN, "mit Metrik: in x und y gleich")]
    ax.plot([start[0], minimum[0]], [start[1], minimum[1]], color=GRUEN, linewidth=1, linestyle=":", zorder=3)
    for ziel, farbe, name in ziele:
        _pfeil(ax, tuple(start), tuple(ziel), farbe, 2.4)
        ax.plot([], [], color=farbe, linewidth=2.4, label=name)
    ax.plot(*start, "o", color=TINTE, markersize=6, zorder=6), ax.plot(*minimum, "*", color=TINTE, markersize=11, zorder=6)
    ax.text(minimum[0] + 0.1, minimum[1] - 0.3, "Minimum", fontsize=9, color=TINTE)
    ax.set_xlim(-2.6, 2.9), ax.set_ylim(-0.9, 2.9), ax.set_aspect("equal")
    _achse(ax, "Der Gradient ist ein Kovektor", "x₁", "x₂")
    ax.legend(fontsize=8.5, loc="lower left", frameon=False)
    _titel(fig, "Vektor und Kovektor: Die Objekte bleiben, die Komponenten ändern sich gegenläufig, α(v) bleibt")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()


# ----- Schritt 3 -----
def symmetry_figure(u, v, groessen):
    """Links u ⊗ v als Summe aus symmetrischem und antisymmetrischem Teil; rechts die Teile von V ⊗ V ⊗ V je Dimension."""
    fig = plt.figure(figsize=(13.5, 4.2))
    gs = fig.add_gridspec(1, 5, width_ratios=[1, 1, 1, 0.15, 1.9])
    t = tensors.outer(u, v).astype(float)
    s, a = tensors.split(t)
    for k, (m, name, farbe) in enumerate([(t, "u ⊗ v", 0), (s, "= symmetrisch", 1), (a, "+ antisymmetrisch", 2)]):
        ax = fig.add_subplot(gs[k])
        nummern = np.zeros_like(m) if farbe == 0 else np.where(np.abs(m) < 1e-12, 0, farbe)
        _raster(ax, nummern, [[_zahl(c) for c in zeile] for zeile in m], [""] * len(m), [""] * len(m), name,
                [LEER, BLAU_HELL, ORANGE_HELL], schrift=10.5, fuss=["9 Zahlen", "6 unabhängige Zahlen", "3 unabhängige: das Kreuzprodukt"][k])
    ax = fig.add_subplot(gs[4])
    sym = np.array([math.comb(n + 2, 3) for n in groessen])
    alt = np.array([math.comb(n, 3) for n in groessen])
    gemischt = np.array([n ** 3 for n in groessen]) - sym - alt
    gesamt = sym + alt + gemischt
    unten = np.zeros(len(groessen))
    for werte, farbe, name in [(sym, BLAU, "symmetrisch"), (gemischt, VIOLETT, "gemischt"), (alt, ORANGE, "antisymmetrisch")]:
        ax.bar(range(len(groessen)), werte / gesamt, bottom=unten, color=farbe, width=0.62, label=name)
        for i, (w, g) in enumerate(zip(werte, gesamt)):
            if w / g > 0.045:
                ax.text(i, unten[i] + w / g / 2, str(w), ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
        unten = unten + werte / gesamt
    ax.set_xticks(range(len(groessen)), [f"n = {n}\n{n ** 3}" for n in groessen])
    _achse(ax, "V ⊗ V ⊗ V: Anteile an den n³ Dimensionen", "", "Anteil")
    ax.set_ylim(0, 1), ax.legend(fontsize=8.5, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.16))
    _titel(fig, "Zerlegung nach Symmetrie: Bei zwei Faktoren gibt es zwei Teile, ab drei Faktoren einen dritten")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    plt.show()


# ----- Schritt 7: die Tensoralgebra und ihre Quotienten -----
def family_tree_figure(u, v):
    """Oben die Tensoralgebra, darunter ihre vier Quotienten als Quadrant. Spalten: Vorzeichen beim Vertauschen zweier
    Faktoren (blau antikommutativ, orange kommutativ). Zeilen: ohne Form und mit Form; grün ist der Term, den die Form
    zur Relation hinzufügt. In jedem Feld Relation, Anwendung, Zustände oder Operatoren und das Produkt u·v des
    Beispiels. Unten rechts die einhüllende Algebra, deren Sonderfälle die zwei kommutativen Felder sind."""
    familie = quotients.family()
    produkt = {kurz: str(alg.vektor(u) * alg.vektor(v)) for kurz, alg in zip(["T", "Λ", "S", "Cl", "W"], familie)}
    fakten = quotients.enveloping_facts()
    spin_1, spin_halb = (fakten[f"C in der Darstellung {name}"].split(" ·")[0] for name in ("Spin 1 (Drehmatrizen)", "Spin 1/2"))
    spalten = [
        dict(x=2.75, rand=BLAU, hell=BLAU_HELL, dunkel=BLAU_DUNKEL, art="antikommutativ", tausch="eᵢeⱼ = −eⱼeᵢ + Bᵢⱼ", form="symmetrisch",
             ein="+ Q", aus="Q = 0",
             zellen=[("Äußere Algebra", "Λ(V)", "v ⊗ v = ", "0", "Differentialformen", ", Flächen, Determinanten", "Zustände von Fermionen",
                      "u ∧ v = −v ∧ u", "Dimension 2ⁿ", "Λ"),
                     ("Clifford-Algebra", "Cl(V, Q)", "v ⊗ v = ", "Q(v)", "Spiegelungen, Rotoren", "", "Operatoren von Fermionen",
                      "γᵢγⱼ + γⱼγᵢ = 2δᵢⱼ    (Q: Metrik)", "Dimension 2ⁿ", "Cl")]),
        dict(x=8.35, rand=ORANGE, hell=ORANGE_HELL, dunkel=ORANGE_DUNKEL, art="kommutativ", tausch="eᵢeⱼ = +eⱼeᵢ + Bᵢⱼ", form="antisymmetrisch",
             ein="+ ω", aus="ω = 0",
             zellen=[("Symmetrische Algebra", "S(V)", "u ⊗ v − v ⊗ u = ", "0", "Polynome", ", klassische Observablen", "Zustände von Bosonen",
                      "u·v = v·u", "Dimension unendlich;  gleich U(g) mit Klammer 0", "S"),
                     ("Weyl-Algebra", "W(V, ω)", "u ⊗ v − v ⊗ u = ", "ω(u, v)", "Ort und Impuls", ", x und d/dx", "Operatoren von Bosonen",
                      r"$[\hat{q}, \hat{p}] = i\hbar$    (ω: symplektische Form)", "Dimension unendlich;  gleich U(Heisenberg-Algebra) mit z = 1", "W")]),
    ]
    zeilen = [(5.35, "ohne Form", "B = 0", "klassisch", "Jedes Produkt hat\ngenau einen Grad.", TINTE),
              (1.95, "mit Form", "B ≠ 0", "quantisiert", "Ein Produkt enthält\nauch niedrigere Grade.", GRUEN_DUNKEL)]
    breite, hoehe, rand = 5.0, 2.7, 0.18
    fig, ax = plt.subplots(figsize=(13.5, 10.4))
    fig.subplots_adjust(left=0.005, right=0.995, top=0.955, bottom=0.005)
    ax.set_xlim(0, 14), ax.set_ylim(0, 10.8)
    _leer(ax)
    _feld(ax, (0.2, 9.5), 13.33, 1.15, LEER, GRAU)
    ax.text(6.87, 10.32, "Tensoralgebra  T(V) = ℝ ⊕ V ⊕ (V ⊗ V) ⊕ (V ⊗ V ⊗ V) ⊕ …", ha="center", va="center", fontsize=13.5, fontweight="bold",
            color=TINTE, zorder=5)
    ax.text(6.87, 9.85, f"alle Produkte von Vektoren, keine Relation, nᵏ Basiselemente vom Grad k      im Beispiel:  u ⊗ v = {produkt['T']}",
            ha="center", va="center", fontsize=10.5, color=TINTE, zorder=5)
    ax.text(0.2, 9.14, "Quotient: die Relation\nder Spalte einführen", fontsize=9.5, color=GRAU, va="center")
    for y0, fett, form, art, satz, farbe in zeilen:
        oben = y0 + hoehe
        ax.text(0.2, oben - 0.55, fett, fontsize=13.5, fontweight="bold", color=farbe, va="center")
        _gemischt(ax, 0.2, oben - 1.05, [(form + "  (", False, TINTE), (art, True, farbe), (")", False, TINTE)], schrift=11.5, ha="left")
        ax.text(0.2, oben - 1.65, satz, fontsize=10, color=GRAU, va="center")
    for s in spalten:
        x0, mitte = s["x"], s["x"] + breite / 2
        ax.add_patch(FancyBboxPatch((x0 - rand, zeilen[1][0] - rand), breite + 2 * rand, 8.98 - zeilen[1][0] + rand,
                                    boxstyle="round,pad=0.02,rounding_size=0.15", facecolor="none", edgecolor=s["rand"], linewidth=1.0,
                                    linestyle=(0, (4, 3)), zorder=1))
        _pfeil(ax, (mitte, 9.46), (mitte, 9.02), GRAU, 1.8, z=2)
        ax.text(mitte, 8.72, s["art"], ha="center", va="center", fontsize=14, fontweight="bold", color=s["dunkel"])
        _gemischt(ax, mitte, 8.3, [(s["tausch"] + "      Form B ", False, TINTE), (s["form"], True, s["dunkel"])], schrift=11.5)
        for (y0, *_), (name, symbol, links, rechts, haupt, neben, rolle, formel, groesse, kurz) in zip(zeilen, s["zellen"]):
            mit_form, oben = rechts != "0", y0 + hoehe
            _feld(ax, (x0, y0), breite, hoehe, s["hell"], s["rand"], 2.4 if mit_form else 1.3)
            _gemischt(ax, mitte, oben - 0.33, [(name, True, s["dunkel"]), ("   " + symbol, True, TINTE)], schrift=13.5)
            _gemischt(ax, mitte, oben - 0.76, [("Relation:  " + links, False, TINTE), (rechts, True, GRUEN_DUNKEL if mit_form else TINTE)], schrift=11.5)
            ax.text(mitte, oben - 1.16, rolle, ha="center", va="center", fontsize=11.5, fontweight="bold", color=s["dunkel"], zorder=5)
            ax.text(mitte, oben - 1.53, haupt + neben, ha="center", va="center", fontsize=11, color=TINTE, zorder=5)
            ax.text(mitte, oben - 1.88, formel, ha="center", va="center", fontsize=10, color=TINTE, zorder=5)
            ax.text(mitte, oben - 2.2, groesse, ha="center", va="center", fontsize=9.5, color=TINTE, zorder=5)
            ax.text(mitte, oben - 2.5, f"im Beispiel:  u·v = {produkt[kurz]}", ha="center", va="center", fontsize=10, color=GRAU, zorder=5)
        von, bis = zeilen[0][0] - 0.06, zeilen[1][0] + hoehe + 0.06
        _pfeil(ax, (mitte - 0.3, von), (mitte - 0.3, bis), GRUEN_DUNKEL, 2.2)
        _pfeil(ax, (mitte + 0.3, bis), (mitte + 0.3, von), GRAU, 1.3, linestyle="--")
        ax.text(mitte - 0.5, (von + bis) / 2, f"{s['ein']}  Form einschalten", ha="right", va="center", fontsize=10.5, color=GRUEN_DUNKEL, fontweight="bold")
        ax.text(mitte + 0.5, (von + bis) / 2, f"{s['aus']}  (gr)", ha="left", va="center", fontsize=10, color=GRAU)
    x0, mitte = spalten[1]["x"], spalten[1]["x"] + breite / 2
    _feld(ax, (x0, 0.12), breite, 1.25, GRUEN_HELL, GRUEN)
    _pfeil(ax, (mitte, 1.41), (mitte, zeilen[1][0] - 0.05), GRUEN, 1.4, z=4, linestyle="--")
    _gemischt(ax, mitte, 1.13, [("Einhüllende Algebra", True, GRUEN_DUNKEL), ("   U(g)", True, TINTE), ("      u ⊗ v − v ⊗ u = ", False, TINTE),
                                ("[u, v]", True, GRUEN_DUNKEL)], schrift=11)
    ax.text(mitte, 0.75, "Casimir-Elemente, Darstellungen der Lie-Algebra g", ha="center", va="center", fontsize=10, color=TINTE, zorder=5)
    ax.text(mitte, 0.38, f"so(3):  C = x² + y² + z² ist {spin_1} für Spin 1 und {spin_halb} für Spin 1/2", ha="center", va="center", fontsize=10,
            color=GRAU, zorder=5)
    for y, text in ((1.13, "grün: der Term, den die Form zur Relation hinzufügt; dicker Rand: mit Form"),
                    (0.75, "gestrichelt (gr): von jedem Produkt nur der Teil vom höchsten Grad"),
                    (0.38, "U(g): rechts steht ein Vektor statt einer Zahl; enthält S(V) und W(V, ω) als Sonderfälle")):
        ax.text(0.2, y, text, fontsize=9.5, color=GRAU, va="center")
    _titel(fig, "Die Tensoralgebra und ihre vier Quotienten: Vorzeichen beim Vertauschen (Spalten) und Form B (Zeilen)")
    plt.show()


# ----- Schritt 12 -----
def overview_figure(moden=2):
    """Von der Form zum Grad 2, je Zeile von links nach rechts: Algebra ohne Form, Form einschalten (durchgezogen) und
    zurück (gestrichelt, gr), der Teil vom Grad 2, seine Lie-Algebra und Gruppe, die Anwendung im Quantencomputer.
    Grün = symmetrisch, Violett = antisymmetrisch: In jeder Zeile haben Form und Grad 2 entgegengesetzte Symmetrie."""
    m = 2 * moden
    so = len(quotients.quadratics(quotients.clifford([1] * m)))
    sp = len(quotients.quadratics(quotients.weyl(np.kron(np.eye(moden, dtype=int), [[0, 1], [-1, 0]]))))
    spalten = [1.1, 4.4, 7.3, 10.1, 12.9]
    koepfe = ["ohne Form (klassisch)", "mit Form (quantisiert)", "Teil vom Grad 2", "Lie-Algebra → Gruppe", "Quantencomputer"]
    zeilen = [
        dict(y=3.55, hell=BLAU_HELL, rand=BLAU, form="+ Form Q", art="symmetrisch", form_farbe=GRUEN_DUNKEL, zurück="gr: Q → 0", satz="(Chevalley)",
             grad_hell=VIOLETT_HELL, grad_rand=VIOLETT,
             kästen=[("Λ(V)", ["v·v = 0", "Differentialformen"]), ("Cl(V, Q)", ["v·v = Q(v)", "Fermionen, CAR"]),
                     ("Λ²V", ["antisymmetrisch", "¼[eᵢ, eⱼ]"]), (f"so({m}) → Spin({m})", ["Drehungen", f"{so} Erzeuger"]),
                     ("freie Fermionen", ["Matchgates", "nicht mehr frei ab Grad 4"])]),
        dict(y=1.2, hell=ORANGE_HELL, rand=ORANGE, form="+ Form ω", art="antisymmetrisch", form_farbe=VIOLETT, zurück="gr: ħ → 0", satz="(PBW)",
             grad_hell=GRUEN_HELL, grad_rand=GRUEN,
             kästen=[("S(V)", ["u·v − v·u = 0", "klassische Observablen"]), ("W(V, ω)", ["u·v − v·u = ω(u, v)", "Bosonen, CCR"]),
                     ("Sym²V", ["symmetrisch", "½{rᵢ, rⱼ}"]), (f"sp({m}) → Mp({m})", ["Scherungen, Stauchungen", f"{sp} Erzeuger"]),
                     ("Gaußsche Optik", ["Clifford-Gatter", "Magic ab Grad 3"])]),
    ]
    fig, ax = plt.subplots(figsize=(13.5, 5.2))
    breite, hoehe = 2.0, 1.2
    for x, kopf in zip(spalten, koepfe):
        ax.text(x, 4.75, kopf, ha="center", fontsize=10, color=GRAU, fontweight="bold")
    for z in zeilen:
        y = z["y"]
        for k, (x, (titel, texte)) in enumerate(zip(spalten, z["kästen"])):
            hell, rand = (z["grad_hell"], z["grad_rand"]) if k == 2 else (z["hell"], z["rand"])
            _kasten(ax, (x, y), titel, texte, hell, rand, breite=breite, hoehe=hoehe)
        links, rechts = spalten[0] + breite / 2 + 0.08, spalten[1] - breite / 2 - 0.08
        _pfeil(ax, (links, y + 0.2), (rechts, y + 0.2), z["form_farbe"], 1.8, z=2)
        _pfeil(ax, (rechts, y - 0.25), (links, y - 0.25), GRAU, 1.2, z=2, linestyle="--")
        mitte = (links + rechts) / 2
        ax.text(mitte, y + 0.66, z["form"], ha="center", fontsize=9.5, color=z["form_farbe"], fontweight="bold")
        ax.text(mitte, y + 0.37, z["art"], ha="center", fontsize=9, color=z["form_farbe"])
        ax.text(mitte, y - 0.55, z["zurück"], ha="center", fontsize=9, color=GRAU)
        ax.text(mitte, y - 0.82, z["satz"], ha="center", fontsize=9, color=GRAU)
        for a, b in zip(spalten[1:-1], spalten[2:]):
            _pfeil(ax, (a + breite / 2 + 0.08, y), (b - breite / 2 - 0.08, y), GRAU, 1.3, z=2)
    ax.text(0.1, 0.05, "grün: symmetrisch", fontsize=9.5, color=GRUEN_DUNKEL, fontweight="bold")
    ax.text(2.25, 0.05, "violett: antisymmetrisch", fontsize=9.5, color=VIOLETT, fontweight="bold")
    ax.text(5.15, 0.05, "In jeder Zeile haben die Form und der Teil vom Grad 2 entgegengesetzte Symmetrie.", fontsize=9.5, color=TINTE)
    ax.set_xlim(0, 14.0), ax.set_ylim(-0.1, 5.1)
    _leer(ax)
    _titel(fig, f"Form und Grad 2 für {moden} Moden: Eine symmetrische Form gibt einen antisymmetrischen Grad 2 (so), eine antisymmetrische einen symmetrischen (sp)")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    plt.show()


# ----- Schritt 8 -----
def _flaeche(ax, ecken, farbe, alpha=0.55, rand=None):
    ax.add_collection3d(Poly3DCollection([ecken], facecolor=farbe, edgecolor=rand or farbe, alpha=alpha, linewidth=1.2))


def _raum(ax, grenze, titel):
    ax.set_xlim(0, grenze), ax.set_ylim(0, grenze), ax.set_zlim(0, grenze)
    ax.set_xlabel("e₁", labelpad=-8), ax.set_ylabel("e₂", labelpad=-8), ax.set_zlabel("e₃", labelpad=-8)
    ax.set_xticks(range(int(grenze) + 1)), ax.set_yticks(range(int(grenze) + 1)), ax.set_zticks(range(int(grenze) + 1))
    ax.tick_params(labelsize=7, pad=-3)
    ax.set_box_aspect((1, 1, 1), zoom=1.05)
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
    ax.view_init(elev=22, azim=-58)


def wedge_figure(u, v, w):
    """Links die Fläche u ∧ v im Raum mit ihren drei Projektionen auf die Koordinatenebenen: Deren Flächen sind die
    Komponenten. In der Mitte dieselbe Fläche in anderen Formen. Rechts das Volumen u ∧ v ∧ w."""
    u, v, w = (np.asarray(x, float) for x in (u, v, w))
    fig = plt.figure(figsize=(13.5, 4.8))
    ax = fig.add_subplot(1, 3, 1, projection="3d")
    null = np.zeros(3)
    grenze = 4
    versatz = np.array([0.5, 0.3, 1.2])            # die Fläche ist verschoben, damit die Projektionen nicht verdeckt sind
    ecken = [versatz + p for p in (null, u, u + v, v)]
    komponenten = exterior.components(exterior.wedge(u, v), 2)          # e₁e₂, e₁e₃, e₂e₃
    for achse, ebene, farbe, wert, name in [(2, 0.0, ORANGE_HELL, komponenten[0], "e₁e₂"), (1, grenze, GRUEN_HELL, komponenten[1], "e₁e₃"),
                                            (0, 0.0, "#e6dcf7", komponenten[2], "e₂e₃")]:
        schatten = [np.where(np.arange(3) == achse, ebene, p) for p in ecken]
        _flaeche(ax, schatten, farbe, 0.95, GRAU)
        for p, s in zip(ecken, schatten):
            ax.plot(*zip(p, s), color="#c4ccd6", linewidth=0.7, linestyle=":")
        mitte = np.mean(schatten, axis=0)
        ax.text(*mitte, f"{name}: {_zahl(wert)}", fontsize=9.5, color=TINTE, ha="center", va="center", zorder=10, fontweight="bold")
    _flaeche(ax, ecken, BLAU, 0.65)
    for vektor, name in ((u, "u"), (v, "v")):
        ax.quiver(*versatz, *vektor, color=TINTE, linewidth=2, arrow_length_ratio=0.12)
        ax.text(*(versatz + vektor * 1.08 + np.array([0, 0, 0.12])), name, fontsize=11, color=TINTE, fontweight="bold")
    _raum(ax, grenze, "u ∧ v und seine drei Projektionen")
    ax = fig.add_subplot(1, 3, 2)
    flaeche = np.linalg.norm(komponenten)
    e1 = u / np.linalg.norm(u)
    e2 = v - (v @ e1) * e1
    e2 = e2 / np.linalg.norm(e2)
    eben = lambda p: np.array([p @ e1, p @ e2])
    formen = [([null, u, u + v, v], "u, v", (0.0, 3.2)), ([null, u + v, u + 2 * v, v], "u + v, v", (5.0, 3.2)),
              ([null, 2 * u, 2 * u + v / 2, v / 2], "2u, v/2", (0.0, 0.0))]
    radius = math.sqrt(flaeche / math.pi)
    winkel = np.linspace(0, 2 * np.pi, 100)
    kreis = np.array([8.3 + radius * np.cos(winkel), 0.75 + radius * np.sin(winkel)]).T
    for punkte, name, ort in formen + [(None, "Kreis", None)]:
        p2 = kreis if punkte is None else np.array([eben(p) for p in punkte]) + np.array(ort)
        ax.add_patch(Polygon(p2, closed=True, facecolor=BLAU_HELL, edgecolor=BLAU, linewidth=1.6))
        ax.text(p2[:, 0].mean(), p2[:, 1].min() - 0.5, name, ha="center", fontsize=10, color=TINTE)
        mitte = p2.mean(axis=0)
        ax.add_patch(Arc(mitte, 0.6, 0.6, theta1=20, theta2=320, color=BLAU, linewidth=1.3))
        ax.plot(mitte[0] + 0.3 * math.cos(math.radians(320)), mitte[1] + 0.3 * math.sin(math.radians(320)), marker=(3, 0, 50), color=BLAU, markersize=6)
    ax.set_xlim(-0.6, 11.6), ax.set_ylim(-1.1, 7.0), ax.set_aspect("equal")
    _leer(ax, f"Derselbe Bivektor: Ebene, Fläche {de(flaeche, '.2f')}, Drehsinn")
    ax = fig.add_subplot(1, 3, 3, projection="3d")
    p = [null, u, v, w, u + v, u + w, v + w, u + v + w]
    seiten = [[0, 1, 4, 2], [0, 1, 5, 3], [0, 2, 6, 3], [7, 4, 1, 5], [7, 4, 2, 6], [7, 5, 3, 6]]
    ax.add_collection3d(Poly3DCollection([[p[i] for i in seite] for seite in seiten], facecolor=BLAU, edgecolor=TINTE, alpha=0.22, linewidth=1))
    for vektor, name in ((u, "u"), (v, "v"), (w, "w")):
        ax.quiver(0, 0, 0, *vektor, color=TINTE, linewidth=2, arrow_length_ratio=0.12)
        ax.text(*(vektor * 1.1), name, fontsize=11, color=TINTE, fontweight="bold")
    _raum(ax, 4, f"u ∧ v ∧ w: Volumen {_zahl(np.linalg.det(np.array([u, v, w]).T))} = Determinante")
    _titel(fig, "Keilprodukt: Flächen und Volumen mit Orientierung")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()


# ----- Schritt 6 -----
def maps_figure(u, v):
    """Links eine Fläche mit ihrer Normalen, in der Mitte nach einer Scherung: A bildet die Fläche richtig ab, die
    Normale nicht. Rechts, welches Produkt mit welcher Abbildung verträglich ist."""
    fig = plt.figure(figsize=(13.5, 4.4))
    gs = fig.add_gridspec(1, 3, width_ratios=[0.95, 1.35, 1.15])
    a = np.array([[1.0, 1.0], [0.0, 1.0]])
    kante, hoehe = np.array([2.0, 0.0]), np.array([0.6, 1.6])
    ecken = np.array([[0, 0], kante, kante + hoehe, hoehe])
    seite = (kante + hoehe) - kante                      # die rechte Kante, an der die Normale sitzt
    normale = np.array([seite[1], -seite[0]]) / np.linalg.norm(seite)
    fuss = kante + seite / 2
    for k in range(2):
        ax = fig.add_subplot(gs[k])
        m = np.eye(2) if k == 0 else a
        ax.add_patch(Polygon(ecken @ m.T, closed=True, facecolor=BLAU_HELL, edgecolor=BLAU, linewidth=1.8))
        f = m @ fuss
        ax.plot(*np.array([m @ kante, m @ (kante + hoehe)]).T, color=TINTE, linewidth=2.6)
        if k == 0:
            _pfeil(ax, tuple(f), tuple(f + normale), GRUEN, 2.6)
            ax.text(*(f + normale + np.array([0.06, 0.06])), "n", color=GRUEN, fontsize=12, fontweight="bold")
        else:
            falsch = a @ normale
            richtig = np.linalg.inv(a).T @ normale
            _pfeil(ax, tuple(f), tuple(f + falsch), ORANGE, 2.6)
            _pfeil(ax, tuple(f), tuple(f + richtig), GRUEN, 2.6)
            ax.text(*(f + falsch + np.array([0.05, -0.28])), "A·n", color=ORANGE, fontsize=11, fontweight="bold")
            ax.text(*(f + richtig + np.array([0.08, 0.0])), "A⁻ᵀ·n", color=GRUEN, fontsize=11, fontweight="bold")
            kante_neu = a @ seite
            winkel = math.degrees(math.acos(falsch @ kante_neu / (np.linalg.norm(falsch) * np.linalg.norm(kante_neu))))
        ax.set_xlim(-0.4, 3.9 if k == 0 else 5.7), ax.set_ylim(-1.7, 2.5), ax.set_aspect("equal")
        _achse(ax, "Fläche mit Normale n" if k == 0 else "nach der Scherung x → x + y")
        if k == 1:
            ax.set_xlabel(f"A·n steht im Winkel {de(winkel, '.0f')}° zur Kante, A⁻ᵀ·n im Winkel 90°", fontsize=9, color=GRAU)
    ax = fig.add_subplot(gs[2])
    tafel = exterior.equivariance_frame(u, v)
    wahr = (tafel == "0").to_numpy()
    texte = [["ja" if ok else "nein" for ok in zeile] for zeile in wahr]
    _raster(ax, np.where(wahr, 1, 2), texte, list(tafel.index), ["Keil-\nprodukt", "Skalar-\nprodukt", "Kreuz-\nprodukt", "geometr.\nProdukt"],
            "Ist das Produkt mit der Abbildung verträglich?", [LEER, GRUEN_HELL, ORANGE_HELL], schrift=9.5)
    _titel(fig, "Lineare Abbildungen: Das Keilprodukt ist mit jeder Abbildung verträglich, Produkte mit Metrik nur mit Drehungen und Spiegelungen")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    plt.show()


# ----- Schritt 5 -----
def forms_figure(u, v, halbachsen, richtung=(1.0, 0.5), punkte=((0.0, 0.3), (2.0, 0.3))):
    """Links eine 1-Form: die Höhenlinien von f und derselbe Vektor w an zwei Punkten; df(w) ist die Ableitung von f
    in Richtung w und hängt vom Punkt ab. In der Mitte eine 2-Form: dx∧dy gibt die orientierte Fläche des
    Parallelogramms aus u und v in Gitterzellen. Rechts der Satz von Stokes für α = −y dx + x dy auf einer Ellipse."""
    import sympy as sp
    fig, achsen = plt.subplots(1, 3, figsize=(13.5, 5.0))
    ax = achsen[0]
    hoehe = sp.lambdify((forms.X, forms.Y), forms.HOEHE, "numpy")
    df = forms.d({(): forms.HOEHE}, forms.EBENE)
    seite = 1.15                                   # Breite durch Höhe, für alle drei Felder gleich
    x, y = np.meshgrid(np.linspace(-0.8, 3.4, 200), np.linspace(-0.65, -0.65 + 4.2 / seite, 200))
    ax.contour(x, y, hoehe(x, y), levels=np.arange(-2, 12, 0.5), colors=ORANGE, linewidths=1.0, linestyles="solid")
    w = np.asarray(richtung, float)
    werte = []
    for punkt in punkte:
        wert = float(forms.value(df, [w], {forms.X: punkt[0], forms.Y: punkt[1]}))
        werte.append(wert)
        _pfeil(ax, punkt, tuple(np.add(punkt, w)), BLAU, 2.6)
        ax.plot(*punkt, "o", color=TINTE, markersize=5, zorder=6)
        ax.text(punkt[0] + w[0] / 2, punkt[1] + w[1] + 0.22, f"df(w) = {de(wert, 'g')}", color=BLAU_DUNKEL, fontsize=10.5, fontweight="bold",
                ha="center", bbox=dict(facecolor="white", edgecolor="none", pad=1.5), zorder=7)
    ax.set_xlim(-0.8, 3.4), ax.set_ylim(-0.65, -0.65 + 4.2 / seite), ax.set_aspect("equal")
    _achse(ax, f"1-Form df = {forms.text(df, forms.EBENE)}: Höhenlinien von f = {forms.HOEHE_TEXT}",
           f"x\nderselbe Vektor w = ({de(w[0], 'g')}, {de(w[1], 'g')}) an zwei Punkten:\ndichtere Linien, größerer Wert df(w)", "y")
    ax.grid(False)
    ax = achsen[1]
    u, v = np.asarray(u, float), np.asarray(v, float)
    dxdy = {(0, 1): 1}
    wert, zurueck = float(forms.value(dxdy, [u, v])), float(forms.value(dxdy, [v, u]))
    ecken = np.array([[0, 0], u, u + v, v])
    ax.add_patch(Polygon(ecken, closed=True, facecolor=BLAU_HELL, edgecolor=BLAU, linewidth=1.8, zorder=2))
    for vektor, name, farbe in ((u, "u", BLAU), (v, "v", TINTE)):
        _pfeil(ax, (0, 0), tuple(vektor), farbe, 2.6)
        ax.text(*(vektor + np.array([0.08, -0.25] if name == "u" else [-0.3, 0.08])), name, color=farbe, fontsize=12, fontweight="bold")
    mitte = ecken.mean(axis=0)
    ax.add_patch(Arc(mitte, 0.7, 0.7, theta1=20, theta2=320, color=BLAU, linewidth=1.4, zorder=4))
    ax.plot(mitte[0] + 0.35 * math.cos(math.radians(320)), mitte[1] + 0.35 * math.sin(math.radians(320)), marker=(3, 0, 50), color=BLAU, markersize=7, zorder=4)
    unten, oben = min(ecken[:, 1].min(), 0) - 0.5, max(ecken[:, 1].max(), 0) + 0.5
    halb = (oben - unten) * seite / 2
    zentrum = (ecken[:, 0].min() + ecken[:, 0].max()) / 2
    ax.set_xticks(np.arange(math.floor(zentrum - halb), math.ceil(zentrum + halb) + 1))
    ax.set_yticks(np.arange(math.floor(unten), math.ceil(oben) + 1))
    ax.set_xlim(zentrum - halb, zentrum + halb), ax.set_ylim(unten, oben), ax.set_aspect("equal")
    _achse(ax, f"2-Form dx∧dy: (dx∧dy)(u, v) = {de(wert, 'g')} Gitterzellen",
           f"x\nvertauscht: (dx∧dy)(v, u) = {de(zurueck, 'g')};\ndie Fläche hat einen Drehsinn", "y")
    ax = achsen[2]
    a, b = halbachsen
    rand, innen = forms.stokes_values(halbachsen)
    s = np.linspace(0, 2 * np.pi, 200)
    ax.fill(a * np.cos(s), b * np.sin(s), color=ORANGE_HELL, zorder=1)
    ax.plot(a * np.cos(s), b * np.sin(s), color=TINTE, linewidth=2.2, zorder=4)
    for winkel in np.radians([20, 110, 200, 290]):                     # Umlaufsinn des Randes
        ort = np.array([a * math.cos(winkel), b * math.sin(winkel)])
        tangente = np.array([-a * math.sin(winkel), b * math.cos(winkel)])
        tangente = 0.3 * tangente / np.linalg.norm(tangente)
        _pfeil(ax, tuple(ort - tangente / 2), tuple(ort + tangente / 2), TINTE, 2.2, z=5)
    gx, gy = np.meshgrid(np.arange(-math.floor(a), math.floor(a) + 0.1, 0.5), np.arange(-math.floor(b), math.floor(b) + 0.1, 0.5))
    drin = (gx / a) ** 2 + (gy / b) ** 2 < 0.8
    for cx, cy in zip(gx[drin], gy[drin]):                             # dα als kleine Umläufe in der Fläche
        ax.add_patch(Arc((cx, cy), 0.26, 0.26, theta1=30, theta2=330, color=ORANGE, linewidth=1.2, zorder=3))
        ax.plot(cx + 0.13 * math.cos(math.radians(330)), cy + 0.13 * math.sin(math.radians(330)), marker=(3, 0, 60), color=ORANGE, markersize=4, zorder=3)
    halb = max(a + 0.6, (b + 1.0) * seite)
    ax.set_xlim(-halb, halb), ax.set_ylim(-halb / seite, halb / seite), ax.set_aspect("equal")
    _achse(ax, "Satz von Stokes für α = −y dx + x dy",
           f"x\nkleine Umläufe: dα = {forms.text(forms.d(forms.WIRBEL, forms.EBENE), forms.EBENE)} in der Fläche;\nihre Summe ist der Umlauf am Rand", "y")
    ax.grid(False)
    ax.text(0.5, 0.95, f"Rand: ∮ α = {de(rand, '.3f')}", transform=ax.transAxes, ha="center", va="top", fontsize=10.5, color=TINTE, fontweight="bold")
    ax.text(0.5, 0.05, f"Fläche: ∫ dα = 2 · {de(math.pi * a * b, '.3f')} = {de(innen, '.3f')}", transform=ax.transAxes, ha="center",
            va="bottom", fontsize=10.5, color=ORANGE_DUNKEL, fontweight="bold")
    _titel(fig, "Differentialformen: Eine 1-Form misst Vektoren, eine 2-Form Flächen, und d verbindet Rand und Fläche (Satz von Stokes)")
    fig.tight_layout(rect=(0, 0.06, 1, 0.94))
    plt.show()


# ----- Schritt 9 -----
def product_figure(u, v):
    """Links die beiden Teile des Produkts an den Vektoren: Projektion (Skalarprodukt) und Fläche (Keilprodukt). In der
    Mitte das Produkt uv als Punkt mit den Koordinaten (Zahl, Fläche). Rechts die Multiplikationstafel von Cl(3)."""
    u, v = np.asarray(u, float), np.asarray(v, float)
    fig = plt.figure(figsize=(13.5, 4.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.25])
    skalar, flaeche = u @ v, u[0] * v[1] - u[1] * v[0]
    ax = fig.add_subplot(gs[0])
    ax.add_patch(Polygon([(0, 0), u, u + v, v], closed=True, facecolor=ORANGE_HELL, edgecolor=ORANGE, linewidth=1.2, zorder=1))
    ax.text(0.04, 0.95, f"u ∧ v: Fläche {_zahl(flaeche)} (orange)", color="#c2410c", fontsize=10, ha="left", va="top", transform=ax.transAxes)
    fuss = (skalar / (u @ u)) * u
    ax.plot([v[0], fuss[0]], [v[1], fuss[1]], color=GRAU, linewidth=1, linestyle=":", zorder=3)
    ax.plot([0, fuss[0]], [0, fuss[1]], color=GRUEN, linewidth=5, alpha=0.55, solid_capstyle="butt", zorder=2)
    ax.text(fuss[0] * 0.5 + 0.1, fuss[1] * 0.5 - 0.32, f"u · v = {_zahl(skalar)}\n(Projektion von v auf u, mal |u|)", color=GRUEN, fontsize=9)
    for vektor, name, farbe in ((u, "u", BLAU), (v, "v", TINTE)):
        _pfeil(ax, (0, 0), tuple(vektor), farbe, 2.6)
        ax.text(*(vektor + np.array([0.06, 0.06])), name, color=farbe, fontsize=12, fontweight="bold")
    winkel = math.degrees(math.atan2(flaeche, skalar))
    start = math.degrees(math.atan2(u[1], u[0]))
    ax.add_patch(Arc((0, 0), 1.3, 1.3, theta1=start, theta2=start + winkel, color=TINTE, linewidth=1.2))
    ax.text(0.78, 0.62, f"{de(winkel, '.1f')}°", fontsize=9, color=TINTE)
    ax.set_xlim(-0.4, 3.5), ax.set_ylim(-0.6, 3.4), ax.set_aspect("equal")
    _achse(ax, "Zwei Vektoren: Projektion und Fläche", "a", "b")
    ax = fig.add_subplot(gs[1])
    betrag = math.hypot(skalar, flaeche)
    kreis = np.linspace(0, 2 * np.pi, 200)
    ax.plot(betrag * np.cos(kreis), betrag * np.sin(kreis), color=HELL, linewidth=1.2)
    for punkt, name, farbe in (((skalar, flaeche), "uv", BLAU), ((skalar, -flaeche), "vu", ORANGE)):
        _pfeil(ax, (0, 0), punkt, farbe, 2.4)
        ax.text(punkt[0] + 0.2, punkt[1] + (0.25 if punkt[1] > 0 else -0.5), f"{name} = {_zahl(punkt[0])} {'+' if punkt[1] > 0 else '−'} {_zahl(abs(punkt[1]))}·ab",
                color=farbe, fontsize=10, fontweight="bold")
    ax.add_patch(Arc((0, 0), 2.6, 2.6, theta1=0, theta2=winkel, color=TINTE, linewidth=1.2))
    ax.text(1.45, 0.35, f"{de(winkel, '.1f')}°", fontsize=9, color=TINTE)
    ax.text(-betrag * 0.95, betrag * 0.8, f"Radius |u||v| = {_zahl(betrag)}", fontsize=9, color=GRAU)
    ax.axhline(0, color=GRAU, linewidth=0.8), ax.axvline(0, color=GRAU, linewidth=0.8)
    ax.set_xlim(-betrag * 1.15, betrag * 1.6), ax.set_ylim(-betrag * 1.2, betrag * 1.2), ax.set_aspect("equal")
    _achse(ax, "Das Produkt als Punkt: wie eine komplexe Zahl", "Teil vom Grad 0 (Zahl)", "Teil vom Grad 2 (Koeffizient von ab)")
    ax = fig.add_subplot(gs[2])
    namen, zeichen, texte = geometric.table((1, 1, 1))
    _raster(ax, np.where(zeichen > 0, 1, 2), texte, namen, namen, "Cl(3): Zeile mal Spalte (orange: Vorzeichen −)", [LEER, BLAU_HELL, ORANGE_HELL], schrift=8.2)
    _titel(fig, "Geometrisches Produkt: uv = u·v + u∧v, eine Zahl und eine Fläche in einem Element")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()


# ----- Schritt 10 -----
def rotor_figure(n1, n2, x, x3=(1.0, 0.2, 0.5)):
    """Links zwei Spiegel in der Ebene: Zwei Spiegelungen nacheinander drehen um den doppelten Winkel. In der Mitte
    dieselbe Drehung im Raum. Rechts die beiden Zahlen des Rotors über dem Drehwinkel."""
    n1, n2 = np.asarray(n1, float) / np.linalg.norm(n1), np.asarray(n2, float) / np.linalg.norm(n2)
    fig = plt.figure(figsize=(13.5, 4.7))
    alpha = math.acos(np.clip(n1 @ n2, -1, 1))
    ax = fig.add_subplot(1, 3, 1)
    a2, b2 = n1[:2] / np.linalg.norm(n1[:2]), n2[:2] / np.linalg.norm(n2[:2])
    punkt = np.asarray(x, float)[:2]
    punkt = punkt / np.linalg.norm(punkt) * 2
    alg = geometric.algebra([1, 1])
    spiegel = lambda n, p: geometric.vector_components(-alg.vektor(n) * alg.vektor(p) * alg.vektor(n))
    p1 = spiegel(a2, punkt)
    p2 = spiegel(b2, p1)
    for n, farbe, name in ((a2, BLAU, "Spiegel 1"), (b2, ORANGE, "Spiegel 2")):
        richtung = np.array([-n[1], n[0]])
        ax.plot(*np.array([-2.9 * richtung, 2.9 * richtung]).T, color=farbe, linewidth=2, label=name)
        _pfeil(ax, (0, 0), tuple(0.8 * n), farbe, 1.4, z=4)
    ax.text(*(0.9 * a2 + np.array([0.0, -0.28])), "n₁", color=BLAU, fontsize=10)
    ax.text(*(0.9 * b2 + np.array([0.05, 0.05])), "n₂", color=ORANGE, fontsize=10)
    kreis = np.linspace(0, 2 * np.pi, 200)
    ax.plot(2 * np.cos(kreis), 2 * np.sin(kreis), color=HELL, linewidth=1)
    for p, name, farbe, ort, seite in ((punkt, "x", TINTE, (0.18, 0.12), "left"), (p1, "x′ = −n₁ x n₁", BLAU, (-0.18, -0.42), "right"),
                                       (p2, "x″ = −n₂ x′ n₂", GRUEN, (-0.25, 0.3), "center")):
        ax.plot(*p, "o", color=farbe, markersize=8, zorder=6)
        ax.text(p[0] + ort[0], p[1] + ort[1], name, color=farbe, fontsize=10, fontweight="bold", ha=seite)
    ax.plot(*np.array([punkt, p1]).T, color=GRAU, linewidth=1, linestyle=":"), ax.plot(*np.array([p1, p2]).T, color=GRAU, linewidth=1, linestyle=":")
    w0, w2 = math.degrees(math.atan2(punkt[1], punkt[0])), math.degrees(math.atan2(p2[1], p2[0]))
    ax.add_patch(Arc((0, 0), 4, 4, theta1=min(w0, w2), theta2=max(w0, w2), color=GRUEN, linewidth=3))
    ax.set_xlim(-3.1, 3.6), ax.set_ylim(-3.0, 3.0), ax.set_aspect("equal")
    _achse(ax, f"Spiegel im Winkel {de(math.degrees(alpha), '.0f')}°: Drehung um {de(2 * math.degrees(alpha), '.0f')}°")
    ax.legend(fontsize=8.5, loc="lower left", frameon=False)
    ax = fig.add_subplot(1, 3, 2, projection="3d")
    rotor = geometric.rotor(n1, n2)
    achse = np.cross(n1, n2) / np.linalg.norm(np.cross(n1, n2))
    start = np.asarray(x3, float) / np.linalg.norm(x3)
    u_, v_ = np.linspace(0, 2 * np.pi, 48), np.linspace(0, np.pi, 30)
    ax.plot_surface(np.outer(np.cos(u_), np.sin(v_)), np.outer(np.sin(u_), np.sin(v_)), np.outer(np.ones_like(u_), np.cos(v_)),
                    color="#dce6f2", alpha=0.15, linewidth=0)
    bahn = np.array([geometric.rodrigues(achse, t) @ start for t in np.linspace(0, 2 * alpha, 50)])
    ax.plot(*bahn.T, color=GRUEN, linewidth=3)
    ziel = geometric.sandwich_matrix(rotor) @ start
    hilf = np.cross(achse, [1.0, 0.0, 0.0])
    e1 = hilf / np.linalg.norm(hilf)
    e2 = np.cross(achse, e1)
    scheibe = np.array([0.75 * (math.cos(t) * e1 + math.sin(t) * e2) for t in np.linspace(0, 2 * np.pi, 60)])
    ax.add_collection3d(Poly3DCollection([scheibe], facecolor=BLAU, alpha=0.3, edgecolor=BLAU))
    ax.quiver(0, 0, 0, *(1.0 * achse), color=GRAU, linewidth=1.5, arrow_length_ratio=0.1)
    for p, name, farbe in ((start, "x", TINTE), (ziel, "R x R̃", GRUEN)):
        ax.plot(*zip([0, 0, 0], p), color=farbe, linewidth=2)
        ax.scatter(*p, color=farbe, s=40)
        ax.text(*(p * 1.15), name, color=farbe, fontsize=10, fontweight="bold")
    ax.text(*(0.8 * e1 + 0.15 * achse), "Ebene B", color=BLAU, fontsize=9)
    ax.set_xlim(-1, 1), ax.set_ylim(-1, 1), ax.set_zlim(-1, 1), ax.set_axis_off()
    ax.set_box_aspect((1, 1, 1), zoom=1.45), ax.view_init(elev=24, azim=-50)
    ax.set_title("Im Raum: Drehung in der Ebene B", fontsize=10.5, color=TINTE, loc="left")
    ax = fig.add_subplot(1, 3, 3)
    theta = np.linspace(0, 720, 400)
    ax.plot(theta, np.cos(np.radians(theta) / 2), color=BLAU, linewidth=2.2, label="Zahl: cos(θ/2)")
    ax.plot(theta, -np.sin(np.radians(theta) / 2), color=ORANGE, linewidth=2.2, label="Koeffizient von B: −sin(θ/2)")
    hier = 2 * math.degrees(alpha)
    ax.plot([hier, hier], [math.cos(alpha), -math.sin(alpha)], "o", color=GRUEN, markersize=7, zorder=5)
    ax.axvline(360, color=GRAU, linewidth=0.9, linestyle=":")
    ax.text(366, 0.72, "360°: R = −1,\ndieselbe Drehung", fontsize=9, color=GRAU)
    ax.set_xticks(range(0, 721, 90)), ax.set_ylim(-1.75, 1.12)
    _achse(ax, "R = cos(θ/2) − sin(θ/2)·B", "Drehwinkel θ in Grad (Spiegelwinkel: θ/2)", "Koeffizient")
    ax.legend(fontsize=8.5, loc="lower left", frameon=False)
    _titel(fig, "Rotoren: Eine Spiegelung ist x → −n x n, zwei Spiegelungen sind eine Drehung x → R x R̃ mit R = n₂n₁")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()


# ----- Schritt 11 -----
def spacetime_figure(e, b, betas=np.linspace(0, 0.95, 60)):
    """Links die 16 Basiselemente der Raumzeit-Algebra nach Grad, gefärbt nach ihrem Quadrat. In der Mitte, welche Teile
    von ∇F die Testfelder haben. Rechts ein elektrisches Feld für bewegte Beobachter."""
    fig = plt.figure(figsize=(13.5, 4.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.15, 1.25, 1])
    ax = fig.add_subplot(gs[0])
    quadrate = spacetime.squares()
    breite = max(len(zeile) for zeile in quadrate)
    nummern, texte = np.zeros((5, breite), dtype=int), [["" for _ in range(breite)] for _ in range(5)]
    for grad, zeile in enumerate(quadrate):
        for k, (name, q) in enumerate(zeile):
            nummern[grad, k], texte[grad][k] = (1 if q > 0 else 2), name
    _raster(ax, nummern, texte, [f"Grad {k}" for k in range(5)], [""] * breite, "16 Basiselemente: Quadrat +1 (blau) oder −1 (orange)",
            [LEER, BLAU_HELL, ORANGE_HELL], schrift=8.5,
            fuss="Grad 2: drei Zeit-Raum-Flächen (E, Boosts),\ndrei Raum-Flächen (B, Drehungen)")
    ax = fig.add_subplot(gs[1])
    alg = spacetime.algebra()
    pseudo = alg.e(0, 1, 2, 3)
    spalten = [alg.e(i) for i in range(4)] + [pseudo * alg.e(i) for i in range(4)]
    felder = spacetime.test_fields()
    nummern, texte = np.zeros((len(felder), 8), dtype=int), [["" for _ in range(8)] for _ in felder]
    for i, (name, (ef, bf)) in enumerate(felder.items()):
        nf = spacetime.nabla(spacetime.field(ef, bf, alg))
        for j, basis in enumerate(spalten):
            (wort, _), = basis.teile.items()
            if wort in nf.teile:
                nummern[i, j], texte[i][j] = (1 if j < 4 else 2), ("ρ" if j == 0 else "J" if j < 4 else "≠ 0")
            else:
                texte[i][j] = "0"
    kurz = ["ebene Welle", "Welle, B umgedreht", "Punktladung, außen", "geladene Kugel, innen", "Draht mit Strom, innen"]
    _raster(ax, nummern, texte, kurz, ["γ₀", "γ₁", "γ₂", "γ₃", "Iγ₀", "Iγ₁", "Iγ₂", "Iγ₃"], "∇F für fünf Felder: Quellen (blau) und Verstöße (orange)",
            [LEER, BLAU_HELL, ORANGE_HELL], schrift=8.5, fuss="Grad 1: Ladung ρ und Strom J                    Grad 3: muss 0 sein")
    ax = fig.add_subplot(gs[2])
    e_bild, b_bild = spacetime.boost_curves(e, b, betas)
    ax.plot(betas, e_bild[:, 1], color=BLAU, linewidth=2.2, label="E′ quer zur Bewegung")
    ax.plot(betas, np.abs(b_bild[:, 2]), color=ORANGE, linewidth=2.2, label="|B′|")
    ax.plot(betas, np.sum(e_bild ** 2, axis=1) - np.sum(b_bild ** 2, axis=1), color=GRUEN, linewidth=2.2, linestyle="--", label="E′² − B′²")
    _achse(ax, "Ein Boost mischt E und B", "Geschwindigkeit β des Beobachters", "Feldstärke")
    ax.legend(fontsize=8.5, loc="upper left", frameon=False)
    _titel(fig, "Raumzeit-Algebra Cl(1, 3): Die Maxwell-Gleichungen sind die Teile vom Grad 1 und 3 der einen Gleichung ∇F = J")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()


# ----- kleiner Kasten mit Titel und Zeilen -----
def _kasten(ax, mitte, titel, zeilen, farbe, rand, breite=2.5, hoehe=1.25):
    x, y = mitte
    ax.add_patch(FancyBboxPatch((x - breite / 2, y - hoehe / 2), breite, hoehe, boxstyle="round,pad=0.02,rounding_size=0.1",
                                facecolor=farbe, edgecolor=rand, linewidth=1.3, zorder=3))
    ax.text(x, y + hoehe / 2 - 0.25, titel, ha="center", va="center", fontsize=10.5, color=TINTE, fontweight="bold", zorder=4)
    for k, zeile in enumerate(zeilen):
        ax.text(x, y + hoehe / 2 - 0.58 - 0.27 * k, zeile, ha="center", va="center", fontsize=8.8, color=TINTE, zorder=4)


# ----- Schritt 4 -----
WERTE = LinearSegmentedColormap.from_list("werte", ["#f7a57d", "#fde0d1", "#ffffff", "#d6e6f9", "#8dbcf0"])


def _werteflaeche(ax, funktion, grenze, stufen, titel, fuss, wurzel=False):
    """Werte einer Funktion der Ebene als Farbe (blau positiv, orange negativ, weiß 0) mit beschrifteten Höhenlinien.
    Mit wurzel=True folgt die Farbe der Wurzel des Werts, damit große Werte die Skala nicht bestimmen."""
    x, y = np.meshgrid(np.linspace(-grenze, grenze, 241), np.linspace(-grenze, grenze, 241))
    z = funktion(x, y)
    farbe = np.sign(z) * np.sqrt(np.abs(z)) if wurzel else z
    spanne = np.abs(farbe).max()
    ax.imshow(farbe, extent=(-grenze, grenze, -grenze, grenze), origin="lower", cmap=WERTE, vmin=-spanne, vmax=spanne, zorder=0)
    linien = ax.contour(x, y, z, levels=stufen, colors=[ORANGE_DUNKEL if s < 0 else TINTE if s == 0 else BLAU_DUNKEL for s in stufen],
                        linewidths=[1.9 if s == 0 else 1.0 for s in stufen], linestyles="solid", zorder=2)
    ax.clabel(linien, fmt=lambda c: _zahl(c), fontsize=8)
    ax.set_xlim(-grenze, grenze), ax.set_ylim(-grenze, grenze), ax.set_aspect("equal")
    ax.set_xticks(range(-int(grenze), int(grenze) + 1)), ax.set_yticks(range(-int(grenze), int(grenze) + 1))
    _achse(ax, titel, fuss)
    ax.grid(False)


def _vektor(ax, ziel, name, farbe, ort, breite=2.6):
    _pfeil(ax, (0, 0), tuple(ziel), farbe, breite, z=6)
    ax.text(*(np.asarray(ziel) + np.asarray(ort)), name, color=farbe, fontsize=12, fontweight="bold", zorder=7, ha="center", va="center")


def multilinear_figure(alpha, u, v, raum, matrix):
    """Obere Reihe: Formen mit einem, zwei und drei Eingängen; ein Eingang x bleibt frei, gezeigt sind die Höhenlinien
    (im Raum Ebenen). Untere Reihe: dieselbe Matrix als Abbildung und als Form, daneben zwei weitere quadratische Formen."""
    alpha, u, v, m = (np.asarray(x, float) for x in (alpha, u, v, matrix))
    fig = plt.figure(figsize=(13.8, 8.3))
    gs = fig.add_gridspec(2, 4)
    stufen = [-8, -6, -4, -2, 0, 2, 4, 6, 8]
    ax = fig.add_subplot(gs[0, 0])
    _werteflaeche(ax, lambda x, y: alpha[0] * x + alpha[1] * y, 3, [-4, -3, -2, -1, 0, 1, 2, 3, 4], "Linearform α(x): ein Eingang",
                  f"α(u) = {_zahl(alpha @ u)}")
    _vektor(ax, u, "u", BLAU, (0.28, 0.1))
    ax = fig.add_subplot(gs[0, 1])
    _werteflaeche(ax, lambda x, y: u[0] * x + u[1] * y, 3, stufen, "symmetrisch: g(u, x) = u·x", f"g(u, v) = {_zahl(u @ v)};  Höhenlinien senkrecht zu u")
    _vektor(ax, u, "u", BLAU, (0.28, 0.1)), _vektor(ax, v, "v", TINTE, (0.1, 0.3))
    ax = fig.add_subplot(gs[0, 2])
    _werteflaeche(ax, lambda x, y: u[0] * y - u[1] * x, 3, stufen, "antisymmetrisch: ω(u, x)", f"ω(u, v) = {_zahl(bilinear.value(bilinear.FLAECHE, u, v))}, die Fläche;  Höhenlinien parallel zu u")
    ax.add_patch(Polygon(np.array([[0, 0], u, u + v, v]), closed=True, facecolor=GRUEN, alpha=0.28, edgecolor=GRUEN_DUNKEL, linewidth=1.4, zorder=3))
    _vektor(ax, u, "u", BLAU, (0.15, -0.35)), _vektor(ax, v, "v", TINTE, (0.1, 0.3))
    ax = fig.add_subplot(gs[0, 3], projection="3d")
    a, b, c = (np.asarray(x, float) for x in raum)
    volumen = np.linalg.det(np.array([a, b, c]))
    for anteil, farbe, deck in ((0.0, HELL, 0.75), (0.5, BLAU_HELL, 0.7), (1.0, "#8dbcf0", 0.6)):
        ecken = [anteil * c + p for p in (np.zeros(3), a, a + b, b)]
        _flaeche(ax, ecken, farbe, deck, BLAU_DUNKEL)
        ax.text(*(ecken[2] + np.array([0.3, 0.1, 0.0])), _zahl(anteil * volumen), fontsize=11, color=BLAU_DUNKEL, fontweight="bold")
    for vektor, name in ((a, "u"), (b, "v"), (c, "w")):
        ax.quiver(0, 0, 0, *vektor, color=TINTE, linewidth=2, arrow_length_ratio=0.12)
        ax.text(*(vektor * 1.12), name, fontsize=11, color=TINTE, fontweight="bold")
    _raum(ax, 4, "drei Eingänge: det(u, v, x)")
    ax.set_box_aspect((1, 1, 1), zoom=0.92)
    ax.text2D(0.5, -0.1, f"det(u, v, w) = {_zahl(volumen)};  Ebenen parallel zu u und v", transform=ax.transAxes, ha="center", fontsize=9.5, color=TINTE)
    ax = fig.add_subplot(gs[1, 0])
    t = np.linspace(0, 2 * np.pi, 200)
    kreis = np.array([np.cos(t), np.sin(t)])
    ax.plot(*kreis, color=GRAU, linewidth=1.4), ax.plot(*(m @ kreis), color=VIOLETT, linewidth=2)
    for winkel in np.radians(np.arange(0, 360, 30)):
        p = np.array([math.cos(winkel), math.sin(winkel)])
        _pfeil(ax, tuple(p), tuple(m @ p), "#b9a3ea", 1.2, z=3)
    ax.text(0, 0, "x", ha="center", va="center", fontsize=11, color=GRAU, fontweight="bold")
    aussen = m @ np.array([1.0, 1.0]) / math.sqrt(2)
    ax.text(*(aussen * 1.13), "Mx", ha="center", va="center", fontsize=11, color=VIOLETT, fontweight="bold")
    ax.set_xlim(-3, 3), ax.set_ylim(-3, 3), ax.set_aspect("equal"), ax.set_xticks(range(-3, 4)), ax.set_yticks(range(-3, 4))
    eigen = sorted(np.linalg.eigvals(m).real, reverse=True)
    _achse(ax, "Abbildung: aus x wird der Vektor Mx", f"M = {bilinear._matrix(m)}, Eigenwerte {_zahl(round(eigen[0], 3))} und {_zahl(round(eigen[1], 3))}")
    for k, (form, name) in enumerate([(m, "Form: aus x wird die Zahl xᵀMx"), (np.array([[2.0, 1.0], [1.0, 2.0]]), "positiv definite Form"),
                                      (np.array([[1.0, 1.0], [1.0, 1.0]]), "entartete Form")]):
        ax = fig.add_subplot(gs[1, k + 1])
        p, q = bilinear.signature(form)
        art = {(2, 0): "Minimum", (1, 1): "Sattel", (1, 0): "Tal", (0, 2): "Maximum"}.get((p, q), "")
        _werteflaeche(ax, lambda x, y, f=form: f[0, 0] * x * x + (f[0, 1] + f[1, 0]) * x * y + f[1, 1] * y * y, 3,
                      [-12, -8, -4, -1, 0, 1, 4, 8, 12] if q else [1, 4, 8, 12], name, f"Signatur ({p}, {q}): {art}", wurzel=True)
        if p + q < 2:                              # entartet: auf der Nulllinie hat die Form den Wert 0
            ax.plot([-3, 3], [3, -3], color=TINTE, linewidth=1.9, zorder=2)
    _titel(fig, "Formen geben Zahlen. Oben: ein, zwei und drei Eingänge, x ist frei. Unten: dieselbe Matrix M als Abbildung und als Form; weitere quadratische Formen")
    fig.tight_layout(rect=(0, 0, 1, 0.96), h_pad=2.0)
    plt.show()


def pullback_figure(a, v, alpha, x):
    """Links und in der Mitte eine Abbildung A: Der Vektor v geht nach vorn (Av), der Kovektor α zurück (Aᵀα); beide Pfeile
    kreuzen gleich viele Linien. Rechts ein kleines Netz: Werte vorwärts, der Kovektor dL Schicht für Schicht rückwärts."""
    a, v, alpha = (np.asarray(z, float) for z in (a, v, alpha))
    zurueck, vorn = a.T @ alpha, a @ v
    fig = plt.figure(figsize=(13.8, 4.5))
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.75])
    grenzen = (-0.5, max(vorn[0], v[0]) + 0.8, -0.5, max(vorn[0], v[0]) + 0.8)
    for k, (vektor, form, namen, farbe) in enumerate([(v, zurueck, ("v", "Aᵀα"), BLAU), (vorn, alpha, ("Av", "α"), BLAU_DUNKEL)]):
        ax = fig.add_subplot(gs[k])
        _linien(ax, form, np.arange(0, 12), grenzen)
        _pfeil(ax, (0, 0), tuple(vektor), farbe, 2.8, z=6)
        ax.text(*(vektor + np.array([0.14, 0.14])), namen[0], color=farbe, fontsize=12, fontweight="bold", zorder=7)
        for c in range(1, int(round(form @ vektor)) + 1):              # Kreuzungspunkte zählen
            ort = vektor * c / (form @ vektor)
            ax.plot(*ort, "o", color=ORANGE_DUNKEL, markersize=5, zorder=8)
            ax.text(ort[0] + 0.05, ort[1] - 0.2, str(c), color=ORANGE_DUNKEL, fontsize=9.5, fontweight="bold", zorder=8, ha="left", va="center",
                    bbox=dict(facecolor="white", edgecolor="none", pad=0.6))
        ax.set_xlim(grenzen[:2]), ax.set_ylim(grenzen[2:]), ax.set_aspect("equal")
        _achse(ax, ("vor der Abbildung" if k == 0 else "nach der Abbildung A") + f": {namen[1]} = ({_zahl(form[0])}, {_zahl(form[1])})",
               f"({namen[1]})({namen[0]}) = {_zahl(form @ vektor)}: {namen[0]} kreuzt {_zahl(form @ vektor)} Linien".replace("(α)", "α"))
        ax.grid(False)
    ax = fig.add_subplot(gs[2])
    ax.set_xlim(0, 10), ax.set_ylim(0, 5)
    netz = bilinear.Network()
    werte, kovektoren = netz.forward(x), netz.pullback(x)
    _leer(ax, "Backpropagation: dL wird Schicht für Schicht zurückgezogen")
    orte = {"x": 1.0, "a": 3.55, "z": 6.1, "y": 8.65}
    paar = lambda p: f"({de(p[0], '.2f')}, {de(p[1], '.2f')})"
    for name, ort in orte.items():
        _feld(ax, (ort - 0.85, 3.05), 1.7, 0.95, BLAU_HELL, BLAU)
        ax.text(ort, 3.72, name, ha="center", va="center", fontsize=11.5, fontweight="bold", color=BLAU_DUNKEL, zorder=5)
        ax.text(ort, 3.3, paar(werte[name]), ha="center", va="center", fontsize=9, color=TINTE, zorder=5)
        _feld(ax, (ort - 0.85, 1.0), 1.7, 0.95, ORANGE_HELL, ORANGE)
        ax.text(ort, 1.67, f"dL an {name}", ha="center", va="center", fontsize=10, fontweight="bold", color=ORANGE_DUNKEL, zorder=5)
        ax.text(ort, 1.25, paar(kovektoren[name]), ha="center", va="center", fontsize=9, color=TINTE, zorder=5)
    for (links, rechts), hin, her in zip([("x", "a"), ("a", "z"), ("z", "y")], ["W₁", "tanh", "W₂"], ["W₁ᵀ", "tanh′", "W₂ᵀ"]):
        _pfeil(ax, (orte[links] + 0.9, 3.52), (orte[rechts] - 0.9, 3.52), BLAU, 2)
        _pfeil(ax, (orte[rechts] - 0.9, 1.47), (orte[links] + 0.9, 1.47), ORANGE, 2)
        mitte = (orte[links] + orte[rechts]) / 2
        ax.text(mitte, 3.72, hin, ha="center", va="bottom", fontsize=10, color=BLAU_DUNKEL), ax.text(mitte, 1.67, her, ha="center", va="bottom", fontsize=10, color=ORANGE_DUNKEL)
    _pfeil(ax, (orte["y"], 2.98), (orte["y"], 2.02), GRUEN, 2)
    ax.text(orte["y"] - 0.12, 2.5, f"L = {de(werte['L'], '.3f')}", ha="right", va="center", fontsize=10, color=GRUEN_DUNKEL, fontweight="bold")
    ax.text(0.15, 4.45, "vorwärts: Werte", fontsize=9.5, color=BLAU_DUNKEL), ax.text(0.15, 0.4, "rückwärts: der Kovektor dL; am Eingang x ist er der Gradient", fontsize=9.5, color=ORANGE_DUNKEL)
    _titel(fig, "Pullback: Eine Abbildung bringt Vektoren nach vorn und zieht Formen zurück; die Zahl α(Av) = (Aᵀα)(v) bleibt")
    fig.tight_layout(rect=(0, 0.1, 1, 0.94))
    plt.show()


# ----- Schritt 8: Determinante und Permanente -----
def determinant_figure(u, v, w):
    """Links die sechs Produkte der 3×3-Matrix mit den Zeilen u, v, w: mit Vorzeichen addiert die Determinante, ohne
    Vorzeichen die Permanente. In der Mitte zwei Teilchen am Strahlteiler, rechts der Rechenaufwand."""
    m = np.array([u, v, w], dtype=float)
    terme = exterior.permutation_terms(m)
    fig = plt.figure(figsize=(13.5, 4.7))
    gs = fig.add_gridspec(2, 6, width_ratios=[0.75, 0.75, 0.75, 0.12, 1.75, 1.9])
    for k, (p, vorzeichen, wert) in enumerate(terme):
        ax = fig.add_subplot(gs[k // 3, k % 3])
        nummern = np.zeros((3, 3), dtype=int)
        nummern[range(3), p] = 1 if vorzeichen > 0 else 2
        _raster(ax, nummern, [[_zahl(c) for c in zeile] for zeile in m], list("uvw") if k % 3 == 0 else [""] * 3, [""] * 3, "",
                [LEER, "#8dbcf0", "#f7a57d"], schrift=10)
        ax.text(0.5, -0.05, f"{'+' if vorzeichen > 0 else '−'} {_zahl(wert)}", transform=ax.transAxes, ha="center", va="top", fontsize=12, fontweight="bold",
                color=BLAU_DUNKEL if vorzeichen > 0 else ORANGE_DUNKEL)
    ax = fig.add_subplot(gs[:, 4])
    werte = exterior.beam_splitter()
    ax.bar(range(3), list(werte.values()), width=0.6, color=[BLAU, GRAU, ORANGE])
    for i, wert in enumerate(werte.values()):
        ax.text(i, wert + 0.025, de(abs(wert), ".2g"), ha="center", fontsize=11, fontweight="bold", color=TINTE)
    ax.set_xticks(range(3), list(werte), fontsize=9), ax.set_ylim(0, 1.15)
    _achse(ax, "Zwei Teilchen am Strahlteiler 50:50", "", "Wahrscheinlichkeit: je eines an jedem Ausgang")
    ax = fig.add_subplot(gs[:, 5])
    n = np.arange(2, 61)
    ax.semilogy(n, n * 2.0 ** n, color=ORANGE, linewidth=2.4), ax.semilogy(n, n ** 3 / 3, color=BLAU, linewidth=2.4)
    ax.text(38, 3e15, "Permanente\nn · 2ⁿ (Ryser)", color=ORANGE_DUNKEL, fontsize=10, ha="right", va="center")
    ax.text(58, 2e6, "Determinante\nn³/3 (Gauß)", color=BLAU_DUNKEL, fontsize=10, ha="right", va="center")
    ax.set_xlim(0, 61), ax.set_ylim(1, 1e21)
    _achse(ax, "Rechenschritte für eine n×n-Matrix", "n", "Zahl der Rechenschritte, etwa")
    summe = lambda mit: _zahl(sum((s if mit else 1) * wert for _, s, wert in terme))
    _titel(fig, f"Sechs Produkte, je ein Eintrag pro Zeile und Spalte: mit Vorzeichen die Determinante {summe(True)}, ohne die Permanente {summe(False)}")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()
