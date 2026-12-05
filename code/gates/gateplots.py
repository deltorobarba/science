"""Notebook gates: Abbildungen (Gatterfamilien, Kosten, Pulse, Swap-Netzwerk, Zeitplan, Decoupling).

Farben: Blau = Prozessor mit CZ bzw. Zwei-Qubit-Gatter, Orange = Prozessor mit √iSWAP bzw. Wartezeit, Grün = fSim
bzw. Umkehrpulse, Grau = Vergleich.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

BLAU, ORANGE, GRUEN, TINTE, GRAU = "#257de0", "#f47230", "#00b894", "#1a2028", "#56616f"
HELL = "#d9dee4"


def _achse(ax, titel, x, y):
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
    ax.set_xlabel(x), ax.set_ylabel(y)
    ax.grid(True, color=HELL, linewidth=0.6)
    ax.set_axisbelow(True)
    for seite in ("top", "right"):
        ax.spines[seite].set_visible(False)


def _kurz(name):
    return name.split(" = ")[0]


def _komma(wert, stellen):
    return f"{wert:.{stellen}f}".replace(".", ",")


def weyl_figure(tabelle, fsim_punkte):
    """Die Gatter als Punkte (x, y, z) in Einheiten von pi. Der Körper ist ein Tetraeder mit den Ecken Identität,
    CNOT, iSWAP und SWAP; die hellen Punkte sind die fSim-Familie."""
    fig = plt.figure(figsize=(11.5, 5.2))
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    ecken = np.array([[0, 0, 0], [0.25, 0, 0], [0.25, 0.25, 0], [0.25, 0.25, 0.25]])
    for a in range(4):
        for b in range(a + 1, 4):
            ax.plot(*zip(ecken[a], ecken[b]), color=GRAU, linewidth=0.9)
    p = fsim_punkte / np.pi
    ax.scatter(p[:, 0], p[:, 1], p[:, 2], s=7, color=GRUEN, alpha=0.35, depthshade=False)
    gruppen = {}
    for name, zeile in tabelle.iterrows():
        gruppen.setdefault((round(zeile["x / π"], 4), round(zeile["y / π"], 4), round(zeile["z / π"], 4)), []).append(_kurz(name))
    ax.scatter(0, 0, 0, s=30, color=TINTE, depthshade=False)
    ax.text(0, 0, 0.012, "keine\nWechselwirkung", fontsize=8, color=TINTE, ha="center", va="bottom")
    for (x, y, z), namen in gruppen.items():
        ax.scatter(x, y, z, s=34, color=BLAU, depthshade=False)
        ax.text(x + 0.006, y, z + 0.008, ", ".join(namen), fontsize=8, color=TINTE)
    ax.set_xlabel("x / π"), ax.set_ylabel("y / π"), ax.set_zlabel("z / π")
    ax.set_xticks([0, 0.125, 0.25]), ax.set_yticks([0, 0.125, 0.25]), ax.set_zticks([0, 0.125, 0.25])
    ax.view_init(elev=20, azim=-62)
    ax.set_title("Alle Zwei-Qubit-Gatter bis auf Ein-Qubit-Gatter", fontsize=10.5, color=TINTE, loc="left")

    bx = fig.add_subplot(1, 2, 2)
    bx.plot([0, 0.25, 0.25, 0], [0, 0, 0.25, 0], color=GRAU, linewidth=0.9)
    bx.scatter(p[:, 0], p[:, 1], s=9, color=GRUEN, alpha=0.35, label="fSim(θ, φ) auf einem Gitter")
    oben = {}
    for name, zeile in tabelle.iterrows():
        oben.setdefault((round(zeile["x / π"], 4), round(zeile["y / π"], 4)), []).append((_kurz(name), zeile["z / π"]))
    for (x, y), eintraege in oben.items():
        bx.scatter(x, y, s=42, color=BLAU, zorder=3)
        zeilen = [name + (f" (z = {_komma(z, 3)} π)" if z > 1e-6 else "") for name, z in eintraege]
        bx.annotate("\n".join(zeilen), (x, y), xytext=(8, -4 * len(zeilen)), textcoords="offset points", fontsize=8,
                    color=TINTE, va="center" if len(zeilen) > 1 else "bottom")
    _achse(bx, "Blick von oben: x gegen y", "x / π", "y / π")
    bx.set_xlim(-0.02, 0.42), bx.set_ylim(-0.02, 0.29)
    bx.legend(frameon=False, fontsize=9, loc="upper left")
    plt.tight_layout()
    plt.show()


def cost_figure(tabelle, zufall):
    """Links: Zahl der Zwei-Qubit-Gatter je Gatter für drei Prozessoren. Rechts: nötige CZ für zufällige Gatter."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 3.9), gridspec_kw={"width_ratios": [2.3, 1]})
    namen = [_kurz(n) for n in tabelle.index]
    y = np.arange(len(namen))
    for k, (spalte, farbe) in enumerate([("CZ", BLAU), ("√iSWAP", ORANGE), ("fSim", GRUEN)]):
        werte = tabelle[spalte].values
        a.barh(y + (k - 1) * 0.27, werte, height=0.25, color=farbe, label=f"Prozessor mit {spalte}")
        for yy, w in zip(y, werte):
            a.text(w + 0.04, yy + (k - 1) * 0.27, str(w), va="center", fontsize=8, color=TINTE)
    a.set_yticks(y, namen), a.invert_yaxis()
    _achse(a, "Wie viele Zwei-Qubit-Gatter kostet ein Gatter?", "Zahl der Zwei-Qubit-Gatter des Prozessors", "")
    a.set_xlim(0, 4.6), a.set_xticks([0, 1, 2, 3])
    a.grid(False, axis="y")
    a.legend(frameon=False, fontsize=9, loc="center right")
    anteile = 100 * np.bincount(zufall, minlength=4) / len(zufall)
    b.bar(range(4), anteile, color=BLAU, width=0.6)
    for k, w in enumerate(anteile):
        b.text(k, w + 2, f"{w:.0f} %", ha="center", fontsize=9, color=TINTE)
    _achse(b, f"{len(zufall)} zufällige Gatter", "nötige CZ", "Anteil (%)")
    b.set_xticks(range(4)), b.set_ylim(0, 115)
    plt.tight_layout()
    plt.show()


