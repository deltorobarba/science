"""Notebook analysis: zwei nichtlineare PDEs auf periodischen Gebieten.

In einer nichtlinearen PDE gilt das Superpositionsprinzip nicht mehr: Die Moden koppeln, eine Basis aus
Eigenfunktionen löst die Gleichung nicht. Dieses Modul rechnet die Burgers-Gleichung ∂ₜu + u ∂ₓu = ν ∂ₓ²u auf
[0, 2π) (Charakteristiken, Brechzeit, Stoß, Lösung mit einem pseudospektralen Verfahren, exakte Lösung über die
Cole-Hopf-Transformation, Energie im Grenzfall ν → 0, Spektrum) und die Navier-Stokes-Gleichung in zwei Dimensionen
in der Wirbelform ∂ₜω + v·∇ω = ν Δω auf [0, 2π)² (zwei Scherschichten, die sich zu Wirbeln aufrollen, Energie und
Enstrophie, Spektrum, Probe am Taylor-Green-Wirbel). Beide Löser rechnen die Ableitungen im Fourier-Raum, das
Produkt im Ortsraum und die Zeit mit einem Runge-Kutta-Verfahren 4. Ordnung, das den linearen Teil exakt behandelt.
Schritte 12 und 13 des Notebooks. Keine Daten von außen.
"""
import functools

import numpy as np
from scipy import fft
from scipy.optimize import brentq

from brackets import de                              # aus dem Ordner des Notebooks quotients


def _klein(wert):
    """Kleine Abweichung als Text mit einer geltenden Stelle. Werte an der Rundungsgrenze hängen vom Rechner ab und
    erscheinen deshalb nur als Schranke."""
    return "unter 1e-12" if wert < 1e-12 else de(wert, ".0e")


def _prozent(wert):
    return de(100.0 * wert, ".1f") + " %"


def _schritte(nichtlinear, daempfung, start, zeiten, dt):
    """Zeitschritte für ∂ₜû = −daempfung·û + nichtlinear(û) im Fourier-Raum: Der lineare Teil steht als Faktor
    e^(−daempfung·t) exakt in der Formel (integrierender Faktor), der nichtlineare läuft mit dem klassischen
    Runge-Kutta-Verfahren. Zurück: û zu jeder Zeit in zeiten (aufsteigend)."""
    feld, t, ausgabe = start, 0.0, []
    for ziel in zeiten:
        n = int(np.ceil((ziel - t) / dt - 1e-9))
        if n > 0:
            h = (ziel - t) / n
            halb = np.exp(-daempfung * h / 2.0)
            ganz = halb * halb
            for _ in range(n):
                a = h * nichtlinear(feld)
                b = h * nichtlinear(halb * (feld + a / 2.0))
                c = h * nichtlinear(halb * feld + b / 2.0)
                d = h * nichtlinear(ganz * feld + halb * c)
                feld = ganz * feld + (ganz * a + 2.0 * halb * (b + c) + d) / 6.0
        t = ziel
        ausgabe.append(feld)
    return ausgabe


# ----- Schritt 12: Burgers-Gleichung ∂ₜu + u ∂ₓu = ν ∂ₓ²u auf [0, 2π) -----
def periodic_grid(n):
    """Periodisches Gitter auf [0, 2π) und die Wellenzahlen k = 0, 1, …, n/2 der reellen Fourier-Transformation."""
    return 2.0 * np.pi * np.arange(n) / n, fft.rfftfreq(n, 1.0 / n)


def burgers_solve(u0, nu, zeiten, dt=1e-3):
    """Pseudospektrale Lösung der Burgers-Gleichung in der Erhaltungsform ∂ₜu + ∂ₓ(u²/2) = ν ∂ₓ²u: u² im Ortsraum,
    Ableitungen im Fourier-Raum, die oberen Wellenzahlen des Produkts werden gestrichen (2/3-Regel gegen Aliasing).
    Zurück: Feld mit einer Zeile je Zeit. u0 darf auch viele Kurven enthalten (eine je Zeile); dann hat das
    Ergebnis die Form (Zeiten, Kurven, Punkte)."""
    u0 = np.asarray(u0, dtype=float)
    n = u0.shape[-1]
    k = fft.rfftfreq(n, 1.0 / n)
    maske = k < n / 3.0
    nichtlinear = lambda uh: -0.5j * k * maske * fft.rfft(fft.irfft(uh, n) ** 2)
    return np.array([fft.irfft(uh, n) for uh in _schritte(nichtlinear, nu * k * k, fft.rfft(u0) * maske, zeiten, dt)])


