"""Notebook dynamics: Abbildungen (Ausbreitung, Trotter-Fehler, Pulsfolge, Echo, OTOC, Lichtkegel, Schätzfehler,
Kopplung schätzen, Rechenaufwand).

Farben: Blau = erste Wahl bzw. exakte Rechnung, Orange = Vergleich bzw. Näherung niedrigerer Ordnung, Grün = dritte
Reihe, Grau gestrichelt = Rechnung oder Fit.
"""
import matplotlib.pyplot as plt
import numpy as np

BLAU, ORANGE, GRUEN, TINTE, GRAU = "#257de0", "#f47230", "#00b894", "#1a2028", "#56616f"
HELL = "#d9dee4"


def _achse(ax, titel, x, y):
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
    ax.set_xlabel(x), ax.set_ylabel(y)
    ax.grid(True, color=HELL, linewidth=0.6)
    ax.set_axisbelow(True)
    for seite in ("top", "right"):
        ax.spines[seite].set_visible(False)


def _karte(ax, werte, zeiten, plaetze, titel, x, farben, grenzen, beschriftung):
    bild = ax.imshow(werte, origin="lower", aspect="auto", cmap=farben, vmin=grenzen[0], vmax=grenzen[1],
                     extent=(plaetze[0] - 0.5, plaetze[-1] + 0.5, zeiten[0], zeiten[-1]))
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
    ax.set_xlabel(x), ax.set_ylabel("Zeit (Einheiten von 1/J)")
    ax.set_xticks(plaetze)
    plt.colorbar(bild, ax=ax, shrink=0.85, pad=0.02, label=beschriftung)


def spreading_figure(zeiten, profil, start, abstand, ankunft, tempo):
    """Links: Wo ist der umgedrehte Spin? Karte über Platz und Zeit. Rechts: Schnitte zu drei Zeiten."""
    n = profil.shape[1]
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 3.9), gridspec_kw={"width_ratios": [1.25, 1]})
    _karte(a, profil, zeiten, np.arange(n), f"Ein umgedrehter Spin in einer Kette aus {n} Spins", "Spin", "Blues",
           (0, 0.6), "Anteil umgedreht")
    a.plot(start + abstand, ankunft, "o", color=ORANGE, markersize=4)
    a.plot(start - abstand, ankunft, "o", color=ORANGE, markersize=4, label="Ankunft (2 % umgedreht)")
    a.legend(frameon=False, fontsize=8.5, loc="upper center", labelcolor=TINTE)
    for zeit, farbe in zip((0.0, 0.5, 1.0), (GRAU, BLAU, ORANGE)):
        k = int(np.argmin(abs(zeiten - zeit)))
        b.plot(range(n), profil[k], "o-", color=farbe, linewidth=1.6, markersize=4,
               label=f"t = {zeiten[k]:.1f}".replace(".", ","))
    _achse(b, f"Die Front läuft mit {tempo:.1f} Plätzen je Zeiteinheit".replace(".", ","), "Spin", "Anteil umgedreht")
    b.set_xticks(range(n))
    b.legend(frameon=False, fontsize=9)
    plt.tight_layout()
    plt.show()


