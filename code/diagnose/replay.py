"""Für diagnose.ipynb: stellt die Diagnose-Schaltkreise auf dem Simulator nach.

Die Schaltkreise kommen aus dem privaten Skript `run_9q.py`, also genau die, die am Prozessor liefen. Dieses Modul
rechnet sie ohne Fehler durch und mit eingesetzten Fehlern: Z-Phasen und Phasenwinkel am C–H1-Gatter, gemessene Matrix
eines Tauschgatters, gemessene Phasen aller Gatter im ganzen OTOC-Schaltkreis. Nichts hier schickt etwas an einen
Prozessor; gerechnet wird mit dem Zustandsvektor, ohne Schussrauschen. Ohne das Skript, das Modul `nmr_otoc` und die
Rohdaten der Läufe lässt sich das Modul nicht laden: Das Notebook zeigt dann nur seine gespeicherten Ausgaben.

Namen: Q0 trägt das 13C (Messqubit), Q1 das H1, Q2 bis Q8 die übrigen Protonen der Kette. Winkel in Einheiten von π.
"""
import json
import sys
from pathlib import Path

import cirq
import numpy as np

ROOT = next((p for p in Path(__file__).resolve().parents if (p / "hardware" / "run_9q.py").exists()), None)
if ROOT is None:
    raise ImportError("replay.py braucht das private Skript run_9q.py, das Modul nmr_otoc und die Rohdaten der Läufe. "
                      "Ohne sie zeigt das Notebook nur seine gespeicherten Ausgaben.")
for ordner in (ROOT, ROOT / "hardware"):
    if str(ordner) not in sys.path:
        sys.path.insert(0, str(ordner))
import run_9q as lab                      # noqa: E402  (baut die Schaltkreise der Läufe; hier nur Simulator)
import sim_measured_phases as smp         # noqa: E402  (OTOC-Schaltkreise mit eingesetzten gemessenen Phasen)

CACHE = Path(__file__).resolve().parent / "cache" / "measured_phases.json"
CPHASE = 0.3243                           # bedingter Phasenwinkel des C–H1-Gatters, Einheiten von π
SWAP_PAIR = (lab.CHAIN[3], lab.CHAIN[4])  # das Paar des Swap-Tests
NAMES = {q: cirq.NamedQubit(f"Q{k}" + {0: " (13C)", 1: " (H1)"}.get(k, "")) for k, q in enumerate(lab.CHAIN)}


def _reset():
    """Schalter des Skripts in den Grundzustand (einige Funktionen verstellen sie)."""
    lab.GATE_COMP.clear()
    lab.GATE_COMP_MISSES[0] = 0
    lab.SPLIT[0], lab.TWIRL[0], lab.STRATIFY[0] = False, False, False
    lab.Z_COMP[:] = [0.0, 0.0]


def tests():
    """Die Schaltkreise des Befehls `diagnose`, wie sie am Prozessor liefen: {Name: Schaltkreis}."""
    _reset()
    return dict(lab.diagnose_circuits())


def named(circuit):
    """Derselbe Schaltkreis mit Namen statt Gitterplätzen, zum Zeigen."""
    return circuit.transform_qubits(lambda q: NAMES.get(q, q))


def sketch(test):
    """Der Schaltkreis eines Tests in lesbarer Form (H, X, CPHASE als Potenz von CZ) statt in der gesendeten."""
    carbon, h1 = cirq.NamedQubit("Q0 (13C)"), cirq.NamedQubit("Q1 (H1)")
    forward, inverse = cirq.CZ(carbon, h1) ** -CPHASE, cirq.CZ(carbon, h1) ** CPHASE
    if test == "cphase":
        return cirq.Circuit(cirq.H(carbon), cirq.X(h1), forward, inverse, cirq.H(carbon), cirq.measure(carbon, key="m"))
    if test == "condphase":
        return cirq.Circuit(cirq.H(carbon), cirq.X(h1), forward, cirq.S(carbon) ** -1, cirq.H(carbon),
                            cirq.measure(carbon, key="m"))
    raise ValueError(test)


