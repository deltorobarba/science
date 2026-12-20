"""Notebook galaxies: Bilder einer Galaxie aus den Himmelsdurchmusterungen bei SkyView (NASA Goddard), mit Cache (Schritte 3 und 4;
auch für das Notebook nebulae).

SkyView schneidet aus jeder Durchmusterung ein Bild mit demselben Mittelpunkt, Bildfeld und Pixelgitter aus. Die
Bilder liegen danach als FITS-Dateien im Ordner data/galaxies/ und werden beim nächsten Lauf von dort gelesen.
Für die Farbbilder in Schritt 4 dazu: ein tiefes Bild der DESI Legacy Imaging Surveys (legacysurvey.org) in zwei
Bändern und das Mosaik des Hubble-Teleskops von M 51 aus dem Archiv MAST (Space Telescope Science Institute) in vier
Filtern.
"""
import html
import io
import json
import re
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from astropy.io import fits
from astropy.wcs import WCS
from scipy import ndimage

warnings.filterwarnings("ignore", message="Invalid 'BLANK' keyword")

ORDNER = Path("data") / "galaxies"
SKYVIEW = "https://skyview.gsfc.nasa.gov/current/cgi/runquery.pl"
SKYVIEW_FORMULAR = "https://skyview.gsfc.nasa.gov/current/cgi/query.pl"

# Durchmusterung bei SkyView: (Band, Wellenlänge in µm, Auflösung in Bogensekunden, was dort leuchtet, Bereich)
BAENDER = {
    "PSPC 2.0 Deg-Int": ("Röntgen", 1.2e-3, 30, "heißes Gas, Röntgendoppelsterne", "Röntgen"),
    "RASS-Cnt Broad": ("Röntgen", 1.2e-3, 45, "heißes Gas, Röntgendoppelsterne", "Röntgen"),
    "GALEX Far UV": ("fernes UV", 0.153, 4.3, "junge massereiche Sterne", "UV"),
    "GALEX Near UV": ("nahes UV", 0.231, 5.3, "junge Sterne", "UV"),
    "SDSSg": ("sichtbar g", 0.47, 1.4, "Sterne, Staub schluckt Licht", "sichtbar"),
    "SDSSr": ("sichtbar r", 0.62, 1.4, "die meisten Sterne, Gasnebel (Hα)", "sichtbar"),
    "SDSSi": ("sichtbar i", 0.75, 1.4, "ältere Sterne", "sichtbar"),
    "DSS2 Blue": ("sichtbar blau", 0.44, 2.0, "Sterne, Staub schluckt Licht", "sichtbar"),
    "DSS2 Red": ("sichtbar rot", 0.64, 2.0, "die meisten Sterne, Gasnebel (Hα)", "sichtbar"),
    "DSS2 IR": ("nahes IR", 0.81, 2.0, "ältere Sterne", "sichtbar"),
    "WISE 3.4": ("nahes IR", 3.4, 6.1, "alte Sterne: die Masse der Scheibe", "nahes IR"),
    "WISE 12": ("mittleres IR", 12.0, 6.5, "warmer Staub, PAH-Moleküle", "Staub"),
    "WISE 22": ("mittleres IR", 22.0, 12.0, "heißer Staub um junge Sterne", "Staub"),
    "AKARI WIDE-S": ("fernes IR", 90.0, 78, "kalter Staub", "Staub"),
    "NVSS": ("Radio 1,4 GHz", 2.1e5, 45, "Synchrotron: Elektronen im Magnetfeld", "Radio"),
}
# Fehlt eine Durchmusterung an der Position (SDSS und ROSAT PSPC decken nicht den ganzen Himmel ab), kommt der Ersatz
ERSATZ = {"PSPC 2.0 Deg-Int": "RASS-Cnt Broad", "SDSSg": "DSS2 Blue", "SDSSr": "DSS2 Red", "SDSSi": "DSS2 IR"}
BEREICHE = {"Gammastrahlung": ("Gamma",), "Röntgen": ("X-ray", "ROSAT"), "UV": ("UV",), "sichtbar": ("Optical",),
            "Infrarot und Mikrowellen": ("IR:",), "Radio": ("Radio",)}


