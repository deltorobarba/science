"""Notebook noise: Fehlerkanäle und Maße für ihre Größe.

Ein Kanal beschreibt, was ein Fehler mit einem Zustand macht: rho -> Summe über K rho K† für einige Matrizen K
(Kraus-Operatoren). Dieses Modul baut die drei Standardkanäle eines Qubits (depolarisierend, Amplitudendämpfung,
Dephasierung) und kohärente Fehler (ein Gatter dreht etwas zu weit). Für jeden Kanal rechnet es aus, was er mit der
Bloch-Kugel macht und wie groß sein Fehler ist. Schritte 1 und 2 des Notebooks; die übrigen Module bauen darauf auf.
"""
import itertools

import numpy as np
import pandas as pd

I2 = np.eye(2, dtype=complex)
X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]])
Z = np.diag([1, -1]).astype(complex)
PAULI = {"I": I2, "X": X, "Y": Y, "Z": Z}


def paulis(n):
    """Alle 4^n Pauli-Matrizen auf n Qubits als Dict {Name: Matrix}, zum Beispiel "XZ"."""
    alle = {}
    for namen in itertools.product("IXYZ", repeat=n):
        m = np.array([[1]], dtype=complex)
        for name in namen:
            m = np.kron(m, PAULI[name])
        alle["".join(namen)] = m
    return alle


def depolarizing(p, n=1):
    """Mit Wahrscheinlichkeit p passiert einer der 4^n - 1 Pauli-Fehler, jeder gleich wahrscheinlich."""
    alle = paulis(n)
    return [np.sqrt(1 - p if name == "I" * n else p / (len(alle) - 1)) * m for name, m in alle.items()]


def amplitude_damping(gamma):
    """Mit Wahrscheinlichkeit gamma fällt der Zustand 1 nach 0 (Energieverlust, Zeitkonstante T1)."""
    return [np.array([[1, 0], [0, np.sqrt(1 - gamma)]], dtype=complex),
            np.array([[0, np.sqrt(gamma)], [0, 0]], dtype=complex)]


def dephasing(p):
    """Mit Wahrscheinlichkeit p ein Z-Fehler: Die Phase zwischen 0 und 1 geht verloren, die Besetzung bleibt."""
    return [np.sqrt(1 - p) * I2, np.sqrt(p) * Z]


def compose(first, second):
    """Erst der Kanal `first`, dann `second`."""
    return [b @ a for a in first for b in second]


def thermal(t, t1, t2):
    """Was ein Qubit erleidet, das die Zeit t wartet: Amplitudendämpfung mit gamma = 1 - exp(-t / T1) und so viel
    Dephasierung, dass die Kohärenz insgesamt wie exp(-t / T2) fällt."""
    gamma = 1 - np.exp(-t / t1)
    rest = np.exp(-t / t2) / np.sqrt(1 - gamma)            # was die Dephasierung noch beitragen muss
    return compose(amplitude_damping(gamma), dephasing((1 - rest) / 2))


def rotation(angle, achse="X"):
    """Kohärenter Fehler: Drehung um `angle` um die Achse "X", "Y", "Z" (ein Qubit) oder "ZZ" (zwei Qubits)."""
    p = paulis(len(achse))[achse]
    return [np.cos(angle / 2) * np.eye(len(p)) - 1j * np.sin(angle / 2) * p]


def superoperator(kanal):
    """Matrix S mit vec(rho') = S vec(rho): S = Summe K ⊗ K*. Hintereinander ausgeführte Kanäle sind Produkte
    ihrer S. Eine Matrix, die schon ein Superoperator ist (Seitenlänge 4^n), kommt unverändert zurück."""
    if isinstance(kanal, np.ndarray):
        return kanal
    return sum(np.kron(k, k.conj()) for k in kanal)


def check(kraus):
    """Größter Eintrag von Summe K† K - 1: null für einen gültigen Kanal."""
    return float(abs(sum(k.conj().T @ k for k in kraus) - np.eye(len(kraus[0]))).max())


def bloch_map(kraus):
    """Was der Kanal mit dem Bloch-Vektor r eines Qubits macht: r' = M r + c. Rückgabe (M, c)."""
    def wirkt(rho):
        return sum(k @ rho @ k.conj().T for k in kraus)
    sigma = (X, Y, Z)
    c = np.array([np.trace(s @ wirkt(I2 / 2)).real for s in sigma])
    m = np.array([[np.trace(si @ wirkt(sj / 2)).real for sj in sigma] for si in sigma])
    return m, c


def pauli_error(kanal):
    """Wahrscheinlichkeit, dass irgendein Pauli-Fehler passiert: 1 - Spur(S) / d^2 (d = Dimension, 2^n)."""
    s = superoperator(kanal)
    return float(1 - np.trace(s).real / len(s))


