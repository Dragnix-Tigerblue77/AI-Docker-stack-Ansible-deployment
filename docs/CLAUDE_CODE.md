<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

# L'agent Claude Code

[README](../README.md) · [Services](SERVICES.md) · [Variables](VARIABLES.md) · [Passerelle](GATEWAY.md) · [Routage](ROUTING.md) · [Fournisseurs](PROVIDERS.md) · [Catalogue](CATALOG.md) · [Veille](DRIFT.md) · [LibreChat](LIBRECHAT.md) · [Open WebUI](OPEN_WEBUI.md) · **Claude Code** · [Exploitation](OPERATIONS.md)

> [!NOTE]
> Un conteneur Claude Code déployé avec le stack, qui appelle la passerelle LiteLLM avec sa propre clé virtuelle.
> Il est facultatif : `Artificial_Intelligence_Claude_code_enabled: false` le retire.

## Sommaire

- [Ce que le rôle déploie](#ce-que-le-rôle-déploie)

## Ce que le rôle déploie

Déployé **tel quel** depuis l'image que publie `Claude-Code-Docker-container`
(`ghcr.io/dragnix-tigerblue77/claude-code-docker-container`), écrite sans tag comme les autres images
qui ne sont pas des bases de données : le déployeur la récupère à chaque exécution, sans variable ni
épinglage de notre côté. Rien n'est construit ici.

**Ce que « sans tag » veut dire pour cet agent.** Le tag `latest` de cette image suit le canal `stable` de
npm, pas son canal `latest` : la version de Claude Code qu'il porte a quelques publications de retard, voulu
par le dépôt amont. Un déploiement qui trouve une nouvelle image recrée le conteneur et met fin au
processus `claude` en cours ; l'état de la conversation est dans le volume du répertoire personnel, et
`claude --continue` la reprend. Pour revenir en arrière, écrire la version dans la ligne `image:` du
template (`...:<version>`) le temps de corriger.

**Ce que l'image apporte, et ce qu'elle n'apporte pas.** Mesuré le 2026-10-10 dans l'image publiée
(Claude Code 2.1.287 ; le tag bouge, le README du dépôt amont fait foi) : l'utilisateur non-root `node`,
`/workspace` comme répertoire de travail, l'auto-updater désactivé, `git`, `ripgrep`, `jq` et `less`. Elle ne
porte ni `gh`, ni `ansible-core` (ni `python3`, ni `pip3`), ni client `docker`, ni `build-essential`, ni
`curl`, ni `procps`, c'est-à-dire les outils du travail d'infrastructure. Les avoir dans
l'agent passe par l'image publiée elle-même, ou par une image dérivée publiée à part.

**Déployé comme les autres conteneurs, sans étape manuelle.** Le stack démarre avec l'agent : l'option
`Artificial_Intelligence_Claude_code_enabled` n'existe que pour qu'un appelant qui n'en veut
pas le retire (`false`). Le dossier de travail et la clé virtuelle de l'agent n'ont rien à préparer à la main : le
rôle déclare l'un comme volume nommé et enregistre l'autre dans LiteLLM.

**Le dossier de travail est un volume nommé par défaut.** `Artificial_Intelligence_Claude_code_workspace_directory`
vaut `false` (« non fourni ») et `/workspace` est alors le volume
`Claude_code_workspace`, déclaré avec les autres : rien à préparer
sur l'hôte. Le `Dockerfile` amont crée `/workspace` et le donne à l'utilisateur `node` avant de passer
sous cet utilisateur, et Docker initialise un volume nommé vide depuis le contenu de l'image à ce chemin :
le dossier est donc inscriptible par `node` (lu dans le `Dockerfile`, pas mesuré avec un démon). Le
volume du répertoire personnel reste un volume à part : l'un tient la session, l'autre le travail. Une
chaîne à la place est un chemin absolu de l'hôte, monté en bind ; le rôle ne le crée pas -- il doit
exister, et être inscriptible par `node` (uid 1000 dans l'image) -- et refuse un chemin vide ou relatif,
qu'un orchestrateur lirait comme un nom de volume. Passer d'un mode à l'autre change l'endroit où l'agent
travaille : le contenu de l'un n'est pas recopié dans l'autre.

**Le rôle enregistre lui-même la clé virtuelle de l'agent dans LiteLLM.** La **valeur** de
`Artificial_Intelligence_Claude_code_virtual_key` reste un secret de l'appelant, vaulté et
interpolé dans le fichier compose comme les autres (même `$` doublé, même chaîne JSON). Une fois LiteLLM
prêt (l'attente décrite dans [la section sur le déploiement](VARIABLES.md#utiliser-son-propre-déployeur), trois minutes au plus), le rôle demande à `GET /key/info` si cette clé existe -- par
son SHA-256, ce que LiteLLM stocke, pour que le secret n'apparaisse pas dans l'URL -- puis, si elle est
inconnue (404) ou signalée supprimée, la crée par `POST /key/generate` avec cette valeur dans `key`, le
`key_alias` `<hôte> - Claude Code` (voir `Artificial_Intelligence_LiteLLM_key_alias_host`) et pour liste blanche l'alias du modèle
(`Artificial_Intelligence_Claude_code_model`), les routeurs de
`Artificial_Intelligence_Claude_code_additional_models`, celui du mode automatique
(`Artificial_Intelligence_Claude_code_auto_mode_model`) et le groupe `Code-Agent`. Les appels s'authentifient
avec la clé maîtresse, que l'agent ne détient jamais, et leurs tâches sont en `no_log`.

**Le groupe `Code-Agent` est ce qui fait fonctionner les cascades.** Avant chaque secours, LiteLLM vérifie que la
clé qui appelle a le droit d'appeler le modèle suivant, et saute celui qu'elle n'autorise pas (lu dans son code,
`litellm/router_utils/fallback_event_handlers.py`). Une clé limitée aux noms
des routeurs n'atteint donc que la tête de chaque cascade : quand elle échoue, l'erreur revient à l'agent sans
qu'aucun autre modèle soit essayé. Le groupe réunit les membres de la cascade de `Auto-Code-Agent`, et eux seuls :
les modèles qui acceptent des appels d'outils stricts sur 128 000 jetons de contexte au moins, sans lesquels
l'agent ne peut rien faire. `check_compose_template.py` tient chaque membre de cette cascade dans le groupe, et
aucune autre entrée. Le groupe `LLM`, que tiennent les clés LibreChat, serait trop large ici : il contient aussi des
modèles qui ne prennent pas d'outils. Un routeur que l'agent demande par son nom (`/model Auto-Flash`) garde sa
tête, appelée par le nom du routeur, puis ne bascule que sur des modèles du groupe.

**Le rôle remet la liste et l'alias de la clé à niveau à chaque passage.** Si la clé existe déjà avec une autre liste
ou un autre alias, il les remplace par `POST /key/update`, qui prend le même SHA-256 ; un passage qui la trouve à niveau ne change rien. Un
changement de `Artificial_Intelligence_Claude_code_additional_models` atteint donc l'agent au passage suivant,
sans rien supprimer à la main. **Faire tourner la clé**, c'est changer sa valeur et redéployer : LiteLLM ne donne un
alias qu'à une clé, donc le rôle **supprime** d'abord toute autre clé qui porte celui de l'agent, l'ancienne comme une
clé faite à la main sous ce nom, puis enregistre la nouvelle. Si LiteLLM refuse un appel, la dernière tâche échoue en
disant ce qu'il a répondu, la clé et la clé maîtresse masquées. Le conteneur peut
démarrer quelques secondes avant que sa clé existe : il n'appelle la passerelle que lorsqu'on s'en sert,
et sa politique de redémarrage (`any`) le relance s'il sort entre-temps. Le rôle saute ces tâches avec
`--check` : le stack n'y est que rendu, il n'y a pas de LiteLLM à interroger.

Les champs de la requête (`key`, `key_alias`, `models`, le préfixe `sk-` et les 16 caractères minimum, le
`404` de `/key/info` pour une clé inconnue, le SHA-256 en paramètre) sont lus dans le code de LiteLLM
v1.106.6 (`litellm/proxy/management_endpoints/key_management_endpoints.py`), et le SHA-256 que `/key/update`
prend comme `key` dans celui de v1.110.2. Les valeurs refusées par
LiteLLM (`disable_custom_api_keys`, un alias déjà pris) font échouer la tâche.

**Le service démarre comme l'image le prévoit.** L'entrée de l'image publiée est `claude` seul, sans
`CMD`, et le bloc du service ne pose ni `command:`, ni `user:`, ni `working_dir:` : le conteneur lance
`claude` sans argument.

> [!WARNING]
> **Le répertoire personnel monté est `/home/node` en entier, jamais `~/.claude` seul.** C'est le piège
> d'authentification que le dépôt amont documente sur lui-même : `~/.claude.json` vit À CÔTÉ de
> `~/.claude`, pas dedans, et un volume sur `~/.claude` seul perd la moitié de la session à chaque
> recréation du conteneur, sans qu'aucune erreur ne le signale. C'est ce montage qui tient la session. Rien
> ne restaure `~/.claude.json` s'il manque alors que `~/.claude/backups/` survit (un fichier effacé, un
> volume monté d'abord sur `~/.claude` seul) : la copie se refait à la main depuis `~/.claude/backups/`.

> [!IMPORTANT]
> **Aucun montage de `docker.sock`.** L'isolation qu'un agent doit respecter avant de pouvoir atteindre
> le démon Docker de l'hôte n'est pas encore conçue, et ce conteneur attend cette décision plutôt que de
> la devancer. L'image publiée ne porte d'ailleurs aucun client `docker` : rien ne branche le socket
> tant que cette isolation n'est pas tranchée.

**Le jeton GitHub est facultatif.** L'agent délègue l'accès aux dépôts au connecteur MCP GitHub et
l'accès aux outils à la passerelle MCP ; `Artificial_Intelligence_Claude_code_GitHub_token` n'est pas
cet accès, seulement un jeton personnel que le rôle pose dans le conteneur, en `GH_TOKEN` et `GITHUB_TOKEN`, s'il est
fourni. Ce qui les lit, c'est Claude Code lui-même, sans passer par `gh` : il s'en sert pour interroger l'API GitHub, et
son pied de page d'état de la pull request de la branche courante (réglage `prStatusFooterEnabled`, activé par défaut) en
est l'usage établi. L'image porte aussi `gh`, qui lit les mêmes variables : avec le jeton, l'agent ouvre et lit des
pull requests et des issues depuis son shell ; sans jeton, le pied de page devient « gh auth login for PR status », et
les appels de Claude Code à l'API GitHub partent sans jeton. C'est une lecture des chaînes du binaire de Claude Code, et
non une exécution, et git ne lit ni l'une ni l'autre de ces variables. Le bloc du service ne pose donc les deux variables
que si le jeton est fourni : un déploiement qui préfère ne mettre aucun jeton GitHub dans l'environnement du
conteneur -- où chaque `docker inspect` le montre -- n'en donne pas, et perd ce pied de page.
Fournie, la variable doit être une chaîne non vide : une valeur vide ou qui n'est pas une chaîne fait échouer le rôle
plutôt que d'être ignorée en silence. `false`, sa valeur par défaut, veut dire « non fourni ».

> [!NOTE]
> **La clé arrive en `ANTHROPIC_AUTH_TOKEN`, pas en `ANTHROPIC_API_KEY`.** Claude Code demande, à son premier lancement
> interactif, s'il doit se servir d'une clé trouvée dans `ANTHROPIC_API_KEY`, avec « No (recommended) » présélectionné :
> Entrée la refuse et mène à l'écran « Select login method », qui propose un compte Claude, la Console ou un fournisseur
> tiers, au lieu de la passerelle. Sous `ANTHROPIC_AUTH_TOKEN`, la même clé part en `Authorization: Bearer`, que LiteLLM
> lit comme `x-api-key`, et sans question : le premier lancement ne demande plus que le thème, l'avertissement de sécurité
> et la confiance du dossier, que le volume du dossier personnel garde ensuite. Mesuré le 2026-11-26 avec Claude Code
> 2.1.332 dans un terminal virtuel, puis contre un LiteLLM local, où la clé envoyée en `Bearer` est acceptée et une clé
> fausse refusée ; la documentation de Claude Code sur les passerelles conseille la même variable.

**Le modèle est un alias, jamais un nom de modèle Anthropic littéral.** `ANTHROPIC_BASE_URL` pointe sur
la passerelle interne (`litellm:4000`), jamais sur l'API Anthropic, et `ANTHROPIC_MODEL` porte
l'alias `Auto-Code-Agent` que LiteLLM résout. Quoi que cet alias résolve, ce ne doit jamais être un modèle
Anthropic atteint par la connexion d'un abonnement, ni un membre de `Auto-Paid` : les modèles d'Anthropic que
la passerelle sert sont payés par la clé d'une organisation de la Claude Console, souvent sur le crédit d'un forfait
Claude, qui ne couvre pas Claude Code. Ils ne sont que dans `Auto-Paid`, que ni l'alias ni les routeurs que la
clé de l'agent autorise n'atteignent.

**Toutes les variables de modèle de Claude Code portent ce même alias, sauf celle du mode automatique.** Claude Code n'envoie pas que ses
requêtes principales : ses requêtes d'arrière-plan (titres, résumés courts) partent vers le modèle de classe Haiku, ses
sous-agents vers le leur, et les alias `sonnet` et `opus` vers d'autres encore. Or la clé de l'agent n'autorise que
l'alias, les routeurs de `Artificial_Intelligence_Claude_code_additional_models` et celui du mode automatique (voir plus
haut) : une requête sous un autre nom est refusée par la passerelle. Le bloc du service pose donc `ANTHROPIC_MODEL`, `ANTHROPIC_DEFAULT_HAIKU_MODEL`,
`ANTHROPIC_DEFAULT_SONNET_MODEL`, `ANTHROPIC_DEFAULT_OPUS_MODEL` et `CLAUDE_CODE_SUBAGENT_MODEL`, toutes sur
`Artificial_Intelligence_Claude_code_model`, sans second alias : la liste blanche de la clé ne s'élargit que par les
routeurs de `Artificial_Intelligence_Claude_code_additional_models`, et c'est elle qui tient le conteneur à l'écart du
quota des autres comptes. Le coût : les requêtes d'arrière-plan et les sous-agents
passent par le modèle principal. Les noms viennent de la documentation de Claude Code
(« Model configuration » et « Environment variables », consultées le 2026-10-31) :
`ANTHROPIC_SMALL_FAST_MODEL`, l'ancien nom de la variable Haiku, y est déclaré obsolète au profit de
`ANTHROPIC_DEFAULT_HAIKU_MODEL`, et n'est pas posé. Ne l'est pas non plus `ANTHROPIC_DEFAULT_FABLE_MODEL` (l'alias
`fable`, que la documentation lie à une sélection explicite et au repli automatique de modèle sur un fournisseur tiers) :
ce n'est pas un chemin que le déploiement emprunte tel quel, et son effet derrière la passerelle n'est pas mesuré. Ce que
Claude Code affiche quand une requête est refusée n'est pas mesuré non plus.

**Le mode automatique demande à un routeur rapide (`Artificial_Intelligence_Claude_code_auto_mode_model`).** Avant
chaque action qu'aucune règle n'autorise déjà, le mode automatique de Claude Code demande à un modèle, son
classificateur, s'il peut la lancer : une requête sans streaming, une seconde quand la première conclut au blocage,
chacune portant la conversation entière sous une consigne d'environ 35 000 jetons et attendant une réponse au format XML
strict (`<block>no</block>` pour laisser passer). Sans `CLAUDE_CODE_AUTO_MODE_MODEL`, ce modèle est celui de
`ANTHROPIC_DEFAULT_SONNET_MODEL`, donc l'alias, dont la cascade peut rester muette plusieurs minutes. Or Claude Code
coupe chaque requête du classificateur au bout de 60 secondes, sans nouvel essai, et refuse alors l'action ; une erreur
du routeur (un 429) est retentée sur le même nom, jamais sur l'alias, puis l'action est refusée de même. Le bloc du
service pose donc `CLAUDE_CODE_AUTO_MODE_MODEL` sur cette variable, `Auto-Flash-Lite` par défaut, dont un membre au
délai mesuré donne son premier mot en 15 s au plus, et le rôle ajoute ce nom à la liste blanche de la clé quelle que
soit `Artificial_Intelligence_Claude_code_additional_models`.
La clé n'atteint que la tête de ce routeur, ses autres membres n'étant pas du groupe `Code-Agent` : une fois le
quota gratuit de cette tête épuisé, les actions à juger sont refusées jusqu'à ce qu'il revienne, jamais lancées sans
avis. Ce n'est pas un modèle Claude, le seul genre qu'Anthropic prend en charge pour ce rôle, et il juge moins finement.
Le bloc pose aussi `CLAUDE_CODE_AUTO_MODE_SERVER` à `"0"`. Derrière une passerelle, Claude Code demande d'abord au serveur de
juger ces actions dans ses propres requêtes au modèle (le champ `safeguards`), ce qu'aucun modèle derrière LiteLLM ne
fait ; il se rabat alors sur le routeur ci-dessus, mais une session interactive retient d'abord la première action à
juger derrière un avis sur la facturation des requêtes du classificateur, jusqu'à ce qu'on le valide (Entrée), ou
l'interrompt (Échap). L'avis ne revient pas une fois validé, la réponse étant gardée dans `~/.claude.json`, donc dans le
volume du répertoire personnel. Avec `"0"`, ni champ `safeguards` ni avis : chaque jugement part vers le routeur.
Ces comportements ont été mesurés avec Claude Code 2.1.326 face à une passerelle simulée, pas face à LiteLLM ni à un
vrai modèle.

**Choisir son routeur depuis Claude Code.** Sans rien faire, le conteneur demande `Auto-Code-Agent`. Pour un autre
routeur, on le nomme : `/model Auto-Flash` en session, ou `claude --model Auto-Flash` au lancement. Claude Code envoie alors ce
nom tel quel (mesuré avec `--model` sur la version 2.1.316 ; la saisie `/model` n'a pas été mesurée), et la passerelle
l'accepte parce que la clé de l'agent l'autorise : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite` et `Auto-Code` par défaut
(`Artificial_Intelligence_Claude_code_additional_models`), les autres routeurs du `model_list`, adossés aux modèles
du compte par défaut et à ceux, sans compte, d'OmniRoute, de Kilo Gateway et d'OVHcloud -- l'agent n'atteint donc le quota d'aucun
autre compte, mais ceux, anonymes et par adresse IP, de Kilo et d'OVHcloud, que `Auto-Code-Agent` ne sert pas. Un nom hors de
la liste, celui d'un modèle d'un autre compte compris, reste refusé, et `Auto-Paid` comme les modèles d'Anthropic en
sont, pour la raison du paragraphe précédent. Les paliers du CLI (`opus`, `sonnet`, `haiku`) ne
choisissent pas de routeur : leurs variables restent sur l'alias. Un routeur dont aucun membre n'a de clé ni n'en demande n'existe pas dans la
passerelle, et le demander est refusé par elle, pas par le rôle ; LiteLLM 1.100.0 n'examine pas les noms de `models`
d'une clé sans équipe ni projet à sa création (lu dans son code), si bien qu'un routeur absent peut figurer dans la
liste sans erreur.

**Ce service ne dépend pas de la passerelle pour être mergé, seulement pour tourner.** Il se déploie et se rend
indépendamment ; c'est au démarrage du conteneur, une fois `litellm` réellement présent, que
`ANTHROPIC_BASE_URL` doit pouvoir le résoudre.
