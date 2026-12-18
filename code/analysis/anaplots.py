"""Notebook analysis: Abbildungen (ODEs am Pendel: Zustand und Lösung, Linearisierung an den Ruhelagen, Fluss und
Fläche, Schrittverfahren; Symmetrie einer ODE und Erhaltungsgröße; Grenzzyklus und Lorenz-Attraktor; Gradient,
Divergenz und Rotation an einfachen Feldern und am Pendelfeld; Bilanz aus Strom und Kontinuitätsgleichung; Lösungen
von PDEs als Flächen über Ort und Zeit; Funktionen als Vektoren mit Skalarprodukt, Koordinaten und Teilsummen; der
Operator d²/dx² als Matrix mit Spektrum; die Relation [Q, P] = i auf endlich vielen Niveaus und als Weyl-Relation;
Variationsrechnung an Brachistochrone, Wirkung des Pendels, Aufgaben mit Nebenbedingung und Dirichlet-Energie;
Burgers-Gleichung mit Charakteristiken und Stoß, Wirbel der Navier-Stokes-Gleichung in zwei Dimensionen; ein Netz als
Ansatz mit Energie oder Rest der Gleichung als Loss, der gelernte Lösungsoperator der Burgers-Gleichung).

Farben wie im Notebook lie: Blau und Orange für die beiden Sorten einer Abbildung, Grün = Hervorhebung, Grau =
Hilfslinien. In den Bildern zu ODEs und PDEs: Orange = Anfangswert oder Anfangsbedingung, Violett = Randbedingung,
Blau = Lösung zu späteren Zeiten.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Patch, Polygon
from matplotlib.ticker import MaxNLocator
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from scipy.linalg import expm

import diffeq
import hilbert
import learned
import nonlinear
import variation
from brackets import de                              # aus dem Ordner des Notebooks lie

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


def _pfeil(ax, start, ende, farbe, breite=2.2, kopf=14, z=6, **kw):
    ax.add_patch(FancyArrowPatch(start, ende, arrowstyle="-|>", mutation_scale=kopf, linewidth=breite, color=farbe, zorder=z,
                                 shrinkA=0, shrinkB=0, **kw))


# ----- Schritte 1 bis 4: ODEs am Pendel (Zustand und Lösung, Linearisierung, Fluss und Fläche, Schrittverfahren) -----
PFEILFELD = "#c2ccd8"                                # Pfeile des Richtungsfelds
STRICH = (0, (4, 2.5))                               # Strichmuster der Näherungen


def _pendelfeld(ax, mu, th_lim, om_lim, nx=23, ny=15, laenge=0.37, farbe=PFEILFELD):
    """Richtungsfeld des Pendels (θ′, ω′) = (ω, −sin θ − μω): Pfeile gleicher Länge (in Einheiten der Achsen)."""
    th, om = np.meshgrid(np.linspace(*th_lim, nx), np.linspace(*om_lim, ny))
    u, v = om, -np.sin(th) - mu * om
    norm = np.hypot(u, v) + 1e-9
    ax.quiver(th, om, u / norm, v / norm, color=farbe, angles="xy", scale_units="xy", scale=1.0 / laenge, width=0.0034,
              headwidth=3.6, zorder=1)


def _marke(ax, x, y, nummer, farbe, groesse=150):
    ax.scatter([x], [y], color=farbe, s=groesse, zorder=9)
    ax.text(x, y, str(nummer), color="white", fontsize=8.5, fontweight="bold", ha="center", va="center", zorder=10)


def _helle_waende(ax):
    ax.tick_params(labelsize=8, pad=-1)
    for achse in (ax.xaxis, ax.yaxis, ax.zaxis):
        achse.pane.set_facecolor("white"), achse.pane.set_edgecolor(HELL)


def ode_state_figure(start_grad=150):
    """Links: das Pendel in vier Zuständen einer ungedämpften Schwingung mit Anfangswert (start_grad, 0), unter 180°.
    Mitte: Phasenraum (θ, ω) mit dem Richtungsfeld der ODE, den Ruhelagen, Bahnen gleicher Energie und der Lösung zum
    Anfangswert mit denselben vier Zuständen. Rechts: dieselbe Lösung als Kurve über der Zeit; ihr Schatten auf der
    Rückwand ist die Bahn im Phasenraum, ihr Schatten am Boden der Zeitverlauf θ(t)."""
    periode, zeiten, marken, ts, ys = diffeq.pendulum_states(start_grad)
    th0 = np.radians(start_grad)
    farben = [ORANGE, BLAU, BLAU, BLAU]
    fig = plt.figure(figsize=(13.2, 4.9))
    gs = fig.add_gridspec(1, 3, width_ratios=[0.74, 1.26, 1.16], left=0.02, right=0.97, bottom=0.12, top=0.84, wspace=0.14)

    a = fig.add_subplot(gs[0])
    kreis = np.linspace(0, 2 * np.pi, 200)
    a.plot(np.sin(kreis), -np.cos(kreis), color=HELL, linewidth=1.0, linestyle="--", zorder=1)
    a.plot([0, 0], [0, -1.0], color=HELL, linewidth=1.0, zorder=1)
    for k, ((th, om), farbe) in enumerate(zip(marken, farben), start=1):
        x, y = np.sin(th), -np.cos(th)
        a.plot([0, x], [0, y], color=farbe, linewidth=2.2, alpha=0.9, zorder=3)
        _marke(a, x, y, k, farbe, groesse=190)
        if abs(om) > 1e-3:                                   # Geschwindigkeit: Pfeil entlang der Kreisbahn, Länge ∝ ω
            fuss = np.array([1.17 * x, 1.17 * y])
            _pfeil(a, fuss, fuss + 0.3 * om * np.array([np.cos(th), np.sin(th)]), farbe, breite=1.8, kopf=11)
            a.text(np.sign(x) * max(1.59 * abs(x), 0.62), 1.59 * y - 0.12, f"ω = {de(om, '.2f')}", color=BLAU_DUNKEL, fontsize=8.0,
                   ha="center", va="center")
    bogen = np.linspace(0, th0, 60)
    a.plot(0.32 * np.sin(bogen), -0.32 * np.cos(bogen), color=GRAU, linewidth=1.1, zorder=2)
    a.text(0.45 * np.sin(th0 / 2), -0.45 * np.cos(th0 / 2), "θ", color=GRAU, fontsize=10.5, ha="center", va="center")
    a.scatter([0], [0], color=TINTE, s=26, zorder=6)
    a.text(0.0, 1.32, "Zustände 1 und 3: ω = 0", color=GRAU, fontsize=8.0, ha="center", va="center")
    a.set_xlim(-1.8, 1.8), a.set_ylim(-1.8, 1.5), a.set_aspect("equal")
    a.set_xticks([]), a.set_yticks([])
    for seite in a.spines.values():
        seite.set_visible(False)
    a.set_title("Zustand: Winkel θ und\nWinkelgeschwindigkeit ω", fontsize=10.5, color=TINTE, loc="left")

    b = fig.add_subplot(gs[1])
    th_lim, om_lim = (-3.9, 3.9), (-2.9, 2.9)
    _pendelfeld(b, 0.0, th_lim, om_lim)
    th, om = np.linspace(*th_lim, 300), np.linspace(*om_lim, 220)
    tg, og = np.meshgrid(th, om)
    energie = 0.5 * og ** 2 + (1.0 - np.cos(tg))
    b.contour(th, om, energie, levels=(0.15, 0.6, 1.2), colors=GRAU, linewidths=0.9, alpha=0.75)
    b.contour(th, om, energie, levels=(2.0,), colors=TINTE, linewidths=1.3, linestyles="--")
    b.contour(th, om, energie, levels=(2.9,), colors=VIOLETT, linewidths=1.4)
    eine = ts <= periode
    b.plot(ys[eine, 0], ys[eine, 1], color=BLAU, linewidth=2.6, zorder=5)
    i_pf = int(np.argmin(np.abs(ts - 0.5 * zeiten[1])))
    b.annotate("", ys[i_pf + 6], ys[i_pf], arrowprops={"arrowstyle": "-|>", "color": BLAU, "linewidth": 2.4, "mutation_scale": 17}, zorder=6)
    for k, ((t_, o_), farbe) in enumerate(zip(marken, farben), start=1):
        _marke(b, t_, o_, k, farbe)
    b.scatter([0], [0], color=TINTE, s=52, zorder=8)
    b.scatter([-np.pi, np.pi], [0, 0], facecolor="white", edgecolor=TINTE, s=52, linewidth=1.6, zorder=8)
    kasten = {"facecolor": "white", "edgecolor": "none", "alpha": 0.85, "pad": 1.2}
    b.text(0.0, -0.24, "Ruhelage unten", fontsize=7.8, color=TINTE, ha="center", va="top", bbox=kasten, zorder=7)
    b.text(np.pi, -0.26, "Ruhelage oben", fontsize=7.8, color=TINTE, ha="center", va="top", bbox=kasten, zorder=7)
    b.text(th0 - 0.12, 0.42, "Anfangswert", fontsize=8.4, color=ORANGE_DUNKEL, fontweight="bold", ha="center" if th0 > 2.0 else "left",
           va="bottom", bbox=kasten, zorder=7)
    b.text(0.0, 2.52, "Überschlag", fontsize=8.0, color=VIOLETT_DUNKEL, ha="center", va="center", bbox=kasten, zorder=7)
    b.text(-2.05, 1.72, "Separatrix", fontsize=8.0, color=TINTE, ha="center", va="center", bbox=kasten, zorder=7, rotation=38)
    b.set_xlim(*th_lim), b.set_ylim(*om_lim)
    b.set_xticks([-np.pi, -np.pi / 2, 0, np.pi / 2, np.pi]), b.set_xticklabels(["−π", "−π/2", "0", "π/2", "π"])
    _achse(b, "Phasenraum: an jedem Zustand der Pfeil (θ′, ω′) = (ω, −sin θ)", "Winkel θ (Radiant)", "Winkelgeschwindigkeit ω")

    with plt.rc_context({"grid.color": LEER, "grid.linewidth": 0.6}):
        c = fig.add_subplot(gs[2], projection="3d", computed_zorder=False)
    t_max, boden = ts[-1], -2.9
    c.plot(ys[:, 0], ts, np.full_like(ts, boden), color=GRAU, linewidth=1.5, zorder=2)
    c.plot(ys[eine, 0], np.full_like(ts[eine], t_max), ys[eine, 1], color="#8fbdf0", linewidth=2.0, zorder=2)
    c.plot(ys[:, 0], ts, ys[:, 1], color=BLAU, linewidth=2.4, zorder=5)
    for t_, (th_, om_), farbe, k in zip(zeiten, marken, farben, range(1, 5)):
        c.plot([th_, th_], [t_, t_], [boden, om_], color=HELL, linewidth=0.9, zorder=3)
        c.scatter([th_], [t_], [om_], color=farbe, s=110, zorder=8, depthshade=False)
        c.text(th_, t_, om_, str(k), color="white", fontsize=8, fontweight="bold", ha="center", va="center", zorder=9)
    c.legend(handles=[Line2D([], [], color=BLAU, linewidth=2.4, label="Lösung (θ(t), ω(t))"),
                      Line2D([], [], color="#8fbdf0", linewidth=2.0, label="Schatten auf der Rückwand: Bahn im Phasenraum"),
                      Line2D([], [], color=GRAU, linewidth=1.5, label="Schatten am Boden: Zeitverlauf θ(t)")],
             fontsize=7.4, frameon=False, loc="upper left", bbox_to_anchor=(-0.04, 1.0), handlelength=1.8)
    c.set_xlim(*th_lim), c.set_ylim(0, t_max), c.set_zlim(boden, 2.9)
    c.set_xlabel("Winkel θ", labelpad=2), c.set_ylabel("Zeit t (s)", labelpad=-1), c.set_zlabel("ω", labelpad=-6)
    c.set_xticks([-np.pi, 0, np.pi]), c.set_xticklabels(["−π", "0", "π"])
    c.view_init(elev=24, azim=-58)
    c.set_box_aspect((1.25, 1.9, 0.8), zoom=1.12)
    _helle_waende(c)
    c.set_title("Lösung: eine Kurve über der Zeit", fontsize=10.5, color=TINTE, loc="left")
    _titel(fig, f"ODE am Pendel θ″ = −sin θ: Zustand, Richtungsfeld und die Lösung zum Anfangswert (θ, ω) = ({de(start_grad, 'g')}°, 0)")
    _rahmen(fig)
    plt.show()


def ode_linear_figure(mu=0.25, klein_grad=20, gross_grad=150):
    """Vier Felder zur Linearisierung an den Ruhelagen des Pendels mit Dämpfung mu. (1) Typ einer Ruhelage aus Spur und
    Determinante der Jacobi-Matrix J, mit den beiden Ruhelagen ohne und mit Dämpfung. (2) und (3) Bahnen des Pendels
    nahe der Ruhelage unten und oben gegen die lineare Lösung e^(tJ), oben mit den Eigenvektoren. (4) Periode der
    ungedämpften Schwingung gegen ihren größten Winkel, gegen die lineare Näherung 2π."""
    fig, (a, b, c, d) = plt.subplots(1, 4, figsize=(13.4, 4.25), width_ratios=[1.1, 1.0, 1.0, 1.1])

    grenze = max(2.7, mu + 0.6)
    sp = np.linspace(-grenze, grenze, 400)
    a.fill_between(sp, -1.7, 0, color=ORANGE_HELL, alpha=0.75, linewidth=0)
    a.fill_between(sp, np.minimum(sp ** 2 / 4, 2.6), 2.6, color=BLAU_HELL, alpha=0.8, linewidth=0)
    a.fill_between(sp, 0, np.minimum(sp ** 2 / 4, 2.6), color=GRUEN_HELL, alpha=0.75, linewidth=0)
    a.plot(sp, sp ** 2 / 4, color=GRAU, linewidth=1.0)
    a.axhline(0, color=GRAU, linewidth=1.0), a.plot([0, 0], [0, 2.6], color=TINTE, linewidth=1.6)
    a.text(0.0, -0.42, "Sattel: λ reell, ein Vorzeichen +, eins −", fontsize=7.4, color=ORANGE_DUNKEL, ha="center", va="center")
    a.text(-1.25, 1.95, "Spirale\nnach innen\n(stabil)", fontsize=7.6, color=BLAU_DUNKEL, ha="center", va="center")
    a.text(1.25, 1.95, "Spirale\nnach außen\n(instabil)", fontsize=7.6, color=BLAU_DUNKEL, ha="center", va="center")
    a.text(-2.08, 0.42, "Knoten\n(stabil)", fontsize=7.4, color=GRUEN_DUNKEL, ha="center", va="center")
    a.text(2.08, 0.42, "Knoten\n(instabil)", fontsize=7.4, color=GRUEN_DUNKEL, ha="center", va="center")
    a.text(0.07, 2.42, "Zentrum", fontsize=7.6, color=TINTE, ha="left", va="center")
    for theta, marke, name in ((0.0, "o", "Ruhelage unten"), (np.pi, "s", "Ruhelage oben")):
        ohne, mit = diffeq.pendulum_jacobian(theta, 0.0), diffeq.pendulum_jacobian(theta, mu)
        a.scatter([np.trace(ohne)], [np.linalg.det(ohne)], facecolor="white", edgecolor=TINTE, marker=marke, s=44, linewidth=1.4, zorder=6)
        a.scatter([np.trace(mit)], [np.linalg.det(mit)], color=TINTE, marker=marke, s=44, zorder=7)
        a.text(-mu - 0.2 if mu < 1.2 else -mu + 0.2, np.linalg.det(mit), name, fontsize=7.6, color=TINTE,
               ha="right" if mu < 1.2 else "left", va="center")
    a.set_xlim(-grenze, grenze), a.set_ylim(-1.7, 2.6)
    _achse(a, "Typ der Ruhelage aus Spur und det", "Spur J = λ₁ + λ₂", "det J = λ₁ · λ₂")
    a.legend(handles=[Line2D([], [], marker="o", color="none", markerfacecolor="white", markeredgecolor=TINTE, label="μ = 0"),
                      Line2D([], [], marker="o", color="none", markerfacecolor=TINTE, markeredgecolor=TINTE, label=f"μ = {de(mu, 'g')}")],
             fontsize=7.4, frameon=True, facecolor="white", edgecolor=HELL, loc="lower right", handletextpad=0.2)

    def nah(ax, theta, starts, t_ende, wo):
        """Bahnen des Pendels (blau) und der linearen Näherung e^(tJ) (orange) in einem Fenster um die Ruhelage."""
        fenster = 0.62
        mat = diffeq.pendulum_jacobian(theta, mu)
        th_lim, om_lim = (theta - fenster, theta + fenster), (-fenster, fenster)
        _pendelfeld(ax, mu, th_lim, om_lim, nx=13, ny=13, laenge=0.154)
        for start in starts:
            ts, ys = diffeq.pendulum_orbit((theta + start[0], start[1]), t_ende, mu=mu, n=1500)
            linear = np.array([expm(t * mat) @ np.array(start) for t in ts[::15]])
            ax.plot(ys[:, 0], ys[:, 1], color=BLAU, linewidth=2.0, zorder=4)
            ax.plot(theta + linear[:, 0], linear[:, 1], color=ORANGE, linewidth=1.5, linestyle=STRICH, zorder=5)
            ax.scatter([theta + start[0]], [start[1]], color=BLAU, s=22, zorder=6)
        ax.text(theta, -0.585, diffeq.eigen_text(mat), fontsize=8.2, color=TINTE, ha="center", va="bottom",
                bbox={"facecolor": "white", "edgecolor": HELL, "alpha": 0.94, "pad": 2.2}, zorder=9)
        ax.set_xlim(*th_lim), ax.set_ylim(*om_lim), ax.set_aspect("equal")
        _achse(ax, f"Ruhelage {wo}: {diffeq.fixed_point_type(mat).split(',')[0].split(' nach')[0]}", "Winkel θ (Radiant)", "ω")
        return mat

    nah(b, 0.0, [(0.5 * np.cos(w), 0.5 * np.sin(w)) for w in np.radians([20, 140, 260])], 9.0, "unten")
    b.scatter([0], [0], color=TINTE, s=46, zorder=8)
    b.legend(handles=[Line2D([], [], color=BLAU, linewidth=2.0, label="Pendel"),
                      Line2D([], [], color=ORANGE, linewidth=1.5, linestyle=STRICH, label="e^(tJ)")],
             fontsize=7.4, frameon=True, facecolor="white", edgecolor=HELL, framealpha=0.94, loc="upper left", handlelength=1.8)

    oben = nah(c, np.pi, [(-0.5, 0.36), (-0.5, 0.62), (0.5, -0.36), (0.5, -0.62), (-0.5, 0.5), (0.5, -0.5)], 2.6, "oben")
    werte, vektoren = np.linalg.eig(oben)
    kasten = {"facecolor": "white", "edgecolor": "none", "alpha": 0.88, "pad": 0.8}
    for wert, vek in zip(werte.real, vektoren.T.real):
        vek = vek / np.linalg.norm(vek) * (1 if vek[1] > 0 else -1)
        c.plot([np.pi - 0.9 * vek[0], np.pi + 0.9 * vek[0]], [-0.9 * vek[1], 0.9 * vek[1]], color=GRUEN if wert > 0 else VIOLETT,
               linewidth=1.5, zorder=3)
        c.text(np.pi + 0.66 * vek[0], 0.66 * vek[1] - 0.07, f"Eigenvektor\nzu λ = {de(wert, '.3f')}", fontsize=6.9,
               color=GRUEN_DUNKEL if wert > 0 else VIOLETT_DUNKEL, ha="left" if vek[0] < 0 else "right", va="top", bbox=kasten, zorder=9)
    c.scatter([np.pi], [0], facecolor="white", edgecolor=TINTE, s=50, linewidth=1.6, zorder=8)
    c.set_xticks([np.pi - 0.5, np.pi, np.pi + 0.5]), c.set_xticklabels(["π − 0,5", "π", "π + 0,5"])

    grad = np.linspace(0.5, 179.3, 500)
    d.plot(grad, [diffeq.pendulum_exact_period(g) for g in grad], color=BLAU, linewidth=2.3, label="Pendel")
    d.axhline(2 * np.pi, color=ORANGE, linewidth=1.6, linestyle=STRICH, label="linear, e^(tJ): 2π s")
    for g in (klein_grad, gross_grad):
        t_num = diffeq.pendulum_period(g)
        mehr = 100 * (t_num / (2 * np.pi) - 1)
        d.scatter([g], [t_num], color=BLAU, s=42, zorder=6)
        d.annotate(f"{de(g, 'g')}°: {de(t_num, '.2f')} s\n(+{de(mehr, '.2f' if mehr < 10 else '.0f')} %)", (g, t_num),
                   xytext=(g + (8 if g < 90 else -12), t_num + (2.3 if g < 90 else 2.0)), fontsize=7.8, color=TINTE,
                   ha="left" if g < 90 else "right", arrowprops={"arrowstyle": "-", "color": GRAU, "linewidth": 0.8})
    d.axvline(180, color=TINTE, linewidth=1.0, linestyle="--")
    d.text(163, 19.4, "Separatrix:\nPeriode → ∞", fontsize=7.6, color=TINTE, ha="right", va="top")
    d.set_xlim(0, 184), d.set_ylim(5.0, 20.0), d.set_xticks([0, 45, 90, 135, 180])
    _achse(d, "Reichweite der Näherung", "größter Winkel der Schwingung (Grad)", "Periode (s), ohne Dämpfung")
    d.legend(fontsize=7.6, frameon=False, loc="upper left")
    _titel(fig, f"Linearisierung an den Ruhelagen (μ = {de(mu, 'g')}): Die Eigenwerte der Jacobi-Matrix J bestimmen die Bahnen in der Nähe")
    plt.tight_layout(rect=(0, 0, 1, 0.93))
    plt.show()


def ode_flow_figure(mu=0.25, menge=(1.6, 0.0, 0.55), zeiten=(0.0, 2.0, 4.0, 6.0)):
    """Eine Scheibe von Anfangswerten (menge = θ, ω, Radius) unter dem Fluss des Pendels zu den Zeiten zeiten: links
    ohne Dämpfung, in der Mitte mit Dämpfung mu, jeweils mit der Bahn des Mittelpunkts. Rechts die gemessene Fläche,
    geteilt durch die Fläche am Anfang, gegen e^(t · Spur J)."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.5), width_ratios=[1.0, 1.0, 0.82])
    blau_reihe = LinearSegmentedColormap.from_list("blau_reihe", ["#a9cbf3", BLAU_DUNKEL])
    toene = [ORANGE] + [blau_reihe(k / max(len(zeiten) - 2, 1)) for k in range(len(zeiten) - 1)]
    faelle = ((a, 0.0, "ohne Dämpfung: Spur J = 0"), (b, mu, f"mit Dämpfung: Spur J = −μ = −{de(mu, 'g')}"))
    raender = {m: diffeq.flow_set(m, zeiten, menge) for _, m, _ in faelle}
    th_max = max(2.6, 1.08 * max(np.abs(th).max() for rand in raender.values() for th, _ in rand))
    om_max = max(2.15, 1.08 * max(np.abs(om).max() for rand in raender.values() for _, om in rand))
    verhaeltnis = {}
    for ax, m, titel in faelle:
        _pendelfeld(ax, m, (-th_max, th_max), (-om_max - 0.75, om_max), nx=19, ny=17, laenge=0.278)
        ts, ys = diffeq.pendulum_orbit(menge[:2], zeiten[-1], mu=m, n=1500)
        ax.plot(ys[:, 0], ys[:, 1], color=TINTE, linewidth=0.9, alpha=0.6, zorder=3)
        verhaeltnis[m] = diffeq.area_ratios(m, zeiten, menge)
        for (th, om), farbe in zip(raender[m], toene):
            ax.fill(th, om, color=farbe, alpha=0.72, linewidth=0, zorder=4)
            ax.plot(np.append(th, th[0]), np.append(om, om[0]), color=ORANGE_DUNKEL if farbe == ORANGE else BLAU_DUNKEL, linewidth=0.9, zorder=5)
        ax.scatter([0], [0], color=TINTE, s=40, zorder=8)
        ax.set_xlim(-th_max, th_max), ax.set_ylim(-om_max - 0.75, om_max)             # unten Platz für die Legende
        _achse(ax, titel, "Winkel θ (Radiant)", "Winkelgeschwindigkeit ω")
        ax.legend(handles=[Patch(facecolor=farbe, alpha=0.8, label=f"t = {de(t, 'g')} s: Fläche × {de(v, '.3f')}")
                           for farbe, t, v in zip(toene, zeiten, verhaeltnis[m])],
                  fontsize=7.5, frameon=True, facecolor="white", edgecolor=HELL, framealpha=0.94, loc="lower left", handlelength=1.2)
    tt = np.linspace(0, zeiten[-1] * 1.08, 100)
    c.plot(tt, np.ones_like(tt), color=GRAU, linewidth=1.6, label="ohne Dämpfung: e^(0·t) = 1")
    c.plot(tt, np.exp(-mu * tt), color=BLAU, linewidth=1.8, label=f"mit Dämpfung: e^(−μt), μ = {de(mu, 'g')}")
    c.scatter(zeiten, verhaeltnis[0.0], facecolor="white", edgecolor=TINTE, s=44, linewidth=1.5, zorder=6, label="gemessen, ohne Dämpfung")
    c.scatter(zeiten, verhaeltnis[mu], color=TINTE, s=44, zorder=6, label="gemessen, mit Dämpfung")
    c.set_xlim(0, zeiten[-1] * 1.08), c.set_ylim(0, 1.18)
    _achse(c, "Fläche(t) / Fläche(0) = e^(t · Spur J)", "Zeit t (s)", "Verhältnis der Flächen")
    c.legend(fontsize=7.5, frameon=False, loc="lower left")
    _titel(fig, "Der Fluss bewegt ganze Mengen von Anfangswerten: Die Spur der Jacobi-Matrix ist die Änderungsrate der Fläche (lie, Schritt 5)")
    plt.tight_layout(rect=(0, 0, 1, 0.93))
    plt.show()


