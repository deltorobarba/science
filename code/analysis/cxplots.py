"""Notebook analysis: Abbildungen zu den Schritten 14 bis 16 (Differenzenquotienten und kleine Kreise unter holomorphen
und nicht holomorphen Abbildungen; harmonische Funktionen und das Dirichlet-Problem am Kreis; Wegintegrale,
Umlaufzahlen und Cauchy-Integralformel).

Farben und Hilfen kommen aus diffplots.py.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

import contour
import holomorphic
from brackets import de                              # aus dem Ordner des Notebooks quotients
from diffplots import (BLAU, BLAU_DUNKEL, BLAU_HELL, GRAU, GRUEN, GRUEN_DUNKEL, HELL, ORANGE, ORANGE_HELL,
                       STRICH, TINTE, VIOLETT, _achse, _blautoene, _kasten, _pfeil, _titel)

FLAECHE = LinearSegmentedColormap.from_list("flaeche", ["#ffffff", BLAU_HELL, BLAU, BLAU_DUNKEL])


def _ebene(ax, titel, grenzen=None):
    """Achse für die komplexe Ebene: gleicher Maßstab, Re z nach rechts, Im z nach oben."""
    _achse(ax, titel, "Re z", "Im z")
    ax.set_aspect("equal")
    if grenzen is not None:
        ax.set_xlim(grenzen[0], grenzen[1]), ax.set_ylim(grenzen[2], grenzen[3])


# ----- Schritt 14: Komplexe Ableitung -----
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


# ----- Schritt 15: Harmonische Funktionen -----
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


# ----- Schritt 16: Wegintegrale -----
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
