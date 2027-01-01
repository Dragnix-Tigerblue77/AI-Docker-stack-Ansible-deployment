<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

# Les variables du rôle et le déploiement

[README](../README.md) · [Services](SERVICES.md) · **Variables** · [Passerelle](GATEWAY.md) · [Routage](ROUTING.md) · [Fournisseurs](PROVIDERS.md) · [Catalogue](CATALOG.md) · [Veille](DRIFT.md) · [LibreChat](LIBRECHAT.md) · [Open WebUI](OPEN_WEBUI.md) · [Claude Code](CLAUDE_CODE.md) · [Exploitation](OPERATIONS.md)

> [!NOTE]
> Chaque variable du rôle, son défaut et ce qu'elle règle, puis ce que doit faire le rôle de déploiement d'un appelant qui ne se sert pas du déployeur intégré.
> Le sens d'une valeur est aussi dans le commentaire qui la précède dans `defaults/main.yml`.

## Sommaire

- [Variables du rôle](#variables-du-rôle)
- [Les secrets générés](#les-secrets-générés)
- [Utiliser son propre déployeur](#utiliser-son-propre-déployeur)

## Variables du rôle

> [!NOTE]
> **Aucune variable ne porte une image ni son tag.** Une image flotte par défaut et s'écrit sans tag
> (`image: redis`), puisque l'absence de tag *est* `latest` : le déployeur la récupère à chaque
> exécution, donc chaque déploiement apporte la version courante et ses correctifs. Seules les bases de
> données dont les données ne vivent que dans leur volume -- PostgreSQL, MongoDB, Qdrant -- sont épinglées,
> en dur dans le template, avec leur raison au-dessus de la ligne `image:` : une montée de majeur tombe
> sur une organisation des données que la nouvelle image ne lit pas. Une image se récupère, elle ne se
> construit jamais ici : aucun service ne porte de clé `build:`, et `check_compose_template.py` en refuse une.

Le stack porte déjà plusieurs services -- la passerelle et sa base, Redis, OmniRoute, le relais OVHcloud, Qdrant, LibreChat
et sa base, l'agent Claude Code, et, quand l'appelant les allume, Open WebUI, SearXNG et son Valkey, Docling -- chacun arrivé par sa propre
issue de service, avec son bloc et ses variables. Ce que ce rôle apporte reste la forme plutôt que le
contenu : un rôle qui ne présuppose ni machine, ni domaine, ni compte, ni orchestrateur, et un template
dont les conventions sont écrites à l'endroit où on les oublie.

<details open>
<summary><strong>Le stack et le rôle</strong> : 11 variables</summary>

| Variable | Défaut | Description |
|---|---|---|
| `Artificial_Intelligence_Docker_stack_deployment_role_name` | `false` | **Facultatif.** Le rôle qui déploie le stack. `false` : le rôle le déploie lui-même avec Docker Compose (voir [« Utiliser son propre déployeur »](#utiliser-son-propre-déployeur)). Une chaîne : le rôle rend ses fichiers et lui confie le déploiement, comme avant l'existence du déployeur intégré, et rien d'autre ne change pour l'appelant. Un `false` ou le nom d'un rôle, jamais une chaîne vide. |
| `Artificial_Intelligence_Docker_stack_deployment_timeout_in_seconds` | `1800` | Combien de temps le déployeur intégré attend que chaque service tourne, et soit sain quand il a un healthcheck, avant d'échouer. Un déployeur nommé par l'appelant reçoit la même valeur, comme attente à faire. Trente minutes, parce qu'un premier déploiement commence par récupérer toutes les images. |
| `Artificial_Intelligence_generated_secrets_directory` | `~/.ansible/Artificial_Intelligence_secrets` | Où le rôle range, **sur la machine qui lance Ansible**, les secrets qu'il génère (voir [« Les secrets générés »](#les-secrets-générés)). **À conserver et à sauvegarder.** |
| `Artificial_Intelligence_generated_secrets_host_directory` | *dérivé du précédent et du nom de l'hôte* | **Pas un réglage.** Le sous-dossier de cet hôte, un fichier par secret. |
| `Artificial_Intelligence_Docker_stack_name` | `Artificial_Intelligence` | Le « namespace » du stack chez l'orchestrateur. Compose le normalise en minuscules pour son nom de projet. |
| `Artificial_Intelligence_Docker_compose_file_name` | `Artificial_Intelligence.docker-compose.yml` | Le template rendu, sans le suffixe `.j2`. |
| `Artificial_Intelligence_Docker_compose_file_destination_directory` | `/tmp/` avec un déployeur nommé, `/opt/Artificial_Intelligence/` sinon | Où le fichier rendu atterrit sur le nœud géré, et aussi les configurations de LiteLLM et de LibreChat que leurs conteneurs montent. **Sous Compose**, ces deux fichiers sont relus à chaque démarrage de leur conteneur, et Debian 13 vide `/tmp` au démarrage puis après dix jours sans accès : Docker crée alors un répertoire vide à la place du fichier et le conteneur ne redémarre plus. Un appelant sous Compose donne ici un répertoire persistant. Le déployeur intégré, qui n'a pas d'historique à ménager, en a un par défaut et le crée ; un déployeur nommé garde `/tmp/`, pour que son rendu ne change pas. **Sous Swarm**, c'est sans effet après le déploiement : les configurations sont copiées dans le cluster. |
| `Artificial_Intelligence_Docker_compose_file_destination_path` | *dérivé des deux précédents* | Chemin complet. À ne surcharger que si l'on veut le découpler du répertoire. |
| `Artificial_Intelligence_server_time_zone` | `Etc/UTC` | Le `TZ` injecté dans chaque conteneur. Un appelant qui a déjà le sien le passe ici. |
| `Artificial_Intelligence_internal_Docker_network_name` | `Artificial_Intelligence_internal`, `internal` sur un nœud de sortie secondaire | Le réseau que les services du stack utilisent entre eux. Déclaré par le stack, donc créé et détruit avec lui. |
| `Artificial_Intelligence_published_Docker_network_name` | `false` | Le réseau publié de l'appelant, celui où écoute son reverse proxy. |
| `Artificial_Intelligence_host_ports_beside_reverse_proxy` | `false` | **Facultatif.** `true` publie aussi Open WebUI et SearXNG sur un port de l'hôte quand le proxy inverse de l'appelant les joint, pour qu'on y entre encore quand le proxy, son nom ou son certificat tombe. `false` : le proxy inverse reste la seule entrée. Sans proxy inverse (sans réseau publié pour Open WebUI, sans nom pour SearXNG), chacun est de toute façon sur son port. |
| `Artificial_Intelligence_published_Docker_network_definition` | `false` | La déclaration de ce même réseau, telle qu'elle doit apparaître dans le bloc `networks:`. |
| `Artificial_Intelligence_LiteLLM_clients_Docker_network_name` · `Artificial_Intelligence_LiteLLM_clients_Docker_network_definition` | `false` | **Facultatifs, ensemble.** Un réseau de l'appelant que rejoint la passerelle, et elle seule du stack : les services d'autres stacks qui l'appellent la joignent par son nom de service plutôt que par le port publié sur l'hôte. L'appelant le crée, le stack s'y accroche (`external: true`). Il ne peut pas être le réseau publié. |
| `Artificial_Intelligence_LiteLLM_port_to_expose` · `Artificial_Intelligence_OmniRoute_port_to_expose` · `Artificial_Intelligence_LibreChat_port_to_expose` | `4000` / `20128` / `3080` | Le port d'hôte sur lequel chaque service web est publié ; le port du conteneur ne change pas. Celui de LiteLLM est aussi le port que les tâches `uri` du rôle appellent. |
| `Artificial_Intelligence_Qdrant_port_to_expose` | `6333` | Le port d'hôte du tableau de bord de Qdrant (`/dashboard`), qui est aussi celui de son API REST : l'un et l'autre demandent `Artificial_Intelligence_Qdrant_API_key`. |
| `Artificial_Intelligence_LibreChat_publish_in_host_mode` | `false` | `true` publie le port de LibreChat en `mode: host` (syntaxe longue) au lieu de la syntaxe courte : sous Swarm, le routing mesh masque l'adresse du client, qu'un appelant qui la décide ou la journalise doit conserver. |

</details>

Et celles de la passerelle et de sa base :

<details>
<summary><strong>La passerelle et sa base</strong> : 20 variables</summary>

| Variable | Défaut | Description |
|---|---|---|
| `Artificial_Intelligence_PostgreSQL_password` | aucun | **Obligatoire, généré s'il n'est pas donné.** Le mot de passe du rôle de LiteLLM, `Artificial_Intelligence_PostgreSQL_user` -- un rôle **ordinaire**, propriétaire de sa base et de rien d'autre, jamais superutilisateur. Rendu depuis le vault de l'appelant. Sans défaut : un mot de passe par défaut est un mot de passe, et livré dans un dépôt, un mot de passe publié. |
| `Artificial_Intelligence_PostgreSQL_superuser` | `postgres` | Le superutilisateur du cluster. Rien ne s'y connecte : il crée le rôle de LiteLLM à l'initialisation, et sert à un humain par `docker exec … psql`. Doit différer du rôle de LiteLLM. |
| `Artificial_Intelligence_PostgreSQL_superuser_password` | aucun | **Obligatoire, généré s'il n'est pas donné.** Rendu depuis le vault, et **différent** de `Artificial_Intelligence_PostgreSQL_password` : le rôle refuse la même valeur pour les deux. |
| `Artificial_Intelligence_LiteLLM_master_key` | aucun | **Obligatoire, généré s'il n'est pas donné.** Administration **uniquement** : chaque consommateur reçoit sa propre clé virtuelle. |
| `Artificial_Intelligence_LiteLLM_salt_key` | aucun | **Obligatoire, généré s'il n'est pas donné**. `LITELLM_SALT_KEY`, la clé qui chiffre en base ce que `/ui` enregistre. **Ne change plus jamais** une fois un identifiant enregistré, et **différente** de la clé maîtresse, ce que le rôle vérifie. Un déploiement existant ne reçoit pas une valeur neuve : voir [« La clé de sel »](GATEWAY.md#la-passerelle-et-sa-base). |
| `Artificial_Intelligence_LiteLLM_number_of_workers` | `4` | Chaque worker réplique la configuration : ce nombre multiplie l'empreinte mémoire. |
| `Artificial_Intelligence_LiteLLM_memory_limit` | `false` | Aucune limite par défaut ; une chaîne (`2g`) limite le service à cette taille, `false` n'en pose aucune. À dimensionner avec le nombre de workers. |
| `Artificial_Intelligence_PostgreSQL_database` · `Artificial_Intelligence_PostgreSQL_user` | `litellm` | Base et rôle de la passerelle. Le nom de base se limite aux lettres ASCII, aux chiffres et à `-` `.` `_` `~` `$` ; `tasks/main.yml` refuse le reste, parce que Prisma lit ce nom dans `DATABASE_URL` sans le décoder. |
| `Artificial_Intelligence_PostgreSQL_data_Docker_volume_name` | `PostgreSQL_data` | Volume **nommé** : survivre à une recréation de conteneur est un critère d'acceptation. Tous les noms de volume par défaut sont écrits **sans** le préfixe du stack : Compose et Swarm le préfixent eux-mêmes du nom du stack, le volume déployé est donc `<nom du stack>_PostgreSQL_data`, soit `Artificial_Intelligence_PostgreSQL_data` avec le nom de stack par défaut. Renommer un volume après coup est une migration de données. |
| `Artificial_Intelligence_PostgreSQL_memory_limit` | `false` | Aucune limite par défaut ; une chaîne (`1g`) limite le service à cette taille, `false` n'en pose aucune. Voir « Pourquoi tout vit sous `deploy:` ». |
| `Artificial_Intelligence_LiteLLM_config_file_name` · `..._destination_path` | `LiteLLM_config.yaml` | La configuration de routage, montée en lecture seule. Le `model_list` du compte de la passerelle la remplit. |
| `Artificial_Intelligence_LiteLLM_config_checksum` · `Artificial_Intelligence_LibreChat_config_checksum` · `Artificial_Intelligence_egress_relay_config_checksum` | `false` | **Pas des réglages.** Le SHA-1 de chaque configuration montée, tel que le run vient de l'écrire : `tasks/main.yml` le passe lui-même au rôle de déploiement, et ce paramètre l'emporte sur tout sauf une *extra var*. Le nom de la config Docker qui porte chaque fichier en est dérivé (`..._config_Docker_name`). Voir « Une configuration modifiée recrée le conteneur qui la lit » plus bas. |
| `Artificial_Intelligence_LiteLLM_UI_username` | `admin` | Le compte de connexion à `/ui`, dont le port est publié -- voir [La passerelle et sa base](GATEWAY.md#la-passerelle-et-sa-base). |
| `Artificial_Intelligence_LiteLLM_UI_password` | aucun | **Obligatoire, généré s'il n'est pas donné.** Rendu depuis le vault de l'appelant, comme les secrets ci-dessus. |
| `Artificial_Intelligence_LiteLLM_disable_env_credential_login` | `false` | Fait refuser à `/ui` la connexion par `UI_USERNAME`/`UI_PASSWORD` et par la clé maîtresse, que LiteLLM signale comme critique. **Le rôle refuse `true` tant que `Artificial_Intelligence_LiteLLM_admin_users` est vide** : sans administrateur en base, plus personne ne se connecte, et on revient en la remettant à `false`. Un booléen, jamais une chaîne (`tasks/main.yml` la refuse). Voir « La connexion par identifiants d'environnement ». |
| `Artificial_Intelligence_LiteLLM_internal_users` | `[]` | Une **liste**, jamais une paire de variables nommées : chaque `{username, email}` devient un compte `internal_user` à lui, self-service, avec une seule clé virtuelle qui atteint tous les modèles tant que l'isolation par compte n'est pas construite. Voir [« Un compte par personne, pas une paire figée »](GATEWAY.md#un-compte-par-personne-pas-une-paire-figée). |
| `Artificial_Intelligence_LiteLLM_admin_users` | `[]` | Une **liste** de `{username, email}` : chaque entrée devient un compte `proxy_admin` de LiteLLM, **invité** par un lien à usage unique, sur lequel le run s'arrête une fois, et jamais doté d'un mot de passe par le rôle. Noms d'utilisateur et courriels distincts de ceux des comptes internes. Voir [« Les administrateurs de `/ui`, invités et non dotés d'un mot de passe »](GATEWAY.md#les-administrateurs-de-ui-invités-et-non-dotés-dun-mot-de-passe). |
| `Artificial_Intelligence_LiteLLM_UI_URL` | `false` | L'adresse sur laquelle une personne ouvre LiteLLM, sur laquelle est construit le lien d'invitation d'un administrateur. `false` : celle du nœud telle que l'inventaire la donne (`ansible_host`, à défaut son nom) et le port publié, que seul Ansible connaît à l'exécution. Un appelant derrière un reverse proxy y met l'adresse qu'il sert, sans barre oblique finale. |
| `Artificial_Intelligence_LiteLLM_key_alias_host` | `false` | L'hôte qui ouvre l'alias de chaque clé virtuelle que le rôle fait dans LiteLLM, toutes écrites `<hôte> - <application>` : `<hôte> - Claude Code`, `<hôte> - Open WebUI`, `<hôte> - Open WebUI Private-Data`, `<hôte> - LibreChat voice`, `<hôte> - LibreChat - <username>` pour la clé d'un compte LibreChat et `<hôte> - <username>` pour la clé personnelle d'un utilisateur de LiteLLM. `/ui` distingue ainsi les clés de plusieurs déploiements. Le rôle remet l'alias des clés de service à cette forme à chaque passage, et supprime toute autre clé qui le porte ; la clé d'un compte LibreChat est retrouvée par son alias, donc une clé faite sous un autre alias se renomme une fois à la main dans `/ui` avant le passage qui le change, et la clé personnelle n'est nommée qu'à sa création. `false` : le nom du nœud dans l'inventaire, que seul Ansible connaît à l'exécution. |
| `Artificial_Intelligence_LiteLLM_admin_API_URL` | *dérivé du port de LiteLLM* | **Pas un réglage.** Où les tâches `uri` du rôle joignent l'API d'administration de LiteLLM, depuis le nœud qui les exécute. |
| `Artificial_Intelligence_LibreChat_API_URL` | *dérivé du port de LibreChat* | **Pas un réglage.** Où les tâches `uri` du rôle joignent l'API de LibreChat, depuis le nœud qui les exécute, pour donner à un compte sa clé de la passerelle. |

</details>

Et celles du `model_list` du compte de la passerelle (voir [pourquoi](GATEWAY.md#le-model_list-du-compte-de-la-passerelle-périmètre-v1) les
autres comptes n'ont pas les leurs ici) :

<details>
<summary><strong>Le `model_list` du compte de la passerelle</strong> : 16 variables</summary>

| Variable | Défaut | Description |
|---|---|---|
| `Artificial_Intelligence_LiteLLM_Gemini_API_key` | `""` | **Au moins une des treize clés fournisseurs** (Gemini, Mistral, Groq, OpenRouter, DeepSeek, Cloudflare, Z AI, Requesty, NVIDIA, Cent AI, Aion Labs, Vercel AI Gateway, Anthropic, Voyage AI, AxForge, Synap, BazaarLink, MegaNova, Typhoon, Moondream, SEA-LION, Inpherio), voir [« Les clés fournisseurs »](GATEWAY.md#les-clés-fournisseurs--au-moins-une-et-seuls-les-fournisseurs-dont-la-clé-est-donnée-sont-rendus). Vide : aucune entrée Gemini dans la configuration. |
| `Artificial_Intelligence_LiteLLM_GitHub_API_key` | `""` | Optionnelle depuis le retrait de GitHub Models : plus aucune entrée active du `model_list` ne la lit. |
| `Artificial_Intelligence_LiteLLM_Mistral_API_key` | `""` | Une des treize clés fournisseurs. **Payant** : l'API n'a pas d'accès gratuit, ses entrées sont commentées et ne sont routées nulle part ; la clé reste lue pour que la veille de modèles surveille son catalogue. |
| `Artificial_Intelligence_LiteLLM_Cerebras_API_key` | `""` | Optionnelle depuis que Cerebras n'a plus de palier gratuit : ses deux entrées sont commentées, plus aucune entrée active du `model_list` ne la lit. |
| `Artificial_Intelligence_LiteLLM_Groq_API_key` | `""` | Une des treize clés fournisseurs. Vide : aucune entrée Groq. |
| `Artificial_Intelligence_LiteLLM_OpenRouter_API_key` | `""` | Une des treize clés fournisseurs. Vide : aucune entrée OpenRouter. |
| `Artificial_Intelligence_LiteLLM_DeepSeek_API_key` | `""` | Une des treize clés fournisseurs. **Payant** : l'API directe n'a pas de palier gratuit, ses entrées sont commentées et ne sont routées nulle part ; la clé reste lue pour la veille de modèles. |
| `Artificial_Intelligence_LiteLLM_Cloudflare_API_key` | `""` | Une des treize clés fournisseurs : le jeton d'API de Cloudflare Workers AI. Vide : aucune entrée Cloudflare. À donner **avec** la variable suivante, ou pas du tout : le rôle refuse l'une sans l'autre. |
| `Artificial_Intelligence_LiteLLM_Cloudflare_account_ID` | `""` | L'identifiant du compte Cloudflare, que LiteLLM lit dans l'environnement du conteneur (`CLOUDFLARE_ACCOUNT_ID`) pour construire l'adresse du point d'accès : aucune entrée du `model_list` ne le nomme. **Un seul compte** : les conditions de Cloudflare interdisent d'en ouvrir un second pour doubler le quota. Voir [« Cloudflare Workers AI : deux valeurs, un seul compte, et un quota en neurons »](PROVIDERS.md#cloudflare-workers-ai--deux-valeurs-un-seul-compte-et-un-quota-en-neurons). |
| `Artificial_Intelligence_LiteLLM_Zai_API_key` | `""` | Une des treize clés fournisseurs : la clé d'API de Z AI (Zhipu), que le conteneur reçoit comme `ZAI_API_KEY`. Vide : aucune entrée Z AI. **Un seul compte.** Voir [« Z AI : une clé, des limites inconnues »](PROVIDERS.md#z-ai--une-clé-des-limites-inconnues-et-la-fin-des-cascades-auto-code-et-auto-code-agent). |
| `Artificial_Intelligence_LiteLLM_Requesty_API_key` | `""` | Une des treize clés fournisseurs. Vide : aucune entrée Requesty. Gratuit « pour l'instant », dans un quota commun à tous ses modèles gratuits : voir « Requesty, une seconde source des modèles `:free` d'OpenRouter ». Un seul compte. |
| `Artificial_Intelligence_LiteLLM_NVIDIA_API_key` | `""` | Une des treize clés fournisseurs : la clé d'API du catalogue hébergé de NVIDIA, que le conteneur reçoit comme `NVIDIA_NIM_API_KEY`. Vide : aucune entrée NVIDIA. **Un service d'essai** dont les conditions interdisent la production et les données personnelles. Voir [« NVIDIA : un service d'essai, des limites inconnues »](PROVIDERS.md#nvidia--un-service-dessai-des-limites-inconnues-et-une-place-dans-chaque-cascade). |
| `Artificial_Intelligence_LiteLLM_Cent_AI_API_key` | `""` | Une des treize clés fournisseurs : la clé d'API de Cent AI, que le conteneur reçoit comme `CENT_AI_API_KEY`. Vide : aucune entrée Cent AI. Un seul modèle gratuit, « jusqu'au 30 novembre » et sans suite annoncée : **donner à la clé une limite de dépense**, réglage de la page des clés de Cent AI, pour qu'un appel facturé échoue au lieu de coûter. Un seul compte. Voir [« Cent AI : un modèle gratuit jusqu'au 30 novembre »](PROVIDERS.md#cent-ai--un-modèle-gratuit-jusquau-30-novembre-et-ce-qui-suit-est-inconnu). |
| `Artificial_Intelligence_LiteLLM_Aion_Labs_API_key` | `""` | Une des treize clés fournisseurs : la clé d'API d'Aion Labs, que le conteneur reçoit comme `AION_LABS_API_KEY`. Vide : aucune entrée Aion Labs ni routeur `Auto-Fiction`. Ses modèles, réglés pour le jeu de rôle et la narration et non modérés, sont dans le groupe d'accès `Fiction` et dans le seul routeur `Auto-Fiction` : aucune clé qui a `LLM` ni aucun autre routeur ne les atteint. Palier gratuit du compte : 20 000 jetons par jour, tous les modèles ensemble, « a courtesy that we may change or withdraw at any time » ; n'ajouter aucun crédit au compte. Un seul compte. Voir « Les modèles de jeu de rôle : le routeur `Auto-Fiction` et le groupe `Fiction` » plus bas. |
| `Artificial_Intelligence_LiteLLM_Vercel_AI_Gateway_API_key` | `""` | Une des treize clés fournisseurs : la clé d'API de Vercel AI Gateway, que le conteneur reçoit comme `VERCEL_AI_GATEWAY_API_KEY`. Vide : aucune entrée Vercel. Un crédit gratuit mensuel, commun à toutes ses entrées et petit, sur un sous-ensemble de modèles, qui exige un moyen de paiement lié à l'équipe : **ne jamais acheter de crédit** (le premier achat fait perdre le crédit gratuit pour de bon) et laisser le rechargement automatique éteint, sans quoi la carte peut être débitée. Épuisé, le crédit fait répondre `402`, et la cascade passe au membre suivant. Un seul compte. Voir [« Vercel AI Gateway : un crédit mensuel gratuit et commun »](PROVIDERS.md#vercel-ai-gateway--un-crédit-mensuel-gratuit-et-commun). |
| `Artificial_Intelligence_LiteLLM_Anthropic_API_key` | `""` | Une des treize clés fournisseurs : la clé d'API d'une organisation de la Claude Console, que le conteneur reçoit comme `ANTHROPIC_CONSOLE_API_KEY`, et non `ANTHROPIC_API_KEY`, le nom que lit la route de relais `/anthropic` de LiteLLM. Vide : aucune entrée Anthropic ni routeur `Auto-Paid`. **Payant** : aucune offre gratuite, chaque appel est payé sur le solde de l'organisation, que le crédit mensuel d'un forfait Claude Max, Ultra ou Team alimente, et ce crédit ne couvre pas Claude Code. N'ajouter aucun moyen de paiement à l'organisation et laisser le rechargement automatique éteint : la dépense ne peut alors pas dépasser le crédit. Ses modèles sont dans le groupe `LLM` et dans le seul routeur `Auto-Paid`. Voir [« Anthropic : l'API Claude, payée sur le crédit mensuel d'un forfait Claude »](PROVIDERS.md#anthropic--lapi-claude-payée-sur-le-crédit-mensuel-dun-forfait-claude). |
| `Artificial_Intelligence_LiteLLM_Voyage_AI_API_key` | `""` | Une des clés fournisseurs : la clé d'API de Voyage AI, que le conteneur reçoit comme `VOYAGE_API_KEY`. Vide : aucune entrée Voyage AI. Seulement des modèles de **vecteurs** (groupe `Embeddings`) et de **reclassement** (groupe `Rerank`), chacun appelé par son nom, hors de toute cascade. Quota gratuit **unique** par compte et par modèle (200 millions de jetons pour la plupart, 50 millions pour les modèles de domaine), sans renouvellement écrit, puis facturé au jeton. **À savoir avant de donner la clé** : sauf désactivation, Voyage AI peut employer le contenu envoyé pour entraîner et améliorer ses modèles ; la désactivation exige un moyen de paiement enregistré et un administrateur de l'organisation (page « Terms of Service » de l'organisation dans le tableau de bord, un interrupteur qu'on ne peut plus remettre), et ne vaut que pour le contenu envoyé après. **N'envoyer aucun document privé ou de tiers avant cette désactivation**, et savoir qu'ajouter un moyen de paiement rend facturable tout modèle dont le quota est épuisé ou n'en a pas. Un seul compte. |
| `Artificial_Intelligence_LiteLLM_AxForge_API_key` | `""` | Une des clés fournisseurs : la clé d'API d'AxForge, que le conteneur reçoit comme `AXFORGE_API_KEY`. Vide : aucune entrée AxForge. Des modèles de texte (Qwen3.8 27B, Qwen3.8 Flash Next, GLM-5.3-Flash, MiMo-V2.6-Flash), un modèle de vecteurs et un de reclassement, servis depuis Stockholm par un point d'accès compatible OpenAI. Palier gratuit du compte : 3 millions de jetons par période de 30 jours, après une vérification de carte qui ne débite rien (une carte ne la débloque qu'une fois en 12 mois, une carte prépayée ne le peut pas) ; « a launch offer and may change ». **N'acheter aucun crédit** sur ce compte : le solde est prépayé, une requête est refusée quand l'allocation et le solde sont épuisés (402), et un rechargement ferait dépenser ce qui est aujourd'hui gratuit. Un seul compte ; les conditions disent de ne pas partager, publier ni revendre une clé, ce qu'une passerelle du foyer ne fait pas d'après leur lecture, non validée par AxForge. Ni entraînement ni écriture sur disque des invites d'après sa politique de confidentialité. |
| `Artificial_Intelligence_LiteLLM_Synap_API_key` | `""` | Une des clés fournisseurs : la clé d'API de Synap, que le conteneur reçoit comme `SYNAP_API_KEY`. Vide : aucune entrée Synap. Un seul modèle, Qwen3 Coder 30B, un modèle de code aux appels d'outils, en queue de `Auto-Flash`, `Auto-Code` et `Auto-Code-Agent`. Palier gratuit sans carte, pour ce modèle seul : 100 000 jetons et 50 requêtes par jour les 7 premiers jours d'un compte, puis 50 000 jetons et 10 requêtes par jour, réponses de 4 096 jetons au plus, une allocation par compte Google ou adresse électronique et par adresse IP, et un plafond quotidien commun à tous les comptes gratuits. **N'acheter aucun crédit** sur ce compte : une clé gratuite qui demande un autre modèle reçoit un 402, et un achat ouvre des modèles payants. Un seul compte ; les conditions disent « One person, one account; do not share your API keys », ce qu'une passerelle du foyer ne fait pas d'après leur lecture, non validée par Synap. Ni entraînement ni stockage du texte des invites d'après sa politique de confidentialité, mais des machines louées sur une place de marché de GPU qu'elle dit ne pas pouvoir auditer : `Public-Data-Only`. |
| `Artificial_Intelligence_LiteLLM_BazaarLink_API_key` | `""` | Une des clés fournisseurs : la clé d'API de BazaarLink, que le conteneur reçoit comme `BAZAARLINK_API_KEY`. Vide : aucune entrée BazaarLink. Des modèles de texte `:free` servis par un agrégateur taïwanais derrière un point d'accès compatible OpenAI, dans `Auto-Flash-Lite` seul ; la liste change d'un jour à l'autre. Palier gratuit sans carte : 10 requêtes par minute et 60 unités pondérées par jour pour un compte sans crédit (une entrée plus longue en pèse davantage), un seul compteur pour tous les modèles gratuits, 2 requêtes gratuites à la fois, un garde-fou par adresse IP, remis à zéro à 00:00 UTC. **N'acheter aucun crédit** sur ce compte : au-delà de la limite gratuite, la page dit que la requête continue en payant quand le repli est activé et qu'un crédit existe. Un seul compte ; les conditions disent de ne pas partager de clé, de ne pas revendre l'accès et de ne pas contourner délibérément les limites, ce qu'une passerelle du foyer ne fait pas d'après leur lecture, non validée par BazaarLink. Pas d'entraînement sur le contenu des requêtes d'après sa politique, mais elles sont transmises à des fournisseurs en amont dont les politiques s'appliquent et dont certains entraînent : `Public-Data-Only`. |
| `Artificial_Intelligence_LiteLLM_MegaNova_API_key` | `""` | Une des clés fournisseurs : la clé d'API de MegaNova, que le conteneur reçoit comme `MEGANOVA_API_KEY`. Vide : aucune entrée MegaNova. Un agrégateur américain derrière un point d'accès compatible OpenAI : ses modèles de jeu de rôle dans `Auto-Fiction` et le groupe `Fiction`, Mistral Small 3.2 et GLM-4.7-Flash dans `Auto-Flash-Lite`, Faster-Whisper-Large-V3 dans `Auto-STT`, et Qwen3-Embedding-8B appelé par son nom. **Le compte doit être au deuxième palier**, qu'un dépôt unique de 1 $ ouvre : les entrées sont écrites avec les quotas gratuits de ce palier, de 50 à 500 par jour et par modèle (5 000 pour Faster-Whisper), remis à zéro à 00:00 UTC, et trois de ces modèles ont un quota de 0 au premier. **N'acheter rien après le dépôt et laisser éteint « Allow paid usage after free Quota »** : au-delà du quota, la requête échoue sur une erreur de quota, et continue en payant quand cet interrupteur est allumé. Les conditions réservent les modules gratuits à l'évaluation et à l'usage interactif et interdisent le haut débit, ce qu'une passerelle du foyer ne vise pas d'après leur lecture, non validée par MegaNova. La politique de confidentialité ne dit rien de l'entraînement : `Public-Data-Only`. |
| `Artificial_Intelligence_LiteLLM_Typhoon_API_key` | `""` | Une des clés fournisseurs : la clé d'API de Typhoon, que le conteneur reçoit comme `TYPHOON_API_KEY`. Vide : aucune entrée Typhoon. L'API de SCB 10X, une vitrine de recherche « free to use » sans date de fin, derrière un point d'accès compatible OpenAI : un modèle de langue pour le thaï, trois lecteurs de pages servis en conversation et une reconnaissance vocale, **tous appelés par leur nom** et dans aucune cascade. Limites par modèle en requêtes par seconde et par minute, sans plafond de jetons. Sa FAQ dit qu'elle collecte des données d'usage pour améliorer le modèle : `Public-Data-Only`. Aucune page de conditions n'a été trouvée : un seul compte, celui du mainteneur, pour le seul foyer. |
| `Artificial_Intelligence_LiteLLM_Moondream_API_key` | `""` | Une des clés fournisseurs : la clé d'API de Moondream Cloud (M87 Labs, Californie), que le conteneur reçoit comme `MOONDREAM_API_KEY`. Vide : aucune entrée Moondream. Le plan gratuit donne à chaque espace de travail 5 $ de crédit d'usage par mois, dépensés aux prix du catalogue (aucun modèle n'y est à 0) : le compte ne garde aucune carte et n'achète aucun crédit, car au-delà une requête est facturée. Derrière un point d'accès compatible OpenAI, un seul modèle de vision (détection, pointage, OCR, sorties structurées), **appelé par son nom** et dans aucune cascade ; les images n'y passent qu'en URL `data:` en base64, sans `stop` ni appels d'outils. Ses conditions promettent de ne pas entraîner sur le contenu mais en réservent la relecture, sans durée de conservation, et tout le traitement est aux États-Unis : `Public-Data-Only`. Un seul compte, celui du mainteneur, pour le seul foyer. |
| `Artificial_Intelligence_LiteLLM_SEA_LION_API_key` | `""` | Une des clés fournisseurs : la clé d'API de SEA-LION (AI Singapore), que le conteneur reçoit comme `SEA_LION_API_KEY`. Vide : aucune entrée SEA-LION. Le palier gratuit est un palier d'essai « for proof-of-concept (POC) development » : 10 requêtes par minute et par utilisateur, que la FAQ dit ne pas pouvoir relever, une seule clé « Trial » par utilisateur créée après une connexion Google, sans carte ; **la FAQ cite une clé « expired » sans dire combien de temps une clé dure : c'est un point ouvert**. Derrière un point d'accès compatible OpenAI, des modèles réglés pour les langues d'Asie du Sud-Est, un classifieur de sécurité et un modèle de vecteurs, tous **appelés par leur nom** et dans aucune cascade. Ses conditions l'autorisent à utiliser le contenu pour améliorer ses services : `Public-Data-Only`. Un seul compte, celui du mainteneur, pour le seul foyer. |
| `Artificial_Intelligence_LiteLLM_Inpherio_API_key` | `""` | Une des clés fournisseurs : la clé d'API d'Inpherio, une place de marché britannique dont chaque requête est exécutée sur l'appareil d'un tiers (un téléphone, une tablette, un Mac), que le conteneur reçoit comme `INPHERIO_API_KEY`. Vide : aucune entrée Inpherio. On s'inscrit sur [inpherio.co.uk](https://inpherio.co.uk/register) avec une adresse courriel vérifiée, puis on crée la clé dans le tableau de bord, sous « API keys » : ni carte ni crédit, et un compte ouvert depuis un serveur dans le nuage ou un VPN n'a aucun modèle gratuit tant qu'Inpherio ne l'a pas examiné. Les modèles marqués « Free* » sont gratuits dans une limite par heure et par modèle, **25 appels gratuits par jour pour tout le compte et une seule requête gratuite à la fois** ; au-delà, l'appel est facturé au prix du modèle si le compte a du crédit et refusé sinon : **ne jamais créditer ce compte**. Chaque requête gratuite est filtrée par un classifieur de sécurité, et plusieurs requêtes bloquées dans la journée suspendent l'usage gratuit du compte pendant 24 heures. Derrière un point d'accès compatible OpenAI, des petits modèles de conversation dans `Auto-Flash-Lite` et des modèles de vecteurs appelés par leur nom ; les modèles « Free with credit », gratuits seulement pour un compte qui a du crédit, ne sont pas routés. L'invite est traitée en clair sur l'appareil d'un tiers : `Public-Data-Only`. |

</details>

Et celles de Redis :

<details>
<summary><strong>Redis</strong> : 3 variables</summary>

| Variable | Défaut | Description |
|---|---|---|
| `Artificial_Intelligence_Redis_data_Docker_volume_name` | `Redis_data` | Volume nommé : `--save 60 1` sans volume derrière ne sert à rien. |
| `Artificial_Intelligence_Redis_memory_limit` | `false` | Aucune limite par défaut ; une chaîne (`256m`) limite le service à cette taille, `false` n'en pose aucune. |
| `Artificial_Intelligence_Redis_password` | aucun | **Obligatoire, généré s'il n'est pas donné.** `--requirepass` serait vide sinon. |

</details>

Et celles d'OmniRoute :

<details>
<summary><strong>OmniRoute</strong> : 3 variables</summary>

| Variable | Défaut | Description |
|---|---|---|
| `Artificial_Intelligence_OmniRoute_data_Docker_volume_name` | `OmniRoute_data` | Volume nommé pour son magasin SQLite. |
| `Artificial_Intelligence_OmniRoute_memory_limit` | `false` | Aucune limite par défaut ; une chaîne (`2g`) limite le service à cette taille, `false` n'en pose aucune. À dimensionner si l'usage dépasse le simple dernier recours. |
| `Artificial_Intelligence_OmniRoute_dashboard_password` | aucun | **Obligatoire, généré s'il n'est pas donné.** Remplace le `CHANGEME` de l'image. |

</details>

Et celles du relais de sortie, le service nginx par lequel passent les entrées d'OVHcloud AI Endpoints, de Kilo Gateway et d'OmniRoute (voir [`RELAIS_DE_SORTIE.md`](../RELAIS_DE_SORTIE.md)) :

<details>
<summary><strong>Le relais de sortie</strong> : 2 variables</summary>

| Variable | Défaut | Description |
|---|---|---|
| `Artificial_Intelligence_egress_relay_config_file_name` · `..._destination_path` | `egress_relay.conf` | La configuration nginx du relais, rendue depuis `templates/egress_relay.conf.j2` et montée en lecture seule sur le `default.conf` de l'image. Seules les adresses de sortie secondaires (plus bas) y varient d'un déploiement à l'autre ; ni le nom du service (`egress_relay`) ni son port (`8080`) ne sont des variables, les entrées du `model_list` les nomment. Son SHA-1 est `Artificial_Intelligence_egress_relay_config_checksum`, dans la ligne des sommes de contrôle plus haut. |
| `Artificial_Intelligence_egress_relay_memory_limit` | `false` | Aucune limite par défaut ; une chaîne (`128m`) limite le service à cette taille, `false` n'en pose aucune. Le relais ne fait que faire passer des octets ; avec des sorties secondaires, son `tmpfs` peut porter jusqu'à 256 Mio de corps de requête, comptés dans sa mémoire. |

</details>

### Adresses de sortie secondaires

OVHcloud AI Endpoints, Kilo Gateway et les fournisseurs sans clé d'OmniRoute comptent leur limite gratuite par adresse publique. Chaque autre machine avec sa propre adresse publique, que la machine du stack joint par un réseau privé, peut porter un **nœud de sortie secondaire** : ce même rôle, appelé avec `Artificial_Intelligence_secondary_egress_node: true`, qui n'y déploie qu'un OmniRoute et le relais. Le relais du stack renvoie alors, telle quelle, une requête qu'une de ces sources a refusée pour quota (`429`) au premier nœud de la liste, puis, refusée encore, au suivant : la maison d'abord, puis la sortie 1, puis la sortie 2, chaque adresse ajoutant son quota. [`RELAIS_DE_SORTIE.md`](../RELAIS_DE_SORTIE.md#les-adresses-de-sortie-secondaires) dit ce qui est renvoyé, ce que cela coûte, ce qui n'est pas rattrapé et comment le tester.

<details>
<summary><strong>Adresses de sortie secondaires</strong> : 5 variables</summary>

| Variable | Défaut | Description |
|---|---|---|
| `Artificial_Intelligence_secondary_egresses` | `[]` | Sur le stack complet : les nœuds, autant qu'il y en a. Chaque entrée est un dictionnaire : `address`, obligatoire, l'adresse IP ou le nom auquel la machine du stack joint le nœud, sans schéma, port ni chemin ; `relay_port` et `OmniRoute_port`, facultatifs, les ports que le nœud publie, par défaut les deux variables suivantes ; aucune autre clé. Donnée, chaque refus pour quota d'OVHcloud, de Kilo ou d'OmniRoute est renvoyé par les nœuds, chacun au plus une fois, dans un ordre qui tourne d'une requête à l'autre, un nœud injoignable ou dont le nom ne se résout pas étant sauté, et le relais lit chaque corps de requête en entier avant de l'envoyer. Un nom est résolu par le DNS de Docker pendant que le relais tourne, en IPv4 seulement. `[]` : aucun autre essai, et le stack se rend comme sans elle. Refusée non vide sur un nœud. |
| `Artificial_Intelligence_secondary_egress_relay_port` | `8080` | Sur un nœud, le port de l'hôte sur lequel son relais est publié ; sur le stack complet, celui qu'il appelle sur un nœud dont l'entrée ne nomme pas de `relay_port`. |
| `Artificial_Intelligence_secondary_egress_OmniRoute_port` | `20128` | Sur un nœud, le port de l'hôte sur lequel son OmniRoute est publié (API et tableau de bord) ; sur le stack complet, celui qu'il appelle sur un nœud dont l'entrée ne nomme pas d'`OmniRoute_port`. |
| `Artificial_Intelligence_secondary_egress_node` | `false` | `true` : le rôle ne déploie sur cet hôte que le nœud, `omniroute` et `egress_relay`, chacun publié sur son port ci-dessus, par le même déployeur que le stack complet. Il ne génère que le mot de passe du tableau de bord d'OmniRoute (`Artificial_Intelligence_OmniRoute_dashboard_password`, s'il n'est pas donné), ne rend aucune configuration de LiteLLM et n'appelle aucune API. Ses deux ports ne demandent aucune clé : l'appelant les ouvre à la seule machine du stack, par exemple dans la chaîne `DOCKER-USER`, qu'un pare-feu d'hôte comme `ufw` ne voit pas. |
| `Artificial_Intelligence_secondary_egress_node_Docker_stack_name` | `Artificial_Intelligence_secondary_egress` | Le nom de la pile du nœud, distinct de celui du stack complet, pour qu'aucun des deux déploiements ne prenne les services de l'autre pour les siens. Swarm le met, suivi de `_`, devant chaque réseau, service, configuration et secret, et refuse un nom de plus de 63 caractères : sur le nœud, le réseau s'appelle donc `internal` et la configuration du relais `relay_config`. |

</details>

Et celles de Qdrant :

<details>
<summary><strong>Qdrant</strong> : 3 variables</summary>

| Variable | Défaut | Description |
|---|---|---|
| `Artificial_Intelligence_Qdrant_data_Docker_volume_name` | `Qdrant_data` | Volume nommé pour `/qdrant/storage`. |
| `Artificial_Intelligence_Qdrant_memory_limit` | `false` | Aucune limite par défaut ; une chaîne (`1g`) limite le service à cette taille, `false` n'en pose aucune. Le corpus visé est petit : une limite peut être généreuse. |
| `Artificial_Intelligence_Qdrant_API_key` | aucun | **Obligatoire, généré s'il n'est pas donné.** Garde l'API REST et le tableau de bord, que le port de `Artificial_Intelligence_Qdrant_port_to_expose` publie sur l'hôte. |

</details>

Et celles de l'agent Claude Code -- déployé **avec le reste du stack**,
comme tous les autres services ; `Artificial_Intelligence_Claude_code_enabled: false` le retire
pour un appelant qui n'en veut pas, et avec lui son volume et les tâches qui enregistrent sa clé :

<details>
<summary><strong>L'agent Claude Code</strong> : 10 variables</summary>

| Variable | Défaut | Description |
|---|---|---|
| `Artificial_Intelligence_Claude_code_enabled` | `true` | Déploie le service. `false` le retire, lui et ses volumes ; le rôle n'enregistre alors aucune clé dans LiteLLM. |
| `Artificial_Intelligence_Claude_code_virtual_key` | aucun | **Obligatoire si activé, générée si elle n'est pas donnée** (`sk-` suivi de lettres et de chiffres). La **valeur** de la clé virtuelle de l'agent, que l'appelant rend depuis son vault et que **le rôle enregistre lui-même dans LiteLLM** (voir [« L'agent Claude Code »](CLAUDE_CODE.md)). Commence par `sk-`, au moins 16 caractères, jamais la clé maîtresse : le rôle refuse autrement. |
| `Artificial_Intelligence_Claude_code_GitHub_token` | `false` | **Facultatif** ; `false` veut dire « non fourni ». Jeton personnel, posé dans le conteneur en `GH_TOKEN` et `GITHUB_TOKEN` s'il est fourni, et absent de son environnement sinon. Claude Code les lit lui-même, sans `gh`, pour interroger l'API GitHub, dont son pied de page d'état de la PR de la branche ; sans jeton, ce pied de page n'a pas de repli dans l'image (voir [« L'agent Claude Code »](CLAUDE_CODE.md)). Fourni, il doit être une chaîne non vide : une valeur vide ou qui n'est pas une chaîne fait échouer le rôle. |
| `Artificial_Intelligence_Claude_code_workspace_directory` | `false` | **Facultatif** ; `false` veut dire « non fourni » : le dossier de travail de l'agent est alors le volume nommé ci-dessous, sans rien à préparer sur l'hôte. Une chaîne est un chemin **absolu** de l'hôte, monté en bind à la place ; le rôle ne crée pas ce dossier, et le refuse s'il n'est pas absolu. |
| `Artificial_Intelligence_Claude_code_workspace_Docker_volume_name` | `Claude_code_workspace` | Le volume nommé monté sur `/workspace` quand le dossier hôte n'est pas fourni. Déclaré seulement dans ce cas. |
| `Artificial_Intelligence_Claude_code_model` | `Auto-Code-Agent` | L'alias que LiteLLM résout -- jamais un nom de modèle Anthropic littéral. C'est aussi la première entrée de la liste blanche de la clé de l'agent, et la valeur de **toutes** les variables de modèle de Claude Code posées dans le conteneur (voir [« L'agent Claude Code »](CLAUDE_CODE.md)). |
| `Artificial_Intelligence_Claude_code_additional_models` | `[Auto-Pro, Auto-Flash, Auto-Flash-Lite, Auto-Code]` | Les routeurs que l'agent peut aussi demander **par leur nom** (`/model Auto-Flash`), en plus de l'alias ci-dessus. Ils s'ajoutent à la liste blanche de la clé de l'agent et à rien d'autre : le conteneur continue de demander l'alias. `Auto` n'y est pas : sa clé ne porte que des routeurs, et `Auto` peut viser `Auto-Flash-Lite`, dont les membres ne sont pas tenus aux appels d'outils stricts de l'agent. Une liste de chaînes non vides, ou `[]` pour aucun ; `check_compose_template.py` la tient au niveau des routeurs du template. Le groupe `Code-Agent` s'ajoute à la clé quelle que soit cette liste, pour que les cascades fonctionnent : un routeur demandé par son nom garde sa tête, puis ne bascule que sur des modèles de la cascade de l'agent. Le rôle remet à chaque passage la liste d'une clé existante à niveau : un changement atteint un agent déjà déployé au passage suivant (voir [« L'agent Claude Code »](CLAUDE_CODE.md)). `Auto-Paid` n'y est jamais par défaut, et `check_compose_template.py` refuse un défaut qui le nommerait : le crédit d'un forfait Claude qui paie ses modèles ne couvre pas Claude Code. |
| `Artificial_Intelligence_Claude_code_auto_mode_model` | `Auto-Flash-Lite` | Le routeur auquel le mode automatique de Claude Code demande, avant chaque action qu'aucune règle n'autorise déjà, s'il peut la lancer (`CLAUDE_CODE_AUTO_MODE_MODEL` dans le conteneur). Le rôle l'ajoute à la liste blanche de la clé de l'agent, quelle que soit la liste ci-dessus. Une chaîne non vide ; `check_compose_template.py` tient le défaut à l'un des routeurs que l'agent peut recevoir, jamais `Auto-Paid`. Voir [« L'agent Claude Code »](CLAUDE_CODE.md). |
| `Artificial_Intelligence_Claude_code_memory_limit` | `false` | Aucune limite par défaut ; une chaîne (`2g`) limite le service à cette taille, `false` n'en pose aucune. |
| `Artificial_Intelligence_Claude_code_home_Docker_volume_name` | `Claude_code_home` | Le volume nommé du répertoire personnel **entier** -- voir [L'agent Claude Code](CLAUDE_CODE.md) pourquoi. |

</details>

Et celles de LibreChat et de sa base :

<details>
<summary><strong>LibreChat et sa base</strong> : 8 variables</summary>

| Variable | Défaut | Description |
|---|---|---|
| `Artificial_Intelligence_LibreChat_enabled` | `true` | Déploie LibreChat et sa MongoDB, comme le stack l'a toujours fait. `false` pour un appelant qui sert ses personnes par Open WebUI seul : rien de LibreChat n'est alors rendu ni demandé, ni service, ni configuration, ni volume, ni compte, ni secret, ni clé de la passerelle, et les obligations des lignes suivantes tombent. Ce qu'un stack qui le faisait tourner détient reste en place : ses volumes, et ses services sous un déployeur qui ne retire pas ce que le fichier rendu ne déclare plus (le déployeur intégré, lui, retire les conteneurs). Un booléen. |
| `Artificial_Intelligence_LibreChat_creds_key` · `..._creds_IV` · `..._JWT_secret` · `..._JWT_refresh_secret` | aucun | **Obligatoires, générés s'ils ne sont pas donnés**, les quatre. Sans eux, LibreChat en génère des temporaires au premier démarrage. La clé et le vecteur d'initialisation sont générés en hexadécimal, que LibreChat lit comme des octets. |
| `Artificial_Intelligence_LibreChat_allow_registration` | `false` | Fermé : le port est publié sur le LAN. Comptes créés via `create-user`. |
| `Artificial_Intelligence_LibreChat_session_cookie_secure` | `false` | Tant que LibreChat est servi en HTTP simple : l'image, en `NODE_ENV=production`, marque sinon ses cookies de session `Secure`, que le navigateur rejette en HTTP -- chaque rechargement et chaque expiration du jeton (15 min) ramène à la page de connexion. `true` le jour où un reverse proxy TLS est le seul accès. |
| `Artificial_Intelligence_LibreChat_uploads_Docker_volume_name` · `Artificial_Intelligence_LibreChat_images_Docker_volume_name` · `Artificial_Intelligence_MongoDB_LibreChat_data_Docker_volume_name` | `LibreChat_uploads` · `LibreChat_images` · `MongoDB_LibreChat_data` | Volumes nommés pour les pièces jointes, pour les images que LibreChat écrit lui-même (collées, générées, avatars) et pour la base. |
| `Artificial_Intelligence_LibreChat_memory_limit` · `Artificial_Intelligence_MongoDB_LibreChat_memory_limit` | `false` | Aucune limite par défaut ; une chaîne (`1g`) limite le service à cette taille, `false` n'en pose aucune. / `512m` en exemple. |
| `Artificial_Intelligence_LibreChat_users` | aucun (`[]`) | **Obligatoire.** Liste de comptes LibreChat à créer, un dictionnaire par compte : `email`, `name`, `username`, `password` (chaînes non vides) et `admin` (booléen, `false` si absent) ; `admin: true` promeut le compte `ADMIN`. `gateway_key: true` (booléen, `false` si absent) donne au compte une clé de la passerelle à lui, faite et rangée par le rôle : voir « Une clé de la passerelle par compte LibreChat ». Voir plus bas. |
| `Artificial_Intelligence_LibreChat_gateway_key_models` | `[LLM, Auto-Pro, Auto-Flash, Auto-Flash-Lite, Auto-Code, Auto-Paid, Auto-Image, Images, Auto-Fiction, Fiction]` | Ce que la clé de la passerelle d'un compte LibreChat peut appeler, et donc ce que LibreChat liste pour ce compte : LiteLLM répond à `/v1/models` par la liste de la clé, un groupe d'accès étant remplacé par ses membres. `LLM` est le groupe des modèles de texte (ni transcription, ni voix, ni vecteurs), et un routeur n'étant dans aucun groupe, ceux qu'un chat doit proposer sont nommés ; `Auto-Code-Agent` est laissé à l'agent. `Auto-Fiction` et `Fiction` (le routeur des modèles de jeu de rôle et le groupe de ses membres) y sont, nommés ensemble : un client est câblé à tous les types de modèles que la passerelle sert et qu'il peut employer, et une clé qui ne tiendrait que le routeur se verrait refuser chaque repli après la tête. `Auto-Paid` y est, ses modèles étant dans `LLM` : chaque compte LibreChat dépense le crédit Anthropic de la passerelle, routeur ou modèle nommé ; le retirer de la liste ne retire pas les modèles, qui restent dans `LLM`. `Auto`, entrée du groupe `LLM`, est listée avec lui sans être nommée. Une liste non vide de chaînes non vides ; `check_compose_template.py` tient le défaut aux groupes et aux routeurs du template. Le rôle l'applique à **chaque** passage, à la clé qu'un compte a déjà comme à une nouvelle : changer la liste atteint donc une clé déployée sans la supprimer. `Auto-Image` et `Images`, le routeur de la génération d'images et le groupe de ses membres, sont nommés pour l'outil d'image de LibreChat, qui appelle le routeur avec la clé du compte : une clé qui ne tiendrait que le routeur se verrait refuser chaque repli après la tête, LiteLLM vérifiant la clé avant chacun. Le prix en est que la liste des modèles de LibreChat montre aussi les modèles d'image. |
| `Artificial_Intelligence_LibreChat_voice_key` | aucun | **Obligatoire, générée si elle n'est pas donnée** (`sk-` suivi de lettres et de chiffres). La **valeur** de la clé de la passerelle que la voix de LibreChat tient : LibreChat la lit dans sa configuration de serveur (`speech:` de `librechat.yaml`, par `GATEWAY_SPEECH_API_KEY`) et n'a pas de moyen d'en laisser chaque compte apporter une, donc **une seule clé sert tous les comptes** et la passerelle ne distingue pas leurs usages de la voix. Le rôle l'enregistre dans LiteLLM sous l'alias `<hôte> - LibreChat voice` (voir `Artificial_Intelligence_LiteLLM_key_alias_host`), la remet à la liste ci-dessous à chaque passage, et exige qu'elle diffère de la clé maîtresse et de celles de l'agent et d'Open WebUI. |
| `Artificial_Intelligence_LibreChat_voice_key_models` | `[Auto-STT, STT, Auto-TTS, TTS]` | Ce que cette clé peut appeler : les routeurs de la transcription et de la synthèse vocale, et les groupes de leurs membres. Les groupes sont nommés avec les routeurs parce que LiteLLM vérifie la clé avant chaque repli : une clé qui ne tiendrait que le routeur verrait chaque membre après sa tête refusé. C'est ce qui rend le partage de la clé sans autre conséquence : elle n'atteint rien d'autre que la voix. `check_compose_template.py` tient le défaut à ces quatre noms. |

</details>

Et celles d'Open WebUI, de SearXNG et de Docling -- **éteints par défaut** tous les trois, pour les raisons que donne
[« Open WebUI »](OPEN_WEBUI.md#ce-que-le-rôle-déploie) ; éteints, le fichier rendu est celui que le stack avait sans eux :

<details>
<summary><strong>Open WebUI</strong> : 18 variables</summary>

| Variable | Défaut | Description |
|---|---|---|
| `Artificial_Intelligence_Open_WebUI_enabled` | `false` | Déploie Open WebUI et son propre PostgreSQL, et enregistre sa clé dans LiteLLM. Un booléen. |
| `Artificial_Intelligence_Open_WebUI_secret_key` | aucun | **Obligatoire si activé, généré s'il n'est pas donné.** `WEBUI_SECRET_KEY`, qui signe les sessions : la changer déconnecte tous les comptes. |
| `Artificial_Intelligence_Open_WebUI_virtual_key` | aucun | **Obligatoire si activé, générée si elle n'est pas donnée** (`sk-` suivi de lettres et de chiffres). La **valeur** de la clé virtuelle d'Open WebUI, que le rôle enregistre lui-même dans LiteLLM sous l'alias `<hôte> - Open WebUI` (voir `Artificial_Intelligence_LiteLLM_key_alias_host`). Commence par `sk-`, au moins 16 caractères, aucun `;` (Open WebUI coupe ses clés sur ce caractère), ni la clé maîtresse ni celle de l'agent. |
| `Artificial_Intelligence_Open_WebUI_PostgreSQL_password` | aucun | **Obligatoire si activé, généré s'il n'est pas donné.** Le mot de passe de son rôle PostgreSQL, différent de celui du superutilisateur de son PostgreSQL. |
| `Artificial_Intelligence_Open_WebUI_PostgreSQL_superuser_password` | aucun | **Obligatoire si activé, généré s'il n'est pas donné.** Celui du superutilisateur de son PostgreSQL, qui ne sert qu'à un humain par `docker exec … psql`. |
| `Artificial_Intelligence_Open_WebUI_FQDN` | `false` | **Facultatif.** Le nom que le proxy inverse de l'appelant sert en HTTPS, sur lequel Open WebUI bâtit ses liens et n'accepte que lui comme origine. `false` : Open WebUI prend l'adresse sur laquelle on l'ouvre. |
| `Artificial_Intelligence_Open_WebUI_port_to_expose` | `3000` | Le port de l'hôte où Open WebUI est publié quand l'appelant ne donne **pas** de réseau publié, comme LibreChat : le cas du quickstart. Avec un réseau publié, son proxy inverse le joint par ce réseau, et ce port n'est publié que si `Artificial_Intelligence_host_ports_beside_reverse_proxy` le demande. |
| `Artificial_Intelligence_Open_WebUI_additional_origins` | `[]` | **Facultatif.** Les origines, écrites `schéma://hôte:port`, d'où Open WebUI accepte aussi un navigateur, en plus du nom ci-dessus : l'adresse de son port de l'hôte, quand l'appelant en publie un à côté du proxy inverse. Une fois un nom donné, sa connexion temps réel refuse toute autre origine, et une page ouverte ailleurs ne peut pas discuter. Lu seulement avec un nom. |
| `Artificial_Intelligence_Open_WebUI_reverse_proxy_labels` | `{}` | Les étiquettes du proxy inverse, un dictionnaire nom → valeur, écrites sur les conteneurs et sur le service Swarm. Vide, aucune. |
| `Artificial_Intelligence_Open_WebUI_PostgreSQL_superuser` | `postgres` | Le superutilisateur de son PostgreSQL, qui crée son rôle à l'initialisation. Doit différer de ce rôle. |
| `Artificial_Intelligence_Open_WebUI_PostgreSQL_user` · `Artificial_Intelligence_Open_WebUI_PostgreSQL_database` | `open_webui` · `open_webui` | Son rôle et sa base dans son propre PostgreSQL ; le nom de la base est tenu aux mêmes caractères que celui de LiteLLM. Lus, comme les deux mots de passe, à l'**initialisation** du volume seulement. |
| `Artificial_Intelligence_Open_WebUI_data_Docker_volume_name` | `Open_WebUI_data` | Le volume nommé de `/app/backend/data`, où sont les fichiers envoyés. |
| `Artificial_Intelligence_Open_WebUI_PostgreSQL_data_Docker_volume_name` | `Open_WebUI_PostgreSQL_data` | Le volume de son PostgreSQL, monté sur `/var/lib/postgresql`. |
| `Artificial_Intelligence_Open_WebUI_PostgreSQL_Docker_network_name` | `Open_WebUI_PostgreSQL` | Le réseau d'Open WebUI et de son PostgreSQL, et de rien d'autre. |
| `Artificial_Intelligence_Open_WebUI_PostgreSQL_memory_limit` | `false` | Aucune limite par défaut ; une chaîne (`1g`) limite son PostgreSQL à cette taille. |
| `Artificial_Intelligence_Open_WebUI_memory_limit` | `false` | Aucune limite par défaut ; une chaîne (`2g`) limite le service à cette taille. |
| `Artificial_Intelligence_Open_WebUI_gateway_key_models` | `[LLM, Auto-Pro, Auto-Flash, Auto-Flash-Lite, Auto-Code, Auto-Paid, Auto-Fiction, Fiction]` | Ce que sa clé peut appeler pour une conversation : la liste d'un compte LibreChat, pour les mêmes raisons, `Auto-Fiction` et `Fiction` compris (mais pas dans la liste de la connexion privée, dont la tête de `Auto-Fiction` n'est pas `Private-Data`). Les modèles qu'Open WebUI appelle par son nom pour ses documents, ses enregistrements et ses images, et les routeurs de ses images, de leur retouche et de sa voix avec le groupe de leurs membres (`Images`, `Image-Edit`, `TTS`), s'y ajoutent quoi qu'elle dise : chacun avec le réglage qui le demande. Le rôle remet la clé à cette liste à chaque passage ; `check_compose_template.py` tient le défaut aux groupes et aux routeurs du template. |
| `Artificial_Intelligence_Open_WebUI_embedding_model` | `gemini-embedding-2` | L'entrée d'embedding de ses documents, appelée par son nom : la mieux notée au MTEB multilingue des entrées `Private-Data` dont le quota gratuit encaisse une ingestion. Gratuite, en `Private-Data` ; le rôle exige la clé Gemini tant que c'est le défaut. En changer impose de réindexer chaque document, et n'atteint une instance déjà démarrée qu'une fois la ligne `rag.embedding_model` de sa table `config` supprimée (voir la note ci-dessous). |
| `Artificial_Intelligence_Open_WebUI_reranking_model` | `bge-reranker-v2-m3-axforge` | L'entrée `rerank` qui réordonne ce qu'une recherche a trouvé, et qui allume la recherche hybride, la seule qu'Open WebUI réordonne. Appelée par son nom, en `Private-Data` : ce sont des morceaux de documents, et `Auto-Rerank` mêle les deux groupes. Le rôle exige la clé AxForge tant que c'est le défaut ; aucune page lue ne dit que l'allocation gratuite d'AxForge couvre le reranking. `false` : aucun reranking. `check_compose_template.py` tient un défaut à une entrée `rerank` en `Private-Data` ([détail](OPEN_WEBUI.md#les-embeddings-et-le-reranking)). |
| `Artificial_Intelligence_Open_WebUI_image_edit_model` | `Auto-Image-Edit` | Le routeur de retouche d'images qu'appelle l'édition d'images d'Open WebUI (`ENABLE_IMAGE_EDIT`, `IMAGE_EDIT_*`, `IMAGES_EDIT_OPENAI_*`) : une image source et une consigne. Un routeur et non une entrée, et une invite avec son image n'est pas un document, donc `Auto-Image-Edit` va chez des fournisseurs en `Public-Data-Only`. Il n'existe que si la clé de Vercel AI Gateway est donnée : le rôle s'arrête sinon, en nommant le correctif, tant que c'est le défaut. `false` : pas de retouche d'images. La clé reçoit `Auto-Image-Edit` et `Image-Edit`. |
| `Artificial_Intelligence_Open_WebUI_image_model` · `Artificial_Intelligence_Open_WebUI_image_size` | `Auto-Image` · `1024x1024` | Le routeur d'images qu'appelle la génération d'images d'Open WebUI (`ENABLE_IMAGE_GENERATION`, `IMAGES_OPENAI_*`), et la taille demandée. Un routeur et non une entrée : une invite d'image n'est pas un document, et `Auto-Image` tient les deux groupes de données. `false` : pas de génération d'images. La clé reçoit `Auto-Image` et `Images`. |
| `Artificial_Intelligence_Open_WebUI_transcription_model` | `gemini-3-5-transcribe` | L'entrée `audio_transcription` qui transcrit la dictée et les fichiers audio, par son nom : un enregistrement est ce que les gens disent, et `Auto-STT` mêle les deux groupes (Groq est en `Public-Data-Only`). Gratuite, plafonnée en requêtes par jour par son entrée ; le rôle exige la clé Gemini tant que c'est le défaut. `false` : pas de transcription par la passerelle. |
| `Artificial_Intelligence_Open_WebUI_speech_model` · `Artificial_Intelligence_Open_WebUI_speech_voice` | `Auto-TTS` · `alloy` | Le modèle `audio_speech` qui lit les réponses à voix haute, et la voix. Le routeur, parce que ses membres sont tous des modèles de Gemini en `Private-Data` (le check le tient, et un membre d'un autre groupe le fait échouer) et que leurs limites gratuites sont basses ; la clé reçoit `Auto-TTS` et `TTS`. `alloy` est un nom d'OpenAI que LiteLLM traduit en voix de Gemini (`Kore`), lu dans son code et non essayé. `false` : pas de synthèse par la passerelle. |
| `Artificial_Intelligence_Open_WebUI_API_keys_enabled` | `false` | Permet de créer une clé d'API d'Open WebUI (`ENABLE_API_KEYS`) : à l'administrateur, et à un autre compte seulement si un groupe du panneau d'administration le lui permet. La synchronisation de dossier en demande une. Lu au **premier** démarrage seulement (voir la note ci-dessous). |
| `Artificial_Intelligence_Open_WebUI_private_data_connection_enabled` | `false` | Ajoute à Open WebUI une seconde connexion à la passerelle, sous une clé que le rôle enregistre sous l'alias `<hôte> - Open WebUI Private-Data` ; elle n'affiche que `<routeur>-private` pour chaque routeur de la liste ci-dessous. Lu au **premier** démarrage seulement ([détail](OPEN_WEBUI.md#la-seconde-connexion-private-data)). |
| `Artificial_Intelligence_Open_WebUI_private_data_routers` | `[Auto-Pro, Auto-Flash, Auto-Flash-Lite, Auto-Code]` | Les routeurs de cette connexion, parmi ces quatre, les seuls qui ont un jumeau privé. Sa clé tient le groupe `Private-Data` et, pour chacun, `<routeur>-private`, un routeur à part dont la cascade est la sienne réduite à ses membres `Private-Data`, dans son ordre : sa tête est privée par construction, et la clé ne tient aucun routeur public, dont LiteLLM ne vérifie pas la tête. Le rôle refuse de déployer quand la liste nomme un autre routeur, et quand un jumeau de la liste n'est pas servi ou n'a pas une tête `Private-Data` avec les clés de fournisseurs données ([détail](OPEN_WEBUI.md#la-seconde-connexion-private-data)). |
| `Artificial_Intelligence_Open_WebUI_private_data_virtual_key` | aucun | **Obligatoire si la connexion est activée, générée si elle n'est pas donnée.** La valeur de sa clé, aux mêmes règles que celle d'Open WebUI, et différente d'elle. |
| `Artificial_Intelligence_Open_WebUI_folder_sync_folders` | `[]` | **Facultatif.** Les dossiers de l'hôte que le service `open_webui_folder_sync` tient à jour, chacun dans une base de connaissances d'Open WebUI, montés en lecture seule sous `/sources/<nom>`. Chaque élément : `name` (lettres, chiffres, `-` et `_`, unique), `host_path` (chemin absolu, sans `:`), `knowledge_base_id` (la base, créée d'abord dans Open WebUI : la fin de son adresse, `/workspace/knowledge/<id>`) et, facultatif, `exclude` (les motifs des chemins à laisser de côté, relatifs au dossier, où `*` traverse aussi les `/` : `Brouillons/*` ; les fichiers cachés et les verrous d'Office `~$...` sont ignorés de toute façon). Vide : pas de synchronisation. Non vide, elle demande la clé suivante et `Artificial_Intelligence_Open_WebUI_API_keys_enabled: true` ([détail](OPEN_WEBUI.md#des-dossiers-tenus-à-jour-dans-des-bases-de-connaissances)). |
| `Artificial_Intelligence_Open_WebUI_folder_sync_API_key` | `false` | La clé d'API d'Open WebUI d'un compte qui peut écrire dans ces bases, créée dans les réglages de ce compte. Un secret, à donner depuis le vault. |
| `Artificial_Intelligence_Open_WebUI_folder_sync_user` | `false` | Le compte `uid:gid` qui lit les dossiers, un pour tous, quand celui de l'image (uid 1000) ne le peut pas. `false` : celui de l'image. |
| `Artificial_Intelligence_Open_WebUI_folder_sync_interval` | `15m` | Tous les combien la synchronisation repasse : une durée (`30s`, `15m`, `1h`, `1d`) ou une ligne cron. Un passage qui ne trouve rien de changé n'envoie aucun fichier. |
| `Artificial_Intelligence_Open_WebUI_folder_sync_Docker_network_name` | `Knowledge_sync` | Le réseau que la synchronisation partage avec Open WebUI, et personne d'autre. |

</details>

> [!WARNING]
> **Une variable du rôle ne fait qu'amorcer un réglage d'Open WebUI.** Le rôle écrit `ENABLE_PERSISTENT_CONFIG=true` :
> les réglages du panneau d'administration survivent aux redémarrages, rangés dans la table `config` de sa base, une
> ligne par clé, que chaque démarrage complète depuis les variables pour les clés qui lui manquent, et qui fait foi
> ensuite. Changer plus tard la clé de la passerelle, le modèle d'embedding, le reranker, le modèle de retouche d'images, l'interrupteur de Docling ou
> de SearXNG ou le nom publié n'atteint donc une instance en service que par le panneau, ou après avoir supprimé la
> ligne de sa clé (`DELETE FROM config WHERE key = '…'`, puis un redémarrage, qui la réécrit depuis la variable). Les clés de chaque variable et la commande sont dans
> [« Une variable du rôle contre un réglage enregistré »](OPEN_WEBUI.md#une-variable-du-rôle-contre-un-réglage-enregistré).

<details>
<summary><strong>SearXNG et son Valkey</strong> : 9 variables</summary>

| Variable | Défaut | Description |
|---|---|---|
| `Artificial_Intelligence_SearXNG_enabled` | `false` | Déploie SearXNG et son Valkey ; Open WebUI cherche alors par lui, et LibreChat le trouve comme fournisseur de recherche. Un booléen. |
| `Artificial_Intelligence_SearXNG_secret_key` | aucun | **Obligatoire si activé, généré s'il n'est pas donné.** `SEARXNG_SECRET`. |
| `Artificial_Intelligence_SearXNG_FQDN` | `false` | **Facultatif.** Le nom que le proxy inverse sert en HTTPS, pour qu'une personne cherche avec lui ; il demande le réseau publié. `false` : SearXNG n'est joint que par Open WebUI et LibreChat. |
| `Artificial_Intelligence_SearXNG_reverse_proxy_labels` | `{}` | Comme celles d'Open WebUI, écrites seulement quand le nom ci-dessus est donné. |
| `Artificial_Intelligence_SearXNG_port_to_expose` | `8888` | Le port de l'hôte où SearXNG est publié quand le nom ci-dessus n'est pas donné, pour qu'on cherche avec lui depuis le réseau local, et à côté du proxy inverse quand `Artificial_Intelligence_host_ports_beside_reverse_proxy` le demande. `8888` est celui de la documentation de SearXNG. |
| `Artificial_Intelligence_SearXNG_cache_Docker_volume_name` | `SearXNG_cache` | Le volume nommé de `/var/cache/searxng`, que l'image déclare. |
| `Artificial_Intelligence_SearXNG_memory_limit` · `Artificial_Intelligence_SearXNG_Valkey_memory_limit` | `false` | Aucune limite par défaut. |
| `Artificial_Intelligence_SearXNG_settings_file_name` · `Artificial_Intelligence_SearXNG_limiter_file_name` | `SearXNG_settings.yml` · `SearXNG_limiter.toml` | Les deux fichiers copiés de `files/searxng/` sur le nœud et montés comme configurations Docker nommées d'après leur contenu ; leurs chemins, sommes de contrôle et noms Docker en dérivent. |
| `Artificial_Intelligence_web_search_Docker_network_name` | `Web_search` | Le réseau de SearXNG et de ses clients, Open WebUI et LibreChat. |
| `Artificial_Intelligence_SearXNG_Valkey_Docker_network_name` | `SearXNG_Valkey` | Le réseau de SearXNG et de son Valkey, et de rien d'autre. |

</details>

<details>
<summary><strong>Docling</strong> : 3 variables</summary>

| Variable | Défaut | Description |
|---|---|---|
| `Artificial_Intelligence_Docling_enabled` | `false` | Déploie Docling ; Open WebUI lui confie alors l'extraction de ses documents. Son image pèse environ 8 Go, et Open WebUI est son seul client. Un booléen. |
| `Artificial_Intelligence_Docling_memory_limit` | `false` | Aucune limite par défaut. Il charge ses modèles en mémoire, une fois par processus de travail (`6g` en exemple). |
| `Artificial_Intelligence_document_extraction_Docker_network_name` | `Document_extraction` | Le réseau de Docling et d'Open WebUI, et de rien d'autre. |

</details>

> [!NOTE]
> `false` et non `''` pour les deux réseaux publiés plus haut, et pour le jeton GitHub facultatif de l'agent Claude Code :
> ansible-core 2.19 refuse un test de vérité sur autre chose qu'un booléen, donc « renseigné » s'écrit
> `is string`.

Les secrets qui doivent différer entre eux (le mot de passe du superutilisateur et celui du rôle de LiteLLM, la clé de sel et la clé maîtresse, la clé virtuelle de l'agent et la clé maîtresse, la clé d'Open WebUI et ces deux clés, le mot de passe d'Open WebUI et ceux de PostgreSQL) sont comparés après que chacun a été reconnu comme fourni, et **pas avec `--check`** : un appelant dont la récupération des secrets ne peut pas lire le vault pendant un essai à blanc met un même substitut à la place de tous, et ces substituts sont alors égaux sans qu'aucun secret ne soit faux. Que chacun soit fourni, lui, est vérifié aussi avec `--check`.

> [!WARNING]
> Les deux réseaux se renseignent **ensemble ou pas du tout**, et le rôle le refuse autrement : n'en donner qu'un
> produit soit un `docker-compose` qui référence un réseau non déclaré -- que l'orchestrateur ne signale
> qu'au déploiement -- soit un réseau déclaré que personne n'utilise.

> [!NOTE]
> Trois ports hôte apparaissent dans ce rôle : le `4000` de LiteLLM, le `20128` d'OmniRoute et
> le `3080` de LibreChat, chacun sous mot de passe ou compte nominatif -- voir [pourquoi](GATEWAY.md#la-passerelle-et-sa-base)
> chacun est une exception plutôt qu'une habitude. Les autres services internes se joignent par le réseau
> du stack, et les interfaces web pensées pour passer par un reverse proxy, Open WebUI et SearXNG, le font par
> celui de l'appelant. Le jour où un autre port devra malgré tout être publié, il faudra qu'il esquive la liste
> `kRestrictedPorts` de Chromium -- un port restreint est refusé *dans* le navigateur, avant que la
> connexion ne le quitte, donc le service reste sain et ses journaux restent vides.

## Les secrets générés

Un secret du stack que l'appelant ne donne pas est généré, une fois, par `ansible.builtin.password`, dans `Artificial_Intelligence_generated_secrets_host_directory` : **sur la machine qui lance Ansible**, un dossier par hôte de l'inventaire en `0700`, un fichier par secret en `0600`, des lettres et des chiffres seulement. Chaque exécution relit les fichiers, donc les valeurs ne changent pas.

| Secret | Forme générée |
| --- | --- |
| `..._PostgreSQL_password` · `..._PostgreSQL_superuser_password` · `..._Redis_password` · `..._Qdrant_API_key` | 32 caractères |
| `..._LiteLLM_master_key` | `sk-` et 40 caractères : LiteLLM refuse une clé maîtresse qui ne commence pas ainsi |
| `..._LiteLLM_salt_key` | 40 caractères |
| `..._LiteLLM_UI_password` · `..._OmniRoute_dashboard_password` | 24 caractères : ce sont ceux qu'une personne saisit |
| `..._LibreChat_creds_key` · `..._LibreChat_creds_IV` | 64 et 32 chiffres hexadécimaux, les 32 et 16 octets que LibreChat lit, **LibreChat activé seulement** |
| `..._LibreChat_JWT_secret` · `..._LibreChat_JWT_refresh_secret` | 64 caractères, **LibreChat activé seulement** |
| `..._LibreChat_voice_key` | `sk-` et 40 caractères, **LibreChat activé seulement** : LiteLLM refuse une clé virtuelle qui ne commence pas ainsi |
| `..._Claude_code_virtual_key` | `sk-` et 40 caractères, **agent activé seulement** : LiteLLM refuse une clé virtuelle qui ne commence pas ainsi |
| `..._Open_WebUI_virtual_key` | `sk-` et 40 caractères, **Open WebUI activé seulement**, pour la même raison |
| `..._Open_WebUI_secret_key` · `..._Open_WebUI_PostgreSQL_password` · `..._Open_WebUI_PostgreSQL_superuser_password` | 64, 32 et 32 caractères, **Open WebUI activé seulement** |
| `..._Open_WebUI_private_data_virtual_key` | `sk-` et 40 caractères, **seconde connexion d'Open WebUI activée seulement** ; le fichier garde les 40 caractères, sans le `sk-` |
| `..._SearXNG_secret_key` | 64 caractères, **SearXNG activé seulement** |

* **Une valeur donnée l'emporte, d'où qu'elle vienne** (vault, inventaire, paramètre du rôle) : le rôle ne génère que ce qui n'est pas défini, et ne touche pas à une valeur que l'appelant a laissée vide, que les vérifications du rôle refusent comme avant.
* **Les clés des fournisseurs n'en font pas partie** : seul l'appelant peut en obtenir une.
* **Un nœud de sortie secondaire** (`Artificial_Intelligence_secondary_egress_node: true`) ne génère que le mot de passe du tableau de bord d'OmniRoute : c'est le seul secret de ce qu'il déploie.
* **Conserver le dossier.** La clé de sel de LiteLLM chiffre ce que la passerelle enregistre, la clé de LibreChat ce que LibreChat enregistre, et ni l'une ni l'autre ne peut changer une fois que quelque chose est chiffré dessous. Les perdre perd l'accès à ces données, et une nouvelle exécution en générerait d'autres, par-dessus une base qui garde les anciennes.
* **Un essai à blanc (`--check`) écrit ces fichiers**, puisque le rendu du fichier compose en a besoin pour être le même que celui d'un vrai déploiement.
* **Chaque tâche qui tient une valeur est en `no_log`**, et le rôle n'en imprime aucune : il dit seulement où le dossier se trouve.
* Les mots de passe des deux interfaces, de LiteLLM et d'OmniRoute, se lisent dans leur fichier : `cat <dossier>/LiteLLM_UI_password`.

## Utiliser son propre déployeur

Sans `Artificial_Intelligence_Docker_stack_deployment_role_name`, ce rôle déploie le stack lui-même, avec Docker Compose (`tasks/deploy_with_Docker_Compose.yml`) : il rend le fichier compose en `0600` et `diff: false`, lance `community.docker.docker_compose_v2` avec `pull: always`, `remove_orphans` et `wait: true` (borné par `Artificial_Intelligence_Docker_stack_deployment_timeout_in_seconds`), et ne rend la main que quand chaque service tourne, et est sain quand il a un healthcheck. Il lui faut Docker Compose version 2 sur le nœud géré, et `community.docker` 3.8 au moins.

Sur un nœud de sortie secondaire, le même déployeur, intégré ou celui de l'appelant, reçoit le même appel, avec `Artificial_Intelligence_secondary_egress_node_Docker_stack_name` pour `Docker_stack_name` : le gabarit ne rend alors que `omniroute` et `egress_relay`.

Le déployeur intégré **ne pose pas** `Docker_stack_first_deployment` ni `Docker_stack_deployment_state`, que rien dans ce rôle ne lit. Il ne fait **que** Compose : un Swarm passe son propre rôle, comme avant.

`Artificial_Intelligence_Docker_stack_deployment_role_name` nomme alors celui qui s'en charge, et ce rôle-là doit :

1. **rendre `{{ Docker_compose_file_name }}.j2` depuis le `templates/` de son appelant**, c'est-à-dire
   depuis celui du rôle Artificial Intelligence. C'est le point qui fait tenir tout le reste : un dépôt peut fournir un stack
   sans fournir la mécanique qui le déploie ;
2. lire `Docker_stack_name`, `Docker_compose_file_destination_path` et
   `Docker_compose_file_destination_directory`, que `tasks/main.yml` lui passe en paramètres
   d'`include_role`. Les deux autres qu'il reçoit par le même chemin, les sommes de contrôle des
   configurations montées, ne lui demandent rien : c'est le template qui les lit ;
3. écrire le fichier rendu en **`0600` et avec `diff: false`**. Il porte en clair les secrets des
   services, qu'Ansible y interpole -- mots de passe des bases et des interfaces, clé maîtresse de la
   passerelle, clés des fournisseurs, clés et jetons des services. `/tmp` est le premier endroit où
   tout compte de la machine regarde, et `--diff` imprimerait le fichier *entier* dans la sortie du
   run, donc dans tout ce qui la capture ;
4. **récupérer les images à chaque exécution**, puisque la plupart des images du stack flottent.
   `docker stack deploy` résout les empreintes à chaque appel ; Compose, lui, ne télécharge une image
   que si elle manque en local, et un déployeur Compose doit donc la récupérer explicitement
   (`docker compose pull`, `pull: always`). Sans cela, une image sans tag garde la première qu'elle a
   eue, pour toujours.

> [!IMPORTANT]
> Et une cinquième obligation, qui pèse sur l'**appelant** et non sur le rôle nommé : **ce que ce rôle-là
> exige en plus, c'est à l'appelant de le fournir.** Ni ce rôle-ci ni ses `assert` ne peuvent le deviner —
> le rôle de déploiement est désigné par une variable, donc son contenu est inconnu au moment où les
> vérifications tournent.

Ce n'est pas théorique : un rôle de déploiement peut remplir les obligations ci-dessus **sans
modification** et lire pourtant une variable qu'il ne définit pas, déclarée dans les `vars:` du playbook
qui l'appelle d'habitude. Elle est alors en portée quand c'est ce playbook qui appelle, et **absente
partout ailleurs**. Un appelant qui ne la déclare pas échoue au déploiement, sur une variable non
définie, à l'intérieur d'un rôle d'un autre dépôt, portant un nom qui n'apparaît nulle part dans l'appel
qu'il a écrit.

Un rôle nommé rend en plus deux faits que les issues de service voudront lire :
`Docker_stack_first_deployment`, qui dit si le stack est déployé pour la première fois sur cette machine,
et `Docker_stack_deployment_state`.

> [!NOTE]
> **Ce rôle demande au rôle de déploiement d'attendre que le stack ait convergé**, avec
> `Docker_stack_deployment_detached: false` et `Docker_stack_deployment_timeout_in_seconds` (`1800`, la valeur de `Artificial_Intelligence_Docker_stack_deployment_timeout_in_seconds`), les
> deux paramètres par lesquels un rôle de déploiement Swarm attend que chaque service tourne, et soit sain
> quand il a un healthcheck, avant de rendre la main. Tout ce qui suit le déploiement parle à ce qu'il
> vient de déployer : l'API d'administration de LiteLLM, puis `docker exec` dans LibreChat et sa MongoDB.
> Un rôle de déploiement qui ne connaît pas ces deux paramètres les ignore ; l'attente décrite juste
> après reste alors la seule protection.

**Le rôle attend ensuite lui-même la passerelle**, une seule fois, avant d'appeler son API
d'administration : il interroge `/health/readiness`, qui ne teste que la connexion à la base et n'appelle
aucun modèle, pendant trois minutes au plus (36 essais, 5 secondes d'écart). Un premier démarrage a été
mesuré à environ 45 secondes, le temps des migrations de Prisma. L'attente n'est sautée qu'en `--check` :
chaque déploiement appelle la passerelle, ne serait-ce que pour enregistrer la clé vocale de LibreChat.