def ode_numerics_figure(h=0.05, start_grad=60.0, h_bild=0.6, t_lauf=20.0, t_fehler=10.0):
    """Drei Schrittverfahren am ungedämpften Pendel. Links: ein Schritt der Weite h_bild nach Euler und nach RK4 gegen
    die Lösung der ODE, mit den vier Stellen, an denen RK4 die Steigung auswertet. Mitte: Lauf mit der Schrittweite h
    bis t_lauf im Phasenraum, mit den Energien. Rechts: Abstand zur Lösung bei t_fehler gegen die Schrittweite."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.5))
    farbe = {"Euler": ORANGE, "symplektischer Euler": GRUEN, "RK4": BLAU}

    schritt = diffeq.one_step(h=h_bild)
    kurve, p0, ziel = schritt["kurve"], schritt["kurve"][0], schritt["kurve"][-1]
    alle = np.vstack([kurve, schritt["euler"]])
    th_lim = (alle[:, 0].min() - 0.2, alle[:, 0].max() + 0.2)
    om_lim = (alle[:, 1].min() - 0.14, alle[:, 1].max() + 0.2)
    _pendelfeld(a, 0.0, th_lim, om_lim, nx=13, ny=12, laenge=(th_lim[1] - th_lim[0]) / 12.0)
    a.plot(kurve[:, 0], kurve[:, 1], color=TINTE, linewidth=2.4, zorder=4)
    _pfeil(a, p0, schritt["euler"], ORANGE, breite=2.0, kopf=13)
    for stelle, steigung in zip(schritt["stellen"], schritt["steigungen"]):
        halb = steigung / np.linalg.norm(steigung) * 0.085
        a.plot([stelle[0] - halb[0], stelle[0] + halb[0]], [stelle[1] - halb[1], stelle[1] + halb[1]], color=BLAU, linewidth=2.2, zorder=6)
    a.scatter(*zip(*schritt["stellen"][1:]), facecolor="white", edgecolor=BLAU, s=26, linewidth=1.2, zorder=7)
    a.scatter([p0[0], ziel[0]], [p0[1], ziel[1]], color=TINTE, s=48, zorder=8)
    a.scatter([schritt["euler"][0]], [schritt["euler"][1]], color=ORANGE, s=50, zorder=8)
    a.scatter([schritt["rk4"][0]], [schritt["rk4"][1]], color=BLAU, s=22, zorder=9)
    kasten = {"facecolor": "white", "edgecolor": "none", "alpha": 0.86, "pad": 1.0}
    a.text(p0[0] + 0.03, p0[1] + 0.05, "y(t)", fontsize=8.4, color=TINTE, ha="center", va="bottom", bbox=kasten, zorder=10)
    a.text(ziel[0] - 0.045, ziel[1] + 0.035, "y(t + h),\nRK4", fontsize=8.4, color=TINTE, ha="right", va="center", bbox=kasten, zorder=10)
    a.text(schritt["euler"][0] + 0.04, schritt["euler"][1] - 0.02, "Euler", fontsize=8.4, color=ORANGE_DUNKEL, ha="left", va="top", bbox=kasten, zorder=10)
    a.set_xlim(*th_lim), a.set_ylim(*om_lim)
    _achse(a, f"Ein Schritt der Weite h = {de(h_bild, 'g')}", "Winkel θ (Radiant)", "Winkelgeschwindigkeit ω")
    a.legend(handles=[Line2D([], [], color=TINTE, linewidth=2.4, label="Lösung der ODE"),
                      Line2D([], [], color=ORANGE, linewidth=2.0, label="Euler: y + h·f(y)"),
                      Line2D([], [], color=BLAU, linewidth=2.2, label="RK4: vier Steigungen, gemittelt")],
             fontsize=7.6, frameon=True, facecolor="white", edgecolor=HELL, framealpha=0.94, loc="upper left")

    n, bahnen, energien = diffeq.long_run(h, start_grad, t_lauf)
    e0 = energien["Euler"][0]
    th, om = np.linspace(-2.6, 2.6, 240), np.linspace(-3.0, 2.0, 240)
    tg, og = np.meshgrid(th, om)
    b.contour(th, om, 0.5 * og ** 2 + 1 - np.cos(tg), levels=(e0,), colors=TINTE, linewidths=3.4, alpha=0.28)
    b.plot(bahnen["Euler"][:, 0], bahnen["Euler"][:, 1], color=ORANGE, linewidth=1.5, zorder=4)
    b.plot(bahnen["symplektischer Euler"][:, 0], bahnen["symplektischer Euler"][:, 1], color=GRUEN, linewidth=1.5, zorder=5)
    b.plot(bahnen["RK4"][:, 0], bahnen["RK4"][:, 1], color=BLAU, linewidth=1.3, linestyle=STRICH, zorder=6)
    b.scatter([bahnen["Euler"][0, 0]], [0], color=TINTE, s=40, zorder=8)
    b.set_xlim(-2.6, 2.6), b.set_ylim(-3.0, 1.9)
    _achse(b, f"{n} Schritte der Weite h = {de(h, 'g')} (bis t = {de(t_lauf, 'g')} s)", "Winkel θ (Radiant)", "Winkelgeschwindigkeit ω")
    sympl = energien["symplektischer Euler"]
    b.legend(handles=[Line2D([], [], color=TINTE, linewidth=3.4, alpha=0.28, label=f"Lösung: E = {de(e0, '.3f')}"),
                      Line2D([], [], color=ORANGE, linewidth=1.5, label=f"Euler: E wächst auf {de(energien['Euler'][-1], '.3f')}"),
                      Line2D([], [], color=GRUEN, linewidth=1.5, label=f"symplektischer Euler: E = {de(sympl.min(), '.3f')} bis {de(sympl.max(), '.3f')}"),
                      Line2D([], [], color=BLAU, linewidth=1.3, linestyle=STRICH, label=f"RK4: |ΔE| ≤ {de(np.abs(energien['RK4'] - e0).max(), '.1e')}")],
             fontsize=7.3, frameon=True, facecolor="white", edgecolor=HELL, framealpha=0.94, loc="lower left")

    hs, fehler, steigung = diffeq.convergence(float(start_grad), float(t_fehler))
    for name in diffeq.VERFAHREN:
        c.loglog(hs, fehler[name], color=farbe[name], marker="o", markersize=4.5, linewidth=1.8, label=f"{name}: Steigung {de(steigung[name], '.2f')}")
    c.axvline(h, color=GRAU, linewidth=0.9, linestyle=":")
    c.text(h, 0.985, f" h = {de(h, 'g')}", transform=c.get_xaxis_transform(), fontsize=7.6, color=GRAU, ha="left", va="top")
    c.set_xlim(hs.min() * 0.8, hs.max() * 1.25)
    _achse(c, f"Fehler bei t = {de(t_fehler, 'g')} s gegen die Schrittweite", "Schrittweite h (s)", "Abstand zur Lösung")
    c.legend(fontsize=7.8, frameon=False, loc="lower right", title="Fehler ∝ h^Steigung", title_fontsize=7.8)
    _titel(fig, "Numerische Lösung: Das Verfahren ersetzt die ODE durch eine Schrittregel; die Ordnung bestimmt, wie schnell der Fehler mit h fällt")
    plt.tight_layout(rect=(0, 0, 1, 0.93))
    plt.show()


# ----- Schritt 5: Symmetrie einer ODE und Erhaltungsgröße -----
def galois_lie_figure(k=0.25):
    """3 Panels: Links Galois (3 diskrete Nullstellen von x³ − 2; gezeichnet sind die 120°-Sprünge, die Untergruppe C₃
    der Galois-Gruppe S₃). Mitte Lie 'vorher'
    (gekoppelte ODE dy/dx = (x − ky)/(−kx − y): stetige Drehung SO(2) schiebt jede Spiral-Lösung auf eine andere).
    Rechts Lie 'nachher' in Symmetriekoordinaten (φ, ln r): dieselbe Kurvenschar wird zu parallelen Geraden."""
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(13, 4.4), width_ratios=[0.95, 1.05, 1.05])

    rad, tc = 2 ** (1 / 3), np.linspace(0, 2 * np.pi, 200)
    ax1.plot(rad * np.cos(tc), rad * np.sin(tc), color=HELL, linewidth=1.1, linestyle="--", zorder=1)
    ax1.axhline(0, color=LEER, linewidth=0.9, zorder=0), ax1.axvline(0, color=LEER, linewidth=0.9, zorder=0)
    winkel = [0.0, 2 * np.pi / 3, 4 * np.pi / 3]
    pts = np.array([[rad * np.cos(w), rad * np.sin(w)] for w in winkel])
    ax1.plot(np.append(pts[:, 0], pts[0, 0]), np.append(pts[:, 1], pts[0, 1]), color="#cfd8e3", linewidth=1.2, zorder=2)
    for w0 in winkel:
        arc = np.linspace(w0 + 0.18, w0 + 2 * np.pi / 3 - 0.18, 40)
        ax1.plot(1.13 * rad * np.cos(arc), 1.13 * rad * np.sin(arc), color=BLAU, linewidth=2.0, zorder=4)
        ax1.annotate("", (1.13 * rad * np.cos(arc[-1]), 1.13 * rad * np.sin(arc[-1])),
                     (1.13 * rad * np.cos(arc[-4]), 1.13 * rad * np.sin(arc[-4])),
                     arrowprops={"arrowstyle": "-|>", "color": BLAU, "linewidth": 2.0}, zorder=5)
    for p, txt, (dx, dy) in zip(pts, ("α₁", "α₂", "α₃"), ((0.16, 0.16), (-0.06, 0.24), (-0.06, -0.26))):
        ax1.scatter(p[0], p[1], color=TINTE, s=58, zorder=6)
        ax1.text(p[0] + dx, p[1] + dy, txt, fontsize=9.2, fontweight="bold", color=TINTE, ha="center", va="center", zorder=7)
    ax1.text(0.0, -1.66, "zyklische Vertauschung (120°): C₃ ⊂ S₃", color=BLAU, fontsize=8.4, fontweight="bold", ha="center", va="center")
    ax1.set_xlim(-1.85, 1.85), ax1.set_ylim(-1.85, 1.75), ax1.set_aspect("equal")
    _achse(ax1, "Galois: diskrete Punkte (x³ − 2 = 0)", "Re", "Im")

    gx, gy = np.meshgrid(np.linspace(-1.75, 1.75, 13), np.linspace(-1.75, 1.75, 13))
    u_v, v_v = -k * gx - gy, gx - k * gy
    norm = np.hypot(u_v, v_v) + 1e-9
    ax2.quiver(gx, gy, u_v / norm, v_v / norm, color="#c6d0dc", angles="xy", scale_units="xy", scale=4.2, width=0.004, headwidth=3.5, zorder=1)
    ax2.axhline(0, color=LEER, linewidth=0.9, zorder=0), ax2.axvline(0, color=LEER, linewidth=0.9, zorder=0)
    phi = np.linspace(0.0, 2.3 * np.pi, 220)
    r0_werte = (1.55, 1.15, 0.85)
    for r0, farbe in zip(r0_werte, (BLAU, ORANGE, GRUEN)):
        r = r0 * np.exp(-k * phi)
        ax2.plot(r * np.cos(phi), r * np.sin(phi), color=farbe, linewidth=2.2, zorder=4)
    dphi = np.log(r0_werte[0] / r0_werte[1]) / k
    phi_m = 2.0
    r_m = r0_werte[0] * np.exp(-k * phi_m)
    t_rot = np.linspace(phi_m, phi_m - dphi, 40)
    ax2.plot(r_m * np.cos(t_rot), r_m * np.sin(t_rot), color=TINTE, linewidth=2.0, linestyle="--", zorder=6)
    ax2.annotate("", (r_m * np.cos(t_rot[-1]), r_m * np.sin(t_rot[-1])),
                 (r_m * np.cos(t_rot[-5]), r_m * np.sin(t_rot[-5])),
                 arrowprops={"arrowstyle": "-|>", "color": TINTE, "linewidth": 2.0}, zorder=7)
    ax2.scatter([r_m * np.cos(phi_m), r_m * np.cos(phi_m - dphi)], [r_m * np.sin(phi_m), r_m * np.sin(phi_m - dphi)],
                color=[BLAU, ORANGE], s=48, zorder=8)
    ax2.text(0.0, 1.48, "Drehung SO(2) schiebt Kurve auf Kurve", color=TINTE, fontsize=8.0, fontweight="bold",
             ha="center", va="center", bbox={"facecolor": "white", "edgecolor": HELL, "alpha": 0.92, "pad": 2.0}, zorder=8)
    ax2.set_xlim(-1.85, 1.85), ax2.set_ylim(-1.85, 1.85), ax2.set_aspect("equal")
    _achse(ax2, "Lie (vorher): gekoppelte Kurven in (x, y)", "x", "y")

    for r0, farbe in zip(r0_werte, (BLAU, ORANGE, GRUEN)):
        c_val = np.log(r0)
        vorz = f"+ {de(c_val, '.2f')}" if c_val >= 0 else f"− {de(-c_val, '.2f')}"
        ax3.plot(phi, c_val - k * phi, color=farbe, linewidth=2.2, label=f"ln r = −{de(k, 'g')} φ {vorz}", zorder=4)
    y_m = np.log(r_m)
    ax3.annotate("", (phi_m - dphi, y_m), (phi_m, y_m),
                 arrowprops={"arrowstyle": "-|>", "color": TINTE, "linewidth": 2.0, "linestyle": "--", "shrinkA": 0, "shrinkB": 0}, zorder=6)
    ax3.scatter([phi_m, phi_m - dphi], [y_m, y_m], color=[BLAU, ORANGE], s=48, zorder=7)
    ax3.text(4.6, 0.35, f"d(ln r)/dφ = −{de(k, 'g')}\n(φ fällt heraus →\nparallele Geraden!)", color=TINTE, fontsize=8.2,
             fontweight="bold", ha="center", va="center",
             bbox={"facecolor": "white", "edgecolor": GRUEN, "linewidth": 1.0, "alpha": 0.94, "pad": 3.0}, zorder=7)
    ax3.set_xlim(-0.2, 7.3), ax3.set_ylim(-2.1, 0.85)
    _achse(ax3, "Lie (nachher): Symmetriekoordinaten (φ, ln r)", "Symmetriewinkel φ (rad)", "ln r")
    ax3.legend(fontsize=7.7, frameon=False, loc="lower left")
    _titel(fig, "Lie-Theorie als Galois-Theorie für ODEs: Symmetrie tauscht Lösungen und begradigt gekoppelte Gleichungen")
    plt.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()


def noether_pendulum_figure():
    """2 Panels direkt am ungedämpften Pendel: Links die Zeitverschiebungs-Symmetrie t ↦ t + a. Rechts die zugehörige
    Noether-Erhaltungsgröße E(θ, ω) = ½ω² + (1 − cos θ) als Höhenlinien im Phasenraum (Ordnung 2 → 1D-Kurven)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.3), width_ratios=[1.0, 1.12])

    ts = np.linspace(0, 14, 900)
    shift, t_per = 2.4, diffeq.pendulum_period(120)
    t_grid = np.linspace(0, t_per, 600)
    y_full = diffeq.rk4(lambda y: diffeq.pendulum_rhs(y, mu=0.0), (np.radians(120), 0.0), t_grid)
    ax1.plot(ts, np.degrees(np.interp(ts % t_per, t_grid, y_full[:, 0])), color=BLAU, linewidth=2.4, label="Lösung θ(t)")
    ax1.plot(ts, np.degrees(np.interp((ts - shift) % t_per, t_grid, y_full[:, 0])), color=ORANGE, linewidth=2.2,
             label=f"verschoben θ(t − {de(shift, 'g')})")
    ax1.plot(ts, np.degrees(np.interp((ts - 2 * shift) % t_per, t_grid, y_full[:, 0])), color=GRUEN, linewidth=1.8, linestyle="--",
             label=f"verschoben θ(t − {de(2 * shift, 'g')})")
    ax1.annotate("", (shift, 125), (0.0, 125), arrowprops={"arrowstyle": "-|>", "color": ORANGE, "linewidth": 2.0})
    ax1.text(shift / 2, 133, "t ↦ t + a", color=ORANGE, fontsize=8.8, fontweight="bold", ha="center", va="bottom")
    ax1.axhline(0, color=LEER, linewidth=0.9, zorder=0)
    ax1.set_xlim(0, 14), ax1.set_ylim(-145, 175)
    _achse(ax1, "Zeittranslations-Symmetrie am Pendel: t ↦ t + a", "Zeit t (s)", "Winkel θ (Grad)")
    ax1.legend(fontsize=7.9, frameon=True, facecolor="white", edgecolor=HELL, framealpha=0.92, loc="lower right")

    th, om = np.linspace(-3.6, 3.6, 220), np.linspace(-2.5, 2.5, 160)
    th_g, om_g = np.meshgrid(th, om)
    e_g = 0.5 * om_g ** 2 + (1.0 - np.cos(th_g))
    blau_map = LinearSegmentedColormap.from_list("nur_blau", ["white", "#cfe2f7", BLAU])
    ax2.contourf(th, om, np.minimum(e_g, 3.8), levels=np.linspace(0.0, 3.8, 16), cmap=blau_map, alpha=0.55)
    cs = ax2.contour(th, om, e_g, levels=(0.2, 0.7, 1.5, 2.0, 2.7), colors=(GRUEN, BLAU, ORANGE, TINTE, VIOLETT),
                     linewidths=(2.0, 2.2, 2.4, 1.8, 1.6), linestyles=("-", "-", "-", "--", "-"))
    ax2.clabel(cs, fmt=lambda v: f"E = {de(v, '.1f')}", fontsize=7.8, inline=True)
    ax2.scatter([0], [0], color=TINTE, s=46, zorder=6)
    ax2.scatter([-np.pi, np.pi], [0, 0], facecolor="white", edgecolor=TINTE, s=50, linewidth=1.5, zorder=6)
    ax2.text(0.0, -2.28, "E = ½ω² + (1 − cos θ) = const  ⇒  ω(θ) = ±√(2(E − 1 + cos θ))  (Ordnung 2 → 1D-Kurve!)",
             fontsize=8.0, fontweight="bold", color=TINTE, ha="center", va="bottom",
             bbox={"facecolor": "white", "edgecolor": HELL, "alpha": 0.92, "pad": 2.5})
    ax2.set_xlim(-3.6, 3.6), ax2.set_ylim(-2.5, 2.5)
    _achse(ax2, "Folge (Noether): Höhenlinien E(θ, ω) = const lösen die ODE", "Winkel θ (Radiant)", "Winkelgeschwindigkeit ω")
    _titel(fig, "Dasselbe Prinzip am Pendel: Zeit-Symmetrie (links) liefert Erhaltungsgröße E und drückt die ODE auf 1D-Kurven (rechts)")
    plt.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()


