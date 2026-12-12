"""Notebook lie: Abbildungen (Reihenfolge von Drehungen auf der Kugel, Geometrie des Erzeugers K, Drehung aus kleinen
Schritten, Schleife und Klammer, BCH und Trotter, Schraube und Arm, SU(2) über SO(3), Leitern der Gewichte, Oszillator
in endlicher Größe, Verschiebungen im Phasenraum, vom Oszillator zu den Gattern, Oszillator auf dem Gitter, Clock und
Shift, Clifford-Gatter auf der Bloch-Kugel, Tableau, Gauß-Zustände, Leiter der Grade).

Farben: Blau = erste Sorte (X, exakt, auf der Gruppe), Orange = zweite Sorte (Y oder Z, Näherung, Einträge gemittelt),
Grün = Hervorhebung (Klammer, Lücke, dritte Achse), Grau = Hilfslinien.
"""
import itertools

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Polygon
from scipy.linalg import expm

import brackets
import clifford
import gaussian
import motions
import oscillator
import qho
import rotations
import su2
import tableau
import weyl
from brackets import de

BLAU, ORANGE, GRUEN, TINTE, GRAU = "#257de0", "#f47230", "#00b894", "#1a2028", "#56616f"
HELL, LEER = "#d9dee4", "#eef1f4"
BLAU_HELL, ORANGE_HELL, GRUEN_HELL = "#d6e6f9", "#fde0d1", "#c9f0e6"
VIOLETT = "#8e6bd8"
NUR_BLAU = LinearSegmentedColormap.from_list("nur_blau", ["white", BLAU])
ZWEI = LinearSegmentedColormap.from_list("zwei", [ORANGE, "white", BLAU])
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


# ----- Einführung -----
def _globus(ax, elev=22, azim=-40):
    """Halbtransparente Einheitskugel mit Äquator, Meridianen und Koordinatenachsen."""
    u, v = np.linspace(0, 2 * np.pi, 56), np.linspace(0, np.pi, 36)
    ax.plot_surface(np.outer(np.cos(u), np.sin(v)), np.outer(np.sin(u), np.sin(v)), np.outer(np.ones_like(u), np.cos(v)),
                    color="#dce6f2", alpha=0.14, linewidth=0, shade=True, antialiased=True, zorder=0)
    t = np.linspace(0, 2 * np.pi, 180)
    c, s, z0 = np.cos(t), np.sin(t), np.zeros_like(t)
    ax.plot(c, s, z0, color=HELL, linewidth=1.0, zorder=1)
    ax.plot(c, z0, s, color=HELL, linewidth=0.85, linestyle="--", zorder=1)
    ax.plot(z0, c, s, color=HELL, linewidth=0.85, linestyle="--", zorder=1)
    for breite in (-45, 45):
        r, h = np.cos(np.radians(breite)), np.sin(np.radians(breite))
        ax.plot(r * c, r * s, np.full_like(t, h), color=LEER, linewidth=0.7, zorder=1)
    for k, name in enumerate("xyz"):
        e = np.eye(3)[k]
        ax.plot(*zip(-1.12 * e, 1.12 * e), color="#c4ccd6", linewidth=0.9, zorder=1)
        ax.text(*(1.24 * e), name, color=GRAU, fontsize=9.5, ha="center", va="center", zorder=2)
    ax.text(0, -1.24, 0, "−y", color=GRAU, fontsize=9.5, ha="center", va="center", zorder=2)
    ax.set_xlim(-1.15, 1.15), ax.set_ylim(-1.15, 1.15), ax.set_zlim(-1.15, 1.15)
    ax.set_box_aspect((1, 1, 1), zoom=1.36), ax.set_axis_off(), ax.view_init(elev=elev, azim=azim)


def _bogen(ax, start, erzeuger, winkel, farbe, lw=2.8, radius=1.02, zorder=5):
    """Kreisbogen auf der Kugel unter exp(t · erzeuger) · start für t von 0 bis winkel (Radiant)."""
    punkte = np.array([expm(t * erzeuger) @ start for t in np.linspace(0, winkel, 60)]) * radius
    ax.plot(*punkte.T, color=farbe, linewidth=lw, solid_capstyle="round", zorder=zorder)
    if len(punkte) > 8 and np.linalg.norm(punkte[-1] - punkte[-8]) > 1e-6:
        ax.quiver(*punkte[-8], *(punkte[-1] - punkte[-8]), color=farbe, linewidth=lw, arrow_length_ratio=0.72, zorder=zorder + 1)
    return expm(winkel * erzeuger) @ start


def _drehring(ax, achse, ort, farbe, r=0.18, start=0.25 * np.pi, ende=1.85 * np.pi, zorder=6):
    """Gekrümmter Drehpfeil um eine Achse nach der Rechte-Hand-Regel."""
    n = np.asarray(achse, dtype=float) / np.linalg.norm(achse)
    e1, e2 = _ebene(n)
    ring = np.array([ort + r * (np.cos(a) * e1 + np.sin(a) * e2) for a in np.linspace(start, ende, 50)])
    ax.plot(*ring.T, color=farbe, linewidth=2.1, solid_capstyle="round", zorder=zorder)
    ax.quiver(*ring[-7], *(ring[-1] - ring[-7]), color=farbe, linewidth=2.1, arrow_length_ratio=0.85, zorder=zorder + 1)


