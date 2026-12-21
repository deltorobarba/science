"""Abbildungen des Notebooks galaxies: Katalog, Steckbrief, Bilder je Band, Farbbilder, Hubble-Mosaik, Profil, Spiralarme, Seitenansicht, Rotationskurven.
Farben, Auflösung und Hilfen für Himmelsbilder nutzt auch nebplots.py im Notebook nebulae.

Die Funktionen zeichnen nur. Abfragen stehen in catalog.py und images.py, Rechnungen in structure.py.
"""
import io

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import patheffects
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Ellipse, FancyBboxPatch, Rectangle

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


# ------------------------------------------------------------------------------------------------- Einführung

def geometry_figure(entfernung, winkel, achsen):
    """Links: wahre Größe aus Winkel und Entfernung. Rechts: Neigung einer Scheibe aus dem Achsenverhältnis."""
    groesse = entfernung * 1e3 * np.radians(winkel / 60)
    neigung = np.degrees(np.arccos(achsen))
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(13.5, 3.9), gridspec_kw={"width_ratios": [1.15, 1]})
    links.set_xlim(-0.6, 10.9)
    links.set_ylim(-2.3, 2.3)
    links.fill([0, 10, 10], [0, 1.25, -1.25], color="#dbe7f7", zorder=1)
    links.plot([0, 10], [0, 1.25], color=FARBE["UV"], lw=1.2)
    links.plot([0, 10], [0, -1.25], color=FARBE["UV"], lw=1.2)
    links.add_patch(Ellipse((10, 0), 0.75, 2.5, color=FARBE["nahes IR"], zorder=3))
    links.plot(0, 0, "o", color=DUNKEL, ms=9, zorder=4)
    links.text(0, -0.45, "Beobachter", ha="center", va="top", fontsize=9.5)
    links.text(2.3, 0.0, f"θ = {de(winkel, 0)}′", ha="left", va="center", fontsize=11, color=FARBE["UV"], fontweight="bold")
    links.annotate("", (10, -1.75), (0, -1.75), arrowprops=dict(arrowstyle="<|-|>", color=DUNKEL, lw=1.1))
    links.text(5, -1.95, f"Entfernung D = {de(entfernung, 0)} Mpc", ha="center", va="top", fontsize=10.5)
    links.annotate("", (10.6, 1.25), (10.6, -1.25), arrowprops=dict(arrowstyle="<|-|>", color=FARBE["nahes IR"], lw=1.4))
    links.text(10.75, 0, "d", ha="left", va="center", fontsize=12, color=FARBE["nahes IR"], fontweight="bold")
    links.text(5, 1.95, f"d = D · θ = {de(entfernung, 0)} Mpc · {de(np.radians(winkel / 60) * 1e3, 2)} · 10⁻³ = {de(groesse, 0)} kpc",
               ha="center", va="center", fontsize=11, bbox=dict(boxstyle="round,pad=0.35", fc="#fdf1dc", ec=FARBE["nahes IR"]))
    links.axis("off")
    links.set_title("Wahre Größe aus Winkel und Entfernung (θ im Bogenmaß)", fontsize=10.5, color=DUNKEL)
    rechts.set_xlim(-0.2, 9.2)
    rechts.set_ylim(-2.0, 2.2)
    for k, (grad, text) in enumerate(((0.0, "Aufsicht (face-on)"), (neigung, "geneigt"), (88.0, "Kante (edge-on)"))):
        x0, quer = 1.4 + 3.2 * k, max(np.cos(np.radians(grad)), 0.06)
        rechts.add_patch(Ellipse((x0, 0.25), 2.5, 2.5 * quer, fc="#dbe7f7" if k != 1 else "#fdf1dc", ec=FARBE["UV"] if k != 1 else FARBE["nahes IR"], lw=1.8))
        rechts.add_patch(Ellipse((x0, 0.25), 0.5, 0.5 * max(quer, 0.45), color=FARBE["nahes IR"]))
        rechts.text(x0, -1.25, f"i = {de(grad if k != 2 else 90, 0)}°\nb/a = {de(np.cos(np.radians(grad if k != 2 else 90)), 2)}", ha="center", va="top", fontsize=10)
        rechts.text(x0, 1.75, text, ha="center", va="bottom", fontsize=10, fontweight="bold" if k == 1 else "normal")
    rechts.axis("off")
    rechts.set_title(f"Neigung einer Kreisscheibe: cos i = b/a, hier b/a = {de(achsen, 1)} → i = {de(neigung, 0)}°", fontsize=10.5, color=DUNKEL)
    fig.tight_layout()
    plt.show()


