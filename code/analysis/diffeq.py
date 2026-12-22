"""Notebook analysis: Gewöhnliche (ODE) und partielle (PDE) Differentialgleichungen als Flüsse.

Eine ODE y'(t) = f(y) bewegt einen Zustand in einem endlichdimensionalen Phasenraum entlang eines Vektorfelds; für
lineare Gleichungen y' = Ay ist der Fluss direkt das Matrixexponential e^(tA) (Notebook quotients). Dieses Modul
rechnet am nichtlinearen Pendel (ungedämpft und gedämpft) im Phasenraum (θ, ω): die Lösung zu einem Anfangswert, die
Jacobi-Matrix und ihre Eigenwerte an den Ruhelagen und drei Schrittverfahren (Euler, symplektischer Euler, RK4).
Dazu der Grenzzyklus des Van-der-Pol-Oszillators und zwei benachbarte Lösungen des Lorenz-Systems. Die Vektoranalysis
kommt mit den drei Differentialoperatoren Gradient, Divergenz und Rotation dazu: an einem Skalarfeld, an Quelle und
Wirbel. Eine PDE ∂u/∂t = L u bewegt stattdessen eine ganze Funktion u(t, x). Für die Wärmeleitung auf einem Stab
[0, L] mit isolierten Enden rechnet das Modul die Lösung zu einer Anfangskurve als Summe von Moden.
Schritte 1 bis 6 des Notebooks; ROD_L braucht auch hilbert.py, das Pendel und die Schrittverfahren auch variation.py.
Keine Daten von außen.
"""
import functools

import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import expm
from scipy.special import ellipk

from brackets import de                              # aus dem Ordner des Notebooks quotients


# ----- Schritte 1 und 2: ODEs am Pendel θ'' = −(g/L) sin θ − μ θ' (Zustand, Linearisierung, Schrittverfahren) -----
def rk4(rhs, y0, ts):
    """Klassisches Runge-Kutta-Verfahren 4. Ordnung für y'(t) = rhs(y) auf dem Zeitgitter ts."""
    ys = np.empty((len(ts), len(y0)), dtype=float)
    ys[0] = np.asarray(y0, dtype=float)
    for k in range(len(ts) - 1):
        h, y = ts[k + 1] - ts[k], ys[k]
        k1 = rhs(y)
        k2 = rhs(y + 0.5 * h * k1)
        k3 = rhs(y + 0.5 * h * k2)
        k4 = rhs(y + h * k3)
        ys[k + 1] = y + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
    return ys


def reference(rhs, y0, ts):
    """Vergleichslösung von y' = rhs(y) zu den Zeiten ts: Verfahren 8. Ordnung mit Fehlersteuerung (scipy, DOP853)."""
    lsg = solve_ivp(lambda _, y: rhs(y), (ts[0], ts[-1]), np.asarray(y0, dtype=float), method="DOP853", t_eval=ts,
                    rtol=1e-12, atol=1e-13)
    return lsg.y.T


def pendulum_rhs(y, mu=0.0, omega0_sq=1.0):
    """Zustandsvektor y = (θ, ω) mit θ' = ω, ω' = −(g/L) sin θ − μ ω."""
    return np.array([y[1], -omega0_sq * np.sin(y[0]) - mu * y[1]])


def pendulum_period(theta0_grad, n_steps=2000):
    """Numerische Schwingungsdauer des ungedämpften Pendels bei Startwinkel theta0_grad (mit g/L = 1)."""
    th0 = np.radians(theta0_grad)
    ts = np.linspace(0.0, 20.0, n_steps + 1)
    ys = rk4(lambda y: pendulum_rhs(y, mu=0.0), (th0, 0.0), ts)
    idx = np.where((ys[:-1, 0] > 0) & (ys[1:, 0] <= 0))[0][0]
    t_viertel = ts[idx] + (ts[idx + 1] - ts[idx]) * ys[idx, 0] / (ys[idx, 0] - ys[idx + 1, 0])
    return 4.0 * float(t_viertel)


def pendulum_exact_period(theta0_grad):
    """Schwingungsdauer des ungedämpften Pendels (g/L = 1) als vollständiges elliptisches Integral 4·K(sin(θ₀/2))."""
    return 4.0 * float(ellipk(np.sin(np.radians(theta0_grad) / 2.0) ** 2))


