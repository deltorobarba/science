"""Notebook qubits: Abbildungen (Karte eines Chips, Ketten, Zerfallskurven, Umkehrpulse, Auslesen, Gatterfehler).

Farben: Blau = Messung auf dem IBM-Prozessor (Simulation oder Hardware), Orange = Wert aus den Kalibrierdaten bzw.
Vorhersage, Grün = Google Willow, Grau gestrichelt = Rechnung ohne Fehler.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection

BLAU, ORANGE, GRUEN, TINTE, GRAU = "#257de0", "#f47230", "#00b894", "#1a2028", "#56616f"


def _achse(ax, titel, x, y):
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
    ax.set_xlabel(x), ax.set_ylabel(y)
    ax.grid(True, color="#d9dee4", linewidth=0.6)
    ax.set_axisbelow(True)
    for seite in ("top", "right"):
        ax.spines[seite].set_visible(False)


def chip_map(chip, chain=None):
    """Karte eines Chips: Punkte = Qubits (Farbe T1), Linien = Kopplungen (Farbe Fehler eines Zyklus mit
    Zwei-Qubit-Gatter). chain: Liste von Qubits, die als Kette hervorgehoben werden."""
    q, p = chip.qubits, chip.pairs
    breite = 1.2 + 0.5 * (q.x.max() - q.x.min() + 1)
    hoehe = 1.0 + 0.5 * (q.y.max() - q.y.min() + 1)
    fig, ax = plt.subplots(figsize=(min(breite, 11) + 2.2, min(hoehe, 8.5)))
    strecken = [[(q.x[a], q.y[a]), (q.x[b], q.y[b])] for a, b in zip(p.a, p.b)]
    e2 = 100 * p.e2q.values
    linien = LineCollection(strecken, array=np.nan_to_num(e2, nan=np.nanmax(e2)), cmap="Oranges", linewidths=3.2,
                            clim=(0, np.nanpercentile(e2, 95)), zorder=1)
    ax.add_collection(linien)
    punkte = ax.scatter(q.x, q.y, c=q.T1_us, cmap="Blues", s=130, edgecolors="white", linewidths=1.2, zorder=2,
                        vmin=0, vmax=np.nanpercentile(q.T1_us, 98))
    if chain is not None:
        ax.plot(q.x[chain], q.y[chain], color=TINTE, linewidth=1.6, zorder=3)
        ax.scatter(q.x[chain], q.y[chain], s=190, facecolors="none", edgecolors=TINTE, linewidths=1.8, zorder=4)
        ax.annotate("beste Kette", (q.x[chain[0]], q.y[chain[0]]), xytext=(0, 11), textcoords="offset points",
                    ha="center", fontsize=9, color=TINTE)
    ax.set_aspect("equal"), ax.axis("off")
    ax.set_title(f"{chip.name}, Kalibrierung vom {chip.date}: {len(q)} Qubits, {int(p.e2q.notna().sum())} Kopplungen",
                 fontsize=10.5, color=TINTE, loc="left")
    plt.colorbar(punkte, ax=ax, shrink=0.7, pad=0.02, label="T1 je Qubit (µs)")
    plt.colorbar(linien, ax=ax, shrink=0.7, pad=0.02, label=f"Fehler eines {chip.gate2q}-Zyklus je Kopplung (%)")
    plt.show()


def chain_figure(verteilungen, auswahl, n):
    """Links: Verteilung der vorhergesagten Erfolgswahrscheinlichkeit aller Ketten je Chip.
    Rechts: Vorhersage gegen Messung für die ausgewählten Ketten.
    verteilungen: {Name: (Array, Farbe)}; auswahl: {Name: (Vorhersage, Messung)}."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 3.7), gridspec_kw={"width_ratios": [1.5, 1]})
    alle = np.concatenate([v for v, _ in verteilungen.values()])
    kanten = np.linspace(max(0.5, alle.min()), alle.max(), 45)
    for name, (v, farbe) in verteilungen.items():
        a.hist(v, bins=kanten, weights=np.full(len(v), 100 / len(v)), color=farbe, alpha=0.55,
               label=f"{name}: " + f"{len(v):,}".replace(",", " ") + " Ketten")
    _achse(a, f"Alle Ketten aus {n} Qubits: Vorhersage aus den Kalibrierdaten",
           "vorhergesagter Anteil richtiger Ergebnisse", "Anteil der Ketten (%)")
    a.legend(frameon=False, fontsize=9, loc="upper left")
    namen = list(auswahl)
    x = np.arange(len(namen))
    b.bar(x - 0.2, [auswahl[k][0] for k in namen], 0.38, color=ORANGE, label="Vorhersage")
    b.bar(x + 0.2, [auswahl[k][1] for k in namen], 0.38, color=BLAU, label="Messung")
    for i, k in enumerate(namen):
        for dx, wert in ((-0.2, auswahl[k][0]), (0.2, auswahl[k][1])):
            b.text(i + dx, wert + 0.015, f"{wert:.3f}", ha="center", fontsize=9, color=TINTE)
    b.set_xticks(x, namen), b.set_ylim(0, 1.3), b.set_yticks(np.arange(0, 1.01, 0.2))
    _achse(b, "GHZ-Zustand auf zwei Ketten des IBM-Prozessors", "", "Anteil richtiger Ergebnisse")
    b.legend(frameon=False, fontsize=9, loc="upper right", ncol=2)
    plt.tight_layout(), plt.show()


