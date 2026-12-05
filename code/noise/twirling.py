"""Notebook noise: Pauli-Twirling, das aus einem kohärenten Fehler einen zufälligen macht.

Vor jedes CZ kommt ein zufälliger Pauli P auf beide Qubits, danach der Pauli P' = CZ P CZ, der ihn wieder aufhebt.
Das ideale Gatter bleibt dasselbe, aber der Fehler des CZ wird von Lauf zu Lauf anders gedreht. Im Mittel über
viele solche Läufe bleibt vom Fehler nur ein Pauli-Kanal übrig. Die Paulis werden in die benachbarten
Ein-Qubit-Gatter eingerechnet und kosten deshalb fast keine zusätzlichen Gatter. Schritt 5 des Notebooks.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

import channels
import device

_ALLE = channels.paulis(2)


def partner(name):
    """Der Pauli nach dem CZ, der den Pauli `name` davor aufhebt: CZ P CZ ist bis auf ein Vorzeichen wieder ein
    Pauli."""
    ziel = device.CZ @ _ALLE[name] @ device.CZ
    return next(n for n, p in _ALLE.items() if abs(abs(np.trace(p.conj().T @ ziel)) - 4) < 1e-9)


PARTNER = {name: partner(name) for name in _ALLE}


def twirl(circuit, rng):
    """Eine zufällige Fassung des Schaltkreises mit derselben idealen Wirkung. Jede CZ-Lage muss zwischen zwei
    Ein-Qubit-Lagen stehen (in device.mirror ist das so)."""
    lagen = [(art, dict(inhalt) if art == "1q" else list(inhalt)) for art, inhalt in circuit]
    namen = list(_ALLE)
    for nr, (art, inhalt) in enumerate(lagen):
        if art != "cz":
            continue
        davor, danach = lagen[nr - 1][1], lagen[nr + 1][1]
        for paar in inhalt:
            name = namen[rng.integers(16)]
            for q, vorher, nachher in zip(paar, name, PARTNER[name]):
                davor[q] = channels.PAULI[vorher] @ davor.get(q, channels.I2)      # erst das Gatter, dann der Pauli
                danach[q] = danach.get(q, channels.I2) @ channels.PAULI[nachher]   # erst der Pauli, dann das Gatter
    # Gatter, die nur noch die Identität sind (bis auf eine Phase), fallen weg
    return [(art, {q: u for q, u in inhalt.items() if abs(np.trace(u)) < 2 - 1e-9} if art == "1q" else inhalt)
            for art, inhalt in lagen]


def instances(circuit, noise, n, count=20, seed=0, qubit=0):
    """<Z> für `count` zufällige Fassungen des Schaltkreises (jede exakt gerechnet)."""
    rng = np.random.default_rng(seed)
    return np.array([device.signal(twirl(circuit, rng), noise, n, qubit) for _ in range(count)])


@dataclass(frozen=True)
class Twirled(device.Noise):
    """Dasselbe Gerät im Mittel über unendlich viele Twirls: Der Fehler des CZ ist durch seinen Pauli-Kanal
    ersetzt (channels.twirl)."""

    def cz_kraus(self):
        return channels.pauli_channel(channels.twirl(device.Noise.cz_kraus(self)))


def average(noise):
    """Das Gerät, wie es im Mittel über alle Twirls wirkt."""
    return Twirled(noise.p1, noise.p2, noise.delta, noise.t1, noise.t2)


def scan(n, depths, noise, count=20, seed=0):
    """Echo des Geräts mit Twirl für mehrere Tiefen: Mittel über `count` zufällige Fassungen, der Fehler dieses
    Mittels, die Streuung der einzelnen Fassungen und der Wert im Mittel über alle Twirls (exakt)."""
    zeilen = []
    for tiefe in depths:
        kreis = device.mirror(n, tiefe)
        werte = instances(kreis, noise, n, count, seed + tiefe)
        zeilen.append({"Tiefe": tiefe, "Gerät mit Twirl": float(werte.mean()), "±": float(werte.std(ddof=1) / np.sqrt(count)),
                       "Streuung der Fassungen": float(werte.std(ddof=1)),
                       "alle Twirls (exakt)": device.signal(kreis, average(noise), n)})
    return pd.DataFrame(zeilen).set_index("Tiefe")


def error_budget(noise):
    """Der Fehler eines CZ vor und nach dem Twirl. Rückgabe: (Tabelle mit mittlerem Fehler und dem größten Eintrag
    der Pauli-Transfer-Matrix neben der Diagonale, Matrix davor, Matrix danach, die drei häufigsten Pauli-Fehler
    nach dem Twirl als Dict)."""
    roh, getwirlt = noise.cz_kraus(), average(noise).cz_kraus()
    vor, nach = channels.pauli_transfer(roh, 2), channels.pauli_transfer(getwirlt, 2)
    zeilen = [{"Fehler des CZ": name, "mittlerer Fehler": channels.average_error(kraus),
               "größter Eintrag neben der Diagonale": float(abs(r - np.diag(np.diag(r))).max())}
              for name, kraus, r in (("vor dem Twirl", roh, vor), ("nach dem Twirl", getwirlt, nach))]
    haeufig = sorted(((k, v) for k, v in channels.twirl(roh).items() if k != "II"), key=lambda kv: -kv[1])[:3]
    return pd.DataFrame(zeilen).set_index("Fehler des CZ"), vor, nach, dict(haeufig)
