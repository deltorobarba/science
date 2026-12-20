"""Notebook nebulae, Schritte 1 bis 3: Gasnebel der Milchstraße, ihre Bilder in Emissionslinien und die Ionisation.

Quellen: SIMBAD (Nebel mit Messier- oder NGC-Nummer, O-Sterne mit Spektraltyp), der Dienst hips2fits des CDS
(Himmelskarte des neutralen Wasserstoffs aus HI4PI, Weitfeld aus VPHAS+, DSS2 und WISE), das Hubble Legacy Archive
bei MAST (Dienst fitscut: Mosaike des Hubble-Teleskops verkleinert als FITS) und die Kalibration der O-Sterne von
Martins, Schaerer & Hillier (2005, A&A 436, 1049). Abfragen und Cache laufen über das Modul catalog aus dem Notebook galaxies; der Cache data/galaxies/ ist
derselbe wie dort.
"""
import re

import numpy as np
import pandas as pd
import requests
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from scipy import ndimage

import catalog
import images

# Objekttyp in SIMBAD: (Name, was leuchtet), in der Reihenfolge, in der ein Objekt mit mehreren Typen eingeordnet wird
ARTEN = {
    "SNR": ("Supernova-Überrest", "Supernova-Überreste", "Gas, das die Stoßwelle einer Sternexplosion aufheizt"),
    "PN": ("Planetarischer Nebel", "Planetarische Nebel", "abgestoßene Hülle eines sterbenden Sterns, ionisiert vom heißen Kern"),
    "HII": ("H-II-Region", "H-II-Regionen", "Wasserstoff, den junge heiße Sterne ionisieren"),
    "RNe": ("Reflexionsnebel", "Reflexionsnebel", "Staub, der das Licht naher Sterne streut"),
}
# Nachbargalaxien, deren Nebel eigene NGC-Nummern tragen: RA, Dec, Radius in Grad
NACHBARN = {"LMC": (80.89, -69.76, 6.0), "SMC": (13.19, -72.83, 3.5), "M 31": (10.68, 41.27, 1.5), "M 33": (23.46, 30.66, 0.6),
            "M 101": (210.80, 54.35, 0.3), "NGC 6822": (296.24, -14.80, 0.3)}
PC = 3.0857e18                     # Parsec in cm
ALPHA_B = 2.59e-13                 # Rekombinationskoeffizient von Wasserstoff bei 10 000 K in cm³/s (Osterbrock & Ferland 2006)

# Martins, Schaerer & Hillier (2005), Tabellen 4 bis 6: log der ionisierenden Photonen je Sekunde (Q0) für die
# Spektraltypen O3 bis O9.5 und die Leuchtkraftklassen V (Zwerge), III (Riesen) und I (Überriesen)
UNTERTYP = [3, 4, 5, 5.5, 6, 6.5, 7, 7.5, 8, 8.5, 9, 9.5]
LOG_Q = {
    "V": [49.64, 49.44, 49.22, 49.10, 48.99, 48.88, 48.75, 48.61, 48.44, 48.27, 48.06, 47.88],
    "III": [49.77, 49.64, 49.48, 49.40, 49.32, 49.23, 49.13, 49.01, 48.88, 48.75, 48.65, 48.42],
    "I": [49.78, 49.70, 49.62, 49.58, 49.52, 49.46, 49.41, 49.31, 49.25, 49.19, 49.11, 49.00],
}

FITSCUT = "https://archive.stsci.edu/cgi-bin/hla/fitscut.cgi"
# Filter der Kamera WFC3: (Linie, Wellenlänge in nm, Kanal in der Hubble-Palette, welches Gas dort leuchtet)
LINIEN = {
    "f673n": ("[S II]", 672, "rot", "einfach ionisierter Schwefel: an der Ionisationsfront, wo der Wasserstoff neutral wird"),
    "f657n": ("Hα + [N II]", 656, "grün", "Wasserstoff, der rekombiniert: das ganze ionisierte Gas"),
    "f502n": ("[O III]", 501, "blau", "zweifach ionisierter Sauerstoff: Photonen über 35 eV, nahe den Sternen"),
}


# ------------------------------------------------------------------------------------------- Schritt 1: Auswahl

