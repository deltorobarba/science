"""Notebook lie: Abbildungen (Kreis U(1) mit Tangente und Exponentialabbildung, Tafel Lie-Algebra, Lie-Gruppe und
diskrete Gruppe je Teil des Notebooks, Drehung aus kleinen Schritten und Exponentialreihe, Schleife und Klammer, BCH
und Trotter, SU(2) über SO(3), Oszillator mit Zeitentwicklung als Drehung, drei Gatter auf Orts- und
Impulsverteilung, Clock und Shift, Leiter der Grade).

Farben: Blau = erste Sorte (X, exakt, auf der Gruppe), Orange = zweite Sorte (Y oder Z, Näherung, Lie-Algebra),
Grün = Hervorhebung (Klammer, Lücke, Exponentialabbildung), Violett = diskrete Gruppe, Grau = Hilfslinien.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from scipy.linalg import expm

import brackets
import oscillator
import qho
import rotations
import su2
import weyl
from brackets import de

BLAU, ORANGE, GRUEN, TINTE, GRAU = "#257de0", "#f47230", "#00b894", "#1a2028", "#56616f"
HELL, LEER = "#d9dee4", "#eef1f4"
BLAU_HELL, ORANGE_HELL, GRUEN_HELL = "#d6e6f9", "#fde0d1", "#c9f0e6"
VIOLETT = "#8e6bd8"
BLAU_DUNKEL, ORANGE_DUNKEL, GRUEN_DUNKEL = "#1558a8", "#c2410c", "#008f72"      # für Schrift auf hellem Grund
VIOLETT_HELL, VIOLETT_DUNKEL = "#e6defa", "#5b3fb0"
HOCH = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
TIEF = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def _achse(ax, titel, x, y):
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
    ax.set_xlabel(x), ax.set_ylabel(y)
    ax.grid(True, color=HELL, linewidth=0.6)
    ax.set_axisbelow(True)
    for seite in ("top", "right"):
        ax.spines[seite].set_visible(False)


def _titel(fig, text):
    fig.suptitle(text, fontsize=11, color=TINTE, x=0.01, ha="left")


def _raster(ax, nummern, texte, zeilen, spalten, titel, farben, schrift=8.5, x="", y=""):
    """Tafel als Raster: Farbe je Zelle aus nummern, Text je Zelle aus texte."""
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


def _ebene(n):
    """Zwei Einheitsvektoren senkrecht zum Einheitsvektor n und zueinander."""
    hilf = np.array([0.0, 0.0, 1.0]) if abs(n[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = np.cross(hilf, n)
    e1 = e1 / np.linalg.norm(e1)
    return e1, np.cross(n, e1)


# ----- Schritt 1: Kreis, Tangente, Exponentialabbildung; Übersicht als Tafel -----
def _pfeil(ax, start, ende, farbe, breite=2.2, kopf=14, z=6, **kw):
    ax.add_patch(FancyArrowPatch(start, ende, arrowstyle="-|>", mutation_scale=kopf, linewidth=breite, color=farbe, zorder=z,
                                 shrinkA=0, shrinkB=0, **kw))


def _kreisbild(ax, titel, grenzen=(-1.55, 2.45, -1.6, 1.95), tangente=True):
    """Komplexe Ebene mit dem Einheitskreis (Lie-Gruppe U(1), blau), der Tangente im Punkt 1 (Lie-Algebra, orange) und
    der Identität 1."""
    x0, x1, y0, y1 = grenzen
    t = np.linspace(0, 2 * np.pi, 240)
    ax.plot([x0 + 0.1, x1 - 0.1], [0, 0], color=HELL, linewidth=1.0, zorder=1)
    ax.plot([0, 0], [y0 + 0.1, y1 - 0.1], color=HELL, linewidth=1.0, zorder=1)
    if tangente:
        ax.text(x1 - 0.08, -0.05, "Re", color=GRAU, fontsize=8, ha="right", va="top")
        ax.text(0.06, y1 - 0.1, "Im", color=GRAU, fontsize=8, ha="left", va="top")
    ax.plot(np.cos(t), np.sin(t), color=BLAU, linewidth=2.6, alpha=0.42, zorder=2)
    if tangente:
        ax.plot([1, 1], [y0 + 0.1, y1 - 0.1], color=ORANGE, linewidth=2.4, alpha=0.42, zorder=2)
    ax.scatter([1], [0], color=TINTE, s=54, zorder=9)
    ax.set_xlim(x0, x1), ax.set_ylim(y0, y1)
    ax.set_aspect("equal"), ax.set_axis_off()
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")


def _kreisbogen(ax, von, bis, farbe, breite=4.0, z=5):
    """Bogen auf dem Einheitskreis vom Winkel von bis zum Winkel bis (Radiant), mit Pfeilspitze am Ende."""
    spitze = 0.13 if bis > von else -0.13
    w = np.linspace(von, bis - spitze, 80)
    ax.plot(np.cos(w), np.sin(w), color=farbe, linewidth=breite, solid_capstyle="butt", zorder=z)
    _pfeil(ax, (np.cos(bis - 1.2 * spitze), np.sin(bis - 1.2 * spitze)), (np.cos(bis), np.sin(bis)), farbe, breite=0, kopf=19, z=z + 1)


def _aufwickeln(ax, winkel, farbe=GRUEN, breite=1.8):
    """Pfeil der Exponentialabbildung vom Punkt 1 + i·winkel der Tangente zum Punkt e^(i·winkel) des Kreises. Der Weg
    ist die Kreisevolvente: der Endpunkt eines Fadens der Länge winkel, der sich um den Kreis legt."""
    s = np.linspace(0.06 * winkel, 0.9 * winkel, 60)
    weg = np.exp(1j * s) * (1 + 1j * (winkel - s))
    ax.plot(weg.real, weg.imag, color=farbe, linewidth=breite, zorder=6)
    ende = np.exp(1j * 0.97 * winkel) * (1 + 1j * 0.03 * winkel)
    _pfeil(ax, (weg.real[-1], weg.imag[-1]), (ende.real, ende.imag), farbe, breite=0, kopf=13, z=7)
    return weg[len(weg) // 2]


def circle_figure(grad=60, d=8, alpha_grad=35, beta_grad=50):
    """Der Kreis U(1) als kleinste Lie-Gruppe. Links: die Tangente im Punkt 1 ist die Lie-Algebra, die
    Exponentialabbildung schickt iθ auf e^(iθ); Erzeuger und Bogen haben dieselbe Länge θ. Mitte: Die Summe iα + iβ in
    der Algebra wird das Produkt e^(iα)·e^(iβ) in der Gruppe. Rechts: Die Gerade ist zweimal um den Kreis gelegt; die
    Gitterpunkte θ = 2πk/d fallen auf die d-ten Einheitswurzeln, die endliche Gruppe Z_d."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.5, 5.0))
    theta, alpha, beta = np.radians(grad), np.radians(alpha_grad), np.radians(beta_grad)

    _kreisbild(a, "Lie-Algebra: Tangente an die Gruppe im Punkt 1")
    for k in range(-5, 8):                                            # gleiche Teilung auf Gerade und Kreis: je 0,25
        ax_w = 0.25 * k
        a.plot([0.95, 1.05], [ax_w, ax_w], color=ORANGE, linewidth=1.0, alpha=0.7, zorder=3)
        a.plot([0.95 * np.cos(ax_w), 1.05 * np.cos(ax_w)], [0.95 * np.sin(ax_w), 1.05 * np.sin(ax_w)], color=BLAU, linewidth=1.0,
               alpha=0.7, zorder=3)
    a.plot([0, np.cos(theta)], [0, np.sin(theta)], color=GRAU, linewidth=1.0, zorder=3)
    a.plot([0, 1], [0, 0], color=GRAU, linewidth=1.0, zorder=3)
    w = np.linspace(0, theta, 30)
    a.plot(0.3 * np.cos(w), 0.3 * np.sin(w), color=GRAU, linewidth=1.0, zorder=3)
    a.text(0.42 * np.cos(theta / 2), 0.42 * np.sin(theta / 2), "θ", color=GRAU, fontsize=10, ha="center", va="center")
    _pfeil(a, (1, 0), (1, theta), ORANGE, breite=3.4, kopf=17)
    _kreisbogen(a, 0, theta, BLAU)
    a.scatter([np.cos(theta)], [np.sin(theta)], color=BLAU, s=54, zorder=9)
    a.scatter([1], [theta], color=ORANGE, s=40, zorder=9)
    mitte = _aufwickeln(a, theta)
    a.text(mitte.real + 0.04, mitte.imag + 0.1, "exp", color=GRUEN_DUNKEL, fontsize=11, fontweight="bold", ha="center", va="bottom")
    a.text(1.1, theta, r"Erzeuger $i\theta$", color=ORANGE_DUNKEL, fontsize=10.5, fontweight="bold", ha="left", va="center")
    a.text(1.1, theta / 2, "Länge θ", color=ORANGE_DUNKEL, fontsize=9, ha="left", va="center")
    a.text(np.cos(theta) - 0.1, np.sin(theta) + 0.1, r"$e^{i\theta}$", color=BLAU_DUNKEL, fontsize=12.5, fontweight="bold", ha="right",
           va="bottom")
    a.text(0.72 * np.cos(theta / 2), 0.72 * np.sin(theta / 2), "Bogen θ", color=BLAU_DUNKEL, fontsize=9, ha="center", va="center",
           rotation=np.degrees(theta / 2) - 90)
    a.text(1.1, -0.16, "Identität 1", color=TINTE, fontsize=9.5, ha="left", va="center")
    a.text(-1.5, 1.74, "Lie-Gruppe U(1)", color=BLAU_DUNKEL, fontsize=11.5, fontweight="bold", ha="left", va="center")
    a.text(-1.5, 1.48, "Kreis |z| = 1: gekrümmt", color=GRAU, fontsize=9, ha="left", va="center")
    a.text(1.1, -1.1, "Lie-Algebra u(1)", color=ORANGE_DUNKEL, fontsize=11.5, fontweight="bold", ha="left", va="center")
    a.text(1.1, -1.36, "Tangente: gerade", color=GRAU, fontsize=9, ha="left", va="center")

    _kreisbild(b, "Vereinfachung: addieren statt multiplizieren")
    _pfeil(b, (1, 0), (1, alpha), ORANGE, breite=3.4, kopf=17)
    _pfeil(b, (1, alpha), (1, alpha + beta), ORANGE, breite=3.4, kopf=17)
    _kreisbogen(b, 0, alpha, BLAU)
    _kreisbogen(b, alpha, alpha + beta, BLAU)
    b.scatter([np.cos(alpha), np.cos(alpha + beta)], [np.sin(alpha), np.sin(alpha + beta)], color=BLAU, s=54, zorder=9)
    b.scatter([1, 1], [alpha, alpha + beta], color=ORANGE, s=40, zorder=9)
    for hoehe in (alpha, alpha + beta):
        _aufwickeln(b, hoehe, breite=1.5)
    b.text(1.1, alpha / 2, r"$i\alpha$", color=ORANGE_DUNKEL, fontsize=11.5, ha="left", va="center")
    b.text(1.1, alpha + beta / 2, r"$i\beta$", color=ORANGE_DUNKEL, fontsize=11.5, ha="left", va="center")
    b.text(1.1, alpha + beta + 0.04, r"$i\alpha + i\beta$", color=ORANGE_DUNKEL, fontsize=11.5, ha="left", va="center")
    b.text(0.78 * np.cos(alpha / 2), 0.78 * np.sin(alpha / 2), "α", color=BLAU_DUNKEL, fontsize=10.5, ha="center", va="center")
    b.text(0.78 * np.cos(alpha + beta / 2), 0.78 * np.sin(alpha + beta / 2), "β", color=BLAU_DUNKEL, fontsize=10.5, ha="center",
           va="center")
    b.text(np.cos(alpha + beta) - 0.1, np.sin(alpha + beta) + 0.1, r"$e^{i\alpha} \cdot e^{i\beta}$", color=BLAU_DUNKEL, fontsize=12,
           ha="right", va="bottom")
    b.text(1.1, -0.16, "Identität 1", color=TINTE, fontsize=9.5, ha="left", va="center")
    b.text(-1.5, 1.74, "Gruppe: Produkt", color=BLAU_DUNKEL, fontsize=11.5, fontweight="bold", ha="left", va="center")
    b.text(-1.5, 1.48, "Bögen hintereinander", color=GRAU, fontsize=9, ha="left", va="center")
    b.text(1.1, -1.1, "Algebra: Summe", color=ORANGE_DUNKEL, fontsize=11.5, fontweight="bold", ha="left", va="center")
    b.text(1.1, -1.36, "Erzeuger aneinander", color=GRAU, fontsize=9, ha="left", va="center")
    b.text(-1.5, -1.42, r"$e^{i\alpha + i\beta} = e^{i\alpha} \cdot e^{i\beta}$", color=TINTE, fontsize=11, ha="left", va="center")

    _kreisbild(c, f"Gitter in der Algebra: endliche Gruppe ℤ{str(d).translate(TIEF)} im Kreis", (-2.31, 2.31, -2.1, 2.0), tangente=False)
    radius = lambda t: 1.36 + 0.18 * t / (2 * np.pi)                  # die Gerade iθ, zweimal um den Kreis gelegt
    t = np.linspace(-2 * np.pi, 2 * np.pi, 600)
    c.plot(radius(t) * np.cos(t), radius(t) * np.sin(t), color=ORANGE, linewidth=2.2, alpha=0.6, zorder=3)
    gitter = 2 * np.pi * np.arange(-d, d + 1) / d
    for k in range(d):
        winkel = 2 * np.pi * k / d
        aussen = radius(winkel) if k else radius(2 * np.pi)
        richtung = np.array([np.cos(winkel), np.sin(winkel)])
        c.plot(*zip(1.07 * richtung, aussen * richtung), color=GRUEN, linewidth=1.2, zorder=2)
        _pfeil(c, tuple(1.16 * richtung), tuple(1.05 * richtung), GRUEN, breite=0, kopf=9, z=4)
        name = "1" if k == 0 else "ζ" if k == 1 else "ζ" + str(k).translate(HOCH)
        if d <= 16:
            c.text(*(0.8 * richtung), name, color=BLAU_DUNKEL, fontsize=9.5, ha="center", va="center")
    c.scatter(np.cos(gitter[d:2 * d]), np.sin(gitter[d:2 * d]), color=BLAU, s=46, zorder=8)
    c.scatter(radius(gitter) * np.cos(gitter), radius(gitter) * np.sin(gitter), color=ORANGE, s=24, zorder=8)
    c.text(2.2, 0.36, "−2πi, 0, 2πi:", color=ORANGE_DUNKEL, fontsize=8.6, ha="right", va="center")
    c.text(2.2, 0.14, "alle auf 1", color=GRAU, fontsize=8.6, ha="right", va="center")
    c.text(-2.26, 1.84, "Lie-Algebra: Gerade iθ,", color=ORANGE_DUNKEL, fontsize=10, fontweight="bold", ha="left", va="center")
    c.text(-2.26, 1.6, "zweimal um den Kreis gelegt", color=ORANGE_DUNKEL, fontsize=10, fontweight="bold", ha="left", va="center")
    c.text(-2.26, -1.72, f"Gitter θ = 2πk/{d}", color=TINTE, fontsize=9.6, ha="left", va="center")
    c.text(-2.26, -1.96, f"{d} Einheitswurzeln ζᵏ", color=BLAU_DUNKEL, fontsize=9.6, fontweight="bold", ha="left", va="center")
    _titel(fig, "Lie-Gruppe, Lie-Algebra und Exponentialabbildung am Kreis U(1): Die Tangente im Punkt 1 wird auf den Kreis gelegt")
    plt.subplots_adjust(left=0.01, right=0.99, top=0.87, bottom=0.02, wspace=0.03)
    plt.show()


