"""Notebook analysis: Abbildungen zu den Schritten 12 und 13 (Burgers-Gleichung mit Charakteristiken und Stoß, Wirbel der
Navier-Stokes-Gleichung in zwei Dimensionen).

Farben und Hilfen kommen aus diffplots.py.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

import nonlinear
from brackets import de                              # aus dem Ordner des Notebooks quotients
from diffplots import BLAU, BLAU_DUNKEL, GRAU, ORANGE, ORANGE_DUNKEL, STRICH, TINTE, _achse, _blautoene, _titel


# ----- Schritt 12: Burgers-Gleichung (Charakteristiken, Stoß, Spektrum) -----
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


# ----- Schritt 13: Navier-Stokes in zwei Dimensionen -----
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
