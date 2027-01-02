<!-- =============================================================================
HYDRA-UMC-BRIDGE-CNC - CNC cell coordination bridge
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/HYDRA_UMC_BANNER.svg" alt="HYDRA-UMC-BRIDGE-CNC banner" width="100%">
</p>

# 🔧 HYDRA-UMC-BRIDGE-CNC

<p align="center"><a href="README.md">🇺🇸 English</a> | <a href="README_spa.md">🇪🇸 Español</a> | 🇫🇷 <b>Français</b> | <a href="README_ita.md">🇮🇹 Italiano</a> | <a href="README_deu.md">🇩🇪 Deutsch</a> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### 🛑 Pont de coordination à sécurité intrinsèque pour cellules CNC

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB.svg" alt="Python">
  <img src="https://img.shields.io/badge/Safety-Fails%20Closed-red.svg" alt="Safety">
  <img src="https://img.shields.io/badge/Tests-433%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.3.5-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-functional-0F6CBD.svg" alt="Maturity">
</p>

---

> **Vérification d'honnêteté - ce qui fonctionne réellement aujourd'hui :** l'instantané de cellule à sécurité intégrée et la porte de sécurité (`cell.py` avec `CncSnapshot`/`CncCellBridge`, faisant passer chaque tâche par le propre `evaluate_job()` de `HYDRA-UMC-SDK`), le normaliseur de preuves GRBL/MTConnect en lecture seule (`observation.py`), le vrai transport série GRBL (`serial_transport.py` avec `GrblSerialProbe`/`GrblRealtimeControl`), et le transport de commandes/état MQTT (`mqtt_transport.py`) sont réels et couverts par 433 cas `unittest` qui passent (`python tools/build_test.py`), y compris `tests/test_grbl_emulator.py`, qui fait tourner ce bridge contre un émulateur GRBL v1.1 fidèle au protocole mais écrit à la main. Rien de tout cela n'a touché un vrai port série, un vrai broker MQTT, ou un vrai contrôleur CNC - le `FakeSerial` propre à `test_serial_transport.py` remplace une connexion physique, et `test_mqtt_transport.py` utilise de la même façon un client de broker factice. Les liens LinuxCNC et CNCjs et la vue MTConnect n'ont rencontré que des simulations, il n'existe ni adaptateur HAL LinuxCNC ni commande `run` en direct, car aucun contrôleur réel n'a été piloté - voir « Feuille de route et limites connues » ci-dessous, qui le dit déjà clairement, et `CHANGELOG.md` pour ce qui a été exactement livré jusqu'à présent. Le transport MQTT a aussi été exécuté contre un vrai HYDRA-UMC-MQTT-BROKER sur une machine de développement (`tests/test_broker_integration.py`, ignoré si aucun broker n'est installé) : publication et abonnement en QoS 0, 1 et 2, la disponibilité retenue et son dernier testament, et le retour après l'arrêt puis le redémarrage du broker.

> **État de la sûreté et de la cybersécurité :** cet écosystème n'est pas un système de sécurité certifié. Il n'existe pas encore de chaîne d'E-STOP matérielle, ni de limites ou de verrouillages imposés par le firmware; des commandes de mouvement ont déplacé et arrêté de vraies machines sur banc : un bras Parol6 avec son propre firmware, une imprimante 3D, une CNC et une machine de placement (pick and place), jamais un laser ; une chaîne d'arrêt par CAN est écrite mais n'a été testée que sur un ordinateur, et aucun arrêt ici n'est une fonction de sécurité ; les images de firmware sont contrôlées par CRC-32 et une signature Ed25519, et une compilation de version refuse les clés de développement publiées (les chargeurs d'URTC derrière le relais n'utilisent plus de clé partagée : la carte principale vérifie un enregistrement Ed25519 contre une table de clés publiques, et une carte d'extension n'installe une image que si la carte principale lui a confirmé cette image exacte) ; TLS et TLS mutuel sont optionnels et désactivés par défaut ; aucune carte propre n'a encore été assemblée ni testée. Lisez la [base de sécurité](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md) et le [modèle de menaces](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md) avant de vous fier à une affirmation d'ici pour la sécurité d'une personne.

---

## 📋 En un coup d'œil

| | |
|---|---|
| Version | `0.3.5` |
| Maturité | Fonctionnel |
| Tests | 433 (`python tools/build_test.py`) |
| Technologie | Python / LinuxCNC / G-code / GRBL status evidence / GRBL serial transport |
| Cible | Le Raspberry Pi CM5 d'une cellule HYDRA-UMC |
| Sur matériel réel | Exécuté sur un banc d'essai : la vérification d'honnêteté de ce README indique quelles parties ont tourné sur du matériel réel |

**Aller à :** [Présentation](#-présentation) · [Architecture](#-architecture) · [Fonctionnalités](#-fonctionnalités) · [Sécurité et protection](#-sécurité-et-protection) · [Interfaces](#-interfaces) · [Configuration](#-configuration) · [Démarrage rapide](#-démarrage-rapide) · [Tests](#-tests) · [Dépannage](#-dépannage) · [Structure du dépôt](#-structure-du-dépôt) · [Projets liés](#-projets-liés)

## 🚦 État du projet

Chaque ligne est une partie de ce dépôt et le feu dit où elle en est aujourd'hui. Elle est écrite d'après ce que le dépôt peut montrer (tests, compilations, exécutions), pas d'après ce qui est prévu.

🟢 Fait et vérifié · 🟡 Fonctionne, avec des limites connues · 🟠 À moitié fait ou pas encore vérifié · 🔴 Pas fait ou ne fonctionne pas

| Domaine | État | Ce que cela veut dire ici |
|---|---|---|
| Logiciel | 🟡 | Fonctionne pour son usage principal ; la vérification d'honnêteté de ce README liste ce qui manque encore |
| Tests | 🟢 | 433 tests automatiques, exécutés à chaque modification |
| Matériel réel | 🟡 | Exécuté sur un banc d'essai : la vérification d'honnêteté de ce README indique quelles parties ont tourné sur du matériel réel |
| Interface et protocoles | 🟡 | Les routes ou les messages proposés sont documentés et testés avec un client ; tous les clients ne les ont pas encore utilisés |
| Intégration | 🟠 | Ses messages et ses routes sont vérifiés par rapport aux contrats partagés du SDK ; une vraie machine a été déplacée par son intermédiaire, sans essai consigné de l'écosystème complet |
| Sécurité | 🟡 | Le contrôle d'accès, les limites d'entrée ou les signatures sont implémentés et testés sur un ordinateur ; personne hors du projet ne les a relus |
| Déploiement | 🟠 | Publié comme release ; l'installation sur une machine propre est documentée mais non consignée |
| Exploitation | 🟠 | Il écrit des journaux ; il n'a pas encore de point de métriques ni de santé |
| Arrêt et sécurité | 🔴 | La commande d'arrêt existe, mais rien ne la relie encore à l'équipement ni à sa source d'état ; l'arrêt doit venir d'une autre partie du système |
| Protocole de l'équipement | 🟠 | Parle le protocole de son équipement ; le responsable a déplacé une vraie machine par son intermédiaire, et les tests automatiques n'utilisent que des doublures et des simulateurs |
| Documentation | 🟢 | README en huit langues, vérifié par rapport au manifeste à chaque modification |

## 🎯 Présentation

**HYDRA-UMC-BRIDGE-CNC** est le pont haut niveau entre les cellules CNC et les auxiliaires robotiques HYDRA-UMC : chargement, déchargement, manipulation de pièces et tâches auxiliaires supervisées. Il ne devient jamais un contrôleur de trajectoire temps réel — le contrôleur CNC (GRBL, LinuxCNC ou celui qui se trouve derrière CNCjs) conserve à tout moment l'autorité sur la trajectoire, la broche et les limites machine.

Il appartient à la famille **External Automation Bridges** : un ensemble de dépôts frères (CNC, LASER, OPENPNP, PRINTER3D, ROS2) qui partagent le même contrat de sécurité de `HYDRA-UMC-SDK`, afin qu'aucun pont ne puisse inventer sa propre définition du « sûr pour travailler ».

## 🧩 Rôle dans HYDRA-UMC

**HYDRA-UMC-BRIDGE-CNC** se place entre un contrôleur CNC (GRBL, LinuxCNC ou celui derrière CNCjs) et la cellule de robots qui le charge et le décharge. Le contrôleur garde toujours l'autorité sur la trajectoire, la broche et les limites ; le bridge ne fait que rapporter ce que dit le contrôleur et interroge la porte partagée avant tout travail auxiliaire.

Chaque bridge parle le contrat de sécurité partagé de `HYDRA-UMC-SDK` : un travail n'est accepté que si la porte partagée `evaluate_job()` le permet, et cette porte échoue en position fermée. Le projet parent est `HYDRA-UMC-SERVER` ; ce bridge ne l'appelle pas, il répond en MQTT, via `HYDRA-UMC-MQTT-BROKER`, à celui qui commande la cellule.

| Il parle à | Comment | Pour quoi faire |
|---|---|---|
| `HYDRA-UMC-SDK` | import Python | la porte des travaux `evaluate_job()`, la forme des travaux et décisions, la liaison série et le client MQTT |
| `HYDRA-UMC-MQTT-BROKER` | MQTT, `hydra/bridges/cnc/` | commandes en entrée (`cmd/`), état et résultats en sortie |
| GRBL | port série | requête d'état `?` et octets temps réel (arrêt d'avance, reprise de cycle, reset logiciel) ; jamais un programme G-code |
| LinuxCNC | module Python `linuxcnc` | lit `linuxcnc.stat` ; n'envoie que pause, abandon et reprise |
| CNCjs | socket.io | écoute `controller:state` ; n'envoie que `feedhold`, `reset`, `cyclestart` |

> **Plateforme :** là où ce README dit CM5, il s'agit du banc pilote qui fonctionne aujourd'hui ; la plateforme visée par HYDRA-UMC est un NVIDIA Jetson Orin NX 16 Go, une conception ni construite ni testée.

## 🏛️ Architecture

<p align="center">
  <img src="images/architecture.svg" alt="HYDRA-UMC-BRIDGE-CNC architecture" width="100%">
</p>

<details>
<summary>Version texte du diagramme (Mermaid)</summary>

```mermaid
flowchart LR
    CNC["Contrôleur CNC / HAL<br/>(état, E-STOP, porte)"] --> BRIDGE["BRIDGE-CNC<br/>CncSnapshot.machine_state()"]
    BRIDGE -- "BridgeJob + MachineState observé" --> SDK["HYDRA-UMC-SDK<br/>evaluate_job()"]
    SDK -- GateDecision --> RESULT["MQTT: cmd/job/result"]
```

</details>

**Pourquoi il est construit ainsi**

* **Pourquoi l'E-STOP et l'état de la porte sont vérifiés avant l'état rapporté par le contrôleur lui-même.** `CncSnapshot.machine_state()` court-circuite d'abord vers `SAFE_STOP` sur `estop` ou une porte non fermée — un contrôleur qui rapporte toujours `IDLE` alors que sa porte est ouverte ne doit jamais être pris au pied de la lettre.
* **Pourquoi le mappage de l'état du contrôleur est délibérément conservateur.** Seule la chaîne littérale `IDLE` est mappée vers `MachineState.IDLE`. Toute valeur non reconnue retombe sur `OFFLINE`, jamais sur quelque chose qui permettrait un travail auxiliaire — un état de contrôleur inconnu est traité comme « je ne sais pas », pas comme « probablement correct ».
* **Pourquoi le pont construit un nouveau `BridgeJob` et délègue au `evaluate_job()` partagé plutôt que d'écrire sa propre logique d'acceptation/rejet.** Les cinq External Automation Bridges (CNC, LASER, OPENPNP, PRINTER3D, ROS2) réutilisent exactement le même `bridge_contract` de `HYDRA-UMC-SDK`, afin que « ce qui compte comme sûr pour démarrer une tâche » ne puisse pas diverger silencieusement entre eux.
* **Pourquoi les liens LinuxCNC et CNCjs ne font que lire, mettre en pause et reprendre.** Le contrôleur garde l'autorité sur la trajectoire, la broche et les limites, et le programme appartient à celui qui l'exécute (CNCjs, LinuxCNC lui-même) : le bridge peut amener la machine au repos et laisser repartir une machine en pause, rien de plus. Câbler de véritables broches HAL reste une étape d'intégration matérielle à valider contre un contrôleur réel.
* **Comment cela s'intègre dans le reste de l'écosystème.** BRIDGE-CNC se situe entre le contrôleur CNC et `HYDRA-UMC-SDK` → `HYDRA-UMC-MQTT-BROKER` → sécurité MCU/cellule : il coordonne le travail robotique auxiliaire autour du CNC, il ne remplace ni n'annule l'autorité de sécurité propre du contrôleur.

Les assistants d'observation sont des normalisateurs de preuves, pas des adaptateurs de contrôleur : ils n'ouvrent aucune liaison HAL, série ou réseau. [Controller Evidence Boundary](docs/CONTROLLER_EVIDENCE_BOUNDARY.md) définit la validation requise avant une véritable intégration de contrôleur.

**Fonctionnement en service.** `python -m hydra_umc_bridge_cnc --config /etc/hydra-umc-bridge-cnc/bridge-cnc.toml` démarre le bridge depuis un seul fichier TOML : le contrôleur (une carte GRBL sur un port série, CNCjs ou LinuxCNC), les sources de l'arrêt d'urgence et de la porte (une ligne GPIO avec son niveau non sûr déclaré, ou un petit fichier), le partage du port série avec un émetteur de G-code, la porte de la broche, MTConnect, le broker MQTT et la source de l'état de la cellule. Une clé inconnue est refusée, une source de signal doit déclarer son câblage et tout échoue en mode fermé : un signal sans source vaut arrêt d'urgence enfoncé ou porte ouverte, et un signal ou un fichier d'état de la cellule absent, inconnu ou périmé donne la réponse non sûre. `--check` valide le fichier ; `deploy/` contient l'unité systemd (`Restart=on-failure`) et un fichier d'exemple. Il a tourné contre l'émulateur GRBL et des signaux simulés, pas sur une vraie machine.

## ✨ Fonctionnalités

* ✅ **Instantané de cellule à sécurité intrinsèque, réel :** `cell.py` — `CncSnapshot.machine_state()` vérifie l'E-STOP et l'état de la porte *avant* de regarder ce que rapporte le contrôleur ; un E-STOP activé ou une porte ouverte résout toujours en `SAFE_STOP`, quel que soit `controller_state`. *(implémenté, testé dans `tests/test_cell.py`)*
* ✅ **Portail de sécurité partagé, réel :** chaque tâche observée est réévaluée via `evaluate_job()` du `bridge_contract` de `HYDRA-UMC-SDK`, le même portail utilisé par tous les ponts frères. *(implémenté)*
* ✅ **Port série partagé :** une carte GRBL n'a qu'un seul port série. `multiplexer.py` peut le posséder et offrir une façade TCP (boucle locale seulement par défaut) à laquelle se connecte un émetteur de G-code à la fois, tandis que le pont garde ses requêtes d'état et ses trois octets temps réel ; le pont ne peut jamais écrire autre chose, et un second émetteur est refusé. Désactivé par défaut (`HYDRA_UMC_CNC_PORT_SHARING=multiplexer` l'active ; `HYDRA_UMC_CNC_PORT_SHARING_LISTEN` et `HYDRA_UMC_CNC_PORT_SHARING_ALLOW_REMOTE` fixent l'adresse). Testé contre l'émulateur GRBL ; jamais exécuté sur une vraie carte GRBL. *(implémenté, simulé seulement)*
* ✅ **Mappage d'état conservateur :** seul `IDLE` est traité comme repos ; `RUN`/`RUNNING`/`JOG`/`HOME` sont mappés vers `RUNNING`, `FAULT`/`ERROR`/`OFF`/`ALARM` vers `FAULT`, et toute valeur non reconnue retombe sur `OFFLINE` — jamais sur un état qui autoriserait un travail productif. (`HOLD` → `HOLDING`; `DOOR` → `SAFE_STOP`) *(implémenté)*
* ✅ **Preuve du contrôleur en lecture seule :** `observation.py` normalise strictement la preuve de mappage locale et les lignes d'état GRBL fournies ; les signaux E-STOP/porte omis ou non booléens échouent en mode sécurisé. *(implémenté, testé dans `tests/test_observation.py`)*
* ✅ **Transport série GRBL réel :** `GrblSerialProbe` de `serial_transport.py` ouvre une véritable connexion série et interroge l'octet d'état temps réel de GRBL (`?`) ; `GrblRealtimeControl` n'envoie que les octets de contrôle temps réel propres à GRBL (maintien d'avance, reprise de cycle, réinitialisation douce) — `cycle_start_resume()` est conditionné à une machine véritablement en `HOLDING`, les autres sont toujours autorisés comme `ABORT`. Il ne diffuse jamais un programme G-code. *(implémenté, testé dans `tests/test_serial_transport.py`)*
* ✅ **Build/test non mutant :** `build-test.bat`/`.sh` compilent le code source et exécutent la suite de tests du portail de sécurité sans toucher aux fichiers de version ni au CHANGELOG. *(implémenté, voir Compilation et publication ci-dessous)*
* ✅ **Liens de contrôleur :** le bridge parle à un contrôleur par `ControllerLink` (`controller.py`) : GRBL sur un port série que le bridge garde ouvert (`GrblController`), une installation LinuxCNC (`linuxcnc_link.py` : lit `linuxcnc.stat`, n'envoie que pause, abandon et reprise d'un programme en pause par `linuxcnc.command`, ne lance jamais de programme) et un serveur CNCjs qui possède le port (`cncjs_link.py` : lit le `controller:state` qu'il diffuse et n'envoie que `feedhold`, `reset` et `cyclestart`, de sorte que le bridge travaille à côté de l'émetteur qui exécute les programmes). Une reprise exige toujours une cellule READY et une machine réellement en maintien ; une lecture ancienne ou absente n'est jamais une machine au repos. Les deux liens sont testés contre des simulations (`SimulatedLinuxcnc`, `SimulatedCncjs`) ; aucun n'a touché un vrai LinuxCNC ou CNCjs. *(implémenté, simulé seulement)*
* ✅ **Porte de la broche :** un chargement ou un déchargement est refusé lorsque le contrôleur est au repos mais signale encore une broche qui tourne ou une avance en mouvement (`FS:`). `HYDRA_UMC_CNC_SPINDLE_GATE` vaut `off`, `when_known` (par défaut : refuse ce qui est signalé) ou `required` (refuse aussi ce que le contrôleur ne signale pas). L'instantané porte aussi les positions, le décalage de travail et les overrides du rapport. *(implémenté)*
* ✅ **Vue MTConnect :** `mtconnect_publish.py` transforme l'instantané en observations MTConnect (`avail`, `execution`, `estop`, `door`, `spindle_speed`, `path_feedrate`, `system`), servies en SHDR sur TCP par `ShdrAdapter` (lecture seule ; la seule ligne acceptée est `* PING`) et, avec `HYDRA_UMC_CNC_MTCONNECT=1`, publiées en retenu sur `hydra/bridges/cnc/mtconnect`. Un contrôleur qui ne répond pas est `UNAVAILABLE`, jamais `READY`. Testé contre un agent simulé. *(implémenté, pas encore essayé avec un vrai agent)*
* 🔜 **Broches HAL de LinuxCNC** — reporté ; aucun contrôleur CNC réel, broche HAL ou robot n'a encore été piloté. *(prévu)*
* ✅ **Clés d'idempotence répétées :** `CncMqttBridge` accepte un `IdempotencyStore` : une clé de travail répétée reçoit la réponse donnée la première fois au lieu d'être évaluée de nouveau. *(implémenté, testé dans `tests/test_idempotency.py`)*
* ✅ **Réponses d'état alignées, série en sécurité intrinsèque, boucle MQTT durcie :** la requête d'état jette ce qui attend déjà, envoie `?` et lit jusqu'à l'arrivée d'un vrai rapport d'état (`<...>`) : la bannière, `ok`, `[MSG:...]` et `ALARM:n` que GRBL envoie sans qu'on les demande ne laissent plus chaque requête suivante en retard d'une réponse ; un périphérique USB absent (ou toute défaillance de la liaison) échoue de façon sûre au lieu de terminer le bridge, et le port est ouvert sans activer DTR ; `cmd/feed_hold` rapporte ce que le contrôleur a dit ensuite (`controller_state_after`, `confirmed`), et `cmd/feed_hold` et `cmd/soft_reset` tournent sur une voie à part, de sorte qu'une requête d'état ne les retarde jamais ; une charge trop grande (plus de 16 Kio), illisible ou très imbriquée, et toute défaillance inattendue, reçoivent un refus sur le topic de résultat et ne terminent jamais la boucle ; les réponses de `cmd/job` portent `"mode": "gate-only"` et un ABORT par ce biais indique que rien n'a été arrêté ; l'état porte `observed_at` et le bridge s'annonce sur un topic `availability` avec un Last Will. GRBL n'a QU'UN port série : tant que ce bridge le tient, aucun émetteur de G-code ne peut l'utiliser (voir `docs/BRIDGE_GUIDE.md`). *(implémenté, testé dans `tests/test_hardening.py`)*
* ✅ **Travaux par l'admission partagée :** le contrôle d'un travail mal formé et d'une `idempotency_key` répétée est le `JobIntake` du SDK au lieu de code de ce pont (les clés n'ont plus le préfixe `job:`).
* ✅ **Réponses qui correspondent à leur requête :** une charge de commande qui est un objet JSON peut porter un `request_id` (un simple jeton de 64 caractères au plus : lettres, chiffres, `.`, `_`, `:`, `-`), et chaque résultat que le pont publie pour ce message le renvoie, y compris celui conservé pour une clé d'idempotence répétée. Les sujets d'état ne changent pas.
* ✅ **Suit l'arrêt global (activé d'origine):** sauf si `HYDRA_UMC_CNC_GLOBAL_STOP` vaut `0`, `false`, `no` ou `off`, le bridge lit l'annonce retenue du serveur sur `hydra/swarm/safety/estop` ; tant qu'elle dit `SAFE_STOP`, ou est illisible, il refuse avec un motif : une reprise et un travail (un abandon passe). Les arrêts et les requêtes en lecture seule continuent de fonctionner et seul `READY` met fin au refus. *(implémenté, testé contre un vrai broker ; jamais exécuté avec un vrai serveur)* Le serveur annonce l'arrêt d'origine (`HYDRA_UMC_SAFETY_PUBLISH_STOP=0` le désactive), mais seulement avec son pont MQTT activé (désactivé par défaut) : là où rien n'est annoncé, rien n'est refusé (sauf en mode strict). Avec la liste d'accès du broker active, l'utilisateur de ce bridge doit aussi pouvoir s'abonner à `hydra/swarm/safety/estop`. Non essayé avec une machine réelle.