def pendulum_energy(ys):
    """Mechanische Energie E = ω²/2 + (1 − cos θ) des ungedämpften Pendels (g/L = 1)."""
    return 0.5 * ys[:, 1] ** 2 + (1.0 - np.cos(ys[:, 0]))


def pendulum_orbit(y0, t_end, mu=0.0, n=4000):
    """Lösung zum Anfangswert y0 = (θ, ω) bis t_end mit n RK4-Schritten: Zeiten und Zustände."""
    ts = np.linspace(0.0, t_end, n + 1)
    return ts, rk4(lambda y: pendulum_rhs(y, mu=mu), y0, ts)


def pendulum_states(theta0_grad, anteil=0.37):
    """Vier Zustände einer ungedämpften Schwingung mit Anfangswert (θ₀, 0), θ₀ unter 180°: 1 der Anfangswert, 2 der
    erste Durchgang durch anteil·θ₀, 3 und 4 eine halbe Periode nach 1 und 2. Gibt die Periode, die vier Zeiten, die
    vier Zustände und die Lösung über zwei Perioden zurück."""
    periode = pendulum_period(theta0_grad)
    ts, ys = pendulum_orbit((np.radians(theta0_grad), 0.0), 2.0 * periode)
    t_zwei = ts[np.argmax(ys[:, 0] < anteil * np.radians(theta0_grad))]
    zeiten = np.array([0.0, t_zwei, 0.5 * periode, t_zwei + 0.5 * periode])
    zustaende = np.array([ys[int(np.argmin(np.abs(ts - t)))] for t in zeiten]) + 0.0
    return periode, zeiten, zustaende, ts, ys


def state_text(theta0_grad=150):
    """Anfangswert, Periode und Energie der ungedämpften Lösung und die vier Zustände, die das Bild markiert."""
    periode, zeiten, zustaende, _, ys = pendulum_states(theta0_grad)
    energie = pendulum_energy(ys)
    liste = "; ".join(f"{k}: ({de(np.degrees(th), '.0f')}°, {de(round(om, 2) + 0.0, '.2f')}) bei t = {de(t, '.2f')} s"
                      for k, (t, (th, om)) in enumerate(zip(zeiten, zustaende), start=1))
    return (f"Anfangswert (θ, ω) = ({de(theta0_grad, 'g')}°, 0), ohne Dämpfung: Periode {de(periode, '.3f')} s. "
            f"Energie E = ω²/2 + 1 − cos θ = {de(energie[0], '.3f')} (Separatrix bei E = 2), über zwei Perioden erhalten "
            f"bis auf {de(np.abs(energie - energie[0]).max(), '.1e')}.\n"
            f"Zustände (θ, ω) im Bild: {liste}.")


def pendulum_jacobian(theta, mu=0.0):
    """Jacobi-Matrix des Vektorfelds f(θ, ω) = (ω, −sin θ − μω) an der Stelle (θ, 0): J = [[0, 1], [−cos θ, −μ]]."""
    return np.array([[0.0, 1.0], [-np.cos(theta), -mu]])


def fixed_point_type(mat):
    """Typ einer Ruhelage aus Spur und Determinante der Jacobi-Matrix (2 × 2)."""
    spur, det = np.trace(mat), np.linalg.det(mat)
    if det < 0:
        return "Sattel"
    if spur ** 2 < 4.0 * det:
        return "Zentrum" if abs(spur) < 1e-12 else "Spirale nach innen" if spur < 0 else "Spirale nach außen"
    return "Knoten, stabil" if spur < 0 else "Knoten, instabil"


def eigen_text(mat):
    """Die beiden Eigenwerte einer 2 × 2-Matrix als Text: komplexes Paar oder zwei reelle Zahlen."""
    lam = np.linalg.eigvals(mat)
    if abs(lam[0].imag) > 1e-12:
        re, im = lam[0].real, abs(lam[0].imag)
        return f"λ = ± {de(im, '.3f')} i" if abs(re) < 1e-12 else f"λ = {de(re, '.3f')} ± {de(im, '.3f')} i"
    lam = sorted(lam.real, reverse=True)
    return f"λ = {de(lam[0], '.3f')} und {de(lam[1], '.3f')}"


