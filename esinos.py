#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
esinos - Noyau de système d'exploitation simulé (Projet 4, Systèmes d'Exploitation)

Modules :
  1. Ordonnanceur : FCFS / SJF / RR / Priority, diagramme de Gantt,
     temps d'attente et de séjour moyens.
  2. Gestionnaire mémoire : pagination, traduction logique -> physique,
     remplacement FIFO / LRU / Optimal, TLB et EAT.
  3. (Bonus) Mini système de fichiers à base d'inodes sur un fichier-disque.
  4. Menu intégré.

Usage :
    python3 esinos.py            # menu interactif
    python3 esinos.py --demo     # démonstration complète non interactive
"""
import argparse
import os
import struct
import sys
from collections import deque, OrderedDict
from dataclasses import dataclass

INF = float("inf")


# =====================================================================
#  Utilitaires d'affichage et de saisie
# =====================================================================
def titre(texte):
    print("\n" + "=" * 64)
    print(f" {texte}")
    print("=" * 64)


def ask(prompt, default=None):
    """Lit une ligne ; renvoie la valeur par défaut si l'entrée est vide."""
    suffixe = f" [{default}]" if default is not None else ""
    try:
        s = input(f"{prompt}{suffixe} : ").strip()
    except EOFError:
        s = ""
    if s == "" and default is not None:
        return str(default)
    return s


def ask_int(prompt, default, minimum=None):
    while True:
        s = ask(prompt, default)
        try:
            v = int(s)
            if minimum is not None and v < minimum:
                print(f"  Valeur >= {minimum} attendue.")
                continue
            return v
        except ValueError:
            print("  Entier attendu.")


def parse_entiers(texte):
    return [int(x) for x in texte.replace(",", " ").split()]


# =====================================================================
#  MODULE 1 : ORDONNANCEUR
# =====================================================================
@dataclass
class Process:
    pid: str
    arrival: int      # instant d'arrivée
    burst: int        # durée CPU totale
    priority: int = 0  # plus petit nombre = plus prioritaire
    order: int = 0    # ordre de saisie (départage les égalités)


def default_processes():
    return [
        Process("P1", 0, 8, 3),
        Process("P2", 1, 4, 1),
        Process("P3", 2, 9, 4),
        Process("P4", 3, 5, 2),
    ]


def add_slice(gantt, pid, start, end):
    """Ajoute une tranche au Gantt en fusionnant les tranches contiguës identiques."""
    if gantt and gantt[-1][0] == pid and gantt[-1][2] == start:
        gantt[-1] = (pid, gantt[-1][1], end)
    else:
        gantt.append((pid, start, end))


def run_engine(procs, key, preemptive):
    """
    Moteur générique à pas de 1 unité de temps pour FCFS, SJF et Priority.
      key(p, rem) : clé de tri, le plus petit est élu.
      preemptive  : si True, on réélit à chaque unité de temps (SRTF / priorité
                    préemptive) ; sinon le processus élu va jusqu'au bout.
    """
    rem = {p.pid: p.burst for p in procs}
    fin = {}
    gantt = []
    t = 0
    courant = None
    while len(fin) < len(procs):
        prets = [p for p in procs if p.arrival <= t and p.pid not in fin]
        if not prets:                      # CPU inactif
            add_slice(gantt, "--", t, t + 1)
            t += 1
            courant = None
            continue
        if courant is None or preemptive:
            courant = min(prets, key=lambda p: key(p, rem))
        add_slice(gantt, courant.pid, t, t + 1)
        rem[courant.pid] -= 1
        t += 1
        if rem[courant.pid] == 0:
            fin[courant.pid] = t
            courant = None
    return gantt, fin


def fcfs(procs, **_):
    return run_engine(procs, lambda p, r: (p.arrival, p.order), False)


def sjf(procs, preemptive=False, **_):
    # non préemptif : le plus court burst parmi les prêts ; préemptif = SRTF
    return run_engine(procs, lambda p, r: (r[p.pid], p.arrival, p.order), preemptive)


def priority(procs, preemptive=False, **_):
    return run_engine(procs, lambda p, r: (p.priority, p.arrival, p.order), preemptive)


