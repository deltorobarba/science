"""Notebook differential: Gewöhnliche (ODE) und partielle (PDE) Differentialgleichungen als Flüsse.

Eine ODE y'(t) = f(y) bewegt einen Zustand in einem endlichdimensionalen Phasenraum entlang eines Vektorfelds; für
lineare Gleichungen y' = Ay ist der Fluss direkt das Matrixexponential e^(tA) (Notebook lie). Dieses Modul
rechnet am nichtlinearen Pendel (ungedämpft und gedämpft) im Phasenraum (θ, ω): die Lösung zu einem Anfangswert, die
Jacobi-Matrix und ihre Eigenwerte an den Ruhelagen, die Fläche einer Menge von Anfangswerten unter dem Fluss und drei
Schrittverfahren (Euler, symplektischer Euler, RK4) mit ihrer Fehlerordnung. Dazu der Grenzzyklus des
Van-der-Pol-Oszillators und zwei benachbarte Lösungen des Lorenz-Systems. Die Vektoranalysis kommt mit den drei
Differentialoperatoren Gradient, Divergenz und Rotation dazu: an einem Skalarfeld, an Quelle und Wirbel und am
Pendelfeld (gedrehter Gradient minus Reibung, Zerlegung der Jacobi-Matrix, das Feld als Operator auf der Energie),
dann die Bilanz aus Strom und Kontinuitätsgleichung, aus der die Wärmeleitungsgleichung folgt, und eine Wolke von
Anfangswerten mit und ohne Rauschen. Eine PDE ∂u/∂t = L u bewegt stattdessen eine ganze Funktion u(t, x). Für die
Wärmeleitung auf einem Stab [0, L] rechnet das Modul die Lösung zu einer Anfangskurve und zwei Randbedingungen
(isolierte Enden, feste Enden) als Summe von Moden. Auf einem periodischen Gitter diagonalisiert die
Fourier-Transformation den Laplace-Operator ∂²/∂x² → −k² und löst Transport, Wärmeleitung und Wellengleichung exakt
im Vergleich. Schritte 1 bis 13 des Notebooks; ROD_L und das Pendel brauchen auch die Notebooks functional und nonlinear. Keine Daten von außen.
"""
import functools

import numpy as np
import pandas as pd
from scipy.integrate import cumulative_trapezoid, solve_ivp, trapezoid
from scipy.linalg import expm
from scipy.special import ellipk

from brackets import de                              # aus dem Ordner des Notebooks lie


# ----- Schritte 1 bis 4: ODEs am Pendel θ'' = −(g/L) sin θ − μ θ' (Zustand, Linearisierung, Fluss, Numerik) -----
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


@functools.lru_cache(maxsize=None)
def _flow_set(mu, zeiten, menge, n, h):
    w = np.linspace(0.0, 2.0 * np.pi, n, endpoint=False)
    y = np.concatenate([menge[0] + menge[2] * np.cos(w), menge[1] + menge[2] * np.sin(w)])
    raender, t_alt = [(y[:n].copy(), y[n:].copy())], zeiten[0]
    for t in zeiten[1:]:
        ts = np.linspace(t_alt, t, int(round((t - t_alt) / h)) + 1)
        y = rk4(lambda z: np.concatenate([z[n:], -np.sin(z[:n]) - mu * z[n:]]), y, ts)[-1]
        raender.append((y[:n].copy(), y[n:].copy()))
        t_alt = t
    return raender


def flow_set(mu, zeiten=(0.0, 2.0, 4.0, 6.0), menge=(1.6, 0.0, 0.55), n=6000, h=0.005):
    """Eine Scheibe von Anfangswerten unter dem Fluss des Pendels: menge = (θ, ω, Radius). Gibt je Zeit den Rand als
    (θ, ω) zurück; die n Randpunkte laufen gemeinsam durch RK4 mit der Schrittweite h."""
    return _flow_set(float(mu), tuple(float(t) for t in zeiten), tuple(float(m) for m in menge), n, h)


