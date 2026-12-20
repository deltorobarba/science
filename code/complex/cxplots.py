"""Notebook complex: Abbildungen (Gitterbilder und Phasenfarben komplexer Funktionen; Differenzenquotienten und kleine
Kreise unter holomorphen und nicht holomorphen Abbildungen; harmonische Funktionen und das Dirichlet-Problem am Kreis;
Wegintegrale, Umlaufzahlen und Cauchy-Integralformel; Taylor- und Laurent-Reihen; Residuen an reellen Integralen;
Potentialströmung um Zylinder und Joukowski-Profil).

Farben und Hilfen kommen aus diffplots.py im Notebook differential. Phasenfarben: Der Farbton zeigt das Argument
arg f, die Helligkeitsstufen den Betrag |f| (eine Stufe je Verdopplung). Um eine Nullstelle laufen die Farben in der
Reihenfolge Rot, Gelb, Grün, Blau gegen den Uhrzeigersinn, um einen Pol umgekehrt.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, hsv_to_rgb

import conformal
import contour
import holomorphic
from brackets import de                              # aus dem Ordner des Notebooks lie
from diffplots import (BLAU, BLAU_DUNKEL, BLAU_HELL, GRAU, GRUEN, GRUEN_DUNKEL, HELL, ORANGE, ORANGE_DUNKEL, ORANGE_HELL,
                       STRICH, TINTE, VIOLETT, _achse, _blautoene, _kasten, _pfeil, _titel)

TEMPO = LinearSegmentedColormap.from_list("tempo", ["#ffffff", BLAU_HELL, "#8fb8ea"])     # Geschwindigkeit der Strömung
FLAECHE = LinearSegmentedColormap.from_list("flaeche", ["#ffffff", BLAU_HELL, BLAU, BLAU_DUNKEL])


def _ebene(ax, titel, grenzen=None):
    """Achse für die komplexe Ebene: gleicher Maßstab, Re z nach rechts, Im z nach oben."""
    _achse(ax, titel, "Re z", "Im z")
    ax.set_aspect("equal")
    if grenzen is not None:
        ax.set_xlim(grenzen[0], grenzen[1]), ax.set_ylim(grenzen[2], grenzen[3])


def _phasenbild(ax, f, grenzen, punkte=600, blass=0.0):
    """Phasenfarben von f auf dem Rechteck grenzen = (x0, x1, y0, y1); blass zwischen 0 und 1 hellt das Bild auf."""
    x = np.linspace(grenzen[0], grenzen[1], punkte)
    y = np.linspace(grenzen[2], grenzen[3], int(punkte * (grenzen[3] - grenzen[2]) / (grenzen[1] - grenzen[0])))
    z = x[None, :] + 1j * y[:, None]
    with np.errstate(all="ignore"):
        w = f(z)
        ton = (np.angle(w) / (2 * np.pi)) % 1.0
        stufe = np.log2(np.abs(w)) % 1.0
    hell = np.nan_to_num(0.80 + 0.20 * stufe, nan=1.0)
    bild = hsv_to_rgb(np.dstack([ton, np.full_like(ton, 0.62), hell]))
    bild = (1 - blass) * bild + blass
    ax.imshow(bild, extent=grenzen, origin="lower", interpolation="bilinear", zorder=0)


def _stellen(ax, nullstellen=(), pole=(), beschriftung=True):
    """Nullstellen als weiße Kreise, Pole als schwarze Kreuze, mit der Vielfachheit."""
    for stellen, art in ((nullstellen, "null"), (pole, "pol")):
        zahl = {}
        for a in map(complex, stellen):
            zahl[a] = zahl.get(a, 0) + 1
        for a, k in zahl.items():
            if art == "null":
                ax.scatter([a.real], [a.imag], s=70, facecolor="white", edgecolor=TINTE, linewidth=1.4, zorder=6)
            else:
                ax.scatter([a.real], [a.imag], s=70, marker="X", color=TINTE, edgecolor="white", linewidth=0.8, zorder=6)
            if beschriftung:
                text = ("Nullstelle" if art == "null" else "Pol") + ("" if k == 1 else f", Ordnung {k}")
                ax.annotate(text, (a.real, a.imag), xytext=(8, 7), textcoords="offset points", fontsize=8.0, color=TINTE,
                            zorder=7, bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="none", alpha=0.85))


# ----- Schritt 1: Funktionen als Abbildungen der Ebene -----
def maps_figure(nullstellen=(1, 1, -1), pole=(1j, -1j), punkt=1.2 * np.exp(1j * np.pi / 6)):
    """Links: Bild eines Gitters unter z². Mitte: Bild eines Gitters unter e^z. Rechts: Phasenfarben der rationalen
    Funktion mit den gegebenen Null- und Polstellen."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.7))
    t = np.linspace(0.0, 1.25, 400)
    for k, wert in enumerate(np.linspace(0.25, 1.25, 5)):
        a.plot(wert + 0 * t, t, color=GRAU, linewidth=0.8, linestyle=STRICH, alpha=0.6, zorder=1)
        a.plot(t, wert + 0 * t, color=GRAU, linewidth=0.8, linestyle=STRICH, alpha=0.6, zorder=1)
        bild_x, bild_y = (wert + 1j * t) ** 2, (t + 1j * wert) ** 2
        a.plot(bild_x.real, bild_x.imag, color=BLAU, linewidth=1.6, zorder=3, label="Bild von x = const" if k == 0 else None)
        a.plot(bild_y.real, bild_y.imag, color=ORANGE, linewidth=1.6, zorder=3, label="Bild von y = const" if k == 0 else None)
    a.plot([], [], color=GRAU, linewidth=0.8, linestyle=STRICH, alpha=0.6, label="Gitter vor der Abbildung")
    w = punkt ** 2
    a.scatter([punkt.real, w.real], [punkt.imag, w.imag], color=GRUEN_DUNKEL, s=28, zorder=6)
    _pfeil(a, (punkt.real, punkt.imag), (w.real, w.imag), GRUEN, breite=1.5, kopf=11, connectionstyle="arc3,rad=0.25")
    a.annotate("z", (punkt.real, punkt.imag), xytext=(6, -12), textcoords="offset points", color=GRUEN_DUNKEL, fontsize=9)
    a.annotate("z²", (w.real, w.imag), xytext=(6, 4), textcoords="offset points", color=GRUEN_DUNKEL, fontsize=9)
    _ebene(a, "z ↦ z²: Gitterlinien werden Parabeln,\ndie rechten Winkel bleiben", (-1.65, 1.65, -0.1, 3.2))
    a.legend(fontsize=7.8, frameon=False, loc="upper left")
    a.grid(False)

    s = np.linspace(-1.0, 1.0, 300)
    winkel = np.arange(12) * np.pi / 6
    for k, y in enumerate(winkel):
        bild = np.exp(s + 1j * y)
        b.plot(bild.real, bild.imag, color=BLAU, linewidth=1.4, zorder=3, label="Bild von y = const (Strahl)" if k == 0 else None)
    phi = np.linspace(0, 2 * np.pi, 400)
    for k, (x, farbe) in enumerate(zip(np.linspace(-1.0, 1.0, 5), [ORANGE_HELL, "#f9b48f", ORANGE, ORANGE_DUNKEL, "#8a2c07"])):
        b.plot(np.exp(x) * np.cos(phi), np.exp(x) * np.sin(phi), color=farbe, linewidth=1.5, zorder=4,
               label=f"Bild von x = {de(x, 'g')}: Kreis mit Radius e^x" if k in (0, 4) else None)
    b.scatter([0], [0], color=TINTE, s=14, zorder=6)
    _kasten(b, 0.99, 0.02, "Der Streifen 0 ≤ y < 2π deckt die\nEbene ohne 0 ab; z und z + 2πi\nhaben dasselbe Bild", transform=b.transAxes, ha="right", va="bottom")
    _ebene(b, "z ↦ e^z = e^x·e^(iy): Polarkoordinaten,\nWaagrechte werden Strahlen, Senkrechte Kreise", (-4.2, 4.2, -3.2, 3.2))
    b.legend(fontsize=7.6, loc="upper left", framealpha=0.95, edgecolor=HELL)
    b.grid(False)

    f = lambda z: holomorphic.rational(z, nullstellen, pole)
    grenzen = (-2.2, 2.2, -2.0, 2.0)
    _phasenbild(c, f, grenzen)
    _stellen(c, nullstellen, pole)
    _ebene(c, f"Phasenfarben von f = {holomorphic.rational_name(nullstellen, pole)}:\nFarbe = arg f, Stufen = |f|", grenzen)
    c.grid(False)
    _titel(fig, "Komplexe Funktionen sind Abbildungen der Ebene: z = x + iy ↦ f(z) = u + iv")
    fig.subplots_adjust(left=0.045, right=0.99, bottom=0.11, top=0.82, wspace=0.22)
    plt.show()


