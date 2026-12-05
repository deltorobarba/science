"""Für diagnose.ipynb: die gespeicherten Rohdaten der Läufe als Tabellen.

Quelle ist der private Datenordner der Läufe (Diagnose-, Scan- und Tomografie-Dateien als JSON, OTOC-Läufe als npz).
Die Dateien werden nur gelesen. Zeitstempel sind UTC, Winkel stehen in Einheiten von π, die Qubits heißen wie in
`replay` (Q0 = 13C, Q1 = H1, Q2 bis Q8 die übrigen Protonen).
"""
import json

import numpy as np
import pandas as pd

import replay

DATA = replay.lab.DATA_DIR
PLACE = {(q.row, q.col): k for k, q in enumerate(replay.lab.CHAIN)}
wrap = lambda x: (x + 1) % 2 - 1                      # Winkel in Einheiten von π nach [-1, 1)


def stamps(kind):
    """Zeitstempel aller gespeicherten Hardware-Dateien einer Art (diagnose, scan, tomo, tomo_layers, otoc)."""
    ext = "npz" if kind == "otoc" else "json"
    return sorted(p.stem.split("hardware_")[-1] for p in DATA.glob(f"{kind}_9q_hardware_*.{ext}"))


def load(kind, stamp):
    return json.loads((DATA / f"{kind}_9q_hardware_{stamp}.json").read_text())


def when(stamp):
    return f"{stamp[4:6]}-{stamp[6:8]} {stamp[9:11]}:{stamp[11:13]}"


def values(stamp):
    """{Test: <X>} eines Diagnose-Laufs."""
    return {row["test"]: row["x"] for row in load("diagnose", stamp)["results"] if "x" in row}


def _form(data):
    if data.get("cz_cphase"):
        return "Potenz von CZ"
    return "Two-Pulse, Z-Phasen von Hand ausgeglichen" if any(data.get("z_comp") or [0]) else "Two-Pulse-Gatter"


def pair_name(pair):
    return "–".join(f"Q{PLACE[tuple(q)]}" for q in pair)


def inventory():
    return pd.DataFrame([{"Art": name, "Befehl": command, "Dateien": len(stamps(kind)),
                          "von": when(stamps(kind)[0]), "bis": when(stamps(kind)[-1])}
                         for name, command, kind in (("kleine Echo- und Phasentests", "diagnose", "diagnose"),
                                                     ("Butterfly auf jedem Proton", "scan", "scan"),
                                                     ("jedes Gatter einzeln", "tomo", "tomo"),
                                                     ("jedes Gatter in seiner Lage", "tomo --layers", "tomo_layers"),
                                                     ("OTOC-Läufe", "run", "otoc"))]).set_index("Art")


# ---- Schritt 1 und 2: das C–H1-Gatter --------------------------------------------------------------------------------
def echo(shown, ideal):
    """<X> nach n Gattern vor und n zurück, für die gezeigten Läufe; erste Zeile: ohne Fehler (Simulator)."""
    columns = [(f"H1 = {bit}", f"n = {n}") for bit in (0, 1) for n in (1, 2, 4)]
    keys = [f"cphase  n = {n}, H1 = {bit}" for bit in (0, 1) for n in (1, 2, 4)]
    rows = {("ohne Fehler (Simulator)", ""): [ideal[k] for k in keys]}
    for stamp in shown:
        v = values(stamp)
        rows[(when(stamp), _form(load("diagnose", stamp)))] = [v[k] for k in keys]
    table = pd.DataFrame(rows, index=pd.MultiIndex.from_tuples(columns)).T
    table.index.names = ["Lauf (UTC)", "C–H1-Gatter gesendet als"]
    return table.round(2)


def echo_curves(shown):
    """Je Lauf: n, <X> mit H1 = 0, Fehler und die Phase je Paar, die aus n = 1 folgt (in Grad)."""
    out = {}
    for stamp in shown:
        rows = {r["test"]: r for r in load("diagnose", stamp)["results"]}
        x = [rows[f"cphase  n = {n}, H1 = 0"]["x"] for n in (1, 2, 4)]
        err = [rows[f"cphase  n = {n}, H1 = 0"]["error"] for n in (1, 2, 4)]
        out[f"{when(stamp)}: {_form(load('diagnose', stamp))}"] = {"n": [1, 2, 4], "x": x, "err": err,
                                                                 "delta": float(np.degrees(np.arccos(np.clip(x[0], -1, 1))))}
    return out


