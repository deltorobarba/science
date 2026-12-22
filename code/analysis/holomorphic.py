"""Notebook analysis: Komplexe Ableitung und harmonische Funktionen.

Eine Funktion f: ℂ → ℂ ist eine Abbildung der Ebene, f(x + iy) = u(x, y) + i v(x, y). Dieses Modul vergleicht
Differenzenquotienten aus allen Richtungen (z² und z̄), prüft die Cauchy-Riemann-Gleichungen über die Jacobi-Matrix
und misst Winkel im Bild eines Gitters. Es löst das Dirichlet-Problem auf der Einheitskreisscheibe auf drei Wegen
(geschlossene Formel, Fourier-Reihe, Gitter) und prüft Mittelwerteigenschaft und Maximumprinzip. Schritte 14 und 15
des Notebooks. Keine Daten von außen.
"""
import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve

from brackets import de                              # aus dem Ordner des Notebooks quotients


def cde(z, fmt=".2f"):
    """Komplexe Zahl als Text a + bi mit Dezimalkomma und echtem Minuszeichen; eine gerundete Null ohne Vorzeichen."""
    z = complex(z)
    null = lambda t: t[1:] if t.startswith("−") and set(t[1:]) <= set("0,") else t
    re, im = null(de(z.real, fmt)), null(de(abs(z.imag), fmt))
    return f"{re} {'−' if z.imag < 0 and not set(im) <= set('0,') else '+'} {im}i"


def klein(wert):
    """Kleine Abweichung als Text mit einer geltenden Stelle; Werte am Rundungsboden nur als Schranke."""
    return "unter 1e-13" if wert < 1e-13 else de(wert, ".0e")


def grad(winkel):
    """Winkel im Bogenmaß als Text in Grad."""
    return de(np.degrees(winkel), ".1f") + "°"


def punkt_name(a):
    """Stelle der Ebene als kurzer Text: 1, −1, i, −i, 1 + i oder 0,3 + 0,2i."""
    a = complex(a)
    einheit = lambda w: ("" if abs(w) == 1 else de(abs(w), "g")) + "i"
    if a.imag == 0:
        return de(a.real, "g")
    if a.real == 0:
        return ("−" if a.imag < 0 else "") + einheit(a.imag)
    return f"{de(a.real, 'g')} {'−' if a.imag < 0 else '+'} {einheit(a.imag)}"


# ----- Schritt 14: Komplexe Ableitung (Differenzenquotient, Jacobi-Matrix, Cauchy-Riemann, Winkel) -----
def difference_quotients(f, z0, betrag, n=360):
    """Differenzenquotienten (f(z₀ + h) − f(z₀))/h für h = betrag·e^(iθ) aus n Richtungen θ."""
    h = betrag * np.exp(1j * np.linspace(0.0, 2 * np.pi, n, endpoint=False))
    return (f(z0 + h) - f(z0)) / h


def jacobian(f, z0, h=1e-6):
    """Jacobi-Matrix [[u_x, u_y], [v_x, v_y]] der Abbildung (x, y) ↦ (u, v) bei z₀, mit zentralen Differenzen."""
    dx = (f(z0 + h) - f(z0 - h)) / (2 * h)
    dy = (f(z0 + 1j * h) - f(z0 - 1j * h)) / (2 * h)
    return np.array([[dx.real, dy.real], [dx.imag, dy.imag]])


def cauchy_riemann(f, z0):
    """Die beiden Reste u_x − v_y und u_y + v_x der Cauchy-Riemann-Gleichungen bei z₀."""
    j = jacobian(f, z0)
    return j[0, 0] - j[1, 1], j[0, 1] + j[1, 0]


def grid_angle(f, z0, h=1e-6):
    """Winkel, unter dem sich die Bilder der Gitterlinien x = const und y = const im Punkt f(z₀) schneiden."""
    j = jacobian(f, z0, h)
    a, b = j[:, 0], j[:, 1]
    return float(np.arccos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1.0, 1.0)))