def trotter_figure(tabelle, gesetze, bis):
    """Links: Fehler gegen Schrittweite für beide Ordnungen, mit dem Potenzgesetz aus den kleinen Schrittweiten
    (gestrichelt, über den angepassten Bereich hinaus verlängert). Rechts: Fehler gegen die Zahl der Gatter."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 3.9))
    dt = tabelle["Schrittweite"].values
    for ordnung, farbe in ((1, ORANGE), (2, BLAU)):
        fehler = tabelle[f"Fehler Ordnung {ordnung}"].values
        p, c = gesetze[ordnung]
        a.loglog(dt, fehler, "o-", color=farbe, linewidth=1.6, markersize=5, label=f"Ordnung {ordnung}")
        a.loglog(dt, c * dt ** p, color=farbe, linewidth=1.0, linestyle="--",
                 label=f"Fit: Fehler ∝ Schrittweite^{p:.2f}".replace(".", ","))
        b.loglog(tabelle[f"Gatter Ordnung {ordnung}"], fehler, "o-", color=farbe, linewidth=1.6, markersize=5,
                 label=f"Ordnung {ordnung}")
    a.axvspan(dt.min() * 0.8, bis, color=HELL, alpha=0.5, zorder=0)
    a.text(bis * 0.92, 2.5e-4, "Bereich des Fits", ha="right", fontsize=8.5, color=GRAU)
    a.axhline(2, color=GRAU, linewidth=0.8, linestyle=":")
    a.text(dt.min(), 2.3, "größter möglicher Fehler", fontsize=8.5, color=GRAU)
    a.set_ylim(1e-4, 80)
    _achse(a, "Fehler der Trotter-Näherung", "Schrittweite (Einheiten von 1/J)", "Abstand zur exakten Entwicklung")
    a.legend(frameon=False, fontsize=8.5, loc="lower right")
    b.axhline(0.01, color=GRAU, linewidth=0.8, linestyle=":")
    b.text(tabelle["Gatter Ordnung 1"].min(), 0.012, "Ziel 1 %", fontsize=8.5, color=GRAU)
    _achse(b, "Was die Genauigkeit kostet", "Zahl der Zwei-Qubit-Gatter", "Abstand zur exakten Entwicklung")
    b.legend(frameon=False, fontsize=9)
    plt.tight_layout()
    plt.show()


def pulse_figure(warten, sicht, konvergenz, umkehr):
    """Links: ein Block der Pulsfolge und was die Spins in jeder Wartezeit sehen. Mitte: Abstand zum Ziel gegen
    die Wartezeit. Rechts: Wie viel vom Anfangszustand zurückkommt."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13, 3.7), gridspec_kw={"width_ratios": [1.25, 1, 1]})
    farbe = {"zz": BLAU, "yy": GRUEN}
    beginn = 0.0
    for dauer, was in zip(warten, sicht):
        a.barh(0, dauer, left=beginn, height=0.5, color=farbe[was], edgecolor="white")
        a.text(beginn + dauer / 2, 0, f"H$_{{{was}}}$", ha="center", va="center", color="white", fontsize=10)
        a.text(beginn + dauer / 2, -0.42, f"{dauer:g} τ".replace(".", ","), ha="center", fontsize=8.5, color=TINTE)
        beginn += dauer
        if beginn < sum(warten) - 1e-9:
            a.plot([beginn, beginn], [-0.25, 0.62], color=ORANGE, linewidth=2.2)
            a.text(beginn, 0.7, "90°", ha="center", fontsize=8.5, color=ORANGE)
    a.set_ylim(-0.75, 1.0), a.set_yticks([]), a.set_xticks([])
    for seite in ("top", "right", "left", "bottom"):
        a.spines[seite].set_visible(False)
    a.set_title("Ein Block: vier Pulse, im Mittel (H$_{zz}$ + 2 H$_{yy}$) / 3", fontsize=10.5, color=TINTE, loc="left")
    tau = konvergenz["tau"].values
    for spalte, farbe_, marke in (("Abstand, 4 Pulse", ORANGE, "o"), ("Abstand, 8 Pulse", BLAU, "s")):
        b.loglog(tau, konvergenz[spalte], marke + "-", color=farbe_, linewidth=1.6, markersize=5,
                 label=spalte.replace("Abstand, ", "") + (" (symmetrisch)" if "8" in spalte else ""))
    _achse(b, "Abstand zum Ziel-Hamiltonian", "Wartezeit τ (Einheiten von 1/d)", "Abstand")
    b.legend(frameon=False, fontsize=9)
    for spalte, farbe_, marke in (("vorwärts, dann rückwärts", BLAU, "s"), ("nur vorwärts", GRAU, "o"),
                                  ("vorwärts, dann vorwärts", ORANGE, "o")):
        c.semilogx(umkehr["tau"], umkehr[spalte], marke + "-", color=farbe_, linewidth=1.6, markersize=5, label=spalte)
    _achse(c, "Anteil des Anfangszustands am Ende", "Wartezeit τ (Einheiten von 1/d)", "")
    c.set_ylim(-0.03, 1.08)
    c.legend(frameon=False, fontsize=8.5, loc="center left")
    plt.tight_layout()
    plt.show()


