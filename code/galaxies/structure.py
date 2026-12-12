"""Notebook galaxies: Struktur einer Galaxie aus ihren Bildern: Helligkeitsprofil, Spiralarme, Seitenansicht (Schritte 5 bis 7); Masse aus der Rotationskurve (Schritt 8).

Alle Bilder kommen von SkyView mit Norden oben und Osten links. Der Positionswinkel der großen Achse zählt von
Norden über Osten, die Neigung ist der Winkel zwischen Scheibenebene und Himmelsebene (0° = Aufsicht, 90° = Kante).
"""
import numpy as np
from scipy import ndimage

import images


def pixel_scale(wcs):
    """Bogensekunden je Pixel."""
    return abs(wcs.wcs.cdelt[1]) * 3600


def position(wcs, ra, dec):
    """Pixelkoordinaten (x, y) einer Himmelsposition."""
    x, y = wcs.all_world2pix(ra, dec, 0)
    return float(x), float(y)


def plane(form, mitte, neigung, winkel):
    """Je Pixel die Koordinaten in der Scheibenebene: Radius in Pixeln und Azimut ab der großen Achse.

    Eine geneigte Kreisscheibe erscheint als Ellipse mit Achsenverhältnis cos(Neigung). Der Abstand quer zur großen
    Achse wird deshalb durch cos(Neigung) geteilt.
    """
    y, x = np.indices(form, dtype=float)
    dx, dy = x - mitte[0], y - mitte[1]
    pa = np.radians(winkel)
    a = -dx * np.sin(pa) + dy * np.cos(pa)
    b = (-dx * np.cos(pa) - dy * np.sin(pa)) / np.cos(np.radians(neigung))
    return np.hypot(a, b), np.arctan2(b, a)


def _bildpunkt(a, b, mitte, neigung, winkel):
    """Umkehrung von plane: Punkt (a, b) der Scheibenebene als Bildkoordinaten (y, x)."""
    pa, quer = np.radians(winkel), b * np.cos(np.radians(neigung))
    return mitte[1] + a * np.cos(pa) - quer * np.sin(pa), mitte[0] - a * np.sin(pa) - quer * np.cos(pa)


def circle_mask(form, mitte, radius):
    """Wahr für alle Pixel im Kreis um mitte (z. B. eine Begleitgalaxie)."""
    y, x = np.indices(form, dtype=float)
    return np.hypot(x - mitte[0], y - mitte[1]) < radius


# ---------------------------------------------------------------------------------------------- Schritt 5: Profil

def profile(bild, radius, schritt, himmel, maske=None):
    """Median der Helligkeit in Ringen der Breite schritt (Pixel), Himmel abgezogen.

    himmel = (innen, außen): Ring, aus dem der Hintergrund kommt. Gibt Radius, Helligkeit und Fehler des Medians.
    """
    gut = np.isfinite(bild) if maske is None else np.isfinite(bild) & ~maske
    ring = gut & (radius >= himmel[0]) & (radius < himmel[1])
    grund = np.median(bild[ring])
    rauschen = 1.4826 * np.median(np.abs(bild[ring] - grund))
    kanten = np.arange(0, himmel[0], schritt)
    r, wert, fehler = [], [], []
    for innen, aussen in zip(kanten[:-1], kanten[1:]):
        pixel = bild[gut & (radius >= innen) & (radius < aussen)]
        if pixel.size < 8:
            continue
        r.append(0.5 * (innen + aussen))
        wert.append(np.median(pixel) - grund)
        fehler.append(1.253 * max(1.4826 * np.median(np.abs(pixel - np.median(pixel))), rauschen) / np.sqrt(pixel.size))
    return np.array(r), np.array(wert), np.array(fehler)


def exponential_fit(r, wert, fehler, bereich):
    """Exponentialscheibe I(r) = I0·exp(−r/h) im Bereich (r1, r2): gibt h und I0 (Gerade in ln I)."""
    wahl = (r >= bereich[0]) & (r <= bereich[1]) & (wert > 3 * fehler)
    if wahl.sum() < 4:                                       # zu wenig Signal im Bereich: kein Fit
        return np.nan, np.nan
    steigung, achse = np.polyfit(r[wahl], np.log(wert[wahl]), 1)
    return -1.0 / steigung, np.exp(achse)


def profiles(bilder, namen, mitte, neigung, winkel, radius_pixel, maske=None, schritt=4, bereich=(0.25, 0.9)):
    """Profile mehrerer Bänder auf demselben Ringsystem. radius_pixel: halbe große Achse aus dem Katalog.

    Gibt je Band r, Helligkeit, Fehler, Skalenlänge h (Pixel) und I0. Der Fit läuft über bereich × radius_pixel.
    """
    ergebnis = {}
    for name in namen:
        bild = bilder[name][0]
        r_karte, _ = plane(bild.shape, mitte, neigung, winkel)
        grenze = 0.47 * min(bild.shape)
        r, wert, fehler = profile(bild, r_karte, schritt, (0.86 * grenze, grenze), maske)
        h, i0 = exponential_fit(r, wert, fehler, (bereich[0] * radius_pixel, bereich[1] * radius_pixel))
        ergebnis[name] = {"r": r, "wert": wert, "fehler": fehler, "h": h, "i0": i0}
    return ergebnis


