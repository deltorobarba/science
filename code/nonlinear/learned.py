"""Notebook nonlinear: gelernte Lösungen und gelernte Operatoren, nur mit numpy.

Zwei Aufgaben. Die erste ersetzt den Ansatz des Ritz-Verfahrens durch ein kleines neuronales Netz: u = x(L − x)·N(x)
mit einer verdeckten Schicht aus tanh-Neuronen löst −u″ = f auf dem Stab, einmal mit der Energie als Loss (Deep
Ritz), einmal mit dem quadrierten Rest der Gleichung (PINN). Alle Ableitungen nach x und nach den Parametern stehen
als Formeln im Code, trainiert wird mit Adam. Die zweite lernt den Lösungsoperator der Burgers-Gleichung, der eine
Anfangskurve auf die Lösung zur Zeit T abbildet: aus Paaren von Funktionen, als Fourier-Layer (punktweise Kanäle
u und u², je Kanal ein Multiplikator je Wellenzahl), dessen Gewichte eine lineare Ausgleichsrechnung liefert.
Verglichen wird mit einem linearen Multiplikator, mit einer Faltung auf dem Gitter, auf feinerem Gitter und
außerhalb des Trainingsbereichs. Schritte 3 und 4 des Notebooks. Die Daten erzeugt der Löser aus nonlinear.
"""
import functools

import numpy as np
from scipy import fft

import nonlinear
import variation
from brackets import de                              # aus dem Ordner des Notebooks lie
from diffeq import ROD_L


def _prozent(wert, stellen=1):
    return de(100.0 * wert, f".{stellen}f") + " %"


# ----- Schritt 3: Deep Ritz und PINN für −u″ = f auf dem Stab -----
def initial_parameters(breite=16, saat=0):
    """Startwerte des Netzes N(x) = Σ aₖ tanh(wₖ x + bₖ) + c: Gewichte w zufällig, die Mitten −b/w der Neuronen
    gleichmäßig auf dem Stab verteilt. Reihenfolge im Vektor: a, w, b, c."""
    rng = np.random.default_rng(saat)
    w = rng.normal(0.0, 2.0, breite)
    mitte = rng.uniform(0.0, ROD_L, breite)
    return np.concatenate([rng.normal(0.0, 0.3, breite), w, -w * mitte, [0.0]])


def network(theta, x):
    """Das Netz u = g·N mit g = x(L − x) (erfüllt u(0) = u(L) = 0 für jede Wahl der Parameter). Zurück: u, u′, u″
    an den Stellen x und ihre Ableitungen nach den Parametern (je eine Matrix Stellen × Parameter)."""
    breite = (len(theta) - 1) // 3
    a, w, b, c = theta[:breite], theta[breite:2 * breite], theta[2 * breite:3 * breite], theta[-1]
    spalte = x[:, None]
    t = np.tanh(spalte * w + b)
    s = 1.0 - t * t                                   # tanh′
    s1 = -2.0 * t * s                                 # tanh″
    s2 = -2.0 * s * (s - 2.0 * t * t)                 # tanh‴
    n0, n1, n2 = t @ a + c, (s * w) @ a, (s1 * w * w) @ a
    eins, null = np.ones_like(spalte), np.zeros_like(spalte)
    j0 = np.hstack([t, a * s * spalte, a * s, eins])
    j1 = np.hstack([s * w, a * (s + w * spalte * s1), a * w * s1, null])
    j2 = np.hstack([s1 * w * w, a * (2.0 * w * s1 + w * w * spalte * s2), a * w * w * s2, null])
    g, g1, g2 = x * (ROD_L - x), ROD_L - 2.0 * x, -2.0
    gs, g1s = g[:, None], g1[:, None]
    return (g * n0, g1 * n0 + g * n1, g2 * n0 + 2.0 * g1 * n1 + g * n2,
            gs * j0, g1s * j0 + gs * j1, g2 * j0 + 2.0 * g1s * j1 + gs * j2)