def round_robin(procs, quantum=2, **_):
    ps = sorted(procs, key=lambda p: (p.arrival, p.order))
    rem = {p.pid: p.burst for p in ps}
    fin, gantt = {}, []
    file_prets = deque()
    i, t = 0, 0
    n = len(ps)
    while len(fin) < n:
        while i < n and ps[i].arrival <= t:
            file_prets.append(ps[i])
            i += 1
        if not file_prets:                 # CPU inactif jusqu'à la prochaine arrivée
            add_slice(gantt, "--", t, ps[i].arrival)
            t = ps[i].arrival
            continue
        p = file_prets.popleft()
        run = min(quantum, rem[p.pid])
        add_slice(gantt, p.pid, t, t + run)
        t += run
        rem[p.pid] -= run
        # les arrivées pendant l'exécution passent avant le processus préempté
        while i < n and ps[i].arrival <= t:
            file_prets.append(ps[i])
            i += 1
        if rem[p.pid] > 0:
            file_prets.append(p)
        else:
            fin[p.pid] = t
    return gantt, fin


def metriques(procs, fin):
    """Séjour = fin - arrivée ; attente = séjour - burst."""
    lignes = []
    for p in procs:
        sejour = fin[p.pid] - p.arrival
        attente = sejour - p.burst
        lignes.append((p, fin[p.pid], sejour, attente))
    n = len(procs)
    moy_att = sum(l[3] for l in lignes) / n
    moy_sej = sum(l[2] for l in lignes) / n
    return lignes, moy_att, moy_sej


def rendu_gantt(gantt):
    """Dessine le Gantt en texte (deux lignes : barres et instants)."""
    barre = "|"
    reperes = [(0, str(gantt[0][1]))]
    for pid, s, e in gantt:
        w = max(len(pid) + 2, 4)
        barre += pid.center(w) + "|"
        reperes.append((len(barre) - 1, str(e)))
    ligne = [" "] * (len(barre) + 6)
    for pos, txt in reperes:
        for k, ch in enumerate(txt):
            ligne[pos + k] = ch
    return barre + "\n" + "".join(ligne).rstrip()


def afficher_ordonnancement(nom, procs, gantt, fin):
    titre(f"Ordonnancement : {nom}")
    print("Diagramme de Gantt :")
    print(rendu_gantt(gantt))
    lignes, ma, ms = metriques(procs, fin)
    print(f"\n{'PID':<5}{'Arr':>5}{'Burst':>7}{'Prio':>6}{'Fin':>6}{'Séjour':>8}{'Attente':>9}")
    for p, f, s, a in lignes:
        print(f"{p.pid:<5}{p.arrival:>5}{p.burst:>7}{p.priority:>6}{f:>6}{s:>8}{a:>9}")
    print(f"\nTemps d'attente moyen : {ma:.2f}")
    print(f"Temps de séjour moyen : {ms:.2f}")
    return ma, ms


def saisir_processus():
    print("Format : pid arrivée burst priorité (ligne vide pour finir).")
    print("Entrée vide dès le début = jeu de test par défaut.")
    procs = []
    while True:
        ligne = input(f"  processus #{len(procs) + 1} : ").strip()
        if not ligne:
            break
        try:
            pid, a, b, pr = ligne.split()
            a, b, pr = int(a), int(b), int(pr)
            if a < 0 or b < 1:
                raise ValueError
            procs.append(Process(pid, a, b, pr, len(procs)))
        except ValueError:
            print("  Entrée invalide (ex : P1 0 8 3).")
    if not procs:
        procs = default_processes()
        print("  -> jeu de test par défaut utilisé.")
    for i, p in enumerate(procs):
        p.order = i
    return procs


def lancer_algo(nom, procs, quantum=2, preemptive=False):
    if nom == "FCFS":
        g, f = fcfs(procs)
    elif nom == "SJF":
        g, f = sjf(procs, preemptive=preemptive)
        nom = "SJF préemptif (SRTF)" if preemptive else "SJF"
    elif nom == "RR":
        g, f = round_robin(procs, quantum=quantum)
        nom = f"Round Robin (quantum = {quantum})"
    else:
        g, f = priority(procs, preemptive=preemptive)
        nom = "Priority préemptif" if preemptive else "Priority"
    return nom, afficher_ordonnancement(nom, procs, g, f)


