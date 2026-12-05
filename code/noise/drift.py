"""Notebook noise: ein Gerät, das sich während der Messung ändert.

Der kohärente Winkel des Ersatz-Geräts wandert langsam um seinen Mittelwert (ein Zufallsprozess mit Gedächtnis).
Eine Sitzung besteht aus Blöcken; in jedem Block wird ein Schaltkreis mit einigen Schüssen gemessen. Zwei Fragen:
Erkennt man die Drift an der Streuung der Blöcke, und wie misst man das Verhältnis zweier Schaltkreise (OTOC durch
Echo), ohne dass die Drift es verfälscht? Schritt 8 des Notebooks.
"""
import numpy as np
import pandas as pd

import device


def response(n, depth, noise, butterfly, winkel=np.linspace(0.0, 0.24, 13), seed=0):
    """Echo und OTOC des Geräts als Funktion des kohärenten Winkels (exakt gerechnet auf einem Gitter; dazwischen
    wird linear interpoliert). Rückgabe: Tabelle je Winkel."""
    echo, otoc = device.mirror(n, depth, seed=seed), device.mirror(n, depth, butterfly=butterfly, seed=seed)
    zeilen = [{"Winkel": w, "Echo": device.signal(echo, device.with_delta(noise, w), n),
               "OTOC": device.signal(otoc, device.with_delta(noise, w), n)} for w in winkel]
    return pd.DataFrame(zeilen).set_index("Winkel")


def wander(sessions, blocks, mittel, breite, gedaechtnis, rng):
    """Winkel je Sitzung und Block: Mittelwert `mittel`, Streuung `breite`; aufeinanderfolgende Blöcke hängen
    zusammen (Korrelation exp(-1 / gedaechtnis), das Gedächtnis zählt in Blöcken). breite = 0: keine Drift."""
    rho = np.exp(-1 / gedaechtnis)
    x = np.empty((sessions, blocks))
    x[:, 0] = rng.normal(size=sessions)
    for k in range(1, blocks):
        x[:, k] = rho * x[:, k - 1] + np.sqrt(1 - rho ** 2) * rng.normal(size=sessions)
    return np.clip(mittel + breite * x, 0.0, None)


def session(antwort, plan, winkel, shots, rng):
    """Misst jede Sitzung nach `plan` (Folge aus "Echo" und "OTOC", ein Eintrag je Block).
    Rückgabe: gemessene Blockmittel, gleiche Form wie `winkel`."""
    werte = np.empty_like(winkel)
    for k, art in enumerate(plan):
        wahr = np.interp(winkel[:, k], antwort.index.values, antwort[art].values)
        werte[:, k] = 2 * rng.binomial(shots, (1 + wahr) / 2) / shots - 1
    return werte


def chi_square(bloecke, shots):
    """Streuen die Blöcke stärker, als es die Schüsse erklären? Summe der quadrierten Abweichungen vom Mittel,
    geteilt durch die erwartete Varianz und die Zahl der Freiheitsgrade: etwa 1 ohne Drift."""
    bloecke = np.asarray(bloecke)
    erwartet = (1 - bloecke.mean() ** 2) / shots
    return float(((bloecke - bloecke.mean()) ** 2).sum() / erwartet / (len(bloecke) - 1))


def compare(antwort, mittel, breite, gedaechtnis=20, blocks=40, shots=1000, sessions=4000, seed=0):
    """Verhältnis OTOC / Echo aus einer Sitzung, in zwei Plänen: nacheinander (erst alle Echo-Blöcke, dann alle
    OTOC-Blöcke) und abwechselnd (Echo, OTOC, Echo, ...). Rückgabe: (Tabelle mit Mittel und Streuung des
    Verhältnisses über viele Sitzungen, Dict mit den einzelnen Werten, Beispiel einer Sitzung)."""
    rng = np.random.default_rng(seed)
    plaene = {"nacheinander": ["Echo"] * (blocks // 2) + ["OTOC"] * (blocks // 2),
              "abwechselnd": ["Echo", "OTOC"] * (blocks // 2)}
    wahr = float(np.interp(mittel, antwort.index.values, antwort["OTOC"].values)
                 / np.interp(mittel, antwort.index.values, antwort["Echo"].values))
    zeilen, einzeln, beispiel = [], {}, None
    for drift in (0.0, breite):
        for name, plan in plaene.items():
            winkel = wander(sessions, blocks, mittel, drift, gedaechtnis, rng)
            werte = session(antwort, plan, winkel, shots, rng)
            ist_echo = np.array([art == "Echo" for art in plan])
            verhaeltnis = werte[:, ~ist_echo].mean(axis=1) / werte[:, ist_echo].mean(axis=1)
            chi = np.array([chi_square(w[ist_echo], shots) for w in werte[:400]])
            zeilen.append({"Drift": "mit" if drift else "ohne", "Plan": name, "Verhältnis": float(verhaeltnis.mean()),
                           "Streuung": float(verhaeltnis.std(ddof=1)), "Chi-Quadrat der Echo-Blöcke": float(np.median(chi))})
            if drift:
                einzeln[name] = verhaeltnis
                if name == "abwechselnd":
                    beispiel = {"Winkel": winkel[0], "Werte": werte[0], "Echo": ist_echo, "shots": shots, "Mittel": mittel}
    return pd.DataFrame(zeilen).set_index(["Drift", "Plan"]), einzeln, beispiel, wahr
