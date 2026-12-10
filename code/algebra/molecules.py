"""Notebook algebra: Symmetrie von Molekülen (Punktgruppe) und Kristallen (Raumgruppe).

Die Geometrien entstehen aus Bindungslängen und Winkeln der Lehrbücher. PySCF erkennt die Punktgruppe und rechnet
Hartree-Fock; dieses Modul sucht dazu alle Symmetrieoperationen als 3×3-Matrizen, baut daraus die Gruppe als Tafel
(Modul groups), ordnet jedes Energieniveau einer irreduziblen Darstellung zu (Modul characters) und zählt beim
Kristall die Operationen der Raumgruppe, die PySCF findet. Schritt 8 des Notebooks. Keine Daten von außen.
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


def orbital_check(mol, rechnung, g, ops):
    """Vorhersage gegen Rechnung in einem Satz: Die Basisfunktionen zerfallen in irreduzible Darstellungen; je
    Vorkommen ein Niveau, so oft entartet wie die Dimension."""
    d, f = ao_matrices(mol, ops), rechnung.get_fock()
    vielfach, tafel = _zerlege(g, [np.trace(m) for m in d])
    vorhersage = sorted(int(round(z[0].real)) for z, m in zip(tafel, vielfach) for _ in range(m))
    rechnung_ = sorted(len(n) for n in levels(rechnung.mo_energy))
    treu = max(float(np.abs(m.T @ f @ m - f).max()) for m in d)
    return (f"Der Fock-Operator vertauscht mit allen {len(ops)} Operationen (größte Abweichung {treu:.0e} Hartree). "
            f"Die {mol.nao} Basisfunktionen zerfallen in {_summe(vielfach)}. Vorhergesagte Entartungen: "
            f"{', '.join(map(str, vorhersage))}; berechnet: {', '.join(map(str, rechnung_))}.")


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
def cubic_cell(gitter):
    """Die acht Atome von Diamant im Würfel der Kantenlänge gitter und zu jedem sein Teilgitter (0 oder 1)."""
    fcc = np.array([[0, 0, 0], [0, 0.5, 0.5], [0.5, 0, 0.5], [0.5, 0.5, 0]])
    return gitter * np.vstack([fcc, fcc + 0.25]), np.repeat([0, 1], 4)


def cube_atoms(gitter):
    """Alle Atome im Würfel einschließlich seiner Ecken und Flächen (18 Stück, so zeichnet man Diamant) und ihr Teilgitter."""
    atome, teil = cubic_cell(gitter)
    alle = np.vstack([atome + gitter * np.array(n) for n in itertools.product(range(2), repeat=3)])
    teil = np.tile(teil, 8)
    drin = (alle <= gitter + 1e-6).all(axis=1)
    alle, wo = np.unique(np.round(alle[drin], 6), axis=0, return_index=True)
    return alle, teil[drin][wo]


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


def crystal_facts(zelle, molekuelgruppe=None):
    """Was das Abzählen über die Raumgruppe sagt: Operationen, Punktgruppe als Bild von (R | t) -> R, Anteil mit
    Verschiebung, Lagesymmetrie eines Atoms und der Bahnensatz für die Atome der Zelle."""
    g, paare = space_group(zelle)
    eins = tuple(np.eye(3, dtype=int).flatten())
    drehungen = sorted({tuple(r.flatten()) for r, _ in paare}, key=lambda d: (d != eins, d))
    nummer = {d: i for i, d in enumerate(drehungen)}
    matrizen = [np.array(d).reshape(3, 3) for d in drehungen]
    punkt = groups.Group([[nummer[tuple((a @ b).flatten())] for b in matrizen] for a in matrizen],
                         [f"R{i}" for i in range(len(matrizen))], "Punktgruppe")
    phi = [nummer[tuple(r.flatten())] for r, _ in paare]
    lage = [i for i, (_, t) in enumerate(paare) if np.abs(t).max() < 1e-8]            # lässt das Atom im Ursprung fest
    lagegruppe = _teilgruppe(g, lage)
    werte = {"Operationen (R | t), modulo Gitter": g.order,
             "Kristallklasse (PySCF)": zelle.lattice_symmetry.spacegroup.groupname["point_group_symbol"],
             "verschiedene R (Punktgruppe)": f"{punkt.order}, isomorph zu {abstract_name(punkt)}",
             "(R | t) → R erhält Produkte": "ja" if groups.is_homomorphism(g, punkt, phi) else "nein",
             "Operationen mit Verschiebung t ≠ 0": g.order - len(lage),
             "lassen das Atom im Ursprung fest": f"{len(lage)}, isomorph zu {abstract_name(lagegruppe)}",
             "Bahn × Stabilisator": f"{zelle.natm} Atome × {len(lage)} = {zelle.natm * len(lage)}"}
    if molekuelgruppe is not None:
        werte[f"Lagesymmetrie isomorph zu {molekuelgruppe.name} des Moleküls"] = \
            "ja" if groups.isomorphism(lagegruppe, molekuelgruppe) is not None else "nein"
    return pd.Series(werte, name="Diamant")


def _teilgruppe(g, elemente):
    wo = {x: i for i, x in enumerate(elemente)}
    return groups.Group([[wo[int(g.table[a, b])] for b in elemente] for a in elemente], [g.names[x] for x in elemente], "Lage")



def cartesian_operations(zelle):
    """Jede Operation der Raumgruppe in kartesischen Koordinaten (Å), x -> R x + t, mit ihrer Art und ihrem
    Schraub- oder Gleitanteil: dem Teil der Verschiebung, der sich durch keine Wahl des Ursprungs beseitigen lässt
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
        liste.append({"R": dreh, "t": gitter @ t, "Art": kind(dreh), "fest": bool(np.abs(t).max() < 1e-8), "Anteil": float(anteil)})
    return liste


