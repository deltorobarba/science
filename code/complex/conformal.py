"""Notebook complex: Konforme Abbildungen und ebene Potentialströmung.

Eine ebene Strömung ohne Reibung, Quellen und Wirbel hat ein komplexes Potential w(z) = φ + iψ: holomorph, mit dem
Geschwindigkeitspotential φ, der Stromfunktion ψ und der Geschwindigkeit u − iv = w′(z). Dieses Modul berechnet die
Strömung um einen Zylinder mit und ohne Zirkulation (Staupunkte, Kraft nach Blasius als Residuum), bildet den Kreis mit
der Joukowski-Abbildung ζ = z + 1/z auf ein Tragflügelprofil ab, bestimmt die Zirkulation aus der Kutta-Bedingung und
daraus den Auftrieb. Schritt 7 des Notebooks. Einheiten: Anströmung U = 1, Dichte ρ = 1. Keine Daten von außen.
"""
import numpy as np

from brackets import de                              # aus dem Ordner des Notebooks lie
from contour import loop_integral
from holomorphic import cde, klein

U, RHO = 1.0, 1.0                                    # Anströmung von links und Dichte, dimensionslos


# ----- Zylinder: w = U(z + R²/z) − iΓ/(2π) log z -----
def cylinder_potential(z, radius=1.0, gamma=0.0):
    """Komplexes Potential der Strömung um den Zylinder |z| = radius mit der Zirkulation gamma (gegen den Uhrzeigersinn
    positiv)."""
    return U * (z + radius ** 2 / z) - 1j * gamma / (2 * np.pi) * np.log(z)


def cylinder_velocity(z, radius=1.0, gamma=0.0):
    """w′(z) = u − iv für die Strömung um den Zylinder."""
    return U * (1 - radius ** 2 / z ** 2) - 1j * gamma / (2 * np.pi * z)


def cylinder_stagnation(radius=1.0, gamma=0.0):
    """Staupunkte, die Nullstellen von z²·w′(z) = U z² − iΓ/(2π) z − U R²."""
    return np.roots([U, -1j * gamma / (2 * np.pi), -U * radius ** 2])


def blasius_force(geschwindigkeit, kontur, ableitung):
    """Kraft auf den Körper nach Blasius: F_x − i F_y = (iρ/2) ∮ w′(z)² dz längs einer Kurve um den Körper. Nur das
    Residuum im Unendlichen trägt bei, deshalb darf die Kurve weit außen liegen."""
    f = 1j * RHO / 2 * loop_integral(lambda z: geschwindigkeit(z) ** 2, kontur, ableitung)
    return f.real, -f.imag


# ----- Joukowski-Profil: ζ = z + 1/z, Kreis durch z = 1 -----
def joukowski(z):
    """Die Joukowski-Abbildung ζ = z + 1/z; sie ist konform außer bei z = ±1, wo dζ/dz = 1 − 1/z² verschwindet."""
    return z + 1 / z


def inverse_joukowski(zeta, mitte):
    """Urbild von ζ außerhalb des Kreises um mitte durch z = 1: von den beiden Lösungen von z² − ζz + 1 = 0 (ihr
    Produkt ist 1) die mit dem größeren Abstand von mitte."""
    zeta = np.asarray(zeta, dtype=complex)
    wurzel = np.sqrt(zeta ** 2 - 4)
    z1, z2 = (zeta + wurzel) / 2, (zeta - wurzel) / 2
    return np.where(np.abs(z1 - mitte) >= np.abs(z2 - mitte), z1, z2)


def profile_circle(dicke=0.1, woelbung=0.1):
    """Mittelpunkt c₀ = −dicke + i·woelbung und Radius R = |1 − c₀| des Kreises, der durch z = 1 geht."""
    mitte = complex(-dicke, woelbung)
    return mitte, abs(1 - mitte)


