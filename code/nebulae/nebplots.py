"""Notebook nebulae, Schritte 1 bis 3: Abbildungen zu den Gasnebeln (Karte, Weitfeld, Schmalbandbild, Ionisation).

Farben, Auflösung und Hilfen für Himmelsbilder kommen aus galplots.py im Notebook galaxies.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Circle, Polygon

import images
import nebulae
from galplots import DPI, DPI_FOTO, DUNKEL, _achse, _foto, _himmel, _kompass, _titel, de

ART_FARBE = {"HII": "#ff5c8a", "PN": "#3ddc97", "SNR": "#c77dff", "RNe": "#4dabf7"}
LINIE_FARBE = {"f673n": "#d62728", "f657n": "#2e9e5b", "f502n": "#2f6fd0"}
KANAL = {"rot": (1.0, 0.25, 0.2), "grün": (0.3, 1.0, 0.4), "blau": (0.35, 0.6, 1.0)}


_zehner = nebulae._zehner


# --------------------------------------------------------------------------------------------- Schritt 1: Auswahl

def sample_figure(katalog, wasserstoff=None, namen=("M 1", "M 16", "M 42", "M 57")):
    """Links die Nebel am Himmel in galaktischen Koordinaten über der Karte des neutralen Wasserstoffs, rechts ihre Durchmesser.

    wasserstoff: Feld aus nebulae.hydrogen_map (None: leerer Hintergrund); namen: Nebel, die beschriftet werden.
    """
    hier = katalog[katalog["ort"] == "Milchstraße"]
    fig = plt.figure(dpi=DPI, figsize=(15, 5.6))
    raster = GridSpec(1, 2, width_ratios=[2.5, 1], wspace=0.16)
    ax = fig.add_subplot(raster[0])
    ax.set_facecolor("black")
    if wasserstoff is not None:
        bild = ax.imshow(np.log10(wasserstoff), origin="lower", extent=[180, -180, -90, 90], cmap="bone", vmin=19.9, vmax=22.3, interpolation="antialiased")
        leiste = fig.colorbar(bild, ax=ax, orientation="horizontal", fraction=0.05, pad=0.13, aspect=45, ticks=[20, 21, 22])
        leiste.ax.set_xticklabels(["10²⁰", "10²¹", "10²²"])
        leiste.set_label("neutraler Wasserstoff (H I, 21-cm-Linie): Atome je cm² entlang der Sichtlinie", fontsize=9)
    for art, farbe in ART_FARBE.items():
        teil = hier[hier["art"] == art]
        ax.scatter(teil["l"], teil["b"], s=26, color=farbe, edgecolor="black", linewidth=0.4, label=f"{nebulae.ARTEN[art][0]} ({len(teil)})", zorder=3)
    fremd = katalog[katalog["ort"] != "Milchstraße"]
    ax.scatter(fremd["l"], fremd["b"], s=9, color="white", alpha=0.7, zorder=2, label=f"Nebel in Nachbargalaxien ({len(fremd)})")
    for galaxie, gruppe in fremd.groupby("ort"):
        ax.annotate(galaxie, (gruppe["l"].mean(), gruppe["b"].mean()), (8, 8), textcoords="offset points", color="white", fontsize=8.5)
    for name in namen:
        zeile = hier[hier["name"] == name]
        if len(zeile):
            ax.annotate(name, (zeile["l"].iloc[0], zeile["b"].iloc[0]), (6, 6), textcoords="offset points", color="white", fontsize=8.5)
    ax.set_xlim(180, -180)
    ax.set_ylim(-90, 90)
    ax.set_xticks([180, 90, 0, -90, -180])
    ax.set_xticklabels(["180°", "90°", "0° (Zentrum)", "270°", "180°"])
    ax.set_yticks([-90, -45, 0, 45, 90])
    ax.set_yticklabels([f"{de(t, 0)}°" for t in (-90, -45, 0, 45, 90)])
    ax.set_xlabel("galaktische Länge l")
    ax.set_ylabel("galaktische Breite b")
    ax.set_title("Lage am Himmel: Die Ebene der Milchstraße ist die Linie b = 0°", fontsize=10.5, color=DUNKEL)
    ax.legend(loc="lower left", fontsize=8, ncol=2, framealpha=0.85)

    ax = fig.add_subplot(raster[1])
    zufall = np.random.default_rng(1)
    arten = [a for a in ART_FARBE if hier[hier["art"] == a]["durchmesser"].notna().any()]
    for stelle, art in enumerate(arten):
        werte = hier[(hier["art"] == art)]["durchmesser"].dropna()
        ax.scatter(werte, stelle + zufall.uniform(-0.25, 0.25, len(werte)), s=18, color=ART_FARBE[art], edgecolor=DUNKEL, linewidth=0.3, alpha=0.85)
        if len(werte) >= 3:
            ax.plot([werte.median()] * 2, [stelle - 0.38, stelle + 0.38], color=DUNKEL, lw=1.6)
            ax.text(werte.median(), stelle + 0.42, f"Median {de(werte.median(), 1)} pc ({len(werte)} Nebel)", ha="center", va="bottom", fontsize=8.5, color=DUNKEL)
    ax.set_xscale("log")
    ax.set_yticks(range(len(arten)))
    ax.set_yticklabels([nebulae.ARTEN[a][0].replace(" ", "\n").replace("-Ü", "-\nÜ") for a in arten], fontsize=9)
    ax.set_ylim(-0.6, len(arten) - 0.2)
    _achse(ax, "Durchmesser (Winkelgröße × Entfernung, SIMBAD)", "Durchmesser in pc")
    _titel(fig, "Gasnebel mit Messier- oder NGC-Nummer: Lage am Himmel und Größe")
    _foto(fig)


# ---------------------------------------------------------------------------- Schritt 2: Weitfeld und Schmalbandbild

def _pc_balken(ax, pc_je_einheit, einheit="′", farbe="white"):
    """Maßstabsbalken unten links in Parsec; die Achsen stehen in Bogenminuten oder Pixeln (pc_je_einheit rechnet um)."""
    (x_links, x_rechts), (y_unten, y_oben) = ax.get_xlim(), ax.get_ylim()
    richtung, breite, hoehe = np.sign(x_rechts - x_links), abs(x_rechts - x_links), y_oben - y_unten
    ziel = 0.22 * breite * pc_je_einheit
    laenge = min((0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50), key=lambda k: abs(np.log(k / ziel)))
    strecke = laenge / pc_je_einheit
    x0, y0 = x_links + richtung * 0.04 * breite, y_unten + 0.05 * hoehe
    ax.plot([x0, x0 + richtung * strecke], [y0, y0], color=farbe, lw=2.5, solid_capstyle="butt")
    ax.text(x0 + richtung * strecke / 2, y0 + 0.015 * hoehe, f"{laenge:g} pc".replace(".", ","), color=farbe, ha="center", va="bottom", fontsize=9)


def _versatz(nebel, ra, dec):
    """Lage am Himmel relativ zum Nebel in Bogenminuten: (nach Osten, nach Norden)."""
    return (np.asarray(ra) - nebel["ra"]) * np.cos(np.radians(nebel["dec"])) * 60, (np.asarray(dec) - nebel["dec"]) * 60


def _rahmen(nebel, daten):
    """Ecken des Schmalbandbildes am Himmel, als Versatz zum Nebel in Bogenminuten."""
    hoehe, breite = next(iter(daten["bilder"].values())).shape
    ra, dec = daten["wcs"].wcs_pix2world([0, breite, breite, 0], [0, 0, hoehe, hoehe], 0)
    return np.column_stack(_versatz(nebel, ra, dec))


def _sichtbar(weit):
    """Farbbild im sichtbaren Licht und sein Titel. VPHAS+: rot = Hα, blau = g, grün = Mischung aus r und g; DSS2: rote und blaue Platte."""
    b = weit["bilder"]
    if weit["quelle"] == "VPHAS+":
        linie, r, g = (nebulae.normal(nebulae.fill(b[n])) for n in ("Hα", "r", "g"))       # maskierte Pixel aus der Umgebung füllen
        kanaele = [linie, 0.4 * r + 0.6 * g, g]
        text = "Sichtbares Licht (VPHAS+): rot = Linie Hα (656 nm), grün und blau = Bänder r und g\nrot leuchtet der ionisierte Wasserstoff (H II), dunkel davor: Staub im neutralen Gas"
    else:
        rot, blau = (nebulae.normal(b[n], 99.5) for n in ("rot", "blau"))
        kanaele = [rot, 0.5 * (rot + blau), blau]
        text = "Sichtbares Licht (DSS2): rot = rote Platte mit der Linie Hα, blau = blaue Platte\nrot leuchtet der ionisierte Wasserstoff (H II)"
    return nebulae.composite([np.nan_to_num(k) for k in kanaele], weich=0.12, saettigung=1.3, kontrast=(40, 0.25, 0.02)), text


def _infrarot(weit):
    """Farbbild aus drei Bändern von WISE: rot = 22 µm, grün = 12 µm, blau = 3,4 µm."""
    kanaele = [np.nan_to_num(nebulae.normal(weit["bilder"][n], 99.5, 5), nan=1.0) for n in ("W4", "W3", "W1")]      # leere Pixel: der Detektor war gesättigt
    return nebulae.composite(kanaele, weich=0.2, saettigung=1.2, kontrast=(40, 0.2, 0.02))


def _hell(weit):
    """Das Bild im sichtbaren Licht, in dem der ionisierte Wasserstoff leuchtet (Hα oder rote Platte), gestreckt auf 0 bis 1, und sein Name."""
    band, name = ("Hα", "VPHAS+, Linie Hα") if weit["quelle"] == "VPHAS+" else ("rot", "DSS2, rote Platte")
    bild = np.clip(np.nan_to_num(nebulae.normal(weit["bilder"][band])), 0, None)
    return np.clip(np.arcsinh(bild / 0.15) / np.arcsinh(1 / 0.15), 0, 1), name


def wide_figure(nebel, weit, daten=None):
    """Weitfeld um den Nebel: links sichtbares Licht, rechts Infrarot (WISE); der Rahmen zeigt das Feld des Hubble-Bildes."""
    b, tafeln = weit["bilder"], []
    if all(n in b for n in (nebulae.SICHTBAR if weit["quelle"] == "VPHAS+" else nebulae.PLATTEN)):
        tafeln.append(_sichtbar(weit))
    if all(n in b for n in nebulae.INFRAROT):
        tafeln.append((_infrarot(weit), "Infrarot (WISE): rot = 22 µm, grün = 12 µm, blau = 3,4 µm\nrot: warmer Staub im ionisierten Gas; grün: Moleküle (PAH) am Rand zum neutralen Gas"))
    if not tafeln:
        print("Für das Weitfeld fehlen in diesem Lauf die Bilder.")
        return
    pc, feld = nebel["entfernung"] * np.radians(1 / 60), weit["feld"]      # Parsec je Bogenminute
    fig, achsen = plt.subplots(1, len(tafeln), dpi=DPI_FOTO, figsize=(7 * len(tafeln), 7.4), squeeze=False)
    for ax, (bild, text) in zip(achsen[0], tafeln):
        _himmel(ax, bild, feld)
        if np.isfinite(pc):
            _pc_balken(ax, pc)
        _kompass(ax, feld)
        if daten is not None:
            ax.add_patch(Polygon(_rahmen(nebel, daten), closed=True, fill=False, ec="white", lw=1.1))
        ax.set_title(text, fontsize=10, color=DUNKEL)
    zusatz = f" = {de(feld * 60 * pc, 0)} pc" if np.isfinite(pc) else ""
    _titel(fig, f"{nebel['name']} im Weitfeld: {de(feld * 60, 0)}′{zusatz} Kantenlänge" + ("; Rahmen: Feld des Hubble-Bildes" if daten is not None else ""))
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    _foto(fig)


def _zuschnitt(gueltig, anteil=0.9, rand=0.03):
    """Zeilen und Spalten, in denen fast alle Pixel gültig sind, ohne den verrauschten Rand: (Zeile von, bis, Spalte von, bis)."""
    zeilen, spalten = (np.flatnonzero(gueltig.mean(axis=achse) > anteil) for achse in (1, 0))
    dz, ds = int(rand * len(zeilen)), int(rand * len(spalten))
    return zeilen[0] + dz, zeilen[-1] + 1 - dz, spalten[0] + ds, spalten[-1] + 1 - ds


def _richtung(ax, daten, farbe="white"):
    """Pfeile nach Norden und Osten für ein Bild, dessen Achsen in Pixeln der Datei stehen."""
    (x_links, x_rechts), (y_unten, y_oben) = ax.get_xlim(), ax.get_ylim()
    x0, y0, l = x_links + 0.9 * (x_rechts - x_links), y_unten + 0.1 * (y_oben - y_unten), 0.06 * (y_oben - y_unten)
    ra, dec = daten["wcs"].wcs_pix2world(x0, y0, 0)
    schritt = 1 / 60
    for wort, (dra, ddec) in (("N", (0, schritt)), ("O", (schritt / np.cos(np.radians(dec)), 0))):
        x1, y1 = daten["wcs"].wcs_world2pix(ra + dra, dec + ddec, 0)
        v = np.array([x1 - x0, y1 - y0]) / np.hypot(x1 - x0, y1 - y0) * l
        ax.annotate("", (x0 + v[0], y0 + v[1]), (x0, y0), arrowprops=dict(arrowstyle="-|>", color=farbe, lw=1.2))
        ax.text(x0 + 1.35 * v[0], y0 + 1.35 * v[1], wort, color=farbe, ha="center", va="center", fontsize=9)


def pillars_figure(nebel, daten):
    """Das Schmalbandbild des Hubble-Teleskops: groß das Farbbild in der Hubble-Palette, rechts die drei Linien einzeln."""
    if daten is None:
        return
    farbe, (einzeln, gueltig) = nebulae.palette(daten), nebulae.lines(daten)
    z0, z1, s0, s1 = _zuschnitt(gueltig)
    grenzen = [s0, s1, z0, z1]
    pc = nebel["entfernung"] * daten["skala"] / 206265                   # Parsec je Pixel
    hoehe = 10.2
    fig = plt.figure(dpi=DPI_FOTO, figsize=(hoehe * (s1 - s0) / (z1 - z0) * 4 / 3 + 0.4, hoehe + 0.8))
    raster = GridSpec(3, 2, width_ratios=[3, 1], wspace=0.02, hspace=0.2)
    ax = fig.add_subplot(raster[:, 0])
    ax.imshow(farbe[z0:z1, s0:s1], origin="lower", extent=grenzen, interpolation="antialiased")
    _pc_balken(ax, pc)
    _richtung(ax, daten)
    ax.set_title(f"rot = [S II] 672 nm, grün = Hα 656 nm, blau = [O III] 501 nm; {de((s1 - s0) * daten['skala'] / 60, 1)}′ × {de((z1 - z0) * daten['skala'] / 60, 1)}′ = "
                 f"{de((s1 - s0) * pc, 1)} pc × {de((z1 - z0) * pc, 1)} pc", fontsize=10.5, color=DUNKEL)
    ax.set_xticks([])
    ax.set_yticks([])
    for zeile, (kuerzel, (linie, nm, kanal, text)) in enumerate(nebulae.LINIEN.items()):
        ax = fig.add_subplot(raster[zeile, 1])
        hell = np.arcsinh(np.clip(einzeln[kuerzel][z0:z1, s0:s1], 0, None) / 0.25) / np.arcsinh(1 / 0.25)
        ax.imshow(np.clip(hell[..., None] * np.asarray(KANAL[kanal]), 0, 1), origin="lower", interpolation="antialiased")
        ax.set_title(f"{linie}, {nm} nm ({kanal})\n{text.split(':')[0]}", fontsize=9, color=DUNKEL)
        ax.set_xticks([])
        ax.set_yticks([])
    _titel(fig, f"{nebel['name']} mit dem Hubble-Teleskop (Kamera WFC3, 2014): die Säulen im Licht dreier Emissionslinien", y=0.985)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.925, bottom=0.01)
    _foto(fig)


# ----------------------------------------------------------------------- Schritt 3: Strömgren-Kugel und Front

def ionisation_figure(nebel, sterne, radius, weit, daten=None, schnitt=None, rand=140):
    """Oben: die O-Sterne im Weitfeld und der Radius der Strömgren-Kugel gegen die Dichte. Unten: der Schnitt durch die Ionisationsfront.

    radius: Radius des hellen Nebels in Bogenminuten; rand: halbe Kantenlänge des Ausschnitts um den Schnitt in Pixeln.
    Ohne Schmalbandbild (daten oder schnitt None) entsteht nur die obere Zeile.
    """
    if sterne.empty:
        return
    unten = daten is not None and schnitt is not None
    pc = nebel["entfernung"] * np.radians(1 / 60)
    r_pc, q = radius * pc, sterne["q"].sum()
    fig, achsen = plt.subplots(2 if unten else 1, 2, dpi=DPI, figsize=(13.5, 12.2 if unten else 6.2), squeeze=False)

    ax = achsen[0, 0]
    bild, band = _hell(weit)
    feld = weit["feld"]
    _himmel(ax, bild, feld, vmin=0, vmax=1)
    ost, nord = _versatz(nebel, sterne["ra"], sterne["dec"])
    mitte = (np.average(ost, weights=sterne["q"]), np.average(nord, weights=sterne["q"]))
    ax.scatter(ost, nord, s=30 + 260 * sterne["q"] / sterne["q"].max(), facecolor="none", edgecolor="#4dabf7", linewidth=1.5, label="O-Sterne (Fläche ∝ ionisierende Photonen)")
    ax.add_patch(Circle(mitte, radius, fill=False, ec="#ff5c8a", lw=1.5, ls="--", label=f"Radius {radius:g}′ = {de(r_pc, 1)} pc"))
    if daten is not None:
        ax.add_patch(Polygon(_rahmen(nebel, daten), closed=True, fill=False, ec="white", lw=1.0, label="Feld des Hubble-Bildes"))
    _pc_balken(ax, pc)
    ax.legend(loc="upper right", fontsize=8.5, framealpha=0.85)
    ax.set_title(f"{band}: {len(sterne)} O-Sterne liefern {_zehner(q)} ionisierende Photonen je Sekunde", fontsize=10.5, color=DUNKEL)

    ax = achsen[0, 1]
    dichte = np.logspace(0, 4, 200)
    erster = sterne.iloc[0]
    kurven = [(q, f"alle {len(sterne)} O-Sterne", "#c8443c", 2.4), (erster["q"], f"nur {erster['name']} ({erster['sp_type']})", "#e08a1e", 1.6),
              (10 ** nebulae.LOG_Q["V"][-2], "ein Stern vom Typ O9 V", "#2f6fd0", 1.6)]
    for photonen, text, farbe, breite in kurven:
        ax.loglog(dichte, nebulae.stromgren(photonen, dichte), color=farbe, lw=breite, label=f"{text}: Q = {_zehner(photonen)} s⁻¹")
    n = nebulae.density(q, r_pc)
    ax.axhline(r_pc, color="#ff5c8a", ls="--", lw=1.5)
    ax.text(1.15, r_pc * 1.08, f"beobachteter Radius {de(r_pc, 1)} pc", color="#c2255c", fontsize=9, va="bottom")
    ax.plot([n], [r_pc], "o", color=DUNKEL, ms=7, zorder=5)
    ax.annotate(f"mittlere Dichte\n{n:.0f} Atome je cm³", (n, r_pc), (14, 18), textcoords="offset points", fontsize=9.5, color=DUNKEL,
                arrowprops=dict(arrowstyle="-", color=DUNKEL, lw=0.8))
    ax.set_xlim(1, 1e4)
    ax.legend(loc="lower left", fontsize=8.5)
    _achse(ax, "Strömgren-Kugel: Radius, bis zu dem die Photonen den Wasserstoff ionisieren\nR = (3Q / (4π n² α))^(1/3), α = 2,59·10⁻¹³ cm³/s bei 10 000 K",
           "Dichte n des Gases in Atomen je cm³", "Radius R in pc")

    if unten:
        (x0, y0), (x1, y1) = schnitt["start"], schnitt["ende"]
        mx, my = (x0 + x1) // 2, (y0 + y1) // 2
        farbe = nebulae.palette(daten)
        hoehe, breite = farbe.shape[:2]
        a, b, c, d = max(mx - rand, 0), min(mx + rand, breite), max(my - rand, 0), min(my + rand, hoehe)
        ax = achsen[1, 0]
        ax.imshow(farbe[c:d, a:b], origin="lower", extent=[a, b, c, d], interpolation="antialiased")
        ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="-|>", color="white", lw=1.8))
        ax.text(x1, y1 + 0.03 * (d - c), "Schnitt", color="white", ha="center", va="bottom", fontsize=9.5)
        sx, sy = daten["wcs"].wcs_world2pix(np.average(sterne["ra"], weights=sterne["q"]), np.average(sterne["dec"], weights=sterne["q"]), 0)
        v = np.array([sx - mx, sy - my]) / np.hypot(sx - mx, sy - my)
        p0 = np.array([a + 0.14 * (b - a), c + 0.14 * (d - c)]) if v[0] > 0 else np.array([a + 0.86 * (b - a), c + 0.14 * (d - c)])
        ax.annotate("", p0 + 0.18 * (b - a) * v, p0, arrowprops=dict(arrowstyle="-|>", color="#4dabf7", lw=1.8))
        ax.text(*(p0 + 0.21 * (b - a) * v), "zu den\nO-Sternen", color="#4dabf7", ha="center", va="bottom", fontsize=9)
        ax.set_xlim(a, b)
        ax.set_ylim(c, d)
        _pc_balken(ax, nebel["entfernung"] * daten["skala"] / 206265)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title("Spitze einer Säule im Schmalbandbild (rot [S II], grün Hα, blau [O III])", fontsize=10.5, color=DUNKEL)

        ax = achsen[1, 1]
        s = schnitt["s"]
        ax.axvspan(s.min(), 0, color="#8d6e63", alpha=0.16)
        ax.axvspan(0, s.max(), color="#4dabf7", alpha=0.10)
        ax.text(s.min() + 0.03 * np.ptp(s), 1.5, "neutrales Gas\n(H I, im Inneren H₂)", fontsize=9.5, color="#5d4037", va="top")
        ax.text(s.max() - 0.03 * np.ptp(s), 1.5, "ionisiertes Gas\n(H II)", fontsize=9.5, color="#1c5fa8", va="top", ha="right")
        for kuerzel, (linie, nm, _, _) in nebulae.LINIEN.items():
            ax.plot(s, schnitt["profil"][kuerzel], color=LINIE_FARBE[kuerzel], lw=2, label=f"{linie} {nm} nm: Maximum bei {schnitt['spitze'][kuerzel]:.0f} AE")
            ax.axvline(schnitt["spitze"][kuerzel], color=LINIE_FARBE[kuerzel], lw=0.9, ls=":")
        ax.set_ylim(0, 1.54)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.set_xlim(s.min(), s.max())
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, 0.9), fontsize=8.5)
        _achse(ax, f"Helligkeit der drei Linien entlang des Schnitts (1 Pixel = {schnitt['je_pixel']:.0f} AE)",
               "Weg entlang des Schnitts in AE (0 = Maximum von [S II], nach rechts zu den Sternen)", "Helligkeit (Minimum 0, Maximum 1)")
    _titel(fig, f"{nebel['name']}: wie weit die O-Sterne das Gas ionisieren" + (" und wie die Grenze zum neutralen Gas aussieht" if unten else ""))
    fig.tight_layout(rect=[0, 0, 1, 0.975])
    _foto(fig)