def phases():
    """Alle Läufe mit X- und Y-Messung: Z-Phasen des C–H1-Gatters auf beiden Qubits und sein bedingter Phasenwinkel."""
    rows = []
    for stamp in stamps("diagnose"):
        data, v = load("diagnose", stamp), values(stamp)
        if "h1phase forward, n = 1, 13C = 0, X" not in v:
            continue
        a = replay.angles(v)
        rows.append({"Lauf (UTC)": when(stamp), "gesendet als": _form(data), "Z-Phase 13C": a["z_13c"], "Z-Phase H1": a["z_h1"],
                     "bedingte Phase vorwärts": a["cond_forward"], "rückwärts": a["cond_inverse"],
                     "Echo n = 1": v["cphase  n = 1, H1 = 0"], "Echo n = 4": v["cphase  n = 4, H1 = 0"]})
    return pd.DataFrame(rows).set_index("Lauf (UTC)").round(3)


def compare(stamp, model):
    """Gemessenes Echo eines Laufs neben dem Echo, das aus seinen eigenen gemessenen Phasen folgt."""
    v = values(stamp)
    rows = [{"Test": f"n = {n}, H1 = {bit}", "gerechnet aus den Phasen": model[f"cphase  n = {n}, H1 = {bit}"],
             "gemessen": v[f"cphase  n = {n}, H1 = {bit}"]} for bit in (0, 1) for n in (1, 2, 4)]
    return pd.DataFrame(rows).set_index("Test").round(2).T


# ---- Schritt 3: Tauschgatter und Inverses ----------------------------------------------------------------------------
SWAP_TESTS = [(n, bit) for bit in (0, 1) for n in (1, 3)]


def swap():
    """Swap-Echo aller Läufe: n Gatter vor und n zurück auf dem Paar Q3–Q4, Nachbar in 0 oder 1."""
    rows = []
    for stamp in stamps("diagnose"):
        v = values(stamp)
        row = {"Lauf (UTC)": when(stamp)}
        for z in ("virtual Z", "physical Z"):
            for n, bit in SWAP_TESTS:
                row[({"virtual Z": "virtuelles Z", "physical Z": "Z als Puls"}[z], f"n = {n}, Nachbar {bit}")] = \
                    v[f"swap    n = {n}, neighbour = {bit}, {z}"]
        rows.append(row)
    table = pd.DataFrame(rows).set_index("Lauf (UTC)")
    table.columns = pd.MultiIndex.from_tuples(table.columns)
    return table.round(2)


def swap_sensitivity(theta, common, phi):
    """Swap-Echo ohne Rauschen, wenn genau eine Größe des Tauschgatters falsch ist (Simulator)."""
    cases = {"Tauschwinkel θ falsch": {"theta": theta}, "gemeinsame Phase": {"common": common},
             "bedingter Phasenwinkel φ falsch": {"phi": phi}}
    rows = {}
    for name, error in cases.items():
        model = replay.run_tests(prefixes=("swap",), swap=error)
        rows[f"{name} ({list(error.values())[0]:.2f} π)"] = {f"n = {n}, Nachbar {bit}": model[f"swap    n = {n}, neighbour = {bit}, virtual Z"]
                                                             for n, bit in SWAP_TESTS}
    return pd.DataFrame(rows).T.round(3)


# ---- Schritt 4: warten -----------------------------------------------------------------------------------------------
RAMSEY_NS, IDLE_US = (100, 200, 300, 400, 600, 800, 1000), (4, 8, 20)


def waits():
    """Ramsey (kurz warten) und Warten über 4, 8 und 20 µs mit und ohne Echo-Puls, je Lauf."""
    rows, ramsey, plain, echoed = [], [], [], []
    for stamp in stamps("diagnose"):
        v = values(stamp)
        row = {"Lauf (UTC)": when(stamp)}
        if "ramsey  100 ns" in v:
            ramsey.append([v[f"ramsey  {t} ns"] for t in RAMSEY_NS])
            row["Ramsey, kleinster Wert"] = min(ramsey[-1])
        for t in IDLE_US:
            row[f"{t} µs ohne"] = v[f"idle    {t} us, no echo"]
            row[f"{t} µs mit Echo-Puls"] = v[f"idle    {t} us, one echo pulse"]
        plain.append([v[f"idle    {t} us, no echo"] for t in IDLE_US])
        echoed.append([v[f"idle    {t} us, one echo pulse"] for t in IDLE_US])
        rows.append(row)
    table = pd.DataFrame(rows).set_index("Lauf (UTC)").round(2)
    return {"table": table, "ramsey": np.array(ramsey), "plain": np.array(plain), "echoed": np.array(echoed)}


