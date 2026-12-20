"""Notebook nonlinear: Abbildungen (Burgers-Gleichung mit Charakteristiken und Stoß, Wirbel der Navier-Stokes-Gleichung
in zwei Dimensionen; ein Netz als Ansatz mit Energie oder Rest der Gleichung als Loss, der gelernte Lösungsoperator der
Burgers-Gleichung).

Farben und Hilfen kommen aus diffplots.py im Notebook differential.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

import diffeq
import learned
import nonlinear
import variation
from brackets import de                              # aus dem Ordner des Notebooks lie
from diffplots import (BLAU, BLAU_DUNKEL, GRAU, GRUEN, LEER, ORANGE, ORANGE_DUNKEL, STRICH, TINTE, VIOLETT, _achse,
                       _blautoene, _stab_achse, _titel)


# ----- Schritt 1: Burgers-Gleichung (Charakteristiken, Stoß, Spektrum) -----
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


# ----- Schritt 2: Navier-Stokes in zwei Dimensionen -----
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


# ----- Schritt 3: Deep Ritz und PINN -----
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


# ----- Schritt 4: der Lösungsoperator der Burgers-Gleichung, gelernt -----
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