def decay_figure(delays, p_t1, p_echo, fits_t1, fits_echo, cal_t1, cal_t2, qubits):
    """Links und Mitte: Zerfallskurven des ersten Qubits mit Fit. Rechts: gemessene gegen kalibrierte Werte."""
    t = np.asarray(delays) * 1e6
    fein = np.linspace(0, t[-1], 200)
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(12.5, 3.7))
    for ax, y, fit, name in ((a, p_t1[:, 0], fits_t1[0], "T1"), (b, p_echo[:, 0], fits_echo[0], "T2")):
        ax.plot(t, y, "o", color=BLAU, markersize=5, label="Messung")
        ax.plot(fein, fit[3] + fit[2] * np.exp(-fein / (fit[0] * 1e6)), color=BLAU, linewidth=1.6,
                label=f"Fit: {name} = {fit[0] * 1e6:.0f} ± {fit[1] * 1e6:.0f} µs")
        ax.set_ylim(-0.03, 1.03), ax.legend(frameon=False, fontsize=9, loc="upper right" if name == "T1" else "upper left")
    _achse(a, f"Qubit {qubits[0]}: Zerfall nach einem X", "Wartezeit (µs)", "Anteil der 1")
    _achse(b, f"Qubit {qubits[0]}: Echo", "Wartezeit (µs)", "Anteil der 1")
    for fits, cal, voll, name in ((fits_t1, cal_t1, True, "T1"), (fits_echo, cal_t2, False, "T2")):
        c.errorbar(np.asarray(cal), [f[0] * 1e6 for f in fits], yerr=[f[1] * 1e6 for f in fits], fmt="o", color=BLAU,
                   markersize=6, markerfacecolor=BLAU if voll else "white", capsize=2, linewidth=1, label=name)
    grenze = 1.25 * max(np.max(cal_t1), np.max(cal_t2))
    c.plot([0, grenze], [0, grenze], "--", color=GRAU, linewidth=1, label="gleich")
    c.set_xlim(0, grenze), c.set_ylim(0, grenze), c.legend(frameon=False, fontsize=9, loc="upper left")
    _achse(c, f"Alle {len(qubits)} Qubits: nachgemessen gegen Kalibrierdaten", "Kalibrierdaten (µs)", "nachgemessen (µs)")
    plt.tight_layout(), plt.show()


