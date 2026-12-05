# esinos - Noyau de système d'exploitation simulé

Projet semestriel de **Systèmes d'Exploitation** (Projet 4).
`esinos` est un mini-noyau **simulé** en Python : sans exécuter de vrais processus, il reproduit l'**ordonnancement du CPU** et la **gestion de la mémoire**.

**Groupe Triple A** : Diallo Alpha Saliou, Adam Rassam, Imgharen Mohamed Amine
**Encadrants** : Ilias Tougui (CM), Yassine Hamzaoui (TP)
**Dépôt** : https://github.com/asdcacks/Projet-OS-esinos

---

## Fonctionnalités

**Ordonnanceur** : FCFS, SJF (non préemptif et préemptif, dit SRTF), Round Robin, priorité (non préemptive et préemptive). Pour chaque algorithme : diagramme de Gantt, temps de séjour et d'attente de chaque processus, et moyennes.

**Gestionnaire mémoire** : pagination avec traduction d'adresses logique vers physique, remplacement de pages FIFO, LRU et Optimal (trace pas à pas), anomalie de Belady, TLB et calcul de l'EAT.

## Lancer le programme

Prérequis : **Python 3.7 ou plus**, sans bibliothèque externe.

```
python esinos.py            # menu interactif
python esinos.py --demo     # démonstration complète, sans interaction
```

Sous Linux ou macOS, remplacer `python` par `python3`.

## Exemple de résultats

Jeu de test par défaut : P1 (arrivée 0, burst 8), P2 (1, 4), P3 (2, 9), P4 (3, 5).

| Algorithme | Attente moyenne | Séjour moyen |
|---|---|---|
| FCFS | 8,75 | 15,25 |
| SJF | 7,75 | 14,25 |
| SRTF | 6,50 | 13,00 |
| Round Robin (quantum = 3) | 13,50 | 20,00 |

Remplacement de pages (20 références, 3 cadres) : FIFO 15 défauts, LRU 12, Optimal 9. Avec FIFO, la suite de Belady donne 9 défauts avec 3 cadres et 10 avec 4 cadres.

Le détail et l'analyse sont dans le rapport (`report.pdf`).

## Organisation du code

Tout est dans `esinos.py`. Les algorithmes FCFS, SJF et priorité partagent un même moteur, `run_engine`, qui ne diffère que par sa clé de tri et son mode préemptif ou non. `Pager` simule la RAM et choisit la page à évincer, et `MMU` ajoute la traduction d'adresses avec TLB.

## Limites

Le changement de contexte est négligé, les durées de burst sont connues à l'avance, et la table des pages n'a qu'un niveau. Le système de fichiers (bonus), le swapping et les ASID ne sont pas implémentés.
