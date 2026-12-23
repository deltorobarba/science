"""Notebook quotients: Abbildungen (ein Produkt in fünf Algebren, Tensoralgebra mit ihren Quotienten, Ideal in den ganzen
Zahlen und in der Tensoralgebra, symmetrische Algebra, Keilprodukt als Fläche, Clifford-Algebra nach Signatur,
geometrisches Produkt, Raumzeit, Weyl-Algebra, einhüllende Algebra, Form und Grad 2).

Farben und Hilfen kommen aus mlplots.py im Notebook multilinear: Blau = antikommutativ, Orange = kommutativ,
Grün = Hervorhebung (Ergebnis, die Form), Grau = Hilfslinien.
"""
import math

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc, FancyBboxPatch, Polygon
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import exterior
import geometric
import quotients
import spacetime
import tensors
from mlplots import (BLAU, BLAU_DUNKEL, BLAU_HELL, GRAU, GRUEN, GRUEN_DUNKEL, GRUEN_HELL, HELL, LEER, ORANGE, ORANGE_DUNKEL,
                     ORANGE_HELL, TINTE, VIOLETT, VIOLETT_HELL, _achse, _feld, _flaeche, _glied, _leer, _pfeil, _raster, _raum,
                     _titel, _zahl)
from quotients import de


# ----- Schritt 1: die Tensoralgebra und ihre Quotienten -----
def _zwei(c):
    """Vektor als Text: 2a + b oder 2a − b."""
    return f"{_glied(c[0], 'a')} {'+' if c[1] >= 0 else '−'} {_glied(abs(c[1]), 'b')}"


def _beitraege(alg, u, v):
    """Wirkung der Relation der Algebra auf die vier Produkte u_i v_j: je Zelle Farbnummer und Text, dazu je
    Basiselement des Ergebnisses die Koeffizienten, die sich dort addieren."""
    nummern, texte, sammeln = np.zeros((2, 2), dtype=int), [["", ""], ["", ""]], {}
    for i in range(2):
        for j in range(2):
            wort, bild = alg.namen[i] + alg.namen[j], alg.e(i) * alg.e(j)
            if not bild.teile:
                nummern[i, j], texte[i][j] = 0, f"{wort} = 0"
            elif () in bild.teile:
                nummern[i, j], texte[i][j] = 3, f"{wort} = {bild}"
            elif min(bild.teile.values()) < 0:
                nummern[i, j], texte[i][j] = 2, f"{wort} = {bild}"
            else:
                nummern[i, j], texte[i][j] = 1, (str(bild) if str(bild) == wort or i <= j else f"{wort} = {bild}")
            for w, c in bild.teile.items():
                sammeln.setdefault(w, []).append(c * u[i] * v[j])
    stuecke = []
    for w in sorted(sammeln, key=lambda w: (len(w), w)):
        zahlen = sammeln[w]
        summe = _zahl(zahlen[0]) + "".join((" + " if c > 0 else " − ") + _zahl(abs(c)) for c in zahlen[1:])
        summe = f"({summe})" if len(zahlen) > 1 and w else summe
        stuecke.append(f"{summe}·{alg.wort(w)}" if w else summe)
    return nummern, texte, " + ".join(stuecke).replace("+ −", "− ")


def example_figure(u, v):
    """Ein Produkt als Bild: die vier Produkte aus u (Zeilen) und v (Spalten) in jeder der fünf
    Algebren. Die Farbe zeigt die Wirkung der Relation auf das Produkt der Basisvektoren; darunter die Summe der Koeffizienten."""
    algebren = quotients.family()
    fig, achsen = plt.subplots(1, len(algebren), figsize=(13.5, 4.2))
    for ax, alg in zip(achsen, algebren):
        nummern, texte, rechnung = _beitraege(alg, u, v)
        zeilen, spalten = [_glied(u[i], alg.namen[i]) for i in range(2)], [_glied(v[j], alg.namen[j]) for j in range(2)]
        _raster(ax, nummern, [["", ""], ["", ""]], zeilen, spalten, alg.name, [LEER, BLAU_HELL, ORANGE_HELL, GRUEN_HELL], schrift=10)
        for i in range(2):
            for j in range(2):
                ax.text(j, i - 0.12, _zahl(u[i] * v[j]), ha="center", va="center", fontsize=15, color=TINTE, fontweight="bold")
                ax.text(j, i + 0.24, texte[i][j], ha="center", va="center", fontsize=9, color=TINTE)
        produkt = alg.vektor(u) * alg.vektor(v)
        ax.text(0.5, -0.07, rechnung, transform=ax.transAxes, ha="center", va="top", fontsize=8.5, color=GRAU)
        ax.text(0.5, -0.2, f"u·v = {produkt}", transform=ax.transAxes, ha="center", va="top", fontsize=10, color=TINTE, fontweight="bold")
    fig.text(0.01, 0.015, "Farbe: Wirkung der Relation auf das Produkt der Basisvektoren.   blau: bleibt (oder wird ohne Vorzeichen vertauscht)   "
             "orange: Vorzeichen −   grau: wird 0   grün: wird eine Zahl, oder eine Zahl kommt hinzu", fontsize=9, color=GRAU, ha="left")
    _titel(fig, f"Das Produkt u·v in fünf Algebren: u = {_zwei(u)} (Zeilen) mal v = {_zwei(v)} (Spalten)")
    fig.tight_layout(rect=(0, 0.2, 1, 0.93))
    plt.show()


def _gemischt(ax, x, y, stuecke, schrift=10.0, ha="center"):
    """Eine Textzeile aus Stücken (Text, fett, Farbe), als Ganzes an x ausgerichtet ('center' oder 'left').
    Die Achse braucht vorher feste Grenzen und eine feste Lage (danach kein tight_layout)."""
    renderer = ax.figure.canvas.get_renderer()
    zurueck = ax.transData.inverted()

    def breite(text, fett):
        probe = ax.text(0, 0, text, fontsize=schrift, fontweight="bold" if fett else "normal")
        box = probe.get_window_extent(renderer)
        probe.remove()
        return zurueck.transform((box.x1, 0))[0] - zurueck.transform((box.x0, 0))[0]

    leer = breite("a a", False) - breite("aa", False)                  # Breite eines Leerzeichens
    masse = []
    for text, fett, farbe in stuecke:
        vorn, hinten = len(text) - len(text.lstrip(" ")), len(text) - len(text.rstrip(" "))
        masse.append((text.strip(" "), fett, farbe, vorn * leer, breite(text.strip(" "), fett), hinten * leer))
    ort = x - sum(v + b + h for *_, v, b, h in masse) / 2 if ha == "center" else x
    for kern, fett, farbe, vorn, b, hinten in masse:
        ax.text(ort + vorn, y, kern, fontsize=schrift, color=farbe, fontweight="bold" if fett else "normal", ha="left", va="center", zorder=5)
        ort += vorn + b + hinten