def surveys():
    """Alle Durchmusterungen, die SkyView anbietet, gruppiert nach Wellenlängenbereich (aus dem Abfrageformular)."""
    datei = ORDNER / "skyview_durchmusterungen.json"
    if datei.exists():
        return json.loads(datei.read_text())
    seite = requests.get(SKYVIEW_FORMULAR, timeout=60).text
    gruppen = {}
    for kennung, block in re.findall(r"<select[^>]*NAME='skv_survey'[^>]*id='([^'>]+)'[^>]*>(.*?)</select>", seite, flags=re.S):
        kennung = re.sub(r"\s*class=$", "", kennung)                   # im Formular steht bei manchen Gruppen id='Name class='
        if not kennung.startswith("Allbands"):
            gruppen[kennung] = [html.unescape(name) for name in re.findall(r"<option>(.*?)</option>", block)]
    if not gruppen:
        raise ConnectionError("Das Formular von SkyView enthält keine Liste der Durchmusterungen.")
    ORDNER.mkdir(parents=True, exist_ok=True)
    datei.write_text(json.dumps(gruppen))
    return gruppen


def survey_text():
    """Ein Satz: wie viele Durchmusterungen SkyView je Wellenlängenbereich anbietet."""
    try:
        gruppen = surveys()
    except (requests.RequestException, ConnectionError):
        return "SkyView liefert gerade keine Liste der Durchmusterungen."
    zahl = {bereich: sum(len(liste) for name, liste in gruppen.items() if any(k in name for k in kennung)) for bereich, kennung in BEREICHE.items()}
    return (f"SkyView bietet {sum(len(l) for l in gruppen.values())} Durchmusterungen an: "
            + ", ".join(f"{bereich} {n}" for bereich, n in zahl.items()) + ".")


def _datei(survey, ra, dec, feld, pixel):
    name = re.sub(r"[^A-Za-z0-9]+", "_", survey).strip("_").lower()
    return ORDNER / f"{name}_{ra:.4f}_{dec:+.4f}_{feld * 60:.1f}arcmin_{pixel}px.fits"


def _lesen(inhalt):
    """FITS-Bytes als (Bild, Kopf) oder None. SkyView schickt ohne Daten eine Datei mit einem einzigen Pixel."""
    try:
        with fits.open(io.BytesIO(inhalt)) as hdul:
            bild, kopf = np.asarray(hdul[0].data, dtype=float), hdul[0].header
    except (OSError, TypeError, ValueError):
        return None
    if bild.ndim != 2 or min(bild.shape) < 8 or np.isfinite(bild).mean() < 0.05 or np.nanstd(bild) == 0:
        return None
    return bild, kopf


def cutout(survey, ra, dec, feld, pixel=600, versuche=3):
    """Bildausschnitt als (Bild, WCS) oder None. feld ist die Kantenlänge in Grad. Aus dem Cache oder von SkyView.

    SkyView antwortet bei schnellen Folgeanfragen manchmal mit einer HTML-Seite statt mit FITS: dann warten und
    wiederholen. Ohne Daten kommt eine FITS-Datei mit einem einzigen Pixel („No data found“). Bei Durchmusterungen,
    die nur einen Teil des Himmels abdecken (die Einträge in ERSATZ), heißt das: keine Abdeckung; die Antwort wird
    abgelegt. Bei allen anderen ist es ein vorübergehender Fehler: nichts ablegen, der nächste Lauf fragt neu.
    """
    datei = _datei(survey, ra, dec, feld, pixel)
    if datei.exists():
        ergebnis = _lesen(datei.read_bytes())
        return None if ergebnis is None else (ergebnis[0], WCS(ergebnis[1]))
    ORDNER.mkdir(parents=True, exist_ok=True)
    parameter = {"Position": f"{ra:.5f},{dec:.5f}", "Survey": survey, "Coordinates": "J2000", "Return": "FITS",
                 "Pixels": str(pixel), "Size": f"{feld:.5f}", "Projection": "Tan", "Sampler": "LI"}
    for versuch in range(versuche):
        try:
            antwort = requests.get(SKYVIEW, params=parameter, timeout=240)
        except requests.RequestException:
            antwort = None
        if antwort is not None and antwort.ok and antwort.content[:6] == b"SIMPLE":
            ergebnis = _lesen(antwort.content)
            if ergebnis is not None or survey in ERSATZ:
                datei.write_bytes(antwort.content)
                return None if ergebnis is None else (ergebnis[0], WCS(ergebnis[1]))
        time.sleep(8 * (versuch + 1))
    return None


