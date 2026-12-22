"""Abbildungen des Notebooks galaxies: Katalog, Steckbrief, Bilder je Band, Farbbilder, Hubble-Mosaik, Seitenansicht.
Farben, Auflösung und Hilfen für Himmelsbilder nutzt auch nebplots.py für die Nebel (Schritte 6 bis 8).

Die Funktionen zeichnen nur. Abfragen stehen in catalog.py und images.py, Rechnungen in structure.py.
"""
import io

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Ellipse, Rectangle

import images
import structure

FARBE = {"Gammastrahlung": "#5b3c88", "Röntgen": "#8e44ad", "UV": "#2f6fd0", "sichtbar": "#2e9e5b", "nahes IR": "#e08a1e",
         "Staub": "#c8443c", "Radio": "#5f6b76"}
KLASSEN = {"Spirale": "#2f6fd0", "elliptisch": "#c8443c", "linsenförmig": "#e08a1e", "irregulär": "#2e9e5b", "ohne Angabe": "#9aa3ab"}
DUNKEL = "#1d2733"
DPI = 200         # Auflösung der Abbildungen mit Himmelsbildern; das Notebook zeigt sie als JPEG (siehe _foto)
DPI_FOTO = 200    # Auflösung der großen Farbbilder in Schritt 4 (200 dpi: etwa so fein wie die Daten, 2026-12-21)
# Wellenlängenbereiche in µm: Name, untere und obere Grenze, Farbe, was dort leuchtet, was man daraus bestimmt
SPEKTRUM = [
    ("Röntgen", 1e-4, 1e-2, FARBE["Röntgen"], "heißes Gas (10⁶ bis 10⁷ K),\nNeutronensterne und\nSchwarze Löcher mit Begleiter", "Supernovae,\naktiver Kern"),
    ("UV", 1e-2, 0.38, FARBE["UV"], "junge massereiche Sterne\n(jünger als 100 Mio. Jahre)", "Sternentstehung\nohne Staub"),
    ("sichtbar", 0.38, 0.8, FARBE["sichtbar"], "Sterne aller Alter,\nGasnebel (Hα);\nStaub schluckt Licht", "Form, Farbe,\nAlter der Sterne"),
    ("nahes IR", 0.8, 5.0, FARBE["nahes IR"], "alte, kühle Sterne;\nStaub ist fast durchsichtig", "Masse\nder Sterne"),
    ("mittleres und fernes IR", 5.0, 1e3, FARBE["Staub"], "Staub, den Sterne heizen\n(warm 100 K, kalt 20 K)", "Sternentstehung\nhinter Staub"),
    ("Radio", 1e3, 1e7, FARBE["Radio"], "schnelle Elektronen im\nMagnetfeld (Synchrotron),\natomarer Wasserstoff (21 cm)", "Gas, Magnetfeld,\nRotation"),
]


def de(x, stellen=1):
    return f"{x:.{stellen}f}".replace(".", ",").replace("-", "−")


def _karte(farbe):
    return LinearSegmentedColormap.from_list("band", ["black", farbe, "white"])


def _titel(fig, text, y=0.995):
    fig.suptitle(text, fontsize=13, fontweight="bold", color=DUNKEL, y=y)


def _achse(ax, titel, x="", y=""):
    ax.set_title(titel, fontsize=10.5, color=DUNKEL)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    ax.grid(alpha=0.25)
    for seite in ("top", "right"):
        ax.spines[seite].set_visible(False)


def _himmel(ax, bild, feld, karte="gray", **kw):
    """Bild mit Norden oben und Osten links; Achsen in Bogenminuten ab der Bildmitte."""
    halb = feld * 30
    ax.imshow(bild, origin="lower", cmap=karte, extent=[halb, -halb, -halb, halb], interpolation="antialiased", **kw)
    ax.set_xticks([])
    ax.set_yticks([])


