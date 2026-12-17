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
- [Les images, la dictée et la voix](#les-images-la-dictée-et-la-voix)
- [L'extraction par Docling](#lextraction-par-docling)
- [La recherche web par SearXNG](#la-recherche-web-par-searxng)
- [Des dossiers tenus à jour dans des bases de connaissances](#des-dossiers-tenus-à-jour-dans-des-bases-de-connaissances)
- [La base d'Open WebUI](#la-base-dopen-webui)
- [Vérifier après un déploiement](#vérifier-après-un-déploiement)
- [Importer une instance existante](#importer-une-instance-existante)

## Ce que le rôle déploie

| Service | Image | Interrupteur | Réseaux | Publié |
| --- | --- | --- | --- | --- |
| `open_webui` | `ghcr.io/open-webui/open-webui` | `Artificial_Intelligence_Open_WebUI_enabled` | interne, `Open_WebUI_PostgreSQL`, et `Web_search`, `Document_extraction` et `Knowledge_sync` quand leurs services sont là, réseau publié s'il y en a un | par le proxy inverse de l'appelant quand il donne un réseau publié, et aussi sur le port de l'hôte si `Artificial_Intelligence_host_ports_beside_reverse_proxy` le demande ; sinon sur le port `3000` de l'hôte (`Artificial_Intelligence_Open_WebUI_port_to_expose`) |
| `open_webui_postgres` | `postgres:18`, épinglé au majeur de son volume | le même qu'Open WebUI | `Open_WebUI_PostgreSQL` | jamais |
| `searxng` | `searxng/searxng` | `Artificial_Intelligence_SearXNG_enabled` | `Web_search`, `SearXNG_Valkey`, réseau publié s'il a un nom | sur le port `8888` de l'hôte (`Artificial_Intelligence_SearXNG_port_to_expose`) sans `Artificial_Intelligence_SearXNG_FQDN` ; avec, par le proxy inverse de l'appelant, et aussi sur ce port si `Artificial_Intelligence_host_ports_beside_reverse_proxy` le demande |
| `searxng_valkey` | `valkey/valkey` | le même que SearXNG | `SearXNG_Valkey` | jamais |
| `docling` | `ghcr.io/docling-project/docling-serve-cpu` | `Artificial_Intelligence_Docling_enabled` | `Document_extraction` | jamais |
| `open_webui_folder_sync` | `ghcr.io/open-webui/oikb` | `Artificial_Intelligence_Open_WebUI_folder_sync_folders` non vide, Open WebUI activé | `Knowledge_sync` | jamais |

Seul Open WebUI publie un port sur l'hôte, et seulement sans réseau publié, comme LibreChat. Les images flottent, sans tag,
sauf celle de son PostgreSQL : c'est une base, qu'un changement de majeur rendrait illisible, épinglée comme celle de
LiteLLM. Les autres ne tiennent seules aucune donnée de ce genre (celles d'Open WebUI sont dans son PostgreSQL, dans Qdrant
et dans son volume, et il migre lui-même sa base au démarrage ; oikb ne garde que la liste des fichiers qu'Open WebUI n'a
pas su traiter, qu'un redémarrage oublie et que le passage suivant renvoie).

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
        qdrant[("qdrant")]
        librechat["librechat"]
    end
    subgraph base["Open_WebUI_PostgreSQL"]
        open_webui_postgres[("open_webui_postgres")]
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
    subgraph synchro["Knowledge_sync"]
        folder_sync["open_webui_folder_sync<br/>(si des dossiers sont donnés)"]
    end

    proxy --> open_webui
    proxy -.->|"si Artificial_Intelligence_SearXNG_FQDN"| searxng
    open_webui -->|"chat, embeddings, rerank"| litellm
    open_webui -->|"sa base et son rôle"| open_webui_postgres
    open_webui -->|"vecteurs"| qdrant
    open_webui -->|"/v1/convert/file/async"| docling
    open_webui -->|"/search?format=json"| searxng
    librechat -->|"/search?format=json"| searxng
    dossier(["Des dossiers de l'hôte<br/>(lecture seule)"]) --> folder_sync
    folder_sync -->|"leurs fichiers, par la clé d'API d'un compte"| open_webui
    searxng -->|"limiteur"| valkey
    litellm --> fournisseurs(["Fournisseurs de modèles"])
    searxng --> web(["Moteurs de recherche"])
```

`open_webui` et `librechat` sont sur le réseau `Web_search` en plus du réseau interne ; `open_webui` est sur
`Document_extraction` et sur le réseau de son PostgreSQL aussi, que rien d'autre ne joint, et sur `Knowledge_sync` quand un dossier est synchronisé. SearXNG n'est pas sur le réseau interne, et aucun client de SearXNG n'atteint son Valkey :
`check_compose_template.py` tient chacun de ces réseaux à ses seuls membres.

## Les allumer

Les trois interrupteurs suffisent, au quickstart comme ailleurs : les secrets que l'appelant ne donne pas -- celui
d'Open WebUI, les deux mots de passe de son PostgreSQL, sa clé de la passerelle et celui de SearXNG -- sont générés une fois et rangés
avec les autres secrets générés (voir [« Les secrets générés »](VARIABLES.md#les-secrets-générés)), et sans réseau
publié Open WebUI s'ouvre sur `http://<hôte>:3000`. Les modèles par défaut demandent deux clés de fournisseur : celle de
Gemini (embedding, dictée et voix) et celle d'AxForge (reranking) ; le rôle s'arrête sur un message qui le dit plutôt que
de laisser chaque envoi de document ou chaque dictée échouer. Un appelant qui n'a que la clé Gemini, comme au quickstart,
ajoute `Artificial_Intelligence_Open_WebUI_reranking_model: false`.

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
Artificial_Intelligence_Open_WebUI_PostgreSQL_superuser_password: "{{ vault_Artificial_Intelligence_Open_WebUI_PostgreSQL_superuser_password }}"
Artificial_Intelligence_SearXNG_secret_key: "{{ vault_Artificial_Intelligence_SearXNG_secret_key }}"
```

Une clé de la passerelle donnée commence par `sk-`, tient au moins 16 caractères, aucun `;`, et diffère de la clé
maîtresse et de celle de l'agent ; le mot de passe de la base d'Open WebUI diffère de celui du superutilisateur de son
PostgreSQL. Les étiquettes du proxy
inverse sont un dictionnaire nom → valeur, écrit sur les conteneurs et sur le service Swarm : le rôle ne présuppose
aucun proxy. Open WebUI écoute sur le port `8080` du conteneur, SearXNG aussi.

## La clé d'Open WebUI et ce qu'elle peut appeler

Le rôle enregistre lui-même la clé dans LiteLLM, sous l'alias `<hôte> - Open WebUI`, comme celle de l'agent Claude Code, et la
remet à sa liste et à son alias à chaque passage (`tasks/gateway_virtual_key.yml`, partagé par les deux).

| Ce que la clé porte | Pourquoi |
| --- | --- |
| `Artificial_Intelligence_Open_WebUI_gateway_key_models`, par défaut la liste d'un compte LibreChat : `LLM`, `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Paid`, `Auto-Fiction`, `Fiction` | Open WebUI est une interface de discussion comme LibreChat, et la même liste lui donne le même menu : les modèles de texte, et les routeurs qu'un chat propose. `Auto-Code-Agent` reste à l'agent. `Auto-Fiction`, le routeur des modèles de jeu de rôle, est nommé avec son groupe `Fiction` : LiteLLM vérifie la clé avant chaque repli, et le routeur seul ne laisserait que sa tête. Il n'est pas dans la liste de la connexion privée, qui n'offre que des routeurs dont la tête est dans `Private-Data`. |
| Le modèle d'embedding, par son nom | Aucun groupe de la liste ne le contient, et un groupe entier (`Embeddings`) donnerait des modèles qu'Open WebUI n'appelle pas. |
| Le modèle de reranking, par son nom, quand il y en a un | Même raison. |
| Le modèle de transcription, par son nom, quand il y en a un | Même raison. |
| `Auto-Image` et le groupe `Images`, quand la génération d'images est câblée | LiteLLM vérifie la clé avant chaque repli : une clé qui ne tiendrait que le routeur verrait chaque membre après sa tête refusé. |
| `Auto-TTS` et le groupe `TTS`, quand la voix est câblée | Même raison. |

> [!WARNING]
> **Les groupes de données.** `LLM` mêle des fournisseurs `Private-Data` et `Public-Data-Only`, comme pour LibreChat :
> ce qui est dit dans une conversation peut partir chez un fournisseur qui en garde ou en apprend quelque chose. Les
> documents, eux, passent par l'embedding (et le reranker), et ceux-là sont tenus à `Private-Data` :
> `check_compose_template.py` refuse un défaut qui ne l'est pas. Une conversation sur un document sensible se fait avec
> un modèle de `Private-Data` choisi par son nom.

## Les embeddings et le reranking

| Réglage | Défaut | Ce qu'il fait |
| --- | --- | --- |
| `Artificial_Intelligence_Open_WebUI_embedding_model` | `gemini-embedding-2` | Gratuit, chez Gemini, qui est `Private-Data`, et le mieux noté au MTEB multilingue des embeddings `Private-Data` dont le quota encaisse une ingestion : 69,9 d'après Google (lu le 2026-12-06). Seul `qwen3-embedding-8b-ovh` le dépasse (70,58 d'après Qwen), et OVHcloud sans clé n'en sert que deux requêtes par minute. Appelé par son nom seul, comme toute entrée d'embedding : deux modèles ne donnent pas des vecteurs comparables. Le rôle exige la clé Gemini tant que c'est le défaut. En changer impose de réindexer chaque document. |
| `Artificial_Intelligence_Open_WebUI_reranking_model` | `bge-reranker-v2-m3-axforge` | Appelé par son nom, en `Private-Data` : ce sont des morceaux de documents, et `Auto-Rerank` mêle les deux groupes. Allume aussi la recherche hybride, la seule qu'Open WebUI réordonne. Le rôle exige la clé AxForge tant que c'est le défaut ; `false` ne réordonne rien. Le check tient un défaut à une entrée `rerank` en `Private-Data`. |

Open WebUI envoie les morceaux de document par lots de 32 (`RAG_EMBEDDING_BATCH_SIZE`) plutôt qu'un par requête : un
palier gratuit compte les requêtes.

<details>
<summary>Pourquoi ce reranker, et ce qui n'est pas établi</summary>

Le reranker externe d'Open WebUI poste `model`, `query`, `documents` et `top_n` à l'adresse donnée et lit `results`,
chacun avec `index` et `relevance_score` (`backend/open_webui/retrieval/models/external.py`) : c'est la forme de la route
`/v1/rerank` de LiteLLM, qu'il atteint donc sans adaptateur. Le seul reranker gratuit de la liste de modèles,
`nemotron-3-5-rerank-8b-free`, est d'OpenRouter, et LiteLLM refuse le reranking chez ce fournisseur : un appel répond
`Unsupported provider: openrouter` avant de partir (LiteLLM 1.110.2, essayé, et la même branche dans son code au
2026-11-29). Les rerankers que LiteLLM sait appeler sont `bge-reranker-v2-m3-axforge` (AxForge, `Private-Data`) et ceux
de Voyage AI (des quotas uniques, `Public-Data-Only`) : les morceaux envoyés sont des parties des documents qu'on
téléverse, donc le défaut est celui d'AxForge, appelé par son nom et non par `Auto-Rerank`. **Aucune page lue ne dit que
l'allocation gratuite d'AxForge couvre le reranking** : le premier envoi d'un document le dira, et `false` s'écrit en une
ligne.

</details>

## Les images, la dictée et la voix

Les quatre sont câblés par défaut quand Open WebUI est allumé, comme son embedding : chacun passe par la passerelle sous la
clé d'Open WebUI, et `false` à son réglage ne câble rien de ce genre.

| Genre | Variable | Défaut | Ce que le rôle écrit | Pourquoi ce modèle |
| --- | --- | --- | --- | --- |
| Images | `Artificial_Intelligence_Open_WebUI_image_model` · `..._image_size` | `Auto-Image` · `1024x1024` | `ENABLE_IMAGE_GENERATION`, `IMAGE_GENERATION_ENGINE=openai`, `IMAGES_OPENAI_API_BASE_URL`, `IMAGES_OPENAI_API_KEY`, `IMAGE_GENERATION_MODEL`, `IMAGE_SIZE` | Le routeur : c'est le nom que la passerelle donne à tous ses modèles d'image, et une invite d'image, à la différence d'un document, peut partir chez un fournisseur des deux groupes. `1024x1024` plutôt que le `512x512` d'Open WebUI, hérité de DALL-E ; aucun membre n'a été essayé à cette taille. |
| Retouche d'images | `Artificial_Intelligence_Open_WebUI_image_edit_model` | `Auto-Image-Edit` | `ENABLE_IMAGE_EDIT`, `IMAGE_EDIT_ENGINE=openai`, `IMAGES_EDIT_OPENAI_API_BASE_URL`, `IMAGES_EDIT_OPENAI_API_KEY`, `IMAGE_EDIT_MODEL` | Le routeur de la retouche : une image source et une consigne, sans masque. Une invite et une image à retoucher ne sont pas des documents, donc les membres en `Public-Data-Only` conviennent. Seule la formule gratuite de Vercel AI Gateway le sert : sans sa clé le routeur n'existe pas, et le rôle s'arrête en le disant tant que c'est le défaut (`false` laisse la retouche éteinte). Pas de taille écrite : `IMAGE_EDIT_SIZE` vide laisse celle de l'image source. |
| Transcription | `Artificial_Intelligence_Open_WebUI_transcription_model` | `gemini-3-5-transcribe` | `AUDIO_STT_ENGINE=openai`, `AUDIO_STT_OPENAI_API_BASE_URL`, `AUDIO_STT_OPENAI_API_KEY`, `AUDIO_STT_MODEL` | Par son nom : `Auto-STT` mêle Groq, en `Public-Data-Only`, à Gemini, et un enregistrement est ce que les gens disent. C'est la seule entrée de transcription à clé en `Private-Data`. Son entrée plafonne les requêtes par jour : au-delà, la passerelle répond une erreur jusqu'au lendemain. |
| Voix | `Artificial_Intelligence_Open_WebUI_speech_model` · `..._speech_voice` | `Auto-TTS` · `alloy` | `AUDIO_TTS_ENGINE=openai`, `AUDIO_TTS_OPENAI_API_BASE_URL`, `AUDIO_TTS_OPENAI_API_KEY`, `AUDIO_TTS_MODEL`, `AUDIO_TTS_VOICE` | Le routeur, parce que tous ses membres sont des modèles de Gemini en `Private-Data` (`check_compose_template.py` tient chaque membre de sa cascade à ce groupe) et que leurs limites gratuites sont assez basses pour qu'un modèle seul refuse vite. `alloy` est un nom d'OpenAI que LiteLLM traduit en voix de Gemini (`Kore`) : lu dans son code, pas essayé. |

Open WebUI tire les défauts de ces réglages de l'adresse d'OpenAI et de la clé qu'il y a, et non de la passerelle donnée à
`OPENAI_API_BASE_URL` (`backend/open_webui/config.py` réaffecte cette variable avant de les lire) : le rôle écrit donc
chaque adresse et chaque clé (`IMAGES_OPENAI_*`, `IMAGES_EDIT_OPENAI_*`, `AUDIO_STT_OPENAI_*`, `AUDIO_TTS_OPENAI_*`), comme pour les embeddings.
Pour la voix, Open WebUI convertit lui-même en MP3 ce que la passerelle répond selon l'en-tête `Content-Type`, et son code
nomme le PCM brut de Gemini TTS servi par LiteLLM (`backend/open_webui/routers/audio/__init__.py`, `transcode_audio_to_mp3`).

**Ce qu'Open WebUI a un réglage pour utiliser et que le rôle ne câble pas, avec la raison** (`backend/open_webui/config.py`, lu le 2026-12-03) :

| Genre | Réglage d'Open WebUI | Pourquoi pas |
| --- | --- | --- |
| Génération de vidéo | `ENABLE_VIDEO_GENERATION` | La passerelle ne sert aucun modèle de vidéo : sa liste n'en a pas. |
| Voix en temps réel | `AUDIO_REALTIME_*` | Open WebUI parle le protocole temps réel d'OpenAI sur une WebSocket ; les modèles temps réel de la passerelle sont appelés par leur nom, et aucun n'a été essayé avec lui. |
| OCR | `MISTRAL_OCR_*`, `DOCUMENT_INTELLIGENCE_*` | Docling extrait déjà les documents ; l'OCR de Mistral est payant. |
| Modération, décisions, extraction typée | aucun | Open WebUI n'a pas de réglage pour ces appels. |

> [!WARNING]
> **Une instance qui a déjà démarré garde ses réglages.** Ces variables n'amorcent que les clés qui manquent (voir
> [« Une variable du rôle contre un réglage enregistré »](#une-variable-du-rôle-contre-un-réglage-enregistré)), et les
> images y ajoutent un détail : Open WebUI range la génération d'images dans une **connexion** (`images.connections`),
> qu'il fabrique une seule fois à partir de ces réglages quand cette clé n'existe pas encore, et que le panneau
> d'administration modifie ensuite (`backend/open_webui/utils/images/connections.py`, `migrate_legacy_image_config`). Une
> instance importée ou déjà démarrée n'a donc ni la génération d'images, ni la dictée, ni la voix du rôle tant que ses
> lignes ne sont pas effacées ; ou bien on les règle dans le panneau (Réglages, Audio ; Réglages, Images), avec l'adresse
> `http://litellm:4000/v1` et la clé d'Open WebUI, dont la valeur est celle de `Artificial_Intelligence_Open_WebUI_virtual_key`.
> L'effacement des lignes et la reconstruction de la connexion n'ont pas été essayés ici.
>
> **La retouche d'images** suit la règle générale : ses réglages sont les clés `images.edit.*` (`backend/open_webui/config.py`, lu le 2026-12-03 au commit `926f826eaef6179c092a936eede6c7363e425975`). Avec `ENABLE_PERSISTENT_CONFIG=true`, une instance qui n'a jamais enregistré ces clés les reçoit des variables au prochain démarrage, mais une instance où on les a réglées dans le panneau garde ses valeurs : changer ensuite `Artificial_Intelligence_Open_WebUI_image_edit_model` n'y change rien sans le panneau ou sans effacer ces lignes. Cela n'a pas été essayé, et je n'ai pas lu si Open WebUI en tire aussi une connexion comme pour la génération d'images.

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

Open WebUI a son propre PostgreSQL, `open_webui_postgres`, avec son volume (`Open_WebUI_PostgreSQL_data`) et un réseau
qu'il ne partage qu'avec Open WebUI : jamais celui de LiteLLM. Un serveur partagé lierait les deux applications par le
majeur épinglé, les mises à jour, les pannes, la mémoire et les sauvegardes, et l'une ne se restaurerait plus sans
l'autre ; `check_compose_template.py` refuse un service de base de données qu'appellent deux applications.

Comme celui de LiteLLM, ce serveur a un superutilisateur (`Artificial_Intelligence_Open_WebUI_PostgreSQL_superuser`), et
Open WebUI s'y connecte sous un rôle à lui, `LOGIN` et propriétaire de sa base, rien d'autre. Le script d'initialisation
que la commande du service écrit crée ce rôle sur un volume vide, au premier démarrage : aucune tâche ne le crée ensuite,
et le rôle, la base et les mots de passe ne sont lus qu'à ce moment-là.

> [!NOTE]
> Une version du rôle rangeait cette base dans le PostgreSQL de LiteLLM. Redéployer donne à Open WebUI un serveur vide :
> [« Sortir la base d'Open WebUI du PostgreSQL de LiteLLM »](OPERATIONS.md#sortir-la-base-dopen-webui-du-postgresql-de-litellm)
> y recopie l'ancienne.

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
> du reranker, des modèles d'image, de retouche d'image, de transcription et de voix, de l'interrupteur de Docling et de celui de SearXNG, du
> nom publié, des clés d'API et de la seconde connexion.

| Variable du rôle | Ce qu'elle pose | Clé de la table `config` |
| --- | --- | --- |
| `Artificial_Intelligence_Open_WebUI_virtual_key` | `OPENAI_API_KEY`, `RAG_OPENAI_API_KEY`, `RAG_EXTERNAL_RERANKER_API_KEY`, `IMAGES_OPENAI_API_KEY`, `IMAGES_EDIT_OPENAI_API_KEY`, `AUDIO_STT_OPENAI_API_KEY`, `AUDIO_TTS_OPENAI_API_KEY` | `openai.api_keys`, `rag.openai.api_key`, `rag.external_reranker_api_key`, `image_generation.openai.api_key`, `images.edit.openai.api_key`, `audio.stt.openai.api_key`, `audio.tts.openai.api_key` |
| `Artificial_Intelligence_Open_WebUI_embedding_model` | `RAG_EMBEDDING_MODEL` | `rag.embedding_model` |
| `Artificial_Intelligence_Open_WebUI_reranking_model` | `ENABLE_RAG_HYBRID_SEARCH`, `RAG_RERANKING_ENGINE`, `RAG_RERANKING_MODEL`, `RAG_EXTERNAL_RERANKER_URL` | `rag.enable_hybrid_search`, `rag.reranking_engine`, `rag.reranking_model`, `rag.external_reranker_url` |
| `Artificial_Intelligence_Open_WebUI_image_model` · `..._image_size` | `ENABLE_IMAGE_GENERATION`, `IMAGE_GENERATION_ENGINE`, `IMAGE_GENERATION_MODEL`, `IMAGE_SIZE`, `IMAGES_OPENAI_API_BASE_URL` | `image_generation.enable`, `image_generation.engine`, `image_generation.model`, `image_generation.size`, `image_generation.openai.api_base_url`, puis la connexion `images.connections` qui en est tirée une fois |
| `Artificial_Intelligence_Open_WebUI_image_edit_model` | `ENABLE_IMAGE_EDIT`, `IMAGE_EDIT_ENGINE`, `IMAGE_EDIT_MODEL`, `IMAGES_EDIT_OPENAI_API_BASE_URL` | `images.edit.enable`, `images.edit.engine`, `images.edit.model`, `images.edit.openai.api_base_url` |
| `Artificial_Intelligence_Open_WebUI_transcription_model` | `AUDIO_STT_ENGINE`, `AUDIO_STT_MODEL`, `AUDIO_STT_OPENAI_API_BASE_URL` | `audio.stt.engine`, `audio.stt.model`, `audio.stt.openai.api_base_url` |
| `Artificial_Intelligence_Open_WebUI_speech_model` · `..._speech_voice` | `AUDIO_TTS_ENGINE`, `AUDIO_TTS_MODEL`, `AUDIO_TTS_VOICE`, `AUDIO_TTS_OPENAI_API_BASE_URL` | `audio.tts.engine`, `audio.tts.model`, `audio.tts.voice`, `audio.tts.openai.api_base_url` |
| `Artificial_Intelligence_Docling_enabled` | `CONTENT_EXTRACTION_ENGINE`, `DOCLING_SERVER_URL` | `rag.content_extraction_engine`, `rag.docling_server_url` |
| `Artificial_Intelligence_SearXNG_enabled` | `ENABLE_WEB_SEARCH`, `WEB_SEARCH_ENGINE`, `SEARXNG_QUERY_URL` | `web.search.enable`, `web.search.engine`, `web.search.searxng_query_url` |
| `Artificial_Intelligence_Open_WebUI_FQDN` | `WEBUI_URL` | `webui.url` |
| `Artificial_Intelligence_Open_WebUI_API_keys_enabled` | `ENABLE_API_KEYS` | `auth.enable_api_keys` |
| `Artificial_Intelligence_Open_WebUI_private_data_connection_enabled` · `..._private_data_virtual_key` · `..._private_data_routers` | `OPENAI_API_BASE_URLS`, `OPENAI_API_KEYS`, `OPENAI_API_CONFIGS` | `openai.api_base_urls`, `openai.api_keys`, `openai.api_configs` |

Les adresses de la passerelle (`openai.api_base_urls`, `rag.openai.api_base_url`) sont des clés comme les autres, qui
ne bougent pas tant que personne ne les change (`image_generation.openai.api_base_url`, `audio.stt.openai.api_base_url` et `audio.tts.openai.api_base_url` non plus). `VECTOR_DB`, `QDRANT_URI`, `QDRANT_API_KEY` et `DATABASE_URL` ne sont
jamais enregistrés : leurs variables valent toujours. Pour rendre une clé à sa variable, supprimer sa ligne puis
redémarrer Open WebUI, dont le démarrage l'écrit de nouveau depuis la variable ; par exemple, pour le modèle d'embedding, avec les noms du
rôle par défaut :

```bash
PILE=Artificial_Intelligence
POSTGRES=$(docker ps -q --filter "label=artificial_intelligence.stack=$PILE" --filter label=artificial_intelligence.service=open_webui_postgres)
docker exec "$POSTGRES" psql -U open_webui -d open_webui -c "DELETE FROM config WHERE key = 'rag.embedding_model'"
```

Le modèle d'embedding changé, chaque document est à réindexer (voir l'étape 7 de [l'import](OPERATIONS.md#importer-une-instance-open-webui-existante)).

## Des dossiers tenus à jour dans des bases de connaissances

Deux réglages facultatifs, éteints par défaut, qui vont ensemble et s'allument chacun seul :

| Réglage | Ce qu'il ajoute |
| --- | --- |
| `Artificial_Intelligence_Open_WebUI_folder_sync_folders` | Le service `open_webui_folder_sync`, qui tient chaque dossier de l'hôte donné à jour dans une base de connaissances d'Open WebUI |
| `Artificial_Intelligence_Open_WebUI_private_data_connection_enabled` | Une seconde connexion d'Open WebUI à la passerelle, dont les modèles `<routeur>-private` ne partent que chez des fournisseurs `Private-Data` |

### La synchronisation

`open_webui_folder_sync` fait tourner oikb, l'outil d'Open WebUI qui remplit une base de connaissances, en démon. Un
seul service sert tous les dossiers donnés, chacun monté en lecture seule sous `/sources/<nom>` et tenu dans sa propre
base. Au démarrage, puis à chaque intervalle (`15m` par défaut), oikb envoie à Open WebUI la liste des fichiers d'un
dossier avec leur somme de contrôle ; Open WebUI répond ce qui manque à la base ou y est dans une autre version, oikb
l'envoie, et retire de la base ce que le dossier n'a plus.

* **Ce qu'un modèle voit.** Les sous-dossiers deviennent des dossiers de la base, mais un morceau de document arrive au
  modèle avec le nom de son fichier seulement (`RAG_SOURCE_METADATA_KEYS=source`, que le rôle pose dans tous les cas,
  synchronisation ou non) : une information que seul le nom d'un dossier porte ne lui parvient pas.
* **Ce qui est laissé de côté.** Les fichiers cachés et les verrous d'Office (`~$...`), et les motifs que donne
  l'`exclude` d'un dossier, relatifs à ce dossier, où `*` traverse aussi les `/`.
* **Un seul compte lit tous les dossiers.** Le conteneur tourne sous `Artificial_Intelligence_Open_WebUI_folder_sync_user`
  (ou l'uid 1000 de l'image) : chaque dossier doit lui être lisible.
* **Ce qu'il atteint.** Open WebUI seul, sur `Knowledge_sync`, qui ne porte qu'eux deux ; aucun port publié. Sa sonde de
  santé interroge `/health/ready`, qui répond aussi pendant un passage.

oikb ne crée ni les bases ni la clé qui les ouvre : elles se font une fois, à la main, une base par dossier.

1. Déployer avec `Artificial_Intelligence_Open_WebUI_API_keys_enabled: true` (sur une instance déjà démarrée : voir la
   note ci-dessous).
2. Choisir le compte qui écrira dans les bases. Celui de l'administrateur crée sa clé sans autre réglage, mais cette clé
   ouvre tout ce qu'il peut faire. Un compte à part est plus étroit : le créer, lui donner la permission « API Keys » par
   un groupe du panneau d'administration, créer les bases depuis ce compte et les partager en lecture avec ceux qui
   s'en servent.
3. Depuis ce compte : **Réglages › Compte › Clés d'API** pour la clé, **Espace de travail › Connaissances** pour une
   base par dossier, dont l'identifiant est la fin de l'adresse, `/workspace/knowledge/<id>`.
4. Donner au rôle les dossiers, l'identifiant de la base de chacun et la clé, puis redéployer :

```yaml
Artificial_Intelligence_Open_WebUI_API_keys_enabled: true
Artificial_Intelligence_Open_WebUI_folder_sync_folders:
  - name: "Societe"                          # son point de montage, /sources/Societe
    host_path: "/chemin/absolu/du/dossier"
    knowledge_base_id: "<id de sa base>"
    exclude: ["Brouillons/*"]                # facultatif
  - name: "Maison"
    host_path: "/chemin/absolu/d/un/autre/dossier"
    knowledge_base_id: "<id de sa base>"
Artificial_Intelligence_Open_WebUI_folder_sync_API_key: "{{ vault_Artificial_Intelligence_Open_WebUI_folder_sync_API_key }}"
Artificial_Intelligence_Open_WebUI_folder_sync_user: "1001:1001"      # si l'uid 1000 ne lit pas les dossiers
```

Ajouter un dossier, c'est ajouter un élément à la liste et redéployer : le service est recréé avec un montage de plus.

### La seconde connexion, `Private-Data`

Allumée, elle ajoute à Open WebUI une connexion à la même passerelle, sous une clé que le rôle génère et enregistre sous
l'alias `<hôte> - Open WebUI Private-Data`. Elle n'affiche qu'un modèle par routeur de
`Artificial_Intelligence_Open_WebUI_private_data_routers`, `<routeur>-private`, et sa clé ne tient que le groupe
`Private-Data` et ces noms. `<routeur>-private` est un **jumeau privé** du routeur, un routeur à part entière : sa
cascade est celle du routeur réduite à ses membres `Private-Data`, dans son ordre et sous les mêmes clés, de sorte que
sa tête est `Private-Data` par construction, puis se replie sur le jumeau du routeur sur lequel son routeur se replie
(`Auto-Pro-private` sur `Auto-Flash-private`, celui-ci sur `Auto-Flash-Lite-private`), jamais sur un routeur public.
`generate_cascade_order.py` l'écrit à partir de la cascade du routeur
(voir [ROUTING.md](ROUTING.md)), et la clé ne tient aucun routeur public : LiteLLM vérifie la clé avant chaque repli,
mais pas sur la tête d'un routeur qu'elle nomme, si bien qu'un routeur public lui aurait ouvert sa tête quel que soit
son groupe.

> [!IMPORTANT]
> Seuls `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite` et `Auto-Code` ont un jumeau privé. Le rôle **refuse de déployer**
> quand la liste nomme un autre routeur, en le disant, et aussi quand, avec les clés de fournisseurs données, un jumeau
> n'est pas servi (aucun membre `Private-Data` ne l'est) ou que sa tête n'est pas une entrée `Private-Data`. Retirer ce
> routeur de la liste, ou donner une clé d'un fournisseur `Private-Data` qui en a un membre, lève le refus.

Avec la synchronisation, elle donne un modèle qui ne fait lire le dossier qu'à des fournisseurs `Private-Data` : dans
**Espace de travail › Modèles**, un modèle dont le modèle de base est `Auto-Pro-private` et à qui la base est
attachée. Les documents eux-mêmes passent par l'embedding et le reranker, déjà tenus à `Private-Data`.

> [!WARNING]
> **Sur une instance déjà démarrée, ces deux réglages n'arrivent pas seuls**, comme toute variable qu'Open WebUI
> enregistre ([ci-dessus](#une-variable-du-rôle-contre-un-réglage-enregistré)). Les clés d'API s'allument dans
> **Panneau d'administration › Réglages › Général**. La connexion s'ajoute dans **Panneau d'administration › Réglages ›
> Connexions** : l'adresse `http://litellm:4000/v1`, la clé (`sk-` suivi du contenu du fichier
> `Open_WebUI_private_data_virtual_key` des secrets générés, quand elle l'a été), aucun préfixe, et pour identifiants de
> modèles (**Model IDs**) `Auto-Pro-private`, `Auto-Flash-private`, `Auto-Flash-Lite-private` et `Auto-Code-private`,
> ceux de la liste par défaut. Ou bien supprimer les lignes `auth.enable_api_keys`, `openai.api_base_urls`,
> `openai.api_keys` et `openai.api_configs` de la table `config`, puis redémarrer Open WebUI : le démarrage les
> réécrit depuis les variables, ce qui remet aussi la liste des connexions à ce que le rôle dit.

## Vérifier après un déploiement

```bash
# Le nom du stack, celui du rôle par défaut.
PILE=Artificial_Intelligence
OPEN_WEBUI=$(docker ps -q --filter "label=artificial_intelligence.stack=$PILE" --filter label=artificial_intelligence.service=open_webui)
# 1. Les cinq services sont « (healthy) »
docker ps --format '{{.Names}} {{.Status}}' | grep -E 'open_webui|searxng|docling'
# 2. SearXNG répond en JSON à Open WebUI : 200
docker exec "$OPEN_WEBUI" curl -s -o /dev/null -w '%{http_code}\n' 'http://searxng:8080/search?q=test&format=json'
# 3. Docling est prêt : {"status":"ok"}
docker exec "$OPEN_WEBUI" curl -s http://docling:5001/ready; echo
```

Puis, dans le navigateur : envoyer un PDF dans une conversation et lui poser une question ; activer la recherche web
dans une autre. Dans les journaux de `litellm`, les appels portent la clé `<hôte> - Open WebUI` et le modèle d'embedding ; dans
ceux de `docling`, `POST /v1/convert/file/async` puis `Finished converting document`. Puis une image demandée dans une
conversation (appel à `Auto-Image` dans `litellm`), une dictée (`gemini-3-5-transcribe`) et une réponse lue à voix haute
(`Auto-TTS`), qui répondent chacune sous la clé `<hôte> - Open WebUI`.

## Importer une instance existante

La reprise d'une ancienne instance (sa base, ses fichiers, et la réindexation de ses documents) est décrite dans
[Exploitation](OPERATIONS.md#importer-une-instance-open-webui-existante).