def echo_figure(echo):
    """Echo gegen die Dauer der Entwicklung für mehrere Größen des Kopplungsfehlers auf dem Rückweg."""
    fig, ax = plt.subplots(figsize=(7.5, 3.7))
    farben = [GRAU, GRUEN, BLAU, ORANGE]
    for eps, farbe in zip(echo.columns, farben):
        ax.plot(echo.index, echo[eps], "o-", color=farbe, linewidth=1.6, markersize=4,
                label="Umkehr exakt" if eps == 0 else f"Kopplungen auf dem Rückweg {100 * eps:.0f} % falsch")
    _achse(ax, "Echo: Anteil des Anfangszustands nach Hin- und Rückweg", "Dauer des Hinwegs (Einheiten von 1/J)", "")
    ax.set_ylim(0, 1.05)
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    plt.tight_layout()
    plt.show()


def otoc_figure(zeiten, karte, abstand, ankunft, tempo):
    """Links: OTOC als Karte über die Lage des Butterfly und die Zeit. Rechts: Schnitte für einige Abstände."""
    n = karte.shape[1] + 1
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 3.9), gridspec_kw={"width_ratios": [1.25, 1]})
    _karte(a, karte, zeiten, np.arange(1, n), "OTOC: gemessen wird Spin 0, gestört wird Spin j", "Spin j des Butterfly",
           "Blues_r", (0, 1), "OTOC (1 = Spin 0 merkt nichts)")
    a.plot(abstand, ankunft, "o-", color=ORANGE, markersize=4, linewidth=1.2, label="Ankunft (OTOC < 0,9)")
    a.legend(frameon=False, fontsize=8.5, loc="upper left", labelcolor="white")
    for j, farbe in zip((1, 3, 5, 7, 9), (TINTE, BLAU, GRUEN, ORANGE, GRAU)):
        if j < n:
            b.plot(zeiten, karte[:, j - 1], color=farbe, linewidth=1.6, label=f"j = {j}")
    _achse(b, f"Die Störung läuft mit {tempo:.1f} Plätzen je Zeiteinheit".replace(".", ","),
           "Zeit (Einheiten von 1/J)", "OTOC")
    b.legend(frameon=False, fontsize=9, ncols=2)
    plt.tight_layout()
    plt.show()