def _hoch(zahl):
    """Ganze Zahl als hochgestellte Ziffern."""
    return str(zahl).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))


def _zehner(wert, einheit):
    """Zahl als a·10ᵇ mit einer geltenden Stelle nach dem Komma, wo sie nötig ist: 7,9·10¹⁴ Hz, 10⁶ nm, 380 nm."""
    if 0.1 <= wert < 1e4:
        return f"{wert:,.4g} {einheit}".replace(",", " ").replace(".", ",")
    b = int(np.floor(np.log10(wert) + 1e-9))
    a = round(wert / 10 ** b, 1)
    kopf = "" if a == 1 else (f"{a:g}".replace(".", ",") + "·")
    return f"{kopf}10{_hoch(b)} {einheit}"


def _regenbogen(nm):
    """Farbe des sichtbaren Lichts der Wellenlänge nm als RGB zwischen 0 und 1 (stückweise lineare Näherung)."""
    nm = np.asarray(nm, dtype=float)
    rot = np.select([nm < 440, nm < 510, nm < 580, nm < 645], [(440 - nm) / 60, 0 * nm, (nm - 510) / 70, 1 + 0 * nm], 1.0)
    gruen = np.select([nm < 440, nm < 490, nm < 580, nm < 645], [0 * nm, (nm - 440) / 50, 1 + 0 * nm, (645 - nm) / 65], 0.0)
    blau = np.select([nm < 490, nm < 510], [1 + 0 * nm, (510 - nm) / 20], 0.0)
    hell = np.clip(np.select([nm < 420, nm > 700], [0.45 + 0.55 * (nm - 380) / 40, 0.45 + 0.55 * (800 - nm) / 100], 1.0), 0.45, 1)
    return np.clip(np.stack([rot, gruen, blau], axis=-1), 0, 1) * hell[..., None]


def _verlauf(ax, x, y, breite, hoehe, farben, alpha=1.0):
    """Kästchen mit runden Ecken und waagerechtem Farbverlauf. farben: Feld (n, 3) von links nach rechts."""
    rahmen = FancyBboxPatch((x, y), breite, hoehe, boxstyle="round,pad=0.02", fc="none", ec="none")
    ax.add_patch(rahmen)
    bild = ax.imshow(farben[None, :, :], extent=[x - 0.03, x + breite + 0.03, y - 0.03, y + hoehe + 0.03], aspect="auto", alpha=alpha,
                     interpolation="bilinear", zorder=1)
    bild.set_clip_path(rahmen)