def linear_text(mu=0.25, klein_grad=20, gross_grad=150):
    """Jacobi-Matrix, Eigenwerte und Typ beider Ruhelagen; Periode des Pendels gegen die lineare Näherung."""
    zeilen = []
    for name, theta in (("unten (0, 0)", 0.0), ("oben (π, 0)", np.pi)):
        mat = pendulum_jacobian(theta, mu)
        zeilen.append(f"Ruhelage {name}: J = [[0, 1], [{de(mat[1, 0], 'g')}, {de(mat[1, 1] + 0.0, 'g')}]], Spur {de(np.trace(mat), 'g')}, "
                      f"det {de(np.linalg.det(mat), '.3g')}, {eigen_text(mat)}: {fixed_point_type(mat)}.")
    t_lin = 2.0 * np.pi
    teile, abweichung = [], 0.0
    for grad in (klein_grad, gross_grad):
        t_num = pendulum_period(grad)
        abweichung = max(abweichung, abs(t_num - pendulum_exact_period(grad)))
        mehr = 100.0 * (t_num / t_lin - 1.0)
        teile.append(f"bei {de(grad, 'g')}° {de(t_num, '.3f')} s (+{de(mehr, '.2f' if mehr < 10 else '.1f')} %)")
    zeilen.append(f"Periode ohne Dämpfung: linear 2π = {de(t_lin, '.3f')} s für jeden Winkel; Pendel {', '.join(teile)}. "
                  f"RK4 und 4·K(sin(θ₀/2)) unterscheiden sich um höchstens {de(abweichung, '.0e')} s.")
    return "\n".join(zeilen)


def polygon_area(xs, ys):
    """Fläche eines geschlossenen Polygons (Gaußsche Trapezformel)."""
    return 0.5 * abs(np.dot(xs, np.roll(ys, -1)) - np.dot(ys, np.roll(xs, -1)))


def _schritt_euler(y, h):
    return y + h * pendulum_rhs(y)


def _schritt_symplektisch(y, h):
    omega = y[1] - h * np.sin(y[0])                  # erst die Geschwindigkeit, dann der Winkel mit der neuen Geschwindigkeit
    return np.array([y[0] + h * omega, omega])


def _schritt_rk4(y, h):
    k1 = pendulum_rhs(y)
    k2 = pendulum_rhs(y + 0.5 * h * k1)
    k3 = pendulum_rhs(y + 0.5 * h * k2)
    k4 = pendulum_rhs(y + h * k3)
    return y + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)


VERFAHREN = {"Euler": _schritt_euler, "symplektischer Euler": _schritt_symplektisch, "RK4": _schritt_rk4}


def steps(name, y0, h, n):
    """n Schritte der Weite h eines Verfahrens aus VERFAHREN am ungedämpften Pendel: Zustände (n + 1, 2)."""
    ys = np.empty((n + 1, 2))
    ys[0] = y0
    for k in range(n):
        ys[k + 1] = VERFAHREN[name](ys[k], h)
    return ys


# ----- Schritt 3: Grenzzyklus (Van der Pol) und seltsamer Attraktor (Lorenz) -----
def van_der_pol_rhs(y, mu=1.0):
    """Van-der-Pol-Oszillator x'' − μ(1 − x²)x' + x = 0 als System für y = (x, x')."""
    return np.array([y[1], mu * (1.0 - y[0] ** 2) * y[1] - y[0]])


def lorenz_rhs(y, sigma=10.0, rho=28.0, beta=8.0 / 3.0):
    """Lorenz-System x' = σ(y − x), y' = x(ρ − z) − y, z' = xy − βz; die Spur der Jacobi-Matrix ist −(σ + 1 + β)."""
    return np.array([sigma * (y[1] - y[0]), y[0] * (rho - y[2]) - y[1], y[0] * y[1] - beta * y[2]])