def cole_hopf(u0, nu, t):
    """Exakte Lösung über die Cole-Hopf-Transformation u = −2ν ∂ₓφ/φ: φ löst die lineare Wärmeleitungsgleichung
    ∂ₜφ = ν ∂ₓ²φ mit φ(x, 0) = exp(−U₀(x)/(2ν)), U₀ eine Stammfunktion von u₀ (u₀ mit Mittelwert 0). Mit dem
    Wärmeleitungskern wird daraus u(x, t) = ∫ ((x − y)/t) w dy / ∫ w dy mit dem Gewicht
    w = exp(−(x − y)²/(4νt) − U₀(y)/(2ν)). Alle Gewichte sind positiv, die Summe ist auch für kleine ν stabil."""
    if t == 0:
        return np.array(u0, dtype=float)
    n = len(u0)
    k = fft.rfftfreq(n, 1.0 / n)
    stamm = fft.irfft(np.where(k > 0, fft.rfft(u0) / (1j * np.where(k > 0, k, 1.0)), 0.0), n)
    seiten = max(1, int(np.ceil(6.0 * np.sqrt(4.0 * nu * t) / (2.0 * np.pi))))      # Perioden links und rechts
    y = 2.0 * np.pi * np.arange(-seiten * n, (seiten + 1) * n) / n
    last = np.tile(stamm, 2 * seiten + 1) / (2.0 * nu)
    x = 2.0 * np.pi * np.arange(n) / n
    u = np.empty(n)
    for teil in np.array_split(np.arange(n), max(1, n * len(y) // 2_000_000)):
        abstand = x[teil, None] - y[None, :]
        exponent = -abstand ** 2 / (4.0 * nu * t) - last[None, :]
        gewicht = np.exp(exponent - exponent.max(axis=1, keepdims=True))
        u[teil] = (abstand * gewicht).sum(axis=1) / (t * gewicht.sum(axis=1))
    return u


def breaking_time(u0_funktion, n=20001):
    """Brechzeit t* = −1 / min u₀′: Dort kreuzen sich zum ersten Mal zwei Charakteristiken."""
    x = np.linspace(0.0, 2.0 * np.pi, n)
    return float(-1.0 / np.gradient(u0_funktion(x), x).min())


def shock_state(t):
    """Stoß der Lösung zu u₀ = sin x im Grenzfall ν → 0 (t > 1): Er steht bei x = π. Zurück: Startpunkt x₀* der
    Charakteristik, die zur Zeit t von links eintrifft (x₀ + t sin x₀ = π), und der Wert u = sin x₀* links vom Stoß."""
    x0 = brentq(lambda s: s + t * np.sin(s) - np.pi, 1e-9, np.pi - 1e-6)
    return x0, float(np.sin(x0))


def inviscid_energy(t):
    """Energie ½⟨u²⟩ (Mittel über das Gebiet) der Lösung zu u₀ = sin x im Grenzfall ν → 0: bis t = 1 erhalten, danach
    das Integral über die Charakteristiken, die den Stoß noch nicht erreicht haben."""
    if t <= 1.0:
        return 0.25
    x0, _ = shock_state(t)
    return float((x0 / 2.0 - np.sin(2.0 * x0) / 4.0 + t * np.sin(x0) ** 3 / 3.0) / (2.0 * np.pi))


def energy_1d(u):
    """Energie ½⟨u²⟩ als Mittel über das Gitter."""
    return float(0.5 * np.mean(u * u))


def amplitudes(u):
    """Amplituden der Moden k = 1, 2, …: 2|û_k|/n, also 1 für u = sin x."""
    return 2.0 * np.abs(fft.rfft(u))[1:] / len(u)


def steepest(u):
    """Ort und Wert der steilsten fallenden Flanke (kleinstes ∂ₓu, spektral abgeleitet)."""
    n = len(u)
    ux = fft.irfft(1j * fft.rfftfreq(n, 1.0 / n) * fft.rfft(u), n)
    j = int(np.argmin(ux))
    return 2.0 * np.pi * j / n, float(ux[j])


def burgers_text(nu=0.02, t_ende=2.0, versatz=0.5, n=1024):
    """Fünf Zeilen: Brechzeit, Löser gegen Cole-Hopf, Stoß (Werte, Steilheit, Geschwindigkeit), Energie für kleiner
    werdende Viskosität, Verteilung der Energie auf die Moden."""
    x, _ = periodic_grid(n)
    u0 = np.sin(x)
    zeiten = (0.5, 1.0, t_ende)
    num = burgers_solve(u0, nu, zeiten)
    exakt = np.array([cole_hopf(u0, nu, t) for t in zeiten])
    _, u_links = shock_state(t_ende)
    _, steil = steepest(exakt[-1])
    ort, _ = steepest(burgers_solve(versatz + u0, nu, (t_ende,))[0])
    energien = {wert: energy_1d(cole_hopf(u0, wert, t_ende)) for wert in (4 * nu, 2 * nu, nu, nu / 2)}
    anteil = lambda u: 1.0 - amplitudes(u)[0] ** 2 / np.sum(amplitudes(u) ** 2)
    return "\n".join([
        f"u₀ = sin x: Brechzeit t* = −1/min u₀′ = {de(breaking_time(np.sin), '.3f')}. Ohne Viskosität wäre die Lösung danach "
        "mehrdeutig; die schwache Lösung hat dort einen Stoß.",
        f"Pseudospektraler Löser (n = {n}, ν = {de(nu, 'g')}) gegen Cole-Hopf: größte Abweichung bei t = {de(t_ende, 'g')}: "
        f"{de(float(np.abs(num - exakt)[-1].max()), '.0e')}.",
        f"Stoß bei t = {de(t_ende, 'g')}: Sprung von +{de(u_links, '.4f')} auf −{de(u_links, '.4f')} (Wurzel von u = sin(u·t)), "
        f"steilste Flanke ∂ₓu = {de(steil, '.1f')} (Formel −u²/(2ν) = {de(-u_links ** 2 / (2 * nu), '.1f')}). Mit u₀ = {de(versatz, 'g')} + sin x "
        f"steht er bei x = {de(ort, '.2f')}; Rankine-Hugoniot: π + {de(versatz, 'g')}·t = {de(np.pi + versatz * t_ende, '.2f')}.",
        f"Energie ½⟨u²⟩ bei t = {de(t_ende, 'g')}: " + ", ".join(f"{de(e, '.4f')} (ν = {de(wert, 'g')})" for wert, e in energien.items())
        + f"; Grenzwert ν → 0: {de(inviscid_energy(t_ende), '.4f')}. Start: 0,2500; Wärmeleitung allein mit ν = {de(nu, 'g')}: "
        f"{de(0.25 * np.exp(-2 * nu * t_ende), '.4f')}.",
        "Anteil der Energie außerhalb der Mode k = 1: "
        + ", ".join(f"{_prozent(anteil(u))} (t = {de(t, 'g')})" for t, u in zip(zeiten, exakt)) + "; am Start 0 %.",
    ])


# ----- Schritt 13: Navier-Stokes in zwei Dimensionen, Wirbelform ∂ₜω + v·∇ω = ν Δω auf [0, 2π)² -----
def _wellenzahlen(n):
    kx, ky = np.meshgrid(fft.fftfreq(n, 1.0 / n), fft.rfftfreq(n, 1.0 / n), indexing="ij")
    k2 = kx ** 2 + ky ** 2
    return kx, ky, k2, np.where(k2 > 0, 1.0 / np.where(k2 > 0, k2, 1.0), 0.0)


def shear_layers(n=128, dicke=np.pi / 15.0, stoerung=0.05):
    """Wirbelstärke ω = ∂ₓv_y − ∂_y v_x zweier Scherschichten: v_x = tanh((y − π/2)/δ) in der unteren Hälfte und
    tanh((3π/2 − y)/δ) in der oberen, dazu die kleine Störung v_y = ε sin x. Achsen: erste x, zweite y."""
    x = 2.0 * np.pi * np.arange(n) / n
    gx, gy = np.meshgrid(x, x, indexing="ij")
    schicht = np.where(gy <= np.pi, -1.0 / np.cosh((gy - np.pi / 2.0) / dicke) ** 2, 1.0 / np.cosh((3.0 * np.pi / 2.0 - gy) / dicke) ** 2)
    return stoerung * np.cos(gx) + schicht / dicke


def taylor_green(n, nu, t):
    """Taylor-Green-Wirbel ω = 2 cos x cos y · e^(−2νt): eine exakte Lösung, in der v·∇ω verschwindet."""
    x = 2.0 * np.pi * np.arange(n) / n
    return 2.0 * np.outer(np.cos(x), np.cos(x)) * np.exp(-2.0 * nu * t)


def velocity(omega):
    """Geschwindigkeit aus der Wirbelstärke: Stromfunktion ψ mit Δψ = −ω, dann v = (∂_yψ, −∂ₓψ). So ist div v = 0
    von selbst erfüllt. Zurück: v_x, v_y, ψ."""
    n = omega.shape[0]
    kx, ky, _, invers = _wellenzahlen(n)
    psi = fft.rfft2(omega) * invers
    form = (n, n)
    return fft.irfft2(1j * ky * psi, s=form), fft.irfft2(-1j * kx * psi, s=form), fft.irfft2(psi, s=form)


def navier_stokes(omega0, nu, zeiten, dt=0.02):
    """Pseudospektrale Lösung der Wirbelgleichung: v und ∇ω im Fourier-Raum, das Produkt v·∇ω im Ortsraum, mit der
    2/3-Regel. Zurück: Feld mit einem Bild je Zeit."""
    n = omega0.shape[0]
    kx, ky, k2, invers = _wellenzahlen(n)
    maske = (np.abs(kx) < n / 3.0) & (np.abs(ky) < n / 3.0)
    form = (n, n)

    def nichtlinear(wh):
        psi = wh * invers
        vx, vy = fft.irfft2(1j * ky * psi, s=form), fft.irfft2(-1j * kx * psi, s=form)
        wx, wy = fft.irfft2(1j * kx * wh, s=form), fft.irfft2(1j * ky * wh, s=form)
        return -(maske * fft.rfft2(vx * wx + vy * wy))

    return np.array([fft.irfft2(wh, s=form) for wh in _schritte(nichtlinear, nu * k2, fft.rfft2(omega0) * maske, zeiten, dt)])


@functools.lru_cache(maxsize=8)
def shear_run(nu, zeiten, n=128, dicke=np.pi / 15.0, stoerung=0.05):
    """Die Scherschichten zu den Zeiten in zeiten (Tupel); das Ergebnis wird gemerkt, Text und Bild teilen es."""
    return navier_stokes(shear_layers(n, dicke, stoerung), nu, zeiten)


def flow_energy(omega):
    """Energie ½⟨|v|²⟩ und Enstrophie ½⟨ω²⟩ als Mittel über das Gebiet."""
    vx, vy, _ = velocity(omega)
    return float(0.5 * np.mean(vx ** 2 + vy ** 2)), float(0.5 * np.mean(omega ** 2))


def energy_spectrum(omega):
    """Energiespektrum E(k): Energie aller Moden mit Betrag der Wellenzahl in [k − ½, k + ½), k = 1, 2, …, n/3."""
    n = omega.shape[0]
    kx, ky, k2, invers = _wellenzahlen(n)
    gewicht = np.where(ky > 0, 2.0, 1.0)                 # die reelle Transformation speichert nur k_y ≥ 0
    dichte = 0.5 * gewicht * np.abs(fft.rfft2(omega) / n ** 2) ** 2 * invers
    schale = np.rint(np.sqrt(k2)).astype(int)
    k = np.arange(1, n // 3)
    return k, np.array([dichte[schale == wert].sum() for wert in k])


def divergence(omega):
    """Größter Betrag von div v auf dem Gitter (spektral abgeleitet)."""
    n = omega.shape[0]
    kx, ky, _, _ = _wellenzahlen(n)
    vx, vy, _ = velocity(omega)
    return float(np.abs(fft.irfft2(1j * kx * fft.rfft2(vx) + 1j * ky * fft.rfft2(vy), s=(n, n))).max())


def term_ratio(omega, nu):
    """Verhältnis der Normen des nichtlinearen Terms v·∇ω und des Reibungsterms ν Δω."""
    n = omega.shape[0]
    kx, ky, k2, _ = _wellenzahlen(n)
    wh = fft.rfft2(omega)
    vx, vy, _ = velocity(omega)
    transport = vx * fft.irfft2(1j * kx * wh, s=(n, n)) + vy * fft.irfft2(1j * ky * wh, s=(n, n))
    return float(np.linalg.norm(transport) / np.linalg.norm(nu * fft.irfft2(k2 * wh, s=(n, n))))


def reynolds(nu, tempo=1.0, laenge=2.0 * np.pi):
    """Reynolds-Zahl Re = U·L/ν mit der Geschwindigkeit U der Ströme und der Länge L des Gebiets."""
    return tempo * laenge / nu


def navier_stokes_text(nu=1e-3, nu_zaeh=2e-2, t_ende=8.0, n=128):
    """Fünf Zeilen: Probe am Taylor-Green-Wirbel, Reynolds-Zahl und Größe der Terme, Energie und Enstrophie bei
    kleiner und großer Viskosität, Anteil der kleinen Skalen, Divergenz."""
    probe = navier_stokes(taylor_green(64, 0.05, 0.0), 0.05, (2.0,))[0]
    start = shear_layers(n)
    ende, ende_zaeh = shear_run(nu, (t_ende,), n)[0], shear_run(nu_zaeh, (t_ende,), n)[0]
    e0, z0 = flow_energy(start)
    zeilen = []
    for wert, feld in ((nu, ende), (nu_zaeh, ende_zaeh)):
        e1, z1 = flow_energy(feld)
        zeilen.append(f"Re = {de(reynolds(wert), '.0f')}: Energie {de(e0, '.4f')} → {de(e1, '.4f')} ({_prozent(e1 / e0 - 1)}), Enstrophie "
                      f"{de(z0, '.3f')} → {de(z1, '.3f')} ({_prozent(z1 / z0 - 1)})")
    k, _ = energy_spectrum(start)
    fein = lambda feld: float((k ** 2 * energy_spectrum(feld)[1])[k >= 8].sum() / (k ** 2 * energy_spectrum(feld)[1]).sum())
    return "\n".join([
        f"Probe am Taylor-Green-Wirbel (ν = 0,05, t = 2): größte Abweichung von 2 cos x cos y · e^(−2νt): "
        f"{_klein(float(np.abs(probe - taylor_green(64, 0.05, 2.0)).max()))}.",
        f"Zwei Scherschichten, U = 1, L = 2π, Gitter {n} × {n}: Re = U·L/ν = {de(reynolds(nu), '.0f')} bei ν = {de(nu, 'g')} und "
        f"{de(reynolds(nu_zaeh), '.0f')} bei ν = {de(nu_zaeh, 'g')}. Verhältnis ‖v·∇ω‖ / ‖ν Δω‖ am Start: {de(term_ratio(start, nu), '.1f')} und "
        f"{de(term_ratio(start, nu_zaeh), '.2f')}.",
        f"Bis t = {de(t_ende, 'g')}: " + "; ".join(zeilen) + ".",
        f"Anteil der Enstrophie in Wellenzahlen k ≥ 8: am Start {_prozent(fein(start))}, am Ende {_prozent(fein(ende))} (Re = "
        f"{de(reynolds(nu), '.0f')}) und {_prozent(fein(ende_zaeh))} (Re = {de(reynolds(nu_zaeh), '.0f')}).",
        f"Größter Betrag von div v am Ende: {_klein(divergence(ende))}. Größte Wirbelstärke: am Start {de(float(np.abs(start).max()), '.2f')}, "
        f"am Ende {de(float(np.abs(ende).max()), '.2f')}.",
    ])
