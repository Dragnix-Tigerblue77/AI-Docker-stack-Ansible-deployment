#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
# SPDX-License-Identifier: AGPL-3.0-only
r"""Render the Artificial Intelligence compose template, parse it, and hold it to the conventions #31 sets.

Why this exists
---------------
CONTRIBUTING.md already says that reading a diff is not verification: a template change is verified when
the template has been RENDERED and the result PARSED. That sentence asked the reader for a
twenty-five line throwaway script every single time, which is the sort of step that gets skipped on
the change that needed it. This is that script, written once.

It renders the template in BOTH of its states -- published network set and unset -- because the
"off" state is the one nobody looks at, and a Jinja conditional that only works when the feature is
on is a defect that ships. It then holds the parsed result to the conventions the compose template's
own commented model documents. A comment is a reminder; a check is what makes a convention survive
the tenth service.

The Claude Code agent's GitHub token is optional (#245), and "false" is its default: the agent is
rendered without it, where neither "GH_TOKEN" nor "GITHUB_TOKEN" may appear in its environment, and with
it, where both must carry it and nothing else may change. A "{% if %}" that only holds when the token is
given is one more branch no default render evaluates, and a token the template stops writing would
leave the "$" render below with nothing to judge on those two lines -- so that render is held to
producing them too. The default itself is held to being exactly "false": deleted, it would show in no
render here, whose Undefined is lenient, where Ansible raises on it.

The agent's key allows its model alias and nothing else (#287), and Claude Code sends background and
subagent requests under the names its other model variables hold, so every one of them has to carry that
alias: one left at another value, or dropped, is a request the gateway refuses, with nothing failing here.
"check_agent_models" holds each agent render to it, the render with a "$" in the alias included.

Open WebUI, SearXNG with its Valkey, and Docling are off by default, so the states above never render them. They are
rendered on together, once with their secrets alone, as the quickstart gets them, and once with every option, the
published network included; Open WebUI is held to one way in, that network when the caller sets one and a port of the
host otherwise. The states above, which leave them off, are held to holding nothing of theirs, since off is what every
deployment that never asked for them gets. Rendered on, the networks are held to
their members: SearXNG shares one with its clients and another with its Valkey alone, Docling one with Open WebUI
alone, and none of the three is on the internal network, which they have no reason to reach. Every client is held to
sharing a network with the service it calls by name, and Open WebUI's environment to the gateway's address and its own
key for its embeddings too, which Open WebUI would otherwise take from OpenAI's address, and to keeping the settings
saved from its admin panel across a restart. Its default embedding model, and its reranker when it has one, are held
to entries of the model list of that mode in "Private-Data": Open WebUI sends them the documents people upload. The two SearXNG files are mounted configs like the others, and the "$" render
gives the labels of each reverse proxy a value with a "$" in it, which "dollar_variables" cannot, a mapping having no
grammar to derive.

Every check below is vacuous today, because "services:" is an empty mapping. That is deliberate:
they are wired now so they bite on the first service block rather than being written after the
convention has already been broken.

It renders the template ONE MORE time with a "$" in the caller values (#155), because Compose and
"docker stack deploy" read the rendered file through their own "$VAR" / "${VAR}" interpolation after
Ansible: a "$" the template writes single reaches the container as whatever that names in THEIR
environment -- usually nothing, with a warning nobody reads. All nineteen secrets this role
interpolated were cut short that way, and no render here could see it: every other state renders
them empty, so there was no "$" for anything to trip on.

Which values get a "$" is derived rather than listed wherever it can be -- see "dollar_variables":
every variable the template reads that "defaults/main.yml" does not define (a mandatory one, a
secret or a host path) or defines as empty (an optional one, as the retired GitHub Models key is), so
a new service's secret is covered the day it is added, without anyone remembering this file. That is
NOT every caller value. A free-form value with a real default -- a login, a path, a model alias -- is
covered only once "FREE_FORM_WITH_A_DEFAULT" names it, and so is an optional one defaulting to
"false": nothing in a default says whether its grammar admits a "$", so that list is kept by hand,
and it is the one place where a value added without a thought for this file renders with no "$" and
passes unexamined.

The same values also carry a double quote, a single one, three backslashes of the kinds YAML
rewrites without a word -- "\t", "\x41", "\\" -- and an emoji (#188), and the check follows each
one into the parsed result: wherever a value is written as it is, it has to arrive whole, as Compose
will read it. A single "$" is one way of failing that; a quote that ends the YAML string early, or a
backslash read as an escape, are others, and none of them showed in a render whose values held
neither. A value is recognised by its marker -- the variable's own name, an "@" and "Ab" -- and a
place that percent-encodes the value on purpose, as a connection URL does, turns the "@" into "%40"
and is not followed: what an encoder does is that encoder's to justify.

It renders the LiteLLM routing configuration (`LiteLLM_config.yaml.j2`) for sets of the provider keys built
from its conditions, not for every set of them: that was 2^n - 1 renderings, which doubled with each provider
until the checks outran their time. The template's conditions each read some of the keys, and the sets are such
that every case of the keys any one condition reads is rendered, every case of any three keys, plus each key
alone, every key and every key but one; the empty set is none of them. The most keys one condition reads, and the number of sets, are printed
on every run, and a condition that reads more than KEY_SET_STRENGTH_LIMIT of them is refused, since the sets
would no longer hold all its cases: it is split. The sets are worked out by "key_set_plan" of
"check_LiteLLM_model_drift.py", the one place that knows how, so that both checks render the file for the same
ones. The role asks for at least one key, and a provider without a key has to leave the file whole: its models, its slots in the cascades, and the routers it alone backs. A model listed without a key
can only fail, and a cascade naming a model that is not listed makes LiteLLM refuse the request. Each of
the renders is held to the rules in "check_litellm_config", among them that every alias has a
cascade under its own name, since LiteLLM looks for fallbacks under the name that was asked for, and that
no cascade holds the model its alias calls: LiteLLM would call a head that fails a second time, as the first member
of its cascade, so the template renders each cascade without its head, a workaround of LiteLLM's bug
(github.com/BerriAI/litellm/issues/54968). Each is also held, by "check_litellm_heads", to the same set of keys
rendered with the template's head table set aside, which gives each cascade as written, head first: the alias of a
router points at the first member written and its cascade is the rest, the one thing the template's two lists of
heads and cascades could drift apart on without any single render looking wrong. An entry
on the base of a keyless gateway (Kilo Gateway, OVHcloud AI Endpoints) is held to the one shape such a
provider answers to. Kilo's gateway answered a 401 to the placeholder sent as a bearer token and serves a
call whose header is empty or absent, so each of its entries must blank the "Authorization" header LiteLLM
would otherwise fill from its placeholder "api_key". OVHcloud's endpoint refuses an empty header (400) as it
refuses a placeholder (403), and serves only a request with no such header: LiteLLM always sends one, so its
entries go through the relay of the compose file, which drops it, and carry no header of their own. An entry
on OVHcloud's own address, or one that still sets the header, is refused with that said; the relay's
configuration is held to dropping the header, verifying the upstream's certificate and waiting for an answer
at least as long as the router does. None of the keyless entries may be a member of "code-agent", which is
reserved for keyed providers.
A text entry of Cloudflare or Groq states the length of its answer, as "max_tokens" or "max_completion_tokens":
both cut an answer that names no limit short, at 256 tokens on most Cloudflare models and at 2,048 or 3,072 on Groq.
Every member of a text cascade declares its context window, "model_info.max_input_tokens", which the router's pre-call
checks hold a request to, and those checks are on; OmniRoute's routes and OpenRouter's free router, which pick a model at
run time, are exempt, and so is a member whose provider publishes no window, listed with where it was looked for. A
length an entry sets stays under its declared maximum output and its window.
An entry that sets a "reasoning_effort" is held to the values its model takes, model by model and not provider
by provider ("LITELLM_REASONING_EFFORTS"): a value the model does not take is refused at once, by the provider or
by LiteLLM, and the entry is then never used, which no render shows. A model the table does not know may set no
level, and neither may an entry of a provider LiteLLM drops the field for.

Every entry of a mode that has a router (text, speech to text, speech, decisions, extraction, and the models kept
apart) has to be a member of a cascade or the target of an alias: a model that can be called is routed, and one
that cannot is deleted or commented out with its reason. The entries called by name on purpose are declared in
"LITELLM_CALLED_BY_NAME", each with its reason, and an entry declared there that a router reaches is refused as
well; "check_routing_document.py" holds the set to the section of "docs/ROUTING.md" that lists them. An embedding model,
which no router serves and which is addressed by its own name alone, and any other mode the gateway has no router
for, are exempt.

The provider keys reach the entries as named credentials ("credential_list", which "/ui" lists under "LLM
Credentials"), and each rendering is held to that shape: one credential per key given and none for a key not
given, each named after the variable it reads and holding that variable and nothing else, every entry
reaching its key through a credential that exists (LiteLLM does not refuse a name nobody declares: the request
goes out without a key, and for a provider whose key is also in the environment, with the default account's),
and none carrying both a credential and a key of its own, which would win over it. Every rule below then reads
the rendering as if each entry carried the key its credential holds, which is what LiteLLM sends.

It holds the compose file to the same table of providers: the container of the gateway must receive each
provider key under the name the routing configuration reads it as, the one LiteLLM looks it up by, which is
not always the provider's own name.

Every service is also held to two things that a reader of the rendered file cannot see are missing. Its
"deploy.update_config.failure_action" is "rollback": the key is optional to Compose, to Swarm and to every
linter, and without it a release that crashes or never turns healthy leaves the service paused on the broken
version until somebody notices. And it declares a "healthcheck", or is named in "NO_HEALTHCHECK" with the
reason it has none: a comment in the template says the same, but is gone from the parsed file, so the table is
where the check can see that the absence was decided and not forgotten. A service that is listed there and
declares one is refused too, as is an entry no render of the template has a service for.

What it deliberately does NOT flag
----------------------------------
* A published "ports:" mapping. Whether a service is web-facing is a deployment decision, not a
  property of the template, and a role that legitimately publishes one would have to fight this
  script rather than the reviewer. The convention lives in the template's model and in review.
* Host port numbers against Chromium's restricted list. That check needs to see every branch of the
  repository to be worth anything, and this one walks a single tree.
* Anything about the deployment role. It is named by the caller and this script never loads it.

Dependencies: ansible-core, which CI installs anyway, and the jinja2 and PyYAML that arrive with it.
ansible-core itself is imported for one thing: the "to_json" filter the template uses, which plain
Jinja2 does not have. It is Ansible's own, not an imitation of it, so what this renders is what the
"template" module writes. It is imported when a template is rendered, not when the file is, so that
another script can read the tables of this one with Jinja2 and PyYAML alone.
"""

import ast
import copy
import json
import os
import re
import sys
from pathlib import Path

import jinja2.meta
import yaml
from jinja2 import Environment, FileSystemLoader, meta

# The sets of keys the routing configuration is rendered for are worked out where the drift check reads the same
# file, so that both render it for the same ones.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_LiteLLM_model_drift import (  # noqa: E402
    HEAD_PLACEHOLDER, KEY_SET_STRENGTH_LIMIT, PRIVATE_TWINS, UNCALLABLE_PAIRS, KeySetRefusal, head_row_text, key_set_plan,
    provider_name, read_head)

ROLE = Path(__file__).resolve().parents[2]

# The published network as a caller supplies it. The indentation is not cosmetic: the definition is
# a block string interpolated into the "networks:" mapping, so it carries its own continuation
# indent, exactly as a caller writes it in its playbook.
PUBLISHED_NETWORK = {
    "Artificial_Intelligence_published_Docker_network_name": "DMZ",
    "Artificial_Intelligence_published_Docker_network_definition": "DMZ:\n      external: true\n      name: DMZ\n",
}

# The gateway's clients network as a caller supplies it, written the same way.
LITELLM_CLIENTS_NETWORK = {
    "Artificial_Intelligence_LiteLLM_clients_Docker_network_name": "LiteLLM_clients",
    "Artificial_Intelligence_LiteLLM_clients_Docker_network_definition":
        "LiteLLM_clients:\n      external: true\n      name: LiteLLM_clients\n",
}
LITELLM_CLIENTS_STATE = "gateway clients network set"

# The checksums "tasks/main.yml" hands the deployment role for each configuration a container mounts
# (#161), which the template turns into the NAME of the Docker config that carries the file. Their
# default is "false", so the branch that writes them is one no default render ever evaluates -- the
# same blind spot as the Claude Code agent's toggle below. Fake but well-formed SHA-1s, distinct, so a
# name landing on the wrong service is told apart from one landing on the right one.
MOUNTED_CONFIG_CHECKSUMS = {
    "Artificial_Intelligence_LiteLLM_config_checksum": "0123456789abcdef0123456789abcdef01234567",
    "Artificial_Intelligence_LibreChat_config_checksum": "fedcba9876543210fedcba9876543210fedcba98",
    "Artificial_Intelligence_egress_relay_config_checksum": "89abcdef0123456789abcdef0123456789abcdef",
    "Artificial_Intelligence_SearXNG_settings_checksum": "456789abcdef0123456789abcdef0123456789ab",
    "Artificial_Intelligence_SearXNG_limiter_checksum": "cdef0123456789abcdef0123456789abcdef0123",
}
# Per checksum: the service that reads the file, the name its Docker config has before any suffix, and
# where the container sees it. The suffix is "-" and the first 8 characters of the checksum.
MOUNTED_CONFIGS = {
    "Artificial_Intelligence_LiteLLM_config_checksum": ("litellm", "LiteLLM_config", "/app/config.yaml"),
    "Artificial_Intelligence_LibreChat_config_checksum": ("librechat", "LibreChat_config", "/app/librechat.yaml"),
    "Artificial_Intelligence_egress_relay_config_checksum": (
        "egress_relay", "egress_relay_config", "/etc/nginx/conf.d/default.conf"),
    "Artificial_Intelligence_SearXNG_settings_checksum": ("searxng", "SearXNG_settings", "/etc/searxng/settings.yml"),
    "Artificial_Intelligence_SearXNG_limiter_checksum": ("searxng", "SearXNG_limiter", "/etc/searxng/limiter.toml"),
}

# The role limits no service's memory by default, and a caller who sets a "*_memory_limit" to a size
# gets that limit: this state sets every one to a string, and every service must then carry a well
# formed limit, and nothing else of them may change. The names are read off the defaults, not listed
# here.
LIMITS_SET_STATE = "memory limits set"
MEMORY_LIMIT_SAMPLE = "512m"
# What Compose reads as a byte count: digits and an optional unit.
MEMORY_LIMIT_FORM = re.compile(r"^[1-9][0-9]*[bkmgBKMG]?$")

# The services that declare no "healthcheck", each with why: the template's own comment says it too, but a
# comment does not survive parsing, so this is what lets the check tell a decision from an oversight. Where an
# image ships a probe of its own, Docker inherits it and the service needs no key; that is a reason of the same
# kind and goes here the same way.
NO_HEALTHCHECK = {
    "claude_code": "a command line tool held open for 'docker exec', with no server and no port: there is "
                   "nothing for a probe to ask it, and its image ships none",
}

# #13's service is on by default and a caller can switch it off, so it has three shapes: its workspace
# a named volume (the default), its workspace a host path, and no agent at all. A Jinja "{% if %}"
# that is false at render time is not evaluated, so a defect inside a branch the default render does
# not take -- an undeclared volume, a missing memory limit -- would render and parse cleanly forever:
# each shape is rendered, and "check_agent_workspace" holds them to each other. Fake but well-formed
# values. Its virtual key has no default, so every state is given it, as a caller must.
#
# Without the agent's GitHub token, which is optional since #245: this is the state a caller gets by
# giving the key and nothing else, so it is the one rendered by default.
CLAUDE_CODE_ENABLED = {
    "Artificial_Intelligence_Claude_code_enabled": True,
    "Artificial_Intelligence_Claude_code_virtual_key": "sk-selftest",
}
CLAUDE_CODE_HOST_WORKSPACE_PATH = "/srv/selftest/workspace"
CLAUDE_CODE_HOST_WORKSPACE = {
    **CLAUDE_CODE_ENABLED,
    "Artificial_Intelligence_Claude_code_workspace_directory": CLAUDE_CODE_HOST_WORKSPACE_PATH,
}
CLAUDE_CODE_DISABLED = {
    **CLAUDE_CODE_ENABLED,
    "Artificial_Intelligence_Claude_code_enabled": False,
}

# The optional token of the agent (#245) and where it must arrive: the two variables of its container's
# environment, written only when a token is given. The template tests it with "is string" because its
# default is "false", the role's idiom for "not set", so a branch that only holds when it is given is
# another one no default render evaluates.
CLAUDE_CODE_GITHUB_TOKEN_VARIABLE = "Artificial_Intelligence_Claude_code_GitHub_token"
CLAUDE_CODE_GITHUB_TOKEN = {CLAUDE_CODE_GITHUB_TOKEN_VARIABLE: "ghp_selftest"}
CLAUDE_CODE_SERVICE = "claude_code"
CLAUDE_CODE_TOKEN_ENVIRONMENT = ("GH_TOKEN", "GITHUB_TOKEN")
# The variables Claude Code takes a model name from (#287), all of which must hold the agent's alias:
# the main model, the Haiku-class one that background requests use, the Sonnet and Opus aliases, and
# the subagents'. ANTHROPIC_SMALL_FAST_MODEL is deprecated for ANTHROPIC_DEFAULT_HAIKU_MODEL and is not set.
CLAUDE_CODE_MODEL_VARIABLE = "Artificial_Intelligence_Claude_code_model"
# The routers the agent's key allows besides that alias (#307): the key's allow-list, which no render reads.
CLAUDE_CODE_ADDITIONAL_MODELS_VARIABLE = "Artificial_Intelligence_Claude_code_additional_models"
# What the gateway key of a LibreChat account allows: access groups and routers, which LiteLLM lists under that key.
LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE = "Artificial_Intelligence_LibreChat_gateway_key_models"
CLAUDE_CODE_MODEL_ENVIRONMENT = (
    "ANTHROPIC_MODEL",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL",
    "ANTHROPIC_DEFAULT_SONNET_MODEL",
    "ANTHROPIC_DEFAULT_OPUS_MODEL",
    "CLAUDE_CODE_SUBAGENT_MODEL",
)
# The one model variable that does not hold the alias: the router auto mode asks whether an action may run, which
# the alias's cascade can keep waiting past the 60 s Claude Code gives that answer before it refuses the action.
CLAUDE_CODE_AUTO_MODE_MODEL_VARIABLE = "Artificial_Intelligence_Claude_code_auto_mode_model"
CLAUDE_CODE_AUTO_MODE_MODEL_ENVIRONMENT = "CLAUDE_CODE_AUTO_MODE_MODEL"
# And what keeps that router the one asked: without "0", Claude Code first asks for a review no model behind the
# gateway gives, and holds the first action it would judge on a notice until someone answers it.
CLAUDE_CODE_AUTO_MODE_SERVER_ENVIRONMENT = ("CLAUDE_CODE_AUTO_MODE_SERVER", "0")
# The two rendered states the token is judged between, named once: a label written twice is one that can
# drift apart, and "main" would then skip the comparison without a word.
CLAUDE_CODE_STATE = "Claude Code agent enabled"
CLAUDE_CODE_TOKEN_STATE = f"{CLAUDE_CODE_STATE}, GitHub token set"

# Open WebUI, SearXNG and Docling are off by default, so no state above renders them, and each "{% if %}" of theirs
# would render and parse cleanly forever whatever it held. They are rendered on together twice: with their secrets
# and nothing more, as the quickstart gets them, Open WebUI then publishing a port of the host; and with every
# optional value given too -- the published network, the names served, labels for the reverse proxy, a reranker.
# Fake but well-formed values, under no domain a host could be read from.
OPEN_WEBUI_SERVICE = "open_webui"
OPEN_WEBUI_POSTGRES_SERVICE = "open_webui_postgres"
SEARXNG_SERVICE = "searxng"
SEARXNG_VALKEY_SERVICE = "searxng_valkey"
DOCLING_SERVICE = "docling"
FEATURE_SERVICES = (OPEN_WEBUI_SERVICE, OPEN_WEBUI_POSTGRES_SERVICE, SEARXNG_SERVICE, SEARXNG_VALKEY_SERVICE,
                    DOCLING_SERVICE, "open_webui_folder_sync")
REVERSE_PROXY_LABELS_VARIABLES = (
    "Artificial_Intelligence_Open_WebUI_reverse_proxy_labels",
    "Artificial_Intelligence_SearXNG_reverse_proxy_labels",
)
# The caller values that are a list of free-form strings, which "dollar_variables" cannot give a "$" either: each is
# given a list holding one sample, as each mapping above is given a label (see "label_samples").
LIST_VARIABLES = ("Artificial_Intelligence_Open_WebUI_additional_origins",)
FEATURES_MANDATORY = {
    "Artificial_Intelligence_Open_WebUI_enabled": True,
    "Artificial_Intelligence_SearXNG_enabled": True,
    "Artificial_Intelligence_Docling_enabled": True,
    "Artificial_Intelligence_Open_WebUI_secret_key": "selftest-secret",
    "Artificial_Intelligence_Open_WebUI_virtual_key": "sk-selftest-open-webui",
    "Artificial_Intelligence_Open_WebUI_PostgreSQL_password": "selftest-password",
    "Artificial_Intelligence_Open_WebUI_PostgreSQL_superuser_password": "selftest-superuser-password",
    "Artificial_Intelligence_SearXNG_secret_key": "selftest-searxng-secret",
}
FEATURES_ENABLED = {
    **FEATURES_MANDATORY,
    **PUBLISHED_NETWORK,
    "Artificial_Intelligence_Open_WebUI_FQDN": "open-webui.selftest",
    "Artificial_Intelligence_SearXNG_FQDN": "searxng.selftest",
    "Artificial_Intelligence_Open_WebUI_reverse_proxy_labels": {"selftest.enable": "true", "selftest.rule": "Host(`x`)"},
    "Artificial_Intelligence_SearXNG_reverse_proxy_labels": {"selftest.enable": "true"},
    "Artificial_Intelligence_Open_WebUI_reranking_model": "selftest-reranker",
}
FEATURES_STATE = "Open WebUI, SearXNG and Docling enabled, every option given"
# The same, published on ports of the host beside the reverse proxy, with the origin of Open WebUI's port added.
HOST_PORTS_BESIDE = {
    "Artificial_Intelligence_host_ports_beside_reverse_proxy": True,
    "Artificial_Intelligence_Open_WebUI_additional_origins": ["http://open-webui.selftest:3000"],
}
FEATURES_HOST_PORTS_STATE = "Open WebUI, SearXNG and Docling enabled, every option given, on ports of the host too"
FEATURES_MANDATORY_STATE = "Open WebUI, SearXNG and Docling enabled, nothing optional given"
# What Open WebUI is wired to by default beyond its chat and embeddings, each switched off by setting its model to
# "false": rendered once with all of them off, so that the switch is judged as much as the default.
FEATURES_UNWIRED = {
    **FEATURES_MANDATORY,
    "Artificial_Intelligence_Open_WebUI_reranking_model": False,
    "Artificial_Intelligence_Open_WebUI_image_model": False,
    "Artificial_Intelligence_Open_WebUI_image_edit_model": False,
    "Artificial_Intelligence_Open_WebUI_transcription_model": False,
    "Artificial_Intelligence_Open_WebUI_speech_model": False,
}
FEATURES_UNWIRED_STATE = "Open WebUI, SearXNG and Docling enabled, no reranking, images, image editing or audio"
# LibreChat is on by default, so every state above renders it, and its "{% if %}" is judged only switched off: on the
# defaults, and beside Open WebUI, SearXNG and Docling, the way a caller that serves its people through Open WebUI
# alone runs the stack. Each is compared with the same state LibreChat on, of which it must be the exact rest.
LIBRECHAT_SERVICES = ("librechat", "librechat_mongodb")
LIBRECHAT_DISABLED = {"Artificial_Intelligence_LibreChat_enabled": False}
LIBRECHAT_OFF_STATE = "LibreChat disabled"
FEATURES_LIBRECHAT_OFF_STATE = "Open WebUI, SearXNG and Docling enabled, LibreChat disabled"
# The address every client of the stack reaches the gateway's OpenAI-compatible API on.
GATEWAY_BASE = "http://litellm:4000/v1"
# Open WebUI's folder sync and its second connection, the one whose routers reach "Private-Data" entries alone, are
# off by default and only rendered with Open WebUI on: rendered here beside every option of the state above, of which
# they must be the exact rest plus their own. The two switches are on in the "$" render too, so that the keys they
# write are judged.
FOLDER_SYNC_SERVICE = "open_webui_folder_sync"
FOLDER_SYNC_SWITCHES = {
    "Artificial_Intelligence_Open_WebUI_private_data_connection_enabled": True,
    "Artificial_Intelligence_Open_WebUI_API_keys_enabled": True,
}
FOLDER_SYNC = {
    **FOLDER_SYNC_SWITCHES,
    "Artificial_Intelligence_Open_WebUI_private_data_virtual_key": "sk-selftest-private-data",
    # Two folders, so that each is held to its own knowledge base and mount: one with patterns, among them a "$", a
    # quote and a backslash, which reach the daemon's file through the command and not through a variable, and one
    # with none.
    "Artificial_Intelligence_Open_WebUI_folder_sync_folders": [
        {"name": "company", "host_path": "/selftest/company", "knowledge_base_id": "selftest-company",
         "exclude": ["*.tmp", "draft$x/*", 'say "hi"\\*']},
        {"name": "home-2", "host_path": "/selftest/home folder", "knowledge_base_id": "selftest-home"},
    ],
    "Artificial_Intelligence_Open_WebUI_folder_sync_API_key": "sk-selftest-folder-sync",
    "Artificial_Intelligence_Open_WebUI_folder_sync_user": "1000:1000",
}
FOLDER_SYNC_FOLDERS_VARIABLE = "Artificial_Intelligence_Open_WebUI_folder_sync_folders"
FOLDER_SYNC_STATE = "Open WebUI with its folder sync and its Private-Data connection, every option given"
# What Open WebUI's own block gains with them, and what it carries in every state.
FOLDER_SYNC_OPEN_WEBUI_VARIABLES = ("OPENAI_API_BASE_URLS", "OPENAI_API_KEYS", "OPENAI_API_CONFIGS", "ENABLE_API_KEYS")
SOURCE_METADATA = ("RAG_SOURCE_METADATA_KEYS", "source")

# The values that HAVE a real default and whose grammar still admits a "$": a login, a model alias, a
# database role and name, a host path. The mandatory ones and the empty ones need no list -- see
# "dollar_variables". What is left out has a grammar with no "$" in it -- a Docker
# object name, a memory size, a number, a time zone -- and the template writes it without the
# "replace" for that reason. An optional free-form value whose default is "false", the role's idiom
# for "not set", belongs here too: "false" is also how a toggle is written, so it cannot be derived.
# The agent's GitHub token is that kind (#245).
FREE_FORM_WITH_A_DEFAULT = (
    "Artificial_Intelligence_LiteLLM_UI_username",
    "Artificial_Intelligence_PostgreSQL_user",
    "Artificial_Intelligence_PostgreSQL_database",
    "Artificial_Intelligence_LiteLLM_config_file_destination_path",
    "Artificial_Intelligence_LibreChat_config_file_destination_path",
    "Artificial_Intelligence_egress_relay_config_file_destination_path",
    CLAUDE_CODE_MODEL_VARIABLE,
    CLAUDE_CODE_AUTO_MODE_MODEL_VARIABLE,
    "Artificial_Intelligence_Claude_code_workspace_directory",
    CLAUDE_CODE_GITHUB_TOKEN_VARIABLE,
    "Artificial_Intelligence_Open_WebUI_PostgreSQL_superuser",
    "Artificial_Intelligence_Open_WebUI_PostgreSQL_user",
    "Artificial_Intelligence_Open_WebUI_PostgreSQL_database",
    "Artificial_Intelligence_Open_WebUI_embedding_model",
    "Artificial_Intelligence_Open_WebUI_reranking_model",
    "Artificial_Intelligence_Open_WebUI_image_model",
    "Artificial_Intelligence_Open_WebUI_image_edit_model",
    "Artificial_Intelligence_Open_WebUI_image_size",
    "Artificial_Intelligence_Open_WebUI_transcription_model",
    "Artificial_Intelligence_Open_WebUI_speech_model",
    "Artificial_Intelligence_Open_WebUI_speech_voice",
    "Artificial_Intelligence_Open_WebUI_FQDN",
    "Artificial_Intelligence_SearXNG_FQDN",
    "Artificial_Intelligence_SearXNG_settings_file_destination_path",
    "Artificial_Intelligence_SearXNG_limiter_file_destination_path",
    "Artificial_Intelligence_Open_WebUI_folder_sync_API_key",
)

# The places another open pull request is rewriting anyway, and that this check therefore lets carry
# a single "$" for now rather than have two branches edit the same lines. Each names its owner. An
# entry that no longer exempts anything -- the place fixed, or gone -- FAILS the check: an exemption
# outliving its reason is a hole with a label on it, and the first regression there walks through.
DOLLAR_LEFT_TO_OTHER_PULL_REQUESTS = {
}

# What a double-quoted YAML string reads as syntax rather than as text (#188), appended to every
# value of the "$" render: a double quote, which ends the string; a single one, for the day a line is
# written between those; a backslash in the three forms YAML rewrites without a word -- "\t" into a
# tab, "\x41" into "A", "\\" into one backslash -- and an emoji, which "to_json" turns into a
# surrogate pair Compose refuses unless it is told "ensure_ascii=False".
QUOTE_SAMPLE = "\"i'j\\tk\\x41l\\\\m\U0001F600n"

# The variables whose value some line still writes between quotes, raw, because another open pull
# request is rewriting that line. Their values carry no QUOTE_SAMPLE: one raw double quote has YAML
# refuse the whole render, which would hide every other finding. Each names its owner, and an entry
# FAILS the check once giving that variable the sample too passes -- the same rule, and the same
# reason, as for the places above.
QUOTES_LEFT_TO_OTHER_PULL_REQUESTS = {
}


def load_defaults(failures, text=None, overrides=None):
    """Read the role's defaults, resolving those that interpolate the others the way Ansible does.

    Several defaults are derived -- a destination path is a directory plus a file name -- and
    "yaml.safe_load" has no reason to notice: it hands back the "{{ ... }}" as the literal string it
    is. Rendered into the template, that literal reaches the compose file, and a mount path written
    that way is read as naming something else entirely.

    This resolved one pair by hand while there was one pair. #1, #13 and #76 each added another --
    independently, on separate branches -- and the by-hand form reported the first as an undeclared
    volume and would have carried the others' literals into a mount path
    unnoticed, since nothing here reads those keys. All are findings about the CHECK, phrased as
    findings about the template, which is the shape that gets a real one waived.

    #1 replaced it with a plain "Environment()" rendering every default against the others until
    nothing moved, which was lenient where Ansible is strict and strict where Ansible is not (#184).
    Its Undefined renders an unknown name as an empty string: a misspelled directory left a build
    context of "claude_code/" and the check passed, while Ansible stops on that very
    line; the same slip in a configuration path came out as an undeclared volume. A default reaching
    itself passed too, ten passes deep and still carrying its "{{". And "ternary", "bool" or
    "lookup()", which Ansible resolves, raised out of the check as a traceback. So, here:

    * one default at a time, its references first, each rendered ONCE -- Ansible does not render a
      value's output a second time -- and a loop is named rather than iterated;
    * with "StrictUndefined": a name this file neither defines nor declares as mandatory is a finding;
    * a mandatory variable -- declared as a commented-out "# Name:" line, never given a value --
      resolves the way "render" writes it: Jinja's lenient Undefined, empty, "| default()" applying.
      A default derived from one is ordinary Ansible, not a misspelling;
    * a filter, a test or a function only Ansible provides is a finding that says so. Imitating
      Ansible here would be a second implementation to keep in step with the pinned one.

    Every finding lands in `failures`, and "main" then renders nothing. `text` is the file's content:
    "--selftest" hands it over, and it is read from disk otherwise.

    `overrides` is what a caller passes the role, applied BEFORE that resolution: Ansible reads a
    derived default lazily, so one built from a variable the caller overrides follows the override --
    the name of a Docker config is built from the checksum its file was written with (#161) -- where
    resolving first and overriding after would leave it on the value it had from the defaults alone.
    An override naming a mandatory variable gives it a value, so it is no longer read as empty.
    """
    if text is None:
        text = (ROLE / "defaults" / "main.yml").read_text(encoding="utf-8")
    raw = yaml.safe_load(text) or {}
    raw.update(overrides or {})
    mandatory = mandatory_names(text) - set(raw)
    environment = Environment(undefined=jinja2.StrictUndefined)
    resolved = {}

    def resolve(name, chain):
        if name in resolved:
            return resolved[name]
        if name in chain:
            loop = " -> ".join(chain[chain.index(name):] + (name,))
            failures.append(f"{name}: interpolates itself ({loop}), which Ansible refuses as a recursive loop")
            return UNRESOLVED
        resolved[name] = resolve_value(name, raw[name], chain + (name,))
        return resolved[name]

    def resolve_value(name, value, chain):
        # Ansible templates a string wherever it sits, so a list or a mapping is walked, not skipped.
        if isinstance(value, (dict, list)):
            items = value.items() if isinstance(value, dict) else enumerate(value)
            walked = [(key, resolve_value(name, item, chain)) for key, item in items]
            if any(item is UNRESOLVED for _, item in walked):
                return UNRESOLVED
            return dict(walked) if isinstance(value, dict) else [item for _, item in walked]
        if not isinstance(value, str) or not any(marker in value for marker in ("{{", "{%", "{#")):
            return value
        try:
            template = environment.from_string(value)
            context, problems, broken = {}, [], False
            for reference in sorted(jinja2.meta.find_undeclared_variables(environment.parse(value))):
                if reference in raw:
                    context[reference] = resolve(reference, chain)
                    # Already reported, where it broke: once, rather than through every default
                    # derived from it. The other references are still read, for their own findings.
                    broken = broken or context[reference] is UNRESOLVED
                elif reference in mandatory:
                    context[reference] = jinja2.Undefined(name=reference)
                elif reference in environment.globals:
                    continue
                elif reference in ANSIBLE_ONLY_FUNCTIONS:
                    problems.append(
                        f"{name}: calls {reference}(), which only Ansible provides -- this check renders defaults "
                        "with plain Jinja2 and cannot resolve it: extend load_defaults() before a default relies on it"
                    )
                else:
                    problems.append(
                        f"{name}: references {reference!r}, which defaults/main.yml neither defines nor declares "
                        f"as mandatory (a commented-out '# {reference}:' line) -- a misspelling, or a value only "
                        "Ansible knows at run time, which this check cannot resolve"
                    )
            failures.extend(problems)
            if problems or broken:
                return UNRESOLVED
            return template.render(context)
        except jinja2.TemplateError as error:
            failures.append(f"{name}: {describe_template_error(error)}")
            return UNRESOLVED

    for name in raw:
        resolve(name, ())
    return {name: resolved[name] for name in raw}


# The functions Ansible adds to a template's globals, which a default may call and plain Jinja2 does
# not have. Named so that a default calling one is told exactly that, rather than that it misspelled
# a variable called "lookup".
ANSIBLE_ONLY_FUNCTIONS = ("lookup", "query", "q", "now", "undef")


class _Unresolved:
    """Marker for a default this check could not resolve. The finding saying why is already filed."""

    def __repr__(self):
        return "UNRESOLVED"


UNRESOLVED = _Unresolved()


def mandatory_names(text):
    """The variables "defaults/main.yml" declares without a default: a commented-out "# Name:" each.

    The file's own convention, not one invented here: every mandatory variable of this role is
    written that way, beside the comment saying why it has no default.
    """
    names = set()
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") and stripped.endswith(":") and stripped[1:-1].strip().isidentifier():
            names.add(stripped[1:-1].strip())
    return names


def describe_template_error(error):
    """Say what Jinja2 refused in a default, naming an unknown filter or test for what it most likely is."""
    message = error.message or str(error)
    for kind in ("filter", "test"):
        if message.startswith(f"No {kind} named '"):
            unknown = message.split("'")[1]
            return (
                f"uses the {kind} {unknown!r}, which plain Jinja2 does not have -- an Ansible one, most likely: "
                "this check does not know it, so extend load_defaults() before a default relies on it"
            )
    if isinstance(error, jinja2.TemplateSyntaxError):
        return f"is not valid Jinja2: {message}"
    return f"does not render: {message}"


def template_environment(**options):
    """A Jinja2 environment set up as Ansible's "template" module sets it, with the one Ansible filter the template uses.

    Ansible's module turns "trim_blocks" on (the first newline after a block tag is dropped) and leaves
    "lstrip_blocks" off, and it keeps the newlines at the end of the source, which "keep_trailing_newline" does for
    a source ending in one. Jinja2's own defaults are the opposite on the first and the last, so an environment
    built with them reads a file with blank lines Ansible never writes. A caller overrides one only where the
    task that deploys the template does, none of this role's does.
    """
    # Imported here and not at the top: the tables of this file are read by "generate_catalog.py", which runs in the
    # job of the drift workflow that has Jinja2 and PyYAML and no ansible-core, and never renders through this.
    from ansible.plugins.filter.core import to_json
    options.setdefault("trim_blocks", True)
    options.setdefault("lstrip_blocks", False)
    options.setdefault("keep_trailing_newline", True)
    environment = Environment(**options)
    environment.filters["to_json"] = to_json
    return environment


def render(context):
    environment = template_environment(loader=FileSystemLoader(str(ROLE / "templates")))
    template = environment.get_template(f"{context['Artificial_Intelligence_Docker_compose_file_name']}.j2")
    return template.render(**context)


def mapping(container, key):
    """The mapping under `key`, treating a key present but empty as an absent one.

    YAML makes no difference between a key that is absent and one written with nothing under it:

        resources:            ->  {"resources": {"limits": None}}
          limits:

    ".get('limits', {})" answers None there, because the key IS present -- the default never fires --
    and the next ".get" raises AttributeError. Three places in this file had that shape and crashed
    on a service block someone was in the middle of writing, which is exactly when this script gets
    run. A traceback is the worst possible answer at that moment: it hides the finding the check
    exists to report.
    """
    value = container.get(key)
    return value if isinstance(value, dict) else {}


def volume_source(volume):
    """The declared volume a mount refers to, or None when it refers to none.

    Compose accepts two syntaxes for a mount and this has to read both, because the long one is the
    form the documentation recommends and the only one that carries options:

        - Artificial_Intelligence_data:/data:rw                                     the short one, a string
        - {type: volume, source: Artificial_Intelligence_data, target: /data}       the long one, a mapping

    Reading the long form as a string is how the first version of this script turned every mount
    written that way into "references undeclared volume \"{\'type\'\"" -- a false positive, which is
    worse than no check at all: it is what teaches a reader to run the script and ignore it.

    A bind mount and a tmpfs name no declared volume, so both answer None rather than a name that
    would never be found in "volumes:".
    """
    if isinstance(volume, dict):
        # "type" defaults to "volume" when the mount has a source and does not say otherwise.
        if volume.get("type", "volume") != "volume":
            return None
        return volume.get("source")
    source = str(volume).split(":", 1)[0]
    # A bind mount names a path rather than a declared volume. An anonymous volume is written as the
    # target alone, so it has no source to declare either.
    if source.startswith((".", "/")) or source == str(volume):
        return None
    return source


def check_conventions(document, state, failures, limits_set=False):
    """Hold one rendered document to what the template's own commented model promises.

    A service carries no memory limit unless the caller asked for one. With `limits_set`, the caller
    set every "*_memory_limit" to a size: the rule inverts, and a service without a well formed
    limit means a variable set to a string was not honoured.
    """
    services = document.get("services") or {}
    declared_networks = set(mapping(document, "networks"))
    declared_volumes = set(mapping(document, "volumes"))

    for name, service in services.items():
        where = f"[{state}] service {name!r}"
        # A service key written with nothing under it parses as None, not as an empty mapping.
        service = service if isinstance(service, dict) else {}
        deploy = mapping(service, "deploy")

        # An image floats by default and is then written with NO tag, because no tag IS ":latest" and
        # writing it out says nothing more: an explicit ":latest" is refused for that reason. Any
        # other tag is a pin, which is the template's to keep for a database and to explain on the
        # line above -- no script can tell a deliberate one from a mistake, so none is judged. The
        # registry host may carry a colon for its port, so the tag is whatever follows the last colon
        # AFTER the last slash.
        image = service.get("image") or ""
        last_segment = image.rsplit("/", 1)[-1]
        if not image:
            failures.append(f"{where}: declares no image")
        elif "@" not in image and ":" in last_segment and last_segment.rsplit(":", 1)[-1] == "latest":
            failures.append(f"{where}: image {image!r} is tagged ':latest' -- write it with no tag, which means the same")

        # An image is pulled, never built here. Compose builds a service's image only when none by that
        # name exists and never compares it with its source, so a host that built it once goes on
        # running an image nobody checks against that source; and what builds it is one more
        # obligation on the deployer. "in" rather than ".get": "build:" written empty is still
        # the key, and a mapping, a bare path and nothing at all are all refused alike.
        if "build" in service:
            failures.append(f"{where}: declares build -- an image is pulled, never built here")

        # No memory limit unless the caller set one: the sizes the role once shipped were never
        # measured, so a limit nobody asked for is a guess. Asked for, it must arrive well formed.
        limit = mapping(mapping(deploy, "resources"), "limits").get("memory")
        if limits_set:
            if not limit:
                failures.append(f"{where}: no deploy.resources.limits.memory although its variable is a string")
            elif not isinstance(limit, str) or not MEMORY_LIMIT_FORM.match(limit):
                failures.append(f"{where}: deploy.resources.limits.memory is {limit!r}, not a well formed size")
        elif limit is not None or "resources" in deploy:
            failures.append(f"{where}: deploy.resources is {deploy.get('resources')!r} although no memory limit was asked for")

        # "any", never "on-failure": the orchestrator stops an unhealthy container CLEANLY, so it
        # exits 0, and "on-failure" never replaces a task that exited cleanly.
        condition = mapping(deploy, "restart_policy").get("condition")
        if condition != "any":
            failures.append(f"{where}: deploy.restart_policy.condition is {condition!r}, expected 'any'")

        # Swarm ignores it, so a hostname that only exists under Compose breaks at the switch.
        if "container_name" in service:
            failures.append(f"{where}: declares container_name, which Swarm ignores")

        # Swarm only, ignored by Compose: a failed update goes back to the previous image instead of leaving
        # the service paused on the broken one, which is Swarm's own default and says nothing. Only the one
        # under "update_config" counts: the one under "rollback_config" answers another question, what to
        # do when the rollback itself fails, and does not take this value.
        failure_action = mapping(deploy, "update_config").get("failure_action")
        if failure_action != "rollback":
            failures.append(f"{where}: deploy.update_config.failure_action is {failure_action!r}, expected 'rollback'")

        # A service that declares no healthcheck says so in NO_HEALTHCHECK, with why. Any value of the key is
        # a decision, "NONE" or "disable" included: it is silence this refuses, not the probe's quality. An
        # empty key is silence too, since Compose reads it as none.
        declares_healthcheck = bool(mapping(service, "healthcheck"))
        if name in NO_HEALTHCHECK and declares_healthcheck:
            failures.append(f"{where}: declares a healthcheck but is listed in NO_HEALTHCHECK -- remove the entry")
        elif name not in NO_HEALTHCHECK and not declares_healthcheck:
            failures.append(
                f"{where}: declares no healthcheck and is not listed in NO_HEALTHCHECK -- write a probe, or "
                "list the service there with the reason it has none"
            )

        # "depends_on" as a plain list of service names, and nothing else. "docker stack deploy"
        # validates the file against docker/cli's own schema before it reaches the daemon, and there
        # the key is an array of unique strings: the long form ("condition: service_healthy") gets
        # the WHOLE file refused, and "docker compose config" accepts it without a word, which is how
        # it shipped in #1 and sat in every render since (#154). Present but written empty is
        # refused by both, so "in" rather than ".get": None is a finding here, not an absence.
        if "depends_on" in service:
            depends_on = service["depends_on"]
            if not isinstance(depends_on, list) or not all(isinstance(entry, str) for entry in depends_on):
                failures.append(
                    f"{where}: depends_on must be a list of service names -- any other form, the long "
                    "one with 'condition:' included, makes 'docker stack deploy' refuse the whole file"
                )
            elif len(set(depends_on)) != len(depends_on):
                failures.append(f"{where}: depends_on names a service twice, which 'docker stack deploy' refuses")

        # The Definition of Done of #31: everything a service references has to be declared. The
        # orchestrator only says otherwise at deployment time.
        # "networks:" is a list of names, or a mapping of name to options (aliases, an address).
        # Iterating a dict yields its keys, so one loop reads both forms.
        for network in service.get("networks") or []:
            if network not in declared_networks:
                failures.append(f"{where}: references undeclared network {network!r}")

        for volume in service.get("volumes") or []:
            source = volume_source(volume)
            # None means the mount names no declared volume: a bind mount, a tmpfs, or a form with
            # no source at all. There is nothing to look up, so there is nothing to complain about.
            if source is not None and source not in declared_volumes:
                failures.append(f"{where}: references undeclared volume {source!r}")


def check_no_healthcheck_table(documents, failures):
    """Refuse an entry of NO_HEALTHCHECK that no render of the template has a service for.

    A service that is left out of one state, the agent a caller switched off, is in another, so the names are
    read across all the renders: an entry nobody renders in any state is a reason for something that is gone.
    """
    rendered = {name for document in documents for name in mapping(document, "services")}
    for name in sorted(set(NO_HEALTHCHECK) - rendered):
        failures.append(f"NO_HEALTHCHECK names {name!r}, which no render of the template has as a service -- remove the entry")


def mounted_config_source(document, service_name, target):
    """The name of the Docker config the service mounts at `target`, or None when it mounts none there."""
    for entry in mapping(document, "services").get(service_name, {}).get("configs") or []:
        if isinstance(entry, dict) and entry.get("target") == target:
            return entry.get("source")
    return None


def check_mounted_configs(off, on, failures):
    """Hold each mounted configuration to a Docker config named after its content, and nothing else.

    A configuration a container reads at start is a file on the host, and changing it changes nothing
    in the compose file, which is all "docker compose up" and "docker stack deploy" compare: without
    something that moves with the content, neither recreates what they see no difference in, and the
    container keeps the old routing while Ansible reports the new one "changed" (#161). A Docker
    config is the object made for this, and its name is that something: Swarm configs are immutable,
    so a changed file is a NEW name and an ordinary service update, and Compose recreates a container
    whose "configs" source changed. The file is mounted through "configs", never as a bind mount in
    "volumes", where a changed file is invisible again -- the move that quietly undoes all of it.
    """
    normalised = copy.deepcopy(on)
    for variable, (name, base, target) in MOUNTED_CONFIGS.items():
        where = f"service {name!r}"
        for state, document in (("checksums unset", off), ("checksums set", on)):
            block = mapping(mapping(document, "services"), name)
            for volume in block.get("volumes") or []:
                mounted = volume.get("target") if isinstance(volume, dict) else str(volume).split(":")[1:2]
                if mounted == target or mounted == [target]:
                    failures.append(
                        f"[{state}] {where}: mounts {target!r} as a bind mount in 'volumes' -- a changed file is "
                        "invisible in the compose file there; mount it through 'configs'"
                    )
            source = mounted_config_source(document, name, target)
            if source is None:
                failures.append(f"[{state}] {where}: mounts no Docker config at {target!r}")
            elif "file" not in mapping(mapping(document, "configs"), source):
                failures.append(f"[{state}] {where}: its config {source!r} is not declared at the top level with a 'file'")
        off_source = mounted_config_source(off, name, target)
        on_source = mounted_config_source(on, name, target)
        if off_source is None or on_source is None:
            continue
        suffix = "-" + MOUNTED_CONFIG_CHECKSUMS[variable][:8]
        if off_source != base:
            failures.append(f"[checksums unset] {where}: its config is named {off_source!r}, expected {base!r}")
        if on_source != base + suffix:
            failures.append(
                f"[checksums set] {where}: its config is named {on_source!r}, expected {base + suffix!r} -- "
                f"the name must carry {variable}, or a changed file changes nothing Docker compares"
            )
            continue
        for entry in mapping(normalised, "services")[name]["configs"]:
            if entry.get("target") == target:
                entry["source"] = off_source
        configs = mapping(normalised, "configs")
        if on_source in configs:
            configs[off_source] = configs.pop(on_source)
    if normalised != off:
        failures.append(
            "setting the configuration checksums changed more than the names of the Docker configs: "
            "it must change nothing else"
        )


def check_states(off, on, failures):
    """Hold the two rendered states to differing by the published network and by nothing else.

    This is what catches a Jinja conditional that quietly changes the services or the volumes along
    with the network -- the failure mode where a feature being off produces a stack that no longer
    says what it meant. It is a function rather than inline code so that "--selftest" can feed it a
    pair it should reject; a check nobody has watched fail is a check nobody believes.
    """
    for key in ("services", "volumes"):
        if off.get(key) != on.get(key):
            failures.append(
                f"turning the published network on changed {key!r}: it must change 'networks' only"
            )
    published = PUBLISHED_NETWORK["Artificial_Intelligence_published_Docker_network_name"]
    off_networks = set((off.get("networks") or {}).keys())
    on_networks = set((on.get("networks") or {}).keys())
    if published in off_networks:
        failures.append(f"the published network {published!r} is declared while it is unset")
    if on_networks - off_networks != {published}:
        failures.append(
            f"turning the published network on added {sorted(on_networks - off_networks)}, "
            f"expected exactly ['{published}']"
        )


def check_clients_network(off, on, failures):
    """Hold the gateway's clients network to joining the gateway and the "networks:" block, and to nothing else.

    The network is the caller's, shared with services of other stacks: a service of this stack on it beside the
    gateway would be reachable from every one of them, the gateway's database first.
    """
    network = LITELLM_CLIENTS_NETWORK["Artificial_Intelligence_LiteLLM_clients_Docker_network_name"]
    members = network_members(on).get(network, set())
    if members != {"litellm"}:
        failures.append(f"the gateway's clients network {network!r} carries {sorted(members)}, expected exactly ['litellm']")
    if network not in mapping(on, "networks"):
        failures.append(f"the gateway's clients network {network!r} is joined but not declared")
    normalised = copy.deepcopy(on)
    for block in mapping(normalised, "services").values():
        if isinstance(block, dict) and network in (block.get("networks") or []):
            block["networks"] = [name for name in block["networks"] if name != network]
    (normalised.get("networks") or {}).pop(network, None)
    if normalised != off:
        failures.append(
            f"setting the gateway's clients network changed more than {network!r} itself: it must change nothing else"
        )


def network_members(document):
    """{network: {the services that join it}} of a rendered document."""
    members = {}
    for name, block in mapping(document, "services").items():
        for network in (block if isinstance(block, dict) else {}).get("networks") or []:
            members.setdefault(network, set()).add(name)
    return members


def check_network_members(document, state, expected, kept_off, failures):
    """Hold each network of `expected` to carrying exactly its services, and no service of `kept_off` to its network.

    A network is reachability both ways between everything on it, and nothing fails to say a service joined one it
    had no reason to: SearXNG on the internal network would reach the gateway's database, and a client of SearXNG on
    the network of its Valkey would reach the Valkey. So the networks SearXNG, Valkey and Docling are on carry the
    services that call each other and no other, and none of the three is on the internal network.
    """
    members = network_members(document)
    for network, services in sorted(expected.items()):
        found = members.get(network, set())
        if found != services:
            failures.append(
                f"[{state}] network {network!r} carries {sorted(found)}, expected exactly {sorted(services)}: a "
                "service on it that does not call the others reaches them all the same"
            )
    for network, services in sorted(kept_off.items()):
        for name in sorted(members.get(network, set()) & services):
            failures.append(f"[{state}] service {name!r} joins {network!r}, whose services it has no reason to reach")


def check_reaches(document, state, pairs, failures):
    """Hold each (client, server) of `pairs` to sharing a network: a client calls its server by the service's name,
    which resolves only on a network the two share, and a render where they share none starts a client that fails on
    its first call."""
    services = mapping(document, "services")
    for client, server in pairs:
        if client not in services or server not in services:
            failures.append(f"[{state}] {client!r} calls {server!r}, and the render has not both of them")
            continue
        shared = set(services[client].get("networks") or []) & set(services[server].get("networks") or [])
        if not shared:
            failures.append(f"[{state}] {client!r} calls {server!r} by its name, and they share no network")


def check_open_webui_publication(document, state, published, failures, beside=False):
    """Hold Open WebUI to its ways in: the caller's published network when it sets one, a port of the host otherwise,
    and both when the caller asks for a port beside its reverse proxy (`beside`).

    `published` is the published network's name, or None. A port nobody asked for beside the network would open what
    the reverse proxy was meant to stand in front of; neither would leave an interface nobody reaches.
    """
    block = mapping(mapping(document, "services"), OPEN_WEBUI_SERVICE)
    where = f"[{state}] {OPEN_WEBUI_SERVICE!r}"
    ports = block.get("ports") or []
    on_port = any(str(port).endswith(":8080") for port in ports)
    on_published = published is not None and published in (block.get("networks") or [])
    if published is not None:
        if not on_published:
            failures.append(f"{where}: is not on the published network {published!r}, which the caller set to reach it")
        if ports and not beside:
            failures.append(f"{where}: publishes {ports!r} on the host although the caller's reverse proxy reaches it")
        if beside and not on_port:
            failures.append(f"{where}: publishes no port of the host beside the reverse proxy, which the caller asked for")
    elif not on_port:
        failures.append(f"{where}: publishes no port of the host and has no published network: nothing reaches it")


def check_searxng_publication(document, state, named, beside, failures):
    """Hold SearXNG to its ways in, as Open WebUI is held to its: a port of the host when it has no name (`named`), the
    caller's reverse proxy when it has one, and both when the caller asks for a port beside its reverse proxy (`beside`).

    Its own clients reach it under its service name and need neither; a person needs one of them, and a port nobody
    asked for beside the reverse proxy would open what the proxy was meant to stand in front of.
    """
    block = mapping(mapping(document, "services"), SEARXNG_SERVICE)
    where = f"[{state}] {SEARXNG_SERVICE!r}"
    ports = block.get("ports") or []
    on_port = any(str(port).endswith(":8080") for port in ports)
    if not named and not on_port:
        failures.append(f"{where}: publishes no port of the host and has no name: no person reaches it")
    if named and beside and not on_port:
        failures.append(f"{where}: publishes no port of the host beside the reverse proxy, which the caller asked for")
    if named and ports and not beside:
        failures.append(f"{where}: publishes {ports!r} on the host, which nobody asked for")


def check_features_off(document, state, names, failures):
    """Hold a render with Open WebUI, SearXNG and Docling switched off to holding nothing of theirs.

    `names` is every network, volume and config base name of theirs. Off is the default, and what the stack rendered
    before they existed: a service, a network or a variable that leaks out of its "{% if %}" changes every deployment
    that never asked for them, and recreates its containers.
    """
    services = mapping(document, "services")
    for name in FEATURE_SERVICES:
        if name in services:
            failures.append(f"[{state}] service {name!r} is rendered although it is switched off")
    declared = set(mapping(document, "networks")) | set(mapping(document, "volumes")) | set(mapping(document, "configs"))
    for name in sorted(declared):
        if any(name == base or name.startswith(base + "-") for base in names):
            failures.append(f"[{state}] {name!r} is declared although the service it belongs to is switched off")
    leaked = [variable for variable in mapping(mapping(services, "postgres"), "environment") if "OPEN_WEBUI" in variable]
    leaked += [variable for variable in mapping(mapping(services, "librechat"), "environment") if "SEARXNG" in variable]
    for variable in leaked:
        failures.append(f"[{state}] {variable} is in an environment although the service it is for is switched off")


# The labels the procedures of docs/OPERATIONS.md find Open WebUI's running PostgreSQL container by, to import or move
# its database: a container's name differs between Compose and Swarm, a label of this file's own does not.
POSTGRES_LABELS = ("artificial_intelligence.stack", "artificial_intelligence.service")


def check_postgres_labels(document, state, stack_name, failures):
    """Hold Open WebUI's PostgreSQL, where it is rendered, to carrying as container labels the stack and service names
    the documented procedures look it up by."""
    services = mapping(document, "services")
    if OPEN_WEBUI_POSTGRES_SERVICE not in services:
        return
    labels = mapping(services, OPEN_WEBUI_POSTGRES_SERVICE).get("labels")
    expected = {POSTGRES_LABELS[0]: stack_name, POSTGRES_LABELS[1]: OPEN_WEBUI_POSTGRES_SERVICE}
    if not isinstance(labels, dict) or any(labels.get(name) != value for name, value in expected.items()):
        failures.append(f"[{state}] {OPEN_WEBUI_POSTGRES_SERVICE!r} does not carry the container labels {expected!r}: "
                        "the procedures that import or move Open WebUI's database would not find it")


# The images whose service is a database: what it holds lives in its own volume, and the application it serves is the
# only one that may reach it. Matched on the last part of the image's repository, before any tag.
DATABASE_IMAGES = {"postgres", "mongo", "redis", "valkey", "qdrant", "mariadb", "mysql"}


def database_clients(document):
    """{database service: {the other services that call it}} of a rendered document: a service calls a database when
    it lists it under "depends_on" or names it as the host of an address in its environment."""
    services = mapping(document, "services")
    databases = [name for name, block in services.items()
                 if isinstance(block, dict)
                 and str(block.get("image", "")).split("@")[0].rsplit("/", 1)[-1].split(":")[0] in DATABASE_IMAGES]
    clients = {name: set() for name in databases}
    for name, block in services.items():
        if not isinstance(block, dict):
            continue
        environment = block.get("environment") or {}
        values = [str(value) for value in (environment.values() if isinstance(environment, dict) else environment)]
        for database in databases:
            if database == name:
                continue
            host = re.compile(rf"(?://|@){re.escape(database)}(?::|/|$)")
            if database in (block.get("depends_on") or []) or any(host.search(value) for value in values):
                clients[database].add(name)
    return clients


def check_one_database_per_application(document, state, failures):
    """Hold every database service to serving one application at most.

    A database server shared between two applications ties them together: the major it is pinned to, its upgrades,
    its failures, its memory and its backups are then theirs to share, and one of them cannot be restored without
    the other. Each application gets its own server, its own volume and its own network.
    """
    for database, clients in sorted(database_clients(document).items()):
        if len(clients) > 1:
            failures.append(f"[{state}] database service {database!r} serves {sorted(clients)}: one database server "
                            "per application, each with its own volume and network")


def check_librechat_off(on, off, state, names, failures):
    """Hold a render with LibreChat switched off to being the render with it on, less LibreChat's own.

    `on` is the same state with LibreChat on, and `names` the base names of its config and volumes. A service of
    LibreChat's left rendered starts with no configuration and no secret; a volume left declared is created empty on
    every node; a service that still names LibreChat in its "depends_on" is refused; and anything else that differs
    is an "{% if %}" that took more than LibreChat with it, or left something of it behind.
    """
    def owned(name):
        return any(name == base or name.startswith(base + "-") for base in names)

    off = off if isinstance(off, dict) else {}
    services = mapping(off, "services")
    for name in LIBRECHAT_SERVICES:
        if name in services:
            failures.append(f"[{state}] service {name!r} is rendered although LibreChat is switched off")
    for section in ("volumes", "configs"):
        for name in sorted(filter(owned, mapping(off, section))):
            failures.append(f"[{state}] {name!r} is declared although LibreChat is switched off")
    for name, block in sorted(services.items()):
        depends = (block if isinstance(block, dict) else {}).get("depends_on") or []
        for dependency in sorted(set(depends) & set(LIBRECHAT_SERVICES)):
            failures.append(f"[{state}] service {name!r} depends on {dependency!r}, which is switched off")
    expected = copy.deepcopy(on) if isinstance(on, dict) else {}
    for name in LIBRECHAT_SERVICES:
        mapping(expected, "services").pop(name, None)
    for section in ("volumes", "configs"):
        for name in list(filter(owned, mapping(expected, section))):
            expected[section].pop(name)
    for key in sorted(set(expected) | set(off), key=str):
        if expected.get(key) == off.get(key):
            continue
        if key == "services":
            for name in sorted(set(mapping(expected, key)) | set(services)):
                if mapping(expected, key).get(name) != services.get(name):
                    failures.append(f"[{state}] service {name!r} differs from the render with LibreChat on")
        else:
            failures.append(f"[{state}] {key!r} differs from the render with LibreChat on, beyond LibreChat's own")


def folder_sync_file(command):
    """The daemon's file as the folder sync's command writes it, parsed, or None when the command writes none.

    Compose makes one "$" of each pair before the shell sees the command, and the shell writes the lines between the
    quoted "EOF"s as they are.
    """
    if not (isinstance(command, list) and len(command) == 1 and isinstance(command[0], str)):
        return None
    text = command[0].replace("$$", "$")
    start, end = text.find("<<'EOF'\n"), text.find("\nEOF\n")
    if start < 0 or end < start or "exec oikb daemon --config /tmp/oikb.yaml" not in text[end:]:
        return None
    try:
        return yaml.safe_load(text[start + len("<<'EOF'\n"):end])
    except yaml.YAMLError:
        return None


def check_folder_sync(off, on, values, interval, network, routers, failures):
    """Hold Open WebUI's folder sync and second connection to rendering nothing off, and exactly what they say on.

    `off` is the render with every option but these, `on` the same with `values` given too, `interval` the sync's
    default, `network` the name of the one network the sync shares with Open WebUI and `routers` those the second
    connection offers. Off, nothing of theirs: a
    second connection left behind would list every model twice, and a sync rendered would run with no knowledge base.
    On, the sync mounts each folder read-only under a path of its own, joins that network alone, and hands the daemon a
    file which, once the daemon has read its own environment into it as it does, names for each folder its knowledge
    base, the interval and its patterns, and no knowledge base it was not given; Open WebUI lists its own key first and
    the second connection's after it, which lists "<router>-private" for each router and nothing else, the aliases its
    key alone knows, and lets an API key be made, which the sync calls it with. Beside that the two renders are the
    same, and both hand a model the name of each file a piece of a document comes from.
    """
    for state, document in (("folder sync off", off), ("folder sync on", on)):
        environment = mapping(mapping(mapping(document, "services"), OPEN_WEBUI_SERVICE), "environment")
        if environment.get(SOURCE_METADATA[0]) != SOURCE_METADATA[1]:
            failures.append(f"[{state}] {OPEN_WEBUI_SERVICE!r}: {SOURCE_METADATA[0]} is "
                            f"{environment.get(SOURCE_METADATA[0])!r}, expected {SOURCE_METADATA[1]!r}: a model is then "
                            "handed a piece of a document with the name of its knowledge base alone")
    services = mapping(off, "services")
    if FOLDER_SYNC_SERVICE in services:
        failures.append(f"[folder sync off] service {FOLDER_SYNC_SERVICE!r} is rendered although no folder is given")
    if network in mapping(off, "networks") or network in (mapping(services, OPEN_WEBUI_SERVICE).get("networks") or []):
        failures.append(f"[folder sync off] network {network!r} is declared or joined although no folder is given")
    for variable in FOLDER_SYNC_OPEN_WEBUI_VARIABLES:
        if variable in mapping(mapping(services, OPEN_WEBUI_SERVICE), "environment"):
            failures.append(f"[folder sync off] {OPEN_WEBUI_SERVICE!r}: {variable} is set although it is switched off")

    services = mapping(on, "services")
    sync = mapping(services, FOLDER_SYNC_SERVICE)
    if not sync:
        failures.append(f"[folder sync on] service {FOLDER_SYNC_SERVICE!r} is not rendered although a folder is given")
        return
    where = f"[folder sync on] {FOLDER_SYNC_SERVICE!r}"
    if sync.get("networks") != [network]:
        failures.append(f"{where}: joins {sync.get('networks')!r}, expected [{network!r}] alone")
    members = network_members(on).get(network, set())
    if members != {OPEN_WEBUI_SERVICE, FOLDER_SYNC_SERVICE}:
        failures.append(f"[folder sync on] network {network!r} carries {sorted(members)}, expected exactly "
                        f"{sorted({OPEN_WEBUI_SERVICE, FOLDER_SYNC_SERVICE})}")
    folders = values[FOLDER_SYNC_FOLDERS_VARIABLE]
    mounts = [f"{folder['host_path']}:/sources/{folder['name']}:ro" for folder in folders]
    if sync.get("volumes") != mounts:
        failures.append(f"{where}: mounts {sync.get('volumes')!r}, expected {mounts!r}, each read-only")
    if sync.get("user") != values["Artificial_Intelligence_Open_WebUI_folder_sync_user"]:
        failures.append(f"{where}: runs as {sync.get('user')!r}, not as the account given")
    environment = mapping(sync, "environment")
    for variable, expected in (
        ("OPEN_WEBUI_URL", "http://open_webui:8080"),
        ("OPEN_WEBUI_API_KEY", values["Artificial_Intelligence_Open_WebUI_folder_sync_API_key"]),
        ("OIKB_INTERVAL", interval),
    ):
        if environment.get(variable) != expected:
            failures.append(f"{where}: {variable} is {environment.get(variable)!r}, expected {expected!r}")
    knowledge_bases = {name: value for name, value in environment.items() if name.startswith("OIKB_KNOWLEDGE_BASE_ID")}
    given = {f"OIKB_KNOWLEDGE_BASE_ID_{index}": folder["knowledge_base_id"] for index, folder in enumerate(folders)}
    if knowledge_bases != given:
        failures.append(f"{where}: hands the daemon the knowledge bases {knowledge_bases!r}, expected {given!r}")
    command = sync.get("command")
    if any(single_dollar(text) for _, text in strings(command)):
        failures.append(f"{where}: its command carries a single '$', which Compose would interpolate")
    daemon_environment = {name: str(value).replace("$$", "$") for name, value in environment.items()}

    def interpolated(node):
        # What the daemon does to every string of its file once parsed: "${NAME}" becomes that variable's value.
        if isinstance(node, dict):
            return {key: interpolated(value) for key, value in node.items()}
        if isinstance(node, list):
            return [interpolated(value) for value in node]
        if isinstance(node, str):
            return re.sub(r"\$\{([^}]+)\}", lambda match: daemon_environment.get(match.group(1), match.group(0)), node)
        return node

    written = folder_sync_file(command)
    read = interpolated(written) if written is not None else None
    expected_file = {"sources": [{
        "name": folder["name"], "source": f"/sources/{folder['name']}", "kb-id": folder["knowledge_base_id"],
        "interval": interval, "filter": {"exclude": folder.get("exclude", [])},
    } for folder in folders]}
    if read != expected_file:
        failures.append(f"{where}: the daemon would sync {read!r}, expected {expected_file!r}")

    open_webui = mapping(mapping(services, OPEN_WEBUI_SERVICE), "environment")
    own = open_webui.get("OPENAI_API_KEY")
    private = values["Artificial_Intelligence_Open_WebUI_private_data_virtual_key"]
    for variable, expected in (
        ("OPENAI_API_BASE_URLS", f"{GATEWAY_BASE};{GATEWAY_BASE}"),
        ("OPENAI_API_KEYS", f"{own};{private}"),
        ("ENABLE_API_KEYS", "true"),
    ):
        if open_webui.get(variable) != expected:
            failures.append(f"[folder sync on] {OPEN_WEBUI_SERVICE!r}: {variable} is {open_webui.get(variable)!r}, "
                            f"expected {expected!r}")
    try:
        configs = json.loads(open_webui.get("OPENAI_API_CONFIGS") or "")
    except ValueError:
        configs = None
    expected_configs = {"1": {"model_ids": [f"{router}-private" for router in routers]}}
    if configs != expected_configs:
        failures.append(f"[folder sync on] {OPEN_WEBUI_SERVICE!r}: OPENAI_API_CONFIGS is "
                        f"{open_webui.get('OPENAI_API_CONFIGS')!r}, expected the second connection to list "
                        f"{json.dumps(expected_configs)}")

    rest = copy.deepcopy(on)
    rest_services = mapping(rest, "services")
    rest_services.pop(FOLDER_SYNC_SERVICE, None)
    mapping(rest, "networks").pop(network, None)
    open_webui_block = mapping(rest_services, OPEN_WEBUI_SERVICE)
    if open_webui_block:
        open_webui_block["networks"] = [name for name in open_webui_block.get("networks") or [] if name != network]
        for variable in FOLDER_SYNC_OPEN_WEBUI_VARIABLES:
            mapping(open_webui_block, "environment").pop(variable, None)
    for key in sorted(set(rest) | set(off), key=str):
        if rest.get(key) == off.get(key):
            continue
        if key == "services":
            for name in sorted(set(rest_services) | set(mapping(off, key))):
                if rest_services.get(name) != mapping(off, key).get(name):
                    failures.append(f"[folder sync on] service {name!r} differs from the render without it")
        else:
            failures.append(f"[folder sync on] {key!r} differs from the render without it, beyond its own")


OPEN_WEBUI_WIRING_ENVIRONMENT = {
    # The kinds of model Open WebUI is wired to besides its chat and embeddings: the variables of each that name the
    # gateway's address, those that carry Open WebUI's own key, the engine it is told to use, and the ones that name
    # the model, which have to be there with a value.
    "images": {
        "base": ("IMAGES_OPENAI_API_BASE_URL",), "key": ("IMAGES_OPENAI_API_KEY",),
        "fixed": (("ENABLE_IMAGE_GENERATION", "true"), ("IMAGE_GENERATION_ENGINE", "openai")),
        "named": ("IMAGE_GENERATION_MODEL", "IMAGE_SIZE"),
    },
    "image_edit": {
        "base": ("IMAGES_EDIT_OPENAI_API_BASE_URL",), "key": ("IMAGES_EDIT_OPENAI_API_KEY",),
        "fixed": (("ENABLE_IMAGE_EDIT", "true"), ("IMAGE_EDIT_ENGINE", "openai")),
        "named": ("IMAGE_EDIT_MODEL",),
    },
    "reranker": {
        "base": (), "key": ("RAG_EXTERNAL_RERANKER_API_KEY",),
        "fixed": (("RAG_RERANKING_ENGINE", "external"), ("RAG_EXTERNAL_RERANKER_URL", GATEWAY_BASE + "/rerank"),
                  ("ENABLE_RAG_HYBRID_SEARCH", "true")),
        "named": ("RAG_RERANKING_MODEL",),
    },
    "transcription": {
        "base": ("AUDIO_STT_OPENAI_API_BASE_URL",), "key": ("AUDIO_STT_OPENAI_API_KEY",),
        "fixed": (("AUDIO_STT_ENGINE", "openai"),), "named": ("AUDIO_STT_MODEL",),
    },
    "speech": {
        "base": ("AUDIO_TTS_OPENAI_API_BASE_URL",), "key": ("AUDIO_TTS_OPENAI_API_KEY",),
        "fixed": (("AUDIO_TTS_ENGINE", "openai"),), "named": ("AUDIO_TTS_MODEL", "AUDIO_TTS_VOICE"),
    },
}


def check_open_webui_environment(document, state, docling, searxng, reranker, failures,
                                 images=False, transcription=False, speech=False, image_edit=False):
    """Hold Open WebUI's environment to what it has to say to reach the stack.

    Every model call goes to the gateway with Open WebUI's own key, and the embeddings too: Open WebUI derives the
    embeddings' address and key from OpenAI's own address, not from the gateway's, so both are written out and have to
    match, and so are those of the images and of the audio, which derive from it the same way. The admin panel's
    settings outlast a restart, "ENABLE_PERSISTENT_CONFIG" written out so that no default of the image decides it; and
    the extraction, the web search, the reranker, the images and the audio are there when their service or model is,
    and only then.
    """
    environment = mapping(mapping(mapping(document, "services"), OPEN_WEBUI_SERVICE), "environment")
    where = f"[{state}] {OPEN_WEBUI_SERVICE!r}"
    wired = {"images": images, "image_edit": image_edit, "reranker": reranker, "transcription": transcription, "speech": speech}
    bases = ["OPENAI_API_BASE_URL", "RAG_OPENAI_API_BASE_URL"]
    keys = ["RAG_OPENAI_API_KEY"]
    for kind, parts in OPEN_WEBUI_WIRING_ENVIRONMENT.items():
        if wired[kind]:
            bases.extend(parts["base"])
            keys.extend(parts["key"])
    for variable in bases:
        if environment.get(variable) != GATEWAY_BASE:
            failures.append(f"{where}: {variable} is {environment.get(variable)!r}, expected {GATEWAY_BASE!r}")
    key = environment.get("OPENAI_API_KEY")
    if not key or any(environment.get(variable) != key for variable in keys):
        failures.append(f"{where}: {', '.join(keys)} must carry the same key as OPENAI_API_KEY, Open WebUI's own")
    if environment.get("ENABLE_PERSISTENT_CONFIG") != "true":
        failures.append(
            f"{where}: ENABLE_PERSISTENT_CONFIG must be written 'true', or the settings saved from the admin panel are "
            "lost at every restart"
        )
    expected = [
        (docling, "CONTENT_EXTRACTION_ENGINE", "docling"),
        (searxng, "ENABLE_WEB_SEARCH", "true"),
    ]
    for kind, parts in OPEN_WEBUI_WIRING_ENVIRONMENT.items():
        expected.extend((wired[kind], variable, value) for variable, value in parts["fixed"])
    for present, variable, value in expected:
        if present and environment.get(variable) != value:
            failures.append(f"{where}: {variable} is {environment.get(variable)!r}, expected {value!r}")
        elif not present and variable in environment:
            failures.append(f"{where}: {variable} is set although what it names is not deployed")
    for kind, parts in OPEN_WEBUI_WIRING_ENVIRONMENT.items():
        for variable in (*parts["base"], *parts["key"], *parts["named"]):
            value = environment.get(variable)
            if wired[kind] and not (isinstance(value, str) and value):
                failures.append(f"{where}: {variable} is {value!r}: {kind} is wired and names nothing to call")
            elif not wired[kind] and variable in environment:
                failures.append(f"{where}: {variable} is set although {kind} is not wired")


def check_agent_workspace(named, host, disabled, volumes, path, failures):
    """Hold the Claude Code agent's three shapes to what each one promises about its volumes.

    `volumes` is (workspace volume, home volume), the names "defaults/main.yml" gives them, and `path`
    the host path the `host` render was given. Default: "/workspace" is the named volume and both
    volumes are declared. Host path: "/workspace" is that bind mount, the workspace volume is NOT
    declared -- a declared volume nothing mounts is the residue of a condition that did not follow its
    toggle -- and the home volume still is. Disabled: no service and no volume of the agent at all.
    "check_conventions" already refuses a mount of a volume nobody declared; it cannot see the reverse.
    """
    workspace_volume, home_volume = volumes
    for state, document, mount, declared in (
        ("agent workspace: default", named, f"{workspace_volume}:/workspace:rw", {workspace_volume, home_volume}),
        ("agent workspace: host path", host, f"{path}:/workspace:rw", {home_volume}),
    ):
        agent = mapping(mapping(document, "services"), CLAUDE_CODE_SERVICE)
        if not agent:
            failures.append(f"[{state}] service {CLAUDE_CODE_SERVICE!r} is not rendered: its workspace cannot be judged")
            continue
        mounts = [volume for volume in agent.get("volumes") or [] if ":/workspace" in str(volume)]
        if mounts != [mount]:
            failures.append(f"[{state}] the agent's /workspace mount is {mounts!r}, expected [{mount!r}]")
        present = {volume for volume in (workspace_volume, home_volume) if volume in mapping(document, "volumes")}
        if present != declared:
            failures.append(
                f"[{state}] the agent's volumes declared are {sorted(present)}, expected {sorted(declared)}"
            )
    if CLAUDE_CODE_SERVICE in mapping(disabled, "services"):
        failures.append(f"[agent disabled] service {CLAUDE_CODE_SERVICE!r} is still rendered")
    leftover = [volume for volume in volumes if volume in mapping(disabled, "volumes")]
    if leftover:
        failures.append(f"[agent disabled] its volumes {leftover} are still declared")


def agent_environment(document):
    """The environment of the Claude Code agent's service, empty when it has none or the service is absent."""
    return mapping(mapping(mapping(document, "services"), CLAUDE_CODE_SERVICE), "environment")


def check_agent_models(document, state, expected, failures):
    """Hold every model variable of the agent's environment to carrying the agent's alias, as `expected`.

    `expected` is what the parsed document holds, so a "$" is doubled in it, as for the token. The agent
    must be rendered at all, or nothing would be judged and the check would pass on an empty environment.
    """
    if CLAUDE_CODE_SERVICE not in mapping(document, "services"):
        failures.append(f"[{state}] service {CLAUDE_CODE_SERVICE!r} is not rendered: its model variables cannot be judged")
        return
    environment = agent_environment(document)
    for key in CLAUDE_CODE_MODEL_ENVIRONMENT:
        if key not in environment:
            failures.append(
                f"[{state}] {key} is missing from the agent's environment: Claude Code would send requests "
                "under a model name the agent's key does not allow (#287)"
            )
        elif environment[key] != expected:
            failures.append(
                f"[{state}] {key} is {environment[key]!r} in the agent's environment, expected the alias {expected!r} (#287)"
            )


def check_agent_auto_mode_model(document, state, expected, failures):
    """Hold the agent's environment to naming, as `expected`, the router auto mode asks whether an action may run.

    Without the variable, auto mode asks the Sonnet variable, which holds the alias. `expected` is what the parsed
    document holds, a "$" doubled, as for the alias. The server review stays off beside it, or that router is only
    asked once Claude Code has given up on a review the gateway never returns.
    """
    if CLAUDE_CODE_SERVICE not in mapping(document, "services"):
        failures.append(f"[{state}] service {CLAUDE_CODE_SERVICE!r} is not rendered: its auto mode model cannot be judged")
        return
    value = agent_environment(document).get(CLAUDE_CODE_AUTO_MODE_MODEL_ENVIRONMENT)
    if value is None:
        failures.append(
            f"[{state}] {CLAUDE_CODE_AUTO_MODE_MODEL_ENVIRONMENT} is missing from the agent's environment: auto mode "
            "would ask the alias, whose cascade can outlast the 60 s Claude Code waits before refusing the action"
        )
    elif value != expected:
        failures.append(
            f"[{state}] {CLAUDE_CODE_AUTO_MODE_MODEL_ENVIRONMENT} is {value!r} in the agent's environment, "
            f"expected {CLAUDE_CODE_AUTO_MODE_MODEL_VARIABLE}, {expected!r}"
        )
    key, wanted = CLAUDE_CODE_AUTO_MODE_SERVER_ENVIRONMENT
    if agent_environment(document).get(key) != wanted:
        failures.append(
            f"[{state}] {key} is {agent_environment(document).get(key)!r} in the agent's environment, expected "
            f"{wanted!r}: Claude Code would first ask for a review no model behind the gateway gives, and hold the "
            "first action it judges on a notice until someone answers it"
        )


def check_token_arrives(document, state, expected, failures):
    """Hold the agent's environment to carrying its GitHub token, as `expected`, in both of its variables.

    `expected` is what the parsed document holds, which is what the template wrote: for a value carrying
    a "$", the value with every "$" doubled, since the file is read once more by Compose. It also stands
    alone for the "$" render, where a token the template had stopped writing would leave no line to judge.
    """
    environment = agent_environment(document)
    for key in CLAUDE_CODE_TOKEN_ENVIRONMENT:
        if key not in environment:
            failures.append(
                f"[{state}] {key} is missing from the agent's environment, although a GitHub token was given"
            )
        elif environment[key] != expected:
            failures.append(f"[{state}] {key} is {environment[key]!r} in the agent's environment, expected {expected!r}")


def check_agent_token(without, with_token, token, failures):
    """Hold the agent's GitHub token to being optional: written when it is given, and only then.

    The two documents are the agent rendered without the token and with it. Without it, neither variable
    may be in the container: a deployment with no token to give puts no GitHub token there, and a value
    left behind -- "False" is what the "replace" filter makes of the default -- is a token that is not
    one. With it, both carry it (see "check_token_arrives"), and giving it changes nothing else.
    Both have to render the service at all, or the rest would judge nothing.
    """
    for state, document in (("token unset", without), ("token set", with_token)):
        if CLAUDE_CODE_SERVICE not in mapping(document, "services"):
            failures.append(f"[{state}] service {CLAUDE_CODE_SERVICE!r} is not rendered: its token cannot be judged")
            return
    written = [key for key in CLAUDE_CODE_TOKEN_ENVIRONMENT if key in agent_environment(without)]
    if written:
        failures.append(
            f"[token unset] the agent's environment carries {written} although no GitHub token was given -- "
            "it is optional, and the variables are written only when it is a string"
        )
    check_token_arrives(with_token, "token set", token, failures)
    expected = copy.deepcopy(with_token)
    for key in CLAUDE_CODE_TOKEN_ENVIRONMENT:
        agent_environment(expected).pop(key, None)
    if expected != without:
        failures.append("giving the agent's GitHub token changed more than its two variables: it must change nothing else")


def check_volume_name_defaults(defaults, failures):
    """Refuse a default volume name that starts with the stack's name.

    Compose and Swarm prefix every volume with the stack's name themselves, so a default written
    "<stack name>_PostgreSQL_data" is deployed as "<stack name>_<stack name>_PostgreSQL_data". Renaming a
    volume later is a data migration, which is why the doubled name is caught here and not after the first
    deployment. The render cannot see it: the doubled name is a perfectly valid volume key.
    """
    stack = defaults.get("Artificial_Intelligence_Docker_stack_name")
    for name, value in defaults.items():
        if not name.endswith("_Docker_volume_name") or not isinstance(value, str):
            continue
        if isinstance(stack, str) and stack and value.startswith(stack + "_"):
            failures.append(
                f"{name} defaults to a name starting with the stack's own name: Compose and Swarm prefix it "
                "again, so it would be deployed with the prefix twice"
            )


def check_agent_token_default(defaults, failures):
    """Hold the agent's GitHub token to defaulting to exactly "false", the role's idiom for "not set".

    Neither render above can see it go: a default that is deleted, or left as a commented-out mandatory
    line, is read by "load_defaults" as an empty value and "is string" is false of it, so the agent renders
    without its token and every check passes. Ansible does not: it raises on "is string" of an undefined
    variable (measured on ansible-core 2.21.4), and the role stops for every caller that leaves the token
    out. Any other default is wrong the other way -- an empty string is refused by the role's own assert,
    and a string is a token committed to the repository. The message names the type, never the value.
    """
    name = CLAUDE_CODE_GITHUB_TOKEN_VARIABLE
    if name not in defaults:
        failures.append(
            f"{name} has no default in defaults/main.yml: it is optional (#245), and a caller who leaves it out "
            "would make Ansible raise on an undefined variable, which this check's lenient render does not show"
        )
    elif defaults[name] is not False:
        failures.append(
            f"{name} defaults to a value of type {type(defaults[name]).__name__}, and must default to false: "
            "that is how the role says 'not set' (#245), and the template and the role's assert both read it that way"
        )


def check_key_allow_list_default(defaults, name, known, required, failures, reference, unknown_effect, missing_effect):
    """Hold the default of a key's allow-list to names the template serves, and to holding the ones it must.

    Such a list is the "models" of a key, which no render reads: a name missing from it is one the key cannot
    call, which the gateway refuses the way it refuses a name that does not exist, so nothing says it was
    forgotten, and a name in it that nothing serves is one the key lets its holder ask for and nobody meant.
    `known` is every name the list may hold, `required` the ones its default must, and `reference` a trailer for the
    shape message."""
    value = defaults.get(name)
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        failures.append(
            f"{name} must default to a list of strings, the key's allow-list{reference}, not "
            f"{type(value).__name__ if name in defaults else 'nothing: it has no default'}"
        )
        return
    unknown = sorted(set(value) - known)
    missing = sorted(required - set(value))
    if unknown:
        failures.append(f"{name} lists {', '.join(map(repr, unknown))}, which {unknown_effect}")
    if missing:
        failures.append(f"{name} leaves out {', '.join(map(repr, missing))}: {missing_effect}")
    if len(set(value)) != len(value):
        failures.append(f"{name} lists a name twice")


def check_agent_additional_models_default(defaults, failures):
    """Hold the agent's additional models to being the template's routers, the alias it asks for left out.

    The list is the allow-list of the agent's key (#307). The routers are LITELLM_ROUTERS, under their public
    names, which the LiteLLM render is already held to serving; the alias is left out because the key carries
    it from its own variable.
    """
    routers = {LITELLM_ROUTER_PUBLIC_NAMES[router] for router in LITELLM_ROUTERS}
    check_key_allow_list_default(
        defaults, CLAUDE_CODE_ADDITIONAL_MODELS_VARIABLE, routers, routers - {defaults.get(CLAUDE_CODE_MODEL_VARIABLE)},
        failures, " (#307)",
        unknown_effect="is no router of LiteLLM_config.yaml.j2: the key would let the agent ask for a name nobody meant "
                       "it to (#307)",
        missing_effect="the agent could not be told to use it, and the gateway would only say that the key does not "
                       "allow it (#307)",
    )
    # The models of a router kept apart in "LLM" are paid from a credit that a Claude plan includes and that does not
    # cover Claude Code: the agent's defaults never name that router, though a caller paying for the API may.
    paid = {LITELLM_ROUTER_PUBLIC_NAMES[router] for router, (_, group) in LITELLM_KEPT_APART_ROUTERS.items() if not group}
    additional = defaults.get(CLAUDE_CODE_ADDITIONAL_MODELS_VARIABLE)
    named = [(CLAUDE_CODE_MODEL_VARIABLE, defaults.get(CLAUDE_CODE_MODEL_VARIABLE))] + [
        (CLAUDE_CODE_ADDITIONAL_MODELS_VARIABLE, name) for name in (additional if isinstance(additional, list) else [])]
    for variable, name in named:
        if name in paid:
            failures.append(
                f"{variable} names {name!r} by default: the credit a Claude plan includes for its models does not "
                "cover Claude Code, so the agent is never given that router by default"
            )


def check_agent_auto_mode_model_default(defaults, failures):
    """Hold the router auto mode asks by default to one of the routers the agent may be given.

    The role writes it into the container and adds it to the key's allow-list, so a name that nothing serves is an
    answer auto mode never gets, and every action it asks about is refused. The router paid from a credit is no
    such router: that credit does not cover Claude Code.
    """
    routers = {LITELLM_ROUTER_PUBLIC_NAMES[router] for router in LITELLM_ROUTERS}
    if CLAUDE_CODE_AUTO_MODE_MODEL_VARIABLE not in defaults:
        failures.append(f"{CLAUDE_CODE_AUTO_MODE_MODEL_VARIABLE} has no default: the container would carry no router")
        return
    value = defaults[CLAUDE_CODE_AUTO_MODE_MODEL_VARIABLE]
    if not isinstance(value, str) or value not in routers:
        failures.append(
            f"{CLAUDE_CODE_AUTO_MODE_MODEL_VARIABLE} defaults to {value!r}, which is none of the routers the agent may "
            f"be given ({', '.join(sorted(routers))}): auto mode would get no answer and refuse every action it asks about"
        )


def check_librechat_gateway_key_models_default(defaults, failures, variable=LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE,
                                               images_required=True):
    """Hold the models of a chat interface's gateway key to the template's access groups and routers.

    A LibreChat account's and Open WebUI's: each lists what LiteLLM answers for its key, so the list is also its
    menu: the group of the text models, and the routers that group does not hold, since a router is in no group. The
    router of the agent is left out of what the default must hold, and may be named. The image router and its group
    are held by the default of a key whose holder calls them whatever else it is given (LibreChat's account); Open
    WebUI's key gets them from the role when its image model is set, and may list them all the same."""
    routers = {LITELLM_ROUTER_PUBLIC_NAMES[router] for router in LITELLM_ROUTERS}
    groups = set(LITELLM_ACCESS_GROUPS.values()) | {"LLM", LITELLM_AGENT_GROUP} | set(LITELLM_DATA_GROUP_NAMES)
    # The models kept apart in a group of their own are a group and a router of the template. They are kept apart from
    # the other cascades and from "LLM", not from the clients: every client is wired to every kind of model the gateway
    # serves that it can use, so the default holds the router and its group. A router kept apart whose models are in
    # "LLM" is a text router the default holds like the others.
    kept_apart = set(LITELLM_KEPT_APART_GROUP_NAMES) | {
        LITELLM_ROUTER_PUBLIC_NAMES[router] for router, (_, group) in LITELLM_KEPT_APART_ROUTERS.items() if group}
    text_apart = {LITELLM_ROUTER_PUBLIC_NAMES[router]
                  for router, (_, group) in LITELLM_KEPT_APART_ROUTERS.items() if not group}
    # The image router and its group: the image tool of LibreChat calls the router with the account's own key, and a key
    # that holds the router alone would have every fallback past its head skipped, LiteLLM checking the key before each.
    images = {LITELLM_ROUTER_PUBLIC_NAMES["image"], LITELLM_ACCESS_GROUPS["image_generation"]}
    check_key_allow_list_default(
        defaults, variable, routers | groups | kept_apart | text_apart | images,
        {"LLM"} | (routers - {LITELLM_ROUTER_PUBLIC_NAMES["code-agent"]}) | text_apart | kept_apart
        | (images if images_required else set()),
        failures, "",
        unknown_effect="is neither an access group nor a router of LiteLLM_config.yaml.j2: the key would list a name "
                       "that nothing serves",
        missing_effect="a client could not pick it, and LiteLLM would only say that its key does not allow it; a router "
                       "is named with the group of its members, since LiteLLM checks the key before each fallback and a "
                       "key that held the router alone would have every member past its head skipped",
    )


LIBRECHAT_VOICE_KEY_MODELS_VARIABLE = "Artificial_Intelligence_LibreChat_voice_key_models"
LIBRECHAT_SPEECH_KEY_ENVIRONMENT = "GATEWAY_SPEECH_API_KEY"
LIBRECHAT_CONFIG_FILE = ROLE / "files" / "librechat" / "librechat.yaml"


def check_librechat_voice_key_models_default(defaults, failures):
    """Hold the one key of LibreChat's speech to the routers of transcription and speech and the groups of their members.

    LibreChat reads that key from its server configuration, so every account speaks and listens under it and the
    gateway cannot tell them apart: what limits the damage of sharing it is that it reaches nothing but speech. The
    groups are named with the routers, since LiteLLM checks the key before each fallback and a key that held a router
    alone would have every member past its head skipped."""
    names = {LITELLM_ROUTER_PUBLIC_NAMES["stt"], LITELLM_ROUTER_PUBLIC_NAMES["tts"],
             LITELLM_ACCESS_GROUPS["audio_transcription"], LITELLM_ACCESS_GROUPS["audio_speech"]}
    check_key_allow_list_default(
        defaults, LIBRECHAT_VOICE_KEY_MODELS_VARIABLE, names, names, failures, "",
        unknown_effect="is neither the router of transcription or of speech nor the group of its members: the key is "
                       "shared by every account, and what else it reached would be reached by all of them",
        missing_effect="LibreChat's speech could not use it, or would have its fallbacks skipped, and LiteLLM would only "
                       "say that its key does not allow it",
    )


def check_librechat_speech(config, document, state, failures):
    """Hold the speech block of "librechat.yaml" to the gateway, the key and the routers it is wired to.

    `config` is the parsed file and `document` the rendered compose file. LibreChat's "url" under "openai" is the whole
    route and not a base, and it refuses a destination on a private network unless "host:port" is in the
    "allowedAddresses" of the section; the key is a reference to the variable the template writes into LibreChat's
    environment; the models are the routers, which are the names the gateway serves for transcription and speech."""
    where = f"[{state}] librechat.yaml speech"
    speech = mapping(config, "speech")
    environment = mapping(mapping(mapping(document, "services"), "librechat"), "environment")
    reference = "${" + LIBRECHAT_SPEECH_KEY_ENVIRONMENT + "}"
    if LIBRECHAT_SPEECH_KEY_ENVIRONMENT not in environment:
        failures.append(f"{where}: LibreChat's environment carries no {LIBRECHAT_SPEECH_KEY_ENVIRONMENT}")
    for direction, route, router in (("stt", "/audio/transcriptions", "stt"), ("tts", "/audio/speech", "tts")):
        section = mapping(speech, direction)
        provider = mapping(section, "openai")
        if provider.get("url") != GATEWAY_BASE + route:
            failures.append(f"{where}.{direction}: url is {provider.get('url')!r}, expected {GATEWAY_BASE + route!r}")
        if provider.get("apiKey") != reference:
            failures.append(f"{where}.{direction}: apiKey is {provider.get('apiKey')!r}, expected {reference!r}")
        if provider.get("model") != LITELLM_ROUTER_PUBLIC_NAMES[router]:
            failures.append(
                f"{where}.{direction}: model is {provider.get('model')!r}, expected {LITELLM_ROUTER_PUBLIC_NAMES[router]!r}")
        if "litellm:4000" not in (section.get("allowedAddresses") or []):
            failures.append(
                f"{where}.{direction}: allowedAddresses does not hold 'litellm:4000', which LibreChat refuses to reach "
                "as a private address")
        other = [name for name in ("azureOpenAI", "elevenlabs", "localai") if name in section]
        if other:
            failures.append(f"{where}.{direction}: {', '.join(other)} is set beside openai, and LibreChat fails "
                            "every request when more than one provider is")
    voices = mapping(mapping(speech, "tts"), "openai").get("voices")
    if not isinstance(voices, list) or not voices or not all(isinstance(voice, str) and voice for voice in voices):
        failures.append(f"{where}.tts: voices must be a non-empty list of names, which LibreChat requires and checks "
                        "a request against")


OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE = "Artificial_Intelligence_Open_WebUI_embedding_model"
OPEN_WEBUI_RERANKING_MODEL_VARIABLE = "Artificial_Intelligence_Open_WebUI_reranking_model"
OPEN_WEBUI_IMAGE_MODEL_VARIABLE = "Artificial_Intelligence_Open_WebUI_image_model"
OPEN_WEBUI_IMAGE_EDIT_MODEL_VARIABLE = "Artificial_Intelligence_Open_WebUI_image_edit_model"
OPEN_WEBUI_TRANSCRIPTION_MODEL_VARIABLE = "Artificial_Intelligence_Open_WebUI_transcription_model"
OPEN_WEBUI_SPEECH_MODEL_VARIABLE = "Artificial_Intelligence_Open_WebUI_speech_model"
OPEN_WEBUI_GATEWAY_KEY_MODELS_VARIABLE = "Artificial_Intelligence_Open_WebUI_gateway_key_models"
# The model each kind Open WebUI is wired to defaults to: (variable, the mode of an entry that serves it, whether what
# it is sent is private, the router that may stand for an entry or None, whether "false" leaves the kind unwired).
# What a document and a recording hold is private until shown otherwise; the prompt of an image is not a document, and
# the router of images takes both data groups, and so does the router of edits, which holds a prompt and a picture.
OPEN_WEBUI_MODEL_DEFAULTS = (
    (OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE, "embedding", True, None, False),
    (OPEN_WEBUI_RERANKING_MODEL_VARIABLE, "rerank", True, None, True),
    (OPEN_WEBUI_TRANSCRIPTION_MODEL_VARIABLE, "audio_transcription", True, None, True),
    (OPEN_WEBUI_SPEECH_MODEL_VARIABLE, "audio_speech", True, "tts", True),
    (OPEN_WEBUI_IMAGE_MODEL_VARIABLE, "image_generation", False, "image", True),
    (OPEN_WEBUI_IMAGE_EDIT_MODEL_VARIABLE, "image_edit", False, "image_edit", True),
)


def check_open_webui_model_defaults(defaults, entries, failures, cascades=None):
    """Hold the default model of each kind Open WebUI is wired to to an entry of the model list that serves that mode,
    and, where it is sent what people upload or say, to "Private-Data".

    `entries` is the model list rendered with every key given, and `cascades` the cascades as the template writes them
    for every key ({router short id: [members]}). Open WebUI sends its embedding model and its reranker the documents
    people upload and its transcription model their recordings, which are private until shown otherwise: an entry of a
    provider that may train on them, or that the gateway does not list, would take them there, or fail every upload,
    with no render showing it. Where a router may stand for the entry (the speech of Open WebUI's answers goes through
    "Auto-TTS" so that a request limit does not end it), what counts is every member of its cascade: one that is not
    in "Private-Data" would be where a fallback sends the text. A caller may name another.
    """
    by_name = {entry.get("model_name"): entry for entry in entries if isinstance(entry, dict)}
    for variable, mode, private, router, optional in OPEN_WEBUI_MODEL_DEFAULTS:
        value = defaults.get(variable)
        if optional and value is False:
            continue
        if router is not None and value == LITELLM_ROUTER_PUBLIC_NAMES[router]:
            if not private:
                continue
            members = (cascades or {}).get(router)
            if not members:
                failures.append(
                    f"{variable} defaults to {value!r}, a router whose cascade the template does not write: its "
                    "members cannot be held to 'Private-Data'"
                )
                continue
            for member in members:
                info = mapping(by_name.get(member) or {}, "model_info")
                if info.get("mode") != mode or LITELLM_DATA_PRIVATE not in (info.get("access_groups") or []):
                    failures.append(
                        f"{variable} defaults to the router {value!r}, whose member {member!r} is not a {mode!r} entry "
                        f"in {LITELLM_DATA_PRIVATE!r}: what Open WebUI sends would be handed to it on a fallback"
                    )
            continue
        info = mapping(by_name.get(value) or {}, "model_info")
        if not info:
            failures.append(f"{variable} defaults to {value!r}, which is no entry of LiteLLM_config.yaml.j2")
        elif info.get("mode") != mode:
            failures.append(f"{variable} defaults to {value!r}, whose mode is {info.get('mode')!r}, not {mode!r}")
        elif private and LITELLM_DATA_PRIVATE not in (info.get("access_groups") or []):
            failures.append(
                f"{variable} defaults to {value!r}, which is not in {LITELLM_DATA_PRIVATE!r}: Open WebUI sends it what "
                "people upload or say"
            )


OPEN_WEBUI_KEY_TASK_NAME = "Register Open WebUI's LiteLLM virtual key"
# What the key's models carry for each kind Open WebUI is wired to by a router: the variable that names the model, and the
# access group its members are in, which the key holds with it since LiteLLM checks the key before each fallback.
OPEN_WEBUI_KEY_ROUTER_GROUPS = (
    (OPEN_WEBUI_IMAGE_MODEL_VARIABLE, "Images"),
    (OPEN_WEBUI_IMAGE_EDIT_MODEL_VARIABLE, "Image-Edit"),
    (OPEN_WEBUI_SPEECH_MODEL_VARIABLE, "TTS"),
)
OPEN_WEBUI_KEY_MODEL_VARIABLES = (
    OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE, OPEN_WEBUI_RERANKING_MODEL_VARIABLE, OPEN_WEBUI_TRANSCRIPTION_MODEL_VARIABLE,
)


def check_open_webui_key_expression(expression, failures):
    """Hold the models Open WebUI's virtual key is registered with to what Open WebUI is wired to.

    `expression` is the template of "Artificial_Intelligence_gateway_key_models" in the task that registers the key. A
    model the key does not hold is a call LiteLLM refuses with nothing wrong in the render, so each wired model's variable
    is in it, and for a router its access group too, beside the variable and under the same condition on it.
    """
    if not isinstance(expression, str):
        failures.append(f"the task {OPEN_WEBUI_KEY_TASK_NAME!r} has no models expression to hold the key to")
        return
    for variable in OPEN_WEBUI_KEY_MODEL_VARIABLES:
        if variable not in expression:
            failures.append(f"Open WebUI's key is registered without {variable}: what it is wired to would be refused")
    for variable, group in OPEN_WEBUI_KEY_ROUTER_GROUPS:
        if variable not in expression:
            failures.append(f"Open WebUI's key is registered without {variable}: what it is wired to would be refused")
        elif f"'{group}'" not in expression:
            failures.append(f"Open WebUI's key holds {variable} without the {group!r} group of its members: every "
                            "fallback past the head of the router would be skipped")


def open_webui_key_expression():
    """The models expression of the task that registers Open WebUI's key, read from tasks/main.yml, or None."""
    try:
        tasks = yaml.safe_load((ROLE / "tasks" / "main.yml").read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None
    for task in tasks or []:
        if isinstance(task, dict) and task.get("name") == OPEN_WEBUI_KEY_TASK_NAME:
            return mapping(task, "vars").get("Artificial_Intelligence_gateway_key_models")
    return None


_KEY_EXPRESSION_FULL = (
    "{{ (a + [Artificial_Intelligence_Open_WebUI_embedding_model] + [Artificial_Intelligence_Open_WebUI_reranking_model] "
    "+ [Artificial_Intelligence_Open_WebUI_image_model, 'Images'] + [Artificial_Intelligence_Open_WebUI_image_edit_model, 'Image-Edit'] "
    "+ [Artificial_Intelligence_Open_WebUI_transcription_model] + [Artificial_Intelligence_Open_WebUI_speech_model, 'TTS']) }}"
)
# (what it is, the expression, a fragment every run must report -- None when it must pass)
OPEN_WEBUI_KEY_EXPRESSION_CASES = [
    ("every wired model and group held", _KEY_EXPRESSION_FULL, None),
    ("image editing forgotten",
     _KEY_EXPRESSION_FULL.replace("Artificial_Intelligence_Open_WebUI_image_edit_model", "x"),
     f"registered without {OPEN_WEBUI_IMAGE_EDIT_MODEL_VARIABLE}"),
    ("image editing held without its group", _KEY_EXPRESSION_FULL.replace("'Image-Edit'", "'Images'"),
     "without the 'Image-Edit' group"),
    ("images held without their group", _KEY_EXPRESSION_FULL.replace("'Images'", "'Image-Edit'"),
     "without the 'Images' group"),
    ("no expression", None, "has no models expression"),
]


def dollar_sample(name, quotes=True):
    """A value for `name` carrying every character that has cost a secret something here.

    "$" alone, "${" -- the form that makes Compose refuse the whole file rather than empty the value --
    "$$" which must survive as two, the "/", "@" and "#" a generated password is made of, and unless
    `quotes` is false, QUOTE_SAMPLE. A host path -- a variable whose name ends in "_directory" or
    "_path", as every one of this role's does -- is given the shape of one, so that the render stays a
    stack a deployer would accept. It ends in a "$", which Swarm refuses single where Compose keeps it.

    It starts with its MARKER, the variable's own name then "@Ab": that is how "check_intact" finds
    the value again in the parsed result, and how a finding is traced back to where it came from. The
    "@" is what a percent-encoding turns into "%40", so an encoded copy is not taken for an altered one.
    """
    short = name.replace("Artificial_Intelligence_", "")
    tail = QUOTE_SAMPLE if quotes else ""
    if name.endswith(("_directory", "_path")):
        return f"/srv/{short}@Ab$cd${{HOME}}$$e@f#g{tail}$"
    return f"{short}@Ab$cd${{HOME}}$$e/f@g#h{tail}$"


def marker(sample):
    """The part of a "dollar_sample" that names it: everything before its first "$"."""
    return sample.split("$", 1)[0]


def template_reads(defaults):
    """Every variable the compose template reads, whether or not "defaults/main.yml" defines it.

    The environment carries "to_json" here too: finding the variables compiles the template, and
    Jinja2 refuses a filter it does not know at compile time.
    """
    environment = template_environment(loader=FileSystemLoader(str(ROLE / "templates")))
    name = f"{defaults['Artificial_Intelligence_Docker_compose_file_name']}.j2"
    return meta.find_undeclared_variables(environment.parse(environment.loader.get_source(environment, name)[0]))


def dollar_variables(read, defaults, free_form):
    """Which of the variables in `read` the "$" render gives a "$" to.

    Two of the three sources are DERIVED, so that they cover the next service without this file
    being edited:

    * every variable "defaults/main.yml" does not define. A convention of this role -- no default
      for a secret, since a default password is a published one -- is what makes that set the
      secrets plus the host paths the role cannot presuppose;
    * every variable it defines as empty, "" or a bare "key:" -- an optional value left for the
      caller to fill, as the retired GitHub Models key is. The first version of this render took
      only the undefined ones, so that key was rendered empty and the "replace" on its line could be
      deleted with the check staying green. An empty default says "a caller value goes here" as
      plainly as a missing one does;
    * and every variable `free_form` names, since a real default says nothing about grammar.

    A default of "false" is deliberately none of these: it is the role's "not set", but it is also
    how a toggle is written, and giving "Artificial_Intelligence_Claude_code_enabled" a
    string would turn a switch into a password. A free-form value defaulting to "false" goes in the
    list by hand. It takes its arguments rather than reading the constants so that "--selftest" can
    hold it to each of those rules.
    """
    empty = {variable for variable in read & set(defaults) if defaults[variable] in ("", None)}
    return (read - set(defaults)) | empty | (set(free_form) & read)


def dollar_samples(defaults, failures, without_quotes=QUOTES_LEFT_TO_OTHER_PULL_REQUESTS):
    """The value every variable "dollar_variables" selects is given, by variable name.

    Those `without_quotes` names get no QUOTE_SAMPLE -- see QUOTES_LEFT_TO_OTHER_PULL_REQUESTS.
    The Claude Code agent's optional GitHub token is among the values given a "$" (it is in
    "FREE_FORM_WITH_A_DEFAULT"): without it the block that writes the token would not be rendered
    here at all.
    """
    read = template_reads(defaults)
    for variable in FREE_FORM_WITH_A_DEFAULT:
        if variable not in read:
            failures.append(
                f"FREE_FORM_WITH_A_DEFAULT names {variable!r}, which the template does not read: "
                "rename or remove the entry, or the '$' render silently stops covering what it meant to"
            )
    return {
        variable: dollar_sample(variable, quotes=variable not in without_quotes)
        for variable in sorted(dollar_variables(read, defaults, FREE_FORM_WITH_A_DEFAULT))
    }


def dollar_context(defaults, failures, without_quotes=QUOTES_LEFT_TO_OTHER_PULL_REQUESTS):
    """The render context in which every value "dollar_variables" selects carries a "$" and quotes.

    The Claude Code agent is switched on, and so are Open WebUI, SearXNG and Docling with every option, so that their
    blocks are rendered too; the labels of a reverse proxy, a mapping that "dollar_variables" cannot give a "$", carry
    one in a value of their own (see "label_samples").
    """
    return {**defaults, **CLAUDE_CODE_ENABLED, **FEATURES_ENABLED, **FOLDER_SYNC_SWITCHES,
            **dollar_samples(defaults, failures, without_quotes), **label_samples()[0], **folder_samples()[0]}


def label_samples():
    """The labels of each reverse proxy, a mapping no default makes a "dollar_sample" of, given one in a value, and each
    list of LIST_VARIABLES given one as its item.

    Returns (the render values, by variable: one label, or one item, holding the sample) and (the samples
    "check_intact" follows, by variable). A label is written "name=value" and an item may be joined to others, so the
    sample arrives inside a longer string, which is how "check_intact" reads every value: by its marker.
    """
    values = {variable: {"selftest.label": dollar_sample(variable)} for variable in REVERSE_PROXY_LABELS_VARIABLES}
    values.update({variable: [dollar_sample(variable)] for variable in LIST_VARIABLES})
    samples = {variable: dollar_sample(variable) for variable in (*REVERSE_PROXY_LABELS_VARIABLES, *LIST_VARIABLES)}
    return values, samples


def folder_samples():
    """The folders of the folder sync, a list of mappings no default makes a "dollar_sample" of, given one.

    Returns (the render values: one folder whose path and knowledge base each hold a sample) and (the samples
    "check_intact" follows, by the name of what holds them). The name is held by the role to letters, digits, "-" and
    "_", so it is given none; the patterns reach the daemon as JSON inside its file, which "check_folder_sync" reads
    back, so they are not followed here.
    """
    samples = {f"{FOLDER_SYNC_FOLDERS_VARIABLE}[0].{key}": dollar_sample(f"{FOLDER_SYNC_FOLDERS_VARIABLE}_{key}")
               for key in ("host_path", "knowledge_base_id")}
    folder = {"name": "selftest", **{key.rsplit(".", 1)[1]: sample for key, sample in samples.items()}}
    return {FOLDER_SYNC_FOLDERS_VARIABLE: [folder]}, samples


def strings(node, path=""):
    """Every string of a parsed document, with where it sits: "services.redis.command[2]"."""
    if isinstance(node, dict):
        for key, value in node.items():
            where = f"{path}.{key}" if path else str(key)
            if isinstance(key, str):
                yield f"{where} (the key itself)", key
            yield from strings(value, where)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from strings(value, f"{path}[{index}]")
    elif isinstance(node, str):
        yield path, node


def single_dollar(text):
    """Whether Compose would read a "$" in `text` as the start of an interpolation.

    Compose reads "$$" as one literal "$", left to right, so what is left once every pair is gone is
    what it interpolates: "$$" is clean, "$$$" is not.
    """
    return "$" in text.replace("$$", "")


# What a finding tells the reader to write instead: the form every caller value takes in the template.
RECOMMENDED_FORM = "{{ variable | replace('$', '$$') | to_json(ensure_ascii=False) }}, with no quotes around it"


def check_dollars(document, state, failures, left_elsewhere):
    """Refuse every string of `document` in which Compose would interpolate a "$".

    It is a function taking its exemptions as an argument rather than reading the constant, so that
    "--selftest" can feed it both a document it must refuse and an exemption it must call stale.
    """
    single = {where for where, text in strings(document) if single_dollar(text)}
    for where in sorted(single - set(left_elsewhere)):
        failures.append(
            f"[{state}] {where}: carries a single '$', which Compose would interpolate -- write the "
            f"value with {RECOMMENDED_FORM}"
        )
    for where, owner in sorted(left_elsewhere.items()):
        if where not in single:
            failures.append(
                f"{where} is left to {owner.split(',')[0]} in DOLLAR_LEFT_TO_OTHER_PULL_REQUESTS, and carries "
                "no single '$' any more: remove the entry, it would now hide a regression"
            )



def check_intact(document, state, failures, samples, left_elsewhere):
    """Refuse every string of `document` that names a value of `samples` without carrying it whole.

    "Whole" is as Compose will read it: with its "$" doubled, since Compose makes one of each pair.
    A string that carries a value's marker and not the rest of it is one where the value was cut
    short, or where a quote or a backslash in it was read as YAML -- the two ways it fails silently.
    The places left to another pull request are skipped, as in "check_dollars", which already holds
    them to their exemption.
    """
    for where, text in strings(document):
        if where in left_elsewhere:
            continue
        for variable, sample in sorted(samples.items()):
            if marker(sample) in text and sample.replace("$", "$$") not in text:
                failures.append(
                    f"[{state}] {where}: carries {variable} altered, as {text!r} -- write the value with "
                    f"{RECOMMENDED_FORM}"
                )


def check_quote_exemptions(defaults, failures):
    """Fail on every QUOTES_LEFT_TO_OTHER_PULL_REQUESTS entry that no longer exempts anything.

    An entry is stale when giving that one variable QUOTE_SAMPLE too renders a file that parses and
    passes both "check_dollars" and "check_intact": the line that wrote it raw has been fixed, or is
    gone, and the entry now only keeps the check from seeing the next one that does.
    """
    for variable, owner in sorted(QUOTES_LEFT_TO_OTHER_PULL_REQUESTS.items()):
        others = set(QUOTES_LEFT_TO_OTHER_PULL_REQUESTS) - {variable}
        findings = []
        try:
            document = yaml.safe_load(render(dollar_context(defaults, [], without_quotes=others)))
        except Exception:  # noqa: BLE001 - refused is exactly what an exemption still in use looks like
            continue
        check_dollars(document, "", findings, DOLLAR_LEFT_TO_OTHER_PULL_REQUESTS)
        check_intact(document, "", findings, dollar_samples(defaults, [], others), DOLLAR_LEFT_TO_OTHER_PULL_REQUESTS)
        if not findings:
            failures.append(
                f"{variable} is left to {owner.split(',')[0]} in QUOTES_LEFT_TO_OTHER_PULL_REQUESTS, and arrives "
                "whole with quotes and backslashes in it now: remove the entry, it would now hide a regression"
            )


# ------------------------------------------------------------------------------------------------
# Selftest
# ------------------------------------------------------------------------------------------------
# The two other checks under ".github/scripts/" carry one and CONTRIBUTING.md makes it a principle:
# a check whose failure nobody has ever seen is a check nobody believes. This one had none, which
# mattered more here than anywhere -- "services:" is an empty mapping, so every convention check
# below runs over nothing and reports success without reading a single service. It is green because
# there is nothing to judge, and that is indistinguishable from green because everything is right.
#
# ! The cases are built IN MEMORY rather than kept as fixture files, and that is deliberate. The
# sibling check keeps its faulty configurations on disk, and one of them --
# "15_fault_multiline_flow_fallback_litellm_config.yaml" -- was silently rewritten by
# "ansible-lint --fix", which collapsed onto one line the multi-line flow mapping the fixture exists
# to encode. Its name still says "multiline_flow", it no longer tests that, and the selftest kept
# passing. A Python literal is not reachable by a YAML formatter.
#
# Every case names the substring the check must report, so a check that fails for the RIGHT reason
# and a check that fails for another are not confused with each other.

COMPLIANT_SERVICE = {
    "image": "vendor/image:1.2.3",
    "healthcheck": {"test": ["CMD", "true"]},
    "deploy": {
        "restart_policy": {"condition": "any"},
        "update_config": {"failure_action": "rollback"},
    },
}


def service(**overrides):
    """The compliant block with one thing changed, so each case differs from it by exactly that."""
    block = {
        "image": COMPLIANT_SERVICE["image"],
        "healthcheck": copy.deepcopy(COMPLIANT_SERVICE["healthcheck"]),
        "deploy": copy.deepcopy(COMPLIANT_SERVICE["deploy"]),
    }
    for key, value in overrides.items():
        if value is _ABSENT:
            block.pop(key, None)
        else:
            block[key] = value
    return block


class _Absent:
    """Marker for "this key is not in the block at all", which None cannot express here."""


_ABSENT = _Absent()


def deployed(**changes):
    """The compliant "deploy" block with one key changed or, given _ABSENT, taken out."""
    block = copy.deepcopy(COMPLIANT_SERVICE["deploy"])
    for key, value in changes.items():
        if value is _ABSENT:
            block.pop(key, None)
        else:
            block[key] = value
    return block


def limited(memory="512M", **overrides):
    """The compliant block as it renders once the caller set a memory limit."""
    block = service(**overrides)
    block["deploy"]["resources"] = {"limits": {"memory": memory}}
    return block

# (name, defaults/main.yml as text, expected substring or None, values the case must resolve to)
#
# Text rather than a mapping, because the comments are part of what is read: a mandatory variable is
# declared by one. The values are what make an accepted case a test of the resolution rather than of
# its silence -- a resolver answering "" everywhere would accept every case that expects no finding,
# which is exactly how the misspelled build context got through (#184).
DEFAULTS_CASES = [
    # The shape of every derived default of this role, declared in the order a single pass over the
    # file would get wrong.
    ("nested defaults, declared before what they derive from",
     'File_path: "{{ Sub_directory }}file.yml"\n'
     'Sub_directory: "{{ Base_directory }}sub/"\n'
     'Base_directory: "/srv/"\n',
     None, {"File_path": "/srv/sub/file.yml", "Sub_directory": "/srv/sub/"}),
    ("values that are not templates, and a filter Jinja2 has",
     'Enabled: false\nUsers: []\nName: "stack"\nUpper_name: "{{ Name | upper }}"\n',
     None, {"Enabled": False, "Users": [], "Upper_name": "STACK"}),
    ("templates inside a list",
     'Base_directory: "/srv/"\nPaths: ["{{ Base_directory }}a", "{{ Base_directory }}b"]\n',
     None, {"Paths": ["/srv/a", "/srv/b"]}),
    ("a Jinja2 global is not a misspelling",
     'Count: "{{ range(3) | list | length }}"\n',
     None, {"Count": "3"}),
    # Legitimate Ansible, and the reason StrictUndefined stops at the file's declared names: the
    # render writes a mandatory variable empty, so a default derived from one resolves the same way.
    ("derived from a mandatory variable",
     '# Workspace_directory:\n'
     'Sub_path: "{{ Workspace_directory }}/sub"\n'
     'With_fallback: "{{ Workspace_directory | default(\'/srv/fallback\') }}"\n',
     None, {"Sub_path": "/sub", "With_fallback": "/srv/fallback"}),
    ("misspelled reference",
     'Base_directory: "/srv/"\nBuild_context: "{{ Base_dirctory }}build/"\n',
     "Build_context: references 'Base_dirctory'", None),
    ("misspelled mandatory variable",
     '# Workspace_directory:\nSub_path: "{{ Workspace_dirctory }}/sub"\n',
     "Sub_path: references 'Workspace_dirctory'", None),
    # The two cases above never reach StrictUndefined: a misspelled NAME is caught by reading the
    # template's references before it is rendered. What only the render can see is a miss one level
    # down -- an attribute, a key, an index -- and the lenient Undefined renders that as "" exactly as
    # it rendered the misspelled build context. Without these two, putting "Environment()" back left
    # this selftest green. ansible-core 2.21.4 refuses both, "object of type 'dict' has no attribute
    # 'apii'" and "object of type 'list' has no attribute 2".
    ("misspelled attribute of a defined mapping",
     'Ports: {"api": 4000}\nApi_URL: "http://x:{{ Ports.apii }}"\n',
     "Api_URL: does not render", None),
    ("index past the end of a defined list",
     'Paths: ["/srv/a", "/srv/b"]\nThird_path: "{{ Paths[2] }}"\n',
     "Third_path: does not render", None),
    ("Ansible-only filter",
     'Toggle: "{{ true | ternary(\'a\', \'b\') }}"\n',
     "Toggle: uses the filter 'ternary'", None),
    # Jinja2 only looks an unknown filter up when the branch holding it runs, so this one is refused
    # at render time rather than at compile time: the other path to the same finding.
    ("Ansible-only filter inside a branch",
     'Flag: "{% if true %}{{ \'yes\' | bool }}{% endif %}"\n',
     "Flag: uses the filter 'bool'", None),
    ("Ansible-only test",
     'Newer: "{{ \'1.2\' is version(\'1.0\', \'>=\') }}"\n',
     "Newer: uses the test 'version'", None),
    ("lookup()",
     'Home: "{{ lookup(\'env\', \'HOME\') }}"\n',
     "Home: calls lookup()", None),
    ("a default interpolating itself",
     'Build_context: "{{ Build_context }}sub/"\n',
     "interpolates itself (Build_context -> Build_context)", None),
    ("two defaults interpolating each other",
     'First: "{{ Second }}"\nSecond: "{{ First }}"\n',
     "interpolates itself (First -> Second -> First)", None),
    ("not valid Jinja2",
     'Broken: "{{ Base_directory }"\nBase_directory: "/srv/"\n',
     "Broken: is not valid Jinja2", None),
]

# (name, defaults/main.yml as text, what the caller passes, expected substring or None, values the case
# must resolve to). The caller's values are applied before the resolution, as Ansible reads a derived
# default lazily: a name built from a checksum the caller sets (#161) has to carry it.
DEFAULTS_OVERRIDE_CASES = [
    ("a derived default follows the caller's value",
     'Checksum: false\n'
     'Config_name: "config{{ (\'-\' ~ Checksum[:8]) if Checksum is string else \'\' }}"\n',
     {"Checksum": "0123456789abcdef"}, None, {"Config_name": "config-01234567"}),
    ("the same default, with nothing passed",
     'Checksum: false\n'
     'Config_name: "config{{ (\'-\' ~ Checksum[:8]) if Checksum is string else \'\' }}"\n',
     {}, None, {"Config_name": "config"}),
    ("a caller's value gives a mandatory variable its content",
     '# Workspace_directory:\nSub_path: "{{ Workspace_directory }}/sub"\n',
     {"Workspace_directory": "/srv"}, None, {"Sub_path": "/srv/sub"}),
    ("a caller's value does not excuse a misspelling",
     'Checksum: false\nConfig_name: "config{{ Checksm }}"\n',
     {"Checksum": "0123456789abcdef"}, "Config_name: references 'Checksm'", None),
]

# (name, document, expected substring or None when the document must be accepted)
CONVENTION_CASES = [
    ("compliant service", {"services": {"svc": COMPLIANT_SERVICE}}, None),
    ("image tagged :latest", {"services": {"svc": service(image="vendor/image:latest")}},
     "is tagged ':latest'"),
    # No tag is the way a floating image is written, so it is an accepted case, and so is a pin.
    ("image with no tag", {"services": {"svc": service(image="vendor/image")}}, None),
    ("image pinned on a version", {"services": {"svc": service(image="vendor/image:1.2.3")}}, None),
    ("no image at all", {"services": {"svc": service(image=_ABSENT)}},
     "declares no image"),
    # A digest IS a pin, and a registry port is a colon that is not a tag separator. Both are
    # accepted cases: a check that cried wolf on them would be a check people learn to ignore.
    ("image pinned by digest", {"services": {"svc": service(image="vendor/image@sha256:abc123")}}, None),
    ("registry carrying a port", {"services": {"svc": service(image="registry:5000/vendor/image:1.2.3")}}, None),
    # The default state: no limit anywhere. One written anyway means a variable left at false was
    # not honoured, whatever shape it took.
    ("a memory limit nobody asked for", {"services": {"svc": limited()}},
     "although no memory limit was asked for"),
    # "limits:" written with nothing under it parses as None, which is what made three earlier
    # versions of this file crash instead of reporting. A traceback hides the finding.
    ("limits written empty",
     {"services": {"svc": service(deploy=deployed(resources={"limits": None}))}},
     "although no memory limit was asked for"),
    ("resources written empty",
     {"services": {"svc": service(deploy=deployed(resources=None))}},
     "although no memory limit was asked for"),
    ("restart_policy on-failure",
     {"services": {"svc": service(deploy=deployed(restart_policy={"condition": "on-failure"}))}},
     "expected 'any'"),
    ("no restart_policy",
     {"services": {"svc": service(deploy=deployed(restart_policy=_ABSENT))}},
     "expected 'any'"),
    ("container_name declared", {"services": {"svc": service(container_name="svc")}},
     "declares container_name"),
    # A failed update returns to the previous image only where the service says so. Swarm's own default is to
    # pause on the broken one, and nothing else in CI reads the key.
    ("no update_config", {"services": {"svc": service(deploy=deployed(update_config=_ABSENT))}},
     "failure_action is None, expected 'rollback'"),
    ("update_config without failure_action",
     {"services": {"svc": service(deploy=deployed(update_config={"parallelism": 1}))}},
     "failure_action is None, expected 'rollback'"),
    ("update_config written empty", {"services": {"svc": service(deploy=deployed(update_config=None))}},
     "failure_action is None, expected 'rollback'"),
    ("failure_action pause", {"services": {"svc": service(deploy=deployed(update_config={"failure_action": "pause"}))}},
     "failure_action is 'pause', expected 'rollback'"),
    ("failure_action continue",
     {"services": {"svc": service(deploy=deployed(update_config={"failure_action": "continue"}))}},
     "failure_action is 'continue', expected 'rollback'"),
    # The key under "rollback_config" is another question and takes other values: it is no substitute.
    ("failure_action under rollback_config only",
     {"services": {"svc": service(deploy=deployed(update_config=_ABSENT,
                                                  rollback_config={"failure_action": "pause"}))}},
     "failure_action is None, expected 'rollback'"),
    ("update_config with other keys and rollback",
     {"services": {"svc": service(deploy=deployed(update_config={"parallelism": 1, "failure_action": "rollback"}))}},
     None),
    # A service with no healthcheck is refused unless the table says why it has none.
    ("no healthcheck", {"services": {"svc": service(healthcheck=_ABSENT)}},
     "declares no healthcheck and is not listed in NO_HEALTHCHECK"),
    ("healthcheck written empty", {"services": {"svc": service(healthcheck=None)}},
     "declares no healthcheck and is not listed in NO_HEALTHCHECK"),
    ("healthcheck written as an empty mapping", {"services": {"svc": service(healthcheck={})}},
     "declares no healthcheck and is not listed in NO_HEALTHCHECK"),
    # Any value of the key is a decision, the probe's quality being nobody's to judge from the text.
    ("healthcheck disabled", {"services": {"svc": service(healthcheck={"disable": True})}}, None),
    ("healthcheck NONE", {"services": {"svc": service(healthcheck={"test": ["NONE"]})}}, None),
    ("listed service with no healthcheck", {"services": {"claude_code": service(healthcheck=_ABSENT)}}, None),
    ("listed service that has a healthcheck", {"services": {"claude_code": service()}},
     "declares a healthcheck but is listed in NO_HEALTHCHECK"),
    # A build context beside an image name. Refused in each spelling Compose accepts, because the
    # check reads the key and not what it holds.
    ("build with a context and an image",
     {"services": {"svc": service(build={"context": "/srv/svc"})}},
     "declares build"),
    ("build as a bare path", {"services": {"svc": service(build="/srv/svc")}},
     "declares build"),
    ("build written empty", {"services": {"svc": service(build=None)}},
     "declares build"),
    # Each verdict below is the one "docker stack config -c" gave on the same block (#154). The
    # first refused case is the one that matters: "docker compose config" accepts it, so nothing
    # else in CI would ever say a word about it.
    ("depends_on, short form", {"services": {"svc": service(depends_on=["db", "cache"])}}, None),
    ("depends_on, empty list", {"services": {"svc": service(depends_on=[])}}, None),
    ("depends_on, long form",
     {"services": {"svc": service(depends_on={"db": {"condition": "service_healthy"}})}},
     "depends_on must be a list of service names"),
    # A list, but of mappings, which is neither form: the long form written into the short form's
    # list, an easy slip between the two.
    ("depends_on, list of mappings",
     {"services": {"svc": service(depends_on=[{"db": {"condition": "service_healthy"}}])}},
     "depends_on must be a list of service names"),
    ("depends_on written empty", {"services": {"svc": service(depends_on=None)}},
     "depends_on must be a list of service names"),
    ("depends_on naming a service twice", {"services": {"svc": service(depends_on=["db", "db"])}},
     "depends_on names a service twice"),
    ("service written empty", {"services": {"svc": None}}, "declares no image"),
    ("undeclared network", {"services": {"svc": service(networks=["nope"])}},
     "references undeclared network"),
    ("declared network",
     {"services": {"svc": service(networks=["Artificial_Intelligence_internal"])}, "networks": {"Artificial_Intelligence_internal": None}}, None),
    # "networks:" as a mapping of name to options is the other legal form; iterating it yields the
    # same names, so one loop must read both.
    ("network as a mapping",
     {"services": {"svc": service(networks={"Artificial_Intelligence_internal": {"aliases": ["a"]}})},
      "networks": {"Artificial_Intelligence_internal": None}}, None),
    ("undeclared volume, short syntax", {"services": {"svc": service(volumes=["data:/data:rw"])}},
     "references undeclared volume"),
    ("undeclared volume, long syntax",
     {"services": {"svc": service(volumes=[{"type": "volume", "source": "data", "target": "/data"}])}},
     "references undeclared volume"),
    ("declared volume",
     {"services": {"svc": service(volumes=["data:/data"])}, "volumes": {"data": None}}, None),
    # A bind mount, a tmpfs and an anonymous volume name no declared volume, so there is nothing to
    # look up and nothing to complain about. The long-syntax bind is the case that produced the
    # false positive this script's own docstring records.
    ("bind mount, short syntax", {"services": {"svc": service(volumes=["/srv/data:/data"])}}, None),
    ("bind mount, long syntax",
     {"services": {"svc": service(volumes=[{"type": "bind", "source": "/srv/data", "target": "/data"}])}},
     None),
    ("anonymous volume", {"services": {"svc": service(volumes=["/data"])}}, None),
]

# (name, the rendered states, expected substring or None). The agent is left out of one state and in another.
NO_HEALTHCHECK_TABLE_CASES = [
    ("every entry rendered in some state",
     [{"services": {"svc": service(), "claude_code": service()}}, {"services": {"svc": service()}}], None),
    ("an entry no state renders",
     [{"services": {"svc": service()}}, {"services": {"svc": service()}}],
     "NO_HEALTHCHECK names 'claude_code', which no render of the template has as a service"),
    ("no state at all", [], "NO_HEALTHCHECK names"),
    ("a state with services written empty", [{"services": None}], "NO_HEALTHCHECK names"),
]

# The same convention once the caller set every "*_memory_limit" to a size: (name, document, expected).
LIMITS_SET_CASES = [
    ("limit set, well formed", {"services": {"svc": limited()}}, None),
    ("limit set, lower-case unit", {"services": {"svc": limited("2g")}}, None),
    ("limit set, bytes", {"services": {"svc": limited("1048576")}}, None),
    ("limit set but not written", {"services": {"svc": service()}},
     "no deploy.resources.limits.memory although its variable is a string"),
    ("limit set but limits written empty",
     {"services": {"svc": service(deploy=deployed(resources={"limits": None}))}},
     "no deploy.resources.limits.memory although its variable is a string"),
    ("limit set to an empty string", {"services": {"svc": limited("")}},
     "no deploy.resources.limits.memory although its variable is a string"),
    ("limit malformed", {"services": {"svc": limited("lots")}}, "not a well formed size"),
    ("limit with a space", {"services": {"svc": limited("2 g")}}, "not a well formed size"),
    ("limit zero", {"services": {"svc": limited("0")}}, "not a well formed size"),
    ("limit not a string", {"services": {"svc": limited(512)}}, "not a well formed size"),
]

# (name, checksums unset, checksums set, expected substring or None). Each document is what the
# template really renders for the two services: the file mounted through "configs", the Docker config
# declared at the top level with the path of the file on the host.
_LITELLM = MOUNTED_CONFIG_CHECKSUMS["Artificial_Intelligence_LiteLLM_config_checksum"][:8]
_LIBRECHAT = MOUNTED_CONFIG_CHECKSUMS["Artificial_Intelligence_LibreChat_config_checksum"][:8]
_RELAY = MOUNTED_CONFIG_CHECKSUMS["Artificial_Intelligence_egress_relay_config_checksum"][:8]


_SETTINGS = MOUNTED_CONFIG_CHECKSUMS["Artificial_Intelligence_SearXNG_settings_checksum"][:8]
_LIMITER = MOUNTED_CONFIG_CHECKSUMS["Artificial_Intelligence_SearXNG_limiter_checksum"][:8]


def mounted(litellm_name, librechat_name, relay_name="egress_relay_config", settings_name="SearXNG_settings",
            limiter_name="SearXNG_limiter", **changes):
    """The consuming services as rendered, with the Docker config named as given."""
    document = {
        "services": {
            "searxng": service(configs=[{"source": settings_name, "target": "/etc/searxng/settings.yml"},
                                        {"source": limiter_name, "target": "/etc/searxng/limiter.toml"}],
                               volumes=["cache:/var/cache/searxng:rw"]),
            "litellm": service(configs=[{"source": litellm_name, "target": "/app/config.yaml"}]),
            "librechat": service(configs=[{"source": librechat_name, "target": "/app/librechat.yaml"}],
                                 volumes=["uploads:/app/uploads:rw"]),
            "egress_relay": service(configs=[{"source": relay_name, "target": "/etc/nginx/conf.d/default.conf"}],
                                      volumes=[{"type": "tmpfs", "target": "/tmp"}]),
        },
        "configs": {litellm_name: {"file": "/srv/LiteLLM_config.yaml"},
                    librechat_name: {"file": "/srv/librechat.yaml"},
                    relay_name: {"file": "/srv/egress_relay.conf"},
                    settings_name: {"file": "/srv/SearXNG_settings.yml"},
                    limiter_name: {"file": "/srv/SearXNG_limiter.toml"}},
    }
    document.update(changes)
    return document


_UNSET = mounted("LiteLLM_config", "LibreChat_config")
_SET = mounted(f"LiteLLM_config-{_LITELLM}", f"LibreChat_config-{_LIBRECHAT}", f"egress_relay_config-{_RELAY}",
               f"SearXNG_settings-{_SETTINGS}", f"SearXNG_limiter-{_LIMITER}")
CONFIG_CHECKSUM_CASES = [
    ("each file named after its content", _UNSET, _SET, None),
    # The move that undoes it: a bind mount sees the new file in the compose file as nothing at all.
    ("file bind mounted as well, short syntax",
     _UNSET,
     dict(_SET, services=dict(_SET["services"], litellm=service(
         configs=[{"source": f"LiteLLM_config-{_LITELLM}", "target": "/app/config.yaml"}],
         volumes=["/srv/LiteLLM_config.yaml:/app/config.yaml:ro"]))),
     "mounts '/app/config.yaml' as a bind mount"),
    ("file bind mounted instead, long syntax",
     {"services": {"litellm": service(volumes=[{"type": "bind", "source": "/srv/c.yaml", "target": "/app/config.yaml"}]),
                   "librechat": _UNSET["services"]["librechat"],
                   "egress_relay": _UNSET["services"]["egress_relay"]},
      "configs": _UNSET["configs"]},
     _SET,
     "mounts '/app/config.yaml' as a bind mount"),
    ("name that does not move with the content",
     _UNSET,
     mounted("LiteLLM_config", f"LibreChat_config-{_LIBRECHAT}", f"egress_relay_config-{_RELAY}",
             f"SearXNG_settings-{_SETTINGS}", f"SearXNG_limiter-{_LIMITER}"),
     "its config is named 'LiteLLM_config', expected"),
    ("the relay's name that does not move with the content",
     _UNSET,
     mounted(f"LiteLLM_config-{_LITELLM}", f"LibreChat_config-{_LIBRECHAT}", "egress_relay_config",
             f"SearXNG_settings-{_SETTINGS}", f"SearXNG_limiter-{_LIMITER}"),
     "[checksums set] service 'egress_relay': its config is named 'egress_relay_config', expected"),
    ("the two suffixes swapped",
     _UNSET,
     mounted(f"LiteLLM_config-{_LIBRECHAT}", f"LibreChat_config-{_LITELLM}", f"egress_relay_config-{_RELAY}",
             f"SearXNG_settings-{_SETTINGS}", f"SearXNG_limiter-{_LIMITER}"),
     "the name must carry"),
    ("the relay's suffix swapped with the gateway's",
     _UNSET,
     mounted(f"LiteLLM_config-{_RELAY}", f"LibreChat_config-{_LIBRECHAT}", f"egress_relay_config-{_LITELLM}",
             f"SearXNG_settings-{_SETTINGS}", f"SearXNG_limiter-{_LIMITER}"),
     "the name must carry"),
    ("a relay mounting nothing at the path of its configuration",
     _UNSET,
     dict(_SET, services=dict(_SET["services"], egress_relay=service())),
     "mounts no Docker config at '/etc/nginx/conf.d/default.conf'"),
    ("the relay's configuration bind mounted as well",
     _UNSET,
     dict(_SET, services=dict(_SET["services"], egress_relay=service(
         configs=[{"source": f"egress_relay_config-{_RELAY}", "target": "/etc/nginx/conf.d/default.conf"}],
         volumes=["/srv/egress_relay.conf:/etc/nginx/conf.d/default.conf:ro"]))),
     "mounts '/etc/nginx/conf.d/default.conf' as a bind mount"),
    ("SearXNG's settings named without their content",
     _UNSET,
     mounted(f"LiteLLM_config-{_LITELLM}", f"LibreChat_config-{_LIBRECHAT}", f"egress_relay_config-{_RELAY}",
             "SearXNG_settings", f"SearXNG_limiter-{_LIMITER}"),
     "[checksums set] service 'searxng': its config is named 'SearXNG_settings', expected"),
    ("SearXNG's two suffixes swapped",
     _UNSET,
     mounted(f"LiteLLM_config-{_LITELLM}", f"LibreChat_config-{_LIBRECHAT}", f"egress_relay_config-{_RELAY}",
             f"SearXNG_settings-{_LIMITER}", f"SearXNG_limiter-{_SETTINGS}"),
     "the name must carry"),
    ("SearXNG's limiter bind mounted instead",
     _UNSET,
     dict(_SET, services=dict(_SET["services"], searxng=service(
         configs=[{"source": f"SearXNG_settings-{_SETTINGS}", "target": "/etc/searxng/settings.yml"}],
         volumes=["/srv/SearXNG_limiter.toml:/etc/searxng/limiter.toml:ro"]))),
     "mounts '/etc/searxng/limiter.toml' as a bind mount"),
    ("suffix written while unset",
     mounted(f"LiteLLM_config-{_LITELLM}", "LibreChat_config"),
     _SET,
     "[checksums unset] service 'litellm': its config is named"),
    ("config used but never declared",
     _UNSET,
     dict(_SET, configs={f"LibreChat_config-{_LIBRECHAT}": {"file": "/srv/librechat.yaml"}}),
     "is not declared at the top level with a 'file'"),
    ("a service mounting nothing at that path",
     _UNSET,
     dict(_SET, services=dict(_SET["services"], litellm=service())),
     "mounts no Docker config at '/app/config.yaml'"),
    ("setting the checksums changed something else",
     _UNSET,
     dict(_SET, services=dict(_SET["services"], litellm=service(
         image="vendor/image:9.9.9",
         configs=[{"source": f"LiteLLM_config-{_LITELLM}", "target": "/app/config.yaml"}]))),
     "it must change nothing else"),
]

# (name, off state, on state, expected substring or None)
STATE_CASES = [
    ("only the network differs",
     {"services": {"svc": COMPLIANT_SERVICE}, "networks": {"Artificial_Intelligence_internal": None}},
     {"services": {"svc": COMPLIANT_SERVICE}, "networks": {"Artificial_Intelligence_internal": None, "DMZ": None}},
     None),
    ("turning it on also changed the services",
     {"services": {"svc": COMPLIANT_SERVICE}, "networks": {"Artificial_Intelligence_internal": None}},
     {"services": {}, "networks": {"Artificial_Intelligence_internal": None, "DMZ": None}},
     "changed 'services'"),
    ("turning it on also changed the volumes",
     {"services": {}, "volumes": {}, "networks": {"Artificial_Intelligence_internal": None}},
     {"services": {}, "volumes": {"data": None}, "networks": {"Artificial_Intelligence_internal": None, "DMZ": None}},
     "changed 'volumes'"),
    ("published network declared while unset",
     {"services": {}, "networks": {"Artificial_Intelligence_internal": None, "DMZ": None}},
     {"services": {}, "networks": {"Artificial_Intelligence_internal": None, "DMZ": None}},
     "is declared while it is unset"),
    ("turning it on added something else too",
     {"services": {}, "networks": {"Artificial_Intelligence_internal": None}},
     {"services": {}, "networks": {"Artificial_Intelligence_internal": None, "DMZ": None, "extra": None}},
     "expected exactly ['DMZ']"),
]

_INTERNAL = "Artificial_Intelligence_internal"
_CLIENTS = "LiteLLM_clients"
_CLIENTS_OFF = {"services": {"litellm": {"networks": [_INTERNAL]}, "postgres": {"networks": [_INTERNAL]}},
                "networks": {_INTERNAL: None}}
_CLIENTS_ON = {"services": {"litellm": {"networks": [_INTERNAL, _CLIENTS]}, "postgres": {"networks": [_INTERNAL]}},
               "networks": {_INTERNAL: None, _CLIENTS: {"external": True, "name": _CLIENTS}}}

# (name, render without the clients network, render with it, expected substring or None)
CLIENTS_NETWORK_CASES = [
    ("the gateway alone joins it", _CLIENTS_OFF, _CLIENTS_ON, None),
    ("the database joins it too", _CLIENTS_OFF,
     {**_CLIENTS_ON, "services": {"litellm": {"networks": [_INTERNAL, _CLIENTS]},
                                  "postgres": {"networks": [_INTERNAL, _CLIENTS]}}},
     "expected exactly ['litellm']"),
    ("joined but not declared", _CLIENTS_OFF, {**_CLIENTS_ON, "networks": {_INTERNAL: None}},
     "is joined but not declared"),
    ("it changed something else", _CLIENTS_OFF, {**_CLIENTS_ON, "volumes": {"data": None}},
     "must change nothing else"),
]

_AGENT_VOLUMES = ("ws", "home")
_AGENT_PATH = "/srv/x"


def agent_shape(mounts, declared, rendered=True):
    """The agent as one render shows it: its mounts, and the volumes declared at the top."""
    services = {CLAUDE_CODE_SERVICE: service(volumes=mounts)} if rendered else {}
    return {"services": services, "volumes": {volume: None for volume in declared}}


_AGENT_NAMED = agent_shape(["ws:/workspace:rw", "home:/home/node:rw"], ["ws", "home"])
_AGENT_HOST = agent_shape([f"{_AGENT_PATH}:/workspace:rw", "home:/home/node:rw"], ["home"])
_AGENT_OFF = agent_shape([], [], rendered=False)

# (name, default render, host path render, disabled render, expected substring or None)
AGENT_WORKSPACE_CASES = [
    ("the three shapes agree", _AGENT_NAMED, _AGENT_HOST, _AGENT_OFF, None),
    ("the default mounts a host path",
     _AGENT_HOST, _AGENT_HOST, _AGENT_OFF, "[agent workspace: default] the agent's /workspace mount is"),
    ("a host path that still mounts the volume",
     _AGENT_NAMED, _AGENT_NAMED, _AGENT_OFF, "[agent workspace: host path] the agent's /workspace mount is"),
    ("the workspace volume mounted and not declared",
     agent_shape(["ws:/workspace:rw", "home:/home/node:rw"], ["home"]), _AGENT_HOST, _AGENT_OFF,
     "[agent workspace: default] the agent's volumes declared are"),
    ("the workspace volume declared beside a host path",
     _AGENT_NAMED, agent_shape([f"{_AGENT_PATH}:/workspace:rw", "home:/home/node:rw"], ["ws", "home"]), _AGENT_OFF,
     "[agent workspace: host path] the agent's volumes declared are"),
    ("the agent still rendered when disabled",
     _AGENT_NAMED, _AGENT_HOST, _AGENT_NAMED, "[agent disabled] service 'claude_code' is still rendered"),
    ("a volume still declared when disabled",
     _AGENT_NAMED, _AGENT_HOST, agent_shape([], ["home"], rendered=False), "[agent disabled] its volumes ['home']"),
    ("no agent in the default render",
     _AGENT_OFF, _AGENT_HOST, _AGENT_OFF, "[agent workspace: default] service 'claude_code' is not rendered"),
]

# (name, document, places left to another pull request, expected substring or None)
DOLLAR_CASES = [
    ("every '$' doubled",
     {"services": {"svc": {"environment": {"KEY": "Ab$$cd$${HOME}"}, "command": ["--password", "Ab$$cd"]}}},
     {}, None),
    ("single '$' in an environment value",
     {"services": {"svc": {"environment": {"KEY": "Ab$cd"}}}},
     {}, "services.svc.environment.KEY: carries a single '$'"),
    # A list item is where a password sits on a command line, and the path has to say which one.
    ("single '$' in a command line",
     {"services": {"svc": {"command": ["--password", "Ab$cd"]}}},
     {}, "services.svc.command[1]: carries a single '$'"),
    # Three in a row is one literal and one interpolation, which is what Compose makes of it.
    ("three '$' in a row",
     {"services": {"svc": {"environment": {"KEY": "Ab$$$cd"}}}},
     {}, "carries a single '$'"),
    # The ".env" reference in disguise: the value is not the caller's, it is a variable of Compose's.
    ("a ${VAR} written into the template",
     {"services": {"svc": {"environment": {"KEY": "${POSTGRES_PASSWORD}"}}}},
     {}, "carries a single '$'"),
    ("single '$' at a place left to another pull request",
     {"services": {"svc": {"environment": {"KEY": "Ab$cd"}}}},
     {"services.svc.environment.KEY": "#0, selftest"}, None),
    ("exemption the place no longer needs",
     {"services": {"svc": {"environment": {"KEY": "Ab$$cd"}}}},
     {"services.svc.environment.KEY": "#0, selftest"}, "remove the entry"),
    ("exemption for a place that is gone",
     {"services": {"svc": {"environment": {}}}},
     {"services.svc.environment.KEY": "#0, selftest"}, "remove the entry"),
]

# (name, variables the template reads, defaults, free-form list, what the "$" render must give a "$")
# A value this selects wrongly is not a failure the '$' cases above can show: a variable left out is
# rendered from its default, carries no "$", and every line it reaches passes -- which is how the
# GitHub Models key's "replace" could be deleted with the check staying green.
DOLLAR_VARIABLE_CASES = [
    ("no default, a mandatory value", {"secret"}, {}, (), {"secret"}),
    ("empty default, an optional value", {"optional_key"}, {"optional_key": ""}, (), {"optional_key"}),
    ("bare key, which YAML reads as null", {"optional_key"}, {"optional_key": None}, (), {"optional_key"}),
    ("real default, not listed", {"image_tag"}, {"image_tag": "1.2.3"}, (), set()),
    ("real default, listed", {"login"}, {"login": "admin"}, ("login",), {"login"}),
    # A string in a toggle would switch it on, which is why "false" is left to the list.
    ("false default, a toggle", {"enabled"}, {"enabled": False}, (), set()),
    ("listed, but not read", set(), {"login": "admin"}, ("login",), set()),
    ("empty default, but not read", set(), {"optional_key": ""}, (), set()),
]

# (name, document, value of each variable, places left to another pull request, expected or None)
# The document is what YAML made of the file; the value is what the caller gave. "\t" below is a tab,
# "\\t" a backslash and a "t".
INTACT_CASES = [
    ("value arrives whole",
     {"services": {"svc": {"environment": {"KEY": "X@Ab$$cd\"e'f\\tg"}}}},
     {"X": "X@Ab$cd\"e'f\\tg"}, {}, None),
    ("backslash read as an escape",
     {"services": {"svc": {"environment": {"KEY": "X@Ab$$cd\"e'f\tg"}}}},
     {"X": "X@Ab$cd\"e'f\\tg"}, {}, "services.svc.environment.KEY: carries X altered"),
    ("value cut short",
     {"services": {"svc": {"command": ["--password", "X@Ab"]}}},
     {"X": "X@Ab$cd"}, {}, "services.svc.command[1]: carries X altered"),
    # A mount is "source:target:mode": the value is a part of the string, and is found there whole.
    ("value inside a longer string",
     {"services": {"svc": {"volumes": ["/srv/X@Ab$$cd\"e:/app/config.yaml:ro"]}}},
     {"X": "/srv/X@Ab$cd\"e"}, {}, None),
    ("percent-encoded on purpose, so not followed",
     {"services": {"svc": {"environment": {"URL": "postgresql://X%40Ab%24cd%22e@postgres:5432/db"}}}},
     {"X": "X@Ab$cd\"e"}, {}, None),
    ("a place left to another pull request",
     {"services": {"svc": {"environment": {"KEY": "X@Ab$cd"}}}},
     {"X": "X@Ab$cd"}, {"services.svc.environment.KEY": "#0, selftest"}, None),
]

# (name, a line of template, expected or None)
# Rendered with Ansible's own "to_json" and parsed, which is the only way to show which way of
# writing a value survives YAML: the cases above take the parsed document as given. The value is a
# full "dollar_sample", quotes and emoji included.
TEMPLATE_LINE_CASES = [
    ("the template's form",
     "KEY: {{ value | replace('$', '$$') | to_json(ensure_ascii=False) }}", None),
    ("between double quotes, as before #188",
     "KEY: \"{{ value | replace('$', '$$') }}\"", "not valid YAML"),
    # PyYAML reads the surrogate pair as two halves rather than refusing it as Compose does, so it
    # shows here as an altered value -- which it is, one way or the other.
    ("to_json left to its default ensure_ascii",
     "KEY: {{ value | replace('$', '$$') | to_json }}", "carries value altered"),
    ("the quote escaped by hand, the backslash not",
     "KEY: \"{{ value | replace('$', '$$') | replace('\"', '\\\\\"') }}\"", "carries value altered"),
    ("to_json without the replace",
     "KEY: {{ value | to_json(ensure_ascii=False) }}", "carries a single '$'"),
]


def agent(environment, **changes):
    """The Claude Code agent's service as rendered, with the environment given."""
    return {"services": {CLAUDE_CODE_SERVICE: service(environment=environment, **changes)}}


_AGENT_ENVIRONMENT = {"TZ": "Etc/UTC", "ANTHROPIC_BASE_URL": "http://litellm:4000"}
_AGENT_TOKEN = "ghp_selftest"
_AGENT_ENVIRONMENT_WITH_TOKEN = dict(_AGENT_ENVIRONMENT, GH_TOKEN=_AGENT_TOKEN, GITHUB_TOKEN=_AGENT_TOKEN)

# (name, the agent without a token, the agent with it, expected substring or None). The token is
# "ghp_selftest" in the second. "False" is what the template's "replace" filter writes when the
# "{% if %}" around the two lines is lost and the variable keeps its default.
AGENT_TOKEN_CASES = [
    ("written when given, and only then", agent(_AGENT_ENVIRONMENT), agent(_AGENT_ENVIRONMENT_WITH_TOKEN), None),
    ("both variables written while no token is given",
     agent(dict(_AGENT_ENVIRONMENT, GH_TOKEN="False", GITHUB_TOKEN="False")),
     agent(_AGENT_ENVIRONMENT_WITH_TOKEN),
     "although no GitHub token was given"),
    ("one variable written while no token is given",
     agent(dict(_AGENT_ENVIRONMENT, GITHUB_TOKEN="False")),
     agent(_AGENT_ENVIRONMENT_WITH_TOKEN),
     "although no GitHub token was given"),
    ("GITHUB_TOKEN missing once the token is given",
     agent(_AGENT_ENVIRONMENT), agent(dict(_AGENT_ENVIRONMENT, GH_TOKEN=_AGENT_TOKEN)),
     "[token set] GITHUB_TOKEN is missing"),
    ("GH_TOKEN missing once the token is given",
     agent(_AGENT_ENVIRONMENT), agent(dict(_AGENT_ENVIRONMENT, GITHUB_TOKEN=_AGENT_TOKEN)),
     "[token set] GH_TOKEN is missing"),
    ("both variables missing once the token is given",
     agent(_AGENT_ENVIRONMENT), agent(_AGENT_ENVIRONMENT),
     "[token set] GH_TOKEN is missing"),
    ("a variable carrying something other than the token",
     agent(_AGENT_ENVIRONMENT),
     agent(dict(_AGENT_ENVIRONMENT, GH_TOKEN=_AGENT_TOKEN, GITHUB_TOKEN="False")),
     "GITHUB_TOKEN is 'False'"),
    ("giving the token changed something else",
     agent(_AGENT_ENVIRONMENT), agent(_AGENT_ENVIRONMENT_WITH_TOKEN, image="vendor/image:9.9.9"),
     "changed more than its two variables"),
    ("the agent not rendered without a token",
     {"services": {}}, agent(_AGENT_ENVIRONMENT_WITH_TOKEN),
     "[token unset] service 'claude_code' is not rendered"),
    ("the agent not rendered with a token",
     agent(_AGENT_ENVIRONMENT), {"services": {}},
     "[token set] service 'claude_code' is not rendered"),
]

# (name, the parsed defaults, expected substring or None). Only the verdict on the token's own default:
# the others are not this check's business.
AGENT_TOKEN_DEFAULT_CASES = [
    ("a default of false", {CLAUDE_CODE_GITHUB_TOKEN_VARIABLE: False}, None),
    ("no default at all", {}, "has no default"),
    ("an empty string", {CLAUDE_CODE_GITHUB_TOKEN_VARIABLE: ""}, "of type str"),
    ("a token committed as the default", {CLAUDE_CODE_GITHUB_TOKEN_VARIABLE: "ghp_selftest"},
     "of type str"),
    ("a null default", {CLAUDE_CODE_GITHUB_TOKEN_VARIABLE: None}, "of type NoneType"),
    ("a default of true", {CLAUDE_CODE_GITHUB_TOKEN_VARIABLE: True}, "of type bool"),
    ("a default of 0, which is not false", {CLAUDE_CODE_GITHUB_TOKEN_VARIABLE: 0}, "of type int"),
]

# (name, the parsed defaults, expected substring or None). The router names are the ones the check holds
# the LiteLLM render to serving, "Auto-Code-Agent" being the alias the agent asks for by default.
_ROUTERS_BESIDES_THE_ALIAS = ["Auto-Pro", "Auto-Flash", "Auto-Flash-Lite", "Auto-Code"]
AGENT_ADDITIONAL_MODELS_DEFAULT_CASES = [
    ("every router but the alias",
     {CLAUDE_CODE_MODEL_VARIABLE: "Auto-Code-Agent", CLAUDE_CODE_ADDITIONAL_MODELS_VARIABLE: _ROUTERS_BESIDES_THE_ALIAS},
     None),
    ("the alias listed too is accepted, the key writing it once",
     {CLAUDE_CODE_MODEL_VARIABLE: "Auto-Code-Agent",
      CLAUDE_CODE_ADDITIONAL_MODELS_VARIABLE: ["Auto-Code-Agent"] + _ROUTERS_BESIDES_THE_ALIAS}, None),
    ("a router forgotten",
     {CLAUDE_CODE_MODEL_VARIABLE: "Auto-Code-Agent", CLAUDE_CODE_ADDITIONAL_MODELS_VARIABLE: ["Auto-Pro", "Auto-Flash", "Auto-Code"]},
     "leaves out 'Auto-Flash-Lite'"),
    ("a name that is no router",
     {CLAUDE_CODE_MODEL_VARIABLE: "Auto-Code-Agent",
      CLAUDE_CODE_ADDITIONAL_MODELS_VARIABLE: _ROUTERS_BESIDES_THE_ALIAS + ["auto"]},
     "lists 'auto', which is no router"),
    ("a router listed by its short id, which is no name a client types",
     {CLAUDE_CODE_MODEL_VARIABLE: "Auto-Code-Agent",
      CLAUDE_CODE_ADDITIONAL_MODELS_VARIABLE: ["pro", "Auto-Flash", "Auto-Flash-Lite", "Auto-Code"]},
     "lists 'pro', which is no router"),
    ("a name twice",
     {CLAUDE_CODE_MODEL_VARIABLE: "Auto-Code-Agent",
      CLAUDE_CODE_ADDITIONAL_MODELS_VARIABLE: _ROUTERS_BESIDES_THE_ALIAS + ["Auto-Pro"]}, "lists a name twice"),
    ("a bare string, which Ansible would read as characters",
     {CLAUDE_CODE_MODEL_VARIABLE: "Auto-Code-Agent", CLAUDE_CODE_ADDITIONAL_MODELS_VARIABLE: "Auto-Pro"},
     "must default to a list of strings, the key's allow-list (#307), not str"),
    ("no default at all", {CLAUDE_CODE_MODEL_VARIABLE: "Auto-Code-Agent"}, "it has no default"),
    ("the router of the models paid from a credit among the routers",
     {CLAUDE_CODE_MODEL_VARIABLE: "Auto-Code-Agent",
      CLAUDE_CODE_ADDITIONAL_MODELS_VARIABLE: _ROUTERS_BESIDES_THE_ALIAS + ["Auto-Paid"]},
     "does not cover Claude Code"),
    ("the router of the models paid from a credit as the agent's model",
     {CLAUDE_CODE_MODEL_VARIABLE: "Auto-Paid", CLAUDE_CODE_ADDITIONAL_MODELS_VARIABLE: _ROUTERS_BESIDES_THE_ALIAS},
     "Artificial_Intelligence_Claude_code_model names 'Auto-Paid' by default"),
]

# (name, the parsed defaults, expected substring or None), for the router auto mode asks.
AGENT_AUTO_MODE_MODEL_DEFAULT_CASES = [
    ("the fastest router", {CLAUDE_CODE_AUTO_MODE_MODEL_VARIABLE: "Auto-Flash-Lite"}, None),
    ("the alias itself is a router the agent may be given", {CLAUDE_CODE_AUTO_MODE_MODEL_VARIABLE: "Auto-Code-Agent"},
     None),
    ("the router of the models paid from a credit", {CLAUDE_CODE_AUTO_MODE_MODEL_VARIABLE: "Auto-Paid"},
     "defaults to 'Auto-Paid', which is none of the routers"),
    ("a router by its short id", {CLAUDE_CODE_AUTO_MODE_MODEL_VARIABLE: "flash-lite"},
     "defaults to 'flash-lite', which is none of the routers"),
    ("a list rather than a name", {CLAUDE_CODE_AUTO_MODE_MODEL_VARIABLE: ["Auto-Flash-Lite"]},
     "which is none of the routers"),
    ("no default at all", {}, "has no default"),
]

# (name, the parsed defaults, expected substring or None), for the models a LibreChat account's gateway key may call.
_LIBRECHAT_KEY_DEFAULT = ["LLM", "Auto-Pro", "Auto-Flash", "Auto-Flash-Lite", "Auto-Code", "Auto-Paid", "Auto-Image", "Images",
                          "Auto-Fiction", "Fiction"]
LIBRECHAT_GATEWAY_KEY_MODELS_DEFAULT_CASES = [
    ("the group of text models and the five routers", {LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE: _LIBRECHAT_KEY_DEFAULT}, None),
    ("the router of the models paid from a credit forgotten",
     {LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE: [name for name in _LIBRECHAT_KEY_DEFAULT if name != "Auto-Paid"]},
     "leaves out 'Auto-Paid'"),
    ("the router of the agent too is accepted",
     {LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE: _LIBRECHAT_KEY_DEFAULT + ["Auto-Code-Agent"]}, None),
    ("another group too is accepted",
     {LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE: _LIBRECHAT_KEY_DEFAULT + ["Embeddings"]}, None),
    ("a data group too is accepted",
     {LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE: _LIBRECHAT_KEY_DEFAULT + ["Private-Data"]}, None),
    ("the group forgotten",
     {LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE: [name for name in _LIBRECHAT_KEY_DEFAULT if name != "LLM"]},
     "leaves out 'LLM'"),
    ("a router forgotten",
     {LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE: [n for n in _LIBRECHAT_KEY_DEFAULT if n != "Auto-Flash-Lite"]},
     "leaves out 'Auto-Flash-Lite'"),
    ("a router written by its short id, which no client types",
     {LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE: _LIBRECHAT_KEY_DEFAULT + ["flash"]},
     "lists 'flash', which is neither an access group nor a router"),
    ("a group that does not exist",
     {LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE: _LIBRECHAT_KEY_DEFAULT + ["llm"]},
     "lists 'llm', which is neither an access group nor a router"),
    ("a name twice", {LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE: _LIBRECHAT_KEY_DEFAULT + ["LLM"]}, "lists a name twice"),
    ("the group of the role-play models forgotten, the router held alone",
     {LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE: [name for name in _LIBRECHAT_KEY_DEFAULT if name != "Fiction"]},
     "leaves out 'Fiction'"),
    ("the router of the role-play models forgotten, its group held alone",
     {LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE: [name for name in _LIBRECHAT_KEY_DEFAULT if name != "Auto-Fiction"]},
     "leaves out 'Auto-Fiction'"),
    ("the role-play models forgotten altogether",
     {LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE: [n for n in _LIBRECHAT_KEY_DEFAULT if n not in ("Auto-Fiction", "Fiction")]},
     "leaves out 'Auto-Fiction', 'Fiction'"),
    ("a bare string, which Ansible would read as characters", {LIBRECHAT_GATEWAY_KEY_MODELS_VARIABLE: "LLM"},
     "must default to a list of strings, the key's allow-list, not str"),
    ("no default at all", {}, "it has no default"),
]

OPEN_WEBUI_GATEWAY_KEY_MODELS_DEFAULT_CASES = [
    ("the same list as a LibreChat account's", {OPEN_WEBUI_GATEWAY_KEY_MODELS_VARIABLE: _LIBRECHAT_KEY_DEFAULT}, None),
    ("the image router left out, which the role adds with the image model",
     {OPEN_WEBUI_GATEWAY_KEY_MODELS_VARIABLE: [n for n in _LIBRECHAT_KEY_DEFAULT if n not in ("Auto-Image", "Images")]},
     None),
    ("the group of text models forgotten",
     {OPEN_WEBUI_GATEWAY_KEY_MODELS_VARIABLE: [name for name in _LIBRECHAT_KEY_DEFAULT if name != "LLM"]},
     "Artificial_Intelligence_Open_WebUI_gateway_key_models leaves out 'LLM'"),
    ("the group of the role-play models forgotten, the router held alone",
     {OPEN_WEBUI_GATEWAY_KEY_MODELS_VARIABLE: [name for name in _LIBRECHAT_KEY_DEFAULT if name != "Fiction"]},
     "Artificial_Intelligence_Open_WebUI_gateway_key_models leaves out 'Fiction'"),
    ("the role-play models forgotten altogether",
     {OPEN_WEBUI_GATEWAY_KEY_MODELS_VARIABLE: [n for n in _LIBRECHAT_KEY_DEFAULT if n not in ("Auto-Fiction", "Fiction")]},
     "leaves out 'Auto-Fiction', 'Fiction'"),
]


def _features_document(**changes):
    """Open WebUI, SearXNG, Valkey and Docling as the template renders them on, beside LibreChat and the services Open
    WebUI calls, every service on the networks it should be on."""
    document = {"services": {
        "open_webui": {"networks": ["internal", "Open_WebUI_PostgreSQL", "Web_search", "Document_extraction", "DMZ"]},
        "open_webui_postgres": {"networks": ["Open_WebUI_PostgreSQL"]},
        "searxng": {"networks": ["Web_search", "SearXNG_Valkey"]},
        "searxng_valkey": {"networks": ["SearXNG_Valkey"]},
        "docling": {"networks": ["Document_extraction"]},
        "librechat": {"networks": ["internal", "Web_search"]},
        "litellm": {"networks": ["internal"]},
        "postgres": {"networks": ["internal"]},
        "qdrant": {"networks": ["internal"]},
    }}
    for name, networks in changes.items():
        document["services"][name] = {"networks": networks}
    return document


_EXPECTED_MEMBERS = {
    "Web_search": {"searxng", "open_webui", "librechat"},
    "SearXNG_Valkey": {"searxng", "searxng_valkey"},
    "Document_extraction": {"docling", "open_webui"},
    "Open_WebUI_PostgreSQL": {"open_webui", "open_webui_postgres"},
    "DMZ": {"open_webui"},
}
_KEPT_OFF = {"internal": {"searxng", "searxng_valkey", "docling", "open_webui_postgres"}}
# (what it is, the document, a fragment every run must report -- None when it must pass)
NETWORK_MEMBER_CASES = [
    ("every service on its networks and no other", _features_document(), None),
    ("a client of SearXNG on the network of its Valkey",
     _features_document(open_webui=["internal", "Open_WebUI_PostgreSQL", "Web_search", "Document_extraction", "DMZ",
                                     "SearXNG_Valkey"]),
     "network 'SearXNG_Valkey' carries ['open_webui', 'searxng', 'searxng_valkey'], expected exactly"),
    ("SearXNG on the internal network", _features_document(searxng=["Web_search", "SearXNG_Valkey", "internal"]),
     "service 'searxng' joins 'internal'"),
    ("Docling on the internal network instead", _features_document(docling=["internal"]),
     "network 'Document_extraction' carries ['open_webui'], expected exactly"),
    ("SearXNG published although it was given no name",
     _features_document(searxng=["Web_search", "SearXNG_Valkey", "DMZ"]),
     "network 'DMZ' carries ['open_webui', 'searxng'], expected exactly ['open_webui']"),
    ("Open WebUI's PostgreSQL on the internal network too",
     _features_document(open_webui_postgres=["Open_WebUI_PostgreSQL", "internal"]),
     "service 'open_webui_postgres' joins 'internal'"),
]
_PAIRS = (("open_webui", "litellm"), ("open_webui", "open_webui_postgres"), ("open_webui", "docling"),
          ("librechat", "searxng"), ("searxng", "searxng_valkey"))
REACH_CASES = [
    ("each client shares a network with what it calls", _features_document(), None),
    ("LibreChat left off the network of web search", _features_document(librechat=["internal"]),
     "'librechat' calls 'searxng' by its name, and they share no network"),
    ("Valkey on a network of its own", _features_document(searxng_valkey=["Elsewhere"]),
     "'searxng' calls 'searxng_valkey' by its name"),
    ("Open WebUI left off the network of its PostgreSQL",
     _features_document(open_webui=["internal", "Web_search", "Document_extraction", "DMZ"]),
     "'open_webui' calls 'open_webui_postgres' by its name, and they share no network"),
    ("a service the render does not have", {"services": {"open_webui": {"networks": ["internal"]}}},
     "and the render has not both of them"),
]
_FEATURE_NAMES = {"Web_search", "SearXNG_Valkey", "Document_extraction", "Open_WebUI_PostgreSQL", "SearXNG_settings",
                  "SearXNG_limiter", "Open_WebUI_data", "Open_WebUI_PostgreSQL_data", "SearXNG_cache"}
# (name, document, expected substring or None), judged against the stack name "Stack".
POSTGRES_LABELS_CASES = [
    ("both labels", {"services": {"open_webui_postgres": {"labels": {
        "artificial_intelligence.stack": "Stack", "artificial_intelligence.service": "open_webui_postgres"}}}}, None),
    ("Open WebUI off, so no PostgreSQL of its own to label", {"services": {"postgres": {}}}, None),
    ("no labels", {"services": {"open_webui_postgres": {}}}, "'open_webui_postgres' does not carry the container labels"),
    ("labels under deploy, on the service and not its containers",
     {"services": {"open_webui_postgres": {"deploy": {"labels": {
         "artificial_intelligence.stack": "Stack", "artificial_intelligence.service": "open_webui_postgres"}}}}},
     "'open_webui_postgres' does not carry the container labels"),
    ("another stack's name", {"services": {"open_webui_postgres": {"labels": {
        "artificial_intelligence.stack": "Other", "artificial_intelligence.service": "open_webui_postgres"}}}},
     "'open_webui_postgres' does not carry the container labels"),
    ("LiteLLM's service name", {"services": {"open_webui_postgres": {"labels": {
        "artificial_intelligence.stack": "Stack", "artificial_intelligence.service": "postgres"}}}},
     "'open_webui_postgres' does not carry the container labels"),
    ("labels as a list, which docker reads but this check does not",
     {"services": {"open_webui_postgres": {"labels": [
         "artificial_intelligence.stack=Stack", "artificial_intelligence.service=open_webui_postgres"]}}},
     "'open_webui_postgres' does not carry the container labels"),
]
# (name, document, expected substring or None)
ONE_DATABASE_CASES = [
    ("each database serving its own application",
     {"services": {"postgres": {"image": "postgres:18"}, "litellm": {"depends_on": ["postgres"]},
                   "open_webui_postgres": {"image": "postgres:18"},
                   "open_webui": {"depends_on": ["open_webui_postgres", "litellm"],
                                  "environment": {"DATABASE_URL": "postgresql://u:p@open_webui_postgres:5432/d"}},
                   "claude_code": {"depends_on": ["litellm"]}}}, None),
    ("one application calling its database both ways",
     {"services": {"mongo": {"image": "mongo:9"},
                   "librechat": {"depends_on": ["mongo"], "environment": ["MONGO_URI=mongodb://mongo:27017/x"]}}}, None),
    ("a PostgreSQL two applications depend on",
     {"services": {"postgres": {"image": "postgres:18"}, "litellm": {"depends_on": ["postgres"]},
                   "open_webui": {"depends_on": ["postgres"]}}},
     "database service 'postgres' serves ['litellm', 'open_webui']"),
    ("a second application that only names it in its address",
     {"services": {"postgres": {"image": "docker.io/library/postgres:18"}, "litellm": {"depends_on": ["postgres"]},
                   "open_webui": {"environment": {"DATABASE_URL": "postgresql://u:p@postgres:5432/open_webui"}}}},
     "database service 'postgres' serves ['litellm', 'open_webui']"),
    ("a Valkey two applications reach",
     {"services": {"cache": {"image": "valkey/valkey"}, "searxng": {"environment": {"URL": "valkey://cache:6379/0"}},
                   "librechat": {"environment": {"REDIS_URI": "redis://cache:6379"}}}},
     "database service 'cache' serves ['librechat', 'searxng']"),
    ("a name that only ends like the database's",
     {"services": {"postgres": {"image": "postgres:18"}, "litellm": {"depends_on": ["postgres"]},
                   "open_webui": {"environment": {"DATABASE_URL": "postgresql://u:p@open_webui_postgres:5432/d"}}}},
     None),
    ("a service that is no database, called by two", {"services": {"litellm": {"image": "ghcr.io/berriai/litellm"},
                                                                    "a": {"depends_on": ["litellm"]},
                                                                    "b": {"depends_on": ["litellm"]}}}, None),
]

FEATURES_OFF_CASES = [
    ("nothing of theirs", {"services": {"postgres": {"environment": {"POSTGRES_DB": "litellm"}}, "librechat": {}},
                           "networks": {"internal": None}, "volumes": {"PostgreSQL_data": None}}, None),
    ("Docling rendered", {"services": {"docling": {}}}, "service 'docling' is rendered although it is switched off"),
    ("a network left declared", {"services": {}, "networks": {"Web_search": None}}, "'Web_search' is declared"),
    ("SearXNG's settings left declared, with their suffix", {"services": {}, "configs": {"SearXNG_settings-01234567": {}}},
     "'SearXNG_settings-01234567' is declared"),
    ("Open WebUI's database variables left in PostgreSQL",
     {"services": {"postgres": {"environment": {"POSTGRES_OPEN_WEBUI_DB": "x"}}}}, "POSTGRES_OPEN_WEBUI_DB is in an environment"),
    ("SearXNG's address left in LibreChat",
     {"services": {"librechat": {"environment": {"SEARXNG_INSTANCE_URL": "x"}}}}, "SEARXNG_INSTANCE_URL is in an environment"),
]

_LIBRECHAT_ON = {
    "services": {"litellm": {"depends_on": ["postgres"]}, "librechat": {"depends_on": ["librechat_mongodb"]},
                 "librechat_mongodb": {}, "postgres": {}},
    "configs": {"LiteLLM_config": {"file": "/srv/config.yaml"}, "LibreChat_config-fedcba98": {"file": "/srv/l.yaml"}},
    "volumes": {"PostgreSQL_data": None, "LibreChat_uploads": None, "LibreChat_images": None,
                "MongoDB_LibreChat_data": None},
}
_LIBRECHAT_OFF = {
    "services": {"litellm": {"depends_on": ["postgres"]}, "postgres": {}},
    "configs": {"LiteLLM_config": {"file": "/srv/config.yaml"}},
    "volumes": {"PostgreSQL_data": None},
}
_LIBRECHAT_NAMES = {"LibreChat_config", "LibreChat_uploads", "LibreChat_images", "MongoDB_LibreChat_data"}


def _librechat_off(change):
    document = copy.deepcopy(_LIBRECHAT_OFF)
    change(document)
    return document


# (what it is, the render with LibreChat on, the one with it off, a fragment every run must report -- None when it
# must pass)
LIBRECHAT_OFF_CASES = [
    ("LibreChat's own taken away and nothing else", _LIBRECHAT_ON, _LIBRECHAT_OFF, None),
    ("its database left rendered", _LIBRECHAT_ON,
     _librechat_off(lambda document: document["services"].update(librechat_mongodb={})),
     "service 'librechat_mongodb' is rendered although LibreChat is switched off"),
    ("its configuration left declared, with its suffix", _LIBRECHAT_ON,
     _librechat_off(lambda document: document["configs"].update({"LibreChat_config-fedcba98": {"file": "/srv/l.yaml"}})),
     "'LibreChat_config-fedcba98' is declared although LibreChat is switched off"),
    ("its uploads volume left declared", _LIBRECHAT_ON,
     _librechat_off(lambda document: document["volumes"].update(LibreChat_uploads=None)),
     "'LibreChat_uploads' is declared although LibreChat is switched off"),
    ("a service still waiting for it", _LIBRECHAT_ON,
     _librechat_off(lambda document: document["services"]["litellm"].update(depends_on=["postgres", "librechat"])),
     "service 'litellm' depends on 'librechat', which is switched off"),
    ("another service taken away with it", _LIBRECHAT_ON,
     _librechat_off(lambda document: document["services"].pop("postgres")),
     "service 'postgres' differs from the render with LibreChat on"),
    ("another volume taken away with it", _LIBRECHAT_ON,
     _librechat_off(lambda document: document["volumes"].pop("PostgreSQL_data")),
     "'volumes' differs from the render with LibreChat on, beyond LibreChat's own"),
]


_FOLDER_SYNC_NETWORK = "Knowledge_sync"
_FOLDER_SYNC_ROUTERS = ["Auto-Pro", "Auto-Code"]
_FOLDER_SYNC_VALUES = {
    "Artificial_Intelligence_Open_WebUI_private_data_virtual_key": "sk-p",
    FOLDER_SYNC_FOLDERS_VARIABLE: [{"name": "a", "host_path": "/srv/a", "knowledge_base_id": "kb-a", "exclude": ["a$b"]},
                                   {"name": "b", "host_path": "/srv/b", "knowledge_base_id": "kb-b"}],
    "Artificial_Intelligence_Open_WebUI_folder_sync_API_key": "sk-s",
    "Artificial_Intelligence_Open_WebUI_folder_sync_user": "1000:1000",
}
_FOLDER_SYNC_FILE = (
    "cat > /tmp/oikb.yaml <<'EOF'\nsources:\n"
    "  - name: \"a\"\n    source: \"/sources/a\"\n"
    "    kb-id: \"$${OIKB_KNOWLEDGE_BASE_ID_0}\"\n    interval: \"$${OIKB_INTERVAL}\"\n"
    "    filter:\n      exclude: [\"a$$b\"]\n"
    "  - name: \"b\"\n    source: \"/sources/b\"\n"
    "    kb-id: \"$${OIKB_KNOWLEDGE_BASE_ID_1}\"\n    interval: \"$${OIKB_INTERVAL}\"\n"
    "    filter:\n      exclude: []\n"
    "EOF\nexec oikb daemon --config /tmp/oikb.yaml\n"
)
_FOLDER_SYNC_OFF = {
    "services": {"open_webui": {"networks": ["internal"],
                                "environment": {"OPENAI_API_KEY": "sk-o", "RAG_SOURCE_METADATA_KEYS": "source"}},
                 "litellm": {"networks": ["internal"]}},
    "networks": {"internal": None},
}
_FOLDER_SYNC_ON = {
    "services": {
        "open_webui": {"networks": ["internal", "Knowledge_sync"], "environment": {
            "OPENAI_API_KEY": "sk-o", "RAG_SOURCE_METADATA_KEYS": "source",
            "OPENAI_API_BASE_URLS": f"{GATEWAY_BASE};{GATEWAY_BASE}", "OPENAI_API_KEYS": "sk-o;sk-p",
            "OPENAI_API_CONFIGS": '{"1": {"model_ids": ["Auto-Pro-private", "Auto-Code-private"]}}',
            "ENABLE_API_KEYS": "true"}},
        "litellm": {"networks": ["internal"]},
        "open_webui_folder_sync": {
            "user": "1000:1000", "command": [_FOLDER_SYNC_FILE],
            "volumes": ["/srv/a:/sources/a:ro", "/srv/b:/sources/b:ro"], "networks": ["Knowledge_sync"],
            "environment": {"OPEN_WEBUI_URL": "http://open_webui:8080", "OPEN_WEBUI_API_KEY": "sk-s",
                            "OIKB_KNOWLEDGE_BASE_ID_0": "kb-a", "OIKB_KNOWLEDGE_BASE_ID_1": "kb-b",
                            "OIKB_INTERVAL": "15m"}},
    },
    "networks": {"internal": None, "Knowledge_sync": None},
}


def _folder_sync(document, change):
    document = copy.deepcopy(document)
    change(document)
    return document


def _sync_command(old, new):
    return lambda document: document["services"]["open_webui_folder_sync"].update(
        command=[_FOLDER_SYNC_FILE.replace(old, new)])


# (what it is, the render without the folder sync, the one with it, a fragment every run must report -- None when it
# must pass)
FOLDER_SYNC_CASES = [
    ("the sync and the second connection, and nothing else", _FOLDER_SYNC_OFF, _FOLDER_SYNC_ON, None),
    ("the sync rendered with no folder given",
     _folder_sync(_FOLDER_SYNC_OFF, lambda d: d["services"].update(open_webui_folder_sync={})), _FOLDER_SYNC_ON,
     "is rendered although no folder is given"),
    ("the second connection left on with no folder given",
     _folder_sync(_FOLDER_SYNC_OFF, lambda d: d["services"]["open_webui"]["environment"].update(OPENAI_API_KEYS="x")),
     _FOLDER_SYNC_ON, "OPENAI_API_KEYS is set although it is switched off"),
    ("no file name handed to a model",
     _folder_sync(_FOLDER_SYNC_OFF, lambda d: d["services"]["open_webui"]["environment"].pop("RAG_SOURCE_METADATA_KEYS")),
     _FOLDER_SYNC_ON, "RAG_SOURCE_METADATA_KEYS is None"),
    ("the sync on the internal network too", _FOLDER_SYNC_OFF,
     _folder_sync(_FOLDER_SYNC_ON, lambda d: d["services"]["open_webui_folder_sync"]["networks"].append("internal")),
     "expected ['Knowledge_sync'] alone"),
    ("a folder mounted read-write", _FOLDER_SYNC_OFF,
     _folder_sync(_FOLDER_SYNC_ON, lambda d: d["services"]["open_webui_folder_sync"].update(
         volumes=["/srv/a:/sources/a:ro", "/srv/b:/sources/b:rw"])), "each read-only"),
    ("the second folder not mounted", _FOLDER_SYNC_OFF,
     _folder_sync(_FOLDER_SYNC_ON, lambda d: d["services"]["open_webui_folder_sync"]["volumes"].pop()), "mounts"),
    ("the second folder not synced", _FOLDER_SYNC_OFF,
     _folder_sync(_FOLDER_SYNC_ON, _sync_command(_FOLDER_SYNC_FILE[_FOLDER_SYNC_FILE.index('  - name: "b"'):
                                                                   _FOLDER_SYNC_FILE.index("EOF\nexec")], "")),
     "the daemon would sync"),
    ("the two knowledge bases swapped", _FOLDER_SYNC_OFF,
     _folder_sync(_FOLDER_SYNC_ON, lambda d: d["services"]["open_webui_folder_sync"]["environment"].update(
         OIKB_KNOWLEDGE_BASE_ID_0="kb-b", OIKB_KNOWLEDGE_BASE_ID_1="kb-a")), "hands the daemon the knowledge bases"),
    ("a knowledge base nobody gave", _FOLDER_SYNC_OFF,
     _folder_sync(_FOLDER_SYNC_ON, lambda d: d["services"]["open_webui_folder_sync"]["environment"].update(
         OIKB_KNOWLEDGE_BASE_ID_2="kb-c")), "hands the daemon the knowledge bases"),
    ("a knowledge base written into the file in place of its variable", _FOLDER_SYNC_OFF,
     _folder_sync(_FOLDER_SYNC_ON, _sync_command("$${OIKB_KNOWLEDGE_BASE_ID_0}", "${OIKB_KNOWLEDGE_BASE_ID_0}")),
     "carries a single '$'"),
    ("a pattern given and not written", _FOLDER_SYNC_OFF,
     _folder_sync(_FOLDER_SYNC_ON, _sync_command('[\"a$$b\"]', "[]")), "the daemon would sync"),
    ("the daemon never started", _FOLDER_SYNC_OFF,
     _folder_sync(_FOLDER_SYNC_ON, _sync_command("exec oikb daemon", "exec oikb sync")), "the daemon would sync None"),
    ("the second connection's key missing from the list", _FOLDER_SYNC_OFF,
     _folder_sync(_FOLDER_SYNC_ON, lambda d: d["services"]["open_webui"]["environment"].update(OPENAI_API_KEYS="sk-o")),
     "OPENAI_API_KEYS is 'sk-o'"),
    ("the second connection listing every model of its key", _FOLDER_SYNC_OFF,
     _folder_sync(_FOLDER_SYNC_ON, lambda d: d["services"]["open_webui"]["environment"].update(OPENAI_API_CONFIGS="{}")),
     "OPENAI_API_CONFIGS is '{}', expected the second connection to list"),
    ("the second connection listing a router under its own name", _FOLDER_SYNC_OFF,
     _folder_sync(_FOLDER_SYNC_ON, lambda d: d["services"]["open_webui"]["environment"].update(
         OPENAI_API_CONFIGS='{"1": {"model_ids": ["Auto-Pro", "Auto-Code-private"]}}')),
     "expected the second connection to list"),
    ("another service changed with it", _FOLDER_SYNC_OFF,
     _folder_sync(_FOLDER_SYNC_ON, lambda d: d["services"]["litellm"].update(networks=["internal", "Knowledge_sync"])),
     "service 'litellm' differs from the render without it"),
]


def _open_webui_environment(**changes):
    environment = {
        "OPENAI_API_BASE_URL": GATEWAY_BASE, "RAG_OPENAI_API_BASE_URL": GATEWAY_BASE,
        "OPENAI_API_KEY": "sk-k", "RAG_OPENAI_API_KEY": "sk-k", "ENABLE_PERSISTENT_CONFIG": "true",
        "CONTENT_EXTRACTION_ENGINE": "docling", "ENABLE_WEB_SEARCH": "true",
    }
    environment.update(changes)
    return {"services": {"open_webui": {"environment": {k: v for k, v in environment.items() if v is not None}}}}


_RERANKER = {"RAG_RERANKING_ENGINE": "external", "RAG_EXTERNAL_RERANKER_URL": GATEWAY_BASE + "/rerank",
             "RAG_EXTERNAL_RERANKER_API_KEY": "sk-k", "RAG_RERANKING_MODEL": "r", "ENABLE_RAG_HYBRID_SEARCH": "true"}
_IMAGES = {"ENABLE_IMAGE_GENERATION": "true", "IMAGE_GENERATION_ENGINE": "openai",
           "IMAGES_OPENAI_API_BASE_URL": GATEWAY_BASE, "IMAGES_OPENAI_API_KEY": "sk-k",
           "IMAGE_GENERATION_MODEL": "Auto-Image", "IMAGE_SIZE": "1024x1024"}
_IMAGE_EDIT = {"ENABLE_IMAGE_EDIT": "true", "IMAGE_EDIT_ENGINE": "openai",
               "IMAGES_EDIT_OPENAI_API_BASE_URL": GATEWAY_BASE, "IMAGES_EDIT_OPENAI_API_KEY": "sk-k",
               "IMAGE_EDIT_MODEL": "Auto-Image-Edit"}
_TRANSCRIPTION = {"AUDIO_STT_ENGINE": "openai", "AUDIO_STT_OPENAI_API_BASE_URL": GATEWAY_BASE,
                  "AUDIO_STT_OPENAI_API_KEY": "sk-k", "AUDIO_STT_MODEL": "t"}
_SPEECH = {"AUDIO_TTS_ENGINE": "openai", "AUDIO_TTS_OPENAI_API_BASE_URL": GATEWAY_BASE,
           "AUDIO_TTS_OPENAI_API_KEY": "sk-k", "AUDIO_TTS_MODEL": "Auto-TTS", "AUDIO_TTS_VOICE": "alloy"}
_ALL_WIRED = {**_RERANKER, **_IMAGES, **_IMAGE_EDIT, **_TRANSCRIPTION, **_SPEECH}
# (what it is, the document, docling, searxng, reranker, a fragment every run must report -- None when it must pass,
# and the other kinds wired: images, image_edit, transcription, speech, as the keywords of the check)
OPEN_WEBUI_ENVIRONMENT_CASES = [
    ("everything deployed", _open_webui_environment(), True, True, False, None),
    ("everything deployed and a reranker", _open_webui_environment(**_RERANKER), True, True, True, None),
    ("the embeddings left to OpenAI's own address", _open_webui_environment(RAG_OPENAI_API_BASE_URL=None),
     True, True, False, "RAG_OPENAI_API_BASE_URL is None, expected"),
    ("the embeddings under another key", _open_webui_environment(RAG_OPENAI_API_KEY="sk-other"),
     True, True, False, "must carry the same key as OPENAI_API_KEY"),
    ("the reranker under another key", _open_webui_environment(**dict(_RERANKER, RAG_EXTERNAL_RERANKER_API_KEY="sk-x")),
     True, True, True, "must carry the same key as OPENAI_API_KEY"),
    ("the admin panel's settings lost at every restart", _open_webui_environment(ENABLE_PERSISTENT_CONFIG="false"),
     True, True, False, "ENABLE_PERSISTENT_CONFIG must be written 'true'"),
    ("persistence left to the image's default", _open_webui_environment(ENABLE_PERSISTENT_CONFIG=None),
     True, True, False, "ENABLE_PERSISTENT_CONFIG must be written 'true'"),
    ("Docling named although it is not deployed", _open_webui_environment(), False, True, False,
     "CONTENT_EXTRACTION_ENGINE is set although what it names is not deployed"),
    ("web search off although SearXNG is deployed", _open_webui_environment(ENABLE_WEB_SEARCH=None), True, True, False,
     "ENABLE_WEB_SEARCH is None, expected 'true'"),
    ("a reranker given and not written", _open_webui_environment(), True, True, True,
     "RAG_RERANKING_ENGINE is None, expected 'external'"),
]


_WIRED = dict(reranker=True, images=True, image_edit=True, transcription=True, speech=True)
# (what it is, the document, the kinds wired as the keywords of the check, a fragment every run must report -- None when
# it must pass)
OPEN_WEBUI_WIRING_CASES = [
    ("everything wired", _open_webui_environment(**_ALL_WIRED), _WIRED, None),
    ("nothing wired and nothing written", _open_webui_environment(), {}, None),
    ("images written although they are not wired", _open_webui_environment(**_IMAGES), {},
     "ENABLE_IMAGE_GENERATION is set although what it names is not deployed"),
    ("images under another key", _open_webui_environment(**dict(_ALL_WIRED, IMAGES_OPENAI_API_KEY="sk-x")), _WIRED,
     "must carry the same key as OPENAI_API_KEY"),
    ("images left to OpenAI's own address", _open_webui_environment(**dict(_ALL_WIRED, IMAGES_OPENAI_API_BASE_URL=None)),
     _WIRED, "IMAGES_OPENAI_API_BASE_URL is None, expected"),
    ("image editing under another key",
     _open_webui_environment(**dict(_ALL_WIRED, IMAGES_EDIT_OPENAI_API_KEY="sk-x")), _WIRED,
     "must carry the same key as OPENAI_API_KEY"),
    ("image editing left to OpenAI's own address",
     _open_webui_environment(**dict(_ALL_WIRED, IMAGES_EDIT_OPENAI_API_BASE_URL=None)), _WIRED,
     "IMAGES_EDIT_OPENAI_API_BASE_URL is None, expected"),
    ("image editing with no model", _open_webui_environment(**dict(_ALL_WIRED, IMAGE_EDIT_MODEL=None)), _WIRED,
     "IMAGE_EDIT_MODEL is None: image_edit is wired and names nothing to call"),
    ("image editing switched on but not given its engine",
     _open_webui_environment(**dict(_ALL_WIRED, IMAGE_EDIT_ENGINE=None)), _WIRED,
     "IMAGE_EDIT_ENGINE is None, expected 'openai'"),
    ("image editing written although it is not wired",
     _open_webui_environment(**_IMAGE_EDIT), {}, "ENABLE_IMAGE_EDIT is set although what it names is not deployed"),
    ("images with no model", _open_webui_environment(**dict(_ALL_WIRED, IMAGE_GENERATION_MODEL=None)), _WIRED,
     "IMAGE_GENERATION_MODEL is None: images is wired and names nothing to call"),
    ("transcription left to OpenAI's own address",
     _open_webui_environment(**dict(_ALL_WIRED, AUDIO_STT_OPENAI_API_BASE_URL=None)), _WIRED,
     "AUDIO_STT_OPENAI_API_BASE_URL is None, expected"),
    ("transcription under another key", _open_webui_environment(**dict(_ALL_WIRED, AUDIO_STT_OPENAI_API_KEY="sk-x")),
     _WIRED, "must carry the same key as OPENAI_API_KEY"),
    ("speech with no model", _open_webui_environment(**dict(_ALL_WIRED, AUDIO_TTS_MODEL=None)), _WIRED,
     "AUDIO_TTS_MODEL is None: speech is wired and names nothing to call"),
    ("speech with no voice", _open_webui_environment(**dict(_ALL_WIRED, AUDIO_TTS_VOICE=None)), _WIRED,
     "AUDIO_TTS_VOICE is None: speech is wired and names nothing to call"),
    ("speech under another key", _open_webui_environment(**dict(_ALL_WIRED, AUDIO_TTS_OPENAI_API_KEY="sk-x")), _WIRED,
     "must carry the same key as OPENAI_API_KEY"),
    ("a reranker with no model", _open_webui_environment(**dict(_ALL_WIRED, RAG_RERANKING_MODEL=None)), _WIRED,
     "RAG_RERANKING_MODEL is None: reranker is wired and names nothing to call"),
    ("a reranker without the hybrid search it needs",
     _open_webui_environment(**dict(_ALL_WIRED, ENABLE_RAG_HYBRID_SEARCH=None)), _WIRED,
     "ENABLE_RAG_HYBRID_SEARCH is None, expected 'true'"),
]


_SPEECH_CONFIG = {"speech": {
    "tts": {"allowedAddresses": ["litellm:4000"], "openai": {
        "url": GATEWAY_BASE + "/audio/speech", "apiKey": "${GATEWAY_SPEECH_API_KEY}", "model": "Auto-TTS",
        "voices": ["alloy"]}},
    "stt": {"allowedAddresses": ["litellm:4000"], "openai": {
        "url": GATEWAY_BASE + "/audio/transcriptions", "apiKey": "${GATEWAY_SPEECH_API_KEY}", "model": "Auto-STT"}},
}}


def _speech_config(path, value):
    """`_SPEECH_CONFIG` with the value at `path` (keys joined by "/") replaced, or removed when it is None."""
    import copy
    config = copy.deepcopy(_SPEECH_CONFIG)
    *parents, last = path.split("/")
    node = config["speech"]
    for key in parents:
        node = node[key]
    if value is None:
        del node[last]
    else:
        node[last] = value
    return config


_SPEECH_DOCUMENT = {"services": {"librechat": {"environment": {"GATEWAY_SPEECH_API_KEY": "sk-v"}}}}
# (what it is, the config, the compose document, a fragment every run must report -- None when it must pass)
LIBRECHAT_SPEECH_CASES = [
    ("both directions wired", _SPEECH_CONFIG, _SPEECH_DOCUMENT, None),
    ("the key not in LibreChat's environment", _SPEECH_CONFIG, {"services": {"librechat": {"environment": {}}}},
     "carries no GATEWAY_SPEECH_API_KEY"),
    ("the url of speech a base and not a route", _speech_config("tts/openai/url", GATEWAY_BASE), _SPEECH_DOCUMENT,
     "tts: url is"),
    ("the url of transcription on the wrong route",
     _speech_config("stt/openai/url", GATEWAY_BASE + "/audio/speech"), _SPEECH_DOCUMENT, "stt: url is"),
    ("a key written into the file", _speech_config("stt/openai/apiKey", "sk-written"), _SPEECH_DOCUMENT,
     "stt: apiKey is 'sk-written'"),
    ("an entry by name for speech", _speech_config("tts/openai/model", "gemini-3-8-flash-tts"), _SPEECH_DOCUMENT,
     "tts: model is 'gemini-3-8-flash-tts', expected 'Auto-TTS'"),
    ("the gateway not exempted from the private address guard", _speech_config("stt/allowedAddresses", []),
     _SPEECH_DOCUMENT, "stt: allowedAddresses does not hold 'litellm:4000'"),
    ("no voices", _speech_config("tts/openai/voices", []), _SPEECH_DOCUMENT, "voices must be a non-empty list"),
    ("two providers for speech", _speech_config("tts/elevenlabs", {"apiKey": "x"}), _SPEECH_DOCUMENT,
     "elevenlabs is set beside openai"),
]

_VOICE_KEY_DEFAULT = ["Auto-STT", "STT", "Auto-TTS", "TTS"]
# (what it is, the defaults, a fragment every run must report -- None when it must pass)
LIBRECHAT_VOICE_KEY_MODELS_DEFAULT_CASES = [
    ("the two routers and their groups", {LIBRECHAT_VOICE_KEY_MODELS_VARIABLE: _VOICE_KEY_DEFAULT}, None),
    ("a group forgotten, so that a fallback is skipped",
     {LIBRECHAT_VOICE_KEY_MODELS_VARIABLE: ["Auto-STT", "STT", "Auto-TTS"]}, "leaves out 'TTS'"),
    ("the chat models on the shared key",
     {LIBRECHAT_VOICE_KEY_MODELS_VARIABLE: _VOICE_KEY_DEFAULT + ["LLM"]}, "lists 'LLM'"),
    ("a router of text on the shared key",
     {LIBRECHAT_VOICE_KEY_MODELS_VARIABLE: _VOICE_KEY_DEFAULT + ["Auto-Pro"]}, "lists 'Auto-Pro'"),
    ("no list", {}, "must default to a list of strings"),
]


def _published(ports=None, networks=("internal", "DMZ"), service="open_webui"):
    block = {"networks": list(networks)}
    if ports is not None:
        block["ports"] = ports
    return {"services": {service: block}}


# (what it is, the document, the published network or None, whether a port beside it is asked for, a fragment every
# run must report -- None when it must pass)
OPEN_WEBUI_PUBLICATION_CASES = [
    ("behind the caller's reverse proxy", _published(), "DMZ", False, None),
    ("on a port of the host, with no reverse proxy", _published(["3000:8080"], ("internal",)), None, False, None),
    ("a port opened beside the reverse proxy", _published(["3000:8080"]), "DMZ", False,
     "although the caller's reverse proxy"),
    ("a port beside the reverse proxy, asked for", _published(["3000:8080"]), "DMZ", True, None),
    ("a port beside the reverse proxy, asked for and missing", _published(), "DMZ", True, "which the caller asked for"),
    ("the published network set and not joined", _published(networks=("internal",)), "DMZ", False,
     "is not on the published"),
    ("no reverse proxy and no port", _published(networks=("internal",)), None, False, "nothing reaches it"),
]

# (what it is, the document, whether it has a name, whether a port beside the reverse proxy is asked for, a fragment
# every run must report -- None when it must pass)
SEARXNG_PUBLICATION_CASES = [
    ("behind the caller's reverse proxy", _published(service="searxng"), True, False, None),
    ("on a port of the host, with no name", _published(["8888:8080"], ("internal",), service="searxng"), False, False,
     None),
    ("a port beside the reverse proxy, asked for", _published(["8888:8080"], service="searxng"), True, True, None),
    ("a port nobody asked for", _published(["8888:8080"], service="searxng"), True, False, "which nobody asked for"),
    ("a port asked for and missing", _published(service="searxng"), True, True, "which the caller asked for"),
    ("no name and no port", _published(networks=("internal",), service="searxng"), False, False,
     "no person reaches it"),
]


def _entry(name, mode, group):
    return {"model_name": name, "model_info": {"mode": mode, "access_groups": [mode.capitalize(), group]}}


_MODEL_ENTRIES = [_entry("e-private", "embedding", "Private-Data"), _entry("e-public", "embedding", "Public-Data-Only"),
                  _entry("r-private", "rerank", "Private-Data"), _entry("r-public", "rerank", "Public-Data-Only"),
                  _entry("chat", "chat", "Private-Data"),
                  _entry("t-private", "audio_transcription", "Private-Data"),
                  _entry("t-public", "audio_transcription", "Public-Data-Only"),
                  _entry("s-private", "audio_speech", "Private-Data"), _entry("s-other", "audio_speech", "Private-Data"),
                  _entry("s-public", "audio_speech", "Public-Data-Only"),
                  _entry("i-public", "image_generation", "Public-Data-Only"),
                  _entry("ie-public", "image_edit", "Public-Data-Only")]
# The cascades of the two routers a default may name: speech held to Private-Data, images to nothing.
_MODEL_CASCADES = {"tts": ["s-private", "s-other"], "image": ["i-public"], "image_edit": ["ie-public"]}
_OPEN_WEBUI_OFF = {OPEN_WEBUI_RERANKING_MODEL_VARIABLE: False, OPEN_WEBUI_IMAGE_MODEL_VARIABLE: False,
                   OPEN_WEBUI_IMAGE_EDIT_MODEL_VARIABLE: False, OPEN_WEBUI_TRANSCRIPTION_MODEL_VARIABLE: False, OPEN_WEBUI_SPEECH_MODEL_VARIABLE: False}
# (what it is, the defaults, a fragment every run must report -- None when it must pass)
OPEN_WEBUI_MODEL_DEFAULT_CASES = [
    ("a private embedding and nothing else",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private"}, None),
    ("a private embedding and a private reranker",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private", OPEN_WEBUI_RERANKING_MODEL_VARIABLE: "r-private"},
     None),
    ("an embedding of a provider that may train on what it is sent",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-public"},
     "which is not in 'Private-Data'"),
    ("a chat model as the embedding",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "chat"},
     "whose mode is 'chat', not 'embedding'"),
    ("an embedding the model list does not have",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "gone"},
     "which is no entry of LiteLLM_config.yaml.j2"),
    ("an embedding as the reranker",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private", OPEN_WEBUI_RERANKING_MODEL_VARIABLE: "e-private"},
     "whose mode is 'embedding', not 'rerank'"),
    ("a reranker of a provider that may train on the pieces it is sent",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private", OPEN_WEBUI_RERANKING_MODEL_VARIABLE: "r-public"},
     "_reranking_model defaults to 'r-public', which is not in 'Private-Data'"),
    ("a private transcription model",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private", OPEN_WEBUI_TRANSCRIPTION_MODEL_VARIABLE: "t-private"},
     None),
    ("a transcription model of a provider that may train on recordings",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private", OPEN_WEBUI_TRANSCRIPTION_MODEL_VARIABLE: "t-public"},
     "_transcription_model defaults to 't-public', which is not in 'Private-Data'"),
    ("a speech entry as the transcription model",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private", OPEN_WEBUI_TRANSCRIPTION_MODEL_VARIABLE: "s-private"},
     "whose mode is 'audio_speech', not 'audio_transcription'"),
    ("the router of speech, every member private",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private", OPEN_WEBUI_SPEECH_MODEL_VARIABLE: "Auto-TTS"},
     None),
    ("the router of speech, a member in the public group",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private", OPEN_WEBUI_SPEECH_MODEL_VARIABLE: "Auto-TTS"},
     "whose member 's-public' is not"),
    ("a public speech entry by name",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private", OPEN_WEBUI_SPEECH_MODEL_VARIABLE: "s-public"},
     "_speech_model defaults to 's-public', which is not in 'Private-Data'"),
    ("the router of images, whose members are in both groups",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private", OPEN_WEBUI_IMAGE_MODEL_VARIABLE: "Auto-Image"},
     None),
    ("an image entry of a provider in the public group, by name",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private", OPEN_WEBUI_IMAGE_MODEL_VARIABLE: "i-public"},
     None),
    ("a text model as the image model",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private", OPEN_WEBUI_IMAGE_MODEL_VARIABLE: "chat"},
     "whose mode is 'chat', not 'image_generation'"),
    ("the router of edits, whose members hold a prompt and a picture",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private", OPEN_WEBUI_IMAGE_EDIT_MODEL_VARIABLE: "Auto-Image-Edit"},
     None),
    ("the router of images as the image editing model",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private", OPEN_WEBUI_IMAGE_EDIT_MODEL_VARIABLE: "Auto-Image"},
     "defaults to 'Auto-Image', which is no entry of LiteLLM_config.yaml.j2"),
    ("an image generation entry as the image editing model",
     {**_OPEN_WEBUI_OFF, OPEN_WEBUI_EMBEDDING_MODEL_VARIABLE: "e-private", OPEN_WEBUI_IMAGE_EDIT_MODEL_VARIABLE: "i-public"},
     "whose mode is 'image_generation', not 'image_edit'"),
]

VOLUME_NAME_DEFAULT_CASES = [
    ("a name without the stack's prefix",
     {"Artificial_Intelligence_Docker_stack_name": "Stack",
      "Artificial_Intelligence_X_Docker_volume_name": "X_data"}, None),
    ("a name carrying the stack's prefix",
     {"Artificial_Intelligence_Docker_stack_name": "Stack",
      "Artificial_Intelligence_X_Docker_volume_name": "Stack_X_data"}, "starting with the stack's own name"),
]

# (name, document, the value both variables must hold, expected substring or None). The value is the
# parsed one, so a "$" is doubled in it: that is how the "$" render proves it arrives.
TOKEN_ARRIVES_CASES = [
    ("both variables carry the doubled value",
     agent(dict(_AGENT_ENVIRONMENT, GH_TOKEN="Ab$$cd", GITHUB_TOKEN="Ab$$cd")), "Ab$$cd", None),
    ("a single '$' arrived in one variable",
     agent(dict(_AGENT_ENVIRONMENT, GH_TOKEN="Ab$cd", GITHUB_TOKEN="Ab$$cd")), "Ab$$cd",
     "GH_TOKEN is 'Ab$cd'"),
    ("the lines are gone from the agent",
     agent(_AGENT_ENVIRONMENT), "Ab$$cd", "GH_TOKEN is missing"),
    ("the agent is gone",
     {"services": {}}, "Ab$$cd", "GITHUB_TOKEN is missing"),
]


def _agent_models(**changes):
    """The agent with every model variable on the alias, then `changes` applied; a None value removes one."""
    models = {**_AGENT_MODELS, **changes}
    return agent(dict(_AGENT_ENVIRONMENT, **{key: value for key, value in models.items() if value is not None}))


# (name, document, the alias, expected substring or None).
_AGENT_ALIAS = "code-agent"
_AGENT_MODELS = {key: _AGENT_ALIAS for key in CLAUDE_CODE_MODEL_ENVIRONMENT}
AGENT_MODEL_CASES = [
    ("every model variable carries the alias", _agent_models(), _AGENT_ALIAS, None),
    ("the Haiku variable left at another model", _agent_models(ANTHROPIC_DEFAULT_HAIKU_MODEL="flash-lite"),
     _AGENT_ALIAS, "ANTHROPIC_DEFAULT_HAIKU_MODEL is 'flash-lite'"),
    ("the Sonnet variable left at another model", _agent_models(ANTHROPIC_DEFAULT_SONNET_MODEL="sonnet"),
     _AGENT_ALIAS, "ANTHROPIC_DEFAULT_SONNET_MODEL is 'sonnet'"),
    ("the Opus variable left at another model", _agent_models(ANTHROPIC_DEFAULT_OPUS_MODEL="pro"),
     _AGENT_ALIAS, "ANTHROPIC_DEFAULT_OPUS_MODEL is 'pro'"),
    ("the subagent variable left at another model", _agent_models(CLAUDE_CODE_SUBAGENT_MODEL="haiku"),
     _AGENT_ALIAS, "CLAUDE_CODE_SUBAGENT_MODEL is 'haiku'"),
    ("the main model left at another model", _agent_models(ANTHROPIC_MODEL="claude-opus"),
     _AGENT_ALIAS, "ANTHROPIC_MODEL is 'claude-opus'"),
    ("the Haiku variable removed", _agent_models(ANTHROPIC_DEFAULT_HAIKU_MODEL=None),
     _AGENT_ALIAS, "ANTHROPIC_DEFAULT_HAIKU_MODEL is missing"),
    ("the subagent variable removed", _agent_models(CLAUDE_CODE_SUBAGENT_MODEL=None),
     _AGENT_ALIAS, "CLAUDE_CODE_SUBAGENT_MODEL is missing"),
    ("no model variable at all", agent(_AGENT_ENVIRONMENT), _AGENT_ALIAS, "ANTHROPIC_MODEL is missing"),
    ("a '$' arrived single in one variable",
     agent({**_AGENT_ENVIRONMENT, **dict.fromkeys(CLAUDE_CODE_MODEL_ENVIRONMENT, "a$$b"),
            "CLAUDE_CODE_SUBAGENT_MODEL": "a$b"}),
     "a$$b", "CLAUDE_CODE_SUBAGENT_MODEL is 'a$b'"),
    ("the agent not rendered", {"services": {}}, _AGENT_ALIAS, "service 'claude_code' is not rendered"),
]

# (name, document, the router auto mode asks, expected substring or None).
_AGENT_AUTO_MODE_MODEL = "flash-lite"
_AGENT_AUTO_MODE = {CLAUDE_CODE_AUTO_MODE_MODEL_ENVIRONMENT: _AGENT_AUTO_MODE_MODEL,
                    CLAUDE_CODE_AUTO_MODE_SERVER_ENVIRONMENT[0]: CLAUDE_CODE_AUTO_MODE_SERVER_ENVIRONMENT[1]}
AGENT_AUTO_MODE_MODEL_CASES = [
    ("the router written, the server review off", agent({**_AGENT_ENVIRONMENT, **_AGENT_AUTO_MODE}),
     _AGENT_AUTO_MODE_MODEL, None),
    ("the router missing, so auto mode asks the alias",
     agent({**_AGENT_ENVIRONMENT, CLAUDE_CODE_AUTO_MODE_SERVER_ENVIRONMENT[0]: "0"}), _AGENT_AUTO_MODE_MODEL,
     "CLAUDE_CODE_AUTO_MODE_MODEL is missing"),
    ("the alias written instead",
     agent({**_AGENT_ENVIRONMENT, **_AGENT_AUTO_MODE, CLAUDE_CODE_AUTO_MODE_MODEL_ENVIRONMENT: _AGENT_ALIAS}),
     _AGENT_AUTO_MODE_MODEL, "CLAUDE_CODE_AUTO_MODE_MODEL is 'code-agent'"),
    ("a '$' arrived single",
     agent({**_AGENT_ENVIRONMENT, **_AGENT_AUTO_MODE, CLAUDE_CODE_AUTO_MODE_MODEL_ENVIRONMENT: "a$b"}), "a$$b",
     "CLAUDE_CODE_AUTO_MODE_MODEL is 'a$b'"),
    ("the server review left on",
     agent({**_AGENT_ENVIRONMENT, CLAUDE_CODE_AUTO_MODE_MODEL_ENVIRONMENT: _AGENT_AUTO_MODE_MODEL}),
     _AGENT_AUTO_MODE_MODEL, "CLAUDE_CODE_AUTO_MODE_SERVER is None"),
    ("the server review asked for",
     agent({**_AGENT_ENVIRONMENT, **_AGENT_AUTO_MODE, CLAUDE_CODE_AUTO_MODE_SERVER_ENVIRONMENT[0]: "1"}),
     _AGENT_AUTO_MODE_MODEL, "CLAUDE_CODE_AUTO_MODE_SERVER is '1'"),
    ("the agent not rendered", {"services": {}}, _AGENT_AUTO_MODE_MODEL, "service 'claude_code' is not rendered"),
]


# --- The LiteLLM routing configuration, rendered for sets of the provider keys built from its conditions ---

LITELLM_CONFIG_TEMPLATE = "LiteLLM_config.yaml.j2"
# The provider, and the environment variable its key reaches the gateway under.
LITELLM_PROVIDERS = {
    "Gemini": "GEMINI_API_KEY",
    "Mistral": "MISTRAL_API_KEY",
    "Groq": "GROQ_API_KEY",
    "OpenRouter": "OPENROUTER_API_KEY",
    "DeepSeek": "DEEPSEEK_API_KEY",
    "Cloudflare": "CLOUDFLARE_API_KEY",
    "Zai": "ZAI_API_KEY",
    "Requesty": "REQUESTY_API_KEY",
    "NVIDIA": "NVIDIA_NIM_API_KEY",
    "Cent_AI": "CENT_AI_API_KEY",
    "Aion_Labs": "AION_LABS_API_KEY",
    "Vercel_AI_Gateway": "VERCEL_AI_GATEWAY_API_KEY",
    # Not "ANTHROPIC_API_KEY", which LiteLLM's "/anthropic" pass-through route reads to send what a caller asks there.
    "Anthropic": "ANTHROPIC_CONSOLE_API_KEY",
    "Voyage_AI": "VOYAGE_API_KEY",
    "AxForge": "AXFORGE_API_KEY",
    "Synap": "SYNAP_API_KEY",
    "BazaarLink": "BAZAARLINK_API_KEY",
    "MegaNova": "MEGANOVA_API_KEY",
    "Typhoon": "TYPHOON_API_KEY",
    "Moondream": "MOONDREAM_API_KEY",
    "SEA_LION": "SEA_LION_API_KEY",
    "Inpherio": "INPHERIO_API_KEY",
}
# The five routers: aliases, whatever the keys, of their cascade's first member, which the rendering then leaves
# out of the cascade, and absent when no member of the cascade has a key or needs none. None is an entry of the
# model list: no provider is first by construction.
LITELLM_ROUTERS = ("pro", "flash", "flash-lite", "code", "code-agent")
# The only providers whose models "code-agent" routes to, and so the ones its existence depends on.
LITELLM_CODE_AGENT_PROVIDERS = frozenset({"Gemini", "Groq", "Cloudflare", "Zai", "NVIDIA", "AxForge", "Synap"})
# The access group each entry of the model list is in, which is what lets a virtual key be limited to a type of
# models in "/ui": by "model_info.mode" -- an entry with none is a text model. A router is an alias of its head, and
# LiteLLM lets a key call an alias when the entry it resolves to is in an allowed group, so the routers follow their
# heads without a group of their own.
LITELLM_ACCESS_GROUPS = {"audio_transcription": "STT", "audio_speech": "TTS", "embedding": "Embeddings",
                         "evaluation": "Decisions", "extraction": "Extraction",
                         "image_generation": "Images", "image_edit": "Image-Edit", "video_generation": "Videos",
                         "rerank": "Rerank", "moderation": "Moderation", "ocr": "OCR"}
# The modes of the kinds of model the gateway has no router for: an entry of one is reached by its own name and
# is in no cascade, whichever it is, since a text request sent to it can only fail.
LITELLM_UNROUTED_MODES = frozenset({"video_generation", "moderation", "ocr"})
# The modes whose output is only comparable with the same model's: the vectors of two embedding models are in two
# spaces, so an entry of one is reached by its own name alone, in no cascade and behind no alias. A reranker is not
# one: a call is answered whole by one model and what a caller uses is the order it returns, which is coherent
# whichever member answered, so the rerankers have a router, and a caller that compares scores from one call to the
# next names its model.
LITELLM_OWN_NAME_MODES = {"embedding": "vectors"}
# The kinds of model that have free, callable entries and no router on purpose, each with its reason. A kind that is
# in neither this table nor LITELLM_MEDIA_ROUTERS and holds at least two free callable entries is reported by
# "litellm_kind_notices" as a NOTICE, which is how a kind with no router is noticed: an AI session that reads it
# proposes the router to the maintainer, who decides, and the kind lands here with its reason when none makes sense.
# A router makes sense only when LiteLLM's own source falls back for that call (its "single_attempt" plans do not),
# when the members answer in the same shape so that one can stand in for another, and when two or more can be called.
LITELLM_KINDS_WITHOUT_ROUTER = {
    "embedding": "the vectors of two models are in two spaces, so a fallback would change the space of a collection "
                 "already filled: an embedding model is reached by its own name alone",
    "moderation": "LiteLLM's router makes one attempt for a moderation call, with no retry and no fallback, so a "
                  "cascade would never be walked",
    "realtime": "LiteLLM's router makes one attempt for a realtime session, with no fallback, and a session is a "
                "socket held open that nothing can replay",
}
# The one exception: text models kept out of "LLM" on purpose, each group named for the key an entry reads. Such an
# entry is in that group whatever its mode, and no other entry is, so that no key holding "LLM" reaches it.
LITELLM_KEPT_APART_GROUPS = {"AION_LABS_API_KEY": "Fiction"}
# The same exception for a provider whose key also reads models that stay in "LLM": the key is named with the router whose
# members are kept apart, and an entry of that key is in the router's group exactly when it is a member of that router (its
# head or its cascade), and in the group of its mode otherwise. MegaNova's role-play models are the case: its general chat
# models and its embedding model share the key, and what is a role-play model is decided by the cascade it is routed in.
LITELLM_KEPT_APART_BY_ROUTER = {"MEGANOVA_API_KEY": "fiction"}
# The group the agent's key holds besides its routers: the members of the agent's own cascade carry it, written last,
# after their type group and their data group, and no other entry does, so that the key reaches the models that take strict tool calls and nothing
# else, fallbacks included, which LiteLLM skips when the key does not allow the member.
LITELLM_AGENT_GROUP = "Code-Agent"


def litellm_access_group(mode, reference=None, members=()):
    """The type group of an entry of this mode that reads this "api_key", written "os.environ/<VARIABLE>": the group of
    its own where the key is kept apart, or where the key is kept apart by router and "members" are the routers of the
    entry (the short ids of the routers whose head or cascade holds it)."""
    variable = reference[len("os.environ/"):] if isinstance(reference, str) else None
    router = LITELLM_KEPT_APART_BY_ROUTER.get(variable)
    return (LITELLM_KEPT_APART_GROUPS.get(variable) or (LITELLM_KEPT_APART_ROUTERS[router][1] if router in members else None)
            or LITELLM_ACCESS_GROUPS.get(mode, "LLM"))


def litellm_router_members(router_settings):
    """{model name: the short ids of the routers whose head (alias) or cascade holds it}, read from the rendered settings."""
    held = {}
    aliases = mapping(router_settings, "model_group_alias")
    for router, target in aliases.items():
        if isinstance(target, str):
            held.setdefault(target, set()).add(router)
    for item in router_settings.get("fallbacks") or []:
        if isinstance(item, dict):
            for router, members in item.items():
                for member in members if isinstance(members, list) else []:
                    if isinstance(member, str):
                        held.setdefault(member, set()).add(router)
    return held


# The routers of an endpoint that is not chat, each with the providers whose models it routes to and the
# "model_info.mode" its members carry, which no member of a text cascade may carry. A router is also served on the key of
# any other provider whose entry its cascade holds ("litellm_member_providers"), Gemini's, OpenRouter's and Vercel's
# decision models for "decision" for one, so those are not listed here: the head table must then have a term for the
# provider, or the router is absent for that key and its member is in no cascade. They are aliases of their
# cascade's head like the five above, but are kept apart from LITELLM_ROUTERS: that tuple is also the set of
# names the Claude Code agent may be given, and the agent never asks for transcription, speech, decisions or
# extraction.
LITELLM_MEDIA_ROUTERS = {
    "stt": (frozenset({"Groq", "Gemini", "MegaNova"}), "audio_transcription"),
    "tts": (frozenset({"Gemini"}), "audio_speech"),
    "decision": (frozenset({"Cloudflare"}), "evaluation"),
    "extraction": (frozenset({"Cloudflare"}), "extraction"),
    "rerank": (frozenset({"Voyage_AI", "AxForge"}), "rerank"),
    # Vercel's free tier is the one keyed provider whose image models it holds; the rest of its members need no key.
    "image": (frozenset({"Vercel_AI_Gateway"}), "image_generation"),
    # The models of Vercel's free tier that take a source image, in their own mode and group so that a key can hold edits alone.
    "image_edit": (frozenset({"Vercel_AI_Gateway"}), "image_edit"),
}
# The media routers that also hold members needing no key (OmniRoute's AI Horde models, OVHcloud AI Endpoints), which
# serve them whatever the keys: such a router is never absent, where the others exist exactly when a provider they
# route to has a key.
LITELLM_ROUTERS_WITH_KEYLESS_MEMBERS = frozenset({"image"})
# The name each router is published under, which is the one a client types and the key the rendered file
# carries. The rules below reason on the short ids above, and "litellm_logical_document" translates a rendering
# into them before any rule reads it: a failure that says 'code-agent' means "Auto-Code-Agent".
# The routers of the models kept apart: each with the providers whose models it holds, which are the only ones its
# cascade may hold and which no other cascade may hold, and the group those are in where it is a group of their own,
# the only group its cascade may hold and the only cascade that may hold that group. "paid" has none: Anthropic's
# models are in "LLM", so that a key holding it may call them by name, and kept out of every other cascade because
# a free router would spend their credit on every request and the agent, which that credit does not cover, reaches
# the free routers. Aliases of their cascade's head like the others, and kept apart from LITELLM_ROUTERS for the
# reason the media routers are: that tuple is also the set of names the Claude Code agent may be given.
LITELLM_KEPT_APART_ROUTERS = {
    "fiction": (frozenset({"Aion_Labs", "MegaNova"}), "Fiction"),
    "paid": (frozenset({"Anthropic"}), None),
}
# Every group a model is kept apart in, whichever way the tables above say it.
LITELLM_KEPT_APART_GROUP_NAMES = frozenset(LITELLM_KEPT_APART_GROUPS.values()) | frozenset(
    LITELLM_KEPT_APART_ROUTERS[router][1] for router in LITELLM_KEPT_APART_BY_ROUTER.values())
LITELLM_ROUTER_PUBLIC_NAMES = {
    "pro": "Auto-Pro",
    "flash": "Auto-Flash",
    "flash-lite": "Auto-Flash-Lite",
    "code": "Auto-Code",
    "code-agent": "Auto-Code-Agent",
    "stt": "Auto-STT",
    "tts": "Auto-TTS",
    "decision": "Auto-Decision",
    "extraction": "Auto-Extraction",
    "fiction": "Auto-Fiction",
    "paid": "Auto-Paid",
    "rerank": "Auto-Rerank",
    "image": "Auto-Image",
    "image_edit": "Auto-Image-Edit",
    "pro-private": "Auto-Pro-private",
    "flash-private": "Auto-Flash-private",
    "flash-lite-private": "Auto-Flash-Lite-private",
    "code-private": "Auto-Code-private",
}
# The routers that have a private twin, each with its twin: the twin's cascade is the router's "Private-Data" members, in
# the router's order, which "generate_cascade_order.py" writes, so that the one key that may reach private data alone
# holds the twin and never the router, whose head LiteLLM would call whatever its group. The table lives in the drift
# check, which the generator reads; the role's list of the routers that have one, and the default of the routers of
# Open WebUI's second connection, are held to it here.
LITELLM_PRIVATE_TWINS = PRIVATE_TWINS
LITELLM_PRIVATE_TWIN_ROUTERS_VARIABLE = "Artificial_Intelligence_LiteLLM_private_twin_routers"
OPEN_WEBUI_PRIVATE_DATA_ROUTERS_VARIABLE = "Artificial_Intelligence_Open_WebUI_private_data_routers"
# The names a router no longer goes by, each with the name that replaced it: the short ids, the "auto-*"
# aliases that stood beside them, and the public and short names of a router since renamed. A router keeps one
# name, since two names for one router are two cascades to keep level and a client choosing between them chooses
# by luck.
LITELLM_ROUTER_RETIRED_NAMES = {
    **{short: public for short, public in LITELLM_ROUTER_PUBLIC_NAMES.items()},
    "auto": "Auto-Flash",
    "auto-pro": "Auto-Pro",
    "auto-flash": "Auto-Flash",
    "auto-fast": "Auto-Flash",
    "auto-flash-lite": "Auto-Flash-Lite",
    "auto-code": "Auto-Code",
    "auto-tts": "Auto-TTS",
    "Auto-Claude-Code": "Auto-Code-Agent",
    "claude-code": "Auto-Code-Agent",
}
# The members of "code" that "code-agent" leaves out: its calls must be strict tool calls on at least
# 128k of context, and nothing says that of the model OmniRoute's free combo picks, nor that the anonymous AI
# Playground serves tool calls the way its model page lists them. The entries on a keyless base below are left
# out too, whatever they are: that router is reserved for keyed providers.
LITELLM_CODE_AGENT_LEAVES_OUT = frozenset({"omniroute-free-code", "omniroute-cfp-glm-4-7-flash"})
# The one entry that is neither a model nor an alias of a router: it picks one of the text routers by the complexity of
# the request and has no cascade of its own, since the router it picks has one. It is a model_list entry under the
# name a client types, served exactly when the three routers its tiers name are, and its configuration is held to
# what was measured: the tiers below, the two defaults turned off, and no scoring key, whose tuning LiteLLM
# licenses. A tier names a router by its public name, which LiteLLM reads as a model group at the request.
LITELLM_TIER_ROUTER = "Auto"
LITELLM_TIER_ROUTER_MODEL = "auto_router/complexity_router"
LITELLM_TIER_ROUTER_TIERS = {"SIMPLE": "flash-lite", "MEDIUM": "flash", "COMPLEX": "pro", "REASONING": "pro"}
LITELLM_TIER_ROUTER_SETTINGS = {"max_tokens_from_tier_model": False, "context_compaction": False}

# What the reasons of OmniRoute's routes called by name have in common.
_OMNIROUTE_BY_NAME = "no router takes it, so it is kept for whoever asks for it by name, and untried"
# The entries of a mode that has a router which are in no cascade and behind no alias on purpose, each with its
# reason: the models of a router are the ones it serves, and an entry no router reaches is a model nobody is given
# unless they name it. A specialised model (a translator, a guard, a summariser, a domain fine-tune...) is one of them
# wherever no router of its kind takes it, since the general cascades never hold one; it stays in the list all the
# same. "check_routing_document.py" holds this set to the section of "docs/ROUTING.md" that lists them.
LITELLM_CALLED_BY_NAME = {
    "gemini-flash-latest": "an alias Google moves to the latest Flash release, with no quota stated for it, kept for "
                           "whoever wants to follow releases without editing the file",
    "gemini-flash-lite-latest": "an alias Google moves to the latest Flash-Lite release, with no quota stated for it, "
                                "kept for whoever wants to follow releases without editing the file",
    "glm-4-6v-flash-zai": "a vision model whose context and tool support no page gives, so no cascade that asks for "
                          "either holds it",
    "olala-summarise-ovh": "a task-specific summary model, which no cascade holds",
    "olala-translate-ovh": "a task-specific translation model that asks for a 'source_language' field of its own, "
                           "which no cascade holds",
    "qwen3-vl-30b-ovh": "a vision model, which no cascade holds",
    "qwen2-5-vl-72b-ovh": "a vision model, which no cascade holds",
    "qwen3guard-gen-0-6b-ovh": "a guard model that answers with a verdict on a text rather than a reply",
    "qwen3guard-gen-8b-ovh": "a guard model that answers with a verdict on a text rather than a reply",
    "cosmos-reason2-8b-nvidia": "a vision model whose card declares no tool support, so no cascade that asks for "
                                "tools holds it",
    "ising-calibration-1-5-31b-nvidia": "a quantum calibration model, not a conversation model, which no cascade "
                                        "holds",
    "riva-translate-4b-instruct-v2-nvidia": "a translation model, which no cascade holds",
    "nemoguard-topic-control-8b-nvidia": "a safety filter whose card describes a verdict on a text rather than a "
                                         "reply",
    "nemotron-safety-guard-8b-v3-nvidia": "a safety filter whose card describes a verdict on a text rather than a "
                                          "reply",
    "whisper-large-v3-ovh": "a speech-to-text model on a keyless provider, untried: the speech router exists only when "
                            "a keyed provider can answer, which a keyless member would change",
    "whisper-large-v3-turbo-ovh": "the turbo version of the one above, for the same reason",
    "omniroute-aihorde-a-zovya-rpg-inpainting": "an image-editing model that needs a source image and a mask, which a "
                                                "generation request has no field for",
    "omniroute-aihorde-anything-diffusion-inpainting": "an image-editing model, for the same reason as the first of them",
    "omniroute-aihorde-deliberate-inpainting": "an image-editing model, for the same reason as the first of them",
    "omniroute-aihorde-dreamshaper-inpainting": "an image-editing model, for the same reason as the first of them",
    "omniroute-aihorde-epic-diffusion-inpainting": "an image-editing model, for the same reason as the first of them",
    "omniroute-aihorde-realistic-vision-inpainting": "an image-editing model, for the same reason as the first of them",
    "omniroute-aihorde-icomix-inpainting": "an image-editing model, for the same reason as the first of them",
    "nvr-tts-en-us-ovh": "a Riva voice with no French on a keyless provider, untried: the speech router exists only "
                         "when a keyed provider can answer, which a keyless member would change",
    "nvr-tts-es-es-ovh": "a Riva voice, for the same reason as the English one",
    "nvr-tts-it-it-ovh": "a Riva voice, for the same reason as the English one",
    "nvr-tts-de-de-ovh": "a Riva voice, for the same reason as the English one",
    "orpheus-v1-english-groq": "text to speech with no French, which the speech router asks for, and untried: no page "
                               "read confirms LiteLLM's route for this id",
    "orpheus-arabic-saudi-groq": "text to speech with no French, for the same reason as the English one",
    "gpt-oss-safeguard-20b-groq": "a safety classifier against a policy the caller gives, which answers with a verdict "
                                  "rather than a reply",
    "phonellm-mini-alpha-2-cloudflare": "a voice-agent model, which the general cascades do not hold, and no "
                                        "router of its kind exists",
    "gemma-sea-lion-v4-27b-it-cloudflare": "a fine-tune for the languages of Southeast Asia, which the general "
                                           "cascades do not hold",
    "omniroute-cfp-gemma-sea-lion-v4-27b": "the same fine-tune through OmniRoute's Cloudflare Playground, held out of "
                                           "the general cascades for the same reason",
    "gpt-oss-safeguard-120b-vercel": "a safety model for content moderation, which answers with a verdict on a text "
                                     "rather than a reply",
    "gpt-oss-safeguard-20b-vercel": "a safety classifier against a policy the caller gives, which answers with a "
                                    "verdict rather than a reply",
    "hy-mt2-lite-vercel": "a translation model with an 8,000-token context, which the general cascades do not hold",
    "hy-mt2-plus-vercel": "a translation model with an 8,000-token context, which the general cascades do not hold",
    "hy-mt2-pro-vercel": "a translation model with an 8,000-token context, which the general cascades do not hold",
    "morph-v3-fast-vercel": "a model that applies suggested code changes to a file, not a conversation model",
    "morph-v3-large-vercel": "a model that applies suggested code changes to a file, not a conversation model",
    "schematron-v2-small-vercel": "an extractor of structured data from HTML to a given JSON Schema, on the chat "
                                  "route that the extraction router, made for typed fields on a route of its own, "
                                  "does not call",
    "schematron-v2-turbo-vercel": "the same extractor as the one above, tuned for throughput, for the same reason",
    "interfaze-beta-vercel": "specialised models merged with an LLM for OCR, scraping, classification and speech to "
                             "text, which the general cascades do not hold",
    "scaledown-summarize-1-vercel": "a task-specific summarisation model, which the general cascades do not hold",
    "arrow-2-vercel": "an SVG generation model, which the general cascades do not hold",
    "arrow-2-telos-vercel": "the higher-refinement variant of the SVG generation model above, for the same reason",
    "glimpse-vercel": "a visual reasoning model for image and video understanding and captioning, which the general "
                      "cascades do not hold",
    "toast-1-vercel": "a retrieval and evidence-synthesis model over a backend the caller exposes, which the general "
                      "cascades do not hold",
    "sonar-vercel": "a search-grounded model that answers from a web search, which the general cascades do not hold",
    "ling-3-0-flash-fin-vercel": "a finance fine-tune, which the general cascades do not hold",
    "ling-3-0-flash-sante-vercel": "a health and medicine fine-tune, which the general cascades do not hold",
    "ultramarine-1-flash-vercel": "a fine-tune for knowledge work in enterprise operations, finance, law and "
                                  "consulting, which the general cascades do not hold",
    "omniroute-auto": f"the bare \"auto\" id of OmniRoute, every connected provider with a last-known-good-provider "
                      f"strategy and balanced weights: {_OMNIROUTE_BY_NAME}",
    "omniroute-lkgp": f"OmniRoute's last-known-good-provider strategy written out, the same as its bare \"auto\" id: "
                      f"{_OMNIROUTE_BY_NAME}",
    "omniroute-chat": f"OmniRoute's chat route, with no weight profile of its own: {_OMNIROUTE_BY_NAME}",
    "omniroute-best-chat": f"OmniRoute's best-chat route, with no weight profile of its own, like its chat route: "
                           f"{_OMNIROUTE_BY_NAME}",
    "omniroute-cheap": f"OmniRoute's cost-optimised profile, the cheapest model first: {_OMNIROUTE_BY_NAME}",
    "omniroute-thrifty": f"OmniRoute's cost-optimised profile with a tier overlay of its own, \"thrifty\": "
                         f"{_OMNIROUTE_BY_NAME}",
    "omniroute-fast": f"OmniRoute's latency-first profile, the one of omniroute-free-fast: {_OMNIROUTE_BY_NAME}",
    "omniroute-best-coding-fast": f"OmniRoute's best-coding-fast route, which its catalogue maps to the latency-first "
                                  f"profile of omniroute-free-fast: {_OMNIROUTE_BY_NAME}",
    "omniroute-coding": f"OmniRoute's coding profile, the one of omniroute-free-code: {_OMNIROUTE_BY_NAME}",
    **{f"omniroute-coding-{tier}": f"OmniRoute's coding category with the {tier} tier: {_OMNIROUTE_BY_NAME}"
       for tier in ("fast", "cheap", "free", "reliable")},
    "omniroute-reasoning": f"OmniRoute's reasoning category, with no tier: {_OMNIROUTE_BY_NAME}",
    "omniroute-smart": f"OmniRoute's quality-first profile with a higher exploration rate, the one of "
                       f"omniroute-free-reasoning: {_OMNIROUTE_BY_NAME}",
    "omniroute-chaos": f"OmniRoute's parallel fan-out, which sends one request to several models at once, one per "
                       f"provider, and so spends the allowance of each: {_OMNIROUTE_BY_NAME}",
    "omniroute-best-chaos": f"OmniRoute's parallel fan-out under its best-chaos name, which sends one request to "
                            f"several models at once and so spends the allowance of each: {_OMNIROUTE_BY_NAME}",
    **{f"omniroute-family-{family}": f"OmniRoute's selector of the {family} family, which sends the request to a "
                                     f"model of that family among its connected providers: {_OMNIROUTE_BY_NAME}"
       for family in ("deepseek", "gemini", "gemma", "glm", "gpt", "kimi", "llama", "minimax", "qwen")},
    **{name: f"a model of DuckDuckGo AI Chat through OmniRoute, anonymous, with no tool calls and no vision, routed "
             f"at the risk its terms state: {_OMNIROUTE_BY_NAME}"
       for name in ("omniroute-ddgw-claude-haiku-4-5",
                    "omniroute-ddgw-gpt-5-4-mini",
                    "omniroute-ddgw-gpt-5-6-luna",
                    "omniroute-ddgw-mistral-small-2603",
                    "omniroute-ddgw-tinfoil-gemma4-31b",
                    "omniroute-ddgw-tinfoil-gpt-oss-120b")},
    "toolcall-free": "a model that returns tool calls only, never text, by its card or its id, confirmed by a person on 2026-12-09: a specialised model, which the general cascades do not hold",
    "toolcall-kilo": "a model that returns tool calls only, never text, by its card or its id, confirmed by a person on 2026-12-09: a specialised model, which the general cascades do not hold",
    "gliner2-pii-nvidia": "an extractor of structured data, by its card or its id, confirmed by a person on 2026-12-09: a specialised model, which the general cascades do not hold",
    "toolcall-vercel": "a model that returns tool calls only, never text, by its card or its id, confirmed by a person on 2026-12-09: a specialised model, which the general cascades do not hold",
    "ovisocr3-axforge": "an OCR model served on the chat route, which reads a page picture, by its card or its id, confirmed by a person on 2026-12-11: a specialised model, which the general cascades do not hold",
    "typhoon-v2-5-30b-a3b-instruct-typhoon": "a language model tuned for Thai, which the general cascades do not hold",
    "typhoon-ocr-typhoon": "an OCR model served on the chat route, which reads a page picture and is no conversation model",
    "typhoon-ocr-v1-5-typhoon": "an OCR model served on the chat route, for the same reason as the first of them",
    "typhoon-ocr-preview-typhoon": "an OCR model served on the chat route, for the same reason as the first of them",
    "typhoon-asr-realtime-typhoon": "a speech-to-text model for Thai alone, which \"Auto-STT\" does not hold",
    "moondream3-preview-moondream": "a vision-language model tuned for detection, pointing, OCR and structured outputs on an image, "
                                    "which the general cascades do not hold",
    "qwen-sea-lion-v4-5-27b-it-sea-lion": "a chat model tuned for the languages of Southeast Asia, which the general cascades do not hold",
    "gemma-sea-lion-v4-27b-it-sea-lion": "a model tuned for a domain or a language, by its card or its id, confirmed by a person on 2026-12-13: a specialised model, which the general cascades do not hold",
    "nemotron-sea-lion-v4-8-120b-a12b-sea-lion": "a model tuned for a domain or a language, by its card or its id, confirmed by a person on 2026-12-13: a specialised model, which the general cascades do not hold",
    "qwen-sea-lion-v5-27b-sea-lion": "a model tuned for a domain or a language, by its card or its id, confirmed by a person on 2026-12-13: a specialised model, which the general cascades do not hold",
    "qwen-sea-lion-v5-397b-a17b-plus-nvfp4-sea-lion": "a model tuned for a domain or a language, by its card or its id, confirmed by a person on 2026-12-13: a specialised model, which the general cascades do not hold",
    "arrow-2-5-vercel": "an SVG or image-description generator, by its card or its id, confirmed by a person on 2026-12-16: a specialised model, which the general cascades do not hold",
    "arrow-2-5-telos-vercel": "an SVG or image-description generator, by its card or its id, confirmed by a person on 2026-12-16: a specialised model, which the general cascades do not hold",
}
# The egress relay: the compose service every source whose free limit is counted per public address is reached
# through, the port its configuration listens on, and the base the entries of each source name, a prefix per source.
# It drops the Authorization header OVHcloud refuses, which LiteLLM cannot omit and an empty value does not do, and,
# with a secondary egress, sends a request one of them refused for quota again from another address.
EGRESS_RELAY_SERVICE = "egress_relay"
EGRESS_RELAY_PORT = 8080
EGRESS_RELAY_BASES = {
    "OVHcloud": f"http://{EGRESS_RELAY_SERVICE}:{EGRESS_RELAY_PORT}/ovhcloud/v1",
    "Kilo": f"http://{EGRESS_RELAY_SERVICE}:{EGRESS_RELAY_PORT}/kilo/api/v1",
    "OmniRoute": f"http://{EGRESS_RELAY_SERVICE}:{EGRESS_RELAY_PORT}/omniroute/v1",
}
OVHCLOUD_RELAY_BASE = EGRESS_RELAY_BASES["OVHcloud"]
# The addresses an entry would reach each source at without the relay, which it must not: past the relay, a request
# never fails over to the secondary egress, and OVHcloud refuses it outright.
EGRESS_RELAY_BYPASSED_BASES = {
    "OVHcloud": "https://oai.endpoints.kepler.ai.cloud.ovh.net/",
    "Kilo": "https://ai-gateway.kilo.ai/",
    "OmniRoute": "http://omniroute:",
}
OVHCLOUD_DIRECT_BASE = "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1"
# The bases of the keyless gateways, which an entry reaches with a literal marker as its key: the relay's, and the
# entry never names the endpoint itself.
LITELLM_KEYLESS_BASES = {
    "Kilo": EGRESS_RELAY_BASES["Kilo"],
    "OVHcloud": EGRESS_RELAY_BASES["OVHcloud"],
}
# The gateways among them whose entry blanks the Authorization header: Kilo's answered 401 to the placeholder sent as
# a bearer token and serves a call whose header is empty or absent. The others carry no header of their own.
LITELLM_BLANKED_AUTHORIZATION = frozenset({"Kilo"})
# The model prefixes of the providers that cut an answer short when the request names no limit: Cloudflare's model
# pages give 256 tokens as the default of most of its text models, which empties the answer of one that reasons
# first, and Groq's models were measured stopping at 2,048 or 3,072. A text entry of theirs states its own limit,
# as "max_tokens" or "max_completion_tokens".
LITELLM_SHORT_DEFAULT_ANSWER_PREFIXES = ("cloudflare/", "groq/")
# The entries that LiteLLM calls through the OpenAI client: that client retries a failed call twice by itself, below the
# router's "num_retries", unless the entry sets "max_retries" to 0. The template's header gives the measure.
LITELLM_OPENAI_CLIENT_PREFIX = "openai/"
# LiteLLM drops "max_retries" before it reaches the client of these providers, which retry twice as well, unless the
# entry also lists it in "allowed_openai_params". A workaround, which goes once LiteLLM honours the parameter for them.
LITELLM_RETRIES_FILTERED_PREFIXES = ("nvidia_nim/", "zai/")
# A member of a text cascade declares the context window its provider serves it with, "model_info.max_input_tokens":
# the router's pre-call checks skip without a call a member a request does not fit, and call blindly one that declares
# none. The entries that pick their model at run time have no window of their own: OmniRoute's routes and
# OpenRouter's free router, told apart by their model or their base.
LITELLM_RUN_TIME_ROUTER_MODELS = ("openrouter/openrouter/",)
LITELLM_RUN_TIME_ROUTER_BASES = (EGRESS_RELAY_BASES["OmniRoute"],)
# The members whose provider publishes no window, each with where it was looked for. A row whose entry is gone is
# refused, and the drift run's deletion takes it out with the entry. The pull requests of additions write a row for a
# member whose catalogue states none, for a person to replace by the window the provider's page gives; they find the
# table by its first line and its last, a line "}" alone, which have to stay written so.
LITELLM_WINDOW_UNPUBLISHED = {
    "glm-5-3-flash-nvidia": "NVIDIA's model card is drawn in the browser and its API's model list carries no limit "
                            "(read 2026-11-24)",
    "gemma-3-4b-nvidia": "NVIDIA's model card is drawn in the browser and its API's model list carries no limit "
                         "(read 2026-11-24)",
    "gemma-3-12b-nvidia": "NVIDIA's model card is drawn in the browser and its API's model list carries no limit "
                          "(read 2026-11-24)",
    "inkling-2-small-nvidia": "the catalogue of NVIDIA, read by the drift run that proposed it, states no window: to be read on the provider's page",
    "gemma-4-26b-a4b-axforge": "the catalogue of AxForge, read by the drift run that proposed it, states no window: to be read on the provider's page",
    "inkling-2-mini-axforge": "the catalogue of AxForge, read by the drift run that proposed it, states no window: to be read on the provider's page",
    "nemotron-3-5-lightning-axforge": "the catalogue of AxForge, read by the drift run that proposed it, states no window: to be read on the provider's page",
    "phi-4-axforge": "the catalogue of AxForge, read by the drift run that proposed it, states no window: to be read on the provider's page",
    "qwen4-35b-a3b-axforge": "the catalogue of AxForge, read by the drift run that proposed it, states no window: to be read on the provider's page",
    "inkling-2-mini-nvidia": "the catalogue of NVIDIA, read by the drift run that proposed it, states no window: to be read on the provider's page",
    "qwen4-35b-a3b-nvidia": "the catalogue of NVIDIA, read by the drift run that proposed it, states no window: to be read on the provider's page",
    "deepseek-v4-1-flash-axforge": "the catalogue of AxForge, read by the drift run that proposed it, states no window: to be read on the provider's page",
}


def orphan_table_rows(named, declared, windows):
    """[failure] for each key of "declared" (LITELLM_CALLED_BY_NAME) and of "windows" (LITELLM_WINDOW_UNPUBLISHED) that
    is no entry of "named", the names the renderings have: a row left behind by a deletion, which the next addition of
    the same model would write a second time."""
    failures = []
    for table, label, advice in (
            (declared, "LITELLM_CALLED_BY_NAME",
             "drop it from the set, and from the section of docs/ROUTING.md that lists the entries called by name"),
            (windows, "LITELLM_WINDOW_UNPUBLISHED", "drop its row")):
        for name in table:
            if name not in named:
                failures.append(f"[LiteLLM config] {label} declares {name!r}, which no rendering has as an entry: {advice}")
    return failures


# The tables the drift run edits by line, which a duplicate key would silently collapse in the dict literal.
LITELLM_ROW_TABLES = ("LITELLM_CALLED_BY_NAME", "LITELLM_WINDOW_UNPUBLISHED")


def duplicate_table_keys(source):
    """[failure] for each key written twice in the dict literal of one of LITELLM_ROW_TABLES, read from the script's own
    source: Python keeps the last and says nothing, so a row a pull request wrote again would pass unseen."""
    failures = []
    for node in ast.parse(source).body:
        targets = [node.target] if isinstance(node, ast.AnnAssign) else getattr(node, "targets", [])
        if not isinstance(getattr(node, "value", None), ast.Dict):
            continue
        for target in targets:
            if isinstance(target, ast.Name) and target.id in LITELLM_ROW_TABLES:
                seen = set()
                for key in node.value.keys:
                    if isinstance(key, ast.Constant) and key.value in seen:
                        failures.append(f"[LiteLLM config] {target.id} writes {key.value!r} twice: drop the second row")
                    seen.add(key.value if isinstance(key, ast.Constant) else None)
    return failures


def positive_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0

# The "reasoning_effort" values each model takes, by what LiteLLM is given for it: the "model" of an entry and
# its "api_base", since one id behind two gateways is two translations, and so two sets of values. A value
# outside its model's set is refused by the provider, or by LiteLLM before the request leaves, as an
# immediate 400: the entry is then never used, and the cascade moves on without a word. So an entry that sets
# a level must find its model here and the level among its values. A model with no values says why: an entry
# of it sets none. The paid providers' models are left out on purpose, since a level is never forced on them.
# The models of the providers that count tokens (Groq, Aion Labs, Cloudflare) stay: no entry sets a level there,
# but the rows say what the models take, for whoever sets one by hand.
# Each set is what the provider's own page gives, cut to what LiteLLM forwards unchanged (its source, read
# 2026-11-24): for Gemini 3 and later it sends the level as Google's thinking level, "xhigh" only for a model
# its map flags for it, and "minimal" as "low" for a model its map refuses it for; for an older Gemini or a
# Gemma it sends a thinking budget instead; for OpenRouter it sends "max" as "xhigh"; for an "openai/" entry of
# a model it does not know it sends the value as it is.
_GEMINI_LEVELS = ("ai.google.dev/gemini-api/docs/thinking, read "
                  "2026-11-24, as LiteLLM sends them as thinking levels")
_GEMINI_BUDGET = ("LiteLLM sends a thinking budget for this model, where Google's thinking page (read 2026-11-24) "
                  "gives levels only, and nothing read says the budget is taken")
_GROQ = "console.groq.com/docs/reasoning, read 2026-11-24"
_OPENROUTER = ('"reasoning.supported_efforts" of openrouter.ai/api/v1/models, read 2026-11-24, without "max", '
               'which LiteLLM sends to OpenRouter as "xhigh"')
_OPENROUTER_NONE = ('openrouter.ai/api/v1/models, read 2026-11-24, gives no "supported_efforts" for this model, and '
                    'no "reasoning_effort" among its "supported_parameters"')
_KILO = ('"opencode.reasoning_options" of ai-gateway.kilo.ai/api/v1/models, read 2026-11-24, with '
         '"reasoning_effort" among the model\'s "supported_parameters"')
_KILO_NO_FIELD = ('ai-gateway.kilo.ai/api/v1/models, read 2026-11-24, gives effort values but no "reasoning_effort" '
                  'among the model\'s "supported_parameters", and that field is the one LiteLLM sends')
_KILO_NONE = "ai-gateway.kilo.ai/api/v1/models, read 2026-11-24, gives no effort values for this model, a toggle at most"
_REQUESTY = ('"reasoning.supported_efforts" of router.eu.requesty.ai/v1/models, read 2026-11-24, and the Reasoning '
             'page of the Requesty docs, which says a level the model lacks is replaced by the nearest one')
_OVHCLOUD = ("neither the models list of the endpoint nor the OVHcloud AI Endpoints catalogue page, read 2026-11-24, "
             "says which values the model takes")
_AION = '"reasoning_effort.levels" of api.aionlabs.ai/v1/models, read 2026-11-24'
_CLOUDFLARE_FORCED = ('a call through the gateway with "allowed_openai_params" on 2026-11-24, where "low" and "high" '
                      'changed the length of the reasoning, and the model page, which gives "medium" as its default')
_KILO_BASE = LITELLM_KEYLESS_BASES["Kilo"]
_OVHCLOUD_BASE = LITELLM_KEYLESS_BASES["OVHcloud"]
_REQUESTY_BASE = "https://router.eu.requesty.ai/v1"
_AION_BASE = "https://api.aionlabs.ai/v1"
_ALL_SIX = ("none", "low", "medium", "high", "xhigh", "max")
LITELLM_REASONING_EFFORTS = {
    ("gemini/gemini-4-hydrogen", None): (("low", "medium", "high", "xhigh"), _GEMINI_LEVELS),
    ("gemini/gemini-3.8-flash", None): (("low", "medium", "high"), _GEMINI_LEVELS),
    ("gemini/gemini-3.6-flash", None): (("minimal", "low", "medium", "high"), _GEMINI_LEVELS),
    ("gemini/gemini-3.5-flash-lite", None): (("minimal", "low", "medium", "high"), _GEMINI_LEVELS),
    ("gemini/gemini-3.1-flash-lite", None): (("minimal", "low", "medium", "high"), _GEMINI_LEVELS),
    ("gemini/gemini-3-flash-preview", None): (("minimal", "low", "medium", "high"), _GEMINI_LEVELS),
    ("gemini/gemini-3.7-flash", None): ((), "Google's thinking page, read 2026-11-24, has no row for this model"),
    ("gemini/gemini-2.5-flash", None): ((), _GEMINI_BUDGET),
    ("gemini/gemini-2.5-flash-lite", None): ((), _GEMINI_BUDGET),
    ("gemini/gemma-4-31b-it", None): ((), _GEMINI_BUDGET),
    ("gemini/gemma-4-26b-a4b-it", None): ((), _GEMINI_BUDGET),
    ("groq/openai/gpt-oss-120b", None): (("low", "medium", "high"), _GROQ),
    ("groq/openai/gpt-oss-20b", None): (("low", "medium", "high"), _GROQ),
    ("groq/qwen/qwen3.8-27b", None): (("none", "default", "low", "medium", "high"), _GROQ),
    ("openrouter/nvidia/nemotron-3-ultra-550b-a55b:free", None): (("none", "medium", "high"), _OPENROUTER),
    ("openrouter/particle-ai/particle-1:free", None): (("none", "minimal", "low", "medium", "high", "xhigh"), _OPENROUTER),
    ("openrouter/baidu/ernie-5.5-flash-preview:free", None): (("high",), _OPENROUTER),
    **{(f"openrouter/{model}", None): ((), _OPENROUTER_NONE) for model in (
        "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free", "nvidia/nemotron-3.5-lightning:free",
        "nvidia/nemotron-3.5-super-vl:free", "google/gemma-4-31b-it:free", "google/gemma-4-26b-a4b-it:free",
        "liquid/lfm-3-1.7b:free")},
    ("openrouter/openrouter/free", None): ((), "OpenRouter's free router picks a model per request, so no set of values is its"),
    ("openai/nvidia/nemotron-3-ultra-550b-a55b:free", _KILO_BASE): (("none", "medium", "high"), _KILO),
    ("openai/particle-ai/particle-1:free", _KILO_BASE): (("none", "minimal", "low", "medium", "high", "xhigh", "max"), _KILO),
    ("openai/baidu/ernie-5.5-flash-preview:free", _KILO_BASE): (("high",), _KILO),
    ("openai/reflection/beam-free", _KILO_BASE): ((), _KILO_NO_FIELD),
    ("openai/stealth/glyph-cluster", _KILO_BASE): ((), _KILO_NO_FIELD),
    **{(f"openai/{model}", _KILO_BASE): ((), _KILO_NONE) for model in (
        "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free", "nvidia/nemotron-3.5-lightning:free",
        "nvidia/nemotron-3.5-super-vl:free", "liquid/lfm-3-1.7b:free", "recursive/flint-v1.0:free")},
    ("openai/nvidia/nemotron-3-ultra-550b-a55b", _REQUESTY_BASE): (_ALL_SIX, _REQUESTY),
    ("openai/nvidia/nemotron-3-nano-omni-30b-a3b-reasoning", _REQUESTY_BASE): (_ALL_SIX, _REQUESTY),
    ("openai/nvidia/nemotron-3.5-lightning-30b-a3b", _REQUESTY_BASE): (_ALL_SIX, _REQUESTY),
    ("openai/google/gemma-4-31b-it", _REQUESTY_BASE): (("high",), _REQUESTY),
    **{(f"openai/{model}", _OVHCLOUD_BASE): ((), _OVHCLOUD) for model in (
        "DeepSeek-V4.1-Flash-1017", "Qwen3.5-397B-A17B", "gpt-oss-120b", "Qwen3.8-27B", "qwen3.6-35b-a3b",
        "nemotron3-omni-30b", "Mistral-Small-3.2-24B-Instruct-2506", "gpt-oss-20b", "gemma-4-26b-a4b",
        "nemotron3-nano-30b", "Qwen3.5-9B", "Olala-v1.0-mini-7A1B", "laguna-xs-2.1")},
    ("openai/hy4-flash:free", "https://api.cent-ai.dev/v1"): (
        (), "no page of Cent AI read on 2026-11-24 says which values the model takes"),
    **{(f"openai/aion-labs/{model}", _AION_BASE): (("low", "high", "max"), _AION) for model in (
        "aion-3.5", "aion-3.5-mini")},
    **{(f"openai/aion-labs/{model}", _AION_BASE): (("none", "low", "medium", "high", "max"), _AION) for model in (
        "aion-3.0", "aion-3.0-mini", "aion-2.0")},
    ("openai/aion-labs/aion-rp-llama-3.1-8b", _AION_BASE): ((), _AION + ": it does not reason"),
    **{(f"cloudflare/@cf/openai/{model}", None): (("low", "medium", "high"), _CLOUDFLARE_FORCED) for model in (
        "gpt-oss-120b", "gpt-oss-20b")},
}
# The LiteLLM providers that do not forward a "reasoning_effort" of their own: with "drop_params" on, it is dropped
# without a word, so a level set on one of their entries never reaches the model, unless the entry names it in
# "allowed_openai_params", which makes LiteLLM send it as it is.
LITELLM_EFFORT_NOT_FORWARDED = {
    "nvidia_nim": "LiteLLM's nvidia_nim provider lists no reasoning_effort among the parameters it forwards",
    "cloudflare": "LiteLLM's cloudflare provider lists no reasoning_effort among the parameters it forwards",
    "zai": "LiteLLM's zai provider forwards \"thinking\", on or off, and no reasoning_effort",
}


def check_litellm_reasoning_efforts(entries, state, failures):
    """Hold the static "reasoning_effort" of each entry to the values its model takes, per
    LITELLM_REASONING_EFFORTS and LITELLM_EFFORT_NOT_FORWARDED. An entry that sets none is not judged."""
    for entry in entries:
        parameters = mapping(entry, "litellm_params")
        effort = parameters.get("reasoning_effort")
        if effort is None:
            continue
        name, model = entry.get("model_name"), parameters.get("model")
        provider = model.split("/", 1)[0] if isinstance(model, str) else None
        forced = "reasoning_effort" in (parameters.get("allowed_openai_params") or [])
        if provider in LITELLM_EFFORT_NOT_FORWARDED and not forced:
            failures.append(
                f"[{state}] the entry {name!r} sets reasoning_effort {effort!r}, which never reaches its model: "
                f"{LITELLM_EFFORT_NOT_FORWARDED[provider]}, so it is dropped without a word unless allowed_openai_params "
                "names it"
            )
            continue
        known = LITELLM_REASONING_EFFORTS.get((model, parameters.get("api_base")))
        if known is None:
            failures.append(
                f"[{state}] the entry {name!r} sets reasoning_effort {effort!r}, and its model {model!r} has no row in "
                "LITELLM_REASONING_EFFORTS: a value its model does not take is an immediate 400 and the entry is never "
                "used, so a level is set only where the values the model takes are known"
            )
        elif effort not in known[0]:
            failures.append(
                f"[{state}] the entry {name!r} sets reasoning_effort {effort!r}, which its model {model!r} does not "
                f"take ({', '.join(known[0]) or 'no value'}, per {known[1]}): the request is refused at once and the "
                "entry is never used"
            )


# What each provider does with the data sent to it, as two groups an entry carries after its type group. A key for
# sensitive work is given "Private-Data" by name: a LiteLLM group is an allow-list, so "Public-Data-Only" is a label
# that no key is given. A provider is "Private-Data" only when ALL hold, read in its own terms on the tier the
# gateway uses: no training or product improvement on prompts and outputs; no human review beyond what abuse
# monitoring flags; nothing kept beyond processing, or beyond a short stated abuse-monitoring period; an operator
# that is a known company bound by those terms (no volunteer or decentralised network); processing in the EU or
# Switzerland, or under terms with GDPR-equivalent guarantees. Anything else, and a provider whose terms could not
# be read, is "Public-Data-Only". Each row is (group, why, the page and the day it was read), and docs/GATEWAY.md holds
# the same table with the sentences.
LITELLM_DATA_PRIVATE = "Private-Data"
LITELLM_DATA_PUBLIC = "Public-Data-Only"
LITELLM_DATA_GROUP_NAMES = (LITELLM_DATA_PRIVATE, LITELLM_DATA_PUBLIC)
LITELLM_DATA_GROUPS = {
    "GEMINI_API_KEY": (
        LITELLM_DATA_PRIVATE,
        "in the EEA, Switzerland and the UK the terms of Paid Services apply to unpaid quota too: not used to improve "
        "products, processed as a processor under Google's data processing addendum, logged for abuse monitoring "
        "for 55 days at most (human access to flagged content only)",
        "aistudio.google.com/docs/terms, aistudio.google.com/docs/usage-policies, 2026-11-24"),
    "MISTRAL_API_KEY": (
        LITELLM_DATA_PRIVATE,
        "a French company: no training on customer data or outputs unless the account opts in (the opt-out toggle of "
        "the admin panel must be off) or a Labs or Preview model is used, processor under a data processing "
        "addendum, abuse monitoring excluded under zero data retention",
        "legal.mistral.ai/terms/commercial-terms-of-service, legal.mistral.ai/terms/data-processing-addendum, "
        "2026-11-24"),
    "CLOUDFLARE_API_KEY": (
        LITELLM_DATA_PRIVATE,
        "no training on customer content, none kept beyond what a request needs, processor under a data processing "
        "addendum with standard contractual clauses and the Data Privacy Framework",
        "developers.cloudflare.com/workers-ai/platform/data-usage, www.cloudflare.com/cloudflare-customer-dpa, 2026-11-24"),
    "AION_LABS_API_KEY": (
        LITELLM_DATA_PRIVATE,
        "a Polish company: the content of requests is not stored and not used to train models, GDPR safeguards for "
        "transfers; where it is processed is not stated",
        "aionlabs.ai/privacy, 2026-11-24"),
    "VOYAGE_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "Voyage may use the content sent to it 'to train, improve, and otherwise further develop the Service' until "
        "the account opts out, and the opt-out needs a payment method on file and an organization administrator, "
        "applies only to content sent afterwards, and cannot be turned back on in the dashboard",
        "www.voyageai.com/privacy, docs.voyageai.com/docs/faq, 2026-11-24"),
    "AXFORGE_API_KEY": (
        LITELLM_DATA_PRIVATE,
        "an Irish company (AxForge LTD) acting as processor for the content sent through the API, processed in "
        "Stockholm: 'never used to train, fine-tune or evaluate any AxForge model. No exception', 'never written to "
        "disk, logs or backups', kept only in a model server's memory until overwritten or the nightly restart",
        "axforge.ai/privacy.html, axforge.ai/terms.html, 2026-11-24"),
    "SYNAP_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "a US company (Linkrra LLC, Wyoming) whose privacy policy and catalogue say prompts are not used to train models "
        "and no prompt or answer text is stored, but whose models run on GPUs rented from cloud marketplaces (Vast.ai) "
        "that belong to the hosts who list them, which it says it 'cannot audit', and whose zero-retention rests on a "
        "policy promise ('operator_audit': 'policy_promise'): not a known processor on EU or equivalent terms",
        "synap402.com/privacy.html, the 'privacy' block of synap402.com/v1/models, 2026-12-12"),
    "BAZAARLINK_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "a Taiwanese company founded in 2026 that relays requests to upstream providers whose own policies apply: its "
        "privacy policy says it does not train on request content but that some upstream providers may use inputs and "
        "outputs for training, and it cannot guarantee how they use them; the catalogue marks none of the free models "
        "zero-retention, and one of them says its maker may use prompts and outputs to improve its models",
        "bazaarlink.ai/en/privacy, api.bazaarlink.ai/v1/models, 2026-12-12"),
    "MEGANOVA_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "an American company (Nebula Nova Inc., Delaware) whose privacy policy says nothing of whether content sent through "
        "its API is used to train models and keeps personal information for as long as it finds necessary, with no period, "
        "and whose site terms give it permission to use content that users submit to it in various ways; with no "
        "statement to hold it to, it is Public-Data-Only, as is any provider whose terms say nothing of training",
        "docs.meganova.ai/legal-docs/privacy-policy and docs.meganova.ai/legal-docs/terms-of-service, 2026-12-12"),
    "TYPHOON_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "SCB 10X, the venture arm of Siam Commercial Bank, whose FAQ says it collects usage data from the API to improve the "
        "model and the API and never shares it with third parties, without saying that prompts and outputs are excluded or "
        "for how long anything is kept; its privacy notice follows Thai law and names no processing region, and no terms "
        "page was found",
        "docs.opentyphoon.ai/en/faq and opentyphoon.ai/privacy, 2026-12-12"),
    "MOONDREAM_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "M87 Labs, Inc., a California company: its terms promise not to train any model on customer content or outputs and "
        "to keep content no longer than necessary, but give no retention period, reserve the right to monitor or review "
        "customer content with no limit to abuse, and its privacy policy says all processing and storage is in the United "
        "States, so the condition of processing in the EU or Switzerland, or under GDPR-equivalent terms, is not met, and the "
        "ones on review and on a stated retention are not established either",
        "moondream.ai/terms (sections 5.2 and 5.6) and moondream.ai/privacy (sections 6.3 and 6.5), 2026-12-12"),
    "SEA_LION_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "AI Singapore, a non-profit funded by Singapore's National Research Foundation, whose terms of use say it may use "
        "the content to provide, maintain, develop and improve its services, which leaves training open; its privacy policy "
        "states no retention period for the API, and Singapore is neither the European Union nor Switzerland",
        "sea-lion.ai/terms-of-use and sea-lion.ai/privacy-policy, 2026-12-12"),
    "INPHERIO_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "a prompt is processed in plaintext on the consumer device of whoever serves the model, a stranger to the gateway; "
        "the people serving the models are contractually forbidden from storing or inspecting a prompt, but Inpherio's terms "
        "say one who controls the machine can technically observe the plaintext, and tell buyers to send only what they "
        "would email a stranger",
        "inpherio.co.uk/privacy and inpherio.co.uk/terms, 2026-12-12"),
    "OVHcloud": (
        LITELLM_DATA_PRIVATE,
        "hosted in the European Union, never used for training, only billing data kept; the page describes the service "
        "with a key, and that anonymous access is held to it is stated only as 'we do not store user data'",
        "www.ovhcloud.com/en/public-cloud/ai-endpoints, docs.ovhcloud.com ai-endpoints-getting-started, 2026-11-24"),
    "GROQ_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "no training under its services agreement, but customer data is retained in the United States, abuse and "
        "reliability logs are kept for 30 days, and the terms say nothing of human review or of the free tier",
        "console.groq.com/docs/your-data, console.groq.com/docs/legal/services-agreement, 2026-11-24"),
    "DEEPSEEK_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "stored in the People's Republic of China, inputs used 'to improve and develop the Services and to train and "
        "improve our technology', kept while the account exists",
        "cdn.deepseek.com/policies/en-US/deepseek-privacy-policy.html, 2026-11-24"),
    "OPENROUTER_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "the ':free' models are served by upstream providers that 'may use your Inputs and Outputs for model training "
        "or improvement'; OpenRouter does not choose them by their data policy",
        "openrouter.ai/privacy, openrouter.ai/docs/guides/privacy/provider-logging, 2026-11-24"),
    "ZAI_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "API content is not used to improve the services without agreement and not stored under its data processing "
        "addendum, but it is processed 'generally in Singapore', no GDPR transfer mechanism is stated, and that "
        "addendum is written for business and enterprise users, which a free account may not be",
        "docs.z.ai/legal-agreement/privacy-policy, docs.z.ai/legal-agreement/terms-of-use, 2026-11-24"),
    "REQUESTY_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "the gateway is in Frankfurt and keeps no bodies, but the free models are relayed to an upstream provider "
        "nothing says is in the EU or does not train, and Requesty's own terms were not read",
        "the pages of the documentation of Requesty, 2026-11-22 and 2026-11-24"),
    "NVIDIA_NIM_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "trial terms: 'User Content and Generated Content' collected 'to improve NVIDIA products and services, "
        "including AI models', personal data forbidden, no production use",
        "NVIDIA API Trial Terms of Service, sections 3.3 and 4.3, 2026-11-24"),
    "CENT_AI_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "run by an individual under draft terms (version 0.1), databases in Malaysia, relaying to third-party "
        "providers whose own practices apply",
        "cent-ai.dev/legal/terms and cent-ai.dev/legal/privacy, 2026-11-24"),
    "Kilo": (
        LITELLM_DATA_PUBLIC,
        "free models may log prompts and outputs 'to improve their services', NVIDIA's are 'trial use only - do not "
        "submit personal or confidential data'; a licence to use customer data to improve the services",
        "kilo.ai/docs/gateway/models-and-providers, kilo.ai/terms, 2026-11-24"),
    "OmniRoute": (
        LITELLM_DATA_PUBLIC,
        "a local router that sends each request to whichever keyless free provider answers, none of them chosen or read; "
        "the entries that name a model reach the one provider the name gives (Cloudflare's anonymous AI Playground, "
        "AI Horde's volunteers), whose handling of prompts was not read",
        "github.com/diegosouzapw/OmniRoute, 2026-11-24"),
    "VERCEL_AI_GATEWAY_API_KEY": (
        LITELLM_DATA_PUBLIC,
        "Vercel's own terms were not read, and the catalogue says per model whether the model's provider commits to "
        "no training ('no_training') and to no retention ('zdr'), which varies from model to model and was not "
        "collected entry by entry: a provider whose terms could not be read is Public-Data-Only",
        "ai-gateway.vercel.sh/v1/models, 2026-11-24"),
    "ANTHROPIC_CONSOLE_API_KEY": (
        LITELLM_DATA_PRIVATE,
        "'Anthropic may not train models on Customer Content from Services'; API inputs and outputs deleted within 30 "
        "days, kept up to 2 years only when flagged as violating the Usage Policy, no personnel reading them by "
        "default; processed under a data processing addendum with standard contractual clauses, the contracting "
        "entity being Anthropic Ireland for a customer in the EEA, Switzerland or the UK",
        "www.anthropic.com/legal/commercial-terms, privacy.claude.com articles 7996866 and 15425996, "
        "www.anthropic.com/legal/data-processing-addendum, 2026-11-25"),
    # Providers of the drift script's additions with no active entry: nothing was read, hence nothing allowed.
    "CEREBRAS_API_KEY": (LITELLM_DATA_PUBLIC, "no entry is active and its terms were not read", "none"),
    "SAMBANOVA_API_KEY": (LITELLM_DATA_PUBLIC, "no entry is active and its terms were not read", "none"),
}
# Whether a provider's API is usable at no cost at all, which is what the free routers are made of. An active entry of
# a provider with no free tier is refused in every cascade but the router of the models paid from a credit, since a
# free router would send it requests that can only fail (a 402, from an account with no balance) or spend a balance
# nobody meant to spend; it is commented out instead, with its reason, until the provider offers a free tier. Each row
# is (free, why, the page and the day it was read); the keyless gateways are free by construction and have no row.
LITELLM_FREE_API_TIER = {
    "GEMINI_API_KEY": (True, "a free tier counted per Google project and per model", "ai.google.dev/gemini-api/docs/rate-limits, 2026-11-22"),
    "MISTRAL_API_KEY": (
        False,
        "the free mode does not include API access and a key needs billing activated; called through the deployed "
        "gateway with one message, Mistral Small and Codestral both answered 402 'You need a "
        "subscription to access this API'",
        "docs.mistral.ai/admin/billing-usage/usage-limits, 2026-11-29"),
    "GROQ_API_KEY": (True, "a free plan with its own limits", "console.groq.com/docs/rate-limits, 2026-09-27"),
    "OPENROUTER_API_KEY": (True, "the :free models, 20 requests a minute and 50 a day", "openrouter.ai/docs/api_reference/limits, 2026-09-27"),
    "DEEPSEEK_API_KEY": (
        False,
        "billed per token from a topped-up balance and no model is free; called through the deployed gateway with one "
        "message, it answered 402 'Insufficient Balance'",
        "api-docs.deepseek.com/quick_start/pricing, 2026-11-29"),
    "CLOUDFLARE_API_KEY": (True, "10,000 neurons a day for the whole account, every model but the few its pricing note says need a paid billing method", "developers.cloudflare.com/workers-ai/platform/pricing/, 2026-12-01"),
    "ZAI_API_KEY": (True, "free models, with limits shown in the account's console only", "docs.z.ai, 2026-11-22"),
    "REQUESTY_API_KEY": (True, "free models, 200 requests a day for a new organization", "Free models page of the Requesty docs, 2026-11-22"),
    "NVIDIA_NIM_API_KEY": (True, "the API trial, 40 requests a minute", "NVIDIA API Catalog account page, 2026-11-22"),
    "CENT_AI_API_KEY": (
        False,
        "every model is billed from a prepaid balance or a one-time pack; the free period the home page announced until "
        "Nov 30 is over and the ':free' id of Hy4 Flash is gone from the catalogue; the daily 'event' model changes "
        "every day and cannot be routed",
        "cent-ai.dev home page, cent-ai.dev/pricing and cent-ai.dev/event, 2026-12-02"),
    "AION_LABS_API_KEY": (True, "a free tier of 15 requests a minute and 20,000 tokens a day", "Rate Limits page of the Aion Labs documentation, 2026-11-23"),
    "VERCEL_AI_GATEWAY_API_KEY": (True, "a monthly included credit, 'not an expiring trial'", "vercel.com/docs/ai-gateway/pricing, 2026-11-24"),
    "ANTHROPIC_CONSOLE_API_KEY": (
        False,
        "no free quota: every call is paid from the balance of the key's organisation",
        "platform.claude.com/docs/en/about-claude/api-credits-for-subscribers, 2026-11-25"),
    "VOYAGE_API_KEY": (True, "a one-time free quota per model and account", "docs.voyageai.com/docs/pricing, 2026-11-24"),
    "AXFORGE_API_KEY": (True, "3 million free tokens every 30 days for the whole account, after a card check that charges nothing", "AxForge pricing page and terms, 2026-11-24"),
    "BAZAARLINK_API_KEY": (True, "a few rotating free models, ten requests a minute and 60 weighted units a day for an account with no credit, shared by every free model, no card", "bazaarlink.ai/free and api.bazaarlink.ai/v1/models, 2026-12-12"),
    "MEGANOVA_API_KEY": (True, "a daily quota per model and per account on the models of its free page, reset at 00:00 UTC, at the second tier that a one-time deposit of 1 USD opens (the first tier needs no card and gives most models 50 a day), and paid use past the quota only if the account turns it on, which it does not", "docs.meganova.ai/free-model-quota, docs.meganova.ai/tiers/tier-2 and api.meganova.ai/v1/models, 2026-12-12"),
    "TYPHOON_API_KEY": (True, "a research showcase said to be free to use, with no end date, credit or price stated, limited per model by requests a second and a minute, and no card or phone stated", "docs.opentyphoon.ai/en/faq and docs.opentyphoon.ai/en/rate-limits, 2026-12-12"),
    "MOONDREAM_API_KEY": (True, "a monthly credit of 5 dollars of usage on every workspace, spent at the prices of its catalogue, limited to 2 requests a second, with no card stated", "moondream.ai/pricing, docs.moondream.ai/rate-limits and api.moondream.ai/v1/models, 2026-12-12"),
    "SEA_LION_API_KEY": (True, "a free proof-of-concept tier of 10 requests a minute per user, not for production, with one trial key per user made after a Google sign-in, no card stated and no key lifetime stated", "docs.sea-lion.ai/overview/readme/faq.md and docs.sea-lion.ai/guides/inferencing/api.md, 2026-12-12"),
    "INPHERIO_API_KEY": (True, "any account with a verified email, no card and no credit: a daily allowance of calls across every free model, calls an hour per model and one free request at a time", "inpherio.co.uk/free-models, inpherio.co.uk/free-terms and inpherio.co.uk/api/public/marketplace, 2026-12-12"),
    "SYNAP_API_KEY": (True, "one model, Qwen3 Coder 30B, with 100,000 tokens and 50 requests a day for 7 days, then 50,000 tokens and 10 requests a day, no card", "synap402.com/free.html and its free-tier address, 2026-12-12"),
    "CEREBRAS_API_KEY": (False, "a card is required and the signup credits expire", "inference-docs.cerebras.ai/support/rate-limits, 2026-09-27"),
    "SAMBANOVA_API_KEY": (False, "a payment method and purchased credits come first", "cloud.sambanova.ai/plans, 2026-11-02"),
}
# The gateways with no key, which the table above is read for by their address.
LITELLM_DATA_GATEWAY_BASES = {
    **LITELLM_KEYLESS_BASES,
    "OmniRoute": EGRESS_RELAY_BASES["OmniRoute"],
}


def litellm_data_provider(reference, api_base=None):
    """The row of LITELLM_DATA_GROUPS an entry is read under: the variable its "api_key" reads, else the gateway its
    "api_base" is. None when neither is a row, which "check_litellm_config" reports."""
    if isinstance(reference, str) and reference.startswith("os.environ/"):
        variable = reference[len("os.environ/"):]
        return variable if variable in LITELLM_DATA_GROUPS else None
    return next((name for name, base in LITELLM_DATA_GATEWAY_BASES.items()
                 if api_base == base and name in LITELLM_DATA_GROUPS), None)


def litellm_data_group(reference, api_base=None):
    provider = litellm_data_provider(reference, api_base)
    return LITELLM_DATA_GROUPS[provider][0] if provider else None


def litellm_access_groups(mode, reference=None, api_base=None, members=()):
    """Every group an entry is in: its type group, then the one for what its provider does with the data. An
    entry of a provider with no row has the type group alone, and is reported for it."""
    data = litellm_data_group(reference, api_base)
    return [litellm_access_group(mode, reference, members)] + ([data] if data else [])


def check_litellm_data_group_table(table, failures, providers=None):
    """Hold the table of data groups to what it is for: one of the two groups, a reason and a page for every row,
    and a row for every provider key of the template and every keyless gateway."""
    providers = LITELLM_PROVIDERS if providers is None else providers
    for name in (*providers.values(), *LITELLM_DATA_GATEWAY_BASES):
        if name not in table:
            failures.append(f"LITELLM_DATA_GROUPS has no row for {name}: its entries could not be put in a data group")
    for name, row in table.items():
        if not (isinstance(row, tuple) and len(row) == 3 and all(isinstance(part, str) and part for part in row)):
            failures.append(f"LITELLM_DATA_GROUPS row {name} is not (group, reason, page and date), all non-empty")
        elif row[0] not in LITELLM_DATA_GROUP_NAMES:
            failures.append(f"LITELLM_DATA_GROUPS row {name} is in {row[0]!r}, which is neither of {LITELLM_DATA_GROUP_NAMES}")


def check_litellm_free_tier_table(table, failures, providers=None):
    """Hold the table of free tiers to what it is for: a verdict, a reason and a page for every provider key."""
    providers = LITELLM_PROVIDERS if providers is None else providers
    for name in providers.values():
        if name not in table:
            failures.append(f"LITELLM_FREE_API_TIER has no row for {name}: nothing says whether its entries may sit in a "
                            "free cascade")
    for name, row in table.items():
        if not (isinstance(row, tuple) and len(row) == 3 and isinstance(row[0], bool)
                and all(isinstance(part, str) and part for part in row[1:])):
            failures.append(f"LITELLM_FREE_API_TIER row {name} is not (a boolean, a reason, the page and day read)")


def litellm_key_variables(providers=None):
    return tuple(f"Artificial_Intelligence_LiteLLM_{provider}_API_key"
                 for provider in (LITELLM_PROVIDERS if providers is None else providers))


def litellm_key_sets(source, providers=None):
    """(sets, strength) for the routing configuration "source": the sets of provider keys to render it for, as
    frozensets of provider names, and the most keys a single condition of it reads. The sets hold every case of the
    keys any one condition reads, every case of any three keys and the boundary sets, so that their number follows
    the widest condition instead of doubling with each key. Raises KeySetRefusal for
    a file with a condition above KEY_SET_STRENGTH_LIMIT."""
    plan = key_set_plan(source, litellm_key_variables(providers))
    return [frozenset(provider_name(variable) for variable in given) for given in plan.sets], plan.strength


_LITELLM_TEMPLATES = {}


def litellm_template(as_written=False):
    """The routing configuration's template, compiled once and rendered for each set of keys. With "as_written", each
    row of its head table names a model no entry is: every router is then written, and its rendering leaves no head out
    of its cascade, so that the cascades come out as the file writes them, head first. None when that table cannot
    be read."""
    if as_written not in _LITELLM_TEMPLATES:
        environment = template_environment(
            undefined=jinja2.StrictUndefined,  # the file reads the provider keys' variables and nothing else
        )
        source = (ROLE / "templates" / LITELLM_CONFIG_TEMPLATE).read_text(encoding="utf-8")
        if as_written:
            rows = read_head(source)
            if rows is None:
                _LITELLM_TEMPLATES[as_written] = None
                return None
            lines = source.split("\n")
            for router, row in rows.items():
                lines[row["line"]] = head_row_text(router, row, HEAD_PLACEHOLDER)
            source = "\n".join(lines)
        _LITELLM_TEMPLATES[as_written] = environment.from_string(source)
    return _LITELLM_TEMPLATES[as_written]


def render_litellm_config(keys, disable_env_credential_login=False, as_written=False):
    """The routing configuration as Ansible's "template" module writes it, for the providers in `keys`; "as_written",
    see litellm_template."""
    context = {
        f"Artificial_Intelligence_LiteLLM_{provider}_API_key": "given" if provider in keys else ""
        for provider in LITELLM_PROVIDERS
    }
    context["Artificial_Intelligence_LiteLLM_disable_env_credential_login"] = disable_env_credential_login
    return litellm_template(as_written).render(**context)


def litellm_written_cascades(keys):
    """{router short id: [members]} of each router's cascade as the template writes it, head first, for the providers
    in `keys`: an empty list for a router none of whose members is written for them. A router a cascade names is no
    member, and is left out (see litellm_logical_document). None when the head table of the
    template cannot be read. Only "router_settings" is parsed, which is all this needs of a rendering."""
    if litellm_template(as_written=True) is None:
        return None
    lines = render_litellm_config(keys, as_written=True).split("\n")
    start = lines.index("router_settings:")
    end = next((number for number in range(start + 1, len(lines))
                if lines[number][:1] not in ("", " ", "#")), len(lines))
    settings = mapping(yaml.safe_load("\n".join(lines[start:end])), "router_settings")
    short_of = {public: short for short, public in LITELLM_ROUTER_PUBLIC_NAMES.items()}
    return {short_of[name]: [member for member in members or [] if member not in short_of]
            for item in settings.get("fallbacks") or [] if isinstance(item, dict)
            for name, members in item.items() if name in short_of}


def check_litellm_heads(document, written, state, failures):
    """Hold one rendering, read with its routers under their short ids, to the cascades as the template writes them
    for the same keys, of which only the members the rendering lists are counted (a router's members whose entries
    its key leaves out are written all the same when the head table is set aside): a router is served exactly when
    one of them is, its alias calls the first, the head, and its rendered cascade is the rest, without that head.
    That is what the head table and the cascades could drift apart on with no single rendering looking wrong: a head
    the table names out of the order of its cascade is left in the cascade by the template, or names a model the
    cascade does not hold."""
    router_settings = mapping(document, "router_settings")
    aliases = mapping(router_settings, "model_group_alias")
    cascades = {name: members if isinstance(members, list) else [] for item in router_settings.get("fallbacks") or []
                if isinstance(item, dict) for name, members in item.items()}
    declared = {entry.get("model_name") for entry in document.get("model_list") or [] if isinstance(entry, dict)}
    for router, members in written.items():
        members = [member for member in members if member in declared]
        if not members:
            if router in aliases:
                failures.append(
                    f"[{state}] {router!r} is served, and the template writes no member of its cascade for these keys"
                )
            continue
        if router not in aliases:
            failures.append(
                f"[{state}] {router!r} is not served, although the template writes {members[0]!r} first in its cascade "
                "for these keys"
            )
            continue
        if aliases[router] != members[0]:
            failures.append(
                f"[{state}] the alias {router!r} points at {aliases[router]!r} but its cascade as written starts at "
                f"{members[0]!r}: the template's list of heads and its cascade have drifted apart"
            )
        elif cascades.get(router) != members[1:]:
            failures.append(
                f"[{state}] the cascade of {router!r} renders as {cascades.get(router)!r}, where the cascade as written "
                f"without its head {members[0]!r} is {members[1:]!r}: the template renders a cascade without the "
                "model its alias calls, and changes nothing else in it"
            )


def litellm_state(keys):
    """How a failure names a rendering of the routing configuration: by the keys it was rendered for."""
    return "LiteLLM config, keys: " + ("+".join(p for p in LITELLM_PROVIDERS if p in keys) or "none")


def litellm_logical_document(document, state, failures):
    """The rendering with every router under its short id instead of its public name.

    A model_list entry, a cascade or an alias carrying a name a router no longer goes by is a failure and is
    left as it is, so that it is not taken for the router it was: the file publishes a router under its
    public name only. A router's public name written in a cascade is a REFERENCE, the router that cascade falls
    back on, whose own cascade LiteLLM then walks: it is taken out of the members and kept, by short id, under
    LITELLM_REFERENCES (a key LiteLLM does not have), so that every rule on members reads members, and
    check_litellm_references judges it. The rest is not touched, and a name that is no router's is none of this
    function's business."""
    short_of = {public: short for short, public in LITELLM_ROUTER_PUBLIC_NAMES.items()}

    def translated(name, where):
        if name in LITELLM_ROUTER_RETIRED_NAMES:
            failures.append(
                f"[{state}] {where} {name!r}, a name no router goes by any more: a router is published under its "
                f"public name only ({LITELLM_ROUTER_RETIRED_NAMES[name]!r} for this one), since a second name is a second "
                "cascade to keep level and a client choosing between them chooses by luck"
            )
            return name
        return short_of.get(name, name)

    logical = copy.deepcopy(document) if isinstance(document, dict) else {}
    for entry in logical.get("model_list") or []:
        if isinstance(entry, dict) and isinstance(entry.get("model_name"), str):
            entry["model_name"] = translated(entry["model_name"], "the model_list has an entry named")
    router_settings = logical.get("router_settings")
    if isinstance(router_settings, dict):
        router_settings["fallbacks"] = [
            {translated(name, "a cascade is keyed on"): members for name, members in item.items()}
            if isinstance(item, dict) else item
            for item in router_settings.get("fallbacks") or []
        ]
        references = {}
        for item in router_settings["fallbacks"]:
            for name, members in (item.items() if isinstance(item, dict) else ()):
                if isinstance(members, list) and any(member in short_of for member in members):
                    references[name] = [short_of[member] for member in members if member in short_of]
                    item[name] = [member for member in members if member not in short_of]
        if references:
            router_settings[LITELLM_REFERENCES] = references
        aliases = router_settings.get("model_group_alias")
        if isinstance(aliases, dict):
            router_settings["model_group_alias"] = {
                translated(name, "an alias is named"): target for name, target in aliases.items()
            }
    return logical


# Where litellm_logical_document keeps the routers each cascade falls back on, by short id: no key of LiteLLM's.
LITELLM_REFERENCES = "fallback references"


def check_litellm_references(router_settings, state, failures):
    """Hold the routers a cascade falls back on (LITELLM_REFERENCES, see litellm_logical_document) to what LiteLLM
    does with them: each is another router served in this rendering, named once, with no cycle, since LiteLLM tries a
    name once per request and would refuse a name nobody serves; and, wherever a cascade names one, "max_fallbacks" is
    a number above the longest chain of members a request can try, counting each router named as one more member (its
    head) and its own cascade after it, since LiteLLM walks a router a cascade names only while fewer members than that
    cap have been tried, and stops at its default of 5."""
    references = router_settings.get(LITELLM_REFERENCES) or {}
    if not references:
        return
    aliases = mapping(router_settings, "model_group_alias")
    cascades = {name: members if isinstance(members, list) else [] for item in router_settings.get("fallbacks") or []
                if isinstance(item, dict) for name, members in item.items()}
    for router, named in references.items():
        for target in sorted(set(named)):
            if target == router or target not in aliases or target not in cascades:
                failures.append(
                    f"[{state}] the cascade of {router!r} falls back on {target!r}, which is {'itself' if target == router else 'no router this rendering serves'}: "
                    "LiteLLM would refuse the request that reached it"
                )
            if named.count(target) > 1:
                failures.append(f"[{state}] the cascade of {router!r} names {target!r} {named.count(target)} times: LiteLLM tries a "
                                "name once per request")

    def chain(router, seen):
        if router in seen:
            return None
        total = len(cascades.get(router, []))
        for target in references.get(router, ()):
            below = chain(target, seen | {router}) if target in cascades and target != router else 0
            if below is None:
                return None
            total += 1 + below
        return total

    longest = {}
    for router in references:
        length = chain(router, frozenset())
        if length is None:
            failures.append(f"[{state}] the routers the cascade of {router!r} falls back on lead back to it: LiteLLM tries a name "
                            "once per request, so the loop is dead weight at best")
        else:
            longest[router] = length
    cap = router_settings.get("max_fallbacks")
    if longest and (not isinstance(cap, int) or isinstance(cap, bool) or cap <= max(longest.values())):
        router = max(longest, key=longest.get)
        failures.append(
            f"[{state}] router_settings.max_fallbacks is {cap!r}, and the cascade of {router!r} reaches {longest[router]} members "
            "through the routers it falls back on: LiteLLM walks a router a cascade names only while fewer members than that "
            "cap have been tried (5 when it is not set), so the members past it would never be tried"
        )


def litellm_credential_for(variable):
    """The name of the credential that reads this variable: "GEMINI_API_KEY" is "gemini", "NVIDIA_NIM_API_KEY"
    is "nvidia-nim", and another account's "GROQ_API_KEY_TEAM_A" is "groq-team-a"."""
    match = re.fullmatch(r"([A-Z0-9_]+?)_API_KEY(?:_([A-Z0-9_]+))?", variable)
    parts = [part for part in (match.groups() if match else ()) if part]
    return "-".join(part.lower().replace("_", "-") for part in parts)


def litellm_resolved_document(document, state, keys, failures):
    """The rendering with every entry that names a credential carrying the key that credential holds instead,
    so that the rules below, written for the key an entry sends, judge what LiteLLM sends.

    The shape of the credentials is judged here, once: one per key given and none else, named after its
    variable, holding that variable and nothing more, with the "credential_info" LiteLLM refuses to start
    without. An entry reaches its key through a declared credential and carries no key of its own; the keyless
    gateways' literal marker is no key, and stays."""
    resolved = copy.deepcopy(document) if isinstance(document, dict) else {}
    declared = {}
    expected = {litellm_credential_for(LITELLM_PROVIDERS[provider]): LITELLM_PROVIDERS[provider] for provider in keys}
    for credential in resolved.get("credential_list") or []:
        if not isinstance(credential, dict) or not isinstance(credential.get("credential_name"), str):
            failures.append(f"[{state}] the credential_list holds an item with no credential_name")
            continue
        name = credential["credential_name"]
        if name in declared:
            failures.append(f"[{state}] the credential {name!r} is declared twice: LiteLLM keeps the last, silently")
        if sorted(credential) != ["credential_info", "credential_name", "credential_values"]:
            failures.append(
                f"[{state}] the credential {name!r} has the keys {sorted(credential)!r}: it has "
                "credential_name, credential_info (which LiteLLM refuses to start without, and which holds "
                "nothing here) and credential_values, and no other"
            )
        values = credential.get("credential_values")
        reference = values.get("api_key") if isinstance(values, dict) else None
        variable = reference[len("os.environ/"):] if isinstance(reference, str) and reference.startswith("os.environ/") else None
        if variable not in LITELLM_PROVIDERS.values() or sorted(values) != ["api_key"]:
            failures.append(
                f"[{state}] the credential {name!r} holds {values!r}: it holds one api_key, read from the "
                "environment variable of a provider key, and nothing else"
            )
        elif name != litellm_credential_for(variable):
            failures.append(
                f"[{state}] the credential {name!r} reads {variable}, which is {litellm_credential_for(variable)!r}: "
                "a credential is named after the key it holds, or a reader of '/ui' takes one provider's key for "
                "another's"
            )
        declared[name] = reference if variable in LITELLM_PROVIDERS.values() else None
    for name in sorted(set(expected) - set(declared)):
        failures.append(
            f"[{state}] the key of {expected[name]} was given and no credential {name!r} declares it: its entries "
            "would reach the provider without a key"
        )
    for name in sorted(set(declared) - set(expected)):
        failures.append(
            f"[{state}] the credential {name!r} is declared and its key was not given: it would read a variable "
            "the container does not set"
        )
    for entry in resolved.get("model_list") or []:
        if not isinstance(entry, dict):
            continue
        parameters = entry.get("litellm_params")
        if not isinstance(parameters, dict):
            continue
        label = entry.get("model_name")
        named = parameters.get("litellm_credential_name")
        key = parameters.get("api_key")
        if isinstance(key, str) and key.startswith("os.environ/"):
            failures.append(
                f"[{state}] the entry {label!r} reads {key[len('os.environ/'):]} on itself: a provider key reaches "
                "an entry through its credential, the only place '/ui' lists it"
            )
        if "litellm_credential_name" not in parameters:
            continue
        if named not in declared:
            failures.append(
                f"[{state}] the entry {label!r} names the credential {named!r}, which nothing declares: LiteLLM "
                "starts and sends the request without a key"
            )
            continue
        if "api_key" in parameters:
            failures.append(
                f"[{state}] the entry {label!r} carries both the credential {named!r} and an api_key of its own, "
                "which wins: the credential is dead weight and the key it names is not the one sent"
            )
            continue
        del parameters["litellm_credential_name"]
        if declared[named] is not None:
            parameters["api_key"] = declared[named]
    return resolved


def litellm_member_providers():
    """{router short id: the providers whose entries the cascade of that router holds, as the template writes it with every
    key given}, which is what lets a router exist on the key of a provider that is not the one it is named for: a
    provider that has a member of a cascade has a term in the router's row of the head table, and the router is then
    served exactly when that provider's key is given too. Empty when the template's head table cannot be read, which
    check_litellm_configs says."""
    every = frozenset(LITELLM_PROVIDERS)
    written = litellm_written_cascades(every)
    if written is None:
        return {}
    document = yaml.safe_load(render_litellm_config(every))
    credentials = {litellm_credential_for(variable): provider for provider, variable in LITELLM_PROVIDERS.items()}
    owner = {entry.get("model_name"): credentials.get(mapping(entry, "litellm_params").get("litellm_credential_name"))
             for entry in document.get("model_list") or [] if isinstance(entry, dict)}
    return {router: frozenset(owner[member] for member in members if owner.get(member))
            for router, members in written.items()}


def check_litellm_config(document, keys, failures, free_tier=None, member_providers=None):
    """Hold one rendering of the routing configuration to what the keys it was rendered for allow. The
    rendering is read with its routers under their short ids, "litellm_logical_document" having translated it.
    "member_providers" is what litellm_member_providers gives: the providers beside those of LITELLM_MEDIA_ROUTERS
    whose key serves a media router too, because its cascade holds one of their entries."""
    state = litellm_state(keys)
    free_tier = LITELLM_FREE_API_TIER if free_tier is None else free_tier
    router_settings = mapping(document, "router_settings")
    check_litellm_references(router_settings, state, failures)
    entries = [entry for entry in document.get("model_list") or [] if isinstance(entry, dict)]
    declared = {entry.get("model_name") for entry in entries}
    aliases = mapping(router_settings, "model_group_alias")
    given = {LITELLM_PROVIDERS[provider] for provider in keys}

    # The agent's key calls the router's head through its alias, then the members of its cascade: every one of them
    # carries the group the key holds.
    held = litellm_router_members(router_settings)
    agent_cascade = [aliases["code-agent"]] if "code-agent" in aliases else []
    agent_cascade += next((members for item in router_settings.get("fallbacks") or [] if isinstance(item, dict)
                           for name, members in item.items() if name == "code-agent" and isinstance(members, list)), [])
    for entry in entries:
        info = mapping(entry, "model_info")
        parameters = mapping(entry, "litellm_params")
        wanted = litellm_access_group(info.get("mode"), parameters.get("api_key"),
                                      held.get(entry.get("model_name"), ()))
        # The entry that picks among the text routers calls no provider, and reaches all of them through the
        # cascades it falls back on, which mix both data groups: it is in the group no key is given.
        data = ("Public-Data-Only" if entry.get("model_name") == LITELLM_TIER_ROUTER
                else litellm_data_group(parameters.get("api_key"), parameters.get("api_base")))
        if data is None:
            failures.append(
                f"[{state}] the entry {entry.get('model_name')!r} reads {parameters.get('api_key')!r} on "
                f"{parameters.get('api_base')!r}, a provider with no row in LITELLM_DATA_GROUPS: nothing says what its "
                "terms do with the data sent to it, so no group could be written, and the provider is Public-Data-Only "
                "until a row says why it is not"
            )
        elif info.get("access_groups") != [wanted, data] + (
                [LITELLM_AGENT_GROUP] if entry.get("model_name") in agent_cascade else []):
            failures.append(
                f"[{state}] the entry {entry.get('model_name')!r} is in the access groups {info.get('access_groups')!r} "
                f"and its model_info.mode is {info.get('mode')!r}, which makes it a {wanted!r} entry of the data group "
                f"{data!r}{' and a member of the agent' + chr(39) + 's cascade' if entry.get('model_name') in agent_cascade else ''}: "
                "a key limited to a type of models reaches the entries of that type and no other, so each entry is in "
                "its type group and in exactly one data group (the one its provider's row gives), the models kept "
                "apart are in the group of their own, which no other entry is in, and the members of the agent's "
                f"cascade, and they alone, are also in {LITELLM_AGENT_GROUP!r}, written last, the group the agent's key holds"
            )

    for entry in entries:
        mode = mapping(entry, "model_info").get("mode")
        model = mapping(entry, "litellm_params").get("model")
        pair = (mode, model.split("/", 1)[0]) if isinstance(model, str) else None
        if pair in UNCALLABLE_PAIRS:
            failures.append(
                f"[{state}] the entry {entry.get('model_name')!r} ({model}) is of a kind LiteLLM cannot call for its "
                f"provider, and every call to it would answer an error: {UNCALLABLE_PAIRS[pair]}. Comment it out with "
                "its reason, as the template does for a model not routed to"
            )
    for entry in entries:
        parameters = mapping(entry, "litellm_params")
        model = parameters.get("model")
        if mapping(entry, "model_info").get("mode") or not (
                isinstance(model, str) and model.startswith(LITELLM_SHORT_DEFAULT_ANSWER_PREFIXES)):
            continue
        limits = [parameters.get(key) for key in ("max_tokens", "max_completion_tokens")]
        if not any(isinstance(limit, int) and not isinstance(limit, bool) and limit > 0 for limit in limits):
            failures.append(
                f"[{state}] the text entry {entry.get('model_name')!r} ({model}) sets no positive max_tokens nor "
                "max_completion_tokens: its provider cuts an answer that names no limit short, at 256 tokens on most "
                "Cloudflare models and at 2,048 or 3,072 on Groq, which empties the answer of a model that reasons first"
            )
    for entry in entries:
        parameters = mapping(entry, "litellm_params")
        model = parameters.get("model")
        retries = parameters.get("max_retries")
        retries_off = isinstance(retries, int) and not isinstance(retries, bool) and retries == 0
        if isinstance(model, str) and model.startswith(LITELLM_OPENAI_CLIENT_PREFIX) and not retries_off:
            failures.append(
                f"[{state}] the entry {entry.get('model_name')!r} ({model}) does not set max_retries to 0: the OpenAI "
                "client LiteLLM calls it through retries a failed or timed-out call twice by itself, out of the "
                "router's sight and below its num_retries of 0, so the member holds a request three times as long as its "
                f"timeout before the cascade moves on (it has {retries!r})"
            )
        allowed = parameters.get("allowed_openai_params")
        if (isinstance(model, str) and model.startswith(LITELLM_RETRIES_FILTERED_PREFIXES)
                and (not retries_off or not isinstance(allowed, list) or "max_retries" not in allowed)):
            failures.append(
                f"[{state}] the entry {entry.get('model_name')!r} ({model}) does not set max_retries to 0 and list "
                "max_retries in allowed_openai_params: LiteLLM drops max_retries for this provider unless the entry "
                "lets it through, so the call is retried twice by itself, out of the router's sight and below its "
                f"num_retries of 0 (it has max_retries {retries!r} and allowed_openai_params {allowed!r})"
            )
    members = {member for item in router_settings.get("fallbacks") or [] if isinstance(item, dict)
               for cascade in item.values() if isinstance(cascade, list) for member in cascade}
    members |= {target for target in aliases.values() if isinstance(target, str)}
    windows_declared = False
    for entry in entries:
        info, parameters = mapping(entry, "model_info"), mapping(entry, "litellm_params")
        name = entry.get("model_name")
        if info.get("mode"):
            continue
        window, output, vision = info.get("max_input_tokens"), info.get("max_output_tokens"), info.get("supports_vision")
        windows_declared = windows_declared or window is not None
        router = (str(parameters.get("model", "")).startswith(LITELLM_RUN_TIME_ROUTER_MODELS)
                  or str(parameters.get("api_base", "")).startswith(LITELLM_RUN_TIME_ROUTER_BASES))
        if name in members and not router and name not in LITELLM_WINDOW_UNPUBLISHED and not positive_int(window):
            failures.append(
                f"[{state}] the entry {name!r} is a member of a cascade and declares no positive "
                "model_info.max_input_tokens: the pre-call checks cannot skip it for a request it does not fit, "
                "so such a request pays a call to learn it. Write the window its provider serves it with, or, if "
                "the provider publishes none, add the entry to LITELLM_WINDOW_UNPUBLISHED with where it was looked for"
            )
        for field, value in (("max_input_tokens", window), ("max_output_tokens", output)):
            if value is not None and not positive_int(value):
                failures.append(f"[{state}] the entry {name!r} has model_info.{field} {value!r}, which is no positive "
                                "integer")
        if vision is not None and not isinstance(vision, bool):
            failures.append(f"[{state}] the entry {name!r} has model_info.supports_vision {vision!r}, which is no boolean")
        length = next((value for value in (parameters.get("max_tokens"), parameters.get("max_completion_tokens"))
                       if positive_int(value)), None)
        if length is not None and positive_int(output) and length > output:
            failures.append(f"[{state}] the entry {name!r} sets a length of {length} tokens above its "
                            f"model_info.max_output_tokens of {output}: the provider refuses or cuts it")
        if length is not None and positive_int(window) and length >= window:
            failures.append(f"[{state}] the entry {name!r} sets a length of {length} tokens, which leaves no room in its "
                            f"window of {window} for the request")
    if windows_declared and router_settings.get("enable_pre_call_checks") is not True:
        failures.append(f"[{state}] entries declare their window and router_settings.enable_pre_call_checks is not "
                        "true: no request is held to them")

    read = set()
    for entry in entries:
        reference = mapping(entry, "litellm_params").get("api_key")
        variable = reference[len("os.environ/"):] if isinstance(reference, str) else None
        if variable in LITELLM_PROVIDERS.values():
            read.add(variable)
            if variable not in given:
                failures.append(
                    f"[{state}] the entry {entry.get('model_name')!r} reads {variable}, whose key was not given: it "
                    "can only fail, and every cascade holding it pays that failure before moving on"
                )
    for provider, variable in LITELLM_PROVIDERS.items():
        # A provider with no free tier has its entries commented out and its key given on purpose, so that the drift
        # run keeps reading its catalogue: it needs no entry.
        if variable in given and variable not in read and free_tier.get(variable, (True,))[0]:
            failures.append(f"[{state}] the {provider} key was given and no entry reads {variable}")

    keyless = set()
    for entry in entries:
        parameters = mapping(entry, "litellm_params")
        if parameters.get("api_base") == OVHCLOUD_DIRECT_BASE:
            failures.append(
                f"[{state}] the entry {entry.get('model_name')!r} is on OVHcloud's own address: LiteLLM always sends an "
                "Authorization header there, which OVHcloud refuses (400 when empty, 403 for any token) where a request "
                f"with none is served. Set its api_base to {OVHCLOUD_RELAY_BASE!r}, the {EGRESS_RELAY_SERVICE} relay "
                "of the compose file, which drops it"
            )
        else:
            for source, bypassed in EGRESS_RELAY_BYPASSED_BASES.items():
                if str(parameters.get("api_base", "")).startswith(bypassed):
                    failures.append(
                        f"[{state}] the entry {entry.get('model_name')!r} reaches {source} at its own address, past the "
                        f"{EGRESS_RELAY_SERVICE} relay: its free limit is counted per public address, and a request "
                        "refused for quota there is never sent again through the secondary egress. Set its api_base to "
                        f"{EGRESS_RELAY_BASES[source]!r}"
                    )
        gateway = next((name for name, base in LITELLM_KEYLESS_BASES.items() if parameters.get("api_base") == base), None)
        if gateway is None:
            continue
        keyless.add(entry.get("model_name"))
        reference = parameters.get("api_key")
        if not isinstance(reference, str) or not reference or reference.startswith("os.environ/"):
            failures.append(
                f"[{state}] the entry {entry.get('model_name')!r} is on the keyless {gateway} gateway and does not carry "
                "a literal marker as its api_key: it reads no key, so it belongs to no account"
            )
        headers = mapping(parameters, "extra_headers")
        if gateway in LITELLM_BLANKED_AUTHORIZATION:
            if headers.get("Authorization") != "":
                failures.append(
                    f"[{state}] the entry {entry.get('model_name')!r} is on the keyless {gateway} gateway and does not blank "
                    "its Authorization header (extra_headers: {Authorization: \"\"}): LiteLLM would send its placeholder "
                    "api_key as a bearer token, which Kilo's gateway answered 401 INVALID_TOKEN, where a call whose "
                    "header is empty or absent is served"
                )
        elif any(str(name).lower() == "authorization" for name in headers):
            failures.append(
                f"[{state}] the entry {entry.get('model_name')!r} is on the {EGRESS_RELAY_SERVICE} relay and sets an "
                "Authorization header of its own (extra_headers): the relay drops that header whatever it holds, since "
                "OVHcloud serves only a request with none, and an empty one sent direct is refused with a 400. Remove it"
            )

    cascades = {}
    for item in router_settings.get("fallbacks") or []:
        for name, members in (item or {}).items():
            if name in cascades:
                failures.append(f"[{state}] the fallbacks list {name!r} twice")
            cascades[name] = members if isinstance(members, list) else []
    for name, members in cascades.items():
        if name not in declared and name not in aliases:
            failures.append(
                f"[{state}] a cascade is keyed on {name!r}, which is neither a model_list entry nor an alias: the "
                "proxy refuses a name it does not recognise, so nothing could ever reach that cascade"
            )
        if not members and name not in aliases:
            failures.append(f"[{state}] the cascade of {name!r} is empty")
        for member in members:
            if member not in declared:
                failures.append(
                    f"[{state}] the cascade of {name!r} names {member!r}, which is not a model_list entry in this "
                    "rendering: LiteLLM would refuse the request that reached it"
                )
    for alias, target in aliases.items():
        if target not in declared:
            failures.append(
                f"[{state}] the alias {alias!r} points at {target!r}, which is not a model_list entry: LiteLLM "
                "resolves an alias once and does not follow a second one"
            )
        if alias not in cascades:
            failures.append(
                f"[{state}] the alias {alias!r} has no cascade under its own name: LiteLLM looks for fallbacks "
                "under the name that was asked for, so a request made under it would not fall back at all (#300)"
            )
        elif target in cascades[alias]:
            failures.append(
                f"[{state}] the cascade of {alias!r} holds {target!r}, the model its alias already calls: when that "
                "model fails, LiteLLM calls it a second time, as a member of the cascade, before it moves on, so the "
                "template renders each cascade without its head"
            )
        if (alias not in LITELLM_ROUTERS and alias not in LITELLM_MEDIA_ROUTERS and alias not in LITELLM_KEPT_APART_ROUTERS
                and alias not in LITELLM_PRIVATE_TWINS.values()):
            failures.append(
                f"[{state}] the alias {alias!r} is no router: the only aliases of the file are its routers, each "
                "under its public name, so that a second name for one is not a second cascade to keep level"
            )

    # Every entry of a mode that has a router is reached by that router: a member of a cascade or the target of an
    # alias, unless it is declared called by name. A usable model that no router reaches is quota nobody spends, and
    # one that is not usable is deleted or commented out, so there is no third state. The modes with no router (an
    # embedding model, addressed by its own name alone) are exempt, and so is any other mode the gateway has no router
    # for: only the modes of the routers above are judged. The entry that picks among the text routers is a router
    # itself, which no cascade holds, and is exempt as well.
    # A router's order is its head, which its alias calls, and then its cascade, which the template renders without
    # that head (a cascade that holds it is refused above, and read as it stands). The rules below that are about what
    # a router reaches read the order.
    orders = {name: ([aliases[name]] if isinstance(aliases.get(name), str) and members[:1] != [aliases[name]] else [])
              + members for name, members in cascades.items()}
    routed_modes = {None, "chat"} | {mode for _, mode in LITELLM_MEDIA_ROUTERS.values()}
    reached = set(aliases.values()) | {member for members in cascades.values() for member in members}
    for entry in entries:
        name = entry.get("model_name")
        if name == LITELLM_TIER_ROUTER or mapping(entry, "model_info").get("mode") not in routed_modes:
            continue
        if name in LITELLM_CALLED_BY_NAME and name in reached:
            failures.append(
                f"[{state}] the entry {name!r} is declared as called by name and a cascade or an alias reaches it: "
                "it belongs to that router, so take it out of LITELLM_CALLED_BY_NAME and out of the section of "
                "docs/ROUTING.md that lists the entries called by name"
            )
        elif name not in LITELLM_CALLED_BY_NAME and name not in reached:
            failures.append(
                f"[{state}] the entry {name!r} is in no cascade and behind no alias: a model that can be called belongs "
                "in the cascade of its router, and one that cannot is deleted, or commented out with its reason; "
                "only an entry declared in LITELLM_CALLED_BY_NAME, with its reason, stays out of every router"
            )

    # An embedding model is reached by its own name alone: the vectors of two embedding models are not comparable,
    # and LiteLLM does walk fallbacks for an embedding call, so one in a cascade, or one an alias resolves to
    # whichever keys were given, would change the vector space of a filled collection without a word.
    own_name = {
        entry.get("model_name"): LITELLM_OWN_NAME_MODES[mapping(entry, "model_info").get("mode")]
        for entry in entries if mapping(entry, "model_info").get("mode") in LITELLM_OWN_NAME_MODES
    }
    for name, members in cascades.items():
        if name in own_name:
            failures.append(
                f"[{state}] the embedding model {name!r} has a "
                f"cascade of its own: its {own_name[name]} are comparable with no other model's, so nothing can "
                "stand in for it when it fails"
            )
        for member in members:
            if member in own_name:
                failures.append(
                    f"[{state}] the cascade of {name!r} holds the "
                    f"embedding model {member!r}: a fallback to "
                    f"another model silently changes its {own_name[member]}, so such a model is in no cascade"
                )
    for alias, target in aliases.items():
        if alias in own_name or target in own_name:
            involved = alias if alias in own_name else target
            failures.append(
                f"[{state}] the alias {alias!r} involves the "
                f"embedding model {involved!r}: an alias "
                f"follows the keys given, and with it the {own_name[involved]} of a model, so such a model is "
                "addressed by its own name only"
            )

    for router in (LITELLM_ROUTERS + tuple(LITELLM_MEDIA_ROUTERS) + tuple(LITELLM_KEPT_APART_ROUTERS)
                   + tuple(LITELLM_PRIVATE_TWINS.values())):
        is_entry, is_alias, has_cascade = router in declared, router in aliases, router in cascades
        if is_entry:
            failures.append(
                f"[{state}] {router!r} is a model_list entry: a router is an alias of its cascade's first model, so "
                "that the order of the cascade alone decides and no provider is first by the way the names are built"
            )
        if (is_entry or is_alias) != has_cascade:
            failures.append(
                f"[{state}] {router!r} is {'served' if is_entry or is_alias else 'not served'} but "
                f"{'has' if has_cascade else 'has no'} cascade: a router and its cascade stand or fall together"
            )
    modes = {entry.get("model_name"): mapping(entry, "model_info").get("mode") for entry in entries}
    media_modes = {mode for _, mode in LITELLM_MEDIA_ROUTERS.values()} | LITELLM_UNROUTED_MODES
    for router, (providers, mode) in LITELLM_MEDIA_ROUTERS.items():
        expected = router in LITELLM_ROUTERS_WITH_KEYLESS_MEMBERS or bool(
            keys & (providers | (member_providers or {}).get(router, frozenset())))
        if (router in declared or router in aliases) != expected:
            failures.append(
                f"[{state}] {router!r} is {'absent' if expected else 'served'}, although the keys "
                f"{'allow' if expected else 'do not allow'} it: it is served exactly when a provider it routes to "
                "has a key, or always when it also holds members that need none"
            )
    for name, members in orders.items():
        wanted = LITELLM_MEDIA_ROUTERS[name][1] if name in LITELLM_MEDIA_ROUTERS else None
        for member in members:
            mode = modes.get(member)
            if wanted and mode != wanted:
                failures.append(
                    f"[{state}] the cascade of {name!r} names {member!r}, whose model_info.mode is {mode!r} and "
                    f"not {wanted!r}: the proxy routes by that mode, and a model of another kind behind this route "
                    "can only fail"
                )
            elif not wanted and mode in media_modes:
                failures.append(
                    f"[{state}] the cascade of {name!r} names {member!r}, a member of a non-chat router: a chat "
                    "request would be sent to an audio model"
                )
    for router, (providers, group) in LITELLM_KEPT_APART_ROUTERS.items():
        expected = bool(keys & providers)
        if (router in declared or router in aliases) != expected:
            failures.append(
                f"[{state}] {router!r} is {'absent' if expected else 'served'}, although the keys "
                f"{'allow' if expected else 'do not allow'} it: it is served exactly when a provider it routes to "
                "has a key"
            )
    groups = {
        entry.get("model_name"): litellm_access_group(
            mapping(entry, "model_info").get("mode"), mapping(entry, "litellm_params").get("api_key"),
            held.get(entry.get("model_name"), ()))
        for entry in entries
    }
    kept_apart = set(LITELLM_KEPT_APART_GROUP_NAMES)
    for name, members in orders.items():
        wanted = LITELLM_KEPT_APART_ROUTERS[name][1] if name in LITELLM_KEPT_APART_ROUTERS else None
        for member in members:
            group = groups.get(member)
            if wanted and group != wanted:
                failures.append(
                    f"[{state}] the cascade of {name!r} names {member!r}, which is in the group {group!r} and not "
                    f"{wanted!r}: the router holds the models kept apart and nothing else, so that a key reaches it "
                    "through the group of its own alone"
                )
            elif not wanted and group in kept_apart:
                failures.append(
                    f"[{state}] the cascade of {name!r} names {member!r}, which is in the group {group!r}: a model "
                    "kept apart is in the router of its own and in no other cascade, or a key without that group "
                    "would reach it through the router it asked for"
                )
    # A router kept apart with no group of its own is held by its providers instead: it holds their models and
    # nothing else, and no other cascade holds one, since no group keeps a key from them.
    provider_of = {variable: provider for provider, variable in LITELLM_PROVIDERS.items()}
    owners = {}
    for entry in entries:
        reference = mapping(entry, "litellm_params").get("api_key")
        if isinstance(reference, str) and reference.startswith("os.environ/"):
            owners[entry.get("model_name")] = provider_of.get(reference[len("os.environ/"):])
    held_by = {router: providers for router, (providers, group) in LITELLM_KEPT_APART_ROUTERS.items() if group is None}
    router_of = {provider: router for router, providers in held_by.items() for provider in providers}
    for name, members in orders.items():
        for member in members:
            owner = owners.get(member)
            if name in held_by and owner not in held_by[name]:
                failures.append(
                    f"[{state}] the cascade of {name!r} names {member!r}, which is no model of "
                    f"{', '.join(sorted(held_by[name]))}: the router holds the models kept apart and nothing else"
                )
            elif name not in held_by and owner in router_of:
                failures.append(
                    f"[{state}] the cascade of {name!r} names {member!r}, a model of {owner}, which is kept apart in "
                    f"{router_of[owner]!r} and in no other cascade: a free router would spend its credit on every "
                    "request, and the Claude Code agent, which that credit does not cover, reaches the free routers"
                )
    # A provider with no free tier is in no cascade but the router of the models paid from a credit: a free router
    # would send it requests that fail for want of a balance, or spend a balance nobody funded for it.
    variable_of = {entry.get("model_name"): mapping(entry, "litellm_params").get("api_key") for entry in entries}
    for name, members in cascades.items():
        if name in held_by:
            continue
        # A router's head is its alias and no longer a slot of its cascade, so it is read as well.
        for member in [*([aliases[name]] if isinstance(aliases.get(name), str) else []), *members]:
            reference = variable_of.get(member)
            variable = reference[len("os.environ/"):] if isinstance(reference, str) and reference.startswith("os.environ/") else None
            if variable in free_tier and not free_tier[variable][0]:
                failures.append(
                    f"[{state}] the cascade of {name!r} names {member!r}, an entry of a provider with no free tier "
                    f"({variable}: {free_tier[variable][1]}): it can only fail in a free router. Comment it out with "
                    "its reason, or put it in the router of the models paid from a credit"
                )
    check_litellm_tier_router(entries, declared, aliases, cascades, state, failures)
    code_agent_expected = bool(keys & LITELLM_CODE_AGENT_PROVIDERS)
    if ("code-agent" in declared or "code-agent" in aliases) != code_agent_expected:
        failures.append(
            f"[{state}] 'code-agent' is {'absent' if code_agent_expected else 'served'}, although the keys "
            f"{'allow' if code_agent_expected else 'do not allow'} it: the agent's assert in tasks/main.yml "
            "rests on exactly that"
        )
    if "code-agent" in orders and "code" in orders:
        left_out = LITELLM_CODE_AGENT_LEAVES_OUT | keyless
        wanted = [member for member in orders["code"] if member not in left_out]
        if orders["code-agent"] != wanted:
            failures.append(
                f"[{state}] the cascade of 'code-agent' is {orders['code-agent']!r}, head first, where the cascade of "
                f"'code' without {sorted(left_out)} is {wanted!r}: the two lists are written by hand "
                "side by side and have drifted apart"
            )
    check_litellm_private_twins(entries, orders, state, failures, router_settings.get(LITELLM_REFERENCES) or {})
    check_litellm_reasoning_efforts(entries, state, failures)


def check_litellm_private_twins(entries, orders, state, failures, references=None):
    """Hold each private twin to its router: its order, head first, is the router's members that are in "Private-Data"
    (every entry of the name, where a name is declared twice), in the router's order, and it holds no other entry. The one
    key that may reach private data alone holds the twin and never the router, so a twin's head is what keeps that key
    on private entries: LiteLLM checks a key before each fallback, but not the head of a router the key names. A twin with
    no such member is not served, and one whose router is not served is not either. A served twin falls back, after its
    members, on the twins of the routers its router falls back on, in the same order, and on nothing else: `references`
    is LITELLM_REFERENCES, by short id, so that the key holding the twins walks the ladder its router walks, and never a
    public router, whose head LiteLLM would call whatever its group."""
    references = references or {}
    private = {}
    for entry in entries:
        groups = mapping(entry, "model_info").get("access_groups") or []
        private[entry.get("model_name")] = private.get(entry.get("model_name"), True) and LITELLM_DATA_PRIVATE in groups
    for router, twin in LITELLM_PRIVATE_TWINS.items():
        wanted = [member for member in orders.get(router, []) if private.get(member)]
        found = orders.get(twin, [])
        public = [member for member in found if not private.get(member)]
        if public:
            failures.append(
                f"[{state}] the cascade of {twin!r}, head first, names {', '.join(map(repr, public))}, which "
                f"{'is' if len(public) == 1 else 'are'} not in {LITELLM_DATA_PRIVATE!r}: a private twin holds its router's "
                f"{LITELLM_DATA_PRIVATE!r} members alone, since the key that holds it may reach private data alone and "
                "LiteLLM calls a router's head whatever its group"
            )
        elif found != wanted:
            failures.append(
                f"[{state}] the order of {twin!r}, head first, is {found!r}, where the {LITELLM_DATA_PRIVATE!r} members of "
                f"{router!r}, in its order, are {wanted!r}: \"generate_cascade_order.py\" writes a twin from its router, so "
                "run it and commit what it writes"
            )
        if twin not in orders:
            continue
        wanted_references = [LITELLM_PRIVATE_TWINS[target] for target in references.get(router, [])
                             if target in LITELLM_PRIVATE_TWINS]
        if list(references.get(twin, [])) != wanted_references:
            failures.append(
                f"[{state}] the cascade of {twin!r} falls back on {list(references.get(twin, []))!r}, where {router!r} falls "
                f"back on {list(references.get(router, []))!r}, whose twins are {wanted_references!r}: a twin falls back on the "
                "twins of the routers its router falls back on, and on no public router, so run \"generate_cascade_order.py\" "
                "and commit what it writes"
            )


def check_private_twin_routers(defaults, role_vars, failures):
    """Hold the role's list of the routers that have a private twin, and the default of the routers of Open WebUI's second
    connection, to the twins the template writes: the role refuses to deploy a router of that connection with no twin, and
    a twin the role does not know of is one no connection can offer."""
    wanted = [LITELLM_ROUTER_PUBLIC_NAMES[router] for router in LITELLM_PRIVATE_TWINS]
    for source, variable, values in (("vars/main.yml", LITELLM_PRIVATE_TWIN_ROUTERS_VARIABLE, role_vars),
                                     ("defaults/main.yml", OPEN_WEBUI_PRIVATE_DATA_ROUTERS_VARIABLE, defaults)):
        value = values.get(variable) if isinstance(values, dict) else None
        if value != wanted:
            failures.append(
                f"{variable} in {source} is {value!r}, where the routers whose private twin the template writes are "
                f"{wanted!r} (PRIVATE_TWINS of check_LiteLLM_model_drift.py): the role refuses a router of Open WebUI's "
                "Private-Data connection that has no twin, so the three say the same routers, in the same order"
            )


def load_role_vars():
    """The role's vars/main.yml, parsed and not rendered: what is read of it is literal. {} when it cannot be read."""
    try:
        document = yaml.safe_load((ROLE / "vars" / "main.yml").read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return {}
    return document if isinstance(document, dict) else {}


OPEN_WEBUI_PRIVATE_KEY_TASK_NAME = "Register Open WebUI's Private-Data LiteLLM virtual key"


def check_private_key_registration(task_vars, failures):
    """Hold the key of Open WebUI's second connection to the "Private-Data" group and the private twins of its routers:
    the models expression of the task that registers it names that group and each router of its list followed by
    "-private", and the task gives the key no alias, since a name of its own that pointed at a router would reach that
    router's head whatever its group. `task_vars` is the task's "vars", None when no task is found."""
    if not isinstance(task_vars, dict):
        failures.append(f"tasks/main.yml has no task {OPEN_WEBUI_PRIVATE_KEY_TASK_NAME!r} to hold the private key to")
        return
    expression = task_vars.get("Artificial_Intelligence_gateway_key_models")
    twins = re.compile(r"{}\s*\|\s*map\('regex_replace',\s*'\$',\s*'-private'\)".format(OPEN_WEBUI_PRIVATE_DATA_ROUTERS_VARIABLE))
    if not isinstance(expression, str) or "'Private-Data'" not in expression or not twins.search(expression):
        failures.append(
            f"the task {OPEN_WEBUI_PRIVATE_KEY_TASK_NAME!r} does not register the key with 'Private-Data' and each router of "
            f"{OPEN_WEBUI_PRIVATE_DATA_ROUTERS_VARIABLE} as its twin, \"<router>-private\": the key would hold the router "
            "itself, whose head LiteLLM calls whatever its group, or a name nothing serves"
        )
    elif OPEN_WEBUI_PRIVATE_DATA_ROUTERS_VARIABLE in twins.sub("", expression):
        failures.append(
            f"the task {OPEN_WEBUI_PRIVATE_KEY_TASK_NAME!r} registers the key with the routers of "
            f"{OPEN_WEBUI_PRIVATE_DATA_ROUTERS_VARIABLE} themselves: LiteLLM calls a router's head whatever its group"
        )
    if "Artificial_Intelligence_gateway_key_aliases" in task_vars:
        failures.append(
            f"the task {OPEN_WEBUI_PRIVATE_KEY_TASK_NAME!r} gives the key aliases: a name of its own that points at a router "
            "reaches that router's head whatever its group, which is what the private twins are there to prevent"
        )


def task_vars_named(name):
    """The "vars" of the task of tasks/main.yml named `name`, or None."""
    try:
        tasks = yaml.safe_load((ROLE / "tasks" / "main.yml").read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None
    for task in tasks or []:
        if isinstance(task, dict) and task.get("name") == name:
            return mapping(task, "vars")
    return None


_PRIVATE_KEY_MODELS = ("{{ (['Private-Data'] + Artificial_Intelligence_Open_WebUI_private_data_routers "
                       "| map('regex_replace', '$', '-private')) | unique | list }}")
# (what it is, the task's vars, a fragment the check must report -- None when it must pass)
PRIVATE_KEY_REGISTRATION_CASES = [
    ("the group and the twins of the routers", {"Artificial_Intelligence_gateway_key_models": _PRIVATE_KEY_MODELS}, None),
    ("the routers themselves", {"Artificial_Intelligence_gateway_key_models":
                                "{{ (['Private-Data'] + Artificial_Intelligence_Open_WebUI_private_data_routers) | unique | list }}"},
     "as its twin"),
    ("the twins and the routers", {"Artificial_Intelligence_gateway_key_models": _PRIVATE_KEY_MODELS.replace(
        "| unique", "+ Artificial_Intelligence_Open_WebUI_private_data_routers | unique")}, "the routers of"),
    ("the twins without the group", {"Artificial_Intelligence_gateway_key_models": _PRIVATE_KEY_MODELS.replace(
        "['Private-Data'] + ", "")}, "as its twin"),
    ("the twins and aliases to the routers", {"Artificial_Intelligence_gateway_key_models": _PRIVATE_KEY_MODELS,
                                              "Artificial_Intelligence_gateway_key_aliases": "{{ {} }}"}, "gives the key aliases"),
    ("no task", None, "has no task"),
]
PRIVATE_TWIN_ROUTERS_CASES = [
    ("the role's list and the default are the twins",
     {OPEN_WEBUI_PRIVATE_DATA_ROUTERS_VARIABLE: ["Auto-Pro", "Auto-Flash", "Auto-Flash-Lite", "Auto-Code"]},
     {LITELLM_PRIVATE_TWIN_ROUTERS_VARIABLE: ["Auto-Pro", "Auto-Flash", "Auto-Flash-Lite", "Auto-Code"]}, None),
    ("the default names a router with no twin",
     {OPEN_WEBUI_PRIVATE_DATA_ROUTERS_VARIABLE: ["Auto-Pro", "Auto-Flash", "Auto-Flash-Lite", "Auto-Code", "Auto-Fiction"]},
     {LITELLM_PRIVATE_TWIN_ROUTERS_VARIABLE: ["Auto-Pro", "Auto-Flash", "Auto-Flash-Lite", "Auto-Code"]},
     f"{OPEN_WEBUI_PRIVATE_DATA_ROUTERS_VARIABLE} in defaults/main.yml"),
    ("the role's list leaves a twin out",
     {OPEN_WEBUI_PRIVATE_DATA_ROUTERS_VARIABLE: ["Auto-Pro", "Auto-Flash", "Auto-Flash-Lite", "Auto-Code"]},
     {LITELLM_PRIVATE_TWIN_ROUTERS_VARIABLE: ["Auto-Pro", "Auto-Flash", "Auto-Code"]},
     f"{LITELLM_PRIVATE_TWIN_ROUTERS_VARIABLE} in vars/main.yml"),
]


def litellm_kind_notices(entries, free_tier=None, without_router=None):
    """The NOTICE lines for the kinds of model that have at least two free, callable entries and no router. Not a
    failure: a kind may have none for a reason, which LITELLM_KINDS_WITHOUT_ROUTER records, and a person decides.
    An entry counts when its provider has a free tier (a keyless gateway is free by construction) and LiteLLM can
    call its kind for that provider; the entries of the template are the active ones, a commented-out entry being
    no entry."""
    free_tier = LITELLM_FREE_API_TIER if free_tier is None else free_tier
    without_router = LITELLM_KINDS_WITHOUT_ROUTER if without_router is None else without_router
    routed = {None, "chat"} | {mode for _, mode in LITELLM_MEDIA_ROUTERS.values()}
    by_mode = {}
    for entry in entries:
        info = mapping(entry, "model_info")
        parameters = mapping(entry, "litellm_params")
        mode = info.get("mode")
        if mode in routed or mode in without_router:
            continue
        reference = parameters.get("api_key")
        if isinstance(reference, str) and reference.startswith("os.environ/"):
            row = free_tier.get(reference[len("os.environ/"):])
            if not row or not row[0]:
                continue
        model = parameters.get("model")
        if isinstance(model, str) and (mode, model.split("/", 1)[0]) in UNCALLABLE_PAIRS:
            continue
        by_mode.setdefault(mode, []).append(entry.get("model_name"))
    return [
        f"NOTICE: the kind {mode!r} has {len(names)} free, callable entries ({', '.join(sorted(names)[:4])}"
        f"{', ...' if len(names) > 4 else ''}) and no router. If LiteLLM's router falls back for that call (its "
        "'single_attempt' plans do not: read the source) and its members answer in the same shape, so that one can "
        "stand in for another, it gets one: name it like the others (Auto-<Kind>), add it to LITELLM_MEDIA_ROUTERS, "
        "to the public-name tables and to the template, and propose it to the maintainer in the chat. If none makes "
        "sense, add the kind to LITELLM_KINDS_WITHOUT_ROUTER with its reason."
        for mode, names in sorted(by_mode.items(), key=lambda item: str(item[0])) if len(names) >= 2
    ]


def check_litellm_tier_router(entries, declared, aliases, cascades, state, failures):
    """Hold the router that picks a text router by complexity to its shape: served exactly when the routers its
    tiers name are, and a model_list entry that reads no key, has no cascade or alias, and sets nothing else
    than the tiers and the two defaults turned off."""
    named = {LITELLM_ROUTER_PUBLIC_NAMES[router] for router in LITELLM_TIER_ROUTER_TIERS.values()}
    expected = all(router in declared or router in aliases for router in set(LITELLM_TIER_ROUTER_TIERS.values()))
    mine = [entry for entry in entries if entry.get("model_name") == LITELLM_TIER_ROUTER]
    if bool(mine) != expected:
        failures.append(
            f"[{state}] {LITELLM_TIER_ROUTER!r} is {'absent' if expected else 'served'}, although the routers its tiers "
            f"name ({', '.join(sorted(named))}) are {'all' if expected else 'not all'} served: LiteLLM loads a tier "
            "naming a group nobody serves and fails the requests that land on it, so it is served exactly when they are"
        )
    if len(mine) > 1:
        failures.append(f"[{state}] {LITELLM_TIER_ROUTER!r} is a model_list entry {len(mine)} times")
    if LITELLM_TIER_ROUTER in cascades or LITELLM_TIER_ROUTER in aliases:
        failures.append(
            f"[{state}] {LITELLM_TIER_ROUTER!r} has {'a cascade' if LITELLM_TIER_ROUTER in cascades else 'an alias'} "
            "of its own: the router it picks has its own, and a request falls back under the name it was given "
            "after the pick"
        )
    for entry in mine:
        parameters = mapping(entry, "litellm_params")
        if parameters.get("model") != LITELLM_TIER_ROUTER_MODEL:
            failures.append(f"[{state}] {LITELLM_TIER_ROUTER!r} has the model {parameters.get('model')!r}, not "
                            f"{LITELLM_TIER_ROUTER_MODEL!r}")
        extra = sorted(set(parameters) - {"model", "complexity_router_config"})
        if extra:
            failures.append(
                f"[{state}] {LITELLM_TIER_ROUTER!r} sets {extra!r} in its litellm_params: it calls no provider, so it "
                "reads no key and has no base, and a key here would give it an account the isolation check cannot see"
            )
        configuration = mapping(parameters, "complexity_router_config")
        unknown = sorted(set(configuration) - {"tiers"} - set(LITELLM_TIER_ROUTER_SETTINGS))
        if unknown:
            failures.append(
                f"[{state}] the configuration of {LITELLM_TIER_ROUTER!r} sets {unknown!r}: the scorer is left at its "
                "defaults, which are what was measured and what LiteLLM does not license a change of, and every "
                "other classifier makes a call to a model or an embedding for each request"
            )
        wanted_tiers = {tier: LITELLM_ROUTER_PUBLIC_NAMES[router] for tier, router in LITELLM_TIER_ROUTER_TIERS.items()}
        if configuration.get("tiers") != wanted_tiers:
            failures.append(
                f"[{state}] the tiers of {LITELLM_TIER_ROUTER!r} are {configuration.get('tiers')!r}, where the routers "
                f"it chooses among are {wanted_tiers!r}: a tier names a router and not its head, so that the cascade "
                "still applies after the pick"
            )
        for setting, value in LITELLM_TIER_ROUTER_SETTINGS.items():
            if configuration.get(setting) is not value:
                failures.append(
                    f"[{state}] {LITELLM_TIER_ROUTER!r} sets {setting} to {configuration.get(setting)!r}, not "
                    f"{value!r}: its default replaces the caller's max_tokens with the head's output ceiling, or has a "
                    "model summarise a conversation near the limit, and neither is wanted here"
                )


LITELLM_KEY_VARIABLE = re.compile(r"Artificial_Intelligence_LiteLLM_[A-Za-z0-9_]+_API_key")


def litellm_unsupplied_variables(source, providers):
    """The provider keys' variables the template reads that this check does not render it with. The
    template tests each key with "is string", which is false on a name nobody supplies instead of raising:
    a provider missing from LITELLM_PROVIDERS would be left out of every set of keys, and every rule of
    "check_litellm_config" would pass on a file whose entries and cascade slots were never rendered."""
    read = jinja2.meta.find_undeclared_variables(Environment().parse(source))
    supplied = {f"Artificial_Intelligence_LiteLLM_{provider}_API_key" for provider in providers}
    return sorted(name for name in read if LITELLM_KEY_VARIABLE.fullmatch(name) and name not in supplied)


def check_litellm_login_switch(document, switch, failures):
    """Hold one rendering to the switch it was rendered with: the key that turns the environment-credential
    login off is there, true, when the switch is on, and absent when it is off, so that a deployment that never
    asked for it keeps the login it has, which is the only way in on a fresh one."""
    state = "LiteLLM config, environment-credential login switch " + ("on" if switch else "off")
    settings = document.get("general_settings") if isinstance(document, dict) else None
    settings = settings if isinstance(settings, dict) else {}
    if switch and settings.get("disable_env_credential_login") is not True:
        failures.append(
            f"[{state}] general_settings has no 'disable_env_credential_login: true': the switch is on and "
            "the login would stay, with LiteLLM's critical alert"
        )
    if not switch and "disable_env_credential_login" in settings:
        failures.append(
            f"[{state}] general_settings carries 'disable_env_credential_login' with the switch off: a "
            "deployment that never asked for it would be locked out of '/ui' until an admin exists in the database"
        )


EGRESS_RELAY_TEMPLATE = "egress_relay.conf.j2"
# The intermediate certificates between OVHcloud's and an authority of the relay's bundle, read on 2026-12-07:
# Let's Encrypt's YR1, then its Root YR cross-signed by ISRG Root X1.
EGRESS_RELAY_MIN_VERIFY_DEPTH = 2
# The location of each source in the relay's configuration: the path its base names after the prefix, with the "/"
# that ends it. OmniRoute has none on a secondary egress node, whose OmniRoute is published on a port of its own.
EGRESS_RELAY_LOCATIONS = {"OVHcloud": "/ovhcloud/v1/", "Kilo": "/kilo/api/v1/", "OmniRoute": "/omniroute/v1/"}
EGRESS_RELAY_HEADER_DROPPED = frozenset({"OVHcloud"})
# The secondary egresses the checks render the relay with: bare names, not addresses, which this repository writes
# nowhere, the first with ports other than the defaults and the second with none, so that a port carried is told
# apart from one left at its default, and two of them, so that their order in a group is read.
SECONDARY_EGRESS = {
    "Artificial_Intelligence_secondary_egresses": [
        {"address": "secondary-egress-1", "relay_port": 18080, "OmniRoute_port": 30128},
        {"address": "secondary-egress-2"},
    ],
}
SECONDARY_EGRESS_STATE = "secondary egresses set"
SECONDARY_EGRESS_NODE = {"Artificial_Intelligence_secondary_egress_node": True}
SECONDARY_EGRESS_NODE_STATE = "secondary egress node"
# The upstream group each source's refusals are sent to, and the URI they are sent with: the nodes' relays, with the
# prefix kept, for the sources a node relays too, and the nodes' OmniRoutes, without it.
EGRESS_RELAY_GROUPS = {
    "OVHcloud": ("egress_relays", "$request_uri"),
    "Kilo": ("egress_relays", "$request_uri"),
    "OmniRoute": ("egress_omniroutes", "$source_uri"),
}
# The servers each group must list, in the order of the secondary egresses above: the second node on the default
# ports.
SECONDARY_EGRESS_TARGETS = {
    "OVHcloud": ["secondary-egress-1:18080", "secondary-egress-2:8080"],
    "Kilo": ["secondary-egress-1:18080", "secondary-egress-2:8080"],
    "OmniRoute": ["secondary-egress-1:30128", "secondary-egress-2:20128"],
}


def egress_relay_states():
    """(state, what the caller passes, the servers of the group each source's refusals go to, in order, or None,
    whether it is a node)."""
    return (
        ("no secondary egress", {}, None, False),
        ("one secondary egress",
         {"Artificial_Intelligence_secondary_egresses": SECONDARY_EGRESS["Artificial_Intelligence_secondary_egresses"][:1]},
         {source: hops[:1] for source, hops in SECONDARY_EGRESS_TARGETS.items()}, False),
        (SECONDARY_EGRESS_STATE, SECONDARY_EGRESS, SECONDARY_EGRESS_TARGETS, False),
        (SECONDARY_EGRESS_NODE_STATE, SECONDARY_EGRESS_NODE, None, True),
    )


# nginx's time units, in seconds.
NGINX_TIME_UNITS = {"ms": 0.001, "s": 1, "m": 60, "h": 3600}


def nginx_seconds(value):
    """A nginx time ("300s", "5m", "90") in seconds, or None when it is none."""
    match = re.fullmatch(r"(\d+)(ms|s|m|h)?", value or "")
    return int(match.group(1)) * NGINX_TIME_UNITS[match.group(2) or "s"] if match else None


def render_egress_relay(context):
    """The relay's nginx configuration as the role renders it from `context`. Plain Jinja2 set as Ansible's "template"
    module sets it: the file uses no Ansible filter, and "generate_catalog.py" imports this module without Ansible."""
    environment = Environment(loader=FileSystemLoader(str(ROLE / "templates")), trim_blocks=True,
                              lstrip_blocks=False, keep_trailing_newline=True, undefined=jinja2.StrictUndefined)
    return environment.get_template(EGRESS_RELAY_TEMPLATE).render(**context)


def check_egress_relay_configuration(text, router_settings, failures, where=None, secondary=None, node=False):
    """Hold the relay's nginx configuration to what makes it the relay the model list needs.

    The file is read as text, its comments removed, since a directive that only a comment mentions does
    nothing. It must have a location for each source the entries' bases name under their prefix, OmniRoute's
    excepted on a secondary egress node, and drop the Authorization header on OVHcloud's by setting it to the empty
    string, which nginx does not pass on: OVHcloud refuses a request carrying one, and that cannot be read off any
    rendering of the compose file. It must verify the certificate of an upstream it calls over TLS, deep enough for
    the intermediates the chains carry, name every upstream in a proxy_pass that carries a variable, so that it is
    resolved at each request and the relay starts while a source is unreachable, listen on the port the bases name,
    and wait for an answer at least as long as the router's own timeouts: a relay that gives up first turns a slow
    model into an error the router would not have raised.

    `secondary` maps each source to the servers, in order, of the upstream group a request it refused for quota is
    sent again through: then the body must be read whole before it goes on, or it cannot be sent again, and the
    source's location must send a 429 to the named location "@<source>_egress" with one "error_page", the one internal
    redirect a request takes whatever the number of secondary egresses. That location passes the request to the
    group, dropping the header again wherever the first attempt drops it, intercepts nothing, and has the group try
    its next server on an error, a timeout and every status the source's location sent on, a POST included
    ("non_idempotent"), as many times as the group has servers. The group lists each secondary egress once, in order,
    on its port, never marked down ("max_fails=0") and resolved while nginx runs ("resolve", in a "zone"), so that a
    name that does not resolve keeps neither the relay from starting nor the other secondary egresses from being
    tried. Without `secondary`, nothing may be intercepted.
    """
    where = where or f"[{EGRESS_RELAY_SERVICE} configuration]"
    code = "\n".join(line.split("#", 1)[0] for line in (text or "").splitlines())

    def directive(name, within=None):
        return re.findall(rf"(?:^|[;{{}}\s])\s*{name}\s+([^;]*?)\s*;", code if within is None else within)

    locations = {}
    for target, body in re.findall(r"location\s+([^{]*?)\s*\{([^{}]*)\}", code):
        locations[target.strip()] = body

    expected = {source: path for source, path in EGRESS_RELAY_LOCATIONS.items() if not (node and source == "OmniRoute")}
    for source, path in EGRESS_RELAY_LOCATIONS.items():
        if source in expected and path not in locations:
            failures.append(f"{where} has no location {path!r}: the base of the {source} entries names it, and every "
                            "request of theirs would be answered 404")
        elif source not in expected and path in locations:
            failures.append(f"{where} has a location {path!r} on a secondary egress node, whose OmniRoute is published "
                            "on a port of its own")
    for source in EGRESS_RELAY_HEADER_DROPPED & set(expected):
        bodies = [locations.get(expected[source], "")]
        if secondary:
            bodies.append(locations.get(f"@{source.lower()}_egress", ""))
        if not all(any(value == '""' for value in directive(r"proxy_set_header\s+Authorization", body))
                   for body in bodies):
            failures.append(
                f"{where} does not set 'proxy_set_header Authorization \"\";' wherever it passes a request to {source}: "
                "it is the directive that drops the header OVHcloud refuses, and without it the relay passes "
                "LiteLLM's placeholder token on, answered 403"
            )
    if "on" not in directive("proxy_ssl_verify"):
        failures.append(f"{where} does not set 'proxy_ssl_verify on;': the relay would call a source over TLS without "
                        "checking whom it talks to")
    depths = [int(value) for value in directive("proxy_ssl_verify_depth") if value.isdigit()]
    if not depths or min(depths) < EGRESS_RELAY_MIN_VERIFY_DEPTH:
        failures.append(
            f"{where} sets {f'proxy_ssl_verify_depth {min(depths)}' if depths else 'no proxy_ssl_verify_depth'}: "
            f"OVHcloud's certificate reaches a trusted authority through {EGRESS_RELAY_MIN_VERIFY_DEPTH} "
            "intermediates, and nginx refuses a longer chain than its depth, 1 by default, with 'unable to get local "
            "issuer certificate': every call would fail"
        )
    if not directive("resolver"):
        failures.append(f"{where} names no resolver: a proxy_pass through a variable needs one, and Docker's own "
                        "DNS is the one the container has")
    targets = directive("proxy_pass")
    if not targets or not all(re.fullmatch(r"https?://\S*\$\w+\S*", target) for target in targets):
        failures.append(
            f"{where} has a proxy_pass that carries no variable: nginx resolves a name written out alone once, at "
            "start, and refuses to start when a source cannot be reached"
        )
    ports = [int(port) for port in directive("listen") if port.isdigit()]
    if ports != [EGRESS_RELAY_PORT]:
        failures.append(f"{where} listens on {ports or 'no port'}, where the entries' base names {EGRESS_RELAY_PORT}")
    waits = [nginx_seconds(value) for value in directive("proxy_read_timeout")]
    asked = [value for value in (router_settings.get("timeout"), router_settings.get("stream_timeout"))
             if isinstance(value, (int, float)) and not isinstance(value, bool)]
    if not waits or None in waits:
        failures.append(f"{where} sets no proxy_read_timeout: nginx's default of 60 s is shorter than the router's")
    elif asked and min(waits) < max(asked):
        failures.append(
            f"{where} waits {min(waits):g} s for an answer where the router waits {max(asked):g} s: the relay would give "
            "up on a slow model before the router does"
        )

    buffering = directive("proxy_request_buffering")
    if secondary:
        if "on" not in buffering or "off" in buffering:
            failures.append(
                f"{where} has a secondary egress and does not set 'proxy_request_buffering on;' alone: a body passed on "
                "as it arrives is spent on the first attempt, and the request refused for quota cannot be sent again"
            )
        groups = {name: body for name, body in re.findall(r"upstream\s+(\S+)\s*\{([^{}]*)\}", code)}
        for source, path in expected.items():
            body = locations.get(path)
            if body is None:
                continue
            named = f"@{source.lower()}_egress"
            pages = [value.split() for value in directive("error_page", body)]
            sending = [page for page in pages if page[-2:] == ["=", named] and "429" in page[:-2]]
            if "on" not in directive("proxy_intercept_errors", body) or len(sending) != 1:
                failures.append(
                    f"{where} does not send a 429 of {source} from {path!r} to {named} with one error_page "
                    f"('proxy_intercept_errors on;' and 'error_page 429 = {named};'): a request refused for quota is "
                    "passed back, not sent again from a secondary egress"
                )
                continue
            codes = sending[0][:-2]
            within = locations.get(named)
            if within is None:
                failures.append(f"{where} has no location {named!r}: a request {source} refused for quota is sent "
                                "to a location nginx does not have, and answered 500")
                continue
            group, uri = EGRESS_RELAY_GROUPS[source]
            if directive("proxy_pass", within) != [f"http://{group}{uri}"]:
                failures.append(
                    f"{where} passes a request {source} refused for quota to "
                    f"{directive('proxy_pass', within) or 'nowhere'} in {named!r}, expected "
                    f"{[f'http://{group}{uri}']}: the group of the secondary egresses' "
                    f"{'relays' if uri == '$request_uri' else 'OmniRoutes'}, with the path they serve"
                )
            if directive("error_page", within) or "on" in directive("proxy_intercept_errors", within):
                failures.append(
                    f"{where} intercepts an answer in {named!r}: the group has tried every secondary egress by then, "
                    "and the answer of the last one, whatever it is, is the one the gateway reads to move on"
                )
            retried = " ".join(directive("proxy_next_upstream", within)).split()
            missing = [value for value in ["error", "non_idempotent"] + [f"http_{code}" for code in codes]
                       if value not in retried]
            if missing:
                failures.append(
                    f"{where} does not try the next secondary egress of {source} on {', '.join(missing)} "
                    f"(proxy_next_upstream in {named!r}): a request refused for quota, or sent to a node that cannot "
                    "be reached, is passed back after the first secondary egress"
                    + (", and a POST is never sent twice without 'non_idempotent'"
                       if "non_idempotent" in missing else "")
                )
            tries = [int(value) for value in directive("proxy_next_upstream_tries", within) if value.isdigit()]
            if len(tries) != 1 or (tries[0] and tries[0] < len(secondary[source])):
                failures.append(
                    f"{where} sets {f'proxy_next_upstream_tries {tries[0]}' if len(tries) == 1 else 'no single proxy_next_upstream_tries'} "
                    f"in {named!r}, where {source} has {len(secondary[source])} secondary egresses: 0, or at least "
                    "their number, lets the group try each of them"
                )
            members = groups.get(group)
            if members is None:
                failures.append(f"{where} has no upstream {group!r}, the group the secondary egresses of {source} "
                                "are tried through")
                continue
            if not directive("zone", members):
                failures.append(f"{where} gives the upstream {group!r} no zone: nginx refuses 'resolve' without one")
            servers = [value.split() for value in directive("server", members)]
            if [server[0] for server in servers] != secondary[source]:
                failures.append(
                    f"{where} lists {[server[0] for server in servers]} in the upstream {group!r}, expected "
                    f"{secondary[source]}: every secondary egress once, in order, on the port {source} is reached on "
                    "there"
                )
            for server in servers:
                if "max_fails=0" not in server[1:]:
                    failures.append(
                        f"{where} lets nginx mark {server[0]} of the upstream {group!r} down ('max_fails=0' missing): "
                        "a node that refused one request for quota would be skipped for the next ones it could serve"
                    )
                if "resolve" not in server[1:]:
                    failures.append(
                        f"{where} resolves {server[0]} of the upstream {group!r} once, at start ('resolve' missing): "
                        "a name that does not resolve then keeps the relay from starting"
                    )
    else:
        if "on" in buffering:
            failures.append(f"{where} reads request bodies whole with no secondary egress to send them to twice: the "
                            "body goes through the container's small tmpfs for nothing")
        if directive("error_page") or directive("proxy_intercept_errors"):
            failures.append(f"{where} intercepts an answer with no secondary egress: a source's own refusal is what "
                            "the gateway reads to move on")


def check_egress_relay_service(document, state, internal_network, failures, published_port=None):
    """Hold the relay's service to being what the model list reaches and nothing more: present, on the internal
    network alone, publishing no port but on a secondary egress node, where it publishes the one port the other
    machine's relay reaches it on, not writing to its root filesystem, and probing only itself."""
    where = f"[{state}] service {EGRESS_RELAY_SERVICE!r}"
    block = mapping(document, "services").get(EGRESS_RELAY_SERVICE)
    if not isinstance(block, dict):
        failures.append(f"[{state}] the compose file has no service {EGRESS_RELAY_SERVICE!r}, which the entries of the "
                        f"keyless sources name as their api_base ({', '.join(EGRESS_RELAY_BASES.values())})")
        return
    if published_port is None:
        if "ports" in block:
            failures.append(f"{where} publishes a port: only the gateway reaches it, over the internal network")
    elif [str(port) for port in block.get("ports") or []] != [f"{published_port}:{EGRESS_RELAY_PORT}"]:
        failures.append(f"{where} publishes {block.get('ports')!r}, expected only "
                        f"'{published_port}:{EGRESS_RELAY_PORT}': the port the other machine's relay reaches it on")
    if list(block.get("networks") or []) != [internal_network]:
        failures.append(f"{where} is on {block.get('networks')!r}, expected the internal network alone ({internal_network!r})")
    if block.get("labels") or mapping(block, "deploy").get("labels"):
        failures.append(f"{where} carries labels: nothing routes to it from outside")
    if block.get("read_only") is not True:
        failures.append(f"{where} does not set read_only: true, and nothing it runs needs to write to its root filesystem")
    probe = " ".join(str(part) for part in mapping(block, "healthcheck").get("test") or [])
    if f"127.0.0.1:{EGRESS_RELAY_PORT}/healthz" not in probe:
        failures.append(f"{where} has a healthcheck that is not a request to its own /healthz on port {EGRESS_RELAY_PORT}: "
                        "a probe that reaches a source spends its free quota and fails with it")


def check_secondary_egress_node(document, state, relay_port, omniroute_port, failures):
    """A secondary egress node renders OmniRoute and the relay, each published on the port the other machine's relay
    reaches it on, and nothing else: the rest of the stack runs on the main machine, and a second copy of it here
    would be a second gateway nobody configured."""
    services = mapping(document, "services")
    if set(services) != {"omniroute", EGRESS_RELAY_SERVICE}:
        failures.append(f"[{state}] renders the services {sorted(services)}, expected only "
                        f"{sorted({'omniroute', EGRESS_RELAY_SERVICE})}")
    ports = [str(port) for port in mapping(services, "omniroute").get("ports") or []]
    if ports != [f"{omniroute_port}:20128"]:
        failures.append(f"[{state}] service 'omniroute' publishes {ports!r}, expected only '{omniroute_port}:20128': "
                        "the port the other machine's relay reaches its API on")


def check_secondary_egress_set(off, on, failures):
    """With a secondary egress, the compose file changes only in the relay's tmpfs, which then holds bodies read whole:
    everything else of the stack is the one rendered without it."""
    off_services, on_services = mapping(off, "services"), mapping(on, "services")
    if set(off_services) != set(on_services):
        failures.append(f"[{SECONDARY_EGRESS_STATE}] the services differ from the default state's")
        return
    for name in off_services:
        left, right = off_services[name], on_services[name]
        if name == EGRESS_RELAY_SERVICE:
            left, right = dict(left, volumes=None), dict(right, volumes=None)
        if left != right:
            failures.append(f"[{SECONDARY_EGRESS_STATE}] service {name!r} differs from the default state's, where only "
                            f"the {EGRESS_RELAY_SERVICE!r} tmpfs should")
    for key in ("configs", "volumes", "networks"):
        if off.get(key) != on.get(key):
            failures.append(f"[{SECONDARY_EGRESS_STATE}] the top-level {key!r} differ from the default state's")


def check_litellm_configs(failures):
    """Render the routing configuration for the sets of provider keys that litellm_key_sets gives and judge each
    one. Returns (the number of sets rendered, the strength they cover, the notices of the kinds with no router)."""
    source = (ROLE / "templates" / LITELLM_CONFIG_TEMPLATE).read_text(encoding="utf-8")
    for name in litellm_unsupplied_variables(source, LITELLM_PROVIDERS):
        failures.append(
            f"[LiteLLM config] the template reads {name}, which no set of keys here gives: add its provider to "
            "LITELLM_PROVIDERS, or its entries and cascade slots are never rendered and so never judged"
        )
    check_litellm_data_group_table(LITELLM_DATA_GROUPS, failures)
    check_litellm_free_tier_table(LITELLM_FREE_API_TIER, failures)
    rendered = 0
    named = set()
    router_settings = {}
    member_providers = litellm_member_providers()
    try:
        key_sets, strength = litellm_key_sets(source)
    except KeySetRefusal as refusal:
        failures.append(f"[LiteLLM config] {refusal}")
        key_sets, strength = [], 0
    for keys in key_sets:
        try:
            document = yaml.safe_load(render_litellm_config(keys))
        except Exception as error:  # noqa: BLE001 - the message is the whole point
            failures.append(f"[LiteLLM config, keys: {'+'.join(sorted(keys))}] does not render: {error}")
            continue
        named.update(entry.get("model_name") for entry in document.get("model_list") or [] if isinstance(entry, dict))
        router_settings = mapping(document, "router_settings")
        state = litellm_state(keys)
        resolved = litellm_resolved_document(document, state, keys, failures)
        logical = litellm_logical_document(resolved, state, failures)
        check_litellm_config(logical, keys, failures, member_providers=member_providers)
        written = litellm_written_cascades(keys)
        if written is None:
            failures.append(f"[{state}] the head table of the template cannot be read, so the cascades as written "
                            "cannot be rendered to hold each alias to the first of its members")
        else:
            check_litellm_heads(logical, written, state, failures)
        rendered += 1
    notices = []
    try:
        every_key = yaml.safe_load(render_litellm_config(frozenset(LITELLM_PROVIDERS)))
    except Exception as error:  # noqa: BLE001 - the message is the whole point
        failures.append(f"[LiteLLM config, every key] does not render: {error}")
    else:
        notices = litellm_kind_notices([entry for entry in every_key.get("model_list") or [] if isinstance(entry, dict)])
    for mode in LITELLM_KINDS_WITHOUT_ROUTER:
        if mode in {routed for _, routed in LITELLM_MEDIA_ROUTERS.values()}:
            failures.append(
                f"[LiteLLM config] LITELLM_KINDS_WITHOUT_ROUTER lists {mode!r}, a kind that has a router: take it out"
            )
    relay_failures = []
    defaults = load_defaults(relay_failures)
    for state, extra, secondary, node in egress_relay_states():
        try:
            relay_text = render_egress_relay({**defaults, **extra})
        except Exception as error:  # noqa: BLE001 - the message is the whole point
            failures.append(f"[{EGRESS_RELAY_SERVICE} configuration, {state}] does not render: {error}")
        else:
            check_egress_relay_configuration(relay_text, router_settings, failures,
                                             f"[{EGRESS_RELAY_SERVICE} configuration, {state}]", secondary, node)
    failures.extend(orphan_table_rows(named, LITELLM_CALLED_BY_NAME, LITELLM_WINDOW_UNPUBLISHED))
    failures.extend(duplicate_table_keys(Path(__file__).read_text(encoding="utf-8")))
    for switch in (False, True):
        try:
            document = yaml.safe_load(render_litellm_config(frozenset({"Gemini"}), switch))
        except Exception as error:  # noqa: BLE001 - the message is the whole point
            failures.append(f"[LiteLLM config, login switch {'on' if switch else 'off'}] does not render: {error}")
            continue
        check_litellm_login_switch(document, switch, failures)
    return rendered, strength, notices


LITELLM_LOGIN_SWITCH_CASES = [
    # (what it is, the document, the switch it was rendered with, a fragment every run must report -- None when it must pass)
    ("switch on, key written", {"general_settings": {"disable_env_credential_login": True}}, True, None),
    ("switch off, key absent", {"general_settings": {"master_key": "x"}}, False, None),
    ("switch on, key missing", {"general_settings": {"master_key": "x"}}, True, "has no 'disable_env_credential_login: true'"),
    ("switch on, key written false", {"general_settings": {"disable_env_credential_login": False}}, True,
     "has no 'disable_env_credential_login: true'"),
    ("switch off, key still there", {"general_settings": {"disable_env_credential_login": True}}, False,
     "with the switch off"),
    ("switch on, no general_settings at all", {"model_list": []}, True, "has no 'disable_env_credential_login: true'"),
]


# What the template reads, as source text: a name in the table passes, a name outside it is found, and a
# variable that is no provider key is none of this check's business.
LITELLM_VARIABLE_CASES = [
    ("a key the table renders", "{{ Artificial_Intelligence_LiteLLM_Groq_API_key }}", {"Groq"}, []),
    ("a key the table lacks, read the way the template reads them",
     "{% set has = {'X': Artificial_Intelligence_LiteLLM_Cloudflare_API_key is string} %}", {"Groq"},
     ["Artificial_Intelligence_LiteLLM_Cloudflare_API_key"]),
    ("a variable that is no provider key", "{{ Artificial_Intelligence_LiteLLM_config_Docker_name }}", {"Groq"}, []),
]


def _key_set_source(providers, conditions):
    """A Jinja file that sets "has" for "providers" as the template does and holds one line per condition."""
    has = ", ".join(
        f"'{name}': Artificial_Intelligence_LiteLLM_{name}_API_key is string" for name in providers)
    return "{% set has = {" + has + "} %}\n" + "".join(f"{{% if {each} %}}x\n{{% endif %}}\n" for each in conditions)


_WIDE = [f"P{number}" for number in range(KEY_SET_STRENGTH_LIMIT + 1)]
# The sets of keys the template is rendered for: a file whose condition reads two keys, or three, has every case of
# them rendered, a file that reads no key is rendered once, and a condition above the limit is refused with its line.
LITELLM_KEY_SET_CASES = [
    # (what it is, the file, its providers, the providers whose every case must be rendered, a fragment the refusal
    #  must hold -- None when it is not refused)
    ("a condition on two providers has all four cases rendered",
     _key_set_source(["A", "B", "C", "D"], ["has.A and has.B", "has.C", "has.D"]), ["A", "B", "C", "D"], ["A", "B"], None),
    ("a condition on three providers has all eight cases rendered",
     _key_set_source(["A", "B", "C", "D", "E"], ["has.A or has.B and has.C", "has.D", "has.E"]),
     ["A", "B", "C", "D", "E"], ["A", "B", "C"], None),
    ("a file that reads no key is rendered once, for none", "x: 1\n", ["A", "B"], [], None),
    ("a condition above the limit is refused, with its line and its keys",
     _key_set_source(_WIDE, [" and ".join(f"has.{name}" for name in _WIDE)]), _WIDE, [], "line 2"),
    ("a condition at the limit is not",
     _key_set_source(_WIDE, [" and ".join(f"has.{name}" for name in _WIDE[:-1])]), _WIDE, _WIDE[:-1], None),
]


def _without_head(name, members, aliases):
    """A router's cascade as the template renders it: without its head, the first of its members, when its alias
    calls that head."""
    return list(members[1:]) if members and aliases.get(name) == members[0] else list(members)


def _with_served_image_router(document, case_name):
    """A synthetic rendering with the image router added, which the real template serves whatever the keys (its members
    need none), so that a case written about something else is not refused for lacking it. A case about the image
    router itself is left as written."""
    if "image router" in case_name:
        return document
    import copy
    document = copy.deepcopy(document)
    document.setdefault("router_settings", {})
    document["model_list"].append({"model_name": "an-image-keyless", "litellm_params": {"model": "openai/an-image", "max_retries": 0,
                                                      "api_base": LITELLM_KEYLESS_BASES["OVHcloud"], "api_key": "ovh-no-key-needed"},
                                   "model_info": {"mode": "image_generation", "access_groups": ["Images", "Private-Data"]}})
    document["router_settings"].setdefault("fallbacks", []).append({"image": []})
    document["router_settings"].setdefault("model_group_alias", {})["image"] = "an-image-keyless"
    return document


def _with_private_twins(document, case_name):
    """A synthetic rendering with the private twin of each of its routers that has a "Private-Data" member, as the
    generator writes them, falling back on the twins of the routers its router falls back on, so that a case written
    about something else is not refused for lacking one. A case about the twins themselves, one whose name says
    "twin", is left as written."""
    if "twin" in case_name or not isinstance(document, dict):
        return document
    import copy
    document = copy.deepcopy(document)
    settings = document.get("router_settings") if isinstance(document.get("router_settings"), dict) else {}
    aliases = settings.get("model_group_alias") if isinstance(settings.get("model_group_alias"), dict) else {}
    private = {entry.get("model_name") for entry in document.get("model_list") or [] if isinstance(entry, dict)
               and LITELLM_DATA_PRIVATE in (mapping(entry, "model_info").get("access_groups") or [])}
    for item in list(settings.get("fallbacks") or []):
        for router, members in (item.items() if isinstance(item, dict) else []):
            if router not in LITELLM_PRIVATE_TWINS or not isinstance(members, list):
                continue
            order = ([aliases[router]] if isinstance(aliases.get(router), str) and members[:1] != [aliases[router]] else []) + members
            twin = [member for member in order if member in private]
            if twin:
                settings["fallbacks"].append({LITELLM_PRIVATE_TWINS[router]: twin[1:]})
                aliases[LITELLM_PRIVATE_TWINS[router]] = twin[0]
                references = settings.get(LITELLM_REFERENCES) or {}
                if references.get(router):
                    references[LITELLM_PRIVATE_TWINS[router]] = [LITELLM_PRIVATE_TWINS[target]
                                                                 for target in references[router]
                                                                 if target in LITELLM_PRIVATE_TWINS]
    return document


def _litellm_document(entries, cascades, aliases):
    """An entry is (name, key), or (name, key, mode) for one that carries a "model_info.mode". A text entry declares a
    window, as the template's do. A cascade is given head first, the way the template writes it, and kept the way it
    renders it, without the head its alias calls."""
    return {
        "model_list": [
            {"model_name": name, "litellm_params": {"model": "x/" + name, "api_key": key},
             "model_info": {**({"mode": mode[0]} if mode else {"max_input_tokens": 131072}),
                            "access_groups": litellm_access_groups(mode[0] if mode else None, key)
                            + ([LITELLM_AGENT_GROUP] if name in dict(cascades).get("code-agent", []) else [])}}
            for name, key, *mode in entries
        ],
        "router_settings": {"fallbacks": [{name: _without_head(name, members, aliases)} for name, members in cascades],
                            "model_group_alias": aliases,
                            "enable_pre_call_checks": True},
    }


def _uncallable_document(model, mode):
    """A document with one entry of this mode on this model, in no cascade, by its own name alone."""
    document = _litellm_document([("gemini-3-8-flash", "os.environ/GEMINI_API_KEY"),
                                  ("a-" + mode, "os.environ/GEMINI_API_KEY", mode)],
                                 [("pro", ["gemini-3-8-flash"]), ("code-agent", ["gemini-3-8-flash"])],
                                 {"pro": "gemini-3-8-flash", "code-agent": "gemini-3-8-flash"})
    document["model_list"][1]["litellm_params"]["model"] = model
    return document


def _keyless_document(gateway="Kilo", **overrides):
    """One entry on a keyless gateway as the template writes it, with `overrides` replacing parts of its
    litellm_params; a value of None drops the key."""
    parameters = {"model": "openai/vendor/model", "max_retries": 0, "api_base": LITELLM_KEYLESS_BASES[gateway],
                  "api_key": "no-key-needed"}
    if gateway in LITELLM_BLANKED_AUTHORIZATION:
        parameters["extra_headers"] = {"Authorization": ""}
    for key, value in overrides.items():
        if value is None:
            parameters.pop(key, None)
        else:
            parameters[key] = value
    return {
        "model_list": [{"model_name": "a-keyless", "litellm_params": parameters,
                        "model_info": {"access_groups": litellm_access_groups(None, parameters.get("api_key"),
                                                                              parameters.get("api_base")),
                                       "max_input_tokens": 131072}}],
        "router_settings": {"fallbacks": [{"flash": []}], "model_group_alias": {"flash": "a-keyless"},
                            "enable_pre_call_checks": True},
    }


def _short_answer_document(mode=None, **overrides):
    """One text entry of Cloudflare as the template writes it, with `overrides` replacing parts of its
    litellm_params; a value of None drops the key."""
    parameters = {"model": "cloudflare/@cf/vendor/model", "max_tokens": 32768}
    for key, value in overrides.items():
        if value is None:
            parameters.pop(key, None)
        else:
            parameters[key] = value
    # Through a keyless gateway, as the window cases are, so that no key has to be given and the entry has a data
    # group: the rule reads the model's prefix alone.
    parameters.update({"api_base": LITELLM_KEYLESS_BASES["Kilo"], "api_key": "no-key-needed",
                       "extra_headers": {"Authorization": ""}})
    return {
        "model_list": [{"model_name": "a-cloudflare", "litellm_params": parameters,
                        "model_info": {**({"mode": mode} if mode else {"max_input_tokens": 131072}),
                                       "access_groups": litellm_access_groups(mode, parameters["api_key"],
                                                                              parameters["api_base"])}}],
        # An entry that is no text model belongs in no text cascade, which another rule holds; the cases give it the
        # mode of embeddings, which no router serves, so that the rule that every entry is routed does not apply.
        "router_settings": {} if mode else {"fallbacks": [{"flash": []}],
                                            "model_group_alias": {"flash": "a-cloudflare"},
                                            "enable_pre_call_checks": True},
    }
def _window_document(name="a-member", info=None, parameters=None, in_cascade=True, pre_call=True):
    """One text entry with a window, in a cascade or not, with `info` and `parameters` merged into its model_info and
    litellm_params; a value of None drops the key."""
    # On a keyless gateway, so that no key has to be given and the entry has a data group.
    model_info = {"max_input_tokens": 131072}
    litellm_params = {"model": "openai/vendor/model", "max_retries": 0, "api_base": LITELLM_KEYLESS_BASES["Kilo"],
                      "api_key": "no-key-needed", "extra_headers": {"Authorization": ""}}
    for target, changes in ((model_info, info or {}), (litellm_params, parameters or {})):
        for key, value in changes.items():
            if value is None:
                target.pop(key, None)
            else:
                target[key] = value
    model_info["access_groups"] = litellm_access_groups(None, litellm_params.get("api_key"), litellm_params.get("api_base"))
    router_settings = {"fallbacks": [{"flash": []}], "model_group_alias": {"flash": name}} if in_cascade else {}
    if pre_call:
        router_settings["enable_pre_call_checks"] = True
    return {"model_list": [{"model_name": name, "litellm_params": litellm_params, "model_info": model_info}],
            "router_settings": router_settings}


def _with_head_again():
    """The stand-in-provider-only rendering with the head of "code-agent" put back at the top of its cascade, the shape the
    template had before it rendered each cascade without its head."""
    document = _litellm_document([("mistral-large", "os.environ/GROQ_API_KEY"), ("codestral", "os.environ/GROQ_API_KEY")],
                                 [("code-agent", ["mistral-large", "codestral"])], {"code-agent": "mistral-large"})
    document["router_settings"]["fallbacks"][0]["code-agent"].insert(0, "mistral-large")
    return document


def _keyless_member_document(gateway, left_out):
    """A keyed member and a keyless one, both in "code", and "code-agent" with or without the keyless one."""
    document = _litellm_document(
        [("a", "os.environ/GROQ_API_KEY"), ("b-keyless", "no-key-needed")],
        [("code", ["a", "b-keyless"]), ("code-agent", ["a"] if left_out else ["a", "b-keyless"])],
        {"code": "a", "code-agent": "a"},
    )
    document["model_list"][1]["litellm_params"].update(api_base=LITELLM_KEYLESS_BASES[gateway])
    if gateway in LITELLM_BLANKED_AUTHORIZATION:
        document["model_list"][1]["litellm_params"]["extra_headers"] = {"Authorization": ""}
    document["model_list"][1]["model_info"]["access_groups"] = litellm_access_groups(
        None, "no-key-needed", LITELLM_KEYLESS_BASES[gateway])
    return _with_stt(document, "GROQ_API_KEY")


def _with_media(document, router="stt", variable="GROQ_API_KEY", entries=("whisper-a",), cascade=True, head=True):
    """The same rendering with a media router added over entries read from `variable`, carrying its mode."""
    document["model_list"] += [
        {"model_name": name, "litellm_params": {"model": "x/" + name, "api_key": "os.environ/" + variable},
         "model_info": {"mode": LITELLM_MEDIA_ROUTERS[router][1],
                        "access_groups": litellm_access_groups(LITELLM_MEDIA_ROUTERS[router][1], "os.environ/" + variable)}}
        for name in entries
    ]
    if cascade:
        document["router_settings"]["fallbacks"].append({router: list(entries[1:] if head else entries)})
    if head:
        document["router_settings"]["model_group_alias"][router] = entries[0]
    return document


def _with_stt(document, variable="GROQ_API_KEY", **faults):
    return _with_media(document, "stt", variable, **faults)


def _with_tts(document, variable="GEMINI_API_KEY", entries=("a-tts",), **faults):
    """The speech router added over entries read from the Gemini key."""
    return _with_media(document, "tts", variable, entries, **faults)


def _twin_document(twin, pro=("gemini-3-8-flash", "g", "h")):
    """"pro" over two Gemini entries, "Private-Data", and a Groq one, "Public-Data-Only", with "twin" as the cascade of its
    private twin, head first, or no twin when it is None."""
    cascades = [("pro", list(pro)), ("code-agent", ["gemini-3-8-flash"])] + ([("pro-private", list(twin))] if twin else [])
    aliases = {"pro": pro[0], "code-agent": "gemini-3-8-flash", **({"pro-private": twin[0]} if twin else {})}
    return _with_tts(_with_stt(_litellm_document(
        [("gemini-3-8-flash", "os.environ/GEMINI_API_KEY"), ("g", "os.environ/GROQ_API_KEY"), ("h", "os.environ/GEMINI_API_KEY")],
        cascades, aliases), "GEMINI_API_KEY"))


def _twin_ladder_document(references):
    """_twin_document's "pro" and its twin, with a "flash" router over one more Gemini entry and its twin, and the routers
    each cascade falls back on as litellm_logical_document leaves them: `references`, by short id."""
    document = _litellm_document(
        [("gemini-3-8-flash", "os.environ/GEMINI_API_KEY"), ("g", "os.environ/GROQ_API_KEY"), ("h", "os.environ/GEMINI_API_KEY"),
         ("f", "os.environ/GEMINI_API_KEY")],
        [("pro", ["gemini-3-8-flash", "g", "h"]), ("flash", ["f"]), ("code-agent", ["gemini-3-8-flash"]),
         ("pro-private", ["gemini-3-8-flash", "h"]), ("flash-private", ["f"])],
        {"pro": "gemini-3-8-flash", "flash": "f", "code-agent": "gemini-3-8-flash", "pro-private": "gemini-3-8-flash",
         "flash-private": "f"})
    document["router_settings"]["max_fallbacks"] = 4294967295
    document["router_settings"][LITELLM_REFERENCES] = references
    return _with_tts(_with_stt(document, "GEMINI_API_KEY"))


def _cloudflare_document(decision=True, extraction=True, **faults):
    """A Cloudflare-only rendering: its "code-agent" router, and the decision and extraction routers its key
    serves, the one a case leaves out missing and the faults it asks for on the decision router."""
    document = _litellm_document([("glm", "os.environ/CLOUDFLARE_API_KEY")], [("code-agent", ["glm"])],
                                 {"code-agent": "glm"})
    if decision:
        document = _with_media(document, "decision", "CLOUDFLARE_API_KEY", ("clef-a", "clef-b"), **faults)
    if extraction:
        document = _with_media(document, "extraction", "CLOUDFLARE_API_KEY", ("clairic-a",))
    return document


def _decision_chat_member():
    document = _cloudflare_document()
    document["router_settings"]["fallbacks"][1]["decision"].append("glm")
    return document


def _stt_document(**faults):
    """A Groq-only rendering with its "code-agent" router and a "stt" router, the faults a case asks for."""
    document = _litellm_document([("qwen", "os.environ/GROQ_API_KEY")], [("code-agent", ["qwen"])],
                                 {"code-agent": "qwen"})
    return _with_stt(document, **faults)


_FREE_STAND_IN_ONLY = _with_stt(_litellm_document(
    [("mistral-large", "os.environ/GROQ_API_KEY")],
    [("code-agent", ["mistral-large"]), ("code", ["mistral-large"])],
    {"code-agent": "mistral-large", "code": "mistral-large"},
), "GROQ_API_KEY")

def _stt_alias_off_head():
    """The head table naming the second member: the template's filter finds no head to take out first."""
    document = _stt_document(entries=("whisper-a", "whisper-b"))
    document["router_settings"]["fallbacks"][-1]["stt"] = ["whisper-a", "whisper-b"]
    document["router_settings"]["model_group_alias"]["stt"] = "whisper-b"
    return document


def _stt_entry():
    document = _stt_document()
    document["model_list"].append({"model_name": "stt", "litellm_params": {"api_key": "os.environ/GROQ_API_KEY"},
                                   "model_info": {"mode": "audio_transcription", "access_groups": ["STT"]}})
    return document


def _entry_without_group():
    document = _litellm_document([("a", "os.environ/GEMINI_API_KEY")], [("code-agent", ["a"])], {"code-agent": "a"})
    del document["model_list"][0]["model_info"]["access_groups"]
    return document


def _agent_member_without_its_group():
    document = _litellm_document([("a", "os.environ/GEMINI_API_KEY")], [("code-agent", ["a"])], {"code-agent": "a"})
    document["model_list"][0]["model_info"]["access_groups"] = ["LLM", LITELLM_DATA_PRIVATE]
    return _with_stt(document, "GEMINI_API_KEY")


def _agent_group_before_the_data_group():
    document = _litellm_document([("a", "os.environ/GEMINI_API_KEY")], [("code-agent", ["a"])], {"code-agent": "a"})
    document["model_list"][0]["model_info"]["access_groups"] = ["LLM", LITELLM_AGENT_GROUP, LITELLM_DATA_PRIVATE]
    return _with_stt(document, "GEMINI_API_KEY")


def _agent_group_outside_the_cascade():
    document = _litellm_document([("a", "os.environ/GEMINI_API_KEY"), ("b", "os.environ/GEMINI_API_KEY")],
                                 [("code-agent", ["a"]), ("flash", ["b", "a"])], {"code-agent": "a", "flash": "b"})
    document["model_list"][1]["model_info"]["access_groups"] = ["LLM", LITELLM_DATA_PRIVATE, LITELLM_AGENT_GROUP]
    return _with_stt(document, "GEMINI_API_KEY")


def _entry_in_the_wrong_group():
    document = _litellm_document([("a", "os.environ/GEMINI_API_KEY"), ("vectors", "os.environ/GEMINI_API_KEY", "embedding")],
                                 [("code-agent", ["a"])], {"code-agent": "a"})
    document["model_list"][1]["model_info"]["access_groups"] = ["LLM", LITELLM_DATA_PRIVATE]
    return document


def _rerank_in_the_wrong_group():
    document = _litellm_document([("a", "os.environ/GEMINI_API_KEY"), ("reranker", "os.environ/GEMINI_API_KEY", "rerank")],
                                 [("code-agent", ["a"])], {"code-agent": "a"})
    document["model_list"][1]["model_info"]["access_groups"] = ["Embeddings"]
    return document


def _stt_chat_member():
    document = _stt_document()
    document["router_settings"]["fallbacks"][-1]["stt"].append("qwen")
    return document


def _stt_in_chat_cascade():
    document = _stt_document()
    document["router_settings"]["fallbacks"].append({"flash": []})
    document["router_settings"]["model_group_alias"]["flash"] = "whisper-a"
    return document


def _tts_document(**faults):
    """A Gemini-only rendering: its chat router, the transcription router its key also serves, and the speech
    router with its alias, the faults a case asks for."""
    document = _with_stt(_litellm_document([("chat", "os.environ/GEMINI_API_KEY")], [("code-agent", ["chat"])],
                                           {"code-agent": "chat"}), variable="GEMINI_API_KEY")
    return _with_tts(document, **faults)


_TTS_ONLY = _tts_document()


def _rerank_document(entries=("rerank-a", "rerank-b"), **faults):
    """The Gemini-only rendering with a rerank router over entries read from the Voyage key."""
    return _with_media(_tts_document(), "rerank", "VOYAGE_API_KEY", entries, **faults)


_RERANK_ROUTED = _rerank_document()


def _tts_fault(fault):
    """A Gemini-only rendering with one fault in its speech router."""
    document = _tts_document(entries=("a-tts", "b-tts") if fault == "off-head" else ("a-tts",))
    router_settings = document["router_settings"]
    cascades = {name: members for item in router_settings["fallbacks"] for name, members in item.items()}
    if fault == "entry":
        document["model_list"].append({"model_name": "tts",
                                       "model_info": {"mode": "audio_speech", "access_groups": ["TTS"]},
                                       "litellm_params": {"api_key": "os.environ/GEMINI_API_KEY"}})
    elif fault == "off-head":
        cascades["tts"][:] = ["a-tts", "b-tts"]
        router_settings["model_group_alias"]["tts"] = "b-tts"
    elif fault == "text-member":
        cascades["tts"].append("chat")
    elif fault == "in-text-cascade":
        router_settings["fallbacks"].append({"pro": ["a-tts"]})
        router_settings["model_group_alias"]["pro"] = "chat"
    return document


def _fiction_document(entries=("aion-a", "aion-b"), cascade=True, head=True):
    """An Aion-Labs-only rendering: the router of the models kept apart, over entries in the group of their own."""
    document = _litellm_document([(name, "os.environ/AION_LABS_API_KEY") for name in entries], [], {})
    if cascade:
        document["router_settings"]["fallbacks"].append({"fiction": list(entries[1:] if head else entries)})
    if head:
        document["router_settings"]["model_group_alias"]["fiction"] = entries[0]
    return document


def _fiction_fault(fault):
    """An Aion-Labs-only rendering with one fault in the way its models are kept apart."""
    document = _fiction_document()
    if fault == "llm-group":
        document["model_list"][0]["model_info"]["access_groups"] = ["LLM"]
    elif fault == "in-text-cascade":
        document["router_settings"]["fallbacks"].append({"flash": []})
        document["router_settings"]["model_group_alias"]["flash"] = "aion-a"
    elif fault == "other-member":
        document["model_list"].append({"model_name": "chat", "model_info": {"access_groups": ["LLM"]},
                                       "litellm_params": {"api_key": "os.environ/GEMINI_API_KEY"}})
        document["router_settings"]["fallbacks"][0]["fiction"].append("chat")
    elif fault == "fiction-group-elsewhere":
        document["model_list"].append({"model_name": "chat", "litellm_params": {"api_key": "os.environ/GEMINI_API_KEY"},
                                       "model_info": {"access_groups": ["Fiction"]}})
    return document


def _meganova_document(fiction_group="Fiction", chat_group="LLM", fiction_routed=True):
    """A MegaNova-only rendering: one chat entry in the text cascade and one role-play entry, which is in the router of the
    models kept apart when "fiction_routed" says so, each in the group a case gives it. The key is kept apart by router, so
    the group of an entry is the one its cascade gives it."""
    document = _litellm_document([("mn-chat", "os.environ/MEGANOVA_API_KEY"), ("mn-play", "os.environ/MEGANOVA_API_KEY")],
                                 [("flash-lite", ["mn-chat"])], {"flash-lite": "mn-chat"})
    document = _with_stt(document, variable="MEGANOVA_API_KEY")
    if fiction_routed:
        document["router_settings"]["fallbacks"].append({"fiction": []})
        document["router_settings"]["model_group_alias"]["fiction"] = "mn-play"
    else:
        document["router_settings"]["fallbacks"][0]["flash-lite"].append("mn-play")
    chat, play = document["model_list"][:2]
    chat["model_info"]["access_groups"] = [chat_group, "Public-Data-Only"]
    play["model_info"]["access_groups"] = [fiction_group, "Public-Data-Only"]
    return document


def _paid_document(entries=("claude-a", "claude-b"), cascade=True, head=True):
    """An Anthropic-only rendering: the router of the models paid from a credit, over entries in "LLM"."""
    document = _litellm_document([(name, "os.environ/ANTHROPIC_CONSOLE_API_KEY") for name in entries], [], {})
    if cascade:
        document["router_settings"]["fallbacks"].append({"paid": list(entries[1:] if head else entries)})
    if head:
        document["router_settings"]["model_group_alias"]["paid"] = entries[0]
    return document


def _paid_fault(fault):
    """An Anthropic and OpenRouter rendering with one fault in the way the models paid from a credit are kept apart:
    OpenRouter's key serves a text router and no router of another kind."""
    document = _paid_document()
    document["model_list"].append({"model_name": "chat", "litellm_params": {"model": "x/chat",
                                                                           "api_key": "os.environ/OPENROUTER_API_KEY"},
                                   "model_info": {"max_input_tokens": 131072,
                                                  "access_groups": litellm_access_groups(None, "os.environ/OPENROUTER_API_KEY")}})
    fallbacks, aliases = document["router_settings"]["fallbacks"], document["router_settings"]["model_group_alias"]
    if fault == "in-text-cascade":
        fallbacks.append({"flash": ["claude-a"]})
    elif fault == "in-agent-cascade":
        fallbacks.append({"code-agent": ["claude-a"]})
        document["model_list"][-1]["model_info"]["access_groups"].append(LITELLM_AGENT_GROUP)
        document["model_list"][0]["model_info"]["access_groups"].append(LITELLM_AGENT_GROUP)
    else:
        fallbacks.append({"flash": []})
        if fault == "other-member":
            fallbacks[0]["paid"].append("chat")
    aliases.setdefault("flash", "chat")
    if fault == "in-agent-cascade":
        aliases["code-agent"] = "chat"
    return document


def _tier_router_document(routers=("pro", "flash", "flash-lite"), tier_router=True, **faults):
    """The three text routers over one OpenRouter model, and the router that picks among them as the template writes
    it, with `faults` replacing parts of it: "tiers", "settings" and "configuration" for what its configuration
    holds, "parameters" for what sits beside it in litellm_params, "cascade" and "alias" for what it must not have,
    "twice" for a second entry."""
    document = _litellm_document([("a", "os.environ/OPENROUTER_API_KEY")], [(router, ["a"]) for router in routers],
                                 {router: "a" for router in routers})
    if tier_router:
        configuration = {
            "tiers": faults.get("tiers", {tier: LITELLM_ROUTER_PUBLIC_NAMES[router]
                                          for tier, router in LITELLM_TIER_ROUTER_TIERS.items()}),
            **faults.get("settings", LITELLM_TIER_ROUTER_SETTINGS), **faults.get("configuration", {}),
        }
        entry = {"model_name": LITELLM_TIER_ROUTER, "model_info": {"access_groups": ["LLM", "Public-Data-Only"]},
                 "litellm_params": {"model": LITELLM_TIER_ROUTER_MODEL, "complexity_router_config": configuration,
                                    **faults.get("parameters", {})}}
        document["model_list"] += [entry, copy.deepcopy(entry)] if faults.get("twice") else [entry]
    if faults.get("cascade"):
        document["router_settings"]["fallbacks"].append({LITELLM_TIER_ROUTER: ["a"]})
    if faults.get("alias"):
        document["router_settings"]["model_group_alias"][LITELLM_TIER_ROUTER] = "a"
    return document


def _data_group_fault(base, groups=None, key=None, entry=0):
    """The rendering `base` with the groups, or the key, of one entry replaced."""
    document = copy.deepcopy(base)
    if groups is not None:
        document["model_list"][entry]["model_info"]["access_groups"] = groups
    if key is not None:
        document["model_list"][entry]["litellm_params"]["api_key"] = key
    return document


def _with_omniroute(document, name):
    """The entry `name` of a rendering written the way the template writes OmniRoute's: its address, and its groups."""
    for entry in document["model_list"]:
        if entry["model_name"] == name:
            entry["litellm_params"]["api_base"] = LITELLM_DATA_GATEWAY_BASES["OmniRoute"]
            entry["model_info"]["access_groups"] = litellm_access_groups(
                None, entry["litellm_params"]["api_key"], LITELLM_DATA_GATEWAY_BASES["OmniRoute"])
    return document


def _omniroute_document(**overrides):
    """One entry on OmniRoute as the template writes it: a literal marker, its address, no header to blank."""
    return _keyless_document("Kilo", api_base=EGRESS_RELAY_BASES["OmniRoute"], api_key="omniroute-no-key-needed",
                             extra_headers=None, **overrides)


def _with_extra_entry(name, mode=None, cascaded=False):
    """The stand-in-provider-only rendering with one more entry, uncascaded unless `cascaded` puts it in both text cascades."""
    document = copy.deepcopy(_FREE_STAND_IN_ONLY)
    document["model_list"].append(
        {"model_name": name, "litellm_params": {"model": "x/" + name, "api_key": "os.environ/GROQ_API_KEY"},
         "model_info": {**({"mode": mode} if mode else {}), "access_groups": litellm_access_groups(mode, "os.environ/GROQ_API_KEY")}})
    if cascaded:
        for cascade in document["router_settings"]["fallbacks"]:
            for router, members in cascade.items():
                if "mistral-large" in members or document["router_settings"]["model_group_alias"].get(router) == "mistral-large":
                    members.append(name)
    return document


def _credential_document(**faults):
    """What the template renders for a Zai and a Groq key given, in credentials, with `faults` spoiling one
    part of it: "credentials" replaces the credential_list, "entry" the one entry's litellm_params."""
    def credential(name, variable):
        return {"credential_name": name, "credential_info": {}, "credential_values": {"api_key": "os.environ/" + variable}}

    return {
        "credential_list": faults.get("credentials", [credential("zai", "ZAI_API_KEY"),
                                                      credential("groq", "GROQ_API_KEY")]),
        "model_list": [{"model_name": "a", "litellm_params": faults.get("entry", {
            "model": "x/a", "litellm_credential_name": "zai"})}],
    }


# (name, the document, the keys it was rendered for, a fragment every run must report -- None when it must pass)
LITELLM_CREDENTIAL_CASES = [
    ("every key a credential, every entry its credential", _credential_document(), {"Zai", "Groq"}, None),
    ("a key given and no credential for it", _credential_document(), {"Zai", "Groq", "Gemini"},
     "the key of GEMINI_API_KEY was given and no credential 'gemini' declares it"),
    ("a credential for a key not given", _credential_document(), {"Zai"},
     "the credential 'groq' is declared and its key was not given"),
    ("an entry naming a credential nobody declares",
     _credential_document(entry={"model": "x/a", "litellm_credential_name": "zaii"}), {"Zai", "Groq"},
     "names the credential 'zaii', which nothing declares"),
    ("an entry with its own key beside its credential",
     _credential_document(entry={"model": "x/a", "litellm_credential_name": "zai",
                                 "api_key": "os.environ/GROQ_API_KEY"}), {"Zai", "Groq"},
     "carries both the credential 'zai' and an api_key of its own"),
    ("an entry reading a key from the environment on itself",
     _credential_document(entry={"model": "x/a", "api_key": "os.environ/ZAI_API_KEY"}), {"Zai", "Groq"},
     "reads ZAI_API_KEY on itself"),
    ("an entry on a keyless gateway keeps its literal marker",
     _credential_document(entry={"model": "x/a", "api_key": "kilo-no-key-needed"}), {"Zai", "Groq"}, None),
    ("a credential named for another provider's key",
     _credential_document(credentials=[
         {"credential_name": "groq", "credential_info": {}, "credential_values": {"api_key": "os.environ/ZAI_API_KEY"}},
         {"credential_name": "zai", "credential_info": {}, "credential_values": {"api_key": "os.environ/ZAI_API_KEY"}}]),
     {"Zai", "Groq"}, "the credential 'groq' reads ZAI_API_KEY, which is 'zai'"),
    ("a credential without its credential_info",
     _credential_document(credentials=[
         {"credential_name": "zai", "credential_values": {"api_key": "os.environ/ZAI_API_KEY"}},
         {"credential_name": "groq", "credential_info": {}, "credential_values": {"api_key": "os.environ/GROQ_API_KEY"}}]),
     {"Zai", "Groq"}, "LiteLLM refuses to start without"),
    ("a credential holding a literal key",
     _credential_document(credentials=[
         {"credential_name": "zai", "credential_info": {}, "credential_values": {"api_key": "sk-clear"}},
         {"credential_name": "groq", "credential_info": {}, "credential_values": {"api_key": "os.environ/GROQ_API_KEY"}}]),
     {"Zai", "Groq"}, "it holds one api_key, read from the environment variable of a provider key"),
    ("a credential holding more than the key",
     _credential_document(credentials=[
         {"credential_name": "zai", "credential_info": {},
          "credential_values": {"api_key": "os.environ/ZAI_API_KEY", "api_base": "https://x"}},
         {"credential_name": "groq", "credential_info": {}, "credential_values": {"api_key": "os.environ/GROQ_API_KEY"}}]),
     {"Zai", "Groq"}, "it holds one api_key, read from the environment variable of a provider key"),
    ("a credential declared twice",
     _credential_document(credentials=[
         {"credential_name": "zai", "credential_info": {}, "credential_values": {"api_key": "os.environ/ZAI_API_KEY"}},
         {"credential_name": "zai", "credential_info": {}, "credential_values": {"api_key": "os.environ/ZAI_API_KEY"}},
         {"credential_name": "groq", "credential_info": {}, "credential_values": {"api_key": "os.environ/GROQ_API_KEY"}}]),
     {"Zai", "Groq"}, "the credential 'zai' is declared twice"),
]


def _heads_document(cascade=("b", "c"), alias="a", entries=("a", "b", "c")):
    """A rendering of one router, "pro", reduced to what check_litellm_heads reads: its entries, its cascade and its
    alias, None for no alias."""
    return {"model_list": [{"model_name": name} for name in entries],
            "router_settings": {"fallbacks": [{"pro": list(cascade)}] if cascade is not None else [],
                                "model_group_alias": {"pro": alias} if alias else {}}}


# (what it is, the rendering, the cascades as written for the same keys, a fragment every run must report -- None when
# it must pass)
LITELLM_HEADS_CASES = [
    ("the alias on the first member written, the cascade the rest", _heads_document(), {"pro": ["a", "b", "c"]}, None),
    ("a head that is its router's only member, its cascade empty", _heads_document(cascade=(), entries=("a",)),
     {"pro": ["a"]}, None),
    ("members written whose entries the keys leave out are not counted",
     _heads_document(cascade=("c",), alias="b", entries=("b", "c")), {"pro": ["a", "b", "c"]}, None),
    ("a router none of whose members is written, not served", _heads_document(cascade=None, alias=None, entries=()),
     {"pro": ["a", "b"]}, None),
    ("the alias on the second member written", _heads_document(cascade=("a", "c"), alias="b"),
     {"pro": ["a", "b", "c"]}, "its cascade as written starts at 'a'"),
    ("the cascade rendered with its head, as it was written", _heads_document(cascade=("a", "b", "c")),
     {"pro": ["a", "b", "c"]}, "renders as ['a', 'b', 'c']"),
    ("the cascade rendered without a member besides its head", _heads_document(cascade=("c",)),
     {"pro": ["a", "b", "c"]}, "renders as ['c']"),
    ("the cascade rendered in another order", _heads_document(cascade=("c", "b")),
     {"pro": ["a", "b", "c"]}, "renders as ['c', 'b']"),
    ("a router served with no member written", _heads_document(), {"pro": []}, "'pro' is served"),
    ("a router not served although a member is written", _heads_document(cascade=None, alias=None),
     {"pro": ["a", "b", "c"]}, "'pro' is not served"),
]


LITELLM_CONFIG_CASES = [
    ("an entry of a Private-Data provider in its type group and that data group", _TTS_ONLY, {"Gemini"}, None),
    ("an entry in its type group alone, with no data group", _data_group_fault(_TTS_ONLY, ["LLM"]), {"Gemini"},
     "of the data group 'Private-Data'"),
    ("an entry in both data groups", _data_group_fault(_TTS_ONLY, ["LLM", "Private-Data", "Public-Data-Only"]),
     {"Gemini"}, "of the data group 'Private-Data'"),
    ("an entry of a Private-Data provider in the other data group",
     _data_group_fault(_TTS_ONLY, ["LLM", "Public-Data-Only"]), {"Gemini"}, "of the data group 'Private-Data'"),
    ("an entry of a Public-Data-Only provider in the group of the other",
     _data_group_fault(_stt_document(), ["LLM", "Private-Data"]), {"Groq"}, "of the data group 'Public-Data-Only'"),
    ("an entry of a Public-Data-Only provider in its data group", _stt_document(), {"Groq"}, None),
    ("an entry with its groups the other way round", _data_group_fault(_TTS_ONLY, ["Private-Data", "LLM"]),
     {"Gemini"}, "of the data group 'Private-Data'"),
    ("an entry in a data group and no type group", _data_group_fault(_TTS_ONLY, ["Private-Data"]), {"Gemini"},
     "of the data group 'Private-Data'"),
    ("an entry of a provider the table has no row for",
     _data_group_fault(_TTS_ONLY, ["LLM"], key="os.environ/UNKNOWN_API_KEY"), {"Gemini"},
     "a provider with no row in LITELLM_DATA_GROUPS"),
    ("an entry of OVHcloud in its data group", _keyless_document("OVHcloud"), set(), None),
    ("an entry of OVHcloud in the other data group",
     _data_group_fault(_keyless_document("OVHcloud"), ["LLM", "Public-Data-Only"]), set(),
     "of the data group 'Private-Data'"),
    ("an entry of Kilo in a Private-Data group",
     _data_group_fault(_keyless_document("Kilo"), ["LLM", "Private-Data"]), set(),
     "of the data group 'Public-Data-Only'"),
    ("an entry of OmniRoute in its data group", _omniroute_document(), set(), None),
    ("an entry of OmniRoute in a Private-Data group",
     _data_group_fault(_omniroute_document(), ["LLM", "Private-Data"]), set(), "of the data group 'Public-Data-Only'"),
    ("an entry of a provider with no free tier in a free cascade",
     _litellm_document([("paid-chat", "os.environ/MISTRAL_API_KEY")], [("flash", ["paid-chat"])], {"flash": "paid-chat"}),
     {"Mistral"}, "an entry of a provider with no free tier"),
    ("an entry of a provider with no free tier in another free cascade",
     _litellm_document([("paid-chat", "os.environ/DEEPSEEK_API_KEY"), ("paid-two", "os.environ/DEEPSEEK_API_KEY")],
                       [("code", ["paid-chat", "paid-two"])], {"code": "paid-chat"}),
     {"DeepSeek"}, "an entry of a provider with no free tier"),
    ("the key of a provider with no free tier given and its entries commented out",
     _litellm_document([], [], {}), {"Mistral", "DeepSeek"}, None),
    ("the key of a provider with a free tier given and no entry",
     _litellm_document([], [], {}), {"Groq"}, "no entry reads GROQ_API_KEY"),
    ("the entries of a provider with no free tier in the router of the models paid from a credit",
     _paid_document(), {"Anthropic"}, None),
    ("an entry in no cascade and behind no alias", _with_extra_entry("orphan"), {"Groq"},
     "'orphan' is in no cascade and behind no alias"),
    ("an entry declared called by name, in no cascade", _with_extra_entry("orpheus-v1-english-groq"), {"Groq"}, None),
    ("an embedding entry in no cascade", _with_extra_entry("an-embedding", "embedding"), {"Groq"}, None),
    ("an entry declared called by name that a cascade reaches", _with_extra_entry("orpheus-v1-english-groq", cascaded=True),
     {"Groq"}, "declared as called by name and a cascade or an alias reaches it"),
    ("an entry of a mode with a router in no cascade", _with_extra_entry("a-decision", "evaluation"), {"Groq"},
     "'a-decision' is in no cascade and behind no alias"),
    ("a router served by its cascade's head", _FREE_STAND_IN_ONLY, {"Groq"}, None),
    ("the router of the models kept apart, served by its cascade's head", _fiction_document(), {"Aion_Labs"}, None),
    ("the router of the models kept apart, absent although Aion Labs has a key", _fiction_document(head=False),
     {"Aion_Labs"}, "'fiction' is absent"),
    ("the router of the models kept apart, with no cascade", _fiction_document(cascade=False), {"Aion_Labs"},
     "a router and its cascade stand or fall together"),
    ("the router of the models kept apart, served by a Groq key alone", _fiction_document(), {"Groq"},
     "'fiction' is served"),
    ("an entry of the models kept apart in the group of the text models", _fiction_fault("llm-group"),
     {"Aion_Labs"}, "makes it a 'Fiction' entry"),
    ("an entry of another provider in the group of the models kept apart", _fiction_fault("fiction-group-elsewhere"),
     {"Aion_Labs", "Gemini"}, "makes it a 'LLM' entry"),
    ("a model kept apart in a text cascade", _fiction_fault("in-text-cascade"), {"Aion_Labs"},
     "the cascade of 'flash' names 'aion-a'"),
    ("a model that is not kept apart in the router that holds them", _fiction_fault("other-member"),
     {"Aion_Labs", "Gemini"}, "the cascade of 'fiction' names 'chat'"),
    ("a model of a key kept apart by router, in the router and in its group, beside a chat model of the same key",
     _meganova_document(), {"MegaNova"}, None),
    ("a member of the router kept apart by router in the group of the text models", _meganova_document(fiction_group="LLM"),
     {"MegaNova"}, "makes it a 'Fiction' entry"),
    ("an entry of a key kept apart by router, in the group of the router and in no cascade of it",
     _meganova_document(fiction_routed=False, fiction_group="Fiction"), {"MegaNova"}, "makes it a 'LLM' entry"),
    ("the router of the models paid from a credit, served by its cascade's head", _paid_document(), {"Anthropic"}, None),
    ("the router of the models paid from a credit, absent although Anthropic has a key", _paid_document(head=False),
     {"Anthropic"}, "'paid' is absent"),
    ("the router of the models paid from a credit, served by a Groq key alone", _paid_document(), {"Groq"},
     "'paid' is served"),
    ("the router of the models paid from a credit beside a free router", _paid_fault("none"), {"Anthropic", "OpenRouter"},
     None),
    ("a model paid from a credit in a free cascade", _paid_fault("in-text-cascade"), {"Anthropic", "OpenRouter"},
     "a model of Anthropic, which is kept apart in 'paid'"),
    ("a model paid from a credit in the agent's cascade", _paid_fault("in-agent-cascade"), {"Anthropic", "OpenRouter"},
     "the cascade of 'code-agent' names 'claude-a', a model of Anthropic"),
    ("a free model in the router of the models paid from a credit", _paid_fault("other-member"), {"Anthropic", "OpenRouter"},
     "the cascade of 'paid' names 'chat', which is no model of Anthropic"),
    ("an alias with no cascade of its own",
     _litellm_document([("mistral-large", "os.environ/GROQ_API_KEY")], [("code-agent", ["mistral-large"])],
                       {"code-agent": "mistral-large", "code": "mistral-large"}),
     {"Groq"}, "has no cascade under its own name"),
    ("an alias that is no router",
     _litellm_document([("mistral-large", "os.environ/GROQ_API_KEY")],
                       [("code-agent", ["mistral-large"]), ("extra", ["mistral-large"])],
                       {"code-agent": "mistral-large", "extra": "mistral-large"}),
     {"Groq"}, "is no router"),
    ("an entry reading a key nobody gave",
     _litellm_document([("a", "os.environ/OPENROUTER_API_KEY"), ("mistral-large", "os.environ/GROQ_API_KEY")],
                       [("code-agent", ["mistral-large"])], {"code-agent": "mistral-large"}),
     {"Groq"}, "whose key was not given"),
    ("a key given and read by no entry",
     _litellm_document([("mistral-large", "os.environ/ZAI_API_KEY")], [("code-agent", ["mistral-large"])],
                       {"code-agent": "mistral-large"}),
     {"Zai", "Groq"}, "no entry reads GROQ_API_KEY"),
    ("a cascade naming a model that is not listed",
     _litellm_document([("mistral-large", "os.environ/GROQ_API_KEY")],
                       [("code-agent", ["mistral-large", "codestral"])], {"code-agent": "mistral-large"}),
     {"Groq"}, "names 'codestral'"),
    ("a cascade keyed on a name the proxy does not know",
     _litellm_document([("mistral-large", "os.environ/GROQ_API_KEY")],
                       [("code-agent", ["mistral-large"]), ("flash", ["mistral-large"])],
                       {"code-agent": "mistral-large"}),
     {"Groq"}, "neither a model_list entry nor an alias"),
    ("an alias of an alias", _litellm_document([("mistral-large", "os.environ/GROQ_API_KEY")],
                                               [("code-agent", ["mistral-large"])],
                                               {"code-agent": "mistral-large", "flash": "code-agent"}),
     {"Groq"}, "resolves an alias once"),
    ("an alias on the second member of its cascade, which the cascade still holds",
     _litellm_document([("mistral-large", "os.environ/GROQ_API_KEY"), ("codestral", "os.environ/GROQ_API_KEY")],
                       [("code-agent", ["mistral-large", "codestral"])], {"code-agent": "codestral"}),
     {"Groq"}, "the model its alias already calls"),
    ("a cascade that starts again with the head its alias calls", _with_head_again(), {"Groq"},
     "holds 'mistral-large', the model its alias already calls"),
    ("a cascade listed twice",
     _litellm_document([("mistral-large", "os.environ/GROQ_API_KEY")],
                       [("code-agent", ["mistral-large"]), ("code-agent", ["mistral-large"])],
                       {"code-agent": "mistral-large"}),
     {"Groq"}, "twice"),
    ("a router whose head is its only member, its cascade left empty",
     _with_stt(_litellm_document([("mistral-large", "os.environ/GROQ_API_KEY")], [("code-agent", ["mistral-large"])],
                                 {"code-agent": "mistral-large"}), "GROQ_API_KEY"),
     {"Groq"}, None),
    ("an empty cascade under an entry's own name",
     _litellm_document([("mistral-large", "os.environ/GROQ_API_KEY")],
                       [("code-agent", ["mistral-large"]), ("mistral-large", [])], {"code-agent": "mistral-large"}),
     {"Groq"}, "is empty"),
    ("code-agent missing although Groq has a key",
     _litellm_document([("mistral-large", "os.environ/GROQ_API_KEY")], [], {}),
     {"Groq"}, "'code-agent' is absent"),
    ("code-agent served by an OpenRouter key alone",
     _litellm_document([("gpt", "os.environ/OPENROUTER_API_KEY")], [("code-agent", ["gpt"])], {"code-agent": "gpt"}),
     {"OpenRouter"}, "'code-agent' is served"),
    ("code-agent served by a Groq key",
     _stt_document(), {"Groq"}, None),
    ("code-agent served by a Cloudflare key",
     _cloudflare_document(), {"Cloudflare"}, None),
    ("the decision router absent although Cloudflare has a key",
     _cloudflare_document(decision=False), {"Cloudflare"}, "'decision' is absent"),
    ("the extraction router absent although Cloudflare has a key",
     _cloudflare_document(extraction=False), {"Cloudflare"}, "'extraction' is absent"),
    ("the decision router's alias missing",
     _cloudflare_document(head=False), {"Cloudflare"}, "'decision'"),
    ("a chat model in the decision router",
     _decision_chat_member(), {"Cloudflare"}, "'glm'"),
    ("code-agent missing although Cloudflare has a key",
     _litellm_document([("glm", "os.environ/CLOUDFLARE_API_KEY")], [], {}),
     {"Cloudflare"}, "'code-agent' is absent"),
    ("code-agent served by a Z AI key",
     _litellm_document([("glm", "os.environ/ZAI_API_KEY")], [("code-agent", ["glm"])], {"code-agent": "glm"}),
     {"Zai"}, None),
    ("code-agent missing although Z AI has a key",
     _litellm_document([("glm", "os.environ/ZAI_API_KEY")], [], {}),
     {"Zai"}, "'code-agent' is absent"),
    ("code-agent served by an NVIDIA key",
     _litellm_document([("glm", "os.environ/NVIDIA_NIM_API_KEY")], [("code-agent", ["glm"])], {"code-agent": "glm"}),
     {"NVIDIA"}, None),
    ("code-agent missing although NVIDIA has a key",
     _litellm_document([("glm", "os.environ/NVIDIA_NIM_API_KEY")], [], {}),
     {"NVIDIA"}, "'code-agent' is absent"),
    ("code-agent as the cascade of code without the member it leaves out",
     _with_stt(_with_omniroute(_litellm_document(
         [("a", "os.environ/GROQ_API_KEY"), ("b", "os.environ/GROQ_API_KEY"),
          ("omniroute-free-code", "omniroute-no-key-needed")],
         [("code", ["a", "b", "omniroute-free-code"]), ("code-agent", ["a", "b"])],
         {"code": "a", "code-agent": "a"}), "omniroute-free-code"), "GROQ_API_KEY"),
     {"Groq"}, None),
    ("code-agent missing a member that code has",
     _litellm_document([("a", "os.environ/GROQ_API_KEY"), ("b", "os.environ/GROQ_API_KEY")],
                       [("code", ["a", "b"]), ("code-agent", ["a"])], {"code": "a", "code-agent": "a"}),
     {"Groq"}, "have drifted apart"),
    ("code-agent holding a member that code lacks",
     _litellm_document([("a", "os.environ/GROQ_API_KEY"), ("b", "os.environ/GROQ_API_KEY")],
                       [("code", ["a"]), ("code-agent", ["a", "b"])], {"code": "a", "code-agent": "a"}),
     {"Groq"}, "have drifted apart"),
    ("code-agent in another order than code",
     _litellm_document([("a", "os.environ/GROQ_API_KEY"), ("b", "os.environ/GROQ_API_KEY")],
                       [("code", ["a", "b"]), ("code-agent", ["b", "a"])], {"code": "a", "code-agent": "b"}),
     {"Groq"}, "have drifted apart"),
    ("code-agent holding the member it must leave out",
     _with_omniroute(_litellm_document([("a", "os.environ/GROQ_API_KEY"),
                                        ("omniroute-free-code", "omniroute-no-key-needed")],
                                       [("code", ["a", "omniroute-free-code"]),
                                        ("code-agent", ["a", "omniroute-free-code"])],
                                       {"code": "a", "code-agent": "a"}), "omniroute-free-code"),
     {"Groq"}, "have drifted apart"),
    ("a private twin holding its router's Private-Data members, in its order", _twin_document(("gemini-3-8-flash", "h")),
     {"Gemini", "Groq"}, None),
    ("a private twin holding a Public-Data-Only entry", _twin_document(("gemini-3-8-flash", "g", "h")),
     {"Gemini", "Groq"}, "which is not in 'Private-Data'"),
    ("a private twin headed by a Public-Data-Only entry", _twin_document(("g", "gemini-3-8-flash", "h"), ("g", "gemini-3-8-flash", "h")),
     {"Gemini", "Groq"}, "names 'g', which is not in 'Private-Data'"),
    ("a private twin in another order than its router", _twin_document(("h", "gemini-3-8-flash")),
     {"Gemini", "Groq"}, "where the 'Private-Data' members of 'pro', in its order, are ['gemini-3-8-flash', 'h']"),
    ("a private twin missing, its router holding Private-Data members", _twin_document(None),
     {"Gemini", "Groq"}, "the order of 'pro-private', head first, is []"),
    ("a private twin falling back on the twin of the router its router falls back on",
     _twin_ladder_document({"pro": ["flash"], "pro-private": ["flash-private"]}), {"Gemini", "Groq"}, None),
    ("a private twin falling back on nothing where its router falls back on a router",
     _twin_ladder_document({"pro": ["flash"]}), {"Gemini", "Groq"},
     "the cascade of 'pro-private' falls back on [], where 'pro' falls back on ['flash'], whose twins are ['flash-private']"),
    ("a private twin falling back on a public router", _twin_ladder_document({"pro": ["flash"], "pro-private": ["flash"]}),
     {"Gemini", "Groq"}, "the cascade of 'pro-private' falls back on ['flash']"),
    ("a private twin falling back on a router where its router falls back on none",
     _twin_ladder_document({"pro-private": ["flash-private"]}), {"Gemini", "Groq"},
     "where 'pro' falls back on [], whose twins are []"),
    ("a router served as an alias by its cascade's head, Gemini having a key",
     _with_tts(_with_stt(_litellm_document([("gemini-3-8-flash", "os.environ/GEMINI_API_KEY")],
                                           [("pro", ["gemini-3-8-flash"]), ("code-agent", ["gemini-3-8-flash"])],
                                           {"pro": "gemini-3-8-flash", "code-agent": "gemini-3-8-flash"}),
                         "GEMINI_API_KEY")),
     {"Gemini"}, None),
    *[case for gateway in LITELLM_KEYLESS_BASES for case in (
        (f"an entry of {gateway}, one as the template writes it", _keyless_document(gateway), set(), None),
        (f"an entry of {gateway}, one reading a key", _keyless_document(gateway, api_key="os.environ/ANY_API_KEY"), set(),
         "does not carry a literal marker"),
        (f"an entry of {gateway}, one with no api_key", _keyless_document(gateway, api_key=None), set(),
         "does not carry a literal marker"),
        (f"code-agent leaving out a member of {gateway} that code holds", _keyless_member_document(gateway, True),
         {"Groq"}, None),
        (f"code-agent holding a member of {gateway} that code holds", _keyless_member_document(gateway, False),
         {"Groq"}, "have drifted apart"),
    )],
    *[case for gateway in LITELLM_BLANKED_AUTHORIZATION for case in (
        (f"an entry of {gateway}, one that does not blank the header", _keyless_document(gateway, extra_headers=None), set(),
         "does not blank its Authorization header"),
        (f"an entry of {gateway}, one whose header is blanked to a token",
         _keyless_document(gateway, extra_headers={"Authorization": "Bearer x"}), set(),
         "does not blank its Authorization header"),
        (f"an entry of {gateway}, one blanking another header", _keyless_document(gateway, extra_headers={"X-Other": ""}),
         set(), "does not blank its Authorization header"),
    )],
    # OVHcloud's entries go through the relay and carry no header of their own, and one that names OVHcloud's own
    # address is refused with the relay named: LiteLLM cannot send it a request the endpoint serves.
    ("an entry of OVHcloud, one still blanking the header",
     _keyless_document("OVHcloud", extra_headers={"Authorization": ""}), set(), "sets an Authorization header of its own"),
    ("an entry of OVHcloud, one sending a token as the header",
     _keyless_document("OVHcloud", extra_headers={"authorization": "Bearer x"}), set(),
     "sets an Authorization header of its own"),
    ("an entry of OVHcloud, one setting another header", _keyless_document("OVHcloud", extra_headers={"X-Other": "1"}),
     set(), None),
    ("an entry on OVHcloud's own address", _keyless_document("OVHcloud", api_base=OVHCLOUD_DIRECT_BASE), set(),
     f"Set its api_base to {OVHCLOUD_RELAY_BASE!r}"),
    ("an entry on OVHcloud's own address, still blanking the header",
     _keyless_document("OVHcloud", api_base=OVHCLOUD_DIRECT_BASE, extra_headers={"Authorization": ""}), set(),
     "is on OVHcloud's own address"),
    # An "openai/" entry is called through the OpenAI client, which retries by itself unless the entry says it must not.
    ("an openai/ entry with max_retries 0, as the template writes it", _keyless_document(), set(), None),
    ("an openai/ entry with no max_retries", _keyless_document(max_retries=None), set(),
     "does not set max_retries to 0"),
    ("an openai/ entry with max_retries 2", _keyless_document(max_retries=2), set(), "does not set max_retries to 0"),
    ("an openai/ entry with max_retries False", _keyless_document(max_retries=False), set(),
     "does not set max_retries to 0"),
    ("an openai/ entry with max_retries a string", _keyless_document(max_retries="0"), set(),
     "does not set max_retries to 0"),
    # LiteLLM drops max_retries for these two providers unless the entry lists it among the parameters it lets through.
    *[case for prefix in ("nvidia_nim/", "zai/") for case in (
        (f"a {prefix} entry with max_retries 0 and the parameter let through, as the template writes it",
         _keyless_document(model=prefix + "vendor/model", allowed_openai_params=["max_retries"]), set(), None),
        (f"a {prefix} entry with max_retries 0 and a list that holds other parameters too",
         _keyless_document(model=prefix + "vendor/model", allowed_openai_params=["reasoning_effort", "max_retries"]),
         set(), None),
        (f"a {prefix} entry with max_retries 0 and no allowed_openai_params",
         _keyless_document(model=prefix + "vendor/model"), set(), "does not set max_retries to 0 and list"),
        (f"a {prefix} entry with max_retries 0 and a list that lacks it",
         _keyless_document(model=prefix + "vendor/model", allowed_openai_params=["reasoning_effort"]), set(),
         "does not set max_retries to 0 and list"),
        (f"a {prefix} entry that lets the parameter through and sets no max_retries",
         _keyless_document(model=prefix + "vendor/model", max_retries=None, allowed_openai_params=["max_retries"]),
         set(), "does not set max_retries to 0 and list"),
        (f"a {prefix} entry that lets the parameter through and sets max_retries 2",
         _keyless_document(model=prefix + "vendor/model", max_retries=2, allowed_openai_params=["max_retries"]),
         set(), "does not set max_retries to 0 and list"),
        (f"a {prefix} entry whose allowed_openai_params is a string",
         _keyless_document(model=prefix + "vendor/model", allowed_openai_params="max_retries"), set(),
         "does not set max_retries to 0 and list"),
    )],
    ("an entry of another provider needs no max_retries", _keyless_document(model="gemini/vendor-model", max_retries=None),
     set(), None),
    ("a text entry of Cloudflare as the template writes it", _short_answer_document(), set(), None),
    ("a text entry of Cloudflare limited by max_completion_tokens",
     _short_answer_document(max_tokens=None, max_completion_tokens=32768), set(), None),
    ("a text entry of Cloudflare with no limit", _short_answer_document(max_tokens=None), set(),
     "sets no positive max_tokens nor max_completion_tokens"),
    ("a text entry of Cloudflare limited to zero", _short_answer_document(max_tokens=0), set(),
     "sets no positive max_tokens nor max_completion_tokens"),
    ("a text entry of Cloudflare whose limit is a string", _short_answer_document(max_tokens="32768"), set(),
     "sets no positive max_tokens nor max_completion_tokens"),
    ("a text entry of Cloudflare whose limit is a boolean", _short_answer_document(max_tokens=True), set(),
     "sets no positive max_tokens nor max_completion_tokens"),
    ("an entry of Cloudflare that is no text model needs no limit",
     _short_answer_document(mode="embedding", max_tokens=None), set(), None),
    ("a text entry of Groq with no limit", _short_answer_document(model="groq/vendor/model", max_tokens=None), set(),
     "sets no positive max_tokens nor max_completion_tokens"),
    ("an entry of Groq that is no text model needs no limit",
     _short_answer_document(mode="embedding", model="groq/vendor-embedding", max_tokens=None), set(), None),
    ("a text entry of another provider needs no limit",
     _short_answer_document(model="gemini/vendor-model", max_tokens=None), set(), None),
    ("a member of a cascade with its window", _window_document(), set(), None),
    ("a member of a cascade with no window", _window_document(info={"max_input_tokens": None}), set(),
     "declares no positive model_info.max_input_tokens"),
    ("a member of a cascade whose window is a string", _window_document(info={"max_input_tokens": "131072"}), set(),
     "declares no positive model_info.max_input_tokens"),
    ("an entry called by name, in no cascade, needs no window",
     _window_document(name=next(iter(LITELLM_CALLED_BY_NAME)), info={"max_input_tokens": None}, in_cascade=False),
     set(), None),
    ("a member whose provider publishes no window, listed",
     _window_document(name="glm-5-3-flash-nvidia", info={"max_input_tokens": None}), set(), None),
    ("OpenRouter's free router needs no window",
     _window_document(info={"max_input_tokens": None}, parameters={"model": "openrouter/openrouter/free"}), set(), None),
    ("an OmniRoute route needs no window",
     _window_document(info={"max_input_tokens": None},
                      parameters={"api_base": EGRESS_RELAY_BASES["OmniRoute"], "api_key": "omniroute-no-key-needed",
                                  "extra_headers": None}), set(),
     None),
    ("a length under the maximum output", _window_document(info={"max_output_tokens": 65536},
                                                           parameters={"max_tokens": 32768}), set(), None),
    ("a length above the maximum output", _window_document(info={"max_output_tokens": 16384},
                                                           parameters={"max_completion_tokens": 32768}), set(),
     "above its model_info.max_output_tokens"),
    ("a length that fills the window", _window_document(info={"max_input_tokens": 8192},
                                                        parameters={"max_tokens": 8192}), set(), "leaves no room"),
    ("a maximum output that is no integer", _window_document(info={"max_output_tokens": 1.5}), set(),
     "max_output_tokens 1.5, which is no positive integer"),
    ("an image support that is no boolean", _window_document(info={"supports_vision": "yes"}), set(), "no boolean"),
    ("windows declared with the pre-call checks off", _window_document(pre_call=False), set(),
     "enable_pre_call_checks is not true"),
    ("an entry on another base is held to the table of data groups and not to the keyless shape",
     _keyless_document(api_base="https://api.example.test/v1", extra_headers=None), set(),
     "a provider with no row in LITELLM_DATA_GROUPS"),
    ("a transcription router served by its cascade's head",
     _stt_document(entries=("whisper-a", "whisper-b")), {"Groq"}, None),
    ("a transcription router with no key it routes to",
     _with_stt(_litellm_document([("g", "os.environ/OPENROUTER_API_KEY")], [], {}), "GROQ_API_KEY"),
     {"OpenRouter"}, "'stt' is served"),
    ("a transcription router served by a Gemini key alone",
     _with_tts(_with_stt(_litellm_document([("g", "os.environ/GEMINI_API_KEY")], [("code-agent", ["g"])],
                                           {"code-agent": "g"}), "GEMINI_API_KEY")),
     {"Gemini"}, None),
    ("a transcription router missing although Gemini has a key",
     _litellm_document([("g", "os.environ/GEMINI_API_KEY")], [("code-agent", ["g"])], {"code-agent": "g"}),
     {"Gemini"}, "'stt' is absent"),
    ("a transcription router missing although Groq has a key",
     _litellm_document([("qwen", "os.environ/GROQ_API_KEY")], [("code-agent", ["qwen"])], {"code-agent": "qwen"}),
     {"Groq"}, "'stt' is absent"),
    ("a transcription router whose alias is not its cascade's head",
     _stt_alias_off_head(), {"Groq"}, "the model its alias already calls"),
    ("a transcription router served with no cascade", _stt_document(cascade=False), {"Groq"}, "has no cascade"),
    ("a transcription router that is only a cascade", _stt_document(head=False), {"Groq"}, "not served"),
    ("a transcription router written as an entry of the model list", _stt_entry(), {"Groq"},
     "'stt' is a model_list entry"),
    ("a transcription cascade holding a chat model", _stt_chat_member(), {"Groq"}, "model_info.mode is None"),
    ("a model entry in no access group", _entry_without_group(), {"Gemini"}, "is in the access groups None"),
    ("an embedding entry in the text group", _entry_in_the_wrong_group(), {"Gemini"}, "makes it a 'Embeddings' entry"),
    ("a member of the agent's cascade outside the agent's group", _agent_member_without_its_group(), {"Gemini"},
     "'Private-Data' and a member of the agent's cascade"),
    ("a member of the agent's cascade with the agent's group before its data group",
     _agent_group_before_the_data_group(), {"Gemini"}, "are also in 'Code-Agent', written last"),
    ("the agent's group on an entry outside the agent's cascade", _agent_group_outside_the_cascade(), {"Gemini"},
     "is in the access groups ['LLM', 'Private-Data', 'Code-Agent']"),
    ("a chat cascade holding an audio model", _stt_in_chat_cascade(), {"Groq"}, "a member of a non-chat router"),
    ("a router written as an entry of the model list",
     _litellm_document([("pro", "os.environ/GEMINI_API_KEY"), ("gemini-3-8-flash", "os.environ/GEMINI_API_KEY")],
                       [("pro", ["gemini-3-8-flash"]), ("code-agent", ["gemini-3-8-flash"])],
                       {"code-agent": "gemini-3-8-flash"}),
     {"Gemini"}, "'pro' is a model_list entry"),
    ("an embedding model served by its own name alone",
     _with_tts(_with_stt(_litellm_document([("gemini-3-8-flash", "os.environ/GEMINI_API_KEY"),
                                            ("gemini-embedding-2", "os.environ/GEMINI_API_KEY", "embedding")],
                                           [("pro", ["gemini-3-8-flash"]), ("code-agent", ["gemini-3-8-flash"])],
                                           {"pro": "gemini-3-8-flash", "code-agent": "gemini-3-8-flash"}),
                         "GEMINI_API_KEY")),
     {"Gemini"}, None),
    ("an embedding model in a cascade",
     _litellm_document([("gemini-3-8-flash", "os.environ/GEMINI_API_KEY"),
                        ("gemini-embedding-2", "os.environ/GEMINI_API_KEY", "embedding")],
                       [("pro", ["gemini-3-8-flash", "gemini-embedding-2"]), ("code-agent", ["gemini-3-8-flash"])],
                       {"pro": "gemini-3-8-flash", "code-agent": "gemini-3-8-flash"}),
     {"Gemini"}, "holds the embedding model 'gemini-embedding-2'"),
    ("an embedding model with a cascade of its own",
     _litellm_document([("gemini-3-8-flash", "os.environ/GEMINI_API_KEY"),
                        ("gemini-embedding-2", "os.environ/GEMINI_API_KEY", "embedding")],
                       [("pro", ["gemini-3-8-flash"]), ("code-agent", ["gemini-3-8-flash"]),
                        ("gemini-embedding-2", ["gemini-3-8-flash"])],
                       {"pro": "gemini-3-8-flash", "code-agent": "gemini-3-8-flash"}),
     {"Gemini"}, "has a cascade of its own"),
    ("an alias that resolves to an embedding model",
     _litellm_document([("gemini-3-8-flash", "os.environ/GEMINI_API_KEY"),
                        ("gemini-embedding-2", "os.environ/GEMINI_API_KEY", "embedding")],
                       [("pro", ["gemini-3-8-flash"]), ("code-agent", ["gemini-3-8-flash"]),
                        ("embed", ["gemini-3-8-flash"])],
                       {"pro": "gemini-3-8-flash", "code-agent": "gemini-3-8-flash", "embed": "gemini-embedding-2"}),
     {"Gemini"}, "involves the embedding model 'gemini-embedding-2'"),
    # The kinds of model the gateway has no router for are entries in a group of their own, reached by name.
    *[(f"a {mode} model in no cascade, in the group {group!r} that a key can be limited to",
       _with_tts(_with_stt(_litellm_document([("gemini-3-8-flash", "os.environ/GEMINI_API_KEY"),
                                              ("a-" + mode, "os.environ/GEMINI_API_KEY", mode)],
                                             [("pro", ["gemini-3-8-flash"]), ("code-agent", ["gemini-3-8-flash"])],
                                             {"pro": "gemini-3-8-flash", "code-agent": "gemini-3-8-flash"}),
                           "GEMINI_API_KEY")),
       {"Gemini"}, None)
      for mode, group in LITELLM_ACCESS_GROUPS.items() if mode in LITELLM_UNROUTED_MODES],
    *[(f"a {mode} model in a text cascade",
       _litellm_document([("gemini-3-8-flash", "os.environ/GEMINI_API_KEY"),
                          ("a-" + mode, "os.environ/GEMINI_API_KEY", mode)],
                         [("pro", ["gemini-3-8-flash", "a-" + mode]), ("code-agent", ["gemini-3-8-flash"])],
                         {"pro": "gemini-3-8-flash", "code-agent": "gemini-3-8-flash"}),
       {"Gemini"}, "a member of a non-chat router")
      for mode in sorted(LITELLM_UNROUTED_MODES)],
    *[(f"a {mode} entry in the text group",
       dict(_litellm_document([("gemini-3-8-flash", "os.environ/GEMINI_API_KEY"),
                               ("a-" + mode, "os.environ/GEMINI_API_KEY", mode)],
                              [("pro", ["gemini-3-8-flash"]), ("code-agent", ["gemini-3-8-flash"])],
                              {"pro": "gemini-3-8-flash", "code-agent": "gemini-3-8-flash"}),
            model_list=[{"model_name": "gemini-3-8-flash", "litellm_params": {"model": "x/g",
                                                                                  "api_key": "os.environ/GEMINI_API_KEY"},
                         "model_info": {"access_groups": ["LLM"]}},
                        {"model_name": "a-" + mode, "litellm_params": {"model": "x/a", "api_key": "os.environ/GEMINI_API_KEY"},
                         "model_info": {"mode": mode, "access_groups": ["LLM"]}}]),
       {"Gemini"}, f"makes it a {LITELLM_ACCESS_GROUPS[mode]!r} entry")
      for mode in sorted(LITELLM_UNROUTED_MODES)],
    ("a rerank entry on OpenRouter, which LiteLLM cannot call",
     _with_tts(_with_stt(_uncallable_document("openrouter/nvidia/nemotron-3.5-rerank-8b:free", "rerank"), "GEMINI_API_KEY")),
     {"Gemini"}, "is of a kind LiteLLM cannot call"),
    ("a rerank entry on Voyage, which LiteLLM calls, in the rerank router", _RERANK_ROUTED, {"Gemini", "Voyage_AI"},
     None),
    ("an embedding entry on OpenRouter, which LiteLLM calls",
     _with_tts(_with_stt(_uncallable_document("openrouter/nvidia/nemotron-3.5-embed-1b:free", "embedding"), "GEMINI_API_KEY")),
     {"Gemini"}, None),
    ("a rerank model in no cascade, which no router reaches",
     _with_tts(_with_stt(_litellm_document([("gemini-3-8-flash", "os.environ/GEMINI_API_KEY"),
                                            ("reranker", "os.environ/GEMINI_API_KEY", "rerank")],
                                           [("pro", ["gemini-3-8-flash"]), ("code-agent", ["gemini-3-8-flash"])],
                                           {"pro": "gemini-3-8-flash", "code-agent": "gemini-3-8-flash"}),
                         "GEMINI_API_KEY")),
     {"Gemini"}, "the entry 'reranker' is in no cascade and behind no alias"),
    ("the rerank router served as an alias by its cascade's head", _RERANK_ROUTED, {"Gemini", "Voyage_AI"}, None),
    ("the rerank router served by a Gemini key alone", _RERANK_ROUTED, {"Gemini"}, "'rerank' is served"),
    ("the rerank router absent although Voyage has a key", _tts_document(), {"Gemini", "Voyage_AI"},
     "'rerank' is absent"),
    ("the image router absent although its keyless members need no key", _tts_document(), {"Gemini"},
     "'image' is absent"),
    ("the rerank router served by an AxForge key alone", _with_media(
        _tts_document(), "rerank", "AXFORGE_API_KEY", ("bge-a",)), {"Gemini", "AxForge"}, None),
    ("a rerank model in a text cascade",
     _litellm_document([("gemini-3-8-flash", "os.environ/GEMINI_API_KEY"),
                        ("reranker", "os.environ/GEMINI_API_KEY", "rerank")],
                       [("pro", ["gemini-3-8-flash", "reranker"]), ("code-agent", ["gemini-3-8-flash"])],
                       {"pro": "gemini-3-8-flash", "code-agent": "gemini-3-8-flash"}),
     {"Gemini"}, "a member of a non-chat router"),
    ("a text model in the rerank cascade", _rerank_document(entries=("rerank-a", "rerank-b")) | {
        "router_settings": {**_RERANK_ROUTED["router_settings"],
                            "fallbacks": [{**item, "rerank": [*item["rerank"], "chat"]} if "rerank" in item else item
                                          for item in _RERANK_ROUTED["router_settings"]["fallbacks"]]}},
     {"Gemini", "Voyage_AI"}, "model_info.mode is None"),
    ("a rerank entry in the text group", _rerank_in_the_wrong_group(), {"Gemini"}, "makes it a 'Rerank' entry"),
    ("the speech router served as an alias by its cascade's head", _TTS_ONLY, {"Gemini"}, None),
    ("the speech router written as an entry of the model list", _tts_fault("entry"), {"Gemini"},
     "'tts' is a model_list entry"),
    ("the speech router's alias that is not its cascade's head", _tts_fault("off-head"), {"Gemini"},
     "the model its alias already calls"),
    ("the speech router with no cascade", _tts_document(cascade=False), {"Gemini"},
     "a router and its cascade stand or fall together"),
    ("the speech router absent although Gemini has a key", _tts_document(head=False), {"Gemini"}, "'tts' is absent"),
    ("the speech router served by a Groq key alone", _TTS_ONLY, {"Groq"}, "'tts' is served"),
    ("a text model in the speech cascade", _tts_fault("text-member"), {"Gemini"}, "model_info.mode is None"),
    ("a speech model in a text cascade", _tts_fault("in-text-cascade"), {"Gemini"},
     "the cascade of 'pro' names 'a-tts'"),
    ("the router that picks by complexity, as the template writes it", _tier_router_document(), {"OpenRouter"}, None),
    ("the router that picks by complexity, absent although the three routers are served",
     _tier_router_document(tier_router=False), {"OpenRouter"}, "'Auto' is absent"),
    ("the router that picks by complexity, served although a router its tiers name is not",
     _tier_router_document(routers=("pro", "flash")), {"OpenRouter"}, "'Auto' is served"),
    ("the router that picks by complexity, with one tier on a head model", _tier_router_document(
        tiers={"SIMPLE": "a", "MEDIUM": "Auto-Flash", "COMPLEX": "Auto-Pro", "REASONING": "Auto-Pro"}),
     {"OpenRouter"}, "a tier names a router and not its head"),
    ("the router that picks by complexity, with a tier missing", _tier_router_document(
        tiers={"SIMPLE": "Auto-Flash-Lite", "MEDIUM": "Auto-Flash", "COMPLEX": "Auto-Pro"}),
     {"OpenRouter"}, "the tiers of 'Auto' are"),
    ("the router that picks by complexity, with the output ceiling of the tier left to its default",
     _tier_router_document(settings={"context_compaction": False}), {"OpenRouter"},
     "sets max_tokens_from_tier_model to None"),
    ("the router that picks by complexity, with the compaction left on",
     _tier_router_document(settings={"max_tokens_from_tier_model": False, "context_compaction": True}),
     {"OpenRouter"}, "sets context_compaction to True"),
    ("the router that picks by complexity, with an LLM classifier",
     _tier_router_document(configuration={"classifier_type": "llm"}), {"OpenRouter"}, "the scorer is left at its defaults"),
    ("the router that picks by complexity, with its scoring tuned",
     _tier_router_document(configuration={"dimension_weights": {"codePresence": 0.5}}), {"OpenRouter"},
     "the scorer is left at its defaults"),
    ("the router that picks by complexity, reading a key",
     _tier_router_document(parameters={"api_key": "os.environ/OPENROUTER_API_KEY"}), {"OpenRouter"},
     "reads no key and has no base"),
    ("the router that picks by complexity, on another model",
     _tier_router_document(parameters={"model": "auto_router/auto_router_1"}), {"OpenRouter"},
     "not 'auto_router/complexity_router'"),
    ("the router that picks by complexity, with a cascade of its own",
     _tier_router_document(cascade=True), {"OpenRouter"}, "'Auto' has a cascade of its own"),
    ("the router that picks by complexity, with an alias of its own",
     _tier_router_document(alias=True), {"OpenRouter"}, "'Auto' has an alias of its own"),
    ("the router that picks by complexity, written twice",
     _tier_router_document(twice=True), {"OpenRouter"}, "a model_list entry 2 times"),
]


def _table_without(*names):
    return {name: row for name, row in LITELLM_DATA_GROUPS.items() if name not in names}


# (what it is, the table of data groups, a fragment every run must report -- None when it must pass)
LITELLM_DATA_TABLE_CASES = [
    ("the table as it is", LITELLM_DATA_GROUPS, None),
    ("a provider key with no row", _table_without("GROQ_API_KEY"), "has no row for GROQ_API_KEY"),
    ("a keyless gateway with no row", _table_without("OmniRoute"), "has no row for OmniRoute"),
    ("a row in a group that is neither", {**LITELLM_DATA_GROUPS, "GROQ_API_KEY": ("Sensitive", "x", "y")},
     "is in 'Sensitive'"),
    ("a row with no reason", {**LITELLM_DATA_GROUPS, "GROQ_API_KEY": (LITELLM_DATA_PUBLIC, "", "y")},
     "all non-empty"),
    ("a row with no page", {**LITELLM_DATA_GROUPS, "GROQ_API_KEY": (LITELLM_DATA_PUBLIC, "x", "")}, "all non-empty"),
    ("a row that is not a triple", {**LITELLM_DATA_GROUPS, "GROQ_API_KEY": (LITELLM_DATA_PUBLIC, "x")},
     "all non-empty"),
]


def _entry_with_effort(effort):
    """The stand-in-provider-only rendering with a level set on its one text entry, which has no row in the table."""
    document = copy.deepcopy(_FREE_STAND_IN_ONLY)
    document["model_list"][0]["litellm_params"]["reasoning_effort"] = effort
    return document


# Run through "check_litellm_config", so that a level is judged on every rendering and not only by the function.
LITELLM_CONFIG_CASES += [
    ("a level on a paid model, which the table leaves out", _entry_with_effort("high"), {"Groq"},
     "has no row in LITELLM_REASONING_EFFORTS"),
]


def _effort_entry(model, effort, api_base=None):
    parameters = {"model": model, "api_key": "k", **({"api_base": api_base} if api_base else {}),
                  **({"reasoning_effort": effort} if effort is not None else {})}
    return {"model_name": "an-entry", "litellm_params": parameters}


# (what it is, the entry, a fragment the failure must carry -- None when it must pass)
LITELLM_EFFORT_CASES = [
    ("a level the model takes", _effort_entry("gemini/gemini-4-hydrogen", "xhigh"), None),
    ("a level another model of the same provider takes, and this one does not",
     _effort_entry("gemini/gemini-3.8-flash", "xhigh"), "does not take"),
    ("a level on a model with no values at all", _effort_entry("gemini/gemma-4-31b-it", "high"), "does not take"),
    ("a level on a model absent from the table", _effort_entry("acme/unknown-model", "high"),
     "has no row in LITELLM_REASONING_EFFORTS"),
    ("no level on a model absent from the table", _effort_entry("acme/unknown-model", None), None),
    ("the same id behind a gateway that takes the level",
     _effort_entry("openai/particle-ai/particle-1:free", "max", LITELLM_KEYLESS_BASES["Kilo"]), None),
    ("the same id behind a gateway LiteLLM rewrites the level for",
     _effort_entry("openrouter/particle-ai/particle-1:free", "max"), "does not take"),
    ("an id the table knows behind a base it does not",
     _effort_entry("openai/particle-ai/particle-1:free", "high", "https://elsewhere.example/v1"),
     "has no row in LITELLM_REASONING_EFFORTS"),
    ("a level on a provider LiteLLM does not forward it to", _effort_entry("nvidia_nim/z-ai/glm-5.3-flash", "max"),
     "never reaches its model"),
    ("a level on Cloudflare without allowed_openai_params", _effort_entry("cloudflare/@cf/openai/gpt-oss-120b", "low"),
     "never reaches its model"),
    ("a level on Cloudflare that allowed_openai_params sends",
     {**_effort_entry("cloudflare/@cf/openai/gpt-oss-120b", "low"),
      "litellm_params": {**_effort_entry("cloudflare/@cf/openai/gpt-oss-120b", "low")["litellm_params"],
                         "allowed_openai_params": ["reasoning_effort"]}}, None),
    ("a level sent to Cloudflare that its model does not take",
     {**_effort_entry("cloudflare/@cf/openai/gpt-oss-20b", "max"),
      "litellm_params": {**_effort_entry("cloudflare/@cf/openai/gpt-oss-20b", "max")["litellm_params"],
                         "allowed_openai_params": ["reasoning_effort"]}}, "does not take"),
]


def _named_document(entries=("m",), cascades=("Auto-Pro",), aliases=("Auto-Pro",)):
    """A rendering reduced to the names this translation reads: entries, cascade keys and alias keys."""
    return {
        "model_list": [{"model_name": name, "litellm_params": {"model": "x/" + name}} for name in entries],
        "router_settings": {"fallbacks": [{name: ["m"]} for name in cascades],
                            "model_group_alias": {name: "m" for name in aliases}},
    }


# (what it is, the document, a fragment every run must report -- None when it must pass, and the entries,
# cascade keys and alias keys the translation leaves, in this order)
def _kind_entry(name, mode, key="os.environ/GEMINI_API_KEY", model="x/m"):
    return {"model_name": name, "litellm_params": {"model": model, "api_key": key}, "model_info": {"mode": mode}}


def _ladder_document(pro=("p1", "Auto-Flash", "p2"), flash=("f1", "Auto-Flash-Lite"), lite=("l1",), cap=4294967295,
                     aliases=("Auto-Pro", "Auto-Flash", "Auto-Flash-Lite")):
    """A rendering reduced to three cascades that fall back on one another, as the template writes them without their
    heads, and the cap on the members a request may try; a cap of None leaves it out."""
    settings = {"fallbacks": [{"Auto-Pro": list(pro)}, {"Auto-Flash": list(flash)}, {"Auto-Flash-Lite": list(lite)}],
                "model_group_alias": {name: name.lower() + "-head" for name in aliases}}
    if cap is not None:
        settings["max_fallbacks"] = cap
    return {"model_list": [], "router_settings": settings}


# (what it is, the document, a fragment every run must report -- None when it must pass, and the members the cascade of
# "pro" keeps once its references are taken out)
LITELLM_REFERENCE_CASES = [
    ("a ladder under the largest cap", _ladder_document(), None, ["p1", "p2"]),
    ("no cap: LiteLLM stops at 5", _ladder_document(cap=None), "max_fallbacks is None, and the cascade of 'pro' reaches 6",
     ["p1", "p2"]),
    ("a cap the chain reaches", _ladder_document(cap=6), "max_fallbacks is 6, and the cascade of 'pro' reaches 6", ["p1", "p2"]),
    ("a cap above the chain", _ladder_document(cap=7), None, ["p1", "p2"]),
    ("a cap that is no number", _ladder_document(cap=True), "max_fallbacks is True", ["p1", "p2"]),
    ("a router this rendering does not serve", _ladder_document(aliases=("Auto-Pro", "Auto-Flash")),
     "falls back on 'flash-lite', which is no router this rendering serves", ["p1", "p2"]),
    ("a cascade that names itself", _ladder_document(pro=("p1", "Auto-Pro")), "falls back on 'pro', which is itself", ["p1"]),
    ("a router named twice", _ladder_document(pro=("p1", "Auto-Flash", "Auto-Flash")), "names 'flash' 2 times", ["p1"]),
    ("a loop", _ladder_document(lite=("l1", "Auto-Pro")), "lead back to it", ["p1", "p2"]),
]


# (what it is, the entries, how many notices, a fragment the first must carry -- None when there is none)
LITELLM_KIND_NOTICE_CASES = [
    ("two free callable entries of a kind with no router and no reason",
     [_kind_entry("a", "ocr"), _kind_entry("b", "ocr")], 1, "the kind 'ocr' has 2 free, callable entries"),
    ("one entry of a kind with no router is not enough", [_kind_entry("a", "ocr")], 0, None),
    ("a kind that has a router", [_kind_entry("a", "rerank"), _kind_entry("b", "rerank")], 0, None),
    ("embeddings, which have a reason", [_kind_entry("a", "embedding"), _kind_entry("b", "embedding")], 0, None),
    ("a kind the table gives a reason for", [_kind_entry("a", "moderation"), _kind_entry("b", "moderation")], 0, None),
    ("text entries", [_kind_entry("a", None), _kind_entry("b", "chat")], 0, None),
    ("two entries of a provider with no free tier",
     [_kind_entry("a", "ocr", "os.environ/MISTRAL_API_KEY"), _kind_entry("b", "ocr", "os.environ/MISTRAL_API_KEY")],
     0, None),
    ("one free entry and one of a provider with no free tier",
     [_kind_entry("a", "ocr"), _kind_entry("b", "ocr", "os.environ/MISTRAL_API_KEY")], 0, None),
    ("two entries of a kind LiteLLM cannot call for their provider",
     [_kind_entry("a", "rerank", model="openrouter/m"), _kind_entry("b", "rerank", model="openrouter/n")], 0, None),
    ("two entries on a keyless gateway", [_kind_entry("a", "video_generation", "no-key-needed"),
                                          _kind_entry("b", "video_generation", "no-key-needed")], 1,
     "the kind 'video_generation'"),
]


LITELLM_PUBLIC_NAME_CASES = [
    ("every router under its public name", _named_document(
        cascades=tuple(LITELLM_ROUTER_PUBLIC_NAMES.values()), aliases=tuple(LITELLM_ROUTER_PUBLIC_NAMES.values())),
     None, (["m"], list(LITELLM_ROUTER_PUBLIC_NAMES), list(LITELLM_ROUTER_PUBLIC_NAMES))),
    ("a name that is no router's is left alone", _named_document(cascades=("m",), aliases=()), None,
     (["m"], ["m"], [])),
    ("a cascade under the short id", _named_document(cascades=("pro",)), "a cascade is keyed on 'pro', a name no router goes by",
     (["m"], ["pro"], ["pro"])),
    ("an alias under the short id", _named_document(aliases=("code-agent",)),
     "an alias is named 'code-agent', a name no router goes by", (["m"], ["pro"], ["code-agent"])),
    ("the alias that stood beside a router", _named_document(aliases=("Auto-Pro", "auto-pro")),
     "an alias is named 'auto-pro', a name no router goes by", (["m"], ["pro"], ["pro", "auto-pro"])),
    ("the alias that stood beside the speech router", _named_document(cascades=("Auto-TTS", "auto-tts")),
     "a cascade is keyed on 'auto-tts', a name no router goes by", (["m"], ["tts", "auto-tts"], ["pro"])),
    ("the bare alias", _named_document(aliases=("auto",)), "an alias is named 'auto', a name no router goes by",
     (["m"], ["pro"], ["auto"])),
    ("the name the agents' router went by before it was renamed", _named_document(cascades=("Auto-Claude-Code",)),
     "a cascade is keyed on 'Auto-Claude-Code', a name no router goes by", (["m"], ["Auto-Claude-Code"], ["pro"])),
    ("the short id it went by", _named_document(aliases=("claude-code",)),
     "an alias is named 'claude-code', a name no router goes by", (["m"], ["pro"], ["claude-code"])),
    ("an entry named as a retired name", _named_document(entries=("m", "flash")),
     "the model_list has an entry named 'flash', a name no router goes by", (["m", "flash"], ["pro"], ["pro"])),
    ("an entry named as a router's public name is read as the router", _named_document(entries=("m", "Auto-Pro")), None,
     (["m", "pro"], ["pro"], ["pro"])),
]


def check_litellm_key_environment(document, state, failures):
    """The container of the gateway receives every provider key under the name LiteLLM looks it up by, the
    one the routing configuration reads it as. "check_litellm_config" holds the configuration to
    LITELLM_PROVIDERS and nothing holds the compose file to it, so a key handed over under another name
    ("NVIDIA_API_KEY" for the "NVIDIA_NIM_API_KEY" LiteLLM's NVIDIA provider reads) would leave every other
    rule green and the provider with no key at all."""
    environment = mapping(mapping(mapping(document, "services"), "litellm"), "environment")
    for provider, variable in LITELLM_PROVIDERS.items():
        if variable not in environment:
            failures.append(
                f"[{state}] the litellm container does not receive {variable}, the name its {provider} entries "
                "read the key under: the provider would have no key"
            )


_ROUTER_SETTINGS = {"timeout": 120, "stream_timeout": 90}


def egress_relay_configuration_cases():
    """(name, the configuration, the router's settings, where refusals go, node, expected substring or None).

    Built from the template rendered with the defaults, on demand: "generate_catalog.py" imports this module's
    tables, and has no reason to render anything."""
    defaults = load_defaults([])
    plain = render_egress_relay(defaults)
    failover = render_egress_relay({**defaults, **SECONDARY_EGRESS})
    single = render_egress_relay({**defaults, "Artificial_Intelligence_secondary_egresses":
                                  SECONDARY_EGRESS["Artificial_Intelligence_secondary_egresses"][:1]})
    single_targets = {source: hops[:1] for source, hops in SECONDARY_EGRESS_TARGETS.items()}
    node = render_egress_relay({**defaults, **SECONDARY_EGRESS_NODE})

    def without(pattern, replacement="", text=None, count=1):
        """The configuration with the text matching `pattern` replaced; it must change something."""
        text = failover if text is None else text
        changed = re.sub(pattern, replacement, text, count=count)
        assert changed != text, f"the relay's configuration has nothing matching {pattern!r}"
        return changed

    targets = SECONDARY_EGRESS_TARGETS
    return [
        ("the relay as the template writes it, no secondary egress", plain, _ROUTER_SETTINGS, None, False, None),
        ("the relay as the template writes it, two secondary egresses", failover, _ROUTER_SETTINGS, targets, False, None),
        ("the relay as the template writes it, one secondary egress", single, _ROUTER_SETTINGS, single_targets, False,
         None),
        ("the relay as the template writes it, on a node", node, _ROUTER_SETTINGS, None, True, None),
        ("no configuration at all", "", _ROUTER_SETTINGS, None, False, "has no location '/ovhcloud/v1/'"),
        ("the header no longer dropped", without(r"proxy_set_header Authorization \"\";", text=plain),
         _ROUTER_SETTINGS, None, False, "does not set 'proxy_set_header Authorization"),
        ("the header set to a token", without(r"proxy_set_header Authorization \"\";",
                                              'proxy_set_header Authorization "Bearer x";', text=plain),
         _ROUTER_SETTINGS, None, False, "does not set 'proxy_set_header Authorization"),
        ("the header dropped in a comment alone",
         without(r"proxy_set_header Authorization \"\";", '# proxy_set_header Authorization "";', text=plain),
         _ROUTER_SETTINGS, None, False, "does not set 'proxy_set_header Authorization"),
        ("Kilo's location gone", without(r"location /kilo/api/v1/ \{[^}]*\}", text=plain),
         _ROUTER_SETTINGS, None, False, "has no location '/kilo/api/v1/'"),
        ("OmniRoute's location gone", without(r"location /omniroute/v1/ \{[^}]*\}", text=plain),
         _ROUTER_SETTINGS, None, False, "has no location '/omniroute/v1/'"),
        ("the full relay read as a node's", plain, _ROUTER_SETTINGS, None, True,
         "has a location '/omniroute/v1/' on a secondary egress node"),
        ("the certificate no longer verified", without(r"proxy_ssl_verify on;", "proxy_ssl_verify off;"),
         _ROUTER_SETTINGS, targets, False, "does not set 'proxy_ssl_verify on;'"),
        ("no verification depth, nginx's default of 1", without(r"proxy_ssl_verify_depth \d+;"),
         _ROUTER_SETTINGS, targets, False, "sets no proxy_ssl_verify_depth"),
        ("a verification depth of one intermediate", without(r"proxy_ssl_verify_depth \d+;", "proxy_ssl_verify_depth 1;"),
         _ROUTER_SETTINGS, targets, False, "sets proxy_ssl_verify_depth 1"),
        ("the verification depth in a comment alone",
         without(r"proxy_ssl_verify_depth \d+;", "# proxy_ssl_verify_depth 3;"),
         _ROUTER_SETTINGS, targets, False, "sets no proxy_ssl_verify_depth"),
        ("a verification depth of exactly the chain's two intermediates",
         without(r"proxy_ssl_verify_depth \d+;", "proxy_ssl_verify_depth 2;"), _ROUTER_SETTINGS, targets, False, None),
        ("no resolver", without(r"resolver [^;]*;"), _ROUTER_SETTINGS, targets, False, "names no resolver"),
        ("an upstream written out", without(r"proxy_pass https://oai\.endpoints\.kepler\.ai\.cloud\.ovh\.net\$source_uri;",
                                            "proxy_pass https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/;"),
         _ROUTER_SETTINGS, targets, False, "carries no variable"),
        ("another port", without(r"listen 8080;", "listen 9090;"), _ROUTER_SETTINGS, targets, False, "listens on [9090]"),
        ("no port at all", without(r"listen 8080;"), _ROUTER_SETTINGS, targets, False, "listens on no port"),
        ("a read timeout shorter than the router's",
         without(r"proxy_read_timeout 300s;", "proxy_read_timeout 60s;"), _ROUTER_SETTINGS, targets, False,
         "give up on a slow model before the router does"),
        ("a read timeout in minutes, as long as the router's",
         without(r"proxy_read_timeout 300s;", "proxy_read_timeout 2m;"), _ROUTER_SETTINGS, targets, False, None),
        ("no read timeout", without(r"proxy_read_timeout 300s;"), _ROUTER_SETTINGS, targets, False,
         "sets no proxy_read_timeout"),
        ("a router that waits longer than the relay",
         failover, {"timeout": 600, "stream_timeout": 90}, targets, False, "give up on a slow model before the router does"),
        ("a router that states no timeout", failover, {}, targets, False, None),
        # The failover itself.
        ("secondary egresses with bodies passed on as they arrive",
         without(r"proxy_request_buffering on;", "proxy_request_buffering off;"), _ROUTER_SETTINGS, targets, False,
         "does not set 'proxy_request_buffering on;'"),
        ("a source whose refusals are passed back",
         without(r"error_page 429 = @kilo_egress;"), _ROUTER_SETTINGS, targets, False,
         "does not send a 429 of Kilo from '/kilo/api/v1/' to @kilo_egress"),
        ("a source whose answers are not intercepted",
         without(r"(location /omniroute/v1/ \{[^}]*?)proxy_intercept_errors on;", r"\1"), _ROUTER_SETTINGS, targets,
         False, "does not send a 429 of OmniRoute"),
        ("a refusal sent to a location that does not exist",
         without(r"error_page 429 = @kilo_egress;", "error_page 429 = @kilo_egress_1;"), _ROUTER_SETTINGS, targets,
         False, "does not send a 429 of Kilo from '/kilo/api/v1/' to @kilo_egress"),
        ("the egress location missing",
         without(r"location @ovhcloud_egress \{[^}]*\}"), _ROUTER_SETTINGS, targets, False,
         "has no location '@ovhcloud_egress'"),
        ("the egress location intercepting its answer",
         without(r"(location @kilo_egress \{[^}]*?)\n  \}", r"\1\n    proxy_intercept_errors on;\n"
                 r"    error_page 429 = @kilo_egress;\n  }"), _ROUTER_SETTINGS, targets, False,
         "intercepts an answer in '@kilo_egress'"),
        ("a refusal of Kilo sent to the nodes' OmniRoutes",
         without(r"(location @kilo_egress \{\s*proxy_pass )http://egress_relays\$request_uri",
                 r"\1http://egress_omniroutes$request_uri"), _ROUTER_SETTINGS, targets, False,
         "passes a request Kilo refused for quota to"),
        ("a refusal sent to the nodes' relays without its prefix",
         without(r"(location @ovhcloud_egress \{\s*proxy_pass [^;]*)\$request_uri", r"\1$source_uri"),
         _ROUTER_SETTINGS, targets, False, "passes a request OVHcloud refused for quota to"),
        ("a refusal for quota not sent on to the next secondary egress",
         without(r"(location @kilo_egress \{[^}]*proxy_next_upstream error timeout) http_429", r"\1"), _ROUTER_SETTINGS,
         targets, False, "does not try the next secondary egress of Kilo on http_429"),
        ("a POST never sent to a second secondary egress",
         without(r"(location @ovhcloud_egress \{[^}]*http_429) non_idempotent", r"\1"), _ROUTER_SETTINGS, targets,
         False, "does not try the next secondary egress of OVHcloud on non_idempotent"),
        ("an unreachable secondary egress that stops the attempts",
         without(r"(location @kilo_egress \{[^}]*proxy_next_upstream) error timeout", r"\1 timeout"), _ROUTER_SETTINGS,
         targets, False, "does not try the next secondary egress of Kilo on error"),
        ("a 502 of OmniRoute sent on from the source alone",
         without(r" http_502 non_idempotent", " non_idempotent"), _ROUTER_SETTINGS, targets, False,
         "does not try the next secondary egress of OmniRoute on http_502"),
        ("no further attempt within the group",
         without(r"(location @omniroute_egress \{[^}]*)proxy_next_upstream_tries 0;", r"\1proxy_next_upstream_tries 1;"),
         _ROUTER_SETTINGS, targets, False, "sets proxy_next_upstream_tries 1 in '@omniroute_egress'"),
        ("no limit on the attempts set at all",
         without(r"(location @omniroute_egress \{[^}]*)proxy_next_upstream_tries 0;", r"\1"), _ROUTER_SETTINGS, targets,
         False, "sets no single proxy_next_upstream_tries in '@omniroute_egress'"),
        ("as many attempts as secondary egresses",
         without(r"(location @omniroute_egress \{[^}]*)proxy_next_upstream_tries 0;", r"\1proxy_next_upstream_tries 2;"),
         _ROUTER_SETTINGS, targets, False, None),
        ("the group of the relays missing", without(r"upstream egress_relays \{[^}]*\}"), _ROUTER_SETTINGS, targets,
         False, "has no upstream 'egress_relays'"),
        ("a secondary egress missing from a group",
         without(r"\n  server secondary-egress-2:20128 [^;]*;"), _ROUTER_SETTINGS, targets, False,
         "lists ['secondary-egress-1:30128'] in the upstream 'egress_omniroutes'"),
        ("a secondary egress called on another port than its default",
         without(r"secondary-egress-2:20128", "secondary-egress-2:30128"), _ROUTER_SETTINGS, targets, False,
         "in the upstream 'egress_omniroutes', expected"),
        ("a relay's port given to OmniRoute",
         without(r"secondary-egress-1:30128", "secondary-egress-1:18080"), _ROUTER_SETTINGS, targets, False,
         "in the upstream 'egress_omniroutes', expected"),
        ("the secondary egresses in the wrong order",
         without(r"server secondary-egress-1:18080 (.*?)\n  server secondary-egress-2:8080 ",
                 r"server secondary-egress-2:8080 \1\n  server secondary-egress-1:18080 "),
         _ROUTER_SETTINGS, targets, False, "in the upstream 'egress_relays', expected"),
        ("a secondary egress marked down after a refusal",
         without(r"(server secondary-egress-2:8080) max_fails=0", r"\1"), _ROUTER_SETTINGS, targets, False,
         "lets nginx mark secondary-egress-2:8080 of the upstream 'egress_relays' down"),
        ("a secondary egress resolved once, at start",
         without(r"(server secondary-egress-1:30128 max_fails=0) resolve", r"\1"), _ROUTER_SETTINGS, targets, False,
         "resolves secondary-egress-1:30128 of the upstream 'egress_omniroutes' once"),
        ("a group with no zone",
         without(r"zone egress_relays [^;]*;"), _ROUTER_SETTINGS, targets, False,
         "gives the upstream 'egress_relays' no zone"),
        ("the header kept on the attempts through the secondary egresses",
         without(r"(location @ovhcloud_egress \{[^}]*?)proxy_set_header Authorization \"\";", r"\1"),
         _ROUTER_SETTINGS, targets, False, "does not set 'proxy_set_header Authorization"),
        ("one secondary egress read as two", single, _ROUTER_SETTINGS, targets, False,
         "lists ['secondary-egress-1:18080'] in the upstream 'egress_relays'"),
        ("the configuration without a secondary egress, read as one with two", plain, _ROUTER_SETTINGS, targets, False,
         "does not set 'proxy_request_buffering on;'"),
        ("the configuration with two secondary egresses, read as one without any", failover, _ROUTER_SETTINGS, None, False,
         "reads request bodies whole with no secondary egress"),
        ("a node that fails over", without(r"location / \{", "location /x/ { proxy_intercept_errors on; error_page 429 = @x; }\n  location / {",
                                           text=node),
         _ROUTER_SETTINGS, None, True, "intercepts an answer with no secondary egress"),
    ]


_RELAY_SERVICE = {
    "image": "nginx/nginx-unprivileged", "read_only": True,
    "healthcheck": {"test": ["CMD", "curl", "-fsS", "-o", "/dev/null", f"http://127.0.0.1:{EGRESS_RELAY_PORT}/healthz"]},
    "networks": ["internal"],
}


def _relay_document(**overrides):
    block = dict(_RELAY_SERVICE)
    for key, value in overrides.items():
        if value is _ABSENT:
            block.pop(key, None)
        else:
            block[key] = value
    return {"services": {EGRESS_RELAY_SERVICE: block}}


# (name, the compose document, the port published on a node or None, expected substring or None)
EGRESS_RELAY_SERVICE_CASES = [
    ("the relay as the template writes it", _relay_document(), None, None),
    ("no relay", {"services": {}}, None, "has no service 'egress_relay'"),
    ("a published port", _relay_document(ports=["8080:8080"]), None, "publishes a port"),
    ("the relay of a node, published", _relay_document(ports=["18080:8080"]), 18080, None),
    ("the relay of a node, not published", _relay_document(), 18080, "expected only '18080:8080'"),
    ("the relay of a node, on another port", _relay_document(ports=["8080:8080"]), 18080, "expected only '18080:8080'"),
    ("another network as well", _relay_document(networks=["internal", "DMZ"]), None, "expected the internal network alone"),
    ("another network instead", _relay_document(networks=["DMZ"]), None, "expected the internal network alone"),
    ("no network", _relay_document(networks=_ABSENT), None, "expected the internal network alone"),
    ("reverse-proxy labels", _relay_document(labels=["traefik.enable=true"]), None, "carries labels"),
    ("a writable root filesystem", _relay_document(read_only=_ABSENT), None, "does not set read_only: true"),
    ("a healthcheck that reaches a source",
     _relay_document(healthcheck={"test": ["CMD", "curl", "-fsS", "https://oai.example.test/v1/models"]}), None,
     "not a request to its own /healthz"),
    ("no healthcheck", _relay_document(healthcheck=_ABSENT), None, "not a request to its own /healthz"),
]

_NODE_SERVICES = {"omniroute": {"ports": ["30128:20128"]}, EGRESS_RELAY_SERVICE: {"ports": ["18080:8080"]}}
# (name, the compose document, expected substring or None)
# Swarm refuses a network, service, config or secret whose name, the stack's prefix included, runs past this.
SWARM_NAME_LIMIT = 63
CONFIG_CHECKSUM_SUFFIX = re.compile(r"-[0-9a-f]{8}$")


def check_swarm_name_lengths(document, state, stack_name, failures):
    """Refuse a rendered object whose Swarm name would run past SWARM_NAME_LIMIT.

    "docker stack deploy" names each object "<stack>_<key>" unless it carries a "name:" of its own, and
    swarmkit refuses the whole stack on the first name over the limit, after the run has got that far. A
    config's key gains a dash and eight hex digits once its checksum is given, which most rendered states
    leave out, so a key without them is measured as if it had them. Volumes are the engine's, not Swarm's,
    and are not measured.
    """
    for kind in ("services", "networks", "configs", "secrets"):
        for key, value in mapping(document, kind).items():
            value = value if isinstance(value, dict) else {}
            name = value.get("name") if isinstance(value.get("name"), str) else f"{stack_name}_{key}"
            length = len(name)
            if kind == "configs" and not CONFIG_CHECKSUM_SUFFIX.search(name):
                length += 9
            if length > SWARM_NAME_LIMIT:
                failures.append(
                    f"[{state}] {kind[:-1]} {key!r} is named {name!r} under the stack {stack_name!r}, "
                    f"{length} characters with its checksum where one applies: Swarm refuses more than "
                    f"{SWARM_NAME_LIMIT}, so shorten the key")


SWARM_NAME_LENGTH_CASES = [
    ("a network name within the limit", {"networks": {"internal": {}}}, "stack", None),
    ("a network name over the limit", {"networks": {"n" * 60: {}}}, "stack", "Swarm refuses more than 63"),
    ("a config measured with its checksum", {"configs": {"c" * 52: {}}}, "stack", "Swarm refuses more than 63"),
    ("a config already carrying its checksum", {"configs": {"c" * 44 + "-0123abcd": {}}}, "stack", None),
    ("a name of its own is measured as given", {"networks": {"n": {"name": "x" * 64}}}, "stack",
     "Swarm refuses more than 63"),
]


SECONDARY_EGRESS_NODE_CASES = [
    ("a node as the template writes it", {"services": _NODE_SERVICES}, None),
    ("a node that renders the gateway too", {"services": {**_NODE_SERVICES, "litellm": {}}}, "expected only"),
    ("a node without OmniRoute", {"services": {EGRESS_RELAY_SERVICE: {}}}, "expected only"),
    ("a node whose OmniRoute is on its default port",
     {"services": {**_NODE_SERVICES, "omniroute": {"ports": ["20128:20128"]}}}, "expected only '30128:20128'"),
]

_LITELLM_ENVIRONMENT = {variable: "key" for variable in LITELLM_PROVIDERS.values()}
# (name, the compose document, expected substring or None)
LITELLM_KEY_ENVIRONMENT_CASES = [
    ("every provider key handed over under its LiteLLM name",
     {"services": {"litellm": service(environment=_LITELLM_ENVIRONMENT)}}, None),
    ("the NVIDIA key handed over under the provider's name instead of LiteLLM's",
     {"services": {"litellm": service(environment={
         **{k: v for k, v in _LITELLM_ENVIRONMENT.items() if k != "NVIDIA_NIM_API_KEY"}, "NVIDIA_API_KEY": "key"})}},
     "does not receive NVIDIA_NIM_API_KEY"),
    ("a key not handed over at all",
     {"services": {"litellm": service(environment={
         k: v for k, v in _LITELLM_ENVIRONMENT.items() if k != "GROQ_API_KEY"})}},
     "does not receive GROQ_API_KEY"),
    ("the gateway not rendered", {"services": {}}, "does not receive GEMINI_API_KEY"),
]


DUPLICATE_KEY_CASES = [
    ("a row of LITELLM_WINDOW_UNPUBLISHED written twice",
     'LITELLM_WINDOW_UNPUBLISHED = {\n    "a": "x",\n    "b": "y",\n    "a": "z",\n}\n', "writes 'a' twice"),
    ("a declaration of LITELLM_CALLED_BY_NAME written twice",
     'LITELLM_CALLED_BY_NAME = {\n    "a": "x",\n    "a": "y",\n}\n', "writes 'a' twice"),
    ("the same key in two different tables",
     'LITELLM_CALLED_BY_NAME = {\n    "a": "x",\n}\nLITELLM_WINDOW_UNPUBLISHED = {\n    "a": "y",\n}\n', None),
    ("a duplicate in a table that is none of the two", 'OTHER = {\n    "a": 1,\n    "a": 2,\n}\n', None),
]

ORPHAN_ROW_CASES = [
    ("a window row of an entry the renderings have", {"a"}, {}, {"a": "x"}, None),
    ("a window row of an entry no rendering has", {"a"}, {}, {"a": "x", "gone": "y"}, "LITELLM_WINDOW_UNPUBLISHED declares 'gone'"),
    ("a declaration of an entry no rendering has", {"a"}, {"gone": "y"}, {}, "LITELLM_CALLED_BY_NAME declares 'gone'"),
]


def selftest():
    """Confront the checks with cases whose verdict is known, and report every disagreement."""
    problems = []

    for name, text, expected, values in DEFAULTS_CASES:
        failures = []
        try:
            resolved = load_defaults(failures, text)
        except Exception as error:  # noqa: BLE001 - a traceback is precisely what this replaced
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))
        for key, value in (values or {}).items():
            if resolved.get(key) != value:
                problems.append(f"{name!r}: {key} resolved to {resolved.get(key)!r}, expected {value!r}")

    for name, text, overrides, expected, values in DEFAULTS_OVERRIDE_CASES:
        failures = []
        try:
            resolved = load_defaults(failures, text, overrides)
        except Exception as error:  # noqa: BLE001 - a traceback is precisely what this replaced
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))
        for key, value in (values or {}).items():
            if resolved.get(key) != value:
                problems.append(f"{name!r}: {key} resolved to {resolved.get(key)!r}, expected {value!r}")

    for name, named, declared, windows, expected in ORPHAN_ROW_CASES:
        problems.extend(_verdict(name, orphan_table_rows(named, declared, windows), expected))

    for name, source, expected in DUPLICATE_KEY_CASES:
        problems.extend(_verdict(name, duplicate_table_keys(source), expected))

    for name, source, providers, expected in LITELLM_VARIABLE_CASES:
        found = litellm_unsupplied_variables(source, providers)
        if found != expected:
            problems.append(f"{name!r}: found {found!r}, expected {expected!r}")

    for name, source, providers, covered, expected in LITELLM_KEY_SET_CASES:
        try:
            sets, strength = litellm_key_sets(source, providers)
        except KeySetRefusal as refusal:
            if expected is None or expected not in str(refusal) or "KEY_SET_STRENGTH_LIMIT" not in str(refusal):
                problems.append(f"{name!r}: refused unexpectedly or for the wrong reason: {refusal}")
            continue
        seen = {tuple(provider in given for provider in covered) for given in sets}
        if expected is not None:
            problems.append(f"{name!r}: accepted, expected a refusal mentioning {expected!r}")
        elif len(seen) != 2 ** len(covered):
            problems.append(f"{name!r}: {len(seen)} of the {2 ** len(covered)} cases of {covered} are rendered")
        elif not covered and sets != [frozenset()]:
            problems.append(f"{name!r}: rendered for {sets!r}, expected once with no key")
        elif covered and not all(sets):
            problems.append(f"{name!r}: the empty set is one of the sets")

    for name, entry, expected in LITELLM_EFFORT_CASES:
        failures = []
        check_litellm_reasoning_efforts([entry], "selftest", failures)
        problems.extend(_verdict(name, failures, expected))

    for name, document, keys, expected in LITELLM_CONFIG_CASES:
        failures = []
        try:
            check_litellm_config(_with_private_twins(_with_served_image_router(document, name), name), frozenset(keys), failures)
        except Exception as error:  # noqa: BLE001 - a crash IS the finding here
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, entries, count, fragment in LITELLM_KIND_NOTICE_CASES:
        notices = litellm_kind_notices(entries, without_router={**LITELLM_KINDS_WITHOUT_ROUTER})
        if len(notices) != count or (fragment and fragment not in notices[0]):
            problems.append(f"{name!r}: {len(notices)} notice(s), expected {count}"
                            + (f" the first carrying {fragment!r}" if fragment else "") + f" -- {notices}")
    if set(LITELLM_KINDS_WITHOUT_ROUTER) & {mode for _, mode in LITELLM_MEDIA_ROUTERS.values()}:
        problems.append("LITELLM_KINDS_WITHOUT_ROUTER lists a kind that has a router")

    for name, document, written, expected in LITELLM_HEADS_CASES:
        failures = []
        check_litellm_heads(document, written, "selftest", failures)
        problems.extend(_verdict(name, failures, expected))

    for name, table, expected in LITELLM_DATA_TABLE_CASES:
        failures = []
        check_litellm_data_group_table(table, failures)
        problems.extend(_verdict(name, failures, expected))

    for name, document, expected, names in LITELLM_PUBLIC_NAME_CASES:
        failures = []
        logical = litellm_logical_document(document, "selftest", failures)
        problems.extend(_verdict(name, failures, expected))
        found = ([entry["model_name"] for entry in logical["model_list"]],
                 [key for item in logical["router_settings"]["fallbacks"] for key in item],
                 list(logical["router_settings"]["model_group_alias"]))
        if found != names:
            problems.append(f"{name!r}: the translation leaves {found!r}, expected {names!r}")

    for name, document, expected, members in LITELLM_REFERENCE_CASES:
        failures = []
        logical = litellm_logical_document(document, "selftest", failures)
        check_litellm_references(logical["router_settings"], "selftest", failures)
        problems.extend(_verdict(name, failures, expected))
        kept = next(item["pro"] for item in logical["router_settings"]["fallbacks"] if "pro" in item)
        if kept != members:
            problems.append(f"{name!r}: the cascade of 'pro' keeps {kept!r}, expected {members!r}")

    for name, document, keys, expected in LITELLM_CREDENTIAL_CASES:
        failures = []
        litellm_resolved_document(document, "selftest", frozenset(keys), failures)
        problems.extend(_verdict(name, failures, expected))

    for name, document, switch, expected in LITELLM_LOGIN_SWITCH_CASES:
        failures = []
        check_litellm_login_switch(document, switch, failures)
        problems.extend(_verdict(name, failures, expected))

    relay_configuration_cases = egress_relay_configuration_cases()
    for name, text, settings, secondary, node, expected in relay_configuration_cases:
        failures = []
        check_egress_relay_configuration(text, settings, failures, None, secondary, node)
        problems.extend(_verdict(name, failures, expected))

    for name, document, published, expected in EGRESS_RELAY_SERVICE_CASES:
        failures = []
        check_egress_relay_service(document, "selftest", "internal", failures, published)
        problems.extend(_verdict(name, failures, expected))

    for name, document, stack_name, expected in SWARM_NAME_LENGTH_CASES:
        failures = []
        check_swarm_name_lengths(document, "selftest", stack_name, failures)
        problems.extend(_verdict(name, failures, expected))

    for name, document, expected in SECONDARY_EGRESS_NODE_CASES:
        failures = []
        check_secondary_egress_node(document, "selftest", 18080, 30128, failures)
        problems.extend(_verdict(name, failures, expected))

    for name, document, expected in LITELLM_KEY_ENVIRONMENT_CASES:
        failures = []
        check_litellm_key_environment(document, "selftest", failures)
        problems.extend(_verdict(name, failures, expected))

    for name, document, expected in CONVENTION_CASES:
        failures = []
        try:
            check_conventions(document, "selftest", failures)
        except Exception as error:  # noqa: BLE001 - a crash IS the finding here
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, documents, expected in NO_HEALTHCHECK_TABLE_CASES:
        failures = []
        check_no_healthcheck_table(documents, failures)
        problems.extend(_verdict(name, failures, expected))

    # The inverted mode, for a caller who set every "*_memory_limit" to a size.
    for name, document, expected in LIMITS_SET_CASES:
        failures = []
        try:
            check_conventions(document, "selftest", failures, limits_set=True)
        except Exception as error:  # noqa: BLE001 - a crash IS the finding here
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, off, on, expected in CONFIG_CHECKSUM_CASES:
        failures = []
        try:
            check_mounted_configs(off, on, failures)
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, off, on, expected in STATE_CASES:
        failures = []
        try:
            check_states(off, on, failures)
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, off, on, expected in CLIENTS_NETWORK_CASES:
        failures = []
        try:
            check_clients_network(off, on, failures)
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, named, host, disabled, expected in AGENT_WORKSPACE_CASES:
        failures = []
        try:
            check_agent_workspace(named, host, disabled, _AGENT_VOLUMES, _AGENT_PATH, failures)
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, document, left_elsewhere, expected in DOLLAR_CASES:
        failures = []
        try:
            check_dollars(document, "selftest", failures, left_elsewhere)
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, without, with_token, expected in AGENT_TOKEN_CASES:
        failures = []
        try:
            check_agent_token(without, with_token, _AGENT_TOKEN, failures)
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, defaults, expected in VOLUME_NAME_DEFAULT_CASES:
        failures = []
        check_volume_name_defaults(defaults, failures)
        problems.extend(_verdict(name, failures, expected))

    for name, defaults, expected in AGENT_TOKEN_DEFAULT_CASES:
        failures = []
        try:
            check_agent_token_default(defaults, failures)
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, defaults, expected in AGENT_ADDITIONAL_MODELS_DEFAULT_CASES:
        failures = []
        try:
            check_agent_additional_models_default(defaults, failures)
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, defaults, expected in AGENT_AUTO_MODE_MODEL_DEFAULT_CASES:
        failures = []
        try:
            check_agent_auto_mode_model_default(defaults, failures)
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, defaults, expected in OPEN_WEBUI_GATEWAY_KEY_MODELS_DEFAULT_CASES:
        failures = []
        check_librechat_gateway_key_models_default(defaults, failures, OPEN_WEBUI_GATEWAY_KEY_MODELS_VARIABLE, images_required=False)
        problems.extend(_verdict(name, failures, expected))

    for name, document, expected in NETWORK_MEMBER_CASES:
        failures = []
        check_network_members(document, "selftest", _EXPECTED_MEMBERS, _KEPT_OFF, failures)
        problems.extend(_verdict(name, failures, expected))

    for name, document, expected in REACH_CASES:
        failures = []
        check_reaches(document, "selftest", _PAIRS, failures)
        problems.extend(_verdict(name, failures, expected))

    for name, document, expected in FEATURES_OFF_CASES:
        failures = []
        check_features_off(document, "selftest", _FEATURE_NAMES, failures)
        problems.extend(_verdict(name, failures, expected))

    for name, document, expected in POSTGRES_LABELS_CASES:
        failures = []
        check_postgres_labels(document, "selftest", "Stack", failures)
        problems.extend(_verdict(name, failures, expected))

    for name, document, expected in ONE_DATABASE_CASES:
        failures = []
        check_one_database_per_application(document, "selftest", failures)
        problems.extend(_verdict(name, failures, expected))

    for name, on, off, expected in LIBRECHAT_OFF_CASES:
        failures = []
        check_librechat_off(on, off, "selftest", _LIBRECHAT_NAMES, failures)
        problems.extend(_verdict(name, failures, expected))

    for name, off, on, expected in FOLDER_SYNC_CASES:
        failures = []
        check_folder_sync(off, on, _FOLDER_SYNC_VALUES, "15m", _FOLDER_SYNC_NETWORK, _FOLDER_SYNC_ROUTERS, failures)
        problems.extend(_verdict(name, failures, expected))

    for name, document, docling, searxng, reranker, expected in OPEN_WEBUI_ENVIRONMENT_CASES:
        failures = []
        check_open_webui_environment(document, "selftest", docling, searxng, reranker, failures)
        problems.extend(_verdict(name, failures, expected))

    for name, document, wired, expected in OPEN_WEBUI_WIRING_CASES:
        failures = []
        check_open_webui_environment(document, "selftest", True, True, wired.get("reranker", False), failures,
                                     **{kind: wired.get(kind, False) for kind in ("images", "image_edit", "transcription", "speech")})
        problems.extend(_verdict(name, failures, expected))

    for name, config, document, expected in LIBRECHAT_SPEECH_CASES:
        failures = []
        check_librechat_speech(config, document, "selftest", failures)
        problems.extend(_verdict(name, failures, expected))

    for name, defaults, expected in LIBRECHAT_VOICE_KEY_MODELS_DEFAULT_CASES:
        failures = []
        check_librechat_voice_key_models_default(defaults, failures)
        problems.extend(_verdict(name, failures, expected))

    for name, document, published, beside, expected in OPEN_WEBUI_PUBLICATION_CASES:
        failures = []
        check_open_webui_publication(document, "selftest", published, failures, beside)
        problems.extend(_verdict(name, failures, expected))

    for name, document, named, beside, expected in SEARXNG_PUBLICATION_CASES:
        failures = []
        check_searxng_publication(document, "selftest", named, beside, failures)
        problems.extend(_verdict(name, failures, expected))

    for name, expression, expected in OPEN_WEBUI_KEY_EXPRESSION_CASES:
        failures = []
        check_open_webui_key_expression(expression, failures)
        problems.extend(_verdict(name, failures, expected))

    for name, task_vars, expected in PRIVATE_KEY_REGISTRATION_CASES:
        failures = []
        check_private_key_registration(task_vars, failures)
        problems.extend(_verdict(name, failures, expected))

    for name, defaults, role_vars, expected in PRIVATE_TWIN_ROUTERS_CASES:
        failures = []
        check_private_twin_routers(defaults, role_vars, failures)
        problems.extend(_verdict(name, failures, expected))

    for name, defaults, expected in OPEN_WEBUI_MODEL_DEFAULT_CASES:
        failures = []
        if name == "the router of speech, a member in the public group":
            check_open_webui_model_defaults(defaults, _MODEL_ENTRIES, failures, {**_MODEL_CASCADES, "tts": ["s-private", "s-public"]})
        else:
            check_open_webui_model_defaults(defaults, _MODEL_ENTRIES, failures, _MODEL_CASCADES)
        problems.extend(_verdict(name, failures, expected))

    for name, defaults, expected in LIBRECHAT_GATEWAY_KEY_MODELS_DEFAULT_CASES:
        failures = []
        try:
            check_librechat_gateway_key_models_default(defaults, failures)
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, document, alias, expected in AGENT_MODEL_CASES:
        failures = []
        try:
            check_agent_models(document, "selftest", alias, failures)
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, document, value, expected in AGENT_AUTO_MODE_MODEL_CASES:
        failures = []
        try:
            check_agent_auto_mode_model(document, "selftest", value, failures)
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, document, value, expected in TOKEN_ARRIVES_CASES:
        failures = []
        try:
            check_token_arrives(document, "selftest", value, failures)
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, read, defaults, free_form, expected in DOLLAR_VARIABLE_CASES:
        try:
            derived = dollar_variables(read, defaults, free_form)
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        if derived != expected:
            problems.append(f"{name!r}: gives a '$' to {sorted(derived)}, expected {sorted(expected)}")

    for name, document, samples, left_elsewhere, expected in INTACT_CASES:
        failures = []
        try:
            check_intact(document, "selftest", failures, samples, left_elsewhere)
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    for name, line, expected in TEMPLATE_LINE_CASES:
        failures = []
        sample = dollar_sample("value")
        try:
            text = template_environment().from_string(line).render(value=sample)
            try:
                document = yaml.safe_load(text)
            except yaml.YAMLError as error:
                failures.append(f"the rendered line is not valid YAML: {error}")
            else:
                check_dollars(document, "selftest", failures, {})
                check_intact(document, "selftest", failures, {"value": sample}, {})
        except Exception as error:  # noqa: BLE001
            problems.append(f"{name!r}: raised {type(error).__name__}: {error}")
            continue
        problems.extend(_verdict(name, failures, expected))

    if problems:
        print(f"{len(problems)} selftest problem(s):\n")
        for problem in problems:
            print(f"  {problem}")
        print("\nThe check does not do what this file says it does. Fix the check, not the case.")
        return 1

    print(
        f"check_compose_template selftest: {len(DEFAULTS_CASES) + len(DEFAULTS_OVERRIDE_CASES)} defaults case(s), "
        f"{len(CONVENTION_CASES)} convention case(s), {len(LIMITS_SET_CASES)} memory-limit case(s), "
        f"{len(NO_HEALTHCHECK_TABLE_CASES)} healthcheck table case(s), "
        f"{len(STATE_CASES)} two-state case(s), {len(CLIENTS_NETWORK_CASES)} gateway clients network case(s), "
        f"{len(LITELLM_KEY_ENVIRONMENT_CASES)} LiteLLM key environment case(s), "
        f"{len(relay_configuration_cases)} relay configuration case(s), "
        f"{len(EGRESS_RELAY_SERVICE_CASES)} relay service case(s), "
        f"{len(SECONDARY_EGRESS_NODE_CASES)} secondary egress node case(s), "
        f"{len(AGENT_WORKSPACE_CASES)} agent workspace case(s), {len(DOLLAR_CASES)} '$' case(s), "
        f"{len(DOLLAR_VARIABLE_CASES)} '$' selection case(s), "
        f"{len(INTACT_CASES)} intact-value case(s), {len(TEMPLATE_LINE_CASES)} template-line case(s), "
        f"{len(AGENT_TOKEN_CASES)} agent token case(s), {len(AGENT_TOKEN_DEFAULT_CASES)} agent token default "
        f"case(s), {len(AGENT_ADDITIONAL_MODELS_DEFAULT_CASES)} agent additional models default "
        f"case(s), {len(AGENT_AUTO_MODE_MODEL_DEFAULT_CASES)} agent auto mode model default "
        f"case(s), {len(LIBRECHAT_GATEWAY_KEY_MODELS_DEFAULT_CASES)} LibreChat gateway key models default "
        f"case(s), {len(OPEN_WEBUI_GATEWAY_KEY_MODELS_DEFAULT_CASES)} Open WebUI gateway key models default "
        f"case(s), {len(NETWORK_MEMBER_CASES)} network member case(s), {len(REACH_CASES)} reachability case(s), "
        f"{len(FEATURES_OFF_CASES)} switched-off case(s), {len(POSTGRES_LABELS_CASES)} PostgreSQL label case(s), {len(ONE_DATABASE_CASES)} one database per application case(s), {len(LIBRECHAT_OFF_CASES)} LibreChat switched-off case(s), "
        f"{len(FOLDER_SYNC_CASES)} folder sync case(s), "
        f"{len(OPEN_WEBUI_ENVIRONMENT_CASES)} Open WebUI environment "
        f"case(s), {len(LIBRECHAT_SPEECH_CASES)} LibreChat speech case(s), "
        f"{len(LIBRECHAT_VOICE_KEY_MODELS_DEFAULT_CASES)} LibreChat voice key models default case(s), {len(OPEN_WEBUI_WIRING_CASES)} Open WebUI wiring case(s), {len(OPEN_WEBUI_PUBLICATION_CASES)} Open WebUI publication case(s), {len(SEARXNG_PUBLICATION_CASES)} SearXNG publication "
        f"case(s), {len(OPEN_WEBUI_MODEL_DEFAULT_CASES)} Open WebUI model default "
        f"case(s), {len(VOLUME_NAME_DEFAULT_CASES)} volume name default "
        f"case(s), {len(TOKEN_ARRIVES_CASES)} token arrival case(s), {len(AGENT_MODEL_CASES)} agent model "
        f"case(s), {len(AGENT_AUTO_MODE_MODEL_CASES)} agent auto mode model "
        f"case(s), {len(LITELLM_VARIABLE_CASES)} LiteLLM variable case(s), {len(LITELLM_KEY_SET_CASES)} LiteLLM key set "
        f"case(s), {len(LITELLM_CONFIG_CASES)} "
        f"LiteLLM routing case(s), {len(LITELLM_HEADS_CASES)} router head case(s), "
        f"{len(LITELLM_DATA_TABLE_CASES)} data group table case(s), "
        f"{len(LITELLM_EFFORT_CASES)} reasoning-effort case(s), "
        f"{len(LITELLM_CREDENTIAL_CASES)} LiteLLM credential case(s), "
        f"{len(LITELLM_PUBLIC_NAME_CASES)} LiteLLM public-name case(s), "
        f"{len(PRIVATE_KEY_REGISTRATION_CASES)} private key registration case(s), "
        f"{len(PRIVATE_TWIN_ROUTERS_CASES)} private twin routers case(s), "
        f"{len(LITELLM_REFERENCE_CASES)} router reference case(s) and "
        f"{len(LITELLM_LOGIN_SWITCH_CASES)} login switch case(s) all judged as expected."
    )
    return 0


def _verdict(name, failures, expected):
    """Compare what the check said against what the case says it should have said."""
    if expected is None:
        if failures:
            return [f"{name!r}: accepted case was refused -- {failures}"]
        return []
    if not failures:
        return [f"{name!r}: faulty case was accepted, expected a failure mentioning {expected!r}"]
    if not any(expected in failure for failure in failures):
        return [f"{name!r}: refused for the wrong reason -- expected {expected!r}, got {failures}"]
    return []


def main():
    failures = []
    defaults = load_defaults(failures)
    if failures:
        print(f"{len(failures)} problem(s) resolving the defaults of defaults/main.yml:\n")
        for failure in failures:
            print(f"  {failure}")
        print(
            "\nThe template is not rendered: a default this check cannot resolve as Ansible does would "
            "reach it as a value no deployment writes, and every finding after that would be about the "
            "wrong file."
        )
        return 1
    documents = {}

    for state, extra in (
        ("published network unset", {}),
        ("published network set", PUBLISHED_NETWORK),
        (LITELLM_CLIENTS_STATE, LITELLM_CLIENTS_NETWORK),
        (CLAUDE_CODE_STATE, CLAUDE_CODE_ENABLED),
        (
            CLAUDE_CODE_TOKEN_STATE,
            dict(CLAUDE_CODE_ENABLED, **CLAUDE_CODE_GITHUB_TOKEN),
        ),
        ("Claude Code agent with a host workspace", CLAUDE_CODE_HOST_WORKSPACE),
        ("Claude Code agent disabled", CLAUDE_CODE_DISABLED),
        (FEATURES_STATE, FEATURES_ENABLED),
        (FEATURES_HOST_PORTS_STATE, {**FEATURES_ENABLED, **HOST_PORTS_BESIDE}),
        (FEATURES_MANDATORY_STATE, FEATURES_MANDATORY),
        (FEATURES_UNWIRED_STATE, FEATURES_UNWIRED),
        (LIBRECHAT_OFF_STATE, LIBRECHAT_DISABLED),
        (FEATURES_LIBRECHAT_OFF_STATE, {**FEATURES_ENABLED, **LIBRECHAT_DISABLED}),
        # With the services that mount the two SearXNG files rendered, so that every mounted file is judged.
        ("mounted configuration checksums set", {**FEATURES_ENABLED, **MOUNTED_CONFIG_CHECKSUMS}),
        (FOLDER_SYNC_STATE, {**FEATURES_ENABLED, **FOLDER_SYNC}),
        (SECONDARY_EGRESS_STATE, SECONDARY_EGRESS),
        (SECONDARY_EGRESS_NODE_STATE, SECONDARY_EGRESS_NODE),
    ):
        # The agent is on by default and its virtual key has no default: every state is given it.
        extra = {**CLAUDE_CODE_ENABLED, **extra}
        context = dict(load_defaults(failures, overrides=extra), **extra)
        try:
            rendered = render(context)
        except Exception as error:  # noqa: BLE001 - the message is the whole point
            failures.append(f"[{state}] the template does not render: {error}")
            continue
        try:
            documents[state] = yaml.safe_load(rendered)
        except yaml.YAMLError as error:
            failures.append(f"[{state}] the rendered file is not valid YAML: {error}")
            continue
        check_conventions(documents[state], state, failures)
        check_postgres_labels(documents[state], state, context["Artificial_Intelligence_Docker_stack_name"], failures)
        check_one_database_per_application(documents[state], state, failures)
        check_swarm_name_lengths(
            documents[state], state,
            context["Artificial_Intelligence_secondary_egress_node_Docker_stack_name"]
            if context.get("Artificial_Intelligence_secondary_egress_node") is True
            else context["Artificial_Intelligence_Docker_stack_name"],
            failures)

    if FEATURES_STATE in documents and "mounted configuration checksums set" in documents:
        check_mounted_configs(documents[FEATURES_STATE], documents["mounted configuration checksums set"], failures)
    if FEATURES_STATE in documents and FOLDER_SYNC_STATE in documents:
        check_folder_sync(documents[FEATURES_STATE], documents[FOLDER_SYNC_STATE], FOLDER_SYNC,
                          defaults["Artificial_Intelligence_Open_WebUI_folder_sync_interval"],
                          defaults["Artificial_Intelligence_Open_WebUI_folder_sync_Docker_network_name"],
                          defaults["Artificial_Intelligence_Open_WebUI_private_data_routers"], failures)

    internal = defaults["Artificial_Intelligence_internal_Docker_network_name"]
    published = PUBLISHED_NETWORK["Artificial_Intelligence_published_Docker_network_name"]
    web_search = defaults["Artificial_Intelligence_web_search_Docker_network_name"]
    valkey_network = defaults["Artificial_Intelligence_SearXNG_Valkey_Docker_network_name"]
    extraction = defaults["Artificial_Intelligence_document_extraction_Docker_network_name"]
    open_webui_database = defaults["Artificial_Intelligence_Open_WebUI_PostgreSQL_Docker_network_name"]
    for state, with_options, wired, librechat, beside in (
        (FEATURES_STATE, True, True, True, False), (FEATURES_HOST_PORTS_STATE, True, True, True, True),
        (FEATURES_MANDATORY_STATE, False, True, True, False), (FEATURES_UNWIRED_STATE, False, False, True, False),
        (FEATURES_LIBRECHAT_OFF_STATE, True, True, False, False),
    ):
        if state not in documents:
            continue
        check_network_members(
            documents[state], state,
            {
                web_search: {SEARXNG_SERVICE, OPEN_WEBUI_SERVICE} | ({"librechat"} if librechat else set()),
                valkey_network: {SEARXNG_SERVICE, SEARXNG_VALKEY_SERVICE},
                extraction: {DOCLING_SERVICE, OPEN_WEBUI_SERVICE},
                open_webui_database: {OPEN_WEBUI_POSTGRES_SERVICE, OPEN_WEBUI_SERVICE},
                **({published: {OPEN_WEBUI_SERVICE, SEARXNG_SERVICE}} if with_options else {}),
            },
            {internal: {SEARXNG_SERVICE, SEARXNG_VALKEY_SERVICE, DOCLING_SERVICE, OPEN_WEBUI_POSTGRES_SERVICE}},
            failures,
        )
        check_open_webui_publication(documents[state], state, published if with_options else None, failures, beside)
        check_searxng_publication(documents[state], state, with_options, with_options and beside, failures)
        check_reaches(documents[state], state, (
            (OPEN_WEBUI_SERVICE, "litellm"), (OPEN_WEBUI_SERVICE, OPEN_WEBUI_POSTGRES_SERVICE),
            (OPEN_WEBUI_SERVICE, "qdrant"),
            (OPEN_WEBUI_SERVICE, DOCLING_SERVICE), (OPEN_WEBUI_SERVICE, SEARXNG_SERVICE),
            (SEARXNG_SERVICE, SEARXNG_VALKEY_SERVICE), *((("librechat", SEARXNG_SERVICE),) if librechat else ()),
        ), failures)
        check_open_webui_environment(
            documents[state], state, docling=True, searxng=True, reranker=wired, failures=failures,
            images=wired, image_edit=wired, transcription=wired, speech=wired)
    if FEATURES_HOST_PORTS_STATE in documents:
        origins = str(mapping(mapping(mapping(documents[FEATURES_HOST_PORTS_STATE], "services"), OPEN_WEBUI_SERVICE),
                              "environment").get("CORS_ALLOW_ORIGIN"))
        expected = ";".join(["https://" + FEATURES_ENABLED["Artificial_Intelligence_Open_WebUI_FQDN"],
                             *HOST_PORTS_BESIDE["Artificial_Intelligence_Open_WebUI_additional_origins"]])
        if origins != expected:
            failures.append(f"[{FEATURES_HOST_PORTS_STATE}] {OPEN_WEBUI_SERVICE!r} answers a browser from {origins!r}, "
                            f"expected {expected!r}: its websocket refuses a page opened on any other origin")
    feature_names = {web_search, valkey_network, extraction, open_webui_database, "SearXNG_settings", "SearXNG_limiter",
                     defaults["Artificial_Intelligence_Open_WebUI_folder_sync_Docker_network_name"],
                     defaults["Artificial_Intelligence_Open_WebUI_data_Docker_volume_name"],
                     defaults["Artificial_Intelligence_Open_WebUI_PostgreSQL_data_Docker_volume_name"],
                     defaults["Artificial_Intelligence_SearXNG_cache_Docker_volume_name"]}
    for state in ("published network unset", "published network set", CLAUDE_CODE_STATE, LIBRECHAT_OFF_STATE):
        if state in documents:
            check_features_off(documents[state], state, feature_names, failures)
    librechat_names = {"LibreChat_config", defaults["Artificial_Intelligence_LibreChat_uploads_Docker_volume_name"],
                       defaults["Artificial_Intelligence_LibreChat_images_Docker_volume_name"],
                       defaults["Artificial_Intelligence_MongoDB_LibreChat_data_Docker_volume_name"]}
    for on_state, off_state in (("published network unset", LIBRECHAT_OFF_STATE),
                                (FEATURES_STATE, FEATURES_LIBRECHAT_OFF_STATE)):
        if on_state in documents and off_state in documents:
            check_librechat_off(documents[on_state], documents[off_state], off_state, librechat_names, failures)

    check_no_healthcheck_table(list(documents.values()), failures)
    check_agent_token_default(defaults, failures)
    check_agent_additional_models_default(defaults, failures)
    check_agent_auto_mode_model_default(defaults, failures)
    check_librechat_gateway_key_models_default(defaults, failures)
    check_librechat_gateway_key_models_default(
        defaults, failures, OPEN_WEBUI_GATEWAY_KEY_MODELS_VARIABLE, images_required=False)
    check_librechat_voice_key_models_default(defaults, failures)
    check_open_webui_key_expression(open_webui_key_expression(), failures)
    check_private_key_registration(task_vars_named(OPEN_WEBUI_PRIVATE_KEY_TASK_NAME), failures)
    check_private_twin_routers(defaults, load_role_vars(), failures)
    try:
        librechat_config = yaml.safe_load(LIBRECHAT_CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        failures.append(f"{LIBRECHAT_CONFIG_FILE} cannot be read: {error}")
    else:
        for state in ("published network unset", "published network set"):
            if state in documents:
                check_librechat_speech(librechat_config, documents[state], state, failures)
    try:
        every_entry = yaml.safe_load(render_litellm_config(frozenset(LITELLM_PROVIDERS))).get("model_list") or []
    except Exception as error:  # noqa: BLE001 - the message is the whole point
        failures.append(f"[LiteLLM config, every key] does not render, so Open WebUI's models cannot be judged: {error}")
    else:
        check_open_webui_model_defaults(
            defaults, every_entry, failures, litellm_written_cascades(frozenset(LITELLM_PROVIDERS)))
    check_volume_name_defaults(defaults, failures)
    if CLAUDE_CODE_STATE in documents and CLAUDE_CODE_TOKEN_STATE in documents:
        check_agent_token(
            documents[CLAUDE_CODE_STATE],
            documents[CLAUDE_CODE_TOKEN_STATE],
            CLAUDE_CODE_GITHUB_TOKEN[CLAUDE_CODE_GITHUB_TOKEN_VARIABLE],
            failures,
        )
    elif not failures:
        # A state that failed to render has already said so above; this is the one left unsaid.
        failures.append("the Claude Code agent was not rendered in both of its token states: its token cannot be judged")

    if "published network unset" in documents and "published network set" in documents:
        check_states(documents["published network unset"], documents["published network set"], failures)
    if "published network unset" in documents and LITELLM_CLIENTS_STATE in documents:
        check_clients_network(documents["published network unset"], documents[LITELLM_CLIENTS_STATE], failures)

    limit_names = [name for name in defaults if name.endswith("_memory_limit")]
    if not limit_names:
        failures.append("defaults/main.yml declares no '*_memory_limit' variable: the limits state has nothing to set")
    limits_on = {name: MEMORY_LIMIT_SAMPLE for name in limit_names}
    limits_context = {**defaults, **CLAUDE_CODE_ENABLED, **FEATURES_ENABLED, **limits_on}
    try:
        limits_document = yaml.safe_load(render(limits_context))
    except Exception as error:  # noqa: BLE001 - the message is the whole point
        failures.append(f"[{LIMITS_SET_STATE}] the template does not render or parse: {error}")
    else:
        check_conventions(limits_document, LIMITS_SET_STATE, failures, limits_set=True)
        reference = documents.get(FEATURES_STATE)
        if reference is not None:
            if set(limits_document.get("services") or {}) != set(reference.get("services") or {}):
                failures.append(f"[{LIMITS_SET_STATE}] the services differ from the unlimited state's")
            for name, service in (limits_document.get("services") or {}).items():
                stripped = {**service, "deploy": {k: v for k, v in service["deploy"].items() if k != "resources"}}
                if (reference.get("services") or {}).get(name) != stripped:
                    failures.append(f"[{LIMITS_SET_STATE}] service {name!r} differs from the unlimited one by more than its limit")

    host_state = "Claude Code agent with a host workspace"
    for state in (CLAUDE_CODE_STATE, CLAUDE_CODE_TOKEN_STATE, host_state):
        if state in documents:
            check_agent_models(documents[state], state, defaults[CLAUDE_CODE_MODEL_VARIABLE], failures)
            check_agent_auto_mode_model(
                documents[state], state, defaults.get(CLAUDE_CODE_AUTO_MODE_MODEL_VARIABLE), failures)
    off_state = "Claude Code agent disabled"
    if {"published network unset", host_state, off_state} <= set(documents):
        check_agent_workspace(
            documents["published network unset"],
            documents[host_state],
            documents[off_state],
            (
                defaults["Artificial_Intelligence_Claude_code_workspace_Docker_volume_name"],
                defaults["Artificial_Intelligence_Claude_code_home_Docker_volume_name"],
            ),
            CLAUDE_CODE_HOST_WORKSPACE_PATH,
            failures,
        )

    # Kept apart from the loop above rather than added to it: that loop holds every state to the
    # service conventions, this one holds a single state to something else, and "check_states" reads
    # only the first two either way.
    dollar_state = "caller values carrying '$', quotes and backslashes"
    samples = dollar_samples(defaults, failures)
    labels, label_values = label_samples()
    folders, folder_values = folder_samples()
    try:
        dollar_values = {**defaults, **CLAUDE_CODE_ENABLED, **FEATURES_ENABLED, **FOLDER_SYNC_SWITCHES, **samples, **labels,
                         **folders}
        dollar_document = yaml.safe_load(render(dollar_values))
    except yaml.YAMLError as error:
        failures.append(
            f"[{dollar_state}] the rendered file is not valid YAML -- most likely a value written between "
            f"quotes rather than as {RECOMMENDED_FORM}: {error}"
        )
    except Exception as error:  # noqa: BLE001 - a value breaking the render is a finding
        failures.append(f"[{dollar_state}] the template does not render: {error}")
    else:
        check_dollars(dollar_document, dollar_state, failures, DOLLAR_LEFT_TO_OTHER_PULL_REQUESTS)
        check_intact(dollar_document, dollar_state, failures, {**samples, **label_values, **folder_values},
                     DOLLAR_LEFT_TO_OTHER_PULL_REQUESTS)
        for variable, sample in folder_values.items():
            if not any(sample.replace("$", "$$") in text for _, text in strings(dollar_document)):
                failures.append(f"[{dollar_state}] {variable} was given a '$' and the render carries none of it")
        for variable, sample in label_values.items():
            if not any(sample.replace("$", "$$") in text for _, text in strings(dollar_document)):
                failures.append(f"[{dollar_state}] {variable} was given a value and the render carries none of it")
        # The token is optional, so its two lines are the ones that vanish without a word if the
        # template stops writing them: "check_dollars" has nothing to say about a line that is not there.
        token = dollar_values.get(CLAUDE_CODE_GITHUB_TOKEN_VARIABLE)
        if isinstance(token, str):
            check_token_arrives(dollar_document, dollar_state, token.replace("$", "$$"), failures)
        else:
            failures.append(
                f"[{dollar_state}] {CLAUDE_CODE_GITHUB_TOKEN_VARIABLE} was not given a '$' value, so the "
                "agent's token lines were not judged: it must stay in FREE_FORM_WITH_A_DEFAULT"
            )
        alias = dollar_values.get(CLAUDE_CODE_MODEL_VARIABLE)
        if isinstance(alias, str):
            check_agent_models(dollar_document, dollar_state, alias.replace("$", "$$"), failures)
        else:
            failures.append(
                f"[{dollar_state}] {CLAUDE_CODE_MODEL_VARIABLE} was not given a '$' value, so the agent's "
                "model variables were not judged: it must stay in FREE_FORM_WITH_A_DEFAULT"
            )
        auto_mode = dollar_values.get(CLAUDE_CODE_AUTO_MODE_MODEL_VARIABLE)
        if isinstance(auto_mode, str):
            check_agent_auto_mode_model(dollar_document, dollar_state, auto_mode.replace("$", "$$"), failures)
        else:
            failures.append(
                f"[{dollar_state}] {CLAUDE_CODE_AUTO_MODE_MODEL_VARIABLE} was not given a '$' value, so the agent's "
                "auto mode model was not judged: it must stay in FREE_FORM_WITH_A_DEFAULT"
            )
    check_quote_exemptions(defaults, failures)
    key_sets, key_strength, kind_notices = check_litellm_configs(failures)
    for notice in kind_notices:
        print(notice)
    if "published network unset" in documents:
        check_litellm_key_environment(documents["published network unset"], "published network unset", failures)
        check_egress_relay_service(
            documents["published network unset"], "published network unset",
            defaults["Artificial_Intelligence_internal_Docker_network_name"], failures)
        if SECONDARY_EGRESS_STATE in documents:
            check_egress_relay_service(
                documents[SECONDARY_EGRESS_STATE], SECONDARY_EGRESS_STATE,
                defaults["Artificial_Intelligence_internal_Docker_network_name"], failures)
            check_secondary_egress_set(documents["published network unset"], documents[SECONDARY_EGRESS_STATE], failures)
    if SECONDARY_EGRESS_NODE_STATE in documents:
        check_egress_relay_service(
            documents[SECONDARY_EGRESS_NODE_STATE], SECONDARY_EGRESS_NODE_STATE,
            load_defaults(failures, overrides=SECONDARY_EGRESS_NODE)["Artificial_Intelligence_internal_Docker_network_name"],
            failures,
            defaults["Artificial_Intelligence_secondary_egress_relay_port"])
        check_secondary_egress_node(
            documents[SECONDARY_EGRESS_NODE_STATE], SECONDARY_EGRESS_NODE_STATE,
            defaults["Artificial_Intelligence_secondary_egress_relay_port"],
            defaults["Artificial_Intelligence_secondary_egress_OmniRoute_port"], failures)

    if failures:
        print(f"{len(failures)} problem(s) in the Artificial Intelligence compose template:\n")
        for failure in failures:
            print(f"  {failure}")
        print(
            "\nEach of these is a convention the template's own commented model documents. Read it "
            "before waiving one: they are there because the failure they prevent is silent."
        )
        return 1

    services = len(documents["published network unset"].get("services") or {})
    print(
        f"Artificial Intelligence compose template: renders and parses in both states, {services} service(s) checked "
        "against the conventions of #31."
    )
    print(
        f"LiteLLM routing configuration: renders and holds its cascade rules for each of the {key_sets} sets of "
        f"provider keys that cover every case of the keys one condition reads, at most {key_strength} (the limit is "
        f"{KEY_SET_STRENGTH_LIMIT})."
    )
    # Printed on every run, so the places still waiting on another pull request stay in view, and so
    # does how many values the render actually gave a "$" -- a number that drops is a value lost.
    owners = sorted({owner.split(",")[0] for owner in DOLLAR_LEFT_TO_OTHER_PULL_REQUESTS.values()})
    print(
        f"No '$' reaches Compose single from the {len(samples)} caller value(s) rendered with one"
        + (f", {len(DOLLAR_LEFT_TO_OTHER_PULL_REQUESTS)} place(s) left to {', '.join(owners)}." if owners else ".")
    )
    quoted = [variable for variable in samples if variable not in QUOTES_LEFT_TO_OTHER_PULL_REQUESTS]
    waiting = sorted({owner.split(",")[0] for owner in QUOTES_LEFT_TO_OTHER_PULL_REQUESTS.values()})
    print(
        f"Each of the {len(quoted)} rendered with quotes and backslashes too arrives whole"
        + (f", {len(samples) - len(quoted)} rendered without them until {', '.join(waiting)}." if waiting else ".")
    )
    return 0


if __name__ == "__main__":
    # "--selftest" checks the check; with no argument it checks the template. Deliberately not
    # argparse: one flag, and this file is read far more often than it is invoked.
    sys.exit(selftest() if "--selftest" in sys.argv[1:] else main())