def spectrum_figure():
    """Übersicht: Welcher Bestandteil einer Galaxie in welchem Wellenlängenbereich leuchtet, mit Wellenlänge und Frequenz der Grenzen."""
    from matplotlib.colors import to_rgb
    fig, ax = plt.subplots(figsize=(14, 5.3))
    grundfarbe = [np.array(to_rgb(farbe)) for _, _, _, farbe, _, _ in SPEKTRUM]
    sichtbar = [k for k, zeile in enumerate(SPEKTRUM) if zeile[0] == "sichtbar"][0]
    t = np.linspace(0, 1, 200)[:, None]
    for k, (name, unten, oben, farbe, quelle, nutzen) in enumerate(SPEKTRUM):
        if k == sichtbar:                                                # echte Farben von Violett bis Rot
            verlauf = _regenbogen(unten * 1e3 + t[:, 0] * (oben - unten) * 1e3)
        else:                                                            # von der Mischung mit dem linken zum rechten Nachbarn
            links = _regenbogen(oben * 1e3 * 0.999) if k == sichtbar + 1 else (grundfarbe[k - 1] if k else np.array(to_rgb(FARBE["Gammastrahlung"])))
            rechts = _regenbogen(unten * 1e3 * 1.3) if k == sichtbar - 1 else (grundfarbe[k + 1] if k + 1 < len(SPEKTRUM) else np.array(to_rgb(DUNKEL)))
            a, b = 0.5 * (links + grundfarbe[k]), 0.5 * (rechts + grundfarbe[k])
            verlauf = np.where(t < 0.5, a + (grundfarbe[k] - a) * 2 * t, grundfarbe[k] + (b - grundfarbe[k]) * (2 * t - 1))
        _verlauf(ax, k + 0.04, 3.15, 0.92, 0.62, verlauf)
        ax.text(k + 0.5, 3.46, name, ha="center", va="center", color="white", fontsize=10.5, fontweight="bold",
                path_effects=[patheffects.withStroke(linewidth=2.4, foreground=DUNKEL, alpha=0.75)])
        _verlauf(ax, k + 0.04, 1.42, 0.92, 1.55, verlauf, alpha=0.2)
        ax.text(k + 0.5, 2.2, quelle, ha="center", va="center", fontsize=9.2, color=DUNKEL)
        ax.add_patch(FancyBboxPatch((k + 0.04, 0.3), 0.92, 0.95, boxstyle="round,pad=0.02", fc="white", ec=farbe, lw=1.6))
        ax.text(k + 0.5, 0.78, nutzen, ha="center", va="center", fontsize=9.2, color=farbe, fontweight="bold")
    grenzen = [SPEKTRUM[0][1]] + [zeile[2] for zeile in SPEKTRUM]        # in µm
    rund = {1e3: "1 mm", 1e7: "10 m", 5.0: "5 µm"}                       # gebräuchliche Einheit zusätzlich zu nm
    for k, mikrometer in enumerate(grenzen):
        nm = _zehner(mikrometer * 1e3, "nm")
        ax.text(k, 4.36, nm + (f" ({rund[mikrometer]})" if mikrometer in rund else ""), ha="center", va="bottom", fontsize=9, color=DUNKEL)
        ax.text(k, 4.02, _zehner(299792458.0 / (mikrometer * 1e-6), "Hz"), ha="center", va="bottom", fontsize=9, color="#5f6b76")
        ax.plot([k, k], [3.82, 3.97], color=DUNKEL, lw=1)
    ax.annotate("", (6.0, 4.84), (0.0, 4.84), arrowprops=dict(arrowstyle="-|>", color=DUNKEL, lw=1))
    ax.text(3.0, 4.87, "Wellenlänge λ wächst, Frequenz ν = c/λ und Energie der Photonen sinken", ha="center", va="bottom", fontsize=9, color=DUNKEL)
    ax.text(-0.32, 4.36, "λ", ha="left", va="bottom", fontsize=9.5, color=DUNKEL, fontweight="bold")
    ax.text(-0.32, 4.02, "ν", ha="left", va="bottom", fontsize=9.5, color="#5f6b76", fontweight="bold")
    ax.text(-0.03, 2.2, "Was leuchtet", ha="right", va="center", fontsize=9.5, rotation=90, color=DUNKEL)
    ax.text(-0.03, 0.78, "Messgröße", ha="right", va="center", fontsize=9.5, rotation=90, color=DUNKEL)
    ax.set_xlim(-0.36, 6.36)
    ax.set_ylim(0, 5.1)
    ax.axis("off")
    fig.tight_layout()
    plt.show()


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


# ---------------------------------------------------------------------------------------------- Schritt 5: Profil