def family_tree_figure(u, v):
    """Oben die Tensoralgebra, darunter ihre vier Quotienten als Quadrant. Spalten: Vorzeichen beim Vertauschen zweier
    Faktoren (blau antikommutativ, orange kommutativ). Zeilen: ohne Form und mit Form; grün ist der Term, den die Form
    zur Relation hinzufügt. In jedem Feld Relation, Anwendung, Zustände oder Operatoren und das Produkt u·v des
    Beispiels. Unten rechts die einhüllende Algebra, deren Sonderfälle die zwei kommutativen Felder sind."""
    familie = quotients.family()
    produkt = {kurz: str(alg.vektor(u) * alg.vektor(v)) for kurz, alg in zip(["T", "Λ", "S", "Cl", "W"], familie)}
    fakten = quotients.enveloping_facts()
    spin_1, spin_halb = (fakten[f"C in der Darstellung {name}"].split(" ·")[0] for name in ("Spin 1 (Drehmatrizen)", "Spin 1/2"))
    spalten = [
        dict(x=2.75, rand=BLAU, hell=BLAU_HELL, dunkel=BLAU_DUNKEL, art="antikommutativ", tausch="eᵢeⱼ = −eⱼeᵢ + Bᵢⱼ", form="symmetrisch",
             ein="+ Q", aus="Q = 0",
             zellen=[("Äußere Algebra", "Λ(V)", "v ⊗ v = ", "0", "Differentialformen", ", Flächen, Determinanten", "Zustände von Fermionen",
                      "u ∧ v = −v ∧ u", "Dimension 2ⁿ", "Λ"),
                     ("Clifford-Algebra", "Cl(V, Q)", "v ⊗ v = ", "Q(v)", "Spiegelungen, Rotoren", "", "Operatoren von Fermionen",
                      "γᵢγⱼ + γⱼγᵢ = 2δᵢⱼ    (Q: Metrik)", "Dimension 2ⁿ", "Cl")]),
        dict(x=8.35, rand=ORANGE, hell=ORANGE_HELL, dunkel=ORANGE_DUNKEL, art="kommutativ", tausch="eᵢeⱼ = +eⱼeᵢ + Bᵢⱼ", form="antisymmetrisch",
             ein="+ ω", aus="ω = 0",
             zellen=[("Symmetrische Algebra", "S(V)", "u ⊗ v − v ⊗ u = ", "0", "Polynome", ", klassische Observablen", "Zustände von Bosonen",
                      "u·v = v·u", "Dimension unendlich;  gleich U(g) mit Klammer 0", "S"),
                     ("Weyl-Algebra", "W(V, ω)", "u ⊗ v − v ⊗ u = ", "ω(u, v)", "Ort und Impuls", ", x und d/dx", "Operatoren von Bosonen",
                      r"$[\hat{q}, \hat{p}] = i\hbar$    (ω: symplektische Form)", "Dimension unendlich;  gleich U(Heisenberg-Algebra) mit z = 1", "W")]),
    ]
    zeilen = [(5.35, "ohne Form", "B = 0", "klassisch", "Jedes Produkt hat\ngenau einen Grad.", TINTE),
              (1.95, "mit Form", "B ≠ 0", "quantisiert", "Ein Produkt enthält\nauch niedrigere Grade.", GRUEN_DUNKEL)]
    breite, hoehe, rand = 5.0, 2.7, 0.18
    fig, ax = plt.subplots(figsize=(13.5, 10.4))
    fig.subplots_adjust(left=0.005, right=0.995, top=0.955, bottom=0.005)
    ax.set_xlim(0, 14), ax.set_ylim(0, 10.8)
    _leer(ax)
    _feld(ax, (0.2, 9.5), 13.33, 1.15, LEER, GRAU)
    ax.text(6.87, 10.32, "Tensoralgebra  T(V) = ℝ ⊕ V ⊕ (V ⊗ V) ⊕ (V ⊗ V ⊗ V) ⊕ …", ha="center", va="center", fontsize=13.5, fontweight="bold",
            color=TINTE, zorder=5)
    ax.text(6.87, 9.85, f"alle Produkte von Vektoren, keine Relation, nᵏ Basiselemente vom Grad k      im Beispiel:  u ⊗ v = {produkt['T']}",
            ha="center", va="center", fontsize=10.5, color=TINTE, zorder=5)
    ax.text(0.2, 9.14, "Quotient: die Relation\nder Spalte einführen", fontsize=9.5, color=GRAU, va="center")
    for y0, fett, form, art, satz, farbe in zeilen:
        oben = y0 + hoehe
        ax.text(0.2, oben - 0.55, fett, fontsize=13.5, fontweight="bold", color=farbe, va="center")
        _gemischt(ax, 0.2, oben - 1.05, [(form + "  (", False, TINTE), (art, True, farbe), (")", False, TINTE)], schrift=11.5, ha="left")
        ax.text(0.2, oben - 1.65, satz, fontsize=10, color=GRAU, va="center")
    for s in spalten:
        x0, mitte = s["x"], s["x"] + breite / 2
        ax.add_patch(FancyBboxPatch((x0 - rand, zeilen[1][0] - rand), breite + 2 * rand, 8.98 - zeilen[1][0] + rand,
                                    boxstyle="round,pad=0.02,rounding_size=0.15", facecolor="none", edgecolor=s["rand"], linewidth=1.0,
                                    linestyle=(0, (4, 3)), zorder=1))
        _pfeil(ax, (mitte, 9.46), (mitte, 9.02), GRAU, 1.8, z=2)
        ax.text(mitte, 8.72, s["art"], ha="center", va="center", fontsize=14, fontweight="bold", color=s["dunkel"])
        _gemischt(ax, mitte, 8.3, [(s["tausch"] + "      Form B ", False, TINTE), (s["form"], True, s["dunkel"])], schrift=11.5)
        for (y0, *_), (name, symbol, links, rechts, haupt, neben, rolle, formel, groesse, kurz) in zip(zeilen, s["zellen"]):
            mit_form, oben = rechts != "0", y0 + hoehe
            _feld(ax, (x0, y0), breite, hoehe, s["hell"], s["rand"], 2.4 if mit_form else 1.3)
            _gemischt(ax, mitte, oben - 0.33, [(name, True, s["dunkel"]), ("   " + symbol, True, TINTE)], schrift=13.5)
            _gemischt(ax, mitte, oben - 0.76, [("Relation:  " + links, False, TINTE), (rechts, True, GRUEN_DUNKEL if mit_form else TINTE)], schrift=11.5)
            ax.text(mitte, oben - 1.16, rolle, ha="center", va="center", fontsize=11.5, fontweight="bold", color=s["dunkel"], zorder=5)
            ax.text(mitte, oben - 1.53, haupt + neben, ha="center", va="center", fontsize=11, color=TINTE, zorder=5)
            ax.text(mitte, oben - 1.88, formel, ha="center", va="center", fontsize=10, color=TINTE, zorder=5)
            ax.text(mitte, oben - 2.2, groesse, ha="center", va="center", fontsize=9.5, color=TINTE, zorder=5)
            ax.text(mitte, oben - 2.5, f"im Beispiel:  u·v = {produkt[kurz]}", ha="center", va="center", fontsize=10, color=GRAU, zorder=5)
        von, bis = zeilen[0][0] - 0.06, zeilen[1][0] + hoehe + 0.06
        _pfeil(ax, (mitte - 0.3, von), (mitte - 0.3, bis), GRUEN_DUNKEL, 2.2)
        _pfeil(ax, (mitte + 0.3, bis), (mitte + 0.3, von), GRAU, 1.3, linestyle="--")
        ax.text(mitte - 0.5, (von + bis) / 2, f"{s['ein']}  Form einschalten", ha="right", va="center", fontsize=10.5, color=GRUEN_DUNKEL, fontweight="bold")
        ax.text(mitte + 0.5, (von + bis) / 2, f"{s['aus']}  (gr)", ha="left", va="center", fontsize=10, color=GRAU)
    x0, mitte = spalten[1]["x"], spalten[1]["x"] + breite / 2
    _feld(ax, (x0, 0.12), breite, 1.25, GRUEN_HELL, GRUEN)
    _pfeil(ax, (mitte, 1.41), (mitte, zeilen[1][0] - 0.05), GRUEN, 1.4, z=4, linestyle="--")
    _gemischt(ax, mitte, 1.13, [("Einhüllende Algebra", True, GRUEN_DUNKEL), ("   U(g)", True, TINTE), ("      u ⊗ v − v ⊗ u = ", False, TINTE),
                                ("[u, v]", True, GRUEN_DUNKEL)], schrift=11)
    ax.text(mitte, 0.75, "Casimir-Elemente, Darstellungen der Lie-Algebra g", ha="center", va="center", fontsize=10, color=TINTE, zorder=5)
    ax.text(mitte, 0.38, f"so(3):  C = x² + y² + z² ist {spin_1} für Spin 1 und {spin_halb} für Spin 1/2", ha="center", va="center", fontsize=10,
            color=GRAU, zorder=5)
    for y, text in ((1.13, "grün: der Term, den die Form zur Relation hinzufügt; dicker Rand: mit Form"),
                    (0.75, "gestrichelt (gr): von jedem Produkt nur der Teil vom höchsten Grad"),
                    (0.38, "U(g): rechts steht ein Vektor statt einer Zahl; enthält S(V) und W(V, ω) als Sonderfälle")):
        ax.text(0.2, y, text, fontsize=9.5, color=GRAU, va="center")
    _titel(fig, "Die Tensoralgebra und ihre vier Quotienten: Vorzeichen beim Vertauschen (Spalten) und Form B (Zeilen)")
    plt.show()


