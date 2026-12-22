<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../documentation_images/maptasker_logo_dark.png">
    <img src="../documentation_images/maptasker_logo_light.png" alt="MapTasker">
  </picture>
</p>

<div align="center">

![PyPI](https://img.shields.io/pypi/v/maptasker)
![PyPI - Téléchargements](https://img.shields.io/pypi/dm/maptasker?color=green&label=downloads)
![Téléchargements](https://static.pepy.tech/personalized-badge/maptasker?period=total&units=international_system&left_color=grey&right_color=green&left_text=downloads)
![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Fmctinker%2FMap-Tasker%2Frefs%2Fheads%2FMaster%2Fpyproject.toml)
![PyPI - Licence](https://img.shields.io/pypi/l/maptasker)
![](https://tokei.rs/b1/github/mctinker/Map-Tasker)
[![Sourcery](https://img.shields.io/badge/Sourcery-enabled-brightgreen)](https://sourcery.ai)
[![Style de code : ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![pytest](https://img.shields.io/badge/tested%20with-pytest-blue?logo=pytest)](https://docs.pytest.org/)
[!["Achetez-moi une tasse de café"](../documentation_images/coffee.png)](https://www.buymeacoffee.com/mctinker)

</div>

<p align="center">
  <b>Read this in:</b>
  <a href="../README.md">English</a> •
  <a href="README.zh-CN.md">简体中文</a> •
  <a href="README.es.md">Español</a> •
  <a href="README.hi.md">हिन्दी</a> •
  <a href="README.fr.md">Français</a> •
  <a href="README.ar.md">العربية</a> •
  <a href="README.de.md">Deutsch</a> •
  <a href="README.da.md">Dansk</a> •
  <a href="README.fi.md">Suomi</a> •
  <a href="README.ru.md">Русский</a> •
  <a href="README.ko.md">한국어</a> •
  <a href="README.ja.md">日本語</a>
</p>

---

# MapTasker

> Cette traduction a été générée automatiquement. En cas de divergence, le [README original en anglais](../README.md) prévaut.

Affichez, modifiez et analysez vos projets, profils, tâches et scènes Tasker dans votre navigateur web (macOS, Windows 11 ou Linux), à partir de la sauvegarde ou du fichier XML exporté de Tasker.

Carte de configuration (Configuration Map)...
![Carte de configuration MapTasker : un projet, ses profils et ses tâches sous la forme d'un plan indenté codé par couleur, avec les actions numérotées de chaque tâche et leurs paramètres listés en dessous](../documentation_images/intro.png)

Carte en diagramme (Diagram Map)...
![Carte en diagramme MapTasker : un projet et ses profils représentés par des boîtes avec leurs tâches en dessous, et des lignes traçant quelle tâche appelle quelle autre, avec un chemin d'appel mis en évidence](../documentation_images/Introd.png)

[[Plus d'exemples]](<https://github.com/mctinker/Map-Tasker/wiki#sample-output>)

Il s'agit d'une application développée en complément de [Tasker](https://tasker.joaoapps.com/), conçue pour fonctionner dans un navigateur web (voir la [Note 1](#1)).

J'ai constaté que mes Projects/Profiles/Tasks/Scenes Tasker devenaient ingérables, et que l'écran de mon téléphone était trop petit pour naviguer dans mes Projects, Profiles, Tasks et Scenes. J'ai donc écrit un programme Python permettant d'obtenir, dans mon navigateur web, une carte complète de toute ma configuration, à partir du fichier XML de sauvegarde Tasker que j'avais enregistré sur le disque de mon ordinateur.

Au fil du temps, j'ai amélioré cette carte en y ajoutant de nombreuses options supplémentaires, notamment la possibilité de modifier les objets Tasker et d'obtenir une analyse approfondie de la configuration Tasker.

Le fichier de sauvegarde Tasker, ou tout autre XML exporté par Tasker, peut être téléchargé manuellement sur votre PC/Mac/Linux ou un espace de stockage cloud, ou bien ce programme peut le récupérer directement depuis votre appareil Android (voir la [Note 2](#2)).

## Fonctionnalités

### Afficher votre configuration

- Vous pouvez choisir le niveau de détail de la sortie, allant d’un aperçu général à une description très détaillée de votre configuration.
- Afficher uniquement un projet, un profil, une tâche ou une scène, ou la totalité de la configuration XML.
- Inclure/exclure les conditions de profil et de tâche : états, événements, etc.
- Diffusez simplement toutes les données ou améliorez la présentation en alignant tous les champs.
- Afficher un diagramme de l’ensemble de votre configuration Tasker ainsi qu’un schéma de flux de tâches.
- Modifiez l’apparence : sélectionnez les modes « clair » ou « sombre », votre police préférée et les couleurs des différentes parties de la sortie.
- Mettez en valeur les noms des projets, des profils et des tâches en les mettant en italique, en gras, en surlignant et/ou en les soulignant.
- Inclure les descriptions de TaskerNet et/ou les préférences de Tasker.
- Pour les configurations complexes, vous pouvez éventuellement inclure un dictionnaire de liens directs vers vos projets, profils, tâches et scènes.
- Recherche avancée et fonction de remplacement structurée.
- Ajoutez des notes et des étiquettes à vos projets, profils, tâches et scènes.
- Déterminez « ce qui déclenche l’action », en fonction d’une condition spécifique (état ou événement).

### Modifier et mettre à jour

- Ajouter et modifier des projets, des profils, des tâches et des scènes.
- Importer un objet Tasker à partir d’un autre fichier XML, ainsi que toutes ses dépendances.
- Convertir une scène existante en brouillon de scène V2.
- Gérez les variables globales : visualisez où chacune est définie et utilisée, renommez-les toutes, modifiez leur valeur et envoyez-les vers votre téléphone.
- Extrayez tous les éléments de texte que l’utilisateur peut lire (Flash, Notify, Say, dialogues, libellés de scène) et présentez-les sous forme de tableau pour les traduire ou les modifier, puis réintégrez le texte modifié.
- Appliquer les règles de nommage et de structure, puis diviser un projet volumineux en projets plus petits.
- Dépendances du projet : visualisez quels projets utilisent des tâches, des scènes et des variables globales qui se trouvent dans d’autres projets, et lesquels ne peuvent être divisés qu’ensemble.

### Analyser et vérifier

- Analyser l’intégrité du fichier XML de Tasker ainsi que les nombreuses variables utilisées dans la configuration.
- Identifier les tâches qui comportent trop d’« actions » et qui pourraient être divisées en plusieurs tâches, et trouver les tâches qui sont des doublons partiels les unes des autres.
- Vérification de la compatibilité : vérifiez si les actions, événements et états utilisés dans votre configuration proviennent d’une version ultérieure de Tasker par rapport à la version cible, et localisez chaque occurrence.
- Ressources manquantes : recherchez les fichiers, dossiers, images, sons, scènes et applications auxquels vos tâches font référence, mais qui ne se trouvent pas sur votre téléphone.
- Établir un inventaire de toutes les ressources externes utilisées par une tâche, ainsi que de toutes les données qui y sont envoyées.
- Assistant pour la suppression des extensions : recherchez les extensions que vous utilisez et que Tasker peut désormais gérer lui-même, découvrez quelles fonctions intégrées les remplacent et où l’extension est utilisée.
- Liste de contrôle pour nouveau téléphone : tout ce qu’il faut installer, autoriser, saisir et activer sur un nouveau téléphone, en comparaison avec le téléphone que vous avez déjà configuré, avec suivi de votre progression.
- Option d’analyse IA pour analyser un projet, un profil, une tâche ou une scène spécifique en utilisant soit les modèles ChatGPT/Claude/Gemini basés sur le serveur, soit les modèles locaux Llama (via Ollama).
- Comparer un fichier XML avec le fichier XML chargé, afficher la liste des modifications depuis une date spécifique et effectuer une analyse des tendances pour vérifier si votre code s’améliore (ou non).
- Examinez étape par étape la logique d’une tâche et comparez deux exécutions différentes.
- Identifiez ce qui sollicite le plus votre batterie.

### Utiliser avec votre appareil Android

- Utilisez le fichier XML exporté ou récupérez directement le fichier XML depuis votre appareil Android pour établir la correspondance des configurations.
- Envoyer les projets, les profils, les tâches et les scènes vers Tasker sur votre appareil Android.
- Lancez un moniteur en temps réel sur l’appareil Android pour voir quels profils et tâches sont déclenchés.
- Vérifier si des mises à jour sont disponibles pour les projets, les profils et les tâches sur TaskerNet et les appliquer, le cas échéant.
- Avec Tasker 6.8.1 bêta ou une version ultérieure, associez cet ordinateur à votre téléphone pour permettre le contrôle de Tasker sur le réseau local (MCP), et exécutez ses outils à partir d'une console qui vous demandera confirmation avant toute action susceptible de modifier les paramètres de votre téléphone.

### Lancez-le comme vous le souhaitez.

- Interface en ligne de commande ou interface graphique. Les fonctions Vérification de l’état, Comparaison, Modifications depuis, Tendances et Export peuvent également être exécutées sans fenêtre, pour une vérification nocturne (voir [Rapports en ligne de commande](#reports-from-the-command-line)).
- Enregistrer et restaurer les paramètres d’exécution.
- Détection automatique des mises à jour et installation optionnelle des nouvelles versions.
- Copier les données de diagnostic, dans la section « Signaler un problème », permet de copier dans le presse-papiers la version, le système et les problèmes récents, en supprimant les chemins d’accès, les noms et les clés, afin que le rapport de bogue contienne toutes les informations nécessaires pour identifier la cause.

## Dépendances du programme

### - Python version 3.11 ou supérieure

### - Fichier XML Tasker complet ou partiel : backup.xml ou tout autre fichier XML exporté par Tasker

&nbsp;&nbsp;&nbsp;Il vous sera demandé de localiser et d'identifier votre fichier XML exporté par Tasker (par exemple, backup.xml) sur votre ordinateur, créé par Tasker version 5 ou 6. Vous pouvez aussi, facultativement, le récupérer directement depuis votre appareil Android (voir la [Note 2](#2)).

### - Analyse par IA

&nbsp;&nbsp;&nbsp;Cela nécessite une clé API valide si vous utilisez l'analyse basée sur serveur, et/ou l'installation d'Ollama pour l'analyse locale (voir la [Note 3](#3)).

## Installation

Ce programme et l'ensemble de ses prérequis occuperont environ 230 Mo d'espace. Il est recommandé de l'installer dans un environnement virtuel (option 2).

| | pip| uv |
|---|---|---|
| Installer| `python -m pip install maptasker -U` | `uv add maptasker` |
| Installer avec l’analyse IA| `python -m pip install "maptasker[ai]" -U` | `uv add "maptasker[ai]"` |
| Exécuter| `maptasker` | `uv run maptasker` |

Les fonctions d’analyse IA nécessitent des bibliothèques supplémentaires (OpenAI, Anthropic, Google et Ollama). MapTasker ne les installe pas automatiquement ; si vous souhaitez les utiliser, installez MapTasker avec le module supplémentaire `ai`, comme indiqué dans la deuxième ligne.

### Installation dans un environnement virtuel

`xxx` est le répertoire dans lequel vous souhaitez créer l’environnement virtuel.

2- Pour l'installer dans un environnement virtuel, entrez la commande suivante dans le Terminal/invite de commandes :

```
cd xxx
python -m venv venv
source venv/bin/activate          # macOS/Linux
venv\Scripts\activate             # Windows
pip install maptasker
```

  ...ou...

```
cd xxx
uv venv
source .venv/bin/activate         # macOS/Linux
.venv\Scripts\activate            # Windows
uv pip install maptasker
```

## Utilisation

### Démarrage rapide

1. Exécuter `maptasker` (ou `uv run maptasker`). Un onglet de navigateur s’ouvre dans la fenêtre MapTasker, à l’adresse `http://127.0.0.1:8080`, ou sur le prochain port disponible si le port 8080 est déjà utilisé.
2. Charger une configuration, dans la section **Exécution** du panneau situé à droite :
   - **Sélectionner le fichier XML local** : choisissez un fichier XML de sauvegarde ou exporté de Tasker sur cet ordinateur.
   - **Charger la configuration de démonstration** : une sauvegarde fictive pour vous permettre de vous familiariser avec le logiciel, si vous n’avez pas de configuration existante.
   - **Récupérer le fichier XML depuis l’appareil Android** : téléchargez-le depuis votre téléphone (voir la [Note 2](#2)).
3. Cliquez sur **Map**, **Diagramme** ou **Arbre** dans la section **Affichage**. Les options à gauche (niveau de détail, conditions, noms, police) déterminent ce qui est affiché.
4. Tapez « **Rechercher une commande…** » dans la zone de texte en haut du panneau de droite pour trouver d’autres outils, tels que Vérification de l’état, Vérification de la compatibilité ou Ressources manquantes.

### Rapports depuis la ligne de commande<a id="reports-from-the-command-line"></a>

Health Check, Compare, Changes Since, Export et la surveillance de dossier (watch) s'exécutent sans fenêtre, ce qui permet de vérifier automatiquement une sauvegarde Tasker nocturne (depuis `cron`, le Planificateur de tâches, `launchd` ou une tâche CI) :

```
maptasker -healthcheck -file backup.xml                 # problems in a backup
maptasker -compare older.xml newer.xml                  # what differs between two backups
maptasker -changes_since week -file backup.xml          # what changed: today, week, month, all, a date, or 3d
maptasker -trend -file backup.xml                       # is the configuration getting healthier or messier
maptasker -export map -format md -file backup.xml       # the Map (or diagram) as md, json or pdf
maptasker -text export -file backup.xml                 # every piece of text a person reads, as a table to translate or edit
maptasker -text apply -table edited.csv -file backup.xml  # put the edited table back
maptasker -watch ~/TaskerBackups                        # record each new backup in the history
```

- **`-file`** effectue une sauvegarde, ou utilise un dossier (le fichier `.xml` le plus récent qu’il contient est utilisé). **`-outdir`** permet de choisir l’emplacement où les fichiers sont enregistrés, et **`-save`** enregistre également le rapport dans un fichier, comme le fait la fenêtre.
- **Le rapport, et seulement le rapport, est envoyé vers la sortie standard** ; tout le reste est envoyé vers la sortie d’erreur, ce qui fait de `maptasker -healthcheck -file backup.xml > report.txt` un rapport clair.

- **L’historique.** Chaque sauvegarde chargée est enregistrée dans l’historique de configuration, lequel est lu par `-changes_since`.
  - `-watch FOLDER` enregistre chaque nouvelle sauvegarde complète qui apparaît dans `FOLDER`, en indiquant la date du fichier, de sorte que l’historique s’accumule même les jours où vous n’ouvrez pas MapTasker ;
  - `-watch FOLDER -once` vérifie une seule fois, pour une tâche planifiée.
  - L’historique est conservé dans un dossier `MapTasker_Timeline`, dans le répertoire où MapTasker est exécuté. Par conséquent, une tâche planifiée doit utiliser `-history_dir` pour accéder au même dossier que celui utilisé par la fenêtre.

- **Aucun autre élément n’est modifié.** Ces exécutions n’ouvrent jamais un navigateur et ne réécrivent jamais les paramètres stockés dans la fenêtre.

- Les **codes de sortie** permettent à un script d’agir en fonction du résultat :

  | Code | Signification |
  |---|---|
  | 0 | Terminé, et rien à signaler |
  | 10 | Le rapport a détecté quelque chose : erreurs Health Check (`-fail_on warning` pour inclure les avertissements, `-fail_on never` pour les ignorer), ou des différences |
  | 11 | `-changes_since` n'avait aucune configuration antérieure à comparer (la première exécution démarre l'historique) |
  | 1 | Erreur du programme |
  | 2 | Un fichier n'a pas pu être écrit (y compris un dossier `-outdir` inutilisable), ou la sortie n'a pas pu être générée |
  | 3 | Le fichier n'est pas une sauvegarde Tasker valide |
  | 5 | Le Project, Profile ou Task unique demandé (`-project`, `-profile` ou `-task`) n'a pas été trouvé |
  | 6 | Aucun fichier n'a été fourni, ou le fichier/dossier n'existe pas |
  | 7 | Option invalide, par exemple une couleur incorrecte, une valeur `-fail_on` inconnue, ou la comparaison d'un fichier avec lui-même |
  | 8 | La requête vers l'appareil Android exécutant le serveur Tasker a échoué |

## Sortie du programme

MapTasker génère plusieurs fichiers de sortie, à la fois sur l'ordinateur et sur l'appareil Android.

Consultez le [wiki](https://github.com/mctinker/Map-Tasker/wiki/Generated-Output) pour une liste complète des sorties générées par MapTasker.

## Plus: [[Options d’exécution]](https://github.com/mctinker/Map-Tasker/wiki/Runtime-Options)&nbsp;&nbsp;&nbsp;[[Exemple de sortie]](https://github.com/mctinker/Map-Tasker/wiki#sample-output)

## Structure du projet

Un bref aperçu des principaux fichiers et de leur objectif :

- `maptasker/` : Contient le code de l'application principale.
  - `maptasker/src/` : Les principaux fichiers sources Python pour la logique de MapTasker, organisés en sous-packages par couches.
    (une couche peut importer uniquement celles situées en dessous ; `lint-imports` garantit cela)
    - `gui/` : les fenêtres, les boîtes de dialogue et leurs gestionnaires d'événements de NiceGUI.
    - `device/` : ce que fait l'application MapTasker sur l'appareil Android, grâce au serveur HTTP de Tasker.
    - `mapops/` : remplacement en masse, refonte, réparation, restauration et rédaction ; ainsi que les outils TaskerNet et de préparation.
    - `analysis/` : questions de lecture seule posées lors de la configuration.
    - `mapgen/` et `edit/` : chargement d'une sauvegarde et création de la carte à partir de celle-ci, ainsi que des éditeurs de tâches, de profils, de projets et de scènes.
    - `core/` : état d'exécution, les tables d'actions de Tasker et les utilitaires partagés.
    - `mapit.py`, `progargs.py`, `runcli.py`, `rungui.py`, `clireports.py` : les points d'entrée.
  - `maptasker/assets/` : Les actifs statiques tels que les icônes, les images et les données JSON utilisés par l'application.
  - `maptasker/locale` : fichiers de langue pour les traductions.
- `documentation_images/` : Images utilisées dans ce fichier README et dans d'autres documents.
- `tools/` : outils utilisés pendant le développement.
- `tests/` : Contient des scripts de test et des fichiers associés, destinés à garantir la qualité du code.
- `maptasker/main.py` : Le point d'entrée après la commande `maptasker`. À partir d'un dépôt cloné, exécutez `python -m maptasker.main`.
- `LICENSE` : Le fichier de licence MIT pour le projet.
- `README.md` : Ce fichier.
- `Changelog.md` : Un journal des modifications apportées à chaque version.
- `pyproject.toml` : Métadonnées du projet et configuration du système de construction.

## Licence

Ce projet est sous licence [MIT](../LICENSE).

La licence MIT est une licence de logiciel libre permissive, originaire du Massachusetts Institute of Technology (MIT). Étant une licence permissive, elle n'impose que des restrictions très limitées à la réutilisation et bénéficie donc d'une grande compatibilité entre licences.

En résumé, cela signifie que vous êtes libre de :

- **Utiliser** : utiliser le logiciel pour n'importe quel usage (commercial ou privé).
- **Modifier** : modifier le logiciel.
- **Distribuer** : distribuer le logiciel original ou modifié.
- **Sous-licencier** : accorder une sous-licence du logiciel.

Vous devez :

- **Inclure le copyright** : inclure l'avis de copyright original ainsi que la licence elle-même dans toute partie substantielle du logiciel.

Le logiciel est fourni « EN L'ÉTAT », sans garantie d'aucune sorte. Pour le texte intégral de la licence, veuillez consulter le fichier [LICENSE](../LICENSE).

## Dépannage et FAQ

**Q : Le diagramme `MapTasker_Map.txt` semble mal aligné dans le Bloc-notes de Windows.**

R : Le Bloc-notes peut ne pas gérer correctement l'espacement de ce fichier.

Il est recommandé d'utiliser un autre éditeur de texte tel que Notepad++, VS Code ou Typepad (et de le définir comme application par défaut pour les fichiers `.txt`). Assurez-vous que le « retour à la ligne automatique » est désactivé et qu'une police à espacement fixe est utilisée.

**Q : Comment récupérer le fichier XML Tasker directement depuis mon appareil Android ?**

R : Prérequis :

1- Le navigateur et l'appareil Android doivent être sur le même réseau local.

2- Les deux exemples de projets Tasker suivants doivent être installés sur votre appareil Android cible, avec tous les profils activés :

  [Projet Tasker « Http Server Example »](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example)  
  [Projet Tasker « Tasker HTTP API »](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API)

Des informations complémentaires sont disponibles dans la section [Note 2](#2) de ce fichier README.

**Q : Les connecteurs du diagramme sont mal alignés pour les noms en chinois, coréen ou japonais.**

R : Il s'agit d'un problème connu lié aux métriques de police pour ces langues dans la bibliothèque de diagrammes.

**Q : Pourquoi certaines actions de Task et certains states/events de Profile ne sont-ils pas disponibles pour l'édition/l'ajout ?

R : Dans certains cas, ces actions, events ou states nécessitent des informations disponibles uniquement sur Android et/ou dans Tasker lui-même. Autoriser leur modification entraînerait une Task ou un Profile incomplet, provoquant une défaillance de Tasker.

## Notes

Les détails de certains points mentionnés dans la section « Dépannage et FAQ » sont conservés ici pour un contexte supplémentaire.

### 1
**Particularités sous Windows 11 :**

- Seul Windows 11 est pris en charge. Aucune version antérieure de Windows n'est prise en charge.
- Pour les problèmes d'affichage de `MapTasker_Map.txt` dans le Bloc-notes, utilisez un éditeur de texte alternatif tel que Typepad et définissez-le comme application par défaut pour les fichiers `.txt`.

### 2
**Récupération directe du XML depuis Android :**

Pour récupérer directement le fichier XML Tasker :

- Assurez-vous que l’ordinateur et l’appareil Android sont connectés au même réseau local et que Tasker est en cours d’exécution.
- Les projets Tasker [« Http Server Example »](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example) et [« Tasker HTTP API »](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API) doivent être installés et activés sur l’appareil Android, et le serveur doit être en cours d’exécution. N’oubliez pas d’exécuter la tâche « Mettre à jour les informations HTTP de GD » et, la première fois, de saisir votre identifiant Google Drive lorsque vous y êtes invité.
  - REMARQUE : MapTasker propose l’option d’installer « Http Server Example » pour vous. Vous trouverez cette option dans le panneau « RÉCUPÉRER LE FICHIER XML À PARTIR DE L’APPAREIL ANDROID ». Cependant, vous *devez* avoir préalablement installé « Tasker HTTP API » pour que cela fonctionne.
- Une fois récupéré, le fichier XML est enregistré sur votre bureau et il n’est pas nécessaire de le télécharger à nouveau, sauf en cas de modification.
- Plusieurs autres fonctions de MapTasker vous demanderont d’abord, sur votre appareil Android, de donner votre autorisation pour exécuter la fonction en question.

### 3
**Prise en charge de l'IA**

L'analyse par IA n'est disponible que via l'interface graphique. Vous ne pouvez exécuter une analyse qu'avec un seul Project, Profile, Task ou Scene à la fois. La prise en charge est disponible pour les modèles basés sur serveur OpenAi (ChatGPT), Gemini et Anthropic, ainsi que pour les modèles Llama basés localement.

Les modèles basés sur Llama sont pris en charge via [Ollama](https://ollama.com/), que vous devez télécharger, installer et exécuter manuellement une fois, afin de configurer le serveur sur votre ordinateur. MapTasker chargera dynamiquement les modèles Llama pour vous s'ils ne sont pas déjà chargés.

Les bibliothèques d’IA prises en charge (OpenAI, Anthropic, Google et Ollama) ne sont pas installées avec MapTasker, et MapTasker ne les installe jamais pour vous. Si vous souhaitez utiliser l’analyse d’IA, installez MapTasker avec le module supplémentaire `ai` (`pip install "maptasker[ai]"` ou `uv add "maptasker[ai]"`). Si vous lancez une analyse sans la bibliothèque nécessaire, MapTasker affiche une alerte indiquant le nom du paquet manquant et la commande pour l’installer. De cette façon, si vous n’avez pas l’intention d’utiliser l’IA, vous n’aurez pas de surcharge inutile.

## Mises en garde relatives à l'édition et à l'analyse de l'application
**Mises en garde relatives à l'édition et à l'analyse de MapTasker**

Pour plus de détails, consultez le document [Restrictions](https://github.com/mctinker/Map-Tasker/blob/Master/caveats.md).

## Liste de tâches à faire (sans ordre particulier)

- [x] Live Run Monitor : diffuser en direct les Profiles et Tasks déclenchés sur le téléphone et les mettre en évidence dans la vue Diagram

- [x] Possibilité d'ajouter/modifier les descriptions des tâches dans TaskerNet.

- [x] Carte thermique pour visualiser les événements en temps réel sur une période donnée, afin de déterminer quelles sont les sources d'incendie.

- [x] Vérificateur de ressources manquantes : vérifier que les fichiers, dossiers, images, sons, Scenes et applications référencés par vos actions existent toujours

- [ ] Sauvegarder les préférences de Tasker

- [ ] Fusion de trois sauvegardes pour fusionner deux sauvegardes divergentes

## Déclaration de confidentialité

Aucune information n'est capturée et envoyée via le réseau, à moi ou à un tiers quelconque, à l'exception de ce qui est listé ci-dessous (Trafic réseau).

Vos clés API d’IA sont stockées dans le trousseau de votre système d’exploitation (Keychain sur macOS, Gestionnaire d’informations d’identification sur Windows, Service Secret sur Linux). Seule une machine dépourvue de trousseau recevra un fichier, qui sera placé dans votre dossier de configuration personnel et accessible uniquement par vous.

Lorsque vous signalez une erreur, il vous sera très probablement demandé de fournir le fichier journal de sortie de l'erreur ainsi que votre fichier XML, tous deux utilisés uniquement pour déboguer le programme, puis immédiatement supprimés.

Le trafic réseau est le suivant :

- Trafic LAN local lors de la récupération directe des fichiers XML depuis votre appareil Android.
- Au démarrage, une fois par jour, vérifier sur pypi.org pour déterminer si une nouvelle version est disponible.
- Mettre à jour le programme à partir de pypi.org (via `pip`) si l’option « Mettre à jour » est sélectionnée dans l’interface graphique.
- Lire le fichier « Changelog.md » du dossier « <https://github.com/mctinker/Map-Tasker> » si l’option « Nouveautés » est sélectionnée dans l’interface graphique.
- Lorsque vous vérifiez les mises à jour sur TaskerNet, demandez à « taskernet.com » si un projet, un profil ou une tâche partagée est disponible. La requête contient l’adresse du partage, le nom et la version de MapTasker, mais aucun élément de votre configuration.
- Demandez à « ipinfo.io » de vous indiquer votre fuseau horaire lors de l’enregistrement d’une analyse IA, afin que le fichier puisse être horodaté. Le service « ipinfo.io » accède à votre adresse IP publique, comme le ferait n’importe quel site web que vous visitez.
- « Signaler un problème » ouvre la page GitHub Issues dans votre navigateur. « Copier les informations de diagnostic » se limite à placer un rapport dans votre presse-papiers, en supprimant les chemins d’accès, les noms et les clés ; rien n’est envoyé, et c’est à vous de le lire et de le coller.
- Le contrôle via LAN (MCP) ne communique qu’avec votre téléphone, sur votre réseau local.
- Utilisez api.openai.com lorsque vous effectuez une analyse IA avec l’un des modèles OpenAI. Les résultats de MapTasker sont envoyés au serveur via l’appel d’API standard pour l’analyse. Il en va de même pour Claude (Anthropic) et Gemini (Google).
- Les nouveaux modèles d’IA locaux et les modèles mis à jour seront chargés depuis « <https://ollama.com/library> » lors de l’exécution de la fonction d’analyse par IA.
- Les liens vers les images et les vidéos, définis via la balise HTML « <img src=https://...> » dans les libellés des actions Tasker et les descriptions TaskerNet, seront accessibles lorsqu’ils seront cliqués. Exemples : imgur.com, Youtube, Dropbox, Google Drive, etc.

## Contribuer

Les contributions sont les bienvenues ! Voici quelques façons de contribuer à MapTasker :

**Signaler des bugs :**

- Si vous trouvez un bug, veuillez ouvrir une issue sur la [page GitHub Issues](https://github.com/mctinker/Map-Tasker/issues).
- Incluez autant de détails que possible :
  - Les étapes pour reproduire le bug.
  - Le comportement attendu et le comportement observé.
  - Votre système d'exploitation et votre version de Python.
  - La version de MapTasker.
  - Les parties pertinentes de votre fichier XML Tasker (si applicable, et en veillant à ce qu'aucune information sensible ne soit incluse).
  - Le fichier `maptasker.log`, s'il a été généré avec l'option `-debug`.

**Suggérer des améliorations :**

- Ouvrez une issue sur GitHub décrivant votre suggestion.
- Expliquez le cas d'usage et en quoi cette amélioration serait bénéfique.

**Pull Requests :**

- Si vous souhaitez contribuer au code :
    1. Forkez le dépôt.
    2. Créez une nouvelle branche pour votre fonctionnalité ou votre correction de bug (par exemple, `feature/new-output-format` ou `fix/xml-parsing-error`).
    3. Effectuez vos modifications.
    4. Assurez-vous que votre code respecte le style de code Black (comme indiqué par le badge).
    5. Ajoutez des tests pour vos modifications dans le répertoire `tests/`, si applicable.
    6. Assurez-vous que tous les tests passent.
    7. Soumettez une pull request vers la branche `Master`.

**Style de code :**

- Ce projet utilise [Ruff](https://docs.astral.sh/ruff/formatter/) pour le formatage du code. Veuillez vous assurer que vos contributions sont formatées avec Ruff.

Nous vous remercions de votre aide pour améliorer MapTasker !

## Problèmes connus

[Taskometer](https://github.com/Taskomater/Tasker-XML-Info)

[©Connor Talbot 2021 pour Clippy](https://github.com/con-dog/clippy)

[Ollama](https://ollama.com/), [OpenAi](https://openai.com/), [Claude AI](https://claude.ai), [Gemini AI](https://gemini.google.com/)

[NiceGui](https://nicegui.io/)

[!["Buy Me A Coffee"](../documentation_images/coffee.png)](https://www.buymeacoffee.com/mctinker)
