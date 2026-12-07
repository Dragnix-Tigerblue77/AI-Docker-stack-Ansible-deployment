<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

# LibreChat : l'interface humaine du stack

[README](../README.md) · [Services](SERVICES.md) · [Variables](VARIABLES.md) · [Passerelle](GATEWAY.md) · [Routage](ROUTING.md) · [Fournisseurs](PROVIDERS.md) · [Catalogue](CATALOG.md) · [Veille](DRIFT.md) · **LibreChat** · [Open WebUI](OPEN_WEBUI.md) · [Claude Code](CLAUDE_CODE.md) · [Exploitation](OPERATIONS.md)

> [!NOTE]
> LibreChat est le service que les personnes ouvrent dans un navigateur ; il parle à la passerelle, jamais directement aux fournisseurs.

## Sommaire

- [Ce que le rôle déploie](#ce-que-le-rôle-déploie)
- [La recherche web par SearXNG](#la-recherche-web-par-searxng)
- [Ce que LibreChat sait appeler, type de modèle par type de modèle](#ce-que-librechat-sait-appeler-type-de-modèle-par-type-de-modèle)

## Ce que le rôle déploie

> [!NOTE]
> **LibreChat est déployé par défaut, et `Artificial_Intelligence_LibreChat_enabled: false` le retire avec sa base**,
> pour un appelant qui sert ses personnes par [Open WebUI](OPEN_WEBUI.md) seul. Rien de ce qui suit n'est alors rendu
> ni demandé. Ce que retirer laisse en place est dans [les variables](VARIABLES.md#variables-du-rôle).

**`librechat.yaml` (`files/librechat/`) est copié, pas rendu.** Rien n'y a besoin de Jinja, et il ne
porte aucun secret : son `apiKey` vaut `"user_provided"`, chaque compte LibreChat
saisissant lui-même sa propre clé de la passerelle, par l'**engrenage à côté du nom de l'endpoint** (ou, pour un compte qui porte `gateway_key: true`, une clé que le rôle fait et range lui-même, voir [la passerelle](GATEWAY.md#un-compte-par-personne-pas-une-paire-figée)) (tant qu'aucune clé n'est saisie, LibreChat répond « Aucune clé trouvée » et ne montre que la liste `default` du fichier ; avec une clé il liste les modèles de la passerelle) -- Ansible n'a rien à y interpoler. Repris du POC
fonctionnel de tigerblue77, avec trois corrections : deux identifiants de modèles absents du
`model_list` réel de la passerelle, et une `apiKey` qui portait la clé maîtresse de la passerelle plutôt qu'une
clé virtuelle dédiée.

> [!IMPORTANT]
> **L'inscription est fermée.** Le port `3080` est publié sur le LAN, et une inscription ouverte y
> donnerait à n'importe qui sur le réseau un accès aux quotas gratuits de la passerelle.

> [!IMPORTANT]
> **Les quatre secrets de chiffrement sont obligatoires.** Sans eux, LibreChat en génère des temporaires
> au premier démarrage et les écrit dans son propre volume -- ce que sa documentation déconseille
> explicitement en production, précisément parce que rien ne les vaulte nulle part.

**Les comptes de `Artificial_Intelligence_LibreChat_users` se créent tout seuls.** Une fois le stack
déployé, le rôle exécute lui-même `npm run create-user` dans le conteneur `librechat` pour chaque entrée,
puis promeut `ADMIN` celles qui portent `admin: true` par une écriture directe dans MongoDB
(`mongosh ... updateOne`) plutôt que de compter sur le comportement « le premier compte est admin » de
LibreChat -- des retours d'expérience amont le signalent silencieusement inopérant, ce qui en aurait fait
une hypothèse plutôt qu'un fait. Un compte qui existe déjà n'est pas touché (`create-user` le refuse, et le
rôle lit ce refus sur la sortie standard comme sur la sortie d'erreur), donc un compte créé à la main avant
le premier passage reste intact. La promotion filtre sur l'e-mail en minuscules, LibreChat les stockant
ainsi. Le mot de passe voyage en argument de la commande : la tâche est en `no_log`, ce qui le garde hors
des journaux d'Ansible, mais il reste visible un instant dans la liste des processus du conteneur.

Techniquement, ces tâches tiennent au comportement de LibreChat et de Docker :

- **`create-user` se bloque si on lui répond par une entrée standard multi-lignes.** Le script ouvre
  une nouvelle interface `readline` par question et la ferme aussitôt après ; si toute la réponse
  arrive d'un coup (comme le fait un `docker exec -i` alimenté par un `printf | ...`), les lignes au-delà
  de la première se perdent entre deux interfaces, et le script attend indéfiniment une question à
  laquelle il a déjà, sans le savoir, reçu une réponse. La solution qui évite complètement le problème :
  passer le mot de passe en 4ᵉ argument positionnel et `--email-verified=true` en option, ce que le
  script lit avant de songer à demander l'un ou l'autre -- aucune invite ne se déclenche.
- **Le conteneur est trouvé par une étiquette que le template pose lui-même**,
  `artificial_intelligence.service=librechat`, et non par un nom deviné ni par une étiquette du
  déployeur. Le nommage ne fait contrat nulle part -- Compose écrit `<projet>-<service>-<n>`, Swarm
  `<stack>_<service>.<n>.<id de tâche>` -- et les étiquettes que chaque déployeur pose ne sont pas les
  mêmes non plus : `com.docker.compose.*` sous `docker compose up`, `com.docker.swarm.*` et
  `com.docker.stack.namespace` sous `docker stack deploy`, sans une seule de l'autre famille dans un
  cas comme dans l'autre. Ce filtre lisait la paire Compose jusqu'à ce qu'un déploiement Swarm en aval
  le mesure sur son nœud géré : la panne est **muette**, le filtre ne correspond à rien, le bloc se
  saute exactement comme son `when` le prévoit, et LibreChat monte sans aucun des comptes pendant
  que `ALLOW_REGISTRATION` vaut `false` -- une interface de chat où personne ne peut se connecter,
  sans que rien n'ait échoué.

  Les deux étiquettes sont déclarées dans le template sous `labels` et **non** sous `deploy.labels`,
  pour qu'elles se posent sur le **conteneur** : `deploy.labels` étiquette l'objet *service*, `labels`
  les conteneurs, et `docker compose up` comme `docker stack deploy` les y posent. Rien ne change pour
  la cible Compose -- Compose les applique comme avant, et ses propres étiquettes canoniques sont
  toujours là, simplement ce n'est plus elles que cette tâche lit.

- **Cela suppose toujours un nœud unique.** Sous un Swarm multi-nœuds, le nœud qui exécute cette tâche
  n'est pas forcément celui qui héberge le conteneur `librechat`, et ce rôle n'interroge pas l'API
  Swarm pour le savoir : il ne trouve alors rien et se saute proprement plutôt que d'agir sur le démon
  du mauvais nœud. Cela reste à faire le jour où la cible est un Swarm multi-nœuds.

Sous Compose, un filtre sur les étiquettes `com.docker.compose.*` trouverait le conteneur ; c'est sous Swarm
qu'il ne trouverait rien, d'où l'étiquette que le template pose lui-même.

## La recherche web par SearXNG

Quand l'appelant déploie SearXNG (`Artificial_Intelligence_SearXNG_enabled`), LibreChat le trouve comme fournisseur de
recherche : le conteneur reçoit `SEARXNG_INSTANCE_URL`, la variable que LibreChat lit par défaut, rejoint le réseau de la
recherche web, et `librechat.yaml` exempte `searxng:8080` de la protection contre les adresses privées
(`webSearch.allowedAddresses`), sans laquelle LibreChat refuse l'instance. Sans SearXNG, la variable n'est pas posée et
rien ne change.

> [!WARNING]
> **La recherche web de LibreChat ne répond pas encore toute seule.** Elle exige aussi un extracteur de pages --
> Firecrawl, Serper, Tavily ou Keenable --, et le stack n'en déploie aucun : chaque compte en choisit un dans la fenêtre
> de la recherche web. Keenable fonctionne sans clé, et reçoit alors les adresses des pages trouvées. Le détail est dans
> [« La recherche web par SearXNG »](OPEN_WEBUI.md#la-recherche-web-par-searxng).

## Ce que LibreChat sait appeler, type de modèle par type de modèle

La règle du dépôt : un client est branché, par la passerelle, à chaque type de modèle qu'elle sert et que ce client sait utiliser. Voici où en est LibreChat (documentation de LibreChat lue le 2026-12-02).

| Type de modèle | Branché ? | Comment, ou pourquoi pas |
| --- | --- | --- |
| Conversation | oui | l'endpoint `LiteLLM Homelab` de `librechat.yaml` |
| Images | oui | l'outil d'agent « OpenAI Image Tools » lit `IMAGE_GEN_OAI_BASEURL` (la passerelle) et `IMAGE_GEN_OAI_MODEL` (`Auto-Image`), posés par le gabarit ; `IMAGE_GEN_OAI_API_KEY` reste vide, de sorte que chaque compte saisit sa propre clé, la clé de la passerelle qu'il a déjà, quand il ajoute l'outil à un agent. La clé doit tenir `Auto-Image` et `Images` (`Artificial_Intelligence_LibreChat_gateway_key_models`). L'outil enverra des paramètres de modèles OpenAI (`size`, `quality`, `background`) que la passerelle laisse tomber (`drop_params`) quand le modèle ne les a pas : cela n'a pas été essayé |
| Transcription et synthèse vocale | oui | le bloc `speech:` de `librechat.yaml` : `speech.stt.openai` (modèle `Auto-STT`, route `http://litellm:4000/v1/audio/transcriptions`) et `speech.tts.openai` (modèle `Auto-TTS`, route `.../audio/speech`, douze voix d'OpenAI que LiteLLM traduit en voix de Gemini). Le `url` est la route entière et non une base comme le `baseURL` du chat (lu dans `TTSService.js` et `STTService.js` de LibreChat), et `allowedAddresses: ["litellm:4000"]` exempte la passerelle de la protection contre les adresses privées. **Une clé partagée par tous les comptes** : l'`apiKey` d'un service vocal est une clé du serveur, `${GATEWAY_SPEECH_API_KEY}`, sans équivalent de `user_provided` (décidé par le mainteneur le 2026-12-02). La consommation de la voix n'est donc pas attribuée par compte, ce que la règle « une identité par compte » garde pour le chat ; ce qui borne ce partage est la liste de la clé, `Artificial_Intelligence_LibreChat_voice_key_models` (`Auto-STT`, `Auto-TTS` et les groupes `STT` et `TTS` de leurs membres), qui n'atteint rien d'autre. Le rôle l'enregistre lui-même sous l'alias `<hôte> - LibreChat voice` ; sa valeur est donnée par l'appelant ou générée. Les routeurs de voix mêlent les deux groupes de données (`Auto-STT` tient Groq), comme les routeurs de conversation que LibreChat appelle déjà. La lecture à voix haute n'a pas été essayée de bout en bout : LibreChat reçoit du WAV de la passerelle, ce que son code ne dit pas qu'il lit |
| Retouche d'images | oui, par `Auto-Image` | LibreChat n'a pas de réglage de modèle pour l'édition : son outil `image_edit_oai` poste vers `/images/edits`, sans masque, à la même adresse et avec le même modèle que la génération (`IMAGE_GEN_OAI_MODEL`, `Auto-Image`). Ses retouches vont donc à `Auto-Image`, dont les membres qui ne savent pas retoucher échouent avant qu'un Kontext réponde ; `Auto-Image-Edit`, le routeur de la retouche, n'est atteint par aucun réglage de LibreChat. Rien n'a été essayé |
| Reclassement | non | le seul reclasseur de LibreChat sert la recherche web (`webSearch.jinaApiUrl`, `rerankerType`), qui demande aussi un moteur de recherche et un extracteur de pages que la pile ne déploie pas ; le nom du modèle envoyé n'y est pas réglable |
| Modération | non | `OPENAI_MODERATION_*` attend le format et le modèle de modération d'OpenAI ; les modèles de modération de la passerelle sont des classifieurs d'injection de prompt (Llama Prompt Guard), qui ne répondent pas ainsi |
| OCR | non, à décider | `ocr:` de `librechat.yaml` accepte une adresse de base, mais sa clé est aussi une clé du serveur, comme pour la voix |
| Décisions, extraction, temps réel, vidéo | non | LibreChat n'a pas de réglage pour des appels typés (`/v1/systemone`, `/v1/extraction`), ni de mode temps réel pour un endpoint personnalisé, ni de génération vidéo |
