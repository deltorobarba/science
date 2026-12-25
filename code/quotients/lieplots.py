"""Notebook lie: Abbildungen (Kreis U(1) mit Tangente und Exponentialabbildung, Tafel Lie-Algebra, Lie-Gruppe und
diskrete Gruppe, Tangente auf der Kugel und Drehung am Kreis, Schleife und Klammer, Oszillator mit Zeitentwicklung,
die beiden Wege von der Tensoralgebra zu Qubit und Qudit, Phasen beim Vertauschen von Shift und Clock).

Farben: Blau = erste Sorte (X, exakt, auf der Gruppe), Orange = zweite Sorte (Y oder Z, Näherung, Lie-Algebra),
Grün = Hervorhebung (Klammer, Lücke, Exponentialabbildung), Violett = diskrete Gruppe, Grau = Hilfslinien.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from scipy.linalg import expm

import brackets
import oscillator
import qudits
import rotations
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


def _ebene(n):
    """Zwei Einheitsvektoren senkrecht zum Einheitsvektor n und zueinander."""
    hilf = np.array([0.0, 0.0, 1.0]) if abs(n[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = np.cross(hilf, n)
    e1 = e1 / np.linalg.norm(e1)
    return e1, np.cross(n, e1)


# ----- Schritte 1 und 2: Kreis, Tangente, Exponentialabbildung; Übersicht als Tafel; Fluss -----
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
        ("Oscillator: Clock and Shift", "Oszillator, Grad 1",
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


# ----- Schritt 2: Tangente auf der Kugel und Drehung am Kreis -----
def exp_rotation_figure(bogen=1.25, achse=(1, 1, 1), grad=120, schritte=(3, 6, 24)):
    """Links (3D): Tangentialvektor v am Nordpol p einer Kugel (orange) und Paralleltransport auf dem Großkreis bis
    exp_p(v) nach t = 1 (blau). Rechts (2D): Blick entlang der Drehachse auf einen Vektor – blau der exakte Kreisbogen
    exp(θK), orange die kleinen Tangentenschritte (1 + θK/N)^N."""
    n = np.asarray(achse, dtype=float) / np.linalg.norm(achse)
    theta = np.radians(grad)
    x = theta * rotations.generator(achse)
    e1, e2 = _ebene(n)

    fig = plt.figure(figsize=(12.8, 4.7))
    raster = fig.add_gridspec(1, 2, width_ratios=[1.08, 1.0], wspace=0.14)

    ax1 = fig.add_subplot(raster[0], projection="3d", computed_zorder=False)
    u, v_ang = np.linspace(0, 2 * np.pi, 52), np.linspace(0, np.pi, 32)
    ax1.plot_surface(np.outer(np.cos(u), np.sin(v_ang)), np.outer(np.sin(u), np.sin(v_ang)),
                     np.outer(np.ones_like(u), np.cos(v_ang)),
                     color="#dce6f2", alpha=0.16, linewidth=0, shade=True, antialiased=True, zorder=0)
    t_c = np.linspace(0, 2 * np.pi, 180)
    c0, s0, z0 = np.cos(t_c), np.sin(t_c), np.zeros_like(t_c)
    ax1.plot(c0, s0, z0, color=HELL, linewidth=0.95, zorder=1)
    ax1.plot(c0, z0, s0, color=HELL, linewidth=0.75, linestyle="--", zorder=1)
    ax1.plot(z0, c0, s0, color=HELL, linewidth=0.75, linestyle="--", zorder=1)
    p, u_dir, u_perp = np.array([0.0, 0.0, 1.0]), np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0])
    ecken = [p + sx * u_dir + sy * u_perp for sx, sy in [(-0.48, -0.52), (1.38, -0.52), (1.38, 0.52), (-0.48, 0.52)]]
    ax1.add_collection3d(Poly3DCollection([ecken], facecolor=ORANGE_HELL, edgecolor=ORANGE, alpha=0.22, linewidth=0.9, zorder=2))
    v_vec = bogen * u_dir
    ax1.quiver(*p, *v_vec, color=ORANGE, linewidth=2.6, arrow_length_ratio=0.12, zorder=6)
    v_tip = p + v_vec
    ax1.scatter(*v_tip, color=ORANGE, s=38, depthshade=False, zorder=7)
    ax1.text(*(v_tip + np.array([0.04, 0.0, 0.14])), "v ∈ T_p S²\n(verlässt die Kugel)", color=ORANGE,
             fontsize=8.4, fontweight="bold", ha="center", va="bottom", zorder=8)
    geo = np.array([np.cos(t * bogen) * p + np.sin(t * bogen) * u_dir for t in np.linspace(0, 1, 70)]) * 1.015
    ax1.plot(*geo.T, color=BLAU, linewidth=3.0, solid_capstyle="round", zorder=5)
    for t_mark in (0.38, 0.72, 1.0):
        pos = (np.cos(t_mark * bogen) * p + np.sin(t_mark * bogen) * u_dir) * 1.02
        tang = -np.sin(t_mark * bogen) * p + np.cos(t_mark * bogen) * u_dir
        ax1.quiver(*pos, *(0.36 * tang), color=GRUEN, linewidth=2.1, arrow_length_ratio=0.28, zorder=7)
    ende = np.cos(bogen) * p + np.sin(bogen) * u_dir
    drape = np.array([(1 - s) * v_tip + s * ende + 0.10 * np.sin(np.pi * s) * np.array([0.4, 0.0, 0.2]) for s in np.linspace(0, 1, 30)])
    ax1.plot(*drape.T, color=GRUEN, linewidth=1.6, linestyle="--", zorder=5)
    ax1.quiver(*drape[-6], *(drape[-1] - drape[-6]), color=GRUEN, linewidth=1.6, arrow_length_ratio=0.8, zorder=6)
    ax1.text(*(drape[15] + np.array([0.12, 0.0, 0.02])), "exp_p", color=GRUEN, fontsize=8.8, fontweight="bold", ha="left", va="center", zorder=8)
    ax1.scatter(*p, color=TINTE, s=54, depthshade=False, zorder=8)
    ax1.text(*(p + np.array([-0.14, 0.0, 0.14])), "Start p\n(t = 0)", color=TINTE, fontsize=8.6, fontweight="bold", ha="right", va="bottom", zorder=8)
    ax1.scatter(*ende, color=BLAU, s=58, depthshade=False, zorder=8)
    ax1.text(*(ende + np.array([0.14, 0.0, -0.22])), "exp_p(v)\n(t = 1)", color=BLAU, fontsize=8.8, fontweight="bold", ha="left", va="top", zorder=8)
    ax1.text(0.42, -0.35, 0.36, "Paralleltransport\n(bleibt tangential)", color=GRUEN, fontsize=8.2, ha="right", va="top", zorder=8)
    ax1.set_xlim(-1.05, 1.50), ax1.set_ylim(-1.15, 1.15), ax1.set_zlim(-1.05, 1.35)
    ax1.set_box_aspect((1.12, 1.0, 1.05), zoom=1.26), ax1.set_axis_off(), ax1.view_init(elev=18, azim=-78)
    ax1.set_title("Tangentialvektor auf einer Kugel: Paralleltransport → exp_p(v)", fontsize=10.3, color=TINTE, loc="left", pad=2)

    ax2 = fig.add_subplot(raster[1])
    kreis = np.linspace(0, 2 * np.pi, 300)
    ax2.plot(np.cos(kreis), np.sin(kreis), color=HELL, linewidth=1.0)
    t = np.linspace(0, theta, 200)
    ax2.plot(np.cos(t), np.sin(t), color=BLAU, linewidth=2.8, label="exakt: exp(θK)")
    for zahl, deck in zip(schritte, (1.0, 0.65, 0.4)):
        schritt = np.eye(3) + x / zahl
        punkte = np.array([np.linalg.matrix_power(schritt, k) @ e1 for k in range(zahl + 1)])
        ax2.plot(punkte @ e1, punkte @ e2, color=ORANGE, alpha=deck, linewidth=1.6, marker="o", markersize=3.5,
                 label=f"N = {zahl}: (1 + θK/N)^N")
    ax2.scatter([1], [0], color=TINTE, s=36, zorder=5)
    ax2.set_aspect("equal", adjustable="datalim")
    _achse(ax2, f"Drehung um {de(grad, 'g')}°: Blick entlang der Achse auf einen Vektor", "entlang des Startvektors", "quer dazu")
    ax2.legend(fontsize=8.2, frameon=False, loc="lower left")

    _titel(fig, "Exponentiation von der Tangente in die Gruppe: Paralleltransport auf der Kugel (links) und kleine Drehschritte am Kreis (rechts)")
    plt.subplots_adjust(left=0.01, right=0.98, top=0.87, bottom=0.12, wspace=0.14)
    plt.show()


# ----- Schritte 4 und 5: Schleife und Klammer; Spur und Fläche -----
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


# ----- Schritte 8 und 10: der Oszillator, Zeitentwicklung als Drehung; Shift-Operator -----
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


# ----- Schritt 14: von der Weyl-Algebra zu Qubit und Qudit -----
def _feld(ax, x, y, breite, hoehe, farben, name, zeilen):
    """Kasten mit Namen (fett, farbig) und einigen Zeilen darunter; y ist die Mitte."""
    hell, rand, dunkel = farben
    ax.add_patch(FancyBboxPatch((x, y - hoehe / 2), breite, hoehe, boxstyle="round,pad=0.02,rounding_size=0.1", facecolor=hell,
                                edgecolor=rand, linewidth=1.3, zorder=2))
    ax.text(x + breite / 2, y + hoehe / 2 - 0.3, name, ha="center", va="center", fontsize=10.2, fontweight="bold", color=dunkel, zorder=4)
    for k, zeile in enumerate(zeilen):
        ax.text(x + breite / 2, y + hoehe / 2 - 0.72 - 0.36 * k, zeile, ha="center", va="center", fontsize=9.3, color=TINTE, zorder=4)


def bridge_figure():
    """Zwei Wege von der Tensoralgebra zu den Operatoren des Quantencomputers. Oben: Weyl-Algebra (Quotient), ihre
    Exponentiale vom Grad 1 (Heisenberg-Weyl-Gruppe), ein Gitter (Shift und Clock), dann der Quotient X^d = Z^d = 1:
    alle d×d-Matrizen, das Qudit. Unten: Clifford-Algebra (Quotient) und ihre Darstellung durch Matrizen: das Qubit.
    Für d = 2 enden beide Wege in derselben Algebra. Orange: Algebra, Blau: Gruppe, Violett: Gruppe auf dem Gitter,
    Grün: Matrizen."""
    fig, ax = plt.subplots(figsize=(13.5, 5.9))
    fig.subplots_adjust(left=0.005, right=0.995, top=0.94, bottom=0.01)
    ax.set_xlim(0, 14), ax.set_ylim(-0.25, 6.3)
    ax.set_xticks([]), ax.set_yticks([])
    for seite in ax.spines.values():
        seite.set_visible(False)
    grau, orange, blau = (LEER, GRAU, TINTE), (ORANGE_HELL, ORANGE, ORANGE_DUNKEL), (BLAU_HELL, BLAU, BLAU_DUNKEL)
    violett, gruen = (VIOLETT_HELL, VIOLETT, VIOLETT_DUNKEL), (GRUEN_HELL, GRUEN, GRUEN_DUNKEL)
    spalten, breite, hoehe, oben, unten, mitte = [0.08, 2.97, 5.86, 8.75, 11.64], 2.28, 1.62, 5.0, 1.65, 3.32
    _feld(ax, spalten[0], mitte, breite, hoehe, grau, "Tensoralgebra T(V)", ["alle Produkte", "zweier Erzeuger,", "keine Relation"])
    _feld(ax, spalten[1], oben, breite, hoehe, orange, "Weyl-Algebra", [r"$QP - PQ = i$", "alle Polynome in $Q$, $P$;", "keine endlichen Matrizen"])
    _feld(ax, spalten[2], oben, breite, hoehe, blau, "Heisenberg-Weyl-Gruppe", [r"$e^{u}$ mit $u = i(pQ - qP)$", r"$e^{u} e^{v} = e^{\omega(u, v)}\, e^{v} e^{u}$",
                                                                               "aus der Differenz: Phase"])
    _feld(ax, spalten[3], oben, breite, hoehe, violett, "Shift und Clock", [r"$X = e^{-i\ell P}$,  $Z = e^{i\ell Q}$", r"$ZX = \zeta\, XZ$",
                                                                           r"$\zeta = e^{2\pi i/d}$"])
    _feld(ax, spalten[4], oben, breite, hoehe, gruen, "Qudit", [r"alle $d \times d$-Matrizen", r"Basis: $d^2$ Monome $X^s Z^t$", r"$X$, $Z$ unitär"])
    _feld(ax, spalten[1], unten, breite, hoehe, orange, "Clifford-Algebra Cl(2, 0)", [r"$aa = bb = 1$,  $ba = -ab$", "Basis 1, $a$, $b$, $ab$:", "endliche Matrizen"])
    _feld(ax, spalten[4], unten, breite, hoehe, gruen, "Qubit", [r"alle $2 \times 2$-Matrizen", r"Basis 1, $X$, $Z$, $XZ = -iY$", "hermitesch und unitär"])
    rechts = lambda k: spalten[k] + breite + 0.07
    links = lambda k: spalten[k] - 0.07
    knick = spalten[0] + 0.5                                                          # von T(V) zu den beiden Quotienten
    for hoch in (oben, unten):
        start = (knick, mitte + np.sign(hoch - mitte) * (hoehe / 2 + 0.07))
        _pfeil(ax, start, (links(1), hoch), ORANGE_DUNKEL, breite=2.0, connectionstyle="angle,angleA=90,angleB=180,rad=8")
    for hoch, seite, ideal, form in ((oben, 1, r"Ideal: $uv - vu - \omega(u, v)$", "antisymmetrische Form $\\omega$"),
                                     (unten, -1, r"Ideal: $uv + vu - 2\,g(u, v)$", "symmetrische Form $g$")):
        ax.text(knick + 0.2, hoch + seite * 0.24, "Quotient", ha="left", va="center", fontsize=10.5, fontweight="bold", color=ORANGE_DUNKEL)
        ax.text(knick + 0.2, hoch - 0.3 if seite > 0 else hoch + 0.6, ideal, ha="left", va="center", fontsize=8.8, color=GRAU)
        ax.text(knick + 0.2, hoch - 0.6 if seite > 0 else hoch + 0.3, form, ha="left", va="center", fontsize=8.8, color=GRAU)
    schritte = [(1, "exp", "Elemente vom Grad 1", BLAU_DUNKEL), (2, "Gitter", r"$\ell^2 = 2\pi/d$", VIOLETT_DUNKEL),
                (3, "Quotient", r"Ideal: $X^d - 1$, $Z^d - 1$", GRUEN_DUNKEL)]
    for k, name, satz, farbe in schritte:
        _pfeil(ax, (rechts(k), oben), (links(k + 1), oben), farbe, breite=2.0)
        x = (rechts(k) + links(k + 1)) / 2
        ax.text(x, oben + hoehe / 2 + 0.28, name, ha="center", va="center", fontsize=10.5, fontweight="bold", color=farbe)
        ax.text(x, oben - hoehe / 2 - 0.26, satz, ha="center", va="center", fontsize=8.8, color=GRAU)
    _pfeil(ax, (rechts(1), unten), (links(4), unten), GRUEN_DUNKEL, breite=2.0)
    x = (rechts(1) + links(4)) / 2
    ax.text(x, unten + 0.3, "Darstellung durch Matrizen:  $a = X$,  $b = Z$", ha="center", va="center", fontsize=10.5, fontweight="bold",
            color=GRUEN_DUNKEL)
    ax.text(x, unten - 0.3, "kein Exponential nötig: Die Erzeuger sind schon unitär und die Algebra ist endlich", ha="center", va="center",
            fontsize=8.8, color=GRAU)
    x = spalten[4] + breite / 2
    ax.add_patch(FancyArrowPatch((x, oben - hoehe / 2 - 0.1), (x, unten + hoehe / 2 + 0.1), arrowstyle="<|-|>", mutation_scale=14, linewidth=2.0,
                                 color=TINTE, zorder=6, shrinkA=0, shrinkB=0))
    ax.text(x - 0.16, mitte + 0.17, r"$d = 2$,  $\zeta = -1$:", ha="right", va="center", fontsize=10.5, fontweight="bold", color=TINTE)
    ax.text(x - 0.16, mitte - 0.17, "dieselbe Algebra", ha="right", va="center", fontsize=10.5, fontweight="bold", color=TINTE)
    ax.text((spalten[2] + spalten[3] + breite) / 2, mitte + 0.17, "oberer Weg: jedes $d$, über Bosonen (Oszillator)", ha="center", va="center",
            fontsize=9.6, color=GRAU)
    ax.text((spalten[2] + spalten[3] + breite) / 2, mitte - 0.17, "unterer Weg: nur $d = 2$, über Fermionen", ha="center", va="center",
            fontsize=9.6, color=GRAU)
    ax.text(0.1, 0.22, r"Auch direkt ein Quotient: Über den Erzeugern $X$ und $Z$ ist das Qudit  $T(V)/(ZX - \zeta\, XZ,\; X^d - 1,\; Z^d - 1)$,"
            "  die verallgemeinerte Clifford-Algebra.", fontsize=9.6, color=TINTE, va="center")
    ax.text(0.1, -0.12, "Orange: Algebra (Summen und Produkte).   Blau: Gruppe (nur Produkte, stetige Parameter).   Violett: Gruppe auf dem "
            "Gitter.   Grün: Matrizen.", fontsize=9.3, color=GRAU, va="center")
    _titel(fig, "Zwei Wege von der Tensoralgebra zu den Operatoren: über die Weyl-Algebra zum Qudit, über die Clifford-Algebra zum Qubit")
    plt.show()


def _phasentafel(ax, d, titel):
    """Tafel der Phasen beim Vertauschen zweier Monome: Zeile u, Spalte v, Eintrag ζᵏ mit D_u·D_v = ζᵏ·D_v·D_u. Gibt den
    Titel zurück (die Achsen sind verschieden hoch, die Titel setzt das Bild auf eine gemeinsame Höhe)."""
    punkte, tafel, _ = qudits.exchange(d)
    namen, m = [qudits.monomial_name(u) for u in punkte], d * d
    farben = [BLAU_HELL, ORANGE_HELL] if d == 2 else [BLAU_HELL, VIOLETT_HELL, GRUEN_HELL, ORANGE_HELL, HELL]
    dunkel = [BLAU_DUNKEL, ORANGE_DUNKEL] if d == 2 else [BLAU_DUNKEL, VIOLETT_DUNKEL, GRUEN_DUNKEL, ORANGE_DUNKEL, TINTE]
    zeichen = ["1", "−1"] if d == 2 else ["1", "ζ"] + ["ζ" + str(k).translate(HOCH) for k in range(2, d)]
    schrift = 12 if d == 2 else 9.5 if d == 3 else 7
    for i in range(m):
        for j in range(m):
            k = tafel[i, j]
            ax.add_patch(plt.Rectangle((j, m - 1 - i), 1, 1, facecolor=farben[k], edgecolor="white", linewidth=1.6))
            ax.text(j + 0.5, m - 0.5 - i, zeichen[k], ha="center", va="center", fontsize=schrift, color=dunkel[k],
                    fontweight="bold" if k else "normal")
    for i, name in enumerate(namen):
        ax.text(-0.12, m - 0.5 - i, name, ha="right", va="center", fontsize=schrift, color=TINTE)
        ax.text(i + 0.5, m + 0.12, name, ha="center", va="bottom", fontsize=schrift, color=TINTE)
    ax.text(-0.12, m + 0.12, "u \\ v", ha="right", va="bottom", fontsize=8.5, color=GRAU)
    ax.set_xlim(-0.22 * m - 0.3, m + 0.05), ax.set_ylim(-0.12 * m - 0.2, m + 0.12 * m + 0.25)
    ax.set_aspect("equal"), ax.set_axis_off()
    return titel


def qudit_figure(d=3, stufen=(2, 3, 4, 5, 6, 8, 12, 24)):
    """Links die Phase ζ = e^(2πi/d) in ZX = ζ·XZ auf dem Einheitskreis für mehrere d: bei d = 2 das Vorzeichen −1
    (Clifford-Relation), für d → ∞ geht sie gegen 1 (Weyl-Relation als Grenzfall). Mitte und rechts die Phase beim
    Vertauschen zweier Monome XˢZᵗ für das Qubit (±1) und für ein Qudit mit d Zuständen (Potenzen von ζ)."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.5, 5.4), width_ratios=[1.2, 0.86, 1.3])
    titel = ["Phase statt Vorzeichen:  $ZX = \\zeta\\, XZ$"]
    _kreisbild(a, "", (-2.05, 2.05, -1.72, 1.6), tangente=False)
    weiss = dict(facecolor="white", edgecolor="none", pad=1.5)                    # über den Achsenlinien
    for k in stufen:
        winkel = 2 * np.pi / k
        richtung = np.array([np.cos(winkel), np.sin(winkel)])
        a.scatter(*richtung, color=ORANGE if k == 2 else VIOLETT, s=70 if k == 2 else 44, zorder=8)
        if k > 2:
            a.text(*(1.17 * richtung), str(k), color=VIOLETT_DUNKEL, fontsize=9.5, ha="center", va="center")
    w = np.linspace(np.pi - 0.2, 0.2, 80)
    a.plot(0.72 * np.cos(w), 0.72 * np.sin(w), color=GRAU, linewidth=1.6, zorder=3)
    _pfeil(a, (0.72 * np.cos(w[-2]), 0.72 * np.sin(w[-2])), (0.72 * np.cos(w[-1]), 0.72 * np.sin(w[-1])), GRAU, breite=0, kopf=13, z=4)
    a.text(0, 0.46, "$d$ wächst", color=GRAU, fontsize=9.5, ha="center", va="center", bbox=weiss)
    a.text(0, 1.42, "Zahl $d$ der Zustände", color=VIOLETT_DUNKEL, fontsize=9.5, ha="center", va="center", bbox=weiss)
    for x, seite, farbe, zeilen in ((-1.1, "right", ORANGE_DUNKEL, ("$d = 2$:  $\\zeta = -1$", "$ZX = -XZ$", "Clifford: Qubit")),
                                    (1.1, "left", BLAU_DUNKEL, ("$d \\to \\infty$:  $\\zeta \\to 1$", "$QP - PQ = i$", "Weyl: Oszillator"))):
        for k, zeile in enumerate(zeilen):
            a.text(x, -0.28 - 0.29 * k, zeile, color=farbe, fontsize=10.5 if k == 0 else 10, fontweight="bold" if k == 0 else "normal",
                   ha=seite, va="center")
    a.text(0, -1.3, "$\\zeta = e^{2\\pi i/d}$:  der Faktor beim Vertauschen von Shift und Clock", color=TINTE, fontsize=9.6, ha="center", va="center",
           bbox=weiss)
    a.text(0, -1.57, "nur für $d = 2$ ein Vorzeichen, sonst eine komplexe Phase", color=GRAU, fontsize=9.3, ha="center", va="center", bbox=weiss)
    titel.append(_phasentafel(b, 2, "Qubit ($d = 2$):  Vorzeichen $\\pm 1$"))
    b.text(1.6, -0.42, "blau: vertauschen,  orange: antikommutieren", color=GRAU, fontsize=9, ha="center", va="center")
    name = "Qutrit" if d == 3 else "Qudit"
    titel.append(_phasentafel(c, d, f"{name} ($d = {d}$):  Phasen $1, \\zeta, \\dots, \\zeta^{{{d - 1}}}$"))
    c.text(d * d / 2 - 0.5, -0.1 * d * d - 0.05, "Zeile $u$, Spalte $v$:  $D_u D_v = \\zeta^{\\omega(u, v)}\\, D_v D_u$,  $\\omega$ modulo $d$", color=GRAU,
           fontsize=9, ha="center", va="center")
    _titel(fig, "Qubit und Qudit: Vertauschen zweier Monome $X^s Z^t$ gibt eine Phase; nur für $d = 2$ ist sie ein Vorzeichen")
    plt.subplots_adjust(left=0.01, right=0.99, top=0.84, bottom=0.02, wspace=0.06)
    for achse, text in zip((a, b, c), titel):
        fig.text(achse.get_position(original=True).x0 + 0.004, 0.865, text, fontsize=10.5, color=TINTE, ha="left", va="center")
    plt.show()