def polygon_area(xs, ys):
    """Fläche eines geschlossenen Polygons (Gaußsche Trapezformel)."""
    return 0.5 * abs(np.dot(xs, np.roll(ys, -1)) - np.dot(ys, np.roll(xs, -1)))


def area_ratios(mu, zeiten=(0.0, 2.0, 4.0, 6.0), menge=(1.6, 0.0, 0.55)):
    """Fläche des Bilds der Scheibe zu jeder Zeit, geteilt durch die Fläche am Anfang."""
    raender = flow_set(mu, zeiten, menge)
    anfang = polygon_area(*raender[0])
    return np.array([polygon_area(*rand) / anfang for rand in raender])


def area_text(mu=0.25, menge=(1.6, 0.0, 0.55), zeiten=(0.0, 2.0, 4.0, 6.0)):
    """Flächen einer Scheibe von Anfangswerten unter dem Fluss, ohne und mit Dämpfung, gegen e^(t · Spur J)."""
    ohne, mit = area_ratios(0.0, zeiten, menge), area_ratios(mu, zeiten, menge)
    soll = np.exp(-mu * np.asarray(zeiten, dtype=float))
    reihe = lambda werte: "; ".join(de(v, ".3f") for v in werte[1:])
    return (f"Scheibe von Anfangswerten um ({de(menge[0], 'g')}; {de(menge[1], 'g')}) mit Radius {de(menge[2], 'g')}: Fläche bei "
            f"t = {', '.join(de(t, 'g') for t in zeiten[1:])} s, geteilt durch die Fläche bei t = 0.\n"
            f"Ohne Dämpfung (Spur J = 0): {reihe(ohne)}.\n"
            f"Mit μ = {de(mu, 'g')} (Spur J = −{de(mu, 'g')}): {reihe(mit)}; e^(−μt) = {reihe(soll)}, größte Abweichung "
            f"{de(max(np.abs(mit - soll).max(), np.abs(ohne - 1.0).max()), '.0e')}.")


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


def one_step(y0=(np.radians(60.0), -0.55), h=0.6):
    """Ein Schritt der Weite h vom Zustand y0: Lösung der ODE als Kurve, Endpunkt nach Euler und nach RK4 und die vier
    Stellen, an denen RK4 die Steigung auswertet (mit den Steigungen)."""
    y0 = np.asarray(y0, dtype=float)
    kurve = reference(pendulum_rhs, y0, np.linspace(0.0, h, 81))
    k1 = pendulum_rhs(y0)
    k2 = pendulum_rhs(y0 + 0.5 * h * k1)
    k3 = pendulum_rhs(y0 + 0.5 * h * k2)
    k4 = pendulum_rhs(y0 + h * k3)
    stellen = [y0, y0 + 0.5 * h * k1, y0 + 0.5 * h * k2, y0 + h * k3]
    return {"kurve": kurve, "euler": y0 + h * k1, "rk4": y0 + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4),
            "stellen": stellen, "steigungen": [k1, k2, k3, k4]}


@functools.lru_cache(maxsize=None)
def convergence(start_grad=60.0, t_end=10.0, stufen=9):
    """Abstand zur Vergleichslösung bei t_end für die Schrittweiten t_end/25, t_end/50, …: Schrittweiten, Fehler je
    Verfahren und die Steigung von log(Fehler) gegen log(h) aus den fünf kleinsten Schrittweiten über dem
    Rundungsboden."""
    y0 = np.array([np.radians(start_grad), 0.0])
    ziel = reference(pendulum_rhs, y0, np.array([0.0, t_end]))[-1]
    hs = t_end / (25 * 2 ** np.arange(stufen))
    fehler, steigung = {}, {}
    for name in VERFAHREN:
        fehler[name] = np.array([np.linalg.norm(steps(name, y0, h, int(round(t_end / h)))[-1] - ziel) for h in hs])
        gut = fehler[name] > 5e-12
        steigung[name] = float(np.polyfit(np.log(hs[gut][-5:]), np.log(fehler[name][gut][-5:]), 1)[0])
    return hs, fehler, steigung