def loss(theta, x, f, art):
    """Loss und sein Gradient nach den Parametern. art = 'Deep Ritz': die Energie ∫ (½ u′² − f u) dx als Summe über
    die Stellen x. art = 'PINN': der Mittelwert von (u″ + f)² an denselben Stellen (Kollokationspunkte)."""
    u, u1, u2, j0, j1, j2 = network(theta, x)
    if art == "Deep Ritz":
        gewicht = ROD_L / len(x)
        return float(gewicht * np.sum(0.5 * u1 * u1 - f * u)), gewicht * (u1 @ j1 - f @ j0)
    rest = u2 + f
    return float(np.mean(rest * rest)), 2.0 * (rest @ j2) / len(x)


def relative_error(u, exakt):
    """Relativer Fehler ‖u − u*‖ / ‖u*‖ in der L²-Norm auf dem Gitter."""
    return float(np.sqrt(np.sum((u - exakt) ** 2) / np.sum(exakt ** 2)))


@functools.lru_cache(maxsize=8)
def train(kasten, art, breite=16, schritte=3000, rate=1e-2, punkte=200, saat=0, merke=(0, 30, 100)):
    """Training mit Adam auf punkte festen Stellen (Mitten gleicher Abschnitte), Lernrate mit Kosinus-Abfall. Zurück:
    Parameter, der Verlauf (Schritt, Loss, relativer Fehler gegen die exakte Lösung) alle 25 Schritte und die
    Parameter nach den Schritten in merke."""
    x = (np.arange(punkte) + 0.5) * ROD_L / punkte
    f = variation.source(x, kasten)
    fein = np.linspace(0.0, ROD_L, 401)
    exakt = variation.poisson_fixed(fein, kasten)
    theta = initial_parameters(breite, saat)
    m, v, verlauf, zwischen = np.zeros_like(theta), np.zeros_like(theta), [], {}
    for i in range(1, schritte + 1):
        wert, grad = loss(theta, x, f, art)
        if i - 1 in merke:
            zwischen[i - 1] = theta
        if i % 25 == 1:
            verlauf.append((i - 1, wert, relative_error(network(theta, fein)[0], exakt)))
        m, v = 0.9 * m + 0.1 * grad, 0.999 * v + 0.001 * grad * grad
        weite = rate * 0.5 * (1.0 + np.cos(np.pi * i / schritte))
        theta = theta - weite * (m / (1.0 - 0.9 ** i)) / (np.sqrt(v / (1.0 - 0.999 ** i)) + 1e-8)
    verlauf.append((schritte, loss(theta, x, f, art)[0], relative_error(network(theta, fein)[0], exakt)))
    return theta, np.array(verlauf), zwischen


def ritz_error(kasten, n):
    """Relativer Fehler der Ritz-Näherung aus n Sinus-Moden (functional, Schritt 7) als Vergleich."""
    fein = np.linspace(0.0, ROD_L, 401)
    _, _, koeff = variation.ritz(kasten, n)
    return relative_error(koeff @ variation.sine_modes(n, fein), variation.poisson_fixed(fein, kasten))


def gradient_check(breite=16, punkte=40):
    """Größte Abweichung der Gradienten beider Losses von zentralen Differenzen, relativ zum größten Eintrag."""
    x = (np.arange(punkte) + 0.5) * ROD_L / punkte
    f = variation.source(x, (0.3, 0.6))
    theta = initial_parameters(breite)
    groesste = 0.0
    for art in ("Deep Ritz", "PINN"):
        _, grad = loss(theta, x, f, art)
        einheit = np.eye(len(theta)) * 1e-6
        differenz = np.array([(loss(theta + e, x, f, art)[0] - loss(theta - e, x, f, art)[0]) / 2e-6 for e in einheit])
        groesste = max(groesste, float(np.abs(grad - differenz).max() / np.abs(grad).max()))
    return groesste