def _zelle(ax, x, y, breite, hoehe, hell, rand, dunkel, name, formel):
    """Kasten der Übersicht: oben der Name (fett, farbig), unten die Formel."""
    ax.add_patch(FancyBboxPatch((x, y - hoehe / 2), breite, hoehe, boxstyle="round,pad=0.02,rounding_size=0.1", facecolor=hell,
                                edgecolor=rand, linewidth=1.3, zorder=2))
    ax.text(x + breite / 2, y + 0.19, name, ha="center", va="center", fontsize=10.8, fontweight="bold", color=dunkel, zorder=4)
    ax.text(x + breite / 2, y - 0.2, formel, ha="center", va="center", fontsize=9.6, color=TINTE, zorder=4)


def scheme_figure():
    """Übersicht als Tafel: je Zeile eine Lie-Algebra (orange, Vektorraum der Erzeuger), die Lie-Gruppe ihrer
    Exponentiale (blau) und die diskrete Gruppe (violett), die bleibt, wenn die Parameter nur Werte auf einem Gitter
    annehmen. Die Zeilen sind die Teile des Notebooks (Kreis, Drehungen, Qubit, Oszillator Grad 1 und Grad 2); unter
    jedem Namen stehen die Titel der Schritte, die dazu gehören."""
    zeilen = [
        ("Exponential Map", "Kreis",
         ("Gerade  u(1)", r"$i\theta$"),
         ("Kreis  U(1)", r"Phase  $e^{i\theta}$"),
         (r"zyklische Gruppe  $\mathbb{Z}_d$", r"$\theta = 2\pi k/d$:  Einheitswurzeln  $\zeta^k$")),
        ("Rotations, Brackets, BCH", "Drehungen",
         ("so(3)", r"$\theta K$,   $K$ antisymmetrisch"),
         ("Drehgruppe  SO(3)", r"Drehmatrix  $R = e^{\theta K}$"),
         ("Drehungen des Würfels", r"$\theta = 90°$ um $x$, $y$, $z$:  24 Drehungen")),
        ("SU(2)", "Qubit",
         ("su(2)", r"$-i\theta\, n \cdot \sigma/2$,   antihermitesch"),
         ("SU(2)", r"Gatter  $U = e^{-i\theta\, n \cdot \sigma/2}$"),
         ("Clifford-Gatter eines Qubits", r"$\theta = 90°$:  24 Gatter bis auf Phase")),
        ("Exponentiation, Clock and Shift", "Oszillator, Grad 1",
         ("Heisenberg-Algebra", r"$-i(qP - pQ)$,   $[Q, P] = i$"),
         ("Heisenberg-Gruppe", r"Verschiebung  $D = e^{-i(qP - pQ)}$"),
         ("Pauli-Gruppe: Shift und Clock", r"$X = e^{-iaP}$,  $Z = e^{iaQ}$,  $a = \sqrt{2\pi/d}$")),
        ("Oscillator, Degrees", "Oszillator, Grad 2",
         ("sp(2n, ℝ)", r"$-iH$,   $H$ quadratisch in $Q$, $P$"),
         ("Sp(2n, ℝ)", r"Gauß-Operation  $e^{-iHt}$:  drehen, quetschen"),
         ("Clifford-Gruppe (bis auf Paulis)", r"$\mathrm{Sp}(2n, \mathbb{Z}_d)$, ganzzahlig:  $H$, $S$, CNOT")),
    ]
    fig, ax = plt.subplots(figsize=(13.5, 6.0))
    fig.subplots_adjust(left=0.005, right=0.995, top=0.93, bottom=0.01)
    ax.set_xlim(0, 14), ax.set_ylim(-0.12, 6.9)
    ax.set_xticks([]), ax.set_yticks([])
    for seite in ax.spines.values():
        seite.set_visible(False)
    spalten, breite, hoehe = [2.25, 6.3, 10.35], 3.45, 0.92
    farben = [(ORANGE_HELL, ORANGE, ORANGE_DUNKEL), (BLAU_HELL, BLAU, BLAU_DUNKEL), (VIOLETT_HELL, VIOLETT, VIOLETT_DUNKEL)]
    koepfe = [("Lie-Algebra", "Vektorraum der Erzeuger: Summe, Klammer [X, Y]"),
              ("Lie-Gruppe", "gekrümmt, stetige Parameter: Produkt"),
              ("diskrete Gruppe", "Parameter nur auf einem Gitter")]
    for x0, (hell, rand, dunkel), (kopf, satz) in zip(spalten, farben, koepfe):
        ax.text(x0 + breite / 2, 6.52, kopf, ha="center", va="center", fontsize=13.5, fontweight="bold", color=dunkel)
        ax.text(x0 + breite / 2, 6.13, satz, ha="center", va="center", fontsize=9.3, color=GRAU)
    for (x0, x1), name, farbe in ((spalten[:2], "exp", GRUEN_DUNKEL), (spalten[1:], "Gitter", VIOLETT_DUNKEL)):
        ax.text((x0 + breite + x1) / 2, 6.52, name, ha="center", va="center", fontsize=11.5, fontweight="bold", color=farbe)
    for nummer, (schritte, thema, *felder) in enumerate(zeilen):
        y = 5.25 - 1.1 * nummer
        ax.text(0.12, y + 0.19, thema, ha="left", va="center", fontsize=10.3, fontweight="bold", color=TINTE)
        ax.text(0.12, y - 0.2, schritte, ha="left", va="center", fontsize=8.6, color=GRAU)
        for x0, (hell, rand, dunkel), (name, formel) in zip(spalten, farben, felder):
            _zelle(ax, x0, y, breite, hoehe, hell, rand, dunkel, name, formel)
        _pfeil(ax, (spalten[0] + breite + 0.1, y), (spalten[1] - 0.1, y), GRUEN_DUNKEL, breite=2.0)
        _pfeil(ax, (spalten[1] + breite + 0.1, y), (spalten[2] - 0.1, y), VIOLETT_DUNKEL, breite=2.0)
    ax.text(0.12, 0.08, "Zeile 1: Alle Elemente vertauschen.   Ab Zeile 2 vertauschen die Erzeuger nicht mehr; ihre Klammer [X, Y] "
            "legt fest, wie sich die Exponentiale multiplizieren (Brackets, BCH).", fontsize=9.3, color=GRAU, va="center")
    _titel(fig, "Dasselbe Schema in jedem Teil: Erzeuger in der Lie-Algebra, Exponential in der Lie-Gruppe, Gitter für die diskrete Gruppe")
    plt.show()