def menu_ordonnanceur():
    procs = default_processes()
    while True:
        titre("ORDONNANCEUR")
        print("1) Saisir mes processus")
        print("2) FCFS")
        print("3) SJF (non préemptif)")
        print("4) SJF préemptif (SRTF)")
        print("5) Round Robin")
        print("6) Priority (non préemptif)")
        print("7) Priority préemptif")
        print("8) Comparer tous les algorithmes")
        print("0) Retour")
        c = ask("Choix", "8")
        if c == "0":
            return
        if c == "1":
            procs = saisir_processus()
        elif c == "2":
            lancer_algo("FCFS", procs)
        elif c == "3":
            lancer_algo("SJF", procs)
        elif c == "4":
            lancer_algo("SJF", procs, preemptive=True)
        elif c == "5":
            lancer_algo("RR", procs, quantum=ask_int("Quantum", 2, 1))
        elif c == "6":
            lancer_algo("PRIO", procs)
        elif c == "7":
            lancer_algo("PRIO", procs, preemptive=True)
        elif c == "8":
            comparer_ordonnanceurs(procs)


def comparer_ordonnanceurs(procs, quantum=2):
    resultats = []
    for nom, kw in [("FCFS", {}), ("SJF", {}), ("SJF", {"preemptive": True}),
                    ("RR", {"quantum": quantum}), ("PRIO", {}),
                    ("PRIO", {"preemptive": True})]:
        resultats.append(lancer_algo(nom, procs, **kw))
    titre("Récapitulatif")
    print(f"{'Algorithme':<32}{'Attente moy.':>14}{'Séjour moy.':>14}")
    for nom, (ma, ms) in resultats:
        print(f"{nom:<32}{ma:>14.2f}{ms:>14.2f}")


# =====================================================================
#  MODULE 2 : GESTIONNAIRE MÉMOIRE
# =====================================================================
class Pager:
    """
    Mémoire physique de n cadres avec une politique de remplacement.
    access(page) -> (faute, page_évincée, numéro_de_cadre)
    """

    def __init__(self, nframes, algo, refs=None):
        self.n = nframes
        self.algo = algo.upper()
        self.refs = refs            # nécessaire pour OPT (connaît le futur)
        self.frames = [None] * nframes
        self.load_t = {}            # instant de chargement (FIFO)
        self.use_t = {}             # dernier accès (LRU)
        self.clock = 0

    def _victime(self, pos):
        if self.algo == "FIFO":
            return min(self.frames, key=lambda p: self.load_t[p])
        if self.algo == "LRU":
            return min(self.frames, key=lambda p: self.use_t[p])

        def prochain(p):            # OPT : prochaine utilisation de la page
            try:
                return self.refs.index(p, pos + 1)
            except ValueError:
                return INF
        # on évince la page utilisée le plus tard (ou jamais) ; égalité -> la plus ancienne
        return max(self.frames, key=lambda p: (prochain(p), -self.load_t[p]))

    def access(self, page, pos=0):
        self.clock += 1
        if page in self.frames:
            self.use_t[page] = self.clock
            return False, None, self.frames.index(page)
        if None in self.frames:
            idx, victime = self.frames.index(None), None
        else:
            victime = self._victime(pos)
            idx = self.frames.index(victime)
        self.frames[idx] = page
        self.load_t[page] = self.use_t[page] = self.clock
        return True, victime, idx


def simuler_remplacement(refs, nframes, algo):
    pager = Pager(nframes, algo, refs)
    etapes, fautes = [], 0
    for pos, page in enumerate(refs):
        faute, victime, _ = pager.access(page, pos)
        fautes += faute
        etapes.append((page, list(pager.frames), faute, victime))
    return etapes, fautes


def afficher_trace(refs, nframes, algo, pas_a_pas=False):
    titre(f"Remplacement de pages {algo} - {nframes} cadres")
    print("Références :", " ".join(map(str, refs)), "\n")
    print(f"{'Réf':>4} | {'Cadres':<{3 * nframes}}| Résultat")
    etapes, fautes = simuler_remplacement(refs, nframes, algo)
    for page, cadres, faute, victime in etapes:
        cs = " ".join(f"{'-' if c is None else c:>2}" for c in cadres)
        if faute:
            res = "FAUTE" + (f" (évince {victime})" if victime is not None else " (cadre libre)")
        else:
            res = "hit"
        print(f"{page:>4} | {cs:<{3 * nframes}}| {res}")
        if pas_a_pas:
            input("      [Entrée] pour l'étape suivante...")
    print(f"\nDéfauts de page : {fautes} / {len(refs)} références "
          f"(taux = {fautes / len(refs):.1%})")
    return fautes


