"""Notebook calibration: Abbildungen (Echo aus Gatter und Inversem, Vermessung mit acht Schaltkreisen, Pendeln bei
Wiederholung, XEB-Zerfall, Gatter allein und im Verbund, was ein Echo sieht).

Farben: Blau = kalibriert bzw. Messung, Orange = unkalibriert bzw. mit Fehler, Grün = zweite Fehlerart, Grau =
ideal, Hilfslinie oder nur zufällige Fehler.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import NullFormatter

BLAU, ORANGE, GRUEN, TINTE, GRAU = "#257de0", "#f47230", "#00b894", "#1a2028", "#56616f"
HELL = "#d9dee4"
STUFEN = {"unkalibriert": ORANGE, "Z-Phasen ausgeglichen": BLAU, "nur zufällige Fehler": GRAU}


def _achse(ax, titel, x, y):
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
    ax.set_xlabel(x), ax.set_ylabel(y)
    ax.grid(True, color=HELL, linewidth=0.6)
    ax.set_axisbelow(True)
    for seite in ("top", "right"):
        ax.spines[seite].set_visible(False)


def echo_figure(tiefen, kurven):
    """<X> nach n Paaren aus Gatter und Inversem, je Kurve mit Fehlerbalken aus dem Schussrauschen."""
    fig, ax = plt.subplots(figsize=(8.6, 3.9))
    for name, (x, fehler) in kurven.items():
        ax.errorbar(tiefen, x, yerr=fehler, color=STUFEN.get(name, GRUEN), marker="o", markersize=4.5, linewidth=1.6,
                    capsize=2, label=name)
    ax.axhline(0, color=TINTE, linewidth=0.8)
    ax.set_ylim(-1.08, 1.08)
    _achse(ax, "Echo aus Gatter und Inversem: ideal bliebe ⟨X⟩ = 1", "Paare aus Gatter und Inversem n", "⟨X⟩ auf Qubit a")
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    plt.tight_layout(), plt.show()


def tomography_figure(messung, gate, versteckt):
    """Links die Abweichung der beiden Winkel vom Ziel, rechts die Z-Phasen; Strich = versteckter Wert."""
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(10.5, 3.6), gridspec_kw={"width_ratios": [1, 1]})
    ziel = {"theta": gate.theta, "phi": gate.phi, "z0": 0.0, "z1": 0.0}
    for ax, keys, namen, faktor, einheit, titel in (
            (links, ("theta", "phi"), ("Tauschwinkel θ", "Phasenwinkel φ"), 1000, "mrad", "Winkel: Abweichung vom Ziel"),
            (rechts, ("z0", "z1"), ("Qubit a", "Qubit b"), 1, "rad", "Z-Phase nach dem Gatter (Ziel: 0)")):
        for i, key in enumerate(keys):
            wert = faktor * (messung[key] - ziel[key])
            ax.errorbar(wert, i, xerr=faktor * messung[key + "_err"], color=BLAU, marker="o", markersize=6, capsize=3,
                        linewidth=1.6, label="gemessen (acht Schaltkreise)" if i == 0 else None)
            ax.plot([faktor * (versteckt[key] - ziel[key])] * 2, [i - 0.28, i + 0.28], color=TINTE, linewidth=2.2,
                    label="versteckt (nachgesehen)" if i == 0 else None)
        ax.axvline(0, color=GRAU, linewidth=0.9, linestyle="--")
        ax.set_yticks(range(len(keys)), namen)
        ax.set_ylim(-0.7, len(keys) - 0.3)
        _achse(ax, titel, einheit, "")
    links.legend(frameon=False, fontsize=8.5, loc="upper left")
    fig.suptitle("Was der Prüfstand statt des Zielgatters spielt", fontsize=11.5, color=TINTE, x=0.02, ha="left")
    plt.tight_layout(), plt.show()


def floquet_figure(pendel, gate, grob, versteckt_theta):
    """Links: Anteil der Anregung auf Qubit b gegen die Zahl der Gatter, mit Fit und der Kurve des Zielwinkels.
    Rechts: beide Schätzungen des Tauschwinkels als Abweichung vom versteckten Wert."""
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(12.5, 3.8), gridspec_kw={"width_ratios": [2.1, 1]})
    n = pendel["depths"]
    fein = np.linspace(0, n.max(), 800)
    links.plot(fein, np.sin(fein * gate.theta) ** 2, color=GRAU, linewidth=1.0, linestyle="--", label="Zielwinkel, ohne Fehler")
    links.plot(pendel["fine"], pendel["fit_fine"], color=BLAU, linewidth=1.3, label="Fit an die Messung")
    links.plot(n, pendel["moved"], color=TINTE, marker="o", markersize=3.8, linestyle="none", label="gemessen")
    _achse(links, "Eine Anregung pendelt: der Winkelfehler wächst mit jeder Wiederholung", "Wiederholungen des Gatters n",
           "Anteil der Anregung auf Qubit b")
    links.legend(frameon=False, fontsize=8.5, loc="upper right", ncol=3)
    links.set_ylim(-0.05, 1.22)
    for i, (name, wert, fehler, farbe) in enumerate((("acht Schaltkreise", grob["theta"], grob["theta_err"], ORANGE),
                                                    ("Wiederholung", pendel["theta"], pendel["theta_err"], BLAU))):
        rechts.errorbar(1000 * (wert - versteckt_theta), i, xerr=1000 * fehler, color=farbe, marker="o", markersize=6,
                        capsize=3, linewidth=1.6)
        rechts.annotate(f"± {1000 * fehler:.2f} mrad".replace(".", ","), (1000 * (wert - versteckt_theta), i),
                        textcoords="offset points", xytext=(0, 13), ha="center", fontsize=8.5, color=farbe)
    rechts.axvline(0, color=TINTE, linewidth=1.0)
    rechts.set_yticks([0, 1], ["acht\nSchaltkreise", "Wieder-\nholung"])
    rechts.set_ylim(-0.6, 1.7)
    _achse(rechts, "Tauschwinkel: Abstand zum versteckten Wert", "mrad", "")
    plt.tight_layout(), plt.show()


def xeb_figure(ergebnisse):
    """XEB-Fidelity (Punkte, mit Zerfallskurve) und Wurzel der Reinheit (offene Punkte) gegen die Zahl der Zyklen."""
    fig, ax = plt.subplots(figsize=(8.8, 4.0))
    for (name, r), farbe in zip(ergebnisse.items(), (ORANGE, BLAU, GRUEN)):
        paar = r["pairs"][0]
        m, f = r["depths"], r["fidelity"][paar]
        fein = np.linspace(m.min(), m.max(), 300)
        ax.plot(fein, r["amplitude"][paar] * r["decay"][paar] ** fein, color=farbe, linewidth=1.2)
        ax.plot(m, f, color=farbe, marker="o", markersize=5, linestyle="none", label=f"{name}: Fidelity gegen das Ziel")
        ax.plot(m, np.sqrt(np.maximum(r["purity"][paar], 0)), color=farbe, marker="o", markersize=5, markerfacecolor="white",
                linestyle="none", label=f"{name}: Wurzel der Reinheit")
    ax.axhline(0, color=TINTE, linewidth=0.8)
    ax.set_ylim(-0.25, 1.12)
    _achse(ax, "XEB: Fidelity gegen das Ziel (voll) und Reinheit (offen)", "Zyklen m (Ein-Qubit-Gatter, dann das Gatter)",
           "Fidelity bzw. Wurzel der Reinheit")
    ax.legend(frameon=False, fontsize=8.5, loc="center right", bbox_to_anchor=(1.0, 0.43))
    plt.tight_layout(), plt.show()


def layers_figure(ergebnisse, paar):
    """Zerfallskurven der vier Fälle: Korrektur allein oder im Verbund gemessen, Gatter allein oder im Verbund."""
    fig, achsen = plt.subplots(1, 2, figsize=(11.5, 3.8), sharey=True)
    paar = tuple(paar)
    for ax, gemessen in zip(achsen, ("allein gemessen", "im Verbund gemessen")):
        for gespielt, farbe in (("Gatter allein", BLAU), ("Gatter im Verbund", ORANGE)):
            r = ergebnisse[(gemessen, gespielt)]
            m, f = r["depths"], r["fidelity"][paar]
            etikett = f"{gespielt}: {100 * r['pauli'][paar]:.2f} % je Zyklus".replace(".", ",")
            ax.plot([], [], color=farbe, marker="o", markersize=4.5, linewidth=1.3, label=etikett)
            ax.plot(m, r["amplitude"][paar] * r["decay"][paar] ** m, color=farbe, linewidth=1.3)
            ax.plot(m, np.maximum(f, 0.125), color=farbe, marker="o", markersize=4.5, linestyle="none")
        ax.set_yscale("log")
        ax.set_ylim(0.12, 1.15)
        ax.set_yticks([0.2, 0.5, 1.0], ["0,2", "0,5", "1"])
        ax.yaxis.set_minor_formatter(NullFormatter())
        _achse(ax, f"Korrektur {gemessen}", "Zyklen m", "XEB-Fidelity" if ax is achsen[0] else "")
        ax.legend(frameon=False, fontsize=8.8, loc="lower left")
    fig.suptitle("Eine Korrektur gilt für den Zusammenhang, in dem sie gemessen wurde", fontsize=11.5, color=TINTE, x=0.02,
                 ha="left")
    plt.tight_layout(), plt.show()


def blindspot_figure(tabelle, empfindlichkeit, delta, z):
    """Links Echo und OTOC gegen die Tiefe; Mitte und rechts Echo und Anteil am idealen Kontrast gegen die Fehlergröße."""
    fig, (links, mitte, rechts) = plt.subplots(1, 3, figsize=(14, 3.9), gridspec_kw={"width_ratios": [1.25, 1, 1]})
    s = tabelle.index.values
    for name, farbe in (("ideal", GRAU), ("Winkel", ORANGE), ("Z-Phasen", GRUEN)):
        etikett = {"ideal": "ohne Fehler", "Winkel": f"Tauschwinkel {1000 * delta:.0f} mrad zu groß",
                   "Z-Phasen": f"Z-Phasen ± {1000 * z:.0f} mrad je Gatter"}[name]
        links.plot(s, tabelle[f"Echo {name}" if name == "ideal" else f"Echo, {name}"], color=farbe, linewidth=1.6,
                   linestyle="--", marker="o", markersize=4)
        links.plot(s, tabelle[f"OTOC {name}" if name == "ideal" else f"OTOC, {name}"], color=farbe, linewidth=1.8,
                   marker="o", markersize=4, label=etikett)
    _achse(links, "Gestrichelt: Echo. Durchgezogen: OTOC", "Schritte", "⟨X⟩ auf dem Mess-Qubit")
    links.legend(frameon=False, fontsize=8.5, loc="lower left")
    e = empfindlichkeit
    for ax, x, echo, anteil, farbe, titel, xname in (
            (mitte, 1000 * e["deltas"], e["echo_delta"], e["share_delta"], ORANGE, "Fehler im Tauschwinkel", "Fehler je Gatter (mrad)"),
            (rechts, 1000 * e["zs"], e["echo_z"], e["share_z"], GRUEN, "Z-Phasen ± z nach jedem Gatter", "z (mrad)")):
        ax.plot(x, echo, color=farbe, linewidth=1.6, linestyle="--", label="Echo")
        ax.plot(x, anteil, color=farbe, linewidth=1.9, label="Kontrast / idealer Kontrast")
        ax.axhline(1, color=GRAU, linewidth=0.8)
        ax.set_ylim(0.4, 1.7)
        _achse(ax, f"{titel} ({e['steps']} Schritte)", xname, "Anteil")
        ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    plt.tight_layout(), plt.show()