def load(ra, dec, feld, namen=None, pixel=600):
    """Alle Bänder aus BAENDER (oder die genannten) für eine Position: {Name der Durchmusterung: (Bild, WCS)}."""
    bilder = {}
    for name in (namen or BAENDER):
        ergebnis = cutout(name, ra, dec, feld, pixel)
        if ergebnis is None and name in ERSATZ:
            print(f"{name} deckt diese Position nicht ab. Ersatz: {ERSATZ[name]}.")
            name = ERSATZ[name]
            ergebnis = cutout(name, ra, dec, feld, pixel)
        if ergebnis is None:
            print(f"{name}: SkyView hat kein Bild geliefert. Das Band fehlt in diesem Lauf.")
        else:
            bilder[name] = ergebnis
    return bilder


def available(bilder, namen):
    """Die Bänder aus namen, für die ein Bild geladen ist (jeweils das Band selbst oder sein Ersatz)."""
    vorhanden = []
    for name in namen:
        try:
            vorhanden.append(pick(bilder, name))
        except KeyError:
            pass
    return list(dict.fromkeys(vorhanden))


def pick(bilder, name):
    """Name des geladenen Bands: der gewünschte oder sein Ersatz."""
    if name in bilder:
        return name
    if ERSATZ.get(name) in bilder:
        return ERSATZ[name]
    raise KeyError(f"Für diese Position gibt es kein Bild in {name}.")


def background(bild, rand=0.08):
    """Himmelshintergrund und sein Rauschen aus einem Rahmen am Bildrand (Median und robuste Streuung)."""
    n = max(2, int(rand * min(bild.shape)))
    rahmen = np.concatenate([bild[:n].ravel(), bild[-n:].ravel(), bild[n:-n, :n].ravel(), bild[n:-n, -n:].ravel()])
    rahmen = rahmen[np.isfinite(rahmen)]
    median = np.median(rahmen)
    return median, 1.4826 * np.median(np.abs(rahmen - median))


def stretch(bild, schwarz=None, weiss=99.7, weich=0.02):
    """Bild auf 0 bis 1 mit asinh-Streckung: schwache Außenbereiche und heller Kern zugleich sichtbar.

    schwarz: Wert für Schwarz (Standard: Himmelshintergrund plus die halbe Streuung des Rauschens),
    weiss: Perzentil für den hellsten Wert.
    """
    grund, rauschen = background(bild)
    unten = grund + 0.5 * rauschen if schwarz is None else schwarz
    oben = np.nanpercentile(bild, weiss)
    x = np.clip((bild - unten) / (oben - unten), 0, None)
    return np.clip(np.arcsinh(x / weich) / np.arcsinh(1 / weich), 0, 1)


def rgb(rot, gruen, blau, gewicht=(1.0, 1.0, 1.0), weiss=99.7, weich=0.02):
    """Farbbild aus drei Bildern auf demselben Pixelgitter; jedes Band wird für sich gestreckt."""
    kanaele = [g * stretch(np.nan_to_num(b, nan=np.nanmedian(b)), weiss=weiss, weich=weich) for b, g in zip((rot, gruen, blau), gewicht)]
    return np.clip(np.dstack(kanaele), 0, 1)


def lupton(rot, gruen, blau, gewicht=(1.0, 1.0, 1.0), weiss=99.7, weich=0.02):
    """Farbbild nach Lupton et al. (2004): Die Streckung wirkt auf die Gesamthelligkeit, das Verhältnis der Bänder bleibt.

    So behalten blaue Arme und ein gelber Kern ihre Farbe. Braucht Bilder mit linearer Helligkeit (SDSS), keine
    Fotoplatten (DSS2).
    """
    kanaele = [g * (np.nan_to_num(b, nan=np.nanmedian(b)) - background(b)[0]) for b, g in zip((rot, gruen, blau), gewicht)]
    hell = np.clip(sum(kanaele) / 3, 1e-12, None)
    hell = hell / np.percentile(hell, weiss)
    faktor = np.arcsinh(hell / weich) / np.arcsinh(1 / weich) / hell
    norm = np.percentile(sum(kanaele) / 3, weiss)
    bild = np.dstack([np.clip(k / norm, 0, None) * faktor for k in kanaele])
    spitze = np.maximum(bild.max(axis=2, keepdims=True), 1.0)
    return np.clip(bild / spitze, 0, 1)


