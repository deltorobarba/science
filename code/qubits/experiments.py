"""Notebook qubits: kleine Experimente, mit denen man die Kennzahlen eines Qubits nachmisst, und ihre Auswertung.

Jede Funktion baut Schaltkreise aus x, sx, rz, h, cx, delay und measure (Register "c") oder wertet deren Ergebnisse
aus: GHZ-Zustand auf einer Kette, T1 (Warten nach einem X), T2 (Ramsey, Echo, CPMG), Verwechslungsmatrix des
Auslesens, Randomized Benchmarking und ein wiederholtes Gatter mit absichtlichem Winkelfehler. Dazu ein kleines
Modell für langsames Phasenrauschen (dephasing_model), das zeigt, warum Umkehrpulse helfen.
"""
import numpy as np
from qiskit import QuantumCircuit
from scipy.optimize import curve_fit


# ---- Schaltkreise

def ghz(n):
    """GHZ-Zustand (|0...0> + |1...1>)/sqrt(2) auf einer Kette: Hadamard, dann n - 1 CNOT zwischen Nachbarn."""
    c = QuantumCircuit(n, n, name="ghz")
    c.h(0)
    for k in range(n - 1):
        c.cx(k, k + 1)
    c.measure(range(n), range(n))
    return c


def t1_circuits(delays, n):
    """X auf allen n Qubits, t warten, messen: Der Anteil der 1 fällt mit exp(-t / T1)."""
    out = []
    for t in delays:
        c = QuantumCircuit(n, n, name="t1")
        c.x(range(n))
        c.delay(float(t), range(n), unit="s")
        c.measure(range(n), range(n))
        out.append(c)
    return out


def t2_circuits(delays, n, pulses=1, detuning=0.0):
    """Superposition, t warten, zurückdrehen, messen. pulses = Zahl der Umkehrpulse X während des Wartens:
    0 = Ramsey, 1 = Echo, mehr = CPMG. detuning (Hz): bei Ramsey eine künstliche Verstimmung, damit die Kurve schwingt.
    Ohne Rauschen endet jedes Qubit in 1 (gerade Pulszahl) bzw. 0 (ungerade); der Kontrast fällt mit T2."""
    out = []
    for t in delays:
        c = QuantumCircuit(n, n, name=f"t2_{pulses}")
        c.sx(range(n))
        stueck = float(t) / (2 * pulses) if pulses else float(t)
        for k in range(pulses):
            c.delay(stueck, range(n), unit="s")
            c.x(range(n))
            c.delay(stueck, range(n), unit="s")
        if not pulses:
            c.delay(stueck, range(n), unit="s")
            c.rz(2 * np.pi * detuning * float(t), range(n))
        c.sx(range(n))
        c.measure(range(n), range(n))
        out.append(c)
    return out


def readout_circuits(n):
    """Zwei Schaltkreise: alle Qubits in 0 und alle in 1 präparieren, sofort messen."""
    c0, c1 = QuantumCircuit(n, n, name="alle0"), QuantumCircuit(n, n, name="alle1")
    c1.x(range(n))
    for c in (c0, c1):
        c.measure(range(n), range(n))
    return [c0, c1]


def rb_circuits(lengths, n_seq=12, seed=1):
    """Randomized Benchmarking eines Qubits: m zufällige Clifford-Gatter, dann das eine Gatter, das alles umkehrt.
    Ohne Fehler kommt immer 0 heraus. Rückgabe: Liste von Schaltkreisen, je Länge n_seq Zufallsfolgen."""
    from qiskit.quantum_info import Clifford, random_clifford
    rng = np.random.default_rng(seed)
    out = []
    for m in lengths:
        for _ in range(n_seq):
            c, gesamt = QuantumCircuit(1, 1, name=f"rb_{m}"), Clifford(QuantumCircuit(1))
            for _ in range(m):
                g = random_clifford(1, seed=rng)
                c.compose(g.to_circuit(), inplace=True)
                c.barrier()
                gesamt = gesamt.compose(g)
            c.compose(gesamt.adjoint().to_circuit(), inplace=True)
            c.measure(0, 0)
            out.append(c)
    return out


