"""Notebook algebra: Symmetrie von Molekülen (Punktgruppe) und Kristallen (Raumgruppe).

Die Geometrien der Moleküle entstehen aus Bindungslängen und Winkeln der Lehrbücher. PySCF erkennt die Punktgruppe
und rechnet Hartree-Fock; dieses Modul sucht dazu alle Symmetrieoperationen als 3×3-Matrizen, baut daraus die Gruppe
als Tafel (Modul groups), ordnet jedes Energieniveau einer irreduziblen Darstellung zu (Modul characters), sucht bei
ebenen Molekülen die π-Orbitale und zählt beim Kristall von Benzol die Operationen der Raumgruppe, die PySCF findet.
Schritt 8 des Notebooks. Die Atomlagen im Kristall sind Messwerte aus der Literatur (Quelle bei den Konstanten).
"""
import itertools

import numpy as np
import pandas as pd

import characters
import groups

TIEF = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
HARTREE_EV = 27.211386
HARTREE_CM = 219474.63            # 1 Hartree in Wellenzahlen (cm⁻¹)
BOHR = 0.529177211                # 1 Bohr in Ångström
AMU = 1822.888486                 # atomare Masseneinheit in Elektronenmassen


# ----- Geometrien (Ångström) -----
def geometry(name):
    """Atome und Koordinaten eines Moleküls, gebaut aus Bindungslängen (Å) und Winkeln. Format wie PySCF es liest."""
    def ring(symbol, radius, zahl, start=0.0, z=0.0):
        winkel = start + 2 * np.pi * np.arange(zahl) / zahl
        return [(symbol, (radius * np.cos(w), radius * np.sin(w), z)) for w in winkel]
    if name == "H2O":                                   # O-H 0,958, Winkel 104,5°
        halb = np.radians(104.5) / 2
        return [("O", (0, 0, 0)), ("H", (0.958 * np.sin(halb), 0, 0.958 * np.cos(halb))),
                ("H", (-0.958 * np.sin(halb), 0, 0.958 * np.cos(halb)))]
    if name == "NH3":                                   # N-H 1,012, Winkel H-N-H 106,7°
        d, winkel = 1.012, np.radians(106.7)
        radius = d * np.sin(winkel / 2) / np.sin(np.pi / 3)
        return [("N", (0, 0, 0))] + ring("H", radius, 3, z=-np.sqrt(d ** 2 - radius ** 2))
    if name == "CH4":                                   # C-H 1,087, Tetraeder
        a = 1.087 / np.sqrt(3)
        return [("C", (0, 0, 0)), ("H", (a, a, a)), ("H", (a, -a, -a)), ("H", (-a, a, -a)), ("H", (-a, -a, a))]
    if name == "C2H4":                                  # C=C 1,339, C-H 1,087, Winkel H-C-H 117,4°
        halb, c = np.radians(117.4) / 2, 1.339 / 2
        x, y = c + 1.087 * np.cos(halb), 1.087 * np.sin(halb)
        return [("C", (c, 0, 0)), ("C", (-c, 0, 0)), ("H", (x, y, 0)), ("H", (x, -y, 0)), ("H", (-x, y, 0)), ("H", (-x, -y, 0))]
    if name == "BF3":                                   # B-F 1,307, eben
        return [("B", (0, 0, 0))] + ring("F", 1.307, 3)
    if name == "C6H6":                                  # C-C 1,397, C-H 1,084, eben
        return ring("C", 1.397, 6) + ring("H", 1.397 + 1.084, 6)
    if name == "SF6":                                   # S-F 1,561, Oktaeder
        d = 1.561
        return [("S", (0, 0, 0))] + [("F", tuple(v * d * np.eye(3)[achse])) for achse in range(3) for v in (1, -1)]
    raise ValueError(f"Kein Molekül {name}; es gibt H2O, NH3, CH4, C2H4, BF3, C6H6, SF6")


NAMEN = {"H2O": "Wasser", "NH3": "Ammoniak", "CH4": "Methan", "C2H4": "Ethen", "BF3": "Bortrifluorid",
         "C6H6": "Benzol", "SF6": "Schwefelhexafluorid"}