def colour(profil_a, profil_b):
    """Farbe a − b in Magnituden je Ring: −2,5·log10(I_a / I_b). Nur Ringe, in denen beide Bänder sicher über dem Rauschen liegen."""
    gut = (profil_a["wert"] > 3 * profil_a["fehler"]) & (profil_b["wert"] > 3 * profil_b["fehler"])
    return profil_a["r"][gut], -2.5 * np.log10(profil_a["wert"][gut] / profil_b["wert"][gut])


# ------------------------------------------------------------------------------------------- Schritt 6: Spiralarme

def polar_map(bild, mitte, neigung, winkel, r_innen, r_aussen, n_r=160, n_t=360):
    """Bild in der Scheibenebene auf dem Gitter (ln r, θ). Eine logarithmische Spirale ist dort eine Gerade."""
    u = np.linspace(np.log(r_innen), np.log(r_aussen), n_r)
    theta = np.linspace(0, 2 * np.pi, n_t, endpoint=False)
    uu, tt = np.meshgrid(u, theta, indexing="ij")
    y, x = _bildpunkt(np.exp(uu) * np.cos(tt), np.exp(uu) * np.sin(tt), mitte, neigung, winkel)
    karte = ndimage.map_coordinates(np.nan_to_num(bild, nan=np.nanmedian(bild)), [y, x], order=1, mode="nearest")
    return u, theta, karte


def contrast(karte, glatt=1.5):
    """Abweichung vom Mittel über den Azimut, je Radius: Arme positiv, Zwischenarm negativ."""
    mittel = karte.mean(axis=1, keepdims=True)
    return ndimage.gaussian_filter(karte / mittel - 1.0, glatt, mode=("nearest", "wrap"))


def spiral_modes(u, theta, kontrast, m_liste=(1, 2, 3, 4), p_max=14.0, n_p=561):
    """Zerlegung in logarithmische Spiralen: A(m, p) = Mittel von K(u, θ)·exp(−i(mθ + pu)).

    Eine Spirale mit m Armen und Steigungswinkel φ hat ihr Maximum bei p = −m / tan φ.
    """
    p = np.linspace(-p_max, p_max, n_p)
    radial = np.exp(-1j * np.outer(p, u))                                  # (p, u)
    amplituden = {}
    for m in m_liste:
        azimut = kontrast @ np.exp(-1j * m * theta) / len(theta)           # (u,)
        amplituden[m] = radial @ azimut / len(u)
    return p, amplituden


def pitch(p, amplitude, m, steilster=45.0):
    """Steigungswinkel in Grad aus dem Maximum von |A(m, p)|, dazu p, Phase und Höhe am Maximum.

    Gesucht wird nur bei |p| >= m / tan(steilster): Flachere Wellenzahlen beschreiben keine Arme, sondern eine ovale
    Verzerrung der ganzen Scheibe. Das Vorzeichen des Winkels gibt den Drehsinn der Arme im Bild an.
    """
    staerke = np.where(np.abs(p) >= m / np.tan(np.radians(steilster)), np.abs(amplitude), 0.0)
    k = int(np.argmax(staerke))
    return float(np.degrees(np.arctan(-m / p[k]))), float(p[k]), float(np.angle(amplitude[k])), float(staerke[k])


def spiral_line(u, p_spitze, phase, m, arm=0):
    """Azimut θ(u) des Armkamms der gefundenen Spirale: mθ + pu + Phase = 2π·arm."""
    return (2 * np.pi * arm - phase - p_spitze * u) / m


def spiral_points(u, theta_linie, mitte, neigung, winkel):
    """Armkamm zurück in Bildkoordinaten (x, y)."""
    y, x = _bildpunkt(np.exp(u) * np.cos(theta_linie), np.exp(u) * np.sin(theta_linie), mitte, neigung, winkel)
    return x, y


# ----------------------------------------------------------------------------------------- Schritt 7: Seitenansicht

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


def scale_height(z, prof, innen, aussen):
    """Skalenhöhe aus dem exponentiellen Abfall I(z) ∝ exp(−|z|/h_z) zwischen innen und außen (beide Seiten)."""
    wahl = (np.abs(z) >= innen) & (np.abs(z) <= aussen) & (prof > 0)
    steigung, _ = np.polyfit(np.abs(z[wahl]), np.log(prof[wahl]), 1)
    return -1.0 / steigung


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