def _massstab(ax, feld, kpc_je_bogenminute, farbe="white"):
    """Maßstabsbalken unten links: runde Länge in kpc, etwa ein Fünftel der Bildbreite."""
    ziel = 0.2 * feld * 60 * kpc_je_bogenminute
    laenge = min((1, 2, 5, 10, 20, 50, 100), key=lambda k: abs(np.log(k / ziel)))
    halb, breite = feld * 30, laenge / kpc_je_bogenminute
    ax.plot([0.9 * halb, 0.9 * halb - breite], [-0.88 * halb] * 2, color=farbe, lw=2.5, solid_capstyle="butt")
    ax.text(0.9 * halb - breite / 2, -0.84 * halb, f"{laenge} kpc = {de(breite, 1)}′", color=farbe, ha="center", va="bottom", fontsize=8.5)


def _kompass(ax, feld, farbe="white"):
    halb = feld * 30
    x0, y0, l = -0.82 * halb, 0.66 * halb, 0.16 * halb
    ax.annotate("", (x0, y0 + l), (x0, y0), arrowprops=dict(arrowstyle="-|>", color=farbe, lw=1.2))
    ax.annotate("", (x0 + l, y0), (x0, y0), arrowprops=dict(arrowstyle="-|>", color=farbe, lw=1.2))
    ax.text(x0, y0 + 1.12 * l, "N", color=farbe, ha="center", va="bottom", fontsize=8.5)
    ax.text(x0 + 1.15 * l, y0, "O", color=farbe, ha="right", va="center", fontsize=8.5)


def _feld(bilder, name):
    """Kantenlänge des Bildes in Grad."""
    bild, wcs = bilder[name]
    return bild.shape[0] * structure.pixel_scale(wcs) / 3600


def _foto(fig, qualitaet=88):
    """Zeigt eine Abbildung mit Himmelsbildern im Notebook als JPEG (Fotos sind als PNG mehrfach so groß), sonst wie üblich."""
    if "inline" not in plt.get_backend().lower():
        plt.show()
        return
    from IPython.display import Image, display
    puffer = io.BytesIO()
    fig.savefig(puffer, format="jpeg", dpi=fig.dpi, bbox_inches="tight", facecolor="white", pil_kwargs={"quality": qualitaet, "subsampling": 0})
    plt.close(fig)
    display(Image(data=puffer.getvalue(), format="jpeg"))


def _balken(ax, kpc_je_bogenminute, farbe="white"):
    """Maßstabsbalken unten links für Achsen in Bogenminuten mit beliebigem Ausschnitt und beliebiger Richtung der x-Achse."""
    (x_links, x_rechts), (y_unten, y_oben) = ax.get_xlim(), ax.get_ylim()
    richtung, breite, hoehe = np.sign(x_rechts - x_links), abs(x_rechts - x_links), y_oben - y_unten
    ziel = 0.22 * breite * kpc_je_bogenminute
    laenge = min((0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50), key=lambda k: abs(np.log(k / ziel)))
    strecke = laenge / kpc_je_bogenminute
    x0, y0 = x_links + richtung * 0.04 * breite, y_unten + 0.05 * hoehe
    ax.plot([x0, x0 + richtung * strecke], [y0, y0], color=farbe, lw=2.5, solid_capstyle="butt")
    text = f"{laenge:g} kpc".replace(".", ",") if laenge >= 1 else f"{laenge * 1e3:g} pc"
    ax.text(x0 + richtung * strecke / 2, y0 + 0.015 * hoehe, f"{text} = {de(strecke, 1)}′", color=farbe, ha="center", va="bottom", fontsize=8.5)


