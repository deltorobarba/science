"""Für diagnose.ipynb: Abbildungen zu den Diagnose-Läufen.

Farben: Blau = Messung nach der Korrektur bzw. Hauptreihe, Orange = Messung vor der Korrektur bzw. mit Eingriff,
Grün = dritte Reihe, Grau = ideal, Rechnung oder Hilfslinie.
"""
import matplotlib.pyplot as plt
import numpy as np

BLAU, ORANGE, GRUEN, VIOLETT, TINTE, GRAU = "#257de0", "#f47230", "#00b894", "#8e5bd0", "#1a2028", "#56616f"
HELL = "#d9dee4"


def _achse(ax, titel, x, y):
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
    ax.set_xlabel(x), ax.set_ylabel(y)
    ax.grid(True, color=HELL, linewidth=0.6)
    ax.set_axisbelow(True)
    for seite in ("top", "right"):
        ax.spines[seite].set_visible(False)


def echo_figure(kurven):
    """<X> nach n Gattern vor und n zurück (H1 = 0), je Lauf, mit der Kurve cos(n * delta) aus dem Wert bei n = 1."""
    fig, ax = plt.subplots(figsize=(9.2, 3.9))
    fein = np.linspace(0, 4.2, 300)
    for (name, k), farbe in zip(kurven.items(), (ORANGE, VIOLETT, GRUEN, BLAU)):
        ax.plot(fein, np.cos(np.radians(k["delta"]) * fein), color=farbe, linewidth=0.9, alpha=0.55)
        ax.errorbar(k["n"], k["x"], yerr=k["err"], color=farbe, marker="o", markersize=5.5, linestyle="none", capsize=2,
                    label=f"{name} (δ = {k['delta']:.0f}° je Paar)")
    ax.axhline(1, color=GRAU, linewidth=0.9, linestyle="--")
    ax.axhline(0, color=TINTE, linewidth=0.8)
    ax.set_xticks([0, 1, 2, 3, 4]), ax.set_ylim(-1.1, 1.45)
    _achse(ax, "Echo aus dem C–H1-Gatter allein: Punkte gemessen, Linien cos(n·δ)", "Gatter vor und zurück n",
           "⟨X⟩ auf dem 13C-Qubit")
    ax.legend(frameon=False, fontsize=8.3, loc="upper center", ncol=2)
    plt.tight_layout(), plt.show()


def phase_figure(tabelle):
    """Z-Phasen des C–H1-Gatters und sein bedingter Phasenwinkel über alle Läufe mit X- und Y-Messung."""
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(12.5, 3.9), gridspec_kw={"width_ratios": [1.25, 1]})
    x = np.arange(len(tabelle))
    farben = [BLAU if f == "Potenz von CZ" else GRUEN if "ausgeglichen" in f else ORANGE for f in tabelle["gesendet als"]]
    for spalte, marker, name in (("Z-Phase 13C", "o", "auf dem 13C"), ("Z-Phase H1", "s", "auf H1")):
        links.scatter(x, tabelle[spalte], c=farben, marker=marker, s=38, zorder=3)
        links.scatter([], [], c=GRAU, marker=marker, s=38, label=name)
    links.axhline(0, color=GRAU, linewidth=0.9, linestyle="--")
    links.set_xticks(x, tabelle.index, rotation=45, ha="right", fontsize=8)
    _achse(links, "Z-Phase nach einem C–H1-Gatter (Ziel: 0)", "", "Phase in Einheiten von π")
    links.legend(frameon=False, fontsize=8.5, loc="center right")
    rechts.scatter(x, -tabelle["bedingte Phase vorwärts"], c=farben, marker="o", s=38, zorder=3, label="vorwärts")
    rechts.scatter(x, tabelle["rückwärts"], c=farben, marker="^", s=38, zorder=3, label="rückwärts")
    rechts.axhline(0.3243, color=GRAU, linewidth=0.9, linestyle="--")
    rechts.set_xticks(x, tabelle.index, rotation=45, ha="right", fontsize=8)
    rechts.set_ylim(0.26, 0.35)
    _achse(rechts, "Betrag des bedingten Phasenwinkels (Ziel: 0,3243 π)", "", "Einheiten von π")
    rechts.legend(frameon=False, fontsize=8.5, loc="lower left", ncol=2)
    fig.suptitle("Orange: Two-Pulse-Gatter   ·   Grün: Z-Phasen von Hand ausgeglichen   ·   Blau: Potenz von CZ", fontsize=9.5,
                 color=TINTE, x=0.02, ha="left")
    plt.tight_layout(), plt.show()