def coherence(echoed, first=1):
    """Zerfallszeit aus den Werten mit Echo-Puls ab dem Lauf `first` (davor lief die alte Kalibrierung):
    Gerade durch ln<X> gegen t. Rückgabe: Zeit in µs, Streuung der Werte je Wartezeit."""
    mean = echoed[first:].mean(axis=0)
    slope = np.polyfit(IDLE_US, np.log(mean), 1)[0]
    return {"t2_us": float(-1 / slope), "mean": mean, "spread": echoed[first:].std(axis=0, ddof=1)}


# ---- Schritt 5: scan -------------------------------------------------------------------------------------------------
def scan(shown):
    """Butterfly auf je einem Proton: gemessenes OTOC / Echo neben dem idealen Wert derselben Schaltkreise."""
    rows = []
    for stamp in shown:
        for r in load("scan", stamp)["results"]:
            ratio = r["otoc"] / r["loschmidt"]
            err = np.hypot(r["otoc_err"] / r["loschmidt"], r["otoc"] * r["loschmidt_err"] / r["loschmidt"] ** 2)
            name = "Methyl (H6, H7, H8)" if len(r["butterfly"]) == 3 else f"H{r['butterfly'][0]}"
            rows.append({"Lauf (UTC)": when(stamp), "Schritte": r["steps"], "Butterfly auf": name, "Echo": r["loschmidt"],
                         "OTOC / Echo": ratio, "±": err, "ideal": r["ideal_otoc"],
                         "Anteil am idealen Kontrast": (1 - ratio) / (1 - r["ideal_otoc"])})
    return pd.DataFrame(rows)


def scan_summary(table):
    """Mittel über die Läufe: H1 gegen die übrigen Positionen, je Zahl der Schritte."""
    rows = []
    for steps, part in table.groupby("Schritte"):
        for name, sel in (("H1", part["Butterfly auf"] == "H1"), ("alle anderen Positionen", part["Butterfly auf"] != "H1")):
            p = part[sel]
            rows.append({"Schritte": steps, "Butterfly auf": name, "OTOC / Echo gemessen": p["OTOC / Echo"].mean(),
                         "ideal": p["ideal"].mean(), "Anteil am idealen Kontrast": (1 - p["OTOC / Echo"].mean()) / (1 - p["ideal"].mean()),
                         "kleinster / größter Anteil": f"{p['Anteil am idealen Kontrast'].min():.2f} / {p['Anteil am idealen Kontrast'].max():.2f}"})
    return pd.DataFrame(rows).set_index(["Schritte", "Butterfly auf"]).round(2)


# ---- Schritt 6: jedes Gatter einzeln ---------------------------------------------------------------------------------
def elements(row):
    return {k: complex(*row[k]) for k in ("u_aa", "u_ba", "u_ab", "u_bb", "p")}


def element_table(measured, theta, phi):
    """Die fünf Matrixelemente aus der Tomografie neben denen des idealen fSim(theta, phi)."""
    ideal = {"u_aa": np.cos(theta * np.pi), "u_bb": np.cos(theta * np.pi), "u_ab": -1j * np.sin(theta * np.pi),
             "u_ba": -1j * np.sin(theta * np.pi), "p": np.exp(-1j * phi * np.pi)}
    rows = {name: {"Betrag": abs(measured[name]), "Phase": np.angle(measured[name]) / np.pi, "Betrag ideal": abs(ideal[name]),
                   "Phase ideal": np.angle(ideal[name]) / np.pi,
                   "Phase − ideal": wrap(np.angle(measured[name]) / np.pi - np.angle(ideal[name]) / np.pi)}
            for name in ("u_aa", "u_bb", "u_ab", "u_ba", "p")}
    return pd.DataFrame(rows).T.round(3)