# ----- Schritt 6: Grenzzyklus und seltsamer Attraktor -----
def _zehner(wert):
    """Zahl als Zehnerpotenz mit hochgestelltem Exponenten, z. B. 10⁻⁸ oder 3·10⁻⁵."""
    exponent = int(np.floor(np.log10(wert)))
    mantisse = wert / 10.0 ** exponent
    hoch = ("⁻" if exponent < 0 else "") + str(abs(exponent)).translate(HOCH)
    return f"10{hoch}" if abs(mantisse - 1.0) < 1e-9 else f"{de(mantisse, 'g')}·10{hoch}"


def attractor_figure(abstand=1e-8, mu_vdp=1.0):
    """Links: Van-der-Pol-Oszillator im Phasenraum (x, x′) mit Richtungsfeld; Lösungen zu drei Anfangswerten laufen auf
    den Grenzzyklus. Mitte: eine Lösung des Lorenz-Systems (blau) und am Ende der Zeitspanne zwei Lösungen, deren
    Anfangswerte sich um abstand unterschieden (dunkelblau, orange). Rechts: der Abstand dieser beiden Lösungen über
    der Zeit, logarithmisch, mit der angepassten Geraden e^(λt)."""
    fig = plt.figure(figsize=(13.2, 4.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[0.95, 1.1, 1.0], left=0.055, right=0.975, bottom=0.13, top=0.86, wspace=0.34)

    a = fig.add_subplot(gs[0])
    _, _, umlauf = diffeq.limit_cycle(float(mu_vdp))
    x_max = max(3.4, 1.7 * np.abs(umlauf[:, 0]).max())
    v_max = max(3.6, 1.35 * np.abs(umlauf[:, 1]).max())
    xg, vg = np.meshgrid(np.linspace(-x_max, x_max, 19), np.linspace(-v_max, v_max, 17))
    u, v = vg, mu_vdp * (1 - xg ** 2) * vg - xg
    norm = np.hypot(u, v) + 1e-9
    a.quiver(xg, vg, u / norm, v / norm, color=PFEILFELD, angles="xy", scale_units="xy", scale=3.2, width=0.0036, headwidth=3.6, zorder=1)
    ts = np.linspace(0, 18, 2500)
    for start, farbe in (((0.1, 0.0), ORANGE), ((-0.94 * x_max, 0.9 * v_max), BLAU), ((0.88 * x_max, -0.92 * v_max), GRUEN)):
        ys = diffeq.reference(lambda y: diffeq.van_der_pol_rhs(y, mu_vdp), start, ts)
        a.plot(ys[:, 0], ys[:, 1], color=farbe, linewidth=1.6, zorder=4)
        a.scatter([start[0]], [start[1]], color=farbe, s=34, zorder=6)
    a.plot(umlauf[:, 0], umlauf[:, 1], color=TINTE, linewidth=2.6, zorder=5)
    a.set_xlim(-x_max, x_max), a.set_ylim(-v_max, v_max)
    _achse(a, f"Van der Pol (μ = {de(mu_vdp, 'g')}): Grenzzyklus", "x", "x′")
    a.legend(handles=[Line2D([], [], color=TINTE, linewidth=2.6, label="Grenzzyklus"),
                      Line2D([], [], marker="o", color=ORANGE, linewidth=1.6, markersize=5, label="Lösungen zu drei Anfangswerten")],
             fontsize=7.6, frameon=True, facecolor="white", edgecolor=HELL, framealpha=0.94, loc="upper right")

    ts, eins, zwei, dist, rate, achse, t_grenze = diffeq.lorenz_pair(float(abstand))
    with plt.rc_context({"grid.color": LEER, "grid.linewidth": 0.6}):
        b = fig.add_subplot(gs[1], projection="3d", computed_zorder=False)
    spaet = ts > ts[-1] - 6
    b.plot(eins[:, 0], eins[:, 1], eins[:, 2], color=BLAU, linewidth=0.55, alpha=0.9)
    b.plot(zwei[spaet, 0], zwei[spaet, 1], zwei[spaet, 2], color=ORANGE, linewidth=1.3)
    b.plot(eins[spaet, 0], eins[spaet, 1], eins[spaet, 2], color=BLAU_DUNKEL, linewidth=1.3)
    b.set_xlabel("x", labelpad=-6), b.set_ylabel("y", labelpad=-6), b.set_zlabel("z", labelpad=-6)
    b.view_init(elev=18, azim=-62)
    b.set_box_aspect((1.2, 1.2, 0.95), zoom=1.2)
    _helle_waende(b)
    b.tick_params(labelsize=7.5, pad=-2)
    b.set_title("Lorenz-System: seltsamer Attraktor", fontsize=10.5, color=TINTE, loc="left")
    b.legend(handles=[Line2D([], [], color=BLAU, linewidth=0.8, label=f"eine Lösung, t = 0 bis {de(ts[-1], 'g')}"),
                      Line2D([], [], color=BLAU_DUNKEL, linewidth=1.3, label=f"dieselbe, t = {de(ts[-1] - 6, 'g')} bis {de(ts[-1], 'g')}"),
                      Line2D([], [], color=ORANGE, linewidth=1.3, label=f"Anfangswert um {_zehner(abstand)} verschoben")],
             fontsize=7.2, frameon=False, loc="upper left", bbox_to_anchor=(-0.08, 1.0), handlelength=1.6)

    c = fig.add_subplot(gs[2])
    fenster = (ts > 1.0) & (ts < t_grenze)
    c.semilogy(ts, dist, color=TINTE, linewidth=1.5, label="Abstand der beiden Lösungen")
    c.semilogy(ts[fenster], np.exp(achse + rate * ts[fenster]), color=ORANGE, linewidth=2.0, linestyle=STRICH,
               label=f"e^(λt) mit λ = {de(rate, '.2f')}")
    c.set_xlim(0, ts[-1]), c.set_ylim(abstand / 5, 300)
    _achse(c, f"Zwei Anfangswerte im Abstand {_zehner(abstand)}", "Zeit t", "Abstand der Lösungen")
    c.legend(fontsize=7.8, frameon=False, loc="lower right")
    _titel(fig, "Langzeitverhalten nichtlinearer ODEs: Grenzzyklus (2 Dimensionen) und seltsamer Attraktor (3 Dimensionen, Chaos)")
    _rahmen(fig)
    plt.show()


# ----- Schritt 7: Gradient, Divergenz und Rotation an einfachen Feldern -----
def _kreis_im_feld(ax, start, ende, mitte_start, mitte_ende):
    """Ein Kreis von Punkten am Anfang (orange) und nach dem Fluss (blau), je mit der Marke vom Mittelpunkt zum ersten
    Punkt: An ihr sieht man die Drehung."""
    for rand, mitte, farbe, hell, dunkel in ((start, mitte_start, ORANGE, ORANGE_HELL, ORANGE_DUNKEL),
                                             (ende, mitte_ende, BLAU, BLAU_HELL, BLAU_DUNKEL)):
        ax.fill(rand[0], rand[1], color=hell, alpha=0.88, linewidth=0, zorder=4)
        ax.plot(np.append(rand[0], rand[0][0]), np.append(rand[1], rand[1][0]), color=farbe, linewidth=1.8, zorder=5)
        ax.plot([mitte[0], rand[0][0]], [mitte[1], rand[1][0]], color=dunkel, linewidth=1.6, zorder=6)
        ax.scatter([rand[0][0]], [rand[1][0]], color=dunkel, s=20, zorder=7)


def _kasten(ax, x, y, text, **kw):
    ax.text(x, y, text, fontsize=8.3, color=TINTE, zorder=8, linespacing=1.35,
            bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor=HELL, alpha=0.94), **kw)


