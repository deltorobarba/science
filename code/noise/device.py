"""Notebook noise: ein Echo-Schaltkreis, ein Rauschmodell und ein Ersatz für einen Prozessor.

Der Schaltkreis: Lagen aus zufälligen Ein-Qubit-Gattern und CZ zwischen Nachbarn einer Kette (vorwärts), in der
Mitte wahlweise ein X auf einem Qubit (Butterfly), dann alles rückwärts. Ohne Fehler und ohne Butterfly ist jedes
Qubit am Ende wieder 0, also <Z> = 1 (Echo). Mit Butterfly ist <Z_0> der OTOC.

Das "Gerät" ist kein Prozessor, sondern dieselbe Simulation mit einem Fehler, den das Modell nicht kennt: Jedes CZ
dreht um einen festen Winkel zu weit (exp(-i delta/2 ZZ)). Das Modell kennt nur, was Kalibrierdaten enthalten:
mittlere Gatterfehler, T1 und T2. Schritte 3 bis 8 des Notebooks.
"""
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

import channels
import density

CZ = np.diag([1, 1, 1, -1]).astype(complex)
T_CZ = 42e-9                # Dauer einer CZ-Lage (s); Qubits ohne Gatter warten so lange


@dataclass(frozen=True)
class Noise:
    """Fehler eines Prozessors. p1, p2: Pauli-Fehler (depolarisierend) nach jedem Ein-Qubit-Gatter und jedem CZ.
    delta: Winkel, um den jedes CZ zu weit dreht (kohärent). t1, t2: Zeitkonstanten für wartende Qubits (s)."""
    p1: float = 0.0
    p2: float = 0.0
    delta: float = 0.0
    t1: float = np.inf
    t2: float = np.inf

    def cz_kraus(self):
        return channels.compose(channels.rotation(self.delta, "ZZ"), channels.depolarizing(self.p2, 2))

    def idle_kraus(self):
        return channels.thermal(T_CZ, self.t1, self.t2)

    def calibration(self):
        """Was ein Benchmarking über dieses Gerät berichten würde: mittlere Fehler der Gatter, T1 und T2. Der
        kohärente Anteil steckt im mittleren Fehler des CZ, ist darin aber nicht mehr zu erkennen."""
        return {"Fehler Ein-Qubit-Gatter": channels.average_error(channels.depolarizing(self.p1)),
                "Fehler CZ": channels.average_error(self.cz_kraus()), "T1 (µs)": self.t1 * 1e6, "T2 (µs)": self.t2 * 1e6}


IDEAL = Noise()


def hidden_device(r1=5e-4, r2=5e-3, coherent=0.5, t1=80e-6, t2=100e-6):
    """Das Ersatz-Gerät: mittlere Fehler r1 (Ein-Qubit-Gatter) und r2 (CZ); vom Fehler des CZ ist der Anteil
    `coherent` eine feste Drehung, der Rest zufällige Pauli-Fehler. Der Winkel wird so gewählt, dass der gesamte
    mittlere Fehler des CZ genau r2 ist."""
    p2 = 1.25 * r2 * (1 - coherent)
    lo, hi = 0.0, 1.0
    for _ in range(60):                                    # Bisektion auf den Winkel
        delta = (lo + hi) / 2
        zu_gross = channels.average_error(Noise(p2=p2, delta=delta).cz_kraus()) > r2
        lo, hi = (lo, delta) if zu_gross else (delta, hi)
    return Noise(p1=1.5 * r1, p2=p2, delta=delta if coherent else 0.0, t1=t1, t2=t2)


def model_from(kalibrierung):
    """Das Rauschmodell: aus den Kalibrierdaten, alle Gatterfehler als zufällige Pauli-Fehler."""
    return Noise(p1=1.5 * kalibrierung["Fehler Ein-Qubit-Gatter"], p2=1.25 * kalibrierung["Fehler CZ"],
                 t1=kalibrierung["T1 (µs)"] * 1e-6, t2=kalibrierung["T2 (µs)"] * 1e-6)


def random_gate(rng):
    """Zufällige Drehung eines Qubits (gleichverteilt über alle Drehungen)."""
    q, r = np.linalg.qr(rng.normal(size=(2, 2)) + 1j * rng.normal(size=(2, 2)))
    return q * (np.diag(r) / abs(np.diag(r)))


def mirror(n, depth, butterfly=None, seed=0, repeat=1):
    """Echo-Schaltkreis als Liste von Lagen. Eine Lage ist ("1q", {Qubit: Matrix}) oder ("cz", [(a, b), ...]).
    Aufbau: `depth`-mal (Ein-Qubit-Lage, CZ-Lage), eine Mitte (leer oder X auf dem Qubit `butterfly`), dann alles
    rückwärts. repeat > 1 hängt den ganzen Schaltkreis mehrmals hintereinander (für ungerade Zahlen bleibt die
    ideale Wirkung dieselbe, weil der Schaltkreis sein eigenes Inverses ist)."""
    rng = np.random.default_rng(seed)
    hin = []
    for lage in range(depth):
        hin.append(("1q", {q: random_gate(rng) for q in range(n)}))
        hin.append(("cz", [(a, a + 1) for a in range(lage % 2, n - 1, 2)]))
    zurueck = [(art, {q: u.conj().T for q, u in inhalt.items()} if art == "1q" else inhalt) for art, inhalt in reversed(hin)]
    mitte = [("1q", {} if butterfly is None else {butterfly: channels.X})]
    return (hin + mitte + zurueck) * repeat


