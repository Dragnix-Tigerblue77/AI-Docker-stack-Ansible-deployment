<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

# La passerelle LiteLLM et ses clients

[README](../README.md) · [Services](SERVICES.md) · [Variables](VARIABLES.md) · **Passerelle** · [Routage](ROUTING.md) · [Fournisseurs](PROVIDERS.md) · [Catalogue](CATALOG.md) · [Veille](DRIFT.md) · [LibreChat](LIBRECHAT.md) · [Open WebUI](OPEN_WEBUI.md) · [Claude Code](CLAUDE_CODE.md) · [Exploitation](OPERATIONS.md)

> [!NOTE]
> LiteLLM est le point d'entrée de tout appel de modèle du parc. Ce document dit comment elle est configurée, quels modèles elle sert et à qui, comment les routeurs choisissent, et comment les comptes et les clés sont tenus.
> Le registre des fournisseurs est dans [PROVIDERS.md](PROVIDERS.md), l'ordre des cascades dans [ROUTING.md](ROUTING.md), la liste complète dans [CATALOG.md](CATALOG.md).

## Sommaire

- [La passerelle et sa base](#la-passerelle-et-sa-base)
- [Le `model_list` du compte de la passerelle (périmètre v1)](#le-model_list-du-compte-de-la-passerelle-périmètre-v1)
  - [Les groupes d'accès : limiter une clé à un type de modèles](#les-groupes-daccès--limiter-une-clé-à-un-type-de-modèles)
  - [Les clés fournisseurs : au moins une, et seuls les fournisseurs dont la clé est donnée sont rendus](#les-clés-fournisseurs--au-moins-une-et-seuls-les-fournisseurs-dont-la-clé-est-donnée-sont-rendus)
- [Les routeurs et les capacités](#les-routeurs-et-les-capacités)
  - [Les fournisseurs gratuits examinés, ceux retenus et ceux écartés](#les-fournisseurs-gratuits-examinés-ceux-retenus-et-ceux-écartés)
  - [Choisir à la place du client : le routeur `Auto`](#choisir-à-la-place-du-client--le-routeur-auto)
  - [La transcription de la parole : le routeur `Auto-STT`](#la-transcription-de-la-parole--le-routeur-auto-stt)
  - [La synthèse vocale : le routeur `Auto-TTS`](#la-synthèse-vocale--le-routeur-auto-tts)
  - [Décider et extraire : les routeurs `Auto-Decision` et `Auto-Extraction`](#décider-et-extraire--les-routeurs-auto-decision-et-auto-extraction)
  - [Reclasser : le routeur `Auto-Rerank`](#reclasser--le-routeur-auto-rerank)
  - [Générer des images : le routeur `Auto-Image`](#générer-des-images--le-routeur-auto-image)
  - [Retoucher des images : le routeur `Auto-Image-Edit`](#retoucher-des-images--le-routeur-auto-image-edit)
  - [Les modèles de jeu de rôle : le routeur `Auto-Fiction` et le groupe `Fiction`](#les-modèles-de-jeu-de-rôle--le-routeur-auto-fiction-et-le-groupe-fiction)
  - [Les capacités sans routeur : ce qui a été lu, et pourquoi rien n'est routé](#les-capacités-sans-routeur--ce-qui-a-été-lu-et-pourquoi-rien-nest-routé)
  - [Les modèles d'embeddings, et pourquoi il n'y a ni routeur ni repli pour eux](#les-modèles-dembeddings-et-pourquoi-il-ny-a-ni-routeur-ni-repli-pour-eux)
- [Les comptes](#les-comptes)
  - [Les administrateurs de `/ui`, invités et non dotés d'un mot de passe](#les-administrateurs-de-ui-invités-et-non-dotés-dun-mot-de-passe)
  - [Un compte par personne, pas une paire figée](#un-compte-par-personne-pas-une-paire-figée)
- [OmniRoute -- le repli gratuit et sans clé](#omniroute----le-repli-gratuit-et-sans-clé)

## La passerelle et sa base

Deux services, et deux fichiers rendus sur le nœud : le `docker-compose` -- qui porte leurs
secrets, interpolés directement par Ansible -- et la configuration de routage de LiteLLM, montée en
lecture seule et sans secret propre.

> [!NOTE]
> **Une configuration modifiée recrée le conteneur qui la lit.** LiteLLM ne lit
> `LiteLLM_config.yaml` qu'au démarrage, LibreChat fait de même avec `librechat.yaml`, et le relais OVHcloud
> avec son `nginx.conf`. Montés en bind
> mounts, changer l'un ne changeait rien au fichier compose, qui n'en porte que le chemin -- or c'est lui
> seul que `docker compose up` et `docker stack deploy` comparent : le conteneur continuait de tourner sur
> l'ancienne configuration pendant qu'Ansible affichait `changed`, et il ne voyait même pas le nouveau
> fichier, écrit par renommage sous un nouvel inode. Mesuré avec LiteLLM 1.100.0 : même conteneur, même
> `StartedAt`, anciens noms de modèles dans `/v1/models`. Chaque fichier est donc monté comme une **config
> Docker**, dont le nom porte le contenu : `LiteLLM_config-<8 premiers caractères du SHA-1>`, et
> `LibreChat_config-<…>` et `egress_relay_config-<…>`. `tasks/main.yml` passe le SHA-1 de chaque fichier au rôle de déploiement, en
> paramètre d'`include_role`, et le template en tire le nom de la config, au niveau supérieur et dans le
> service qui la monte. Une config Swarm est immuable : un fichier modifié est un nouveau nom, donc une mise
> à jour ordinaire du service, et Compose recrée un conteneur dont la source de `configs` a changé. Un run
> `--check` sur le point de changer un fichier utilise le nom sans suffixe, le module ne rendant pas de
> somme de contrôle dans ce cas. Sous Swarm, les anciennes configs restent sur le nœud tant que personne ne
> les supprime (`docker config rm`) ; sous Compose, rien ne s'accumule.

> [!WARNING]
> **Le port `4000` est publié, à rebours du choix initial -- décision de Dragnix, validée par
> tigerblue77 le 07/09/2026 : le compromis (HTTP sans TLS, authentification basique seule, port ouvert
> sur tout le LAN) est accepté tel quel, sur un LAN jugé de confiance.** `/ui` est l'endroit où se
> connectent l'administrateur et chaque compte de `Artificial_Intelligence_LiteLLM_internal_users` -- ces
> derniers pour gérer leurs propres clés virtuelles et voir leur consommation -- et doit donc être
> joignable depuis un simple navigateur du LAN, avant même qu'un reverse proxy existe pour le faire à sa
> place. La raison avancée à l'origine ne tient plus : chaque compte devait y ajouter ses propres clés
> fournisseur, comme les autres bases auto-hébergées de cette estate sont déployées vides puis peuplées
> en direct, mais LiteLLM établit qu'un compte `internal_user` ne peut pas ajouter de modèle. Les clés
> fournisseur restent donc des entrées du `model_list` gérées par l'administrateur. Le coût n'est pas nul : pas de TLS, et l'authentification `UI_USERNAME` / `UI_PASSWORD` (voir
> [`Artificial_Intelligence_LiteLLM_UI_password`](VARIABLES.md)) comme seule chose entre le LAN et le conteneur qui porte la clé
> maîtresse et les clés fournisseur de la passerelle. Un reverse proxy devant `/ui` reste la suite logique,
> pas une clause de style.

> [!NOTE]
> **La connexion par identifiants d'environnement : l'alerte critique de LiteLLM et comment la lever.** Sur un
> déploiement neuf, `UI_USERNAME`/`UI_PASSWORD` est la seule porte de `/ui`, et le tableau de bord de LiteLLM la signale
> dans *Deployment health* comme critique : un secret partagé, permanent, en clair dans l'environnement du conteneur,
> qu'on ne peut pas révoquer par personne et qui ne dit pas qui a fait quoi
> ([le guide de LiteLLM](https://docs.litellm.ai/docs/proxy/ui)). Garder l'alerte est un choix défendable pour un
> administrateur unique sur un LAN de confiance, c'est pourquoi `Artificial_Intelligence_LiteLLM_disable_env_credential_login`
> vaut `false` par défaut et que le rendu de la configuration est alors identique à celui d'avant. Pour la lever, dans
> l'ordre :

1. Déclarer l'administrateur dans `Artificial_Intelligence_LiteLLM_admin_users` (voir « Les administrateurs de `/ui`,
   invités et non dotés d'un mot de passe ») et lancer le rôle : le run s'arrête sur le lien d'invitation, une seule fois.
2. Ouvrir le lien, choisir son mot de passe, puis **tester cette connexion** : se déconnecter, se reconnecter avec son
   courriel.
3. Passer la variable à `true` et redéployer. La configuration change, donc le conteneur de la passerelle est recréé
   (nom de la Docker config suffixé de la somme de contrôle du fichier).
4. `/ui` répond 401 à `UI_USERNAME`/`UI_PASSWORD` et à la clé maîtresse, et l'alerte disparaît. Seule la page de
   connexion est concernée : les utilisateurs de la base, dont les `Artificial_Intelligence_LiteLLM_internal_users`,
   et l'API (donc les tâches de ce rôle, qui l'appellent avec la clé maîtresse) ne changent pas.

Sur un **déploiement neuf**, les étapes 1 à 3 peuvent se faire en un seul run : le compte est créé par l'API, que
l'interrupteur ne touche pas, et le lien s'affiche avant qu'on ait besoin de se connecter. Le rôle refuse la variable à
`true` sans administrateur déclaré, mais il ne peut pas voir si la personne a déjà choisi son mot de passe : tant qu'elle
ne l'a pas fait, plus personne ne se connecte. On s'en sort en remettant la variable à `false` et en redéployant, ou, sur
une pile qu'on peut refaire, en repartant de zéro pour obtenir un nouveau lien. D'où les deux variables d'identifiants qui
restent **obligatoires et posées** même quand elle vaut `true` : inertes alors, elles sont ce qui rend l'accès.

> [!WARNING]
> **La clé de sel chiffre ce que `/ui` enregistre, et ne change plus jamais.** Avec
> `STORE_MODEL_IN_DB`, LiteLLM garde en base ce que `/ui` ou son API d'administration lui confient -- les
> `litellm_params` d'un modèle, clé fournisseur comprise, les identifiants de `/credentials`, les
> variables d'environnement et les identifiants MCP, entre autres -- chiffrés avec `LITELLM_SALT_KEY`, et
> **à défaut avec la clé maîtresse**. Le rôle passe donc `Artificial_Intelligence_LiteLLM_salt_key`,
> obligatoire, et refuse qu'elle soit vide ou égale à la clé maîtresse. C'est ce qui permet à la clé
> maîtresse de changer : en changeant sa variable et en redéployant, **jamais** par `POST /key/regenerate` et
> `new_master_key`, qui re-chiffre tout sous la nouvelle clé maîtresse alors que LiteLLM continue de
> déchiffrer avec la clé de sel. Mesuré sur LiteLLM `v1.100.0` : sans clé de sel, changer la clé maîtresse
> fait disparaître du routage chaque modèle enregistré (`Invalid model name`), le conteneur reste sain et
> seul son log dit pourquoi ; avec, les mêmes modèles répondent et le fournisseur reçoit la bonne clé.
> L'image n'est plus épinglée à ce tag, mais le code n'a pas bougé sur ce point : `v1.105.0` choisit la clé
> de la même façon (relu le 11/10/2026). La clé de sel, elle, n'a aucune rotation documentée : la changer
> perd tout, de la même façon -- « Do not change it after adding a model », dit la
> [page « Production Best Practices »](https://docs.litellm.ai/docs/proxy/prod) de LiteLLM.

**Migrer un déploiement qui a tourné sans elle.** Ses identifiants sont chiffrés avec la clé maîtresse,
et une clé de sel neuve les rendrait illisibles. Sur une base où rien n'a été enregistré, il n'y a rien
à migrer : une valeur neuve suffit (`openssl rand -hex 32`). Sinon, au même déploiement, la clé de sel
reçoit la valeur **actuelle** de la clé maîtresse -- celle qui chiffre déjà la base -- et la clé
maîtresse une valeur neuve, puisque le rôle refuse les deux égales. C'est la voie que recommande la
documentation amont,
[« Rotating the Master Key »](https://docs.litellm.ai/docs/proxy/master_key_rotations). Si l'ancienne
clé maîtresse n'est plus sûre, elle ne doit pas devenir la clé de sel : avant de déployer, re-chiffrer
la base sous une clé de sel neuve, par l'API du LiteLLM **encore sans clé de sel** --
`POST /key/regenerate`, avec la clé maîtresse actuelle en `key` et la future clé de sel en
`new_master_key` ; la réponse contient cette valeur -- puis déployer aussitôt avec elle. Sauvegarder la
base d'abord : la page amont prévient qu'un échec partiel de ce chemin peut laisser des lignes non
re-chiffrées. Les deux voies sont mesurées sur `v1.100.0`. En dernier recours, ressaisir les identifiants
depuis `/ui`.
`LITELLM_MIGRATE_FROM_MASTER_KEY`, que LiteLLM apporte à partir de `v1.104.0` et que décrit la même page,
ne sert pas ici : il re-chiffre sous la **nouvelle clé maîtresse**, pour un déploiement **sans** clé de
sel, et LiteLLM le laisse sans effet dès que `LITELLM_SALT_KEY` est posée, ce que ce rôle fait toujours.

**Les secrets vivent dans le fichier compose, pas dans un `.env` à part.**
`Artificial_Intelligence_PostgreSQL_password` et `Artificial_Intelligence_LiteLLM_master_key` d'abord,
puis ceux que chaque issue de service a apportés depuis (voir les [tableaux de variables](VARIABLES.md)) --
tous, sauf les mots de passe des comptes LibreChat, que seul `create-user` reçoit. Ce
sont des variables du rôle, que l'appelant rend depuis son vault et qu'Ansible interpole au rendu,
comme le reste du template -- c'est ce qui permet à la même forme de servir Compose et Swarm sans y
toucher : Ansible rend ce fichier de la même façon quel que soit celui qui le lira ensuite. C'est aussi
pourquoi le fichier compose porte l'obligation `0600` / `diff: false` d'un rôle de
déploiement (voir [« Utiliser son propre déployeur »](VARIABLES.md#utiliser-son-propre-déployeur)) : elle existe depuis le début, précisément pour le jour où le template interpolerait un secret.

**Et chaque `$` d'une valeur y est doublé.** Compose -- comme `docker stack deploy` -- relit le
fichier rendu avec sa propre interpolation `$VAR` / `${VAR}`, après Ansible : un `$` resté simple y est
lu comme le début d'une variable à lui, remplacée par ce qu'elle vaut dans son environnement, le plus
souvent rien, avec un simple avertissement. Mesuré avec Compose v5.1.1 : `sk-Ab$cd9` arrivait dans le
conteneur en `sk-Ab`, `sk-Ab$HOME` en `sk-Ab/root`, et `${` suivi d'un chiffre fait refuser le fichier
entier. Le template écrit donc toute valeur de l'appelant dont la grammaire admet un `$` -- secrets,
identifiants, alias de modèle, chemins d'hôte -- avec `| replace('$', '$$')`, que Compose ramène à un
`$` unique. Restent sans : noms d'objets Docker, limites mémoire, nombres et
fuseau horaire, dont la grammaire exclut le `$`. Côté appelant, rien à échapper : une valeur du vault se
donne telle quelle, et doublée à la main elle arriverait fausse.

**Puis écrite en chaîne JSON, sans guillemets autour.** Entre guillemets doubles YAML, un `"`
termine la chaîne et un `\` ouvre une séquence d'échappement. Mesuré avec la même version de Compose et
avec `docker stack config` : `ab"cd` et `ab\qcd` faisaient refuser le fichier entier, `ab\tcd` arrivait
avec une tabulation, `ab\x41cd` en `abAcd`, `ab\\cd` avec un seul `\`. Le template écrit donc chacune de
ces valeurs `{{ variable | replace('$', '$$') | to_json(ensure_ascii=False) }}` : une chaîne JSON est un
scalaire YAML entre guillemets doubles valide, où tout ce que YAML interpréterait est échappé.
`ensure_ascii=False` n'est pas un détail : sans lui, `to_json` -- comme le `tojson` de Jinja -- écrit un
emoji en paire de substitution, que Compose et Swarm refusent. Là encore, rien à échapper côté appelant.

> [!IMPORTANT]
> **La clé maîtresse ne sort pas du conteneur.** Elle sert à l'administration depuis Ansible, à rien
> d'autre. Chaque consommateur a sa propre clé virtuelle : celle de chaque compte de
> `Artificial_Intelligence_LiteLLM_internal_users`, celle que le rôle fait pour chaque compte LibreChat qui porte
> `gateway_key: true`, et celle du conteneur Claude Code, qui porte sa propre liste blanche de modèles. Un client qui
> détient la clé maîtresse rend inutile tout le travail d'isolation par compte.

**Une migration de schéma qui échoue arrête LiteLLM, au lieu de le laisser servir sur l'ancien
schéma.** LiteLLM applique ses migrations Prisma à chaque démarrage, et c'est une montée de tag -- celle
que le paragraphe suivant réclame -- qui en apporte de nouvelles. Par défaut, une migration en échec
est journalisée (« Database migration failed but continuing startup ») et le serveur démarre quand même :
`/health/liveliness`, et même `/health/readiness` qui ne teste que la connexion, répondent 200, la
politique de redémarrage n'a rien à rattraper, et c'est la première requête touchant une table absente
qui échoue. Le template passe donc `--enforce_prisma_migration_check` : une migration en échec fait
sortir le conteneur (code 1), la politique `condition: any` le relance, et la boucle de redémarrage
reste visible jusqu'à ce que la cause soit levée -- la migration passe alors au démarrage suivant, sans
autre intervention. Le prix : un échec passager coûte lui aussi un redémarrage. Si la boucle apparaît
après une montée de tag, la migration en cause se lit dans les journaux du service `litellm`, sous
`Error: P30…` ; retirer l'option pour que le service « démarre » ne ferait que rendre l'échec muet.

**LiteLLM n'est pas le superutilisateur de sa base.** L'image officielle fait de `POSTGRES_USER`
le superutilisateur d'amorçage, et ce rôle ne peut jamais perdre l'attribut. LiteLLM se connectait avec
lui : une injection SQL préalable à toute authentification (LiteLLM en a connu une en 2026) lui
donnait `COPY … PROGRAM` -- un shell dans le conteneur `postgres` -- et la lecture de tout fichier du
serveur. Il se connecte désormais avec un rôle ordinaire (`LOGIN`, rien d'autre), propriétaire de sa
base et donc, depuis PostgreSQL 15, de son schéma
`public` : c'est tout ce dont les migrations Prisma ont besoin. Le superutilisateur est un autre rôle, `Artificial_Intelligence_PostgreSQL_superuser`, avec
son propre mot de passe.

Ce rôle est créé au premier démarrage par un script de `/docker-entrypoint-initdb.d/` que la `command:`
du service `postgres` écrit dans le conteneur avant de passer la main à l'entrypoint de l'image. Ni
fichier monté (un montage `bind` exige le chemin sur le nœud qui exécute la tâche, et `/tmp` ne garde
pas un fichier), ni `configs.content` (que `docker stack` refuse).

> [!WARNING]
> **PostgreSQL 15 au minimum**, et rien ne le vérifie : le majeur est écrit en dur dans le template
> (`image: postgres:18`), et le descendre sous 15 est une édition de ce fichier. Le script lit ses
> valeurs avec `\getenv`, apparu dans le `psql` de 15, et c'est 15 qui confie le schéma `public` à
> `pg_database_owner`. En dessous, l'échec est silencieux et ne se résorbe pas -- mesuré avec
> `14-alpine` : le premier démarrage initialise le répertoire de données puis s'arrête sur `invalid
> command \getenv`, les redémarrages suivants sautent l'initialisation, et PostgreSQL tourne, sonde de
> santé au vert, sans aucun rôle avec lequel LiteLLM puisse se connecter. Le rôle ne répare pas ce
> volume ; il ne contient rien de LiteLLM, et le supprimer, tag relevé, est la seule sortie.
> `15-alpine`, lui, a porté les 161 migrations de LiteLLM v1.100.0 sous son rôle ordinaire.

## Le `model_list` du compte de la passerelle (périmètre v1)

`LiteLLM_config.yaml.j2` porte désormais le `model_list` réel du compte de la passerelle -- ses entrées actives, à
travers Gemini, Mistral, Groq, OpenRouter (`:free`), Kilo Gateway et OVHcloud AI Endpoints (sans clé), Cloudflare Workers AI, Z AI, NVIDIA, Cent AI, Aion Labs (à part, voir plus bas), Vercel AI Gateway, Anthropic (payant, à part, voir plus bas), Voyage AI (vecteurs et reclassement seulement), AxForge, Synap, BazaarLink, MegaNova, Typhoon, Moondream, SEA-LION, Inpherio et OmniRoute en
dernier recours -- repris de son propre POC fonctionnel plutôt que ré-inventé. DeepSeek s'y ajoute en accès direct, mais ses
entrées, comme celles de Mistral, sont commentées : l'un et l'autre sont payants et ne sont routés nulle part. La liste suit la règle du mainteneur
(`CLAUDE.md`, « The model list keeps only what can be called ») : un modèle retiré par son fournisseur
est supprimé, un modèle servi mais payant, derrière un contrat ou impossible à appeler reste commenté avec sa raison, tout modèle gratuit servi est routé, un nouveau
modèle est ajouté. Chez un fournisseur dont le quota est commun à tous ses modèles (un crédit, un solde, un compte ou une adresse IP), seule la
dernière version de chaque gamme est routée, et une version plus ancienne reste commentée avec celle qui la remplace : elle puiserait dans
le même compteur, et la dernière de sa gamme répond mieux. Une version ancienne reste routée si elle apporte ce qu'aucune version plus récente de sa gamme, restée routée, n'a :
une fenêtre plus grande, la lecture des images, les appels d'outils, ou le même texte pour au moins 10 % de moins du compteur commun
(règle du mainteneur du 2026-11-25, précisée le 2026-11-26, dont `CLAUDE.md` donne le détail). Elle a d'abord été appliquée à Groq, puis à tous les autres (recensement du 2026-09-27) :
GitHub Models, fermé par GitHub le 2026-07-30, est supprimé et non plus archivé ; Cerebras n'a
plus de palier gratuit permanent (5 $ de crédit après ajout d'un moyen de paiement, expirés au bout
de 30 jours), ses deux modèles sont donc commentés comme ceux de SambaNova, et sa clé, restée une
variable facultative, n'est plus lue par aucune entrée active ; Mistral n'a plus de palier gratuit pour
l'API (le mode « Free » ne couvre que Vibe et Studio, vérifié le 2026-11-21, et l'appel mesuré le 2026-11-29 répond 402) : ses entrées, comme celles de DeepSeek (402 « Insufficient Balance » le même jour), sont commentées, la clé restant donnée pour la veille de modèles. Les entrées `:free` d'OpenRouter
partagent une seule limite pour tout le compte : 20 requêtes par minute et 50 par jour, 1000 une fois
10 crédits achetés.

> [!NOTE]
> **Un seul compte dans ce `model_list`, et c'est un choix assumé, pas un oubli.** Les modèles d'un
> autre compte y arriveront comme des entrées à lui, portant ses propres clés sous une étiquette que
> l'appelant choisit. Pas depuis sa propre connexion `/ui` : LiteLLM réserve l'ajout d'un modèle
> (`/model/new`) à l'administrateur du proxy -- ou à un admin d'équipe, sur sa seule édition payante.
> Aucun groupe d'accès ne désigne un compte : chaque entrée porte celui de son type de modèle (voir « Les
> groupes d'accès » plus bas), car un nom de compte figé dans une étiquette d'autorisation romprait la
> réutilisabilité de ce rôle pour qui l'installe. Une clé sans restriction voit donc **tous les modèles**,
> y compris celles créées pour les comptes de la liste plus bas ; seule la clé d'un compte LibreChat est
> limitée, aux modèles de texte.
> Il reste davantage à faire : `rpm_limit` / `tpm_limit` par clé, le
> test négatif inter-comptes exécutable -- resté ouvert, délibérément pas tenté ici, et quand il
> arrivera l'identité d'un compte viendra d'une variable du rôle, jamais d'un nom écrit dans ce fichier.

**La clé d'API décide du compte, jamais le nom du modèle.** `check_LiteLLM_account_isolation.py`
attribue chaque entrée à un compte par le nom de la variable d'environnement que lit l'identifiant qu'elle nomme
(`litellm_credential_name`, voir [« Les clés dans `/ui` »](#les-clés-dans-ui--des-identifiants-nommés-jamais-saisis-dans-ui)) -- `GEMINI_API_KEY`,
sans suffixe, est le compte par défaut, et `GEMINI_API_KEY_<ÉTIQUETTE>` un autre compte dont l'appelant
choisit l'étiquette, jamais un nom de personne -- et non par le `model_name` ou par
`access_groups`, qui ne sont que des étiquettes. C'est pour cette convention que les clés fournisseur
sont exposées au conteneur sous un nom en `_API_KEY` plutôt que sous leur nom usuel (`GITHUB_TOKEN`
devient `GITHUB_API_KEY`, par exemple) : LiteLLM ne se soucie pas du nom de la variable, seul ce
contrôle en a besoin.

**OmniRoute n'appartient à personne, et c'est voulu.** Son `api_key` est une chaîne littérale, jamais
`os.environ/...` -- ce que la règle « aucun secret en clair, jamais » de ce dépôt rend sans ambiguïté :
une valeur littérale ne peut être qu'un marqueur pour un service qui n'a besoin d'aucune information
d'authentification, jamais un oubli. `check_LiteLLM_account_isolation.py` reconnaît maintenant cette
forme et l'exempte des règles 1 et 2 : il n'y a aucun quota à lui attribuer, donc aucun à protéger.

### Les groupes d'accès : limiter une clé à un type de modèles

Chaque entrée du `model_list` est dans **un groupe d'accès de type**, écrit dans son `model_info.access_groups` d'après son `model_info.mode`, à une exception près, voulue : les modèles de texte d'Aion Labs ont un groupe à eux, pour qu'aucune clé qui a `LLM` ne les atteigne. Elle est **aussi** dans exactement un des deux groupes de données, écrit après le premier : `["LLM", "Private-Data"]`, `["STT", "Public-Data-Only"]`. LiteLLM accepte une liste libre de groupes, et le second dit ce que le fournisseur fait de ce qu'on lui envoie (voir « Les groupes de données » plus bas). Les membres de la cascade de `Auto-Code-Agent` sont **en plus** dans `Code-Agent`, celui que tient la clé de l'agent, écrit en dernier : `["LLM", "Private-Data", "Code-Agent"]`.

<details>
<summary>Tableau : Groupe · Entrées (11 lignes)</summary>

| Groupe | Entrées |
| --- | --- |
| `LLM` | les modèles de texte (aucun `mode`), y compris ceux que les routeurs `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Code-Agent` et `Auto-Paid` placent en tête, les modèles d'Anthropic, que seul `Auto-Paid` route, et l'entrée `Auto` qui choisit entre trois de ces routeurs (voir [« Choisir à la place du client : le routeur `Auto` »](#choisir-à-la-place-du-client--le-routeur-auto)) |
| `Code-Agent` | en plus de `LLM`, les membres de la cascade de `Auto-Code-Agent` et eux seuls : les modèles qui acceptent des appels d'outils stricts sur 128 000 jetons de contexte au moins. C'est le groupe de la clé de l'agent du stack, et de celle de tout autre agent de code qu'on branche sur la passerelle (voir [« L'agent Claude Code »](CLAUDE_CODE.md)) |
| `Fiction` | les modèles routés d'Aion Labs, réglés pour le jeu de rôle et la narration, qu'atteint le routeur `Auto-Fiction` et aucun autre (voir [« Les modèles de jeu de rôle »](#les-modèles-de-jeu-de-rôle--le-routeur-auto-fiction-et-le-groupe-fiction)) ; **jamais** dans `LLM` ; LibreChat et Open WebUI le tiennent par défaut |
| `STT` | les modèles de transcription (`audio_transcription`) |
| `TTS` | les modèles de synthèse vocale (`audio_speech`) |
| `Embeddings` | les modèles de vecteurs (`embedding`) |
| `Decisions` | les modèles de décision de Cloudflare, Clef (`evaluation`), qu'atteint le routeur `Auto-Decision` |
| `Extraction` | les modèles d'extraction de Cloudflare, Clairic (`extraction`), qu'atteint le routeur `Auto-Extraction` |
| `Images` | les modèles de génération d'image (`image_generation`) : ceux d'AI Horde, de la formule gratuite de Vercel AI Gateway et d'OVHcloud ; qu'atteint le routeur `Auto-Image`, sauf les modèles d'édition, appelés par leur nom |
| `Image-Edit` | les modèles d'édition d'image (`image_edit`), ceux de la formule gratuite de Vercel AI Gateway qui prennent une image source ; qu'atteint le routeur `Auto-Image-Edit`. Un groupe à part de `Images` : une clé peut recevoir l'édition sans la génération |
| `Videos`, `Moderation`, `OCR` | les types de modèle pour lesquels la passerelle n'a ni routeur ni client (`video_generation`, `moderation`, `ocr`) : la veille de modèles en écrit une entrée quand le catalogue d'un fournisseur en liste un nouveau, dans aucune cascade, pour qu'une personne la garde ou l'écarte |
| `Rerank` | les modèles de reclassement (`rerank`), qui rangent des passages selon une question : qu'atteint le routeur `Auto-Rerank` ; les scores de deux modèles ne sont pas sur la même échelle, donc qui les compare d'un appel à l'autre appelle son modèle par son nom |
| `Private-Data` | les entrées des fournisseurs auxquels on peut envoyer des données privées, quel que soit leur type (verdict par fournisseur plus bas) |
| `Public-Data-Only` | toutes les autres : ce que leurs conditions permettent (entraînement, journalisation, relecture humaine, exploitant inconnu, juridiction sans équivalence) ne les rend bonnes que pour des données qu'on accepterait de voir publiées |

</details>

En créant une clé dans `/ui`, on choisit un groupe plutôt que les modèles un à un : la clé atteint les modèles de ce type et aucun autre, par exemple `LLM` pour LibreChat, sans la voix. **Les routeurs suivent la tête de leur cascade** : un routeur est un alias de son premier membre, et LiteLLM laisse une clé appeler un alias quand l'entrée vers laquelle il se résout est autorisée (lu dans son code, pas encore essayé sur une passerelle réelle). `check_compose_template.py` tient chaque entrée à ses groupes, dans cet ordre (type, données, puis `Code-Agent` pour les seuls membres de la cascade de `Auto-Code-Agent`), et le script de la veille de modèles écrit les entrées qu'il propose dans deux groupes : celui de leur usage (`LLM` pour le texte, `Embeddings`, `TTS`, `STT`, `Decisions`, `Extraction`, `Images`..., ou `Fiction` pour Aion Labs, quel que soit le mode), puis le groupe de données de leur fournisseur, `Public-Data-Only` pour un fournisseur qu'aucune ligne ne nomme. Il ne place aucun modèle dans la cascade de `Auto-Code-Agent` : qui y ajoute un modèle lui ajoute aussi `Code-Agent`, et le contrôle le refuse sinon.

La clé qu'un compte LibreChat reçoit de `gateway_key` est limitée au groupe `LLM` et aux routeurs de texte (`Artificial_Intelligence_LibreChat_gateway_key_models`), si bien que LibreChat ne liste pour ce compte que ce qu'il peut appeler : ni transcription, ni voix, ni vecteurs. Les routeurs sont nommés à côté du groupe parce que LiteLLM remplace un groupe par ses membres seulement (lu dans son code) : un routeur est l'alias de la tête de sa cascade et n'est dans aucun groupe, donc une clé limitée à `LLM` seul ne les listerait pas, tout en pouvant les appeler. `Auto` n'est pas un alias mais une entrée du groupe `LLM` : elle est listée avec lui, et n'a donc pas besoin d'être nommée.

#### Les groupes de données : `Private-Data` et `Public-Data-Only`

Les deux groupes disent ce que le fournisseur d'une entrée fait de ce qu'on lui envoie, lu dans **ses propres conditions** et pour l'offre que la passerelle utilise (relu le 2026-11-24). Un groupe LiteLLM est une **liste blanche** : une clé reçoit les groupes qu'elle peut appeler, il n'existe pas de liste noire, c'est pourquoi le groupe utile est le positif. `Private-Data` est celui qu'on donne à une clé ; `Public-Data-Only` est une étiquette visible que **aucune clé ne reçoit**.

Un fournisseur est `Private-Data` quand **tout** ce qui suit tient :

- ses conditions disent que les requêtes et les réponses ne servent ni à l'entraînement ni à l'amélioration de ses produits, sur l'offre utilisée ici ;
- aucune relecture humaine, hors ce que la surveillance des abus signale ;
- rien n'est conservé au-delà du traitement, ou seulement pour une période courte et annoncée de surveillance des abus ;
- l'exploitant est une société connue, liée par ces conditions (ni bénévole, ni réseau de GPU décentralisé) ;
- le traitement a lieu dans l'UE ou en Suisse, ou sous des conditions qui offrent des garanties équivalentes au RGPD (l'accord de traitement et les clauses contractuelles types, par exemple), que la ligne nomme.

Tout le reste est `Public-Data-Only`, et **un fournisseur dont les conditions n'ont pas pu être lues l'est par défaut**, avec la raison. `check_compose_template.py` porte la même table (`LITELLM_DATA_GROUPS`, une raison et une page par ligne), tient chaque entrée rendue, pour chaque ensemble de clés, au groupe de son fournisseur, et refuse une entrée qui n'en a aucun, qui en a deux ou dont le fournisseur n'a pas de ligne.

<details>
<summary>Tableau : Fournisseur · Groupe · Phrase décisive (pages relues le 2026-11-24) (16 lignes)</summary>

| Fournisseur | Groupe | Phrase décisive (pages relues le 2026-11-24) |
| --- | --- | --- |
| ![Google Gemini][badge-Gemini] (API, palier gratuit) | `Private-Data`, **sous condition** | « If you're in the European Economic Area, Switzerland, or the United Kingdom, the terms under "How Google uses Your Data" in "Paid Services" apply to all Services, including Google AI Studio and unpaid quota in the Gemini API, even though they are offered free of charge » : les conditions des services payants disent que Google « doesn't use your prompts » ni les réponses « to improve our products », que Google traite sous son accord de traitement (en sous-traitant) et journalise « for a limited period of time » pour la surveillance des abus, soit 55 jours, avec un accès humain réservé aux contenus signalés. Hors de ces trois régions, le contenu du palier gratuit sert à améliorer les produits et « human reviewers may read, annotate, and process your API input and output ». **Condition** : la clause vise un appelant dans l'EEE, en Suisse ou au Royaume-Uni, et les mêmes conditions disent « You may use only Paid Services when making API Clients available to users in the European Economic Area, Switzerland, or the United Kingdom » ([conditions](https://aistudio.google.com/docs/terms), [surveillance des abus](https://aistudio.google.com/docs/usage-policies)) |
| ![Mistral][badge-Mistral] | `Private-Data`, **sous condition** | Société française. « Mistral AI will not use Customer Data or Outputs to train its artificial intelligence models except (a) when you (i) opted-in to training on a Mistral AI Product set to opt-out by default or (ii) have not opted-out of training on a Mistral AI Product set to opt-in by default [...] or (d) when Customer uses Labs or Preview Models », traitement comme sous-traitant sous l'accord de traitement. **Condition** : l'interrupteur « Data usage for improving our services » du panneau d'administration doit être éteint, ce que le rôle ne peut pas vérifier, et aucun modèle `labs-` ou en préversion ne doit être routé. Aucune page lue ne dit où l'API est hébergée ([conditions commerciales](https://legal.mistral.ai/terms/commercial-terms-of-service), [accord de traitement](https://legal.mistral.ai/terms/data-processing-addendum)) |
| ![Cloudflare Workers AI][badge-Cloudflare] | `Private-Data` | « Cloudflare does not use Customer Content processed by Workers AI to train AI models. » et « Workers AI processes Customer Content only for as long as needed to provide the service » ; accord de traitement où « Cloudflare is a Processor », clauses contractuelles types et Data Privacy Framework. Le lieu de traitement n'est dit sur aucune page lue, et que l'accord couvre un compte gratuit n'est pas dit non plus ([usage des données](https://developers.cloudflare.com/workers-ai/platform/data-usage/), [accord](https://www.cloudflare.com/cloudflare-customer-dpa/)) |
| ![OVHcloud AI Endpoints][badge-OVHcloud] | `Private-Data`, **à confirmer** | « Our AI Endpoints services are hosted and run in the European Union. », « Your data is never used to train our models, and we only keep what is strictly necessary for billing. » La page décrit le service avec clé ; pour l'accès anonyme que les entrées utilisent, la documentation dit seulement « we do not store user data » à côté de « Anonymous: 2 requests per minute, per IP and per model » ([service](https://www.ovhcloud.com/en/public-cloud/ai-endpoints/), [prise en main](https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-getting-started)) |
| ![Aion Labs][badge-Aion_Labs] | `Private-Data`, **à confirmer** | Société polonaise (Deep Forge sp. z o.o.) : « we do not store the content you send to the models through the API or browser chat » et « we do not use your content to train models », garanties du RGPD pour les transferts ; « Some of our providers are located outside the European Economic Area, mainly in the United States », sans dire lesquels traitent les requêtes ([confidentialité](https://www.aionlabs.ai/privacy/)) |
| ![Groq][badge-Groq] | `Public-Data-Only` | Contrat de services, 4.2 : pas d'entraînement sur les entrées et sorties, mais « All customer data is retained in Google Cloud Platform (GCP) buckets located in the United States », journaux d'abus et de fiabilité conservés « up to 30 days », et les conditions ne disent rien de la relecture humaine ni du palier gratuit (le contrat exclut les services en bêta de l'accord de traitement, et `qwen3.8-27b` est en préversion) ([vos données](https://console.groq.com/docs/your-data), [contrat](https://console.groq.com/docs/legal/services-agreement)) |
| ![DeepSeek][badge-DeepSeek] | `Public-Data-Only` | « we directly collect, process and store your Personal Data in People's Republic of China », finalité « To improve and develop the Services and to train and improve our technology », conservé « as long as you have an account » ([politique](https://cdn.deepseek.com/policies/en-US/deepseek-privacy-policy.html)) |
| ![OpenRouter][badge-OpenRouter] (`:free`) | `Public-Data-Only` | « Some Model Providers may use your Inputs and Outputs for model training or improvement. » OpenRouter ne choisit pas le fournisseur d'un modèle gratuit d'après sa politique de données, et ne dit rien des modèles gratuits en particulier ([confidentialité](https://openrouter.ai/privacy), [journalisation par les fournisseurs](https://openrouter.ai/docs/guides/privacy/provider-logging)) |
| ![Z AI][badge-Zai] | `Public-Data-Only` | « Customer Data is generally processed in Singapore. » Pour l'API, « we will not use your User Content for developing or improving Services unless you explicitly agree » et « The Company do not store any of the content », mais aucun mécanisme de transfert du RGPD n'est nommé et l'accord de traitement est écrit pour « business and enterprise users » ([confidentialité](https://docs.z.ai/legal-agreement/privacy-policy), [conditions](https://docs.z.ai/legal-agreement/terms-of-use.md)) |
| ![Requesty][badge-Requesty] (modèles gratuits) | `Public-Data-Only` | La passerelle est à Francfort et ne garde pas les corps de requête, mais les modèles gratuits sont relayés à un fournisseur en amont dont aucune page lue ne dit qu'il est dans l'UE ni qu'il n'entraîne pas (passer par la passerelle européenne ne place pas le modèle en Europe, d'après les pages de Requesty), et ses propres conditions n'ont pas pu être lues (pages relues le 2026-11-22 et 2026-11-24) |
| ![NVIDIA][badge-NVIDIA] (API Catalog, essai) | `Public-Data-Only` | « NVIDIA will collect the following data, without identifying specific users [...]: [...] (iv) User Content and Generated Content to improve NVIDIA products and services, including AI models. Your use of the API Services will be logged for security, fraud or abuse monitoring and shared with third party service providers », données personnelles interdites, usage de production interdit (conditions d'essai, 3.3 et 4.3) |
| ![Cent AI][badge-Cent_AI] | `Public-Data-Only` | « run as an individual business, not a company », conditions en « Version 0.1 (draft) », « Models are served by third-party model providers and sellers, not by Cent AI » dont « The provider's own terms and data practices also apply » ; bases de données en Malaisie ([conditions](https://cent-ai.dev/legal/terms), [confidentialité](https://cent-ai.dev/legal/privacy)) |
| ![Kilo Gateway][badge-Kilo] | `Public-Data-Only` | « Auto Free may route your requests to providers that log prompts and outputs and use them to improve their services », et pour les points d'accès gratuits de NVIDIA « Trial use only - do not submit personal or confidential data » ([modèles et fournisseurs](https://kilo.ai/docs/gateway/models-and-providers), [conditions](https://kilo.ai/terms)) |
| ![OmniRoute][badge-OmniRoute] | `Public-Data-Only` | Un routeur local qui envoie chaque requête au fournisseur gratuit sans clé qui répond, aucun n'étant choisi ni lu ; les entrées qui nomment un modèle atteignent le seul fournisseur que leur nom désigne (le Playground anonyme de Cloudflare, les volontaires d'AI Horde), dont le traitement des requêtes n'a pas été lu ; la documentation d'OmniRoute ne dit rien de la journalisation des requêtes ([dépôt](https://github.com/diegosouzapw/OmniRoute)) |
| ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | `Public-Data-Only` | Les conditions de Vercel n'ont pas pu être lues. Le catalogue donne par modèle s'il s'engage à ne pas s'entraîner sur les prompts (`no_training`) et à ne rien conserver (`zdr`), et la valeur varie d'un modèle à l'autre : elle n'a pas été relevée entrée par entrée. Un fournisseur dont les conditions n'ont pas pu être lues est `Public-Data-Only` par défaut ([catalogue](https://ai-gateway.vercel.sh/v1/models), lu le 2026-11-24) |
| ![Anthropic][badge-Anthropic] | `Private-Data` | Conditions commerciales, celles d'une clé de la Claude Console : « Anthropic may not train models on Customer Content from Services », et le contractant d'un client de l'EEE, de Suisse ou du Royaume-Uni est Anthropic Ireland. Pour l'API, « we automatically delete inputs and outputs on our backend within 30 days of receipt or generation », jusqu'à deux ans seulement pour ce que la surveillance des abus signale, et « By default, no Anthropic personnel can read your retained conversations ». Traitement sous l'accord de traitement des données, qui porte des clauses contractuelles types. Le lieu de traitement est mondial par défaut, hors de l'UE ([conditions](https://www.anthropic.com/legal/commercial-terms), [conservation](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data), [modèles couverts](https://privacy.claude.com/en/articles/15425996-data-retention-practices-for-mythos-class-models), [accord](https://www.anthropic.com/legal/data-processing-addendum), lus le 2026-11-25) |
| ![Voyage AI][badge-Voyage_AI] | `Public-Data-Only` | « to train, improve, and otherwise further develop the Service (such as by training the artificial intelligence models we use) » : le contenu envoyé sert à entraîner ses modèles tant que le compte ne l'a pas désactivé ; la désactivation exige un moyen de paiement enregistré et un administrateur de l'organisation, ne vaut que pour le contenu envoyé après, et ne se remet pas dans le tableau de bord ([confidentialité](https://www.voyageai.com/privacy), [FAQ](https://docs.voyageai.com/docs/faq)) |
| ![Synap][badge-Synap] | `Public-Data-Only` | Société américaine (Linkrra LLC, Wyoming) : « we do not use your prompts or Google data to train models » et « We do not retain prompt or completion text for API requests » (le catalogue le redit : `training_on_customer_data` à faux), mais les modèles « run on GPUs we rent from cloud GPU marketplaces (Vast.ai) », dont les machines appartiennent à ceux qui les louent, « we cannot audit every machine, so treat the service as you would any third-party cloud: do not send secrets, credentials, or data you are contractually barred from sending to a processor » ; le journal des serveurs garde l'adresse IP 14 jours ([confidentialité](https://synap402.com/privacy.html), [conditions](https://synap402.com/terms.html)) |
| ![BazaarLink][badge-BazaarLink] | `Public-Data-Only` | Société taïwanaise (集聯科技有限公司, créée en 2026) qui relaie les requêtes vers des fournisseurs en amont : « BazaarLink does not use your request content to train models » et, pour une requête ordinaire réussie, elle ne garde ni l'invite ni la réponse (seulement le modèle, le nombre de jetons et l'heure), mais « Your requests are sent to upstream model providers for processing; how they use data, including whether it is used for training, follows each provider's own policy, which BazaarLink cannot guarantee » et « some model providers may use your inputs and outputs for model training or improvement » ; une requête en échec peut en garder un résumé tronqué, un service tiers de sécurité du contenu peut recevoir la dernière entrée, et seule l'option de rétention nulle (payante) écarte les deux ; le catalogue ne marque aucun modèle gratuit comme à rétention nulle, et l'un d'eux dit que son éditeur peut utiliser les invites et les sorties pour améliorer ses modèles ([confidentialité](https://bazaarlink.ai/en/privacy), [conditions](https://bazaarlink.ai/en/terms), lues le 2026-12-12) |
| ![MegaNova][badge-MegaNova] | `Public-Data-Only` | Agrégateur américain (Nebula Nova Inc.) : sa politique de confidentialité ne dit rien de l'entraînement sur le contenu des requêtes et garde les données personnelles « as long as necessary », sans durée ; ses conditions disent que les modules gratuits sont « for evaluation and interactive use only » et interdisent leur usage à haut débit ([confidentialité](https://docs.meganova.ai/legal-docs/privacy-policy), [conditions](https://docs.meganova.ai/legal-docs/terms-of-service), lues le 2026-12-12) |
| ![Typhoon][badge-Typhoon] | `Public-Data-Only` | SCB 10X, la filiale d'investissement de Siam Commercial Bank : « we are collecting usage data from the Typhoon API. We use this data to improve the model and the API », jamais partagée avec des tiers d'après la FAQ, sans que celle-ci dise si prompts et sorties en font partie ni combien de temps elles sont gardées ; l'avis de confidentialité suit la loi thaïlandaise et ne nomme aucune région de traitement ; aucune page de conditions n'a été trouvée ([FAQ](https://docs.opentyphoon.ai/en/faq/), [confidentialité](https://opentyphoon.ai/privacy), lues le 2026-12-12) |
| ![Moondream][badge-Moondream] | `Public-Data-Only` | M87 Labs, Inc., société californienne : les conditions promettent de n'entraîner aucun modèle sur le contenu ni sur les sorties et de ne pas conserver le contenu plus longtemps que nécessaire, sans durée, mais se réservent le droit de le surveiller et de le relire sans le limiter à l'abus ; la politique de confidentialité dit que tout traitement et tout stockage ont lieu aux États-Unis, sans protection équivalente au RGPD établie : la condition du traitement dans l'UE ou en Suisse n'est pas remplie, ce qui décide à elle seule ([conditions](https://moondream.ai/terms), [confidentialité](https://moondream.ai/privacy), lues le 2026-12-12) |
| ![SEA-LION][badge-SEA_LION] | `Public-Data-Only` | AI Singapore, initiative à but non lucratif financée par la National Research Foundation de Singapour : les conditions d'utilisation disent « We may use the Content to provide, maintain, develop and improve our Services », ce qui laisse l'entraînement possible, et la politique de confidentialité ne donne aucune durée de conservation pour l'API ; Singapour n'est ni dans l'UE ni en Suisse ([conditions](https://sea-lion.ai/terms-of-use/), [confidentialité](https://sea-lion.ai/privacy-policy/), lues le 2026-12-12) |
| ![Inpherio][badge-Inpherio] | `Public-Data-Only` | Les prompts sont traités en clair sur les appareils de particuliers qui servent les modèles de sa grille, des inconnus pour la passerelle ; Inpherio, société britannique, dit ne pas les conserver (UK GDPR), mais ces appareils ne sont pas liés par ses conditions comme l'est un centre de données ([confidentialité](https://inpherio.co.uk/privacy), [conditions](https://inpherio.co.uk/terms), lues le 2026-12-12) |
| ![AxForge][badge-AxForge] | `Private-Data` | Société irlandaise (AxForge LTD, Cork), sous-traitante pour le contenu envoyé par l'API, traité à Stockholm : « Customer content is never used to train, fine-tune or evaluate any AxForge model. No exception. », « never written to disk, logs or backups », seul un serveur de modèle peut garder les dernières invites en mémoire « until they are overwritten or the server restarts (every night at 04:45 UTC) », les embeddings n'en gardent aucune ; la politique ne dit rien d'une relecture humaine du contenu de l'API ([confidentialité](https://axforge.ai/privacy.html), [conditions](https://axforge.ai/terms.html)) |

</details>

Les entrées d'embeddings, de transcription, de synthèse vocale, de décision et d'extraction suivent leur fournisseur : celles de Gemini, de Mistral et de Cloudflare sont `Private-Data`, celles de Groq et de Vercel AI Gateway sont `Public-Data-Only`. Cerebras et SambaNova n'ont aucune entrée active, et la table les range en `Public-Data-Only` faute d'en avoir lu les conditions.

> [!TIP]
> **Donner à une clé les seuls modèles auxquels on peut envoyer des données privées.** Dans `/ui`, « Virtual Keys » puis « Create New Key », champ « Models » : choisir `Private-Data` et **rien d'autre** (la clé atteint alors les entrées de ce groupe, et seulement elles) ; ou, par l'API d'administration, `"models": ["Private-Data"]` dans l'appel à `/key/generate`. Cette lecture de la liste blanche vient du code de LiteLLM et **n'a pas été essayée sur une passerelle réelle**.

> [!WARNING]
> **Ne donner aucun routeur public à une telle clé, seulement les jumeaux privés.** Les cascades des routeurs mélangent les deux groupes (Gemini ou NVIDIA en tête, `Public-Data-Only` derrière), et LiteLLM, s'il vérifie la clé avant chaque repli, laisse une clé qui tient un routeur en atteindre la tête, quel que soit le groupe de celle-ci. `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite` et `Auto-Code` ont donc chacun un jumeau, `<routeur>-private`, un routeur à part dont la cascade est la leur réduite à ses membres `Private-Data`, dans leur ordre et sous les mêmes clés : sa tête est privée par construction. Après ses membres, un jumeau se replie sur le jumeau du routeur sur lequel son routeur se replie, jamais sur un routeur public. `generate_cascade_order.py` l'écrit, et `check_compose_template.py` refuse un jumeau qui tiendrait une entrée `Public-Data-Only`, qui ne suivrait pas l'ordre de son routeur ou qui se replierait ailleurs que sur les jumeaux des replis de son routeur. Une clé `Private-Data` tient ces jumeaux, ou appelle les entrées par leur nom ; c'est ce que fait la seconde connexion d'Open WebUI.

**La liste des clés de LibreChat ne change pas.** `Artificial_Intelligence_LibreChat_gateway_key_models` garde son défaut (`LLM` et les routeurs de texte), qui atteint les deux groupes de données : LibreChat sert aussi des données qu'on accepterait publiées, et aucune raison n'est apparue de le restreindre. Surcharger la liste par `[Private-Data]` limiterait la clé de **chaque** compte LibreChat à ce groupe, sans routeur ; `check_compose_template.py` accepte les deux noms de groupe dans la liste.

### Les clés fournisseurs : au moins une, et seuls les fournisseurs dont la clé est donnée sont rendus

Le rôle exige **au moins une** des clés de fournisseurs (Gemini, Mistral, Groq, OpenRouter, DeepSeek, Cloudflare, Z AI, Requesty, NVIDIA, Cent AI, Aion Labs, Vercel AI Gateway, Anthropic, Voyage AI, AxForge, Synap, BazaarLink, MegaNova, Typhoon, Moondream, SEA-LION, Inpherio), et échoue en les
nommant toutes quand aucune n'est renseignée. Chaque personne choisit son fournisseur : le rôle n'impose ni
Mistral ni DeepSeek, dont les entrées payantes ne sont pas routées, à qui n'en veut pas. Un fournisseur sans clé n'a **aucune entrée** dans
`LiteLLM_config.yaml.j2` et aucun emplacement dans les cascades : un modèle listé sans clé échouerait à chaque
requête qui le traverse, avant de passer le relais, et s'afficherait dans LibreChat sans jamais répondre.

Un routeur (`Auto-Pro` ou `Auto-Code`, par exemple ; la liste complète est en tête de `LiteLLM_config.yaml.j2`) n'est une entrée du `model_list` pour
aucun fournisseur : un nom qui n'est ni une entrée ni un alias est refusé par le proxy même s'il a une cascade dans
`fallbacks` (mesuré sur LiteLLM 1.100.0), et le routeur est donc, quelles que soient les clés, l'**alias** du premier
modèle de sa cascade dont la clé est donnée. Aucun fournisseur n'est premier par la façon dont les noms sont
construits : l'ordre de la cascade, qui suit l'intelligence et la vitesse des modèles, décide seul. Le routeur garde sa
cascade ; quand aucun modèle de sa cascade n'a de clé ni n'en demande, il disparaît, ce que le commentaire de tête du
template dit d'`Auto-Code-Agent` et des deux routeurs audio. LiteLLM liste les alias parmi les noms de modèles (`get_model_names`, lu dans son code),
donc LibreChat les propose toujours. À connaître :

- La cascade de `Auto-Code-Agent` n'admet que des modèles à appels d'outils stricts et à 128 000 jetons de contexte au moins
  (le commentaire de la cascade, dans le template, le dit). C'est la cascade de `Auto-Code`, membre pour membre et dans le
  même ordre, moins `omniroute-free-code` et `omniroute-cfp-glm-4-7-flash` : OmniRoute choisit lui-même un modèle gratuit
  parmi ses fournisseurs, et sa documentation dit qu'un fournisseur gratuit peut émuler les appels d'outils depuis le
  prompt ou les ignorer, donc rien ne garantit ni les outils ni le contexte, pas plus pour le modèle que le Playground de
  Cloudflare sert sous le nom d'une page qui les annonce. `check_compose_template.py` tient les deux listes à cette égalité. Elle ne
  contient donc que des modèles de Gemini, Groq, NVIDIA, Cloudflare, Z AI : c'est ce qui y a été retenu, pas un
  constat que les autres fournisseurs n'en ont aucun qui convienne. Sans l'une de ces clés l'agent n'a aucun
  modèle, et le rôle refuse ce déploiement, sauf si l'agent est éteint
  (`Artificial_Intelligence_Claude_code_enabled: false`) ou demande un autre routeur
  (`Artificial_Intelligence_Claude_code_model`).
- La tête de cascade est atteinte par l'alias, et le template la retire de la cascade qu'il rend : listée de nouveau
  comme premier repli, une tête en échec était rappelée une seconde fois avant le membre suivant
  ([BerriAI/litellm#54968](https://github.com/BerriAI/litellm/issues/54968)), si bien qu'une tête muette faisait
  attendre deux fois son délai et qu'une tête qui répond 429 coûtait un aller-retour de plus. **C'est un
  contournement, pas le correctif** : la cascade reste écrite tête comprise, dans l'ordre du routeur, et le filtre qui
  l'entoure dans le template part quand LiteLLM ne rappellera plus une tête en échec. Un routeur dont la tête est le
  seul membre a une cascade vide, `[]`, que LiteLLM accepte, alors qu'il refuse de démarrer sur une cascade sans rien
  dessous. Mesuré le 2026-11-29 sur LiteLLM 1.111.1 contre un faux fournisseur dont la tête répond 429 : deux appels à
  la tête puis le deuxième membre avant, un seul appel puis le deuxième membre après, pour `Auto-Pro`, `Auto` (qui
  passe par `Auto-Flash-Lite`), `Auto-STT` et `Auto-TTS`.
- Une entrée `openai/` fixe `max_retries: 0`, et `check_compose_template.py` le lui impose. Le client OpenAI que LiteLLM utilise pour elle refait de lui-même deux fois un appel qui échoue ou qui expire, hors de la vue du routeur et sous son `num_retries` à 0 : un membre qui devait renoncer à son délai garde la requête trois fois plus longtemps avant que la cascade passe au suivant (mesuré le 2026-11-25 : 7,4 s pour un délai de 2 s, et 361 s sur la passerelle pour un membre NVIDIA mort et un délai de 120 s). Seul ce paramètre, dans l'entrée, y met fin : la variable d'environnement `DEFAULT_MAX_RETRIES` ne change rien. Les fournisseurs `groq/`, `openrouter/`, `cloudflare/`, `mistral/`, `deepseek/` et `gemini/` font un seul essai. `nvidia_nim/` et `zai/` en font trois quoi qu'on règle `max_retries`, parce que LiteLLM abandonne le paramètre avant le client de ces deux fournisseurs. Leurs entrées portent donc **un contournement**, pas le correctif : `max_retries: 0` et `allowed_openai_params: ["max_retries"]`, qui laisse passer le paramètre sans qu'il soit envoyé au fournisseur (mesuré le 2026-11-25 : un appel de 2,0 s au lieu de trois en 7,4 s, et un corps de requête qui ne contient que `messages` et `model`). `check_compose_template.py` exige les deux lignes, et elles partent quand LiteLLM honorera `max_retries` pour ces fournisseurs, ce qui est un défaut de LiteLLM.
- Le **niveau de réflexion** qu'une entrée fixe (`reasoning_effort`) suit la façon dont son fournisseur compte la
  gratuité : le plus haut que le modèle accepte là où l'on compte des requêtes (réfléchir ne coûte que du temps),
  aucun là où l'on compte des jetons ni chez un fournisseur payant, le modèle gardant alors l'équilibre choisi par son
  concepteur, le défaut du fournisseur. La veille rapporte à côté le niveau que donne au modèle son seul routeur parmi
  `Auto-Pro`, `Auto-Flash` et `Auto-Flash-Lite` (voir [Routage](ROUTING.md)), et en changer reste une décision.
  Un niveau n'est fixé que là où l'on sait quelles valeurs le modèle accepte, et `check_compose_template.py` le tient
  à ces valeurs, modèle par modèle ; une entrée plus lente que l'attente du routeur a la sienne. Un client qui envoie
  son niveau l'emporte. [`docs/ROUTING.md`](ROUTING.md) dit le niveau de chaque entrée.
- Un routeur n'a qu'**un nom**, celui que tape un client (`Auto-Pro`, `Auto-Flash`...), et sa cascade est écrite sous ce nom : LiteLLM cherche les replis sous le nom qui a été demandé, donc un nom sans cascade ne retomberait sur rien quand la tête échoue. Deux noms pour un routeur seraient deux cascades à tenir au même niveau et un client qui choisit au hasard entre les deux : les anciens noms (`pro`, `flash`, `auto`, `auto-fast`, `auto-pro`...) n'existent plus, et `check_compose_template.py` refuse un routeur publié sous un autre nom que le sien.
- `check_compose_template.py` rend la configuration pour des ensembles de clés qui couvrent chaque cas de chaque
  condition du template (voir [ce que `check_compose_template.py` vérifie](../CONTRIBUTING.md#vérifier-une-modification-du-template)), et tient chaque rendu aux règles ci-dessus ; en particulier, un alias de routeur doit pointer sur le premier membre de sa cascade telle que le template l'écrit, et la cascade rendue doit être le reste, sans cette tête.
  Il tient aussi le fichier compose à la même table : le conteneur de la passerelle doit recevoir chaque clé sous le
  nom que la configuration lit, qui n'est pas toujours celui du fournisseur (`NVIDIA_NIM_API_KEY`, pas
  `NVIDIA_API_KEY`). Il tient enfin les identifiants à leur forme : un par clé donnée et aucun pour une clé qui ne
  l'est pas, chacun nommé d'après sa variable, et chaque entrée sur un identifiant qui existe, sans clé à elle.
- Toute entrée d'un mode qui a un routeur (texte, transcription, synthèse vocale, décisions, extraction, modèles
  gardés à part) est membre d'une cascade ou cible d'un alias, sauf celles que `check_compose_template.py` déclare
  appelées par leur nom (`LITELLM_CALLED_BY_NAME`), chacune avec sa raison : un modèle qu'on peut appeler est
  routé, et un modèle qu'on ne peut pas appeler est supprimé ou commenté avec sa raison. Les modèles d'embeddings,
  qu'aucun routeur ne sert, sont exemptés. Ces entrées sont les mêmes que celles de la section « Entrées appelées
  par leur nom » de [`docs/ROUTING.md`](ROUTING.md), ce que `check_routing_document.py` vérifie.

#### Les clés dans `/ui` : des identifiants nommés, jamais saisis dans `/ui`

Chaque clé fournisseur arrive à LiteLLM comme un **identifiant nommé** du `credential_list` de `LiteLLM_config.yaml.j2`
(`gemini`, `mistral`, `groq`, `openrouter`, `deepseek`, `cloudflare`, `zai`, `requesty`, `nvidia-nim`, `cent-ai`,
`aion-labs`, `vercel-ai-gateway`, `anthropic-console`, `voyage`, `axforge`, `synap`, `bazaarlink`, `meganova`, `typhoon`, `moondream`, `sea-lion`, `inpherio`, et `<fournisseur>-<étiquette>` pour la clé d'un autre compte), et les entrées disent `litellm_credential_name`
là où elles disaient `api_key`. L'onglet « LLM Credentials » de `/ui` les liste donc, avec la source `config` : la
valeur y est masquée (il en reste les deux premiers et les deux derniers caractères, pour l'administrateur seul : un
utilisateur interne reçoit un 401 sur `GET /credentials`), et LiteLLM refuse de la modifier ou de la supprimer depuis `/ui` ou l'API.
Les entrées des passerelles sans clé (Kilo Gateway, OVHcloud, OmniRoute) gardent leur marqueur littéral : ce n'est pas un secret.

Le fournisseur reçoit la même clé qu'avant : LiteLLM donne à l'entrée celle de son identifiant au moment de la requête, et la
variable d'environnement, donc le coffre, reste la seule source d'une clé. Mesuré avec un faux fournisseur local, la clé
reçue est la même, entrée et identifiant côte à côte, pour neuf familles de fournisseurs (Gemini, Mistral, Groq, OpenRouter,
DeepSeek, Z AI, NVIDIA, Cloudflare et les entrées `openai/`), en flux comme en vecteurs ; une cascade se replie et se refroidit
comme avant, et Cloudflare lit toujours `CLOUDFLARE_ACCOUNT_ID` lui-même.

> [!WARNING]
> **Ne jamais ajouter ni modifier un identifiant depuis `/ui`.** LiteLLM garde en base ceux qu'on y saisit, et quand l'un porte le
> nom d'un identifiant déclaré ici, c'est lui qui prend sa place au démarrage suivant (mesuré) : la clé envoyée n'est plus celle
> du coffre, et rien n'échoue. Un nom qu'aucun identifiant ne déclare n'est pas une erreur pour LiteLLM non plus : la requête part
> sans clé, ou avec celle que le fournisseur lit dans l'environnement, qui est celle du compte par défaut. Les deux contrôles
> refusent ce second cas. **Avant le premier déploiement qui passe aux identifiants**, vérifier qu'aucun identifiant de ces noms
> n'existe déjà en base, avec cette commande, qui ne change rien et n'affiche aucune clé (une ligne `db` est à supprimer
> depuis `/ui` avant) :

```sh
docker exec "$(docker ps --quiet --filter name=litellm | head -n 1)" python3 -c 'import json, os, urllib.request; request = urllib.request.Request("http://localhost:4000/credentials", headers={"Authorization": "Bearer " + os.environ["LITELLM_MASTER_KEY"]}); print(*(item["credential_name"] + " " + item["source"] for item in json.load(urllib.request.urlopen(request))["credentials"]), sep="\n")'
```

Deux traces restent visibles du passage : chaque requête d'une entrée à identifiant porte l'étiquette `Credential: <nom>` parmi
les étiquettes de suivi de sa consommation, et l'identifiant interne de chaque entrée change une fois, ce qui remet à zéro les
refroidissements en cours dans Redis.

Les conditions et les quotas de chaque fournisseur dont le rôle reçoit une clé (NVIDIA, Cent AI, Vercel AI Gateway, Anthropic, Cloudflare Workers AI, Z AI) sont dans [`docs/PROVIDERS.md`](PROVIDERS.md#les-fournisseurs-dont-la-clé-est-donnée--conditions-et-quotas).

## Les routeurs et les capacités

### Les fournisseurs gratuits examinés, ceux retenus et ceux écartés

Le registre des fournisseurs gratuits examinés, ceux retenus et ceux écartés, avec l'offre, les limites, le verdict et la page lue de chacun, et les conditions et quotas de Gemini, de Kilo Gateway, d'OVHcloud AI Endpoints et de Requesty, est dans [`docs/PROVIDERS.md`](PROVIDERS.md#les-fournisseurs-gratuits-examinés-ceux-retenus-et-ceux-écartés).

### Choisir à la place du client : le routeur `Auto`

Un client qui ne veut pas choisir son routeur (LibreChat en laisse le choix à la personne, un agent doit le coder en dur) demande `Auto`. LiteLLM note chaque requête localement avec le classement heuristique de son `complexity_router` (longueur, présence de code, mots de raisonnement, termes techniques, quelques motifs de plusieurs étapes), en moins d'une milliseconde, sans appeler un modèle ni calculer un embedding, puis réécrit le modèle de la requête en celui du niveau obtenu. Un client qui veut un routeur précis le nomme toujours.

| Niveau | Score (bornes par défaut de LiteLLM, lues le 2026-11-23) | Routeur visé |
| --- | --- | --- |
| `SIMPLE` | moins de 0,15 | `Auto-Flash-Lite` |
| `MEDIUM` | de 0,15 à 0,35 | `Auto-Flash` |
| `COMPLEX` | de 0,35 à 0,60 | `Auto-Pro` |
| `REASONING` | plus de 0,60 | `Auto-Pro` : une seule cascade sert les deux niveaux du haut, et une copie pour le dernier serait une seconde liste à tenir au même niveau |

**Les niveaux nomment des routeurs, pas leurs têtes, et c'est ce qui garde les cascades.** LiteLLM cherche les replis sous le nom qui a été demandé après le choix, donc un niveau qui nomme `Auto-Flash` retombe sur la cascade d'`Auto-Flash`, alors qu'un niveau qui nommerait directement le modèle de tête n'aurait plus aucun repli. Mesuré le 2026-11-23, avec des fournisseurs simulés dont la tête répond 429 et dont le deuxième membre échoue lui aussi : sur chacun des quatre niveaux, en flux ou non, la requête passe au premier membre qui répond, comme quand le routeur est nommé. Même résultat avec le fichier rendu avec toutes les clés, chargé dans le routeur de LiteLLM et chaque tête en échec : le membre qui répond est le même par `Auto` et par le routeur nommé. Le niveau est décidé avant l'appel, donc un membre qui échoue ne fait pas descendre ni monter la requête de niveau.

**Ce que `Auto` ne demande pas.** Ni Redis, ni base, ni licence : le code de la voie heuristique n'a aucune barrière de licence ni d'offre payante (lu le 2026-11-23), un proxy démarré avec sa base et sans clé de licence a servi les trois niveaux (fournisseurs simulés), et un autre, sans base, a chargé le fichier rendu avec toutes les clés. Seul le réglage du classement (poids, bornes, mots-clés) est limité par la licence de LiteLLM, à un routeur modifié sans licence : aucun n'est posé ici, et `check_compose_template.py` refuse tout réglage.

**Ce qu'une clé doit savoir.** LiteLLM saute un repli que l'appelant n'a pas le droit d'appeler : une clé qui nomme seulement `Auto` (ou seulement un routeur) reçoit le 429 de la tête au lieu de la cascade (mesuré le 2026-11-23, et vrai d'un routeur nommé directement comme d'`Auto`). La clé doit donc porter aussi les membres des cascades, c'est-à-dire le groupe `LLM`. C'est pourquoi `Auto` est une **entrée** du `model_list`, dans le groupe `LLM` comme tout ce qui n'est pas un alias de tête : une clé limitée à `LLM` l'atteint et la liste, celle d'un compte LibreChat sans que `Artificial_Intelligence_LibreChat_gateway_key_models` la nomme. Elle n'est pas dans `Artificial_Intelligence_Claude_code_additional_models` : la clé de l'agent est limitée à des routeurs, et la cascade d'`Auto-Code-Agent` est tenue à des appels d'outils stricts que celle d'`Auto-Flash-Lite` ne garantit pas.

**Deux réglages par défaut sont coupés**, parce qu'ils font ce que cette passerelle ne veut pas :

- `max_tokens_from_tier_model` remplace le `max_tokens` du client par le plafond de sortie de la tête du routeur choisi (mesuré le 2026-11-23 : un appel qui en demandait 100 est arrivé chez la tête avec son plafond), si bien qu'une réponse courte demandée n'est pas respectée et que le quota de jetons de la tête sert à une longue ;
- `context_compaction` fait résumer par un modèle des niveaux une conversation qui approche la limite du modèle choisi : un appel que personne n'a demandé, et une réécriture de ce que le client a envoyé.

**L'heuristique se trompe, et c'est le prix de l'absence d'appel.** Elle lit des mots, pas la difficulté. Mesuré le 2026-11-23 : « hi » et « What is the capital of France? » vont à `SIMPLE` ; demander d'écrire en Python une fonction qui lit un CSV va à `MEDIUM` ; concevoir une classe de pool de connexions réparti avec contrôle de concurrence va à `COMPLEX` ; un « think step by step » sur un limiteur de débit réparti va à `REASONING`. Mais « Explain how a hash map handles collisions and compare chaining with open addressing », une question de fond sans mot de code ni terme technique de la liste, a un score de 0 et va à `SIMPLE`. Un client qui sait que sa question est difficile nomme `Auto-Pro`.

**Un niveau qui nomme un groupe que personne ne sert n'est pas refusé au chargement.** LiteLLM charge le fichier et fait échouer les requêtes qui tombent sur ce niveau (mesuré le 2026-11-23). L'entrée n'est donc rendue que lorsque les trois routeurs le sont, et deux contrôles tiennent le reste : `check_compose_template.py` exige `Auto` exactement quand ses trois routeurs sont servis, avec ses niveaux, ses deux réglages coupés, aucune clé, aucune cascade ni alias, et rien d'autre dans sa configuration ; `check_LiteLLM_account_isolation.py` ne la compte pas comme une entrée sans compte (elle n'appelle aucun fournisseur) et refuse un niveau qui nomme un groupe non déclaré, un autre routeur de ce genre, ou des groupes de comptes différents.

**Ce qui a été écarté.** Un classifieur par modèle (un appel de plus par requête, sur un quota gratuit), la correspondance sémantique par embeddings (un appel d'embedding par requête, sur le quota Gemini) et l'ancien routeur sémantique (déprécié par LiteLLM) : la voie heuristique coûte zéro appel, et les trois autres se rouvrent si elle se révèle trop souvent fausse.

### La transcription de la parole : le routeur `Auto-STT`

Un client qui envoie de l'audio à `/v1/audio/transcriptions` demande le modèle `Auto-STT`, qui est un alias comme `Auto-Pro` ou `Auto-Flash` : celui de la tête de sa cascade dont le fournisseur a une clé, et rien du tout quand aucun membre n'a de clé. La cascade est `whisper-large-v3-groq`, puis `whisper-large-v3-turbo-groq`, puis `gemini-3-5-transcribe`. Ses entrées portent `model_info.mode: audio_transcription`, et `check_compose_template.py` refuse une cascade `Auto-STT` qui contient un modèle d'un autre mode, une cascade de texte qui contient un modèle audio, un `Auto-STT` servi sans clé de Groq ni de Gemini et un alias qui n'est pas la tête de sa cascade. Aucune variable n'est ajoutée : les clés sont celles de Groq et de Gemini.

L'ordre n'est classé par aucun script : il est décidé à la main, écrit comme placements dans `.github/LiteLLM_router_contracts.yaml`, que `generate_cascade_order.py` respecte, par le taux d'erreur sur les mots que Groq publie sur sa page « Speech to Text » (10,3 % pour `whisper-large-v3`, 12 % pour `whisper-large-v3-turbo`, relue le 2026-11-22), le modèle payant passant après les trois gratuits, et celui de Google après ceux de Groq à cause de ce que son palier gratuit fait de l'audio (voir le groupe 1). Les deux modèles de Groq sont deux entrées pour que chacun ait son propre quota. Le code de LiteLLM a été lu pour s'assurer que le routeur applique les cascades de repli et les alias de groupe aux appels de transcription comme à ceux de chat : la route `/audio/transcriptions` appelle `atranscription`, qui passe par la même marche de repli que `aembedding` et `aspeech`, sous le nom demandé.

> [!NOTE]
> **Ce qui n'est pas établi.** Groq ne nomme pas le français, seulement « multilingual », et ne donne aucun taux par langue ; le tableau de limites de sa page affiche 20 requêtes par minute et 7,2K secondes d'audio par heure pour les deux modèles, sans que le plan auquel il se rapporte soit établi ; son corps de fichier est limité à 25 Mo sur l'offre gratuite. Le prix de Voxtral par minute, une éventuelle offre gratuite et la politique sur les données de l'API de Mistral n'ont pas été trouvés sur ses pages.

**Groupe 1 -- utilisés aujourd'hui.**

| Fournisseur | Offre gratuite | Limites | Verdict |
| --- | --- | --- | --- |
| ![Groq][badge-Groq] (`whisper-large-v3`, `whisper-large-v3-turbo`) | Palier gratuit, route compatible OpenAI, `groq/whisper-large-v3` dans LiteLLM | 25 Mo par fichier en gratuit, 100 Mo en payant, durée minimale facturée de 10 secondes ; limites par organisation. Ne conserve pas les données d'inférence par défaut, journaux jusqu'à 30 jours pour la fiabilité et les abus ; entraînement : non indiqué | Routé, têtes de la cascade, `whisper-large-v3` d'abord |
| ![Google Gemini][badge-Gemini] (`gemini-3.5-transcribe`) | Gratuit sur le palier gratuit, `gemini/gemini-3.5-transcribe` dans LiteLLM ; clé déjà donnée | 3 requêtes par minute, 10 K jetons par minute et 25 requêtes par jour (voir [« Gemini : conditions et quotas du palier gratuit »](PROVIDERS.md#gemini--conditions-et-quotas-du-palier-gratuit)). **Hors de l'EEE, de la Suisse et du Royaume-Uni, le palier gratuit sert à améliorer les produits de Google et des relecteurs humains peuvent lire les entrées et sorties, ce qu'un enregistrement portant la voix de tiers ne supporte pas** | Routé en troisième, sur l'autorisation du mainteneur du 2026-11-22, qui accepte ce coût ; un appelant qui ne peut pas l'accepter ne donne pas de clé Gemini à une passerelle qui sert `Auto-STT` |
| ![Mistral][badge-Mistral] (Voxtral) | Aucune pour l'API (voir le groupe 1 du [registre des fournisseurs](PROVIDERS.md#les-fournisseurs-gratuits-examinés-ceux-retenus-et-ceux-écartés)) ; `mistral/voxtral-mini-latest` dans LiteLLM ; le français figure parmi les langues de la documentation | Prix par minute et politique sur les données de l'API : non trouvés | Non routé : `voxtral-mini-mistral` est commenté, payant comme tout Mistral |
| ![OVHcloud AI Endpoints][badge-OVHcloud] (`whisper-large-v3`, `whisper-large-v3-turbo`) | Dans le catalogue sans clé, à 0 (lu le 2026-11-24) ; route compatible OpenAI `/audio/transcriptions`, fournisseur `openai/` de LiteLLM avec un `api_base` | Aucune limite lue ; les appels de la session ont tous répondu « API rate limit exceeded », ce qui ne dit rien du modèle | Entrées `whisper-large-v3-ovh` et `whisper-large-v3-turbo-ovh` appelées par leur nom, **non essayées** ; pas dans `Auto-STT`, qui n'existe que lorsqu'un fournisseur à clé y répond |
| ![MegaNova][badge-MegaNova] (`Systran/faster-whisper-large-v3`) | Quota quotidien du second palier (dépôt unique de 1 USD, usage payant laissé coupé), route compatible OpenAI `/v1/audio/transcriptions`, fournisseur `openai/` de LiteLLM avec un `api_base` | 5 000 requêtes par jour d'après la page des quotas, 300 d'après la page du second palier : les deux pages se contredisent et la page des quotas est suivie, voir [le registre](PROVIDERS.md) ; le catalogue ne marque pas le modèle `free` et le facture 0,006 la minute | Routé en dernier d'`Auto-STT` (lu le 2026-12-12) |

**Groupe 2 -- à ajouter.**

| Fournisseur | Offre gratuite | Limites | Verdict |
| --- | --- | --- | --- |
| ElevenLabs Scribe | 10 000 crédits gratuits par mois à 330 crédits la minute, soit environ 30 minutes par mois (**calcul**) ; `elevenlabs/scribe_v1` dans LiteLLM | La page des tarifs relue le 2026-11-24 ne donne pas la ligne de l'offre gratuite de l'API, et les conditions n'ont pas été lues | Un quota mensuel qui se renouvelle se prend, même étroit : à ajouter après lecture de ces deux pages ; une variable de clé, son entrée dans la table `has` et un lecteur de catalogue |
| ![Cloudflare Workers AI][badge-Cloudflare] (`whisper-large-v3-turbo`) | 10 000 « neurons » par jour, soit environ 214 minutes d'audio par jour (46,6 neurons par minute, **calcul**, non publié tel quel) ; aucune rétention des données ni entraînement | Pas de route de transcription compatible OpenAI, et aucune chaîne `cloudflare/` de transcription dans LiteLLM : l'appel est natif | À ajouter le jour où la passerelle sait l'appeler ; **non routable aujourd'hui** |

**Groupe 3 -- écartés, avec la raison.**

| Fournisseur | Ce qui est offert | Raison de l'écart |
| --- | --- | --- |
| Azure AI Speech (palier F0) | 5 heures d'audio gratuites par mois, transcription en temps réel seulement | API native, aucune chaîne de transcription dans LiteLLM, compte Azure exigé |
| Deepgram | 200 $ de crédit une seule fois, sans carte ni échéance ; `deepgram/nova-2` dans LiteLLM ; ne stocke pas les transcriptions | Crédit unique, pas de palier durable ; le français n'est pas nommé |
| AssemblyAI, Speechmatics, Gladia | Crédits d'essai uniques (50 $, 100 $ pendant 12 mois, 50 EUR pendant un an) | Crédits uniques, aucune route dans LiteLLM |
| OpenAI (`gpt-transcribe`, `whisper-1`) | Aucune offre gratuite trouvée pour l'API ; `whisper-1` s'arrête le 2027-02-26 | Payant |
| AWS Transcribe | 60 minutes d'audio par mois pendant 12 mois à partir de la première requête (page des tarifs relue le 2026-11-24) | Essai limité dans le temps, API native, aucune chaîne de transcription dans LiteLLM |
| Soniox, Together AI, Fireworks, Hugging Face, Google Cloud Speech-to-Text | Aucun palier gratuit durable trouvé, ou non évalué (page de Fireworks introuvable, page de Google non récupérable ; Hugging Face : pas de crédit mensuel pour les comptes gratuits) | Rien d'établi ; aucun n'est un verdict |

Pages officielles lues le 2026-11-22 :

- Groq : pages « Speech to Text », « Rate limits » et « Your data » de sa documentation
- Mistral : la page de sa documentation sur la transcription audio (la liste des langues) et sa page « Pricing »
- Google Gemini API : pages « Pricing » et « Terms of service »
- LiteLLM : pages « Audio Transcription » et « Providers » de sa documentation
- Cloudflare Workers AI : sa page « Pricing » et la page de sa documentation sur les points d'accès compatibles OpenAI
- Azure AI Speech : page « Pricing » ; ElevenLabs : page « Pricing » ; Deepgram : page « Pricing »

### La synthèse vocale : le routeur `Auto-TTS`

`Auto-TTS` est un routeur comme `Auto-Pro` ou `Auto-Flash` -- un alias du premier membre de sa cascade dont la clé est donnée, avec sa cascade sous ce nom -- mais pour `/v1/audio/speech` : le client envoie le texte et un nom de voix, la réponse est un fichier audio. Il n'ajoute aucune variable : il existe dès que la clé Gemini est donnée, et n'existe pas sans elle. Il n'est pas classé (aucun classement de modèles vocaux n'a été lu ici) et n'a pas de contrat de `.github/LiteLLM_router_contracts.yaml`, seulement des placements : l'ordre de sa cascade est décidé à la main, et `check_compose_template.py` tient le routeur aux mêmes règles que les cinq autres, plus une : un modèle vocal (`model_info.mode: audio_speech`) n'entre dans aucune cascade de texte, et un modèle de texte dans aucune cascade vocale.

**Ce qui a été lu dans le code de LiteLLM** (le 2026-11-22), parce que la documentation ne le dit pas : le routeur applique `fallbacks` et `model_group_alias` à `/audio/speech` comme au chat, et un essai contre un faux serveur Google l'a confirmé (une réponse 429 de la tête de cascade fait répondre le membre suivant). Les deux modèles Gemini sont servis par le fournisseur `gemini/` de LiteLLM, qui traduit les noms de voix d'OpenAI vers les voix de Gemini.

| Cascade `Auto-TTS` | Modèle | Pourquoi là |
| --- | --- | --- |
| 1 | `gemini-3.8-flash-tts` | Le modèle complet ; le français est listé comme pris en charge par la page « Speech » de la documentation de l'API Gemini |
| 2 | `gemini-3.8-flash-lite-tts` | Le même fournisseur, un modèle à lui : il répond quand le premier est refusé pour quota : Google compte le quota par modèle, 10 requêtes par jour chacun au palier gratuit |

Les trois modèles de préversion plus anciens ne sont pas routés : la page « Deprecations » les arrête au plus tôt le 2026-12-18.

**Ce que l'appelant reçoit.**

- Un fichier **WAV** par défaut (mono, 16 bits, un en-tête à 24 kHz écrit par LiteLLM : le débit réel de Google n'a pas été relu), ou du **PCM brut** avec `response_format: pcm`. Gemini ne produit rien d'autre : `mp3`, `opus`, `aac` ou `flac` sont refusés par LiteLLM avant tout appel, pour les deux membres à la fois. Convertir en mp3 ou en opus est l'affaire de l'appelant.
- Les noms de voix d'OpenAI `alloy`, `ash`, `ballad`, `cedar`, `coral`, `echo`, `fable`, `marin`, `onyx`, `sage`, `shimmer` et `verse` sont traduits en voix Gemini. **`nova` ne l'est pas** : LiteLLM le transmet tel quel, et ce n'est pas un nom de voix Gemini. Un nom de voix Gemini (`Kore`, `Puck`, `Sulafat`...) passe directement. La page « Speech » en liste trente, avec un descripteur de style et sans genre.
- Aucune voix masculine française n'est établie ici : ni la page de Gemini ni celle de Mistral n'en donne.

**Mistral Voxtral n'est pas routé.** LiteLLM traduit six noms d'OpenAI vers des voix **anglaises** de Mistral et transmet les autres tels quels comme identifiants de voix Mistral, et la langue se règle par la voix, non par un paramètre : un appelant qui demande `alloy` pour du texte français serait lu par une voix anglaise. Ses voix françaises (quatre, toutes féminines : Marie, Manon, Lea, Camille) se demandent par leur propre identifiant, ce qu'une cascade partagée avec Gemini ne permet pas. L'entrée `voxtral-mini-tts-mistral` est commentée dans `LiteLLM_config.yaml.j2`, payante comme tout Mistral ; si elle revenait, elle resterait hors de toute cascade, pour cette raison.

**Les données.** Le palier gratuit de l'API Gemini n'est pas fait pour du texte sensible : hors de l'EEE, de la Suisse et du Royaume-Uni, le contenu sert à améliorer les produits de Google (voir [« Gemini : conditions et quotas du palier gratuit »](PROVIDERS.md#gemini--conditions-et-quotas-du-palier-gratuit)). Un texte qu'on ne veut pas voir réutilisé ne passe pas par `Auto-TTS` avec une clé du palier gratuit. Le quota de ces deux modèles est de 10 requêtes par jour chacun.

**Le registre des fournisseurs de synthèse vocale**, lu le 2026-11-22, dans le même ordre que celui des fournisseurs de texte. Les pages de LiteLLM listent comme fournisseurs de `/audio/speech` OpenAI, Azure OpenAI, Azure AI Speech, AWS Polly, Vertex AI, Gemini, ElevenLabs, MiniMax et Mistral : Groq, Cloudflare, Together, Deepgram, Cartesia et Edge n'y sont pas.

**Groupe 1 -- utilisés ou examinés.**

| Fournisseur | Offre gratuite | Limites | Verdict |
| --- | --- | --- | --- |
| ![Google Gemini][badge-Gemini] (API) | Quota des services non payants, « free of charge with generous limits » d'après la page des tarifs ; 10 requêtes par jour et par modèle de synthèse | Format WAV ou PCM seulement ; deux voix par conversation au plus ; contenu réutilisé par Google sur le palier gratuit hors de l'EEE, de la Suisse et du Royaume-Uni | Routé, `gemini-3.8-flash-tts` puis `gemini-3.8-flash-lite-tts` |
| Mistral Voxtral | Aucune : la clé du dépôt est payante, le prix à la minute et un palier d'essai n'ont pas été trouvés | Sortie mp3, wav, pcm, flac ou opus ; la langue se règle par la voix ; quatre voix françaises, toutes féminines | Non routé, payant : l'entrée est commentée ; elle resterait hors de `Auto-TTS`, car les noms de voix d'OpenAI y donnent des voix anglaises et les voix françaises se demandent par leur identifiant |
| ![Groq][badge-Groq] (Orpheus) | Palier gratuit : 10 requêtes par minute, 100 par jour et 3,6 K jetons par jour pour l'anglais et pour l'arabe (saoudien), d'après la page des limites lue le 2026-11-24 ; les deux sont des modèles en préversion | Pas de français ; la route `/audio/speech` de ces identifiants par le fournisseur `groq/` de LiteLLM n'est confirmée par aucune page lue | Routé par son nom (`orpheus-v1-english-groq`, `orpheus-arabic-saudi-groq`), **non essayé**, hors de `Auto-TTS` qui demande du français |
| ![OVHcloud AI Endpoints][badge-OVHcloud] (`nvr-tts-*`) | Dans le catalogue sans clé, à 0 : quatre voix NVIDIA Riva, en anglais, espagnol, italien et allemand (lu le 2026-11-24) | Pas de français ; les appels de la session ont tous répondu « API rate limit exceeded » | Routé par son nom, **non essayé**, hors de `Auto-TTS` |

**Groupe 2 -- à ajouter.**

| Fournisseur | Offre gratuite | Limites | Verdict |
| --- | --- | --- | --- |
| Azure AI Speech (palier F0) | « Always » : 0,5 million de caractères neuronaux par mois, sur une ressource au palier F0 dont les quotas ne se règlent pas (page des tarifs et page des quotas lues le 2026-11-24) ; voix françaises masculines HenriNeural, ClaudeNeural, AlainNeural, JeromeNeural, MauriceNeural, YvesNeural et RemyMultilingualNeural, d'après la page des langues. LiteLLM sait appeler le service (route de synthèse « Azure AVA » vers `tts.speech.microsoft.com`, clé et région) | 20 transactions par 60 secondes au palier F0, 10 minutes d'audio au plus par requête. Un compte Azure exige un numéro de téléphone et une carte non prépayée ; avec le compte gratuit il faut passer au paiement à l'usage « within 30 days or after you've used your credit » pour garder les services gratuits, sinon « your account and services will be disabled » | **Écarté** (décidé le 2026-11-29, après avoir été branché) : le compte exige une carte et passe au paiement à l'usage à la fin de l'essai de 30 jours, sans plafond de dépense possible. La ressource F0 ne facture pas, mais rien ne plafonne le compte, ce que la règle des paliers gratuits refuse ; une ressource créée par erreur au palier payant se facturerait |

**Groupe 3 -- écartés, avec la raison.**

| Fournisseur | Ce qui est offert | Raison de l'écart |
| --- | --- | --- |
| ![Cloudflare Workers AI][badge-Cloudflare] | MeloTTS (`lang` à `fr` accepté) ; les modèles Aura n'ont pas le français | MeloTTS est marqué « Deprecated 11/20/2026 », donc déjà passé ; aucune route de type OpenAI ni chaîne LiteLLM |
| Cartesia | Plan gratuit de 20 000 crédits par mois (environ 20 000 caractères), français listé | Aucune route de LiteLLM pour `/audio/speech` ni point d'accès compatible OpenAI (la liste lue le 2026-11-22 ne le nomme pas) ; en plus, le plan gratuit n'a pas la licence d'usage commercial et les services sont « designed for users in the United States only » |
| Deepgram Aura | 200 dollars, une seule fois | Crédit unique ; pas de français indiqué |
| Together AI, OpenAI | Aucune | Payants (Kokoro 4 dollars le million de caractères, Orpheus 15 ; `tts-1` 15 dollars le million) |
| edge-tts | Client non officiel du service de lecture à voix haute de Microsoft Edge : sans clé, de nombreuses voix françaises dont des masculines | Usage non officiel d'un service de Microsoft ; son README ne dit rien des conditions, de la stabilité ni des limites |
| AWS Polly | Voix standard : 5 millions de caractères par mois, sans durée indiquée sur la page des tarifs ; neuronales (1 million), longue forme (500 000) et génératives (100 000) « for the first 12 months » ; fournisseur natif de LiteLLM (`aws_polly`) | La seule voix française masculine en voix standard est Mathieu ; les meilleures, Rémi (neuronale et générative) et Florian (générative), sont des offres de douze mois. Un compte AWS créé depuis le 2025-07-15 démarre sur un « free plan » de 100 à 200 $ de crédits qui « ends after six months or when your credits are fully used », puis « your account closes automatically » sauf passage au plan payant, qui n'a pas de plafond de dépense à zéro (les actions de Budgets s'appuient sur des données de facturation en retard) | Une voix standard ne vaut pas un compte qui se ferme au bout de six mois ou passe payant sans plafond. LiteLLM sait pourtant l'appeler : ce n'est pas la raison. Pages lues le 2026-11-24 |
| ElevenLabs | Plan gratuit de 10 000 crédits par mois, soit environ 10 minutes de synthèse d'après la colonne « Minutes included » de la page des tarifs ; fournisseur natif de LiteLLM (`elevenlabs`) (page des tarifs et conditions lues le 2026-11-24) | Les conditions réservent le plan gratuit à un usage non commercial (« Free User ... non-commercial purposes ») et la documentation de facturation y ajoute l'attribution ; dix minutes par mois sont trop étroites pour une voix de passerelle. L'accès à l'API avec le plan gratuit n'est écrit sur aucune page lue |
| Unreal Speech | 250 000 caractères d'après la page des tarifs, 1 million d'après l'accueil, qui dit aussi que les caractères se réinitialisent le 1er de chaque mois tout en décrivant une allocation unique : les deux pages se contredisent ; attribution (un lien vers le site) obligatoire au plan gratuit (pages lues le 2026-12-12) | API propre (`https://api.v8.unrealspeech.com`, chemins `/stream`, `/speech`, `/synthesisTasks`), compatibilité OpenAI non mentionnée ; aucune route dans LiteLLM ; renouvellement incertain |
| Rime | 50 $ d'usage par mois, renouvelés, sans report ni carte, pour les modèles Prism, Mist v3, Coda v2 et la transcription ; environ 1 000 caractères par minute en synthèse (page des [tarifs](https://rime.ai/pricing) et documentation lues le 2026-12-12) | API propre (HTTP et WebSocket sur `https://coda.api.rime.ai/`, jeton Bearer), compatibilité OpenAI non mentionnée ; aucune route dans LiteLLM ; la page de confidentialité n'est pas lue |
| Fish Audio | Le modèle `s3-pro-free` à 0 $ « under fair-use limits » non définies, et le plan web à 8 000 crédits par mois, sans carte ; l'API se facture à part (page [Pricing and rate limits](https://docs.fish.audio/developer-guide/models-pricing/pricing-and-rate-limits) et [conditions](https://fish.audio/terms/) lues le 2026-12-12) | API propre (`https://api.fish.audio`, `/v1/tts`), pas de route dans LiteLLM ; les conditions réservent l'usage gratuit à un usage « personal, non-commercial » et disent que le contenu peut servir à entraîner des modèles ; la carte pour obtenir une clé d'API n'est pas écrite |
| Google Cloud Text-to-Speech | Par mois et par type de voix : 4 millions de caractères en Standard et en WaveNet, 1 million en Neural2, Studio, Polyglot (préversion) et Chirp 3: HD ; Gemini-TTS sans palier gratuit (page des [tarifs](https://cloud.google.com/text-to-speech/pricing) lue le 2026-12-12) | La facturation doit être activée (« You must enable billing ») et tout dépassement est facturé automatiquement ; les budgets ne font qu'alerter, les plafonds de dépense n'existent pas pour ce service, et ses quotas sont par minute, sans quota mensuel de caractères : un plafond à zéro n'est pas atteignable d'après les pages lues. LiteLLM n'en montre que l'exemple `vertex_ai` de Gemini-TTS, sans palier gratuit ; les voix classiques ne sont pas confirmées |
| Speechify | Plan Free à 0 $ par mois, sans carte : 500 000 caractères de Simba 3.0 ou 3.2, ou 333 000 de Simba 3.5, par mois, renouvelés ; « When that runs out, requests pause until the next month, and Free can't top up » (page des [tarifs](https://speechify.ai/pricing) lue le 2026-12-12) | Le point d'accès `POST https://api.speechify.ai/v1/audio/speech` n'est pas celui d'OpenAI, ce qu'un essai du 2026-12-12 a établi : il exige un champ `voice_id` (la réponse sans lui est une erreur de validation) et répond de l'audio en base64 dans un JSON (`audio_data`), non un flux audio, et LiteLLM n'a aucun fournisseur de ce nom : la route `openai/` ne lirait pas la réponse |

**Groupe 4 -- pistes non vérifiées.** Aucune.

**La synthèse locale.** Piper (qui a des voix françaises masculines) ou Kokoro tournant sur le processeur du serveur est la voie saine pour une voix masculine française, sans envoyer de texte à un tiers : elle est suivie par une issue du dépôt, et n'est pas promise ici.

Pages officielles lues :

- Google Gemini API : pages « Speech », « Pricing », « Deprecations » et ses conditions d'utilisation
- Mistral : documentation du modèle Voxtral de synthèse vocale
- LiteLLM : page « Text to Speech » de sa documentation, et son code source
- AWS Polly : pages [Pricing](https://aws.amazon.com/polly/pricing/) et [des voix standard](https://docs.aws.amazon.com/polly/latest/dg/standard-voices.html), [Free Tier](https://aws.amazon.com/free/) et [plans gratuits](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html), relues le 2026-11-24
- Groq : page « Text to Speech » de sa documentation
- Cloudflare Workers AI : page du modèle MeloTTS et page « Models »
- Cartesia : pages des tarifs et de confidentialité
- Deepgram, Together AI, OpenAI : pages des tarifs
- Azure AI Speech : [Pricing](https://azure.microsoft.com/en-us/pricing/details/cognitive-services/speech-services/), [Quotas and limits](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-services-quotas-and-limits), [Language support](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support) et [Azure account](https://azure.microsoft.com/en-us/pricing/purchase-options/azure-account), lues le 2026-11-24
- ElevenLabs : [Pricing](https://elevenlabs.io/pricing), [Terms of Use](https://elevenlabs.io/terms-of-use) et [Billing](https://elevenlabs.io/docs/overview/administration/billing), lues le 2026-11-24
- edge-tts : son README
- Speechify, Unreal Speech, Rime, Fish Audio et Google Cloud Text-to-Speech : pages des tarifs et de la documentation citées dans leurs lignes, lues le 2026-12-12

### Décider et extraire : les routeurs `Auto-Decision` et `Auto-Extraction`

Deux routeurs qui ne sont pas du chat, servis dès que la clé Cloudflare est donnée, et faits pour les automatisations (n8n, par exemple) plutôt que pour une conversation. Ils ont leurs propres routes de LiteLLM, et non `/v1/chat/completions` : les nœuds « OpenAI » de n8n ne savent pas les appeler, un nœud « HTTP Request » avec la clé de la passerelle en `Authorization: Bearer` le fait.

| Routeur | Route | Ce qu'on envoie | Ce qu'on reçoit | Cascade |
| --- | --- | --- | --- | --- |
| `Auto-Decision` | `POST /v1/systemone` | un `state` (texte, objet ou liste) et des `questions` typées : `noul` (oui ou non), `choice` (une option parmi des `criteria`), `score` (un niveau sur une échelle) | une probabilité pour chaque réponse permise de chaque question | Clef (27B), puis Clef Omni, puis Clef Flash |
| `Auto-Extraction` | `POST /v1/extraction` | un `state` (texte), éventuellement des images ou des PDF, et des `fields` typés : texte, date, nombre, liste, estimation dans un intervalle | chaque valeur, avec sa confiance, ou `null` quand le texte ne la donne pas | Clairic, puis Clairic Flash |

Exemple, le tri d'un message d'assistance :

```bash
curl -s "$GATEWAY/v1/systemone" -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" -d '{
  "model": "Auto-Decision",
  "state": "Le paiement échoue pour tous les clients depuis une heure.",
  "questions": {
    "urgent": {"type": "noul", "instructions": "La demande est-elle urgente ?"},
    "equipe": {"type": "choice", "criteria": {"facturation": "Paiements et remboursements", "technique": "Pannes et erreurs"}},
    "gravite": {"type": "score", "criteria": ["Aucun impact", "Mineur", "Majeur", "Critique"]}
  }
}'
```

**Un repli doit tout accepter de ce qu'accepte la tête**, pour que la bascule ne se voie pas. Clef Omni prend le texte et les images comme Clef, avec 64 000 jetons de contexte contre 65 536 : seule une requête entre les deux échouerait sur lui. Clef Flash (9B) n'a que 24 576 jetons : il ferme la cascade, parce qu'une requête qu'il ne peut pas tenir aurait échoué de toute façon faute d'un autre repli, et qu'une requête qu'il tient reçoit une réponse au lieu d'un refus. Clairic Flash, lui, prend exactement ce que prend Clairic.

**Le son et la vidéo** : seul Clef Omni les lit (quatre extraits audio de cinq minutes, deux vidéos d'une minute au plus) ; une requête qui en porte demande `clef-omni-cloudflare` par son nom.

**Ce qu'ils coûtent** : les jetons d'entrée seulement, sur les 10 000 neurons par jour du compte Cloudflare, partagés avec ses modèles de texte. Au prix lu le 2026-11-23, cela fait au plus environ 460 000 jetons par jour pour Clef, 730 000 pour Clef Omni, 2,9 millions pour Clef Flash, 1,1 million pour Clairic et Clairic Flash (460 000 pour Clairic après le 2026-12-01, quand son prix promotionnel s'arrête).

> [!NOTE]
> **Ce qui n'est pas vérifié** : qu'un routeur à replis s'applique à `/v1/systemone` et à `/v1/extraction` comme au chat est ce que dit la documentation de LiteLLM, lue le 2026-11-23, et les routes demandent une version récente de LiteLLM (l'image n'est pas épinglée). Clairic est en préversion, Clairic Flash en préversion de recherche.

### Reclasser : le routeur `Auto-Rerank`

Le routeur du reclassement, pour `POST /v1/rerank` : on envoie une question et des passages, on reçoit les passages rangés avec un score de pertinence. Il est servi dès que la clé de Voyage AI, celle d'AxForge ou celle de Vercel AI Gateway est donnée. Sa cascade : `rerank-3` et `rerank-3-lite` de Voyage, dont la page des tarifs donne les 200 millions de jetons gratuits (lue le 2026-11-30), puis `bge-reranker-v2-m3` d'AxForge, puis les reclasseurs de Cohere et de Voyage de la formule gratuite de Vercel AI Gateway, qui dépensent le crédit commun de Vercel. Ceux-là passent par le fournisseur `cohere/` de LiteLLM sur l'hôte nu de Vercel, qui sert l'API de reclassement de Cohere : un palliatif tant que LiteLLM refuse le reclassement sous le préfixe `vercel_ai_gateway/` (voir [`ROUTING.md`](ROUTING.md#auto-rerank)). Les anciens reclasseurs de Voyage sont payants, sa page disant ne pas leur donner de jetons gratuits : ils sont commentés dans le gabarit.

**Pourquoi un routeur ici et pas pour les embeddings.** Les vecteurs de deux modèles ne se mélangent pas dans une collection. Un reclasseur, lui, n'écrit rien : un appel est servi en entier par un seul modèle, et l'ordre qu'il rend est cohérent quel que soit le membre qui répond. Seuls les scores changent d'échelle d'un modèle à l'autre ; qui les compare d'un appel à l'autre, ou applique un seuil absolu, appelle son modèle par son nom.

**Ce que le code de LiteLLM dit des replis, par type d'appel** (lu le 2026-11-30, dans la dernière version stable) : `arerank`, `aimage_generation`, `atranscription` et `aspeech` passent par la machinerie de repli ; `amoderation` et `_arealtime` sont des plans à `single_attempt`, « no retries and no fallbacks », et ne replient jamais. C'est pourquoi la modération et le temps réel n'ont pas de routeur, quel que soit le nombre de leurs membres. La CI le rappelle : `check_compose_template.py` affiche une `NOTICE` pour tout type de modèle qui a au moins deux entrées gratuites et appelables et ni routeur ni raison écrite dans `LITELLM_KINDS_WITHOUT_ROUTER`.

### Générer des images : le routeur `Auto-Image`

Le routeur de la génération d'images, pour `POST /v1/images/generations` : on envoie un texte, on reçoit une image (en `b64_json` chez Vercel et chez OVHcloud). Il est servi **quelles que soient les clés**, parce que deux de ses fournisseurs n'en demandent pas : OVHcloud AI Endpoints (par le relais, `stable-diffusion-xl-base-v10`, « Pricing Free » sur sa page, une réponse `200` avec une image sans clé le 2026-12-02, 2 requêtes par minute) et AI Horde (par OmniRoute, 111 modèles). La clé de Vercel AI Gateway ajoute 25 modèles de sa formule gratuite (`availableToFreeTier`, page `vercel.com/ai-gateway/models?freeTier=true`, lue le 2026-12-02) : MAI-Image de Microsoft, Seedream de ByteDance, FLUX de Black Forest Labs, Recraft et Grok Imagine. Le code de LiteLLM replie pour un appel `aimage_generation` ; le mainteneur a décidé le 2026-12-02 de les mettre ensemble : un repli donne une autre image du même texte, ce que l'appelant demande.

**Comment Vercel est appelé.** LiteLLM n'a pas de configuration d'image pour `vercel_ai_gateway/`, mais son fournisseur `openai/` appelle `<api_base>/images/generations`, que Vercel documente pour les modèles d'image seuls (`vercel.com/docs/ai-gateway/modalities/image-generation/openai`). Chaque entrée est donc `openai/<id>` sur `https://ai-gateway.vercel.sh/v1`, avec le crédit `vercel-ai-gateway` que les modèles de texte lisent déjà. Aucune image n'a été générée par la passerelle depuis la session qui a écrit ceci.

**Le crédit de Vercel est commun.** Chaque image coûte de 0,007 à 0,09 $ sur le crédit mensuel que partagent les modèles de texte de Vercel : une fois dépensé, les cascades de texte passent à leur fournisseur suivant et `Auto-Image` à ses membres sans clé (OVHcloud, AI Horde). `bfl/flux-pro-1.0-fill`, le 26e modèle d'image de la formule gratuite, est laissé de côté : c'est un modèle d'inpainting, qui demande une image source et un masque. La liste complète est tenue par la veille, qui lit la page chaque jour.

**Comment les membres sont rangés.** Par `ranked_by`, comme les autres routeurs : l'Elo de l'arène text-to-image d'Artificial Analysis d'abord, la note de celle de LMArena ensuite, convertie dans l'échelle de la première et dite estimée, jamais de moyenne ; les membres qu'aucune ne mesure sont en queue. `docs/ROUTING.md` donne la table et la raison de chaque place, `docs/DRIFT.md` la lecture.

**Ce qui n'est pas dedans.** Les modèles d'image de Cloudflare (FLUX, Leonardo) : LiteLLM ne sait pas générer d'images sous `cloudflare/`. Les sept modèles d'AI Horde dont le nom finit par `Inpainting` éditent une image source sous un masque, qu'une demande de génération ne porte pas : ils s'appellent par leur nom.

### Retoucher des images : le routeur `Auto-Image-Edit`

Le routeur de l'édition d'images, pour `POST /v1/images/edits` : on envoie une image et une consigne en texte, sans masque, on reçoit l'image modifiée. Il n'existe qu'avec la clé de Vercel AI Gateway, dont trois modèles de la formule gratuite le tiennent : `bfl/flux-kontext-pro`, `spacexai/grok-imagine-image` et `bfl/flux-kontext-max`. Le premier a répondu `200` avec l'image retouchée à un appel réel le 2026-12-02 ; les deux autres n'ont pas été appelés (le dernier n'est pas dans la liste des modèles à image d'entrée de Vercel, sa fiche dit qu'il édite comme le premier).

**Comment Vercel est appelé.** Le fournisseur `openai/` de LiteLLM poste l'édition en multipart vers `<api_base>/images/edits`, que Vercel documente (`vercel.com/docs/ai-gateway/modalities/image-generation/openai`). Chaque entrée est `openai/<id>` sur `https://ai-gateway.vercel.sh/v1`, avec le crédit `vercel-ai-gateway`, en `model_info.mode: image_edit`. Une entrée n'ayant qu'un mode, chaque modèle a une entrée d'édition à côté de son entrée de génération (`*-edit-vercel`). Le crédit est celui des entrées d'`Auto-Image` et des modèles de texte : le même compteur.

**Le groupe `Image-Edit`.** Il est distinct d'`Images` pour qu'une clé puisse recevoir la retouche sans la génération. LiteLLM contrôle la clé avant chaque repli : une clé qui tient `Auto-Image-Edit` doit donc tenir aussi `Image-Edit`, comme celle d'`Auto-Image` tient `Images`.

**Qui l'appelle.** Open WebUI, par ses réglages d'édition. LibreChat n'a pas de réglage de modèle pour l'édition : ses retouches vont au modèle de génération, `Auto-Image` (voir `docs/LIBRECHAT.md`).

**Comment les membres sont rangés.** Par `ranked_by`, sur l'arène d'édition d'images d'Artificial Analysis, puis celle de LMArena ; `docs/ROUTING.md` donne la table et ce qui n'est pas dedans (les modèles qui demandent un masque, les payants).

### Les modèles de jeu de rôle : le routeur `Auto-Fiction` et le groupe `Fiction`

Aion Labs sert six modèles de texte que son catalogue public, lu le 2026-11-23, décrit comme réglés pour le jeu de rôle et la narration immersifs, avec des « thèmes adultes et sombres » traités avec nuance, et qu'il ne modère pas (`is_moderated` est faux pour les six). Ils sont donc gardés à part : un groupe d'accès à eux, `Fiction`, au lieu de `LLM`, et un routeur à eux, `Auto-Fiction`, qui ne tient qu'eux. Aucun autre routeur n'en tient un, aucun de ces modèles n'est dans une autre cascade, et `check_compose_template.py` refuse un template où l'un des deux se produirait.

| Entrée | Modèle | Famille | Contexte | Routée |
| --- | --- | --- | --- | --- |
| `aion-3-5-aion-labs` | `aion-labs/aion-3.5` | GLM, système de plusieurs modèles | 262 144 | oui |
| `aion-3-5-mini-aion-labs` | `aion-labs/aion-3.5-mini` | GLM | 262 144 | oui |
| `aion-3-0-aion-labs` | `aion-labs/aion-3.0` | GLM | 131 072 | non : remplacée par `aion-3-5-aion-labs` |
| `aion-3-0-mini-aion-labs` | `aion-labs/aion-3.0-mini` | DeepSeek | 131 072 | non : remplacée par `aion-3-5-mini-aion-labs` |
| `aion-2-0-aion-labs` | `aion-labs/aion-2.0` | variante de DeepSeek V3.2 | 131 072 | non : remplacée par `aion-3-5-aion-labs` |
| `aion-rp-llama-3-1-8b-aion-labs` | `aion-labs/aion-rp-llama-3.1-8b` | variante de Llama 3.1 8B | 32 768 | oui |

Les versions plus anciennes de chaque gamme restent commentées dans le gabarit, par la règle des versions anciennes de [`docs/ROUTING.md`](ROUTING.md) : le quota gratuit compte les jetons de tous les modèles ensemble, une version ancienne n'en ajoute donc aucun, aucune page lue ne dit qu'un tokenizer en compte moins qu'un autre, et aucune n'a de fenêtre plus grande, de lecture d'images ou d'appels d'outils que la dernière de sa gamme n'a pas (catalogue relu le 2026-11-26).

La cascade de `Auto-Fiction` est dans cet ordre, le plus récent et le plus grand d'abord : aucun chiffre n'est lu pour ces modèles (le classement d'Artificial Analysis n'en publie aucun d'après le mainteneur, ce que cette session n'a pas pu vérifier faute de clé de lecture du classement), l'ordre est donc écrit à la main, comme placements des contrats de routeur, qui les rangent « sans enregistrement ». Le routeur n'existe que si la clé d'Aion Labs est donnée. Les entrées s'écrivent `openai/aion-labs/<modèle>` avec `api_base: https://api.aionlabs.ai/v1`, LiteLLM n'ayant pas de fournisseur de ce nom ; la clé arrive au conteneur comme `AION_LABS_API_KEY`. Aucun appel n'a été fait depuis la session qui a écrit ce qui précède, faute de clé : la forme est celle du guide de démarrage du fournisseur.

**Qui les atteint : LibreChat et Open WebUI, par défaut, et aucune clé qui ne tient que `LLM`.** Ces modèles ne sont dans aucun autre groupe que `Fiction` ni dans aucun autre routeur que `Auto-Fiction`, de sorte qu'aucune cascade d'un autre routeur ne les appelle. Les défauts de `Artificial_Intelligence_LibreChat_gateway_key_models` et de `Artificial_Intelligence_Open_WebUI_gateway_key_models` nomment les deux, `Auto-Fiction` avec son groupe `Fiction` : LiteLLM vérifie la clé avant chaque repli, et une clé qui ne tiendrait que le routeur se verrait refuser tous les membres après la tête ; `check_compose_template.py` exige les deux noms dans ces défauts. Deux clés les laissent de côté, chacune pour une raison :

- l'agent Claude Code : sa clé ne tient que des modèles tenus à des appels d'outils stricts, que des modèles de jeu de rôle ne font pas ;
- la connexion privée d'Open WebUI (`Artificial_Intelligence_Open_WebUI_private_data_routers`) : elle n'offre que les jumeaux privés des routeurs, et `Auto-Fiction` n'en a pas, ses membres de MegaNova étant `Public-Data-Only`.

Pour une clé de plus, la créer dans `/ui` limitée au groupe `Fiction` et au modèle `Auto-Fiction`.

**Le palier gratuit est celui du compte, pas celui d'un modèle.** La page « Rate limits » de sa documentation (lue le 2026-11-23) donne au palier gratuit 15 requêtes par minute, 20 000 jetons par minute et 20 000 jetons par jour, tous les modèles ensemble, ce qui tient en quelques requêtes avec des modèles qui raisonnent. Les clés d'API s'activent en vérifiant une carte bancaire, jamais débitée, une carte par compte gratuit. Ses conditions (du 2026-10-17) disent que l'usage gratuit « is a courtesy that we may change or withdraw at any time », et qu'un modèle ou une limite se retire avec 14 jours de préavis « where we are able to give it ». Le catalogue donne un prix à chaque modèle, et tout achat de crédit fait passer le compte au palier 1, sans limite quotidienne de jetons, où les appels sont facturés à ces prix : **n'ajouter aucun crédit au compte**, de façon que la limite quotidienne reste la fin de l'allocation.

**Le contrôle de dérive lit ce catalogue**, public et sans secret. Un modèle qu'il ne liste plus est une entrée à supprimer, comme chez les autres fournisseurs, et la pull request qui la supprime est relue par une personne, le groupe `Fiction` n'étant pas `LLM`. Un modèle nouveau n'est jamais prêt : aucun indicateur de gratuité par modèle n'existe, il est proposé dans la pull request des modèles à vérifier, avec une entrée écrite dans le groupe `Fiction`, à placer à la main dans `Auto-Fiction`.

### Les capacités sans routeur : ce qui a été lu, et pourquoi rien n'est routé

Cette section dit, pour cinq capacités qui n'ont pas de routeur, ce qui a été lu (pages officielles, relues le 2026-11-22) et pourquoi aucun routeur n'existe encore, afin qu'une prochaine session reparte de ce constat et non de zéro. Les verdicts ont été relus le 2026-11-22 sous ces règles : ceux qui ont changé le disent. Chaque verdict porte la condition qui le changerait. Même position du mainteneur que plus haut sur l'entraînement, les préversions et les dépôts (un dépôt unique jusqu'à 10 €, supposé valable à vie : ni abonnement, ni recharge, ni crédit qui expire) ; un contenu qui part chez un tiers n'est pas une raison d'écarter un fournisseur ; un fournisseur qui n'a pas pu être lu est marqué non vérifié, jamais jugé.

**Le fait qui décide plusieurs lignes : Cloudflare Workers AI.** La page « OpenAI compatibility » ne liste que les complétions de chat et les embeddings (`/v1/embeddings`) ; elle ne liste ni génération d'images, ni transcription, ni synthèse vocale. Les modèles d'image, de parole et de transcription ne s'atteignent que par l'appel natif `/ai/run/<modèle>`, pour lequel LiteLLM n'a pas de fournisseur : rien n'est donc routable par la passerelle aujourd'hui, même si le quota gratuit (10 000 « neurons » par jour) et la politique sur les données (aucune conservation, aucun entraînement sur le contenu client, page « Data usage ») sont ceux du fournisseur déjà retenu.

#### Génération d'images

<details>
<summary>Tableau : Fournisseur · Offre gratuite · Limites · Verdict (11 lignes)</summary>

| Fournisseur | Offre gratuite | Limites | Verdict |
| --- | --- | --- | --- |
| ![Cloudflare Workers AI][badge-Cloudflare] | Modèles d'image (flux-1-schnell, flux-2, stable-diffusion-xl, etc.) dans les 10 000 « neurons » quotidiens | 720 requêtes par minute pour le texte vers image ; flux-1-schnell : prompt de 2048 caractères au plus, 8 pas au plus ; coût en neurons par tuile et par pas, sans total par image sur la page | À ajouter le jour où un routage existe : seule source gratuite et durable trouvée, mais inatteignable par LiteLLM (appel natif seulement) |
| ![OpenRouter][badge-OpenRouter] | Aucun modèle d'image `:free` ni à prix nul dans le catalogue ; des modèles d'image payants existent (Gemini image à environ 0,039 $ l'image, modèles d'image d'OpenAI) | LiteLLM les appelle par `/images/generations` sous la forme `openrouter/<modèle>` et les traduit en complétions de chat avec modalité image (lu dans sa documentation, non essayé) | Candidat comme réserve payante, pas comme palier gratuit : le crédit de 10 $ que le [registre des fournisseurs](PROVIDERS.md#les-fournisseurs-gratuits-examinés-ceux-retenus-et-ceux-écartés) recommande pour porter les modèles `:free` de 50 à 1 000 requêtes par jour paierait environ 250 images, mais OpenRouter se réserve le droit d'expirer un crédit inutilisé au bout d'un an (le palier de 1 000 par jour, lui, tient au total acheté). Aucun routeur d'images n'est construit |
| ![Google Gemini][badge-Gemini] (API) | Les modèles d'image sont « Not available » en palier gratuit (lu dans un résumé de la page des tarifs, non vérifié mot pour mot) ; payant de 0,039 à 0,134 $ par image | Contenu du palier gratuit utilisé pour améliorer les produits hors de l'EEE, de la Suisse et du Royaume-Uni | Écarté : payant |
| Recraft | Unités prépayées (1 $ = 1 000 unités), « Purchased units don't expire » ; 0,007 $ l'image en V4.1 Flash V2, 0,035 $ en V4.1 : 10 € achètent environ 1 600 images Flash ou 330 images V4.1 | Aucune allocation gratuite d'API trouvée ; taille minimale du paquet non lue (derrière un compte) ; route LiteLLM `recraft/recraftv3` | Candidat comme réserve payante (dépôt unique, crédit qui n'expire pas), pas comme palier gratuit : à ajouter seulement si un client du stack génère des images |
| Together AI, OpenAI, xAI, fal (plateforme d'images), Replicate | Together AI : premier achat de 15 $, au-dessus du plafond ; OpenAI : 5 $ minimum, mais les crédits expirent au bout d'un an ; xAI, fal, Replicate : minimum et expiration non lus | Aucune route d'images de LiteLLM trouvée pour Together AI, xAI, fal ni Replicate | Écartés : plafond, crédit qui expire, ou aucune route |
| Black Forest Labs | Paiement à l'usage ; les conditions donnent une licence pour entraîner sur les entrées et sorties et interdisent l'accès à l'API depuis autre chose que l'application du développeur | Passerelle exclue par les conditions | Écarté |
| Stability AI | 25 crédits offerts, une seule fois (environ 8 images « Core ») | Crédit unique | Écarté |
| Hugging Face, Ideogram | Hugging Face : aucun crédit mensuel pour les comptes gratuits ; Ideogram : l'API n'inclut aucun usage, les crédits hebdomadaires sont ceux de l'application et les images du plan gratuit y sont publiques | Pas d'offre gratuite d'API | Écartés |
| Pollinations | Une route compatible OpenAI `POST /v1/images/generations` existe ; une clé est requise ; le solde « gratuit » est crédité par des quêtes ponctuelles (0,25 à 1 « pollen » chacune), aucune attribution récurrente trouvée | Conditions et politique de données illisibles (pages JavaScript) | Non retenu : aucun palier récurrent trouvé |
| Fireworks, Leonardo, Nscale | Fireworks : aucun modèle d'image sur sa page des tarifs ; Leonardo : page des tarifs introuvable ; Nscale : fournisseur d'images de LiteLLM, mais documentation et prix derrière un code d'accès | Non vérifié | Non vérifiés |
| Photoroom (retouche d'images) | « 1,000 free calls a month on the Image Editing API, with a watermark on the output », sans carte, sans report (mode bac à sable, page des [tarifs](https://www.photoroom.com/api/pricing) et FAQ lues le 2026-12-12) | API propre, ni compatible OpenAI ni fournisseur de la route `/images/edits` de LiteLLM ; les conditions autorisent Photoroom à entraîner ses produits sur le contenu (retrait possible dans l'application) ; rangé dans ce tableau faute d'un tableau de retouche | Écarté : aucune route, sortie filigranée |

</details>

**Ce qui changerait le verdict** : un client du stack qui génère des images, auquel cas OpenRouter (le crédit déjà recommandé) ou Recraft (un dépôt unique qui n'expire pas) sont joignables ; un fournisseur Cloudflare pour les images dans LiteLLM, ou un point d'accès `images/generations` compatible OpenAI sur Workers AI ; un modèle d'image gratuit sur OpenRouter ; ou un service de diffusion local, que le serveur sans GPU ne permet pas de façon réaliste. LiteLLM route aujourd'hui la génération d'images vers OpenAI, Azure OpenAI, Google AI Studio, Vertex AI, AWS Bedrock, Black Forest Labs, Recraft, OpenRouter, Xinference et Nscale (page « Image Generation ») : aucun n'est à la fois gratuit et durable, seuls OpenRouter et Recraft se paient d'un dépôt unique.

#### Analyse de documents et OCR

<details>
<summary>Tableau : Fournisseur · Offre gratuite · Limites · Verdict (15 lignes)</summary>

| Fournisseur | Offre gratuite | Limites | Verdict |
| --- | --- | --- | --- |
| Docling (auto-hébergé) | Licence MIT ; PDF, DOCX, PPTX, XLSX, HTML et images vers Markdown ou JSON ; exécution locale, y compris pour des données sensibles | Aucune mesure de vitesse ni de processeur trouvée : à mesurer sur la machine | À ajouter : un service Docker, pas un routeur. Rien ne quitte la machine |
| ![Google Gemini][badge-Gemini] (API) | Lit les PDF comme entrée multimodale des modèles de chat déjà routés | Contenu du palier gratuit utilisé pour améliorer les produits hors de l'EEE, de la Suisse et du Royaume-Uni | Servi autrement : aucun nouveau routeur n'est nécessaire |
| Mistral OCR | 2 $ les 1 000 pages (3 $ avec annotations), aucun palier gratuit d'OCR trouvé ; le solde est prépayé, un appel à solde nul répond 402, un plafond de dépense se règle, les frais prépayés ne sont pas remboursables (page lue le 2026-11-22) | Fournisseur `mistral/mistral-ocr-latest` de LiteLLM ; minimum et expiration du solde non lus (à lire dans la console) | Utilisable comme réserve payante (10 € achètent environ 5 700 pages), pas comme palier gratuit : à décider avec un besoin d'OCR |
| ![Cloudflare Workers AI][badge-Cloudflare] (`toMarkdown`) | « Free for most format conversions » (page datée du 2026-04-21) | Liste des formats non trouvée ; appel natif seulement | Non routable, comme ci-dessus |
| Azure AI Document Intelligence | Niveau F0 : 500 pages gratuites par mois, récurrent ; compte Azure avec une carte non prépayée et un numéro de téléphone, sans frais | Route LiteLLM `azure_ai/doc-intelligence/prebuilt-layout` | Candidat : récurrent et joignable par LiteLLM. L'ancienne raison d'écart (contenu tiers chez un fournisseur cloud) ne tient plus ; à ajouter avec un besoin d'OCR |
| LlamaParse | 10 000 crédits gratuits par mois, récurrents (1 crédit par page en mode rapide, 10 en mode agentique) | Aucun fournisseur LiteLLM ; la suppression des résultats en cache après 48 heures ne compte pas ici | Non routable : hors de la passerelle, comme Docling, qui serait un service à part |
| Reducto | 150 $ une fois, puis payant | Rétention zéro réservée aux offres Growth et Enterprise | Écarté : crédit unique |
| Cohere Parse | Clé d'essai | « Not permitted to be used for production or commercial purposes » | Écarté |
| Unstructured | 10 000 pages gratuites une seule fois, sans carte | Aucune route LiteLLM trouvée | Écarté : quota unique |
| Google Cloud Document AI | OCR : les 1 000 premières pages gratuites, période non précisée (page lue le 2026-11-22) | Aucune route LiteLLM trouvée | Non routable |
| OCR.space | 25 000 requêtes par mois et 500 par jour et par adresse IP, clé gratuite sur inscription, sans carte (page [OCR API](https://ocr.space/ocrapi) lue le 2026-12-12) | 1 Mo par fichier, 3 pages par PDF ; région du palier gratuit non écrite | Non routable : API propre en multipart (`https://api.ocr.space/parse/image`, en-tête `apikey`), aucune route LiteLLM. Dit ne pas stocker ce qu'il lit en GET ; ses conditions ne sont pas lues |
| Nutrient (extraction de données) | 5 $ d'usage par mois sans carte, non reportés ; sortie filigranée tant qu'aucun portefeuille n'est ajouté (page des [tarifs](https://www.nutrient.io/api/pricing/data-extraction-api/) lue le 2026-12-12) | Aucune autre limite que ce crédit | Non routable : API REST propre, la route `/ocr` de LiteLLM n'en liste pas ; données, région et conditions non lues |
| Veryfi | 100 documents par mois, « $0 forever », sans carte, après un essai de 14 jours ; hors Markdown et JSON de document et webhooks (page des [tarifs](https://www.veryfi.com/pricing/) lue le 2026-12-12) | 1 document de 15 pages au plus compte pour 1 ; dépassement non écrit | Non routable : API propre, la route `/ocr` de LiteLLM n'en liste pas ; aucune clause d'entraînement trouvée, opérateur, région et rétention non lus |
| Google Cloud Vision | Les 1 000 premières unités de chaque fonction (OCR de texte, de document, etc.) par mois, puis 1,50 $ les 1 000 (page des [tarifs](https://cloud.google.com/vision/pricing) lue le 2026-12-12) | Les plafonds de dépense n'existent pas pour ce service et ses quotas sont par minute : un plafond à zéro n'est pas atteignable d'après les pages lues ; la page ne dit pas qu'une facturation est exigée, ce que la règle commune de Google Cloud suppose sans que ce soit vérifié | Non routable : aucune route LiteLLM (la route `/ocr` `vertex_ai` appelle Mistral OCR, un autre produit payant) |
| Twelve Labs (compréhension de vidéos) | Plan Free à 0 $ par mois, renouvelé : 3 Go de stockage, limites « Basic », aucun dépassement possible (page des [tarifs](https://www.twelvelabs.io/pricing) lue le 2026-12-12) | Minutes et requêtes non écrites ; modèles Marengo (vecteurs) et Pegasus (texte à partir de vidéo) ; carte non écrite | Non routable : API propre fondée sur l'indexation de vidéos, aucune route LiteLLM. Placé dans ce tableau, le plus proche (un contenu non textuel lu par un modèle), faute de tableau de la vidéo |

</details>

**Ce qui changerait le verdict** : la mesure de Docling sur la machine (vitesse et mémoire), qui décide s'il devient un service, et le chantier d'ingestion de documents qui en serait le client ; un palier gratuit durable de Mistral OCR avec une politique de données acceptable. Le service local reste préféré parce qu'il ne coûte rien et ne dépend de personne, non parce que le contenu serait trop sensible : le mainteneur refuse un chemin réservé aux données sensibles.

#### Traduction

| Fournisseur | Offre gratuite | Limites | Verdict |
| --- | --- | --- | --- |
| Routeurs de texte existants | Les modèles de chat déjà routés traduisent | Ceux des cascades | Servi autrement : aucun routeur de traduction n'est nécessaire |
| Azure Translator | Niveau F0 : 2 millions de caractères gratuits par mois, récurrent ; compte Azure avec une carte non prépayée et un numéro de téléphone, sans frais | Aucune route LiteLLM | Non routable |
| DeepL API Free | 500 000 caractères par mois d'après un extrait de la page d'aide (page non lue, refusée à la lecture) ; les 50 000 écrits ici avant la relecture étaient probablement faux | Aucune route LiteLLM | Non routable |
| ![Cloudflare Workers AI][badge-Cloudflare] (m2m100-1.2b) | 0,342 $ par million de jetons, dans les neurons quotidiens | Appel natif seulement | Non routable |
| LibreTranslate (auto-hébergé) | Licence AGPL, moteur Argos Translate | Vitesse sur processeur non trouvée | Non vérifié |
| Google Cloud Translation | 500 000 caractères gratuits par mois (page lue le 2026-11-22) | Aucune route LiteLLM trouvée | Non routable |

**Ce qui changerait le verdict** : un besoin de volume ou de qualité que les modèles de chat ne couvrent pas, ou une route LiteLLM vérifiée pour un de ces moteurs.

#### Modération

| Fournisseur | Offre gratuite | Limites | Verdict |
| --- | --- | --- | --- |
| OpenAI `omni-moderation-latest` | « The moderation endpoint is free to use » (guide de modération), texte et images ; route LiteLLM `/moderations` avec `openai/omni-moderation-latest` | Un compte OpenAI est nécessaire ; qu'un compte sans dépôt puisse appeler ce point d'accès n'est pas établi. Si un dépôt est exigé : 5 $ au minimum, crédits expirant au bout d'un an et non remboursables, ce qui ne répond pas à la règle du dépôt unique à vie | À ajouter : gratuit et joignable par LiteLLM. Il faut une variable de clé OpenAI, son entrée dans la table `has` et un lecteur de catalogue pour le contrôle de dérive, puis l'entrée `openai/omni-moderation-latest` avec `mode: moderation` et son groupe d'accès ; qu'aucun service du stack n'en demande aujourd'hui n'est pas une raison de la laisser de côté |
| ![Mistral][badge-Mistral] | Page de la modération introuvable | Tout | Non vérifié |

**Ce qu'il faut pour l'ajouter** : un compte OpenAI dont le point d'accès de modération s'appelle sans dépôt (non établi), et la route vérifiée dans LiteLLM.

#### Voix en temps réel

| Fournisseur | Offre gratuite | Limites | Verdict |
| --- | --- | --- | --- |
| ![Google Gemini][badge-Gemini] (Live API) | Modèles `gemini-3.8-live` et `gemini-3.8-live-extended-thinking` gratuits (pages « Live API » et des tarifs) ; l'ancien `gemini-2.5-flash-native-audio-preview-12-2025` s'arrête le 2027-03-31 | Sessions audio de 15 minutes au plus sans compression, connexion d'environ 10 minutes ; entrée PCM 16 bits à 16 kHz, sortie à 24 kHz ; contenu du palier gratuit utilisé pour améliorer les produits hors de l'EEE, de la Suisse et du Royaume-Uni ; le français figure dans le tableau des langues (lu dans un résumé, non vérifié mot pour mot) | Routé par son nom (`gemini-3-8-live`, `gemini-3-8-live-extended-thinking`, `gemini-3-1-flash-live-preview` et `gemini-3-5-live-translate-preview`, tous « Free of charge » sur la page des tarifs relue le 2026-11-24) : la documentation de LiteLLM liste Google AI Studio (Gemini) pour `/realtime` et donne une configuration `mode: realtime`, avec des identifiants de modèle plus anciens ; les entrées n'ont **pas été essayées**. Qu'aucun client du stack n'ouvre de session temps réel ne justifie pas de laisser le modèle hors de la liste |

**Ce qui reste à faire** : un essai de la route Gemini Live de LiteLLM avec les modèles actuels, par le premier client temps réel du stack. Aucune décision sur la téléphonie n'est prise ici.

### Les modèles d'embeddings, et pourquoi il n'y a ni routeur ni repli pour eux

Les entrées du `model_list` qui sont des modèles d'embeddings (`model_info.mode: embedding`) sont appelées par leur propre nom sur `/v1/embeddings` : `gemini-embedding-2` (rendue avec la clé Gemini), les entrées `*-cloudflare` (clé et identifiant de compte Cloudflare), les entrées `*-nvidia` (clé NVIDIA) et les entrées `*-ovh` (sans clé) et `nemotron-3-embed-1b-free`, `nemotron-3-5-embed-1b-free` et `nemotron-3-5-embed-8b-free` (clé OpenRouter). Aucune n'est dans une cascade, aucune n'a d'alias : un embedding n'a pas de « routeur » comme `Auto-Flash` ou `Auto-Code`.

**Pourquoi.** Les vecteurs de deux modèles ne sont pas comparables entre eux, même à dimensions égales. Un repli d'un modèle vers un autre, ou un alias qui désignerait un modèle différent selon les clés données, ferait changer silencieusement d'espace vectoriel : les nouvelles requêtes seraient comparées à une collection remplie par l'ancien modèle, et rien n'échouerait pour le dire. LiteLLM applique bien les replis à un appel d'embeddings (lu dans son code le 2026-11-22), donc le seul moyen sûr est de n'en déclarer aucun. `check_compose_template.py` le tient : dans chaque rendu, une entrée `mode: embedding` n'est ni membre d'une cascade, ni clé d'une cascade, ni cible ou nom d'un alias.

**Une collection Qdrant est liée à un seul modèle.** Elle est créée avec la taille de vecteur de ce modèle, et ingestion comme requêtes passent par le même nom de modèle et les mêmes `dimensions`. Changer de modèle, y compris de `gemini-embedding-001` à `gemini-embedding-2` (Google dit leurs espaces « incompatible »), c'est créer une nouvelle collection et tout ré-embedder.

<details>
<summary>Tableau : Modèle · Taille du vecteur · À savoir (11 lignes)</summary>

| Modèle | Taille du vecteur | À savoir |
| --- | --- | --- |
| `gemini-embedding-2` | 3072 par défaut ; le paramètre `dimensions` de la requête (LiteLLM l'envoie à Google comme `outputDimensionality`) accepte de 128 à 3072, Google recommande 768, 1536 ou 3072 ; les vecteurs tronqués sont renormalisés par Google | Entrée de 8 192 jetons au plus ; pas de `task_type` pour ce modèle, la consigne se met dans le texte. Le rôle n'impose aucune valeur par défaut : l'appelant choisit, une fois, et la collection est créée à cette taille |
| `bge-m3-cloudflare` | Non lue sur les deux pages de Cloudflare : créer la collection d'après la longueur du premier vecteur reçu | Contexte de 60 000 jetons, multilingue, rétention zéro. Gratuit dans l'allocation quotidienne de 10 000 neurons (environ 9,3 millions de jetons, **déduit** de la note de la page des tarifs), mais **appelé par le point d'accès compatible OpenAI**, car le fournisseur `cloudflare/` de LiteLLM n'a pas de route d'embeddings : l'entrée est `openai/@cf/baai/bge-m3`, et son `api_base` est lu en entier dans `CLOUDFLARE_EMBEDDINGS_API_BASE`, que le rôle construit depuis l'identifiant du compte. Aucun appel réel n'a été essayé |
| `nemotron-3-embed-1b-free` | Non lue sur une page : créer la collection d'après la longueur du premier vecteur reçu | Texte seul, 4 096 jetons par entrée ; gratuit, mais sans garantie de durée ni de disponibilité, et pas pour des documents privés (voir le registre) |
| `nemotron-3-5-embed-1b-free`, `nemotron-3-5-embed-8b-free` | Non lue sur une page : créer la collection d'après la longueur du premier vecteur reçu ; les espaces des trois modèles Nemotron ne sont pas à supposer compatibles | Multilingues, 32 768 jetons par entrée, texte et images de pages (l'entrée n'essaie que le texte) ; gratuits, pas pour des documents privés |
| `embeddinggemma-2-cloudflare` | 768 par défaut, `dimensions` accepté jusqu'à 128 (page du modèle, lue le 2026-11-24) | Multimodal (texte, images, vidéo, audio), 8 192 jetons ; 154 neurons le million de jetons, le moins cher de Cloudflare |
| `bge-small-en-v1-5-cloudflare`, `bge-base-en-v1-5-cloudflare`, `bge-large-en-v1-5-cloudflare` | 384, 768 et 1 024 (pages des modèles, lues le 2026-11-24) | Anglais, 512 jetons par entrée ; 1 841, 6 058 et 18 582 neurons le million de jetons |
| `qwen3-embedding-0-6b-cloudflare`, `plamo-embedding-1b-cloudflare` | Non lue sur les pages : créer la collection d'après la longueur du premier vecteur reçu | 8 192 jetons pour le premier ; 1 075 et 1 689 neurons le million de jetons |
| `bge-m3-ovh`, `bge-multilingual-gemma2-ovh`, `qwen3-embedding-8b-ovh` | 1 024, 3 584 et 4 096, mesurées par un appel sans clé le 2026-11-24 | 2 requêtes par minute par adresse IP et par modèle, comme tout OVHcloud |
| Les entrées `*-nvidia` | Non lue : créer la collection d'après la longueur du premier vecteur reçu | Ces modèles de recherche demandent un paramètre `input_type` (`query` ou `passage`), que l'appelant donne ; `nvclip-nvidia` vectorise texte et images dans un même espace |

</details>

> [!WARNING]
> **À ne pas faire : plonger des documents privés par le palier gratuit de Gemini.** D'après un résumé de la page des tarifs (non relue mot pour mot), le palier gratuit emploie le contenu pour améliorer les produits de Google hors de l'EEE, de la Suisse et du Royaume-Uni (voir [« Gemini : conditions et quotas du palier gratuit »](PROVIDERS.md#gemini--conditions-et-quotas-du-palier-gratuit)), et il n'y a pas lieu d'y envoyer des informations personnelles, sensibles ou confidentielles. Le corpus que ce stack route comprend des documents juridiques de tiers : pour eux, ni cette entrée avec une clé du palier gratuit, ni aucun autre palier gratuit qui s'entraîne sur les entrées. `mistral-embed` est payant, donc hors de ce risque, au prix de 0,10 $ le million de jetons d'après la table de prix de LiteLLM. Pour des documents privés, la voie est `bge-m3-cloudflare` (voir le [registre des embeddings](PROVIDERS.md#le-registre-des-embeddings-et-du-rerank)) : rétention zéro des données, pas d'entraînement, et un modèle multilingue.

#### Le registre des embeddings et du rerank

Le registre des fournisseurs d'embeddings et de rerank, avec la page lue et le verdict de chacun, est dans [`docs/PROVIDERS.md`](PROVIDERS.md#le-registre-des-embeddings-et-du-rerank).

## Les comptes

### Les administrateurs de `/ui`, invités et non dotés d'un mot de passe

`Artificial_Intelligence_LiteLLM_admin_users` est une **liste**, vide par défaut, de `{username, email}`. Chaque entrée devient un
compte LiteLLM au rôle `proxy_admin`, créé par le même appel `POST /user/new` que les comptes internes (`auto_create_key: false` :
un administrateur n'a pas besoin de clé pour se connecter à `/ui`, et LiteLLM en mintait une que personne ne voyait). Le compte
`Artificial_Intelligence_LiteLLM_UI_username`/`_password` reste : c'est par lui qu'un premier déploiement s'ouvre, et rien dans cette
liste ne le retire. Elle prépare le jour où il sera désactivé, ce que LiteLLM recommande puisqu'il signale ce secret partagé comme
critique, sans le faire elle-même.

**Une invitation, pas un mot de passe.** `/user/new` n'en accepte pas ; `/user/update` en pose un, soumis à la politique de LiteLLM (12
caractères au moins, majuscule, minuscule, chiffre, caractère spécial) et à changer à la première connexion : la valeur du coffre de
l'appelant serait périmée dès que la personne se serait connectée une fois. Le rôle demande donc `POST /invitation/new` pour chaque
compte **créé à ce run** et s'arrête, **une seule fois**, sur le lien complet `<Artificial_Intelligence_LiteLLM_UI_URL>/ui/onboarding?invitation_id=<id>`,
valable sept jours, un par administrateur, chacun sur sa ligne pour être cliquable : la personne l'ouvre, choisit son mot de passe, qui
sert tel quel, puis se connecte avec son courriel, et le run reprend à Entrée (Ctrl+C puis A l'abandonne), comme les autres rôles qui
attendent une action à la main. L'adresse est celle de l'appelant, pas celle du rôle : `Artificial_Intelligence_LiteLLM_UI_URL`, dont le
défaut est celle du nœud.

- **Un compte qui existe déjà** (409) n'est ni modifié ni réinvité, et son mot de passe n'est jamais réinitialisé : le rôle ne crée
  un compte qu'une fois. Un lien perdu se refait depuis *Internal Users* de `/ui`, ou par `POST /invitation/new` avec la clé maîtresse.
- **Pour changer le mot de passe d'un administrateur**, il se le change lui-même (menu du compte) ; pour repartir de zéro, on
  supprime l'utilisateur dans `/ui` puis on relance le rôle, qui le recrée et en reinvite.
- **Noms et courriels distincts** de ceux de `Artificial_Intelligence_LiteLLM_internal_users`, dont les entrées passent par le même
  appel : un 409 sur un identifiant déjà pris par l'autre liste ferait ignorer l'entrée sans un mot, donc `tasks/main.yml` refuse la
  collision (courriels comparés sans tenir compte de la casse) avant tout déploiement.
- **L'identité de la clé maîtresse existe avant la première invitation.** LiteLLM enregistre l'auteur d'une invitation comme clé
  étrangère vers sa table des utilisateurs, avec l'identité de l'appelant : `default_user_id` pour la clé maîtresse, une ligne qu'il ne
  crée que lorsque quelqu'un se connecte à `/ui` avec l'identifiant d'environnement. Quand celui-ci est coupé dès le premier
  déploiement, personne ne le fait, et l'invitation est refusée d'un 400 « User id does not exist ». Le rôle crée donc cette
  ligne (`proxy_admin`, sans clé ni courriel, comme le ferait cette connexion) juste avant d'inviter, seulement quand une invitation
  va avoir lieu, et un 409 la laisse telle quelle. C'est un contournement de ce comportement de LiteLLM, pas la cause.
- **Une invitation refusée fait échouer le run avec ce que LiteLLM a répondu** (le statut et son message, qui n'ont rien de secret),
  et non plus avec un « 400 Bad Request » sans corps. Le compte existe alors sans mot de passe et un nouveau run ne l'invite pas :
  le message dit comment l'inviter depuis *Internal Users*.
- **Avec `--check`**, ces tâches sont sautées, comme celles des comptes internes : il n'y a pas de passerelle à interroger.
- **Sans terminal** (CI, Semaphore), la pause n'affiche que « Not waiting for response to prompt », pas son texte : le run continue et le lien n'est montré nulle part. Le compte existe alors sans mot de passe, et un nouveau run ne le réinvite pas : on l'invite depuis *Internal Users* de `/ui` tant que la connexion d'environnement est active, ou par `POST /invitation/new` avec la clé maîtresse.
- **Les administrateurs n'ont pas de clé virtuelle** : l'invitation est tout ce que le rôle leur donne.


### Un compte par personne, pas une paire figée

`Artificial_Intelligence_LiteLLM_internal_users` est une **liste**, vide par défaut, jamais une variable nommée par
personne : figer des noms fait de l'ajout d'une personne une modification de structure du rôle plutôt
qu'une ligne ajoutée à une liste. `tasks/main.yml` boucle
dessus et, pour chaque `{username, email}`, crée un compte LiteLLM au rôle `internal_user` --
self-service (peut créer/voir/supprimer ses propres clés, voir sa propre consommation) et rien
d'autre : jamais les clés d'un autre compte, jamais la configuration de la passerelle. Le compte
`Artificial_Intelligence_LiteLLM_UI_username`/`_password` (admin, plus haut) n'a pas sa place dans cette liste : il a déjà
un accès complet par le mécanisme natif de LiteLLM, une entrée ici ne lui apporterait rien.

Chaque compte reçoit **une seule clé virtuelle, sans restriction de modèles**, d'alias `<hôte> - <username>` : tant que l'isolation par compte n'est pas
construite, elle atteint tous les modèles de la passerelle, ceux du compte de la
passerelle compris -- le comportement posé comme attendu pour l'intérim. `POST /user/new` est
appelé avec `auto_create_key: false`, faute de quoi LiteLLM en mintait une seconde, sans restriction,
que la tâche n'affichait jamais ; la clé vient de `POST /key/generate` et de nulle part ailleurs. Cette
clé portait avant `models: ["access_group:<username>"]`, qui n'est pas une syntaxe de LiteLLM (un
groupe d'accès se nomme nu) : elle ne donnait accès à aucun modèle, mesuré sur `v1.100.0`. `POST
/key/generate` n'est appelé **qu'une fois par compte, pour toujours** : la tâche se déclenche seulement l'exécution où
`POST /user/new` vient tout juste de créer ce compte (409 ensuite, pour toujours), jamais sur la base
du comportement propre de `/key/generate` rejoué. Cette clé n'est montrée qu'**une seule fois**, dans la sortie de ce rôle, le
jour où elle est réellement créée : LiteLLM ne la restitue pas une seconde fois, au même titre qu'un
jeton GitHub ou un mot de passe de registre. C'est cette clé-là, et non un compte LiteLLM partagé, que
la personne colle ensuite dans son propre compte LibreChat -- voir juste en dessous. Avec `--check`, la création des
comptes et celle des clés sont sautées : il n'y a pas de passerelle à interroger, et la seconde lisait un statut que la
première, sautée, ne rend pas (le rôle s'arrêtait alors sur `object of type 'dict' has no attribute 'status'`).

**`librechat.yaml` route désormais chaque compte LibreChat vers sa propre identité côté passerelle.**
`apiKey: "user_provided"` (au lieu d'une clé unique lue dans l'environnement du conteneur) fait que
LibreChat range une clé propre à CHAQUE compte, saisie une fois par l'engrenage à côté du nom de l'endpoint,
et la retient chiffrée pour lui seul. Avant qu'elle soit saisie par compte, une seule clé virtuelle servait tout le conteneur : n'importe
quel compte LibreChat, humain ou non, parlait à la passerelle sous la même identité, ce qui défaisait
l'isolation par compte dès qu'un deuxième humain existait -- même avec son propre compte LiteLLM créé
par la liste ci-dessus, rien ne l'aurait fait passer par lui plutôt que par l'unique clé partagée.
`Artificial_Intelligence_LibreChat_LiteLLM_virtual_key` et son `assert` obligatoire disparaissent avec ce changement :
plus personne n'a besoin de pré-fabriquer une clé virtuelle avant que LibreChat ne tourne, ce qui
règle au passage le problème d'ordre de démarrage que ce même `assert` posait (LiteLLM devait tourner
pour émettre une clé via son propre `/key/generate`, et rien ne se déployait tant que l'`assert`
n'était pas satisfait).

**Une clé de la passerelle par compte LibreChat, faite et rangée par le rôle.** Pour un compte qui porte `gateway_key: true`
dans `Artificial_Intelligence_LibreChat_users`, plus de saisie à la main : le rôle se connecte à LibreChat **avec le mot de
passe de ce compte**, qu'il détient puisqu'il l'a créé, demande à LiteLLM une clé d'alias `<hôte> - LibreChat - <username>` limitée à
`Artificial_Intelligence_LibreChat_gateway_key_models`, puis la range par la route de LibreChat que l'engrenage appelle, `PUT /api/keys`, sous le nom de l'endpoint. La clé
n'est rangée que dans ce compte, qu'aucun autre ne partage, n'est écrite nulle part dans l'inventaire, et LibreChat la chiffre
et la stocke lui-même : le rôle ne touche pas à sa base de données. Un compte sans `gateway_key` saisit sa clé à la main, comme
avant. Elle est faite une fois : le rôle regarde d'abord, par `GET /api/keys`, si LibreChat a déjà une clé pour ce compte, et ne
fait rien dans ce cas, donc un second passage ne change rien. À chaque passage, le rôle cherche aussi à LiteLLM la clé de l'alias
`<hôte> - LibreChat - <username>` et, si sa liste de modèles n'est pas celle de la variable, la met à jour (`POST /key/update`) : une clé faite avant
cette limite, ou avant un changement de la liste, la reçoit sans être supprimée.

Ce que ça ne fait pas : **multiplier les quotas gratuits.** Ils sont comptés par les fournisseurs, sur les clés de fournisseur de la
passerelle, et partagés par toutes les clés virtuelles ; une clé par compte sépare le suivi et la révocation, et permet des
limites par clé si on en pose. Et un cas à la main : LiteLLM rend la clé une seule fois, donc si LibreChat n'a plus la clé du
compte alors que LiteLLM garde l'alias (le run s'est arrêté entre les deux appels, ou la clé a été supprimée de LibreChat), la
création est refusée et le message dit de supprimer cette clé depuis `/ui` puis de redéployer. Si LibreChat refuse la
connexion du compte (mot de passe de l'appel différent du sien, double authentification, trop de connexions), la tâche s'arrête
de même sur un message qui dit quoi vérifier. L'hôte de l'alias est `Artificial_Intelligence_LiteLLM_key_alias_host` : une clé
faite sous un autre alias (`librechat-<username>` avant que la forme `<hôte> - <application>` soit posée) n'est plus
retrouvée, sa liste n'est plus remise à niveau et rien ne le signale, donc elle se renomme une fois dans `/ui` avant le
passage qui change l'alias.

**Redis sert à l'état de cooldown partagé entre les workers de LiteLLM** ; ni la passerelle ni son
`model_list` ne le prévoyaient à l'origine. `--requirepass` est obligatoire, sans défaut, même raisonnement
que la clé d'API de Qdrant : défense en profondeur sur un service interne, sans port publié.

**Le cache de réponses, l'autre raison d'être de Redis, n'existe pas -- et c'est mesuré.** Il n'avait en
fait jamais été actif : la configuration disait `enable_caching: true`, une clé que LiteLLM ne connaît
pas (la sienne est `cache: true`, et sans elle il n'y a pas de cache). Activé correctement, il
**franchit la frontière entre comptes** : sur LiteLLM 1.100.0, une requête identique envoyée avec la
clé virtuelle B a reçu la réponse mise en cache pour la clé A. La clé du cache exact contient la
liste `messages` entière (tout l'historique et le prompt système), le modèle et les paramètres, mais
rien sur l'appelant ; seuls les caches *sémantiques* y ajoutent son identité. Il ne vaut de toute façon
presque rien ici : un client de conversation renvoie un historique qui diffère à chaque tour, donc il
ne tombe presque jamais sur une requête identique. La raison est écrite dans `LiteLLM_config.yaml.j2`.

## OmniRoute -- le repli gratuit et sans clé

![OmniRoute][badge-OmniRoute]

> [!IMPORTANT]
> **Aucune clé de fournisseur n'est jamais connectée à ce service, et c'est le point central.** Il sert de
> dernier recours à plusieurs cascades de repli de la passerelle : quand tous les fournisseurs à clé sont
> épuisés, la requête atterrit ici plutôt que d'échouer. `check_LiteLLM_account_isolation.py`
> reconnaît une entrée dont la clé est une chaîne littérale -- jamais `os.environ/...` -- comme
> délibérément partagée entre tous les comptes, précisément parce qu'il n'y a aucun quota derrière elle à
> protéger.

**L'image est la variante `latest-web`, et c'est nécessaire.** L'image légère n'embarque pas de navigateur : le
fournisseur anonyme `cfp` (Cloudflare Playground) en pilote un et échoue sans, ce qui laissait les combos `auto/*`
sans réponse. La variante `-web` ajoute Chromium et Playwright, et le tag flotte comme `latest`. Les appels d'outils
des fournisseurs sans clé d'OmniRoute sont émulés depuis le prompt ou ignorés, ce qui est la raison pour laquelle
`Auto-Code-Agent` n'a pas `omniroute-free-code`.

**LiteLLM l'appelle par le relais de sortie**, `http://egress_relay:8080/omniroute/v1`, et non plus directement : ses fournisseurs sans clé comptent leurs limites par adresse publique, et avec `Artificial_Intelligence_secondary_egresses` le relais renvoie une requête qu'OmniRoute a refusée en `429` à l'OmniRoute des nœuds de sortie secondaires, chacun au plus une fois et sur une autre adresse. Son tableau de bord garde son port publié. Une limite, lue dans le code d'OmniRoute et non exécutée : un refus de `cfp` **en flux** arrive à OmniRoute comme un morceau d'erreur dans un flux `200`, qu'OmniRoute rend en `502` (flux vide) sans mettre la connexion en refroidissement ; le relais renvoie donc aussi un `502` d'OmniRoute aux nœuds, au prix d'un essai de plus par nœud sur une vraie panne. [`RELAIS_DE_SORTIE.md`](../RELAIS_DE_SORTIE.md#cfp-en-flux--un-502-domniroute-part-aussi-au-nœud) dit le détail.

**Trois routes de vision, en commentaire pour l'instant** : `omniroute-free-vision` (`auto/best-vision`), `omniroute-vision` (`auto/vision`) et `omniroute-multimodal` (`auto/multimodal`), toutes trois déclarées `supports_vision: true`. D'après le code d'OmniRoute et sa documentation des combos automatiques, lus le 2026-11-24, `auto/best-vision` est la catégorie `vision`, un filtre qui ne garde, parmi les fournisseurs connectés, que les modèles capables de lire une image, et les deux autres sont les identifiants `auto/<catégorie>` du catalogue intégré, des modèles capables de lire une image aux poids équilibrés. Aucun routeur de la passerelle ne prend d'images, d'où l'absence de cascade.

> [!WARNING]
> Les trois sont **en commentaire** dans le gabarit : mesuré le 2026-11-29 avec OmniRoute 3.8.54, chacune répond HTTP 400 à une requête qui contient une image, car OmniRoute l'envoie à DuckDuckGo AI Chat, qui la refuse (`ERR_BAD_REQUEST`). C'est signalé chez OmniRoute ([cheaper-inference/OmniRoute#21703](https://github.com/cheaper-inference/OmniRoute/issues/21703)) ; elles reviennent, appelées par leur nom, quand c'est corrigé.

> [!IMPORTANT]
> **Le mot de passe du tableau de bord est obligatoire, sans défaut.** L'image démarre avec `CHANGEME` si
> rien n'est fourni -- documenté en amont comme volontairement faible pour forcer un changement. Traité
> comme le mot de passe `/ui` de LiteLLM : vaulté, jamais laissé à son défaut.

**Ce que la passerelle sert d'OmniRoute au-delà de ses routes de repli** (liste de `/v1/models?prefix=alias` lue le 2026-11-24, et registre des fournisseurs d'OmniRoute). Le mainteneur a décidé le 2026-11-24 d'ajouter tout ce qui s'appelle sans compte, en `Public-Data-Only` : la règle du dépôt est de prendre chaque palier gratuit qui dure, et une voie réservée aux données sensibles est refusée de toute façon, presque tout ce que la passerelle traite portant un nom ou deux. **La veille hebdomadaire des modèles ne peut pas lire OmniRoute** : il tourne sur l'hôte du propriétaire, hors de portée du serveur de la veille, donc aucune pull request automatique ne suit ces entrées, et un modèle que son fournisseur retire y reste jusqu'à ce qu'une personne le supprime. Aucune de ces entrées n'a été appelée pour de bon depuis le dépôt.

| Préfixe | Ce que le `model_list` en fait | Pourquoi |
| --- | --- | --- |
| `auto` | Les routes du catalogue `auto/*` qui ne l'étaient pas, appelées par leur nom et dans aucune cascade : les profils (`omniroute-cheap`, `omniroute-fast`, `omniroute-smart`, `omniroute-lkgp`...), les catégories de code (`omniroute-coding-fast`...), les sélecteurs de famille (`omniroute-family-gpt`...), et `omniroute-chaos` et `omniroute-best-chaos` qui envoient une requête à plusieurs modèles à la fois, un par fournisseur, et dépensent donc le quota de chacun. Les quatre routes `pro-*` (palier payant du catalogue) et `offline` (modèles locaux, aucun ici) sont en commentaire, non routées | Aucun chiffre ne décrit une route qui choisit à chaque requête : aucune place dans un routeur, donc l'appel par le nom. Plusieurs partagent le profil d'une route déjà servie, d'après le catalogue d'OmniRoute (lu le 2026-11-24) |
| `cfp` (AI Playground de Cloudflare, anonyme) | Les modèles que Cloudflare n'a pas retirés, chacun **juste derrière son jumeau à clé** (le même modèle sur le compte Cloudflare) dans les cascades où se trouve ce jumeau, sauf `Auto-Code-Agent`, réservé aux fournisseurs à clé. La fenêtre de contexte vient de la page du modèle chez Cloudflare, supposée servie telle quelle par le Playground (non mesuré) | Un second chemin vers les mêmes modèles, sans le compte ni ses 10 000 « neurons » par jour. Les autres modèles du préfixe ne sont pas ajoutés : le journal des modifications de Cloudflare (lu le 2026-11-24) dit qu'ils ont été retirés le 2026-11-20 et que les requêtes échouent depuis en HTTP 410, et chaque page de modèle porte cette date |
| `ddgw` (Duck.ai) | Les six modèles, appelés par leur nom et dans aucune cascade, sans vision (une image envoyée par OmniRoute le 2026-11-24 a été refusée par DuckDuckGo) ni appels d'outils | Les conditions de Duck.ai (dernière mise à jour le 2026-11-16, lues le 2026-11-24) comptent « automated querying and developing or offering AI services » parmi les violations, et DuckDuckGo peut suspendre l'accès : le mainteneur a choisi de les router pour son usage, à ce risque, et chacun qui déploie ce rôle décide de même pour lui |
| `unc` (UncloseAI) | En commentaire, non routé | Les deux points d'accès de chat que sa page nomme répondent HTTP 401 à toute requête, `/v1/models` compris : « The public beta is closed for now. This endpoint needs an API key, and key registration is closed » (lu le 2026-11-24). À revoir quand l'inscription rouvre |
| `aihorde` (cartes graphiques de volontaires) | Les modèles d'image, en entrées `image_generation` du groupe `Images`, appelées par leur nom, dans aucune cascade | Une clé anonyme documentée suffit. Les entrées sont écrites une à une et non par une boucle Jinja : `check_LiteLLM_model_drift.py` refuse de supprimer quoi que ce soit d'un fichier dont une boucle répète des entrées (il lit le fichier une seconde fois sans le rendre et exige les mêmes entrées dans le même ordre ; essayé le 2026-11-24 sur un fichier d'essai à boucle : « the entries of the model list, read without rendering the file, are not those of the rendering »), ce qui aurait arrêté les pull requests de suppression de toute la veille, et `check_LiteLLM_account_isolation.py` lit le fichier sans le rendre, où une boucle donne un seul nom |
| `veo-free`, `veoaifree-web` (vidéo) | Rien | Voir le registre plus bas : LiteLLM n'appelle pas la route vidéo d'OmniRoute |
| `cxa`, `dva`, `no-think`, `mmcode` | Rien | Ils demandent la connexion d'un compte du propriétaire dans le tableau de bord d'OmniRoute : voir le registre plus bas |

<!-- Les pastilles des fournisseurs : même couleur que PROVIDER_COLOURS dans .github/scripts/generate_catalog.py, que `--check` vérifie. -->
[badge-Aion_Labs]: https://img.shields.io/badge/Aion%20Labs-061929
[badge-Anthropic]: https://img.shields.io/badge/Anthropic-D97757
[badge-AxForge]: https://img.shields.io/badge/AxForge-808080
[badge-BazaarLink]: https://img.shields.io/badge/BazaarLink-000000
[badge-MegaNova]: https://img.shields.io/badge/MegaNova-4D5EF6
[badge-Typhoon]: https://img.shields.io/badge/Typhoon-726BDF
[badge-Moondream]: https://img.shields.io/badge/Moondream-000000
[badge-SEA_LION]: https://img.shields.io/badge/SEA--LION-00004A
[badge-Inpherio]: https://img.shields.io/badge/Inpherio-FFC24B
[badge-Cent_AI]: https://img.shields.io/badge/Cent%20AI-FBBF24
[badge-Cloudflare]: https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220
[badge-DeepSeek]: https://img.shields.io/badge/DeepSeek-4D6BFE
[badge-Gemini]: https://img.shields.io/badge/Google%20Gemini-3186FF
[badge-Groq]: https://img.shields.io/badge/Groq-F43E01
[badge-Kilo]: https://img.shields.io/badge/Kilo%20Gateway-FFDD00
[badge-Mistral]: https://img.shields.io/badge/Mistral-FA500F
[badge-NVIDIA]: https://img.shields.io/badge/NVIDIA-76B900
[badge-OVHcloud]: https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C
[badge-OmniRoute]: https://img.shields.io/badge/OmniRoute-E54D5E
[badge-OpenRouter]: https://img.shields.io/badge/OpenRouter-7624F4
[badge-Requesty]: https://img.shields.io/badge/Requesty-1677FF
[badge-Synap]: https://img.shields.io/badge/Synap-050608
[badge-Vercel_AI_Gateway]: https://img.shields.io/badge/Vercel%20AI%20Gateway-000000
[badge-Voyage_AI]: https://img.shields.io/badge/Voyage%20AI-012E33
[badge-Zai]: https://img.shields.io/badge/Z%20AI-808080