def band_frame(bilder):
    """Je geladenem Band: Wellenlänge, Auflösung und was dort leuchtet."""
    zeilen = {}
    for name in bilder:
        band, lam, aufl, quelle, _ = BAENDER[name]
        zeilen[name] = {"Band": band, "Wellenlänge": _laenge(lam), "Auflösung": f"{aufl:g}″".replace(".", ","), "was leuchtet": quelle[:48]}
    frame = pd.DataFrame(zeilen).T
    frame.index.name = "Durchmusterung"
    return frame


def _laenge(mikrometer):
    if mikrometer < 0.01:
        return f"{mikrometer * 1e3:.2g} nm".replace(".", ",")
    if mikrometer < 1e3:
        return f"{mikrometer:.3g} µm".replace(".", ",")
    return f"{mikrometer / 1e4:.3g} cm".replace(".", ",")


# ------------------------------------------------------------------------- Mosaik des Hubble-Teleskops (Schritt 4)

# Kürzel im Dateinamen: (Filter der Kamera ACS, Wellenlänge in µm, was dort leuchtet)
MOSAIK = {"i": ("F814W", 0.814, "ältere Sterne"), "v": ("F555W", 0.555, "Sterne"), "b": ("F435W", 0.435, "junge Sterne"),
          "h": ("F658N", 0.658, "ionisiertes Gas (Hα)")}


def mosaic(vorlage, ra, dec):
    """Mosaik des Hubble-Teleskops in vier Filtern: {"bilder": {Kürzel: Bild}, "wcs": WCS, "skala": Bogensekunden je Pixel}.

    vorlage: Adresse der FITS-Dateien mit {} für das Kürzel des Filters (i, v, b, h); None: kein Mosaik.
    Gibt None, wenn die Dateien nicht ladbar sind oder die Position (ra, dec) nicht im Mosaik liegt. Die Dateien
    (je etwa 25 MB) liegen danach in data/galaxies/.
    """
    if not vorlage:
        return None
    ORDNER.mkdir(parents=True, exist_ok=True)
    bilder, lage = {}, None
    for kuerzel in MOSAIK:
        adresse = vorlage.format(kuerzel)
        datei = ORDNER / adresse.rsplit("/", 1)[-1]
        if not datei.exists():
            try:
                antwort = requests.get(adresse, timeout=600)
            except requests.RequestException:
                antwort = None
            if antwort is None or not antwort.ok or antwort.content[:6] != b"SIMPLE":
                print(f"Das Archiv hat das Mosaik im Filter {MOSAIK[kuerzel][0]} nicht geliefert. Das Hubble-Bild fehlt in diesem Lauf.")
                return None
            datei.write_bytes(antwort.content)
        with fits.open(datei) as hdul:
            bilder[kuerzel], kopf = np.asarray(hdul[0].data, dtype=float), hdul[0].header
        if lage is None:                      # nach der ersten Datei prüfen, ob die Galaxie im Mosaik liegt
            wcs = WCS(naxis=2)                # nur die lineare Abbildung: Der Kopf enthält noch die Verzeichnung der Einzelbilder
            wcs.wcs.ctype = [kopf["CTYPE1"], kopf["CTYPE2"]]
            wcs.wcs.crval = [kopf["CRVAL1"], kopf["CRVAL2"]]
            wcs.wcs.crpix = [kopf["CRPIX1"], kopf["CRPIX2"]]
            wcs.wcs.cd = [[kopf["CD1_1"], kopf["CD1_2"]], [kopf["CD2_1"], kopf["CD2_2"]]]
            x, y = (float(k) for k in wcs.wcs_world2pix(ra, dec, 0))
            hoehe, breite = bilder[kuerzel].shape
            if not (0 <= x < breite and 0 <= y < hoehe) or bilder[kuerzel][int(y), int(x)] == 0:
                print("Das Mosaik enthält diese Position nicht. Das Hubble-Bild entfällt.")
                return None
            lage = {"wcs": wcs, "skala": float(np.hypot(*wcs.pixel_scale_matrix[:, 1])) * 3600, "mitte": (x, y)}
    return {"bilder": bilder, **lage}


