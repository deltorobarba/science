"""Notebook functional: Variationsrechnung an vier Aufgaben.

Ein Funktional ordnet einer ganzen Funktion eine Zahl zu, J[y] = ∫ L(x, y, y′) dx. Gesucht ist die Funktion, an der
J stationär ist: Dort verschwindet die erste Variation für jede zulässige Richtung η, und daraus folgt die
Euler-Lagrange-Gleichung. Dieses Modul rechnet vier Aufgaben: die Brachistochrone (Fallzeit auf Gerade, Kreisbogen
und Zykloide, Variation um eine Kurve, Funktionalableitung als Gradient auf einem Streckenzug, Abstieg zur
Zykloide), das Prinzip der kleinsten Wirkung am Pendel (Wirkung einer Bahn, erste und zweite Variation, Energie als
Legendre-Transformierte, diskrete Euler-Lagrange-Gleichung), Extrema unter einer Nebenbedingung (Kettenlinie,
Kreisbogen größter Fläche, Dichte größter Entropie) und die Dirichlet-Energie auf dem Stab (Ritz-Verfahren mit
Sinus-Moden, Gradientenabstieg, natürliche Randbedingung). Schritte 4 bis 7 des Notebooks. Keine Daten von außen.
"""
import numpy as np
from scipy.integrate import trapezoid
from scipy.linalg import eigh_tridiagonal, solve_banded
from scipy.optimize import brentq, minimize

from brackets import de                              # aus dem Ordner des Notebooks lie
from diffeq import ROD_L, pendulum_exact_period, pendulum_rhs, reference, steps

G = 9.81                                             # Fallbeschleunigung in m/s²


def _klein(wert):
    """Kleine Abweichung als Text mit einer geltenden Stelle. Werte an der Rundungsgrenze hängen vom Rechner ab und
    erscheinen deshalb nur als Schranke."""
    return "unter 1e-12" if wert < 1e-12 else de(wert, ".0e")


# ----- Schritt 4: Brachistochrone (Funktional Fallzeit, Variation, Funktionalableitung, Beltrami-Identität) -----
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


