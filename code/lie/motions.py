"""Notebook lie: starre Bewegungen im Raum als Lie-Gruppe SE(3), so wie die Robotik sie benutzt.

Eine starre Bewegung (Drehung R und Verschiebung p) ist eine 4×4-Matrix T = [[R, p], [0, 1]]. Ihr Erzeuger heißt
Twist: ein Paar aus Drehgeschwindigkeit ω und Geschwindigkeit v, als 4×4-Matrix [[ω̂, v], [0, 0]]. Dieses Modul
bildet exp und log, liest aus einer Bewegung ihre Schraube ab (Achse, Winkel, Steigung), vergleicht das Mitteln auf
der Gruppe mit dem Mitteln der Matrixeinträge und rechnet einen Arm mit drei Gelenken als Produkt von
Exponentialen. Schritt 4. Keine Daten von außen.
"""
import numpy as np
import pandas as pd
from scipy.linalg import det, expm, logm

import rotations
from brackets import de


def twist_matrix(omega, v):
    """Twist (ω, v) als 4×4-Matrix der Lie-Algebra se(3)."""
    m = np.zeros((4, 4))
    m[:3, :3], m[:3, 3] = rotations.hat(np.asarray(omega, dtype=float)), v
    return m


def pose(r, p):
    """Drehung und Verschiebung als 4×4-Matrix."""
    t = np.eye(4)
    t[:3, :3], t[:3, 3] = r, p
    return t


def screw_twist(achse, punkt, steigung):
    """Twist einer Schraube: Drehung um die Achse durch den Punkt, dazu Vorschub (Steigung je Radiant) entlang der
    Achse. Gibt (ω, v) mit |ω| = 1."""
    w = np.asarray(achse, dtype=float) / np.linalg.norm(achse)
    return w, -np.cross(w, np.asarray(punkt, dtype=float)) + steigung * w


def exp_twist(omega, v, theta):
    """exp(θ · Twist) in geschlossener Form für |ω| = 1: Die Drehung kommt aus der Rodrigues-Formel, die
    Verschiebung ist p = (θ·1 + (1 − cos θ) K + (θ − sin θ) K²) v."""
    k = rotations.hat(np.asarray(omega, dtype=float))
    r = np.eye(3) + np.sin(theta) * k + (1 - np.cos(theta)) * k @ k
    g = theta * np.eye(3) + (1 - np.cos(theta)) * k + (theta - np.sin(theta)) * k @ k
    return pose(r, g @ np.asarray(v, dtype=float))


def log_pose(t):
    """Der Twist (als 4×4-Matrix, schon mit dem Winkel multipliziert), der in einer Zeiteinheit nach T führt."""
    return logm(t).real


def screw(t):
    """Liest aus einer starren Bewegung ihre Schraube ab: Achsrichtung, Winkel in Grad, Vorschub entlang der Achse
    und einen Punkt auf der Achse (Satz von Chasles: Jede starre Bewegung ist eine Schraubung)."""
    m = log_pose(t)
    w, v = rotations.vee(m[:3, :3]), m[:3, 3]
    theta = np.linalg.norm(w)
    n = w / theta
    return {"Achse": n, "Winkel": float(np.degrees(theta)), "Vorschub": float(n @ v), "Punkt": np.cross(n, v) / theta}


def screw_facts(achse, punkt, steigung, grad):
    """Hin und zurück: Schraube → Twist → exp → log → Schraube."""
    w, v = screw_twist(achse, punkt, steigung)
    theta = np.radians(grad)
    t = exp_twist(w, v, theta)
    s = screw(t)
    lot = np.asarray(punkt, dtype=float) - s["Punkt"]                      # Abstand des gegebenen Punkts von der gefundenen Achse
    lot = lot - (lot @ s["Achse"]) * s["Achse"]
    return pd.Series({
        "geschlossene Form gegen expm (scipy)": de(np.abs(t - expm(theta * twist_matrix(w, v))).max(), ".1e"),
        "Achse aus dem Logarithmus": "(" + ", ".join(de(a + 0.0, ".2f") for a in np.round(s["Achse"], 2)) + ")",
        "Winkel": de(s["Winkel"], ".1f") + "°",
        "Vorschub entlang der Achse": de(s["Vorschub"], ".3f") + f" (gegeben: {de(steigung * theta, '.3f')})",
        "Abstand des gegebenen Punkts von der Achse": de(np.linalg.norm(lot), ".1e"),
    }, name="Schraubung")