def _kurz(kennung):
    return re.sub(r"\s+", " ", kennung).strip()


def sample():
    """Alle Objekte in SIMBAD mit Messier- oder NGC-Nummer, die einen der Typen in ARTEN tragen: eine Zeile je Nebel.

    Spalten: name, art, ort (Milchstraße oder Nachbargalaxie), ra, dec, l, b (galaktische Länge und Breite in Grad),
    groesse (Bogenminuten), entfernung (pc), durchmesser (pc). SIMBAD führt viele Nebel unter dem Typ ihres
    Sternhaufens (M 16 als offener Haufen); die Tabelle otypes nennt alle Typen eines Objekts.
    """
    grenze = ("o.otype IN (" + ", ".join(f"'{a}'" for a in ARTEN) + ") AND (i.id LIKE 'M %' OR i.id LIKE 'NGC %')")
    tabellen = "JOIN otypes AS o ON o.oidref = b.oid JOIN ident AS i ON i.oidref = b.oid"

    def laden():
        roh = catalog._tap(f"SELECT b.oid, b.ra, b.dec, b.galdim_majaxis, o.otype AS art, i.id FROM basic AS b {tabellen} WHERE {grenze}")
        dist = catalog._entfernungen(catalog._tap(
            f"SELECT m.oidref, m.dist, m.unit FROM mesDistance AS m JOIN otypes AS o ON o.oidref = m.oidref JOIN ident AS i ON i.oidref = m.oidref WHERE {grenze}"))
        zeilen = []
        for oid, gruppe in roh.groupby("oid"):
            namen = sorted({_kurz(k) for k in gruppe["id"] if re.fullmatch(r"(M|NGC) +\d+", k)}, key=lambda k: (not k.startswith("M "), len(k), k))
            if namen:                                                       # Teilstücke wie NGC 1333A haben keine eigene Nummer
                art = next(a for a in ARTEN if a in set(gruppe["art"]))
                erste = gruppe.iloc[0]
                zeilen.append({"oid": oid, "name": namen[0], "art": art, "ra": erste["ra"], "dec": erste["dec"], "groesse": erste["galdim_majaxis"]})
        return pd.DataFrame(zeilen).join(dist[["entfernung"]] * 1e6, on="oid")           # Mpc in pc

    frame = catalog._cache("simbad_nebel.csv", laden)
    ort = SkyCoord(frame["ra"].to_numpy() * u.deg, frame["dec"].to_numpy() * u.deg)
    frame["ort"] = "Milchstraße"
    for galaxie, (ra, dec, radius) in NACHBARN.items():
        frame.loc[ort.separation(SkyCoord(ra * u.deg, dec * u.deg)).deg < radius, "ort"] = galaxie
    frame = frame[(frame["ort"] != "Milchstraße") | ~(frame["entfernung"] > 30e3)].copy()
    ort = SkyCoord(frame["ra"].to_numpy() * u.deg, frame["dec"].to_numpy() * u.deg).galactic
    frame["l"], frame["b"] = ort.l.wrap_at(180 * u.deg).deg, ort.b.deg
    frame["durchmesser"] = frame["entfernung"] * np.radians(frame["groesse"] / 60)
    return frame.sort_values("name").reset_index(drop=True)


def sample_text(katalog):
    """Zwei Sätze: wie viele Nebel je Typ in der Milchstraße, wie viele in Nachbargalaxien, und ihre Lage zur Ebene der Milchstraße."""
    hier = katalog[katalog["ort"] == "Milchstraße"]
    zahl = hier["art"].value_counts()
    teile = ", ".join(f"{zahl.get(a, 0)} {ARTEN[a][1]}" for a in ARTEN)
    fremd = katalog[katalog["ort"] != "Milchstraße"]["ort"].value_counts()
    breite = hier.groupby("art")["b"].apply(lambda b: b.abs().median())
    return (f"SIMBAD führt {len(hier)} Nebel der Milchstraße mit Messier- oder NGC-Nummer: {teile}. "
            f"{len(katalog) - len(hier)} weitere liegen in Nachbargalaxien ({', '.join(f'{g} {n}' for g, n in fremd.items())}).\n"
            f"Abstand von der Ebene der Milchstraße (Median der galaktischen Breite): H-II-Regionen {catalog.de(breite.get('HII', np.nan), 1)}°, "
            f"Planetarische Nebel {catalog.de(breite.get('PN', np.nan), 1)}°.")