def kutta_gamma(mitte, radius, alpha):
    """Zirkulation aus der Kutta-Bedingung: Der hintere Staupunkt liegt bei z = 1, der Hinterkante ζ = 2.
    Auf dem Kreis ist w′ e^(iθ) = 2iU sin(θ − α) − iΓ/(2πR), also Γ = 4πUR sin(θ_H − α) mit θ_H = arg(1 − c₀)."""
    return 4 * np.pi * U * radius * np.sin(np.angle(1 - mitte) - alpha)


def airfoil_potential(z, mitte, radius, alpha, gamma):
    """Komplexes Potential um den Kreis in der z-Ebene bei Anströmung unter dem Winkel alpha."""
    s = z - mitte
    return U * (s * np.exp(-1j * alpha) + radius ** 2 * np.exp(1j * alpha) / s) - 1j * gamma / (2 * np.pi) * np.log(s)


def airfoil_velocity_z(z, mitte, radius, alpha, gamma):
    """dw/dz in der Kreisebene."""
    s = z - mitte
    return U * (np.exp(-1j * alpha) - radius ** 2 * np.exp(1j * alpha) / s ** 2) - 1j * gamma / (2 * np.pi * s)


def airfoil_velocity(z, mitte, radius, alpha, gamma):
    """dw/dζ = (dw/dz)/(dζ/dz): die Geschwindigkeit u − iv am Profil, aufgeschrieben am Urbild z."""
    return airfoil_velocity_z(z, mitte, radius, alpha, gamma) / (1 - 1 / z ** 2)


def airfoil_force(mitte, radius, alpha, gamma):
    """Kraft auf das Profil nach Blasius, F_x − i F_y = (iρ/2) ∮ (dw/dζ)² dζ = (iρ/2) ∮ (dw/dz)²/(dζ/dz) dz, auf dem
    Kreis |z − c₀| = 2R in der Kreisebene."""
    f = lambda z: airfoil_velocity_z(z, mitte, radius, alpha, gamma) ** 2 / (1 - 1 / z ** 2)
    kontur = lambda t: mitte + 2 * radius * np.exp(1j * t)
    wert = 1j * RHO / 2 * loop_integral(f, kontur, lambda t: 2j * radius * np.exp(1j * t))
    return wert.real, -wert.imag


def chord(mitte, radius):
    """Länge des Profils in Richtung der x-Achse (Sehne)."""
    profil = joukowski(mitte + radius * np.exp(1j * np.linspace(0, 2 * np.pi, 4000)))
    return float(profil.real.max() - profil.real.min())


def lift_drag(kraft, alpha):
    """Auftrieb (senkrecht zur Anströmung e^(iα)) und Widerstand (längs der Anströmung) aus der Kraft (F_x, F_y)."""
    fx, fy = kraft
    return -fx * np.sin(alpha) + fy * np.cos(alpha), fx * np.cos(alpha) + fy * np.sin(alpha)


def lift_coefficient(mitte, radius, alpha):
    """Auftriebsbeiwert c_L = Auftrieb / (½ρU² · Sehne) mit der Zirkulation aus der Kutta-Bedingung."""
    kraft = airfoil_force(mitte, radius, alpha, kutta_gamma(mitte, radius, alpha))
    return lift_drag(kraft, alpha)[0] / (0.5 * RHO * U ** 2 * chord(mitte, radius))