def _arten(operationen):
    zahl = {}
    for o in sorted(operationen, key=lambda o: _rang(o["R"])):
        zahl[o["Art"]] = zahl.get(o["Art"], 0) + 1
    return ", ".join(art if n == 1 else f"{n} {art}" for art, n in zahl.items())


def crystal_frame(zelle):
    """Die Operationen der Raumgruppe in zwei Hälften: die das Atom im Ursprung festlassen und die es auf das andere
    Teilgitter legen; je Hälfte die Arten und wie viele es nur als Schraube oder Gleitspiegelung gibt."""
    ops = cartesian_operations(zelle)
    zeilen = {}
    for name, teil in (("lassen das Atom im Ursprung fest", [o for o in ops if o["fest"]]),
                       ("legen es auf das andere Teilgitter", [o for o in ops if not o["fest"]])):
        echte = [o for o in teil if o["Anteil"] > 1e-6]
        zeilen[name] = {"Operationen": len(teil), "Drehanteil R": _arten(teil),
                        "nur als Schraube oder Gleitspiegelung": _arten(echte) or "keine"}
    return pd.DataFrame(zeilen).T


def largest_site(zelle, teilung=8):
    """Sucht den Punkt der Zelle, den die meisten Operationen festlassen (Raster aus Achteln der Gittervektoren).
    Gibt die größte Zahl und alle Zahlen zurück, die vorkommen."""
    _, paare = space_group(zelle)
    zahlen = set()
    for n in itertools.product(range(teilung), repeat=3):
        x = np.array(n) / teilung
        zahlen.add(sum(np.abs((r @ x + t - x + 0.5) % 1.0 - 0.5).max() < 1e-8 for r, t in paare))
    return max(zahlen), sorted(zahlen)


def site_text(zelle):
    groesste, alle = largest_site(zelle)
    _, paare = space_group(zelle)
    return (f"Kein Punkt der Zelle bleibt unter allen {len(paare)} Operationen liegen: Der beste wird von {groesste} festgehalten "
            f"(vorkommende Zahlen: {', '.join(map(str, alle))}). Schraubenachse im Bild: {screw_text(zelle)}")


def screw_path(zelle, gitter):
    """Eine Vierteldrehung um die z-Achse, die es nur zusammen mit einer Verschiebung gibt (Schraubenachse): die
    Achse und fünf Atome im Würfel der Kantenlänge gitter, die sie nacheinander aufeinander legt."""
    atome, _ = cube_atoms(gitter)
    fcc = gitter / 2 * np.array([[0, 1, 1], [1, 0, 1], [1, 1, 0]])
    for o in cartesian_operations(zelle):
        if o["Art"] != "C₄" or o["Anteil"] < 1e-6 or abs(abs(o["R"][2, 2]) - 1) > 1e-6:
            continue
        for n in itertools.product(range(-2, 3), repeat=3):
            t = o["t"] + np.array(n) @ fcc
            for start in atome:
                weg = [start]
                for _ in range(4):
                    weg.append(o["R"] @ weg[-1] + t)
                weg = np.array(weg)
                if (weg > -1e-6).all() and (weg < gitter + 1e-6).all() and np.allclose(np.diff(weg[:, 2]), gitter / 4):
                    achse = np.linalg.lstsq(np.eye(2) - o["R"][:2, :2], t[:2], rcond=None)[0]
                    return {"Weg": weg, "Achse": achse, "Hub": float(t[2]), "Winkel": float(np.degrees(np.arctan2(o["R"][1, 0], o["R"][0, 0])))}
    return None


def screw_text(zelle, gitter=None):
    gitter = gitter or float(np.linalg.norm(zelle.lattice_vectors()[0]) * BOHR * np.sqrt(2))
    s = screw_path(zelle, gitter)
    if s is None:
        return "keine gefunden."
    def komma(x):
        return f"{x / gitter:.2f}".replace(".", ",")
    return (f"Vierteldrehung um die Achse durch ({komma(s['Achse'][0])} a, {komma(s['Achse'][1])} a), jedes Mal "
            f"{komma(s['Hub'])} a höher; nach vier Schritten liegt das Atom eine Würfelkante über dem Start.")