def tomo(stamp):
    """Alle einzeln vermessenen Gatter eines Laufs: Abweichungen von Winkeln und Phasen, Sichtbarkeit."""
    rows = []
    for r in load("tomo", stamp)["results"]:
        if "u_aa" not in r:
            continue
        e = elements(r)
        a = wrap(np.angle(e["u_ab"]) / np.pi + 0.5)
        b = wrap(np.angle(e["u_ba"]) / np.pi + 0.5)
        swap_type = r["theta_pi"] > 0
        # bedingte Phase: Phase von |11> gegen die Summe der Phasen der beiden einfach angeregten Zustände
        single = np.angle(e["u_ab"]) + np.angle(e["u_ba"]) + np.pi if swap_type else np.angle(e["u_aa"]) + np.angle(e["u_bb"])
        conditional = (single - np.angle(e["p"])) / np.pi
        rows.append({"Paar": pair_name(r["pair"]), "θ Ziel": r["theta_pi"], "φ Ziel": r["phi_pi"],
                     "θ − Ziel": r["theta_measured_pi"] - r["theta_pi"] if swap_type else np.nan,
                     "φ − Ziel": wrap(conditional - r["phi_pi"]),
                     "gemeinsame Phase": (a + b) / 2 if swap_type else np.nan,
                     "gegenläufige Phase": (a - b) / 2 if swap_type else np.nan,
                     "Z-Phase q0": np.nan if swap_type else np.angle(e["u_aa"]) / np.pi,
                     "Z-Phase q1": np.nan if swap_type else np.angle(e["u_bb"]) / np.pi,
                     "Sichtbarkeit": float(np.mean(r["visibility"]))})
    return pd.DataFrame(rows)


def tomo_summary(table):
    s = table[table["θ Ziel"] > 0]
    c = table[table["θ Ziel"] == 0].iloc[0]
    rows = {"Tauschwinkel θ − Ziel": (s["θ − Ziel"].mean(), s["θ − Ziel"].abs().mean(), s["θ − Ziel"].abs().max()),
            "bedingter Phasenwinkel φ − Ziel": (s["φ − Ziel"].mean(), s["φ − Ziel"].abs().mean(), s["φ − Ziel"].abs().max()),
            "gemeinsame Phase": (s["gemeinsame Phase"].mean(), s["gemeinsame Phase"].abs().mean(), s["gemeinsame Phase"].abs().max()),
            "gegenläufige Phase": (s["gegenläufige Phase"].mean(), s["gegenläufige Phase"].abs().mean(),
                                   s["gegenläufige Phase"].abs().max())}
    summary = pd.DataFrame(rows, index=["Mittel", "mittlerer Betrag", "größter Betrag"]).T.round(3)
    text = (f"{len(s)} Tauschgatter und das C–H1-Gatter ({c['Paar']}); Sichtbarkeit {table['Sichtbarkeit'].min():.2f} bis "
            f"{table['Sichtbarkeit'].max():.2f}. C–H1-Gatter: Z-Phasen {c['Z-Phase q0']:+.2f} π und {c['Z-Phase q1']:+.2f} π, "
            f"bedingter Phasenwinkel {c['φ − Ziel']:+.3f} π neben dem Ziel.")
    return summary, text


def swap_prediction(pairs):
    """Sagt die einzeln gemessene Matrix des Tauschgatters Q3–Q4 das Swap-Echo voraus?
    pairs: [(Zeitstempel der Tomografie, Zeitstempel des Diagnose-Laufs daneben), ...]."""
    rows = []
    for tomo_stamp, diagnose_stamp in pairs:
        row = next(r for r in load("tomo", tomo_stamp)["results"]
                   if pair_name(r["pair"]) == "Q3–Q4" and abs(r["theta_pi"] - 0.4942) < 1e-6)
        model = replay.run_tests(prefixes=("swap",), swap_matrix=replay.unitary_from(elements(row)))
        v = values(diagnose_stamp)
        for n, bit in SWAP_TESTS:
            key = f"swap    n = {n}, neighbour = {bit}, "
            rows.append({"Tomografie": when(tomo_stamp), "Echo gemessen um": when(diagnose_stamp), "Test": f"n = {n}, Nachbar {bit}",
                         "aus der gemessenen Matrix": model[key + "virtual Z"], "gemessen, virtuelles Z": v[key + "virtual Z"],
                         "gemessen, Z als Puls": v[key + "physical Z"]})
    return pd.DataFrame(rows).set_index(["Tomografie", "Echo gemessen um", "Test"]).round(2)