def long_run(h=0.05, start_grad=60.0, t_end=20.0):
    """Lauf der drei Verfahren mit fester Schrittweite h bis t_end: Zustände und Energien je Verfahren."""
    y0 = np.array([np.radians(start_grad), 0.0])
    n = int(round(t_end / h))
    bahnen = {name: steps(name, y0, h, n) for name in VERFAHREN}
    return n, bahnen, {name: pendulum_energy(ys) for name, ys in bahnen.items()}


def numerics_text(h=0.05, start_grad=60.0, h_bild=0.6, t_lauf=20.0, t_fehler=10.0):
    """Ein Schritt, ein langer Lauf und die Fehlerordnung der drei Verfahren am ungedämpften Pendel."""
    schritt = one_step(h=h_bild)
    ziel = schritt["kurve"][-1]
    n, _, energien = long_run(h, start_grad, t_lauf)
    e0 = energien["Euler"][0]
    _, _, steigung = convergence(float(start_grad), float(t_fehler))
    return (f"Ein Schritt der Weite h = {de(h_bild, 'g')}: Euler verfehlt die Lösung um {de(np.linalg.norm(schritt['euler'] - ziel), '.3f')}, "
            f"RK4 um {de(np.linalg.norm(schritt['rk4'] - ziel), '.1e')}.\n"
            f"{n} Schritte der Weite h = {de(h, 'g')} ab {de(start_grad, 'g')}° (E = {de(e0, '.3f')}): Euler endet bei "
            f"E = {de(energien['Euler'][-1], '.3f')}; symplektischer Euler bleibt zwischen {de(energien['symplektischer Euler'].min(), '.3f')} "
            f"und {de(energien['symplektischer Euler'].max(), '.3f')}; RK4 weicht höchstens um {de(np.abs(energien['RK4'] - e0).max(), '.1e')} ab.\n"
            f"Fehler bei t = {de(t_fehler, 'g')} s gegen h, Steigung im doppelt logarithmischen Bild: "
            + ", ".join(f"{name} {de(steigung[name], '.2f')}" for name in VERFAHREN) + ".")


# ----- Schritt 6: Grenzzyklus (Van der Pol) und seltsamer Attraktor (Lorenz) -----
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


# ----- Schritt 7: Vektoranalysis (Gradient, Divergenz und Rotation an einfachen Feldern der Ebene) -----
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


# ----- Schritt 8: die drei Operatoren am Pendelfeld; das Vektorfeld als Differentialoperator -----
QUARTER_TURN = np.array([[0.0, 1.0], [-1.0, 0.0]])   # Ω: Vierteldrehung im Uhrzeigersinn


def energy_gradient(theta, omega):
    """grad E = (sin θ, ω) der Energie E = ω²/2 + 1 − cos θ."""
    return np.array([np.sin(theta), omega])


def friction(mu):
    """Reibungsmatrix R = diag(0, μ): Die Dämpfung wirkt nur auf ω."""
    return np.array([[0.0, 0.0], [0.0, float(mu)]])


def jacobian_parts(mat):
    """Zerlegung J = S + W: symmetrischer Teil S (Strecken und Stauchen), antisymmetrischer Teil W (Drehen)."""
    return (mat + mat.T) / 2.0, (mat - mat.T) / 2.0


def circle_at(theta, mu, radius, t):
    """Ein Kreis von Anfangswerten um die Ruhelage (theta, 0) unter dem Fluss des Pendels. Rückgabe: Rand am Anfang
    und zur Zeit t, Verhältnis der Flächen, Drehwinkel der Marke in Grad und Verhältnis der Halbachsen des Bilds."""
    start, ende = flow_set(mu, (0.0, t), (theta, 0.0, radius))
    achsen = np.linalg.svd(np.array([ende[0] - ende[0].mean(), ende[1] - ende[1].mean()]), compute_uv=False)
    winkel = float(np.degrees(np.arctan2(ende[1][0], ende[0][0] - theta)))
    return start, ende, polygon_area(*ende) / polygon_area(*start), winkel, float(achsen[0] / achsen[1])