# ----- Schritt 2: Komplexe Ableitung -----
def derivative_figure(punkt=0.8 + 0.6j, verzerrung=0.4, radius=0.07):
    """Links: Differenzenquotienten von z² und z̄ aus allen Richtungen. Mitte und rechts: Bilder kleiner Kreise mit
    Achsenkreuz unter z² (holomorph) und unter z² + verzerrung·z̄ (nicht holomorph)."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.7))
    ableitung = 2 * punkt
    for betrag, farbe in zip((0.6, 0.3, 0.1), _blautoene(3)):
        q = holomorphic.difference_quotients(lambda z: z ** 2, punkt, betrag)
        a.plot(np.append(q.real, q.real[0]), np.append(q.imag, q.imag[0]), color=farbe, linewidth=1.8, zorder=3,
               label=f"z², |h| = {de(betrag, 'g')}: Kreis mit Radius |h|")
    q = holomorphic.difference_quotients(np.conj, punkt, 0.1)
    a.plot(np.append(q.real, q.real[0]), np.append(q.imag, q.imag[0]), color=ORANGE, linewidth=2.0, zorder=3,
           label="z̄, jedes |h|: Einheitskreis, Winkel −2θ")
    a.scatter([ableitung.real], [ableitung.imag], color=GRUEN_DUNKEL, s=40, zorder=6)
    a.annotate(f"f′(z₀) = 2z₀ = {holomorphic.cde(ableitung, 'g')}", (ableitung.real, ableitung.imag), xytext=(-20, -62),
               textcoords="offset points", fontsize=8.3, color=GRUEN_DUNKEL, arrowprops=dict(arrowstyle="-", color=GRUEN, lw=0.8))
    a.scatter([0], [0], color=TINTE, s=12, zorder=6)
    _ebene(a, f"Differenzenquotient (f(z₀ + h) − f(z₀))/h bei z₀ = {holomorphic.cde(punkt, 'g')}\naus allen Richtungen h = |h|·e^(iθ)",
           (-1.35, 2.75, -1.35, 2.45))
    a.legend(fontsize=7.6, frameon=False, loc="upper left")

    t = np.linspace(0, 2 * np.pi, 120)
    mitten = [punkt + 0.25 * (j + 1j * k) for j in range(-2, 3) for k in range(-2, 3)]
    for ax, f, farbe, hell, name in ((b, lambda z: z ** 2, BLAU, BLAU_HELL, "z²"),
                                     (c, lambda z: z ** 2 + verzerrung * np.conj(z), ORANGE, ORANGE_HELL, f"z² + {de(verzerrung, 'g')}·z̄")):
        for m in mitten:
            kreis = f(m + radius * np.exp(1j * t))
            ax.fill(kreis.real, kreis.imag, color=hell, zorder=2)
            ax.plot(kreis.real, kreis.imag, color=farbe, linewidth=1.0, zorder=3)
            for richtung in (1, 1j):
                strich = f(m + radius * richtung * np.array([-1, 1]))
                ax.plot(strich.real, strich.imag, color=TINTE if abs(m - punkt) > 1e-9 else GRUEN_DUNKEL, linewidth=0.9, zorder=4)
        bild = f(punkt + radius * np.exp(1j * t))
        ax.fill(bild.real, bild.imag, color=GRUEN, alpha=0.35, zorder=4)
        ax.plot(bild.real, bild.imag, color=GRUEN_DUNKEL, linewidth=2.0, zorder=5)
        winkel = holomorphic.grid_angle(f, punkt)
        _kasten(ax, 0.03, 0.04, f"Bild des Kreises um z₀ = {holomorphic.cde(punkt, 'g')} (grün):\nAchsenkreuz unter "
                f"{holomorphic.grad(winkel)}", transform=ax.transAxes)
        ax.set_xlim(-1.7, 1.9) if ax is b else ax.set_xlim(-1.6, 2.45)
        ax.set_ylim(-0.25, 3.35) if ax is b else ax.set_ylim(-0.55, 3.2)
        ax.set_aspect("equal")
    _achse(b, "Holomorph (z²): Kleine Kreise bleiben Kreise,\nWinkel bleiben (Drehstreckung mit f′)", "Re f", "Im f")
    _achse(c, f"Nicht holomorph ({'z² + ' + de(verzerrung, 'g') + '·z̄'}): Kreise werden\nEllipsen, Winkel ändern sich", "Re f", "Im f")
    _titel(fig, "Komplexe Ableitung: Der Grenzwert hängt nicht von der Richtung ab ⇔ Cauchy-Riemann ⇔ im Kleinen eine Drehstreckung")
    fig.subplots_adjust(left=0.045, right=0.99, bottom=0.11, top=0.82, wspace=0.25)
    plt.show()


# ----- Schritt 3: Harmonische Funktionen -----
def harmonic_figure(bogen=(0, 90), moden=50, mitte=0.3 + 0.2j, radien=(0.2, 0.4, 0.6)):
    """Links: Niveaulinien von Re z² und Im z². Mitte: Lösung des Dirichlet-Problems auf der Kreisscheibe mit Randwert 1
    auf dem Bogen. Rechts: ihre Werte auf Kreisen um mitte, verglichen mit dem Wert in der Mitte."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.7))
    s = np.linspace(-1.5, 1.5, 400)
    x, y = np.meshgrid(s, s)
    stufen = np.linspace(-2, 2, 13)
    a.contour(x, y, x ** 2 - y ** 2, levels=stufen, colors=BLAU, linewidths=1.2, negative_linestyles="solid")
    a.contour(x, y, 2 * x * y, levels=stufen, colors=ORANGE, linewidths=1.2, negative_linestyles="solid")
    a.plot([], [], color=BLAU, label="u = Re z² = x² − y² = const")
    a.plot([], [], color=ORANGE, label="v = Im z² = 2xy = const")
    a.legend(fontsize=7.8, loc="upper left", framealpha=0.92, edgecolor=HELL)
    _ebene(a, "Real- und Imaginärteil von z² sind harmonisch;\nihre Niveaulinien schneiden sich rechtwinklig", (-1.5, 1.5, -1.5, 1.5))

    r = np.linspace(0, 1, 160)
    phi = np.linspace(0, 2 * np.pi, 361)
    z = r[:, None] * np.exp(1j * phi[None, :])
    u = holomorphic.arc_solution(z * 0.9999, bogen)
    flaeche = b.contourf(z.real, z.imag, u, levels=np.linspace(0, 1, 21), cmap=FLAECHE, zorder=1)
    b.contour(z.real, z.imag, u, levels=np.linspace(0.1, 0.9, 9), colors="white", linewidths=0.7, zorder=2)
    a0, a1 = np.radians(bogen)
    rand = np.linspace(a1, a0 + 2 * np.pi, 300)
    b.plot(np.cos(rand), np.sin(rand), color=VIOLETT, linewidth=3.0, zorder=4, label="Randwert 0")
    bg = np.linspace(a0, a1, 100)
    b.plot(np.cos(bg), np.sin(bg), color=ORANGE, linewidth=4.0, zorder=5, label="Randwert 1")
    for rho, farbe in zip(radien, _blautoene(len(radien))):
        b.plot(mitte.real + rho * np.cos(phi), mitte.imag + rho * np.sin(phi), color=GRUEN_DUNKEL, linewidth=1.0, linestyle=STRICH, zorder=6)
    b.scatter([mitte.real], [mitte.imag], color=GRUEN_DUNKEL, s=22, zorder=7)
    b.annotate("p", (mitte.real, mitte.imag), xytext=(4, 4), textcoords="offset points", color=GRUEN_DUNKEL, fontsize=9)
    b.legend(fontsize=7.8, frameon=False, loc="lower left", bbox_to_anchor=(-0.02, -0.03))
    cb = fig.colorbar(flaeche, ax=b, fraction=0.04, pad=0.02, ticks=[0, 0.5, 1])
    cb.ax.tick_params(labelsize=8), cb.outline.set_visible(False)
    _ebene(b, f"Dirichlet-Problem: Δu = 0 in der Scheibe, u = 1\nauf dem Bogen {bogen[0]}° bis {bogen[1]}°, sonst 0", (-1.12, 1.12, -1.12, 1.12))
    b.grid(False)

    wert = float(holomorphic.arc_solution(mitte, bogen))
    for rho, farbe in zip(radien, _blautoene(len(radien))):
        t, werte = holomorphic.circle_values(bogen, mitte, rho)
        c.plot(np.degrees(t), werte, color=farbe, linewidth=1.8, label=f"Kreis mit Radius {de(rho, 'g')}: Mittel {de(float(np.mean(werte)), '.4f')}")
    c.axhline(wert, color=GRUEN, linewidth=2.0, linestyle=STRICH, label=f"u(p) = {de(wert, '.4f')}")
    c.set_xlim(0, 360), c.set_xticks(range(0, 361, 90))
    c.set_ylim(0, 1)
    _achse(c, "Mittelwerteigenschaft: Das Mittel über jeden\nKreis um p ist u(p)", "Winkel auf dem Kreis um p (Grad)", "u")
    c.legend(fontsize=7.8, frameon=False, loc="upper right")
    _titel(fig, "Harmonische Funktionen: Re f und Im f lösen die Laplace-Gleichung Δu = 0; der Rand bestimmt das Innere")
    fig.subplots_adjust(left=0.045, right=0.99, bottom=0.12, top=0.82, wspace=0.28)
    plt.show()


