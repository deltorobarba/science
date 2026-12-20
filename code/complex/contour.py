"""Notebook complex: Wegintegrale, Potenz- und Laurent-Reihen und der Residuensatz.

Dieses Modul integriert längs Polygonzügen und geschlossener Kurven (Unabhängigkeit vom Weg für z², Abhängigkeit für
z̄, Umlaufzahlen, Cauchy-Integralformel mit wenigen Randpunkten), bestimmt Taylor- und Laurent-Koeffizienten mit der
schnellen Fourier-Transformation auf einem Kreis (Konvergenzradius, Art der Singularität, Satz von Picard an e^(1/z))
und rechnet mit Residuen: ein reelles Integral über einen Halbkreis, eine Fourier-Transformation und das Zählen von
Nullstellen mit dem Argumentprinzip. Schritte 4 bis 6 des Notebooks. Keine Daten von außen.
"""
import math

import numpy as np
from scipy.integrate import quad

from brackets import de                              # aus dem Ordner des Notebooks lie
from holomorphic import cde, klein, punkt_name

KNOTEN, GEWICHTE = np.polynomial.legendre.leggauss(24)


# ----- Schritt 4: Wegintegrale (Polygonzüge, Umlaufzahl, Cauchy-Integralformel) -----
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


# ----- Schritt 5: Potenzreihen und Laurent-Reihen -----
def lorentz_taylor(mitte, n_max):
    """Taylor-Koeffizienten aₙ von 1/(1 + z²) um mitte, aus den Polen ±i: 1/(z − p) = −Σ (z − c)ⁿ/(p − c)^(n+1)."""
    n = np.arange(n_max)
    return (-1 / (1j - mitte) ** (n + 1) + 1 / (-1j - mitte) ** (n + 1)) / 2j


def taylor_sum(koeffizienten, mitte, z):
    """Teilsumme Σ aₙ (z − mitte)ⁿ."""
    return np.polyval(np.asarray(koeffizienten)[::-1], np.asarray(z, dtype=complex) - mitte)


def root_test(koeffizienten, von=60):
    """Konvergenzradius nach Cauchy-Hadamard, geschätzt als 1 / max |aₙ|^(1/n) über n ≥ von."""
    n = np.arange(von, len(koeffizienten))
    a = np.abs(np.asarray(koeffizienten)[von:])
    return float(1 / np.max(a ** (1.0 / n)))


def laurent_fft(f, mitte, radius, punkte=256):
    """Laurent-Koeffizienten aₙ, n von −punkte/2 bis punkte/2 − 1, aus den Werten von f auf dem Kreis |z − mitte| = radius:
    aₙ = (1/2π) ∫ f(mitte + r e^(it)) e^(−int) dt / rⁿ, die Fourier-Koeffizienten auf dem Kreis."""
    t = np.linspace(0.0, 2 * np.pi, punkte, endpoint=False)
    c = np.fft.fft(f(mitte + radius * np.exp(1j * t))) / punkte
    n = np.fft.fftfreq(punkte, 1.0 / punkte).astype(int)
    ordnung = np.argsort(n)
    return n[ordnung], c[ordnung] / radius ** n[ordnung].astype(float)


def two_poles(z):
    """Beispiel mit zwei Polen: 1/((z − 1)(z − 2)) = 1/(z − 2) − 1/(z − 1)."""
    return 1 / ((z - 1) * (z - 2))


def two_poles_laurent(n, radius):
    """Laurent-Koeffizienten von 1/((z − 1)(z − 2)) um 0 im Gebiet, das den Kreis |z| = radius enthält."""
    n = np.asarray(n)
    teil2 = np.where(n >= 0, -1 / 2.0 ** (n + 1.0), 0.0) if radius < 2 else np.where(n <= -1, 2.0 ** (-n - 1.0), 0.0)
    teil1 = np.where(n >= 0, 1.0, 0.0) if radius < 1 else np.where(n <= -1, -1.0, 0.0)
    return teil2 + teil1


def picard_points(wert, anzahl):
    """Lösungen von e^(1/z) = wert nahe 0: z_k = 1/(Log wert + 2πik) für k = 1 bis anzahl."""
    k = np.arange(1, anzahl + 1)
    return 1 / (np.log(complex(wert)) + 2j * np.pi * k)


