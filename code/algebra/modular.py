"""Notebook algebra: Rechnen modulo n (Uhrenarithmetik).

Die Reste 0 … n-1 bilden mit der Addition die zyklische Gruppe Z_n. Die Reste, die zu n teilerfremd sind, bilden mit
der Multiplikation die Einheitengruppe (Z/n)^×. Dieses Modul bestimmt Ordnungen und Erzeuger durch Ausprobieren
und prüft den Satz von Euler. Schritt 4 des Notebooks. Keine Daten von außen.
"""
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