def derivative_text(punkt=0.8 + 0.6j, verzerrung=0.4):
    """Fünf Zeilen: Differenzenquotienten von z² und z̄, Jacobi-Matrix als Drehstreckung, Reste der
    Cauchy-Riemann-Gleichungen und Winkel zwischen Gitterlinien im Bild."""
    quadrat = lambda z: z ** 2
    andere = lambda z: z ** 2 + verzerrung * np.conj(z)
    streuung = [float(np.abs(difference_quotients(quadrat, punkt, b) - 2 * punkt).max()) for b in (0.1, 0.01, 0.001)]
    kreis = difference_quotients(np.conj, punkt, 0.001)
    j = jacobian(quadrat, punkt)
    ableitung = 2 * punkt
    funktionen = [("z²", quadrat), ("e^z", np.exp), ("1/z", lambda z: 1 / z), ("z̄", np.conj), ("|z|²", lambda z: np.abs(z) ** 2 + 0j),
                  (f"z² + {de(verzerrung, 'g')}·z̄", andere)]
    reste = []
    for name, f in funktionen:
        r = cauchy_riemann(f, punkt)
        reste.append(f"{name}: ({de(round(r[0], 6) + 0.0, '.2f')}; {de(round(r[1], 6) + 0.0, '.2f')})")
    return "\n".join([
        f"Differenzenquotient von z² bei z₀ = {cde(punkt)} aus 360 Richtungen: größter Abstand von f′(z₀) = {cde(ableitung)} "
        f"für |h| = 0,1, 0,01, 0,001: {', '.join(de(s, '.3f') for s in streuung)} (genau |h|).",
        f"Differenzenquotient von z̄: h̄/h = e^(−2iθ) hat den Betrag 1 (größte Abweichung {klein(float(np.abs(np.abs(kreis) - 1).max()))}) "
        "und durchläuft alle Winkel: Er liegt für jedes |h| auf dem Einheitskreis, es gibt keinen Grenzwert.",
        f"Jacobi-Matrix von z² bei z₀: [[{de(j[0, 0])}, {de(j[0, 1])}], [{de(j[1, 0])}, {de(j[1, 1])}]] = Multiplikation mit "
        f"f′(z₀): Drehung um {grad(np.angle(ableitung))}, Streckung um {de(abs(ableitung))}.",
        "Cauchy-Riemann (u_x − v_y; u_y + v_x) bei z₀: " + ", ".join(reste) + ".",
        f"Winkel zwischen den Bildern der Gitterlinien bei z₀: z² {grad(grid_angle(quadrat, punkt))}, "
        f"z² + {de(verzerrung, 'g')}·z̄ {grad(grid_angle(andere, punkt))}.",
    ])


# ----- Schritt 15: Harmonische Funktionen (Laplace, Dirichlet-Problem am Kreis, Mittelwert, Maximum) -----
def laplacian(g, z0, h=1e-3):
    """Δg = g_xx + g_yy einer reellen Funktion g(z) bei z₀, mit dem Fünf-Punkte-Stern."""
    return float((g(z0 + h) + g(z0 - h) + g(z0 + 1j * h) + g(z0 - 1j * h) - 4 * g(z0)) / h ** 2)


def arc_solution(z, bogen):
    """Lösung des Dirichlet-Problems auf |z| < 1 mit Randwert 1 auf dem Bogen von bogen[0] bis bogen[1] (Grad) und
    0 sonst, in geschlossener Form (harmonisches Maß): u = arg((e^(ib) − z)/(e^(ia) − z))/π − (b − a)/(2π), mit dem
    Argument zwischen 0 und 2π."""
    a, b = np.radians(bogen)
    z = np.asarray(z, dtype=complex)
    return (np.angle((np.exp(1j * b) - z) / (np.exp(1j * a) - z)) % (2 * np.pi)) / np.pi - (b - a) / (2 * np.pi)


def arc_series(z, bogen, moden):
    """Dieselbe Lösung als Fourier-Reihe Σ cₙ r^|n| e^(inφ) mit |n| < moden: jede Mode r^n e^(inφ) = z^n ist harmonisch.
    Die Koeffizienten des Randwerts sind cₙ = (e^(−ina) − e^(−inb))/(2πin), c₀ = (b − a)/(2π)."""
    a, b = np.radians(bogen)
    z = np.asarray(z, dtype=complex)
    u = np.full(z.shape, (b - a) / (2 * np.pi))
    for n in range(1, moden):
        c = (np.exp(-1j * n * a) - np.exp(-1j * n * b)) / (2j * np.pi * n)
        u = u + 2 * np.real(c * z ** n)
    return u