def line_emission(mosaik):
    """Aus dem Mosaik: die drei breiten Filter, das Gas (Hα) und die Maske der gültigen Pixel als (i, v, b, gas, gültig).

    Je Filter wird der Himmel abgezogen; die drei breiten Filter werden so gewichtet, dass die mittlere Farbe der
    Galaxie neutral ist. Vom schmalen Filter F658N wird das Sternlicht abgezogen (Mittel aus F555W und F814W), übrig
    bleibt die Linie Hα des ionisierten Gases, normiert auf ihre hellsten Stellen.
    """
    b = mosaik["bilder"]
    gueltig = np.all([b[k] != 0 for k in MOSAIK], axis=0)
    i, v, bl, h = (b[k] - np.percentile(b[k][gueltig], 3) for k in ("i", "v", "b", "h"))
    hell = gueltig & (v > np.percentile(v[gueltig], 60))
    i, v, bl = (x / np.median(x[hell]) for x in (i, v, bl))
    sterne = 0.5 * (v + i)
    gas = np.clip(h / np.median(h[hell] / sterne[hell]) - sterne, 0, None)
    gas = gas / np.percentile(gas[hell], 99.7)
    gas[~ndimage.binary_erosion(gueltig, iterations=12)] = 0          # am Rand des Mosaiks fehlt ein Teil der Filter
    return i, v, bl, gas, gueltig


def heritage(mosaik, weich=0.05, weiss=99.9, saettigung=1.25, linie=0.85):
    """Farbbild aus dem Mosaik: rot = F814W, grün = F555W, blau = F435W, darüber rosa das Gas (Hα). Feld (Höhe, Breite, 3), 0 bis 1.

    Dieselben Daten und dieselbe Zuordnung wie im Bild des Hubble-Heritage-Teams (2005). Die Schritte stehen bei
    colour() und layer().
    """
    i, v, bl, gas, gueltig = line_emission(mosaik)
    bild = colour(_glatt((i, v, bl), 0.25, 2.0), gueltig, weich, weiss, saettigung)
    bild = layer(bild, ROSA, linie * glow(ndimage.gaussian_filter(gas, 0.7), 0.02, 0.08))
    bild = _kontrast(bild, 40, 0.35, 0.03)
    bild[~gueltig] = 0
    return bild


# ------------------------------------------------------------------------------------- Farbbilder (Schritt 4)

LEGACY = "https://www.legacysurvey.org/viewer/fits-cutout"
ROSA, ROT, BLAU = (1.0, 0.18, 0.36), (1.0, 0.28, 0.05), (0.15, 0.45, 1.0)       # Farben der Schichten: Hα, Infrarot, UV


def deep(ra, dec, feld, pixel=1500):
    """Tiefes Bild der DESI Legacy Imaging Surveys (Dey et al. 2019) in den Bändern g und r (0,47 und 0,64 µm).

    Gibt {"bilder": {"g": Bild, "r": Bild}, "wcs": WCS, "feld": Kantenlänge in Grad} oder None, wenn die
    Durchmusterung die Position nicht abdeckt (sie meidet die Ebene der Milchstraße) oder der Server nicht antwortet.
    Die FITS-Datei (18 MB bei 1500 Pixeln) liegt danach in data/galaxies/. Das dritte Band z bleibt weg: Um große
    Galaxien hat es Sprünge im abgezogenen Himmel und maskierte Flächen (so bei M 51).
    """
    datei = ORDNER / f"legacy_gr_{ra:.4f}_{dec:+.4f}_{feld * 60:.1f}arcmin_{pixel}px.fits"
    if not datei.exists():
        ORDNER.mkdir(parents=True, exist_ok=True)
        for ebene in ("ls-dr9", "ls-dr10"):                               # Datenlieferungen 9 (Norden und Süden) und 10 (Süden)
            parameter = {"ra": f"{ra:.5f}", "dec": f"{dec:.5f}", "layer": ebene, "pixscale": f"{feld * 3600 / pixel:.4f}",
                         "bands": "gr", "size": str(pixel)}
            try:
                antwort = requests.get(LEGACY, params=parameter, timeout=300)
            except requests.RequestException:
                continue
            if antwort.ok and antwort.content[:6] == b"SIMPLE" and _wuerfel(antwort.content) is not None:
                datei.write_bytes(antwort.content)
                break
    ergebnis = _wuerfel(datei.read_bytes()) if datei.exists() else None
    if ergebnis is None:
        print("Die Legacy Surveys haben für diese Position kein Bild. Das Farbbild entsteht aus den Bildern von SkyView.")
        return None
    wuerfel, kopf = ergebnis
    return {"bilder": dict(zip("gr", wuerfel)), "wcs": WCS(kopf, naxis=2), "feld": feld}


