<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

# Les services du stack

[README](../README.md) · **Services** · [Variables](VARIABLES.md) · [Passerelle](GATEWAY.md) · [Routage](ROUTING.md) · [Fournisseurs](PROVIDERS.md) · [Catalogue](CATALOG.md) · [Veille](DRIFT.md) · [LibreChat](LIBRECHAT.md) · [Open WebUI](OPEN_WEBUI.md) · [Claude Code](CLAUDE_CODE.md) · [Exploitation](OPERATIONS.md)

> [!NOTE]
> Ce document décrit les services que rend `templates/Artificial_Intelligence.docker-compose.yml.j2`, leurs dépendances, leurs réseaux et les ports qu'ils publient. Il ne dit que ce que ce gabarit dit : la raison de chaque réglage est dans les commentaires du gabarit, et le sens de chaque variable dans `defaults/main.yml` et dans [les variables du rôle](VARIABLES.md#variables-du-rôle).

## Sommaire

- [Vue d'ensemble](#vue-densemble)
- [Le graphe des dépendances](#le-graphe-des-dépendances)
- [Les services](#les-services)
- [Les réseaux](#les-réseaux)
- [Les ports publiés](#les-ports-publiés)
- [Les volumes et les configurations](#les-volumes-et-les-configurations)
- [Qdrant -- déployé, pas encore rempli](#qdrant----déployé-pas-encore-rempli)

## Vue d'ensemble

Quinze services, dont neuf facultatifs : `claude_code`, rendu par défaut, que `Artificial_Intelligence_Claude_code_enabled: false` retire, `librechat` et `librechat_mongodb`, rendus par défaut, que `Artificial_Intelligence_LibreChat_enabled: false` retire ensemble, `open_webui` avec `open_webui_postgres`, `searxng` avec `searxng_valkey`, et `docling`, éteints par défaut et que leurs interrupteurs allument, et `open_webui_folder_sync`, rendu quand Open WebUI l'est et que des dossiers lui sont donnés (voir [Open WebUI](OPEN_WEBUI.md)). Les services de toujours rejoignent le même réseau interne ; SearXNG, son Valkey, Docling et le PostgreSQL d'Open WebUI n'y sont pas, et chacun des nouveaux réseaux ne porte que les services qui s'appellent. `librechat`, `librechat_mongodb`, `open_webui` et `open_webui_postgres` portent les étiquettes `artificial_intelligence.stack` et `artificial_intelligence.service`.

Chaque service de base de données (PostgreSQL, MongoDB, Redis, Valkey, Qdrant) sert une seule application : un serveur partagé lierait leurs majeurs, leurs mises à jour, leurs pannes, leur mémoire et leurs sauvegardes, et `check_compose_template.py` refuse une base qu'appellent deux applications.

<details>
<summary>Tableau : Service · Image · Rôle · Dépend de (`depends_on`) · Port publié · Volume nommé · Sonde de santé (15 lignes)</summary>

| Service | Image | Rôle | Dépend de (`depends_on`) | Port publié | Volume nommé | Sonde de santé |
| --- | --- | --- | --- | --- | --- | --- |
| `postgres` | `postgres:18` | La base de la passerelle : clés virtuelles, équipes, registre d'usage | aucun | aucun | oui | oui |
| `redis` | `redis` | L'état de refroidissement que les processus de la passerelle partagent | aucun | aucun | oui | oui |
| `litellm` | `ghcr.io/berriai/litellm` | La passerelle LLM : tout appel de modèle du parc passe par elle | `postgres`, `redis` | `4000` du conteneur | aucun | oui |
| `omniroute` | `diegosouzapw/omniroute:latest-web` | Le repli gratuit et sans clé de la passerelle | aucun | `20128` du conteneur | oui | oui |
| `egress_relay` | `nginx/nginx-unprivileged` | Le relais de sortie vers OVHcloud AI Endpoints (dont il retire l'en-tête `Authorization`), Kilo Gateway et OmniRoute, et vers les nœuds de sortie secondaires, chacun au plus une fois, après un refus pour quota | aucun | aucun | un `tmpfs` | oui |
| `qdrant` | `qdrant/qdrant:v1` | Le moteur vectoriel | aucun | `6333` du conteneur, pour son tableau de bord | oui | oui |
| `librechat` | `ghcr.io/danny-avila/librechat` | L'interface de discussion | `librechat_mongodb` | `3080` du conteneur | oui | oui |
| `librechat_mongodb` | `mongo:9` | La base de LibreChat | aucun | aucun | oui | oui |
| `claude_code` | `ghcr.io/dragnix-tigerblue77/claude-code-docker-container` | L'agent Claude Code (facultatif) | `litellm` | aucun | deux, ou un seul si le dossier de travail est un montage de l'appelant | aucune |
| `open_webui` | `ghcr.io/open-webui/open-webui` | Une seconde interface de discussion, avec documents et recherche web (facultatif, éteint par défaut) | `open_webui_postgres`, `litellm`, `qdrant`, et `docling`, `searxng` quand ils sont déployés | `8080` du conteneur sans réseau publié ; sinon par le proxy inverse de l'appelant | oui | oui |
| `open_webui_postgres` | `postgres:18` | La base d'Open WebUI : comptes, conversations, fichiers, réglages (déployé avec lui) | aucun | aucun | oui | oui |
| `searxng` | `searxng/searxng` | La recherche web d'Open WebUI et de LibreChat (facultatif, éteint par défaut) | `searxng_valkey` | `8080` du conteneur sans nom ; avec un, par le proxy inverse de l'appelant | oui | oui |
| `searxng_valkey` | `valkey/valkey` | Les compteurs du limiteur de SearXNG | aucun | aucun | aucun | oui |
| `docling` | `ghcr.io/docling-project/docling-serve-cpu` | L'extraction des documents d'Open WebUI (facultatif, éteint par défaut) | aucun | aucun | aucun | oui |
| `open_webui_folder_sync` | `ghcr.io/open-webui/oikb` | Tient chaque dossier de l'hôte donné à jour dans une base de connaissances d'Open WebUI (facultatif, éteint par défaut) | `open_webui` | aucun | aucun : les dossiers, en lecture seule | oui |

</details>

Les bases de données (`postgres`, `qdrant`, `librechat_mongodb`, et `open_webui_postgres` quand il est déployé) portent une étiquette d'image fixée à dessein ; les autres images flottent, sans étiquette, sauf `omniroute`, qui porte l'étiquette de variante `latest-web`. Les facultatifs flottent aussi.

## Le graphe des dépendances

Un trait plein est un `depends_on` du gabarit. Un trait pointillé est un appel que le service fait à un autre par son nom de service, d'après sa configuration : les variables d'environnement du gabarit (`DATABASE_URL`, `MONGO_URI`, `ANTHROPIC_BASE_URL`), `LiteLLM_config.yaml.j2` (`redis_host`, les `api_base` d'`egress_relay`) et `files/librechat/librechat.yaml` (`baseURL`). `qdrant` n'est appelé que par `open_webui`. Les services éteints par défaut sont dans [le câblage d'Open WebUI](OPEN_WEBUI.md#le-câblage) et ne sont pas repris ici.

```mermaid
flowchart LR
    subgraph interne["Réseau interne du stack"]
        claude_code["claude_code<br/>(facultatif)"]
        librechat["librechat"]
        librechat_mongodb[("librechat_mongodb")]
        litellm["litellm"]
        postgres[("postgres")]
        redis[("redis")]
        omniroute["omniroute"]
        egress_relay["egress_relay"]
        qdrant[("qdrant")]
    end

    claude_code --> litellm
    librechat --> librechat_mongodb
    litellm --> postgres
    litellm --> redis

    librechat -.-> litellm
    claude_code -.-> litellm
    litellm -.-> egress_relay
    egress_relay -.-> omniroute
    egress_relay -.-> sansclé(["OVHcloud AI Endpoints, Kilo Gateway"])
    egress_relay -.-> noeud(["Nœuds de sortie secondaires<br/>(facultatifs), chacun au plus une fois"])
    litellm -.-> fournisseurs(["Fournisseurs de modèles"])

    lan(["Le réseau local"]) --> litellm
    lan --> omniroute
    lan --> librechat
```

## Les services

### `postgres`

Le magasin de la passerelle. Image fixée au majeur avec lequel son volume a été initialisé (`postgres:18`), parce qu'un changement de majeur impose une sauvegarde et une restauration. LiteLLM n'en est pas le superutilisateur : il se connecte avec un rôle à lui, créé par un script d'initialisation que la commande du service écrit avant de lancer l'entrée de l'image. Il ne sert que LiteLLM : Open WebUI a le sien (voir [« La base d'Open WebUI »](OPEN_WEBUI.md#la-base-dopen-webui)). Aucun port publié ; le volume nommé est monté sur `/var/lib/postgresql`.

### `redis`

L'état de refroidissement que les processus de LiteLLM partagent. Ce n'est pas un cache de réponses. Mot de passe lu par `redis-cli` dans l'environnement, volume nommé sur `/data`, aucun port publié.

### `litellm`

La passerelle. Reçoit les clés des fournisseurs et la clé maîtresse, sa base par `DATABASE_URL` et le mot de passe de Redis par `REDIS_PASSWORD`. Lit son routage dans une configuration Docker montée sur `/app/config.yaml`. Dépend de `postgres` et de `redis`, en forme courte (une liste de noms) parce que la forme longue fait refuser le fichier entier à `docker stack deploy`. Publie `Artificial_Intelligence_LiteLLM_port_to_expose` vers le `4000` du conteneur, derrière lequel se trouvent l'API et `/ui`. Sonde de santé en Python sur `/health/liveliness`.

### `omniroute`

Le dernier recours gratuit et sans clé des cascades de la passerelle : aucune clé de fournisseur ne lui est connectée. Publie `Artificial_Intelligence_OmniRoute_port_to_expose` vers le `20128` du conteneur, pour son tableau de bord. Son stockage est un volume nommé monté sur `/app/data`. Sonde de santé en Node sur `/livez`.

### `egress_relay`

Un nginx qui ne tient ni secret ni état, par lequel passent les trois sources sans clé dont la limite gratuite est comptée par adresse publique, chacune sous un préfixe que nomme l'`api_base` de ses entrées : `http://egress_relay:8080/ovhcloud/v1` (il retire l'en-tête `Authorization`, qu'OVHcloud refuse), `http://egress_relay:8080/kilo/api/v1` et `http://egress_relay:8080/omniroute/v1`. Avec `Artificial_Intelligence_secondary_egresses`, il renvoie une requête refusée pour quota aux nœuds de sortie secondaires de la liste, chacun sur une machine avec sa propre adresse publique, par un groupe `upstream` qui les essaie chacun au plus une fois, dans un ordre qui tourne d'une requête à l'autre, en sautant un nœud injoignable, jusqu'au premier qui ne la refuse pas pour quota. Sa configuration, rendue depuis `templates/egress_relay.conf.j2`, est une configuration Docker montée sur `/etc/nginx/conf.d/default.conf`, son système de fichiers racine est en lecture seule et `/tmp` est un `tmpfs`. Aucun port publié, aucune étiquette de proxy inverse, aucun autre réseau. Sonde de santé : `curl` sur `/healthz`. Le détail est dans [`RELAIS_DE_SORTIE.md`](../RELAIS_DE_SORTIE.md).

### Le nœud de sortie secondaire

Avec `Artificial_Intelligence_secondary_egress_node: true`, le gabarit ne rend que `omniroute` et `egress_relay`, sous la pile `Artificial_Intelligence_secondary_egress_node_Docker_stack_name` : l'OmniRoute publie `Artificial_Intelligence_secondary_egress_OmniRoute_port` vers son `20128`, le relais `Artificial_Intelligence_secondary_egress_relay_port` vers son `8080`, sans emplacement OmniRoute et sans second essai à lui. Ces deux ports ne demandent aucune clé et ne s'ouvrent qu'à la machine du stack ; voir [`RELAIS_DE_SORTIE.md`](../RELAIS_DE_SORTIE.md#le-nœud-de-sortie-secondaire).

### `qdrant`

Le moteur vectoriel. Image fixée au majeur (`v1`), car les vecteurs ne vivent que dans son volume. Le gabarit ne déploie que le serveur : il ne crée aucune collection ; Open WebUI, quand il est déployé, crée les siennes, préfixées `open-webui`. Il publie `Artificial_Intelligence_Qdrant_port_to_expose` vers le `6333` du conteneur pour son tableau de bord (`/dashboard`), qui répond sur le port de son API REST : l'un et l'autre demandent la clé d'API, `Artificial_Intelligence_Qdrant_API_key`, que le tableau de bord demande une fois dans son propre formulaire. Quand l'appelant ne la donne pas, elle est dans le fichier `Qdrant_API_key` du dossier des secrets générés (`Artificial_Intelligence_generated_secrets_directory`). Sa sonde de santé est une commande `bash`, faute de `curl` et d'interpréteur (voir plus bas).

### `librechat`

L'interface de discussion, rendue par défaut et retirée avec sa base par `Artificial_Intelligence_LibreChat_enabled: false`. Sa configuration `files/librechat/librechat.yaml` est une configuration Docker montée sur `/app/librechat.yaml`, et son `baseURL` est `http://litellm:4000/v1`. Il joint sa base par `MONGO_URI` (`mongodb://librechat_mongodb:27017/LibreChat`) et dépend de `librechat_mongodb`. Les envois de fichiers sont dans un volume nommé monté sur `/app/uploads`, et les images qu'il écrit lui-même (collées, générées, avatars) dans un autre, monté sur `/app/client/public/images`. Publie `Artificial_Intelligence_LibreChat_port_to_expose` vers le `3080` du conteneur : en syntaxe courte, ou en `mode: host` quand `Artificial_Intelligence_LibreChat_publish_in_host_mode` est vrai. Quand SearXNG est déployé, il rejoint aussi le réseau de la recherche web et reçoit `SEARXNG_INSTANCE_URL`. Sonde de santé en Node sur `/health`.

### `librechat_mongodb`

La base de LibreChat, que LibreChat seul atteint, par le réseau interne. Image fixée au majeur (`mongo:9`), volume nommé monté sur `/data/db`, aucun port publié. Sonde de santé : `mongosh` envoie un `ping`.

### `claude_code`

L'agent Claude Code, rendu seulement si `Artificial_Intelligence_Claude_code_enabled` est vrai. Il passe par la passerelle : `ANTHROPIC_BASE_URL` vaut `http://litellm:4000`, les variables de modèle portent toutes le même alias, et il dépend de `litellm`. Son répertoire personnel entier est un volume nommé monté sur `/home/node` ; son dossier de travail `/workspace` est un second volume nommé, ou un montage que l'appelant désigne par `Artificial_Intelligence_Claude_code_workspace_directory`. Aucun port publié (on l'atteint par `docker exec`), aucun montage de `docker.sock`, aucune sonde de santé.

### `open_webui`, `open_webui_postgres`, `searxng`, `searxng_valkey`, `docling`, `open_webui_folder_sync`

Éteints par défaut, décrits dans [Open WebUI](OPEN_WEBUI.md) : ce qu'ils appellent, leurs réseaux, leurs réglages et
pourquoi.

## Les réseaux

| Réseau | Qui y est | Ce qu'il est |
| --- | --- | --- |
| `Artificial_Intelligence_internal_Docker_network_name` | Tous les services de toujours (`claude_code` seulement s'il est rendu), et `open_webui` | Interne au stack : créé et détruit avec lui, il permet à un service de ne publier aucun port |
| `Artificial_Intelligence_web_search_Docker_network_name` | `searxng`, `open_webui`, et `librechat` s'il est rendu, quand SearXNG est déployé | SearXNG et ses clients |
| `Artificial_Intelligence_SearXNG_Valkey_Docker_network_name` | `searxng`, `searxng_valkey` | SearXNG et son Valkey, et rien d'autre |
| `Artificial_Intelligence_document_extraction_Docker_network_name` | `docling`, `open_webui`, quand Docling est déployé | Docling et son seul client |
| `Artificial_Intelligence_Open_WebUI_PostgreSQL_Docker_network_name` | `open_webui_postgres`, `open_webui`, quand Open WebUI est déployé | Le PostgreSQL d'Open WebUI et son seul client |
| `Artificial_Intelligence_Open_WebUI_folder_sync_Docker_network_name` | `open_webui_folder_sync`, `open_webui`, quand des dossiers sont synchronisés | La synchronisation et le seul service qu'elle appelle |
| `Artificial_Intelligence_published_Docker_network_name` | `open_webui` quand l'appelant le donne, et `searxng` quand il a aussi un nom | Défini seulement si `Artificial_Intelligence_published_Docker_network_definition` est une chaîne. Il appartient à l'appelant, qui le crée et y attache son proxy inverse : le stack s'y accroche (`external: true`) |
| `Artificial_Intelligence_LiteLLM_clients_Docker_network_name` | `litellm` seul, quand l'appelant le donne | Le réseau de l'appelant où ses services d'autres stacks appellent la passerelle par son nom. Il appartient à l'appelant, qui le crée : le stack s'y accroche (`external: true`) |

Les services de toujours n'ont que le réseau interne ; un réseau de plus ne porte que des services qui s'appellent,
et `check_compose_template.py` tient chacun à ses membres.

## Les ports publiés

| Service | Port du conteneur | Port de l'hôte | Variable |
| --- | --- | --- | --- |
| `litellm` | `4000` | celui de la variable | `Artificial_Intelligence_LiteLLM_port_to_expose` |
| `omniroute` | `20128` | celui de la variable | `Artificial_Intelligence_OmniRoute_port_to_expose` |
| `librechat` | `3080` | celui de la variable, en `mode: host` si `Artificial_Intelligence_LibreChat_publish_in_host_mode` est vrai | `Artificial_Intelligence_LibreChat_port_to_expose`, `Artificial_Intelligence_LibreChat_publish_in_host_mode` |
| `open_webui` | `8080` | celui de la variable, **sans réseau publié** ; avec un, le proxy inverse de l'appelant le joint par ce réseau, et le port n'est publié aussi que si l'appelant le demande | `Artificial_Intelligence_Open_WebUI_port_to_expose`, `Artificial_Intelligence_host_ports_beside_reverse_proxy` |
| `qdrant` | `6333` | celui de la variable, pour son tableau de bord | `Artificial_Intelligence_Qdrant_port_to_expose` |
| `searxng` | `8080` | celui de la variable **sans nom** ; avec un, le proxy inverse de l'appelant le joint par le réseau publié, et le port n'est publié aussi que si l'appelant le demande | `Artificial_Intelligence_SearXNG_port_to_expose`, `Artificial_Intelligence_host_ports_beside_reverse_proxy` |

Chaque interface web et chaque tableau de bord du stack est ainsi joignable depuis le réseau local : sur un port de l'hôte, ou par le proxy inverse de l'appelant quand il le sert. Aucun autre service ne publie de port : `postgres`, `redis`, `egress_relay`, `librechat_mongodb` et `claude_code` ne se joignent que par le réseau interne, `open_webui_postgres` que par le sien, sous le nom de leur service, et `docling` que par le réseau qu'il partage avec Open WebUI : son interface de démonstration reste éteinte, puisqu'elle n'a pas de clé et envoie un document à un service tiers par son bouton « Open in viewer ».

## Les volumes et les configurations

<details>
<summary>Tableau : Nature · Nom (variable) · Monté par (16 lignes)</summary>

| Nature | Nom (variable) | Monté par |
| --- | --- | --- |
| Volume | `Artificial_Intelligence_PostgreSQL_data_Docker_volume_name` | `postgres` |
| Volume | `Artificial_Intelligence_Redis_data_Docker_volume_name` | `redis` |
| Volume | `Artificial_Intelligence_OmniRoute_data_Docker_volume_name` | `omniroute` |
| Volume | `Artificial_Intelligence_Qdrant_data_Docker_volume_name` | `qdrant` |
| Volume | `Artificial_Intelligence_LibreChat_uploads_Docker_volume_name` | `librechat`, s'il est rendu |
| Volume | `Artificial_Intelligence_LibreChat_images_Docker_volume_name` | `librechat`, s'il est rendu |
| Volume | `Artificial_Intelligence_MongoDB_LibreChat_data_Docker_volume_name` | `librechat_mongodb`, s'il est rendu |
| Volume | `Artificial_Intelligence_Claude_code_home_Docker_volume_name` | `claude_code` |
| Volume | `Artificial_Intelligence_Claude_code_workspace_Docker_volume_name` | `claude_code`, sauf si l'appelant donne un dossier de travail |
| Configuration | `Artificial_Intelligence_LiteLLM_config_Docker_name` | `litellm`, sur `/app/config.yaml` |
| Configuration | `Artificial_Intelligence_LibreChat_config_Docker_name` | `librechat`, sur `/app/librechat.yaml`, s'il est rendu |
| Configuration | `Artificial_Intelligence_egress_relay_config_Docker_name` | `egress_relay`, sur `/etc/nginx/conf.d/default.conf` |
| Volume | `Artificial_Intelligence_Open_WebUI_data_Docker_volume_name` | `open_webui`, sur `/app/backend/data` |
| Volume | `Artificial_Intelligence_Open_WebUI_PostgreSQL_data_Docker_volume_name` | `open_webui_postgres`, sur `/var/lib/postgresql` |
| Volume | `Artificial_Intelligence_SearXNG_cache_Docker_volume_name` | `searxng`, sur `/var/cache/searxng` |
| Configuration | `Artificial_Intelligence_SearXNG_settings_Docker_name` | `searxng`, sur `/etc/searxng/settings.yml` |
| Configuration | `Artificial_Intelligence_SearXNG_limiter_Docker_name` | `searxng`, sur `/etc/searxng/limiter.toml` |

</details>

Chaque configuration porte dans son nom la somme de contrôle de son contenu : un fichier modifié est un nouveau nom, ce qui fait recréer le conteneur par Compose et mettre le service à jour par Swarm.

[Retour au README](../README.md)

## Qdrant -- déployé, pas encore rempli

> [!NOTE]
> **Périmètre volontairement partiel.** Le rôle déploie le serveur ; il ne crée aucune collection. Les créer
> demande une dimension de vecteur, et cette dimension dépend du modèle d'embedding -- en créer une à l'avance
> serait deviner, exactement le genre de désalignement silencieux qu'il faut éviter. Open WebUI, quand il est
> déployé, crée les siennes au premier document, à la dimension de son modèle d'embedding.

**La sonde est une commande `bash`, faute de `curl` et d'interpréteur.** L'image officielle n'embarque aucun des deux, mais c'est une Debian slim : `bash` y est, et son `/dev/tcp` ouvre la connexion. La commande envoie un `GET /readyz` sur `127.0.0.1:6333` et n'est vraie que sur un `200`, c'est-à-dire quand tous les fragments sont prêts. `/readyz` répond sans clé d'API, même quand `Artificial_Intelligence_Qdrant_API_key` est posée : la clé n'apparaît donc pas dans la sonde, ni dans `docker inspect`.