# -------------------------------------------------------------------------------------------- Schritt 1: Katalog
def sample_figure(katalog, namen=(), zahl=8):
    """Größe am Himmel gegen Entfernung, dazu die Verteilung der wahren Durchmesser.

    Beschriftet sind die zahl größten Galaxien am Himmel und die Galaxien aus namen.
    """
    teil = katalog.dropna(subset=["entfernung"])
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(14, 5.6), gridspec_kw={"width_ratios": [1.7, 1]})
    d = np.geomspace(teil["entfernung"].min() * 0.7, teil["entfernung"].max() * 1.4, 50)
    for kpc in (1, 10, 100):
        winkel = np.degrees(kpc / (d * 1e3)) * 60
        links.plot(d, winkel, color="#9aa3ab", lw=1, ls="--", zorder=1)
        links.text(kpc / 1e3 / np.radians(70 / 60) * 1.12, 70, f"{kpc} kpc", color="#6b757e", fontsize=9, rotation=-36, ha="left", va="bottom")
    for klasse, farbe in KLASSEN.items():
        wahl = teil[teil["klasse"] == klasse]
        links.scatter(wahl["entfernung"], wahl["galdim_majaxis"], s=26, color=farbe, alpha=0.8, label=f"{klasse} ({len(wahl)})", zorder=3, edgecolor="white", lw=0.4)
    for _, z in teil[teil["name"].isin(set(teil.head(zahl)["name"]) | set(namen))].iterrows():
        gewaehlt = z["name"] in namen
        if gewaehlt:
            links.scatter(z["entfernung"], z["galdim_majaxis"], s=70, facecolor="none", edgecolor=DUNKEL, lw=1.3, zorder=4)
        links.annotate(z["name"], (z["entfernung"], z["galdim_majaxis"]), textcoords="offset points", xytext=(6, 5), fontsize=8.8, color=DUNKEL,
                       fontweight="bold" if gewaehlt else "normal", zorder=5)
    links.set_xscale("log")
    links.set_yscale("log")
    links.set_ylim(katalog["galdim_majaxis"].min() * 0.85, katalog["galdim_majaxis"].max() * 1.6)
    links.legend(fontsize=8.5, loc="upper right", title="Klasse nach Hubble-Typ", title_fontsize=8.5)
    _achse(links, f"{len(teil)} Galaxien mit Entfernung: gestrichelt Linien gleichen Durchmessers", "Entfernung (Mpc)", "große Achse am Himmel (Bogenminuten)")
    kanten = np.geomspace(0.5, 300, 22)
    unten = np.zeros(len(kanten) - 1)
    for klasse, farbe in KLASSEN.items():
        zahlen, _ = np.histogram(teil.loc[teil["klasse"] == klasse, "durchmesser"], kanten)
        rechts.bar(kanten[:-1], zahlen, width=np.diff(kanten), bottom=unten, align="edge", color=farbe, alpha=0.85, edgecolor="white", lw=0.4)
        unten += zahlen
    median = teil.loc[teil["klasse"] == "Spirale", "durchmesser"].median()
    rechts.axvline(median, color=KLASSEN["Spirale"], lw=1.4, ls=":")
    rechts.text(0.97, 0.95, f"Median der Spiralen:\n{de(median, 0)} kpc", color=KLASSEN["Spirale"], fontsize=9.5, va="top", ha="right", transform=rechts.transAxes)
    rechts.set_xscale("log")
    _achse(rechts, "Wahrer Durchmesser d = D · θ", "Durchmesser (kpc)", "Zahl der Galaxien")
    _titel(fig, "SIMBAD: die Galaxien mit der größten Ausdehnung am Himmel")
    fig.tight_layout()
    plt.show()