def swap_figure(tabelle):
    """Swap-Echo über alle Läufe, getrennt nach der Zahl der Paare und dem Zustand des Nachbarn."""
    fig, achsen = plt.subplots(1, 2, figsize=(12.5, 3.7), sharey=True)
    x = np.arange(len(tabelle))
    for ax, art in zip(achsen, ("virtuelles Z", "Z als Puls")):
        for spalte, farbe, marker in (("n = 1, Nachbar 0", GRAU, "o"), ("n = 3, Nachbar 0", BLAU, "o"),
                                      ("n = 1, Nachbar 1", GRAU, "^"), ("n = 3, Nachbar 1", ORANGE, "^")):
            ax.plot(x, tabelle[(art, spalte)], color=farbe, marker=marker, markersize=4.5, linewidth=1.2, label=spalte)
        ax.axhline(1, color=GRAU, linewidth=0.9, linestyle="--")
        ax.set_xticks(x, tabelle.index, rotation=45, ha="right", fontsize=8)
        ax.set_ylim(-0.08, 1.12)
        _achse(ax, "Inverses mit virtuellem Z" if art == "virtuelles Z" else "Inverses mit Z als Puls", "",
               "⟨X⟩ auf Q3" if art == "virtuelles Z" else "")
    achsen[0].legend(frameon=False, fontsize=8.5, loc="lower left", ncol=2)
    fig.suptitle("Swap-Echo auf dem Paar Q3–Q4: n Tauschgatter vor und n zurück (ideal 1)", fontsize=11, color=TINTE, x=0.02,
                 ha="left")
    plt.tight_layout(), plt.show()


def wait_figure(warten, kohaerenz, periode_ns, ramsey_ns, idle_us):
    """Links Ramsey gegen die Kurve eines Frequenzversatzes; rechts Warten mit und ohne Echo-Puls über alle Läufe."""
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(12.5, 3.8))
    t = np.linspace(0, 1000, 300)
    links.plot(t, np.cos(2 * np.pi * t / periode_ns), color=GRAU, linewidth=1.1, linestyle="--",
               label=f"Frequenzversatz mit Periode {periode_ns} ns")
    for i, werte in enumerate(warten["ramsey"]):
        links.plot(ramsey_ns, werte, color=BLAU, marker="o", markersize=3.5, linewidth=0.7, alpha=0.6,
                   label="gemessen, je Lauf" if i == 0 else None)
    links.set_ylim(-1.1, 1.3)
    _achse(links, "Kurz warten: ⟨X⟩ bleibt bei 1, also kein Frequenzversatz", "Wartezeit in ns", "⟨X⟩ auf dem 13C-Qubit")
    links.legend(frameon=False, fontsize=8.5, loc="lower left")
    rng = np.random.default_rng(1)
    for werte, farbe, name, versatz in ((warten["plain"][1:], ORANGE, "ohne Echo-Puls", -0.35),
                                        (warten["echoed"][1:], BLAU, "mit einem Echo-Puls", 0.35)):
        for k, zeit in enumerate(idle_us):
            rechts.scatter(zeit + versatz + rng.uniform(-0.15, 0.15, len(werte)), werte[:, k], color=farbe, s=16, alpha=0.75,
                           label=name if k == 0 else None)
    for werte, name in ((warten["plain"][0], "11-24, ohne"), (warten["echoed"][0], "11-24, mit")):
        rechts.scatter(idle_us, werte, color=TINTE, marker="x" if "ohne" in name else "+", s=42, label=f"alte Kalibrierung ({name})")
    fein = np.linspace(0, 22, 100)
    steigung = -1 / kohaerenz["t2_us"]
    achsenabschnitt = np.log(kohaerenz["mean"]).mean() - steigung * np.mean(idle_us)
    rechts.plot(fein, np.exp(achsenabschnitt + steigung * fein), color=BLAU, linewidth=1.0, alpha=0.7)
    rechts.axhline(0, color=TINTE, linewidth=0.8)
    rechts.set_xticks(list(idle_us)), rechts.set_ylim(-0.6, 1.55)
    _achse(rechts, f"Lang warten: der Echo-Puls rettet die Phase (Zerfallszeit etwa {kohaerenz['t2_us']:.0f} µs)",
           "Wartezeit in µs", "⟨X⟩")
    rechts.legend(frameon=False, fontsize=8, loc="upper center", ncol=2)
    plt.tight_layout(), plt.show()