def _wuerfel(inhalt):
    """FITS-Bytes mit zwei Bändern als (Feld (2, Höhe, Breite), Kopf) oder None, wenn mehr als 30 % der Pixel leer sind."""
    try:
        with fits.open(io.BytesIO(inhalt)) as hdul:
            wuerfel, kopf = np.asarray(hdul[0].data, dtype=float), hdul[0].header
    except (OSError, TypeError, ValueError):
        return None
    if wuerfel.ndim != 3 or wuerfel.shape[0] != 2 or np.mean(~np.isfinite(wuerfel) | (wuerfel == 0)) > 0.3:
        return None
    return wuerfel, kopf


def regrid(bild, raster_alt, raster_neu, form, ordnung=1):
    """Rechnet ein Bild von seinem Pixelraster (WCS) auf ein anderes um; außerhalb des Bildes steht 0."""
    y, x = np.mgrid[0:form[0], 0:form[1]]
    ra, dec = raster_neu.wcs_pix2world(x, y, 0)
    x_alt, y_alt = raster_alt.wcs_world2pix(ra, dec, 0)
    return ndimage.map_coordinates(np.nan_to_num(bild), [y_alt, x_alt], order=ordnung, cval=0.0)


def _schulter(bild, knie=0.8):
    """Helle Werte laufen weich gegen 1 statt hart abzuschneiden: Sehr helle Stellen werden weiß."""
    return np.where(bild > knie, knie + (1 - knie) * np.tanh((bild - knie) / (1 - knie)), bild)


def _glatt(kanaele, schwelle, sigma):
    """Glättet nur die schwachen Bildteile (Helligkeit unter der Schwelle): dort überwiegt das Rauschen."""
    summe = sum(kanaele) / 3
    hell = np.maximum(ndimage.gaussian_filter(summe, 3 * sigma), ndimage.gaussian_filter(summe, 0.8))
    w = np.clip(hell / schwelle, 0, 1)
    return [w * k + (1 - w) * ndimage.gaussian_filter(k, sigma) for k in kanaele]


def _kontrast(bild, radius, staerke, schwarz):
    """Hebt den Kontrast gegen die Umgebung im Umkreis radius (unscharfe Maske) und setzt den Schwarzpunkt."""
    grau = bild.mean(axis=2)
    bild = bild + staerke * (grau - ndimage.gaussian_filter(grau, radius))[..., None]
    return np.clip((bild - schwarz) / (1 - schwarz), 0, 1)


def colour(kanaele, gueltig=None, weich=0.03, weiss=99.9, saettigung=1.3):
    """Farbbild aus drei linearen Bildern (rot, grün, blau) nach Lupton et al. (2004), Feld (Höhe, Breite, 3) mit 0 bis 1.

    Die asinh-Kurve wirkt auf die Summe der drei Bilder, ihr Verhältnis und damit die Farbe bleibt erhalten. Danach
    wird die Sättigung angehoben, und sehr helle Stellen laufen weich gegen Weiß.
    """
    summe = sum(kanaele) / 3
    norm = np.percentile(summe if gueltig is None else summe[gueltig], weiss)
    s = np.clip(summe / norm, 1e-9, None)
    faktor = np.arcsinh(s / weich) / np.arcsinh(1 / weich) / s
    bild = np.dstack([np.clip(k / norm, 0, None) * faktor for k in kanaele])
    grau = bild.mean(axis=2, keepdims=True)
    return _schulter(np.clip(grau + saettigung * (bild - grau), 0, None))