def energy_balance(mu, start_grad, t_end=30.0, n=12000):
    """Energie entlang der Bahn zum Anfangswert (start_grad, 0): Zeiten, E(t), Verlustrate μ ω² und E(0) − ∫ μ ω² dt."""
    ts, ys = pendulum_orbit((np.radians(start_grad), 0.0), t_end, mu=mu, n=n)
    verlust = mu * ys[:, 1] ** 2
    return ts, pendulum_energy(ys), verlust, pendulum_energy(ys)[0] - cumulative_trapezoid(verlust, ts, initial=0.0)


def _matrix_text(mat):
    return "[" + ", ".join("[" + ", ".join(de(float(v) + 0.0, "g") for v in zeile) + "]" for zeile in np.round(mat, 6)) + "]"


def field_text(mu=0.25, start_grad=150, radius=0.42, zeit=0.8):
    """Das Pendelfeld als gedrehter Gradient minus Reibung, seine Divergenz und Rotation, die Zerlegung der
    Jacobi-Matrix an den beiden Ruhelagen, das Bild eines Kreises von Anfangswerten und die Energiebilanz dE/dt = X(E)."""
    th, om = np.meshgrid(np.linspace(-np.pi, np.pi, 41), np.linspace(-2.5, 2.5, 41))
    aus_gradient = np.einsum("ij,j...->i...", QUARTER_TURN - friction(mu), energy_gradient(th, om))
    abweichung = float(np.abs(aus_gradient - pendulum_rhs((th, om), mu)).max())
    unten, sattel = pendulum_jacobian(0.0, mu), pendulum_jacobian(np.pi, mu)
    streck, dreh = jacobian_parts(unten)
    eigen = np.sort(np.linalg.eigvals(sattel).real)
    _, _, f_unten, w_unten, _ = circle_at(0.0, mu, radius, zeit)
    _, _, f_sattel, _, achsen = circle_at(np.pi, mu, radius, zeit)
    ts, energie, _, aus_feld = energy_balance(mu, start_grad)
    return "\n".join([
        f"Pendelfeld f = (ω, −sin θ − μω) mit μ = {de(mu, 'g')}: f = (Ω − R) · grad E (größte Abweichung auf dem Gitter "
        f"{_klein(abweichung)}), div f = {de(-float(mu) + 0.0, 'g')} überall, rot f = −cos θ − 1.",
        f"Ruhelage unten: J = {_matrix_text(unten)} = Drehanteil {_matrix_text(dreh)} + Streckanteil {_matrix_text(streck)}; "
        f"rot f = {de(unten[1, 0] - unten[0, 1], 'g')}, Drehrate {de(abs(dreh[0, 1]), 'g')} im Uhrzeigersinn.",
        f"Sattel: J = {_matrix_text(sattel)} ist symmetrisch, rot f = {de(sattel[1, 0] - sattel[0, 1] + 0.0, 'g')}: Strecken mit "
        f"e^({de(eigen[1], '.3f')} t), Stauchen mit e^({de(eigen[0], '.3f')} t).",
        f"Kreis von Anfangswerten mit Radius {de(radius, 'g')} nach t = {de(zeit, 'g')} s: Fläche × {de(f_unten, '.3f')} unten und × "
        f"{de(f_sattel, '.3f')} am Sattel (e^(−μt) = {de(float(np.exp(-mu * zeit)), '.3f')}); unten ist die Marke um "
        f"{de(w_unten, '.1f')}° gedreht, am Sattel hat das Bild das Achsenverhältnis {de(achsen, '.1f')}.",
        f"Feld als Operator: X(E) = −μ ω². Auf der Bahn zum Anfangswert ({de(start_grad, 'g')}°, 0) fällt E von {de(energie[0], '.3f')} "
        f"auf {de(energie[-1], '.3f')} bei t = {de(ts[-1], 'g')} s; E(0) − ∫ μ ω² dt weicht höchstens um "
        f"{_klein(float(np.abs(energie - aus_feld).max()))} ab.",
    ])