def count(circuit):
    """Zahl der Ein-Qubit-Gatter und der CZ."""
    return (sum(len(inhalt) for art, inhalt in circuit if art == "1q"),
            sum(len(inhalt) for art, inhalt in circuit if art == "cz"))


def run(circuit, noise, n):
    """Dichtematrix am Ende des Schaltkreises. Nach jedem Gatter wirkt sein Fehlerkanal; Qubits, die in einer
    CZ-Lage kein Gatter haben, warten."""
    s1 = channels.superoperator(channels.depolarizing(noise.p1))
    s2 = channels.superoperator(noise.cz_kraus()) @ np.kron(CZ, CZ.conj())
    warten = channels.superoperator(noise.idle_kraus()) if np.isfinite(noise.t1) else None
    rho = density.zero_density(n)
    for art, inhalt in circuit:
        if art == "1q":
            for q, u in inhalt.items():
                rho = density.channel(rho, s1 @ np.kron(u, u.conj()), [q])
        else:
            for paar in inhalt:
                rho = density.channel(rho, s2, paar)
            if warten is not None:
                for q in set(range(n)) - {q for paar in inhalt for q in paar}:
                    rho = density.channel(rho, warten, [q])
    return rho


def signal(circuit, noise, n, qubit=0):
    """<Z> auf einem Qubit am Ende des Schaltkreises (exakt, aus der Dichtematrix)."""
    return density.z_value(run(circuit, noise, n), qubit)


def trajectories(circuit, noise, n, count=1000, qubit=0, seed=0):
    """Derselbe Schaltkreis mit `count` Trajektorien. Rückgabe: <Z> je Trajektorie."""
    rng = np.random.default_rng(seed)
    k1, k2, warten = channels.depolarizing(noise.p1), noise.cz_kraus(), noise.idle_kraus()
    psi = density.zero_states(count, n)
    for art, inhalt in circuit:
        if art == "1q":
            for q, u in inhalt.items():
                psi = density.jump(density.unitary(psi, u, [q]), k1, [q], rng)
        else:
            for paar in inhalt:
                psi = density.jump(density.unitary(psi, CZ, paar), k2, paar, rng)
            if np.isfinite(noise.t1):
                for q in sorted(set(range(n)) - {q for paar in inhalt for q in paar}):
                    psi = density.jump(psi, warten, [q], rng)
    return density.z_values(psi, qubit)


def measure(wert, shots, rng):
    """Spielt die Messung nach: `shots` Schüsse, jeder gibt +1 mit Wahrscheinlichkeit (1 + wert) / 2.
    Rückgabe: (Mittelwert, statistischer Fehler)."""
    mittel = 2 * rng.binomial(shots, (1 + wert) / 2) / shots - 1
    return float(mittel), float(np.sqrt(max(1 - mittel ** 2, 1 / shots) / shots))


def with_delta(noise, delta):
    """Dasselbe Gerät mit einem anderen kohärenten Winkel."""
    return replace(noise, delta=delta)


def compare(n, depths, modell, geraet, shots=4000, seed=0):
    """Echo für mehrere Tiefen: Vorhersage des Modells (exakt gerechnet) und Messung am Gerät mit `shots`
    Schüssen. Rückgabe: Tabelle je Tiefe, mit der Abweichung in Einheiten des statistischen Fehlers."""
    rng = np.random.default_rng(seed)
    zeilen = []
    for tiefe in depths:
        kreis = mirror(n, tiefe)
        vorhersage, wahr = signal(kreis, modell, n), signal(kreis, geraet, n)
        gemessen, fehler = measure(wahr, shots, rng)
        zeilen.append({"Tiefe": tiefe, "CZ": count(kreis)[1], "Modell": vorhersage, "Gerät": gemessen, "±": fehler,
                       "Abweichung (σ)": (gemessen - vorhersage) / fehler, "Gerät ohne Schussrauschen": wahr})
    return pd.DataFrame(zeilen).set_index("Tiefe")


def fit_error(n, vergleich, kalibrierung, grenzen=(0.5, 3.0), schritte=24):
    """Welcher mittlere CZ-Fehler müsste im Modell stehen, damit es die Messung am besten trifft (kleinste Summe
    der quadrierten Abweichungen)? Gesucht wird zwischen dem 0,5- und dem 3-Fachen des kalibrierten Werts
    (Goldener Schnitt). Rückgabe: (CZ-Fehler, mittlere Abweichung danach)."""
    def abweichung(r2):
        modell = model_from({**kalibrierung, "Fehler CZ": r2})
        werte = np.array([signal(mirror(n, tiefe), modell, n) for tiefe in vergleich.index])
        return float(np.sqrt(((werte - vergleich["Gerät"].values) ** 2).mean()))
    g = (np.sqrt(5) - 1) / 2
    a, b = (f * kalibrierung["Fehler CZ"] for f in grenzen)
    c, d = b - g * (b - a), a + g * (b - a)
    fc, fd = abweichung(c), abweichung(d)
    for _ in range(schritte):
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - g * (b - a)
            fc = abweichung(c)
        else:
            a, c, fc = c, d, fd
            d = a + g * (b - a)
            fd = abweichung(d)
    return (a + b) / 2, min(fc, fd)
