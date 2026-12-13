"""Notebook algebra: Rechnen modulo n (Uhrenarithmetik).

Die Reste 0 … n-1 bilden mit der Addition die zyklische Gruppe Z_n. Die Reste, die zu n teilerfremd sind, bilden mit
der Multiplikation die Einheitengruppe (Z/n)^×. Dieses Modul bestimmt Ordnungen und Erzeuger durch Ausprobieren,
rechnet ein kleines RSA-Beispiel und zerlegt eine Zahl N über die Ordnung eines Elements (der klassische Teil von
Shors Algorithmus; die Ordnung wird hier durch Ausprobieren gefunden, ein Quantenrechner fände sie schnell).
Schritte 4, 10 und 11 des Notebooks. Keine Daten von außen.
"""
from fractions import Fraction
from math import gcd

import numpy as np
import pandas as pd


# ----- Einheiten und Ordnungen -----
def units(n):
    """Die zu n teilerfremden Reste: die Elemente von (Z/n)^×."""
    return [a for a in range(1, n) if gcd(a, n) == 1]


def phi(n):
    """Eulers Phi-Funktion: Größe von (Z/n)^×."""
    return len(units(n))


def order(a, n):
    """Kleinste Zahl r ≥ 1 mit a^r = 1 modulo n (a muss teilerfremd zu n sein)."""
    r, x = 1, a % n
    while x != 1:
        x, r = x * a % n, r + 1
    return r


def unit_frame(n):
    """Jede Einheit modulo n mit ihrer Ordnung, ihren Potenzen und ob sie die ganze Gruppe erzeugt."""
    groesse = phi(n)
    zeilen = []
    for a in units(n):
        r = order(a, n)
        potenzen = ", ".join(str(pow(a, k, n)) for k in range(1, r + 1))
        zeilen.append({"a": a, "Potenzen a, a², …": potenzen, "Ordnung": r, "teilt φ(n)": "ja" if groesse % r == 0 else "nein",
                       "Erzeuger": "ja" if r == groesse else "nein"})
    return pd.DataFrame(zeilen).set_index("a")


def additive_generators(n):
    """Erzeuger von Z_n (Addition): genau die zu n teilerfremden Reste."""
    return [a for a in range(n) if len({a * k % n for k in range(n)}) == n]


def is_cyclic(n):
    """Hat (Z/n)^× einen Erzeuger? Durch Ausprobieren."""
    return any(order(a, n) == phi(n) for a in units(n))


def cyclic_rule(n):
    """Der Satz dazu: (Z/n)^× ist genau für n = 2, 4, p^k und 2p^k zyklisch (p eine ungerade Primzahl)."""
    if n in (2, 4):
        return True
    m = n // 2 if n % 2 == 0 else n
    if m % 2 == 0 or m == 1:
        return False
    p = next(q for q in range(3, m + 1, 2) if m % q == 0)
    while m % p == 0:
        m //= p
    return m == 1


def survey(grenze):
    """Für jedes n von 2 bis zur Grenze: φ(n), ob (Z/n)^× zyklisch ist (ausprobiert) und was der Satz sagt."""
    zeilen = [{"n": n, "φ(n)": phi(n), "zyklisch": is_cyclic(n), "Satz": cyclic_rule(n)} for n in range(2, grenze + 1)]
    return pd.DataFrame(zeilen).set_index("n")


def powers(n):
    """Feld der Potenzen: Zeile a (jede Einheit), Spalte k = 1 … φ(n), Eintrag a^k modulo n."""
    return np.array([[pow(a, k, n) for k in range(1, phi(n) + 1)] for a in units(n)])


def euler_check(n):
    """Folge des Satzes von Lagrange: a^φ(n) = 1 für jede Einheit. Gibt die Zahl der Einheiten, für die es stimmt."""
    return sum(pow(a, phi(n), n) == 1 for a in units(n))


# ----- RSA im Kleinen -----
def rsa_keys(p, q, e):
    """Schlüssel aus zwei Primzahlen: öffentlich (n, e), geheim d mit e·d = 1 modulo φ(n)."""
    n, groesse = p * q, (p - 1) * (q - 1)
    return {"n": n, "φ(n)": groesse, "e": e, "d": pow(e, -1, groesse)}


def rsa_roundtrip(nachricht, schluessel):
    """Verschlüsseln mit (n, e), entschlüsseln mit d."""
    geheim = pow(nachricht, schluessel["e"], schluessel["n"])
    return geheim, pow(geheim, schluessel["d"], schluessel["n"])


