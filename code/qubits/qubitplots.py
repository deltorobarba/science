"""Notebook qubits: Abbildungen (Karte eines Chips, Ketten, Zerfallskurven, Umkehrpulse, Auslesen, Gatterfehler,
3-Qubit-QFT auf Bloch-Kugeln, Verschränkung als Rang, Bloch-Kugel mit den Zuständen auf den Achsen als Bild zur Einführung).

Farben: Blau = Messung auf dem IBM-Prozessor (Simulation oder Hardware), Orange = Wert aus den Kalibrierdaten bzw.
Vorhersage, Grün = Google Willow, Grau gestrichelt = Rechnung ohne Fehler. In der Abbildung zur Verschränkung: Blau = Grundzustand der
Ising-Kette, Orange = Zufallszustand. In der Bloch-Kugel der Einführung: Blau = Zustand, Orange = Polarwinkel θ, Grün = Azimut φ.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D

import entanglement
import qft
from entanglement import de

BLAU, ORANGE, GRUEN, TINTE, GRAU = "#257de0", "#f47230", "#00b894", "#1a2028", "#56616f"
HELL = "#d9dee4"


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


def lattice_figure(chips):
    """Kartenansicht wie auf der Seite von IBM, ein Bild je Chip, alle im selben Maßstab. Kreise: programmierbare
    Qubits, Farbe = Auslesefehler. Quadrate: schaltbare Koppler (Gatter CZ), Farbe = Fehler des Zwei-Qubit-Gatters.
    Feste Kopplungen (Gatter ECR) sind nur Linien in dieser Farbe. Grau: kein Wert in den Kalibrierdaten. Der Ring
    markiert das Qubit mit dem größten Auslesefehler."""
    from matplotlib.colors import ListedColormap, LogNorm
    blau = ListedColormap(plt.get_cmap("Blues")(np.linspace(0.22, 1, 256)))
    orange = ListedColormap(plt.get_cmap("Oranges")(np.linspace(0.22, 1, 256)))
    norm_q, norm_k, leer = LogNorm(0.2, 50), LogNorm(0.05, 20), "#c3c9d1"
    breiten = [c.qubits.x.max() - c.qubits.x.min() + 1.6 for c in chips]
    hoehe = max(c.qubits.y.max() - c.qubits.y.min() for c in chips)
    fig = plt.figure(figsize=(13.5, 6.5))
    raster = fig.add_gridspec(2, len(chips), width_ratios=breiten, height_ratios=[1, 0.035], hspace=0.07, wspace=0.04,
                              left=0.015, right=0.985, top=0.855, bottom=0.085)
    for i, c in enumerate(chips):
        ax = fig.add_subplot(raster[0, i])
        q, p = c.qubits, c.pairs
        lesen, e2 = 100 * (q.p01 + q.p10) / 2, 100 * p.e2q
        ok = e2.notna().values
        xa, ya, xb, yb = q.x[p.a].values, q.y[p.a].values, q.x[p.b].values, q.y[p.b].values
        strecken = np.stack([np.column_stack([xa, ya]), np.column_stack([xb, yb])], axis=1)
        schaltbar = c.gate2q == "CZ"
        if schaltbar:
            ax.add_collection(LineCollection(strecken, colors=leer, linewidths=1.0, zorder=1))
            ax.scatter((xa + xb)[~ok] / 2, (ya + yb)[~ok] / 2, marker="s", s=30, color=leer, zorder=2)
            koppler = ax.scatter((xa + xb)[ok] / 2, (ya + yb)[ok] / 2, c=e2[ok].clip(norm_k.vmin, norm_k.vmax), marker="s",
                                 s=30, cmap=orange, norm=norm_k, zorder=2)
        else:
            ax.add_collection(LineCollection(strecken[~ok], colors=leer, linewidths=3.0, zorder=1))
            koppler = LineCollection(strecken[ok], array=e2[ok].clip(norm_k.vmin, norm_k.vmax).values, cmap=orange,
                                     norm=norm_k, linewidths=3.0, zorder=1)
            ax.add_collection(koppler)
        punkte = ax.scatter(q.x, q.y, c=lesen.clip(norm_q.vmin, norm_q.vmax), cmap=blau, norm=norm_q, s=92,
                            edgecolors="white", linewidths=0.7, zorder=3)
        k = lesen.idxmax()
        ax.scatter(q.x[k], q.y[k], s=210, facecolors="none", edgecolors=TINTE, linewidths=1.5, zorder=4)
        zahl = (f"{len(q)} Qubits + {len(p)} Koppler = {len(q) + len(p)}" if schaltbar
                else f"{len(q)} Qubits, {len(p)} feste Kopplungen")
        ax.set_title(f"{c.name.replace('IBM ', '')}, {c.date}\n{zahl}\nRing: Qubit {k} liest zu {lesen[k]:.0f} % falsch",
                     fontsize=10, color=TINTE, loc="left", linespacing=1.35)
        ax.set_xlim(q.x.min() - 0.8, q.x.max() + 0.8), ax.set_ylim(q.y.max() - hoehe - 0.8, q.y.max() + 0.8)
        ax.set_aspect("equal"), ax.set_anchor("N"), ax.axis("off")
    unten = raster[1, :].subgridspec(1, 2, wspace=0.12)
    for j, (bild, name, marken) in enumerate(((punkte, "Auslesefehler je Qubit (%)", [0.2, 0.5, 1, 2, 5, 10, 20, 50]),
                                              (koppler, "Fehler des Zwei-Qubit-Gatters je Kopplung (%); grau: kein Wert",
                                               [0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20]))):
        leiste = fig.colorbar(bild, cax=fig.add_subplot(unten[0, j]), orientation="horizontal", ticks=marken, format="%g")
        leiste.set_label(name), leiste.ax.minorticks_off()
    fig.suptitle("Drei Chip-Generationen von IBM in der Kartenansicht der Seite: Kreise sind Qubits, Quadrate schaltbare Koppler",
                 fontsize=11.5, color=TINTE, x=0.015, ha="left")
    plt.show()


def _mini_bloch(ax, elev=22, azim=-40):
    """Kompakte Bloch-Kugel für das 3×3-QFT-Raster."""
    u, v = np.linspace(0, 2 * np.pi, 40), np.linspace(0, np.pi, 24)
    ax.plot_surface(np.outer(np.cos(u), np.sin(v)), np.outer(np.sin(u), np.sin(v)), np.outer(np.ones_like(u), np.cos(v)),
                    color="#dce6f2", alpha=0.14, linewidth=0, shade=True, antialiased=True, zorder=0)
    t = np.linspace(0, 2 * np.pi, 140)
    c, s, z0 = np.cos(t), np.sin(t), np.zeros_like(t)
    ax.plot(c, s, z0, color=HELL, linewidth=0.95, zorder=1)
    ax.plot(c, z0, s, color=HELL, linewidth=0.75, linestyle="--", zorder=1)
    ax.plot(z0, c, s, color=HELL, linewidth=0.75, linestyle="--", zorder=1)
    for k in range(3):
        e = np.eye(3)[k]
        ax.plot(*zip(-1.08 * e, 1.08 * e), color="#c4ccd6", linewidth=0.75, zorder=1)
    ax.text(0, 0, 1.24, "|0⟩", color=GRAU, fontsize=7.8, ha="center", va="center", zorder=2)
    ax.text(0, 0, -1.24, "|1⟩", color=GRAU, fontsize=7.8, ha="center", va="center", zorder=2)
    ax.text(1.24, 0, 0, "+x", color=GRAU, fontsize=7.5, ha="center", va="center", zorder=2)
    ax.text(0, 1.24, 0, "+y", color=GRAU, fontsize=7.5, ha="center", va="center", zorder=2)
    ax.set_xlim(-1.14, 1.14), ax.set_ylim(-1.14, 1.14), ax.set_zlim(-1.14, 1.14)
    ax.set_box_aspect((1, 1, 1), zoom=1.36), ax.set_axis_off(), ax.view_init(elev=elev, azim=azim)


def qft_bloch_figure(zustaende=("000", "001", "010")):
    """3×3 Bloch-Kugeln für die 3-Qubit-QFT (vor dem abschließenden Wire-Swap): jede Zeile ein Startzustand, jede
    Spalte ein Qubit. Blau: Hadamard H vom Pol auf den Äquator. Orange: kontrollierte Phasendrehungen CR_k entlang des
    Äquators."""
    n_rows = len(zustaende)
    fig = plt.figure(figsize=(13, 3.35 * n_rows))
    raster = fig.add_gridspec(n_rows, 3, hspace=0.14, wspace=0.04)
    spalten_titel = ("Qubit q₀  (Takt +45° je +1 in x)", "Qubit q₁  (Takt +90° je +1 in x)", "Qubit q₂  (Takt +180° je +1 in x)")
    erste_spalte = []
    for r, bits in enumerate(zustaende):
        pfade = qft.qft_paths(bits)
        for col, pfad in enumerate(pfade):
            ax = fig.add_subplot(raster[r, col], projection="3d", computed_zorder=False)
            if col == 0:
                erste_spalte.append((ax, bits))
            _mini_bloch(ax)
            start = np.array([0.0, 0.0, float(pfad["start_pol"])])
            ax.quiver(0, 0, 0, *start, color=TINTE, linewidth=1.3, alpha=0.38, linestyle="--", arrow_length_ratio=0.14, zorder=3)
            ax.scatter(*start, color=TINTE, s=34, depthshade=False, zorder=6)
            ts = np.linspace(0, np.pi / 2, 45)
            sgn = pfad["start_pol"]
            h_arc = np.column_stack([sgn * np.sin(ts), np.zeros_like(ts), sgn * np.cos(ts)]) * 1.03
            ax.plot(*h_arc.T, color=BLAU, linewidth=2.4, solid_capstyle="round", zorder=5)
            ax.quiver(*h_arc[-8], *(h_arc[-1] - h_arc[-8]), color=BLAU, linewidth=2.2, arrow_length_ratio=0.72, zorder=6)
            hat_rot = len(pfad["rotations"]) > 0
            for phi0, phi1, _ in pfad["rotations"]:
                tr = np.linspace(phi0, phi1, 50)
                r_arc = np.column_stack([np.cos(tr), np.sin(tr), np.zeros_like(tr)]) * 1.04
                ax.plot(*r_arc.T, color=ORANGE, linewidth=2.8, solid_capstyle="round", zorder=6)
                ax.quiver(*r_arc[-8], *(r_arc[-1] - r_arc[-8]), color=ORANGE, linewidth=2.6, arrow_length_ratio=0.72, zorder=7)
            phi_end = pfad["phi_end"]
            ende = np.array([np.cos(phi_end), np.sin(phi_end), 0.0])
            end_farbe = ORANGE if hat_rot else BLAU
            ax.quiver(0, 0, 0, *ende, color=end_farbe, linewidth=2.8, arrow_length_ratio=0.14, zorder=7)
            ax.scatter(*ende, color=end_farbe, s=46, depthshade=False, zorder=8)
            deg = int(round(np.degrees(phi_end))) % 360
            ops = "H" + ("" if not hat_rot else " → " + " → ".join(lbl for _, _, lbl in pfad["rotations"]))
            ax.text(0.0, 0.0, -1.52, f"|{pfad['bit']}⟩  ({ops})  →  φ = {deg}°",
                    color=end_farbe, fontsize=8.4, fontweight="bold", ha="center", va="top")
            if r == 0:
                ax.set_title(spalten_titel[col], fontsize=9.8, color=TINTE, loc="center", pad=4)
    griffe = [Line2D([], [], marker="o", linestyle="", color=TINTE, markersize=5.5, label="Startzustand |0⟩ oder |1⟩"),
              Line2D([], [], color=BLAU, linewidth=2.4, label="Hadamard H (Pol → Äquator: 0° oder 180°)"),
              Line2D([], [], color=ORANGE, linewidth=2.8, label="kontrollierte Phase CR_k (Drehung auf dem Äquator)")]
    fig.legend(handles=griffe, loc="lower center", ncol=3, fontsize=8.6, frameon=False, bbox_to_anchor=(0.53, 0.005))
    fig.suptitle("3-Qubit-QFT auf Bloch-Kugeln: Basiszustände bleiben unverschränkt, die Binärzahl x wird zur Äquator-Uhr",
                 fontsize=10.8, color=TINTE, x=0.015, ha="left", y=0.985)
    plt.subplots_adjust(left=0.11, right=0.99, top=0.92, bottom=0.05, hspace=0.18, wspace=0.02)
    for ax, bits in erste_spalte:
        pos = ax.get_position()
        fig.text(0.015, (pos.y0 + pos.y1) / 2, f"Start |{bits}⟩\n(x = {int(bits, 2)})", fontsize=9.8, fontweight="bold",
                 color=TINTE, ha="left", va="center", bbox={"facecolor": "#f4f6f9", "edgecolor": HELL, "linewidth": 0.9, "pad": 4.0})
    plt.show()


def entanglement_figure(feld, fehler, n=12, groessen=(4, 6, 8, 10, 12, 14)):
    """Links drei Zustände von zwei Qubits als 2×2-Matrix der Amplituden mit ihren Schmidt-Zahlen. In der Mitte die
    Schmidt-Zahlen von n Qubits beim Schnitt in der Mitte, rechts der Rang, der für den vorgegebenen Fehler nötig ist."""
    fig = plt.figure(figsize=(13.5, 4.6))
    gs = fig.add_gridspec(2, 5, width_ratios=[0.8, 0.8, 0.8, 1.75, 1.75], height_ratios=[1.35, 1])
    for k, (name, m) in enumerate(entanglement.ZWEI_QUBITS.items()):
        zahlen = entanglement.schmidt(m)
        rang = int(np.sum(zahlen > 1e-12))
        ax = fig.add_subplot(gs[0, k])
        ax.imshow(np.abs(m) > 1e-12, cmap=ListedColormap(["#eef1f4", "#d6e6f9"]), vmin=0, vmax=1)
        for i in range(2):
            for j in range(2):
                ax.text(j, i, de(m[i, j]) if m[i, j] else "0", ha="center", va="center", fontsize=10.5, color=TINTE)
        ax.set_xticks([0, 1], ["0", "1"]), ax.set_yticks([0, 1], ["0", "1"]), ax.xaxis.tick_top(), ax.tick_params(length=0)
        ax.axhline(0.5, color="white", linewidth=1.5), ax.axvline(0.5, color="white", linewidth=1.5)
        for seite in ax.spines.values():
            seite.set_visible(False)
        ax.set_title(name, fontsize=10.5, color=TINTE, loc="left", pad=10)
        if k == 0:
            ax.set_xlabel("Zeile: Qubit 1, Spalte: Qubit 2", fontsize=9, color=GRAU)
        ax = fig.add_subplot(gs[1, k])
        ax.bar([0, 1], zahlen, width=0.55, color=[BLAU, GRUEN])
        for i, z in enumerate(zahlen):
            ax.text(i, z + 0.05, de(z, ".2f"), ha="center", fontsize=9.5, color=TINTE)
        ax.set_ylim(0, 1.28), ax.set_xlim(-0.6, 1.6), ax.set_xticks([]), ax.set_yticks([])
        _achse(ax, "", f"Schmidt-Zahlen: Rang {rang}", "")
        ax.grid(False), ax.spines["left"].set_visible(False)
    ax = fig.add_subplot(gs[:, 3])
    kette, zufall = entanglement.schmidt(entanglement.ising_ground_state(n, feld)), entanglement.schmidt(entanglement.random_state(n))
    nummer = np.arange(1, len(kette) + 1)
    sichtbar = kette > 1e-8
    ax.semilogy(nummer, zufall, "o-", color=ORANGE, markersize=3.5, linewidth=1.2, label="Zufallszustand")
    ax.semilogy(nummer[sichtbar], kette[sichtbar], "o-", color=BLAU, markersize=4.5, linewidth=1.4, label="Grundzustand der Ising-Kette")
    ax.set_ylim(1e-8, 3)
    _achse(ax, f"{n} Qubits, Schnitt in der Mitte", "Nummer der Schmidt-Zahl", "Schmidt-Zahl")
    ax.legend(fontsize=8.5, frameon=False, loc="center right", bbox_to_anchor=(1, 0.62))
    ax = fig.add_subplot(gs[:, 4])
    for zustand, farbe, name in ((entanglement.random_state, ORANGE, "Zufallszustand"),
                                 (lambda m: entanglement.ising_ground_state(m, feld), BLAU, "Grundzustand der Ising-Kette")):
        raenge = [entanglement.needed_rank(entanglement.schmidt(zustand(m)), fehler) for m in groessen]
        ax.semilogy(groessen, raenge, "o-", color=farbe, linewidth=2, label=name, base=2)
        ax.text(groessen[-1], raenge[-1] * 1.22, str(raenge[-1]), color=farbe, fontsize=10.5, fontweight="bold", ha="center")
    ax.set_xticks(groessen), ax.set_ylim(1, 2 ** (groessen[-1] / 2 + 0.9))
    ax.set_yticks([2 ** k for k in range(groessen[-1] // 2 + 1)], [str(2 ** k) for k in range(groessen[-1] // 2 + 1)]), ax.minorticks_off()
    _achse(ax, f"Nötiger Rang für einen Fehler ≤ {de(fehler, 'g')}", "Zahl der Qubits n", "Rang")
    ax.legend(fontsize=8.5, frameon=False, loc="upper left")
    fig.suptitle("Verschränkung als Rang: Ein Produktzustand hat Rang 1; der Grundzustand einer Kette braucht einen kleinen Rang, ein Zufallszustand den vollen",
                 fontsize=11, color=TINTE, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()


# ----- Bild zur Einführung: Bloch-Kugel -----
ACHSENZUSTAENDE = [      # Achse, Richtung, Winkel, Name, Zerlegung in |0⟩ und |1⟩
    ("+z", (0, 0, 1), "θ = 0", "|0⟩", ""),
    ("−z", (0, 0, -1), "θ = π", "|1⟩", ""),
    ("+x", (1, 0, 0), "θ = π/2,  φ = 0", "|+⟩", "(|0⟩ + |1⟩)/√2"),
    ("−x", (-1, 0, 0), "θ = π/2,  φ = π", "|−⟩", "(|0⟩ − |1⟩)/√2"),
    ("+y", (0, 1, 0), "θ = π/2,  φ = π/2", "|+i⟩", "(|0⟩ + i|1⟩)/√2"),
    ("−y", (0, -1, 0), "θ = π/2,  φ = −π/2", "|−i⟩", "(|0⟩ − i|1⟩)/√2"),
]


def _minus(text):
    return text.replace("-", "−")


def _komplex(z):
    """Komplexe Zahl als Text mit Dezimalkomma: 0,87 oder 0,35i oder (0,35 + 0,35i)."""
    if abs(z.imag) < 5e-3:
        return _minus(de(z.real))
    if abs(z.real) < 5e-3:
        return _minus(de(z.imag)) + "i"
    return f"({_minus(de(z.real))} {'+' if z.imag >= 0 else '−'} {de(abs(z.imag))}i)"


def bloch_figure(theta=60, phi=45):
    """Bloch-Kugel mit den sechs Zuständen auf den Achsen und einem Beispielzustand mit Polarwinkel theta und Azimut phi
    (in Grad). Blau: der Zustand |ψ⟩, Orange: θ, Grün: φ. Rechts die Tabelle der Achsenzustände, die Formel und die
    Amplituden und Messwahrscheinlichkeiten des Beispiels."""
    th, ph = np.radians(theta), np.radians(phi)
    psi = np.array([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)])
    a0, a1 = np.cos(th / 2), np.exp(1j * ph) * np.sin(th / 2)
    fig = plt.figure(figsize=(13, 5.8))
    raster = fig.add_gridspec(1, 2, width_ratios=[1.1, 1], wspace=0.0)
    ax = fig.add_subplot(raster[0], projection="3d", computed_zorder=False)
    u, v = np.linspace(0, 2 * np.pi, 60), np.linspace(0, np.pi, 30)
    ax.plot_surface(np.outer(np.cos(u), np.sin(v)), np.outer(np.sin(u), np.sin(v)), np.outer(np.ones_like(u), np.cos(v)),
                    color="#dce6f2", alpha=0.16, linewidth=0, shade=True, antialiased=True, zorder=0)
    radius, winkel = np.meshgrid([0, 1], u)
    ax.plot_surface(radius * np.cos(winkel), radius * np.sin(winkel), np.zeros_like(radius), color="#c4ccd6", alpha=0.35,
                    linewidth=0, shade=False, zorder=1)                                    # Äquatorebene
    t = np.linspace(0, 2 * np.pi, 160)
    c, s, null = np.cos(t), np.sin(t), np.zeros_like(t)
    ax.plot(c, s, null, color=GRAU, linewidth=1.0, zorder=2)
    ax.plot(c, null, s, color=HELL, linewidth=0.8, linestyle="--", zorder=2)
    ax.plot(null, c, s, color=HELL, linewidth=0.8, linestyle="--", zorder=2)
    for k, name in enumerate("xyz"):
        e = np.eye(3)[k]
        ax.plot(*zip(-1.0 * e, 1.0 * e), color="#aab4c0", linewidth=0.9, zorder=2)
        ax.quiver(*e, *(0.3 * e), color=TINTE, linewidth=1.3, arrow_length_ratio=0.34, zorder=3)
        ax.text(*(1.42 * e), name, color=TINTE, fontsize=12, fontweight="bold", ha="center", va="center", zorder=4)
    versatz = {"+z": (0.14, 0.17, 1.09), "−z": (0.14, 0.17, -1.1), "+x": (1.0, 0, -0.18), "−x": (-1.0, 0, 0.17),
               "+y": (0, 1.27, -0.17), "−y": (0, -1.0, -0.18)}                      # Ort der Beschriftung neben dem Punkt
    for achse, richtung, _, name, _ in ACHSENZUSTAENDE:
        ax.scatter(*richtung, color="white", edgecolors=TINTE, s=46, linewidths=1.3, depthshade=False, zorder=6)
        ax.text(*versatz[achse], name, color=TINTE, fontsize=11.5, ha="center", va="center", zorder=7)
    fuss = np.array([psi[0], psi[1], 0.0])
    ax.plot(*zip(psi, fuss), color=GRAU, linewidth=1.0, linestyle=":", zorder=4)
    ax.plot(*zip(np.zeros(3), fuss), color=GRAU, linewidth=1.0, linestyle=":", zorder=4)
    tt = np.linspace(0, th, 40)
    ax.plot(0.5 * np.sin(tt) * np.cos(ph), 0.5 * np.sin(tt) * np.sin(ph), 0.5 * np.cos(tt), color=ORANGE, linewidth=2.2, zorder=5)
    ax.text(0.64 * np.sin(th / 2) * np.cos(ph), 0.64 * np.sin(th / 2) * np.sin(ph), 0.64 * np.cos(th / 2), "θ", color=ORANGE,
            fontsize=13, fontweight="bold", ha="center", va="center", zorder=7)
    pp = np.linspace(0, ph, 40)
    ax.plot(0.45 * np.cos(pp), 0.45 * np.sin(pp), np.zeros_like(pp), color=GRUEN, linewidth=2.2, zorder=5)
    ax.text(0.6 * np.cos(ph / 2), 0.6 * np.sin(ph / 2), -0.02, "φ", color=GRUEN, fontsize=13, fontweight="bold", ha="center",
            va="center", zorder=7)
    ax.quiver(0, 0, 0, *psi, color=BLAU, linewidth=2.8, arrow_length_ratio=0.12, zorder=8)
    ax.scatter(*psi, color=BLAU, s=42, depthshade=False, zorder=9)
    ax.text(*(1.2 * psi), "|ψ⟩", color=BLAU, fontsize=13, fontweight="bold", ha="center", va="center", zorder=9)
    ax.set_xlim(-1.1, 1.1), ax.set_ylim(-1.1, 1.1), ax.set_zlim(-1.1, 1.1)
    ax.set_box_aspect((1, 1, 1), zoom=1.22), ax.set_axis_off(), ax.view_init(elev=20, azim=-40)      # Blick wie in Schritt 9
    griffe = [Line2D([], [], color=BLAU, linewidth=2.8, label="Zustand |ψ⟩"),
              Line2D([], [], color=ORANGE, linewidth=2.2, label="Polarwinkel θ, von der z-Achse"),
              Line2D([], [], color=GRUEN, linewidth=2.2, label="Azimut φ, in der Äquatorebene von der x-Achse")]
    ax.legend(handles=griffe, loc="lower center", ncol=3, fontsize=8.6, frameon=False, bbox_to_anchor=(0.5, -0.04),
              columnspacing=1.2, handlelength=1.6)

    tafel = fig.add_subplot(raster[1])
    tafel.set_xlim(0, 1), tafel.set_ylim(0, 1), tafel.axis("off")
    tafel.text(0.0, 0.965, "Die sechs Zustände auf den Achsen", fontsize=10.5, color=TINTE, va="center")
    for x, kopf in ((0.02, "Achse"), (0.15, "Winkel"), (0.5, "Zustand")):
        tafel.text(x, 0.885, kopf, fontsize=9.5, color=GRAU, va="center")
    for i, (achse, _, winkel_text, name, zerlegung) in enumerate(ACHSENZUSTAENDE):
        y = 0.81 - 0.072 * i
        if i % 2 == 0:
            tafel.add_patch(plt.Rectangle((0, y - 0.036), 1, 0.072, color="#f4f6f9", zorder=0))
        tafel.text(0.02, y, achse, fontsize=10.5, color=TINTE, fontweight="bold", va="center")
        tafel.text(0.15, y, winkel_text, fontsize=10.5, color=TINTE, va="center")
        tafel.text(0.5, y, name + (f" = {zerlegung}" if zerlegung else ""), fontsize=10.5, color=TINTE, va="center")
    tafel.text(0.5, 0.275, r"$|\psi\rangle \;=\; \cos\frac{\theta}{2}\,|0\rangle \;+\; e^{i\varphi}\,\sin\frac{\theta}{2}\,|1\rangle$",
               fontsize=16, color=TINTE, ha="center", va="center",
               bbox={"facecolor": "#f4f6f9", "edgecolor": HELL, "linewidth": 0.9, "boxstyle": "round,pad=0.5"})
    tafel.text(0.0, 0.13, f"Beispiel θ = {de(theta, 'g')}°, φ = {de(phi, 'g')}°:   |ψ⟩ = {_komplex(complex(a0))}·|0⟩ + {_komplex(a1)}·|1⟩",
               fontsize=10.5, color=BLAU, va="center")
    tafel.text(0.0, 0.055, f"Messung:   P(0) = cos²(θ/2) = {de(np.cos(th / 2) ** 2)},   P(1) = sin²(θ/2) = {de(np.sin(th / 2) ** 2)}",
               fontsize=10.5, color=TINTE, va="center")
    fig.suptitle("Bloch-Kugel: Zwei Winkel legen den Zustand eines Qubits fest. Pole: |0⟩ und |1⟩, Äquator: Superpositionen mit gleichen Anteilen",
                 fontsize=11, color=TINTE, x=0.015, ha="left", y=0.985)
    plt.subplots_adjust(left=0.0, right=0.98, top=0.93, bottom=0.06)
    plt.show()