def operators_figure(punkt=(1.0, 0.5), zeit=0.5, radius=0.35):
    """Die drei Differentialoperatoren je an einem Feld der Ebene. Links: ein Skalarfeld mit Höhenlinien, seinem
    Gradientenfeld und dem Gradienten am Punkt punkt. Mitte: die Quelle v = (x, y). Rechts: der Wirbel v = (−y, x).
    In Mitte und rechts ein Kreis von Punkten um punkt, am Anfang (orange) und nach der Zeit zeit (blau)."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.6))
    px, py = float(punkt[0]), float(punkt[1])
    bilder = [diffeq.circle_image(mat, punkt, radius, zeit)[1] for mat in (diffeq.SOURCE, diffeq.VORTEX)]
    faktor = max(1.0, max(np.abs(bild[0]).max() for bild in bilder) / 2.5, max(np.abs(bild[1]).max() for bild in bilder) / 1.9)
    grenzen = (-2.7 * faktor, 2.7 * faktor, -2.1 * faktor, 2.1 * faktor)             # der Kreis bleibt auch nach dem Fluss im Bild
    x, y = np.meshgrid(np.linspace(grenzen[0], grenzen[1], 240), np.linspace(grenzen[2], grenzen[3], 190))
    phi = diffeq.landscape(x, y)
    a.contourf(x, y, phi, levels=np.linspace(-1.0, 1.0, 21), cmap=LinearSegmentedColormap.from_list("feld", ["#a9cbf3", "white", "#f9b99a"]))
    a.contour(x, y, phi, levels=[-0.8, -0.6, -0.4, -0.2, 0.2, 0.4, 0.6, 0.8], colors=GRAU, linewidths=0.6, alpha=0.55)
    phi_p = float(diffeq.landscape(px, py))
    if abs(phi_p) > 1e-9:
        a.contour(x, y, phi, levels=[phi_p], colors=TINTE, linewidths=1.3, linestyles="solid")
    gx, gy = np.meshgrid(np.linspace(-2.4, 2.4, 13) * faktor, np.linspace(-1.8, 1.8, 10) * faktor)
    g = diffeq.landscape_gradient(gx, gy)
    a.quiver(gx, gy, g[0], g[1], color=GRAU, alpha=0.8, angles="xy", scale_units="xy", scale=3.1, width=0.0042, headwidth=3.6, zorder=3)
    g_p = diffeq.landscape_gradient(px, py)
    _pfeil(a, (px, py), (px + g_p[0], py + g_p[1]), GRUEN_DUNKEL, breite=2.6, kopf=15, z=7)
    a.scatter([px], [py], color=TINTE, s=34, zorder=8)
    a.text(-1.0, 0.0, "Berg", fontsize=8.5, color=ORANGE_DUNKEL, ha="center", va="center", fontweight="bold", zorder=6)
    a.text(1.0, 0.0, "Senke", fontsize=8.5, color=BLAU_DUNKEL, ha="center", va="center", fontweight="bold", zorder=6)
    _kasten(a, grenzen[0] + 0.12 * faktor, grenzen[2] + 0.12 * faktor, f"grad φ = ({de(g_p[0], '.2f')}; {de(g_p[1], '.2f')}) am Punkt\n"
            f"Betrag {de(float(np.hypot(*g_p)), '.2f')}: steilster Anstieg", ha="left", va="bottom")
    _achse(a, "Gradient: Skalarfeld → Vektorfeld\nzeigt bergauf, senkrecht zur Höhenlinie", "x", "y")

    for ax, mat, titel, name in ((b, diffeq.SOURCE, "Divergenz: Vektorfeld → Skalarfeld\nQuelle v = (x, y)", "Quelle"),
                                 (c, diffeq.VORTEX, "Rotation: Vektorfeld → Drehrate\nWirbel v = (−y, x)", "Wirbel")):
        ax.quiver(gx, gy, mat[0, 0] * gx + mat[0, 1] * gy, mat[1, 0] * gx + mat[1, 1] * gy, color=PFEILFELD, angles="xy",
                  scale_units="xy", scale=6.5, width=0.0042, headwidth=3.6, zorder=1)
        start, ende, flaeche, winkel = diffeq.circle_image(mat, punkt, radius, zeit)
        weg = np.array([expm(s * mat) @ np.array([px, py]) for s in np.linspace(0.0, zeit, 40)])
        ax.plot(weg[:, 0], weg[:, 1], color=TINTE, linewidth=0.9, alpha=0.6, zorder=3)
        _kreis_im_feld(ax, start, ende, (px, py), weg[-1])
        ax.scatter([0], [0], color=TINTE, s=26, zorder=8)
        div_v, rot_v = float(np.trace(mat)), float(mat[1, 0] - mat[0, 1])
        _kasten(ax, grenzen[0] + 0.12 * faktor, grenzen[2] + 0.12 * faktor, f"div v = {de(div_v, 'g')}, rot v = {de(rot_v, 'g')}\n"
                f"nach t = {de(zeit, 'g')}: Fläche × {de(flaeche, '.3f')}, Drehung {de(winkel, '.1f')}°", ha="left", va="bottom")
        _achse(ax, titel, "x", "y")
    for ax in (a, b, c):
        ax.set_xlim(grenzen[0], grenzen[1]), ax.set_ylim(grenzen[2], grenzen[3])
        ax.set_aspect("equal")
    c.legend(handles=[Patch(facecolor=ORANGE_HELL, edgecolor=ORANGE, label="Kreis am Anfang"),
                      Patch(facecolor=BLAU_HELL, edgecolor=BLAU, label=f"nach t = {de(zeit, 'g')}")],
             fontsize=7.8, frameon=True, facecolor="white", edgecolor=HELL, framealpha=0.94, loc="upper right", handlelength=1.2)
    _titel(fig, "Die drei Differentialoperatoren der Vektoranalysis: Der Gradient misst den Anstieg, die Divergenz die Quellen, "
                "die Rotation die Wirbel")
    fig.subplots_adjust(left=0.045, right=0.99, bottom=0.11, top=0.80, wspace=0.17)
    plt.show()


# ----- Schritt 8: die drei Operatoren am Pendelfeld -----
def field_figure(mu=0.25, start_grad=150, radius=0.42, zeit=0.8):
    """Links: Höhenlinien der Energie E mit grad E (orange) und dem um 90° gedrehten Gradienten Ω grad E (blau), dem
    Feld des ungedämpften Pendels. Mitte: rot f als Farbe, dazu je ein Kreis von Anfangswerten an der Ruhelage unten
    und am Sattel, am Anfang (orange) und nach der Zeit zeit (blau). Rechts: die Energie entlang der Bahn zum
    Anfangswert (start_grad, 0) gegen E(0) − ∫ μ ω² dt, dazu die Verlustrate μ ω²."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.6), width_ratios=[1.0, 1.14, 0.95])

    th, om = np.meshgrid(np.linspace(-3.5, 3.5, 300), np.linspace(-2.7, 2.7, 300))
    energie = 0.5 * om ** 2 + 1.0 - np.cos(th)
    a.contour(th, om, energie, levels=[0.15, 0.5, 1.0, 1.5, 2.5, 3.2], colors=HELL, linewidths=1.0)
    a.contour(th, om, energie, levels=[2.0], colors=GRAU, linewidths=1.2, linestyles=[STRICH])
    gt, go = np.meshgrid(np.linspace(-3.0, 3.0, 7), np.linspace(-2.0, 2.0, 5))
    grad_e = diffeq.energy_gradient(gt, go)
    gedreht = np.einsum("ij,j...->i...", diffeq.QUARTER_TURN, grad_e)
    norm = np.maximum(np.hypot(*grad_e), 1e-9) ** 0.5 / 0.42                       # Länge ∝ Wurzel des Betrags: lesbar bis zum Rand
    for feld, farbe in ((grad_e, ORANGE), (gedreht, BLAU)):
        a.quiver(gt, go, feld[0] / norm, feld[1] / norm, color=farbe, angles="xy", scale_units="xy", scale=1.0, width=0.0062,
                 headwidth=3.6, zorder=3)
    a.set_xlim(-3.5, 3.5), a.set_ylim(-2.7, 4.3)
    _achse(a, "Gradient: grad E steht senkrecht auf den Höhen-\nlinien, Ω grad E läuft sie entlang", "Winkel θ (Radiant)", "Winkelgeschwindigkeit ω")
    a.legend(handles=[Line2D([], [], color=ORANGE, linewidth=2.5, label="grad E = (sin θ, ω)"),
                      Line2D([], [], color=BLAU, linewidth=2.5, label="Ω grad E = (ω, −sin θ): Pendel ohne Dämpfung"),
                      Line2D([], [], color=GRAU, linewidth=1.2, linestyle=STRICH, label="Höhenlinien von E, gestrichelt E = 2")],
             fontsize=7.8, frameon=False, loc="upper center")

    th, om = np.meshgrid(np.linspace(-1.5, 4.7, 240), np.linspace(-1.75, 1.75, 60))
    bild = b.pcolormesh(th, om, -np.cos(th) - 1.0, cmap=LinearSegmentedColormap.from_list("rot", ["#a9cbf3", "white"]), vmin=-2.0, vmax=0.0,
                        shading="auto", rasterized=True, zorder=0)
    _pendelfeld(b, mu, (-1.3, 4.5), (-1.55, 1.55), nx=14, ny=9, laenge=0.3, farbe="#8a97a8")
    for name, theta in (("Ruhelage unten", 0.0), ("Sattel", np.pi)):
        start, ende, flaeche, _, _ = diffeq.circle_at(theta, mu, radius, zeit)
        _kreis_im_feld(b, start, ende, (theta, 0.0), (theta, 0.0))
        rot_f = -np.cos(theta) - 1.0 + 0.0
        zusatz = "Drehung\nmit der Rate 1" if abs(rot_f) > 1e-9 else "nur Strecken\nund Stauchen"
        _kasten(b, theta, -0.8, f"{name}\nrot f = {de(rot_f, 'g')}: {zusatz}\nFläche × {de(flaeche, '.3f')}", ha="center", va="top")
    b.set_xlim(-1.5, 4.7), b.set_ylim(-1.75, 1.75)
    _achse(b, f"Divergenz und Rotation: ein Kreis von Anfangswerten\nnach t = {de(zeit, 'g')} s; div f = −μ, also Fläche × e^(−μt) = "
              f"{de(float(np.exp(-mu * zeit)), '.3f')}", "Winkel θ (Radiant)", "")
    b.grid(False)
    leiste = fig.colorbar(bild, ax=b, fraction=0.045, pad=0.02, ticks=[-2, -1, 0])
    leiste.set_label("rot f = −cos θ − 1", fontsize=8.3)
    leiste.outline.set_edgecolor(HELL)

    ts, energie, verlust, aus_feld = diffeq.energy_balance(mu, start_grad)
    c.fill_between(ts, 0, verlust, color=HELL, linewidth=0, label="Verlustrate μ ω²")
    c.plot(ts, energie, color=BLAU, linewidth=2.4, label="E(t) entlang der Bahn")
    c.plot(ts, aus_feld, color=ORANGE, linewidth=1.5, linestyle=STRICH, label="E(0) − ∫ μ ω² dt")
    c.set_xlim(0, ts[-1]), c.set_ylim(0, max(2.45, 1.3 * float(energie[0])))
    _achse(c, "Das Feld als Ableitung entlang der Bahn:\ndE/dt = X(E) = −μ ω²", "Zeit t (s)", "Energie E")
    c.legend(fontsize=7.8, frameon=False, loc="upper right")
    c.text(0.97, 0.55, "X = ω ∂/∂θ + (−sin θ − μω) ∂/∂ω\nX(E) = ω · sin θ + (−sin θ − μω) · ω", transform=c.transAxes, ha="right",
           fontsize=8.3, color=TINTE, linespacing=1.35)
    _titel(fig, f"Ein Vektorfeld, drei Ableitungen: das gedämpfte Pendel f = (ω, −sin θ − μω) mit μ = {de(mu, 'g')} "
                f"als gedrehter Gradient minus Reibung, f = (Ω − R) grad E")
    plt.tight_layout(rect=(0, 0, 1, 0.93))
    plt.show()


# ----- Schritt 9: von der Bilanz zur PDE -----
def balance_figure(breite=0.4, rauschen=0.012, alpha=0.15, modes=None, mu=0.25, menge=(1.6, 0.0, 0.55), t_wolke=4.0):
    """Links: Anfangskurve T(x, 0) auf dem Stab und ihr Strom j = −α ∂T/∂x, mit einer Zelle der Breite breite und den
    Strömen an ihren Rändern. Mitte: Mittelwert der Temperatur über den Stab für isolierte und für feste Enden, für
    feste Enden auch aus dem Strom über den Rand (Satz von Gauß). Rechts: eine Wolke von Anfangswerten im Feld des
    gedämpften Pendels zur Zeit t_wolke, ohne Rauschen und mit Rauschen der Stärke D = rauschen."""
    fig = plt.figure(figsize=(13.2, 4.7))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.2, 1.0], hspace=0.1, wspace=0.27)
    a, a_unten, b, c = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[:, 1]), fig.add_subplot(gs[:, 2])

    xs = np.linspace(0.0, diffeq.ROD_L, 801)
    _, _, x1, x2, j1, j2, bilanz, _ = diffeq.rod_cell(breite, alpha, modes)
    strom = diffeq.rod_flux(xs, alpha, modes)
    for ax in (a, a_unten):
        ax.axvspan(x1, x2, color=ORANGE_HELL, linewidth=0, zorder=0)
        ax.set_xlim(0.0, diffeq.ROD_L)
    a.plot(xs, diffeq.rod_profile(xs, modes), color=ORANGE, linewidth=2.6)
    _achse(a, "Bilanz einer Zelle: Zufluss minus Abfluss ändert\nden Inhalt, ∂T/∂t = −∂j/∂x = " + de(bilanz, ".3f"), "", "Temperatur T(x, 0)")
    a.set_xticks([])
    a_unten.plot(xs, strom, color=GRUEN, linewidth=2.2)
    a_unten.axhline(0.0, color=GRAU, linewidth=0.8)
    spanne = float(np.ptp(strom)) or 1.0
    for x, j in ((x1, j1), (x2, j2)):
        if abs(j) > 1e-12:
            _pfeil(a_unten, (x, j), (x + np.sign(j) * 0.14 * diffeq.ROD_L, j), GRUEN_DUNKEL, breite=2.4, kopf=14, z=7)
        a_unten.scatter([x], [j], color=GRUEN_DUNKEL, s=26, zorder=8)
    a_unten.set_ylim(float(strom.min()) - 0.42 * spanne, float(strom.max()) + 0.1 * spanne)
    _achse(a_unten, "", "Ort x", "Strom j = −α ∂T/∂x")
    _stab_achse(a_unten)
    a_unten.text(0.02, 0.06, f"j > 0: Strom nach rechts; an der Zelle {de(j1, '+.3f')} und {de(j2, '+.3f')}", transform=a_unten.transAxes,
                 fontsize=7.8, color=GRAU)

    ts, isoliert, fest, aus_rand = diffeq.rod_means(alpha, modes)
    b.plot(ts, isoliert, color=GRAU, linewidth=2.2, label="isolierte Enden: j = 0 am Rand")
    b.plot(ts, fest, color=BLAU, linewidth=3.4, alpha=0.75, label="feste Enden: Mittelwert von T")
    b.plot(ts, aus_rand, color=TINTE, linewidth=1.3, linestyle=STRICH, label="Start + ∫ (j(0) − j(L)) dt / L")
    werte = np.concatenate([isoliert, fest])
    rand = 0.12 * (float(np.ptp(werte)) or 0.1)
    b.set_xlim(0.0, ts[-1]), b.set_ylim(float(werte.min()) - rand, float(werte.max()) + 2.6 * rand)
    _achse(b, "Satz von Gauß am Stab: Der Inhalt ändert sich\nnur durch den Strom über den Rand", "Zeit t", "Mittelwert von T über den Stab")
    b.legend(fontsize=7.8, frameon=False, loc="upper left")

    start, ohne, mit = diffeq.density_cloud(mu, menge, t_wolke, rauschen)
    alle = np.concatenate([start, ohne, mit], axis=1)
    th_max = max(2.6, 1.1 * float(np.abs(alle[0]).max()))
    om_lo, om_hi = min(-2.0, 1.1 * float(alle[1].min())), max(2.0, 1.1 * float(alle[1].max()))
    _pendelfeld(c, mu, (-th_max, th_max), (om_lo, om_hi + 0.9), nx=17, ny=13, laenge=0.3)
    for punkte, farbe, deck in ((start, ORANGE, 0.55), (mit, GRUEN, 0.5), (ohne, BLAU, 0.75)):
        c.plot(punkte[0], punkte[1], ".", color=farbe, markersize=2.4, alpha=deck, zorder=4)
    c.set_xlim(-th_max, th_max), c.set_ylim(om_lo, om_hi + 0.9)
    _achse(c, "Die PDE zu einer ODE: Es wandert eine\nDichte ρ von Anfangswerten", "Winkel θ (Radiant)", "Winkelgeschwindigkeit ω")
    c.legend(handles=[Line2D([], [], marker="o", linestyle="", color=ORANGE, markersize=5, label="Anfang (t = 0)"),
                      Line2D([], [], marker="o", linestyle="", color=BLAU, markersize=5, label=f"t = {de(t_wolke, 'g')}: ∂ρ/∂t = −div(ρ f)"),
                      Line2D([], [], marker="o", linestyle="", color=GRUEN, markersize=5,
                             label=f"t = {de(t_wolke, 'g')} mit Rauschen: … + D Δρ, D = {de(rauschen, 'g')}")],
             fontsize=7.8, frameon=False, loc="upper left")
    _titel(fig, "Von der Bilanz zur PDE: Kontinuitätsgleichung ∂T/∂t = −div j und Stromgesetz j = −α grad T geben "
                "∂T/∂t = α div grad T = α ΔT")
    fig.subplots_adjust(left=0.06, right=0.99, bottom=0.115, top=0.80)
    plt.show()


# ----- Schritte 10 bis 13: PDEs als Flächen über Ort und Zeit -----
KANTE = "#9fb2c8"                                    # Gitterlinien auf den Flächen


def _achse3d(fig, platz, zlim, zlabel="Temperatur T", elev=24, azim=-58, zoom=1.0, kasten=(1.25, 1.55, 0.8)):
    """3D-Achse über Ort x (nach rechts), Zeit t (nach hinten) und Temperatur (nach oben), mit hellen Wänden."""
    with plt.rc_context({"grid.color": LEER, "grid.linewidth": 0.6}):
        ax = fig.add_subplot(platz, projection="3d", computed_zorder=False)
    ax.set_xlabel("Ort x", labelpad=-2), ax.set_ylabel("Zeit t", labelpad=-1), ax.set_zlabel(zlabel, labelpad=-4)
    ax.set_zlim(*zlim)
    ax.view_init(elev=elev, azim=azim)
    ax.set_box_aspect(kasten, zoom=zoom)
    ax.tick_params(labelsize=8, pad=-1)
    for achse in (ax.xaxis, ax.yaxis, ax.zaxis):
        achse.pane.set_facecolor("white"), achse.pane.set_edgecolor(HELL)
    return ax