# ------------------------------------------------------------------------------------------- Schritt 2: Steckbrief
def object_figure(objekt, bilder, punkte, band="DSS2 Red"):
    """Links das Bild mit Maßstab und der Ellipse aus SIMBAD, rechts die spektrale Energieverteilung aus NED."""
    name = images.pick(bilder, band)
    feld = _feld(bilder, name)
    kpc = objekt["entfernung"] * 1e3 * np.radians(1 / 60)
    fig, (links, rechts) = plt.subplots(1, 2, dpi=DPI, figsize=(14.5, 5.6), gridspec_kw={"width_ratios": [1, 1.75]})
    _himmel(links, images.stretch(bilder[name][0]), feld)
    if np.isfinite(objekt["galdim_majaxis"]):
        links.add_patch(Ellipse((0, 0), objekt["galdim_minaxis"], objekt["galdim_majaxis"], angle=-objekt["galdim_angle"] if np.isfinite(objekt["galdim_angle"]) else 0,
                                fill=False, ec="#ffd166", lw=1.3, ls="--"))
    _massstab(links, feld, kpc)
    _kompass(links, feld)
    links.set_title(f"{objekt['name']} in {images.BAENDER[name][0]} ({name}), Feld {de(feld * 60, 0)}′\ngestrichelt: Größe und Lage aus SIMBAD", fontsize=10.5, color=DUNKEL)
    if len(punkte) == 0:
        rechts.text(0.5, 0.5, "NED hat in diesem Lauf keine Flussdichten geliefert.", ha="center", va="center", transform=rechts.transAxes)
        rechts.axis("off")
    else:
        fluss = punkte["frequenz"] * punkte["jansky"] * 1e-26
        unten, oben = fluss.min() / 4, fluss.max() * 12
        for k, (bereich, a, b, farbe, _, _) in enumerate(SPEKTRUM):
            rechts.axvspan(max(a, 1e-4), b, color=farbe, alpha=0.12, lw=0)
            rechts.text(np.sqrt(max(a, 1e-4) * b), oben / (1.5 if k % 2 == 0 else 5), bereich.replace(" und ", "\nund "), ha="center", va="top", fontsize=9, color=farbe, fontweight="bold")
        teil, ganz = punkte[~punkte["gesamt"]], punkte[punkte["gesamt"]]
        rechts.scatter(teil["mikrometer"], fluss[teil.index], s=14, color="#9aa3ab", label=f"Teil der Galaxie (feste Blende, Kern): {len(teil)}", zorder=3)
        rechts.scatter(ganz["mikrometer"], fluss[ganz.index], s=26, color=DUNKEL, label=f"ganze Galaxie: {len(ganz)}", zorder=4)
        rechts.set_xscale("log")
        rechts.set_yscale("log")
        rechts.set_xlim(1e-4, 1e7)
        rechts.set_ylim(unten, oben)
        rechts.legend(fontsize=9, loc="lower left")
        _achse(rechts, f"Spektrale Energieverteilung von {objekt['katalogname']}: {len(punkte)} Messungen in {punkte['band'].nunique()} Bändern (NED)",
               "Wellenlänge (µm)", "ν · F_ν (W/m²)")
    fig.tight_layout()
    _foto(fig)


# ---------------------------------------------------------------------------------------------- Schritt 3: Bänder
def band_figure(objekt, bilder, baender, spalten=5):
    """Ein Bild je Durchmusterung, gleicher Ausschnitt, sortiert nach Wellenlänge. Bänder ohne Bild fallen weg."""
    namen = sorted(images.available(bilder, baender), key=lambda n: images.BAENDER[n][1])
    zeilen = int(np.ceil(len(namen) / spalten))
    kpc = objekt["entfernung"] * 1e3 * np.radians(1 / 60)
    fig, achsen = plt.subplots(zeilen, spalten, dpi=DPI, figsize=(3.05 * spalten, 3.45 * zeilen + 0.5))
    achsen = np.atleast_2d(achsen)
    for ax in achsen.ravel()[len(namen):]:
        ax.axis("off")
    for ax, name in zip(achsen.ravel(), namen):
        band, lam, aufloesung, quelle, bereich = images.BAENDER[name]
        bild, wcs = bilder[name]
        feld = _feld(bilder, name)
        if aufloesung >= 30:                                             # wenige Photonen oder grobes Raster: glätten
            from scipy.ndimage import gaussian_filter
            bild = gaussian_filter(np.nan_to_num(bild, nan=np.nanmedian(bild)), 2.0)
        _himmel(ax, images.stretch(bild, weiss=99.8, weich=0.03), feld, _karte(FARBE[bereich]))
        ax.set_title(f"{band} · {images._laenge(lam)}", fontsize=10.5, color=FARBE[bereich], fontweight="bold")
        ax.set_xlabel(f"{quelle}\n{name}, Auflösung {aufloesung:g}″".replace(".", ","), fontsize=8.3, color=DUNKEL)
    _massstab(achsen[0, 0], feld, kpc)
    _titel(fig, f"{objekt['name']} in {len(namen)} Durchmusterungen von Röntgen bis Radio (Feld {de(feld * 60, 0)}′ = {de(feld * 60 * kpc, 0)} kpc, Norden oben)")
    fig.tight_layout(h_pad=1.8)
    _foto(fig)