## 🔒 Sécurité et protection

| Menace | Défense | Où |
|---|---|---|
| Un travail pour une cellule qui n'est pas en état sûr | Chaque travail passe par la porte partagée `evaluate_job()`, qui échoue en position fermée ; le bridge n'a aucune logique propre d'acceptation. L'arrêt d'urgence et la porte sont lus avant tout ce que rapporte le contrôleur, et une porte ouverte ou un arrêt d'urgence donne toujours `SAFE_STOP` | `cell.py`, SDK `bridge_contract` |
| Données de travail démesurées | Au plus 32 paramètres, clés jusqu'à 64 caractères, valeurs jusqu'à 1024, identifiants jusqu'à 128 ; une charge MQTT de plus de 16 KiB est refusée sur le topic de résultat | SDK `bridge_contract`, `mqtt_transport.py` |
| Un ordre répété ou rejoué | Un `IdempotencyStore` retient chaque clé 24 heures et au plus 10 000 entrées ; une répétition reçoit la première réponse au lieu d'être réévaluée. Un message `cmd/` retenu est ignoré à la reconnexion | SDK `job_intake.py`, `mqtt_transport.py` |
| Une broche en rotation pendant qu'un bras charge ou décharge | `LOAD` et `UNLOAD` sont refusés quand le contrôleur est au repos mais rapporte une broche en rotation ou une avance en mouvement ; `HYDRA_UMC_CNC_SPINDLE_GATE` vaut `off`, `when_known` (par défaut, aussi pour une valeur inconnue) ou `required` | `cell.py` |
| Arrêter ou déplacer la machine par ordre distant | Seuls `feedhold`, `reset` et `cyclestart` atteignent CNCjs, seuls pause, abandon et reprise atteignent LinuxCNC, et seuls les octets temps réel GRBL atteignent un port série ; une reprise exige une cellule READY et une machine réellement à l'arrêt. `cmd/feed_hold` et `cmd/soft_reset` s'exécutent sur une voie à part | `cncjs_link.py`, `linuxcnc_link.py`, `serial_transport.py`, `mqtt_transport.py` |
| Une lecture ancienne prise pour une machine au repos | Une lecture CNCjs de plus de 3 secondes n'est pas crue, un état absent ou ancien n'est jamais au repos et la porte compte alors comme ouverte ; une commande LinuxCNC expire après 2 secondes ; une requête série échouée échoue en position fermée | `cncjs_link.py`, `linuxcnc_link.py`, `serial_transport.py` |
| Un client MTConnect qui noie l'adaptateur | L'adaptateur SHDR est en lecture seule : au plus 16 clients, lignes jusqu'à 1024 octets, et la seule ligne prise en compte est `* PING` | `mtconnect_publish.py` |