def dephasing_figure(t_modell, modell, t_mess, messung, shots, quelle):
    """Links: Vorzeichen, mit dem die Frequenzabweichung zur Phase beiträgt. Mitte: Kontrast im Modell mit langsamem
    Rauschen. Rechts: Kontrast auf dem Prozessor mit statistischem Fehler. modell, messung: {Umkehrpulse: Array}."""
    farben = dict(zip(sorted(modell), (BLAU, ORANGE, GRUEN)))
    name = lambda pulse: {0: "Ramsey (kein Puls)", 1: "Echo (1 Puls)"}.get(pulse, f"CPMG ({pulse} Pulse)")
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(12.5, 3.7), gridspec_kw={"width_ratios": [0.9, 1, 1]})
    x = np.linspace(0, 1, 2000)
    for i, pulse in enumerate(sorted(modell)):
        stellen = (np.arange(pulse) + 0.5) / pulse if pulse else np.array([])
        a.plot(x, 0.3 * (-1.0) ** np.searchsorted(stellen, x) - 1.3 * i, color=farben[pulse], linewidth=1.6)
        a.text(0, -1.3 * i + 0.45, name(pulse), fontsize=9, color=TINTE)
    a.set_yticks([]), a.set_xticks([0, 0.5, 1], ["0", "t/2", "t"]), a.set_ylim(-3.1, 0.85)
    _achse(a, "Vorzeichen der Phase: +1 oben, −1 unten", "Zeit", "")
    a.grid(False)
    for pulse in sorted(modell):
        b.plot(np.asarray(t_modell) * 1e6, modell[pulse], "o-", color=farben[pulse], markersize=4, linewidth=1.6,
               label=name(pulse))
    for pulse in sorted(messung):
        k = np.asarray(messung[pulse])
        fehler = np.sqrt(np.clip(1 - k ** 2, 0, 1) / shots)            # Standardfehler des Kontrasts 2 p - 1
        c.errorbar(np.asarray(t_mess) * 1e6, k, yerr=fehler, fmt="o-", color=farben[pulse], markersize=4, linewidth=1.6,
                   capsize=2, label=name(pulse))
    for ax, titel in ((b, "Modell: langsam schwankende Frequenz"), (c, f"IBM-Prozessor ({quelle})")):
        ax.set_ylim(-0.08, 1.05)
        _achse(ax, titel, "Wartezeit t (µs)", "Kontrast")
    c.legend(frameon=False, fontsize=9, loc="lower left")
    plt.tight_layout(), plt.show()


