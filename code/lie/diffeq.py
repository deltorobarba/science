"""Notebook lie: Gewöhnliche (ODE) und partielle (PDE) Differentialgleichungen als Flüsse.

Eine ODE y'(t) = f(y) bewegt einen Zustand in einem endlichdimensionalen Phasenraum entlang eines Vektorfelds; für
lineare Gleichungen y' = Ay ist der Fluss direkt das Matrixexponential e^(tA) (Schritte 1 und 2). Dieses Modul
integriert das nichtlineare Pendel (ungedämpft und gedämpft) im Phasenraum (θ, ω) und vergleicht es mit dem
linearen Oszillator nahe der Ruhelage. Eine PDE ∂u/∂t = L u bewegt stattdessen eine ganze Funktion u(t, x); auf
einem periodischen Gitter diagonalisiert die Fourier-Transformation den Laplace-Operator ∂²/∂x² → −k² und löst
Transport, Wärmeleitung und Wellengleichung exakt im Vergleich. Schritte 8 und 9 des Notebooks. Keine Daten von außen.
"""
import numpy as np
import pandas as pd
from scipy.linalg import expm

from brackets import de


# ----- Schritt 8: ODEs am Pendel θ'' = −(g/L) sin θ − μ θ' -----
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


def pendulum_rhs(y, mu=0.0, omega0_sq=1.0):
    """Zustandsvektor y = (θ, ω) mit θ' = ω, ω' = −(g/L) sin θ − μ ω."""
    return np.array([y[1], -omega0_sq * np.sin(y[0]) - mu * y[1]])


def pendulum_linear(y0, ts, mu=0.0, omega0_sq=1.0):
    """Exakte Lösung der linearisierten Gleichung (sin θ ≈ θ) über das Matrixexponential y(t) = e^(tA) y(0)."""
    mat = np.array([[0.0, 1.0], [-omega0_sq, -mu]])
    y0 = np.asarray(y0, dtype=float)
    return np.array([expm(t * mat) @ y0 for t in ts])


def pendulum_period(theta0_grad, n_steps=2000):
    """Numerische Schwingungsdauer des ungedämpften Pendels bei Startwinkel theta0_grad (mit g/L = 1)."""
    th0 = np.radians(theta0_grad)
    ts = np.linspace(0.0, 20.0, n_steps + 1)
    ys = rk4(lambda y: pendulum_rhs(y, mu=0.0), (th0, 0.0), ts)
    idx = np.where((ys[:-1, 0] > 0) & (ys[1:, 0] <= 0))[0][0]
    t_viertel = ts[idx] + (ts[idx + 1] - ts[idx]) * ys[idx, 0] / (ys[idx, 0] - ys[idx + 1, 0])
    return 4.0 * float(t_viertel)


def pendulum_energy(ys):
    """Mechanische Energie E = ω²/2 + (1 − cos θ) des ungedämpften Pendels (g/L = 1)."""
    return 0.5 * ys[:, 1] ** 2 + (1.0 - np.cos(ys[:, 0]))


def ode_facts(mu=0.25, klein_grad=20, gross_grad=150):
    """Vergleicht das nichtlineare Pendel mit dem linearen Oszillator e^(tA) bei kleinem und großem Winkel sowie mit
    Dämpfung μ."""
    ts = np.linspace(0.0, 14.0, 1401)
    t_lin = 2.0 * np.pi
    t_klein, t_gross = pendulum_period(klein_grad), pendulum_period(gross_grad)
    y_klein = rk4(lambda y: pendulum_rhs(y, mu=0.0), (np.radians(klein_grad), 0.0), ts)
    y_klein_lin = pendulum_linear((np.radians(klein_grad), 0.0), ts, mu=0.0)
    y_gross = rk4(lambda y: pendulum_rhs(y, mu=0.0), (np.radians(gross_grad), 0.0), ts)
    e_gross = pendulum_energy(y_gross)
    y_damp = rk4(lambda y: pendulum_rhs(y, mu=mu), (np.radians(gross_grad), 0.0), ts)
    return pd.Series({
        "Linearer Oszillator e^(tA), Periode": de(t_lin, ".3f") + " s (unabhängig vom Winkel)",
        f"Pendel bei {de(klein_grad, 'g')}°, Periode": f"{de(t_klein, '.3f')} s (+{de(100 * (t_klein / t_lin - 1), '.2f')} %)",
        f"Pendel bei {de(gross_grad, 'g')}°, Periode": f"{de(t_gross, '.3f')} s (+{de(100 * (t_gross / t_lin - 1), '.1f')} %)",
        f"Abweichung zu e^(tA) bei {de(klein_grad, 'g')}° (bis 14 s)": de(np.degrees(np.abs(y_klein[:, 0] - y_klein_lin[:, 0]).max()), ".2f") + "°",
        f"Energie-Drift RK4 (ungedämpft, {de(gross_grad, 'g')}°)": de(np.abs(e_gross - e_gross[0]).max(), ".1e"),
        f"Restamplitude nach 14 s mit μ = {de(mu, 'g')}": de(np.degrees(np.abs(y_damp[-200:, 0]).max()), ".1f") + "°",
    }, name="Pendel (g/L = 1)")


# ----- Schritt 9: PDEs auf [-π, π] periodisch (Transport, Wärmeleitung, Welle) -----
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
    e0, e1 = wave_energy(u0, ks, 0.0, c), wave_energy(u0, ks, 1.15, c)
    return pd.Series({
        "Mittelwert (Gesamtwärme), t = 0 → 0,2": f"{de(u0.mean(), '.4f')} → {de(u_heat.mean(), '.4f')} (erhalten)",
        "Dämpfung Mode k = 1 nach t = 0,2": f"e^(−α·1²·t) = {de(np.exp(-alpha * 1 * 0.2), '.3f')}",
        "Dämpfung Mode k = 8 nach t = 0,2": f"e^(−α·8²·t) = {de(np.exp(-alpha * 64 * 0.2), '.4f')} (weggeglättet)",
        "Spitze von T: Start → Wärme (t = 0,2)": f"{de(u0.max(), '.2f')} → {de(u_heat.max(), '.2f')}",
        "Wellenenergie E(0) → E(1,15)": f"{de(e0, '.3f')} → {de(e1, '.3f')} (Drift {de(abs(e1 - e0), '.1e')})",
        "e^(αt L_Gitter) gegen Fourier (n = 128)": de(heat_matrix_check(128, 0.2, alpha), ".1e"),
    }, name="drei PDEs")