def top_frame(katalog, zahl=12):
    """Tabelle zur Auswahl: erst die Nebel der Milchstraße mit Messier-Nummer, dann die mit NGC-Nummer nach Größe am Himmel."""
    hier = katalog[katalog["ort"] == "Milchstraße"]
    messier = hier[hier["name"].str.startswith("M ")]
    messier = messier.iloc[np.argsort(messier["name"].str[2:].astype(int).to_numpy())]
    teil = pd.concat([messier, hier[~hier["name"].str.startswith("M ")].sort_values("groesse", ascending=False)]).head(zahl)
    wert = lambda x, einheit, stellen=1: f"{catalog.de(x, 0 if abs(x) >= 10 else stellen)} {einheit}".replace(" ′", "′").replace(" °", "°") if np.isfinite(x) else ""
    return pd.DataFrame({
        "Typ": [ARTEN[a][0] for a in teil["art"]],
        "Entfernung": [wert(d / 1e3, "kpc", 2) for d in teil["entfernung"]],
        "Größe am Himmel": [wert(g, "′") for g in teil["groesse"]],
        "Durchmesser": [wert(d, "pc") for d in teil["durchmesser"]],
        "galaktische Breite": [wert(b, "°") for b in teil["b"]],
    }, index=pd.Index(teil["name"], name=f"Nebel (von {len(hier)})"))


HIPS2FITS = "https://alasky.cds.unistra.fr/hips-image-services/hips2fits"       # Dienst des CDS: Ausschnitte aus Durchmusterungen als FITS
HIMMEL = "CDS/P/HI4PI/NHI"         # Durchmusterung der 21-cm-Linie (Effelsberg und Parkes): Säulendichte des neutralen Wasserstoffs


def hydrogen_map(pixel=720):
    """Säulendichte des neutralen Wasserstoffs (H I) am ganzen Himmel in galaktischen Koordinaten, in Atomen je cm².

    Feld (pixel/2, pixel): Zeilen von b = −90° bis +90°, Spalten von l = +180° bis −180°. Aus dem Cache oder vom
    Dienst hips2fits. Gibt None, wenn der Dienst nicht liefert; die Karte der Nebel steht dann auf leerem Hintergrund.
    """
    datei = catalog.ORDNER / f"hips_hi4pi_himmel_{pixel}px.fits"
    if not datei.exists():
        catalog.ORDNER.mkdir(parents=True, exist_ok=True)
        mitte = SkyCoord(0 * u.deg, 0 * u.deg, frame="galactic").icrs      # der Dienst erwartet die Bildmitte in RA und Dec
        parameter = {"hips": HIMMEL, "width": pixel, "height": pixel // 2, "fov": 360, "projection": "CAR", "coordsys": "galactic",
                     "ra": f"{mitte.ra.deg:.6f}", "dec": f"{mitte.dec.deg:.6f}", "format": "fits"}
        try:
            antwort = requests.get(HIPS2FITS, params=parameter, timeout=300)
        except requests.RequestException:
            antwort = None
        if antwort is None or not antwort.ok or antwort.content[:6] != b"SIMPLE":
            print("Der Dienst hips2fits hat die Himmelskarte des neutralen Wasserstoffs nicht geliefert. Die Karte zeigt nur die Nebel.")
            return None
        datei.write_bytes(antwort.content)
    with fits.open(datei) as hdul:
        return np.asarray(hdul[0].data, dtype=float)


def pick(katalog, name):
    """Die Zeile eines Nebels nach Namen (M 16, NGC 6611)."""
    treffer = katalog[katalog["name"] == _kurz(name)]
    if treffer.empty:
        beispiele = ", ".join(katalog[katalog["name"].str.startswith("M ")]["name"].head(8))
        raise ValueError(f"{name} steht nicht in der Tabelle der Nebel. Beispiele: {beispiele}.")
    return treffer.iloc[0]


