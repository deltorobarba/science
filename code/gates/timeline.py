"""Notebook gates: der Zeitplan eines Schaltkreises, Wartezeiten und Decoupling.

Ein Schaltkreis ist eine Folge von Momenten; jeder Moment dauert so lang wie sein längstes Gatter. Ein Qubit, das in
einem Moment kein Gatter hat, wartet, und während es wartet, dreht eine kleine Abweichung seiner Frequenz die Phase
weiter. Das Modell hier: Jedes Qubit hat in jedem Durchlauf eine feste, zufällige Frequenzabweichung (langsames
Rauschen). Umkehrpulse (X) in den Wartezeiten drehen das Vorzeichen der aufgelaufenen Phase um, sodass sie sich
aufhebt (Decoupling). Schritte 5 und 6 des Notebooks.
"""
import cirq
import numpy as np
import pandas as pd

T_1Q, T_2Q = 25e-9, 42e-9          # Dauer eines Ein- und eines Zwei-Qubit-Gatters (s), wie im Willow-Schnappschuss von Cirq
T2_STAR = 5e-6                     # Zeit, nach der eine Superposition ohne Umkehrpulse auf 1/e zerfallen ist (Annahme)
SIGMA_HZ = 1 / (np.sqrt(2) * np.pi * T2_STAR)   # dazu passende Streuung der Frequenz: Kontrast = exp(-(t / T2*)^2)
DD = "decoupling"                  # Marke der eingefügten Umkehrpulse


def ghz_mirror(n, layout="ladder"):
    """GHZ-Zustand auf einer Kette aufbauen und wieder abbauen: Ohne Fehler steht am Ende 0...0.
    layout "ladder": vom ersten Qubit aus ein CNOT nach dem anderen (n - 1 Momente).
    layout "middle": von der Mitte aus nach beiden Seiten gleichzeitig (etwa halb so viele Momente)."""
    q = cirq.LineQubit.range(n)
    if layout == "ladder":
        start, lagen = 0, [[(k, k + 1)] for k in range(n - 1)]
    else:
        start = (n - 1) // 2
        lagen, links, rechts = [], start, start
        while links > 0 or rechts < n - 1:
            lage = []
            if links > 0 and len(lagen) > 0:               # die linke Seite startet einen Moment später
                lage.append((links, links - 1))
                links -= 1
            if rechts < n - 1:
                lage.append((rechts, rechts + 1))
                rechts += 1
            lagen.append(lage)
    hin = [cirq.Moment(cirq.H(q[start]))] + [cirq.Moment(cirq.CNOT(q[a], q[b]) for a, b in lage) for lage in lagen]
    return cirq.Circuit(hin + hin[::-1])


def moment_duration(moment):
    """Ein Moment dauert so lang wie sein längstes Gatter."""
    return T_2Q if any(len(op.qubits) == 2 for op in moment) else T_1Q


def segments(circuit):
    """Zeitplan je Qubit: Liste von (Qubit, Beginn, Dauer, Art) mit Art "2q", "1q", "decoupling" oder "wartet".
    Als Warten zählt nur die Zeit zwischen dem ersten und dem letzten Gatter eines Qubits: Davor und danach steht es
    in 0, und dort schadet eine Phase nicht."""
    q = sorted(circuit.all_qubits())
    aktiv = {x: [i for i, m in enumerate(circuit) if m.operates_on([x]) and DD not in m.operation_at(x).tags]
             for x in q}
    out, t = [], 0.0
    for i, moment in enumerate(circuit):
        dauer = moment_duration(moment)
        for k, x in enumerate(q):
            op = moment.operation_at(x)
            if op is not None:
                art = DD if DD in op.tags else ("2q" if len(op.qubits) == 2 else "1q")
                out.append((k, t, T_2Q if art == "2q" else T_1Q, art))
                if art != "2q" and dauer > T_1Q and aktiv[x][0] < i < aktiv[x][-1]:
                    out.append((k, t + T_1Q, dauer - T_1Q, "wartet"))
            elif aktiv[x] and aktiv[x][0] < i < aktiv[x][-1]:
                out.append((k, t, dauer, "wartet"))
        t += dauer
    return out, t


def idle_table(circuits):
    """Je Schaltkreis: Momente, Dauer, längste und gesamte Wartezeit, Zahl der Umkehrpulse."""
    zeilen = {}
    for name, kreis in circuits.items():
        seg, dauer = segments(kreis)
        warten = np.zeros(len(kreis.all_qubits()))
        for k, _, d, art in seg:
            if art == "wartet":
                warten[k] += d
        zeilen[name] = {"Momente": len(kreis), "Dauer (ns)": 1e9 * dauer, "längste Wartezeit (ns)": 1e9 * warten.max(),
                        "Wartezeit aller Qubits (ns)": 1e9 * warten.sum(),
                        "Umkehrpulse": sum(1 for s in seg if s[3] == DD)}
    return pd.DataFrame(zeilen).T.astype({"Momente": int, "Umkehrpulse": int})


