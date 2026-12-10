"""Notebook lie: Drehungen im Raum als Lie-Gruppe SO(3) und ihre Lie-Algebra so(3).

Eine Drehung ist eine 3×3-Matrix R mit RᵀR = 1 und det R = 1. Jede entsteht aus einem Erzeuger, einer
antisymmetrischen Matrix K, als R = exp(θK). Dieses Modul baut Drehungen auf drei Wegen (Rodrigues-Formel, Reihe,
viele kleine Schritte), holt den Erzeuger aus der Drehung zurück (Logarithmus), prüft die Klammern der Erzeuger und
setzt zwei Drehungen über Quaternionen zusammen (Gegenprobe zur BCH-Reihe). Schritte 1 bis 3. Keine Daten von außen.
"""
import numpy as np
import pandas as pd
from scipy.linalg import det, expm

import brackets
from brackets import de

# Erzeuger der Drehungen um x, y, z: L_k v = e_k × v
LX = np.array([[0, 0, 0], [0, 0, -1], [0, 1, 0]], dtype=float)
LY = np.array([[0, 0, 1], [0, 0, 0], [-1, 0, 0]], dtype=float)
LZ = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 0]], dtype=float)
L = [LX, LY, LZ]
NAMEN = ["L_x", "L_y", "L_z"]


def hat(v):
    """Vektor a ↦ antisymmetrische Matrix â mit â b = a × b."""
    return v[0] * LX + v[1] * LY + v[2] * LZ


def vee(m):
    """Umkehrung von hat: antisymmetrische Matrix ↦ Vektor."""
    return np.array([m[2, 1], m[0, 2], m[1, 0]])


def generator(achse):
    """Erzeuger der Drehung um die Achse (auf Länge 1 gebracht)."""
    n = np.asarray(achse, dtype=float)
    return hat(n / np.linalg.norm(n))


def rotation(achse, grad):
    """Rodrigues-Formel: R = 1 + sin θ · K + (1 − cos θ) · K². Sie ist die aufsummierte Exponentialreihe, weil
    K³ = −K gilt."""
    k, theta = generator(achse), np.radians(grad)
    return np.eye(3) + np.sin(theta) * k + (1 - np.cos(theta)) * k @ k


def series(x, glieder):
    """Die Exponentialreihe 1 + X + X²/2! + … mit der genannten Zahl von Gliedern."""
    summe, potenz = np.eye(len(x)), np.eye(len(x))
    for n in range(1, glieder):
        potenz = potenz @ x / n
        summe = summe + potenz
    return summe


def small_steps(x, n):
    """N kleine Schritte hintereinander: (1 + X/N)^N."""
    return np.linalg.matrix_power(np.eye(len(x)) + x / n, n)


def log(r):
    """Drehvektor (Achse mal Winkel in Radiant) aus der Drehmatrix: der Logarithmus, für Winkel unter 180°."""
    theta = np.arccos(np.clip((np.trace(r) - 1) / 2, -1, 1))
    if theta < 1e-12:
        return vee(r - r.T) / 2
    return vee(r - r.T) * theta / (2 * np.sin(theta))


def angle(r):
    """Drehwinkel in Grad aus der Spur: Spur R = 1 + 2 cos θ."""
    return float(np.degrees(np.arccos(np.clip((np.trace(r) - 1) / 2, -1, 1))))


