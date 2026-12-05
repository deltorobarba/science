"""Notebook circuits: Prozessorzeit und Kosten eines Laufs schätzen, das IBM-Konto finden, Ergebnisse ablegen.

Die Schätzung folgt der IBM-Anleitung „Estimate job run time“: etwa 2 s Grundaufwand je Job, dazu je Schuss die Dauer
des Schaltkreises und die Pause bis zum nächsten Schuss (rep_delay, meist 250 µs). Abgerechnet wird die Zeit, in der
der Prozessor für den Job gesperrt ist; die Schätzung kann davon abweichen. Ergebnisse eines Laufs auf dem Prozessor
liegen als JSON in data/circuits/ neben dem Notebook.
"""
import json
import os
import sys
import time
from pathlib import Path

OVERHEAD = 2.0                                    # Sekunden Grundaufwand je Job (IBM: „approximately 2s per sub-job“)


def seconds(circuits, shots, backend):
    """Geschätzte Prozessorzeit in Sekunden für einen Job mit diesen übersetzten Schaltkreisen."""
    pause = getattr(backend, "default_rep_delay", None) or 250e-6
    return OVERHEAD + sum(shots * (c.estimate_duration(backend.target) + pause) for c in circuits)


def account():
    """Argumente für QiskitRuntimeService: in Colab das Secret `ibm-quantum`, sonst die Umgebungsvariable
    QISKIT_IBM_TOKEN. Ohne beides ein leeres Wörterbuch; Qiskit nimmt dann das mit save_account() gespeicherte Konto."""
    token = os.environ.get("QISKIT_IBM_TOKEN")
    if "google.colab" in sys.modules:
        try:
            from google.colab import userdata
            token = userdata.get("ibm-quantum")
        except Exception:
            pass
    return {"channel": "ibm_quantum_platform", "token": token} if token else {}


def save(datei, counts, job, shots):
    """Legt die Zählungen eines Laufs ab, mit Job-Nummer, Datum und der abgerechneten Prozessorzeit (wenn der Job sie
    meldet). Ein abgelegter Lauf wird beim nächsten Durchlauf des Notebooks gelesen und nicht noch einmal geschickt."""
    try:
        abgerechnet = job.metrics()["usage"]["quantum_seconds"]
    except Exception:
        abgerechnet = None
    datei = Path(datei)
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(json.dumps({"job": job.job_id(), "datum": time.strftime("%Y-%m-%d %H:%M"), "shots": shots,
                                 "sekunden": abgerechnet, "counts": counts}))
    print(f"Job {job.job_id()} abgelegt in {datei.name}"
          + (f", abgerechnet {abgerechnet} s" if abgerechnet is not None else ""))


def load(datei):
    """Liest einen abgelegten Lauf: (Liste der Zählungen, Beschreibung)."""
    ablage = json.loads(Path(datei).read_text())
    return ablage["counts"], f"Job {ablage['job']} vom {ablage['datum']}, {ablage['shots']} Schüsse"