def comparer_remplacement(refs, nframes):
    titre(f"Comparaison FIFO / LRU / OPT - {nframes} cadres")
    print("Références :", " ".join(map(str, refs)))
    res = {a: simuler_remplacement(refs, nframes, a)[1] for a in ("FIFO", "LRU", "OPT")}
    print(f"\n{'Algo':<8}{'Défauts':>9}{'Taux':>9}")
    for a, f in res.items():
        print(f"{a:<8}{f:>9}{f / len(refs):>9.1%}")
    print("\nOPT est la borne inférieure théorique (inapplicable en vrai : il faut connaître le futur).")
    return res


def demo_belady():
    refs = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
    titre("Anomalie de Belady (FIFO)")
    print("Références :", " ".join(map(str, refs)))
    for n in (3, 4):
        f = simuler_remplacement(refs, n, "FIFO")[1]
        print(f"  FIFO avec {n} cadres : {f} défauts")
    print("Avec FIFO, AJOUTER un cadre peut AUGMENTER les défauts (LRU et OPT n'ont pas ce défaut).")


class MMU:
    """Traduction d'adresses : TLB -> table des pages -> mémoire physique (pagination à la demande)."""

    def __init__(self, page_size, nframes, algo="LRU", tlb_size=2):
        self.ps = page_size
        self.pager = Pager(nframes, algo)
        self.tlb = OrderedDict()    # page -> cadre, ordre LRU
        self.tlb_size = tlb_size
        self.tlb_hits = self.tlb_miss = self.fautes = 0

    def traduire(self, addr):
        page, offset = divmod(addr, self.ps)
        hit = page in self.tlb
        faute, victime, cadre = self.pager.access(page)
        if victime is not None:
            self.tlb.pop(victime, None)     # la page évincée n'est plus valide dans la TLB
        if hit:
            self.tlb_hits += 1
            self.tlb.move_to_end(page)
        else:
            self.tlb_miss += 1
            if len(self.tlb) >= self.tlb_size:
                self.tlb.popitem(last=False)
            self.tlb[page] = cadre
        self.fautes += faute
        return page, offset, hit, faute, victime, cadre, cadre * self.ps + offset


def eat(h, t_tlb, t_mem):
    """EAT = h(t_tlb + t_mem) + (1-h)(t_tlb + 2 t_mem)  (table des pages à 1 niveau)."""
    return h * (t_tlb + t_mem) + (1 - h) * (t_tlb + 2 * t_mem)


def simuler_traduction(adresses, page_size, nframes, algo, tlb_size, t_tlb, t_mem):
    titre(f"Traduction d'adresses (page={page_size} o, {nframes} cadres, {algo}, TLB={tlb_size})")
    mmu = MMU(page_size, nframes, algo, tlb_size)
    print(f"{'Adr log.':>9} {'Page':>5} {'Offset':>7}  {'TLB':<5} {'Table des pages':<24} {'Cadre':>5} {'Adr phys.':>10}")
    for a in adresses:
        page, off, hit, faute, vic, cadre, phys = mmu.traduire(a)
        if faute:
            tp = "DÉFAUT" + (f" (évince {vic})" if vic is not None else " (cadre libre)")
        else:
            tp = "-" if hit else "page présente"
        print(f"{a:>9} {page:>5} {off:>7}  {'HIT' if hit else 'MISS':<5} {tp:<24} {cadre:>5} {phys:>10}")
    total = mmu.tlb_hits + mmu.tlb_miss
    h = mmu.tlb_hits / total
    print(f"\nTLB : {mmu.tlb_hits} hits / {mmu.tlb_miss} miss  -> taux de succès h = {h:.2f}")
    print(f"Défauts de page : {mmu.fautes}")
    print(f"EAT = {h:.2f}x({t_tlb}+{t_mem}) + {1 - h:.2f}x({t_tlb}+2x{t_mem}) = {eat(h, t_tlb, t_mem):.2f} ns")
    print("(EAT hors temps de service des défauts de page)")