def facts_text(nebel):
    """Ein Satz zum gewählten Nebel: Typ, Entfernung, Größe am Himmel und in Parsec."""
    art, _, was = ARTEN[nebel["art"]]
    text = f"{nebel['name']}: {art} ({was})"
    if np.isfinite(nebel["entfernung"]):
        text += f", Entfernung {catalog.de(nebel['entfernung'] / 1e3, 1)} kpc"
    if np.isfinite(nebel["groesse"]):
        kurz = lambda wert: catalog.de(wert, 0 if wert >= 10 else 1)
        text += f", Ausdehnung laut SIMBAD {kurz(nebel['groesse'])}′"
        if np.isfinite(nebel["durchmesser"]):
            text += f" = {kurz(nebel['durchmesser'])} pc"
    return text + f", galaktische Breite {catalog.de(nebel['b'], 1)}°."


# Durchmusterungen für das Weitfeld (Kennung beim CDS): VPHAS+ mit Schmalbandfilter Hα (nur südliche Milchstraße),
# sonst die Fotoplatten des DSS2; im Infraroten WISE bei 3,4, 12 und 22 µm
SICHTBAR = {"Hα": "CDS/P/VPHAS/DR4/Halpha", "r": "CDS/P/VPHAS/DR4/r", "g": "CDS/P/VPHAS/DR4/g"}
PLATTEN = {"rot": "CDS/P/DSS2/red", "blau": "CDS/P/DSS2/blue"}
INFRAROT = {"W4": "CDS/P/allWISE/W4", "W3": "CDS/P/allWISE/W3", "W1": "CDS/P/allWISE/W1"}


def hips(kennung, ra, dec, feld, pixel=1200):
    """Bildausschnitt aus einer Durchmusterung über den Dienst hips2fits des CDS: Feld (pixel, pixel) oder None.

    feld: Kantenlänge in Grad; Norden oben, Osten links. Deckt die Durchmusterung die Position nicht ab, kommt ein
    leeres Bild (dann None). Die Antwort liegt danach in data/galaxies/.
    """
    name = re.sub(r"[^A-Za-z0-9]+", "_", kennung).strip("_").lower()
    datei = catalog.ORDNER / f"hips_{name}_{ra:.4f}_{dec:+.4f}_{feld * 60:.1f}arcmin_{pixel}px.fits"
    if not datei.exists():
        catalog.ORDNER.mkdir(parents=True, exist_ok=True)
        parameter = {"hips": kennung, "width": pixel, "height": pixel, "fov": feld, "projection": "TAN", "coordsys": "icrs",
                     "ra": f"{ra:.5f}", "dec": f"{dec:.5f}", "format": "fits"}
        try:
            antwort = requests.get(HIPS2FITS, params=parameter, timeout=300)
        except requests.RequestException:
            antwort = None
        if antwort is None or not antwort.ok or antwort.content[:6] != b"SIMPLE":
            return None
        datei.write_bytes(antwort.content)
    with fits.open(datei) as hdul:
        bild = np.asarray(hdul[0].data, dtype=float)
    return bild if np.isfinite(bild).mean() > 0.5 else None


def wide(nebel, feld, pixel=1200):
    """Weitfeld um den Nebel: {"feld": Grad, "quelle": "VPHAS+" oder "DSS2", "bilder": {Band: Bild}}.

    Sichtbares Licht aus VPHAS+ (Hα, r, g) oder, wo VPHAS+ nicht beobachtet hat, aus dem DSS2 (rote und blaue Platte);
    dazu drei Bänder von WISE. Was der Dienst nicht liefert, fehlt in bilder.
    """
    hole = lambda kennungen: {band: hips(kennung, nebel["ra"], nebel["dec"], feld, pixel) for band, kennung in kennungen.items()}
    sichtbar, quelle = hole(SICHTBAR), "VPHAS+"
    if any(bild is None for bild in sichtbar.values()):
        print(f"VPHAS+ hat {nebel['name']} nicht beobachtet (die Durchmusterung deckt nur die südliche Milchstraße ab). Das sichtbare Licht kommt aus dem DSS2.")
        sichtbar, quelle = hole(PLATTEN), "DSS2"
    bilder = {band: bild for band, bild in {**sichtbar, **hole(INFRAROT)}.items() if bild is not None}
    fehlt = [band for band in list(sichtbar) + list(INFRAROT) if band not in bilder]
    if fehlt:
        print(f"Der Dienst hips2fits hat nicht geliefert: {', '.join(fehlt)}. Diese Bänder fehlen in diesem Lauf.")
    return {"feld": feld, "quelle": quelle, "bilder": bilder}