# ----- Mitteln zweier Lagen -----
def interpolate(t0, t1, anteil):
    """Auf der Gruppe: T0 · exp(s · log(T0⁻¹ T1)). Jede Zwischenlage ist eine starre Bewegung."""
    return t0 @ expm(anteil * log_pose(np.linalg.inv(t0) @ t1))


def linear(t0, t1, anteil):
    """Einträge der Matrizen einzeln mitteln."""
    return (1 - anteil) * t0 + anteil * t1


def interpolation_frame(t0, t1, anteile):
    """Zwischenlagen auf beiden Wegen: Determinante des Drehteils (1 = Form bleibt erhalten) und Länge eines Stabs
    der Länge 1, der senkrecht zur Drehachse liegt."""
    achse = screw(np.linalg.inv(t0) @ t1)["Achse"]
    quer = np.cross(achse, [1.0, 0, 0] if abs(achse[0]) < 0.9 else [0, 1.0, 0])
    quer = t0[:3, :3] @ (quer / np.linalg.norm(quer))
    zeilen = {}
    for s in anteile:
        a, b = linear(t0, t1, s)[:3, :3], interpolate(t0, t1, s)[:3, :3]
        zeilen[de(s, ".2f")] = {"Einträge gemittelt: Determinante": de(det(a), ".3f"),
                                "Einträge gemittelt: Stablänge": de(np.linalg.norm(a @ t0[:3, :3].T @ quer), ".3f"),
                                "auf der Gruppe: Determinante": de(det(b), ".3f"),
                                "auf der Gruppe: Stablänge": de(np.linalg.norm(b @ t0[:3, :3].T @ quer), ".3f")}
    return pd.DataFrame(zeilen).T.rename_axis("Anteil s")


# ----- Ein Arm als Produkt von Exponentialen -----
def adjoint(t):
    """Wie eine starre Bewegung einen Twist (ω, v) umrechnet: 6×6-Matrix [[R, 0], [p̂R, R]]."""
    r, p = t[:3, :3], t[:3, 3]
    a = np.zeros((6, 6))
    a[:3, :3], a[3:, 3:], a[3:, :3] = r, r, rotations.hat(p) @ r
    return a


class Arm:
    """Arm aus Drehgelenken. Jedes Gelenk ist eine Schraube ohne Vorschub (Achse und ein Punkt darauf, in der
    Ausgangslage); die Lage der Spitze ist T(θ) = exp(θ₁S₁) · exp(θ₂S₂) · … · M."""

    def __init__(self, achsen, punkte, spitze, name):
        self.name = name
        self.punkte = [np.asarray(p, dtype=float) for p in punkte]
        self.twists = [screw_twist(a, p, 0.0) for a, p in zip(achsen, punkte)]
        self.home = pose(np.eye(3), spitze)

    def partial(self, winkel):
        """Die Teilprodukte exp(θ₁S₁) · … · exp(θᵢSᵢ) für i = 0 … n (das nullte ist die Identität)."""
        teile = [np.eye(4)]
        for (w, v), theta in zip(self.twists, winkel):
            teile.append(teile[-1] @ exp_twist(w, v, theta))
        return teile

    def fk(self, winkel):
        """Lage der Spitze (Forward Kinematics)."""
        return self.partial(winkel)[-1] @ self.home

    def joints(self, winkel):
        """Orte der Gelenke und der Spitze in der aktuellen Stellung, zum Zeichnen."""
        teile = self.partial(winkel)
        orte = [(teile[i] @ np.append(p, 1))[:3] for i, p in enumerate(self.punkte)]
        return np.array([np.zeros(3)] + orte + [self.fk(winkel)[:3, 3]])

    def jacobian(self, winkel):
        """Space Jacobian: Spalte i ist der Twist von Gelenk i, mit den Gelenken davor mitbewegt (Adjungierte)."""
        teile = self.partial(winkel)
        return np.array([adjoint(teile[i]) @ np.concatenate(self.twists[i]) for i in range(len(self.twists))]).T

    def jacobian_numeric(self, winkel, h=1e-6):
        """Dieselbe Matrix aus Differenzen: Der Twist zu einer kleinen Änderung von θᵢ steht in (dT/dθᵢ) · T⁻¹."""
        t, spalten = self.fk(winkel), []
        for i in range(len(winkel)):
            d = np.array(winkel, dtype=float)
            d[i] += h
            m = (self.fk(d) - t) / h @ np.linalg.inv(t)
            spalten.append(np.concatenate([rotations.vee(m[:3, :3]), m[:3, 3]]))
        return np.array(spalten).T

    def tip_jacobian(self, winkel):
        """3×n-Matrix: Geschwindigkeit der Spitze je Gelenkgeschwindigkeit (v_Spitze = v + ω × p)."""
        j, p = self.jacobian(winkel), self.fk(winkel)[:3, 3]
        return j[3:] - rotations.hat(p) @ j[:3]