# ----- Schritt 2: Drehung aus kleinen Schritten und Exponentialreihe -----
def rotation_figure(achse, grad, schritte=(3, 6, 24)):
    """Links ein Vektor senkrecht zur Achse, von oben gesehen: blau der Kreisbogen der Drehung, orange der Weg aus N
    Schritten (1 + θK/N), der bei wenigen Schritten nach außen läuft. Mitte: Fehler dieser Schritte gegen N. Rechts:
    Fehler der Exponentialreihe gegen die Zahl ihrer Glieder."""
    n = np.asarray(achse, dtype=float) / np.linalg.norm(achse)
    theta = np.radians(grad)
    x = theta * rotations.generator(achse)
    ziel = rotations.rotation(achse, grad)
    e1, e2 = _ebene(n)
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13, 4.4), width_ratios=[1.0, 1.0, 1.0])
    kreis = np.linspace(0, 2 * np.pi, 300)
    a.plot(np.cos(kreis), np.sin(kreis), color=HELL, linewidth=1.0)
    t = np.linspace(0, theta, 200)
    a.plot(np.cos(t), np.sin(t), color=BLAU, linewidth=2.8, label="exakt: exp(θK)")
    for zahl, deck in zip(schritte, (1.0, 0.65, 0.4)):
        schritt = np.eye(3) + x / zahl
        punkte = np.array([np.linalg.matrix_power(schritt, k) @ e1 for k in range(zahl + 1)])
        a.plot(punkte @ e1, punkte @ e2, color=ORANGE, alpha=deck, linewidth=1.6, marker="o", markersize=3.5,
               label=f"N = {zahl}: (1 + θK/N)^N")
    a.scatter([1], [0], color=TINTE, s=36, zorder=5)
    a.set_aspect("equal", adjustable="datalim")
    _achse(a, "Blick entlang der Achse auf einen Vektor", "entlang des Startvektors", "quer dazu")
    a.legend(fontsize=8, frameon=False, loc="lower left")
    zahlen = np.unique(np.round(np.geomspace(1, 10000, 25)).astype(int))
    fehler = np.array([np.abs(rotations.small_steps(x, int(k)) - ziel).max() for k in zahlen])
    gross = zahlen >= 30
    b.loglog(zahlen, fehler, color=ORANGE, marker="o", markersize=4, linewidth=1.6,
             label=f"(1 + θK/N)^N, Steigung {de(brackets.slope(zahlen[gross], fehler[gross]))}")
    b.loglog(zahlen, fehler[-1] * zahlen[-1] / zahlen, color=GRAU, linestyle="--", linewidth=1.0, label="proportional zu 1/N")
    _achse(b, "Kleine Schritte: Der Fehler fällt wie 1/N", "Schritte N", "größter Eintrag des Fehlers")
    b.legend(fontsize=8, frameon=False)
    glieder = np.arange(1, 27)
    reihe = np.array([max(np.abs(rotations.series(x, int(g)) - ziel).max(), 1e-17) for g in glieder])
    c.axhspan(1e-17, 2e-15, color=LEER)
    c.text(glieder[1], 1e-16, "Rundungsboden", fontsize=8, color=GRAU, va="center")
    c.semilogy(glieder, reihe, color=BLAU, marker="o", markersize=4, linewidth=1.6)
    _achse(c, "Exponentialreihe: Der Fehler fällt wie 1/n!", "Zahl der Glieder n", "größter Eintrag des Fehlers")
    _titel(fig, f"Drehung um {de(grad, 'g')}° um die Achse ({', '.join(de(v, 'g') for v in achse)}), zusammengesetzt aus dem Erzeuger K")
    plt.tight_layout()
    plt.show()