# ------------------------------------------------------------------------------ Schritt 2: Bilder in Emissionslinien

def narrowband(vorlage, verkleinerung=0.25):
    """Mosaik des Hubble-Teleskops in drei Schmalbandfiltern: {"bilder": {Filter: Bild}, "wcs": WCS, "skala": Bogensekunden je Pixel}.

    vorlage: Name des Datensatzes im Hubble Legacy Archive mit {} für den Filter (f673n, f657n, f502n). Der Dienst
    fitscut liefert das ganze Mosaik verkleinert als FITS (bei 0,25 je Filter 17 MB statt 256 MB). Gibt None, wenn
    das Archiv nicht liefert. Die Dateien liegen danach in data/galaxies/.
    """
    if not vorlage:
        return None
    catalog.ORDNER.mkdir(parents=True, exist_ok=True)
    bilder, lage = {}, None
    for kuerzel in LINIEN:
        name = vorlage.format(kuerzel)
        datei = catalog.ORDNER / f"{name}_x{verkleinerung:g}.fits"
        if not datei.exists():
            try:
                antwort = requests.get(FITSCUT, params={"red": name, "size": "ALL", "zoom": f"{verkleinerung:g}", "format": "fits"}, timeout=600)
            except requests.RequestException:
                antwort = None
            if antwort is None or not antwort.ok or antwort.content[:6] != b"SIMPLE":
                print(f"Das Archiv hat das Bild im Filter {kuerzel.upper()} nicht geliefert. Die Schmalbandbilder fehlen in diesem Lauf.")
                return None
            datei.write_bytes(antwort.content)
        with fits.open(datei) as hdul:
            bilder[kuerzel], kopf = np.asarray(hdul[0].data, dtype=float), hdul[0].header
        if lage is None:
            wcs = WCS(naxis=2)                # nur die lineare Abbildung, wie beim Mosaik von M 51
            wcs.wcs.ctype = [kopf["CTYPE1"], kopf["CTYPE2"]]
            wcs.wcs.crval = [kopf["CRVAL1"], kopf["CRVAL2"]]
            wcs.wcs.crpix = [kopf["CRPIX1"], kopf["CRPIX2"]]
            wcs.wcs.cd = [[kopf["CD1_1"], kopf["CD1_2"]], [kopf["CD2_1"], kopf["CD2_2"]]]
            lage = {"wcs": wcs, "skala": float(np.hypot(kopf["CD1_1"], kopf["CD2_1"])) * 3600}
    return {"bilder": bilder, **lage}


def lines(daten):
    """Die drei Linienbilder ohne Untergrund, jedes auf seine hellen Stellen normiert (0 bis etwa 1), und die Maske der gültigen Pixel."""
    gueltig = np.all([np.isfinite(b) for b in daten["bilder"].values()], axis=0)
    fertig = {}
    for kuerzel, bild in daten["bilder"].items():
        unten, oben = np.percentile(bild[gueltig], [0.5, 99.5])
        fertig[kuerzel] = np.where(gueltig, (bild - unten) / (oben - unten), 0.0)
    return fertig, gueltig


def composite(kanaele, weich=0.25, saettigung=1.25, kontrast=(25, 0.25, 0.02)):
    """Farbbild aus drei auf 1 normierten Bildern (rot, grün, blau), jedes für sich mit einer asinh-Kurve gestreckt."""
    bild = np.dstack([np.arcsinh(np.clip(k, 0, None) / weich) / np.arcsinh(1 / weich) for k in kanaele])
    grau = bild.mean(axis=2, keepdims=True)
    bild = images._schulter(np.clip(grau + saettigung * (bild - grau), 0, None))
    return images._kontrast(bild, *kontrast)