def pruning_figure(n, steps, j, hin, rueck, tabelle):
    """Links: der Schaltkreis als Karte (jedes Zwei-Qubit-Gatter ein Strich zwischen zwei Spins), behaltene Gatter
    blau, gestrichene grau. Rechts: OTOC und Echo gegen die Zahl der Schritte, mit und ohne Streichen."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 3.9), gridspec_kw={"width_ratios": [1.5, 1]})
    alle = [[(i, i + 1) for i in range(k % 2, n - 1, 2)] for k in range(2 * steps)]
    spalten = [(k, alle[k], hin[k]) for k in range(2 * steps)] + [(4 * steps - k, alle[k], rueck[k]) for k in range(2 * steps)]
    for x, lage, bleibt in spalten:
        for paar in lage:
            drin = paar in bleibt
            a.plot([x, x], paar, color=BLAU if drin else HELL, linewidth=2.6 if drin else 1.8, solid_capstyle="round",
                   zorder=3 if drin else 2)
    mitte = 2 * steps
    a.plot(mitte, j, marker="X", color=ORANGE, markersize=11, linestyle="none", zorder=4, label="Butterfly")
    a.plot(4 * steps + 1, 0, marker="s", color=TINTE, markersize=8, linestyle="none", zorder=4, label="Messung")
    a.plot([], [], color=BLAU, linewidth=2.6, label="Gatter bleibt")
    a.plot([], [], color=HELL, linewidth=1.8, label="gestrichen")
    a.axvline(mitte, color=GRAU, linewidth=0.8, linestyle="--")
    a.set_yticks(range(n)), a.set_ylim(n - 0.5, -1.7), a.set_xlim(-1, 4 * steps + 2)
    a.set_xticks([steps - 0.5, 3 * steps + 0.5], ["Hinweg", "Rückweg"])
    a.set_title(f"Der Schaltkreis für {steps} Schritte: übrig bleibt, was in beiden Lichtkegeln liegt", fontsize=10.5,
                color=TINTE, loc="left")
    a.set_ylabel("Spin")
    for seite in ("top", "right", "bottom"):
        a.spines[seite].set_visible(False)
    a.tick_params(axis="x", length=0)
    a.legend(frameon=False, fontsize=8.5, loc="upper center", ncols=4, bbox_to_anchor=(0.5, 1.0))
    s = tabelle.index.values
    b.plot(s, tabelle["OTOC ohne Fehler"], color=GRAU, linewidth=1.4, linestyle="--", label="OTOC ohne Fehler")
    for spalte, farbe, stil in (("Echo, alle", ORANGE, ":"), ("Echo, übrig", BLAU, ":"), ("OTOC, alle", ORANGE, "-"),
                                ("OTOC, übrig", BLAU, "-")):
        b.plot(s, tabelle[spalte], color=farbe, linewidth=1.7, linestyle=stil, marker="o", markersize=3.5,
               label=spalte.replace(", alle", ", alle Gatter").replace(", übrig", ", nach dem Streichen"))
    _achse(b, "Mit Gatterfehlern: weniger Gatter, mehr Signal", "Trotter-Schritte", "⟨Z⟩ auf Spin 0")
    b.legend(frameon=False, fontsize=8.5, loc="lower left")
    plt.tight_layout()
    plt.show()


def learning_figure(daten, kandidaten, chi2, kurven, chi2_single, wiederholt, falsch, g_true, zeigen=(0.5, 1.0)):
    """Links: Messpunkte und Modellkurven. Mitte: Chi-Quadrat gegen den Kandidaten (die Landschaft), für die ganze
    Kurve und für den letzten Zeitpunkt allein. Rechts: Schätzwerte aus wiederholten Experimenten."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(14, 3.9), gridspec_kw={"width_ratios": [1.1, 1.1, 1]})
    werte = kandidaten["values"]
    i_best = int(np.argmin(chi2))
    for g, farbe in zip(zeigen, (GRUEN, ORANGE)):
        a.plot(daten["times"], kurven[int(np.argmin(abs(werte - g)))], color=farbe, linewidth=1.3,
               label=f"Modell g = {g:.1f}".replace(".", ","))
    a.plot(daten["times"], kurven[i_best], color=BLAU, linewidth=1.6, label=f"Modell g = {werte[i_best]:.2f}".replace(".", ","))
    a.errorbar(daten["times"], daten["mean"], yerr=daten["sigma"], color=TINTE, marker="o", markersize=4, linestyle="none",
               capsize=2, label="gemessen", zorder=5)
    _achse(a, "Die gemessene Kurve und drei Kandidaten", "Zeit (Einheiten von 1/J)", "OTOC")
    a.legend(frameon=False, fontsize=8.5, loc="lower left")
    b.plot(werte, chi2, color=BLAU, linewidth=1.7, label="ganze Kurve")
    b.plot(werte, np.maximum(chi2_single, 0.05), color=ORANGE, linewidth=1.5, label="nur der letzte Zeitpunkt")
    b.axhline(4, color=GRAU, linewidth=0.9, linestyle="--")
    b.axvline(g_true, color=TINTE, linewidth=0.9)
    b.set_yscale("log")
    b.set_ylim(0.03, 3e6)
    _achse(b, "Die Landschaft: Abstand zu den Daten je Kandidat", "Kandidat g für die Kopplung", "Chi-Quadrat")
    b.legend(frameon=False, fontsize=8.5, loc="upper right")
    kasten = np.linspace(min(wiederholt[:, 0].min(), falsch[:, 0].min()) - 0.005, max(wiederholt[:, 0].max(), falsch[:, 0].max()) + 0.005, 25)
    c.hist(wiederholt[:, 0], bins=kasten, color=BLAU, alpha=0.85, label="Modell stimmt")
    c.hist(falsch[:, 0], bins=kasten, color=ORANGE, alpha=0.75, label="übrige Kopplungen daneben")
    c.axvline(g_true, color=TINTE, linewidth=1.0)
    _achse(c, "Schätzwerte aus wiederholten Experimenten", "Schätzwert für g", "Anzahl")
    c.legend(frameon=False, fontsize=8.5)
    plt.tight_layout()
    plt.show()


