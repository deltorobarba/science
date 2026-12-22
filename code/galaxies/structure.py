"""Notebook galaxies: Struktur einer Galaxie aus ihren Bildern: Dicke, Staubband und Verbiegung einer Scheibe in Seitenansicht (Schritt 5).

Alle Bilder kommen von SkyView mit Norden oben und Osten links. Der Positionswinkel der großen Achse zählt von
Norden über Osten, die Neigung ist der Winkel zwischen Scheibenebene und Himmelsebene (0° = Aufsicht, 90° = Kante).
"""
import numpy as np
from scipy import ndimage


def pixel_scale(wcs):
    """Bogensekunden je Pixel."""
    return abs(wcs.wcs.cdelt[1]) * 3600


def position(wcs, ra, dec):
    """Pixelkoordinaten (x, y) einer Himmelsposition."""
    x, y = wcs.all_world2pix(ra, dec, 0)
    return float(x), float(y)


def _bildpunkt(a, b, mitte, neigung, winkel):
    """Umkehrung von plane: Punkt (a, b) der Scheibenebene als Bildkoordinaten (y, x)."""
    pa, quer = np.radians(winkel), b * np.cos(np.radians(neigung))
    return mitte[1] + a * np.cos(pa) - quer * np.sin(pa), mitte[0] - a * np.sin(pa) - quer * np.cos(pa)


# ----------------------------------------------------------------------------------------- Schritt 5: Seitenansicht
def align(bild, mitte, winkel, halbe_laenge, halbe_hoehe):
    """Ausschnitt mit der großen Achse waagerecht: Achse 1 läuft entlang der Scheibe (x), Achse 0 senkrecht dazu (z)."""
    x = np.arange(-halbe_laenge, halbe_laenge + 1, dtype=float)
    z = np.arange(-halbe_hoehe, halbe_hoehe + 1, dtype=float)
    zz, xx = np.meshgrid(z, x, indexing="ij")
    y_bild, x_bild = _bildpunkt(xx, zz, mitte, 0.0, winkel)
    schnitt = ndimage.map_coordinates(np.nan_to_num(bild, nan=np.nanmedian(bild)), [y_bild, x_bild], order=1, mode="nearest")
    return x, z, schnitt


