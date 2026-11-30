<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

# Open WebUI : documents, recherche web et extraction

[README](../README.md) · [Services](SERVICES.md) · [Variables](VARIABLES.md) · [Passerelle](GATEWAY.md) · [Routage](ROUTING.md) · [Fournisseurs](PROVIDERS.md) · [Catalogue](CATALOG.md) · [Veille](DRIFT.md) · [LibreChat](LIBRECHAT.md) · **Open WebUI** · [Claude Code](CLAUDE_CODE.md) · [Exploitation](OPERATIONS.md)

> [!NOTE]
> Trois services facultatifs, éteints par défaut : **Open WebUI**, une seconde interface de discussion qui sait lire des
> documents et chercher sur le web ; **SearXNG** et son **Valkey**, la recherche web d'Open WebUI et de LibreChat ;
> **Docling**, qui tire le texte, la mise en page et les tableaux des documents donnés à Open WebUI. Tout appel de
> modèle passe par la passerelle, sous une clé virtuelle à Open WebUI. Le sens de chaque variable est dans
> `defaults/main.yml` et dans [les variables du rôle](VARIABLES.md#variables-du-rôle).

## Sommaire

- [Ce que le rôle déploie](#ce-que-le-rôle-déploie)
- [Le câblage](#le-câblage)
- [Les allumer](#les-allumer)
- [La clé d'Open WebUI et ce qu'elle peut appeler](#la-clé-dopen-webui-et-ce-quelle-peut-appeler)
- [Les embeddings et le reranking](#les-embeddings-et-le-reranking)
- [L'extraction par Docling](#lextraction-par-docling)
- [La recherche web par SearXNG](#la-recherche-web-par-searxng)
- [La base d'Open WebUI](#la-base-dopen-webui)
- [Vérifier après un déploiement](#vérifier-après-un-déploiement)
- [Importer une instance existante](#importer-une-instance-existante)

## Ce que le rôle déploie

| Service | Image | Interrupteur | Réseaux | Publié |
| --- | --- | --- | --- | --- |
| `open_webui` | `ghcr.io/open-webui/open-webui` | `Artificial_Intelligence_Open_WebUI_enabled` | interne, `Web_search` et `Document_extraction` quand leurs services sont là, réseau publié s'il y en a un | par le proxy inverse de l'appelant quand il donne un réseau publié ; sinon sur le port `3000` de l'hôte (`Artificial_Intelligence_Open_WebUI_port_to_expose`) |
| `searxng` | `searxng/searxng` | `Artificial_Intelligence_SearXNG_enabled` | `Web_search`, `SearXNG_Valkey`, réseau publié s'il a un nom | seulement si `Artificial_Intelligence_SearXNG_FQDN` est donné |
| `searxng_valkey` | `valkey/valkey` | le même que SearXNG | `SearXNG_Valkey` | jamais |
| `docling` | `ghcr.io/docling-project/docling-serve-cpu` | `Artificial_Intelligence_Docling_enabled` | `Document_extraction` | jamais |

Seul Open WebUI publie un port sur l'hôte, et seulement sans réseau publié, comme LibreChat. Les quatre images flottent, sans tag : aucune ne tient seule des données qu'un
changement de majeur rendrait illisibles (celles d'Open WebUI sont dans PostgreSQL, dans Qdrant et dans son volume, et il
migre lui-même sa base au démarrage).

> [!IMPORTANT]
> **Éteints par défaut, tous les trois**, et `defaults/main.yml` dit pourquoi : chacun demande ce que l'appelant doit
> décider ou fournir -- un nom servi par son proxy inverse, des secrets, plusieurs gigaoctets d'images (environ 6,5 Go
> pour Open WebUI, 8 pour Docling) --, et LibreChat est déjà l'interface de discussion du stack. Éteints, le fichier rendu
> est celui que le stack avait sans eux.

## Le câblage

Un trait plein est un appel par le nom du service ; chaque boîte grise est un réseau, et un service ne joint que ceux des
services qu'il appelle.

```mermaid
flowchart LR
    proxy(["Proxy inverse de l'appelant<br/>(réseau publié)"])
    subgraph interne["Réseau interne"]
        open_webui["open_webui"]
        litellm["litellm"]
        postgres[("postgres")]
        qdrant[("qdrant")]
        librechat["librechat"]
    end
    subgraph recherche["Web_search"]
        searxng["searxng"]
    end
    subgraph cache["SearXNG_Valkey"]
        valkey[("searxng_valkey")]
    end
    subgraph extraction["Document_extraction"]
        docling["docling"]
    end

    proxy --> open_webui
    proxy -.->|"si Artificial_Intelligence_SearXNG_FQDN"| searxng
    open_webui -->|"chat, embeddings, rerank"| litellm
    open_webui -->|"sa base et son rôle"| postgres
    open_webui -->|"vecteurs"| qdrant
    open_webui -->|"/v1/convert/file/async"| docling
    open_webui -->|"/search?format=json"| searxng
    librechat -->|"/search?format=json"| searxng
    searxng -->|"limiteur"| valkey
    litellm --> fournisseurs(["Fournisseurs de modèles"])
    searxng --> web(["Moteurs de recherche"])
```

`open_webui` et `librechat` sont sur le réseau `Web_search` en plus du réseau interne ; `open_webui` est sur
`Document_extraction` aussi. SearXNG n'est pas sur le réseau interne, et aucun client de SearXNG n'atteint son Valkey :
`check_compose_template.py` tient chacun de ces réseaux à ses seuls membres.

## Les allumer

Les trois interrupteurs suffisent, au quickstart comme ailleurs : les secrets que l'appelant ne donne pas -- celui
d'Open WebUI, le mot de passe de sa base, sa clé de la passerelle et celui de SearXNG -- sont générés une fois et rangés
avec les autres secrets générés (voir [« Les secrets générés »](VARIABLES.md#les-secrets-générés)), et sans réseau
publié Open WebUI s'ouvre sur `http://<hôte>:3000`. Le modèle d'embedding par défaut demande la clé Gemini.

```yaml
Artificial_Intelligence_Open_WebUI_enabled: true
Artificial_Intelligence_SearXNG_enabled: true
Artificial_Intelligence_Docling_enabled: true
```

Derrière un proxy inverse, l'appelant ajoute son réseau publié, le nom servi et les étiquettes, et peut donner ses
secrets depuis son vault plutôt que de les laisser générer :

```yaml
Artificial_Intelligence_published_Docker_network_name: "{{ DMZ_Docker_network_name }}"
Artificial_Intelligence_published_Docker_network_definition: "{{ DMZ_Docker_network_definition }}"
Artificial_Intelligence_Open_WebUI_FQDN: "{{ Open_WebUI_FQDN }}"
Artificial_Intelligence_Open_WebUI_reverse_proxy_labels: "{{ Open_WebUI_reverse_proxy_labels }}"
Artificial_Intelligence_SearXNG_FQDN: "{{ SearXNG_FQDN }}"                # facultatif
Artificial_Intelligence_Open_WebUI_secret_key: "{{ vault_Artificial_Intelligence_Open_WebUI_secret_key }}"
Artificial_Intelligence_Open_WebUI_virtual_key: "{{ vault_Artificial_Intelligence_Open_WebUI_virtual_key }}"
Artificial_Intelligence_Open_WebUI_PostgreSQL_password: "{{ vault_Artificial_Intelligence_Open_WebUI_PostgreSQL_password }}"
Artificial_Intelligence_SearXNG_secret_key: "{{ vault_Artificial_Intelligence_SearXNG_secret_key }}"
```

Une clé de la passerelle donnée commence par `sk-`, tient au moins 16 caractères, aucun `;`, et diffère de la clé
maîtresse et de celle de l'agent ; un mot de passe de base donné diffère des deux de PostgreSQL. Les étiquettes du proxy
inverse sont un dictionnaire nom → valeur, écrit sur les conteneurs et sur le service Swarm : le rôle ne présuppose
aucun proxy. Open WebUI écoute sur le port `8080` du conteneur, SearXNG aussi.

## La clé d'Open WebUI et ce qu'elle peut appeler

Le rôle enregistre lui-même la clé dans LiteLLM, sous l'alias `open_webui`, comme celle de l'agent Claude Code, et la
remet à sa liste à chaque passage (`tasks/gateway_virtual_key.yml`, partagé par les deux).

| Ce que la clé porte | Pourquoi |
| --- | --- |
| `Artificial_Intelligence_Open_WebUI_gateway_key_models`, par défaut la liste d'un compte LibreChat : `LLM`, `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Paid` | Open WebUI est une interface de discussion comme LibreChat, et la même liste lui donne le même menu : les modèles de texte, et les routeurs qu'un chat propose. `Auto-Claude-Code` reste à l'agent, `Fiction` et `Auto-Fiction` à qui les demande. |
| Le modèle d'embedding, par son nom | Aucun groupe de la liste ne le contient, et un groupe entier (`Embeddings`) donnerait des modèles qu'Open WebUI n'appelle pas. |
| Le modèle de reranking, par son nom, quand il y en a un | Même raison. |

> [!WARNING]
> **Les groupes de données.** `LLM` mêle des fournisseurs `Private-Data` et `Public-Data-Only`, comme pour LibreChat :
> ce qui est dit dans une conversation peut partir chez un fournisseur qui en garde ou en apprend quelque chose. Les
> documents, eux, passent par l'embedding (et le reranker), et ceux-là sont tenus à `Private-Data` :
> `check_compose_template.py` refuse un défaut qui ne l'est pas. Une conversation sur un document sensible se fait avec
> un modèle de `Private-Data` choisi par son nom.

## Les embeddings et le reranking

| Réglage | Défaut | Ce qu'il fait |
| --- | --- | --- |
| `Artificial_Intelligence_Open_WebUI_embedding_model` | `gemini-embedding-001-gemini` | Gratuit, sans fin annoncée avant 2028, chez Gemini, qui est `Private-Data`. Appelé par son nom seul, comme toute entrée d'embedding : deux modèles ne donnent pas des vecteurs comparables. Le rôle exige la clé Gemini tant que c'est le défaut. En changer impose de réindexer chaque document. |
| `Artificial_Intelligence_Open_WebUI_reranking_model` | `false` | Aucun reranking. Une entrée `rerank` donnée allume aussi la recherche hybride, la seule qu'Open WebUI réordonne. |

Open WebUI envoie les morceaux de document par lots de 32 (`RAG_EMBEDDING_BATCH_SIZE`) plutôt qu'un par requête : un
palier gratuit compte les requêtes.

<details>
<summary>Pourquoi aucun reranker par défaut</summary>

Le reranker externe d'Open WebUI poste `model`, `query`, `documents` et `top_n` à l'adresse donnée et lit `results`,
chacun avec `index` et `relevance_score` (`backend/open_webui/retrieval/models/external.py`) : c'est la forme de la route
`/v1/rerank` de LiteLLM, qu'il atteint donc sans adaptateur. Mais le seul reranker gratuit de la liste de modèles,
`nemotron-3-5-rerank-8b-free`, est d'OpenRouter, et LiteLLM refuse le reranking chez ce fournisseur : un appel répond
`Unsupported provider: openrouter` avant de partir (LiteLLM 1.110.2, essayé, et la même branche dans son code au
2026-11-29). Les rerankers que LiteLLM sait appeler sont `bge-reranker-v2-m3-axforge` (AxForge, `Private-Data`, dans une
allocation mensuelle dont aucune page lue ne dit qu'elle couvre le reranking) et ceux de Voyage AI (des quotas uniques,
`Public-Data-Only`). Le défaut ne dépend donc d'aucun fournisseur de plus ; un appelant qui a la clé d'AxForge donne
`bge-reranker-v2-m3-axforge`.

</details>

## L'extraction par Docling

Quand Docling est déployé, Open WebUI lui confie chaque document qui n'est pas du texte brut
(`CONTENT_EXTRACTION_ENGINE=docling`). Sans lui, Open WebUI garde ses propres lecteurs.

| Réglage | Valeur | Pourquoi |
| --- | --- | --- |
| La route qu'Open WebUI appelle | `/v1/convert/file/async`, puis il interroge l'état toutes les deux secondes, sans limite de temps | Lu dans `backend/open_webui/retrieval/loaders/main.py` : la durée d'une conversion n'est bornée que par Docling. |
| `DOCLING_SERVE_MAX_DOCUMENT_TIMEOUT` | sept jours, le défaut, laissé tel quel | La limite d'une conversion asynchrone. |
| `DOCLING_SERVE_MAX_SYNC_WAIT` | `1800` (deux minutes par défaut) | L'attente d'un appelant de la route **synchrone**. Sept pages ont pris plus de deux minutes sur processeur ; une demi-heure laisse de la marge pour un document dix fois plus long. |
| `DOCLING_SERVE_ENABLE_CALLBACKS` | `false` | Rien ici ne demande à être rappelé, et un serveur qui appelle l'adresse que nomme une requête est une porte de plus vers ses réseaux. |

La sonde de santé interroge `/ready`, qui ne répond qu'une fois les modèles chargés : une quinzaine de secondes sur
quatre cœurs, mesuré, et une fenêtre de trois minutes pour une machine plus lente.

## La recherche web par SearXNG

| Point | Ce qui est fait |
| --- | --- |
| Le format | `settings.yml` (copié de `files/searxng/`) ajoute `json` à `html` : Open WebUI et LibreChat le demandent. |
| Le secret | `SEARXNG_SECRET`, lu à la place de `server.secret_key` : le fichier ne tient aucun secret. |
| Le limiteur | Allumé, avec ses compteurs dans Valkey. `limiter.toml` laisse passer les réseaux privés, d'où viennent Open WebUI, LibreChat et le proxy inverse, et lit derrière un proxy privé l'adresse du client dans `X-Forwarded-For` : ce qu'il reste à juger est une adresse d'Internet. |
| Valkey | Un cache, sans volume ni mot de passe : aucun autre conteneur ne l'atteint. |
| L'écoute | `GRANIAN_HOST=0.0.0.0` : l'image écoute par défaut sur `::`, ce qui échoue (`Address family not supported by protocol`) sur une machine sans IPv6. |
| Open WebUI | `ENABLE_WEB_SEARCH`, `WEB_SEARCH_ENGINE=searxng`, `SEARXNG_QUERY_URL=http://searxng:8080/search`, 3 résultats, 10 requêtes en parallèle, comme l'ancien stack. |

> [!NOTE]
> **LibreChat sait utiliser SearXNG comme fournisseur de recherche** (`searchProvider: searxng` dans son schéma, lu dans
> `packages/data-provider/src/config.ts`). Le rôle lui donne `SEARXNG_INSTANCE_URL`, la variable qu'il lit par défaut,
> et `librechat.yaml` exempte `searxng:8080` de sa protection contre les adresses privées (`webSearch.allowedAddresses`,
> sans laquelle il refuse l'instance). Mais sa recherche web exige aussi un **extracteur de pages** (Firecrawl, Serper,
> Tavily ou Keenable, `packages/data-schemas/src/app/web.ts`), et le stack n'en déploie aucun : chaque compte LibreChat en
> choisit un dans la fenêtre de la recherche web avant qu'elle réponde. Keenable fonctionne sans clé, et lui envoie
> alors les adresses des pages trouvées.

Les moteurs Wikipédia et Wikidata de SearXNG demandent une adresse de contact (`SEARXNG_CONTACT_URL`) que le rôle ne
donne pas : ils restent désactivés.

## La base d'Open WebUI

Open WebUI a son rôle et sa base dans le PostgreSQL du stack, `LOGIN` et propriétaire de sa base, rien d'autre, comme
LiteLLM, et `PUBLIC` n'a aucun droit sur sa base.

| Cas | Ce qui crée le rôle et la base |
| --- | --- |
| Volume vide | Le second script d'initialisation que la commande de `postgres` écrit, `20_Open_WebUI_database.sql`. |
| Volume qui existait avant | La tâche « Create Open WebUI's role and database where they are missing », qui exécute le même fichier par `docker exec`, en superutilisateur, sur la socket du conteneur. Le fichier vérifie avant de créer : sur un volume qui a déjà les deux, il ne change rien. Comme les comptes LibreChat, la tâche ne trouve le conteneur que sur le nœud qui la joue. |

Deux réglages d'Open WebUI sont fixés par le rôle :

* `ENABLE_PERSISTENT_CONFIG=true`, écrit pour que le défaut de l'image n'en décide pas : un réglage changé depuis le
  panneau d'administration survit aux redémarrages. Voir juste en dessous ce que cela coûte aux variables du rôle.
* `ENABLE_SIGNUP=false` : sur une base vide, **le premier compte créé devient administrateur** quoi qu'il en soit (lu dans
  `backend/open_webui/routers/auths.py`) ; ouvrir l'adresse dès le premier déploiement pour le créer. Les autres comptes
  sont créés par l'administrateur.

### Une variable du rôle contre un réglage enregistré

Open WebUI range ses réglages dans la table `config` de sa base, une ligne par clé (`backend/open_webui/models/config.py`).
Une valeur que le rôle lui donne par une variable d'environnement ne fait que **l'amorcer** : chaque démarrage écrit
dans la table les clés qui lui manquent, depuis les variables (`seed_defaults`), puis c'est la table qui fait foi. Le
premier démarrage sur une base vide écrit donc toutes les clés, un changement fait dans le panneau d'administration
remplace la ligne, et une base importée apporte les siennes.

> [!WARNING]
> **Changer plus tard l'une de ces variables n'atteint une instance en service que par le panneau d'administration, ou
> après avoir supprimé la ligne enregistrée de sa clé.** C'est le cas de la clé de la passerelle, du modèle d'embedding,
> du reranker, de l'interrupteur de Docling et de celui de SearXNG, et du nom publié.

| Variable du rôle | Ce qu'elle pose | Clé de la table `config` |
| --- | --- | --- |
| `Artificial_Intelligence_Open_WebUI_virtual_key` | `OPENAI_API_KEY`, `RAG_OPENAI_API_KEY`, `RAG_EXTERNAL_RERANKER_API_KEY` | `openai.api_keys`, `rag.openai.api_key`, `rag.external_reranker_api_key` |
| `Artificial_Intelligence_Open_WebUI_embedding_model` | `RAG_EMBEDDING_MODEL` | `rag.embedding_model` |
| `Artificial_Intelligence_Open_WebUI_reranking_model` | `ENABLE_RAG_HYBRID_SEARCH`, `RAG_RERANKING_ENGINE`, `RAG_RERANKING_MODEL`, `RAG_EXTERNAL_RERANKER_URL` | `rag.enable_hybrid_search`, `rag.reranking_engine`, `rag.reranking_model`, `rag.external_reranker_url` |
| `Artificial_Intelligence_Docling_enabled` | `CONTENT_EXTRACTION_ENGINE`, `DOCLING_SERVER_URL` | `rag.content_extraction_engine`, `rag.docling_server_url` |
| `Artificial_Intelligence_SearXNG_enabled` | `ENABLE_WEB_SEARCH`, `WEB_SEARCH_ENGINE`, `SEARXNG_QUERY_URL` | `web.search.enable`, `web.search.engine`, `web.search.searxng_query_url` |
| `Artificial_Intelligence_Open_WebUI_FQDN` | `WEBUI_URL` | `webui.url` |

Les adresses de la passerelle (`openai.api_base_urls`, `rag.openai.api_base_url`) sont des clés comme les autres, qui
ne bougent pas tant que personne ne les change. `VECTOR_DB`, `QDRANT_URI`, `QDRANT_API_KEY` et `DATABASE_URL` ne sont
jamais enregistrés : leurs variables valent toujours. Pour rendre une clé à sa variable, supprimer sa ligne puis
redémarrer Open WebUI, dont le démarrage l'écrit de nouveau depuis la variable ; par exemple, pour le modèle d'embedding, avec les noms du
rôle par défaut :

```bash
PILE=Artificial_Intelligence
POSTGRES=$(docker ps -q --filter "label=artificial_intelligence.stack=$PILE" --filter label=artificial_intelligence.service=postgres)
docker exec "$POSTGRES" psql -U open_webui -d open_webui -c "DELETE FROM config WHERE key = 'rag.embedding_model'"
```

Le modèle d'embedding changé, chaque document est à réindexer (voir l'étape 7 de [l'import](OPERATIONS.md#importer-une-instance-open-webui-existante)).

## Vérifier après un déploiement

```bash
# Le nom du stack, celui du rôle par défaut.
PILE=Artificial_Intelligence
OPEN_WEBUI=$(docker ps -q --filter "label=artificial_intelligence.stack=$PILE" --filter label=artificial_intelligence.service=open_webui)
# 1. Les quatre services sont « (healthy) »
docker ps --format '{{.Names}} {{.Status}}' | grep -E 'open_webui|searxng|docling'
# 2. SearXNG répond en JSON à Open WebUI : 200
docker exec "$OPEN_WEBUI" curl -s -o /dev/null -w '%{http_code}\n' 'http://searxng:8080/search?q=test&format=json'
# 3. Docling est prêt : {"status":"ok"}
docker exec "$OPEN_WEBUI" curl -s http://docling:5001/ready; echo
```

Puis, dans le navigateur : envoyer un PDF dans une conversation et lui poser une question ; activer la recherche web
dans une autre. Dans les journaux de `litellm`, les appels portent la clé `open_webui` et le modèle d'embedding ; dans
ceux de `docling`, `POST /v1/convert/file/async` puis `Finished converting document`.

## Importer une instance existante

La reprise d'une ancienne instance (sa base, ses fichiers, et la réindexation de ses documents) est décrite dans
[Exploitation](OPERATIONS.md#importer-une-instance-open-webui-existante).
