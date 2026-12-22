"""Notebook analysis: Variationsrechnung an zwei Aufgaben.

Ein Funktional ordnet einer ganzen Funktion eine Zahl zu, J[y] = ∫ L(x, y, y′) dx. Gesucht ist die Funktion, an der
J stationär ist: Dort verschwindet die erste Variation für jede zulässige Richtung η, und daraus folgt die
Euler-Lagrange-Gleichung. Dieses Modul rechnet zwei Aufgaben: die Brachistochrone (Fallzeit auf Gerade, Kreisbogen
und Zykloide, Variation um eine Kurve, Funktionalableitung als Gradient auf einem Streckenzug, Abstieg zur
Zykloide) und das Prinzip der kleinsten Wirkung am Pendel (Wirkung einer Bahn, erste und zweite Variation, Energie
als Legendre-Transformierte, diskrete Euler-Lagrange-Gleichung). Schritte 10 und 11 des Notebooks. Keine Daten von
außen.
"""
import numpy as np
from scipy.linalg import eigh_tridiagonal, solve_banded
from scipy.optimize import brentq, minimize

from brackets import de                              # aus dem Ordner des Notebooks quotients
from diffeq import pendulum_exact_period, pendulum_rhs, reference, steps

G = 9.81                                             # Fallbeschleunigung in m/s²


def _klein(wert):
    """Kleine Abweichung als Text mit einer geltenden Stelle. Werte an der Rundungsgrenze hängen vom Rechner ab und
    erscheinen deshalb nur als Schranke."""
    return "unter 1e-12" if wert < 1e-12 else de(wert, ".0e")


# ----- Schritt 10: Brachistochrone (Funktional Fallzeit, Variation, Funktionalableitung, Beltrami-Identität) -----
def cycloid(ziel, n=400):
    """Zykloide x = R(φ − sin φ), y = R(1 − cos φ) vom Ursprung zum Punkt ziel = (X, Y), y nach unten gemessen:
    Radius R, Endwinkel φ₁ und n + 1 Punkte zu gleichmäßig verteilten Winkeln (am Start dicht)."""
    x_ziel, y_ziel = ziel
    phi1 = brentq(lambda p: (p - np.sin(p)) / (1.0 - np.cos(p)) - x_ziel / y_ziel, 1e-6, 2.0 * np.pi - 1e-6)
    radius = y_ziel / (1.0 - np.cos(phi1))
    phi = np.linspace(0.0, phi1, n + 1)
    return radius, phi1, radius * (phi - np.sin(phi)), radius * (1.0 - np.cos(phi))


def line(x, ziel):
    """Gerade vom Ursprung zum Ziel."""
    return ziel[1] * np.asarray(x, dtype=float) / ziel[0]


def circle_arc(x, ziel):
    """Kreisbogen durch Ursprung und Ziel mit senkrechter Tangente am Start (Mittelpunkt auf der Höhe des Starts)."""
    mitte = (ziel[0] ** 2 + ziel[1] ** 2) / (2.0 * ziel[0])
    return np.sqrt(np.maximum(mitte ** 2 - (np.asarray(x, dtype=float) - mitte) ** 2, 0.0))


def bump(x, ziel):
    """Zulässige Richtung η(x) = sin(πx/X): Sie verschwindet an beiden Enden."""
    return np.sin(np.pi * np.asarray(x, dtype=float) / ziel[0])


def fall_time(x, y):
    """Fallzeit T[y] aus der Ruhe im Ursprung auf dem Streckenzug durch die Punkte (x, y), ohne Reibung. Aus der
    Energie folgt v = √(2gy); auf jeder Strecke ist die Beschleunigung konstant, also Zeit = Länge durch den
    Mittelwert der Geschwindigkeiten an ihren Enden."""
    v = np.sqrt(2.0 * G * y)
    return float(np.sum(2.0 * np.hypot(np.diff(x), np.diff(y)) / (v[:-1] + v[1:])))


def fall_time_gradient(x, y):
    """Ableitungen ∂T/∂yᵢ der Fallzeit nach den Höhen der inneren Punkte des Streckenzugs."""
    v = np.sqrt(2.0 * G * y)
    d = np.hypot(np.diff(x), np.diff(y))
    summe = v[:-1] + v[1:]
    steigung = 2.0 * np.diff(y) / (d * summe)        # Anteil der Streckenlänge, je Strecke
    tempo = 2.0 * d / summe ** 2                     # Anteil der Geschwindigkeit, je Strecke
    return steigung[:-1] - steigung[1:] - (tempo[:-1] + tempo[1:]) * G / v[1:-1]


