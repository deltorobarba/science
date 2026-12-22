"""Notebook analysis: Wegintegrale in der komplexen Ebene.

Dieses Modul integriert längs Polygonzügen und geschlossener Kurven: Unabhängigkeit vom Weg für z², Abhängigkeit für
z̄, Umlaufzahlen und die Cauchy-Integralformel mit wenigen Randpunkten. Schritt 16 des Notebooks. Keine Daten von
außen.
"""
import math

import numpy as np

from brackets import de                              # aus dem Ordner des Notebooks quotients
from holomorphic import cde, klein, punkt_name

KNOTEN, GEWICHTE = np.polynomial.legendre.leggauss(24)


# ----- Schritt 16: Wegintegrale (Polygonzüge, Umlaufzahl, Cauchy-Integralformel) -----
def polygon_integral(f, ecken):
    """∫ f dz längs des Polygonzugs durch die Ecken, je Strecke mit 24 Gauß-Punkten (exakt für Polynome in x und y bis
    zum Grad 47)."""
    summe = 0j
    for a, b in zip(ecken[:-1], ecken[1:]):
        z = (a + b) / 2 + (b - a) / 2 * KNOTEN
        summe += np.sum(GEWICHTE * f(z)) * (b - a) / 2
    return complex(summe)


def paths(start=-1.0, ziel=1.0 + 1.0j):
    """Drei Wege von start nach ziel als Ecken: gerade, unten herum (erst waagrecht) und oben herum (erst senkrecht)."""
    unten, oben = complex(ziel.real, start.imag), complex(start.real, ziel.imag)
    return {"gerade": [start, ziel], "unten herum": [start, unten, ziel], "oben herum": [start, oben, ziel]}


def closed_curves():
    """Drei geschlossene Kurven als Funktionen von t ∈ [0, 2π] mit ihrer Ableitung: ein Kreis um 0, ein Kreis neben 0
    und eine Schleife, die 0 zweimal umläuft, z(t) = e^(2it)(1 + 0,5 e^(it))."""
    return {
        "Kreis um 0": (lambda t: np.exp(1j * t), lambda t: 1j * np.exp(1j * t)),
        "Kreis neben 0": (lambda t: 1.9 + 0.6 * np.exp(1j * t), lambda t: 0.6j * np.exp(1j * t)),
        "Schleife": (lambda t: np.exp(2j * t) * (1 + 0.5 * np.exp(1j * t)),
                     lambda t: 2j * np.exp(2j * t) * (1 + 0.5 * np.exp(1j * t)) + np.exp(2j * t) * 0.5j * np.exp(1j * t)),
    }


def loop_integral(f, kurve, ableitung, n=2000):
    """∮ f dz längs der geschlossenen Kurve z(t), t ∈ [0, 2π], mit der Trapezregel in t (für glatte periodische
    Integranden konvergiert sie geometrisch)."""
    t = np.linspace(0.0, 2 * np.pi, n, endpoint=False)
    return complex(np.mean(f(kurve(t)) * ableitung(t)) * 2 * np.pi)


def winding_number(kurve, ableitung, a=0.0):
    """Umlaufzahl n(γ, a) = ∮ dz/(z − a) / (2πi), als komplexe Zahl (der Imaginärteil zeigt den Rechenfehler)."""
    return loop_integral(lambda z: 1 / (z - a), kurve, ableitung) / (2j * np.pi)


def cauchy_value(f, a, punkte, radius=1.0, ordnung=0):
    """Cauchy-Integralformel f⁽ⁿ⁾(a) = n!/(2πi) ∮ f(z)/(z − a)^(n+1) dz auf dem Kreis |z| = radius mit punkte Randwerten."""
    kreis = lambda t: radius * np.exp(1j * t)
    return math.factorial(ordnung) * loop_integral(lambda z: f(z) / (z - a) ** (ordnung + 1), kreis,
                                                   lambda t: 1j * kreis(t), punkte) / (2j * np.pi)


def cauchy_errors(a, punkte, radius=1.0):
    """Fehler der Cauchy-Integralformel für e^z am Punkt a mit den Punktzahlen aus punkte."""
    return np.array([abs(cauchy_value(np.exp, a, n, radius) - np.exp(a)) for n in punkte])


def integral_text(start=-1.0, ziel=1.0 + 1.0j, punkte=(0.3 + 0.2j, 0.7j)):
    """Fünf Zeilen: Wegintegrale von z² und z̄, ∮ zⁿ dz, Umlaufzahlen, Cauchy-Integralformel."""
    wege = paths(start, ziel)
    quadrat = {name: polygon_integral(lambda z: z ** 2, e) for name, e in wege.items()}
    konj = {name: polygon_integral(np.conj, e) for name, e in wege.items()}
    flaeche = abs((ziel.real - start.real) * (ziel.imag - start.imag))
    kreis = closed_curves()["Kreis um 0"]
    potenzen = {n: loop_integral(lambda z, n=n: z ** n, *kreis) for n in range(-3, 3)}
    umlauf = {name: winding_number(*k) for name, k in closed_curves().items()}
    a = punkte[0]
    fehler = {n: abs(cauchy_value(np.exp, a, n) - np.exp(a)) for n in (8, 16, 32)}
    zweite = cauchy_value(np.exp, a, 64, ordnung=2)
    return "\n".join([
        f"∫ z² dz von {punkt_name(start)} nach {punkt_name(ziel)}: " + ", ".join(f"{n} {cde(w, '.4f')}" for n, w in quadrat.items())
        + f"; Stammfunktion z³/3 gibt {cde((ziel ** 3 - start ** 3) / 3, '.4f')}.",
        "∫ z̄ dz auf denselben Wegen: " + ", ".join(f"{n} {cde(w, '.4f')}" for n, w in konj.items())
        + f". Unten minus oben = {cde(konj['unten herum'] - konj['oben herum'], '.4f')} = 2i·Fläche des Rechtecks ({de(flaeche, 'g')}).",
        f"∮ zⁿ dz auf dem Einheitskreis: für n = −1: {cde(potenzen[-1], '.4f')} = 2πi, für n = −3, −2, 0, 1, 2 jeweils Betrag "
        f"{klein(max(abs(w) for n, w in potenzen.items() if n != -1))}.",
        "Umlaufzahlen ∮ dz/z / (2πi): " + ", ".join(f"{n} {de(w.real, '.6f')}" for n, w in umlauf.items()) + ".",
        f"Cauchy-Integralformel für e^z bei a = {punkt_name(a)} aus N Randwerten auf |z| = 1: Fehler {', '.join(f'{klein(e)} (N = {n})' for n, e in fehler.items())}; "
        f"die zweite Ableitung aus 64 Werten weicht um {klein(abs(zweite - np.exp(a)))} von e^a ab.",
    ])