# ------------------------------------------------------------------------------------------ Schritt 4: Farbbilder
def colour_figure(objekt, bilder, schichten=("WISE 12", "GALEX Far UV"), tief=None, mosaik=None):
    """Links das Farbbild im sichtbaren Licht, rechts das sichtbare Licht als Helligkeit mit einer roten und einer blauen Schicht.

    tief: Bild aus images.deep (None: die Bänder von SkyView aus bilder); mosaik: Hubble-Mosaik, aus dem das Gas (Hα)
    in das linke Bild kommt (None: ohne).
    """
    kpc = objekt["entfernung"] * 1e3 * np.radians(1 / 60)
    lam = lambda n: images._laenge(images.BAENDER[n][1])
    if tief is None:
        rot, gruen, blau = (images.pick(bilder, n) for n in ("SDSSi", "SDSSr", "SDSSg"))
        feld, raster = _feld(bilder, gruen), bilder[gruen][1]
        if rot.startswith("SDSS"):
            sichtbar = images.lupton(bilder[rot][0], bilder[gruen][0], bilder[blau][0], (1.0, 1.25, 1.9))
        else:
            sichtbar = images.rgb(bilder[rot][0], bilder[gruen][0], bilder[blau][0])
        hell = np.clip(np.nan_to_num(bilder[gruen][0]) - images.background(bilder[gruen][0])[0], 0, None)
        titel = f"Sichtbares Licht (SkyView)\nrot = {lam(rot)}, grün = {lam(gruen)}, blau = {lam(blau)}"
    else:
        feld, raster = tief["feld"], tief["wcs"]
        sichtbar, hell = images.natural(tief, mosaik), images.brightness(tief)
        titel = ("Sichtbares Licht: Legacy Surveys, Bänder g und r (0,47 und 0,64 µm)\nrot = r, grün = Mischung aus g und r, blau = g"
                 + (", rosa = Gas (Hα, Hubble-Mosaik)" if mosaik is not None else ""))
    lagen, worte = [], []
    for name, farbe, wort in zip(schichten, (images.ROT, images.BLAU), ("rot", "blau")):
        for band in images.available(bilder, [name]):
            lagen.append((images.regrid(bilder[band][0], bilder[band][1], raster, hell.shape, 3), farbe))
            worte.append(f"{wort} = {images.BAENDER[band][0]} ({lam(band)})")
    fig, (links, rechts) = plt.subplots(1, 2, dpi=DPI_FOTO, figsize=(14, 7.3))
    paare = [(links, sichtbar, titel)]
    if lagen:
        paare.append((rechts, images.layers(hell, lagen), "Sichtbares Licht als Helligkeit, darüber farbige Schichten\n" + ", ".join(worte)))
    else:
        rechts.text(0.5, 0.5, "Für die Schichten fehlen in diesem Lauf die Bänder.", ha="center", va="center", transform=rechts.transAxes)
        rechts.axis("off")
    for ax, bild, text in paare:
        _himmel(ax, bild, feld)
        _massstab(ax, feld, kpc)
        _kompass(ax, feld)
        ax.set_title(text, fontsize=10.5, color=DUNKEL)
    _titel(fig, f"{objekt['name']} in Farbe: sichtbares Licht, dazu Infrarot und UV")
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    _foto(fig)