# ----- Symmetrieoperationen suchen -----
def operations(symbole, koord, tol=1e-4):
    """Alle Drehungen und Spiegelungen (3×3-Matrizen), die jedes Atom auf ein gleiches Atom legen.

    Eine solche Abbildung ist festgelegt, sobald man weiß, wohin zwei Atome gehen, die nicht auf einer Geraden durch
    den Mittelpunkt liegen. Also: jedes passende Atompaar als Ziel probieren und prüfen, ob das Molekül auf sich fällt."""
    x = np.asarray(koord, dtype=float)
    x = x - x.mean(axis=0)
    laenge = np.linalg.norm(x, axis=1)
    a = int(np.argmax(laenge))
    quer = [np.linalg.norm(np.cross(x[a], v)) for v in x]
    b = int(np.argmax(quer))
    if quer[b] < tol:
        raise ValueError("Lineares Molekül: unendlich viele Drehungen um die Achse")
    rahmen = np.column_stack([x[a], x[b], np.cross(x[a], x[b])])
    gefunden = {}
    for i, j in itertools.permutations(range(len(x)), 2):
        if (symbole[i], symbole[j]) != (symbole[a], symbole[b]) or abs(laenge[i] - laenge[a]) > tol \
                or abs(laenge[j] - laenge[b]) > tol or abs(x[i] @ x[j] - x[a] @ x[b]) > tol:
            continue
        for haendig in (1, -1):
            r = np.column_stack([x[i], x[j], haendig * np.cross(x[i], x[j])]) @ np.linalg.inv(rahmen)
            bild = x @ r.T
            if all(any(symbole[k] == symbole[m] and np.linalg.norm(bild[k] - x[m]) < tol for m in range(len(x)))
                   for k in range(len(x))):
                gefunden[tuple(np.round(r, 3).flatten() + 0.0)] = r
    return sorted(gefunden.values(), key=lambda r: (_rang(r), tuple(np.round(-r, 3).flatten())))