def menu_memoire():
    refs = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
    nframes = 3
    adresses = [100, 130, 260, 270, 100, 520, 530, 10, 900, 260]
    while True:
        titre("GESTIONNAIRE MÉMOIRE")
        print(f"(chaîne courante : {' '.join(map(str, refs))} ; cadres : {nframes})")
        print("1) Saisir une chaîne de références et le nombre de cadres")
        print("2) FIFO pas à pas")
        print("3) LRU pas à pas")
        print("4) Optimal pas à pas")
        print("5) Comparer FIFO / LRU / OPT")
        print("6) Anomalie de Belady")
        print("7) Traduction d'adresses + TLB + EAT")
        print("8) Calculer un EAT")
        print("0) Retour")
        c = ask("Choix", "5")
        if c == "0":
            return
        if c == "1":
            try:
                refs = parse_entiers(ask("Références (séparées par des espaces)", " ".join(map(str, refs))))
                nframes = ask_int("Nombre de cadres", nframes, 1)
            except ValueError:
                print("  Entrée invalide.")
        elif c in ("2", "3", "4"):
            algo = {"2": "FIFO", "3": "LRU", "4": "OPT"}[c]
            afficher_trace(refs, nframes, algo, pas_a_pas=ask("Pas à pas avec pause ? (o/n)", "o").lower() == "o")
        elif c == "5":
            comparer_remplacement(refs, nframes)
        elif c == "6":
            demo_belady()
        elif c == "7":
            try:
                adresses = parse_entiers(ask("Adresses logiques", " ".join(map(str, adresses))))
            except ValueError:
                print("  Entrée invalide.")
                continue
            ps = ask_int("Taille de page (octets)", 256, 1)
            nf = ask_int("Nombre de cadres", 3, 1)
            algo = ask("Politique (FIFO/LRU)", "LRU").upper()
            simuler_traduction(adresses, ps, nf, algo if algo in ("FIFO", "LRU") else "LRU",
                               ask_int("Taille TLB", 2, 1), ask_int("t_TLB (ns)", 10, 0),
                               ask_int("t_mémoire (ns)", 100, 1))
        elif c == "8":
            try:
                h = float(ask("Taux de succès TLB h (0..1)", "0.8"))
                t1, t2 = ask_int("t_TLB (ns)", 10, 0), ask_int("t_mémoire (ns)", 100, 1)
                print(f"EAT = {eat(h, t1, t2):.2f} ns")
            except ValueError:
                print("  Entrée invalide.")


# =====================================================================
#  MODULE 3 (BONUS) : MINI SYSTÈME DE FICHIERS À INODES
# =====================================================================
# Disposition du disque (fichier disk.img) :
#   bloc 0        : super-bloc (magie, taille de bloc, nb de blocs, nb d'inodes)
#   bloc 1        : bitmap des blocs (1 octet par bloc : 0 = libre, 1 = occupé)
#   blocs 2..9    : table d'inodes (32 inodes x 64 octets)
#   blocs 10..255 : blocs de données
# Inode (64 o) : utilisé(1) | nom(27) | taille(4) | 12 pointeurs directs (12x2) | padding
BS, NB, NI = 256, 256, 32
ISZ = 64
NDIRECT = 12
INODE_FMT = "<B27sI12H8x"
INODE_START = 2
DATA_START = INODE_START + NI * ISZ // BS   # = 10
MAX_FILE = NDIRECT * BS                     # 3072 octets
assert struct.calcsize(INODE_FMT) == ISZ


class FSError(Exception):
    pass


