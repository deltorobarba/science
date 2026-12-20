"""Notebook galaxies: Abfragen der Datenbanken SIMBAD (CDS Straßburg, Spiegel am CfA Harvard) und NED (NASA/IPAC) und des Katalogdienstes VizieR, mit Cache (Schritte 1, 2 und 8;
SIMBAD und Cache auch für das Notebook nebulae).

SIMBAD liefert die Liste der Galaxien mit Größe, Typ, Rotverschiebung und Entfernungsmessungen. NED liefert zu einer
Galaxie die Zahl der gespeicherten Messungen und alle Flussdichten von Radio bis Röntgen. VizieR liefert den Katalog
SPARC mit Rotationskurven von 175 Scheibengalaxien. Die Antworten liegen danach
als CSV-Dateien in data/galaxies/.
"""
import io
import re
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ORDNER = Path("data") / "galaxies"
SIMBAD = ["https://simbad.cds.unistra.fr/simbad/sim-tap/sync", "https://simbad.cfa.harvard.edu/simbad/sim-tap/sync"]
NED_TAP = "https://ned.ipac.caltech.edu/tap/sync"
C_KMS = 299792.458
MPC = {"Mpc": 1.0, "kpc": 1e-3, "pc": 1e-6}
SPALTEN = "b.oid, b.main_id, b.ra, b.dec, b.otype, b.morph_type, b.rvz_redshift, b.galdim_majaxis, b.galdim_minaxis, b.galdim_angle"