# ----- Schritt 1: Drehung aus dem Erzeuger -----
def facts(achse, grad):
    """Eine Drehung auf drei Wegen gebaut und an ihren Eigenschaften geprüft."""
    k, theta = generator(achse), np.radians(grad)
    r = rotation(achse, grad)
    n = np.asarray(achse, dtype=float) / np.linalg.norm(achse)
    bilder = ["(" + ", ".join(de(v + 0.0, ".2f") for v in np.round(r[:, i], 2)) + ")" for i in range(3)]
    return pd.Series({
        "Rodrigues gegen expm (scipy)": de(np.abs(r - expm(theta * k)).max(), ".1e"),
        "Rodrigues gegen Reihe mit 30 Gliedern": de(np.abs(r - series(theta * k, 30)).max(), ".1e"),
        "RᵀR − 1, größter Eintrag": de(np.abs(r.T @ r - np.eye(3)).max(), ".1e"),
        "Determinante": de(det(r), ".6f"),
        "Achse bleibt fest, |Rn − n|": de(np.linalg.norm(r @ n - n), ".1e"),
        "Winkel aus der Spur": de(angle(r), ".2f") + "°",
        "Bild der Achse x": bilder[0],
        "Bild der Achse y": bilder[1],
        "Bild der Achse z": bilder[2],
    }, name=f"{de(grad, 'g')}° um ({', '.join(de(a, 'g') for a in achse)})")


def steps_frame(achse, grad, schritte):
    """(1 + θK/N)^N für wachsendes N: Abstand zur Drehung und Determinante. Ein einzelner Schritt ist keine
    Drehung (er streckt), erst der Grenzwert ist eine."""
    x, r = np.radians(grad) * generator(achse), rotation(achse, grad)
    zeilen = {}
    for n in schritte:
        p = small_steps(x, n)
        fehler = np.abs(p - r).max()
        zeilen[f"{n:,}".replace(",", " ")] = {"größte Abweichung von R": de(fehler, ".2e"), "Abweichung × N": de(fehler * n, ".3f"),
                                             "Determinante": de(det(p), ".6f")}
    return pd.DataFrame(zeilen).T.rename_axis("Schritte N")


def order_text(grad):
    """Zwei Drehungen um x und y in beiden Reihenfolgen: Um welchen Winkel unterscheiden sich die Ergebnisse?"""
    rx, ry = rotation((1, 0, 0), grad), rotation((0, 1, 0), grad)
    unterschied = (ry @ rx) @ (rx @ ry).T
    achse = log(unterschied)
    achse = achse / np.linalg.norm(achse)
    return (f"Erst {de(grad, 'g')}° um x, dann {de(grad, 'g')}° um y, gegen die umgekehrte Reihenfolge: Die Ergebnisse "
            f"unterscheiden sich um eine Drehung von {de(angle(unterschied), '.1f')}° um die Achse "
            f"({', '.join(de(a + 0.0, '.2f') for a in np.round(achse, 2))}).")


# ----- Schritt 2: die Lie-Algebra -----
def curve(t):
    """Eine Kurve von Drehungen durch die Identität: R(t) = R_x(t) · R_y(2t) · R_z(−t), t in Radiant."""
    return expm(t * LX) @ expm(2 * t * LY) @ expm(-t * LZ)


def algebra_facts(seed=1, h=1e-5):
    """Was die Erzeuger zur Lie-Algebra macht: Tangente an die Gruppe, Kreuzprodukt, Jacobi, Abgeschlossenheit."""
    rng = np.random.default_rng(seed)
    a, b = rng.normal(size=3), rng.normal(size=3)
    r = rotation(rng.normal(size=3), 70.0)
    tangente = (curve(h) - curve(-h)) / (2 * h)
    c = vee(tangente)
    return pd.Series({
        "Ableitung der Kurve R(t) bei t = 0": brackets.term(np.round(c, 6), NAMEN),
        "ihr symmetrischer Teil, größter Eintrag": de(np.abs(tangente + tangente.T).max(), ".1e"),
        "[â, b̂] − (a × b)^, größter Eintrag": de(np.abs(brackets.comm(hat(a), hat(b)) - hat(np.cross(a, b))).max(), ".1e"),
        "R â Rᵀ − (Ra)^, größter Eintrag": de(np.abs(r @ hat(a) @ r.T - hat(r @ a)).max(), ".1e"),
        "Jacobi-Identität, größter Rest": de(brackets.jacobi(L), ".1e"),
        "aus L_x und L_y allein erzeugt": f"{len(brackets.closure([LX, LY]))} Dimensionen",
        "Killing-Form, Vorzeichen der Eigenwerte": brackets.killing(L)[1],
    }, name="so(3)")