@functools.lru_cache(maxsize=None)
def limit_cycle(mu=1.0, t_end=80.0, n=16000):
    """Grenzzyklus des Van-der-Pol-Oszillators: Amplitude, Periode und die Punkte eines Umlaufs. Die Lösung läuft erst
    bis t_end ein; die Periode ist der Abstand der beiden letzten Nulldurchgänge von x nach oben."""
    ts = np.linspace(0.0, t_end, n + 1)
    ys = reference(lambda y: van_der_pol_rhs(y, mu), (2.0, 0.0), ts)
    auf = np.where((ys[:-1, 0] < 0) & (ys[1:, 0] >= 0))[0]
    kreuz = ts[auf] - ys[auf, 0] * (ts[auf + 1] - ts[auf]) / (ys[auf + 1, 0] - ys[auf, 0])
    umlauf = ys[auf[-2]:auf[-1] + 2]
    return float(np.abs(umlauf[:, 0]).max()), float(kreuz[-1] - kreuz[-2]), umlauf


@functools.lru_cache(maxsize=None)
def lorenz_pair(abstand=1e-8, t_end=40.0, n=16000):
    """Zwei Lösungen des Lorenz-Systems, deren Anfangswerte sich um abstand in x unterscheiden (Start auf dem Attraktor
    nach einem Vorlauf). Gibt Zeiten, beide Lösungen, ihren Abstand und die Anpassung ln(Abstand) = a + λt zurück;
    angepasst wird von t = 1 bis zu der Zeit, zu der der Abstand 0,05 erreicht."""
    vorlauf = reference(lorenz_rhs, (1.0, 1.0, 1.0), np.array([0.0, 20.0]))[-1]
    ts = np.linspace(0.0, t_end, n + 1)
    eins = reference(lorenz_rhs, vorlauf, ts)
    zwei = reference(lorenz_rhs, vorlauf + np.array([abstand, 0.0, 0.0]), ts)
    dist = np.linalg.norm(eins - zwei, axis=1)
    t_grenze = float(ts[np.argmax(dist > 0.05)])
    fenster = (ts > 1.0) & (ts < t_grenze)
    rate, achse = np.polyfit(ts[fenster], np.log(dist[fenster]), 1)
    return ts, eins, zwei, dist, float(rate), float(achse), t_grenze


def attractor_text(abstand=1e-8, mu_vdp=1.0):
    """Amplitude und Periode des Grenzzyklus; Wachstumsrate des Abstands zweier Lorenz-Lösungen und Spur der
    Jacobi-Matrix (Änderungsrate des Volumens)."""
    amplitude, periode, _ = limit_cycle(float(mu_vdp))
    ts, _, _, dist, rate, _, t_grenze = lorenz_pair(float(abstand))
    t_gross = float(ts[np.argmax(dist > 10.0)])
    spur = -(10.0 + 1.0 + 8.0 / 3.0)
    return (f"Van der Pol (μ = {de(mu_vdp, 'g')}): Grenzzyklus mit Amplitude {de(amplitude, '.3f')} und Periode {de(periode, '.3f')}.\n"
            f"Lorenz (σ = 10, ρ = 28, β = 8/3): Der Abstand zweier Lösungen wächst von {de(abstand, '.0e')} wie e^(λt) mit "
            f"λ = {de(rate, '.2f')} (angepasst von t = 1 bis {de(t_grenze, '.1f')}) und übersteigt 10 bei t = {de(t_gross, '.1f')}. "
            f"Eine Dezimalstelle mehr im Anfangswert verlängert die Vorhersage um ln 10/λ = {de(np.log(10.0) / rate, '.1f')} Zeiteinheiten.\n"
            f"Spur J = −(σ + 1 + β) = {de(spur, '.2f')}: Jedes Volumen im Zustandsraum schrumpft wie e^({de(spur, '.2f')}·t).")


# ----- Schritt 4: Vektoranalysis (Gradient, Divergenz und Rotation an einfachen Feldern der Ebene) -----
SOURCE = np.array([[1.0, 0.0], [0.0, 1.0]])          # Quelle v = (x, y) als Matrix A des linearen Felds v = A·x
VORTEX = np.array([[0.0, -1.0], [1.0, 0.0]])         # Wirbel v = (−y, x)


def landscape(x, y):
    """Skalarfeld φ(x, y) mit einem Berg bei (−1, 0) und einer Senke bei (1, 0)."""
    return np.exp(-((x + 1.0) ** 2 + y ** 2)) - np.exp(-((x - 1.0) ** 2 + y ** 2))