def network_text(kasten=(0.3, 0.6), breite=16, schritte=3000):
    """Fünf Zeilen: Aufbau und Gradientenprobe, Fehler und Energie von Deep Ritz, Fehler und Rest des PINN, Vergleich
    mit den Sinus-Moden, was ein neues f kostet."""
    fein = np.linspace(0.0, ROD_L, 2001)
    exakt = variation.poisson_fixed(fein, kasten)
    zeilen = []
    for art in ("Deep Ritz", "PINN"):
        theta, verlauf, _ = train(kasten, art, breite, schritte)
        u, _, u2, _, _, _ = network(theta, fein)
        energie = variation.dirichlet_energy(fein, u, kasten)
        rest = float(np.sqrt(np.mean((u2 + variation.source(fein, kasten)) ** 2)))
        zeilen.append(f"{art}: Loss {de(verlauf[0, 1], '.4f')} → {de(verlauf[-1, 1], '.4f')}, relativer Fehler {_prozent(verlauf[0, 2], 0)} → "
                      f"{_prozent(relative_error(u, exakt), 2)}, Energie E[u] = {de(energie, '.5f')}, Rest ‖u″ + f‖ = {de(rest, '.3f')}.")
    return "\n".join([
        f"Netz u = x(L − x)·N(x), N aus {breite} tanh-Neuronen: {3 * breite + 1} Parameter. Gradienten der beiden Losses gegen "
        f"Differenzenquotienten: größte relative Abweichung {'unter 1e-8' if gradient_check(breite) < 1e-8 else de(gradient_check(breite), '.0e')}.",
        *zeilen,
        f"Kleinste Energie E[u*] = {de(variation.minimal_energy(kasten), '.5f')}; die Energie jedes Ansatzes liegt darüber.",
        "Ritz-Verfahren mit N Sinus-Moden (lineares Gleichungssystem, kein Training): relativer Fehler "
        + ", ".join(f"{_prozent(ritz_error(kasten, n), 2)} (N = {n})" for n in (4, 8, 16)) + ".",
    ])


# ----- Schritt 4: der Lösungsoperator der Burgers-Gleichung, gelernt aus Paaren von Funktionen -----
def random_fields(anzahl, n, moden=4, staerke=0.5, saat=1):
    """Zufällige Anfangskurven auf [0, 2π): Summe der Moden k = 1 … moden mit normalverteilten Koeffizienten der
    Größe 1/k, jede Kurve auf den Effektivwert staerke gebracht. Mittelwert 0."""
    rng = np.random.default_rng(saat)
    x, k = 2.0 * np.pi * np.arange(n) / n, np.arange(1, moden + 1)
    u = (rng.normal(0.0, 1.0, (anzahl, moden)) / k) @ np.cos(np.outer(k, x)) + (rng.normal(0.0, 1.0, (anzahl, moden)) / k) @ np.sin(np.outer(k, x))
    return staerke * u / np.sqrt(np.mean(u * u, axis=1, keepdims=True))


@functools.lru_cache(maxsize=4)
def operator_data(nu=0.05, dauer=0.5, lagen=8, moden=4, staerke=0.5, n_fein=256, training=200, test=100):
    """Daten: Lösungen der Burgers-Gleichung zu den Zeiten 0, T/lagen, …, T auf n_fein Punkten (pseudospektraler
    Löser aus Schritt 1). Training und Test aus derselben Verteilung, dazu die Testkurven mit doppelter Amplitude.
    Jedes Feld hat die Form (Kurven, Zeiten, Punkte)."""
    zeiten = tuple(np.linspace(0.0, dauer, lagen + 1))
    loese = lambda u0: np.moveaxis(nonlinear.burgers_solve(u0, nu, zeiten, dt=2.5e-3), 0, 1)
    probe = random_fields(test, n_fein, moden, staerke, saat=2)
    return {"Training": loese(random_fields(training, n_fein, moden, staerke, saat=1)), "Test": loese(probe),
            "doppelt": loese(2.0 * probe)}


def channels(u, grad):
    """Punktweise Kanäle u, u², …, u^grad (die feste Anhebung vor dem Fourier-Layer)."""
    return [u ** p for p in range(1, grad + 1)]


