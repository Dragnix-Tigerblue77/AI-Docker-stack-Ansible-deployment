#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
# SPDX-License-Identifier: AGPL-3.0-only

"""The verification cases of "check_LiteLLM_model_drift.py": its data, its cases and the loop that
judges them, kept apart from the script so that a change to either is read without the other.

The script's "--selftest" runs this module, and it can be run directly, from anywhere:

    python3 .github/scripts/check_LiteLLM_model_drift_selftest.py

The cases run across the cores of the machine; "--workers 1" runs them in this process, which is what
to debug with. "--part 1" to "--part 4" runs one part of them, which is what each of the four jobs of the
CI does: the four parts together are every case, and each case is in one of them.

It exits 0 when every case judged as expected and 1 otherwise. The cases are Python literals rather
than fixture files, for the reason the script gives: a fixture on disk is reachable by
"ansible-lint --fix". The scripts directory is flat and not a package, so the script is imported by
its file name, which is what puts this directory on the path whichever way this module was started.
"""

import argparse
import ast
import collections
import concurrent.futures
import concurrent.futures.process
import contextlib
import difflib
import http.client
import http.server
import io
import itertools
import json
import multiprocessing
import os
import re
import runpy
import sys
import tempfile
import threading
import traceback
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import check_LiteLLM_model_drift as drift  # noqa: E402
from check_LiteLLM_model_drift import (
    ARENA_MIN_PAIRS, LMARENA_DATASET, RELINK_TOOLS, UniqueKeyLoader, apply_links, arena_estimates, arena_rating, match_arena,
    monotone_points, ranked_by_problems, read_arena, read_arena_rows, read_speech, read_speech_models, relink_plan, speech_problems,
    speech_value, router_rows, RANKING_KEY, mapping_problems, RELINK_LIMIT, SLUG_SINGLE_SOURCE, load_decisions, match_record, read_ranking_models,
    rejected, slug_level_source,
    ADDITION_ID, DEFAULT_BASES, FREE_READINGS, FREE_SUFFIX, KEYLESS_GATEWAYS, OPENAI_COMPATIBLE,
    PROVIDER_LABELS, addition_anchor, addition_entries, provider_basis, snippet, ADDITION_NAME,
    ADDITION_NAME_LIMIT, CLOUDFLARE_PER_PAGE, NAME_SUFFIXES, SAFE_MODEL_ID, BANNER_RULE, CONFIG,
    CONTRACTS, CRASH_STATUS,
    DRIFT_IGNORE_START, EPOCH_ECI_KEY, EPOCH_ECI_MEMBER, EPOCH_FILES, EPOCH_KEYS,
    EPOCH_MAX_ARCHIVE, EPOCH_URL, FREE_CATALOGUES, FREE_LISTED, FREE_READABLE, FREE_TIER_CHECKS, FetchError,
    JINJA_PLACEHOLDER, LOOKUPS, LOOKUP_LIMIT, MAX_PAGES, PRICING_PAGES, PROPOSAL_LIMIT,
    PROPOSAL_SIGNATURE, PROVIDERS, PROVIDER_KEY_VARIABLES, PROVIDER_NAMES, Path, RANKING_LISTED,
    RANKING_URL, REASON, REFUSALS, REVIEW_HEADING, SETTINGS_SECTIONS, TIMEOUT, UNCARRIED_HEADING,
    WORD, absent_names, addition_name, addition_problem, alias_drift, anchor_floor, anchor_scale,
    apply_removals, apply_to_result, ask_for, attribute, build_additions, carried_sections,
    catalogue_command, catalogue_url, changed_heads, chosen_level, code_figure, code_points,
    code_span, comment_content, confirm_absences, contract_order, contracts_problems, time_worth, shared_quota_names,
    contracts_report, contracts_section, derivation_differences, derivation_lines, describe_entry,
    eci_scale, eci_to_index, epoch_member_name, epoch_position, error_class, exit_status,
    fallback_lists, fetch_json, floor_text, given_text, guarded, index_to_position, is_bare,
    is_comment, is_complete, is_zero, jinja_balance, jinja_refusal, keyed, keyset_documents, KEY_SET_STRENGTH_LIMIT,
    KEY_SET_BASE_STRENGTH, KeySetRefusal, covering_array, covering_key_sets, key_set_plan,
    goes_with_the_entry, left_behind, left_outside_pull_requests, litellm_id, main, match_ranking, median_position, member_quality,
    offline_contract_notices, offline_contract_problems, place, plan_lines, pricing_page_problems,
    propose_additions, propose_name, proposed, ranking_families, read_catalogue, read_epoch, read_head,
    read_layout, read_ranking_models, read_template, refusal_text, render_commit_message,
    render_pr_body, render_summary, render_text, render_with_keys, rewrite_heads, router_quality,
    run_online, seconds_figure, slots_text, split_level, squash, TEMPLATE_SWITCHES, time_ties,
    undeleted_count, unreadable_providers, urllib_opener, usage_of_id, verify_removal, OMNIROUTE_BASE,
    catalog_scores, render_scores, scores_file_problems, scores_text, scores_problems, placement_problems, write_ordered,
    order_writer, CONTRACT_FALLBACKS,
)


# ------------------------------------------------------------------------------------------------
# Verification cases, built in memory
# ------------------------------------------------------------------------------------------------

SELFTEST_TEMPLATE = """\
credential_list:
  - credential_name: gemini-selftest
    credential_info: {}
    credential_values:
      api_key: "os.environ/GEMINI_API_KEY_SELFTEST"
  - credential_name: openrouter-selftest
    credential_info: {}
    credential_values:
      api_key: "os.environ/OPENROUTER_API_KEY_SELFTEST"
  - credential_name: mistral-selftest
    credential_info: {}
    credential_values:
      api_key: "os.environ/MISTRAL_API_KEY_SELFTEST"
  - credential_name: groq-selftest
    credential_info: {}
    credential_values:
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"
  - credential_name: deepseek-selftest
    credential_info: {}
    credential_values:
      api_key: "os.environ/DEEPSEEK_API_KEY_SELFTEST"
  - credential_name: aion-labs-selftest
    credential_info: {}
    credential_values:
      api_key: "os.environ/AION_LABS_API_KEY_SELFTEST"
  - credential_name: voyage-selftest
    credential_info: {}
    credential_values:
      api_key: "os.environ/VOYAGE_API_KEY_SELFTEST"
  - credential_name: axforge-selftest
    credential_info: {}
    credential_values:
      api_key: "os.environ/AXFORGE_API_KEY_SELFTEST"
  - credential_name: sambanova-selftest
    credential_info: {}
    credential_values:
      api_key: "os.environ/SAMBANOVA_API_KEY_SELFTEST"

  - credential_name: cloudflare
    credential_info: {}
    credential_values:
      api_key: "os.environ/CLOUDFLARE_API_KEY"
  - credential_name: nvidia-nim
    credential_info: {}
    credential_values:
      api_key: "os.environ/NVIDIA_NIM_API_KEY"
  - credential_name: requesty
    credential_info: {}
    credential_values:
      api_key: "os.environ/REQUESTY_API_KEY"
  - credential_name: zai
    credential_info: {}
    credential_values:
      api_key: "os.environ/ZAI_API_KEY"
  - credential_name: cent-ai
    credential_info: {}
    credential_values:
      api_key: "os.environ/CENT_AI_API_KEY"
  - credential_name: vercel-ai-gateway
    credential_info: {}
    credential_values:
      api_key: "os.environ/VERCEL_AI_GATEWAY_API_KEY"
model_list:
  - model_name: flash
    litellm_params:
      model: gemini/gemini-9-flash
      litellm_credential_name: "gemini-selftest"

  - model_name: free-one
    litellm_params:
      model: openrouter/vendor/one:free
      litellm_credential_name: "openrouter-selftest"

  - model_name: large
    litellm_params:
      model: mistral/mistral-large-latest
      litellm_credential_name: "mistral-selftest"

  - model_name: fast
    litellm_params:
      model: groq/vendor/fast
      litellm_credential_name: "groq-selftest"

  - model_name: paid-direct
    litellm_params:
      model: deepseek/deepseek-v9
      litellm_credential_name: "deepseek-selftest"

  - model_name: kilo-one
    litellm_params:
      model: openai/vendor/kilo-one:free
      api_base: "https://ai-gateway.kilo.ai/api/v1"
      api_key: "kilo-selftest-marker"
      extra_headers:
        Authorization: ""

  - model_name: aion-one
    litellm_params:
      model: openai/aion-labs/aion-one
      api_base: "https://api.aionlabs.ai/v1"
      litellm_credential_name: "aion-labs-selftest"

  - model_name: voyage-one
    model_info:
      mode: embedding
      access_groups: ["Embeddings"]
    litellm_params:
      model: voyage/voyage-one
      litellm_credential_name: "voyage-selftest"

  - model_name: rerank-one
    model_info:
      mode: rerank
      access_groups: ["Rerank"]
    litellm_params:
      model: voyage/rerank-one
      litellm_credential_name: "voyage-selftest"

  - model_name: axforge-one
    litellm_params:
      model: openai/axforge-one
      api_base: "https://api.axforge.ai/v1"
      litellm_credential_name: "axforge-selftest"

  # Served, but not routed to: paid only.
  # - model_name: paid-one
  #   litellm_params:
  #     model: openrouter/vendor/paid-one
  #     litellm_credential_name: "openrouter-selftest"
  #
  # - model_name: paid-two
  #   litellm_params:
  #     model: openrouter/vendor/paid-two
  #     litellm_credential_name: "openrouter-selftest"

  # Served at $0, but not routed to: a guardrail, not a generator.
  # - model_name: guardrail-free
  #   litellm_params:
  #     model: openrouter/vendor/guardrail:free
  #     litellm_credential_name: "openrouter-selftest"

  # ============================================================================
  # SambaNova -- not routed to: a payment method comes first.
  # ============================================================================
  # - model_name: sn-one
  #   litellm_params:
  #     model: openai/SN-One
  #     api_base: "https://api.sambanova.ai/v1"
  #     litellm_credential_name: "sambanova-selftest"

  # drift-ignore: openrouter/vendor/noise:free -- selftest: looked at and turned down
  # drift-ignore: openrouter/vendor/painter:free -- selftest: not a chat model, not routed to
  # drift-ignore: openrouter/vendor/voice-tts:free -- selftest: not a chat model, not routed to
  # drift-ignore: kilo/vendor/kilo-painter:free -- selftest: not a chat model, not routed to
  # drift-ignore: kilo/vendor/kilo-voice-tts:free -- selftest: not a chat model, not routed to
  # drift-ignore: groq/whisper-large-v9 -- selftest: not a chat model, not routed to
  # drift-ignore: groq/vendor/whisper-v9 -- selftest: not a chat model, not routed to
  # drift-ignore: gemini/text-embedding-9 -- selftest: not a chat model, not routed to
  # drift-ignore: mistral/mistral-embed -- selftest: not a chat model, not routed to
  # drift-ignore: cloudflare/@cf/vendor/embed-9 -- selftest: not a chat model, not routed to
  # drift-ignore: cloudflare/@cf/vendor/hear-9 -- selftest: not a chat model, not routed to
  # drift-ignore: cloudflare/@cf/vendor/guard-9 -- selftest: not a chat model, not routed to

  - model_name: local
    litellm_params:
      model: openai/auto/best-free
      api_base: "http://omniroute:20128/v1"
      api_key: "no-key-needed"

router_settings:
  fallbacks:
    - flash:
        - free-one
        - large
        - local
  model_group_alias:
    "auto": "flash"
    "auto-hidden": {"model": "free-one", "hidden": true}
"""

def holds(needle, problem):
    """Whether a problem satisfies one needle: it contains it, or with a leading "!" it does not."""
    return needle[1:] not in problem if needle.startswith("!") else needle in problem


# (what the case proves, the change made to SELFTEST_TEMPLATE as (old, new) or None, the text a
# problem must contain, or None when none is expected). A case that proves several things gives its
# text as a tuple, and one problem has to satisfy all of it -- what a YAML error quotes and the
# entry it names, say; a needle written with a leading "!" is text the problem must NOT contain.
OFFLINE_CASES = (
    ("the baseline passes, a run of commented-out entries sharing one reason included",
     None, None),
    ("a cascade target that is no entry at all is refused",
     ("        - local\n", "        - local\n        - gone\n"), 'names "gone"'),
    ("a cascade target that is only commented out is refused",
     ("        - local\n", "        - paid-one\n"), "only a commented-out entry"),
    ("a cascade whose own name is no entry is refused",
     ("    - flash:\n", "    - vanished:\n"), 'the cascade "vanished" itself'),
    ("a cascade keyed on an alias is accepted",
     ("    - flash:\n", "    - auto:\n"), None),
    ("an alias pointing nowhere is refused",
     ('"auto": "flash"', '"auto": "gone"'), 'the alias "auto"'),
    ("an alias written as a mapping is read too",
     ('{"model": "free-one"', '{"model": "gone"'), 'the alias "auto-hidden"'),
    ("a fallback under litellm_settings is read too",
     ('"hidden": true}\n', '"hidden": true}\nlitellm_settings:\n  default_fallbacks: ["gone"]\n'),
     '"litellm_settings.default_fallbacks"'),
    ("a model_name declared twice is refused",
     ("  - model_name: large\n", "  - model_name: flash\n"), 'model_name "flash" is declared 2'),
    ("a commented-out entry reusing an active name is refused",
     ("  # - model_name: paid-two\n", "  # - model_name: flash\n"), "(1 active, 1 commented out)"),
    ("a commented-out entry with no comment above it is refused",
     ("  # Served, but not routed to: paid only.\n", ""), 'entry "paid-one" gives no reason'),
    ("the entry after it in the same run is refused with it",
     ("  # Served, but not routed to: paid only.\n", ""), 'entry "paid-two" gives no reason'),
    ("a section banner is not a reason",
     ("SambaNova -- not routed to: a payment method comes first.", "SambaNova"),
     'entry "sn-one" gives no reason'),
    ("a blank line ends a run, and the entry after it needs its own reason",
     ("  #\n  # - model_name: paid-two", "\n  # - model_name: paid-two"),
     'entry "paid-two" gives no reason'),
    ("an entry with its own prose is judged on it, and inherits nothing",
     ("  #\n  # - model_name: paid-two",
      "  # A remark, and no reason.\n  # - model_name: paid-two"),
     'entry "paid-two" gives no reason'),
    ("a reason split over two lines still counts",
     ("# Served, but not routed to: paid only.", "# Served, but not\n  # routed to: paid only."),
     None),
    ("a commented-out entry that no longer parses is refused",
     ("  #     model: openrouter/vendor/paid-one\n", "  #     model: [unclosed\n"),
     "not valid YAML once uncommented"),
    ("a file that is no YAML once rendered is refused, quoting the line it was parsing from and "
     "the line it stopped at, and naming the entry",
     ("      model: openai/auto/best-free\n", "      model: [unclosed\n"),
     ("(from: model: [unclosed", "(at: ", '[entry "local"]')),
    ("an error in router_settings is quoted, and attributed to no entry",
     ("router_settings:\n", "router_settings: [x\n"),
     ("(from: router_settings: [x", "(at: ", "![entry ")),
    ("a file whose rendering has no model_list is refused",
     ("model_list:\n", "models:\n"), 'has no "model_list" list'),
    ("a drift-ignore without its reason is refused",
     (" -- selftest: looked at and turned down", ""), '"drift-ignore:" line must read'),
    ("a drift-ignore naming no known provider is refused",
     ("drift-ignore: openrouter/", "drift-ignore: nowhere/"), "names no provider"),
    ("an active entry of a provider no reader covers is refused, and named",
     ("  - model_name: local\n",
      "  - model_name: stray\n    litellm_params:\n      model: acme/stray-model\n"
      "      api_key: \"os.environ/ACME_API_KEY\"\n\n  - model_name: local\n"),
     ('the active entry "stray" (model: acme/stray-model) belongs to no provider whose catalogue this check reads',
      "OmniRoute's virtual routes")),
    ("an openai/ entry on a host no reader covers is refused too",
     ("  - model_name: local\n",
      "  - model_name: stray\n    litellm_params:\n      model: openai/stray-model\n"
      "      api_base: \"https://api.acme.invalid/v1\"\n      api_key: \"x\"\n\n  - model_name: local\n"),
     'the active entry "stray" (model: openai/stray-model)'),
    ("an active entry with no model at all is refused too",
     ("  - model_name: local\n", "  - model_name: stray\n\n  - model_name: local\n"),
     'the active entry "stray" (model: None)'),
    ("the Auto router's entry is not refused: it calls only other routers, which no catalogue lists",
     ("  - model_name: local\n",
      "  - model_name: Auto\n    litellm_params:\n      model: auto_router/complexity_router\n\n"
      "  - model_name: local\n"), None),
    ("a commented-out entry of a provider no reader covers is not refused: it is not routed",
     ("  # - model_name: paid-one\n  #   litellm_params:\n  #     model: openrouter/vendor/paid-one\n",
      "  # - model_name: paid-one\n  #   litellm_params:\n  #     model: acme/paid-one\n"), None),
)


# The shape of "templates/LiteLLM_config.yaml.j2" in miniature: a "set" table of heads, provider blocks under
# "if", a cascade whose members are conditional, and an alias section with a branch for a missing Gemini
# key. Rendered with every key given it is a plain configuration that passes.
SELFTEST_JINJA_TEMPLATE = """\
{% set has = {
  'Gemini': Artificial_Intelligence_LiteLLM_Gemini_API_key is string and Artificial_Intelligence_LiteLLM_Gemini_API_key | length > 0,
  'Groq': Artificial_Intelligence_LiteLLM_Groq_API_key is string and Artificial_Intelligence_LiteLLM_Groq_API_key | length > 0,
  'OpenRouter': Artificial_Intelligence_LiteLLM_OpenRouter_API_key is string and Artificial_Intelligence_LiteLLM_OpenRouter_API_key | length > 0
} %}
{% set head = {
  'flash': 'fast' if has.Groq else 'free-one' if has.OpenRouter else 'local'
} %}
{% set to = {
  'flash': 'flash' if has.Gemini else head['flash']
} %}
model_list:
{% if has.Gemini %}
  - model_name: flash
    litellm_params:
      model: gemini/gemini-9-flash
      api_key: "os.environ/GEMINI_API_KEY_SELFTEST"

{% endif %}
{% if has.Groq %}
  - model_name: fast
    litellm_params:
      model: groq/vendor/fast
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

  # Served, but not routed to: paid only.
  # - model_name: paid-fast
  #   litellm_params:
  #     model: groq/vendor/paid-fast
  #     api_key: "os.environ/GROQ_API_KEY_SELFTEST"

{% endif %}
{% if has.OpenRouter %}
  - model_name: free-one
    litellm_params:
      model: openrouter/vendor/one:free
      api_key: "os.environ/OPENROUTER_API_KEY_SELFTEST"

{% endif %}
  - model_name: local
    litellm_params:
      model: openai/auto/best-free
      api_base: "http://omniroute:20128/v1"
      api_key: "no-key-needed"

router_settings:
  fallbacks:
{% if to['flash'] %}
    - flash:
{% if has.Groq %}
        - fast
{% endif %}
{% if has.OpenRouter %}
        - free-one
{% endif %}
        - local
{% endif %}
  model_group_alias:
{% if not has.Gemini %}
{% for router in ['flash'] if head[router] %}
    "{{ router }}": "{{ head[router] }}"
{% endfor %}
{% endif %}
{% if to['flash'] %}
    "auto": "{{ to['flash'] }}"
{% endif %}
"""

# Same shape as OFFLINE_CASES, applied to SELFTEST_JINJA_TEMPLATE.
JINJA_CASES = (
    ("a template rendered with every key given passes: blocks under \"if\", a table of heads, a "
     "cascade of conditional members, and an alias section with a branch for a missing key",
     None, None),
    ("the branch written only when a Gemini key is missing is not read",
     ('"{{ router }}": "{{ head[router] }}"', '"{{ router }}": "nowhere"'), None),
    ("an alias target that names no entry of the rendering is refused",
     ("'flash': 'flash' if has.Gemini", "'flash': 'vanished' if has.Gemini"), 'names "vanished"'),
    ("a cascade member that is a commented-out entry inside an \"if\" block is refused",
     ("        - fast\n", "        - paid-fast\n"), "only a commented-out entry"),
    ("a commented-out entry inside an \"if\" block is held to its reason",
     ("  # Served, but not routed to: paid only.\n", ""), 'entry "paid-fast" gives no reason'),
    ("a statement line between a reason and its commented-out entry takes nothing from the reason",
     ("not routed to: paid only.\n  # - model_name: paid-fast",
      "not routed to: paid only.\n{% set unused = 1 %}\n  # - model_name: paid-fast"), None),
    ("a Jinja syntax error is a finding that names the template line",
     ("{% endif %}\n  - model_name: local", "{% endiff %}\n  - model_name: local"),
     "not valid Jinja (template line "),
    ("a Jinja syntax error in a block left open names the block's opener, not the end of the file",
     ("{% endif %}\n  - model_name: local", "  - model_name: local"),
     "the block opened at template line %d is never closed"
     % (SELFTEST_JINJA_TEMPLATE.split("\n").index("{% if has.OpenRouter %}") + 1)),
    ("a switch of the configuration is read at its default and is no finding",
     ("router_settings:\n",
      "general_settings:\n{% if Artificial_Intelligence_LiteLLM_disable_env_credential_login %}\n"
      "  disable_env_credential_login: true\n{% endif %}\nrouter_settings:\n"), None),
    ("a variable that is none of the provider keys is a finding",
     ("\"auto\": \"{{ to['flash'] }}\"",
      '"auto": "{{ Artificial_Intelligence_LiteLLM_Cerebras_API_key }}"'), "none of the provider keys"),
    ("a key beyond those the template reads, read the way it reads them, is a finding too, though "
     "\"is string\" would take it for a key that is not given",
     ("  'OpenRouter': Artificial_Intelligence_LiteLLM_OpenRouter_API_key is string and "
      "Artificial_Intelligence_LiteLLM_OpenRouter_API_key | length > 0\n} %}",
      "  'OpenRouter': Artificial_Intelligence_LiteLLM_OpenRouter_API_key is string and "
      "Artificial_Intelligence_LiteLLM_OpenRouter_API_key | length > 0,\n"
      "  'Cerebras': Artificial_Intelligence_LiteLLM_Cerebras_API_key is string and "
      "Artificial_Intelligence_LiteLLM_Cerebras_API_key | length > 0\n} %}"), "none of the provider keys"),
    ("a filter only Ansible provides, outside any conditional, is refused as a limit of this "
     "check's plain Jinja2, and the message says so",
     ("router_settings:\n", "router_settings:\n  # {{ 1 | to_json }}\n"),
     ("cannot be rendered with plain Jinja2 (template line ", "only Ansible provides")),
    ("a filter only Ansible provides, inside an \"if\", is refused the same way",
     ("\"{{ to['flash'] }}\"", "\"{{ 1 | to_json }}\""),
     ("cannot be rendered with plain Jinja2", "only Ansible provides")),
    ("a test only Ansible provides is refused the same way",
     ("\"{{ to['flash'] }}\"", "\"{{ 'x' is match('x') }}\""),
     ("cannot be rendered with plain Jinja2", "only Ansible provides")),
    ("a template that fails while it renders is a finding",
     ("\"auto\": \"{{ to['flash'] }}\"", '"auto": "{{ 1 // 0 }}"'), "ZeroDivisionError"),
    ("a template is rendered in a sandbox, out of reach of Python's internals",
     ("\"auto\": \"{{ to['flash'] }}\"", "\"auto\": \"{{ ''.__class__ }}\""), "unsafe"),
)


def openrouter_model(identifier, price="0", outputs=("text",), expiration=None):
    return {"id": identifier, "name": identifier,
            "pricing": {"prompt": price, "completion": price},
            "architecture": {"output_modalities": list(outputs)},
            "expiration_date": expiration}


def kilo_model(identifier, free=True, outputs=("text",), expiration=None):
    return {"id": identifier, "name": identifier, "isFree": free, "mayTrainOnYourPrompts": free,
            "architecture": {"output_modalities": list(outputs)}, "expiration_date": expiration}


def requesty_model(identifier, prices=(0, 0), retires=None):
    """One model as Requesty lists it: the two prices per token it states, and "retires" only on some."""
    model = {"api": "chat", "id": identifier, "object": "model", "owned_by": "system",
             "input_price": prices[0], "output_price": prices[1],
             "pricing": [{"prompt_tokens_threshold": 0, "input_price": prices[0], "output_price": prices[1]}]}
    if retires is not None:
        model["retires"] = retires
    return model


def aion_model(identifier, modality="text->text", expires=None, replacement=None):
    """A model of Aion Labs' public catalogue: every model has a price and none is flagged free."""
    return {"id": identifier, "name": identifier, "architecture": {"modality": modality},
            "pricing": {"prompt": "0.0000008000", "completion": "0.0000016000"},
            "expires_at": expires, "replacement_model_id": replacement}


def anthropic_model(identifier, lifecycle="active", retires=None, window=1000000, output=128000, image=True):
    """A model of Anthropic's list as the API version the reader asks for gives it: a lifecycle, a retirement once
    one is scheduled, a window, a longest answer and whether it takes images. No price, none being free."""
    return {"type": "model", "id": identifier, "display_name": identifier, "created_at": "2026-01-01T00:00:00Z",
            "lifecycle": lifecycle, "retires_at": retires, "deprecated_at": None if lifecycle == "active" else
            "2026-01-01T00:00:00Z", "line": None, "max_input_tokens": window, "max_tokens": output,
            "capabilities": {"image_input": {"supported": image}, "batch": {"supported": True}}}


def vercel_model(identifier, kind="language", price="0.000001", deprecated_at=None, free=True):
    """A model of Vercel AI Gateway's public catalogue: a "type" and a price, and no flag for the free tier. "free"
    is no field of the API: it says what the canned models page (vercel_page_of) flags that model as."""
    model = {"id": identifier, "object": "model", "name": identifier, "type": kind,
             "pricing": {"input": price, "output": price}, "selftest_free": free}
    if deprecated_at is not None:
        model["deprecated_at"] = deprecated_at
    return model


def vercel_page(models, decoys=True, flag="availableToFreeTier"):
    """The HTML of Vercel's models page the way Next.js streams it: chunks of a script that push a piece of text, which
    together are lines of RSC data, one of them holding the "models" array, split in two chunks in the middle
    of it. "models" is a list of (id, free, type, extras), "extras" being what to add to the object. With
    "decoys", the flag is written outside the objects of the array too: in a nested object of one, in
    another object of the page, in an array "models" that holds no model, in a text and in the markup."""
    objects = []
    for identifier, is_free, kind, *extra in models:
        model = {"slug": identifier.split("/")[-1], "displayName": identifier.title(), "copyString": identifier,
                 "type": kind, flag: is_free, "metrics": {"model": identifier}}
        model.update(extra[0] if extra else {})
        objects.append(model)
    if decoys and objects:
        objects[0]["providerModelVariants"] = [{"copyString": "vendor/vc-nested", "availableToFreeTier": True}]
    lines = []
    if decoys:
        lines.append('0:{"models":[{"id":"vendor/vc-not-a-record","availableToFreeTier":true},'
                     '{"copyString":"vendor/vc-string-flag","availableToFreeTier":"true"}],'
                     '"help":"a model with \\"availableToFreeTier\\":true is free",'
                     '"related":[{"copyString":"vendor/vc-outside","availableToFreeTier":true}]}\n')
    lines.append('15b:["$","$L15f",null,{"isPublic":false,"models":%s}]\n' % json.dumps(objects))
    text = "".join(lines)
    cut = len(text) - len(lines[-1]) // 2
    chunks = [text[:cut], text[cut:]]
    scripts = "".join("<script>self.__next_f.push([1,%s])</script>" % json.dumps(chunk) for chunk in chunks)
    return ("<!DOCTYPE html><html><body>%s<p>\"availableToFreeTier\":true %s</p>%s</body></html>"
            % ("<script>self.__next_f.push([0])</script>", "vendor/vc-markup", scripts))


def vercel_page_of(answer):
    """The models page that goes with a canned answer of the API when a case serves none of its own: every model
    of it, flagged as its "free" says, and one paid model nobody knows, so that a page of an API that lists nothing
    still has a model with the flag."""
    models = [(model["id"], model.get("selftest_free", True), "chat" if model.get("type") == "language"
               else model.get("type", "chat")) for model in answer.get("data", [])]
    return vercel_page(models + [("vendor/vc-selftest-paid", False, "chat")])


GROQ_DECOY = ("vendor/groq-selftest-dev-only", "250", "100K", "50K", "-", "-", "-")


def groq_page(free_rows, key="freeRows", decoys=True):
    """The HTML of Groq's rate-limits page the way Next.js streams it: chunks of a script that push a piece of text, which
    together are a line of RSC data holding the Free plan's table under "freeRows" (split in two chunks in the middle) and
    the Developer plan's under "devRows". Every row is [model id, RPM, RPD, TPM, TPD, ASH, ASD] of strings. With "decoys",
    a model of the Developer plan alone, a text that quotes the key and the markup carry it too, none of which is free."""
    dev = [list(GROQ_DECOY)] + [list(row) for row in free_rows]
    text = '18:["$","$L49",null,{"%s":%s,"devRows":%s}]\n' % (key, json.dumps([list(row) for row in free_rows]),
                                                            json.dumps(dev))
    if decoys:
        text = '0:{"help":"a model of \\"freeRows\\":[[\\"vendor/groq-text\\"]] is free"}\n' + text
    cut = len(text) - len(text.split("\n")[-2]) // 2
    chunks = [text[:cut], text[cut:]]
    scripts = "".join("<script>self.__next_f.push([1,%s])</script>" % json.dumps(chunk) for chunk in chunks)
    return "<!DOCTYPE html><html><body><p>\"freeRows\":[[\"vendor/groq-markup\"]]</p>%s</body></html>" % scripts


def ovhcloud_page(models):
    """The HTML of OVHcloud's catalogue page the way Next.js streams it: chunks of a script that push a piece of text,
    which together are a line of RSC data holding the list of models under "models" (split in two chunks in the middle).
    A model is (name, category, [(price unit, price in USD)]); one with no price has an empty list."""
    records = [{"available": True, "category": category, "id": name.lower(), "name": name,
                "metadata": {"usage_information": {"pricing": [{"price_unit": unit, "price_usd": price}
                                                               for unit, price in prices]}}}
               for name, category, prices in models]
    text = 'a:"nothing"\n18:["$","main",null,{"children":["$","$L18",null,{"models":%s}]}]\n' % json.dumps(records)
    cut = len(text) // 2
    scripts = "".join("<script>self.__next_f.push([1,%s])</script>" % json.dumps(chunk) for chunk in (text[:cut], text[cut:]))
    return "<!DOCTYPE html><html><body><p>\"models\":[]</p>%s</body></html>" % scripts


def axforge_page(rows, free_tier=True):
    """The HTML of AxForge's pricing page: the sentence of its free tier, a table of plans that names a model and a token
    count the reader must not take for a price, and a price table of (name, unit) rows."""
    cells = "".join("<tr><td>%s</td><td>%s</td><td>&euro;0.10</td><td>eu-se-1 &middot; Stockholm</td><td>Available</td></tr>"
                    % row for row in rows)
    return ("<!DOCTYPE html><html><body><p>%s with every new account.</p>"
            '<table class="spec"><tr><th>Plan</th><th>Price</th><th>Tokens</th><th>Calls at once</th></tr>'
            "<tr><td>AxForge Plan Model : input</td><td>Free</td><td>1M tokens</td><td>1</td></tr></table>"
            '<table class="spec"><thead><tr><th>Model</th><th>Unit</th><th>Price</th><th>Region</th><th>Status</th></tr></thead>'
            "<tbody>%s</tbody></table></body></html>" % (
                "3M free serverless\n tokens every 30 days" if free_tier else "No free tokens", cells))


def ovhcloud_page_of(answer):
    """The catalogue page that goes with a canned answer of OVHcloud's API when a case serves none of its own: every model of
    it, a chat one and priced in no unit, and one paid model nobody knows, so that a page of an API that lists nothing
    still has a price, which a page with none is refused for."""
    return ovhcloud_page([(model["id"], "Large Language Models (LLM)", []) for model in answer.get("data", [])]
                         + [("vendor/ovh-selftest-paid", "Large Language Models (LLM)", [("million_input_tokens", 1.0)])])


GROQ_DEFAULT_ROWS = (("vendor/groq-selftest-unrelated", "30", "1K", "8K", "200K", "-", "-"),)


def voyage_lifecycle(*rows):
    """The page of Voyage AI's model lifecycles as Markdown: one tab of text embeddings and one of rerankers, with
    the (id, status, retirement date, replacement) rows given."""
    def table(rows):
        return "".join("    | `%s` | %s | | | | %s | %s |\n" % (identifier, status, retirement or "Not applicable",
                                                             "`%s`" % replacement if replacement else "Not applicable")
                       for identifier, status, retirement, replacement in rows)
    head = ("    | Model | Status | Active Date | Legacy Date | Deprecation Date | Retirement Date | "
            "Recommended Replacement |\n    | --- | --- | --- | --- | --- | --- | --- |\n")
    texts = [row for row in rows if not row[0].startswith("rerank")]
    ranks = [row for row in rows if row[0].startswith("rerank")]
    return ("# Deprecations\n\n<Tabs>\n  <Tab title=\"Text Embedding\">\n    Use these.\n\n" + head + table(texts)
            + "  </Tab>\n\n  <Tab title=\"Reranker\">\n    And these.\n\n" + head + table(ranks) + "  </Tab>\n</Tabs>\n")


VOYAGE_EMBEDDINGS_PAGE = ("# Text Embeddings\n\n| Model | Context Length (tokens) | Embedding Dimension | Description |\n"
                          "| --- | --- | --- | --- |\n| `voyage-one` | 32,000 | 1024 | The one. |\n"
                          "| `voyage-old` | 4000 | 1024 | \\[*Deprecated*] The old one. |\n")


def voyage_pages(lifecycle=None, embeddings=VOYAGE_EMBEDDINGS_PAGE):
    """The two pages of Voyage AI's documentation as the run asks for them."""
    return {"voyageai": {"lifecycle": lifecycle if lifecycle is not None else voyage_lifecycle(
        ("voyage-one", "Active", None, None), ("rerank-one", "Active", None, None)), "embeddings": embeddings}}


def axforge_model(identifier, kind="chat"):
    """A model of AxForge's public catalogue: a type, a name and no price at all."""
    return {"id": identifier, "object": "model", "owned_by": "axforge", "display_name": identifier, "type": kind}


def selftest_answers():
    """Canned catalogues matching SELFTEST_TEMPLATE exactly: no drift at all."""
    return {
        "openrouter": {"data": [
            openrouter_model("vendor/one:free"),
            openrouter_model("vendor/paid-one", price="0.000001"),
            openrouter_model("vendor/paid-two", price="0.000001"),
            openrouter_model("vendor/guardrail:free"),
            openrouter_model("vendor/noise:free"),
            openrouter_model("vendor/painter:free", outputs=("image",)),
            openrouter_model("vendor/zero-but-not-free"),
            openrouter_model("vendor/voice-tts:free"),
        ]},
        "cerebras": {"object": "list", "data": []},
        "sambanova": {"data": [{"id": "SN-One"}]},
        "gemini": [
            {"models": [{"name": "models/gemini-9-flash",
                         "supportedGenerationMethods": ["generateContent"]}],
             "nextPageToken": "second"},
            {"models": [{"name": "models/text-embedding-9",
                         "supportedGenerationMethods": ["embedContent"]}]},
        ],
        "groq": {"data": [{"id": "vendor/fast", "active": True},
                          {"id": "whisper-large-v9", "active": True}]},
        "mistral": {"data": [
            {"id": "mistral-large-2609", "aliases": ["mistral-large-latest"],
             "capabilities": {"completion_chat": True}},
            {"id": "mistral-large-latest", "aliases": ["mistral-large-2609"],
             "capabilities": {"completion_chat": True}},
            {"id": "mistral-embed", "capabilities": {"completion_chat": False}},
        ]},
        "deepseek": {"data": [{"id": "deepseek-v9"}]},
        "kilo": {"data": [
            kilo_model("vendor/kilo-one:free"),
            kilo_model("vendor/kilo-paid", free=False),
            kilo_model("vendor/kilo-painter:free", outputs=("image",)),
            kilo_model("vendor/kilo-voice-tts:free"),
        ]},
        "aionlabs": {"object": "list", "data": [aion_model("aion-labs/aion-one")], "models": []},
        **voyage_pages(),
        "axforge": {"object": "list", "data": [axforge_model("axforge-one")]},
        # SELFTEST_TEMPLATE has no Cloudflare entry: its catalogue holds a model that is no chat model.
        "cloudflare": [{"result": [{"name": "@cf/vendor/embed-9", "task": {"name": "Text Embeddings"}}],
                        "success": True}],
        # SELFTEST_TEMPLATE has no entry of NVIDIA, OVHcloud, Requesty, Z AI, Cent AI or Vercel, which have catalogues
        # that list nothing here: the cases that play them have a template of their own.
        "nvidia": {"object": "list", "data": []},
        "ovhcloud": {"object": "list", "data": []},
        "requesty": {"object": "list", "data": []},
        "zai": {"object": "list", "data": []},
        "centai": {"object": "list", "data": []},
        "vercel": {"object": "list", "data": []},
        "synap": {"object": "list", "data": []},
        "bazaarlink": {"object": "list", "data": []},
        "meganova": {"object": "list", "data": []},
        "typhoon": [],
        "moondream": {"object": "list", "data": []},
        "sealion": {"object": "list", "data": []},
        "inpherio": [],
        "anthropic": {"data": [], "has_more": False, "first_id": None, "last_id": None},
    }


# Groq without "vendor/fast". It still lists one id with a slash, as the real one lists many, because
# the lookup of a model is trusted only once it has answered for a listed model of the same shape;
# "vendor/whisper-v9" is a transcription model that SELFTEST_TEMPLATE sets aside, so it is no finding.
GROQ_WITHOUT_FAST = {"data": [{"id": "whisper-large-v9", "active": True},
                              {"id": "vendor/whisper-v9", "active": True}]}


def answers_listing(text, without=()):
    """Canned catalogues that list exactly the ids "text" holds, active or commented out, less the
    (provider, id) pairs of "without": the answers to retire models from."""
    template, _ = read_template(text)
    ids = collections.defaultdict(set)
    for entry in template["active"] + template["commented"]:
        attributed = attribute(entry["model"], entry["api_base"])
        if attributed and attributed not in without:
            ids[attributed[0]].add(attributed[1])
    return {
        "openrouter": {"data": [openrouter_model(i) for i in sorted(ids["openrouter"])]},
        "cerebras": {"data": [{"id": i} for i in sorted(ids["cerebras"])]},
        "sambanova": {"data": [{"id": i} for i in sorted(ids["sambanova"])]},
        "gemini": [{"models": [{"name": "models/" + i, "supportedGenerationMethods":
                                ["generateContent"]} for i in sorted(ids["gemini"])]}],
        "groq": {"data": [{"id": i, "active": True} for i in sorted(ids["groq"])]},
        "mistral": {"data": [{"id": i, "capabilities": {"completion_chat": True}}
                             for i in sorted(ids["mistral"])]},
        "deepseek": {"data": [{"id": i} for i in sorted(ids["deepseek"])]},
        "kilo": {"data": [kilo_model(i) for i in sorted(ids["kilo"])]},
        "aionlabs": {"data": [aion_model(i) for i in sorted(ids["aionlabs"])]},
        **voyage_pages(voyage_lifecycle(*[(i, "Active", None, None) for i in sorted(ids["voyageai"])] or
                                        [("voyage-none", "Legacy", "1 December 2027", None)])),
        "axforge": {"data": [axforge_model(i) for i in sorted(ids["axforge"])]},
        "cloudflare": [{"result": [{"name": i, "task": {"name": "Text Generation"}}
                                   for i in sorted(ids["cloudflare"])], "success": True}],
        "nvidia": {"data": [{"id": i} for i in sorted(ids["nvidia"])]},
        "ovhcloud": {"data": [{"id": i} for i in sorted(ids["ovhcloud"])]},
        "requesty": {"data": [requesty_model(i) for i in sorted(ids["requesty"])]},
        "zai": {"data": [{"id": i} for i in sorted(ids["zai"])]},
        "centai": {"data": [{"id": i} for i in sorted(ids["centai"])]},
        "vercel": {"data": [vercel_model(i) for i in sorted(ids["vercel"])]},
        "synap": {"data": [{"id": i, "object": "model"} for i in sorted(ids["synap"])]},
        "bazaarlink": {"data": [{"id": i, "object": "model"} for i in sorted(ids["bazaarlink"])]},
        "meganova": {"data": [{"id": i, "object": "model"} for i in sorted(ids["meganova"])]},
        "typhoon": [{"id": i, "object": "model"} for i in sorted(ids["typhoon"])],
        "moondream": {"data": [{"id": "moondream/" + i, "object": "model"} for i in sorted(ids["moondream"])]},
        "sealion": {"data": [{"id": i, "object": "model"} for i in sorted(ids["sealion"])]},
        "inpherio": [{"model_id": i, "type": "llm", "free_tier": {"hourly_calls": 10}} for i in sorted(ids["inpherio"])],
        "anthropic": {"data": [anthropic_model(i) for i in sorted(ids["anthropic"])], "has_more": False},
    }


SELFTEST_KEYS = {
    "MODEL_DRIFT_GEMINI_API_KEY": "selftest-gemini-key-SECRET",
    "MODEL_DRIFT_GROQ_API_KEY": "selftest-groq-key-SECRET",
    "MODEL_DRIFT_MISTRAL_API_KEY": "selftest-mistral-key-SECRET",
    "MODEL_DRIFT_DEEPSEEK_API_KEY": "selftest-deepseek-key-SECRET",
    "MODEL_DRIFT_CLOUDFLARE_API_KEY": "selftest-cloudflare-key-SECRET",
    "MODEL_DRIFT_CLOUDFLARE_ACCOUNT_ID": "0123456789abcdef0123456789abcdef",
    "MODEL_DRIFT_ZAI_API_KEY": "selftest-zai-key-SECRET",
    "MODEL_DRIFT_CENT_AI_API_KEY": "selftest-centai-key-SECRET",
    "MODEL_DRIFT_SEA_LION_API_KEY": "selftest-sealion-key-SECRET",
    "MODEL_DRIFT_ANTHROPIC_API_KEY": "selftest-anthropic-key-SECRET",
}


def http_error(status):
    return urllib.error.HTTPError("https://selftest.invalid/", status, "selftest", None,
                                  io.BytesIO(b"{}"))


# Z AI's pricing page as its documentation serves it: a table with a model free of charge in the first of two
# blocks, the second the way the page nests its older models in a block quote. SELFTEST_PRICING has none free.
ZAI_PRICING = """\
# Pricing

## Models

| Model | Input | Cached Input | Cached Input Storage | Output |
| :- | :- | :- | :- | :- |
| GLM-9 | \\$1.4 | \\$0.26 | Limited-time Free | \\$4.4 |
| GLM-9-Flash | Free | Free | Free | Free |

> [accordion] Other Pricing
>
> ### Text Models
>
> | Model | Input | Cached Input | Cached Input Storage | Output |
> | :- | :- | :- | :- | :- |
> | GLM-8-FlashX | \\$0.07 | \\$0.01 | Limited-time Free | \\$0.4 |
> | GLM-8-Flash | Free | Free | Free | Free |
"""
# Cloudflare's pricing page as its documentation serves it: the allowance of the whole account, and the note that names the
# models needing a paid billing method.
CLOUDFLARE_PRICING = """\
# Pricing

Our free allocation allows anyone to use a total of **10,000 Neurons per day at no charge**.

Some models require a paid billing method. This applies to `@cf/vendor/paid-model-15` and `@cf/vendor/other-paid-16`. You can access these models with the Workers Paid plan.
"""
ZAI_PRICING_NONE_FREE = ZAI_PRICING.replace("| Free | Free | Free | Free |", "| \\$1 | \\$1 | \\$1 | \\$1 |")


def probe_answer(answer):
    """What a canned probe serves: an integer is an HTTP error of that status with an empty object, a
    (status, body) pair is one with that body (a 200 is the body served), an exception is raised."""
    if isinstance(answer, Exception):
        raise answer
    if isinstance(answer, int):
        answer = (answer, {})
    status, body = answer
    raw = body if isinstance(body, bytes) else json.dumps(body).encode()
    if status == 200:
        return raw
    raise urllib.error.HTTPError("https://selftest.invalid/", status, "selftest", None, io.BytesIO(raw))


def zai_error(code, status):
    """Z AI's error as its documentation shows it, the code a string."""
    return (status, {"error": {"code": str(code), "message": "selftest"}})


def litellm_map(dates=None, silent=()):
    """LiteLLM's price map as the canned opener serves it: the "sample_spec" entry the real one starts with,
    one model of OpenAI's, every key of "dates" ({key: "YYYY-MM-DD", or a value to serve as it is}) with that
    "deprecation_date", and every key of "silent" carrying the model with none."""
    models = {"sample_spec": {"deprecation_date": "date when the model becomes deprecated in the format YYYY-MM-DD"},
              "gpt-selftest": {"litellm_provider": "openai", "mode": "chat"}}
    for key in silent:
        models[key] = {"litellm_provider": "selftest", "mode": "chat"}
    for key, date in (dates or {}).items():
        models[key] = {"litellm_provider": "selftest", "mode": "chat", "deprecation_date": date}
    return models


def canned_opener(answers, calls):
    """An opener serving "answers" by provider. An answer that is an exception is raised. The ranking
    source's answer is a list of pages, or a single page served for every page asked for.

    A lookup of one model (see LOOKUPS) is answered the way a provider is expected to: 200 for a
    model the canned catalogue names, 404 for any other. "answers" may hold a "lookups" mapping of
    (provider, id) to what to serve instead: an exception is raised, an integer is the status of
    an HTTP error, anything else is the body."""
    urls = {name: url for name, url, _, _, _, _ in PROVIDERS}
    readers = {name: reader for name, _, _, _, reader, _ in PROVIDERS}

    def lookup(name, identifier):
        served = answers.get("lookups", {})
        if (name, identifier) in served:
            answer = served[(name, identifier)]
            if isinstance(answer, Exception):
                raise answer
            if isinstance(answer, int):
                raise http_error(answer)
            return answer if isinstance(answer, bytes) else json.dumps(answer).encode()
        pages = answers[name] if isinstance(answers[name], list) else [answers[name]]
        if identifier in readers[name](pages)["members"]:
            return json.dumps({"id": identifier}).encode()
        raise http_error(404)

    def opener(url, headers, limit=None, data=None):
        calls.append((url, dict(headers)))
        if url in drift.PROVIDER_ROUTES.values():
            # An endpoint of a provider, asked with no key: a case serves its status in "answers" ("routes", by address), and
            # the others get one that says nothing of it, so that the models of its kind stay where they were.
            answers.setdefault("route_requests", []).append((url, dict(headers), data))
            status = answers.get("routes", {}).get(url, 503)
            if isinstance(status, Exception):
                raise status
            if status == 200:
                return b"{}"
            raise http_error(status)
        if data is not None:
            # A probe: the model it asks about is in its body, and a probe nobody wrote is a call too far.
            answers.setdefault("probe_requests", []).append((url, dict(headers), data))
            model = json.loads(data)["model"]
            if model not in answers.get("probes", {}):
                raise AssertionError("an unexpected probe of %s at %s" % (model, url))
            return probe_answer(answers["probes"][model])
        if url == drift.INCOMPLETE_CATALOGUES["zai"]["free_listing"]:
            answer = answers.get("zai_pricing", ZAI_PRICING_NONE_FREE)
            if isinstance(answer, Exception):
                raise answer
            return answer if isinstance(answer, bytes) else answer.encode()
        if url == drift.CLOUDFLARE_FREE_PAGE:
            answer = answers.get("cloudflare_page", CLOUDFLARE_PRICING)
            if isinstance(answer, Exception):
                raise answer
            return answer if isinstance(answer, bytes) else answer.encode()
        if url == drift.SYNAP_FREE_PAGE:
            # Synap's free-tier address: a case serves one in "answers", and the others get one that names a model nobody knows.
            answer = answers.get("synap_free") or {"live": True, "model": "synap-selftest-unknown"}
            if isinstance(answer, Exception):
                raise answer
            return answer if isinstance(answer, bytes) else json.dumps(answer).encode()
        if url == drift.AXFORGE_FREE_PAGE:
            # AxForge's pricing page: a case serves one in "answers", and the others get one that prices by the token a
            # model nobody knows, so that none of theirs is free or paid.
            answer = answers.get("axforge_page") or axforge_page([("AxForge Selftest Unknown : input", "1M tokens")])
            if isinstance(answer, Exception):
                raise answer
            return answer if isinstance(answer, bytes) else answer.encode()
        if url == drift.GROQ_FREE_PAGE:
            # Groq's rate-limits page: a case serves one in "answers", and the others get a page that lists one model
            # nobody knows, so that none of their models is free.
            answer = answers.get("groq_page") or groq_page(GROQ_DEFAULT_ROWS)
            if isinstance(answer, Exception):
                raise answer
            return answer if isinstance(answer, bytes) else answer.encode()
        if url == drift.OVHCLOUD_PAGE:
            # OVHcloud's catalogue page: a case serves one in "answers", and the others get the page of their API's answer.
            answer = answers.get("ovhcloud_page") or ovhcloud_page_of(answers["ovhcloud"])
            if isinstance(answer, Exception):
                raise answer
            return answer if isinstance(answer, bytes) else answer.encode()
        if url == drift.VERCEL_FREE_PAGE:
            # Vercel's models page: a case serves one in "answers", and the others get the page of their API's answer.
            answer = answers.get("vercel_page") or vercel_page_of(answers["vercel"])
            if isinstance(answer, Exception):
                raise answer
            return answer if isinstance(answer, bytes) else answer.encode()
        if url == drift.LITELLM_MAP_URL:
            # LiteLLM's map: a case serves one in "answers" (see litellm_map), and the others get a map
            # in which no model is deprecated.
            answer = answers.get("litellm_map", litellm_map())
            if isinstance(answer, Exception):
                raise answer
            return answer if isinstance(answer, bytes) else json.dumps(answer).encode()
        if url == EPOCH_URL:
            # The archive of Epoch AI, which a case serves in "answers" as bytes, and which nobody
            # served is a 404.
            answer = answers.get("epoch", http_error(404))
            if isinstance(answer, Exception):
                raise answer
            return answer
        for name, base in LOOKUPS.items():
            if url.startswith(base):
                return lookup(name, urllib.parse.unquote(url[len(base):]))
        if "/ai/models/search?" in url:
            # Cloudflare's, paged "?page=N" like the ranking source's: a page nobody wrote is a read too far.
            answer = answers["cloudflare"]
            if isinstance(answer, list):
                number = int(re.search(r"[?&]page=(\d+)", url).group(1))
                if number > len(answer):
                    raise AssertionError("Cloudflare was asked for page %d of %d" % (number, len(answer)))
                answer = answer[number - 1]
            if isinstance(answer, Exception):
                raise answer
            return answer if isinstance(answer, bytes) else json.dumps(answer).encode()
        if url.startswith(drift.LMARENA_URL):
            # The leaderboard of LMArena: an empty one unless a scenario gives its own (an error of "no usable row", which no case reads).
            answer = answers.get("lmarena", {"rows": [], "num_rows_total": 0})
            if isinstance(answer, Exception):
                raise answer
            return answer if isinstance(answer, bytes) else json.dumps(answer).encode()
        if url.startswith(tuple(drift.SPEECH_URLS.values())):
            answer = answers.get("speech", {"data": []})
            if isinstance(answer, Exception):
                raise answer
            return answer if isinstance(answer, bytes) else json.dumps(answer).encode()
        if url.startswith(RANKING_URL):
            answer = answers["rankings"]
            if isinstance(answer, list):
                # One answer per page, asked for as "?page=N": a page nobody wrote is a read too far.
                number = int(url.rsplit("page=", 1)[1])
                if number > len(answer):
                    raise AssertionError("the ranking source was asked for page %d of %d" % (number, len(answer)))
                answer = answer[number - 1]
            if isinstance(answer, Exception):
                raise answer
            return answer if isinstance(answer, bytes) else json.dumps(answer).encode()
        if url in drift.VOYAGE_PAGES:
            answer = answers["voyageai"]
            if isinstance(answer, Exception):
                raise answer
            page = answer["lifecycle" if url == drift.VOYAGE_PAGES[0] else "embeddings"]
            if isinstance(page, Exception):
                raise page
            return page.encode()
        for name, base in urls.items():
            if not url.startswith(base):
                continue
            answer = answers[name]
            if isinstance(answer, Exception):
                raise answer
            if name == "gemini" and isinstance(answer, list):
                answer = answer[1] if "&pageToken=second" in url else answer[0]
            return answer if isinstance(answer, bytes) else json.dumps(answer).encode()
        raise AssertionError("unexpected URL in selftest: %s" % url)
    return opener


def leaky_401(provider):
    """A 401 whose body echoes the key back, the way DeepSeek's does."""
    body = io.BytesIO(b'{"error": {"message": "Your api key: selftest-%s-key-SECRET is invalid"}}'
                      % provider.encode())
    return urllib.error.HTTPError("https://selftest.invalid/", 401, "Unauthorized", None, body)


def online_cases():
    """(what the case proves, template, environment, answers, the (kind, id) findings expected,
    the exit status expected, and a check on (result, calls, report, body) returning None when it
    holds, and why not otherwise)."""
    base = selftest_answers()

    def changed(provider, value):
        answers = selftest_answers()
        answers[provider] = value
        return answers

    def openrouter_with(*extra, without=()):
        data = [model for model in base["openrouter"]["data"] if model["id"] not in without]
        return {"data": data + list(extra)}

    def kilo_with(*extra, without=(), replacing=()):
        data = [model for model in base["kilo"]["data"] if model["id"] not in without
                and model["id"] not in [each["id"] for each in replacing]]
        return {"data": data + list(replacing) + list(extra)}

    def aion_with(*extra, without=(), replacing=()):
        data = [model for model in base["aionlabs"]["data"] if model["id"] not in without
                and model["id"] not in [each["id"] for each in replacing]]
        return {"data": data + list(replacing) + list(extra)}

    def voyage_changed(pages):
        return changed("voyageai", pages["voyageai"])

    def voyage_asked_without_a_key(result, calls, report, body):
        asked = [(url, headers) for url, headers in calls if "docs.voyageai.com" in url]
        if [url for url, _ in asked] != list(drift.VOYAGE_PAGES):
            return "the two pages of Voyage AI were not read once each, in order: %r" % [url for url, _ in asked]
        if any("Authorization" in headers or "authorization" in headers for _, headers in asked):
            return "a key was sent to Voyage AI, whose documentation is public"
        if any(headers.get("Accept") != "text/markdown" for _, headers in asked):
            return "the pages were not asked for as Markdown"
        return None

    def axforge_with(*extra, without=()):
        data = [model for model in base["axforge"]["data"] if model["id"] not in without]
        return {"data": data + list(extra)}

    def axforge_asked_without_a_key(result, calls, report, body):
        asked = [(url, headers) for url, headers in calls if "api.axforge.ai" in url]
        if not asked:
            return "the AxForge catalogue was never read"
        if any("Authorization" in headers or "authorization" in headers for _, headers in asked):
            return "a key was sent to AxForge, whose public catalogue needs none"
        if len(asked) != 1:
            return "AxForge was asked %d times, where its list is all a deletion rests on" % len(asked)
        if not asked[0][0].endswith("/v1/public/models"):
            return "the catalogue read is %s and not the public one, which answers without a key" % asked[0][0]
        return None

    def axforge_new_to_examine(result, calls, report, body):
        line = next((line for line in report.splitlines() if "axforge-two" in line), "")
        if "openai/axforge-two on AxForge: to examine, its free tier is not machine-readable" not in line:
            return "the report does not list the new AxForge model as one to examine, with no claim that it is free"
        if "## Nouveaux modèles à examiner" not in body or "axforge.ai/pricing" not in body:
            return "the summary does not list the new AxForge model to examine, with the page that states its free tier"
        return None

    def aion_asked_without_a_key(result, calls, report, body):
        asked = [headers for url, headers in calls if "api.aionlabs.ai" in url]
        if not asked:
            return "the Aion Labs catalogue was never read"
        if any("Authorization" in headers or "authorization" in headers for headers in asked):
            return "a key was sent to Aion Labs, whose catalogue is public"
        if len(asked) != 1:
            return "Aion Labs was asked %d times, where its list is all a deletion rests on" % len(asked)
        return None

    def aion_new_to_examine(result, calls, report, body):
        line = next((line for line in report.splitlines() if "aion-three" in line), "")
        if "openai/aion-labs/aion-three on Aion Labs: to examine, its free tier is not machine-readable" not in line:
            return "the report does not list the new Aion Labs model as one to examine, with no claim that it is free"
        if 'access_groups: ["Fiction", "Private-Data"]' not in body:
            return "the entry to paste is not in the group of the models kept apart"
        if "## Nouveaux modèles à examiner" not in body or "aionlabs.ai/docs/rate-limits" not in body:
            return "the summary does not list the new Aion Labs model to examine, with the page that states its free tier"
        return None

    def kilo_asked_without_a_key(result, calls, report, body):
        asked = [headers for url, headers in calls if "ai-gateway.kilo.ai" in url]
        if not asked:
            return "the Kilo catalogue was never read"
        if any("authorization" in key.lower() or "key" in key.lower() for headers in asked for key in headers):
            return "a keyless catalogue was asked with a credential"
        if len(asked) != 1:
            return "Kilo was asked %d times, where its list is all a deletion rests on" % len(asked)
        return None

    def kilo_notice(wanted_report, wanted_body):
        def check(result, calls, report, body):
            if wanted_report not in report:
                return "the report lacks %r" % wanted_report
            if wanted_body not in body:
                return "the summary lacks %r" % wanted_body
            return None
        return check

    real = CONFIG.read_text(encoding="utf-8")
    listing = answers_listing(real)

    def kilo_of_the_real_list(result, calls, report, body):
        kilo = next(each for each in result["providers"] if each["name"] == "kilo")
        if kilo["active"] < 5 or kilo["status"] != "read":
            return "the Kilo entries of the real list are not attributed to Kilo: %r" % kilo
        if any(each["findings"] for each in result["providers"]):
            return "a catalogue that lists what the real file holds reports a finding"
        return None

    def examine_section(body):
        return body.split("## Nouveaux modèles à examiner")[1].split("\n## ")[0] \
            if "## Nouveaux modèles à examiner" in body else None

    def pricing_links(wanted):
        """A check: the "to examine" section links exactly these providers' pricing pages, in this
        order, and still tells the reader to verify the free tier."""
        def check(result, calls, report, body):
            section = examine_section(body)
            if section is None:
                return "no \"to examine\" section"
            if "la vérifier sur sa page de tarifs avant de les router" not in section:
                return "the instruction to verify the free tier is gone from the section"
            links = [line for line in section.splitlines() if line.startswith("Pages de tarifs")]
            expected = ("Pages de tarifs des fournisseurs de cette liste : "
                        + ", ".join("[%s](%s)" % (name, PRICING_PAGES.get(name))
                                    for name in wanted)
                        + ".")
            return None if links == [expected] else "links %r, expected %r" % (links, [expected])
        return check

    def no_pricing_links(result, calls, report, body):
        return "a pricing page is linked" if "Pages de tarifs" in body else None

    def new_models_of(gemini, groq):
        answers = selftest_answers()
        if gemini:
            answers["gemini"] = [{"models": answers["gemini"][0]["models"] + [
                {"name": "models/gemini-10-pro", "supportedGenerationMethods": ["generateContent"]}]}]
        if groq:
            answers["groq"] = {"data": answers["groq"]["data"] + [
                {"id": "vendor/new-fast", "active": True}]}
        return answers

    def no_secret(result, calls, report, body):
        leaked = [text for text in (report, body) if "SECRET" in text]
        return "a key or an echoed key reached the output" if leaked else None

    def keys_in_headers_only(result, calls, report, body):
        for url, headers in calls:
            if "SECRET" in url:
                return "a key was put in a URL: %s" % url
        if not any("SECRET" in value for _, headers in calls for value in headers.values()):
            return "no key was sent at all"
        return None

    def no_groq_call(result, calls, report, body):
        if any("groq" in url for url, _ in calls):
            return "a provider with no key was called anyway"
        if "not covered (no key): MODEL_DRIFT_GROQ_API_KEY" not in report:
            return "the report does not say which key is missing"
        if "MODEL_DRIFT_GROQ_API_KEY" not in body:
            return "the summary body does not name the missing secret"
        return None

    def french_body(result, calls, report, body):
        for needle in ("Rapport de `.github/workflows/LiteLLM_model_drift.yml`", "## Retirés : à supprimer",
                       "`openrouter/vendor/one:free`",
                       "## Couverture"):
            if needle not in body:
                return "the summary body lacks %r" % needle
        return None

    def second_page_read(result, calls, report, body):
        if not any("&pageToken=second" in url for url, _ in calls):
            return "the second page was never asked for"
        return None

    def rewritten(old, new):
        """SELFTEST_TEMPLATE with one change, which must apply: else the case proves nothing."""
        assert old in SELFTEST_TEMPLATE, "%r is not in SELFTEST_TEMPLATE" % old
        return SELFTEST_TEMPLATE.replace(old, new, 1)

    # The same file, with the id of "flash" computed and its entry under a statement: it only
    # compares equal to the catalogue once rendered.
    needs_rendering = "{% set flash_id = 'gemini-9-flash' %}\n" + rewritten(
        "model: gemini/gemini-9-flash", "model: gemini/{{ flash_id }}")

    def unreadable(result, calls, report, body):
        if not result["unreadable"]:
            return "a template that does not render was not reported as unreadable"
        if "## Fichier illisible" not in body or "not valid Jinja" not in body:
            return "the summary body does not say the file could not be read, nor why"
        if calls:
            return "a catalogue was read although the file could not be"
        return None

    no_drift = []
    return (
        ("the baseline reports nothing: an alias, a filtered model, a drift-ignore, a commented "
         "free guardrail and a $0 id without \":free\" are all quiet",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, base, no_drift, 0, keys_in_headers_only),
        ("an active id the catalogue no longer lists is RETIRED, and the French body says so",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("openrouter", openrouter_with(without=("vendor/one:free",))),
         [("retired", "vendor/one:free")], 1, french_body),
        ("a commented-out id the catalogue no longer lists is GONE",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, changed("sambanova", {"data": []}),
         [("gone", "SN-One")], 1, None),
        ("a commented-out paid id whose :free twin appears is BACK, and not NEW as well",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("openrouter", openrouter_with(openrouter_model("vendor/paid-one:free"))),
         [("back", "vendor/paid-one:free")], 1, None),
        ("a new :free text model and a new :free image one are both NEW, each with its usage",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("openrouter", openrouter_with(openrouter_model("vendor/fresh:free"),
                                               openrouter_model("vendor/other-painter:free",
                                                                outputs=("text", "image")))),
         [("new", "vendor/fresh:free"), ("new", "vendor/other-painter:free")], 1,
         lambda result, calls, report, body: (
             None if "openrouter/vendor/fresh:free: free -- usage: chat" in report
             and "openrouter/vendor/other-painter:free: free -- usage: image" in report
             else "the report does not give the usage of each: %s" % report)),
        ("an expiration date on an active OpenRouter id is a NOTICE",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("openrouter", openrouter_with(
             openrouter_model("vendor/one:free", expiration="2026-12-01"),
             without=("vendor/one:free",))),
         [("notice", "vendor/one:free")], 1, None),
        ("a Mistral deprecation on an active alias is a NOTICE",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("mistral", {"data": [
             {"id": "mistral-large-2609", "aliases": ["mistral-large-latest"],
              "capabilities": {"completion_chat": True}, "deprecation": "2026-12-31",
              "deprecation_replacement_model": "mistral-large-2612"},
         ]}),
         [("notice", "mistral-large-latest")], 1, None),
        ("a new Mistral chat model is NEW, and never claimed free",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("mistral", {"data": base["mistral"]["data"] + [
             {"id": "magistral-9", "capabilities": {"completion_chat": True}}]}),
         [("new", "magistral-9")], 1,
         lambda result, calls, report, body: (
             None if "## Nouveaux modèles à examiner" in body and "gratuits" not in
             body.split("## Nouveaux modèles à examiner")[1].split("##")[0]
             else "a NEW Mistral model was not listed as one to examine")),
        ("a new Mistral model gets the link to Mistral's pricing page and to no other",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("mistral", {"data": base["mistral"]["data"] + [
             {"id": "magistral-9", "capabilities": {"completion_chat": True}}]}),
         [("new", "magistral-9")], 1, pricing_links(["mistral"])),
        ("new models of two providers get one link each, in the providers' order",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, new_models_of(True, True),
         [("new", "gemini-10-pro"), ("new", "vendor/new-fast")], 1,
         pricing_links(["gemini", "groq"])),
        ("a new model that only OpenRouter lists, free there, gets no pricing link",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("openrouter", openrouter_with(openrouter_model("vendor/fresh:free"))),
         [("new", "vendor/fresh:free")], 1, no_pricing_links),
        ("Gemini's second page is read, and a model found there is NEW, a speech one with its usage",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("gemini", [base["gemini"][0], {"models": [
             {"name": "models/gemini-10-pro", "supportedGenerationMethods": ["generateContent"]},
             {"name": "models/gemini-10-flash-tts",
              "supportedGenerationMethods": ["generateContent"]}]}]),
         [("new", "gemini-10-flash-tts"), ("new", "gemini-10-pro")], 1,
         lambda result, calls, report, body: (
             second_page_read(result, calls, report, body)
             or (None if "gemini/gemini-10-flash-tts: to examine, its free tier is not machine-readable "
                         "-- usage: speech, its entry is proposed, with model_info.mode audio_speech"
                         in report else "the speech model is not said to be one: %s" % report))),
        ("every Kilo entry of the real model list is attributed to Kilo, and a catalogue that lists them reports "
         "nothing, the virtual models included",
         real, SELFTEST_KEYS, dict(listing, kilo={"data": listing["kilo"]["data"] + [
             kilo_model("kilo-auto/free"), kilo_model("openrouter/free")]}), no_drift, 0, kilo_of_the_real_list),
        ("an active Kilo id the catalogue no longer lists is RETIRED, read without a key",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, changed("kilo", kilo_with(without=("vendor/kilo-one:free",))),
         [("retired", "vendor/kilo-one:free")], 1, kilo_asked_without_a_key),
        ("an active Kilo id that is still listed but no longer free is a NOTICE, and no retirement",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("kilo", kilo_with(replacing=(kilo_model("vendor/kilo-one:free", free=False),))),
         [("notice", "vendor/kilo-one:free")], 1,
         kilo_notice("openai/vendor/kilo-one:free on Kilo Gateway (kilo-one): no longer flagged free",
                     "`openai/vendor/kilo-one:free` chez Kilo Gateway (`kilo-one`) : n'est plus gratuit")),
        ("an expiration date on an active Kilo id that is free is a NOTICE",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("kilo", kilo_with(replacing=(kilo_model("vendor/kilo-one:free", expiration="2026-12-11"),))),
         [("notice", "vendor/kilo-one:free")], 1,
         kilo_notice("expires on 2026-12-11", "expiration annoncée (`2026-12-11`)")),
        ("a new free Kilo model is NEW and free, an image one too with its usage, and a paid one is not",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("kilo", kilo_with(kilo_model("vendor/kilo-fresh:free"), kilo_model("vendor/kilo-fresh-paid", free=False),
                                   kilo_model("vendor/kilo-fresh-painter:free", outputs=("text", "image")))),
         [("new", "vendor/kilo-fresh-painter:free"), ("new", "vendor/kilo-fresh:free")], 1,
         lambda result, calls, report, body: (
             "a free model of Kilo was listed as one to examine" if "## Nouveaux modèles à examiner" in body
             else "the report does not give the usage of the Kilo image model"
             if "openai/vendor/kilo-fresh-painter:free on Kilo Gateway: free -- usage: image" not in report
             else None if "openai/vendor/kilo-fresh:free on Kilo Gateway: free -- usage: chat" in report
             else "the report does not list the new Kilo model as free")),
        ("a Kilo answer that flags no model as free or paid is an error, and no notice on every entry",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("kilo", {"data": [{"id": "vendor/kilo-one:free"}, {"id": "vendor/kilo-other"}]}), no_drift, 2,
         lambda result, calls, report, body: (
             None if 'the answer lists no "isFree" flag' in report and "NOTICE" not in report
             else "the report does not say that the Kilo answer could not be read")),
        ("a Kilo catalogue that is down is an error, not a catalogue of zero models",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, changed("kilo", urllib.error.URLError("selftest: no route")), no_drift, 2,
         None),
        ("an active Aion Labs id the catalogue no longer lists is RETIRED, read without a key",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, changed("aionlabs", aion_with(without=("aion-labs/aion-one",))),
         [("retired", "aion-labs/aion-one")], 1, aion_asked_without_a_key),
        ("an active Aion Labs id the catalogue still lists is kept, and the catalogue is read once without a key",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, base, no_drift, 0, aion_asked_without_a_key),
        ("a new Aion Labs model is NEW and never free, since no model of its catalogue is flagged so",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, changed("aionlabs", aion_with(aion_model("aion-labs/aion-three"))),
         [("new", "aion-labs/aion-three")], 1, aion_new_to_examine),
        ("an expiration date on an active Aion Labs id is a NOTICE with its replacement",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("aionlabs", aion_with(replacing=(aion_model("aion-labs/aion-one", expires="2026-12-20",
                                                              replacement="aion-labs/aion-two"),))),
         [("notice", "aion-labs/aion-one")], 1,
         lambda result, calls, report, body: (
             None if "expires on 2026-12-20, replacement: aion-labs/aion-two" in report
             and "remplaçant désigné : `aion-labs/aion-two`" in body
             else "the notice does not say the date and the replacement")),
        ("an image model of Aion Labs is NEW with its usage",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("aionlabs", aion_with(aion_model("aion-labs/aion-painter", modality="text->image"))),
         [("new", "aion-labs/aion-painter")], 1,
         lambda result, calls, report, body: (
             None if "openai/aion-labs/aion-painter on Aion Labs" in report and "usage: image" in report
             else "the report does not give the usage of the Aion Labs image model")),
        ("an Aion Labs catalogue that is down is an error, not a catalogue of zero models",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, changed("aionlabs", urllib.error.URLError("selftest: no route")),
         no_drift, 2, None),
        ("a Voyage AI model on neither page is RETIRED, and the two pages are read once each without a key",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         voyage_changed(voyage_pages(voyage_lifecycle(("rerank-one", "Active", None, None)),
                                "# Text Embeddings\n\n| Model | Description |\n| --- | --- |\n| `voyage-two` | x |\n")),
         [("retired", "voyage-one")], 1, voyage_asked_without_a_key),
        ("a Voyage AI model the pages still table is kept, and they are read as Markdown without a key",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, base, no_drift, 0, voyage_asked_without_a_key),
        ("a Voyage AI model only the page of text embeddings tables is a member, so its entry is not retired",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         voyage_changed(voyage_pages(voyage_lifecycle(("rerank-one", "Active", None, None)))),
         no_drift, 0, None),
        ("a Voyage AI model not yet tabled is NEW with its usage, never free",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         voyage_changed(voyage_pages(voyage_lifecycle(("voyage-one", "Active", None, None),
                                                 ("rerank-one", "Active", None, None),
                                                 ("rerank-new", "Active", None, None)))),
         [("new", "rerank-new")], 1,
         lambda result, calls, report, body: (
             None if "voyage/rerank-new: to examine, its free tier is not machine-readable -- usage: rerank" in report
             else "the report does not give the usage of the new Voyage AI reranker, or claims it free")),
        ("a Voyage AI model with a legacy status is a NOTICE with its retirement date and its replacement",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         voyage_changed(voyage_pages(voyage_lifecycle(("voyage-one", "Legacy", "1 December 2027", "voyage-two"),
                                                 ("rerank-one", "Active", None, None)))),
         [("notice", "voyage-one")], 1,
         lambda result, calls, report, body: (
             None if "expires on 1 December 2027, replacement: voyage-two" in report
             else "the notice does not say the date and the replacement")),
        ("a Voyage AI lifecycle page that tables no model is an error, never every model retired",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, voyage_changed(voyage_pages("# Deprecations\n\nMoved.\n")), no_drift, 2, None),
        ("a Voyage AI documentation that is down is an error, not a catalogue of zero models",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, changed("voyageai", urllib.error.URLError("selftest: no route")),
         no_drift, 2, None),
        ("an active AxForge id the public catalogue no longer lists is RETIRED, read without a key",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, changed("axforge", axforge_with(without=("axforge-one",))),
         [("retired", "axforge-one")], 1, axforge_asked_without_a_key),
        ("an active AxForge id the catalogue still lists is kept, and the public catalogue is read once without a key",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, base, no_drift, 0, axforge_asked_without_a_key),
        ("a new AxForge chat model its pricing page does not price is NEW and never free, since its catalogue states "
         "no price and no free tier",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, changed("axforge", axforge_with(axforge_model("axforge-two"))),
         [("new", "axforge-two")], 1, axforge_new_to_examine),
        ("a new AxForge embedding model is NEW with its usage, by its type",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("axforge", axforge_with(axforge_model("axforge-vectors", kind="embeddings"))),
         [("new", "axforge-vectors")], 1,
         lambda result, calls, report, body: (
             None if "openai/axforge-vectors on AxForge" in report and "usage: embeddings" in report
             else "the report does not give the usage of the AxForge embedding model")),
        ("a new AxForge reranking model is NEW with its usage, by its type",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("axforge", axforge_with(axforge_model("axforge-sorter", kind="rerank"))),
         [("new", "axforge-sorter")], 1,
         lambda result, calls, report, body: (
             None if "openai/axforge-sorter on AxForge" in report and "usage: rerank" in report
             else "the report does not give the usage of the AxForge reranking model")),
        ("an AxForge catalogue that is down is an error, not a catalogue of zero models",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, changed("axforge", urllib.error.URLError("selftest: no route")),
         no_drift, 2, None),
        ("a Groq model listed as inactive is a NOTICE",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("groq", {"data": [{"id": "vendor/fast", "active": False}]}),
         [("notice", "vendor/fast")], 1, None),
        ("a provider with no key is not covered, never called, and no drift",
         SELFTEST_TEMPLATE, dict(SELFTEST_KEYS, MODEL_DRIFT_GROQ_API_KEY="  "), base, no_drift,
         0, no_groq_call),
        ("a 401 is an error: its body is never shown, and nothing is declared retired",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, changed("deepseek", leaky_401("deepseek")),
         no_drift, 2, no_secret),
        ("a network failure is an error, not a catalogue of zero models",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("openrouter", urllib.error.URLError("selftest: no route")), no_drift, 2, None),
        ("an answer of the wrong shape is an error",
         SELFTEST_TEMPLATE, SELFTEST_KEYS, changed("cerebras", {"unexpected": 1}), no_drift, 2,
         None),
        ("an error outranks another provider's drift in the exit status",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         dict(changed("deepseek", leaky_401("deepseek")),
              openrouter=openrouter_with(without=("vendor/one:free",))),
         [("retired", "vendor/one:free")], 2, no_secret),
        ("a file that needs rendering is compared with the catalogue once rendered, not as written",
         needs_rendering, SELFTEST_KEYS, base, no_drift, 0, keys_in_headers_only),
        ("a template that does not render is unreadable: exit 2, no catalogue read, and the French "
         "body says why",
         SELFTEST_TEMPLATE + "{% if %}\n", SELFTEST_KEYS, base, no_drift, 2, unreadable),
        ("a reason phrase that carries a key and an address reaches neither the report nor the "
         "summary: the status is all that is shown",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("deepseek", urllib.error.HTTPError(
             "https://selftest.invalid/", 500,
             "Invalid key selftest-deepseek-key-SECRET see https://evil.example/login", None,
             io.BytesIO(b"{}"))),
         no_drift, 2,
         lambda result, calls, report, body: (
             "the reason phrase was shown"
             if any(needle in report + body for needle in ("SECRET", "evil", "Invalid"))
             else None if "HTTP 500" in report and "`HTTP 500`" in body
             else "the status is not shown")),
        ("a key that a network error carries is replaced before the error is shown",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("groq", urllib.error.URLError("refused for selftest-groq-key-SECRET")),
         no_drift, 2,
         lambda result, calls, report, body: (
             "a key reached the output" if "SECRET" in report + body
             else None if "refused for ***" in report and "`network error: refused for ***`" in body
             else "the key was not replaced")),
        ("a model whose fields have a type nobody documented is read as unclassified, not a crash",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         dict(changed("gemini", [{"models": base["gemini"][0]["models"] + [
             {"name": "models/gemini-odd", "supportedGenerationMethods": 5}],
              "nextPageToken": 5}]),
              mistral={"data": base["mistral"]["data"] + [
                  {"id": "mistral-odd", "aliases": 5, "capabilities": {"completion_chat": False}}]}),
         [("new", "gemini-odd"), ("new", "mistral-odd")], 1,
         lambda result, calls, report, body: (
             None if "gemini/gemini-odd: to examine, its free tier is not machine-readable -- usage: unclassified"
             in report and "mistral/mistral-odd: to examine, its free tier is not machine-readable -- usage: "
             "unclassified" in report else "an odd model is not said to be unclassified: %s" % report)),
        ("a catalogue nested too deeply to parse is that provider's error, not a crash",
         SELFTEST_TEMPLATE, SELFTEST_KEYS,
         changed("groq", b"[" * 100000 + b"]" * 100000), no_drift, 2,
         lambda result, calls, report, body: (
             None if "groq" in report and "nested too deeply" in report
             else "the report does not say that the Groq answer could not be read")),
        ("a rule broken on main is reported online too",
         SELFTEST_TEMPLATE.replace("        - local\n", "        - gone\n"), SELFTEST_KEYS, base,
         no_drift, 1,
         lambda result, calls, report, body: (
             None if "## Règles du fichier" in body and result["rules"]
             else "the broken rule is not in the summary body")),
    )


# A file with every structure a deletion has to take apart: virtual routers that cascades start
# from, an alias in each of its two spellings, prose above an active entry, a run of three
# commented-out entries under one reason, a banner that is itself a reason, a banner that is only a
# heading over entries which stay, a model id two entries share, a cascade with a single target.
APPLY_TEMPLATE = """\
model_list:
  # ============================================================================
  # Virtual routers
  # ============================================================================
  - model_name: router
    litellm_params:
      model: gemini/gemini-9-pro
      api_key: "os.environ/GEMINI_API_KEY_SELFTEST"

  - model_name: router-two
    litellm_params:
      model: gemini/gemini-9-flash
      api_key: "os.environ/GEMINI_API_KEY_SELFTEST"

  - model_name: router-solo
    litellm_params:
      model: gemini/gemini-9-lite
      api_key: "os.environ/GEMINI_API_KEY_SELFTEST"

  # ============================================================================
  # Groq
  # ============================================================================
  # Prose about alpha, which may as well be about its neighbours.
  - model_name: alpha-groq
    litellm_params:
      model: groq/vendor/alpha
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

  - model_name: beta-groq
    litellm_params:
      model: groq/vendor/beta
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

  - model_name: gamma-groq
    litellm_params:
      model: groq/vendor/gamma
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

  - model_name: solo-groq
    litellm_params:
      model: groq/vendor/solo
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

  - model_name: shared-one
    litellm_params:
      model: groq/vendor/shared
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

  - model_name: shared-two
    litellm_params:
      model: groq/vendor/shared
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

  - model_name: aliased-groq
    litellm_params:
      model: groq/vendor/aliased
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

  # ============================================================================
  # OpenRouter (":free" entries only)
  # ============================================================================
  - model_name: free-a
    litellm_params:
      model: openrouter/vendor/a:free
      api_key: "os.environ/OPENROUTER_API_KEY_SELFTEST"

  - model_name: free-b
    litellm_params:
      model: openrouter/vendor/b:free
      api_key: "os.environ/OPENROUTER_API_KEY_SELFTEST"

  # Served, but not routed to: paid only.
  # - model_name: paid-a
  #   litellm_params:
  #     model: openrouter/vendor/paid-a
  #     api_key: "os.environ/OPENROUTER_API_KEY_SELFTEST"
  #
  # - model_name: paid-b
  #   litellm_params:
  #     model: openrouter/vendor/paid-b
  #     api_key: "os.environ/OPENROUTER_API_KEY_SELFTEST"
  #
  # - model_name: paid-c
  #   litellm_params:
  #     model: openrouter/vendor/paid-c
  #     api_key: "os.environ/OPENROUTER_API_KEY_SELFTEST"

  # ============================================================================
  # SambaNova -- not routed to: a payment method comes first.
  # ============================================================================
  # - model_name: sn-a
  #   litellm_params:
  #     model: openai/SN-A
  #     api_base: "https://api.sambanova.ai/v1"
  #     api_key: "os.environ/SAMBANOVA_API_KEY_SELFTEST"
  #
  # - model_name: sn-b
  #   litellm_params:
  #     model: openai/SN-B
  #     api_base: "https://api.sambanova.ai/v1"
  #     api_key: "os.environ/SAMBANOVA_API_KEY_SELFTEST"

  # ============================================================================
  # Cerebras and Groq, a heading over entries which stay
  # ============================================================================
  # Cerebras: both models below are not routed to, because a bank card is required.
  # drift-ignore: openrouter/vendor/noise:free -- selftest: looked at and turned down
  # - model_name: cb-a
  #   litellm_params:
  #     model: cerebras/cb-a
  #     api_key: "os.environ/CEREBRAS_API_KEY_SELFTEST"
  #
  # - model_name: cb-b
  #   litellm_params:
  #     model: cerebras/cb-b
  #     api_key: "os.environ/CEREBRAS_API_KEY_SELFTEST"

  - model_name: later-groq
    litellm_params:
      model: groq/vendor/later
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

router_settings:
  fallbacks:
    - router:
        - alpha-groq
        - beta-groq
        - free-a
        - shared-one
    - router-two:
        - beta-groq
        - gamma-groq
    - router-solo:
        - solo-groq
        - shared-two
  context_window_fallbacks:
    - router:
        - free-b
        - alpha-groq
  content_policy_fallbacks:
    - router-two:
        - gamma-groq
  model_group_alias:
    "auto": "router"
    "hidden": {"model": "aliased-groq", "hidden": true}

litellm_settings:
  default_fallbacks:
    - free-a
    - alpha-groq
  per_model_timeout:
    "later-groq": 30
"""


def groq_entry(name, identifier):
    return ('  - model_name: %s\n    litellm_params:\n      model: groq/vendor/%s\n'
            '      api_key: "os.environ/GROQ_API_KEY_SELFTEST"\n' % (name, identifier))


def commented_entry(name, model, key, base=False):
    return ("  # - model_name: %s\n  #   litellm_params:\n  #     model: %s\n%s"
            '  #     api_key: "os.environ/%s_API_KEY_SELFTEST"\n'
            % (name, model, '  #     api_base: "https://api.sambanova.ai/v1"\n' if base else "", key))


PAID_REASON = "  # Served, but not routed to: paid only.\n"
OPENROUTER_BANNER = (
    "  # ============================================================================\n"
    '  # OpenRouter (":free" entries only)\n'
    "  # ============================================================================\n")
SAMBANOVA_BANNER = (
    "  # ============================================================================\n"
    "  # SambaNova -- not routed to: a payment method comes first.\n"
    "  # ============================================================================\n")
CEREBRAS_PROSE = ("  # Cerebras: both models below are not routed to, because a bank card is "
                  "required.\n")
DRIFT_IGNORE_LINE = ("  # drift-ignore: openrouter/vendor/noise:free -- selftest: looked at and "
                     "turned down\n")
IF_GROQ = "{% if Artificial_Intelligence_LiteLLM_Groq_API_key %}\n"
ENDIF = "{% endif %}\n"
PAID_A, PAID_B, PAID_C = (commented_entry("paid-%s" % letter, "openrouter/vendor/paid-%s" % letter,
                                          "OPENROUTER") for letter in "abc")
PAID_A_ONLY = "  # paid-a is not routed to: paid only.\n"


def statement_over_run(close_after=ENDIF):
    """The paid run, wrapped in a statement written between its reason and its first entry."""
    return ((PAID_REASON, PAID_REASON + IF_GROQ), (PAID_C, PAID_C + close_after))


def statement_over_first(prose):
    """The first paid entry alone under a statement, with "prose" above the statement, and the other
    two entries a run of their own under the reason that was there."""
    return ((PAID_REASON + PAID_A + "  #\n", prose + IF_GROQ + PAID_A + ENDIF + "\n" + PAID_REASON),)


def statement_over_first_then_run():
    """The first paid entry under a statement that closes right before the entries that follow it,
    which the rendering reads as one run under the reason above the statement."""
    return ((PAID_REASON + PAID_A + "  #\n", PAID_REASON + IF_GROQ + PAID_A + ENDIF + "  #\n"),)

# Two entries of Groq that no cascade names, added before the OpenRouter banner of APPLY_TEMPLATE
# under "prose", the comment written above the first.
EXTRA_ONE = groq_entry("extra-one", "extra-one")
EXTRA_TWO = groq_entry("extra-two", "extra-two")
EXTRA_PROSE = "  # Prose about extra-one only.\n"
EXTRA_HEADING = ("  # ============================================================================\n"
                 "  # Extra section\n"
                 "  # ============================================================================\n")


def extras(prose, second=True, before=""):
    """The change that adds the two entries (the second with no comment of its own, or not at all)
    above the OpenRouter banner, with "prose" above the first and "before" above that."""
    return ((OPENROUTER_BANNER, before + prose + EXTRA_ONE + ("\n" + EXTRA_TWO if second else "")
             + "\n" + OPENROUTER_BANNER),)


# (what the case proves, a change made to APPLY_TEMPLATE first as (old, new) pairs, the
# (provider, id, kind) deletions asked for, the changes the result must show against the changed
# template as (old, new) pairs, and the refusals expected as {(provider, id): code}). A refused
# deletion changes nothing, so a case that only refuses expects no change at all.
APPLY_CASES = (
    ("an active entry goes with its slot in every cascade, the prose above it is left where it "
     "is, and so is the blank line after it",
     (), [("groq", "vendor/alpha", "retired")],
     [(groq_entry("alpha-groq", "alpha"), ""),
      ("    - router:\n        - alpha-groq\n        - beta-groq\n",
       "    - router:\n        - beta-groq\n"),
      ("        - free-b\n        - alpha-groq\n", "        - free-b\n"),
      ("    - free-a\n    - alpha-groq\n", "    - free-a\n")],
     {}),
    ("an active entry with no prose above it takes the blank line after it too",
     (), [("groq", "vendor/beta", "retired")],
     [(groq_entry("beta-groq", "beta") + "\n", ""),
      ("        - alpha-groq\n        - beta-groq\n        - free-a\n",
       "        - alpha-groq\n        - free-a\n"),
      ("    - router-two:\n        - beta-groq\n        - gamma-groq\n",
       "    - router-two:\n        - gamma-groq\n")],
     {}),
    ("the first entry under a banner goes with the blank line after it, and the banner stays "
     "over the next",
     (), [("openrouter", "vendor/a:free", "retired")],
     [(OPENROUTER_BANNER + "  - model_name: free-a\n    litellm_params:\n"
       "      model: openrouter/vendor/a:free\n"
       '      api_key: "os.environ/OPENROUTER_API_KEY_SELFTEST"\n\n',
       OPENROUTER_BANNER),
      ("        - beta-groq\n        - free-a\n        - shared-one\n",
       "        - beta-groq\n        - shared-one\n"),
      ("    - free-a\n    - alpha-groq\n", "    - alpha-groq\n")],
     {}),
    ("an id two entries share takes both entries, and a slot in each of their cascades",
     (), [("groq", "vendor/shared", "retired")],
     [(groq_entry("shared-one", "shared") + "\n", ""),
      (groq_entry("shared-two", "shared") + "\n", ""),
      ("        - free-a\n        - shared-one\n", "        - free-a\n"),
      ("        - solo-groq\n        - shared-two\n", "        - solo-groq\n")],
     {}),
    ("the last target of a cascade is not deleted: the cascade would answer nothing",
     (), [("groq", "vendor/gamma", "retired")], [],
     {("groq", "vendor/gamma"): "emptied"}),
    ("two models that are each deletable alone are not when they are the whole of a cascade",
     (), [("groq", "vendor/solo", "retired"), ("groq", "vendor/shared", "retired")], [],
     {("groq", "vendor/solo"): "emptied", ("groq", "vendor/shared"): "emptied"}),
    ("one of those two goes alone, and the cascade keeps the other",
     (), [("groq", "vendor/solo", "retired")],
     [(groq_entry("solo-groq", "solo") + "\n", ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n")],
     {}),
    ("a model an alias points at is not deleted, whichever way the alias is written",
     (), [("groq", "vendor/aliased", "retired")], [],
     {("groq", "vendor/aliased"): "alias"}),
    ("a virtual router, the entry point of a cascade, is not deleted",
     (), [("gemini", "gemini-9-pro", "retired")], [],
     {("gemini", "gemini-9-pro"): "source"}),
    ("a name used somewhere this tool does not know is not deleted",
     (), [("groq", "vendor/later", "retired")], [],
     {("groq", "vendor/later"): "stray"}),
    ("a slot written inside a flow list is not edited, and its model is not deleted",
     (("    - router-two:\n        - beta-groq\n        - gamma-groq\n",
       "    - router-two: [beta-groq, gamma-groq]\n"),),
     [("groq", "vendor/beta", "retired")], [],
     {("groq", "vendor/beta"): "form"}),
    ("a comment inside an entry, even at the indentation of its dash, goes with the entry",
     (("      model: groq/vendor/solo\n      api_key:",
       "      model: groq/vendor/solo\n  # a remark at the dash's indentation\n      api_key:"),),
     [("groq", "vendor/solo", "retired")],
     [("  - model_name: solo-groq\n    litellm_params:\n      model: groq/vendor/solo\n"
       "  # a remark at the dash's indentation\n"
       '      api_key: "os.environ/GROQ_API_KEY_SELFTEST"\n\n', ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n")],
     {}),
    ("the first entry of a run goes, and the reason stays above the next one",
     (), [("openrouter", "vendor/paid-a", "gone")],
     [(commented_entry("paid-a", "openrouter/vendor/paid-a", "OPENROUTER") + "  #\n", "")],
     {}),
    ("a middle entry goes with the separator after it",
     (), [("openrouter", "vendor/paid-b", "gone")],
     [(commented_entry("paid-b", "openrouter/vendor/paid-b", "OPENROUTER") + "  #\n", "")],
     {}),
    ("the last entry goes with the separator before it, which would hang from the one above",
     (), [("openrouter", "vendor/paid-c", "gone")],
     [("  #\n" + commented_entry("paid-c", "openrouter/vendor/paid-c", "OPENROUTER"), "")],
     {}),
    ("the two ends of a run go and the middle one keeps the reason",
     (), [("openrouter", "vendor/paid-a", "gone"), ("openrouter", "vendor/paid-c", "gone")],
     [(commented_entry("paid-a", "openrouter/vendor/paid-a", "OPENROUTER") + "  #\n", ""),
      ("  #\n" + commented_entry("paid-c", "openrouter/vendor/paid-c", "OPENROUTER"), "")],
     {}),
    ("a run deleted whole takes its reason with it, and leaves one blank line, not two",
     (), [("openrouter", "vendor/paid-%s" % letter, "gone") for letter in "abc"],
     [(PAID_REASON
       + commented_entry("paid-a", "openrouter/vendor/paid-a", "OPENROUTER") + "  #\n"
       + commented_entry("paid-b", "openrouter/vendor/paid-b", "OPENROUTER") + "  #\n"
       + commented_entry("paid-c", "openrouter/vendor/paid-c", "OPENROUTER") + "\n", "")],
     {}),
    ("a banner that is itself the reason goes with the run it heads",
     (), [("sambanova", "SN-A", "gone"), ("sambanova", "SN-B", "gone")],
     [(SAMBANOVA_BANNER
       + commented_entry("sn-a", "openai/SN-A", "SAMBANOVA", base=True) + "  #\n"
       + commented_entry("sn-b", "openai/SN-B", "SAMBANOVA", base=True) + "\n", "")],
     {}),
    ("a banner that is only a heading stays, and so does a drift-ignore line",
     (), [("cerebras", "cb-a", "gone"), ("cerebras", "cb-b", "gone")],
     [(CEREBRAS_PROSE, ""),
      (commented_entry("cb-a", "cerebras/cb-a", "CEREBRAS") + "  #\n"
       + commented_entry("cb-b", "cerebras/cb-b", "CEREBRAS"), "")],
     {}),
    ("a reason that a drift-ignore line lets the next entry lean on is not deleted from under it",
     (("  #\n  # - model_name: paid-b", DRIFT_IGNORE_LINE + "  # - model_name: paid-b"),),
     [("openrouter", "vendor/paid-a", "gone")], [],
     {("openrouter", "vendor/paid-a"): "verification"}),
    ("a deletion that fails verification does not hold back one that passes",
     (("  #\n  # - model_name: paid-b", DRIFT_IGNORE_LINE + "  # - model_name: paid-b"),),
     [("openrouter", "vendor/paid-a", "gone"), ("groq", "vendor/solo", "retired")],
     [(groq_entry("solo-groq", "solo") + "\n", ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n")],
     {("openrouter", "vendor/paid-a"): "verification"}),
    ("an id the file has no entry for is not invented",
     (), [("groq", "vendor/nowhere", "retired")], [],
     {("groq", "vendor/nowhere"): "unlocated"}),
    ("deletions of several kinds at once come out as the sum of each alone",
     (), [("groq", "vendor/alpha", "retired"), ("openrouter", "vendor/paid-b", "gone"),
          ("sambanova", "SN-A", "gone"), ("groq", "vendor/solo", "retired")],
     [(groq_entry("alpha-groq", "alpha"), ""),
      ("    - router:\n        - alpha-groq\n        - beta-groq\n",
       "    - router:\n        - beta-groq\n"),
      ("        - free-b\n        - alpha-groq\n", "        - free-b\n"),
      ("    - free-a\n    - alpha-groq\n", "    - free-a\n"),
      (commented_entry("paid-b", "openrouter/vendor/paid-b", "OPENROUTER") + "  #\n", ""),
      (commented_entry("sn-a", "openai/SN-A", "SAMBANOVA", base=True) + "  #\n", ""),
      (groq_entry("solo-groq", "solo") + "\n", ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n")],
     {}),
    ("the last entry of a file takes the blank line before it, which would end the file",
     ((APPLY_TEMPLATE[APPLY_TEMPLATE.index("\nrouter_settings:\n"):], ""),),
     [("groq", "vendor/later", "retired")],
     [("\n" + groq_entry("later-groq", "later"), "")],
     {}),
    ("and a file that ended on no newline still ends on none",
     ((APPLY_TEMPLATE[APPLY_TEMPLATE.index("\nrouter_settings:\n"):], ""),
      (groq_entry("later-groq", "later"), groq_entry("later-groq", "later").rstrip("\n"))),
     [("groq", "vendor/later", "retired")],
     [('  #     model: cerebras/cb-b\n  #     api_key: "os.environ/CEREBRAS_API_KEY_SELFTEST"\n\n'
       + groq_entry("later-groq", "later").rstrip("\n"),
       '  #     model: cerebras/cb-b\n  #     api_key: "os.environ/CEREBRAS_API_KEY_SELFTEST"')],
     {}),
    ("a finding asked for twice is one deletion, not a refusal and a deletion",
     (), [("groq", "vendor/alpha", "retired"), ("groq", "vendor/alpha", "gone")],
     [(groq_entry("alpha-groq", "alpha"), ""),
      ("    - router:\n        - alpha-groq\n        - beta-groq\n",
       "    - router:\n        - beta-groq\n"),
      ("        - free-b\n        - alpha-groq\n", "        - free-b\n"),
      ("    - free-a\n    - alpha-groq\n", "    - free-a\n")],
     {}),
    ("Jinja written out literally in a raw block is not a statement of the file",
     (("model_list:\n", "model_list:\n{% raw %}\n# the template writes {% if x %} literally\n"
       "{% endraw %}\n"),),
     [("groq", "vendor/alpha", "retired")],
     [(groq_entry("alpha-groq", "alpha"), ""),
      ("    - router:\n        - alpha-groq\n        - beta-groq\n",
       "    - router:\n        - beta-groq\n"),
      ("        - free-b\n        - alpha-groq\n", "        - free-b\n"),
      ("    - free-a\n    - alpha-groq\n", "    - free-a\n")],
     {}),
    ("an entry wrapped in a Jinja block is deleted alone: the block it sits in is not its own, and "
     "stays, empty",
     ((groq_entry("solo-groq", "solo"),
       "{% if Artificial_Intelligence_LiteLLM_Groq_API_key %}\n" + groq_entry("solo-groq", "solo") + "{% endif %}\n"),),
     [("groq", "vendor/solo", "retired")],
     [(groq_entry("solo-groq", "solo"), ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n")],
     {}),
    ("nor is a loop it sits in taken",
     ((groq_entry("solo-groq", "solo"),
       "{% for account in ['main'] %}\n" + groq_entry("solo-groq", "solo") + "{% endfor %}\n"),),
     [("groq", "vendor/solo", "retired")],
     [(groq_entry("solo-groq", "solo"), ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n")],
     {}),
    ("nor is the closing tag that follows a blank line",
     ((groq_entry("solo-groq", "solo"),
       "{% if Artificial_Intelligence_LiteLLM_Groq_API_key %}\n" + groq_entry("solo-groq", "solo") + "\n{% endif %}\n"),),
     [("groq", "vendor/solo", "retired")],
     [(groq_entry("solo-groq", "solo") + "\n", ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n")],
     {}),
    ("an entry whose branch is closed by an else is not deleted: the rendering shows one of the two "
     "branches, so the file as written is not read",
     ((groq_entry("beta-groq", "beta") + "\n" + groq_entry("gamma-groq", "gamma"),
       "{% if Artificial_Intelligence_LiteLLM_Groq_API_key %}\n" + groq_entry("beta-groq", "beta") + "{% else %}\n"
       + groq_entry("gamma-groq", "gamma") + "{% endif %}\n"),),
     [("groq", "vendor/beta", "retired")], [],
     {("groq", "vendor/beta"): "unlocated"}),
    ("nor one whose branch is closed by an elif",
     ((groq_entry("beta-groq", "beta") + "\n" + groq_entry("gamma-groq", "gamma"),
       "{% if Artificial_Intelligence_LiteLLM_Groq_API_key %}\n" + groq_entry("beta-groq", "beta") + "{% elif Artificial_Intelligence_LiteLLM_Mistral_API_key %}\n"
       + groq_entry("gamma-groq", "gamma") + "{% endif %}\n"),),
     [("groq", "vendor/beta", "retired")], [],
     {("groq", "vendor/beta"): "unlocated"}),
    ("an entry that ends a block when the next entry opens another is deleted without either: the "
     "next one keeps its own condition",
     ((groq_entry("solo-groq", "solo") + "\n" + groq_entry("shared-one", "shared"),
       "{% if Artificial_Intelligence_LiteLLM_Groq_API_key %}\n" + groq_entry("solo-groq", "solo") + "{% endif %}\n\n"
       "{% if Artificial_Intelligence_LiteLLM_Mistral_API_key %}\n" + groq_entry("shared-one", "shared") + "{% endif %}\n"),),
     [("groq", "vendor/solo", "retired")],
     [(groq_entry("solo-groq", "solo"), ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n")],
     {}),
    ("two entries of one id around an entry that stays are deleted, and the block around that one "
     "is left as it was",
     ((groq_entry("shared-one", "shared") + "\n" + groq_entry("shared-two", "shared") + "\n"
       + groq_entry("aliased-groq", "aliased"),
       groq_entry("shared-one", "shared") + "{% if Artificial_Intelligence_LiteLLM_Groq_API_key %}\n"
       + groq_entry("aliased-groq", "aliased") + "\n"
       + groq_entry("shared-two", "shared") + "{% endif %}\n"),),
     [("groq", "vendor/shared", "retired")],
     [(groq_entry("shared-one", "shared"), ""),
      (groq_entry("shared-two", "shared"), ""),
      ("        - free-a\n        - shared-one\n", "        - free-a\n"),
      ("        - solo-groq\n        - shared-two\n", "        - solo-groq\n")],
     {}),
    ("nor one followed by a Jinja statement that opens no block: nothing here knows what it set",
     ((groq_entry("solo-groq", "solo"),
       groq_entry("solo-groq", "solo") + "{% set account = 'main' %}\n"),),
     [("groq", "vendor/solo", "retired")], [],
     {("groq", "vendor/solo"): "verification"}),
    ("a block the deletion does not touch stays as it is, a loop with an else included",
     ((groq_entry("shared-one", "shared"),
       "{% if Artificial_Intelligence_LiteLLM_Groq_API_key %}\n" + groq_entry("shared-one", "shared") + "{% endif %}\n"),
      (groq_entry("shared-two", "shared"),
       "{% for account in ['main'] %}\n" + groq_entry("shared-two", "shared")
       + "{% else %}\n{% endfor %}\n")),
     [("groq", "vendor/alpha", "retired")],
     [(groq_entry("alpha-groq", "alpha"), ""),
      ("    - router:\n        - alpha-groq\n        - beta-groq\n",
       "    - router:\n        - beta-groq\n"),
      ("        - free-b\n        - alpha-groq\n", "        - free-b\n"),
      ("    - free-a\n    - alpha-groq\n", "    - free-a\n")],
     {}),
    ("a file whose Jinja blocks do not pair up is not edited at all: an endif with no if",
     (("model_list:\n", "model_list:\n{% endif %}\n"),),
     [("groq", "vendor/solo", "retired")], [],
     {("groq", "vendor/solo"): "unlocated"}),
    ("an if that is never closed",
     (("model_list:\n", "model_list:\n{% if Artificial_Intelligence_LiteLLM_Groq_API_key %}\n"),),
     [("groq", "vendor/solo", "retired")], [],
     {("groq", "vendor/solo"): "unlocated"}),
    ("an else with no if or for to belong to",
     (("model_list:\n", "model_list:\n{% else %}\n"),),
     [("groq", "vendor/solo", "retired")], [],
     {("groq", "vendor/solo"): "unlocated"}),
    ("an else in a block that has none",
     (("model_list:\n", "model_list:\n{% with account = 1 %}\n{% else %}\n{% endwith %}\n"),),
     [("groq", "vendor/solo", "retired")], [],
     {("groq", "vendor/solo"): "unlocated"}),
    ("an elif in a loop",
     (("model_list:\n", "model_list:\n{% for account in ['main'] %}\n{% elif Artificial_Intelligence_LiteLLM_Mistral_API_key %}\n"
       "{% endfor %}\n"),),
     [("groq", "vendor/solo", "retired")], [],
     {("groq", "vendor/solo"): "unlocated"}),
    ("an if that is closed as a loop",
     (("model_list:\n", "model_list:\n{% if Artificial_Intelligence_LiteLLM_Groq_API_key %}\n{% endfor %}\n"),),
     [("groq", "vendor/solo", "retired")], [],
     {("groq", "vendor/solo"): "unlocated"}),
    ("a Jinja block that opens and closes inside the entry goes with it",
     (("      model: groq/vendor/solo\n      api_key: \"os.environ/GROQ_API_KEY_SELFTEST\"\n",
       "      model: groq/vendor/solo\n{% if Artificial_Intelligence_LiteLLM_Groq_API_key %}\n"
       "      api_key: \"os.environ/GROQ_API_KEY_SELFTEST\"\n{% endif %}\n"),),
     [("groq", "vendor/solo", "retired")],
     [("  - model_name: solo-groq\n    litellm_params:\n      model: groq/vendor/solo\n"
       "{% if Artificial_Intelligence_LiteLLM_Groq_API_key %}\n      api_key: \"os.environ/GROQ_API_KEY_SELFTEST\"\n{% endif %}\n\n", ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n")],
     {}),
    ("a model named inside a Jinja statement is not deleted: the statement computes with its name",
     (("model_list:\n", "{% set head = {'x': 'solo-groq'} %}\nmodel_list:\n"),),
     [("groq", "vendor/solo", "retired")], [],
     {("groq", "vendor/solo"): "stray"}),
    ("nor one named inside a Jinja expression",
     (("model_list:\n", "# {{ 'solo-groq' }}\nmodel_list:\n"),),
     [("groq", "vendor/solo", "retired")], [],
     {("groq", "vendor/solo"): "stray"}),
    ("nor one followed by a Jinja statement that runs over two lines: half of it would stay",
     ((groq_entry("solo-groq", "solo"),
       groq_entry("solo-groq", "solo") + "{% set account =\n 'main' %}\n"),),
     [("groq", "vendor/solo", "retired")], [],
     {("groq", "vendor/solo"): "verification"}),
    ("a file whose block opens over two lines and closes on one is not edited at all",
     ((groq_entry("solo-groq", "solo"),
       "{% if\n Artificial_Intelligence_LiteLLM_Groq_API_key %}\n" + groq_entry("solo-groq", "solo") + "{% endif %}\n"),),
     [("groq", "vendor/solo", "retired")], [],
     {("groq", "vendor/solo"): "unlocated"}),
    ("a Jinja comment line after an entry is not the entry's, and stays",
     ((groq_entry("solo-groq", "solo"),
       groq_entry("solo-groq", "solo") + "{# the next entry is the shared one #}\n"),),
     [("groq", "vendor/solo", "retired")],
     [(groq_entry("solo-groq", "solo"), ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n")],
     {}),
    ("a comment indented deeper than the dash, after the last key, is the entry's own",
     ((groq_entry("solo-groq", "solo"),
       groq_entry("solo-groq", "solo") + "      # rotated monthly\n"),),
     [("groq", "vendor/solo", "retired")],
     [(groq_entry("solo-groq", "solo") + "      # rotated monthly\n\n", ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n")],
     {}),
    ("one at the dash's indentation is the next entry's, and stays",
     ((groq_entry("solo-groq", "solo"),
       groq_entry("solo-groq", "solo") + "  # describes the shared pair\n"),),
     [("groq", "vendor/solo", "retired")],
     [(groq_entry("solo-groq", "solo"), ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n")],
     {}),
    ("a commented-out entry that goes on past a bare line is not deleted: the rest would be taken "
     "for prose",
     ((commented_entry("paid-c", "openrouter/vendor/paid-c", "OPENROUTER"),
       commented_entry("paid-c", "openrouter/vendor/paid-c", "OPENROUTER")
       + "  #\n  #   model_info:\n  #     id: c\n"),),
     [("openrouter", "vendor/paid-c", "gone")], [],
     {("openrouter", "vendor/paid-c"): "unlocated"}),
    ("the reason above a statement that wraps a run deleted whole goes with it, and the statement "
     "stays, empty",
     statement_over_run(), [("openrouter", "vendor/paid-%s" % letter, "gone") for letter in "abc"],
     [(PAID_REASON + IF_GROQ + PAID_A + "  #\n" + PAID_B + "  #\n" + PAID_C, IF_GROQ)],
     {}),
    ("so does the prose about the one model that the statement wraps",
     statement_over_first(PAID_A_ONLY), [("openrouter", "vendor/paid-a", "gone")],
     [(PAID_A_ONLY + IF_GROQ + PAID_A, IF_GROQ)],
     {}),
    ("a statement that closes two blank lines after the run still wraps it",
     statement_over_run("\n\n" + ENDIF),
     [("openrouter", "vendor/paid-%s" % letter, "gone") for letter in "abc"],
     [(PAID_REASON + IF_GROQ + PAID_A + "  #\n" + PAID_B + "  #\n" + PAID_C, IF_GROQ)],
     {}),
    ("one that closes three lines after it wraps more than the run, and the reason stays",
     statement_over_run("\n\n\n" + ENDIF),
     [("openrouter", "vendor/paid-%s" % letter, "gone") for letter in "abc"],
     [(IF_GROQ + PAID_A + "  #\n" + PAID_B + "  #\n" + PAID_C, IF_GROQ)],
     {}),
    ("only one statement is stepped over: the reason above two stacked ones stays",
     ((PAID_REASON, PAID_REASON + IF_GROQ + IF_GROQ), (PAID_C, PAID_C + ENDIF + ENDIF)),
     [("openrouter", "vendor/paid-%s" % letter, "gone") for letter in "abc"],
     [(IF_GROQ + IF_GROQ + PAID_A + "  #\n" + PAID_B + "  #\n" + PAID_C, IF_GROQ + IF_GROQ)],
     {}),
    ("prose that names a model which stays is left where it is, whichever way it names it",
     statement_over_first(PAID_A_ONLY.replace("paid only", "paid only; alpha-groq is free")),
     [("openrouter", "vendor/paid-a", "gone")],
     [(PAID_A, "")],
     {}),
    ("by its id",
     statement_over_first(PAID_A_ONLY.replace("paid only", "paid only; vendor/alpha is free")),
     [("openrouter", "vendor/paid-a", "gone")],
     [(PAID_A, "")],
     {}),
    ("prose that does not say the entry is not routed to is not taken for its reason",
     statement_over_first("  # Paid, and a card is needed.\n"), [("openrouter", "vendor/paid-a", "gone")],
     [(PAID_A, "")],
     {}),
    ("the reason stays when an entry that stays follows the statement: the rendering makes it the "
     "reason of that one too",
     statement_over_first_then_run(), [("openrouter", "vendor/paid-a", "gone")],
     [(PAID_A, "")],
     {}),
    ("and so when it is the next but one, the entry after it going too",
     statement_over_first_then_run(),
     [("openrouter", "vendor/paid-a", "gone"), ("openrouter", "vendor/paid-b", "gone")],
     [(PAID_A, ""), (PAID_B + "  #\n", "")],
     {}),
    ("a reason of several paragraphs goes whole, the bare line between them included",
     statement_over_run() + ((PAID_REASON + IF_GROQ,
                              PAID_REASON + "  #\n  # A second paragraph.\n" + IF_GROQ),),
     [("openrouter", "vendor/paid-%s" % letter, "gone") for letter in "abc"],
     [(PAID_REASON + "  #\n  # A second paragraph.\n" + IF_GROQ + PAID_A + "  #\n" + PAID_B
       + "  #\n" + PAID_C, IF_GROQ)],
     {}),
    ("a name that merely starts like one that stays is not that model",
     statement_over_first(PAID_A_ONLY.replace("paid only", "paid only; alpha-groq-two is free")),
     [("openrouter", "vendor/paid-a", "gone")],
     [(PAID_A_ONLY.replace("paid only", "paid only; alpha-groq-two is free") + IF_GROQ + PAID_A,
       IF_GROQ)],
     {}),
    ("a closing statement above the run is not stepped over: only the one that opens a block is",
     ((PAID_REASON, IF_GROQ + PAID_REASON + ENDIF),),
     [("openrouter", "vendor/paid-%s" % letter, "gone") for letter in "abc"],
     [(PAID_A + "  #\n" + PAID_B + "  #\n" + PAID_C, "")],
     {}),
    ("the reason goes when a blank line separates the statement from the entry that stays: that "
     "one is a run of its own",
     ((PAID_REASON + PAID_A + "  #\n", PAID_REASON + IF_GROQ + PAID_A + ENDIF + "\n"),),
     [("openrouter", "vendor/paid-a", "gone")],
     [(PAID_REASON + IF_GROQ + PAID_A, IF_GROQ)],
     {}),
    ("and when a comment of its own stands on the line of the closing statement, which the "
     "rendering writes as a line of prose between them",
     ((PAID_REASON + PAID_A + "  #\n",
       PAID_REASON + IF_GROQ + PAID_A + "{% endif %}  # paid-b is not routed to: too dear\n"),),
     [("openrouter", "vendor/paid-a", "gone")],
     [(PAID_REASON + IF_GROQ + PAID_A, IF_GROQ)],
     {}),
    ("the reason goes when every entry that follows the statement goes with it",
     statement_over_first_then_run(),
     [("openrouter", "vendor/paid-%s" % letter, "gone") for letter in "abc"],
     [(PAID_REASON + IF_GROQ + PAID_A, IF_GROQ), ("  #\n" + PAID_B + "  #\n" + PAID_C, "")],
     {}),
    ("the comment stuck to a deleted active entry goes with it, and the blank line after it",
     extras(EXTRA_PROSE, second=False), [("groq", "vendor/extra-one", "retired")],
     [(EXTRA_PROSE + EXTRA_ONE + "\n", "")],
     {}),
    ("and a blank line before the comment, with two after the entry, leaves one between what stays, not two",
     extras(EXTRA_PROSE, second=False) + ((EXTRA_ONE + "\n", EXTRA_ONE + "\n\n"),),
     [("groq", "vendor/extra-one", "retired")],
     [(EXTRA_PROSE + EXTRA_ONE + "\n\n", "")],
     {}),
    ("and stays when it names an entry that stays",
     extras("  # Prose about extra-one, a cousin of alpha-groq.\n", second=False),
     [("groq", "vendor/extra-one", "retired")],
     [(EXTRA_ONE, "")],
     {}),
    ("and when it names one by its id",
     extras("  # Prose about extra-one, which is not vendor/alpha.\n", second=False),
     [("groq", "vendor/extra-one", "retired")],
     [(EXTRA_ONE, "")],
     {}),
    ("and stays when an entry that stays follows with no comment of its own, which it may describe too",
     extras(EXTRA_PROSE), [("groq", "vendor/extra-one", "retired")],
     [(EXTRA_ONE, "")],
     {}),
    ("and goes when the entry that follows with no comment goes too",
     extras(EXTRA_PROSE),
     [("groq", "vendor/extra-one", "retired"), ("groq", "vendor/extra-two", "retired")],
     [(EXTRA_PROSE + EXTRA_ONE + "\n" + EXTRA_TWO + "\n", "")],
     {}),
    ("and when a Jinja statement stands between them",
     extras(EXTRA_PROSE) + (("\n" + EXTRA_TWO, IF_GROQ + EXTRA_TWO + ENDIF),),
     [("groq", "vendor/extra-one", "retired"), ("groq", "vendor/extra-two", "retired")],
     [(EXTRA_PROSE + EXTRA_ONE, ""), (EXTRA_TWO, "")],
     {}),
    ("and goes when the one that follows has a comment of its own",
     extras(EXTRA_PROSE) + (("\n" + EXTRA_TWO, "\n  # Prose about extra-two.\n" + EXTRA_TWO),),
     [("groq", "vendor/extra-one", "retired")],
     [(EXTRA_PROSE + EXTRA_ONE + "\n", "")],
     {}),
    ("and stays when a commented-out entry that stays follows it with no comment of its own",
     extras(EXTRA_PROSE, second=False) + ((OPENROUTER_BANNER, commented_entry(
         "extra-three", "openrouter/vendor/extra-three", "OPENROUTER") + "\n" + OPENROUTER_BANNER),),
     [("groq", "vendor/extra-one", "retired")],
     [(EXTRA_ONE, "")],
     {}),
    ("and stays when it holds a drift-ignore line",
     extras(EXTRA_PROSE + DRIFT_IGNORE_LINE, second=False), [("groq", "vendor/extra-one", "retired")],
     [(EXTRA_ONE, "")],
     {}),
    ("and a section banner above it stays, whatever the comment under it does",
     extras(EXTRA_PROSE, second=False, before=EXTRA_HEADING), [("groq", "vendor/extra-one", "retired")],
     [(EXTRA_PROSE + EXTRA_ONE + "\n", "")],
     {}),
)


def edited(text, changes, purpose):
    """"text" with each (old, new) applied once, or None when an "old" is not there exactly once:
    a case that cannot be built is a broken case, not a passing one."""
    for old, new in changes:
        if text.count(old) != 1:
            print("selftest: BROKEN CASE (%s) -- %r is in the template %d times, expected 1"
                  % (purpose, old[:70], text.count(old)))
            return None
        text = text.replace(old, new, 1)
    return text


def is_subsequence(shorter, longer):
    remaining = iter(longer)
    return all(any(line == other for other in remaining) for line in shorter)


def run_apply_cases():
    failures = 0
    for purpose, setup, wanted, changes, refusals in APPLY_CASES:
        text = edited(APPLY_TEMPLATE, setup, purpose)
        expected = edited(text, changes, purpose) if text is not None else None
        if expected is None:
            failures += 1
            continue
        new_text, outcomes = apply_removals(text, wanted)
        got = {(o["provider"], o["id"]): o["reason"][0] for o in outcomes if o["status"] == "refused"}
        applied = sorted((o["provider"], o["id"]) for o in outcomes if o["status"] == "applied")
        should_apply = sorted({(p, i) for p, i, _ in wanted if (p, i) not in refusals})
        before_template, before = read_template(text)
        after_template, after = read_template(new_text)
        why = None
        if new_text != expected:
            why = "the result is not the expected text:\n%s" % "\n".join(difflib.unified_diff(
                expected.splitlines(), new_text.splitlines(), "expected", "got", lineterm="", n=1))
        elif got != refusals:
            why = "refusals %r, expected %r" % (got, refusals)
        elif applied != should_apply:
            why = "applied %r, expected %r" % (applied, should_apply)
        elif (after_template is None) != (before_template is None) or len(after) > len(before):
            why = "the result breaks a rule the original did not: %r" % after
        elif not is_subsequence(new_text.splitlines(), text.splitlines()):
            why = "the result holds a line the original did not"
        elif "\n\n\n" in new_text and "\n\n\n" not in text:
            why = "the result holds a double blank line the original did not"
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))
    return failures + blank_line_oracle_cases()


def blank_line_oracle_cases():
    """real_failure bounds the blank lines a deletion takes at one for each entry, and at two only where the
    deleted range lies between two blank lines of the file: a mutated result that lost one blank line more
    is refused in both shapes, and the genuine result passes."""
    # The miniature file has aliases of its own that "dangling" does not read, and what it finds is not
    # what these cases are about.
    real_dangling = globals()["dangling"]
    globals()["dangling"] = lambda text: set()
    try:
        return blank_line_oracle_shapes()
    finally:
        globals()["dangling"] = real_dangling


def blank_line_oracle_shapes():
    failures = 0
    shapes = (("plain", extras(EXTRA_PROSE, second=False)),
              ("with a double blank line after the entry",
               extras(EXTRA_PROSE, second=False) + ((EXTRA_ONE + "\n", EXTRA_ONE + "\n\n"),)))
    for name, setup in shapes:
        text = edited(APPLY_TEMPLATE, setup, name)
        template, _ = read_template(text) if text is not None else (None, None)
        layout = read_layout(text, template)[0] if template else None
        if layout is None:
            print("selftest: FAILED (blank line oracle, %s) -- the case cannot be built" % name)
            failures += 1
            continue
        keys = {("groq", "vendor/extra-one")}
        new_text, outcomes = apply_removals(text, [("groq", "vendor/extra-one", "retired")])
        known = set()
        genuine = real_failure(text, keys, new_text, outcomes, layout, known)
        spots = [match.start() for match in re.finditer(r"\n\n(?=  - model_name: gamma-groq)", new_text)]
        mutated = new_text[:spots[0]] + new_text[spots[0] + 1:] if spots else None
        refused = mutated is not None and real_failure(text, keys, mutated, outcomes, layout, known)
        if genuine is None and refused and "blank lines went" in refused:
            print("selftest: ok -- the blank line oracle takes the genuine deletion and refuses one more blank line, %s" % name)
        else:
            failures += 1
            print("selftest: FAILED (blank line oracle, %s) -- genuine %r, mutated %r" % (name, genuine, refused))
    return failures


# A template with a "head" table, as the real one has: two routers, four providers, a cascade that
# starts on one provider and puts another's models twice, and two models that answer whatever the keys.
# Each cascade is written head first and rendered without its head, through the filter the real one
# wraps it in.
HEAD_TEMPLATE = """\
{% set has = {
  'Gemini': Artificial_Intelligence_LiteLLM_Gemini_API_key is string and Artificial_Intelligence_LiteLLM_Gemini_API_key | length > 0,
  'Mistral': Artificial_Intelligence_LiteLLM_Mistral_API_key is string and Artificial_Intelligence_LiteLLM_Mistral_API_key | length > 0,
  'Groq': Artificial_Intelligence_LiteLLM_Groq_API_key is string and Artificial_Intelligence_LiteLLM_Groq_API_key | length > 0,
  'OpenRouter': Artificial_Intelligence_LiteLLM_OpenRouter_API_key is string and Artificial_Intelligence_LiteLLM_OpenRouter_API_key | length > 0
} %}
{% set head = {
  'router': 'gem-one' if has.Gemini else 'free-one' if has.OpenRouter else 'large' if has.Mistral else 'local-a',
  'lite': 'gem-lite' if has.Gemini else 'small' if has.Mistral else false
} %}
model_list:
{% if has.Gemini %}
  - model_name: gem-one
    litellm_params:
      model: gemini/gemini-9-one
      api_key: "os.environ/GEMINI_API_KEY_SELFTEST"

  - model_name: gem-lite
    litellm_params:
      model: gemini/gemini-9-lite
      api_key: "os.environ/GEMINI_API_KEY_SELFTEST"

{% endif %}
{% if has.OpenRouter %}
  - model_name: free-one
    litellm_params:
      model: openrouter/vendor/one:free
      api_key: "os.environ/OPENROUTER_API_KEY_SELFTEST"

  - model_name: free-two
    litellm_params:
      model: openrouter/vendor/two:free
      api_key: "os.environ/OPENROUTER_API_KEY_SELFTEST"

{% endif %}
{% if has.Mistral %}
  - model_name: large
    litellm_params:
      model: mistral/vendor/large
      api_key: "os.environ/MISTRAL_API_KEY_SELFTEST"

  - model_name: small
    litellm_params:
      model: mistral/vendor/small
      api_key: "os.environ/MISTRAL_API_KEY_SELFTEST"

{% endif %}
  - model_name: local-a
    litellm_params:
      model: groq/vendor/local-a
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

  - model_name: local-b
    litellm_params:
      model: openai/auto/local-b
      api_base: "http://stand-in.invalid/v1"
      api_key: "stand-in"

router_settings:
  fallbacks:
{% if head['router'] %}
{% filter replace('    - router:\\n        - ' ~ head['router'] ~ '\\n', '    - router: []\\n') | replace(': []\\n        - ', ':\\n        - ') %}
    - router:
{% if has.Gemini %}
        - gem-one
{% endif %}
{% if has.OpenRouter %}
        - free-one
{% endif %}
{% if has.Mistral %}
        - large
{% endif %}
{% if has.OpenRouter %}
        - free-two
{% endif %}
        - local-a
        - local-b
{% endfilter %}
{% endif %}
{% if head['lite'] %}
{% filter replace('    - lite:\\n        - ' ~ head['lite'] ~ '\\n', '    - lite: []\\n') | replace(': []\\n        - ', ':\\n        - ') %}
    - lite:
{% if has.Gemini %}
        - gem-lite
{% endif %}
{% if has.Mistral %}
        - small
{% endif %}
{% endfilter %}
{% endif %}
  model_group_alias:
{% if head['router'] %}
    "router": "{{ head['router'] }}"
{% endif %}
{% if head['lite'] %}
    "lite": "{{ head['lite'] }}"
{% endif %}
"""

HEAD_ROW_ROUTER = ("  'router': 'gem-one' if has.Gemini else 'free-one' if has.OpenRouter else "
                   "'large' if has.Mistral else 'local-a',\n")


def head_entry(name, model, key):
    return ('  - model_name: %s\n    litellm_params:\n      model: %s\n      api_key: "os.environ/%s_API_KEY_SELFTEST"\n\n'
            % (name, model, key))


def head_row(*terms, default="local-a"):
    chain = "".join("'%s' if has.%s else " % term for term in terms)
    return "  'router': %s%s,\n" % (chain, "'%s'" % default if default else "false")


GEM_ONE = ('  - model_name: gem-one\n    litellm_params:\n      model: gemini/gemini-9-one\n'
           '      api_key: "os.environ/GEMINI_API_KEY_SELFTEST"\n\n')
FREE_ONE = head_entry("free-one", "openrouter/vendor/one:free", "OPENROUTER")
FREE_TWO = head_entry("free-two", "openrouter/vendor/two:free", "OPENROUTER")
LARGE = head_entry("large", "mistral/vendor/large", "MISTRAL")
LOCAL_A = ('  - model_name: local-a\n    litellm_params:\n      model: groq/vendor/local-a\n'
           '      api_key: "os.environ/GROQ_API_KEY_SELFTEST"\n\n')

# (what the case proves, a change made to HEAD_TEMPLATE first, the (provider, id, kind) deletions
# asked for, the changes the result must show against the changed template, and the refusals
# expected as {(provider, id): code}).
HEAD_CASES = (
    ("a model no row of the table names goes as it would anywhere, and the table is left as it is",
     (), [("openrouter", "vendor/two:free", "retired")],
     [(FREE_TWO, ""), ("{% if has.OpenRouter %}\n        - free-two\n{% endif %}\n",
                       "{% if has.OpenRouter %}\n{% endif %}\n")], {}),
    ("the first model of a provider goes, and the provider falls behind another in the row, the "
     "cascade having its next model after theirs",
     (), [("openrouter", "vendor/one:free", "retired")],
     [(FREE_ONE, ""), ("        - free-one\n", ""),
      (HEAD_ROW_ROUTER, head_row(("gem-one", "Gemini"), ("large", "Mistral"), ("free-two", "OpenRouter")))],
     {}),
    ("a provider with no other model in the cascade leaves the row",
     (), [("mistral", "vendor/large", "retired")],
     [(LARGE, ""), ("        - large\n", ""),
      (HEAD_ROW_ROUTER, head_row(("gem-one", "Gemini"), ("free-one", "OpenRouter")))],
     {}),
    ("the model that answers whatever the keys goes, and the next one takes its place at the end of "
     "the row",
     (), [("groq", "vendor/local-a", "retired")],
     [(LOCAL_A, ""), ("        - local-a\n", ""),
      (HEAD_ROW_ROUTER, head_row(("gem-one", "Gemini"), ("free-one", "OpenRouter"), ("large", "Mistral"),
                                 default="local-b"))],
     {}),
    ("the head of the file rendered with every key goes: the alias moves to the next member and the template "
     "takes that one out of the cascade it renders",
     (), [("gemini", "gemini-9-one", "retired")],
     [(GEM_ONE, ""), ("{% if has.Gemini %}\n        - gem-one\n{% endif %}\n", "{% if has.Gemini %}\n{% endif %}\n"),
      (HEAD_ROW_ROUTER, head_row(("free-one", "OpenRouter"), ("large", "Mistral")))],
     {}),
    ("two deletions together write the row once, from what both leave",
     (), [("openrouter", "vendor/one:free", "retired"), ("mistral", "vendor/large", "retired")],
     [(FREE_ONE, ""), ("        - free-one\n", ""), (LARGE, ""), ("        - large\n", ""),
      (HEAD_ROW_ROUTER, head_row(("gem-one", "Gemini"), ("free-two", "OpenRouter")))],
     {}),
    ("a name the table shares with another Jinja statement is still out of reach",
     (("model_list:\n", "{% set pinned = 'free-one' %}\nmodel_list:\n"),),
     [("openrouter", "vendor/one:free", "retired")], [],
     {("openrouter", "vendor/one:free"): "stray"}),
    ("a row that is not what its cascade gives is not trusted, so its models stay out of reach",
     ((HEAD_ROW_ROUTER, head_row(("gem-one", "Gemini"), ("large", "Mistral"), ("free-one", "OpenRouter"))),),
     [("openrouter", "vendor/one:free", "retired")], [],
     {("openrouter", "vendor/one:free"): "stray"}),
    ("a table with a row this tool cannot read is not touched at all",
     (("  'lite': 'gem-lite' if has.Gemini else 'small' if has.Mistral else false\n",
       "  'lite': ('gem-lite' if has.Gemini else false)\n"),),
     [("openrouter", "vendor/one:free", "retired")], [],
     {("openrouter", "vendor/one:free"): "stray"}),
)


def run_head_cases():
    failures = 0
    for purpose, setup, wanted, changes, refusals in HEAD_CASES:
        text = edited(HEAD_TEMPLATE, setup, purpose)
        expected = edited(text, changes, purpose) if text is not None else None
        if expected is None:
            failures += 1
            continue
        new_text, outcomes = apply_removals(text, wanted)
        got = {(o["provider"], o["id"]): o["reason"][0] for o in outcomes if o["status"] == "refused"}
        why = None
        if new_text != expected:
            why = "the result is not the expected text:\n%s" % "\n".join(difflib.unified_diff(
                expected.splitlines(), new_text.splitlines(), "expected", "got", lineterm="", n=1))
        elif got != refusals:
            why = "refusals %r, expected %r" % (got, refusals)
        elif not refusals:
            before, after = changed_heads(text, new_text), None
            for given, document in keyset_documents(new_text):
                if not isinstance(document, dict):
                    why = "the result does not render when only %s given" % given_text(given)
                elif alias_drift(document):
                    why = "an alias calls a model its cascade holds too when only %s given" % given_text(given)
                if why:
                    break
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    # A row that is not written again leaves an alias on a model that is gone: the result is read back
    # against the cascades, and the deletion is refused, not made.
    purpose = "a deletion whose row is not written again is refused, for the alias it leaves behind"
    real = rewrite_heads
    try:
        vars(drift)["rewrite_heads"] = lambda text, trusted: (text, [])
        new_text, outcomes = apply_removals(HEAD_TEMPLATE, [("openrouter", "vendor/one:free", "retired")])
    finally:
        vars(drift)["rewrite_heads"] = real
    reason = outcomes[0]["reason"] or ("", "")
    if (new_text == HEAD_TEMPLATE and outcomes[0]["status"] == "refused" and reason[0] == "verification"
            and "the alias router points at free-one" in reason[1]):
        print("selftest: ok -- %s" % purpose)
    else:
        failures += 1
        print("selftest: FAILED (%s) -- got %r" % (purpose, (outcomes[0]["status"], reason)))

    # What the pull request and the commit say about the rows.
    purpose = "the pull request lists the rows written again, and says it will not merge itself"
    heads = changed_heads(HEAD_TEMPLATE, apply_removals(
        HEAD_TEMPLATE, [("openrouter", "vendor/one:free", "retired")])[0])
    result = {"date": "2026-01-01", "removals": {"heads": heads}, "providers": [{
        "name": "openrouter", "status": "read", "findings": [{
            "kind": "retired", "id": "vendor/one:free", "removal": {
                "status": "applied", "entries": [{"name": "free-one", "state": "active"}],
                "slots": [], "prose": [], "review": []}}]}]}
    body, message = render_pr_body(result), " ".join(render_commit_message(result).split())
    if (len(heads) == 1 and heads[0][0] == "router" and "## Table `head` réécrite" in body
            and "ne se fusionne pas seule" in body and "-  'router': " in body and "+  'router': " in body
            and "The head table of the template repeats the order of the cascades" in message):
        print("selftest: ok -- %s" % purpose)
    else:
        failures += 1
        print("selftest: FAILED (%s) -- heads %r" % (purpose, heads))
    return failures


# The ranking source, played on canned answers in the shape its API reference documents (no key of
# Artificial Analysis was available: the shape is the documented one, not a recorded answer).
RANKING_TEMPLATE = """\
credential_list:
  - credential_name: gemini-selftest
    credential_info: {}
    credential_values:
      api_key: "os.environ/GEMINI_API_KEY_SELFTEST"
  - credential_name: groq-selftest
    credential_info: {}
    credential_values:
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"
  - credential_name: openrouter-selftest
    credential_info: {}
    credential_values:
      api_key: "os.environ/OPENROUTER_API_KEY_SELFTEST"
model_list:
  - model_name: gem-top
    litellm_params:
      model: gemini/gem-top-model
      litellm_credential_name: "gemini-selftest"

  - model_name: groq-mid
    litellm_params:
      model: groq/vendor/groq-mid-model
      litellm_credential_name: "groq-selftest"

  - model_name: free-low
    litellm_params:
      model: openrouter/vendor/free-low-model:free
      litellm_credential_name: "openrouter-selftest"

router_settings:
  fallbacks:
    - flash:
        - gem-top
        - groq-mid
        - free-low
    - code:
        - gem-top
        - groq-mid
    - flash-lite:
        - free-low
        - groq-mid
    - pro:
        - free-low
  model_group_alias:
    "flash": "gem-top"
    "code": "gem-top"
    "flash-lite": "free-low"
    "pro": "free-low"
"""


def ranking_model(slug, name, intelligence=None, coding=None, speed=None, price=None, creator="Vendor"):
    return {"id": "aa-" + slug, "name": name, "slug": slug,
            "model_creator": {"id": "c-1", "name": creator, "slug": squash(creator)},
            "evaluations": {"artificial_analysis_intelligence_index": intelligence,
                            "artificial_analysis_coding_index": coding,
                            "artificial_analysis_agentic_index": 1.0},
            "pricing": {"price_1m_input_tokens": price, "price_1m_output_tokens": price,
                        "price_1m_cache_hit_tokens": None, "price_1m_cache_write_tokens": None},
            "performance": {"median_output_tokens_per_second": None,
                            "median_time_to_first_token_seconds": None},
            "performance_v3": {"mean_output_tokens_per_second": speed,
                               "mean_time_to_first_token_seconds": 1.2,
                               "mean_time_to_first_answer_token_seconds": 1.2}}


RANKING_KEYS = dict(SELFTEST_KEYS, MODEL_DRIFT_ARTIFICIAL_ANALYSIS_API_KEY="selftest-artificial-analysis-key-SECRET")


def ranking_page(*aa_models, number=1, more=False):
    """One page of the free endpoint's answer, with its documented pagination block."""
    return {"tier": "free", "intelligence_index_version": 4.0,
            "pagination": {"page": number, "page_size": 200, "total_pages": number + more, "has_more": more},
            "data": list(aa_models)}


def ranking_answers(*aa_models, openrouter_extra=()):
    """Catalogues that list exactly what RANKING_TEMPLATE holds, plus the NEW OpenRouter models given
    as (id, label), and the ranking source's answer made of "aa_models"."""
    answers = answers_listing(RANKING_TEMPLATE)
    for identifier, label in openrouter_extra:
        model = openrouter_model(identifier)
        model["name"] = label
        answers["openrouter"]["data"].append(model)
    answers["rankings"] = ranking_page(*aa_models)
    return answers


def ranking_run(environment, answers):
    calls = []
    result = run_online(RANKING_TEMPLATE, environment, canned_opener(answers, calls), "2026-01-01")
    return result, calls, render_text(result, "selftest"), render_summary(result, "selftest")


def run_ranking_cases():
    failures = 0
    top = ranking_model("gem-top-model", "Gem Top Model", 70, 60, 100, 2.0)
    mid = ranking_model("groq-mid-model", "Groq Mid Model", 50, 45, 300, 0.5)
    low = ranking_model("free-low-model", "Free Low Model", 30, 20, 200, 0.0)
    fresh = ranking_model("fresh-model", "Fresh Model @bob <img src=x> | `x` ::error::", 55, 70, 250, 1.5)
    shiny = ranking_model("another-slug", "Shiny Name", 20, 10, 50, None)
    twins = [ranking_model("twin-model", "Twin One", 10), ranking_model("twin-model", "Twin Two", 20)]
    extra = [("vendor/fresh-model:free", "Vendor: Fresh Model (free)"),
             ("vendor/named-thing:free", "Vendor: Shiny Name (free)"),
             ("vendor/mystery-thing:free", "Vendor: Mystery"),
             ("vendor/twin-model:free", "Vendor: Twin")]
    base = ranking_answers(top, mid, low, fresh, shiny, *twins, openrouter_extra=extra)

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    # No key: said, never called, and nothing else about the run changes.
    result, calls, report, body = ranking_run(SELFTEST_KEYS, base)
    judged("without its key the ranking source is not covered, never called, and the run is the same",
           first_wrong(
               (not any(url.startswith(RANKING_URL) for url, _ in calls), "the ranking source was called without a key"),
               ("rankings    not covered (no key): MODEL_DRIFT_ARTIFICIAL_ANALYSIS_API_KEY is unset" in report,
                "the report does not say the key is missing"),
               ("| Artificial Analysis (classements) | non couvert (pas de clé : secret "
                "`MODEL_DRIFT_ARTIFICIAL_ANALYSIS_API_KEY`) |" in body, "the coverage table does not say it"),
               ("## Classement des nouveaux modèles" not in body, "a table was written without figures"),
               (result["ranked"] == [], "rows were built from a source that was not read"),
               (exit_status(result) == 1 and is_complete(result), "the exit status or the coverage moved")))

    # A key: the figures, the matching said to be a guess, the places, the source named.
    result, calls, report, body = ranking_run(RANKING_KEYS, base)
    sent = [headers for url, headers in calls if url.startswith(RANKING_URL)]
    section = body.split("## Classement des nouveaux modèles")[1].split("\n## ")[0] if "## Classement des nouveaux modèles" in body else ""
    judged("with its key the NEW models get their figures, a guessed matching, a place per router and the source",
           first_wrong(
               (len(sent) == 1 and sent[0].get("x-api-key") == RANKING_KEYS["MODEL_DRIFT_ARTIFICIAL_ANALYSIS_API_KEY"],
                "the key was not sent once in x-api-key"),
               (not any("SECRET" in url for url, _ in calls), "a key was put in a URL"),
               ([url for url, _ in calls if url.startswith("https://artificialanalysis.ai/")]
                == ["https://artificialanalysis.ai/api/v2/language/models/free?page=1"],
                "the free endpoint was not asked for its first page, once"),
               ("<https://artificialanalysis.ai/>" in section and "Terms of Use" in section, "the source is not named"),
               ("| `openrouter/vendor/fresh-model:free` | Fresh Model" in section and "par l'identifiant : à vérifier" in section
                and "| 55.0 | 70.0 | 250.0 | 1.5 |" in section, "the matched row is wrong: %s" % section[:900]),
               ("par le nom : à vérifier" in section and "Shiny Name" in section, "the match by name is missing"),
               ("| `openrouter/vendor/mystery-thing:free` | inconnu de la source |" in section, "an unknown model is not said unknown"),
               ("| `openrouter/vendor/twin-model:free` | plusieurs entrées portent ce nom, aucune retenue |" in section,
                "an ambiguous model was matched"),
               ("`flash` : avant `groq-mid`" in section, "flash is not placed before groq-mid"),
               ("`code` : avant `gem-top`" in section, "code is not placed before gem-top"),
               ("`flash-lite` : avant `free-low`" in section, "flash-lite is not placed before free-low"),
               ("jamais une décision" in section, "the table does not say it is not a decision"),
               (exit_status(result) == 1 and is_complete(result), "the exit status or the coverage moved"),
               ("rankings    read, 7 model(s), 2 of the 4 NEW chat model(s) matched" in report, "the report does not count: %s" % report)))
    judged("no key, no echoed key and no markup of the ranking source's text reaches the output",
           first_wrong(
               ("SECRET" not in report and "SECRET" not in body, "a key reached the output"),
               (hostile_lines(report, body) is None, str(hostile_lines(report, body))),
               ("@bob" not in body and "<img" not in body and "::error" not in body and "`x`" not in body,
                "the source's text carried markup into the summary")))

    # A model that ranks below every member goes last; a router with no ranked member gets no place.
    # It is as fast as the members (250 tokens/s against 100, 300 and 200), so speed leaves it eligible.
    low_answers = ranking_answers(top, mid, low, ranking_model("fresh-model", "Fresh Model", 5, 5, 250),
                                  openrouter_extra=[extra[0]])
    result, calls, report, body = ranking_run(RANKING_KEYS, low_answers)
    section = body.split("## Classement des nouveaux modèles")[1] if "## Classement des nouveaux modèles" in body else ""
    judged("a model below every ranked member goes after the last of them, and a router without a ranked member is left out",
           first_wrong(("`flash` : après `free-low`, le dernier classé" in section, "flash is not placed last: %s" % section[-600:]),
                       ("`code-agent` :" not in section, "code-agent has no cascade here and was placed")))

    # A member the ranking does not know is left out of the count, and the count is said.
    partial = ranking_answers(top, mid, fresh, openrouter_extra=[extra[0]])
    result, calls, report, body = ranking_run(RANKING_KEYS, partial)
    section = body.split("## Classement des nouveaux modèles")[1] if "## Classement des nouveaux modèles" in body else ""
    judged("a cascade member the ranking does not know is not counted among the ranked ones",
           first_wrong(("`flash` : avant `groq-mid` (indice d'intelligence : 50.0 contre 55.0 pour ce modèle), "
                        "2 membre(s) classé(s) sur 3" in section, "the count is wrong: %s" % section[-700:]),
                       ("`pro` :" not in section, "pro has no ranked member and was placed")))

    # Speed decides a model's eligibility for flash and flash-lite, on the speeds of the cascade's own
    # members (flash: 100, 300, 200; flash-lite: 200, 300). Shaped on the real run's figures -- a model
    # of high intelligence and 81.5 tokens/s proposed ahead of the fast ones, and 0.0 read as a speed --
    # since no recorded answer of the API was available.
    def place_block(body, identifier):
        section = body.split("Places suggérées, routeur par routeur :")[1] if "Places suggérées" in body else ""
        head = "- `%s`" % identifier
        return section.split(head, 1)[1].split("\n- `")[0].split("\n\n")[0] if head in section else ""

    def speed_run(members, *candidates):
        extras = [("vendor/%s:free" % model["slug"], "Vendor: %s (free)" % model["name"]) for model in candidates]
        result, calls, report, body = ranking_run(
            RANKING_KEYS, ranking_answers(*members, *candidates, openrouter_extra=extras))
        return {model["slug"]: place_block(body, "openrouter/vendor/%s:free" % model["slug"])
                for model in candidates}, body

    def row_of(body, slug):
        return next((line for line in body.splitlines() if line.startswith("| `openrouter/vendor/%s:free`" % slug)), "")

    slow = ranking_model("slow-model", "Slow Model", 90, 80, 50, 1.0)
    blocks, body = speed_run((top, mid, low), slow)
    block = blocks["slow-model"]
    judged("a model slower than the slowest member of flash and flash-lite gets no place there, and keeps its place in pro and code",
           first_wrong(
               ("`flash` : pas suggéré, plus lent que la liste (50.0 jetons par seconde contre 100.0 pour `gem-top`" in block,
                "flash does not refuse it: %s" % block),
               ("`flash-lite` : pas suggéré, plus lent que la liste (50.0 jetons par seconde contre 200.0 pour `free-low`" in block,
                "flash-lite does not refuse it: %s" % block),
               ("`flash` : avant" not in block and "`flash` : après" not in block
                and "`flash-lite` : avant" not in block and "`flash-lite` : après" not in block,
                "a slow model was placed in flash or flash-lite: %s" % block),
               ("`pro` : avant `free-low`" in block and "`code` : avant `gem-top`" in block,
                "pro or code lost its place to the speed rule: %s" % block),
               ("un modèle plus lent que le plus lent de ces membres n'a pas de place suggérée" in body
                and "« Gemini 4 Argon (High) »" in body,
                "the section does not say what is now filtered and what is still not judged")))

    edge_flash = ranking_model("edge-flash", "Edge Flash", 90, 80, 100, 1.0)
    edge_lite = ranking_model("edge-lite", "Edge Lite", 90, 80, 200, 1.0)
    blocks, body = speed_run((top, mid, low), edge_flash, edge_lite)
    judged("a model exactly as fast as the slowest member is eligible, one slower by a hair is not",
           first_wrong(
               ("`flash` : avant `gem-top`" in blocks["edge-flash"], "100 against 100 was refused in flash: %s" % blocks["edge-flash"]),
               ("`flash-lite` : pas suggéré" in blocks["edge-flash"], "100 against 200 was placed in flash-lite: %s" % blocks["edge-flash"]),
               ("`flash` : avant `gem-top`" in blocks["edge-lite"], "200 was refused in flash: %s" % blocks["edge-lite"]),
               ("`flash-lite` : après `groq-mid`, le dernier classé" in blocks["edge-lite"],
                "200 against 200 was refused in flash-lite: %s" % blocks["edge-lite"])))

    unknown = ranking_model("unknown-speed", "Unknown Speed", 90, 80, None, 1.0)
    zero = ranking_model("zero-speed", "Zero Speed", 91, 80, 0.0, 1.0)
    blocks, body = speed_run((top, mid, low), unknown, zero)
    judged("a model with no speed, or a speed of 0.0, is said not evaluated in flash and flash-lite, shown with a dash",
           first_wrong(
               *[(f"`{router}` : pas évalué : vitesse inconnue pour ce modèle" in blocks[slug],
                  "%s is not said unevaluated in %s: %s" % (slug, router, blocks[slug]))
                 for slug in ("unknown-speed", "zero-speed") for router in ("flash", "flash-lite")],
               ("| 91.0 | 80.0 | — | 1.0 |" in row_of(body, "zero-speed"), "0.0 was shown as a speed: %s" % row_of(body, "zero-speed")),
               ("`pro` : avant `free-low`" in blocks["zero-speed"], "pro lost its place: %s" % blocks["zero-speed"])))

    blind = (ranking_model("gem-top-model", "Gem Top Model", 70, 60, None, 2.0),
             ranking_model("groq-mid-model", "Groq Mid Model", 50, 45, 0.0, 0.5),
             ranking_model("free-low-model", "Free Low Model", 30, 20, None, 0.0))
    quick = ranking_model("quick-model", "Quick Model", 90, 80, 250, 1.0)
    blocks, body = speed_run(blind, quick)
    judged("a model is not evaluated when no member of the cascade has a usable speed, and pro and code are unaffected",
           first_wrong(
               *[(f"`{router}` : pas évalué : vitesse inconnue pour tous les membres de la liste" in blocks["quick-model"],
                  "%s does not say that no member has a speed: %s" % (router, blocks["quick-model"]))
                 for router in ("flash", "flash-lite")],
               ("`pro` : avant `free-low`" in blocks["quick-model"] and "`code` : avant `gem-top`" in blocks["quick-model"],
                "pro or code lost its place: %s" % blocks["quick-model"])))

    zeroed = ranking_model("free-low-model", "Free Low Model", 30, 20, 0.0, 0.0)
    blocks, body = speed_run((top, mid, zeroed), slow)
    judged("a member whose speed is 0.0 is not counted as the slowest, flash and flash-lite compare with the next one",
           first_wrong(
               ("`flash` : pas suggéré, plus lent que la liste (50.0 jetons par seconde contre 100.0 pour `gem-top`" in blocks["slow-model"],
                "flash compared with the wrong member: %s" % blocks["slow-model"]),
               ("`flash-lite` : pas suggéré, plus lent que la liste (50.0 jetons par seconde contre 300.0 pour `groq-mid`" in blocks["slow-model"],
                "flash-lite compared with the wrong member: %s" % blocks["slow-model"])))

    unscored = ranking_model("gem-top-model", "Gem Top Model", None, 60, 100, 2.0)
    medium = ranking_model("medium-model", "Medium Model", 90, 80, 150, 1.0)
    blocks, body = speed_run((unscored, mid, low), medium)
    judged("a member with a speed but no intelligence still sets the speed flash is held to",
           first_wrong(("`flash` : avant `groq-mid`" in blocks["medium-model"],
                        "the speed of a member the intelligence does not know was left out: %s" % blocks["medium-model"])))

    models = read_ranking_models({"data": [ranking_model("zero-model", "Zero Model", 1, None, 0.0),
                                           ranking_model("negative-model", "Negative Model", 1, None, -5),
                                           ranking_model("real-model", "Real Model", 1, None, 12.5)]})
    judged("a speed of zero or less is none, and a positive one is kept as published",
           first_wrong(([model["speed"] for model in models] == [None, None, 12.5],
                        "the speeds read are %r" % [model["speed"] for model in models])))

    # Pages: every page is asked for and read, in order, with the key, up to the one that says it is the last.
    whole = ranking_run(RANKING_KEYS, base)
    paged = dict(base, rankings=[ranking_page(top, mid, low, more=True),
                                 ranking_page(fresh, shiny, *twins, number=2)])
    result, calls, report, body = ranking_run(RANKING_KEYS, paged)
    asked = [(url, headers) for url, headers in calls if url.startswith(RANKING_URL)]
    judged("two pages of the ranking source are both read, in order, and give what one page holding them all gives",
           first_wrong(
               ([url for url, _ in asked] == [RANKING_URL + "?page=1", RANKING_URL + "?page=2"],
                "the pages asked for are %r" % [url for url, _ in asked]),
               (all(headers.get("x-api-key") == RANKING_KEYS["MODEL_DRIFT_ARTIFICIAL_ANALYSIS_API_KEY"]
                    for _, headers in asked), "a page was asked for without the key"),
               (result["rankings"]["status"] == "read" and len(result["rankings"]["models"]) == 7,
                "the models read are %r" % (result["rankings"],)),
               (body == whole[3] and report == whole[2], "the output differs from a single page's")))

    # The shape of the free tier: the speed under "performance_v3" (a top-level one is the retired
    # shape's, and the retired "performance" block is not read either), the blended price made of the
    # two published ones.
    legacy = ranking_model("legacy-model", "Legacy Model", 1, None, None, 1.0)
    legacy["median_output_tokens_per_second"] = 99.0
    retired = ranking_model("retired-model", "Retired Model", 1, None, None, 1.0)
    retired["performance"]["median_output_tokens_per_second"] = 77.0
    unmeasured = ranking_model("unmeasured-model", "Unmeasured Model", 1, None, None, 1.0)
    unmeasured["performance"]["median_output_tokens_per_second"] = 66.0
    unmeasured["performance_v3"] = None
    half_priced = ranking_model("half-model", "Half Model", 1, None, 10.0, 1.0)
    half_priced["pricing"]["price_1m_output_tokens"] = None
    blend = ranking_model("blend-model", "Blend Model", 1, None, 10.0, 1.0)
    blend["pricing"].update(price_1m_input_tokens=1.0, price_1m_output_tokens=5.0)
    shaped = ranking_model("shaped-model", "Shaped Model", 1, 2, 10.0, 1.0)
    shaped["performance_v3"], shaped["pricing"], shaped["evaluations"] = "fast", [], None
    models = {model["name"]: model for model in read_ranking_models(
        {"data": [legacy, retired, unmeasured, half_priced, blend, shaped,
                  ranking_model("fast-model", "Fast Model", 1, None, 42.5, 1.0)]})}
    judged("the speed is read from performance_v3, the blended price from the input and output prices, and a field of the wrong shape is none",
           first_wrong(
               (models["Fast Model"]["speed"] == 42.5, "the speed under performance_v3 was not read: %r" % models["Fast Model"]),
               (models["Legacy Model"]["speed"] is None, "a top-level speed was read"),
               (models["Retired Model"]["speed"] is None, "the retired performance block was read"),
               (models["Unmeasured Model"]["speed"] is None,
                "a model with no performance_v3 fell back on the retired block"),
               (models["Blend Model"]["price"] == 2.0, "the blend is %r, not 2.0" % models["Blend Model"]["price"]),
               (models["Half Model"]["price"] is None, "a price missing its output side was blended"),
               (all(models["Shaped Model"][key] is None for key in ("speed", "price", "intelligence", "coding")),
                "a field of the wrong shape gave a figure: %r" % models["Shaped Model"])))

    # Only an explicit true asks for another page: any other pagination block is the last page.
    for pagination in ({"has_more": "false"}, {"has_more": 1}, {"page": 1}, "more", ["has_more"], None):
        odd = dict(ranking_page(top), pagination=pagination)
        result, calls, report, body = ranking_run(RANKING_KEYS, dict(base, rankings=odd))
        judged("a pagination block of %r is the last page" % (pagination,), first_wrong(
            (len([url for url, _ in calls if url.startswith(RANKING_URL)]) == 1, "another page was asked for"),
            (result["rankings"]["status"] == "read" and len(result["rankings"]["models"]) == 1,
             "got %r" % (result["rankings"],))))

    # A source that never says it is done: stopped at MAX_PAGES and reported, not read in part.
    result, calls, report, body = ranking_run(RANKING_KEYS, dict(base, rankings=ranking_page(top, more=True)))
    judged("a page loop that never ends stops at MAX_PAGES and is reported, with nothing of what it read",
           first_wrong(
               (len([url for url, _ in calls if url.startswith(RANKING_URL)]) == MAX_PAGES,
                "the source was asked %d times" % len([url for url, _ in calls if url.startswith(RANKING_URL)])),
               (result["rankings"]["status"] == "error" and "still has pages after %d" % MAX_PAGES in result["rankings"]["error"],
                "got %r" % (result["rankings"],)),
               (result["rankings"]["models"] == [] and result["ranked"] == [], "a partial read was used"),
               ("rankings    ERROR, not read: " in report and "## Classements non lus" in body, "the failure is not reported"),
               (exit_status(result) == 1 and is_complete(result), "the failure moved the exit status or the coverage")))

    # A page that fails or is shaped wrongly after a good one fails the whole read.
    for purpose, pages, wanted in (
            ("a second page that answers 410 is reported as its status, and the first page's models are not kept",
             [ranking_page(top, more=True), urllib.error.HTTPError("https://selftest.invalid/", 410, "Gone", None, io.BytesIO(b""))],
             "HTTP 410"),
            ("a second page that holds no data list is reported, and the first page's models are not kept",
             [ranking_page(top, more=True), [top]], 'the answer holds no "data" list')):
        result, calls, report, body = ranking_run(RANKING_KEYS, dict(base, rankings=pages))
        judged(purpose, first_wrong(
            (result["rankings"]["status"] == "error" and wanted in result["rankings"]["error"], "got %r" % (result["rankings"],)),
            (result["rankings"]["models"] == [] and result["ranked"] == [], "models of the first page were kept"),
            (exit_status(result) == 1 and is_complete(result), "the failure moved the exit status or the coverage")))

    # Errors: reported, scrubbed, and never an error of the run.
    for purpose, answer, wanted in (
            ("a 401 whose body echoes the key is reported as its status, the key is gone, and the run goes on",
             leaky_401("artificial-analysis"), "HTTP 401"),
            ("a network error whose reason carries the key is reported with the key scrubbed",
             urllib.error.URLError("tunnel refused for selftest-artificial-analysis-key-SECRET"),
             "network error: tunnel refused for ***"),
            ("a 410, the status of the retired endpoint, is reported as its status",
             urllib.error.HTTPError("https://selftest.invalid/", 410, "Gone", None, io.BytesIO(b"")), "HTTP 410"),
            ("an answer that is a list and not an object is reported",
             [[]], 'the answer holds no "data" list'),
            ("an answer that is not JSON is reported",
             b"<html>maintenance</html>", "the answer is not JSON"),
            ("an answer without its data list is reported",
             {"status": 200, "data": "nope"}, 'the answer holds no "data" list')):
        answers = dict(base, rankings=answer)
        result, calls, report, body = ranking_run(RANKING_KEYS, answers)
        judged(purpose, first_wrong(
            (result["rankings"]["status"] == "error" and wanted in result["rankings"]["error"], "got %r" % (result["rankings"],)),
            ("rankings    ERROR, not read: " + wanted in report, "the report does not carry it"),
            ("## Classements non lus" in body and "Rien d'autre n'en dépend" in body, "the summary does not say it"),
            ("## Classement des nouveaux modèles" not in body, "a table was written without figures"),
            (result["ranked"] == [], "rows were built from a source that was not read"),
            ("SECRET" not in report and "SECRET" not in body, "a key reached the output"),
            (exit_status(result) == 1 and is_complete(result), "the error moved the exit status or the coverage")))

    # Many NEW models: the table and the places stay bounded, matched rows first, and the rest is said.
    crowd = [("vendor/crowd-%03d:free" % number, "Vendor: Crowd %03d (free)" % number) for number in range(80)]
    crowd_models = [ranking_model("crowd-%03d" % number, "Crowd %03d" % number, 40 + number % 20,
                                  30 + number % 20, 100 + number, 1.0)
                    for number in range(0, 80, 2)]
    result, calls, report, body = ranking_run(RANKING_KEYS, ranking_answers(
        top, mid, low, *crowd_models, openrouter_extra=crowd))
    section = body.split("## Classement des nouveaux modèles")[1].split("\n## ")[0] if "## Classement des nouveaux modèles" in body else ""
    judged("eighty NEW models stay within the section's bounds, matched first, and the rest is counted",
           first_wrong((section.count("\n| `openrouter/") == RANKING_LISTED, "the table holds %d rows" % section.count("\n| `openrouter/")),
                       ("inconnu de la source" not in section, "an unmatched row came before a matched one"),
                       ("… et 55 autre(s) nouveau(x) modèle(s) sans chiffres ici" in section, "the rest was not counted"),
                       (len(body) <= drift.BODY_LIMIT, "the body is %d characters long, past the %d a body may hold"
                        % (len(body), drift.BODY_LIMIT))))

    # Figures that are not figures are none, and the matching takes the spelling it can trust.
    junk = ranking_model("fresh-model", "Fresh Model", "NaN", True, float("inf"), "1.5")
    result, calls, report, body = ranking_run(RANKING_KEYS, ranking_answers(
        top, mid, low, junk, openrouter_extra=[extra[0]]))
    judged("a string, a boolean or an infinite figure is none, shown as a dash and placed nowhere",
           first_wrong(("| — | — | — | — |" in body, "a figure that is none was shown"),
                       ("Places suggérées" not in body, "a model with no figure was placed")))
    models = read_ranking_models({"data": [ranking_model("o3", "o3", 1), ranking_model("some-model", "Some Model", 2)]})
    judged("a spelling shorter than four characters is no match, and a label's provider prefix and (free) are dropped",
           first_wrong((match_ranking("openrouter", "vendor/o3:free", "", models)[0] is None, "o3 was matched"),
                       (match_ranking("openrouter", "vendor/x:free", "Vendor: Some Model (free)", models)[1] == "nom",
                        "the label was not tried")))
    return failures


def run_safety_net_case():
    """The last check, on every deletion together, is reached only when a plan is wrong for several
    deletions at once and not for each alone. None of the cases above does that, so make one: a
    plan that, for two deletions or more, takes a line nobody asked for along."""
    purpose = "deletions that pass alone but not together are all refused, and nothing is written"
    real = plan_lines
    wanted = [("openrouter", "vendor/paid-b", "gone"), ("sambanova", "SN-A", "gone")]

    def careless(layout, keys):
        marks, notes, slot_names = real(layout, keys)
        if len(keys) > 1:
            later = next(entry for entry in layout["entries"] if entry["name"] == "later-groq")
            marks = set(marks) | set(range(later["start"], later["end"]))
        return marks, notes, slot_names

    why = None
    try:
        vars(drift)["plan_lines"] = careless
        new_text, outcomes = apply_removals(APPLY_TEMPLATE, wanted)
    finally:
        vars(drift)["plan_lines"] = real
    control_text, control = apply_removals(APPLY_TEMPLATE, wanted)
    if [o["status"] for o in control] != ["applied", "applied"] or control_text == APPLY_TEMPLATE:
        why = "the control run, with the real plan, did not delete both"
    elif new_text != APPLY_TEMPLATE:
        why = "the file was written although the whole did not verify"
    elif [o["status"] for o in outcomes] != ["refused", "refused"] or any(
            o["reason"][0] != "verification" or not o["reason"][1].startswith("taken together")
            for o in outcomes):
        why = "outcomes %r" % [(o["status"], o["reason"]) for o in outcomes]
    if why is None:
        print("selftest: ok -- %s" % purpose)
        return 0
    print("selftest: FAILED (%s) -- %s" % (purpose, why))
    return 1


VERIFY_ORDER_WANTED = [("groq", "vendor/alpha", "retired"), ("openrouter", "vendor/paid-b", "gone"),
                       ("sambanova", "SN-A", "gone"), ("groq", "vendor/solo", "retired")]


def counted_removals(wanted, verdict=None):
    """(new_text, outcomes, the sets of keys verify_removal was asked about) of apply_removals over
    APPLY_TEMPLATE, with "verdict" given the keys of each call and answering instead of the real
    check when it answers something."""
    real = drift.verify_removal
    asked = []

    def counting(text, keys, new_text, original=None):
        asked.append(frozenset(keys))
        return (verdict(keys) if verdict else None) or real(text, keys, new_text, original)

    try:
        vars(drift)["verify_removal"] = counting
        new_text, outcomes = apply_removals(APPLY_TEMPLATE, wanted)
    finally:
        vars(drift)["verify_removal"] = real
    return new_text, outcomes, asked


def run_verify_together_cases():
    """Reading a deletion back renders the file for every set of keys, and the time of a run is that
    rendering: deletions that verify together are read once, and a failure is looked for one deletion at
    a time only when the whole fails, with the outcome of each what it would be if all had been read alone."""
    failures = 0

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    control_text, control = apply_removals(APPLY_TEMPLATE, VERIFY_ORDER_WANTED)
    everything = frozenset((provider, identifier) for provider, identifier, _ in VERIFY_ORDER_WANTED)
    bad = ("sambanova", "SN-A")
    without_bad = [item for item in VERIFY_ORDER_WANTED if item[:2] != bad]
    without_text, without = apply_removals(APPLY_TEMPLATE, without_bad)

    def statuses(outcomes):
        return {(o["provider"], o["id"]): o["status"] for o in outcomes}

    new_text, outcomes, asked = counted_removals(VERIFY_ORDER_WANTED)
    cases = [(
        "deletions that verify together are read back once, not once each and once more",
        first_wrong(
            (set(statuses(control).values()) == {"applied"} and control_text != APPLY_TEMPLATE,
             "the control run did not delete everything"),
            (len(asked) == 1 and asked[0] == everything, "verify_removal was asked %r" % asked),
            (new_text == control_text and outcomes == control, "the outcome is not the control's")))]

    # One that fails on its own: named, the others go through, and what is read back last is them.
    new_text, outcomes, asked = counted_removals(
        VERIFY_ORDER_WANTED, lambda keys: "made up for the case" if bad in keys else None)
    named = [o for o in outcomes if o["status"] == "refused"]
    cases.append((
        "a deletion that fails is named once the whole fails, and the others are still deleted",
        first_wrong(
            (len(named) == 1 and (named[0]["provider"], named[0]["id"]) == bad
             and named[0]["reason"] == ("verification", "made up for the case"),
             "refused %r" % [(o["id"], o["reason"]) for o in named]),
            (new_text == without_text, "the others were not deleted as they would be without it"),
            ([o for o in outcomes if o["status"] == "applied"] == [o for o in without],
             "what the others applied is not what they apply without it"),
            (asked[0] == everything and set(asked[1:-1]) == {frozenset([key]) for key in everything}
             and len(asked) == len(everything) + 2 and asked[-1] == everything - {bad},
             "verify_removal was asked %r" % asked))))

    # A whole that fails with every deletion fine alone: all refused together, and no second reading.
    new_text, outcomes, asked = counted_removals(
        VERIFY_ORDER_WANTED, lambda keys: "made up for the case" if len(keys) > 1 else None)
    cases.append((
        "a whole that fails with each deletion fine alone is refused together, and is not read again",
        first_wrong(
            (new_text == APPLY_TEMPLATE, "the file was written"),
            (all(o["status"] == "refused" and o["reason"][0] == "verification"
                 and o["reason"][1] == "taken together, made up for the case" for o in outcomes),
             "outcomes %r" % [(o["status"], o["reason"]) for o in outcomes]),
            (len(asked) == len(everything) + 1, "verify_removal was asked %d times" % len(asked)))))

    for purpose, why in cases:
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))
    return failures


# (what the case proves, how the original is changed to make the result, the text a verification
# problem must contain, or None when the result is fine). Each result is written by hand, as the
# mistake it names -- not by plan_lines -- because verify_removal exists for what plan_lines gets
# wrong.
VERIFY_CASES = (
    ("an exact deletion passes",
     [(groq_entry("solo-groq", "solo") + "\n", ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n")],
     [("groq", "vendor/solo")], None),
    ("an entry deleted and its cascade slot left behind fails the offline rules",
     [(groq_entry("solo-groq", "solo") + "\n", "")],
     [("groq", "vendor/solo")], "the offline rules fail"),
    ("a reason deleted from under the entry still there fails the offline rules",
     [(PAID_REASON, ""),
      (commented_entry("paid-a", "openrouter/vendor/paid-a", "OPENROUTER") + "  #\n", "")],
     [("openrouter", "vendor/paid-a")], "the offline rules fail"),
    ("a deletion that takes an entry nobody asked for along is not the original minus the asked",
     [(groq_entry("solo-groq", "solo") + "\n", ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n"),
      (groq_entry("later-groq", "later") + "\n", "")],
     [("groq", "vendor/solo")], "not the original without"),
    ("a commented-out entry taken along is noticed, since YAML cannot see a comment",
     [(groq_entry("solo-groq", "solo") + "\n", ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n"),
      ("  #\n" + commented_entry("paid-c", "openrouter/vendor/paid-c", "OPENROUTER"), "")],
     [("groq", "vendor/solo")], "commented-out entries of the result"),
    ("a drift-ignore line taken along is noticed too",
     [(groq_entry("solo-groq", "solo") + "\n", ""),
      ("        - solo-groq\n        - shared-two\n", "        - shared-two\n"),
      (DRIFT_IGNORE_LINE, "")],
     [("groq", "vendor/solo")], '"drift-ignore:" lines'),
    ("half an entry deleted leaves a file that does not read",
     [("    litellm_params:\n      model: groq/vendor/solo\n", "      model: groq/vendor/solo\n")],
     [("groq", "vendor/solo")], "not readable"),
)


def run_verify_cases():
    failures = 0
    for purpose, changes, keys, needle in VERIFY_CASES:
        result = edited(APPLY_TEMPLATE, changes, purpose)
        if result is None:
            failures += 1
            continue
        problem = verify_removal(APPLY_TEMPLATE, set(keys), result)
        passed = problem is None if needle is None else bool(problem and needle in problem)
        if passed:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- expected %s, got %r"
                  % (purpose, "no problem" if needle is None else repr(needle), problem))
    return failures


# (what the case proves, a change made to APPLY_TEMPLATE first, the (provider, id, kind) deletions
# asked for, and the places a person is sent to as (why, a piece of the text, how many lines, the
# name a "mention" is about), in the order of the new file). The line numbers are checked against
# the new file itself: the span has to hold the piece, and has to be that long.
REVIEW_CASES = (
    ("the prose above a deleted active entry is left, and pointed at",
     (), [("groq", "vendor/alpha", "retired")],
     [("left", "Prose about alpha", 1, None)]),
    ("the reason over a run some of which is gone stays over the rest, and is pointed at",
     (), [("openrouter", "vendor/paid-a", "gone")],
     [("kept", "Served, but not routed to: paid only.", 1, None)]),
    ("a section heading left over no entry is pointed at, and the reason that went with its run "
     "is not",
     (), [("openrouter", "vendor/%s" % name, "retired" if name.endswith(":free") else "gone")
          for name in ("a:free", "b:free", "paid-a", "paid-b", "paid-c")],
     [("banner", 'OpenRouter (":free" entries only)', 3, None)]),
    ("a comment naming a deleted model_name is pointed at, with the name, full stop or not",
     (("  - model_name: gamma-groq", "  # gamma is tried after beta-groq, and beta-groq. is cheap\n"
       "  - model_name: gamma-groq"),),
     [("groq", "vendor/beta", "retired")],
     [("mention", "gamma is tried after beta-groq", 1, "beta-groq")]),
    ("a longer name that merely starts the same is not a mention",
     (("  - model_name: gamma-groq", "  # beta-groq-two is another model, and so is xbeta-groq\n"
       "  - model_name: gamma-groq"),),
     [("groq", "vendor/beta", "retired")], []),
    ("an id that an entry which stays carries too is not a stale mention",
     (("\nrouter_settings:\n", "\n  - model_name: twin\n    litellm_params:\n"
       "      model: mistral/vendor/alpha\n"
       '      api_key: "os.environ/MISTRAL_API_KEY_SELFTEST"\n\nrouter_settings:\n'),
      ("  - model_name: gamma-groq", "  # vendor/alpha is served by both\n"
       "  - model_name: gamma-groq")),
     [("groq", "vendor/alpha", "retired")],
     [("left", "Prose about alpha", 1, None)]),
    ("a mention inside a place already pointed at is not listed a second time",
     (("  # Served, but not routed to: paid only.\n",
       "  # Served, but not routed to: paid only (paid-a is the dearest).\n"),),
     [("openrouter", "vendor/paid-a", "gone")],
     [("kept", "Served, but not routed to: paid only (paid-a", 1, None)]),
    ("a name followed by a colon that ends a clause is a mention",
     (("  - model_name: gamma-groq", "  # after beta-groq: gamma-groq.\n"
       "  - model_name: gamma-groq"),),
     [("groq", "vendor/beta", "retired")],
     [("mention", "after beta-groq: gamma-groq", 1, "beta-groq")]),
    ("a name followed by a colon and a suffix is another name, and not a mention",
     (("  - model_name: gamma-groq", "  # beta-groq:free is another model.\n"
       "  - model_name: gamma-groq"),),
     [("groq", "vendor/beta", "retired")], []),
    ("a comment naming a deleted bare id is pointed at",
     (("  - model_name: gamma-groq", "  # vendor/beta is the cheap one\n"
       "  - model_name: gamma-groq"),),
     [("groq", "vendor/beta", "retired")],
     [("mention", "vendor/beta is the cheap one", 1, "vendor/beta")]),
    ("a comment naming it by its provider-qualified id is pointed at",
     (("  - model_name: gamma-groq", "  # groq/vendor/beta is the cheap one\n"
       "  - model_name: gamma-groq"),),
     [("groq", "vendor/beta", "retired")],
     [("mention", "groq/vendor/beta is the cheap one", 1, "groq/vendor/beta")]),
    ("the prose above the statement that wraps an entry is about that entry, and is pointed at",
     ((groq_entry("beta-groq", "beta"),
       "  # Prose about beta, written above its condition\n{% if Artificial_Intelligence_LiteLLM_Groq_API_key %}\n"
       + groq_entry("beta-groq", "beta") + "{% endif %}\n"),),
     [("groq", "vendor/beta", "retired")],
     [("left", "Prose about beta, written above its condition", 1, None)]),
    ("a deletion no comment is about points nowhere",
     (), [("groq", "vendor/solo", "retired")], []),
    ("the prose about the one model, above the statement that wraps its commented-out entry, goes "
     "with it and is no longer pointed at as a mention",
     statement_over_first(PAID_A_ONLY), [("openrouter", "vendor/paid-a", "gone")], []),
    ("the reason above a statement stays over the entries of the run that stay, and is pointed at",
     statement_over_run(), [("openrouter", "vendor/paid-a", "gone")],
     [("kept", "Served, but not routed to: paid only.", 1, None)]),
    ("prose above the statement that names a model which stays is pointed at, and left",
     statement_over_first(PAID_A_ONLY.replace("paid only", "paid only; alpha-groq is free")),
     [("openrouter", "vendor/paid-a", "gone")],
     [("left", "paid-a is not routed to: paid only; alpha-groq", 1, None)]),
    ("a reason that an entry which stays follows is pointed at too, and left",
     statement_over_first_then_run(), [("openrouter", "vendor/paid-a", "gone")],
     [("left", "Served, but not routed to: paid only.", 1, None)]),
    ("bare # lines above the statement are nobody's reason, and are not pointed at",
     ((PAID_REASON, "  #\n" + IF_GROQ), (PAID_C, PAID_C + ENDIF)),
     [("openrouter", "vendor/paid-%s" % letter, "gone") for letter in "abc"], []),
    ("the comment stuck to a deleted active entry goes with it, and points nowhere",
     extras(EXTRA_PROSE, second=False), [("groq", "vendor/extra-one", "retired")], []),
    ("a comment above a deleted entry that names one which stays is left, and pointed at",
     extras("  # Prose about extra-one, a cousin of alpha-groq.\n", second=False),
     [("groq", "vendor/extra-one", "retired")],
     [("left", "Prose about extra-one, a cousin of alpha-groq.", 1, None)]),
    ("one that an entry which stays follows with no comment is left, and pointed at",
     extras(EXTRA_PROSE), [("groq", "vendor/extra-one", "retired")],
     [("left", "Prose about extra-one only.", 1, None)]),
    ("a mention of the deleted entry elsewhere is still pointed at when its own comment went",
     extras(EXTRA_PROSE, second=False) + (("  - model_name: gamma-groq", "  # extra-one is cheaper\n"
                                           "  - model_name: gamma-groq"),),
     [("groq", "vendor/extra-one", "retired")],
     [("mention", "extra-one is cheaper", 1, "extra-one")]),
)


KEYSET_TEMPLATE = """\
model_list:
{% if Artificial_Intelligence_LiteLLM_Groq_API_key is string and Artificial_Intelligence_LiteLLM_Groq_API_key | length > 0 %}
  - model_name: only-groq
    litellm_params:
      model: groq/vendor/one
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"
{% endif %}
{% if Artificial_Intelligence_LiteLLM_Mistral_API_key is string and Artificial_Intelligence_LiteLLM_Mistral_API_key | length > 0 %}
  - model_name: only-mistral
    litellm_params:
      model: mistral/vendor/two
      api_key: "os.environ/MISTRAL_API_KEY_SELFTEST"

  - model_name: unrouted-mistral
    litellm_params:
      model: mistral/vendor/three
      api_key: "os.environ/MISTRAL_API_KEY_SELFTEST"
{% endif %}
  - model_name: always
    litellm_params:
      model: openai/auto/always
      api_base: "http://stand-in.invalid/v1"
      api_key: "stand-in"

router_settings:
  fallbacks:
    - always:
{% if Artificial_Intelligence_LiteLLM_Groq_API_key is string and Artificial_Intelligence_LiteLLM_Groq_API_key | length > 0 %}
        - only-groq
{% endif %}
{% if Artificial_Intelligence_LiteLLM_Mistral_API_key is string and Artificial_Intelligence_LiteLLM_Mistral_API_key | length > 0 %}
        - only-mistral
{% endif %}
    - only-groq-or-mistral-first:
        - always
"""

KEYSET_CASES = (
    ("a model that is the only member of a cascade for some set of keys is not deleted, though "
     "another set of keys leaves the cascade a member",
     [("groq", "vendor/one", "retired")], "emptied"),
    ("and one that no cascade names goes",
     [("mistral", "vendor/three", "retired")], None),
)


def run_keyset_cases():
    """A cascade is judged for each of the sets of provider keys, not on the union: the one that holds a
    provider's members alone is empty for each set that leaves the provider out."""
    failures = 0
    # The cascade above lists only-groq and only-mistral after "always", so "always" keeps it
    # non-empty for every set; the cases below use the template with "always" taken out of it.
    text = KEYSET_TEMPLATE.replace("    - always:\n", "    - only-groq-or-mistral:\n", 1).replace(
        "    - only-groq-or-mistral-first:\n        - always\n", "", 1)
    for purpose, wanted, expected in KEYSET_CASES:
        new_text, outcomes = apply_removals(text, wanted)
        got = outcomes[0]["reason"][0] if outcomes[0]["status"] == "refused" else None
        why = None
        if got != expected:
            why = "refused as %r, expected %r (%r)" % (got, expected, outcomes[0]["reason"])
        elif expected is None and not (new_text != text and "unrouted-mistral" not in new_text):
            why = "the entry that no cascade names was not deleted"
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))
    # The reading behind that rule, called on its own: a result that is the same file with every
    # key given and another for the set that gives one provider alone is refused.
    good, _ = apply_removals(text, [("mistral", "vendor/three", "retired")])
    guard = "{% if @@ is string and @@ | length > 0 %}\n        - only-mistral\n"

    def guarded(provider):
        return guard.replace("@@", "Artificial_Intelligence_LiteLLM_%s_API_key" % provider)

    entry_guard = "{% if @@ is string and @@ | length > 0 %}\n  - model_name: only-mistral\n"

    def entry_guarded(provider):
        return entry_guard.replace("@@", "Artificial_Intelligence_LiteLLM_%s_API_key" % provider)

    for purpose, bad, wanted in (
            ("a result whose cascade differs for one set of keys only is refused",
             good.replace(guarded("Mistral"), guarded("Groq")), "only Mistral given"),
            ("and so is one whose model list does",
             good.replace(entry_guarded("Mistral"), entry_guarded("Groq")), "only Mistral given")):
        problem = verify_removal(text, {("mistral", "vendor/three")}, bad)
        if bad == good or not problem or wanted not in problem:
            failures += 1
            print("selftest: FAILED (%s) -- %r" % (purpose, problem))
        else:
            print("selftest: ok -- %s" % purpose)
    return failures


def run_jinja_net_cases():
    """The net behind the block rule, called on its own: the cases above never reach it, since a
    statement that wraps an entry is trimmed off it before the net is asked."""
    failures = 0
    text = edited(APPLY_TEMPLATE, ((groq_entry("solo-groq", "solo"), "{% if Artificial_Intelligence_LiteLLM_Groq_API_key %}\n"
                                    + groq_entry("solo-groq", "solo") + "{% endif %}\n"),),
                  "the Jinja net")
    template, _ = read_template(text) if text else (None, None)
    layout = read_layout(text, template)[0] if template else None
    if layout is None:
        print("selftest: FAILED (the Jinja net cases could not be built)")
        return 1
    lines = layout["lines"]
    opener = next(number for number, line in enumerate(lines) if line.startswith("{% if "))
    closer = next(number for number, line in enumerate(lines) if line.startswith("{% endif %}"))
    body = set(range(opener, closer + 1))
    for purpose, marks, refused in (
            ("the end of a block taken without its start is refused", {closer}, True),
            ("the two ends of a block taken without what they enclose are refused",
             {opener, closer}, True),
            ("a block taken whole, with what is between its ends, is not", body, False)):
        got = jinja_refusal(layout, marks)
        if (got is not None) != refused:
            failures += 1
            print("selftest: FAILED (%s) -- got %r" % (purpose, got))
        else:
            print("selftest: ok -- %s" % purpose)
    return failures


# A model list each of whose models a deletion takes alone with nothing left for a person to read: every comment is
# about the entry right below it, the facts of a group are a heading that a blank line parts from the entries, and the
# only names of other entries are the cross-references CLAUDE.md allows (the version that replaces a model, the model
# its provider routes its requests to). Its drift-ignore line and the commented-out entries of other providers name the
# ids of entries of Groq, which a deletion of those must not read as prose about them.
LONE_TEMPLATE = """\
model_list:
  # The router every request names.
  - model_name: router
    litellm_params:
      model: gemini/gemini-9-pro
      api_key: "os.environ/GEMINI_API_KEY_SELFTEST"

  # ============================================================================
  # Groq
  # ============================================================================
  # Every model below has the limits of Groq's free tier on its own.
  # drift-ignore: openrouter/vendor/beta -- selftest: looked at and turned down

  # Alpha on the free tier.
  - model_name: alpha-groq
    litellm_params:
      model: groq/vendor/alpha
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

  # Beta on the free tier.
  - model_name: beta-groq
    litellm_params:
      model: groq/vendor/beta
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

  # Gamma, still listed: Groq routes its requests to beta-groq.
  - model_name: gamma-groq
    litellm_params:
      model: groq/vendor/gamma
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

  # Served, but not routed to: replaced by "beta-groq", which reads the same text for less.
  # - model_name: old-beta-groq
  #   litellm_params:
  #     model: groq/vendor/old-beta
  #     api_key: "os.environ/GROQ_API_KEY_SELFTEST"

  # Served, but not routed to: paid only.
  # - model_name: alpha-openrouter
  #   litellm_params:
  #     model: openrouter/vendor/alpha
  #     api_key: "os.environ/OPENROUTER_API_KEY_SELFTEST"

  # Served, but not routed to: a gateway with no catalogue here, which serves Gamma through Groq.
  # - model_name: gamma-elsewhere
  #   litellm_params:
  #     model: openai/groq/vendor/gamma
  #     api_base: "https://gateway.example.invalid/v1"

router_settings:
  fallbacks:
    - router:
        - alpha-groq
        - beta-groq
        - gamma-groq
"""

# (what the case proves, the changes made to LONE_TEMPLATE, a piece of each problem lone_deletion_problems must give, in
# its order). None of these needs the companion files, whose cases are LONE_COMPANION_CASES, below.
LONE_DELETION_CASES = (
    ("a list whose comments each describe the entry below them, with a heading and the two cross-references, leaves "
     "nothing to read whichever model goes", (), []),
    ("a comment about two entries is refused where it would stay above the second",
     (("  # Alpha on the free tier.\n", "  # Alpha and Beta, both on the free tier.\n"),
      ("  # Beta on the free tier.\n", "")),
     ["deleting alpha-groq (groq/vendor/alpha), the comment there stays above where the entry was"]),
    ("a comment that names another entry is refused, for the deletion of either of the two",
     (("  # Alpha on the free tier.\n", "  # Alpha on the free tier, faster than beta-groq.\n"),),
     ["deleting alpha-groq (groq/vendor/alpha), the comment there stays above where the entry was",
      "deleting beta-groq (groq/vendor/beta), the comment there names beta-groq"]),
    ("a heading that names an entry is refused",
     (("on its own.\n", "on its own; beta-groq is the fastest.\n"),),
     ["deleting beta-groq (groq/vendor/beta), the comment there names beta-groq"]),
    ("the name of the replacement written a second time, outside the form, is refused",
     (("reads the same text for less.", "reads the same text for less; beta-groq is faster."),),
     ["deleting beta-groq (groq/vendor/beta), the comment there names beta-groq"]),
    ("a redirect written in another form is refused",
     (("Groq routes its requests to beta-groq", "Groq answers it as beta-groq"),),
     ["deleting beta-groq (groq/vendor/beta), the comment there names beta-groq",
      "deleting gamma-groq (groq/vendor/gamma), the comment there stays above where the entry was"]),
    ("a comment that names its own id as another provider serves it goes with its entry",
     (("  # Alpha on the free tier.\n", "  # Alpha on the free tier. Verified on 2026-12-09: vendor/alpha.\n"),),
     []),
)


# The three companion files in miniature, for LONE_TEMPLATE: every line that names an entry is a line of that entry's
# own, which a deletion takes with it, so that a deletion of any one model leaves nothing to read.
LONE_ROUTING = """\
### `Auto-Flash`

| Rang | Entrée | Raison |
| --- | --- | --- |
| 1 | `beta-groq` | indice 40,1 |
| 2 | `alpha-groq` | indice 30,0 |

La tête attend 180 s.
"""
LONE_CONTRACTS = """\
routers:
  flash:
    last_resort:
      members:
        - alpha-groq
        - beta-groq
models:
  alpha-groq:
    slug: alpha
  beta-groq:
    slug: beta
placements:
  pro:
    - entry: alpha-groq
      rank: 1
  flash:
    - entry: gamma-groq
      rank: 2
"""
LONE_COMPOSE = """\
X = "beta-groq"
LITELLM_CALLED_BY_NAME = {
    "gamma-groq": "a model kept "
                  "for whoever names it",
}
"""
# (what the case proves, (file, old, new) changes made to the three, a piece of each problem lone_deletion_problems must
# give, in its order). A line that names a deleted entry and is none of its own is left for a person, bar the "after:"
# line of another entry's placement, which the deletion still lists, as run_lone_deletion_cases checks too.
LONE_COMPANION_CASES = (
    ("the lines of an entry's own in the three files go with it, and a line outside LITELLM_CALLED_BY_NAME is not read",
     (), []),
    ("a row that names an entry that stays too is left to read, whichever of the two goes",
     (("routing", "| 2 | `alpha-groq` | indice 30,0 |\n", "| 2 | `alpha-groq` | indice 30,0 |\n| 3 | `gamma-groq` | comme `beta-groq` |\n"),),
     ["docs/ROUTING.md, line 6 once the deletion has taken the lines of its entries: deleting beta-groq (groq/vendor/beta), "
      "the line there names beta-groq", "docs/ROUTING.md, line 7 once the deletion has taken the lines of its entries: "
      "deleting gamma-groq (groq/vendor/gamma), the line there names gamma-groq"]),
    ("a row whose other name stands only inside a page address goes with its entry",
     (("routing", "| 1 | `beta-groq` | indice 40,1 |", "| 1 | `beta-groq` | lu sur example.invalid/models/alpha-groq |"),),
     []),
    ("a line of prose that names an entry is left to read",
     (("routing", "La tête attend 180 s.", "La tête, `beta-groq`, attend 180 s."),),
     ["docs/ROUTING.md, line 7 once the deletion has taken the lines of its entries: deleting beta-groq (groq/vendor/beta)"]),
    ("the placement of an entry that stays, written after the entry deleted, is no problem of the plain check",
     (("contracts", "      rank: 2\n", "      after: beta-groq\n"),), []),
    ("the same placement written on the line of its item is left to read",
     (("contracts", "    - entry: gamma-groq\n      rank: 2\n", "    - {entry: gamma-groq, after: beta-groq}\n"),),
     [".github/LiteLLM_router_contracts.yaml, line 14 once the deletion has taken the lines of its entries: deleting "
      "beta-groq (groq/vendor/beta), the line there names beta-groq"]),
    ("any other line of a placement that names the entry deleted is left to read",
     (("contracts", "      rank: 2\n", "      after: beta-groq\n      reason: \"behind beta-groq\"\n"),),
     [".github/LiteLLM_router_contracts.yaml, line 16 once the deletion has taken the lines of its entries: deleting "
      "beta-groq (groq/vendor/beta), the line there names beta-groq: reason:"]),
    ("the only member of a list stays, and is left to read",
     (("contracts", "        - beta-groq\n", ""),),
     [".github/LiteLLM_router_contracts.yaml, line 5 once the deletion has taken the lines of its entries: deleting "
      "alpha-groq (groq/vendor/alpha), the line there names alpha-groq: - alpha-groq"]),
    ("the item of the last router of placements stays, and is left to read",
     (("contracts", "  pro:\n    - entry: alpha-groq\n      rank: 1\n", ""),),
     [".github/LiteLLM_router_contracts.yaml, line 14 once the deletion has taken the lines of its entries: deleting "
      "gamma-groq (groq/vendor/gamma), the line there names gamma-groq: - entry: gamma-groq"]),
    ("a declaration of LITELLM_CALLED_BY_NAME that names another entry is left to read",
     (("compose", "}\n", '    "alpha-groq": "the same as gamma-groq",\n}\n'),),
     [".github/scripts/check_compose_template.py, line 3 once the deletion has taken the lines of its entries: deleting "
      "gamma-groq (groq/vendor/gamma), the line there names gamma-groq"]),
)


def run_lone_deletion_cases():
    """lone_deletion_problems against LONE_TEMPLATE and its variants, then with the three companion files: what a
    deletion would leave for a person to read is refused, a heading and the two cross-references of the model list are
    not, the lines of an entry's own in the companion files go with it, and the "after:" line of another entry's
    placement is let through while the deletion still lists it."""
    failures = 0
    for purpose, changes, expected in LONE_DELETION_CASES:
        text = edited(LONE_TEMPLATE, changes, purpose)
        if text is None:
            failures += 1
            continue
        template, problems = drift.read_template(text)
        got = drift.lone_deletion_problems(text, template) if template is not None and not problems else None
        if got is None or len(got) != len(expected) or any(piece not in problem
                                                            for piece, problem in zip(expected, got)):
            failures += 1
            print("selftest: FAILED (%s) -- got %r, read as %r" % (purpose, got, problems))
        else:
            print("selftest: ok -- %s" % purpose)
    for token, text, mentioned in (
            ("Auto", "Kilo's Auto Free router rotates through them", False),
            ("Auto", 'Kilo\'s "Auto" router', True),
            ("Auto", "Kilo's 'Auto' router", True),
            ("Auto", "| `Auto` | 40.1 |", True),
            ("beta-groq", "beta-groq is the fastest", True),
            ("gemini-2.5-pro", "see ai.google.dev/gemini-api/docs/models/gemini-2.5-pro for it", False),
            ("gemini-2.5-pro", 'priced at "ai.google.dev/pricing/gemini-2.5-pro" today', False),
            ("gemini-2.5-pro", "read https://ai.google.dev/models/gemini-2.5-pro today", False),
            ("gemini-2.5-pro", "see ai.google.dev/pricing, where gemini-2.5-pro is free", True),
            ("gemini-2.5-pro", "gemini-2.5-pro is free", True)):
        if bool(drift.mention_pattern(token).search(text)) != mentioned:
            failures += 1
            print("selftest: FAILED (a mention) -- %r is%s read as naming %r" % (
                text, "" if not mentioned else " not", token))
    if not failures:
        print("selftest: ok -- a plain word is a name only quoted, and a page address names nothing")
    template, _ = drift.read_template(LONE_TEMPLATE)
    for purpose, changes, expected in LONE_COMPANION_CASES:
        files = {"routing": LONE_ROUTING, "contracts": LONE_CONTRACTS, "compose": LONE_COMPOSE}
        for name, old, new in changes:
            if files[name].count(old) != 1:
                failures += 1
                print("selftest: FAILED (%s) -- the text to change is not once in the %s file: %r" % (purpose, name, old))
                break
            files[name] = files[name].replace(old, new)
        else:
            got = drift.lone_deletion_problems(LONE_TEMPLATE, template, files["routing"], files["contracts"],
                                               files["compose"])
            if len(got) != len(expected) or any(piece not in problem for piece, problem in zip(expected, got)):
                failures += 1
                print("selftest: FAILED (%s) -- got %r" % (purpose, got))
            else:
                print("selftest: ok -- %s" % purpose)
    # The plain check lets that placement through, and the deletion still lists it for a person to decide again.
    layout, _ = drift.read_layout(LONE_TEMPLATE, template, for_deletion=False)
    key = next(key for key, entries in layout["by_key"].items() if key and any(entry["name"] == "beta-groq"
                                                                               for entry in entries))
    new_text, _ = drift.finished(layout, drift.plan_lines(layout, {key})[0])
    listed = drift.deletion_companions(LONE_TEMPLATE, new_text, None,
                                       LONE_CONTRACTS.replace("      rank: 2\n", "      after: beta-groq\n"))["mentions"]
    body = drift.render_pr_body({"date": "2026-01-01", "providers": [], "removals": {
        "mentions": listed, "outcomes": [], "changed": True, "heads": []}})
    if [(item["file"], item["line"], item["subject"]) for item in listed] != [
            (".github/LiteLLM_router_contracts.yaml", 15, "beta-groq")] or REVIEW_HEADING not in body \
            or "`.github/LiteLLM_router_contracts.yaml`, ligne 15" not in body:
        failures += 1
        print("selftest: FAILED (the deletion lists the placement written after the entry it takes) -- got %r" % listed)
    else:
        print("selftest: ok -- the deletion lists the placement written after the entry it takes, under the heading "
              "that keeps it for a person")
    return failures


def run_review_cases():
    failures = 0
    for purpose, setup, wanted, expected in REVIEW_CASES:
        text = edited(APPLY_TEMPLATE, setup, purpose)
        if text is None:
            failures += 1
            continue
        new_text, outcomes = apply_removals(text, wanted)
        lines = new_text.splitlines()
        got = sorted((item["line"], item["last"], item["why"], item["subject"], item["first"])
                     for outcome in outcomes for item in outcome["review"])
        why = None
        if any(outcome["status"] != "applied" for outcome in outcomes):
            why = "refused: %r" % [(o["reason"]) for o in outcomes if o["status"] != "applied"]
        elif len(got) != len(expected):
            why = "pointed at %r, expected %d place(s)" % (got, len(expected))
        else:
            for (line, last, kind, subject, first), (want, piece, count, name) in zip(got, expected):
                if (kind != want or subject != name or last - line + 1 != count
                        or piece not in "\n".join(lines[line - 1:last]) or piece not in first
                        or not 1 <= line <= last <= len(lines)):
                    why = "pointed at %r, expected (%s, %r, %d lines, %r)" % (
                        (line, last, kind, subject, first), want, piece, count, name)
                    break
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))
    return failures


def redirect_case():
    """(whether the redirect was refused, whether the stock opener follows it, the requests the
    refusing one made) against a server of this machine's own that redirects "/start"."""
    seen = []

    class Redirecting(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.path)
            if self.path == "/start":
                self.send_response(302)
                self.send_header("Location", "/elsewhere")
                self.end_headers()
            else:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"{}")

        def log_message(self, *arguments):
            pass

    server = http.server.HTTPServer(("localhost", 0), Redirecting)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = "http://localhost:%d/start" % server.server_address[1]
    try:
        try:
            fetch_json(urllib_opener, url, {"Authorization": "Bearer selftest"})
            refused = None
        except FetchError as error:
            refused = str(error)
        requests = list(seen)
        del seen[:]
        with urllib.request.urlopen(url, timeout=TIMEOUT) as response:
            followed = seen == ["/start", "/elsewhere"] and response.read() == b"{}"
    finally:
        server.shutdown()
        server.server_close()
    return refused, followed, requests


def crash_through_main():
    """(the exit status, what was written to stderr) of this very file run as a script, over a
    config that reads, when the first request of the run raises an error whose message is a piece
    of an answer: the status must be a crash's, and the message must not be written anywhere."""
    with tempfile.TemporaryDirectory() as directory:
        config = os.path.join(directory, "config.yaml.j2")
        Path(config).write_text(SELFTEST_TEMPLATE, encoding="utf-8")
        real, saved = urllib.request.build_opener, sys.argv

        def failing(*handlers):
            raise RuntimeError("::error::a piece of an answer")

        err, out = io.StringIO(), io.StringIO()
        urllib.request.build_opener = failing
        sys.argv = [saved[0], "--online", "--config", config]
        try:
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
                try:
                    runpy.run_path(drift.__file__, run_name="__main__")
                    status = None
                except SystemExit as exit:
                    status = exit.code
        finally:
            urllib.request.build_opener, sys.argv = real, saved
    return status, err.getvalue() + out.getvalue()


def run_hardening_cases():
    """What guards the run against its own inputs, and against its own mistakes."""
    failures = 0

    refused, followed, requests = redirect_case()
    cases = [
        ("a redirect is refused, reported as the status it is, and never followed",
         refused == "HTTP 302" and requests == ["/start"]),
        ("the stock opener does follow one, which is what the refusal is for", followed),
    ]

    def broken_reader(pages):
        return {}["no such key"]

    try:
        read_catalogue(lambda url, headers: b"{}", "https://selftest.invalid/", {}, broken_reader,
                       None)
        net = "no error"
    except FetchError as error:
        net = str(error)
    cases.append(("a reader that meets a shape nobody thought of reports that provider's error",
                  net == "the answer has a shape this check does not read"))

    def boom(argv):
        raise RuntimeError("::error::a piece of an answer")

    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        status = guarded(boom)
    cases.append(("a crash has a status of its own and says what kind and where, never its message",
                  status == CRASH_STATUS == 70 and "RuntimeError in boom" in err.getvalue()
                  and "a piece of an answer" not in err.getvalue()))
    try:
        guarded(lambda argv: sys.exit(2))
        exited = None
    except SystemExit as exit:
        exited = exit.code
    cases.append(("a status returned, or an exit asked for, goes through the guard untouched",
                  guarded(lambda argv: 1) == 1 and exited == 2))

    saved = {name: os.environ.get(name)
             for name in ("REMOVALS_BRANCH", "GITHUB_SERVER_URL", "GITHUB_REPOSITORY")}
    os.environ.update(REMOVALS_BRANCH="claude/selftest-branch",
                      GITHUB_SERVER_URL="https://selftest.invalid", GITHUB_REPOSITORY="owner/repo")
    try:
        answers = selftest_answers()
        answers["groq"] = GROQ_WITHOUT_FAST
        summary = apply_run(SELFTEST_TEMPLATE, answers)[3]
    finally:
        for name, value in saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
    cases.append(("the summary names the branch of the deletions, and links the pull request found by it",
                  "sur la branche `claude/selftest-branch`" in summary
                  and "(https://selftest.invalid/owner/repo/pulls?q=is%3Apr+is%3Aopen+head%3A"
                      "claude%2Fselftest-branch)" in summary))

    status, written = crash_through_main()
    cases.append(("run as a script, a crash exits 70, not 1, and writes none of the message",
                  status == CRASH_STATUS and "a piece of an answer" not in written
                  and "crashed, RuntimeError" in written))

    cases.append(("an id names its usage by the first marker it holds, and a chat model by none",
                  all(usage_of_id(identifier) == usage for identifier, usage in (
                      ("voxtral-small-latest", "audio"), ("voxtral-mini-transcribe-2", "transcription"),
                      ("gemini-nano-banana-2.1", "image"), ("gemini-robotics-er-2-preview", "agent"),
                      ("deep-research-max-preview-04-2026", "agent"),
                      ("gemini-2.5-computer-use-preview-10-2025", "agent"),
                      ("antigravity-preview-latest", "agent"), ("WHISPER-large-v9", "transcription"),
                      ("playai-tts", "speech"), ("canopylabs/orpheus-v1-english", "speech"),
                      ("text-embedding-9", "embeddings"), ("bge-reranker-v2", "rerank"),
                      ("BAAI/bge-m3", "embeddings"), ("bge-large-en-v1.5", "embeddings"),
                      ("veo-3.1-generate-preview", "video"), ("lyria-3-pro-preview", "music"),
                      ("llama-guard-4-12b", "moderation"), ("mistral-ocr-latest", "ocr"),
                      ("mistral-large-4", "chat"), ("gemini-4-argon", "chat"),
                      ("MiniMax-M3.1-Flash", "chat"), ("gemini-pro-latest", "chat"),
                      ("allam-2-7b", "chat"), ("labs-leanstral-1-5", "chat"),
                      ("gemini-2.5-flash-native-audio-latest", "realtime"), ("gemini-3.8-live", "realtime"),
                      ("fish-audio/s2.1-pro-free:free", "chat"), ("tts-labs/plain-9", "chat"),
                      ("ai-synthetic-video-detector", "media-detector"), ("ai-image-detector-9", "media-detector"),
                      ("deepfake-speech-9", "media-detector"), ("voice-detector-9", "media-detector"),
                      ("ai-text-detector-9", "detector")))
                  and usage_of_id("zz-unknown", "unclassified") == "unclassified"
                  and usage_of_id("zz-whisper", "unclassified") == "transcription"))
    cases.append(("a cascade named by a Jinja expression is not named in a message of its own",
                  slots_text([("router_settings.fallbacks", "flash-lite"),
                              ("router_settings.fallbacks", JINJA_PLACEHOLDER)])
                  == "la cascade `flash-lite` de `router_settings.fallbacks`"
                  and slots_text([("router_settings.fallbacks", JINJA_PLACEHOLDER)])
                  == "`router_settings.fallbacks`"))
    cases.append(("a price too big for a float is not zero, and not a crash",
                  is_zero(10 ** 400) is False and is_zero("0") and not is_zero("free")))
    cases.append(("a code span is cut between two words, and says so",
                  code_span("word " * 40) == "`" + "word " * 19 + "word…`"
                  and code_span("short") == "`short`"
                  and code_span("x" * 150) == "`" + "x" * 100 + "…`"))

    balance = jinja_balance("{% if a %}{% for x in y %}{% else %}{% endfor %}{# {% if b %} #}"
                            "{% set z = 1 %}{% set w %}{% endset %}{% endif %}{% if c %}")
    cases.append(("Jinja blocks are counted per statement, comments and one-line sets aside",
                  balance == {"if": 1}))

    result = {"date": "2026-01-01", "providers": [], "removals": {}}
    for index in range(30):
        result["providers"].append({"name": "groq", "findings": [{
            "kind": "retired", "id": "vendor/a-very-long-identifier-number-%d" % index,
            "removal": {"status": "applied"}}]})
    message = render_commit_message(result)
    cases.append(("the commit message is wrapped, counts the ids by provider and lists none",
                  max(len(line) for line in message.splitlines()) <= 100
                  and "found 30 ids it no longer lists, from Groq (30)." in " ".join(message.split())
                  and "a-very-long-identifier" not in message
                  and message.splitlines()[0].endswith("(#243)")
                  and message.endswith("choices.\n")))

    for purpose, passed in cases:
        if passed:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s)" % purpose)
    return failures


def apply_run(text, answers, environment=None):
    """One whole online run with --apply, on canned catalogues: (result, new text, report, summary
    body, pull request body, commit message). The last two are None when nothing was deleted."""
    calls = []
    result = run_online(text, SELFTEST_KEYS if environment is None else environment,
                        canned_opener(answers, calls), "2026-01-01")
    new_text = apply_to_result(text, result)
    report = render_text(result, "selftest")
    summary = render_summary(result, "selftest", link=None)
    changed = result["removals"]["changed"]
    return (result, new_text, report, summary,
            render_pr_body(result) if changed else None,
            render_commit_message(result) if changed else None)


def hostile_lines(*texts):
    """The first line, if any, a workflow command could be read from at the head of: GitHub reads
    "::command::" after trimming the left of a log line, and any markup that makes a mention, a
    tag or a link from a catalogue's text is as unwelcome in a summary."""
    for text in texts:
        for line in (text or "").splitlines():
            if line.lstrip().startswith("::"):
                return "a line starts a workflow command: %r" % line
        for needle in ("@someone", "@bob", "<img", "::error", "::warning"):
            if needle in (text or ""):
                return "%r reached the output" % needle
        # A link is inert inside a code span, which is where a name from a catalogue is shown.
        outside = re.sub(r"`[^`]*`", "", text or "")
        for needle in ("](http", "www.evil", "http://evil"):
            if needle in outside:
                return "%r reached the output, outside a code span" % needle
    return None


def openrouter_with_notice(base):
    """The OpenRouter answer with one active id about to expire, a commented-out id free again under
    its ":free" twin, and an id the file does not know."""
    data = [m for m in base["openrouter"]["data"] if m["id"] != "vendor/one:free"]
    return {"data": data + [openrouter_model("vendor/one:free", expiration="2026-12-01"),
                            openrouter_model("vendor/paid-one:free"),
                            openrouter_model("vendor/fresh:free")]}


def online_apply_cases():
    """(what the case proves, template, answers, a check on (result, new_text, report, summary, pr,
    commit) returning None when it holds and why not otherwise, the exit status expected)."""
    base = selftest_answers()

    def changed(**replaced):
        answers = selftest_answers()
        answers.update(replaced)
        return answers

    def lacking(provider, *identifiers):
        key = "data"
        data = [m for m in base[provider][key] if m.get("id") not in identifiers]
        return dict(base[provider], data=data)

    groq_without_fast = GROQ_WITHOUT_FAST

    def deletes_fast(result, new_text, report, summary, pr, commit):
        if "groq/vendor/fast" in new_text or "model_name: fast\n" in new_text:
            return "the retired entry is still in the file"
        if undeleted_count(result) != 0:
            return "a model that was deleted is counted as left to a person"
        for name, needle in (("summary", "## Supprimés par la pull request"),
                             ("summary", "`groq/vendor/fast`"),
                             ("pr", "`groq/vendor/fast` chez Groq"),
                             ("pr", "<https://api.groq.com/openai/v1/models>, lu le 2026-01-01"),
                             ("pr", "ansible-ci.yml"),
                             ("commit", "found 1 id it no longer lists, from Groq (1)")):
            if needle not in " ".join({"summary": summary, "pr": pr, "commit": commit}[name].split()):
                return "the %s lacks %r" % (name, needle)
        if "## Retirés" in summary:
            return "a deletion the pull request makes is still listed as to do by hand"
        if commit.splitlines()[0] != ("Delete the models their provider has retired from the "
                                      "LiteLLM model list (#243)"):
            return "the commit subject is %r" % commit.splitlines()[0]
        return None

    aion_without_one = {"data": [aion_model("aion-labs/aion-other")]}
    axforge_without_one = {"data": [axforge_model("axforge-other")]}

    def deletes_axforge_one(result, new_text, report, summary, pr, commit):
        if "model: openai/axforge-one\n" in new_text or "model_name: axforge-one\n" in new_text:
            return "the retired entry is still in the file"
        if undeleted_count(result) != 0:
            return "a model that was deleted is counted as left to a person"
        for name, needle in (("pr", "`openai/axforge-one` chez AxForge"),
                             ("pr", "<https://api.axforge.ai/v1/public/models>, lu le 2026-01-01"),
                             ("commit", "found 1 id it no longer lists, from AxForge (1)")):
            if needle not in " ".join({"pr": pr, "commit": commit}[name].split()):
                return "the %s lacks %r" % (name, needle)
        return None

    def deletes_aion_one(result, new_text, report, summary, pr, commit):
        if "aion-labs/aion-one" in new_text or "model_name: aion-one\n" in new_text:
            return "the retired entry is still in the file"
        if undeleted_count(result) != 0:
            return "a model that was deleted is counted as left to a person"
        for name, needle in (("pr", "`openai/aion-labs/aion-one` chez Aion Labs"),
                             ("pr", "<https://api.aionlabs.ai/v1/models>, lu le 2026-01-01"),
                             ("commit", "found 1 id it no longer lists, from Aion Labs (1)")):
            if needle not in " ".join({"pr": pr, "commit": commit}[name].split()):
                return "the %s lacks %r" % (name, needle)
        return None

    def nothing_to_read(result, new_text, report, summary, pr, commit):
        # "dependabot-auto-merge.yml" lets the pull request merge itself only when its body has no
        # "À relire" section: this is the case where it has none.
        if "groq/vendor/fast" in new_text:
            return "the retired entry is still in the file"
        if pr is None or re.search(r"^## À relire\s*$", pr, re.MULTILINE):
            return "the pull request asks a person to read something although nothing is left over"
        return None

    def something_to_read(result, new_text, report, summary, pr, commit):
        # ... and the case where it has one, which has to be a person's to merge.
        if "groq/vendor/fast" in new_text:
            return "the retired entry is still in the file"
        if pr is None or not re.search(r"^## À relire\s*$", pr, re.MULTILINE):
            return "the prose left above a deleted entry is not listed under \"À relire\""
        return None

    def comment_goes_with_fast(result, new_text, report, summary, pr, commit):
        # The comment stuck to the deleted entry is deleted with it, listed as such, and asks nobody
        # to read anything: the pull request can merge itself.
        if "groq/vendor/fast" in new_text or "Prose about fast" in new_text:
            return "the retired entry, or the comment stuck to it, is still in the file"
        if pr is None or re.search(r"^## À relire\s*$", pr, re.MULTILINE):
            return "the pull request asks a person to read something although the comment went"
        if not re.search(r"^## Commentaires supprimés avec elles\s*$", pr, re.MULTILINE) \
                or "Prose about fast, which is its own." not in pr:
            return "the comment that went is not listed under \"Commentaires supprimés avec elles\""
        return None

    def keeps_free_one(result, new_text, report, summary, pr, commit):
        if new_text != SELFTEST_TEMPLATE:
            return "the file changed although the only retired model is behind an alias"
        if undeleted_count(result) != 1:
            return "the model that was refused is not counted as left to a person"
        if pr is not None or commit is not None:
            return "a pull request body was written although nothing was deleted"
        for needle in ("## Retirés : à supprimer à la main", "non supprimé par le workflow",
                       "l'alias \"auto-hidden\" pointe vers lui", "`openrouter/vendor/one:free`"):
            if needle not in summary:
                return "the summary lacks %r" % needle
        if "NOT DELETED, left to a person: the alias" not in report:
            return "the report does not say the model was left alone"
        return None

    def empty_not_believed(result, new_text, report, summary, pr, commit):
        if new_text != SELFTEST_TEMPLATE:
            return "an empty catalogue was taken for everything retired"
        if "catalogue ne liste aucun modèle" not in summary:
            return "the summary does not say why"
        if undeleted_count(result) != 1:
            return "a commented-out model that was refused is not counted as left to a person"
        return None

    def error_deletes_nothing_else(result, new_text, report, summary, pr, commit):
        if "deepseek/deepseek-v9" not in new_text:
            return "the entry of the provider that could not be read was deleted"
        if "## Catalogues non lus" not in pr or "`deepseek`" not in pr.split("## Catalogues non lus")[1]:
            return "the pull request does not say which catalogue was not read"
        if "groq/vendor/fast" in new_text:
            return "what could be read was not deleted"
        return hostile_lines(report, summary, pr, commit) or (
            "a key or an echoed key reached the output"
            if any("SECRET" in (text or "") for text in (report, summary, pr, commit)) else None)

    def idempotent(result, new_text, report, summary, pr, commit):
        again, second, _, _, again_pr, _ = apply_run(new_text, changed(groq=groq_without_fast))
        if second != new_text or again_pr is not None:
            return "a second run deleted something more"
        if [f for r in again["providers"] for f in r["findings"] if f["kind"] == "retired"]:
            return "the second run still finds the model retired"
        return None

    def decisions_untouched(result, new_text, report, summary, pr, commit):
        kinds = sorted({f["kind"] for r in result["providers"] for f in r["findings"]})
        if kinds != ["back", "new", "notice"]:
            return "the findings are %r, expected an announced retirement, a BACK and a NEW" % kinds
        if new_text != SELFTEST_TEMPLATE or pr is not None or commit is not None:
            return "an announced retirement, a model free again or a new model changed the file"
        if any("removal" in f for r in result["providers"] for f in r["findings"]):
            return "a finding that is a decision was given an outcome"
        return None

    def snippets(result, new_text, report, summary, pr, commit):
        blocks = re.findall(r"  ```yaml\n(.*?)\n  ```", summary, re.DOTALL)
        news = [f for r in result["providers"] for f in r["findings"] if f["kind"] == "new"]
        if len(blocks) != len(news) or len(news) != 6:
            return "%d snippet(s) for %d NEW id(s), expected 6 and 6" % (len(blocks), len(news))
        parsed = []
        for block in blocks:
            document = yaml.safe_load("\n".join(line[2:] for line in block.split("\n")))
            if not (isinstance(document, list) and len(document) == 1):
                return "a snippet does not parse as one entry: %r" % block
            parsed.append(document[0])
        names = [entry["model_name"] for entry in parsed]
        if len(set(names)) != len(names) or set(names) & set(result["names"]):
            return "a proposed model_name is not new: %r" % names
        by_model = {entry["litellm_params"]["model"]: entry["litellm_params"] for entry in parsed}
        want = {
            "openrouter/vendor/fresh:free": ("openrouter-selftest", None),
            "groq/vendor/new-fast": ("groq-selftest", None),
            "mistral/magistral-9": ("mistral-selftest", None),
            "gemini/gemini-10-pro": ("gemini-selftest", None),
            "openai/SN-New": ("sambanova-selftest", "https://api.sambanova.ai/v1"),
            "cerebras/cb-new": ("cerebras-<ACCOUNT>", None),
        }
        for model, (key, base_url) in want.items():
            got = by_model.get(model)
            if got is None:
                return "no snippet for %s" % model
            if got.get("litellm_credential_name") != key or got.get("api_base") != base_url:
                return "%s is modelled on %r, expected %r" % (model, got, (key, base_url))
        expected_names = {"fresh-free", "new-fast-groq", "magistral-9", "gemini-10-pro",
                          "sn-new-sambanova", "cb-new-cerebras"}
        if set(names) != expected_names:
            return "proposed names %r, expected %r" % (sorted(names), sorted(expected_names))
        if "ne s'accordent pas" in summary:
            return "the summary says a provider's entries disagree on the api_base, and none does"
        if "insérer `# ` après les deux espaces d'indentation de chaque ligne" not in summary:
            return "the summary does not say how to comment a snippet out"
        return None

    def mixed_api_base_said(result, new_text, report, summary, pr, commit):
        if "Les entrées existantes de `gemini` ne s'accordent pas toutes sur l'`api_base`" \
                not in summary:
            return "the summary does not say that the Gemini entries disagree on the api_base"
        if "Les entrées existantes de `groq`" in summary:
            return "the summary says so of a provider whose entries agree"
        return None

    def snippets_dropped_when_too_long(result, new_text, report, summary, pr, commit):
        if "```yaml" in summary:
            return "the snippets were kept in a body past the limit"
        if len(summary) > 65536:
            return "the body is %d characters, past GitHub's limit" % len(summary)
        if "- `openrouter/vendor/bulk-0:free`" not in summary:
            return "the findings themselves were dropped with the snippets"
        return None

    def commented_form_is_read(result, new_text, report, summary, pr, commit):
        block = next((b for b in re.findall(r"  ```yaml\n(.*?)\n  ```", summary, re.DOTALL)
                      if "vendor/fresh:free" in b), None)
        if block is None:
            return "no snippet for the new OpenRouter id"
        # What the summary says to do: a "# " after the two spaces of indentation of each line.
        pasted = "".join("  # " + line[4:] + "\n" for line in block.split("\n"))
        text = SELFTEST_TEMPLATE.replace(
            "\nrouter_settings:\n",
            "\n  # Served, but not routed to: paid only.\n" + pasted + "\nrouter_settings:\n")
        before, _ = read_template(SELFTEST_TEMPLATE)
        template, problems = read_template(text)
        if template is None or problems:
            return "the file with the commented-out snippet breaks a rule: %r" % problems
        if len(template["commented"]) != len(before["commented"]) + 1 or not any(
                entry["model"] == "openrouter/vendor/fresh:free" for entry in template["commented"]):
            return "the commented-out snippet is not read as a commented-out entry"
        again = run_online(text, SELFTEST_KEYS, canned_opener(snippet_answers, []), "2026-01-01")
        if any(finding["id"] == "vendor/fresh:free" for report in again["providers"]
               for finding in report["findings"]):
            return "the id is still reported NEW once its commented-out form is in the file"
        return None

    def listed_groq(without):
        return answers_listing(APPLY_TEMPLATE, {("groq", identifier) for identifier in without})

    def groq_outcomes(result):
        return [finding["removal"] for report in result["providers"] if report["name"] == "groq"
                for finding in report["findings"] if "removal" in finding]

    def too_short_not_believed(result, new_text, report, summary, pr, commit):
        outcomes = groq_outcomes(result)
        if new_text != APPLY_TEMPLATE or pr is not None or commit is not None:
            return "a catalogue that omits most of what the file holds changed the file"
        if len(outcomes) != 4 or any(o["status"] != "refused" or o["reason"][0] != "implausible"
                                     for o in outcomes):
            return "outcomes %r" % [(o["status"], o["reason"]) for o in outcomes]
        if "omits 4 of the 7 ids this file holds for that provider" not in report:
            return "the report does not say why"
        if "ne liste pas 4 des 7 identifiants" not in summary:
            return "the summary does not say why"
        return None

    def three_of_seven_believed(result, new_text, report, summary, pr, commit):
        outcomes = groq_outcomes(result)
        if len(outcomes) != 3 or any(o["status"] != "applied" for o in outcomes):
            return "outcomes %r" % [(o["status"], o["reason"]) for o in outcomes]
        gone = [name for name in ("alpha-groq", "beta-groq", "shared-one", "shared-two")
                if "model_name: " + name + "\n" in new_text]
        if gone or "model_name: later-groq" not in new_text or pr is None:
            return "the three retired ids were not all deleted, or more than they were"
        return None

    commented_groq = APPLY_TEMPLATE.replace(
        "\nrouter_settings:\n",
        "\n  # Usable on Groq but not routed to: enterprise only.\n"
        "  # - model_name: c1-groq\n  #   litellm_params:\n  #     model: groq/vendor/c1\n"
        '  #     litellm_credential_name: "groq-selftest"\n  #\n'
        "  # - model_name: c2-groq\n  #   litellm_params:\n  #     model: groq/vendor/c2\n"
        '  #     litellm_credential_name: "groq-selftest"\n\nrouter_settings:\n')

    def commented_ids_count_as_held(result, new_text, report, summary, pr, commit):
        outcomes = {o["id"]: o for o in groq_outcomes(result)}
        if len(outcomes) != 4 or any(o["reason"] and o["reason"][0] == "implausible"
                                     for o in outcomes.values()):
            return "outcomes %r" % [(i, o["status"], o["reason"]) for i, o in outcomes.items()]
        if [i for i, o in sorted(outcomes.items()) if o["status"] == "applied"] != [
                "vendor/alpha", "vendor/beta"]:
            return "the two retired ids that can go were not both deleted"
        return None

    eight_groq = APPLY_TEMPLATE.replace(
        "\nrouter_settings:\n",
        "\n  - model_name: extra-groq\n    litellm_params:\n      model: groq/vendor/extra\n"
        '      litellm_credential_name: "groq-selftest"\n\nrouter_settings:\n')

    def half_believed(result, new_text, report, summary, pr, commit):
        outcomes = groq_outcomes(result)
        if len(outcomes) != 4 or any(o["status"] != "applied" for o in outcomes):
            return "outcomes %r" % [(o["status"], o["reason"]) for o in outcomes]
        if pr is None or "extra-groq" in new_text:
            return "the four retired ids were not deleted"
        return None

    quartet = (
        "model_list:\n"
        '  - model_name: router\n    litellm_params:\n      model: gemini/gemini-9-pro\n'
        '      litellm_credential_name: "gemini-selftest"\n\n'
        + "".join('  - model_name: q%d-groq\n    litellm_params:\n      model: groq/vendor/q%d\n'
                  '      litellm_credential_name: "groq-selftest"\n\n' % (number, number)
                  for number in range(1, 5))
        + "router_settings:\n  fallbacks:\n    - router:\n"
        + "".join("        - q%d-groq\n" % number for number in range(1, 5)))

    def three_of_four_not_believed(result, new_text, report, summary, pr, commit):
        outcomes = groq_outcomes(result)
        if new_text != quartet or pr is not None:
            return "a catalogue that omits three of the four ids the file holds changed the file"
        if len(outcomes) != 3 or any(o["status"] != "refused" or o["reason"][0] != "implausible"
                                     for o in outcomes):
            return "outcomes %r" % [(o["status"], o["reason"]) for o in outcomes]
        return None

    def small_provider_believed(result, new_text, report, summary, pr, commit):
        outcomes = [finding["removal"] for r in result["providers"] if r["name"] == "cerebras"
                    for finding in r["findings"] if "removal" in finding]
        if len(outcomes) != 2 or any(o["status"] != "applied" for o in outcomes):
            return "outcomes %r" % [(o["status"], o["reason"]) for o in outcomes]
        if "cerebras/cb-" in new_text:
            return "the two Cerebras entries were not deleted"
        return None

    def hostile(result, new_text, report, summary, pr, commit):
        problem = hostile_lines(report, summary, pr, commit)
        if problem:
            return problem
        if any(spelling in summary for spelling in (
                "vendor/evil", "vendor/tick", "vendor//slashes", "vendor/colon")):
            return "an id spelt out of the ordinary became a NEW candidate"
        okay = [line for line in summary.splitlines()
                if line.startswith("- `openrouter/vendor/okay:free`")]
        if len(okay) != 1:
            return "the well-spelt id with a hostile name is not listed once"
        # The id, the name and the usage are a code span each.
        if okay[0].count("`") != 6:
            return "the hostile name broke out of its code span: %r" % okay[0]
        if "unusual spelling left out" not in report:
            return "the report does not say that an id was left out"
        return None

    new_free = [openrouter_model("vendor/fresh:free")]
    snippet_answers = changed(
        openrouter={"data": base["openrouter"]["data"] + new_free},
        groq={"data": base["groq"]["data"] + [{"id": "vendor/new-fast", "active": True}]},
        mistral={"data": base["mistral"]["data"] + [
            {"id": "magistral-9", "capabilities": {"completion_chat": True}}]},
        gemini=[base["gemini"][0], {"models": [
            {"name": "models/gemini-10-pro", "supportedGenerationMethods": ["generateContent"]}]}],
        sambanova={"data": [{"id": "SN-One"}, {"id": "SN-New"}]},
        cerebras={"data": [{"id": "cb-new"}]})
    hostile_answers = changed(
        openrouter={"data": base["openrouter"]["data"] + [
            openrouter_model("vendor/evil\n::error::pwned:free"),
            openrouter_model("vendor/tick`s:free"),
            openrouter_model("vendor//slashes:free"),
            openrouter_model("vendor/colon::pair:free"),
            dict(openrouter_model("vendor/okay:free"),
                 name="<img src=x> @someone [x](http://evil.example) www.evil.example"),
        ]},
        mistral={"data": [
            {"id": "mistral-large-2609", "aliases": ["mistral-large-latest"],
             "capabilities": {"completion_chat": True},
             "deprecation": "2026-12-31\n::error::z @bob",
             "deprecation_replacement_model": "`x`\n::warning::y @bob"}]},
        deepseek=urllib.error.HTTPError("https://selftest.invalid/", 500,
                                        "Boom\n::error::pwned @bob", None, io.BytesIO(b"")))
    many = {"openrouter": {"data": base["openrouter"]["data"] + [
                openrouter_model("vendor/bulk-%d:free" % number) for number in range(200)]},
            "groq": {"data": base["groq"]["data"] + [
                {"id": "vendor/bulk-%d" % number, "active": True} for number in range(200)]}}

    return (
        ("a retired model nobody routes to is deleted, and the summary, the pull request and the "
         "commit all say so",
         SELFTEST_TEMPLATE,
         changed(groq=groq_without_fast),
         deletes_fast, 1),
        ("a retired entry of Aion Labs is deleted on its public catalogue alone, and the pull request names it",
         SELFTEST_TEMPLATE,
         changed(aionlabs=aion_without_one),
         deletes_aion_one, 1),
        ("a retired entry of AxForge is deleted on its public catalogue alone, and the pull request names it",
         SELFTEST_TEMPLATE,
         changed(axforge=axforge_without_one),
         deletes_axforge_one, 1),
        ("a deletion that leaves nothing for a person to read has no section asking for it",
         SELFTEST_TEMPLATE,
         changed(groq=groq_without_fast),
         nothing_to_read, 1),
        ("one that leaves prose above the deleted entry lists it under \"À relire\"",
         SELFTEST_TEMPLATE.replace(
             "  - model_name: fast\n",
             "  # Prose about fast, which may as well be about its neighbours.\n"
             "  - model_name: fast\n", 1),
         changed(groq=groq_without_fast),
         something_to_read, 1),
        ("the comment stuck to the deleted entry goes with it when the entry that follows has a comment "
         "of its own, and is listed under \"Commentaires supprimés avec elles\", with no \"À relire\"",
         SELFTEST_TEMPLATE.replace(
             "  - model_name: fast\n",
             "  # Prose about fast, which is its own.\n"
             "  - model_name: fast\n", 1).replace(
             "  - model_name: paid-direct\n",
             "  # Prose about paid-direct.\n"
             "  - model_name: paid-direct\n", 1),
         changed(groq=groq_without_fast),
         comment_goes_with_fast, 1),
        ("a retired model an alias points at is left alone, and the summary says why in French",
         SELFTEST_TEMPLATE, changed(openrouter=lacking("openrouter", "vendor/one:free")),
         keeps_free_one, 1),
        ("an announced retirement, a model free again and a new model are never touched",
         SELFTEST_TEMPLATE,
         changed(openrouter=openrouter_with_notice(base),
                 mistral={"data": [{"id": "mistral-large-2609", "aliases": ["mistral-large-latest"],
                                    "capabilities": {"completion_chat": True},
                                    "deprecation": "2026-12-31"}]},
                 groq={"data": [{"id": "vendor/fast", "active": False}]}),
         decisions_untouched, 1),
        ("a catalogue that lists nothing is not taken for everything retired",
         SELFTEST_TEMPLATE, changed(sambanova={"data": []}), empty_not_believed, 1),
        ("a provider that could not be read has nothing deleted, and the others are",
         SELFTEST_TEMPLATE,
         changed(deepseek=leaky_401("deepseek"), groq=groq_without_fast),
         error_deletes_nothing_else, 2),
        ("a second run on the result finds nothing more to delete", SELFTEST_TEMPLATE,
         changed(groq=groq_without_fast), idempotent, 1),
        ("every NEW id comes with an entry to complete, modelled on its provider's own",
         SELFTEST_TEMPLATE, snippet_answers, snippets, 1),
        ("the commented-out form the summary documents is one the check reads as an entry",
         SELFTEST_TEMPLATE, snippet_answers, commented_form_is_read, 1),
        ("a provider whose entries disagree on the api_base is said to, next to the snippet",
         SELFTEST_TEMPLATE.replace("\nrouter_settings:\n", "\n  - model_name: flash-two\n"
                                   "    litellm_params:\n      model: gemini/gemini-9-flash-two\n"
                                   '      api_base: "https://selftest.invalid/openai/"\n'
                                   '      litellm_credential_name: "gemini-selftest"\n'
                                   "\nrouter_settings:\n"),
         changed(gemini=[{"models": base["gemini"][0]["models"] + [
             {"name": "models/gemini-9-flash-two", "supportedGenerationMethods": ["generateContent"]},
             {"name": "models/gemini-10-pro", "supportedGenerationMethods": ["generateContent"]}]}],
                 groq={"data": base["groq"]["data"] + [{"id": "vendor/new-fast", "active": True}]}),
         mixed_api_base_said, 1),
        ("snippets are dropped, findings kept, when the summary body would pass GitHub's limit",
         SELFTEST_TEMPLATE, changed(**many), snippets_dropped_when_too_long, 1),
        ("text from a catalogue cannot start a workflow command, mention anyone or make markup",
         SELFTEST_TEMPLATE, hostile_answers, hostile, 2),
        ("a catalogue that omits most of the ids the file holds for its provider is not believed",
         APPLY_TEMPLATE, listed_groq(("vendor/alpha", "vendor/beta", "vendor/shared", "vendor/solo")),
         too_short_not_believed, 1),
        ("three of seven, which is not more than half, are believed",
         APPLY_TEMPLATE, listed_groq(("vendor/alpha", "vendor/beta", "vendor/shared")),
         three_of_seven_believed, 1),
        ("the commented-out ids of a provider count among those the file holds for it",
         commented_groq, answers_listing(commented_groq, {
             ("groq", identifier) for identifier in
             ("vendor/alpha", "vendor/beta", "vendor/shared", "vendor/solo")}),
         commented_ids_count_as_held, 1),
        ("exactly half omitted, at least three of them, is believed: more than half is the line",
         eight_groq, answers_listing(eight_groq, {
             ("groq", identifier) for identifier in
             ("vendor/alpha", "vendor/beta", "vendor/shared", "vendor/extra")}),
         half_believed, 1),
        ("three omitted of four known is not believed: three is where the line is crossed",
         quartet, answers_listing(quartet, {
             ("groq", "vendor/q%d" % number) for number in (1, 2, 3)}),
         three_of_four_not_believed, 1),
        ("a provider with fewer than three ids is believed whatever share goes",
         APPLY_TEMPLATE, dict(answers_listing(APPLY_TEMPLATE), cerebras={"data": [{"id": "cb-c"}]}),
         small_provider_believed, 1),
    )


def run_online_apply_cases():
    failures = 0
    for purpose, text, answers, check, status in online_apply_cases():
        outputs = apply_run(text, answers)
        result = outputs[0]
        why = None
        if exit_status(result) != status:
            why = "exit status %d, expected %d" % (exit_status(result), status)
        else:
            why = check(*outputs)
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))
    return failures


def confirmation_cases():
    """(what the case proves, template, answers, a check on (result, new_text, report, summary, pr,
    commit) returning None when it holds and why not otherwise, the exit status expected): what a
    model that its provider's list omits is, once the provider has been asked for it."""
    def changed(**replaced):
        answers = selftest_answers()
        answers.update(replaced)
        return answers

    # Mistral's list without the model the template routes to, and the Gemini one likewise: each
    # still lists one other id, which is what the lookup is checked against.
    mistral_omitting = {"data": [{"id": "mistral-embed",
                                  "capabilities": {"completion_chat": False}}]}
    gemini_omitting = [{"models": [{"name": "models/text-embedding-9",
                                    "supportedGenerationMethods": ["embedContent"]}]}]

    def kept_and_said(label, config_name):
        def check(result, new_text, report, summary, pr, commit):
            if new_text != SELFTEST_TEMPLATE or pr is not None:
                return "a model its provider still serves was deleted"
            if any(finding["kind"] in ("retired", "gone")
                   for each in result["providers"] for finding in each["findings"]):
                return "a model its provider still serves is still a finding"
            if undeleted_count(result) != 0:
                return "a model that is not retired is counted as left to a person"
            block = report.split("SERVED")[1] if "SERVED" in report else ""
            if label not in block.split("\n\n")[0]:
                return "the report does not name the model as still served"
            section = summary.split("## Absents de la liste, mais toujours servis")
            if len(section) != 2 or "`%s` (`%s`)" % (label, config_name) not in section[1]:
                return "the summary does not name the model under the section for the served ones"
            return None
        return check

    def deleted_and_confirmed(result, new_text, report, summary, pr, commit):
        if "mistral/mistral-large-latest" in new_text or "model_name: large" in new_text:
            return "a model its provider says it does not know was not deleted"
        retired = [finding for each in result["providers"] for finding in each["findings"]
                   if finding["kind"] == "retired"]
        if len(retired) != 1 or retired[0].get("confirmed") is not True:
            return "the finding does not say that the provider confirmed the retirement"
        if "SERVED" in report:
            return "a deleted model is reported as still served"
        if pr is None or ("Interrogé sur ce modèle, le fournisseur répond qu'il n'existe pas."
                          not in " ".join(pr.split())):
            return "the pull request does not say that the provider was asked"
        return None

    def left_to_a_person(reason, french_reason=None):
        def check(result, new_text, report, summary, pr, commit):
            if new_text != SELFTEST_TEMPLATE or pr is not None:
                return "a deletion nobody confirmed was made"
            if undeleted_count(result) != 1:
                return "the model that was not deleted is not counted as left to a person"
            wanted = ("NOT DELETED, left to a person: its provider's list omits it, and asking the "
                      "provider for the model itself did not confirm that it is gone: " + reason)
            if wanted not in report:
                return "the report lacks %r" % wanted
            if "**non supprimé par le workflow** : la liste de son fournisseur l'omet" not in summary:
                return "the summary does not say, in French, that the workflow left it alone"
            if reason not in summary:
                return "the summary does not give the answer the provider made"
            return hostile_lines(report, summary) or (
                "a key reached the output"
                if any("SECRET" in (text or "") for text in (report, summary)) else None)
        return check

    def not_a_lookup_provider(result, new_text, report, summary, pr, commit):
        if "deepseek/deepseek-v9" in new_text:
            return "a retired model of a provider that cannot be asked was not deleted"
        retired = [finding for each in result["providers"] for finding in each["findings"]
                   if finding["kind"] == "retired"]
        if len(retired) != 1 or "confirmed" in retired[0] or "unconfirmed" in retired[0]:
            return "a provider that cannot be asked was given a confirmation"
        if pr is None or "Interrogé sur ce modèle" in pr:
            return "the pull request says a provider that cannot be asked was asked"
        return None

    return (
        ("a model the list omits but the provider serves is kept, and said to be served",
         SELFTEST_TEMPLATE,
         changed(mistral=mistral_omitting,
                 lookups={("mistral", "mistral-large-latest"): {"id": "mistral-large-latest"}}),
         kept_and_said("mistral/mistral-large-latest", "large"), 0),
        ("the same on Gemini, whose lookup is asked with the key in its own header",
         SELFTEST_TEMPLATE,
         changed(gemini=gemini_omitting,
                 lookups={("gemini", "gemini-9-flash"): {"name": "models/gemini-9-flash"}}),
         kept_and_said("gemini/gemini-9-flash", "flash"), 0),
        ("a model the provider says it does not know is deleted, and the pull request says it was asked",
         SELFTEST_TEMPLATE, changed(mistral=mistral_omitting), deleted_and_confirmed, 1),
        ("an answer that is not a 404 leaves the deletion to a person: HTTP 400",
         SELFTEST_TEMPLATE,
         changed(groq=GROQ_WITHOUT_FAST, lookups={("groq", "vendor/fast"): 400}),
         left_to_a_person("HTTP 400"), 1),
        ("an answer that is not a 404 leaves the deletion to a person: HTTP 503",
         SELFTEST_TEMPLATE,
         changed(groq=GROQ_WITHOUT_FAST, lookups={("groq", "vendor/fast"): 503}),
         left_to_a_person("HTTP 503"), 1),
        ("a lookup that fails on the network leaves the deletion to a person",
         SELFTEST_TEMPLATE,
         changed(groq=GROQ_WITHOUT_FAST,
                 lookups={("groq", "vendor/fast"): urllib.error.URLError("selftest-unreachable")}),
         left_to_a_person("network error: selftest-unreachable"), 1),
        ("a 200 that is not a model leaves the deletion to a person",
         SELFTEST_TEMPLATE,
         changed(groq=GROQ_WITHOUT_FAST, lookups={("groq", "vendor/fast"): ["not", "a", "model"]}),
         left_to_a_person("the answer is not an object"), 1),
        ("a 404 is not believed when the same route cannot find a model the list names",
         SELFTEST_TEMPLATE,
         changed(groq=GROQ_WITHOUT_FAST, lookups={("groq", "vendor/whisper-v9"): 404}),
         left_to_a_person("the lookup of the listed model vendor/whisper-v9 answered 404"), 1),
        ("nor when the list names no model of the same shape to try the route on",
         SELFTEST_TEMPLATE,
         changed(groq={"data": [{"id": "whisper-large-v9", "active": True}]}),
         left_to_a_person("no listed model of this shape to check the lookup against"), 1),
        ("a provider that cannot be asked about one model is deleted from as before",
         SELFTEST_TEMPLATE, changed(deepseek={"data": [{"id": "deepseek-other"}]}),
         not_a_lookup_provider, 1),
    )


def run_lookup_cases():
    """The lookup itself, apart from any template: the address it asks, the key it sends, how often
    it asks, and where it stops."""
    failures = 0

    def report_case(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    calls = []

    def listed_opener(url, headers):
        calls.append((url, dict(headers)))
        if url.rsplit("/", 1)[-1].startswith("listed"):
            return b'{"id": "x"}'
        raise http_error(404)

    headers = {"Authorization": "Bearer selftest-key-SECRET"}
    answer = ask_for(listed_opener, "groq", "vendor/a b?c#d", headers)
    expected = "https://api.groq.com/openai/v1/models/vendor/a%20b%3Fc%23d"
    report_case("an id is asked for with its slash kept and every character that would end the "
                "path encoded, and the key goes along",
                None if calls == [(expected, headers)] and answer == "absent"
                else "asked %r, answered %r" % (calls, answer))

    def finding(identifier, kind="retired"):
        return {"kind": kind, "id": identifier, "names": [identifier]}

    calls.clear()
    members = {"listed-plain", "vendor/listed-slashed", "other"}
    report = {"findings": [finding("gone-a"), finding("vendor/gone-b"), finding("gone-c"),
                           finding("new-one", kind="new"), finding("listed-plain")]}
    confirm_absences("mistral", report, {"members": members}, listed_opener, headers)
    asked = [url.split("/models/")[1] for url, _ in calls]
    report_case("the route is tried once per shape of id on a model the list names, and only the "
                "models the list omits are asked about",
                None if asked == ["listed-plain", "gone-a", "vendor/listed-slashed",
                                  "vendor/gone-b", "gone-c", "listed-plain"]
                else "asked %r" % asked)
    # "listed-plain" is a finding here too, because a list that names it and a finding that omits
    # it cannot both be true: the case is only about the order and the number of calls.

    calls.clear()
    report = {"findings": [finding("gone-%02d" % number) for number in range(LOOKUP_LIMIT + 4)]}
    confirm_absences("mistral", report, {"members": {"listed"}}, listed_opener, headers)
    confirmed = [each for each in report["findings"] if each.get("confirmed")]
    stopped = [each for each in report["findings"] if "too many to look up" in
               each.get("unconfirmed", "")]
    report_case("past the limit a provider is no longer asked, and what was not asked is left to a "
                "person",
                None if len(calls) == LOOKUP_LIMIT + 1 and len(confirmed) == LOOKUP_LIMIT
                and len(stopped) == 4 else "%d calls, %d confirmed, %d stopped"
                % (len(calls), len(confirmed), len(stopped)))

    # Without "--apply" nothing is refused, so the report itself says what the provider answered.
    answers = selftest_answers()
    answers.update(groq=GROQ_WITHOUT_FAST, lookups={("groq", "vendor/fast"): 400})
    result = run_online(SELFTEST_TEMPLATE, SELFTEST_KEYS, canned_opener(answers, []), "2026-01-01")
    text = render_text(result, "selftest")
    report_case("without --apply the report says that the provider's answer did not confirm it",
                None if ("not confirmed by asking the provider for the model itself: HTTP 400" in text
                         and "NOT DELETED" not in text)
                else "the report is %r" % text)

    calls.clear()
    report = {"findings": [finding("gone-a")]}
    confirm_absences("openrouter", report, {"members": {"listed"}}, listed_opener, headers)
    report_case("a provider whose API has no such lookup is not asked anything",
                None if not calls and "confirmed" not in report["findings"][0]
                and "unconfirmed" not in report["findings"][0] else "asked %r" % calls)
    return failures


def run_confirmation_cases():
    failures = 0
    for purpose, text, answers, check, status in confirmation_cases():
        outputs = apply_run(text, answers)
        result = outputs[0]
        if exit_status(result) != status:
            why = "exit status %d, expected %d" % (exit_status(result), status)
        else:
            why = check(*outputs)
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))
    return failures


# Every shape build_additions() reads: a provider with active entries only, one with commented-out ones
# only, in a run it shares with another provider under one reason, one with both, an entry whose key is
# a literal and one whose base is no https address, which no proposal may be modelled on, and a keyless
# gateway's, whose literal key is a marker and which blanks the Authorization header.
# "check_drift_publish_guard.py" plays the workflow's builder on it too.
ADDITIONS_TEMPLATE = """\
{% set has = {
  'Gemini': Artificial_Intelligence_LiteLLM_Gemini_API_key is string,
  'OpenRouter': Artificial_Intelligence_LiteLLM_OpenRouter_API_key is string
} %}
# drift-ignore: openrouter/vendor/set-aside:free -- turned down
credential_list:
  - credential_name: gemini
    credential_info: {}
    credential_values:
      api_key: "os.environ/GEMINI_API_KEY"
  - credential_name: cerebras
    credential_info: {}
    credential_values:
      api_key: "os.environ/CEREBRAS_API_KEY"
  - credential_name: sambanova
    credential_info: {}
    credential_values:
      api_key: "os.environ/SAMBANOVA_API_KEY"
  - credential_name: openrouter
    credential_info: {}
    credential_values:
      api_key: "os.environ/OPENROUTER_API_KEY"
  - credential_name: aion-labs
    credential_info: {}
    credential_values:
      api_key: "os.environ/AION_LABS_API_KEY"
  - credential_name: axforge
    credential_info: {}
    credential_values:
      api_key: "os.environ/AXFORGE_API_KEY"
  - credential_name: deepseek
    credential_info: {}
    credential_values:
      api_key: "os.environ/DEEPSEEK_API_KEY"
model_list:
{% if has.Gemini %}
  - model_name: gem-one
    litellm_params:
      model: gemini/gem-one
      litellm_credential_name: "gemini"

  # Served, but not routed to: paid only.
  # - model_name: gem-paid
  #   litellm_params:
  #     model: gemini/gem-paid
  #     litellm_credential_name: "gemini"
{% endif %}
  # Cerebras: not routed to, a bank card is required.
  # - model_name: cb-one
  #   litellm_params:
  #     model: cerebras/cb-one
  #     litellm_credential_name: "cerebras"
  #
  # - model_name: cb-two
  #   litellm_params:
  #     model: cerebras/cb-two
  #     litellm_credential_name: "cerebras"
  #
  # - model_name: sn-one
  #   litellm_params:
  #     model: openai/sn-one
  #     api_base: "https://api.sambanova.ai/v1"
  #     litellm_credential_name: "sambanova"

{% if has.OpenRouter %}
  - model_name: free-one
    litellm_params:
      model: openrouter/vendor/one:free
      litellm_credential_name: "openrouter"
{% endif %}
  - model_name: gw-one
    litellm_params:
      model: openai/vendor/gw-one:free
      api_base: "https://ai-gateway.kilo.ai/api/v1"
      api_key: "gw-no-key"
      extra_headers:
        Authorization: ""

  - model_name: aion-one
    litellm_params:
      model: openai/aion-labs/aion-one
      api_base: "https://api.aionlabs.ai/v1"
      litellm_credential_name: "aion-labs"

  - model_name: axforge-one
    litellm_params:
      model: openai/axforge-one
      api_base: "https://api.axforge.ai/v1"
      litellm_credential_name: "axforge"

  - model_name: literal-key
    litellm_params:
      model: groq/vendor/literal
      api_key: "not-from-the-environment"

  - model_name: plain-http
    litellm_params:
      model: deepseek/plain
      api_base: "http://deepseek.invalid/v1"
      litellm_credential_name: "deepseek"

router_settings:
  fallbacks:
    - flash:
        - gem-one
        - free-one
"""


def proposal_answers(text=SELFTEST_TEMPLATE):
    """Catalogues that list what "text" holds, and one NEW model of every provider: three free on
    OpenRouter -- one the ranking matches for certain, one it matches onto an entry whose name marks
    a variant, one it does not know --, Cerebras' with no entry of its provider to model one on, and
    one per provider of a spelling the pull requests do not write (it starts with two "~", or ends with
    "-"). The ranking also knows the Gemini one for certain, which does not make its free tier known. Kilo has
    two free ones, one the ranking matches for certain and one it does not know."""
    answers = answers_listing(text)
    fresh = openrouter_model("vendor/fresh:free")
    fresh["name"] = "Vendor: Fresh @bob <img src=x> `x` ::error:: (free)"
    answers["openrouter"]["data"] += [fresh, openrouter_model("~~vendor/odd:free"),
                                      openrouter_model("vendor/rough-cut:free"),
                                      openrouter_model("vendor/unmeasured:free")]
    answers["rankings"] = ranking_page(ranking_model("fresh", "Fresh", 40, 30, 200, 0.0),
                                       ranking_model("rough.cut", "Rough Cut (Reasoning)", 35, 25, 150, 0.0),
                                       ranking_model("gemini-10-pro", "Gemini 10 Pro", 60, 50, 100, 1.0),
                                       ranking_model("gateway-fresh", "Gateway Fresh", 45, 35, 110, 0.0))
    answers["gemini"][0]["models"] += [
        {"name": "models/gemini-10-pro", "displayName": "Gemini 10 Pro",
         "supportedGenerationMethods": ["generateContent"]},
        {"name": "models/gemini-odd-", "supportedGenerationMethods": ["generateContent"]}]
    answers["groq"]["data"].append({"id": "vendor/quick", "active": True, "owned_by": "Vendor"})
    answers["mistral"]["data"].append({"id": "magistral-9", "capabilities": {"completion_chat": True}})
    answers["deepseek"]["data"].append({"id": "deepseek-v10"})
    answers["sambanova"]["data"].append({"id": "SN-Two"})
    answers["cerebras"]["data"].append({"id": "cb-new"})
    answers["kilo"]["data"] += [kilo_model("vendor/gateway-fresh:free"), kilo_model("vendor/gateway-plain")]
    return answers


def proposal_run(text, answers, environment=RANKING_KEYS):
    result = run_online(text, environment, canned_opener(answers, []), "2026-01-01")
    return result, propose_additions(text, result)


def run_proposal_cases():
    """The two pull requests of additions: what is proposed in which, the files with the entries added,
    the bodies and their checklists, what the summary keeps, and what is refused."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    def ids(part):
        return [(item["provider"], item["id"]) for item in part["items"]]

    result, proposals = proposal_run(SELFTEST_TEMPLATE, proposal_answers())
    ready, to_verify = proposals["ready"], proposals["to_verify"]
    summary = render_summary(result, "selftest")
    unproposed = {(report["name"], finding["id"]): finding.get("unproposed") for report in result["providers"]
                  for finding in report["findings"] if finding["kind"] == "new"}
    missing = {(report["name"], finding["id"]): [what for what, _ in finding.get("missing", [])]
               for report in result["providers"] for finding in report["findings"] if finding["kind"] == "new"}
    marked = {item["id"] for item in ready["items"] if item.get("unmeasured")}
    judged("a model the run knows its free tier of is ready, a figure or none; one with a fact missing, whatever its "
           "provider, is to verify",
           first_wrong(
               (ids(ready) == [("openrouter", "vendor/fresh:free"), ("openrouter", "vendor/rough-cut:free"),
                               ("openrouter", "vendor/unmeasured:free"), ("kilo", "vendor/gateway-fresh:free"),
                               ("kilo", "vendor/gateway-plain")],
                "ready: %r" % ids(ready)),
               (ids(to_verify) == [("sambanova", "SN-Two"), ("gemini", "gemini-10-pro"), ("groq", "vendor/quick"),
                                   ("mistral", "magistral-9"), ("deepseek", "deepseek-v10")],
                "to verify: %r" % ids(to_verify)),
               ([item["name"] for item in to_verify["items"]] == [
                   "sn-two-sambanova", "gemini-10-pro", "quick-groq", "magistral-9", "deepseek-v10-direct"],
                "the names are %r" % [item["name"] for item in to_verify["items"]]),
               (missing[("openrouter", "vendor/fresh:free")] == [], "the ready model misses %r"
                % missing[("openrouter", "vendor/fresh:free")]),
               (missing[("openrouter", "vendor/rough-cut:free")] == [], "an approximate match holds a model back"),
               (missing[("openrouter", "vendor/unmeasured:free")] == [], "an unmeasured model is held back"),
               (marked == {"vendor/rough-cut:free", "vendor/unmeasured:free", "vendor/gateway-plain"},
                "the models marked as not measured are %r" % marked),
               (missing[("gemini", "gemini-10-pro")] == ["free"], "a certain match made a free tier known"),
               (missing[("kilo", "vendor/gateway-fresh:free")] == [], "the ready Kilo model misses %r"
                % missing[("kilo", "vendor/gateway-fresh:free")]),
               (missing[("kilo", "vendor/gateway-plain")] == [], "an unmeasured Kilo model is held back"),
               (ready["complete"] and to_verify["complete"], "a kind is said incomplete")))
    judged("a model of a provider with no entry, or of a spelling the file is not written with, is left to the summary",
           first_wrong(
               ("aucune entrée de ce fournisseur" in (unproposed.get(("cerebras", "cb-new")) or ""),
                "cerebras: %r" % unproposed.get(("cerebras", "cb-new"))),
               ("forme" in (unproposed.get(("openrouter", "~~vendor/odd:free")) or ""), "the odd id was proposed"),
               ("forme" in (unproposed.get(("gemini", "gemini-odd-")) or ""), "the odd Gemini id was proposed"),
               ("`cerebras/cb-new`" in summary and "pas proposé par pull request" in summary,
                "the summary does not list what is not proposed"),
               ("vendor/fresh:free" not in summary and "gemini-10-pro" not in summary and "rough-cut" not in summary
                and "gateway-fresh" not in summary and "gateway-plain" not in summary,
                "the summary still lists a proposed model"),
               ("## Ajouts proposés par pull request" in summary and ": 5 modèles." in summary
                and "comment l'obtenir : 5 modèles." in summary, "the summary does not point at the pull requests"),
               (exit_status(result) == 1 and left_outside_pull_requests(result), "the status moved, or what no "
                "pull request carries is not said to be left outside them")))
    added = [line for line in difflib.ndiff(SELFTEST_TEMPLATE.split("\n"), to_verify["text"].split("\n"))
             if line.startswith(("+ ", "- "))]
    judged("each entry follows its provider's last entry, modelled on it, active or commented out like it",
           first_wrong(
               (not any(line.startswith("- ") for line in added), "a line of the file was changed: %r" % added[:3]),
               ('      litellm_credential_name: "openrouter-selftest"\n\n  # Proposed by the drift run '
                'on 2026-01-01: listed free by "openrouter.ai/api/v1/models" that day.\n  - model_name: fresh-free\n'
                '    model_info:\n      access_groups: ["LLM", "Public-Data-Only"]\n'
                '    litellm_params:\n      model: openrouter/vendor/fresh:free\n'
                '      litellm_credential_name: "openrouter-selftest"\n' in ready["text"],
                "the OpenRouter entry is not after free-one"),
               ("fresh-free" not in ready["text"].split("\nrouter_settings:")[1], "a ready model was placed"),
               ('      extra_headers:\n        Authorization: ""\n\n  # Proposed by the drift run on 2026-01-01: '
                'listed free by "ai-gateway.kilo.ai/api/v1/models" that day.\n  - model_name: gateway-fresh-kilo\n'
                '    model_info:\n      access_groups: ["LLM", "Public-Data-Only"]\n'
                '    litellm_params:\n      model: openai/vendor/gateway-fresh:free\n'
                '      max_retries: 0\n      api_base: "https://ai-gateway.kilo.ai/api/v1"\n      api_key: "kilo-selftest-marker"\n'
                '      extra_headers:\n        Authorization: ""\n' in ready["text"],
                "the Kilo entry is not after kilo-one, with its marker and the header that blanks Authorization"),
               ("  - model_name: gateway-plain-kilo\n" in ready["text"]
                and ready["text"].count('Authorization: ""') == 3 and to_verify["text"].count('Authorization: ""') == 1,
                "the Kilo entry is wrong, or another entry lost its header"),
               ('  #     litellm_credential_name: "sambanova-selftest"\n\n  # Not routed to: proposed by the '
                'drift run on 2026-01-01, its free tier on SambaNova not verified yet.\n'
                '  # - model_name: sn-two-sambanova\n  #   model_info:\n  #     access_groups: ["LLM", "Public-Data-Only"]\n'
                '  #   litellm_params:\n  #     model: openai/SN-Two\n'
                '  #     max_retries: 0\n  #     api_base: "https://api.sambanova.ai/v1"\n' in to_verify["text"],
                "the SambaNova entry is not a commented-out one after sn-one, with its base"),
               ("  - model_name: quick-groq\n    model_info:\n      access_groups: [\"LLM\", \"Public-Data-Only\"]\n"
                "    litellm_params:\n      model: groq/vendor/quick\n"
                '      litellm_credential_name: "groq-selftest"' in to_verify["text"], "the Groq entry is wrong"),
               (addition_problem(SELFTEST_TEMPLATE, to_verify["text"], to_verify["items"]) is None
                and addition_problem(SELFTEST_TEMPLATE, ready["text"], ready["items"]) is None,
                "a file built does not read back")))
    body = to_verify["body"]

    def section(text, heading):
        return text.split(heading)[1].split("\n### ")[0].split("\n## ")[0] if heading in text else ""

    gemini = section(body, "### `gemini/gemini-10-pro`")
    samba = section(body, "### `openai/SN-Two`")
    rough = section(ready["body"], "### `openrouter/vendor/rough-cut:free`")
    unmeasured = section(ready["body"], "### `openrouter/vendor/unmeasured:free`")
    judged("the draft says, for each model, which page to open, what to look for, how to read the catalogue, "
           "what comment to write and what line sets it aside",
           first_wrong(
               (body.startswith("**Brouillon : à ne pas fusionner"), "the body does not start with the warning"),
               ("- [ ] **Gratuité.** Ouvrir <https://ai.google.dev/gemini-api/docs/pricing>" in gemini
                and "« Free Tier »" in gemini, "the Gemini page or what to look for is missing"),
               ('docker exec "$(docker ps --quiet --filter name=litellm | head -n 1)" python3 -c \'' in gemini
                and 'os.environ["GEMINI_API_KEY_SELFTEST"]' in gemini
                and "https://generativelanguage.googleapis.com/v1beta/models/gemini-10-pro" in gemini,
                "the Gemini command does not read the model with the key of the container"),
               ("python3 -c 'import json" in samba and '== "SN-Two"' in samba and "docker" not in samba,
                "the SambaNova command is not a keyless read of its list"),
               ('# Free per "ai.google.dev/gemini-api/docs/pricing", checked 2026-01-01' in gemini,
                "the comment to write is missing"),
               ('# Not routed to: <la raison>, per "cloud.sambanova.ai/plans", checked 2026-01-01.' in samba,
                "the commented-out entry's reason to write is missing"),
               ('# drift-ignore: gemini/gemini-10-pro -- not free per "ai.google.dev/gemini-api/docs/pricing" '
                "(read 2026-01-01)" in gemini, "the drift-ignore line is missing"),
               ("SECRET" not in body, "a key reached the body"),
               (body.endswith(PROPOSAL_SIGNATURE), "the body is not signed")))
    judged("a ready chat model a ranking matches only approximately, or knows not at all, is written all the same, said "
           "not measured, in no checklist and with no line to set it aside",
           first_wrong(
               ("**Ce qui manque**" not in rough and "- [ ]" not in rough and "drift-ignore" not in rough,
                "the approximate match holds a model back: %s" % rough[:900]),
               ("Classement : intelligence 35.0" in rough and "rapproché par l'identifiant : à vérifier" in rough
                and "**Non mesuré** : ni Artificial Analysis ni Epoch AI n'a de chiffre sûr pour lui" in rough,
                "an approximate match is not said not to be a figure: %s" % rough[:900]),
               ("- Gratuité : lue dans <https://openrouter.ai/api/v1/models>, le 2026-01-01." in rough
                and "not free per" not in rough, "its free tier is to check"),
               ("Artificial Analysis : aucune entrée du classement ne s'écrit comme lui." in unmeasured
                and "Epoch AI : archive non lue à cette exécution." in unmeasured
                and "**Non mesuré**" in unmeasured and "en queue des membres gratuits" in unmeasured
                and "drift-ignore" not in unmeasured and "- [ ]" not in unmeasured,
                "the unmeasured model is not said so: %s" % unmeasured[:900]),
               ("non mesuré" in ready["routing"].lower() if "routing" in ready else True,
                "the row of the unmeasured model does not say it")))
    vbody = ready["body"]
    judged("the ready pull request names what it read, places nothing, and says the places are under revision",
           first_wrong(
               ("<https://openrouter.ai/api/v1/models?output_modalities=all>" in vbody, "the catalogue is not named"),
               ("- Gratuité : lue dans <https://openrouter.ai/api/v1/models>, le 2026-01-01." in vbody
                and "rapprochement sûr." in vbody and "sans marque de variante entre parenthèses" in vbody
                and "**non mesuré**" in vbody and "Epoch AI" in vbody,
                "the facts it holds are not said"),
               ("**suggestions, calculées sur le classement actuel, qui est en cours de révision**" in vbody
                and "aucune cascade" in vbody, "the places are not said to be suggestions under revision"),
               ("drift-ignore: openrouter/vendor/fresh:free" not in vbody, "a ready model is set aside"),
               ("- [ ]" not in vbody, "the ready pull request has a checklist"),
               # The signature is the one link a body writes on purpose; the summary links pricing pages.
               (hostile_lines(vbody.replace(PROPOSAL_SIGNATURE, ""), body.replace(PROPOSAL_SIGNATURE, "")) is None,
                str(hostile_lines(vbody.replace(PROPOSAL_SIGNATURE, ""), body.replace(PROPOSAL_SIGNATURE, "")))),
               ("@bob" not in summary and "<img" not in summary and "::error" not in summary, "markup reached the summary"),
               (vbody.endswith(PROPOSAL_SIGNATURE), "the body is not signed")))
    judged("the commits say what they add, in English, under the summary",
           first_wrong(
               (ready["commit"].startswith("Propose the new LiteLLM models the drift check knows everything "
                                           "of (#346)\n\n"), "the ready subject is wrong"),
               (to_verify["commit"].startswith("Propose the new LiteLLM models a person has to check before adding "
                                               "(#346)\n\n") and "openai/SN-Two" in to_verify["commit"],
                "the subject or the models are wrong: %s" % to_verify["commit"][:300])))

    # Decided: merged, or set aside. Neither comes back.
    merged = proposals["to_verify"]["text"]
    ignored = SELFTEST_TEMPLATE.replace(
        "  # drift-ignore: openrouter/vendor/noise:free", "  # drift-ignore: openrouter/vendor/fresh:free -- "
        "turned down\n  # drift-ignore: openrouter/vendor/noise:free")
    again, again_proposals = proposal_run(merged, proposal_answers())
    aside, aside_proposals = proposal_run(ignored, proposal_answers())
    judged("a model merged, or set aside by drift-ignore, is never proposed again",
           first_wrong(
               (ids(again_proposals["to_verify"]) == [], "merged models came back: %r" % ids(again_proposals["to_verify"])),
               (ids(again_proposals["ready"]) == ids(ready), "the other kind moved"),
               (ids(aside_proposals["ready"]) == ids(ready)[1:],
                "a model set aside came back, or the other one of its kind moved"),
               (len(aside_proposals["to_verify"]["items"]) == 5, "the other kind moved")))

    # Partial, and unreadable.
    partial, partial_proposals = proposal_run(SELFTEST_TEMPLATE, proposal_answers(),
                                              dict(RANKING_KEYS, MODEL_DRIFT_GROQ_API_KEY=""))
    unranked, unranked_proposals = proposal_run(SELFTEST_TEMPLATE, proposal_answers(), SELFTEST_KEYS)
    failed, failed_proposals = proposal_run(SELFTEST_TEMPLATE, dict(proposal_answers(), rankings=http_error(500)))
    unreadable = run_online("model_list: [unclosed\n", SELFTEST_KEYS, canned_opener(proposal_answers(), []),
                            "2026-01-01")
    nothing = propose_additions("model_list: [unclosed\n", unreadable)
    judged("a catalogue not read leaves its kind incomplete, and a file not read proposes nothing",
           first_wrong(
               (not partial_proposals["ready"]["complete"] and not partial_proposals["to_verify"]["complete"],
                "a Groq whose key is missing leaves its rate-limits page unread, which the ready pull request needs"),
               (proposal_run(SELFTEST_TEMPLATE, proposal_answers(), dict(RANKING_KEYS, MODEL_DRIFT_GEMINI_API_KEY=""))[1][
                   "ready"]["complete"], "a provider whose free tier is no page's leaves the ready kind incomplete"),
               (("groq", "vendor/quick") not in ids(partial_proposals["to_verify"]), "an unread model was proposed"),
               (not failed_proposals["ready"]["complete"] and failed_proposals["to_verify"]["complete"],
                "a ranking that failed leaves the ready pull request complete"),
               (unranked_proposals["ready"]["complete"] and ids(unranked_proposals["ready"]) == []
                and ("openrouter", "vendor/fresh:free") in ids(unranked_proposals["to_verify"]),
                "without the ranking a model is still ready"),
               (nothing == {"ready": {"complete": False, "items": []}, "to_verify": {"complete": False, "items": []}},
                "an unreadable file proposed something: %r" % nothing)))

    # A model the file cannot take costs that model alone, and the pull request it was refused from is not closed over
    # having nothing left; where no model is refused alone, the set is refused whole.
    real_problem = drift.addition_problem
    try:
        drift.addition_problem = lambda text, new_text, items: "made up for the case" if any(
            item["name"] == "quick-groq" for item in items) else real_problem(text, new_text, items)
        refused_result, refused_proposals = proposal_run(SELFTEST_TEMPLATE, proposal_answers())
        drift.addition_problem = lambda text, new_text, items: "made up for the case" if len(items) > 1 else real_problem(
            text, new_text, items)
        _, summed_proposals = proposal_run(SELFTEST_TEMPLATE, proposal_answers())
    finally:
        drift.addition_problem = real_problem
    refused_reason = next((finding.get("unproposed") for report in refused_result["providers"] for finding in report["findings"]
                           if (report["name"], finding["id"]) == ("groq", "vendor/quick")), None)
    judged("a model the file cannot take is set aside alone, with its reason, the others proposed, and its kind said "
           "incomplete; a set no model of which is refused alone is refused whole",
           first_wrong(
               (ids(refused_proposals["to_verify"]) == [("sambanova", "SN-Two"), ("gemini", "gemini-10-pro"),
                                                        ("mistral", "magistral-9"), ("deepseek", "deepseek-v10")],
                "to verify: %r" % ids(refused_proposals["to_verify"])),
               ("ne se relit pas" in (refused_reason or "") and "made up for the case" in (refused_reason or ""),
                "the model set aside says %r" % refused_reason),
               (not refused_proposals["to_verify"]["complete"], "the kind a model was set aside from is said complete"),
               (refused_proposals["ready"]["complete"] and ids(refused_proposals["ready"]) == ids(ready),
                "the other kind changed"),
               (summed_proposals["ready"]["items"] == [] and summed_proposals["to_verify"]["items"] == []
                and not summed_proposals["ready"]["complete"] and not summed_proposals["to_verify"]["complete"],
                "a set refused as a sum was proposed, or said complete")))

    # The ranking: a model matched for certain is ready, with its suggested places; one the ranking does
    # not know is to verify, not placed, with its line; and the summary ranks neither.
    measured = ranking_answers(ranking_model("gem-top-model", "Gem Top Model", 70, 60, 100, 2.0),
                               ranking_model("groq-mid-model", "Groq Mid Model", 50, 45, 300, 0.5),
                               ranking_model("free-low-model", "Free Low Model", 30, 20, 200, 0.0),
                               ranking_model("fresh-model", "Fresh Model", 55, 70, 250, 1.5),
                               openrouter_extra=[("vendor/fresh-model:free", "Vendor: Fresh Model (free)"),
                                                 ("vendor/mystery-thing:free", "Vendor: Mystery")])
    ranked = run_online(RANKING_TEMPLATE, RANKING_KEYS, canned_opener(measured, []), "2026-01-01")
    ranked_proposals = propose_additions(RANKING_TEMPLATE, ranked)
    vbody = ranked_proposals["ready"]["body"]
    fresh = section(vbody, "### `openrouter/vendor/fresh-model:free`")
    mystery = section(vbody, "### `openrouter/vendor/mystery-thing:free`")
    judged("a model matched for certain is ready with its places, an unmeasured one is ready too, said not measured and not placed",
           first_wrong(
               ("- Classement : intelligence 55.0, code 70.0, vitesse 250.0" in fresh
                and "rapprochement sûr" in fresh, "the figures are missing: %s" % fresh[:600]),
               ("  - `flash` : avant `groq-mid`" in fresh and "  - `code` : avant `gem-top`" in fresh,
                "the places are missing"),
               ("drift-ignore" not in fresh, "a measured model is offered a line to set it aside"),
               ("Artificial Analysis : aucune entrée du classement ne s'écrit comme lui" in mystery
                and "**Non mesuré**" in mystery and "en queue des membres gratuits" in mystery
                and "drift-ignore: openrouter/vendor/mystery-thing:free" not in mystery,
                "the unmeasured model is placed, or offered a line to set it aside: %s" % mystery[:600]),
               ("**approximatif**" in vbody, "the caveat of the matching is missing"),
               ("## Classement des nouveaux modèles" not in render_summary(ranked, "selftest"),
                "the summary still ranks the proposed models"),
               (not left_outside_pull_requests(ranked) and exit_status(ranked) == 1
                and "Aucune dérive." in render_summary(ranked, "selftest"),
                "a run whose only news is proposed says something is left outside the pull requests")))

    # The caps: entries per pull request, and the size of a body.
    many = answers_listing(RANKING_TEMPLATE)
    many["openrouter"]["data"] += [openrouter_model("vendor/m%02d:free" % number) for number in range(30)]
    capped_result = run_online(RANKING_TEMPLATE, SELFTEST_KEYS, canned_opener(many, []), "2026-01-01")
    capped_proposals = propose_additions(RANKING_TEMPLATE, capped_result)
    capped = capped_proposals["to_verify"]
    left = [finding.get("unproposed") for report in capped_result["providers"] for finding in report["findings"]
            if finding.get("unproposed")]
    # The section of what no entry is made of comes after the entries are chosen, and a body too long
    # for its entries alone is what loses one.
    carried_section = capped["body"][capped["body"].find(UNCARRIED_HEADING):capped["body"].find("## Classement")]
    kept_limit = drift.BODY_LIMIT
    try:
        drift.BODY_LIMIT = len(capped["body"]) - len(carried_section) - 1
        shrunk_result = run_online(RANKING_TEMPLATE, SELFTEST_KEYS, canned_opener(many, []), "2026-01-01")
        shrunk = propose_additions(RANKING_TEMPLATE, shrunk_result)
        # Room for the section without its entries to complete, and not with them.
        bare = "\n".join(carried_sections(capped_result, "to_verify", None, False)) + "\n"
        drift.BODY_LIMIT = len(capped["body"]) - len(carried_section) + len(bare) + 10
        bare_result = run_online(RANKING_TEMPLATE, SELFTEST_KEYS, canned_opener(many, []), "2026-01-01")
        bared = propose_additions(RANKING_TEMPLATE, bare_result)["to_verify"]
        bare_limit = drift.BODY_LIMIT
    finally:
        drift.BODY_LIMIT = kept_limit
    bare_section = bared["body"][bared["body"].find(UNCARRIED_HEADING):bared["body"].find("## Classement")]
    judged("a pull request carries %d entries at most, and fewer when its body would be too long" % PROPOSAL_LIMIT,
           first_wrong(
               (len(capped["items"]) == PROPOSAL_LIMIT, "it carries %d" % len(capped["items"])),
               (len(left) == 30 - PROPOSAL_LIMIT and all("au-delà des 25" in reason for reason in left),
                "the rest is not left to the summary: %r" % left[:2]),
               (0 < len(shrunk["to_verify"]["items"]) < PROPOSAL_LIMIT
                and len(shrunk["to_verify"]["body"]) <= len(capped["body"]) - len(carried_section) - 1,
                "a body too long was not shortened"),
               (carried_section.startswith(UNCARRIED_HEADING) and carried_section.count("```yaml") == 5
                and all("`openrouter/vendor/m%02d:free`" % number in carried_section for number in range(25, 30))
                and "au-delà des 25 entrées" in carried_section,
                "the models past the cap are not in the body of the one to verify, with their entry and why"),
               (len(bared["items"]) == PROPOSAL_LIMIT and bare_section.startswith(UNCARRIED_HEADING)
                and "```yaml" not in bare_section and "`openrouter/vendor/m29:free`" in bare_section
                and len(bared["body"]) <= bare_limit,
                "a section too long with its entries to complete is not kept without them"),
               (any("dépasserait la taille" in (finding.get("unproposed") or "") for report in shrunk_result["providers"]
                    for finding in report["findings"]), "what was dropped does not say why")))

    # What the job that writes refuses, refused here first.
    for purpose, items, kind, needle in (
            ("an id spelt otherwise", [{"provider": "openrouter", "id": "vendor/x:free\n- evil", "name": "x-free"}],
             "ready", "spelt like one"),
            ("a name spelt otherwise", [{"provider": "openrouter", "id": "vendor/x:free", "name": "X_Free"}],
             "ready", "spelt like the file's"),
            ("a name that is a word of the file", [{"provider": "openrouter", "id": "vendor/x:free", "name": "flash"}],
             "ready", "already a word"),
            ("a provider this does not read", [{"provider": "__proto__", "id": "vendor/x:free", "name": "x-free"}],
             "ready", "names no provider"),
            ("a model of a provider whose API does not state its free tier as ready",
             [{"provider": "gemini", "id": "gemini-x", "name": "gemini-x"}], "ready", "free tier, and only"),
            ("an OpenRouter id without \":free\", even to verify",
             [{"provider": "openrouter", "id": "vendor/x", "name": "x-free"}], "to_verify", 'does not end in ":free"'),
            ("an item with a key more", [{"provider": "openrouter", "id": "vendor/x:free", "name": "x-free",
                                           "api_key": "os.environ/X"}], "ready", "is not {provider, id, name}"),
            ("a provider with no entry to model one on", [{"provider": "cerebras", "id": "cb-x", "name": "cb-x-cerebras"}],
             "to_verify", "no entry of cerebras")):
        problem = build_additions(SELFTEST_TEMPLATE, "2026-01-01", kind, items)[1]
        judged("the entries are refused: %s" % purpose,
               None if problem and needle in problem else "refused for %r" % problem)

    # The file as written: where an entry goes, and what it may not be modelled on.
    mini = ADDITIONS_TEMPLATE
    cerebras, _ = build_additions(mini, "2026-01-01", "to_verify", [
        {"provider": "cerebras", "id": "cb-three", "name": "cb-three-cerebras"}])
    judged("an entry of a provider with commented-out entries only follows the whole run, commented out",
           None if cerebras and ('  #     litellm_credential_name: "sambanova"\n\n  # Not routed to: proposed '
                                 "by the drift run on 2026-01-01, its free tier on Cerebras not verified "
                                 "yet.\n  # - model_name: cb-three-cerebras\n" in cerebras)
           and addition_problem(mini, cerebras, [{"provider": "cerebras", "id": "cb-three",
                                                  "name": "cb-three-cerebras"}]) is None
           else "it was not written after sn-one: %r" % (cerebras or "")[-900:])
    for purpose, base, kind, items, needle in (
            ("an id already a commented-out entry", mini, "to_verify",
             [{"provider": "cerebras", "id": "cb-two", "name": "fresh-cerebras"}], "is already an entry"),
            ("an id set aside by drift-ignore", mini, "ready",
             [{"provider": "openrouter", "id": "vendor/set-aside:free", "name": "fresh-free"}], "drift-ignore"),
            ("an entry whose key is not read through a credential", mini, "to_verify",
             [{"provider": "groq", "id": "vendor/fresh", "name": "fresh-groq"}], "does not read its key through a credential"),
            ("an entry whose base is not https", mini, "to_verify",
             [{"provider": "deepseek", "id": "fresh", "name": "fresh-direct"}], "not a plain https address"),
            ("carriage returns", mini.replace("\n", "\r\n"), "ready",
             [{"provider": "openrouter", "id": "vendor/x:free", "name": "x-free"}], "plain line feeds"),
            ("more items than a pull request carries", mini, "ready",
             [{"provider": "openrouter", "id": "vendor/m%d:free" % number, "name": "m%d-free" % number}
              for number in range(PROPOSAL_LIMIT + 1)], "more than %d" % PROPOSAL_LIMIT),
            ("an id ending in a colon", mini, "ready",
             [{"provider": "openrouter", "id": "vendor/x:free:", "name": "x-free"}], "spelt like one")):
        problem = build_additions(base, "2026-01-01", kind, items)[1]
        judged("the entries are refused: %s" % purpose,
               None if problem and needle in problem else "refused for %r" % problem)
    entry_text = ("\n  - model_name: stray\n    litellm_params:\n      model: groq/vendor/stray\n"
                  '      litellm_credential_name: "groq-selftest"\n')
    reasonless = SELFTEST_TEMPLATE.replace("\nrouter_settings:", "\n  # - model_name: stray\n  #   litellm_params:\n"
                                           "  #     model: groq/vendor/stray\n\nrouter_settings:")
    judged("a file that does not read back as the file plus the proposed entries is refused",
           first_wrong(
               ("gives no reason" in (addition_problem(SELFTEST_TEMPLATE, reasonless, []) or ""),
                "a commented-out entry without its reason was let through"),
               ("not the file's and the proposed ones" in (addition_problem(
                   SELFTEST_TEMPLATE, SELFTEST_TEMPLATE.replace("\nrouter_settings:", entry_text + "\nrouter_settings:"),
                   []) or ""), "an entry nobody proposed was let through")))
    taken = set(WORD.findall(SELFTEST_TEMPLATE))
    names = [addition_name("openrouter", identifier, taken)
             for identifier in ("vendor/same:free", "other/same:free", "third/same:free", "x/" + "y" * 150 + ":free")]
    judged("each name is free and spelt like the file's, a long one cut",
           None if names[:3] == ["same-free", "same-free-openrouter", "same-free-new"]
           and len(names[3]) <= ADDITION_NAME_LIMIT and ADDITION_NAME.fullmatch(names[3]) else "names %r" % names)

    # The summary keeps what the files break, and the commands read the right header and route.
    broken = SELFTEST_TEMPLATE.replace("  # Served at $0, but not routed to: a guardrail, not a generator.\n", "")
    rules = run_online(broken, SELFTEST_KEYS, canned_opener(dict(answers_listing(broken), openrouter={"data": [
        openrouter_model(i) for i in ("vendor/one:free", "vendor/paid-one", "vendor/paid-two",
                                      "vendor/guardrail:free", "vendor/new-one:free")]}), []), "2026-01-01")
    propose_additions(broken, rules)
    groq = to_verify["body"].split("### `groq/vendor/quick`")[1].split("\n### ")[0]
    judged("a file that breaks a rule is left outside the pull requests, whatever is proposed; each command its own header",
           first_wrong(
               (rules["rules"] and proposed(rules, "openrouter", "vendor/new-one:free") and left_outside_pull_requests(rules)
                and "Aucune dérive." not in render_summary(rules, "selftest"),
                "the summary would say there is no drift over a broken rule"),
               ('"Authorization": "Bearer " + os.environ["GROQ_API_KEY_SELFTEST"]' in groq
                and "x-goog-api-key" not in groq and "https://api.groq.com/openai/v1/models/vendor/quick" in groq,
                "the Groq command is wrong"),
               ("models/a%3Ab" in catalogue_command("gemini", "a:b", "GEMINI_API_KEY"),
                "an id is not quoted in its route")))

    # A model the ranking knows without a figure is not placed either.
    blank = ranking_answers(ranking_model("gem-top-model", "Gem Top Model", 70, 60, 100, 2.0),
                            ranking_model("blank-model", "Blank Model"),
                            openrouter_extra=[("vendor/blank-model:free", "Vendor: Blank Model (free)")])
    blanked = run_online(RANKING_TEMPLATE, RANKING_KEYS, canned_opener(blank, []), "2026-01-01")
    blank_proposals = propose_additions(RANKING_TEMPLATE, blanked)
    blank_body = blank_proposals["ready"]["body"]
    judged("a model the ranking knows with no figure is ready all the same, not placed by a figure, said not measured, and never offered a line to set it aside",
           first_wrong(
               (len(blank_proposals["ready"]["items"]) == 1 and blank_proposals["ready"]["items"][0].get("unmeasured")
                and blank_proposals["to_verify"]["items"] == [], "a model with no figure is held back"),
               ("Artificial Analysis : le classement le connaît, sans aucun chiffre" in blank_body
                and "**Non mesuré**" in blank_body
                and "drift-ignore: openrouter/vendor/blank-model:free" not in blank_body, "it was placed, or offered a line to set it aside"),
               ("Aucune dérive." in render_summary(blanked, "selftest"),
                "a summary whose only news is proposed does not say there is no drift")))

    # A certain match, and nothing else, makes a model ready: not one by name after the id found two
    # entries, not one with no ranking at all, which the body says.
    twins = ranking_answers(ranking_model("twin-x", "Twin X Prime", 40, 30, 200, 0.0),
                            ranking_model("twin.x", "Other Twin", 20, 10, 100, 0.0),
                            openrouter_extra=[("vendor/twin-x:free", "Vendor: Twin X Prime (free)")])
    twinned = run_online(RANKING_TEMPLATE, RANKING_KEYS, canned_opener(twins, []), "2026-01-01")
    twin_proposals = propose_additions(RANKING_TEMPLATE, twinned)
    unread = section(unranked_proposals["to_verify"]["body"], "### `openrouter/vendor/fresh:free`")
    judged("a match by name after the id found two entries is not a figure; an unread ranking is said so",
           first_wrong(
               (len(twin_proposals["ready"]["items"]) == 1 and twin_proposals["ready"]["items"][0].get("unmeasured")
                and twin_proposals["to_verify"]["items"] == []
                and "rapproché par le nom : à vérifier" in twin_proposals["ready"]["body"]
                and "**Non mesuré**" in twin_proposals["ready"]["body"],
                "a match by name is a figure"),
               ("**Non placé** : ni Artificial Analysis ni Epoch AI n'a été lu" in unread
                and "- [ ] **Classement.**" in unread and "en queue des membres gratuits" in unread
                and "drift-ignore: openrouter/vendor/fresh:free" not in unread,
                "an unread ranking is not said, or the model is offered a line to set it aside: %s" % unread[:600])))
    # What "certain" means, case by case: the same model spelt with other punctuation, by its slug or by
    # its name, is certain; two entries that spell alike, a digit apart, or a variant are not.
    certainty = ranking_answers(
        ranking_model("lfm3-1-7b", "LFM3-1.7B", 30, 20, 300, 0.0),
        ranking_model("amazon-nova-lite-v1", "Nova Lite", 30, 20, 300, 0.0),
        ranking_model("dup-model", "Dup Model", 30, 20, 300, 0.0),
        ranking_model("dup.model", "Another", 31, 21, 301, 0.0),
        ranking_model("cutter", "Cutter (Max)", 30, 20, 300, 0.0),
        ranking_model("mid-paren", "Mid (2026) Paren", 30, 20, 300, 0.0),
        openrouter_extra=[("liquid/lfm-3-1.7b:free", "LiquidAI: LFM3-1.7B (free)"),
                          ("liquid/lfm-3-1.8b:free", "LiquidAI: LFM3-1.8B (free)"),
                          ("vendor/nova-lite:free", "Vendor: Nova Lite (free)"),
                          ("vendor/dup_model:free", "Vendor: Dupe (free)"),
                          ("vendor/cutter:free", "Vendor: Cutter (free)"),
                          ("vendor/mid-paren:free", "Vendor: Mid Paren (free)")])
    certain_result = run_online(RANKING_TEMPLATE, RANKING_KEYS, canned_opener(certainty, []), "2026-01-01")
    certain_proposals = propose_additions(RANKING_TEMPLATE, certain_result)
    unmeasured_ids = {item["id"] for item in certain_proposals["ready"]["items"] if item.get("unmeasured")}
    cutter = section(certain_proposals["ready"]["body"], "### `openrouter/vendor/cutter:free`")
    judged("a figure is sure on punctuation, by slug or by name, and only on one entry with no variant; every other is ready, not measured",
           first_wrong(
               (len(ids(certain_proposals["ready"])) == 6 and certain_proposals["to_verify"]["items"] == [],
                "ready: %r" % ids(certain_proposals["ready"])),
               (unmeasured_ids == {"liquid/lfm-3-1.8b:free", "vendor/dup_model:free", "vendor/cutter:free"},
                "the models not measured are %r" % sorted(unmeasured_ids)),
               ("rapproché par l'identifiant : à vérifier" in cutter and "**Non mesuré**" in cutter,
                "a variant's figures are said to come from a certain match")))
    commented_only = ADDITIONS_TEMPLATE.replace(
        "  - model_name: free-one\n    litellm_params:\n      model: openrouter/vendor/one:free\n"
        '      litellm_credential_name: "openrouter"\n',
        "  # Not routed to: a guardrail.\n  # - model_name: free-one\n  #   litellm_params:\n"
        '  #     model: openrouter/vendor/one:free\n  #     litellm_credential_name: "openrouter"\n')
    problem = build_additions(commented_only, "2026-01-01", "ready",
                              [{"provider": "openrouter", "id": "vendor/b:free", "name": "b-free"}])[1]
    judged("a ready model of a provider with commented-out entries only is refused",
           None if commented_only != ADDITIONS_TEMPLATE and problem and "follows an active entry" in problem
           else "refused for %r" % problem)

    # A provider whose entries are all commented out has no free tier: what is proposed for it is modelled on a
    # commented-out entry, so it is written commented out and is given no slot in any cascade.
    paid_text, paid_problem = build_additions(commented_only, "2026-01-01", "to_verify",
                                              [{"provider": "openrouter", "id": "vendor/b:free", "name": "b-free"}])
    judged("a model of a provider with commented-out entries only is proposed commented out and in no cascade",
           first_wrong(
               (paid_problem is None and paid_text, "refused for %r" % paid_problem),
               ("  # - model_name: b-free\n" in paid_text, "the entry is not commented out"),
               ("\n  - model_name: b-free" not in paid_text, "an active entry was written"),
               ("        - b-free\n" not in paid_text, "a slot in a cascade was written")))

    # A keyless gateway's entry: the literal marker copied from its last entry, the header that blanks
    # Authorization written after it, whatever the spelling of the id, and the name of the gateway.
    kilo_items = [{"provider": "kilo", "id": "vendor/gw-two:free", "name": "gw-two-kilo"},
                  {"provider": "kilo", "id": "vendor/gw-three", "name": "gw-three-kilo"}]
    kilo_text, kilo_problem = build_additions(ADDITIONS_TEMPLATE, "2026-01-01", "ready", kilo_items)
    kilo_entry = ('      api_base: "https://ai-gateway.kilo.ai/api/v1"\n      api_key: "gw-no-key"\n'
                  '      extra_headers:\n        Authorization: ""\n')
    judged("a keyless gateway's entries are written with the literal marker and the header that blanks Authorization",
           first_wrong(
               (kilo_problem is None and kilo_text, "refused for %r" % kilo_problem),
               (("  - model_name: gw-two-kilo\n    model_info:\n      access_groups: [\"LLM\", \"Public-Data-Only\"]\n"
                 "    litellm_params:\n      model: openai/vendor/gw-two:free\n      max_retries: 0\n"
                 + kilo_entry) in kilo_text, "the entry with a :free id is wrong"),
               (("  - model_name: gw-three-kilo\n    model_info:\n      access_groups: [\"LLM\", \"Public-Data-Only\"]\n"
                 "    litellm_params:\n      model: openai/vendor/gw-three\n      max_retries: 0\n"
                 + kilo_entry) in kilo_text, "the entry without :free is wrong, or was refused for it"),
               (addition_problem(ADDITIONS_TEMPLATE, kilo_text, kilo_items) is None, "the file does not read back")))
    head = ("  - model_name: gw-two-kilo\n    model_info:\n      access_groups: [\"LLM\", \"Public-Data-Only\"]\n"
            "    litellm_params:\n      model: openai/vendor/gw-two:free\n      max_retries: 0\n")
    unblanked = kilo_text.replace(head + kilo_entry, head + kilo_entry.split("      extra_headers")[0])
    judged("a file whose entry of a keyless gateway does not blank the Authorization header is refused",
           None if unblanked != kilo_text and "does not blank the Authorization header" in (
               addition_problem(ADDITIONS_TEMPLATE, unblanked, kilo_items) or "")
           else "an entry that the gateway answers 401 to was let through")
    environment_key = ADDITIONS_TEMPLATE.replace('api_key: "gw-no-key"', 'api_key: "os.environ/KILO_API_KEY"')
    problem = build_additions(environment_key, "2026-01-01", "ready", kilo_items[:1])[1]
    judged("a keyless gateway's entry is not modelled on one that reads a key from the environment",
           None if problem and "is not a plain marker" in problem else "refused for %r" % problem)
    # An entry of a provider whose models are kept out of "LLM": modelled on its last entry like any other, and
    # written in the group of its own.
    aion_items = [{"provider": "aionlabs", "id": "aion-labs/aion-two", "name": "aion-two-aion-labs"}]
    aion_text, aion_problem = build_additions(ADDITIONS_TEMPLATE, "2026-01-01", "to_verify", aion_items)
    judged("an entry of the models kept apart is written in the group of its own, with the key and the base of the provider's",
           first_wrong(
               (aion_problem is None and aion_text, "refused for %r" % aion_problem),
               (("  - model_name: aion-two-aion-labs\n    model_info:\n      access_groups: [\"Fiction\", \"Private-Data\"]\n"
                 "    litellm_params:\n      model: openai/aion-labs/aion-two\n      max_retries: 0\n"
                 '      api_base: "https://api.aionlabs.ai/v1"\n      litellm_credential_name: "aion-labs"\n')
                in aion_text, "the entry is not in the group Fiction, or lost the key or the base of its provider's"),
               (addition_problem(ADDITIONS_TEMPLATE, aion_text, aion_items) is None, "the file does not read back"),
               ("free tier, and only" in (build_additions(ADDITIONS_TEMPLATE, "2026-01-01", "ready", aion_items)[1] or ""),
                "a ready addition of a provider whose catalogue flags no model free was let through")))
    # An entry of a provider whose catalogue flags no model free, and whose pricing page does: modelled on its own entry, in
    # the group every text model is in, and ready citing that page.
    axforge_items = [{"provider": "axforge", "id": "axforge-two", "name": "axforge-two-axforge"}]
    axforge_text, axforge_problem = build_additions(ADDITIONS_TEMPLATE, "2026-01-01", "to_verify", axforge_items)
    judged("an entry of AxForge is modelled on its own entry, with its credential and its base, in the group LLM",
           first_wrong(
               (axforge_problem is None and axforge_text, "refused for %r" % axforge_problem),
               (("  - model_name: axforge-two-axforge\n    model_info:\n      access_groups: [\"LLM\", \"Private-Data\"]\n"
                 "    litellm_params:\n      model: openai/axforge-two\n      max_retries: 0\n"
                 '      api_base: "https://api.axforge.ai/v1"\n      litellm_credential_name: "axforge"\n')
                in axforge_text, "the entry lost the key or the base of its provider's, or is not in the groups LLM and Private-Data"),
               (addition_problem(ADDITIONS_TEMPLATE, axforge_text, axforge_items) is None,
                "the file does not read back"),
               ('  # Proposed by the drift run on 2026-01-01: listed free by "axforge.ai/pricing/" that day.\n'
                "  - model_name: axforge-two-axforge\n" in (build_additions(ADDITIONS_TEMPLATE, "2026-01-01", "ready", axforge_items)[0] or ""),
                "a ready addition of AxForge does not cite the pricing page that states its free tier")))
    entries = addition_entries(ADDITIONS_TEMPLATE.split("\n"))
    # An OpenRouter embedding entry written last is not the one a new chat model is written after.
    with_embedding = addition_entries(ADDITIONS_TEMPLATE.replace(
        '      api_key: "os.environ/OPENROUTER_API_KEY"\n{% endif %}',
        '      api_key: "os.environ/OPENROUTER_API_KEY"\n\n  - model_name: free-embed\n    litellm_params:\n'
        '      model: openrouter/vendor/embed:free\n      api_key: "os.environ/OPENROUTER_API_KEY"\n'
        '    model_info:\n      mode: embedding\n      access_groups: ["Embeddings"]\n{% endif %}', 1).split("\n"))
    embedding_anchor = (addition_anchor(with_embedding, "openrouter") or {}).get("name") if with_embedding else None
    basis = provider_basis(read_template(ADDITIONS_TEMPLATE)[0]["active"], "kilo")
    taken = set(WORD.findall(ADDITIONS_TEMPLATE)) | {"gw-one-kilo"}
    snippet_lines = snippet("kilo", "vendor/gw-four:free", basis, "gw-four-kilo")
    judged("the names and the snippets of a keyless gateway are the file's",
           first_wrong(
               ([addition_name("kilo", identifier, set()) for identifier in (
                   "reflection/beam-free", "stealth/glyph-cluster", "particle-ai/particle-1:free",
                   "nvidia/nemotron-3.5-lightning:free")]
                == ["beam-kilo", "glyph-cluster-kilo", "particle-1-kilo", "nemotron-3-5-lightning-kilo"],
                "the names of Kilo's ids are not the file's"),
               (addition_name("kilo", "vendor/gw-one:free", taken) == "gw-one-kilo-kilo",
                "a name that is taken did not get another"),
               (snippet_lines[-3:] == ['      api_key: "gw-no-key"', "      extra_headers:", '        Authorization: ""'],
                "the snippet of a keyless gateway is not the entry's shape: %r" % snippet_lines),
               (entries and addition_anchor(entries, "kilo")["name"] == "gw-one", "the entry of Kilo is not found"),
               (embedding_anchor == "free-one",
                "a new OpenRouter model would be written after an embedding entry: %r" % embedding_anchor)))

    # The tables the bodies read, against the providers they serve.
    commands = [catalogue_command(name, "vendor/model-1", "%s_API_KEY" % name.upper())
                for name in PROVIDER_NAMES]
    judged("each provider listed to verify has what to look for, and each command quotes nothing it should not",
           first_wrong(
               (set(FREE_TIER_CHECKS) == set(PRICING_PAGES), "FREE_TIER_CHECKS and PRICING_PAGES differ"),
               (set(FREE_CATALOGUES) == FREE_READABLE | FREE_LISTED, "FREE_CATALOGUES, FREE_READABLE and FREE_LISTED differ"),
               (set(FREE_READINGS) == set(FREE_CATALOGUES), "FREE_READINGS and FREE_CATALOGUES differ"),
               (set(FREE_SUFFIX) <= set(FREE_CATALOGUES), "FREE_SUFFIX names a provider that states no free tier"),
               (set(PROVIDER_LABELS) == set(NAME_SUFFIXES) == set(PROVIDER_NAMES),
                "PROVIDER_LABELS, NAME_SUFFIXES and PROVIDERS differ"),
               (set(OPENAI_COMPATIBLE) | set(DEFAULT_BASES) | KEYLESS_GATEWAYS <= set(PROVIDER_NAMES)
                and not any(keyed(name) for name in KEYLESS_GATEWAYS),
                "OPENAI_COMPATIBLE, DEFAULT_BASES or KEYLESS_GATEWAYS name a provider that is not read, or a keyed one"),
               (all(command.count("'") == 2 for command in commands), "a command holds a quote of its own"),
               (all(("docker exec" in command) == keyed(name) for name, command in zip(PROVIDER_NAMES, commands)),
                "a keyed command does not run in the container, or a keyless one does")))

    # The data group of an entry written for each provider: one of the two, a verdict for every provider the
    # script reads, and the first group of the entry stays its type group.
    data_groups = {name: drift.access_groups_text(name) for name in PROVIDER_NAMES}
    judged("an entry written for any provider is in its type group and in exactly one data group",
           first_wrong(
               (all(text in ('["LLM", "Private-Data"]', '["LLM", "Public-Data-Only"]',
                             '["Fiction", "Private-Data"]', '["Fiction", "Public-Data-Only"]')
                    for text in data_groups.values()), "an entry would carry a group that is neither"),
               (set(drift.DATA_GROUPS) >= set(PROVIDER_NAMES), "a provider the script reads has no data group"),
               (drift.access_groups_text("no-such-provider") == '["LLM", "Public-Data-Only"]',
                "a provider with no verdict is not Public-Data-Only"),
               (data_groups["gemini"] == '["LLM", "Private-Data"]' and data_groups["aionlabs"] == '["Fiction", "Private-Data"]'
                and data_groups["groq"] == '["LLM", "Public-Data-Only"]', "a verdict is not the one the template holds")))
    return failures


def usage_answers():
    """proposal_answers() and a NEW model of every usage the readers tell apart, each of a provider that
    says it differently: by the catalogue's own field (Cloudflare's task, the output modalities of OpenRouter,
    the methods of Gemini, Mistral's "completion_chat") or by the id alone (Groq). The ranking knows the
    transcription one, which proves that a model of another usage is never matched to it."""
    answers = proposal_answers()
    answers["groq"]["data"].append({"id": "whisper-large-v10", "active": True})
    answers["openrouter"]["data"] += [openrouter_model("vendor/painter-10:free", outputs=("text", "image")),
                                      openrouter_model("vendor/voice-10:free", outputs=("audio",)),
                                      openrouter_model("fish-audio/voice-11:free", outputs=("speech",)),
                                      openrouter_model("vendor/hear-11:free", outputs=("transcription",)),
                                      openrouter_model("vendor/rank-11:free", outputs=("rerank",)),
                                      openrouter_model("vendor/decide-11:free", outputs=("decisions",)),
                                      openrouter_model("vendor/talk-11:free", outputs=("text", "audio"))]
    answers["gemini"][0]["models"] += [
        {"name": "models/text-embedding-10", "supportedGenerationMethods": ["embedContent"]},
        {"name": "models/aqa-9", "supportedGenerationMethods": ["generateAnswer"]},
        {"name": "models/gemini-decision-11", "supportedGenerationMethods": ["countTokens"]},
        {"name": "models/gem-session-11", "supportedGenerationMethods": ["bidiGenerateContent", "countTokens"]},
        {"name": "models/gem-11-native-audio-preview", "supportedGenerationMethods": ["generateContent", "bidiGenerateContent"]},
        {"name": "models/deep-research-11-preview", "supportedGenerationMethods": ["generateContent"]}]
    answers["mistral"]["data"] += [{"id": "voxtral-mini-10", "capabilities": {"completion_chat": False}},
                                   {"id": "mystery-9", "capabilities": {}}]
    answers["cloudflare"][0]["result"] += [
        cloudflare_model("@cf/vendor/hear-10", task="Automatic Speech Recognition"),
        cloudflare_model("@cf/vendor/say-10", task="Text-to-Speech"),
        cloudflare_model("@cf/vendor/embed-10", task="Text Embeddings"),
        cloudflare_model("@cf/vendor/guard-10"),
        cloudflare_model("@cf/vendor/see-10", task="Object Detection")]
    answers["rankings"]["data"].append(ranking_model("whisper-large-v10", "Whisper Large V10", 50, 40, 100, 0.0))
    return answers


def run_usage_cases():
    """What a NEW model of a usage other than chat is: listed with its usage like any other, in the same sections,
    and kept out of what assumes a chat model."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    expected = {
        ("groq", "whisper-large-v10"): "transcription",
        ("cloudflare", "@cf/vendor/hear-10"): "transcription",
        ("cloudflare", "@cf/vendor/say-10"): "speech",
        ("cloudflare", "@cf/vendor/embed-10"): "embeddings",
        ("cloudflare", "@cf/vendor/guard-10"): "moderation",
        ("cloudflare", "@cf/vendor/see-10"): "object detection",
        ("openrouter", "vendor/painter-10:free"): "image",
        ("openrouter", "vendor/voice-10:free"): "speech",
        ("gemini", "text-embedding-10"): "embeddings",
        ("gemini", "aqa-9"): "unclassified",
        ("gemini", "gemini-decision-11"): "decision",
        ("mistral", "voxtral-mini-10"): "audio",
        ("mistral", "mystery-9"): "unclassified",
        ("openrouter", "vendor/fresh:free"): "chat",
        ("groq", "vendor/quick"): "chat",
        ("mistral", "magistral-9"): "chat",
        # OpenRouter's output modalities say the kind, whatever the vendor's name says; Gemini's methods say a Live API
        # session, and the name of a family says it as well as an agent the chat route does not reach.
        ("openrouter", "fish-audio/voice-11:free"): "speech",
        ("openrouter", "vendor/hear-11:free"): "transcription",
        ("openrouter", "vendor/rank-11:free"): "rerank",
        ("openrouter", "vendor/decide-11:free"): "decision",
        ("openrouter", "vendor/talk-11:free"): "audio",
        ("gemini", "gem-session-11"): "realtime",
        ("gemini", "gem-11-native-audio-preview"): "realtime",
        ("gemini", "deep-research-11-preview"): "agent",
    }
    # Every kind of model the run can tell is written, with the mode of its usage; one it cannot tell is not.
    modes = {"transcription": "audio_transcription", "speech": "audio_speech", "embeddings": "embedding",
             "image": "image_generation", "moderation": "moderation", "rerank": "rerank", "realtime": "realtime",
             "decision": "evaluation"}
    # An agent is a kind the run tells and writes no entry for, like one it cannot tell.
    unknown = {("gemini", "aqa-9"), ("mistral", "mystery-9"), ("cloudflare", "@cf/vendor/see-10"),
               ("gemini", "deep-research-11-preview")}
    # The router of their mode does not route to their provider, so no slot can be written for them.
    slotless = {("openrouter", "vendor/voice-10:free"), ("openrouter", "fish-audio/voice-11:free"),
                ("openrouter", "vendor/hear-11:free")}
    chat_like = {("mistral", "voxtral-mini-10"), ("openrouter", "vendor/talk-11:free")}
    # A kind LiteLLM cannot call for their provider (UNCALLABLE_PAIRS): told, and no entry written.
    uncallable = {("openrouter", "vendor/rank-11:free"), ("cloudflare", "@cf/vendor/guard-10")}
    answers = usage_answers()
    result, proposals = proposal_run(SELFTEST_TEMPLATE, answers)
    ready, to_verify = proposals["ready"], proposals["to_verify"]
    proposed_ids = {(item["provider"], item["id"]) for part in (ready, to_verify) for item in part["items"]}
    findings = {(report["name"], finding["id"]): finding for report in result["providers"]
                for finding in report["findings"] if finding["kind"] == "new"}
    ranked_ids = {(row["provider"], row["id"]) for row in result["ranked"]}
    report = render_text(result, "selftest")
    summary = render_summary(result, "selftest")
    section = {title: summary.split("## " + title)[1].split("\n## ")[0]
               for title in ("Nouveaux modèles gratuits", "Nouveaux modèles à examiner")
               if "## " + title in summary}
    other = {key: usage for key, usage in expected.items() if usage != "chat"}
    # This file has no entry of Cloudflare, so there is none to model one of its models on.
    no_model = {key for key in other if key[0] == "cloudflare"} - unknown
    written = set(other) - unknown - slotless - no_model - uncallable
    items = {(item["provider"], item["id"]): item for part in (ready, to_verify) for item in part["items"]}

    judged("a new model of every usage is NEW, with the usage its catalogue or its id gives it",
           first_wrong(*[(findings.get(key, {}).get("usage") == usage,
                          "%s/%s: usage %r, expected %r" % (key + (findings.get(key, {}).get("usage"), usage)))
                         for key, usage in sorted(expected.items())]))
    judged("a model of another usage is never ranked, and is proposed with its usage when the run can tell its kind",
           first_wrong(
               (not ranked_ids & set(other), "ranked: %r" % sorted(ranked_ids & set(other))),
               (("openrouter", "vendor/fresh:free") in ranked_ids, "the chat model is no more ranked"),
               (written <= proposed_ids, "not proposed: %r" % sorted(written - proposed_ids)),
               (not proposed_ids & (unknown | slotless | no_model),
                "proposed with no mode, no slot or no entry to model on: %r"
                % sorted(proposed_ids & (unknown | slotless | no_model))),
               (all(findings[key].get("unproposed") and not findings[key].get("proposed")
                    for key in unknown | slotless | no_model),
                "a model of an unknown kind or with no slot is not marked as not proposed"),
               (all("routeur exige" in findings[key]["unproposed"]
                    for key in slotless), "a model with no slot is not told why"),
               (all("UNCALLABLE_PAIRS" in findings[key].get("unproposed", "") and not findings[key].get("proposed")
                    and key not in proposed_ids for key in uncallable),
                "a model LiteLLM cannot call is proposed, or not told why"),
               (all(items[key].get("usage") == other[key] for key in written - chat_like),
                "an item does not carry its usage: %r" % {key: items[key].get("usage") for key in written}),
               (all("usage" not in items[key] for key in chat_like), "a chat-like model carries a usage"),
               (("openrouter", "vendor/fresh:free") in proposed_ids and ("groq", "vendor/quick") in proposed_ids,
                "a chat model is no more proposed: %r" % sorted(proposed_ids)),
               (not any("model: %s" % litellm_id(provider, identifier)[0] in summary
                        for provider, identifier in other),
                "an entry to paste was written in the summary for a model of another usage")))
    entries = {entry["name"]: entry for entry in (read_template(to_verify["text"])[0] or {}).get("active", [])}
    judged("the entry of each is written with the mode and the access group of its usage, and in no cascade",
           first_wrong(
               *[((entries.get(items[key]["name"]) or {}).get("item", {}).get("model_info", {}).get("mode") == modes[other[key]]
                  and (entries.get(items[key]["name"]) or {}).get("item", {}).get("model_info", {}).get(
                      "access_groups") == drift.access_groups(key[0], other[key]),
                  "%s/%s: %r" % (key + ((entries.get(items[key]["name"]) or {}).get("item"),)))
                 for key in sorted(written - chat_like)],
               (entries[items[("mistral", "voxtral-mini-10")]["name"]]["item"]["model_info"] == {"access_groups": ["LLM", "Private-Data"]},
                "a chat-like model is not written as a chat one"),
               (not any(items[key]["name"] in members for key in written - {("openrouter", "vendor/fresh:free")}
                        for members in fallback_lists(read_template(to_verify["text"])[0]["document"]).values()),
                "an entry is in a cascade of a file that has none for its router")))
    judged("the line of a model of another usage says its usage, and what becomes of its entry",
           first_wrong(
               ("groq/whisper-large-v10: to examine, its free tier is not machine-readable -- usage: transcription, "
                "its entry is proposed, with model_info.mode audio_transcription" in report,
                "the plain line of the Groq model: %s" % report),
               ("cloudflare/@cf/vendor/say-10: free -- usage: speech, "
                "its entry is written by hand, with model_info.mode audio_speech, and a slot its router does not "
                "route to" in report, "the Cloudflare speech line"),
               ("gemini/text-embedding-10: to examine, its free tier is not machine-readable -- usage: embeddings, "
                "its entry is proposed, with model_info.mode embedding" in report, "the Gemini embedding line"),
               ("openrouter/vendor/painter-10:free: free -- usage: image, its entry is proposed, with "
                "model_info.mode image_generation" in report
                and "image_generation (the gateway has no router or client for it yet)" not in report,
                "an image model is said to be one the gateway has nothing for, though Auto-Image serves it"),
               ("mistral/voxtral-mini-10: to examine, its free tier is not machine-readable -- usage: audio, "
                "its entry is proposed as a chat one" in report, "a chat-like model is not said to be one"),
               ("gemini/aqa-9: to examine, its free tier is not machine-readable -- usage: unclassified, "
                "its entry is written by hand, the kind of model being unknown" in report,
                "an unclassified model is not said to be written by hand"),
               ("openrouter/vendor/fresh:free: free -- usage: chat" in report
                and "openrouter/vendor/fresh:free: free -- usage: chat," not in report,
                "the chat line says more than its usage"),
               ("gemini/deep-research-11-preview: to examine, its free tier is not machine-readable -- usage: agent, "
                "its entry is written by hand, if at all: no model_info.mode of LiteLLM fits it" in report,
                "an agent is not said to have no mode")))
    judged("a Live API model is proposed in the mode of a session and the group of the text models, in no cascade, and an "
           "agent is left to a person with what it is",
           first_wrong(
               ("`model_info.mode: realtime`, groupe d'accès `LLM`" in to_verify["body"], "the mode of a session"),
               ("Aucune cascade : une session de l'API Live s'appelle par son nom." in to_verify["body"], "where it goes"),
               ("c'est un agent (Gemini le sert par l'API Interactions" in findings[("gemini", "deep-research-11-preview")]
                .get("unproposed", ""), "the agent's reason: %r" % findings[("gemini", "deep-research-11-preview")]
                .get("unproposed")),
               (findings[("openrouter", "fish-audio/voice-11:free")].get("unproposed", "").startswith(
                   "le workflow ne sait pas lui donner la place que son routeur exige"),
                "a voice of OpenRouter is not left to a person for the router it has no place in")))
    judged("the summary lists what no pull request carries, with its usage, and points to the pull requests for the rest",
           first_wrong(
               ("`gemini/aqa-9` : usage `unclassified`" in section.get("Nouveaux modèles à examiner", ""),
                "the unclassified model is not in the section to examine"),
               (all("usage `%s`" % usage in summary for usage in ("object detection", "unclassified", "speech")),
                "a usage is missing from the summary"),
               ("usage `chat`" in summary, "a chat model's line does not say its usage"),
               ("## Ajouts proposés par pull request" in summary, "the summary does not point to the pull requests"),
               ("## Nouveaux modèles qu'aucun ajout ne porte" not in summary, "a section of their own was made")))
    body = to_verify["body"]
    judged("the pull request of the models to verify says the usage of each, what its entry is and where it goes",
           first_wrong(
               (UNCARRIED_HEADING in body, "the section of what no addition carries is missing"),
               ("usage `unclassified`" in body, "the body does not carry the unknown kind by hand"),
               ("`model_info.mode: audio_transcription`, groupe d'accès `STT`" in body,
                "the body does not say the mode and the group of a transcription model"),
               ("`model_info.mode: image_generation`, groupe d'accès `Images`" in body,
                "the body does not say the mode and the group of an image model"),
               ("le fichier ne sert encore l'usage `image` par aucune entrée de OpenRouter" in body
                and "n'a ni routeur, ni groupe de clés, ni client" not in body,
                "the body does not say the file has no route for an image model, or still holds back a kind with no router"),
               ("Place laissée à une personne" in body and "`Auto-STT`" in body,
                "the body does not leave the place in the router of a transcription model to a person"),
               ("Aucun routeur** : un modèle d'embeddings" in body, "the body does not say embeddings are in no router"),
               ("drift-ignore: gemini/text-embedding-10" in body or "drift-ignore: gemini/text-embedding-10".replace(
                   "gemini/", "") in body, "the line that sets a model aside is missing"),
               ("**Classement" not in body.split("## Modèles proposés")[-1].split("###")[1] if "###" in body else True,
                "a ranking is given for a model that is not chat")))
    hostile = drift.read_cloudflare([cloudflare_page(
        cloudflare_model("@cf/vendor/evil-10", task="Evil `task` @bob <b>x</b> ::error:: " + "y" * 80))])
    shown = hostile["usages"].get("@cf/vendor/evil-10", "")
    judged("a usage that a catalogue names, a Cloudflare task, is cut down to plain words and a length like the rest",
           first_wrong((shown != "", "the model was not offered"),
                       (not any(each in shown for each in ("`", "@", "<", ">", "::")), "unsafe usage: %r" % shown),
                       (len(shown) <= 40, "the usage is %d characters long" % len(shown))))
    judged("a chat model that no pull request proposes still gets its entry to paste, with its usage",
           first_wrong(("`cerebras/cb-new` : usage `chat`" in summary, "the line of the Cerebras model"),
                       ("model: cerebras/cb-new" in summary, "the entry of the Cerebras model is gone")))

    # The tables of this script are the template's: the modes and the groups of check_compose_template.py, and the
    # providers of its media routers.
    import importlib.util
    spec = importlib.util.spec_from_file_location("check_compose_template", Path(__file__).with_name("check_compose_template.py"))
    compose = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(compose)
    judged("the modes, groups and routers of the additions are those the template is held to",
           first_wrong(
               ({drift.USAGE_MODES[usage]: drift.USAGE_GROUPS[usage] for usage in drift.USAGE_MODES
                 if drift.USAGE_MODES[usage] in compose.LITELLM_ACCESS_GROUPS} == compose.LITELLM_ACCESS_GROUPS
                and all(compose.litellm_access_group(drift.USAGE_MODES[usage]) == drift.USAGE_GROUPS[usage]
                        for usage in drift.USAGE_MODES),
                "USAGE_MODES and USAGE_GROUPS are not LITELLM_ACCESS_GROUPS, with the text models' group for a mode it "
                "has none for"),
               ({drift.USAGE_MODES[usage] for usage in drift.USAGE_MODES if usage not in drift.SERVED_USAGES}
                == compose.LITELLM_UNROUTED_MODES, "the kinds with no router are not LITELLM_UNROUTED_MODES"),
               ({router: {provider.lower().replace("_", "").replace("aigateway", "") for provider in providers}
                 for router, (providers, _) in compose.LITELLM_MEDIA_ROUTERS.items()}
                == {router: providers for router, providers in drift.ROUTER_PROVIDERS.items()
                    if router not in compose.LITELLM_KEPT_APART_ROUTERS}
                and set(compose.LITELLM_ROUTERS_WITH_KEYLESS_MEMBERS) == set(drift.ROUTER_KEYLESS_MEMBERS),
                "ROUTER_PROVIDERS is not LITELLM_MEDIA_ROUTERS"),
               ({router: {provider.lower().replace("_", "") for provider in providers}
                 for router, (providers, _) in compose.LITELLM_KEPT_APART_ROUTERS.items()}
                == {router: providers for router, providers in drift.ROUTER_PROVIDERS.items()
                    if router in compose.LITELLM_KEPT_APART_ROUTERS},
                "ROUTER_PROVIDERS is not LITELLM_KEPT_APART_ROUTERS"),
               ({drift.ROUTER_OF_USAGE[usage]: drift.USAGE_MODES[usage] for usage in ("speech", "transcription", "decision", "extraction", "rerank", "image", "image_edit")}
                == {router: mode for router, (_, mode) in compose.LITELLM_MEDIA_ROUTERS.items()},
                "ROUTER_OF_USAGE does not send each mode to its router")))

    # An entry whose mode has a router is given a slot at the tail of that router's cascade.
    cascaded = ADDITIONS_TEMPLATE.replace("    - flash:\n", "    - Auto-Flash-Lite:\n")
    chosen = [{"provider": "openrouter", "id": "vendor/tail:free", "name": "tail-free"},
              {"provider": "gemini", "id": "gem-tail", "name": "gem-tail"},
              {"provider": "gemini", "id": "gem-vector", "name": "gem-vector", "usage": "embeddings"}]
    built, problem = drift.build_additions(cascaded, "2026-11-24", "to_verify", chosen)
    tail = "        - free-one\n{% if has.OpenRouter %}\n        - tail-free\n{% endif %}\n{% if has.Gemini %}\n        - gem-tail\n{% endif %}"
    judged("a text entry is written at the tail of the Auto-Flash-Lite cascade under its provider's key, an embedding in no cascade, "
           "and the file reads back",
           first_wrong((problem is None, "refused: %s" % problem),
                       (built is not None and tail in built, "the slots are not at the tail"),
                       (built is not None and "        - gem-vector" not in built, "the embedding is in a cascade"),
                       (built is not None and drift.addition_problem(cascaded, built, chosen) is None,
                        "the file does not read back: %s" % (built and drift.addition_problem(cascaded, built, chosen)))))
    for usage, provider, identifier in (("speech", "openrouter", "vendor/say:free"), ("extraction", "gemini", "gem-extract")):
        _, refused = drift.build_additions(cascaded, "2026-11-24", "to_verify",
                                           [{"provider": provider, "id": identifier, "name": "x-1", "usage": usage}])
        judged("a %s model of %s is refused: the router of its mode does not route to it" % (usage, provider),
               None if refused and "is not one of the providers of the" in refused else "answer: %r" % refused)
    return failures


GROQ_ROWS = (("vendor/guard-9", "30", "14.4K", "15K", "500K", "-", "-"),
             ("whisper-9", "20", "2K", "-", "-", "7.2K", "28.8K"),
             ("vendor/chat-9", "30", "1K", "8K", "200K", "-", "-"))
GROQ_PAGE_TEMPLATE = SELFTEST_TEMPLATE.replace("\nrouter_settings:", """
  - model_name: guard-groq
    model_info:
      mode: moderation
      access_groups: ["Moderation", "Public-Data-Only"]
    litellm_params:
      model: groq/vendor/guard-8
      litellm_credential_name: "groq-selftest"

  - model_name: hear-groq
    model_info:
      mode: audio_transcription
      access_groups: ["STT", "Public-Data-Only"]
    litellm_params:
      model: groq/whisper-8
      litellm_credential_name: "groq-selftest"

router_settings:""", 1)
ROUTING_WITH_FIGURES = """\
# Routage

### `Auto-Flash-Lite`

| Rang | Entrée | Fournisseur | Facturation | Niveau | Indice | Délai | Raison |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `gem-one` | Gemini | au jeton | défaut du fournisseur | 12,0 | 4,0 s | une raison |

## Après
"""


def groq_run(rows=GROQ_ROWS, page=None, extra=()):
    """A run of GROQ_PAGE_TEMPLATE whose Groq catalogue lists the models of the page's rows, the Developer plan's one
    and the ones of "extra", and whose rate-limits page is the one given or the Free plan's table of "rows"."""
    answers = answers_listing(GROQ_PAGE_TEMPLATE)
    answers["groq"]["data"] += [{"id": row[0], "active": True} for row in rows] + [
        {"id": identifier, "active": True} for identifier in extra]
    answers["groq_page"] = groq_page(rows) if page is None else page
    result = run_online(GROQ_PAGE_TEMPLATE, SELFTEST_KEYS, canned_opener(answers, []), "2026-01-01")
    return result, propose_additions(GROQ_PAGE_TEMPLATE, result)


def run_free_page_cases():
    """What a provider's own page says of its free tier, and what the run does without a figure: Groq's rate-limits
    page read for the models of its Free plan and their limits, a page that cannot be read leaving the models to
    verify, a kind with no router written all the same, called by name, and a chat model placed by a figure of
    Epoch AI alone or by none."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    def ids(part):
        return [(item["provider"], item["id"]) for item in part["items"]]

    # The page itself.
    read = drift.read_groq_page(groq_page(GROQ_ROWS))
    judged("Groq's rate-limits page is read for the models of its Free plan and their limits, and for nothing it quotes "
           "or the Developer plan lists",
           first_wrong(
               (read == {"vendor/guard-9": {"rpm": 30, "rpd": 14400, "tpm": 15000, "tpd": 500000},
                         "whisper-9": {"rpm": 20, "rpd": 2000},
                         "vendor/chat-9": {"rpm": 30, "rpd": 1000, "tpm": 8000, "tpd": 200000}}, "read %r" % read),
               ("vendor/groq-selftest-dev-only" not in read and "vendor/groq-text" not in read
                and "vendor/groq-markup" not in read, "a model of another table, a text or the markup was read"),
               ([drift.groq_count(cell) for cell in ("1.2K", "14.4K", "4M", "-", "", "0", "12x", "1e3", " 7 ")]
                == [1200, 14400, 4000000, None, None, None, None, None, 7], "the counts")))
    for label, page, why in (
            ("a page with no such table", groq_page(GROQ_ROWS, key="rows"), '"freeRows" table'),
            ("a page that is no text of chunks", "<html>nothing here</html>", '"freeRows" table'),
            ("an empty table", groq_page(()), "lists no model"),
            ("a repeated model", groq_page(GROQ_ROWS + GROQ_ROWS[:1]), "repeats a model"),
            ("a row of another shape", groq_page(GROQ_ROWS + (("vendor/short", "1"),)), "not of the shape"),
            ("a model that is no id", groq_page(GROQ_ROWS + (("vendor//a", "1", "1", "1", "1", "-", "-"),)), "not of the shape")):
        try:
            drift.read_groq_page(page)
            judged("%s is not one this check reads" % label, "it was read")
        except FetchError as error:
            judged("%s is not one this check reads" % label, None if why in str(error) else "refused for %r" % str(error))

    # A model of the Free plan is free, with its limits; one the API lists and the page does not is not.
    result, proposals = groq_run(extra=("vendor/dev-only-9",))
    ready, to_verify = proposals["ready"], proposals["to_verify"]
    findings = {finding["id"]: finding for report in result["providers"] if report["name"] == "groq"
                for finding in report["findings"] if finding["kind"] == "new"}
    items = {item["id"]: item for item in ready["items"]}
    moderation = items.get("vendor/guard-9", {})
    text = ready.get("text", "")
    entry = "  - model_name: guard-9-groq\n" if "  - model_name: guard-9-groq\n" in text else ""
    written = text.split(entry, 1)[1].split("\n\n", 1)[0] if entry else ""
    judged("a Groq model its Free plan lists is free and ready, written with the limits of its row, after its credential, "
           "in the order its entries write them",
           first_wrong(
               (findings["vendor/guard-9"]["free"] and findings["vendor/guard-9"]["limits"] == {
                   "rpm": 30, "rpd": 14400, "tpm": 15000, "tpd": 500000}, "the finding: %r" % findings["vendor/guard-9"]),
               (ids(ready) == [("groq", "vendor/guard-9"), ("groq", "whisper-9")], "ready: %r" % ids(ready)),
               (moderation.get("limits") == {"rpm": 30, "rpd": 14400, "tpm": 15000, "tpd": 500000}
                and items["whisper-9"]["limits"] == {"rpm": 20, "rpd": 2000}, "the items: %r" % ready["items"]),
               ('      litellm_credential_name: "groq-selftest"\n      rpm: 30\n      tpm: 15000\n      rpd: 14400\n'
                '      tpd: 500000' in written, "the limits are not written after the credential: %s" % written),
               ('# Proposed by the drift run on 2026-01-01: listed free by "console.groq.com/docs/rate-limits" that day.'
                in text, "the comment does not cite the page"),
               ("chez Groq, <https://console.groq.com/docs/rate-limits>" in ready["body"], "the body does not name the page"),
               (addition_problem(GROQ_PAGE_TEMPLATE, text, ready["items"]) is None,
                "it does not read back: %s" % addition_problem(GROQ_PAGE_TEMPLATE, text, ready["items"]))))
    judged("a Groq model its Free plan does not list is to verify, with its free tier the thing that is missing",
           first_wrong(
               (not findings["vendor/dev-only-9"]["free"], "a model of no Free plan is free"),
               (("groq", "vendor/dev-only-9") in ids(to_verify) and ("groq", "vendor/dev-only-9") not in ids(ready),
                "to verify: %r" % ids(to_verify)),
               ("free" in [what for what, _ in findings["vendor/dev-only-9"]["missing"]],
                "the free tier is not what is missing"),
               ("sa gratuité se lit sur la page de Groq, qui ne le liste pas gratuit"
                in findings["vendor/dev-only-9"]["missing"][0][1], "the sentence is %r" % findings["vendor/dev-only-9"]["missing"])))

    # A model of a kind with no router, free and callable, is written in its own mode, in no cascade, called by name.
    import importlib.util
    spec = importlib.util.spec_from_file_location("check_compose_template", Path(__file__).with_name("check_compose_template.py"))
    compose = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(compose)
    judged("a moderation model free and callable is ready: written in its mode and its group, in no cascade and behind "
           "no alias, called by name, where the template holds no declaration of a kind no router judges",
           first_wrong(
               ("      mode: moderation\n      access_groups: [\"Moderation\", \"Public-Data-Only\"]" in written,
                "the mode and the group: %s" % written),
               ("guard-9-groq" not in text.split("\nrouter_settings:")[1], "it is in a cascade"),
               (findings["vendor/guard-9"]["usage"] == "moderation" and not findings["vendor/guard-9"]["missing"],
                "something is missing of it: %r" % findings["vendor/guard-9"]["missing"]),
               ("Aucun routeur" in ready["body"] and "appelé par son nom" in ready["body"].replace("s'appelle", "appelé")
                or "s'appelle par son nom, hors de toute cascade" in ready["body"],
                "the body does not say it is called by name, in no cascade"),
               ("moderation" in compose.LITELLM_UNROUTED_MODES, "check_compose_template.py judges the mode")))

    # A page that cannot be read: the models fall back to the models to verify, never to free.
    for label, page in (("an HTTP error", http_error(503)), ("a page that is not the table", b"<html>moved</html>")):
        result, proposals = groq_run(page=page)
        report = next(report for report in result["providers"] if report["name"] == "groq")
        guard = next(finding for finding in report["findings"] if finding["id"] == "vendor/guard-9")
        judged("a rate-limits page that is %s is the provider's error, and its models are to verify, never free" % label,
               first_wrong(
                   (report["status"] == "error" and "its rate-limits page" in report["error"], "status %r" % report["status"]),
                   (guard["free"] is False and "limits" not in guard, "a model was free: %r" % guard),
                   (ids(proposals["ready"]) == [] and ("groq", "vendor/guard-9") in ids(proposals["to_verify"]),
                    "ready %r, to verify %r" % (ids(proposals["ready"]), ids(proposals["to_verify"]))),
                   (not proposals["ready"]["complete"], "the ready kind is closed over an unread page")))

    # A chat model is placed by a figure of Epoch AI alone, or by none, and is held back by neither.
    def chat_run(epoch, keys=RANKING_KEYS):
        answers = answers_listing(SELFTEST_TEMPLATE)
        answers["openrouter"]["data"] += [openrouter_model("vendor/epoch-only:free"), openrouter_model("vendor/none-at-all:free")]
        answers["rankings"] = ranking_page(ranking_model("other", "Other", 10, 10, 10, 0.0))
        result = run_online(SELFTEST_TEMPLATE, keys, canned_opener(answers, []), "2026-01-01")
        if epoch is not None:
            result["epoch"] = epoch
        return result, propose_additions(SELFTEST_TEMPLATE, result)

    archive = {"status": "read", "date": "2026-01-01", "files": {}, "skipped": {}, "eci": {"Epoch Only": 140.0, "Twin A": 1.0,
                                                                                         "Twin-A": 2.0}}
    result, proposals = chat_run(archive)
    ready = proposals["ready"]
    flagged = {item["id"]: item.get("unmeasured", False) for item in ready["items"]}
    only = ready["body"].split("### `openrouter/vendor/epoch-only:free`")[1].split("\n### ")[0] if ready["items"] else ""
    judged("a chat model only Epoch AI measures is ready, placed by that figure and not marked unmeasured; one nothing "
           "measures is ready too, marked, at the tail of the free members",
           first_wrong(
               (ids(ready) == [("openrouter", "vendor/epoch-only:free"), ("openrouter", "vendor/none-at-all:free")]
                and proposals["to_verify"]["items"] == [], "ready %r" % ids(ready)),
               (flagged == {"vendor/epoch-only:free": False, "vendor/none-at-all:free": True}, "marked %r" % flagged),
               ("Epoch AI : indice de capacités 140.0, d'après « Epoch Only »" in only and "**Non mesuré**" not in only
                and "Artificial Analysis : aucune entrée du classement ne s'écrit comme lui." in only,
                "the figures of the model: %s" % only),
               ("**Non mesuré**" in ready["body"].split("### `openrouter/vendor/none-at-all:free`")[1],
                "the other is not said not measured")))
    twins = drift.epoch_figure(archive, "vendor/twin-a:free")
    judged("an entry of Epoch AI is a figure only when it is the one entry that spells like the id",
           first_wrong((twins is None, "two entries that spell alike are a figure: %r" % twins),
                       (drift.epoch_figure(archive, "vendor/epoch-only:free") == {"name": "Epoch Only", "eci": 140.0},
                        "the one that spells alike is not"),
                       (drift.epoch_figure(archive, "vendor/epoch:free") is None, "a longer name is a figure"),
                       (drift.epoch_figure({"status": "error", "eci": archive["eci"]}, "vendor/epoch-only:free") is None,
                        "an archive not read is a figure"),
                       (drift.epoch_figure(archive, "vendor/ab") is None, "a spelling too short is a figure")))
    result, proposals = chat_run(archive, SELFTEST_KEYS)
    judged("with Epoch AI read and no key for the ranking, a chat model is ready all the same",
           first_wrong((ids(proposals["ready"]) == [("openrouter", "vendor/epoch-only:free"),
                                                    ("openrouter", "vendor/none-at-all:free")], "ready %r" % ids(proposals["ready"])),
                       (proposals["ready"]["complete"], "the kind is incomplete")))
    result, proposals = chat_run(None, SELFTEST_KEYS)
    judged("with neither source read, a chat model is to verify, \"not measured\" saying nothing then",
           first_wrong((ids(proposals["ready"]) == [] and len(proposals["to_verify"]["items"]) == 2, "ready %r" % ids(proposals["ready"])),
                       ([what for report in result["providers"] for finding in report["findings"]
                         if finding["id"] == "vendor/epoch-only:free" for what, _ in finding["missing"]] == ["ranking"],
                        "what is missing")))

    # A person decides a model to verify by ticking a box of the body: the run writes the choice itself.
    keep_id, drop_id = "openrouter/vendor/epoch-only:free", "openrouter/vendor/none-at-all:free"
    day = {"by": "tigerblue77", "on": "2026-02-02"}
    result, undecided = chat_run(None, SELFTEST_KEYS)
    verify_body = undecided["to_verify"]["body"]
    judged("the body of the pull request to verify says that a reaction to a model's comment decides it, and carries no box",
           first_wrong(("👍" in verify_body and "👎" in verify_body and "Réagir au commentaire du modèle" in verify_body,
                        "the body does not say how to decide"),
                       ("**Garder**" not in verify_body and "**Écarter**" not in verify_body, "a box is left in the body"),
                       ("Décisions lues" not in verify_body, "a decision is read where nobody decided")))
    result, _ = chat_run(None, SELFTEST_KEYS)
    both = drift.load_decisions(json.dumps({"decisions": [dict(action="keep", provider="openrouter", id="vendor/epoch-only:free", **day),
                                                         dict(action="drop", provider="openrouter", id="vendor/none-at-all:free", **day)],
                                            "notes": []}))
    decided = propose_additions(SELFTEST_TEMPLATE, result, decisions=both)
    kept = {item["id"]: item for item in decided["ready"]["items"]}
    text = decided["ready"]["text"]
    judged("a model kept goes to the ready pull request, written active and verified by the person on the day, and a model set "
           "aside is one drift-ignore line there and no entry; neither stays to verify",
           first_wrong((decided["to_verify"]["items"] == [], "to verify %r" % decided["to_verify"]["items"]),
                       (kept.get("vendor/epoch-only:free", {}).get("verified") == day, "kept %r" % kept),
                       (kept.get("vendor/none-at-all:free", {}) == {"provider": "openrouter", "id": "vendor/none-at-all:free",
                                                                    "name": kept.get("vendor/none-at-all:free", {}).get("name"),
                                                                    "dropped": {"by": "tigerblue77", "on": "2026-02-02"}}, "set aside %r" % kept),
                       ("  # Verified by tigerblue77 on 2026-02-02: %s." % keep_id in text, "the note of the entry kept"),
                       ("  # drift-ignore: %s -- set aside by tigerblue77 on 2026-02-02" % drop_id in text, "the line of the model set aside"),
                       ("model: openrouter/vendor/none-at-all:free" not in text, "an entry is written for the model set aside"),
                       ("Gardé par tigerblue77 le 2026-02-02" in decided["ready"]["body"]
                        and "écarté" in decided["ready"]["body"], "the body of the ready pull request says nothing of the decisions")))
    result, _ = chat_run(None, SELFTEST_KEYS)
    one = propose_additions(SELFTEST_TEMPLATE, result, decisions=(
        {keep_id: dict(action="keep", **day)}, [(drop_id, "both"), ("openrouter/vendor/unknown:free", "both")]))
    judged("a decision on one model leaves the other to verify, and the body says what the run read and could not use",
           first_wrong((ids(one["to_verify"]) == [("openrouter", "vendor/none-at-all:free")], "to verify %r" % ids(one["to_verify"])),
                       (ids(one["ready"]) == [("openrouter", "vendor/epoch-only:free")], "ready %r" % ids(one["ready"])),
                       ("## Décisions lues" in one["to_verify"]["body"]
                        and "`%s` : gardé par tigerblue77 le 2026-02-02" % keep_id in one["to_verify"]["body"]
                        and drift.DECISION_NOTES["both"] in one["to_verify"]["body"], "the body does not say it")))
    shaped = [("nothing", None), ("another shape", "[]"), ("not JSON", "{"),
              ("an author who may not decide", json.dumps({"decisions": [dict(action="keep", provider="openrouter",
                                                                              id="vendor/epoch-only:free", by="mallory", on="2026-02-02")],
                                                           "notes": []})),
              ("a day that is none", json.dumps({"decisions": [dict(action="keep", provider="openrouter", id="vendor/epoch-only:free",
                                                                    by="tigerblue77", on="today")], "notes": []})),
              ("a provider that is none", json.dumps({"decisions": [dict(action="keep", provider="__proto__", id="vendor/epoch-only:free",
                                                                         **day)], "notes": []})),
              ("an action that is none", json.dumps({"decisions": [dict(action="merge", provider="openrouter", id="vendor/epoch-only:free",
                                                                        **day)], "notes": []})),
              ("a field more", json.dumps({"decisions": [dict(action="keep", provider="openrouter", id="vendor/epoch-only:free", why="x",
                                                              **day)], "notes": []})),
              ("a note that is no code", json.dumps({"decisions": [], "notes": [dict(provider="openrouter", id="vendor/a:free",
                                                                                      code="<img src=x>")]}))]
    judged("what the workflow hands over of the decisions is read only in its exact shape, and anything else decides nothing",
           first_wrong(*[(drift.load_decisions(raw) == ({}, []), "%s is read as %r" % (label, drift.load_decisions(raw)))
                         for label, raw in shaped]))
    result, _ = chat_run(None, SELFTEST_KEYS)
    refused = propose_additions(SELFTEST_TEMPLATE, result, decisions=({"mistral/never-proposed": dict(action="keep", **day)}, []))
    judged("a decision on a model the run does not propose to verify changes nothing",
           first_wrong((ids(refused["to_verify"]) == ids(undecided["to_verify"]) and ids(refused["ready"]) == ids(undecided["ready"]),
                        "the proposals moved")))

    # The row of a ready model in docs/ROUTING.md says what is known, and "not measured" where no figure is.
    cascaded = ADDITIONS_TEMPLATE.replace("    - flash:\n", "    - Auto-Flash-Lite:\n")
    chosen = [{"provider": "openrouter", "id": "vendor/tail:free", "name": "tail-free", "unmeasured": True},
              {"provider": "gemini", "id": "gem-tail", "name": "gem-tail"}]
    rows = {}
    for kind in ("ready", "to_verify"):
        made, why = drift.addition_companions(ROUTING_WITH_FIGURES, COMPANION_COMPOSE, cascaded,
                                              [dict(each) for each in chosen], kind)
        rows[kind] = [line for line in (made or {}).get("routing", "").split("\n") if "tail" in line and line.startswith("|")]
        if why:
            rows[kind] = [why]
    judged("the row of a ready model says its free tier is read and no level is set, and 'non mesuré' where no ranking "
           "measures it; the row of one to verify still says 'à compléter'",
           first_wrong(
               (rows["ready"] == [
                   "| 2 | `tail-free` | ![OpenRouter][badge-OpenRouter] (:free) | gratuit, lu par la veille sur la page ou dans l'API de son fournisseur | "
                   "non fixé : la veille ne règle aucun niveau | non mesuré | non mesuré | %s |" % drift.ROUTING_UNMEASURED_REASON,
                   "| 3 | `gem-tail` | ![Google Gemini][badge-Gemini] | gratuit, lu par la veille sur la page ou dans l'API de son fournisseur | "
                   "non fixé : la veille ne règle aucun niveau | voir la pull request | voir la pull request | %s |"
                   % drift.READY_ROW_CELLS["Raison"]], "ready rows: %r" % rows["ready"]),
               (rows["to_verify"] == [
                   "| 2 | `tail-free` | ![OpenRouter][badge-OpenRouter] (:free) | à compléter | non fixé : à compléter | à compléter | à compléter | %s |"
                   % drift.ROUTING_REASON,
                   "| 3 | `gem-tail` | ![Google Gemini][badge-Gemini] | à compléter | non fixé : à compléter | à compléter | à compléter | %s |"
                   % drift.ROUTING_REASON], "rows to verify: %r" % rows["to_verify"])))

    # AxForge's pricing page: a model priced by the token draws on the account's free tokens, one priced by what it makes
    # does not.
    by_token, by_unit = drift.read_axforge_prices(axforge_page([
        ("AxForge Two : input", "1M tokens"), ("AxForge Two : cached input", "1M tokens"), ("AxForge Two : output", "1M tokens"),
        ("AxForge Voice", "1M characters"), ("AxForge Picture edits", "edit")]))
    judged("AxForge's pricing page is read for the models it prices by the token and those it prices by what they make, "
           "a name less the part of its price, and the table of plans, which counts tokens too, is not a price",
           first_wrong((by_token == {"axforge two"}, "by the token: %r" % by_token),
                       (by_unit == {"axforge voice", "axforge picture edits"}, "by the unit: %r" % by_unit)))
    for label, page, expected in (
            ("a page that no longer states the free tier", axforge_page([("AxForge Two : input", "1M tokens")], False),
             "no longer states the free tier"),
            ("a page that prices no model by the token", axforge_page([("AxForge Voice", "1M characters")]),
             "prices no model by the token"),
            ("a page with no price table", "<p>3M free serverless tokens every 30 days</p>", "prices no model by the token")):
        try:
            drift.read_axforge_prices(page)
            why = "it was read"
        except FetchError as error:
            why = None if expected in str(error) else "the error says %r" % str(error)
        judged("%s is a failed read of AxForge's pricing page, where nothing is free or paid" % label, why)
    catalogue = drift.read_axforge([{"data": [
        {"id": "ax-two", "display_name": "AxForge Two", "type": "chat"},
        {"id": "ax-picture", "display_name": "AxForge Picture", "type": "image"},
        {"id": "ax-picture-pro", "display_name": "AxForge Picture Pro", "type": "image"},
        {"id": "ax-twin-a", "display_name": "AxForge Twin", "type": "chat"},
        {"id": "ax-twin-b", "display_name": "AxForge Twin", "type": "chat"}]}])
    found = drift.axforge_priced_ids(catalogue, {"axforge two", "axforge picture pro edits", "axforge twin", "nobody"})
    judged("a name of AxForge's pricing page is the model whose display name it is, or else the one whose display name "
           "begins it, the longest, and a display name two models share names neither",
           first_wrong((found == {"ax-two", "ax-picture-pro"}, "found %r" % sorted(found))))
    catalogue = drift.read_axforge([{"data": [
        {"id": "ax-page-reader", "display_name": "AxForge Page Reader", "type": "ocr", "context_length": 49152},
        {"id": "ax-pages", "display_name": "AxForge Pages", "type": "ocr"},
        {"id": "ax-null-window", "display_name": "AxForge Null", "type": "ocr", "context_length": None},
        {"id": "ax-true-window", "display_name": "AxForge True", "type": "ocr", "context_length": True},
        {"id": "ax-zero-window", "display_name": "AxForge Zero", "type": "ocr", "context_length": 0},
        {"id": "ax-embed", "display_name": "AxForge Embed", "type": "embeddings", "context_length": 32768}]}])
    usages = catalogue["usages"]
    judged("an AxForge model typed \"ocr\" with a context window is the one AxForge serves on chat completions, a "
           "specialised chat model, and one with none, or with a window that is no positive whole number, keeps the usage "
           "its id gives; another type keeps its own whatever its window",
           first_wrong((usages.get("ax-page-reader") == drift.AXFORGE_CHAT_OCR, "the windowed one: %r" % usages.get("ax-page-reader")),
                       (drift.AXFORGE_CHAT_OCR in drift.SPECIALISED_USAGES, "its kind is no specialised one"),
                       (usages.get("ax-pages") == drift.UNCLASSIFIED, "the one with no window: %r" % usages.get("ax-pages")),
                       ([usages.get(each) for each in ("ax-null-window", "ax-true-window", "ax-zero-window")]
                        == [drift.UNCLASSIFIED] * 3, "a window that is none: %r" % usages),
                       (usages.get("ax-embed") == "embeddings", "the embedding: %r" % usages.get("ax-embed"))))

    def axforge_run(page):
        answers = selftest_answers()
        answers["axforge"]["data"] += [
            {"id": "axforge-two", "object": "model", "owned_by": "axforge", "display_name": "AxForge Two", "type": "chat"},
            {"id": "axforge-voice", "object": "model", "owned_by": "axforge", "display_name": "AxForge Voice", "type": "speech"},
            {"id": "axforge-reader", "object": "model", "owned_by": "axforge", "display_name": "AxForge Reader", "type": "chat"},
            {"id": "axforge-pages", "object": "model", "owned_by": "axforge", "display_name": "AxForge Pages", "type": "ocr",
             "context_length": 49152}]
        answers["axforge_page"] = page
        calls = []
        result = run_online(SELFTEST_TEMPLATE, SELFTEST_KEYS, canned_opener(answers, calls), "2026-01-01")
        proposals = propose_additions(SELFTEST_TEMPLATE, result)
        report = next(each for each in result["providers"] if each["name"] == "axforge")
        return result, proposals, report, calls, render_text(result, "selftest")

    priced_page = axforge_page([("AxForge Two : input", "1M tokens"), ("AxForge Two : output", "1M tokens"),
                                ("AxForge Voice", "1M characters")])
    result, proposals, report, calls, text = axforge_run(priced_page)
    findings = {finding["id"]: finding for finding in report["findings"]}
    voice = next((item for item in proposals["ready"]["items"] if item["id"] == "axforge-voice"), None)
    judged("a NEW AxForge model its pricing page prices by the token is free, one it prices by what it makes is written "
           "paid with the page and the day, and one it prices neither way stays to examine; the page is asked for without "
           "a key",
           first_wrong(
               (report["status"] == "read", "the status is %r" % report["status"]),
               (sorted(findings) == ["axforge-pages", "axforge-reader", "axforge-two", "axforge-voice"],
                "findings %r" % sorted(findings)),
               (findings.get("axforge-two", {}).get("free") is True, "the model priced by the token is not free"),
               ("free" not in [what for what, _ in findings.get("axforge-two", {}).get("missing", [])],
                "the free tier of the model priced by the token is still missing"),
               (findings.get("axforge-voice", {}).get("free") is False and findings.get("axforge-voice", {}).get("priced") is True,
                "the model priced by the unit is not paid"),
               (voice is not None and "AxForge prices it on its pricing page (axforge.ai/pricing/, 2026-01-01)" in voice.get("paid", ""),
                "the paid model is not written paid: %r" % (voice,)),
               (findings.get("axforge-reader", {}).get("free") is False and not findings.get("axforge-reader", {}).get("priced"),
                "the model the page does not price is read free or paid"),
               ("openai/axforge-reader on AxForge: to examine, its free tier is not machine-readable" in text,
                "the model the page does not price is not to examine"),
               ([headers.get("Authorization") for url, headers in calls if url == drift.AXFORGE_FREE_PAGE] == [None],
                "the page is not asked for once without a key")))
    pages = next((item for item in proposals["to_verify"]["items"] if item["id"] == "axforge-pages"), None)
    judged("an AxForge OCR model served on chat completions is proposed in the pull request to verify as a specialised chat "
           "model called by name, with no slot, and never in the ready one",
           first_wrong((findings.get("axforge-pages", {}).get("usage") == drift.AXFORGE_CHAT_OCR,
                        "its usage: %r" % findings.get("axforge-pages", {}).get("usage")),
                       (pages is not None and pages.get("specialised") == drift.AXFORGE_CHAT_OCR,
                        "the item to verify: %r" % (pages,)),
                       (not any(item["id"] == "axforge-pages" for item in proposals["ready"]["items"]),
                        "it is in the ready pull request"),
                       ("an OCR model served on the chat route, which reads a page picture by its card or its id, called by "
                        "name and in no general cascade." in (proposals["to_verify"].get("text") or ""), "the entry or its comment"),
                       (not any(re.search(r"^        - [^\n]*axforge-pages", proposals[kind].get("text") or "", re.M)
                                for kind in ("ready", "to_verify")), "it has a slot")))
    result, proposals, report, calls, text = axforge_run(http_error(500))
    findings = {finding["id"]: finding for finding in report["findings"]}
    judged("an AxForge pricing page that cannot be read is AxForge's error, and leaves every NEW model to examine, none "
           "free and none paid",
           first_wrong(
               (report["status"] == "error" and "its pricing page" in report.get("error", ""), "the report: %r" % report.get("error")),
               (sorted(findings) == ["axforge-pages", "axforge-reader", "axforge-two", "axforge-voice"],
                "findings %r" % sorted(findings)),
               (not any(finding.get("free") or finding.get("priced") for finding in findings.values()),
                "a model is free or paid: %r" % findings)))
    return failures



def run_specialised_usage_cases():
    """A specialised model (a translator, a summariser, a code-apply model, an extractor, an SVG generator, a
    voice-agent model, a domain fine-tune, a search model, a safety classifier) is told by its card first and its
    id second, on every reader that has a card, and never gets the slot a chat model gets: CLAUDE.md keeps it out of
    the general cascades, and in the list. A free one is written called by name in the pull request to verify, with its
    two declarations beside it, and goes to the ready one only once a person keeps it by a reaction."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    # The id alone, the fallback where a catalogue has no card: the families the cards of 2026-11-29 name, and the
    # markers that come first keep what they said.
    by_id = {"tencent/hy-mt2-lite": "translation", "nvidia/riva-translate-4b-instruct-v2": "translation",
             "Olala-v1.0-summarise": "summary", "morph/morph-v3-fast": "code-apply", "relace/relace-apply-3": "code-apply",
             "inference-net/schematron-v2-small": "extractor", "quiverai/arrow-2-telos": "svg-or-caption",
             "perplexity/sonar": "search", "mixedbread/toast-1": "search", "google/shieldgemma-9b": "moderation",
             "nvidia/nemotron-3.5-content-safety": "moderation", "@cf/daily-co/phonellm-mini-alpha-2": "voice-agent",
             "@cf/aisingapore/gemma-sea-lion-v4-27b-it": "domain", "openai/gpt-oss-safeguard-20b": "moderation",
             "perplexity/sonar-deep-research": "agent", "openai/gpt-4o-mini-tts": "speech", "qwen/qwen3.8-27b": "chat",
             "scaledown/toolcall:free": "tool-calls", "nvidia/gliner2-pii": "extractor",
             "nvidia/ai-synthetic-video-detector": "media-detector", "vendor/ai-text-detector-9": "detector",
             "openai/gpt-oss-120b": "chat", "mistral/codestral": "chat", "openai/gpt-5.1-codex": "chat"}
    judged("an id names the specialised families, after every marker that was there before",
           first_wrong(*[(usage_of_id(identifier) == usage, "%s: %r, expected %r" % (identifier, usage_of_id(identifier), usage))
                         for identifier, usage in sorted(by_id.items())]))

    # The cards, as their providers wrote them on 2026-11-29, and general models whose card names a task among its
    # strengths, which stay chat models.
    cards = {
        "Hy-MT2-Lite is Tencent Cloud Hunyuan's lightweight 1.8B translation model, combining efficient performance":
            "translation",
        "ScaleDown Summarize-1 is a task-specific language model for abstractive summarization of long documents":
            "summary",
        "Morph offers a specialized AI model that applies code changes suggested by frontier models": "code-apply",
        "Schematron V2 Small is a specialized model from its maker for extracting structured data from HTML":
            "extractor",
        "SVG generation model with agentic refinement and tool calling.": "svg-or-caption",
        "Designed for scientific chart analysis, video captioning, robotics planning, and visual counting":
            "svg-or-caption",
        "PhoneLLM is an open model tuned for voice agents.": "voice-agent",
        "Perplexity's lightweight offering with search grounding, quicker and cheaper than Sonar Pro.": "search",
        "Built for knowledge-intensive questions, multi-step retrieval, and evidence synthesis.": "search",
        "GPT OSS Safeguard 120B is OpenAI's open-weight safety model for content moderation": "moderation",
        "Ling 3.0 Flash Fin is InclusionAI's finance-enhanced MoE language model": "domain",
        "language model specialized for health and medicine, built on a Mixture-of-Experts": "domain",
        "post-trained from GLM-5.3 Flash for knowledge work in enterprise operations, finance, law": "domain",
        "pretrained and instruct-tuned for the Southeast Asia (SEA) region.": "domain",
        "Interfaze is an AI model built on a new architecture that merges specialized DNN/CNN models with LLMs": "specialised",
        "GLM-4.7-Flash ... Beyond coding, it is also recommended for creative writing, translation, long-context tasks":
            "chat",
        "Gemini 2.5 Flash-Lite ... with configurable thinking budgets and tool connectivity (e.g., Google Search "
        "grounding and code execution).": "chat",
        "including text summarization, classification, sentiment analysis, and code generation.": "chat",
        "Command A ... excelling at tool use, agents, retrieval augmented generation (RAG), and multilingual use cases.":
            "chat",
        "its OCR functionality has undergone a major enhancement.": "chat",
        "Toolcall is a Constrained Decoding Model (CDM) from ScaleDown. ScaleDown Toolcall is constrained to the tools "
        "you supply, so it never generates text or content: it only returns the tool call.": "tool-calls",
        "A model that only returns tool calls for the functions you supply.": "tool-calls",
        "GLiNER2 PII detection model for masking personal data": "extractor",
        "A named entity recognition model for any entity type.": "extractor",
        "Detects AI-generated video and flags synthetic media; an AI synthetic video detector.": "media-detector",
        "Detects deepfake audio and cloned voices in a recording.": "media-detector",
        "A synthetic image detection model.": "media-detector",
        "An AI-generated text detector for essays.": "detector",
        "A vision model for OCR, image detection and captioning.": "chat",
        "A prompt injection classifier for agent inputs.": "classifier",
        "A model with native tool calls and function calling, and it can generate text and code.": "chat",
        "It never stops improving at reasoning; supports tool calls.": "chat",
        "": "chat",
    }
    judged("a chat model's card says what makes it a specialised one, and a general model's card that lists a task "
           "among its strengths does not",
           first_wrong(*[(drift.card_usage("chat", text) == usage, "%r: %r, expected %r" % (text[:60], drift.card_usage(
               "chat", text), usage)) for text, usage in cards.items()],
                       (drift.card_usage("speech", "tuned for voice agents") == "speech",
                        "a card turned a voice into another usage"),
                       (drift.card_usage("embeddings", "a translation model") == "embeddings",
                        "a card turned an embedding model into another usage"),
                       (drift.card_usage("chat", None, ["tool-use", "image-generation"]) == "svg-or-caption",
                        "a tag of Vercel is not read"),
                       (drift.card_usage("chat", "x " * 5000 + "a translation model") == "chat",
                        "a card is read past its limit")))

    # Every reader that has a card reads it.
    openrouter = drift.read_openrouter([{"data": [
        dict(openrouter_model("vendor/turn-11:free"), description="A 7B translation model for 33 languages."),
        dict(openrouter_model("vendor/plain-11:free"), description="A general model, recommended for translation."),
        dict(openrouter_model("vendor/draw-11:free", outputs=("text", "image")), description="A translation model.")]}])
    kilo = drift.read_kilo([{"data": [dict(kilo_model("vendor/turn-12:free"), description="Applies code edits fast: "
                                                                                            "a fast-apply model.")]}])
    page = cloudflare_model("@cf/vendor/talk-13")
    page["description"] = "An open model tuned for voice agents."
    cloudflare = drift.read_cloudflare([cloudflare_page(page)])
    gemini = drift.read_gemini([{"models": [
        {"name": "models/gem-sum-14", "description": "A summarization model for long transcripts.",
         "supportedGenerationMethods": ["generateContent"]},
        {"name": "models/gem-vec-14", "description": "A translation model.", "supportedGenerationMethods": ["embedContent"]}]}])
    vercel = drift.read_vercel([{"data": [
        dict(vercel_model("vendor/vc-extract"), description="Extracting structured data from HTML to a JSON Schema."),
        dict(vercel_model("vendor/vc-draw"), description="Quick drawings.", tags=["image-generation"]),
        dict(vercel_model("vendor/vc-general"), description="A general model for chat and code.", tags=["tool-use"]),
        dict(vercel_model("vendor/vc-vectors", kind="embedding"), description="A translation model.")]}])
    html = vercel_page([("vendor/vc-extract", True, "chat"), ("vendor/vc-draw", True, "chat"),
                        ("vendor/vc-general", True, "chat"), ("vendor/vc-vectors", True, "embedding")])
    drift.add_vercel_free_page(lambda url, headers, *limit: html.encode(), drift.VERCEL_FREE_PAGE, vercel)
    judged("OpenRouter, Kilo, Cloudflare, Gemini and Vercel AI Gateway read the card of a model their catalogue says is "
           "a chat one, and only of those",
           first_wrong(
               (openrouter["usages"] == {"vendor/turn-11:free": "translation", "vendor/plain-11:free": "chat",
                                         "vendor/draw-11:free": "image"}, "OpenRouter: %r" % openrouter["usages"]),
               (kilo["usages"] == {"vendor/turn-12:free": "code-apply"}, "Kilo: %r" % kilo["usages"]),
               (cloudflare["usages"] == {"@cf/vendor/talk-13": "voice-agent"}, "Cloudflare: %r" % cloudflare["usages"]),
               (gemini["usages"] == {"gem-sum-14": "summary", "gem-vec-14": "embeddings"}, "Gemini: %r" % gemini["usages"]),
               (vercel["usages"] == {"vendor/vc-extract": "extractor", "vendor/vc-draw": "svg-or-caption",
                                     "vendor/vc-general": "chat", "vendor/vc-vectors": "embeddings"},
                "Vercel AI Gateway: %r" % vercel["usages"])))

    # BazaarLink lists OpenRouter's shape: a ":free" id priced 0 is free, and its own router, which the list also marks
    # free, picks a model per request and is never offered. A zero-priced id with no suffix is an alias, and a priced
    # one is paid: neither is offered either.
    bazaarlink = drift.read_bazaarlink([{"data": [
        dict(openrouter_model("vendor/plain-21:free"), owned_by="vendor"),
        dict(openrouter_model("vendor/plain-21"), owned_by="vendor"),
        dict(openrouter_model("vendor/priced-21:free", price="0.000001"), owned_by="vendor"),
        dict(openrouter_model("auto:free"), owned_by="bazaarlink")]}])
    judged("BazaarLink offers its ':free' models priced 0, and never its own router, which it still lists as a member",
           first_wrong(
               (set(bazaarlink["candidates"]) == {"vendor/plain-21:free"}, "offered: %r" % bazaarlink["candidates"]),
               (bazaarlink["members"] == {"vendor/plain-21:free", "vendor/plain-21", "vendor/priced-21:free", "auto:free"},
                "members: %r" % bazaarlink["members"]),
               (drift.read_openrouter([{"data": [dict(openrouter_model("auto:free"), owned_by="bazaarlink")]}])["candidates"]
                == {"auto:free": "auto:free"}, "OpenRouter's reader skipped an id by its owner")))

    # MegaNova marks its free-quota models with the tag "free" and no suffix on the id, and a price of 0 alone does not make
    # one free. A role-play model is told by its tag, so it is offered as a specialised one that a router holds, and an
    # embedding model and a reranker are told by their modality.
    def meganova_model(identifier, tags=("text_generation", "free"), price="0.0000", output="text"):
        return {"id": identifier, "name": identifier, "tags": list(tags),
                "pricing": {"prompt": price, "completion": price},
                "architecture": {"output_modalities": [output]}, "context_length": 8192}
    meganova = drift.read_meganova([{"data": [
        meganova_model("vendor/chat-22"),
        meganova_model("vendor/play-22", tags=("text_generation", "best_role_play", "free")),
        meganova_model("vendor/embed-22", tags=("embeddings", "free"), output="embedding"),
        meganova_model("vendor/rank-22", tags=("reranker", "free"), output="rerank"),
        meganova_model("vendor/untagged-22", tags=("text_generation",)),
        meganova_model("vendor/priced-22", price="0.0003")]}])
    judged("MegaNova offers the models tagged 'free' priced 0, the role-play ones as specialised, and no other",
           first_wrong(
               (set(meganova["candidates"]) == {"vendor/chat-22", "vendor/play-22", "vendor/embed-22", "vendor/rank-22"},
                "offered: %r" % meganova["candidates"]),
               (meganova["usages"].get("vendor/chat-22") == "chat", "usages: %r" % meganova["usages"]),
               (meganova["usages"].get("vendor/play-22") == "role-play", "usages: %r" % meganova["usages"]),
               (meganova["usages"].get("vendor/rank-22") == "rerank", "usages: %r" % meganova["usages"]),
               (len(meganova["members"]) == 6, "members: %r" % meganova["members"]),
               (meganova["sheets"].get("vendor/chat-22") == {"max_input_tokens": 8192}, "sheets: %r" % meganova["sheets"])))

    # MegaNova's quota page gives Faster-Whisper a daily quota while its catalogue entry has no "free" tag and prices the audio
    # by the minute. The reader takes the tag as the catalogue's word for "free", so the model is never offered as new; and the
    # diff raises nothing for an entry of the template that the list holds, whatever the tag says, so the run neither flags an
    # active entry as paid nor proposes to comment it out, and a commented-out one is no finding either.
    whisper_listing = drift.read_meganova([{"data": [
        {"id": "Systran/faster-whisper-large-v3", "name": "Faster-Whisper-Large-V3", "tags": ["audio", "speech_to_text", "Whisper"],
         "pricing": {"prompt": "0.00", "completion": "0.00", "audio_per_minute": "0.0060"},
         "architecture": {"input_modalities": ["audio"], "output_modalities": ["text"]}}]}])
    whisper_known = {"Systran/faster-whisper-large-v3": ["faster-whisper-large-v3-meganova"]}
    judged("MegaNova's untagged transcription model is no finding, as an active entry or a commented-out one",
           first_wrong(
               (not whisper_listing["candidates"], "offered: %r" % whisper_listing["candidates"]),
               (whisper_listing["members"] == {"Systran/faster-whisper-large-v3"}, "members: %r" % whisper_listing["members"]),
               (drift.diff("meganova", whisper_listing, whisper_known, {}, set()) == [],
                "an active entry was flagged: %r" % drift.diff("meganova", whisper_listing, whisper_known, {}, set())),
               (drift.diff("meganova", whisper_listing, {}, whisper_known, set()) == [],
                "a commented-out entry was flagged: %r" % drift.diff("meganova", whisper_listing, {}, whisper_known, set()))))

    # Typhoon lists ids and nothing else, and says its whole API is free: every id is offered, and the id alone tells what it is
    # for. An "ocr" part is an OCR model served on the chat route, an "asr" part a transcription, and any other a model tuned
    # for Thai. The parts are told apart whole, so that an id which merely contains the letters is not read as one.
    typhoon = drift.read_typhoon([[
        {"id": "typhoon-v9-30b-instruct", "object": "model", "display_name": "typhoon-v9-30b-instruct"},
        {"id": "typhoon-ocr-v9.1", "object": "model"},
        {"id": "typhoon-ocr", "object": "model"},
        {"id": "typhoon-asr-realtime", "object": "model"},
        {"id": "typhoon-isan-asr-edge", "object": "model"},
        {"id": "typhoon-quasar-instruct", "object": "model"},
        {"id": "typhoon bad id", "object": "model"}]])
    judged("Typhoon offers every id it lists, and tells the kind of each by the parts of its id",
           first_wrong(
               (set(typhoon["candidates"]) == {"typhoon-v9-30b-instruct", "typhoon-ocr-v9.1", "typhoon-ocr",
                                              "typhoon-asr-realtime", "typhoon-isan-asr-edge", "typhoon-quasar-instruct"},
                "offered: %r" % typhoon["candidates"]),
               (typhoon["usages"].get("typhoon-v9-30b-instruct") == "domain", "usages: %r" % typhoon["usages"]),
               (typhoon["usages"].get("typhoon-ocr-v9.1") == drift.TYPHOON_CHAT_OCR, "usages: %r" % typhoon["usages"]),
               (typhoon["usages"].get("typhoon-ocr") == "page-reader", "usages: %r" % typhoon["usages"]),
               (typhoon["usages"].get("typhoon-asr-realtime") == "transcription", "usages: %r" % typhoon["usages"]),
               (typhoon["usages"].get("typhoon-isan-asr-edge") == "transcription", "usages: %r" % typhoon["usages"]),
               (typhoon["usages"].get("typhoon-quasar-instruct") == "domain", "usages: %r" % typhoon["usages"]),
               (typhoon["unsafe"] == 1, "unsafe: %r" % typhoon["unsafe"]),
               (len(typhoon["members"]) == 7, "members: %r" % typhoon["members"])))
    # Its answer is the array alone, as api.opentyphoon.ai/v1/models gives it; the OpenAI shape the rest of its API follows
    # would be another answer, which the run reports unread rather than taking for an empty list.
    try:
        drift.read_typhoon([{"object": "list", "data": [{"id": "typhoon-v9-30b-instruct", "object": "model"}]}])
        wrapped = "read"
    except drift.FetchError as error:
        wrapped = str(error)
    judged("Typhoon's answer is read as the bare array it is, and an answer wrapped in a \"data\" object is a failed read",
           None if wrapped == "the answer is no list" else "the wrapped answer gave %r" % wrapped)

    # Moondream lists its models "moondream/<id>" with a price and a sheet and no flag for free, since its free plan is a monthly
    # credit: every model listed is offered, a specialised one, under the id the route takes, which is the list's less its prefix.
    moondream = drift.read_moondream([{"data": [
        {"id": "moondream/moondream-v9", "name": "Moondream 9", "context_length": 32000, "max_output_length": 4096,
         "input_modalities": ["text", "image"], "output_modalities": ["text"],
         "pricing": {"prompt": "0.0000003", "completion": "0.0000025"}},
        {"id": "other-v9", "name": "Other", "context_length": 0, "input_modalities": ["text"]},
        {"id": "moondream/bad id"}]}])
    judged("Moondream offers every model it lists as a specialised one, under the id of the route, with the sheet its list states",
           first_wrong(
               (set(moondream["candidates"]) == {"moondream-v9", "other-v9"}, "offered: %r" % moondream["candidates"]),
               (moondream["usages"].get("moondream-v9") == "domain", "usages: %r" % moondream["usages"]),
               (moondream["sheets"].get("moondream-v9") == {"max_input_tokens": 32000, "max_output_tokens": 4096,
                                                            "supports_vision": True}, "sheets: %r" % moondream["sheets"]),
               (moondream["sheets"].get("other-v9") == {"supports_vision": False}, "sheets: %r" % moondream["sheets"]),
               (moondream["unsafe"] == 1, "unsafe: %r" % moondream["unsafe"]),
               (len(moondream["members"]) == 3, "members: %r" % moondream["members"])))

    # SEA-LION's list is a bare list of ids, read with a key, which the id sorts: the family's own name is a model tuned for
    # Southeast Asian languages (a domain one), "embed" or BAAI's "bge-" an embedding and "guard" a safety classifier, each
    # offered under its id.
    sealion = drift.read_sealion([{"data": [
        {"id": "aisingapore/Chat-SEA-LION-v9-27B-IT", "object": "model"},
        {"id": "aisingapore/SEA-LION-Embed-9-600M", "object": "model"},
        {"id": "aisingapore/SEA-Guard-9", "object": "model"},
        {"id": "BAAI/bge-m3", "object": "model"},
        {"id": "aisingapore/bad id", "object": "model"}]}])
    judged("SEA-LION offers every model it lists, of the usage its id gives it",
           first_wrong(
               (set(sealion["candidates"]) == {"aisingapore/Chat-SEA-LION-v9-27B-IT", "aisingapore/SEA-LION-Embed-9-600M",
                                               "aisingapore/SEA-Guard-9", "BAAI/bge-m3"}, "offered: %r" % sealion["candidates"]),
               (sealion["usages"].get("aisingapore/Chat-SEA-LION-v9-27B-IT") == "domain", "usages: %r" % sealion["usages"]),
               (sealion["usages"].get("aisingapore/SEA-LION-Embed-9-600M") == "embeddings", "usages: %r" % sealion["usages"]),
               (sealion["usages"].get("aisingapore/SEA-Guard-9") == "moderation", "usages: %r" % sealion["usages"]),
               (sealion["usages"].get("BAAI/bge-m3") == "embeddings", "usages: %r" % sealion["usages"]),
               (sealion["unsafe"] == 1, "unsafe: %r" % sealion["unsafe"]),
               (len(sealion["members"]) == 5, "members: %r" % sealion["members"])))

    # Inpherio's listing is a list of the models live on its grid, each with a type, tags and, where it is free, a "free_tier": only
    # such a model is offered, of the usage its type and tags give it, and the sheet is the usable context and the longest answer.
    # A free tier marked "credit_only" is free only for an account in credit, which the template's is not: that model is a notice.
    inpherio = drift.read_inpherio([[
        {"model_id": "chat-9:2b", "type": "llm", "tags": ["vision", "tools"], "usable_context": 32768,
         "free_tier": {"max_tokens_per_call": 600}},
        {"model_id": "guard-9:1b", "type": "llm", "tags": ["safety"], "free_tier": {"max_tokens_per_call": 256}},
        {"model_id": "calls-9:latest", "type": "llm", "tags": ["tools", "router"], "free_tier": {"max_tokens_per_call": 400}},
        {"model_id": "embed-9:latest", "type": "embedding", "free_tier": {"hourly_calls": 20}},
        {"model_id": "Vendor/whisper-9", "type": "stt", "free_tier": {"hourly_calls": 5}},
        {"model_id": "paid-9:70b", "type": "llm", "tags": ["tools"], "usable_context": 8192},
        {"model_id": "credit-9:2b", "type": "llm", "tags": ["tools"], "usable_context": 8192,
         "free_tier": {"max_tokens_per_call": 300, "credit_only": True}},
        {"model_id": "open-9:1b", "type": "llm", "tags": [], "usable_context": 8192,
         "free_tier": {"max_tokens_per_call": 400, "credit_only": False}},
        {"model_id": "bad id", "type": "llm", "free_tier": {"max_tokens_per_call": 100}}]])
    judged("Inpherio offers only a model with a free tier, of the usage its type and tags give it, and lists the others as members",
           first_wrong(
               (set(inpherio["candidates"]) == {"chat-9:2b", "guard-9:1b", "calls-9:latest", "embed-9:latest", "Vendor/whisper-9",
                                                "open-9:1b"},
                "offered: %r" % inpherio["candidates"]),
               (inpherio["usages"].get("chat-9:2b") == "chat", "usages: %r" % inpherio["usages"]),
               (inpherio["usages"].get("guard-9:1b") == "moderation", "usages: %r" % inpherio["usages"]),
               (inpherio["usages"].get("calls-9:latest") == "tool-calls", "usages: %r" % inpherio["usages"]),
               (inpherio["usages"].get("embed-9:latest") == "embeddings", "usages: %r" % inpherio["usages"]),
               (inpherio["usages"].get("Vendor/whisper-9") == "transcription", "usages: %r" % inpherio["usages"]),
               (inpherio["sheets"].get("chat-9:2b") == {"max_input_tokens": 32768, "max_output_tokens": 600,
                                                        "supports_vision": True}, "sheets: %r" % inpherio["sheets"]),
               ("paid-9:70b" in inpherio["members"], "members: %r" % inpherio["members"]),
               ("credit-9:2b" in inpherio["members"] and inpherio["notices"] == {"credit-9:2b": {"what": "credit"}},
                "credit-only: %r, %r" % (inpherio["members"], inpherio["notices"])),
               ("credit-9:2b" not in inpherio["sheets"], "sheets: %r" % inpherio["sheets"]),
               (drift.notice_head("credit", None) == "free only for an account in credit", "head: %r" % drift.notice_head("credit", None)),
               (inpherio["unsafe"] == 1, "unsafe: %r" % inpherio["unsafe"])))

    # A role-play model its provider tags is the one specialised kind whose router holds it and whose kind its catalogue states:
    # it is written in the ready pull request at once, under the plain free-tier note and in the group of that router, where
    # every other specialised model waits in the one to verify for a person's reaction.
    play_text = SELFTEST_TEMPLATE.replace(
        "credential_list:\n", "credential_list:\n  - credential_name: meganova-selftest\n    credential_info: {}\n"
        "    credential_values:\n      api_key: \"os.environ/MEGANOVA_API_KEY_SELFTEST\"\n", 1).replace(
        "  - model_name: voyage-one\n", '  - model_name: play-one\n    model_info:\n      access_groups: ["Fiction", "Public-Data-Only"]\n'
        '    litellm_params:\n      model: openai/vendor/play-one\n      max_retries: 0\n'
        '      api_base: "https://api.meganova.ai/v1"\n      litellm_credential_name: "meganova-selftest"\n\n'
        "  - model_name: voyage-one\n", 1)
    play_answers = proposal_answers()
    play_answers["meganova"] = {"data": [
        {"id": identifier, "name": identifier, "tags": ["text_generation"] + extra + ["free"], "context_length": 65536,
         "pricing": {"prompt": "0.0000", "completion": "0.0000"}, "architecture": {"output_modalities": ["text"]}}
        for identifier, extra in (("vendor/play-one", ["best_role_play"]), ("vendor/play-31", ["best_role_play"]),
                                  ("vendor/chat-31", []))]}
    _, play_proposals = proposal_run(play_text, play_answers)
    play_items = {item["id"]: item for kind in ("ready", "to_verify") for item in play_proposals[kind]["items"]}
    play_ready = {item["id"] for item in play_proposals["ready"]["items"]}
    play_written = play_proposals["ready"].get("text") or ""
    judged("a free role-play model its provider tags is written in the ready pull request at once, in the group of its router "
           "and under the plain free-tier note, with no person's decision",
           first_wrong(
               ("vendor/play-31" in play_ready and "vendor/chat-31" in play_ready, "ready: %r" % sorted(play_ready)),
               (play_items.get("vendor/play-31") == {"provider": "meganova", "id": "vendor/play-31", "name": "play-31-meganova",
                                                     "specialised": "role-play", "sheet": {"max_input_tokens": 65536}},
                "the item: %r" % play_items.get("vendor/play-31")),
               ("vendor/play-31" not in {item["id"] for item in play_proposals["to_verify"]["items"]}, "it waits to verify"),
               ('  # Proposed by the drift run on 2026-01-01: listed free by "api.meganova.ai/v1/models" that day.\n'
                '  - model_name: play-31-meganova\n    model_info:\n      access_groups: ["Fiction", "Public-Data-Only"]\n'
                in play_written, "the entry or its note"),
               ("kept out of the general cascades" not in play_written, "the comment says its kind is a guess"),
               ("vendor/play-one" not in play_items, "an entry the template holds is proposed again"),
               ("sans attendre une personne" in (play_proposals["ready"].get("body") or ""), "the body does not say why it is ready")))

    # What becomes of one: an entry called by name in the pull request to verify alone, with no slot and no rank; a
    # safety classifier is written in its mode, in no cascade.
    answers = proposal_answers()
    answers["openrouter"]["data"] += [
        dict(openrouter_model("vendor/turn-15:free"), description="A translation model for 33 languages."),
        dict(openrouter_model("vendor/judge-15:free"), description="An open-weight safety model for content moderation."),
        openrouter_model("vendor/rank-15:free", outputs=("rerank",))]
    answers["rankings"]["data"].append(ranking_model("turn-15", "Turn 15", 40, 30, 200, 0.0))
    result, proposals = proposal_run(SELFTEST_TEMPLATE, answers)
    findings = {finding["id"]: finding for report in result["providers"] for finding in report["findings"]
                if finding["kind"] == "new"}
    items = {item["id"]: item for kind in ("ready", "to_verify") for item in proposals[kind]["items"]}
    ready_ids = {item["id"] for item in proposals["ready"]["items"]}
    texts = [proposals[kind].get("text") or "" for kind in ("ready", "to_verify")]
    verify_text, verify_body = proposals["to_verify"].get("text") or "", proposals["to_verify"].get("body") or ""
    turn, judge = findings.get("vendor/turn-15:free", {}), findings.get("vendor/judge-15:free", {})
    judged("a NEW free specialised model is an entry called by name in the pull request to verify, never in the ready one, "
           "with no slot and no rank",
           first_wrong(
               (turn.get("usage") == "translation" and judge.get("usage") == "moderation",
                "usages %r %r" % (turn.get("usage"), judge.get("usage"))),
               (turn.get("proposed") == "to_verify" and "unproposed" not in turn, "the finding: %r" % turn),
               (items.get("vendor/turn-15:free") == {"provider": "openrouter", "id": "vendor/turn-15:free",
                                                     "name": "turn-15-free", "specialised": "translation"},
                "the item: %r" % items.get("vendor/turn-15:free")),
               ("vendor/turn-15:free" not in ready_ids and "turn-15" not in texts[0], "the translator is ready"),
               ("vendor/fresh:free" in ready_ids, "a free chat model the run knows everything of is no longer ready"),
               ("  - model_name: turn-15-free\n" in verify_text and "a translation model by its card or its id, called by "
                "name and in no general cascade." in verify_text, "the entry or its comment"),
               (not any(re.search(r"^        - [^\n]*turn-15", text, re.M) for text in texts), "the translator has a slot"),
               (not any(row["id"] == "vendor/turn-15:free" for row in result["ranked"]), "the translator was ranked"),
               ("**Type.**" in verify_body and "LITELLM_CALLED_BY_NAME" in verify_body, "the body asks nobody to confirm its kind"),
               ("Un modèle spécialisé se décide de même" in verify_body and "Réagir au commentaire du modèle" in verify_body,
                "the body does not say that a reaction decides it"),
               ("vendor/judge-15:free" in items and items["vendor/judge-15:free"].get("usage") == "moderation",
                "the safety classifier is not proposed in its mode: %r" % items.get("vendor/judge-15:free")),
               (not any(re.search(r"^        - [^\n]*judge-15", text, re.M) for text in texts),
                "the safety classifier has a cascade slot")))

    # A person's reaction decides it like any model to verify: kept, it is written active in the ready pull request under
    # the note of the decision, called by name with no slot; set aside, it is its drift-ignore line there.
    day = {"by": "tigerblue77", "on": "2026-02-02"}
    turn_id = "openrouter/vendor/turn-15:free"
    kept_run = propose_additions(SELFTEST_TEMPLATE, result, decisions=({turn_id: dict(action="keep", **day)}, []))
    kept_items = {item["id"]: item for item in kept_run["ready"]["items"]}
    kept_text, kept_body = kept_run["ready"].get("text") or "", kept_run["ready"].get("body") or ""
    judged("a specialised model a person kept is written active in the ready pull request under the note of the decision, "
           "called by name with no slot, and leaves the pull request to verify",
           first_wrong(
               (kept_items.get("vendor/turn-15:free") == {"provider": "openrouter", "id": "vendor/turn-15:free",
                                                          "name": "turn-15-free", "specialised": "translation",
                                                          "verified": day}, "the item: %r" % kept_items.get("vendor/turn-15:free")),
               ("vendor/turn-15:free" not in {item["id"] for item in kept_run["to_verify"]["items"]}, "it stays to verify"),
               ("  # Verified by tigerblue77 on 2026-02-02: %s.\n  - model_name: turn-15-free\n" % turn_id in kept_text,
                "the entry or its note"),
               ("a translation model by its card or its id, called by name and in no general cascade." not in kept_text,
                "the comment still says the run alone told its kind"),
               (not re.search(r"^        - [^\n]*turn-15", kept_text, re.M), "the translator has a slot"),
               ("confirmé par tigerblue77 le 2026-02-02" in kept_body and "LITELLM_CALLED_BY_NAME" in kept_body,
                "the body does not say who confirmed its kind")))
    dropped_run = propose_additions(SELFTEST_TEMPLATE, result, decisions=({turn_id: dict(action="drop", **day)}, []))
    dropped_text = dropped_run["ready"].get("text") or ""
    judged("a specialised model a person set aside is its drift-ignore line in the ready pull request, and no entry",
           first_wrong(("  # drift-ignore: %s -- set aside by tigerblue77 on 2026-02-02" % turn_id in dropped_text,
                        "the drift-ignore line"),
                       ("model: openrouter/vendor/turn-15:free" not in dropped_text, "an entry is written for it"),
                       ("vendor/turn-15:free" not in {item["id"] for item in dropped_run["to_verify"]["items"]},
                        "it stays to verify")))

    # The same model where no addition can carry it stays a line with what it is and its entry to paste: after commented-out
    # entries only, it would be the first active one of its provider, which a person writes.
    commented = proposal_answers()
    commented["mistral"]["data"].append(dict(id="mistral-translate-15", description="A translation model.",
                                             capabilities={"completion_chat": True}))
    paid_result, paid_proposals = proposal_run(paid_template("MISTRAL_API_KEY_SELFTEST", "GROQ_API_KEY_SELFTEST"), commented)
    mistral_turn = next((finding for report in paid_result["providers"] for finding in report["findings"]
                         if finding["id"] == "mistral-translate-15"), {})
    judged("a specialised model no addition can carry, after commented-out entries only, is a line with what it is, never "
           "an addition",
           first_wrong((mistral_turn.get("usage") in drift.SPECIALISED_USAGES, "usage %r" % mistral_turn.get("usage")),
                       (not mistral_turn.get("proposed") and "un modèle" in mistral_turn.get("unproposed", "")
                        and "LITELLM_CALLED_BY_NAME" in mistral_turn.get("unproposed", ""), "the finding: %r" % mistral_turn),
                       (not any("mistral-translate-15" in (paid_proposals[kind].get("text") or "")
                                for kind in ("ready", "to_verify")), "it is in a template proposed")))

    # On the repository's own files, the entry's two declarations are written and both checks of the documents read them.
    real = CONFIG.read_text(encoding="utf-8")
    routing, compose = drift.ROUTING.read_text(encoding="utf-8"), drift.COMPOSE_CHECK.read_text(encoding="utf-8")
    real_items = [{"provider": "openrouter", "id": "vendor/turn-16:free", "name": "turn-16-free", "specialised": "translation"},
                  {"provider": "vercel", "id": "vendor/sum-16", "name": "sum-16-vercel", "specialised": "summary"}]
    real_built, real_problem = build_additions(real, "2026-01-01", "to_verify", real_items)
    real_made, real_why = drift.addition_companions(routing, compose, real, real_items, "to_verify")
    def called_by_name(text):
        """{name: its reason, or "" where it is no plain text} of the literal rows of LITELLM_CALLED_BY_NAME in "text", read
        without running the check, which reads files around it."""
        return {key.value: value.value if isinstance(value, ast.Constant) else ""
                for node in ast.parse(text).body if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "LITELLM_CALLED_BY_NAME"
                for key, value in zip(node.value.keys, node.value.values) if isinstance(key, ast.Constant)}

    declared, declared_before = called_by_name((real_made or {}).get("compose", "")), called_by_name(compose)
    named_rows = [line for line in (real_made or {}).get("routing", "").split("\n")
                  if line.startswith("| ") and ("`turn-16-free`" in line or "`sum-16-vercel`" in line)]
    judged("on the repository's files, a specialised model gets a row of the entries called by name and of "
           "LITELLM_CALLED_BY_NAME, no row of a router, and both checks of the documents accept them",
           first_wrong((real_problem is None and real_why is None, real_problem or real_why),
                       (addition_problem(real, real_built, real_items) is None, addition_problem(real, real_built, real_items)),
                       (len(named_rows) == 2 and all("d'après sa fiche ou son identifiant" in line and "| — | — |" in line
                                                     for line in named_rows), named_rows),
                       ((real_made or {}).get("routing", "").index("`turn-16-free`") > (real_made or {}).get(
                           "routing", "").index("### Entrées appelées par leur nom") if named_rows else False,
                        "a row is outside the section of the entries called by name"),
                       (set(declared) - set(declared_before) == {"turn-16-free", "sum-16-vercel"}
                        and {name: declared[name] for name in declared_before} == declared_before, "LITELLM_CALLED_BY_NAME"),
                       (declared.get("turn-16-free", "").startswith("a translation model, "), "the reason of the row"),
                       (drift.routing_problem(real, real_built, routing, real_made["routing"],
                                              drift.addition_named(real_items)) is None if real_made else False,
                        drift.routing_problem(real, real_built, routing, real_made["routing"], drift.addition_named(real_items))
                        if real_made else "no rows"),
                       (drift.routing_problem(real, real_built, routing, routing, drift.addition_named(real_items)) is not None,
                        "a document without the rows reads back")))

    # Kept by a person, the same models go to the ready pull request, and their declarations say a person confirmed them
    # on the day; only a decision the gate job read makes a specialised model ready.
    kept_items = [dict(each, verified={"by": "tigerblue77", "on": "2026-02-02"}) for each in real_items]
    kept_built, kept_problem = build_additions(real, "2026-01-01", "ready", kept_items)
    kept_made, kept_why = drift.addition_companions(routing, compose, real, kept_items, "ready")
    kept_declared = called_by_name((kept_made or {}).get("compose", ""))
    kept_rows = [line for line in (kept_made or {}).get("routing", "").split("\n")
                 if line.startswith("| ") and ("`turn-16-free`" in line or "`sum-16-vercel`" in line)]
    judged("on the repository's files, a specialised model a person kept is written in the ready pull request with no slot, "
           "and its two declarations say a person confirmed it on the day, naming nobody; both checks accept them",
           first_wrong((kept_problem is None and kept_why is None, kept_problem or kept_why),
                       (addition_problem(real, kept_built, kept_items) is None, addition_problem(real, kept_built, kept_items)),
                       ("# Verified by tigerblue77 on 2026-02-02: openrouter/vendor/turn-16:free." in (kept_built or ""),
                        "the note of the decision"),
                       (not re.search(r"^        - [^\n]*turn-16-free", kept_built or "", re.M), "the translator has a slot"),
                       (len(kept_rows) == 2 and all("confirmé par une personne le 2026-02-02" in line for line in kept_rows)
                        and not any("tigerblue77" in line for line in kept_rows), kept_rows),
                       (kept_declared.get("turn-16-free") == "a translation model, " + drift.NAMED_VERIFIED_REASON % "2026-02-02",
                        "the reason of the row: %r" % kept_declared.get("turn-16-free")),
                       (drift.routing_problem(real, kept_built, routing, kept_made["routing"],
                                              drift.addition_named(kept_items)) is None if kept_made else False,
                        "the routing document does not read back")))
    judged("a specialised model is ready only once a person kept it, and to verify only until then",
           first_wrong((build_additions(real, "2026-01-01", "ready", real_items)[1] is not None,
                        "a specialised model nobody kept is written ready"),
                       (build_additions(real, "2026-01-01", "to_verify", kept_items)[1] is not None,
                        "a specialised model a person kept is written to verify")))
    # A role-play model of MegaNova on the repository's own files: ready with no person's note, in the group of Fiction, with
    # its slot at the tail of that cascade and its row at the end of that table, and none of a model called by name.
    play_items = [{"provider": "meganova", "id": "vendor/play-16", "name": "play-16-meganova", "specialised": "role-play"}]
    play_built, play_problem = build_additions(real, "2026-01-01", "ready", play_items)
    play_made, play_why = drift.addition_companions(routing, compose, real, play_items, "ready")
    play_rows = [line for line in (play_made or {}).get("routing", "").split("\n") if "`play-16-meganova`" in line]
    judged("on the repository's files, a role-play model of MegaNova is written in the ready pull request with its slot in "
           "Auto-Fiction and its row there, and no declaration of a model called by name",
           first_wrong((play_problem is None and play_why is None, play_problem or play_why),
                       (addition_problem(real, play_built, play_items) is None, addition_problem(real, play_built, play_items)),
                       ('# Proposed by the drift run on 2026-01-01: listed free by "api.meganova.ai/v1/models" that day.\n'
                        '  - model_name: play-16-meganova\n    model_info:\n      access_groups: ["Fiction", "Public-Data-Only"]\n'
                        in (play_built or ""), "the entry or its note"),
                       (len(re.findall(r"^        - play-16-meganova$", play_built or "", re.M)) == 1, "the slot"),
                       (len(play_rows) == 1 and "gratuit, lu par la veille" in play_rows[0], play_rows),
                       ("play-16-meganova" not in called_by_name((play_made or {}).get("compose", "")), "declared called by name"),
                       (drift.routing_problem(real, play_built, routing, play_made["routing"],
                                              drift.addition_named(play_items)) is None if play_made else False,
                        "the routing document does not read back"),
                       ("kept out of the general cascades" in (build_additions(real, "2026-01-01", "to_verify", play_items)[0] or ""),
                        "the one to verify no longer says that its kind is a guess")))
    judged("a specialised kind is no mode, no slot and nothing a pull request of additions writes",
           first_wrong(*[(not drift.servable("openrouter", usage) and drift.slot_router("openrouter", usage) is None
                          and usage not in drift.USAGE_MODES and usage not in drift.UNWRITTEN_USAGES
                          and "appelée par son nom" in drift.by_hand_reason(usage)
                          and "called by name" in drift.by_hand_text(usage), usage)
                         for usage in drift.SPECIALISED_USAGES]))
    rank = findings.get("vendor/rank-15:free", {})
    judged("a NEW model of a pair LiteLLM cannot call is a line with that reason, never an addition, and the same kind "
           "is still written for a provider LiteLLM calls it for",
           first_wrong(
               (rank.get("usage") == "rerank", "usage %r" % rank.get("usage")),
               ("vendor/rank-15:free" not in items and not rank.get("proposed"), "the reranker was proposed"),
               ("UNCALLABLE_PAIRS" in rank.get("unproposed", "") and "Unsupported provider: openrouter" in rank.get(
                   "unproposed", ""), "the reason: %r" % rank.get("unproposed")),
               (not any("rank-15" in text for text in texts), "the reranker is in a template proposed"),
               ("no entry is written" in drift.by_hand_text("rerank", "openrouter")
                and "is proposed" in drift.by_hand_text("rerank", "voyageai"), "the report line"),
               (not drift.servable("openrouter", "rerank") and drift.servable("voyageai", "rerank")
                and drift.servable("openrouter", "embeddings") and drift.servable("groq", "transcription"),
                "the table refuses more or less than its rows"),
               (("rerank", "openrouter") in drift.UNCALLABLE_PAIRS, "the first row is gone")))
    return failures


def run_carried_cases():
    """What the issue used to carry, now that only an unreadable catalogue opens one: an announced
    retirement in the body of the deletion pull request, a model free again in the body of the pull
    request of additions that concerns it, a NEW model no pull request proposes in the body of the one to
    verify, and all of it, with the rest, in the run's summary, which is where it stays in a run with no
    pull request to carry it."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    def section(body, heading):
        """The text of a section of "body", from its heading to the next one, or ""."""
        if heading not in body:
            return ""
        return body.split(heading, 1)[1].split("\n## ", 1)[0]

    def week(answers):
        result = run_online(SELFTEST_TEMPLATE, RANKING_KEYS, canned_opener(answers, []), "2026-01-01")
        new_text = apply_to_result(SELFTEST_TEMPLATE, result)
        proposals = propose_additions(SELFTEST_TEMPLATE, result)
        return (result, new_text, proposals, render_summary(result, "selftest"),
                render_pr_body(result) if result["removals"]["changed"] else None)

    def news(answers, fresh=True):
        """"answers" with a model free again (paid-one), an announced retirement (free-one) and, unless
        "fresh" is false, the one model the run knows everything of."""
        readied = {"vendor/fresh:free", "vendor/rough-cut:free", "vendor/unmeasured:free", "vendor/gateway-fresh:free",
                   "vendor/gateway-plain"}
        listing = [openrouter_model("vendor/one:free", expiration="2026-02-01") if model["id"] == "vendor/one:free"
                   else model for model in answers["openrouter"]["data"]
                   if fresh or model["id"] not in readied]
        kilo = [model for model in answers["kilo"]["data"] if fresh or model["id"] not in readied]
        return dict(answers, openrouter={"data": listing + [openrouter_model("vendor/paid-one:free")]},
                    kilo={"data": kilo})

    retiring = proposal_answers()
    retiring["groq"] = {"data": [model for model in retiring["groq"]["data"] if model["id"] != "vendor/fast"]}
    result, new_text, proposals, summary, pr = week(news(retiring))
    ready, to_verify = proposals["ready"]["body"], proposals["to_verify"]["body"]
    notice = section(pr or "", "## Retraits annoncés")
    judged("an announced retirement is in the body of the deletion pull request, under a heading that does not hold its merge",
           first_wrong(
               (pr is not None and "model: groq/vendor/fast" not in new_text, "nothing was deleted"),
               ("`openrouter/vendor/one:free` (`free-one`) : expiration annoncée (`2026-02-01`)" in notice,
                "the deletion pull request does not carry it: %r" % notice[:300]),
               ("`groq/vendor/fast`" not in notice, "a deletion is listed as announced"),
               (REVIEW_HEADING not in (pr or ""), "the announcement asks for a reading, which holds the merge back")))
    judged("a model free again is in the body of the pull request of ready additions, and not in the other one",
           first_wrong(
               ("`openrouter/vendor/paid-one:free` (`paid-one`)" in section(ready, "## De nouveau gratuits sur OpenRouter"),
                "the ready pull request does not carry it"),
               ("## De nouveau gratuits" not in to_verify, "the one to verify carries it too")))
    left = section(to_verify, UNCARRIED_HEADING)
    judged("a NEW model no pull request proposes is in the body of the one to verify, with why and its entry",
           first_wrong(
               ("`cerebras/cb-new`" in left and "aucune entrée de ce fournisseur" in left,
                "a provider with no entry is not carried: %r" % left[:300]),
               ("`openrouter/~~vendor/odd:free`" in left and "`gemini/gemini-odd-`" in left and "forme" in left,
                "an id of another spelling is not carried"),
               (left.count("```yaml") == 3 and "model: cerebras/cb-new" in left
                and 'litellm_credential_name: "cerebras-<ACCOUNT>"' in left, "the entries to complete are missing"),
               ("vendor/fresh:free" not in left and "gemini-10-pro" not in left, "a proposed model is listed as not proposed"),
               (UNCARRIED_HEADING not in ready, "the ready pull request carries them")))
    judged("the run's summary has all of it, the router contracts' place and the coverage included",
           first_wrong(
               (all(heading in summary for heading in ("## Supprimés par la pull request", "## Retraits annoncés",
                                                       "## De nouveau gratuits sur OpenRouter",
                                                       "## Nouveaux modèles à examiner", "## Couverture")),
                "a section is missing from the summary"),
               ("`cerebras/cb-new`" in summary and "Aucune dérive." not in summary, "what nothing carries is not there"),
               ("<!--" not in summary, "the summary carries the marker of the issue")))

    result, _, proposals, summary, _ = week(news(proposal_answers(), fresh=False))
    judged("a model free again goes to the pull request of the models to verify when no ready one is opened",
           first_wrong(
               (proposals["ready"]["items"] == [], "a model is ready"),
               ("`openrouter/vendor/paid-one:free` (`paid-one`)" in section(proposals["to_verify"]["body"],
                                                          "## De nouveau gratuits sur OpenRouter"),
                "the pull request to verify does not carry it")))

    result, new_text, proposals, summary, pr = week(news(dict(answers_listing(SELFTEST_TEMPLATE),
                                                              rankings=ranking_page()), fresh=False))
    judged("a run with no pull request to carry them leaves the announcement and the model free again to the summary",
           first_wrong(
               (pr is None and new_text == SELFTEST_TEMPLATE, "something was deleted"),
               (not any(part["items"] for part in proposals.values()), "something was proposed"),
               ("`openrouter/vendor/one:free`" in section(summary, "## Retraits annoncés")
                and "`openrouter/vendor/paid-one:free` (`paid-one`)" in section(summary, "## De nouveau gratuits sur OpenRouter"),
                "the summary does not carry them"),
               (exit_status(result) == 1 and unreadable_providers(result) == [],
                "a run of drift alone names a catalogue as unreadable")))

    failing = dict(answers_listing(SELFTEST_TEMPLATE), groq=leaky_401("groq"))
    result = run_online(SELFTEST_TEMPLATE, SELFTEST_KEYS, canned_opener(failing, []), "2026-01-01")
    summary = render_summary(result, "selftest")
    judged("a catalogue that could not be read is named with the class of its status, and the summary says when the issue opens",
           first_wrong(
               (unreadable_providers(result) == [("groq", "4xx")], "unreadable: %r" % unreadable_providers(result)),
               ("n'ouvre son issue que si la dernière tentative ne le lit toujours pas" in section(summary, "## Erreurs"),
                "the summary does not say what the error leads to"),
               ("SECRET" not in summary, "a key reached the summary")))
    unreadable_file = run_online("model_list: [\n", SELFTEST_KEYS, canned_opener(failing, []), "2026-01-01")
    judged("a model list that cannot be read names no catalogue either way",
           None if unreadable_providers(unreadable_file) is None else "it named %r" % unreadable_providers(unreadable_file))
    judged("the class of a failure is that of its status, and says nothing else",
           first_wrong(*[(error_class(error) == expected, "%r gave %r" % (error, error_class(error))) for error, expected in (
               (FetchError("HTTP 404", 404), "4xx"), (FetchError("HTTP 302", 302), "3xx"),
               (FetchError("HTTP 503", 503), "5xx"), (FetchError("HTTP 999", 999), "answer"),
               (FetchError("network error: timed out"), "network"),
               (FetchError("the answer is not JSON"), "answer"))]))
    return failures


def run_proposal_command_line_cases():
    """"--proposals" and "--unreadable" end to end: the files the workflow reads are written, the ones of
    a run with nothing to propose are taken back, and the catalogues that could not be read are named
    with the class of their failure and nothing else."""
    failures = 0
    with tempfile.TemporaryDirectory() as directory:
        config = os.path.join(directory, "config.yaml.j2")
        folder = os.path.join(directory, "proposals")
        unread_file = os.path.join(directory, "unreadable.txt")
        Path(config).write_text(SELFTEST_TEMPLATE, encoding="utf-8")
        arguments = ["--online", "--config", config, "--proposals", folder, "--unreadable", unread_file]

        def run(answers, flags=arguments):
            environment = RANKING_KEYS if "rankings" in answers else SELFTEST_KEYS
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try:
                    return main(flags, opener=canned_opener(answers, []), environment=environment)
                except SystemExit as error:
                    return error.code

        def files():
            return sorted(os.listdir(folder)) if os.path.isdir(folder) else []

        def unread():
            return Path(unread_file).read_text(encoding="utf-8") if os.path.exists(unread_file) else None

        status = run(proposal_answers())
        data = json.loads(Path(folder, "proposals.json").read_text(encoding="utf-8"))
        steps = [
            ("--proposals writes the data, and the body, commit and file of each pull request",
             status == 1 and files() == ["proposals.json", "ready_body.md", "ready_commit.txt",
                                         "ready_template.j2", "to_verify_body.md", "to_verify_commit.txt",
                                         "to_verify_template.j2"]
             and sorted(data) == ["date", "ready", "to_verify"]
             and data["ready"] == {"complete": True, "items": [
                 {"provider": "openrouter", "id": "vendor/fresh:free", "name": "fresh-free"},
                 {"provider": "openrouter", "id": "vendor/rough-cut:free", "name": "rough-cut-free", "unmeasured": True},
                 {"provider": "openrouter", "id": "vendor/unmeasured:free", "name": "unmeasured-free",
                  "unmeasured": True},
                 {"provider": "kilo", "id": "vendor/gateway-fresh:free", "name": "gateway-fresh-kilo"},
                 {"provider": "kilo", "id": "vendor/gateway-plain", "name": "gateway-plain-kilo", "unmeasured": True}]}
             and Path(config).read_text(encoding="utf-8") == SELFTEST_TEMPLATE),
            ("--unreadable is an empty file when every catalogue was read, whatever drifted", unread() == ""),
        ]
        only_new = answers_listing(SELFTEST_TEMPLATE)
        only_new["groq"]["data"] = [model for model in only_new["groq"]["data"] if model["id"] != "vendor/fast"]
        only_new["groq"]["data"].append({"id": "vendor/quick", "active": True})
        status = run(only_new, arguments + ["--apply"])
        steps += [
            ("--apply does not change what is proposed on, and names no catalogue for a deletion",
             status == 1 and unread() == ""
             and "groq/vendor/fast" not in Path(config).read_text(encoding="utf-8")
             and "model: groq/vendor/fast" in Path(folder, "to_verify_template.j2").read_text(encoding="utf-8")),
        ]
        Path(config).write_text(SELFTEST_TEMPLATE, encoding="utf-8")
        failing = dict(answers_listing(SELFTEST_TEMPLATE), groq=leaky_401("groq"), mistral=http_error(503),
                       cerebras=urllib.error.URLError("selftest-groq-key-SECRET"),
                       deepseek=b"not json selftest-deepseek-key-SECRET")
        status = run(failing)
        steps.append(("--unreadable names each catalogue not read with the class of its failure, and no key",
                      status == 2 and unread() == "cerebras network\ngroq 4xx\nmistral 5xx\ndeepseek answer\n"))
        Path(config).write_text("model_list: [\n", encoding="utf-8")
        status = run(failing)
        steps.append(("--unreadable writes no file when the model list itself cannot be read",
                      status == 2 and unread() is None))
        Path(config).write_text(SELFTEST_TEMPLATE, encoding="utf-8")
        status = run(answers_listing(SELFTEST_TEMPLATE))
        data = json.loads(Path(folder, "proposals.json").read_text(encoding="utf-8"))
        steps += [
            ("a run with nothing to propose takes back the files of the last one",
             status == 0 and files() == ["proposals.json"]
             and data["ready"]["items"] == [] and data["to_verify"]["items"] == [] and unread() == ""),
            ("--proposals without --online is refused", run({}, ["--config", config, "--proposals", folder]) == 2),
            ("--unreadable without --online is refused",
             run({}, ["--config", config, "--unreadable", unread_file]) == 2),
        ]
    for purpose, passed in steps:
        if passed:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s)" % purpose)
    return failures


# A provider's block left with comments only, after the deletion of its last entry, stands between the last entry of
# the block above and the next token: the entry above must still end where its own body does.
COMMENT_ONLY_BLOCK = ("{% if has.Gemini %}\n  # A provider whose only entry was deleted.\n"
                      "  # Not routed to: nothing of it is left.\n\n{% endif %}\n")


def run_comment_only_block_cases():
    """A block of a provider holding comments only does not make the entry above it reach through it: the
    last entry of the block before goes without taking that block's "endif", and nothing else changes."""
    failures = 0
    anchor = "{% endif %}\n  - model_name: local\n"
    text = SELFTEST_JINJA_TEMPLATE.replace(anchor, "{% endif %}\n" + COMMENT_ONLY_BLOCK + "  - model_name: local\n", 1)
    entry = ('  - model_name: free-one\n    litellm_params:\n      model: openrouter/vendor/one:free\n'
             '      api_key: "os.environ/OPENROUTER_API_KEY_SELFTEST"\n\n')
    for purpose, wanted in (("the last entry of a block, before a block of comments only, goes alone",
                             [("openrouter", "vendor/one:free", "retired")]),):
        new_text, outcomes = apply_removals(text, wanted)
        applied = [o["status"] for o in outcomes]
        expected = (text.replace(entry, "", 1).replace("'fast' if has.Groq else 'free-one' if has.OpenRouter else",
                                                       "'fast' if has.Groq else", 1)
                    .replace("{% if has.OpenRouter %}\n        - free-one\n{% endif %}\n",
                             "{% if has.OpenRouter %}\n{% endif %}\n", 1))
        why = None
        if applied != ["applied"]:
            why = "the outcome is %r: %r" % (applied, [o["reason"] for o in outcomes])
        elif new_text != expected:
            why = "the result is not the expected text:\n%s" % "\n".join(difflib.unified_diff(
                expected.splitlines(), new_text.splitlines(), "expected", "got", lineterm="", n=1))
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))
    return failures


def run_blank_line_cases():
    """The offline run refuses a run of two or more blank lines, and only that: a literal template
    with one blank between its blocks passes, the same with a doubled one, a tripled one or blanks
    holding spaces is refused with the line it starts at."""
    failures = 0
    base = SELFTEST_TEMPLATE
    cut = base.index("\n\n") + 1
    for purpose, text, expected in (
            ("one blank line between two blocks is let through", base, []),
            ("two blank lines are refused, at the first of them", base[:cut] + "\n" + base[cut:],
             [base[:cut].count("\n") + 1]),
            ("three blank lines are one run", base[:cut] + "\n\n" + base[cut:],
             [base[:cut].count("\n") + 1]),
            ("blank lines holding spaces count", base[:cut] + "  \n" + base[cut:],
             [base[:cut].count("\n") + 1])):
        found = drift.repeated_blank_lines(text)
        if found != expected:
            failures += 1
            print("selftest: FAILED (%s) -- got %r, expected %r" % (purpose, found, expected))
    with tempfile.TemporaryDirectory() as directory:
        config = os.path.join(directory, "config.yaml.j2")
        for purpose, text, status in (("clean", base, 0), ("doubled", base[:cut] + "\n" + base[cut:], 1)):
            Path(config).write_text(text, encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                got = main(["--config", config])
            if got != status:
                failures += 1
                print("selftest: FAILED (the offline run on a %s template) -- exit %r:\n%s" % (purpose, got, out.getvalue()))
            if status == 1 and "blank lines" not in out.getvalue():
                failures += 1
                print("selftest: FAILED (the offline run on a doubled template) -- it does not name the blank lines:\n%s" % out.getvalue())
    if not failures:
        print("selftest: ok -- blank line cases")
    return failures


def run_command_line_cases():
    """The command line, end to end on a file in a temporary directory: it is written in place,
    writes the three texts, takes back the ones a run that deletes nothing would leave stale."""
    failures = 0
    answers = selftest_answers()
    answers["groq"] = GROQ_WITHOUT_FAST

    def run(arguments, directory, environment=SELFTEST_KEYS):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                status = main(arguments, opener=canned_opener(answers, []),
                              environment=environment)
            except SystemExit as error:
                status = error.code
        return status, out.getvalue()

    with tempfile.TemporaryDirectory() as directory:
        config = os.path.join(directory, "config.yaml.j2")
        paths = {name: os.path.join(directory, name)
                 for name in ("summary", "pr", "commit", "coverage", "undeleted")}
        arguments = ["--online", "--config", config, "--summary", paths["summary"]]

        def read(name):
            return Path(paths[name]).read_text(encoding="utf-8") if os.path.exists(
                paths[name]) else None

        Path(config).write_bytes(SELFTEST_TEMPLATE.replace("\n", "\r\n").encode("utf-8"))
        status, _ = run(arguments + ["--coverage", paths["coverage"],
                                     "--undeleted", paths["undeleted"]], directory)
        steps = [
            ("without --apply, the file is not touched",
             status == 1 and Path(config).read_bytes().decode("utf-8")
             == SELFTEST_TEMPLATE.replace("\n", "\r\n") and read("pr") is None),
            ("every provider read, the coverage is complete", read("coverage") == "complete\n"),
            ("without --apply, the one retired model is counted as not deleted",
             read("undeleted") == "1\n"),
        ]
        run(arguments + ["--coverage", paths["coverage"]], directory,
            dict(SELFTEST_KEYS, MODEL_DRIFT_GROQ_API_KEY=""))
        steps.append(("a provider with no key makes it partial, whatever the status",
                      read("coverage") == "partial\n"))
        os.unlink(paths["coverage"])
        status, out = run(arguments + ["--apply", "--pr-body", paths["pr"],
                                       "--commit-message", paths["commit"],
                                       "--undeleted", paths["undeleted"]], directory)
        rewritten = Path(config).read_bytes().decode("utf-8")
        steps += [
            ("with --apply, a model that was deleted is no longer counted",
             read("undeleted") == "0\n"),
            ("with --apply, the file is rewritten in place, and its line endings are kept",
             status == 1 and "groq/vendor/fast" not in rewritten and "\r\n" in rewritten
             and "\n" not in rewritten.replace("\r\n", "")),
            ("with --apply, the summary, the pull request and the commit are written",
             all(read(name) for name in ("summary", "pr", "commit"))
             and "DELETED from the file" in out
             and "1 deletion(s) made, 0 left to a person" in out),
        ]
        status, out = run(arguments + ["--apply", "--pr-body", paths["pr"],
                                       "--commit-message", paths["commit"]], directory)
        steps += [
            ("a second run deletes nothing, finds no drift, and takes back the stale texts",
             status == 0 and Path(config).read_bytes().decode("utf-8") == rewritten
             and read("pr") is None and read("commit") is None
             and "Aucune dérive." in (read("summary") or "")),
        ]
        Path(paths["undeleted"]).write_text("0\n", encoding="utf-8")
        Path(config).write_text("model_list: [unclosed\n", encoding="utf-8")
        status, _ = run(arguments + ["--undeleted", paths["undeleted"]], directory)
        steps.append(("a file that cannot be read gets no count, and a stale one is taken back",
                      status == 2 and read("undeleted") is None))
        Path(config).write_bytes(rewritten.encode("utf-8"))
        for flags, purpose in ((["--apply", "--config", config],
                                "--apply without --online is refused"),
                               (["--undeleted", paths["undeleted"], "--config", config],
                                "--undeleted without --online is refused"),
                               (["--coverage", paths["coverage"], "--config", config],
                                "--coverage without --online is refused"),
                               (["--online", "--config", config, "--pr-body", paths["pr"]],
                                "--pr-body without --apply is refused")):
            status, _ = run(flags, directory)
            steps.append((purpose, status == 2))
    for purpose, passed in steps:
        if passed:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s)" % purpose)
    return failures


# ------------------------------------------------------------------------------------------------
# The figures of the catalogue: what a run writes into "docs/catalog_scores.json"

SCORES_RANKING = {"status": "read", "models": [
    {"name": "Flash (High)", "slug": "flash-high", "intelligence": 50.123, "first_answer": 12.3456},
    {"name": "Flash (Low)", "slug": "flash-low", "intelligence": 30.0, "first_answer": 4.0},
    {"name": "Large", "slug": "large", "intelligence": 20.0, "first_answer": None}]}
SCORES_EPOCH = {"status": "read", "date": "2026-11-24", "skipped": {}, "eci": {"Flash X": 150.456},
                "files": {"deepswe_external": {"scores": {"f": 0.5, "g": 0.4, "h": 0.3}, "rows": 3, "bad": 0},
                          "ale_bench_external": {"scores": {"f": 0.9, "a": 0.1, "b": 0.2, "c": 0.3}, "rows": 4,
                                                 "bad": 0}}}
SCORES_CONTRACTS = {"models": {
    "flash": {"slug": "flash-high", "level": "high", "eci": "Flash X",
              "epoch": {"deepswe_external": ["f"], "ale_bench_external": ["f"]}},
    "large": {"slug": "large", "level": "unknown"},
    "free-one": {"slug": "flash-high", "level": "unknown", "eci": "Flash X", "epoch": {"deepswe_external": ["f"]}},
    "gone": {"slug": "flash-high", "level": "high"}}}
SCORES_FOUND = {"artificial_analysis_read": "2026-11-24", "epoch_read": "2026-11-24", "lmarena_read": None, "artificial_analysis_speech_read": None, "entries": {
    "flash": {"aa_index": 50.12, "aa_first_answer_seconds": 12.35, "epoch_eci": 150.46, "epoch_code_position": 29.17},
    "free-one": {"epoch_eci": 150.46}, "large": {"aa_index": 20.0}}}
SCORES_BEFORE = {"artificial_analysis_read": "2026-11-17", "epoch_read": "2026-11-17", "lmarena_read": None, "artificial_analysis_speech_read": None, "entries": {
    "flash": {"aa_index": 10.0, "epoch_eci": 100.0}, "gone": {"aa_index": 9.0}, "fast": {"aa_index": 8.0},
    "large": {"aa_index": 999999.0}}}


def run_relink_cases():
    """The leaderboard of LMArena and the speech endpoints of Artificial Analysis as the run reads them, the match of a name to an entry
    at its level, the calibration of a rating on the index, and the daily relinking that writes the certain links into the contracts."""
    failures = 0

    def judged(purpose, why=None):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def row(name, rating, organization="Acme"):
        return {"row_idx": 0, "row": {"model_name": name, "organization": organization, "rating": rating, "vote_count": 10}}

    page = {"rows": [row("Gemini 3.7 Flash (High)", 1450.5), row("gpt-oss-20b", 1287.57), row("Qwen3-VL (thinking)", 1300.0),
                     {"row": {"model_name": "No rating"}}, {"row": {"rating": 1.0}}, "junk", row("Bad", float("nan"))],
            "num_rows_total": 3}
    models, total = read_arena_rows(page)
    judged("a page of the leaderboard gives the models that have a name and a rating, and its total",
           None if total == 3 and [model["name"] for model in models] == ["Gemini 3.7 Flash (High)", "gpt-oss-20b", "Qwen3-VL (thinking)"]
           else "%r %r" % (total, models))
    judged("a level in a display name is the level, any other parenthesis is part of the name",
           None if [(model["base"], model["level"]) for model in models] == [("Gemini 3.7 Flash", "high"), ("gpt-oss-20b", None),
                                                                              ("Qwen3-VL (thinking)", None)]
           else "%r" % [(model["base"], model["level"]) for model in models])
    refused = []
    for shape in ({}, {"rows": "x", "num_rows_total": 1}, {"rows": [], "num_rows_total": True}, {"rows": [], "num_rows_total": -1}, []):
        try:
            read_arena_rows(shape)
        except FetchError:
            continue
        refused.append(shape)
    judged("a page of another shape is refused", None if not refused else "%r" % refused)

    calls = []

    def serving(total_rows, fail_at=None, body=None):
        def opener(url, headers, *limit):
            calls.append((url, headers))
            query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            offset = int(query["offset"][0])
            if fail_at is not None and offset >= fail_at:
                raise urllib.error.HTTPError(url, 500, "no", None, io.BytesIO(b""))
            if body is not None:
                return body
            count = max(0, min(100, total_rows - offset))
            return json.dumps({"rows": [row("Model %d" % (offset + number), 1000 + number) for number in range(count)],
                               "num_rows_total": total_rows}).encode()
        return opener

    state = read_arena(serving(250), "2026-12-02")
    query = urllib.parse.parse_qs(urllib.parse.urlparse(calls[0][0]).query)
    judged("the leaderboard is read a hundred rows at a time until its total, with no key, for the category overall",
           None if state["status"] == "read" and len(state["models"]) == 250 and len(state["image_models"]) == 250 and len(state["image_edit_models"]) == 250 and len(calls) == 9
           and query["where"] == ["\"category\"='overall'"] and query["config"] == ["text"] and query["split"] == ["latest"]
           and query["dataset"] == [LMARENA_DATASET] and all("x-api-key" not in headers for _, headers in calls)
           else "%r %d %r" % (state["status"], len(calls), query))
    for purpose, opener in (("a server that fails half way", serving(250, fail_at=100)), ("an answer that is no JSON", serving(1, body=b"<html>")),
                            ("a leaderboard with no usable row", serving(0)),
                            ("a leaderboard that never ends", serving(10 ** 7))):
        state = read_arena(opener, "2026-12-02")
        judged("%s is an error that keeps nothing it read" % purpose,
               None if state["status"] == "error" and state["models"] == [] and "Traceback" not in state.get("error", "") else "%r" % state)
    judged("a leaderboard that crashes the reader is an error of its kind and nothing more",
           None if read_arena(lambda *_: (_ for _ in ()).throw(RuntimeError("SECRET")), "2026-12-02") == {
               "status": "error", "date": "2026-12-02", "models": [], "image_models": [], "image_edit_models": [], "error": "failed: RuntimeError"} else "it leaked or crashed")

    arena = {"status": "read", "date": "2026-12-02", "models": read_arena_rows({"rows": [
        row("Alpha 2", 1400), row("Alpha 2 (High)", 1450), row("Alpha 2 (Low)", 1380), row("Beta Mini", 1200), row("Beta", 1250),
        row("Gamma 3 Flash Lite Preview", 1100), row("Delta Model", 1333), row("Delta Model (thinking)", 1500)], "num_rows_total": 8})[0]}
    models = arena["models"]
    certain = lambda identifier, level: (match_arena(identifier, level, models)["certain"] or {}).get("name")
    judged("a name that spells like the id is the match, at the level of the entry, and a name with no level is the default level",
           None if certain("vendor/alpha-2", None) == "Alpha 2" and certain("alpha-2", "high") == "Alpha 2 (High)"
           and certain("alpha-2:free", "low") == "Alpha 2 (Low)" else "%r" % [certain("vendor/alpha-2", None), certain("alpha-2", "high")])
    judged("a name at another level, or a name with no level for an entry that sets one, is never certain",
           None if certain("alpha-2", "medium") is None and match_arena("alpha-2", "medium", models)["doubtful"]
           and [model["name"] for model in match_arena("alpha-2", "medium", models)["doubtful"]] == ["Alpha 2"] else "%r" % match_arena("alpha-2", "medium", models))
    judged("a name that only starts like the id, or is started by it, is doubtful, and so is an id too short to say anything",
           None if certain("gamma-3-flash-lite", None) is None and [model["name"] for model in match_arena(
               "gamma-3-flash-lite", None, models)["doubtful"]] == ["Gamma 3 Flash Lite Preview"]
           and match_arena("ab", None, models) == {"certain": None, "doubtful": []} else "%r" % match_arena("gamma-3-flash-lite", None, models))
    judged("a model that has a variant named by a parenthesis that is no level is doubtful, the variant and the plain one both offered",
           None if certain("delta-model", None) is None and sorted(model["name"] for model in match_arena("delta-model", None, models)["doubtful"])
           == ["Delta Model", "Delta Model (thinking)"] else "%r" % match_arena("delta-model", None, models))
    judged("a name two models spell alike is no answer", None if match_arena("beta", None, models + [dict(models[4], rating=1)])["certain"] is None
           else "taken")
    judged("the rating of a display name is the one model's, level included, and no model's when two spell alike",
           None if arena_rating(arena, "Alpha 2 (High)") == 1450 and arena_rating(arena, "alpha 2 high") == 1450
           and arena_rating(arena, "Nowhere") is None and arena_rating({"status": "error"}, "Alpha 2") is None
           and arena_rating({"status": "read", "models": models + [dict(models[0])]}, "Alpha 2") is None else "wrong rating")

    pairs = [(1000 + 10 * number, 5 + 4 * number) for number in range(8)] + [(1030, 3)]
    points = monotone_points(pairs)
    judged("the calibration of a rating on the index never goes down as the rating goes up, and needs enough models that have both",
           None if points and all(low[0] < high[0] and low[1] <= high[1] for low, high in zip(points, points[1:]))
           and monotone_points(pairs[:ARENA_MIN_PAIRS - 1]) is None and monotone_points([(1, 1)] * 10) is None else "%r" % points)
    estimated, line = arena_estimates({"a": {"aa_index": 10.0, "lmarena_rating": 1010.0}, "b": {"aa_index": 30.0, "lmarena_rating": 1050.0},
                                       "c": {"aa_index": 20.0, "lmarena_rating": 1030.0}, "d": {"aa_index": 40.0, "lmarena_rating": 1070.0},
                                       "e": {"aa_index": 50.0, "lmarena_rating": 1090.0}, "f": {"aa_index": 60.0, "lmarena_rating": 1110.0},
                                       "g": {"lmarena_rating": 1040.0}, "h": {"aa_index": 5.0}, "i": {"aa_index": 5.0, "lmarena_rating": 900.0}},
                                      ["g", "h", "i", "missing"])
    judged("a rating is turned into an estimated index only for an entry that has no index of its own, on the line of the entries that have both",
           None if line is not None and set(estimated) == {"g"} and 20 < estimated["g"] < 30 else "%r %r" % (estimated, line))

    template, _ = read_template("""model_list:
  - model_name: alpha
    litellm_params: {model: gemini/gpt-oss-20b, api_key: k}
  - model_name: beta
    litellm_params: {model: gemini/alpha-2, api_key: k, reasoning_effort: high}
  - model_name: gamma
    litellm_params: {model: gemini/gamma-3-flash-lite, api_key: k}
  - model_name: delta
    litellm_params: {model: gemini/delta-model, api_key: k}
  - model_name: kept
    litellm_params: {model: gemini/alpha-2, api_key: k}
  - model_name: whisper
    litellm_params: {model: groq/whisper-large-v3, api_key: k}
  - model_name: voice
    litellm_params: {model: groq/some-voice, api_key: k}
router_settings:
  fallbacks:
    - Auto-Pro:
        - alpha
        - beta
        - gamma
        - delta
        - kept
        - hidden
    - Auto-STT:
        - whisper
    - Auto-TTS:
        - voice
""")
    contracts = {"models": {"alpha": {"no_record": "Artificial Analysis lists no gpt-oss-20b on 2026-11-21", "tools": {"support": "yes", "source": "x"}},
                            "delta": {"no_record": "A router that picks a model per request: no record describes it",
                                      "tools": {"support": "yes", "source": "x"}},
                            "kept": {"slug": "kept", "level": "high", "lmarena": "Alpha 2 (High)", "level_source": "x",
                                     "tools": {"support": "yes", "source": "x"}}}}
    speech = {"status": "read", "stt": [{"slug": "whisper-large-v3", "name": "Whisper Large v3", "value": 4.5}],
              "tts": [{"slug": "", "name": "A", "value": 1.0}, {"slug": "", "name": "a", "value": 2.0}]}
    plan = relink_plan(template, contracts, {"entries": {}}, None, arena, speech)
    found = {(link["entry"], link["key"]): link for link in plan["certain"]}
    judged("the relinking links an entry with no link to the one model that spells like it, at its level, and a speech entry to its model",
           None if found.get(("alpha", "lmarena"), {}).get("value") is None and found.get(("beta", "lmarena"), {}).get("value") == "Alpha 2 (High)"
           and found.get(("whisper", "speech"), {}).get("value") == "whisper-large-v3" and found[("whisper", "speech")]["kind"] == "stt"
           else "%r" % sorted(found))
    judged("it leaves alone an entry that has a link, one whose no_record says why no record describes it, and a speech model two spell alike",
           None if not any(link["entry"] in ("kept", "delta", "voice") for link in plan["certain"] + plan["doubtful"]) else "%r" % plan)
    judged("a name that is not certain is reported, never written",
           None if [item["entry"] for item in plan["doubtful"]] == ["gamma"] and plan["doubtful"][0]["name"] == "Gamma 3 Flash Lite Preview"
           else "%r" % plan["doubtful"])
    judged("an entry the index or the capabilities index already places is not asked for another capabilities link",
           None if not any(link["key"] == "eci" for link in relink_plan(template, contracts, {"entries": {"beta": {"aa_index": 5.0}}},
                                                                       {"status": "read", "eci": {"alpha-2": 150.0}}, None, None)["certain"]
                           if link["entry"] == "beta") else "it was linked")

    text = "# top\nspeech:\n  # none yet\n\nplacements:\n  pro: []\nmodels:\n  beta:\n    slug: beta\n    level: high\n  alpha:\n    no_record: " \
           '"Artificial Analysis lists no gpt-oss-20b on 2026-11-21"\n\n'
    links = [{"entry": "beta", "key": "lmarena", "value": "Alpha 2 (High)"}, {"entry": "beta", "key": "eci", "value": "Alpha 2"},
             {"entry": "gamma", "key": "lmarena", "value": "Gamma 3"}, {"entry": "whisper", "key": "speech", "kind": "stt", "value": "whisper-large-v3"}]
    written_text, written = apply_links(text, links, "2026-12-02")
    judged("the links are written under the header of their row, a new row at the end of the models, a speech link at the end of its section, "
           "and nothing else of the file changes",
           None if len(written) == 4 and written_text.split("\n")[:2] == ["# top", "speech:"]
           and "  beta:\n    eci: \"Alpha 2\"\n    lmarena: \"Alpha 2 (High)\"\n    slug: beta" in written_text
           and '  whisper: {id: "whisper-large-v3", kind: stt}\n\nplacements:' in written_text
           and written_text.rstrip("\n").split("\n")[-4:-2] == ["  gamma:", '    no_record: "Linked by the daily relinking on 2026-12-02: no Artificial Analysis record is matched yet"']
           and [line for line in written_text.split("\n") if line not in text.split("\n")] == [
               '  whisper: {id: "whisper-large-v3", kind: stt}', '    eci: "Alpha 2"', '    lmarena: "Alpha 2 (High)"', "  gamma:",
               '    no_record: "Linked by the daily relinking on 2026-12-02: no Artificial Analysis record is matched yet"',
               '    lmarena: "Gamma 3"', '    tools: ' + RELINK_TOOLS]
           else "%s" % written_text)
    again, second = apply_links(written_text, links, "2026-12-03")
    judged("writing the same links again writes nothing", None if again == written_text and not second else "%r" % second)
    reloaded = yaml.load(written_text, Loader=UniqueKeyLoader)
    judged("what is written is a document the contracts' own shape reads",
           None if reloaded["models"]["gamma"]["lmarena"] == "Gamma 3" and reloaded["speech"]["whisper"] == {"id": "whisper-large-v3", "kind": "stt"}
           else "%r" % reloaded)

    # The record of Artificial Analysis for an entry the contracts say no record describes, and the decision a person takes on a doubtful match.
    def record(name, slug, index, **extra):
        return dict({"name": name, "slug": slug, "evaluations": {"artificial_analysis_intelligence_index": index}}, **extra)

    ranking = {"status": "read", "models": read_ranking_models({"data": [
        record("GPT OSS Twenty (medium)", "gpt-oss-twenty-medium", 24.0), record("GPT OSS Twenty (low)", "gpt-oss-twenty-low", 20.0),
        record("Solo Model", "solo-model", 12.0), record("Multi Model (high)", "multi-model-high", 30.0), record("Multi Model (low)", "multi-model-low", 25.0),
        record("Nearmodel", "nearmodel", 11.0), record("Twin Model", "twin-model-a", 10.0), record("Twin-Model", "twin-model-b", 10.0),
        record("Blank Model", "blank-model", None)]})}
    aa_template, _ = read_template("""model_list:
  - model_name: aa-one
    litellm_params: {model: gemini/gpt-oss-twenty, api_key: k, reasoning_effort: medium}
  - model_name: aa-single
    litellm_params: {model: gemini/solo-model, api_key: k}
  - model_name: aa-multi
    litellm_params: {model: gemini/multi-model, api_key: k}
  - model_name: aa-multi-high
    litellm_params: {model: gemini/multi-model, api_key: k, reasoning_effort: high}
  - model_name: aa-near
    litellm_params: {model: gemini/nearmodelplus, api_key: k}
  - model_name: aa-twin
    litellm_params: {model: gemini/twin-model, api_key: k}
  - model_name: aa-blank
    litellm_params: {model: gemini/blank-model, api_key: k}
  - model_name: aa-slugged
    litellm_params: {model: gemini/solo-model, api_key: k}
  - model_name: aa-fixed
    litellm_params: {model: gemini/solo-model, api_key: k}
router_settings:
  fallbacks:
    - Auto-Pro:
        - aa-one
        - aa-single
        - aa-multi
        - aa-multi-high
        - aa-near
        - aa-twin
        - aa-blank
        - aa-slugged
        - aa-fixed
""")
    dated = "Artificial Analysis lists no X on 2026-11-21"
    row = lambda text: {"no_record": text, "tools": {"support": "yes", "source": "x"}}
    aa_contracts = {"models": {"aa-one": row(dated), "aa-single": row(dated), "aa-multi": row(dated), "aa-multi-high": row(dated), "aa-near": row(dated),
                               "aa-twin": row(dated), "aa-blank": row(dated),
                               "aa-slugged": {"slug": "solo-model", "level": "n/a", "level_source": "x", "tools": {"support": "yes", "source": "x"}},
                               "aa-fixed": row("A router that picks a model per request: no record describes it")}}
    aa_plan = relink_plan(aa_template, aa_contracts, {"entries": {}}, None, None, None, ranking)
    aa_found = {link["entry"]: link for link in aa_plan["certain"] if link["key"] == "slug"}
    judged("the record of the family that spells like the id is linked at the level the entry sets, or as the only record of a family with no level",
           None if aa_found["aa-one"]["value"] == "gpt-oss-twenty-medium" and aa_found["aa-one"]["level"] == "medium"
           and aa_found["aa-one"]["level_source"] == slug_level_source("medium") and aa_found["aa-single"]["value"] == "solo-model"
           and aa_found["aa-single"]["level"] == "n/a" and aa_found["aa-single"]["level_source"] == SLUG_SINGLE_SOURCE
           and aa_found["aa-multi-high"]["value"] == "multi-model-high" else "%r" % aa_found)
    judged("no record is linked for a family of several levels when the entry sets none, for a record with no index, for two families that spell "
           "alike, for an entry that has a record already, or for one whose no_record says why none describes it",
           None if not any(entry in aa_found for entry in ("aa-multi", "aa-blank", "aa-twin", "aa-slugged", "aa-fixed")) else "%r" % sorted(aa_found))
    judged("a family that only starts like the id is put up for a decision, with an id the comment's marker carries",
           None if [(item["entry"], item["key"], item["value"], item["id"]) for item in aa_plan["doubtful"]] == [
               ("aa-near", "slug", "nearmodel", "aa-near~slug~nearmodel"), ("aa-twin", "slug", "twin-model-a", "aa-twin~slug~twinmodela"),
               ("aa-twin", "slug", "twin-model-b", "aa-twin~slug~twinmodelb")] else "%r" % aa_plan["doubtful"])
    judged("a record of a family that has no index at all, or two families, is no candidate",
           None if match_record("blank-model", None, ranking) == {"certain": None, "doubtful": []}
           and match_record("twin-model", None, ranking)["certain"] is None and match_record("zz", None, ranking) == {"certain": None, "doubtful": []}
           and match_record("solo-model", None, {"status": "error"}) == {"certain": None, "doubtful": []} else "wrong match")
    up = relink_plan(aa_template, aa_contracts, {"entries": {}}, None, None, None, ranking,
                     {"link/aa-near~slug~nearmodel": {"action": "keep", "by": "tigerblue77", "on": "2026-11-30"}})
    down = relink_plan(aa_template, aa_contracts, {"entries": {}}, None, None, None, ranking,
                       {"link/aa-near~slug~nearmodel": {"action": "drop", "by": "tigerblue77", "on": "2026-11-30"}})
    judged("a thumbs up makes the doubtful link a link like a sure one, and says who",
           None if [item["entry"] for item in up["doubtful"]] == ["aa-twin", "aa-twin"] and any(link["entry"] == "aa-near" and link["key"] == "slug" and link["value"] == "nearmodel"
                                                 and "tigerblue77" in link["note"] and link["level"] == "n/a" for link in up["certain"]) else "%r" % up)
    judged("a thumbs down writes that it is not that record, so that it is not put up again",
           None if [item["entry"] for item in down["doubtful"]] == ["aa-twin", "aa-twin"] and {"entry": "aa-near", "key": "not_slug", "match": "nearmodel", "value": "nearmodel",
                                               "note": "👎 de tigerblue77 le 2026-11-30"} in down["certain"] else "%r" % down)
    judged("a candidate a reaction decided keeps the shape of a doubtful one, so that its comment stays until main has the decision",
           None if up["decided"] == down["decided"] == [dict(item, name="nearmodel") for item in aa_plan["doubtful"] if item["entry"] == "aa-near"]
           and aa_plan["decided"] == [] else "%r / %r" % (up["decided"], down["decided"]))
    read_state = {"status": "read"}
    sources = {"epoch": dict(read_state, eci=[{"model": "x"}]), "arena": read_state, "speech": {"status": "no key"}, "rankings": read_state}
    judged("a comment is deleted only on a run that read every source of a match, a missing key being a setting and not a failure",
           None if drift.relink_sources_read(sources)
           and not drift.relink_sources_read(dict(sources, arena={"status": "error"}))
           and not drift.relink_sources_read(dict(sources, epoch=dict(read_state, eci=[])))
           and not drift.relink_sources_read(dict(sources, rankings=None)) else "wrong reading of the sources")
    rejected_contracts = {"models": dict(aa_contracts["models"], **{"aa-near": dict(row(dated), not_slug_nearmodel="nearmodel")})}
    judged("a candidate a person said is not that model is not put up again",
           None if not any(item["entry"] == "aa-near" for item in relink_plan(aa_template, rejected_contracts, {"entries": {}}, None, None, None,
                                                                              ranking)["doubtful"]) else "it was put up again")
    judged("no more than the limit of candidates are put up in a run", None if len(relink_plan(
        aa_template, aa_contracts, {"entries": {}}, None, arena, None, ranking)["doubtful"]) <= RELINK_LIMIT else "too many")
    judged("a decision is read for a link as for a model, and a link id that is spelt oddly is refused",
           None if load_decisions(json.dumps({"decisions": [{"action": "keep", "provider": "link", "id": "aa-near~slug~nearmodel", "by": "tigerblue77",
                                                             "on": "2026-11-30"}], "notes": []}))[0] == {
               "link/aa-near~slug~nearmodel": {"action": "keep", "by": "tigerblue77", "on": "2026-11-30"}}
           and load_decisions(json.dumps({"decisions": [{"action": "keep", "provider": "link", "id": "aa near", "by": "tigerblue77", "on": "2026-11-30"},
                                                        {"action": "keep", "provider": "link", "id": "x~y~z", "by": "mallory", "on": "2026-11-30"}],
                                          "notes": []}))[0] == {} else "wrong decisions")
    base_text = "# top\nspeech:\n  # none\n\nmodels:\n  aa-one:\n    no_record: " + json.dumps(dated) + "\n    tools: {support: \"yes\", source: \"x\"}\n  aa-fixed:\n" \
                '    no_record: "A router that picks a model per request: no record describes it"\n  aa-slugged:\n    slug: "solo-model"\n    level: n/a\n\n'
    record_link = dict(aa_found["aa-one"], entry="aa-one")
    text_two, written_two = apply_links(base_text, [record_link, dict(aa_found["aa-single"], entry="aa-fixed"), dict(aa_found["aa-single"], entry="aa-slugged"),
                                                    dict(aa_found["aa-single"], entry="aa-new"), {"entry": "aa-one", "key": "not_lmarena", "value": "Some Model"},
                                                    {"entry": "aa-newer", "key": "not_slug", "value": "x-y"}], "2026-12-02")
    judged("a record takes the place of the no_record line that said none described the entry, a rejection is a line of its own under the row, a "
           "new row holds the record or the rejection, and a no_record that says why, or a slug that is there, is left alone",
           None if [link["entry"] for link in written_two] == ["aa-one", "aa-new", "aa-one", "aa-newer"]
           and '  aa-one:\n    not_lmarena_somemodel: "Some Model"\n    slug: "gpt-oss-twenty-medium"\n    level: medium\n    level_source: ' in text_two
           and "    no_record: " + json.dumps(dated) not in text_two and "  aa-new:\n    slug: \"solo-model\"\n    level: n/a\n" in text_two
           and "  aa-newer:\n    no_record: \"Linked by the daily relinking on 2026-12-02" in text_two and '    not_slug_xy: "x-y"\n' in text_two
           and text_two.count("A router that picks a model per request") == 1 else "%s" % text_two)
    reloaded = yaml.load(text_two, Loader=UniqueKeyLoader)
    mapped = []
    for each in ("aa-one", "aa-new", "aa-newer"):
        mapping_problems(each, reloaded["models"][each], mapped)
    judged("what is written for a record and for a rejection is a mapping the contracts' own shape reads",
           None if mapped == [] and reloaded["models"]["aa-one"]["slug"] == "gpt-oss-twenty-medium" else "%r" % mapped)
    again, second = apply_links(text_two, [record_link], "2026-12-03")
    judged("a record is written once", None if again == text_two and not second else "%r" % second)
    judged("a candidate that was linked or rejected is no doubt at the next run",
           None if rejected(reloaded["models"]["aa-one"], "lmarena", "Some Model") and not rejected(reloaded["models"]["aa-one"], "lmarena", "Other")
           else "wrong")
    bad_rejection = []
    mapping_problems("x", {"slug": "x", "level": "high", "level_source": "y", "tools": {"support": "yes", "source": "z"}, "not_lmarena_a": ["no"]}, bad_rejection)
    judged("a rejection that is no name is refused by the shape check", None if any("not_lmarena_a" in problem for problem in bad_rejection) else "%r" % bad_rejection)

    stt = [{"name": "Whisper A", "slug": "whisper-a", "value": 4.0}]
    judged("a speech figure is the one model's, found by its slug or its name, and none for a kind that is none, an unread state or two models",
           None if speech_value({"status": "read", "stt": stt}, "stt", "whisper-a") == 4.0 and speech_value({"status": "read", "stt": stt}, "stt", "Whisper A") == 4.0
           and speech_value({"status": "read", "stt": stt}, "other", "whisper-a") is None and speech_value({"status": "no key"}, "stt", "whisper-a") is None
           and speech_value(speech, "tts", "a") is None else "wrong speech figure")
    judged("a page of a speech endpoint gives the models that have the figure of the kind, at the top or among the evaluations, a word error rate as a percentage",
           None if read_speech_models({"data": [{"name": "A", "slug": "a-1", "aa_wer_index": 0.032}, {"name": "B", "slug": "b", "evaluations": {"aa_wer_index": 0.0195}},
                                                {"name": "C"}, {"slug": "d", "aa_wer_index": 1}, "x"]}, "stt")
           == [{"slug": "a-1", "name": "A", "value": 3.2}, {"slug": "b", "name": "B", "value": 1.95}]
           and read_speech_models({"data": [{"name": "T", "slug": "t", "elo": 1100, "ci_95": 9}]}, "tts") == [{"slug": "t", "name": "T", "value": 1100.0}]
           else "wrong page")
    served = []

    def speech_opener(url, headers, *limit):
        served.append((url, headers))
        kind = "stt" if "speech-to-text" in url else "image" if "text-to-image" in url else "image_edit" if "image-editing" in url else "tts"
        return json.dumps({"data": [{"name": kind.upper(), "slug": kind, "aa_wer_index" if kind == "stt" else "elo": 0.03 if kind == "stt" else 3.0}]}).encode()

    state = read_speech(speech_opener, {RANKING_KEY: "k"}, "2026-12-02")
    judged("the speech endpoints are read with the key of the ranking, one request a kind, and none is made without the key",
           None if state["status"] == "read" and len(state["stt"]) == 1 and len(state["tts"]) == 1 and len(state["image"]) == 1 and len(state["image_edit"]) == 1 and len(served) == 4
           and all(headers.get("x-api-key") == "k" for _, headers in served) and read_speech(speech_opener, {}, "2026-12-02")["status"] == "no key"
           and len(served) == 4 else "%r" % state)
    judged("an endpoint that fails is an error that names no more than its kind and keeps nothing",
           None if read_speech(lambda *args: (_ for _ in ()).throw(urllib.error.HTTPError("u", 403, "no", None, io.BytesIO(b""))), {RANKING_KEY: "SECRETKEY"},
                               "2026-12-02") == {"status": "error", "date": "2026-12-02", "stt": [], "tts": [], "image": [], "image_edit": [], "error": "HTTP 403"} else "wrong error")

    both = {"status": "read", "image_models": [{"name": "Same", "rating": 1000.0}], "image_edit_models": [{"name": "Same", "rating": 1200.0}]}
    judged("a name is rated by the leaderboard of its kind, text-to-image or image-edit, and none by a leaderboard not read",
           None if drift.arena_image_rating(both, "Same") == 1000.0 and drift.arena_image_rating(both, "Same", "image_edit") == 1200.0
           and drift.arena_image_rating({"status": "error"}, "Same", "image_edit") is None else "wrong rating")
    contracts_ok = {"models": {"beta": {"slug": "beta", "level": "high", "level_source": "x", "tools": {"support": "yes", "source": "x"},
                                        "lmarena": "Alpha 2 (High)"}},
                    "speech": {"whisper": {"id": "whisper-large-v3", "kind": "stt"}},
                    "ranked_by": {"pro": {"figure": "intelligence", "sources": ["artificial_analysis", "lmarena"], "reason": "x"},
                                  "stt": {"figure": "aa_wer_index", "sources": ["artificial_analysis_speech"], "reason": "x"},
                                  "tts": {"figure": "none", "sources": [], "reason": "x"}}}
    lists = {(CONTRACT_FALLBACKS, "pro"): ["alpha"], (CONTRACT_FALLBACKS, "stt"): ["whisper"], (CONTRACT_FALLBACKS, "tts"): ["voice"]}

    def shape(**changes):
        problems = []
        document = dict(contracts_ok, **changes)
        ranked_by_problems(document["ranked_by"], {}, lists, problems)
        speech_problems(document.get("speech"), document["models"], lists, problems)
        mapping_problems("beta", document["models"]["beta"], problems)
        return problems

    judged("the figure of each router, its sources by priority, the speech links and the link of a mapping are well formed as written",
           None if shape() == [] else "%r" % shape())
    for purpose, changes, needle in (
            ("a router with a cascade and no figure", {"ranked_by": {"pro": contracts_ok["ranked_by"]["pro"]}}, "says nothing of the router"),
            ("a figure that is none of them", {"ranked_by": dict(contracts_ok["ranked_by"], pro={"figure": "vibes", "sources": [], "reason": "x"})},
             'a "figure" that is none of'),
            ("a source of another figure", {"ranked_by": dict(contracts_ok["ranked_by"], pro={"figure": "intelligence", "sources": ["epoch_code"],
                                                                                              "reason": "x"})}, "not, by priority"),
            ("a source twice", {"ranked_by": dict(contracts_ok["ranked_by"], pro={"figure": "intelligence", "sources": ["lmarena", "lmarena"],
                                                                                   "reason": "x"})}, "not, by priority"),
            ("a source for a router no source ranks", {"ranked_by": dict(contracts_ok["ranked_by"], tts={"figure": "none", "sources": ["lmarena"],
                                                                                                       "reason": "x"})}, "not, by priority"),
            ("a figure with no reason", {"ranked_by": dict(contracts_ok["ranked_by"], pro={"figure": "intelligence", "sources": [], "reason": " "})},
             "no \"reason\""),
            ("a speech link of another kind", {"speech": {"whisper": {"id": "x", "kind": "music"}}}, 'an "id" and a "kind"'),
            ("a speech link with an id that is no text", {"speech": {"whisper": {"id": 3, "kind": "stt"}}}, 'an "id" and a "kind"'),
            ("a link of LMArena that is no name", {"models": {"beta": dict(contracts_ok["models"]["beta"], lmarena=["x"])}}, 'an "lmarena"')):
        problems = shape(**changes)
        judged("the shape check refuses %s" % purpose, None if any(needle in problem for problem in problems) else "%r" % problems)

    figures = catalog_scores(SELFTEST_TEMPLATE, {"models": {"flash": {"slug": "flash-high", "level": "high", "lmarena": "Alpha 2 (High)"},
                                                            "fast": {"slug": "fast", "level": "high", "lmarena": "Nowhere"}},
                                                  "speech": {"fast": {"id": "whisper-large-v3", "kind": "stt"}}},
                             None, None, None, "2026-12-02", arena, {"status": "read", "stt": [{"slug": "whisper-large-v3", "name": "W", "value": 4.5}],
                                                                       "tts": []})
    judged("the figures file holds the rating of the model a mapping names, and the speech figure of the model a link names, with their days, and nothing of a name no model has",
           None if figures["lmarena_read"] == "2026-12-02" and figures["artificial_analysis_speech_read"] == "2026-12-02"
           and figures["entries"].get("flash", {}).get("lmarena_rating") == 1450.0 and figures["entries"].get("fast") == {"aa_wer_index": 4.5}
           else "%r" % figures)
    kept = catalog_scores(SELFTEST_TEMPLATE, {"models": {}}, None, None, figures, "2026-12-03", {"status": "error"}, {"status": "no key"})
    judged("a source that was not read keeps what the file held of it, with its day",
           None if kept["lmarena_read"] == "2026-12-02" and kept["entries"] == figures["entries"] else "%r" % kept)
    estimate_rows = router_rows(["a", "b"], {"level_gain": {"min_points_per_second": 0}, "intelligence_floor": {"none": True, "value": None},
                                             "ranking": {"criterion": "intelligence"}, "last_resort": {"members": []}},
                                {}, {}, {}, arena={"a": 22.0})
    judged("a member no source measures is placed on the index its rating gives, flagged estimated, and on none when the rating has no line",
           None if estimate_rows[0]["intelligence"] == 22.0 and estimate_rows[0]["estimated"] and estimate_rows[1]["intelligence"] is None
           else "%r" % estimate_rows)
    return failures


def run_cascade_order_cases():
    """What the drift run owes the order of the cascades: the figure of each floor in the figures file (read from the sources,
    carried from the file when a source was not read, held to its shape), the shape of the placements of the contracts, a stale
    placement said and not refused, and the ordered files written beside each template a run proposes."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    floor = {"intelligence_floor": {"anchor": {"entry": "flash", "level": "high"}, "margin": 0, "reason": "x"}}
    contracts = dict(SCORES_CONTRACTS, routers={"pro": floor, "flash": {"derives_from": "pro"},
                                                "fast": {"intelligence_floor": {"none": True, "reason": "x"}}})
    document = catalog_scores(SELFTEST_TEMPLATE, contracts, SCORES_RANKING, SCORES_EPOCH, None, "2026-11-24")
    judged("the figure of a floor is read from its anchor, to two decimals, for the routers that have one of their own",
           first_wrong((document.get("floors") == {"pro": 50.12}, "%r" % document.get("floors"))))
    judged("a floor no source gives is carried from the file, and none is written where there is none to carry",
           first_wrong((catalog_scores(SELFTEST_TEMPLATE, contracts, None, None, {"floors": {"pro": 33.5}}, "2026-11-24").get(
               "floors") == {"pro": 33.5}, "the floor was lost"),
                       ("floors" not in catalog_scores(SELFTEST_TEMPLATE, contracts, None, None, None, "2026-11-24"),
                        "a floor was invented")))
    judged("a floor out of its bounds that the file held is not carried",
           first_wrong(("floors" not in catalog_scores(SELFTEST_TEMPLATE, contracts, None, None, {"floors": {"pro": 999.0}},
                                                      "2026-11-24"), "a floor out of bounds was carried")))
    names = [entry["name"] for entry in read_template(SELFTEST_TEMPLATE)[0]["active"]]
    with_floors = dict(SCORES_FOUND, floors={"pro": 22.47, "flash": 4.9})
    text = render_scores(with_floors)
    judged("a figures file with floors is canonical, floors by router before the entries, and the shape check accepts it",
           first_wrong((scores_file_problems(text, names) == (with_floors, []), "the check refuses it"),
                       (text.index('"floors"') < text.index('"entries"'), "the floors do not come before the entries")))
    for purpose, floors, needle in (("a floor that is no number", {"pro": "high"}, "is not a number"),
                                    ("a floor out of its bounds", {"pro": 5000}, "is not a number within"),
                                    ("a floor with more than two decimals", {"pro": 1.234}, "two decimals"),
                                    ("a floor of what is no router", {"nowhere": 1.0}, "is no router"),
                                    ("a floor of nothing", {}, "at least one router")):
        problems = scores_problems(dict(SCORES_FOUND, floors=floors), names)
        judged("the shape check refuses %s" % purpose,
               first_wrong((any(needle in problem for problem in problems), "%r" % problems)))
    judged("a file with a key besides floors is still refused",
           first_wrong((scores_problems(dict(SCORES_FOUND, other={}), names) != [], "it was accepted")))
    # The placements of the contracts.
    lists = {(CONTRACT_FALLBACKS, "pro"): ["a", "b"]}

    def placement_flaws(placements, routers=None):
        problems = []
        placement_problems(placements, routers or {}, lists, problems)
        return problems

    ok = {"pro": [{"entry": "a", "rank": 1, "reason": "x", "source": "x"}, {"entry": "b", "after": "a", "reason": "x", "source": "x"}]}
    judged("placements of a router that has a cascade, each with one place, a reason and a source, are no problem",
           first_wrong((placement_flaws(ok) == [], "%r" % placement_flaws(ok)), (placement_flaws(None) == [], "none is none")))
    for purpose, placements, needle in (
            ("placements that are no mapping", [], "is not a mapping"),
            ("placements of no router", {"nowhere": ok["pro"]}, "are those of no router"),
            ("a router with no placement in its list", {"pro": []}, "not a list of placements"),
            ("an item that is no mapping", {"pro": ["a"]}, "is not a mapping"),
            ("an item with no place", {"pro": [{"entry": "a", "reason": "x", "source": "x"}]}, "exactly one of"),
            ("an item with two places", {"pro": [{"entry": "a", "rank": 1, "last": True, "reason": "x", "source": "x"}]}, "exactly one of"),
            ("a rank of zero", {"pro": [{"entry": "a", "rank": 0, "reason": "x", "source": "x"}]}, "whole number from 1"),
            ("a rank that is a boolean", {"pro": [{"entry": "a", "rank": True, "reason": "x", "source": "x"}]}, "whole number from 1"),
            ("an entry placed after itself", {"pro": [{"entry": "a", "after": "a", "reason": "x", "source": "x"}]}, "another entry"),
            ("a last that is not true", {"pro": [{"entry": "a", "last": False, "reason": "x", "source": "x"}]}, "is not true"),
            ("an item with no reason", {"pro": [{"entry": "a", "rank": 1, "source": "x"}]}, '"reason"'),
            ("an item with no source", {"pro": [{"entry": "a", "rank": 1, "reason": "x"}]}, '"source"'),
            ("an item with a key of no kind", {"pro": [{"entry": "a", "rank": 1, "reason": "x", "source": "x", "why": "y"}]},
             "is not a mapping")):
        problems = placement_flaws(placements)
        judged("the contracts refuse %s" % purpose, first_wrong((any(needle in problem for problem in problems), "%r" % problems)))
    problems = placement_flaws({"pro": [{"entry": "a", "rank": 1, "reason": "x", "source": "x"}]}, {"pro": {"derives_from": "x"}})
    judged("the contracts refuse a placement by rank for a router that derives from another",
           first_wrong((any("derives from another" in problem for problem in problems), "%r" % problems)))
    template = read_template(SELFTEST_TEMPLATE)[0]
    stale = absent_names({"models": {}, "routers": {}, "placements": {"flash": [{"entry": "gone", "rank": 1}, {"entry": "flash"}]}},
                         template)
    judged("the placement of an entry the template lost is a stale row, said and never refused",
           first_wrong((stale == [("placements of flash", "gone")], "%r" % stale)))
    # The ordered files beside the template of a proposal.
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        calls = []

        def ordering(template_text, routing_text, scores_text):
            calls.append((template_text, routing_text, scores_text))
            return template_text + "# in order\n", (routing_text or "") + "| in order |\n"

        write_ordered(folder, "ready", ordering, "T\n", "R\n", "{}")
        judged("the template and the routing document of a proposal are written in the rules' order beside it",
               first_wrong(((folder / "ready_template_ordered.j2").read_text(encoding="utf-8") == "T\n# in order\n", "template"),
                           ((folder / "ready_routing_ordered.md").read_text(encoding="utf-8") == "R\n| in order |\n", "routing"),
                           (calls == [("T\n", "R\n", "{}")], "%r" % calls)))
        write_ordered(folder, "ready", lambda *_: None, "T\n", "R\n", "{}")
        judged("an order that cannot be computed leaves none beside the template, and the files of an earlier run go",
               first_wrong((not (folder / "ready_template_ordered.j2").exists(), "a file of an earlier run stayed"),
                           (not (folder / "ready_routing_ordered.md").exists(), "a routing file of an earlier run stayed")))
        write_ordered(folder, "ready", ordering, "T\n", None, "{}")
        judged("with no routing document, only the template is written",
               first_wrong(((folder / "ready_template_ordered.j2").exists(), "no template"),
                           (not (folder / "ready_routing_ordered.md").exists(), "a routing document from nothing")))
        write_ordered(folder, "ready", ordering, None, None, None)
        judged("a kind with nothing to propose has no ordered file",
               first_wrong((not (folder / "ready_template_ordered.j2").exists(), "a file for nothing")))
    arguments = argparse.Namespace(scores=None)
    judged("no order is computed without figures to compute it from, nor without contracts",
           first_wrong((order_writer(arguments, Path("x")) is None, "an order without --scores"),
                       (order_writer(argparse.Namespace(scores="s.json"), None) is None, "an order without contracts"),
                       (order_writer(argparse.Namespace(scores="s.json"), Path("x")) is not None, "no function for a run that has both")))
    return failures


def run_catalog_scores_cases():
    """The figures file of the catalogue: what a run writes of each source and carries of the one it did not read, what
    is left out, what the shape of the file refuses, and the command line that writes it."""
    failures = 0
    names = [entry["name"] for entry in read_template(SELFTEST_TEMPLATE)[0]["active"]]

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    def found(ranking=SCORES_RANKING, epoch=SCORES_EPOCH, previous=None, contracts=SCORES_CONTRACTS, text=SELFTEST_TEMPLATE):
        return catalog_scores(text, contracts, ranking, epoch, previous, "2026-11-24")

    def same(document, wanted):
        return first_wrong((document == wanted, "%r" % document))

    judged("both sources read: the figures of the record and the model each entry is mapped to, rounded to two decimals",
           same(found(), SCORES_FOUND))
    judged("a record whose level is not the one the entry is called at gives no figure of Artificial Analysis, and "
           "an entry the template has not is left out",
           first_wrong(("aa_index" not in found()["entries"]["free-one"], "free-one has an index"),
                       ("gone" not in found()["entries"], "a deleted entry has figures")))
    judged("a source that was not read is carried from the file with its day, the other one is read",
           same(found(ranking=None, previous=SCORES_BEFORE),
                {"artificial_analysis_read": "2026-11-17", "epoch_read": "2026-11-24", "lmarena_read": None, "artificial_analysis_speech_read": None, "entries": {
                    "flash": {"aa_index": 10.0, "epoch_eci": 150.46, "epoch_code_position": 29.17},
                    "free-one": {"epoch_eci": 150.46}, "fast": {"aa_index": 8.0}}}))
    judged("a figure of a source that was read and no longer gives it is dropped, not carried",
           same(found(previous=dict(SCORES_BEFORE, entries={"large": {"aa_index": 5.0}, "free-one": {"aa_index": 6.0}})),
                SCORES_FOUND))
    judged("neither source read: no day and no figure with nothing before, and with a file before it, what it held of the "
           "template's entries only",
           first_wrong((found(ranking=None, epoch=None) == {"artificial_analysis_read": None, "epoch_read": None, "lmarena_read": None, "artificial_analysis_speech_read": None,
                                                          "entries": {}}, "%r" % found(ranking=None, epoch=None)),
                       (found(ranking={"status": "error"}, epoch={"status": "error"}, previous=SCORES_BEFORE)
                        == {"artificial_analysis_read": "2026-11-17", "epoch_read": "2026-11-17", "lmarena_read": None, "artificial_analysis_speech_read": None, "entries": {
                            "flash": {"aa_index": 10.0, "epoch_eci": 100.0}, "fast": {"aa_index": 8.0}}},
                        "%r" % found(ranking={"status": "error"}, epoch={"status": "error"}, previous=SCORES_BEFORE))))
    judged("a figure the file held that is out of its bounds is not carried",
           first_wrong(("large" not in found(ranking=None, previous=SCORES_BEFORE)["entries"],
                        "a figure out of bounds was carried")))
    judged("a source that cannot be turned into figures counts as not read, and what the file held of it stays",
           same(found(contracts={"models": {"flash": {"slug": "flash-high", "level": "high", "eci": ["not", "hashable"]}}},
                      previous=SCORES_BEFORE),
                {"artificial_analysis_read": "2026-11-24", "epoch_read": "2026-11-17", "lmarena_read": None, "artificial_analysis_speech_read": None, "entries": {
                    "flash": {"aa_index": 50.12, "aa_first_answer_seconds": 12.35, "epoch_eci": 100.0}}}))
    text = scores_text(SELFTEST_TEMPLATE, SCORES_CONTRACTS, SCORES_RANKING, SCORES_EPOCH, None, "2026-11-24")
    judged("the text of the file is the canonical one, which the shape check accepts, and a template that cannot be "
           "read gives no text",
           first_wrong((scores_file_problems(text, names) == (json.loads(text), []), "the check refuses it"),
                       (text == render_scores(json.loads(text)) and text.endswith("}\n"), "it is not canonical"),
                       (scores_text("model_list: [\n", SCORES_CONTRACTS, None, None, None, "2026-11-24") is None,
                        "a template that cannot be read gave a text")))

    # The command line: the file is the figures of the run before, rewritten in place when something was deleted,
    # and written beside the template of each pull request of additions.
    answers = proposal_answers()
    answers["groq"]["data"] = [model for model in answers["groq"]["data"] if model["id"] != "vendor/fast"]
    with tempfile.TemporaryDirectory() as directory:
        config = os.path.join(directory, "config.yaml.j2")
        contracts = os.path.join(directory, "contracts.yaml")
        scores = os.path.join(directory, "scores.json")
        folder = os.path.join(directory, "proposals")
        Path(contracts).write_text(yaml.safe_dump(SCORES_CONTRACTS), encoding="utf-8")
        before = render_scores(SCORES_BEFORE | {"entries": {"flash": {"aa_index": 10.0}, "fast": {"aa_index": 8.0}}})

        def run(flags):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try:
                    return main(["--config", config, "--contracts", contracts] + flags,
                                opener=canned_opener(answers, []), environment=SELFTEST_KEYS)
                except SystemExit as error:
                    return error.code

        def reset():
            Path(config).write_text(SELFTEST_TEMPLATE, encoding="utf-8")
            Path(scores).write_text(before, encoding="utf-8")

        reset()
        status = run(["--online", "--scores", scores, "--proposals", folder])
        judged("without --apply nothing is deleted and the file is not touched, but each pull request of additions "
               "gets the figures of the entries of its own template",
               first_wrong((Path(scores).read_text(encoding="utf-8") == before, "the file was rewritten"),
                           (status == 1, "status %r" % status),
                           (json.loads(Path(folder, "to_verify_scores.json").read_text(encoding="utf-8"))["entries"]
                            == {"flash": {"aa_index": 10.0}, "fast": {"aa_index": 8.0}}, "the figures of a proposal")))
        reset()
        run(["--online", "--apply", "--scores", scores, "--proposals", folder])
        after = json.loads(Path(scores).read_text(encoding="utf-8"))
        judged("--apply that deletes an entry rewrites the file without the entry, in place; the proposals still hold "
               "the figures of main, which they are built on",
               first_wrong(("fast" not in after["entries"] and after["entries"].get("flash") == {"aa_index": 10.0},
                            "the entry's figures stayed: %r" % after),
                           ("fast" in json.loads(Path(folder, "to_verify_scores.json").read_text(encoding="utf-8"))["entries"],
                            "a proposal lost the figures of an entry main has")))
        # The deletion rewrites the contracts in place; a proposal, built on main, is ordered with the contracts main holds.
        reset()
        Path(contracts).write_text(yaml.safe_dump(dict(SCORES_CONTRACTS, models=dict(
            SCORES_CONTRACTS["models"], fast={"no_record": "the deleted entry's mapping"}))), encoding="utf-8")
        on_main = Path(contracts).read_text(encoding="utf-8")
        seen = []
        real_writer = drift.order_writer

        def recording_writer(arguments, contracts_file, contracts_text=None):
            def ordering(template_text, routing_text, scores_text):
                seen.append(contracts_text if contracts_text is not None else Path(contracts_file).read_text(encoding="utf-8"))
                return None
            return ordering if arguments.scores and contracts_file is not None else None

        drift.order_writer = recording_writer
        try:
            run(["--online", "--apply", "--scores", scores, "--proposals", folder])
        finally:
            drift.order_writer = real_writer
        judged("--apply that deletes an entry orders each proposal with the contracts main holds, not the ones the "
               "deletion rewrote",
               first_wrong((Path(contracts).read_text(encoding="utf-8") != on_main, "the deletion did not rewrite the contracts"),
                           (seen != [], "no proposal was ordered"),
                           (all(text == on_main for text in seen), "a proposal was ordered with the rewritten contracts")))
        judged("a run with no --scores writes no figures file, whatever is proposed",
               first_wrong((run(["--online", "--proposals", folder]) == 1, "status"),
                           (not os.path.exists(os.path.join(folder, "to_verify_scores.json")), "a proposal has figures")))
        reset()
        Path(scores).write_text("not json", encoding="utf-8")
        run(["--online", "--apply", "--scores", scores])
        judged("a figures file that is no figures file is read as nothing before, and replaced",
               first_wrong((json.loads(Path(scores).read_text(encoding="utf-8"))["entries"] == {}, "it was kept")))
        judged("--scores without --online is refused", first_wrong((run(["--scores", scores]) == 2, "it was accepted")))
    return failures


# ------------------------------------------------------------------------------------------------
# The real model list. The cases above delete from small templates written for them; this one deletes
# from "templates/LiteLLM_config.yaml.j2" itself what a run's retirements could ask for, so that a
# shape of the file the deletion cannot take fails here and not in the drift run, whose pull request
# merges itself. Nothing of the file is copied: what is held to is read off the file and its result.

REAL_PAIR_STEP = 4  # bound: one pair of neighbours in four, since a deletion costs what an entry does
REAL_CRLF_CASES = 2  # bound: the CRLF replay is of the first scenarios only
# A statement of the file that reads one provider's key and no other: the only kind of condition the
# bounded sets of keys below can stand in for the covering sets of.
ONE_KEY_CONDITION = re.compile(r"\{%-?\s*(?:el)?if\s+(?:not\s+)?has\.\w+\s*-?%\}")


# The script's own keyset_documents, kept because bounded_key_sets puts bounded_keyset_documents in its
# place, and a file the bounds do not fit has to reach the plain one rather than itself.
plain_keyset_documents = keyset_documents


def bounded_keyset_documents(text):
    """keyset_documents over each key alone, every key, and every key but one, rather than over the covering sets
    of the drift run: 2n + 1 renderings for n keys, which a deletion from the real model list repeats hundreds of
    times. A condition of the file that reads one key decides the same way whatever the other keys are, and a
    head of the "head" table is the value of the first provider given along its chain, so a cascade left
    empty, a slot or an alias left naming nothing, show with a key alone or a key missing. A file with
    any other condition, two keys read at once say, gets the covering sets, as the drift run always does."""
    import jinja2.meta
    from jinja2.sandbox import SandboxedEnvironment
    tree = SandboxedEnvironment().parse(text)
    read = jinja2.meta.find_undeclared_variables(tree) & set(PROVIDER_KEY_VARIABLES)
    names = [variable for variable in PROVIDER_KEY_VARIABLES if variable in read]
    conditions = re.findall(r"\{%-?\s*(?:el)?if\b.*?%\}", text, re.DOTALL)
    if len(names) < 3 or not all(ONE_KEY_CONDITION.fullmatch(condition) or "has." not in condition
                                 and not any(name in condition for name in names)
                                 for condition in conditions):
        return plain_keyset_documents(text)
    sets = [(name,) for name in names] + [tuple(names)] + [
        tuple(other for other in names if other != name) for name in names]
    return [(given, drift.render_keyset(text, given)) for given in sets]


@contextlib.contextmanager
def bounded_key_sets():
    """keyset_documents bounded as bounded_keyset_documents says, for the script and for this module,
    while the real model list is deleted from: each deletion renders the file for its sets of keys."""
    plain = vars(drift)["keyset_documents"]
    vars(drift)["keyset_documents"] = globals()["keyset_documents"] = bounded_keyset_documents
    try:
        yield
    finally:
        vars(drift)["keyset_documents"] = globals()["keyset_documents"] = plain


@contextlib.contextmanager
def quick_rendering():
    """A deletion renders the file for each of its sets of keys, several times over, and parsing the results is
    most of the time: here a text is compiled and parsed once, by the C loader where there is one. The
    first rendering of a text is the plain one, which the quick one is held to. What every scenario reads,
    cached while the real file is set up, is kept; what one scenario caches is forgotten once it is
    checked, since the next never reads it, and kept it outgrew a runner shared with other jobs. Within a
    scenario, what it caches is bounded to the last few texts: a provider deleted whole tries each of its
    entries alone, each a text of its own that nothing reads again, and kept for the whole scenario they
    made it the largest of the run, several times over once the scenarios run side by side."""
    import jinja2
    from jinja2.sandbox import SandboxedEnvironment
    environment = SandboxedEnvironment(undefined=jinja2.StrictUndefined, trim_blocks=True,
                                       keep_trailing_newline=True)
    plain, loaded = render_with_keys, yaml.safe_load
    rendered, compiled, parsed, compared = {}, {}, {}, set()

    def quick(text, given):
        return compiled[text].render({**{name: "" if given is not None and name not in given
                                         else "placeholder" for name in PROVIDER_KEY_VARIABLES},
                                      **TEMPLATE_SWITCHES})

    def render(text, given):
        key = (text, None if given is None else frozenset(given))
        if key not in rendered:
            if text not in compiled:
                compiled[text] = environment.from_string(text)
            rendered[key] = quick(text, key[1])
            # The first rendering of a text is the plain one, which the quick one is held to.
            if hash(text) not in compared:
                compared.add(hash(text))
                if plain(text, given) != rendered[key]:
                    raise RuntimeError("the quick rendering is not the plain one")
            trim()
        return rendered[key]

    def load(text):
        if text not in parsed:
            parsed[text] = yaml.load(text, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
            trim()
        return parsed[text]

    lasting = set()
    # Texts held at once: far more than a check reads together, far fewer than a provider's entries.
    sets_of_keys = 2 * len(PROVIDER_KEY_VARIABLES) + 1
    limits = ((rendered, 8 * sets_of_keys), (compiled, 8), (parsed, 8 * sets_of_keys))

    def trim():
        for cache, limit in limits:
            kept = [key for key in cache if (id(cache), key) not in lasting]
            for key in kept[:max(0, len(kept) - limit)]:
                del cache[key]

    def keep_what_is_cached():
        lasting.update((id(cache), key) for cache in (rendered, compiled, parsed) for key in cache)

    def forget_the_rest():
        for cache in (rendered, compiled, parsed):
            for key in [key for key in cache if (id(cache), key) not in lasting]:
                del cache[key]

    vars(drift)["render_with_keys"], yaml.safe_load = render, load
    try:
        yield keep_what_is_cached, forget_the_rest
    finally:
        vars(drift)["render_with_keys"], yaml.safe_load = plain, loaded


def real_scenarios(layout):
    """The sets of (provider, id) to delete: each entry alone, active or commented out; each run of
    commented-out entries whole and minus each of its members; each provider whole; the two ends of
    the list together; and the pairs of neighbours, one in REAL_PAIR_STEP."""
    keys = [entry["key"] for entry in sorted(layout["entries"], key=lambda entry: entry["start"])
            if entry["key"]]
    # A commented-out entry of no catalogue here (a keyless provider's) has no key and nothing to delete.
    runs = [[key for key in (layout["commented"][index]["key"] for index in run) if key]
            for run in layout["runs"]]
    found = [{key} for key in keys] + [set(run) for run in runs]
    found += [set(run) - {key} for run in runs for key in run]
    found += [{key for key in keys if key[0] == provider} for provider in sorted({k[0] for k in keys})]
    found += [{keys[0], keys[-1]}] + [set(keys[n:n + 2]) for n in range(0, len(keys) - 1, REAL_PAIR_STEP)]
    return [chosen for number, chosen in enumerate(found) if chosen and chosen not in found[:number]]


def dangling(text):
    """What is wrong with the rendering of "text" for each set of keys: a set that does not render, a
    cascade slot or an alias that names no model."""
    found = set()
    for given, document in keyset_documents(text):
        where = "when only %s given" % given_text(given)
        if not isinstance(document, dict):
            found.add("the file does not render " + where)
            continue
        names = {item.get("model_name") for item in document.get("model_list") or []
                 if isinstance(item, dict)}
        found.update("%s names %s, which is no model, %s" % (place(group), name, where)
                     for group, targets in fallback_lists(document).items() for name in targets
                     if name not in names | {group[1]})
        found.update("the alias %s names %s, which is no model, %s" % (alias, target, where)
                     for section in SETTINGS_SECTIONS
                     for alias, target in ((document.get(section) or {}).get("model_group_alias")
                                           or {}).items() if target not in names)
    return found


def real_failure(text, keys, new_text, outcomes, layout, known):
    """Why the deletion of "keys" from "text" is wrong, or None. The entries asked for and their cascade
    slots go, of the rest only comments and blank lines may, and the comments are the reason of what
    went and the separators it leaves alone."""
    if [(o["provider"], o["id"]) for o in outcomes] != sorted(keys):
        return "the outcomes are not the keys asked for, one each"
    for o in outcomes:
        code = o["reason"] and o["reason"][0]
        if (o["status"] == "applied") != (o["reason"] is None) or (o["status"] == "refused") != bool(
                code in REFUSALS and refusal_text(o)) or (o["reason"] and (
                o["entries"] or o["slots"] or o["prose"] or o["review"])):
            return "the outcome of %s says %r with the reason %r" % (o["id"], o["status"], o["reason"])
        if code in ("verification", "unlocated"):
            return "%s is refused, and no shape of this file should be: %s" % (o["id"], o["reason"][1])
    applied = {(o["provider"], o["id"]) for o in outcomes if o["status"] == "applied"}
    if not applied:
        return None if new_text == text else "every deletion was refused and the file is not as it was"
    old, new = text.splitlines(), new_text.splitlines()
    gone = [entry for entry in layout["entries"] if entry["key"] in applied]
    names = {entry["name"] for entry in gone} - {entry["name"] for entry in layout["entries"]
                                                  if entry["key"] not in applied}
    slots = [ref["line"] for ref in layout["references"]
             if ref["role"] in ("target", "default") and ref["name"] in names]
    taken = {number for entry in gone for number in range(entry["start"], entry["end"])} | set(slots)
    rows = lambda source: {row["line"] for row in (read_head(source) or {}).values()}
    code = lambda lines, skipped: [line for number, line in enumerate(lines) if number not in skipped
                                   and line.strip() and not is_comment(line)]
    if code(old, taken | rows(text)) != code(new, rows(new_text)):
        return "the lines that are not comments are not the file's without the entries asked for"
    before = [line for number, line in enumerate(old) if is_comment(line) and number not in taken]
    after = [line for line in new if is_comment(line)]
    lost = collections.Counter(before) - collections.Counter(after)
    # Between two entries of a run, the bare lines go with a deleted one and stay between two that
    # stay; the rest of the comments that go are the prose the outcomes report.
    separators = 0
    for run in layout["runs"]:
        members = [layout["commented"][index] for index in run]
        away = [member["key"] in applied for member in members]
        for number in range(len(members) - 1):
            if away[number] or (away[number + 1] and all(away[number + 2:])):
                separators += sum(is_bare(line) for line in old[members[number]["end"]:
                                                               members[number + 1]["start"]])
    reported = sum(entry["lines"] for o in outcomes for entry in o["prose"])
    if not is_subsequence(after, before) or sum(lost.values()) != reported + separators:
        return "%d comment lines went, and %d were prose or separators of what was deleted" % (
            sum(lost.values()), reported + separators)
    # An active entry takes the blank line after it unless prose above it stays; no more than one
    # blank line goes for each entry.
    trailing = sum(entry["state"] == "active" and entry["end"] < len(old) and not old[entry["end"]].strip()
                   and not (left_behind(layout, entry)
                            and not goes_with_the_entry(layout, applied, entry, left_behind(layout, entry)))
                   for entry in gone)
    # One blank line goes for each entry, and a second only where the deleted range (its comment, its entry and
    # the blank line after it) lies between a blank line and a blank line of the file: assemble drops the one that
    # would otherwise make a double blank line.
    def doubled(entry):
        block = left_behind(layout, entry)
        taken = not block or goes_with_the_entry(layout, applied, entry, block)
        first = block[0] if block and taken else entry["start"]
        last = entry["end"] + (1 if taken and entry["end"] < len(old) and not old[entry["end"]].strip() else 0)
        return (first > 0 and not old[first - 1].strip() and last < len(old) and not old[last].strip()
                and last > entry["end"])
    actives = [entry for entry in gone if entry["state"] == "active"]
    ceiling = len(gone) + sum(doubled(entry) for entry in actives)
    blanks = sum(not line.strip() for line in old) - sum(not line.strip() for line in new)
    if not trailing <= blanks <= ceiling or (
            "\n\n\n" in new_text.replace("\r", "") and "\n\n\n" not in text.replace("\r", "")):
        return "%d blank lines went, and %d to %d were the deletion's" % (blanks, trailing, ceiling)
    if ("\r\n" in text and new_text.count("\n") != new_text.count("\r\n")) or (
            new_text.endswith("\n") != text.endswith("\n")):
        return "the result does not keep the line endings of the file"
    # A heading stays unless it is itself a reason; the prose directly above a run that goes whole goes.
    rules = [number for number, line in enumerate(old) if BANNER_RULE.match(line)]
    while len(rules) > 1:
        heading = old[rules[0] + 1:rules[1]]
        if all(is_comment(line) for line in heading):
            if not REASON.search(" ".join(map(comment_content, heading))) and any(
                    line in lost for line in heading if not is_bare(line)):
                return "the section heading at line %d went, and it is no reason" % (rules[0] + 2)
            rules.pop(0)
        rules.pop(0)
    for run in layout["runs"]:
        members = [layout["commented"][index] for index in run]
        above = old[members[0]["start"] - 1] if members[0]["start"] else ""
        if (all(member["key"] in applied for member in members) and is_comment(above)
                and not is_bare(above) and not BANNER_RULE.match(above)
                and not DRIFT_IGNORE_START.match(comment_content(above)) and above not in lost):
            return "the reason above the run at line %d stayed: %r" % (members[0]["start"] + 1, above)
    found = sorted((entry["name"], entry["state"], entry["start"] + 1) for entry in gone)
    said = sorted((item["name"], item["state"], item["line"]) for o in outcomes for item in o["entries"])
    if found != said or sum(len(o["slots"]) for o in outcomes) != len(slots):
        return "the entries and slots the outcomes name are not the ones that went"
    return next(iter(sorted(dangling(new_text) - known)), None)


def run_bounded_key_set_cases():
    """bounded_keyset_documents renders 2n + 1 sets for a file whose conditions each read one key, and the
    covering sets for one with a condition that reads two, which hold every case of those two keys."""
    keys = PROVIDER_KEY_VARIABLES[:4]
    head = "{%% set has = {%s} %%}\n" % ", ".join("'%s': %s" % pair for pair in zip("ABCD", keys))
    one = head + "{% if has.A %}a: 1\n{% endif %}{% if not has.B %}b: 1\n{% endif %}" \
                 "{% if has.C %}c: 1\n{% endif %}{% if has.D %}d: 1\n{% endif %}"
    two = head + "{% if has.A and has.B %}a: 1\n{% endif %}{% if has.C %}c: 1\n{% endif %}" \
                 "{% if has.D %}d: 1\n{% endif %}"
    failures = 0
    pair = {tuple(each in given for each in keys[:2]) for given, _ in bounded_keyset_documents(two)}
    for text, wanted, what in ((one, 2 * 4 + 1, "one key per condition"),
                               (two, len(key_set_plan(two).sets), "a condition on two keys")):
        got = len(bounded_keyset_documents(text))
        if got != wanted or (text is two and len(pair) != 4):
            failures += 1
            print("selftest: FAILED (bounded sets of keys, %s) -- %d sets rendered, %d wanted, %d cases of the "
                  "two keys" % (what, got, wanted, len(pair)))
        else:
            print("selftest: ok -- the bounded sets of keys of a file with %s are %d" % (what, wanted))
    # While the sets are bounded, keyset_documents is bounded_keyset_documents, which must still reach
    # the plain function for a file the bounds do not fit, and not itself.
    with bounded_key_sets():
        try:
            got = len(keyset_documents(two))
        except RecursionError:
            got = None
    wanted = len(key_set_plan(two).sets)
    if got != wanted:
        failures += 1
        print("selftest: FAILED (bounded sets of keys, while bounded) -- %r sets rendered, %d wanted" % (got, wanted))
    else:
        print("selftest: ok -- while the sets are bounded, a file they do not fit still gets its covering sets")
    return failures


def covering_failure(sets, keys, columns):
    """What is missing from "sets" (tuples of the names of the keys given) for every case of "columns" (names
    among "keys") to be rendered, or None: each of the 2^len(columns) assignments of them has to be a set's."""
    seen = {tuple(each in given for each in columns) for given in sets}
    if len(seen) != 2 ** len(columns):
        return "%d of the %d cases of %s are rendered" % (len(seen), 2 ** len(columns), ", ".join(columns))
    return None


def key_condition_template(names, conditions):
    """A Jinja file that sets "has" for the keys "names" the way the real one does, and carries "conditions", each
    the text of one condition, as statements around one line of text."""
    head = "{%% set has = {%s} %%}\n" % ", ".join("'%s': %s is string and %s | length > 0" % (name, key, key)
                                               for name, key in names)
    return head + "".join("{%% if %s %%}x: 1\n{%% endif %%}" % condition for condition in conditions)


def run_router_settings_cases():
    """The head table is worked out from the router_settings section of each rendering, parsed on its own: it is the
    section the whole file gives, for every set of keys of the real file and for every shape that could make a
    section cut out of the text read otherwise, where the whole file is parsed instead."""
    failures = 0
    judged = []

    def case(purpose, why):
        judged.append((purpose, why))

    # What a fallback list is read from: the section, and whether there was a mapping to read it in.
    def section(document):
        return (isinstance(document, dict), document.get("router_settings") if isinstance(document, dict) else None)

    def whole(text, given=()):
        try:
            return section(yaml.safe_load(drift.render_with_keys(text, frozenset(given))))
        except (drift.RenderError, yaml.YAMLError):
            return section(None)

    def same(purpose, text, given=()):
        got, wanted = section(drift.render_router_settings(text, given)), whole(text, given)
        case(purpose, None if got == wanted else "%r, where the whole file gives %r" % (got, wanted))

    real = CONFIG.read_text(encoding="utf-8")
    rows = drift.read_head(real)
    probe = drift.head_probe(real, rows) if rows else None
    if probe is None:
        case("the real file has a head table to probe", "read_head finds none")
    else:
        with quick_rendering():
            plan = key_set_plan(probe, with_empty=True)
            different = [given for given in plan.sets
                         if section(drift.render_router_settings(probe, given)) != whole(probe, given)]
        case("the section of the real file is the one the whole file gives, for each of its %d sets of keys"
             % len(plan.sets), None if not different else "%d sets differ, the first giving %s" % (
                 len(different), ", ".join(map(drift.provider_name, different[0])) or "no key"))

    settings = "router_settings:\n  fallbacks:\n  - auto-pro:\n    - a\n    - b\n"
    same("a section between two others", "model_list:\n- model_name: a\n" + settings + "general_settings: {}\n")
    same("a section last in the file", "model_list: []\n" + settings)
    same("a comment at the margin inside the section",
         "router_settings:\n  fallbacks:\n# a note\n  - auto-pro:\n    - a\n" + "litellm_settings: {}\n")
    same("a sequence at the margin that is the section's value",
         "model_list: []\nrouter_settings:\n- a\n- b\ngeneral_settings: {}\n")
    same("an alias to an anchor the section does not hold",
         "model_list: &names\n- a\nrouter_settings:\n  fallbacks:\n  - auto-pro: *names\n")
    same("the section twice, the last one counting",
         settings + "general_settings: {}\n" + settings.replace("- b", "- c"))
    same("a document marker in the stream", "---\nmodel_list: []\n" + settings)
    same("a second document after the section", settings + "---\nother: 1\n")
    same("the section in a second document", "model_list: []\n---\n" + settings)
    same("the section after the end of a document", "model_list: []\n...\n" + settings)
    same("no section at all", "model_list: []\n")
    same("a section that is a mapping in flow style", "router_settings: {fallbacks: [{auto-pro: [a]}]}\n")
    broken = "model_list: [\n" + settings
    case("a file broken outside the section still gives its section, which read_template parses whole",
         None if drift.render_router_settings(broken, ()) == yaml.safe_load(settings)
         and drift.render_keyset(broken, ()) is None else "%r" % (drift.render_router_settings(broken, ()),))
    case("a file that does not render gives nothing",
         None if drift.render_router_settings("{{ nowhere }}", ()) is None else "it gives something")

    for purpose, why in judged:
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))
    return failures


def run_covering_key_set_cases():
    """The sets of keys a file is rendered for hold every case of the keys each of its conditions reads, and of any
    KEY_SET_BASE_STRENGTH keys: a condition past the limit is refused, a file that reads no key is rendered once,
    and the number of sets follows the widest condition, not the number of keys."""
    failures = 0
    judged = []

    def case(purpose, why):
        judged.append((purpose, why))

    real = [("K%d" % number, "Artificial_Intelligence_LiteLLM_%s_API_key" % provider)
            for number, provider in enumerate(("Gemini", "Mistral", "Groq", "OpenRouter", "DeepSeek"))]
    names, variables = zip(*real)
    plan = key_set_plan(key_condition_template(real, ["has.K0 and has.K1", "has.K2", "has.K3 or has.K4"]))
    case("a condition on two keys renders all four of their cases",
         covering_failure(plan.sets, variables, variables[:2]) or (None if plan.strength == 2 else
                                                                 "its strength is %d" % plan.strength))
    plan = key_set_plan(key_condition_template(real, ["has.K0 and (has.K1 or has.K2)", "has.K4"]))
    case("a condition on three keys renders all eight of their cases",
         covering_failure(plan.sets, variables, variables[:3]) or (None if plan.strength == 3 else
                                                                 "its strength is %d" % plan.strength))
    chain = ("{% set head = {'x': 'a' if has.K0 else 'b' if has.K1 else 'c' if has.K2 else false} %}"
             "{% if head['x'] %}x: 1\n{% endif %}")
    plan = key_set_plan(key_condition_template(real, ["has.K4"]) + chain)
    case("a router's head, which reads the keys of its chain and not those of the other heads, renders their cases",
         covering_failure(plan.sets, variables, variables[:3]) or (None if plan.strength == 3 else
                                                                 "its strength is %d" % plan.strength))
    case("the empty set is never one of them", None if all(plan.sets) else "a set gives no key")
    plan = key_set_plan(key_condition_template(real, ["has.K%d" % number for number in range(5)]))
    missing = next((columns for columns in itertools.combinations(variables, KEY_SET_BASE_STRENGTH)
                    if covering_failure(plan.sets, variables, columns)), None)
    case("a file whose conditions each read one key still renders every case of any %d keys" % KEY_SET_BASE_STRENGTH,
         None if missing is None else "%s are not covered" % ", ".join(missing))
    plan = key_set_plan("a: 1\n")
    case("a file that reads no key renders once, for none",
         None if plan.sets == ((),) and plan.strength == 0 else "%r, strength %d" % (plan.sets, plan.strength))
    rendered = keyset_documents("a: 1\n")
    case("and its one rendering is its document",
         None if rendered == [((), {"a": 1})] else "%r" % (rendered,))

    # The limit: a condition at it is covered, one above it is refused, naming its line and its keys.
    wide = [("W%d" % number, "W%d" % number) for number in range(KEY_SET_STRENGTH_LIMIT + 1)]

    def reading(count):
        return key_condition_template(wide, ["has.W0 and " + " and ".join("has.W%d" % number
                                                                         for number in range(1, count))])
    try:
        at_limit = key_set_plan(reading(KEY_SET_STRENGTH_LIMIT), tuple(each[1] for each in wide)).strength
    except KeySetRefusal as refusal:
        at_limit = str(refusal)
    case("a condition on as many keys as the limit allows is covered",
         None if at_limit == KEY_SET_STRENGTH_LIMIT else "got %r" % (at_limit,))
    try:
        key_set_plan(reading(KEY_SET_STRENGTH_LIMIT + 1), tuple(each[1] for each in wide))
        refused = "nothing was refused"
    except KeySetRefusal as refusal:
        text = str(refusal)
        refused = None if all(fragment in text for fragment in (
            "line 2", "W0", "W%d" % KEY_SET_STRENGTH_LIMIT, "has.W0 and",
            "KEY_SET_STRENGTH_LIMIT")) else "the refusal does not name the condition: %s" % text
    case("a condition on more keys than that is refused, with its line and its keys", refused)

    # The number of sets stays small: sixteen keys, one condition on two of them.
    sixteen = [("S%d" % number, "S%d" % number) for number in range(16)]
    plan = key_set_plan(key_condition_template(sixteen, ["has.S0 and has.S1", "has.S7"] + [
        "has.S%d" % number for number in range(2, 16)]), tuple(each[1] for each in sixteen))
    case("sixteen keys with a condition on two of them take %d sets, a few dozen and not 65535" % len(plan.sets),
         covering_failure(plan.sets, plan.keys, plan.keys[:2]) or (None if len(plan.sets) <= 64 else
                                                                 "%d sets" % len(plan.sets)))

    # The sets themselves, for groups the file does not have: every case of each group and of any
    # KEY_SET_BASE_STRENGTH keys, no empty set, and the same sets each time they are worked out. Twenty-two keys and
    # a group of seven, the widest condition of the model list when the covering array of that strength took minutes,
    # take the cases of the seven and the few dozen sets every file gets.
    for count, groups in ((5, [(0, 1)]), (6, [(0, 1, 2), (3, 4)]), (8, [(0, 2, 4, 6), (1, 3), (2, 4)]),
                          (9, [(0, 1, 2, 3, 4), (4, 5, 6, 7, 8)]), (22, [tuple(range(7)), tuple(range(3, 8)), (20, 21)])):
        sets = covering_key_sets(count, groups)
        missing = next((columns for columns in list(groups) + list(itertools.combinations(
                            range(count), KEY_SET_BASE_STRENGTH))
                        if len({tuple(index in each for index in columns) for each in sets}) != 2 ** len(columns)),
                       None)
        bound = 2 ** max(len(group) for group in groups) + 2 * count + 1 + len(covering_array(
            count, KEY_SET_BASE_STRENGTH))
        case("%d keys, groups of %s: every case of each group and of any %d keys is rendered in %d sets, with no empty "
             "set" % (count, " and ".join(str(len(group)) for group in groups), KEY_SET_BASE_STRENGTH, len(sets)),
             "columns %r are not covered" % (missing,) if missing is not None else "a set is empty" if not all(sets)
             else "%d sets, more than %d" % (len(sets), bound) if len(sets) > bound else None)
    case("the sets worked out twice are the same",
         None if covering_key_sets(22, [tuple(range(7))]) == covering_key_sets(22, [tuple(range(7))]) else "they are not")
    case("the array built twice is the same", None if covering_array.__wrapped__(9, 4) == covering_array(9, 4)
         else "it is not")

    # The real file: its strength and its sets, printed, and every condition of it rendered in every case.
    text = CONFIG.read_text(encoding="utf-8")
    plan = key_set_plan(text)
    broken = next((covering_failure(plan.sets, plan.keys, sorted(keys)) for _, _, keys in plan.conditions
                   if covering_failure(plan.sets, plan.keys, sorted(keys))), None)
    case("the model list reads %d keys, at most %d in one condition, and is rendered for %d sets that hold every "
         "case of each of its %d conditions" % (len(plan.keys), plan.strength, len(plan.sets), len(plan.conditions)),
         broken or (None if plan.strength <= KEY_SET_STRENGTH_LIMIT else "its strength is above the limit"))

    for purpose, why in judged:
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))
    return failures


def real_parts(items):
    """The items of real_scenarios, or their places in it, dealt to the parts of the cases, one in turn
    to each. Neighbours cost alike and a whole provider costs more, so dealing out by place spreads both
    evenly where a cut in the middle would put the providers in one part."""
    return [[chosen for number, chosen in enumerate(items) if number % PARTS == part]
            for part in range(PARTS)]


real_layouts = {}


def real_text_and_layout(ending):
    """The real model list with the line endings given, its layout, and what is wrong with it if it has
    none. Read once per process, and so once for all of a pool's, which are forked after it is."""
    if ending not in real_layouts:
        text = CONFIG.read_text(encoding="utf-8").replace("\n", ending)
        template, problems = read_template(text)
        # Reading the layout renders the file for each of its sets of keys, which only the patches make quick.
        with contextlib.ExitStack() as stack:
            if real_list_session is None:
                stack.enter_context(quick_rendering())
                stack.enter_context(bounded_key_sets())
            layout = read_layout(text, template)[0] if template else None
        real_layouts[ending] = (text, layout, problems)
    return real_layouts[ending]


def run_real_list_partition_case():
    """The parts of the real scenarios are disjoint and together are real_scenarios, in every mode: a
    scenario dropped from all of them would pass for ever without being tried."""
    text, layout, problems = real_text_and_layout("\n")
    if layout is None:
        print("selftest: FAILED (the real model list) -- it cannot be read: %s" % problems)
        return 1
    scenarios = real_scenarios(layout)
    parts = real_parts(range(len(scenarios)))
    dealt = sorted(number for each in parts for number in each)
    if dealt != list(range(len(scenarios))):
        print("selftest: FAILED (the parts of the real model list) -- they are not a partition of its %d "
              "scenarios" % len(scenarios))
        return 1
    print("selftest: ok -- the %d scenarios of the real model list are dealt out to the parts, %s"
          % (len(scenarios), " and ".join(str(len(each)) for each in parts)))
    return 0


# What a process holds while it deletes from the real model list: the patches of quick_rendering and
# bounded_key_sets, and what was read of each file. A process that goes on to run another group of
# cases leaves it first, since those cases run with the plain functions.
real_list_session = None


def enter_real_list_session():
    global real_list_session
    if real_list_session is None:
        stack = contextlib.ExitStack()
        keep, forget = stack.enter_context(quick_rendering())
        stack.enter_context(bounded_key_sets())
        real_list_session = {"stack": stack, "keep": keep, "forget": forget, "files": {}}
    return real_list_session


def leave_real_list_session():
    global real_list_session
    if real_list_session is not None:
        real_list_session["stack"].close()
        real_list_session = None


def run_real_list_deletion(ending, number):
    """Scenario "number" of real_scenarios deleted from the real file (each key asked for twice, which is
    one deletion) and read back by real_failure, rendered for the bounded sets of keys of
    bounded_keyset_documents. Returns the number of failures."""
    session = enter_real_list_session()
    if ending not in session["files"]:
        text, layout, problems = real_text_and_layout(ending)
        if layout is None:
            print("selftest: FAILED (the real model list) -- it cannot be read: %s" % problems)
            return 1
        session["files"][ending] = (text, layout, real_scenarios(layout), dangling(text))
        session["keep"]()
    text, layout, scenarios, known = session["files"][ending]
    keys = scenarios[number]
    wanted = [(provider, name, "gone") for provider, name in sorted(keys)] * 2
    new_text, outcomes = apply_removals(text, wanted)
    why = real_failure(text, keys, new_text, outcomes, layout, known)
    session["forget"]()
    if why:
        print("selftest: FAILED (deleting %s from the real model list%s) -- %s" % (
            ", ".join(sorted("%s/%s" % key for key in keys)),
            " with CRLF line endings" if ending != "\n" else "", why))
    return 1 if why else 0


def run_selftest(part=None, workers=None):
    """Prove that every rule refuses what it claims to refuse, and lets the baseline through: all of
    them, or the part of them that run_selftest_cases says "part" is, across "workers" processes."""
    # What the drift workflow sets in the job that runs this check makes the summary carry a link to
    # the pull request, which the cases below do not expect: the selftest runs without them.
    kept = {name: os.environ.pop(name) for name in (
        "REMOVALS_BRANCH", "ADDITIONS_BRANCH", "ADDITIONS_TO_VERIFY_BRANCH", "SHEETS_BRANCH", "GITHUB_SERVER_URL",
        "GITHUB_REPOSITORY", "GITHUB_RUN_ID")
        if name in os.environ}
    try:
        return run_selftest_cases(part, workers)
    finally:
        os.environ.update(kept)


def run_pricing_page_cases():
    """The table of pricing pages against the providers it must serve: the real one first, then the
    ways it can go wrong, so that a provider added to PROVIDERS cannot be left without a page."""
    failures = 0
    pages = dict(PRICING_PAGES)
    without_groq = {name: url for name, url in pages.items() if name != "groq"}
    # The domain each page must be on, written out a second time on purpose: an address copied from
    # one provider's line onto another's, or one that points at a third party's article, is the
    # mistake a table of addresses invites, and nothing else would see it.
    own_domains = {"cerebras": "inference-docs.cerebras.ai", "sambanova": "cloud.sambanova.ai",
                   "gemini": "ai.google.dev", "groq": "console.groq.com", "mistral": "mistral.ai",
                   "deepseek": "api-docs.deepseek.com", "cloudflare": "developers.cloudflare.com",
                   "nvidia": "build.nvidia.com", "ovhcloud": "www.ovhcloud.com", "zai": "docs.z.ai",
                   "centai": "cent-ai.dev",
                   "aionlabs": "www.aionlabs.ai", "anthropic": "platform.claude.com", "voyageai": "docs.voyageai.com", "axforge": "axforge.ai", "synap": "synap402.com"}

    def foreign(table):
        return ["%s -> %s" % (name, urllib.parse.urlparse(url).hostname)
                for name, url in sorted(table.items())
                if urllib.parse.urlparse(url).hostname != own_domains.get(name)]

    for purpose, table, wrong in (
            ("each pricing page is on its own provider's domain", pages, []),
            ("an address copied onto another provider's line is refused",
             dict(pages, groq=pages["mistral"]), ["groq -> mistral.ai"]),
            ("a page of a third party is refused",
             dict(pages, groq="https://blog.example.invalid/groq-pricing"),
             ["groq -> blog.example.invalid"])):
        if foreign(table) == wrong:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- foreign pages %r, expected %r"
                  % (purpose, foreign(table), wrong))

    cases = (
        ("the pricing pages cover exactly the providers whose free tier is not machine-readable",
         PROVIDER_NAMES, FREE_READABLE, pages, None),
        ("a provider with no pricing page is refused",
         PROVIDER_NAMES, FREE_READABLE, without_groq, "groq has no pricing page"),
        ("a provider added to PROVIDERS and not to the table is refused",
         PROVIDER_NAMES + ("newcomer",), FREE_READABLE, pages, "newcomer has no pricing page"),
        ("a page for the provider whose free tier is machine-readable is refused",
         PROVIDER_NAMES, FREE_READABLE, dict(pages, openrouter="https://example.invalid/"),
         "openrouter has a pricing page"),
        ("a page for the provider whose free tier is machine-readable on a page of models is refused",
         PROVIDER_NAMES, FREE_READABLE, dict(pages, vercel="https://example.invalid/"),
         "vercel has a pricing page"),
        ("a page for a provider that does not exist is refused",
         PROVIDER_NAMES, FREE_READABLE, dict(pages, ghost="https://example.invalid/"),
         "ghost has a pricing page"),
        ("an address that is not https is refused",
         PROVIDER_NAMES, FREE_READABLE, dict(pages, groq="http://console.groq.com/docs/rate-limits"),
         "groq is not a plain https address"),
        ("an address with a space in it is refused",
         PROVIDER_NAMES, FREE_READABLE, dict(pages, groq="https://console.groq.com/a b"),
         "groq is not a plain https address"),
    )
    for purpose, providers, free_readable, table, needle in cases:
        problems = pricing_page_problems(providers, free_readable, table)
        if needle is None:
            passed = not problems
        else:
            passed = any(needle in problem for problem in problems)
        if passed:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- expected %s, got %r"
                  % (purpose, "no problem" if needle is None else repr(needle), problems))
    return failures


# The router contracts, played on made-up records only: no figure of Artificial Analysis is held here.
# A template of five cascades over entries named after the alphabet, a contract for each router, and
# ranking records shaped to hit each verdict, each boundary and each way a mapping can go wrong.
CONTRACT_TEMPLATE = """\
model_list:
""" + "".join("""  - model_name: %s
    litellm_params:
      model: groq/vendor/%s-model
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

""" % (name, name) for name in (
    "alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel", "india", "juliet", "kilo",
    "lima", "mike", "november", "oscar", "papa", "quebec", "romeo", "sierra")) + """\
router_settings:
  fallbacks:
    - pro: [alpha, charlie, delta, echo, india, juliet, foxtrot]
    - flash: [bravo, kilo, lima, hotel, golf, mike, papa, romeo]
    - flash-lite: [kilo, india, bravo, lima, quebec]
    - code: [alpha, delta, november, oscar, sierra]
    - code-agent: [alpha, echo, november, delta, quebec]
    - fiction: [papa, romeo]
    - paid: [sierra]
  model_group_alias:
    "pro": "alpha"
    "flash": "bravo"
    "flash-lite": "kilo"
    "code": "alpha"
    "code-agent": "alpha"
    "fiction": "papa"
    "paid": "sierra"
"""


def code_anchor(name, **versions):
    """A floor anchor on the code scale: the model versions of benchmark files that stand for "name"."""
    return {"name": name, "code_epoch": versions}


def contract_router(anchor, rate, criterion="intelligence", last_resort=(), candidates=None, margin=None):
    ranking = {"criterion": criterion, "reason": "selftest"}
    if criterion != "intelligence_for_time":
        ranking["tie_margin_points"] = 2
    if criterion == "code_quality":
        ranking.update(source="Epoch AI selftest source", source_status="read", stand_in="intelligence")
    contract = {"intelligence_floor": {"anchor": anchor, "reason": "selftest"},
                "level_gain": {"min_points_per_second": rate, "reason": "selftest"},
                "ranking": ranking, "last_resort": {"members": list(last_resort), "reason": "selftest"}}
    if candidates:
        contract["intelligence_floor"]["candidates"] = list(candidates)
    if margin is not None:
        contract["intelligence_floor"]["margin"] = margin
    return contract


def contract_mapping(slug, level, tools="yes"):
    return {"slug": slug, "level": level, "level_source": "selftest",
            "tools": {"support": tools, "source": "selftest"}}


def contract_document():
    """The contracts the cases read: a fresh one at every call, since a case edits it."""
    return {
        "status": "provisional", "index_version": 5,
        "fallback_index": {"source": "Epoch selftest", "status": "not read yet", "method": "selftest",
                           "uncertainty": "selftest", "points": [[140, 4], [150, 20], [160, 20], [170, 50]]},
        "code_fallback": {"source": "Epoch selftest code", "status": "not read yet", "method": "selftest",
                          "uncertainty": "selftest", "points": [[0, 90], [20, 50], [40, 10]]},
        "routers": {
            "pro": contract_router({"entry": "alpha", "level": "low"}, 0.2, last_resort=("juliet", "foxtrot"),
                                   candidates=({"entry": "sierra"}, {"entry": "alpha", "level": "low"},
                                               {"entry": "alpha", "level": "high"})),
            "flash": contract_router({"entry": "mike"}, 0.5,
                                     candidates=({"entry": "mike"}, {"entry": "charlie", "level": "non-reasoning"})),
            "flash-lite": dict(contract_router({"entry": "india"}, 1.5, criterion="intelligence_for_time"),
                               ranking={"criterion": "intelligence_for_time", "shared_quota_with": ["pro"], "reason": "selftest"}),
            "code": contract_router(code_anchor("Alpha code", deepswe_external=["alpha_medium"],
                                                swe_bench_verified=["alpha_medium"]), 0.2, criterion="code_quality"),
            "code-agent": {"derives_from": "code", "requires": ["tools"], "reason": "selftest"},
            "fiction": {"intelligence_floor": {"none": True, "reason": "selftest"},
                        "level_gain": {"min_points_per_second": 0, "reason": "selftest"},
                        "ranking": {"criterion": "intelligence", "tie_margin_points": 0, "reason": "selftest"},
                        "last_resort": {"members": [], "reason": "selftest"}},
            "paid": {"intelligence_floor": {"none": True, "reason": "selftest"},
                     "level_gain": {"min_points_per_second": 0, "reason": "selftest"},
                     "ranking": {"criterion": "intelligence", "tie_margin_points": 2, "reason": "selftest"},
                     "last_resort": {"members": [], "reason": "selftest"}},
        },
        "models": {
            "alpha": dict(contract_mapping("alpha-medium", "medium"), epoch={"deepswe_external": ["alpha_medium"]}),
            "bravo": contract_mapping("bravo", "n/a"),
            "charlie": contract_mapping("charlie", "unknown"),
            "delta": contract_mapping("delta-high", "medium"),
            "echo": contract_mapping("echo", "n/a"),
            "foxtrot": {"no_record": "a router: no record describes it",
                        "tools": {"support": "unknown", "source": "selftest"}},
            "golf": contract_mapping("golf-gone", "high"),
            "india": contract_mapping("india", "n/a"),
            "juliet": contract_mapping("juliet", "unknown"),
            "kilo": contract_mapping("kilo", "n/a"),
            "lima": contract_mapping("lima-high", "high"),
            "mike": contract_mapping("mike", "medium"),
            "november": contract_mapping("twin", "high", tools="no"),
            "oscar": contract_mapping("oscar", "high", tools="unknown"),
            "papa": contract_mapping("papa", "n/a"),
            "quebec": contract_mapping("quebec", "n/a", tools="unknown"),
            "romeo": contract_mapping("romeo", "n/a"),
            "sierra": contract_mapping("sierra", "n/a"),
        },
    }


def timed_model(slug, name, intelligence=None, first_answer=None, speed=100.0):
    model = ranking_model(slug, name, intelligence, None, speed)
    model["performance_v3"]["mean_time_to_first_answer_token_seconds"] = first_answer
    return model


def contract_records():
    """Ranking records for the contracts above: figures are (intelligence, seconds to the first answer
    token), and a family is told by the suffix of its names, as the real ones are."""
    return [
        timed_model("alpha-low", "Alpha (Low)", 20, 5), timed_model("alpha-medium", "Alpha (Medium)", 30, 12),
        timed_model("alpha-high", "Alpha (High)", 40, 25), timed_model("alpha", "Alpha (Xhigh)", 50, 60),
        timed_model("bravo", "Bravo @bob <img src=x> | `x` ::error::", 12, 4),
        timed_model("charlie", "Charlie (Reasoning)", 40, 20), timed_model("charlie-non", "Charlie (Non-reasoning)", 15, 2),
        timed_model("delta-low", "Delta (Low)", 12, 3), timed_model("delta-high", "Delta (High)", 45, 40),
        timed_model("echo", "Echo", None, 3), timed_model("india", "India", 8, 2),
        timed_model("juliet", "Juliet", None, 50), timed_model("kilo", "Kilo", 13.5, 6),
        timed_model("lima-high", "Lima (High)", 60, 90), timed_model("lima-low", "Lima (Low)", 15, 8),
        timed_model("mike", "Mike", 10, 20),
        timed_model("twin", "November One", 30, 5), timed_model("twin", "November Two", 31, 6),
        timed_model("oscar", "Oscar (High)", 50, 99), timed_model("papa", "Papa", 12, 1), timed_model("romeo", "Romeo", 9, 20),
        timed_model("quebec", "Quebec", 30, None), timed_model("sierra", "Sierra", 5, 50),
    ]


def contract_ranking(models=None, version=5.0):
    page = ranking_page(*(contract_records() if models is None else models))
    page["intelligence_index_version"] = version
    return {"status": "read", "date": "2026-01-01", "index_version": version,
            "models": read_ranking_models(page)}


def contract_rows(report, router):
    found = next(entry for entry in report["routers"] if entry["name"] == router)
    return {row["name"]: row for row in found["rows"]}, found


def run_contract_cases():
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    template, problems = read_template(CONTRACT_TEMPLATE)
    if template is None or problems:
        print("selftest: BROKEN CASE (the contracts' template) -- %r" % problems)
        return failures + 1
    document = contract_document()
    judged("the baseline contracts have no structural problem",
           first_wrong((contracts_problems(document, template) == [], "got %r" % contracts_problems(document, template))))

    # Reading a record's level from its name.
    judged("the level is the last parenthesis when it names one, and a name otherwise",
           first_wrong(
               (split_level("Gemini 4 Hydrogen (Low)") == ("Gemini 4 Hydrogen", "low"), "a plain level"),
               (split_level("Qwen (Non-reasoning)") == ("Qwen", "non-reasoning"), "non-reasoning"),
               (split_level("Model (Sep '25) (Reasoning)") == ("Model (Sep '25)", "reasoning"), "two parentheses"),
               (split_level("Model (Low, Default Fallback)") == ("Model (Low, Default Fallback)", None), "a fallback"),
               (split_level("Model (Xhigh)") == ("Model", "xhigh"), "xhigh"),
               (split_level("Model (Max)") == ("Model", "max"), "max"),
               (split_level("Model (Minimal)") == ("Model", "minimal"), "minimal"),
               (split_level("Plain Model") == ("Plain Model", None), "no parenthesis"),
               (split_level("Model  ( Low )") == ("Model", "low"), "blanks around a level"),
               (split_level("  Plain Model  ") == ("Plain Model", None), "blanks around a name")))
    judged("a time is a positive finite number of seconds, and anything else is none",
           first_wrong(
               (seconds_figure(1.5) == 1.5 and seconds_figure(3) == 3.0, "a time was refused"),
               (seconds_figure(0) is None and seconds_figure(-2) is None, "zero or less was taken for a time"),
               (seconds_figure("3") is None and seconds_figure(True) is None and seconds_figure(None) is None
                and seconds_figure(float("nan")) is None, "a non-number was taken for a time")))

    # The ranking keeps what the contracts need, and the rest as before.
    models = read_ranking_models(ranking_page(
        timed_model("some-slug", "Some Name", 33, 4.5, 80), timed_model("bad slug//", "Odd", 1, 0, 50),
        timed_model("no-time", "Slow", 1, "fast", 50)))
    judged("the ranking keeps the slug and the time to the first answer token beside its other figures",
           first_wrong(
               (models[0]["slug"] == "some-slug" and models[0]["first_answer"] == 4.5, "slug or time lost: %r" % models[0]),
               (models[0]["intelligence"] == 33.0 and models[0]["speed"] == 80.0 and models[0]["name"] == "Some Name",
                "a figure the other code reads was dropped"),
               (models[1]["slug"] == "" and models[1]["first_answer"] is None, "an unsafe slug or a zero time was kept"),
               (models[2]["first_answer"] is None, "a time that is no number was kept")))
    answers = ranking_answers(ranking_model("m", "M", 1, 1, 1))
    answers["rankings"]["intelligence_index_version"] = 5.0
    result, _, _, _ = ranking_run(RANKING_KEYS, answers)
    judged("the version of the index the ranking was read at is kept",
           first_wrong((result["rankings"]["index_version"] == 5.0, "got %r" % result["rankings"].get("index_version"))))

    # The level a router keeps: climb while the next level buys at least the router's gain.
    family = ranking_families(read_ranking_models(ranking_page(*contract_records())))[1]["alpha"]
    hydra = ranking_families(read_ranking_models(ranking_page(
        timed_model("hy-xhigh", "Hy (Xhigh)", 53, 40), timed_model("hy-low", "Hy (Low)", 26, 8),
        timed_model("hy-high", "Hy (High)", 50, 20), timed_model("hy-medium", "Hy (Medium)", 41, 12),
        timed_model("sun-low", "Sun (Low)", 22.5, 5), timed_model("sun-medium", "Sun (Medium)", 30, 9),
        timed_model("sun-high", "Sun (High)", 30.8, 15),
        timed_model("zed-low", "Zed (Low)", None, 1), timed_model("zed-medium", "Zed (Medium)", 10, 2),
        timed_model("zed-high", "Zed (High)", 30, 3), timed_model("nil-low", "Nil (Low)", None, 1),
        timed_model("wil-low", "Wil (Low)", 10, None), timed_model("wil-medium", "Wil (Medium)", 30, 5),
        timed_model("fast-low", "Fast (Low)", 10, 5), timed_model("fast-medium", "Fast (Medium)", 20, 5),
        timed_model("fast-high", "Fast (High)", 25, 4),
        timed_model("flat-low", "Flat (Low)", 20, 5), timed_model("flat-medium", "Flat (Medium)", 20, 9))))[1]

    def kept(name, rate):
        record = chosen_level(hydra[name], rate)
        return record and record["level"]

    judged("the level kept climbs while each extra second buys at least the rate asked, the first step that buys less being the last, whatever the order the records come in",
           first_wrong(
               # Hy: Low to Medium 3.75 points a second, Medium to High 1.125, High to Xhigh 0.15.
               (kept("hy", 0.1) == "xhigh", "a rate of 0.1 does not climb Hy to the top: %r" % kept("hy", 0.1)),
               (kept("hy", 0.2) == "high", "a rate of 0.2 does not stop Hy at High: %r" % kept("hy", 0.2)),
               (kept("hy", 2) == "medium", "a rate of 2 does not stop Hy at Medium: %r" % kept("hy", 2)),
               (kept("hy", 4) == "low", "a rate of 4 does not keep Hy at Low: %r" % kept("hy", 4)),
               (kept("hy", 3.75) == "medium", "a step that buys exactly the rate asked is not taken"),
               (kept("hy", 0) == "xhigh", "a rate of 0 does not climb to the top"),
               (kept("sun", 0.2) == "medium" and kept("sun", 2) == "low", "Sun: %r, %r" % (kept("sun", 0.2), kept("sun", 2))),
               (kept("zed", 5) == "high" and kept("zed", 25) == "medium", "a level with no index was climbed from or through: %r" % kept("zed", 5)),
               (kept("nil", 0) is None, "a family with no index keeps a level"),
               (kept("wil", 0) == "low", "a step whose time is unknown was taken: %r" % kept("wil", 0)),
               (kept("fast", 1000) == "high", "a step that is no slower, or faster, and buys points was refused: %r" % kept("fast", 1000)),
               (kept("flat", 0) == "low", "a step that buys no points was taken: %r" % kept("flat", 0)),
               (chosen_level(family, 0.28)["level"] == "xhigh" and chosen_level(family, 0.3)["level"] == "high"
                and chosen_level(family, 0.8)["level"] == "medium" and chosen_level(family, 1.5)["level"] == "low", "alpha"),
               (chosen_level([], 1) is None, "an empty family keeps a level")))

    def tie_rows(*figures):
        return [{"position": number, "name": name, "intelligence": quality, "first_answer": seconds,
                 "record": {"intelligence": quality, "first_answer": seconds}}
                for number, (name, quality, seconds) in enumerate(figures)]

    judged("members less than the margin apart in quality are ordered by time, the shortest first, one with no time last, and a gap of exactly the margin starts a new group",
           first_wrong(
               ([row["name"] for row in time_ties(tie_rows(("a", 30, 9), ("b", 29, 3), ("c", 28.5, None), ("d", 28.2, 1)), 2)]
                == ["d", "b", "a", "c"], "a group of four"),
               ([row["name"] for row in time_ties(tie_rows(("a", 30, 9), ("b", 28, 3)), 2)] == ["a", "b"], "a gap of exactly 2 joined the group"),
               ([row["name"] for row in time_ties(tie_rows(("a", 30, 9), ("b", 29.9, 3), ("c", 27.5, 1)), 2)] == ["b", "a", "c"],
                "the group of the next member is measured from the best of the previous one"),
               ([row["name"] for row in time_ties(tie_rows(("a", 30, 5), ("b", 30, 5)), 2)] == ["a", "b"], "equal times left the current order"),
               (time_ties([], 2) == [], "no member")))

    report = contracts_report(template, contract_ranking(), document)
    pro, pro_order = contract_rows(report, "pro")
    flash, flash_order = contract_rows(report, "flash")
    lite, lite_order = contract_rows(report, "flash-lite")
    code, code_order = contract_rows(report, "code")
    claude, claude_order = contract_rows(report, "code-agent")

    judged("a member that reaches the floor conforms whatever its time, with its figures, the level it is called at and the level the router would keep",
           first_wrong(
               (pro["alpha"]["kind"] == "conforming" and pro["alpha"]["verdict"] == "conforme", "alpha: %r" % pro["alpha"]["verdict"]),
               (pro["alpha"]["record"]["slug"] == "alpha-medium" and pro["alpha"]["record"]["intelligence"] == 30.0
                and pro["alpha"]["record"]["first_answer"] == 12.0, "alpha's record is not the medium one"),
               (pro["alpha"]["kept"]["slug"] == "alpha" and code["alpha"]["kept"]["slug"] == "alpha", "alpha is not kept at xhigh, 0.2 points a second"),
               (flash["lima"]["kind"] == "conforming" and flash["lima"]["verdict"] == "conforme", "a slow member was refused: %r" % flash["lima"]["verdict"]),
               (code["oscar"]["kind"] == "conforming" and code["oscar"]["verdict"] == "conforme", "oscar, at 99 s: %r" % code["oscar"]["verdict"]),
               (flash["lima"]["kept"]["slug"] == "lima-high", "lima's level was not kept at high, 45 points for 82 s"),
               (flash["bravo"]["kept"]["slug"] == "bravo", "a family of one has no level to keep")))
    judged("a member exactly at the floor conforms, one under it goes to the last resort tier and is not refused",
           first_wrong(
               (flash["mike"]["kind"] == "conforming", "mike, at the floor of 10, is refused: %r" % flash["mike"]["verdict"]),
               (pro["india"]["kind"] == "below_floor" and pro["india"]["verdict"] == "sous le plancher (8.0 contre 20) : dernier recours",
                "india: %r" % pro["india"]["verdict"]),
               (flash["romeo"]["kind"] == "below_floor" and flash["romeo"]["verdict"] == "sous le plancher (9.0 contre 10) : dernier recours",
                "romeo: %r" % flash["romeo"]["verdict"]),
               (code["sierra"]["kind"] == "conforming" and code["sierra"]["verdict"] == "conforme",
                "sierra, slow and weak, was judged against a floor of the code scale that nothing read: %r" % code["sierra"]["verdict"])))
    judged("a model with no index cannot be ranked; one with no time cannot be placed only where the router is ordered by time",
           first_wrong(
               (pro["echo"]["kind"] == "unrankable" and pro["echo"]["verdict"] == "inclassable : pas d'indice",
                "echo: %r" % pro["echo"]["verdict"]),
               (lite["quebec"]["kind"] == "unrankable" and lite["quebec"]["verdict"] == "inclassable : pas de délai",
                "quebec in flash-lite: %r" % lite["quebec"]["verdict"]),
               (claude["quebec"]["kind"] == "conforming" and claude["quebec"]["verdict"] == "conforme ; appels d'outils inconnus",
                "quebec in code-agent, whose order does not need its time: %r" % claude["quebec"]["verdict"]),
               (claude["quebec"]["kept"]["slug"] == "quebec", "the level of a record with no time was lost")))
    judged("the last resort is exempt from the floor",
           first_wrong(
               (pro["juliet"]["last_resort"] and pro["juliet"]["kind"] == "conforming"
                and pro["juliet"]["verdict"] == "conforme (dernier recours)",
                "juliet, with no index, in the last resort: %r" % pro["juliet"]["verdict"]),
               (not pro["alpha"]["last_resort"], "a member was taken for the last resort")))
    judged("an unknown level is unverified where the family has several levels, and no more where it has one; a called level the ranking lacks is unverified",
           first_wrong(
               (pro["charlie"]["verdict"] == "variante non vérifiée" and pro["charlie"]["found"]["unverified"] == "unknown",
                "charlie: %r" % pro["charlie"]["verdict"]),
               (pro["delta"]["verdict"] == "variante non vérifiée" and pro["delta"]["found"]["unverified"] == "uncovered",
                "delta: %r" % pro["delta"]["verdict"]),
               (lite["bravo"]["found"]["unverified"] is None and lite["bravo"]["kind"] == "conforming", "a level that does not apply is unverified"),
               (flash["mike"]["found"]["unstated"] and flash["mike"]["found"]["unverified"] is None,
                "a single record whose level is not stated was refused for the level called"),
               (not pro["alpha"]["found"]["unstated"], "a record that states its level is said not to")))
    judged("a record is the one at the level called, even when the mapping names another",
           first_wrong(
               (flash["lima"]["record"]["slug"] == "lima-high", "lima: %r" % flash["lima"]["record"]["slug"]),
               (code["delta"]["record"]["slug"] == "delta-high", "an unverified entry lost its mapped record")))
    by_slug, families = ranking_families(read_ranking_models(ranking_page(
        *contract_records(), timed_model("foo", "Foo", 5, 1), timed_model("foo-low", "Foo (Low)", 6, 2))))
    wrong_slug = describe_entry(contract_mapping("lima-low", "high"), by_slug, families)
    alone = describe_entry(contract_mapping("oscar", "medium"), by_slug, families)
    mixed = describe_entry(contract_mapping("foo", "medium"), by_slug, families)
    judged("an entry is described by the record of the level it is called at whichever record its slug names; a family with one record that states its level, or with an unlabeled record among others, does not cover another level",
           first_wrong(
               (wrong_slug["record"]["slug"] == "lima-high" and wrong_slug["unverified"] is None, "the record of the slug was kept: %r" % wrong_slug["record"]["slug"]),
               (alone["unverified"] == "uncovered" and not alone["unstated"], "a single record that states High covers medium"),
               (mixed["unverified"] == "uncovered" and not mixed["unstated"], "an unlabeled record among others covers medium")))
    fewer = contracts_report(read_template(CONTRACT_TEMPLATE.replace("    - code-agent: [alpha, echo, november, delta, quebec]\n", ""))[0],
                             contract_ranking(), document)
    without_lite = contract_document()
    del without_lite["routers"]["flash-lite"]
    judged("a router with no cascade in the template, or with no contract, is left out of the report",
           first_wrong(
               ([entry["name"] for entry in fewer["routers"]] == ["pro", "flash", "flash-lite", "code", "fiction", "paid"], "no cascade: %r" % [e["name"] for e in fewer["routers"]]),
               ([entry["name"] for entry in contracts_report(template, contract_ranking(), without_lite)["routers"]]
                == ["pro", "flash", "code", "code-agent", "fiction", "paid"], "no contract")))
    routed_template = read_template(CONTRACT_TEMPLATE.replace("router_settings:\n", COMPLEXITY_ROUTER_ENTRY + "router_settings:\n", 1))[0]
    judged("the entry that picks a router by complexity has no mapping to ask for: it is no model of any ranking",
           first_wrong(
               (routed_template is not None and any(entry["name"] == "Auto" for entry in routed_template["active"]),
                "the entry is not read at all"),
               (contracts_report(routed_template, contract_ranking(), document)["unmapped"] == ["hotel"],
                "unmapped: %r" % contracts_report(routed_template, contract_ranking(), document)["unmapped"])))

    def derivation_text(**changes):
        differences = {"extra": [], "refused": [], "missing": [], "unordered": False, "unknown": []}
        differences.update(changes)
        return derivation_lines({"name": "c", "base": "b", "differences": differences})

    judged("a derived cascade is said to be the one it derives from only when no difference is left, a member of unknown tools being no difference",
           first_wrong(
               (derivation_text()[0].startswith("La cascade de `c` est la cascade de `b`"), "no difference, and not said so"),
               (derivation_text(unknown=["u"])[0].startswith("La cascade de `c` est la cascade de `b`"), "a member of unknown tools is a difference"),
               *[(derivation_text(**{key: value})[0].startswith("La cascade de `c` n'est **pas** la cascade de `b`"), "%s is no difference" % key)
                 for key, value in (("extra", ["x"]), ("refused", ["x"]), ("missing", ["x"]), ("unordered", True))]))
    judged("a name the file does not map, a slug the ranking lost, an ambiguous slug and a model with no record are each said",
           first_wrong(
               (flash["hotel"]["kind"] == "unmapped" and flash["hotel"]["verdict"] == "sans correspondance", "hotel: %r" % flash["hotel"]["verdict"]),
               (flash["golf"]["kind"] == "stale" and flash["golf"]["verdict"] == "correspondance périmée", "golf: %r" % flash["golf"]["verdict"]),
               (code["november"]["kind"] == "stale", "a slug two records share was believed"),
               (pro["foxtrot"]["kind"] == "no_record" and pro["foxtrot"]["verdict"] == "sans enregistrement", "foxtrot: %r" % pro["foxtrot"]["verdict"]),
               (report["unmapped"] == ["hotel"], "unmapped: %r" % report["unmapped"]),
               (report["no_record"] == ["foxtrot"], "no record: %r" % report["no_record"]),
               (report["stale"] == [("golf", "golf-gone"), ("november", "twin")], "stale: %r" % report["stale"]),
               ([name for name, _ in report["uncovered"]] == ["delta"], "uncovered: %r" % report["uncovered"])))
    judged("the order the contract gives puts the conforming first, by quality with the time deciding within the margin or by worth for the time for flash-lite, then the last resort tier, and leaves the rest out",
           first_wrong(
               (pro_order["proposed"] == ["alpha", "india", "juliet", "foxtrot"], "pro: %r" % pro_order["proposed"]),
               (flash_order["proposed"] == ["lima", "papa", "bravo", "kilo", "mike", "romeo"], "flash: %r" % flash_order["proposed"]),
               (lite_order["proposed"] == ["bravo", "kilo", "lima", "india"],
                "flash-lite goes by worth for its time (6, 4.5, -75) and ends with india, which shares pro's quota: %r" % lite_order["proposed"]),
               (code_order["proposed"] == ["oscar", "alpha", "sierra"], "code: %r" % code_order["proposed"]),
               (claude_order["proposed"] == ["alpha", "quebec"], "code-agent: %r" % claude_order["proposed"]),
               (flash_order["current"] == ["bravo", "kilo", "lima", "hotel", "golf", "mike", "papa", "romeo"], "the current order moved"),
               (report["provisional"] and report["version"] == 5.0 and report["wanted_version"] == 5.0, "the header facts")))
    def played(order):
        return [{key: value for key, value in effect.items() if key != "text"} for effect in order["floors"]]

    judged("each floor a contract proposes is played side by side, each named by the record it is the index of: who stays in front, who goes to the last resort tier",
           first_wrong(
               (played(pro_order) == [{"floor": 5, "main": ["alpha", "india"], "last": ["juliet", "foxtrot"]},
                                      {"floor": 20, "main": ["alpha"], "last": ["india", "juliet", "foxtrot"]},
                                      {"floor": 40, "main": [], "last": ["alpha", "india", "juliet", "foxtrot"]}],
                "pro: %r" % played(pro_order)),
               ([effect["text"] for effect in pro_order["floors"]] == ["Sierra", "Alpha (Low)", "Alpha (High)"],
                "the anchors are not named: %r" % [effect["text"] for effect in pro_order["floors"]]),
               (played(flash_order) == [{"floor": 10, "main": ["lima", "papa", "bravo", "kilo", "mike"], "last": ["romeo"]},
                                        {"floor": 15, "main": ["lima"], "last": ["bravo", "kilo", "mike", "papa", "romeo"]}],
                "flash: %r" % played(flash_order)),
               (played(lite_order) == [{"floor": 8, "main": ["bravo", "kilo", "lima", "india"], "last": []}],
                "a contract with no candidates is played at its own floor: %r" % played(lite_order))))
    anchor_slugs, anchor_families = ranking_families(contract_ranking()["models"])

    def anchored(entry, level=None):
        return anchor_floor(dict({"entry": entry}, **({"level": level} if level else {})), document["models"], anchor_slugs, anchor_families)

    judged("an anchor is read from the ranking: the record of the entry, or the level of its family that it names; one that cannot be read has no value and says why",
           first_wrong(
               (anchored("alpha") == (30.0, "Alpha (Medium)"), "the record of the entry: %r" % (anchored("alpha"),)),
               (anchored("alpha", "high") == (40.0, "Alpha (High)"), "a level of the family: %r" % (anchored("alpha", "high"),)),
               (anchored("alpha", "low") == (20.0, "Alpha (Low)"), "the lowest level: %r" % (anchored("alpha", "low"),)),
               (anchored("echo") == (None, "Echo : pas d'indice"), "an entry whose record has no index: %r" % (anchored("echo"),)),
               (anchored("alpha", "max")[0] is None and "pas de niveau max" in anchored("alpha", "max")[1], "a level the family lacks"),
               (anchored("zulu")[0] is None and "aucun enregistrement associé" in anchored("zulu")[1], "an entry with no mapping"),
               (anchored("golf")[0] is None and "enregistrement introuvable" in anchored("golf")[1], "an entry whose record left the ranking"),
               (anchored("foxtrot")[0] is None, "an entry that is a router, with no record")))
    unread = contract_document()
    unread["routers"]["pro"]["intelligence_floor"]["anchor"] = {"entry": "echo"}
    unread_report = contracts_report(template, contract_ranking(), unread)
    unread_pro, unread_order = contract_rows(unread_report, "pro")
    unread_section = "\n".join(contracts_section({"contracts": unread_report}))
    judged("a floor whose anchor cannot be read judges nothing: no member is under it, the floor has no value, the candidates still readable are compared, and the summary says that the anchor is not found",
           first_wrong(
               (unread_order["contract"]["intelligence_floor"]["value"] is None, "a floor of an unreadable anchor has a value"),
               (not any(row["kind"] == "below_floor" for row in unread_pro.values()), "a member was put under a floor that is not there"),
               ([effect["text"] for effect in unread_order["floors"]] == ["Sierra", "Alpha (Low)", "Alpha (High)"],
                "the candidates, which can still be read, were not compared: %r" % unread_order["floors"]),
               ("Plancher introuvable (Echo : pas d'indice), aucun membre n'est jugé sous le plancher" in unread_section,
                "the unreadable anchor is not said: %s" % unread_section[:600])))

    judged("a router that derives from another is held to its contract, requires tools of its members, and is checked against its cascade",
           first_wrong(
               (claude_order["base"] == "code" and claude_order["contract"]["level_gain"]["min_points_per_second"] == 0.2
                and claude_order["contract"]["ranking"]["criterion"] == "code_quality", "the contract was not inherited"),
               (code_order["base"] is None and code_order["differences"] is None, "a router with a contract of its own was derived"),
               (claude["november"]["kind"] == "no_tools" and claude["november"]["verdict"] == "sans appels d'outils",
                "a member with no tool calls was kept: %r" % claude["november"]["verdict"]),
               (code["alpha"]["verdict"] == "conforme" and claude["alpha"]["verdict"] == "conforme",
                "a member whose tools are declared was refused, or a router that needs none said so"),
               (claude_order["differences"] == {"extra": ["echo", "quebec"], "refused": ["november"], "missing": ["sierra"],
                                                "unordered": True, "unknown": ["oscar"]},
                "differences: %r" % claude_order["differences"])))
    judged("a derived cascade is the cascade it derives from, without the members that have no tools, in the same order",
           first_wrong(
               (derivation_differences(["a", "b", "c"], ["a", "c"], {"a": "yes", "b": "no", "c": "yes"})
                == {"extra": [], "refused": [], "missing": [], "unordered": False, "unknown": []}, "the same cascade differs"),
               (derivation_differences(["a", "b", "c"], ["c", "a"], {"a": "yes", "b": "no", "c": "yes"})["unordered"], "another order is the same"),
               (derivation_differences(["a", "b", "c"], ["a", "b", "c"], {"a": "yes", "b": "no", "c": "yes"})["refused"] == ["b"],
                "a member without tools was allowed"),
               (derivation_differences(["a", "b", "c"], ["a", "c"], {"a": "yes", "b": "yes", "c": "yes"})["missing"] == ["b"],
                "a member with tools was allowed to be missing"),
               (derivation_differences(["a", "b", "c"], ["a"], {})
                == {"extra": [], "refused": [], "missing": [], "unordered": False, "unknown": ["a", "b", "c"]},
                "a member whose tools are not known was required or refused"),
               (derivation_differences(["a", "b"], ["a", "x"], {"a": "yes", "b": "unknown"})["extra"] == ["x"], "an extra member went unsaid"),
               (not derivation_differences(["a", "b", "c"], ["a", "c"], {"a": "yes", "b": "unknown", "c": "yes"})["unordered"],
                "a member of unknown tools, left out, was taken for a change of order")))
    # The ranking that does not hold a family at all, and a contract that is validated.
    bare = contracts_report(template, contract_ranking([timed_model("bravo", "Bravo", 12, 4)]), dict(document, status="validated"))
    judged("a ranking without the mapped models makes every mapping stale and no row resolved, and a validated file is not provisional",
           first_wrong(
               (not bare["provisional"], "a validated file is provisional"),
               (len(bare["stale"]) == 16 and bare["no_record"] == ["foxtrot"], "stale: %r" % bare["stale"]),
               (contract_rows(bare, "flash")[0]["bravo"]["kind"] == "conforming", "the one record there is was lost")))

    # Structural problems: what the plain run fails on, each said once and by what it is about.
    def mutated(change):
        mutant = contract_document()
        change(mutant)
        return contracts_problems(mutant, template)

    def set_in(path, value):
        def change(mutant):
            target = mutant
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
        return change

    def drop(*path):
        def change(mutant):
            target = mutant
            for key in path[:-1]:
                target = target[key]
            del target[path[-1]]
        return change

    structural = (
        ("a router that does not exist", set_in(("routers", "ghost"), contract_router({"entry": "alpha"}, 5)), "the contract of \"ghost\" is that of no router"),
        ("a router with no contract", drop("routers", "flash-lite"), 'the router "flash-lite" has no contract'),
        ("a last resort naming something that is no name", set_in(("routers", "pro", "last_resort", "members"), [3]), 'must list its "members" by name'),
        ("a mapping of a name that is no entry, with fields that are wrong", set_in(("models", "zulu"), {"slug": "a b"}), 'the mapping of "zulu" has no "slug" spelt like one'),
        ("a last resort that is no list", set_in(("routers", "pro", "last_resort", "members"), "alpha"), 'must list its "members"'),
        ("a gain that is a string", set_in(("routers", "pro", "level_gain", "min_points_per_second"), "4"), 'has a "min_points_per_second" that is not a number from 0 up'),
        ("a gain that is a boolean", set_in(("routers", "pro", "level_gain", "min_points_per_second"), True), 'has a "min_points_per_second" that is not a number from 0 up'),
        ("a gain below zero", set_in(("routers", "pro", "level_gain", "min_points_per_second"), -1), 'has a "min_points_per_second" that is not a number from 0 up'),
        ("a gain that is none", set_in(("routers", "pro", "level_gain", "min_points_per_second"), None), 'has a "min_points_per_second" that is not a number from 0 up'),
        ("a level gain that is missing", drop("routers", "pro", "level_gain"), 'router "pro", "level_gain", is missing or is not a mapping'),
        ("a level gain with no reason", drop("routers", "pro", "level_gain", "reason"), '"level_gain", has no "reason"'),
        ("a tie margin that is missing", drop("routers", "pro", "ranking", "tie_margin_points"), 'must have a "tie_margin_points" that is a number from 0 up'),
        ("a tie margin that is a string", set_in(("routers", "pro", "ranking", "tie_margin_points"), "2"), 'must have a "tie_margin_points"'),
        ("a tie margin below zero", set_in(("routers", "pro", "ranking", "tie_margin_points"), -1), 'must have a "tie_margin_points"'),
        ("a tie margin on code quality that is missing", drop("routers", "code", "ranking", "tie_margin_points"), 'must have a "tie_margin_points"'),
        ("a floor with no anchor", drop("routers", "pro", "intelligence_floor", "anchor"), '"anchor" must be a mapping that names an "entry"'),
        ("a floor that is a number, not an anchor", set_in(("routers", "pro", "intelligence_floor", "anchor"), 22.5), '"anchor" must be a mapping that names an "entry"'),
        ("an anchor with no entry", set_in(("routers", "pro", "intelligence_floor", "anchor"), {"level": "low"}), '"anchor" must be a mapping that names an "entry"'),
        ("an anchor with an entry of blanks", set_in(("routers", "pro", "intelligence_floor", "anchor"), {"entry": " "}), '"anchor" must be a mapping that names an "entry"'),
        ("an anchor naming an entry no mapping has", set_in(("routers", "pro", "intelligence_floor", "anchor"), {"entry": "zulu"}), 'names "zulu", which "models" does not map'),
        ("an anchor with a level that is none", set_in(("routers", "pro", "intelligence_floor", "anchor"), {"entry": "alpha", "level": "loud"}), 'has a "level" that is none of'),
        ("a fallback that is no mapping", set_in(("fallback_index",), "eci"), '"fallback_index" is not a mapping'),
        ("a fallback with no source", drop("fallback_index", "source"), '"fallback_index" has no "source"'),
        ("a fallback with no status", drop("fallback_index", "status"), '"fallback_index" has no "status"'),
        ("a fallback with no method", drop("fallback_index", "method"), '"fallback_index" has no "method"'),
        ("a fallback with no uncertainty", set_in(("fallback_index", "uncertainty"), " "), '"fallback_index" has no "uncertainty"'),
        ("a fallback with no points", drop("fallback_index", "points"), 'must list its calibration "points" as pairs of numbers'),
        ("a fallback with empty points", set_in(("fallback_index", "points"), []), 'must list its calibration "points" as pairs of numbers'),
        ("a fallback with a point of three", set_in(("fallback_index", "points"), [[140, 4, 1]]), 'must list its calibration "points" as pairs of numbers'),
        ("a fallback with a point that is no pair", set_in(("fallback_index", "points"), [140]), 'must list its calibration "points" as pairs of numbers'),
        ("a fallback with one good point and one of one number", set_in(("fallback_index", "points"), [[140, 4], [150]]), 'must list its calibration "points" as pairs of numbers'),
        ("a fallback with one good point and one that is no number", set_in(("fallback_index", "points"), [[140, 4], [150, "5"]]), 'must list its calibration "points" as pairs of numbers'),
        ("a fallback whose second step goes down", set_in(("fallback_index", "points"), [[140, 4], [150, 5], [145, 6]]), "do not go up with the source figure"),
        ("a fallback whose second step lowers the index", set_in(("fallback_index", "points"), [[140, 4], [150, 5], [160, 4]]), "do not go up with the source figure"),
        ("a fallback with a point that is no number", set_in(("fallback_index", "points"), [[140, "4"]]), 'must list its calibration "points" as pairs of numbers'),
        ("a fallback whose source figure does not go up", set_in(("fallback_index", "points"), [[140, 4], [140, 5]]), "do not go up with the source figure"),
        ("a fallback whose source figure goes down", set_in(("fallback_index", "points"), [[150, 4], [140, 5]]), "do not go up with the source figure"),
        ("a fallback whose index goes down", set_in(("fallback_index", "points"), [[140, 6], [150, 5]]), "do not go up with the source figure"),
        ("floor candidates that are no list", set_in(("routers", "pro", "intelligence_floor", "candidates"), "alpha"), 'must list its "candidates" as anchors'),
        ("a floor candidate that is no anchor", set_in(("routers", "pro", "intelligence_floor", "candidates"), [{"entry": "alpha"}, 5]), 'candidate 2 must be a mapping that names an "entry"'),
        ("a floor candidate naming an entry no mapping has", set_in(("routers", "pro", "intelligence_floor", "candidates"), [{"entry": "zulu"}]), 'candidate 1 names "zulu", which "models" does not map'),
        ("a reason of blanks", set_in(("routers", "pro", "intelligence_floor", "reason"), "  "), '"intelligence_floor", has no "reason"'),
        ("a reason that is no text", set_in(("routers", "pro", "ranking", "reason"), 5), '"ranking", has no "reason"'),
        ("a last resort with no reason", drop("routers", "pro", "last_resort", "reason"), '"last_resort", has no "reason"'),
        ("a block that is missing", drop("routers", "pro", "intelligence_floor"), "is missing or is not a mapping"),
        ("a criterion that is none of the three", set_in(("routers", "pro", "ranking", "criterion"), "speed"),
         '"criterion" among: intelligence, intelligence_for_time, code_quality'),
        ("a shared quota on a router that does not value time", set_in(("routers", "pro", "ranking", "shared_quota_with"), ["flash"]),
         'is not ranked on "intelligence_for_time"'),
        ("a shared quota with the router itself", set_in(("routers", "flash-lite", "ranking", "shared_quota_with"), ["flash-lite"]),
         'has a "shared_quota_with" that is not a list of other routers'),
        ("a shared quota with a router that does not exist", set_in(("routers", "flash-lite", "ranking", "shared_quota_with"), ["ghost"]),
         'has a "shared_quota_with" that is not a list of other routers'),
        ("a shared quota with a router that derives from another", set_in(("routers", "flash-lite", "ranking", "shared_quota_with"), ["code-agent"]),
         'has a "shared_quota_with" that is not a list of other routers'),
        ("a shared quota that is no list", set_in(("routers", "flash-lite", "ranking", "shared_quota_with"), "pro"),
         'has a "shared_quota_with" that is not a list of other routers'),
        ("code quality with no source", drop("routers", "code", "ranking", "source"), 'must say its "source", its "source_status"'),
        ("code quality with a source of blanks", set_in(("routers", "code", "ranking", "source"), " "), 'must say its "source", its "source_status"'),
        ("code quality with no source status", drop("routers", "code", "ranking", "source_status"), 'must say its "source", its "source_status"'),
        ("code quality with no stand-in", drop("routers", "code", "ranking", "stand_in"), 'a "stand_in" among: intelligence'),
        ("code quality with a stand-in nobody knows", set_in(("routers", "code", "ranking", "stand_in"), "vibes"), 'a "stand_in" among: intelligence'),
        ("a router derived from one that does not exist", set_in(("routers", "code-agent", "derives_from"), "ghost"),
         'derives from "ghost", which is no router with a contract of its own'),
        ("a router derived from itself", set_in(("routers", "code-agent", "derives_from"), "code-agent"),
         'derives from "code-agent", which is no router with a contract of its own'),
        ("a router derived from a derived one", set_in(("routers", "code"), {"derives_from": "pro", "requires": [], "reason": "x"}),
         'derives from "code", which is no router with a contract of its own'),
        ("a derived router requiring what nobody knows", set_in(("routers", "code-agent", "requires"), ["telepathy"]),
         'must list what it "requires" among: tools'),
        ("a derived router whose requirements are no list", set_in(("routers", "code-agent", "requires"), "tools"),
         'must list what it "requires" among: tools'),
        ("a derived router requiring one thing known and one not", set_in(("routers", "code-agent", "requires"), ["tools", "telepathy"]),
         'must list what it "requires" among: tools'),
        ("a derived router with no reason", drop("routers", "code-agent", "reason"), 'router "code-agent" has no "reason"'),
        ("a status that is neither", set_in(("status",), "draft"), '"status" must be one of provisional, validated'),
        ("an index version that is no number", set_in(("index_version",), "5"), '"index_version" must be a number'),
        ("a file that is not a mapping", None, "the router contracts file is not a mapping"),
        ("routers that are no mapping", set_in(("routers",), ["pro"]), '"routers" is missing'),
        ("a router that is no mapping", set_in(("routers", "pro"), "x"), 'router "pro" is not a mapping'),
        ("models that are no mapping", set_in(("models",), []), '"models" is missing'),
        ("inputs that are no mapping", set_in(("inputs",), []), '"inputs" is not a mapping'),
        ("a mapping that is no mapping", set_in(("models", "alpha"), "x"), 'the mapping of "alpha" is not a mapping'),
        ("a model with a record and none", set_in(("models", "alpha", "no_record"), "x"), '"no_record" and so says why'),
        ("a no_record that says nothing", set_in(("models", "foxtrot", "no_record"), " "), '"no_record" and so says why'),
        ("a slug that is missing", drop("models", "alpha", "slug"), 'has no "slug" spelt like one'),
        ("a slug that is not spelt like one", set_in(("models", "alpha", "slug"), "a b"), 'has no "slug" spelt like one'),
        ("a level nobody knows", set_in(("models", "alpha", "level"), "extreme"), 'has a "level" that is none of'),
        ("a level source that is missing", drop("models", "alpha", "level_source"), 'has no "level_source"'),
        ("a level source of blanks", set_in(("models", "alpha", "level_source"), " "), 'has no "level_source"'),
        ("tools that are missing", drop("models", "alpha", "tools"), 'has no "tools" saying "yes", "no" or "unknown"'),
        ("tools that are no mapping", set_in(("models", "alpha", "tools"), "yes"), 'has no "tools" saying'),
        ("tools of a support nobody knows", set_in(("models", "alpha", "tools", "support"), "maybe"), 'has no "tools" saying'),
        ("tools with no source", drop("models", "alpha", "tools", "source"), 'has no "tools" saying'),
        ("tools with a source of blanks", set_in(("models", "alpha", "tools", "source"), " "), 'has no "tools" saying'),
        ("a no_record entry with no tools", drop("models", "foxtrot", "tools"), 'has no "tools" saying'),
        ("an epoch that is a word", set_in(("models", "alpha", "epoch"), "known"), 'has an "epoch" that is neither "unknown"'),
        ("an epoch that is empty", set_in(("models", "alpha", "epoch"), {}), 'has an "epoch" that is neither "unknown"'),
        ("an epoch with ids that are no list", set_in(("models", "alpha", "epoch"), {"f": "x"}), 'has an "epoch" that is neither "unknown"'),
        ("an epoch with an empty list", set_in(("models", "alpha", "epoch"), {"f": []}), 'has an "epoch" that is neither "unknown"'),
        ("an epoch with an id of blanks", set_in(("models", "alpha", "epoch"), {"f": [" "]}), 'has an "epoch" that is neither "unknown"'),
        ("an epoch with an id that is no text", set_in(("models", "alpha", "epoch"), {"f": [3]}), 'has an "epoch" that is neither "unknown"'),
        ("an epoch with one good file and one bad", set_in(("models", "alpha", "epoch"), {"f": ["a"], "g": []}), 'has an "epoch" that is neither "unknown"'),
        ("an epoch with one good id and one bad", set_in(("models", "alpha", "epoch"), {"f": ["a", 3]}), 'has an "epoch" that is neither "unknown"'),
        ("an epoch with one good id and a blank one", set_in(("models", "alpha", "epoch"), {"f": ["a", " "]}), 'has an "epoch" that is neither "unknown"'),
        ("an epoch on an arena of web interfaces", set_in(("models", "alpha", "epoch"), {"webdev_arena_external": ["a"]}),
         'has an "epoch" on a benchmark file that is not read: only deepswe_external, swe_bench_verified, cursorbench_external, terminalbench_external, ale_bench_external are'),
        ("an epoch with a benchmark file that is read and one that is not", set_in(("models", "alpha", "epoch"), {"deepswe_external": ["a"], "design_arena": ["b"]}),
         'has an "epoch" on a benchmark file that is not read'),
    )
    for purpose, change, needle in structural:
        if change is None:
            found = contracts_problems(["not", "a", "mapping"], template)
        else:
            found = mutated(change)
        judged("structure: %s is refused" % purpose,
               None if any(needle in problem for problem in found) else "expected %r, got %r" % (needle, found))
    judged("structure: a name the template does not have any more is no problem, in a mapping or in a last resort",
           first_wrong((mutated(set_in(("models", "zulu"), contract_mapping("zulu", "n/a"))) == [], "a mapping of a deleted entry was refused"),
                       (mutated(set_in(("routers", "pro", "last_resort", "members"), ["juliet", "zulu"])) == [],
                        "a last resort naming a deleted entry was refused")))
    judged("structure: an anchor on a level, a rate of zero, a note, an epoch said unknown and a derived router are no problem",
           first_wrong((mutated(set_in(("routers", "pro", "intelligence_floor", "anchor"), {"entry": "alpha", "level": "high"})) == [], "an anchor on a level was refused"),
                       (mutated(set_in(("routers", "pro", "level_gain", "min_points_per_second"), 0)) == [], "a rate of 0 was refused"),
                       (mutated(set_in(("routers", "pro", "ranking", "tie_margin_points"), 0)) == [], "a tie margin of 0 was refused"),
                       (mutated(drop("fallback_index")) == [], "a file with no fallback was refused"),
                       (mutated(set_in(("fallback_index", "points"), [[140, 4], [150, 4]])) == [], "calibration points that stay level were refused"),
                       (mutated(set_in(("models", "alpha", "note"), "a note")) == [], "a note was refused"),
                       (mutated(set_in(("models", "alpha", "epoch"), "unknown")) == [], "an epoch said unknown was refused"),
                       (mutated(drop("models", "alpha", "epoch")) == [], "an entry with no epoch was refused"),
                       (mutated(set_in(("models", "alpha", "epoch"), {key: ["a"] for key in EPOCH_KEYS})) == [], "the five benchmark files were refused"),
                       (mutated(drop("routers", "pro", "intelligence_floor", "candidates")) == [], "a floor with no candidates was refused"),
                       (mutated(set_in(("routers", "pro", "intelligence_floor", "candidates"), [{"entry": "alpha"}, {"entry": "sierra", "level": "low"}])) == [],
                        "candidates that are anchors were refused")))

    # The file itself: unreadable, or not YAML, says so; a good one is read.
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "contracts.yaml")
        missing = offline_contract_problems(CONTRACT_TEMPLATE, path)
        Path(path).write_text("routers: [unclosed\n", encoding="utf-8")
        broken = offline_contract_problems(CONTRACT_TEMPLATE, path)
        Path(path).write_bytes(b"\xff\xfe")
        binary = offline_contract_problems(CONTRACT_TEMPLATE, path)
        Path(path).write_text(yaml.safe_dump(contract_document()), encoding="utf-8")
        good = offline_contract_problems(CONTRACT_TEMPLATE, path)
        unreadable_template = offline_contract_problems("model_list: [unclosed\n", path)
        judged("a contracts file that cannot be read, or is not YAML, is a problem of its own, and a good one passes",
               first_wrong((len(missing) == 1 and "cannot be read (FileNotFoundError)" in missing[0], "missing: %r" % missing),
                           (len(broken) == 1 and "cannot be read" in broken[0], "broken: %r" % broken),
                           (len(binary) == 1 and "cannot be read" in binary[0], "binary: %r" % binary),
                           (good == [], "good: %r" % good),
                           (unreadable_template == [], "a template that cannot be read is another rule's to say")))

        # The summary: the section from the command line, end to end, on a template and a contracts file.
        config = os.path.join(directory, "config.yaml.j2")
        Path(config).write_text(CONTRACT_TEMPLATE, encoding="utf-8")
        summary = os.path.join(directory, "summary.md")
        listing = answers_listing(CONTRACT_TEMPLATE)

        def run(arguments, environment=RANKING_KEYS, version=5.0):
            page = ranking_page(*contract_records())
            page["intelligence_index_version"] = version
            out = io.StringIO()
            Path(summary).unlink(missing_ok=True)
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                try:
                    status = main(arguments, opener=canned_opener(dict(listing, rankings=page), []),
                                  environment=environment)
                except SystemExit as error:
                    status = error.code
            return status, out.getvalue(), Path(summary).read_text(encoding="utf-8") if os.path.exists(summary) else ""

        online = ["--online", "--config", config, "--summary", summary, "--contracts", path]
        status, out, body = run(online)
        section = body.split("## Contrats par routeur")[1].split("\n## ")[0] if "## Contrats par routeur" in body else ""
        judged("with the ranking read, the summary carries a section of contracts: a table per router, the two orders, the floors side by side and what the mapping does not cover, and nothing else changes",
               first_wrong(
                   (status == 0 and "Aucune dérive." in body, "the section changed the status or the drift: %d" % status),
                   ("### `pro`" in section and "### `flash-lite`" in section and "### `code-agent`" in section, "a router has no table"),
                   ("Plancher 20 (Alpha (Low)), un niveau de plus tant qu'il rapporte au moins 0.2 points d'indice par seconde de plus, classé par l'indice d'intelligence, "
                    "le délai départageant deux membres à moins de 2 points d'écart." in section, "pro's contract is not said"),
                   ("Plancher 8 (India), un niveau de plus tant qu'il rapporte au moins 1.5 points d'indice par seconde de plus, classé par l'indice d'intelligence moins 1.5 points par seconde de délai moyen avant le premier jeton de la réponse, le plus grand en tête ; un membre qui a un délai et pas d'indice vient après ceux qui ont les deux, le plus rapide d'abord ; un membre qui est le même modèle chez le même fournisseur qu'un membre de `pro`, donc sur le même quota, passe après tous les autres, dans le même ordre." in section,
                    "flash-lite's criterion is not said"),
                   ("Plancher introuvable (Alpha code (Epoch, position de code) : archive d'Epoch AI non lue), aucun membre n'est jugé sous le plancher, "
                    "un niveau de plus tant qu'il rapporte au moins 0.2 points d'indice par seconde de plus, classé par la position de code "
                    "(source : Epoch AI selftest source, non lue (HTTP 404)) ; Artificial Analysis n'a pas d'indice de code, l'indice "
                    "d'intelligence en tient lieu à titre provisoire, le délai départageant deux membres à moins de 2 points d'écart." in section,
                    "code's ranking is not said as a stand-in, nor its floor as one nothing read"),
                   ("Dérivé de `code` : mêmes plancher (introuvable (Alpha code (Epoch, position de code) : archive d'Epoch AI non lue), "
                    "aucun membre n'est jugé sous le plancher), taux d'échange (0.2 points par seconde) et classement, et les modèles sans "
                    "appels d'outils en sont exclus." in section, "the derived router is not said"),
                   ("| `alpha` | Alpha (Medium) | medium | 30.0 | 12.0 | 100.0 | xhigh (indice 50.0, 60.0 s) | conforme |" in section,
                    "alpha's row is wrong: %s" % section[:1500]),
                   ("| `india` | India | sans niveau | 8.0 | 2.0 | 100.0 | niveau unique (indice 8.0, 2.0 s) | "
                    "sous le plancher (8.0 contre 20) : dernier recours |" in section, "india's row is wrong"),
                   ("| `juliet` (dernier recours) | Juliet | inconnu | — | 50.0 | 100.0 | aucun niveau n'a d'indice | "
                    "conforme (dernier recours) |" in section, "juliet's row is wrong"),
                   ("| `foxtrot` (dernier recours) | — | — | — | — | — | — | sans enregistrement |" in section, "an entry with no record has no row"),
                   ("| `november` | — | — | — | — | — | — | sans appels d'outils |" in section, "a member without tools has no row"),
                   ("| `quebec` | Quebec | sans niveau | 30.0 | — | 100.0 | niveau unique (indice 30.0) | "
                    "conforme ; appels d'outils inconnus |" in section, "quebec's row in code-agent is wrong"),
                   ("| `quebec` | Quebec | sans niveau | 30.0 | — | 100.0 | niveau unique (indice 30.0) | "
                    "inclassable : pas de délai |" in section, "quebec's row in flash-lite is wrong"),
                   ("| `bravo` | Bravo" in section and "sans niveau" in section, "a level that does not apply is not said"),
                   ("Ordre actuel : `bravo` > `kilo` > `lima` > `hotel` > `golf` > `mike` > `papa` > `romeo`." in section, "the current order is missing"),
                   ("Ordre des contrats : `lima` > `papa` > `bravo` > `kilo` > `mike` > `romeo`." in section, "the contracts' order is missing"),
                   ("Ordre des contrats : `alpha` > `india` > `juliet` > `foxtrot`." in section, "pro's order is missing"),
                   ("| 5 (Sierra) | `alpha`, `india` | `juliet`, `foxtrot` |" in section
                    and "| 20 (Alpha (Low)) (proposé) | `alpha` | `india`, `juliet`, `foxtrot` |" in section
                    and "| 40 (Alpha (High)) | — | `alpha`, `india`, `juliet`, `foxtrot` |" in section, "the floors are not played side by side"),
                   (section.count("Effet de chaque plancher :") == 2, "a table of floors for a contract that proposes one floor"),
                   ("La cascade de `code-agent` n'est **pas** la cascade de `code` sans les membres sans outils, dans le même ordre." in section
                    and "- dans `code-agent` mais pas dans `code` : `echo`, `quebec`" in section
                    and "- sans appels d'outils déclarés, pourtant dans `code-agent` : `november`" in section
                    and "- avec appels d'outils, dans `code` mais pas dans `code-agent` : `sierra`" in section
                    and "- l'ordre des membres communs n'est pas celui de `code`" in section
                    and "- appels d'outils inconnus (ni exigés ni refusés, à vérifier) : `oscar`" in section,
                    "the derivation is not reported: %s" % section[-1800:]),
                   ("Entrées sans correspondance (à ajouter au fichier des contrats) :\n\n- `hotel`\n" in section, "hotel is not listed unmapped"),
                   ("- `golf` : `golf-gone`" in section, "the stale mapping is not listed"),
                   ("- `delta` appelé à `medium`, classé à : low, high" in section, "the uncovered level is not listed"),
                   ("**C'est un rapport**" in section and "**provisoires**" in section, "the report is not said to be one, or provisional, in bold"),
                   ("provisoires" in section and "comprimée" in section and "n'est retiré d'aucune cascade" in section
                    and "Aucun délai ne rend un membre inéligible" in section,
                    "the provisional status, the compressed scale, the advisory status or the absence of a time bound is not said"),
                   ("restent où ils sont, signalés inclassables, tant que l'indice de repli (Epoch selftest) n'est pas lu." in section,
                    "the fallback is not said"),
                   ("<https://artificialanalysis.ai/>" in section, "the source is not named"),
                   ("version" not in section.split("### `pro`")[0], "a version warning without a version change")))
        judged("what a record's name carries into the summary is cut to plain words",
               first_wrong((hostile_lines(body) is None, str(hostile_lines(body))),
                           ("@bob" not in body and "<img" not in body, "markup reached the summary")))
        judged("the contracts are read from the file's text, once, and the same run's exit status is the one the drift gives",
               first_wrong((run(["--online", "--config", config, "--contracts", path])[0] == status, "the status moved")))

        # The ranking at another version of the index warns that the floors are on the other one.
        warned = run(online, version=6.0)[2]
        judged("an index that is not the version the floors were written for is said before any row",
               first_wrong(("L'indice d'intelligence est maintenant en version 6, les planchers sont écrits pour la version 5"
                            in warned.split("### `pro`")[0], "the version change is not said"),
                           ("**L'indice d'intelligence est maintenant en version 6" in warned and "à revoir avant de se fier à une ligne.**" in warned,
                            "the version change is not in bold"),
                           ("version 6" not in body, "a version change was said where there is none")))

        # No key, another template, a file that is wrong and a computation that fails: the run is the same.
        status_none, _, body_none = run(online, environment=SELFTEST_KEYS)
        status_other, _, body_other = run(["--online", "--config", config, "--summary", summary])
        judged("without the ranking, or with another template and no contracts of its own, no section is written and the status is the same",
               first_wrong(("## Contrats par routeur" not in body_none, "a section without the ranking"),
                           ("## Contrats par routeur" not in body_other, "the repository's contracts were read against another template"),
                           (status_none == status and status_other == status, "the status moved")))
        broken_document = contract_document()
        del broken_document["routers"]["pro"]["level_gain"]["reason"]
        Path(path).write_text(yaml.safe_dump(broken_document), encoding="utf-8")
        status_bad, _, body_bad = run(online)
        judged("a contracts file with a structural problem says so in the summary, computes nothing, and changes neither the status nor the rest",
               first_wrong(("n'a pas la forme attendue" in body_bad and '"level_gain", has no "reason"' in body_bad, "the problem is not said"),
                           ("### `pro`" not in body_bad, "a table was written from a file that is wrong"),
                           (status_bad == status and "Aucune dérive." in body_bad, "the status or the drift moved")))
        Path(path).write_text(yaml.safe_dump(contract_document()), encoding="utf-8")
        real = vars(drift)["contracts_report"]

        def exploding(*arguments):
            raise RuntimeError("selftest: the computation failed with SECRET")

        vars(drift)["contracts_report"] = exploding
        try:
            status_boom, _, body_boom = run(online)
        finally:
            vars(drift)["contracts_report"] = real
        judged("a computation that fails says the kind of the error and nothing of its message, and never fails the run",
               first_wrong(("Le calcul a échoué (`RuntimeError`)" in body_boom, "the failure is not said"),
                           ("SECRET" not in body_boom, "the message of the error reached the summary"),
                           (status_boom == status and "Aucune dérive." in body_boom, "the status moved")))

        # A deleted entry leaves its row: reported as stale in the summary and as a notice in the plain run,
        # and neither fails.
        stale_document = contract_document()
        stale_document["models"]["zulu"] = contract_mapping("zulu", "n/a")
        stale_document["routers"]["code"]["last_resort"]["members"] = ["zulu"]
        Path(path).write_text(yaml.safe_dump(stale_document), encoding="utf-8")
        status_stale, _, body_stale = run(online)
        status_notice, out_notice, _ = run(["--config", config, "--contracts", path])
        absent = [("models", "zulu"), ("code", "zulu")]
        judged("an entry deleted from the template leaves a stale row: the report lists it, the plain run says so and stays green, the status does not move",
               first_wrong(
                   (absent_names(stale_document, template) == absent, "absent: %r" % absent_names(stale_document, template)),
                   (contracts_report(template, contract_ranking(), stale_document)["absent"] == absent, "the report does not hold them"),
                   ("Correspondances sans entrée (l'entrée n'est plus au modèle, la ligne est à retirer du fichier des contrats) :\n\n"
                    "- `zulu` (correspondance)\n- `zulu` (dernier recours de `code`)\n" in body_stale, "the summary does not list them"),
                   (status_stale == status and "Aucune dérive." in body_stale, "the status moved"),
                   (status_notice == 0 and 'Router contracts: "zulu" (mapping) is no entry of the template any more: a stale mapping, '
                    "its row is to be removed from contracts.yaml." in out_notice
                    and 'Router contracts: "zulu" (last resort of code) is no entry' in out_notice, "the notice is missing: %s" % out_notice),
                   (offline_contract_problems(CONTRACT_TEMPLATE, path) == [], "a stale row is a problem"),
                   ("Correspondances sans entrée" not in body, "a stale section where there is none")))
        Path(path).write_text(yaml.safe_dump(dict(broken_document, models=dict(
            broken_document["models"], zulu=contract_mapping("zulu", "n/a")))), encoding="utf-8")
        judged("a file with a problem prints no notice of stale rows",
               first_wrong((offline_contract_notices(CONTRACT_TEMPLATE, path) == [], "a notice for a file that is wrong"),
                           (offline_contract_notices("model_list: [unclosed\n", path) == [], "a notice for a template that cannot be read")))
        Path(path).write_text("status: provisional\nstatus: validated\n", encoding="utf-8")
        twice = offline_contract_problems(CONTRACT_TEMPLATE, path)
        status_twice, out_twice, _ = run(["--config", config, "--contracts", path])
        judged("a key written twice is a problem of the file, not a value silently replaced",
               first_wrong((len(twice) == 1 and "cannot be read (ConstructorError)" in twice[0], "twice: %r" % twice),
                           (status_twice == 1, "the plain run passed a file with a key written twice")))

        # The plain run: the contracts file is read against the template it is given.
        plain = ["--config", config, "--contracts", path]
        Path(path).write_text(yaml.safe_dump(contract_document()), encoding="utf-8")
        status_plain, out_plain, _ = run(plain)
        Path(path).write_text(yaml.safe_dump(broken_document), encoding="utf-8")
        status_wrong, out_wrong, _ = run(plain)
        status_alone, out_alone, _ = run(["--config", config])
        judged("the plain run fails only on the structure of the contracts, and reads none for a template that is not the repository's",
               first_wrong((status_plain == 0 and "Router contracts: contracts.yaml holds a contract for each router" in out_plain,
                            "a good file was refused: %s" % out_plain),
                           (status_wrong == 1 and "Router contracts: 1 problem(s) in contracts.yaml." in out_wrong
                            and '"level_gain", has no "reason"' in out_wrong, "a wrong file passed: %s" % out_wrong),
                           (status_alone == 0 and "Router contracts" not in out_alone, "contracts were read for another template: %s" % out_alone)))
    judged("the repository's own contracts file passes against the repository's template",
           first_wrong((offline_contract_problems(CONFIG.read_text(encoding="utf-8"), CONTRACTS) == [],
                        "%r" % offline_contract_problems(CONFIG.read_text(encoding="utf-8"), CONTRACTS))))
    return failures


# Code quality from Epoch AI's archive, played on made-up members only: archives built in memory, whose
# members carry the allowed names and invented model versions, and no figure of the real data.
EPOCH_TEMPLATE = """\
model_list:
""" + "".join("""  - model_name: %s
    litellm_params:
      model: groq/vendor/%s-model
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

""" % (name, name) for name in ("p", "q", "r", "s", "t", "u", "v", "w", "y", "z")) + """\
router_settings:
  fallbacks:
    - code: [p, q, r, s, t, u, v, z]
    - code-agent: [p, q, s, t, y]
  model_group_alias:
    "code": "p"
    "code-agent": "p"
"""

# The scores of the made-up archive, by benchmark file, and the positions they give (one more than the number
# of models that did strictly better, over the number of models of the file, as a percentage): DeepSWE has ten
# models, the position of y is 10 and of x3 50, of q and r 60 (a tie) and of p 80; SWE-bench has five (s 20, p
# 60, q 80); CursorBench has four (q 75); Terminal-Bench has four (s 50); ALE-Bench has ten (v 20, r 40, x3 50,
# p 60, q 70). "x1" to "x5" are models no entry lists, which are there to give the files the size they have.
EPOCH_SCORES = {
    "deepswe_external": {"p_high": 0.5, "q_high": 0.6, "r_high": 0.6, "v_high": 0.9, "y_high": 0.99,
                         "x1": 0.95, "x2": 0.8, "x3": 0.7, "x4": 0.4, "x5": 0.3},
    "swe_bench_verified": {"s_high": 0.9, "p_high": 0.7, "q_high": 0.5, "x1": 0.8, "x2": 0.1},
    "cursorbench_external": {"q_high": 0.3, "x1": 0.9, "x2": 0.6, "x3": 0.2},
    "terminalbench_external": {"s_high": 0.8, "x1": 0.9, "x2": 0.5, "x3": 0.1},
    "ale_bench_external": {"v_high": 1500, "r_high": 1200, "p_high": 1000, "p_low": 900, "q_high": 900,
                           "x1": 1600, "x2": 1400, "x3": 1100, "x4": 800, "x5": 700},
}
# Made-up capabilities indexes, by display name.
EPOCH_ECI = {"Pee Model": 145.0, "Que Model": 165.0, "Floor Model": 155.0, "Low Model": 135.0, "High Model": 175.0}
EPOCH_IDS = {
    "p": {"deepswe_external": ["p_high"], "swe_bench_verified": ["p_high"], "ale_bench_external": ["p_low", "p_high"]},
    "q": {"deepswe_external": ["q_high"], "swe_bench_verified": ["q_high"], "ale_bench_external": ["q_high"],
          "cursorbench_external": ["q_high"]},
    "r": {"deepswe_external": ["r_high"], "ale_bench_external": ["r_high"]},
    "s": {"swe_bench_verified": ["s_high"], "terminalbench_external": ["s_high"]},
    "t": "unknown",
    "u": {"deepswe_external": ["u_nowhere"]},
    "v": {"deepswe_external": ["v_high"], "ale_bench_external": ["v_high"]},
    "y": {"deepswe_external": ["y_high"]},
}
# The floor of "code" in the made-up archive: the model x3, at 50 in both files that hold it.
EPOCH_FLOOR = code_anchor("Floor Model", deepswe_external=["x3"], ale_bench_external=["x3"])


def epoch_csv(column, scores, extra=""):
    """A benchmark file as Epoch AI writes them: the model version first, other columns around the score."""
    return ("Model version,Release date,%s,Notes\n" % column
            + "".join("%s,2026-01-01,%s,\n" % item for item in scores.items()) + extra)


def epoch_zip(members):
    """An archive in memory: {member name: text or bytes}."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in members.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def eci_csv(scores, extra=""):
    """The capabilities index as Epoch AI writes it: the model, its display name and the index first."""
    return ("Model,Display name,eci,eci_ci_low,date\n"
            + "".join("%s,%s,%s,0,2026-01-01\n" % (name, name, score) for name, score in scores.items()) + extra)


def epoch_members(scores=None, extra=None, eci=None):
    """The members of the archive: the five benchmark files for "scores" (EPOCH_SCORES by default), the
    capabilities index for "eci" (EPOCH_ECI by default), plus "extra" members."""
    scores = EPOCH_SCORES if scores is None else scores
    members = {epoch_member_name(key): epoch_csv(column, scores.get(key, {})) for key, _, column in EPOCH_FILES}
    members[EPOCH_ECI_MEMBER] = eci_csv(EPOCH_ECI if eci is None else eci)
    return dict(members, **(extra or {}))


def epoch_read(content, **limits):
    """read_epoch on an opener that serves "content" (bytes, or an exception to raise) for the archive's
    address and nothing else, and the calls it made: (state, calls). "limits" patch the caps meanwhile."""
    calls = []

    def opener(url, headers, limit=None):
        calls.append((url, dict(headers), limit))
        if isinstance(content, Exception):
            raise content
        return content

    saved = {name: vars(drift)[name] for name in limits}
    vars(drift).update(limits)
    try:
        return read_epoch(opener, "2026-01-02"), calls
    finally:
        vars(drift).update(saved)


def epoch_archive(scores=None, eci=None):
    """The state of an archive that was read, built from "scores" and "eci" without a zip: what
    read_epoch gives."""
    scores = EPOCH_SCORES if scores is None else scores
    return {"status": "read", "date": "2026-01-02", "skipped": {}, "eci": dict(EPOCH_ECI if eci is None else eci),
            "files": {key: {"scores": dict(found), "rows": len(found), "bad": 0} for key, found in scores.items()}}


def epoch_document():
    """The contracts of "code" and of "code-agent" over the cascades of EPOCH_TEMPLATE: a floor at the code
    position of EPOCH_FLOOR (and two other anchors to compare), z exempt from it, the made-up model versions
    of EPOCH_IDS, and a conversion that gives 70 at an index of 10 and 14 from an index of 20 up."""
    document = {"routers": {"code": contract_router(
                    EPOCH_FLOOR, 0.2, criterion="code_quality", last_resort=("z",),
                    candidates=(EPOCH_FLOOR, code_anchor("Pee Code", deepswe_external=["p_high"], swe_bench_verified=["p_high"]),
                                code_anchor("Vee Code", deepswe_external=["v_high"], ale_bench_external=["v_high"]))),
                            "code-agent": {"derives_from": "code", "requires": ["tools"], "reason": "selftest"}},
                "models": {name: contract_mapping(name, "n/a") for name in "pqrstuvwyz"},
                "code_fallback": {"source": "Epoch selftest code", "status": "read", "flag": "estimated", "method": "selftest",
                                  "uncertainty": "selftest", "points": [[0, 100], [10, 70], [20, 14]]},
                "status": "provisional", "index_version": 5}
    for name, ids in EPOCH_IDS.items():
        document["models"][name]["epoch"] = ids
    return document


def epoch_ranking():
    """What Artificial Analysis says of the made-up models: (intelligence, seconds to the first answer token)."""
    return contract_ranking([
        timed_model("p", "Pee", 30, 8), timed_model("q", "Que", 30, 4), timed_model("r", "Are", 25, 6),
        timed_model("s", "Ess", 20, 3), timed_model("t", "Tee", 15, 2), timed_model("u", "You", 12, 5),
        timed_model("v", "Vee", 5, 1), timed_model("w", "Double", 10, 9), timed_model("y", "Why", 14, 1),
        timed_model("z", "Zed", 50, 1)])


def contracts_runner(directory, document, template_text=CONTRACT_TEMPLATE):
    """A template and a contracts file written into "directory", and (run, config, path, summary): run(arguments,
    served, environment, opener) is the command line on them, with the ranking of contract_records() read and
    "served" as the archive of Epoch AI (nothing served is a 404), and gives (status, output, the summary written,
    the requests made for the archive)."""
    config, path, summary = (os.path.join(directory, name) for name in ("config.yaml.j2", "contracts.yaml", "summary.md"))
    Path(config).write_text(template_text, encoding="utf-8")
    Path(path).write_text(yaml.safe_dump(document), encoding="utf-8")
    listing = answers_listing(template_text)
    page = ranking_page(*contract_records())
    page["intelligence_index_version"] = 5.0

    def run(arguments, served=None, environment=RANKING_KEYS, opener=None):
        calls, out = [], io.StringIO()
        Path(summary).unlink(missing_ok=True)
        answers = dict(listing, rankings=page, **({} if served is None else {"epoch": served}))
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            status = main(arguments, opener=opener or canned_opener(answers, calls), environment=environment)
        return (status, out.getvalue(), Path(summary).read_text(encoding="utf-8") if os.path.exists(summary) else "",
                [url for url, _ in calls if url == EPOCH_URL])

    return run, config, path, summary


def run_epoch_cases():
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    # Reading the archive: from bytes in memory, by the exact names of five members, never extracted.
    good, calls = epoch_read(epoch_zip(epoch_members(dict(
        EPOCH_SCORES, terminalbench_external={"s_high": 0.4}), {"unrelated.csv": "a,b\n1,2\n"})))
    judged("a good archive is read: five files, a score a version, and the request is keyless, capped and says who asks",
           first_wrong(
               (good["status"] == "read" and good["date"] == "2026-01-02" and good["skipped"] == {}, "state: %r" % good),
               (sorted(good["files"]) == sorted(EPOCH_KEYS), "files: %r" % sorted(good["files"])),
               (good["files"]["deepswe_external"]["scores"] == EPOCH_SCORES["deepswe_external"], "scores were not kept"),
               (good["files"]["ale_bench_external"]["rows"] == 10 and good["files"]["ale_bench_external"]["bad"] == 0, "rows counted"),
               (len(calls) == 1 and calls[0][0] == EPOCH_URL and calls[0][2] == EPOCH_MAX_ARCHIVE, "calls: %r" % calls),
               (set(calls[0][1]) == {"User-Agent", "Accept"}, "the request carries more than it should: %r" % sorted(calls[0][1]))))
    best, _ = epoch_read(epoch_zip(epoch_members({"terminalbench_external": {}}, {
        "terminalbench_external.csv": "Model version,Agent,Accuracy mean\nm1,a,0.4\nm1,b,0.9\nm1,c,0.5\nm2,a,0.1\n"})))
    judged("a model version listed once per agent keeps its best score",
           first_wrong((best["files"]["terminalbench_external"]["scores"] == {"m1": 0.9, "m2": 0.1}, "%r" % best["files"]),
                       (best["files"]["terminalbench_external"]["rows"] == 4, "four rows were read")))
    absent, _ = epoch_read(epoch_zip({name: text for name, text in epoch_members().items()
                                      if name != "swe_bench_verified.csv"}))
    judged("a member the archive lacks is skipped and said, the others are read",
           first_wrong((absent["status"] == "read" and sorted(absent["files"]) == sorted(set(EPOCH_KEYS) - {"swe_bench_verified"}),
                        "files: %r" % sorted(absent["files"])),
                       (absent["skipped"] == {"swe_bench_verified": "absent from the archive"}, "skipped: %r" % absent["skipped"])))
    alone, _ = epoch_read(epoch_zip({"deepswe_external.csv": epoch_csv("Pass@1", EPOCH_SCORES["deepswe_external"])}))
    judged("an archive with one benchmark file only is read as that one, and says it lacks the four others and the capabilities index",
           first_wrong((alone["status"] == "read" and sorted(alone["files"]) == ["deepswe_external"], "files: %r" % sorted(alone["files"])),
                       (sorted(alone["skipped"]) == sorted((set(EPOCH_KEYS) - {"deepswe_external"}) | {EPOCH_ECI_KEY}), "skipped: %r" % alone["skipped"])))
    big, _ = epoch_read(epoch_zip(epoch_members(None, {"deepswe_external.csv": epoch_csv("Pass@1", EPOCH_SCORES["deepswe_external"], "x,1,0.1,\n" * 80)})),
                        EPOCH_MAX_MEMBER=300)
    judged("a member larger than the cap is skipped without being read, and the others are read",
           first_wrong((big["status"] == "read" and "deepswe_external" not in big["files"], "files: %r" % sorted(big["files"])),
                       (big["skipped"] == {"deepswe_external": "larger than 300 bytes"}, "skipped: %r" % big["skipped"]),
                       ("swe_bench_verified" in big["files"], "a small member was refused with the big one")))
    # Each of these would read as any of the five files, were its name taken for one of theirs.
    wide = ("Model version,Display name," + ",".join(column for _, _, column in EPOCH_FILES) + ",eci\n"
            "x,x,1,1,1,1,1,1\n")
    hostile = {"webdev_arena_external.csv": wide, "sub/deepswe_external.csv": wide, "../deepswe_external.csv": wide,
               "deepswe_external.csv/": "", "README.md": wide, "epoch_capabilities_index/edi_scores.csv": wide,
               "x/epoch_capabilities_index/eci_scores.csv": wide, "eci_scores.csv": wide, "model_metadata.csv": wide}
    outside, _ = epoch_read(epoch_zip(hostile))
    judged("members outside the allow-list are never read: another arena, a path, a directory, and nothing is extracted",
           first_wrong((outside["status"] == "error" and outside["error"] == "no benchmark file of the archive holds a usable row",
                        "read: %r" % outside),
                       (not os.path.exists("sub") and not os.path.exists("deepswe_external.csv"), "a member was extracted")))
    mixed, _ = epoch_read(epoch_zip(dict(epoch_members(None, {
        "deepswe_external.csv": ("Model version,Pass@1\n,0.5\nno-score,\nword,abc\nnan-one,nan\ninf-one,inf\nneg,-1e999\n"
                                 "short\ngood,0.25\ngood,0.5\n  spaced  ,0.75\n" + "l" * 201 + ",0.9\n\"open,0.1\n"),
        "swe_bench_verified.csv": "Model version,mean_score\nonly,\x00,\n",
        "cursorbench_external.csv": "Model version,Other\nm,0.5\n",
        "terminalbench_external.csv": b"\xff\xfe\x00\x01\x02",
        "ale_bench_external.csv": "Model version,Performance\n"}))))
    judged("bad rows are tolerated and counted: no version, no score, a score that is no finite number, a ragged row, a version too long; a file with the wrong columns, no rows or no text is skipped",
           first_wrong((mixed["status"] == "read" and sorted(mixed["files"]) == ["deepswe_external"], "files: %r" % sorted(mixed["files"])),
                       (mixed["files"]["deepswe_external"]["scores"] == {"good": 0.5, "spaced": 0.75}, "scores: %r" % mixed["files"]["deepswe_external"]["scores"]),
                       (mixed["files"]["deepswe_external"]["rows"] == 3 and mixed["files"]["deepswe_external"]["bad"] >= 6, "rows: %r" % mixed["files"]["deepswe_external"]),
                       (mixed["skipped"]["cursorbench_external"] == "it has not the columns expected", "%r" % mixed["skipped"]),
                       (mixed["skipped"]["terminalbench_external"].startswith("it "), "%r" % mixed["skipped"]),
                       (mixed["skipped"]["ale_bench_external"] == "it has no usable row", "%r" % mixed["skipped"]),
                       (mixed["skipped"]["swe_bench_verified"] == "it has no usable row", "%r" % mixed["skipped"])))
    judged("an archive with no usable row anywhere is not read",
           first_wrong((epoch_read(epoch_zip(epoch_members({}, None, {})))[0]["error"] == "no benchmark file of the archive holds a usable row", "empty members")))

    # What does not read at all: size, shape, status, network, and a failure of the reader itself.
    bulky, _ = epoch_read(b"x" * 300, EPOCH_MAX_ARCHIVE=100)
    leaky = urllib.error.HTTPError(EPOCH_URL, 403, "SECRET reason", None, io.BytesIO(b"SECRET body"))
    failed = (("an answer larger than the cap", bulky, "the archive is larger than 100 bytes"),
              ("an answer that is no archive", epoch_read(b"<html>not a zip</html>")[0], "the answer is not a zip archive"),
              ("an empty answer", epoch_read(b"")[0], "the answer is not a zip archive"),
              ("an HTTP status", epoch_read(leaky)[0], "HTTP 403"),
              ("a redirect", epoch_read(urllib.error.HTTPError(EPOCH_URL, 302, "Found", None, io.BytesIO(b"")))[0], "HTTP 302"),
              ("a network failure", epoch_read(urllib.error.URLError("no route"))[0], "network error: no route"),
              ("a timeout", epoch_read(TimeoutError())[0], "network error: TimeoutError"),
              ("a reader that crashes", epoch_read(RuntimeError("SECRET crash"))[0], "failed: RuntimeError"))
    judged("an archive that cannot be read says the kind of failure and nothing of the body, the reason phrase or the message",
           first_wrong(*[(state["status"] == "error" and state["error"] == text and "files" not in state, "%s: %r" % (purpose, state))
                         for purpose, state, text in failed],
                       ("SECRET" not in repr([state for _, state, _ in failed]), "a secret reached the state")))

    # The position of a score in a file: smaller is better, and models with one score share one position.
    scores_ten = EPOCH_SCORES["deepswe_external"]
    judged("the position of a score is one more than the number of models of the file that did strictly better, over the number of models of the file, as a percentage, and models with the same score share it",
           first_wrong((epoch_position(0.99, scores_ten) == 10, "the best of ten is not at a tenth"),
                       (epoch_position(0.3, scores_ten) == 100, "the last of ten is not at the end"),
                       (epoch_position(0.6, scores_ten) == 60 and epoch_position(0.7, scores_ten) == 50, "a tie shares its best place"),
                       (epoch_position(0.5, scores_ten) == 80, "the place after a tie of two skips both"),
                       (epoch_position(5, {"a": 5, "b": 5, "c": 5, "d": 5}) == 25, "all equal"),
                       (epoch_position(7, {"a": 7}) == 100, "a file of one model"),
                       (epoch_position(0.25, {"a": 0.1, "b": 0.3, "c": 0.2, "d": 0.4}) == 75, "a score no model has, between two"),
                       (epoch_position(0.1, {"a": 0.1, "b": 0.3}) == 100, "the last of two"),
                       (epoch_position(0.3, {"a": 0.1, "b": 0.3}) == 50, "the first of two")))
    archive = epoch_archive()
    mappings = epoch_document()["models"]

    def quality_of(name, given=archive):
        return member_quality(mappings[name], given)

    judged("the positions of an entry are those of the best of the versions it lists in each file, and its code position is their median",
           first_wrong((quality_of("p")["positions"] == {"deepswe_external": 80, "swe_bench_verified": 60, "ale_bench_external": 60}
                        and quality_of("p")["position"] == 60 and quality_of("p")["why"] is None, "p: %r" % quality_of("p")),
                       (quality_of("q")["positions"] == {"deepswe_external": 60, "swe_bench_verified": 80, "cursorbench_external": 75,
                                                         "ale_bench_external": 70} and quality_of("q")["position"] == 72.5,
                        "q, whose four positions have a median that is the middle of the two: %r" % quality_of("q")),
                       (quality_of("r")["position"] == 50 and quality_of("s")["position"] == 35 and quality_of("v")["position"] == 25,
                        "r, s, v: %r %r %r" % (quality_of("r")["position"], quality_of("s")["position"], quality_of("v")["position"]))))
    judged("a model listed under several versions in one file counts by the best of them, and a version the file lacks counts for nothing",
           first_wrong((quality_of("p")["positions"]["ale_bench_external"] == 60, "p_low, at 70, was taken for its best"),
                       (member_quality(dict(mappings["p"], epoch={"deepswe_external": ["nowhere", "p_high"], "swe_bench_verified": ["p_high"]}), archive)["positions"]
                        == {"deepswe_external": 80, "swe_bench_verified": 60}, "a version the file lacks changed the position"),
                       (member_quality(dict(mappings["p"], epoch={"deepswe_external": ["p_high"], "swe_bench_verified": ["nowhere"]}), archive)["why"] == "few_files",
                        "a file where none of the versions is counted")))
    judged("a code position needs two files at least, and a member that has none says why: no version listed, none found, or too few files",
           first_wrong((quality_of("y")["positions"] == {"deepswe_external": 10} and quality_of("y")["position"] is None
                        and quality_of("y")["why"] == "few_files", "y, in one file: %r" % quality_of("y")),
                       (quality_of("t")["position"] is None and quality_of("t")["why"] == "no_ids", "t: %r" % quality_of("t")),
                       (quality_of("u")["position"] is None and quality_of("u")["why"] == "no_scores" and quality_of("u")["positions"] == {},
                        "u: %r" % quality_of("u")),
                       (quality_of("z")["why"] == "no_ids" and member_quality(None, archive)["why"] == "no_ids", "a member with no epoch, or no mapping"),
                       (member_quality(dict(mappings["p"], epoch={"webdev_arena_external": ["p_high"]}), archive)["positions"] == {},
                        "another arena was read"),
                       (member_quality(mappings["q"], epoch_archive({"deepswe_external": {"q_high": 0.1}}))["why"] == "few_files",
                        "a file the archive lacks was invented"),
                       (median_position({"a": 10, "b": 40}) == 25 and median_position({"a": 10}) is None and median_position({}) is None,
                        "the median of two, of one and of none")))
    judged("a router is ranked on code quality only on a router that says so and with the archive read, and a position is the member's alone: no pool",
           first_wrong((router_quality(["p", "q"], {"ranking": {"criterion": "intelligence"}}, mappings, archive) is None, "a router that is not on code"),
                       (router_quality(["p", "q"], {"ranking": {"criterion": "code_quality"}}, mappings, None) is None, "an archive that was not read"),
                       (router_quality(["p"], {"ranking": {"criterion": "code_quality"}}, mappings, archive)["p"]["position"] == 60, "a pool of one"),
                       (router_quality(["p", "q", "r"], {"ranking": {"criterion": "code_quality"}}, mappings, archive)["p"]
                        == router_quality(["p"], {"ranking": {"criterion": "code_quality"}}, mappings, archive)["p"], "a position depends on the pool")))

    # The conversion of the index into a code position: the line through the points, clamped beyond them.
    points = [(0.0, 100.0), (10.0, 70.0), (20.0, 14.0)]
    judged("an index is turned into a code position by the line through the declared points, and kept at the first and the last position beyond them",
           first_wrong((index_to_position(0, points) == 100 and index_to_position(10, points) == 70 and index_to_position(20, points) == 14, "a point is not itself"),
                       (index_to_position(5, points) == 85 and abs(index_to_position(15, points) - 42) < 1e-9, "inside a segment"),
                       (index_to_position(-3, points) == 100 and index_to_position(-0.001, points) == 100, "below the first point is the first position"),
                       (index_to_position(35, points) == 14 and index_to_position(20.001, points) == 14, "above the last point is the last position"),
                       (index_to_position(10.0001, points) < 70 and index_to_position(9.9999, points) > 70, "a point is not continuous")))
    judged("the points of the conversion are read from the contracts, and none where they are not well formed",
           first_wrong((code_points(epoch_document()) == points, "points: %r" % (code_points(epoch_document()),)),
                       (code_points({}) is None and code_points({"code_fallback": "x"}) is None, "no block"),
                       (code_points({"code_fallback": {"points": [[0, 90]]}}) is None, "one point"),
                       (code_points({"code_fallback": {"points": [[0, 90], [10, "5"]]}}) is None, "a point that is no number"),
                       (code_points({"code_fallback": {"points": [[0, 90], [10]]}}) is None, "a point that is no pair")))
    judged("a member's code figure is its measured position, else the one its index estimates and said so, else none",
           first_wrong((code_figure(quality_of("p"), 5, points) == (60, False), "a measured position was replaced by an estimate"),
                       (code_figure(quality_of("t"), 15, points) == (42, True), "t: %r" % (code_figure(quality_of("t"), 15, points),)),
                       (code_figure(quality_of("t"), None, points) == (None, False), "no index, no position"),
                       (code_figure(quality_of("t"), 15, None) == (None, False), "no conversion declared, no estimate"),
                       (code_figure(quality_of("y"), 12, points) == (index_to_position(12, points), True), "a member in one file is estimated")))

    # The anchor of a floor on the code scale: the versions it names, computed as a member's, and what it says when it cannot be read.
    def anchored(anchor, given=archive):
        return anchor_floor(anchor, {}, {}, {}, None, given)

    judged("a floor anchored on model versions of benchmark files has the code position those versions have, as a member's is computed, and says it is read in the archive of Epoch AI",
           first_wrong((anchored(EPOCH_FLOOR) == (50, "Floor Model (Epoch, position de code)"), "the floor: %r" % (anchored(EPOCH_FLOOR),)),
                       (anchored(code_anchor("Pee", deepswe_external=["p_high"], swe_bench_verified=["p_high"], ale_bench_external=["p_low", "p_high"]))[0] == 60,
                        "an anchor of three files with two versions in one"),
                       (anchored(code_anchor("Mix", deepswe_external=["nowhere", "x3"], ale_bench_external=["x3"]))[0] == 50, "a version the file lacks"),
                       (anchor_scale(EPOCH_FLOOR) == "code" and anchor_scale({"entry": "a"}) == "index" and anchor_scale({"epoch": "A"}) == "index",
                        "the scale of an anchor")))
    judged("a floor on model versions that cannot be read has no value and says why: the archive not read, versions in too few files, or in none",
           first_wrong((anchored(EPOCH_FLOOR, None) == (None, "Floor Model (Epoch, position de code) : archive d'Epoch AI non lue"), "unread: %r" % (anchored(EPOCH_FLOOR, None),)),
                       (anchored(code_anchor("One", deepswe_external=["x3"], ale_bench_external=["nowhere"])) == (
                           None, "One (Epoch, position de code) : trouvé dans moins de 2 benchmarks de l'archive"), "one file only"),
                       (anchored(code_anchor("None", deepswe_external=["nowhere"], ale_bench_external=["nowhere"]))[0] is None, "no version found"),
                       (anchored(code_anchor("Lacks", webdev_arena_external=["x3"], cursorbench_external=["x3"]))[0] is None, "another arena, and a file the archive lacks"),
                       (anchored(EPOCH_FLOOR, epoch_archive({"deepswe_external": EPOCH_SCORES["deepswe_external"]}))[0] is None,
                        "a file the archive lacks was invented")))

    # The order a router's contract gives: the members that have a position first, measured or estimated, smallest first.
    template, problems = read_template(EPOCH_TEMPLATE)
    if template is None or problems:
        print("selftest: BROKEN CASE (the template of the code quality) -- %r" % problems)
        return failures + 1
    document, ranking = epoch_document(), epoch_ranking()
    report = contracts_report(template, ranking, document, archive)
    code, code_order = contract_rows(report, "code")
    claude, claude_order = contract_rows(report, "code-agent")
    judged("code is ordered by code position: the members that have one, measured or estimated, smallest first, then the last resort and the members past the floor in the order of the cascade",
           first_wrong((code_order["proposed"] == ["v", "s", "t", "r", "p", "q", "u", "z"], "code: %r" % code_order["proposed"]),
                       (code_order["contract"]["intelligence_floor"]["value"] == 50 and code_order["contract"]["intelligence_floor"]["scale"] == "code",
                        "the floor: %r" % code_order["contract"]["intelligence_floor"]),
                       ([code[name]["code_position"] for name in "vstrpq"] == [25, 35, 42, 50, 60, 72.5], "positions: %r" % [code[name]["code_position"] for name in "vstrpq"]),
                       (code["z"]["last_resort"] and code["z"]["code_estimated"], "z"),
                       (code_order["current"] == ["p", "q", "r", "s", "t", "u", "v", "z"], "the current order moved")))
    judged("a member at the floor conforms, one past it is under the floor with its figures said, an estimated one is judged like a measured one and said estimated",
           first_wrong((code["r"]["kind"] == "conforming" and code["r"]["verdict"] == "conforme", "r, at the floor: %r" % code["r"]["verdict"]),
                       (code["p"]["verdict"] == "sous le plancher (60 % contre 50 %) : dernier recours" and code["q"]["kind"] == "below_floor",
                        "p: %r" % code["p"]["verdict"]),
                       (code["u"]["kind"] == "below_floor" and code["u"]["verdict"] == "sous le plancher (58.8 % estimé contre 50 %) : dernier recours",
                        "u, estimated and past the floor: %r" % code["u"]["verdict"]),
                       (code["t"]["kind"] == "conforming" and code["t"]["verdict"] == "conforme (estimé)" and code["t"]["code_estimated"],
                        "t, estimated and inside: %r" % code["t"]["verdict"]),
                       (code["v"]["verdict"] == "conforme" and not code["v"]["code_estimated"], "v is measured"),
                       (code["z"]["verdict"] == "conforme (dernier recours)", "z is exempt from the floor")))
    judged("an estimated member is placed between measured ones by its figure, and has no time of its own, where a measured one keeps the time of its record",
           first_wrong((code_order["proposed"].index("s") < code_order["proposed"].index("t") < code_order["proposed"].index("r"),
                        "t, estimated at 42, is not between s at 35 and r at 50"),
                       (code["t"]["first_answer"] is None and code["s"]["first_answer"] == 3, "t: %r s: %r" % (code["t"]["first_answer"], code["s"]["first_answer"]))))
    judged("code-agent is ranked as code is, on the positions of its own members: the same positions, the same floor, the order of the members they share",
           first_wrong((claude_order["proposed"] == ["s", "t", "y", "p", "q"], "code-agent: %r" % claude_order["proposed"]),
                       (claude["y"]["code_estimated"] and abs(claude["y"]["code_position"] - 47.6) < 1e-9 and claude["y"]["verdict"] == "conforme (estimé)",
                        "y, in one file, is estimated from its index: %r" % claude["y"]["code_position"]),
                       ([name for name in claude_order["proposed"] if name in code_order["proposed"]]
                        == [name for name in code_order["proposed"] if name in claude_order["proposed"]], "the order of the common members differs"),
                       (all(claude[name]["code_position"] == code[name]["code_position"] for name in "pqst"), "a member's position differs"),
                       (claude_order["contract"]["intelligence_floor"]["value"] == 50, "the floor")))
    judged("each floor the contract compares is played side by side on the code scale, named by the anchor, and the proposed one is marked",
           first_wrong(([effect["floor"] for effect in code_order["floors"]] == [50, 70, 25], "floors: %r" % [effect["floor"] for effect in code_order["floors"]]),
                       ([effect["text"] for effect in code_order["floors"]] == ["Floor Model (Epoch, position de code)", "Pee Code (Epoch, position de code)",
                                                                                 "Vee Code (Epoch, position de code)"], "texts"),
                       (code_order["floors"][1]["main"] == ["v", "s", "t", "r", "p", "u"] and code_order["floors"][1]["last"] == ["q", "z"],
                        "at 70, only q is past it, u being estimated at 58.8: %r" % code_order["floors"][1]),
                       (code_order["floors"][2]["main"] == ["v"] and code_order["floors"][2]["last"] == ["p", "q", "r", "s", "t", "u", "z"],
                        "at 25, only v is inside: %r" % code_order["floors"][2])))

    def order_rows(*members):
        return [{"name": name, "position": number, "kind": "conforming", "last_resort": False,
                 "intelligence": 9, "first_answer": seconds, "code_position": place, "code_estimated": estimated,
                 "record": {"intelligence": 9, "first_answer": seconds}, "quality": {"position": place}}
                for number, (name, place, seconds, estimated) in enumerate(members)]

    contract_ranking_block = {"criterion": "code_quality", "tie_margin_points": 2}
    judged("equal positions are ordered by time, a member with no time after the others, then by position in the cascade",
           first_wrong((contract_order(order_rows(("a", 20, 5, False), ("b", 20, 3, False), ("c", 20, None, False), ("d", 20, 3, False)), contract_ranking_block)
                        == ["b", "d", "a", "c"], "ties"),
                       (contract_order(order_rows(("a", 30, 1, False), ("b", 5, 9, False), ("c", 10, 9, False), ("d", 1.5, 9, False)), contract_ranking_block)
                        == ["d", "b", "c", "a"], "the smallest first, whatever the order of the cascade or the time"),
                       (contract_order(order_rows(("a", 1, 5, False)) + [dict(order_rows(("z", 0.5, 1, False))[0], last_resort=True)], contract_ranking_block)
                        == ["a", "z"], "the last resort stays at the tail whatever its position")))
    judged("positions less than the margin apart are taken as tied and ordered by time, an estimated one last among them, and a gap of the margin or more is no tie",
           first_wrong((contract_order(order_rows(("a", 20, 9, False), ("b", 21.5, 3, False), ("c", 23.5, 1, False)), contract_ranking_block)
                        == ["b", "a", "c"], "b is within 2 of a and faster, c is 3.5 from the start of the group"),
                       (contract_order(order_rows(("a", 20, 9, False), ("b", 22, 3, False)), contract_ranking_block) == ["a", "b"],
                        "a gap of exactly the margin is no tie"),
                       (contract_order(order_rows(("a", 20, 9, False), ("e", 19, None, True)), contract_ranking_block) == ["a", "e"],
                        "an estimated member within the margin has no time and goes after the measured one"),
                       (contract_order(order_rows(("a", 20, 9, False), ("e", 15, None, True)), contract_ranking_block) == ["e", "a"],
                        "an estimated member clear of the margin is ahead"),
                       (contract_order(order_rows(("e", 20, None, True), ("f", 20.5, None, True), ("a", 21, 9, False)), contract_ranking_block)
                        == ["a", "e", "f"], "two estimated members of one group keep the order of the cascade")))
    judged("a router with no code quality read is ordered as before, on the intelligence index alone",
           first_wrong((contract_order([dict(row, quality=None, intelligence=index) for row, index in zip(
               order_rows(("a", 1, 1, False), ("b", 9, 1, False)), (5, 30))], contract_ranking_block) == ["b", "a"],
                        "a member with a position was ranked on it without the archive"),
                       (contract_order([{key: value for key, value in row.items() if key != "quality"}
                                        for row in order_rows(("a", 1, 1, False), ("b", 9, 1, False))], contract_ranking_block) == ["a", "b"],
                        "rows with no quality at all, whose index is equal")))
    # A router that values time: what a member is worth for its time, and the members that share a quota last.
    def worth_rows(*members):
        """(name, intelligence, seconds, shared quota, last resort) -> rows as router_rows makes them."""
        return [{"name": name, "position": number, "kind": "conforming", "last_resort": resort, "shared_quota": shared,
                 "intelligence": index, "first_answer": seconds, "record": {"intelligence": index, "first_answer": seconds},
                 "worth": time_worth(index, seconds, 3)}
                for number, (name, index, seconds, shared, resort) in enumerate(members)]

    timed_ranking = {"criterion": "intelligence_for_time"}
    judged("a member is worth its index less the rate times its time, and one with no index or no time has no worth",
           first_wrong((time_worth(26.9, 7.62, 3) == 26.9 - 3 * 7.62, "the worth of Gemini 4 Hydrogen at Low"),
                       (time_worth(None, 5, 3) is None and time_worth(5, None, 3) is None, "a missing figure was given a worth"),
                       (time_worth(0, 2, 3) == -6, "an index of zero is a figure")))
    judged("a router that values time puts the greatest worth first, then the members with a time and no index by shortest time, the current order settling a tie",
           first_wrong((contract_order(worth_rows(("a", 6, 9, False, False), ("b", 20, 4, False, False), ("c", 10, 1, False, False),
                                                 ("d", 10, 1, False, False)), timed_ranking) == ["b", "c", "d", "a"],
                        "worth first (8, 7, 7, -21), c and d tied on 7 in the current order"),
                       (contract_order(worth_rows(("a", None, 3, False, False), ("b", None, 1, False, False), ("c", 4, 2, False, False),
                                                 ("d", None, 1, False, False)), timed_ranking) == ["c", "b", "d", "a"],
                        "no index: after those that have both, shortest time first, a tie in the current order"),
                       (contract_order(worth_rows(("a", 5, 9, False, False), ("b", None, 1, False, False)), timed_ranking) == ["a", "b"],
                        "a worth below zero still comes before a member with no index")))
    judged("the members that share a quota come after every member that has one of its own, in the same order, and the last resort closes the cascade",
           first_wrong((contract_order(worth_rows(("hydrogen", 27, 7, True, False), ("lite", 6, 3, False, False), ("flash", 22, 5, True, False),
                                                 ("bare", None, 1, False, False)), timed_ranking) == ["lite", "bare", "flash", "hydrogen"],
                        "the best worth of the router is last, behind a member with no index that has its own quota"),
                       (contract_order(worth_rows(("shared", 27, 7, True, False), ("paid", None, 1, False, True), ("lite", 6, 3, False, False)),
                                       timed_ranking) == ["lite", "shared", "paid"], "the last resort closes the cascade, after the shared members"),
                       (contract_order(worth_rows(("sa", None, 1, True, False), ("sb", 5, 9, True, False)), timed_ranking) == ["sb", "sa"],
                        "among the shared members, the same order")))
    drawing = {name: {"name": name, "model": model, "api_base": base}
               for name, model, base in (("hydrogen", "gemini/h", None), ("hydrogen-low", "gemini/h", None), ("lite", "gemini/l", None),
                                         ("twin", "openai/h", "https://one"), ("twin-two", "openai/h", "https://two"),
                                         ("nameless", None, None), ("pro-twin", "openai/h", "https://one"))}
    fallbacks = {("router_settings.fallbacks", "pro"): ["hydrogen", "pro-twin", "nameless", "missing"]}
    judged("a member shares a quota when it is the same model of the same provider as a member of a router the ranking names, whatever its name, and not otherwise",
           first_wrong((shared_quota_names(["hydrogen-low", "lite", "twin", "hydrogen"], {"shared_quota_with": ["pro"]}, fallbacks, drawing)
                        == {"hydrogen-low", "hydrogen", "twin"}, "same model and base: shared, another model: not"),
                       (shared_quota_names(["twin-two"], {"shared_quota_with": ["pro"]}, fallbacks, drawing) == frozenset(),
                        "the same model id at another address is another quota"),
                       (shared_quota_names(["hydrogen-low"], {}, fallbacks, drawing) == frozenset(), "a ranking that names no router shares nothing"),
                       (shared_quota_names(["nameless", "ghost"], {"shared_quota_with": ["pro"]}, fallbacks, drawing) == frozenset(),
                        "an entry with no model, or no entry, shares nothing"),
                       (shared_quota_names(["hydrogen"], {"shared_quota_with": ["flash"]}, fallbacks, drawing) == frozenset(),
                        "a router with no cascade shares nothing")))
    lite_document_shared = contract_document()
    lite_document_shared["routers"]["flash-lite"]["intelligence_floor"] = {"none": True, "reason": "selftest"}
    sharing = contracts_report(read_template(CONTRACT_TEMPLATE.replace("    - flash-lite: [kilo, india, bravo, lima, quebec]\n",
                                                                        "    - flash-lite: [kilo, india, bravo, lima, quebec, sierra]\n").replace(
        "groq/vendor/sierra-model", "groq/vendor/alpha-model"))[0], contract_ranking(), lite_document_shared)
    shared_rows, shared_order = contract_rows(sharing, "flash-lite")
    judged("the report finds the members that share a quota by itself in the template: india is pro's own entry and sierra is pro's alpha under another name, and both are said so and end the cascade",
           first_wrong((shared_rows["india"]["shared_quota"] and shared_rows["sierra"]["shared_quota"]
                        and not any(shared_rows[name]["shared_quota"] for name in ("kilo", "bravo", "lima", "quebec")),
                        "shared: %r" % [name for name, row in shared_rows.items() if row["shared_quota"]]),
                       (shared_order["proposed"] == ["bravo", "kilo", "lima", "india", "sierra"],
                        "the shared members come last, in the order of their worth: %r" % shared_order["proposed"]),
                       (shared_rows["india"]["verdict"] == "conforme ; quota partagé : en dernier", "said in the verdict: %r" % shared_rows["india"]["verdict"])))
    stand_in = contracts_report(template, ranking, document)
    failed_read = contracts_report(template, ranking, document, {"status": "error", "date": "2026-01-02", "error": "HTTP 404"})
    stand_code, stand_order = contract_rows(stand_in, "code")
    judged("without the archive, read or failed, code and code-agent keep the intelligence index as their order, with no quality on any row and a floor that is not found",
           first_wrong((stand_order["proposed"] == ["q", "p", "r", "s", "t", "u", "v", "z"], "code: %r" % stand_order["proposed"]),
                       (contract_rows(stand_in, "code-agent")[1]["proposed"] == ["q", "p", "s", "y", "t"],
                        "code-agent: %r" % contract_rows(stand_in, "code-agent")[1]["proposed"]),
                       (all(row["quality"] is None and row["code_position"] is None for row in stand_code.values()) and stand_order["quality"] is None,
                        "a quality without the archive"),
                       (stand_order["contract"]["intelligence_floor"]["value"] is None
                        and not any(row["kind"] == "below_floor" for row in stand_code.values()), "a floor read without the archive"),
                       ([entry["proposed"] for entry in failed_read["routers"]] == [entry["proposed"] for entry in stand_in["routers"]], "a failed read moved an order"),
                       (stand_in["epoch"] == {"status": "unread"} and failed_read["epoch"] == {"status": "error", "date": "2026-01-02", "error": "HTTP 404"},
                        "states: %r %r" % (stand_in["epoch"], failed_read["epoch"])),
                       (report["epoch"]["status"] == "read" and report["epoch"]["date"] == "2026-01-02" and sorted(report["epoch"]["files"]) == sorted(EPOCH_KEYS),
                        "state of a read: %r" % report["epoch"])))
    other_routers = contracts_report(template, ranking, document, archive)
    judged("a criterion other than code quality is not touched by the archive",
           first_wrong((contracts_report(read_template(CONTRACT_TEMPLATE)[0], contract_ranking(), contract_document(), archive)["routers"][0]["proposed"]
                        == contracts_report(read_template(CONTRACT_TEMPLATE)[0], contract_ranking(), contract_document())["routers"][0]["proposed"],
                        "pro moved"),
                       (all(entry["quality"] is None for entry in contracts_report(
                           read_template(CONTRACT_TEMPLATE)[0], contract_ranking(), contract_document(), archive)["routers"]
                            if entry["name"] in ("pro", "flash", "flash-lite")), "a router that is not on code quality got one"),
                       (other_routers["routers"][0]["quality"] is not None, "code got none")))
    no_conversion = dict(epoch_document())
    del no_conversion["code_fallback"]
    bare_code, bare_order = contract_rows(contracts_report(template, ranking, no_conversion, archive), "code")
    judged("without a conversion declared a member that has no code position is not placed, and a member with neither a position nor an index stays where it is, flagged",
           first_wrong((bare_order["proposed"] == ["v", "s", "r", "p", "q", "z"], "code: %r" % bare_order["proposed"]),
                       (bare_code["t"]["kind"] == "unrankable" and bare_code["t"]["verdict"] == "inclassable : pas de position de code", "t: %r" % bare_code["t"]["verdict"])))
    unindexed = contracts_report(template, contract_ranking([timed_model(name, name.upper(), None if name == "t" else index, 2)
                                                             for name, index in (("p", 30), ("q", 30), ("r", 25), ("s", 20), ("t", 15), ("u", 12),
                                                                                 ("v", 5), ("z", 50))]), epoch_document(), archive)
    unindexed_code, unindexed_order = contract_rows(unindexed, "code")
    judged("a member with neither a code position nor an index is unrankable and not placed, and the others are placed as they were",
           first_wrong((unindexed_code["t"]["kind"] == "unrankable" and unindexed_code["t"]["code_position"] is None
                        and unindexed_code["t"]["verdict"] == "inclassable : pas de position de code", "t: %r" % unindexed_code["t"]["verdict"]),
                       ("t" not in unindexed_order["proposed"] and unindexed_order["proposed"] == ["v", "s", "r", "p", "q", "u", "z"], "code: %r" % unindexed_order["proposed"])))

    # The margin of a floor: a member conforms while it is no more than the margin from the floor, on the worse side.
    margin_code = epoch_document()
    margin_code["routers"]["code"]["intelligence_floor"]["margin"] = 10
    margin_report = contracts_report(template, ranking, margin_code, archive)
    margin_rows, margin_order = contract_rows(margin_report, "code")
    judged("on the code scale a member is past the floor only when its position is over the floor plus the margin, and the margin is said with the floor",
           first_wrong((margin_rows["p"]["kind"] == "conforming" and margin_rows["p"]["verdict"] == "conforme", "p, at 60 for a floor of 50 and a margin of 10: %r" % margin_rows["p"]["verdict"]),
                       (margin_rows["q"]["kind"] == "below_floor" and margin_rows["q"]["verdict"] == "sous le plancher (72.5 % contre 50 %, marge 10) : dernier recours",
                        "q, at 72.5: %r" % margin_rows["q"]["verdict"]),
                       (margin_rows["u"]["kind"] == "conforming" and margin_rows["u"]["verdict"] == "conforme (estimé)",
                        "u, estimated at 58.8, inside the margin: %r" % margin_rows["u"]["verdict"]),
                       (margin_order["proposed"] == ["v", "s", "t", "r", "p", "u", "q", "z"], "code: %r" % margin_order["proposed"]),
                       (floor_text(margin_order["contract"]["intelligence_floor"]) == "50 % (Floor Model (Epoch, position de code)), marge 10", "the floor is said without its margin")))
    edge_code = epoch_document()
    edge_code["routers"]["code"]["intelligence_floor"]["margin"] = 9.9
    edge_rows, _ = contract_rows(contracts_report(template, ranking, edge_code, archive), "code")
    judged("a member exactly the margin from the floor conforms, and one just over is past it",
           first_wrong((margin_rows["p"]["kind"] == "conforming", "exactly at the margin is refused"),
                       (edge_rows["p"]["kind"] == "below_floor", "a hair over the margin is accepted"),
                       (contract_rows(contracts_report(template, ranking, epoch_document(), archive), "code")[0]["p"]["kind"] == "below_floor", "no margin")))

    # The summary.
    section = "\n".join(contracts_section({"contracts": report}))
    code_block = section.split("### `code`")[1].split("### `code-agent`")[0]
    claude_block = section.split("### `code-agent`")[1]
    judged("the summary says, for code and code-agent, the position of each member in each benchmark, its code position, the place it gives, which members are placed on an estimate, with the attribution and the day of the reading",
           first_wrong(
               ("Position de code, d'après Epoch AI, benchmark data, CC BY 4.0 (<https://epoch.ai/benchmarks>, archive lue le 2026-01-02)." in code_block
                and "Position de code, d'après Epoch AI, benchmark data, CC BY 4.0" in claude_block, "the attribution or the day is missing"),
               ("| Membre | DeepSWE | SWE-bench Verified | CursorBench | Terminal-Bench | ALE-Bench | Position de code | Place |" in code_block, "the table"),
               ("| `v` | 30 % | — | — | — | 20 % | 25 % | 1 |" in code_block and "| `s` | — | 20 % | — | 50 % | — | 35 % | 2 |" in code_block,
                "v and s: %s" % code_block[:3000]),
               ("| `t` | — | — | — | — | — | 42 % (estimé) | 3 |" in code_block, "t, estimated, in its place"),
               ("| `r` | 60 % | — | — | — | 40 % | 50 % | 4 |" in code_block, "r"),
               ("| `p` | 80 % | 60 % | — | — | 60 % | 60 % | sous le plancher |" in code_block
                and "| `q` | 60 % | 80 % | 75 % | — | 70 % | 72.5 % | sous le plancher |" in code_block, "p and q"),
               ("| `u` | — | — | — | — | — | 58.8 % (estimé) | sous le plancher |" in code_block, "u, estimated and under the floor"),
               ("| `z` | — | — | — | — | — | 14 % (estimé) | dernier recours |" in code_block, "z"),
               ("Sans position de code mesurée, placés sur une position estimée d'après leur indice d'intelligence : "
                "`t` (aucun identifiant Epoch connu), `u` (aucun score dans l'archive pour ses identifiants), `z` (aucun identifiant Epoch connu)." in code_block,
                "the estimated: %s" % code_block[-1500:]),
               ("| `y` | 10 % | — | — | — | — | 47.6 % (estimé) | 3 |" in claude_block
                and "`y` (moins de 2 benchmarks où il a un score)" in claude_block,
                "y, in one file: %s" % claude_block[:2500]),
               ("Ordre des contrats : `v` > `s` > `t` > `r` > `p` > `q` > `u` > `z`." in code_block, "the order"),
               ("WebDev Arena et toute arène de design ou d'interface ne sont pas lues." in code_block, "the exclusion is not said"),
               ("Plancher 50 % (Floor Model (Epoch, position de code)), un niveau de plus" in code_block
                and "Dérivé de `code` : mêmes plancher (50 % (Floor Model (Epoch, position de code)))" in claude_block, "the floor is not said as a position"),
               ("(source : Epoch AI selftest source, lue le 2026-01-02), la médiane des positions sur les benchmarks, la plus petite en tête, "
                "le délai départageant deux membres à moins de 2 points de position d'écart ; un membre qui n'en a pas reçoit une position estimée d'après son indice d'intelligence"
                in code_block, "the ranking is not said: %s" % code_block[:900]),
               ("| 50 % (Floor Model (Epoch, position de code)) (proposé) |" in code_block and "| 70 % (Pee Code (Epoch, position de code)) |" in code_block
                and "| 25 % (Vee Code (Epoch, position de code)) |" in code_block, "the floors side by side"),
               ("non lue" not in section, "an archive that was read is said not to be")))
    skipped = dict(archive, skipped={"swe_bench_verified": "absent from the archive"})
    skipped["files"] = {key: found for key, found in archive["files"].items() if key != "swe_bench_verified"}
    skipped_section = "\n".join(contracts_section({"contracts": contracts_report(template, ranking, document, skipped)}))
    judged("a file of the archive that was not read is said, and its figures are not used",
           first_wrong(("Fichiers de l'archive non lus : SWE-bench Verified (`absent from the archive`)." in skipped_section, "the skipped file is not said"),
                       ("| `s` | — | — | — | 50 % | — | " in skipped_section and "| `s` | — | 20 % |" not in skipped_section, "s was placed on a file that was not read")))
    unread_section = "\n".join(contracts_section({"contracts": stand_in}))
    failed_section = "\n".join(contracts_section({"contracts": failed_read}))
    judged("an archive that was not read leaves the stand-in, and the summary says that the source is not read: no quality block, no position, and a floor that is not found",
           first_wrong(("(source : Epoch AI selftest source, non lue) ; Artificial Analysis n'a pas d'indice de code, l'indice d'intelligence en tient lieu à titre provisoire"
                        in unread_section, "unread: %s" % unread_section[:500]),
                       ("(source : Epoch AI selftest source, non lue (HTTP 404)) ; Artificial Analysis n'a pas d'indice de code" in failed_section,
                        "failed: %s" % failed_section[:500]),
                       ("Position de code, d'après" not in unread_section and "Position de code, d'après" not in failed_section, "a quality block without the archive"),
                       ("Plancher introuvable (Floor Model (Epoch, position de code) : archive d'Epoch AI non lue), aucun membre n'est jugé sous le plancher" in unread_section,
                        "the floor that nothing read is not said"),
                       ("Ordre des contrats : `q` > `p` > `r` > `s` > `t` > `u` > `v` > `z`." in unread_section, "the order moved without the archive"),
                       ("CC BY" not in unread_section and "CC BY" not in failed_section, "an attribution for a source that was not read")))
    judged("what the archive carries into the summary is cut to plain words",
           first_wrong((hostile_lines("\n".join(contracts_section({"contracts": contracts_report(template, ranking, document, dict(
               archive, skipped={"deepswe_external": "@bob <img src=x> ::error:: `x`"}))}))) is None, "markup from a reason reached the summary")))
    hostile_document = epoch_document()
    hostile_document["routers"]["code"]["intelligence_floor"]["anchor"] = code_anchor(
        "@bob <img src=x> ::error:: `x`", deepswe_external=["x3"], ale_bench_external=["x3"])
    hostile_section = "\n".join(contracts_section({"contracts": contracts_report(template, ranking, hostile_document, archive)}))
    judged("the name of an anchor on the code scale is cut to plain words in the summary, and the floor is still read",
           first_wrong((hostile_lines(hostile_section) is None, str(hostile_lines(hostile_section))),
                       ("@bob" not in hostile_section and "<img" not in hostile_section, "markup from a name reached the summary"),
                       ("Plancher 50 % (" in hostile_section, "the floor was not read")))
    no_fallback_section = "\n".join(contracts_section({"contracts": contracts_report(template, ranking, no_conversion, archive)}))
    judged("a file that declares no conversion says that a member with no measured position is not placed",
           first_wrong(("Le fichier ne déclare aucune conversion de l'indice en position : un membre sans position de code mesurée n'est pas placé." in no_fallback_section,
                        "the absence of a conversion is not said"),
                       ("Inclassables, faute de position de code (mesurée, ou estimée d'après un indice d'intelligence), donc non placés : `t`, `u`."
                        in no_fallback_section.split("### `code-agent`")[0], "the unplaced are not listed: %s" % no_fallback_section[-1500:]),
                       ("| `t` | — | — | — | — | — | — | inclassable : pas de position de code |" in no_fallback_section.split("### `code-agent`")[0],
                        "the place of an unplaced member")))

    # The run: the archive is read by the online run that has the contracts, after the ranking, and by no other.
    with tempfile.TemporaryDirectory() as directory:
        run_document = contract_document()
        run_document["models"]["alpha"]["epoch"] = {key: ["alpha_medium"] for key in ("deepswe_external", "swe_bench_verified", "cursorbench_external")}
        run_document["models"]["oscar"]["epoch"] = {key: ["oscar_high"] for key in ("deepswe_external", "swe_bench_verified", "cursorbench_external")}
        run_document["routers"]["code"]["intelligence_floor"]["anchor"] = code_anchor(
            "Floor Model", deepswe_external=["floor_model"], swe_bench_verified=["floor_model"])
        run, config, path, summary = contracts_runner(directory, run_document)
        run_archive = epoch_zip(epoch_members({
            "deepswe_external": {"oscar_high": 0.8, "other": 0.6, "alpha_medium": 0.4, "floor_model": 0.3},
            "swe_bench_verified": {"alpha_medium": 0.9, "other": 0.7, "oscar_high": 0.5, "floor_model": 0.1},
            "cursorbench_external": {"alpha_medium": 0.9, "other": 0.5, "floor_model": 0.2, "oscar_high": 0.1}}))
        online = ["--online", "--config", config, "--summary", summary, "--contracts", path]
        status, out, body, asked = run(online, run_archive)
        status_none, out_none, body_none, asked_none = run(online)
        section = body.split("## Contrats par routeur")[1].split("\n## ")[0]
        none_section = body_none.split("## Contrats par routeur")[1].split("\n## ")[0]
        judged("the online run that has the contracts reads the archive once, and the summary orders code on it",
               first_wrong((asked == [EPOCH_URL], "asked: %r" % asked),
                           ("Plancher 100 % (Floor Model (Epoch, position de code)), un niveau de plus" in section, "the floor of code: %s" % section[:300]),
                           ("Ordre des contrats : `alpha` > `oscar` > `sierra`." in section, "the order of code: %s" % section[:200]),
                           ("(source : Epoch AI selftest source, lue le " in section and "Epoch AI, benchmark data, CC BY 4.0" in section, "the source"),
                           ("| `alpha` | 75 % | 25 % | 25 % | — | — | 25 % | 1 |" in section and "| `oscar` | 25 % | 75 % | 100 % | — | — | 75 % | 2 |" in section
                            and "| `sierra` | — | — | — | — | — | 80 % (estimé) | 3 |" in section, "the positions of the three: %s" % section),
                           ("epoch " in out and "read, 3 of the 5 benchmark file(s)" in out and "Epoch AI, benchmark data, CC BY 4.0" in out, "the log: %s" % out)))
        judged("an archive nobody serves is a read that failed: the summary and the log say so, the order is the stand-in's, and nothing else of the run moves",
               first_wrong((asked_none == [EPOCH_URL], "asked: %r" % asked_none),
                           ("Ordre des contrats : `oscar` > `alpha` > `sierra`." in none_section, "the stand-in order: %s" % none_section[:200]),
                           ("non lue (HTTP 404)" in none_section and "Position de code, d'après" not in none_section, "the failure is not said"),
                           ("Plancher introuvable (Floor Model (Epoch, position de code) : archive d'Epoch AI non lue)" in none_section, "the floor is not said unread"),
                           ("ERROR, not read: HTTP 404" in out_none, "the log: %s" % out_none),
                           (status_none == status and "Aucune dérive." in body_none and "Aucune dérive." in body, "the status or the drift moved"),
                           (body.split("## Contrats par routeur")[0] == body_none.split("## Contrats par routeur")[0], "the rest of the summary moved")))
        status_bad, _, body_bad, _ = run(online, b"not an archive")
        status_boom, _, body_boom, _ = run(online, RuntimeError("selftest: SECRET"))
        judged("an answer that is no archive, or a reader that fails, is a read that failed and never the run's failure",
               first_wrong(("non lue (the answer is not a zip archive)" in body_bad, "not an archive: %s" % body_bad[-600:]),
                           ("non lue (failed: RuntimeError)" in body_boom and "SECRET" not in body_boom, "a failing opener"),
                           (status_bad == status and status_boom == status, "the status moved")))
        status_off, _, body_off, asked_off = run(online, run_archive, environment=SELFTEST_KEYS)
        status_other, _, body_other, asked_other = run(["--online", "--config", config, "--summary", summary], run_archive)
        judged("the archive is read where the contracts are, even without the ranking, since a figure of Epoch AI alone makes "
               "a new model ready, and not with another template and no contracts, where there is no section to use it",
               first_wrong((asked_off == [EPOCH_URL] and asked_other == [], "asked: %r %r" % (asked_off, asked_other)),
                           ("## Contrats par routeur" not in body_off and "## Contrats par routeur" not in body_other, "a section without its inputs")))

        def refusing(url, headers, limit=None):
            raise AssertionError("the plain run reached the network: %s" % url)

        status_plain, out_plain, _, _ = run(["--config", config, "--contracts", path], opener=refusing)
        judged("the plain run stays offline with a floor on the code scale and no archive: it reads the contracts, never the archive, and passes",
               first_wrong((status_plain == 0 and "holds a contract for each router" in out_plain, "the plain run: %s" % out_plain)))
    judged("the repository's contracts name only benchmark files the reader reads",
           first_wrong((offline_contract_problems(CONFIG.read_text(encoding="utf-8"), CONTRACTS) == [], "a problem of the real file")))
    return failures


def run_eci_cases():
    """The capabilities index of Epoch AI: read from the same archive, converted to the scale of the
    intelligence index, and used for the floors that name a model of it and for the members the ranking
    has no figure for. Made-up archives and members only."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    # Reading: the member of the archive is found by its exact name, and its absence or its rows change nothing else.
    good, _ = epoch_read(epoch_zip(epoch_members()))
    judged("the capabilities index is read from its member of the same archive: a figure by display name, nothing else of that folder",
           first_wrong((good["status"] == "read" and good["eci"] == EPOCH_ECI and good["skipped"] == {}, "state: %r" % good),
                       (sorted(good["files"]) == sorted(EPOCH_KEYS), "the benchmark files moved")))
    missing, _ = epoch_read(epoch_zip({name: text for name, text in epoch_members().items() if name != EPOCH_ECI_MEMBER}))
    judged("a capabilities index that the archive lacks is skipped and said, and the benchmark files are read as before",
           first_wrong((missing["status"] == "read" and missing["eci"] == {}, "state: %r" % missing),
                       (missing["skipped"] == {EPOCH_ECI_KEY: "absent from the archive"}, "skipped: %r" % missing["skipped"]),
                       (sorted(missing["files"]) == sorted(EPOCH_KEYS), "the benchmark files were lost with it")))
    rough_rows = "x,,151,0,d\nx,Nobody,abc,0,d\nx,Nan,nan,0,d\nx,Inf,inf,0,d\nx,Blank,,0,d\nx,Short\nx,  Spaced  ,141,0,d\nx,Dup,145,0,d\n"
    rough, _ = epoch_read(epoch_zip(dict(epoch_members(None, None, {}), **{EPOCH_ECI_MEMBER: eci_csv({"Good": 150, "Dup": 140}, rough_rows)})))
    judged("bad rows of the capabilities index are tolerated: no name, no figure, a figure that is no finite number, a ragged row; a name listed twice keeps its best figure",
           first_wrong((rough["status"] == "read", "state: %r" % rough),
                       (rough["eci"] == {"Good": 150.0, "Spaced": 141.0, "Dup": 145.0}, "eci: %r" % rough["eci"]),
                       (EPOCH_ECI_KEY not in rough["skipped"], "skipped: %r" % rough["skipped"])))
    wrong, _ = epoch_read(epoch_zip(dict(epoch_members(), **{EPOCH_ECI_MEMBER: "Model,Name,score\nA,A,150\n"})))
    empty, _ = epoch_read(epoch_zip(dict(epoch_members(), **{EPOCH_ECI_MEMBER: "Model,Display name,eci\n"})))
    big, _ = epoch_read(epoch_zip(dict(epoch_members(), **{EPOCH_ECI_MEMBER: eci_csv({"Model %d" % number: 150 for number in range(80)})})),
                        EPOCH_MAX_MEMBER=800)
    judged("a capabilities index with the wrong columns, no row or more than the cap is skipped and said, and leaves everything else read",
           first_wrong((wrong["eci"] == {} and wrong["skipped"] == {EPOCH_ECI_KEY: "it has not the columns expected"}, "wrong: %r" % wrong["skipped"]),
                       (empty["eci"] == {} and empty["skipped"] == {EPOCH_ECI_KEY: "it has no usable row"}, "empty: %r" % empty["skipped"]),
                       (big["eci"] == {} and big["skipped"] == {EPOCH_ECI_KEY: "larger than 800 bytes"}, "big: %r" % big["skipped"]),
                       (all(state["status"] == "read" and sorted(state["files"]) == sorted(EPOCH_KEYS) for state in (wrong, empty, big)),
                        "a benchmark file was lost")))
    only, _ = epoch_read(epoch_zip({EPOCH_ECI_MEMBER: eci_csv(EPOCH_ECI)}))
    judged("an archive whose only usable member is the capabilities index is read, and one with nothing usable is not",
           first_wrong((only["status"] == "read" and only["files"] == {} and only["eci"] == EPOCH_ECI, "state: %r" % only),
                       (sorted(only["skipped"]) == sorted(EPOCH_KEYS), "skipped: %r" % only["skipped"]),
                       (epoch_read(epoch_zip({EPOCH_ECI_MEMBER: "Model,Name\n"}))[0]["status"] == "error", "nothing usable was read")))

    # The conversion: a line through the points, the slope of an end segment going on beyond it, never below 0.
    points = [(140.0, 4.0), (150.0, 20.0), (160.0, 20.0), (170.0, 50.0)]

    def converted(value, calibration=points):
        found = eci_to_index(value, calibration)
        return None if found is None else round(found, 9)

    judged("a capabilities index is turned into an index by the line through the points, the slope of the end segments going on beyond them, and never below 0",
           first_wrong((converted(140) == 4 and converted(150) == 20 and converted(160) == 20 and converted(170) == 50, "a point is not itself"),
                       (converted(145) == 12 and converted(165) == 35, "inside a sloping segment"),
                       (converted(155) == 20, "inside a flat segment"),
                       (converted(138) == 0.8 and converted(135) == 0 and converted(100) == 0, "below the first point: slope on, then 0"),
                       (converted(175) == 65 and converted(180) == 80, "above the last point: slope on"),
                       (converted(150.0001) > 20 - 1e-9, "a point is not continuous"),
                       (converted(150, [(140.0, 4.0), (150.0, 4.0)]) == 4 and converted(139, [(140.0, 4.0), (150.0, 4.0)]) == 4, "a flat line"),
                       (converted(150, [(140.0, 4.0)]) is None and converted(150, []) is None, "a calibration of fewer than two points converted")))
    scale = eci_scale(epoch_archive(), contract_document())
    judged("a scale needs the archive read, a capabilities index in it and the calibration of the contracts, and is none otherwise",
           first_wrong((scale is not None and scale["eci"] == EPOCH_ECI and scale["points"] == [tuple(map(float, point)) for point in contract_document()["fallback_index"]["points"]],
                        "scale: %r" % scale),
                       (eci_scale(None, contract_document()) is None, "an archive that was not read gave a scale"),
                       (eci_scale({"status": "error"}, contract_document()) is None, "a failed read gave a scale"),
                       (eci_scale(epoch_archive(eci={}), contract_document()) is None, "an empty index gave a scale"),
                       (eci_scale(epoch_archive(), {}) is None, "no calibration gave a scale"),
                       (eci_scale(epoch_archive(), {"fallback_index": {"points": [[140, 4]]}}) is None, "one point gave a scale"),
                       (eci_scale(epoch_archive(), {"fallback_index": {"points": [[140, "4"], [150, 5]]}}) is None, "a bad point gave a scale")))

    # Anchors and floors on the capabilities index, on the cascades of CONTRACT_TEMPLATE.
    template = read_template(CONTRACT_TEMPLATE)[0]
    ranking = contract_ranking()
    archive = epoch_archive({}, EPOCH_ECI)

    def eci_document():
        document = contract_document()
        document["routers"]["pro"]["intelligence_floor"] = {
            "anchor": {"epoch": "Floor Model"}, "reason": "selftest",
            "candidates": [{"epoch": "Floor Model"}, {"entry": "alpha", "level": "high"}, {"epoch": "Pee Model"}]}
        document["models"]["echo"]["eci"] = "Que Model"
        document["models"]["charlie"]["eci"] = "Floor Model"
        document["models"]["delta"]["eci"] = "Pee Model"
        document["models"]["alpha"]["eci"] = "High Model"
        document["models"]["juliet"]["eci"] = "Low Model"
        return document

    document = eci_document()
    report = contracts_report(template, ranking, document, archive)
    pro, pro_order = contract_rows(report, "pro")
    floor = pro_order["contract"]["intelligence_floor"]
    judged("an anchor that names a model of the capabilities index has its index converted, and said estimated; the candidates are read the same way",
           first_wrong((floor["value"] == 20 and floor["text"] == "Floor Model (Epoch, estimé)", "floor: %r %r" % (floor["value"], floor["text"])),
                       (floor["candidates"] == [20, 40, 12] and floor["candidate_texts"] == ["Floor Model (Epoch, estimé)", "Alpha (High)", "Pee Model (Epoch, estimé)"],
                        "candidates: %r %r" % (floor["candidates"], floor["candidate_texts"])),
                       ([effect["floor"] for effect in pro_order["floors"]] == [20, 40, 12], "floors side by side: %r" % pro_order["floors"])))

    def anchored(anchor, given=scale):
        return anchor_floor(anchor, document["models"], {}, {}, given)

    judged("an anchor on the capabilities index that cannot be read has no value and says why: the archive not read, the index empty, or the model not in it",
           first_wrong((anchored({"epoch": "Pee Model"}) == (12, "Pee Model (Epoch, estimé)"), "found: %r" % (anchored({"epoch": "Pee Model"}),)),
                       (anchored({"epoch": "Low Model"}) == (0, "Low Model (Epoch, estimé)"), "a figure converted to 0 is a floor of 0"),
                       (anchored({"epoch": "Nobody"}) == (None, "Nobody (Epoch, estimé) : absent de l'indice de capacités"), "%r" % (anchored({"epoch": "Nobody"}),)),
                       (anchored({"epoch": "Pee Model"}, None) == (None, "Pee Model (Epoch, estimé) : indice de capacités non lu"),
                        "%r" % (anchored({"epoch": "Pee Model"}, None),))))
    unread = contracts_report(template, ranking, document)
    unread_pro, unread_order = contract_rows(unread, "pro")
    unread_section = "\n".join(contracts_section({"contracts": unread}))
    judged("with the archive not read, an anchor on the capabilities index has no value, nothing is judged against it and the summary says introuvable and why, as for an entry that cannot be read",
           first_wrong((unread_order["contract"]["intelligence_floor"]["value"] is None, "a floor with a value"),
                       (unread_order["contract"]["intelligence_floor"]["candidates"] == [40], "the candidates that can be read are not compared: %r" % unread_order["contract"]["intelligence_floor"]["candidates"]),
                       (not any(row["kind"] == "below_floor" for row in unread_pro.values()), "a member was put under a floor that is not there"),
                       (unread_pro["echo"]["kind"] == "unrankable" and unread_pro["echo"]["verdict"] == "inclassable : pas d'indice"
                        and unread_pro["delta"]["kind"] == "unverified" and unread_pro["charlie"]["kind"] == "unverified",
                        "a member was placed on an estimate nobody read"),
                       ("Plancher introuvable (Floor Model (Epoch, estimé) : indice de capacités non lu), aucun membre n'est jugé sous le plancher" in unread_section,
                        "the floor is not said: %s" % unread_section[:900]),
                       ("n'est pas lu, l'archive étant non lue" in unread_section, "the index is not said unread"),
                       (unread_order["proposed"] == ["alpha", "india", "juliet", "foxtrot"], "pro: %r" % unread_order["proposed"])))

    # A member the ranking has no figure for at the level it is called at is placed on the estimate of its entry.
    judged("a member with no index at the level it is called at is placed on the estimate its capabilities index gives, a member the ranking has an index for never is, and the tail keeps its order",
           first_wrong((pro["echo"]["intelligence"] == 35 and pro["echo"]["estimated"] and pro["echo"]["kind"] == "conforming", "echo: %r" % pro["echo"]["verdict"]),
                       (pro["charlie"]["intelligence"] == 20 and pro["charlie"]["estimated"] and pro["charlie"]["kind"] == "conforming",
                        "charlie, unverified, at the floor exactly: %r" % pro["charlie"]["verdict"]),
                       (pro["delta"]["intelligence"] == 12 and pro["delta"]["kind"] == "below_floor", "delta, unverified, under the floor: %r" % pro["delta"]["verdict"]),
                       (pro["alpha"]["intelligence"] == 30 and not pro["alpha"]["estimated"] and pro["alpha"]["verdict"] == "conforme",
                        "alpha has an index at its level and was given its estimate: %r" % pro["alpha"]["verdict"]),
                       (pro["india"]["intelligence"] == 8 and not pro["india"]["estimated"] and pro["india"]["kind"] == "below_floor", "india"),
                       (pro["juliet"]["last_resort"] and pro["juliet"]["verdict"] == "conforme (dernier recours)", "a member of the last resort keeps its words"),
                       (pro_order["proposed"] == ["echo", "alpha", "charlie", "delta", "india", "juliet", "foxtrot"], "pro: %r" % pro_order["proposed"])))
    judged("the verdict of a member placed on an estimate says so, and so does a member under the floor on one",
           first_wrong((pro["echo"]["verdict"] == "conforme (estimé)", "echo: %r" % pro["echo"]["verdict"]),
                       (pro["delta"]["verdict"] == "sous le plancher (12.0 estimé contre 20) : dernier recours", "delta: %r" % pro["delta"]["verdict"]),
                       (pro["india"]["verdict"] == "sous le plancher (8.0 contre 20) : dernier recours", "india, whose figure is the ranking's: %r" % pro["india"]["verdict"])))
    lost = contracts_report(template, ranking, document, dict(archive, eci={}, skipped={EPOCH_ECI_KEY: "absent from the archive"}))
    judged("an archive read without its capabilities index gives no estimate and no floor on it, and says why in the summary",
           first_wrong((contract_rows(lost, "pro")[1]["contract"]["intelligence_floor"]["value"] is None, "a floor from nothing"),
                       (contract_rows(lost, "pro")[0]["echo"]["estimated"] is False and contract_rows(lost, "pro")[0]["echo"]["intelligence"] is None, "an estimate from nothing"),
                       ("n'est pas lu (absent from the archive)" in "\n".join(contracts_section({"contracts": lost})), "the missing member is not said"),
                       (lost["eci_stale"] == [], "a name was called stale before the index was read")))
    section = "\n".join(contracts_section({"contracts": report}))
    pro_block = section.split("### `pro`")[1].split("### `flash`")[0]
    judged("the summary says the capabilities index was read from the same archive, with the attribution and the day, shows each estimate as estimated and each floor with its anchor named, the candidates side by side",
           first_wrong(("Indice de capacités d'Epoch AI (ECI), lu le 2026-01-02 dans la même archive : Epoch AI, benchmark data, CC BY 4.0 (<https://epoch.ai/benchmarks>)." in section
                        and "tout chiffre ainsi obtenu est une **estimation**, marquée « estimé »" in section, "the capabilities index is not said: %s" % section[:1700]),
                       ("Plancher 20 (Floor Model (Epoch, estimé)), un niveau de plus tant qu'il rapporte au moins 0.2 points d'indice par seconde de plus, classé par l'indice d'intelligence"
                        in pro_block, "the floor is not said: %s" % pro_block[:500]),
                       ("| `echo` | Echo | sans niveau | 35.0 (estimé) |" in pro_block and "conforme (estimé) |" in pro_block, "the estimate is not in the table: %s" % pro_block),
                       ("| `delta` | Delta (High) | medium | 12.0 (estimé) |" in pro_block
                        and "sous le plancher (12.0 estimé contre 20) : dernier recours |" in pro_block, "delta"),
                       ("| `alpha` | Alpha (Medium) | medium | 30.0 | 12.0 |" in pro_block, "an index of the ranking was flagged"),
                       ("| 20 (Floor Model (Epoch, estimé)) (proposé) |" in pro_block and "| 40 (Alpha (High)) |" in pro_block
                        and "| 12 (Pee Model (Epoch, estimé)) |" in pro_block, "the floors side by side: %s" % pro_block[-900:]),
                       ("Ordre des contrats : `echo` > `alpha` > `charlie` > `delta` > `india` > `juliet` > `foxtrot`." in pro_block, "the order"),
                       ("n'est pas lu" not in section.split("### `pro`")[0], "the index is said unread though it was read")))

    # A name the contracts keep that the index no longer holds is information, and nothing before the index is read.
    thin = contracts_report(template, ranking, document, epoch_archive({}, {"Que Model": 165.0}))
    thin_section = "\n".join(contracts_section({"contracts": thin}))
    judged("a name the capabilities index no longer holds is listed as stale, in a mapping or in an anchor, once it was read, and is no failure",
           first_wrong((sorted(thin["eci_stale"]) == sorted([("charlie", "Floor Model"), ("delta", "Pee Model"), ("alpha", "High Model"),
                                                              ("juliet", "Low Model"), ("", "Floor Model"), ("", "Pee Model")]),
                        "stale: %r" % thin["eci_stale"]),
                       ("Noms absents de l'indice de capacités d'Epoch AI (le nom est à corriger dans le fichier des contrats) :\n\n- `" in thin_section
                        and "- `charlie` : `Floor Model`\n" in thin_section
                        and "- ancre d'un plancher : `Floor Model`\n" in thin_section, "the summary does not list them: %s" % thin_section[-1500:]),
                       (report["eci_stale"] == [] and unread["eci_stale"] == [], "a name was stale in an index that holds it, or before it was read"),
                       (contract_rows(thin, "pro")[0]["charlie"]["estimated"] is False, "a stale name gave an estimate")))

    # No floor.
    template_lite = read_template(CONTRACT_TEMPLATE.replace("    - flash-lite: [kilo, india, bravo, lima, quebec]\n",
                                                            "    - flash-lite: [kilo, india, bravo, lima, quebec, echo, sierra]\n"))[0]
    lite_document = contract_document()
    lite_document["routers"]["flash-lite"]["intelligence_floor"] = {"none": True, "reason": "selftest"}
    lite_document["models"]["echo"]["eci"] = "Que Model"
    with_floor = contracts_report(template_lite, ranking, contract_document(), archive)
    no_floor = contracts_report(template_lite, ranking, lite_document, archive)
    held, held_order = contract_rows(with_floor, "flash-lite")
    free, free_order = contract_rows(no_floor, "flash-lite")
    free_section = "\n".join(contracts_section({"contracts": no_floor}))
    judged("a router with no floor has every member that is not otherwise excluded conform, a member with no index included, and nothing goes under the floor",
           first_wrong((held["echo"]["kind"] == "unrankable" and held["sierra"]["kind"] == "below_floor", "with a floor: %r %r" % (held["echo"]["kind"], held["sierra"]["kind"])),
                       (held_order["proposed"] == ["bravo", "kilo", "lima", "india", "sierra"], "with a floor: %r" % held_order["proposed"]),
                       (free["echo"]["kind"] == "conforming" and free["echo"]["verdict"] == "conforme ; quota partagé : en dernier"
                        and not free["echo"]["estimated"], "echo, with no index, in a router that needs none, and in pro: %r" % free["echo"]["verdict"]),
                       (free["sierra"]["kind"] == "conforming", "sierra, under the old floor: %r" % free["sierra"]["verdict"]),
                       (not any(row["kind"] == "below_floor" for row in free.values()), "a member went under a floor that does not exist"),
                       (free["quebec"]["kind"] == "unrankable" and free["quebec"]["verdict"] == "inclassable : pas de délai", "a member with no time was placed"),
                       (free_order["proposed"] == ["bravo", "kilo", "sierra", "lima", "india", "echo"],
                        "worth for the time first (6, 4.5, -70, -75), then india (5) and echo (no index), both pro's entries and so last: %r" % free_order["proposed"]),
                       (free_order["contract"]["intelligence_floor"]["value"] is None and free_order["contract"]["intelligence_floor"]["candidates"] == []
                        and free_order["floors"] == [], "the floor has a value or candidates: %r" % free_order["floors"])))
    judged("the summary says that a router has no floor, in its sentence and not as a floor that could not be found",
           first_wrong(("Aucun plancher, un niveau de plus tant qu'il rapporte au moins 1.5 points d'indice par seconde de plus, classé par l'indice d'intelligence moins 1.5 points par seconde de délai moyen avant le premier jeton de la réponse, le plus grand en tête ; un membre qui a un délai et pas d'indice vient après ceux qui ont les deux, le plus rapide d'abord ; un membre qui est le même modèle chez le même fournisseur qu'un membre de `pro`, donc sur le même quota, passe après tous les autres, dans le même ordre." in free_section,
                        "the sentence: %s" % free_section[:3000]),
                       ("introuvable" not in free_section.split("### `flash-lite`")[1].split("### `code`")[0], "no floor was said not found"),
                       ("Effet de chaque plancher" not in free_section.split("### `flash-lite`")[1].split("### `code`")[0], "a table of floors for no floor")))
    lite_floored = contract_document()
    lite_floored["models"]["echo"]["eci"] = "Que Model"
    floored, _ = contract_rows(contracts_report(template_lite, ranking, lite_floored, archive), "flash-lite")
    judged("a router ordered by time takes no estimate from the capabilities index, with a floor or without: its time comes from the ranking",
           first_wrong((floored["echo"]["estimated"] is False and floored["echo"]["intelligence"] is None and floored["echo"]["kind"] == "unrankable",
                        "echo was estimated in flash-lite: %r" % floored["echo"]["verdict"]),
                       (free["echo"]["estimated"] is False and free["echo"]["intelligence"] is None, "echo was estimated with no floor")))

    # code-agent follows code, estimates included: members with no code position are placed on the one their index gives.
    floor_archive = epoch_archive({"deepswe_external": {"alpha_medium": 0.5, "f1": 0.9, "f2": 0.8, "f3": 0.1},
                                   "swe_bench_verified": {"alpha_medium": 0.5, "g1": 0.9, "g2": 0.1, "g3": 0.05}}, EPOCH_ECI)
    estimates = contracts_report(template, ranking, document, floor_archive)
    code, code_order = contract_rows(estimates, "code")
    claude, claude_order = contract_rows(estimates, "code-agent")
    judged("code-agent is ordered as code is on the estimates too: the same floor, the same figures, the same order for the members they share",
           first_wrong((code_order["proposed"] == ["oscar", "alpha", "delta", "sierra"], "code: %r" % code_order["proposed"]),
                       (claude_order["proposed"] == ["echo", "alpha", "quebec", "delta"], "code-agent: %r" % claude_order["proposed"]),
                       (claude["echo"]["code_estimated"] and claude["echo"]["code_position"] == 20 and claude["echo"]["verdict"] == "conforme (estimé)",
                        "echo, whose index is itself estimated from the capabilities index: %r" % claude["echo"]["verdict"]),
                       (claude["delta"]["verdict"] == "sous le plancher (66 % estimé contre 62.5 %) : dernier recours"
                        and code["delta"]["verdict"] == claude["delta"]["verdict"], "delta: %r" % claude["delta"]["verdict"]),
                       (code["alpha"]["code_estimated"] and code["alpha"]["code_position"] == 30 and code["alpha"]["quality"]["why"] == "few_files",
                        "alpha, in one file, is estimated from its index: %r" % code["alpha"]["code_position"]),
                       (claude["november"]["kind"] == "no_tools", "a member with no tools was placed on an estimate"),
                       (code["november"]["kind"] == "stale" and "november" not in code_order["proposed"], "a member with neither a position nor an index was placed"),
                       (code_order["contract"]["intelligence_floor"]["value"] == claude_order["contract"]["intelligence_floor"]["value"] == 62.5, "the floor"),
                       ([name for name in claude_order["proposed"] if name in code_order["proposed"]]
                        == [name for name in code_order["proposed"] if name in claude_order["proposed"]], "the order of the shared members differs")))
    judged("an archive that holds no benchmark file has no floor on the code scale to give and measures nobody, and the members are all placed on estimates",
           first_wrong((contract_rows(contracts_report(template, ranking, document, archive), "code")[1]["contract"]["intelligence_floor"]["value"] is None,
                        "a floor from nothing"),
                       (all(row["code_estimated"] for name, row in contract_rows(contracts_report(template, ranking, document, archive), "code")[0].items()
                            if row["code_position"] is not None), "a position measured from nothing")))

    # The margin of a floor on the index: a member conforms while its figure is no more than the margin under the floor.
    def margined(margin):
        margin_document = eci_document()
        margin_document["routers"]["pro"]["intelligence_floor"]["margin"] = margin
        return contracts_report(template, ranking, margin_document, archive)

    bounded, bounded_order = contract_rows(margined(8), "pro")
    short, _ = contract_rows(margined(7.9), "pro")
    wide, _ = contract_rows(margined(12), "pro")
    judged("a member whose figure is exactly the margin under the floor conforms, one a hair under it is below, and the verdict says the margin beside the floor",
           first_wrong((bounded["delta"]["kind"] == "conforming" and bounded["delta"]["verdict"] == "conforme (estimé)", "delta, estimated at 12 for a floor of 20 and a margin of 8: %r" % bounded["delta"]["verdict"]),
                       (short["delta"]["kind"] == "below_floor" and short["delta"]["verdict"] == "sous le plancher (12.0 estimé contre 20, marge 7.9) : dernier recours",
                        "delta with a margin of 7.9: %r" % short["delta"]["verdict"]),
                       (bounded["india"]["kind"] == "below_floor" and bounded["india"]["verdict"] == "sous le plancher (8.0 contre 20, marge 8) : dernier recours",
                        "india, at 8: %r" % bounded["india"]["verdict"]),
                       (wide["india"]["kind"] == "conforming" and wide["india"]["verdict"] == "conforme", "india, exactly 12 under with a margin of 12: %r" % wide["india"]["verdict"]),
                       (pro["india"]["verdict"] == "sous le plancher (8.0 contre 20) : dernier recours", "a floor with no margin says one")))
    judged("a margin moves who is in front and who goes to the last resort tier, the floors side by side keep their anchors, each judged with the margin of the floor",
           first_wrong((pro_order["floors"][0]["main"] == ["echo", "alpha", "charlie"] and pro_order["floors"][0]["last"] == ["delta", "india", "juliet", "foxtrot"],
                        "with no margin: %r" % pro_order["floors"][0]),
                       (bounded_order["floors"][0]["main"] == ["echo", "alpha", "charlie", "delta"] and bounded_order["floors"][0]["last"] == ["india", "juliet", "foxtrot"],
                        "delta, 8 under the floor, is in front with a margin of 8: %r" % bounded_order["floors"][0]),
                       ([effect["main"] for effect in bounded_order["floors"]] == [["echo", "alpha", "charlie", "delta"], ["echo"], ["echo", "alpha", "charlie", "delta", "india"]],
                        "every floor is judged with the margin: %r" % bounded_order["floors"]),
                       ([effect["text"] for effect in bounded_order["floors"]] == ["Floor Model (Epoch, estimé)", "Alpha (High)", "Pee Model (Epoch, estimé)"],
                        "the anchors are not named"),
                       (bounded_order["proposed"] == ["echo", "alpha", "charlie", "delta", "india", "juliet", "foxtrot"], "pro with a margin of 8: %r" % bounded_order["proposed"])))
    margin_section = "\n".join(contracts_section({"contracts": margined(8)}))
    margin_block = margin_section.split("### `pro`")[1].split("### `flash`")[0]
    judged("the summary says the margin wherever it says the floor: beside the floor of the router, in the verdicts and above the floors side by side, and nothing of it for a floor that has none",
           first_wrong(("Plancher 20 (Floor Model (Epoch, estimé)), marge 8, un niveau de plus tant qu'il rapporte au moins 0.2 points d'indice par seconde de plus" in margin_block,
                        "the floor: %s" % margin_block[:400]),
                       ("sous le plancher (8.0 contre 20, marge 8) : dernier recours |" in margin_block, "the verdict"),
                       ("Effet de chaque plancher, avec la marge de 8 :" in margin_block and "Effet de chaque plancher :" not in margin_block, "the table of floors"),
                       ("marge" not in section.split("### `pro`")[1].split("### `flash`")[0], "a margin was said for a floor that has none"),
                       ("Un membre sous le plancher passe au dernier recours, et la marge d'un plancher, quand il en a une, est tolérée" in margin_section,
                        "the margin is not explained")))

    # Structure.
    problems_template = read_template(CONTRACT_TEMPLATE)[0]

    def mutated(change):
        mutant = eci_document()
        change(mutant)
        return contracts_problems(mutant, problems_template)

    def set_in(path, value):
        def change(mutant):
            target = mutant
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
        return change

    def drop(*path):
        def change(mutant):
            target = mutant
            for key in path[:-1]:
                target = target[key]
            del target[path[-1]]
        return change

    floor_path = ("routers", "pro", "intelligence_floor")
    code_floor = ("routers", "code", "intelligence_floor")
    structural = (
        ("an anchor on the capabilities index", set_in(floor_path + ("anchor",), {"epoch": "Pee Model"}), None),
        ("a router with no floor", set_in(floor_path, {"none": True, "reason": "x"}), None),
        ("a router with no floor and an anchor", set_in(floor_path, {"none": True, "reason": "x", "anchor": {"epoch": "Pee Model"}}), 'says "none" and so names no "anchor" and no "candidates"'),
        ("a router with no floor and candidates", set_in(floor_path, {"none": True, "reason": "x", "candidates": []}), 'says "none" and so names no "anchor" and no "candidates"'),
        ("a router with no floor and no reason", set_in(floor_path, {"none": True}), '"intelligence_floor", has no "reason"'),
        ("a no-floor that is false", set_in(floor_path, {"none": False, "reason": "x"}), 'has a "none" that is not true'),
        ("a no-floor that is a word", set_in(floor_path, {"none": "yes", "reason": "x"}), 'has a "none" that is not true'),
        ("an anchor naming an entry and a model", set_in(floor_path + ("anchor",), {"entry": "alpha", "epoch": "Pee Model"}), 'names more than one of "entry", "epoch" and "code_epoch": exactly one'),
        ("an anchor with a blank model", set_in(floor_path + ("anchor",), {"epoch": " "}), 'has an "epoch" that is no model name'),
        ("an anchor with a model that is no text", set_in(floor_path + ("anchor",), {"epoch": 5}), 'has an "epoch" that is no model name'),
        ("an anchor on a model with a level", set_in(floor_path + ("anchor",), {"epoch": "Pee Model", "level": "low"}), 'names an "epoch" model, which has no "level"'),
        ("an anchor naming nothing", set_in(floor_path + ("anchor",), {"level": "low"}), 'must be a mapping that names an "entry", an "epoch" model or a "code_epoch"'),
        ("a candidate naming a model that is no text", set_in(floor_path + ("candidates",), [{"epoch": ["x"]}]), 'candidate 1 has an "epoch" that is no model name'),
        ("a mapping with an eci that is blank", set_in(("models", "echo", "eci"), " "), 'has an "eci" that is no model name of the capabilities index'),
        ("a mapping with an eci that is no text", set_in(("models", "echo", "eci"), 150), 'has an "eci" that is no model name of the capabilities index'),
        ("the capabilities index used with no calibration", drop("fallback_index"), 'declares no "fallback_index" calibration'),
        ("a calibration of one point", set_in(("fallback_index", "points"), [[140, 4]]), 'must list its calibration "points" as pairs of numbers, two at least'),
        ("a margin on an index floor", set_in(floor_path + ("margin",), 2), None),
        ("a margin of zero", set_in(floor_path + ("margin",), 0), None),
        ("a margin that is a fraction", set_in(floor_path + ("margin",), 0.5), None),
        ("a margin that is a word", set_in(floor_path + ("margin",), "2"), 'has a "margin" that is not a number from 0 up'),
        ("a margin that is a boolean", set_in(floor_path + ("margin",), True), 'has a "margin" that is not a number from 0 up'),
        ("a margin below zero", set_in(floor_path + ("margin",), -1), 'has a "margin" that is not a number from 0 up'),
        ("a margin that is nothing", set_in(floor_path + ("margin",), None), 'has a "margin" that is not a number from 0 up'),
        ("a margin on a router with no floor", set_in(floor_path, {"none": True, "reason": "x", "margin": 1}), 'says "none" and so has no "margin"'),
        ("a floor on the code scale", set_in(code_floor + ("anchor",), code_anchor("A", deepswe_external=["a"], swe_bench_verified=["a"])), None),
        ("a floor on the code scale with five files", set_in(code_floor + ("anchor",), code_anchor("A", **{key: ["a"] for key in EPOCH_KEYS})), None),
        ("a code floor with a margin", set_in(code_floor + ("margin",), 5), None),
        ("code candidates that are anchors on the code scale", set_in(code_floor + ("candidates",), [code_anchor("A", deepswe_external=["a"], swe_bench_verified=["b", "c"])]), None),
        ("a code anchor with no name", set_in(code_floor + ("anchor",), {"code_epoch": {"deepswe_external": ["a"], "swe_bench_verified": ["a"]}}),
         'names a "code_epoch" with no "name" to show'),
        ("a code anchor with a name of blanks", set_in(code_floor + ("anchor",), code_anchor(" ", deepswe_external=["a"], swe_bench_verified=["a"])),
         'names a "code_epoch" with no "name" to show'),
        ("a code anchor with a name that is no text", set_in(code_floor + ("anchor",), code_anchor(5, deepswe_external=["a"], swe_bench_verified=["a"])),
         'names a "code_epoch" with no "name" to show'),
        ("a code anchor on one file", set_in(code_floor + ("anchor",), code_anchor("A", deepswe_external=["a"])),
         'has a "code_epoch" that is not 2 benchmark files at least and their model versions'),
        ("a code anchor on no file", set_in(code_floor + ("anchor",), code_anchor("A")),
         'has a "code_epoch" that is not 2 benchmark files at least and their model versions'),
        ("a code anchor that is a list", set_in(code_floor + ("anchor",), {"name": "A", "code_epoch": ["a", "b"]}),
         'has a "code_epoch" that is not 2 benchmark files at least and their model versions'),
        ("a code anchor with versions that are no list", set_in(code_floor + ("anchor",), code_anchor("A", deepswe_external="a", swe_bench_verified=["a"])),
         'has a "code_epoch" that is not 2 benchmark files at least and their model versions'),
        ("a code anchor with an empty list of versions", set_in(code_floor + ("anchor",), code_anchor("A", deepswe_external=[], swe_bench_verified=["a"])),
         'has a "code_epoch" that is not 2 benchmark files at least and their model versions'),
        ("a code anchor with a version of blanks", set_in(code_floor + ("anchor",), code_anchor("A", deepswe_external=[" "], swe_bench_verified=["a"])),
         'has a "code_epoch" that is not 2 benchmark files at least and their model versions'),
        ("a code anchor with a version that is no text", set_in(code_floor + ("anchor",), code_anchor("A", deepswe_external=["a", 3], swe_bench_verified=["a"])),
         'has a "code_epoch" that is not 2 benchmark files at least and their model versions'),
        ("a code anchor on an arena of web interfaces", set_in(code_floor + ("anchor",), code_anchor("A", deepswe_external=["a"], webdev_arena_external=["a"])),
         'has a "code_epoch" on a benchmark file that is not read: only deepswe_external, swe_bench_verified'),
        ("a code anchor with a level", set_in(code_floor + ("anchor",), dict(code_anchor("A", deepswe_external=["a"], swe_bench_verified=["a"]), level="low")),
         'names a "code_epoch", which has no "level"'),
        ("a code anchor that names an entry too", set_in(code_floor + ("anchor",), dict(code_anchor("A", deepswe_external=["a"], swe_bench_verified=["a"]), entry="alpha")),
         'names more than one of "entry", "epoch" and "code_epoch": exactly one'),
        ("a code anchor that names a model of the index too", set_in(code_floor + ("anchor",), dict(code_anchor("A", deepswe_external=["a"], swe_bench_verified=["a"]), epoch="Pee Model")),
         'names more than one of "entry", "epoch" and "code_epoch": exactly one'),
        ("a bad code anchor among the candidates", set_in(code_floor + ("candidates",), [code_anchor("A", deepswe_external=["a"])]),
         'candidate 1 has a "code_epoch" that is not 2 benchmark files at least'),
        ("a router ranked on code with an anchor on the index", set_in(code_floor + ("anchor",), {"entry": "alpha"}),
         'must be on one scale, the code scale ("code_epoch" anchors) for a router ranked on "code_quality"'),
        ("a router ranked on code with a candidate on the index", set_in(code_floor + ("candidates",), [{"entry": "alpha"}]),
         'must be on one scale'),
        ("a router ranked on code with a floor on the capabilities index", set_in(code_floor + ("anchor",), {"epoch": "Pee Model"}),
         'must be on one scale'),
        ("a router that is not ranked on code with an anchor on the code scale", set_in(floor_path + ("anchor",), code_anchor("A", deepswe_external=["a"], swe_bench_verified=["a"])),
         'must be on one scale, the code scale ("code_epoch" anchors) for a router ranked on "code_quality" and the intelligence index for any other'),
        ("a router that is not ranked on code with a candidate on the code scale", set_in(floor_path + ("candidates",), [code_anchor("A", deepswe_external=["a"], swe_bench_verified=["a"])]),
         'must be on one scale'),
        ("a floor of the code scale that mixes with another", set_in(code_floor + ("candidates",), [code_anchor("A", deepswe_external=["a"], swe_bench_verified=["a"]), {"epoch": "Pee Model"}]),
         'must be on one scale'),
        ("a conversion of the code position", set_in(("code_fallback", "points"), [[0, 90], [10, 90], [30, 20]]), None),
        ("a conversion declared by no file", drop("code_fallback"), None),
        ("a conversion that is no mapping", set_in(("code_fallback",), "estimate"), '"code_fallback" is not a mapping'),
        ("a conversion with no source", drop("code_fallback", "source"), '"code_fallback" has no "source", in words'),
        ("a conversion with no status", set_in(("code_fallback", "status"), " "), '"code_fallback" has no "status", in words'),
        ("a conversion with no method", drop("code_fallback", "method"), '"code_fallback" has no "method", in words'),
        ("a conversion with no uncertainty", drop("code_fallback", "uncertainty"), '"code_fallback" has no "uncertainty", in words'),
        ("a conversion with no points", drop("code_fallback", "points"), '"code_fallback" must list its calibration "points" as pairs of numbers, two at least'),
        ("a conversion with one point", set_in(("code_fallback", "points"), [[0, 90]]), '"code_fallback" must list its calibration "points" as pairs of numbers, two at least'),
        ("a conversion with points that are no list", set_in(("code_fallback", "points"), "0 90 10 50"), '"code_fallback" must list its calibration "points" as pairs of numbers'),
        ("a conversion with a point that is no pair", set_in(("code_fallback", "points"), [[0, 90], [10]]), '"code_fallback" must list its calibration "points" as pairs of numbers'),
        ("a conversion with a point that has three numbers", set_in(("code_fallback", "points"), [[0, 90], [10, 50, 1]]), '"code_fallback" must list its calibration "points" as pairs of numbers'),
        ("a conversion with a position that is a word", set_in(("code_fallback", "points"), [[0, 90], [10, "50"]]), '"code_fallback" must list its calibration "points" as pairs of numbers'),
        ("a conversion with an index that is a boolean", set_in(("code_fallback", "points"), [[0, 90], [True, 50]]), '"code_fallback" must list its calibration "points" as pairs of numbers'),
        ("a conversion whose position goes up", set_in(("code_fallback", "points"), [[0, 50], [10, 60]]),
         '"code_fallback" has calibration "points" whose index does not go up, or whose position goes up with it'),
        ("a conversion whose position goes up after a fall", set_in(("code_fallback", "points"), [[0, 90], [10, 50], [20, 60]]),
         '"code_fallback" has calibration "points" whose index does not go up, or whose position goes up with it'),
        ("a conversion whose index stays the same", set_in(("code_fallback", "points"), [[0, 90], [0, 50]]),
         '"code_fallback" has calibration "points" whose index does not go up'),
        ("a conversion whose index goes down", set_in(("code_fallback", "points"), [[10, 90], [5, 50]]),
         '"code_fallback" has calibration "points" whose index does not go up'),
    )
    for purpose, change, needle in structural:
        found = mutated(change)
        judged("structure: %s is %s" % (purpose, "no problem" if needle is None else "refused"),
               (None if found == [] else "got %r" % found) if needle is None
               else None if any(needle in problem for problem in found) else "expected %r, got %r" % (needle, found))
    judged("structure: no calibration is no problem where nothing uses the capabilities index",
           first_wrong((contracts_problems({key: value for key, value in contract_document().items() if key != "fallback_index"}, problems_template) == [],
                        "a file that uses no index was refused")))

    # The run: the same archive gives the index, and the plain run reads nothing.
    with tempfile.TemporaryDirectory() as directory:
        run_document = eci_document()
        run, config, path, summary = contracts_runner(directory, run_document)
        online = ["--online", "--config", config, "--summary", summary, "--contracts", path]
        served = epoch_zip(epoch_members({}, None, EPOCH_ECI))
        status, out, body, asked = run(online, served)
        status_down, out_down, body_down, _ = run(online)
        section = body.split("## Contrats par routeur")[1].split("\n## ")[0]
        down = body_down.split("## Contrats par routeur")[1].split("\n## ")[0]
        judged("the online run reads the capabilities index in the archive it already reads, once, and orders the cascades on it",
               first_wrong((asked == [EPOCH_URL], "asked: %r" % asked),
                           ("Ordre des contrats : `echo` > `alpha` > `charlie` > `delta` > `india` > `juliet` > `foxtrot`." in section, "the order of pro: %s" % section[:300]),
                           ("read, 0 of the 5 benchmark file(s) and 5 model(s) of the capabilities index" in out, "the log: %s" % out),
                           ("Indice de capacités d'Epoch AI (ECI), lu le" in section, "the capabilities index is not said read")))
        judged("a run that cannot read the archive judges nothing on the capabilities index and says so, and nothing else of the run moves",
               first_wrong(("Plancher introuvable (Floor Model (Epoch, estimé) : indice de capacités non lu)" in down, "the floor: %s" % down[:600]),
                           (status == status_down and "Aucune dérive." in body and "Aucune dérive." in body_down, "the status moved"),
                           ("conforme (estimé)" not in down, "an estimate without the index")))
        refusing_calls = []

        def refusing(url, headers, limit=None):
            refusing_calls.append(url)
            raise AssertionError("the plain run reached the network: %s" % url)

        status_plain, out_plain, _, _ = run(["--config", config, "--contracts", path], opener=refusing)
        judged("the plain run stays offline with floors and mappings on the capabilities index: it reads the shape of the contracts and nothing else",
               first_wrong((status_plain == 0 and "holds a contract for each router" in out_plain, "the plain run: %s" % out_plain),
                           (refusing_calls == [], "the network was reached")))
    return failures


# ------------------------------------------------------------------------------------------------
# Cloudflare Workers AI: the one catalogue whose address carries a secret of its own
# ------------------------------------------------------------------------------------------------

CLOUDFLARE_ACCOUNT = SELFTEST_KEYS["MODEL_DRIFT_CLOUDFLARE_ACCOUNT_ID"]
CLOUDFLARE_ENVIRONMENT = SELFTEST_KEYS
# SELFTEST_TEMPLATE with a Cloudflare entry in the "flash" cascade and a commented-out one under its reason.
CLOUDFLARE_BLOCK = """\
  - model_name: cf-large
    litellm_params:
      model: cloudflare/@cf/vendor/large
      litellm_credential_name: "cloudflare"

  # Served, but not routed to: needs a paid plan.
  # - model_name: cf-paid
  #   litellm_params:
  #     model: cloudflare/@cf/vendor/paid
  #     litellm_credential_name: "cloudflare"

"""
assert SELFTEST_TEMPLATE.count("  - model_name: local\n") == 1 and SELFTEST_TEMPLATE.count("        - large\n") == 1
CLOUDFLARE_TEMPLATE = SELFTEST_TEMPLATE.replace(
    "  - model_name: local\n", CLOUDFLARE_BLOCK + "  - model_name: local\n", 1).replace(
    "        - large\n", "        - cf-large\n        - large\n", 1)


# The entry that picks a router by the complexity of a request: it calls no provider, so no catalogue covers it.
COMPLEXITY_ROUTER_ENTRY = """\
  - model_name: Auto
    litellm_params:
      model: auto_router/complexity_router
      complexity_router_config:
        tiers: {SIMPLE: flash-lite, MEDIUM: flash, COMPLEX: pro, REASONING: pro}

"""


def cloudflare_model(name, task="Text Generation", planned=None, deprecated=None):
    """One model as the documentation's own catalogue holds it: the "@cf/..." id is the "name"."""
    properties = [{"property_id": "context_window", "value": "128000"}]
    if planned is not None:
        properties.append({"property_id": "planned_deprecation_date", "value": planned})
    model = {"id": "00000000-0000-4000-8000-000000000000", "source": 1, "name": name,
             "description": "A model.", "task": {"id": "t", "name": task, "description": "A task."},
             "tags": [], "properties": properties}
    if deprecated is not None:
        model["deprecated"] = deprecated
    return model


def cloudflare_page(*models):
    return {"result": list(models), "success": True, "errors": [], "messages": []}


def cloudflare_catalogue(*extra, without=()):
    """The models the template routes to or sets aside, and the ones that are no chat model."""
    models = [cloudflare_model("@cf/vendor/large"), cloudflare_model("@cf/vendor/paid"),
              cloudflare_model("@cf/vendor/embed-9", task="Text Embeddings"),
              cloudflare_model("@cf/vendor/hear-9", task="Automatic Speech Recognition"),
              cloudflare_model("@cf/vendor/guard-9")]
    return [cloudflare_page(*[model for model in models if model["name"] not in without], *extra)]


def cloudflare_answers(pages):
    answers = selftest_answers()
    answers["cloudflare"] = pages
    return answers


def run_cloudflare_cases():
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    def run(pages, environment=CLOUDFLARE_ENVIRONMENT, page=None):
        calls = []
        answers = cloudflare_answers(pages)
        if page is not None:
            answers["cloudflare_page"] = page
        result = run_online(CLOUDFLARE_TEMPLATE, environment, canned_opener(answers, calls), "2026-01-01")
        return (result, [(url, headers) for url, headers in calls if "/ai/models/search?" in url],
                render_text(result, "selftest"), render_summary(result, "selftest", link=None))

    def found(result):
        return sorted((finding["kind"], finding["id"]) for report in result["providers"]
                      for finding in report["findings"])

    def cloudflare_report(result):
        return next(report for report in result["providers"] if report["name"] == "cloudflare")

    def hides_account(*texts):
        return first_wrong(
            (not any(CLOUDFLARE_ACCOUNT in text for text in texts), "the account identifier reached the output"),
            (not any("SECRET" in text for text in texts), "a key reached the output"))

    def no_mention(*texts):
        # An "@cf/" id is safe in a code span and nowhere else: a mention is made of it outside one.
        for text in texts:
            outside = re.sub(r"`[^`\n]*`", "", re.sub(r"```.*?```", "", text, flags=re.S))
            if "@cf" in outside:
                return "an @cf/ id reached the output outside a code span: %r" % outside[outside.index("@cf") - 20:][:60]
        return None

    result, asked, report, body = run(cloudflare_catalogue())
    url, headers = asked[0] if asked else ("", {})
    judged("Cloudflare is read: the route, the deprecated models asked for, the token in a header and the "
           "account in the path only, and nothing of either in the report",
           first_wrong(
               (len(asked) == 1, "%d catalogue requests" % len(asked)),
               (url == "https://api.cloudflare.com/client/v4/accounts/%s/ai/models/search"
                       "?include_deprecated=true&per_page=50&page=1" % CLOUDFLARE_ACCOUNT, "the address is %s" % url),
               (headers.get("Authorization") == "Bearer selftest-cloudflare-key-SECRET", "the token is not a bearer"),
               (not any("SECRET" in value for key, value in headers.items() if key != "Authorization"),
                "the token is in another header"),
               (found(result) == [] and exit_status(result) == 0, "findings %r" % found(result)),
               ("cloudflare  read, 5 model(s), 5 candidate(s); 1 active, 1 commented-out id(s) here" in report,
                "the report: %s" % report),
               (result["unattributed"] == ["openai/auto/best-free"], "an entry of Cloudflare is of no catalogue"),
               (hides_account(report, body) is None, hides_account(report, body))))
    routed = run_online(CLOUDFLARE_TEMPLATE.replace("  - model_name: local\n", COMPLEXITY_ROUTER_ENTRY + "  - model_name: local\n", 1),
                        CLOUDFLARE_ENVIRONMENT, canned_opener(cloudflare_answers(cloudflare_catalogue()), []), "2026-01-01")
    judged("the entry that picks a router by complexity is not listed among the models no catalogue covers: it is "
           "no model, and a list that named it every week would ask for an attribution it cannot have",
           first_wrong(
               ("Auto" in routed["names"], "the entry is not read at all"),
               (routed["unattributed"] == ["openai/auto/best-free"], "unattributed: %r" % routed["unattributed"])))
    result, _, report, body = run(cloudflare_catalogue(
        cloudflare_model("@cf/vendor/new-text"), cloudflare_model("@cf/vendor/new-embed", task="Text Embeddings"),
        cloudflare_model("@cf/vendor/old-text", deprecated=True),
        cloudflare_model("@cf/vendor/ending-text", planned="2026-12-01")), page=http_error(500))
    examine = body.split("## Nouveaux modèles à examiner")[1].split("\n## ")[0] if "## Nouveaux modèles à examiner" in body else ""
    judged("a Text Generation model the file does not know is NEW, to examine against Cloudflare's pricing page, "
           "and never claimed free; one of another task is NEW with its usage, and one that is deprecated or "
           "ending is not offered",
           first_wrong(
               (found(result) == [("new", "@cf/vendor/new-embed"), ("new", "@cf/vendor/new-text")],
                "findings %r" % found(result)),
               ("cloudflare/@cf/vendor/new-embed: to examine, its free tier is not machine-readable -- usage: "
                "embeddings, its entry is proposed, with model_info.mode embedding" in report,
                "the embedding model is not said to be one: %s" % report),
               ("cloudflare/@cf/vendor/new-text: to examine, its free tier is not machine-readable -- usage: chat"
                in report and "-- usage: chat," not in report, "the chat model is not said to be one: %s" % report),
               ("`cloudflare/@cf/vendor/new-text`" in examine, "the model is not listed to examine"),
               ("[cloudflare](https://developers.cloudflare.com/workers-ai/platform/pricing/)" in examine,
                "the pricing page is not linked"),
               ("Leur gratuité ne se lit pas dans l'API du fournisseur" in examine, "it is not said that free is unread"),
               ("cloudflare/@cf/vendor/new-text: to examine, its free tier is not machine-readable" in report,
                "the model is not said to be one to examine: %s" % report),
               (no_mention(body) is None, no_mention(body))))
    result, _, report, body = run(cloudflare_catalogue(
        cloudflare_model("@cf/vendor/translate-9", task="Translation"),
        cloudflare_model("@cf/vendor/classify-9", task="Text Classification"),
        cloudflare_model("@cf/vendor/see-9", task="Image-to-Text"),
        cloudflare_model("@cf/vendor/embed-10", task="Text Embeddings")), page=http_error(500))
    proposals = propose_additions(CLOUDFLARE_TEMPLATE, result)
    reasons = {finding["id"]: finding.get("unproposed") for each in result["providers"] for finding in each["findings"]}
    unwritten = "no entry is written: LiteLLM reaches no Cloudflare model of this task (CLOUDFLARE_RUN_ONLY)"
    judged("a Cloudflare model of a task LiteLLM reaches on no route, a translation one included though translation "
           "is a specialised usage, is a report line that says no entry is written, never proposed and never given "
           "an entry to paste, and a model of a task it reaches is not",
           first_wrong(
               *[(("cloudflare/@cf/vendor/%s: to examine, its free tier is not machine-readable -- usage: %s, %s"
                   % (identifier, usage, unwritten)) in report, "%s is not said to be unwritable: %s" % (identifier, report))
                 for identifier, usage in (("translate-9", "translation"), ("classify-9", "text classification"),
                                           ("see-9", "image-to-text"))],
               ("embed-10" in report and "embed-10: to examine, its free tier is not machine-readable -- usage: "
                "embeddings, " + unwritten not in report, "an embedding model is said to be unwritable"),
               (all("CLOUDFLARE_RUN_ONLY" in (reasons.get("@cf/vendor/%s" % identifier) or "")
                    for identifier in ("translate-9", "classify-9", "see-9")), "the reasons: %r" % reasons),
               ("CLOUDFLARE_RUN_ONLY" not in (reasons.get("@cf/vendor/embed-10") or ""), "the embedding model's reason"),
               (not any("translate-9" in item.get("id", "") for kind in proposals for item in proposals[kind]["items"]),
                "the translation model is proposed"),
               ("translate-9`" in drift.new_model_line(cloudflare_report(result), next(
                   finding for finding in cloudflare_report(result)["findings"] if finding["id"] == "@cf/vendor/translate-9"),
                   True, set()) and "```yaml" not in drift.new_model_line(cloudflare_report(result), next(
                       finding for finding in cloudflare_report(result)["findings"]
                       if finding["id"] == "@cf/vendor/translate-9"), True, set()), "the translation model gets an entry to paste"),
               (no_mention(body) is None, no_mention(body))))
    judged("a deprecated flag or a planned deprecation date on an active entry is a NOTICE with its date",
           first_wrong(
               (found(run([cloudflare_page(cloudflare_model("@cf/vendor/large", planned="2026-12-01"),
                                           cloudflare_model("@cf/vendor/paid"))])[0])
                == [("notice", "@cf/vendor/large")], "a planned date is not a notice"),
               (found(run([cloudflare_page(cloudflare_model("@cf/vendor/large", deprecated=True),
                                           cloudflare_model("@cf/vendor/paid"))])[0])
                == [("notice", "@cf/vendor/large")], "a deprecated flag is not a notice")))
    result, _, report, body = run([cloudflare_page(
        cloudflare_model("@cf/vendor/large", planned="2026-12-01"), cloudflare_model("@cf/vendor/paid"))])
    judged("the notice says the date, in the report and in French in the summary",
           first_wrong(("cloudflare/@cf/vendor/large (cf-large): deprecated on 2026-12-01" in report, report),
                       ("`cloudflare/@cf/vendor/large` (`cf-large`) : déprécié (`2026-12-01`)" in body, body)))
    result, _, report, body = run(cloudflare_catalogue(without=("@cf/vendor/large", "@cf/vendor/paid")))
    judged("an active id the catalogue no longer lists is RETIRED, and a commented-out one is GONE",
           first_wrong((found(result) == [("gone", "@cf/vendor/paid"), ("retired", "@cf/vendor/large")],
                        "findings %r" % found(result)),
                       (exit_status(result) == 1, "the status")))

    # A list of 50 on its first page goes on: the second is asked for, with the same parameters.
    fillers = [cloudflare_model("@cf/vendor/filler-%d" % number, task="Text Embeddings") for number in range(46)]
    first = cloudflare_page(cloudflare_model("@cf/vendor/large"), cloudflare_model("@cf/vendor/paid"),
                            cloudflare_model("@cf/vendor/hear-9", task="Automatic Speech Recognition"),
                            cloudflare_model("@cf/vendor/embed-9", task="Text Embeddings"),
                            cloudflare_model("@cf/vendor/guard-9"), *fillers[:45])
    assert len(first["result"]) == 50
    result, asked, report, body = run([first, cloudflare_page(cloudflare_model("@cf/vendor/second-page"))])
    judged("a full page is followed by the next, and a model found on it is NEW",
           first_wrong(
               ([url.rsplit("&", 1)[1] for url, _ in asked] == ["page=1", "page=2"], "asked %r" % [url for url, _ in asked]),
               (all("include_deprecated=true&per_page=50" in url for url, _ in asked), "the parameters did not follow"),
               ([each for each in found(result) if "filler" not in each[1]] == [("new", "@cf/vendor/second-page")],
                "findings %r" % found(result)),
               (sum(1 for each in found(result) if "filler" in each[1]) == 45, "the models of the first page are not all read"),
               (hides_account(report, body) is None, hides_account(report, body))))
    result, asked, _, _ = run(cloudflare_catalogue())
    judged("a short page is the last", first_wrong((len(asked) == 1, "%d requests" % len(asked))))
    result, _, report, body = run(first)
    judged("a server that ignores the page asked for, and serves the same one again, is that provider's error",
           first_wrong((cloudflare_report(result)["status"] == "error" and exit_status(result) == 2, "status"),
                       ("pages of the answer repeat a model" in report, report)))
    endless = [cloudflare_page(*[cloudflare_model("@cf/vendor/p%d-%d" % (page, number), task="Text Embeddings")
                                 for number in range(CLOUDFLARE_PER_PAGE)]) for page in range(MAX_PAGES)]
    result, asked, report, body = run(endless)
    judged("a list still going after the last page this check reads is an error, never a catalogue read in part",
           first_wrong((len(asked) == MAX_PAGES, "%d requests" % len(asked)),
                       (cloudflare_report(result)["status"] == "error" and exit_status(result) == 2, "status"),
                       ("goes on past the last page" in report, report), (found(result) == [], "a finding")))
    judged("an answer with no list, or one that says it failed, is an error",
           first_wrong(*[(cloudflare_report(run(page)[0])["status"] == "error",
                          "%r was read" % (page,)) for page in ({"result": None, "success": True},
                                                                {"result": [], "success": False}, {"models": []})]))
    judged("a model with no name is skipped, and one of a shape nobody documented is read as unclassified, no crash",
           first_wrong((found(run([cloudflare_page(*cloudflare_catalogue()[0]["result"], {"id": "x"}, 5,
                                                   {"name": "@cf/vendor/odd", "task": 5, "properties": 5})])[0])
                        == [("new", "@cf/vendor/odd")], "the odd models were read otherwise"),))

    # Without both values the provider is not covered, and is never called.
    for variables, said, french in (
            (("MODEL_DRIFT_CLOUDFLARE_API_KEY",), "MODEL_DRIFT_CLOUDFLARE_ACCOUNT_ID is unset",
             "secret `MODEL_DRIFT_CLOUDFLARE_ACCOUNT_ID`"),
            (("MODEL_DRIFT_CLOUDFLARE_ACCOUNT_ID",), "MODEL_DRIFT_CLOUDFLARE_API_KEY is unset",
             "secret `MODEL_DRIFT_CLOUDFLARE_API_KEY`"),
            ((), "MODEL_DRIFT_CLOUDFLARE_API_KEY and MODEL_DRIFT_CLOUDFLARE_ACCOUNT_ID are unset",
             "secrets `MODEL_DRIFT_CLOUDFLARE_API_KEY` et `MODEL_DRIFT_CLOUDFLARE_ACCOUNT_ID`")):
        environment = {name: value for name, value in SELFTEST_KEYS.items()
                       if not name.startswith("MODEL_DRIFT_CLOUDFLARE_") or name in variables}
        result, asked, report, body = run(cloudflare_catalogue(), environment)
        judged("Cloudflare is not covered, never called, and the report names what is unset: %s" % (
            " and ".join(variables) or "neither"),
               first_wrong((asked == [], "the catalogue was called with one of the two values missing"),
                           ("not covered (no key): " + said in report, report),
                           ("non couvert (pas de clé : %s)" % french in body, body),
                           (exit_status(result) == 0 and not is_complete(result), "the status or the coverage")))
    for account in ("not-an-identifier", CLOUDFLARE_ACCOUNT[:-1], CLOUDFLARE_ACCOUNT + "0", "../" + CLOUDFLARE_ACCOUNT[3:],
                    CLOUDFLARE_ACCOUNT[:31] + "g", CLOUDFLARE_ACCOUNT[:16] + "/" + CLOUDFLARE_ACCOUNT[:15]):
        result, asked, report, body = run(cloudflare_catalogue(), dict(
            CLOUDFLARE_ENVIRONMENT, MODEL_DRIFT_CLOUDFLARE_ACCOUNT_ID=account))
        judged("an account identifier that is not 32 hexadecimal characters is an error, named, never shown or "
               "put in an address: %r" % account[:20],
               first_wrong((asked == [], "it was put in an address"),
                           (cloudflare_report(result)["status"] == "error" and exit_status(result) == 2, "status"),
                           ("MODEL_DRIFT_CLOUDFLARE_ACCOUNT_ID is not an account identifier" in report, report),
                           (account not in report + body, "its value was shown")))

    # The identifier is in the path of the address, so a message that carries the address carries it too.
    carried = "https://api.cloudflare.com/client/v4/accounts/%s/ai refused selftest-cloudflare-key-SECRET"
    result, _, report, body = run(urllib.error.URLError(carried % CLOUDFLARE_ACCOUNT))
    judged("an error that carries the address, with the account identifier and the token in it, is shown with "
           "neither: both are replaced",
           first_wrong((cloudflare_report(result)["status"] == "error" and exit_status(result) == 2, "status"),
                       (hides_account(report, body) is None, hides_account(report, body)),
                       ("accounts/***/ai refused ***" in report, report)))
    result, _, report, body = run(urllib.error.HTTPError(
        "https://api.cloudflare.com/client/v4/accounts/%s/ai/models/search" % CLOUDFLARE_ACCOUNT, 403,
        "Forbidden for " + CLOUDFLARE_ACCOUNT, None, io.BytesIO(b'{"errors": ["' + CLOUDFLARE_ACCOUNT.encode() + b'"]}')))
    judged("a 403 is its status and nothing else: neither its reason phrase nor its body, which can carry the account",
           first_wrong((hides_account(report, body) is None, hides_account(report, body)),
                       ("HTTP 403" in report and cloudflare_report(result)["error_class"] == "4xx", report)))
    result, _, report, body = run(cloudflare_catalogue(), dict(CLOUDFLARE_ENVIRONMENT, MODEL_DRIFT_CLOUDFLARE_ACCOUNT_ID="  "
                                                              + CLOUDFLARE_ACCOUNT + "\n"))
    judged("an identifier with whitespace round it, as a secret is often pasted, is read as it is without it",
           first_wrong((cloudflare_report(result)["status"] == "read", cloudflare_report(result)["status"])))
    judged("the address that the report and the summary can cite keeps the placeholder, never an account",
           first_wrong(("{account_id}" in catalogue_url("cloudflare"), catalogue_url("cloudflare")),
                       (hides_account(catalogue_url("cloudflare")) is None, "an account in PROVIDERS")))

    # A deletion and its cascade slot, and the refusal of one made on a list that holds nothing.
    outputs = apply_run(CLOUDFLARE_TEMPLATE, cloudflare_answers(cloudflare_catalogue(without=("@cf/vendor/large",))),
                        CLOUDFLARE_ENVIRONMENT)
    new_text = outputs[1]
    judged("a Cloudflare entry its catalogue no longer lists is deleted with its cascade slot, and the pull request "
           "names it and the account nowhere",
           first_wrong(("cloudflare/@cf/vendor/large" not in new_text and "cf-large" not in new_text, "it is still there"),
                       ("cf-paid" in new_text and "- large\n" in new_text, "something else was taken"),
                       (outputs[4] is not None and "`cloudflare/@cf/vendor/large`" in outputs[4], "the pull request"),
                       (hides_account(*[text for text in outputs[2:] if text]) is None, "the account reached a text")))
    outputs = apply_run(CLOUDFLARE_TEMPLATE, cloudflare_answers([cloudflare_page()]), CLOUDFLARE_ENVIRONMENT)
    judged("a catalogue that lists no model at all deletes nothing: an empty answer is a failed read",
           first_wrong((outputs[1] == CLOUDFLARE_TEMPLATE and outputs[4] is None, "something was deleted"),
                       (undeleted_count(outputs[0]) == 2, "the findings are not left to a person")))

    # An addition: the entry is modelled on the file's own, "@cf/" and all, and is never ready.
    # The pricing page is unread here: the free allowance is then not known and the model is to verify. Read, it makes a
    # chat model free, and its answer length, which no catalogue gives, leaves its entry to be written by hand.
    result, proposals = proposal_run(CLOUDFLARE_TEMPLATE, dict(cloudflare_answers(cloudflare_catalogue(
        cloudflare_model("@cf/vendor/new-text"))), cloudflare_page=http_error(500)), CLOUDFLARE_ENVIRONMENT)
    part = proposals["to_verify"]
    judged("a NEW Cloudflare model is proposed in the pull request of the models to verify only, under the "
           "file's own naming, key and no base, and the file it builds reads back",
           first_wrong(
               (proposals["ready"]["items"] == [], "a Cloudflare model was ready"),
               # The window its catalogue states goes with it, as its "context_window" property.
               (part["items"] == [{"provider": "cloudflare", "id": "@cf/vendor/new-text", "name": "new-text-cloudflare",
                                   **({"sheet": result["new_sheets"]["cloudflare/@cf/vendor/new-text"]}
                                      if "cloudflare/@cf/vendor/new-text" in result["new_sheets"] else {})}],
                "items %r" % part["items"]),
               ('  - model_name: new-text-cloudflare\n    model_info:\n      access_groups: ["LLM", "Private-Data"]\n'
                + "".join("      %s: %s\n" % (field, drift.sheet_value(value)) for field, value in
                          result["new_sheets"].get("cloudflare/@cf/vendor/new-text", {}).items())
                + '    litellm_params:\n      model: cloudflare/@cf/vendor/new-text\n'
                '      litellm_credential_name: "cloudflare"\n' in part["text"], "the entry"),
               ("api_base" not in part["text"].split("new-text-cloudflare")[1].split("\n\n")[0], "an api_base was invented"),
               (addition_problem(CLOUDFLARE_TEMPLATE, part["text"], part["items"]) is None, "it does not read back"),
               ("[ ] **Gratuité.** Ouvrir <https://developers.cloudflare.com/workers-ai/platform/pricing/>" in part["body"],
                "the pricing page is not what the draft sends to"),
               ("docker exec" in part["body"] and "CLOUDFLARE_ACCOUNT_ID" in part["body"]
                and "os.environ" in part["body"] and CLOUDFLARE_ACCOUNT not in part["body"],
                "the command to read the model does not take the account from the container"),
               (no_mention(part["body"]) is None, no_mention(part["body"]))))
    judged("an id with an @ anywhere but in front of \"cf/\" is no id: it is not offered, and is not proposed",
           first_wrong(*[(not ADDITION_ID.fullmatch(identifier) and not SAFE_MODEL_ID.fullmatch(identifier), identifier)
                         for identifier in ("@evil/x", "x@cf/y", "@cf/@cf/x", "@cf/", "@cf/x@y", "@@cf/x", "@cf//x",
                                            "@cf/x::y", " @cf/x", "@cf/x ")]
                       + [(ADDITION_ID.fullmatch("@cf/meta/x-9") and SAFE_MODEL_ID.fullmatch("@cf/meta/x-9"), "good")]))
    judged("an OpenRouter id of the latest version of a model, one \"~\" in front, is proposed, and two are not",
           first_wrong(*[(ADDITION_ID.fullmatch(identifier) and SAFE_MODEL_ID.fullmatch(identifier), identifier)
                         for identifier in ("~recursive/flint-latest:free", "~perplexity/pplx-decider-latest:free")]
                       + [(not ADDITION_ID.fullmatch(identifier), identifier)
                          for identifier in ("~~vendor/odd:free", "~@cf/x", "@cf/~x", "~", "~-x")]
                       + [(propose_name("openrouter", "~recursive/flint-latest:free", set()) == "flint-latest-free",
                           "the name of a latest id is %r" % propose_name("openrouter", "~recursive/flint-latest:free", set()))]))
    judged("an entry's \"cloudflare/@cf/...\" is attributed to Cloudflare, and a catalogue id is the \"@cf/...\" part",
           first_wrong((attribute("cloudflare/@cf/openai/gpt-oss-120b", None) == ("cloudflare", "@cf/openai/gpt-oss-120b"),
                        "attribute"),
                       ("cloudflare" in PROVIDER_NAMES and NAME_SUFFIXES["cloudflare"] == "-cloudflare", "the suffix"),
                       (propose_name("cloudflare", "@cf/openai/gpt-oss-120b", set()) == "gpt-oss-120b-cloudflare", "the name")))
    return failures


# ------------------------------------------------------------------------------------------------
# NVIDIA, OVHcloud, Requesty, Z AI and Cent AI: the providers every entry of which has a catalogue read
# ------------------------------------------------------------------------------------------------

COVERAGE_KEYS = dict(SELFTEST_KEYS)
# SELFTEST_TEMPLATE with an entry of each of the five providers, the first in the "flash" cascade, and
# one commented-out Requesty entry under its reason.
COVERAGE_BLOCK = """\
  - model_name: nv-one
    litellm_params:
      model: nvidia_nim/vendor/nv-one
      litellm_credential_name: "nvidia-nim"

  - model_name: ovh-one
    litellm_params:
      model: openai/OvhOne
      api_base: "http://ovhcloud_relay:8080/v1"
      api_key: "ovh-no-key-needed"

  - model_name: req-one
    litellm_params:
      model: openai/vendor/req-one
      api_base: "https://router.eu.requesty.ai/v1"
      litellm_credential_name: "requesty"

  # Served, but not routed to: paid only.
  # - model_name: req-paid
  #   litellm_params:
  #     model: openai/vendor/req-paid
  #     api_base: "https://router.eu.requesty.ai/v1"
  #     litellm_credential_name: "requesty"

  - model_name: zai-one
    litellm_params:
      model: zai/glm-9-flash
      litellm_credential_name: "zai"

  - model_name: cent-one
    litellm_params:
      model: openai/hy9-flash
      api_base: "https://api.cent-ai.dev/v1"
      litellm_credential_name: "cent-ai"

  - model_name: vc-one
    litellm_params:
      model: vercel_ai_gateway/vendor/vc-one
      litellm_credential_name: "vercel-ai-gateway"

  # drift-ignore: nvidia/vendor/nv-embed-9 -- selftest: not a chat model, not routed to
  # drift-ignore: ovhcloud/OvhSet -- selftest: looked at and turned down
  # drift-ignore: requesty/vendor/req-set -- selftest: looked at and turned down
  # drift-ignore: zai/glm-9-set -- selftest: looked at and turned down
  # drift-ignore: centai/hy9-set -- selftest: looked at and turned down

"""
COVERAGE_TEMPLATE = SELFTEST_TEMPLATE.replace(
    "  - model_name: local\n", COVERAGE_BLOCK + "  - model_name: local\n", 1).replace(
    "        - large\n", "        - nv-one\n        - large\n", 1)


def coverage_answers(**changes):
    """Catalogues that list exactly what COVERAGE_TEMPLATE holds, the five providers' being what they are
    shaped like, and "changes" put in place of any of them."""
    answers = selftest_answers()
    answers.update({
        "nvidia": {"object": "list", "data": [{"id": "vendor/nv-one", "object": "model", "owned_by": "vendor"},
                                              {"id": "vendor/nv-embed-9"}]},
        "ovhcloud": {"object": "list", "data": [
            {"id": "OvhOne", "pricing": {"prompt": "0", "completion": "0"}, "context_length": 1, "owned_by": "x"},
            {"id": "OvhSet", "pricing": {"prompt": "0", "completion": "0"}}]},
        "requesty": {"object": "list", "data": [requesty_model("vendor/req-one"),
                                                requesty_model("vendor/req-paid", (1e-06, 2e-06)),
                                                requesty_model("vendor/req-set"),
                                                requesty_model("vendor/req-other-paid", (1e-06, 2e-06))]},
        "zai": {"object": "list", "data": [{"id": "glm-9-flash", "object": "model", "owned_by": "z-ai"},
                                           {"id": "glm-9-set"}]},
        "centai": {"object": "list", "data": [{"id": "hy9-flash"}, {"id": "hy9-set"}]},
        "vercel": {"object": "list", "data": [vercel_model("vendor/vc-one"),
                                              vercel_model("vendor/vc-free-listed", price="0", free=False),
                                              vercel_model("vendor/vc-painter", "image", free=False)]},
    })
    answers.update(changes)
    return answers


def run_coverage_cases():
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    def run(answers, environment=COVERAGE_KEYS, template=COVERAGE_TEMPLATE):
        calls = []
        result = run_online(template, environment, canned_opener(answers, calls), "2026-01-01")
        return result, calls, render_text(result, "selftest"), render_summary(result, "selftest", link=None)

    def found(result):
        return sorted((finding["kind"], finding["id"]) for report in result["providers"]
                      for finding in report["findings"])

    def report_of(result, name):
        return next(report for report in result["providers"] if report["name"] == name)

    def asked(calls, host):
        return [(url, headers) for url, headers in calls if host in url]

    def examine(body):
        return (body.split("## Nouveaux modèles à examiner")[1].split("\n## ")[0]
                if "## Nouveaux modèles à examiner" in body else "")

    # What each provider's entries are attributed by, and the one exemption.
    judged("an entry is attributed to NVIDIA, Z AI, OVHcloud, Requesty or Cent AI by its prefix or by the host of "
           "its api_base, and an OmniRoute route to none",
           first_wrong(
               (attribute("nvidia_nim/meta/x-1", None) == ("nvidia", "meta/x-1"), "NVIDIA"),
               (attribute("nvidia/meta/x-1", None) is None, "a prefix that is nobody's was attributed"),
               (attribute("zai/glm-9", None) == ("zai", "glm-9"), "Z AI"),
               (attribute("vercel_ai_gateway/vendor/x-1", None) == ("vercel", "vendor/x-1"), "Vercel AI Gateway"),
               (attribute("vercel/vendor/x-1", None) is None, "a prefix that is nobody's was attributed (vercel)"),
               (attribute("openai/X-1", "http://ovhcloud_relay:8080/v1") == ("ovhcloud", "X-1"), "OVHcloud, through its relay"),
               (attribute("openai/X-1", "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1") is None,
                "OVHcloud's own address was attributed, which no entry may name"),
               (attribute("openai/a/b", "https://router.eu.requesty.ai/v1") == ("requesty", "a/b"), "Requesty, European"),
               (attribute("openai/a/b", "https://router.requesty.ai/v1") == ("requesty", "a/b"), "Requesty, the other base"),
               (attribute("openai/hy9:free", "https://api.cent-ai.dev/v1") == ("centai", "hy9:free"), "Cent AI"),
               (attribute("openai/@cf/baai/x-1", "os.environ/CLOUDFLARE_EMBEDDINGS_API_BASE")
                == ("cloudflare", "@cf/baai/x-1"), "Cloudflare's embeddings, whose api_base is read from the environment"),
               (attribute("openai/auto/best-free", "http://omniroute:20128/v1") is None, "OmniRoute was attributed"),
               (attribute("openai/x", None) is None and attribute("openai/x", "https://api.acme.invalid/v1") is None,
                "an openai/ entry of a host nobody reads was attributed")))
    judged("each provider's entry is written back as the file writes it, and the names the report gives the five",
           first_wrong(
               (litellm_id("nvidia", "meta/x-1") == ("nvidia_nim/meta/x-1", ""), "NVIDIA"),
               (litellm_id("zai", "glm-9") == ("zai/glm-9", ""), "Z AI"),
               (litellm_id("vercel", "vendor/x-1") == ("vercel_ai_gateway/vendor/x-1", ""), "Vercel AI Gateway"),
               (litellm_id("ovhcloud", "X-1") == ("openai/X-1", " on OVHcloud"), "OVHcloud"),
               (litellm_id("requesty", "a/b") == ("openai/a/b", " on Requesty"), "Requesty"),
               (litellm_id("centai", "hy9:free") == ("openai/hy9:free", " on Cent AI"), "Cent AI"),
               (all(re.fullmatch(r"[a-z]+", name) for name in PROVIDER_NAMES), "a name is not plain letters"),
               (all(not isinstance(each[2], str) or each[2].startswith("MODEL_DRIFT_") for each in PROVIDERS),
                "a key variable is not a MODEL_DRIFT_ one")))

    # The baseline: every catalogue lists what the template holds, the three public ones without a credential.
    result, calls, report, body = run(coverage_answers())
    keyless = {host: asked(calls, host) for host in ("integrate.api.nvidia.com", "oai.endpoints.kepler.ai.cloud.ovh.net",
                                                      "router.eu.requesty.ai", "ai-gateway.vercel.sh")}
    judged("the six catalogues are read, the public four without a credential and the keyed two with a bearer "
           "token in a header and never in an address, and nothing is found",
           first_wrong(
               (found(result) == [] and exit_status(result) == 0, "findings %r" % found(result)),
               (all(len(each) == 1 for each in keyless.values()), "asked %r" % {k: len(v) for k, v in keyless.items()}),
               (not any(key.lower() in ("authorization", "x-api-key") or "key" in key.lower()
                        for each in keyless.values() for _, headers in each for key in headers),
                "a public catalogue was asked with a credential"),
               (asked(calls, "api.z.ai")[0][0] == "https://api.z.ai/api/paas/v4/models"
                and asked(calls, "api.z.ai")[0][1].get("Authorization") == "Bearer selftest-zai-key-SECRET",
                "Z AI: %r" % asked(calls, "api.z.ai")),
               (asked(calls, "api.cent-ai.dev")[0][0] == "https://api.cent-ai.dev/v1/models"
                and asked(calls, "api.cent-ai.dev")[0][1].get("Authorization") == "Bearer selftest-centai-key-SECRET",
                "Cent AI: %r" % asked(calls, "api.cent-ai.dev")),
               (not any("SECRET" in url for url, _ in calls), "a key is in an address"),
               (not any("SECRET" in text for text in (report, body)), "a key reached the output"),
               ("nvidia      read, 2 model(s), 2 candidate(s); 1 active, 0 commented-out id(s) here" in report, report),
               ("ovhcloud    read, 2 model(s), 2 candidate(s); 1 active, 0 commented-out id(s) here" in report, report),
               ("requesty    read, 4 model(s), 2 candidate(s); 1 active, 1 commented-out id(s) here" in report, report),
               ("zai         read, 2 model(s), 2 candidate(s); 1 active, 0 commented-out id(s) here" in report, report),
               ("centai      read, 2 model(s), 2 candidate(s); 1 active, 0 commented-out id(s) here" in report, report),
               ("vercel      read, 4 model(s), 1 candidate(s); 1 active, 0 commented-out id(s) here" in report, report),
               (result["unattributed"] == ["openai/auto/best-free"], "an entry of the five is of no catalogue: %r"
                % result["unattributed"]),
               (is_complete(result), "the coverage is partial")))

    # A model a catalogue no longer lists is retired, whichever of the five serves it -- bar Z AI, whose
    # catalogue omits models it serves, so that the same absence is a NOTICE and nothing is deleted.
    for name, identifier, fresh, entry in (
            ("nvidia", "vendor/nv-one", {"object": "list", "data": [{"id": "vendor/nv-embed-9"}]}, "nvidia_nim/vendor/nv-one"),
            ("ovhcloud", "OvhOne", {"object": "list", "data": [{"id": "OvhSet"}]}, "openai/OvhOne"),
            ("requesty", "vendor/req-one", {"object": "list", "data": [requesty_model("vendor/req-set"),
                                                                       requesty_model("vendor/req-paid", (1, 1))]},
             "openai/vendor/req-one"),
            ("zai", "glm-9-flash", {"object": "list", "data": [{"id": "glm-9-set"}]}, "zai/glm-9-flash"),
            ("centai", "hy9-flash", {"object": "list", "data": [{"id": "hy9-set"}]}, "openai/hy9-flash"),
            ("vercel", "vendor/vc-one", {"object": "list", "data": [vercel_model("vendor/vc-painter", "image", free=False)]},
             "vercel_ai_gateway/vendor/vc-one")):
        incomplete = name in drift.INCOMPLETE_CATALOGUES
        # Z AI's list is not believed alone: its probe says the model does not exist, the code its documentation
        # gives, and the entry is retired like the others.
        probes = {"probes": {"glm-9-flash": zai_error(1211, 400)}} if incomplete else {}
        result, calls, report, body = run(dict(coverage_answers(**{name: fresh}), **probes))
        expected = [("retired", identifier)]
        outputs = apply_run(COVERAGE_TEMPLATE, dict(coverage_answers(**{name: fresh}), **probes), COVERAGE_KEYS)
        judged("%s: an active id the catalogue no longer lists is RETIRED, and the pull request deletes its entry%s" % (
            name, " and its cascade slot" if name == "nvidia" else ""),
               first_wrong(
                   (found(result) == expected, "findings %r" % found(result)),
                   (exit_status(result) == 1, "the status"),
                   (entry not in outputs[1], "the entry is still in the file"),
                   (name != "nvidia" or "- nv-one\n" not in outputs[1].split("router_settings:")[1], "its slot is still there"),
                   (outputs[4] is not None and "`%s`" % entry in outputs[4], "the pull request does not name it"),
                   (undeleted_count(outputs[0]) == 0, "something was left to a person")))
        empty = coverage_answers(**{name: {"object": "list", "data": []}})
        outputs = apply_run(COVERAGE_TEMPLATE, empty, COVERAGE_KEYS)
        judged("%s: a catalogue that lists nothing deletes nothing, an empty answer being a failed read" % name,
               first_wrong((outputs[1] == COVERAGE_TEMPLATE and outputs[4] is None, "something was deleted"),
                           (undeleted_count(outputs[0]) >= (0 if incomplete else 1),
                            "the finding is not left to a person")))

    # NEW models: where each provider's API says nothing of the free tier, they are to examine, with the page.
    answers = coverage_answers()
    answers["nvidia"]["data"] += [{"id": "vendor/nv-new", "model_type": "vlm"}, {"id": "vendor/nv-embed-10"}]
    answers["ovhcloud"]["data"] += [{"id": "OvhNew", "pricing": {"prompt": "0", "completion": "0"}},
                                    {"id": "OvhPaid", "pricing": {"prompt": "0.001", "completion": "0.002"}}]
    answers["zai"]["data"] += [{"id": "glm-9-new"}]
    answers["centai"]["data"] += [{"id": "hy9-new"}]
    result, calls, report, body = run(answers)
    section = examine(body)
    judged("a new NVIDIA, OVHcloud, Z AI or Cent AI model is to examine, never claimed free, whatever price its "
           "record states, with the page of its provider linked; one of another usage says its usage",
           first_wrong(
               (found(result) == [("new", "OvhNew"), ("new", "OvhPaid"), ("new", "glm-9-new"), ("new", "hy9-new"),
                                  ("new", "vendor/nv-embed-10"), ("new", "vendor/nv-new")], "findings %r" % found(result)),
               ("nvidia_nim/vendor/nv-new: to examine, its free tier is not machine-readable -- usage: chat" in report,
                report),
               ("nvidia_nim/vendor/nv-embed-10: to examine, its free tier is not machine-readable -- usage: embeddings"
                in report, report),
               ("openai/OvhNew on OVHcloud: to examine, its free tier is not machine-readable -- usage: chat" in report,
                "a price of 0 made an OVHcloud model free: %s" % report),
               ("openai/OvhPaid on OVHcloud: to examine" in report, report),
               ("zai/glm-9-new: to examine" in report and "openai/hy9-new on Cent AI: to examine" in report, report),
               ("## Nouveaux modèles gratuits" not in body, "a model of the five was listed as free"),
               (all("[%s](%s)" % (name, PRICING_PAGES[name]) in section for name in ("nvidia", "ovhcloud", "zai", "centai")),
                "a pricing page is not linked: %s" % section)))

    # Vercel AI Gateway: its API says nothing of the free tier, which its models page does (run_vercel_page_cases),
    # so a model of the API that the page does not flag free is no new one, whatever its type and its price.
    answers = coverage_answers()
    answers["vercel"]["data"] += [vercel_model("vendor/vc-new", free=False), vercel_model("vendor/vc-new-free", price="0", free=False),
                                  vercel_model("vendor/vc-new-image", "image", free=False)]
    result, calls, report, body = run(answers)
    judged("a new Vercel AI Gateway model the models page does not flag free is never offered, whatever its type and "
           "its price, and the status stays 0",
           first_wrong(
               (found(result) == [], "findings %r" % found(result)),
               ("vc-new" not in report and "vc-new" not in body, "a new model of Vercel AI Gateway was reported"),
               (exit_status(result) == 0, "the status"),
               (is_complete(result), "the coverage is partial")))
    answers = coverage_answers(vercel={"object": "list", "data": [
        vercel_model("vendor/vc-one", deprecated_at=1801112700000), vercel_model("vendor/vc-painter", "image", deprecated_at=True, free=False),
        vercel_model("vendor/vc-other", deprecated_at="soon", free=False)]})
    result, calls, report, body = run(answers)
    judged("a model of Vercel AI Gateway with a deprecation date is a NOTICE with that day, and a date that is no number is none",
           first_wrong(
               (found(result) == [("notice", "vendor/vc-one")], "findings %r" % found(result)),
               ("expires on 2027-01-28" in report, report),
               (exit_status(result) == 1, "the status")))

    # Requesty states both prices: that is how a free one is told.
    answers = coverage_answers()
    answers["requesty"]["data"] += [requesty_model("vendor/req-new-free"), requesty_model("vendor/req-new-paid", (5e-06, 1e-05)),
                                    requesty_model("vendor/req-half", (0, 1e-06)),
                                    requesty_model("vendor/req-embed-9", (0, 0))]
    result, calls, report, body = run(answers)
    free_section = body.split("## Nouveaux modèles gratuits")[1].split("\n## ")[0] if "## Nouveaux modèles gratuits" in body else ""
    judged("a new Requesty model priced 0 in and out is NEW and free, one priced in either direction is not offered, "
           "and the models of another usage say it",
           first_wrong(
               (found(result) == [("new", "vendor/req-embed-9"), ("new", "vendor/req-new-free")],
                "findings %r" % found(result)),
               ("openai/vendor/req-new-free on Requesty: free -- usage: chat" in report, report),
               ("openai/vendor/req-embed-9 on Requesty: free -- usage: embeddings" in report, report),
               ("`openai/vendor/req-new-free` chez Requesty" in free_section, "it is not among the free models: " + free_section),
               ("Requesty : prix d'entrée et de sortie à 0" in free_section, free_section)))
    for purpose, change, wanted, text in (
            ("an active Requesty id still listed but no longer priced 0 is a NOTICE and no retirement",
             {"requesty": {"data": [requesty_model("vendor/req-one", (1e-06, 1e-06)), requesty_model("vendor/req-paid", (1e-06, 2e-06)),
                                    requesty_model("vendor/req-set")]}},
             [("notice", "vendor/req-one")], "no longer priced at 0"),
            ("an active Requesty id priced 0 on one side only is a NOTICE too",
             {"requesty": {"data": [requesty_model("vendor/req-one", (0, 1e-06)), requesty_model("vendor/req-paid", (1, 1)),
                                    requesty_model("vendor/req-set")]}},
             [("notice", "vendor/req-one")], "no longer priced at 0"),
            ("a Requesty id with a retirement date is a NOTICE with the day",
             {"requesty": {"data": [requesty_model("vendor/req-one", retires=1796083200),
                                    requesty_model("vendor/req-paid", (1, 1)), requesty_model("vendor/req-set")]}},
             [("notice", "vendor/req-one")], "expires on 2026-12-01")):
        result, calls, report, body = run(coverage_answers(**change))
        judged(purpose, first_wrong((found(result) == wanted, "findings %r" % found(result)),
                                    (exit_status(result) == 1, "the status"),
                                    (text in report, report)))
    result, calls, report, body = run(coverage_answers(requesty={"data": [
        {"id": "vendor/req-one"}, {"id": "vendor/req-set"}, {"id": "vendor/req-paid"}]}))
    judged("a Requesty answer that states no price at all is an error, and no notice on every entry",
           first_wrong((report_of(result, "requesty")["status"] == "error" and exit_status(result) == 2, "status"),
                       ('the answer lists no price' in report, report),
                       (found(result) == [], "findings %r" % found(result))))
    result, calls, report, body = run(coverage_answers(requesty={"data": [
        requesty_model("vendor/req-one", retires="soon"), requesty_model("vendor/req-set", retires=True),
        requesty_model("vendor/req-paid", (1, 1), retires=-5)]}))
    judged("a retirement date that is no plausible timestamp is read as none",
           first_wrong((report_of(result, "requesty")["status"] == "read", report_of(result, "requesty").get("error")),
                       (found(result) == [], found(result))))

    # The free Requesty model is ready once the ranking knows it for certain, which is the one thing kept apart.
    answers = coverage_answers()
    answers["requesty"]["data"] += [requesty_model("vendor/req-fresh"), requesty_model("vendor/req-unranked")]
    answers["rankings"] = ranking_page(ranking_model("req-fresh", "Req Fresh", 40, 30, 200, 0.0))
    result, proposals = proposal_run(COVERAGE_TEMPLATE, answers, RANKING_KEYS)
    ready = proposals["ready"]
    judged("a free Requesty model the ranking matches for certain is ready, and so is one it does not know, marked not "
           "measured, and the entries are modelled on Requesty's own, base and key included, and read back",
           first_wrong(
               ([(item["provider"], item["id"]) for item in ready["items"]]
                == [("requesty", "vendor/req-fresh"), ("requesty", "vendor/req-unranked")]
                and [item.get("unmeasured", False) for item in ready["items"]] == [False, True],
                "ready %r" % ready["items"]),
               (proposals["to_verify"]["items"] == [], "to verify %r" % proposals["to_verify"]["items"]),
               ('  # Proposed by the drift run on 2026-01-01: listed free by "router.eu.requesty.ai/v1/models" that day.\n'
                '  - model_name: req-fresh-requesty\n    model_info:\n      access_groups: ["LLM", "Public-Data-Only"]\n    litellm_params:\n'
                '      model: openai/vendor/req-fresh\n      max_retries: 0\n      api_base: "https://router.eu.requesty.ai/v1"\n'
                '      litellm_credential_name: "requesty"\n' in ready["text"], "the entry"),
               (addition_problem(COVERAGE_TEMPLATE, ready["text"], ready["items"]) is None, "it does not read back"),
               ("free" not in [what for report in result["providers"] if report["name"] == "requesty"
                               for finding in report["findings"] for what, _ in finding.get("missing", [])],
                "the free tier of Requesty was said to be missing")))

    # An OVHcloud addition is a keyless gateway's: the marker is copied and the header blanked, never a key.
    answers = coverage_answers()
    answers["ovhcloud"]["data"] += [{"id": "Ovh-New.2", "pricing": {"prompt": "0", "completion": "0"}}]
    answers["nvidia"]["data"] += [{"id": "vendor/nv-new.1"}]
    answers["zai"]["data"] += [{"id": "glm-9-new"}]
    answers["centai"]["data"] += [{"id": "hy9-new"}]
    result, proposals = proposal_run(COVERAGE_TEMPLATE, answers, COVERAGE_KEYS)
    part = proposals["to_verify"]
    judged("new models of OVHcloud, NVIDIA, Z AI and Cent AI are proposed to verify only, each modelled on its provider's "
           "own entry and the OVHcloud one with the marker and no header of its own, as it goes through the relay, and the file "
           "reads back",
           first_wrong(
               (proposals["ready"]["items"] == [], "one was ready"),
               (sorted(item["id"] for item in part["items"]) == ["Ovh-New.2", "glm-9-new", "hy9-new", "vendor/nv-new.1"],
                "items %r" % part["items"]),
               ('  - model_name: ovh-new-2-ovh\n    model_info:\n      access_groups: ["LLM", "Private-Data"]\n    litellm_params:\n'
                '      model: openai/Ovh-New.2\n      max_retries: 0\n      api_base: "http://ovhcloud_relay:8080/v1"\n'
                '      api_key: "ovh-no-key-needed"\n' in part["text"]
                and 'api_key: "ovh-no-key-needed"\n      extra_headers' not in part["text"],
                "the OVHcloud entry"),
               ('  - model_name: nv-new-1-nvidia\n    model_info:\n      access_groups: ["LLM", "Public-Data-Only"]\n    litellm_params:\n'
                '      model: nvidia_nim/vendor/nv-new.1\n      max_retries: 0\n      allowed_openai_params: ["max_retries"]\n      litellm_credential_name: "nvidia-nim"\n' in part["text"],
                "the NVIDIA entry"),
               ('      model: zai/glm-9-new\n      max_retries: 0\n      allowed_openai_params: ["max_retries"]\n      litellm_credential_name: "zai"\n' in part["text"], "the Z AI entry"),
               ('      model: openai/hy9-new\n      max_retries: 0\n      api_base: "https://api.cent-ai.dev/v1"\n'
                '      litellm_credential_name: "cent-ai"\n' in part["text"], "the Cent AI entry"),
               ("  - model_name: hy9-new-cent-ai\n" in part["text"], "the Cent AI name"),
               (addition_problem(COVERAGE_TEMPLATE, part["text"], part["items"]) is None, "it does not read back"),
               ("docker exec" in part["body"] and "ZAI_API_KEY" in part["body"] and "CENT_AI_API_KEY" in part["body"],
                "the commands of the keyed two do not run in the container"),
               (not any("SECRET" in text for text in (part["body"], part["commit"])), "a key reached a text")))
    judged("the names the five give their entries are the file's own",
           first_wrong(
               (propose_name("nvidia", "z-ai/glm-5.3-flash", set()) == "glm-5-3-flash-nvidia", "NVIDIA"),
               (propose_name("ovhcloud", "Qwen3.8-27B", set()) == "qwen3-8-27b-ovh", "OVHcloud"),
               (propose_name("requesty", "google/gemma-4-31b-it", set()) == "gemma-4-31b-it-requesty", "Requesty"),
               (propose_name("zai", "glm-4.7-flash", set()) == "glm-4-7-flash-zai", "Z AI"),
               (propose_name("centai", "hy4-flash:free", set()) == "hy4-flash-cent-ai", "Cent AI")))

    # A key that is missing is a catalogue not covered, never a failed read.
    for variable, name, host in (("MODEL_DRIFT_ZAI_API_KEY", "zai", "api.z.ai"),
                                 ("MODEL_DRIFT_CENT_AI_API_KEY", "centai", "api.cent-ai.dev")):
        for value in (None, "", "  "):
            environment = {key: each for key, each in COVERAGE_KEYS.items() if key != variable}
            if value is not None:
                environment[variable] = value
            result, calls, report, body = run(coverage_answers(), environment)
            judged("%s with %s is not covered, never called, and the report says which secret is unset" % (
                name, "no secret" if value is None else "a secret of %r" % value),
                   first_wrong((asked(calls, host) == [], "the catalogue was called with no key"),
                               ("%-11s not covered (no key): %s is unset" % (name, variable) in report, report),
                               ("non couvert (pas de clé : secret `%s`)" % variable in body, body),
                               (exit_status(result) == 0 and not is_complete(result), "the status or the coverage"),
                               (unreadable_providers(result) == [], "a missing key was an unreadable catalogue")))
    # A key echoed back by the provider, or an answer of another shape, is that provider's error.
    for name, host, key in (("zai", "api.z.ai", "zai"), ("centai", "api.cent-ai.dev", "centai")):
        result, calls, report, body = run(coverage_answers(**{name: leaky_401(key)}))
        judged("%s: a 401 that echoes the key is its status and nothing else" % name,
               first_wrong((report_of(result, name)["status"] == "error" and exit_status(result) == 2, "status"),
                           ("SECRET" not in report + body, "the key reached the output"),
                           ("HTTP 401" in report and report_of(result, name)["error_class"] == "4xx", report)))
        for answer in ({"error": {"code": "1001"}}, {"data": "x"}, [], {"object": "list"}):
            result, calls, report, body = run(coverage_answers(**{name: answer}))
            judged("%s: an answer that is no list of models is that provider's error, never a retirement: %r" % (
                name, answer),
                   first_wrong((report_of(result, name)["status"] == "error", "it was read"),
                               (found(result) == [] and exit_status(result) == 2, "findings %r" % found(result))))
    # The public three are errors the same way, and the others are read around them.
    for name in ("nvidia", "ovhcloud", "requesty"):
        result, calls, report, body = run(coverage_answers(**{name: urllib.error.URLError("selftest: no route")}))
        judged("%s: a catalogue that is down is an error, not a catalogue of zero models" % name,
               first_wrong((report_of(result, name)["status"] == "error" and exit_status(result) == 2, "status"),
                           (unreadable_providers(result) == [(name, "network")], unreadable_providers(result))))

    # The rule that holds every routed provider to a reader, on the real file: each of them is attributed
    # entries, and the entries of no catalogue are OmniRoute's routes and the Auto router.
    real = CONFIG.read_text(encoding="utf-8")
    template, problems = read_template(real)
    routed = {}
    for entry in template["active"]:
        attributed = attribute(entry["model"], entry["api_base"])
        routed.setdefault(attributed[0] if attributed else None, []).append(entry["name"])
    judged("every active entry of the real model list belongs to a provider this check reads, bar OmniRoute's "
           "routes and the Auto router",
           first_wrong((problems == [], "the real file breaks a rule: %r" % problems[:1]),
                       (set(routed) - {None} <= set(PROVIDER_NAMES), "a provider is attributed that is not read"),
                       (all(OMNIROUTE_BASE.match(str(entry["api_base"]))
                            or entry["model"] == drift.COMPLEXITY_ROUTER_MODEL
                            for entry in template["active"] if attribute(entry["model"], entry["api_base"]) is None),
                        "an entry of no provider is neither OmniRoute's nor the Auto router")))
    # The providers whose entries are attributed by their address or an unusual prefix, on literal entries that copy
    # the shape of the real ones: which providers the real file holds at a given day is the drift run's to change.
    shapes = (("nvidia", "nvidia_nim/vendor/model", None), ("zai", "zai/model", None),
              ("ovhcloud", "openai/model", "http://ovhcloud_relay:8080/v1"),
              ("requesty", "openai/vendor/model", "https://router.eu.requesty.ai/v1"),
              ("centai", "openai/model", "https://api.cent-ai.dev/v1"))
    judged("the providers with an attribution of their own are attributed on the shape of their entries",
           first_wrong(*[(attribute(model, base) == (name, model.split("/", 1)[1]),
                          "%s is not attributed: %r" % (name, attribute(model, base)))
                         for name, model, base in shapes]))
    result, calls, report, body = run(answers_listing(real), COVERAGE_KEYS, real)
    judged("a catalogue that lists what the real file holds reports nothing, and reads every provider of the table",
           first_wrong((found(result) == [] and exit_status(result) == 0, "findings %r" % found(result)),
                       (all(each["status"] == "read" for each in result["providers"]),
                        [each["name"] for each in result["providers"] if each["status"] != "read"]),
                       (all(OMNIROUTE_BASE.match(str(entry["api_base"])) is not None
                            or entry["model"] == drift.COMPLEXITY_ROUTER_MODEL
                            or attribute(entry["model"], entry["api_base"]) for entry in template["active"]),
                        "an entry of nobody"),
                       (is_complete(result), "the coverage is partial")))
    return failures


# ------------------------------------------------------------------------------------------------
# A provider whose catalogue omits models it serves: its absences are a NOTICE, never a deletion
# ------------------------------------------------------------------------------------------------

# SELFTEST_TEMPLATE with an active Z AI entry and a commented-out one, neither routed through a cascade.
def run_vercel_page_cases():
    """Vercel AI Gateway's free tier, read from its models page after its API: a model the page stops flagging free, a new
    free model, a page that cannot be read and a read that must not match the text outside the model objects."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    def run(page, **changes):
        """One online run on COVERAGE_TEMPLATE, whose only Vercel entry is "vendor/vc-one", with the page served."""
        calls = []
        answers = coverage_answers(vercel_page=page, **changes)
        result = run_online(COVERAGE_TEMPLATE, COVERAGE_KEYS, canned_opener(answers, calls), "2026-01-01")
        return result, calls, render_text(result, "selftest"), render_summary(result, "selftest", link=None), answers

    def found(result):
        return sorted((finding["kind"], finding["id"]) for report in result["providers"]
                      for finding in report["findings"])

    def report_of(result, name="vercel"):
        return next(report for report in result["providers"] if report["name"] == name)

    one = ("vendor/vc-one", True, "chat")
    others = [("vendor/vc-free-listed", False, "chat"), ("vendor/vc-painter", False, "image")]

    # The baseline, and what the page is asked for.
    result, calls, report, body, answers = run(vercel_page(([one] + others)))
    pages = [(url, headers) for url, headers in calls if "vercel.com" in url]
    judged("the models page is read once, after the API, with no credential, and nothing is found when it flags the entry free",
           first_wrong(
               (found(result) == [] and exit_status(result) == 0 and is_complete(result), "findings %r" % found(result)),
               ([url for url, _ in pages] == [drift.VERCEL_FREE_PAGE], "asked %r" % pages),
               (all(set(headers) <= {"User-Agent", "Accept"} for _, headers in pages), "a header more: %r" % pages),
               ([url for url, _ in calls if "vercel" in url].index(drift.VERCEL_FREE_PAGE)
                > [url for url, _ in calls if "vercel" in url].index("https://ai-gateway.vercel.sh/v1/models"),
                "the page was read before the API"),
               ("vercel      read, 3 model(s), 1 candidate(s); 1 active, 0 commented-out id(s) here" in report, report)))

    # A model dropped from the free tier: it is still in the API, so no retirement, and nothing is deleted.
    for purpose, page in (
            ("a model the page flags false", vercel_page([("vendor/vc-one", False, "chat")] + others)),
            ("a model the page no longer lists, which the API still does", vercel_page(others))):
        result, calls, report, body, answers = run(page)
        outputs = apply_run(COVERAGE_TEMPLATE, answers, COVERAGE_KEYS)
        judged("%s is a NOTICE that it is no longer free, never RETIRED, and nothing is deleted" % purpose,
               first_wrong(
                   (found(result) == [("notice", "vendor/vc-one")], "findings %r" % found(result)),
                   ("vercel_ai_gateway/vendor/vc-one" in report and "no longer flagged free" in report, report),
                   ("n'est plus gratuit" in body, body),
                   (exit_status(result) == 1, "the status"),
                   (outputs[1] == COVERAGE_TEMPLATE and outputs[4] is None, "something was deleted"),
                   (undeleted_count(outputs[0]) == 0, "a retirement was reported")))

    # What the API announces is kept when the page says the model is not free: a retirement matters more.
    result, calls, report, body, answers = run(
        vercel_page([("vendor/vc-one", False, "chat")] + others),
        vercel={"object": "list", "data": [vercel_model("vendor/vc-one", deprecated_at=1801112700000, free=False),
                                           vercel_model("vendor/vc-free-listed", free=False),
                                           vercel_model("vendor/vc-painter", "image", free=False)]})
    judged("a model that is announced to retire and no longer free says the retirement",
           first_wrong((found(result) == [("notice", "vendor/vc-one")], "findings %r" % found(result)),
                       ("expires on 2027-01-28" in report and "no longer flagged free" not in report, report)))

    # Retired is for what neither the API nor the page lists.
    gone = {"object": "list", "data": [vercel_model("vendor/vc-painter", "image", free=False)]}
    result, calls, report, body, answers = run(vercel_page([("vendor/vc-painter", False, "image")]), vercel=gone)
    outputs = apply_run(COVERAGE_TEMPLATE, answers, COVERAGE_KEYS)
    judged("an entry that neither the API nor the page lists is RETIRED, and the pull request deletes it",
           first_wrong((found(result) == [("retired", "vendor/vc-one")], "findings %r" % found(result)),
                       ("vercel_ai_gateway/vendor/vc-one" not in outputs[1], "the entry is still in the file"),
                       (undeleted_count(outputs[0]) == 0, "something was left to a person")))
    result, calls, report, body, answers = run(vercel_page([one, ("vendor/vc-painter", False, "image")]), vercel=gone)
    judged("an entry that only the page lists is no retirement: the models of the page are members too",
           first_wrong((found(result) == [], "findings %r" % found(result)),
                       (report_of(result)["members"] == 2, "members: %r" % report_of(result)["members"])))

    # A new free model, whatever its type, and the models that are not free. The API lists each of them: a free id
    # the page alone holds is a member, and no model to offer.
    fresh = [("vendor/vc-new-free", True, "chat"), ("vendor/vc-new-paid", False, "chat"),
             ("vendor/vc-new-embed", True, "embedding"), ("vendor/vc-new-voice", True, "speech"),
             ("vendor/vc-new-pic", True, "image"), ("vendor/vc-new-rank", True, "reranking"),
             ("vendor/vc-new-tool", True, "tool"), ("vendor/vc-new-guard", True, "chat"),
             ("vendor/vc-new-edit", True, "image")]
    page = vercel_page([one] + others + fresh + [("vendor/vc-page-only", True, "chat")])
    listed = {"object": "list", "data": coverage_answers()["vercel"]["data"] + [
        dict(vercel_model(identifier, "language" if kind == "chat" else kind),
             **({"modalities": {"input": ["text", "image"], "output": ["image"]}} if identifier == "vendor/vc-new-edit" else {}))
        for identifier, _, kind in fresh]}
    result, calls, report, body, answers = run(page, vercel=listed)
    judged("a free id the models page holds and the API does not list is a member, and no model to offer",
           first_wrong(("vendor/vc-page-only" not in {finding["id"] for finding in report_of(result)["findings"]},
                        "findings %r" % found(result)),
                       (report_of(result)["members"] == len(listed["data"]) + 1, "members: %r" % report_of(result)["members"])))
    free_section = body.split("## Nouveaux modèles gratuits")[1].split("\n## ")[0] if "## Nouveaux modèles gratuits" in body else ""
    new = {finding["id"]: finding for finding in report_of(result)["findings"] if finding["kind"] == "new"}
    judged("a new model the page flags free is NEW and free, with the usage its type gives, and one it flags false is not offered",
           first_wrong(
               (sorted(new) == ["vendor/vc-new-edit", "vendor/vc-new-embed", "vendor/vc-new-free", "vendor/vc-new-guard", "vendor/vc-new-pic",
                                "vendor/vc-new-rank", "vendor/vc-new-tool", "vendor/vc-new-voice"], "findings %r" % found(result)),
               (all(finding["free"] for finding in new.values()), "one is not free"),
               ([new[each]["usage"] for each in ("vendor/vc-new-free", "vendor/vc-new-embed", "vendor/vc-new-voice",
                                                 "vendor/vc-new-pic", "vendor/vc-new-rank", "vendor/vc-new-tool",
                                                 "vendor/vc-new-guard", "vendor/vc-new-edit")]
                == ["chat", "embeddings", "speech", "image", "rerank", "tool", "moderation", "image_edit"],
                "usages %r" % {key: value["usage"] for key, value in new.items()}),
               ("vercel_ai_gateway/vendor/vc-new-free: free -- usage: chat" in report, report),
               ("vc-new-paid" not in report and "vc-new-paid" not in body, "a model flagged false was offered"),
               ("- `vercel_ai_gateway/vendor/vc-new-free` :" in free_section, free_section),
               ("`availableToFreeTier`" in free_section, free_section),
               (exit_status(result) == 1, "the status")))
    finding = new["vendor/vc-new-free"]
    judged("a free Vercel AI Gateway model has its free tier read, so that only its ranking can be missing for it",
           first_wrong(
               (drift.FREE_CATALOGUES["vercel"] == "vercel.com/ai-gateway/models?freeTier=true", "its source"),
               ("vercel" in FREE_READABLE and drift.FREE_PAGES["vercel"][0] == drift.VERCEL_FREE_PAGE, "the tables"),
               ([what for what, _ in drift.missing_facts(result, "vercel", finding)] == ["ranking"],
                "missing %r" % drift.missing_facts(result, "vercel", finding))))
    proposals = drift.propose_additions(COVERAGE_TEMPLATE, result)
    judged("a new free Vercel AI Gateway model of a kind the workflow can write is proposed for the pull request of the models to verify, "
           "after its provider's last entry, and one it cannot place is left to a person",
           first_wrong(
               (finding.get("proposed") == "to_verify", "it is %r" % (finding.get("proposed") or finding.get("unproposed"))),
               ({"provider": "vercel", "id": "vendor/vc-new-free", "name": "vc-new-free"} in proposals["to_verify"]["items"],
                proposals["to_verify"]["items"]),
               ("model: vercel_ai_gateway/vendor/vc-new-free" in proposals["to_verify"]["text"], "the entry"),
               ('Proposed by the drift run on 2026-01-01: listed free by "vercel.com/ai-gateway/models?freeTier=true" that day.'
                in proposals["to_verify"]["text"], "the note"),
               ("vc-new-embed-vercel" in proposals["to_verify"]["text"] and "mode: embedding" in proposals["to_verify"]["text"],
                "the embedding model is not written with its mode"),
               ("vc-new-tool" not in proposals["to_verify"]["text"] and "vc-new-voice" not in proposals["to_verify"]["text"],
                "a model of a kind the workflow cannot place was written")))

    # A page the check cannot read is that provider's error, which the API's findings survive.
    api_notice = {"object": "list", "data": [vercel_model("vendor/vc-one", deprecated_at=1801112700000)]}
    html = vercel_page([one] + others)
    for purpose, page, wanted in (
            ("a page whose models carry no flag", vercel_page([one] + others, flag="free"), "answer"),
            ("a page with no models array", "<html><body>Models</body></html>", "answer"),
            ("a page whose flag is no boolean",
             vercel_page([("vendor/vc-one", True, "chat", {"availableToFreeTier": "true"})], decoys=False), "answer"),
            ("a page that repeats a model", vercel_page([one, one] + others, decoys=False), "answer"),
            ("a page that is no text", b"\xff\xfe" + html.encode(), "answer"),
            ("a page of a size nobody reads", " " * (drift.VERCEL_PAGE_LIMIT + 1), "answer"),
            ("a page that answers 503", http_error(503), "5xx"),
            ("a page that answers 403", http_error(403), "4xx"),
            ("a page nobody answers for", urllib.error.URLError("timed out"), "network"),
            ("a page behind a redirect", http_error(302), "3xx")):
        result, calls, report, body, answers = run(page, vercel=api_notice)
        vercel = report_of(result)
        judged("%s is an unreadable catalogue of the class %s, and what the API says stands" % (purpose, wanted),
               first_wrong(
                   (vercel["status"] == "error" and vercel["error"].startswith("its models page: "), "status %r %r" % (
                       vercel["status"], vercel.get("error"))),
                   (unreadable_providers(result) == [("vercel", wanted)], "unreadable %r" % unreadable_providers(result)),
                   (exit_status(result) == 2 and not is_complete(result), "the status"),
                   (found(result) == [("notice", "vendor/vc-one")]
                    and "expires on 2027-01-28" in report, "the API's notice is gone: %s" % report),
                   ("no longer flagged free" not in report, "a notice came from a page nobody read"),
                   (all(report_of(result, other)["status"] == "read" for other in ("nvidia", "kilo", "requesty")),
                    "another provider was lost")))
    outputs = apply_run(COVERAGE_TEMPLATE, coverage_answers(vercel_page=b"nothing here", vercel=gone), COVERAGE_KEYS)
    judged("a page that cannot be read leaves an entry the API does not list as a NOTICE, since the page lists models the API "
           "omits, and nothing is deleted",
           first_wrong(
               (sorted((finding["kind"], finding["id"]) for finding in report_of(outputs[0])["findings"])
                == [("notice", "vendor/vc-one")], "findings %r" % report_of(outputs[0])["findings"]),
               ("not listed; its models page" in outputs[2] and "so the absence is not a retirement" in outputs[2], outputs[2]),
               (outputs[1] == COVERAGE_TEMPLATE and outputs[4] is None, "something was deleted"),
               (exit_status(outputs[0]) == 2, "the status")))

    # The read must not match text outside the objects of the "models" array.
    page = vercel_page([("vendor/vc-one", False, "chat")] + others)
    result, calls, report, body, answers = run(page)
    outside = ("vendor/vc-outside", "vendor/vc-nested", "vendor/vc-not-a-record", "vendor/vc-string-flag", "vendor/vc-markup")
    judged("the flag written in a text, in markup, in a nested object, in another object and in a models array of no model counts for nothing",
           first_wrong(
               (page.count("availableToFreeTier") >= 6, "the page has no decoy"),
               (all(each not in report for each in outside), report),
               (found(result) == [("notice", "vendor/vc-one")], "findings %r" % found(result)),
               (report_of(result)["members"] == 3 and report_of(result)["candidates"] == 0,
                "members %r, candidates %r" % (report_of(result)["members"], report_of(result)["candidates"]))))
    records = drift.read_vercel_page(page)
    judged("the page's reader keeps the id, the flag and the type of each model of the array, and no other",
           first_wrong((sorted(records) == ["vendor/vc-free-listed", "vendor/vc-one", "vendor/vc-painter"],
                        "records %r" % sorted(records)),
                       (records["vendor/vc-one"][:2] == (False, "chat"), "one: %r" % (records["vendor/vc-one"],)),
                       (records["vendor/vc-painter"][1] == "image", "painter: %r" % (records["vendor/vc-painter"],))))
    first = vercel_page([one], decoys=False)
    judged("a page that streams the models array across two scripts is read as one text",
           first_wrong((len(drift.VERCEL_CHUNK.findall(first)) == 2, "the chunks"),
                       (sorted(drift.read_vercel_page(first)) == ["vendor/vc-one"], "the records")))
    return failures


INCOMPLETE_BLOCK = """\
  - model_name: zai-flash
    litellm_params:
      model: zai/glm-9-flash
      litellm_credential_name: "zai"

  # Served, but not routed to: selftest, set aside.
  # - model_name: zai-flash-old
  #   litellm_params:
  #     model: zai/glm-8-flash
  #     litellm_credential_name: "zai"

  # drift-ignore: zai/glm-9-pro -- selftest: looked at and turned down

"""
INCOMPLETE_TEMPLATE = SELFTEST_TEMPLATE.replace(
    "  - model_name: local\n", INCOMPLETE_BLOCK + "  - model_name: local\n", 1)


# The same without the commented-out entry, for the runs where nothing but an active one is absent.
INCOMPLETE_ACTIVE_TEMPLATE = INCOMPLETE_TEMPLATE.replace(
    INCOMPLETE_BLOCK, INCOMPLETE_BLOCK.split("  # Served, but not routed to")[0]
    + "  # drift-ignore: zai/glm-9-pro -- selftest: looked at and turned down\n\n", 1)
assert "glm-8-flash" not in INCOMPLETE_ACTIVE_TEMPLATE and "zai/glm-9-flash" in INCOMPLETE_ACTIVE_TEMPLATE


def incomplete_catalogue_cases():
    """(what the case proves, template, answers, a check on (result, new_text, report, summary, pr,
    commit) returning None when it holds and why not otherwise, the exit status expected)."""
    def changed(**replaced):
        answers = selftest_answers()
        answers.update(replaced)
        return answers

    # Z AI's catalogue lists a model of its own and none of the two the file holds for it, or one of them.
    zai_omitting = {"object": "list", "data": [{"id": "glm-9-pro"}]}
    zai_listing = {"object": "list", "data": [{"id": "glm-9-pro"}, {"id": "glm-9-flash"}]}
    completion = (200, {"id": "selftest", "choices": [{"index": 0, "finish_reason": "length"}]})

    def kinds(result, provider):
        return sorted((finding["kind"], finding["id"]) for report in result["providers"]
                      if report["name"] == provider for finding in report["findings"])

    def probes(answers):
        return answers.get("probe_requests", [])

    def one_probe_of(model):
        """A check that exactly one probe went out, for "model", in the shape the provider documents."""
        def check(answers):
            made = probes(answers)
            if len(made) != 1:
                return "%d probes, expected one" % len(made)
            url, headers, data = made[0]
            body = json.loads(data)
            if url != "https://api.z.ai/api/paas/v4/chat/completions":
                return "the probe went to %s" % url
            if body != {"model": model, "messages": [{"role": "user", "content": "hi"}], "max_tokens": 1}:
                return "the probe's body is %r" % body
            if headers.get("Authorization") != "Bearer selftest-zai-key-SECRET":
                return "the probe does not carry the key the run holds"
            if headers.get("Content-Type") != "application/json":
                return "the probe is not sent as JSON"
            return None
        return check

    def served_quietly(answers, model="glm-9-flash"):
        def check(result, new_text, report, summary, pr, commit):
            if kinds(result, "zai") != []:
                return "Z AI findings are %r" % kinds(result, "zai")
            if new_text != INCOMPLETE_ACTIVE_TEMPLATE or pr is not None:
                return "the file was changed"
            if one_probe_of(model)(answers) is not None:
                return one_probe_of(model)(answers)
            if "SERVED   " not in report or "zai/%s" % model not in report.split("SERVED   ")[1]:
                return "the report does not carry the served line: %s" % report
            if "## Absents de la liste, mais toujours servis" not in summary:
                return "the summary does not carry the served section"
            if "NOTICE" in report or "RETIRED  " in report:
                return "the report carries a finding"
            return None
        return check

    def served(answer):
        answers = changed(zai=zai_omitting, probes={"glm-9-flash": answer})
        return (answers, served_quietly(answers))

    # 1 and 2: the probe says served.
    cases = []
    for label, answer in (("HTTP 200", completion), ("429 with the overload code 1305", zai_error(1305, 429)),
                          ("429 with the balance code 1113", zai_error(1113, 429)),
                          ("429 with no body to read", 429)):
        answers, check = served(answer)
        cases.append(("an active Z AI entry its list omits, to which the probe answers %s, is served: no finding, "
                      "no deletion, one quiet line in the report and the summary, and the run exits 0" % label,
                      INCOMPLETE_ACTIVE_TEMPLATE, answers, check, 0))

    # The page that lists the model free settles it first, and no request is made.
    listed_free = changed(zai=zai_omitting, zai_pricing=ZAI_PRICING.replace(
        "| GLM-8-Flash | Free | Free | Free | Free |", "| GLM-8-Flash | \\$1 | \\$1 | \\$1 | \\$1 |"))

    def settled_by_the_page(result, new_text, report, summary, pr, commit):
        if kinds(result, "zai") != []:
            return "Z AI findings are %r" % kinds(result, "zai")
        if probes(listed_free):
            return "a probe was made for a model its pricing page lists free"
        if new_text != INCOMPLETE_ACTIVE_TEMPLATE or pr is not None:
            return "the file was changed"
        if "SERVED   " not in report or "zai/glm-9-flash" not in report.split("SERVED   ")[1]:
            return "the report does not carry the served line: %s" % report
        if "## Absents de la liste, mais toujours servis" not in summary or "`zai/glm-9-flash`" not in summary:
            return "the summary does not carry the served section"
        return None
    cases.append(("an active Z AI entry its list omits but its pricing page lists free is served with no request "
                  "made at all, and the run exits 0", INCOMPLETE_ACTIVE_TEMPLATE, listed_free, settled_by_the_page, 0))

    # The page unreadable that run: the probe is the fallback, whatever the page would have said.
    no_page = changed(zai=zai_omitting, zai_pricing=http_error(500), probes={"glm-9-flash": completion})

    def fallback_to_the_probe(result, new_text, report, summary, pr, commit):
        if kinds(result, "zai") != []:
            return "Z AI findings are %r" % kinds(result, "zai")
        if "its pricing page: HTTP 500" not in report:
            return "the unreadable page is not reported: %s" % report
        return one_probe_of("glm-9-flash")(no_page)
    cases.append(("a pricing page that could not be read that run leaves the probe to settle an omitted entry; "
                  "the page's failure is still that provider's error", INCOMPLETE_ACTIVE_TEMPLATE, no_page,
                  fallback_to_the_probe, 2))

    # 3: the documented unknown model is a retirement, deleted like the others.
    unknown = changed(zai=zai_omitting, probes={"glm-9-flash": zai_error(1211, 400)})

    def retired_by_the_probe(result, new_text, report, summary, pr, commit):
        if kinds(result, "zai") != [("retired", "glm-9-flash")]:
            return "Z AI findings are %r" % kinds(result, "zai")
        if "zai/glm-9-flash" in new_text or "model_name: zai-flash\n" in new_text:
            return "the entry is still in the file"
        if pr is None or "`zai/glm-9-flash`" not in pr:
            return "the deletion pull request does not name it"
        if undeleted_count(result) != 0:
            return "the deletion was left to a person"
        return one_probe_of("glm-9-flash")(unknown)
    cases.append(("an active Z AI entry its list omits, to which the probe answers 400 with the documented "
                  "unknown-model code 1211, is RETIRED and deleted under --apply",
                  INCOMPLETE_ACTIVE_TEMPLATE, unknown, retired_by_the_probe, 1))

    # 4: every other answer settles nothing.
    for label, answer, said in (
            ("401 with an authentication code", zai_error(1000, 401), "HTTP 401, code 1000"),
            ("a 500 with no body", 500, "HTTP 500"),
            ("a 502 with a body that is no JSON", (502, b"<html>bad gateway</html>"), "HTTP 502"),
            ("400 with a parameter code, which speaks of the call and not the model", zai_error(1210, 400),
             "HTTP 400, code 1210"),
            ("400 with a code its documentation does not list", zai_error(9999, 400), "HTTP 400, code 9999"),
            ("400 with the right code and the wrong status", zai_error(1211, 403), "HTTP 403, code 1211"),
            ("a 200 that is no completion", (200, b"not json"), "HTTP 200 with an answer that is not a completion"),
            ("a 200 whose body is an error", (200, {"error": {"code": "1211"}}),
             "HTTP 200 with an answer that is not a completion"),
            ("a timeout", urllib.error.URLError(TimeoutError("timed out")), "network error: timed out"),
            ("a connection that is reset", ConnectionResetError("reset"), "network error: ConnectionResetError"),
            ("a code that is no number, which is not shown", (400, {"error": {"code": "SECRET-IN-A-CODE"}}),
             "HTTP 400")):
        answers = changed(zai=zai_omitting, probes={"glm-9-flash": answer})

        def settles_nothing(result, new_text, report, summary, pr, commit, answers=answers, said=said):
            if kinds(result, "zai") != [("notice", "glm-9-flash")]:
                return "Z AI findings are %r" % kinds(result, "zai")
            if new_text != INCOMPLETE_ACTIVE_TEMPLATE or pr is not None:
                return "the file was changed"
            if undeleted_count(result) != 0:
                return "something is counted as a deletion left to a person"
            for text, needle in ((report, "could not settle it (%s)" % said),
                                 (summary, "n'a pas tranché (%s)" % said)):
                if needle not in text:
                    return "%r is not said: %s" % (needle, text)
            for text in (report, summary):
                if "SECRET" in text.replace("selftest-zai-key-SECRET", ""):
                    return "a word of the answer reached the output"
                if "selftest-zai-key-SECRET" in text:
                    return "the key reached the output"
            if "SERVED   " in report:
                return "it is reported as served"
            return one_probe_of("glm-9-flash")(answers)
        cases.append(("an active Z AI entry its list omits, to which the probe answers %s, stays a NOTICE saying "
                      "what the probe answered, and the file is unchanged" % label,
                      INCOMPLETE_ACTIVE_TEMPLATE, answers, settles_nothing, 1))

    # 5: a commented-out entry is never asked about.
    commented_only = changed(zai=zai_listing)

    def commented_not_asked(result, new_text, report, summary, pr, commit):
        if kinds(result, "zai") != [("notice", "glm-8-flash")]:
            return "Z AI findings are %r" % kinds(result, "zai")
        if probes(commented_only):
            return "a probe was made for a commented-out entry"
        if new_text != INCOMPLETE_TEMPLATE:
            return "the file was changed"
        if "a commented-out entry is never asked about" not in report:
            return "the report does not say so: %s" % report
        if "une entrée commentée n'est jamais interrogée" not in summary:
            return "the summary does not say so"
        return None
    cases.append(("a commented-out Z AI entry its list omits is a NOTICE, and no probe is made for it",
                  INCOMPLETE_TEMPLATE, commented_only, commented_not_asked, 1))

    # The active and the commented-out entry together: only the active one is asked about.
    both = changed(zai=zai_omitting, probes={"glm-9-flash": completion})

    def only_the_active_asked(result, new_text, report, summary, pr, commit):
        if kinds(result, "zai") != [("notice", "glm-8-flash")]:
            return "Z AI findings are %r" % kinds(result, "zai")
        return one_probe_of("glm-9-flash")(both)
    cases.append(("with an active and a commented-out entry both omitted, only the active one is asked about",
                  INCOMPLETE_TEMPLATE, both, only_the_active_asked, 1))

    # An empty list is a failed read: nothing is asked.
    emptied = changed(zai={"object": "list", "data": []})

    def empty_asks_nothing(result, new_text, report, summary, pr, commit):
        if probes(emptied):
            return "a probe was made on a list that holds nothing"
        if new_text != INCOMPLETE_ACTIVE_TEMPLATE:
            return "the file was changed"
        return None
    cases.append(("a Z AI list that holds nothing is a failed read, and asks nothing",
                  INCOMPLETE_ACTIVE_TEMPLATE, emptied, empty_asks_nothing, 1))

    # A provider outside the set: no probe, RETIRED as before, and deleted beside Z AI's served entry.
    outside = changed(zai=zai_omitting, groq=GROQ_WITHOUT_FAST, probes={"glm-9-flash": completion})

    def others_still_retired(result, new_text, report, summary, pr, commit):
        if kinds(result, "groq") != [("retired", "vendor/fast")]:
            return "Groq findings are %r" % kinds(result, "groq")
        if "groq/vendor/fast" in new_text:
            return "Groq's retired entry was not deleted"
        if "zai/glm-9-flash" not in new_text:
            return "the Z AI entry was deleted"
        if "NOT DELETED" in report:
            return "a finding was left to a person"
        return one_probe_of("glm-9-flash")(outside)
    cases.append(("the same absence for a provider outside the set is still RETIRED and deleted, with no probe "
                  "of it, beside Z AI's served entry",
                  INCOMPLETE_ACTIVE_TEMPLATE, outside, others_still_retired, 1))

    # The pricing page: a second source of NEW free models.
    priced = changed(zai={"object": "list", "data": [{"id": "glm-9-pro"}, {"id": "glm-9-flash"},
                                                      {"id": "glm-9-paid"}]},
                     zai_pricing=ZAI_PRICING.replace(
                         "| GLM-9-Flash | Free | Free | Free | Free |",
                         "| GLM-9-Flash | Free | Free | Free | Free |\n| GLM-7-Flash | Free | Free | Free | Free |"))

    def pricing_gives_new(result, new_text, report, summary, pr, commit):
        found = kinds(result, "zai")
        if found != [("new", "glm-7-flash"), ("new", "glm-8-flash"), ("new", "glm-9-paid")]:
            return "Z AI findings are %r" % found
        if new_text != INCOMPLETE_ACTIVE_TEMPLATE:
            return "the file was changed"
        if "zai/glm-7-flash: free" not in report or "zai/glm-9-paid: to examine" not in report:
            return "the model only the pricing page names is not offered, or not as free: %s" % report
        if summary.count("listed free on its pricing page") != 2 or "`glm-9-paid`" in summary.split(
                "listed free on its pricing page")[0].rsplit("\n", 1)[-1]:
            return "the pricing page's label is not carried by exactly the models it names"
        return None
    cases.append(("the free models Z AI's pricing page tables are offered as NEW, free, the list's own and the ones "
                  "it omits, and the one it prices is to examine",
                  INCOMPLETE_ACTIVE_TEMPLATE, priced, pricing_gives_new, 1))

    # The page unreadable: that provider's error, never a deletion.
    for label, page, said in (
            ("an HTTP error", http_error(500), "its pricing page: HTTP 500"),
            ("a page with no table of prices", "# Pricing\n\nNothing tabled here.\n",
             "its pricing page: the pricing page holds no table of prices this check reads")):
        broken = changed(zai=zai_omitting, zai_pricing=page, probes={"glm-9-flash": zai_error(1211, 400)})

        def pricing_error(result, new_text, report, summary, pr, commit, said=said):
            zai = next(entry for entry in result["providers"] if entry["name"] == "zai")
            if zai["status"] != "error" or said not in report:
                return "the page's failure is not the provider's error: %s" % report
            if not zai.get("error_class"):
                return "no class of error"
            return None

        cases.append(("Z AI's pricing page unreadable (%s) is that provider's error, and the list's own findings "
                      "stand" % label, INCOMPLETE_ACTIVE_TEMPLATE, broken, pricing_error, 2))
    return tuple(cases)


SHEET_TEMPLATE = """\
model_list:
  - model_name: sheet-openrouter
    model_info:
      max_input_tokens: 131072
      max_output_tokens: 8192
      supports_vision: false
    litellm_params:
      model: openrouter/vendor/one:free
      api_key: "os.environ/OPENROUTER_API_KEY_SELFTEST"

  - model_name: sheet-gemini
    model_info:
      max_input_tokens: 1048576
      max_output_tokens: 65536
      supports_vision: true
    litellm_params:
      model: gemini/gemini-9-flash
      api_key: "os.environ/GEMINI_API_KEY_SELFTEST"

  - model_name: sheet-mistral
    model_info:
      max_input_tokens: 128000
      max_output_tokens: 4096
      supports_vision: false
    litellm_params:
      model: mistral/mistral-large-latest
      api_key: "os.environ/MISTRAL_API_KEY_SELFTEST"

  - model_name: sheet-groq
    model_info:
      max_input_tokens: 32768
      max_output_tokens: 8192
      supports_vision: false
    litellm_params:
      model: groq/vendor/fast
      api_key: "os.environ/GROQ_API_KEY_SELFTEST"

  - model_name: sheet-cloudflare
    model_info:
      max_input_tokens: 128000
      supports_vision: true
    litellm_params:
      model: cloudflare/@cf/vendor/seeing-9
      api_key: "os.environ/CLOUDFLARE_API_KEY_SELFTEST"

  - model_name: no-sheet
    litellm_params:
      model: openrouter/vendor/paid-one
      api_key: "os.environ/OPENROUTER_API_KEY_SELFTEST"
"""


def sheet_answers(openrouter=None, gemini=None, mistral=None, groq=None, cloudflare=None):
    """The catalogues of a run that list exactly the models of SHEET_TEMPLATE, each as the arguments say (a dict
    of what that model states)."""
    answers = {name: {"data": []} for name, *_ in PROVIDERS}
    # The two whose answer is the list alone, with no "data" object around it.
    answers["inpherio"] = answers["typhoon"] = []
    answers["openrouter"] = {"data": [
        dict(openrouter_model("vendor/one:free"), **(openrouter or {})),
        openrouter_model("vendor/paid-one", price="0.000001", outputs=("text",)),
    ]}
    answers["gemini"] = [{"models": [dict({"name": "models/gemini-9-flash",
                                           "supportedGenerationMethods": ["generateContent"]}, **(gemini or {}))]}]
    answers["mistral"] = {"data": [dict({"id": "mistral-large-2609", "aliases": ["mistral-large-latest"],
                                         "capabilities": {"completion_chat": True}}, **(mistral or {}))]}
    answers["groq"] = {"data": [dict({"id": "vendor/fast", "active": True}, **(groq or {}))]}
    answers["cloudflare"] = [{"result": [dict(cloudflare_model("@cf/vendor/seeing-9"), **(cloudflare or {}))],
                              "success": True}]
    # Voyage AI's pages are read with no key, and a page with no row is a failed read: they list a retired model only,
    # which proposes nothing, as the others list nothing.
    answers.update(voyage_pages(lifecycle=voyage_lifecycle(("voyage-gone", "Retired", "2025-01-01", None))))
    return answers


def sheet_listing(template=SHEET_TEMPLATE, environment=SELFTEST_KEYS, **states):
    """The result, the text report and the summary of a run on "template" whose catalogues are sheet_answers."""
    result = run_online(template, environment, canned_opener(sheet_answers(**states), []), "2026-01-01")
    return result, render_text(result, "selftest"), render_summary(result, "selftest")


# What each catalogue of SHEET_TEMPLATE states of its model, the sheet of the template exactly.
SHEET_FULL = dict(
    openrouter={"context_length": 131072, "top_provider": {"max_completion_tokens": 8192},
                "architecture": {"output_modalities": ["text"], "input_modalities": ["text"]}},
    gemini={"inputTokenLimit": 1048576, "outputTokenLimit": 65536},
    mistral={"max_context_length": 128000, "capabilities": {"completion_chat": True, "vision": False}},
    groq={"context_window": 32768},
    cloudflare={"properties": [{"property_id": "context_window", "value": "128000"},
                               {"property_id": "vision", "value": "true"}]})


def run_sheet_cases():
    """The sheets of the entries against what their catalogues state: a matching sheet gives no line, a different
    window, longest answer or image flag each give one that names the entry, the field and both values, and a field
    a catalogue does not state, or an entry that declares no sheet, gives none. A report, never a finding."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    listing = sheet_listing

    def lines(result):
        return sorted((difference["name"], difference["field"], difference["declared"], difference["listed"])
                      for difference in result["sheets"])

    full = SHEET_FULL

    result, text, body = listing(**full)
    judged("a sheet that matches its catalogue gives no line",
           first_wrong((result["sheets"] == [], "differences %r" % result["sheets"]),
                       ("SHEET " not in text, "the report has a section"),
                       ("## Fiches" not in body, "the summary has a section"),
                       (exit_status(result) == 0, "the status is %d" % exit_status(result))))

    other = dict(full, openrouter=dict(full["openrouter"], context_length=262144))
    result, text, body = listing(**other)
    judged("a different context window gives a line naming the entry, the field and both values",
           first_wrong((lines(result) == [("sheet-openrouter", "max_input_tokens", 131072, 262144)],
                        "differences %r" % lines(result)),
                       ("sheet-openrouter (openrouter/vendor/one:free): max_input_tokens: declared here 131072, "
                        "catalogue says 262144" in text, "the report: %s" % text),
                       ("## Fiches qui diffèrent du catalogue" in body, "the summary has no section"),
                       ("- `sheet-openrouter` (`openrouter/vendor/one:free`) : `max_input_tokens` vaut `131072` "
                        "ici et `262144` au catalogue" in body, "the summary line: %s" % body)))

    other = dict(full, gemini={"inputTokenLimit": 1048576, "outputTokenLimit": 8192})
    result, text, body = listing(**other)
    judged("a different longest answer gives a line naming the entry, the field and both values",
           first_wrong((lines(result) == [("sheet-gemini", "max_output_tokens", 65536, 8192)],
                        "differences %r" % lines(result)),
                       ("`max_output_tokens` vaut `65536` ici et `8192` au catalogue" in body, body)))

    other = dict(full, mistral={"max_context_length": 128000,
                                "capabilities": {"completion_chat": True, "vision": True}},
                 cloudflare={"properties": [{"property_id": "context_window", "value": "128000"}]})
    result, text, body = listing(**other)
    judged("a different image flag gives a line naming the entry, the field and both values",
           first_wrong((lines(result) == [("sheet-mistral", "supports_vision", False, True)],
                        "differences %r" % lines(result)),
                       ("supports_vision: declared here false, catalogue says true" in text, text),
                       ("`supports_vision` vaut `false` ici et `true` au catalogue" in body, body)))

    other = dict(full, cloudflare={"properties": [{"property_id": "context_window", "value": "24000"},
                                                  {"property_id": "vision", "value": "false"}]})
    result, _, _ = listing(**other)
    judged("a Cloudflare window is read from its string property, and its vision property when it is there",
           None if lines(result) == [("sheet-cloudflare", "max_input_tokens", 128000, 24000),
                                     ("sheet-cloudflare", "supports_vision", True, False)]
           else "differences %r" % lines(result))

    result, text, body = listing(
        openrouter={"context_length": 0, "top_provider": {"max_completion_tokens": None},
                    "architecture": {"output_modalities": ["text"], "input_modalities": []}},
        gemini={}, mistral={"capabilities": {"completion_chat": True}}, groq={},
        cloudflare={"properties": []})
    judged("a catalogue that states nothing for a field leaves it unchecked, 0 and an empty list included",
           first_wrong((result["sheets"] == [], "differences %r" % result["sheets"]),
                       ("## Fiches" not in body, body)))

    result, _, _ = listing(**dict(full, gemini={"inputTokenLimit": 1048576, "outputTokenLimit": 65536,
                                                "supportedGenerationMethods": ["generateContent"]}))
    judged("a field its provider has no name for (Gemini's images, Groq's longest answer) is never compared",
           None if result["sheets"] == [] else "differences %r" % result["sheets"])

    result, _, _ = listing(openrouter=dict(
        full["openrouter"], context_length=1, top_provider={"max_completion_tokens": 1},
        architecture={"output_modalities": ["text"], "input_modalities": ["text", "image"]}),
        **{key: value for key, value in full.items() if key != "openrouter"})
    judged("an entry that declares no sheet gives no line, whatever its catalogue states",
           first_wrong((all(difference["name"] != "no-sheet" for difference in result["sheets"]),
                        "differences %r" % lines(result)),
                       (len(result["sheets"]) == 3, "differences %r" % lines(result))))

    result, text, body = listing(**dict(full, openrouter=dict(full["openrouter"], context_length=262144)))
    findings = [finding for report in result["providers"] for finding in report["findings"]]
    judged("a difference of sheets is a report and no finding: status, findings and the verdict do not move",
           first_wrong((findings == [], "findings %r" % findings),
                       (exit_status(result) == 0, "the status is %d" % exit_status(result)),
                       (undeleted_count(result) == 0 and is_complete(result), "the deletions or the coverage moved"),
                       ("Aucune dérive." in body, "the verdict moved"),
                       ("0 finding(s)" in text and "1 sheet difference(s), which are no finding." in text, text)))

    return failures


# What every catalogue of SHEET_TEMPLATE states otherwise than the template: each of the five sheets that can
# differ does.
SHEET_OTHER = dict(
    openrouter=dict(SHEET_FULL["openrouter"], context_length=262144),
    gemini={"inputTokenLimit": 1048576, "outputTokenLimit": 8192},
    mistral={"max_context_length": 128000, "capabilities": {"completion_chat": True, "vision": True}},
    groq=SHEET_FULL["groq"],
    cloudflare={"properties": [{"property_id": "context_window", "value": "24000"},
                               {"property_id": "vision", "value": "false"}]})
SHEET_OTHER_TEXT = (
    ("      max_input_tokens: 131072\n      max_output_tokens: 8192\n",
     "      max_input_tokens: 262144\n      max_output_tokens: 8192\n"),
    ("      max_input_tokens: 1048576\n      max_output_tokens: 65536\n",
     "      max_input_tokens: 1048576\n      max_output_tokens: 8192\n"),
    ("      max_output_tokens: 4096\n      supports_vision: false\n",
     "      max_output_tokens: 4096\n      supports_vision: true\n"),
    ("      max_input_tokens: 128000\n      supports_vision: true\n",
     "      max_input_tokens: 24000\n      supports_vision: false\n"))
SHEET_ENTRY = ("  - model_name: sheet-openrouter\n    model_info:\n      max_input_tokens: 131072\n"
               "      max_output_tokens: 8192\n      supports_vision: false\n    litellm_params:\n"
               "      model: openrouter/vendor/one:free\n      api_key: \"os.environ/OPENROUTER_API_KEY_SELFTEST\"\n")


def sheet_difference(name="sheet-openrouter", field="max_input_tokens", declared=131072, listed=262144,
                     provider="openrouter", identifier="vendor/one:free"):
    return {"provider": provider, "id": identifier, "name": name, "field": field, "declared": declared,
            "listed": listed}


def run_sheet_rewrite_cases():
    """The pull request of the sheet corrections, on the script's side: the rewrite changes exactly the values
    that differ, refuses what it cannot rewrite as plain text and says why, reads each result back, leaves the
    file alone when nothing differs, flags what CI will refuse, writes the files the workflow takes over, and
    never changes the status of the run."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    def changed_lines(before, after):
        return [number + 1 for number, (old, new) in enumerate(zip(before.splitlines(), after.splitlines()))
                if old != new]

    def reason_codes(outcomes):
        return [outcome["reason"][0] if outcome["status"] == "refused" else outcome["status"]
                for outcome in outcomes]

    expected = edited(SHEET_TEMPLATE, SHEET_OTHER_TEXT, "the sheets that differ")
    result, _, _ = sheet_listing(**SHEET_OTHER)
    proposal = drift.propose_sheets(SHEET_TEMPLATE, result, None)
    before_template, _ = read_template(SHEET_TEMPLATE)
    after_template, after_problems = read_template(proposal.get("text", ""))
    judged("the rewrite changes exactly the values that differ, each on its own line, and nothing else",
           first_wrong((proposal["changes"] == 5 and proposal["left"] == 0,
                        "changes %r, left %r" % (proposal["changes"], proposal["left"])),
                       (proposal.get("text") == expected, "the text is not the expected one:\n%s" % "\n".join(
                           difflib.unified_diff(expected.splitlines(), proposal.get("text", "").splitlines(),
                                                "expected", "got", lineterm="", n=0))),
                       (len(changed_lines(SHEET_TEMPLATE, proposal["text"])) == 5, "other lines changed"),
                       (after_template is not None and not after_problems, "the result breaks a rule: %r" % after_problems),
                       (all(difference["rewrite"]["status"] == "applied" and difference["rewrite"]["line"]
                            for difference in result["sheets"]), "a difference is not marked applied"),
                       (exit_status(result) == 0, "the status is %d" % exit_status(result))))

    again, _, _ = sheet_listing(**SHEET_FULL)
    nothing = drift.propose_sheets(SHEET_TEMPLATE, again, None)
    same_text, same_outcomes = drift.apply_sheets(SHEET_TEMPLATE, [])
    judged("a file whose every sheet matches is left alone, and nothing is proposed",
           first_wrong((nothing["changes"] == 0 and nothing["left"] == 0 and nothing["complete"] is True,
                        "the proposal is %r" % {key: nothing[key] for key in ("changes", "left", "complete")}),
                       ("text" not in nothing and "body" not in nothing and "commit" not in nothing,
                        "a text was written"),
                       (same_text == SHEET_TEMPLATE and same_outcomes == [], "the file moved")))

    # What it will not write by editing text, each said with its reason, the others still being made.
    def variant(old, new, purpose):
        return edited(SHEET_TEMPLATE, [(old, new)], purpose)

    window, first_entry = "      max_input_tokens: 131072\n", SHEET_ENTRY
    cases = (
        ("a value written through Jinja", variant(window, "      max_input_tokens: {{ 131072 }}\n", "jinja"), "jinja"),
        ("an entry inside a loop",
         variant(first_entry, "{% for each in [1] %}\n" + first_entry + "{% endfor %}\n", "loop"), "loop"),
        ("an entry in the else of a block",
         variant(first_entry, "{% if not Artificial_Intelligence_LiteLLM_OpenRouter_API_key %}\n{% else %}\n"
                 + first_entry + "{% endif %}\n", "else"), "branch"),
        ("a line that a block of the entry makes conditional",
         variant(window, "{% if Artificial_Intelligence_LiteLLM_OpenRouter_API_key %}\n" + window + "{% endif %}\n",
                 "conditional"), "conditional"),
        ("a model_info written in flow style",
         variant("    model_info:\n      max_input_tokens: 131072\n      max_output_tokens: 8192\n"
                 "      supports_vision: false\n", "    model_info: {max_input_tokens: 131072}\n", "flow"),
         "unlocated"))
    for purpose, text, code in cases:
        got, _, _ = sheet_listing(template=text, **SHEET_OTHER)
        made = drift.propose_sheets(text, got, None)
        by_name = {(difference["name"], difference["field"]): difference["rewrite"] for difference in got["sheets"]}
        refused = by_name.get(("sheet-openrouter", "max_input_tokens"))
        judged("%s is left to a person, with its reason, and the other values are still written" % purpose,
               first_wrong((refused is not None and refused["status"] == "refused" and refused["reason"][0] == code,
                            "the outcome is %r" % [refused and (refused["status"], refused["reason"])]),
                           (made["left"] >= 1 and made["changes"] >= 3, "changes %d, left %d" % (made["changes"], made["left"])),
                           (changed_lines(text, made["text"]) and "262144" not in made["text"],
                            "the value that cannot be rewritten was written"),
                           ("### Écarts que le workflow n'a pas réécrits" in made["body"]
                            and drift.SHEET_REFUSALS[code] in made["body"], "the body does not say why"),
                           (drift.REVIEW_HEADING in made["body"].splitlines(),
                            "the body has no section that holds the automatic merge back"),
                           ("à corriger à la main : %s" % drift.SHEET_REFUSALS[code]
                            in render_summary(got, "selftest"), "the summary does not say why")))

    yes = variant("      supports_vision: false\n    litellm_params:\n      model: openrouter/vendor/one:free\n",
                  "      supports_vision: no\n    litellm_params:\n      model: openrouter/vendor/one:free\n", "form")
    got, _, _ = sheet_listing(template=yes, openrouter=dict(SHEET_FULL["openrouter"], architecture={
        "output_modalities": ["text"], "input_modalities": ["text", "image"]}))
    new_text, outcomes = drift.apply_sheets(yes, got["sheets"])
    judged("a flag written in another form than true or false is left to a person",
           first_wrong((reason_codes(outcomes) == ["form"], "outcomes %r" % reason_codes(outcomes)),
                       (new_text == yes, "the file moved")))

    undeclared = sheet_difference(name="no-sheet", field="max_output_tokens", declared=1, listed=5)
    absent = sheet_difference(name="nowhere")
    missing = sheet_difference(name="sheet-cloudflare", field="max_output_tokens", declared=1, listed=5,
                               provider="cloudflare", identifier="@cf/vendor/seeing-9")
    new_text, outcomes = drift.apply_sheets(SHEET_TEMPLATE, [undeclared, absent, missing])
    judged("a field the entry does not declare is never added, nor a line written for an entry the file lacks",
           first_wrong((reason_codes(outcomes) == ["unlocated"] * 3, "outcomes %r" % reason_codes(outcomes)),
                       (new_text == SHEET_TEMPLATE, "the file moved")))

    # Read back: the result must be the original with exactly those values changed.
    template, problems = read_template(SHEET_TEMPLATE)
    original = (template, problems)
    good = SHEET_TEMPLATE.replace(window, "      max_input_tokens: 262144\n", 1)
    change = {"line": 3, "name": "sheet-openrouter", "field": "max_input_tokens", "value": 262144}
    other_line = good.replace("      max_output_tokens: 65536\n", "      max_output_tokens: 1\n", 1)
    judged("a result that is the original with those values changed reads back",
           None if drift.verify_sheets(SHEET_TEMPLATE, original, good, [change]) is None
           else drift.verify_sheets(SHEET_TEMPLATE, original, good, [change]))
    for purpose, new, changes, needle in (
            ("another line changed too", other_line, [change], "other lines than the ones rewritten"),
            ("a value that is not the one asked for", good, [dict(change, value=5)], "does not read back"),
            ("a line fewer", good.replace("      supports_vision: false\n", "", 1), [change],
             "does not have the lines"),
            ("a line that now holds a Jinja delimiter",
             SHEET_TEMPLATE.replace(window, "      max_input_tokens: {5}\n", 1), [change], "Jinja delimiter"),
            ("a result that is not YAML any more", SHEET_TEMPLATE.replace(window, "      max_input_tokens: [\n", 1),
             [change], "the result is not readable"),
            ("a change for an entry with no model_info", good, [dict(change, name="no-sheet")],
             "no model_info mapping")):
        problem = drift.verify_sheets(SHEET_TEMPLATE, original, new, changes)
        judged("the read-back refuses %s" % purpose,
               None if problem and needle in problem else "answered %r, expected %r" % (problem, needle))
    kept = drift.verify_sheets
    try:
        drift.verify_sheets = lambda *arguments: "made up for the case"
        new_text, outcomes = drift.apply_sheets(SHEET_TEMPLATE, [sheet_difference()])
    finally:
        drift.verify_sheets = kept
    judged("a rewrite that does not read back is not made, and the file stays as it was",
           first_wrong((new_text == SHEET_TEMPLATE, "the file moved"),
                       (outcomes[0]["status"] == "refused" and outcomes[0]["reason"][0] == "verification",
                        "outcome %r" % [outcomes[0]["reason"]])))

    # What CI will refuse once the sheet is merged.
    judged("the length an entry sets is held against the new longest answer and the new window",
           first_wrong((drift.sheet_ci_problem({"litellm_params": {"max_tokens": 100}}, "max_output_tokens", 99)
                        == ("output", 100), "an answer shorter than the length is not flagged"),
                       (drift.sheet_ci_problem({"litellm_params": {"max_tokens": 100}}, "max_output_tokens", 100) is None,
                        "an answer as long as the length is flagged"),
                       (drift.sheet_ci_problem({"litellm_params": {"max_completion_tokens": 100}}, "max_input_tokens", 100)
                        == ("window", 100), "a window that is not above the length is not flagged"),
                       (drift.sheet_ci_problem({"litellm_params": {"max_completion_tokens": 100}}, "max_input_tokens", 101)
                        is None, "a window above the length is flagged"),
                       (drift.sheet_ci_problem({"litellm_params": {"model": "x"}}, "max_input_tokens", 1) is None,
                        "an entry that sets no length is flagged"),
                       (drift.sheet_ci_problem({"litellm_params": {"max_tokens": 100}}, "supports_vision", True) is None,
                        "an image flag is flagged"),
                       (drift.sheet_ci_problem({}, "max_output_tokens", 1) is None, "an entry with no parameters is flagged")))
    with_length = edited(SHEET_TEMPLATE, [
        ('      model: openrouter/vendor/one:free\n', '      model: openrouter/vendor/one:free\n      max_tokens: 40000\n'),
        ('      model: gemini/gemini-9-flash\n', '      model: gemini/gemini-9-flash\n      max_tokens: 6000\n'),
        ('      max_input_tokens: 131072\n      max_output_tokens: 8192\n',
         '      max_input_tokens: 131072\n      max_output_tokens: 65536\n')], "lengths")
    got, _, _ = sheet_listing(template=with_length, **dict(SHEET_FULL, openrouter=dict(
        SHEET_FULL["openrouter"], context_length=30000, top_provider={"max_completion_tokens": 65536}),
        gemini={"inputTokenLimit": 1048576, "outputTokenLimit": 4096}))
    made = drift.propose_sheets(with_length, got, None)
    flagged = {(difference["name"], difference["field"]): difference["rewrite"]["ci"] for difference in got["sheets"]}
    section = made["body"].split("### À ajuster à la main", 1)[1].split("\n## ", 1)[0] if "### À ajuster à la main" in made["body"] else ""
    judged("an entry whose length the new sheet no longer allows is flagged in the body, and the others are not",
           first_wrong((flagged == {("sheet-openrouter", "max_input_tokens"): ("window", 40000),
                                    ("sheet-gemini", "max_output_tokens"): ("output", 6000)},
                        "flags %r" % flagged),
                       ("`check_compose_template.py` refusera cette pull request" in made["body"], "no section says so"),
                       (drift.REVIEW_HEADING in made["body"].splitlines(),
                        "the body has no section that holds the automatic merge back"),
                       ("`sheet-openrouter` : la longueur de 40000" in section
                        and "`sheet-gemini` : la longueur de 6000" in section, "the section is %r" % section),
                       ("sheet-mistral" not in section, "an entry that fits is flagged"),
                       ("`check_compose_template.py` la refusera" in render_summary(got, "selftest"),
                        "the summary does not say it")))
    without = drift.propose_sheets(SHEET_TEMPLATE, sheet_listing(**SHEET_OTHER)[0], None)
    judged("a body with nothing for CI to refuse, and nothing left to a person, has no such section and no heading "
           "that holds the automatic merge back",
           first_wrong(("À ajuster à la main" not in without["body"], "the section is there"),
                       (drift.REVIEW_HEADING not in without["body"].splitlines(),
                        "the heading that holds the merge back is there")))

    # What the body and the commit say.
    result, _, _ = sheet_listing(**SHEET_OTHER)
    made = drift.propose_sheets(SHEET_TEMPLATE, result, None)
    body = made["body"]
    judged("the body lists, for each value, the entry, the provider, the catalogue's id, the field, both values, "
           "the catalogue read and the day, and asks a person to read the provider's page",
           first_wrong(("| `sheet-openrouter` | OpenRouter | `vendor/one:free` | `max_input_tokens` | `131072` | "
                        "`262144` | <%s>, lu le 2026-01-01 |" % catalogue_url("openrouter") in body, body),
                       ("| `sheet-mistral` | Mistral | `mistral-large-latest` | `supports_vision` | `false` | `true` |"
                        in body, "the Mistral row"),
                       ("tigerblue77, qui lit la valeur sur la page du fournisseur" in body, "no reading of the page asked"),
                       ("Elle se fusionne seule" in body and "dependabot-auto-merge.yml" in body
                        and "section « À relire »" in body, "the gate and its conditions are not named"),
                       ("- [ ]" not in body, "a box to tick"),
                       (body.endswith(drift.SHEETS_SIGNATURE), "the body is not signed"),
                       (hostile_lines(body.replace(drift.SHEETS_SIGNATURE, "")) is None,
                        str(hostile_lines(body.replace(drift.SHEETS_SIGNATURE, ""))))))
    shorter = drift.render_sheets_body(result, [difference["rewrite"] for difference in result["sheets"]], [], None,
                                       urls=False)
    judged("a body too long for GitHub names each catalogue once instead of on every row",
           first_wrong(("<%s>" % catalogue_url("openrouter") in shorter, "no catalogue named"),
                       (shorter.count("<%s>" % catalogue_url("openrouter")) == 1, "a catalogue named twice"),
                       ("| Catalogue lu |" not in shorter, "the column is still there"),
                       (len(shorter) < len(body), "it is not shorter")))
    commit = made["commit"]
    judged("the commit message is in English, sentence case, and says what was read back",
           first_wrong((commit.splitlines()[0] == "Correct the model sheets that differ from what their provider's "
                        "catalogue states", commit.splitlines()[0]),
                       (all(len(line) <= 100 for line in commit.splitlines()), "a line is wider than 100 columns"),
                       ("5 values" in commit and "2026-01-01" in commit, commit),
                       ("a person reads each value there" in " ".join(commit.split()), "no word on who reads the page")))

    # The file and the summary.
    kept_env = {name: os.environ.get(name) for name in ("SHEETS_BRANCH", "GITHUB_SERVER_URL", "GITHUB_REPOSITORY")}
    os.environ.update(SHEETS_BRANCH="claude/selftest-sheets", GITHUB_SERVER_URL="https://selftest.invalid",
                      GITHUB_REPOSITORY="owner/repo")
    try:
        result, _, _ = sheet_listing(**SHEET_OTHER)
        before = render_summary(result, "selftest")
        made = drift.propose_sheets(SHEET_TEMPLATE, result, None)
        summary = render_summary(result, "selftest")
        body = made["body"]
    finally:
        for name, value in kept_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
    link = "(https://selftest.invalid/owner/repo/pulls?q=is%3Apr+is%3Aopen+head%3Aclaude%2Fselftest-sheets)"
    judged("the summary says the pull request carries the corrections, and links it, once one is proposed",
           first_wrong((" -- dans la pull request" not in before and "([la pull request]" not in before.split(
                            "## Fiches qui diffèrent du catalogue", 1)[1], "the summary names a pull request that does not exist"),
                       ("Une personne corrige" not in before and "une personne vérifie sur la page du fournisseur, puis "
                        "corrige la fiche à la main" in before, "the plain wording moved"),
                       ("Le workflow propose 5 corrections dans une pull request à part" in summary, summary),
                       (link in summary, "no link"),
                       (summary.count(" -- dans la pull request") == 5, "the lines are not marked"),
                       ("sa branche (`claude/selftest-sheets`) contient tout `main`" in body, "the body does not name its branch")))

    with tempfile.TemporaryDirectory() as directory:
        config = os.path.join(directory, "config.yaml.j2")
        folder = os.path.join(directory, "sheets")
        Path(config).write_text(SHEET_TEMPLATE, encoding="utf-8")

        def run(answers, flags):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try:
                    return main(flags, opener=canned_opener(answers, []), environment=SELFTEST_KEYS)
                except SystemExit as error:
                    return error.code

        def files():
            return sorted(os.listdir(folder)) if os.path.isdir(folder) else []

        arguments = ["--online", "--config", config, "--sheets", folder]
        status = run(sheet_answers(**SHEET_OTHER), arguments)
        data = json.loads(Path(folder, "sheets.json").read_text(encoding="utf-8"))
        judged("--sheets writes the data, and the body, the commit and the file of the pull request, and changes "
               "neither the status nor the file read",
               first_wrong((status == 0, "the status is %r" % status),
                           (files() == ["sheets.json", "sheets_body.md", "sheets_commit.txt", "sheets_template.j2"],
                            "files %r" % files()),
                           (data == {"date": data["date"], "complete": True, "changes": 5, "left": 0, "links": 0, "decisions": [],
                                     "relinked": False},
                            "sheets.json %r" % data),
                           (Path(folder, "sheets_template.j2").read_text(encoding="utf-8") == expected, "the file differs"),
                           (Path(config).read_text(encoding="utf-8") == SHEET_TEMPLATE, "the file read was changed")))
        status = run(sheet_answers(**SHEET_FULL), arguments)
        data = json.loads(Path(folder, "sheets.json").read_text(encoding="utf-8"))
        judged("a run with no difference takes back the files of the last one, and says it is complete",
               first_wrong((files() == ["sheets.json"], "files %r" % files()),
                           (data["changes"] == 0 and data["left"] == 0 and data["complete"] is True, "sheets.json %r" % data)))
        judged("--sheets without --online is refused",
               None if run({}, ["--config", config, "--sheets", folder]) == 2 else "it was not")

        # The figures of the entries go beside the template, as for the pull requests of additions: with "--scores"
        # and contracts, "sheets_scores.json" holds those of the entries of the file with the values rewritten, which
        # has the entries of the file read; without "--scores" there are none, and a run with nothing to rewrite
        # takes back the file of the last.
        contracts = os.path.join(directory, "contracts.yaml")
        scores = os.path.join(directory, "scores.json")
        Path(contracts).write_text(yaml.safe_dump(SCORES_CONTRACTS), encoding="utf-8")
        held = render_scores(SCORES_BEFORE | {"entries": {"sheet-gemini": {"aa_index": 10.0}, "gone": {"aa_index": 9.0}}})
        Path(scores).write_text(held, encoding="utf-8")
        with_scores = ["--online", "--config", config, "--contracts", contracts, "--scores", scores, "--sheets", folder]
        run(sheet_answers(**SHEET_OTHER), with_scores)
        figures_file = Path(folder, "sheets_scores.json")
        judged("--sheets with --scores writes the figures of the entries of the corrected file beside it, and leaves the "
               "file of the figures as it was",
               first_wrong((files() == ["sheets.json", "sheets_body.md", "sheets_commit.txt", "sheets_scores.json",
                                        "sheets_template.j2", "sheets_template_ordered.j2"], "files %r" % files()),
                           (Path(folder, "sheets_template_ordered.j2").read_text(encoding="utf-8") == expected,
                            "the template in the rules' order is not the file with the values rewritten, which has no cascade"),
                           (figures_file.is_file() and scores_file_problems(
                               figures_file.read_text(encoding="utf-8"),
                               [entry["name"] for entry in read_template(expected)[0]["active"]])[1] == [],
                            "the figures are not a figures file for the corrected file"),
                           (json.loads(figures_file.read_text(encoding="utf-8"))["entries"]
                            == {"sheet-gemini": {"aa_index": 10.0}}, "the figures are not those of the entries"),
                           (Path(scores).read_text(encoding="utf-8") == held, "the file of the figures was rewritten")))
        run(sheet_answers(**SHEET_FULL), with_scores)
        judged("a run with no sheet to rewrite takes back the figures of the last one",
               first_wrong((files() == ["sheets.json"], "files %r" % files())))
        run(sheet_answers(**SHEET_OTHER), arguments)
        judged("--sheets without --scores writes no figures",
               first_wrong(("sheets_scores.json" not in files(), "files %r" % files())))
        without_key = {name: value for name, value in SELFTEST_KEYS.items() if name != "MODEL_DRIFT_GEMINI_API_KEY"}
        with contextlib.redirect_stdout(io.StringIO()):
            main(arguments, opener=canned_opener(sheet_answers(**SHEET_OTHER), []), environment=without_key)
        data = json.loads(Path(folder, "sheets.json").read_text(encoding="utf-8"))
        judged("a catalogue not read, of a provider whose entry declares a sheet, makes the run incomplete",
               None if data["complete"] is False and data["changes"] == 4 else "sheets.json %r" % data)
        without_zai = {name: value for name, value in SELFTEST_KEYS.items() if name != "MODEL_DRIFT_ZAI_API_KEY"}
        with contextlib.redirect_stdout(io.StringIO()):
            main(arguments, opener=canned_opener(sheet_answers(**SHEET_FULL), []), environment=without_zai)
        data = json.loads(Path(folder, "sheets.json").read_text(encoding="utf-8"))
        judged("a catalogue not read, of a provider none of whose entries declares a sheet, does not",
               None if data["complete"] is True else "sheets.json %r" % data)

    kept_limit = drift.SHEETS_LIMIT
    try:
        drift.SHEETS_LIMIT = 2
        result, _, _ = sheet_listing(**SHEET_OTHER)
        limited = drift.propose_sheets(SHEET_TEMPLATE, result, None)
    finally:
        drift.SHEETS_LIMIT = kept_limit
    judged("past the limit of a pull request, the rest is left to the next run, and said",
           first_wrong((limited["changes"] == 2 and limited["left"] == 3, "changes %r, left %r" % (limited["changes"], limited["left"])),
                       (sum(1 for difference in result["sheets"] if difference["rewrite"]["reason"] == ("limit", "")) == 3,
                        "the outcomes are not marked")))

    crlf = SHEET_TEMPLATE.replace("\n", "\r\n")
    commented = SHEET_TEMPLATE.replace(window, "      max_input_tokens:  131072   # read on the page\n", 1)
    new_crlf, outcomes = drift.apply_sheets(crlf, [sheet_difference()])
    new_commented, comment_outcomes = drift.apply_sheets(commented, [sheet_difference()])
    judged("a line ending and a comment after the value are kept, and so is the spacing",
           first_wrong((reason_codes(outcomes) == ["applied"] and new_crlf == crlf.replace(
               "max_input_tokens: 131072", "max_input_tokens: 262144", 1), "the CRLF file: %r" % reason_codes(outcomes)),
                       (reason_codes(comment_outcomes) == ["applied"] and new_commented == commented.replace(
                           "131072   # read", "262144   # read", 1), "the comment: %r" % reason_codes(comment_outcomes))))

    judged("the providers whose sheet is compared are providers the script reads, and those of a template are found",
           first_wrong((drift.SHEET_PROVIDERS <= set(PROVIDER_NAMES), "a provider the script does not read"),
                       (drift.sheet_providers(read_template(SHEET_TEMPLATE)[0]) ==
                        ["cloudflare", "gemini", "groq", "mistral", "openrouter"], "the providers found")))
    return failures


def run_incomplete_catalogue_cases():
    failures = 0
    for purpose, template, answers, check, status in incomplete_catalogue_cases():
        outputs = apply_run(template, answers)
        result = outputs[0]
        if exit_status(result) != status:
            why = "exit status %d, expected %d" % (exit_status(result), status)
        else:
            why = check(*outputs)
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    # The key goes to the provider's own API and never to the documentation page, and the page is asked for
    # once, as Markdown.
    calls = []
    run_online(INCOMPLETE_ACTIVE_TEMPLATE, SELFTEST_KEYS, canned_opener(
        dict(selftest_answers(), zai={"object": "list", "data": [{"id": "glm-9-flash"}]}), calls), "2026-01-01")
    docs = [(url, headers) for url, headers in calls if url.startswith("https://docs.z.ai/")]
    sent = [name for _, headers in docs for name in headers if name.lower() == "authorization"]
    if len(docs) != 1 or sent or docs[0][1].get("Accept") != "text/markdown":
        failures += 1
        print("selftest: FAILED (the pricing page is asked for once, as Markdown, and without the key) -- %r" % docs)
    else:
        print("selftest: ok -- the pricing page is asked for once, as Markdown, and without the key")

    # The set itself: only providers the script reads, each with its reason in both languages, none that can
    # be asked for a model by its id (a provider that can needs no exemption), and Z AI in it. A probe says
    # what it sends and which answers it reads, and no status of it is both served and unknown.
    declared = drift.INCOMPLETE_CATALOGUES
    problems = []
    if "zai" not in declared:
        problems.append("Z AI is not declared")
    for provider, entry in declared.items():
        if provider not in PROVIDER_NAMES:
            problems.append("%r is no provider this check reads" % provider)
        if provider in LOOKUPS:
            problems.append("%s can be asked for a model, so its list needs no exemption" % provider)
        reason = entry.get("reason")
        if not (isinstance(reason, tuple) and len(reason) == 2
                and all(isinstance(text, str) and text.strip() for text in reason)):
            problems.append("%s has no reason in English and in French" % provider)
        probe = entry.get("probe")
        if probe is not None:
            if not (isinstance(probe.get("url"), str) and probe["url"].startswith("https://")
                    and callable(probe.get("body")) and probe.get("served") and probe.get("unknown")):
                problems.append("%s declares a probe that lacks its address, its body or its answers" % provider)
            elif {status for status, _ in probe["unknown"]} & set(probe["served"]):
                problems.append("%s reads a status as both a model served and a model unknown" % provider)
            elif 200 not in probe["served"] or any(status in (401, 403, 404, 500) for status in probe["served"]):
                problems.append("%s reads an authentication, a missing route or a server error as served" % provider)
    # A provider outside the set keeps its deletions: no other one is declared by mistake.
    undeclared = sorted(set(PROVIDER_NAMES) - set(declared))
    if "groq" not in undeclared or "openrouter" not in undeclared:
        problems.append("a provider known to list everything it serves is declared")
    if problems:
        failures += 1
        print("selftest: FAILED (INCOMPLETE_CATALOGUES) -- %s" % "; ".join(problems))
    else:
        print("selftest: ok -- INCOMPLETE_CATALOGUES names only providers read here, each with its reason and its probe")
    return failures


def run_deprecation_cases():
    """LiteLLM's map as the second source of announced retirements: each line of the table the run holds
    them to (both silent, one announcing, both announcing the same day, the two contradicting), an entry
    commented out, a date already passed, a provider that was not read, an entry no key of the map
    covers, and a map that cannot be read, which never deletes anything and never hides what the
    providers say."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    def section(body, heading):
        return body.split(heading, 1)[1].split("\n## ", 1)[0] if heading in body else ""

    warning_heading = "## Avertissement : sources en désaccord sur un retrait"

    def play(dates=None, silent=(), openrouter=None, groq=None, environment=SELFTEST_KEYS, served=None,
             template=SELFTEST_TEMPLATE):
        answers = selftest_answers()
        if openrouter is not None:
            answers["openrouter"] = openrouter
        if groq is not None:
            answers["groq"] = groq
        answers["litellm_map"] = served if served is not None else litellm_map(dates, silent)
        calls = []
        result = run_online(template, environment, canned_opener(answers, calls), "2026-01-01")
        return result, calls, render_text(result, "selftest"), render_summary(result, "selftest")

    def openrouter_listing(**expirations):
        """The OpenRouter answer of selftest_answers with an expiration date on the ids given."""
        listing = selftest_answers()["openrouter"]
        return {"data": [openrouter_model(model["id"], expiration=expirations.get(model["id"]))
                         if model["id"] in expirations else model for model in listing["data"]]}

    def notices_of(result):
        return {finding["id"]: finding["notice"] for report in result["providers"]
                for finding in report["findings"] if finding["kind"] == "notice"}

    def kinds_of(result):
        return sorted((finding["kind"], finding["id"]) for report in result["providers"]
                      for finding in report["findings"])

    ONE = "openrouter/vendor/one:free"
    FLASH = "gemini/gemini-9-flash"
    FAST = "groq/vendor/fast"

    # Both silent: nothing, whether the map carries the models or not, and it is read once, with no key.
    for purpose, silent in (("the map carries the models and gives no date", (ONE, FLASH, FAST)),
                            ("the map does not carry the models", ())):
        result, calls, report, body = play(silent=silent)
        asked = [(url, headers) for url, headers in calls if url == drift.LITELLM_MAP_URL]
        judged("both sources silent is nothing: %s, and the map is read once, without a key" % purpose,
               first_wrong((kinds_of(result) == [], "findings %r" % kinds_of(result)),
                           (exit_status(result) == 0, "exit status %d" % exit_status(result)),
                           (len(asked) == 1, "the map was asked %d times" % len(asked)),
                           (not any("SECRET" in value or "uthorization" in key for key, value in asked[0][1].items()),
                            "a credential was sent to the map"),
                           ("Aucune dérive." in body, "the summary does not say so")))

    # One source announces and the other is silent: a retirement, and the source is named.
    result, calls, report, body = play(openrouter=openrouter_listing(**{"vendor/one:free": "2026-12-01"}), silent=(ONE,))
    notice = notices_of(result).get("vendor/one:free", {})
    judged("the provider alone announcing a retirement is a NOTICE that says the map is silent",
           first_wrong((kinds_of(result) == [("notice", "vendor/one:free")], "findings %r" % kinds_of(result)),
                       ("expires on 2026-12-01 (OpenRouter; LiteLLM's map says nothing of it)" in report, report),
                       ("expiration annoncée (`2026-12-01`) (OpenRouter ; la carte de LiteLLM n'en dit rien)" in body, body),
                       (notice.get("sources") == ["provider"] and not notice.get("conflict"), "the notice is %r" % notice)))
    result, calls, report, body = play({FLASH: "2026-12-01"})
    judged("the map alone announcing a retirement is a NOTICE that says Gemini, which publishes none, is silent",
           first_wrong((kinds_of(result) == [("notice", "gemini-9-flash")], "findings %r" % kinds_of(result)),
                       ("gemini/gemini-9-flash (flash): deprecated on 2026-12-01 (LiteLLM's map; Gemini says nothing of it)"
                        in report, report),
                       ("`gemini/gemini-9-flash` (`flash`) : déprécié (`2026-12-01`) (la carte de LiteLLM ; Gemini n'en dit rien)"
                        in section(body, "## Retraits annoncés"), body),
                       ("WARNING" not in report and warning_heading not in body, "a disagreement was reported"),
                       (exit_status(result) == 1, "exit status %d" % exit_status(result))))

    # Both announce the same day: one notice that cites both.
    result, calls, report, body = play({ONE: "2026-12-05"},
                                       openrouter=openrouter_listing(**{"vendor/one:free": "2026-12-05"}))
    judged("both sources announcing the same day is one NOTICE citing both, and no WARNING",
           first_wrong((kinds_of(result) == [("notice", "vendor/one:free")], "findings %r" % kinds_of(result)),
                       ("expires on 2026-12-05 (OpenRouter and LiteLLM's map)" in report, report),
                       ("(OpenRouter et la carte de LiteLLM)" in body, body),
                       ("WARNING" not in report and warning_heading not in body, "a disagreement was reported")))
    result, calls, report, body = play({ONE: "2026-12-05"},
                                       openrouter=openrouter_listing(**{"vendor/one:free": "2026-12-05T00:00:00Z"}))
    judged("a provider's timestamp is compared by its day",
           first_wrong(("WARNING" not in report, "a timestamp of the same day was a disagreement"),
                       ("(OpenRouter and LiteLLM's map)" in report, report)))

    # The sources contradict: the earliest date, a WARNING naming both, in the summary and in the pull request.
    for purpose, provider_day, map_day in (("the map is the earlier", "2026-12-05", "2026-12-01"),
                                           ("the provider is the earlier", "2026-12-01", "2026-12-05")):
        result, calls, report, body = play({ONE: map_day},
                                           openrouter=openrouter_listing(**{"vendor/one:free": provider_day}),
                                           groq=GROQ_WITHOUT_FAST)
        notice = notices_of(result).get("vendor/one:free", {})
        new_text = apply_to_result(SELFTEST_TEMPLATE, result)
        pr = render_pr_body(result) if result["removals"]["changed"] else ""
        warned = section(body, warning_heading)
        judged("two different days (%s) keep the earliest and warn, naming both sources and what each says"
               % purpose,
               first_wrong((kinds_of(result) == [("notice", "vendor/one:free"), ("retired", "vendor/fast")],
                            "findings %r" % kinds_of(result)),
                           (notice.get("date") == "2026-12-01" and notice.get("conflict") == "dates",
                            "the notice is %r" % notice),
                           ("expires on 2026-12-01 (OpenRouter and LiteLLM's map disagree, see the warning)"
                            in report, report),
                           ("expiration annoncée (`2026-12-01`) (OpenRouter et la carte de LiteLLM divergent, "
                            "voir l'avertissement)" in section(body, "## Retraits annoncés"), body),
                           ("WARNING  the sources of an announced retirement disagree" in report
                            and "the sources disagree: OpenRouter says expires on %s, LiteLLM's map says "
                                "deprecated on %s; the earliest date, 2026-12-01, is kept" % (provider_day, map_day)
                            in report, "the report has no WARNING naming both: %s" % report),
                           ("`openrouter/vendor/one:free` (`free-one`)" in warned
                            and "OpenRouter dit expiration annoncée (`%s`)" % provider_day in warned
                            and "la carte de LiteLLM dit déprécié (`%s`)" % map_day in warned,
                            "the summary has no warning naming both: %r" % warned[:400]),
                           (warning_heading in pr and "OpenRouter dit expiration annoncée (`%s`)" % provider_day in pr
                            and "la carte de LiteLLM dit déprécié (`%s`)" % map_day in pr,
                            "the pull request of the deletions has no warning"),
                           (REVIEW_HEADING not in pr and "model: openrouter/vendor/one:free" in new_text,
                            "the warning holds the merge or deleted the model"),
                           (exit_status(result) == 1, "exit status %d" % exit_status(result))))

    # The provider says in so many words that the model is active while the map gives a date.
    result, calls, report, body = play({FAST: "2026-12-10"})
    notice = notices_of(result).get("vendor/fast", {})
    judged("a provider that states the model is active against a date of the map is a WARNING, the retirement kept",
           first_wrong((kinds_of(result) == [("notice", "vendor/fast")], "findings %r" % kinds_of(result)),
                       (notice.get("conflict") == "provider_active" and notice.get("date") == "2026-12-10",
                        "the notice is %r" % notice),
                       ("deprecated on 2026-12-10 (LiteLLM's map; Groq lists it as active, see the warning)" in report, report),
                       ("the sources disagree: Groq lists the model as active, not deprecated, LiteLLM's map says "
                        "it is deprecated on 2026-12-10; the deprecation is kept" in report, report),
                       ("Groq indique le modèle actif, non déprécié, la carte de LiteLLM le dit déprécié (`2026-12-10`)"
                        in section(body, warning_heading), body)))
    result, calls, report, body = play({FAST: "2026-12-10"},
                                       groq={"data": [{"id": "vendor/fast", "active": False},
                                                      {"id": "whisper-large-v9", "active": True}]})
    judged("a provider that flags the model with no date and a date of the map are no disagreement: both announce",
           first_wrong((kinds_of(result) == [("notice", "vendor/fast")], "findings %r" % kinds_of(result)),
                       ("vendor/fast (fast): listed as inactive on 2026-12-10 (Groq and LiteLLM's map)" in report, report),
                       ("WARNING" not in report, "a flag with no day was taken for a disagreement")))
    judged("only a flag that states the model is active or not deprecated counts as the provider saying so",
           first_wrong((drift.read_groq([{"data": [{"id": "a", "active": True}, {"id": "b"}]}])["not_deprecated"] == {"a"},
                        "Groq's"),
                       (drift.read_flagged([{"data": [{"id": "a", "deprecated": False}, {"id": "b"}]}])["not_deprecated"] == {"a"},
                        "the flag of Cerebras and SambaNova"),
                       (drift.read_openrouter([{"data": [{"id": "a", "expiration_date": None}]}])["not_deprecated"] == set(),
                        "a null date is no statement")))

    # A day already passed is still a notice, and deletes nothing.
    result, calls, report, body = play({FLASH: "2025-12-31"})
    judged("a date that has passed while the provider still lists the model is a NOTICE that says so, deleting nothing",
           first_wrong((kinds_of(result) == [("notice", "gemini-9-flash")], "findings %r" % kinds_of(result)),
                       ("deprecated on 2025-12-31 (LiteLLM's map; Gemini says nothing of it) -- this date has passed"
                        in report, report),
                       ("cette date est dépassée" in section(body, "## Retraits annoncés"), body),
                       (undeleted_count(result) == 0 and apply_to_result(SELFTEST_TEMPLATE, result) == SELFTEST_TEMPLATE,
                        "the passed date deleted something or is left undeleted")))
    result, calls, report, body = play({FLASH: "2026-01-01"})
    judged("a date that is today has not passed",
           first_wrong(("this date has passed" not in report, report),
                       (kinds_of(result) == [("notice", "gemini-9-flash")], "findings %r" % kinds_of(result))))

    # Commented-out entries are covered too, and say so.
    result, calls, report, body = play({"openrouter/vendor/paid-one": "2026-12-01"})
    judged("an entry commented out is covered, and the notice says it is one",
           first_wrong((kinds_of(result) == [("notice", "vendor/paid-one")], "findings %r" % kinds_of(result)),
                       ("openrouter/vendor/paid-one (paid-one): deprecated on 2026-12-01 (LiteLLM's map; OpenRouter says "
                        "nothing of it) -- commented-out entry" in report, report),
                       ("-- entrée commentée" in section(body, "## Retraits annoncés"), body)))
    result, calls, report, body = play(openrouter=openrouter_listing(**{"vendor/paid-one": "2026-12-01"}))
    judged("an entry commented out that its provider marks for removal is reported too",
           first_wrong((kinds_of(result) == [("notice", "vendor/paid-one")], "findings %r" % kinds_of(result)),
                       ("-- commented-out entry" in report, report)))

    # Which entries the map can speak of.
    result, calls, report, body = play({"openai/vendor/kilo-one:free": "2026-12-01", "openai/aion-labs/aion-one": "2026-12-01",
                                        "vendor/kilo-one:free": "2026-12-01", "openai/SN-One": "2026-12-01"})
    judged("an entry reached as openai/<id> on a host the map has no provider for is never looked up under that name",
           first_wrong((kinds_of(result) == [], "findings %r" % kinds_of(result)),
                       ("%d of the entries here matched" % 0 in report, report)))
    result, calls, report, body = play({"sambanova/SN-One": "2026-12-01"})
    judged("an entry reached as openai/<id> on SambaNova is looked up under the name the map gives it",
           first_wrong((kinds_of(result) == [("notice", "SN-One")], "findings %r" % kinds_of(result)),
                       ("openai/SN-One on SambaNova (sn-one): deprecated on 2026-12-01 (LiteLLM's map; SambaNova says "
                        "nothing of it) -- commented-out entry" in report, report)))

    # A model the provider no longer lists is the deletion's, whatever the map says.
    result, calls, report, body = play({ONE: "2026-12-01"},
                                       openrouter={"data": [model for model in selftest_answers()["openrouter"]["data"]
                                                            if model["id"] != "vendor/one:free"]})
    judged("a model its provider no longer lists is RETIRED and nothing else, whatever the map says of it",
           first_wrong((kinds_of(result) == [("retired", "vendor/one:free")], "findings %r" % kinds_of(result)),
                       ("%s: deprecated" % "vendor/one:free" not in report, report)))
    result, calls, report, body = play({ONE: "2025-01-01"})
    judged("a model the provider lists is never retired by a date of the map, passed or not",
           first_wrong((kinds_of(result) == [("notice", "vendor/one:free")], "findings %r" % kinds_of(result)),
                       (undeleted_count(result) == 0, "something is left to delete"),
                       (apply_to_result(SELFTEST_TEMPLATE, result) == SELFTEST_TEMPLATE, "the file was edited")))

    # A provider that could not be read leaves the map alone to speak, and says so.
    result, calls, report, body = play({FLASH: "2026-12-01"}, environment=dict(SELFTEST_KEYS, MODEL_DRIFT_GEMINI_API_KEY=" "))
    judged("a provider that was not read is judged on the map alone, which the notice says",
           first_wrong((kinds_of(result) == [("notice", "gemini-9-flash")], "findings %r" % kinds_of(result)),
                       ("deprecated on 2026-12-01 (LiteLLM's map; the Gemini catalogue was not read)" in report, report),
                       ("not covered (no key): MODEL_DRIFT_GEMINI_API_KEY" in report, "the provider is no longer said not covered")))

    # An unreadable map: an error of that source, nothing deleted by it, and the providers' signals stay.
    leaky = urllib.error.HTTPError(drift.LITELLM_MAP_URL, 403, "SECRET reason", None, io.BytesIO(b"SECRET body"))
    for purpose, served, why in (("down", urllib.error.URLError("selftest: no route"), "network error"),
                                 ("refused, with a body that echoes a key", leaky, "HTTP 403"),
                                 ("not JSON", b"<html>not a map</html>", "the map is not JSON"),
                                 ("an array", b"[]", "the map is not an object"),
                                 ("an object of no model", b'{"message": "rate limited"}',
                                  "no entry of the map names a litellm_provider"),
                                 ("too big", b" " * (drift.LITELLM_MAP_MAX + 1), "the map is larger than"),
                                 ("an answer the reader cannot parse", AssertionError("selftest"), "failed: AssertionError")):
        result, calls, report, body = play(served=served, openrouter=openrouter_listing(**{"vendor/one:free": "2026-12-01"}),
                                           groq=GROQ_WITHOUT_FAST)
        new_text = apply_to_result(SELFTEST_TEMPLATE, result)
        pr = render_pr_body(result) if result["removals"]["changed"] else ""
        judged("an unreadable map (%s) is an error of that source: the providers' notice stands, the deletion is made, "
               "and the exit status is the providers'" % purpose,
               first_wrong((result["litellm"]["status"] == "error" and why in result["litellm"]["error"],
                            "the state is %r" % {key: value for key, value in result["litellm"].items() if key != "members"}),
                           (kinds_of(result) == [("notice", "vendor/one:free"), ("retired", "vendor/fast")],
                            "findings %r" % kinds_of(result)),
                           ("expires on 2026-12-01 (OpenRouter)" in report, "the notice of the provider is hidden: %s" % report),
                           ("litellm     ERROR, not read: " in report, "the report does not say it: %s" % report),
                           ("## Carte de LiteLLM non lue" in body and "| Carte de LiteLLM (dates de dépréciation) | erreur |" in body,
                            "the summary does not say it"),
                           ("## Carte de LiteLLM non lue" in pr and "(OpenRouter)" in section(pr, "## Retraits annoncés"),
                            "the pull request does not say it"),
                           ("model: groq/vendor/fast" not in new_text, "the deletion was not made"),
                           (exit_status(result) == 1, "exit status %d" % exit_status(result)),
                           (not any("SECRET" in text for text in (report, body, pr)), "an echoed key reached the output")))
    result, calls, report, body = play(served=urllib.error.URLError("selftest: no route"))
    judged("an unreadable map over a run with nothing else to say changes neither the exit status nor the coverage",
           first_wrong((exit_status(result) == 0 and is_complete(result), "the status or the coverage moved"),
                       (unreadable_providers(result) == [], "the map is named as an unreadable catalogue"),
                       (undeleted_count(result) == 0, "something is left to delete")))

    # What the map is read as.
    state = drift.read_litellm_map(
        canned_opener({"litellm_map": litellm_map({"a/ok": "2026-12-01", "a/bad": "2026-13-45", "a/text": "soon",
                                                   "a/stamp": "2026-12-02T00:00:00Z", "a/number": 20261201,
                                                   "a/empty": ""}, silent=("a/none",))}, []), "2026-01-01")
    judged("the map is read as the days it states: a real day, alone or starting a timestamp, and nothing else",
           first_wrong((state["status"] == "read", "the state is %r" % state["status"]),
                       (state["dates"] == {"a/ok": "2026-12-01", "a/stamp": "2026-12-02"}, "dates %r" % state["dates"]),
                       ("sample_spec" not in state["members"] and "a/none" in state["members"] and "a/bad" in state["members"],
                        "members %r" % sorted(state["members"]))))
    judged("a model is looked up under the key LiteLLM's map holds it by",
           first_wrong((drift.litellm_map_key("gemini", "gemini-9-flash") == "gemini/gemini-9-flash", "gemini"),
                       (drift.litellm_map_key("nvidia", "meta/x") == "nvidia_nim/meta/x", "NVIDIA's prefix"),
                       (drift.litellm_map_key("cloudflare", "@cf/meta/x") == "cloudflare/@cf/meta/x", "Cloudflare"),
                       (drift.litellm_map_key("ovhcloud", "x") == "ovhcloud/x", "OVHcloud"),
                       (drift.litellm_map_key("anthropic", "claude-x") == "claude-x", "Anthropic's bare id"),
                       (all(drift.litellm_map_key(name, "x") is None
                            for name in ("kilo", "requesty", "centai", "aionlabs")),
                        "a host the map has no provider for")))
    return failures


def run_template_cases():
    failures = 0

    for base, cases in ((SELFTEST_TEMPLATE, OFFLINE_CASES), (SELFTEST_JINJA_TEMPLATE, JINJA_CASES)):
        for purpose, change, needle in cases:
            text = base
            if change is not None:
                old, new = change
                if old not in text:
                    failures += 1
                    print("selftest: BROKEN CASE (%s) -- %r is not in the template"
                          % (purpose, old))
                    continue
                text = text.replace(old, new, 1)
            template, problems = read_template(text)
            needles = needle if isinstance(needle, tuple) else (needle,)
            if needle is None:
                passed = template is not None and not problems
            else:
                passed = any(all(holds(each, problem) for each in needles) for problem in problems)
            if passed:
                print("selftest: ok -- %s" % purpose)
            else:
                failures += 1
                print("selftest: FAILED (%s) -- expected %s, got %r"
                      % (purpose, "no problem" if needle is None else repr(needle), problems))
    return failures


def run_anthropic_cases():
    """Anthropic's list read the way the API version the reader sends documents it: the models the key's organisation
    may call, paged after the last id while the page has more, each one's lifecycle, retirement and sheet; and the
    router of its own that a NEW one is given a slot in."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    pages = [{"data": [anthropic_model("claude-new-9"),
                       anthropic_model("claude-old-8", "deprecated", "2027-01-22T00:00:00Z", 200000, 64000)],
              "has_more": True, "first_id": "claude-new-9", "last_id": "claude-old-8"},
             {"data": [anthropic_model("claude-older-7", "deprecated", None, image=False)], "has_more": False}]
    catalogue = drift.read_anthropic(pages)
    judged("every listed model is a member, whatever its lifecycle, on every page",
           first_wrong((catalogue["members"] == {"claude-new-9", "claude-old-8", "claude-older-7"},
                        "members %r" % sorted(catalogue["members"]))))
    judged("an active model is stated not deprecated and offered as a chat model; a deprecated one is not offered",
           first_wrong((catalogue["not_deprecated"] == {"claude-new-9"}, "not deprecated %r" % catalogue["not_deprecated"]),
                       (set(catalogue["candidates"]) == {"claude-new-9"}, "candidates %r" % catalogue["candidates"]),
                       (catalogue["usages"].get("claude-new-9") == "chat", "usage %r" % catalogue["usages"])))
    judged("a scheduled retirement is an expiration on its day, and a deprecation with none has no day",
           first_wrong((catalogue["notices"].get("claude-old-8") == {"what": "expiration", "date": "2027-01-22"},
                        "notice %r" % catalogue["notices"].get("claude-old-8")),
                       (catalogue["notices"].get("claude-older-7") == {"what": "deprecation"},
                        "notice %r" % catalogue["notices"].get("claude-older-7"))))
    judged("the sheet is the window, the longest answer and the image input",
           first_wrong((catalogue["sheets"].get("claude-new-9") == {"max_input_tokens": 1000000, "max_output_tokens": 128000,
                                                                    "supports_vision": True},
                        "sheet %r" % catalogue["sheets"].get("claude-new-9")),
                       (catalogue["sheets"].get("claude-older-7", {}).get("supports_vision") is False,
                        "sheet %r" % catalogue["sheets"].get("claude-older-7"))))
    url = next(url for name, url, _, _, _, _ in PROVIDERS if name == "anthropic")
    second = drift.anthropic_next(url, pages[0])
    judged("the next page is asked for after the last id while the page has more, and never past the last",
           first_wrong((second == url + "&after_id=claude-old-8", "next %r" % second),
                       (drift.anthropic_next(second, dict(pages[0], last_id="claude-x")) == url + "&after_id=claude-x",
                        "the cursor is not replaced"),
                       (drift.anthropic_next(url, pages[1]) is None, "a last page asks for more"),
                       (drift.anthropic_next(url, dict(pages[0], last_id="a b")) is None, "an unsafe cursor is followed")))
    headers = next(send for name, _, _, send, _, _ in PROVIDERS if name == "anthropic")("selftest-anthropic-key-SECRET")
    judged("the key goes as a Bearer token, beside the API version whose list carries the lifecycle",
           first_wrong((headers == {"Authorization": "Bearer selftest-anthropic-key-SECRET",
                                    "anthropic-version": drift.ANTHROPIC_VERSION}, "headers %r" % headers)))
    try:
        drift.read_anthropic([{"models": []}])
        why = "an answer with no list was read"
    except drift.FetchError:
        why = None
    judged("an answer with no 'data' list is the provider's error, never a retirement", why)
    judged("a NEW model is given a slot in the router of its own, which is its alone",
           first_wrong((drift.slot_router("anthropic", "chat") == "paid", "router %r" % drift.slot_router("anthropic", "chat")),
                       (drift.slot_refusal("anthropic", "chat") is None, drift.slot_refusal("anthropic", "chat")),
                       (drift.slot_lines("anthropic", "paid", "claude-new-9-anthropic") == ["        - claude-new-9-anthropic"],
                        "lines %r" % drift.slot_lines("anthropic", "paid", "claude-new-9-anthropic"))))
    return failures


def run_canned_catalogue_cases():
    failures = 0

    for purpose, text, environment, answers, expected, status, check in online_cases():
        calls = []
        result = run_online(text, environment, canned_opener(answers, calls), "2026-01-01")
        found = sorted((finding["kind"], finding["id"])
                       for report in result["providers"] for finding in report["findings"])
        report = render_text(result, "selftest")
        body = render_summary(result, "selftest", link=None)
        why = None
        if found != sorted(expected):
            why = "findings %r, expected %r" % (found, sorted(expected))
        elif exit_status(result) != status:
            why = "exit status %d, expected %d" % (exit_status(result), status)
        elif check is not None:
            why = check(result, calls, report, body)
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))
    return failures


COMPANION_ROUTING = """\
# Routage

### `Auto-Flash-Lite`

| Rang | Entrée | Fournisseur | Niveau | Raison |
| --- | --- | --- | --- | --- |
| 1 | `gem-one` | Gemini | défaut du fournisseur | une raison |
| 2 | `free-one` | OpenRouter | défaut du fournisseur | une raison, et le même modèle que `gem-one` |

## Après
"""
COMPANION_COMPOSE = 'X = 1\nLITELLM_WINDOW_UNPUBLISHED = {\n    "glm": "where it was looked for",\n}\nY = 2\n'
COMPANION_CONTRACTS = """\
routers:
  flash-lite:
    last_resort:
      members: [free-one]
models:
  gem-one:
    slug: gem-one
    tools: {support: "yes"}
  free-one:
    slug: free-one
    epoch:
      a: [b]
"""


def run_addition_companion_cases():
    """What an addition writes beside its entry, and what a deletion takes out of the two files that name its entries:
    the sheet its catalogue states, a row of its router's table in docs/ROUTING.md and a row of
    LITELLM_WINDOW_UNPUBLISHED when no window is stated; the rows and the mappings of the entries a deletion takes, and
    the lines that still name one. And the kinds each catalogue says, which decide what is written at all."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    def kind(outputs, identifier="vendor/plain"):
        return drift.modalities_usage({"architecture": {"output_modalities": list(outputs)}}, identifier)

    expected = ((("speech",), "speech"), (("transcription",), "transcription"), (("rerank",), "rerank"),
                (("decisions",), "decision"), (("embeddings",), "embeddings"), (("image", "text"), "image"),
                (("video",), "video"), (("text", "audio"), "audio"), (("audio",), "speech"), (("text",), "chat"),
                (("hologram",), "unclassified"))
    judged("an OpenRouter or Kilo model is of the kind its output modalities name, as OpenRouter's catalogue spells them",
           first_wrong(*[(kind(outputs) == usage, "%r: %r, expected %r" % (outputs, kind(outputs), usage))
                         for outputs, usage in expected]))
    judged("a vendor's name says nothing of what its models are for",
           first_wrong((kind(("speech",), "fish-audio/s2.1-pro-free:free") == "speech", "the voice"),
                       (kind(("text",), "fish-audio/plain-9:free") == "chat", "a text model of a vendor named for audio"),
                       (usage_of_id("tts-labs/plain-9") == "chat", "a vendor named for speech")))
    gemini = drift.read_gemini([{"models": [
        {"name": "models/session-9", "supportedGenerationMethods": ["bidiGenerateContent", "countTokens"]},
        {"name": "models/gemini-9-native-audio-latest", "supportedGenerationMethods": ["generateContent", "bidiGenerateContent"]},
        {"name": "models/antigravity-preview-latest", "supportedGenerationMethods": ["generateContent"]},
        {"name": "models/plain-9", "supportedGenerationMethods": ["generateContent"]}]}])
    judged("a Gemini model that opens a Live API session alone is one, and a family that the documentation calls one or an "
           "agent is so whatever its methods",
           first_wrong(*[(gemini["usages"].get(identifier) == usage, "%s: %r" % (identifier, gemini["usages"].get(identifier)))
                         for identifier, usage in (("session-9", "realtime"), ("gemini-9-native-audio-latest", "realtime"),
                                                   ("antigravity-preview-latest", "agent"), ("plain-9", "chat"))]))
    judged("a Live API session is written in its mode and the text models' group, served by name and in no router; an "
           "agent, a music model or a detector of a video, an image or a sound is written nowhere, with what it is",
           first_wrong((drift.servable("gemini", "realtime") and drift.USAGE_MODES["realtime"] == "realtime"
                        and drift.addition_group("gemini", "realtime") == "LLM" and "realtime" in drift.SERVED_USAGES
                        and drift.slot_router("gemini", "realtime") is None, "the session"),
                       (not drift.servable("gemini", "agent") and not drift.servable("gemini", "music"), "an agent is written"),
                       (not drift.servable("nvidia", "media-detector") and "media-detector" not in drift.SPECIALISED_USAGES,
                        "a media detector is written"),
                       ("API Interactions" in drift.by_hand_reason("agent") and "musique" in drift.by_hand_reason("music")
                        and "une vidéo, une image ou un son" in drift.by_hand_reason("media-detector"), "the reasons")))

    # Vercel's sheet is read from its API, as the template's Vercel entries hold it.
    vercel = drift.read_vercel([{"data": [
        {"id": "vendor/seen", "context_window": 262144, "max_tokens": 32768, "modalities": {"input": ["text", "image"]}},
        {"id": "vendor/blind", "context_window": 0, "max_tokens": "8192", "modalities": {"input": ["text"]}},
        {"id": "vendor/silent"}]}])
    judged("Vercel AI Gateway's catalogue states a window, a longest answer and whether a model reads images",
           first_wrong((vercel["sheets"].get("vendor/seen") == {"max_input_tokens": 262144, "max_output_tokens": 32768,
                                                                "supports_vision": True}, vercel["sheets"].get("vendor/seen")),
                       (vercel["sheets"].get("vendor/blind") == {"max_output_tokens": 8192, "supports_vision": False},
                        vercel["sheets"].get("vendor/blind")),
                       ("vendor/silent" not in vercel["sheets"], "a model that states nothing has a sheet"),
                       ("vercel" in drift.SHEET_PROVIDERS, "the provider is not compared")))

    # The entries an addition writes, and the rows beside them.
    cascaded = ADDITIONS_TEMPLATE.replace("    - flash:\n", "    - Auto-Flash-Lite:\n")
    items = [{"provider": "openrouter", "id": "vendor/tail:free", "name": "tail-free",
              "sheet": {"max_input_tokens": 131072, "max_output_tokens": 8192, "supports_vision": True}},
             {"provider": "gemini", "id": "gem-tail", "name": "gem-tail"},
             {"provider": "gemini", "id": "gem-session", "name": "gem-session", "usage": "realtime"}]
    built, problem = build_additions(cascaded, "2026-01-01", "to_verify", items)
    made, why = drift.addition_companions(COMPANION_ROUTING, COMPANION_COMPOSE, cascaded, items)
    lines = (built or "").split("\n")
    tail = lines.index("  - model_name: tail-free") if "  - model_name: tail-free" in lines else 0
    judged("a text entry carries the sheet its catalogue states, after its groups, and a session its mode and no slot",
           first_wrong((problem is None, problem),
                       (lines[tail + 1:tail + 6] == ["    model_info:", '      access_groups: ["LLM", "Public-Data-Only"]',
                                                     "      max_input_tokens: 131072", "      max_output_tokens: 8192",
                                                     "      supports_vision: true"], lines[tail + 1:tail + 6]),
                       (addition_problem(cascaded, built, items) is None, addition_problem(cascaded, built, items)),
                       ("        - gem-session" not in built, "the session has a slot"),
                       ("      mode: realtime" in built, "the session has no mode")))
    routing_rows = [line for line in (made or {}).get("routing", "").split("\n") if "à compléter" in line]
    judged("each member of a text cascade gets a row at the end of its router's table, numbered after the last, its "
           "level not set and the rest to complete",
           first_wrong((why is None, why),
                        (routing_rows == [
                            "| 3 | `tail-free` | ![OpenRouter][badge-OpenRouter] (:free) | non fixé : à compléter | %s |" % drift.ROUTING_REASON,
                            "| 4 | `gem-tail` | ![Google Gemini][badge-Gemini] | non fixé : à compléter | %s |" % drift.ROUTING_REASON],
                         routing_rows),
                        ((made or {}).get("routing", "").endswith("## Après\n"), "a row is not in the table")))
    judged("a member whose catalogue states no window is declared in LITELLM_WINDOW_UNPUBLISHED, and one that states it "
           "is not",
           first_wrong(((made or {}).get("compose") == COMPANION_COMPOSE.replace(
               '    "glm": "where it was looked for",\n',
               '    "glm": "where it was looked for",\n    "gem-tail": "the catalogue of Gemini, read by the drift run that '
               'proposed it, states no window: to be read on the provider\'s page",\n'), (made or {}).get("compose"))))
    judged("the rows read back: the document says what the template with the slots says, and does not without them",
           first_wrong((drift.routing_problem(cascaded, built, COMPANION_ROUTING, made["routing"]) is None,
                        drift.routing_problem(cascaded, built, COMPANION_ROUTING, made["routing"])),
                       (drift.routing_problem(cascaded, built, COMPANION_ROUTING, COMPANION_ROUTING) is not None,
                        "a document without the rows reads back")))
    for label, routing, compose, needle in (
            ("a document with no section for the router", "# Routage\n", COMPANION_COMPOSE, "no section headed"),
            ("a section with no table", "### `Auto-Flash-Lite`\n\n## Après\n", COMPANION_COMPOSE, "has no table"),
            ("a table with no column Niveau", COMPANION_ROUTING.replace("Niveau", "Effort"), COMPANION_COMPOSE,
             "no column Rang, Entrée or Niveau"),
            ("a check with no table of the windows", COMPANION_ROUTING, "X = 1\n", "has no table LITELLM_WINDOW_UNPUBLISHED")):
        judged("rows that cannot be written are a refusal, not a guess: %s" % label,
               first_wrong((needle in (drift.addition_companions(routing, compose, cascaded, items)[1] or ""),
                            drift.addition_companions(routing, compose, cascaded, items))))

    # A deletion takes out the rows and the mappings of the entries it takes, and lists the lines that name them still.
    before = cascaded
    after = cascaded.replace("  - model_name: free-one\n    litellm_params:\n      model: openrouter/vendor/one:free\n"
                             '      litellm_credential_name: "openrouter"\n', "", 1)
    taken = drift.deletion_companions(before, after, COMPANION_ROUTING, COMPANION_CONTRACTS)
    judged("a deletion takes the mapping of the entry it takes, and leaves its row, which names an entry that stays too",
           first_wrong((taken["routing"] == COMPANION_ROUTING, taken["routing"]),
               (taken["contracts"] == COMPANION_CONTRACTS.replace("  free-one:\n    slug: free-one\n    epoch:\n      a: [b]\n", ""),
                taken["contracts"]),
               (taken["removed"] == {"routing": [], "contracts": ["free-one"], "compose": []}, taken["removed"])))
    judged("a line of either file that still names the entry deleted is listed for a person, not rewritten",
           first_wrong(([(item["file"], item["line"], item["subject"]) for item in taken["mentions"]]
                        == [("docs/ROUTING.md", 8, "free-one"), (".github/LiteLLM_router_contracts.yaml", 4, "free-one")],
                        taken["mentions"])))
    named = COMPANION_ROUTING + "\n### Entrées appelées par leur nom\n\n| Rang | Entrée | Niveau |\n| --- | --- | --- |\n| 1 | `free-one` | x |\n"
    judged("the row of an entry called by name goes too, as every row that names deleted entries alone",
           first_wrong(("| 1 | `free-one` | x |" not in drift.deletion_companions(before, after, named, None)["routing"],
                        "the row stayed")))
    judged("nothing is taken where nothing was deleted, and a file not given is left alone",
           first_wrong((drift.deletion_companions(before, before, COMPANION_ROUTING, COMPANION_CONTRACTS)["routing"]
                        == COMPANION_ROUTING, "a row was taken"),
                       (drift.deletion_companions(before, after, None, None)["routing"] is None, "a file was made up"),
                       (drift.deletion_companions(before, after, None, None)["compose"] is None, "a file was made up")))
    # The lines of the contracts that speak of one entry alone, whatever list or section holds them, and those that stay.
    lists = """\
routers:
  flash-lite:
    candidates:
      - {entry: free-one}
      - {entry: gem-one}
      - {epoch: "Gemini 3 Pro"}
    last_resort:
      members:
        - gem-one
        - free-one # the keyless one
      reason: "x"
  pro:
    last_resort:
      members:
        - free-one
speech:
  free-one: {id: "One", kind: stt}
  gem-one: {id: "Gem", kind: tts}
placements:
  flash-lite:
    - entry: free-one
      rank: 1
      reason: "r"
  pro:
    - {entry: gem-one, after: free-one, reason: "r"}
"""
    listed = drift.deletion_companions(before, after, None, lists)
    judged("a deletion takes the items, the speech mapping and the router of placements of the entry it takes, and leaves "
           "a list it would empty and the placement of another entry written after it",
           first_wrong((listed["contracts"] == "\n".join(line for number, line in enumerate(lists.split("\n"))
                                                           if number not in {3, 9, 16, 19, 20, 21, 22}), listed["contracts"]),
                       ([(item["line"], item["first"]) for item in listed["mentions"]]
                        == [(13, "- free-one"), (18, "- {entry: gem-one, after: free-one, reason: \"r\"}")],
                        listed["mentions"])))
    alone = lists.replace('  pro:\n    - {entry: gem-one, after: free-one, reason: "r"}\n', "")
    judged("the last router of placements stays, with its item, for a person to read",
           first_wrong(("    - entry: free-one" in drift.deletion_companions(before, after, None, alone)["contracts"],
                        "the router was taken")))
    judged("a contracts file that does not read back as itself less the entry's lines loses none",
           first_wrong((drift.deletion_companions(before, after, None, lists.replace(
               "  free-one: {id", "  free-one: &one {id").replace('reason: "r"}', "reason: *one}"))["removed"]["contracts"] == [],
               "lines were taken")))
    # The declaration of an entry in LITELLM_CALLED_BY_NAME, whole, and no line of the compose check outside the table.
    declared = ('X = {"free-one": 1}\nLITELLM_CALLED_BY_NAME = {\n    "free-one": "a model "\n                "kept by name",\n'
                '    "gem-one": "the same as free-one",\n}\n')
    dropped = drift.deletion_companions(before, after, None, None, declared)
    judged("a deletion takes the declaration of the entry it takes in LITELLM_CALLED_BY_NAME, and lists the one that "
           "names it, not a line outside the table",
           first_wrong((dropped["compose"] == declared.replace('    "free-one": "a model "\n                "kept by name",\n', ""),
                        dropped["compose"]),
                       (dropped["removed"]["compose"] == ["free-one"], dropped["removed"]),
                       ([(item["file"], item["line"]) for item in dropped["mentions"]]
                        == [(".github/scripts/check_compose_template.py", 3)], dropped["mentions"])))
    broken = declared.replace('    "free-one": "a model "\n                "kept by name",\n', '    "free-one": (\n    "a model"),\n')
    judged("a compose check that does not read back as itself less the declaration loses none",
           first_wrong((drift.deletion_companions(before, after, None, None, broken)["compose"] == broken, "lines were taken")))
    result = {"date": "2026-01-01", "providers": [], "removals": {"mentions": taken["mentions"]}}
    body = drift.render_pr_body(dict(result, removals=dict(result["removals"], outcomes=[], changed=True, heads=[])))
    judged("the deletion's body lists those lines under the heading that keeps it for a person",
           first_wrong((REVIEW_HEADING in body and "`.github/LiteLLM_router_contracts.yaml`, ligne 4" in body, body[-600:])))

    # Against the repository's checks, a text model of a provider whose length of answer the check requires is left to
    # a person, and the rows are written from the files given.
    answers = proposal_answers()
    result = run_online(SELFTEST_TEMPLATE, RANKING_KEYS, canned_opener(answers, []), "2026-01-01")
    with_checks = propose_additions(SELFTEST_TEMPLATE, result, companions=(COMPANION_ROUTING, COMPANION_COMPOSE))
    quick = next(finding for report in result["providers"] if report["name"] == "groq"
                 for finding in report["findings"] if finding["id"] == "vendor/quick")
    judged("against the repository's checks, a Groq text model is left to a person, the length of its answer being a "
           "choice no catalogue makes",
           first_wrong(("max_completion_tokens" in quick.get("unproposed", ""), quick.get("unproposed")),
                       (not any(item["id"] == "vendor/quick" for kind in ("ready", "to_verify")
                                for item in with_checks[kind]["items"]), "it was proposed")))
    return failures


def paid_template(mistral="MISTRAL_API_KEY", groq="GROQ_API_KEY"):
    """SELFTEST_TEMPLATE with the entries of Mistral and of Groq commented out and their credentials reading the variables
    named: the real ones, which LITELLM_FREE_API_TIER has a row for, or the template's own, which it has none for."""
    text = SELFTEST_TEMPLATE.replace("MISTRAL_API_KEY_SELFTEST", mistral).replace("GROQ_API_KEY_SELFTEST", groq)
    for name, model, credential in (("large", "mistral/mistral-large-latest", "mistral-selftest"),
                                    ("fast", "groq/vendor/fast", "groq-selftest")):
        entry = ("  - model_name: %s\n    litellm_params:\n      model: %s\n      litellm_credential_name: \"%s\"\n"
                 % (name, model, credential))
        assert entry in text
        text = text.replace(entry, "  # Not routed to: selftest.\n" + "".join(
            "  # " + line[2:] + "\n" if line.startswith("  ") else "  #\n" for line in entry.splitlines()))
    return text.replace("        - large\n", "")


def run_paid_provider_cases():
    """The new models of a provider whose API has no free tier: written commented out and paid, in the ready pull
    request, and nowhere else; those of a free provider, and of one with no row, as ever."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    def ids(part):
        return [(item["provider"], item["id"]) for item in part["items"]]

    paid_row = drift.free_api_tier_table()["MISTRAL_API_KEY"]
    text = paid_template()
    result, proposals = proposal_run(text, proposal_answers(text))
    ready, to_verify = proposals["ready"], proposals["to_verify"]
    item = next((each for each in ready["items"] if each["id"] == "magistral-9"), {})
    lines = ready["text"].split("\n")
    missing = {finding["id"]: finding.get("missing") for report in result["providers"]
               for finding in report["findings"] if finding["kind"] == "new"}
    judged("a new model of a provider whose row says no free tier is ready, commented out, with that row as its reason",
           first_wrong(
               (("mistral", "magistral-9") in ids(ready) and ("mistral", "magistral-9") not in ids(to_verify),
                "ready %r, to verify %r" % (ids(ready), ids(to_verify))),
               (item.get("paid") == "%s (%s)" % (paid_row[1], paid_row[2]), "its reason is %r" % item.get("paid")),
               (missing["magistral-9"] == [], "it misses %r" % missing["magistral-9"]),
               ("  # - model_name: magistral-9" in lines and "  - model_name: magistral-9" not in lines,
                "the entry is not commented out"),
               (any(line.startswith("  # Not routed to: proposed by the drift run on 2026-01-01, paid: ") and paid_row[2] in line
                    for line in lines), "its comment does not say it is paid, with the row's page and day"),
               (not any(line.strip() == "- magistral-9" for line in lines), "it has a slot in a cascade"),
               (ready["complete"], "the ready pull request is incomplete")))
    body = ready["body"]
    section = body.split("## Modèle enregistré comme payant")[-1].split("\n## ")[0] if (
        "## Modèle enregistré comme payant" in body) else ""
    judged("the body lists each paid model on one line under a heading of its own",
           first_wrong(
               ("## Modèle enregistré comme payant" in body, "no heading"),
               (len([line for line in section.split("\n") if line.startswith("- ")]) == 1, "not one line per model"),
               ("`mistral/magistral-9`" in section and paid_row[2] in section, "the line does not name the model and the row"),
               ("### `mistral/magistral-9`" not in body, "the model also has a section as a proposed one"),
               ("Rien à décider" not in body, "a body with free models says there is nothing to decide")))
    judged("the commit message says what it records as paid",
           first_wrong(("mistral/magistral-9" in ready["commit"] and "has no free tier" in " ".join(ready["commit"].split()),
                        ready["commit"])))
    judged("a model of a free provider whose entries are commented out is proposed to verify, as ever",
           first_wrong((("groq", "vendor/quick") in ids(to_verify) and ("groq", "vendor/quick") not in ids(ready),
                        "groq: ready %r, to verify %r" % (ids(ready), ids(to_verify))),
                       (not any("paid" in each for each in to_verify["items"]), "a free provider's item is paid")))
    plain = paid_template("MISTRAL_API_KEY_SELFTEST", "GROQ_API_KEY_SELFTEST")
    unrowed, unrowed_proposals = proposal_run(plain, proposal_answers(plain))
    judged("a model of a provider with no row is proposed to verify, as ever: a person is asked",
           first_wrong((("mistral", "magistral-9") in ids(unrowed_proposals["to_verify"])
                        and ("mistral", "magistral-9") not in ids(unrowed_proposals["ready"]),
                        "ready %r, to verify %r" % (ids(unrowed_proposals["ready"]), ids(unrowed_proposals["to_verify"]))),
                       (not any("paid" in each for kind in ("ready", "to_verify") for each in unrowed_proposals[kind]["items"]),
                        "an item is paid")))
    real = drift.free_api_tier_table
    try:
        drift.free_api_tier_table = lambda: dict(real(), MISTRAL_API_KEY=(True, "free again", "a page, 2026-12-01"))
        _, freed = proposal_run(text, proposal_answers(text))
    finally:
        drift.free_api_tier_table = real
    judged("the day its row says free, a provider's new models are proposed to verify again",
           first_wrong((("mistral", "magistral-9") in ids(freed["to_verify"]) and ("mistral", "magistral-9") not in ids(freed["ready"]),
                        "ready %r, to verify %r" % (ids(freed["ready"]), ids(freed["to_verify"])))))
    _, unread = proposal_run(text, proposal_answers(text), dict(RANKING_KEYS, MODEL_DRIFT_MISTRAL_API_KEY=""))
    judged("the ready pull request is not complete while the catalogue of a paid provider it carries is unread",
           first_wrong((not unread["ready"]["complete"], "complete although Mistral was not read")))
    alone = dict(answers_listing(text), rankings=proposal_answers(text)["rankings"])
    alone["mistral"]["data"].append({"id": "magistral-9", "capabilities": {"completion_chat": True}})
    _, lone = proposal_run(text, alone)
    judged("a pull request with paid models alone has nothing to decide, and no ranking to show",
           first_wrong((ids(lone["ready"]) == [("mistral", "magistral-9")] and ids(lone["to_verify"]) == [],
                        "ready %r, to verify %r" % (ids(lone["ready"]), ids(lone["to_verify"]))),
                       ("Rien à décider" in lone["ready"]["body"] and "## Classement" not in lone["ready"]["body"],
                        "the body asks for a decision or shows a ranking"),
                       (lone["ready"]["commit"].startswith("Record the new LiteLLM models"), lone["ready"]["commit"][:80])))
    # A model the pricing page of a provider that tables its prices states a price for is paid on its own account, even
    # though the provider has free models and an active entry: it is written commented out, in the ready pull request.
    page = ZAI_PRICING + "| GLM-9-Pro | \\$1 | Free | Free | \\$2 |\n"
    zai_template = SELFTEST_TEMPLATE.replace(
        '      model: groq/vendor/fast\n      litellm_credential_name: "groq-selftest"\n',
        '      model: groq/vendor/fast\n      litellm_credential_name: "groq-selftest"\n\n'
        '  - model_name: zai-flash\n    litellm_params:\n      model: zai/glm-9-flash\n'
        '      litellm_credential_name: "zai"\n', 1)
    assert zai_template != SELFTEST_TEMPLATE
    listed = proposal_answers(zai_template)
    listed["zai"]["data"] += [{"id": "glm-9"}, {"id": "glm-9-pro"}, {"id": "glm-9-unpriced"}]
    listed["zai_pricing"] = page
    priced_result, priced = proposal_run(zai_template, listed)
    priced_item = {each["id"]: each for each in priced["ready"]["items"]}
    priced_lines = priced["ready"]["text"].split("\n")
    judged("a model the pricing page states a price for is paid, commented out and in no cascade, with that page as its reason",
           first_wrong(
               (("zai", "glm-9") in ids(priced["ready"]) and ("zai", "glm-9-pro") in ids(priced["ready"]),
                "ready %r" % ids(priced["ready"])),
               (not {("zai", "glm-9"), ("zai", "glm-9-pro")} & set(ids(priced["to_verify"])), "to verify %r" % ids(priced["to_verify"])),
               (priced_item.get("glm-9", {}).get("paid", "").startswith("Z AI prices it on its pricing page (docs.z.ai/"),
                "its reason is %r" % priced_item.get("glm-9", {}).get("paid")),
               ("  # - model_name: glm-9-zai" in priced_lines or any(
                   line.startswith("  # - model_name: glm-9") for line in priced_lines), "the entry is not commented out"),
               (not any(line.strip() in ("- glm-9", "- glm-9-zai") for line in priced_lines), "it has a slot in a cascade"),
               (("zai", "glm-9-unpriced") in ids(priced["to_verify"]), "a model the page does not list is not left to verify: %r"
                % ids(priced["to_verify"]))))
    # Groq's list omits the longest answer, the answer for one model gives it, and the entry is written with it.
    groq_answers = proposal_answers(SELFTEST_TEMPLATE)
    groq_answers["groq_page"] = groq_page((("vendor/quick", "30", "1K", "8K", "200K", "-", "-"),))
    groq_answers["lookups"] = {("groq", "vendor/quick"): {"id": "vendor/quick", "max_completion_tokens": 8192}}
    groq_result, groq_proposals = proposal_run(SELFTEST_TEMPLATE, groq_answers)
    groq_item = next((each for each in groq_proposals["ready"]["items"] + groq_proposals["to_verify"]["items"]
                      if each["id"] == "vendor/quick"), {})
    groq_text = (groq_proposals["ready"].get("text") or "") + (groq_proposals["to_verify"].get("text") or "")
    judged("the longest answer of a new free Groq model is read from the answer for that model and written in its entry",
           first_wrong((groq_item.get("limits", {}).get("max_completion_tokens") == 8192, "limits %r" % groq_item.get("limits")),
                       ("    max_completion_tokens: 8192" in groq_text, "the entry does not carry it")))
    groq_answers["lookups"] = {("groq", "vendor/quick"): {"id": "vendor/quick", "max_completion_tokens": 0}}
    _, groq_unread = proposal_run(SELFTEST_TEMPLATE, groq_answers)
    judged("an answer with no positive longest answer leaves none: nothing is made up",
           first_wrong((not any("max_completion_tokens" in (each.get("limits") or {}) for kind in ("ready", "to_verify")
                                for each in groq_unread[kind]["items"]), "a length was written")))
    # Cloudflare's free allocation is the whole account's: a NEW model is free unless the note of the pricing page names it
    # as needing a paid billing method, and then it is priced. A page that cannot be read makes nothing free.
    cf_answers = proposal_answers(SELFTEST_TEMPLATE)
    cf_answers["cloudflare"][0]["result"] += [cloudflare_model("@cf/vendor/free-model-15"),
                                              cloudflare_model("@cf/vendor/paid-model-15")]

    def cloudflare_findings(answers):
        result, _ = proposal_run(SELFTEST_TEMPLATE, answers)
        report = next(each for each in result["providers"] if each["name"] == "cloudflare")
        return report, {finding["id"]: finding for finding in report["findings"] if finding["kind"] == "new"}

    _, cf_found = cloudflare_findings(cf_answers)
    judged("a new Cloudflare model is free by the account's allocation, and priced when the note of the page names it",
           first_wrong((cf_found["@cf/vendor/free-model-15"]["free"] and not cf_found["@cf/vendor/free-model-15"]["priced"],
                        "the free model is %r" % cf_found["@cf/vendor/free-model-15"]),
                       (cf_found["@cf/vendor/paid-model-15"]["priced"] and not cf_found["@cf/vendor/paid-model-15"]["free"],
                        "the paid one is %r" % cf_found["@cf/vendor/paid-model-15"])))
    for label, page in (("a page of no note", "Our free allocation is **10,000 Neurons per day at no charge**.\n"),
                        ("a page that moved", "Not found."), ("a failed read", http_error(500))):
        report, cf_none = cloudflare_findings(dict(cf_answers, cloudflare_page=page))
        judged("%s makes no Cloudflare model free: it fails safe, to verify" % label,
               first_wrong((report["status"] == "error", "status %r" % report["status"]),
                           (not any(each["free"] for each in cf_none.values()), "a model is free")))
    return failures


def run_provider_route_cases():
    """A kind of model LiteLLM sends through its generic OpenAI client, where its dispatch says neither yes nor no: the run asks
    the provider's endpoint with no key, writes the new models of that kind commented out as uncallable when the endpoint is
    absent, leaves them where they were when it answers or cannot be read, and says the day it answers. Also the kind LiteLLM's
    table answers for typed extraction, an entry written uncallable that never shows a route, and the models an entry routes
    coming before those written commented out under the cap."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    speech_url = drift.PROVIDER_ROUTES[("speech", "vercel")]
    hearing_url = drift.PROVIDER_ROUTES[("transcription", "vercel")]
    lookup = drift.LiteLLMLookup({("speech", "vercel_ai_gateway"): "unknown", ("transcription", "vercel_ai_gateway"): "unknown",
                                  ("extraction", "vercel_ai_gateway"): "unsupported", ("rerank", "vercel_ai_gateway"): "unsupported",
                                  ("image", "openai"): "supported"}, "9.9.9")
    one = ("vendor/vc-one", True, "chat")

    def run(fresh, routes=None, text=COVERAGE_TEMPLATE):
        """One online run on "text" with the new Vercel models "fresh" ([(id, kind)]) free, the endpoints answering "routes"
        ({address: status}), and the proposals built with the stand-in lookup."""
        calls = []
        listed = {"object": "list", "data": coverage_answers()["vercel"]["data"] + [
            vercel_model(identifier, "language" if kind == "chat" else kind) for identifier, kind in fresh]}
        answers = coverage_answers(vercel=listed, vercel_page=vercel_page([one] + [(identifier, True, kind) for identifier, kind in fresh]),
                                   routes=routes or {})
        result = run_online(text, COVERAGE_KEYS, canned_opener(answers, calls), "2026-01-01")
        result["litellm_routes"] = {"version": "9.9.9", "error": None}
        proposals = drift.propose_additions(text, result, lookup=lookup)
        new = {finding["id"]: finding for report in result["providers"] if report["name"] == "vercel"
               for finding in report["findings"] if finding["kind"] == "new"}
        return result, proposals, new, answers, render_summary(result, "selftest", link=None)

    audio = [("vendor/vc-say-9", "speech"), ("vendor/vc-hear-9", "transcription")]
    result, proposals, new, answers, summary = run(audio, {speech_url: 404, hearing_url: 404})
    items = {item["id"]: item for item in proposals["ready"]["items"]}
    text = proposals["ready"].get("text") or ""
    asked = answers.get("route_requests", [])
    judged("an endpoint of the provider that answers 404 where LiteLLM sends a kind writes its new models commented out as "
           "uncallable, with the host, the path and the day, and they leave the report",
           first_wrong((sorted(url for url, _, _ in asked) == sorted([speech_url, hearing_url]), "asked %r" % asked),
                       (all("Authorization" not in headers and data == b"{}" for _, headers, data in asked),
                        "a key or a body was sent: %r" % asked),
                       (items.get("vendor/vc-say-9", {}).get("uncallable")
                        == "ai-gateway.vercel.sh answers 404 to POST /v1/audio/speech, where LiteLLM sends it (read 2026-01-01)",
                        "item %r" % items.get("vendor/vc-say-9")),
                       (items.get("vendor/vc-hear-9", {}).get("uncallable", "").startswith(
                           "ai-gateway.vercel.sh answers 404 to POST /v1/audio/transcriptions"), "item %r" % items.get("vendor/vc-hear-9")),
                       (all(new[each].get("set_aside") and new[each].get("proposed") == "ready" and not new[each].get("unproposed")
                            for each in ("vendor/vc-say-9", "vendor/vc-hear-9")), "findings %r" % new),
                       ("  # Not routed to: proposed by the drift run on 2026-01-01, LiteLLM cannot call it: ai-gateway.vercel.sh answers "
                        "404 to POST /v1/audio/speech, where LiteLLM sends it (read 2026-01-01)." in text.split("\n"), "the comment"),
                       ("  #     mode: audio_speech" in text and "  #     model: vercel_ai_gateway/vendor/vc-say-9" in text,
                        "the entry is not written commented out in its mode"),
                       (drift.UNCALLABLE_NOTE.fullmatch("  # Not routed to: proposed by the drift run on 2026-01-01, LiteLLM cannot call it: "
                                                        "%s." % items.get("vendor/vc-say-9", {}).get("uncallable", "")),
                        "the comment is not one the run re-reads"),
                       ("**absente**" in summary and speech_url in summary, "the report does not say it")))

    for purpose, status, state in (("answers 400, showing an endpoint there", 400, "elle répond"),
                                   ("refuses for want of a key, which says nothing of the path", 401, "non lue"),
                                   ("fails", 503, "non lue")):
        result, proposals, new, answers, summary = run(audio, {speech_url: status, hearing_url: status})
        judged("an endpoint that %s leaves the new models of its kind where they were, and the report says so" % purpose,
               first_wrong((not any(item.get("uncallable") for item in proposals["ready"]["items"]), "written as uncallable"),
                           (all(new[each].get("unproposed") and not new[each].get("set_aside") for each in ("vendor/vc-say-9", "vendor/vc-hear-9")),
                            "findings %r" % new),
                           (state in summary, "the report: %s" % "\n".join(line for line in summary.split("\n") if "Route" in line))))

    result, proposals, new, answers, summary = run([("vendor/vc-chat-9", "chat")], {speech_url: 404, hearing_url: 404})
    judged("no endpoint is asked when the run has no new model of its kind and the file no entry written for want of it",
           first_wrong((answers.get("route_requests", []) == [], "asked %r" % answers.get("route_requests")),
                       ("Route `POST" not in summary, "the report names a route")))

    # An entry written as uncallable for want of the endpoint: the endpoint is asked again with no new model, and the day it
    # answers the report says the entry is to be read again.
    written, problem = drift.build_additions(COVERAGE_TEMPLATE, "2025-12-31", "ready", [
        {"provider": "vercel", "id": "vendor/vc-said-8", "name": "vc-said-8-vercel", "usage": "speech",
         "uncallable": "ai-gateway.vercel.sh answers 404 to POST /v1/audio/speech, where LiteLLM sends it (read 2025-12-31)"}])
    result, proposals, new, answers, summary = run([], {speech_url: 400}, text=written or COVERAGE_TEMPLATE)
    route_lines = [line for line in summary.split("\n") if line.startswith("Route ")]
    judged("an endpoint entries were written uncallable for is asked at every run, and the day it answers the report says they "
           "are to be read again, and no entry is re-activated by itself",
           first_wrong((problem is None, "the template does not build: %s" % problem),
                       ([url for url, _, _ in answers.get("route_requests", [])] == [speech_url], "asked %r" % answers.get("route_requests")),
                       (len(route_lines) == 1 and "elle répond" in route_lines[0] and "à relire" in route_lines[0], "report %r" % route_lines),
                       (not proposals["ready"]["items"], "items %r" % proposals["ready"]["items"])))
    result, proposals, new, answers, summary = run([("vendor/vc-say-10", "speech")], {speech_url: 404}, text=written or COVERAGE_TEMPLATE)
    judged("an entry written uncallable shows no route: the next new model of its kind is written uncallable as well",
           first_wrong((not drift.route_known(addition_entries((written or "").split("\n")), "vercel", "speech"), "it shows a route"),
                       ({item["id"]: item for item in proposals["ready"]["items"]}.get("vendor/vc-say-10", {}).get("uncallable", "")
                        .startswith("ai-gateway.vercel.sh answers 404"), "items %r" % proposals["ready"]["items"]),
                       (drift.addition_anchor(addition_entries((written or "").split("\n")), "vercel", "speech")["name"] == "vc-one",
                        "an uncallable entry is the anchor")))

    # The same for a kind LiteLLM's dispatch refuses: an entry an earlier run wrote for it does not make the next one routable.
    extractor, problem = drift.build_additions(COVERAGE_TEMPLATE, "2025-12-31", "ready", [
        {"provider": "vercel", "id": "vendor/vc-extract-8", "name": "vc-extract-8-vercel", "usage": "extraction",
         "uncallable": "litellm.extraction refuses the vercel_ai_gateway prefix (read 2025-12-31)"}])
    result, proposals, new, answers, summary = run([("vendor/vc-extract-10", "extraction")], text=extractor or COVERAGE_TEMPLATE)
    judged("an extractor that follows one written uncallable is written uncallable too, not refused a slot of a router that does "
           "not route to its provider",
           first_wrong((problem is None, "the template does not build: %s" % problem),
                       (drift.slot_refusal("vercel", "extraction") is not None, "Vercel is a provider of the extraction router"),
                       ({item["id"]: item for item in proposals["ready"]["items"]}.get("vendor/vc-extract-10", {}).get("uncallable")
                        == "litellm.extraction refuses the vercel_ai_gateway prefix (read 2026-01-01)",
                        "finding %r" % new.get("vendor/vc-extract-10"))))

    # Typed extraction: LiteLLM's table answers for it, as it does for decisions.
    result, proposals, new, answers, summary = run([("vendor/vc-extract-9", "extraction")])
    judged("a new extraction model of a provider LiteLLM has no extraction configuration for is written uncallable",
           first_wrong((drift.LITELLM_DISPATCH.get("extraction") == "litellm.extraction", "extraction has no lookup"),
                       ({item["id"]: item for item in proposals["ready"]["items"]}.get("vendor/vc-extract-9", {}).get("uncallable")
                        == "litellm.extraction refuses the vercel_ai_gateway prefix (read 2026-01-01)",
                        "finding %r" % new.get("vendor/vc-extract-9")),
                       ("  #     mode: extraction" in (proposals["ready"].get("text") or ""), "not written in its mode")))

    # Under the cap, a model an entry routes comes before one written commented out, whatever order the catalogue gives.
    saved = drift.PROPOSAL_LIMIT
    drift.PROPOSAL_LIMIT = 1
    try:
        result, proposals, new, answers, summary = run([("vendor/vc-a-say-9", "speech"), ("vendor/vc-z-pic-9", "image")],
                                                       {speech_url: 404})
    finally:
        drift.PROPOSAL_LIMIT = saved
    order = [finding["id"] for report in result["providers"] if report["name"] == "vercel" for finding in report["findings"]
             if finding["kind"] == "new"]
    judged("under the cap, the model an entry routes is proposed and the one written commented out waits a run",
           first_wrong((order.index("vendor/vc-a-say-9") < order.index("vendor/vc-z-pic-9"),
                        "the case no longer puts the uncallable model first: %r" % order),
                       ([item["id"] for item in proposals["ready"]["items"]] == ["vendor/vc-z-pic-9"],
                        "items %r" % proposals["ready"]["items"]),
                       ("au-delà" in (new["vendor/vc-a-say-9"].get("unproposed") or ""), "finding %r" % new["vendor/vc-a-say-9"])))
    return failures


def run_litellm_route_cases():
    """The route of a NEW model that is not a chat one, settled by what LiteLLM's own dispatch says of its kind under its
    provider's prefix: a handler of its own makes it ready, a refusal sets it aside with the function and the version
    that said so, a kind with no lookup and a lookup that gave nothing leave it to be verified, and nothing but a
    lookup that read LiteLLM ever says "supported". The lookup is a stand-in, so no case needs LiteLLM."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    import LiteLLM_dispatch_probe as probe

    def stand_in(answers, version="9.9.9", error=None):
        return drift.LiteLLMLookup(answers, version, error)

    painter = ("openrouter", "vendor/painter-10:free")

    def run(lookup):
        result = run_online(SELFTEST_TEMPLATE, RANKING_KEYS, canned_opener(usage_answers(), []), "2026-01-01")
        proposals = propose_additions(SELFTEST_TEMPLATE, result, lookup=lookup)
        findings = {(report["name"], finding["id"]): finding for report in result["providers"]
                    for finding in report["findings"] if finding["kind"] == "new"}
        proposed = {(item["provider"], item["id"]): kind for kind, part in proposals.items() for item in part["items"]}
        return findings, proposed, proposals

    # An OpenRouter image model, free by its catalogue: only its route is missing, which is what each case below moves.
    findings, proposed, _ = run(None)
    judged("with no lookup, a new model of a kind the file does not serve yet stays to be verified, as it always was",
           first_wrong((proposed.get(painter) == "to_verify", "kind: %r" % proposed.get(painter)),
                       ([what for what, _ in findings[painter]["missing"]] == ["route"],
                        "missing: %r" % findings[painter]["missing"]),
                       ("route_by" not in findings[painter], "a route was said to be read")))
    findings, proposed, proposals = run(stand_in({("image", "openrouter"): "supported"}))
    judged("a kind LiteLLM has a handler of its own for under the provider's prefix is ready, and says where it was read",
           first_wrong((proposed.get(painter) == "ready", "kind: %r" % proposed.get(painter)),
                       (findings[painter]["missing"] == [], "missing: %r" % findings[painter]["missing"]),
                       (findings[painter].get("route_by") == "`litellm.image_generation` de LiteLLM 9.9.9",
                        "read in: %r" % findings[painter].get("route_by"))))
    findings, proposed, proposals = run(stand_in({("image", "openrouter"): "unsupported"}))
    written = {item["id"]: item for item in proposals["ready"]["items"]}.get(painter[1], {})
    reason = "litellm.image_generation refuses the openrouter prefix (read 2026-01-01)"
    judged("a kind LiteLLM refuses under the provider's prefix is written commented out and not routed, with the function, the version and the prefix",
           first_wrong((proposed.get(painter) == "ready", "kind: %r" % proposed.get(painter)),
                       (findings[painter].get("set_aside") is True, "not marked as set aside"),
                       (not findings[painter].get("missing"), "it still asks a person: %r" % findings[painter].get("missing")),
                       (written.get("uncallable") == reason and set(written) == {"provider", "id", "name", "usage", "uncallable"},
                        "item: %r" % written),
                       ("# Not routed to: proposed by the drift run on 2026-01-01, LiteLLM cannot call it: %s." % reason
                        in proposals["ready"]["text"], "the comment is not written"),
                       ("  # - model_name: %s" % written.get("name") in proposals["ready"]["text"], "the entry is not commented out"),
                       ("9.9.9" not in written.get("uncallable", "") and "9.9.9" not in proposals["ready"]["text"],
                        "the comment names a version"),
                       (not any(line.strip().startswith("- " + written.get("name", "?")) and not line.strip().startswith("# ")
                                for line in proposals["ready"]["text"].split("\n")),
                        "the name is a member of a list")))
    findings, proposed, _ = run(stand_in({("image", "openrouter"): "unknown"}))
    judged("a kind LiteLLM serves through its generic client, which says neither yes nor no, stays to be verified",
           first_wrong((proposed.get(painter) == "to_verify", "kind: %r" % proposed.get(painter)),
                       ("route" in [what for what, _ in findings[painter]["missing"]], "no route missing"),
                       (not findings[painter].get("set_aside"), "set aside")))
    findings, proposed, _ = run(stand_in({("image", "openrouter"): "supported", ("moderation", "openrouter"): "supported"},
                                         error="le sondage de LiteLLM s'est arrêté avec le code 1"))
    judged("a lookup that failed, whatever its answers, never says supported: the route stays to be verified",
           first_wrong((proposed.get(painter) == "to_verify", "kind: %r" % proposed.get(painter)),
                       ("route_by" not in findings[painter], "a route was said to be read"),
                       (not findings[painter].get("set_aside"), "set aside")))
    findings, proposed, _ = run(stand_in({("rerank", "openrouter"): "supported"}))
    rerank = ("openrouter", "vendor/rank-11:free")
    judged("a pair of UNCALLABLE_PAIRS stays refused, whatever the lookup says of it",
           first_wrong(("UNCALLABLE_PAIRS" in findings[rerank].get("unproposed", ""), "not refused by the table"),
                       (rerank not in proposed, "proposed")))

    # The re-check: an entry an earlier run wrote as uncallable is asked again, and comes back the day LiteLLM supports it.
    old_item = {"provider": "openrouter", "id": "vendor/old-paint:free", "name": "old-paint-free", "usage": "image",
                "uncallable": "litellm.image_generation refuses the openrouter prefix (read 2025-12-31)"}
    base, problem = drift.build_additions(SELFTEST_TEMPLATE, "2025-12-31", "ready", [old_item])

    def recheck(lookup):
        result = run_online(base, RANKING_KEYS, canned_opener(usage_answers(), []), "2026-01-01")
        result["litellm_routes"] = {"version": "9.9.9", "error": None}
        proposals = propose_additions(base, result, lookup=lookup)
        return [item for item in proposals["ready"]["items"] if item.get("reactivate")], proposals["ready"]

    still, ready = recheck(stand_in({("image", "openrouter"): "unsupported"}))
    judged("an entry written as uncallable that LiteLLM still refuses is left as it is",
           first_wrong((problem is None, "the template does not build: %s" % problem),
                       (still == [], "re-activated: %r" % still),
                       ("  # - model_name: old-paint-free" in base and "LiteLLM cannot call it: litellm.image_generation refuses "
                        "the openrouter prefix (read 2025-12-31)." in base, "the entry was not written commented out"),
                       ("  - model_name: old-paint-free" not in ready.get("text", "").split("\n"),
                        "the pull request makes it active")))
    for purpose, lookup in (("a lookup that gave nothing", stand_in({("image", "openrouter"): "supported"}, error="x")),
                            ("an answer that is unknown", stand_in({("image", "openrouter"): "unknown"})),
                            ("no lookup", None)):
        again, _ = recheck(lookup)
        judged("an entry written as uncallable is not re-activated on %s" % purpose, None if again == [] else "re-activated")
    again, ready = recheck(stand_in({("image", "openrouter"): "supported"}))
    lines = ready.get("text", "").split("\n")
    judged("an entry written as uncallable that LiteLLM now supports is re-activated in the ready pull request, as an addition",
           first_wrong((len(again) == 1 and again[0] == {"provider": "openrouter", "id": "vendor/old-paint:free",
                                                          "name": "old-paint-free", "usage": "image", "reactivate": True},
                        "items: %r" % again),
                       ("  - model_name: old-paint-free" in lines and "  # - model_name: old-paint-free" not in lines,
                        "the entry is not active, or still commented"),
                       (not any("cannot call it" in line and "old-paint" in line for line in lines)
                        and "LiteLLM cannot call it: litellm.image_generation refuses the openrouter prefix (read 2025-12-31)." not in
                        ready["text"], "the comment of its refusal stays"),
                       ("Proposed by the drift run on 2026-01-01" in ready["text"], "no comment of an addition"),
                       ("Réactivation" in ready["body"] and "LiteLLM 9.9.9" in ready["body"], "the body does not say it"),
                       ("re-activates" in ready["commit"], "the commit does not say it")))
    # A hand-written commented-out entry is no entry of this run: it is never re-activated.
    hand = base.replace("LiteLLM cannot call it: litellm.image_generation refuses the openrouter prefix (read 2025-12-31).",
                        "Not routed to: written by hand.").replace("Not routed to: proposed by the drift run on 2025-12-31, "
                                                                    "Not routed to: written by hand.", "Not routed to: by hand.")
    hand_result = run_online(hand, RANKING_KEYS, canned_opener(usage_answers(), []), "2026-01-01")
    judged("a commented-out entry the run did not write as uncallable is never re-activated",
           first_wrong((not [item for item in propose_additions(
               hand, hand_result, lookup=stand_in({("image", "openrouter"): "supported"}))["ready"]["items"]
               if item.get("reactivate")], "re-activated")))

    entries = addition_entries(SELFTEST_TEMPLATE.split("\n"))
    unsupported = stand_in({("rerank", "groq"): "unsupported", ("rerank", "gemini"): "supported",
                            ("moderation", "groq"): "supported", ("speech", "groq"): "supported"})
    no_free = {"free": True, "usage": "rerank"}

    def route_missing(provider, usage, lookup, served=entries):
        return "route" in [what for what, _ in drift.missing_facts({}, provider, dict(no_free, usage=usage), served, lookup)]

    judged("covered and supported: no route is missing; covered and unsupported, a kind with no lookup and no lookup at all: it is",
           first_wrong((not route_missing("gemini", "rerank", unsupported), "a supported route is missing"),
                       (route_missing("groq", "rerank", unsupported), "an unsupported route is not missing"),
                       (route_missing("groq", "moderation", unsupported), "a kind with no lookup was taken from the answers"),
                       (route_missing("groq", "rerank", None), "no lookup said supported"),
                       (route_missing("groq", "speech", stand_in({("speech", "groq"): "supported"}, error="x")),
                        "a failed lookup said supported")))
    routes = stand_in({("decision", "openrouter"): "supported", ("decision", "vercel_ai_gateway"): "supported",
                       ("decision", "gemini"): "supported", ("decision", "groq"): "unsupported",
                       ("realtime", "gemini"): "supported", ("realtime", "vercel_ai_gateway"): "unsupported",
                       ("realtime", "openrouter"): "unknown"})
    judged("the decision and the live session are kinds LiteLLM's dispatch is asked about: a route it has is not missing, one it has "
           "not is, and one it does not say stays to be verified",
           first_wrong((set(drift.LITELLM_DISPATCH) >= {"decision", "realtime"}, "a kind has no lookup"),
                       (not route_missing("openrouter", "decision", routes) and not route_missing("vercel", "decision", routes)
                        and not route_missing("gemini", "decision", routes), "a decision route LiteLLM has is missing"),
                       (route_missing("groq", "decision", routes), "a provider LiteLLM has no decision route for is not missing it"),
                       (not route_missing("gemini", "realtime", routes), "a live route LiteLLM has is missing"),
                       (route_missing("vercel", "realtime", routes), "a provider LiteLLM has no live route for is not missing it"),
                       (route_missing("openrouter", "realtime", routes), "a verdict that is unknown said supported"),
                       (drift.litellm_verdict("vercel", "realtime", entries, routes) == "unsupported", "the refusal is not read"),
                       (drift.litellm_uncallable("vercel", "realtime", entries, routes, "2026-01-01")
                        == "litellm._arealtime refuses the vercel_ai_gateway prefix (read 2026-01-01)", "the reason of the refusal"),
                       (drift.litellm_uncallable("vercel", "decision", entries, routes, "2026-01-01") is None,
                        "a decision route LiteLLM has is said refused")))
    served = [entry for entry in entries if entry["fields"].get("mode") in drift.USAGE_MODES.values()]
    entry = served[0] if served else None
    provider_served = (attribute(entry["fields"].get("model"), entry["fields"].get("api_base")) or (None,))[0] if entry else None
    usage_served = next((usage for usage, mode in drift.USAGE_MODES.items()
                         if entry and mode == entry["fields"]["mode"]), None)
    own_prefix = entry["fields"]["model"].split("/")[0] if entry else None
    judged("what the file already serves through the provider is known without asking, and a refusal that concerns another "
           "prefix, or that a failed lookup gives, does not undo it",
           first_wrong((provider_served is not None and usage_served in drift.LITELLM_DISPATCH,
                        "the selftest template serves no kind with a lookup: %r" % (entry and entry["fields"].get("mode"),)),
                       (drift.route_known(served, provider_served, usage_served), "a served route is not known"),
                       (drift.route_known(served, provider_served, usage_served,
                                          stand_in({(usage_served, own_prefix + "-other"): "unsupported"})),
                        "a refusal of another prefix undid a served route"),
                       (drift.litellm_verdict(provider_served, usage_served, served,
                                              stand_in({(usage_served, own_prefix): "unsupported"}, error="x"))
                        is None, "a failed lookup refused a served route")))
    # An active entry the run wrote before it read LiteLLM's refusal, under the very prefix LiteLLM refuses, answers an
    # error to every call: it proves no route, and a new model of its kind is written uncallable like the first one was.
    live = addition_entries("""model_list:
  - model_name: live-vercel
    model_info:
      mode: realtime
      access_groups: ["LLM", "Public-Data-Only"]
    litellm_params:
      model: vercel_ai_gateway/openai/live-1
      litellm_credential_name: "vercel-ai-gateway"
""".split("\n"))
    refusing = stand_in({("realtime", "vercel_ai_gateway"): "unsupported"})
    judged("an entry written under the prefix LiteLLM's dispatch refuses for its kind proves no route, and the refusal is read",
           first_wrong(([each["name"] for each in live] == ["live-vercel"] and not live[0]["uncallable"], "the stand-in entry"),
                       (drift.route_known(live, "vercel", "realtime"), "the entry is not counted with no lookup"),
                       (not drift.route_known(live, "vercel", "realtime", refusing), "a refused entry showed a route"),
                       (drift.litellm_verdict("vercel", "realtime", live, refusing) == "unsupported", "the refusal is not read"),
                       (drift.litellm_uncallable("vercel", "realtime", live, refusing, "2026-01-01")
                        == "litellm._arealtime refuses the vercel_ai_gateway prefix (read 2026-01-01)", "the reason of the refusal"),
                       (drift.litellm_verdict("vercel", "realtime", live, stand_in({("realtime", "vercel_ai_gateway"): "supported"}))
                        is None, "a supported route the entry shows was asked again")))
    judged("the prefix LiteLLM sees is the one the entry is written with: an OpenAI-compatible provider's is openai, Voyage's voyage",
           first_wrong((drift.litellm_prefix("sambanova") == "openai", drift.litellm_prefix("sambanova")),
                       (drift.litellm_prefix("voyageai") == "voyage", drift.litellm_prefix("voyageai")),
                       (drift.litellm_prefix("nvidia") == "nvidia_nim", drift.litellm_prefix("nvidia")),
                       (drift.litellm_prefix("gemini") == "gemini", drift.litellm_prefix("gemini"))))
    judged("the call types asked are modes the template has, and the probe asks the same ones",
           first_wrong((set(drift.LITELLM_DISPATCH) <= set(drift.USAGE_MODES), "a call type has no mode"),
                       (set(probe.CALLS) | set(probe.READ_TYPES) == set(drift.LITELLM_DISPATCH),
                        "the probe asks %r" % sorted(set(probe.CALLS) | set(probe.READ_TYPES))),
                       ("moderation" not in drift.LITELLM_DISPATCH, "moderation has no lookup")))

    # parse(): what the file of the probe job becomes. It is data from a job that ran a package nobody here reviewed, so
    # whatever is not exactly what the probe writes is refused whole.
    answers = {"rerank cohere": "supported", "rerank openrouter": "unsupported", "image openrouter": "supported",
               "speech groq": "unknown", "decision openrouter": "supported", "decision groq": "unsupported",
               "extraction cloudflare": "supported", "extraction groq": "unsupported",
               "realtime gemini": "supported", "realtime openai": "supported", "realtime groq": "unsupported"}
    good_said = {"version": "9.9.9", "canaries": True, "answers": answers}
    good = json.dumps(good_said)
    read = drift.LiteLLMLookup.parse(good)
    judged("the probe's file is read into a lookup that names the version",
           first_wrong((read.error is None and read.version == "9.9.9", "error %r" % read.error),
                       (read.verdict("rerank", "openrouter") == "unsupported", "rerank"),
                       (read.verdict("image", "openrouter") == "supported", "image"),
                       (read.verdict("speech", "groq") is None, "unknown said something"),
                       (read.verdict("decision", "openrouter") == "supported" and read.verdict("decision", "groq") == "unsupported",
                        "decision"),
                       (read.verdict("realtime", "gemini") == "supported" and read.verdict("realtime", "groq") == "unsupported",
                        "realtime"),
                       (read.verdict("transcription", "groq") is None, "an unasked pair said something"),
                       (read.verdict("moderation", "groq") is None, "a kind with no lookup said something")))

    def with_(**changes):
        return json.dumps(dict(good_said, **changes))

    def without(*pairs):
        return with_(answers={key: value for key, value in answers.items() if key not in pairs})

    for purpose, text, said in (
            ("it is no JSON", "not json", "ne se valide pas"),
            ("it is no object", "[1]", "ne se valide pas"),
            ("it is empty", "", "ne se valide pas"),
            ("it is over the size cap", good + " " * drift.LITELLM_ROUTES_LIMIT, "ne se valide pas"),
            ("it has a key more", with_(extra=1), "ne se valide pas"),
            ("it has no version", json.dumps({"canaries": True, "answers": answers}), "ne se valide pas"),
            ("its version is a number", with_(version=9), "ne se valide pas"),
            ("its version is not one of a release", with_(version="9.9.9; rm -rf /"), "ne se valide pas"),
            ("its version is a line of text", with_(version="9.9.9\nmore"), "ne se valide pas"),
            ("its version is far too long", with_(version="9." * 400 + "9"), "ne se valide pas"),
            ("its canaries are not a flag", with_(canaries="true"), "ne se valide pas"),
            ("its canaries say they disagree", with_(canaries=False), "ne se valide pas"),
            ("its answers are a list", with_(answers=[]), "ne se valide pas"),
            ("it answers a pair nobody asked", with_(answers=dict(answers, **{"rerank evil": "supported"})), "ne se valide pas"),
            ("it answers a kind with no lookup", with_(answers=dict(answers, **{"moderation openrouter": "supported"})), "ne se valide pas"),
            ("it answers with a verdict it does not have", with_(answers=dict(answers, **{"speech groq": "maybe"})), "ne se valide pas"),
            ("it answers with a verdict that is no text", with_(answers=dict(answers, **{"speech groq": None})), "ne se valide pas"),
            ("a key has three parts", with_(answers=dict(answers, **{"speech groq x": "unknown"})), "ne se valide pas"),
            ("a key has no space", with_(answers=dict(answers, speechgroq="unknown")), "ne se valide pas"),
            ("the first canary is missing", without("rerank cohere"), "cas témoins"),
            ("the second canary is missing", without("rerank openrouter"), "cas témoins"),
            ("the first canary says the wrong thing", with_(answers=dict(answers, **{"rerank cohere": "unsupported"})), "cas témoins"),
            ("the second canary says the wrong thing", with_(answers=dict(answers, **{"rerank openrouter": "supported"})), "cas témoins"),
            ("a decision canary is missing", without("decision openrouter"), "cas témoins"),
            ("the decision canary of a provider with no route is missing", without("decision groq"), "cas témoins"),
            ("an extraction canary is missing", without("extraction cloudflare"), "cas témoins"),
            ("the extraction canary of a provider with no route says supported",
             with_(answers=dict(answers, **{"extraction groq": "supported"})), "cas témoins"),
            ("a realtime canary is missing", without("realtime gemini"), "cas témoins"),
            ("a realtime canary of an explicit branch is missing", without("realtime openai"), "cas témoins"),
            ("the realtime canary of a provider with no route is missing", without("realtime groq"), "cas témoins"),
            ("a decision canary says the wrong thing", with_(answers=dict(answers, **{"decision openrouter": "unsupported"})), "cas témoins"),
            ("the decision canary of a provider with no route says supported", with_(answers=dict(answers, **{"decision groq": "supported"})),
             "cas témoins"),
            ("a realtime canary says the wrong thing", with_(answers=dict(answers, **{"realtime gemini": "unsupported"})), "cas témoins"),
            ("a realtime canary of an explicit branch says unknown", with_(answers=dict(answers, **{"realtime openai": "unknown"})),
             "cas témoins"),
            ("the realtime canary of a provider with no route says supported", with_(answers=dict(answers, **{"realtime groq": "supported"})),
             "cas témoins")):
        lookup = drift.LiteLLMLookup.parse(text)
        judged("a file where %s answers nothing, and says why" % purpose,
               first_wrong((lookup.error is not None and said in lookup.error, "error %r" % lookup.error),
                           (lookup.verdict("rerank", "openrouter") is None and lookup.verdict("image", "openrouter") is None
                            and lookup.verdict("rerank", "cohere") is None, "it answered")))
    judged("a file that is no text answers nothing",
           first_wrong((drift.LiteLLMLookup.parse(None).error is not None, "no error"),
                       (drift.LiteLLMLookup.parse(b"{}").error is not None, "bytes were taken")))
    with tempfile.TemporaryDirectory() as folder:
        routes = Path(folder) / "routes.json"
        routes.write_text(good, encoding="utf-8")
        found = drift.LiteLLMLookup.read(str(routes))
        routes.write_bytes(b"\xff\xfe")
        binary = drift.LiteLLMLookup.read(str(routes))
        missing = drift.LiteLLMLookup.read(str(Path(folder) / "none.json"))
        folder_read = drift.LiteLLMLookup.read(folder)
        routes.write_text(good + " " * drift.LITELLM_ROUTES_LIMIT, encoding="utf-8")
        huge = drift.LiteLLMLookup.read(str(routes))
    judged("the file is read from disk, and a file that is missing, binary, a folder or too large answers nothing",
           first_wrong((found.error is None and found.verdict("image", "openrouter") == "supported", "error %r" % found.error),
                       (all(each.error and each.verdict("image", "openrouter") is None for each in (binary, missing, folder_read, huge)),
                        "one answered")))
    pairs = {tuple(pair) for pair in drift.litellm_pairs()}
    judged("the pairs the probe is asked are every kind with a lookup under every provider's prefix, and the canaries",
           first_wrong((set(drift.LITELLM_CANARIES) <= pairs, "a canary is not asked"),
                       (all((usage, drift.litellm_prefix(provider)) in pairs for usage in drift.LITELLM_DISPATCH
                            for provider in PROVIDER_LABELS), "a provider is not asked"),
                       ({usage for usage, _ in pairs} == set(drift.LITELLM_DISPATCH), "a kind with no lookup is asked"),
                       (drift.LITELLM_CANARIES == probe.CANARY_ANSWERS, "the canaries are not the probe's"),
                       (len(json.dumps(drift.litellm_pairs())) < drift.LITELLM_ROUTES_LIMIT // 4, "the file could not hold the answers")))
    judged("the script holds no way to run LiteLLM: it takes the answers as a file",
           first_wrong((not hasattr(drift, "subprocess"), "the script imports subprocess"),
                       (not hasattr(drift, "LITELLM_PROBE"), "the script knows where the probe is")))

    # The reading of LiteLLM's own words, in the probe.
    judged("the probe reads a handler that reached the shut socket as supported, a refusal as unsupported, anything else as unknown",
           first_wrong(*[(probe.classify(message) == verdict, "%r is %s" % (message, probe.classify(message)))
                         for message, verdict in (
                             ("MistralAudioTranscriptionException: %s" % probe.SHUT, "supported"),
                             ("APIConnectionError: OpenrouterException - %s" % probe.SHUT, "supported"),
                             ("APIConnectionError: OpenrouterException - Unsupported provider: openrouter", "unsupported"),
                             ("UnsupportedEndpointError: cloudflare/x does not support audio transcription.", "unsupported"),
                             ("LiteLLMUnknownProvider: Unmapped LLM provider for this endpoint.", "unsupported"),
                             ("Exception: Unable to map the custom llm provider=voyage to a known provider", "unsupported"),
                             ("BadRequestError: invalid provider: groq", "unsupported"),
                             ("APIConnectionError: Connection error.", "unknown"),
                             ("InternalServerError: GroqException - Connection error.", "unknown"),
                             ("BadRequestError: Cohere Parse cannot read this document", "unknown"),
                             (probe.RETURNED, "unsupported"),
                             ("", "unknown"))]))

    class Stand:
        """A LiteLLM whose every call fails the way a test says."""
        def __init__(self, error):
            self.error = error

        def __getattr__(self, name):
            def function(**keywords):
                if self.error is not None:
                    raise self.error
            return function

    judged("the probe turns what a dispatch raises into its text, and a call that raises nothing into the mark that no handler "
           "was reached, which is a refusal: a handler would have hit the shut socket",
           first_wrong((probe.call(Stand(ValueError("Unsupported provider: x")), "rerank", "x")
                        == "ValueError: Unsupported provider: x", "text"),
                       (probe.call(Stand(None), "embeddings", "x") == probe.RETURNED, "a call that raised nothing has no mark"),
                       (probe.classify(probe.call(Stand(None), "image", "x")) == "unsupported",
                        "image generation that returns an empty response for a provider it has no branch for is not unsupported"),
                       (probe.classify(probe.call(Stand(None), "moderation", "x")) == "unknown", "a kind not asked is not unknown")))

    probe_said = io.StringIO()
    with contextlib.redirect_stdout(probe_said):
        probe_failed = probe.selftest()
    judged("the probe's own cases hold: the source of the function that opens a session read as a shape it knows or not at all, "
           "and the verdicts read from the tables of a LiteLLM that is made up",
           None if probe_failed == 0 else probe_said.getvalue()[-400:])

    # What the report says of the run.
    result = run_online(SELFTEST_TEMPLATE, RANKING_KEYS, canned_opener(usage_answers(), []), "2026-01-01")
    lines = {label: drift.litellm_report_line(state) for label, state in (
        ("read", {"version": "9.9.9", "error": None}),
        ("none", {"version": None, "error": "aucune réponse de LiteLLM n'a été donnée"}))}
    result["litellm_routes"] = {"version": "9.9.9", "error": None}
    summary = render_summary(result, "selftest")
    judged("the report says which LiteLLM was read and for which kinds, or that none was and what that costs",
           first_wrong(("LiteLLM 9.9.9" in lines["read"] and all("`%s`" % function in lines["read"]
                                                                  for function in drift.LITELLM_DISPATCH.values()),
                        "read: %r" % lines["read"]),
                       ("non lues" in lines["none"] and "reste à vérifier" in lines["none"], "none: %r" % lines["none"]),
                       (lines["read"] in summary, "the summary does not say it")))
    return failures



def run_ovhcloud_page_cases():
    """What OVHcloud's catalogue page says of a model, read once for the whole catalogue: its kind from its category and
    its price in the unit it is billed in, a price of 0 never taken for a free model, a page that cannot be read leaving
    the models as the API alone gives them. And what a pull request to verify cites of a provider whose page does not
    list a model free: nothing."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    def ids(part):
        return [(item["provider"], item["id"]) for item in part["items"]]

    models = [("clef-sample", "Decision", [("million_input_tokens", 0.04)]),
              ("hear-sample", "Speech To Text", [("audio_duration_seconds", 0.00021911)]),
              ("paint-sample", "Image Generation", [("per_image", 0)]),
              ("say-sample", "Text To Speech", [("million_input_chars", 0)]),
              ("chat-free-sample", "Reasoning LLM", [("million_input_tokens", 0), ("million_output_tokens", 0)]),
              ("chat-paid-sample", "Visual LLM", [("million_input_tokens", 0.6), ("million_output_tokens", 3.6)]),
              ("odd-unit-sample", "Reasoning LLM", [("per_widget", 0)])]
    page = ovhcloud_page(models)
    read = drift.read_ovhcloud_page(page)
    judged("OVHcloud's catalogue page is read for each model's kind, by its category, and its prices, each with its unit",
           first_wrong(
               (read["clef-sample"] == {"usage": "decision", "prices": [("million_input_tokens", 0.04)]}, "read %r" % read),
               (read["hear-sample"]["usage"] == "transcription" and read["paint-sample"]["usage"] == "image"
                and read["say-sample"]["usage"] == "speech", "the kinds: %r" % read),
               (read["chat-free-sample"]["usage"] is None and read["odd-unit-sample"]["usage"] is None,
                "a category of language models says nothing of the kind, which the id gives"),
               (read["chat-paid-sample"]["prices"] == [("million_input_tokens", 0.6), ("million_output_tokens", 3.6)],
                "the prices of a model with two"),
               (len(read) == len(models), "%d models read" % len(read))))
    for label, bad, why in (
            ("a page with no list of models", "<html>nothing here</html>", "no list of models"),
            ("a page whose payload is no JSON",
             "<script>self.__next_f.push([1,%s])</script>" % json.dumps('5:{"models":[{"name": "cut'), "not JSON"),
            ("a page whose models carry no price", ovhcloud_page([(name, "Decision", []) for name, _, _ in models]),
             "no price")):
        try:
            drift.read_ovhcloud_page(bad)
            judged("%s is not one this check reads" % label, "it was read")
        except FetchError as error:
            judged("%s is not one this check reads" % label, None if why in str(error) else "refused for %r" % str(error))

    # The run: what the page says is what makes a model paid, and the API's 0 is never a free tier.
    answers = coverage_answers()
    answers["ovhcloud"]["data"] += [{"id": name, "pricing": {"prompt": "0", "completion": "0"}} for name, _, _ in models]
    answers["ovhcloud_page"] = page
    result, proposals = proposal_run(COVERAGE_TEMPLATE, answers, COVERAGE_KEYS)
    ready, to_verify = proposals["ready"], proposals["to_verify"]
    report = next(each for each in result["providers"] if each["name"] == "ovhcloud")
    findings = {finding["id"]: finding for finding in report["findings"] if finding["kind"] == "new"}
    items = {item["id"]: item for part in (ready, to_verify) for item in part["items"]}
    judged("an OVHcloud model takes the kind its category names, and none is free, whatever the API says of its price",
           first_wrong(
               (report["status"] == "read", "the status is %r: %r" % (report["status"], report.get("error"))),
               ({key: findings[key]["usage"] for key in ("clef-sample", "hear-sample", "paint-sample", "say-sample",
                                                         "chat-free-sample", "odd-unit-sample")}
                == {"clef-sample": "decision", "hear-sample": "transcription", "paint-sample": "image",
                    "say-sample": "speech", "chat-free-sample": "chat", "odd-unit-sample": "chat"},
                "the kinds: %r" % {key: finding["usage"] for key, finding in findings.items()}),
               (not any(finding["free"] for finding in findings.values()), "a model was free"),
               ({key for key, finding in findings.items() if finding["priced"]}
                == {"clef-sample", "hear-sample", "chat-paid-sample"}, "priced: %r" % {
                    key for key, finding in findings.items() if finding["priced"]})))
    judged("a model the page prices is written as a paid one, commented out, whatever its kind and whether or not its router "
           "routes to OVHcloud; one it prices at 0 stays to verify, with its free tier the thing that is missing",
           first_wrong(
               (sorted(ids(ready)) == [("ovhcloud", "chat-paid-sample"), ("ovhcloud", "clef-sample"),
                                       ("ovhcloud", "hear-sample")], "ready: %r" % ids(ready)),
               (all("OVHcloud prices it on its pricing page (www.ovhcloud.com/en/public-cloud/ai-endpoints/catalog/, "
                    "2026-01-01)" == items[key].get("paid") for key in ("clef-sample", "hear-sample", "chat-paid-sample")),
                "the reasons: %r" % {key: items[key].get("paid") for key in items}),
               ("  # - model_name: clef-sample-ovh\n  #   model_info:\n  #     mode: evaluation\n" in ready["text"],
                "the decision model is not written commented out in its mode"),
               ("  # - model_name: hear-sample-ovh\n  #   model_info:\n  #     mode: audio_transcription\n" in ready["text"],
                "the transcription model is not written commented out in its mode"),
               ("clef-sample-ovh" not in ready["text"].split("\nrouter_settings:")[1], "a paid model is in a cascade"),
               (addition_problem(COVERAGE_TEMPLATE, ready["text"], ready["items"]) is None, "the ready file does not read back"),
               (("ovhcloud", "paint-sample") in ids(to_verify) and items["paint-sample"].get("usage") == "image"
                and "      mode: image_generation\n      access_groups: [\"Images\", \"Private-Data\"]\n" in to_verify["text"],
                "the image model is not proposed to verify in its mode and its group: %r" % ids(to_verify)),
               (("ovhcloud", "chat-free-sample") in ids(to_verify) and ("ovhcloud", "odd-unit-sample") in ids(to_verify)
                and ("ovhcloud", "chat-free-sample") not in ids(ready), "a model priced at 0 is not to verify"),
               ("free" in [what for what, _ in findings["chat-free-sample"]["missing"]]
                and "free" in [what for what, _ in findings["paint-sample"]["missing"]],
                "the free tier is not what is missing"),
               (addition_problem(COVERAGE_TEMPLATE, to_verify["text"], to_verify["items"]) is None,
                "the file to verify does not read back")))

    # A page that cannot be read: the API alone is what the run has, and nothing is paid on a guess.
    for label, bad in (("an HTTP error", http_error(503)), ("a page that is not the list", b"<html>moved</html>")):
        answers["ovhcloud_page"] = bad
        result, proposals = proposal_run(COVERAGE_TEMPLATE, answers, COVERAGE_KEYS)
        report = next(each for each in result["providers"] if each["name"] == "ovhcloud")
        findings = {finding["id"]: finding for finding in report["findings"] if finding["kind"] == "new"}
        judged("a catalogue page that is %s is the provider's error, and its models keep the kind their id gives, never paid" % label,
               first_wrong(
                   (report["status"] == "error" and "its catalogue page" in report["error"], "status %r" % report["status"]),
                   (findings["clef-sample"]["usage"] == "chat" and not any(f["priced"] for f in findings.values()),
                    "the page was used: %r" % findings["clef-sample"]),
                   (ids(proposals["ready"]) == [], "ready: %r" % ids(proposals["ready"]))))

    # What a pull request to verify cites. Z AI's pricing page lists no model that the API leaves out of its free rows,
    # and the entry of one the page does not list, written to be verified, must not say the page lists it free.
    answers = coverage_answers()
    answers["zai"]["data"] += [{"id": "glm-9-new"}]
    result, proposals = proposal_run(COVERAGE_TEMPLATE, answers, COVERAGE_KEYS)
    text = proposals["to_verify"]["text"]
    note = text.split("  - model_name: glm-9-new-zai\n")[0].rstrip("\n").split("\n")[-1] if "glm-9-new-zai" in text else ""
    judged("the entry of a model of Z AI that its pricing page does not list free, written to be verified, does not say it is "
           "listed free",
           first_wrong(
               (("zai", "glm-9-new") in ids(proposals["to_verify"]), "to verify: %r" % ids(proposals["to_verify"])),
               (note == "  # Proposed by the drift run on 2026-01-01: its free tier on Z AI is not verified yet.",
                "the comment is %r" % note),
               ("listed free by \"docs.z.ai" not in text, "the page is cited as listing it free")))
    # The kinds the run could not tell: a decision model of Gemini is told by its id, and a decision model is written in the
    # router of its kind whichever provider of those LiteLLM calls it for, a Cloudflare one or not; music is not speech.
    judged("a decision model is told by its id where its provider's catalogue says nothing of it, and a music or sound-effects "
           "model is neither speech nor a chat model, by its id before the type Vercel's page gives it",
           first_wrong(
               (usage_of_id("gemini-decision-1") == "decision", "the id of a Gemini decision model"),
               (drift.vercel_usage("elevenlabs/music-v2.5", "speech") == "music", "music typed as speech"),
               (drift.vercel_usage("elevenlabs/sound-effects-v2", "speech") == "music", "sound effects typed as speech"),
               (drift.vercel_usage("elevenlabs/eleven-v3", "speech") == "speech", "a voice is no more speech"),
               (drift.vercel_usage("vendor/painter", "image") == "image", "an image is no more an image"),
               (drift.slot_refusal("gemini", "decision") is None and drift.slot_refusal("openrouter", "decision") is None
                and drift.slot_refusal("vercel", "decision") is None and drift.slot_refusal("cloudflare", "decision") is None,
                "a provider LiteLLM calls for decisions is refused a slot"),
               (drift.slot_refusal("groq", "decision") is not None, "a provider LiteLLM has no decision route for has a slot"),
               (drift.slot_lines("gemini", "decision", "x") == ["{% if has.Gemini %}", "        - x", "{% endif %}"],
                "the slot of a Gemini decision model is not under its key")))
    # An image model of a provider whose LiteLLM prefix has no image configuration goes through the "openai/" route its
    # provider documents, and one of a provider with no such route is written as a model LiteLLM cannot call.
    built, problem = drift.build_additions(COVERAGE_TEMPLATE, "2026-01-01", "to_verify",
                                           [{"provider": "vercel", "id": "bfl/flux-9", "name": "flux-9-vercel", "usage": "image"}])
    refusing = drift.LiteLLMLookup({("image", "vercel_ai_gateway"): "unsupported", ("image", "openai"): "unknown",
                                    ("image", "cloudflare"): "unsupported"}, "9.9.9")
    judged("a Vercel image model is written as an \"openai/\" entry on Vercel's base, in its mode and group, attributed to Vercel, "
           "and LiteLLM's refusal of Vercel's own prefix does not set it aside; Cloudflare's, which has no such route, does",
           first_wrong(
               (problem is None, "refused: %s" % problem),
               (built is not None and '    model_info:\n      mode: image_generation\n      access_groups: ["Images", "Public-Data-Only"]\n'
                '    litellm_params:\n      model: openai/bfl/flux-9\n      max_retries: 0\n'
                '      api_base: "https://ai-gateway.vercel.sh/v1"\n      litellm_credential_name: "vercel-ai-gateway"\n' in built,
                "the entry: %s" % (built or "").split("flux-9-vercel")[-1][:400]),
               (attribute("openai/bfl/flux-9", "https://ai-gateway.vercel.sh/v1") == ("vercel", "bfl/flux-9"), "the attribution"),
               (drift.addition_model("vercel", "vendor/chat", "chat") == "vercel_ai_gateway/vendor/chat"
                and drift.addition_model("openrouter", "vendor/painter", "image") == "openrouter/vendor/painter",
                "another entry changed its model"),
               (drift.litellm_prefix("vercel", "image") == "openai" and drift.litellm_prefix("vercel") == "vercel_ai_gateway",
                "the prefix the dispatch sees"),
               (refusing.verdict("image", "vercel") is None, "Vercel's image model is set aside by its own prefix's refusal"),
               (refusing.verdict("image", "cloudflare") == "unsupported", "Cloudflare's image model is not refused")))
    # A reranker of a provider LiteLLM's rerank does not route under its own prefix goes through the "cohere/" route on the bare
    # host its provider documents for Cohere's Rerank API, and is a member of the rerank router.
    built, problem = drift.build_additions(COVERAGE_TEMPLATE, "2026-01-01", "to_verify",
                                           [{"provider": "vercel", "id": "voyage/rank-9", "name": "rank-9-vercel", "usage": "rerank"}])
    reranking = drift.LiteLLMLookup({("rerank", "vercel_ai_gateway"): "unsupported", ("rerank", "cohere"): "supported"}, "9.9.9")
    judged("a Vercel reranker is written as a \"cohere/\" entry on Vercel's bare host, in its mode and group, attributed to Vercel, "
           "a member of the rerank router, and LiteLLM's refusal of Vercel's own prefix does not set it aside",
           first_wrong(
               (problem is None, "refused: %s" % problem),
               (built is not None and '    model_info:\n      mode: rerank\n      access_groups: ["Rerank", "Public-Data-Only"]\n'
                '    litellm_params:\n      model: cohere/voyage/rank-9\n'
                '      api_base: "https://ai-gateway.vercel.sh"\n      litellm_credential_name: "vercel-ai-gateway"\n' in built,
                "the entry: %s" % (built or "").split("rank-9-vercel")[-1][:400]),
               (attribute("cohere/voyage/rank-9", "https://ai-gateway.vercel.sh") == ("vercel", "voyage/rank-9"), "the attribution"),
               (drift.addition_model("vercel", "voyage/rank-9", "chat") == "vercel_ai_gateway/voyage/rank-9"
                and drift.addition_model("voyageai", "rerank-9", "rerank") == "voyage/rerank-9",
                "another entry changed its model"),
               (drift.litellm_prefix("vercel", "rerank") == "cohere", "the prefix the dispatch sees"),
               (reranking.verdict("rerank", "vercel") == "supported", "Vercel's reranker is set aside by its own prefix's refusal"),
               (drift.slot_refusal("vercel", "rerank") is None and drift.ROUTER_MEMBER_PROVIDERS["rerank"] == {"vercel"},
                "Vercel is refused a slot of the rerank router")))
    # An entry written as uncallable under a route the run has left would never come back: the run writes, and re-activates,
    # the model of the route it knows today.
    old_route, problem = drift.build_additions(COVERAGE_TEMPLATE, "2025-12-31", "ready", [
        {"provider": "vercel", "id": "voyage/rank-8", "name": "rank-8-vercel", "usage": "rerank",
         "uncallable": "litellm.rerank refuses the vercel_ai_gateway prefix (read 2025-12-31)"}])
    left = (old_route or "").replace("#     model: cohere/voyage/rank-8\n  #     api_base: \"https://ai-gateway.vercel.sh\"\n",
                                     "#     model: vercel_ai_gateway/voyage/rank-8\n", 1)
    judged("an entry written as uncallable under a route the run no longer writes for it is refused, naming the route it writes; "
           "one written under that route is not",
           first_wrong((problem is None and left != old_route, "the case does not build: %s" % problem),
                       (any('"rank-8-vercel" was written as uncallable' in each and '"cohere/voyage/rank-8"' in each
                            for each in drift.read_template(left)[1]), "not refused: %r" % drift.read_template(left)[1]),
                       (not any("rank-8-vercel" in each for each in drift.read_template(old_route or "")[1]),
                        "refused under the route it writes: %r" % drift.read_template(old_route or "")[1])))
    judged("an addition of a provider's decision model is accepted, and the router of its kind has more members than keys",
           first_wrong(
               (drift.ROUTER_PROVIDERS["decision"] == {"cloudflare"}, "the keys that serve the router changed"),
               (drift.ROUTER_MEMBER_PROVIDERS["decision"] == {"gemini", "openrouter", "vercel"}, "the members")))
    # The row of a router in the head table, which gains a term for the first member of each provider it has none for.
    head = "{% set head = {\n  'a': 'x' if has.K else false,\n  'b': 'y',\n  'c': false\n} %}\n"
    done, why = drift.head_extension(head, {"a": [("K", "n1"), ("L", "n2"), ("L", "n3"), ("M", "n4")]})
    judged("the row of a router that ends in false gains one term for each provider it has none for, the first member's, in the "
           "order the slots were written, and keeps its comma",
           first_wrong((why is None and done == head.replace("else false,\n  'b'", "else 'n2' if has.L else 'n4' if has.M else false,\n  'b'"),
                        "the row: %r %r" % (done, why)),
                       (drift.head_extension(head, {"b": [("L", "n")]}) == (head, None), "a row that ends in a model changed"),
                       (drift.head_extension(head, {"a": [("K", "n")]}) == (head, None), "a term the row has was written again"),
                       (drift.head_extension(head, {})[0] == head, "no slot changed the table"),
                       (drift.head_extension("no table here\n", {"a": [("L", "n")]}) == ("no table here\n", None),
                        "a file with no head table was refused"),
                       (drift.head_extension(head, {"zz": [("L", "n")]})[1] == "the head table of the template has no row for zz",
                        "a router with no row was not refused"),
                       (drift.head_extension(head.replace("'b': 'y'", "'b': evil()"), {"a": [("L", "n")]})[1]
                        == "the head table of the template cannot be read, where a row has to be completed for a provider's first member",
                        "a row that cannot be read was not refused")))
    # The real template with the row of "Auto-Decision" cut back to its first term, as it stood before the run routed any other
    # provider there, so that the cases hold whatever the run has added to the router since; the models are made up, never ones
    # a provider lists, which the run would add for real and the case would then find already written.
    real_line = next(line for line in CONFIG.read_text(encoding="utf-8").split("\n") if line.startswith("  'decision':"))
    head_term = re.match(r"^  'decision': '([^']+)' if has\.(\w+) else ", real_line)
    decision_row = "  'decision': '%s' if has.%s else false," % head_term.groups() if head_term else real_line
    real_text = CONFIG.read_text(encoding="utf-8").replace(real_line, decision_row, 1)
    decisions = [{"provider": "vercel", "id": "baseten/bison-9", "name": "bison-9-vercel", "usage": "decision"},
                 {"provider": "openrouter", "id": "vendor/judge-nine:free", "name": "judge-nine-free", "usage": "decision"},
                 {"provider": "vercel", "id": "baseten/elephant-9", "name": "elephant-9-vercel", "usage": "decision"},
                 {"provider": "gemini", "id": "gemini-decision-9", "name": "gemini-decision-9", "usage": "decision",
                  "verified": {"by": "tigerblue77", "on": "2026-01-01"}}]
    built, problem = drift.build_additions(real_text, "2026-01-01", "ready", decisions)
    built_lines = (built or "").split("\n")
    judged("decision models of three providers that are not the router's own key are written under their keys, and its row of the head "
           "table gains a term for the first of each, a model a person kept included",
           first_wrong((head_term is not None and head_term.group(2) not in ("Vercel_AI_Gateway", "OpenRouter", "Gemini"),
                        "the row of the real template no longer opens on another provider's key: the case must follow"),
                       (problem is None, "refused: %s" % problem),
                       (decision_row[:-len("false,")] + "'bison-9-vercel' if has.Vercel_AI_Gateway else "
                        "'judge-nine-free' if has.OpenRouter else 'gemini-decision-9' if has.Gemini else false," in built_lines,
                        "the row: %r" % [line for line in built_lines if line.startswith("  'decision':")]),
                       (built is not None and "{% if has.Vercel_AI_Gateway %}\n        - bison-9-vercel\n{% endif %}\n"
                        "{% if has.OpenRouter %}\n        - judge-nine-free\n{% endif %}\n{% if has.Vercel_AI_Gateway %}\n"
                        "        - elephant-9-vercel\n{% endif %}\n{% if has.Gemini %}\n        - gemini-decision-9\n{% endif %}\n"
                        "{% endfilter %}" in built, "the slots at the tail of the cascade"),
                       (built is not None and head_term is not None and
                        "{%% if has.%s %%}\n        - %s\n" % (head_term.group(2), head_term.group(1)) in built,
                        "the head of the router is not written under its own key in its cascade")))
    # The members the builder adds to a router that no source ranks have no placement, and the generator that every pull
    # request runs must put them at the tail of the free members, which is where the builder wrote them.
    import generate_cascade_order as generator
    held, contract_problems = drift.load_contracts(drift.CONTRACTS)
    scores, scores_problems = drift.parse_scores(drift.SCORES.read_text(encoding="utf-8"))
    try:
        ordered = generator.cascade_orders(built, held, scores)["decision"]
        before = generator.cascade_orders(real_text, held, scores)["decision"]
        refusal = None
    except generator.OrderError as error:
        ordered, before, refusal = [], [], str(error)
    judged("the decision models the builder adds have no placement and are put at the tail of the free members by the generator, "
           "in the order the builder wrote them",
           first_wrong((not contract_problems and not scores_problems and built is not None, "the contracts or the figures cannot be read"),
                       (refusal is None, "refused: %s" % refusal),
                       (ordered[-4:] == ["bison-9-vercel", "judge-nine-free", "elephant-9-vercel", "gemini-decision-9"],
                        "the decision cascade ends with %r" % ordered[-4:]),
                       (ordered[:-4] == before, "the members the template had moved: %r, and before %r" % (ordered[:-4], before))))
    answers = coverage_answers()
    result, proposals = groq_run(extra=("vendor/dev-only-9",))
    text = proposals["to_verify"]["text"]
    judged("the same holds of a model of Groq its Free plan does not list, while a model it lists keeps its citation",
           first_wrong(
               ("listed free by \"console.groq.com" not in text, "the page is cited as listing a model free in the file to verify"),
               ('listed free by "console.groq.com/docs/rate-limits" that day.' in proposals["ready"]["text"],
                "the ready file no more cites the page")))
    return failures


def run_cent_ai_event_cases():
    """Cent AI's model of the day: its catalogue lists it under the drawn model's id with ":free" appended, which
    changes every day, so the run reads it as no model at all; and the commented-out entry of the real template is what
    every new model of Cent AI is modelled on, and recorded as paid from."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    read = drift.read_centai([{"object": "list", "data": [{"id": "hy9-flash"}, {"id": "hy9-flash:free"},
                                                          {"id": "cent-painter-image"}]}])
    judged("Cent AI's list is read whole but for the model of the day",
           first_wrong((read["members"] == {"hy9-flash", "cent-painter-image"}, "members %r" % sorted(read["members"])),
                       ("hy9-flash:free" not in read["usages"], "usages %r" % read["usages"])))

    answers = coverage_answers()
    answers["centai"]["data"] += [{"id": "hy9-new"}, {"id": "hy9-event:free"}]
    result, proposals = proposal_run(COVERAGE_TEMPLATE, answers, COVERAGE_KEYS)
    found = [finding["id"] for report in result["providers"] if report["name"] == "centai"
             for finding in report["findings"]]
    judged("the model of the day is neither found nor proposed, and a model of Cent AI's catalogue still is",
           first_wrong((found == ["hy9-new"], "found %r" % found),
                       (not any(item["id"].endswith(":free") for kind in ("ready", "to_verify")
                                for item in proposals[kind]["items"]), "the model of the day was proposed")))

    lines = CONFIG.read_text(encoding="utf-8").split("\n")
    anchor = drift.addition_anchor(drift.addition_entries(lines), "centai")
    row = drift.free_api_tier_table()["CENT_AI_API_KEY"]
    judged("the template holds a commented-out entry of Cent AI, from which its new models are recorded as paid",
           first_wrong((anchor is not None and anchor["commented"], "anchor %r" % anchor),
                       (anchor is None or drift.paid_reason("centai", anchor) == "%s (%s)" % (row[1], row[2]),
                        "its new models would not be recorded as paid")))
    return failures


def run_nvidia_route_cases():
    """What NVIDIA's list says of a model's routes: a model that lists them and not the chat one is of the usage they say,
    never a chat model proposed for a chat cascade, and one that lists none, or the chat one among them, is what its id
    says."""
    failures = 0

    def judged(purpose, why):
        nonlocal failures
        if why is None:
            print("selftest: ok -- %s" % purpose)
        else:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, why))

    def first_wrong(*checks):
        return next((message for ok, message in checks if not ok), None)

    listing = {"data": [
        {"id": "vendor/nv-talk"},
        {"id": "vendor/nv-both", "supported_endpoints": ["/v1/chat/completions", "/v1/decisions"]},
        {"id": "vendor/nv-decide", "supported_endpoints": ["/v1/decisions", "/v1/systemone"]},
        {"id": "vendor/nv-one-route", "supported_endpoints": ["/v1/systemone"]},
        {"id": "vendor/nv-odd", "supported_endpoints": ["/v1/elsewhere"]},
        {"id": "vendor/nv-none", "supported_endpoints": []},
        {"id": "vendor/nv-text", "supported_endpoints": "/v1/decisions"},
        {"id": "vendor/nv-embed-11"}]}
    read = drift.read_nvidia([listing])
    judged("NVIDIA's list makes a model that lists its routes and not the chat one of the usage they say, and leaves "
           "every other model to its id",
           first_wrong(
               (read["usages"] == {"vendor/nv-talk": "chat", "vendor/nv-both": "chat", "vendor/nv-decide": "decision",
                                   "vendor/nv-one-route": "decision", "vendor/nv-odd": "unclassified",
                                   "vendor/nv-none": "chat", "vendor/nv-text": "chat", "vendor/nv-embed-11": "embeddings"},
                "read %r" % read["usages"]),
               (read["members"] == {each["id"] for each in listing["data"]}, "members %r" % sorted(read["members"]))))

    # The run: the decision model is found as one, and no chat entry is written for it.
    answers = coverage_answers()
    answers["nvidia"]["data"] += [{"id": "vendor/nv-decide-12", "supported_endpoints": ["/v1/decisions", "/v1/systemone"]},
                                  {"id": "vendor/ai-synthetic-video-detector-12"}]
    result, proposals = proposal_run(COVERAGE_TEMPLATE, answers, COVERAGE_KEYS)
    findings = [finding for report in result["providers"] if report["name"] == "nvidia"
                for finding in report["findings"] if finding["id"] == "vendor/nv-decide-12"]
    items = [item for part in (proposals["ready"], proposals["to_verify"]) for item in part["items"]
             if item["id"] == "vendor/nv-decide-12"]
    judged("a decision model of NVIDIA is found with its usage, and is never proposed as a chat model",
           first_wrong(
               (len(findings) == 1 and findings[0]["kind"] == "new" and findings[0].get("usage") == "decision",
                "found %r" % findings),
               (all(item.get("usage") == "decision" for item in items), "proposed as %r" % items)))
    detector = [finding for report in result["providers"] if report["name"] == "nvidia"
                for finding in report["findings"] if finding["id"] == "vendor/ai-synthetic-video-detector-12"]
    judged("a video detector of NVIDIA, which lists no route, is a line saying what it is and never an entry",
           first_wrong(
               (len(detector) == 1 and detector[0].get("usage") == "media-detector", "found %r" % detector),
               ("une vidéo, une image ou un son" in (detector[0].get("unproposed") or "") if detector else False,
                "the reason: %r" % (detector[0].get("unproposed") if detector else None)),
               (not any(item["id"] == "vendor/ai-synthetic-video-detector-12"
                        for part in (proposals["ready"], proposals["to_verify"]) for item in part["items"]),
                "the detector is proposed")))
    return failures


PARTS = 4

# What a part runs is a list of units, each a group of the table above or a deletion from the real
# model list, in the order their results are printed. The list is a function of the part alone; how its
# units are shared between the processes of a pool is not, and does not need to be: each is run once, and
# the results are read back in the order of the list.
# "weight" is what a unit costs next to the others, which only decides which start first.
Unit = collections.namedtuple("Unit", "name run weight", defaults=(0,))
units_of_the_run = []


def units_of_a_part(part):
    """The units of one part, or of all of them where "part" is None: the groups of the table, then the
    deletions real_parts deals to it, the CRLF ones being the first scenarios of the file read with
    them. A unit runs in a process of its own pool, so it holds no state another needs."""
    units = []
    for group in (GROUPS_OF_THE_PARTS[part - 1] if part else [group for each in GROUPS_OF_THE_PARTS
                                                               for group in each]):
        units.append(Unit(group.__name__, lambda group=group: (leave_real_list_session(), group())[1], 10**6))
    for ending, bound in (("\n", None), ("\r\n", REAL_CRLF_CASES)):
        text, layout, problems = real_text_and_layout(ending)
        if layout is None:
            units.append(Unit("the real model list", lambda problems=problems: print(
                "selftest: FAILED (the real model list) -- it cannot be read: %s" % problems) or 1))
            continue
        scenarios = real_scenarios(layout)
        numbers = real_parts(range(len(scenarios)))[part - 1] if part else range(len(scenarios))
        for number in numbers if bound is None else [each for each in numbers if each < bound]:
            units.append(Unit("deletion %d%s" % (number, " with CRLF line endings" if bound else ""),
                              lambda ending=ending, number=number: run_real_list_deletion(ending, number),
                              len(scenarios[number])))
    return units


def run_unit(number):
    """Unit "number" of units_of_the_run, with what it printed kept to be printed in order."""
    unit = units_of_the_run[number]
    printed = io.StringIO()
    try:
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            failures = unit.run()
    except Exception:  # a crash is a failure of the unit, named, and not of the whole pool
        failures = 1
        printed.write("selftest: FAILED (%s) -- it crashed:\n%s" % (unit.name, traceback.format_exc()))
    return number, failures, printed.getvalue()


def run_units(units, workers):
    """Run the units across "workers" processes, and print what each printed in the order of the list.
    The heaviest start first, so that the last to finish is not one of them, and each is run once.
    Returns the failures of each unit, by its place in the list; a unit whose result never came back
    has one."""
    global units_of_the_run
    earlier, units_of_the_run = units_of_the_run, units
    failures = {}
    workers = max(1, min(workers, len(units)))
    died = False
    if workers == 1:
        pool = None
        results = (run_unit(number) for number in range(len(units)))
    else:
        # The processes are forked from this one, which holds the module and the list of units and
        # nothing else: every file the cases read, they read for themselves.
        pool = concurrent.futures.ProcessPoolExecutor(
            max_workers=workers, mp_context=multiprocessing.get_context("fork"))
        futures = {}
        for number in sorted(range(len(units)), key=lambda number: -units[number].weight):
            futures[number] = pool.submit(run_unit, number)
        results = (futures[number] for number in range(len(units)))
    try:
        for each in results:
            try:
                number, failed, printed = each if pool is None else each.result()
            except concurrent.futures.process.BrokenProcessPool:
                if not died:
                    died = True
                    print("selftest: FAILED (the pool) -- a process died, as one does that ran out of "
                          "memory")
                continue
            failures[number] = failed
            sys.stdout.write(printed)
    finally:
        if pool is not None:
            pool.shutdown(wait=True, cancel_futures=True)
        units_of_the_run = earlier
    for number in sorted(set(range(len(units))) - set(failures)):
        failures[number] = 1
        print("selftest: FAILED (%s) -- it did not run" % units[number].name)
    return failures


def run_pool_cases():
    """The units run across a pool as they do in one process: each result in the order of the list, a
    unit that fails or raises named and counted, and a process that dies reported rather than waited for."""
    failures = 0
    out = io.StringIO()
    for workers in (1, 3):
        units = [Unit("quiet", lambda: 0), Unit("loud", lambda: print("said") or 0),
                 Unit("wrong", lambda: print("refused") or 1), Unit("raising", lambda: 1 / 0),
                 Unit("last", lambda: print("the last") or 0)]
        with contextlib.redirect_stdout(out):
            failed = run_units(units, workers)
        seen = out.getvalue()
        out.seek(0)
        out.truncate()
        if (failed != {0: 0, 1: 0, 2: 1, 3: 1, 4: 0} or seen.index("said") > seen.index("refused")
                or seen.index("refused") > seen.index("raising") or "ZeroDivisionError" not in seen
                or seen.index("raising") > seen.index("the last")):
            failures += 1
            print("selftest: FAILED (the pool, %d process(es)) -- %r, %r" % (workers, failed, seen))
        else:
            print("selftest: ok -- %d process(es) give each unit's result in the order of the list" % workers)
    with contextlib.redirect_stdout(out):
        failed = run_units([Unit("quiet", lambda: 0), Unit("dying", lambda: os._exit(1))], 2)
    if not failed.get(1) or "the pool" not in out.getvalue() and "did not run" not in out.getvalue():
        failures += 1
        print("selftest: FAILED (the pool) -- a process that dies is not reported: %r" % failed)
    else:
        print("selftest: ok -- a process that dies is reported, and not waited for")
    return failures


# The groups of cases, each in the part that runs it: the real model list is dealt out between the parts
# by real_parts, and what is listed here is the rest. A group listed in no part is a group nobody runs,
# which run_selftest_cases refuses.
#
# What each costs, measured as the CPU seconds one process spends on it, on a shared machine, so that only
# the ratios mean anything:
#
#   a deletion from the real model list    3.5 to 8 whatever it deletes, about 4 for the largest; real_parts
#                                          deals them out one in turn, which gives each part about 900
#   run_specialised_usage_cases            23
#   run_head_cases                         9
#   run_router_settings_cases              4
#   run_coverage_cases,
#   run_apply_cases                        about 3.5 each
#   run_contract_cases,
#   run_ovhcloud_page_cases,
#   run_canned_catalogue_cases             about 2.5 each
#   each of the others                     1.4 or less, about 15 in all
#
# The groups of a part come to between 7 and 38, a few hundredths of its deletions at most, so they do not
# decide how long a part takes, and their order within a part does not matter: they all start before the
# deletions. A new group goes to the part whose groups weigh least once its own cost is counted, and one
# that costs as much as a few deletions gets its line here.
GROUPS_OF_THE_PARTS = (
    (
        run_paid_provider_cases,
        run_coverage_cases,
        run_online_apply_cases,
        run_vercel_page_cases,
        run_incomplete_catalogue_cases,
        run_proposal_cases,
        run_usage_cases,
        run_cloudflare_cases,
        run_template_cases,
        run_hardening_cases,
        run_eci_cases,
        run_proposal_command_line_cases,
        run_bounded_key_set_cases,
        run_covering_key_set_cases,
        run_command_line_cases,
        run_sheet_rewrite_cases,
        run_sheet_cases,
        run_addition_companion_cases,
    ),
    (
        run_apply_cases,
        run_blank_line_cases,
        run_comment_only_block_cases,
        run_free_page_cases,
        run_litellm_route_cases,
        run_provider_route_cases,
        run_ovhcloud_page_cases,
    ),
    (
        run_contract_cases,
        run_review_cases,
        run_lone_deletion_cases,
        run_canned_catalogue_cases,
        run_epoch_cases,
        run_deprecation_cases,
        run_confirmation_cases,
        run_keyset_cases,
        run_router_settings_cases,
        run_verify_cases,
        run_carried_cases,
        run_safety_net_case,
        run_verify_together_cases,
        run_ranking_cases,
        run_pool_cases,
        run_jinja_net_cases,
        run_pricing_page_cases,
        run_lookup_cases,
        run_anthropic_cases,
        run_specialised_usage_cases,
        run_nvidia_route_cases,
        run_cent_ai_event_cases,
    ),
    (
        run_head_cases,
        run_catalog_scores_cases,
        run_cascade_order_cases,
        run_relink_cases,
    ),
)


def run_selftest_cases(part=None, workers=None):
    """Every case, or the cases of one part, run side by side in the four jobs of the CI, each across
    "workers" processes. Whichever is run, the parts are first held to being a partition of the cases."""
    workers = workers or os.cpu_count() or 1
    everything = [group for each in GROUPS_OF_THE_PARTS for group in each]
    failures = run_real_list_partition_case()
    if len(everything) != len(set(everything)):
        failures += 1
        print("selftest: FAILED (the parts of the cases) -- a group is in two of them or twice in one")
    forgotten = sorted(name for name, value in globals().items()
                       if re.fullmatch(r"run_\w+_cases?", name) and callable(value)
                       and value not in everything and name not in ("run_selftest_cases",
                                                                    "run_real_list_partition_case"))
    if forgotten:
        failures += 1
        print("selftest: FAILED (the parts of the cases) -- %s in no part, so never run"
              % ", ".join(forgotten))
    units = units_of_a_part(part)
    deletions = [unit for unit in units if unit.name.startswith("deletion") and "CRLF" not in unit.name]
    print("selftest: %s -- %d groups of cases and %d deletions from the real model list, on %d process(es)"
          % ("part %d of %d" % (part, PARTS) if part else "every case",
             len(units) - len([unit for unit in units if unit.name.startswith("deletion")]),
             len(deletions), max(1, min(workers, len(units)))))
    failed = run_units(units, workers)
    if not any(failed[number] for number, unit in enumerate(units) if unit.name.startswith("deletion")):
        print("selftest: ok -- %d deletions from the real model list leave what they should" % len(deletions))
    return 1 if failures or any(failed.values()) else 0


def parse_arguments(arguments):
    """The part and the number of processes asked for: "--part 1" to "--part 4" for one part, none for
    every case; "--workers N" for N processes, the number of cores by default and 1 for no pool at all."""
    parser = argparse.ArgumentParser(description="The verification cases of check_LiteLLM_model_drift.py.")
    parser.add_argument("--part", type=int, choices=range(1, PARTS + 1),
                        help="run one part of the cases only, as one job of the CI does")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1,
                        help="processes to run the cases across (default: the cores of the machine; "
                             "1 runs them in this process, which is what to debug with)")
    given = parser.parse_args(arguments)
    if given.workers < 1:
        parser.error("--workers must be at least 1")
    return given.part, given.workers


if __name__ == "__main__":
    sys.exit(run_selftest(*parse_arguments(sys.argv[1:])))