def _kasten(ax, mitte, titel, zeilen, farbe, rand, breite=2.5, hoehe=1.25):
    x, y = mitte
    ax.add_patch(FancyBboxPatch((x - breite / 2, y - hoehe / 2), breite, hoehe, boxstyle="round,pad=0.02,rounding_size=0.1",
                                facecolor=farbe, edgecolor=rand, linewidth=1.3, zorder=3))
    ax.text(x, y + hoehe / 2 - 0.25, titel, ha="center", va="center", fontsize=10.5, color=TINTE, fontweight="bold", zorder=4)
    for k, zeile in enumerate(zeilen):
        ax.text(x, y + hoehe / 2 - 0.58 - 0.27 * k, zeile, ha="center", va="center", fontsize=8.8, color=TINTE, zorder=4)


# ----- Schritt 2: Ideal -----
def _bogen(ax, x0, x1, y, hoehe, farbe):
    """Bogen von (x0, y) nach (x1, y) mit Pfeilspitze; hoehe < 0 führt unten herum."""
    t = np.linspace(0, 1, 60)
    xs, ys = x0 + (x1 - x0) * t, y + 4 * hoehe * t * (1 - t)
    ax.plot(xs[:-3], ys[:-3], color=farbe, linewidth=1.8, zorder=4)
    _pfeil(ax, (xs[-4], ys[-4]), (xs[-1], ys[-1]), farbe, breite=1.8, z=4)


def ideal_figure(u, v, modul=2):
    """Links ein Ideal in den ganzen Zahlen (die Vielfachen von modul): Summe und Vielfaches bleiben darin, jede Zahl ist
    Rest plus Element des Ideals. In der Mitte das Ideal der äußeren Algebra über a, b in der Tensoralgebra, je Grad.
    Rechts u ⊗ v in vier Quotienten als Rest plus Teil im Ideal. Grau: liegt im Ideal und wird im Quotienten 0."""
    m = int(modul)
    minus = lambda zahl: str(zahl).replace("-", "−")
    fig = plt.figure(figsize=(13.5, 5.6))
    links, mitte, rechts = (fig.add_axes(lage) for lage in ([0.008, 0.1, 0.285, 0.74], [0.315, 0.1, 0.29, 0.74], [0.625, 0.1, 0.37, 0.74]))
    # ----- links: I = mℤ in ℤ -----
    ax, unten, oben = links, -m, 6 * m
    ax.set_xlim(unten - 0.9, oben + 0.9), ax.set_ylim(-5.0, 5.3)
    _leer(ax, f"Ideal in ℤ: I = {m}ℤ, alle Vielfachen von {m}")
    schrift = 9 if oben - unten < 16 else 7.5
    for zahl in range(unten, oben + 1):
        drin = zahl % m == 0
        ax.add_patch(plt.Rectangle((zahl - 0.45, -0.5), 0.9, 1.0, facecolor=HELL if drin else BLAU_HELL, edgecolor="white", linewidth=0.8, zorder=2))
        ax.text(zahl, 0, minus(zahl), fontsize=schrift, ha="center", va="center", color=TINTE if drin else BLAU_DUNKEL,
                fontweight="bold" if drin else "normal", zorder=5)
    a, b, r = 2 * m, 3 * m, 3 if m % 3 else 2                     # zwei Elemente von I und ein Faktor r, der nicht in I liegt
    mitte_x = (unten + oben) / 2
    _bogen(ax, a, a + b, 0.6, 1.25, TINTE)
    ax.text((2 * a + b) / 2, 1.1, f"{a} + {b} = {a + b}", fontsize=9.5, color=TINTE, fontweight="bold", ha="center", va="center")
    _bogen(ax, a, r * a, 0.6, 2.7, TINTE)
    ax.text((a + r * a) / 2 + 0.3, 2.55, f"{r} · {a} = {r * a}", fontsize=9.5, color=TINTE, fontweight="bold", ha="center", va="center")
    ax.text(mitte_x, 4.75, "Summe und jedes Vielfache bleiben in I.", fontsize=9, color=TINTE, ha="center", va="center")
    ax.text(mitte_x, 4.1, f"Absorption: auch mit dem Faktor {r}" + ("" if r % m == 0 else ", der nicht in I liegt"), fontsize=9, color=TINTE,
            ha="center", va="center")
    c, d = m + 1, 2 * m + 1                                       # zwei Zahlen mit Rest 1
    _bogen(ax, c, c + d, -0.6, -1.25, BLAU)
    ax.text((2 * c + d) / 2, -1.1, f"{c} + {d} = {c + d}", fontsize=9.5, color=BLAU_DUNKEL, fontweight="bold", ha="center", va="center")
    ax.text(mitte_x, -2.6, "Die Zahlen mit Rest 1" + (" (ungerade)" if m == 2 else "") + " sind kein Ideal:", fontsize=9, color=BLAU_DUNKEL,
            ha="center", va="center")
    ax.text(mitte_x, -3.2, f"Die Summe hat den Rest {(c + d) % m}.", fontsize=9, color=BLAU_DUNKEL, ha="center", va="center")
    zahl = 3 * m + 1
    ax.text(mitte_x, -4.1, f"Quotient ℤ/{m}ℤ: Zahl = Rest + Element von I", fontsize=9.5, color=TINTE, fontweight="bold", ha="center", va="center")
    ax.text(mitte_x, -4.7, f"{zahl} = {zahl % m} + {zahl - zahl % m}, also hat {zahl} den Rest {zahl % m}", fontsize=9, color=TINTE, ha="center", va="center")
    # ----- Mitte: das Ideal der äußeren Algebra in T(V), je Grad -----
    ax, aussen, frei = mitte, quotients.exterior(2, ["a", "b"]), quotients.tensor(2, ["a", "b"])
    zeilen = quotients.ideal_dimensions(aussen, range(4))
    ax.set_xlim(-0.1, 9.6), ax.set_ylim(-1.75, 4.2)
    _leer(ax, "Ideal in T(V): Λ(V) über a, b setzt v ⊗ v = 0")
    ort = {}
    for k, gesamt, rang, rest in zeilen:
        y, woerter = 3.35 - 1.15 * k, frei.basis(k)
        ax.text(0, y + 0.3, f"Grad {k}", fontsize=9, color=TINTE, fontweight="bold", va="center")
        ax.text(0, y, f"im Ideal: {rang} von {gesamt}", fontsize=8, color=GRAU, va="center")
        ax.text(0, y - 0.3, f"es bleiben {rest}", fontsize=8, color=BLAU_DUNKEL, fontweight="bold", va="center")
        for nr, w in enumerate(woerter):
            x = 2.95 + nr * 0.86
            normal = aussen.ordne(w)                            # leer: das Monom liegt im Ideal; sonst ± ein Monom in Normalform
            vorzeichen = next(iter(normal.values()), 0)
            farbe, rand = (HELL, GRAU) if not normal else (BLAU_HELL, BLAU) if vorzeichen > 0 else (ORANGE_HELL, ORANGE)
            _feld(ax, (x - 0.37, y - 0.27), 0.74, 0.54, farbe, rand, linie=0.9)
            ax.text(x, y, frei.wort(w), fontsize=9, ha="center", va="center", color=TINTE, zorder=5)
            ort[frei.wort(w)] = (x, y)
    (x1, y1), (x2, y2), (x3, _) = ort["ab"], ort["ba"], ort["bb"]
    ax.plot([x1, x1, x2, x2], [y1 + 0.3, y1 + 0.42, y1 + 0.42, y2 + 0.3], color=GRAU, linewidth=1.1, zorder=4)
    ax.text(x3 + 0.6, y1 + 0.17, "ab + ba liegt im Ideal,", fontsize=8.5, color=GRAU, va="center")
    ax.text(x3 + 0.6, y1 - 0.17, "also ba = −ab", fontsize=8.5, color=ORANGE_DUNKEL, va="center")
    for ziel in ("aab", "baa"):                                 # Absorption: aa mal b, von rechts und von links
        _pfeil(ax, (ort["aa"][0], ort["aa"][1] - 0.3), (ort[ziel][0], ort[ziel][1] + 0.3), GRAU, breite=1.1, z=4)
    ax.text(4.75, -1.0, "Absorption: aa liegt im Ideal, also auch aa·b und b·aa.", fontsize=9, color=TINTE, fontweight="bold", ha="center", va="center")
    ax.text(4.75, -1.5, "Erzeuger: aa, bb und ab + ba; dazu alle Produkte und Summen damit", fontsize=8.5, color=GRAU, ha="center", va="center")
    # ----- rechts: u ⊗ v = Rest + Teil im Ideal -----
    ax = rechts
    ax.set_xlim(0, 10), ax.set_ylim(-0.6, 9.6)
    _leer(ax, "Die Rechnung: u ⊗ v = Rest + Teil im Ideal")
    alle = quotients.family()
    ax.text(0.1, 8.9, f"u ⊗ v = {alle[0].vektor(u) * alle[0].vektor(v)}", fontsize=10.5, color=TINTE, fontweight="bold", va="center")
    ax.text(0.25, 7.95, "Rest: bleibt", fontsize=9, color=BLAU_DUNKEL, fontweight="bold", va="center")
    ax.text(4.35, 7.95, "Teil im Ideal: wird 0", fontsize=9, color=GRAU, fontweight="bold", va="center")
    for nr, alg in enumerate(alle[1:]):
        y, teile = 7.1 - 2.0 * nr, quotients.split(alg, u, v)
        ax.text(0.1, y, alg.name, fontsize=9, color=TINTE, va="center")
        ax.text(0.25, y - 0.82, str(teile["rest"]), fontsize=9, color=TINTE, va="center", zorder=5,
                bbox=dict(boxstyle="round,pad=0.35", facecolor=BLAU_HELL, edgecolor=BLAU, linewidth=0.9))
        ax.text(3.95, y - 0.82, "+", fontsize=11, color=TINTE, ha="center", va="center")
        ax.text(4.35, y - 0.82, quotients.multiples_text(teile["glieder"]), fontsize=9, color=TINTE, va="center", zorder=5,
                bbox=dict(boxstyle="round,pad=0.35", facecolor=HELL, edgecolor=GRAU, linewidth=0.9))
    fig.text(0.012, 0.03, "grau: liegt im Ideal und wird im Quotienten 0     blau: liegt nicht im Ideal, bleibt     orange: bleibt mit Vorzeichen −     "
             "Steht im Erzeuger eine Zahl (aa − 1), bleibt auch im Rest eine Zahl.", fontsize=9, color=GRAU, ha="left")
    _titel(fig, "Ideal: Summen und alle Vielfachen bleiben darin; der Quotient setzt es gleich 0 und behält von jedem Element den Rest")
    plt.show()