def profile_figure(objekt, bilder, messung, farbpaare, bereich=(0.25, 0.9)):
    """Bild mit den Ringen, Helligkeit gegen Radius mit Exponentialscheibe, Farbe gegen Radius.

    messung: Ergebnis von structure.measure_profiles. farbpaare: Paare von Bändern, deren Verhältnis als Farbe erscheint.
    """
    profile, szene, maske, neigung, winkel = (messung[k] for k in ("profile", "szene", "maske", "neigung", "winkel"))
    namen = list(profile)
    farbpaare = [tuple(images.available(bilder, paar)) for paar in farbpaare]
    farbpaare = [paar for paar in farbpaare if len(paar) == 2 and all(n in profile for n in paar)]
    kpc, radius = szene["kpc"], szene["radius"]
    zeige = images.pick(bilder, "SDSSr")
    feld = _feld(bilder, zeige)
    fig, (links, mitte, rechts) = plt.subplots(1, 3, dpi=DPI, figsize=(16, 5.2), gridspec_kw={"width_ratios": [1, 1.25, 1]})
    _himmel(links, images.stretch(bilder[zeige][0]), feld)
    quer = np.cos(np.radians(neigung))
    for anteil, stil in ((bereich[0], ":"), (0.5, "-"), (bereich[1], ":"), (1.0, "-")):
        a = 2 * anteil * radius * szene["skala"] / 60
        links.add_patch(Ellipse((0, 0), a * quer, a, angle=-winkel, fill=False, ec="#ffd166", lw=1.1, ls=stil))   # x wächst nach links
    if maske is not None:
        halb = feld * 30
        links.contour(np.linspace(halb, -halb, maske.shape[1]), np.linspace(-halb, halb, maske.shape[0]), maske.astype(float), [0.5], colors=[FARBE["Staub"]], linewidths=1.3)
    _massstab(links, feld, objekt["entfernung"] * 1e3 * np.radians(1 / 60))
    links.set_title(f"Ringe in der Scheibenebene (Neigung {de(neigung, 0)}°, Winkel {de(winkel, 0)}°)\ngepunktet: Bereich des Fits, rot: ausgeblendet", fontsize=10, color=DUNKEL)
    benutzt = set()
    for name in namen:
        p = profile[name]
        band, lam, _, _, bereich_name = images.BAENDER[name]
        farbe = FARBE[bereich_name]
        stil = "s--" if farbe in benutzt else "o-"                      # zweites Band desselben Bereichs gestrichelt
        benutzt.add(farbe)
        gut = p["wert"] > 3 * p["fehler"]
        if not np.isfinite(p["h"]):                                     # kein Fit möglich: Band auslassen
            continue
        mag = -2.5 * np.log10(p["wert"][gut] / p["i0"])
        mitte.plot(p["r"][gut] * kpc, mag, stil, ms=3, lw=1, color=farbe, label=f"{band} ({images._laenge(lam)}): h = {de(p['h'] * kpc, 1)} kpc")
        r_fit = np.array(bereich) * radius
        mitte.plot(r_fit * kpc, 1.0857 * r_fit / p["h"], color=farbe, lw=2.2, alpha=0.45)
    mitte.axvline(radius * kpc, color=DUNKEL, lw=1, ls="--")
    mitte.text(radius * kpc * 1.02, mitte.get_ylim()[0] + 0.3, "halbe große Achse\n(SIMBAD)", fontsize=8.5, va="top", color=DUNKEL)
    mitte.invert_yaxis()
    mitte.legend(fontsize=9, loc="lower left")
    _achse(mitte, "Flächenhelligkeit, breite Linie: Exponentialscheibe I₀·exp(−r/h)", "Radius in der Scheibenebene (kpc)", "Magnituden unter I₀ des Fits")
    for (a, b), stil in zip(farbpaare, ("o-", "s-")):
        r, farbe = structure.colour(profile[a], profile[b])
        gleich = images.BAENDER[a][4] == images.BAENDER[b][4] == "sichtbar" and a.startswith("SDSS")
        wert = farbe if gleich else farbe - farbe[0]
        text = f"{images.BAENDER[a][0]} − {images.BAENDER[b][0]}" + (" (AB-Magnituden)" if gleich else " (relativ zum Kern)")
        rechts.plot(r * kpc, wert, stil, ms=3, lw=1, color=FARBE[images.BAENDER[a][4]], label=text)
    rechts.axvline(radius * kpc, color=DUNKEL, lw=1, ls="--")
    rechts.invert_yaxis()
    rechts.legend(fontsize=9)
    _achse(rechts, "Farbe: nach oben blauer (mehr junge Sterne)", "Radius in der Scheibenebene (kpc)", "Farbe (mag)")
    _titel(fig, f"{objekt['name']}: Helligkeit und Farbe gegen den Radius")
    fig.tight_layout()
    _foto(fig)


# ------------------------------------------------------------------------------------------- Schritt 6: Spiralarme