**Ce qu'il ne fait jamais :** il ne diffuse jamais un programme G-code, n'exécute jamais un programme dans LinuxCNC, ne retire jamais son port série à CNCjs et ne déduit jamais un état d'arrêt d'urgence ou de porte que la preuve ne portait pas. Voir `docs/CONTROLLER_EVIDENCE_BOUNDARY.md`.

## 🔌 Interfaces

Topics sous `hydra/bridges/cnc/` (préfixe `TOPIC_PREFIX`) ; le bridge s'abonne à `cmd/#`.

| Topic ou route | Ce qu'il porte |
|---|---|
| `cmd/status` | demande l'état de la cellule ; réponse sur `cmd/status/result` |
| `cmd/job` | un `BridgeJob` au format `job_to_dict()` du SDK ; la réponse est une `GateDecision` marquée `"mode": "gate-only"` (elle n'agit jamais, un `ABORT` par ce biais dit que rien n'a été arrêté) |
| `cmd/feed_hold`, `cmd/soft_reset` | les commandes d'arrêt, sur leur propre voie ; la réponse contient `controller_state_after` et `confirmed` |
| `cmd/cycle_start_resume`, `cmd/start`, `cmd/resume` | reprennent une machine à l'arrêt ; refusé sauf si la cellule est READY et la machine réellement à l'arrêt (jamais après un événement de porte) |
| `<verb>/result` | une réponse JSON par commande, `{"allowed", "executed", "reason"}` pour un refus |
| `state`, `availability` | l'état de la cellule (retenu, avec `observed_at` en millisecondes epoch) et `online`/`offline` (le Last Will) |
| `mtconnect` | observations MTConnect, retenues ; seulement avec `HYDRA_UMC_CNC_MTCONNECT=1` |