def order_figure(eps_grad=40):
    """Drei Globusse zum Einführungsbeispiel: links erst 90° um x, dann 90° um y (z → −y → −y); Mitte erst 90° um y,
    dann 90° um x (z → x → x); rechts kleine Drehungen um den Winkel ε — der grüne Abstand zwischen beiden Endpunkten
    ist eine Drehung um ε² um die dritte Achse z."""
    fig = plt.figure(figsize=(13, 4.7))
    raster = fig.add_gridspec(1, 3, wspace=0.04)
    z0, viertel = np.array([0.0, 0.0, 1.0]), np.pi / 2

    a = fig.add_subplot(raster[0], projection="3d", computed_zorder=False)
    _globus(a)
    a.quiver(0, 0, 0, *z0, color=TINTE, linewidth=1.7, alpha=0.45, linestyle="--", arrow_length_ratio=0.14, zorder=3)
    a.scatter(*z0, color=TINTE, s=44, depthshade=False, zorder=6)
    a.text(0.10, 0.08, 1.08, "Start: z", color=TINTE, fontsize=8.5, ha="left", va="bottom", zorder=7)
    p1 = _bogen(a, z0, rotations.LX, viertel, BLAU, lw=3.0)
    a.quiver(0, 0, 0, *p1, color=BLAU, linewidth=3.0, arrow_length_ratio=0.14, zorder=5)
    a.scatter(*p1, color=BLAU, s=54, depthshade=False, zorder=7)
    _drehring(a, (0, 1, 0), 0.68 * p1, ORANGE)
    a.text(-0.04, -1.06, -0.26, "Ende: −y\n(bleibt fest)", color=BLAU, fontsize=8.8, fontweight="bold", ha="center", va="top", zorder=7)
    a.text(0.0, -0.68, 0.88, "1) 90° um x", color=BLAU, fontsize=8.5, ha="right", va="bottom", zorder=7)
    a.text(0.06, -0.58, 0.28, "2) 90° um y", color=ORANGE, fontsize=8.5, ha="left", va="bottom", zorder=7)
    a.set_title("Erst um x, dann um y:  z → −y → −y", fontsize=10.3, color=TINTE, loc="left", pad=4)

    b = fig.add_subplot(raster[1], projection="3d", computed_zorder=False)
    _globus(b)
    b.quiver(0, 0, 0, *z0, color=TINTE, linewidth=1.7, alpha=0.45, linestyle="--", arrow_length_ratio=0.14, zorder=3)
    b.scatter(*z0, color=TINTE, s=44, depthshade=False, zorder=6)
    b.text(0.10, 0.08, 1.08, "Start: z", color=TINTE, fontsize=8.5, ha="left", va="bottom", zorder=7)
    p2 = _bogen(b, z0, rotations.LY, viertel, ORANGE, lw=3.0)
    b.quiver(0, 0, 0, *p2, color=ORANGE, linewidth=3.0, arrow_length_ratio=0.14, zorder=5)
    b.scatter(*p2, color=ORANGE, s=54, depthshade=False, zorder=7)
    _drehring(b, (1, 0, 0), 0.68 * p2, BLAU)
    b.text(1.06, 0.04, -0.26, "Ende: +x\n(bleibt fest)", color=ORANGE, fontsize=8.8, fontweight="bold", ha="center", va="top", zorder=7)
    b.text(0.75, 0.0, 0.84, "1) 90° um y", color=ORANGE, fontsize=8.5, ha="left", va="bottom", zorder=7)
    b.text(0.68, -0.14, 0.28, "2) 90° um x", color=BLAU, fontsize=8.5, ha="center", va="bottom", zorder=7)
    b.set_title("Erst um y, dann um x:  z → x → x", fontsize=10.3, color=TINTE, loc="left", pad=4)

    c = fig.add_subplot(raster[2], projection="3d", computed_zorder=False)
    _globus(c)
    eps, breite = np.radians(eps_grad), np.radians(48)
    v0 = np.array([np.cos(breite) / np.sqrt(2), -np.cos(breite) / np.sqrt(2), np.sin(breite)])
    c.quiver(0, 0, 0, *v0, color=TINTE, linewidth=1.6, alpha=0.40, linestyle="--", arrow_length_ratio=0.14, zorder=3)
    c.scatter(*v0, color=TINTE, s=46, depthshade=False, zorder=7)
    c.text(*(v0 + np.array([-0.14, -0.14, 0.06])), "Start", color=TINTE, fontsize=8.5, ha="right", va="bottom", zorder=8)
    e_yx = _bogen(c, _bogen(c, v0, rotations.LX, eps, BLAU, lw=2.6), rotations.LY, eps, ORANGE, lw=2.6)
    e_xy = _bogen(c, _bogen(c, v0, rotations.LY, eps, ORANGE, lw=2.6), rotations.LX, eps, BLAU, lw=2.6)
    c.scatter(*e_yx, facecolor="white", edgecolor=BLAU, s=58, linewidth=1.8, depthshade=False, zorder=9)
    c.scatter(*e_xy, facecolor="white", edgecolor=ORANGE, s=58, linewidth=1.8, depthshade=False, zorder=9)
    luecke = np.array([(1 - t) * e_yx + t * e_xy for t in np.linspace(0, 1, 40)])
    luecke = luecke / np.linalg.norm(luecke, axis=1, keepdims=True) * 1.035
    c.plot(*luecke.T, color=GRUEN, linewidth=3.4, solid_capstyle="round", zorder=7)
    c.quiver(*luecke[-14], *(luecke[-6] - luecke[-14]), color=GRUEN, linewidth=3.0, arrow_length_ratio=0.75, zorder=8)
    c.plot([0, 0], [0, 0], [0.0, 1.12], color=GRUEN, linewidth=2.2, zorder=4)
    _drehring(c, (0, 0, 1), np.array([0.0, 0.0, 0.94]), GRUEN, r=0.22, start=0.88 * np.pi, ende=2.45 * np.pi)
    c.text(0.32, 0.16, 0.96, "Drehung ≈ ε²\num z", color=GRUEN, fontsize=8.6, fontweight="bold", ha="left", va="center", zorder=7)
    c.text(*(1.16 * luecke[len(luecke) // 2] + np.array([0.0, 0.0, -0.15])), "Unterschied ≈ ε² L_z", color=GRUEN,
           fontsize=8.8, fontweight="bold", ha="center", va="top", zorder=8)
    c.set_title(f"Kleine Winkel ε = {de(eps_grad, 'g')}°: Unterschied ≈ ε² um z", fontsize=10.3, color=TINTE, loc="left", pad=4)

    griffe = [
        Line2D([], [], color=BLAU, linewidth=2.6, label="Drehung um x (L_x)"),
        Line2D([], [], color=ORANGE, linewidth=2.6, label="Drehung um y (L_y)"),
        Line2D([], [], color=GRUEN, linewidth=3.0, label="Unterschied ≈ ε² L_z (Drehung um z)"),
        Line2D([], [], marker="o", linestyle="", color=TINTE, markersize=5.5, label="Start"),
        Line2D([], [], marker="o", linestyle="", markerfacecolor="white", markeredgecolor=BLAU, markeredgewidth=1.6, markersize=6, label="Ende (erst x, dann y)"),
        Line2D([], [], marker="o", linestyle="", markerfacecolor="white", markeredgecolor=ORANGE, markeredgewidth=1.6, markersize=6, label="Ende (erst y, dann x)"),
    ]
    fig.legend(handles=griffe, loc="lower center", ncol=3, fontsize=8.5, frameon=False, bbox_to_anchor=(0.5, 0.0))
    _titel(fig, "Reihenfolge von Drehungen auf der Kugel: Bei 90° zwei andere Achsen, bei kleinen Winkeln ε² um die dritte Achse")
    plt.subplots_adjust(left=0.01, right=0.99, top=0.88, bottom=0.14, wspace=0.02)
    plt.show()


# ----- Schritt 1 -----
def _rechter_winkel(ax, ecke, u, v, groesse=0.16, farbe=GRAU):
    """Kleines Quadrat an der Ecke entlang der Einheitsrichtungen u und v (2D oder 3D)."""
    punkte = np.array([ecke + groesse * u, ecke + groesse * (u + v), ecke + groesse * v])
    ax.plot(*punkte.T, color=farbe, linewidth=1.1, zorder=4)


def generator_figure(grad=120, eps_grad=38):
    """Links (3D): Warum eine kleine Drehung ein Kreuzprodukt ist — n × v steht senkrecht auf Achse n und Vektor v und
    zeigt entlang der Kreistangente. Rechts (2D, Blick entlang n): Ein Schritt 1 + θK dreht und streckt ein
    Einheitsquadrat (Fläche 1) zu einem Quadrat der Seitenlänge √(1 + θ²); weil die Höhe entlang n bei 1 bleibt, ist
    det(1 + θK) = 1 + θ²."""
    theta, eps = np.radians(grad), np.radians(eps_grad)
    fig = plt.figure(figsize=(13, 4.9))
    raster = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.18], wspace=0.14)

    a = fig.add_subplot(raster[0], projection="3d", computed_zorder=False)
    t = np.linspace(0, 2 * np.pi, 180)
    rr, tt = np.meshgrid(np.linspace(0, 1, 8), np.linspace(0, 2 * np.pi, 72))
    a.plot_surface(rr * np.cos(tt), rr * np.sin(tt), np.zeros_like(rr),
                   color="#dce6f2", alpha=0.22, linewidth=0, shade=False, zorder=0)
    a.plot(np.cos(t), np.sin(t), np.zeros_like(t), color=HELL, linewidth=1.3, zorder=1)
    a.plot([-1.05, 1.05], [0, 0], [0, 0], color=LEER, linewidth=0.9, zorder=1)
    a.plot([0, 0], [-1.05, 1.05], [0, 0], color=LEER, linewidth=0.9, zorder=1)
    n, v, tang = np.array([0.0, 0.0, 1.0]), np.array([0.0, -1.0, 0.0]), np.array([1.0, 0.0, 0.0])
    a.plot([0, 0], [0, 0], [-0.25, 0.0], color=HELL, linewidth=1.0, linestyle="--", zorder=1)
    a.quiver(0, 0, 0, *n, color=GRUEN, linewidth=2.8, arrow_length_ratio=0.14, zorder=4)
    a.text(0.06, 0.0, 1.04, "Drehachse n", color=GRUEN, fontsize=9.2, fontweight="bold", ha="left", va="bottom", zorder=7)
    ring = np.array([[0.22 * np.cos(p), 0.22 * np.sin(p), 0.72] for p in np.linspace(0.35 * np.pi, 1.85 * np.pi, 45)])
    a.plot(*ring.T, color=GRUEN, linewidth=1.9, zorder=5)
    a.quiver(*ring[-6], *(ring[-1] - ring[-6]), color=GRUEN, linewidth=1.9, arrow_length_ratio=0.85, zorder=6)
    a.quiver(0, 0, 0, *v, color=BLAU, linewidth=2.8, arrow_length_ratio=0.14, zorder=5)
    a.text(-0.14, -0.58, 0.0, "v", color=BLAU, fontsize=10.5, fontweight="bold", ha="right", va="center", zorder=7)
    _rechter_winkel(a, np.zeros(3), v, n), _rechter_winkel(a, v, -v, tang)
    a.plot(*zip(v, v + 1.05 * tang), color=GRAU, linewidth=1.1, linestyle="--", zorder=2)
    a.text(1.08, -1.03, 0.02, "Tangente n × v = Kv", color=GRAU, fontsize=8.3, ha="left", va="center", zorder=7)
    schritt = eps * tang
    v_neu = v + schritt
    a.quiver(*v, *schritt, color=ORANGE, linewidth=2.8, arrow_length_ratio=0.20, zorder=6)
    a.text(0.34, -1.16, -0.06, "ε · (n × v)", color=ORANGE, fontsize=8.8, fontweight="bold", ha="center", va="top", zorder=7)
    tb = np.linspace(-np.pi / 2, -np.pi / 2 + eps, 40)
    a.plot(np.cos(tb), np.sin(tb), np.zeros_like(tb), color=BLAU, linewidth=2.6, zorder=5)
    a.quiver(0, 0, 0, *v_neu, color=ORANGE, linewidth=2.4, alpha=0.9, arrow_length_ratio=0.12, zorder=5)
    a.scatter(*v_neu, color=ORANGE, s=44, depthshade=False, zorder=7)
    a.text(v_neu[0] + 0.08, v_neu[1] + 0.28, 0.16, "v + εKv\n(ragt über den\nKreis hinaus)", color=ORANGE, fontsize=8.3,
           ha="left", va="bottom", zorder=7)
    tm = np.linspace(-np.pi / 2, -np.pi / 2 + eps, 20)
    a.plot(0.42 * np.cos(tm), 0.42 * np.sin(tm), np.zeros_like(tm), color=TINTE, linewidth=1.1, zorder=4)
    a.text(0.52 * np.cos(-np.pi / 2 + eps / 2), 0.52 * np.sin(-np.pi / 2 + eps / 2), 0.02, "ε", color=TINTE,
           fontsize=9.2, ha="center", va="center")
    a.set_xlim(-1.1, 1.35), a.set_ylim(-1.25, 1.05), a.set_zlim(-0.3, 1.12)
    a.set_box_aspect((1.15, 1.12, 0.78), zoom=1.26), a.set_axis_off(), a.view_init(elev=27, azim=-72)
    a.set_title("Kleine Drehung: v wandert entlang der Tangente n × v", fontsize=10.4, color=TINTE, loc="left", pad=2)

    b = fig.add_subplot(raster[1])
    e1, e2 = np.array([1.0, 0.0]), np.array([0.0, 1.0])
    ae1, ae2 = np.array([1.0, theta]), np.array([-theta, 1.0])
    lang, flaeche = np.hypot(1.0, theta), 1.0 + theta ** 2
    b.plot(np.cos(t), np.sin(t), color=HELL, linewidth=1.1, linestyle="--", zorder=1)
    tb2 = np.linspace(0, theta, 80)
    b.plot(np.cos(tb2), np.sin(tb2), color=BLAU, linewidth=1.6, linestyle=":", zorder=2)
    quad_neu = np.array([np.zeros(2), ae1, ae1 + ae2, ae2])
    b.add_patch(Polygon(quad_neu, closed=True, facecolor=ORANGE_HELL, edgecolor=ORANGE, linewidth=2.0, alpha=0.62, zorder=2))
    quad_alt = np.array([np.zeros(2), e1, e1 + e2, e2])
    b.add_patch(Polygon(quad_alt, closed=True, facecolor=BLAU_HELL, edgecolor=BLAU, linewidth=2.0, alpha=0.88, zorder=3))
    b.annotate("", ae1, e1, arrowprops={"arrowstyle": "-|>", "color": GRUEN, "linewidth": 2.2, "shrinkA": 0, "shrinkB": 0}, zorder=5)
    _rechter_winkel(b, e1, -e1, e2, groesse=0.16, farbe=TINTE)
    _rechter_winkel(b, np.zeros(2), ae1 / lang, ae2 / lang, groesse=0.22, farbe=ORANGE)
    for vec, farbe in ((e1, BLAU), (e2, BLAU), (ae1, ORANGE), (ae2, ORANGE)):
        b.annotate("", vec, (0, 0), arrowprops={"arrowstyle": "-|>", "color": farbe, "linewidth": 2.4, "shrinkA": 0, "shrinkB": 0}, zorder=6)
    b.text(0.5, 0.45, "Fläche\n1", color=BLAU, fontsize=9.0, fontweight="bold", ha="center", va="center", zorder=6)
    b.text(0.52, -0.14, "e₁ (Länge 1)", color=BLAU, fontsize=8.6, ha="center", va="top")
    b.text(-0.08, 0.55, "e₂", color=BLAU, fontsize=8.6, ha="right", va="center")
    b.text(1.10, theta / 2, f"θ · e₂\n(Länge {de(theta, '.2f')})", color=GRUEN, fontsize=8.6, fontweight="bold", ha="left", va="center")
    b.text(ae1[0] + 0.08, ae1[1] + 0.08, f"e₁ + θe₂\n(L = √(1 + θ²) = {de(lang, '.2f')})", color=ORANGE,
           fontsize=8.4, fontweight="bold", ha="left", va="bottom", zorder=7)
    b.text(ae2[0] - 0.06, ae2[1] - 0.14, "e₂ − θe₁\n(gleiche Länge L)", color=ORANGE, fontsize=8.4, ha="right", va="top", zorder=7)
    b.text(0.03, 0.96,
           f"Fläche = L² = 1 + θ² = {de(flaeche, '.2f')}\nHöhe entlang n bleibt 1  ⇒  det = {de(flaeche, '.2f')}",
           transform=b.transAxes, color=TINTE, fontsize=8.6, fontweight="bold", ha="left", va="top",
           bbox={"facecolor": "white", "edgecolor": ORANGE, "linewidth": 0.9, "alpha": 0.94, "pad": 3.5}, zorder=8)
    alle = np.vstack([quad_neu, quad_alt, [[-1.1, -0.6], [1.9, 1.1]]])
    b.set_xlim(min(alle[:, 0].min() - 1.15, -2.2), max(alle[:, 0].max() + 1.55, 2.6))
    b.set_ylim(min(alle[:, 1].min() - 0.5, -0.8), alle[:, 1].max() + 0.85)
    b.set_aspect("equal", adjustable="datalim")
    _achse(b, f"Blick entlang n: Ein Schritt 1 + θK bei θ = {de(grad, 'g')}° ({de(theta, '.2f')} rad)",
           "entlang e₁", "entlang e₂")
    _titel(fig, "Geometrie des Erzeugers K: Tangente im Raum (links) und Streckung eines Quadrats bei N = 1 (rechts)")
    plt.subplots_adjust(left=0.01, right=0.98, top=0.87, bottom=0.11, wspace=0.10)
    plt.show()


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