def spiral_figure(objekt, bilder, messung, baender, zeige, hintergrund, innen=0.12, aussen=0.85, m=2):
    """Kontrast in (θ, ln r) mit der gefundenen Spirale, das Bild mit den Armen, das Spektrum der Mode m.

    zeige: Band für die Karte links und die eingezeichnete Spirale. hintergrund: Band des Bildes in der Mitte.
    """
    hintergrund = images.pick(bilder, hintergrund)
    baender = images.available(bilder, baender)
    zeige = zeige if zeige in baender else baender[0]
    szene, neigung, winkel = messung["szene"], messung["neigung"], messung["winkel"]
    kpc, radius = szene["kpc"], szene["radius"]
    fig, (links, mitte, rechts) = plt.subplots(1, 3, dpi=DPI, figsize=(16.5, 5.4), gridspec_kw={"width_ratios": [1.15, 1, 1.05]})
    ergebnis = {}
    for name in baender:
        u, theta, karte = structure.polar_map(bilder[name][0], szene["mitte"], neigung, winkel, innen * radius, aussen * radius)
        kontrast = structure.contrast(karte)
        p, amplituden = structure.spiral_modes(u, theta, kontrast, (m,))
        phi, p_spitze, phase, hoehe = structure.pitch(p, amplituden[m], m)
        ergebnis[name] = phi
        band, lam, _, _, bereich = images.BAENDER[name]
        rechts.plot(p, np.abs(amplituden[m]), color=FARBE[bereich], lw=1.6, label=f"{band} ({images._laenge(lam)}): {de(abs(phi), 1)}°")
        rechts.plot(p_spitze, hoehe, "o", color=FARBE[bereich], ms=6)
        if name == zeige:
            grenze = np.percentile(np.abs(kontrast), 98)
            links.imshow(kontrast, origin="lower", aspect="auto", extent=[0, 360, u[0], u[-1]], cmap="RdBu_r", vmin=-grenze, vmax=grenze)
            for arm in range(-8, 9):
                linie = np.degrees(structure.spiral_line(u, p_spitze, phase, m, arm))
                links.plot(linie, u, color=DUNKEL, lw=1.3, ls="--")
            marken = [k for k in (0.5, 1, 2, 3, 5, 7, 10, 15, 20, 30) if u[0] <= np.log(k / kpc) <= u[-1]]
            links.set_yticks([np.log(k / kpc) for k in marken], [de(k, 1 if k < 1 else 0) for k in marken])
            links.set_xlim(0, 360)
            links.set_ylim(u[0], u[-1])
            links.set_xticks(range(0, 361, 90))
            _achse(links, f"Kontrast der Arme in {band} ({images._laenge(lam)}): rot heller als das Mittel des Rings\ngestrichelt: logarithmische Spirale mit {de(abs(phi), 1)}°",
                   "Azimut θ in der Scheibenebene (Grad)", "Radius (kpc), logarithmisch")
            links.grid(False)
            feld = _feld(bilder, hintergrund)
            _himmel(mitte, images.stretch(bilder[hintergrund][0]), feld)
            halb, form = feld * 30, bilder[hintergrund][0].shape
            for arm in range(m):
                x, y = structure.spiral_points(u, structure.spiral_line(u, p_spitze, phase, m, arm), szene["mitte"], neigung, winkel)
                mitte.plot(halb - x / (form[1] - 1) * 2 * halb, -halb + y / (form[0] - 1) * 2 * halb, color="#ffd166", lw=1.8, ls="--")
            mitte.set_xlim(halb, -halb)
            mitte.set_ylim(-halb, halb)
            _massstab(mitte, feld, objekt["entfernung"] * 1e3 * np.radians(1 / 60))
            mitte.set_title(f"Dieselbe Spirale auf dem Bild in {images.BAENDER[hintergrund][0]}\nausgewerteter Bereich: {de(innen * radius * kpc, 1)} bis {de(aussen * radius * kpc, 0)} kpc", fontsize=10.5, color=DUNKEL)
    rechts.axvspan(-m, m, color="#9aa3ab", alpha=0.18, lw=0)
    rechts.legend(fontsize=9, title="Steigungswinkel am Maximum", title_fontsize=9)
    _achse(rechts, f"Stärke der Spiralen mit {m} Armen, |A({m}, p)|; grau: steiler als 45°", "Wellenzahl p in ln r  (tan φ = −m / p)", "Amplitude")
    _titel(fig, f"{objekt['name']}: Steigungswinkel der Spiralarme aus der Zerlegung in logarithmische Spiralen")
    fig.tight_layout()
    _foto(fig)
    return ergebnis


# ----------------------------------------------------------------------------------------- Schritt 7: Seitenansicht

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