def _wand(ax, punkte, boden, farbe):
    """Senkrechte Wand zwischen einer Kurve (Punkte x, t, T) und dem Boden."""
    unten = [(x, t, boden) for x, t, _ in punkte[::-1]]
    ax.add_collection3d(Poly3DCollection([list(punkte) + unten], facecolor=farbe, edgecolor="none", alpha=0.55, zorder=1))


def _raumzeit(ax, xs, ts, feld, boden, schnitte=(), rand=True, gitter=True):
    """Fläche u(x, t) über Ort und Zeit: vorn die Anfangskurve (orange, mit Wand bis zum Boden), wahlweise die beiden
    Ränder (violett) und Kurven zu späteren Zeiten (blau). Ohne Gitter wird die Fläche in voller Auflösung gezeichnet
    (für schmale Kurven, die wandern)."""
    if rand:
        _wand(ax, [(xs[-1], t, v) for t, v in zip(ts, feld[:, -1])], boden, VIOLETT_HELL)
    _wand(ax, [(x, ts[0], v) for x, v in zip(xs, feld[0])], boden, ORANGE_HELL)
    xg, tg = np.meshgrid(xs, ts)
    if gitter:
        ax.plot_surface(xg, tg, feld, color=BLAU_HELL, alpha=0.92, rstride=6, cstride=6, edgecolor=KANTE, linewidth=0.35,
                        antialiased=True, shade=False, zorder=2)
    else:
        ax.plot_surface(xg, tg, feld, color=BLAU_HELL, alpha=0.92, rstride=1, cstride=1, edgecolor="none", linewidth=0,
                        antialiased=False, shade=False, zorder=2)
    for t in schnitte:
        i = int(np.argmin(np.abs(ts - t)))
        ax.plot(xs, np.full_like(xs, ts[i]), feld[i], color=BLAU, linewidth=1.5, zorder=4)
    if rand:
        for j in (0, -1):
            ax.plot(np.full_like(ts, xs[j]), ts, feld[:, j], color=VIOLETT, linewidth=2.6, zorder=5)
    ax.plot(xs, np.full_like(xs, ts[0]), feld[0], color=ORANGE, linewidth=3.0, zorder=6)


def _rahmen(fig):
    """Unsichtbarer Rahmen um die ganze Abbildung. Das Notebook speichert Bilder eng zugeschnitten und rechnet die
    Beschriftung der Höhenachse einer 3D-Achse dabei nicht mit: Am rechten Rand würde sie abgeschnitten."""
    fig.add_artist(Polygon([[0, 0], [1, 0], [1, 1], [0, 1]], transform=fig.transFigure, fill=False, linewidth=0))


def _stab_achse(ax):
    """Ortsachse des Stabs mit den Marken 0, L/2 und L."""
    ax.set_xticks([0, diffeq.ROD_L / 2, diffeq.ROD_L]), ax.set_xticklabels(["0", "L/2", "L"])


def _grenzen(modes):
    """Kleinster und größter Wert der Anfangskurve und der Boden der 3D-Bilder."""
    werte = diffeq.rod_profile(np.linspace(0, diffeq.ROD_L, 801), modes)
    lo, hi = float(werte.min()), float(werte.max())
    boden = 0.0 if 0.0 <= lo <= 0.25 * (hi - lo) else lo - 0.05 * (hi - lo)
    return lo, hi, boden


def pde_conditions_figure(alpha=0.15, modes=None):
    """Links: Lösung der Wärmeleitungsgleichung auf einem Stab mit isolierten Enden als Fläche T(x, t), mit den drei
    Bedingungen: PDE im Inneren, Randbedingung an den Enden (violett), Anfangsbedingung bei t = 0 (orange). Rechts:
    die Regel der PDE an der Anfangskurve; jeder Pfeil zeigt α ∂²T/∂x², die Änderung der Temperatur je Zeit."""
    modes = diffeq.ROD_MODES if modes is None else modes
    lo, hi, boden = _grenzen(modes)
    spanne = hi - lo
    t_ende = 0.45 * diffeq.rod_time(alpha, modes)
    xs, ts = np.linspace(0, diffeq.ROD_L, 121), np.linspace(0, t_ende, 121)
    feld = diffeq.solve_rod_insulated(xs, ts, alpha, modes)
    fig = plt.figure(figsize=(13, 5.3))
    raster = fig.add_gridspec(1, 2, width_ratios=[1.45, 1.0], wspace=0.05)

    ax = _achse3d(fig, raster[0], (boden, hi + 0.07 * spanne), zoom=1.12)
    _raumzeit(ax, xs, ts, feld, boden, schnitte=t_ende * np.array([1 / 12, 1 / 4, 1 / 2, 1]))
    _stab_achse(ax)
    ax.set_title("Eine Lösung ist eine Fläche T(x, t) über Ort und Zeit", fontsize=10.5, color=TINTE, loc="left", y=0.98)
    ax.legend(handles=[
        Patch(facecolor=BLAU_HELL, edgecolor=KANTE, label="1) PDE im Inneren:  ∂T/∂t = α ∂²T/∂x²"),
        Line2D([], [], color=VIOLETT, linewidth=2.6, label="2) Randbedingung bei x = 0 und x = L:  ∂T/∂x = 0"),
        Line2D([], [], color=ORANGE, linewidth=3.0, label="3) Anfangsbedingung bei t = 0:  T(x, 0) = f(x)"),
        Line2D([], [], color=BLAU, linewidth=1.5, label="Temperaturkurven zu späteren Zeiten")],
        fontsize=8.6, frameon=True, facecolor="white", edgecolor=HELL, framealpha=0.95, loc="upper left", bbox_to_anchor=(0.0, 0.93))

    b = fig.add_subplot(raster[1])
    xf = np.linspace(0, diffeq.ROD_L, 400)
    dt = diffeq.rod_short_time(alpha, modes)
    b.plot(xf, diffeq.rod_profile(xf, modes), color=ORANGE, linewidth=2.6, label="T(x, 0)", zorder=4)
    b.plot(xf, diffeq.solve_rod_insulated(xf, [dt], alpha, modes)[0], color=BLAU, linewidth=1.6, linestyle="--",
           label=f"T(x, {de(dt, 'g')}): kurze Zeit später", zorder=3)
    orte = np.linspace(0, diffeq.ROD_L, 33)
    raten = alpha * diffeq.rod_curvature(orte, modes)
    mass = 0.27 * spanne / np.abs(raten).max()
    for x, y, rate in zip(orte, diffeq.rod_profile(orte, modes), raten):
        if abs(rate) < 0.05 * np.abs(raten).max():
            continue
        b.annotate("", (x, y + mass * rate), (x, y), zorder=5,
                   arrowprops={"arrowstyle": "-|>", "color": TINTE, "linewidth": 1.3, "shrinkA": 0, "shrinkB": 0, "mutation_scale": 9})
    b.text(0.02, 0.975, "nach unten gekrümmt (∂²T/∂x² < 0):\nwärmer als die Nachbarn, T sinkt", transform=b.transAxes,
           fontsize=8.4, color=TINTE, va="top")
    b.text(0.02, 0.02, "nach oben gekrümmt (∂²T/∂x² > 0):\nkälter als die Nachbarn, T steigt", transform=b.transAxes,
           fontsize=8.4, color=TINTE, va="bottom")
    b.set_xlim(-0.05, diffeq.ROD_L + 0.05), b.set_ylim(lo - 0.15 * spanne, hi + 0.27 * spanne)
    _stab_achse(b)
    _achse(b, "Die Regel der PDE: Pfeil ∝ α ∂²T/∂x² (Änderung je Zeit)", "Ort x", "Temperatur T")
    b.legend(fontsize=8.2, frameon=False, loc="upper right")
    _titel(fig, f"Wärmeleitung auf einem Stab mit isolierten Enden (α = {de(alpha, 'g')}): PDE, Randbedingung und "
                "Anfangsbedingung legen die Lösung fest")
    fig.subplots_adjust(left=0.0, right=0.985, top=0.88, bottom=0.11)
    plt.show()


def pde_modes_figure(alpha=0.15, modes=None):
    """Die Moden der Anfangskurve einzeln (bis zu drei, die mit den größten Amplituden): Jede behält ihre Form
    cos(nπx/L) im Ort (orange) und zerfällt in der Zeit mit e^(−α (nπ/L)² t) (grün), der Lösung der ODE
    a' = −α (nπ/L)² a. Der Titel nennt den Rest der Amplitude am Ende der Zeitachse."""
    modes = diffeq.ROD_MODES if modes is None else modes
    auswahl = sorted(sorted((n for n, a in modes.items() if n > 0 and a != 0), key=lambda n: -abs(modes[n]))[:3])
    hoehe = 1.07 * max(abs(modes[n]) for n in auswahl)
    t_ende = 0.45 * diffeq.rod_time(alpha, modes)
    xs, ts = np.linspace(0, diffeq.ROD_L, 121), np.linspace(0, t_ende, 121)
    fig = plt.figure(figsize=(13, 4.6))
    raster = fig.add_gridspec(1, 3, wspace=0.02)
    for i, n in enumerate(auswahl):
        feld = diffeq.solve_rod_insulated(xs, ts, alpha, {n: modes[n]})
        ax = _achse3d(fig, raster[i], (-hoehe, hoehe), zlabel="Anteil an T", zoom=1.02, kasten=(1.2, 1.5, 0.85))
        _raumzeit(ax, xs, ts, feld, -hoehe, schnitte=t_ende * np.array([1 / 4, 1 / 2, 1]), rand=False)
        ax.plot(np.zeros_like(ts), ts, feld[:, 0], color=GRUEN, linewidth=2.8, zorder=6)
        _stab_achse(ax)
        rest = np.exp(-diffeq.rod_rate(n, alpha) * t_ende)
        rest_text = f"{de(100 * rest, '.0f')} %" if rest >= 0.005 else f"{de(100 * rest, '.1f')} %" if rest >= 0.0005 else "unter 0,1 %"
        ax.set_title(f"n = {n}:  {de(modes[n], '.2f')} · cos({'' if n == 1 else n}πx/L) · e^(−α·{de((n * np.pi / diffeq.ROD_L) ** 2, 'g')}·t)\n"
                     f"nach t = {de(t_ende, '.2g')} noch {rest_text}", fontsize=9.8, color=TINTE, loc="left", y=0.94)
    fig.legend(handles=[
        Line2D([], [], color=ORANGE, linewidth=3.0, label="Form im Ort bei t = 0: aₙ cos(nπx/L)"),
        Line2D([], [], color=GRUEN, linewidth=2.8, label="Verlauf in der Zeit: aₙ e^(−α (nπ/L)² t), Lösung der ODE a' = −α (nπ/L)² a"),
        Line2D([], [], color=BLAU, linewidth=1.5, label="Kurven zu späteren Zeiten")],
        fontsize=8.6, frameon=False, loc="lower center", ncol=3)
    _titel(fig, f"Die Lösung ist eine Summe von Moden (α = {de(alpha, 'g')}, L = {'π' if np.isclose(diffeq.ROD_L, np.pi) else de(diffeq.ROD_L, '.3g')}): "
                "Jede behält ihre Form und zerfällt für sich, hohe n zuerst")
    fig.subplots_adjust(left=0.0, right=0.955, top=0.87, bottom=0.1)
    _rahmen(fig)
    plt.show()


def pde_boundary_figure(alpha=0.15, modes=None):
    """Dieselbe PDE und dieselbe Anfangskurve mit zwei Randbedingungen. Links isolierte Enden (∂T/∂x = 0): Der
    Mittelwert bleibt, der Endzustand ist konstant. Mitte feste Enden (T am Rand bleibt auf dem Anfangswert): Der
    Endzustand ist die Gerade zwischen den Randwerten, die Lösung von T'' = 0. Rechts beide Endzustände."""
    modes = diffeq.ROD_MODES if modes is None else modes
    lo, hi, boden = _grenzen(modes)
    spanne = hi - lo
    t_ende = 2.1 * diffeq.rod_time(alpha, modes)
    xs, ts = np.linspace(0, diffeq.ROD_L, 121), np.linspace(0, t_ende, 141)
    iso, fest = diffeq.solve_rod_insulated(xs, ts, alpha, modes), diffeq.solve_rod_fixed(xs, ts, alpha, modes)
    schnitte = t_ende * np.array([1 / 14, 3 / 14, 1 / 2, 1])
    fig = plt.figure(figsize=(13, 4.7))
    raster = fig.add_gridspec(1, 4, width_ratios=[1.12, 1.12, 0.1, 0.8], wspace=0.04)
    for i, (feld, titel) in enumerate(((iso, "Isolierte Enden: ∂T/∂x = 0 (kein Wärmestrom)"),
                                       (fest, "Feste Enden: T(0, t) und T(L, t) bleiben gleich"))):
        ax = _achse3d(fig, raster[i], (boden, hi + 0.07 * spanne), zoom=1.06, kasten=(1.2, 1.5, 0.85))
        _raumzeit(ax, xs, ts, feld, boden, schnitte=schnitte)
        _stab_achse(ax)
        ax.set_title(titel, fontsize=10.2, color=TINTE, loc="left", y=0.97)
    c = fig.add_subplot(raster[3])
    j = int(np.argmin(np.abs(ts - schnitte[1])))
    c.plot(xs, iso[0], color=ORANGE, linewidth=2.6, label="t = 0 (beide)")
    c.plot(xs, iso[j], color=BLAU, linewidth=1.4, alpha=0.7), c.plot(xs, fest[j], color=GRUEN, linewidth=1.4, alpha=0.7)
    c.plot(xs, np.full_like(xs, modes.get(0, 0.0)), color=BLAU, linewidth=2.4,
           label=f"isoliert, t → ∞: T = {de(modes.get(0, 0.0), '.2f')} (Mittelwert)")
    c.plot(xs, iso[0, 0] + (iso[0, -1] - iso[0, 0]) * xs / diffeq.ROD_L, color=GRUEN, linewidth=2.4,
           label="feste Enden, t → ∞: Gerade (T'' = 0)")
    _stab_achse(c)
    c.set_ylim(lo - 0.02 * spanne, hi + 0.45 * spanne)
    _achse(c, f"Endzustand (dünn: t = {de(ts[j], '.2g')})", "Ort x", "Temperatur T")
    c.legend(fontsize=7.9, frameon=False, loc="upper right")
    _titel(fig, f"Dieselbe PDE, dieselbe Anfangskurve, zwei Randbedingungen (α = {de(alpha, 'g')}): "
                "Die Randbedingung bestimmt den Endzustand")
    fig.subplots_adjust(left=0.0, right=0.985, top=0.87, bottom=0.12)
    plt.show()


def pde_types_figure(alpha=0.15, c=1.0):
    """Transport, Wärmeleitung und Welle an derselben Anfangskurve (periodisches Gitter), je als Fläche u(x, t):
    Transport verschiebt die Kurve entlang x = ct, Wärmeleitung glättet sie am Ort, die Welle (Anfangsgeschwindigkeit
    0) teilt sie in zwei halb so hohe Kurven entlang x = ±ct."""
    xs, ks = diffeq.pde_grid(512)
    u0 = diffeq.initial_profile(xs)
    t_ende = 1.6 / c
    ts = np.linspace(0, t_ende, 161)
    felder = (
        ("Transport  ∂u/∂t = −c ∂u/∂x\nForm bleibt, Ort x = ct", np.array([diffeq.solve_transport(u0, ks, t, c) for t in ts])),
        ("Wärmeleitung  ∂T/∂t = α ∂²T/∂x²\nOrt bleibt, Kurve wird glatt und flach", np.array([diffeq.solve_heat(u0, ks, t, alpha) for t in ts])),
        ("Welle  ∂²u/∂t² = c² ∂²u/∂x²\nzwei halb so hohe Kurven, x = ±ct", np.array([diffeq.solve_wave(u0, ks, t, c) for t in ts])),
    )
    fenster = np.abs(xs) <= 2.6
    hoch = float(u0.max())
    fig = plt.figure(figsize=(13, 4.6))
    raster = fig.add_gridspec(1, 3, wspace=0.02)
    for i, (titel, feld) in enumerate(felder):
        ax = _achse3d(fig, raster[i], (-0.04 * hoch, 1.04 * hoch), zlabel="u bzw. T", elev=38, azim=-72, zoom=1.04, kasten=(1.45, 1.45, 0.62))
        _raumzeit(ax, xs[fenster], ts, feld[:, fenster], 0.0, schnitte=t_ende * np.arange(1, 9) / 8, rand=False, gitter=False)
        ax.set_title(titel, fontsize=9.8, color=TINTE, loc="left", y=0.94)
    fig.legend(handles=[
        Line2D([], [], color=ORANGE, linewidth=3.0, label="Anfangskurve bei t = 0 (in allen drei gleich)"),
        Line2D([], [], color=BLAU, linewidth=1.5, label=f"Kurven alle {de(t_ende / 8, 'g')} Zeiteinheiten bis t = {de(t_ende, 'g')}")],
        fontsize=8.6, frameon=False, loc="lower center", ncol=2)
    _titel(fig, f"Drei Gleichungen, dieselbe Anfangskurve (α = {de(alpha, 'g')}, c = {de(c, 'g')}): "
                "Transport verschiebt, Wärmeleitung glättet, die Welle teilt")
    fig.subplots_adjust(left=0.0, right=0.955, top=0.87, bottom=0.09)
    _rahmen(fig)
    plt.show()


# ----- Schritt 14: Funktionen als Vektoren -----
def _blautoene(n):
    """n Blautöne von hell nach dunkel."""
    return [plt.cm.Blues(w) for w in np.linspace(0.45, 0.95, n)]