def repeated_circuits(counts, epsilon):
    """Ein X-Gatter mit Winkelfehler, rx(pi + epsilon), 2k-mal hintereinander: Ohne Fehler steht das Qubit wieder in 0.
    Die Winkelfehler addieren sich: Der Anteil der 1 ist sin^2(k * epsilon)."""
    out = []
    for k in counts:
        c = QuantumCircuit(1, 1, name=f"wdh_{k}")
        for _ in range(2 * int(k)):
            c.rx(np.pi + epsilon, 0)
            c.barrier()
        c.measure(0, 0)
        out.append(c)
    return out


# ---- Auswertung

def p1(results):
    """Anteil der 1 je Schaltkreis und Bit als Array (Zeile = Schaltkreis, Spalte = Bit)."""
    return np.array([r["p1"] for r in results])


def contrast(results, pulses):
    """Kontrast des ersten Bits aus t2_circuits: +1 heißt, die Superposition ist erhalten, 0 heißt, sie ist zerfallen.
    Ohne Rauschen endet das Qubit in 1 (gerade Pulszahl) bzw. 0 (ungerade)."""
    return (-1) ** pulses * (2 * p1(results)[:, 0] - 1)


def shot_error(p, shots):
    """Statistischer Fehler eines Anteils p aus `shots` Schüssen (Binomialverteilung; nie ganz null)."""
    p = np.asarray(p, float)
    return np.sqrt((p * (1 - p) + 0.5 / shots) / shots)