def fit_layer(ein, aus, grad=2, k_max=20, daempfung=1e-8):
    """Fourier-Layer û_aus(k) = Σⱼ Rⱼ(k)·F[Kanal j](k) für k ≤ k_max: je Wellenzahl eine lineare Ausgleichsrechnung
    über alle Paare (ein, aus), mit kleiner Dämpfung. Zurück: R mit der Form (k_max + 1, Kanäle)."""
    n = ein.shape[1]
    a = np.stack([fft.rfft(kanal, axis=1)[:, :k_max + 1] for kanal in channels(ein, grad)], axis=2) / n
    y = fft.rfft(aus, axis=1)[:, :k_max + 1] / n
    a = np.moveaxis(a, 1, 0)                                                  # Wellenzahl, Paare, Kanäle
    normal = np.conj(np.swapaxes(a, 1, 2)) @ a + daempfung * np.eye(grad)
    rechts = np.conj(np.swapaxes(a, 1, 2)) @ y.T[:, :, None]
    gewichte = np.linalg.solve(normal, rechts)[:, :, 0]
    gewichte[0] = 0.0                                                         # der Mittelwert bleibt 0
    return gewichte


def apply_layer(gewichte, u):
    """Wendet den Fourier-Layer auf Kurven mit beliebig vielen Gitterpunkten an: Die Gewichte gehören zu
    Wellenzahlen, nicht zu Gitterpunkten."""
    n = u.shape[1]
    k_max, grad = gewichte.shape[0] - 1, gewichte.shape[1]
    spektrum = np.zeros((u.shape[0], n // 2 + 1), dtype=complex)
    for j, kanal in enumerate(channels(u, grad)):
        spektrum[:, :k_max + 1] += fft.rfft(kanal, axis=1)[:, :k_max + 1] * gewichte[:, j]
    return fft.irfft(spektrum, n, axis=1)


def rollout(gewichte, u, lagen):
    """Derselbe Layer lagen-mal hintereinander (geteilte Gewichte): jeder Layer ein Zeitschritt T/lagen."""
    for _ in range(lagen):
        u = apply_layer(gewichte, u)
    return u


def fit_stencil(ein, aus, grad=2, halb=4):
    """Faltung auf dem Gitter als Vergleich: Der Wert am Punkt i ist eine Linearkombination der Kanäle an den
    Punkten i − halb … i + halb. Die Gewichte gehören zu Gitterpunkten."""
    spalten = [np.roll(kanal, s, axis=1).ravel() for kanal in channels(ein, grad) for s in range(-halb, halb + 1)]
    return np.linalg.lstsq(np.stack(spalten, axis=1), aus.ravel(), rcond=None)[0]


def apply_stencil(gewichte, u, grad=2, halb=4):
    """Wendet die Faltung mit denselben Gewichten auf ein beliebiges Gitter an."""
    spalten = [np.roll(kanal, s, axis=1) for kanal in channels(u, grad) for s in range(-halb, halb + 1)]
    return np.tensordot(np.stack(spalten, axis=2), gewichte, axes=1)


def mean_error(vorhersage, wahr):
    """Mittlerer relativer L²-Fehler über alle Kurven."""
    return float(np.mean(np.linalg.norm(vorhersage - wahr, axis=1) / np.linalg.norm(wahr, axis=1)))


@functools.lru_cache(maxsize=4)
def operator_models(nu=0.05, dauer=0.5, lagen=8, moden=4, staerke=0.5, grob=4):
    """Vier Modelle, trainiert auf jedem grob-ten Gitterpunkt: linearer Multiplikator je Wellenzahl (Baseline),
    ein Fourier-Layer auf (u, u²) für die ganze Zeit T, derselbe Aufbau für T/lagen und lagen-mal angewendet, und
    die Faltung auf dem Gitter. Zurück: Name → Funktion, die Anfangskurven auf Vorhersagen abbildet."""
    daten = operator_data(nu, dauer, lagen, moden, staerke)["Training"][:, :, ::grob]
    start, ende = daten[:, 0], daten[:, -1]
    n = start.shape[1]
    linear = fit_layer(start, ende, grad=1)
    einzeln = fit_layer(start, ende, grad=2)
    schritt = fit_layer(daten[:, :-1].reshape(-1, n), daten[:, 1:].reshape(-1, n), grad=2)
    faltung = fit_stencil(start, ende)
    return {"linearer Multiplikator": lambda u: apply_layer(linear, u),
            "1 Fourier-Layer auf (u, u²)": lambda u: apply_layer(einzeln, u),
            f"{lagen} Fourier-Layer auf (u, u²)": lambda u: rollout(schritt, u, lagen),
            "Faltung auf dem Gitter, (u, u²)": lambda u: apply_stencil(faltung, u)}, schritt


def operator_errors(nu=0.05, dauer=0.5, lagen=8, moden=4, staerke=0.5, grob=4):
    """Fehler jedes Modells in drei Prüfungen: Testkurven auf dem Trainingsgitter, auf dem feinen Gitter und mit
    doppelter Amplitude. Zurück: Name → drei Fehler."""
    daten = operator_data(nu, dauer, lagen, moden, staerke)
    modelle, _ = operator_models(nu, dauer, lagen, moden, staerke, grob)
    test, doppelt = daten["Test"], daten["doppelt"]
    return {name: (mean_error(modell(test[:, 0, ::grob]), test[:, -1, ::grob]), mean_error(modell(test[:, 0]), test[:, -1]),
                   mean_error(modell(doppelt[:, 0, ::grob]), doppelt[:, -1, ::grob])) for name, modell in modelle.items()}


def multiplier_theory(k, nu, tau):
    """Erste Ordnung in τ: u(t + τ) ≈ e^(ντ∂ₓ²)[u − τ ∂ₓ(u²/2)], also R₁(k) ≈ e^(−νk²τ) und
    R₂(k) ≈ −(ikτ/2)·e^(−νk²τ)."""
    daempfung = np.exp(-nu * k * k * tau)
    return daempfung, -0.5 * k * tau * daempfung


def operator_text(nu=0.05, dauer=0.5, lagen=8, moden=4, staerke=0.5, grob=4):
    """Fünf Zeilen: die Daten, die Fehler der vier Modelle in den drei Prüfungen, die gelernten Gewichte gegen die
    Formel erster Ordnung, die Zahl der Gewichte."""
    daten = operator_data(nu, dauer, lagen, moden, staerke)
    training, test = daten["Training"], daten["Test"]
    n_fein = training.shape[2]
    exakt = nonlinear.cole_hopf(test[0, 0], nu, dauer)
    fehler = operator_errors(nu, dauer, lagen, moden, staerke, grob)
    _, schritt = operator_models(nu, dauer, lagen, moden, staerke, grob)
    k = np.arange(1, 9)
    r1, r2 = multiplier_theory(k, nu, dauer / lagen)
    return "\n".join([
        f"Daten: {training.shape[0]} Anfangskurven zum Training, {test.shape[0]} zum Test, je aus {moden} Moden mit Effektivwert "
        f"{de(staerke, 'g')}; Lösung der Burgers-Gleichung (ν = {de(nu, 'g')}) bis T = {de(dauer, 'g')}. Löser gegen Cole-Hopf an einer Kurve: "
        f"{de(float(np.abs(test[0, -1] - exakt).max()), '.0e')}. Ohne Modell (u(T) = u₀): Fehler {_prozent(mean_error(test[:, 0], test[:, -1]))}.",
        f"Mittlerer relativer Fehler: Test auf {n_fein // grob} Punkten (Trainingsgitter) / Test auf {n_fein} Punkten / doppelte Amplitude:",
        *[f"  {name}: {_prozent(e[0])} / {_prozent(e[1])} / {_prozent(e[2])}" for name, e in fehler.items()],
        f"Gelernte Gewichte des Layers für τ = T/{lagen}, k = 1 … 8: größte Abweichung von e^(−νk²τ) im Kanal u: "
        f"{de(float(np.abs(schritt[1:9, 0] - r1).max()), '.3f')}; von −(ikτ/2)·e^(−νk²τ) im Kanal u²: {de(float(np.abs(schritt[1:9, 1] - 1j * r2).max()), '.3f')}.",
        f"Gewichte: {schritt.shape[0] - 1} Wellenzahlen × {schritt.shape[1]} Kanäle, komplex. Sie hängen nicht von der Zahl der Gitterpunkte ab.",
    ])