# ----- Schritt 2 -----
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


# ----- Schritt 3 -----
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


# ----- Schritt 4 -----
def motion_figure(schraube, t0, t1, arm, gelenke):
    """Links eine Schraubung in fünf Zwischenlagen (drei Achsen des bewegten Körpers, gestrichelt die Schraubenachse).
    Mitte ein Quadrat auf dem Weg von einer Lage zur anderen: orange mit gemittelten Matrixeinträgen, blau auf der
    Gruppe. Rechts der Arm in Ausgangslage (grau) und in der gewählten Stellung, an der Spitze die Spalten der
    Jacobi-Matrix: Geschwindigkeit der Spitze je Gelenk."""
    achse, punkt, steigung, grad = schraube
    w, v = motions.screw_twist(achse, punkt, steigung)
    theta = np.radians(grad)
    punkt = np.asarray(punkt, dtype=float)
    fig = plt.figure(figsize=(13, 4.7))
    raster = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.15, 1.0])
    a = fig.add_subplot(raster[0], projection="3d", computed_zorder=False)
    weg = np.array([motions.exp_twist(w, v, s * theta)[:3, 3] for s in np.linspace(0, 1, 120)])
    ende = punkt + (steigung * theta + 0.25) * w
    a.plot(*zip(punkt - 0.25 * w, ende), color=GRAU, linewidth=1.2, linestyle=(0, (5, 3)), zorder=1)
    a.plot(*weg.T, color=GRAU, linewidth=1.2, zorder=2)
    for s in np.linspace(0, 1, 5):
        lage = motions.exp_twist(w, v, s * theta)
        ort = lage[:3, 3]
        fuss = punkt + ((ort - punkt) @ w) * w
        a.plot(*zip(fuss, ort), color=HELL, linewidth=1.0, zorder=1)
        for k, farbe in enumerate((BLAU, ORANGE, GRUEN)):
            a.plot(*zip(ort, ort + 0.32 * lage[:3, k]), color=farbe, linewidth=2.4, zorder=3)
    alle = np.vstack([weg, punkt - 0.25 * w, ende])
    mitte, spanne = (alle.max(axis=0) + alle.min(axis=0)) / 2, (alle.max(axis=0) - alle.min(axis=0)).max() / 2 + 0.15
    a.set_xlim(mitte[0] - spanne, mitte[0] + spanne), a.set_ylim(mitte[1] - spanne, mitte[1] + spanne)
    a.set_zlim(mitte[2] - spanne, mitte[2] + spanne)
    a.set_box_aspect((1, 1, 1), zoom=1.55), a.set_axis_off(), a.view_init(elev=26, azim=-64)
    a.set_title(f"Schraubung: {de(grad, 'g')}° und {de(steigung * theta, '.2f')} m Vorschub", fontsize=10.5, color=TINTE, loc="left")
    b = fig.add_subplot(raster[1])
    quadrat = np.array([[-0.4, -0.4, 0, 1], [0.4, -0.4, 0, 1], [0.4, 0.4, 0, 1], [-0.4, 0.4, 0, 1], [-0.4, -0.4, 0, 1]]).T
    fein = np.linspace(0, 1, 60)
    b.plot(*np.array([motions.linear(t0, t1, s)[:2, 3] for s in fein]).T, color=ORANGE, linewidth=1.0, linestyle="--")
    b.plot(*np.array([motions.interpolate(t0, t1, s)[:2, 3] for s in fein]).T, color=BLAU, linewidth=1.0, linestyle="--")
    for s in np.linspace(0, 1, 5):
        gemittelt = (motions.linear(t0, t1, s) @ quadrat)[:2]
        gruppe = (motions.interpolate(t0, t1, s) @ quadrat)[:2]
        b.add_patch(Polygon(gemittelt.T, closed=True, facecolor=ORANGE_HELL, edgecolor=ORANGE, linewidth=1.6, zorder=3))
        b.add_patch(Polygon(gruppe.T, closed=True, facecolor="none", edgecolor=BLAU, linewidth=1.8, zorder=4))
        b.scatter(*gemittelt[:, 1], color=ORANGE, s=18, zorder=5), b.scatter(*gruppe[:, 1], color=BLAU, s=18, zorder=5)
    b.set_aspect("equal", adjustable="datalim")
    b.legend(handles=[Line2D([], [], color=ORANGE, linewidth=1.8, label="Einträge der Matrizen gemittelt"),
                      Line2D([], [], color=BLAU, linewidth=1.8, label="auf der Gruppe: T₀ · exp(s · log(T₀⁻¹T₁))")],
             fontsize=8, frameon=False, loc="lower center")
    _achse(b, "Fünf Zwischenlagen eines Quadrats (s = 0 bis 1)", "x (m)", "y (m)")
    c = fig.add_subplot(raster[2], projection="3d", computed_zorder=False)
    winkel = np.radians(gelenke)
    c.plot(*arm.joints(np.zeros(len(winkel))).T, color=HELL, linewidth=5, solid_capstyle="round", zorder=1)
    jetzt = arm.joints(winkel)
    c.plot(*jetzt.T, color=TINTE, linewidth=5, solid_capstyle="round", zorder=2)
    c.scatter(*jetzt[1:-1].T, s=60, color="white", edgecolor=TINTE, linewidth=1.6, depthshade=False, zorder=3)
    jacobi = arm.tip_jacobian(winkel)
    namen = ["Gelenk 1 (Hochachse)", "Gelenk 2 (Schulter)", "Gelenk 3 (Ellbogen)"]
    griffe = []
    for k, farbe in zip(range(jacobi.shape[1]), (BLAU, ORANGE, GRUEN, VIOLETT)):
        c.quiver(*jetzt[-1], *(0.45 * jacobi[:, k]), color=farbe, linewidth=2.2, arrow_length_ratio=0.22, zorder=4)
        griffe.append(Line2D([], [], color=farbe, linewidth=2.2, label=namen[k] if k < len(namen) else f"Gelenk {k + 1}"))
    reichweite = sum(arm.laengen[1:]) if hasattr(arm, "laengen") else np.abs(jetzt).max()
    c.set_xlim(0, reichweite), c.set_ylim(-reichweite / 2, reichweite / 2), c.set_zlim(0, reichweite)
    c.set_box_aspect((1, 1, 1), zoom=1.45), c.set_axis_off(), c.view_init(elev=16, azim=-70)
    c.legend(handles=griffe, fontsize=8, frameon=False, loc="lower left", bbox_to_anchor=(-0.05, -0.08))
    c.set_title("Arm: Geschwindigkeit der Spitze je Gelenk", fontsize=10.5, color=TINTE, loc="left")
    plt.tight_layout()
    plt.show()