# ----- Schritt 5: Prinzip der kleinsten Wirkung am Pendel (Wirkung, zweite Variation, Legendre, diskret) -----
def pendulum_path(theta0_grad, dauer, n=2000):
    """Bahn des ungedämpften Pendels aus der Ruhe bei theta0_grad über die Zeit dauer: Zeiten, Winkel θ und
    Geschwindigkeit θ̇ aus der ODE (Vergleichslösung, differential, Schritt 1)."""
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
    symplektischen Euler-Verfahrens (differential, Schritt 4)."""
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


# ----- Schritt 6: Extrema unter einer Nebenbedingung (Kettenlinie, größte Fläche, größte Entropie) -----
def curve_length(x, y):
    """Länge des Streckenzugs."""
    return float(np.sum(np.hypot(np.diff(x), np.diff(y))))


def chain_energy(x, y):
    """Potentielle Energie ∫ y ds einer Kette mit Gewicht 1 je Länge (g = 1)."""
    return float(np.sum(0.5 * (y[:-1] + y[1:]) * np.hypot(np.diff(x), np.diff(y))))


def enclosed_area(x, y):
    """Fläche ∫ y dx zwischen Kurve und Grundlinie."""
    return float(trapezoid(y, x))


def catenary(x, halb, laenge):
    """Kettenlinie y = a (cosh(x/a) − cosh(b/a)) der Länge laenge zwischen den Punkten (±b, 0), b = halb. Der
    Parameter a folgt aus 2a sinh(b/a) = Länge. Zurück: y und a."""
    a = brentq(lambda a: 2.0 * a * np.sinh(halb / a) - laenge, halb / 40.0, halb * 400.0)
    return a * (np.cosh(np.asarray(x) / a) - np.cosh(halb / a)), a


def circular_arc(x, halb, laenge):
    """Kreisbogen der Länge laenge über der Sehne von −b bis b: Radius r und halber Öffnungswinkel α aus
    sin α / α = 2b / Länge. Zurück: y und r."""
    alpha = brentq(lambda w: np.sin(w) / w - 2.0 * halb / laenge, 1e-6, np.pi / 2.0)
    r = halb / np.sin(alpha)
    return np.sqrt(r * r - np.asarray(x) ** 2) - r * np.cos(alpha), r


def scaled_shape(x, halb, laenge, form):
    """Parabel ('Parabel') oder Dreieck ('Dreieck') über der Strecke von −b bis b, die Höhe so gewählt, dass die
    Länge stimmt."""
    profil = 1.0 - (np.asarray(x) / halb) ** 2 if form == "Parabel" else 1.0 - np.abs(np.asarray(x)) / halb
    hoehe = brentq(lambda h: curve_length(x, h * profil) - laenge, 1e-6, laenge)
    return hoehe * profil


def constrained_polygon(halb, laenge, ziel, n=40):
    """Extremum unter Nebenbedingung auf einem Streckenzug mit n Abschnitten: Die Höhen der inneren Punkte sind die
    Variablen, die Länge ist fest. ziel = 'Energie' minimiert ∫ y ds (hängende Kette), ziel = 'Fläche' maximiert
    ∫ y dx. Start ist das Dreieck gleicher Länge (SLSQP)."""
    x = np.linspace(-halb, halb, n + 1)
    voll = lambda innen: np.concatenate([[0.0], innen, [0.0]])
    if ziel == "Energie":
        funktion = lambda innen: chain_energy(x, voll(innen))
        start = -scaled_shape(x, halb, laenge, "Dreieck")[1:-1]
    else:
        funktion = lambda innen: -enclosed_area(x, voll(innen))
        start = scaled_shape(x, halb, laenge, "Dreieck")[1:-1]
    lsg = minimize(funktion, start, method="SLSQP", options={"maxiter": 500, "ftol": 1e-12},
                   constraints=[{"type": "eq", "fun": lambda innen: curve_length(x, voll(innen)) - laenge}])
    return x, voll(lsg.x)


def densities(x, sigma=1.0):
    """Drei Dichten mit Mittelwert 0 und Varianz σ²: Gauß, Laplace (b = σ/√2) und Gleichverteilung (Breite σ√12)."""
    x = np.asarray(x, dtype=float)
    b, w = sigma / np.sqrt(2.0), sigma * np.sqrt(12.0)
    return {"Gauß": np.exp(-x * x / (2.0 * sigma ** 2)) / np.sqrt(2.0 * np.pi * sigma ** 2),
            "Laplace": np.exp(-np.abs(x) / b) / (2.0 * b),
            "Gleichverteilung": (np.abs(x) <= w / 2.0) / w}


def entropy(p, x):
    """Differentielle Entropie H[p] = −∫ p ln p dx (mit 0·ln 0 = 0)."""
    return float(-trapezoid(np.where(p > 0, p * np.log(np.where(p > 0, p, 1.0)), 0.0), x))


def entropy_formulas(sigma=1.0):
    """Die Entropien der drei Dichten in geschlossener Form."""
    return {"Gauß": 0.5 * np.log(2.0 * np.pi * np.e * sigma ** 2), "Laplace": 1.0 + np.log(np.sqrt(2.0) * sigma),
            "Gleichverteilung": np.log(np.sqrt(12.0) * sigma)}


def perturbed_entropy(eps, sigma=1.0):
    """Entropie der Dichte Gauß·(1 + ε·He₄(x/σ)) mit He₄(z) = z⁴ − 6z² + 3: Sie hat dieselbe Norm und dieselbe
    Varianz wie die Gauß-Dichte (He₄ steht senkrecht auf 1 und z²)."""
    x = np.linspace(-12.0 * sigma, 12.0 * sigma, 48001)
    z = x / sigma
    return entropy(densities(x, sigma)["Gauß"] * (1.0 + eps * (z ** 4 - 6.0 * z ** 2 + 3.0)), x)


def constraint_text(halb=1.0, laenge=2.6, sigma=1.0, punkte=40):
    """Vier Zeilen: Energie der Kette, Fläche unter der Kurve, Entropie der Dichten, die Multiplikatoren."""
    x = np.linspace(-halb, halb, 4001)
    kette, a = catenary(x, halb, laenge)
    bogen, r = circular_arc(x, halb, laenge)
    energien = {"Kettenlinie": chain_energy(x, kette), "Parabel": chain_energy(x, -scaled_shape(x, halb, laenge, "Parabel")),
                "Dreieck": chain_energy(x, -scaled_shape(x, halb, laenge, "Dreieck"))}
    flaechen = {"Kreisbogen": enclosed_area(x, bogen), "Parabel": enclosed_area(x, scaled_shape(x, halb, laenge, "Parabel")),
                "Dreieck": enclosed_area(x, scaled_shape(x, halb, laenge, "Dreieck"))}
    xe, ye = constrained_polygon(halb, laenge, "Energie", punkte)
    xf, yf = constrained_polygon(halb, laenge, "Fläche", punkte)
    formeln = entropy_formulas(sigma)
    gitter = np.linspace(-12.0 * sigma, 12.0 * sigma, 48001)
    zahlen = {name: entropy(p, gitter) for name, p in densities(gitter, sigma).items()}
    return "\n".join([
        f"Kette der Länge {de(laenge, 'g')} zwischen x = ±{de(halb, 'g')}, Energie ∫ y ds: "
        + ", ".join(f"{name} {de(e, '.4f')}" for name, e in energien.items())
        + f". Streckenzug mit {punkte + 1} Punkten, minimiert bei fester Länge: {de(chain_energy(xe, ye), '.4f')}, größter Abstand "
        f"zur Kettenlinie {de(float(np.abs(ye - catenary(xe, halb, laenge)[0]).max()), '.4f')}.",
        f"Kurve der Länge {de(laenge, 'g')} über derselben Strecke, Fläche ∫ y dx: "
        + ", ".join(f"{name} {de(f, '.4f')}" for name, f in flaechen.items())
        + f". Streckenzug maximiert: {de(enclosed_area(xf, yf), '.4f')}, größter Abstand zum Kreisbogen "
        f"{de(float(np.abs(yf - circular_arc(xf, halb, laenge)[0]).max()), '.4f')}.",
        f"Entropie −∫ p ln p dx bei Varianz σ² = {de(sigma ** 2, 'g')}: "
        + ", ".join(f"{name} {de(zahlen[name], '.4f')} (Formel {de(formeln[name], '.4f')})" for name in formeln)
        + f". Gauß·(1 + ε·He₄) mit ε = 0,05 und 0,1: {de(perturbed_entropy(0.05, sigma), '.4f')} und "
        f"{de(perturbed_entropy(0.1, sigma), '.4f')}.",
        f"Lagrange-Multiplikatoren: Kettenlinie y = a·cosh(x/a) − λ mit a = {de(a, '.4f')}, λ = {de(a * np.cosh(halb / a), '.4f')}; "
        f"Kreisbogen mit Radius r = λ = {de(r, '.4f')}; Gauß p ∝ e^(−λx²) mit λ = 1/(2σ²) = {de(0.5 / sigma ** 2, 'g')}.",
    ])


# ----- Schritt 7: Dirichlet-Energie auf dem Stab (Ritz-Verfahren, Gradientenabstieg, natürliche Randbedingung) -----
def source(x, kasten):
    """Quelle f = 1 zwischen a·L und b·L, sonst 0 (der Kasten aus Schritt 1 als Heizung)."""
    x = np.asarray(x, dtype=float)
    return ((x >= kasten[0] * ROD_L) & (x <= kasten[1] * ROD_L)).astype(float)


def poisson_fixed(x, kasten):
    """Lösung von −u″ = f mit u(0) = u(L) = 0 in geschlossener Form (im Kasten eine Parabel, außen Geraden)."""
    x = np.asarray(x, dtype=float)
    a, b, laenge = kasten[0] * ROD_L, kasten[1] * ROD_L, ROD_L
    links = x / laenge * (laenge * (b - a) - (b * b - a * a) / 2.0)
    rechts = (laenge - x) / laenge * (b * b - a * a) / 2.0
    innen = (laenge - x) * (x * x - a * a) / (2.0 * laenge) + x / laenge * (laenge * (b - x) - (b * b - x * x) / 2.0)
    return np.where(x <= a, links, np.where(x >= b, rechts, innen))


def dirichlet_energy(x, u, kasten):
    """Energie E[u] = ∫ (½ u′² − f u) dx einer Kurve auf dem Gitter x: Steigung je Abschnitt, ∫ f u als Integral
    von u über den Kasten."""
    innen = np.linspace(kasten[0] * ROD_L, kasten[1] * ROD_L, 2001)
    return float(np.sum(0.5 * np.diff(u) ** 2 / np.diff(x)) - trapezoid(np.interp(innen, x, u), innen))


def sine_modes(n_max, x):
    """Die ersten n_max Ansatzfunktionen eₙ = √(2/L) sin(nπx/L), n = 1, 2, …: Sie erfüllen u(0) = u(L) = 0."""
    n = np.arange(1, n_max + 1)[:, None]
    return np.sqrt(2.0 / ROD_L) * np.sin(n * np.pi * np.asarray(x)[None, :] / ROD_L)


def ritz(kasten, n_max):
    """Ritz-Verfahren mit dem Ansatz u = Σ cₙ eₙ: E(c) = ½ cᵀKc − bᵀc mit der Steifigkeitsmatrix Kₘₙ = ∫ eₘ′ eₙ′ dx
    und bₙ = ∫ f eₙ dx. Für die Sinus-Moden ist K diagonal mit λₙ = (nπ/L)². Zurück: λ, b und c = b/λ."""
    n = np.arange(1, n_max + 1)
    lam = (n * np.pi / ROD_L) ** 2
    b = np.sqrt(2.0 / ROD_L) * ROD_L / (n * np.pi) * (np.cos(n * np.pi * kasten[0]) - np.cos(n * np.pi * kasten[1]))
    return lam, b, b / lam


def ritz_energy(kasten, n_max):
    """Energie der Ritz-Näherung aus n_max Moden: E = −½ Σ bₙ²/λₙ."""
    lam, b, _ = ritz(kasten, n_max)
    return float(-0.5 * np.sum(b * b / lam))


def minimal_energy(kasten):
    """Kleinste Energie E[u*] = −½ ∫ f u* dx mit der Lösung u* bei festen Enden."""
    innen = np.linspace(kasten[0] * ROD_L, kasten[1] * ROD_L, 4001)
    return float(-0.5 * trapezoid(poisson_fixed(innen, kasten), innen))


def mode_energy(c1, c2, kasten):
    """Energie des Ansatzes u = c₁e₁ + c₂e₂ als Funktion der beiden Koeffizienten."""
    lam, b, _ = ritz(kasten, 2)
    return 0.5 * (lam[0] * c1 ** 2 + lam[1] * c2 ** 2) - b[0] * c1 - b[1] * c2


def gradient_flow(kasten, zeiten, n_max=2):
    """Gradientenfluss ċ = −∂E/∂c = −(λc − b) vom Start c = 0: cₙ(t) = (bₙ/λₙ)(1 − e^(−λₙ t)). Das ist die
    Wärmeleitungsgleichung ∂ₜu = u″ + f in den Koordinaten der Moden."""
    lam, _, c = ritz(kasten, n_max)
    return c[None, :] * (1.0 - np.exp(-np.outer(zeiten, lam)))


def gradient_descent(kasten, weite, schritte, n_max=2):
    """Gradientenabstieg c ← c − τ (λc − b) vom Start c = 0 mit Schrittweite τ: alle Zwischenstände."""
    lam, b, _ = ritz(kasten, n_max)
    c = np.zeros((schritte + 1, n_max))
    for k in range(schritte):
        c[k + 1] = c[k] - weite * (lam * c[k] - b)
    return c


def _hat_integral(x, mitte, h):
    """Stammfunktion der Hutfunktion φ(x) = max(0, 1 − |x − mitte|/h)."""
    t = np.clip((x - mitte) / h, -1.0, 1.0)
    return h * np.where(t <= 0.0, 0.5 * (t + 1.0) ** 2, 1.0 - 0.5 * (1.0 - t) ** 2)


def grid_descent(kasten, n=50, faktor=0.9, schritte=4000):
    """Gradientenabstieg auf dem Gitter: u ← u + τ (u″ + f) mit τ = faktor · h²/2, Start u = 0, feste Enden. Das
    ist das explizite Euler-Verfahren für die Wärmeleitungsgleichung mit Quelle. Zurück: x und u."""
    x = np.linspace(0.0, ROD_L, n + 1)
    h = ROD_L / n
    f, u = source(x, kasten), np.zeros(n + 1)
    for _ in range(schritte):
        u[1:-1] += faktor * 0.5 * (u[2:] - 2.0 * u[1:-1] + u[:-2] + h * h * f[1:-1])
    return x, u


def grid_minimum(kasten, n=50, frei=False):
    """Minimum der Energie auf einem Gitter mit n Abschnitten und stückweise linearem Ansatz (Hutfunktionen): Das
    Gleichungssystem K u = b hat die Matrix (−1, 2, −1)/h aus Schritt 2. u(0) = 0 ist vorgegeben; bei frei = True
    ist der Wert am rechten Ende eine Variable wie alle anderen, sonst u(L) = 0."""
    x = np.linspace(0.0, ROD_L, n + 1)
    h = ROD_L / n
    last = _hat_integral(kasten[1] * ROD_L, x[1:], h) - _hat_integral(kasten[0] * ROD_L, x[1:], h)      # bᵢ = ∫ f φᵢ dx
    m = n if frei else n - 1
    band = np.zeros((3, m))
    band[0, 1:] = band[2, :-1] = -1.0 / h
    band[1] = 2.0 / h
    if frei:
        band[1, -1] = 1.0 / h
    u = np.zeros(n + 1)
    u[1:m + 1] = solve_banded((1, 1), band, last[:m])
    return x, u


def energy_text(kasten=(0.3, 0.6), weite=0.45, schritte=30, zellen=50):
    """Fünf Zeilen: Energie der Ritz-Näherungen, schwache Form, Gradientenabstieg mit zwei Schrittweiten, Grenze der
    Schrittweite auf einem Gitter, natürliche Randbedingung."""
    e_min = minimal_energy(kasten)
    x = np.linspace(0.0, ROD_L, 20001)
    u = poisson_fixed(x, kasten)
    lam, b, _ = ritz(kasten, 8)
    steigung = np.gradient(u, x)
    moden = sine_modes(8, x)
    schwach = max(abs(float(trapezoid(steigung * np.gradient(moden[k], x), x)) - b[k]) for k in range(8))
    grenze = 2.0 / lam[1]
    luecke = lambda c: float(mode_energy(c[-1, 0], c[-1, 1], kasten) - ritz_energy(kasten, 2))
    gut, schlecht = gradient_descent(kasten, weite, schritte), gradient_descent(kasten, 1.1 * grenze, schritte)
    h = ROD_L / zellen
    xg, fest = grid_minimum(kasten, zellen)
    _, frei = grid_minimum(kasten, zellen, frei=True)
    return "\n".join([
        f"Quelle f = 1 von {de(kasten[0], 'g')}·L bis {de(kasten[1], 'g')}·L, feste Enden: kleinste Energie E[u*] = {de(e_min, '.5f')}. "
        "Ritz-Näherung aus N Sinus-Moden: " + ", ".join(f"{de(ritz_energy(kasten, n), '.5f')} (N = {n})" for n in (1, 2, 8, 64)) + ".",
        f"Schwache Form ∫ u′ v′ dx = ∫ f v dx an u* mit v = e₁ bis e₈: größte Abweichung {de(schwach, '.0e')}.",
        f"Abstieg in (c₁, c₂) mit Schrittweite τ = {de(weite, 'g')} (Grenze 2/λ₂ = {de(grenze, 'g')}): E − E_min nach {schritte} Schritten "
        f"{de(luecke(gut), '.0e')}; mit τ = {de(1.1 * grenze, 'g')}: {de(luecke(schlecht), '.2f')}.",
        f"Gitter mit {zellen} Abschnitten: größter Eigenwert 4/h² = {de(4.0 / h ** 2, '.0f')}, Grenze der Schrittweite h²/2 = "
        f"{de(h * h / 2.0, '.4f')}. 4000 Schritte mit dem 0,9-Fachen: E = {de(dirichlet_energy(*grid_descent(kasten, zellen, 0.9), kasten), '.4f')}; "
        f"60 Schritte mit dem 1,1-Fachen: E = {de(dirichlet_energy(*grid_descent(kasten, zellen, 1.1, 60), kasten), '.0f')}.",
        f"Rechtes Ende frei: Steigung am Ende {_klein(abs(float(frei[-1] - frei[-2]) / h))}, u(L) = {de(float(frei[-1]), '.4f')} "
        f"(Formel (b² − a²)/2 = {de((kasten[1] ** 2 - kasten[0] ** 2) * ROD_L ** 2 / 2.0, '.4f')}); Energie {de(dirichlet_energy(xg, frei, kasten), '.4f')} "
        f"statt {de(dirichlet_energy(xg, fest, kasten), '.4f')} bei festen Enden.",
    ])
