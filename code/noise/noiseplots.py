"""Notebook noise: Abbildungen (Kanäle auf der Bloch-Kugel, Fehlerwachstum, Trajektorien, Modell gegen Gerät,
Twirling, Bezug auf das Echo, Extrapolation, Drift).

Farben: Blau = Modell bzw. erste Wahl, Orange = Gerät bzw. Vergleich, Grün = Gerät mit Twirl, Grau gestrichelt =
ideal oder Hilfslinie.
"""
import matplotlib.pyplot as plt
import numpy as np

import channels

BLAU, ORANGE, GRUEN, TINTE, GRAU = "#257de0", "#f47230", "#00b894", "#1a2028", "#56616f"
HELL = "#d9dee4"


def _achse(ax, titel, x, y):
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
    ax.set_xlabel(x), ax.set_ylabel(y)
    ax.grid(True, color=HELL, linewidth=0.6)
    ax.set_axisbelow(True)
    for seite in ("top", "right"):
        ax.spines[seite].set_visible(False)


def channel_figure(kanaele):
    """Schnitt durch die Bloch-Kugel (x-z-Ebene) für jeden Kanal: gestrichelt die reinen Zustände davor, blau das
    Bild danach. Pfeile zeigen, wohin die Zustände 0 (oben), 1 (unten) und + (rechts) wandern."""
    winkel = np.linspace(0, 2 * np.pi, 240)
    kreis = np.array([np.sin(winkel), np.zeros_like(winkel), np.cos(winkel)])
    fig, achsen = plt.subplots(1, len(kanaele), figsize=(13, 3.7))
    for ax, (name, kraus) in zip(achsen, kanaele.items()):
        m, c = channels.bloch_map(kraus)
        bild = m @ kreis + c[:, None]
        ax.plot(kreis[0], kreis[2], color=GRAU, linewidth=1.0, linestyle="--")
        ax.fill(bild[0], bild[2], color=BLAU, alpha=0.22)
        ax.plot(bild[0], bild[2], color=BLAU, linewidth=1.7)
        for start in ((0, 0, 1), (0, 0, -1), (1, 0, 0)):
            ziel = m @ np.array(start) + c
            if np.hypot(ziel[0] - start[0], ziel[2] - start[2]) > 0.03:
                ax.annotate("", xy=(ziel[0], ziel[2]), xytext=(start[0], start[2]),
                            arrowprops=dict(arrowstyle="->", color=ORANGE, linewidth=1.5))
        ax.text(0, 1.1, "0", ha="center", fontsize=9, color=TINTE)
        ax.text(0, -1.24, "1", ha="center", fontsize=9, color=TINTE)
        ax.text(1.1, -0.04, "+", ha="center", fontsize=9, color=TINTE)
        ax.set_aspect("equal")
        ax.set_xlim(-1.35, 1.35), ax.set_ylim(-1.35, 1.35)
        ax.set_xticks([-1, 0, 1]), ax.set_yticks([-1, 0, 1])
        _achse(ax, name, "x", "z" if ax is achsen[0] else "")
    plt.tight_layout()
    plt.show()


def growth_figure(wachstum, r):
    """Mittlerer Fehler nach n gleichen Gattern, kohärent gegen stochastisch, mit den Geraden n r und n^2 r."""
    n = wachstum.index.values
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    ax.loglog(n, 100 * r * n ** 2, color=GRAU, linewidth=1.0, linestyle=":", label="n² mal Fehler eines Gatters")
    ax.loglog(n, 100 * r * n, color=GRAU, linewidth=1.0, linestyle="--", label="n mal Fehler eines Gatters")
    ax.loglog(n, 100 * wachstum["kohärent"], "s-", color=ORANGE, linewidth=1.7, markersize=5, label="kohärent")
    ax.loglog(n, 100 * wachstum["stochastisch"], "o-", color=BLAU, linewidth=1.7, markersize=5, label="stochastisch")
    ax.set_ylim(0.05, 100)
    _achse(ax, f"Zwei Fehler mit {100 * r:.1f} % je Gatter".replace(".", ","), "Zahl der Gatter n", "mittlerer Fehler (%)")
    ax.legend(frameon=False, fontsize=8.5)
    plt.tight_layout()
    plt.show()


def trajectory_figure(werte, exakt):
    """Links: laufendes Mittel über die Trajektorien gegen ihre Zahl, mit dem Band exakt ± Streuung / Wurzel aus
    der Zahl. Rechts: Verteilung von <Z_0> über die einzelnen Trajektorien."""
    zahl = np.arange(1, len(werte) + 1)
    band = werte.std(ddof=1) / np.sqrt(zahl)
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 3.9))
    a.fill_between(zahl, exakt - band, exakt + band, color=HELL, label="exakt ± Streuung / √Zahl")
    a.semilogx(zahl, np.cumsum(werte) / zahl, color=BLAU, linewidth=1.5, label="Mittel über die Trajektorien")
    a.axhline(exakt, color=TINTE, linewidth=1.0, label="Dichtematrix (exakt)")
    a.set_xlim(10, len(werte)), a.set_ylim(exakt - 0.2, exakt + 0.2)
    _achse(a, "Das Mittel nähert sich dem exakten Wert", "Zahl der Trajektorien", "⟨Z₀⟩")
    a.legend(frameon=False, fontsize=8.5, loc="lower right")
    b.hist(werte, bins=40, range=(-1, 1), color=BLAU, alpha=0.85)
    b.set_yscale("log")
    _achse(b, "Die meisten Trajektorien haben keinen Fehler", "⟨Z₀⟩ einer Trajektorie", "Zahl der Trajektorien")
    plt.tight_layout()
    plt.show()