def palette(daten, weich=0.25, saettigung=1.25):
    """Farbbild in der Hubble-Palette: rot = [S II], grün = Hα, blau = [O III]. Feld (Höhe, Breite, 3) mit 0 bis 1.

    Die Linien sind sehr verschieden hell (Hα etwa zehnmal heller als die beiden anderen). Deshalb wird jede Linie für
    sich normiert und gestreckt: Die Farbe zeigt, welche Linie an einer Stelle relativ überwiegt, nicht ihr wahres
    Verhältnis.
    """
    bilder, gueltig = lines(daten)
    bild = composite([bilder[k] for k in ("f673n", "f657n", "f502n")], weich, saettigung)
    bild[~gueltig] = 0
    return bild


def fill(bild, sigma=12):
    """Füllt leere Pixel (NaN) mit dem Mittel der gültigen Pixel in ihrer Umgebung."""
    leer = ~np.isfinite(bild)
    if not leer.any():
        return bild
    gewicht = ndimage.gaussian_filter((~leer).astype(float), sigma)
    mittel = ndimage.gaussian_filter(np.where(leer, 0.0, bild), sigma) / np.maximum(gewicht, 1e-6)
    return np.where(leer, mittel, bild)


def normal(bild, weiss=99.7, himmel=20):
    """Bild ohne Himmelshintergrund (Perzentil himmel), auf seine hellen Stellen normiert (0 bis etwa 1); leere Pixel bleiben NaN."""
    unten = np.nanpercentile(bild, himmel)
    return (bild - unten) / (np.nanpercentile(bild, weiss) - unten)


# --------------------------------------------------------------------- Schritt 3: Sterne, Strömgren-Kugel, Front

def _photonen(typ):
    """Ionisierende Photonen je Sekunde aus einem Spektraltyp wie O4V((f+))+O7.5V: Summe über alle O-Sterne darin."""
    gesamt = 0.0
    for teil in re.split(r"\+", str(typ)):
        treffer = re.match(r"\s*O(\d(?:\.\d)?)\s*(III|II|IV|Iab|Ia|Ib|I|V)?", teil)
        if treffer:
            klasse = treffer.group(2) or "V"
            tabelle = "V" if klasse in ("V", "IV") else "III" if klasse in ("III", "II") else "I"
            gesamt += 10 ** np.interp(np.clip(float(treffer.group(1)), 3, 9.5), UNTERTYP, LOG_Q[tabelle])
    return gesamt


def o_stars(nebel, radius, faktor=1.5):
    """O-Sterne aus SIMBAD im Umkreis des 1,5-fachen Radius (radius in Bogenminuten) um den Nebel, mit den ionisierenden Photonen je Sekunde (Spalte q).

    Die Photonenrate folgt aus Spektraltyp und Leuchtkraftklasse (Tabelle LOG_Q); Begleiter vom Typ B zählen nicht.
    """
    umkreis = faktor * radius / 60

    def laden():
        return catalog._tap("SELECT b.main_id, b.ra, b.dec, b.sp_type FROM basic AS b WHERE b.sp_type LIKE 'O%' AND "
                            f"CONTAINS(POINT('ICRS', b.ra, b.dec), CIRCLE('ICRS', {nebel['ra']:.5f}, {nebel['dec']:.5f}, {umkreis:.4f})) = 1")
    schluessel = re.sub(r"[^A-Za-z0-9]+", "_", nebel["name"]).lower()
    frame = catalog._cache(f"simbad_o_sterne_{schluessel}_{umkreis * 60:.1f}arcmin.csv", laden)
    frame["q"] = frame["sp_type"].map(_photonen)
    frame["name"] = frame["main_id"].map(_kurz)
    return frame[frame["q"] > 0].sort_values("q", ascending=False).reset_index(drop=True)


def stromgren(q, dichte):
    """Radius der Strömgren-Kugel in pc: Q = (4/3)·π·R³·n²·α_B, also R = (3Q / (4π n² α_B))^(1/3)."""
    return (3 * q / (4 * np.pi * np.asarray(dichte, dtype=float) ** 2 * ALPHA_B)) ** (1 / 3) / PC


def density(q, radius):
    """Mittlere Dichte in cm⁻³, bei der die Strömgren-Kugel den Radius radius (pc) hat."""
    return float(np.sqrt(3 * q / (4 * np.pi * ALPHA_B * (radius * PC) ** 3)))