def basis_figure(kasten=(0.3, 0.6), terme=16, punkte=24):
    """Links: das Skalarprodukt der Kastenfunktion f mit einer Basisfunktion als Summe über ein Gitter aus punkte
    Zellen. Mitte: die Koeffizienten cₙ = ⟨eₙ, f⟩, die ersten terme hervorgehoben. Rechts: Teilsummen aus terme/4,
    terme und 4·terme Moden mit ihrem Abstand zu f."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.5))
    laenge = diffeq.ROD_L
    xs = np.linspace(0.0, laenge, 2001)
    mode = hilbert.largest_mode(kasten, terme)
    koeff = hilbert.box_coefficients(kasten, max(4 * terme, 2 * terme + 1))
    tief = str(mode).translate(TIEF)

    x, f, e, summe = hilbert.riemann_product(kasten, mode, punkte)
    a.bar(x, f * e, width=0.92 * laenge / punkte, color=GRUEN_HELL, edgecolor=GRUEN, linewidth=0.8, zorder=2, label=f"Produkt f(xᵢ)·e{tief}(xᵢ)")
    a.plot(xs, hilbert.box(xs, kasten), color=ORANGE, linewidth=2.4, zorder=3, label="f: Kasten (Punkte: Einträge f(xᵢ))")
    a.plot(xs, hilbert.cosine_basis(mode + 1, xs)[mode], color=BLAU, linewidth=2.0, zorder=3, label=f"e{tief}: Basisfunktion")
    a.scatter(x, f, color=ORANGE_DUNKEL, s=13, zorder=4)
    a.scatter(x, e, color=BLAU_DUNKEL, s=13, zorder=4)
    a.axhline(0.0, color=GRAU, linewidth=0.8)
    a.set_xlim(0.0, laenge), a.set_ylim(-1.05, 1.75)
    _achse(a, f"Skalarprodukt als Summe: Σ f(xᵢ) e{tief}(xᵢ) Δx = {de(summe, '.3f')}\nmit {punkte} Punkten; ∫ f e{tief} dx = {de(koeff[mode], '.3f')}", "Ort x", "Funktionswert")
    _stab_achse(a)
    a.legend(fontsize=7.8, frameon=False, loc="upper right", ncol=1)

    n_bild = min(2 * terme, len(koeff))
    farben = [BLAU if n < terme else HELL for n in range(n_bild)]
    b.bar(np.arange(n_bild), koeff[:n_bild], color=farben, width=0.75, zorder=2)
    b.axhline(0.0, color=GRAU, linewidth=0.8)
    norm2 = (kasten[1] - kasten[0]) * laenge
    _kasten(b, 0.97, 0.95, f"‖f‖² = ∫ f² dx = {de(norm2, '.3f')}\nΣ cₙ² für n < {terme}: {de(float(np.sum(koeff[:terme] ** 2)), '.3f')}", transform=b.transAxes, ha="right", va="top")
    b.xaxis.set_major_locator(MaxNLocator(integer=True))
    _achse(b, "Koordinaten von f in der Basis: cₙ = ⟨eₙ, f⟩\n(Parseval: ‖f‖² = Σ cₙ²)", "Mode n", "Koeffizient cₙ")

    c.plot(xs, hilbert.box(xs, kasten), color=ORANGE, linewidth=2.4, zorder=2, label="f")
    stufen = (max(terme // 4, 1), terme, 4 * terme)
    for n, farbe in zip(stufen, _blautoene(3)):
        teil = hilbert.box_coefficients(kasten, n)
        c.plot(xs, hilbert.partial_sum(teil, xs), color=farbe, linewidth=1.5, zorder=3,
               label=f"N = {n}: ‖f − f_N‖ = {de(hilbert.distance(kasten, teil), '.3f')}")
    c.set_xlim(0.0, laenge), c.set_ylim(-0.3, 1.75)
    _achse(c, "Teilsumme f_N = Σ cₙ eₙ aus N Moden:\nDer Abstand ‖f − f_N‖ fällt, das Überschwingen bleibt", "Ort x", "Funktionswert")
    _stab_achse(c)
    c.legend(fontsize=7.8, frameon=False, loc="upper right")
    _titel(fig, "Funktionen als Vektoren: Skalarprodukt ⟨f, g⟩ = ∫ f g dx, Orthonormalbasis eₙ, Koordinaten cₙ = ⟨eₙ, f⟩")
    fig.subplots_adjust(left=0.055, right=0.99, bottom=0.12, top=0.80, wspace=0.25)
    plt.show()


# ----- Schritt 15: Operatoren und ihr Spektrum -----
def spectrum_figure(gitter=(10, 50, 200), kasten=(0.3, 0.6), alpha=0.15, zeit=0.05, zellen=8):
    """Links: die Matrix von d²/dx² auf zellen Zellen mit isolierten Enden, in Einheiten 1/Δx². Mitte: Beträge der
    Eigenwerte für die Gitter in gitter und für den Operator. Rechts: e^(tA) auf dem Kasten zu drei Zeiten vorwärts
    und zur Zeit −zeit rückwärts, dort mit so vielen Moden, dass die höchste um etwa das 20-Fache wächst."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.5))
    laenge = diffeq.ROD_L

    mat = hilbert.grid_laplacian(zellen) * (laenge / zellen) ** 2
    for i in range(zellen):
        for j in range(zellen):
            wert = mat[i, j]
            farbe = "white" if wert == 0 else BLAU_HELL if i == j else ORANGE_HELL
            a.add_patch(plt.Rectangle((j, zellen - 1 - i), 1, 1, facecolor=farbe, edgecolor=HELL, linewidth=0.8))
            if wert != 0:
                a.text(j + 0.5, zellen - 0.5 - i, de(wert, ".0f"), ha="center", va="center", fontsize=9,
                       color=BLAU_DUNKEL if i == j else ORANGE_DUNKEL)
    for zeile in (0, zellen - 1):
        a.add_patch(plt.Rectangle((0, zellen - 1 - zeile), zellen, 1, fill=False, edgecolor=VIOLETT, linewidth=2.2, zorder=5))
    a.set_xlim(-0.1, zellen + 0.1), a.set_ylim(-1.5, zellen + 0.1)
    a.set_aspect("equal"), a.axis("off")
    a.text(0.0, -0.45, "violett: Zeilen der Randbedingung. Isolierte Enden:\nEcke −1, feste Enden: Ecke −3", fontsize=8.0, color=VIOLETT_DUNKEL, va="top", linespacing=1.35)
    a.set_title(f"Operator als Matrix: d²/dx² auf {zellen} Zellen,\nin Einheiten 1/Δx²; symmetrisch", fontsize=10.5, color=TINTE, loc="left")

    for n, farbe in zip(gitter, _blautoene(len(gitter))):
        werte = np.abs(hilbert.grid_spectrum(n))[1:]
        b.loglog(np.arange(1, n), werte, color=farbe, linewidth=1.8, marker="o" if n <= 12 else None, markersize=3.5,
                 label=f"{n} Zellen: größtes |λ| = {de(werte[-1], '.0f')}")
        b.plot([n - 1], [werte[-1]], "o", color=farbe, markersize=5, zorder=5)
    k = np.arange(1, 4 * max(gitter))
    b.loglog(k, (k * np.pi / laenge) ** 2, color=TINTE, linewidth=1.2, linestyle=STRICH, label="Operator: (kπ/L)², ohne Schranke")
    b.set_xlim(0.8, 4 * max(gitter)), b.set_ylim(0.5, 400.0 * (4 * max(gitter) * np.pi / laenge) ** 2)
    _achse(b, "Spektrum: unten wie beim Operator; die Schranke\n4/Δx² der Matrix wächst mit der Auflösung", "Nummer k des Eigenwerts", "Betrag |λ| des Eigenwerts")
    b.legend(fontsize=7.8, frameon=False, loc="upper left")

    xs = np.linspace(0.0, laenge, 1601)
    c.plot(xs, hilbert.box(xs, kasten), color=ORANGE, linewidth=2.4, zorder=3, label="f (t = 0)")
    moden_rueck = int(np.clip(round(laenge / np.pi * np.sqrt(3.0 / (alpha * zeit))), 4, 200))
    _, rueck = hilbert.heat_flow(kasten, alpha, -zeit, moden_rueck, xs)
    c.plot(xs, rueck, color=GRUEN, linewidth=1.2, zorder=2, label=f"t = −{de(zeit, 'g')}, {moden_rueck} Moden")
    for t, farbe in zip((zeit, 10 * zeit, 100 * zeit), _blautoene(3)):
        c.plot(xs, hilbert.heat_flow(kasten, alpha, t, 2000, xs)[1], color=farbe, linewidth=1.9, zorder=4, label=f"t = {de(t, 'g')}")
    c.set_xlim(0.0, laenge), c.set_ylim(-0.9, 2.9)
    _achse(c, "e^(tA) auf dem Kasten: vorwärts glatt, beschränkt;\nrückwärts wächst jede weitere Mode stärker", "Ort x", "Temperatur T")
    _stab_achse(c)
    c.legend(fontsize=7.8, frameon=False, loc="upper right", ncol=2)
    _titel(fig, "Operatoren: d²/dx² ist als Matrix beschränkt, als Operator nicht; e^(tA) ist nur für t ≥ 0 auf jeder Funktion definiert")
    fig.subplots_adjust(left=0.03, right=0.99, bottom=0.12, top=0.80, wspace=0.22)
    plt.show()


# ----- Schritt 16: [Q, P] = i, Weyl-Relation, Clock und Shift -----
def weyl_figure(stufen=6, a=0.9, b=0.7, n_norm=300, n_weyl=40):
    """Links: Diagonale von −i [Q, P] auf stufen Niveaus. Mitte: Norm des Orts Q auf N Niveaus gegen √(2N). Rechts:
    Abweichung von der Weyl-Relation auf N Niveaus (auf dem Grundzustand und als Operatornorm) und von ZX = ωXZ für
    Clock und Shift mit d = N."""
    fig, (links, mitte, rechts) = plt.subplots(1, 3, figsize=(13.2, 4.5))

    diagonale = hilbert.truncated_commutator(stufen)
    niveaus = np.arange(stufen)
    links.bar(niveaus, diagonale, color=[BLAU] * (stufen - 1) + [ORANGE], width=0.7, zorder=2)
    links.axhline(1.0, color=TINTE, linewidth=1.2, linestyle=STRICH, zorder=3)
    links.axhline(0.0, color=GRAU, linewidth=0.8)
    spanne = 1.4 - diagonale[-1]
    links.text(-0.35, 1.0 + 0.045 * spanne, "[Q, P] = i verlangt 1 auf jedem Niveau", fontsize=8.3, color=TINTE, va="bottom")
    links.text(stufen - 1, diagonale[-1] / 2, f"−{stufen - 1}", ha="center", va="center", fontsize=10, color="white", zorder=4)
    links.set_xticks(niveaus), links.set_ylim(diagonale[-1] - 0.4, 1.0 + 0.19 * spanne)
    _achse(links, f"Auf {stufen} Niveaus: Diagonale von −i [Q, P].\nIhre Summe ist die Spur, also 0", "Niveau n", "Eintrag von −i [Q, P]")

    groessen = np.unique(np.round(np.geomspace(2, n_norm, 36)).astype(int))
    mitte.plot(groessen, [hilbert.position_norm(n) for n in groessen], color=BLAU, linewidth=2.2, marker="o", markersize=3.2, label="‖Q‖ auf N Niveaus")
    fein = np.linspace(2, n_norm, 300)
    mitte.plot(fein, np.sqrt(2 * fein), color=TINTE, linewidth=1.2, linestyle=STRICH, label="√(2N)")
    mitte.set_xlim(0, n_norm), mitte.set_ylim(0, None)
    _achse(mitte, "Norm des Orts: Sie wächst mit der Zahl der Niveaus\nohne Grenze, Q und P sind unbeschränkt", "Niveaus N", "Operatornorm ‖Q‖")
    mitte.legend(fontsize=7.8, frameon=False, loc="lower right")

    ns = np.arange(2, n_weyl + 1)
    fehler = np.array([hilbert.weyl_error(n, a, b) for n in ns])
    boden = 1e-17
    rechts.axhspan(boden, 1e-13, color=LEER, linewidth=0, zorder=0)
    rechts.semilogy(ns, fehler[:, 1], color=GRAU, linewidth=1.8, label="abgeschnittene Q, P: Operatornorm")
    rechts.semilogy(ns, np.maximum(fehler[:, 0], boden), color=BLAU, linewidth=2.2, marker="o", markersize=3.2, label="abgeschnittene Q, P: auf dem Grundzustand")
    rechts.semilogy(ns, np.maximum([hilbert.clock_shift_error(n) for n in ns], boden), color=VIOLETT, linestyle="", marker="s", markersize=3.6,
                    label="Clock und Shift, d = N: ZX = ωXZ")
    rechts.text(0.03, 0.17, "Rundung", transform=rechts.transAxes, fontsize=8.0, color=GRAU)
    rechts.set_xlim(1, n_weyl + 1), rechts.set_ylim(boden, 1e9)
    _achse(rechts, "Weyl-Relation auf N Niveaus: Abweichung von\ne^(−iaP) e^(ibQ) = e^(−iab) e^(ibQ) e^(−iaP)", "Niveaus N", "Norm der Abweichung")
    rechts.legend(fontsize=7.8, frameon=False, loc="upper right")
    _titel(fig, "[Q, P] = i: mit endlichen Matrizen unmöglich, mit den Exponentialen e^(−iaP) und e^(ibQ) als Relation der Gruppe erfüllbar")
    fig.subplots_adjust(left=0.055, right=0.99, bottom=0.12, top=0.80, wspace=0.25)
    plt.show()


# ----- Schritt 17: Brachistochrone (Funktional, Variation, Funktionalableitung) -----
def brachistochrone_figure(ziel=(2.0, 1.0), punkte=40):
    """Links: Gerade, Kreisbogen und Zykloide vom Start zum Ziel mit ihren Fallzeiten, dazu der Streckenzug, den der
    Abstieg von der Geraden aus findet. Mitte: Fallzeit T[y + εη] um die Gerade und um die Zykloide. Rechts: die
    Funktionalableitung δT/δy der drei Kurven."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.5))
    _, _, x, y_zyk = variation.cycloid(ziel, 2000)
    kurven = (("Gerade", variation.line(x, ziel), ORANGE, "-"), ("Kreisbogen", variation.circle_arc(x, ziel), GRAU, STRICH),
              ("Zykloide", y_zyk, BLAU, "-"))

    for name, y, farbe, strich in kurven:
        a.plot(x, y, color=farbe, linewidth=2.2, linestyle=strich, zorder=3, label=f"{name}: {de(variation.fall_time(x, y), '.3f')} s")
    xa, ya, _ = variation.descent(ziel, punkte)
    a.scatter(xa[1:-1], ya[1:-1], color=GRUEN, s=13, zorder=4, label=f"Abstieg von der Geraden aus: {de(variation.fall_time(xa, ya), '.3f')} s")
    a.scatter([0.0, ziel[0]], [0.0, ziel[1]], color=VIOLETT, s=46, zorder=5, label="feste Endpunkte")
    a.set_xlim(-0.08 * ziel[0], 1.05 * ziel[0]), a.set_ylim(1.85 * ziel[1], -0.12 * ziel[1])
    _achse(a, "Drei zulässige Kurven und ihre Fallzeit T[y]:\nDie Zykloide ist die schnellste", "Weg x (m)", "Tiefe y unter dem Start (m)")
    a.legend(fontsize=7.8, frameon=False, loc="lower left")

    eps = np.linspace(-0.22, 0.22, 89)
    for name, y, farbe, _ in (kurven[0], kurven[2]):
        zeit = variation.variation_curve(x, y, ziel, eps)
        steigung, _ = variation.first_variation(x, y, ziel)
        b.plot(eps, zeit, color=farbe, linewidth=2.2, zorder=3, label=f"um die {name}: δT = {de(steigung if abs(steigung) > 5e-5 else 0.0, '.3f')} s/m")
        t0 = variation.fall_time(x, y)
        b.plot(eps[30:59], t0 + steigung * eps[30:59], color=TINTE, linewidth=1.1, linestyle=STRICH, zorder=4)
        b.scatter([0.0], [t0], color=farbe, s=36, zorder=5, edgecolor="white", linewidth=0.8)
    b.axvline(0.0, color=GRAU, linewidth=0.8)
    _achse(b, "Variation y + εη mit η = sin(πx/X): An der Zykloide\nist T stationär, an der Geraden nicht", "Stärke ε der Variation (m)", "Fallzeit T[y + εη] (s)")
    b.legend(fontsize=7.8, frameon=False, loc="upper right")

    for name, y, farbe, strich in kurven:
        c.plot(x[1:-1], variation.functional_derivative(x, y), color=farbe, linewidth=2.2, linestyle=strich, zorder=3, label=name)
    c.axhline(0.0, color=GRAU, linewidth=0.8)
    c.set_xlim(0.0, ziel[0]), c.set_ylim(-2.6, 1.4)
    _kasten(c, 0.97, 0.06, "δT/δy < 0: Eine tiefere Kurve\nist an dieser Stelle schneller", transform=c.transAxes, ha="right", va="bottom")
    _achse(c, "Funktionalableitung δT/δy(x), der Gradient von T:\nEuler-Lagrange-Gleichung δT/δy = 0", "Weg x (m)", "δT/δy (s/m²)")
    c.legend(fontsize=7.8, frameon=False, loc="upper right")
    _titel(fig, "Brachistochrone: Das Funktional T[y] = ∫ √((1 + y′²)/(2gy)) dx ordnet jeder Kurve ihre Fallzeit zu; gesucht ist die Kurve mit δT = 0")
    fig.subplots_adjust(left=0.055, right=0.99, bottom=0.12, top=0.80, wspace=0.25)
    plt.show()


# ----- Schritt 18: Prinzip der kleinsten Wirkung am Pendel -----
def action_figure(theta0_grad=60, t_kurz=2.0, t_lang=5.0, eps_bild=0.3):
    """Links: die Bahn des Pendels über t_lang, zwei variierte Bahnen mit denselben Endpunkten und die Bahn, die das
    Newton-Verfahren aus der Wirkung über t_kurz findet. Mitte: S[θ + ε ηₙ] − S[θ] für die kurze und die lange Dauer.
    Rechts: kinetische Energie, Potential, L und H entlang der Bahn."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.5))
    ts, theta, omega = variation.pendulum_path(theta0_grad, t_lang)
    tk, theta_k, _ = variation.pendulum_path(theta0_grad, t_kurz)
    halb = diffeq.pendulum_exact_period(theta0_grad) / 2.0
    grad = np.degrees

    for vorzeichen in (-1.0, 1.0):
        a.plot(ts, grad(theta + vorzeichen * eps_bild * variation.mode(ts, 1)), color=ORANGE, linewidth=1.4, linestyle=STRICH, zorder=2,
               label="variierte Bahn θ ± ε·sin(πt/T)" if vorzeichen > 0 else None)
    a.plot(ts, grad(theta), color=BLAU, linewidth=2.4, zorder=3, label="Bahn aus der ODE")
    tm, minimal = variation.minimal_path(theta_k[0], theta_k[-1], t_kurz, n=16)
    a.scatter(tm[1:-1], grad(minimal[1:-1]), color=GRUEN, s=16, zorder=4, label=f"aus der Wirkung allein (T = {de(t_kurz, 'g')})")
    a.scatter([0.0, t_kurz, t_lang], grad(np.array([theta[0], theta_k[-1], theta[-1]])), color=VIOLETT, s=46, zorder=5, label="feste Endpunkte")
    a.axvline(halb, color=GRAU, linewidth=1.0, linestyle=":")
    a.text(halb + 0.06, -1.7 * theta0_grad, f"konjugierter Punkt\nt = {de(halb, '.2f')}", fontsize=8.0, color=GRAU, va="bottom")
    a.axhline(0.0, color=GRAU, linewidth=0.8)
    a.set_xlim(-0.15, t_lang + 0.15), a.set_ylim(-1.75 * theta0_grad, 1.95 * theta0_grad)
    _achse(a, "Bahn θ(t) zwischen zwei festen Endpunkten\nund zulässige Variationen", "Zeit t", "Winkel θ (Grad)")
    a.legend(fontsize=7.8, frameon=False, loc="upper right", ncol=1)

    eps = np.linspace(-0.5, 0.5, 81)
    for (zeiten, bahn, dauer), strich in (((tk, theta_k, t_kurz), "-"), ((ts, theta, t_lang), STRICH)):
        s0 = variation.action(zeiten, bahn)
        for n, farbe in ((1, BLAU), (2, ORANGE)):
            b.plot(eps, variation.action_curve(zeiten, bahn, n, eps) - s0, color=farbe, linewidth=2.0, linestyle=strich, zorder=3,
                   label=f"T = {de(dauer, 'g')}, Richtung sin({'' if n == 1 else n}πt/T)")
    b.axhline(0.0, color=GRAU, linewidth=0.8), b.axvline(0.0, color=GRAU, linewidth=0.8)
    b.scatter([0.0], [0.0], color=TINTE, s=30, zorder=5)
    b.set_ylim(-0.16, 0.62)
    _achse(b, f"Wirkung der variierten Bahn: bei T = {de(t_kurz, 'g')} ein Minimum,\nbei T = {de(t_lang, 'g')} ein Sattel (stationär, nicht minimal)", "Stärke ε der Variation (rad)", "S[θ + ε η] − S[θ]")
    b.legend(fontsize=7.8, frameon=False, loc="upper center", ncol=1)

    kin, pot, lagrange, hamilton = variation.path_energies(theta, omega)
    c.fill_between(ts, 0.0, lagrange, color=BLAU_HELL, linewidth=0, zorder=1)
    c.plot(ts, kin, color=ORANGE, linewidth=1.5, zorder=3, label="kinetische Energie ½ θ̇²")
    c.plot(ts, pot, color=VIOLETT, linewidth=1.5, zorder=3, label="Potential V = 1 − cos θ")
    c.plot(ts, lagrange, color=BLAU, linewidth=2.2, zorder=4, label=f"L = ½ θ̇² − V; Fläche = S = {de(variation.action(ts, theta), '.3f')}")
    c.plot(ts, hamilton, color=GRUEN, linewidth=2.2, zorder=4, label=f"H = p θ̇ − L = {de(hamilton[0], '.3f')} (erhalten)")
    c.axhline(0.0, color=GRAU, linewidth=0.8)
    c.set_xlim(0.0, t_lang), c.set_ylim(-1.25 * hamilton[0], 2.6 * hamilton[0])
    _achse(c, "Lagrange- und Hamilton-Funktion entlang der Bahn:\nL schwankt, H ist die erhaltene Energie", "Zeit t", "Energie")
    c.legend(fontsize=7.8, frameon=False, loc="upper right")
    _titel(fig, "Prinzip der kleinsten Wirkung: Die Bahn macht S[θ] = ∫ L(θ, θ̇) dt stationär; die Euler-Lagrange-Gleichung ist die ODE des Pendels")
    fig.subplots_adjust(left=0.055, right=0.99, bottom=0.12, top=0.80, wspace=0.25)
    plt.show()


