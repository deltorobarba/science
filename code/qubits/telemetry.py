"""Notebook qubits: Kalibrierdaten (Telemetrie) zweier supraleitender Prozessoren in ein gemeinsames Format bringen.

Quellen: der öffentliche Schnappschuss des Google-Prozessors Willow, den Cirq mitliefert
(cirq_google.engine.virtual_engine_factory, Stand August 2024), und die Kalibrierdaten eines IBM-Prozessors
(backend.properties() und backend.target aus Qiskit). Beide werden zu zwei Tabellen: eine Zeile je Qubit, eine Zeile
je gekoppeltem Paar. Dazu: Vergleich der Mediane, Kohärenzgrenze eines Gatters und Suche nach der besten Kette.
"""
import numpy as np
import pandas as pd


class Chip:
    """Kalibrierdaten eines Prozessors.

    qubits: Tabelle je Qubit mit x, y (Lage), T1_us, T2_us, p01 (liest 1, obwohl 0 präpariert), p10 (liest 0, obwohl 1
            präpariert), e1q (Fehler eines Ein-Qubit-Gatters), jeweils als Wahrscheinlichkeit.
    pairs:  Tabelle je Paar mit a, b, e2q (Fehler eines Zyklus: ein Zwei-Qubit-Gatter samt den Ein-Qubit-Gattern auf
            beiden Qubits; so messen es beide Hersteller).
    t1q_ns, t2q_ns, tro_ns: Dauer von Ein-Qubit-Gatter, Zwei-Qubit-Gatter und Auslesen.
    measure: wie die Gatterfehler angegeben sind ("pauli" = Pauli-Fehler, "average" = mittlere Gatteruntreue).
    """

    def __init__(self, name, date, qubits, pairs, t1q_ns, t2q_ns, tro_ns, gate2q, measure):
        self.name, self.date, self.qubits, self.pairs = name, date, qubits, pairs
        self.t1q_ns, self.t2q_ns, self.tro_ns = t1q_ns, t2q_ns, tro_ns
        self.gate2q, self.measure = gate2q, measure

    def pauli_errors(self):
        """Gatterfehler im selben Maß für alle Chips: Pauli-Fehler (Wahrscheinlichkeit, dass irgendein Fehler passiert).
        Mittlere Gatteruntreue r -> Pauli-Fehler r * (d + 1) / d mit d = 2 (ein Qubit) bzw. d = 4 (zwei Qubits)."""
        faktor = (1.5, 1.25) if self.measure == "average" else (1.0, 1.0)
        return faktor[0] * self.qubits.e1q, faktor[1] * self.pairs.e2q


def willow(processor="willow_pink"):
    """Liest den Schnappschuss eines Google-Prozessors, den Cirq mitliefert (kein Zugang nötig).
    Auslesen: single_qubit_p00_error ist 1 - P(0 gelesen | 0 präpariert), also p01; p11_error entsprechend p10."""
    import datetime
    from cirq_google.engine import virtual_engine_factory as vef
    cal = vef.load_median_device_calibration(processor)
    device = vef.create_device_from_processor_id(processor)
    one = lambda key: {k[0]: float(v[0]) for k, v in cal[key].items()}
    qubits = pd.DataFrame({"T1_us": one("single_qubit_idle_t1_micros"), "p01": one("single_qubit_p00_error"),
                           "p10": one("single_qubit_p11_error"), "e1q": one("single_qubit_rb_pauli_error_per_gate")})
    qubits["T2_us"] = np.nan                                  # der Schnappschuss enthält kein T2
    qubits["x"], qubits["y"] = [q.col for q in qubits.index], [-q.row for q in qubits.index]
    qubits.index = [f"{q.row}_{q.col}" for q in qubits.index]
    key2 = next(k for k in cal if k.endswith("xeb_pauli_error_per_cycle"))
    pairs = pd.DataFrame([{"a": f"{a.row}_{a.col}", "b": f"{b.row}_{b.col}", "e2q": float(v[0])}
                          for (a, b), v in cal[key2].items()])
    dauer = {str(k).split("\n")[0]: v.total_nanos() for k, v in device.metadata.gate_durations.items()}
    t1q = next(v for k, v in dauer.items() if "PhasedXZGate" in k)
    t2q = next(v for k, v in dauer.items() if "CZ" in k)
    tro = next(v for k, v in dauer.items() if "MeasurementGate" in k)
    date = datetime.datetime.fromtimestamp(cal.timestamp / 1000, datetime.timezone.utc).strftime("%Y-%m-%d")
    name = "Google " + processor.split("_")[0].capitalize()
    return Chip(name, date, qubits.sort_index(), pairs, t1q, t2q, tro, "CZ", "pauli")


