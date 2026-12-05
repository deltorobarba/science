"""Notebook dynamics: eine unbekannte Kopplung aus einer gemessenen OTOC-Kurve schätzen.

Eine Kette, in der die Kopplung zwischen zwei Nachbarn den unbekannten Wert g hat und alle anderen 1. Gemessen wird
der OTOC zu mehreren Zeiten, mit endlich vielen Anfangszuständen und Schüssen. Geschätzt wird g so: die Kurve für
viele Kandidaten rechnen (auf denselben Anfangszuständen) und den Kandidaten mit dem kleinsten Abstand zu den Daten
nehmen. Der Abstand ist Chi-Quadrat, die Summe der quadrierten Abweichungen in Einheiten des Messfehlers; aufgetragen
gegen den Kandidaten ist er die Landschaft, in der man das Minimum sucht. Schritt 8 des Notebooks.
"""
import numpy as np
import pandas as pd

import estimate
import scrambling
import spins


def model(n, g, bond, scale=None):
    """Die exakte Entwicklung der Kette, wenn die Kopplung `bond` den Wert g hat (alle anderen 1).
    scale: Faktoren für weitere Kopplungen (für die Probe mit einem falschen Modell)."""
    return spins.Evolution(spins.hamiltonian(n, scale={**(scale or {}), tuple(bond): g}))


def curves(ev, times, j, psi):
    """Wahrer OTOC je Zeit und Anfangszustand unter der Entwicklung ev. Rückgabe: Array (Zeit, Zustand)."""
    return np.array([scrambling.otoc_values(ev, psi, t, j) for t in times])


def experiment(n, g, times, j, bond, states=50, shots=200, seed=0, scale=None):
    """Spielt die Messung nach. Rückgabe: Dict mit dem gemessenen Mittel je Zeit, seinem Fehler aus dem Schussrauschen
    und den Anfangszuständen (die kennt man: Man hat sie selbst präpariert)."""
    psi = scrambling.random_states(n, states, seed)
    measured = estimate.measure(curves(model(n, g, bond, scale), times, j, psi), shots, np.random.default_rng(seed + 1))
    sigma = np.sqrt(np.maximum(np.mean(1 - measured ** 2, axis=1), 1 / shots) / (states * shots))
    return {"times": np.asarray(times), "mean": measured.mean(axis=1), "sigma": sigma, "psi": psi, "n": n, "j": j,
            "bond": tuple(bond)}


def candidates(n, bond, values):
    """Rechnet die Entwicklung für jeden Kandidaten einmal vor (die Diagonalisierung ist der teure Teil)."""
    return {"values": np.asarray(values), "models": [model(n, g, bond) for g in values]}


def landscape(data, kandidaten, only=None):
    """Chi-Quadrat für jeden Kandidaten, gerechnet auf den Anfangszuständen der Messung. only: Index eines einzelnen
    Zeitpunkts (sonst die ganze Kurve). Rückgabe: (Chi-Quadrat je Kandidat, Modellkurven (Kandidat, Zeit))."""
    kurven = np.array([curves(ev, data["times"], data["j"], data["psi"]).mean(axis=1) for ev in kandidaten["models"]])
    residual = (kurven - data["mean"]) / data["sigma"]
    if only is not None:
        residual = residual[:, [only]]
    return (residual ** 2).sum(axis=1), kurven


def best(values, chi2):
    """Minimum der Landschaft: Parabel durch den tiefsten Punkt und seine Nachbarn. Fehler: wo Chi-Quadrat um 1
    gestiegen ist. Rückgabe: (Schätzwert, Fehler, Chi-Quadrat im Minimum)."""
    i = int(np.clip(np.argmin(chi2), 1, len(chi2) - 2))
    a, b, c = np.polyfit(values[i - 1:i + 2], chi2[i - 1:i + 2], 2)
    if a <= 0:                                                # kein Minimum im Inneren: der tiefste Punkt des Rasters
        k = int(np.argmin(chi2))
        return float(values[k]), float("nan"), float(chi2[k])
    g = float(np.clip(-b / (2 * a), values[i - 1], values[i + 1]))       # über den Rand des Rasters wird nicht extrapoliert
    return g, float(1 / np.sqrt(a)), float(a * g ** 2 + b * g + c)


def around(kandidaten, chi2, n, bond, points=21):
    """Ein feines Raster um das Minimum der Landschaft (für die wiederholten Experimente): halbe Breite 0,1 oder
    fünf Fehlerbalken, je nachdem, was größer ist."""
    values = kandidaten["values"]
    centre, width = float(values[int(np.argmin(chi2))]), max(0.1, 5 * best(values, chi2)[1])
    return candidates(n, bond, np.linspace(centre - width, centre + width, points))


def repeat(n, g, times, j, bond, kandidaten, states=50, shots=200, reps=60, spread=0.0):
    """Wiederholt das ganze Experiment mit neuen Anfangszuständen und neuen Schüssen. spread > 0: In Wahrheit weichen
    die übrigen Kopplungen jedes Mal um zufällige Bruchteile mit dieser Streuung von 1 ab; das Modell weiß davon
    nichts. Rückgabe: Array (Wiederholung, 3) mit Schätzwert, Fehler und Chi-Quadrat im Minimum."""
    out = []
    for r in range(reps):
        rng = np.random.default_rng(500 + r)
        scale = {pair: 1 + spread * rng.normal() for pair in spins.couplings(n) if pair != tuple(bond)} if spread else None
        data = experiment(n, g, times, j, bond, states, shots, 100 + 2 * r, scale)
        out.append(best(kandidaten["values"], landscape(data, kandidaten)[0]))
    return np.array(out)


def _ranges(values, ok):
    """Zusammenhängende Bereiche, in denen ok gilt, als Text."""
    parts, start = [], None
    for i, flag in enumerate(list(ok) + [False]):
        if flag and start is None:
            start = i
        if not flag and start is not None:
            parts.append(f"{values[start]:.2f} bis {values[i - 1]:.2f}")
            start = None
    return ", ".join(parts)


def summary(kandidaten, chi2, chi2_single, wiederholt, falsch, g_true, spread):
    """Tabelle: Schätzwert aus der ganzen Kurve, was ein einzelner Zeitpunkt zulässt, Streuung über wiederholte
    Experimente, und dasselbe, wenn das Modell die übrigen Kopplungen falsch annimmt."""
    values = kandidaten["values"]
    value, error, low = best(values, chi2)
    rows = {"wahrer Wert": f"{g_true:.3f}",
            "Schätzwert aus der ganzen Kurve": f"{value:.3f} ± {error:.3f}",
            "Chi-Quadrat im Minimum": f"{low:.1f}",
            "zulässig mit nur dem letzten Zeitpunkt (Chi-Quadrat < 4)": _ranges(values, chi2_single < 4),
            f"{len(wiederholt)} wiederholte Experimente": f"Mittel {wiederholt[:, 0].mean():.3f}, Streuung {wiederholt[:, 0].std(ddof=1):.3f}",
            f"{len(falsch)} Experimente, übrige Kopplungen {100 * spread:.0f} % daneben":
                f"Mittel {falsch[:, 0].mean():.3f}, Streuung {falsch[:, 0].std(ddof=1):.3f}",
            "davon mit Chi-Quadrat über 20": str(int(np.sum(falsch[:, 2] > 20)))}
    return pd.DataFrame({"Ergebnis": rows})
