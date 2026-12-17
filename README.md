<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

<h1 align="center">🧠 AI-Docker-stack</h1>

<p align="center">
  <strong>An LLM gateway, a chat interface and a vector database, deployed by one Ansible role.</strong><br>
  Free providers first, one compose file, nothing to write before a first run but an API key.
</p>

<p align="center">
  <img alt="Licence" src="https://img.shields.io/badge/licence-AGPL--3.0--only-blue"> <img alt="Ansible role" src="https://img.shields.io/badge/Ansible-role-EE0000?logo=ansible&logoColor=white"> <img alt="Docker Compose or Swarm" src="https://img.shields.io/badge/Docker-Compose%20or%20Swarm-2496ED?logo=docker&logoColor=white">
</p>

<p align="center">
  <a href="docs/SERVICES.md">Services</a> · <a href="docs/VARIABLES.md">Variables</a> · <a href="docs/GATEWAY.md">Gateway</a> · <a href="docs/ROUTING.md">Routing</a> · <a href="docs/PROVIDERS.md">Providers</a> · <a href="docs/CATALOG.md">Catalogue</a> · <a href="docs/DRIFT.md">Model watch</a> · <a href="docs/LIBRECHAT.md">LibreChat</a> · <a href="docs/OPEN_WEBUI.md">Open WebUI</a> · <a href="docs/CLAUDE_CODE.md">Claude Code</a> · <a href="docs/OPERATIONS.md">Operations</a> · <a href="CONTRIBUTING.md">Contributing</a>
</p>

> [!NOTE]
> This page is in English. The documents it links to, under [`docs/`](docs/), and [`CONTRIBUTING.md`](CONTRIBUTING.md) are written in French.

## Contents