# ----- Schritt 3: Schleife und Klammer -----
def loop_figure(x, y, eps=0.5):
    """Links der Weg eines Punkts unter vier Schritten −Y, −X, +Y, +X der Größe ε: Er endet neben dem Start. Grün der
    Weg, den exp(ε²[X, Y]) denselben Punkt führt. Rechts: Drehwinkel der Schleife und Abstand zu exp(ε²[X, Y]) für
    kleiner werdendes ε."""
    klammer = brackets.comm(x, y)
    start = rotations.vee(x) / np.linalg.norm(rotations.vee(x))
    hoch = rotations.vee(klammer) / np.linalg.norm(rotations.vee(klammer))
    quer = np.cross(hoch, start)
    quer = quer / np.linalg.norm(quer)
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 4.4), width_ratios=[1, 1.15])
    punkt, s = start.copy(), np.linspace(0, 1, 41)
    for erzeuger, farbe in ((-y, ORANGE), (-x, BLAU), (y, ORANGE), (x, BLAU)):
        weg = np.array([expm(t * eps * erzeuger) @ punkt for t in s])
        a.plot(weg @ quer, weg @ hoch, color=farbe, linewidth=2.2)
        a.annotate("", (weg[22] @ quer, weg[22] @ hoch), (weg[18] @ quer, weg[18] @ hoch),
                   arrowprops={"arrowstyle": "-|>", "color": farbe, "linewidth": 2.2})
        punkt = weg[-1]
    luecke = np.array([expm(t * eps * eps * klammer) @ start for t in s])
    a.plot(luecke @ quer, luecke @ hoch, color=GRUEN, linewidth=3.0, zorder=4)
    a.scatter([start @ quer], [start @ hoch], color=TINTE, s=46, zorder=6)
    a.scatter([punkt @ quer], [punkt @ hoch], facecolor="white", edgecolor=TINTE, s=56, linewidth=1.6, zorder=6)
    a.set_xlim(-0.06, 0.74), a.set_ylim(-0.09, 0.53)
    a.set_aspect("equal")
    a.legend(handles=[Line2D([], [], color=ORANGE, linewidth=2.2, label="Schritt −Y, später +Y"),
                      Line2D([], [], color=BLAU, linewidth=2.2, label="Schritt −X, später +X"),
                      Line2D([], [], color=GRUEN, linewidth=3.0, label="exp(ε²[X, Y]) auf den Startpunkt"),
                      Line2D([], [], marker="o", linestyle="", color=TINTE, markersize=6, label="Start"),
                      Line2D([], [], marker="o", linestyle="", markerfacecolor="white", markeredgecolor=TINTE, markersize=7, label="Ende")],
             fontsize=8, frameon=False, loc="center right")
    _achse(a, f"Vier Schritte der Größe ε = {de(eps, 'g')}: Die Schleife schließt sich nicht",
           "quer zur Achse von [X, Y]", "entlang der Achse von [X, Y]")
    epsilons = np.geomspace(0.003, 0.5, 12)
    winkel, rest = rotations.loop_values(x, y, epsilons)
    b.loglog(epsilons, winkel, color=GRUEN, marker="o", markersize=4, linewidth=1.6,
             label=f"Drehwinkel der Schleife (Steigung {de(brackets.slope(epsilons, winkel))})")
    b.loglog(epsilons, epsilons ** 2, color=TINTE, linestyle=(0, (2, 3)), linewidth=1.4, label="ε²", zorder=4)
    b.loglog(epsilons, rest, color=ORANGE, marker="o", markersize=4, linewidth=1.6,
             label=f"Abstand zu exp(ε²[X, Y]) (Steigung {de(brackets.slope(epsilons, rest))})")
    _achse(b, "Die Lücke ist die Klammer, bis auf Terme der Ordnung ε³", "Schrittgröße ε (Radiant)", "Winkel bzw. größter Eintrag")
    b.legend(fontsize=8, frameon=False)
    plt.tight_layout()
    plt.show()


# ----- Schritt 4: BCH und Trotter -----
def bch_figure(x, y):
    """Links der Fehler der BCH-Reihe je Ordnung, wenn X und Y mit s skaliert werden. Rechts der Fehler der
    Zerlegung von e^{X+Y} in n Scheiben, einfach und symmetrisch."""
    skalen = np.geomspace(0.03, 1.0, 13)
    fehler = brackets.bch_errors(x, y, skalen)
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 4.3))
    namen = ["X + Y", "+ ½[X, Y]", "+ Ordnung 3", "+ Ordnung 4"]
    for k, (name, farbe) in enumerate(zip(namen, (GRAU, BLAU, ORANGE, GRUEN))):
        gut = fehler[:, k] > brackets.BODEN
        a.loglog(skalen[gut], fehler[gut, k], color=farbe, marker="o", markersize=4, linewidth=1.6,
                 label=f"{name}: Steigung {de(brackets.slope(skalen, fehler[:, k]))}")
    _achse(a, "BCH-Reihe: Jedes weitere Glied gewinnt eine Potenz von s", "Skala s (X und Y mit s multipliziert)",
           "größter Eintrag des Fehlers")
    a.legend(fontsize=8, frameon=False)
    schritte = 2 ** np.arange(0, 11)
    einfach, symmetrisch = brackets.trotter_errors(x, y, [int(n) for n in schritte])
    b.loglog(schritte, einfach, color=ORANGE, marker="o", markersize=4, linewidth=1.6,
             label=f"(e^(X/n) e^(Y/n))^n: Steigung {de(brackets.slope(schritte, einfach))}")
    b.loglog(schritte, symmetrisch, color=BLAU, marker="o", markersize=4, linewidth=1.6,
             label=f"symmetrisch (e^(X/2n) e^(Y/n) e^(X/2n))^n: Steigung {de(brackets.slope(schritte, symmetrisch))}")
    _achse(b, "e^(X+Y) in n Scheiben (Trotter): Der Fehler kommt aus der Klammer", "Scheiben n", "größter Eintrag des Fehlers")
    b.legend(fontsize=8, frameon=False)
    plt.tight_layout()
    plt.show()


