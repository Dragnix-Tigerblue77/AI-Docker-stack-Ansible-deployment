<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

<h1 align="center">🧠 AI-Docker-stack</h1>

<p align="center">
  <strong>La pile Docker de l'IA du homelab, déployée par un rôle Ansible.</strong><br>
  Passerelle LLM, base vectorielle, interface de discussion et agent Claude Code, rendus par un seul template.
</p>

<p align="center">
  <img alt="Licence" src="https://img.shields.io/badge/licence-AGPL--3.0--only-blue"> <img alt="Rôle Ansible" src="https://img.shields.io/badge/Ansible-r%C3%B4le-EE0000?logo=ansible&logoColor=white"> <img alt="Docker Compose ou Swarm" src="https://img.shields.io/badge/Docker-Compose%20ou%20Swarm-2496ED?logo=docker&logoColor=white">
</p>

<p align="center">
  <a href="docs/SERVICES.md">Services</a> · <a href="docs/VARIABLES.md">Variables</a> · <a href="docs/GATEWAY.md">Passerelle</a> · <a href="docs/ROUTING.md">Routage</a> · <a href="docs/PROVIDERS.md">Fournisseurs</a> · <a href="docs/CATALOG.md">Catalogue</a> · <a href="docs/DRIFT.md">Veille</a> · <a href="docs/LIBRECHAT.md">LibreChat</a> · <a href="docs/OPEN_WEBUI.md">Open WebUI</a> · <a href="docs/CLAUDE_CODE.md">Claude Code</a> · <a href="docs/OPERATIONS.md">Exploitation</a> · <a href="CONTRIBUTING.md">Contribuer</a>
</p>

**Ce dépôt est le rôle Ansible `deploy_Artificial_Intelligence_Docker_stack`, et rien d'autre autour de lui : il rend le
`docker-compose` du stack et délègue son déploiement au rôle que l'appelant désigne.** `tasks/`,
`defaults/`, `templates/` et le reste vivent à sa racine plutôt que sous un `roles/<nom>/` à lui : c'est
ce qui permet à un appelant de l'installer directement, par Galaxy ou par un submodule, et d'avoir le
checkout résolu comme le rôle lui-même -- sans une couche de dossier en plus qui n'existe que pour ce
dépôt et que personne d'autre n'a de raison de reproduire.