# ----------------------------------------------------------------------------------------- Schritt 5: Seitenansicht
def edge_figure(galaxien, sichtbar, blau, infrarot):
    """Je Galaxie: gedrehtes Bild mit Mittellinie, Abweichung von der Ebene, senkrechter Schnitt durch die Mitte."""
    fig, achsen = plt.subplots(len(galaxien), 3, dpi=DPI, figsize=(16.5, 4.3 * len(galaxien)), gridspec_kw={"width_ratios": [1.5, 1.2, 0.9]})
    achsen = np.atleast_2d(achsen)
    for (links, mitte, rechts), g in zip(achsen, galaxien):
        kpc, x, z = g["kpc"], g["x"], g["z"]
        links.imshow(images.stretch(g["bild"], weiss=99.8, weich=0.01), origin="lower", cmap="gray", aspect="auto",
                     extent=[x[0] * kpc, x[-1] * kpc, z[0] * kpc, z[-1] * kpc])
        xs, linie, w = g["linien"][sichtbar]
        gut = w["gut"]
        links.plot(xs[gut] * kpc, linie[gut] * kpc, color="#ffd166", lw=1.6)
        _achse(links, f"{g['name']} in {images.BAENDER[sichtbar][0]}, große Achse waagerecht; gelb: Mittellinie der Scheibe\n"
                      f"Durchmesser {de(2 * g['radius'] * kpc, 0)} kpc, Dicke (Halbwertsbreite) {de(g['dicke'] * kpc, 1)} kpc",
               "Abstand von der Mitte entlang der Scheibe (kpc)", "Höhe z (kpc)")
        links.grid(False)
        for band in (sichtbar, infrarot):
            xs, _, w = g["linien"][band]
            gut = w["gut"]
            farbe = FARBE[images.BAENDER[band][4]]
            mitte.plot(xs[gut] * kpc, w["abweichung"][gut] * kpc, "o-", ms=3, lw=1.2, color=farbe, label=f"{images.BAENDER[band][0]} ({images._laenge(images.BAENDER[band][1])})")
        w = g["linien"][sichtbar][2]
        mitte.axhline(0, color=DUNKEL, lw=0.8)
        mitte.axhspan(-3 * w["streuung"] * kpc, 3 * w["streuung"] * kpc, color="#9aa3ab", alpha=0.25, lw=0)
        for seite in ("links", "rechts"):
            e = w[seite]
            mitte.annotate(f"{de(e['wert'] * kpc, 1)} kpc\n({de(e['winkel'], 0)}°)", (e["x"] * kpc, e["wert"] * kpc), textcoords="offset points",
                           xytext=(18 if seite == "links" else -18, 0), ha="left" if seite == "links" else "right", va="center", fontsize=9.5, color=DUNKEL)
        grenze = max(1.0, 1.35 * max(abs(w["links"]["wert"]), abs(w["rechts"]["wert"])) * kpc)
        mitte.set_ylim(-grenze, grenze)
        mitte.legend(fontsize=8.5, loc="upper center", ncol=2)
        _achse(mitte, "Abweichung der Mittellinie von der Ebene der inneren Scheibe\ngrau: dreifache Streuung der inneren Scheibe", "Abstand von der Mitte (kpc)", "Abweichung (kpc)")
        for band, stil in ((blau, "-"), (infrarot, "-")):
            rechts.plot(z * kpc, g["schnitte"][band], stil, lw=1.6, color=FARBE[images.BAENDER[band][4]] if band != blau else FARBE["UV"],
                        label=f"{images.BAENDER[band][0]} ({images._laenge(images.BAENDER[band][1])})")
        rechts.set_xlim(-3.5 * g["dicke"] * kpc, 3.5 * g["dicke"] * kpc)
        rechts.legend(fontsize=8.5)
        _achse(rechts, "Senkrechter Schnitt durch die Mitte\nin Blau und im nahen Infrarot", "Höhe z (kpc)", "Helligkeit (Maximum = 1)")
    _titel(fig, "Scheibengalaxien in Seitenansicht: Dicke, Staubband und Verbiegung (Warp)")
    fig.tight_layout()
    _foto(fig)