# ----- Schritt 5: SU(2) über SO(3) -----
def cover_figure(spins=(0.5, 1)):
    """Drehung um z von 0° bis 720°. Links der Weg in beiden Gruppen: Der Eintrag e^(−iθ/2) von U läuft einmal um
    den Kreis, die gedrehte x-Achse zweimal. Mitte die Spuren von U und R. Rechts die Intensität, wenn ein Teilstrahl
    gedreht und wieder mit dem anderen überlagert wird."""
    grad = np.linspace(0, 720, 721)
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13, 4.4), width_ratios=[1.0, 1.1, 1.1])
    kreis = np.linspace(0, 2 * np.pi, 300)
    oben, unten = np.array([0.0, 1.25]), np.array([0.0, -1.25])
    a.plot(oben[0] + np.cos(kreis), oben[1] + np.sin(kreis), color=BLAU, linewidth=2.2)
    a.plot(unten[0] + np.cos(kreis), unten[1] + np.sin(kreis), color=ORANGE, linewidth=2.2)
    a.text(*oben, "U: Eintrag\ne^(−iθ/2)", fontsize=9, color=BLAU, ha="center", va="center")
    a.text(*unten, "R: gedrehte\nx-Achse", fontsize=9, color=ORANGE, ha="center", va="center")
    for theta, text in ((0, "0°, 720°"), (180, "180°"), (360, "360°"), (540, "540°")):
        eintrag = su2.unitary((0, 0, 1), theta)[0, 0]
        ort = np.array([eintrag.real, eintrag.imag])
        a.scatter(*(oben + ort), color=BLAU, s=46, zorder=4)
        a.text(*(oben + 1.14 * ort), text, fontsize=8.5, color=TINTE, va="center",
               ha="left" if ort[0] > 0.5 else "right" if ort[0] < -0.5 else "center")
    for theta, text in ((0, "0°, 360°, 720°"), (180, "180°, 540°")):
        ort = rotations.rotation((0, 0, 1), theta)[:2, 0]
        a.scatter(*(unten + ort), color=ORANGE, s=46, zorder=4)
        a.text(*(unten + 1.14 * ort), text, fontsize=8.5, color=TINTE, va="center", ha="left" if ort[0] > 0 else "right")
    a.set_xlim(-3.3, 3.3), a.set_ylim(-2.45, 2.55)
    a.set_aspect("equal"), a.set_axis_off()
    a.set_title("Der Weg in beiden Gruppen", fontsize=10.5, color=TINTE, loc="left")
    b.plot(grad, [np.trace(su2.unitary((0, 0, 1), g)).real for g in grad], color=BLAU, linewidth=2.0, label="Spur U = 2 cos(θ/2)")
    b.plot(grad, [np.trace(rotations.rotation((0, 0, 1), g)) for g in grad], color=ORANGE, linewidth=2.0, label="Spur R = 1 + 2 cos θ")
    b.set_xticks(np.arange(0, 721, 180))
    _achse(b, "Spuren: R kehrt nach 360° zurück, U erst nach 720°", "Drehwinkel θ (Grad)", "Spur")
    b.legend(fontsize=8, frameon=False, loc="lower left")
    for j, farbe in zip(spins, (BLAU, ORANGE, GRUEN, VIOLETT)):
        c.plot(grad, su2.interference(j, grad), color=farbe, linewidth=2.0, label=f"Spin {_bruch(j)}")
    c.set_xticks(np.arange(0, 721, 180))
    _achse(c, "Interferenz: ein Teilstrahl um θ gedreht", "Drehwinkel θ (Grad)", "Intensität (Anteil)")
    c.legend(fontsize=8, frameon=False, loc="lower left")
    plt.tight_layout()
    plt.show()


def _bloch_kugel(ax, elev=22, azim=-38):
    """Schlichte Bloch-Kugel mit |0⟩, |1⟩, |+⟩ und |+i⟩."""
    u, v = np.linspace(0, 2 * np.pi, 52), np.linspace(0, np.pi, 32)
    ax.plot_surface(np.outer(np.cos(u), np.sin(v)), np.outer(np.sin(u), np.sin(v)), np.outer(np.ones_like(u), np.cos(v)),
                    color="#dce6f2", alpha=0.14, linewidth=0, shade=True, antialiased=True, zorder=0)
    t = np.linspace(0, 2 * np.pi, 180)
    c, s, z0 = np.cos(t), np.sin(t), np.zeros_like(t)
    ax.plot(c, s, z0, color=HELL, linewidth=1.0, zorder=1)
    ax.plot(c, z0, s, color=HELL, linewidth=0.8, linestyle="--", zorder=1)
    ax.plot(z0, c, s, color=HELL, linewidth=0.8, linestyle="--", zorder=1)
    for k in range(3):
        e = np.eye(3)[k]
        ax.plot(*zip(-1.10 * e, 1.10 * e), color="#c4ccd6", linewidth=0.85, zorder=1)
    ax.text(0, 0, 1.24, "|0⟩", color=GRAU, fontsize=9.0, ha="center", va="center", zorder=2)
    ax.text(0, 0, -1.24, "|1⟩", color=GRAU, fontsize=9.0, ha="center", va="center", zorder=2)
    ax.text(1.26, 0, 0, "|+⟩ (x)", color=GRAU, fontsize=8.4, ha="center", va="center", zorder=2)
    ax.text(0, 1.25, 0, "|+i⟩ (y)", color=GRAU, fontsize=8.4, ha="center", va="center", zorder=2)
    ax.set_xlim(-1.15, 1.15), ax.set_ylim(-1.15, 1.15), ax.set_zlim(-1.15, 1.15)
    ax.set_box_aspect((1, 1, 1), zoom=1.35), ax.set_axis_off(), ax.view_init(elev=elev, azim=azim)