def functional_derivative(x, y):
    """Funktionalableitung δT/δy an den inneren Punkten: Gradient des Streckenzugs, geteilt durch die Breite, die zu
    jedem Punkt gehört. So wird aus Σ (∂T/∂yᵢ) ηᵢ das Integral ∫ (δT/δy) η dx."""
    return fall_time_gradient(x, y) / (0.5 * (x[2:] - x[:-2]))


def first_variation(x, y, ziel, eps=1e-4):
    """Erste Variation in Richtung η = sin(πx/X) auf zwei Wegen: als Summe Σ (∂T/∂yᵢ) ηᵢ und als Differenzenquotient
    (T[y + εη] − T[y − εη]) / (2ε)."""
    eta = bump(x, ziel)
    summe = float(np.sum(fall_time_gradient(x, y) * eta[1:-1]))
    quotient = (fall_time(x, y + eps * eta) - fall_time(x, y - eps * eta)) / (2.0 * eps)
    return summe, quotient


def variation_curve(x, y, ziel, eps):
    """Fallzeit T[y + εη] für die Werte ε in eps."""
    eta = bump(x, ziel)
    return np.array([fall_time(x, y + e * eta) for e in eps])


def beltrami(x, y):
    """Die Größe y·(1 + y′²) an den inneren Punkten, y′ aus zentralen Differenzen. Hängt L nicht von x ab, ist
    L − y′ ∂L/∂y′ auf der Extremalen konstant (Beltrami-Identität); für die Fallzeit heißt das y·(1 + y′²) = 2R."""
    return x[1:-1], y[1:-1] * (1.0 + ((y[2:] - y[:-2]) / (x[2:] - x[:-2])) ** 2)


def descent(ziel, n=40):
    """Abstieg im Raum der Streckenzüge: Die Höhen der n − 1 inneren Punkte sind die Variablen, Start ist die Gerade,
    minimiert wird die Fallzeit mit ihrem Gradienten (L-BFGS). Zurück: x, y und die Zahl der Iterationen."""
    _, _, x, _ = cycloid(ziel, n)

    def zeit(innen):
        y = np.concatenate([[0.0], innen, [ziel[1]]])
        return fall_time(x, y), fall_time_gradient(x, y)

    lsg = minimize(zeit, line(x, ziel)[1:-1], jac=True, method="L-BFGS-B", bounds=[(1e-9, None)] * (n - 1),
                   options={"maxiter": 5000, "ftol": 1e-15, "gtol": 1e-10})
    return x, np.concatenate([[0.0], lsg.x, [ziel[1]]]), int(lsg.nit)


def brachistochrone_text(ziel=(2.0, 1.0), punkte=40):
    """Fünf Zeilen: Fallzeiten der drei Kurven, erste Variation an Gerade und Zykloide, Beltrami-Größe, Abstieg von
    der Geraden aus, Länge der Kurven."""
    radius, phi1, x, y_zyk = cycloid(ziel, 4000)
    kurven = {"Gerade": line(x, ziel), "Kreisbogen": circle_arc(x, ziel), "Zykloide": y_zyk}
    zeiten = {name: fall_time(x, y) for name, y in kurven.items()}
    formel_gerade = np.sqrt(2.0 * (ziel[0] ** 2 + ziel[1] ** 2) / (G * ziel[1]))
    formel_zyk = phi1 * np.sqrt(radius / G)
    var_gerade, quot_gerade = first_variation(x, kurven["Gerade"], ziel)
    var_zyk, _ = first_variation(x, y_zyk, ziel)
    stelle, groesse = beltrami(x, y_zyk)
    groesse = groesse[stelle >= 0.05 * ziel[0]]          # am Start ist die Tangente senkrecht, dort taugen Differenzen nicht
    xa, ya, schritte = descent(ziel, punkte)
    _, _, _, y_ziel = cycloid(ziel, punkte)
    laenge = lambda y: float(np.sum(np.hypot(np.diff(x), np.diff(y))))
    return "\n".join([
        f"Fallzeit von (0, 0) nach ({de(ziel[0], 'g')} m, {de(ziel[1], 'g')} m tiefer): "
        + ", ".join(f"{name} {de(t, '.4f')} s" for name, t in zeiten.items())
        + f". Formeln: Gerade √(2(X² + Y²)/(gY)) = {de(formel_gerade, '.4f')} s, Zykloide φ₁·√(R/g) = {de(formel_zyk, '.4f')} s "
        f"mit R = {de(radius, '.4f')} m, φ₁ = {de(np.degrees(phi1), '.1f')}°.",
        f"Erste Variation in Richtung η = sin(πx/X): Gerade {de(var_gerade, '.4f')} s/m als Summe Σ (∂T/∂yᵢ) ηᵢ, "
        f"{de(quot_gerade, '.4f')} s/m als Differenzenquotient; Zykloide {de(abs(var_zyk), '.4f')} s/m.",
        f"Beltrami: y·(1 + y′²) liegt auf der Zykloide ab x = {de(0.05 * ziel[0], 'g')} m zwischen {de(groesse.min(), '.4f')} und {de(groesse.max(), '.4f')} m "
        f"(2R = {de(2 * radius, '.4f')} m), auf der Geraden zwischen 0 und "
        f"{de(ziel[1] * (1 + (ziel[1] / ziel[0]) ** 2), '.3f')} m.",
        f"Abstieg von der Geraden aus (Streckenzug mit {punkte + 1} Punkten, {schritte} Iterationen): Fallzeit "
        f"{de(fall_time(xa, ya), '.4f')} s, größter Abstand zur Zykloide {de(float(np.abs(ya - y_ziel).max()), '.4f')} m.",
        "Länge: " + ", ".join(f"{name} {de(laenge(y), '.3f')} m" for name, y in kurven.items())
        + ". Die schnellste Kurve ist nicht die kürzeste.",
    ])