def add_decoupling(circuit):
    """Setzt in jede Wartezeit eines Qubits, die mindestens zwei Momente lang ist, zwei Umkehrpulse X: bei etwa einem
    Viertel und drei Vierteln der Wartezeit. Die Phase läuft dann ein Viertel vorwärts, die Hälfte rückwärts und ein
    Viertel vorwärts und hebt sich auf. Zwei X sind zusammen die Identität: Der Schaltkreis rechnet dasselbe."""
    q = sorted(circuit.all_qubits())
    momente = [list(m.operations) for m in circuit]
    dauern = np.array([moment_duration(m) for m in circuit])
    for x in q:
        belegt = [i for i, m in enumerate(circuit) if m.operates_on([x])]
        for a, b in zip(belegt[:-1], belegt[1:]):
            frei = list(range(a + 1, b))
            if len(frei) < 2:
                continue
            start = np.concatenate([[0.0], np.cumsum(dauern[frei])])[:-1]      # Beginn jedes freien Moments
            gesamt = dauern[frei].sum()
            erster = int(np.argmin(abs(start - gesamt / 4)))
            zweiter = int(np.argmin(abs(start - 3 * gesamt / 4)))
            if zweiter == erster:
                zweiter = erster + 1
            for i in (frei[erster], frei[zweiter]):
                momente[i].append(cirq.X(x).with_tags(DD))
    return cirq.Circuit(cirq.Moment(ops) for ops in momente)


def success(circuit, sigma_hz=SIGMA_HZ, draws=400, seed=0):
    """Anteil der Durchläufe, die mit 0...0 enden, wenn jedes Qubit in jedem Durchlauf eine feste, zufällige
    Frequenzabweichung hat (Normalverteilung mit Streuung sigma_hz). Nach jedem Moment der Dauer T dreht sich die
    Phase von Qubit q um 2 pi * Abweichung * T. Rückgabe: (Mittelwert, statistischer Fehler)."""
    q = sorted(circuit.all_qubits())
    n = len(q)
    rng = np.random.default_rng(seed)
    delta = rng.normal(0.0, sigma_hz, (draws, n))
    bits = (np.arange(2 ** n)[:, None] >> (n - 1 - np.arange(n))) & 1          # Bit von Qubit q im Basiszustand
    vorzeichen = 1 - 2 * bits                                                   # +1 für 0, -1 für 1
    zustand = np.zeros((draws, 2 ** n), dtype=complex)
    zustand[:, 0] = 1.0
    for moment in circuit:
        u = cirq.Circuit(moment).unitary(qubit_order=q)
        winkel = 2 * np.pi * delta * moment_duration(moment)                    # Drehwinkel je Durchlauf und Qubit
        zustand = (zustand @ u.T) * np.exp(-0.5j * winkel @ vorzeichen.T)
    p = abs(zustand[:, 0]) ** 2
    return float(p.mean()), float(p.std(ddof=1) / np.sqrt(draws))


def compare(groessen=range(3, 10), draws=400, seed=0):
    """Erfolg (Anteil 0...0) je Kettenlänge für vier Fassungen desselben Schaltkreises. Rückgabe: Tabelle der
    Mittelwerte und Tabelle der statistischen Fehler."""
    mittel, fehler = {}, {}
    for n in groessen:
        fassungen = variants(n)
        werte = {name: success(kreis, draws=draws, seed=seed) for name, kreis in fassungen.items()}
        mittel[n] = {name: w[0] for name, w in werte.items()}
        fehler[n] = {name: w[1] for name, w in werte.items()}
    return pd.DataFrame(mittel).T.rename_axis("n"), pd.DataFrame(fehler).T.rename_axis("n")


def variants(n):
    """Vier Fassungen: Leiter, von der Mitte aus, und beide mit Decoupling."""
    leiter, mitte = ghz_mirror(n, "ladder"), ghz_mirror(n, "middle")
    return {"Leiter": leiter, "von der Mitte": mitte, "Leiter + Decoupling": add_decoupling(leiter),
            "von der Mitte + Decoupling": add_decoupling(mitte)}


def same_unitary(a, b):
    """Rechnen zwei Schaltkreise dasselbe? Unterschied der Matrizen (null = gleich bis auf eine globale Phase)."""
    q = sorted(a.all_qubits())
    u, v = a.unitary(qubit_order=q), b.unitary(qubit_order=q)
    return float(abs(1 - abs(np.trace(u.conj().T @ v)) / len(u)))