def series_text(zentren=(0.0, 1.0), ring=1.5, wert=-2.0):
    """Fünf Zeilen: Konvergenzradius von 1/(1 + z²), Laurent-Koeffizienten aus der FFT, Arten der Singularität,
    Satz von Picard an e^(1/z)."""
    radien = [(c, root_test(lorentz_taylor(c, 121)), min(abs(c - 1j), abs(c + 1j))) for c in zentren]
    x = 1.5
    teil = [abs(taylor_sum(lorentz_taylor(0.0, n), 0.0, x) - 1 / (1 + x * x)) for n in (10, 20, 40)]
    n, a = laurent_fft(two_poles, 0.0, ring)
    innen = np.abs(n) <= 20
    abw = float(np.abs(a[innen] - two_poles_laurent(n[innen], ring)).max())
    n0, a0 = laurent_fft(lambda z: np.sin(z) / z, 0.0, 1.0)
    _, a1 = laurent_fft(lambda z: np.exp(z) / z ** 2, 0.0, 1.0)
    _, a2 = laurent_fft(lambda z: np.exp(1 / z), 0.0, 1.0)
    stelle = {k: i for i, k in enumerate(n0)}
    z_k = picard_points(wert, 1000)
    rest = float(np.abs(np.exp(1 / z_k[[0, 9, 99, 999]]) - wert).max())
    return "\n".join([
        "Konvergenzradius von 1/(1 + z²) nach dem Wurzelkriterium: " + ", ".join(
            f"um {de(c, 'g')}: {de(r, '.3f')} (Abstand zum Pol ±i: {de(d, '.3f')})" for c, r, d in radien) + ".",
        f"Auf der reellen Achse ist 1/(1 + x²) überall glatt, die Taylor-Reihe um 0 divergiert trotzdem für |x| > 1: bei x = {de(x, 'g')} "
        f"Fehler {', '.join(de(e, '.3g') for e in teil)} mit 10, 20, 40 Termen.",
        f"Laurent-Reihe von 1/((z − 1)(z − 2)) aus der FFT auf |z| = {de(ring, 'g')} (256 Punkte): a₋₁ = {de(a[n == -1][0].real, '.4f')}, "
        f"a₋₅ = {de(a[n == -5][0].real, '.4f')}, a₀ = {de(a[n == 0][0].real, '.4f')}, a₃ = {de(a[n == 3][0].real, '.4f')}; für |n| ≤ 20 "
        f"größte Abweichung von der Formel {klein(abw)}.",
        f"Singularität bei 0, FFT auf |z| = 1: sin z/z: alle |aₙ| mit n < 0 {klein(float(np.abs(a0[n0 < 0]).max()))} (hebbar); "
        f"e^z/z²: a₋₂ = {de(a1[stelle[-2]].real, '.4f')}, a₋₁ = {de(a1[stelle[-1]].real, '.4f')}, |a₋₃| {klein(abs(a1[stelle[-3]]))} (Pol 2. Ordnung); "
        f"e^(1/z): a₋₁ bis a₋₄ = {', '.join(de(a2[stelle[-k]].real, '.4f') for k in range(1, 5))} = 1/n! (wesentlich).",
        f"Picard: e^(1/z) = {de(wert, 'g')} an z_k = 1/(Log({de(wert, 'g')}) + 2πik); |z_k| für k = 1, 10, 100, 1000: "
        f"{', '.join(de(abs(z_k[i]), '.2e') for i in (0, 9, 99, 999))}, Abweichung von {de(wert, 'g')} höchstens {de(rest, '.0e')}.",
    ])


# ----- Schritt 6: Residuensatz (reelles Integral, Fourier-Transformation, Argumentprinzip) -----
def quartic_poles():
    """Die vier Pole von 1/(1 + z⁴), e^(iπ/4) · i^k."""
    return np.exp(1j * np.pi / 4) * 1j ** np.arange(4)


def quartic_residue(p):
    """Residuum von 1/(1 + z⁴) am einfachen Pol p: 1/(4p³) = −p/4."""
    return 1 / (4 * p ** 3)


def half_disk_parts(radius):
    """Die beiden Teile des Wegs um den oberen Halbkreis: ∫ von −R bis R auf der reellen Achse und ∫ über den Bogen."""
    f = lambda z: 1 / (1 + z ** 4)
    achse = quad(lambda x: 1 / (1 + x ** 4), -radius, radius, limit=200)[0]
    x, w = np.polynomial.legendre.leggauss(200)
    t = np.pi / 2 * (x + 1)                           # Gauß-Legendre auf [0, π]
    z = radius * np.exp(1j * t)
    bogen = complex(np.sum(w * f(z) * 1j * z) * np.pi / 2)
    return achse, bogen