def loop(x, y, eps):
    """Vier kleine Bewegungen im Kreis: e^{εX} e^{εY} e^{−εX} e^{−εY}. Würden X und Y vertauschen, käme die
    Identität heraus."""
    return expm(eps * x) @ expm(eps * y) @ expm(-eps * x) @ expm(-eps * y)


def loop_values(x, y, epsilons):
    """Je ε: Drehwinkel der Schleife in Radiant und Abstand zu exp(ε²[X, Y])."""
    winkel = [np.radians(angle(loop(x, y, e))) for e in epsilons]
    rest = [np.abs(loop(x, y, e) - expm(e * e * brackets.comm(x, y))).max() for e in epsilons]
    return np.array(winkel), np.array(rest)


def loop_frame(x, y, epsilons):
    """Tabelle zur Schleife; die letzte Zeile ist die Steigung im doppelt logarithmischen Bild."""
    winkel, rest = loop_values(x, y, epsilons)
    tabelle = pd.DataFrame({"Winkel der Schleife": [de(w, ".3e") for w in winkel], "ε²": [de(e * e, ".3e") for e in epsilons],
                            "Abstand zu exp(ε²[X, Y])": [de(r, ".1e") for r in rest]},
                           index=[f"ε = {de(e, 'g')}" for e in epsilons])
    tabelle.loc["Steigung"] = [de(brackets.slope(epsilons, winkel)), "2", de(brackets.slope(epsilons, rest))]
    return tabelle


# ----- Schritt 3: zwei Drehungen zusammensetzen -----
def quaternion(vektor):
    """Drehvektor ↦ Quaternion (cos θ/2, sin θ/2 · Achse)."""
    theta = np.linalg.norm(vektor)
    if theta < 1e-15:
        return np.array([1.0, 0, 0, 0])
    return np.concatenate([[np.cos(theta / 2)], np.sin(theta / 2) * np.asarray(vektor) / theta])


def compose(a, b):
    """Drehvektor von R(a) · R(b), über das Produkt zweier Quaternionen statt über Matrizen."""
    p, q = quaternion(a), quaternion(b)
    w = p[0] * q[0] - p[1:] @ q[1:]
    v = p[0] * q[1:] + q[0] * p[1:] + np.cross(p[1:], q[1:])
    if w < 0:
        w, v = -w, -v                              # q und −q sind dieselbe Drehung: den kürzeren Weg nehmen
    s = np.linalg.norm(v)
    return np.zeros(3) if s < 1e-15 else 2 * np.arctan2(s, w) * v / s


def bch_check(a, b):
    """Gegenprobe: Der Logarithmus von e^{â} e^{b̂} gegen den Drehvektor aus den Quaternionen."""
    return float(np.abs(vee(brackets.log_product(hat(np.asarray(a, dtype=float)), hat(np.asarray(b, dtype=float))))
                        - compose(a, b)).max())


def bch_text(a, b, gross):
    """Ein Satz zur Gegenprobe und zur Grenze der Reihe: Bei großen Winkeln bleibt auch mit vier Ordnungen ein
    großer Fehler."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    fehler = brackets.bch_errors(hat(a), hat(b), [gross])[0]
    winkel = np.degrees([np.linalg.norm(gross * a), np.linalg.norm(gross * b)])
    return (f"Gegenprobe mit Quaternionen: Der Drehvektor von e^X e^Y weicht vom Logarithmus um {de(bch_check(a, b), '.1e')} ab. "
            f"Grenze der Reihe: bei s = {de(gross, 'g')} (Drehungen um {de(winkel[0], '.0f')}° und {de(winkel[1], '.0f')}°) "
            f"sind die Fehler der Ordnungen 1 bis 4 " + ", ".join(de(f, ".2f") for f in fehler) + ".")
