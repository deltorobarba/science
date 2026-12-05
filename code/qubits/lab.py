"""Notebook qubits: Zugang zu einem IBM-Prozessor und Ausführen von Schaltkreisen, simuliert oder auf der Hardware.

connect() liefert ein Backend: mit IBM-Konto den echten Prozessor samt Kalibrierdaten von heute, ohne Konto einen
Schnappschuss, den qiskit-ibm-runtime mitliefert. Lab führt Schaltkreise aus: in der Simulation mit dem Rauschmodell,
das Qiskit Aer aus den Kalibrierdaten baut, oder (hardware=True) auf dem Prozessor. Ergebnisse der Hardware liegen als
JSON im Ordner data/qubits/, damit ein zweiter Lauf des Notebooks keine Rechenzeit verbraucht.
"""
import json
import logging
import os
import sys
import time
import warnings
from pathlib import Path

import numpy as np

for _name in ("qiskit_ibm_runtime", "qiskit_runtime_service"):       # Hinweise zur Wahl der Instanz nicht ausgeben
    logging.getLogger(_name).setLevel(logging.ERROR)


def _snapshot(name="fake_aachen"):
    import qiskit_ibm_runtime.fake_provider as fake
    return getattr(fake, "Fake" + name.split("_", 1)[1].capitalize())()


def connect(name=None):
    """Gibt (backend, quelle) zurück; quelle ist "Konto" oder "Schnappschuss".

    name: Name eines Prozessors (z. B. "ibm_aachen"), None für den am wenigsten ausgelasteten, oder "fake_<name>"
    für einen mitgelieferten Schnappschuss (z. B. "fake_torino"). Das Konto kommt in Colab aus dem Secret
    `ibm-quantum`, sonst aus der Umgebungsvariable QISKIT_IBM_TOKEN oder aus einem mit
    QiskitRuntimeService.save_account() gespeicherten Konto.
    """
    if name and name.startswith("fake_"):
        return _snapshot(name), "Schnappschuss"
    token = os.environ.get("QISKIT_IBM_TOKEN")
    if "google.colab" in sys.modules:
        try:
            from google.colab import userdata
            token = userdata.get("ibm-quantum")
        except Exception:
            pass
    try:
        from qiskit_ibm_runtime import QiskitRuntimeService
        service = QiskitRuntimeService(channel="ibm_quantum_platform", token=token) if token else QiskitRuntimeService()
        backend = service.backend(name) if name else service.least_busy(operational=True, simulator=False)
        backend.properties()                                          # prüft, dass die Kalibrierdaten ankommen
        return backend, "Konto"
    except Exception as fehler:
        print(f"Kein IBM-Konto erreichbar ({type(fehler).__name__}); es wird der Schnappschuss fake_aachen genommen.")
        return _snapshot(), "Schnappschuss"