def readout_figure(qubits, p01, p10, cal01, cal10, erfolg):
    """Links: Auslesefehler je Qubit in beiden Richtungen, gemessen (Balken) und aus den Kalibrierdaten (Striche).
    Rechts: Anteil richtiger GHZ-Ergebnisse vor und nach der Korrektur. erfolg: {Name: Wert}."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 3.7), gridspec_kw={"width_ratios": [2, 1]})
    x = np.arange(len(qubits))
    a.bar(x - 0.2, 100 * np.asarray(p01), 0.38, color=BLAU, label="0 präpariert, 1 gelesen")
    a.bar(x + 0.2, 100 * np.asarray(p10), 0.38, color=GRUEN, label="1 präpariert, 0 gelesen")
    a.plot(x - 0.2, 100 * np.asarray(cal01), "_", color=TINTE, markersize=13, markeredgewidth=1.8, label="Kalibrierdaten")
    a.plot(x + 0.2, 100 * np.asarray(cal10), "_", color=TINTE, markersize=13, markeredgewidth=1.8)
    a.set_xticks(x, [str(q) for q in qubits])
    a.set_ylim(0, 1.45 * 100 * max(np.max(p01), np.max(p10), np.max(cal01), np.max(cal10)))
    _achse(a, "Auslesefehler je Qubit der Kette", "Qubit", "Fehler (%)")
    a.legend(frameon=False, fontsize=9, loc="upper left", ncol=3)
    namen = list(erfolg)
    b.bar(namen, [erfolg[k] for k in namen], 0.55, color=[BLAU, BLAU, ORANGE][:len(namen)])
    for i, k in enumerate(namen):
        b.text(i, erfolg[k] + 0.015, f"{erfolg[k]:.3f}", ha="center", fontsize=9, color=TINTE)
    b.set_ylim(0, 1.15), b.set_yticks(np.arange(0, 1.01, 0.2))
    _achse(b, "GHZ: Anteil richtiger Ergebnisse", "", "")
    plt.tight_layout(), plt.show()


def rb_figure(lengths, survival, fit, qubit):
    """Randomized Benchmarking: jede Zufallsfolge als kleiner Punkt, Mittel je Länge, Fit a * p^m + 1/2."""
    m = np.asarray(lengths, float)
    fig, ax = plt.subplots(figsize=(7.4, 3.7))
    ax.plot(np.repeat(m, survival.shape[1]), survival.ravel(), ".", color=BLAU, alpha=0.3, markersize=5,
            label="einzelne Zufallsfolgen")
    ax.plot(m, survival.mean(axis=1), "o", color=BLAU, markersize=6, label="Mittel je Länge")
    fein = np.linspace(0, m.max(), 300)
    ax.plot(fein, fit[2] * fit[3] ** fein + 0.5, color=BLAU, linewidth=1.6,
            label=f"Fit: Fehler je Clifford-Gatter {100 * fit[0]:.4f} ± {100 * fit[1]:.4f} %")
    ax.axhline(0.5, color=GRAU, linestyle="--", linewidth=1)
    ax.text(0, 0.46, "Endwert 1/2: reiner Zufall", fontsize=9, color=GRAU)
    ax.set_ylim(0.4, 1.03), ax.legend(frameon=False, fontsize=9)
    _achse(ax, f"Qubit {qubit}: Randomized Benchmarking", "Zahl der Clifford-Gatter m", "Anteil der 0 (richtig)")
    plt.tight_layout(), plt.show()


def rotation_figure(counts, p_fehler, fit, p_ohne, epsilon, gerade):
    """Wiederholtes Gatter: mit eingebautem Winkelfehler (Punkte und Fit aus fit_rotation) und ohne (Punkte und
    Gerade), dazu die Kurve für zufällige Fehler derselben Größe je Gatter."""
    n = 2 * np.asarray(counts, float)
    fein = np.linspace(0, n.max(), 400)
    eps, _, a, b, kappa = fit
    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    ax.plot(n, p_fehler, "o", color=BLAU, markersize=5, label=f"Gatter mit Winkelfehler {1000 * epsilon:.0f} mrad, mit Fit")
    ax.plot(fein, b + a * (1 - np.exp(-fein / 2 / kappa) * np.cos(fein * eps)) / 2, color=BLAU, linewidth=1.6)
    ax.plot(n, p_ohne, "o", color=ORANGE, markersize=5, markerfacecolor="white", label="Gatter ohne Winkelfehler, mit Gerade")
    ax.plot(fein, gerade[1] + gerade[0] * fein, color=ORANGE, linewidth=1.3)
    zufall = (1 - (1 - 2 * np.sin(epsilon / 2) ** 2) ** fein) / 2
    ax.plot(fein, zufall, "--", color=GRAU, linewidth=1.3, label="Rechnung: derselbe Fehler je Gatter, aber zufällig")
    ax.set_ylim(-0.03, 1.5), ax.set_yticks(np.arange(0, 1.01, 0.2)), ax.legend(frameon=False, fontsize=9, loc="upper left")
    _achse(ax, "Ein Winkelfehler addiert sich, ein zufälliger Fehler nicht", "Zahl der Gatter hintereinander",
           "Anteil der 1 (falsch)")
    plt.tight_layout(), plt.show()