def fit_decay(t, y, end, shots):
    """Passt y = end + a * exp(-t / tau) an; der Endwert end ist fest (0 bei T1, 1/2 beim Echo). Jeder Punkt zählt
    mit seinem statistischen Fehler aus `shots` Schüssen. Rückgabe: (tau, Fehler von tau, a, end)."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    p, cov = curve_fit(lambda x, a, tau: end + a * np.exp(-x / tau), t, y, p0=(y[0] - end, t[-1] / 2),
                       sigma=shot_error(y, shots), absolute_sigma=True,
                       bounds=([-1.5, t[1] / 100], [1.5, t[-1] * 1000]))
    return p[1], float(np.sqrt(cov[1, 1])), p[0], end


def fit_rb(lengths, survival):
    """Passt die Überlebenswahrscheinlichkeit a * p^m + 1/2 an (bei einem Qubit ist der Endwert 1/2: Ein völlig
    zufälliger Zustand wird zur Hälfte als 0 gelesen). Fehler je Clifford-Gatter: r = (1 - p) / 2.
    survival: Zeile = Länge, Spalte = Zufallsfolge; jede Länge zählt mit dem Fehler ihres Mittels.
    Rückgabe: (r, Fehler von r, a, p)."""
    m, s = np.asarray(lengths, float), np.asarray(survival, float)
    fehler = np.maximum(s.std(axis=1, ddof=1), 0.005) / np.sqrt(s.shape[1])
    p, cov = curve_fit(lambda x, a, q: a * q ** x + 0.5, m, s.mean(axis=1), p0=(0.5, 0.999), sigma=fehler,
                       absolute_sigma=True, bounds=([0, 0.5], [0.6, 1]))
    return (1 - p[1]) / 2, float(np.sqrt(cov[1, 1])) / 2, p[0], p[1]


def fit_rotation(counts, p1, shots):
    """Passt p1 = b + a * (1 - exp(-k / kappa) * cos(2 k epsilon)) / 2 an: eine Drehung um 2 k epsilon, deren
    Kontrast durch die übrigen Fehler langsam abnimmt. Rückgabe: (epsilon in rad, Fehler von epsilon, a, b, kappa)."""
    k, y = np.asarray(counts, float), np.asarray(p1, float)
    modell = lambda x, eps, a, b, kappa: b + a * (1 - np.exp(-x / kappa) * np.cos(2 * x * eps)) / 2
    oben = np.pi / (4 * np.diff(k).min())        # größere Winkel sehen bei diesem Abstand der k genauso aus (Aliasing)
    beste = None
    for start in np.linspace(0.02, 0.98, 25) * oben:             # mehrere Startwerte: die Kurve hat viele Nebenminima
        try:
            p, cov = curve_fit(modell, k, y, p0=(start, 0.9, 0.01, 10 * k.max()), sigma=shot_error(y, shots),
                               absolute_sigma=True,
                               bounds=([0, 0, -0.1, k.max() / 10], [oben, 1.1, 0.3, 1e4 * k.max()]))
        except RuntimeError:
            continue
        rest = np.sum(((modell(k, *p) - y) / shot_error(y, shots)) ** 2)
        if beste is None or rest < beste[0]:
            beste = (rest, p, cov)
    _, p, cov = beste
    return p[0], float(np.sqrt(cov[0, 0])), p[1], p[2], p[3]


def confusion(results):
    """Aus den beiden Schaltkreisen von readout_circuits: je Qubit p01 (liest 1 bei 0) und p10 (liest 0 bei 1)."""
    return results[0]["p1"], 1 - results[1]["p1"]


def correct_readout(counts, p01, p10):
    """Korrigiert eine gemessene Verteilung über n Bits mit den Verwechslungsmatrizen der einzelnen Qubits.
    Je Qubit ist A = [[1 - p01, p10], [p01, 1 - p10]] (Spalte = präpariert, Zeile = gelesen); angewendet wird A^-1.
    Rückgabe: (gemessene Verteilung, korrigierte Verteilung) als Arrays der Länge 2^n, Index = Bitfolge als Zahl."""
    n = len(p01)
    gemessen = np.zeros(2 ** n)
    for bits, anzahl in counts.items():
        gemessen[int(bits, 2)] += anzahl
    gemessen /= gemessen.sum()
    v = gemessen.reshape([2] * n)                                 # Achse 0 = höchstes Bit = Qubit n - 1
    for q in range(n):
        a_inv = np.linalg.inv(np.array([[1 - p01[q], p10[q]], [p01[q], 1 - p10[q]]]))
        v = np.moveaxis(np.tensordot(a_inv, v, axes=([1], [n - 1 - q])), 0, n - 1 - q)
    return gemessen, v.reshape(-1)


def ghz_success(verteilung):
    """Anteil der beiden richtigen Ergebnisse 0...0 und 1...1 (Counts oder Array der Länge 2^n)."""
    if isinstance(verteilung, dict):
        total = sum(verteilung.values())
        n = len(next(iter(verteilung)))
        return (verteilung.get("0" * n, 0) + verteilung.get("1" * n, 0)) / total
    return float(verteilung[0] + verteilung[-1])


# ---- Modell: langsames Phasenrauschen und Umkehrpulse

def dephasing_model(times, pulses, sigma_hz=3000.0, tau_c=100e-6, n_traces=2000, seed=3):
    """Kontrast eines Qubits in Superposition unter langsam schwankender Frequenz.

    Die Frequenzabweichung ist ein Ornstein-Uhlenbeck-Prozess (Streuung sigma_hz, Gedächtnis tau_c). Jeder Umkehrpuls
    dreht das Vorzeichen, mit dem die Abweichung zur Phase beiträgt: phi = 2 pi * Summe(s(t) * delta(t) * dt) mit
    s = +1 oder -1. Kontrast = Mittel von cos(phi) über n_traces Verläufe. Rückgabe: Array wie times.
    """
    rng = np.random.default_rng(seed)
    times = np.asarray(times, float)
    steps = 400
    out = []
    for t in times:
        dt = t / steps
        a = np.exp(-dt / tau_c)
        delta = np.empty((n_traces, steps))
        delta[:, 0] = rng.normal(0, sigma_hz, n_traces)
        rausch = rng.normal(0, sigma_hz * np.sqrt(1 - a * a), (n_traces, steps))
        for k in range(1, steps):
            delta[:, k] = a * delta[:, k - 1] + rausch[:, k]
        mitte = (np.arange(steps) + 0.5) / steps                          # Zeit in Einheiten von t
        stellen = (np.arange(pulses) + 0.5) / pulses if pulses else np.array([])
        vorzeichen = (-1.0) ** np.searchsorted(stellen, mitte)
        phi = 2 * np.pi * dt * (delta * vorzeichen).sum(axis=1)
        out.append(np.cos(phi).mean())
    return np.array(out)