def _coordinates(n, edges):
    """Lage der Qubits eines IBM-Chips (Heavy-Hex) aus der Nummerierung: Nachbarn mit Nummern i, i+1 liegen in einer
    Zeile, alle anderen Kanten führen über ein Brücken-Qubit in die nächste Zeile."""
    nb = {i: [] for i in range(n)}
    for a, b in edges:
        nb[a].append(b), nb[b].append(a)
    pos, offen = {0: (0, 0)}, [0]
    while offen:
        a = offen.pop()
        for b in nb[a]:
            if b not in pos:
                x, y = pos[a]
                pos[b] = (x + (b - a), y) if abs(b - a) == 1 else (x, y - np.sign(b - a))
                offen.append(b)
    return pd.DataFrame({q: pos.get(q, (np.nan, np.nan)) for q in range(n)}, index=["x", "y"]).T


def ibm(backend):
    """Liest die Kalibrierdaten eines IBM-Prozessors (echtes Backend oder mitgelieferter Schnappschuss)."""
    props, target, n = backend.properties(), backend.target, backend.num_qubits
    gate2q = next(g for g in ("cz", "ecr", "cx") if g in target.operation_names)
    wert = lambda q, name: next((p.value for p in props.qubits[q] if p.name == name), np.nan)

    def zeit(q, name):                                       # T1 oder T2 in µs; fehlt bei einem abgeschalteten Qubit
        try:
            return props.qubit_property(q, name)[0] * 1e6
        except Exception:
            return np.nan

    qubits = pd.DataFrame({"T1_us": [zeit(q, "T1") for q in range(n)], "T2_us": [zeit(q, "T2") for q in range(n)],
                           "p01": [wert(q, "prob_meas1_prep0") for q in range(n)],
                           "p10": [wert(q, "prob_meas0_prep1") for q in range(n)],
                           "e1q": [target["sx"][(q,)].error for q in range(n)]})
    kanten = {}
    for (a, b), p in target[gate2q].items():                 # beide Richtungen einer Kopplung zu einem Paar
        if p is not None and p.error is not None:
            kanten.setdefault((min(a, b), max(a, b)), []).append(p.error)
    pairs = pd.DataFrame([{"a": a, "b": b, "e2q": float(np.mean(e))} for (a, b), e in sorted(kanten.items())])
    pairs.loc[pairs.e2q >= 0.5, "e2q"] = np.nan               # IBM trägt bei einer abgeschalteten Kopplung den Fehler 1 ein
    qubits[["x", "y"]] = _coordinates(n, list(kanten)).values
    t1q = np.median([target["sx"][(q,)].duration for q in range(n)]) * 1e9
    t2q = np.nanmedian([p.duration for p in target[gate2q].values() if p is not None and p.duration]) * 1e9
    tro = np.median([target["measure"][(q,)].duration for q in range(n)]) * 1e9
    typ = getattr(backend, "processor_type", None) or {}
    name = f"IBM {typ.get('family', '')} r{typ.get('revision', '')}".replace(" r ", " ").strip(" r") + f" ({backend.name})"
    return Chip(name, props.last_update_date.strftime("%Y-%m-%d"), qubits, pairs, t1q, t2q, tro, gate2q.upper(),
                "average")


def coherence_limit(t_ns, T1_us, T2_us, n_qubits=1):
    """Mittlere Gatteruntreue, die allein aus T1 und T2 folgt, wenn n_qubits Qubits t_ns lang warten.

    Ein Qubit: r = (3 - exp(-t/T1) - 2 exp(-t/T2)) / 6. Zwei Qubits: aus den Prozess-Fidelities beider Qubits,
    F_pro = F_pro,1 * F_pro,2 und F_avg = (d F_pro + 1) / (d + 1) mit d = 4.
    """
    t, T1, T2 = t_ns * 1e-9, np.asarray(T1_us, float) * 1e-6, np.asarray(T2_us, float) * 1e-6
    f_pro = (1 + np.exp(-t / T1) + 2 * np.exp(-t / T2)) / 4          # Prozess-Fidelity eines wartenden Qubits
    d = 2 ** n_qubits
    return 1 - (d * f_pro ** n_qubits + 1) / (d + 1)


def summary(chip):
    """Tabelle: je Kennzahl Median, bester und schlechtester Wert, in üblichen Einheiten."""
    q, p = chip.qubits, chip.pairs
    reihen = [("T1 (µs)", q.T1_us, 1, True), ("T2 (µs)", q.T2_us, 1, True),
              ("Auslesefehler 0→1 (%)", q.p01, 100, False), ("Auslesefehler 1→0 (%)", q.p10, 100, False),
              ("Fehler Ein-Qubit-Gatter (%)", q.e1q, 100, False), (f"Fehler {chip.gate2q}-Zyklus (%)", p.e2q, 100, False)]
    out = []
    for name, s, f, gross_ist_gut in reihen:
        s = s.dropna() * f
        if len(s):
            best, worst = (s.max(), s.min()) if gross_ist_gut else (s.min(), s.max())
            out.append({"Kennzahl": name, "Anzahl": len(s), "Median": s.median(), "bester": best, "schlechtester": worst})
    return pd.DataFrame(out).set_index("Kennzahl")