def model_figure(vergleich):
    """Links: Echo gegen Tiefe, Modell und Messung am Gerät. Rechts: Abweichung in Einheiten des statistischen
    Fehlers der Messung."""
    tiefe = vergleich.index.values
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 3.9))
    a.axhline(1, color=GRAU, linewidth=1.0, linestyle="--", label="ohne Fehler")
    a.plot(tiefe, vergleich["Modell"], "o-", color=BLAU, linewidth=1.7, markersize=5, label="Modell aus den Kalibrierdaten")
    a.errorbar(tiefe, vergleich["Gerät"], yerr=vergleich["±"], fmt="s", color=ORANGE, markersize=5, capsize=3,
               label="Gerät, gemessen")
    a.set_ylim(0.5, 1.03), a.set_xticks(tiefe)
    _achse(a, "Echo: Modell gegen Gerät", "Tiefe (Lagen bis zur Mitte)", "⟨Z₀⟩")
    a.legend(frameon=False, fontsize=8.5, loc="lower left")
    b.axhspan(-2, 2, color=HELL, label="±2 σ")
    b.bar(tiefe, vergleich["Abweichung (σ)"], width=1.1, color=ORANGE)
    b.set_xticks(tiefe)
    _achse(b, "Abweichung des Geräts vom Modell", "Tiefe (Lagen bis zur Mitte)", "Abweichung (σ der Messung)")
    b.legend(frameon=False, fontsize=8.5, loc="lower left")
    plt.tight_layout()
    plt.show()


def twirl_figure(vor, nach, vergleich, twirl):
    """Links und Mitte: Pauli-Transfer-Matrix des CZ-Fehlers minus Identität, vor und nach dem Twirl (rot und
    blau: Einträge neben der Diagonale mischen Paulis). Rechts: Echo gegen Tiefe für Modell, Gerät und Gerät mit
    Twirl."""
    namen = list(channels.paulis(2))
    grenze = abs(vor - np.eye(16)).max()
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.5, 4.1), gridspec_kw={"width_ratios": [1, 1, 1.3]},
                                  constrained_layout=True)
    for ax, r, titel in ((a, vor, "Fehler des CZ vor dem Twirl"), (b, nach, "… und im Mittel über alle Twirls")):
        bild = ax.imshow(r - np.eye(16), cmap="RdBu", vmin=-grenze, vmax=grenze)
        ax.set_xticks(range(16), namen, rotation=90, fontsize=6.5)
        ax.set_yticks(range(16), namen, fontsize=6.5)
        ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
    fig.colorbar(bild, ax=[a, b], shrink=0.75, pad=0.02, label="Pauli-Transfer-Matrix minus Identität")
    tiefe = vergleich.index.values
    c.plot(tiefe, vergleich["Modell"], "o-", color=BLAU, linewidth=1.7, markersize=5, label="Modell")
    c.plot(tiefe, vergleich["Gerät ohne Schussrauschen"], "s--", color=ORANGE, linewidth=1.2, markersize=5, label="Gerät")
    c.errorbar(tiefe, twirl["Gerät mit Twirl"], yerr=twirl["±"], fmt="D", color=GRUEN, markersize=5, capsize=3,
               label=f"Gerät mit Twirl (Mittel über die Fassungen)")
    c.set_ylim(0.5, 1.03), c.set_xticks(tiefe)
    _achse(c, "Echo: Mit Twirl trifft das Modell", "Tiefe (Lagen bis zur Mitte)", "⟨Z₀⟩")
    c.legend(frameon=False, fontsize=8.5, loc="lower left")
    plt.show()


def rescale_figure(profil):
    """Je Gerät ein Feld: OTOC gegen die Lage des Butterfly, ideal, roh und geteilt durch das Echo."""
    namen = list(dict.fromkeys(spalte.split(",")[0] for spalte in profil.columns if spalte != "ideal"))
    lage = profil.index.values
    fig, achsen = plt.subplots(1, len(namen), figsize=(13, 3.8), sharey=True)
    for ax, name, farbe in zip(achsen, namen, (BLAU, ORANGE, GRUEN)):
        ax.plot(lage, profil["ideal"], "o-", color=TINTE, linewidth=1.3, markersize=5, label="ohne Fehler")
        ax.plot(lage, profil[f"{name}, roh"], "s:", color=GRAU, linewidth=1.3, markersize=5, label="roh")
        ax.plot(lage, profil[f"{name}, durch Echo"], "D-", color=farbe, linewidth=1.7, markersize=5,
                label="geteilt durch das Echo")
        ax.set_xticks(lage)
        _achse(ax, name, "Butterfly auf Qubit", "OTOC ⟨Z₀⟩" if ax is achsen[0] else "")
        ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    plt.tight_layout()
    plt.show()