# ----- Schritt 4: symmetrische Algebra -----
def symmetric_figure(u, v, n=3, grade=range(7), groesse=4):
    """Links die Monome aʲbˡ als Gitterpunkte der Exponenten (alle Punkte: S(V); Exponenten 0 und 1: Λ(V)), darüber die
    Koeffizienten von u·v im Grad 2. In der Mitte die Dimension je Grad über n Basisvektoren. Rechts der symmetrische
    Teil von u ⊗ v, dasselbe Element als Matrix."""
    alg = quotients.symmetric(2, ("a", "b"))
    produkt = alg.vektor(u) * alg.vektor(v)
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(13.5, 4.4), gridspec_kw=dict(width_ratios=[1.25, 1.25, 1]))
    for k in range(1, groesse + 1):
        ax1.plot([k, 0], [0, k], color=HELL, linewidth=1.2, zorder=1)
        ax1.text(k + 0.12, -0.42, f"Grad {k}", fontsize=8.5, color=GRAU, ha="center", rotation=0)
    for j in range(groesse + 1):
        for l in range(groesse + 1 - j):
            ax1.scatter([j], [l], s=150, color=ORANGE, zorder=3)
            if j <= 1 and l <= 1:
                ax1.scatter([j], [l], s=420, facecolors="none", edgecolors=BLAU, linewidths=2.2, zorder=4)
            wort, koeffizient = alg.wort((0,) * j + (1,) * l), produkt.teile.get((0,) * j + (1,) * l)
            if koeffizient:
                ax1.text(j + 0.16, l + 0.2, f"{_zahl(koeffizient)}·{wort}", fontsize=10.5, color=GRUEN_DUNKEL, fontweight="bold", zorder=5)
            else:
                ax1.text(j + 0.16, l + 0.2, wort, fontsize=9.5, color=TINTE, zorder=5)
    ax1.scatter([], [], s=90, color=ORANGE, label="S(V): alle Punkte")
    ax1.scatter([], [], s=160, facecolors="none", edgecolors=BLAU, linewidths=2, label="Λ(V): nur Exponenten 0 und 1")
    ax1.legend(fontsize=8.5, loc="upper right", frameon=False)
    ax1.set_xlim(-0.6, groesse + 0.9), ax1.set_ylim(-0.75, groesse + 0.9)
    ax1.set_xticks(range(groesse + 1)), ax1.set_yticks(range(groesse + 1))
    _achse(ax1, "Monome aʲbˡ als Gitterpunkte; grün: u·v", "Exponent j von a", "Exponent l von b")
    grade = list(grade)
    tabelle = quotients.dimension_frame(n, grade)
    obergrenze = tabelle.iloc[1].max() * 1.12
    for zeile, farbe, name, stil in [(0, GRAU, "T(V)", "--"), (1, ORANGE, "S(V)", "-"), (2, BLAU, "Λ(V)", "-")]:
        werte = tabelle.iloc[zeile].to_numpy()
        ax2.plot(grade, werte, stil, color=farbe, marker="o", markersize=5.5, linewidth=1.8, label=name, clip_on=True)
        for k, w in zip(grade, werte):
            if zeile and w < obergrenze:
                ax2.text(k, w + obergrenze * (0.035 if zeile == 1 else -0.075), str(w), ha="center", fontsize=9, color=farbe, fontweight="bold")
    ax2.set_ylim(-obergrenze * 0.1, obergrenze), ax2.set_xticks(grade)
    ax2.legend(fontsize=9, loc="upper left", frameon=False)
    _achse(ax2, f"Dimension je Grad für n = {n}: T(V) wächst wie {n}ᵏ", "Grad k", "Dimension")
    sym = tensors.split(tensors.outer(u, v))[0]
    _raster(ax3, np.ones((2, 2), dtype=int), [[_zahl(c) for c in zeile] for zeile in sym], ["a", "b"], ["a", "b"],
            "Symmetrischer Teil von u ⊗ v", [LEER, ORANGE_HELL], schrift=12, fuss=f"als Polynom: {produkt}")
    _titel(fig, f"Symmetrische Algebra: Die Faktoren vertauschen, u·v = {produkt} ist ein Polynom")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    plt.show()