def compare(chips):
    """Vergleich der Mediane mehrerer Chips, Gatterfehler im selben Maß (Pauli-Fehler).

    Kohärenzgrenze: Pauli-Fehler eines Zyklus (Ein-Qubit-Gatter, dann Zwei-Qubit-Gatter), der allein aus T1 und T2
    der beiden Qubits folgt. Fehlt T2 in den Daten, wird mit dem Bestfall T2 = 2 T1 gerechnet (untere Schranke).
    """
    spalten = {}
    for c in chips:
        e1, e2 = c.pauli_errors()
        T1, T2 = c.qubits.T1_us.median(), c.qubits.T2_us.median()
        grenze = 1.25 * coherence_limit(c.t1q_ns + c.t2q_ns, T1, T2 if np.isfinite(T2) else 2 * T1, 2)
        spalten[f"{c.name}, {c.date}"] = {
            "Qubits": len(c.qubits), "Kopplungen": int(c.pairs.e2q.notna().sum()),
            "T1 (µs)": T1, "T2 (µs)": T2,
            "Dauer Ein-Qubit-Gatter (ns)": c.t1q_ns, "Dauer Zwei-Qubit-Gatter (ns)": c.t2q_ns,
            "Dauer Auslesen (ns)": c.tro_ns, "Zwei-Qubit-Gatter je T1": T1 * 1000 / c.t2q_ns,
            "Pauli-Fehler Ein-Qubit-Gatter (%)": 100 * e1.median(), "Pauli-Fehler Zyklus (%)": 100 * e2.median(),
            "Kohärenzgrenze Zyklus (%)": 100 * grenze,
            "Auslesefehler, Mittel beider Richtungen (%)": 100 * ((c.qubits.p01 + c.qubits.p10) / 2).median()}
    tabelle = pd.DataFrame(spalten)
    return tabelle.apply(lambda zeile: zeile.map(lambda v: "" if pd.isna(v) else f"{v:.0f}" if abs(v) >= 100
                                                 else f"{v:.1f}" if abs(v) >= 10 else f"{v:.3f}"), axis=1)


def chains(chip, n):
    """Alle einfachen Ketten aus n benachbarten Qubits mit ihrer vorhergesagten Erfolgswahrscheinlichkeit.

    Vorhersage: Produkt aus (1 - Fehler) aller Operationen eines Schaltkreises, der die Kette einmal verschränkt:
    n - 1 Zyklen mit Zwei-Qubit-Gatter (Pauli-Fehler, die Ein-Qubit-Gatter sind darin enthalten) und n Auslesungen.
    Qubits mit einem Fehler über 50 % (abgeschaltet) kommen in keiner Kette vor.
    Rückgabe: (Ketten als Liste von Qubit-Listen, Vorhersagen als Array), absteigend sortiert.
    """
    q = chip.qubits
    p = chip.pairs.assign(e2q=chip.pauli_errors()[1]).dropna(subset=["e2q"])
    ids = list(q.index)
    nr = {name: i for i, name in enumerate(ids)}
    defekt = set(np.flatnonzero(((q.e1q >= 0.5) | (q.p01 >= 0.5) | (q.p10 >= 0.5)).values))
    lro = np.log1p(-((q.p01 + q.p10) / 2).clip(upper=0.5).values)
    nb = [[] for _ in ids]
    for a, b, e in zip(p.a, p.b, p.e2q):
        nb[nr[a]].append((nr[b], np.log1p(-e))), nb[nr[b]].append((nr[a], np.log1p(-e)))
    ketten, werte = [], []
    for start in set(range(len(ids))) - defekt:
        stapel = [((start,), lro[start])]
        while stapel:
            weg, s = stapel.pop()
            if len(weg) == n:
                if weg[0] < weg[-1]:                            # jede Kette nur in einer Richtung zählen
                    ketten.append(weg), werte.append(s)
                continue
            for b, le in nb[weg[-1]]:
                if b not in weg and b not in defekt:
                    stapel.append((weg + (b,), s + le + lro[b]))
    order = np.argsort(werte)[::-1]
    return [[ids[i] for i in ketten[k]] for k in order], np.exp(np.array(werte)[order])