# ---------------------------------------------------------------------------------------- Schritt 8: Rotationskurven

def _freeman(x):
    """Form der Rotationskurve einer Exponentialscheibe allein (Freeman 1970), x = Radius / Skalenlänge, Maximum = 1."""
    from scipy.special import i0, i1, k0, k1
    kurve = lambda x: np.sqrt(np.clip((x / 2) ** 2 * (i0(x / 2) * k0(x / 2) - i1(x / 2) * k1(x / 2)), 0, None))
    return kurve(x) / kurve(np.array([2.15]))[0]


def rotation_figure(objekt, bilder, modell, kurven, band="DSS2 Red"):
    """Bild mit dem Bereich der Messung, Rotationskurve mit den Beiträgen von Gas und Sternen, Masse, alle Kurven der Stichprobe."""
    blau, rot, grau = FARBE["UV"], FARBE["Staub"], FARBE["Radio"]
    r, v = modell["r"], modell["v"]
    kpc = modell["entfernung"] * 1e3 * np.radians(1 / 60)                # kpc je Bogenminute mit der Entfernung aus SPARC
    fig, ((oben_l, oben_r), (unten_l, unten_r)) = plt.subplots(2, 2, dpi=DPI, figsize=(14.5, 10.4), gridspec_kw={"width_ratios": [1, 1.45]})
    name = images.available(bilder, [band])
    rand = None
    if name:
        feld = _feld(bilder, name[0])
        _himmel(oben_l, images.stretch(bilder[name[0]][0]), feld)
        winkel = -objekt["galdim_angle"] if np.isfinite(objekt["galdim_angle"]) else 0.0
        quer = max(np.cos(np.radians(modell["neigung"])), 0.05)
        aussen = 2 * r[-1] / kpc
        oben_l.add_patch(Ellipse((0, 0), aussen * quer, aussen, angle=winkel, fill=False, ec="#7fd0ff", lw=1.5))
        if np.isfinite(objekt["galdim_majaxis"]):
            rand = objekt["galdim_majaxis"] / 2 * kpc
            oben_l.add_patch(Ellipse((0, 0), objekt["galdim_majaxis"] * quer, objekt["galdim_majaxis"], angle=winkel, fill=False, ec="#ffd166", lw=1.3, ls="--"))
        _massstab(oben_l, feld, kpc)
        _kompass(oben_l, feld)
        oben_l.set_title(f"{objekt['name']} ({name[0]}), Feld {de(feld * 60, 0)}′\ngelb: Rand der Sternscheibe{'' if rand is None else f' ({de(rand, 0)} kpc)'}, "
                         f"blau: letzter Messpunkt ({de(r[-1], 0)} kpc)", fontsize=10.5, color=DUNKEL)
    else:
        oben_l.axis("off")
    oben_r.fill_between(r, modell["sichtbar"], v, color=blau, alpha=0.13, lw=0, label="Differenz: Dunkle Materie")
    oben_r.errorbar(r, v, yerr=modell["fehler"], fmt="o", ms=4.5, color=DUNKEL, ecolor="#9aa3ab", elinewidth=1, label="gemessen (21-cm-Linie des Wasserstoffs, Hα)", zorder=4)
    oben_r.plot(r, modell["sichtbar"], color=rot, lw=2.4, label="Gas und Sterne zusammen: erwartet ohne Dunkle Materie")
    oben_r.plot(r, modell["sterne"], color=FARBE["nahes IR"], lw=1.4, label="Sterne allein (aus dem Bild bei 3,6 µm)")
    oben_r.plot(r, np.sign(modell["gas"]) * np.abs(modell["gas"]), color=grau, lw=1.4, label="Gas allein (aus der 21-cm-Karte)")
    if rand is not None and rand < r[-1]:
        oben_r.axvline(rand, color="#d9a400", lw=1.2, ls="--")
        oben_r.text(rand, 0.03, " Rand der Sternscheibe", transform=oben_r.get_xaxis_transform(), color="#a17a00", fontsize=8.8, ha="left", va="bottom")
    oben_r.annotate(f"{de(v[-1], 0)} km/s gemessen\n{de(modell['sichtbar'][-1], 0)} km/s erwartet", (r[-1], 0.5 * (v[-1] + modell["sichtbar"][-1])), xytext=(-8, 0),
                    textcoords="offset points", ha="right", va="center", fontsize=9, color=blau, fontweight="bold")
    oben_r.set_xlim(0, 1.04 * r[-1])
    oben_r.set_ylim(min(0, 1.1 * modell["gas"].min()), 1.42 * v.max())
    oben_r.legend(fontsize=8.8, loc="upper left", ncol=2, frameon=False)
    _achse(oben_r, f"Rotationskurve von {objekt['name']}: flach bei {de(modell['flach'], 0)} km/s bis {de(r[-1], 0)} kpc", "Radius r (kpc)", "Kreisgeschwindigkeit v (km/s)")
    hoch = int(np.floor(np.log10(modell["masse"][-1])))                 # Achse in Einheiten von 10^hoch Sonnenmassen
    einheit = 10.0 ** hoch
    masse = lambda m: f"{de(m / 10.0 ** int(np.floor(np.log10(m))), 1)} · 10{_hoch(int(np.floor(np.log10(m))))} M☉"
    unten_l.fill_between(r, modell["masse_sichtbar"] / einheit, modell["masse"] / einheit, color=blau, alpha=0.13, lw=0)
    unten_l.plot(r, modell["masse"] / einheit, color=DUNKEL, lw=2.2, label="aus der Rotation: M(<r) = v² r / G")
    unten_l.plot(r, modell["masse_sichtbar"] / einheit, color=rot, lw=2.2, label="Gas und Sterne")
    unten_l.annotate(masse(modell["masse"][-1]), (r[-1], modell["masse"][-1] / einheit), xytext=(-34, -4), textcoords="offset points", ha="right", va="top", fontsize=9, color=DUNKEL)
    unten_l.annotate(masse(modell["masse_sichtbar"][-1]), (r[-1], modell["masse_sichtbar"][-1] / einheit), xytext=(-6, 5), textcoords="offset points", ha="right", va="bottom", fontsize=9, color=rot)
    unten_l.text(0.62 * r[-1], 0.5 * (modell["masse"][-1] + modell["masse_sichtbar"][-1]) / einheit * 0.62, f"dunkel:\n{de(100 * modell['dunkel'][-1], 0)} %\nbei {de(r[-1], 0)} kpc",
                 ha="center", va="center", fontsize=10, color=blau, fontweight="bold")
    unten_l.set_xlim(0, 1.04 * r[-1])
    unten_l.set_ylim(0, None)
    unten_l.legend(fontsize=8.8, loc="upper left", frameon=False)
    _achse(unten_l, "Masse innerhalb des Radius", "Radius r (kpc)", f"M(<r) (10{_hoch(hoch)} Sonnenmassen)")
    for kurve in kurven.values():
        unten_r.plot(kurve["x"], kurve["y"], color=grau, lw=0.8, alpha=0.4)
    x = np.linspace(0.05, 15, 300)
    unten_r.plot([], [], color=grau, lw=1.2, label=f"{len(kurven)} Galaxien aus SPARC (beste Güte)")
    unten_r.plot(r / modell["skalenlaenge"], v / modell["flach"], color=DUNKEL, lw=2.2, label=objekt["name"])
    unten_r.plot(x, _freeman(x), color=rot, lw=2.2, ls="--", label="Exponentialscheibe allein (Maximum auf 1 gesetzt)")
    dunkel = np.array([kurve["dunkel"] for kurve in kurven.values()])
    flach = sum(kurve["ende"] >= 0.9 for kurve in kurven.values())
    unten_r.set_xlim(0, 15)
    unten_r.set_ylim(0, 1.75)
    unten_r.legend(fontsize=8.8, loc="upper left", ncol=2, frameon=False)
    _achse(unten_r, f"Alle Kurven: bei {flach} von {len(kurven)} liegt v am letzten Messpunkt höchstens 10 % unter dem Maximum,\n"
                    f"der dunkle Anteil dort beträgt im Median {de(100 * np.median(dunkel), 0)} %", "Radius / Skalenlänge der Sternscheibe", "v / v im flachen Teil")
    _titel(fig, f"Rotationskurven: {objekt['name']} ({de(modell['entfernung'], 1)} Mpc, Neigung {de(modell['neigung'], 0)}°) und die Stichprobe SPARC")
    fig.tight_layout(rect=[0, 0, 1, 0.975])
    _foto(fig)