- [Quickstart](#-quickstart)
- [What the stack deploys](#-what-the-stack-deploys)
- [Going further](#-going-further)
- [Documentation](#-documentation)
- [The daily model watch](#-the-daily-model-watch)
- [Known limits](#-known-limits)
- [What this repository contains](#-what-this-repository-contains)
- [Licence](#licence), [Author](#author)

## 🚀 Quickstart

You need a Linux machine with Docker Engine and Docker Compose v2, Python 3, and an API key from at least one model provider: [`quickstart.vars.example.yml`](quickstart.vars.example.yml) says where to get a free one.

```bash
git clone https://github.com/Dragnix-Tigerblue77/AI-Docker-stack-Ansible-deployment && cd AI-Docker-stack-Ansible-deployment
python3 -m venv .venv && . .venv/bin/activate && pip install ansible-core docker && ansible-galaxy collection install -r requirements.yml
cp quickstart.vars.example.yml quickstart.vars.yml   # then put your key between the quotes of one provider in it
ansible-playbook quickstart.yml                      # as root; as another user add --ask-become-pass
```

The first run pulls every image, which takes a few minutes and several gigabytes. When it ends, on the same machine:

| What | Where | Login |
| --- | --- | --- |
| LibreChat, the chat | `http://localhost:3080` | `admin@example.com`, password in `~/.ansible/Artificial_Intelligence_secrets/localhost/LibreChat_admin_password` |
| LiteLLM, the gateway and its dashboard | `http://localhost:4000/ui` | `admin`, password in `~/.ansible/Artificial_Intelligence_secrets/localhost/LiteLLM_UI_password` |

No domain, no reverse proxy and no vault: the playbook runs against `localhost`, and the passwords and keys the stack needs for itself are generated on the first run. Running it again changes nothing that did not change.

> [!WARNING]
> **Keep `~/.ansible/Artificial_Intelligence_secrets`, and back it up.** The salt key and the master key of the gateway, and the encryption key of LibreChat, are in it, and none of them can change once something is stored under it. Delete it and the data it protects is lost; a new run would generate other keys over a database that still holds the old ones.

`quickstart.yml` leaves the Claude Code agent off, since it needs more images and a provider that serves its model. It stops with `docker compose -p artificial_intelligence -f /opt/Artificial_Intelligence/Artificial_Intelligence.docker-compose.yml down`, which keeps the data in its volumes.

## 🧩 What the stack deploys

| Service | What it is for | Learn more |
| --- | --- | --- |
| `litellm` | The LLM gateway: every model call goes through it | [Gateway](docs/GATEWAY.md), [Routing](docs/ROUTING.md) |
| `postgres`, `redis` | The gateway's database, and the cooldown state its processes share | [Gateway](docs/GATEWAY.md) |
| `omniroute` | The gateway's free, keyless fallback | [Gateway](docs/GATEWAY.md) |
| `egress_relay` | The relay the keyless sources counted per public address go through (OVHcloud AI Endpoints, whose `Authorization` header it removes, Kilo Gateway and OmniRoute); with `Artificial_Intelligence_secondary_egresses` given, it sends a request one of them refused for quota again through the secondary egress nodes, each at most once and skipping one it cannot reach, each a machine with its own public address that the same role deploys with `Artificial_Intelligence_secondary_egress_node: true` (in French) | [`RELAIS_DE_SORTIE.md`](RELAIS_DE_SORTIE.md) |
| `qdrant` | The vector engine | [Services](docs/SERVICES.md#qdrant----déployé-pas-encore-rempli) |
| `librechat`, `librechat_mongodb` | The chat interface and its database; on by default, off with `Artificial_Intelligence_LibreChat_enabled: false` | [LibreChat](docs/LIBRECHAT.md) |
| `claude_code` | The Claude Code agent, optional | [Claude Code](docs/CLAUDE_CODE.md) |
| `open_webui`, `searxng`, `searxng_valkey`, `docling` | A second chat interface that reads documents and searches the web, with its web search and its document extraction; off by default | [Open WebUI](docs/OPEN_WEBUI.md) |

What the stack offers for free, added up provider by provider, is in the [free capacity of the catalogue](docs/CATALOG.md#capacité-gratuite). Dependencies, networks and published ports are in [docs/SERVICES.md](docs/SERVICES.md).

## 🔭 Going further

The quickstart is the same role as the one below, called with defaults. What follows is what a real estate changes.

**Call the role from your own playbook.** [`playbook.Artificial_Intelligence.example.yaml`](playbook.Artificial_Intelligence.example.yaml) is the full, commented call, with your own inventory, FQDNs, reverse proxy network and vaulted secrets. Every variable is described in [docs/VARIABLES.md](docs/VARIABLES.md) (in French) and, with the reason for its default, in [`defaults/main.yml`](defaults/main.yml).

```yaml
- role: deploy_Artificial_Intelligence_Docker_stack
  vars:
    Artificial_Intelligence_LiteLLM_Gemini_API_key: "{{ vault_Gemini_API_key }}"
    Artificial_Intelligence_LibreChat_users:
      - { email: "...", name: "...", username: "...", password: "{{ vault_password }}", admin: true }
```

**Secrets.** Every secret the stack needs for itself is generated when you do not give it: the passwords of PostgreSQL, Redis, Qdrant and the two interfaces, the master key and the salt key of the gateway, and the secrets of LibreChat. They are written once to `Artificial_Intelligence_generated_secrets_directory`, on the machine that runs Ansible, and read back by every later run. A value you give, from a vault or anywhere else, is used as it is and never generated over. Provider keys are never generated: only you can obtain them.

**Your own deployer, for Swarm or anything else.** Left alone, the role deploys with Docker Compose. Name your own role in `Artificial_Intelligence_Docker_stack_deployment_role_name` and the role renders the stack's files and hands the deployment over to it, as it did before the built-in one existed. That is how a Swarm is deployed: the built-in deployer is Compose only. What such a role has to do is in [docs/VARIABLES.md](docs/VARIABLES.md#utiliser-son-propre-déployeur).

<details>
<summary>Prerequisites</summary>

- The `community.docker` collection, at the version [`requirements.yml`](requirements.yml) names.
- **On the managed node** (not on the machine that runs Ansible, if they differ): Docker Compose v2 for the built-in deployer, and the `requests` Python package for the interpreter Ansible runs its modules with there (`python3-requests` on Debian and Ubuntu, or `pip install requests`): the modules that create the LibreChat account and Open WebUI's database reach the Docker Engine through it, never through the `docker` command, and do not need the `docker` SDK. When either is deployed, the role checks it before it changes anything on that machine, and stops with a message naming the package and the machine. It does not install it, because provisioning the machine is the caller's or its deployer's business: this role renders and deploys a stack.
- Nothing is declared in `meta/`: the deployment role is a parameter, so that it need not be.

</details>

## 📚 Documentation

The documents are in French.

| Document | What it says |
| --- | --- |
| [Services](docs/SERVICES.md) | The services rendered, their dependencies, their networks and ports |
| [Variables](docs/VARIABLES.md) | Every variable of the role, and what a deployment role of your own has to do |
| [Gateway](docs/GATEWAY.md) | LiteLLM: configuration, access groups, keys, routers, accounts, OmniRoute |
| [Routing](docs/ROUTING.md) | The order of the cascades and the reasoning level of each model |
| [Providers](docs/PROVIDERS.md) | The register of the providers examined, kept or set aside |
| [Catalogue](docs/CATALOG.md) | Everything the gateway serves, generated from the template |
| [Model ladder](https://dragnix-tigerblue77.github.io/AI-Docker-stack-Ansible-deployment/ladder.html) | Every model the gateway serves, free and paid, beside the paid models of Google, OpenAI and Anthropic it does not serve, on one intelligence scale, with the free tokens a day of each free entry, its creator and its rank in a router's cascade, a search and filters kept in the address: an interactive page drawn from `docs/ladder.json`, generated with the catalogue |
| [Model watch](docs/DRIFT.md) | The daily workflow that proposes to add, remove or correct models |
| [LibreChat](docs/LIBRECHAT.md) | The chat interface, its accounts and its secrets |
| [Claude Code](docs/CLAUDE_CODE.md) | The agent, its virtual key and its model |
| [Operations](docs/OPERATIONS.md) | PostgreSQL migrations and what waits for the Swarm switch |
| [Contributing](CONTRIBUTING.md) | Setting up a clone, running the checks, verifying a template change |

## 🔁 The daily model watch

Every day a workflow reads each provider's catalogue: it opens one pull request for what is to be removed, two for what is to be added, one for the sheets that differ, and an issue when a catalogue stays unreadable. What it reads, what it proposes and what it leaves to a person are in [docs/DRIFT.md](docs/DRIFT.md).

## 🚧 Known limits

- **The built-in deployer is Docker Compose, on one machine.** A Swarm, or a deployment that is split across machines, brings its own deployer. CI runs the role with the built-in deployer and with a stand-in that only has `docker compose config` accept the rendered file, plus a stand-in gateway that answers the administration calls.
- **One node, for creating the LibreChat accounts.** The task looks for the container on the node that runs it and skips cleanly under a Swarm of several nodes.
- **No `.env` file, and no `.env.example`.** Every secret is a variable of the role, interpolated by Ansible into the rendered file.
- **One internal network**, plus the published network that the caller creates and names, which is optional.
- **Three published ports, without TLS**: LiteLLM's `4000`, OmniRoute's `20128` and LibreChat's `3080`. No other service publishes one.
- **No memory limit by default.** Only the caller sets one, with the `*_memory_limit` variable of the service.
- **Qdrant is deployed empty**: the role creates no collection.

## 🧱 What this repository contains

<details>
<summary>The files of the role and what checks them</summary>

The repository root is the role itself, which is what lets you install it from Galaxy, a git submodule or a symlink without a wrapper directory ([CONTRIBUTING.md](CONTRIBUTING.md#le-dépôt-est-le-rôle) explains it, in French).

```
quickstart.yml, quickstart.vars.example.yml                       the quickstart: this machine, one provider key
playbook.Artificial_Intelligence.example.yaml                     the call of the role for a real estate, commented
defaults/, tasks/, templates/, files/,        the role itself: the stack's compose file,
handlers/, vars/, meta/                       its variables, its LiteLLM and LibreChat configuration
.ansible-lint                                 what "compliant" means here
.github/scripts/check_compose_template.py     renders the template and holds it to its conventions
docs/                                         the documentation, one subject per file
```

To verify a template change, and for why everything lives under `deploy:`, see [CONTRIBUTING.md](CONTRIBUTING.md#vérifier-une-modification-du-template).

</details>

## Licence

Dual licence, and the two arms are not symmetrical:

- **AGPL-3.0-only** for everyone, at no cost and with no formality. The text is in [`LICENSE`](LICENSE);
- or a **separately negotiated commercial licence**, for those who cannot meet the obligations of the AGPL.

The choice is the recipient's. Taking this work under the AGPL needs no permission, no registration and no notice to anyone.

<details>
<summary>The three files that carry the rest</summary>

| File | What it says |
|---|---|
| [`LICENSE-COMMERCIAL.md`](LICENSE-COMMERCIAL.md) | What the commercial arm covers, when it is needed (almost never) and how to ask for it. **It is not a licence**: it describes an offer to negotiate. |
| [`NOTICE`](NOTICE) | The holder, the absence of any licence history, and the third-party material, first of all the images the stack names, which each keep their own licence and do not become derivative works of this repository. |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | The clause that lets a contribution be offered under **both** arms (in French). It arrived before the first outside contribution, which is the only way it had of covering them all. |

Every source file of this repository carries an SPDX header. Templates do not: they are rendered onto the managed nodes, and the header would end up copied into the deployed `docker-compose` file.

</details>

## Author

[tigerblue77](https://github.com/tigerblue77)
