"""Notebook lie: Abbildungen (Kreis U(1) mit Tangente und Exponentialabbildung, Tafel Lie-Algebra, Lie-Gruppe und
diskrete Gruppe je Teil des Notebooks, Drehung aus kleinen Schritten und Exponentialreihe, Schleife und Klammer, BCH
und Trotter, SU(2) über SO(3), Oszillator mit Zeitentwicklung als Drehung, Shift-Operator, Leiter der Grade).

Farben: Blau = erste Sorte (X, exakt, auf der Gruppe), Orange = zweite Sorte (Y oder Z, Näherung, Lie-Algebra),
Grün = Hervorhebung (Klammer, Lücke, Exponentialabbildung), Violett = diskrete Gruppe, Grau = Hilfslinien.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from numpy.polynomial.hermite import hermval
from scipy.linalg import expm

import brackets
import oscillator
import rotations
import su2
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


def flow_figure(bogen=1.25):
    """Links (3D): Ein Tangentialvektor v am Nordpol p einer Kugel (orange) ragt in die Tangentialebene hinaus; beim
    Paralleltransport bleibt er tangential und landet nach t = 1 auf dem Großkreis bei exp_p(v) (blau). Rechts (2D):
    Ein lineares Vektorfeld x ↦ Ax (graue Pfeile); folgt man den Pfeilen von t = 0 bis t = 1, entsteht genau der
    Fluss p ↦ e^A p."""
    fig = plt.figure(figsize=(13, 4.7))
    raster = fig.add_gridspec(1, 2, width_ratios=[1.02, 1.10], wspace=0.10)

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
    ax1.set_box_aspect((1.12, 1.0, 1.05), zoom=1.28), ax1.set_axis_off(), ax1.view_init(elev=18, azim=-78)
    ax1.set_title("Tangentialvektor auf einer Kugel: Paralleltransport → exp_p(v)", fontsize=10.3, color=TINTE, loc="left", pad=2)

    ax2 = fig.add_subplot(raster[1])
    mat = np.array([[-0.22, -1.05], [1.05, -0.22]])
    gx, gy = np.meshgrid(np.linspace(-1.7, 1.7, 13), np.linspace(-1.55, 1.55, 11))
    ax2.quiver(gx, gy, mat[0, 0] * gx + mat[0, 1] * gy, mat[1, 0] * gx + mat[1, 1] * gy,
               color="#b8c4d2", angles="xy", scale_units="xy", scale=5.8, width=0.004, headwidth=3.6, zorder=1)
    ax2.axhline(0, color=LEER, linewidth=0.9, zorder=0), ax2.axvline(0, color=LEER, linewidth=0.9, zorder=0)
    starts = (np.array([1.25, -0.35]), np.array([-1.25, 0.55]), np.array([-0.25, -1.25]))
    t_flow, t_after = np.linspace(0, 1, 80), np.linspace(1, 1.8, 40)
    for k, p0 in enumerate(starts):
        weg = np.array([expm(t * mat) @ p0 for t in t_flow])
        danach = np.array([expm(t * mat) @ p0 for t in t_after])
        ax2.plot(danach[:, 0], danach[:, 1], color=BLAU, linewidth=1.2, linestyle=":", alpha=0.55, zorder=2)
        ax2.plot(weg[:, 0], weg[:, 1], color=BLAU, linewidth=2.6 if k == 0 else 2.0, zorder=4)
        ax2.annotate("", weg[45], weg[40], arrowprops={"arrowstyle": "-|>", "color": BLAU, "linewidth": 2.2}, zorder=5)
        if k == 0:
            v0 = mat @ p0
            ax2.annotate("", p0 + 0.38 * v0, p0, arrowprops={"arrowstyle": "-|>", "color": ORANGE, "linewidth": 2.4, "shrinkA": 0, "shrinkB": 0}, zorder=6)
            ax2.text(*(p0 + 0.38 * v0 + np.array([0.08, 0.04])), "Startgeschw.\nAp", color=ORANGE, fontsize=8.3, fontweight="bold",
                     ha="left", va="bottom", bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.80, "pad": 1.2}, zorder=7)
            ax2.text(p0[0] + 0.08, p0[1] - 0.08, "p (t = 0)", color=TINTE, fontsize=8.5, fontweight="bold", ha="left", va="top",
                     bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.80, "pad": 1.2}, zorder=7)
            ax2.text(weg[-1, 0] + 0.10, weg[-1, 1] + 0.08, "e^A p (t = 1)", color=GRUEN, fontsize=8.8, fontweight="bold",
                     ha="left", va="bottom", bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.84, "pad": 1.2}, zorder=7)
        ax2.scatter(*p0, color=TINTE, s=48, zorder=7), ax2.scatter(*weg[-1], color=GRUEN, s=56, zorder=7)
    griffe = [Line2D([], [], marker="o", linestyle="", color=TINTE, markersize=5.5, label="Startpunkt p (t = 0)"),
              Line2D([], [], color=BLAU, linewidth=2.4, label="Fluss γ(t) = e^(tA) p"),
              Line2D([], [], marker="o", linestyle="", color=GRUEN, markersize=6, label="Zielpunkt e^A p (t = 1)"),
              Line2D([], [], color=ORANGE, linewidth=2.2, label="Feldvektor Ap")]
    ax2.legend(handles=griffe, fontsize=7.8, frameon=True, facecolor="white", edgecolor=HELL, framealpha=0.92, loc="upper left")
    ax2.set_xlim(-1.82, 1.92), ax2.set_ylim(-1.62, 1.62), ax2.set_aspect("equal")
    _achse(ax2, "Lineares Vektorfeld x ↦ Ax: 1 Zeiteinheit Fluss = Matrixexponential e^A", "x₁", "x₂")
    _titel(fig, "Exponentiation als Reise über t = 1: Paralleltransport auf einer Fläche (links) und Fluss in einem Vektorfeld (rechts)")
    plt.subplots_adjust(left=0.01, right=0.98, top=0.87, bottom=0.11, wspace=0.10)
    plt.show()


# ----- Schritt 3: Drehung aus kleinen Schritten und Exponentialreihe -----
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


def trace_figure(spur=0.6):
    """Links: Matrix A mit Spur(A) = 0 — ein Quadrat verformt sich unter e^(tA), aber seine Fläche bleibt exakt 1,00
    (det(e^(tA)) = e^0 = 1). Rechts: Matrix A + (spur/2)·I — die Fläche wächst exakt wie e^(t · Spur)."""
    a_null = np.array([[0.45, -0.55], [0.35, -0.45]])
    a_pos = a_null + (spur / 2.0) * np.eye(2)
    quad = np.array([[-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.5, 0.5]]).T
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.4))
    gx, gy = np.meshgrid(np.linspace(-1.7, 1.7, 13), np.linspace(-1.45, 1.45, 11))
    for ax, mat, titel in ((ax1, a_null, "Spur(A) = 0: Fläche bleibt exakt 1  (det e^(tA) = 1)"),
                           (ax2, a_pos, f"Spur(A) = +{de(np.trace(a_pos), '.1f')}: Fläche wächst wie e^(t · Spur(A))")):
        ax.quiver(gx, gy, mat[0, 0] * gx + mat[0, 1] * gy, mat[1, 0] * gx + mat[1, 1] * gy,
                  color="#c4ceda", angles="xy", scale_units="xy", scale=4.2, width=0.0038, headwidth=3.6, zorder=1)
        ax.axhline(0, color=LEER, linewidth=0.9, zorder=0), ax.axvline(0, color=LEER, linewidth=0.9, zorder=0)
        for t, farbe, hell in zip((0.0, 0.5, 1.0), (BLAU, GRUEN, ORANGE), (BLAU_HELL, GRUEN_HELL, ORANGE_HELL)):
            m = expm(t * mat)
            ax.add_patch(Polygon((m @ quad).T, closed=True, facecolor=hell, edgecolor=farbe, linewidth=2.0,
                                 alpha=0.55 if t > 0 else 0.75,
                                 label=f"t = {de(t, 'g')}: Fläche = {de(abs(np.linalg.det(m)), '.2f')}  (e^(t·Spur) = {de(np.exp(t * np.trace(mat)), '.2f')})",
                                 zorder=3 + int(t * 2)))
        ax.set_xlim(-1.85, 1.85), ax.set_ylim(-1.45, 1.45), ax.set_aspect("equal")
        _achse(ax, titel, "x₁", "x₂")
        ax.legend(fontsize=8.0, frameon=True, facecolor="white", edgecolor=HELL, framealpha=0.92, loc="upper left")
    _titel(fig, "Geometrische Bedeutung der Spur: det(e^(tA)) = e^(t · Spur(A)) — deshalb heißt „det = 1“ in der Lie-Algebra „Spur = 0“")
    plt.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()


# ----- Schritt 6: BCH und Trotter -----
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


# ----- Schritt 7: SU(2) über SO(3) -----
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


def _gauss_deriv(x, n):
    """Exakte n-te Ableitung von f(x) = exp(−x²) über Hermite-Polynome: (−1)^n H_n(x) exp(−x²)."""
    return ((-1) ** n) * hermval(x, [0.0] * n + [1.0]) * np.exp(-x * x)


def shift_figure(a=0.9, ordnungen=(1, 3, 6, 12)):
    """Links: Lösung G(t, x) = f(x − t) von ∂G/∂t = −∂G/∂x in der (x, t)-Ebene (45°-Verschiebung bis t = a). Rechts:
    Die Operator-Exponentialreihe ∑ ((−a)ⁿ/n!) (d/dx)ⁿ f(x) baut aus den Ableitungen am Startpunkt (blau) das
    verschobene Wellenpaket f(x − a) (orange) auf."""
    xs = np.linspace(-3.0, 3.8, 300)
    t_max = max(2.0 * a, 1.6)
    ts = np.linspace(0.0, t_max, 140)
    x_g, t_g = np.meshgrid(xs, ts)
    g = np.exp(-((x_g - t_g) ** 2))
    blau_map = LinearSegmentedColormap.from_list("nur_blau", ["white", BLAU])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.4), width_ratios=[1.0, 1.18])
    ax1.contourf(xs, ts, g, levels=np.linspace(0.05, 1.0, 11), cmap=blau_map)
    for x0 in (-1.0, 0.0, 1.0):
        ax1.plot(x0 + ts, ts, color=ORANGE if x0 == 0.0 else GRAU, linewidth=1.6 if x0 == 0.0 else 0.9,
                 linestyle="--", alpha=0.85, zorder=3)
    ax1.axhline(a, color=ORANGE, linewidth=1.0, linestyle=":", zorder=3)
    ax1.annotate("", (a, a), (0.0, 0.0), arrowprops={"arrowstyle": "-|>", "color": ORANGE, "linewidth": 2.6, "shrinkA": 0, "shrinkB": 0}, zorder=5)
    ax1.scatter([0.0], [0.0], color=BLAU, s=56, zorder=6), ax1.scatter([a], [a], color=ORANGE, s=56, zorder=6)
    ax1.text(0.18, 0.06, "Start t = 0: f(x)", color=TINTE, fontsize=8.4, ha="left", va="bottom",
             bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.84, "pad": 1.5})
    ax1.text(a + 0.18, a, f"Ziel t = a = {de(a, 'g')}: f(x − a)", color=ORANGE, fontsize=8.5, fontweight="bold",
             ha="left", va="center", bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.86, "pad": 1.5})
    ax1.text(a / 2 - 0.14, a / 2 + 0.22, "45°-Reise\n∂G/∂t = −∂G/∂x", color=ORANGE, fontsize=8.4, fontweight="bold",
             ha="right", va="bottom", bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.86, "pad": 1.5})
    ax1.set_xlim(-1.5, 2.8), ax1.set_ylim(-0.08, t_max), ax1.set_aspect("equal", adjustable="datalim")
    _achse(ax1, "Reise-Sicht (PDE): ∂G/∂t = −∂G/∂x schiebt um 45°", "Ort x", "Zeit t")

    f0, fa = np.exp(-xs * xs), np.exp(-((xs - a) ** 2))
    ax2.plot(xs, f0, color=BLAU, linewidth=2.2, label="Start f(x) = e^(−x²)")
    ax2.plot(xs, fa, color=ORANGE, linewidth=2.8, label=f"Ziel f(x − a) = e^(−a d/dx) f(x),  a = {de(a, 'g')}")
    for n_max, farbe, ls in zip(ordnungen, (GRAU, "#9aa5b4", GRUEN, TINTE), (":", "-.", "--", (0, (2, 2)))):
        summe, fak = np.zeros_like(xs), 1.0
        for n in range(n_max + 1):
            if n > 0:
                fak *= n
            summe = summe + ((-a) ** n / fak) * _gauss_deriv(xs, n)
        err = np.abs(summe - fa).max()
        ax2.plot(xs, summe, color=farbe, linewidth=1.6 if n_max < 12 else 2.0, linestyle=ls,
                 label=f"Reihe bis N = {n_max} (max. Fehler {de(err, '.1e') if err < 0.01 else de(err, '.2f')})")
    ax2.annotate("", (a, 1.06), (0.0, 1.06), arrowprops={"arrowstyle": "-|>", "color": ORANGE, "linewidth": 1.8})
    ax2.text(a / 2, 1.11, f"Shift um +{de(a, 'g')}", color=ORANGE, fontsize=8.6, fontweight="bold", ha="center", va="bottom")
    ax2.set_xlim(-2.9, 3.2), ax2.set_ylim(-0.48, 1.32)
    _achse(ax2, "Reihen-Sicht: ∑ ((−a)ⁿ/n!) (d/dx)ⁿ f(x) baut f(x − a)", "Ort x", "Wert")
    ax2.legend(fontsize=7.7, frameon=False, loc="upper left")
    _titel(fig, f"Ableitung wird Verschiebung: e^(−iaP) f(x) = e^(−a d/dx) f(x) = f(x − a) für a = {de(a, 'g')}")
    plt.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()


# ----- Schritt 11: die Leiter der Grade -----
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