# ----- Schritt 5: äußere Algebra -----
def wedge_figure(u, v, w):
    """Links die Fläche u ∧ v im Raum mit ihren drei Projektionen auf die Koordinatenebenen: Deren Flächen sind die
    Komponenten. In der Mitte dieselbe Fläche in anderen Formen. Rechts das Volumen u ∧ v ∧ w."""
    u, v, w = (np.asarray(x, float) for x in (u, v, w))
    fig = plt.figure(figsize=(13.5, 4.8))
    ax = fig.add_subplot(1, 3, 1, projection="3d")
    null = np.zeros(3)
    grenze = 4
    versatz = np.array([0.5, 0.3, 1.2])            # die Fläche ist verschoben, damit die Projektionen nicht verdeckt sind
    ecken = [versatz + p for p in (null, u, u + v, v)]
    komponenten = exterior.components(exterior.wedge(u, v), 2)          # e₁e₂, e₁e₃, e₂e₃
    for achse, ebene, farbe, wert, name in [(2, 0.0, ORANGE_HELL, komponenten[0], "e₁e₂"), (1, grenze, GRUEN_HELL, komponenten[1], "e₁e₃"),
                                            (0, 0.0, "#e6dcf7", komponenten[2], "e₂e₃")]:
        schatten = [np.where(np.arange(3) == achse, ebene, p) for p in ecken]
        _flaeche(ax, schatten, farbe, 0.95, GRAU)
        for p, s in zip(ecken, schatten):
            ax.plot(*zip(p, s), color="#c4ccd6", linewidth=0.7, linestyle=":")
        mitte = np.mean(schatten, axis=0)
        ax.text(*mitte, f"{name}: {_zahl(wert)}", fontsize=9.5, color=TINTE, ha="center", va="center", zorder=10, fontweight="bold")
    _flaeche(ax, ecken, BLAU, 0.65)
    for vektor, name in ((u, "u"), (v, "v")):
        ax.quiver(*versatz, *vektor, color=TINTE, linewidth=2, arrow_length_ratio=0.12)
        ax.text(*(versatz + vektor * 1.08 + np.array([0, 0, 0.12])), name, fontsize=11, color=TINTE, fontweight="bold")
    _raum(ax, grenze, "u ∧ v und seine drei Projektionen")
    ax = fig.add_subplot(1, 3, 2)
    flaeche = np.linalg.norm(komponenten)
    e1 = u / np.linalg.norm(u)
    e2 = v - (v @ e1) * e1
    e2 = e2 / np.linalg.norm(e2)
    eben = lambda p: np.array([p @ e1, p @ e2])
    formen = [([null, u, u + v, v], "u, v", (0.0, 3.2)), ([null, u + v, u + 2 * v, v], "u + v, v", (5.0, 3.2)),
              ([null, 2 * u, 2 * u + v / 2, v / 2], "2u, v/2", (0.0, 0.0))]
    radius = math.sqrt(flaeche / math.pi)
    winkel = np.linspace(0, 2 * np.pi, 100)
    kreis = np.array([8.3 + radius * np.cos(winkel), 0.75 + radius * np.sin(winkel)]).T
    for punkte, name, ort in formen + [(None, "Kreis", None)]:
        p2 = kreis if punkte is None else np.array([eben(p) for p in punkte]) + np.array(ort)
        ax.add_patch(Polygon(p2, closed=True, facecolor=BLAU_HELL, edgecolor=BLAU, linewidth=1.6))
        ax.text(p2[:, 0].mean(), p2[:, 1].min() - 0.5, name, ha="center", fontsize=10, color=TINTE)
        mitte = p2.mean(axis=0)
        ax.add_patch(Arc(mitte, 0.6, 0.6, theta1=20, theta2=320, color=BLAU, linewidth=1.3))
        ax.plot(mitte[0] + 0.3 * math.cos(math.radians(320)), mitte[1] + 0.3 * math.sin(math.radians(320)), marker=(3, 0, 50), color=BLAU, markersize=6)
    ax.set_xlim(-0.6, 11.6), ax.set_ylim(-1.1, 7.0), ax.set_aspect("equal")
    _leer(ax, f"Derselbe Bivektor: Ebene, Fläche {de(flaeche, '.2f')}, Drehsinn")
    ax = fig.add_subplot(1, 3, 3, projection="3d")
    p = [null, u, v, w, u + v, u + w, v + w, u + v + w]
    seiten = [[0, 1, 4, 2], [0, 1, 5, 3], [0, 2, 6, 3], [7, 4, 1, 5], [7, 4, 2, 6], [7, 5, 3, 6]]
    ax.add_collection3d(Poly3DCollection([[p[i] for i in seite] for seite in seiten], facecolor=BLAU, edgecolor=TINTE, alpha=0.22, linewidth=1))
    for vektor, name in ((u, "u"), (v, "v"), (w, "w")):
        ax.quiver(0, 0, 0, *vektor, color=TINTE, linewidth=2, arrow_length_ratio=0.12)
        ax.text(*(vektor * 1.1), name, fontsize=11, color=TINTE, fontweight="bold")
    _raum(ax, 4, f"u ∧ v ∧ w: Volumen {_zahl(np.linalg.det(np.array([u, v, w]).T))} = Determinante")
    _titel(fig, "Keilprodukt: Flächen und Volumen mit Orientierung")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()


# ----- Schritt 6: Clifford-Algebra nach Signatur -----
def clifford_figure(u, v, groesse=4, namen=(((0, 1), ""), ((0, 2), ""), ((2, 0), "Ebene"), ((3, 0), "Raum"), ((1, 3), "Raumzeit"),
                                            ((3, 1), ""), ((4, 1), "konform"))):
    """Links das Produkt u·v in den drei Signaturen der Ebene: Die Zahl folgt der Form, der Bivektor bleibt. In der Mitte
    die Vektoren mit v² = ±1 (Kreis oder Hyperbel) und die Bahn von a unter dem Exponential von ab. Rechts der Typ von
    Cl(p, q) als Matrixalgebra für p, q bis groesse; umrandet sind die Algebren aus namen (die Zeilen der Tabelle)."""
    zeilen = geometric.product_rows(u, v)
    flaeche = u[0] * v[1] - u[1] * v[0]
    fig = plt.figure(figsize=(13.5, 4.9))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.2, 1.0, 1.3], wspace=0.25, left=0.07, right=0.985, top=0.79, bottom=0.14)
    ax = fig.add_subplot(gs[0])
    vz = lambda zahl: "+1" if zahl > 0 else "−1"
    texte = [[f"{vz(z['quadrate'][0])}, {vz(z['quadrate'][1])}", _zahl(z["form"]), z["produkt"], vz(z["flaeche"])] for z in zeilen]
    nummern = [[0, 1, 0, 2 if z["flaeche"] < 0 else 3] for z in zeilen]
    _raster(ax, nummern, texte, [z["name"] for z in zeilen], ["a², b²", "g(u, v)", "u·v", "(ab)²"], "Das Produkt u·v in drei Signaturen",
            [LEER, GRUEN_HELL, BLAU_HELL, ORANGE_HELL], schrift=9.5,
            fuss=f"Die Zahl g(u, v) folgt der Form, der Bivektor {_zahl(flaeche)}·ab bleibt.\n(ab)² = −1: ab dreht (blau); (ab)² = +1: ab boostet (orange)")
    ax = fig.add_subplot(gs[1])
    grenze, t, w, schritte = 2.6, np.linspace(-1.7, 1.7, 200), np.linspace(0, 2 * np.pi, 200), np.array([0.0, 0.4, 0.8, 1.2])
    for steigung in (1, -1):
        ax.plot([-grenze, grenze], [-steigung * grenze, steigung * grenze], color=HELL, linewidth=1.2, zorder=1)
    ax.plot(np.cos(w), np.sin(w), color=BLAU, linewidth=2, zorder=3)
    for seite in (1, -1):
        ax.plot(seite * np.cosh(t), np.sinh(t), color=ORANGE, linewidth=2, zorder=3)
        ax.plot(np.sinh(t), seite * np.cosh(t), color=ORANGE, linewidth=1.4, linestyle="--", zorder=3)
    ax.scatter(np.cos(schritte), np.sin(schritte), color=BLAU_DUNKEL, s=26, zorder=5)
    ax.scatter(np.cosh(schritte), np.sinh(schritte), color=ORANGE_DUNKEL, s=26, zorder=5)
    _pfeil(ax, (0, 0), (1, 0), TINTE, 2.0)
    ax.text(0.5, -0.22, "a", fontsize=11, fontweight="bold", color=TINTE, ha="center")
    ax.text(-0.02, 0.42, "Kreis:\nDrehung", fontsize=8.5, color=BLAU_DUNKEL, ha="center", va="center")
    ax.text(1.3, -0.5, "Hyperbel:\nBoost", fontsize=8.5, color=ORANGE_DUNKEL, ha="left", va="center")
    ax.text(0.5, -0.17, "blau: Cl(2, 0), v² = +1 (in Cl(0, 2): −1)\norange: Cl(1, 1), v² = +1, gestrichelt −1; grau: v² = 0", transform=ax.transAxes,
            ha="center", va="top", fontsize=8.5, color=GRAU)
    ax.set_xlim(-grenze, grenze), ax.set_ylim(-grenze, grenze), ax.set_aspect("equal")
    _achse(ax, "Vektoren mit v² = ±1; Punkte: a unter exp(t·ab)", "a", "b")
    ax = fig.add_subplot(gs[2])
    farbe = {"ℝ": 1, "²ℝ": 2, "ℂ": 3, "ℍ": 4, "²ℍ": 5}
    marke = dict(namen)
    nummern = [[farbe[geometric.classify(p, q)[0]] for p in range(groesse + 1)] for q in range(groesse + 1)]
    texte = [[geometric.type_text(p, q) + ("\n" + marke[(p, q)] if marke.get((p, q)) else "") for p in range(groesse + 1)] for q in range(groesse + 1)]
    _raster(ax, nummern, texte, [f"q = {q}" for q in range(groesse + 1)], [f"p = {p}" for p in range(groesse + 1)],
            "Typ von Cl(p, q): Matrizen über ℝ, ℂ oder ℍ", [LEER, BLAU_HELL, "#a9c9f2", GRUEN_HELL, ORANGE_HELL, "#f7b592"], schrift=8.6,
            fuss="gleicher Typ auf jeder Diagonale p − q (Periode 8)\n²: zwei Kopien; Rand: die Zeilen der Tabelle")
    for (p, q) in marke:
        if p <= groesse and q <= groesse:
            ax.add_patch(plt.Rectangle((p - 0.47, q - 0.47), 0.94, 0.94, fill=False, edgecolor=TINTE, linewidth=1.5, zorder=6))
    _titel(fig, "Clifford-Algebra: v·v = Q(v). Die Signatur der Form legt das Produkt, die Geometrie und den Typ der Algebra fest")
    plt.show()