# ---- ein Gerät mit festen Fehlern ------------------------------------------------------------------------------------
def played(circuit, cphase_z=(0.0, 0.0), cphase_phi=CPHASE, swap_matrix=None, swap=None):
    """Was ein Gerät mit festen Fehlern statt des Schaltkreises spielt.

    cphase_z: Z-Phase, die jedes C–H1-Gatter auf dem 13C und auf H1 hinterlässt; cphase_phi: sein wirklicher
    bedingter Phasenwinkel; swap_matrix: die 4x4-Matrix, die das Tauschgatter des Swap-Tests wirklich spielt
    (Reihenfolge der Zustände 00, 01, 10, 11 mit Q3 zuerst); swap: einzelne Fehler jedes Tauschgatters,
    {"theta": Fehler des Tauschwinkels, "common": gemeinsame Phase der beiden wechselnden Amplituden, "phi": Fehler
    des bedingten Phasenwinkels}.
    """
    swap = swap or {}
    carbon, h1 = lab.CHAIN[0], lab.CHAIN[1]
    moments = []
    for moment in circuit:
        gates, phases = [], []
        for op in moment:
            angles = lab.fsim_angles(op)
            if angles is not None and abs(angles[0]) < 1e-9:                      # das C–H1-Gatter
                gates.append((cirq.CZ ** -cphase_phi).on(*op.qubits))
                phases += [cirq.Z(carbon) ** cphase_z[0], cirq.Z(h1) ** cphase_z[1]]
            elif angles is not None and swap_matrix is not None:
                gates.append(cirq.MatrixGate(swap_matrix).on(*SWAP_PAIR))
            elif angles is not None and swap:
                gates.append(cirq.PhasedFSimGate(theta=angles[0] + swap.get("theta", 0.0) * np.pi, zeta=0.0, chi=0.0,
                                                 gamma=-swap.get("common", 0.0) * np.pi,
                                                 phi=angles[1] + swap.get("phi", 0.0) * np.pi).on(*op.qubits))
            else:
                gates.append(op)
        moments.append(cirq.Moment(gates))
        if phases:
            moments.append(cirq.Moment(phases))
    return cirq.Circuit(moments)


def run_tests(prefixes=("cphase", "condphase", "h1phase", "swap", "ramsey", "idle"), **errors):
    """<X> jedes Diagnose-Schaltkreises ohne Schussrauschen; mit `errors` auf dem Gerät mit festen Fehlern."""
    return {name: lab.exact_expectation(played(circuit, **errors) if errors else circuit)
            for name, circuit in tests().items() if name.startswith(prefixes)}


def angles(values):
    """Aus den X- und Y-Messungen: Z-Phase des 13C, Z-Phase von H1 und bedingte Phase je Richtung (Einheiten von π)."""
    def angle(key):
        return np.arctan2(values[key + ", Y"], values[key + ", X"]) / np.pi

    wrap = lambda x: (x + 1) % 2 - 1
    out = {"z_13c": angle("condphase forward, n = 1, H1 = 0"), "z_h1": angle("h1phase forward, n = 1, 13C = 0")}
    for richtung in ("forward", "inverse"):
        out[f"cond_{richtung}"] = wrap(angle(f"condphase {richtung}, n = 1, H1 = 1")
                                       - angle(f"condphase {richtung}, n = 1, H1 = 0"))
        out[f"z_{richtung}"] = angle(f"condphase {richtung}, n = 1, H1 = 0")
    return out


# ---- Tomografie eines Gatters ----------------------------------------------------------------------------------------
def unitary_from(elements):
    """Die unitäre 4x4-Matrix, die den gemessenen Elementen am nächsten liegt (Zustände 00, 01, 10, 11)."""
    m = np.zeros((4, 4), dtype=complex)
    m[0, 0] = 1
    m[2, 2], m[1, 2] = elements["u_aa"], elements["u_ba"]        # Spalte |10>
    m[2, 1], m[1, 1] = elements["u_ab"], elements["u_bb"]        # Spalte |01>
    m[3, 3] = elements["p"]
    v, _, w = np.linalg.svd(m)
    return v @ w