def scan_figure(tabelle):
    """Gemessenes OTOC / Echo gegen den idealen Wert derselben Schaltkreise, für jede Lage des Butterfly."""
    fig, achsen = plt.subplots(1, 2, figsize=(12.5, 4.0))
    for ax, (schritte, teil) in zip(achsen, tabelle.groupby("Schritte")):
        grenzen = [min(teil["ideal"].min(), teil["OTOC / Echo"].min()) - 0.08, 1.06]
        ax.plot(grenzen, grenzen, color=GRAU, linewidth=1.0, linestyle="--", label="wie berechnet")
        ax.plot(grenzen, [1, 1], color=GRAU, linewidth=0.8, linestyle=":", label="Butterfly ohne Wirkung")
        for (lauf, gruppe), farbe in zip(teil.groupby("Lauf (UTC)"), (BLAU, ORANGE)):
            ax.errorbar(gruppe["ideal"], gruppe["OTOC / Echo"], yerr=gruppe["±"], color=farbe, marker="o", markersize=4.5,
                        linestyle="none", capsize=2, label=f"Lauf {lauf}")
        erster = teil[teil["Lauf (UTC)"] == teil["Lauf (UTC)"].iloc[0]]
        for _, zeile in erster.iterrows():
            if zeile["Butterfly auf"] == "H1":
                ax.annotate("Butterfly auf H1", (zeile["ideal"], zeile["OTOC / Echo"]), textcoords="offset points",
                            xytext=(10, -4), fontsize=8.5, color=TINTE)
        _achse(ax, f"{schritte} Trotter-Schritt{'e' if schritte > 1 else ''}", "OTOC / Echo ideal (Simulator, dieselben Schaltkreise)",
               "OTOC / Echo gemessen")
        ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    fig.suptitle("Scan: derselbe Butterfly auf je einem Proton und auf der Methylgruppe", fontsize=11, color=TINTE, x=0.02,
                 ha="left")
    plt.tight_layout(), plt.show()


def tomo_figure(tabelle):
    """Abweichungen der 29 Tauschgatter vom idealen fSim-Gatter, Gatter für Gatter."""
    teil = tabelle[tabelle["θ Ziel"] > 0].reset_index(drop=True)
    fig, achsen = plt.subplots(1, 3, figsize=(13.5, 3.8), sharex=True)
    x = np.arange(len(teil))
    wechsel = [i - 0.5 for i in range(1, len(teil)) if teil["Paar"][i] != teil["Paar"][i - 1]]
    for ax, spalten, titel in ((achsen[0], (("θ − Ziel", BLAU, "o"),), "Tauschwinkel θ − Ziel"),
                               (achsen[1], (("φ − Ziel", ORANGE, "o"),), "bedingter Phasenwinkel φ − Ziel"),
                               (achsen[2], (("gemeinsame Phase", BLAU, "o"), ("gegenläufige Phase", GRUEN, "s")),
                                "Phasen der wechselnden Amplituden")):
        for spalte, farbe, marker in spalten:
            ax.scatter(x, teil[spalte], color=farbe, marker=marker, s=22, zorder=3, label=spalte)
        ax.axhline(0, color=GRAU, linewidth=0.9, linestyle="--")
        for w in wechsel:
            ax.axvline(w, color=HELL, linewidth=0.9)
        mitten = [np.mean(x[teil["Paar"] == p]) for p in teil["Paar"].unique()]
        ax.set_xticks(mitten, teil["Paar"].unique(), fontsize=7.5, rotation=45, ha="right")
        _achse(ax, titel, "", "Einheiten von π" if ax is achsen[0] else "")
        ax.grid(False, axis="x")
    achsen[2].legend(frameon=False, fontsize=8.3, loc="upper right")
    fig.suptitle("Jedes kalibrierte Tauschgatter einzeln vermessen (je Paar mehrere Winkel)", fontsize=11, color=TINTE, x=0.02,
                 ha="left")
    plt.tight_layout(), plt.show()


