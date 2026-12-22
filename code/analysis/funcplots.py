"""Notebook analysis: Abbildungen zu den Schritten 7 bis 11 (Funktionen als Vektoren mit Skalarprodukt, Koordinaten und
Teilsummen; der Operator d²/dx² als Matrix mit Spektrum; die Relation [Q, P] = i auf endlich vielen Niveaus und als
Weyl-Relation; Variationsrechnung an Brachistochrone und Wirkung des Pendels).

Farben und Hilfen kommen aus diffplots.py.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MaxNLocator

import diffeq
import hilbert
import variation
from brackets import de                              # aus dem Ordner des Notebooks quotients
from diffplots import (BLAU, BLAU_DUNKEL, BLAU_HELL, GRAU, GRUEN, GRUEN_HELL, HELL, LEER, ORANGE, ORANGE_DUNKEL,
                       ORANGE_HELL, STRICH, TINTE, VIOLETT, VIOLETT_DUNKEL, _achse, _blautoene, _kasten, _stab_achse, _titel)

# ----- Schritt 7: Funktionen als Vektoren -----
TIEF = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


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


# ----- Schritt 8: Operatoren und ihr Spektrum -----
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


# ----- Schritt 9: [Q, P] = i, Weyl-Relation, Clock und Shift -----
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


# ----- Schritt 10: Brachistochrone (Funktional, Variation, Funktionalableitung) -----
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


# ----- Schritt 11: Prinzip der kleinsten Wirkung am Pendel -----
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