# ----- Schritt 9: von der Bilanz zur PDE (Strom, Kontinuitätsgleichung, Satz von Gauß, Dichte von Anfangswerten) -----
def rod_flux(x, alpha, modes=None):
    """Wärmestrom j = −α ∂T/∂x der Anfangskurve auf dem Stab; j > 0 ist ein Strom nach rechts."""
    modes = ROD_MODES if modes is None else modes
    return alpha * sum(a * (n * np.pi / ROD_L) * np.sin(n * np.pi * x / ROD_L) for n, a in modes.items())


def rod_cell(breite, alpha, modes=None):
    """Zelle der Breite breite um das am weitesten rechts liegende innere Maximum der Anfangskurve (gibt es keines, um
    das innere Minimum, sonst um die Stabmitte). Rückgabe: Name und Ort dieser Stelle, die beiden Ränder, der Strom an
    beiden Rändern, die Änderungsrate aus der Bilanz −(j₂ − j₁)/Δx und das Mittel von α ∂²T/∂x² über die Zelle."""
    xs = np.linspace(0.0, ROD_L, 4001)
    temp = rod_profile(xs, modes)
    hoch = np.flatnonzero((temp[1:-1] > temp[:-2]) & (temp[1:-1] > temp[2:])) + 1
    tief = np.flatnonzero((temp[1:-1] < temp[:-2]) & (temp[1:-1] < temp[2:])) + 1
    name, x_max = ("das Maximum", float(xs[hoch[-1]])) if hoch.size else ("das Minimum", float(xs[tief[-1]])) if tief.size else ("die Mitte", ROD_L / 2.0)
    x1, x2 = max(x_max - breite / 2.0, 0.0), min(x_max + breite / 2.0, ROD_L)
    j1, j2 = float(rod_flux(x1, alpha, modes)), float(rod_flux(x2, alpha, modes))
    fein = np.linspace(x1, x2, 4001)
    return name, x_max, x1, x2, j1, j2, -(j2 - j1) / (x2 - x1), float(alpha * trapezoid(rod_curvature(fein, modes), fein) / (x2 - x1))


def rod_means(alpha, modes=None, n=561):
    """Mittelwert der Temperatur über den Stab als Funktion der Zeit, für isolierte und für feste Enden. Für feste
    Enden dazu derselbe Mittelwert aus dem Strom über den Rand: Start + ∫ (j(0) − j(L)) dt / L (Satz von Gauß)."""
    modes = ROD_MODES if modes is None else modes
    ts = np.linspace(0.0, 2.1 * rod_time(alpha, modes), n)
    xs = np.linspace(0.0, ROD_L, 2001)
    isoliert = trapezoid(solve_rod_insulated(xs, ts, alpha, modes), xs, axis=1) / ROD_L
    fest = trapezoid(solve_rod_fixed(xs, ts, alpha, modes), xs, axis=1) / ROD_L
    nummern, b, _, _ = rod_sine_coefficients(modes)
    rate = rod_rate(nummern, alpha)
    integral = (1.0 - np.exp(-np.outer(ts, rate))) / rate                      # ∫₀ᵗ e^(−Rate · s) ds je Mode
    steigung = b * nummern * np.pi / ROD_L                                     # Beitrag der Mode zu ∂T/∂x bei x = 0
    zufluss = -alpha * (integral @ steigung) + alpha * (integral @ (steigung * (-1.0) ** nummern))     # ∫ (j(0) − j(L)) dt
    return ts, isoliert, fest, fest[0] + zufluss / ROD_L


@functools.lru_cache(maxsize=None)
def _density_cloud(mu, menge, t, rauschen, n, h):
    zufall = np.random.default_rng(7)
    r, w = menge[2] * np.sqrt(zufall.random(n)), 2.0 * np.pi * zufall.random(n)
    start = np.array([menge[0] + r * np.cos(w), menge[1] + r * np.sin(w)])
    ohne, mit = start.copy(), start.copy()
    for _ in range(int(round(t / h))):
        k1 = pendulum_rhs(ohne, mu)
        k2 = pendulum_rhs(ohne + h / 2.0 * k1, mu)
        k3 = pendulum_rhs(ohne + h / 2.0 * k2, mu)
        k4 = pendulum_rhs(ohne + h * k3, mu)
        ohne = ohne + h / 6.0 * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        k1 = pendulum_rhs(mit, mu)
        k2 = pendulum_rhs(mit + h / 2.0 * k1, mu)
        k3 = pendulum_rhs(mit + h / 2.0 * k2, mu)
        k4 = pendulum_rhs(mit + h * k3, mu)
        mit = mit + h / 6.0 * (k1 + 2.0 * k2 + 2.0 * k3 + k4) + np.sqrt(2.0 * rauschen * h) * zufall.standard_normal(mit.shape)
    return start, ohne, mit