# ----- Schritt 7: geometrisches Produkt -----
def product_figure(u, v):
    """Links die beiden Teile des Produkts an den Vektoren: Projektion (Skalarprodukt) und Fläche (Keilprodukt). In der
    Mitte das Produkt uv als Punkt mit den Koordinaten (Zahl, Fläche). Rechts die Multiplikationstafel von Cl(3)."""
    u, v = np.asarray(u, float), np.asarray(v, float)
    fig = plt.figure(figsize=(13.5, 4.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.25])
    skalar, flaeche = u @ v, u[0] * v[1] - u[1] * v[0]
    ax = fig.add_subplot(gs[0])
    ax.add_patch(Polygon([(0, 0), u, u + v, v], closed=True, facecolor=ORANGE_HELL, edgecolor=ORANGE, linewidth=1.2, zorder=1))
    ax.text(0.04, 0.95, f"u ∧ v: Fläche {_zahl(flaeche)} (orange)", color="#c2410c", fontsize=10, ha="left", va="top", transform=ax.transAxes)
    fuss = (skalar / (u @ u)) * u
    ax.plot([v[0], fuss[0]], [v[1], fuss[1]], color=GRAU, linewidth=1, linestyle=":", zorder=3)
    ax.plot([0, fuss[0]], [0, fuss[1]], color=GRUEN, linewidth=5, alpha=0.55, solid_capstyle="butt", zorder=2)
    ax.text(fuss[0] * 0.5 + 0.1, fuss[1] * 0.5 - 0.32, f"u · v = {_zahl(skalar)}\n(Projektion von v auf u, mal |u|)", color=GRUEN, fontsize=9)
    for vektor, name, farbe in ((u, "u", BLAU), (v, "v", TINTE)):
        _pfeil(ax, (0, 0), tuple(vektor), farbe, 2.6)
        ax.text(*(vektor + np.array([0.06, 0.06])), name, color=farbe, fontsize=12, fontweight="bold")
    winkel = math.degrees(math.atan2(flaeche, skalar))
    start = math.degrees(math.atan2(u[1], u[0]))
    ax.add_patch(Arc((0, 0), 1.3, 1.3, theta1=start, theta2=start + winkel, color=TINTE, linewidth=1.2))
    ax.text(0.78, 0.62, f"{de(winkel, '.1f')}°", fontsize=9, color=TINTE)
    ax.set_xlim(-0.4, 3.5), ax.set_ylim(-0.6, 3.4), ax.set_aspect("equal")
    _achse(ax, "Zwei Vektoren: Projektion und Fläche", "a", "b")
    ax = fig.add_subplot(gs[1])
    betrag = math.hypot(skalar, flaeche)
    kreis = np.linspace(0, 2 * np.pi, 200)
    ax.plot(betrag * np.cos(kreis), betrag * np.sin(kreis), color=HELL, linewidth=1.2)
    for punkt, name, farbe in (((skalar, flaeche), "uv", BLAU), ((skalar, -flaeche), "vu", ORANGE)):
        _pfeil(ax, (0, 0), punkt, farbe, 2.4)
        ax.text(punkt[0] + 0.2, punkt[1] + (0.25 if punkt[1] > 0 else -0.5), f"{name} = {_zahl(punkt[0])} {'+' if punkt[1] > 0 else '−'} {_zahl(abs(punkt[1]))}·ab",
                color=farbe, fontsize=10, fontweight="bold")
    ax.add_patch(Arc((0, 0), 2.6, 2.6, theta1=0, theta2=winkel, color=TINTE, linewidth=1.2))
    ax.text(1.45, 0.35, f"{de(winkel, '.1f')}°", fontsize=9, color=TINTE)
    ax.text(-betrag * 0.95, betrag * 0.8, f"Radius |u||v| = {_zahl(betrag)}", fontsize=9, color=GRAU)
    ax.axhline(0, color=GRAU, linewidth=0.8), ax.axvline(0, color=GRAU, linewidth=0.8)
    ax.set_xlim(-betrag * 1.15, betrag * 1.6), ax.set_ylim(-betrag * 1.2, betrag * 1.2), ax.set_aspect("equal")
    _achse(ax, "Das Produkt als Punkt: wie eine komplexe Zahl", "Teil vom Grad 0 (Zahl)", "Teil vom Grad 2 (Koeffizient von ab)")
    ax = fig.add_subplot(gs[2])
    namen, zeichen, texte = geometric.table((1, 1, 1))
    _raster(ax, np.where(zeichen > 0, 1, 2), texte, namen, namen, "Cl(3): Zeile mal Spalte (orange: Vorzeichen −)", [LEER, BLAU_HELL, ORANGE_HELL], schrift=8.2)
    _titel(fig, "Geometrisches Produkt: uv = u·v + u∧v, eine Zahl und eine Fläche in einem Element")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()