# ----- Faktorisieren über die Ordnung -----
def factor_by_order(a, n):
    """Zerlegt n mit Hilfe der Ordnung r von a: Ist r gerade und a^(r/2) nicht -1, dann teilen ggT(a^(r/2) ± 1, n)
    die Zahl n. Gibt ein Dict mit r, a^(r/2), den Faktoren (oder None) und dem Grund."""
    if gcd(a, n) > 1:
        return {"a": a, "r": None, "a^(r/2)": None, "Faktoren": (gcd(a, n), n // gcd(a, n)), "Ergebnis": "a teilt schon"}
    r = order(a, n)
    if r % 2:
        return {"a": a, "r": r, "a^(r/2)": None, "Faktoren": None, "Ergebnis": "r ungerade"}
    x = pow(a, r // 2, n)
    if x == n - 1:
        return {"a": a, "r": r, "a^(r/2)": x, "Faktoren": None, "Ergebnis": "a^(r/2) = -1"}
    return {"a": a, "r": r, "a^(r/2)": x, "Faktoren": tuple(sorted((gcd(x - 1, n), gcd(x + 1, n)))), "Ergebnis": "zerlegt"}


def order_frame(n):
    """Für jede Einheit a modulo n: Ordnung, a^(r/2) und ob sich n damit zerlegen lässt."""
    df = pd.DataFrame([factor_by_order(a, n) for a in units(n)]).set_index("a")
    df["a^(r/2)"] = df["a^(r/2)"].map(lambda x: "" if pd.isna(x) else str(int(x)))
    df["Faktoren"] = df["Faktoren"].map(lambda f: "" if f is None else f"{f[0]} · {f[1]}")
    return df


def success_rate(n):
    """Anteil der Einheiten a, mit denen die Zerlegung klappt."""
    ergebnisse = [factor_by_order(a, n)["Ergebnis"] for a in units(n)]
    return ergebnisse.count("zerlegt") / len(ergebnisse)


def semiprimes(grenze):
    """Alle Produkte p·q zweier verschiedener ungerader Primzahlen bis zur Grenze."""
    primzahlen = [p for p in range(3, grenze // 3 + 1) if all(p % t for t in range(2, int(p ** 0.5) + 1))]
    return sorted(p * q for i, p in enumerate(primzahlen) for q in primzahlen[i + 1:] if p * q <= grenze)


def success_frame(grenze):
    """Erfolgsanteil für jedes Produkt zweier ungerader Primzahlen bis zur Grenze."""
    return pd.DataFrame({"N": semiprimes(grenze)}).assign(Anteil=lambda d: d["N"].map(success_rate)).set_index("N")


def period(a, n, laenge):
    """Die Folge a^x modulo n für x = 0 … laenge-1; sie wiederholt sich mit der Ordnung von a."""
    return np.array([pow(a, x, n) for x in range(laenge)])


# ----- Die Ordnung aus einer Fourier-Transformation lesen (der Quantenteil, hier als Rechnung mit Zahlen) -----
def fourier_spectrum(a, n, t):
    """Verteilung der Messwerte y beim Order Finding mit t Zähl-Qubits (Q = 2^t).

    Der Zustand ist die Summe über x von |x>|a^x mod n>. Die Fourier-Transformation über die zyklische Gruppe Z_Q auf
    dem ersten Register macht aus der Periode r Spitzen bei Vielfachen von Q/r. Gerechnet wird exakt: je Wert des
    zweiten Registers eine Transformation der passenden x."""
    q, r = 2 ** t, order(a, n)
    p = np.zeros(q)
    for start in range(r):
        maske = np.zeros(q)
        maske[start::r] = 1
        p += np.abs(np.fft.fft(maske) / q) ** 2
    return p


def read_order(y, q, n):
    """Aus einem Messwert y den Kandidaten für die Ordnung: der Nenner des besten Bruchs s/r nahe y/Q mit r < n
    (Kettenbruch)."""
    return Fraction(int(y), q).limit_denominator(n - 1)


def fourier_frame(a, n, t, zeilen=6):
    """Die wahrscheinlichsten Messwerte mit ihrem Bruch und ob dessen Nenner die Ordnung ist."""
    q, p, r = 2 ** t, fourier_spectrum(a, n, t), order(a, n)
    liste = []
    for y in sorted(y for y in np.argsort(-p, kind="stable")[:zeilen] if p[y] > 1e-9):
        bruch = read_order(y, q, n)
        liste.append({"Messwert y": int(y), "Wahrscheinlichkeit": round(float(p[y]), 4), "y / Q": round(y / q, 4),
                      "Bruch s/r": f"{bruch.numerator}/{bruch.denominator}",
                      "Nenner = Ordnung": "ja" if bruch.denominator == r else "nein"})
    return pd.DataFrame(liste).set_index("Messwert y")


def fourier_success(a, n, t):
    """Wahrscheinlichkeit, dass ein einzelner Messwert die Ordnung liefert."""
    q, p, r = 2 ** t, fourier_spectrum(a, n, t), order(a, n)
    return float(sum(p[y] for y in range(q) if read_order(y, q, n).denominator == r))


# ----- Sätze für das Notebook -----
def rsa_text(p, q, e, nachricht):
    """Ein RSA-Durchlauf in einem Satz."""
    k = rsa_keys(p, q, e)
    geheim, zurueck = rsa_roundtrip(nachricht, k)
    return (f"RSA mit p = {p}, q = {q}: n = {k['n']}, φ(n) = {k['φ(n)']}, öffentlich e = {e}, geheim d = {k['d']} "
            f"(e·d = {e * k['d']} = 1 modulo φ(n)). Nachricht {nachricht} -> {geheim} -> {zurueck}.")


def factor_text(a, n):
    """Die Zerlegung über die Ordnung in einem Satz."""
    f = factor_by_order(a, n)
    if f["Ergebnis"] != "zerlegt":
        return f"a = {a}, N = {n}: keine Zerlegung ({f['Ergebnis']})."
    r, x = f["r"], int(f["a^(r/2)"])
    return (f"Ordnung von {a} modulo {n}: r = {r}. {a}^{r // 2} = {x} modulo {n}; ggT({x} - 1, {n}) = {gcd(x - 1, n)}, "
            f"ggT({x} + 1, {n}) = {gcd(x + 1, n)}: {n} = {f['Faktoren'][0]} · {f['Faktoren'][1]}.")


# ----- 3-Qubit-QFT auf Bloch-Kugeln -----
def qft_paths(bits):
    """Exakte Bloch-Pfade je Qubit für die 3-Qubit-QFT auf einem Basiszustand bits (vor dem abschließenden Wire-Swap):
    Start am Pol (|0⟩ = +z, |1⟩ = −z), Hadamard H zum Äquator, dann kontrollierte Phasendrehungen CR_k."""
    b = [int(c) for c in bits]
    pfade = []
    for i in range(len(b)):
        phi = 0.0 if b[i] == 0 else np.pi
        drehungen = []
        for j in range(i + 1, len(b)):
            if b[j] == 1:
                delta = 2 * np.pi / (2 ** (j - i + 1))
                drehungen.append((phi, phi + delta, f"CR{j - i + 1}"))
                phi += delta
        pfade.append({"bit": b[i], "start_pol": 1 if b[i] == 0 else -1, "phi_end": phi % (2 * np.pi), "rotations": drehungen})
    return pfade


def qft_check_text(zustaende):
    """Prüft das Produkt der Einzelqubit-Zustände (nach Bit-Umkehr) gegen die exakte 8×8-QFT-Matrix."""
    n = 8
    j = np.arange(n)[:, None]
    qft = np.exp(2j * np.pi * j * np.arange(n)[None, :] / n) / np.sqrt(n)
    max_err = 0.0
    for bits in zustaende:
        pfade = qft_paths(bits)
        # Produktzustand in umgekehrter Qubit-Reihenfolge (entspricht dem abschließenden Wire-Swap der Standard-QFT)
        psi = np.array([1.0 + 0j])
        for pfad in reversed(pfade):
            psi = np.kron(psi, np.array([1.0, np.exp(1j * pfad["phi_end"])]) / np.sqrt(2))
        e = np.zeros(n, dtype=complex)
        e[int(bits, 2)] = 1.0
        max_err = max(max_err, float(np.abs(psi - qft @ e).max()))
    return (f"Gegenprobe gegen die exakte 8×8-QFT-Matrix für {', '.join('|' + z + '⟩' for z in zustaende)}: "
            f"Abstand {max_err:.1e}".replace(".", ",") + " (Produktzustand, alle Bloch-Vektoren haben Länge 1).")