# ----- Schritt 5 -----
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


# ----- Schritt 6 -----
def _bruch(j):
    return su2.bruch(j).replace("-", "−")


def ladder_figure(werte, oberste):
    """Links die Leitern: je Spin die Zustände m = j … −j, an jeder Stufe die Zahl |J₋|m⟩|² = j(j+1) − m(m−1).
    Rechts dieselbe Zahl Stufe für Stufe, wenn man nur das oberste m vorgibt: Die Leiter endet, wo die Kurve genau 0
    trifft. Trifft sie die 0 nicht, wird sie negativ, und ein Zustand hätte negative Länge."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 4.4), width_ratios=[1.15, 1.0])
    for oben, farbe in zip(oberste, (BLAU, GRUEN, ORANGE, VIOLETT)):
        m, c, werte_c = oben, 0.0, [0.0]
        while len(werte_c) < 8 and (len(werte_c) == 1 or werte_c[-1] > 1e-9):
            c, m = c + 2 * m, m - 1
            werte_c.append(c)
        endet = abs(werte_c[-1]) < 1e-9
        b.plot(range(len(werte_c)), werte_c, color=farbe, marker="o", markersize=5, linewidth=1.8,
               label=f"oberstes m = {de(oben, 'g')}: " + (f"endet nach {len(werte_c) - 1} Stufen" if endet else "trifft die 0 nicht"))
    b.axhline(0, color=TINTE, linewidth=1.0)
    unten, oben_rand = b.get_ylim()
    b.axhspan(unten, 0, color=ORANGE_HELL, alpha=0.6, zorder=0)
    b.set_ylim(unten, 1.35 * oben_rand)
    _achse(b, "Die Leiter von oben: Sie muss bei genau 0 enden", "Stufen unter dem obersten Zustand", "Länge² des nächsten Zustands")
    b.legend(fontsize=8, frameon=False, loc="upper right")
    for i, j in enumerate(werte):
        m = j - np.arange(int(round(2 * j + 1)))
        for wert in m:
            a.plot([i - 0.26, i + 0.26], [wert, wert], color=BLAU, linewidth=2.6, solid_capstyle="round")
        for oben in m[:-1]:
            a.text(i + 0.33, oben - 0.5, de(j * (j + 1) - oben * (oben - 1), "g"), fontsize=8.5, color=ORANGE, va="center")
    hoechster = max(werte)
    a.set_xticks(range(len(werte)), [f"j = {_bruch(j)}" for j in werte])
    a.set_yticks(np.arange(-hoechster, hoechster + 0.25, 0.5), [_bruch(v) for v in np.arange(-hoechster, hoechster + 0.25, 0.5)])
    a.set_xlim(-0.6, len(werte) - 0.3)
    _achse(a, "Leitern: Zustände (blau) und |J₋|m⟩|² (orange)", "Spin", "m (Eigenwert von J_z)")
    a.grid(axis="x", visible=False)
    plt.tight_layout()
    plt.show()


def product_figure(j1, j2):
    """Links das Produkt zweier Spins als Gitter aller Paare (m₁, m₂); auf jeder grauen Diagonale ist M = m₁ + m₂
    gleich. Rechts die Zahl der Zustände je M, in Schichten: Jede Schicht ist ein Spin J."""
    fig, (b, c) = plt.subplots(1, 2, figsize=(13, 4.2), width_ratios=[1.0, 1.1])
    m1, m2 = j1 - np.arange(int(round(2 * j1 + 1))), j2 - np.arange(int(round(2 * j2 + 1)))
    summen = np.add.outer(m1, m2)
    for wert in np.unique(summen):
        orte = np.argwhere(np.isclose(summen, wert))
        b.plot(m1[orte[:, 0]], m2[orte[:, 1]], color=HELL, linewidth=5, solid_capstyle="round", zorder=1)
        letzter = orte[np.argmax(m1[orte[:, 0]])]
        b.text(m1[letzter[0]] + 0.22, m2[letzter[1]] - 0.22, _bruch(wert), fontsize=8.5, color=GRAU, ha="center", va="center")
    b.scatter(*np.array([(u, w) for u in m1 for w in m2]).T, color=TINTE, s=42, zorder=3)
    b.set_xticks(m1[::-1], [_bruch(v) for v in m1[::-1]]), b.set_yticks(m2[::-1], [_bruch(v) for v in m2[::-1]])
    b.set_xlim(m1.min() - 0.6, m1.max() + 0.7), b.set_ylim(m2.min() - 0.7, m2.max() + 0.6)
    b.set_aspect("equal")
    _achse(b, f"{_bruch(j1)} ⊗ {_bruch(j2)}: {summen.size} Zustände, grau: gleiches M", "m₁", "m₂")
    zerlegung = su2.decompose(j1, j2)
    alle = np.unique(np.round(summen, 6))
    unten = np.zeros(len(alle))
    for gesamt, farbe in zip(sorted(zerlegung, reverse=True), (BLAU, ORANGE, GRUEN, VIOLETT, GRAU, TINTE)):
        hoehe = (np.abs(alle) <= gesamt + 1e-9) * float(zerlegung[gesamt])
        c.bar(alle, hoehe, bottom=unten, width=0.8, color=farbe, edgecolor="white", linewidth=1.0,
              label=f"J = {_bruch(gesamt)} ({int(round(2 * gesamt + 1))} Zustände)")
        unten = unten + hoehe
    c.set_xticks(alle, [_bruch(v) for v in alle])
    c.set_yticks(range(int(unten.max()) + 2))
    _achse(c, "Zustände je M: Jede Schicht ist ein Spin J", "M = m₁ + m₂", "Zahl der Zustände")
    c.grid(axis="x", visible=False)
    c.legend(fontsize=8, frameon=False, loc="upper right")
    plt.tight_layout()
    plt.show()


# ----- Schritt 7 -----
def heisenberg_figure(n=10):
    """Links die Diagonale von [a, a†] mit n Niveaus: überall 1, nur der letzte Eintrag gleicht die Summe aus. Mitte
    die Energien aus denselben Matrizen gegen k + ½. Rechts der Rest der BCH-Reihe nach der ersten Klammer: für die
    Heisenberg-Algebra am Rundungsboden, für so(3) mit der dritten Potenz der Skala."""
    absteiger = oscillator.ladder(n)
    diagonale = np.diag(brackets.comm(absteiger, absteiger.conj().T)).real
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13, 4.2))
    a.bar(range(n), diagonale, color=[BLAU] * (n - 1) + [ORANGE], width=0.75)
    a.axhline(0, color=GRAU, linewidth=0.8)
    a.set_xticks(range(n))
    _achse(a, f"Diagonale von [a, a†] mit {n} Niveaus: Summe {de(diagonale.sum() + 0.0, 'g')}", "Niveau k", "Eintrag")
    x, p = oscillator.quadratures(n)
    energien = np.diag((p @ p + x @ x) / 2).real
    b.plot(range(n), np.arange(n) + 0.5, color=GRAU, linestyle="--", linewidth=1.0, label="k + ½")
    b.scatter(range(n - 1), energien[:-1], color=BLAU, s=36, zorder=3, label="aus den Matrizen")
    b.scatter([n - 1], energien[-1:], color=ORANGE, s=46, zorder=3, label="oberstes Niveau: abgeschnitten")
    b.set_xticks(range(n))
    _achse(b, "Energien von H = (p² + x²)/2", "Niveau k", "Energie (Einheiten ħω)")
    b.legend(fontsize=8, frameon=False)
    skalen = np.geomspace(0.02, 0.5, 12)
    heis, dreh = oscillator.nilpotent_values(skalen)
    c.axhspan(1e-18, 1e-14, color=LEER)
    c.text(skalen[0], 2e-18, "Rundungsboden", fontsize=8, color=GRAU, va="bottom")
    c.loglog(skalen, np.maximum(heis, 3e-17), color=BLAU, marker="o", markersize=4, linewidth=1.6, label="Heisenberg-Algebra: Die Reihe endet")
    c.loglog(skalen, dreh, color=ORANGE, marker="o", markersize=4, linewidth=1.6, label=f"so(3): Steigung {de(brackets.slope(skalen, dreh))}")
    c.set_ylim(1e-18, 10)
    _achse(c, "Rest von X + Y + ½[X, Y] gegen log(e^X e^Y)", "Skala s (X und Y mit s multipliziert)", "größter Eintrag des Rests")
    c.legend(fontsize=8, frameon=False, loc="center right")
    plt.tight_layout()
    plt.show()


def displacement_figure(alpha, beta, n, zeit=0.8):
    """Links die Wigner-Funktion: grau der Grundzustand, blau der um α verschobene Zustand, orange derselbe nach der
    Zeit t (er läuft auf dem Kreis um den Ursprung). Mitte zwei Wege zum selben Punkt, erst β dann α und umgekehrt:
    Die Fläche dazwischen ist der Unterschied der Phasen. Rechts die Abweichung von der Weyl-Relation je Zahl der
    Niveaus."""
    xs = np.linspace(-4.6, 4.6, 93)
    stufen = [0.05, 0.15, 0.25]
    grund = oscillator.vacuum(n)
    verschoben = oscillator.displacement(alpha, n) @ grund
    spaeter = oscillator.rotate(zeit, n) @ verschoben
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13, 4.4), width_ratios=[1.0, 1.0, 1.05])
    a.contourf(xs, xs, oscillator.wigner(verschoben, xs, xs), levels=np.linspace(0.02, 0.32, 9), cmap=NUR_BLAU)
    a.contour(xs, xs, oscillator.wigner(grund, xs, xs), levels=stufen, colors=GRAU, linewidths=1.0)
    a.contour(xs, xs, oscillator.wigner(spaeter, xs, xs), levels=stufen, colors=ORANGE, linewidths=1.2)
    kreis = np.linspace(0, 2 * np.pi, 200)
    radius = np.sqrt(2) * abs(alpha)
    a.plot(radius * np.cos(kreis), radius * np.sin(kreis), color=HELL, linewidth=1.0, linestyle="--", zorder=1)
    ziel = np.sqrt(2) * np.array([alpha.real, alpha.imag])
    a.annotate("", ziel, (0, 0), arrowprops={"arrowstyle": "-|>", "color": TINTE, "linewidth": 1.4})
    a.set_aspect("equal")
    a.legend(handles=[Line2D([], [], color=GRAU, linewidth=1.0, label="Grundzustand |0⟩"),
                      Line2D([], [], color=BLAU, linewidth=3.0, label="D(α)|0⟩"),
                      Line2D([], [], color=ORANGE, linewidth=1.2, label=f"nach der Zeit t = {de(zeit, 'g')}")],
             fontsize=8, frameon=False, loc="lower left")
    _achse(a, "Wigner-Funktion: D(α) verschiebt, H dreht", "Ort x", "Impuls p")
    ecke_a, ecke_b = ziel, np.sqrt(2) * np.array([beta.real, beta.imag])
    flaeche = abs(2 * (alpha * np.conj(beta)).imag)
    b.add_patch(Polygon([(0, 0), ecke_b, ecke_a + ecke_b, ecke_a], closed=True, facecolor=GRUEN_HELL, edgecolor="none", zorder=1))
    for start, ende, farbe in (((0, 0), ecke_b, BLAU), (ecke_b, ecke_a + ecke_b, BLAU), ((0, 0), ecke_a, ORANGE), (ecke_a, ecke_a + ecke_b, ORANGE)):
        b.annotate("", ende, start, arrowprops={"arrowstyle": "-|>", "color": farbe, "linewidth": 2.0, "shrinkA": 0, "shrinkB": 0}, zorder=3)
    b.text(*((ecke_a + ecke_b) / 2), f"Fläche {de(flaeche, '.2f')}", fontsize=9.5, color=TINTE, ha="center", va="center")
    ecken = np.array([(0, 0), ecke_a, ecke_b, ecke_a + ecke_b])
    b.set_xlim(ecken[:, 0].min() - 0.6, ecken[:, 0].max() + 0.6), b.set_ylim(ecken[:, 1].min() - 0.9, ecken[:, 1].max() + 0.5)
    b.set_aspect("equal", adjustable="datalim")
    b.legend(handles=[Line2D([], [], color=BLAU, linewidth=2.0, label="D(α)D(β): erst β, dann α"),
                      Line2D([], [], color=ORANGE, linewidth=2.0, label="D(β)D(α): erst α, dann β")],
             fontsize=8, frameon=False, loc="lower right")
    _achse(b, "Zwei Wege, ein Ziel: Die Phase ist die Fläche", "Ort x", "Impuls p")
    groessen = np.arange(6, 62, 2)
    fehler = np.maximum(oscillator.weyl_errors(alpha, beta, [int(g) for g in groessen]), 3e-17)
    c.axhspan(1e-17, 1e-14, color=LEER)
    c.text(groessen[0], 3e-17, "Rundungsboden", fontsize=8, color=GRAU, va="bottom")
    c.semilogy(groessen, fehler, color=BLAU, marker="o", markersize=4, linewidth=1.6)
    c.set_ylim(1e-17, 10)
    _achse(c, "Weyl-Relation mit N Niveaus: Abweichung", "Niveaus N", "Länge des Differenzvektors")
    plt.tight_layout()
    plt.show()


# ----- Schritt 8: vom Oszillator zu den Gattern -----
def exponent_figure(alpha, n, strecke=1.2, stoss=0.8, winkel=np.pi / 2, r=0.5, gamma=0.05):
    """Links der Oszillator: Parabel, Niveaus n + ½ und Eigenfunktionen. Rechts der Phasenraum: der kohärente Zustand
    (grau) und sein Bild unter fünf Gattern exp(−iGθ). Die Linie ist die Höhe e^(−1/2) des Maximums der
    Wigner-Funktion; bis Grad 2 bleibt sie eine Ellipse, beim Grad 3 verbiegt sie sich."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 5.0), width_ratios=[1.0, 1.25])
    xs = np.linspace(-4.6, 4.6, 400)
    a.plot(xs, xs ** 2 / 2, color=GRAU, linewidth=1.6)
    funktionen = oscillator.hermite_functions(6, xs)
    for k in range(6):
        energie, rand = k + 0.5, np.sqrt(2 * k + 1)
        a.plot([-rand, rand], [energie, energie], color=HELL, linewidth=1.0)
        a.fill_between(xs, energie, energie + 0.42 * funktionen[k], color=BLAU_HELL, alpha=0.8, linewidth=0)
        a.plot(xs, energie + 0.42 * funktionen[k], color=BLAU, linewidth=1.3)
        a.text(4.7, energie, f"n = {k}", fontsize=8.5, color=TINTE, va="center")
    a.set_xlim(-4.6, 5.4), a.set_ylim(0, 6.4)
    _achse(a, "Der Oszillator: Niveaus n + ½ und Eigenfunktionen", "Ort x", "Energie (Einheiten ħω)")
    zustand = oscillator.displacement(alpha, n) @ oscillator.vacuum(n)
    start, kov = oscillator.moments(zustand)
    b.plot(*gaussian.ellipse(start, kov), color=GRAU, linewidth=2.0, label="Start: kohärenter Zustand")
    b.scatter(*start, color=GRAU, s=22, zorder=4)
    farben = [BLAU, BLAU, GRUEN, VIOLETT, ORANGE]
    stile = ["-", "--", "-", "-", "-"]
    for (name, grad, u, _, _), farbe, stil in zip(qho.gates(n, strecke, stoss, winkel, r, gamma), farben, stile):
        danach = u @ zustand
        mittel, v = oscillator.moments(danach)
        if grad <= 2:
            b.plot(*gaussian.ellipse(mittel, v), color=farbe, linewidth=1.8, linestyle=stil, label=f"Grad {grad}: {name}")
        else:
            gx, gp = np.linspace(start[0] - 3.2, start[0] + 3.2, 91), np.linspace(mittel[1] - 4.2, mittel[1] + 3.2, 91)
            w = oscillator.wigner(danach, gx, gp)
            b.contour(gx, gp, w, levels=[np.exp(-0.5) / np.pi], colors=[farbe], linewidths=1.8)
            b.plot([], [], color=farbe, linewidth=1.8, label=f"Grad {grad}: {name}")
        if "°" in name:
            bogen = np.linspace(0, winkel, 60)
            b.plot(np.cos(bogen) * start[0] + np.sin(bogen) * start[1], np.cos(bogen) * start[1] - np.sin(bogen) * start[0],
                   color=farbe, linewidth=0.9, linestyle=":")
        else:
            b.annotate("", mittel, start, arrowprops={"arrowstyle": "-|>", "color": farbe, "linewidth": 1.0, "shrinkA": 3, "shrinkB": 3})
        b.scatter(*mittel, color=farbe, s=22, zorder=4)
    b.axhline(0, color=HELL, linewidth=0.8), b.axvline(0, color=HELL, linewidth=0.8)
    b.set_aspect("equal")
    b.set_xlim(-1.6, 7.4), b.set_ylim(-3.5, 3.4)
    b.legend(fontsize=8, frameon=False, loc="upper right")
    _achse(b, "Phasenraum: Grad 1 schiebt, Grad 2 dreht und quetscht, Grad 3 verbiegt", "Ort x", "Impuls p")
    plt.tight_layout()
    plt.show()