def elbow(sockel=0.4, oberarm=0.5, unterarm=0.4):
    """Arm mit drei Gelenken: Drehung um die Hochachse z, dann Schulter und Ellbogen um zwei parallele Achsen y."""
    achsen = [(0, 0, 1), (0, 1, 0), (0, 1, 0)]
    punkte = [(0, 0, 0), (0, 0, sockel), (oberarm, 0, sockel)]
    arm = Arm(achsen, punkte, (oberarm + unterarm, 0, sockel), "Arm mit drei Gelenken")
    arm.laengen = (sockel, oberarm, unterarm)
    return arm


def elbow_trig(arm, winkel):
    """Ort der Spitze desselben Arms aus der Schulgeometrie (Sinus und Kosinus der Gelenkwinkel)."""
    l0, l1, l2 = arm.laengen
    t1, t2, t3 = winkel
    weite = l1 * np.cos(t2) + l2 * np.cos(t2 + t3)                       # Abstand von der Hochachse
    hoehe = l0 - l1 * np.sin(t2) - l2 * np.sin(t2 + t3)                  # positive Drehung um y senkt die Spitze
    return np.array([weite * np.cos(t1), weite * np.sin(t1), hoehe])


def arm_facts(arm, grad):
    """Der Arm in einer Stellung: Ort der Spitze auf zwei Wegen, Jacobi-Matrix gegen Differenzen, und was beim
    Strecken des Ellbogens passiert (eine Richtung geht verloren)."""
    winkel = np.radians(grad)
    ort = arm.fk(winkel)[:3, 3]
    gestreckt = np.array([winkel[0], winkel[1], 0.0])
    werte = np.linalg.svd(arm.tip_jacobian(winkel), compute_uv=False)
    werte_gestreckt = np.linalg.svd(arm.tip_jacobian(gestreckt), compute_uv=False)
    return pd.Series({
        "Ort der Spitze (Produkt von Exponentialen)": "(" + ", ".join(de(x + 0.0, ".3f") for x in np.round(ort, 3)) + ") m",
        "Abweichung von der Schulgeometrie": de(np.abs(ort - elbow_trig(arm, winkel)).max(), ".1e"),
        "Jacobi-Matrix gegen Differenzen, größter Eintrag": de(np.abs(arm.jacobian(winkel) - arm.jacobian_numeric(winkel)).max(), ".1e"),
        "Singulärwerte in dieser Stellung": ", ".join(de(s, ".3f") for s in werte),
        "Singulärwerte bei gestrecktem Ellbogen": ", ".join(de(s, ".3f") for s in werte_gestreckt),
    }, name=arm.name + ", Gelenke " + ", ".join(de(g, "g") + "°" for g in grad))