Ce que la pile offre gratuitement, additionné fournisseur par fournisseur, est dans la [capacité gratuite du catalogue](docs/CATALOG.md#capacité-gratuite).

## Sommaire

- [Ce que déploie le stack](#-ce-que-déploie-le-stack)
- [Comment l'appeler](#-comment-lappeler)
- [La documentation](#-la-documentation)
- [La veille quotidienne des modèles](#-la-veille-quotidienne-des-modèles)
- [Limites connues](#-limites-connues)
- [Ce que contient ce dépôt](#-ce-que-contient-ce-dépôt)
- [Licence](#licence), [Auteur](#auteur)

## 🧩 Ce que déploie le stack

| Service | À quoi il sert | Pour en savoir plus |
| --- | --- | --- |
| `litellm` | La passerelle LLM : tout appel de modèle du parc passe par elle | [Passerelle](docs/GATEWAY.md), [Routage](docs/ROUTING.md) |
| `postgres`, `redis` | La base de la passerelle, et l'état de refroidissement que ses processus partagent | [Passerelle](docs/GATEWAY.md) |
| `omniroute` | Le repli gratuit et sans clé de la passerelle | [Passerelle](docs/GATEWAY.md) |
| `ovhcloud_relay` | Le relais qui retire l'en-tête `Authorization` avant OVHcloud AI Endpoints | [`RELAIS_OVHCLOUD.md`](RELAIS_OVHCLOUD.md) |
| `qdrant` | Le moteur vectoriel | [Services](docs/SERVICES.md#qdrant----déployé-pas-encore-rempli) |
| `librechat`, `librechat_mongodb` | L'interface de discussion et sa base | [LibreChat](docs/LIBRECHAT.md) |
| `claude_code` | L'agent Claude Code, facultatif | [Claude Code](docs/CLAUDE_CODE.md) |
| `open_webui`, `searxng`, `searxng_valkey`, `docling` | Une seconde interface de discussion qui lit des documents et cherche sur le web, sa recherche et son extraction ; éteints par défaut | [Open WebUI](docs/OPEN_WEBUI.md) |

Les dépendances, les réseaux et les ports publiés sont dans [docs/SERVICES.md](docs/SERVICES.md).

Le rôle ne présuppose **ni machine, ni domaine, ni compte, ni orchestrateur** : tout ce qui identifie un déploiement
(inventaire, FQDN, labels du reverse proxy, réseau publié, nom du rôle de déploiement) est une variable de l'appelant.
Il n'y a donc dans ce dépôt aucune adresse IP, aucun nom d'hôte et aucun domaine.

## 🚀 Comment l'appeler

```yaml
- role: deploy_Artificial_Intelligence_Docker_stack
  vars:
    Artificial_Intelligence_Docker_stack_deployment_role_name: "your_stack_deployment_role"
    Artificial_Intelligence_server_time_zone: "{{ server_time_zone | default('Etc/UTC') }}"
```

Ce court exemple ne montre que le paramètre qui nomme le rôle déployant réellement le stack, et il ne suffit pas à lui seul : les mots de passe et
les clés que le rôle exige sans défaut s'y ajoutent. `playbook.Artificial_Intelligence.example.yaml`, à la racine du dépôt, en donne la version complète et commentée,
chaque variable est décrite dans [docs/VARIABLES.md](docs/VARIABLES.md), et le rôle nommé doit remplir
[le contrat du rôle de déploiement](docs/VARIABLES.md#le-contrat-du-rôle-de-déploiement).

> [!IMPORTANT]
> Le rôle nommé par `Artificial_Intelligence_Docker_stack_deployment_role_name` doit être résoluble depuis le `roles_path` de l'appelant. Ce dépôt n'en fournit aucun.

<details>
<summary>Prérequis</summary>

- La collection `community.docker` (`requirements.yml`, à la racine du dépôt) : le compte
  admin de LibreChat s'y crée par `docker_host_info` et `docker_container_exec`, pas par
  `ansible.builtin.assert`/`include_role` comme le reste du rôle.
- **Sur le nœud géré** (pas sur celui qui lance Ansible, s'ils diffèrent) : le SDK Python `docker`
  (`pip install docker`). Les deux modules ci-dessus parlent à l'API du moteur Docker à travers lui,
  jamais à travers le CLI `docker` -- son absence échoue à l'intérieur du module, avec son propre
  message, plutôt que d'être vérifiée ici où il n'y a rien à vérifier avant que le module ne tourne.

- Aucune dépendance n'est déclarée dans `meta/` : le rôle de déploiement est un paramètre, justement pour qu'elle ne le soit pas.

</details>

## 📚 La documentation

| Document | Ce qu'il dit |
| --- | --- |
| [Services](docs/SERVICES.md) | Les services rendus, leurs dépendances, leurs réseaux, leurs ports |
| [Variables](docs/VARIABLES.md) | Chaque variable du rôle, et le contrat du rôle de déploiement |
| [Passerelle](docs/GATEWAY.md) | LiteLLM : configuration, groupes d'accès, clés, routeurs, comptes, OmniRoute |
| [Routage](docs/ROUTING.md) | L'ordre des cascades et le niveau de réflexion de chaque modèle |
| [Fournisseurs](docs/PROVIDERS.md) | Le registre des fournisseurs examinés, retenus ou écartés |
| [Catalogue](docs/CATALOG.md) | Tout ce que sert la passerelle, généré à partir du template |
| [Veille](docs/DRIFT.md) | Le workflow quotidien qui propose d'ajouter, de retirer ou de corriger des modèles |
| [LibreChat](docs/LIBRECHAT.md) | L'interface de discussion, ses comptes et ses secrets |
| [Claude Code](docs/CLAUDE_CODE.md) | L'agent, sa clé virtuelle et son modèle |
| [Exploitation](docs/OPERATIONS.md) | Migrations de PostgreSQL et points qui attendent la bascule Swarm |
| [Contribuer](CONTRIBUTING.md) | Installer un clone, lancer les contrôles, vérifier une modification du template |

## 🔁 La veille quotidienne des modèles

Chaque jour, un workflow lit le catalogue de chaque fournisseur : il ouvre une pull request pour ce qui se supprime, deux pour ce qui s'ajoute,
une pour les fiches qui diffèrent, et une issue quand un catalogue reste illisible. Ce qu'il lit, ce qu'il propose et ce qu'il laisse à une personne
sont dans [docs/DRIFT.md](docs/DRIFT.md).

## 🚧 Limites connues

- **Le dépôt fournit le stack, pas la mécanique qui le déploie.** Le rôle de déploiement est celui de l'appelant ; la CI exécute le rôle (jobs « role run ») avec un déployeur de substitution qui ne démarre pas la pile, mais fait seulement accepter le fichier rendu par `docker compose config`, et une passerelle factice qui répond aux appels d'administration.
- **Un seul nœud, pour la création des comptes LibreChat.** La tâche cherche le conteneur sur le nœud qui l'exécute et saute proprement sous un Swarm à plusieurs nœuds.
- **Aucun `.env`, ni `.env.example`.** Chaque secret est une variable du rôle, interpolée par Ansible dans le fichier rendu.
- **Un seul réseau interne**, plus le réseau publié que l'appelant crée et donne, facultatif.
- **Trois ports publiés, sans TLS** : le `4000` de LiteLLM, le `20128` d'OmniRoute et le `3080` de LibreChat. Aucun autre service n'en publie.
- **Aucune limite mémoire par défaut.** Seul l'appelant en pose une, par la variable `*_memory_limit` du service.
- **Qdrant est déployé vide** : le rôle ne crée aucune collection.

## 🧱 Ce que contient ce dépôt

<details>
<summary>Les fichiers du rôle et ce qui les vérifie</summary>

Un rôle, le playbook d'exemple qui montre comment l'appeler, et de quoi vérifier les deux.

```
playbook.Artificial_Intelligence.example.yaml                     l'appel du rôle, commenté
defaults/, tasks/, templates/, files/,        le rôle lui-même : le docker-compose du stack,
handlers/, vars/, meta/                       ses variables, sa configuration LiteLLM/LibreChat
.ansible-lint                                 ce que « conforme » veut dire ici
.github/scripts/check_compose_template.py     rend le template et le tient à ses conventions
docs/                                         la documentation, un sujet par fichier
```

Pour vérifier une modification du template et pour savoir pourquoi tout vit sous `deploy:`, voir [CONTRIBUTING.md](CONTRIBUTING.md#vérifier-une-modification-du-template).

</details>

## Licence

Double licence, et les deux arms ne sont pas symétriques :

- **AGPL-3.0-only** pour tout le monde, sans frais et sans formalité. Le texte est dans [`LICENSE`](LICENSE) ;
- ou une **licence commerciale négociée séparément**, pour qui ne peut pas tenir les obligations de l'AGPL.

Le choix est celui du destinataire. Prendre ce travail sous l'AGPL ne demande ni permission, ni
enregistrement, ni notification à quiconque.

<details>
<summary>Les trois fichiers qui portent le reste</summary>

| Fichier | Ce qu'il dit |
|---|---|
| [`LICENSE-COMMERCIAL.md`](LICENSE-COMMERCIAL.md) | Ce que couvre l'arm commercial, dans quels cas il est nécessaire — presque jamais — et comment le demander. **Ce n'est pas une licence** : c'est la description d'une offre de négocier. |
| [`NOTICE`](NOTICE) | Le titulaire, l'absence d'historique de licence, et le matériel tiers — au premier chef les images que le stack nommera, qui gardent chacune leur licence et ne deviennent pas des œuvres dérivées de ce dépôt. |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | La clause qui permet à une contribution d'être offerte sous les **deux** arms. Elle est arrivée avant la première contribution extérieure, ce qui est la seule façon qu'elle avait de les couvrir toutes. |

Chaque fichier source de ce dépôt porte un en-tête SPDX. Les templates n'en portent pas : ils sont rendus
sur les nœuds gérés, et l'en-tête finirait recopié dans le `docker-compose` déployé.

</details>

## Auteur

[tigerblue77](https://github.com/tigerblue77)