def clean(schnitt, laenge=15):
    """Vordergrundsterne entfernen: Median entlang der Scheibe über laenge Pixel, Himmel (Median der Ränder) abziehen."""
    glatt = ndimage.median_filter(schnitt, size=(1, laenge), mode="nearest")
    rand = max(3, schnitt.shape[0] // 10)
    return glatt - np.median(np.concatenate([glatt[:rand].ravel(), glatt[-rand:].ravel()]))


def midline(x, z, schnitt, block=10, fenster=None, schwelle=0.25):
    """Mittellinie der Scheibe: je Block von Spalten der helligkeitsgewichtete Schwerpunkt in z.

    Nur Pixel über schwelle × Maximum des Blocks zählen. Gibt x, Schwerpunkt, Halbwertsbreite und Spitzenhelligkeit.
    """
    fenster = fenster or 0.6 * z.max()
    xs, mitte, breite, spitze = [], [], [], []
    for start in range(0, len(x) - block + 1, block):
        prof = np.median(schnitt[:, start:start + block], axis=1)
        innen = np.abs(z) <= fenster
        hoch = prof[innen].max()
        wahl = innen & (prof > schwelle * hoch)
        if hoch <= 0 or wahl.sum() < 3:
            continue
        gewicht = prof[wahl]
        xs.append(x[start:start + block].mean())
        mitte.append((gewicht * z[wahl]).sum() / gewicht.sum())
        breite.append((prof[innen] > 0.5 * hoch).sum() * (z[1] - z[0]))
        spitze.append(hoch)
    return np.array(xs), np.array(mitte), np.array(breite), np.array(spitze)


def warp(xs, mitte, breite, spitze, radius, innen=0.5, rauschen=0.0):
    """Verbiegung der Scheibe: Abweichung der Mittellinie von der Ebene der inneren Scheibe.

    Die Ebene ist die Gerade durch die Mittellinie für |x| < innen × radius. Gültig sind die Punkte, die von der
    Mitte aus ohne Lücke erreichbar sind: Helligkeit über 5 × Rauschen und kein Sprung über die halbe Scheibendicke
    (dort liegt meist ein Vordergrundstern). Je Seite: Abweichung am Ende, Beginn der Verbiegung und ihr Winkel.
    """
    kern = np.abs(xs) < innen * radius
    steigung, achse = np.polyfit(xs[kern], mitte[kern], 1)
    ab = mitte - (steigung * xs + achse)
    streuung = float(ab[kern].std())
    sprung = 0.5 * np.median(breite[kern])
    start = int(np.argmin(np.abs(xs)))
    gut = np.zeros(len(xs), dtype=bool)
    gut[start] = True
    for richtung in (1, -1):
        i = start
        while 0 <= i + richtung < len(xs):
            j = i + richtung
            if spitze[j] < 5 * rauschen or abs(mitte[j] - mitte[i]) > sprung:
                break
            gut[j], i = True, j
    enden = {}
    for seite, wahl in (("links", gut & (xs < 0)), ("rechts", gut & (xs > 0))):
        index = np.where(wahl)[0]
        aussen = index[np.abs(xs[index]) >= 0.9 * np.abs(xs[index]).max()]
        wert, x_ende = float(ab[aussen].mean()), float(xs[aussen].mean())
        reihe = index[np.argsort(-np.abs(xs[index]))]                       # von außen nach innen
        beginn = x_ende
        for k in reihe:
            if abs(ab[k]) < 3 * streuung or np.sign(ab[k]) != np.sign(wert):
                break
            beginn = float(xs[k])
        winkel = float(np.degrees(np.arctan2(abs(wert), abs(x_ende - beginn)))) if abs(x_ende - beginn) > 0 else 0.0
        enden[seite] = {"x": x_ende, "wert": wert, "beginn": beginn, "winkel": winkel}
    return {"abweichung": ab, "gut": gut, "drehung": float(np.degrees(np.arctan(steigung))), "streuung": streuung, **enden}


def vertical(x, z, schnitt, bereich):
    """Senkrechter Schnitt durch die Scheibe: Median über die Spalten mit bereich[0] <= x <= bereich[1], auf 1 normiert."""
    wahl = (x >= bereich[0]) & (x <= bereich[1])
    prof = np.median(schnitt[:, wahl], axis=1)
    return prof / prof.max()


def scene(objekt, bilder, name):
    """Geometrie eines Bildes: Mittelpunkt in Pixeln, Bogensekunden und kpc je Pixel, halbe große Achse in Pixeln."""
    wcs = bilder[name][1]
    skala = pixel_scale(wcs)
    return {"mitte": position(wcs, objekt["ra"], objekt["dec"]), "skala": skala,
            "kpc": objekt["entfernung"] * 1e3 * np.radians(skala / 3600), "radius": objekt["galdim_majaxis"] * 30 / skala}


def edge_on(objekt, bilder, sichtbar, blau, infrarot, block=8):
    """Seitenansicht einer Scheibengalaxie: Mittellinie und Verbiegung je Band, senkrechte Schnitte, Dicke.

    Die Scheibe wird mit dem Positionswinkel aus SIMBAD waagerecht gedreht. Einen Fehler dieses Winkels fängt die
    Gerade durch die innere Scheibe ab (Eintrag drehung).
    """
    if not np.isfinite(objekt["galdim_angle"] + objekt["galdim_majaxis"] + objekt["entfernung"]):
        raise ValueError(f"SIMBAD führt für {objekt['name']} keinen Positionswinkel, keine Größe oder keine Entfernung.")
    s = scene(objekt, bilder, sichtbar)
    radius = s["radius"]
    ergebnis = {"name": str(objekt["name"]), "kpc": s["kpc"], "radius": radius, "linien": {}, "schnitte": {}, "aussen": {}}
    for band in (sichtbar, blau, infrarot):
        x, z, roh = align(bilder[band][0], s["mitte"], objekt["galdim_angle"], int(1.25 * radius), int(0.35 * radius))
        sauber = clean(roh, 25 if band == infrarot else 15)
        rand = sauber[: len(z) // 10]
        rauschen = 1.4826 * np.median(np.abs(rand - np.median(rand)))
        xs, mitte, breite, spitze = midline(x, z, sauber, block=block)
        ergebnis["linien"][band] = (xs, mitte, warp(xs, mitte, breite, spitze, radius, rauschen=rauschen))
        ergebnis["schnitte"][band] = vertical(x, z, sauber, (-0.08 * radius, 0.08 * radius))
        ergebnis["aussen"][band] = vertical(x, z, sauber, (0.3 * radius, 0.5 * radius))
        if band == sichtbar:
            ergebnis.update(x=x, z=z, bild=roh, dicke=float(np.median(breite[(np.abs(xs) > 0.3 * radius) & (np.abs(xs) < 0.5 * radius)])))
    return ergebnis