def density_cloud(mu=0.25, menge=(1.6, 0.0, 0.55), t=4.0, rauschen=0.012, n=2500, h=0.004):
    """n Anfangswerte, gleichverteilt in der Scheibe menge = (θ, ω, Radius), im Feld des Pendels bis zur Zeit t:
    am Anfang, ohne Rauschen (RK4) und mit Rauschen der Stärke D = rauschen (dy = f dt + √(2D) dW: RK4 für f, dazu je
    Schritt ein Zufallsschritt). Fester Zufallsstart."""
    return _density_cloud(float(mu), tuple(float(m) for m in menge), float(t), float(rauschen), int(n), float(h))


def spread(punkte):
    """Streumaß einer Punktwolke der Ebene: Wurzel aus der Determinante der Kovarianzmatrix (proportional zur Fläche)."""
    return float(np.sqrt(np.linalg.det(np.cov(punkte))))


def balance_text(breite=0.4, rauschen=0.012, alpha=0.15, modes=None, mu=0.25, menge=(1.6, 0.0, 0.55), t_wolke=4.0):
    """Bilanz einer Zelle des Stabs gegen die PDE; Mittelwert über den Stab gegen den Strom über den Rand; Fläche,
    Dichte und Streumaß einer Wolke von Anfangswerten im Pendelfeld ohne und mit Rauschen."""
    name, x_max, _, _, j1, j2, bilanz, pde = rod_cell(breite, alpha, modes)
    ts, isoliert, fest, aus_rand = rod_means(alpha, modes)
    start, ohne, mit = density_cloud(mu, menge, t_wolke, rauschen)
    flaeche = float(area_ratios(mu, (0.0, t_wolke), menge)[1])
    return "\n".join([
        f"Zelle der Breite {de(breite, 'g')} um {name} der Anfangskurve bei x = {de(x_max, '.2f')}: Strom j = −α ∂T/∂x am linken "
        f"Rand {de(j1, '+.3f')}, am rechten {de(j2, '+.3f')}. Bilanz −(j₂ − j₁)/Δx = {de(bilanz, '.3f')}; Mittel von α ∂²T/∂x² über "
        f"die Zelle: {de(pde, '.3f')}.",
        f"Satz von Gauß: Mittelwert über den Stab bei t = {de(ts[-1], '.3g')} mit isolierten Enden {de(isoliert[-1], '.4f')}, mit festen "
        f"Enden {de(fest[-1], '.4f')}; aus dem Strom über den Rand, Start + ∫ (j(0) − j(L)) dt / L, folgt {de(aus_rand[-1], '.4f')} "
        f"(größte Abweichung {_klein(float(np.abs(aus_rand - fest).max()))}).",
        f"Wolke von {start.shape[1]} Anfangswerten im Feld des Pendels (μ = {de(mu, 'g')}) bis t = {de(t_wolke, 'g')}: Die Fläche "
        f"schrumpft auf das {de(flaeche, '.3f')}-Fache, die Dichte steigt auf das {de(1.0 / flaeche, '.3f')}-Fache "
        f"(e^(μt) = {de(float(np.exp(mu * t_wolke)), '.3f')}). Streumaß √det(Kovarianz): {de(spread(start), '.4f')} am Anfang, "
        f"{de(spread(ohne), '.4f')} ohne Rauschen, {de(spread(mit), '.4f')} mit Rauschen D = {de(rauschen, 'g')}.",
    ])


# ----- Schritte 10 bis 12: Wärmeleitung auf dem Stab [0, L] (PDE, Randbedingung, Anfangsbedingung, Moden) -----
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