def fourier_lorentz(k):
    """∫ cos(kx)/(1 + x²) dx über die ganze Achse, numerisch (QUADPACK mit Gewicht cos)."""
    if k == 0:
        return 2 * quad(lambda x: 1 / (1 + x * x), 0, np.inf)[0]
    return 2 * quad(lambda x: 1 / (1 + x * x), 0, np.inf, weight="cos", wvar=k)[0]


def argument_count(koeffizienten, radius, n=4000):
    """Argumentprinzip: ∮ p′/p dz / (2πi) auf |z| = radius zählt die Nullstellen des Polynoms im Kreis."""
    p = np.poly1d(koeffizienten)
    kreis = lambda t: radius * np.exp(1j * t)
    return loop_integral(lambda z: p.deriv()(z) / p(z), kreis, lambda t: 1j * kreis(t), n) / (2j * np.pi)


def polynomial_name(koeffizienten):
    """Polynom als Text, z. B. z⁵ − 3z + 1."""
    hoch = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
    grad_max = len(koeffizienten) - 1
    teile = []
    for i, c in enumerate(koeffizienten):
        g = grad_max - i
        if c == 0:
            continue
        zahl = "" if (abs(c) == 1 and g > 0) else de(abs(c), "g")
        teile.append(("−" if c < 0 else "+", zahl + ("" if g == 0 else "z" + ("" if g == 1 else str(g).translate(hoch)))))
    text = ("−" if teile[0][0] == "−" else "") + teile[0][1]
    return text + "".join(f" {s} {t}" for s, t in teile[1:])


def residue_text(radien=(0.8, 2.0, 10.0), wellen=(0.5, 1.0, 2.0), polynom=(1, 0, 0, 0, -3, 1)):
    """Fünf Zeilen: Residuen von 1/(1 + z⁴), das reelle Integral über den Halbkreis, Abschätzung des Bogens,
    Fourier-Transformation der Lorentz-Kurve, Nullstellen zählen mit dem Argumentprinzip."""
    oben = [p for p in quartic_poles() if p.imag > 0]
    summe = 2j * np.pi * sum(quartic_residue(p) for p in oben)
    exakt = quad(lambda x: 1 / (1 + x ** 4), -np.inf, np.inf)[0]
    teile = {r: half_disk_parts(r) for r in radien}
    wurzeln = np.roots(polynom)
    zaehl = {r: argument_count(polynom, r) for r in (1.0, 2.0)}
    return "\n".join([
        "Residuen von 1/(1 + z⁴) an den Polen der oberen Halbebene: " + ", ".join(
            f"Res bei {cde(p, '.4f')} = {cde(quartic_residue(p), '.4f')}" for p in oben)
        + f"; 2πi·Summe = {cde(summe, '.6f')}.",
        f"∫ dx/(1 + x⁴) über ℝ: numerisch {de(exakt, '.6f')}, π/√2 = {de(np.pi / np.sqrt(2), '.6f')}, aus den Residuen {de(summe.real, '.6f')}.",
        "Halbkreis mit Radius R: " + ", ".join(
            f"R = {de(r, 'g')}: Achse {de(a, '.4f')}, Bogen {de(b.real, '.4f')}" for r, (a, b) in teile.items())
        + f". Für R < 1 liegt kein Pol innen, die Summe ist 0; der Bogen ist höchstens πR/(R⁴ − 1) (R = 10: {de(np.pi * 10 / (1e4 - 1), '.1e')}).",
        "Fourier-Transformation ∫ cos(kx)/(1 + x²) dx = π e^(−|k|): " + ", ".join(
            f"k = {de(k, 'g')}: {de(fourier_lorentz(k), '.6f')} ({de(np.pi * np.exp(-abs(k)), '.6f')})" for k in wellen) + ".",
        f"Argumentprinzip für p = {polynomial_name(polynom)}: Nullstellen in |z| < 1: {de(zaehl[1.0].real, '.4f')}, in |z| < 2: "
        f"{de(zaehl[2.0].real, '.4f')}; np.roots gibt {int(np.sum(np.abs(wurzeln) < 1))} und {int(np.sum(np.abs(wurzeln) < 2))}.",
    ])