def landscape_gradient(x, y):
    """grad φ = (∂φ/∂x, ∂φ/∂y) des Skalarfelds landscape in geschlossener Form."""
    berg, senke = np.exp(-((x + 1.0) ** 2 + y ** 2)), np.exp(-((x - 1.0) ** 2 + y ** 2))
    return np.array([-2.0 * (x + 1.0) * berg + 2.0 * (x - 1.0) * senke, -2.0 * y * (berg - senke)])


def test_field(x, y):
    """Glattes nichtlineares Vektorfeld für die Proben: w = (−y + 0,3 x², x + 0,5 xy)."""
    return np.array([-y + 0.3 * x * x, x + 0.5 * x * y])


def grad(skalar, x, y, h=1e-5):
    """Gradient eines Skalarfelds am Punkt (x, y) aus zentralen Differenzen."""
    return np.array([(skalar(x + h, y) - skalar(x - h, y)) / (2.0 * h), (skalar(x, y + h) - skalar(x, y - h)) / (2.0 * h)])


def field_jacobian(feld, x, y, h=1e-5):
    """Jacobi-Matrix ∂vᵢ/∂xⱼ eines Vektorfelds der Ebene am Punkt (x, y) aus zentralen Differenzen."""
    nach_x = (np.asarray(feld(x + h, y)) - np.asarray(feld(x - h, y))) / (2.0 * h)
    nach_y = (np.asarray(feld(x, y + h)) - np.asarray(feld(x, y - h))) / (2.0 * h)
    return np.column_stack([nach_x, nach_y])


def div(feld, x, y, h=1e-5):
    """Divergenz ∂vₓ/∂x + ∂v_y/∂y: die Spur der Jacobi-Matrix."""
    return float(np.trace(field_jacobian(feld, x, y, h)))


def rot(feld, x, y, h=1e-5):
    """Rotation in der Ebene, ∂v_y/∂x − ∂vₓ/∂y: der antisymmetrische Teil der Jacobi-Matrix."""
    jac = field_jacobian(feld, x, y, h)
    return float(jac[1, 0] - jac[0, 1])


def circle_image(mat, mitte, radius, t, n=360):
    """Ein Kreis von Punkten um mitte unter dem Fluss e^(tA) des linearen Felds v = A·x. Rückgabe: Kreis am Anfang
    und zur Zeit t (je 2 × n), Verhältnis der Flächen und Drehwinkel der Marke (Radius zum ersten Punkt) in Grad."""
    w = np.linspace(0.0, 2.0 * np.pi, n, endpoint=False)
    start = np.array([mitte[0] + radius * np.cos(w), mitte[1] + radius * np.sin(w)])
    fluss = expm(t * np.asarray(mat, dtype=float))
    ende = fluss @ start
    marke = fluss @ np.array([radius, 0.0])
    return start, ende, polygon_area(*ende) / polygon_area(*start), float(np.degrees(np.arctan2(marke[1], marke[0]))) + 0.0


def identity_check(h=1e-3, h_ebene=1e-5):
    """Größter Betrag von rot grad φ (Skalarfeld landscape, Gitter der Ebene) und von div rot w für das Feld
    w = (z sin y, x² z, x y cos z) an Punkten des Raums; alle Ableitungen aus zentralen Differenzen."""
    gitter = np.linspace(-2.0, 2.0, 9)
    rot_grad = max(abs(rot(landscape_gradient, x, y, h_ebene)) for x in gitter for y in gitter)
    feld = lambda p: np.array([p[2] * np.sin(p[1]), p[0] ** 2 * p[2], p[0] * p[1] * np.cos(p[2])])
    achsen = np.eye(3)

    def rot3(p):
        d = [(feld(p + h * e) - feld(p - h * e)) / (2.0 * h) for e in achsen]          # d[j][i] = ∂wᵢ/∂xⱼ
        return np.array([d[1][2] - d[2][1], d[2][0] - d[0][2], d[0][1] - d[1][0]])

    punkte = [np.array([x, y, z]) for x in (-1.0, 0.4) for y in (-0.7, 1.0) for z in (-0.5, 0.9)]
    div_rot = max(abs(sum((rot3(p + h * e)[i] - rot3(p - h * e)[i]) / (2.0 * h) for i, e in enumerate(achsen))) for p in punkte)
    return float(rot_grad), float(div_rot)