def arc_grid(bogen, punkte=101):
    """Dieselbe Lösung auf einem Gitter aus punkte × punkte Punkten im Quadrat [−1, 1]²: Fünf-Punkte-Stern im Inneren der
    Kreisscheibe, Randwert an den Gitterpunkten außerhalb. Gibt die Koordinaten, die Werte und die Maske des Inneren."""
    s = np.linspace(-1.0, 1.0, punkte)
    x, y = np.meshgrid(s, s)
    z = x + 1j * y
    innen = np.abs(z) < 1.0
    nummer = -np.ones(z.shape, dtype=int)
    nummer[innen] = np.arange(innen.sum())
    a_rand, b_rand = np.radians(bogen)
    rand = lambda w: float(((np.angle(w) - a_rand) % (2 * np.pi)) <= ((b_rand - a_rand) % (2 * np.pi)))
    mat = lil_matrix((innen.sum(), innen.sum()))
    rechts = np.zeros(innen.sum())
    for i, j in zip(*np.nonzero(innen)):
        k = nummer[i, j]
        mat[k, k] = -4.0
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if innen[i + di, j + dj]:
                mat[k, nummer[i + di, j + dj]] = 1.0
            else:
                rechts[k] -= rand(z[i + di, j + dj])
    u = np.full(z.shape, np.nan)
    u[innen] = spsolve(mat.tocsr(), rechts)
    return z, u, innen


def circle_values(bogen, mitte, radius, n=2000):
    """Werte der Lösung auf dem Kreis um mitte mit dem Radius radius; die Winkel und die Werte."""
    t = np.linspace(0.0, 2 * np.pi, n, endpoint=False)
    return t, arc_solution(mitte + radius * np.exp(1j * t), bogen)


def harmonic_text(bogen=(0, 90), moden=50, mitte=0.3 + 0.2j, radien=(0.2, 0.4, 0.6)):
    """Fünf Zeilen: Δ von Real- und Imaginärteil, Orthogonalität der Niveaulinien, das Dirichlet-Problem auf drei Wegen,
    Mittelwerteigenschaft und Maximumprinzip."""
    z0 = 0.7 + 0.4j
    werte = [(name, laplacian(lambda z: f(z).real, z0), laplacian(lambda z: f(z).imag, z0))
             for name, f in (("z²", lambda z: z ** 2), ("e^z", np.exp), ("1/z", lambda z: 1 / z))]
    betrag = laplacian(lambda z: abs(z) ** 2, z0)
    s = np.linspace(-1.5, 1.5, 61)
    gitter = (s[:, None] + 1j * s[None, :]).ravel()
    senkrecht = float(np.abs(2 * gitter.real * 2 * gitter.imag + (-2 * gitter.imag) * 2 * gitter.real).max())
    r = np.linspace(0.0, 0.9, 40)
    phi = np.linspace(0.0, 2 * np.pi, 90)
    innen = (r[:, None] * np.exp(1j * phi[None, :])).ravel()
    reihe = float(np.abs(arc_series(innen, bogen, moden) - arc_solution(innen, bogen)).max())
    z, u, maske = arc_grid(bogen)
    gitter_fehler = float(np.abs(u[maske] - arc_solution(z[maske], bogen))[np.abs(z[maske]) <= 0.9].max())
    mittel = [float(np.mean(circle_values(bogen, mitte, rho)[1])) for rho in radien]
    nah = 0.99 * np.exp(1j * np.linspace(0, 2 * np.pi, 4000))
    return "\n".join([
        f"Δ Re f und Δ Im f bei z₀ = {cde(z0, 'g')} mit dem Fünf-Punkte-Stern (h = 0,001) für z², e^z und 1/z: höchstens "
        f"{de(max(max(abs(a), abs(b)) for _, a, b in werte), '.0e')}, der Fehler des Sterns; dagegen Δ|z|² = {de(betrag, '.2f')}.",
        f"Niveaulinien von u = x² − y² und v = 2xy: ∇u·∇v = 0 auf dem ganzen Gitter (größter Wert {klein(senkrecht)}).",
        f"Dirichlet-Problem, Randwert 1 auf dem Bogen {bogen[0]}° bis {bogen[1]}°: u(0) = {de(float(arc_solution(0, bogen)), '.4f')} "
        f"= Mittel der Randwerte. Auf r ≤ 0,9 weichen die Fourier-Reihe mit {moden} Moden um {de(reihe, '.0e')} und das Gitter "
        f"aus 101 × 101 Punkten (Rand als Treppe) um {de(gitter_fehler, '.3f')} von der Formel ab.",
        f"Mittelwerteigenschaft um p = {cde(mitte, 'g')}: u(p) = {de(float(arc_solution(mitte, bogen)), '.4f')}; Mittel über Kreise mit "
        f"Radius {', '.join(de(x, 'g') for x in radien)}: {', '.join(de(m, '.4f') for m in mittel)}.",
        f"Maximumprinzip: Auf |z| = 0,99 liegt u zwischen {de(float(arc_solution(nah, bogen).min()), '.3f')} und "
        f"{de(float(arc_solution(nah, bogen).max()), '.3f')}; innen liegen Minimum und Maximum nie, nur am Rand (0 und 1).",
    ])