def average_error(kanal):
    """Mittlerer Fehler 1 - F, gemittelt über alle reinen Eingangszustände: d / (d + 1) mal der Pauli-Fehler.
    Das ist die Zahl, die Randomized Benchmarking berichtet."""
    d = int(round(np.sqrt(len(superoperator(kanal)))))
    return d / (d + 1) * pauli_error(kanal)


def table(t, t1, t2, p):
    """Die drei Kanäle im Vergleich: was aus den Bloch-Vektoren +x, +z (Zustand 0) und -z (Zustand 1) wird, und der
    mittlere Fehler. Amplitudendämpfung und Dephasierung für die Wartezeit t, der depolarisierende Kanal mit
    Pauli-Fehler p."""
    gamma = 1 - np.exp(-t / t1)
    kanaele = {"depolarisierend": depolarizing(p), "Amplitudendämpfung": amplitude_damping(gamma),
               "Dephasierung": dephasing((1 - np.exp(-t / t2) / np.sqrt(1 - gamma)) / 2), "Warten (T1 und T2)": thermal(t, t1, t2)}
    zeilen = []
    for name, kraus in kanaele.items():
        m, c = bloch_map(kraus)
        zeilen.append({"Kanal": name, "x-Achse mal": m[0, 0], "z-Achse mal": m[2, 2], "Mitte nach z =": c[2],
                       "Zustand 1 landet bei z =": -m[2, 2] + c[2], "mittlerer Fehler": average_error(kraus),
                       "Summe K†K - 1": check(kraus)})
    return pd.DataFrame(zeilen).set_index("Kanal"), kanaele


def gate_error(t, t1, t2):
    """Mittlerer Fehler, den allein T1 und T2 einem Gatter der Dauer t aufzwingen (Kohärenzgrenze), einmal aus den
    Kraus-Operatoren und einmal aus der Formel 1/2 - exp(-t/T1)/6 - exp(-t/T2)/3. Rückgabe: (Kanal, Formel)."""
    return average_error(thermal(t, t1, t2)), float(0.5 - np.exp(-t / t1) / 6 - np.exp(-t / t2) / 3)


def over_rotation(r):
    """Winkel, um den ein Ein-Qubit-Gatter zu weit drehen muss, damit sein mittlerer Fehler r ist:
    r = (2/3) sin^2(Winkel / 2)."""
    return float(2 * np.arcsin(np.sqrt(1.5 * r)))


def growth(r, gates=(1, 2, 5, 10, 20, 50)):
    """Dasselbe Gatter n-mal hintereinander, zwei Fehler mit demselben mittleren Fehler r je Gatter: kohärent (dreht
    jedes Mal um denselben Winkel zu weit) und stochastisch (depolarisierend). Rückgabe: mittlerer Fehler nach n
    Gattern für beide."""
    koh = superoperator(rotation(over_rotation(r)))
    sto = superoperator(depolarizing(1.5 * r))
    zeilen = [{"Gatter": n, "kohärent": average_error(np.linalg.matrix_power(koh, n)),
               "stochastisch": average_error(np.linalg.matrix_power(sto, n))} for n in gates]
    return pd.DataFrame(zeilen).set_index("Gatter")


def pauli_transfer(kanal, n):
    """Pauli-Transfer-Matrix R_ij = Spur(P_i Kanal(P_j)) / d: Auf der Diagonale steht, wie viel von jedem Pauli
    übrig bleibt; Einträge daneben mischen Paulis und sind das Kennzeichen eines kohärenten Fehlers."""
    s = superoperator(kanal)
    alle = list(paulis(n).values())
    d = 2 ** n
    vec = np.array([p.reshape(-1) for p in alle])           # Zeile = vec(P), Zeilenindex vor Spaltenindex
    return (vec.conj() @ s @ vec.T).real / d


def twirl(kraus):
    """Pauli-Twirl exakt: Mittelt man den Fehler über alle Paulis davor und danach, bleibt ein Pauli-Kanal.
    Rückgabe: Dict {Pauli: Wahrscheinlichkeit} = Summe |Spur(P K)|^2 / d^2."""
    d = len(kraus[0])
    n = int(round(np.log2(d)))
    return {name: float(sum(abs(np.trace(p @ k)) ** 2 for k in kraus) / d ** 2) for name, p in paulis(n).items()}


def pauli_channel(wahrscheinlichkeit):
    """Kanal, der jeden Pauli mit der angegebenen Wahrscheinlichkeit anwendet (Dict {Name: p})."""
    alle = paulis(len(next(iter(wahrscheinlichkeit))))
    return [np.sqrt(p) * alle[name] for name, p in wahrscheinlichkeit.items() if p > 0]