# ---- OTOC-Läufe je Anfangszustand (für Schritt 7 und 8) --------------------------------------------------------------
def _ideal_cache():
    path = DATA / "ideal_values.json"
    return json.loads(path.read_text()) if path.exists() else {}


def per_state(stamp, cache=None):
    """Ein OTOC-Lauf: je Zahl der Schritte Echo und OTOC jedes Anfangszustands, sein H1-Bit und (wenn vorhanden) die
    idealen Werte derselben Schaltkreise. Wie die Auswertung der Läufe, aber ohne etwas zu schreiben."""
    data = np.load(DATA / f"otoc_9q_hardware_{stamp}.npz")
    info = json.loads(str(data["info"]))
    meta = info["metadata"]
    measured = np.array([m["sign"] * (1 - 2 * np.mean(bits)) for bits, m in zip(data["measurements"], meta)])
    cache = _ideal_cache() if cache is None else cache
    ideal = cache.get(f"steps {info['steps']} states {info['states']} seed {info['seed']}")
    rng = np.random.default_rng(info["seed"])                 # dieselben Ziehungen wie beim Bau der Schaltkreise
    bit = {(k, s): rng.integers(0, 2, size=9)[1] for k in range(len(info["steps"])) for s in range(info["states"])}
    rows = []
    for k, steps in enumerate(info["steps"]):
        def states(array, butterfly):
            return np.array([np.mean([x for x, m in zip(array, meta) if m["time_index"] == k and m["state"] == s
                                      and m["butterfly"] == butterfly]) for s in range(info["states"])])
        row = {"steps": steps, "echo": states(measured, False), "otoc": states(measured, True),
               "h1": np.array([bit[(k, s)] for s in range(info["states"])])}
        if ideal is not None:
            row["ideal_ratio"] = states(np.array(ideal), True).mean() / states(np.array(ideal), False).mean()
        rows.append(row)
    return info, rows


def share(row):
    """Anteil am idealen Kontrast eines Laufs bei einer Tiefe und sein Standardfehler (gepaart je Anfangszustand)."""
    scale = row["echo"].mean() * (row["ideal_ratio"] - 1)
    diff = row["otoc"] - row["echo"]
    return diff.mean() / scale, diff.std(ddof=1) / np.sqrt(len(diff)) / abs(scale)


def _minutes(stamp):
    return int(stamp[6:8]) * 1440 + int(stamp[9:11]) * 60 + int(stamp[11:13])


# ---- Schritt 7: Gatter in ihrer Lage, und die Rechnung mit den gemessenen Phasen -------------------------------------
def layers(day="20261201", window=15):
    """Alle Lagen-Messungen eines Tags ohne Ausgleich: Größe der gemeinsamen Phasen und der Kontrast, den die Rechnung
    mit genau diesen Phasen lässt. Dazu die Paare: jeder Zwei-Schritt-Block ohne Eingriff, zu dem es höchstens `window`
    Minuten davor oder danach eine Lagen-Messung gibt, mit seinem gemessenen Kontrast."""
    def valid(data):          # in der Störung vom 2026-12-01 (19:01 bis 19:31) lieferte der Prozessor nur Einsen
        return 0.5 < np.median([v for r in data["results"] if "visibility" in r for v in r["visibility"]]) < 1.1

    chosen = [s for s in stamps("tomo_layers") if s.startswith(day) and not load("tomo_layers", s).get("gate_comp_used")
              and valid(load("tomo_layers", s))]
    computed, ideal = replay.measured_phase_contrast(chosen)
    cache = _ideal_cache()
    blocks = []
    for stamp in stamps("otoc"):
        if not stamp.startswith(day):
            continue
        info, rows = per_state(stamp, cache)
        plain = not (info.get("twirl") or info.get("gate_comp") or info.get("warmup"))
        for row in rows:
            if row["steps"] == 2 and plain and "ideal_ratio" in row and row["echo"].mean() > 0.3:
                blocks.append((stamp, *share(row)))
    table = pd.DataFrame([{"Lagen gemessen (UTC)": when(s), "gemeinsame Phase rms": computed[s]["rms"],
                           "größte": computed[s]["max"], "Rechnung: Anteil bei 2 Schritten": computed[s]["share"][0],
                           "bei 3 Schritten": computed[s]["share"][1]} for s in chosen]).set_index("Lagen gemessen (UTC)")
    pairs = []
    for stamp, value, error in blocks:                     # zu jedem Block die zeitlich nächste Lagen-Messung
        nearest = min(chosen, key=lambda s: abs(_minutes(s) - _minutes(stamp)))
        if abs(_minutes(nearest) - _minutes(stamp)) <= window:
            pairs.append({"Block (UTC)": when(stamp), "Lagen gemessen": when(nearest)[6:],
                          "Rechnung": computed[nearest]["share"][0], "gemessen": value, "±": error})
    columns = ["Block (UTC)", "Lagen gemessen", "Rechnung", "gemessen", "±"]
    return table, pd.DataFrame(pairs, columns=columns).set_index("Block (UTC)"), ideal