# ----- Schritt 19: Extrema unter einer Nebenbedingung -----
def constraint_figure(halb=1.0, laenge=2.6, sigma=1.0, punkte=40):
    """Links: Kette fester Länge zwischen zwei Punkten als Kettenlinie, Parabel und Dreieck mit ihrer Energie.
    Mitte: Kurve fester Länge über einer Strecke als Kreisbogen, Parabel und Dreieck mit ihrer Fläche. Rechts: drei
    Dichten gleicher Varianz mit ihrer Entropie. Grüne Punkte: Extremum auf einem Streckenzug mit punkte Abschnitten."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.5))
    x = np.linspace(-halb, halb, 1601)
    parabel, dreieck = (variation.scaled_shape(x, halb, laenge, form) for form in ("Parabel", "Dreieck"))

    kette, _ = variation.catenary(x, halb, laenge)
    for name, y, farbe, strich in (("Dreieck", -dreieck, ORANGE, "-"), ("Parabel", -parabel, GRAU, STRICH), ("Kettenlinie", kette, BLAU, "-")):
        a.plot(x, y, color=farbe, linewidth=2.2, linestyle=strich, zorder=3, label=f"{name}: E = {de(variation.chain_energy(x, y), '.4f')}")
    xe, ye = variation.constrained_polygon(halb, laenge, "Energie", punkte)
    a.scatter(xe[1:-1], ye[1:-1], color=GRUEN, s=13, zorder=4, label="Minimum auf dem Streckenzug")
    a.scatter([-halb, halb], [0.0, 0.0], color=VIOLETT, s=46, zorder=5)
    a.set_xlim(-1.15 * halb, 1.15 * halb), a.set_ylim(1.12 * (-dreieck).min(), -0.62 * (-dreieck).min())
    _achse(a, f"Kette der Länge {de(laenge, 'g')}: kleinste Energie E = ∫ y ds\nbei fester Länge ∫ ds", "Ort x", "Höhe y")
    a.legend(fontsize=7.8, frameon=False, loc="upper center")

    bogen, _ = variation.circular_arc(x, halb, laenge)
    b.fill_between(x, 0.0, bogen, color=BLAU_HELL, linewidth=0, zorder=1)
    for name, y, farbe, strich in (("Dreieck", dreieck, ORANGE, "-"), ("Parabel", parabel, GRAU, STRICH), ("Kreisbogen", bogen, BLAU, "-")):
        b.plot(x, y, color=farbe, linewidth=2.2, linestyle=strich, zorder=3, label=f"{name}: A = {de(variation.enclosed_area(x, y), '.4f')}")
    xf, yf = variation.constrained_polygon(halb, laenge, "Fläche", punkte)
    b.scatter(xf[1:-1], yf[1:-1], color=GRUEN, s=13, zorder=4, label="Maximum auf dem Streckenzug")
    b.scatter([-halb, halb], [0.0, 0.0], color=VIOLETT, s=46, zorder=5)
    b.set_xlim(-1.15 * halb, 1.15 * halb), b.set_ylim(-0.08 * dreieck.max(), 1.68 * dreieck.max())
    _achse(b, f"Isoperimetrisches Problem: größte Fläche A = ∫ y dx\nunter einer Kurve der Länge {de(laenge, 'g')}", "Ort x", "Höhe y")
    b.legend(fontsize=7.8, frameon=False, loc="upper center")

    z = np.linspace(-4.2 * sigma, 4.2 * sigma, 1681)
    formeln = variation.entropy_formulas(sigma)
    for (name, p), farbe, strich in zip(variation.densities(z, sigma).items(), (BLAU, ORANGE, GRAU), ("-", "-", STRICH)):
        c.plot(z, p, color=farbe, linewidth=2.2, linestyle=strich, zorder=3, label=f"{name}: H = {de(formeln[name], '.4f')}")
    c.set_xlim(z[0], z[-1]), c.set_ylim(0.0, 1.12 * float(variation.densities(np.zeros(1), sigma)["Laplace"][0]))
    _achse(c, f"Größte Entropie H = −∫ p ln p dx bei ∫ p dx = 1\nund Varianz σ² = {de(sigma ** 2, 'g')}: die Gauß-Dichte", "Wert x", "Dichte p(x)")
    c.legend(fontsize=7.8, frameon=False, loc="upper right")
    _titel(fig, "Extremum unter einer Nebenbedingung: stationär ist J[y] + λ·K[y] mit dem Lagrange-Multiplikator λ, die Nebenbedingung K[y] = konstant legt λ fest")
    fig.subplots_adjust(left=0.055, right=0.99, bottom=0.12, top=0.80, wspace=0.25)
    plt.show()


# ----- Schritt 20: Dirichlet-Energie, Ritz-Verfahren, Gradientenfluss, natürliche Randbedingung -----
def energy_figure(kasten=(0.3, 0.6), weite=0.45, schritte=30):
    """Links: die Lösung u* von −u″ = f mit festen Enden und Ritz-Näherungen aus 1, 2 und 8 Sinus-Moden. Mitte: die
    Energie als Funktion der Koeffizienten c₁, c₂ mit dem Gradientenfluss und dem Gradientenabstieg mit Schrittweite
    weite. Rechts: Minimum der Energie mit festem und mit freiem rechten Ende."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.5))
    laenge = diffeq.ROD_L
    x = np.linspace(0.0, laenge, 1201)
    loesung = variation.poisson_fixed(x, kasten)

    a.axvspan(kasten[0] * laenge, kasten[1] * laenge, color=ORANGE_HELL, linewidth=0, zorder=0)
    a.text(0.5 * (kasten[0] + kasten[1]) * laenge, 0.03 * loesung.max(), "Quelle f = 1", fontsize=8.3, color=ORANGE_DUNKEL, ha="center", va="bottom")
    for n, farbe in zip((1, 2, 8), _blautoene(3)):
        _, _, koeff = variation.ritz(kasten, n)
        a.plot(x, koeff @ variation.sine_modes(n, x), color=farbe, linewidth=1.6, zorder=3, label=f"Ritz, N = {n}: E = {de(variation.ritz_energy(kasten, n), '.4f')}")
    a.plot(x, loesung, color=TINTE, linewidth=1.3, linestyle=STRICH, zorder=4, label=f"u*: E = {de(variation.minimal_energy(kasten), '.4f')}")
    a.scatter([0.0, laenge], [0.0, 0.0], color=VIOLETT, s=46, zorder=5)
    a.set_xlim(-0.04 * laenge, 1.04 * laenge), a.set_ylim(-0.05 * loesung.max(), 1.62 * loesung.max())
    _achse(a, "Ritz-Verfahren: Ansatz u = Σ cₙ eₙ, die Koeffizienten\nminimieren E[u] = ∫ (½ u′² − f u) dx", "Ort x", "u(x)")
    _stab_achse(a)
    a.legend(fontsize=7.8, frameon=False, loc="upper right")

    lam, _, ziel = variation.ritz(kasten, 2)
    c1, c2 = np.meshgrid(np.linspace(-0.12, 1.25 * ziel[0], 241), np.linspace(-1.1 * ziel[1], 3.1 * ziel[1], 241))
    energie = variation.mode_energy(c1, c2, kasten)
    e_min = variation.ritz_energy(kasten, 2)
    b.contourf(c1, c2, energie, levels=np.linspace(e_min, energie.max(), 15), cmap=LinearSegmentedColormap.from_list("energie", [BLAU_HELL, "white"]))
    b.contour(c1, c2, energie, levels=e_min + (energie.max() - e_min) * np.array([0.004, 0.02, 0.06, 0.14, 0.3, 0.55]), colors=GRAU, linewidths=0.6, alpha=0.7)
    fluss = variation.gradient_flow(kasten, np.linspace(0.0, 8.0, 801))
    b.plot(fluss[:, 0], fluss[:, 1], color=BLAU, linewidth=2.2, zorder=3, label="Gradientenfluss ċ = −∂E/∂c")
    abstieg = variation.gradient_descent(kasten, weite, schritte)
    b.plot(abstieg[:, 0], abstieg[:, 1], color=ORANGE, linewidth=1.1, marker="o", markersize=3.4, zorder=4,
           label=f"Abstieg mit τ = {de(weite, 'g')} (Grenze 2/λ₂ = {de(2.0 / lam[1], 'g')})")
    b.scatter([0.0], [0.0], color=TINTE, s=36, zorder=5, label="Start c = 0")
    b.scatter([ziel[0]], [ziel[1]], color=GRUEN, s=90, marker="*", zorder=6, label="Minimum c = b/λ")
    b.set_xlim(c1.min(), c1.max()), b.set_ylim(c2.min(), c2.max())
    _achse(b, "Energie über den Koeffizienten (c₁, c₂):\nAbstieg entlang −∂E/∂c ist die Wärmeleitung", "Koeffizient c₁ (Krümmung λ₁ = 1)", "Koeffizient c₂ (Krümmung λ₂ = 4)")
    b.grid(False)
    b.legend(fontsize=7.8, frameon=False, loc="upper left")

    xg, fest = variation.grid_minimum(kasten, 60)
    _, frei = variation.grid_minimum(kasten, 60, frei=True)
    c.axvspan(kasten[0] * laenge, kasten[1] * laenge, color=ORANGE_HELL, linewidth=0, zorder=0)
    c.plot(xg, fest, color=BLAU, linewidth=2.2, zorder=3, label=f"u(L) = 0 vorgegeben: E = {de(variation.dirichlet_energy(xg, fest, kasten), '.4f')}")
    c.plot(xg, frei, color=GRUEN, linewidth=2.2, zorder=3, label=f"rechtes Ende frei: E = {de(variation.dirichlet_energy(xg, frei, kasten), '.4f')}")
    c.plot([0.8 * laenge, laenge], [frei[-1]] * 2, color=TINTE, linewidth=1.1, linestyle=STRICH, zorder=4)
    c.text(0.985 * laenge, frei[-1] * 0.955, "u′(L) = 0", fontsize=8.3, color=TINTE, ha="right", va="top")
    c.scatter([0.0, laenge], [0.0, 0.0], color=VIOLETT, s=46, zorder=5)
    c.scatter([laenge], [frei[-1]], color=GRUEN, s=46, zorder=5, edgecolor="white", linewidth=0.8)
    c.set_xlim(-0.04 * laenge, 1.04 * laenge), c.set_ylim(-0.05 * frei.max(), 1.45 * frei.max())
    _achse(c, "Natürliche Randbedingung: Ohne Vorgabe am Ende\nliefert das Minimum selbst u′(L) = 0", "Ort x", "u(x)")
    _stab_achse(c)
    c.legend(fontsize=7.8, frameon=False, loc="upper left")
    _titel(fig, "Von der Energie zur PDE: Das Minimum von E[u] = ∫ (½ u′² − f u) dx löst −u″ = f, der Gradientenfluss ∂ₜu = −δE/δu ist die Wärmeleitungsgleichung")
    fig.subplots_adjust(left=0.055, right=0.99, bottom=0.12, top=0.80, wspace=0.25)
    plt.show()