def layers_figure(tabelle, paare):
    """Links: Größe der Phasen und der Kontrast, den sie in der Rechnung lassen. Rechts: Rechnung gegen Messung."""
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(12.5, 3.9), gridspec_kw={"width_ratios": [1.2, 1]})
    links.scatter(tabelle["gemeinsame Phase rms"], 100 * tabelle["Rechnung: Anteil bei 2 Schritten"], color=BLAU, s=30,
                  label="2 Schritte")
    links.scatter(tabelle["gemeinsame Phase rms"], 100 * tabelle["bei 3 Schritten"], color=GRUEN, marker="s", s=26,
                  label="3 Schritte")
    links.axhline(0, color=TINTE, linewidth=0.8)
    _achse(links, "Rechnung: je größer die gemessenen Phasen, desto weniger Kontrast bleibt",
           "gemeinsame Phase der Tauschgatter, rms in Einheiten von π", "Anteil am idealen Kontrast in %")
    links.legend(frameon=False, fontsize=8.5)
    rechts.plot([-10, 105], [-10, 105], color=GRAU, linewidth=1.0, linestyle="--", label="Rechnung = Messung")
    rechts.errorbar(100 * paare["Rechnung"], 100 * paare["gemessen"], yerr=100 * paare["±"], color=ORANGE, marker="o",
                    markersize=5, linestyle="none", capsize=2, label="ein Block und die nächste Lagen-Messung")
    rechts.set_xlim(-12, 105), rechts.set_ylim(-12, 105)
    _achse(rechts, "2 Schritte: Sagt die Rechnung den Block daneben voraus?", "Rechnung mit den gemessenen Phasen in %",
           "gemessen auf dem Prozessor in %")
    rechts.legend(frameon=False, fontsize=8.5, loc="upper left")
    plt.tight_layout(), plt.show()


def h1_figure(zustaende, gruppen, schritte=2):
    """Echo jedes Anfangszustands, getrennt nach dem Anfangsbit von H1, für die gewählten Gruppen von Läufen."""
    fig, achsen = plt.subplots(1, len(gruppen), figsize=(4.2 * len(gruppen), 3.7), sharey=True)
    rng = np.random.default_rng(2)
    for ax, name in zip(np.atleast_1d(achsen), gruppen):
        echo, bit = zustaende[(name, schritte)]
        for wert, farbe in ((0, BLAU), (1, ORANGE)):
            y = echo[bit == wert]
            ax.scatter(wert + rng.uniform(-0.16, 0.16, len(y)), y, color=farbe, s=14, alpha=0.7)
            ax.plot([wert - 0.28, wert + 0.28], [y.mean()] * 2, color=TINTE, linewidth=2)
            ax.annotate(f"{y.mean():.2f}", (wert + 0.3, y.mean()), fontsize=8.5, va="center", color=TINTE)
        ax.set_xticks([0, 1], ["H1 = 0", "H1 = 1"]), ax.set_xlim(-0.5, 1.7)
        _achse(ax, name, "", "Echo je Anfangszustand" if ax is np.atleast_1d(achsen)[0] else "")
        ax.grid(False, axis="x")
    fig.suptitle(f"Echo bei {schritte} Schritten nach dem Anfangsbit von H1 (Strich: Mittel)", fontsize=11, color=TINTE, x=0.02,
                 ha="left")
    plt.tight_layout(), plt.show()