# ----- Schritt 11: Prinzip der kleinsten Wirkung am Pendel (Wirkung, zweite Variation, Legendre, diskret) -----
def pendulum_path(theta0_grad, dauer, n=2000):
    """Bahn des ungedämpften Pendels aus der Ruhe bei theta0_grad über die Zeit dauer: Zeiten, Winkel θ und
    Geschwindigkeit θ̇ aus der ODE (Vergleichslösung, Schritt 1)."""
    ts = np.linspace(0.0, dauer, n + 1)
    ys = reference(pendulum_rhs, (np.radians(theta0_grad), 0.0), ts)
    return ts, ys[:, 0], ys[:, 1]


def action(ts, theta):
    """Wirkung S[θ] = ∫ L dt mit L = ½ θ̇² − (1 − cos θ) für einen Streckenzug θ(t): Geschwindigkeit je Abschnitt,
    Potential mit der Trapezregel."""
    h = np.diff(ts)
    pot = 1.0 - np.cos(theta)
    return float(np.sum(h * (0.5 * (np.diff(theta) / h) ** 2 - 0.5 * (pot[:-1] + pot[1:]))))


def mode(ts, n):
    """Zulässige Richtung ηₙ(t) = sin(nπt/T): Sie verschwindet am Anfang und am Ende."""
    return np.sin(n * np.pi * (ts - ts[0]) / (ts[-1] - ts[0]))


def action_curve(ts, theta, n, eps):
    """Wirkung S[θ + ε ηₙ] für die Werte ε in eps."""
    return np.array([action(ts, theta + e * mode(ts, n)) for e in eps])


def jacobi_spectrum(ts, theta, anzahl=2):
    """Kleinste Eigenwerte des Operators −d²/dt² − cos θ(t) mit η = 0 an beiden Enden. Er ist die zweite Variation:
    δ²S[η] = ∫ (η̇² − cos θ · η²) dt. Sind alle Eigenwerte positiv, ist die Bahn ein Minimum der Wirkung."""
    h = ts[1] - ts[0]
    werte = eigh_tridiagonal(2.0 / h ** 2 - np.cos(theta[1:-1]), -np.ones(len(ts) - 3) / h ** 2,
                             select="i", select_range=(0, anzahl - 1), eigvals_only=True)
    return werte


def minimal_path(theta_a, theta_b, dauer, n=200, runden=30):
    """Bahn zwischen zwei festen Endpunkten aus der Wirkung allein: Newton-Verfahren auf dem Gradienten der
    diskreten Wirkung, Start ist die Gerade zwischen den Endpunkten. Der Gradient ist die diskrete
    Euler-Lagrange-Gleichung −(θₖ₊₁ − 2θₖ + θₖ₋₁)/h − h sin θₖ = 0."""
    ts = np.linspace(0.0, dauer, n + 1)
    h = dauer / n
    theta = np.linspace(theta_a, theta_b, n + 1)
    for _ in range(runden):
        grad = -(theta[2:] - 2.0 * theta[1:-1] + theta[:-2]) / h - h * np.sin(theta[1:-1])
        band = np.zeros((3, n - 1))
        band[0, 1:] = band[2, :-1] = -1.0 / h
        band[1] = 2.0 / h - h * np.cos(theta[1:-1])
        schritt = solve_banded((1, 1), band, grad)
        theta[1:-1] -= schritt
        if np.abs(schritt).max() < 1e-13:
            break
    return ts, theta