def predict(chip, chain, readout=True):
    """Vorhergesagte Erfolgswahrscheinlichkeit einer Kette wie in chains(), wahlweise ohne die Auslesefehler."""
    q, e2 = chip.qubits, chip.pauli_errors()[1]
    fehler = {frozenset(k): e for k, e in zip(zip(chip.pairs.a, chip.pairs.b), e2)}
    wert = np.prod([1 - fehler[frozenset((a, b))] for a, b in zip(chain[:-1], chain[1:])])
    if readout:
        wert *= np.prod(1 - (q.p01[chain] + q.p10[chain]).values / 2)
    return float(wert)


def dashboard(backends):
    """Die Kennzahlen, die die Seite von IBM je Prozessor zeigt, aus den Kalibrierdaten nachgerechnet.

    backends: Liste von IBM-Backends (Konto oder Schnappschuss). Rückgabe: Tabelle mit einer Spalte je Prozessor, die
    Zeilen heißen wie auf der Seite. Fehler stehen wie dort als Zahl: 1.53E-3 = 0,153 %. So wird gerechnet:
    Kopplungen = Kanten des Gitters; Phys. Qubits laut IBM = backend.physical_qubits (programmierbare Qubits, Koppler
    und Schaltungen zum Zurücksetzen); 2Q Fehler (geschichtet) = 4/5 (1 - LF^(1/99)) mit der Layer Fidelity LF der
    Kette aus 100 Qubits (Eintrag lf_100); MCPS höchstens 1 / (Pause zwischen zwei Schüssen + Dauer des Auslesens);
    ZZ = Median der Einträge zz_… (in GHz, von IBM nicht erklärt: nach Name und Größe die dauernde ZZ-Kopplung
    zwischen Nachbarn).
    """
    zahl = lambda v: "" if v is None or not np.isfinite(v) else f"{v:.2E}".replace("E-0", "E-")
    ganz = lambda v: "" if v is None or not np.isfinite(v) else f"{v:,.0f}".replace(",", " ")
    spalten = {}
    for b in backends:
        props, conf, n = b.properties(), b.configuration(), b.num_qubits
        chip = ibm(b)
        q, e2 = chip.qubits, chip.pairs.e2q
        lesen = (q.p01 + q.p10) / 2
        kanten = {tuple(sorted(k)) for k in b.coupling_map.get_edges()}
        nachbarn = np.bincount(np.array(sorted(kanten)).ravel(), minlength=n)
        allgemein = {g.name: g.value for g in props.general}
        zz = np.array([v for name, v in allgemein.items() if name.startswith("zz_") and v != 0]) * 1e6      # GHz -> kHz
        lf = allgemein.get("lf_100", np.nan)
        init = pd.Series([next((p.value for p in props.qubits[i] if p.name == "init_error"), np.nan) for i in range(n)])
        typ = getattr(b, "processor_type", None) or {}
        spalten[b.name] = {
            "Prozessortyp": f"{typ.get('family', '')} r{typ.get('revision', '')}",
            "QPU Version": b.backend_version,
            "Kalibrierdaten vom": chip.date,
            "Prog. Qubits": ganz(n),
            "Kopplungen (Kanten des Gitters)": ganz(len(kanten)),
            "Phys. Qubits laut IBM": ganz(getattr(b, "physical_qubits", None)),
            "Prog. Qubits + Kopplungen": ganz(n + len(kanten)),
            "Nachbarn je Qubit, höchstens": ganz(nachbarn.max()),
            "Basis Gates": ", ".join(conf.basis_gates),
            "Dauer Zwei-Qubit-Gatter (ns)": ganz(chip.t2q_ns),
            "ZZ zwischen Nachbarn, Median (kHz)": f"{np.median(zz):.1f}" if len(zz) else "",
            "2Q Fehler (am besten)": zahl(e2.min()),
            "2Q-Fehler (Median)": zahl(e2.median()),
            "2Q Fehler (geschichtet)": zahl(0.8 * (1 - lf ** (1 / 99))),
            "SX-Fehler (Median)": zahl(q.e1q.median()),
            "Ablesefehler (Median)": zahl(lesen.median()),
            "Ablesefehler, schlechtestes Qubit": f"{zahl(lesen.max())} (Qubit {lesen.idxmax()})",
            "Initialisierungsfehler (Median)": zahl(init.median()),
            "T1 (Median, µs)": f"{q.T1_us.median():.1f}",
            "T2 (Median, µs)": f"{q.T2_us.median():.1f}",
            "Pause zwischen zwei Schüssen (µs)": ganz(conf.default_rep_delay * 1e6),
            "MCPS, höchstens (Hz)": ganz(1 / (conf.default_rep_delay + chip.tro_ns * 1e-9)),
            "CLOPS": ganz(getattr(conf, "clops_h", None))}
    tabelle = pd.DataFrame(spalten)
    return tabelle.loc[(tabelle != "").any(axis=1)]                   # Zeilen ohne jeden Wert (z. B. Initialisierung) fallen weg