class Lab:
    """Führt Schaltkreise auf ausgewählten Qubits eines Backends aus."""

    def __init__(self, backend, hardware=False, data="data/qubits", seed=7, budget=20.0):
        from qiskit_aer import AerSimulator
        from qiskit_aer.noise import NoiseModel, ReadoutError
        self.backend = backend
        self.hardware = bool(hardware) and not backend.name.startswith("fake_")
        rauschen = NoiseModel.from_backend(backend)
        props = backend.properties()
        for q in range(backend.num_qubits):      # Aer nimmt je Qubit einen einzigen Auslesefehler; hier beide Richtungen
            wert = {p.name: p.value for p in props.qubits[q]}
            p01, p10 = wert.get("prob_meas1_prep0"), wert.get("prob_meas0_prep1")
            if p01 is not None and p10 is not None:
                rauschen.add_readout_error(ReadoutError([[1 - p01, p01], [p10, 1 - p10]]), [q], warnings=False)
        self.simulator = AerSimulator.from_backend(backend, noise_model=rauschen)
        self.data = Path(data)
        self.seed, self.runs = seed, 0
        self.budget = budget                                          # Obergrenze der Prozessorzeit auf der Hardware
        self.seconds = 0.0                                            # Summe der geschätzten Prozessorzeit

    def native(self, circuit, qubits):
        """Übersetzt in die Gatter des Prozessors und legt den Schaltkreis auf die Qubits `qubits`.
        Ohne Optimierung: Folgen von Gattern, die sich aufheben, bleiben stehen (das ist hier die Messung)."""
        from qiskit import transpile
        with warnings.catch_warnings():                               # Wartezeiten werden auf das Zeitraster gerundet
            warnings.filterwarnings("ignore", message="Duration is rounded")
            return transpile(circuit, backend=self.backend, initial_layout=list(qubits), optimization_level=0)

    def estimate(self, circuits, shots):
        """Geschätzte Prozessorzeit in Sekunden: Schüsse x (Dauer des Schaltkreises + Pause bis zum nächsten Schuss)."""
        pause = getattr(self.backend, "default_rep_delay", None) or 250e-6
        return sum(shots * (c.estimate_duration(self.backend.target) + pause) for c in circuits)

    def run(self, circuits, qubits, shots=1000, tag="lauf"):
        """Führt die Schaltkreise aus. qubits: die physikalischen Qubits, auf denen alle Schaltkreise laufen, oder eine
        Liste solcher Listen (je Schaltkreis eine). Rückgabe je Schaltkreis: {"counts": Zählungen, "p1": Anteil der 1
        je gemessenem Bit}."""
        lagen = qubits if isinstance(qubits[0], (list, tuple)) else [qubits] * len(circuits)
        isa = [self.native(c, lage) for c, lage in zip(circuits, lagen)]
        sekunden = self.estimate(isa, shots)
        self.runs += 1
        datei = self.data / f"{self.backend.name}_{tag}.json"
        if not self.hardware:
            lauf = self.simulator.run(isa, shots=shots, seed_simulator=self.seed + self.runs)
            counts = lauf.result().get_counts()
            counts = [counts] if isinstance(counts, dict) else counts
            quelle = "Simulation mit dem Rauschmodell aus den Kalibrierdaten"
        elif datei.exists():
            ablage = json.loads(datei.read_text())
            counts, quelle = ablage["counts"], f"Hardware, gespeicherter Job vom {ablage['datum']}"
        else:
            if self.seconds + sekunden > self.budget:
                raise RuntimeError(f"Dieser Lauf braucht etwa {sekunden:.1f} s Prozessorzeit, mit den bisherigen "
                                   f"{self.seconds:.1f} s wären es mehr als die Obergrenze von {self.budget:.0f} s "
                                   "(Lab(..., budget=...)). Es wurde nichts abgeschickt.")
            from qiskit_ibm_runtime import SamplerV2
            job = SamplerV2(mode=self.backend).run(isa, shots=shots)
            ergebnis = job.result()
            counts = [ergebnis[i].data.c.get_counts() for i in range(len(isa))]
            self.data.mkdir(parents=True, exist_ok=True)
            datei.write_text(json.dumps({"job": job.job_id(), "datum": time.strftime("%Y-%m-%d %H:%M"), "shots": shots,
                                         "qubits": [[int(q) for q in lage] for lage in lagen], "counts": counts}))
            quelle = f"Hardware, Job {job.job_id()}"
        self.seconds += sekunden
        print(f"{len(isa)} Schaltkreise x {shots} Schüsse auf {self.backend.name}: {quelle} "
              f"(Prozessorzeit etwa {sekunden:.1f} s)")
        return [{"counts": c, "p1": p_one(c)} for c in counts]


def p_one(counts):
    """Anteil der 1 je Bit; Bit 0 steht in Qiskit rechts in der Bitfolge."""
    n = len(next(iter(counts)))
    summe, total = np.zeros(n), sum(counts.values())
    for bits, anzahl in counts.items():
        summe += anzahl * np.array([int(b) for b in bits[::-1]])
    return summe / total