def zne_figure(skalen, exakt, tabelle):
    """Links: Echo gegen die Zahl der Wiederholungen für jedes Gerät, mit der Kurve durch die Punkte, verlängert
    bis null (Exponentialkurve, bei negativen Werten Polynom). Rechts: systematische Abweichung und statistischer
    Fehler der Verfahren für die Tabelle `tabelle`."""
    x = np.linspace(0, max(skalen), 120)
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 3.9))
    for (name, werte), farbe, marke, groesse in zip(exakt.items(), (BLAU, ORANGE, GRUEN), "osD", (9, 5, 4)):
        if (werte > 0).all():
            kurve = np.exp(np.polyval(np.polyfit(skalen, np.log(werte), 1), x))
        else:
            kurve = np.polyval(np.polyfit(skalen, werte, len(skalen) - 1), x)
        a.plot(x, kurve, color=farbe, linewidth=1.0, linestyle="--")
        a.plot(skalen, werte, marke, color=farbe, markersize=groesse, markerfacecolor="none" if marke == "o" else farbe,
               label=name)
    a.plot(0, 1, "*", color=TINTE, markersize=11, label="ohne Fehler")
    a.set_xticks([0, *skalen]), a.set_ylim(-0.15, 1.35)
    _achse(a, "Das Echo 1-, 3-, 5-mal hintereinander", "Wiederholungen (Stärke des Rauschens)", "⟨Z₀⟩")
    a.legend(frameon=False, fontsize=8.5, loc="upper right")
    lage = np.arange(len(tabelle))
    b.bar(lage - 0.2, abs(tabelle["Bias"]), width=0.38, color=BLAU, label="systematische Abweichung (Betrag)")
    b.bar(lage + 0.2, tabelle["statistischer Fehler"], width=0.38, color=ORANGE, label="statistischer Fehler")
    b.set_xticks(lage, [name.replace(" durch", "\ndurch") for name in tabelle.index], fontsize=8.5)
    b.set_yscale("log")
    _achse(b, "Gerät mit Twirl: Was die Korrektur bringt und kostet", "", "Fehler von ⟨Z₀⟩")
    b.legend(frameon=False, fontsize=8.5, loc="upper right")
    plt.tight_layout()
    plt.show()


def drift_figure(beispiel, einzeln, wahr):
    """Links: der wandernde Winkel in einer Sitzung. Mitte: die Blockmittel dieser Sitzung (abwechselnd Echo und
    OTOC) mit dem Fehler aus den Schüssen. Rechts: Verhältnis OTOC / Echo über viele Sitzungen für beide Pläne."""
    block = np.arange(len(beispiel["Winkel"]))
    werte, echo = beispiel["Werte"], beispiel["Echo"]
    fehler = np.sqrt((1 - werte ** 2) / beispiel["shots"])
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.5, 3.8))
    a.axhline(beispiel["Mittel"], color=GRAU, linewidth=1.0, linestyle="--", label="Mittelwert über lange Zeit")
    a.plot(block, beispiel["Winkel"], color=TINTE, linewidth=1.5)
    _achse(a, "Eine Sitzung: Der Winkel wandert", "Block", "kohärenter Winkel des CZ (rad)")
    a.legend(frameon=False, fontsize=8.5, loc="lower right")
    b.errorbar(block[echo], werte[echo], yerr=fehler[echo], fmt="o", color=BLAU, markersize=4, capsize=2, label="Echo")
    b.errorbar(block[~echo], werte[~echo], yerr=fehler[~echo], fmt="s", color=ORANGE, markersize=4, capsize=2, label="OTOC")
    _achse(b, "Dieselbe Sitzung: Blockmittel", "Block", "⟨Z₀⟩")
    b.legend(frameon=False, fontsize=8.5, loc="center right")
    alle = np.concatenate(list(einzeln.values()))
    grenzen = (np.quantile(alle, 0.002), np.quantile(alle, 0.998))
    c.hist(einzeln["nacheinander"], bins=50, range=grenzen, color=ORANGE, alpha=0.6, label="nacheinander")
    c.hist(einzeln["abwechselnd"], bins=50, range=grenzen, color=BLAU, alpha=0.75, label="abwechselnd")
    c.axvline(wahr, color=TINTE, linewidth=1.2)
    c.set_ylim(0, c.get_ylim()[1] * 1.2)
    _achse(c, "Verhältnis OTOC / Echo über viele Sitzungen", "gemessenes Verhältnis", "Zahl der Sitzungen")
    c.legend(frameon=False, fontsize=8.5, loc="upper left")
    plt.tight_layout()
    plt.show()