def bloch_cover_figure(winkel=(180, 360, 720)):
    """Drei Bloch-Kugeln mit SU(2)-Phasenuhr darunter: Drehung von |+⟩ um die z-Achse um 180°, 360° und 720°. Bei
    360° ist der Bloch-Vektor wieder am Startpunkt |+⟩, aber die Phase e^(−iθ/2) in SU(2) steht auf −1 (orange). Erst
    nach 720° kehrt auch SU(2) zu +1 zurück."""
    fig = plt.figure(figsize=(13, 5.4))
    raster = fig.add_gridspec(2, 3, height_ratios=[2.35, 1.0], hspace=0.06, wspace=0.06)
    start = np.array([1.0, 0.0, 0.0])
    farben = (BLAU, ORANGE, GRUEN)
    titel_liste = ("θ = 180°: halb um den Äquator", "θ = 360°: Bloch-Pfeil zurück, aber U = −1!", "θ = 720°: zwei Runden, erst jetzt U = +1")
    ztexte = ("U|+⟩ = −i|−⟩", "U|+⟩ = −|+⟩  (Vorzeichen −1!)", "U|+⟩ = +|+⟩  (wieder +1)")

    for k, (grad, farbe, titel, ztxt) in enumerate(zip(winkel, farben, titel_liste, ztexte)):
        ax = fig.add_subplot(raster[0, k], projection="3d", computed_zorder=False)
        _bloch_kugel(ax)
        theta = np.radians(grad)
        ax.quiver(0, 0, 0, *start, color=TINTE, linewidth=1.6, alpha=0.40, linestyle="--", arrow_length_ratio=0.14, zorder=3)
        ax.scatter(*start, color=TINTE, s=42, depthshade=False, zorder=6)
        if grad <= 360:
            ts = np.linspace(0, theta, 90)
            pts = np.column_stack([np.cos(ts), np.sin(ts), np.zeros_like(ts)]) * 1.03
            ax.plot(*pts.T, color=farbe, linewidth=2.8, solid_capstyle="round", zorder=5)
            ax.quiver(*pts[-8], *(pts[-1] - pts[-8]), color=farbe, linewidth=2.6, arrow_length_ratio=0.72, zorder=6)
        else:
            t1, t2 = np.linspace(0, 2 * np.pi, 90), np.linspace(2 * np.pi, theta, 90)
            p1 = np.column_stack([1.02 * np.cos(t1), 1.02 * np.sin(t1), np.full_like(t1, 0.05)])
            p2 = np.column_stack([1.05 * np.cos(t2), 1.05 * np.sin(t2), np.full_like(t2, -0.05)])
            ax.plot(*p1.T, color=ORANGE, linewidth=2.0, alpha=0.75, linestyle="--", zorder=4)
            ax.plot(*p2.T, color=GRUEN, linewidth=2.8, solid_capstyle="round", zorder=5)
            ax.quiver(*p2[-8], *(p2[-1] - p2[-8]), color=GRUEN, linewidth=2.6, arrow_length_ratio=0.72, zorder=6)
            ax.text(-0.35, -0.70, 0.50, "1. Runde → −1\n2. Runde → +1", color=TINTE, fontsize=8.0, ha="center", va="bottom", zorder=7)
        ende = np.array([np.cos(theta), np.sin(theta), 0.0])
        ax.quiver(0, 0, 0, *ende, color=farbe, linewidth=3.0, arrow_length_ratio=0.14, zorder=6)
        ax.scatter(*ende, color=farbe, s=54, depthshade=False, zorder=7)
        ax.text(0.0, 0.0, -1.52, ztxt, color=farbe, fontsize=8.8, fontweight="bold", ha="center", va="top")
        ax.set_title(titel, fontsize=10.0, color=TINTE, loc="left", pad=2)

        px = fig.add_subplot(raster[1, k])
        tc = np.linspace(0, 2 * np.pi, 200)
        px.plot(np.cos(tc), np.sin(tc), color=HELL, linewidth=1.2, zorder=1)
        px.axhline(0, color=LEER, linewidth=0.9, zorder=1), px.axvline(0, color=LEER, linewidth=0.9, zorder=1)
        ta = np.linspace(0, -theta / 2, 100)
        px.plot(0.72 * np.cos(ta), 0.72 * np.sin(ta), color=farbe, linewidth=2.2, zorder=3)
        phase = su2.unitary((0, 0, 1), grad)[0, 0]
        px.annotate("", (phase.real, phase.imag), (0, 0),
                    arrowprops={"arrowstyle": "-|>", "color": farbe, "linewidth": 2.4, "shrinkA": 0, "shrinkB": 0}, zorder=5)
        px.scatter([1], [0], color=TINTE, s=30, zorder=4)
        px.scatter([phase.real], [phase.imag], color=farbe, s=54, zorder=6)
        for x, y, txt, ha, va in [(1.18, 0, "+1", "left", "center"), (-1.18, 0, "−1", "right", "center"),
                                  (0, 1.18, "+i", "center", "bottom"), (0, -1.18, "−i", "center", "top")]:
            px.text(x, y, txt, fontsize=8.2, color=GRAU, ha=ha, va=va)
        px.text(1.78, 0.25, f"SU(2)-Phase:\ne^(−i·{de(grad, 'g')}°/2)", fontsize=8.4, color=TINTE, ha="left", va="center")
        val_txt = "−i" if grad == 180 else ("−1  (nicht +1!)" if grad == 360 else "+1  (zurück!)")
        px.text(1.78, -0.35, f"= {val_txt}", fontsize=8.8, fontweight="bold", color=farbe, ha="left", va="center")
        px.set_xlim(-1.55, 3.85), px.set_ylim(-1.45, 1.45), px.set_aspect("equal"), px.axis("off")

    _titel(fig, "SU(2) auf der Bloch-Kugel: Der Pfeil (SO(3)) dreht doppelt so schnell wie die Phase e^(−iθ/2) in SU(2)")
    plt.subplots_adjust(left=0.01, right=0.99, top=0.90, bottom=0.02, hspace=0.04, wspace=0.05)
    plt.show()


def _bruch(j):
    return su2.bruch(j).replace("-", "−")


# ----- Schritt 6: der Oszillator, Zeitentwicklung als Drehung -----
def _niveaus(ax):
    """Der Oszillator: Parabel, Niveaus n + ½ und die ersten sechs Eigenfunktionen."""
    xs = np.linspace(-4.6, 4.6, 400)
    ax.plot(xs, xs ** 2 / 2, color=GRAU, linewidth=1.6)
    funktionen = oscillator.hermite_functions(6, xs)
    for k in range(6):
        energie, rand = k + 0.5, np.sqrt(2 * k + 1)
        ax.plot([-rand, rand], [energie, energie], color=HELL, linewidth=1.0)
        ax.fill_between(xs, energie, energie + 0.42 * funktionen[k], color=BLAU_HELL, alpha=0.8, linewidth=0)
        ax.plot(xs, energie + 0.42 * funktionen[k], color=BLAU, linewidth=1.3)
        ax.text(4.7, energie, f"n = {k}", fontsize=8.5, color=TINTE, va="center")
    ax.set_xlim(-4.6, 5.4), ax.set_ylim(0, 6.4)
    _achse(ax, "Der Oszillator: Niveaus n + ½ und Eigenfunktionen", "Ort x", "Energie (Einheiten ħω)")