# ----- Schritt 21: Burgers-Gleichung (Charakteristiken, Stoß, Spektrum) -----
def burgers_figure(nu=0.02, zeiten=(0.5, 1.0, 2.0), n=1024, linien=41):
    """Links: Charakteristiken x = x₀ + sin(x₀)·t in der Ebene aus Ort und Zeit; nach der Brechzeit enden sie im
    Stoß. Mitte: die Lösung mit Viskosität nu zu den Zeiten in zeiten und die mehrdeutige Kurve, die die
    Charakteristiken allein zur letzten Zeit geben. Rechts: Amplituden der Moden zu denselben Zeiten."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.5))
    x, _ = nonlinear.periodic_grid(n)
    t_ende = zeiten[-1]
    farbe_u = LinearSegmentedColormap.from_list("tempo", [ORANGE_DUNKEL, ORANGE, GRAU, BLAU, BLAU_DUNKEL])

    for x0 in np.linspace(0.0, 2.0 * np.pi, linien):
        tempo = np.sin(x0)
        treffer = (np.pi - x0) / tempo if abs(tempo) > 1e-9 else np.inf          # Zeit, zu der die Linie den Stoß bei x = π erreicht
        ende = min(t_ende, treffer) if treffer >= 1.0 else t_ende
        a.plot([x0, x0 + tempo * ende], [0.0, ende], color=farbe_u(0.5 * (tempo + 1.0)), linewidth=1.0, zorder=2)
    a.plot([np.pi, np.pi], [1.0, t_ende], color=TINTE, linewidth=2.6, zorder=4)
    a.axhline(1.0, color=GRAU, linewidth=1.0, linestyle=":")
    a.text(0.12, 1.04, "Brechzeit t* = 1", fontsize=8.3, color=TINTE, va="bottom", bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="none", alpha=0.85), zorder=6)
    a.text(np.pi + 0.12, 0.97 * t_ende, "Stoß", fontsize=8.6, color=TINTE, va="top")
    a.plot(x, np.zeros_like(x), color=ORANGE, linewidth=2.6, zorder=3, solid_capstyle="butt")
    a.set_xlim(0.0, 2.0 * np.pi), a.set_ylim(0.0, t_ende)
    a.set_xticks([0, np.pi, 2 * np.pi]), a.set_xticklabels(["0", "π", "2π"])
    _achse(a, "Charakteristiken x = x₀ + u₀(x₀)·t: Auf jeder Linie\nist u konstant; sie kreuzen sich ab t*", "Ort x", "Zeit t")

    u0 = np.sin(x)
    felder = nonlinear.burgers_solve(u0, nu, zeiten)
    starts = np.linspace(0.0, 2.0 * np.pi, 801)
    b.plot(starts + np.sin(starts) * t_ende, np.sin(starts), color=GRAU, linewidth=1.2, linestyle=STRICH, zorder=2,
           label=f"ν = 0, t = {de(t_ende, 'g')}: nur Charakteristiken, mehrdeutig")
    b.plot(x, u0, color=ORANGE, linewidth=2.2, zorder=3, label="Anfangsbedingung u₀ = sin x")
    for t, feld, farbe in zip(zeiten, felder, _blautoene(len(zeiten))):
        b.plot(x, feld, color=farbe, linewidth=2.0, zorder=4, label=f"t = {de(t, 'g')}")
    b.axhline(0.0, color=GRAU, linewidth=0.8)
    b.set_xlim(0.0, 2.0 * np.pi), b.set_ylim(-1.15, 1.95)
    b.set_xticks([0, np.pi, 2 * np.pi]), b.set_xticklabels(["0", "π", "2π"])
    _achse(b, f"Lösung mit ν = {de(nu, 'g')}: Die Flanke wird steiler,\nab t* steht bei x = π ein Stoß", "Ort x", "u(x, t)")
    b.legend(fontsize=7.8, frameon=False, loc="upper right")

    k = np.arange(1, n // 2 + 1)
    c.loglog(k[:200], 0.6 / k[:200], color=TINTE, linewidth=1.1, linestyle=STRICH, zorder=2, label="∝ 1/k (Sprung)")
    c.scatter([1], [1.0], color=ORANGE, s=42, zorder=5, label="t = 0: nur k = 1")
    for t, feld, farbe in zip(zeiten, felder, _blautoene(len(zeiten))):
        c.loglog(k, nonlinear.amplitudes(feld), color=farbe, linewidth=1.8, marker="o", markersize=2.6, zorder=4, label=f"t = {de(t, 'g')}")
    c.set_xlim(0.8, 200), c.set_ylim(1e-9, 4.0)
    _achse(c, "Amplituden der Moden: u·∂ₓu koppelt k₁ und k₂\nzu k₁ + k₂, die Energie wandert zu großen k", "Wellenzahl k", "Amplitude der Mode")
    c.legend(fontsize=7.8, frameon=False, loc="lower left")
    _titel(fig, "Burgers-Gleichung ∂ₜu + u ∂ₓu = ν ∂ₓ²u: Jeder Wert u wandert mit der Geschwindigkeit u; schnelle Teile holen langsame ein, es entsteht ein Stoß")
    fig.subplots_adjust(left=0.055, right=0.99, bottom=0.12, top=0.80, wspace=0.25)
    plt.show()


# ----- Schritt 22: Navier-Stokes in zwei Dimensionen -----
def navier_stokes_figure(nu=1e-3, nu_zaeh=2e-2, t_ende=8.0, n=128):
    """Links: Wirbelstärke der zwei Scherschichten am Start. Mitte: Wirbelstärke zur Zeit t_ende bei Viskosität nu,
    mit Stromlinien. Rechts: Energiespektrum am Start und am Ende für nu und für die größere Viskosität nu_zaeh."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.5), gridspec_kw={"width_ratios": (1.0, 1.0, 1.15)})
    start = nonlinear.shear_layers(n)
    ende, ende_zaeh = nonlinear.shear_run(nu, (t_ende,), n)[0], nonlinear.shear_run(nu_zaeh, (t_ende,), n)[0]
    wirbel = LinearSegmentedColormap.from_list("wirbel", [BLAU_DUNKEL, BLAU, "white", ORANGE, ORANGE_DUNKEL])
    grenze = float(np.abs(start).max())
    rand = (0.0, 2.0 * np.pi, 0.0, 2.0 * np.pi)
    achse = np.linspace(0.0, 2.0 * np.pi, n, endpoint=False)

    for ax, feld, titel in ((a, start, "Anfangsbedingung: zwei Scherschichten mit\nentgegengesetzter Wirbelstärke ω"),
                            (b, ende, f"t = {de(t_ende, 'g')}, Re = {de(nonlinear.reynolds(nu), '.0f')}: Die Schichten\nrollen sich zu Wirbeln auf")):
        bild = ax.imshow(feld.T, origin="lower", extent=rand, cmap=wirbel, vmin=-grenze, vmax=grenze, interpolation="bilinear", zorder=1)
        _achse(ax, titel, "Ort x", "Ort y")
        ax.grid(False)
        ax.set_xticks([0, np.pi, 2 * np.pi]), ax.set_xticklabels(["0", "π", "2π"])
        ax.set_yticks([0, np.pi, 2 * np.pi]), ax.set_yticklabels(["0", "π", "2π"])
    _, _, psi = nonlinear.velocity(ende)
    b.contour(achse, achse, psi.T, levels=9, colors=GRAU, linewidths=0.6, alpha=0.75, zorder=2)
    a.annotate("", xy=(4.2, 3.0), xytext=(2.1, 3.0), arrowprops=dict(arrowstyle="-|>", color=TINTE, linewidth=1.3))
    a.annotate("", xy=(2.1, 0.45), xytext=(4.2, 0.45), arrowprops=dict(arrowstyle="-|>", color=TINTE, linewidth=1.3))
    a.annotate("", xy=(2.1, 5.85), xytext=(4.2, 5.85), arrowprops=dict(arrowstyle="-|>", color=TINTE, linewidth=1.3))
    a.text(np.pi, 3.22, "Strömung v", fontsize=8.3, color=TINTE, ha="center", va="bottom")

    k, e_start = nonlinear.energy_spectrum(start)
    besetzt = e_start > 1e-9 * e_start.max()             # am Start tragen nur einzelne Wellenzahlen Energie
    c.loglog(k[besetzt], e_start[besetzt], color=ORANGE, linestyle="", marker="o", markersize=4.2, zorder=5, label="Start")
    c.loglog(k, nonlinear.energy_spectrum(ende)[1], color=BLAU, linewidth=2.2, zorder=4, label=f"t = {de(t_ende, 'g')}, Re = {de(nonlinear.reynolds(nu), '.0f')}")
    c.loglog(k, nonlinear.energy_spectrum(ende_zaeh)[1], color=GRAU, linewidth=1.8, linestyle=STRICH, zorder=3, label=f"t = {de(t_ende, 'g')}, Re = {de(nonlinear.reynolds(nu_zaeh), '.0f')}")
    c.loglog(k[2:30], 0.6 * k[2:30] ** -3.0, color=TINTE, linewidth=1.1, linestyle=":", zorder=2, label="∝ k⁻³")
    c.set_xlim(0.9, k[-1]), c.set_ylim(1e-13, 3.0)
    _achse(c, "Energiespektrum E(k): Bei großem Re entstehen\nkleine Skalen, bei kleinem Re glättet die Reibung", "Wellenzahl k", "Energie E(k)")
    c.legend(fontsize=7.8, frameon=False, loc="lower left")
    _titel(fig, "Navier-Stokes in zwei Dimensionen: ∂ₜω + v·∇ω = ν Δω. Der Term v·∇ω ist nichtlinear, weil v selbst aus ω folgt (Δψ = −ω)")
    fig.subplots_adjust(left=0.045, right=0.99, bottom=0.12, top=0.80, wspace=0.36)
    platz = b.get_position()                             # Farbleiste rechts neben dem mittleren Bild, gleich hoch
    leiste = fig.colorbar(bild, cax=fig.add_axes([platz.x1 + 0.008, platz.y0, 0.009, platz.height]))
    leiste.ax.set_title("ω", fontsize=9, color=TINTE), leiste.ax.tick_params(labelsize=8)
    plt.show()


# ----- Schritt 23: Deep Ritz und PINN -----
def network_figure(kasten=(0.3, 0.6), breite=16, schritte=3000):
    """Links: das Netz während des Trainings mit der Energie als Loss (Deep Ritz) und die exakte Lösung. Mitte:
    relativer Fehler während des Trainings für Deep Ritz und PINN, dazu der Fehler des Ritz-Verfahrens mit 4 und 8
    Sinus-Moden. Rechts: −u″ der beiden trainierten Netze gegen die Quelle f."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.5))
    laenge = diffeq.ROD_L
    x = np.linspace(0.0, laenge, 1201)
    exakt = variation.poisson_fixed(x, kasten)
    ritz, ritz_verlauf, zwischen = learned.train(kasten, "Deep Ritz", breite, schritte)
    pinn, pinn_verlauf, _ = learned.train(kasten, "PINN", breite, schritte)

    a.axvspan(kasten[0] * laenge, kasten[1] * laenge, color=LEER, linewidth=0, zorder=0)
    a.text(0.5 * (kasten[0] + kasten[1]) * laenge, -0.36 * exakt.max(), "Quelle f = 1", fontsize=8.3, color=GRAU, ha="center", va="bottom")
    stufen = sorted(zwischen)
    for schritt, farbe in zip(stufen, [GRAU] + _blautoene(len(stufen))[:-1]):
        a.plot(x, learned.network(zwischen[schritt], x)[0], color=farbe, linewidth=1.5, zorder=3, label="Start (zufällige Gewichte)" if schritt == 0 else f"nach {schritt} Schritten")
    a.plot(x, learned.network(ritz, x)[0], color=BLAU_DUNKEL, linewidth=2.2, zorder=4, label=f"nach {schritte} Schritten")
    a.plot(x, exakt, color=ORANGE, linewidth=1.3, linestyle=STRICH, zorder=5, label="exakte Lösung u*")
    a.scatter([0.0, laenge], [0.0, 0.0], color=VIOLETT, s=46, zorder=6)
    a.set_xlim(-0.04 * laenge, 1.04 * laenge), a.set_ylim(-0.42 * exakt.max(), 2.45 * exakt.max())
    _achse(a, "Deep Ritz: Das Netz u = x(L − x)·N(x) ist der Ansatz,\nder Loss ist die Energie E[u]", "Ort x", "u(x)")
    _stab_achse(a)
    a.legend(fontsize=7.8, frameon=False, loc="upper right")

    b.semilogy(ritz_verlauf[:, 0], ritz_verlauf[:, 2], color=BLAU, linewidth=2.0, zorder=4, label="Deep Ritz: Loss = Energie ∫ (½ u′² − f u) dx")
    b.semilogy(pinn_verlauf[:, 0], pinn_verlauf[:, 2], color=ORANGE, linewidth=2.0, zorder=3, label="PINN: Loss = Mittel von (u″ + f)²")
    for n in (4, 8):
        fehler = learned.ritz_error(kasten, n)
        b.axhline(fehler, color=GRAU, linewidth=1.0, linestyle=":")
        b.text(0.99 * schritte, fehler * 1.12, f"Ritz mit {n} Sinus-Moden", fontsize=8.0, color=GRAU, ha="right", va="bottom")
    b.set_xlim(0, schritte), b.set_ylim(5e-4, 8.0)
    _achse(b, f"Training mit Adam ({3 * breite + 1} Parameter): relativer\nFehler ‖u − u*‖ / ‖u*‖ gegen die exakte Lösung", "Schritt", "relativer Fehler")
    b.legend(fontsize=7.8, frameon=False, loc="upper right")

    c.plot(x, variation.source(x, kasten), color=TINTE, linewidth=1.3, linestyle=STRICH, zorder=5, label="Quelle f")
    c.plot(x, -learned.network(ritz, x)[2], color=BLAU, linewidth=2.0, zorder=4, label="−u″ nach Deep Ritz")
    c.plot(x, -learned.network(pinn, x)[2], color=ORANGE, linewidth=2.0, zorder=3, label="−u″ nach PINN")
    c.axhline(0.0, color=GRAU, linewidth=0.8)
    c.set_xlim(0.0, laenge), c.set_ylim(-0.75, 2.1)
    _achse(c, "Die Gleichung −u″ = f an den trainierten Netzen:\nEin glattes Netz rundet den Sprung von f ab", "Ort x", "−u″(x) und f(x)")
    _stab_achse(c)
    c.legend(fontsize=7.8, frameon=False, loc="upper right")
    _titel(fig, "Deep Ritz und PINN: Ein neuronales Netz ist die Ansatzfunktion, die Variationsaufgabe oder die PDE selbst ist der Loss; Daten braucht es nicht")
    fig.subplots_adjust(left=0.055, right=0.99, bottom=0.12, top=0.80, wspace=0.25)
    plt.show()


# ----- Schritt 24: der Lösungsoperator der Burgers-Gleichung, gelernt -----
def operator_figure(nu=0.05, dauer=0.5, lagen=8, moden=4, staerke=0.5, beispiel=0, grob=4):
    """Links: eine Testkurve, die Lösung zur Zeit T und die Vorhersagen des linearen Multiplikators und der lagen
    Fourier-Layer. Mitte: die gelernten Gewichte eines Layers gegen die Formel erster Ordnung. Rechts: Fehler der
    vier Modelle auf dem Trainingsgitter, auf dem feinen Gitter und bei doppelter Amplitude."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.5))
    daten = learned.operator_data(nu, dauer, lagen, moden, staerke)["Test"]
    modelle, schritt = learned.operator_models(nu, dauer, lagen, moden, staerke, grob)
    namen = list(modelle)
    start, ziel = daten[beispiel:beispiel + 1, 0, ::grob], daten[beispiel, -1]
    n_fein, n_grob = daten.shape[2], daten.shape[2] // grob
    x_fein, x_grob = 2.0 * np.pi * np.arange(n_fein) / n_fein, 2.0 * np.pi * np.arange(n_grob) / n_grob

    a.plot(x_fein, daten[beispiel, 0], color=ORANGE, linewidth=2.0, zorder=2, label="Eingabe: Anfangskurve u₀")
    a.plot(x_fein, ziel, color=TINTE, linewidth=1.4, linestyle=STRICH, zorder=5, label=f"Lösung u(T), T = {de(dauer, 'g')}")
    a.plot(x_grob, modelle[namen[0]](start)[0], color=GRAU, linewidth=1.6, zorder=3, label="linearer Multiplikator")
    a.plot(x_grob, modelle[namen[2]](start)[0], color=BLAU, linewidth=2.2, zorder=4, label=namen[2])
    a.axhline(0.0, color=GRAU, linewidth=0.8)
    hoch = float(np.abs(daten[beispiel, 0]).max())
    a.set_xlim(0.0, 2.0 * np.pi), a.set_ylim(-1.25 * hoch, 2.3 * hoch)
    a.set_xticks([0, np.pi, 2 * np.pi]), a.set_xticklabels(["0", "π", "2π"])
    _achse(a, "Der Operator G bildet eine Funktion auf eine\nFunktion ab: u₀ ↦ u(·, T). Eine Testkurve", "Ort x", "u")
    a.legend(fontsize=7.8, frameon=False, loc="upper right")

    k = np.arange(1, 15)
    fein = np.linspace(0.0, 14.5, 200)
    r1, r2 = learned.multiplier_theory(fein, nu, dauer / lagen)
    b.plot(fein, r1, color=BLAU, linewidth=1.3, zorder=2, label="e^(−νk²τ): Wärmeleitung über τ")
    b.plot(fein, r2, color=ORANGE, linewidth=1.3, zorder=2, label="−(kτ/2)·e^(−νk²τ): Transport −τ ∂ₓ(u²/2)")
    b.scatter(k, schritt[1:15, 0].real, color=BLAU, s=26, zorder=4, label="gelernt: Realteil von R₁(k), Kanal u")
    b.scatter(k, schritt[1:15, 1].imag, color=ORANGE, s=26, zorder=4, label="gelernt: Imaginärteil von R₂(k), Kanal u²")
    b.axhline(0.0, color=GRAU, linewidth=0.8)
    b.set_xlim(0.0, 14.5), b.set_ylim(-0.62, 1.95)
    _achse(b, f"Gewichte eines Fourier-Layers für τ = T/{lagen}:\nEr hat einen Zeitschritt der Gleichung gelernt", "Wellenzahl k", "Gewicht")
    b.legend(fontsize=7.8, frameon=False, loc="upper right")

    fehler = learned.operator_errors(nu, dauer, lagen, moden, staerke, grob)
    breite = 0.26
    pruefungen = ((f"Test, {n_grob} Punkte (wie im Training)", BLAU), (f"Test, {n_fein} Punkte", GRUEN), ("Test, doppelte Amplitude", ORANGE))
    for j, (name, farbe) in enumerate(pruefungen):
        werte = [100.0 * fehler[modell][j] for modell in namen]
        c.bar(np.arange(len(namen)) + (j - 1) * breite, werte, width=0.92 * breite, color=farbe, zorder=3, label=name)
        for i, wert in enumerate(werte):
            c.text(i + (j - 1) * breite, wert * 1.08, de(wert, ".0f" if wert >= 10 else ".1f"), ha="center", va="bottom", fontsize=7.6, color=TINTE)
    c.set_yscale("log"), c.set_ylim(0.8, 900.0)
    c.set_xticks(np.arange(len(namen)))
    c.set_xticklabels(["linearer\nMultiplikator", "1 Fourier-\nLayer", f"{lagen} Fourier-\nLayer", "Faltung auf\ndem Gitter"], fontsize=8.3)
    _achse(c, "Mittlerer relativer Fehler (%): gleiche Gewichte auf\nfeinerem Gitter und außerhalb des Trainingsbereichs", "", "Fehler (%)")
    c.grid(axis="x", visible=False)
    c.legend(fontsize=7.8, frameon=False, loc="upper left")
    _titel(fig, "Gelernter Operator: Aus Paaren (u₀, u(T)) wird die Abbildung zwischen Funktionen gelernt; die Gewichte gehören zu Wellenzahlen, nicht zu Gitterpunkten")
    fig.subplots_adjust(left=0.055, right=0.99, bottom=0.12, top=0.80, wspace=0.25)
    plt.show()