def tomography(theta, phi, z=(0.0, 0.0)):
    """Die acht Schaltkreise der Tomografie für fSim(theta, phi) mit Z-Phasen danach, ohne Schussrauschen ausgewertet."""
    q0, q1 = SWAP_PAIR
    gate = cirq.Circuit(cirq.FSimGate(theta * np.pi, phi * np.pi).on(q0, q1), cirq.Z(q0) ** z[0], cirq.Z(q1) ** z[1])
    block = cirq.MatrixGate(gate.unitary(qubit_order=[q0, q1])).on(q0, q1)
    expectations = {}
    for key, circuit in lab.tomo_circuits(q0, q1, block):
        body = cirq.Circuit(m for m in circuit if not any(cirq.is_measurement(op) for op in m))
        p = np.abs(cirq.Simulator().simulate(body, qubit_order=[q0, q1]).final_state_vector.reshape(2, 2)) ** 2
        expectations[key] = (p[0].sum() - p[1].sum(), p[:, 0].sum() - p[:, 1].sum())
    return lab.tomo_analysis(expectations), len(expectations)


# ---- die gemessenen Phasen im ganzen Schaltkreis ---------------------------------------------------------------------
def common_phases(data):
    """Gemeinsame Phase jedes Tauschgatters einer Lagen-Messung: Mittel der Abweichungen der beiden wechselnden
    Amplituden vom idealen Wert, in Einheiten von π."""
    wrap = lambda x: (x + np.pi) % (2 * np.pi) - np.pi
    out = []
    for row in data["results"]:
        if "gate" in row and row["gate"][1] > 1e-6 and min(np.hypot(*row["u_ab"]), np.hypot(*row["u_ba"])) > 0.15:
            a = wrap(np.angle(complex(*row["u_ab"])) + np.pi / 2)
            b = wrap(np.angle(complex(*row["u_ba"])) + np.pi / 2)
            out.append((a + b) / 2 / np.pi)
    return np.array(out)


def _ratios():
    out = smp.ratios()                    # stellt lab.SPLIT auf True; danach zurücksetzen
    lab.SPLIT[0] = False
    return [[float(e), float(o)] for e, o in out]


def measured_phase_contrast(stamps, progress=False):
    """Echo und OTOC unserer Schaltkreise (2 und 3 Schritte, 6 Anfangszustände) ohne jeden anderen Fehler, aber mit
    den Phasen, die die Lagen-Messung `stamp` an jedem Gatter gefunden hat. Etwa eine Minute je Datei; die Ergebnisse
    liegen danach in cache/measured_phases.json. Rückgabe: {stamp: {"echo", "otoc", "share", "rms", "max"}}."""
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    wanted = ["ideal"] + [s for s in stamps]
    for stamp in wanted:
        if stamp in cache:
            continue
        _reset()
        entry = {}
        if stamp != "ideal":
            path = lab.DATA_DIR / f"tomo_layers_9q_hardware_{stamp}.json"
            phases = common_phases(json.loads(path.read_text()))
            entry = {"rms": float(np.sqrt(np.mean(phases ** 2))), "max": float(np.abs(phases).max())}
            lab.load_gate_comp(path)
            for key, (before, after) in list(lab.GATE_COMP.items()):     # das Gatter wie gemessen: Ausgleich umkehren
                lab.GATE_COMP[key] = ([-x for x in before], [-x for x in after])
        entry["values"] = _ratios()
        entry["missing"] = int(lab.GATE_COMP_MISSES[0])
        _reset()
        cache[stamp] = entry
        CACHE.parent.mkdir(exist_ok=True)
        CACHE.write_text(json.dumps(cache, indent=1))
        if progress:
            print(stamp, entry, flush=True)
    ideal = cache["ideal"]["values"]
    out = {}
    for stamp in stamps:
        entry = cache[stamp]
        share = [(1 - o / e) / (1 - io / ie) for (e, o), (ie, io) in zip(entry["values"], ideal)]
        out[stamp] = {"rms": entry["rms"], "max": entry["max"], "echo": [e for e, _ in entry["values"]],
                      "ratio": [o / e for e, o in entry["values"]], "share": share}
    return out, {"steps": list(smp.STEPS), "ratio": [o / e for e, o in ideal]}