La bibliothèque : `CncCellBridge`, `CncSnapshot`, `CncMqttBridge`, `spindle_gate_from_environment()` et les trois liaisons (`GrblController`, `LinuxcncController`, `CncjsController`).

## ⚙️ Configuration

| Variable | Par défaut | Ce qu'elle définit |
|---|---|---|
| `HYDRA_UMC_CNC_SPINDLE_GATE` | `when_known` | `off`, `when_known` ou `required` ; non défini ou inconnu vaut `when_known` |
| `HYDRA_UMC_CNC_MTCONNECT` | désactivé | `1` publie les observations MTConnect sur `hydra/bridges/cnc/mtconnect` |
| `HYDRA_UMC_CNC_IN_DOUBT_CONSULT` | désactivé | `1` répond à une clé de travail répétée dont la première tentative n'a laissé aucune réponse par ce que le contrôleur indique maintenant, au lieu de la refuser ; le travail n'est jamais relancé |
| `HYDRA_UMC_CNC_GLOBAL_STOP` | activé | `0`, `false`, `no` ou `off` le désactive. Activé, il suit l'arrêt global du serveur : tant que la dernière annonce du sujet retenu `hydra/swarm/safety/estop` dit `SAFE_STOP` (ou est illisible), le bridge refuse avec un motif : une reprise et un travail (un abandon passe) ; seul `READY` y met fin. `HYDRA_UMC_CNC_GLOBAL_STOP_TOPIC` change le sujet et `HYDRA_UMC_CNC_GLOBAL_STOP_STRICT=1` refuse aussi tant que la première annonce n'est pas arrivée |
| `HYDRA_MQTT_USERNAME` | aucun | Le nom d'utilisateur MQTT ; le broker le lie à un préfixe d'identifiant client |
| `HYDRA_MQTT_PASSWORD` | aucun | Le mot de passe ; valable seulement avec le nom d'utilisateur |
| `HYDRA_MQTT_PASSWORD_FILE` | aucun | Le mot de passe lu dans un fichier (secret Docker ou systemd) ; ignoré si `HYDRA_MQTT_PASSWORD` est défini |
| `HYDRA_MQTT_TLS_CA` | aucun | Le fichier de l'AC qui a signé le certificat du broker : la connexion est en TLS et le certificat est vérifié |
| `HYDRA_MQTT_TLS` | désactivé | `1` active TLS, vérifié avec les AC de confiance du système |
| `HYDRA_MQTT_TLS_CERT` / `HYDRA_MQTT_TLS_KEY` | aucun | Le certificat client et sa clé pour un broker qui exige du TLS mutuel ; les deux sont requis |
| `[port_sharing] hold_sender_when` | `unsafe` | `unsafe` répond aux lignes d'un émetteur de G-code par `error:9` tant que l'arrêt d'urgence est enfoncé, que la porte est ouverte, que la cellule est en `SAFE_STOP` ou `FAULT`, ou que l'arrêt global est actif ; de ses octets temps réel, seuls passent ceux qui interrogent, arrêtent ou réduisent une vitesse, et `cmd/status` porte alors `held_sender_lines`, le nombre de lignes retenues depuis le démarrage du service. Réglé uniquement dans le fichier de configuration. `never` laisse passer toutes les lignes |
| `[gate] reset_in_alarm` | `allow` | `gated` n'envoie la réinitialisation logicielle d'une alarme qu'avec la cellule READY et sans arrêt global, et la réponse dit pourquoi elle a été retenue ; une réinitialisation machine en marche ou en maintien reste un arrêt et n'est jamais retenue, et un état illisible à temps ne la retarde pas. Les alarmes que Ctrl-X efface sur la vraie carte ne sont pas essayées. Réglé uniquement dans le fichier de configuration |