def glow(bild, schwelle, weich):
    """Streckt ein auf 1 normiertes Bild einer Schicht mit einer asinh-Kurve; Werte unter der Schwelle fallen weg."""
    return np.clip(np.arcsinh(np.clip(bild - schwelle, 0, None) / weich) / np.arcsinh(1 / weich), 0, 1)


def layer(bild, farbe, licht):
    """Legt eine Schicht (0 bis 1) in einer Farbe über ein Farbbild: 1 − (1 − Bild)·(1 − Schicht). Nichts wird abgeschnitten."""
    return 1 - (1 - bild) * (1 - np.clip(licht, 0, 1)[..., None] * np.asarray(farbe))


def _gr(tief):
    """Die zwei Bänder des tiefen Bildes: Himmel abgezogen, mittlere Farbe der Galaxie neutral, leere Pixel aus dem anderen Band."""
    roh = [tief["bilder"][k] for k in "gr"]
    gut = [np.isfinite(b) & (b != 0) for b in roh]
    baender = [np.nan_to_num(b) - background(b)[0] for b in roh]
    hell = baender[1] > np.percentile(baender[1], 90)
    baender = [b / np.median(b[hell & ok]) for b, ok in zip(baender, gut)]
    return [np.where(ok, b, anderes) for b, ok, anderes in zip(baender, gut, baender[::-1])]


def brightness(tief):
    """Helligkeit des tiefen Bildes (Mittel der zwei Bänder, linear)."""
    return sum(_gr(tief)) / 2


def natural(tief, mosaik=None, weich=0.018, weiss=99.9, saettigung=1.6, linie=0.8):
    """Farbbild aus dem tiefen Bild: rot = r, blau = g, grün = Mischung aus beiden; mit Mosaik darüber rosa das Gas (Hα).

    Ein Band zwischen g und r gibt es in der Durchmusterung nicht; die Mischung gibt Farben nahe am Seheindruck
    (junge Sterne blau, alte gelb). Schwache Bildteile werden geglättet, überbelichtete Kerne werden weiß. Das Gas
    aus dem Hubble-Mosaik wird auf die Auflösung und das Raster dieses Bildes umgerechnet.
    """
    g, r = _gr(tief)
    kanaele = [r, 0.25 * g + 0.75 * r, g]
    summe = sum(kanaele) / 3
    bild = colour(_glatt(kanaele, 15 * background(summe)[1], 2.5), None, weich, weiss, saettigung)
    ueber = np.clip(summe / np.percentile(summe, weiss) - 0.5, 0, 0.5)[..., None] / 0.5        # ab der halben Weißgrenze gegen Weiß
    bild = bild + ueber * (1 - bild)
    if mosaik is not None:
        gas = line_emission(mosaik)[3]
        fein = tief["feld"] * 3600 / g.shape[0] / mosaik["skala"]              # Pixel des Mosaiks je Pixel dieses Bildes
        gas = regrid(ndimage.gaussian_filter(gas, max(fein, 1.0)), mosaik["wcs"], tief["wcs"], g.shape)
        bild = layer(bild, ROSA, linie * glow(gas / max(np.percentile(gas, 99.9), 1e-9), 0.03, 0.12))
    return _kontrast(bild, 40, 0.2, 0.03)


def layers(hell, schichten, weich=0.015, weiss=99.9):
    """Graues Bild aus der Helligkeit (linear), darüber farbige Schichten: schichten = [(Bild auf demselben Raster, Farbe)].

    So bleibt die Schärfe des sichtbaren Bildes, auch wenn die Schichten (Infrarot, UV) gröber aufgelöst sind.
    """
    s = np.clip(hell / np.percentile(hell, weiss), 0, None)
    grau = _schulter(np.arcsinh(s / weich) / np.arcsinh(1 / weich))
    bild = np.dstack([0.80 * grau, 0.80 * grau, 0.78 * grau])
    for schicht, farbe in schichten:
        grund, rauschen = background(schicht)
        licht = (schicht - grund - 2 * rauschen) / (np.percentile(schicht, 99.9) - grund)
        bild = layer(bild, farbe, 0.95 * glow(licht, 0.0, 0.04))
    return _kontrast(bild, 40, 0.2, 0.03)