# ----- Schritt 4: Wegintegrale -----
def integral_figure(start=-1.0, ziel=1.0 + 1.0j, punkte=(0.3 + 0.2j, 0.7j)):
    """Links: drei Wege mit den Integralen von z² und z̄. Mitte: drei geschlossene Kurven mit ihrer Umlaufzahl um 0.
    Rechts: Fehler der Cauchy-Integralformel gegen die Zahl der Randpunkte."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.7))
    wege = contour.paths(start, ziel)
    ecke_u, ecke_o = wege["unten herum"][1], wege["oben herum"][1]
    a.fill([start.real, ecke_u.real, ziel.real, ecke_o.real], [start.imag, ecke_u.imag, ziel.imag, ecke_o.imag], color=GRUEN, alpha=0.13, zorder=1)
    for (name, ecken), farbe in zip(wege.items(), (VIOLETT, BLAU, ORANGE)):
        e = np.array(ecken)
        a.plot(e.real, e.imag, color=farbe, linewidth=2.2, zorder=3,
               label=f"{name}: ∫ z̄ dz = {holomorphic.punkt_name(contour.polygon_integral(np.conj, ecken))}")
        for p, q in zip(e[:-1], e[1:]):
            m = p + 0.55 * (q - p)
            _pfeil(a, (p.real + 0.45 * (q - p).real, p.imag + 0.45 * (q - p).imag), (m.real, m.imag), farbe, breite=1.6, kopf=12)
    for p, n in ((start, "A"), (ziel, "B")):
        a.scatter([p.real], [p.imag], color=TINTE, s=26, zorder=6)
        a.annotate(n, (p.real, p.imag), xytext=(-12, -4) if n == "A" else (6, 2), textcoords="offset points", fontsize=9, color=TINTE)
    integral = contour.polygon_integral(lambda z: z ** 2, wege["gerade"])
    _kasten(a, 0.03, 0.04, f"∫ z² dz = {holomorphic.cde(integral, '.4f')} auf allen drei Wegen\n"
            "Grün: Rechteck, unten − oben = 2i·Fläche", transform=a.transAxes)
    _ebene(a, "Wegintegral ∫ f dz von A nach B: für z²\nunabhängig vom Weg, für z̄ nicht", (-1.45, 1.6, -0.85, 1.6))
    a.legend(fontsize=7.6, frameon=False, loc="upper left")

    t = np.linspace(0, 2 * np.pi, 600)
    for (name, (kurve, ableitung)), farbe in zip(contour.closed_curves().items(), (BLAU, ORANGE, VIOLETT)):
        z = kurve(t)
        n = contour.winding_number(kurve, ableitung).real
        b.plot(z.real, z.imag, color=farbe, linewidth=2.0, zorder=3, label=f"{name}: Umlaufzahl {de(n, '.0f')}")
        for t0 in (0.6, 3.6):
            p, q = kurve(t0), kurve(t0 + 0.06)
            _pfeil(b, (p.real, p.imag), (q.real, q.imag), farbe, breite=1.5, kopf=13)
    b.scatter([0], [0], color=TINTE, s=26, zorder=6)
    b.annotate("0", (0, 0), xytext=(5, 4), textcoords="offset points", fontsize=9, color=TINTE)
    _ebene(b, "∮ dz/z = 2πi · Umlaufzahl: Nur wie oft die\nKurve um 0 läuft, zählt", (-1.7, 2.7, -1.7, 1.7))
    b.legend(fontsize=7.8, frameon=False, loc="lower right")

    n = np.arange(2, 49, 2)
    for a_punkt, farbe in zip(punkte, (BLAU, ORANGE)):
        fehler = np.maximum(contour.cauchy_errors(a_punkt, n), 1e-17)
        c.semilogy(n, fehler, "o-", color=farbe, markersize=3.5, linewidth=1.6, label=f"a = {holomorphic.punkt_name(a_punkt)}, |a| = {de(abs(a_punkt), '.2f')}")
        c.semilogy(n, abs(a_punkt) ** n.astype(float), color=farbe, linewidth=1.0, linestyle=STRICH, label="|a|ᴺ")
    c.axhspan(1e-17, 1e-15, color=HELL, alpha=0.6, zorder=0)
    c.text(47, 2.2e-17, "Rundungsboden", ha="right", fontsize=8, color=GRAU)
    c.set_ylim(1e-17, 1e5)
    _achse(c, "Cauchy-Integralformel f(a) = (1/2πi) ∮ f(z)/(z − a) dz\nfür e^z aus N Werten auf |z| = 1: Fehler ~ |a|ᴺ",
           "Zahl N der Randpunkte", "Fehler |f(a) − Näherung|")
    c.legend(fontsize=7.6, frameon=False, loc="upper right", ncol=2)
    _titel(fig, "Komplexe Integration: Cauchy-Integralsatz ∮ f dz = 0 für holomorphe f; der Randwert bestimmt jeden Wert im Inneren")
    fig.subplots_adjust(left=0.045, right=0.99, bottom=0.12, top=0.82, wspace=0.25)
    plt.show()


# ----- Schritt 5: Potenzreihen und Laurent-Reihen -----
def series_figure(zentren=(0.0, 1.0), ring=1.5, wert=-2.0):
    """Links: Taylor-Teilsummen von 1/(1 + x²) um 0 auf der reellen Achse. Mitte: Phasenfarben von 1/(1 + z²) mit den
    Konvergenzkreisen um die Zentren. Rechts: Laurent-Koeffizienten von 1/((z − 1)(z − 2)) in zwei Gebieten."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.7))
    x = np.linspace(-2, 2, 801)
    a.axvspan(-2, -1, color=HELL, alpha=0.5, zorder=0)
    a.axvspan(1, 2, color=HELL, alpha=0.5, zorder=0)
    for n, farbe in zip((4, 10, 30), _blautoene(3)):
        a.plot(x, np.real(contour.taylor_sum(contour.lorentz_taylor(0.0, n + 1), 0.0, x)), color=farbe, linewidth=1.6,
               label=f"Taylor-Teilsumme bis x{str(n).translate(holomorphic.HOCH)}")
    a.plot(x, 1 / (1 + x * x), color=ORANGE, linewidth=2.6, zorder=4, label="1/(1 + x²)")
    a.set_xlim(-2, 2), a.set_ylim(-0.6, 1.6)
    a.text(1.5, -0.45, "divergiert", ha="center", fontsize=8.3, color=GRAU)
    a.text(-1.5, -0.45, "divergiert", ha="center", fontsize=8.3, color=GRAU)
    _achse(a, "Reell glatt, trotzdem Konvergenzradius 1:\ndie Reihe um 0 sieht die Pole ±i", "x", "Funktionswert")
    a.legend(fontsize=7.8, frameon=False, loc="upper left")

    grenzen = (-2.3, 2.7, -2.0, 2.0)
    _phasenbild(b, lambda z: 1 / (1 + z * z), grenzen, blass=0.25)
    _stellen(b, (), (1j, -1j), beschriftung=False)
    phi = np.linspace(0, 2 * np.pi, 300)
    for zentrum, farbe in zip(zentren, (BLAU_DUNKEL, GRUEN_DUNKEL)):
        r = min(abs(zentrum - 1j), abs(zentrum + 1j))
        b.plot(zentrum + r * np.cos(phi), r * np.sin(phi), color=farbe, linewidth=2.2, zorder=5,
               label=f"um {de(zentrum, 'g')}: Radius {de(r, '.3f')}")
        b.scatter([zentrum], [0], color=farbe, s=22, zorder=6)
    b.axhline(0, color="white", linewidth=1.0, zorder=2)
    b.legend(fontsize=7.8, loc="lower right", framealpha=0.9, edgecolor=HELL)
    _ebene(b, "Konvergenzkreis = größter Kreis ohne Singularität\n(Phasenfarben von 1/(1 + z²), Pole ±i)", grenzen)
    b.grid(False)

    n = np.arange(-8, 9)
    for radius, farbe, versatz, name in ((0.5, ORANGE, -0.2, "Taylor, |z| < 1"), (ring, BLAU, 0.2, "Laurent, 1 < |z| < 2")):
        k, koeff = contour.laurent_fft(contour.two_poles, 0.0, radius)
        auswahl = (k >= -8) & (k <= 8)
        c.bar(k[auswahl] + versatz, koeff[auswahl].real, width=0.38, color=farbe, zorder=2, label=f"{name}: FFT auf |z| = {de(radius, 'g')}")
        c.scatter(n + versatz, contour.two_poles_laurent(n, radius), color=TINTE, s=9, zorder=4)
    c.scatter([], [], color=TINTE, s=9, label="Formel")
    c.axhline(0, color=GRAU, linewidth=0.8)
    c.axvline(-0.5, color=GRAU, linewidth=0.8, linestyle=STRICH)
    c.text(-4.5, 1.4, "Hauptteil n < 0", ha="center", fontsize=8.3, color=GRAU)
    c.text(4.5, 1.4, "Nebenteil n ≥ 0", ha="center", fontsize=8.3, color=GRAU)
    c.set_ylim(-1.25, 1.6)
    _achse(c, "Laurent-Koeffizienten aₙ von 1/((z − 1)(z − 2)):\nFourier-Koeffizienten auf einem Kreis", "n", "aₙ")
    c.legend(fontsize=7.4, loc="lower right", framealpha=0.95, edgecolor=HELL)
    _titel(fig, "Potenzreihen: Holomorph ⇔ als Reihe darstellbar; Konvergenzradius und Laurent-Reihe zeigen die Singularitäten")
    fig.subplots_adjust(left=0.045, right=0.99, bottom=0.12, top=0.82, wspace=0.25)
    plt.show()