def stars_text(sterne, nebel, radius, schnitt=None):
    """Die O-Sterne und ihre Photonen, die mittlere Dichte für den beobachteten Radius (Bogenminuten) und die Lage der Linien im Schnitt."""
    if sterne.empty:
        return "SIMBAD nennt in diesem Umkreis keinen O-Stern mit Spektraltyp und Unterklasse. Die Rechnung zur Strömgren-Kugel entfällt."
    q = sterne["q"].sum()
    r_pc = nebel["entfernung"] * np.radians(radius / 60)
    erster = sterne.iloc[0]
    n = density(q, r_pc)
    text = (f"SIMBAD nennt {len(sterne)} O-Sterne mit Spektraltyp. Der stärkste Strahler ist {erster['name']} ({erster['sp_type']}) "
            f"mit {_zehner(erster['q'])} ionisierenden Photonen je Sekunde ({erster['q'] / q * 100:.0f} %), alle zusammen {_zehner(q)}.\n"
            f"Radius des Nebels {radius:g}′ = {catalog.de(r_pc, 1)} pc. Eine Strömgren-Kugel dieser Größe hat die mittlere Dichte "
            f"{n:.0f} Atome je cm³. Ein einzelner Stern vom Typ O9 V ionisiert bei dieser Dichte {catalog.de(float(stromgren(10 ** LOG_Q['V'][-2], n)), 1)} pc.")
    if schnitt is not None:
        text += (f"\nSchnitt durch die Front: Das Maximum von Hα liegt {schnitt['spitze']['f657n']:.0f} AE, das von [O III] "
                 f"{schnitt['spitze']['f502n']:.0f} AE weiter außen als das von [S II] (ein Pixel = {schnitt['je_pixel']:.0f} AE).")
    return text


def _zehner(wert):
    """Zahl als Zehnerpotenz mit einer Nachkommastelle: 1,2·10⁵⁰."""
    hoch = int(np.floor(np.log10(wert)))
    return f"{catalog.de(wert / 10 ** hoch, 1)}·10{str(hoch).translate(str.maketrans('-0123456789', '⁻⁰¹²³⁴⁵⁶⁷⁸⁹'))}"


def front(daten, nebel, schnitt, breite=9):
    """Helligkeit der drei Linien entlang eines Schnitts durch die Ionisationsfront.

    schnitt: ((x, y) Anfang, (x, y) Ende) in Pixeln des Linienbildes, vom Inneren der Wolke nach außen; breite: Pixel,
    über die quer gemittelt wird. Gibt {"s": Weg in AE ab dem Maximum von [S II], "profil": {Filter: Helligkeit
    zwischen 0 und 1}, "spitze": {Filter: Lage des Maximums in AE}, "start", "ende", "je_pixel": AE je Pixel}
    oder None, wenn das Linienbild oder der Schnitt fehlt.
    """
    if daten is None or schnitt is None:
        return None
    start, ende = schnitt
    (x0, y0), (x1, y1) = start, ende
    laenge = int(np.hypot(x1 - x0, y1 - y0))
    t = np.linspace(0, 1, laenge + 1)
    quer = np.array([-(y1 - y0), x1 - x0]) / np.hypot(x1 - x0, y1 - y0)
    versatz = np.arange(breite) - (breite - 1) / 2
    x = x0 + t[None, :] * (x1 - x0) + versatz[:, None] * quer[0]
    y = y0 + t[None, :] * (y1 - y0) + versatz[:, None] * quer[1]
    je_pixel = daten["skala"] * nebel["entfernung"]                                 # AE je Pixel: Bogensekunden mal Parsec
    profil = {}
    for kuerzel, bild in daten["bilder"].items():
        werte = ndimage.map_coordinates(np.nan_to_num(bild), [y, x], order=1).mean(axis=0)
        werte = werte - werte.min()
        profil[kuerzel] = werte / werte.max()
    weg = t * laenge * je_pixel
    null = weg[np.argmax(profil["f673n"])]
    spitze = {k: float(weg[np.argmax(p)] - null) for k, p in profil.items()}
    return {"s": weg - null, "profil": profil, "spitze": spitze, "start": start, "ende": ende, "je_pixel": je_pixel}