class MiniFS:
    def __init__(self, path):
        self.path = path
        self.disk = bytearray(BS * NB)

    # --- persistance --------------------------------------------------
    def format(self):
        self.disk = bytearray(BS * NB)
        self.disk[0:16] = struct.pack("<4sIII", b"ESFS", BS, NB, NI)
        for b in range(DATA_START):          # super-bloc, bitmap et inodes sont occupés
            self.disk[BS + b] = 1
        self.save()

    def load(self):
        with open(self.path, "rb") as f:
            data = f.read()
        if len(data) != BS * NB or data[:4] != b"ESFS":
            raise FSError("Disque invalide ou non formaté.")
        self.disk = bytearray(data)

    def save(self):
        with open(self.path, "wb") as f:
            f.write(self.disk)

    # --- inodes -------------------------------------------------------
    def _read_inode(self, i):
        off = INODE_START * BS + i * ISZ
        t = struct.unpack(INODE_FMT, self.disk[off:off + ISZ])
        nom = t[1].rstrip(b"\0").decode("utf-8", "replace")
        blocs = [b for b in t[3:] if b != 0]
        return {"used": t[0], "name": nom, "size": t[2], "blocks": blocs}

    def _write_inode(self, i, used, name, size, blocks):
        ptr = list(blocks) + [0] * (NDIRECT - len(blocks))
        off = INODE_START * BS + i * ISZ
        self.disk[off:off + ISZ] = struct.pack(INODE_FMT, used, name.encode("utf-8"), size, *ptr)

    def _find(self, name):
        for i in range(NI):
            ino = self._read_inode(i)
            if ino["used"] and ino["name"] == name:
                return i, ino
        return None, None

    def _blocs_libres(self):
        return [b for b in range(DATA_START, NB) if self.disk[BS + b] == 0]

    # --- opérations ---------------------------------------------------
    def create(self, name, data):
        if not name or len(name.encode("utf-8")) > 27:
            raise FSError("Nom vide ou trop long (27 octets max).")
        if self._find(name)[0] is not None:
            raise FSError(f"'{name}' existe déjà.")
        if len(data) > MAX_FILE:
            raise FSError(f"Fichier trop grand ({len(data)} o > {MAX_FILE} o).")
        libre = next((i for i in range(NI) if not self._read_inode(i)["used"]), None)
        if libre is None:
            raise FSError("Table d'inodes pleine.")
        besoin = -(-len(data) // BS)        # division plafond
        libres = self._blocs_libres()
        if besoin > len(libres):
            raise FSError("Pas assez de blocs libres.")
        blocs = libres[:besoin]             # allocation premier-libre (first-fit)
        for k, b in enumerate(blocs):
            chunk = data[k * BS:(k + 1) * BS]
            self.disk[b * BS:(b + 1) * BS] = chunk.ljust(BS, b"\0")
            self.disk[BS + b] = 1
        self._write_inode(libre, 1, name, len(data), blocs)
        self.save()
        return libre, blocs

    def read(self, name):
        i, ino = self._find(name)
        if i is None:
            raise FSError(f"'{name}' introuvable.")
        brut = b"".join(bytes(self.disk[b * BS:(b + 1) * BS]) for b in ino["blocks"])
        return brut[:ino["size"]]

    def delete(self, name):
        i, ino = self._find(name)
        if i is None:
            raise FSError(f"'{name}' introuvable.")
        for b in ino["blocks"]:
            self.disk[BS + b] = 0
            self.disk[b * BS:(b + 1) * BS] = bytes(BS)
        self._write_inode(i, 0, "", 0, [])
        self.save()
        return ino["blocks"]

    # --- affichage ----------------------------------------------------
    def ls(self):
        titre("Répertoire")
        fichiers = [(i, self._read_inode(i)) for i in range(NI)]
        fichiers = [(i, n) for i, n in fichiers if n["used"]]
        if not fichiers:
            print("(vide)")
        for i, n in fichiers:
            print(f"  {n['name']:<28}{n['size']:>6} o   inode #{i}")

    def afficher_inodes(self):
        titre("Table d'inodes (inodes utilisés)")
        print(f"{'Inode':>5}  {'Nom':<28}{'Taille':>7}  Blocs")
        vide = True
        for i in range(NI):
            n = self._read_inode(i)
            if n["used"]:
                vide = False
                print(f"{i:>5}  {n['name']:<28}{n['size']:>7}  {n['blocks']}")
        if vide:
            print("(aucun)")

    def afficher_bitmap(self):
        titre("Bitmap des blocs (M = métadonnées, # = données, . = libre)")
        for r in range(0, NB, 32):
            ligne = ""
            for b in range(r, r + 32):
                ligne += "M" if b < DATA_START else ("#" if self.disk[BS + b] else ".")
            print(f"  blocs {r:>3}-{r + 31:<3} {ligne}")
        libres = len(self._blocs_libres())
        print(f"\n  {libres} blocs de données libres sur {NB - DATA_START} "
              f"({libres * BS} octets)")


def menu_fs(chemin):
    fs = MiniFS(chemin)
    if os.path.exists(chemin):
        try:
            fs.load()
        except FSError:
            print("Disque invalide : formatage.")
            fs.format()
    else:
        print(f"Création du disque '{chemin}'.")
        fs.format()
    while True:
        titre("SYSTÈME DE FICHIERS (bonus)")
        print("1) Créer un fichier (texte saisi ou import '@chemin')")
        print("2) Lire un fichier")
        print("3) Supprimer un fichier")
        print("4) Lister")
        print("5) Table d'inodes")
        print("6) Bitmap des blocs")
        print("7) Reformater le disque")
        print("0) Retour")
        c = ask("Choix", "4")
        try:
            if c == "0":
                return
            elif c == "1":
                nom = ask("Nom du fichier")
                contenu = ask("Contenu (ou @chemin_fichier_hôte)")
                data = open(contenu[1:], "rb").read() if contenu.startswith("@") else contenu.encode()
                i, blocs = fs.create(nom, data)
                print(f"  Créé : inode #{i}, blocs {blocs}")
            elif c == "2":
                print(fs.read(ask("Nom")).decode("utf-8", "replace"))
            elif c == "3":
                print(f"  Blocs libérés : {fs.delete(ask('Nom'))}")
            elif c == "4":
                fs.ls()
            elif c == "5":
                fs.afficher_inodes()
            elif c == "6":
                fs.afficher_bitmap()
            elif c == "7":
                if ask("Tout effacer ? (o/n)", "n").lower() == "o":
                    fs.format()
                    print("  Disque reformaté.")
        except (FSError, OSError) as e:
            print(f"  Erreur : {e}")


# =====================================================================
#  DÉMO COMPLÈTE NON INTERACTIVE (pour la soutenance / la vidéo)
# =====================================================================
def demo_complete(chemin_disque):
    procs = default_processes()
    titre("DÉMO 1/3 - ORDONNANCEUR")
    comparer_ordonnanceurs(procs, quantum=3)

    titre("DÉMO 2/3 - MÉMOIRE")
    refs = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
    afficher_trace(refs, 3, "FIFO")
    afficher_trace(refs, 3, "LRU")
    comparer_remplacement(refs, 3)
    demo_belady()
    simuler_traduction([100, 130, 260, 270, 100, 520, 530, 10, 900, 260],
                       256, 3, "LRU", 2, 10, 100)

    titre("DÉMO 3/3 - SYSTÈME DE FICHIERS (bonus)")
    fs = MiniFS(chemin_disque)
    fs.format()
    fs.create("notes.txt", b"Cours de systemes d'exploitation. " * 10)
    fs.create("hello.txt", b"Bonjour esinos !")
    fs.create("big.bin", bytes(range(256)) * 3)
    fs.ls()
    fs.afficher_inodes()
    fs.afficher_bitmap()
    print("\nLecture de hello.txt :", fs.read("hello.txt").decode())
    print("Suppression de notes.txt -> blocs libérés :", fs.delete("notes.txt"))
    fs.create("apres.txt", b"Ce fichier reutilise les blocs liberes. " * 5)
    fs.afficher_inodes()
    fs.afficher_bitmap()


# =====================================================================
#  MENU PRINCIPAL
# =====================================================================
def main():
    ap = argparse.ArgumentParser(description="esinos - noyau d'OS simulé")
    ap.add_argument("--demo", action="store_true", help="exécute la démo complète")
    ap.add_argument("--disk", default="disk.img", help="fichier-disque du mini FS")
    args = ap.parse_args()

    if args.demo:
        demo_complete(args.disk)
        return

    while True:
        titre("esinos - NOYAU D'OS SIMULÉ")
        print("1) Ordonnanceur (FCFS / SJF / RR / Priority)")
        print("2) Gestionnaire mémoire (pagination, FIFO/LRU/OPT, TLB, EAT)")
        print("3) Système de fichiers à inodes (bonus)")
        print("4) Démo complète")
        print("0) Quitter")
        c = ask("Choix")
        if c == "1":
            menu_ordonnanceur()
        elif c == "2":
            menu_memoire()
        elif c == "3":
            menu_fs(args.disk)
        elif c == "4":
            demo_complete(args.disk)
        elif c in ("0", "q"):
            print("Au revoir.")
            return


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrompu.")
        sys.exit(0)