def measure_profiles(objekt, bilder, baender, neigung, winkel, begleiter=None, anteil=0.3):
    """Profile der Bänder mit gemeinsamer Geometrie. begleiter: Katalogzeile einer Nachbargalaxie, die ausgeblendet wird.

    Ausgeblendet wird ein Kreis mit anteil × große Achse des Begleiters. Gibt Szene, Maske und Profile je Band.
    """
    namen = images.available(bilder, baender)
    s = scene(objekt, bilder, namen[0])
    maske = None
    if begleiter is not None:
        bild, wcs = bilder[namen[0]]
        maske = circle_mask(bild.shape, position(wcs, begleiter["ra"], begleiter["dec"]), anteil * begleiter["galdim_majaxis"] * 60 / s["skala"])
    return {"szene": s, "maske": maske, "neigung": neigung, "winkel": winkel,
            "profile": profiles(bilder, namen, s["mitte"], neigung, winkel, s["radius"], maske)}


# ------------------------------------------------------------------------------- Rotationskurven (Schritt 8)

G = 4.30091e-6                    # Gravitationskonstante in kpc · (km/s)² / M☉


def baryons(punkte, verhaeltnis=(0.5, 0.7)):
    """Kreisgeschwindigkeit, die Gas und Sterne zusammen erzeugen: v² = v_Gas·|v_Gas| + Υ_Scheibe·v_Scheibe² + Υ_Bulge·v_Bulge².

    verhaeltnis: Masse-Leuchtkraft-Verhältnis Υ von Scheibe und Bulge bei 3,6 µm in M☉/L☉ (Lelli et al. 2016: 0,5 und 0,7).
    Gibt (v_Sterne, v_sichtbar) in km/s. Das Gas kann innen negativ beitragen (Loch in der Mitte), daher v·|v|.
    """
    sterne = verhaeltnis[0] * punkte["Vdisk"] ** 2 + verhaeltnis[1] * punkte["Vbulge"] ** 2
    summe = punkte["Vgas"] * punkte["Vgas"].abs() + sterne
    return np.sqrt(sterne).to_numpy(), np.sqrt(summe.clip(lower=0)).to_numpy()


def rotation_model(zeile, punkte, verhaeltnis=(0.5, 0.7)):
    """Rotationskurve einer Galaxie: Beitrag der sichtbaren Materie, Masse innerhalb des Radius, Anteil der Dunklen Materie.

    Masse innerhalb r aus der Kreisbahn: M(<r) = v² r / G (genau für eine kugelsymmetrische Verteilung, bei einer
    Scheibe stimmt sie auf etwa 10 bis 20 %). Der dunkle Anteil am Radius r ist 1 − v_sichtbar² / v².
    """
    r, v = punkte["Rad"].to_numpy(), punkte["Vobs"].to_numpy()
    sterne, sichtbar = baryons(punkte, verhaeltnis)
    flach = float(zeile["Vflat"]) if zeile["Vflat"] > 0 else float(np.median(v[-3:]))
    spitze = int(np.argmax(sichtbar))
    return {"name": str(zeile["Name"]), "entfernung": float(zeile["Dist"]), "neigung": float(zeile["i"]), "skalenlaenge": float(zeile["Rdisk"]),
            "r": r, "v": v, "fehler": punkte["e_Vobs"].to_numpy(), "gas": punkte["Vgas"].to_numpy(), "sterne": sterne, "sichtbar": sichtbar,
            "flach": flach, "masse": v ** 2 * r / G, "masse_sichtbar": sichtbar ** 2 * r / G, "dunkel": 1 - sichtbar ** 2 / v ** 2,
            "r_spitze": float(r[spitze]), "v_spitze": float(sichtbar[spitze]),
            "kepler": sichtbar[-1] * np.sqrt(r[-1] / r)}


def rotation_sample(galaxien, punkte, verhaeltnis=(0.5, 0.7), guete=1):
    """Alle Kurven der Güte guete: je Galaxie Radius/Skalenlänge, v/v_flach und der dunkle Anteil am letzten Messpunkt."""
    kurven = {}
    for _, zeile in galaxien[(galaxien["Qual"] <= guete) & (galaxien["Vflat"] > 0) & (galaxien["Rdisk"] > 0)].iterrows():
        teil = punkte[punkte["Name"] == zeile["Name"]].sort_values("Rad")
        _, sichtbar = baryons(teil, verhaeltnis)
        v = teil["Vobs"].to_numpy()
        kurven[zeile["Name"]] = {"x": teil["Rad"].to_numpy() / zeile["Rdisk"], "y": v / zeile["Vflat"], "flach": float(zeile["Vflat"]),
                                 "dunkel": float(1 - sichtbar[-1] ** 2 / v[-1] ** 2), "ende": float(v[-1] / v.max())}
    return kurven


def rotation_field(modell, faktor=1.25):
    """Kantenlänge eines Bildes in Grad, das die ganze Rotationskurve zeigt: faktor × Durchmesser des letzten Messpunkts."""
    return round(float(faktor * 2 * np.degrees(modell["r"][-1] / (modell["entfernung"] * 1e3))), 2)
