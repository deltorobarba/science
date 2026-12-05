"""Notebook gates: virtuelle Z-Gatter.

Ein Mikrowellenpuls dreht das Qubit um eine Achse in der xy-Ebene; die Richtung der Achse ist die Phase des Pulses.
Eine Z-Drehung muss man deshalb nicht ausführen: Es genügt, die Phase aller folgenden Pulse zu verschieben. Jedes
Ein-Qubit-Gatter wird so zu höchstens zwei gleichen Pulsen (sx) mit drei Phasensprüngen (rz). Schritt 3 des Notebooks.
"""
import numpy as np

X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]])
Z = np.diag([1.0 + 0j, -1.0])


def pulse(theta, alpha=0.0):
    """Puls: Drehung um den Winkel theta um die Achse (cos alpha, sin alpha, 0). alpha ist die Phase des Pulses."""
    achse = np.cos(alpha) * X + np.sin(alpha) * Y
    return np.cos(theta / 2) * np.eye(2) - 1j * np.sin(theta / 2) * achse


def rz(phi):
    """Drehung um die z-Achse um den Winkel phi."""
    return np.diag([np.exp(-0.5j * phi), np.exp(0.5j * phi)])


def distance(u, v):
    """1 - |Spur(U† V)| / d: null, wenn beide Matrizen bis auf eine globale Phase gleich sind."""
    return float(abs(1 - abs(np.trace(u.conj().T @ v)) / len(u)))


def frame_identity(theta, alpha, phi):
    """Prüft: erst rz(phi), dann der Puls  =  erst der Puls mit Phase alpha - phi, dann rz(phi).
    Die Z-Drehung lässt sich also hinter den Puls schieben, wenn man dessen Phase verschiebt."""
    return distance(pulse(theta, alpha) @ rz(phi), rz(phi) @ pulse(theta, alpha - phi))


def random_gate(seed=0):
    """Ein zufälliges Ein-Qubit-Gatter als 2x2-Matrix."""
    from qiskit.quantum_info import random_unitary
    return random_unitary(2, seed=seed).data


def euler_angles(u):
    """Zerlegt ein Ein-Qubit-Gatter in rz(c) sx rz(b) sx rz(a) (a wirkt zuerst). Rückgabe: (a, b, c)."""
    from qiskit.synthesis import OneQubitEulerDecomposer
    kreis = OneQubitEulerDecomposer("ZSX").__call__(u, simplify=False)
    winkel = [float(inst.operation.params[0]) for inst in kreis.data if inst.operation.name == "rz"]
    pulse_ = sum(1 for inst in kreis.data if inst.operation.name == "sx")
    assert pulse_ == 2 and len(winkel) == 3, (pulse_, winkel)
    return tuple(winkel)


def from_pulses(a, b, c):
    """Baut das Gatter auf zwei Arten: (1) rz(c) sx rz(b) sx rz(a) mit echten Z-Drehungen, (2) nur zwei Pulse, deren
    Phasen um -a und -(a + b) verschoben sind, und am Ende eine Z-Drehung um a + b + c, die vor einer Messung
    wegfallen darf. Rückgabe: (Matrix 1, Matrix 2, Phasen der beiden Pulse)."""
    sx = pulse(np.pi / 2, 0.0)
    mit_z = rz(c) @ sx @ rz(b) @ sx @ rz(a)
    phasen = (-a, -(a + b))
    nur_pulse = rz(a + b + c) @ pulse(np.pi / 2, phasen[1]) @ pulse(np.pi / 2, phasen[0])
    return mit_z, nur_pulse, phasen


def pulse_counts(n=200, seed=0):
    """Übersetzt n zufällige Ein-Qubit-Gatter in rz und sx. Rückgabe: (Zahl der sx, Zahl der rz) je Gatter und der
    größte Unterschied zwischen dem Gatter und den zwei Pulsen mit verschobener Phase."""
    from qiskit.quantum_info import random_unitary
    zahl, fehler = [], 0.0
    for k in range(n):
        u = random_unitary(2, seed=seed + k).data
        a, b, c = euler_angles(u)
        mit_z, nur_pulse, _ = from_pulses(a, b, c)
        fehler = max(fehler, distance(u, mit_z), distance(u, nur_pulse))
        zahl.append((2, 3))
    return np.array(zahl), fehler


def waveform(a, b, c, dauer=25e-9, traeger=4, n=600):
    """Signal der zwei Pulse von from_pulses für das Bild: Zeit (s), Signal mit virtuellem Z (Phasensprünge) und
    Signal ohne (beide Pulse mit Phase 0). traeger: Schwingungen je Puls (nur zur Anschauung; echt sind es über
    hundert)."""
    t = np.linspace(0, 2 * dauer, n)
    signal, ohne = np.zeros(n), np.zeros(n)
    for k, phase in enumerate((-a, -(a + b))):
        mitte = (k + 0.5) * dauer
        huelle = np.exp(-0.5 * ((t - mitte) / (dauer / 6)) ** 2)
        signal += huelle * np.cos(2 * np.pi * traeger * t / dauer + phase)
        ohne += huelle * np.cos(2 * np.pi * traeger * t / dauer)
    return t, signal, ohne


def fsim(theta, phi):
    """fSim-Gatter, dieselbe Konvention wie in families.py."""
    c, s = np.cos(theta), -1j * np.sin(theta)
    return np.array([[1, 0, 0, 0], [0, c, s, 0], [0, s, c, 0], [0, 0, 0, np.exp(-1j * phi)]])


def fold_fsim(theta, phi):
    """Bringt die Winkel eines fSim-Gatters in den Bereich theta in [0, pi/2], phi in [0, 2 pi), den ein Prozessor
    kalibriert. Genutzt wird: fSim(theta + pi, phi) = (Z x Z) fSim(theta, phi) und
    fSim(-theta, phi) = (Z x 1) fSim(theta, phi) (Z x 1). Rückgabe: (theta', phi', Z-Gatter davor, Z-Gatter danach,
    Fehler), Z-Gatter als Paar von 0/1 je Qubit."""
    t = (theta + np.pi / 2) % np.pi - np.pi / 2            # in [-pi/2, pi/2); der Unterschied ist ein Vielfaches von pi
    zz = int(round((theta - t) / np.pi)) % 2               # ungerade: ein Z auf beiden Qubits
    davor, danach = [0, 0], [zz, zz]
    if t < 0:                                              # Vorzeichen von theta umdrehen: Z auf Qubit 0 davor und danach
        t, davor, danach = -t, [1, 0], [zz ^ 1, zz]
    p = phi % (2 * np.pi)
    z1 = lambda bits: np.kron(Z if bits[0] else np.eye(2), Z if bits[1] else np.eye(2))
    fehler = distance(fsim(theta, phi), z1(danach) @ fsim(t, p) @ z1(davor))
    return float(t), float(p), tuple(davor), tuple(danach), fehler


def describe_fold(theta, phi):
    """Die Faltung von fold_fsim als Satz."""
    t, p, davor, danach, fehler = fold_fsim(theta, phi)
    z = lambda bits: " und ".join(f"Z auf Qubit {k}" for k in range(2) if bits[k]) or "nichts"
    return (f"fSim({theta:.2f}; {phi:.2f}) = fSim({t:.2f}; {p:.2f}) mit {z(davor)} davor und {z(danach)} danach "
            f"(Abstand {fehler:.0e})").replace(".", ",")