# ------------------------------------------------------------------------------- Schritt 4: Mosaik des Hubble-Teleskops
def mosaic_figure(objekt, mosaik, ausschnitt=3.0, versatz=(0.0, 1.0)):
    """Zwei Bilder: das ganze Hubble-Mosaik und ein Ausschnitt in der vollen Auflösung der Datei.

    Die lange Seite liegt waagerecht: Ist das Mosaik höher als breit, zeigt Norden nach rechts und Osten nach oben.
    ausschnitt: Höhe des Ausschnitts in Bogenminuten (die Breite ist das 1,5-Fache); versatz: seine Mitte gegen das
    Zentrum der Galaxie (nach Osten, nach Norden) in Bogenminuten. Ohne Mosaik (None) entsteht kein Bild.
    """
    if mosaik is None:
        return
    farbe = images.heritage(mosaik)
    gueltig = np.all([mosaik["bilder"][k] != 0 for k in images.MOSAIK], axis=0)
    zeilen, spalten = (np.flatnonzero(gueltig.mean(axis=achse) > 0.9) for achse in (1, 0))       # schmale leere Ränder weglassen
    farbe = farbe[zeilen[0]:zeilen[-1] + 1, spalten[0]:spalten[-1] + 1]
    s = mosaik["skala"] / 60                                             # Bogenminuten je Pixel
    x0, y0 = mosaik["mitte"][0] - spalten[0], mosaik["mitte"][1] - zeilen[0]
    hoehe, breite = farbe.shape[:2]
    kpc = objekt["entfernung"] * 1e3 * np.radians(1 / 60)
    ost, nord = versatz
    quer = hoehe > breite
    if quer:                                                             # drehen: x nach Norden, y nach Osten
        farbe = np.transpose(farbe[:, ::-1], (1, 0, 2))
        grenzen, (mx, my) = [-y0 * s, (hoehe - y0) * s, (x0 - breite) * s, x0 * s], (nord, ost)
    else:                                                                # x nach Osten (links), y nach Norden
        grenzen, (mx, my) = [x0 * s, (x0 - breite) * s, -y0 * s, (hoehe - y0) * s], (ost, nord)
    lage = "Norden rechts, Osten oben" if quer else "Norden oben, Osten links"
    n_zeilen, n_spalten = farbe.shape[:2]
    hx, hy = 0.75 * ausschnitt, 0.5 * ausschnitt
    c = sorted(int(round((x - grenzen[0]) / (grenzen[1] - grenzen[0]) * n_spalten)) for x in (mx - hx, mx + hx))
    r = sorted(int(round((y - grenzen[2]) / (grenzen[3] - grenzen[2]) * n_zeilen)) for y in (my - hy, my + hy))
    c, r = [max(c[0], 0), min(c[1], n_spalten)], [max(r[0], 0), min(r[1], n_zeilen)]
    rand = [grenzen[0] + c[0] / n_spalten * (grenzen[1] - grenzen[0]), grenzen[0] + c[1] / n_spalten * (grenzen[1] - grenzen[0]),
            grenzen[2] + r[0] / n_zeilen * (grenzen[3] - grenzen[2]), grenzen[2] + r[1] / n_zeilen * (grenzen[3] - grenzen[2])]
    filter_text = lambda k: f"{images.MOSAIK[k][0]} ({images._laenge(images.MOSAIK[k][1])})"
    farben = f"rot = {filter_text('i')}, grün = {filter_text('v')}, blau = {filter_text('b')}, rosa = Gas (Hα, {images.MOSAIK['h'][0]})"
    lang, kurz = max(hoehe, breite) * s, min(hoehe, breite) * s
    bilder = [(farbe, grenzen, f"{objekt['name']} mit dem Hubble-Teleskop: Mosaik aus vier Filtern",
               f"{farben}\n{de(lang, 1)}′ × {de(kurz, 1)}′ = {de(lang * kpc, 0)} kpc × {de(kurz * kpc, 0)} kpc; {lage}; Rahmen: Ausschnitt im nächsten Bild"),
              (farbe[r[0]:r[1], c[0]:c[1]], rand, f"{objekt['name']} mit dem Hubble-Teleskop: Ausschnitt in der Auflösung der Datei",
               f"{de(abs(rand[1] - rand[0]), 1)}′ × {de(abs(rand[3] - rand[2]), 1)}′ = {de(abs(rand[1] - rand[0]) * kpc, 1)} kpc × {de(abs(rand[3] - rand[2]) * kpc, 1)} kpc; "
               f"1 Pixel = {de(mosaik['skala'], 1)}″ = {de(mosaik['skala'] / 60 * kpc * 1e3, 0)} pc; {lage}")]
    for nummer, (bild, grenze, titel, unter) in enumerate(bilder):
        fig, ax = plt.subplots(dpi=DPI_FOTO, figsize=(14, 14 * bild.shape[0] / bild.shape[1] + 0.75))
        ax.imshow(bild, origin="lower", extent=grenze, interpolation="antialiased")
        if nummer == 0:
            ax.add_patch(Rectangle((min(rand[:2]), min(rand[2:])), abs(rand[1] - rand[0]), abs(rand[3] - rand[2]), fill=False, ec="white", lw=1.0, alpha=0.8))
        ax.set_xticks([])
        ax.set_yticks([])
        _balken(ax, kpc)
        ax.set_title(unter, fontsize=10.5, color=DUNKEL)
        _titel(fig, titel)
        fig.tight_layout(rect=[0, 0, 1, 0.975])
        _foto(fig)