def covariance_check(punkt, winkel_grad=30.0):
    """Kovarianz unter einer Drehung R um winkel_grad. Für das gedrehte Skalarfeld φ_R(x) = φ(R⁻¹x) gilt
    grad φ_R(Rx) = R grad φ(x); für das gedrehte Vektorfeld w_R(x) = R w(R⁻¹x) sind div und rot am gedrehten Punkt
    dieselben wie am Punkt. Rückgabe: größte Abweichung der drei sowie ∂φ/∂x vor und nach der Drehung."""
    c, s = np.cos(np.radians(winkel_grad)), np.sin(np.radians(winkel_grad))
    dreh = np.array([[c, -s], [s, c]])
    p = np.asarray(punkt, dtype=float)
    q = dreh @ p
    phi_r = lambda x, y: landscape(*(dreh.T @ np.array([x, y])))
    w_r = lambda x, y: dreh @ test_field(*(dreh.T @ np.array([x, y])))
    grad_r = grad(phi_r, *q)
    abweichung = max(np.abs(grad_r - dreh @ landscape_gradient(*p)).max(), abs(div(w_r, *q) - div(test_field, *p)),
                     abs(rot(w_r, *q) - rot(test_field, *p)))
    return float(abweichung), float(landscape_gradient(*p)[0]), float(grad_r[0])


def _klein(wert):
    """Kleine Abweichung als Text: eine geltende Stelle, die exakte Null als 0."""
    return "0" if wert == 0 else de(wert, ".0e")


def operators_text(punkt=(1.0, 0.5), zeit=0.5, radius=0.35, winkel_grad=30.0):
    """Gradient des Skalarfelds am Punkt; Divergenz, Rotation und das Bild eines Kreises für Quelle und Wirbel; Proben
    der Identitäten rot grad = 0 und div rot = 0 und der Kovarianz unter einer Drehung."""
    x, y = float(punkt[0]), float(punkt[1])
    g = landscape_gradient(x, y)
    zeilen = [f"Gradient am Punkt ({de(x, 'g')}; {de(y, 'g')}): φ = {de(float(landscape(x, y)), '.3f')}, grad φ = ({de(g[0], '.3f')}; "
              f"{de(g[1], '.3f')}), Betrag {de(float(np.hypot(*g)), '.3f')} = steilster Anstieg; der Differenzenquotient weicht um "
              f"{_klein(float(np.abs(grad(landscape, x, y) - g).max()))} ab."]
    for name, formel, mat in (("Quelle", "v = (x, y)", SOURCE), ("Wirbel", "v = (−y, x)", VORTEX)):
        _, _, flaeche, winkel = circle_image(mat, punkt, radius, zeit)
        div_v, rot_v = float(np.trace(mat)), float(mat[1, 0] - mat[0, 1])
        zeilen.append(f"{name} {formel}: div v = {de(div_v, 'g')}, rot v = {de(rot_v, 'g')}. Ein Kreis hat nach t = {de(zeit, 'g')} die "
                      f"{de(flaeche, '.3f')}-fache Fläche (e^(t · div v) = {de(float(np.exp(zeit * div_v)), '.3f')}) und ist um "
                      f"{de(winkel, '.1f')}° gedreht (t · rot v / 2 = {de(float(np.degrees(zeit * rot_v / 2.0)), '.1f')}°).")
    rot_grad, div_rot = identity_check()
    abweichung, vorher, nachher = covariance_check(punkt, winkel_grad)
    zeilen.append(f"Identitäten: größter Betrag von rot grad φ auf dem Gitter {_klein(rot_grad)}, von div rot w {_klein(div_rot)}.")
    zeilen.append(f"Kovarianz: Feld um {de(winkel_grad, 'g')}° drehen und dann ableiten gegen ableiten und dann drehen, größte Abweichung "
                  f"für grad, div und rot {_klein(abweichung)}. Die partielle Ableitung ∂φ/∂x allein ändert sich von "
                  f"{de(vorher, '.3f')} auf {de(nachher, '.3f')}.")
    return "\n".join(zeilen)


# ----- Schritte 5 und 6: Wärmeleitung auf dem Stab [0, L] (PDE, Anfangsbedingung, Moden) -----
ROD_L = np.pi                                        # Länge L des Stabs; mit L = π ist die Wellenzahl nπ/L = n
ROD_MODES = {0: 0.50, 1: 0.30, 3: 0.22, 8: 0.10}     # Anfangskurve T(x, 0) = Σ aₙ cos(nπx/L), n ganzzahlig