def rod_sine_coefficients(modes=None, n_modes=160):
    """Feste Enden: Die Anfangskurve minus der Geraden zwischen ihren Randwerten als Sinusreihe Σ bₙ sin(nπx/L).
    Die Koeffizienten folgen in geschlossener Form aus ∫ cos(mu) sin(nu) du = n (1 − (−1)^(n+m)) / (n² − m²) auf
    [0, π]. Rückgabe: n, bₙ und die beiden Randwerte."""
    modes = ROD_MODES if modes is None else modes
    t0, t1 = float(rod_profile(0.0, modes)), float(rod_profile(ROD_L, modes))
    n = np.arange(1, n_modes + 1)
    vorzeichen = (-1.0) ** n
    b = -(t0 - t1 * vorzeichen) / n
    for m, a in modes.items():
        nenner = np.where(n == m, 1.0, n * n - m * m)
        b = b + np.where(n == m, 0.0, a * n * (1.0 - vorzeichen * (-1.0) ** m) / nenner)
    return n, 2.0 / np.pi * b, t0, t1


def solve_rod_fixed(xs, ts, alpha, modes=None, n_modes=160):
    """Feste Enden (T(0, t) und T(L, t) bleiben auf ihrem Anfangswert): T(x, t) = Gerade zwischen den Randwerten
    + Σ bₙ sin(nπx/L) e^(−α (nπ/L)² t). Für t → ∞ bleibt die Gerade, die Lösung von T'' = 0. Form (Zeiten, Orte)."""
    xs, ts = np.asarray(xs, dtype=float), np.asarray(ts, dtype=float)
    n, b, t0, t1 = rod_sine_coefficients(modes, n_modes)
    gerade = t0 + (t1 - t0) * xs / ROD_L
    return gerade[None, :] + (b * np.exp(-np.outer(ts, rod_rate(n, alpha)))) @ np.sin(np.outer(n, xs) * np.pi / ROD_L)


def rod_text(alpha=0.15, modes=None):
    """Zwei Zeilen zum Vergleich der Randbedingungen: Mittelwert der Temperatur am Anfang und am Ende des Bilds
    (Mittelpunktsregel über die Lösung) und der Endzustand für t → ∞."""
    modes = ROD_MODES if modes is None else modes
    t_ende = 2.1 * rod_time(alpha, modes)
    xm = (np.arange(4000) + 0.5) * ROD_L / 4000
    iso = solve_rod_insulated(xm, [0.0, t_ende], alpha, modes).mean(axis=1)
    fest = solve_rod_fixed(xm, [0.0, t_ende], alpha, modes).mean(axis=1)
    _, _, t0, t1 = rod_sine_coefficients(modes)
    return "\n".join([
        f"Isolierte Enden: Mittelwert {de(iso[0], '.4f')} bei t = 0 und {de(iso[1], '.4f')} bei t = {de(t_ende, '.3g')}; "
        f"Endzustand T = {de(modes.get(0, 0.0), '.2f')} überall.",
        f"Feste Enden (T = {de(t0, '.2f')} und T = {de(t1, '.2f')}): Mittelwert {de(fest[0], '.4f')} bei t = 0 und "
        f"{de(fest[1], '.4f')} bei t = {de(t_ende, '.3g')}; Endzustand Gerade mit Mittelwert {de((t0 + t1) / 2, '.2f')}.",
    ])


# ----- Schritt 13: PDEs auf [-π, π] periodisch (Transport, Wärmeleitung, Welle) -----
def initial_profile(x):
    """Anfangsprofil mit glattem Berg und feiner hochfrequenter Rippe (zeigt Glättung gegen starre Bewegung)."""
    return np.exp(-3.5 * x * x) + 0.25 * np.cos(8.0 * x) * np.exp(-2.0 * x * x)


def pde_grid(n=256):
    """Periodisches Ortsgitter auf [−π, π) und zugehörige Fourier-Wellenzahlen k."""
    xs = np.linspace(-np.pi, np.pi, n, endpoint=False)
    ks = np.fft.fftfreq(n, d=2.0 * np.pi / n) * 2.0 * np.pi
    return xs, ks