La liaison au contrôleur se choisit dans le code : passez `controller=` à `CncMqttBridge` pour LinuxCNC ou CNCjs, sinon le bridge tient une connexion série GRBL. Tant qu'il tient ce port, aucun émetteur de G-code ne peut l'utiliser (voir `docs/BRIDGE_GUIDE.md`, « One serial port »).

**D'où vient l'état de la cellule.** `[cell_state] source = "file"` lit le premier mot d'un fichier (par exemple `/run/hydra-umc/cell_state`) et prend un fichier absent, inconnu ou ancien pour `SAFE_STOP` ; `source = "fixed"` utilise une seule valeur pour toujours (`INHIBITED` par défaut). Le fichier est écrit par HYDRA-UMC-SAFETY-ZONES quand son fichier de zones active `cellState.enabled` (désactivé par défaut ; voir son `docs/CELL_STATE.md`) : `READY` seulement tant que son dernier verdict est `READY` et récent, `SAFE_STOP` à un arrêt propre, et le fichier devient périmé si ce service meurt. Sans ce service en marche il n'y a pas de producteur, donc un bridge en `file` lit `SAFE_STOP` ; mettre `fixed` à `READY` est une décision de l'opérateur qui laisse les zones de sécurité hors de la porte. Non essayé avec un vrai bridge sur une vraie cellule.

## 🚀 Démarrage rapide

Nécessite Python 3.11 ou plus récent. Les tests et les scripts de build attendent `HYDRA-UMC-SDK` cloné à côté de ce dépôt (`../HYDRA-UMC-SDK`) ou indiqué par `HYDRA_UMC_SDK_ROOT`.

Essayez-le sans matériel (cela vérifie tout le bridge avec ses émulateurs et ses doubles de test) :

```bash
py -3 tools/build_test.py          # Windows
python3 tools/build_test.py         # Linux, macOS
build-test.bat  /  bash build-test.sh   # the same, through the scripts
```