# ----- Schritt 6: Residuensatz -----
def residue_figure(radien=(0.8, 2.0, 10.0), wellen=(0.5, 1.0, 2.0), polynom=(1, 0, 0, 0, -3, 1), radius=2.0):
    """Links: oberer Halbkreis mit Radius radius um die Pole von 1/(1 + z⁴). Mitte: Achsen- und Bogenanteil gegen R.
    Rechts: Fourier-Transformation der Lorentz-Kurve, numerisch und aus dem Residuum."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.7))
    grenzen = (-2.6, 2.6, -1.5, 3.0)
    _phasenbild(a, lambda z: 1 / (1 + z ** 4), grenzen, blass=0.35)
    pole = contour.quartic_poles()
    _stellen(a, (), pole, beschriftung=False)
    links, rechts = sorted(pole[pole.imag > 0], key=lambda p: p.real)
    _kasten(a, 0.02, 0.98, f"Residuen innen: links {holomorphic.cde(contour.quartic_residue(links), '.3f')},\n"
            f"rechts {holomorphic.cde(contour.quartic_residue(rechts), '.3f')}", transform=a.transAxes, va="top")
    t = np.linspace(0, np.pi, 200)
    a.plot([-radius, radius], [0, 0], color=BLAU, linewidth=2.6, zorder=4, label="Achse: ∫ dx/(1 + x⁴)")
    a.plot(radius * np.cos(t), radius * np.sin(t), color=ORANGE, linewidth=2.6, zorder=4, label="Bogen: fällt wie 1/R³")
    _pfeil(a, (-0.3, 0), (0.3, 0), BLAU_DUNKEL, breite=1.8, kopf=13)
    _pfeil(a, (radius * np.cos(1.2), radius * np.sin(1.2)), (radius * np.cos(1.3), radius * np.sin(1.3)), ORANGE_DUNKEL, breite=1.8, kopf=13)
    a.legend(fontsize=7.8, loc="lower center", framealpha=0.92, edgecolor=HELL)
    _ebene(a, "Weg um die obere Halbebene: innen liegen zwei\nder vier Pole von 1/(1 + z⁴)", grenzen)
    a.grid(False)

    r = np.linspace(0.3, 8, 140)
    teile = np.array([contour.half_disk_parts(x) for x in r])
    teile[np.abs(r - 1) < 0.06] = np.nan                # der Weg läuft bei R = 1 durch die Pole
    exakt = np.pi / np.sqrt(2)
    b.plot(r, teile[:, 0].real, color=BLAU, linewidth=2.0, label="Achse ∫ von −R bis R")
    b.plot(r, teile[:, 1].real, color=ORANGE, linewidth=2.0, label="Bogen")
    b.plot(r, (teile[:, 0] + teile[:, 1]).real, color=GRUEN, linewidth=2.4, label="Summe = 2πi · Σ Residuen innen")
    b.axhline(exakt, color=TINTE, linewidth=1.0, linestyle=STRICH, label=f"π/√2 = {de(exakt, '.4f')}")
    b.axvline(1, color=GRAU, linewidth=0.8)
    b.text(1.08, -1.3, "R = 1: die Pole\nkommen hinein", fontsize=8.0, color=GRAU)
    b.set_xlim(0, 8), b.set_ylim(-1.6, 2.6)
    _achse(b, "Residuensatz: Achse + Bogen ist 0 ohne Pol innen\nund π/√2 mit beiden; der Bogen verschwindet", "Radius R", "Integral")
    b.legend(fontsize=7.8, frameon=False, loc="lower right")

    k = np.linspace(0, 4, 400)
    c.plot(k, np.pi * np.exp(-k), color=ORANGE, linewidth=2.4, label="π e^(−|k|) aus dem Residuum bei i")
    kk = np.arange(0, 4.01, 0.25)
    c.scatter(kk, [contour.fourier_lorentz(x) for x in kk], color=BLAU_DUNKEL, s=22, zorder=4, label="∫ cos(kx)/(1 + x²) dx numerisch")
    c.set_xlim(0, 4), c.set_ylim(0, 3.4)
    _kasten(c, 0.96, 0.62, "Für k > 0: e^(ikz) fällt in der oberen\nHalbebene, nur der Pol bei i zählt:\n"
            "2πi · e^(−k)/(2i) = π e^(−k)", transform=c.transAxes, ha="right")
    _achse(c, "Fourier-Transformation der Lorentz-Kurve\n1/(1 + x²) mit dem Residuensatz", "Wellenzahl k", "Transformierte")
    c.legend(fontsize=7.8, frameon=False, loc="upper right")
    _titel(fig, "Residuensatz: ∮ f dz = 2πi · Σ Res f; reelle Integrale über die komplexe Ebene")
    fig.subplots_adjust(left=0.045, right=0.99, bottom=0.12, top=0.82, wspace=0.25)
    plt.show()


# ----- Schritt 7: Potentialströmung -----
def _stromlinien(ax, z, w, geschwindigkeit, ebene_z=None, stufen=np.linspace(-3.0, 3.0, 25)):
    """Stromlinien ψ = Im w = const auf dem (gekrümmten) Gitter z, Hintergrund: Betrag der Geschwindigkeit."""
    x, y = (z.real, z.imag) if ebene_z is None else (ebene_z.real, ebene_z.imag)
    ax.contourf(x, y, np.clip(np.abs(geschwindigkeit), 0, 2.4), levels=np.linspace(0, 2.4, 25), cmap=TEMPO, zorder=0)
    ax.contour(x, y, w.imag, levels=stufen, colors=BLAU_DUNKEL, linewidths=0.9, zorder=2, negative_linestyles="solid")


def flow_figure(zirkulation=-2 * np.pi, dicke=0.1, woelbung=0.1, anstellwinkel=8.0):
    """Links: Zylinder ohne Zirkulation. Mitte: Zylinder mit Zirkulation. Rechts: Joukowski-Profil mit der Zirkulation
    aus der Kutta-Bedingung. Hintergrund: Betrag der Geschwindigkeit (weiß = Staupunkt, dunkler = schneller)."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 4.6))
    r = np.geomspace(1.0, 8.0, 260)[:, None]
    phi = np.linspace(0, 2 * np.pi, 721)[None, :]
    z = r * np.exp(1j * phi)
    kreis = np.exp(1j * phi.ravel())
    for ax, gamma, titel in ((a, 0.0, "Ohne Zirkulation: symmetrisch,\nkeine Kraft (d'Alembert)"),
                             (b, zirkulation, f"Mit Zirkulation Γ = {de(zirkulation, '.2f')}: Staupunkte\nwandern nach unten, Auftrieb −ρUΓ")):
        _stromlinien(ax, z, conformal.cylinder_potential(z, gamma=gamma), conformal.cylinder_velocity(z, gamma=gamma))
        ax.fill(kreis.real, kreis.imag, color=ORANGE_HELL, zorder=3)
        ax.plot(kreis.real, kreis.imag, color=ORANGE, linewidth=1.8, zorder=4)
        stau = conformal.cylinder_stagnation(gamma=gamma)
        ax.scatter(stau.real, stau.imag, color=GRUEN_DUNKEL, s=36, zorder=6, label="Staupunkte w′ = 0")
        _ebene(ax, titel, (-2.6, 2.6, -2.0, 2.0))
        ax.grid(False)
        ax.legend(fontsize=7.8, loc="lower left", framealpha=0.9, edgecolor=HELL)
    _pfeil(b, (0, 1.42), (0, 1.82), GRUEN_DUNKEL, breite=2.2, kopf=14)
    b.text(0.15, 1.48, "Auftrieb", fontsize=8.3, color=GRUEN_DUNKEL, zorder=7,
           bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="none", alpha=0.85))

    mitte, radius = conformal.profile_circle(dicke, woelbung)
    alpha = np.radians(anstellwinkel)
    gamma = conformal.kutta_gamma(mitte, radius, alpha)
    rz = radius * np.geomspace(1.0, 8.0, 260)[:, None]
    zp = mitte + rz * np.exp(1j * phi)
    zeta = conformal.joukowski(zp)
    with np.errstate(all="ignore"):
        tempo = conformal.airfoil_velocity(zp, mitte, radius, alpha, gamma)
    _stromlinien(c, zp, conformal.airfoil_potential(zp, mitte, radius, alpha, gamma), tempo, ebene_z=zeta,
                 stufen=np.linspace(-3.0, 3.0, 31))
    profil = conformal.joukowski(mitte + radius * kreis)
    c.fill(profil.real, profil.imag, color=ORANGE_HELL, zorder=3)
    c.plot(profil.real, profil.imag, color=ORANGE, linewidth=1.8, zorder=4)
    c.scatter([2.0], [0.0], color=GRUEN_DUNKEL, s=36, zorder=6, label="Hinterkante ζ = 2: Kutta-Bedingung")
    _pfeil(c, (-2.65, 1.45), (-2.65 + 0.8 * np.cos(alpha), 1.45 + 0.8 * np.sin(alpha)), TINTE, breite=1.8, kopf=13)
    c.text(-2.7, 1.7, f"U, α = {de(anstellwinkel, 'g')}°", fontsize=8.3, color=TINTE,
           bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="none", alpha=0.85))
    _ebene(c, "", (-2.8, 2.8, -2.15, 2.15))
    _achse(c, f"Joukowski ζ = z + 1/z: Kreis ↦ Profil; Γ = {de(gamma, '.2f')}\naus der Kutta-Bedingung", "Re ζ", "Im ζ")
    c.grid(False)
    c.legend(fontsize=7.8, loc="lower left", framealpha=0.9, edgecolor=HELL)
    _titel(fig, "Potentialströmung: komplexes Potential w = φ + iψ, Stromlinien ψ = const, Geschwindigkeit u − iv = w′(z)")
    fig.subplots_adjust(left=0.045, right=0.99, bottom=0.11, top=0.82, wspace=0.22)
    plt.show()