def oscillator_figure(alpha, n):
    """Links der Oszillator: Parabel, Niveaus n + ½ und Eigenfunktionen. Rechts die Zeitentwicklung eines kohärenten
    Zustands in der Ebene der Mittelwerte (⟨Q⟩, ⟨P⟩): Die Amplitude α läuft auf einem Kreis, α(t) = e^(−it)·α. Nach
    einer Viertelperiode haben Ort und Impuls die Rollen getauscht. Die Scheibe ist die Unschärfe ΔQ = ΔP = 1/√2."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(13.5, 5.2), width_ratios=[1.0, 1.2])
    _niveaus(a)
    start = np.sqrt(2) * np.array([alpha.real, alpha.imag])
    radius, phi0 = np.linalg.norm(start), np.arctan2(start[1], start[0])
    kreis = np.linspace(0, 2 * np.pi, 300)
    b.plot(radius * np.cos(kreis), radius * np.sin(kreis), color=BLAU, linewidth=2.2, zorder=3)
    b.axhline(0, color=GRAU, linewidth=0.8, zorder=1), b.axvline(0, color=GRAU, linewidth=0.8, zorder=1)
    namen = ["t = 0", "t = π/2", "t = π", "t = 3π/2"]
    punkte = [radius * np.array([np.cos(phi0 - k * np.pi / 2), np.sin(phi0 - k * np.pi / 2)]) for k in range(4)]
    for k, (punkt, name) in enumerate(zip(punkte, namen)):
        aktiv = k < 2
        b.add_patch(plt.Circle(punkt, 1 / np.sqrt(2), facecolor=ORANGE_HELL if aktiv else LEER, edgecolor="none", alpha=0.9, zorder=2))
        b.scatter(*punkt, color=ORANGE if aktiv else GRAU, s=46, zorder=6)
        if aktiv:
            name = f"{name}\n({de(punkt[0], '.2f')}; {de(punkt[1], '.2f')})"
        aussen = punkt * (1 + (1.45 if aktiv else 1.15) / radius)
        b.text(*aussen, name, fontsize=9.5, color=ORANGE_DUNKEL if aktiv else GRAU, ha="center", va="center", linespacing=1.3,
               fontweight="bold" if aktiv else "normal")
    for punkt in punkte[:2]:
        _pfeil(b, (0, 0), punkt, ORANGE, breite=1.8, kopf=12, z=5)
        b.plot([punkt[0], punkt[0]], [0, punkt[1]], color=ORANGE, linewidth=0.9, linestyle=":", zorder=4)
        b.plot([0, punkt[0]], [punkt[1], punkt[1]], color=ORANGE, linewidth=0.9, linestyle=":", zorder=4)
    bogen = phi0 - np.linspace(0.12, np.pi / 2 - 0.12, 60)
    b.plot(0.55 * radius * np.cos(bogen), 0.55 * radius * np.sin(bogen), color=GRUEN, linewidth=2.2, zorder=5)
    _pfeil(b, 0.55 * radius * np.array([np.cos(bogen[-2]), np.sin(bogen[-2])]), 0.55 * radius * np.array([np.cos(bogen[-1]), np.sin(bogen[-1])]),
           GRUEN, breite=2.2, kopf=14, z=5)
    mitte = phi0 - np.pi / 4
    b.text(0.33 * radius * np.cos(mitte), 0.33 * radius * np.sin(mitte), "90°", fontsize=10, color=GRUEN_DUNKEL, ha="center", va="center",
           fontweight="bold")
    grenze = radius + 2.0
    b.set_xlim(-grenze, grenze), b.set_ylim(-grenze, grenze)
    b.set_aspect("equal")
    b.legend(handles=[Line2D([], [], color=BLAU, linewidth=2.2, label="Kreis: Die Energie ist fest, |α| bleibt"),
                      Line2D([], [], color=ORANGE, linewidth=1.8, marker="o", markersize=6, label="Mittelwerte (⟨Q⟩; ⟨P⟩) = √2 · (Re α; Im α)"),
                      Line2D([], [], color=ORANGE_HELL, linewidth=9, label="Scheibe: Unschärfe ΔQ = ΔP = 0,71"),
                      Line2D([], [], color=GRUEN, linewidth=2.2, label="Viertelperiode: Q → P, P → −Q"),
                      Line2D([], [], color=GRAU, linewidth=0, marker="o", markersize=6, label="später: t = π und t = 3π/2")],
             fontsize=9, frameon=False, loc="center left", bbox_to_anchor=(1.03, 0.5))
    _achse(b, "Zeitentwicklung: Die Amplitude dreht sich, $\\alpha(t) = e^{-it}\\,\\alpha$", "Ort ⟨Q⟩", "Impuls ⟨P⟩")
    plt.tight_layout()
    plt.show()


# ----- Schritt 7: Gatter als Exponentiale von P, Q und H -----
def _dichte(ax, werte, davor, danach, farbe, hell, text, pfeil=None):
    """Eine Verteilung vor (grau gestrichelt) und nach (farbig) einem Gatter, mit einer Zeile Text und wahlweise
    einem Pfeil zwischen den Mittelwerten."""
    ax.fill_between(werte, 0, davor, color=LEER, linewidth=0, zorder=1)
    ax.plot(werte, davor, color=GRAU, linewidth=1.2, linestyle="--", zorder=2)
    ax.fill_between(werte, 0, danach, color=hell, alpha=0.75, linewidth=0, zorder=3)
    ax.plot(werte, danach, color=farbe, linewidth=2.0, zorder=4)
    ax.text(0.03, 0.94, text, transform=ax.transAxes, fontsize=9, color=TINTE, ha="left", va="top", linespacing=1.3)
    if pfeil is not None:
        von, bis, hoehe, marke = pfeil
        _pfeil(ax, (von, hoehe), (bis, hoehe), GRUEN, breite=2.0, kopf=12, z=6)
        ax.text((von + bis) / 2, hoehe * 1.03, marke, fontsize=9.5, color=GRUEN_DUNKEL, ha="center", va="bottom", fontweight="bold")
    ax.grid(True, color=HELL, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(labelbottom=True)
    for seite in ("top", "right"):
        ax.spines[seite].set_visible(False)


def gate_figure(alpha, n, strecke=1.2, stoss=0.8, r=0.5):
    """Drei Gatter exp(−iGθ) auf einem Wellenpaket, das für r > 0 im Ort schmal und im Impuls breit ist. Oben die
    Ortsverteilung (blau), unten die Impulsverteilung (orange), grau gestrichelt jeweils davor. P verschiebt nur den
    Ort, Q nur den Impuls. Die Vierteldrehung mit H tauscht die beiden Verteilungen (Farben getauscht); die frühere
    Ortsverteilung erscheint im Impuls gespiegelt."""
    werte = np.linspace(-5.2, 5.2, 500)
    zustand = qho.packet(alpha, n, r)
    ort0, impuls0 = qho.densities(zustand, werte)
    (q0, p0), _ = oscillator.moments(zustand)
    fig, achsen = plt.subplots(2, 3, figsize=(13.5, 6.6), sharex=True, sharey=True)
    oben_max = 1.4 * max(ort0.max(), impuls0.max())
    form = "im Ort schmal, im Impuls breit" if r > 0 else "im Ort breit, im Impuls schmal" if r < 0 else "kohärenter Zustand"
    titel = [f"$e^{{-i s P}}$ mit s = {de(strecke, 'g')}: P verschiebt den Ort", f"$e^{{i s Q}}$ mit s = {de(stoss, 'g')}: Q stößt den Impuls",
             "$e^{-i (\\pi/2) H}$: Die Vierteldrehung tauscht beide"]
    for spalte, (_, _, _, u) in enumerate(qho.three_gates(n, strecke, stoss)):
        ort, impuls = qho.densities(u @ zustand, werte)
        oben, unten = achsen[0, spalte], achsen[1, spalte]
        if spalte == 0:
            _dichte(oben, werte, ort0, ort, BLAU, BLAU_HELL, "Ort: um s verschoben",
                    (q0, q0 + strecke, ort0.max() + 0.045 * oben_max, f"{'+' if strecke >= 0 else '−'}{de(abs(strecke), 'g')}"))
            _dichte(unten, werte, impuls0, impuls, ORANGE, ORANGE_HELL, "Impuls: unverändert")
        elif spalte == 1:
            _dichte(oben, werte, ort0, ort, BLAU, BLAU_HELL, "Ort: unverändert")
            _dichte(unten, werte, impuls0, impuls, ORANGE, ORANGE_HELL, "Impuls: um s verschoben",
                    (p0, p0 + stoss, impuls0.max() + 0.045 * oben_max, f"{'+' if stoss >= 0 else '−'}{de(abs(stoss), 'g')}"))
        else:
            _dichte(oben, werte, ort0, ort, ORANGE, ORANGE_HELL, "Ort: die Impulsverteilung von davor")
            _dichte(unten, werte, impuls0, impuls, BLAU, BLAU_HELL, "Impuls: die Ortsverteilung von davor,\ngespiegelt (p = −x)")
        oben.set_title(titel[spalte], fontsize=10.5, color=TINTE, loc="left")
        oben.set_xlabel("Ort x"), unten.set_xlabel("Impuls p")
    achsen[0, 0].set_ylabel("Ortsverteilung |ψ(x)|²"), achsen[1, 0].set_ylabel("Impulsverteilung |ψ̃(p)|²")
    achsen[0, 0].set_ylim(0, oben_max)
    achsen[1, 0].legend(handles=[Line2D([], [], color=GRAU, linewidth=1.2, linestyle="--", label="davor"),
                                 Line2D([], [], color=ORANGE, linewidth=2.0, label="danach")],
                        fontsize=8.5, frameon=False, loc="center left")
    _titel(fig, f"Drei Gatter U = exp(−iGθ) auf demselben Wellenpaket ({form}): gestrichelt davor, farbig danach")
    plt.tight_layout(rect=(0, 0, 1, 0.975))
    plt.show()


# ----- Schritt 8: Clock und Shift -----
def clock_figure(d, groessen):
    """Links die Uhr: Die Eigenwerte von Z sind d Punkte auf dem Einheitskreis, X schiebt jeden Zustand zum
    nächsten. Mitte der Exponent k in P·Q = ζ^k·Q·P für alle Paare der d² Operatoren X^a Z^b. Rechts die irreduziblen
    Darstellungen der Gruppe aus X, Z und ζ für mehrere d: Anzahl mal Dimension."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13, 4.8), width_ratios=[0.8, 1.15, 1.05])
    kreis = np.linspace(0, 2 * np.pi, 300)
    a.plot(np.cos(kreis), np.sin(kreis), color=HELL, linewidth=1.2)
    winkel = 2 * np.pi * np.arange(d) / d
    for j, phi in enumerate(winkel):
        bogen = phi + np.linspace(0.16, 0.84, 40) * 2 * np.pi / d
        a.plot(0.78 * np.cos(bogen), 0.78 * np.sin(bogen), color=ORANGE, linewidth=1.8)
        a.annotate("", (0.78 * np.cos(bogen[-1]), 0.78 * np.sin(bogen[-1])), (0.78 * np.cos(bogen[-3]), 0.78 * np.sin(bogen[-3])),
                   arrowprops={"arrowstyle": "-|>", "color": ORANGE, "linewidth": 1.8})
        seite = "left" if np.cos(phi) > 0.3 else "right" if np.cos(phi) < -0.3 else "center"
        a.text(1.16 * np.cos(phi), 1.2 * np.sin(phi), f"|{j}⟩: ζ" + str(j).translate(HOCH), fontsize=9, color=TINTE, ha=seite, va="center")
    a.scatter(np.cos(winkel), np.sin(winkel), color=BLAU, s=70, zorder=4)
    a.set_xlim(-1.75, 1.75), a.set_ylim(-1.5, 1.5)
    a.set_aspect("equal"), a.set_axis_off()
    a.set_title(f"d = {d}: Z liest ab (blau), X stellt weiter (orange)", fontsize=10.5, color=TINTE, loc="left")
    tafel, paare = weyl.phase_table(d)
    namen = [f"{p}{q}" for p, q in paare]
    farben = [LEER, BLAU_HELL, ORANGE_HELL, GRUEN_HELL, "#ece3f7", "#fdf1c7", "#f9d9e5", "#d5eef5"][:max(d, 2)]
    _raster(b, tafel, tafel.astype(str), namen, namen, "Exponent k in P·Q = ζ^k·Q·P (0: sie vertauschen)", farben,
            schrift=7.5 if d <= 3 else 6, x="Q = X^a Z^b, geschrieben ab", y="P")
    dims = sorted({k for g in groessen for k in weyl.irreps_theory(g)})
    for i, g in enumerate(groessen):
        for k, anzahl in weyl.irreps_theory(g).items():
            farbe = GRAU if k == 1 else BLAU if k == g else ORANGE
            c.scatter([i], [dims.index(k)], s=520, color={GRAU: LEER, BLAU: BLAU_HELL, ORANGE: ORANGE_HELL}[farbe], edgecolor=farbe,
                      linewidth=1.5, zorder=3)
            c.text(i, dims.index(k), str(anzahl), fontsize=9, color=TINTE, ha="center", va="center", zorder=4)
    c.set_xticks(range(len(groessen)), [str(g) for g in groessen]), c.set_yticks(range(len(dims)), [str(k) for k in dims])
    c.set_xlim(-0.6, len(groessen) - 0.4), c.set_ylim(-0.6, len(dims) - 0.4)
    c.legend(handles=[Line2D([], [], marker="o", linestyle="", markerfacecolor=LEER, markeredgecolor=GRAU, markersize=9, label="Dimension 1: ζ wirkt nicht"),
                      Line2D([], [], marker="o", linestyle="", markerfacecolor=BLAU_HELL, markeredgecolor=BLAU, markersize=9, label="volle Dimension d"),
                      Line2D([], [], marker="o", linestyle="", markerfacecolor=ORANGE_HELL, markeredgecolor=ORANGE, markersize=9, label="dazwischen (d nicht prim)")],
             fontsize=8, frameon=False, loc="upper left")
    _achse(c, "Irreduzible Darstellungen: Zahl im Kreis = Anzahl", "d (Zahl der Zustände)", "Dimension der Darstellung")
    plt.tight_layout(rect=(0, 0, 1, 0.95))
    plt.show()