def kind(r):
    """Art der Operation: E, Cn (Drehung um 360°/n), σ (Spiegelung), i (Inversion), Sn (Drehspiegelung)."""
    eigen = round(float(np.linalg.det(r)))
    winkel = np.degrees(np.arccos(np.clip((np.trace(r) - eigen) / 2, -1, 1)))      # Drehwinkel 0° … 180°
    if eigen == 1:
        return "E" if winkel < 1e-3 else "C" + str(rotation_order(r)).translate(TIEF)
    if winkel < 1e-3:
        return "σ"
    if abs(winkel - 180) < 1e-3:
        return "i"
    return "S" + str(rotation_order(r)).translate(TIEF) if rotation_order(r) % 2 == 0 else "S" + str(rotation_order(r) // 2).translate(TIEF)


def rotation_order(r):
    """Wie oft man die Operation anwenden muss, bis alles wieder am Platz ist."""
    k, m = 1, r
    while not np.allclose(m, np.eye(3), atol=1e-6):
        m, k = m @ r, k + 1
    return k


def _rang(r):
    """Reihenfolge wie in den Tafeln der Chemie: E, Drehungen (hohe Ordnung zuerst), i, Drehspiegelungen, Spiegelungen."""
    art = kind(r)
    return {"E": (0, 0), "C": (1, -rotation_order(r)), "i": (2, 0), "S": (3, -rotation_order(r)), "σ": (4, 0)}[art[0]]


def matrix_group(matrizen, name):
    """Gruppe aus Matrizen: Die Tafel entsteht aus allen Produkten. Die Elemente heißen nach ihrer Art (C₃.1, C₃.2, …)."""
    def schluessel(m):
        return tuple(np.round(m, 3).flatten() + 0.0)
    nummer = {schluessel(m): i for i, m in enumerate(matrizen)}
    table = [[nummer[schluessel(a @ b)] for b in matrizen] for a in matrizen]
    zaehler, namen = {}, []
    for m in matrizen:
        art = kind(m)
        zaehler[art] = zaehler.get(art, 0) + 1
        namen.append(art if art in ("E", "i") else f"{art}.{zaehler[art]}")
    return groups.Group(table, namen, name)


def point_group(mol):
    """Die Punktgruppe eines PySCF-Moleküls: die Gruppe als Tafel und die Liste ihrer Matrizen (in den Achsen, in
    die PySCF das Molekül gedreht hat)."""
    symbole = [mol.atom_symbol(i) for i in range(mol.natm)]
    ops = operations(symbole, mol.atom_coords())
    return matrix_group(ops, mol.topgroup), ops


# ----- Als abstrakte Gruppe -----
def _bekannte(ordnung):
    z = groups.cyclic
    def mal(*faktoren):
        g = faktoren[0]
        for h in faktoren[1:]:
            g = groups.direct_product(g, h)
        return g
    liste = {2: [lambda: z(2)], 4: [lambda: z(4), lambda: mal(z(2), z(2))], 6: [lambda: z(6), lambda: groups.symmetric(3)],
             8: [lambda: z(8), lambda: mal(z(4), z(2)), lambda: mal(z(2), z(2), z(2)), lambda: groups.dihedral(4),
                 groups.quaternion],
             12: [lambda: z(12), lambda: mal(z(6), z(2)), lambda: groups.alternating(4), lambda: groups.dihedral(6)],
             24: [lambda: groups.symmetric(4), lambda: mal(groups.dihedral(6), z(2)), lambda: mal(groups.alternating(4), z(2))],
             48: [lambda: mal(groups.symmetric(4), z(2))]}
    return [bau() for bau in liste.get(ordnung, [])]


def abstract_name(g):
    """Zu welcher bekannten Gruppe die Punktgruppe isomorph ist (Suche unter den Gruppen derselben Ordnung)."""
    if g.order == 1:
        return "nur e"
    for kandidat in _bekannte(g.order):
        if groups.isomorphism(g, kandidat) is not None:
            return kandidat.name
    return "nicht in der Liste"


def class_labels(g):
    """Namen der Klassen wie in der Chemie: Größe und Art, etwa 8 C₃. Gleiche Namen bekommen Striche."""
    klassen = g.conjugacy_classes()
    namen, gesehen = [], {}
    for k in klassen:
        art = g.names[k[0]].split(".")[0]
        text = art if len(k) == 1 else f"{len(k)} {art}"
        gesehen[text] = gesehen.get(text, 0) + 1
        namen.append(text + "′" * (gesehen[text] - 1))
    return klassen, namen


def character_frame(g):
    """Charaktertafel der Punktgruppe mit den Klassen als Spalten; dazu die Dimension und der Buchstabe der Chemie
    (A oder B: Dimension 1, E: 2, T: 3)."""
    klassen, tafel = characters.character_table(g)
    _, namen = class_labels(g)
    df = characters.character_frame(g, klassen, tafel)
    df.columns = namen
    df.insert(0, "Buchstabe", [{1: "A oder B", 2: "E", 3: "T"}.get(int(round(z[0].real)), "?") for z in tafel])
    return df


# ----- Orbitale: welche Darstellung, welche Entartung -----
def ao_matrices(mol, ops):
    """Wie jede Operation auf die Basisfunktionen wirkt (eine Matrix je Operation). Ein s-Orbital wandert mit seinem
    Atom, die drei p-Orbitale eines Atoms wandern mit und drehen sich wie ein Vektor."""
    x = mol.atom_coords()
    x = x - x.mean(axis=0)
    labels = mol.ao_labels(fmt=False)                       # (Atom, Element, Schale, Komponente)
    platz = {(a, schale, komp): i for i, (a, _, schale, komp) in enumerate(labels)}
    if any(schale[-1] not in "sp" for _, _, schale, _ in labels):
        raise ValueError("Nur s- und p-Funktionen (zum Beispiel die Basis sto-3g)")
    achse = {"x": 0, "y": 1, "z": 2}
    matrizen = []
    for r in ops:
        ziel = [int(np.argmin(np.linalg.norm(x - x[a] @ r.T, axis=1))) for a in range(mol.natm)]
        d = np.zeros((mol.nao, mol.nao))
        for i, (a, _, schale, komp) in enumerate(labels):
            if schale[-1] == "s":
                d[platz[(ziel[a], schale, komp)], i] = 1
            else:
                for neu, j in achse.items():
                    d[platz[(ziel[a], schale, neu)], i] = r[j, achse[komp]]
        matrizen.append(d)
    return matrizen


def levels(energien, tol=1e-6):
    """Energien zu Niveaus zusammenfassen: Liste von Index-Listen."""
    gruppen = [[0]]
    for i in range(1, len(energien)):
        if energien[i] - energien[gruppen[-1][-1]] < tol:
            gruppen[-1].append(i)
        else:
            gruppen.append([i])
    return gruppen


def _zerlege(g, charakter_je_element):
    """Wie oft jede irreduzible Darstellung in einem Charakter steckt."""
    klassen, tafel = characters.character_table(g)
    werte = np.array([charakter_je_element[k[0]] for k in klassen])
    return characters.multiplicities(g, klassen, tafel, werte), tafel


def _name(nummer):
    return "χ" + str(nummer + 1).translate(TIEF)


def _summe(vielfach):
    return " + ".join((f"{m} " if m > 1 else "") + _name(i) for i, m in enumerate(vielfach) if m) or "nichts"


def orbital_frame(mol, rechnung, g, ops):
    """Jedes Energieniveau der Hartree-Fock-Rechnung mit Entartung und der irreduziblen Darstellung, nach der sich
    seine Orbitale verwandeln. Der Charakter eines Niveaus ist die Spur der Operation in seinem Unterraum."""
    d, s, c = ao_matrices(mol, ops), rechnung.get_ovlp(), rechnung.mo_coeff
    zeilen = []
    for niveau in levels(rechnung.mo_energy):
        teil = c[:, niveau]
        vielfach, _ = _zerlege(g, [np.trace(teil.T @ s @ m @ teil) for m in d])
        e = float(np.mean(rechnung.mo_energy[niveau]))
        zeilen.append({"Energie (Hartree)": round(e, 4), "Energie (eV)": round(e * HARTREE_EV, 2), "Entartung": len(niveau),
                       "Darstellung": _summe(vielfach), "Elektronen": int(round(rechnung.mo_occ[niveau].sum()))})
    return pd.DataFrame(zeilen, index=pd.Index(range(1, len(zeilen) + 1), name="Niveau"))


def _komma(x, stellen=2):
    return f"{x:.{stellen}f}".replace(".", ",").replace("-", "−")


def fock_text(mol, rechnung, g, ops):
    """Vorhersage gegen Rechnung. Hartree-Fock liefert die Fock-Matrix; ihre Eigenwerte sind die Orbitalenergien.
    Sie vertauscht mit jeder Symmetrieoperation, also kommt nach Schritt 7 jede Energie so oft vor, wie die
    irreduzible Darstellung ihres Orbitals groß ist. Die Vorhersage folgt allein aus der Gruppe: Die Basisfunktionen
    zerfallen in irreduzible Darstellungen, je Vorkommen ein Niveau."""
    d, f = ao_matrices(mol, ops), rechnung.get_fock()
    vielfach, tafel = _zerlege(g, [np.trace(m) for m in d])
    groessen = [int(round(z[0].real)) for z in tafel]
    wort = {1: "einfach", 2: "doppelt", 3: "dreifach"}

    def zaehle(liste):
        return ", ".join(f"{liste.count(k)} {wort.get(k, f'{k}-fach')}" for k in sorted(set(liste)))
    vorhersage = [k for k, m in zip(groessen, vielfach) for _ in range(m)]
    berechnet = [len(n) for n in levels(rechnung.mo_energy)]
    treu = max(float(np.abs(m.T @ f @ m - f).max()) for m in d)
    return (f"Hartree-Fock: {mol.nelectron} Elektronen in {mol.nelectron // 2} Orbitalen, gebaut aus {mol.nao} Basisfunktionen. "
            f"Die Fock-Matrix vertauscht mit allen {len(ops)} Operationen (Abweichung "
            + ("unter 10⁻¹⁰" if treu < 1e-10 else f"{treu:.0e}") + " Hartree). Die irreduziblen Darstellungen der Gruppe haben "
            f"die Dimensionen {', '.join(map(str, sorted(set(groessen))))}. Vorhergesagte Niveaus: {zaehle(vorhersage)}; "
            f"berechnet: {zaehle(berechnet)}.")


# ----- π-Orbitale eines ebenen Moleküls -----
def plane_normal(mol, tol=1e-4):
    """Einheitsvektor senkrecht zur Molekülebene; None, wenn die Atome nicht in einer Ebene liegen."""
    x = mol.atom_coords() - mol.atom_coords().mean(axis=0)
    _, werte, vt = np.linalg.svd(x)
    if werte[-1] > tol:
        return None
    n = vt[-1]
    return n * np.sign(n[np.argmax(np.abs(n) > 1e-6)])


def _senkrecht(mol, n):
    """Je Atom die p-Funktion senkrecht zur Ebene als Kombination der Basisfunktionen: Matrix Basisfunktionen × Atome
    (Spalten von Atomen ohne p-Funktion sind null)."""
    achse = {"x": 0, "y": 1, "z": 2}
    t = np.zeros((mol.nao, mol.natm))
    for i, (a, _, schale, komp) in enumerate(mol.ao_labels(fmt=False)):
        if schale[-1] == "p":
            t[i, a] += n[achse[komp]]
    return t


def pi_orbitals(mol, rechnung):
    """Die Orbitale eines ebenen Moleküls, die bei der Spiegelung an der Molekülebene das Vorzeichen wechseln
    (π-Orbitale). None, wenn das Molekül nicht eben ist. Sonst ein Dict: Energien in eV, Besetzung, Koeffizient je
    Atom (Anteil der p-Funktion senkrecht zur Ebene) und die Niveaus als Listen von Nummern. Orbitale gleicher
    Energie stehen in fester Reihenfolge und mit festem Vorzeichen, damit jeder Lauf dasselbe Bild gibt."""
    n = plane_normal(mol)
    if n is None:
        return None
    spiegel = ao_matrices(mol, [np.eye(3) - 2 * np.outer(n, n)])[0]
    c, s = np.asarray(rechnung.mo_coeff), rechnung.get_ovlp()
    wechsel = np.einsum("ij,ij->j", c, s @ spiegel @ c)                # +1: bleibt gleich (σ), −1: wechselt (π)
    welche = [j for j in range(c.shape[1]) if wechsel[j] < -0.5]
    koeff = (_senkrecht(mol, n).T @ c[:, welche]).T
    energie = np.asarray(rechnung.mo_energy)[welche]
    niveaus = levels(energie) if welche else []
    for niveau in niveaus:
        ordnung = sorted(niveau, key=lambda j: tuple(np.round(-np.abs(koeff[j]), 3)))
        koeff[niveau] = koeff[ordnung].copy()
    for zeile in koeff:
        gross = int(np.argmax(np.abs(zeile) > np.abs(zeile).max() - 1e-6))
        if zeile[gross] < 0:
            zeile *= -1
    return {"Energie": energie * HARTREE_EV, "besetzt": np.asarray(rechnung.mo_occ)[welche] > 0, "Koeffizient": koeff,
            "Niveaus": niveaus, "Normale": n}


def ring_energies(mol, rechnung):
    """Für einen Ring gleicher Atome (Benzol): Jede Drehung um ein Atom weiter lässt die Fock-Matrix gleich, ihr Teil
    auf den p-Funktionen senkrecht zur Ebene ist deshalb zirkulant (jede Zeile ist die vorige, um einen Platz
    verschoben). Eine zirkulante Matrix wird von der Fourier-Matrix diagonalisiert: Die Energien sind die
    Fourier-Transformation einer Zeile, geteilt durch die der Überlappung. Gibt die Energien in Hartree in der
    Reihenfolge k = 0, 1, …, oder None, wenn es keinen solchen Ring gibt."""
    n = plane_normal(mol)
    if n is None:
        return None
    t = _senkrecht(mol, n)
    atome = [a for a in range(mol.natm) if np.abs(t[:, a]).max() > 0]
    if len(atome) < 3:
        return None
    x = mol.atom_coords() - mol.atom_coords().mean(axis=0)
    u = x[atome[0]] / np.linalg.norm(x[atome[0]])
    winkel = [np.arctan2(x[a] @ np.cross(n, u), x[a] @ u) % (2 * np.pi) for a in atome]
    t = t[:, [atome[i] for i in np.argsort(np.round(winkel, 6))]]
    f, s = t.T @ rechnung.get_fock() @ t, t.T @ rechnung.get_ovlp() @ t
    for m in (f, s):
        if not np.allclose(m, [np.roll(m[0], k) for k in range(len(atome))], atol=1e-8):
            return None
    return np.fft.fft(f[0]).real / np.fft.fft(s[0]).real


def pi_text(mol, rechnung):
    """Die π-Orbitale in einem Satz, für einen Ring dazu die Gegenprobe über die Fourier-Transformation."""
    pi = pi_orbitals(mol, rechnung)
    if pi is None:
        return "Das Molekül ist nicht eben: Es gibt keine Molekülebene und keine π-Orbitale; das Bild zeigt alle Niveaus."
    if not pi["Niveaus"]:
        return "Kein Orbital wechselt bei der Spiegelung an der Molekülebene das Vorzeichen."
    teile = ", ".join(f"{_komma(float(np.mean(pi['Energie'][n])))} eV ({len(n)})" for n in pi["Niveaus"])
    zahl = len(pi["Energie"])
    text = (f"{zahl} Orbital{'e wechseln' if zahl > 1 else ' wechselt'} bei der Spiegelung an der Molekülebene das Vorzeichen "
            f"(π-Orbitale), Energie und Zahl je Niveau: {teile}; besetzt: {int(pi['besetzt'].sum())}.")
    ring = ring_energies(mol, rechnung)
    if ring is not None:
        abstand = float(np.abs(np.sort(ring) - np.sort(pi["Energie"] / HARTREE_EV)).max())
        text += (" Ihr Teil der Fock-Matrix ist zirkulant: Die Fourier-Transformation einer Zeile gibt dieselben Energien "
                 f"(Abweichung {'unter 10⁻⁵' if abstand < 1e-5 else f'{abstand:.0e}'} Hartree).")
    return text


# ----- Schwingungen -----
def vibration_frame(mol, rechnung, g, ops):
    """Schwingungen des Moleküls: Frequenzen aus den zweiten Ableitungen der Hartree-Fock-Energie, zu Niveaus
    zusammengefasst, mit der irreduziblen Darstellung jeder Schwingung. Verschiebungen und Drehungen des ganzen
    Moleküls werden vorher herausprojiziert."""
    n = mol.natm
    hesse = rechnung.Hessian().kernel().transpose(0, 2, 1, 3).reshape(3 * n, 3 * n)
    masse = np.repeat(mol.atom_mass_list(isotope_avg=True) * AMU, 3)
    x = mol.atom_coords()
    x = x - (mol.atom_mass_list(isotope_avg=True)[:, None] * x).sum(axis=0) / mol.atom_mass_list(isotope_avg=True).sum()
    starr = [np.tile(e, n) for e in np.eye(3)] + [np.cross(e, x).flatten() for e in np.eye(3)]      # 3 Verschiebungen, 3 Drehungen
    q, _ = np.linalg.qr(np.array(starr).T * np.sqrt(masse)[:, None])
    projektor = np.eye(3 * n) - q @ q.T
    werte, vektoren = np.linalg.eigh(projektor @ (hesse / np.sqrt(np.outer(masse, masse))) @ projektor)
    schwingung = np.argsort(np.abs(werte))[6:]                          # die sechs Nullen sind die starren Bewegungen
    schwingung = schwingung[np.argsort(werte[schwingung])]
    frequenz = np.sign(werte[schwingung]) * np.sqrt(np.abs(werte[schwingung])) * HARTREE_CM
    x0 = mol.atom_coords() - mol.atom_coords().mean(axis=0)
    darstellung = []                                                     # Operation auf den 3n Auslenkungen
    for r in ops:
        ziel = [int(np.argmin(np.linalg.norm(x0 - x0[a] @ r.T, axis=1))) for a in range(n)]
        m = np.zeros((3 * n, 3 * n))
        for a in range(n):
            m[3 * ziel[a]:3 * ziel[a] + 3, 3 * a:3 * a + 3] = r
        darstellung.append(m)
    zeilen = []
    for niveau in levels(frequenz, tol=0.5):
        teil = vektoren[:, schwingung[niveau]]
        vielfach, _ = _zerlege(g, [np.trace(teil.T @ m @ teil) for m in darstellung])
        zeilen.append({"Frequenz (cm⁻¹)": int(round(float(np.mean(frequenz[niveau])))), "Entartung": len(niveau),
                       "Darstellung": _summe(vielfach)})
    return pd.DataFrame(zeilen, index=pd.Index(range(1, len(zeilen) + 1), name="Schwingung"))


# ----- Übersicht über mehrere Moleküle -----
def survey(namen):
    """Für jedes Molekül: die Punktgruppe, die PySCF erkennt, die Zahl der gefundenen Operationen und Klassen, ob die
    Gruppe abelsch ist, zu welcher Gruppe der früheren Schritte sie isomorph ist und wie stark sie Entartung erzwingt."""
    from pyscf import gto
    zeilen = {}
    for name in namen:
        mol = gto.M(atom=geometry(name), basis="sto-3g", symmetry=True, verbose=0)
        g, _ = point_group(mol)
        _, tafel = characters.character_table(g)
        groesste = int(round(tafel[:, 0].real.max()))
        zeilen[f"{NAMEN[name]} {name}"] = {"Punktgruppe (PySCF)": mol.topgroup, "Operationen": g.order,
                                           "Klassen": len(g.conjugacy_classes()), "abelsch": "ja" if g.is_abelian() else "nein",
                                           "als abstrakte Gruppe": abstract_name(g),
                                           "Entartung bis": f"{groesste}-fach" if groesste > 1 else "keine"}
    return pd.DataFrame(zeilen).T


# ----- Kristall: Raumgruppe -----
# Festes Benzol bei 150 K: Nayak, Sathishkumar & Guru Row, CrystEngComm 12 (2010) 3112; Crystallography Open
# Database, Eintrag 7238223. Raumgruppe Pbca, alle Winkel 90°, vier Moleküle in der Zelle.
BENZOL_KANTEN = (6.914, 7.476, 9.563)                 # a, b, c in Å
BENZOL_HALB = [("C", (0.1297, 0.5762, 0.40803)), ("H", (0.2172, 0.6275, 0.3460)), ("C", (0.1235, 0.6328, 0.54518)),
               ("H", (0.2068, 0.7225, 0.5756)), ("C", (0.0057, 0.4432, 0.36289)), ("H", (0.0095, 0.4051, 0.2704))]
BENZOL_MITTE = (0.0, 0.5, 0.5)                        # das Molekül sitzt auf diesem Inversionszentrum (Bruchteile der Kanten)
PBCA = [((1, 1, 1), (0, 0, 0)), ((-1, -1, 1), (0.5, 0, 0.5)), ((1, -1, -1), (0.5, 0.5, 0)), ((-1, 1, -1), (0, 0.5, 0.5))]
JE_MOLEKUEL = 12                                      # Atome je Molekül in der Liste von benzene_crystal


def benzene_crystal():
    """Die 48 Atome einer Zelle von festem Benzol und ihre Gittervektoren in Å. Gemessen ist ein halbes Molekül
    (BENZOL_HALB); die andere Hälfte entsteht durch die Inversion, die drei weiteren Moleküle durch die drei
    Schraubenachsen der Raumgruppe (PBCA: Vorzeichen von x, y, z und Verschiebung). Der Ursprung liegt in der Mitte
    von Molekül 1; die Atome stehen Molekül für Molekül, je zwölf."""
    kanten, mitte = np.array(BENZOL_KANTEN), np.array(BENZOL_MITTE)
    halb = np.array([x for _, x in BENZOL_HALB]) - mitte
    symbole = [s for s, _ in BENZOL_HALB] * 2
    eins = np.vstack([halb, -halb])
    atome = []
    for vorzeichen, schub in PBCA:
        zentrum = np.round((np.array(vorzeichen) * mitte + np.array(schub) - mitte) % 1.0, 9) % 1.0
        atome += [(s, tuple(float(w) for w in x * kanten)) for s, x in zip(symbole, eins * np.array(vorzeichen) + zentrum)]
    return atome, np.diag(kanten)


def space_group(zelle):
    """Die Operationen (R | t), die PySCF für die Zelle findet, als Gruppe: R und t in Gitterkoordinaten, verknüpft
    wird (R₁ | t₁)(R₂ | t₂) = (R₁R₂ | R₁t₂ + t₁), Verschiebungen um ganze Gittervektoren zählen nicht."""
    ops = zelle.lattice_symmetry.spacegroup.ops
    paare = [(np.asarray(o.rot, dtype=int), np.asarray(o.trans, dtype=float) % 1.0) for o in ops]

    def schluessel(r, t):
        return tuple(r.flatten()) + tuple(np.round(t % 1.0, 4) % 1.0)
    paare.sort(key=lambda p: (not np.array_equal(p[0], np.eye(3, dtype=int)), np.abs(p[1]).max() > 1e-8, schluessel(*p)))
    nummer = {schluessel(r, t): i for i, (r, t) in enumerate(paare)}
    table = [[nummer[schluessel(r1 @ r2, r1 @ t2 + t1)] for r2, t2 in paare] for r1, t1 in paare]
    return groups.Group(table, [f"g{i}" for i in range(len(paare))], "Raumgruppe modulo Gitter"), paare


def cartesian_operations(zelle):
    """Jede Operation der Raumgruppe in kartesischen Koordinaten (Å), x -> R x + t, mit ihrer Art, ihrer Richtung
    (Drehachse oder Normale der Spiegelebene als Kante a, b, c, wenn sie längs einer Kante liegt) und ihrem Schraub-
    oder Gleitanteil: dem Teil der Verschiebung, der sich durch keine Wahl des Ursprungs beseitigen lässt
    (Verschiebung längs der Drehachse oder in der Spiegelebene; Verschiebungen um Gittervektoren zählen nicht)."""
    gitter = np.asarray(zelle.lattice_vectors()).T * BOHR                 # Spalten = Gittervektoren in Å
    zurueck = np.linalg.inv(gitter)
    _, paare = space_group(zelle)
    liste = []
    for r, t in paare:
        dreh = gitter @ r @ zurueck
        k = rotation_order(dreh)
        fest = sum(np.linalg.matrix_power(dreh, j) for j in range(k)) / k        # Projektor auf das, was R festlässt
        anteil = min(np.linalg.norm(fest @ gitter @ (t + np.array(n))) for n in itertools.product(range(-2, 3), repeat=3))
        art, richtung = kind(dreh), ""
        if art in ("C₂", "σ"):                                              # Eigenvektor zu +1 (Achse) oder −1 (Normale)
            werte, vektoren = np.linalg.eigh((dreh + dreh.T) / 2)
            v = vektoren[:, int(np.argmin(np.abs(werte - (1 if art == "C₂" else -1))))]
            kante = [i for i in range(3) if abs(abs(v @ gitter[:, i]) / np.linalg.norm(gitter[:, i]) - 1) < 1e-6]
            richtung = "abc"[kante[0]] if kante else ""
        liste.append({"R": dreh, "t": gitter @ t, "Art": art, "Richtung": richtung, "fest": bool(np.abs(t).max() < 1e-8),
                      "Anteil": float(anteil)})
    return liste


def operation_names(zelle):
    """Ein Name je Operation der Raumgruppe: E, i, Drehung oder Schraube (mit Verschiebung längs der Achse),
    Spiegelung oder Gleitspiegelung (mit Verschiebung in der Ebene), dazu die Kante, längs der die Achse liegt oder
    auf der die Ebene senkrecht steht."""
    namen = []
    for o in cartesian_operations(zelle):
        echt = o["Anteil"] > 1e-6
        if o["Art"] in ("E", "i"):
            namen.append(o["Art"])
        elif o["Art"] == "σ":
            namen.append(("Gleitspiegelung" if echt else "Spiegelung") + (f" ⊥ {o['Richtung']}" if o["Richtung"] else ""))
        elif o["Art"][0] == "C":
            namen.append(("Schraube " if echt else "Drehung ") + o["Art"] + (f" ∥ {o['Richtung']}" if o["Richtung"] else ""))
        else:
            namen.append(o["Art"])
    return namen


def molecule_centers(zelle, je=JE_MOLEKUEL):
    """Die Mittelpunkte der Moleküle der Zelle in Å (die Atome stehen Molekül für Molekül, je `je` Stück)."""
    return (zelle.atom_coords() * BOHR).reshape(-1, je, 3).mean(axis=1)


def molecule_action(zelle, je=JE_MOLEKUEL):
    """Wohin jede Operation der Raumgruppe jedes Molekül legt: Liste von Permutationen der Moleküle (eine je
    Operation, in der Reihenfolge von space_group). Verglichen werden die Mittelpunkte modulo Gittervektoren."""
    gitter = np.asarray(zelle.lattice_vectors()).T * BOHR
    bruch = molecule_centers(zelle, je) @ np.linalg.inv(gitter).T
    _, paare = space_group(zelle)
    wirkung = []
    for r, t in paare:
        bild = bruch @ r.T + t
        abstand = np.abs((bild[:, None] - bruch[None] + 0.5) % 1.0 - 0.5).max(axis=2)
        assert (abstand.min(axis=1) < 1e-4).all(), "Operation legt ein Molekül nicht auf ein Molekül"
        wirkung.append(tuple(int(j) for j in abstand.argmin(axis=1)))
    return wirkung


def surroundings(zelle, grenze, je=JE_MOLEKUEL):
    """Die Nachbarn von Molekül 1: alle Moleküle (auch in den Nachbarzellen), deren Mittelpunkt näher als grenze (Å)
    an seinem liegt. Liste von Dicts mit der Nummer des Moleküls in der Zelle, dem Mittelpunkt und den Atomen (Å)."""
    gitter = np.asarray(zelle.lattice_vectors()) * BOHR                   # Zeilen = Gittervektoren
    atome = (zelle.atom_coords() * BOHR).reshape(-1, je, 3)
    mitten = atome.mean(axis=1)
    nachbarn = []
    for k, n in itertools.product(range(len(atome)), itertools.product(range(-2, 3), repeat=3)):
        schub = np.array(n) @ gitter
        abstand = float(np.linalg.norm(mitten[k] + schub - mitten[0]))
        if 1e-6 < abstand < grenze:
            nachbarn.append({"Molekül": k, "Mitte": mitten[k] + schub - mitten[0], "Atome": atome[k] + schub - mitten[0],
                             "Abstand": abstand})
    return sorted(nachbarn, key=lambda d: (round(d["Abstand"], 3), d["Molekül"], tuple(np.round(d["Mitte"], 3))))


def crystal_text(zelle, je=JE_MOLEKUEL):
    """Was das Abzählen über die Raumgruppe sagt: Operationen, ihre Drehanteile als Gruppe, die Operationen, die ein
    Molekül an seinem Platz lassen (Lagesymmetrie), der Bahnensatz für die Moleküle der Zelle und der Vergleich mit
    dem freien Molekül."""
    g, paare = space_group(zelle)
    ops, wirkung = cartesian_operations(zelle), molecule_action(zelle, je)
    eins = tuple(np.eye(3, dtype=int).flatten())
    drehungen = sorted({tuple(r.flatten()) for r, _ in paare}, key=lambda d: (d != eins, d))
    nummer = {d: i for i, d in enumerate(drehungen)}
    matrizen = [np.array(d).reshape(3, 3) for d in drehungen]
    punkt = groups.Group([[nummer[tuple((a @ b).flatten())] for b in matrizen] for a in matrizen],
                         [f"R{i}" for i in range(len(matrizen))], "Punktgruppe")
    bleibt = [o for o, w in zip(ops, wirkung) if w[0] == 0]                # lassen Molekül 1 an seinem Platz
    bahn = len({w[0] for w in wirkung})
    echte = [o for o in ops if o["Anteil"] > 1e-6]
    frei = len(operations(*zip(*[(s, x) for s, x in geometry("C6H6")])))
    ort = zelle.atom_coords() * BOHR
    abstand = [np.linalg.norm(ort[i] - ort[j]) for i, j in ((0, 2), (0, 4), (2, 10))]      # die drei verschiedenen C–C-Bindungen
    return (f"PySCF findet {g.order} Operationen (R | t) modulo Gitter, Kristallklasse "
            f"{zelle.lattice_symmetry.spacegroup.groupname['point_group_symbol']}; ihre Drehanteile R bilden eine Gruppe mit "
            f"{punkt.order} Elementen, isomorph zu {abstract_name(punkt)}. Die Zelle enthält {zelle.natm // je} Moleküle. "
            f"{len(bleibt)} Operationen lassen Molekül 1 an seinem Platz ({_arten(bleibt)}): Bahn × Stabilisator = "
            f"{bahn} × {len(bleibt)} = {bahn * len(bleibt)}. Das freie Molekül hat {frei} Operationen, im Kristall bleiben "
            f"{len(bleibt)}. Die übrigen {len(ops) - len(bleibt)} gibt es nur mit Verschiebung: {_arten(echte)} "
            f"(Schraubenachsen und Gleitspiegelungen). Gemessene C–C-Abstände: "
            f"{', '.join(_komma(float(a), 3) for a in sorted(abstand))} Å.")


def _arten(operationen):
    zahl = {}
    for o in sorted(operationen, key=lambda o: _rang(o["R"])):
        zahl[o["Art"]] = zahl.get(o["Art"], 0) + 1
    return ", ".join(art if n == 1 else f"{n} {art}" for art, n in zahl.items())