Démarrer le service (il n'y a pas de script de console : le service est le `run_forever()` du transport MQTT, que vous appelez depuis votre propre code de démarrage) :

```python
from hydra_umc_bridge_cnc.mqtt_transport import CncMqttBridge, run_forever
# `connection` is an open GRBL serial connection (open_serial_port()), or pass controller=...
bridge = CncMqttBridge(connection)
run_forever(bridge, host="192.168.0.180")   # connects to the broker and serves cmd/# forever
```

Le nom d'utilisateur, le mot de passe et les fichiers TLS viennent des variables `HYDRA_MQTT_*` (voir Configuration) ; le code ci-dessus n'a besoin d'aucun identifiant propre.

## 🧪 Tests

433 cas `unittest` automatiques s'exécutent avec `python tools/build_test.py` (qui compile aussi chaque module). Les tests n'ont besoin ni de matériel, ni de réseau, ni de paquet optionnel : ceux qui exigeraient `paho-mqtt`, `pyserial` ou une bibliothèque de fabricant utilisent un substitut ou sont ignorés si le paquet manque.

| Fichier de tests | Tests | Ce qu'il couvre |
|---|---|---|
| `test_cell.py` | 10 | admission au repos sûr, rejet porte ouverte, transmission de l'abandon |
| `test_controllers.py` | 63 | porte de broche, liaisons LinuxCNC et CNCjs contre leurs simulations, vue MTConnect |
| `test_serial_transport.py` | 29 | le transport série contre un faux port, y compris les chemins en échec fermé |
| `test_mqtt_transport.py`, `test_mqtt_environment.py` | 28 + 4 | formes de commandes et d'état contre un faux client de broker ; les identifiants et le TLS de l'environnement atteignent le client |
| `test_grbl_emulator.py`, `grbl_emulator.py` | 17 | le bridge contre un émulateur GRBL v1.1 écrit à la main et fidèle au protocole |
| `test_hardening.py`, `test_edge_cases.py`, `test_idempotency.py`, `test_observation.py` | 25 + 20 + 3 + 7 | réponses d'état alignées, un câble mort, confirmation de l'arrêt d'avance, charges hostiles, clés répétées, preuves manquantes |
| `test_global_stop.py`, `test_global_stop_broker.py` | 17 + 5 | la garde de l'arrêt global et ses refus avec le motif, et la même chose contre un vrai broker sur un port local libre (l'annonce en QoS 0, 1 et 2, un arrêt retenu obéi à la connexion, un arrêt illisible qui échoue fermé) |
| `test_transport_limits.py` | - | les limites du transport MQTT (une file bornée qui écarte l'ordre en attente le plus ancien, un plafond de charge qui ne s'applique jamais aux verbes d'arrêt, attente exponentielle avec gigue à la première connexion) et la garde de l'arrêt global prise du SDK partagé au lieu d'une copie ; les limites sont désactivées tant que les réglages ne les activent pas |
| `test_broker_integration.py`, `broker_harness.py` | 7 | le client MQTT contre un vrai HYDRA-UMC-MQTT-BROKER sur un port local libre : un ordre via le client, l'état retenu et le testament, et le retour après la chute et le retour du broker ; il se saute quand Node.js, `paho-mqtt` ou le broker installé (`HYDRA_UMC_TEST_BROKER_DIR`, par défaut le dossier voisin) manquent |
| `test_result_qos.py` | 4 | chaque réponse à une commande est publiée en QoS 1 (`cmd/<verbe>/result`), aussi contre un vrai broker |
| `test_reset_in_alarm.py` | 7 | la réinitialisation d'une alarme retenue tant que la cellule n'est pas prête ou pendant un arrêt global, laissée passer quand elle est prête, jamais retenue machine en marche, et la vérification du réglage |
| `test_multiplexer.py`, `test_service.py` | - | la retenue de l'émetteur (`error:9` pour ses lignes, seuls les octets temps réel sans danger passent, le compte des lignes retenues) et les vérifications des nouveaux réglages |

La CI exécute `HYDRA_UMC_CI=1 python tools/ci_validate.py`, qui vérifie le manifeste, les documents, les huit README et les images, et lance les tests avec une copie du SDK.

## 🏗️ Compilation et publication

Nécessite Python 3.11+. `tools/build_test.py` attend que `HYDRA-UMC-SDK` soit cloné en tant que répertoire frère (`../HYDRA-UMC-SDK`) ou indiqué via la variable d'environnement `HYDRA_UMC_SDK_ROOT`.

```bash
# Windows
build-test.bat      # validation uniquement — pas de changement de version/CHANGELOG
build.bat            # Valide et compile (compiler ne change jamais la version)

# Linux/macOS
bash build-test.sh
bash build.sh
```

`build-test` compile chaque module sous `src/` avec `py_compile` et exécute la suite complète `unittest` découverte sous `tests/` (`test_cell.py`, `test_observation.py`, `test_serial_transport.py`, `test_mqtt_transport.py`, `test_grbl_emulator.py`, `test_hardening.py`, `test_idempotency.py`, `test_mqtt_environment.py` - 433 tests), démontrant l'admission en repos sûr, le rejet porte ouverte et la transmission d'abandon parmi tout le reste couvert — il ne modifie jamais le dépôt. `build` exécute d'abord cette même validation et, seulement en cas de succès, appelle `tools/bump_version.py` pour synchroniser la version dans `pyproject.toml`, `hydra-umc.project.json` et `CHANGELOG.md`. Il n'existe pas encore de commande `run` CNC réelle — cela nécessite une intégration de contrôleur validée.

## 🩺 Dépannage

| Vous voyez | Parce que | Faites |
|---|---|---|
| `ModuleNotFoundError: hydra_umc_sdk` | Le SDK n'est ni installé ni à côté de ce dépôt | Clonez `HYDRA-UMC-SDK` à côté de ce dépôt ou définissez `HYDRA_UMC_SDK_ROOT` |
| `paho-mqtt is not installed` | Le client MQTT est un extra optionnel | `pip install ".[mqtt]"` (il faut `paho-mqtt` 2.1 ou plus, avant 3) |
| `password was given without a username` | Les identifiants MQTT exigent les deux parties | Définissez aussi `HYDRA_MQTT_USERNAME`, pas seulement le mot de passe |
| `spindle_gate must be one of ...` | `HYDRA_UMC_CNC_SPINDLE_GATE` a une valeur que le code ne connaît pas | Utilisez `off`, `when_known` ou `required` (passé dans le code, il lève une exception ; depuis l'environnement, une valeur inconnue retombe sur `when_known`) |
| `a serial connection or a controller link is required` | `CncMqttBridge` a été créé sans l'une ni l'autre | Passez une connexion série ouverte ou `controller=` |
| `"allowed": false` + `reason` | La porte partagée ou une garde a refusé l'ordre | Lisez `reason` : porte ouverte, arrêt d'urgence, machine pas au repos, broche en rotation ou lecture ancienne ; corrigez la cause, ne réessayez pas à l'aveugle |

## 📂 Structure du dépôt

<p align="center">
  <img src="images/repository-structure.svg" alt="Repository structure of HYDRA-UMC-BRIDGE-CNC" width="100%">
</p>

<details>
<summary>Version texte de l'arborescence</summary>

```text
HYDRA-UMC-BRIDGE-CNC/
├── src/hydra_umc_bridge_cnc/
│   ├── cell.py                    instantané de la cellule, porte de sécurité, porte de broche
│   ├── observation.py             preuves en lecture seule, lignes d'état GRBL
│   ├── serial_transport.py        liaison série GRBL : requête d'état et octets temps réel
│   ├── controller.py              ControllerLink et le contrôleur GRBL
│   ├── linuxcnc_link.py           liaison LinuxCNC (lit, met en pause, reprend) et sa simulation
│   ├── cncjs_link.py              liaison CNCjs (feedhold, reset, cyclestart) et sa simulation
│   ├── multiplexer.py             multiplexeur du port série : le pont et un émetteur de G-code partagent un port GRBL
│   ├── mtconnect_publish.py       observations MTConnect et l'adaptateur SHDR en lecture seule
│   ├── mqtt_transport.py          transport MQTT des commandes et de l'état
│   └── config_access.py           emplacement du fichier de configuration et contrôle d'accès
├── tests/                         422 tests, avec un émulateur GRBL écrit à la main
├── deploy/                        unité systemd et configuration d'exemple
├── docs/                          guide du bridge, limite de la preuve
├── tools/                         exécuteur de build et de tests, montée de version, validateur CI, générateurs et vérifications des README et des images
├── images/                        bannière et images du README
├── .github/                       workflow CI et modèles de tickets
├── pyproject.toml                 métadonnées du paquet et dépendances
├── hydra-umc.project.json         manifeste : version, maturité, famille
├── CHANGELOG.md                   ce qui a changé à chaque version
├── build.sh build.bat             scripts de build (ils ne changent jamais la version)
├── build-test.sh build-test.bat   scripts de build (ils ne changent jamais la version)
├── test.sh test.bat               lancent les tests
└── SECURITY.md SUPPORT.md CONTRIBUTING.md CODE_OF_CONDUCT.md LICENSE LICENSE.md
```

</details>

## 🗺️ Feuille de route et limites connues

**Limites connues aujourd'hui**

**Réel aujourd'hui :** version `0.3.5`, un coordinateur de cellule à sécurité intrinsèque testé localement (`CncSnapshot` + `CncCellBridge`) adossé au portail de tâches partagé de `HYDRA-UMC-SDK`, une normalisation stricte et en lecture seule de l'évidence contrôleur couvrant tout le vocabulaire d'état réel de GRBL v1.1, y compris les vrais sous-états `Hold:N`/`Door:N` (`Idle`/`Run`/`Jog`/`Home`/`Hold`/`Alarm`/`Door`) ainsi que les états d'exécution MTConnect, un transport série réel (`GrblSerialProbe`/`GrblRealtimeControl`) capable d'interroger l'état et d'envoyer les octets de contrôle temps réel propres à GRBL sur une véritable connexion - la lecture en direct porte/E-STOP a désormais lieu juste après l'aller-retour bloquant de cette même requête, jamais avant, et une écriture réelle courte ou de zéro octet est signalée comme non exécutée plutôt que comme un faux succès -, une suite `unittest` déterministe de 433 tests, et des scripts build-test non mutants intégrés en CI avec clonage du SDK.

**Frontière d'intégration :** le contrôleur CNC (GRBL, LinuxCNC ou celui qui se trouve derrière CNCjs) conserve à tout moment l'autorité sur la trajectoire, la broche et les limites machine ; ce pont ne fait que réguler le travail robotique *auxiliaire*, jamais le mouvement du contrôleur.

**Encore à venir :** aucun contrôleur CNC réel, broche HAL LinuxCNC ou robot n'a été piloté — choisir et valider un adaptateur HAL concret est une étape d'intégration matérielle/logicielle qui viendra après disposer de la machine et de son interface documentée.

## 🌍 Langues

Ce README et les documents du dépôt existent en huit langues : anglais, espagnol, allemand, français, italien, japonais, chinois et portugais (Portugal). Ils sont écrits ensemble et la CI vérifie que les huit fichiers ont les mêmes sections et les mêmes liens. Ce dépôt n'a ni écran ni catalogue de messages propre, il n'y a donc aucune chaîne d'interface à traduire.

## 🔗 Projets liés

Ce projet fait partie de l'écosystème robotique HYDRA-UMC du même auteur (JuanenRac / Electro Hobby 3D). Bon à savoir, car une demande pourrait en réalité concerner l'un de ceux-ci plutôt que ce dépôt.

**Projet Parent**
- **[HYDRA-UMC-SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER)** — le vrai backend headless (REST/WebSocket) auquel parle réellement chaque client de contrôle ; ce bridge ne l'appelle pas : il répond en MQTT, via HYDRA-UMC-MQTT-BROKER, à qui pilote la cellule.

**Projets Frères** — parlent également à la propre API de HYDRA-UMC-SERVER, chacun en tant que son propre client
- **[HYDRA-UMC-STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)** — tableau de bord de contrôle web avec visualisation 3D multi-robot en temps réel.
- **[HYDRA-UMC-SUITE](https://github.com/JuanenRac/HYDRA-UMC-SUITE)** — centre de commande d'essaim de bureau (PySide6) pour plusieurs serveurs à la fois, empaqueté en exécutable autonome.
- **[HYDRA-UMC-ANDROID-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-ANDROID-CONTROL)** — application de contrôle Android native avec connexion biométrique et un compagnon Wear OS jumelé.
- **[HYDRA-UMC-IOS-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-IOS-CONTROL)** — application de contrôle iOS/iPadOS (SwiftUI) avec synchronisation WebSocket en temps réel.
- **[HYDRA-UMC-DSI](https://github.com/JuanenRac/HYDRA-UMC-DSI)** — interface tactile native pour l'écran tactile DSI 7" embarqué, intégrée directement sur le CM5.
- **[HYDRA-UMC-BRIDGE-AMR](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-AMR)** — frontière de coordination pour les flottes AGV/AMR via un éditeur MQTT VDA 5050 (testé uniquement contre une flotte émulée).
- **[HYDRA-UMC-BRIDGE-DROIDS](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-DROIDS)** — frontière de coordination pour droïdes à pattes/humanoïdes, avec un émetteur de commandes Boston Dynamics Spot (testé uniquement contre un émulateur).
- **[HYDRA-UMC-BRIDGE-LASER](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-LASER)** — coordinateur de cellules laser lisant 3 signaux GPIO de clé/enceinte/verrouillage (testé uniquement contre une puce simulée ; il ne peut ni armer ni tirer un laser).
- **[HYDRA-UMC-BRIDGE-OPENPNP](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-OPENPNP)** — coordinateur haut niveau sûr pour le flux de cartes du pick-and-place OpenPnP.
- **[HYDRA-UMC-BRIDGE-PRINTER3D](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-PRINTER3D)** — frontière de coordination sûre pour imprimantes 3D Moonraker/Klipper, avec de vraies commandes de tâche contrôlées.
- **[HYDRA-UMC-BRIDGE-ROS2](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-ROS2)** — coordinateur avec un transport ROS 2 rclpy à importation paresseuse (pas encore exécuté contre une installation ROS 2).
- **[HYDRA-UMC-BRIDGE-UAV](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-UAV)** — frontière de coordination pour UAV équipés de caméra, avec un émetteur de commandes MAVLink (testé uniquement contre un émulateur).

**Directement Liés**
- **[HYDRA-UMC-SDK](https://github.com/JuanenRac/HYDRA-UMC-SDK)** — le contrat JSON-Schema partagé et la barrière logicielle de contrôle des jobs contre laquelle chaque bridge valide ses commandes (pas une fonction de sécurité certifiée).
- **[HYDRA-UMC-CONNECTOR-HUB](https://github.com/JuanenRac/HYDRA-UMC-CONNECTOR-HUB)** — registre déclaratif et validateur de manifestes d'adaptateur pour les connecteurs de machines externes ; étend la propre idée de contrat du SDK aux machines externes sans remplacer les projets de passerelle industrielle.
- **[HYDRA-UMC-MQTT-BROKER](https://github.com/JuanenRac/HYDRA-UMC-MQTT-BROKER)** — le vrai transport de `mqtt_transport.py` pour les propres topics `hydra/bridges/cnc/...` de ce bridge — statut plus les octets de contrôle jog/reset/resume, avec la barrière de tâches partagée ; voir le propre `docs/BRIDGE_TOPICS.md` de ce dépôt.
- **[HYDRA-UMC-HIL-BRIDGE](https://github.com/JuanenRac/HYDRA-UMC-HIL-BRIDGE)** — futur chemin de preuve hardware-in-the-loop pour l'intégration réelle du contrôleur.

**Fait Également Partie de l'Écosystème**

*Matériel & Plateforme de Base*
- **[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)** — la conception de la carte mère du bras robotique : hôte NVIDIA Jetson Orin NX + STM32H757 double cœur (la CM5 reste le banc pilote), destinée à coordonner jusqu'à 8 bras-outils via CAN-OTA/SPI-OTA (firmware à un stade précoce ; aucune carte assemblée pour l'instant).
- **[HYDRA-UMC-OS](https://github.com/JuanenRac/HYDRA-UMC-OS)** — couche produit reproductible sur Raspberry Pi OS pour le CM5 : agent en lecture seule, config/profils validés, provisionnement WiFi de premier contact.

*Backend Central & Clients*
- **[HYDRA-UMC-EDITOR-URDF](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-URDF)** — créateur/éditeur graphique de bureau pour URDF qui envoie les modèles terminés vers le propre catalogue de STUDIO.
- **[HYDRA-UMC-EDITOR-STL](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-STL)** — éditeur de bureau de modèles STL, transformant/remplaçant/retirant/ajoutant de vraies pièces dans le même catalogue de modèles qu'édite aussi HYDRA-UMC-EDITOR-URDF.

*Plateforme d'Outils URTC*
- **[URTC](https://github.com/JuanenRac/URTC)** — firmware pour la carte physique Universal Robot Tool Controller, plus de 25 profils d'outil sur bus CAN.
- **[URTC-FLASHER](https://github.com/JuanenRac/URTC-FLASHER)** — outil de bureau à interface graphique pour flasher les cartes URTC, CAN-OTA plus SWD/JTAG puce complète.
- **[URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER)** — outil de bureau de diagnostic CAN-bus en direct pour cartes URTC, un panneau par profil d'outil.
- **[URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO)** — alternative basée navigateur à URTC-TESTER via la Web Serial API, sans installation locale.
- **[URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY)** — passerelle devant le bus CAN d'URTC : liste d'identifiants autorisés, limite de débit et clé de session ; logiciel testé sur ordinateur, pas encore sur un bus réel.

*Nœud IA de Vision (Hailo-8)*
- **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)** — hub d'intégration pour le pipeline de vision Hailo-8, avec une vraie vérification de disponibilité matérielle par étape.
- **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — registre réel de modèles compilés avec vérification de chargement sécurisé par architecture Hailo/checksum.
- **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — générateur réel de pipeline GStreamer + config MediaMTX, avec une vraie frontière d'intégration HailoRT.
- **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — loi de correction Position-Based Visual Servoing avec autorisation conditionnée à l'état de zone ; pas encore d'estimation de pose par caméra.
- **[HYDRA-UMC-SAFETY-ZONES](https://github.com/JuanenRac/HYDRA-UMC-SAFETY-ZONES)** — logique v0 de violation de zone, de fraîcheur de calibration et de demande d'E-STOP qui lit les positions d'objets dans un fichier ; aucun détecteur ne l'alimente et aucun E-STOP physique n'y est encore relié.

*Nœud IA Cognitif (Hailo-10)*
- **[HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE)** — hub d'intégration pour le pipeline cognitif Hailo-10 (orchestration LLM/VLA/voix).
- **[HYDRA-UMC-VLA-ENGINE](https://github.com/JuanenRac/HYDRA-UMC-VLA-ENGINE)** — vrai encodage/décodage de jetons d'action et génération de trajectoire pour un modèle Vision-Language-Action.
- **[HYDRA-UMC-VOICE-UI](https://github.com/JuanenRac/HYDRA-UMC-VOICE-UI)** — vrai front-end vocal (VAD + analyseur d'intention) avec un relais Watch borné et soumis à confirmation.
- **[HYDRA-UMC-SEMANTIC-PLANNER](https://github.com/JuanenRac/HYDRA-UMC-SEMANTIC-PLANNER)** — vraie décomposition de tâches basée sur des règles et récupération sémantique d'erreurs sur les codes d'erreur MCU.
- **[HYDRA-UMC-DOCS-QA](https://github.com/JuanenRac/HYDRA-UMC-DOCS-QA)** — vraie recherche documentaire TF-IDF (bibliothèque standard uniquement) sur les propres documents Markdown de cet écosystème.
- **[HYDRA-UMC-LOCAL-TECHNICIAN](https://github.com/JuanenRac/HYDRA-UMC-LOCAL-TECHNICIAN)** — technicien de maintenance IA local et à portes de politique pour l'écosystème lui-même - observe, diagnostique et propose des corrections ; les deux niveaux de risque les plus élevés ne sont délibérément pas encore implémentés.

*Orchestration & Essaim*
- **[HYDRA-UMC-ORCHESTRATOR](https://github.com/JuanenRac/HYDRA-UMC-ORCHESTRATOR)** — hub d'intégration avec un vrai contrat de rapport de santé gRPC/Protobuf et une machine à états de mission.
- **[HYDRA-UMC-JOB-DISPATCHER](https://github.com/JuanenRac/HYDRA-UMC-JOB-DISPATCHER)** — vraie file de tâches basée sur la priorité avec déduplication, via une vraie API HTTP.
- **[HYDRA-UMC-NODE-HEALING](https://github.com/JuanenRac/HYDRA-UMC-NODE-HEALING)** — vrai chien de garde de santé de flotte basé sur gRPC, avec retry/backoff et détection d'incohérence d'identité.
- **[HYDRA-UMC-PATH-PLANNER-3D](https://github.com/JuanenRac/HYDRA-UMC-PATH-PLANNER-3D)** — vrai planificateur de trajectoire 3D basé sur RRT, avec vraie validation des collisions obstacle/espace de travail.
- **[HYDRA-UMC-SWARM-SYNC](https://github.com/JuanenRac/HYDRA-UMC-SWARM-SYNC)** — vraie synchronisation d'état CRDT LWW-Element-Map, testée par propriétés pour la convergence multi-cellule.

*Jumeau Numérique & Simulation*
- **[HYDRA-UMC-TWIN](https://github.com/JuanenRac/HYDRA-UMC-TWIN)** — hub d'intégration pour le moteur de jumeau numérique, avec un vrai contrat de synchronisation par compatibilité de version.
- **[HYDRA-UMC-PHYSICS-REPLICA](https://github.com/JuanenRac/HYDRA-UMC-PHYSICS-REPLICA)** — vraie cinématique directe et validation des limites articulaires sur un vrai sous-ensemble URDF.
- **[HYDRA-UMC-SYNTHETIC-DATA-GEN](https://github.com/JuanenRac/HYDRA-UMC-SYNTHETIC-DATA-GEN)** — vrai générateur procédural de scènes 2D avec export d'annotations YOLO/COCO.

*Données & Analytique*
- **[HYDRA-UMC-DATALAKE](https://github.com/JuanenRac/HYDRA-UMC-DATALAKE)** — vrai magasin de séries temporelles basé sur sqlite3, avec une vraie API HTTP d'ingestion/requête.
- **[HYDRA-UMC-ANOMALY-DETECTOR](https://github.com/JuanenRac/HYDRA-UMC-ANOMALY-DETECTOR)** — vrai détecteur d'anomalies FFT + ligne de base statistique, avec surveillance de dérive.
- **[HYDRA-UMC-PRODUCTION-REPORTS](https://github.com/JuanenRac/HYDRA-UMC-PRODUCTION-REPORTS)** — vrai calcul OEE/disponibilité sur l'historique de DATALAKE, avec export CSV reproductible.
- **[HYDRA-UMC-TELEMETRY-COLLECTOR](https://github.com/JuanenRac/HYDRA-UMC-TELEMETRY-COLLECTOR)** — vrai pipeline d'ingestion CAN/WebSocket vers DATALAKE, avec déduplication par séquence.

*Passerelle Industrielle*
- **[HYDRA-UMC-GATEWAY-INDUSTRIAL](https://github.com/JuanenRac/HYDRA-UMC-GATEWAY-INDUSTRIAL)** — hub d'intégration relayant vers les protocoles industriels, avec une vraie couche de liste blanche de commandes/contre-pression.
- **[HYDRA-UMC-OPCUA-SERVER](https://github.com/JuanenRac/HYDRA-UMC-OPCUA-SERVER)** — vrai espace d'adressage OPC-UA, vérifié avec une vraie session client du protocole binaire.
- **[HYDRA-UMC-MTCONNECT-ADAPTER](https://github.com/JuanenRac/HYDRA-UMC-MTCONNECT-ADAPTER)** — vrais points de terminaison XML MTConnect `/probe` et `/current`, avec sortie en mode dégradé.

*Outils Complémentaires & Opérations de l'Écosystème*
- **[HYDRA-UMC-DASHBOARD-AI](https://github.com/JuanenRac/HYDRA-UMC-DASHBOARD-AI)** — panneaux Smart Summaries et Anomaly Highlighting sur DATALAKE/ANOMALY-DETECTOR, avec un repli statistique honnête.
- **[HYDRA-UMC-TOOL-CLI](https://github.com/JuanenRac/HYDRA-UMC-TOOL-CLI)** — CLI de flotte avec un vrai contrat de codes de sortie stable, un vrai client en direct de la propre API de HYDRA-UMC-SERVER.
- **[HYDRA-UMC-WATCH](https://github.com/JuanenRac/HYDRA-UMC-WATCH)** — application compagnon WearOS avec des motifs d'alerte haptique et un relais vocal vers le téléphone jumelé (pas encore exécutée sur une montre physique).
- **[URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK)** — firmware pour un rack de montage de cartes avec décodage réel d'ID d'outil et logique de préchauffage Smart Idle.
- **[URTC-VISION-TOOL](https://github.com/JuanenRac/URTC-VISION-TOOL)** — firmware plus un vrai compagnon de vision Python pour une tête d'outil d'inspection thermique/RGB.
- **[HYDRA-UMC-UPDATER](https://github.com/JuanenRac/HYDRA-UMC-UPDATER)** — outil administratif de bureau qui découvre, clone et met à jour chaque dépôt de cet écosystème.
- **[HYDRA-UMC-OS-REBUILDER](https://github.com/JuanenRac/HYDRA-UMC-OS-REBUILDER)** — outil de bureau Windows/Linux qui construit une image de la CM5 prête à graver, préchargée avec les versions les plus actuelles de l'écosystème, avec une configuration de premier démarrage Wi-Fi/utilisateur/SSH façon Raspberry Pi Imager.
- **[HYDRA-UMC-OPS-AGENT](https://github.com/JuanenRac/HYDRA-UMC-OPS-AGENT)** — coordinateur d'incidents de maintenance : un rôle edge à faible privilège collecte un instantané d'inventaire/santé assaini, un rôle control-plane le rend en lecture seule et demande à un fournisseur d'IA de suggérer un diagnostic - n'applique jamais de correctif ni ne déploie rien.
- **[HYDRA-UMC-DEV-SERVER](https://github.com/JuanenRac/HYDRA-UMC-DEV-SERVER)** — hôte de développement reproductible (Raspberry Pi 5 / CM5) qui héberge le code source de l'écosystème et exécute des tâches de compilation/test délimitées via une file d'attente durable ; un rôle de développement dédié, explicitement distinct d'un CM5 opérationnel.

## 📚 Documentation

Où lire la suite :

* [docs/BRIDGE_GUIDE.md](docs/BRIDGE_GUIDE.md) - périmètre, liaisons contrôleur, porte de broche, vue MTConnect, le port série unique, scripts
* [docs/CONTROLLER_EVIDENCE_BOUNDARY.md](docs/CONTROLLER_EVIDENCE_BOUNDARY.md) - ce qui compte comme preuve de sécurité réelle et ce que le bridge refuse de déduire
* [Base de sécurité de l'écosystème](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)
* [Modèle de menaces de l'écosystème](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)
* [Journal des modifications de ce dépôt](CHANGELOG.md)
* [Licence de ce dépôt](LICENSE.md)

## 🤝 Contribuer et communauté

* Avant une pull request, exécutez `HYDRA_UMC_CI=1 py -3 tools/ci_validate.py` (ou `HYDRA_UMC_CI=1 python3 tools/ci_validate.py`) : il doit afficher `CI_VALIDATION=PASS`. N'exécutez pas `build.sh` ni `build.bat` pour cette vérification ; compiler n'est pas vérifier.
* Les huit README sont écrits à partir d'une source unique dans HYDRA-UMC-DOCS ; ne les modifiez pas à la main. Changez la source et réécrivez-les avec `tools/make_readmes.py`.
* N'affirmez pas dans un README ce qui n'a pas tourné : écrivez « simulé » ou « non essayé sur matériel » quand c'est la vérité.
* Voir [CONTRIBUTING.md](CONTRIBUTING.md), le [code de conduite](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) et [SUPPORT.md](SUPPORT.md).

## 👤 AUTEUR

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LICENCE

GPL-3.0-or-later - [LICENSE](LICENSE).