def de(x, stellen=1):
    """Zahl mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",").replace("-", "−")


def _tap(adql):
    """ADQL-Abfrage an SIMBAD. Die Server werden der Reihe nach gefragt; eine HTML-Antwort ist eine Fehlerseite."""
    for runde in range(2):
        for url in SIMBAD:
            try:
                antwort = requests.post(url, data={"request": "doQuery", "lang": "adql", "format": "csv", "query": adql}, timeout=90)
            except requests.RequestException:
                continue
            if antwort.ok and not antwort.text.lstrip().startswith("<"):
                return pd.read_csv(io.StringIO(antwort.text))
        time.sleep(5)
    raise ConnectionError("SIMBAD antwortet nicht (CDS und CfA). Später noch einmal versuchen.")


def _cache(name, laden):
    datei = ORDNER / name
    if datei.exists():
        return pd.read_csv(datei)
    ORDNER.mkdir(parents=True, exist_ok=True)
    frame = laden()
    frame.to_csv(datei, index=False)
    return frame


def _entfernungen(frame):
    """Median der Entfernungsmessungen je Objekt in Mpc und ihre Zahl."""
    frame = frame.assign(mpc=frame["dist"] * frame["unit"].str.strip().map(MPC)).dropna(subset=["mpc"])
    gruppe = frame.groupby("oidref")["mpc"]
    return pd.DataFrame({"entfernung": gruppe.median(), "messungen": gruppe.size(), "d_min": gruppe.min(), "d_max": gruppe.max()})


def _eigenname(namen):
    """Der gebräuchliche Name unter den NAME-Einträgen von SIMBAD.

    Einträge mit Kürzeln (UMi, Scl, dSph) fallen weg; bevorzugt wird ein Name, der auf Galaxy endet, dann der kürzeste.
    """
    eigen = sorted(n[5:] for n in namen if n.startswith("NAME ") and not n.endswith("*"))
    voll = [n for n in eigen if all(len(wort) >= 4 for wort in n.split())] or eigen
    galaxie = [n for n in voll if n.endswith("Galaxy")] or voll
    return min(galaxie, key=len) if galaxie else ""


def _name(main_id, namen):
    """Anzeigename: Messier-Nummer, sonst der Hauptname von SIMBAD (mit einfachen Leerzeichen); dazu der Eigenname."""
    messier = [n for n in namen if re.fullmatch(r"M\s+\d+", n)]
    haupt = main_id[5:] if main_id.startswith("NAME ") else main_id
    return re.sub(r"\s+", " ", (messier or [haupt])[0]), _eigenname(namen)


def _katalogname(namen, main_id):
    """Name aus einem der großen Galaxienkataloge (NGC, IC, UGC, ESO, MCG, PGC): Unter ihm führt auch NED das Objekt.

    Eine Messier-Nummer reicht dafür nicht: M 51 bezeichnet in NED das Paar aus NGC 5194 und NGC 5195.
    """
    for katalog in ("NGC", "IC", "UGC", "ESO", "MCG", "LEDA"):
        for n in namen:
            if re.match(rf"{katalog}[\s+-]*\d", n):
                kurz = re.sub(r"\s+", " ", n)
                return kurz.replace("LEDA ", "PGC ") if katalog == "LEDA" else kurz
    return re.sub(r"\s+", " ", main_id)


def hubble_class(typ):
    """Grobe Klasse aus dem morphologischen Typ von SIMBAD (Hubble-Typ als Text oder als Zahl T von −6 bis 10)."""
    text = "" if not isinstance(typ, str) else typ.strip()
    try:
        t = float(text)
        return "elliptisch" if t <= -3.5 else "linsenförmig" if t <= 0.5 else "Spirale" if t <= 9.4 else "irregulär"
    except ValueError:
        pass
    if not text:
        return "ohne Angabe"
    kurz = text.lstrip("(R')_ ").lstrip("dc")
    if text.startswith(("dSph", "dE")) or kurz.startswith("E"):
        return "elliptisch"
    if kurz.startswith(("S0", "SA0", "SB0", "SAB0", "L")):
        return "linsenförmig"
    if kurz.startswith("S"):
        return "Spirale"
    if kurz.startswith("I") or text.startswith(("dI", "dG")):
        return "irregulär"
    return "ohne Angabe"


def counts():
    """Wie viele Galaxien SIMBAD führt und wie viele davon eine gemessene Größe am Himmel haben."""
    def laden():
        alle = _tap("SELECT COUNT(*) AS n FROM basic WHERE otype = 'G..'")["n"][0]
        gross = _tap("SELECT COUNT(*) AS n FROM basic WHERE otype = 'G..' AND galdim_majaxis IS NOT NULL")["n"][0]
        return pd.DataFrame({"galaxien": [alle], "mit_groesse": [gross]})

    zeile = _cache("simbad_zahlen.csv", laden).iloc[0]
    return int(zeile["galaxien"]), int(zeile["mit_groesse"])


def sample_text(katalog, minimum):
    """Ein Satz zum Umfang von SIMBAD und zur Auswahl."""
    alle, gross = counts()
    return (f"SIMBAD führt {de(alle / 1e6, 1)} Mio. Galaxien, {de(gross / 1e6, 1)} Mio. davon mit gemessener Größe am Himmel. "
            f"Größer als {minimum:g}′ sind {len(katalog)}, davon {int(katalog['entfernung'].notna().sum())} mit gemessener Entfernung.")


def sample(minimum=5.0):
    """Alle Galaxien in SIMBAD mit großer Achse über minimum Bogenminuten: eine Zeile je Galaxie."""
    grenze = f"b.otype = 'G..' AND b.galdim_majaxis > {minimum}"

    def laden():
        basis = _tap(f"SELECT {SPALTEN}, f.B, f.V, f.K FROM basic AS b LEFT JOIN allfluxes AS f ON f.oidref = b.oid WHERE {grenze}")
        namen = _tap(f"SELECT i.oidref, i.id FROM ident AS i JOIN basic AS b ON b.oid = i.oidref WHERE {grenze} AND (i.id LIKE 'M %' OR i.id LIKE 'NAME %')")
        dist = _entfernungen(_tap(f"SELECT m.oidref, m.dist, m.unit FROM mesDistance AS m JOIN basic AS b ON b.oid = m.oidref WHERE {grenze}"))
        je_objekt = namen.groupby("oidref")["id"].apply(list).to_dict()
        paare = [_name(m, je_objekt.get(o, [])) for o, m in zip(basis["oid"], basis["main_id"])]
        basis["name"], basis["eigenname"] = [p[0] for p in paare], [p[1] for p in paare]
        return basis.join(dist, on="oid")

    frame = _cache(f"simbad_galaxien_{minimum:g}.csv", laden)
    frame["eigenname"] = frame["eigenname"].fillna("")
    frame["durchmesser"] = frame["entfernung"] * 1e3 * np.radians(frame["galdim_majaxis"] / 60)      # kpc
    frame["klasse"] = frame["morph_type"].map(hubble_class)
    return frame.sort_values("galdim_majaxis", ascending=False).reset_index(drop=True)


def lookup(name):
    """Eine Galaxie nach Namen (SIMBAD kennt M 51, NGC 5194 und Whirlpool Galaxy als dasselbe Objekt)."""
    schluessel = re.sub(r"[^A-Za-z0-9]+", "_", name).lower()

    def laden():
        basis = _tap(f"SELECT {SPALTEN}, f.B, f.V, f.K FROM basic AS b JOIN ident AS i ON i.oidref = b.oid LEFT JOIN allfluxes AS f ON f.oidref = b.oid WHERE i.id = '{name}'")
        if basis.empty:
            raise ValueError(f"SIMBAD kennt kein Objekt mit dem Namen {name}.")
        oid = int(basis["oid"][0])
        dist = _entfernungen(_tap(f"SELECT m.oidref, m.dist, m.unit FROM mesDistance AS m WHERE m.oidref = {oid}"))
        namen = _tap(f"SELECT id FROM ident WHERE oidref = {oid}")["id"].tolist()
        basis["kurzname"], basis["eigenname"] = _name(basis["main_id"][0], namen)
        basis["katalogname"] = _katalogname(namen, basis["main_id"][0])
        basis["namen"] = len(namen)
        return basis.join(dist, on="oid")

    zeile = _cache(f"simbad_objekt_{schluessel}.csv", laden).iloc[0].copy()
    zeile["name"] = name
    return zeile


def top_frame(katalog, zahl=10):
    """Die größten Galaxien am Himmel: scheinbare Größe, Typ, Entfernung und wahrer Durchmesser."""
    teil = katalog.dropna(subset=["entfernung"]).head(zahl)
    frame = pd.DataFrame({
        "Eigenname": [e[:28] if not str(m).startswith("NAME ") else "" for e, m in zip(teil["eigenname"], teil["main_id"])],
        "Typ": teil["morph_type"].fillna("").astype(str).str.slice(0, 12).to_numpy(),
        "Größe am Himmel": [f"{de(a, 0)}′ × {de(b, 0)}′" for a, b in zip(teil["galdim_majaxis"], teil["galdim_minaxis"])],
        "Entfernung": [_mpc(d) for d in teil["entfernung"]],
        "Durchmesser": [f"{de(k, 0)} kpc" if np.isfinite(k) else "" for k in teil["durchmesser"]],
    }, index=pd.Index(teil["name"], name=f"Galaxie (von {len(katalog)})"))
    return frame


def _mpc(d):
    if not np.isfinite(d):
        return ""
    return f"{de(d * 1e3, 0)} kpc" if d < 1 else f"{de(d, 1)} Mpc"


def facts(objekt, neigung=None):
    """Die wichtigsten Daten einer Galaxie aus SIMBAD, mit den daraus abgeleiteten Größen."""
    d, gross, klein = objekt["entfernung"], objekt["galdim_majaxis"], objekt["galdim_minaxis"]
    if not (np.isfinite(d) and np.isfinite(gross) and np.isfinite(klein)):
        raise ValueError(f"SIMBAD führt für {objekt['name']} keine Entfernung oder keine Größe am Himmel. Bitte eine andere Galaxie wählen.")
    kpc_je_bogenminute = d * 1e3 * np.radians(1 / 60)
    weitere = [n for n in (str(objekt["katalogname"]), str(objekt.get("eigenname", "") or "")) if n and n != "nan"]
    werte = {
        "Namen": ", ".join(dict.fromkeys([str(objekt["kurzname"])] + weitere))[:48],
        "Position (J2000)": f"RA {de(objekt['ra'], 4)}°, Dec {de(objekt['dec'], 4)}°",
        "Typ": f"{objekt['morph_type']} (Objektklasse {objekt['otype']})",
        "Rotverschiebung z": f"{de(objekt['rvz_redshift'], 5)} (c·z = {de(C_KMS * objekt['rvz_redshift'], 0)} km/s)",
        "Entfernung": f"{de(d, 1)} Mpc (Median aus {int(objekt['messungen'])} Messungen, {de(objekt['d_min'], 1)} bis {de(objekt['d_max'], 1)})",
        "Größe am Himmel": f"{de(gross, 1)}′ × {de(klein, 1)}′",
        "Maßstab": f"1′ = {de(kpc_je_bogenminute, 2)} kpc",
        "Durchmesser": f"{de(gross * kpc_je_bogenminute, 0)} kpc = {de(gross * kpc_je_bogenminute * 3.2616, 0)} Tausend Lichtjahre",
        "Neigung aus dem Achsenverhältnis": f"{de(np.degrees(np.arccos(min(1, klein / gross))), 0)}° (0° = von oben)",
    }
    if neigung is not None:
        werte["Neigung aus der Rotation (Literatur)"] = f"{de(neigung, 0)}°"
    for band, sonne in (("B", 5.44), ("V", 4.81), ("K", 3.27)):
        if np.isfinite(objekt[band]):
            absolut = objekt[band] - 5 * np.log10(d * 1e6 / 10)
            werte[f"Helligkeit {band}"] = f"{de(objekt[band], 2)} mag, absolut {de(absolut, 1)} mag = {de(10 ** (-0.4 * (absolut - sonne)) / 1e9, 0)} Mrd. Sonnen"
    return pd.Series(werte, name=str(objekt["name"]))


# ----- NED: was ist zu einer Galaxie gespeichert -----

ZAEHLER = {"n_crosref": "Namen in Katalogen", "n_gphot": "Flussdichten", "n_posd": "Positionen", "n_images": "Bilder",
           "n_zdf": "Rotverschiebungen", "n_class": "Klassifikationen", "n_spectra": "Spektren", "n_dist": "Entfernungen",
           "n_notes": "Notizen", "n_ddf": "Durchmesser"}


def ned_counts(objekt, radius=0.01):
    """Wie viele Messungen NED zu der Galaxie führt (Objektverzeichnis über TAP; das Objekt mit den meisten Flussdichten)."""
    schluessel = re.sub(r"[^A-Za-z0-9]+", "_", str(objekt["name"])).lower()

    def laden():
        adql = (f"SELECT prefname, ra, dec, z, {', '.join(ZAEHLER)} FROM NEDTAP.objdir WHERE CONTAINS(POINT('J2000', ra, dec), "
                f"CIRCLE('J2000', {objekt['ra']:.5f}, {objekt['dec']:.5f}, {radius})) = 1 AND n_gphot > 20")
        antwort = _hole(NED_TAP, {"request": "doQuery", "lang": "ADQL", "format": "csv", "query": adql})
        return pd.read_csv(io.StringIO(antwort.text)).sort_values("n_gphot", ascending=False).head(1)

    zeile = _cache(f"ned_zaehler_{schluessel}.csv", laden).iloc[0]
    return pd.Series({text: int(zeile[spalte]) for spalte, text in ZAEHLER.items()}, name="Einträge in NED").sort_values(ascending=False)


def ned_text(objekt):
    """Ein Satz: was NED zu der Galaxie gespeichert hat."""
    try:
        zahlen = ned_counts(objekt)
    except (ConnectionError, IndexError, KeyError):
        return "NED antwortet gerade nicht: Die Zahl der gespeicherten Messungen fehlt in diesem Lauf."
    teile = [f"{zahl:,} {text}".replace(",", " ") for text, zahl in zahlen.items() if text in ("Namen in Katalogen", "Flussdichten", "Bilder", "Spektren", "Rotverschiebungen", "Entfernungen")]
    return f"NED führt zu {objekt['katalogname']}: " + ", ".join(teile) + "."


def _hole(url, parameter, pausen=(10, 20, 30)):
    """Anfrage an NED. Bei HTTP 503 warten und wiederholen, mit den Pausen in Sekunden."""
    for pause in (*pausen, None):
        try:
            antwort = requests.get(url, params=parameter, timeout=120)
            if antwort.ok:
                return antwort
        except requests.RequestException:
            pass
        if pause is not None:
            time.sleep(pause)
    raise ConnectionError(f"NED antwortet nicht ({url}). Später noch einmal versuchen.")


def ned_photometry(objekt):
    """Alle Flussdichten, die NED zu der Galaxie gesammelt hat: Frequenz in Hz, Flussdichte in Jy, Messart.

    Spektrallinien bleiben weg. Antwortet NED nicht, ist die Tabelle leer. Der Dienst nimmt von einer Adresse nur
    etwa eine solche Anfrage je Minute an und antwortet sonst mit HTTP 503 (Stand Dezember 2026): Deshalb steht dieser
    Aufruf im Notebook vor den anderen Anfragen an NED, und die Wiederholungen warten lange.
    """
    name = str(objekt["katalogname"])
    schluessel = re.sub(r"[^A-Za-z0-9]+", "_", name).lower()

    def laden():
        from astropy.io.votable import parse_single_table
        antwort = _hole("https://ned.ipac.caltech.edu/cgi-bin/datasearch", {"search_type": "Photometry", "objname": name, "of": "xml_main"}, pausen=(45, 60, 60))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tabelle = parse_single_table(io.BytesIO(antwort.content)).to_table(use_names_over_ids=True).to_pandas()
        frame = pd.DataFrame({"band": tabelle["Observed Passband"], "frequenz": tabelle["Frequency"], "jansky": tabelle["Flux Density"],
                              "einheit": tabelle["NED Units"], "modus": tabelle["Frequency Mode"],
                              "art": tabelle["Spatial Mode"], "quelle": tabelle["Refcode"]})
        for spalte in ("band", "einheit", "modus", "art", "quelle"):
            frame[spalte] = frame[spalte].map(lambda x: x.decode() if isinstance(x, bytes) else str(x)).str.strip()
        return frame.dropna(subset=["frequenz", "jansky"])

    try:
        frame = _cache(f"ned_flussdichten_{schluessel}.csv", laden)
    except (ConnectionError, ValueError, KeyError, IndexError):
        print(f"NED liefert gerade keine Flussdichten zu {name}. Das Spektrum fehlt in diesem Lauf.")
        return pd.DataFrame(columns=["band", "frequenz", "jansky", "einheit", "modus", "art", "quelle", "mikrometer", "gesamt"])
    breit = frame["modus"].fillna("").str.contains("Broad-band") & (frame["einheit"] == "Jy")   # ohne Spektrallinien
    frame = frame[breit & (frame["jansky"] > 0) & (frame["frequenz"] > 0)].copy()
    frame["mikrometer"] = C_KMS * 1e9 / frame["frequenz"]
    frame["gesamt"] = frame["art"].fillna("").str.contains("total|integrated", case=False)
    return frame.reset_index(drop=True)


def sed_facts(punkte):
    """Kennzahlen des Spektrums: Zahl der Punkte, Spanne und die beiden Maxima von ν·F_ν (Sterne und Staub)."""
    if len(punkte) < 30:
        return None
    teil = punkte[punkte["gesamt"]] if punkte["gesamt"].sum() > 20 else punkte
    nufnu = teil["frequenz"] * teil["jansky"]

    def maximum(unten, oben):
        fenster = teil[(teil["mikrometer"] > unten) & (teil["mikrometer"] < oben)]
        kanten = np.geomspace(unten, oben, 9)
        mitte, hoehe = [], []
        for a, b in zip(kanten[:-1], kanten[1:]):
            wahl = fenster[(fenster["mikrometer"] >= a) & (fenster["mikrometer"] < b)]
            if len(wahl) >= 2:
                mitte.append(np.sqrt(a * b)); hoehe.append(np.median(wahl["frequenz"] * wahl["jansky"]))
        k = int(np.argmax(hoehe))
        return mitte[k], hoehe[k]

    sterne, staub = maximum(0.3, 5.0), maximum(20.0, 600.0)
    return {"punkte": len(punkte), "gesamt": int(punkte["gesamt"].sum()), "baender": punkte["band"].nunique(),
            "kurz": punkte["mikrometer"].min(), "lang": punkte["mikrometer"].max(),
            "sterne_um": sterne[0], "staub_um": staub[0], "staub_zu_sterne": staub[1] / sterne[1]}


# ------------------------------------------------------------------------------- Rotationskurven (Schritt 8)

VIZIER = ["https://vizier.cds.unistra.fr/viz-bin/asu-tsv", "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv"]
SPARC = "J/AJ/152/157"            # Lelli, McGaugh & Schombert (2016): Rotationskurven und 3,6-µm-Photometrie


def _vizier(tabelle, spalten):
    """Eine Tabelle des Katalogdienstes VizieR als DataFrame. Die Server werden der Reihe nach gefragt."""
    parameter = {"-source": tabelle, "-out.max": "unlimited", "-out": ",".join(spalten)}
    for url in VIZIER:
        try:
            antwort = requests.get(url, params=parameter, timeout=90)
        except requests.RequestException:
            continue
        zeilen = [z for z in antwort.text.splitlines() if z.strip() and not z.startswith("#")]
        if antwort.ok and len(zeilen) > 3 and "\t" in zeilen[0]:          # Kopf, Einheiten, Trennlinie, dann die Daten
            frame = pd.read_csv(io.StringIO("\n".join([zeilen[0]] + zeilen[3:])), sep="\t")
            frame.columns = [s.strip() for s in frame.columns]
            return frame.apply(lambda s: s.str.strip() if s.dtype == object else s)
    raise ConnectionError("VizieR antwortet nicht (CDS und CfA). Später noch einmal versuchen.")


def _kurzform(name):
    """Name ohne Leerzeichen und ohne führende Nullen der Nummer: NGC 891 und NGC0891 werden beide zu NGC891."""
    return re.sub(r"(?<=[A-Z])0+(?=\d)", "", re.sub(r"\s+", "", str(name)).upper())


def sparc():
    """Katalog SPARC aus VizieR: (Galaxien, Messpunkte der Rotationskurven).

    Galaxien: Entfernung (Mpc), Neigung (Grad), Leuchtkraft bei 3,6 µm (10⁹ L☉), Skalenlänge der Scheibe (kpc),
    Masse des atomaren Wasserstoffs (10⁹ M☉), Geschwindigkeit im flachen Teil (km/s), Güte der Kurve (1 bis 3).
    Messpunkte: Radius (kpc), gemessene Geschwindigkeit mit Fehler und die Kreisgeschwindigkeiten, die das Gas, die
    Sternscheibe und der Bulge allein erzeugen würden (Sterne für ein Masse-Leuchtkraft-Verhältnis von 1), in km/s.
    """
    galaxien = _cache("sparc_galaxien.csv", lambda: _vizier(SPARC + "/table1", ["Name", "Dist", "i", "L3.6", "Rdisk", "MHI", "Vflat", "Qual"]))
    punkte = _cache("sparc_kurven.csv", lambda: _vizier(SPARC + "/table2", ["Name", "Rad", "Vobs", "e_Vobs", "Vgas", "Vdisk", "Vbulge"]))
    return galaxien, punkte


def sparc_text(galaxien, punkte):
    """Ein Satz: Umfang von SPARC."""
    zahl = f"{len(punkte):,}".replace(",", " ")
    return (f"SPARC enthält {len(galaxien)} Scheibengalaxien mit {zahl} Messpunkten, {int((galaxien['Qual'] == 1).sum())} Kurven mit der besten Güte. "
            f"Entfernungen {de(galaxien['Dist'].min(), 0)} bis {de(galaxien['Dist'].max(), 0)} Mpc, "
            f"Geschwindigkeiten im flachen Teil {de(galaxien.loc[galaxien['Vflat'] > 0, 'Vflat'].min(), 0)} bis {de(galaxien['Vflat'].max(), 0)} km/s.")


def rotation_curve(name, galaxien, punkte):
    """Katalogzeile und Messpunkte einer Galaxie aus SPARC (Name wie in SIMBAD, z. B. NGC 3198)."""
    treffer = galaxien[galaxien["Name"].map(_kurzform) == _kurzform(name)]
    if treffer.empty:
        raise ValueError(f"SPARC enthält keine Rotationskurve von {name}. Enthalten sind z. B. {', '.join(galaxien.loc[galaxien['Qual'] == 1, 'Name'].head(8))}.")
    zeile = treffer.iloc[0]
    return zeile, punkte[punkte["Name"] == zeile["Name"]].sort_values("Rad").reset_index(drop=True)