def estimate_figure(werte, haushalt, paar):
    """Links: wahrer Wert je Anfangszustand. Mitte: Fehler des Mittels bei gleicher Zahl von Schüssen, verschieden
    verteilt. Rechts: gemessener Unterschied zweier Einstellungen, gepaart und ungepaart."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13, 3.7))
    a.hist(werte, bins=24, color=BLAU, alpha=0.8)
    a.axvline(werte.mean(), color=TINTE, linewidth=1.2)
    a.set_ylim(0, a.get_ylim()[1] * 1.15)
    a.text(werte.mean(), a.get_ylim()[1] * 0.98, f"Mittel {werte.mean():.2f} ".replace(".", ","), fontsize=9, color=TINTE,
           va="top", ha="right")
    _achse(a, f"Wahrer Wert für {len(werte)} Anfangszustände", "OTOC je Zustand", "Zahl der Zustände")
    b.loglog(haushalt.index, haushalt["Fehler vorhergesagt"], color=GRAU, linewidth=1.2, linestyle="--", label="Formel")
    b.loglog(haushalt.index, haushalt["Fehler nachgespielt"], "o", color=BLAU, markersize=6, label="nachgespielt")
    schuesse = f"{int(haushalt.index[0] * haushalt['Schüsse je Zustand'].iloc[0]):,}".replace(",", " ")
    _achse(b, f"{schuesse} Schüsse, verschieden verteilt", "Zahl der Zustände", "Fehler des Mittels")
    b.legend(frameon=False, fontsize=9)
    kanten = np.linspace(min(paar["ungepaart"].min(), paar["gepaart"].min()),
                         max(paar["ungepaart"].max(), paar["gepaart"].max()), 50)
    c.hist(paar["ungepaart"], bins=kanten, color=ORANGE, alpha=0.6, label="verschiedene Zustände")
    c.hist(paar["gepaart"], bins=kanten, color=BLAU, alpha=0.7, label="dieselben Zustände")
    c.axvline(paar["wahrer Unterschied"], color=TINTE, linewidth=1.2)
    c.axvline(0, color=GRAU, linewidth=0.8, linestyle=":")
    _achse(c, "Gemessener Unterschied zweier Einstellungen", "Unterschied A − B", "Zahl der Experimente")
    c.set_ylim(0, c.get_ylim()[1] * 1.3)
    c.legend(frameon=False, fontsize=8.5, loc="upper left")
    plt.tight_layout()
    plt.show()


def hardness_figure(verschraenkung, zeit_vektor, zeit_tabelle):
    """Links: Verschränkungsentropie gegen die Zeit für zwei Kettenlängen. Mitte: nötige Bond-Dimension.
    Rechts: Rechenzeit des Simulators mit allen Amplituden und mit der Clifford-Tabelle."""
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13, 3.7))
    for (n, tabelle), farbe in zip(verschraenkung.items(), (ORANGE, BLAU)):
        a.plot(tabelle.index, tabelle["Entropie (Bits)"], "o-", color=farbe, linewidth=1.6, markersize=4,
               label=f"{n} Spins")
        a.axhline(n / 2, color=farbe, linewidth=0.8, linestyle=":")
        a.text(0.0, n / 2 + 0.08, f"höchstens {n // 2} Bits ({n} Spins)", fontsize=8, color=farbe)
        b.semilogy(tabelle.index, tabelle["Bond-Dimension"], "o-", color=farbe, linewidth=1.6, markersize=4,
                   label=f"{n} Spins (höchstens {2 ** (n // 2)})")
    _achse(a, "Verschränkung zwischen linker und rechter Hälfte", "Zeit (Einheiten von 1/J)", "Entropie (Bits)")
    a.legend(frameon=False, fontsize=9, loc="lower right")
    _achse(b, "Nötige Bond-Dimension", "Zeit (Einheiten von 1/J)", "behaltene Schmidt-Koeffizienten")
    b.legend(frameon=False, fontsize=9, loc="lower right")
    c.loglog(list(zeit_vektor), list(zeit_vektor.values()), "o-", color=ORANGE, linewidth=1.6, markersize=5,
             label="alle Amplituden")
    c.loglog(list(zeit_tabelle), list(zeit_tabelle.values()), "s-", color=BLAU, linewidth=1.6, markersize=5,
             label="Clifford-Tabelle")
    _achse(c, "Rechenzeit für Clifford-Schaltkreise", "Zahl der Qubits", "Sekunden")
    c.legend(frameon=False, fontsize=9)
    plt.tight_layout()
    plt.show()