def solve_transport(u0, ks, t, c=1.0):
    """Exakte Lösung von ∂u/∂t = −c ∂u/∂x im Fourier-Raum: û_k(t) = e^(−ickt) û_k(0)."""
    return np.fft.ifft(np.fft.fft(u0) * np.exp(-1j * c * ks * t)).real


def solve_heat(u0, ks, t, alpha=0.15):
    """Exakte Lösung von ∂T/∂t = α ∂²T/∂x² im Fourier-Raum: T̂_k(t) = e^(−α k² t) T̂_k(0)."""
    return np.fft.ifft(np.fft.fft(u0) * np.exp(-alpha * (ks ** 2) * t)).real


def solve_wave(u0, ks, t, c=1.0):
    """Exakte Lösung von ∂²u/∂t² = c² ∂²u/∂x² mit u_t(0, x) = 0: û_k(t) = cos(ckt) û_k(0)."""
    return np.fft.ifft(np.fft.fft(u0) * np.cos(c * ks * t)).real


def wave_energy(u0, ks, t, c=1.0):
    """Gesamtenergie E = ½ ∫ (u_t² + c² u_x²) dx der Wellengleichung (über die Zeit exakt erhalten)."""
    u0_hat = np.fft.fft(u0)
    ut = np.fft.ifft(u0_hat * (-c * ks * np.sin(c * ks * t))).real
    ux = np.fft.ifft(u0_hat * (1j * ks * np.cos(c * ks * t))).real
    dx = 2.0 * np.pi / len(u0)
    return float(0.5 * np.sum(ut ** 2 + (c * ux) ** 2) * dx)


def heat_matrix_check(n=128, t=0.2, alpha=0.15):
    """Gegenprobe: Matrixexponential e^(α t L_Gitter) mit diskretem Laplace-Operator (X + X† − 2)/Δx² gegen die
    spektrale Fourier-Lösung."""
    xs, ks = pde_grid(n)
    u0 = initial_profile(xs)
    dx = 2.0 * np.pi / n
    lap = (-2.0 * np.eye(n) + np.roll(np.eye(n), 1, axis=1) + np.roll(np.eye(n), -1, axis=1)) / (dx * dx)
    return float(np.abs(expm(alpha * t * lap) @ u0 - solve_heat(u0, ks, t, alpha)).max())


def pde_facts(alpha=0.15, c=1.0):
    """Kennzahlen der drei Grund-PDEs an demselben Anfangsprofil: Wärmeerhaltung, Dämpfung hoher Moden, Energie."""
    xs, ks = pde_grid(256)
    u0 = initial_profile(xs)
    u_heat = solve_heat(u0, ks, 0.20, alpha)
    t_welle = 1.6 / c                                   # Ende der Zeitachse im Bild der drei Gleichungen
    e0, e1 = wave_energy(u0, ks, 0.0, c), wave_energy(u0, ks, t_welle, c)
    return pd.Series({
        "Mittelwert (Gesamtwärme), t = 0 → 0,2": f"{de(u0.mean(), '.4f')} → {de(u_heat.mean(), '.4f')} (erhalten)",
        "Dämpfung Mode k = 1 nach t = 0,2": f"e^(−α·1²·t) = {de(np.exp(-alpha * 1 * 0.2), '.3f')}",
        "Dämpfung Mode k = 8 nach t = 0,2": f"e^(−α·8²·t) = {de(np.exp(-alpha * 64 * 0.2), '.4f')}",
        "Größter Wert von T, t = 0 → 0,2": f"{de(u0.max(), '.2f')} → {de(u_heat.max(), '.2f')}",
        f"Wellenenergie E(0) → E({de(t_welle, 'g')})": f"{de(e0, '.3f')} → {de(e1, '.3f')} (Drift {de(abs(e1 - e0), '.1e')})",
        "e^(αt L_Gitter) gegen Fourier (n = 128)": de(heat_matrix_check(128, 0.2, alpha), ".1e"),
    }, name="drei PDEs")