def flow_text(zirkulation=-2 * np.pi, dicke=0.1, woelbung=0.1, anstellwinkel=8.0):
    """Fünf Zeilen: Zylinder ohne und mit Zirkulation (Staupunkte, Kraft), konforme Invarianz der Laplace-Gleichung,
    Kutta-Bedingung und Auftrieb des Joukowski-Profils."""
    kreis = (lambda t: 3 * np.exp(1j * t), lambda t: 3j * np.exp(1j * t))
    stau0 = cylinder_stagnation()
    f0 = blasius_force(cylinder_velocity, *kreis)
    stau = cylinder_stagnation(gamma=zirkulation)
    f1 = blasius_force(lambda z: cylinder_velocity(z, gamma=zirkulation), *kreis)
    mitte, radius = profile_circle(dicke, woelbung)
    alpha = np.radians(anstellwinkel)
    gamma = kutta_gamma(mitte, radius, alpha)
    kraft = airfoil_force(mitte, radius, alpha, gamma)
    auftrieb, widerstand = lift_drag(kraft, alpha)
    sehne = chord(mitte, radius)
    # konforme Invarianz: ψ in der ζ-Ebene, über das Urbild berechnet, ist harmonisch
    psi = lambda zeta: airfoil_potential(inverse_joukowski(zeta, mitte), mitte, radius, alpha, gamma).imag
    zeta0, h = 1.0 + 1.2j, 1e-3
    lap = (psi(zeta0 + h) + psi(zeta0 - h) + psi(zeta0 + 1j * h) + psi(zeta0 - 1j * h) - 4 * psi(zeta0)) / h ** 2
    nahe = 1 + 1e-4 * np.exp(1j * (np.angle(1 - mitte) + np.pi / 2))
    ohne = abs(airfoil_velocity(nahe, mitte, radius, alpha, 0.0))
    mit = abs(airfoil_velocity(nahe, mitte, radius, alpha, gamma))
    winkel = (0.0, 4.0, 8.0)
    beiwerte = [lift_coefficient(mitte, radius, np.radians(w)) for w in winkel]
    return "\n".join([
        f"Zylinder R = 1 ohne Zirkulation: Staupunkte bei {', '.join(cde(s, '.2f') for s in stau0)}, Geschwindigkeit oben "
        f"|w′(i)| = {de(abs(cylinder_velocity(1j)), '.2f')} = 2U; Kraft nach Blasius ({de(round(f0[0], 9) + 0.0, '.4f')}; {de(round(f0[1], 9) + 0.0, '.4f')}): "
        "kein Widerstand, kein Auftrieb (Paradoxon von d'Alembert).",
        f"Mit Γ = {de(zirkulation, '.3f')} (im Uhrzeigersinn): Staupunkte bei {', '.join(cde(s, '.3f') for s in stau)} (sin θ = Γ/(4πUR) = "
        f"{de(zirkulation / (4 * np.pi), '.3f')}); Kraft ({de(round(f1[0], 9) + 0.0, '.4f')}; {de(f1[1], '.4f')}) = (0; −ρUΓ), Satz von Kutta-Joukowski.",
        f"Joukowski ζ = z + 1/z bildet den Kreis um c₀ = {cde(mitte, 'g')} mit R = {de(radius, '.4f')} auf ein Profil der Sehne "
        f"{de(sehne, '.3f')} ab; die Stromfunktion bleibt harmonisch: Δψ in der ζ-Ebene bei {cde(zeta0, 'g')}: {de(lap, '.0e')}.",
        f"Kutta-Bedingung bei α = {de(anstellwinkel, 'g')}°: Γ = {de(gamma, '.4f')}. Geschwindigkeit 10⁻⁴ neben der Hinterkante: "
        f"ohne Zirkulation {de(ohne, '.0f')}, mit {de(mit, '.3f')}.",
        f"Kraft aus dem Residuum, senkrecht zur Anströmung: Auftrieb {de(auftrieb, '.4f')} = −ρUΓ = {de(-RHO * U * gamma, '.4f')}, "
        f"längs der Anströmung: Widerstand {klein(abs(widerstand))}. c_L für α = "
        + ", ".join(f"{de(w, 'g')}°: {de(c, '.3f')}" for w, c in zip(winkel, beiwerte))
        + f"; Steigung {de((beiwerte[-1] - beiwerte[0]) / np.radians(winkel[-1] - winkel[0]), '.2f')} je Radiant (dünne Platte: 2π = 6,28).",
    ])