# ----- Schritt 9: die Leiter der Grade -----
def _feld(ax, x, y, titel, zeilen, farbe, rand, breite=3.6, hoehe=1.05):
    ax.add_patch(FancyBboxPatch((x - breite / 2, y - hoehe / 2), breite, hoehe, boxstyle="round,pad=0.02,rounding_size=0.08",
                                facecolor=farbe, edgecolor=rand, linewidth=1.2, zorder=3))
    ax.text(x, y + 0.25, titel, ha="center", va="center", fontsize=9.3, color=TINTE, fontweight="bold", zorder=4)
    for k, zeile in enumerate(zeilen):
        ax.text(x, y - 0.03 - 0.26 * k, zeile, ha="center", va="center", fontsize=8.4, color=TINTE, zorder=4)


def degree_figure():
    """Die Leiter als Tafel: Grad 1, Grad 2 und Grad ≥ 3 für Oszillator, Qubits und Fermionen. Blau und Grün schließen
    unter der Klammer, Orange nicht."""
    fig, b = plt.subplots(figsize=(10.5, 5.0))
    spalten, zeilen = [2.0, 5.9, 9.8], [3.75, 2.45, 1.15]
    for xk, kopf in zip(spalten, ["Grad 1", "Grad 2", "Grad ≥ 3"]):
        b.text(xk, 4.62, kopf, ha="center", fontsize=10.5, color=TINTE, fontweight="bold")
    for yk, name in zip(zeilen, ["Oszillator", "Qubits,\nQudits", "Fermionen"]):
        b.text(-0.1, yk, name, ha="right", va="center", fontsize=9.5, color=GRAU, fontweight="bold")
    felder = [
        [("Verschiebung D(α)", ["Heisenberg-Algebra", "starrer Schub"]), ("Drehen und Quetschen", ["sp(2n, ℝ): Gauß-Zustände", "lineare Abbildung S"]),
         ("kubische Phase, Kerr", ["schließt nicht", "Wigner-Funktion wird negativ"])],
        [("Paulis X, Z", ["Heisenberg-Weyl-Gruppe", "Stufe 1 der Hierarchie"]), ("Clifford: H, S, CNOT", ["Sp(2n, 2): Tableau", "Stufe 2: Paulis bleiben Paulis"]),
         ("T, Toffoli", ["Clifford + T ist universell", "Kosten etwa 2^(0,396·t)"])],
        [("keine", ["Parität verbietet", "ungerade Erzeuger"]), ("Matchgates", ["freie Fermionen: so(2n)", "2n × 2n statt 2ⁿ × 2ⁿ"]),
         ("ab Grad 4", ["Grad 3 fehlt", "Wechselwirkung U·n↑n↓"])],
    ]
    for yk, reihe in zip(zeilen, felder):
        for nummer, (xk, (titel, texte)) in enumerate(zip(spalten, reihe)):
            hell, rand = (ORANGE_HELL, ORANGE) if nummer == 2 else (GRUEN_HELL, GRUEN) if nummer == 1 else (BLAU_HELL, BLAU)
            if titel == "keine":
                hell, rand = LEER, GRAU
            _feld(b, xk, yk, titel, texte, hell, rand)
    b.text((spalten[0] + spalten[1]) / 2, 0.28, "schließt unter der Klammer: klassisch simulierbar", ha="center", fontsize=9.5, color=GRUEN,
           fontweight="bold")
    b.text(spalten[2], 0.28, "schließt nicht: universell", ha="center", fontsize=9.5, color="#c2410c", fontweight="bold")
    b.set_xlim(-1.6, 11.8), b.set_ylim(0.0, 5.0)
    b.set_xticks([]), b.set_yticks([])
    for seite in b.spines.values():
        seite.set_visible(False)
    b.set_title("Die Leiter: Der Grad des Erzeugers entscheidet", fontsize=10.5, color=TINTE, loc="left")
    plt.tight_layout()
    plt.show()