# ----- Schritt 8: Raumzeit -----
def spacetime_figure(e, b, betas=np.linspace(0, 0.95, 60)):
    """Links die 16 Basiselemente der Raumzeit-Algebra nach Grad, gefärbt nach ihrem Quadrat. In der Mitte, welche Teile
    von ∇F die Testfelder haben. Rechts ein elektrisches Feld für bewegte Beobachter."""
    fig = plt.figure(figsize=(13.5, 4.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.15, 1.25, 1])
    ax = fig.add_subplot(gs[0])
    quadrate = spacetime.squares()
    breite = max(len(zeile) for zeile in quadrate)
    nummern, texte = np.zeros((5, breite), dtype=int), [["" for _ in range(breite)] for _ in range(5)]
    for grad, zeile in enumerate(quadrate):
        for k, (name, q) in enumerate(zeile):
            nummern[grad, k], texte[grad][k] = (1 if q > 0 else 2), name
    _raster(ax, nummern, texte, [f"Grad {k}" for k in range(5)], [""] * breite, "16 Basiselemente: Quadrat +1 (blau) oder −1 (orange)",
            [LEER, BLAU_HELL, ORANGE_HELL], schrift=8.5,
            fuss="Grad 2: drei Zeit-Raum-Flächen (E, Boosts),\ndrei Raum-Flächen (B, Drehungen)")
    ax = fig.add_subplot(gs[1])
    alg = spacetime.algebra()
    pseudo = alg.e(0, 1, 2, 3)
    spalten = [alg.e(i) for i in range(4)] + [pseudo * alg.e(i) for i in range(4)]
    felder = spacetime.test_fields()
    nummern, texte = np.zeros((len(felder), 8), dtype=int), [["" for _ in range(8)] for _ in felder]
    for i, (name, (ef, bf)) in enumerate(felder.items()):
        nf = spacetime.nabla(spacetime.field(ef, bf, alg))
        for j, basis in enumerate(spalten):
            (wort, _), = basis.teile.items()
            if wort in nf.teile:
                nummern[i, j], texte[i][j] = (1 if j < 4 else 2), ("ρ" if j == 0 else "J" if j < 4 else "≠ 0")
            else:
                texte[i][j] = "0"
    kurz = ["ebene Welle", "Welle, B umgedreht", "Punktladung, außen", "geladene Kugel, innen", "Draht mit Strom, innen"]
    _raster(ax, nummern, texte, kurz, ["γ₀", "γ₁", "γ₂", "γ₃", "Iγ₀", "Iγ₁", "Iγ₂", "Iγ₃"], "∇F für fünf Felder: Quellen (blau) und Verstöße (orange)",
            [LEER, BLAU_HELL, ORANGE_HELL], schrift=8.5, fuss="Grad 1: Ladung ρ und Strom J                    Grad 3: muss 0 sein")
    ax = fig.add_subplot(gs[2])
    e_bild, b_bild = spacetime.boost_curves(e, b, betas)
    ax.plot(betas, e_bild[:, 1], color=BLAU, linewidth=2.2, label="E′ quer zur Bewegung")
    ax.plot(betas, np.abs(b_bild[:, 2]), color=ORANGE, linewidth=2.2, label="|B′|")
    ax.plot(betas, np.sum(e_bild ** 2, axis=1) - np.sum(b_bild ** 2, axis=1), color=GRUEN, linewidth=2.2, linestyle="--", label="E′² − B′²")
    _achse(ax, "Ein Boost mischt E und B", "Geschwindigkeit β des Beobachters", "Feldstärke")
    ax.legend(fontsize=8.5, loc="upper left", frameon=False)
    _titel(fig, "Raumzeit-Algebra Cl(1, 3): Die Maxwell-Gleichungen sind die Teile vom Grad 1 und 3 der einen Gleichung ∇F = J")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    plt.show()


# ----- Schritt 9: Weyl-Algebra -----
def weyl_figure(u, v, stufen=4, grad=4):
    """Links a = d/dx und b = x auf den Monomen xᵏ. In der Mitte der Kommutator [aʲ, bᵏ] in symmetrischer Ordnung: orange,
    wo er gleich der Poisson-Klammer ist, grün mit Korrektur. Rechts Clifford- und Weyl-Algebra an u und v."""
    fig = plt.figure(figsize=(13.5, 4.8))
    gs = fig.add_gridspec(1, 3, width_ratios=[0.8, 1.6, 1.5], wspace=0.16, left=0.02, right=0.99, top=0.8, bottom=0.13)
    ax = fig.add_subplot(gs[0])
    for k in range(stufen + 1):
        ax.plot([0.32, 0.68], [k, k], color=TINTE, linewidth=2.2, zorder=3)
        ax.text(0.5, k + 0.13, "1" if k == 0 else "x" + (str(k).translate(quotients.HOCH) if k > 1 else ""), ha="center", fontsize=11, color=TINTE, fontweight="bold")
        if k < stufen:
            _pfeil(ax, (0.2, k + 0.08), (0.2, k + 0.92), ORANGE, 1.8)
            ax.text(0.14, k + 0.5, "·1", ha="right", va="center", fontsize=9.5, color=ORANGE_DUNKEL)
            _pfeil(ax, (0.8, k + 0.92), (0.8, k + 0.08), BLAU, 1.8)
            ax.text(0.86, k + 0.5, f"·{k + 1}", ha="left", va="center", fontsize=9.5, color=BLAU_DUNKEL)
    ax.text(0.2, stufen + 0.35, "b = x", ha="center", fontsize=10, color=ORANGE_DUNKEL, fontweight="bold")
    ax.text(0.8, stufen + 0.35, "a = d/dx", ha="center", fontsize=10, color=BLAU_DUNKEL, fontweight="bold")
    ax.text(0.5, -0.62, "(a·b − b·a)·xᵏ = (k + 1)·xᵏ − k·xᵏ = xᵏ", ha="center", fontsize=9.5, color=TINTE)
    ax.set_xlim(-0.1, 1.1), ax.set_ylim(-0.9, stufen + 0.7)
    _leer(ax, "Zwei Operatoren auf Polynomen")
    ax = fig.add_subplot(gs[1])
    nummern, texte = np.ones((grad, grad), dtype=int), [[""] * grad for _ in range(grad)]
    for j in range(1, grad + 1):
        for k in range(1, grad + 1):
            klassisch, korrektur = quotients.quantum_correction(j, k)
            texte[j - 1][k - 1] = quotients.monomial_text(klassisch) + ("\n+ " + quotients.monomial_text(korrektur) if korrektur else "")
            nummern[j - 1, k - 1] = 2 if korrektur else 1
    hoch = lambda x: [x + (str(k).translate(quotients.HOCH) if k > 1 else "") for k in range(1, grad + 1)]
    _raster(ax, nummern, texte, hoch("a"), hoch("b"), "Kommutator [aʲ, bᵏ], symmetrisch geordnet", [LEER, ORANGE_HELL, GRUEN_HELL], schrift=9.5,
            fuss="orange: gleich der Poisson-Klammer j·k·aʲ⁻¹bᵏ⁻¹     grün: mit Korrektur")
    ax.set_aspect("auto")
    ax = fig.add_subplot(gs[2])
    w, cl = quotients.heisenberg(), quotients.clifford([1, 1], ("a", "b"))
    x, y, p, q = w.vektor(u), w.vektor(v), cl.vektor(u), cl.vektor(v)
    halb = quotients.Fraction(1, 2)
    _kasten(ax, (2.0, 3.45), "Clifford: symmetrische Form g",
            [f"u·v + v·u = {p * q + q * p} = 2·g(u, v)", "es bleibt der antisymmetrische Teil", f"½(u·v − v·u) = {(p * q - q * p) * halb}"],
            BLAU_HELL, BLAU, breite=3.7, hoehe=1.45)
    _kasten(ax, (2.0, 1.6), "Weyl: antisymmetrische Form ω",
            [f"u·v − v·u = {x * y - y * x} = ω(u, v)", "es bleibt der symmetrische Teil", f"½(u·v + v·u) = {(x * y + y * x) * halb}"],
            ORANGE_HELL, ORANGE, breite=3.7, hoehe=1.45)
    ax.text(2.0, 0.42, f"u = {_zwei(u)},  v = {_zwei(v)}", ha="center", fontsize=9.5, color=GRAU)
    ax.set_xlim(0, 4.0), ax.set_ylim(0, 4.4)
    _leer(ax, "Die Form macht einen Teil des Produkts zur Zahl")
    _titel(fig, "Weyl-Algebra: a·b − b·a = 1. Bis Grad 2 ist der Kommutator die Poisson-Klammer, ab Grad 3 kommt eine Korrektur hinzu")
    plt.show()