def waveform_figure(t, signal, ohne, phasen, zahl):
    """Zwei gleiche Pulse: grau ohne, blau mit verschobener Phase. Die Phasensprünge sind die Z-Drehungen."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 3.5), gridspec_kw={"width_ratios": [2.2, 1]})
    a.plot(1e9 * t, ohne, color=GRAU, linewidth=1.0, linestyle="--", label="beide Pulse mit Phase 0: sx · sx = X")
    a.plot(1e9 * t, signal, color=BLAU, linewidth=1.6, label="dieselben Pulse mit verschobener Phase")
    halb = 1e9 * t[-1] / 2
    a.axvline(halb, color=HELL, linewidth=1.0)
    for k, phase in enumerate(phasen):
        a.text((k + 0.5) * halb, 1.18, f"Puls {k + 1}: Phase {np.degrees(phase) % 360:.0f}°", ha="center", fontsize=9,
               color=TINTE)
    _achse(a, "Ein beliebiges Ein-Qubit-Gatter: zwei Pulse, die Z-Drehungen stecken in den Phasen", "Zeit (ns)",
           "Signal am Qubit")
    a.set_ylim(-1.25, 1.75)
    a.legend(frameon=False, fontsize=9, loc="upper left", ncols=2)
    sx, rzs = zahl[:, 0], zahl[:, 1]
    b.bar([0, 1], [sx.mean(), rzs.mean()], color=[BLAU, GRUEN], width=0.55)
    b.set_xticks([0, 1], [f"Pulse (sx)\nje {halb:.0f} ns", "Z-Drehungen (rz)\n0 ns"])
    for k, w in enumerate([sx.mean(), rzs.mean()]):
        b.text(k, w + 0.08, f"{w:.0f}", ha="center", fontsize=10, color=TINTE)
    _achse(b, f"{len(zahl)} zufällige Gatter", "", "Anzahl je Gatter")
    b.set_ylim(0, 3.8), b.grid(False, axis="x")
    plt.tight_layout()
    plt.show()


def routing_figure(lagen, ordnungen, tabelle):
    """Links: das Swap-Netzwerk, jede Linie ist ein Qubit, jeder Punkt ein Treffen. Mitte und rechts: Zahl der CZ
    und Tiefe gegen die Kettenlänge, Netzwerk gegen Transpiler."""
    n = len(ordnungen[0])
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(12.5, 3.9), gridspec_kw={"width_ratios": [1.5, 1, 1]})
    for qubit in range(n):
        weg = [ordnung.index(qubit) for ordnung in ordnungen]
        farbe, breite = (BLAU, 2.2) if qubit == 0 else ((ORANGE, 2.2) if qubit == n - 1 else (GRAU, 0.9))
        a.plot(range(n + 1), weg, color=farbe, linewidth=breite, zorder=3 if breite > 1 else 2)
        a.text(-0.25, weg[0], str(qubit), ha="right", va="center", fontsize=9, color=farbe)
    for lage, treffen in enumerate(lagen):
        a.scatter([lage + 0.5] * len(treffen), [platz + 0.5 for platz, _, _ in treffen], s=22, color=TINTE, zorder=4)
    a.set_xticks(np.arange(n) + 0.5, [str(k + 1) for k in range(n)])
    a.set_yticks([])
    a.set_title(f"Swap-Netzwerk für {n} Qubits: {n * (n - 1) // 2} Treffen in {n} Lagen", fontsize=10.5, color=TINTE,
                loc="left")
    a.set_xlabel("Lage"), a.set_ylabel("Platz auf der Kette")
    for seite in ("top", "right", "left"):
        a.spines[seite].set_visible(False)
    for ax, was, titel in [(b, "CZ", "Zahl der CZ"), (c, "Tiefe", "Tiefe in CZ-Lagen")]:
        ax.plot(tabelle.index, tabelle[f"Netzwerk: {was}"], "o-", color=BLAU, linewidth=1.8, markersize=5,
                label="Swap-Netzwerk")
        ax.plot(tabelle.index, tabelle[f"Transpiler: {was} (Median)"], "s-", color=ORANGE, linewidth=1.8, markersize=5,
                label="Transpiler (Median)")
        ax.plot(tabelle.index, tabelle[f"Transpiler: {was} (bester)"], color=ORANGE, linewidth=1.0, linestyle=":",
                label="Transpiler (bester Startwert)")
        _achse(ax, titel, "Kettenlänge n", "")
    b.legend(frameon=False, fontsize=8.5, loc="upper left")
    plt.tight_layout()
    plt.show()


FARBE = {"2q": BLAU, "1q": TINTE, "wartet": "#fbd3bd", "decoupling": GRUEN}
NAME = {"2q": "Zwei-Qubit-Gatter", "1q": "Ein-Qubit-Gatter", "wartet": "wartet in Superposition",
        "decoupling": "Umkehrpuls"}


def _zeitplan(ax, segmente, dauer, titel, arten):
    for qubit, beginn, laenge, art in segmente:
        ax.barh(qubit, 1e9 * laenge, left=1e9 * beginn, height=0.62, color=FARBE[art], edgecolor="white", linewidth=0.5)
    n = max(s[0] for s in segmente) + 1
    ax.set_yticks(range(n)), ax.invert_yaxis()
    ax.set_xlim(0, 1e9 * dauer)
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
    ax.set_xlabel("Zeit (ns)"), ax.set_ylabel("Qubit")
    for seite in ("top", "right"):
        ax.spines[seite].set_visible(False)
    return [Patch(color=FARBE[a], label=NAME[a]) for a in arten]


def timeline_figure(plaene):
    """Zeitplan zweier Schaltkreise untereinander auf derselben Zeitachse. plaene: {Titel: (Segmente, Dauer)}."""
    laengste = max(d for _, d in plaene.values())
    fig, achsen = plt.subplots(len(plaene), 1, figsize=(11.5, 2.5 * len(plaene)), sharex=True)
    for ax, (titel, (segmente, dauer)) in zip(np.atleast_1d(achsen), plaene.items()):
        griffe = _zeitplan(ax, segmente, laengste, f"{titel}: {1e9 * dauer:.0f} ns", ("2q", "1q", "wartet"))
        ax.axvline(1e9 * dauer, color=GRAU, linewidth=0.8, linestyle="--")
    for ax in np.atleast_1d(achsen)[:-1]:
        ax.set_xlabel("")
    np.atleast_1d(achsen)[0].legend(handles=griffe, frameon=False, fontsize=9, ncols=3, loc="lower right",
                                    bbox_to_anchor=(1.0, 1.0))
    plt.tight_layout()
    plt.show()


def decoupling_figure(segmente, dauer, mittel, fehler, t2_star):
    """Links: Zeitplan mit Umkehrpulsen. Rechts: Anteil falscher Ergebnisse gegen die Kettenlänge für die vier
    Fassungen (logarithmisch), mit statistischem Fehler."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.5, 3.9), gridspec_kw={"width_ratios": [1.5, 1]})
    griffe = _zeitplan(a, segmente, dauer, "Leiter mit Decoupling",
                       ("2q", "1q", "wartet", "decoupling"))
    a.legend(handles=griffe, frameon=False, fontsize=8.5, ncols=4, loc="lower right", bbox_to_anchor=(1.0, 1.06))
    stil = {"Leiter": (ORANGE, "o", "-"), "von der Mitte": (BLAU, "s", "-"), "Leiter + Decoupling": (ORANGE, "o", "--"),
            "von der Mitte + Decoupling": (BLAU, "s", "--")}
    for name, (farbe, marke, strich) in stil.items():
        voll = "none" if strich == "--" else farbe
        b.errorbar(mittel.index, 100 * (1 - mittel[name]), yerr=100 * fehler[name], color=farbe, marker=marke,
                   markerfacecolor=voll, linestyle=strich, linewidth=1.6, markersize=5, capsize=2, label=name)
    b.set_yscale("log")
    _achse(b, f"Falsche Ergebnisse bei langsamem Rauschen (T2* = {1e6 * t2_star:.0f} µs)", "Kettenlänge n",
           "Anteil nicht 0…0 (%)")
    b.legend(frameon=False, fontsize=8.5, loc="upper left")
    plt.tight_layout()
    plt.show()