def path_energies(theta, omega):
    """Kinetische Energie, Potential, Lagrange-Funktion L = T − V und Hamilton-Funktion H = p θ̇ − L = T + V mit
    dem Impuls p = ∂L/∂θ̇ = θ̇ (Legendre-Transformation)."""
    kin, pot = 0.5 * omega ** 2, 1.0 - np.cos(theta)
    return kin, pot, kin - pot, omega * omega - (kin - pot)


def discrete_residual(theta0_grad, h=0.05, n=400):
    """Größter Rest der diskreten Euler-Lagrange-Gleichung θₖ₊₁ − 2θₖ + θₖ₋₁ + h² sin θₖ = 0 auf der Bahn des
    symplektischen Euler-Verfahrens (diffeq.py)."""
    theta = steps("symplektischer Euler", np.array([np.radians(theta0_grad), 0.0]), h, n)[:, 0]
    return float(np.abs(theta[2:] - 2.0 * theta[1:-1] + theta[:-2] + h * h * np.sin(theta[1:-1])).max())


def action_text(theta0_grad=60, t_kurz=2.0, t_lang=5.0, eps=0.3):
    """Fünf Zeilen: Wirkung der Bahn und variierter Bahnen, Bahn aus der Wirkung allein, zweite Variation vor und
    nach dem konjugierten Punkt, Legendre-Transformation, diskrete Euler-Lagrange-Gleichung."""
    ts, theta, omega = pendulum_path(theta0_grad, t_kurz)
    s0 = action(ts, theta)
    variiert = [action(ts, theta + e * mode(ts, n)) for n in (1, 2) for e in (-eps, eps)]
    steigung = (action(ts, theta + 1e-4 * mode(ts, 1)) - action(ts, theta - 1e-4 * mode(ts, 1))) / 2e-4
    tm, minimal = minimal_path(theta[0], theta[-1], t_kurz)
    abstand = float(np.abs(minimal - np.interp(tm, ts, theta)).max())
    halb = pendulum_exact_period(theta0_grad) / 2.0
    tl, theta_l, _ = pendulum_path(theta0_grad, t_lang)
    ew_kurz, ew_lang = jacobi_spectrum(ts, theta), jacobi_spectrum(tl, theta_l)
    lang = [action(tl, theta_l + eps * mode(tl, n)) - action(tl, theta_l) for n in (1, 2)]
    _, _, lagrange, hamilton = path_energies(theta, omega)
    return "\n".join([
        f"Pendel aus der Ruhe bei {theta0_grad}°, Dauer T = {de(t_kurz, 'g')}: Wirkung S = {de(s0, '.4f')}. Variierte Bahnen "
        f"θ + ε·sin(nπt/T) mit ε = ±{de(eps, 'g')}, n = 1 und 2: S = {de(min(variiert), '.4f')} bis {de(max(variiert), '.4f')}. "
        f"Steigung dS/dε bei ε = 0: {_klein(abs(steigung))}.",
        f"Bahn aus der Wirkung allein (Newton-Verfahren, Start: Gerade zwischen den Endpunkten): größter Abstand zur "
        f"Lösung der ODE {de(abstand, '.0e')} rad.",
        f"Zweite Variation: kleinster Eigenwert von −d²/dt² − cos θ(t) bei T = {de(t_kurz, 'g')}: {de(ew_kurz[0], '+.3f')} "
        f"(Minimum); bei T = {de(t_lang, 'g')}: {de(ew_lang[0], '+.3f')}, der zweite {de(ew_lang[1], '+.3f')} (Sattel: S ändert sich "
        f"mit ε = {de(eps, 'g')} um {de(lang[0], '+.4f')} für n = 1 und um {de(lang[1], '+.4f')} für n = 2). Konjugierter Punkt bei der "
        f"halben Periode t = {de(halb, '.3f')}.",
        f"Legendre-Transformation: p = ∂L/∂θ̇ = θ̇, H = p·θ̇ − L = {de(hamilton[0], '.4f')}, größte Abweichung auf der Bahn "
        f"{de(float(np.abs(hamilton - hamilton[0]).max()), '.0e')}. L schwankt zwischen {de(lagrange.min(), '.3f')} und "
        f"{de(lagrange.max(), '.3f')}.",
        f"Diskrete Euler-Lagrange-Gleichung auf der Bahn des symplektischen Euler-Verfahrens (h = 0,05): größter Rest "
        f"{_klein(discrete_residual(theta0_grad))}.",
    ])
