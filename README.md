# esinos - Noyau de système d'exploitation simulé

Projet semestriel de **Systèmes d'Exploitation** (Projet 4).
`esinos` est un mini-noyau **simulé** en Python : il reproduit, sans exécuter de vrais processus, les deux grandes fonctions d'un noyau, l'**ordonnancement du CPU** et la **gestion de la mémoire**.

**Groupe Triple A** : Diallo Alpha Saliou, Adam Rassam, Imgharen Mohamed Amine
**Encadrants** : Ilias Tougui (CM), Yassine Hamzaoui (TP)
**Dépôt GitHub** : https://github.com/asdcacks/Projet-OS-esinos

---

## Ce que fait le programme

### 1. Ordonnanceur
Simule l'exécution de processus sur un seul CPU et dessine le diagramme de Gantt.

| Algorithme | Variante |
|---|---|
| FCFS | non préemptif |
| SJF | non préemptif, et préemptif (SRTF) |
| Round Robin | quantum au choix |
| Priorité | non préemptive et préemptive (plus petit nombre = plus prioritaire) |

Pour chaque algorithme, il calcule le **temps de séjour** (fin - arrivée) et le **temps d'attente** (séjour - burst) de chaque processus, ainsi que leurs moyennes. Un **comparateur** lance les six variantes d'un coup et affiche un tableau récapitulatif. L'utilisateur peut aussi **saisir ses propres processus**.

### 2. Gestionnaire mémoire
- **Pagination** : traduction d'une adresse logique en adresse physique (numéro de page + offset, table des pages).
- **Remplacement de pages** : FIFO, LRU et Optimal, avec trace pas à pas (hit ou défaut, page évincée) et comparaison des trois.
- **Anomalie de Belady** : démonstration avec FIFO.
- **TLB et EAT** : cache de traductions et calcul du temps d'accès effectif.

---

## Prérequis

- **Python 3.7 ou plus** (le programme utilise `dataclasses`).
- Aucune bibliothèque externe : seulement la bibliothèque standard.

Vérifier la version :

```
python --version
```

## Lancer le programme

Menu interactif :

```
python esinos.py
```

Démonstration complète, sans interaction (utile pour la soutenance) :

```
python esinos.py --demo
```

> Sous Linux ou macOS, remplacer `python` par `python3`.

---

## Exemple de résultats

Jeu de test par défaut :

| Processus | Arrivée | Burst | Priorité |
|---|---|---|---|
| P1 | 0 | 8 | 3 |
| P2 | 1 | 4 | 1 |
| P3 | 2 | 9 | 4 |
| P4 | 3 | 5 | 2 |

Résultats obtenus (démo avec un quantum de 3 pour Round Robin) :

| Algorithme | Attente moyenne | Séjour moyen |
|---|---|---|
| FCFS | 8,75 | 15,25 |
| SJF | 7,75 | 14,25 |
| SJF préemptif (SRTF) | 6,50 | 13,00 |
| Round Robin (quantum = 3) | 13,50 | 20,00 |
| Priorité | 7,75 | 14,25 |
| Priorité préemptive | 6,50 | 13,00 |

Remplacement de pages sur la suite `7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1` avec 3 cadres :

| Algorithme | Défauts de page |
|---|---|
| FIFO | 15 (75 %) |
| LRU | 12 (60 %) |
| Optimal | 9 (45 %) |

Anomalie de Belady (suite `1 2 3 4 1 2 5 1 2 3 4 5`) : FIFO fait **9** défauts avec 3 cadres, et **10** avec 4 cadres.

---

## Organisation du code

Tout le programme tient dans un seul fichier, `esinos.py`, en trois parties.

### Utilitaires
| Élément | Rôle |
|---|---|
| `titre` | Affiche un bandeau de titre |
| `ask`, `ask_int`, `parse_entiers` | Saisie au clavier avec valeur par défaut, contrôle des entiers |

### Ordonnanceur
| Élément | Rôle |
|---|---|
| `Process` | Un processus simplifié (équivalent d'un PCB) : pid, arrivée, burst, priorité, ordre de saisie |
| `default_processes` | Jeu de test par défaut (P1 à P4) |
| `saisir_processus` | Permet de saisir ses propres processus |
| `add_slice` | Ajoute une tranche au Gantt en fusionnant les tranches contiguës du même processus |
| `run_engine` | Moteur commun à FCFS, SJF et priorité : une horloge qui avance d'une unité de temps, avec une clé de tri et un booléen « préemptif » |
| `fcfs`, `sjf`, `priority` | Les trois algorithmes qui s'appuient sur `run_engine` : seule la clé de tri change |
| `round_robin` | Ordonnanceur à quantum, avec sa propre file FIFO (`deque`) |
| `metriques` | Calcul des temps de séjour et d'attente, et de leurs moyennes |
| `rendu_gantt`, `afficher_ordonnancement` | Dessin du Gantt en texte et affichage du tableau de résultats |
| `lancer_algo` | Aiguillage : lance l'algorithme demandé puis affiche ses résultats |
| `comparer_ordonnanceurs` | Lance les six variantes sur les mêmes processus et affiche un récapitulatif |
| `menu_ordonnanceur` | Menu interactif de l'ordonnanceur |

### Gestionnaire mémoire
| Élément | Rôle |
|---|---|
| `Pager` | RAM simulée : cadres, date de chargement (FIFO), date de dernier accès (LRU), choix de la page victime (FIFO, LRU, Optimal) |
| `simuler_remplacement` | Fait tourner `Pager` sur une suite de références et compte les défauts |
| `afficher_trace` | Affiche le déroulé pas à pas (état des cadres, hit ou faute) |
| `comparer_remplacement` | Compare FIFO, LRU et Optimal sur la même suite |
| `demo_belady` | Démonstration de l'anomalie de Belady |
| `MMU` | Traduction d'adresses logiques en adresses physiques, avec TLB |
| `eat`, `simuler_traduction` | Calcul du temps d'accès effectif et simulation de traductions avec TLB |
| `menu_memoire` | Menu interactif du gestionnaire mémoire |

### Démonstration et point d'entrée
| Élément | Rôle |
|---|---|
| `demo_complete` | Enchaîne automatiquement l'ordonnanceur et la mémoire (option `--demo`) |
| `main` | Lit les options de la ligne de commande et affiche le menu principal |

---

## Choix et limites

- La simulation avance **une unité de temps à la fois**, ce qui rend le déroulement facile à suivre.
- Le temps de changement de contexte est **négligé**.
- La table des pages est à **un seul niveau**.
- Les durées de burst sont **connues à l'avance** (donnée du problème), ce qui est nécessaire pour SJF et SRTF.
- L'algorithme Optimal connaît **toute la suite de références** : il sert de référence théorique, pas d'algorithme réalisable.
- Ne sont pas implémentés : le système de fichiers (partie bonus), le swapping et les identifiants d'espace d'adressage (ASID).

---

## Auteurs

Groupe Triple A : Diallo Alpha Saliou, Adam Rassam, Imgharen Mohamed Amine