def pair_sentence(pairs):
    if len(pairs) < 3:
        return f"{len(pairs)} Zwei-Schritt-Blöcke ohne Eingriff mit einer Lagen-Messung in der Nähe: zu wenige für einen Vergleich."
    r = np.corrcoef(pairs["Rechnung"], pairs["gemessen"])[0, 1]
    return (f"{len(pairs)} Zwei-Schritt-Blöcke ohne Eingriff mit einer Lagen-Messung in der Nähe: Rechnung im Mittel "
            f"{100 * pairs['Rechnung'].mean():.0f} %, gemessen im Mittel {100 * pairs['gemessen'].mean():.0f} % des idealen "
            f"Kontrasts; Korrelation zwischen beiden {r:+.2f}.")


# ---- Schritt 8: das Anfangsbit von H1 --------------------------------------------------------------------------------
H1_GROUPS = {
    "11-25 und 11-26, ohne Twirling": lambda s, i: "20261125_06" <= s <= "20261126_09" and i.get("dd") and not i.get("twirl"),
    "11-26, mit Twirling": lambda s, i: s.startswith("20261126") and i.get("twirl"),
    "12-01 nachmittags, sechs Runden": lambda s, i: "20261201_1352" <= s <= "20261201_1729" and i["repetitions"] == 5000
    and not (i.get("twirl") or i.get("gate_comp") or i.get("warmup")),
    "12-01 abends, ohne Eingriff": lambda s, i: "20261201_1935" <= s <= "20261201_2120" and not (i.get("twirl") or i.get("gate_comp")),
    "12-01 abends, Phasen ausgeglichen": lambda s, i: "20261201_1935" <= s <= "20261201_2120" and i.get("gate_comp") and not i.get("twirl"),
    "12-01 abends, mit Twirling": lambda s, i: "20261201_1935" <= s <= "20261201_2120" and i.get("twirl") and not i.get("gate_comp"),
}


def h1():
    """Echo der Anfangszustände mit H1 = 1 geteilt durch das Echo derer mit H1 = 0, je Gruppe von Läufen und Tiefe."""
    cache = _ideal_cache()
    collected = {name: {} for name in H1_GROUPS}
    for stamp in stamps("otoc"):
        info, rows = per_state(stamp, cache)
        for name, rule in H1_GROUPS.items():
            if rule(stamp, info):
                for row in rows:
                    collected[name].setdefault(row["steps"], []).append((row["echo"], row["h1"]))
    table, states = {}, {}
    sem = lambda x: x.std(ddof=1) / np.sqrt(len(x))
    for name, by_steps in collected.items():
        table[name] = {}
        for steps, items in sorted(by_steps.items()):
            echo, bit = np.concatenate([e for e, _ in items]), np.concatenate([b for _, b in items])
            if steps == 0 or not 0 < bit.sum() < len(bit):
                continue
            one, zero = echo[bit == 1], echo[bit == 0]
            ratio = one.mean() / zero.mean()
            error = abs(ratio) * np.hypot(sem(one) / one.mean(), sem(zero) / zero.mean())
            table[name][f"{steps} Schritt{'e' if steps > 1 else ''}"] = f"{ratio:.2f} ± {error:.2f}"
            states[(name, steps)] = (echo, bit)
        table[name]["Zustände bei 2 Schritten"] = len(states[(name, 2)][0]) if (name, 2) in states else 0
    frame = pd.DataFrame(table).T.fillna("–")
    order = [c for c in ("1 Schritt", "2 Schritte", "3 Schritte", "4 Schritte", "5 Schritte") if c in frame.columns]
    return frame[order + ["Zustände bei 2 Schritten"]], states