def lattice_figure(d, groessen, niveaus=5):
    """Der Oszillator auf einem Gitter aus d Punkten. Links die kinetische Energie: Eigenwerte von (2 − X − X†)/a²
    gegen p². Mitte die untersten Eigenvektoren des Gitter-Oszillators gegen die Eigenfunktionen aus dem Bild davor.
    Rechts die Niveaus für mehrere d gegen n + ½."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13, 4.4))
    q, _, _, _, _, abstand = qho.lattice(d)
    k = np.arange(-(d // 2), d - d // 2)
    impuls = abstand * k
    fein = np.linspace(impuls[0], impuls[-1], 300)
    a.plot(fein, fein ** 2, color=GRAU, linestyle="--", linewidth=1.2, label="p²")
    a.scatter(impuls, (2 - 2 * np.cos(abstand * impuls)) / abstand ** 2, color=BLAU, s=22, zorder=3, label="(2 − X − X†)/a²")
    a.legend(fontsize=8.5, frameon=False, loc="upper center")
    _achse(a, f"Hüpfen ist kinetische Energie (d = {d})", "Impuls p = a·k", "Eigenwert")
    orte = np.diag(q).real
    reihenfolge = np.argsort(orte)
    _, vektoren = np.linalg.eigh(qho.harper(d))
    xs = np.linspace(orte.min(), orte.max(), 400)
    funktionen = oscillator.hermite_functions(3, xs)
    for nummer, farbe in zip(range(3), (BLAU, ORANGE, GRUEN)):
        v = vektoren[:, nummer].real if np.abs(vektoren[:, nummer].real).max() > 1e-6 else vektoren[:, nummer].imag
        v = v / np.sqrt(abstand)
        soll = oscillator.hermite_functions(3, orte)[nummer]
        v = v * np.sign(v @ soll)
        b.plot(xs, funktionen[nummer], color=farbe, linewidth=1.2, alpha=0.7)
        b.scatter(orte[reihenfolge], v[reihenfolge], color=farbe, s=16, zorder=3, label=f"n = {nummer}")
    b.set_xlim(-5, 5)
    b.legend(fontsize=8.5, frameon=False, loc="upper right")
    _achse(b, f"Eigenvektoren (Punkte, d = {d}) gegen Eigenfunktionen", "Ort x = a·j", "Amplitude / √a")
    c.plot(range(niveaus), np.arange(niveaus) + 0.5, color=GRAU, linestyle="--", linewidth=1.2, label="n + ½")
    for g, farbe, marke in zip(groessen, (ORANGE, GRUEN, BLAU, VIOLETT), ("o", "s", "D", "^")):
        werte, _, _ = qho.harper_levels(g, niveaus)
        c.plot(range(niveaus), werte, color=farbe, marker=marke, markersize=5, linewidth=1.0, label=f"d = {g}")
    c.set_xticks(range(niveaus))
    c.legend(fontsize=8.5, frameon=False, loc="upper left")
    _achse(c, "Niveaus des Gitter-Oszillators", "Niveau n", "Energie (Einheiten ħω)")
    plt.tight_layout()
    plt.show()


# ----- Schritt 9 -----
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


# ----- Schritt 10 -----
def _abbildung(u):
    teile = []
    for p in "XYZ":
        bild = clifford.image(u, p)
        teile.append(f"{p} → " + ("kein Pauli" if bild is None else ("−" if bild[1] < 0 else "") + bild[0]))
    return ", ".join(teile)


def _oktaeder(ax, bild, titel):
    """Bloch-Kugel mit dem Oktaeder der sechs Achsenpunkte; Pfeile: wohin die Achsen x, y, z gehen."""
    ecken = np.vstack([np.eye(3), -np.eye(3)])
    for p, q in itertools.combinations(ecken, 2):
        if abs(p @ q) < 1e-9:
            ax.plot(*zip(p, q), color=HELL, linewidth=1.0, zorder=1)
    t = np.linspace(0, 2 * np.pi, 120)
    ax.plot(np.cos(t), np.sin(t), 0 * t, color=HELL, linewidth=0.9, linestyle=":", zorder=1)
    for k, name in enumerate("xyz"):
        ax.text(*(1.42 * np.eye(3)[k]), name, color=GRAU, fontsize=9, ha="center", va="center")
    for k, (name, farbe) in enumerate(zip("XYZ", (BLAU, ORANGE, GRUEN))):
        v = bild[:, k]
        ax.quiver(0, 0, 0, *v, color=farbe, linewidth=2.6, arrow_length_ratio=0.14, zorder=3)
        ax.text(*(1.16 * v), name, color=farbe, fontsize=10.5, fontweight="bold", ha="center", va="center", zorder=4)
    ax.set_xlim(-1, 1), ax.set_ylim(-1, 1), ax.set_zlim(-1, 1)
    ax.set_box_aspect((1, 1, 1), zoom=1.4), ax.set_axis_off(), ax.view_init(elev=22, azim=28)
    ax.set_title(titel, fontsize=10, color=TINTE, loc="left")


def clifford_figure():
    """Drei Bloch-Kugeln: wohin H, S und T die Achsen X (blau), Y (orange), Z (grün) drehen. H und S legen Achsen auf
    Achsen (Ecken des Oktaeders), T dreht X zwischen zwei Achsen. Rechts die Bitmatrizen von H, S und CNOT: Spalte =
    Bild eines Erzeugers, als Bits (x | z)."""
    fig = plt.figure(figsize=(13, 4.6))
    raster = fig.add_gridspec(2, 5, width_ratios=[1, 1, 1, 0.42, 0.42], height_ratios=[0.75, 1.25])
    gatter = {"H": clifford.H, "S": clifford.S, "T": clifford.T}
    for k, (name, bild) in enumerate(clifford.octahedron().items()):
        ax = fig.add_subplot(raster[:, k], projection="3d", computed_zorder=False)
        _oktaeder(ax, bild, f"{name}: {_abbildung(gatter[name])}")
    for k, name in enumerate("HS"):
        m = clifford.symplectic(gatter[name], 1)
        _raster(fig.add_subplot(raster[0, 3 + k]), m, m.astype(str), ["x", "z"], ["X", "Z"], name, [LEER, BLAU_HELL])
    m = clifford.symplectic(clifford.CNOT, 2)
    _raster(fig.add_subplot(raster[1, 3:]), m, m.astype(str), ["x₁", "x₂", "z₁", "z₂"], ["X₁", "X₂", "Z₁", "Z₂"], "CNOT",
            [LEER, BLAU_HELL], y="Bits des Bilds")
    _titel(fig, "Clifford-Gatter drehen Achsen auf Achsen; ihre Wirkung auf die Paulis steht in einer Bitmatrix")
    plt.tight_layout()
    plt.show()


# ----- Schritt 11 -----
def tableau_figure(n, groessen):
    """Links das Tableau eines GHZ-Zustands auf n Qubits: je Zeile ein Pauli als Bits (x | z) und ein Vorzeichen r.
    Mitte der Speicher, Tableau gegen Zustandsvektor. Rechts die Laufzeit für 10·n zufällige Clifford-Gatter auf
    diesem Rechner."""
    t = tableau.ghz(n)
    nummern = np.hstack([t.x.astype(int), 2 * t.z.astype(int), 3 * t.r[:, None].astype(int)])
    texte = np.hstack([t.x, t.z, t.r[:, None]]).astype(str)
    spalten = [f"x{k + 1}".translate(TIEF) for k in range(n)] + [f"z{k + 1}".translate(TIEF) for k in range(n)] + ["r"]
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13, 4.6), width_ratios=[1.25, 1.0, 1.0])
    _raster(a, nummern, texte, [t.row_text(i) for i in range(2 * n)], spalten,
            f"GHZ-Zustand auf {n} Qubits: oben Destabilizer, unten Stabilizer", [LEER, BLAU_HELL, ORANGE_HELL, GRUEN_HELL], schrift=8)
    a.axhline(n - 0.5, color=TINTE, linewidth=1.4)
    a.axvline(n - 0.5, color=GRAU, linewidth=1.0), a.axvline(2 * n - 0.5, color=GRAU, linewidth=1.0)
    qubits = np.arange(1, 61)
    b.semilogy(qubits, 2.0 * qubits * (2 * qubits + 1), color=BLAU, linewidth=2.0, label="Tableau: 2n(2n + 1) Bits")
    b.semilogy(qubits, 128.0 * 2.0 ** qubits, color=ORANGE, linewidth=2.0, label="Zustandsvektor: 2ⁿ Amplituden zu 16 Byte")
    for bits, name in ((8 * 2.0 ** 30, "1 GB"), (8 * 2.0 ** 50, "1 PB")):
        b.axhline(bits, color=GRAU, linewidth=0.8, linestyle="--")
        b.text(60, bits * 2, name, fontsize=8, color=GRAU, ha="right", va="bottom")
    _achse(b, "Speicher", "Qubits n", "Bits")
    b.legend(fontsize=8, frameon=False, loc="upper left")
    zeiten = tableau.timing(groessen)
    c.loglog([z[0] for z in zeiten], [z[1] for z in zeiten], color=BLAU, marker="o", markersize=4, linewidth=1.6, label="Tableau")
    vektor = [(z[0], z[2]) for z in zeiten if z[2] is not None]
    c.loglog(*zip(*vektor), color=ORANGE, marker="o", markersize=4, linewidth=1.6, label="Zustandsvektor")
    _achse(c, "Laufzeit für 10·n zufällige Clifford-Gatter", "Qubits n", "Sekunden (dieser Rechner)")
    c.legend(fontsize=8, frameon=False, loc="upper left")
    plt.tight_layout(rect=(0, 0, 1, 0.95))
    plt.show()


# ----- Schritt 12 -----
def gaussian_figure(r, winkel, alpha, n, kerr, r2):
    """Links die Wigner-Funktion des gequetschten, gedrehten, verschobenen Zustands aus n Amplituden (blau); die Linien
    sind die Ellipsen aus den 2×2-Matrizen nach jedem Schritt. Mitte ein Zustand nach dem Kerr-Effekt: Die
    Wigner-Funktion wird negativ (orange), keine Ellipse beschreibt ihn. Rechts zwei verschränkte Oszillatoren:
    Die Orte sind gleich, die Impulse entgegengesetzt, beides zugleich schärfer als im Grundzustand."""
    xs = np.linspace(-5.5, 5.5, 111)
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13, 4.5), width_ratios=[1.0, 1.12, 1.0])
    w = oscillator.wigner(gaussian.prepare_fock(r, winkel, alpha, n), xs, xs)
    a.contourf(xs, xs, w, levels=np.linspace(0.02, 0.32, 9), cmap=NUR_BLAU)
    mittel, v = np.zeros(2), np.eye(2) / 2
    a.plot(*gaussian.ellipse(mittel, v), color=GRAU, linewidth=1.2, label="Grundzustand")
    mittel, v = gaussian.evolve(mittel, v, gaussian.squeezing(r))
    a.plot(*gaussian.ellipse(mittel, v), color=GRAU, linewidth=1.2, linestyle="--", label="gequetscht")
    mittel, v = gaussian.evolve(mittel, v, gaussian.rotation(winkel))
    a.plot(*gaussian.ellipse(mittel, v), color=GRAU, linewidth=1.2, linestyle=":", label="gedreht")
    mittel, v = gaussian.prepare(r, winkel, alpha)
    a.plot(*gaussian.ellipse(mittel, v), color=ORANGE, linewidth=2.0, label="verschoben (aus 2×2-Matrizen)")
    a.set_xlim(-3.2, 5.2), a.set_ylim(-3.6, 4.8)
    a.set_aspect("equal")
    a.legend(fontsize=8, frameon=False, loc="upper left")
    _achse(a, f"Gauß-Zustand: {n} Amplituden (blau) und eine Ellipse", "Ort x", "Impuls p")
    wk = oscillator.wigner(kerr, xs, xs)
    grenze = np.abs(wk).max()
    bild = b.pcolormesh(xs, xs, wk, cmap=ZWEI, vmin=-grenze, vmax=grenze, shading="gouraud", rasterized=True)
    fig.colorbar(bild, ax=b, fraction=0.046, pad=0.03, label="W(x, p)")
    b.set_aspect("equal")
    _achse(b, f"Nach dem Kerr-Effekt: kleinster Wert {de(wk.min(), '.2f')}", "Ort x", "Impuls p")
    b.grid(False)
    kovarianz = gaussian.two_mode(r2) @ gaussian.two_mode(r2).T / 2
    kreis = gaussian.ellipse(np.zeros(2), np.eye(2) / 2)
    c.plot(*kreis, color=GRAU, linewidth=1.2, label="Grundzustand")
    c.plot(*gaussian.ellipse(np.zeros(2), kovarianz[np.ix_([0, 2], [0, 2])]), color=BLAU, linewidth=2.0, label="Orte (x₁, x₂)")
    c.plot(*gaussian.ellipse(np.zeros(2), kovarianz[np.ix_([1, 3], [1, 3])]), color=ORANGE, linewidth=2.0, label="Impulse (p₁, p₂)")
    rand = 1.15 * np.sqrt(np.cosh(2 * r2) / 2 + abs(np.sinh(2 * r2)) / 2)
    c.set_xlim(-rand, rand), c.set_ylim(-rand, 1.75 * rand)
    c.set_aspect("equal")
    c.legend(fontsize=8, frameon=False, loc="upper left")
    _achse(c, f"Zwei Moden, r = {de(r2, 'g')}: x₁ ≈ x₂, p₁ ≈ −p₂", "erster Oszillator", "zweiter Oszillator")
    plt.tight_layout()
    plt.show()


# ----- Schritt 13: die Leiter der Grade -----
def _feld(ax, x, y, titel, zeilen, farbe, rand, breite=3.6, hoehe=1.05):
    ax.add_patch(FancyBboxPatch((x - breite / 2, y - hoehe / 2), breite, hoehe, boxstyle="round,pad=0.02,rounding_size=0.08",
                                facecolor=farbe, edgecolor=rand, linewidth=1.2, zorder=3))
    ax.text(x, y + 0.25, titel, ha="center", va="center", fontsize=9.3, color=TINTE, fontweight="bold", zorder=4)
    for k, zeile in enumerate(zeilen):
        ax.text(x, y - 0.03 - 0.26 * k, zeile, ha="center", va="center", fontsize=8.4, color=TINTE, zorder=4)


def degree_figure(runden=3, moden=3):
    """Links die Rechnung: Dimension der Lie-Algebra, die eine Menge von Erzeugern nach 0, 1, 2, … Runden von Klammern
    erzeugt. Bis Grad 2 bleibt sie stehen, mit einem Erzeuger vom Grad 3 (Oszillator) oder 4 (Fermionen) wächst sie.
    Rechts die Leiter als Tafel: Grad 1, Grad 2 und Grad ≥ 3 für Oszillator, Qubits und Fermionen."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(13.5, 5.0), width_ratios=[0.78, 1.6])
    x, p, xx, pp, xxx = qho.poly((1, 0)), qho.poly((0, 1)), qho.poly((2, 0)), qho.poly((0, 2)), qho.poly((3, 0))
    kurven = [("Q, P (Grad 1)", qho.boson_rounds([x, p], runden), BLAU, "-", "o"),
              ("Q, P, Q², P² (Grad ≤ 2)", qho.boson_rounds([x, p, xx, pp], runden), BLAU, "--", "s"),
              ("Q², P², Q³ (Grad 3 dazu)", qho.boson_rounds([xx, pp, xxx], runden), ORANGE, "-", "o"),
              (f"Fermionen, {moden} Moden: γγ (Grad 2)", qho.fermion_rounds(moden, False, runden), GRUEN, "-", "o"),
              ("dazu γ₁γ₂γ₃γ₄ (Grad 4)", qho.fermion_rounds(moden, True, runden), VIOLETT, "-", "o")]
    for name, dims, farbe, stil, marke in kurven:
        a.plot(range(len(dims)), dims, color=farbe, linestyle=stil, marker=marke, markersize=5, linewidth=1.6, label=name)
    a.set_xticks(range(runden + 1))
    a.legend(fontsize=8, frameon=False, loc="upper left")
    a.set_ylim(0, max(max(k[1]) for k in kurven) * 1.75)
    _achse(a, "Erzeugte Lie-Algebra: schließt sie sich?", "Runden von Klammern", "Dimension")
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