# ----- Schritt 10: einhüllende Algebra -----
def enveloping_figure(u, v, spins=(0, 0.5, 1, 1.5, 2)):
    """Links dasselbe Produkt u·v mit drei Arten von Rest in der Relation: 0, eine Zahl, ein Vektor. In der Mitte die sechs
    Reihenfolgen von x, y, z in Normalform. Rechts der Wert des Casimir-Elements in den Darstellungen Spin j."""
    fig = plt.figure(figsize=(13.5, 4.9))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.3, 0.9, 1.15], wspace=0.3, left=0.02, right=0.985, top=0.79, bottom=0.14)
    ax = fig.add_subplot(gs[0])
    for k, (z, hell, rand) in enumerate(zip(quotients.rest_rows(u, v), (LEER, ORANGE_HELL, GRUEN_HELL), (GRAU, ORANGE, GRUEN))):
        _kasten(ax, (2.0, 3.95 - 1.5 * k), f"{z['name']}: {z['rest']}",
                [z["relation"], f"u·v = {z['produkt']}", f"u·v − v·u = {z['kommutator']}"], hell, rand, breite=3.8, hoehe=1.3)
    ax.text(2.0, 0.0, f"u = {_zwei(u).replace('a', 'x').replace('b', 'y')},  v = {_zwei(v).replace('a', 'x').replace('b', 'y')};  "
            "in so(3) ist [u, v] das Kreuzprodukt u × v", ha="center", va="bottom", fontsize=9, color=GRAU)
    ax.set_xlim(0, 4.0), ax.set_ylim(0, 4.7)
    _leer(ax, "Der Rest in der Relation y·x = x·y − Rest")
    ax = fig.add_subplot(gs[1])
    folgen, spalten = quotients.orderings(), ["xyz", "x²", "y²", "z²"]
    fehlt = {monom for _, teile in folgen for monom in teile} - set(spalten)
    if fehlt:
        raise ValueError(f"Monome ohne Spalte: {sorted(fehlt)}")
    texte = [[("1" if s == "xyz" else ("+1" if teile[s] > 0 else "−1")) if s in teile else "" for s in spalten] for _, teile in folgen]
    nummern = [[(1 if s == "xyz" else 2) if s in teile else 0 for s in spalten] for _, teile in folgen]
    _raster(ax, nummern, texte, [name for name, _ in folgen], spalten, "Sechs Reihenfolgen in Normalform", [LEER, BLAU_HELL, GRUEN_HELL],
            schrift=9.5, fuss="Grad 3 ist immer xyz (blau);\ndie Reihenfolge ändert nur den Grad 2 (grün)")
    ax = fig.add_subplot(gs[2])
    werte = quotients.casimir_values(spins)
    j = np.linspace(0, max(spins) + 0.2, 100)
    ax.plot(j, j * (j + 1), color=HELL, linewidth=1.6, label="j(j + 1)", zorder=2)
    ax.scatter([w["j"] for w in werte], [-w["wert"] for w in werte], color=GRUEN, s=55, zorder=5, label="−C in der Darstellung Spin j")
    zusatz = {0.5: " (Pauli)", 1: " (Drehmatrizen)"}
    for w in werte:
        ax.annotate(f"{_zahl(abs(w['wert']))}\n{w['dimension']}×{w['dimension']}{zusatz.get(w['j'], '')}", (w["j"], -w["wert"]),
                    textcoords="offset points", xytext=(8, -4), ha="left", va="top", fontsize=8.5, color=TINTE)
    ax.set_xticks(list(spins), [quotients.spin_text(s) for s in spins])
    ax.set_xlim(-0.15, max(spins) + 0.75), ax.set_ylim(-1.2, max(spins) * (max(spins) + 1) + 0.9)
    ax.legend(fontsize=8.5, loc="upper left", frameon=False)
    _achse(ax, "Casimir-Element C = x² + y² + z² je Darstellung", "Spin j", "−C = j(j + 1)")
    _titel(fig, "Einhüllende Algebra U(so(3)): u·v − v·u = [u, v]. Der Rest der Relation ist ein Vektor; das Zentrum unterscheidet die Darstellungen")
    plt.show()


# ----- Schritt 3: Fermionen und Bosonen -----
def overview_figure(moden=2):
    """Von der Form zum Grad 2, je Zeile von links nach rechts: Algebra ohne Form, Form einschalten (durchgezogen) und
    zurück (gestrichelt, gr), der Teil vom Grad 2, seine Lie-Algebra und Gruppe, die Anwendung im Quantencomputer.
    Grün = symmetrisch, Violett = antisymmetrisch: In jeder Zeile haben Form und Grad 2 entgegengesetzte Symmetrie."""
    m = 2 * moden
    so = len(quotients.quadratics(quotients.clifford([1] * m)))
    sp = len(quotients.quadratics(quotients.weyl(np.kron(np.eye(moden, dtype=int), [[0, 1], [-1, 0]]))))
    spalten = [1.1, 4.4, 7.3, 10.1, 12.9]
    koepfe = ["ohne Form (klassisch)", "mit Form (quantisiert)", "Teil vom Grad 2", "Lie-Algebra → Gruppe", "Quantencomputer"]
    zeilen = [
        dict(y=3.55, hell=BLAU_HELL, rand=BLAU, form="+ Form Q", art="symmetrisch", form_farbe=GRUEN_DUNKEL, zurück="gr: Q → 0", satz="(Chevalley)",
             grad_hell=VIOLETT_HELL, grad_rand=VIOLETT,
             kästen=[("Λ(V)", ["v·v = 0", "Differentialformen"]), ("Cl(V, Q)", ["v·v = Q(v)", "Fermionen, CAR"]),
                     ("Λ²V", ["antisymmetrisch", "¼[eᵢ, eⱼ]"]), (f"so({m}) → Spin({m})", ["Drehungen", f"{so} Erzeuger"]),
                     ("freie Fermionen", ["Matchgates", "nicht mehr frei ab Grad 4"])]),
        dict(y=1.2, hell=ORANGE_HELL, rand=ORANGE, form="+ Form ω", art="antisymmetrisch", form_farbe=VIOLETT, zurück="gr: ħ → 0", satz="(PBW)",
             grad_hell=GRUEN_HELL, grad_rand=GRUEN,
             kästen=[("S(V)", ["u·v − v·u = 0", "klassische Observablen"]), ("W(V, ω)", ["u·v − v·u = ω(u, v)", "Bosonen, CCR"]),
                     ("Sym²V", ["symmetrisch", "½{rᵢ, rⱼ}"]), (f"sp({m}) → Mp({m})", ["Scherungen, Stauchungen", f"{sp} Erzeuger"]),
                     ("Gaußsche Optik", ["Clifford-Gatter", "Magic ab Grad 3"])]),
    ]
    fig, ax = plt.subplots(figsize=(13.5, 5.2))
    breite, hoehe = 2.0, 1.2
    for x, kopf in zip(spalten, koepfe):
        ax.text(x, 4.75, kopf, ha="center", fontsize=10, color=GRAU, fontweight="bold")
    for z in zeilen:
        y = z["y"]
        for k, (x, (titel, texte)) in enumerate(zip(spalten, z["kästen"])):
            hell, rand = (z["grad_hell"], z["grad_rand"]) if k == 2 else (z["hell"], z["rand"])
            _kasten(ax, (x, y), titel, texte, hell, rand, breite=breite, hoehe=hoehe)
        links, rechts = spalten[0] + breite / 2 + 0.08, spalten[1] - breite / 2 - 0.08
        _pfeil(ax, (links, y + 0.2), (rechts, y + 0.2), z["form_farbe"], 1.8, z=2)
        _pfeil(ax, (rechts, y - 0.25), (links, y - 0.25), GRAU, 1.2, z=2, linestyle="--")
        mitte = (links + rechts) / 2
        ax.text(mitte, y + 0.66, z["form"], ha="center", fontsize=9.5, color=z["form_farbe"], fontweight="bold")
        ax.text(mitte, y + 0.37, z["art"], ha="center", fontsize=9, color=z["form_farbe"])
        ax.text(mitte, y - 0.55, z["zurück"], ha="center", fontsize=9, color=GRAU)
        ax.text(mitte, y - 0.82, z["satz"], ha="center", fontsize=9, color=GRAU)
        for a, b in zip(spalten[1:-1], spalten[2:]):
            _pfeil(ax, (a + breite / 2 + 0.08, y), (b - breite / 2 - 0.08, y), GRAU, 1.3, z=2)
    ax.text(0.1, 0.05, "grün: symmetrisch", fontsize=9.5, color=GRUEN_DUNKEL, fontweight="bold")
    ax.text(2.25, 0.05, "violett: antisymmetrisch", fontsize=9.5, color=VIOLETT, fontweight="bold")
    ax.text(5.15, 0.05, "In jeder Zeile haben die Form und der Teil vom Grad 2 entgegengesetzte Symmetrie.", fontsize=9.5, color=TINTE)
    ax.set_xlim(0, 14.0), ax.set_ylim(-0.1, 5.1)
    _leer(ax)
    _titel(fig, f"Form und Grad 2 für {moden} Moden: Eine symmetrische Form gibt einen antisymmetrischen Grad 2 (so), eine antisymmetrische einen symmetrischen (sp)")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    plt.show()