def rod_profile(x, modes=None):
    """Anfangskurve T(x, 0) = Σ aₙ cos(nπx/L) auf dem Stab [0, L]; sie hat an beiden Enden die Steigung 0."""
    modes = ROD_MODES if modes is None else modes
    return sum(a * np.cos(n * np.pi * x / ROD_L) for n, a in modes.items())


def rod_curvature(x, modes=None):
    """Zweite Ortsableitung ∂²T/∂x² der Anfangskurve; α mal dieser Wert ist die Änderung ∂T/∂t bei t = 0."""
    modes = ROD_MODES if modes is None else modes
    return -sum(a * (n * np.pi / ROD_L) ** 2 * np.cos(n * np.pi * x / ROD_L) for n, a in modes.items())


def rod_rate(n, alpha):
    """Zerfallsrate α (nπ/L)² der Mode n: Ihre Amplitude löst die ODE a' = −α (nπ/L)² a."""
    return alpha * (n * np.pi / ROD_L) ** 2


def rod_time(alpha, modes=None):
    """Zeit 1/(α (nπ/L)²) der langsamsten Mode n ≥ 1: Nach dieser Zeit ist ihre Amplitude auf 1/e gefallen."""
    modes = ROD_MODES if modes is None else modes
    return 1.0 / rod_rate(min(n for n, a in modes.items() if n > 0 and a != 0), alpha)


def rod_short_time(alpha, modes=None):
    """Kurze Zeit, nach der die schnellste Mode etwa 60 % ihrer Amplitude hat (auf eine Stelle gerundet)."""
    modes = ROD_MODES if modes is None else modes
    return float(f"{0.5 / rod_rate(max(n for n, a in modes.items() if a != 0), alpha):.1g}")


def rod_start_text(alpha=0.15, modes=None):
    """Drei Zeilen zur Anfangskurve: ihre Formel, die größte Änderung ∂T/∂t = α ∂²T/∂x² bei t = 0 und der Rest der
    schnellsten und der langsamsten Mode nach der kurzen Zeit, die das Bild zeigt."""
    modes = ROD_MODES if modes is None else modes
    teile = []
    for n, a in sorted(modes.items()):
        kern = "" if n == 0 else f"·cos({'' if n == 1 else n}πx/L)"
        teile.append(("− " if a < 0 else "+ ") + de(abs(a), ".2f") + kern)
    formel = " ".join(teile)
    formel = formel[2:] if formel.startswith("+ ") else "−" + formel[2:]
    orte = np.linspace(0, ROD_L, 801)
    raten = alpha * rod_curvature(orte, modes)
    i = int(np.argmax(np.abs(raten)))
    ort = "0" if i == 0 else "L" if i == len(orte) - 1 else de(orte[i] / ROD_L, ".2f") + "·L"
    dt = rod_short_time(alpha, modes)
    wellen = sorted(n for n, a in modes.items() if n > 0 and a != 0)
    rest = lambda n: de(100 * np.exp(-rod_rate(n, alpha) * dt), ".0f") + " %"
    return "\n".join([
        f"Anfangskurve: T(x, 0) = {formel}",
        f"Größte Änderung bei t = 0: α ∂²T/∂x² = {de(raten[i], '.2f')} je Zeiteinheit bei x = {ort}",
        f"Nach t = {de(dt, 'g')}: Mode n = {wellen[-1]} bei {rest(wellen[-1])} ihrer Amplitude, Mode n = {wellen[0]} bei {rest(wellen[0])}",
    ])


def solve_rod_insulated(xs, ts, alpha, modes=None):
    """Isolierte Enden (∂T/∂x = 0 bei x = 0 und x = L): T(x, t) = Σ aₙ cos(nπx/L) e^(−α (nπ/L)² t).
    Rückgabe als Feld mit der Form (Zeiten, Orte)."""
    modes = ROD_MODES if modes is None else modes
    xs, ts = np.asarray(xs, dtype=float), np.asarray(ts, dtype=float)
    return sum(a * np.exp(-rod_rate(n, alpha) * ts[:, None]) * np.cos(n * np.pi * xs[None, :] / ROD_L) for n, a in modes.items())
