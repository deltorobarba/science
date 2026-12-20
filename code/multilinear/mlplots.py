"""Notebook multilinear: Abbildungen (Tabelle der Grundobjekte, Vektor und Kovektor, Schema des Basiswechsels mit Zahlen
und als Skizze mit Symbolen, Differential und Gradient, Linear-, Bilinear- und Multilinearformen, Differentialformen,
lineare Abbildungen auf Flächen und Volumen, Pullback, Zerlegung nach Symmetrie, Basis der Tensoralgebra als Baum,
Bra-Ket-Notation). Die Farben und Hilfen für Achsen und Raster nutzt auch qplots.py im Notebook quotients.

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
import quotients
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


# ----- Glieder und Kästen mit Text -----
def _glied(c, name):
    """Ein Glied wie 2a, b oder −b (die 1 fällt weg)."""
    return name if c == 1 else f"−{name}" if c == -1 else f"{_zahl(c)}{name}"


def _feld(ax, ecke, breite, hoehe, hell, rand, linie=1.3):
    """Abgerundeter Kasten mit linker unterer Ecke, Breite und Höhe."""
    ax.add_patch(FancyBboxPatch(ecke, breite, hoehe, boxstyle="round,pad=0.02,rounding_size=0.12", facecolor=hell, edgecolor=rand,
                                linewidth=linie, zorder=2))


# ----- Schritt 9 -----
def bra_ket_figure(psi, phi, m):
    """Sechs Größen der Bra-Ket-Notation mit ihrer Form: Ket, Bra, Skalarprodukt, äußeres und Tensorprodukt und die Anwendung
    eines Operators auf einen Ket. Die Form zeigt, ob die Größe schrumpft, wächst oder gleich bleibt."""
    psi, phi, m = (np.asarray(x) for x in (psi, phi, m))
    bra = np.conj(phi)
    felder = [
        ("Ket |ψ⟩: Vektor", psi.reshape(-1, 1), 1),
        ("Bra ⟨φ|: Kovektor", bra.reshape(1, -1), 1),
        ("Skalarprodukt ⟨φ|ψ⟩: Zahl", np.array([[bra @ psi]]), 2),
        ("äußeres Produkt |ψ⟩⟨φ|: Matrix", np.outer(psi, bra), 1),
        ("Tensorprodukt |ψ⟩⊗|φ⟩", np.kron(psi, phi).reshape(-1, 1), 1),
        ("Operator M auf |ψ⟩", (m @ psi).reshape(-1, 1), 1),
    ]
    fig = plt.figure(figsize=(13.5, 3.8))
    gs = fig.add_gridspec(1, len(felder), width_ratios=[1, 1, 1, 1.1, 1, 1])
    for k, (titel, matrix, farbe) in enumerate(felder):
        ax = fig.add_subplot(gs[k])
        n, s = matrix.shape
        _raster(ax, np.full(matrix.shape, farbe), [[_zahl(c) for c in zeile] for zeile in matrix],
                [str(i + 1) for i in range(n)], [str(j + 1) for j in range(s)], titel, [LEER, BLAU_HELL, GRUEN_HELL],
                schrift=11, fuss=f"{n} × {s}")
    _titel(fig, "Bra-Ket-Notation: Ket und Bra sind Tensoren mit einem Index; das Skalarprodukt wird eine Zahl, das äußere und das Tensorprodukt wachsen")
    fig.tight_layout(rect=(0, 0, 1, 0.9), w_pad=2.0)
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
            ax.text(*(basis[:, i] + np.array([-0.3, 0.1] if i else [-0.1, 0.12])), ("e" if k == 0 else "ẽ") + str(i + 1).translate(quotients.TIEF),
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
    _achse(ax, "Das Differential df ist ein Kovektor", "x₁", "x₂")
    ax.legend(fontsize=8.5, loc="lower left", frameon=False)
    _titel(fig, "Vektor und Kovektor: Die Objekte bleiben, die Komponenten ändern sich gegenläufig, α(v) bleibt")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()


# ----- Schritt 4 -----
GRAUSTUFEN = LinearSegmentedColormap.from_list("grau", ["#ffffff", "#5b6470"])      # hell = kleiner Wert, dunkel = großer


def _graufeld(ax, funktion, grenze):
    """Werte einer Funktion der Ebene als Grauwert, dunkel = groß."""
    x, y = np.meshgrid(np.linspace(-grenze, grenze, 241), np.linspace(-grenze, grenze, 241))
    ax.imshow(funktion(x, y), extent=(-grenze, grenze, -grenze, grenze), origin="lower", cmap=GRAUSTUFEN, zorder=0)
    ax.set_xlim(-grenze, grenze), ax.set_ylim(-grenze, grenze), ax.set_aspect("equal")


def _einheit(ax, df, g, grad, steil, naiv=None):
    """Alle Schritte der Länge 1 in der Metrik g (Kreis oder Ellipse), die Höhenlinie, die diese Kurve berührt, und der
    Gradient; wahlweise die partiellen Ableitungen als Pfeil mit ihrem Schritt der Länge 1."""
    winkel = np.linspace(0, 2 * np.pi, 361)
    kreis = np.linalg.solve(np.linalg.cholesky(g).T, np.array([np.cos(winkel), np.sin(winkel)]))       # vᵀ g v = 1
    ax.plot(*kreis, color=GRUEN_DUNKEL, linewidth=2.0, zorder=4)
    grenze = ax.get_xlim()[1]
    _linien(ax, df, [steil], (-grenze, grenze), farbe=TINTE)
    beruehrung = grad / np.sqrt(grad @ g @ grad)
    if naiv is not None:
        ort = df / np.sqrt(df @ g @ df)
        _pfeil(ax, (0, 0), tuple(df), ORANGE_DUNKEL, 2.4, z=6)
        ax.plot(*ort, "o", color=ORANGE_DUNKEL, markersize=6, zorder=8)
        ax.text(*(df + np.array([0.0, 0.14])), "partielle Ableitungen", color=ORANGE_DUNKEL, fontsize=9.5, fontweight="bold", ha="right",
                va="bottom", zorder=8, bbox=dict(facecolor="white", edgecolor="none", pad=1.0, alpha=0.85))
    _pfeil(ax, (0, 0), tuple(grad), BLAU_DUNKEL, 2.8, z=7)
    ax.plot(*beruehrung, "o", color=BLAU_DUNKEL, markersize=6, zorder=8)
    ax.text(*(grad + np.array([0.12, 0.12])), "∇f", color=BLAU_DUNKEL, fontsize=12, fontweight="bold", zorder=8,
            bbox=dict(facecolor="white", edgecolor="none", pad=1.0, alpha=0.85))


def gradient_figure(alpha, a):
    """Links ein Skalarfeld mit Höhenlinien und Gradient. In der Mitte die lineare Funktion f = α(x) in kartesischen
    Koordinaten: Schritte der Länge 1 bilden einen Kreis, der Gradient zeigt zum Punkt mit dem größten Anstieg. Rechts
    dieselbe Funktion in der Basis aus den Spalten von A: Der Kreis wird eine Ellipse, der Gradient ist g⁻¹ df."""
    alpha, a = np.asarray(alpha, float), np.asarray(a, float)
    fig, achsen = plt.subplots(1, 3, figsize=(13.5, 5.3))
    ax = achsen[0]                                 # Skalarfeld f = −(x₁² + x₂²)/2: df = −x₁ dx₁ − x₂ dx₂
    _graufeld(ax, lambda x, y: -(x * x + y * y) / 2, 3.2)
    winkel = np.linspace(0, 2 * np.pi, 241)
    for wert in np.arange(0.5, 5.1, 0.5):          # Höhenlinien f = −wert: Kreise mit Radius √(2·wert)
        ax.plot(np.sqrt(2 * wert) * np.cos(winkel), np.sqrt(2 * wert) * np.sin(winkel), color=ORANGE, linewidth=1.1, alpha=0.9, zorder=2)
    for radius, zahl in ((1.0, 8), (1.9, 12), (2.8, 16)):
        for phi in np.arange(zahl) * 2 * np.pi / zahl:
            ort = radius * np.array([np.cos(phi), np.sin(phi)])
            _pfeil(ax, tuple(ort), tuple(ort - 0.3 * ort), BLAU_DUNKEL, 1.8)             # ∇f = −x, im Maßstab 0,3
    _achse(ax, "Skalarfeld f = −(x₁² + x₂²)/2: Höhenlinien und ∇f")
    fuss = ["Dunkel: großer Wert. ∇f steht senkrecht auf den Höhenlinien\nund ist länger, wo sie dichter liegen (Pfeile im Maßstab 0,3)."]
    name = f"{_glied(alpha[0], 'x₁')} {'+' if alpha[1] >= 0 else '−'} {_glied(abs(alpha[1]), 'x₂')}"
    paar = lambda v: f"({_zahl(round(v[0], 2))}, {_zahl(round(v[1], 2))})"
    for k, basis in enumerate((np.eye(2), a)):
        ax = achsen[k + 1]
        df, g, grad, steil, naiv = tensors.gradient(alpha, basis)
        grenze = 1.2 * max(np.abs(df).max(), np.abs(grad).max(), 2.0)
        _graufeld(ax, lambda x, y: df[0] * x + df[1] * y, grenze)
        weite = int(np.ceil(np.linalg.norm(df) * grenze / 12))            # jede wievielte Höhenlinie, damit sie lesbar bleiben
        rand = int(2 * grenze * np.abs(df).max()) // weite + 1
        _linien(ax, df, weite * np.arange(-rand, rand + 1), (-grenze, grenze))
        _einheit(ax, df, g, grad, steil, naiv if k else None)
        ax.set_xlim(-grenze, grenze), ax.set_ylim(-grenze, grenze)
        if k == 0:
            _achse(ax, f"f = {name}, kartesisch: df = {paar(df)}, ∇f = {paar(grad)}")
            fuss.append(f"Schritte der Länge 1 bilden einen Kreis. Längs ∇f steigt f\nam stärksten, um {_zahl(round(steil, 2))}: "
                        "Dort berührt eine Höhenlinie den Kreis.")
        else:
            _achse(ax, f"f in der Basis ẽ: df = {paar(df)}, ∇f = g⁻¹ df = {paar(grad)}")
            fuss.append(f"Schritte der Länge 1 bilden eine Ellipse (g = {bilinear._matrix(g)}). Längs ∇f\nsteigt f um "
                        f"{_zahl(round(steil, 2))}, längs der partiellen Ableitungen nur um {_zahl(round(naiv, 2))}.")
    for ax, text in zip(achsen, fuss):
        ax.set_xlabel(text, fontsize=9, color=GRAU)
        ax.grid(False)
    _titel(fig, "Differential und Gradient: df sind die Höhenlinien und braucht keine Metrik; der Gradient ∇f = g⁻¹ df ist ein Pfeil und braucht sie")
    fig.subplots_adjust(left=0.04, right=0.99, bottom=0.15, top=0.87, wspace=0.18)      # feste Ränder: quadratische Achsen mit zweizeiligem Fuß
    plt.show()


# ----- Schritt 8 -----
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


# ----- Flächen im Raum, für Schritt 7 und für die äußere Algebra im Notebook quotients -----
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


# ----- Schritt 7 -----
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


# ----- Schritt 6 -----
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


# ----- Schritt 5 -----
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


# ----- Schritt 7 -----
def pullback_figure(a, v, alpha):
    """Links vor, rechts nach der Abbildung A: Der Vektor v geht nach vorn (Av), der Kovektor α zurück (Aᵀα); beide Pfeile
    kreuzen gleich viele Linien."""
    a, v, alpha = (np.asarray(z, float) for z in (a, v, alpha))
    zurueck, vorn = a.T @ alpha, a @ v
    fig = plt.figure(figsize=(13.5, 4.8))
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 0.95])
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
    _diagramm(fig.add_subplot(gs[2]), a)
    _titel(fig, "Pullback: Eine Abbildung bringt Vektoren nach vorn und zieht Formen zurück; die Zahl α(Av) = (Aᵀα)(v) bleibt")
    fig.tight_layout(rect=(0, 0, 1, 0.92), w_pad=2.5)
    plt.show()


def _diagramm(ax, a):
    """Kommutatives Diagramm des Pullbacks: oben f*E → E, unten A → B mit f; links p_f, rechts p, in der Mitte Aᵀ."""
    ax.set_xlim(0, 1), ax.set_ylim(0, 1), ax.axis("off")
    knoten = {(0.12, 0.8): "f*E", (0.88, 0.8): "E", (0.12, 0.2): "V", (0.88, 0.2): "W"}
    for (x, y), text in knoten.items():
        ax.text(x, y, text, ha="center", va="center", fontsize=12, fontweight="bold", color=TINTE, zorder=5,
                bbox=dict(facecolor="white", edgecolor=GRAU, boxstyle="round,pad=0.35"))
    pfeil = dict(arrowstyle="-|>", color=GRAU, linewidth=1.4, shrinkA=8, shrinkB=8)
    ax.annotate("", xy=(0.8, 0.8), xytext=(0.2, 0.8), arrowprops=pfeil)
    ax.annotate("", xy=(0.8, 0.2), xytext=(0.2, 0.2), arrowprops=pfeil)
    ax.annotate("", xy=(0.12, 0.27), xytext=(0.12, 0.73), arrowprops=pfeil)
    ax.annotate("", xy=(0.88, 0.27), xytext=(0.88, 0.73), arrowprops=pfeil)
    ax.text(0.5, 0.86, "Kovektor α bleibt derselbe", ha="center", va="bottom", fontsize=9, color=TINTE)
    ax.text(0.5, 0.14, f"A = {bilinear._matrix(a)}", ha="center", va="top", fontsize=9.5, color=ORANGE_DUNKEL)
    ax.text(0.06, 0.5, "p_f", ha="right", va="center", fontsize=9.5, color=TINTE)
    ax.text(0.94, 0.5, "p", ha="left", va="center", fontsize=9.5, color=TINTE)
    ax.text(0.5, 0.5, f"Aᵀ = {bilinear._matrix(a.T)}\nPullback eines Kovektors", ha="center", va="center", fontsize=9.5,
            color=BLAU_DUNKEL)
    ax.set_title("Diagramm des Pullbacks", fontsize=10.5, color=TINTE, loc="left")


# ----- Schritt 1: die Tabelle der multilinearen Algebra -----
def _tupel(werte):
    return "(" + ", ".join(_zahl(w) for w in werte) + ")"


def table_figure(u, v, raum, kovektor=(1, 1), matrix=((1, 2), (2, 1)), faktoren=(1, 2, 3)):
    """Links die Tabelle: Zahl der Eingänge (Zeilen) mal Art des Ergebnisses (Spalten); je Feld Name, Abbildung, Beispiel
    und Typ des Tensors. Rechts die Fläche ω(a·u, b·v) für Vielfache der beiden Eingänge: linear in jeder Zeile und
    jeder Spalte, quadratisch auf der Diagonale."""
    u3, v3, w3 = (np.array(x) for x in raum)
    flaeche = bilinear.value(bilinear.FLAECHE, u, v)
    felder = [
        [("Vektor", "ein Element von V", f"u = {_tupel(u)}", "Typ (1, 0)"),
         ("Skalar", "eine Zahl", f"etwa {_zahl(flaeche)}", "Typ (0, 0)")],
        [("Lineare Map", "V → W", f"M·u = {_tupel(np.array(matrix) @ np.array(u))}", "Typ (1, 1)"),
         ("Linearform = Kovektor", "V → ℝ", f"α(u) = {_zahl(np.dot(kovektor, u))}", "Typ (0, 1)")],
        [("Bilineare Map", "V × V → W", f"u × v = {_tupel(np.cross(u3, v3))}", "Typ (1, 2)"),
         ("Bilinearform", "V × V → ℝ", f"g(u, v) = {_zahl(np.dot(u, v))},   ω(u, v) = {_zahl(flaeche)}", "Typ (0, 2)")],
        [("Multilineare Map", "V × … × V → W", f"u × (v × w) = {_tupel(np.cross(u3, np.cross(v3, w3)))}", "Typ (1, k)"),
         ("Multilinearform", "V × … × V → ℝ", f"det(u, v, w) = {_zahl(round(np.linalg.det(np.array(raum, float))))}", "Typ (0, k)")],
    ]
    zeilen = [("0 Eingänge", ""), ("1 Eingang", "linear"), ("2 Eingänge", "bilinear"), ("k Eingänge", "multilinear")]
    fig = plt.figure(figsize=(13.5, 4.9))
    gs = fig.add_gridspec(1, 2, width_ratios=[3.0, 1], wspace=0.1, left=0.01, right=0.97, top=0.88, bottom=0.07)
    ax = fig.add_subplot(gs[0])
    breite, hoehe, links = 4.3, 1.0, (2.0, 6.6)
    for x, kopf, farbe in zip(links, ["Ergebnis: ein Vektor (Map)", "Ergebnis: eine Zahl (Form)"], [BLAU_DUNKEL, ORANGE_DUNKEL]):
        ax.text(x + breite / 2, 4.95, kopf, ha="center", va="center", fontsize=10.5, color=farbe, fontweight="bold")
    for i, ((kopf, art), paar) in enumerate(zip(zeilen, felder)):
        y = 3.6 - 1.2 * i
        ax.text(0.95, y + hoehe / 2 + (0.14 if art else 0), kopf, ha="center", va="center", fontsize=10.5, color=TINTE, fontweight="bold")
        ax.text(0.95, y + hoehe / 2 - 0.2, art, ha="center", va="center", fontsize=9.5, color=GRAU)
        for x, (name, pfeil, beispiel, typ), hell, rand, dunkel in zip(links, paar, [BLAU_HELL, ORANGE_HELL], [BLAU, ORANGE], [BLAU_DUNKEL, ORANGE_DUNKEL]):
            _feld(ax, (x, y), breite, hoehe, hell, rand)
            ax.text(x + 0.18, y + 0.72, name, ha="left", va="center", fontsize=10.5, color=TINTE, fontweight="bold", zorder=4)
            ax.text(x + breite - 0.18, y + 0.72, pfeil, ha="right", va="center", fontsize=9.5, color=dunkel, zorder=4)
            ax.text(x + 0.18, y + 0.3, beispiel, ha="left", va="center", fontsize=10, color=TINTE, zorder=4)
            ax.text(x + breite - 0.18, y + 0.3, typ, ha="right", va="center", fontsize=9, color=GRAU, zorder=4)
    ax.text(0.1, -0.42, f"Ebene: u = {_tupel(u)}, v = {_tupel(v)}, α = {_tupel(kovektor)}, M = [{' '.join(_zahl(c) for c in matrix[0])}; "
            f"{' '.join(_zahl(c) for c in matrix[1])}].   Raum: u = {_tupel(u3)}, v = {_tupel(v3)}, w = {_tupel(w3)}.   "
            "Jedes Feld ist ein Tensor.", fontsize=9, color=GRAU, ha="left", va="center")
    ax.set_xlim(0, 11.1), ax.set_ylim(-0.7, 5.3)
    _leer(ax)
    ax = fig.add_subplot(gs[1])
    werte = np.array([[bilinear.value(bilinear.FLAECHE, a * np.array(u), b * np.array(v)) for b in faktoren] for a in faktoren])
    nummern = np.where(np.eye(len(faktoren), dtype=bool), 2, 1)
    namen = lambda x: [x if f == 1 else f"{f}{x}" for f in faktoren]
    _raster(ax, nummern, [[_zahl(w) for w in zeile] for zeile in werte], namen("u"), namen("v"), "Bilinear: ω(a·u, b·v) = a·b·ω(u, v)",
            [LEER, BLAU_HELL, GRUEN_HELL], schrift=11,
            fuss="Zeile und Spalte: " + ", ".join(_zahl(w) for w in werte[0]) + " (linear)\nDiagonale: "
                 + ", ".join(_zahl(w) for w in np.diag(werte)) + " (quadratisch)")
    _titel(fig, "Vektoren, Kovektoren, Maps und Forms in einer Tabelle; rechts, was „in jedem Eingang linear“ heißt")
    plt.show()


# ----- Schritt 9: Tensoralgebra -----
def tensor_algebra_figure(u, v, grad=3):
    """Links die Basis von T(V) über der Ebene als Baum: Jede Zeile ist ein Grad, jeder Ast hängt einen Basisvektor an
    (blau a, orange b); grün sind die Koeffizienten von u ⊗ v im Grad 2. Rechts u ⊗ v als Zahlenfeld Tᵢⱼ = uᵢ·vⱼ mit dem
    Skalarprodukt (Diagonale) und der Fläche (Nebendiagonale) als linearen Funktionen der Einträge."""
    alg = quotients.tensor(2, ("a", "b"))
    produkt = alg.vektor(u) * alg.vektor(v)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 4.9), gridspec_kw=dict(width_ratios=[2.2, 1]))
    breite = 2 ** grad
    ort = {w: ((sum(b * 2 ** (k - 1 - i) for i, b in enumerate(w)) + 0.5) * breite / 2 ** k, -k)
           for k in range(grad + 1) for w in alg.basis(k)}
    for w, start in ort.items():
        for i, farbe in enumerate((BLAU, ORANGE)):
            if w + (i,) in ort:
                ax1.plot(*zip(start, ort[w + (i,)]), color=farbe, linewidth=1.6, zorder=1)
    for w, (x, y) in ort.items():
        c = produkt.teile.get(w)
        if c is None:
            ax1.text(x, y, alg.wort(w), ha="center", va="center", fontsize=11 if len(w) < 3 else 10, color=TINTE, zorder=3,
                     bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=HELL, linewidth=1.1))
        else:
            ax1.text(x, y, alg.wort(w) if _zahl(c) == "1" else f"{_zahl(c)}·{alg.wort(w)}", ha="center", va="center", fontsize=11.5,
                     color=GRUEN_DUNKEL, fontweight="bold", zorder=3,
                     bbox=dict(boxstyle="round,pad=0.3", facecolor=GRUEN_HELL, edgecolor=GRUEN, linewidth=1.4))
    for k in range(grad + 1):
        ax1.text(-0.45, -k, f"Grad {k}", ha="right", va="center", fontsize=9.5, color=TINTE)
        ax1.text(breite + 0.45, -k, f"2{str(k).translate(quotients.HOCH)} = {2 ** k}", ha="left", va="center", fontsize=9.5, color=GRAU)
    ax1.plot([], [], color=BLAU, linewidth=1.6, label="a anhängen")
    ax1.plot([], [], color=ORANGE, linewidth=1.6, label="b anhängen")
    ax1.scatter([], [], s=90, marker="s", color=GRUEN_HELL, edgecolors=GRUEN, label=f"u ⊗ v = {produkt}")
    ax1.legend(fontsize=9, loc="upper center", ncol=3, frameon=False, borderaxespad=0.1)
    wort = alg.e(0, 1) * alg.e(1, 0)
    ax1.text(0.5, -0.03, f"Produkt = Hintereinanderschreiben: ab · ba = {wort} (Grad 2 + 2 = 4). Keine Relation: ab ≠ ba.\n"
             f"Grad {grad + 1} hat {2 ** (grad + 1)} Wörter, Grad {grad + 2} hat {2 ** (grad + 2)}, und so weiter.",
             transform=ax1.transAxes, ha="center", va="top", fontsize=9, color=GRAU)
    ax1.set_xlim(-1.5, breite + 1.7), ax1.set_ylim(-grad - 0.45, 0.95)
    _leer(ax1, "Basis von T(V) über der Ebene: alle Wörter aus a und b, im Grad k sind es 2ᵏ")
    t = tensors.outer(u, v)
    texte = [[f"{alg.wort((i, j))}\n{_zahl(u[i])}·{_zahl(v[j]) if v[j] >= 0 else '(' + _zahl(v[j]) + ')'} = {_zahl(t[i, j])}" for j in range(2)]
             for i in range(2)]
    rang = int(np.linalg.matrix_rank(t))
    _raster(ax2, np.array([[1, 2], [2, 1]]), texte, [f"a: u₁ = {_zahl(u[0])}", f"b: u₂ = {_zahl(u[1])}"],
            [f"a: v₁ = {_zahl(v[0])}", f"b: v₂ = {_zahl(v[1])}"], "u ⊗ v als Zahlenfeld: Tᵢⱼ = uᵢ·vⱼ", [LEER, BLAU_HELL, ORANGE_HELL],
            schrift=12, fuss=f"blau: Skalarprodukt T₁₁ + T₂₂ = {_zahl(t[0, 0] + t[1, 1])}\norange: Fläche T₁₂ − T₂₁ = {_zahl(t[0, 1] - t[1, 0])}\n"
            f"beide sind linear in den vier Einträgen\nRang {rang}" + (": jede Zeile ist ein Vielfaches von v" if rang == 1 else ""))
    _titel(fig, f"Tensoralgebra T(V): alle Produkte der Basisvektoren, ohne Relation. u ⊗ v = {produkt} ist ein Element vom Grad 2")
    fig.tight_layout(rect=(0, 0.04, 1, 0.93))
    plt.show()


# ----- Schritt 3: Basiswechsel -----
def _z(c):
    """Zahl mit Dezimalkomma, drei geltenden Stellen und echtem Minuszeichen; −0 wird 0."""
    return de(round(float(c), 10) + 0.0, ".3g").replace("-", "−")


def _reihe(werte):
    return "(" + ", ".join(_z(c) for c in werte) + ")"


def _kl(c):
    return f"({_z(c)})" if c < 0 else _z(c)


def _summe(koeffizienten, symbole):
    """Linearkombination als Text: 0,5e¹ − 0,5e² (der Koeffizient 1 und Glieder mit 0 fallen weg)."""
    text = ""
    for c, symbol in zip(koeffizienten, symbole):
        if abs(c) < 1e-12:
            continue
        betrag = "" if abs(abs(c) - 1) < 1e-12 else _z(abs(c))
        text += (("−" if c < 0 else "") if not text else (" − " if c < 0 else " + ")) + betrag + symbol
    return text or "0"


def _matrix(ax, x, y, m, spalte=0.62, zeile=0.34, schrift=10.5):
    """Kleine Matrix mit eckigen Klammern, linke Mitte bei (x, y). Gibt den rechten Rand zurück."""
    m = np.asarray(m)
    rechts = x + 0.2 + m.shape[1] * spalte
    for i, reihe in enumerate(m):
        for j, c in enumerate(reihe):
            ax.text(x + 0.1 + (j + 0.5) * spalte, y + zeile * ((m.shape[0] - 1) / 2 - i), _z(c), fontsize=schrift, color=TINTE,
                    ha="center", va="center", zorder=5)
    hoehe = zeile * m.shape[0] / 2 + 0.06
    for rand, haken in ((x, 0.09), (rechts, -0.09)):
        ax.plot([rand + haken, rand, rand, rand + haken], [y + hoehe, y + hoehe, y - hoehe, y - hoehe], color=TINTE, linewidth=1.1, zorder=5)
    return rechts


def _passend(ax, x, y, text, breite, schrift, **kw):
    """Text links bei (x, y); die Schrift schrumpft, bis er in die Breite passt (Achse mit festen Grenzen und fester Lage)."""
    renderer, zurueck = ax.figure.canvas.get_renderer(), ax.transData.inverted()
    zeile = ax.text(x, y, text, fontsize=schrift, va="center", zorder=5, **kw)
    while schrift > 7:
        box = zeile.get_window_extent(renderer)
        if zurueck.transform((box.x1, 0))[0] - zurueck.transform((box.x0, 0))[0] <= breite:
            break
        schrift -= 0.5
        zeile.set_fontsize(schrift)


def basis_change_figure(v, alpha, a, m, g=((1, 0), (0, 1))):
    """Schema des Basiswechsels: Zeilen Vektorraum V und Dualraum V*, Spalten alte und neue Basis. Je Zeile die Basis und
    die Komponenten mit ihrer Umrechnung: orange kovariant (mit F = A), blau kontravariant (mit B = A⁻¹), grün, was
    gleich bleibt. Unten die Regel für mehr Indizes an einer linearen Abbildung m und einer Bilinearform g."""
    w = tensors.basis_change(v, alpha, a, m, g)
    f, b, neu = w["f"], w["b"], w["neu"]
    e, et = [r"$e_1$", r"$e_2$"], [r"$\tilde{e}_1$", r"$\tilde{e}_2$"]
    d, dt = [r"$e^1$", r"$e^2$"], [r"$\tilde{e}^{\,1}$", r"$\tilde{e}^{\,2}$"]
    fig = plt.figure(figsize=(13.5, 8.4))
    ax = fig.add_axes([0.005, 0.01, 0.99, 0.93])
    ax.set_xlim(0, 14.2), ax.set_ylim(0, 9.3)
    _leer(ax)
    alt_x, alt_b, neu_x, neu_b = 2.5, 3.8, 9.5, 4.5
    mitte = (alt_x + alt_b + neu_x) / 2
    for x, text, fett in ((alt_x + alt_b / 2, "alte Basis", True), (mitte, "Umrechnung", False), (neu_x + neu_b / 2, "neue Basis", True)):
        ax.text(x, 7.92, text, fontsize=11.5 if fett else 10.5, fontweight="bold" if fett else "normal", color=TINTE if fett else GRAU,
                ha="center", va="center")
    for x, name, matrix, farbe, worte, einzug in ((0.15, "F = A =", f, ORANGE_DUNKEL, "forward: Die Spalten sind die neuen Basisvektoren.", 1.0),
                                                 (7.2, "B = A⁻¹ =", b, BLAU_DUNKEL, "backward: Die Zeilen sind die neue Dualbasis.", 1.22)):
        ax.text(x, 8.75, name, fontsize=11, color=farbe, fontweight="bold", va="center")
        rechts = _matrix(ax, x + einzug, 8.75, matrix)
        ax.text(rechts + 0.25, 8.75, worte, fontsize=9.5, color=farbe, va="center")
    bahnen = [
        (7.05, "kovariant", "Basisvektoren", r"$e_i$", ",   ".join(e), r"$\tilde{e}_j$",
         f"{et[0]} = {_summe(f[:, 0], e)},   {et[1]} = {_summe(f[:, 1], e)}", r"$\tilde{e}_j = F^i{}_j\,e_i$", "die Spalten von F"),
        (5.95, "kontravariant", "Vektorkomponenten", r"$v^i$", _reihe(w["v"]), r"$\tilde{v}^{\,j}$", _reihe(neu["v"]),
         r"$\tilde{v}^{\,j} = B^j{}_i\,v^i$", r"als Spalte:  $\tilde{v} = B\,v$"),
        (4.15, "kovariant", "Kovektorkomponenten", r"$\alpha_i$", _reihe(w["alpha"]), r"$\tilde{\alpha}_j$", _reihe(neu["alpha"]),
         r"$\tilde{\alpha}_j = \alpha_i\,F^i{}_j$", r"als Zeile:  $\tilde{\alpha} = \alpha\,F$"),
        (3.05, "kontravariant", "Dualbasis", r"$e^i$", ",   ".join(d), r"$\tilde{e}^{\,j}$",
         f"{dt[0]} = {_summe(b[0], d)},   {dt[1]} = {_summe(b[1], d)}", r"$\tilde{e}^{\,j} = B^j{}_i\,e^i$", "die Zeilen von B"),
    ]
    for y, art, name, symbol, wert, symbol_neu, wert_neu, regel, worte in bahnen:
        hell, rand, dunkel = (ORANGE_HELL, ORANGE, ORANGE_DUNKEL) if art == "kovariant" else (BLAU_HELL, BLAU, BLAU_DUNKEL)
        for x, breite, sym, inhalt in ((alt_x, alt_b, symbol, wert), (neu_x, neu_b, symbol_neu, wert_neu)):
            _feld(ax, (x, y - 0.45), breite, 0.9, hell, rand)
            ax.text(x + 0.18, y + 0.2, f"{name} {sym}", fontsize=9.5, color=TINTE, va="center", zorder=5)
            ax.text(x + breite - 0.15, y + 0.2, art, fontsize=9, color=dunkel, fontweight="bold", ha="right", va="center", zorder=5)
            _passend(ax, x + 0.18, y - 0.18, inhalt, breite - 0.36, 11.5, color=TINTE)
        _pfeil(ax, (alt_x + alt_b + 0.12, y - 0.04), (neu_x - 0.12, y - 0.04), rand, breite=2.0)
        ax.text(mitte, y + 0.24, regel, fontsize=12, color=TINTE, ha="center", va="center", zorder=5)
        ax.text(mitte, y - 0.3, worte, fontsize=9, color=dunkel, ha="center", va="center", zorder=5)
    _feld(ax, (alt_x, 4.76), neu_x + neu_b - alt_x, 0.58, GRUEN_HELL, GRUEN, linie=1.1)
    paar = lambda al, ve: " + ".join(f"{_kl(x)}·{_kl(y)}" for x, y in zip(al, ve))
    ax.text(alt_x + 0.18, 5.05, rf"$\alpha_i v^i$ = {paar(w['alpha'], w['v'])} = {_z(w['paarung'][0])}", fontsize=10.5, color=TINTE, va="center", zorder=5)
    ax.text(mitte, 5.05, "α(v) bleibt", fontsize=10.5, color=GRUEN_DUNKEL, fontweight="bold", ha="center", va="center", zorder=5)
    ax.text(neu_x + 0.18, 5.05, rf"$\tilde{{\alpha}}_j \tilde{{v}}^{{\,j}}$ = {paar(neu['alpha'], neu['v'])} = {_z(w['paarung'][1])}", fontsize=10.5,
            color=TINTE, va="center", zorder=5)
    for y, titel, zusatz, formel, alt_text, neu_text in (
            (7.3, "Vektorraum V", "Vektoren", r"$v = v^i e_i$", _summe(w["v"], e), _summe(neu["v"], et)),
            (4.4, r"Dualraum $V^{\ast}$", "Linearformen V → ℝ", r"$\alpha = \alpha_i e^i$", _summe(w["alpha"], d), _summe(neu["alpha"], dt))):
        ax.text(0.15, y, titel, fontsize=11.5, fontweight="bold", color=TINTE, va="center")
        ax.text(0.15, y - 0.36, zusatz, fontsize=9, color=GRAU, va="center")
        ax.text(0.15, y - 0.76, formel, fontsize=11.5, color=TINTE, va="center")
        ax.text(0.15, y - 1.16, alt_text, fontsize=10, color=GRUEN_DUNKEL, va="center")
        ax.text(0.15, y - 1.5, "= " + neu_text, fontsize=10, color=GRUEN_DUNKEL, va="center")
    ax.text(0.15, 1.95, "Mehr Indizes", fontsize=11.5, fontweight="bold", color=TINTE, va="center")
    ax.text(0.15, 1.55, "je oberer Index ein B", fontsize=9.5, color=BLAU_DUNKEL, va="center")
    ax.text(0.15, 1.22, "je unterer Index ein F", fontsize=9.5, color=ORANGE_DUNKEL, va="center")
    kaesten = [
        (alt_x, "Lineare Abbildung, Typ (1, 1)", r"$\tilde{M}^i{}_j = B^i{}_k\,M^k{}_l\,F^l{}_j$", "M =", w["m"], "B·M·F =", neu["m"],
         rf"Spur $M^i{{}}_i$:  {_z(w['spur'][0])} → {_z(w['spur'][1])}, bleibt", ""),
        (8.4, "Bilinearform, Typ (0, 2)", r"$\tilde{g}_{ij} = F^k{}_i\,F^l{}_j\,g_{kl}$", "g =", w["g"], r"F$^{\mathrm{T}}$·g·F =", neu["g"],
         f"g(v, v):  {_z(w['quadrat'][0])} → {_z(w['quadrat'][1])}, bleibt",
         rf"Summe $g_{{ii}}$:  {_z(w['diagonale'][0])} → {_z(w['diagonale'][1])}, keine Kontraktion"),
    ]
    for x, titel, formel, name, alt_m, name_neu, neu_m, bleibt, bleibt_nicht in kaesten:
        _feld(ax, (x, 0.5), 5.6, 1.78, LEER, GRAU, linie=1.0)
        ax.text(x + 0.18, 2.0, titel, fontsize=10, fontweight="bold", color=TINTE, va="center", zorder=5)
        ax.text(x + 5.42, 2.0, formel, fontsize=11.5, color=TINTE, ha="right", va="center", zorder=5)
        ax.text(x + 0.18, 1.38, name, fontsize=10.5, color=TINTE, va="center", zorder=5)
        rechts = _matrix(ax, x + 0.7, 1.38, alt_m, spalte=0.52)
        ax.text(rechts + 0.22, 1.38, "→", fontsize=13, color=GRAU, va="center", zorder=5)
        ax.text(rechts + 0.72, 1.38, name_neu, fontsize=10.5, color=TINTE, va="center", zorder=5)
        _matrix(ax, rechts + 1.9, 1.38, neu_m, spalte=0.52)
        ax.text(x + 0.18, 0.76, bleibt, fontsize=9.5, color=GRUEN_DUNKEL, va="center", zorder=5)
        if bleibt_nicht:
            ax.text(x + 5.42, 0.76, bleibt_nicht, fontsize=9.5, color=GRAU, ha="right", va="center", zorder=5)
    for x, text, farbe in ((alt_x, "orange: kovariant, rechnet mit F um wie die Basisvektoren", ORANGE_DUNKEL),
                           (7.25, "blau: kontravariant, rechnet mit B = F⁻¹ um", BLAU_DUNKEL),
                           (10.95, "grün: bleibt gleich, weil B·F = 1", GRUEN_DUNKEL)):
        ax.text(x, 0.2, text, fontsize=9, color=farbe, va="center")
    _titel(fig, "Basiswechsel: Basisvektoren und Kovektorkomponenten rechnen mit F um, Vektorkomponenten und Dualbasis mit B = F⁻¹")
    plt.show()


SKIZZE_ROT, SKIZZE_GELB, SKIZZE_GRUEN, SKIZZE_VIOLETT = "#e03131", "#dd9a00", "#2f9e44", "#b04ad6"     # Farben der Handskizze


def _weg(ax, punkte, farbe, breite=1.8):
    """Linienzug mit Pfeilspitze am letzten Punkt."""
    xs, ys = zip(*punkte[:-1])
    ax.plot(xs, ys, color=farbe, linewidth=breite, solid_capstyle="round", solid_joinstyle="round", zorder=4)
    _pfeil(ax, punkte[-2], punkte[-1], farbe, breite=breite, z=4)


def basis_sketch_figure():
    """Der Basiswechsel als Skizze nur mit Symbolen, in der Anordnung einer Handskizze: Zeilen Vector Space V und Dual
    Space V*, Spalten Old Basis und New Basis. Blau die Komponenten, rot die Basen, gelb ihr Verhalten, grün die Regeln
    der Umrechnung (forward mit F, backward mit B = F⁻¹), violett lineare Abbildung, Metrik, Linear- und Bilinearform."""
    fig = plt.figure(figsize=(13.5, 7.7))
    ax = fig.add_axes([0.005, 0.01, 0.99, 0.93])
    ax.set_xlim(1.4, 15.2), ax.set_ylim(8.45, 0.1)                          # y läuft nach unten, wie auf dem Blatt
    _leer(ax)
    wort = lambda x, y, text, farbe, schrift=12.5, **kw: ax.text(x, y, text, color=farbe, fontsize=schrift, ha=kw.pop("ha", "center"),
                                                                va="center", zorder=5, **kw)
    alt_k, alt_b, neu_k, neu_b, luecke = 5.0, 6.9, 10.2, 12.2, 8.55      # Spalten: Komponente und Basis, alt und neu
    for x, text in (((alt_k + alt_b) / 2, "Old Basis"), ((neu_k + neu_b) / 2, "New Basis")):
        wort(x, 0.55, text, TINTE, 21)
    for y, zeilen in ((2.05, ("Vector", "Space", "$V$")), (4.95, ("Dual", "Space", r"$V^{\ast}$"))):
        for k, text in enumerate(zeilen):
            wort(2.55, y + 0.56 * k, text, TINTE, 17)
    wort(2.55, 6.6, r"= linear forms $V \to \mathbb{R}$", SKIZZE_VIOLETT, 10.5)
    reihen = [
        (1.95, (r"$v^i$", r"$\tilde{v}^{\,j}$"), ("Vector", "Component"), "Contravariant", (r"$e_i$", r"$\tilde{e}_j$"), ("Basis", "Vector"), "Covariant",
         r"$\tilde{v}^{\,j} = B^j{}_i\,v^i$"),
        (4.95, (r"$\alpha_i$", r"$\tilde{\alpha}_j$"), ("Co-Vector", "Component"), "Covariant", (r"$e^i$", r"$\tilde{e}^{\,j}$"), ("Dual Basis", "Vector"),
         "Contravariant", r"$\tilde{\alpha}_j = \alpha_i\,F^i{}_j$"),
    ]
    for y, komponente, name_k, art_k, basis, name_b, art_b, regel in reihen:
        for x_k, x_b, sym_k, sym_b in ((alt_k, alt_b, komponente[0], basis[0]), (neu_k, neu_b, komponente[1], basis[1])):
            for x, symbol, name, art, farbe in ((x_k, sym_k, name_k, art_k, BLAU), (x_b, sym_b, name_b, art_b, SKIZZE_ROT)):
                wort(x, y, symbol, farbe, 24)
                wort(x, y + 0.62, name[0], farbe)
                wort(x, y + 0.98, name[1], farbe)
                wort(x, y + 1.4, art, SKIZZE_GELB, fontweight="bold")
        wort(luecke, y - 0.08, regel, SKIZZE_GRUEN, 14)                    # Regel für die Komponenten, in der Lücke
        _pfeil(ax, (luecke - 0.8, y + 0.28), (luecke + 0.8, y + 0.28), SKIZZE_GRUEN, breite=1.8, z=4)
    # forward: alte Basisvektoren → neue, oben herum
    _weg(ax, [(alt_b, 1.62), (alt_b, 1.36), (neu_b, 1.36), (neu_b, 1.64)], SKIZZE_GRUEN)
    wort((alt_b + neu_b) / 2, 1.06, r"$\tilde{e}_j = F^i{}_j\,e_i$    (forward transform, for covariant)", SKIZZE_GRUEN, 13.5)
    # backward: neue Basisvektoren → alte, unter der Zeile
    _weg(ax, [(neu_b, 3.55), (neu_b, 3.72), (alt_b, 3.72), (alt_b, 3.52)], SKIZZE_GRUEN)
    wort((alt_b + neu_b) / 2, 3.98, r"$e_i = B^j{}_i\,\tilde{e}_j$    (backward transform, $B = F^{-1}$)", SKIZZE_GRUEN, 13.5)
    # Dualbasis: alt → neu mit B, über der unteren Zeile
    _weg(ax, [(alt_b, 4.6), (alt_b, 4.32), (neu_b, 4.32), (neu_b, 4.62)], SKIZZE_GRUEN)
    wort(neu_b + 0.25, 4.02, r"$\tilde{e}^{\,j} = B^j{}_i\,e^i$", SKIZZE_GRUEN, 13.5, ha="left")
    # violett: Abbildungen und Formen
    wort(1.6, 0.5, r"Linear Map $L^i{}_k$", SKIZZE_VIOLETT, 13.5, ha="left")
    wort(1.6, 0.88, "(moves vectors within", SKIZZE_VIOLETT, 10.5, ha="left")
    wort(1.6, 1.18, r"one basis)   $V \to V$", SKIZZE_VIOLETT, 10.5, ha="left")
    ax.add_patch(FancyArrowPatch((3.75, 2.75), (4.4, 4.9), arrowstyle="-|>", mutation_scale=14, linewidth=1.8, color=SKIZZE_VIOLETT, zorder=4,
                                 shrinkA=0, shrinkB=0, connectionstyle="arc3,rad=0.45"))
    wort(2.95, 3.72, "Metric $g$", SKIZZE_VIOLETT, 12)
    wort(2.95, 4.08, r"$v_i = g_{ij}\,v^j$", SKIZZE_VIOLETT, 12)
    wort(1.9, 7.3, r"$\tilde{L}^i{}_j = B^i{}_k\,L^k{}_l\,F^l{}_j$", SKIZZE_VIOLETT, 15, ha="left")
    wort(1.9, 7.78, "Get linear map in new basis from linear map in old basis", SKIZZE_VIOLETT, 12, ha="left")
    ax.plot([7.45, 7.45], [7.0, 8.25], color=SKIZZE_VIOLETT, linewidth=1.8, zorder=4)
    for y, text in ((7.2, "Linear Form: 1 vector input → number, e.g. temperature change along a step ($df$)"),
                    (7.62, "Bilinear Form: 2 vector inputs → number, e.g. scalar product (gives length and angle)"),
                    (8.06, r"$\tilde{g}_{ij} = F^k{}_i\,F^l{}_j\,g_{kl}$    (bilinear form in the new basis)")):
        wort(7.75, y, text, SKIZZE_VIOLETT, 11.5, ha="left")
    _titel(fig, "Basiswechsel als Skizze: forward mit F für alles Kovariante, backward mit B = F⁻¹ für alles Kontravariante")
    plt.show()


