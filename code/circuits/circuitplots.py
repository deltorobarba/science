"""Notebook circuits: Abbildungen (drei Antworten auf denselben Schaltkreis, Rückkehr des Echos gegen die Tiefe).

Farben: Grau = ideal, Blau = Rauschmodell, Orange = Prozessor bzw. zweite Kurve, Grün = dritte Kurve. Fehlerbalken sind
Standardfehler aus der Zahl der Schüsse.
"""
import matplotlib.pyplot as plt
import numpy as np

import tally

BLAU, ORANGE, GRUEN, TINTE, GRAU = "#257de0", "#f47230", "#00b894", "#1a2028", "#56616f"
HELL = "#d9dee4"
FARBEN = (GRAU, BLAU, ORANGE, GRUEN)


def _achse(ax, titel, x, y):
    ax.set_title(titel, fontsize=10.5, color=TINTE, loc="left")
    ax.set_xlabel(x), ax.set_ylabel(y)
    ax.grid(True, axis="y", color=HELL, linewidth=0.6)
    ax.set_axisbelow(True)
    for seite in ("top", "right"):
        ax.spines[seite].set_visible(False)


def comparison_figure(sources, modell_genau):
    """Links die Anteile der vier Ergebnisse je Quelle, rechts nur der Anteil falscher Ergebnisse (01 und 10) mit
    Standardfehler; die gestrichelte Linie ist das Rauschmodell mit vielen Schüssen."""
    bits = ("00", "01", "10", "11")
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(12.5, 4.0), gridspec_kw={"width_ratios": [1.7, 1]})
    breite = 0.8 / len(sources)
    for i, (name, counts) in enumerate(sources.items()):
        werte = [tally.share(counts, (b,)) for b in bits]
        x = np.arange(4) + (i - (len(sources) - 1) / 2) * breite
        links.bar(x, [100 * w for w, _ in werte], breite * 0.92, yerr=[100 * f for _, f in werte], color=FARBEN[i],
                  label=f"{name} ({sum(counts.values())} Schüsse)", error_kw=dict(ecolor=TINTE, linewidth=1.0, capsize=2.5))
        p, fehler = tally.wrong(counts)
        rechts.errorbar([i], [100 * p], yerr=[100 * fehler], fmt="o", color=FARBEN[i], markersize=8, capsize=4,
                        linewidth=1.6)
        rechts.annotate(f"{round(p * sum(counts.values()))} von {sum(counts.values())}", (i, 100 * (p + fehler)),
                        xytext=(0, 7), textcoords="offset points", ha="center", fontsize=9, color=TINTE)
    links.set_xticks(np.arange(4), bits)
    links.legend(frameon=False, fontsize=9, loc="upper center")
    _achse(links, "Anteile der vier Ergebnisse", "Ergebnis (Qubit 1, Qubit 0)", "Anteil (%)")
    genau, fehler = tally.wrong(modell_genau)
    rechts.axhline(100 * genau, color=BLAU, linewidth=1.2, linestyle="--")
    schuesse = f"{sum(modell_genau.values()):,}".replace(",", " ")
    rechts.text(-0.55, 100 * genau + 0.08, f"Modell, {schuesse} Schüsse:\n{100 * genau:.2f} ± {100 * fehler:.2f} %",
                fontsize=8.5, color=BLAU, va="bottom", ha="left")
    rechts.set_xticks(range(len(sources)), list(sources))
    rechts.set_xlim(-0.6, len(sources) - 0.4)
    rechts.set_ylim(bottom=-0.4)
    _achse(rechts, "Falsche Ergebnisse (01 und 10)", "", "Anteil (%)")
    fig.suptitle("Ein Bell-Zustand, drei Antworten", fontsize=12, color=TINTE, x=0.01, ha="left")
    plt.tight_layout()
    plt.show()


def echo_figure(tiefen, kurven, titel, gates=None):
    """Rückkehr des Echos (Anteil der Schüsse mit lauter Nullen) gegen die Zahl der Lagen des Hinwegs.
    kurven: {Name: Liste von (Anteil, Standardfehler)}; gates: Zahl der CZ je Tiefe für die obere Achse."""
    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    ax.axhline(1.0, color=GRAU, linewidth=1.0, linestyle="--", label="ideal")
    zeichen = ("o-", "s-", "^-", "D-")
    for i, (name, werte) in enumerate(kurven.items()):
        ax.errorbar(tiefen, [w for w, _ in werte], yerr=[f for _, f in werte], fmt=zeichen[i % 4], color=FARBEN[1 + i % 3],
                    linewidth=1.6, markersize=5, capsize=2.5, label=name)
    ax.set_xticks(list(tiefen), [f"{t}\n{g} CZ" for t, g in zip(tiefen, gates)] if gates is not None else None)
    ax.set_ylim(top=1.03)
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    _achse(ax, titel, "Lagen des Hinwegs (darunter: CZ-Gatter im ganzen Echo)" if gates is not None else "Lagen des Hinwegs",
           "Rückkehr (Anteil der Schüsse mit lauter Nullen)")
    ax.grid(True, axis="x", color=HELL, linewidth=0.6)
    plt.tight_layout()
    plt.show()
