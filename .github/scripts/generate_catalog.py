#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
# SPDX-License-Identifier: AGPL-3.0-only

"""Write "docs/CATALOG.md", the overview of everything the LiteLLM gateway serves, and refuse a stale copy.

WHY THIS SCRIPT EXISTS
----------------------
What the gateway serves is spread over three places: the model list and the cascades in
"templates/LiteLLM_config.yaml.j2", the access groups that "check_compose_template.py" holds each entry to, and the
router contracts in ".github/LiteLLM_router_contracts.yaml". A person who wants the picture, which groups exist,
which routers there are and what is in them, which provider holds which entries, has to read all three. An
overview written by hand is true on the day it is written and false the day after a model is added, which is what
"docs/ROUTING.md" accepts for the reasons it gives. This one is generated, so that it cannot drift: the CI refuses a copy
that is not what the sources produce.

WHAT IT WRITES
--------------
The template, rendered the way "check_LiteLLM_model_drift.py" renders it (every provider key given, by Jinja2 alone),
the contracts file, read with the same loader, and the figures file "docs/catalog_scores.json" (below), in four
sections:

1. The access groups and the LiteLLM types: the table "check_compose_template.py" reads ("LITELLM_ACCESS_GROUPS" and
   "LITELLM_KEPT_APART_GROUPS"), and any other group found on an entry, which is a group in addition to the one of
   its type, one row for each type group it sits on.
2. The routers: each one's order, its head, "model_group_alias", which the template renders out of its cascade so that
   LiteLLM does not call it twice when it fails, then its cascade, "router_settings.fallbacks", in order;
   its purpose, the first sentence of the comment that opens its cascade in the template, cut at its first colon; the ranking, the last
   resort members, the quota it shares and what it requires, from the contracts; the entry that picks a router by
   the complexity of the request, and the fallbacks of entries called by name.
3. The providers: a badge in the colour of the provider's logo (GitHub strips colour from Markdown, so the colour is
   in a picture of the badge service, once in the table and once at the head of the provider's section, and never
   on a row of a model, where hundreds of pictures would slow the page), the key variable (or none) and the routers
   it appears in. Its free limits are in "docs/ROUTING.md", whose table is linked and not copied; "--check" holds its
   heading to be there.
4. The models: one row per entry of the model list with its provider, type, groups, routers, the level of
   reasoning (the static "reasoning_effort" of the template, else the level the contracts say the provider calls it
   at), the context window, the longest answer and the "rpm", "tpm" and "rpd" the template sets, and then the scores
   of each entry, with the record of Artificial Analysis and the model of Epoch AI the contracts map it to.

THE FIGURES FILE
----------------
The CI cannot read Artificial Analysis or Epoch AI, so the figures of the scores live in "docs/catalog_scores.json":
the day each source was read, and for each entry the figures it gave, the intelligence index and the time to the
first answer token of the record the entry is mapped to, at the level it is called at, the capabilities index of its
model and its code position. The daily drift run, which reads both sources online, rewrites the file and
regenerates the catalogue in every pull request it opens. This script reads the file, and "--check" holds it to its
shape ("check_LiteLLM_model_drift.py", "scores_problems"): nothing but numbers, each within the bounds no real
figure leaves, for the entries that are in the template, with days that are days, written the one way the drift run
writes it. A figure outside that is a refusal, not a rendering: what a reader of those sites could be made to put in
the file is a wrong figure and nothing else, which can reorder the members of a cascade ("generate_cascade_order.py"
computes the order from it) and never adds, removes or changes an entry.

THE FREE CAPACITY
-----------------
The free quota of each provider is data in ".github/LiteLLM_free_quotas.yaml", taken from the providers' own pages with the
day each was read; its header says how to keep it. The first section of the catalogue, "Capacité gratuite", adds it up
against the rendered template: the totals a day, a week (seven days) and a month (thirty), a bar chart of the maximum of requests a
day of each provider, and a row for each with its badge, its page and its day, under one dated line. A counter of an account
or of an address counts once, and a counter of a model once for each model the template routes, with the figure of that
model where the file gives one. A limit per minute or per hour counts as if the stack ran round the clock (1 440 minutes, 24
hours), and where a counter has several the smallest holds. Every figure is a maximum ("jusqu'à") and says how much of it
is guaranteed (a quantity known with good certainty barring a change by the provider, not a commitment) and why the rest
is variable: any limit the provider states for the account is guaranteed, a rate brought back to 24 hours included, and
the file says "variable" only where its source says the figure may not be ours; of a token rate that the requests per day
of the same model keep from being reached, only those requests times the model's context window are guaranteed. A monthly quota is shown as it is, a model with no figure is
listed, and Cloudflare's neurons are told in tokens at the dearest input price of a routed model the pricing page gives,
which makes the figure a floor. The date of the line is the newest day a page was read, never the day of the run.
"--check" holds the file to its shape, the catalogue to what it gives, and the README and "docs/PROVIDERS.md" to a link
to the section, since neither carries a number of its own. Being part of the catalogue, it is rewritten by the plain run,
so the drift workflow's deletions regenerate it with the rest.

THE HISTORY AND ITS CHARTS
--------------------------
Under each table, a folded "Évolution" shows its measures day by day: how many rows it has, the free capacity a day as a
maximum and its guaranteed part, and for each router its members and, where a figure ranks it, the figure of its best
member and the median of those a source measures. They are read in "docs/catalog_history.json", a point per day on which
a measure changed: the plain run, the one that writes the catalogue in "docs/", measures the sources ("metrics") and adds
the point of the day, or rewrites the newest one when the day is the same, and leaves the file alone when the newest
point already says the same. A day with no point keeps the value of the one before. The charts are Mermaid line charts
of every day from the first point to the newest, starting where every line of a chart has a value; the history before
this script wrote it was measured once, with this code, on the last commit of each day of main.

"--check" stays independent of the day it runs: it holds the history to its shape and its newest point to what the
sources measure, which keeps a history written by anyone true of the day it lands, and the catalogue to what the sources
and the history produce. The days before the newest no source can tell again: the gate that merges the drift pull
requests reads the history whole on main and on the head and lets the newest point alone change, or one day be added
after it ("historyProblem" in ".github/scripts/steps/drift_guards.js"). A catalogue written elsewhere than "docs/" is a
proposal's, so "--output" asks for "--history-output", and "--history" says which history it starts from.

THE LADDER
----------
"docs/ladder.html" draws every entry of conversation on one ruler, the intelligence index of Artificial Analysis, the free
entries on the left and the paid ones on the right, beside the models of the creators of "REFERENCE_CREATORS" (in
"check_LiteLLM_model_drift.py") that the gateway does not route, with the thresholds of the routers whose threshold is on that
index. The page is written by hand and served by GitHub Pages from "docs/" ("docs/.nojekyll" keeps Jekyll off the Markdown
of that folder); what it draws is "docs/ladder.json", which this script writes beside the catalogue, from the same sources,
one line a point, so that every commit that regenerates the catalogue regenerates it too, the drift run's included. An
entry stands where the figure that orders its cascade puts it, else on its measured index, else on its capabilities index
converted by the calibration of the contracts ("fallback_index"), said estimated; a reference model on its measured index,
else on the converted capabilities index of the same model, and a capabilities index below the calibration places nothing.
A record the gateway already serves, through the slug or the model a mapping names, is drawn once, as the entry. An entry
also carries who made its model ("entry_creators": the creator its records name, else the vendor its model id names, else
its provider), its context window, and, on the free side, the tokens a day its free counter gives it, by the rules of the
capacity section ("entry_quota"); the cascade of each router is one line, the head first, which the page reads the ranks
from, so that an entry put into a cascade changes that line and no point's. "--check"
holds the data file to what the sources give and the page to building its elements and setting text, never writing HTML or
code from a string ("ladder_page_problems"), since a figures file a drift pull request merges unread is what the page shows.
A proposal's catalogue asks for "--ladder-output" too.

WHAT IT DELIBERATELY DOES NOT WRITE
-----------------------------------
No figure no source holds: a dash. No offer prose of its own, since "docs/ROUTING.md" keeps the free limits of the
providers with the page read and its day; the only figures it adds are the sums of the free quotas file and the measures
of its history. Nothing is dated by the day it was generated, so that the same sources give the same bytes on any day:
the only days in the file are those of the figures file and those of the history.

A row is one fact about one thing and no count, no total and no number of rank is written, so that an entry that goes
takes its rows and nothing else of the file changes; the order of a cascade is the order of its rows, and "docs/ROUTING.md"
keeps the ranks. Nothing relies on that any more, since the gate that merges the deletion pull request lets the catalogue
change by whatever lines and trusts the check below instead, but a deletion that only removes lines is a diff a person
reads in a minute.

WHY THE CHECK COMPARES BYTES
----------------------------
"--check" regenerates the file in memory and compares it with the committed one, and refuses any difference, a
hand edit included: a copy that is edited by hand is a copy a regeneration silently reverts. A change to the template,
to the contracts file or to the figures file therefore regenerates the catalogue in the same commit, and so do the pull
requests of the drift workflow: its job that reads the providers' catalogues runs this script, with a template, a
figures file, a history and an output file of its own, on the template it edited and on each one it proposes, and the
job that writes commits them together. That is also what lets the deletion pull request merge by itself with a catalogue,
a figures file and a history that were rewritten: the check proves the first is what the others produce.

Its verification cases are Python literals rather than fixture files, for the reason CLAUDE.md gives: a fixture on
disk is reachable by "ansible-lint --fix". Run it from the repository root:

    python3 .github/scripts/generate_catalog.py              # writes docs/CATALOG.md, docs/ladder.json and the point of the day
    python3 .github/scripts/generate_catalog.py --check      # exits 1 when the committed file is stale
    python3 .github/scripts/generate_catalog.py --selftest
    python3 .github/scripts/generate_catalog.py --template FILE --scores FILE --contracts FILE --history FILE
                                                --output FILE --history-output FILE --ladder-output FILE
                                                # others than the repository's
"""

import collections
import copy
import datetime
import difflib
import json
import math
import os
import re
import statistics
import sys
import urllib.parse
from pathlib import Path

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_compose_template as compose  # noqa: E402  (the table that maps a type to its group)
import check_LiteLLM_model_drift as drift  # noqa: E402  (the one place that knows how to render the template)
import generate_cascade_order as cascade_order  # noqa: E402  (the figure that placed each member of a cascade)

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = drift.CONFIG
CONTRACTS = drift.CONTRACTS
CATALOG = ROOT / "docs" / "CATALOG.md"
COMMAND = "python3 .github/scripts/generate_catalog.py"

TITLE = "Catalogue de la passerelle LiteLLM"
# The way to the other documents, the same line as at the head of each of them, this document in bold.
NAVIGATION = ("[README](../README.md) · [Services](SERVICES.md) · [Variables](VARIABLES.md) · [Passerelle](GATEWAY.md) · "
              "[Routage](ROUTING.md) · [Fournisseurs](PROVIDERS.md) · **Catalogue** · [Veille](DRIFT.md) · "
              "[LibreChat](LIBRECHAT.md) · [Open WebUI](OPEN_WEBUI.md) · [Claude Code](CLAUDE_CODE.md) · [Exploitation](OPERATIONS.md)")
SECTION_GROUPS = "Les groupes d'accès et les types de LiteLLM"
SECTION_ROUTERS = "Les routeurs"
SECTION_UNFIGURED = "Niveaux fixés sans délai mesuré"
UNFIGURED_LINK = "CATALOG.md#%s" % "niveaux-fixés-sans-délai-mesuré"
SECTION_PROVIDERS = "Les fournisseurs"
SECTION_MODELS = "Les modèles"
NAMED_FALLBACKS = "Les entrées qui ont un repli"
SCORES_TITLE = "Les scores d'Artificial Analysis, d'Epoch AI et de LMArena"
# Where the free limits of every provider are written once, with the page read and its day: the catalogue links to
# it and keeps no copy. "--check" holds the heading to be there, so that the link cannot die unseen.
LIMITS_FILE = "docs/ROUTING.md"
LIMITS_NAME = "ROUTING.md"
LIMITS_HEADING = "Les limites gratuites des fournisseurs"
LIMITS_LINK = "%s#%s" % (LIMITS_NAME, "les-limites-gratuites-des-fournisseurs")
SCORES = drift.SCORES
NO_VALUE = "—"
# What an entry that calls no provider is shown as: the entry that picks a router.
GATEWAY = "LiteLLM"
# The narrow no-break space French groups digits with, which keeps a figure on one line.
THOUSANDS = "\u202f"

# The colour of each provider's badge, in the providers table and at the head of its section: the main colour of the
# fill of its official logo, read on 2026-11-24 from the file named after it. Where the logo is a raster file, the
# colour is the dominant pixel of the file, which says so. A provider whose logo has no main colour, and one this
# table does not know, is given the neutral grey: a badge that is grey says "no colour was found", not a colour.
NEUTRAL = "808080"
PROVIDER_COLOURS = {
    # The base stop of the gradient of the sparkle, "stop-color", in
    # www.gstatic.com/lamda/images/gemini_sparkle_aurora_33f86dc0c0257da337c63.svg, the logo gemini.google.com serves.
    "Gemini": "3186FF",
    # The widest of the five bands of the logo, "fill" of the rectangle that is 118 wide, in mistral.ai/favicon.svg.
    "Mistral": "FA500F",
    # The fill of the square behind the bolt, in groq.com/favicon.svg.
    "Groq": "F43E01",
    # The fill of the "Grape" glyph, the colourway of the primary lockup of the brand page, in
    # openrouter.ai/brand/logos/transparent/glyph/svg/glyph-grape.svg.
    "OpenRouter": "7624F4",
    # The fill of the whale, in api-docs.deepseek.com/img/favicon.svg.
    "DeepSeek": "4D6BFE",
    # The fill of the large cloud, ".st2", in www.cloudflare.com/img/logo-web-badges/cf-logo-on-white-bg.svg.
    "Cloudflare": "F48220",
    # No colour: the logo, z-cdn.chatglm.cn/z-ai/static/logo.svg, is an illustration of many greys and blues with no
    # fill that is the main one.
    "Zai": NEUTRAL,
    # The dominant pixel of the favicon, www.requesty.ai/icon.png: the site serves no SVG of its logo.
    "Requesty": "1677FF",
    # The fill of the eye, in the logo drawn inline on www.nvidia.com/en-us/about-nvidia/legal-info/logo-brand-usage/.
    "NVIDIA": "76B900",
    # The fill of the coin, in cent-ai.dev/favicon.svg.
    "Cent_AI": "FBBF24",
    # The dominant pixel of the logo, aionlabs.ai/static/images/logos/aion-logo.f40cfec9b77a.png, a dark navy: the site
    # serves only a one-colour black mask as an SVG.
    "Aion_Labs": "061929",
    # The dominant pixel of the favicon, vercel.com/favicon.ico, the black of the square behind the white triangle:
    # the site serves no SVG of its logo at an address of its own.
    "Vercel_AI_Gateway": "000000",
    # The fill of the mark, in platform.claude.com/favicon.svg, the favicon of the console where the key is made.
    "Anthropic": "D97757",
    # The fill of the V, in www.voyageai.com/icon.svg.
    "Voyage_AI": "012E33",
    # No colour: the logo, axforge.ai/assets/favicon.svg, is a glass cube of pale blues and white bands with no fill
    # that is the main one.
    "AxForge": NEUTRAL,
    # The fill of the square behind the mark, in the favicon of synap402.com, a near-black.
    "Synap": "050608",
    # The mark, which the favicon of bazaarlink.ai draws in the default fill, black, over a pale grey square.
    "BazaarLink": "000000",
    # The dominant colour of the favicon, meganova.ai/favicon.ico: the site serves no SVG of its logo.
    "MegaNova": "4D5EF6",
    # The dominant colour of the favicon, opentyphoon.ai/images/favicon.ico: the site serves no SVG of its logo.
    "Typhoon": "726BDF",
    # The mark, which the pinned-tab icon of moondream.ai, safari-pinned-tab.svg, draws in black.
    "Moondream": "000000",
    # The most frequent saturated colour of the favicon of sea-lion.ai, purple_sealion-64x64-1.png: the site serves no SVG of its logo.
    "SEA_LION": "00004A",
    # The mark of the favicon of inpherio.co.uk.
    "Inpherio": "FFC24B",
    # The fill of the square behind the mark, in kilo.ai/favicon/favicon.svg.
    "Kilo": "FFDD00",
    # The fill of the mark, "cls-1", in www.ovhcloud.com/icon.svg.
    "OVHcloud": "000E9C",
    # The first stop of the gradient of the square, in public/favicon.svg of the project's repository,
    # raw.githubusercontent.com/diegosouzapw/OmniRoute/main/public/favicon.svg.
    "OmniRoute": "E54D5E",
}

# The header of the generated file. REUSE reads this script too and would take the lines below for its own licence
# expression, which the "\n" that ends one makes invalid, so they sit between the markers it provides.
# REUSE-IgnoreStart
SPDX_HEADER = (
    "<!--\n"
    "SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors\n"
    "SPDX-License-Identifier: AGPL-3.0-only\n"
    "-->\n"
)
# REUSE-IgnoreEnd

# What each "model_info.mode" is for. A mode this table does not know is shown with no usage rather than refused,
# so that LiteLLM growing a mode never stops a deletion that has nothing to do with it.
MODE_USAGES = {
    None: "Texte : conversation et complétion",
    "audio_transcription": "Transcription de la parole (`/audio/transcriptions`)",
    "audio_speech": "Synthèse vocale (`/audio/speech`)",
    "embedding": "Vecteurs d'un texte (`/embeddings`)",
    "evaluation": "Décisions typées",
    "extraction": "Extraction typée",
    "image_generation": "Génération d'images (`/images/generations`)",
    "image_edit": "Édition d'images (`/images/edits`)",
    "video_generation": "Génération de vidéos (`/videos`)",
    "rerank": "Reclassement de documents (`/rerank`)",
    "moderation": "Modération de contenu (`/moderations`)",
    "ocr": "Lecture du texte d'une image ou d'un PDF (`/ocr`)",
}
# How the contracts name what a router is ranked on, and what it requires of a member.
CRITERIA = {
    "intelligence": "indice d'intelligence",
    "code_quality": "position dans les benchmarks de code",
}
REQUIREMENTS = {"tools": "les appels d'outils"}

HEADING = re.compile(r"^\s*#\s*\d+\.\s+(?P<name>[A-Z][A-Z-]*)\s+--\s+(?P<text>.*?)\s*$")
CONTINUATION = re.compile(r"^\s*#\s+(?P<text>\S.*?)\s*$")
SENTENCE_END = re.compile(r"\.(?:\s|$)")


# ------------------------------------------------------------------------------------------------
# What the sources say
# ------------------------------------------------------------------------------------------------

def purposes(template_text):
    """{router short id: first sentence of the comment that opens its cascade}, read off the raw template: "# 1.
    PRO -- pure reasoning, multi-step logic, architecture." gives "pro". The comment is in English, as the template
    is, and is quoted as written."""
    lines = template_text.splitlines()
    found = {}
    for number, line in enumerate(lines):
        heading = HEADING.match(line)
        if not heading:
            continue
        text = heading.group("text")
        following = number + 1
        while (not SENTENCE_END.search(text) and following < len(lines) and not HEADING.match(lines[following])
               and CONTINUATION.match(lines[following])):
            text += " " + CONTINUATION.match(lines[following]).group("text")
            following += 1
        # Cut at the first colon too: what follows it explains the purpose and does not fit a table cell.
        sentence = SENTENCE_END.split(text, 1)[0].split(": ", 1)[0].strip()
        if sentence:
            found[heading.group("name").lower()] = sentence[0].upper() + sentence[1:]
    return found


def provider_of(entry):
    """The provider of an entry of the model list: the name of its key in the role ("Gemini", "Cent_AI"), the name of
    a keyless gateway ("Kilo", "OVHcloud", "OmniRoute"), or None for the entry that calls no provider."""
    parameters = entry.get("litellm_params") if isinstance(entry.get("litellm_params"), dict) else {}
    key, base = parameters.get("api_key"), parameters.get("api_base")
    if isinstance(key, str) and key.startswith("os.environ/"):
        variable = key[len("os.environ/"):]
        for name, environment in compose.LITELLM_PROVIDERS.items():
            if environment == variable:
                return name
        return variable
    if isinstance(base, str):
        for name, address in compose.LITELLM_KEYLESS_BASES.items():
            if base.startswith(address):
                return name
        if drift.OMNIROUTE_BASE.match(base):
            return "OmniRoute"
    return None


# The names a provider is not shown under by its key: its badge reads the whole name, so that nothing has to be written
# beside the badge.
PROVIDER_DISPLAY_NAMES = {
    "Gemini": "Google Gemini",
    "Cloudflare": "Cloudflare Workers AI",
    "Kilo": "Kilo Gateway",
    "OVHcloud": "OVHcloud AI Endpoints",
    "Zai": "Z AI",
    "SEA_LION": "SEA-LION",
}


def provider_label(name):
    return GATEWAY if name is None else PROVIDER_DISPLAY_NAMES.get(name, name.replace("_", " "))


def key_variable(name):
    return "Artificial_Intelligence_LiteLLM_%s_API_key" % name if name in compose.LITELLM_PROVIDERS else None


def mode_of(entry):
    info = entry.get("model_info") if isinstance(entry.get("model_info"), dict) else {}
    return info.get("mode")


def groups_of(entry):
    info = entry.get("model_info") if isinstance(entry.get("model_info"), dict) else {}
    groups = info.get("access_groups")
    return [group for group in groups if isinstance(group, str)] if isinstance(groups, list) else []


def type_group_of(entry):
    """The group of the entry's type, which is the one "check_compose_template.py" holds it to."""
    parameters = entry.get("litellm_params") if isinstance(entry.get("litellm_params"), dict) else {}
    return compose.litellm_access_group(mode_of(entry), parameters.get("api_key"))


def level_of(entry, contract_entry):
    """What the entry is called at: the static level the template sets, else the one the contracts say the provider
    calls it at, else nothing."""
    parameters = entry.get("litellm_params") if isinstance(entry.get("litellm_params"), dict) else {}
    static = parameters.get("reasoning_effort")
    if isinstance(static, str):
        return "`%s`" % static
    level = contract_entry.get("level") if isinstance(contract_entry, dict) else None
    if isinstance(level, str) and level not in (drift.LEVEL_UNKNOWN, drift.LEVEL_NOT_APPLICABLE):
        return "défaut : %s" % level
    return NO_VALUE


def cascades(document):
    """{router public name or entry name: [members]} of "router_settings.fallbacks", in the order written."""
    settings = document.get("router_settings") if isinstance(document.get("router_settings"), dict) else {}
    found = {}
    for mapping in settings.get("fallbacks") or []:
        if isinstance(mapping, dict):
            for name, members in mapping.items():
                found[name] = [member for member in (members or []) if isinstance(member, str)]
    return found


def aliases(document):
    settings = document.get("router_settings") if isinstance(document.get("router_settings"), dict) else {}
    value = settings.get("model_group_alias")
    return value if isinstance(value, dict) else {}


def orders(document):
    """cascades, each router's led by its head, the model its alias calls: the template renders a router's cascade
    without its head, which LiteLLM would otherwise call a second time when it fails, so a router's order is the head
    and then the cascade, or the cascade alone where it starts with its head already."""
    heads = aliases(document)
    return {name: ([heads[name]] if name in drift.ROUTER_OF_PUBLIC_NAME and isinstance(heads.get(name), str)
                   and members[:1] != [heads[name]] else []) + members for name, members in cascades(document).items()}


# ------------------------------------------------------------------------------------------------
# Writing it
# ------------------------------------------------------------------------------------------------

def slug(title):
    """The anchor GitHub gives a heading: lower case, anything but a word character, a hyphen or a space dropped,
    the spaces turned into hyphens."""
    return re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")


def cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    lines += ["| " + " | ".join(cell(value) for value in row) + " |" for row in rows]
    return "\n".join(lines)


def number(value):
    if not compose.positive_int(value):
        return NO_VALUE
    return "{:,}".format(value).replace(",", THOUSANDS)


def decimal(value):
    """A figure of the scores as French writes it: at most the two decimals the file keeps, a comma."""
    return "{:g}".format(value).replace(".", ",")


def badge(name):
    """The badge of a provider, a picture of its name in the colour of its logo. GitHub strips colour from Markdown, so
    the colour is in the picture. A name is escaped the way the badge service reads one: "-" and "_" are doubled."""
    label = provider_label(name)
    escaped = urllib.parse.quote(label.replace("-", "--").replace("_", "__"), safe="")
    return "![%s](https://img.shields.io/badge/%s-%s)" % (label, escaped, PROVIDER_COLOURS.get(name, NEUTRAL))


def provider_name(entry):
    """A provider as a row shows it: its badge alone, since the badge already reads its name."""
    return badge(entry)


def provider_cell(name):
    """A provider as a table cell: its badge, or the gateway's name where the entry calls no provider."""
    return provider_label(None) if name is None else provider_name(name)


def code_list(names):
    return ", ".join("`%s`" % name for name in names)


def folded(summary, content):
    """A long table folded under a line that says what it holds. The blank lines around the content are what
    makes GitHub render the Markdown inside the HTML element."""
    return "<details>\n<summary>%s</summary>\n\n%s\n\n</details>" % (summary, content.strip("\n"))


def section(title, body, top):
    return "## %s\n\n%s\n\n[↑ Retour en haut](#%s)\n" % (title, body.strip("\n"), top)


def group_rows(entries):
    """([(group, LiteLLM type, usage, remark)] of the type groups, [(extra group, type group)] of the others)."""
    type_groups = collections.OrderedDict()
    type_groups[compose.litellm_access_group(None)] = (None, "")
    for mode, group in compose.LITELLM_ACCESS_GROUPS.items():
        type_groups[group] = (mode, "")
    for variable, group in compose.LITELLM_KEPT_APART_GROUPS.items():
        provider = next((name for name, environment in compose.LITELLM_PROVIDERS.items() if environment == variable),
                        variable)
        type_groups[group] = (None, "mis à part : seules les entrées qui lisent la clé de %s en font partie, et "
                                    "aucune clé qui n'a que `%s` ne les atteint"
                              % (provider_label(provider), compose.litellm_access_group(None)))
    rows = []
    for group, (mode, note) in type_groups.items():
        rows.append((
            "`%s`" % group,
            "chat (aucun `mode`)" if mode is None else "`%s`" % mode,
            MODE_USAGES.get(mode, NO_VALUE),
            note or NO_VALUE,
        ))
    extra = collections.OrderedDict()
    for entry in entries:
        for group in groups_of(entry):
            if group not in type_groups:
                extra.setdefault(group, []).append(entry)
    extra_rows = [("`%s`" % group, "`%s`" % type_group)
                  for group, members in extra.items() for type_group in sorted({type_group_of(member) for member in members})]
    return rows, extra_rows


def groups_section(entries, history=None):
    rows, extra_rows = group_rows(entries)
    text = (
        "Chaque entrée est dans le groupe de son type, ce qui permet de limiter une clé virtuelle à un type de "
        "modèles dans l'interface de LiteLLM. Les groupes sont des étiquettes que ce dépôt pose sur les entrées "
        "(`model_info.access_groups`), alors que le type est le `model_info.mode` de LiteLLM, un ensemble borné : "
        "une entrée sans `mode` est un modèle de conversation. Un routeur suit sa tête : une clé qui atteint "
        "l'entrée atteint les routeurs dont elle est la tête.\n\n"
        + table(("Groupe", "Type LiteLLM", "Usage", "Remarque"), rows)
    )
    text += (
        "\n\nCes groupes s'ajoutent au groupe du type : une entrée qui en porte un est aussi dans celui de son "
        "type, et la ligne dit sur quel groupe de type il se trouve.\n\n"
        + table(("Groupe supplémentaire", "Groupe de type"), extra_rows)
    )
    return text + evolution(history, [count_chart(history, "groups", "Lignes des deux tableaux des groupes", "groupes")])


def ranked_as(short):
    """The router whose figure ranks "short": its own, or for a private twin its router's, whose order it keeps."""
    return drift.TWIN_BASES.get(short, short)


def router_facts(short, contract_routers, public_names):
    """The bullets of one router that its contract gives, as (label, text) pairs; for a private twin, the router it is
    the twin of, which no contract states."""
    if short in drift.TWIN_BASES:
        return [("Jumeau privé de", "`%s`, dont il tient les membres `Private-Data` dans son ordre, pour la clé qui ne doit "
                 "atteindre que des données privées" % public_names.get(drift.TWIN_BASES[short], drift.TWIN_BASES[short]))], set()
    contract = contract_routers.get(short) if isinstance(contract_routers.get(short), dict) else {}
    facts = []
    ranking = contract.get("ranking") if isinstance(contract.get("ranking"), dict) else {}
    if contract.get("derives_from"):
        facts.append(("Dérive de", "`%s`, ordonné de la même façon, sans les membres qui ne répondent pas aux "
                      "exigences ci-dessous"
                      % public_names.get(contract["derives_from"], contract["derives_from"])))
    if ranking.get("criterion"):
        facts.append(("Classement", CRITERIA.get(ranking["criterion"], ranking["criterion"])))
    requires = contract.get("requires")
    if isinstance(requires, list) and requires:
        facts.append(("Exige des membres", ", ".join(REQUIREMENTS.get(item, str(item)) for item in requires)))
    limit = contract.get("time_limit") if isinstance(contract.get("time_limit"), dict) else {}
    if drift.figure(limit.get("seconds")) is not None:
        facts.append(("Limite de délai", "%s s avant le premier mot de la réponse : un modèle plus lent a sa place plus haut"
                      % ("%g" % limit["seconds"]).replace(".", ",")))
    ladder = drift.time_ladder(contract_routers)
    if short in ladder[1:]:
        below = ladder[ladder.index(short) - 1]
        facts.append(("Se replie ensuite sur", "`%s`, dont il essaie toute la cascade après ses propres membres et avant ses "
                      "derniers recours : un modèle n'est écrit que dans un routeur de l'échelle, le plus haut où il entre"
                      % public_names.get(below, below)))
    last_resort = contract.get("last_resort") if isinstance(contract.get("last_resort"), dict) else {}
    if isinstance(last_resort.get("members"), list) and last_resort["members"]:
        facts.append(("Derniers recours", code_list(last_resort["members"])))
    return facts, set(last_resort.get("members") or [])


# The columns of a router's table that show the figure ranking it, by that figure ("ranked_by" of the contracts), with the
# words "docs/ROUTING.md" writes them in. A router no figure ranks has none.
FIGURE_COLUMNS = {"intelligence": ("Indice",), "code_position": ("Indice", "Position de code"),
                  "aa_wer_index": (cascade_order.WER_COLUMN,), "aa_elo": (cascade_order.ELO_COLUMN,),
                  "aa_image_elo": (cascade_order.ELO_COLUMN,)}


# The figures besides the index and the code position that order a router ranked on one of them: the time to the first
# word, which decides between members its margin does not tell apart. Shown so that a move between two members that show
# the same index has its reason in the row.
TIMED_FIGURES = ("intelligence", "code_position")


def figure_columns(router, ranked_by, contract_routers):
    """The columns of a router's table that show what orders it, in the words "docs/ROUTING.md" writes them in."""
    figure = (ranked_by.get(router) or {}).get("figure")
    columns = FIGURE_COLUMNS.get(figure, ())
    return columns + (("Délai",) if figure in TIMED_FIGURES else ())


def router_figures(template_text, contracts, scores):
    """{router: {name: [(column, text)]}}: the figure of each member of each cascade as "docs/ROUTING.md" writes it, from
    the computation that orders the cascades, so that the two documents show the same figure. Empty when the cascades
    cannot be ordered, which "generate_cascade_order.py --check" reports."""
    explain = {}
    try:
        cascade_order.cascade_orders(template_text, contracts, scores, explain)
    except cascade_order.OrderError:
        return {}
    return {router: {name: cascade_order.generated_cells(facts) for name, facts in members.items()}
            for router, members in explain.items()}


def routers_section(document, entries, contracts, purpose_of, figures=None, history=None):
    by_name = {entry.get("model_name"): entry for entry in entries}
    figures = figures or {}
    ranked_by = contracts.get("ranked_by") if isinstance(contracts.get("ranked_by"), dict) else {}
    contract_models = contracts.get("models") if isinstance(contracts.get("models"), dict) else {}
    contract_routers = contracts.get("routers") if isinstance(contracts.get("routers"), dict) else {}
    lists = orders(document)
    heads = aliases(document)
    public_names = drift.ROUTER_PUBLIC_NAMES
    routers = [(short, public) for short, public in public_names.items() if public in lists]
    tier_entries = [entry for entry in entries
                    if (entry.get("litellm_params") or {}).get("model") == compose.LITELLM_TIER_ROUTER_MODEL]

    summary = []
    for entry in tier_entries:
        tiers = ((entry.get("litellm_params") or {}).get("complexity_router_config") or {}).get("tiers") or {}
        picked = list(collections.OrderedDict.fromkeys(tiers.values()))
        summary.append(("`%s`" % entry["model_name"],
                        "Aiguille chaque requête vers %s selon sa complexité" % code_list(picked),
                        NO_VALUE))
    for short, public in routers:
        summary.append(("`%s`" % public, purpose_of.get(short, NO_VALUE),
                        "`%s`" % heads[public] if public in heads else NO_VALUE))
    text = (
        "Un routeur est un nom que le client écrit et derrière lequel LiteLLM essaie les membres de sa cascade dans "
        "l'ordre, en passant au suivant quand un membre échoue. Les cascades ci-dessous sont celles du modèle rendu "
        "avec la clé de tous les fournisseurs : sans la clé d'un fournisseur, ses entrées disparaissent et l'ordre "
        "des autres ne change pas. Le rôle d'un routeur est la première phrase du commentaire qui ouvre sa cascade "
        "dans le modèle, en anglais comme lui ; le reste vient des contrats des routeurs. Les membres d'une cascade sont "
        "dans l'ordre de ses lignes, le premier d'abord. Le premier est la tête, que l'alias du routeur appelle : le "
        "modèle la retire de la cascade qu'il rend, parce que LiteLLM rappelle une seconde fois une tête qui a échoué "
        "quand sa cascade la tient aussi, un contournement à retirer quand LiteLLM sera corrigé. La colonne du chiffre qui "
        "classe un routeur (son indice d'intelligence, sa position de code, son taux d'erreur ou sa note Elo) est celle de "
        "`docs/ROUTING.md`, calculée de la même façon : « estimé » dit un chiffre converti à l'échelle de la première source "
        "depuis la suivante, Epoch AI ou LMArena (%s), et un tiret un membre qu'aucune source ne mesure. Un routeur classé sur "
        "l'indice ou la position de code montre aussi le délai avant le premier mot, au centième, qui départage deux membres que "
        "sa marge ne sépare pas. Un routeur qui se replie sur un autre en montre le nom à l'endroit où il l'essaie, et la "
        "cascade de l'autre sous son propre titre.\n\n"
        % drift.LMARENA_ATTRIBUTION
        + table(("Routeur", "Rôle", "Tête"), summary)
        + evolution(history, [count_chart(history, "routers", "Routeurs", "routeurs")])
    )
    subsections = []
    for entry in tier_entries:
        tiers = ((entry.get("litellm_params") or {}).get("complexity_router_config") or {}).get("tiers") or {}
        rows = [("`%s`" % level, "`%s`" % target) for level, target in tiers.items()]
        subsections.append("### `%s`\n\nCette entrée n'a pas de cascade : le routeur qu'elle choisit a la sienne.\n\n%s"
                           % (entry["model_name"], table(("Complexité de la requête", "Routeur choisi"), rows)))
    for short, public in routers:
        facts, last = router_facts(short, contract_routers, public_names)
        columns = figure_columns(ranked_as(short), ranked_by, contract_routers)
        rows = []
        for member in lists[public]:
            found = by_name.get(member) or {}
            remark = ("tête, appelée par l'alias" if member == heads.get(public)
                      else "dernier recours" if member in last
                      else "repli sur toute la cascade de ce routeur, sous son titre" if member in drift.ROUTER_OF_PUBLIC_NAME
                      else NO_VALUE)
            shown = dict(figures.get(ranked_as(short), {}).get(member) or ())
            rows.append(("`%s`" % member, provider_cell(provider_of(found)) if found else NO_VALUE,
                         level_of(found, contract_models.get(member)) if found else NO_VALUE)
                        + tuple(shown.get(column, NO_VALUE) for column in columns) + (remark,))
        bullets = "".join("- %s : %s\n" % fact for fact in facts)
        figure = (ranked_by.get(ranked_as(short)) or {}).get("figure")
        subsections.append("### `%s`\n\n%s\n%s%s" % (
            public, bullets, table(("Entrée", "Fournisseur", "Niveau") + columns + ("Remarque",), rows),
            evolution(history, [count_chart(history, ("cascades", public, "members"), "Membres de %s" % public, "membres"),
                                figure_chart(history, public, figure)])))
    named = [(name, members) for name, members in lists.items() if name not in drift.ROUTER_OF_PUBLIC_NAME]
    pairs = [("`%s`" % name, "`%s`" % member) for name, members in named for member in members]
    if pairs:
        rows = pairs
        subsections.append("### %s\n\nUne entrée appelée par son nom, qui n'est la tête d'aucun routeur, et ce que "
                           "LiteLLM essaie quand elle échoue.\n\n%s%s" % (
                               NAMED_FALLBACKS, table(("Entrée", "Repli"), rows),
                               evolution(history, [count_chart(history, "fallbacks", "Replis des entrées appelées par leur nom",
                                                               "replis")])))
    return text + "\n\n" + "\n\n".join(subsections), [
        entry["model_name"] for entry in tier_entries] + [public for _, public in routers] + (
            [NAMED_FALLBACKS] if pairs else [])


def provider_names(entries):
    """The providers the entries read, in the order of the compose check's table, the others after it."""
    counts = collections.Counter(provider_of(entry) for entry in entries)
    counts.pop(None, None)
    names = [name for name in compose.LITELLM_PROVIDERS if name in counts]
    return names + sorted(name for name in counts if name not in compose.LITELLM_PROVIDERS)


def providers_section(document, entries, contracts, history=None):
    lists = orders(document)
    public_names = drift.ROUTER_PUBLIC_NAMES
    names = provider_names(entries)
    appears = collections.defaultdict(list)
    by_name = {entry.get("model_name"): entry for entry in entries}
    for public in public_names.values():
        for member in lists.get(public, []):
            if provider_of(by_name.get(member) or {}) is not None:
                name = provider_of(by_name[member])
                if public not in appears[name]:
                    appears[name].append(public)
    rows = [(provider_name(name), "`%s`" % key_variable(name) if key_variable(name) else "sans clé") for name in names]
    text = (
        "Un fournisseur est celui que lit l'entrée : la clé dont la variable est donnée, ou une passerelle qui n'en "
        "demande aucune. Un fournisseur dont la clé n'est pas donnée n'a aucune entrée dans la configuration "
        "rendue. La couleur de la pastille est celle du logo du fournisseur, et le générateur dit d'où chacune vient.\n\n"
        "Les limites gratuites de chaque fournisseur, avec la page lue et le jour, sont dans [le tableau de %s](%s) et "
        "additionnées dans [la capacité gratuite](#%s). Celles que le modèle de configuration fixe à une entrée, `rpm`, "
        "`tpm` et `rpd`, sont dans le tableau des modèles.\n\n" % (LIMITS_NAME, LIMITS_LINK, slug(CAPACITY_TITLE))
        + table(("Fournisseur", "Variable de la clé"), rows)
        + evolution(history, [count_chart(history, "providers", "Fournisseurs", "fournisseurs")])
    )
    for name in names:
        text += "\n\n### %s\n\n- Variable de la clé : %s\n- Routeurs où il figure : %s" % (
            provider_name(name), "`%s`" % key_variable(name) if key_variable(name) else "aucune, il est sans clé",
            code_list(appears[name]) or NO_VALUE)
    return text, []


def quota(entry, key):
    parameters = entry.get("litellm_params") if isinstance(entry.get("litellm_params"), dict) else {}
    return number(parameters.get(key))


def unfigured_levels(entries, scores):
    """[(entry name, static level)] of the entries whose template fixes a "reasoning_effort" and for which no source gives a
    first-answer delay: nothing says how long the level takes, so it keeps the router's patience and a level too slow is
    given up on and the next member is tried. The figures file is what the drift run reads, so the list follows it."""
    figures = scores["entries"]
    found = []
    for entry in entries:
        parameters = entry.get("litellm_params") if isinstance(entry.get("litellm_params"), dict) else {}
        level = parameters.get("reasoning_effort")
        name = entry.get("model_name")
        if isinstance(level, str) and isinstance(name, str) and "aa_first_answer_seconds" not in figures.get(name, {}):
            found.append((name, level))
    return found


def unfigured_levels_section(entries, scores, history=None):
    """The section that lists them, for the point of docs/ROUTING.md that links to it and names none of them."""
    found = unfigured_levels(entries, scores)
    intro = ("Une entrée dont le modèle de configuration fixe un `reasoning_effort` et dont aucune source ne donne le "
             "délai avant la première réponse : on ne sait pas combien de temps ce niveau prend, l'entrée garde donc "
             "l'attente du routeur, et un niveau trop lent serait abandonné au profit du membre suivant.")
    chart = evolution(history, [count_chart(history, "unfigured", "Entrées à niveau fixé sans délai mesuré", "entrées")])
    if not found:
        return intro + "\n\nAucune entrée n'est dans ce cas." + chart
    return intro + "\n\n" + table(("Entrée", "Niveau fixé"), [("`%s`" % name, "`%s`" % level) for name, level in found]) + chart


def scored_entries(entries, contracts, scores):
    """The entries of the scores table: those the figures file holds figures for or the contracts map to a source."""
    contract_models = contracts.get("models") if isinstance(contracts.get("models"), dict) else {}
    speech = contracts.get("speech") if isinstance(contracts.get("speech"), dict) else {}
    found = []
    for entry in entries:
        name = entry.get("model_name")
        mapping = contract_models.get(name) if isinstance(contract_models.get(name), dict) else {}
        if scores["entries"].get(name) or mapping.get("slug") or isinstance(mapping.get("eci"), str) or isinstance(
                mapping.get("lmarena"), str) or name in speech:
            found.append(entry)
    return found


def scores_section(entries, contracts, scores, history=None):
    """The figures of Artificial Analysis and of Epoch AI of each entry the contracts map or the file holds, with the
    record and the model the contracts say they are those of. A dash says that no source gives the figure."""
    contract_models = contracts.get("models") if isinstance(contracts.get("models"), dict) else {}
    figures = scores["entries"]
    speech = contracts.get("speech") if isinstance(contracts.get("speech"), dict) else {}
    rows = []
    for entry in scored_entries(entries, contracts, scores):
        name = entry.get("model_name")
        mapping = contract_models.get(name) if isinstance(contract_models.get(name), dict) else {}
        got = figures.get(name, {})
        record = NO_VALUE
        if isinstance(mapping.get("slug"), str):
            level = mapping.get("level")
            record = "`%s`" % mapping["slug"] + (" (`%s`)" % level if isinstance(level, str)
                                                 and level not in (drift.LEVEL_UNKNOWN, drift.LEVEL_NOT_APPLICABLE)
                                                 else "")
        rows.append((
            "`%s`" % name, record,
            decimal(got["aa_index"]) if "aa_index" in got else NO_VALUE,
            decimal(got["aa_first_answer_seconds"]) if "aa_first_answer_seconds" in got else NO_VALUE,
            "`%s`" % mapping["eci"] if isinstance(mapping.get("eci"), str) else NO_VALUE,
            decimal(got["epoch_eci"]) if "epoch_eci" in got else NO_VALUE,
            decimal(got["epoch_code_position"]) if "epoch_code_position" in got else NO_VALUE,
            "`%s`" % mapping["lmarena"] if isinstance(mapping.get("lmarena"), str)
            else "`%s`" % speech[name]["lmarena"] if isinstance(speech.get(name), dict) and isinstance(speech[name].get("lmarena"), str)
            else NO_VALUE,
            decimal(got["lmarena_rating"]) if "lmarena_rating" in got else NO_VALUE,
            decimal(got["aa_wer_index"]) if "aa_wer_index" in got else NO_VALUE,
            decimal(got["aa_elo"]) if "aa_elo" in got else decimal(got["aa_image_elo"]) if "aa_image_elo" in got else NO_VALUE,
        ))
    read = [(label, scores[key]) for label, key in (("Artificial Analysis", "artificial_analysis_read"),
                                                    ("Epoch AI", "epoch_read"), ("LMArena", "lmarena_read"),
                                                    ("la voix d'Artificial Analysis", "artificial_analysis_speech_read"))]
    text = (
        "Les chiffres sont ceux d'Artificial Analysis, d'Epoch AI et de LMArena : l'enregistrement et le niveau d'Artificial "
        "Analysis, le modèle d'Epoch AI et le nom au classement de LMArena sont ceux que dit "
        "`.github/LiteLLM_router_contracts.yaml` de l'entrée. La CI ne peut lire aucun de ces sites : la vérification quotidienne des modèles les lit et réécrit "
        "[`docs/catalog_scores.json`](catalog_scores.json) dans chaque pull request qu'elle ouvre. La CI tient ce "
        "fichier à sa forme (des nombres, et des entrées du modèle de configuration) et ce catalogue à ce fichier. "
        "Jours de lecture : %s. Un tiret veut dire qu'aucune source ne donne le chiffre : l'enregistrement est "
        "introuvable ou n'est pas celui du niveau où l'entrée est appelée, le modèle n'est pas à l'indice d'Epoch AI, "
        "ou moins de deux de ses benchmarks de code ont un score pour lui.\n\n"
        "- **Indice AA** : l'indice d'intelligence de l'enregistrement, plus haut est meilleur.\n"
        "- **Premier mot AA** : le temps moyen jusqu'au premier jeton de la réponse, en secondes, que le temps de "
        "réflexion compte.\n"
        "- **ECI Epoch** : l'indice de capacités du modèle, plus haut est meilleur.\n"
        "- **Position de code Epoch** : la médiane, en pour cent, de la position du modèle dans les benchmarks de "
        "code où il a un score, deux au moins, où 100 est le dernier : plus petit est meilleur.\n"
        "- **Score LMArena** : la note du modèle au classement de texte de LMArena, catégorie générale, au niveau que dit "
        "son nom : plus haut est meilleur. Une préférence de votants, jamais une moyenne avec les autres sources : elle "
        "ne sert qu'à un membre que ni Artificial Analysis ni Epoch AI ne mesure, converti à l'échelle de l'indice et "
        "dit « estimé ».\n"
        "- **Taux d'erreur AA** et **Elo AA** : les chiffres des modèles de voix d'Artificial Analysis, le taux d'erreur "
        "de mots d'une transcription, en pourcentage (plus petit est meilleur), et la note Elo d'une synthèse vocale ou d'une image (plus haut est "
        "meilleur).\n\n"
        "Sources : Artificial Analysis (artificialanalysis.ai), %s et %s.\n\n"
        % (", ".join("%s le %s" % (label, day or "jamais") for label, day in read), drift.EPOCH_ATTRIBUTION,
           drift.LMARENA_ATTRIBUTION)
        + folded("Le tableau des scores (%d entrées)" % len(rows),
                 table(("Entrée", "Enregistrement AA", "Indice AA", "Premier mot AA (s)", "Modèle Epoch", "ECI Epoch",
                        "Position de code Epoch (%)", "Nom LMArena", "Score LMArena", "Taux d'erreur AA (%)", "Elo AA"), rows))
        + evolution(history, [count_chart(history, "scores", "Entrées du tableau des scores", "entrées")])
    )
    return text


def models_section(document, entries, contracts, scores, history=None):
    lists = orders(document)
    public_names = drift.ROUTER_PUBLIC_NAMES
    contract_models = contracts.get("models") if isinstance(contracts.get("models"), dict) else {}
    placed = collections.defaultdict(list)
    for public in public_names.values():
        for member in lists.get(public, []):
            if public not in placed[member]:
                placed[member].append(public)
    rows = []
    for entry in entries:
        name = entry.get("model_name")
        info = entry.get("model_info") if isinstance(entry.get("model_info"), dict) else {}
        mode = mode_of(entry)
        rows.append((
            "`%s`" % name,
            provider_cell(provider_of(entry)),
            "chat" if mode is None else "`%s`" % mode,
            code_list(groups_of(entry)) or NO_VALUE,
            code_list(placed[name]) or NO_VALUE,
            level_of(entry, contract_models.get(name)),
            number(info.get("max_input_tokens")),
            number(info.get("max_output_tokens")),
            quota(entry, "rpm"), quota(entry, "tpm"), quota(entry, "rpd"),
        ))
    text = (
        "Une ligne par entrée de la liste des modèles, dans l'ordre du modèle. La fenêtre de contexte et la réponse "
        "la plus longue sont celles que le fournisseur sert, `model_info.max_input_tokens` et "
        "`model_info.max_output_tokens`. Le niveau est le `reasoning_effort` que le modèle fixe, sinon celui auquel "
        "les contrats disent que le fournisseur appelle l'entrée par défaut. `rpm`, `tpm` et `rpd` sont les limites que "
        "le modèle de configuration pose à l'entrée, `litellm_params.rpm`, `tpm` et `rpd` : des requêtes par minute, "
        "des jetons par minute et des requêtes par jour, que LiteLLM applique à l'entrée. Un tiret veut dire qu'aucune "
        "source ne donne la valeur, ou que le modèle de configuration n'en fixe aucune : les limites d'un fournisseur "
        "entier sont dans [le tableau de %s](%s). Les scores d'Artificial Analysis, d'Epoch AI et de LMArena sont dans la section "
        "qui suit.\n\n" % (LIMITS_NAME, LIMITS_LINK)
        + folded("Le tableau des modèles (%d entrées)" % len(rows),
                 table(("Entrée", "Fournisseur", "Type", "Groupes", "Routeurs", "Niveau", "Contexte", "Sortie max",
                        "rpm", "tpm", "rpd"), rows))
        + evolution(history, [count_chart(history, "models", "Entrées de la liste des modèles", "entrées")])
    )
    return text + "\n\n### %s\n\n%s" % (SCORES_TITLE, scores_section(entries, contracts, scores, history))


# ------------------------------------------------------------------------------------------------
# The history and its charts
# ------------------------------------------------------------------------------------------------

HISTORY = ROOT / "docs" / "catalog_history.json"
HISTORY_NAME = "docs/catalog_history.json"
# A bound on the file, which only grows: ten years of a point a day.
HISTORY_MAX_DAYS = 3660
HISTORY_COUNTS = ("groups", "routers", "fallbacks", "unfigured", "providers", "models", "scores")
CAPACITY_KEYS = ("requests", "sure_requests", "tokens", "sure_tokens")
CASCADE_KEYS = ("members", "best", "median")
ROUTER_NAME = re.compile(r"Auto(-[A-Za-z]+)*")
# The figures where a smaller value is the better one; for the others, a larger one is.
LOWER_IS_BETTER = {"code_position", "aa_wer_index"}
FIGURE_WORDS = {"intelligence": "indice d'intelligence", "code_position": "position de code (%)",
                "aa_wer_index": "taux d'erreur de mots (%)", "aa_elo": "note Elo", "aa_image_elo": "note Elo"}
HISTORY_NOTE = (
    " Sous chaque tableau, « Évolution » déplie ses mesures jour par jour depuis le premier point, lues dans "
    "`docs/catalog_history.json` : un point par jour où une mesure a changé, que le générateur ajoute quand une source "
    "change, et chaque jour sans point garde la valeur du précédent.")
CAPACITY_NOTE = "La courbe bleue est le maximum, l'orange sa part garantie."
# The colours of the lines, first and second, which read on GitHub's light and dark backgrounds alike: Mermaid's own first
# colour is too pale to see on a white page.
CHART_COLOURS = ("#2f6fd6", "#e08a00")
# The width a chart is drawn at, in pixels: Mermaid's own 700 leaves a third of GitHub's column empty, and a chart wider
# than the column it sits in is scaled down to fit it.
CHART_WIDTH = 1000
# Up to this many days, each day's date is written under the axis. Beyond it the dates would overlap, so the axis title
# says the first and the last day, and the axis counts the days rather than naming them: a day and month come back each
# year, and Mermaid draws a line wrong over a category named twice.
LABELLED_DAYS = 15


def member_figure(facts, figure):
    """The figure that ranks a member, as the computation of the order found it, or None when no source gives one."""
    if not facts:
        return None
    if figure in ("intelligence", "code_position"):
        value = (facts.get("row") or {}).get(figure)
    else:
        value = facts.get("value") if facts.get("column") else None
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def metrics(template_text, contracts, scores, quotas):
    """The point of the history for these sources: what each table of the catalogue counts, and for each router the best
    figure of its members and their median. "quotas" may be None, for a day before the free quotas file existed."""
    document = rendered_document(template_text)
    entries = [entry for entry in (document.get("model_list") or []) if isinstance(entry, dict)]
    contracts = contracts if isinstance(contracts, dict) else {}
    ranked_by = contracts.get("ranked_by") if isinstance(contracts.get("ranked_by"), dict) else {}
    explain = {}
    try:
        cascade_order.cascade_orders(template_text, contracts, scores, explain)
    except cascade_order.OrderError:
        explain = {}
    lists = orders(document)
    type_rows, extra_rows = group_rows(entries)
    tier_entries = [entry for entry in entries
                    if (entry.get("litellm_params") or {}).get("model") == compose.LITELLM_TIER_ROUTER_MODEL]
    routers = [(short, public) for short, public in drift.ROUTER_PUBLIC_NAMES.items() if public in lists]
    cascades_point = {}
    for short, public in routers:
        point = {"members": len([member for member in lists[public] if member not in drift.ROUTER_OF_PUBLIC_NAME])}
        figure = (ranked_by.get(ranked_as(short)) or {}).get("figure")
        values = [value for value in (member_figure((explain.get(ranked_as(short)) or {}).get(member), figure)
                                      for member in lists[public]) if value is not None]
        if values:
            point["best"] = round(min(values) if figure in LOWER_IS_BETTER else max(values), 2)
            point["median"] = round(statistics.median(values), 2)
        cascades_point[public] = point
    point = {
        "groups": len(type_rows) + len(extra_rows),
        "routers": len(tier_entries) + len(routers),
        "cascades": cascades_point,
        "fallbacks": sum(len(members) for name, members in lists.items() if name not in drift.ROUTER_OF_PUBLIC_NAME),
        "unfigured": len(unfigured_levels(entries, scores)),
        "providers": len(provider_names(entries)),
        "models": len(entries),
        "scores": len(scored_entries(entries, contracts, scores)),
    }
    if quotas is not None:
        found = capacity(quotas, entries)
        point["capacity"] = {key: found[key] for key in CAPACITY_KEYS}
    return point


def is_count(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def is_figure(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0


def point_problems(day, point):
    if not isinstance(point, dict):
        return ["the point of %s is not a mapping" % day]
    found = ["the point of %s has the unknown key %r" % (day, key) for key in sorted(point)
             if key not in HISTORY_COUNTS + ("cascades", "capacity")]
    found += ["the %s of %s is not a count" % (key, day) for key in HISTORY_COUNTS if key in point
              and not is_count(point[key])]
    capacity_point = point.get("capacity", {})
    if not isinstance(capacity_point, dict) or any(key not in CAPACITY_KEYS or not is_count(value)
                                                   for key, value in capacity_point.items()):
        found.append("the capacity of %s is not a mapping of counts of %s" % (day, ", ".join(CAPACITY_KEYS)))
    cascades_point = point.get("cascades", {})
    if not isinstance(cascades_point, dict):
        return found + ["the cascades of %s are not a mapping" % day]
    for name, cascade in cascades_point.items():
        if not isinstance(name, str) or not ROUTER_NAME.fullmatch(name):
            found.append("%r of %s is not the name of a router" % (name, day))
        elif not isinstance(cascade, dict) or not is_count(cascade.get("members")) or any(
                key not in CASCADE_KEYS or (key != "members" and not is_figure(value)) for key, value in cascade.items()):
            found.append("the cascade %s of %s is not its count of members and its figures" % (name, day))
    return found


def history_problems(history):
    """What is wrong with the shape of the document of "catalog_history.json": only days, each a point of counts and
    figures, so that nothing a source or a reader could put in it is more than a wrong number."""
    if not isinstance(history, dict) or set(history) != {"days"} or not isinstance(history["days"], dict):
        return ["the history is not a mapping of one key, \"days\", holding a mapping"]
    days = history["days"]
    if not days:
        return ["the history holds no day"]
    if len(days) > HISTORY_MAX_DAYS:
        return ["the history holds %d days, more than %d" % (len(days), HISTORY_MAX_DAYS)]
    found = []
    for day, point in days.items():
        if not isinstance(day, str) or not ISO_DAY.fullmatch(day) or not day_is_valid(day):
            found.append("%r is not a day written YYYY-MM-DD" % (day,))
        else:
            found += point_problems(day, point)
    return found


def history_text(history):
    """The one way the file is written, so that the same history is always the same bytes."""
    return json.dumps(history, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def read_history(path):
    """(history, problems) of the file, or (None, []) when it does not exist."""
    if not path.exists():
        return None, []
    try:
        history = json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        return None, ["%s is unreadable (%s)" % (path.name, error.__class__.__name__)]
    problems = history_problems(history)
    if not problems and path.read_bytes().decode("utf-8") != history_text(history):
        problems = ["%s is not written the way the generator writes it" % path.name]
    return (None if problems else history), problems


def updated_history(history, point, day):
    """The history with this point of this day: unchanged when the newest point already says the same, a new point when the
    day is after the newest one, and the newest one replaced otherwise -- the same day, or a day before it, which a clock
    gone back would give."""
    days = dict(history["days"]) if history else {}
    if not days:
        return {"days": {day: point}}
    last = max(days)
    if days[last] == point:
        return {"days": days}
    days[day if day > last else last] = point
    return {"days": days}


def value_at(point, path):
    for key in path:
        if not isinstance(point, dict) or key not in point:
            return None
        point = point[key]
    return point if isinstance(point, (int, float)) and not isinstance(point, bool) else None


def window(history):
    """The calendar days the charts show: every day from the first point to the newest."""
    first, last = (datetime.date.fromisoformat(day) for day in (min(history["days"]), max(history["days"])))
    return [(first + datetime.timedelta(days=forward)).isoformat() for forward in range((last - first).days + 1)]


def series(history, path, days):
    """The value of each day: that of the newest point on or before it, None where that point has none."""
    known = sorted(history["days"])
    values, current, position = [], None, 0
    for day in days:
        while position < len(known) and known[position] <= day:
            current = value_at(history["days"][known[position]], path)
            position += 1
        values.append(current)
    return values


def plain(value):
    """A number as Mermaid reads one: a point, no exponent, at most two decimals."""
    text = "%.2f" % value
    return text.rstrip("0").rstrip(".") if "." in text else text


def axis_bounds(values, integers):
    """The bottom and the top of the y axis: the values with a tenth of their range on each side, on a round step, never
    below zero since every measure is a count or a positive figure."""
    low, high = min(values), max(values)
    spread = high - low or max(abs(high) / 10, 1)
    step = 10 ** math.floor(math.log10(spread / 4))
    step = next(factor * step for factor in (1, 2, 5, 10) if spread / (factor * step) <= 8)
    if integers:
        step = max(step, 1)
    bottom = max(0, math.floor((low - spread / 10) / step) * step)
    top = math.ceil((high + spread / 10) / step) * step
    return bottom, top


def line_chart(history, paths, title, axis, note="", scale=1):
    """A Mermaid chart of one line per path, over the days each of them has a value up to the newest, or "" when fewer
    than two days have them all."""
    if history is None:
        return ""
    days = window(history)
    lines = [series(history, path if isinstance(path, tuple) else (path,), days) for path in paths]
    start = 0
    for position in range(len(days)):
        if any(line[position] is None for line in lines):
            start = position + 1
    if len(days) - start < 2:
        return ""
    lines = [[value / scale for value in line[start:]] for line in lines]
    bottom, top = axis_bounds([value for line in lines for value in line],
                              scale == 1 and all(float(value).is_integer() for line in lines for value in line))
    shown = days[start:]
    labelled = len(shown) <= LABELLED_DAYS
    config = {"themeVariables": {"xyChart": {"plotColorPalette": ", ".join(CHART_COLOURS)}},
              "xyChart": {"width": CHART_WIDTH}}
    if not labelled:
        config["xyChart"]["xAxis"] = {"showLabel": False}
    if labelled:
        labels = "[%s]" % ", ".join('"%s"' % datetime.date.fromisoformat(day).strftime("%d/%m") for day in shown)
    else:
        labels = "1 --> %d" % len(shown)
    span = "du %s au %s, un point par jour" % (french_day(shown[0]), french_day(shown[-1]))
    chart = "\n".join(["```mermaid", "%%%%{init: %s}%%%%" % json.dumps(config, sort_keys=True), "xychart-beta",
                       '    title "%s"' % title, '    x-axis "%s" %s' % (span, labels),
                       '    y-axis "%s" %s --> %s' % (axis, plain(bottom), plain(top))]
                      + ["    line [%s]" % ", ".join(plain(value) for value in line) for line in lines] + ["```"])
    return chart + ("\n\n" + note if note else "")


def count_chart(history, path, title, axis):
    return line_chart(history, [path], title, axis)


def pair_chart(history, top_path, bottom_path, title, axis, note, scale=1):
    return line_chart(history, [top_path, bottom_path], title, axis, note, scale)


def figure_chart(history, router, figure):
    """The best figure of a router's members and their median, or "" for a router no figure ranks."""
    if figure not in FIGURE_WORDS:
        return ""
    note = "La courbe bleue est le meilleur membre%s, l'orange la médiane des membres qu'une source mesure." % (
        ", le plus petit chiffre étant le meilleur" if figure in LOWER_IS_BETTER else "")
    return line_chart(history, [("cascades", router, "best"), ("cascades", router, "median")],
                      "Meilleur membre et médiane de %s" % router, FIGURE_WORDS[figure], note)


def evolution(history, charts):
    """The charts folded under the table they follow, or "" when there is none."""
    charts = [chart for chart in charts if chart]
    if not charts:
        return ""
    return "\n\n" + folded("Évolution", "\n\n".join(charts))


def rendered_document(template_text):
    """The template rendered with every key given, each entry carrying the key its credential holds instead of the
    credential's name, which is what tells the provider an entry calls. The shape of the credentials is judged by
    "check_compose_template.py", so what that finds is not repeated here."""
    document = yaml.safe_load(drift.render_with_keys(template_text, None))
    return compose.litellm_resolved_document(document, "the catalogue", (), [])


def entry_names(template_text):
    """The names of the entries of the template as rendered, in the order of the model list."""
    document = rendered_document(template_text)
    return [entry.get("model_name") for entry in (document.get("model_list") or []) if isinstance(entry, dict)]


def build(template_text, contracts, scores, quotas, history=None):
    """The text of the catalogue for this template, these contracts (a mapping, or None for none) and these figures
    (the document of "catalog_scores.json", which holds nothing but numbers for entries of the template) and these
    free quotas (the document of "LiteLLM_free_quotas.yaml", which the caller has already held to its shape), with the
    charts of this history (the document of "catalog_history.json", held to its shape too), or none when it is None."""
    document = rendered_document(template_text)
    entries = [entry for entry in (document.get("model_list") or []) if isinstance(entry, dict)]
    contracts = contracts if isinstance(contracts, dict) else {}
    purpose_of = purposes(template_text)
    top = slug(TITLE)
    routers_body, router_headings = routers_section(document, entries, contracts, purpose_of,
                                                    router_figures(template_text, contracts, scores), history)
    providers_body, provider_headings = providers_section(document, entries, contracts, history)
    sections = [
        (CAPACITY_TITLE, capacity_section(capacity(quotas, entries), history), []),
        (SECTION_GROUPS, groups_section(entries, history), []),
        (SECTION_ROUTERS, routers_body, router_headings),
        (SECTION_UNFIGURED, unfigured_levels_section(entries, scores, history), []),
        (SECTION_PROVIDERS, providers_body, provider_headings),
        (SECTION_MODELS, models_section(document, entries, contracts, scores, history), [SCORES_TITLE]),
    ]
    contents = []
    for title, _, subs in sections:
        contents.append("- [%s](#%s)" % (title, slug(title)))
        contents += ["  - [%s](#%s)" % (sub if sub in (NAMED_FALLBACKS, SCORES_TITLE) else "`%s`" % sub, slug(sub))
                     for sub in subs]
    header = (
        SPDX_HEADER + "\n"
        "# %s\n\n"
        "%s\n\n"
        "> [!NOTE]\n"
        "> Ce fichier est généré par `%s` à partir du modèle de configuration de LiteLLM "
        "(`templates/LiteLLM_config.yaml.j2`), des contrats des routeurs "
        "(`.github/LiteLLM_router_contracts.yaml`), des scores lus en ligne (`docs/catalog_scores.json`), des quotas "
        "gratuits des fournisseurs (`.github/LiteLLM_free_quotas.yaml`) et de son historique "
        "(`docs/catalog_history.json`). Ne le "
        "modifiez pas à la main : la CI refuse un fichier qui n'est pas ce que ces sources produisent, et un "
        "changement de l'une d'elles le régénère dans le même commit.\n\n"
        "Ce catalogue dit tout ce que la passerelle sert : les groupes d'accès, les routeurs et leurs membres, les "
        "fournisseurs, et chaque modèle, avec ses limites et ses scores. Il décrit la configuration rendue avec la "
        "clé de tous les fournisseurs donnée.%s\n\n"
        "%s\n\n"
        "## Sommaire\n\n%s\n"
    ) % (TITLE, NAVIGATION, COMMAND, HISTORY_NOTE if history is not None else "", LADDER_LINE, "\n".join(contents))
    return header + "\n" + "\n".join(section(title, body, top) for title, body, _ in sections)


# ------------------------------------------------------------------------------------------------
# The free capacity
# ------------------------------------------------------------------------------------------------

FREE_QUOTAS = ROOT / ".github" / "LiteLLM_free_quotas.yaml"
CAPACITY_TITLE = "Capacité gratuite"
CAPACITY_LINK = "CATALOG.md#%s" % "capacité-gratuite"
UNITS = ("requests", "tokens", "neurons", "usd_credit", "none", "unknown")
UNIT_WORDS = {"requests": "requêtes", "tokens": "jetons", "neurons": "« neurons »", "usd_credit": "$ de crédit"}
PERIODS = ("day", "month", "hour", "minute")
PERIOD_WORDS = {"day": "jour", "month": "mois", "hour": "heure", "minute": "minute"}
# How many of each a day holds: a limit announced per minute or per hour is counted as if the stack ran round the clock.
RATE_FACTORS = {"day": 1, "hour": 24, "minute": 1440}
SCOPES = {"account": "compte", "model": "modèle", "ip": "adresse IP"}
DAYS_PER_WEEK, DAYS_PER_MONTH = 7, 30
ISO_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
HTTPS_SOURCE = re.compile(r"https://[^\s/]+/\S*")
DOCUMENT_SOURCE = re.compile(r"docs/(?P<file>[A-Za-z_]+\.md)#(?P<anchor>\S+)")
ENTRY_KEYS = {"scope", "source", "read", "limits", "models", "neuron_prices", "note", "certainty", "why"}
CERTAINTIES = ("guaranteed", "variable")
# What a limit is said to be where the file does not say: guaranteed, a limit the provider states for our account being
# known with good certainty, a rate per minute or per hour brought back to 24 hours included.
DERIVED_WHY = {"quota": "quota par %s que le fournisseur énonce", "rate": "débit par %s que le fournisseur énonce, ramené à 24 h"}
CAP_WHY = ("débit de jetons ramené à 24 h : garanti jusqu'aux requêtes par jour × la fenêtre de contexte du modèle, "
           "variable au-delà")


def day_is_valid(value):
    if not isinstance(value, str) or not ISO_DAY.fullmatch(value):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def headings_of(text):
    return {slug(line.lstrip("#").strip()) for line in text.splitlines() if re.match(r"#{1,6} ", line)}


def source_problem(source, repository):
    """Why a source is not one a reader can follow, or None: an https address, or a document of this repository and a
    heading of it."""
    if isinstance(source, str) and HTTPS_SOURCE.fullmatch(source):
        return None
    match = DOCUMENT_SOURCE.fullmatch(source) if isinstance(source, str) else None
    if not match:
        return "its source is neither an https address nor docs/<file>.md#<heading>"
    path = repository / "docs" / match.group("file")
    try:
        anchors = headings_of(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return "its source %s cannot be read" % match.group("file")
    return None if match.group("anchor") in anchors else "its source has no heading %s" % match.group("anchor")


def certainty_problem(where, holder):
    """Why the certainty and the why of a limit or of an entry are not a pair of a known certainty and a sentence."""
    if ("certainty" in holder) != ("why" in holder):
        return "%s has a certainty without its why, or a why without its certainty" % where
    if "certainty" in holder and holder["certainty"] not in CERTAINTIES:
        return "%s has a certainty that is none of %s" % (where, ", ".join(CERTAINTIES))
    if "why" in holder and not (isinstance(holder["why"], str) and holder["why"].strip()):
        return "%s has an empty why" % where
    return None


def limit_problem(limit):
    if not isinstance(limit, dict) or limit.get("unit") not in UNITS:
        return "a limit has no unit among %s" % ", ".join(UNITS)
    reason = certainty_problem("a limit", limit)
    if reason:
        return reason
    limit = {key: value for key, value in limit.items() if key not in ("certainty", "why")}
    if limit["unit"] in ("none", "unknown"):
        return None if set(limit) == {"unit"} else "a limit of unit %s carries nothing but its unit" % limit["unit"]
    if set(limit) != {"unit", "amount", "period"}:
        return "a limit of unit %s has exactly a unit, an amount and a period" % limit["unit"]
    if not compose.positive_int(limit["amount"]):
        return "a limit has an amount that is not a positive whole number"
    if limit["period"] not in PERIODS:
        return "a limit has a period that is none of %s" % ", ".join(PERIODS)
    return None


def limits_problems(where, limits):
    if not isinstance(limits, list) or not limits:
        return ["%s has no limit" % where]
    return ["%s: %s" % (where, limit_problem(limit)) for limit in limits if limit_problem(limit)]


def entry_problems(name, entry, repository):
    if not isinstance(entry, dict) or not {"scope", "source", "read"} <= set(entry) <= ENTRY_KEYS \
            or not ({"limits", "models"} & set(entry)):
        return ["%s has scope, source, read and limits or models, and nothing but %s" % (name, ", ".join(sorted(ENTRY_KEYS)))]
    problems = []
    if entry["scope"] not in SCOPES:
        problems.append("%s has a scope that is none of %s" % (name, ", ".join(SCOPES)))
    if not day_is_valid(entry["read"]):
        problems.append("%s has a read day that is not a day written YYYY-MM-DD" % name)
    reason = source_problem(entry["source"], repository)
    if reason:
        problems.append("%s: %s" % (name, reason))
    reason = certainty_problem(name, entry)
    if reason:
        problems.append(reason)
    if "note" in entry and not (isinstance(entry["note"], str) and entry["note"].strip()):
        problems.append("%s has an empty note" % name)
    if "limits" in entry:
        problems += limits_problems(name, entry["limits"])
    if "models" in entry:
        models = entry["models"]
        if entry["scope"] != "model":
            problems.append("%s has models, which only a counter of a model has" % name)
        if not isinstance(models, dict) or not models or not all(isinstance(each, str) for each in models):
            problems.append("%s has models that are not a mapping from a model name to its limits" % name)
        else:
            for model, limits in models.items():
                problems += limits_problems("%s, %s" % (name, model), limits)
    if "neuron_prices" in entry:
        prices = entry["neuron_prices"]
        if not isinstance(prices, dict) or not prices or not all(
                isinstance(each, str) and compose.positive_int(price) for each, price in prices.items()):
            problems.append("%s has neuron_prices that are not a mapping from a model to a positive whole price" % name)
        if not any(isinstance(limit, dict) and limit.get("unit") == "neurons" for limit in entry.get("limits") or []):
            problems.append("%s has neuron_prices and no limit in neurons" % name)
    return problems


def free_quota_problems(data, repository=ROOT):
    """What is wrong with the shape of the free quotas file: the provider each entry names, its scope, source, day and
    limits, and that no provider of PROVIDER_COLOURS is left out."""
    if not isinstance(data, dict) or set(data) != {"providers", "paid"}:
        return ["the file has exactly the keys providers and paid"]
    providers, paid = data["providers"], data["paid"]
    if not isinstance(providers, dict) or not isinstance(paid, dict):
        return ["providers and paid are mappings"]
    problems = []
    for name in PROVIDER_COLOURS:
        if (name in providers) == (name in paid):
            problems.append("%s is in %s: a provider is in one of providers and paid" % (
                name, "both" if name in providers else "neither"))
    for name in [*providers, *paid]:
        if name not in PROVIDER_COLOURS:
            problems.append("%s is no provider of PROVIDER_COLOURS" % name)
    for name, reason in paid.items():
        if not isinstance(reason, str) or not reason.strip():
            problems.append("%s is paid with no reason" % name)
    for name, entry in providers.items():
        problems += entry_problems(name, entry, repository)
    return problems


def read_free_quotas(path=FREE_QUOTAS):
    """(the file's document or None, its problems)."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        return None, ["%s is unreadable (%s)" % (path.name, error.__class__.__name__)]
    problems = free_quota_problems(data)
    return (None if problems else data), problems


def model_name(entry):
    """What an entry calls its model, without the provider's prefix: the name its quota is filed under."""
    parameters = entry.get("litellm_params") if isinstance(entry.get("litellm_params"), dict) else {}
    model = parameters.get("model")
    return model.split("/", 1)[1] if isinstance(model, str) and "/" in model else model


def routed_models(entries):
    """{provider: the models its entries call}, for each provider that has an entry. Two levels of one model are two
    entries of one model, which share its counter."""
    models = collections.defaultdict(set)
    for entry in entries:
        name = provider_of(entry)
        if name is not None:
            models[name].add(model_name(entry))
    return {name: sorted(found, key=str) for name, found in models.items()}


def limit_words(limit):
    return "%s %s par %s" % (number(limit["amount"]), UNIT_WORDS[limit["unit"]], PERIOD_WORDS[limit["period"]])


def limit_certainty(limit, entry):
    """(certainty, why) of a limit: its own, else its entry's, else what its period gives."""
    for holder in (limit, entry):
        if "certainty" in holder:
            return holder["certainty"], holder["why"]
    kind = "quota" if limit.get("period") in ("day", "month") else "rate"
    return "guaranteed", DERIVED_WHY[kind] % PERIOD_WORDS[limit["period"]]


def daily_figures(limits, entry):
    """What a counter allows in a day, for requests and for tokens: the smallest of its daily limit, its hourly one for
    24 hours and its one a minute for 1 440 minutes, as {unit: (amount, certainty, why, guaranteed amount)}, where the
    certainty and the why are those of the limit that holds, and the guaranteed amount is the whole of it or nothing."""
    found = {}
    for limit in limits:
        if limit["unit"] in ("requests", "tokens") and limit["period"] in RATE_FACTORS:
            amount = limit["amount"] * RATE_FACTORS[limit["period"]]
            if limit["unit"] not in found or amount < found[limit["unit"]][0]:
                certainty, why = limit_certainty(limit, entry)
                found[limit["unit"]] = (amount, certainty, why, amount if certainty == "guaranteed" else 0)
    return found


def context_windows(entries):
    """{(provider, model): the smallest "max_input_tokens" of its entries}, for the models whose entry states one."""
    windows = {}
    for entry in entries:
        info = entry.get("model_info") if isinstance(entry.get("model_info"), dict) else {}
        key = (provider_of(entry), model_name(entry))
        if key[0] is not None and compose.positive_int(info.get("max_input_tokens")):
            windows[key] = min(windows.get(key, info["max_input_tokens"]), info["max_input_tokens"])
    return windows


def counter_limits(entry, model):
    """The limits of the counter "model" spends: a counter of a model takes the model's own where the file names it, else
    the provider's; any other counter is the provider's. None where the file gives a model of a provider no figure."""
    if entry["scope"] == "model":
        return entry.get("models", {}).get(model, entry.get("limits"))
    return entry["limits"]


def counter_daily(name, model, limits, entry, windows):
    """daily_figures of one counter, where of a token rate that the model's own requests per day keep from being reached
    only those requests times the model's context window are guaranteed. "model" is None for a counter that is not a
    model's, which no window bounds."""
    found = daily_figures(limits, entry)
    if "tokens" in found and "requests" in found and (name, model) in windows:
        bound = found["requests"][0] * windows[(name, model)]
        if found["tokens"][0] > bound and found["tokens"][3]:
            found["tokens"] = (found["tokens"][0], "guaranteed", CAP_WHY, bound if found["requests"][3] else 0)
    return found


def neuron_tokens(entry, models):
    """(tokens, guaranteed tokens, why, (neurons, model, price, priced models)) the daily neurons of a provider are worth at
    the input price of the dearest of "models" that has one, or None where it has no such limit or no such price."""
    prices = {model: price for model, price in entry.get("neuron_prices", {}).items() if model in models}
    neurons = [limit for limit in entry.get("limits") or [] if limit["unit"] == "neurons" and limit["period"] == "day"]
    if not (neurons and prices):
        return None
    dearest = max(prices, key=lambda model: (prices[model], model))
    tokens = neurons[0]["amount"] * 1000000 // prices[dearest]
    certainty, why = limit_certainty(neurons[0], entry)
    return tokens, tokens if certainty == "guaranteed" else 0, why, (neurons[0]["amount"], dearest, prices[dearest], len(prices))


def capacity(data, entries):
    """The free capacity of each provider that has an entry, and the totals, each as a maximum and the part of it that is
    guaranteed. A counter of an account or an address is counted once and one of a model for each model the template
    routes; a model with no figure is listed. A rate counts as the day it would fill if the stack ran round the clock,
    but of a token rate that the model's own requests per day keep from being reached only those requests times the
    model's context window are guaranteed and the rest is variable; a monthly amount is kept as it is, and neurons are told in tokens at the dearest price of a
    routed model that has one."""
    routed = routed_models(entries)
    windows = context_windows(entries)
    rows = []
    for name, entry in data["providers"].items():
        if name not in routed:
            continue
        figures = [(model, counter_limits(entry, model)) for model in (routed[name] if entry["scope"] == "model" else [None])]
        total = {"requests": None, "tokens": None}
        sure = {"requests": 0, "tokens": 0}
        whys = {"requests": [], "tokens": []}
        apart, unknown, unlimited, unfigured = [], False, False, []
        for model, limits in figures:
            if limits is None:
                unfigured.append(model)
                continue
            found = counter_daily(name, model, limits, entry, windows)
            for unit, (amount, certainty, why, guaranteed) in found.items():
                total[unit] = (total[unit] or 0) + amount
                sure[unit] += guaranteed
                if why not in whys[unit]:
                    whys[unit].append(why)
            for limit in limits:
                if limit["unit"] == "unknown":
                    unknown = True
                elif limit["unit"] == "none":
                    unlimited = True
                elif limit["unit"] in ("neurons", "usd_credit") or (
                        limit["unit"] in ("requests", "tokens") and limit["period"] == "month"):
                    if limit_words(limit) not in apart:
                        apart.append(limit_words(limit))
        conversion = None
        neurons = neuron_tokens(entry, routed[name])
        if neurons:
            total["tokens"] = (total["tokens"] or 0) + neurons[0]
            sure["tokens"] += neurons[1]
            whys["tokens"].append(neurons[2])
            conversion = neurons[3]
        if not (whys["requests"] or whys["tokens"]) and "why" in entry:
            whys["requests"].append(entry["why"])
        rows.append({"name": name, "scope": entry["scope"], "models": len(figures), "unfigured": unfigured,
                     "requests": total["requests"], "tokens": total["tokens"], "sure": sure, "whys": whys,
                     "conversion": conversion, "apart": apart, "unknown": unknown, "unlimited": unlimited,
                     "source": entry["source"], "read": entry["read"], "note": entry.get("note")})
    return {"rows": rows, "paid": list(data["paid"]),
            "requests": sum(row["requests"] or 0 for row in rows), "tokens": sum(row["tokens"] or 0 for row in rows),
            "sure_requests": sum(row["sure"]["requests"] for row in rows),
            "sure_tokens": sum(row["sure"]["tokens"] for row in rows),
            "read": max([row["read"] for row in rows], default=None)}


def french_day(day):
    return datetime.date.fromisoformat(day).strftime("%d/%m/%Y")


def total(value):
    """A total as a figure, where nothing is not a missing figure but a zero."""
    return number(value) if value else "0"


def source_cell(source):
    match = DOCUMENT_SOURCE.fullmatch(source)
    if match:
        return "[registre](%s#%s)" % (match.group("file"), match.group("anchor"))
    return "[%s](%s)" % (urllib.parse.urlsplit(source).netloc, source)


def chart_top(value):
    """The top of the axis of the chart: the largest bar rounded up to its first digit."""
    scale = 10 ** (len(str(value)) - 1)
    return -(-value // scale) * scale


def why_cell(row):
    """The reasons of a row, each said once with the figures it explains: 'requêtes et jetons : ...'."""
    grouped = {}
    for unit, label in (("requests", "requêtes"), ("tokens", "jetons")):
        for why in row["whys"][unit]:
            grouped.setdefault(why, []).append(label)
    if len(grouped) == 1 and not row["requests"] and not row["tokens"]:
        return next(iter(grouped))
    return " ; ".join("%s : %s" % (" et ".join(labels), why) for why, labels in grouped.items())


def capacity_section(cap, history=None):
    """The section of the catalogue, without its heading: the totals as a maximum and its guaranteed part, a chart of the
    maximum of requests a day of each provider, a row for each provider and the paid ones."""
    rows = cap["rows"]
    totals = table(("Mesure", "Par jour", "Par semaine (× %d)" % DAYS_PER_WEEK, "Par mois (× %d)" % DAYS_PER_MONTH),
                   [(label, total(cap[key]), total(cap[key] * DAYS_PER_WEEK), total(cap[key] * DAYS_PER_MONTH))
                    for label, key in (("Requêtes, jusqu'à", "requests"), ("dont requêtes garanties", "sure_requests"),
                                       ("Jetons, jusqu'à", "tokens"), ("dont jetons garantis", "sure_tokens"))])
    bars = sorted((row for row in rows if row["requests"]), key=lambda row: (-row["requests"], row["name"]))
    # Bars lying down, so that each provider's name has a line of its own instead of overlapping its neighbours'.
    config = {"themeVariables": {"xyChart": {"plotColorPalette": CHART_COLOURS[0]}},
              "xyChart": {"chartOrientation": "horizontal", "width": CHART_WIDTH}}
    chart = "\n".join([
        "```mermaid", "%%%%{init: %s}%%%%" % json.dumps(config, sort_keys=True), "xychart-beta",
        '    title "Requêtes gratuites par jour et par fournisseur, au maximum"',
        "    x-axis [%s]" % ", ".join('"%s"' % provider_label(row["name"]) for row in bars),
        '    y-axis "requêtes par jour" 0 --> %d' % chart_top(max(row["requests"] for row in bars)),
        "    bar [%s]" % ", ".join(str(row["requests"]) for row in bars), "```"]) if bars else ""

    def how(row):
        found = []
        if row["scope"] == "model":
            found.append("%d modèles routés%s" % (row["models"], ", dont %d sans chiffre" % len(row["unfigured"])
                                                   if row["unfigured"] else ""))
        if row["conversion"]:
            neurons, model, price, priced = row["conversion"]
            found.append("%s « neurons » au prix d'entrée de `%s`, le plus cher des %d modèles routés qui en ont un "
                         "(%s par million de jetons)" % (number(neurons), model, priced, number(price)))
        return " ; ".join(found)

    def other(row):
        found = list(row["apart"])
        if row["unknown"]:
            found.append("limite inconnue")
        if row["unlimited"]:
            found.append("aucune limite annoncée")
        if row["note"]:
            found.append(row["note"])
        return " ; ".join(found)

    def figure(row, unit, sure):
        if not row[unit]:
            return NO_VALUE
        return total(row["sure"][unit] if sure else row[unit] - row["sure"][unit])

    detail = table(("Fournisseur", "Compteur", "Requêtes par jour garanties", "Requêtes par jour variables",
                    "Jetons par jour garantis", "Jetons par jour variables", "Garanti ou variable, pourquoi", "Calcul",
                    "À part, non additionné", "Lu le", "Page"),
                   [(provider_name(row["name"]), SCOPES[row["scope"]], figure(row, "requests", True),
                     figure(row, "requests", False), figure(row, "tokens", True), figure(row, "tokens", False),
                     why_cell(row) or NO_VALUE, how(row), other(row), french_day(row["read"]), source_cell(row["source"]))
                    for row in rows])
    paid = ", ".join(provider_name(name) for name in cap["paid"])
    return (
        "Ce que la pile offre gratuitement, tel que les pages des fournisseurs le disent, avec le jour de leur lecture. "
        "%s\n\n"
        "La pile donne accès jusqu'à ces totaux, et chaque chiffre dit s'il est garanti ou variable. **Garanti** veut "
        "dire connu avec une bonne certitude, sauf changement du fournisseur : ce n'est pas un engagement de sa part. "
        "C'est toute limite que le fournisseur énonce pour notre compte, sur une page publique ou sur celle du compte, "
        "y compris un débit par minute ou par heure ramené à 24 h (la capacité est là, seul son usage suppose que la pile "
        "tourne sans arrêt), une limite par adresse IP (la pile n'en a qu'une) et une offre temporaire, dont les chiffres "
        "d'aujourd'hui sont repris et mis à jour plus tard. **Variable** ne vaut que dans trois cas : un fournisseur qui "
        "dit lui-même que sa limite change selon le modèle ou la charge, la part d'un débit de jetons que les requêtes du "
        "même modèle empêchent d'atteindre (seules les requêtes par jour × la fenêtre de contexte du modèle sont "
        "garanties), et un chiffre dont sa propre source dit qu'il peut ne pas être le nôtre. La raison de chacun est dans "
        "la colonne « Garanti ou variable, pourquoi ».\n\n"
        "Les totaux sont calculés comme si la pile tournait 24 h sur 24 : une limite par minute vaut 1 440 minutes, une "
        "limite par heure 24 heures, et là où un modèle en a plusieurs c'est la plus petite qui tient. Un compteur de "
        "compte ou d'adresse IP compte une fois, un compteur de modèle pour chaque modèle que le modèle de "
        "configuration route. Un quota mensuel est donné tel quel, à part. Les « neurons » de Cloudflare sont dits en "
        "jetons au prix d'entrée du modèle routé le plus cher qui en a un, donc au plus bas. Une limite que nulle page ne "
        "donne reste inconnue et n'est pas comptée. Le graphique montre le maximum de chaque fournisseur, garanti et "
        "variable ensemble. Les chiffres viennent de "
        "`.github/LiteLLM_free_quotas.yaml`, que `%s` additionne ; ils se changent là, avec le jour de la page lue.\n\n"
        "%s%s\n\n%s\n\n%s\n\nPayants, sans palier gratuit : %s.\n"
    ) % (capacity_summary(cap), COMMAND, totals, evolution(history, [
        pair_chart(history, ("capacity", "requests"), ("capacity", "sure_requests"), "Requêtes gratuites par jour",
                   "requêtes par jour", CAPACITY_NOTE),
        pair_chart(history, ("capacity", "tokens"), ("capacity", "sure_tokens"), "Jetons gratuits par jour, en millions",
                   "millions de jetons par jour", CAPACITY_NOTE, scale=1e6)]), chart, detail, paid)


def capacity_summary(cap):
    """The one dated line. The date is the newest day a page was read, never the day of the run, so that the same sources
    give the same bytes on any day."""
    if not cap["read"]:
        return "Aucun fournisseur gratuit n'est routé."
    sections = []
    silent = [provider_label(row["name"]) for row in cap["rows"] if row["unlimited"]]
    if silent:
        sections.append("sans limite annoncée : %s" % ", ".join(silent))
    unknown = [provider_label(row["name"]) for row in cap["rows"] if row["unknown"]]
    if unknown:
        sections.append("chiffre inconnu : %s" % ", ".join(unknown))
    monthly = ["%s de %s" % (words, provider_label(row["name"])) for row in cap["rows"] for words in row["apart"]
               if words.endswith(" par mois")]
    if monthly:
        sections.append("par mois : %s" % ", ".join(monthly))
    return ("Au %s, la pile donne accès jusqu'à %s requêtes par jour (dont %s garanties ; %s par mois, dont %s garanties) "
            "et %s jetons par jour (dont %s garantis)%s." % (
                french_day(cap["read"]), total(cap["requests"]), total(cap["sure_requests"]),
                total(cap["requests"] * DAYS_PER_MONTH), total(cap["sure_requests"] * DAYS_PER_MONTH),
                total(cap["tokens"]), total(cap["sure_tokens"]),
                (" ; à part : " + " ; ".join(sections)) if sections else ""))


def difference(name, committed, wanted):
    """The first lines of the unified difference between a committed file and what the sources produce."""
    found = list(difflib.unified_diff(committed.splitlines(), wanted.splitlines(), "%s (committed)" % name,
                                      "%s (generated)" % name, lineterm="", n=0))
    return "\n".join(found[:14] + (["... (%d more lines)" % (len(found) - 14)] if len(found) > 14 else []))


def capacity_link_problems(texts):
    """The documents that must point at the section of the catalogue and do not. "texts" is {path: text}."""
    return ["%s has no link to %s, where the free capacity is written" % (path, CAPACITY_LINK)
            for path, text in sorted(texts.items()) if CAPACITY_LINK not in text]


# ------------------------------------------------------------------------------------------------
# The check
# ------------------------------------------------------------------------------------------------

def levels_link_problem(text):
    """Why the document of the routes no longer points at the section of the catalogue that lists the levels with no
    measured delay, or None."""
    if text is None or UNFIGURED_LINK not in text:
        return "%s has no link to %s, where the levels fixed with no measured delay are listed" % (LIMITS_FILE, UNFIGURED_LINK)
    return None


def routage_problem(text):
    """Why the document that holds the free limits of the providers no longer has the heading the catalogue links to,
    or None."""
    if text is None or ("\n## %s\n" % LIMITS_HEADING) not in "\n" + text:
        return "%s has no heading \"%s\", which docs/CATALOG.md links to" % (LIMITS_FILE, LIMITS_HEADING)
    return None


BADGE = re.compile(r"img\.shields\.io/badge/([^)\s?]+?)-([0-9A-Fa-f]{6})(?![0-9A-Za-z])")
DOCUMENTS = ("README.md", "docs/*.md")


def badge_label(raw):
    """The name a badge shows, read back from its address the way the badge service reads it: "%20" is a space, and
    "--" and "__" are the "-" and "_" that "badge" doubles."""
    return urllib.parse.unquote(raw).replace("--", "-").replace("__", "_")


def badge_problems(texts):
    """One line for each provider badge, in any of the documents, whose colour is not the one of PROVIDER_COLOURS.
    "texts" is {path: text}. A badge of a name the table does not know is not a provider badge and is not read: the
    README has badges of its own."""
    wanted = {}
    for name, colour in PROVIDER_COLOURS.items():
        wanted[provider_label(name)] = colour
        wanted[name] = colour
    found = []
    for path, text in sorted(texts.items()):
        for number, line in enumerate(text.splitlines(), 1):
            for raw, colour in BADGE.findall(line):
                label = badge_label(raw)
                if label in wanted and colour.upper() != wanted[label].upper():
                    found.append("%s:%d: the badge of %s is %s, and PROVIDER_COLOURS says %s"
                                 % (path, number, label, colour.upper(), wanted[label]))
    return found


ROW_CELL = re.compile(r"!\[([^\]]+)\]\[badge-(\w+)\]( \([^()]+\))?")


def routing_cell_problems(cells, text):
    """One line for each provider cell the drift run writes in a router table that is not the form the document gives
    every other row: the badge alone, labelled with the display name, referenced by the provider's key, with what is
    not part of the name in parentheses, and whose reference the document defines. "cells" is the drift script's
    PROVIDER_ROUTING_CELLS, "text" docs/ROUTING.md."""
    found = []
    for provider, cell in sorted(cells.items()):
        read = ROW_CELL.fullmatch(cell)
        if read is None:
            found.append("the cell of %s, %r, is not a badge followed by what is not part of its name" % (provider, cell))
        elif read.group(1) != provider_label(read.group(2)):
            found.append("the cell of %s is labelled %r, and the display name of %s is %r"
                         % (provider, read.group(1), read.group(2), provider_label(read.group(2))))
        else:
            defined = re.search(r"^\[badge-%s\]: https://img\.shields\.io/badge/\S+?-([0-9A-Fa-f]{6})$" % re.escape(read.group(2)), text, re.M)
            if defined is None:
                found.append("the cell of %s names the badge %s, which docs/ROUTING.md does not define" % (provider, read.group(2)))
            elif read.group(2) not in PROVIDER_COLOURS and defined.group(1).upper() != NEUTRAL:
                found.append("the badge %s of docs/ROUTING.md is not grey, and PROVIDER_COLOURS has no colour for it" % read.group(2))
    return found


def documents_linking():
    """{path: text} of the documents that point at the free capacity, read from this repository."""
    paths = (ROOT / "README.md", ROOT / "docs" / "PROVIDERS.md")
    return {str(path.relative_to(ROOT)): path.read_text(encoding="utf-8") for path in paths}


def documents():
    """{path: text} of the README and of every document of docs/, read from this repository."""
    paths = [ROOT / "README.md"] + sorted((ROOT / "docs").glob("*.md"))
    return {str(path.relative_to(ROOT)): path.read_text(encoding="utf-8") for path in paths}


def check(template_text, contracts, scores, committed, quotas, history):
    """(status, message) of a committed catalogue (None when absent) against what the sources produce: 0 when it is
    that, 1 when it is not, 2 when the sources cannot be read. "scores" is the document of the figures file, which
    the caller has already held to its shape, and "history" that of the history file, held to its shape too (None when
    the file does not exist). The newest point of the history has to be what these sources measure, which is what keeps
    a history written by anyone true of the day it lands; the days before it are the gate's to keep, since no source
    can say what they were. Nothing here depends on the day the check runs."""
    if history is None:
        return 1, ("%s does not exist. Write it with `%s` and commit it with the catalogue." % (HISTORY_NAME, COMMAND))
    try:
        wanted = build(template_text, contracts, scores, quotas, history)
        point = metrics(template_text, contracts, scores, quotas)
    except (drift.RenderError, yaml.YAMLError) as error:
        return 2, "The template cannot be read: %s" % error
    newest = max(history["days"])
    if history["days"][newest] != point:
        return 1, ("The newest point of %s, that of %s, is not what the template, the router contracts, the figures and the "
                   "free quotas measure. Run `%s` and commit the result in the same commit as the change.\n\n%s" % (
                       HISTORY_NAME, newest, COMMAND, difference(HISTORY_NAME, history_text(history["days"][newest]),
                                                                 history_text(point))))
    if committed is None:
        return 1, "docs/CATALOG.md does not exist. Write it with `%s` and commit it." % COMMAND
    if committed == wanted:
        return 0, ""
    return 1, ("docs/CATALOG.md is not what the template, the router contracts and the figures produce. It is "
               "generated: run `%s` and commit the result in the same commit as the change.\n\n%s"
               % (COMMAND, difference("docs/CATALOG.md", committed, wanted)))


# ------------------------------------------------------------------------------------------------
# The ladder: every chat entry and the reference models on the scale of the intelligence index
# ------------------------------------------------------------------------------------------------

# "docs/ladder.html" draws, on one ruler, every chat entry of the gateway, the free ones on the left and the paid ones on
# the right, beside the models of the creators of "REFERENCE_CREATORS" that the gateway does not route, read by the daily
# run into the figures file. The page is written by hand and served by GitHub Pages from "docs/"; what it shows is
# "docs/ladder.json", written here from the same sources as the catalogue, so that the page is regenerated in every
# commit that changes one, the drift run's pull requests included. The data file holds nothing the page would read as
# code: names of plain characters, numbers and days, which the page writes with textContent and never as HTML.
LADDER = ROOT / "docs" / "ladder.json"
LADDER_NAME = "docs/ladder.json"
LADDER_PAGE = ROOT / "docs" / "ladder.html"
LADDER_PAGE_NAME = "docs/ladder.html"
LADDER_URL = "https://dragnix-tigerblue77.github.io/AI-Docker-stack-Ansible-deployment/ladder.html"
LADDER_LINE = ("L'[échelle des modèles](%s) place chaque entrée de conversation de la passerelle, gratuite à gauche et "
               "payante à droite, à côté des modèles payants de Google, d'OpenAI et d'Anthropic qu'elle ne sert pas, sur "
               "la règle de l'indice d'intelligence, avec les seuils des routeurs." % LADDER_URL)
# The routers whose rows say which figure places an entry, in the order their figure is taken: the chat routers ranked on
# the intelligence index, then those ranked on code, whose rows carry the index too.
LADDER_ROUTERS = ("pro", "flash", "flash-lite", "fiction", "paid", "code", "code-agent")
# What the page must not do with a source's text, and the one file it reads: checked on the page as committed, which no
# drift pull request may change, so that a later edit that brings one back is refused.
LADDER_PAGE_SINKS = re.compile(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\s*\(|new\s+Function|"
                               r"setAttribute\(\s*['\"]on|<script[^>]*\bsrc\s*=|<link[^>]*\bstylesheet\b(?![^>]*fonts\.googleapis\.com)")
LADDER_PAGE_DATA = 'fetch("ladder.json"'


def router_thresholds(scores):
    """{short router id: its threshold} of the figures file, the one place its key is read."""
    found = scores.get(drift.SCORE_THRESHOLDS) if isinstance(scores, dict) else None
    return found if isinstance(found, dict) else {}


def calibration_points(contracts):
    """The points of the calibration of the capabilities index on the intelligence index, as the contracts declare them,
    or [] when they declare none that can be read."""
    block = contracts.get("fallback_index") if isinstance(contracts.get("fallback_index"), dict) else {}
    points = block.get("points")
    if not isinstance(points, list) or len(points) < 2 or any(
            not isinstance(point, list) or len(point) != 2 or any(drift.figure(item) is None for item in point)
            for point in points):
        return []
    return [[float(low), float(high)] for low, high in points]


def estimated_index(eci, points):
    """The capabilities index "eci" on the scale of the intelligence index, or None: below the calibration the line is
    clamped at 0, which places nothing, so a model there is left off the ruler rather than drawn on its foot."""
    if drift.figure(eci) is None or not points:
        return None
    value = round(drift.eci_to_index(eci, points), 2)
    return value if value > 0 else None


def ladder_estimate(figures, points, arena):
    """(index, how) of an entry the cascades do not place: the index of Artificial Analysis, else the capabilities index
    or the arena rating converted, said estimated, else (None, None)."""
    if drift.figure(figures.get("aa_index")) is not None:
        return figures["aa_index"], "measured"
    if estimated_index(figures.get("epoch_eci"), points) is not None:
        return estimated_index(figures["epoch_eci"], points), "estimated"
    if arena is not None and arena > 0:
        return round(arena, 2), "estimated"
    return None, None


def ladder_entry_figures(template_text, contracts, scores):
    """{entry: (index, how, first answer)} of the entries the computation that orders the cascades places, from the first
    router of LADDER_ROUTERS whose row gives an index: the figure that ranks the chat cascades, as the routing document
    shows it."""
    explain = {}
    try:
        cascade_order.cascade_orders(template_text, contracts, scores, explain)
    except cascade_order.OrderError:
        return {}
    found = {}
    for router in LADDER_ROUTERS:
        for name, facts in (explain.get(router) or {}).items():
            row = facts.get("row") if isinstance(facts, dict) else None
            if (name not in found and isinstance(row, dict) and row.get("intelligence") is not None
                    and (row["intelligence"] > 0 or not row.get("estimated"))):
                found[name] = (round(row["intelligence"], 2), "estimated" if row.get("estimated") else "measured",
                               row.get("first_answer"))
    return found


def match_key(name):
    """A model's name as two sources spell it alike: "Gemini 2.5 Flash (Sep '25)" and "Gemini 2.5 Flash (Sep 2025)" are
    one model, and so are "Sept 2024" and "September 2024"."""
    text = re.sub(r"'(\d\d)\b", r"20\1", str(name).lower())
    text = re.sub(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*", r"\1", text)
    return drift.squash(text)


def entry_is_paid(entry):
    """Whether the entry's provider has no free tier, as the compose check's table says: such an entry sits in no cascade
    but the paid one."""
    variable = compose.LITELLM_PROVIDERS.get(provider_of(entry))
    row = compose.LITELLM_FREE_API_TIER.get(variable)
    return isinstance(row, tuple) and row[0] is False


def ladder_point(**fields):
    """A point of the page with every field it reads, None where nothing gives one."""
    point = dict.fromkeys(("name", "model", "level", "served", "side", "index", "how", "provider", "creator", "group",
                           "routers", "first_answer", "speed", "price_input", "price_output", "release", "eci", "window",
                           "quota"))
    point.update(fields)
    point["routers"] = point["routers"] or []
    return point


# What a model id may name in front of the model as its maker: plain characters, so that the page can show it as it is.
VENDOR = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}")


def vendor_of(entry):
    """The organisation the model id of an entry names in front of the model ("openai" of "groq/openai/gpt-oss-120b"), or
    None. The first part is LiteLLM's prefix; a part that starts with "@" is a route of the provider's own, and so is the
    part OmniRoute writes first ("auto/best-free", "ddgw/gpt-5.4-mini"); "~" marks an alias of OpenRouter's."""
    parameters = entry.get("litellm_params") if isinstance(entry.get("litellm_params"), dict) else {}
    model = parameters.get("model")
    parts = [part.lstrip("~") for part in model.split("/")[1:] if not part.startswith("@")] if isinstance(model, str) else []
    if provider_of(entry) == "OmniRoute":
        parts = parts[1:]
    return parts[-2] if len(parts) >= 2 and VENDOR.fullmatch(parts[-2]) else None


def vendor_creators(pairs, known):
    """{vendor: the creator it stands for}, read from the data and never written by hand: the creator the sources give
    most of the entries whose id names that vendor, else the known name, or the shorter vendor's, that its own starts once
    both are squashed ("meta-llama" is Meta), else the vendor as the id writes it, capitalised. "pairs" are (vendor,
    creator or None), and "known" the names of creators and of providers."""
    taught = collections.defaultdict(collections.Counter)
    for vendor, creator in pairs:
        if vendor and creator:
            taught[vendor][creator] += 1
    found = {}
    for vendor in sorted({vendor for vendor, _ in pairs if vendor}, key=lambda vendor: (len(drift.squash(vendor)), vendor)):
        if taught[vendor]:
            found[vendor] = min(taught[vendor], key=lambda creator: (-taught[vendor][creator], creator))
            continue
        key = drift.squash(vendor)
        matches = [name for name in set(known) | set(found.values())
                   if len(drift.squash(name)) >= 3 and key.startswith(drift.squash(name))]
        found[vendor] = (min(matches, key=lambda name: (-len(drift.squash(name)), name)) if matches
                         else vendor[:1].upper() + vendor[1:])
    return found


def entry_creators(entries, creators, provider_names):
    """{entry: (its creator, the route that gave it)}: "source" where a record the entry is linked to names its creator
    ("creators", by entry), else "id" where its model id names a vendor (vendor_creators), else "provider", its provider."""
    vendors = {name: vendor_of(entry) for name, entry in entries.items()}
    names = vendor_creators([(vendors[name], creators.get(name)) for name in entries],
                            set(creators.values()) | {provider_label(name) for name in PROVIDER_COLOURS})
    found = {}
    for name in entries:
        if creators.get(name):
            found[name] = (creators[name], "source")
        elif vendors[name]:
            found[name] = (names[vendors[name]], "id")
        else:
            found[name] = (provider_names[name], "provider")
    return found


def quota_words(limits):
    """The limits of a counter in words, as the capacity section says them."""
    words = []
    for limit in limits or []:
        if limit["unit"] == "unknown":
            words.append("limite inconnue")
        elif limit["unit"] == "none":
            words.append("aucune limite annoncée")
        else:
            words.append(limit_words(limit))
    return ", ".join(words) or "aucun chiffre pour ce modèle"


def entry_quota(quotas, entry, routed, windows):
    """What the free counter an entry spends gives it in a day, by the rules of the capacity section, or None where the
    quotas file has no row for its provider: {"tokens", "sure": its guaranteed part, "ceiling", "shared", "limits",
    "read"}. A counter of an account or an address is shared by every model the template routes to that provider, and
    the whole of it is the entry's when the others are idle. A counter stated only in requests gives no tokens, so
    "tokens" is then a ceiling, its requests a day times the entry's context window, with no guaranteed part; a counter
    with neither gives none."""
    name, model = provider_of(entry), model_name(entry)
    quota = (quotas or {}).get("providers", {}).get(name)
    if not isinstance(quota, dict):
        return None
    limits = counter_limits(quota, model)
    found = counter_daily(name, model if quota["scope"] == "model" else None, limits, quota, windows) if limits else {}
    info = entry.get("model_info") if isinstance(entry.get("model_info"), dict) else {}
    window = info.get("max_input_tokens") if compose.positive_int(info.get("max_input_tokens")) else None
    neurons = neuron_tokens(quota, routed.get(name, []))
    tokens, sure, ceiling = None, None, False
    if "tokens" in found:
        tokens, sure = found["tokens"][0], found["tokens"][3]
    elif neurons:
        tokens, sure = neurons[0], neurons[1]
    elif "requests" in found and window:
        tokens, sure, ceiling = found["requests"][0] * window, 0, True
    return {"tokens": tokens, "sure": sure, "ceiling": ceiling,
            "shared": len(routed.get(name, [])) if quota["scope"] != "model" else 1, "limits": quota_words(limits),
            "read": quota["read"]}


def ladder(template_text, contracts, scores, quotas=None):
    """The document of "docs/ladder.json": the days the sources were read, the calibration, the thresholds of the
    routers on the index, the cascade of each router an entry is in, and one point per chat entry and per reference
    model the gateway does not route."""
    document = rendered_document(template_text)
    entries = [entry for entry in (document.get("model_list") or []) if isinstance(entry, dict)]
    contracts = contracts if isinstance(contracts, dict) else {}
    mappings = contracts.get("models") if isinstance(contracts.get("models"), dict) else {}
    figures = scores.get("entries") if isinstance(scores.get("entries"), dict) else {}
    reference = scores.get(drift.SCORE_REFERENCE) if isinstance(scores.get(drift.SCORE_REFERENCE), dict) else {}
    analysis = reference.get("artificial_analysis") or {}
    epoch = reference.get("epoch") or {}
    points = calibration_points(contracts)
    placed = ladder_entry_figures(template_text, contracts, scores)
    arena, _ = drift.arena_estimates(figures, [entry.get("model_name") for entry in entries])
    lists = orders(document)
    found = []
    served_slugs, served_models = set(), set()
    chat = {entry["model_name"]: entry for entry in entries
            if isinstance(entry.get("model_name"), str) and mode_of(entry) is None and entry["model_name"] != "Auto"}
    epoch_by_key = {match_key(record["name"]): record for record in epoch.values() if isinstance(record, dict)}
    held = scores.get(drift.SCORE_CREATORS) if isinstance(scores.get(drift.SCORE_CREATORS), dict) else {}
    linked = {}
    for name in chat:
        mapping = mappings.get(name) if isinstance(mappings.get(name), dict) else {}
        record = analysis.get(mapping["slug"].lower()) if isinstance(mapping.get("slug"), str) else None
        twin = epoch_by_key.get(match_key(mapping["eci"])) if isinstance(mapping.get("eci"), str) else None
        linked[name] = held.get(name) or (record or {}).get("creator") or (twin or {}).get("creator")
    makers = entry_creators(chat, {name: creator for name, creator in linked.items() if isinstance(creator, str)},
                            {name: provider_label(provider_of(entry)) for name, entry in chat.items()})
    routed, windows = routed_models(entries), context_windows(entries)
    for name, entry in chat.items():
        mapping = mappings.get(name) if isinstance(mappings.get(name), dict) else {}
        own = figures.get(name) if isinstance(figures.get(name), dict) else {}
        index, how, first = placed.get(name) or (ladder_estimate(own, points, arena.get(name)) + (None,))
        slug_name = mapping["slug"].lower() if isinstance(mapping.get("slug"), str) else None
        record = analysis.get(slug_name) if slug_name else None
        record = record if isinstance(record, dict) else {}
        if slug_name:
            served_slugs.add(slug_name)
        if isinstance(mapping.get("eci"), str):
            served_models.add(match_key(mapping["eci"]))
        level = mapping.get("level") if mapping.get("level") in drift.LEVEL_ORDER else None
        info = entry.get("model_info") if isinstance(entry.get("model_info"), dict) else {}
        side = "paid" if entry_is_paid(entry) else "free"
        found.append(ladder_point(
            name=name, model=record.get("name") or mapping.get("eci"), level=level, served=True,
            side=side, index=index, how=how, provider=provider_label(provider_of(entry)), creator=makers[name][0],
            window=info.get("max_input_tokens") if compose.positive_int(info.get("max_input_tokens")) else None,
            quota=entry_quota(quotas, entry, routed, windows) if side == "free" else None,
            group=next((group for group in groups_of(entry) if group in ("Private-Data", "Public-Data-Only")), None),
            routers=[public for public in drift.ROUTER_OF_PUBLIC_NAME if name in (lists.get(public) or [])],
            first_answer=own.get("aa_first_answer_seconds", first), speed=record.get("aa_tokens_per_second"),
            price_input=record.get("aa_price_input"), price_output=record.get("aa_price_output"),
            release=record.get("release"), eci=own.get("epoch_eci")))
    families = set()
    for slug_name in sorted(analysis):
        record = analysis[slug_name]
        if not isinstance(record, dict):
            continue
        families.add(match_key(record["name"]))
        if slug_name in served_slugs:
            continue
        model = epoch_by_key.get(match_key(record["name"])) or {}
        index, how = record.get("aa_index"), "measured"
        if index is None:
            index, how = estimated_index(model.get("epoch_eci"), points), "estimated"
        found.append(ladder_point(
            name=record["name"] + (" (%s)" % record["level"] if record.get("level") else ""), model=record["name"],
            level=record.get("level"), served=False, side="paid", index=index, how=how if index is not None else None,
            creator=record["creator"], first_answer=record.get("aa_first_answer_seconds"),
            speed=record.get("aa_tokens_per_second"), price_input=record.get("aa_price_input"),
            price_output=record.get("aa_price_output"), release=record.get("release") or model.get("release"),
            eci=model.get("epoch_eci")))
    for key in sorted(epoch):
        record = epoch[key]
        if not isinstance(record, dict) or match_key(record["name"]) in families | served_models:
            continue
        index = estimated_index(record.get("epoch_eci"), points)
        found.append(ladder_point(name=record["name"], model=record["name"], served=False, side="paid", index=index,
                                  how="estimated" if index is not None else None, creator=record["creator"],
                                  release=record.get("release"), eci=record.get("epoch_eci")))
    found.sort(key=lambda point: (point["index"] is None, -(point["index"] or 0), point["side"], point["name"]))
    contract_routers = contracts.get("routers") if isinstance(contracts.get("routers"), dict) else {}
    thresholds = []
    for router, value in sorted(router_thresholds(scores).items()):
        contract = contract_routers.get(router) if isinstance(contract_routers.get(router), dict) else {}
        block = contract.get("intelligence_threshold") if isinstance(contract.get("intelligence_threshold"), dict) else {}
        if drift.figure(value) is not None and "anchor" in block and drift.anchor_scale(block["anchor"]) == "index":
            thresholds.append({"router": drift.ROUTER_PUBLIC_NAMES.get(router, router), "index": value})
    in_use = {router for point in found for router in point["routers"]}
    return {"sources": {"artificial_analysis": scores.get("artificial_analysis_read"), "epoch": scores.get("epoch_read"),
                        "lmarena": scores.get("lmarena_read")},
            "calibration": points, "thresholds": thresholds,
            "cascades": {router: {member: rank for rank, member in enumerate(lists[router], 1)}
                         for router in drift.ROUTER_OF_PUBLIC_NAME if router in in_use},
            "points": found}


def ladder_text(data):
    """The data file as it is written: one line per key, per point and per member of a cascade with its rank, so that a
    figure that moves is a line that changes and an entry put into a cascade changes no point. Names are never set side by
    side on a line, which a secret scanner reads as a provider's name followed by its key."""
    def line(value):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    rows = [line(point) for point in data["points"]]
    cascades = ['  %s: {\n%s\n  }' % (line(router), ",\n".join("   %s: %d" % (line(member), rank) for member, rank in members.items()))
                for router, members in data["cascades"].items()]
    return ("{\n" + "".join(' "%s": %s,\n' % (key, line(data[key])) for key in ("sources", "calibration", "thresholds"))
            + ' "cascades": {\n' + ",\n".join(cascades) + ("\n" if cascades else "") + " },\n"
            + ' "points": [\n' + ",\n".join("  " + row for row in rows) + ("\n" if rows else "") + " ]\n}\n")


def ladder_page_problems(text):
    """Why the committed page is not one that keeps a source's text from running as code, as a list."""
    if text is None:
        return ["%s does not exist" % LADDER_PAGE_NAME]
    problems = []
    for match in LADDER_PAGE_SINKS.finditer(text):
        problems.append("%s writes HTML or code from a string, or loads a script or a style from elsewhere (\"%s\"): it must "
                        "build its elements and write a source's text with textContent" % (LADDER_PAGE_NAME, match.group(0)[:40]))
    if LADDER_PAGE_DATA not in text:
        problems.append('%s does not read its data from %s' % (LADDER_PAGE_NAME, LADDER_NAME))
    return problems


def ladder_check(template_text, contracts, scores, committed, page, quotas=None):
    """(status, message) of the committed data file (None when absent) and page against what the sources produce."""
    wrong = ladder_page_problems(page)
    if wrong:
        return 1, "\n".join(wrong)
    try:
        wanted = ladder_text(ladder(template_text, contracts, scores, quotas))
    except (drift.RenderError, yaml.YAMLError) as error:
        return 2, "The template cannot be read: %s" % error
    if committed == wanted:
        return 0, ""
    if committed is None:
        return 1, "%s does not exist. Write it with `%s` and commit it." % (LADDER_NAME, COMMAND)
    return 1, ("%s is not what the template, the router contracts and the figures produce. It is generated: run `%s` and "
               "commit the result in the same commit as the change.\n\n%s"
               % (LADDER_NAME, COMMAND, difference(LADDER_NAME, committed, wanted)))


# ------------------------------------------------------------------------------------------------
# Its own verification
# ------------------------------------------------------------------------------------------------

SELFTEST_TEMPLATE = """\
credential_list:
  - {credential_name: gemini, credential_info: {}, credential_values: {api_key: os.environ/GEMINI_API_KEY}}
  - {credential_name: groq, credential_info: {}, credential_values: {api_key: os.environ/GROQ_API_KEY}}
  - {credential_name: aion-labs, credential_info: {}, credential_values: {api_key: os.environ/AION_LABS_API_KEY}}
model_list:
  - model_name: alpha
    model_info: {access_groups: ["LLM"], max_input_tokens: 1048576, max_output_tokens: 65536}
    litellm_params: {model: gemini/alpha, litellm_credential_name: gemini, reasoning_effort: high, rpm: 5, tpm: 250000, rpd: 20}
  - model_name: bravo
    model_info: {access_groups: ["LLM", "Code-Agent"], max_input_tokens: 131072}
    litellm_params: {model: openai/bravo, api_base: "http://egress_relay:8080/kilo/api/v1", api_key: kilo-no-key-needed}
  - model_name: whisper
    model_info: {mode: audio_transcription, access_groups: ["STT"]}
    litellm_params: {model: groq/whisper, litellm_credential_name: groq}
  - model_name: tale
    model_info: {access_groups: ["Fiction"], max_input_tokens: 32768}
    litellm_params: {model: openai/tale, litellm_credential_name: aion-labs}
  - model_name: strange
    model_info: {mode: mystery, access_groups: ["Mystery"]}
    litellm_params: {model: openai/strange, litellm_credential_name: groq}
  - model_name: Auto
    model_info: {access_groups: ["LLM"]}
    litellm_params:
      model: auto_router/complexity_router
      complexity_router_config:
        tiers: {SIMPLE: Auto-Pro, COMPLEX: Auto-Pro}
router_settings:
  fallbacks:
    # 1. PRO -- pure reasoning, multi-step logic. Second sentence, which is not kept.
    - Auto-Pro:
        - bravo
    # 7. TTS -- a purpose that
    # runs over two lines: this is not kept. Nor this.
    - Auto-TTS: []
    - alpha:
        - bravo
  model_group_alias:
    "Auto-Pro": "alpha"
    "Auto-TTS": "whisper"
"""
SELFTEST_CONTRACTS = {
    "routers": {"pro": {"ranking": {"criterion": "intelligence"}, "time_limit": {"none": True},
                        "last_resort": {"members": ["bravo"]}, "requires": ["tools"]},
                "flash-lite": {"ranking": {"criterion": "intelligence"}, "time_limit": {"seconds": 15, "next": "pro"}}},
    "models": {"bravo": {"level": "medium", "slug": "bravo-medium"},
               "alpha": {"slug": "alpha", "level": "high", "eci": "Alpha 1"}},
}
SELFTEST_SCORES = {"artificial_analysis_read": "2026-11-24", "epoch_read": "2026-11-23", "lmarena_read": None,
                   "artificial_analysis_speech_read": None,
                   "entries": {"alpha": {"aa_index": 53.9, "aa_first_answer_seconds": 47.4, "epoch_eci": 166.81,
                                         "epoch_code_position": 9.37},
                               "bravo": {"aa_index": 12.5}}}


def fake_entry(provider, model, mode=None):
    """An entry of the rendered model list, as "provider_of" reads one: its model is "<prefix>/<model>"."""
    entry = {"model_name": model.replace("/", "-"), "litellm_params": {"model": "x/" + model}}
    if provider in compose.LITELLM_PROVIDERS:
        entry["litellm_params"]["api_key"] = "os.environ/" + compose.LITELLM_PROVIDERS[provider]
    else:
        entry["litellm_params"]["api_base"] = compose.LITELLM_KEYLESS_BASES[provider]
    if mode:
        entry["model_info"] = {"mode": mode}
    return entry


def fake_quotas(**providers):
    """A free quotas document in which each provider of PROVIDER_COLOURS is paid but those given, each as
    {scope, limits, models...} (the source and the day are the same for all)."""
    return {"providers": {name: dict({"source": "https://console.groq.com/docs/rate-limits", "read": "2026-11-20"}, **entry)
                          for name, entry in providers.items()},
            "paid": {name: "paid" for name in PROVIDER_COLOURS if name not in providers}}


SELFTEST_QUOTAS = fake_quotas(Gemini={"scope": "model", "limits": [{"unit": "requests", "amount": 20, "period": "day"}]},
                              Aion_Labs={"scope": "account", "limits": [{"unit": "tokens", "amount": 20000, "period": "day"}]})


def scores_verdict(document, names=("alpha", "bravo")):
    """The problems the figures file has when "document" is written the one way a file is, as a string, or None."""
    return "; ".join(drift.scores_file_problems(drift.render_scores(document), names)[1]) or None


def scores_refused(text, names=("alpha", "bravo"), phrase=""):
    """None when the text of a figures file is refused, and says "phrase", or what is wrong when it is not."""
    _, problems = drift.scores_file_problems(text, names)
    if not problems:
        return "the file was accepted"
    return None if phrase in "; ".join(problems) else "refused for another reason: %s" % problems[0]


SELFTEST_DAY = "2026-12-01"


def selftest_history(template=SELFTEST_TEMPLATE, contracts=SELFTEST_CONTRACTS, scores=SELFTEST_SCORES,
                     quotas=SELFTEST_QUOTAS):
    """A history of two points whose newest is what these sources measure, the one before it three days earlier with a
    model, a member of "Auto-Pro" and some capacity fewer; the selftest's own when these sources cannot be read."""
    try:
        point = metrics(template, contracts, scores, quotas)
    except (drift.RenderError, yaml.YAMLError):
        point = metrics(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, SELFTEST_SCORES, SELFTEST_QUOTAS)
    older = copy.deepcopy(point)
    older["models"] -= 1
    for cascade in older["cascades"].values():
        cascade["members"] = max(0, cascade["members"] - 1)
    if "capacity" in older:
        older["capacity"] = {key: value // 2 for key, value in older["capacity"].items()}
    return {"days": {"2026-11-28": older, SELFTEST_DAY: point}}


def history_cases():
    """(purpose, a function that returns what is wrong, or None) of the history and its charts."""
    point = metrics(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, SELFTEST_SCORES, SELFTEST_QUOTAS)
    history = selftest_history()
    other = dict(point, models=point["models"] + 7)

    def refused(change, phrase):
        document = copy.deepcopy(history)
        change(document)
        found = history_problems(document)
        return None if any(phrase in problem for problem in found) else "not refused for %r: %s" % (phrase, found)

    def days(count, start="2026-09-01", **values):
        first = datetime.date.fromisoformat(start)
        return {"days": {(first + datetime.timedelta(days=n)).isoformat(): dict(point, **values) for n in range(count)}}

    def chart_lines(chart):
        return [line for line in chart.split("\n") if line.startswith("    line [")]

    gappy = {"days": {"2026-11-01": {"models": 3}, "2026-11-03": dict(point, models=5), "2026-11-04": dict(point, models=6)}}
    long_history = days(20)
    long_history["days"]["2026-09-20"] = dict(point, models=1)
    return [
        ("the point of a later day is added, that of the same day or an earlier one replaces the newest, and the same "
         "point leaves the history alone",
         lambda: None if (updated_history(None, point, "2026-12-01") == {"days": {"2026-12-01": point}}
                          and updated_history(history, point, "2026-12-09") == history
                          and sorted(updated_history(history, other, "2026-12-09")["days"]) == ["2026-11-28", SELFTEST_DAY, "2026-12-09"]
                          and updated_history(history, other, SELFTEST_DAY)["days"][SELFTEST_DAY] == other
                          and updated_history(history, other, "2026-11-01")["days"] == dict(history["days"], **{SELFTEST_DAY: other}))
         else "a point went elsewhere"),
        ("the measures count the rows of each table, and say the best and the median of a router a figure ranks only",
         lambda: None if (point["models"] == len(entry_names(SELFTEST_TEMPLATE)) and point["providers"] == 4
                          and point["cascades"]["Auto-Pro"] == {"members": 2} and point["fallbacks"] == 1
                          and set(point["capacity"]) == set(CAPACITY_KEYS) and not history_problems({"days": {SELFTEST_DAY: point}})
                          and metrics(cascade_order.SELFTEST_TEMPLATE, cascade_order.selftest_contracts(),
                                      cascade_order.SELFTEST_SCORES, None)["cascades"]
                          == {"Auto-Pro": {"members": 7, "best": 40.0, "median": 30.25}, "Auto-STT": {"members": 2}})
         else "measures: %r" % point),
        ("a day before the free quotas file existed has no capacity, and its point has the shape of the others",
         lambda: None if "capacity" not in metrics(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, SELFTEST_SCORES, None)
         else "a capacity with no quotas"),
        ("the best of a figure where smaller is better is the smallest, and the chart says so",
         lambda: None if ("code_position" in LOWER_IS_BETTER and "aa_wer_index" in LOWER_IS_BETTER
                          and "le plus petit chiffre" in figure_chart(days(3, cascades={"Auto-Pro": {"members": 2, "best": 4, "median": 9}}),
                                                                       "Auto-Pro", "code_position")
                          and "le plus petit" not in figure_chart(days(3, cascades={"Auto-Pro": {"members": 2, "best": 9, "median": 4}}),
                                                                  "Auto-Pro", "intelligence"))
         else "the note does not follow the direction"),
        ("the history is refused for a shape that is not its own",
         lambda: refused(lambda d: d.update(more=1), "one key")
         or refused(lambda d: d["days"].clear(), "no day")
         or refused(lambda d: d["days"].update({"2026-02-30": point}), "not a day")
         or refused(lambda d: d["days"].update({"yesterday": point}), "not a day")
         or refused(lambda d: d["days"][SELFTEST_DAY].update(colour=1), "unknown key")
         or refused(lambda d: d["days"][SELFTEST_DAY].update(models=-1), "not a count")
         or refused(lambda d: d["days"][SELFTEST_DAY].update(models=True), "not a count")
         or refused(lambda d: d["days"][SELFTEST_DAY].update(models=2.5), "not a count")
         or refused(lambda d: d["days"][SELFTEST_DAY]["capacity"].update(neurons=3), "capacity")
         or refused(lambda d: d["days"][SELFTEST_DAY]["capacity"].update(requests=-3), "capacity")
         or refused(lambda d: d["days"][SELFTEST_DAY]["cascades"].update({"pro": {"members": 1}}), "name of a router")
         or refused(lambda d: d["days"][SELFTEST_DAY]["cascades"].update({"Auto-Pro": {"members": 1, "best": float("nan")}}),
                    "count of members")
         or refused(lambda d: d["days"][SELFTEST_DAY]["cascades"].update({"Auto-Pro": {"best": 3}}), "count of members")
         or refused(lambda d: d["days"][SELFTEST_DAY]["cascades"].update({"Auto-Pro": {"members": 1, "worst": 3}}),
                    "count of members")
         or refused(lambda d: d["days"].update(
             {(datetime.date(2000, 1, 1) + datetime.timedelta(days=n)).isoformat(): point for n in range(HISTORY_MAX_DAYS)}),
             "more than")),
        ("the history is written one way, and a file written otherwise is refused",
         lambda: None if (history_text(history) == history_text(json.loads(history_text(history)))
                          and history_text(history).endswith("}\n") and '\n "days": {' in history_text(history))
         else "not one way"),
        ("a day with no point keeps the value of the one before, and a chart starts where every line has one",
         lambda: None if (series(gappy, ("models",), ["2026-11-01", "2026-11-02", "2026-11-03", "2026-11-04"]) == [3, 3, 5, 6]
                          and series(gappy, ("capacity", "requests"), ["2026-11-01", "2026-11-02", "2026-11-03"])[:2] == [None, None]
                          and '"03/11", "04/11"]' in line_chart(gappy, [("models",), ("capacity", "requests")], "t", "a")
                          and '"01/11"' not in line_chart(gappy, [("models",), ("capacity", "requests")], "t", "a"))
         else "the gap or the forward fill is wrong"),
        ("a chart needs two days, shows every day from the first, and dates each day only while they fit",
         lambda: None if (line_chart({"days": {SELFTEST_DAY: point}}, [("models",)], "t", "a") == ""
                          and chart_lines(line_chart(days(400), [("models",)], "t", "a"))[0].count(", ") == 399
                          and '" 1 --> 400\n' in line_chart(days(400), [("models",)], "t", "a")
                          and '"01/09", "02/09"' in line_chart(days(LABELLED_DAYS), [("models",)], "t", "a")
                          and '"showLabel": false' in line_chart(long_history, [("models",)], "t", "a")
                          and '"01/09"' not in line_chart(long_history, [("models",)], "t", "a")
                          and "au 20/09/2026, un point par jour" in line_chart(long_history, [("models",)], "t", "a")
                          and '"showLabel"' not in line_chart(days(LABELLED_DAYS), [("models",)], "t", "a")
                          and chart_lines(line_chart(long_history, [("models",)], "t", "a"))[0].endswith(", 1]"))
         else "the window or the labels are wrong"),
        ("a chart is a Mermaid line chart in the stated colours and width, its axis round and never below zero",
         lambda: expect_all(line_chart(history, [("capacity", "requests"), ("capacity", "sure_requests")], "Titre", "axe",
                                       "note"),
                            "```mermaid\n%%{init: ", "#2f6fd6, #e08a00", '"width": %d' % CHART_WIDTH, "xychart-beta\n",
                            '    title "Titre"', '    y-axis "axe" ', "\n\nnote")
         or (None if axis_bounds([3, 3], True) == (2, 4) and axis_bounds([0, 1000], True)[0] == 0
             and axis_bounds([0.4, 0.6], False)[1] > 0.6 else "axis %r" % (axis_bounds([3, 3], True),))),
        ("the charts fold under their tables, and a catalogue written with no history has none",
         lambda: expect_all(build(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, SELFTEST_SCORES, SELFTEST_QUOTAS, history),
                            "<summary>Évolution</summary>", 'title "Requêtes gratuites par jour"', 'title "Membres de Auto-Pro"',
                            'title "Entrées de la liste des modèles"', "docs/catalog_history.json")
         or (None if "Évolution" not in build(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, SELFTEST_SCORES, SELFTEST_QUOTAS)
             else "charts with no history")),
        ("a catalogue written elsewhere than docs/ writes its history and its ladder elsewhere too, and a day is a day",
         lambda: None if (parse_arguments(["--output", "x.md"]) is None and parse_arguments(["--day", "2026-02-30"]) is None
                          and parse_arguments(["--output", "x.md", "--history-output", "x.json"]) is None
                          and parse_arguments(["--output", "x.md", "--ladder-output", "l.json"]) is None
                          and parse_arguments(["--output", "x.md", "--history-output", "x.json", "--ladder-output", "l.json"])[
                              "ladder_output"] == Path("l.json")
                          and parse_arguments(["--output", "x.md", "--history-output", "x.json", "--ladder-output", "l.json"])[
                              "history_output"] == Path("x.json")
                          and parse_arguments(["--day", "2026-12-01"])["ladder_output"] == LADDER
                          and parse_arguments(["--day", "2026-12-01"])["history_output"] == HISTORY
                          and parse_arguments(["--day", "2026-12-01", "--day", "2026-12-02"]) is None)
         else "the arguments are not held"),
    ]


def expect_all(text, *phrases):
    missing = [phrase for phrase in phrases if phrase not in text]
    return "missing %r" % missing if missing else None


def paths(arguments):
    """The mode and the paths "parse_arguments" reads, or None."""
    parsed = parse_arguments(arguments)
    return None if parsed is None else tuple(parsed[key] for key in ("mode", "template", "output", "scores", "contracts"))


def selftest_cases():
    """(purpose, a function of the catalogue that returns what is wrong with it, or None)."""
    history = selftest_history()
    good = build(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, SELFTEST_SCORES, SELFTEST_QUOTAS, history)
    written = drift.render_scores(SELFTEST_SCORES)

    def expect(text, *phrases):
        missing = [phrase for phrase in phrases if phrase not in text]
        return "missing %r" % missing if missing else None

    def verdict(template, contracts, committed, wanted_status, phrase="", scores=SELFTEST_SCORES, quotas=SELFTEST_QUOTAS,
                history=None):
        history = selftest_history(template, contracts, scores, quotas) if history is None else history
        status, message = check(template, contracts, scores, committed, quotas, history)
        if status != wanted_status or phrase not in message:
            return "status %d (wanted %d): %s" % (status, wanted_status, message[:200])
        return None

    def with_figure(key, value):
        document = {name: dict(figures) for name, figures in SELFTEST_SCORES["entries"].items()}
        document["alpha"][key] = value
        return dict(SELFTEST_SCORES, entries=document)

    def ranked_table(figure, figures, criterion=None):
        """The routers section of the selftest's template, its "Auto-Pro" ranked on "figure" and shown with "figures",
        its contract ordering by "criterion" where one is given."""
        document = rendered_document(SELFTEST_TEMPLATE)
        entries = [entry for entry in document.get("model_list") or [] if isinstance(entry, dict)]
        contracts = dict(SELFTEST_CONTRACTS, ranked_by={"pro": {"figure": figure}})
        if criterion:
            contracts["routers"] = {"pro": {"ranking": {"criterion": criterion}}}
        return routers_section(document, entries, contracts, purposes(SELFTEST_TEMPLATE), {"pro": figures})[0]

    def speech_figures():
        """The figures of the order generator's own selftest, its speech router ranked on the word error rate."""
        contracts = cascade_order.selftest_contracts()
        contracts["ranked_by"]["stt"] = {"figure": "aa_wer_index", "sources": ["artificial_analysis_speech"], "reason": "x"}
        scores = copy.deepcopy(cascade_order.SELFTEST_SCORES)
        scores["entries"].update({"one": {"aa_wer_index": 5.0}, "two": {"aa_wer_index": 2.65}})
        return router_figures(cascade_order.SELFTEST_TEMPLATE, contracts, scores)

    def without_delay():
        no_delay = {name: {key: value for key, value in figures.items() if key != "aa_first_answer_seconds"}
                    for name, figures in SELFTEST_SCORES["entries"].items()}
        return build(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, dict(SELFTEST_SCORES, entries=no_delay), SELFTEST_QUOTAS)

    return [
        ("an entry with a static level and a measured delay is not listed as one without, and one without a delay is",
         lambda: expect(good, "## " + SECTION_UNFIGURED, "Aucune entrée n'est dans ce cas.")
         or expect(without_delay(), "| `alpha` | `high` |")),
        ("the document of the routes must link to the section that lists the levels with no measured delay",
         lambda: None if levels_link_problem("see (%s)" % UNFIGURED_LINK) is None and levels_link_problem("x") else "not held"),
        ("the same sources give the same bytes", lambda: None if build(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS,
                                                                       SELFTEST_SCORES, SELFTEST_QUOTAS, history) == good
         and good.endswith("\n") and "\r" not in good else "the output differs between two runs"),
        ("the file starts with its SPDX header and says it is generated, and by which command",
         lambda: expect(good, "généré par `%s`" % COMMAND) if good.startswith(SPDX_HEADER + "\n# ")
         else "no SPDX header at the top"),
        ("a table of contents and a way back to the top after each section",
         lambda: expect(good, "- [Les routeurs](#les-routeurs)", "  - [`Auto-Pro`](#auto-pro)",
                        "  - [Les scores d'Artificial Analysis, d'Epoch AI et de LMArena](#les-scores-dartificial-analysis-depoch-ai-et-de-lmarena)",
                        "[↑ Retour en haut](#catalogue-de-la-passerelle-litellm)")
         if good.count("[↑ Retour en haut]") == 6 else "not one way back to the top per section"),
        ("the groups come from the code that maps a mode to its group, the kept apart one included",
         lambda: expect(good, "| `LLM` | chat (aucun `mode`) |", "| `STT` | `audio_transcription` |",
                        "| `Decisions` | `evaluation` |", "| `Fiction` | chat (aucun `mode`) |", "clé de Aion Labs")),
        ("a group in addition to the type group is listed as such, with the types it sits on",
         lambda: expect(good, "| Groupe supplémentaire | Groupe de type |", "| `Code-Agent` | `LLM` |")),
        ("a router has its head, its purpose (the first sentence of its comment), its ranking and its last resort",
         lambda: expect(good, "| `Auto-Pro` | Pure reasoning, multi-step logic | `alpha` |",
                        "- Classement : indice d'intelligence", "- Derniers recours : `bravo`",
                        "- Exige des membres : les appels d'outils", "- Se replie ensuite sur : `Auto-Flash-Lite`, dont il")),
        ("a comment over two lines gives its first sentence whole",
         lambda: None if purposes(SELFTEST_TEMPLATE).get("tts") == "A purpose that runs over two lines"
         else "got %r" % purposes(SELFTEST_TEMPLATE).get("tts")),
        ("the members of a cascade come in order with their level and last resort, and no rank",
         lambda: expect(good, "| `alpha` | %s | `high` | tête, appelée par l'alias |\n"
                              "| `bravo` | %s | défaut : medium | dernier recours |"
                        % (provider_name("Gemini"), provider_name("Kilo")))),
        ("a router no figure ranks has no column for one",
         lambda: expect(good, "| Entrée | Fournisseur | Niveau | Remarque |")),
        ("a router ranked on a figure shows it in a column of its own, a member no source measures a dash",
         lambda: expect(ranked_table("intelligence", {"alpha": [("Indice", "53,9")]}),
                        "| Entrée | Fournisseur | Niveau | Indice | Délai | Remarque |",
                        "| `alpha` | %s | `high` | 53,9 | — | tête, appelée par l'alias |" % provider_name("Gemini"),
                        "| `bravo` | %s | défaut : medium | — | — | dernier recours |" % provider_name("Kilo"))),
        ("a code router shows its index, its code position and the time that breaks a tie",
         lambda: expect(ranked_table("code_position", {}), "| Niveau | Indice | Position de code | Délai | Remarque |")),
        ("a router with a time limit shows the time, at the hundredth",
         lambda: expect(ranked_table("intelligence", {"alpha": [("Indice", "6,0"), ("Délai", "11,04 s")]}),
                        "| Entrée | Fournisseur | Niveau | Indice | Délai | Remarque |",
                        "| `alpha` | %s | `high` | 6,0 | 11,04 s | tête, appelée par l'alias |" % provider_name("Gemini"))),
        ("a router ranked on a figure of the media endpoints shows no time",
         lambda: None if figure_columns("stt", {"stt": {"figure": "aa_wer_index"}}, {}) == (cascade_order.WER_COLUMN,)
         else "a time column for a speech router"),
        ("the figures are the ones the routing document writes, from the computation that orders the cascades",
         lambda: None if dict(router_figures(cascade_order.SELFTEST_TEMPLATE, cascade_order.selftest_contracts(),
                                             cascade_order.SELFTEST_SCORES)["pro"]["alpha"]).get("Indice") == "40,0"
         else "not the index the routing document writes"),
        ("a speech router shows its word error rate with the decimals it has",
         lambda: None if [dict(speech_figures()["stt"][name]).get(cascade_order.WER_COLUMN) for name in ("two", "one")]
         == ["2,65 %", "5 %"] else "got %r" % speech_figures().get("stt")),
        ("the entry that picks a router lists what each complexity goes to",
         lambda: expect(good, "| `SIMPLE` | `Auto-Pro` |", "Aiguille chaque requête vers `Auto-Pro`")),
        ("an entry called by name with a fallback is listed",
         lambda: expect(good, "| `alpha` | `bravo` |")),
        ("a provider has its key variable, or none, a section of its own and the routers it is in",
         lambda: expect(good, "| %s | `Artificial_Intelligence_LiteLLM_Gemini_API_key` |" % provider_name("Gemini"),
                        "| %s | sans clé |" % provider_name("Kilo"), "### %s\n\n- Variable de la clé : `Arti" % provider_name("Gemini"),
                        "- Routeurs où il figure : `Auto-Pro`")),
        ("a provider is a badge in the colour of its logo, escaped the way the badge service reads a name",
         lambda: expect(good, "![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF)",
                        "![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00)")
         or expect(badge("Aion_Labs"), "https://img.shields.io/badge/Aion%20Labs-061929")
         or expect(badge("Somebody-New"), "/badge/Somebody--New-%s)" % NEUTRAL)
         or (None if provider_name("Gemini") == badge("Gemini") and "Google Gemini" in badge("Gemini")
             else "a provider is shown with something beside its badge, or a badge that does not read the whole name")),
        ("every provider the compose check knows has a colour, in six hexadecimal digits, or is grey on purpose",
         lambda: next((name for name in list(compose.LITELLM_PROVIDERS) + list(compose.LITELLM_KEYLESS_BASES) + ["OmniRoute"]
                       if not re.fullmatch(r"[0-9A-F]{6}", PROVIDER_COLOURS.get(name, ""))), None)),
        ("a provider badge of a document is held to the colour of PROVIDER_COLOURS, whatever the form it is written in",
         lambda: None if not badge_problems({"a.md": "![Gemini](https://img.shields.io/badge/Gemini-3186FF) and "
                                                     "![Aion](https://img.shields.io/badge/Aion%20Labs-061929)\n"
                                                     "[badge]: https://img.shields.io/badge/Cent%20AI-fbbf24\n"
                                                     "![Mine](https://img.shields.io/badge/Ansible-EE0000)"})
         and len(badge_problems({"b.md": "x\n![Gemini](https://img.shields.io/badge/Gemini-FF0000)\n"
                                         "[badge]: https://img.shields.io/badge/Cent%20AI-000000"})) == 2
         and badge_problems({"b.md": "![Gemini](https://img.shields.io/badge/Gemini-FF0000)"})[0].startswith("b.md:1: ")
         and len(badge_problems({"c.md": "[badge-Gemini]: https://img.shields.io/badge/Google%20Gemini-FF0000"})) == 1
         else "a wrong colour is not refused, or a right one, or a badge that is not a provider's, is"),
        ("the provider cells the drift run writes are the badge alone, the display name, the key's reference and a defined one",
         lambda: None if not routing_cell_problems({"gemini": "![Google Gemini][badge-Gemini]", "openrouter": "![OpenRouter][badge-OpenRouter] (:free)"},
                                                   "[badge-Gemini]: https://img.shields.io/badge/Google%20Gemini-3186FF\n"
                                                   "[badge-OpenRouter]: https://img.shields.io/badge/OpenRouter-7624F4\n")
         and len(routing_cell_problems({"gemini": "Gemini", "groq": "![Groq][badge-Groq] Groq",
                                        "mistral": "![Mistral AI][badge-Mistral]", "zai": "![Z AI][badge-Nowhere]",
                                        "kilo": "![Kilo Gateway][badge-Kilo]"}, "")) == 5
         else "a plain cell, a name written again, a wrong label, an unknown reference or an undefined one is let through"),
        ("a model and a member of a cascade carry the badge of their provider",
         lambda: expect(good, "| `alpha` | %s | `high` | tête, appelée par l'alias |" % provider_name("Gemini"),
                        "| `alpha` | %s | chat |" % provider_name("Gemini"))),
        ("the long tables are folded, with the blank lines GitHub needs to read the Markdown inside",
         lambda: expect(good, "<details>\n<summary>Le tableau des modèles (", " entrées)</summary>\n\n| Entrée |",
                        "\n\n</details>")),
        ("the limits of the providers are a link and no copy, and the quotas of an entry are columns",
         lambda: expect(good, "[le tableau de ROUTING.md](ROUTING.md#les-limites-gratuites-des-fournisseurs)",
                        "| rpm | tpm | rpd |", "| 5 | 250\u202f000 | 20 |") if "a declared quota" not in good
         else "the catalogue copies a quota of the contracts"),
        ("the heading the catalogue links to is the one the routing document has, and a missing one is refused",
         lambda: None if routage_problem("# T\n\n## %s\n\ntext\n" % LIMITS_HEADING) is None
         and routage_problem("# T\n\n## Another\n") and routage_problem(None) else "the link is not held"),
        ("a model has its type, groups, ranks, level, sizes and quotas, a dash where no source says",
         lambda: expect(good, "| `alpha` | %s | chat | `LLM` | `Auto-Pro` | `high` | 1\u202f048\u202f576 | 65\u202f536 | 5 | 250\u202f000 | 20 |"
                        % provider_name("Gemini"),
                        "| `whisper` | %s | `audio_transcription` | `STT` | `Auto-TTS` | — | — | — | — | — | — |"
                        % provider_name("Groq"))),
        ("the scores of an entry are its figures with the record and the model the contracts map, a dash where none",
         lambda: expect(good, "| `alpha` | `alpha` (`high`) | 53,9 | 47,4 | `Alpha 1` | 166,81 | 9,37 | — | — | — | — |",
                        "| `bravo` | `bravo-medium` (`medium`) | 12,5 | — | — | — | — | — | — | — | — |",
                        "Artificial Analysis le 2026-11-24, Epoch AI le 2026-11-23, LMArena le jamais")),
        ("an entry with no mapping and no figure has no row of scores",
         lambda: None if "| `whisper` | `" not in good.split("Position de code Epoch (%)")[-1] else "it has a row"),
        ("a source never read is said so", lambda: expect(build(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, dict(
            SELFTEST_SCORES, artificial_analysis_read=None, entries={}), SELFTEST_QUOTAS), "Artificial Analysis le jamais")),
        ("a mode the usage table does not know is shown with no usage and is no failure",
         lambda: expect(good, "| `Mystery` | `LLM` |") if "`mystery`" in good else "the entry vanished"),
        ("the committed file that is what the sources give is accepted",
         lambda: verdict(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, good, 0)),
        ("a hand edit is refused, and the message says what to run",
         lambda: verdict(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, good.replace("`alpha`", "`alpha-edited`", 1), 1, COMMAND)),
        ("a model added to the template makes the committed file stale",
         lambda: verdict(SELFTEST_TEMPLATE.replace("router_settings:", "  - model_name: gamma\n    model_info: "
                                                   "{access_groups: [\"LLM\"]}\n    litellm_params: {model: openai/gamma}\n"
                                                   "router_settings:"), SELFTEST_CONTRACTS, good, 1, "gamma")),
        ("a change of the contracts makes the committed file stale",
         lambda: verdict(SELFTEST_TEMPLATE, dict(SELFTEST_CONTRACTS, models={"bravo": {"level": "high"}}), good, 1,
                         "défaut : high")),
        ("a figure that changes makes the committed file stale",
         lambda: verdict(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, good, 1, "54,1",
                         scores=with_figure("aa_index", 54.1))),
        ("the figures file as the drift run writes it is accepted, and so is one with nothing read yet",
         lambda: scores_verdict(SELFTEST_SCORES) or scores_verdict(
             {"artificial_analysis_read": None, "epoch_read": None, "lmarena_read": None,
              "artificial_analysis_speech_read": None, "entries": {}})),
        ("a figures file with a figure that is no number is refused: text, a boolean, null, a list, NaN",
         lambda: next((wrong for wrong in (scores_refused(drift.render_scores(with_figure("aa_index", value)),
                                                 phrase="aa_index") for value in ("53.9", True, None, [53.9], float("nan"))) if wrong), None)),
        ("a figure out of its bounds is refused",
         lambda: scores_refused(drift.render_scores(with_figure("epoch_code_position", 140)), phrase="epoch_code_position")),
        ("a figure that has more than two decimals is refused",
         lambda: scores_refused(written.replace("166.81", "166.8123"), phrase="two decimals")),
        ("an entry that is none of the template's is refused",
         lambda: scores_refused(drift.render_scores(dict(SELFTEST_SCORES, entries=dict(
             SELFTEST_SCORES["entries"], gone={"aa_index": 1}))), phrase="gone is no entry")),
        ("a kind of figure that is not one of the four is refused",
         lambda: scores_refused(written.replace('"aa_index"', '"note"'), phrase="no kind of figure")),
        ("an entry with no figure is refused", lambda: scores_refused(
            '{\n "artificial_analysis_read": "2026-11-24",\n "epoch_read": null,\n "lmarena_read": null,\n "artificial_analysis_speech_read": null,\n "entries": {\n  "alpha": {}\n }\n}\n',
            phrase="holds no figure")),
        ("a day that is no day is refused, and a figure of a source never read",
         lambda: scores_refused(written.replace("2026-11-24", "2026-13-45"), phrase="artificial_analysis_read")
         or scores_refused(written.replace("2026-11-24", "24/11/2026"), phrase="artificial_analysis_read")
         or scores_refused(written.replace('"epoch_read": "2026-11-23"', '"epoch_read": null'), phrase="never read")),
        ("a key written twice, a key more, a key less and a file that is no object are refused",
         lambda: scores_refused(written.replace('"aa_index": 12.5', '"aa_index": 12.5, "aa_index": 13'), phrase="not JSON")
         or scores_refused(written.rstrip("\n").rstrip("}") + ', "note": 1}\n', phrase="exactly the keys")
         or scores_refused('{"entries": {}}\n', phrase="exactly the keys") or scores_refused("[1]\n", phrase="exactly")),
        ("a file that is not written the one way is refused: another order, another indentation, no final newline",
         lambda: scores_refused(written.replace(" ", "  "), phrase="the way the generator writes")
         or scores_refused(written.rstrip("\n"), phrase="the way the generator writes")
         or scores_refused(drift.json.dumps({"entries": SELFTEST_SCORES["entries"], "epoch_read": "2026-11-23",
                                             "lmarena_read": None, "artificial_analysis_speech_read": None,
                                             "artificial_analysis_read": "2026-11-24"}, indent=1) + "\n",
                           phrase="the way the generator writes")),
        ("a figures file that is absent is refused", lambda: None if drift.read_scores(
            ROOT / "docs" / "no_such_scores.json", ("alpha",))[1] else "an absent file was read"),
        ("the figures file of the repository is the one a run writes, for the entries of the real template",
         lambda: "; ".join(drift.read_scores(SCORES, entry_names(real_sources()[0]))[1]) or None),
        ("a template and an output file can be given, each once, and nothing else is a command line",
         lambda: None if (paths(["--template", "a", "--output", "b", "--history-output", "h", "--ladder-output", "l"])
                          == ("write", Path("a"), Path("b"), SCORES, CONTRACTS)
                          and paths(["--output", "b", "--history-output", "h", "--ladder-output", "l"])
                          == ("write", TEMPLATE, Path("b"), SCORES, CONTRACTS)
                          and paths(["--scores", "c"]) == ("write", TEMPLATE, CATALOG, Path("c"), CONTRACTS)
                          and paths(["--contracts", "d"]) == ("write", TEMPLATE, CATALOG, SCORES, Path("d"))
                          and paths([]) == ("write", TEMPLATE, CATALOG, SCORES, CONTRACTS)
                          and paths(["--check"])[0] == "check" and paths(["--selftest"])[0] == "selftest"
                          and all(parse_arguments(each) is None for each in (
                              ["--template"], ["--template", "a", "--template", "b"], ["--check", "x"], ["a"],
                              ["--scores", "a", "--scores", "b"], ["--contracts", "a", "--contracts", "b"])))
         else "the arguments are not read as they should be"),
        ("a catalogue that is not there is refused", lambda: verdict(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, None, 1, "does not exist")),
        ("a history that is not there is refused, and one whose newest point is not what the sources measure",
         lambda: (None if check(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, SELFTEST_SCORES, good, SELFTEST_QUOTAS, None)
                  == (1, "%s does not exist. Write it with `%s` and commit it with the catalogue." % (HISTORY_NAME, COMMAND))
                  else "no history was accepted")
         or verdict(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, good, 1, "newest point",
                    history={"days": dict(history["days"], **{SELFTEST_DAY: dict(history["days"][SELFTEST_DAY], models=99)})})),
        ("a history that only adds a day of the same measures changes the charts, and the catalogue must follow",
         lambda: verdict(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, good, 1, "CATALOG.md is not what",
                         history={"days": dict(history["days"], **{"2026-12-05": history["days"][SELFTEST_DAY]})})),
        ("a template that does not render cannot be read", lambda: verdict("model_list: [", SELFTEST_CONTRACTS, good, 2)),
    ] + capacity_cases() + history_cases() + ladder_cases()


def ladder_cases():
    """(purpose, a function that returns what is wrong, or None) of the data of the ladder and of the guard of its page,
    on the template, contracts and figures of the order generator's own verification, given a calibration, figures from
    the capabilities index and reference records."""
    # Model ids that name a vendor, one of them taught by the creator the figures file holds for another entry.
    template = (cascade_order.SELFTEST_TEMPLATE.replace("openrouter/gamma", "openrouter/acme-ai/gamma")
                .replace("openrouter/epsilon", "openrouter/qwen/epsilon").replace("openrouter/zeta", "openrouter/qwen/zeta"))
    contracts = cascade_order.selftest_contracts()
    contracts["fallback_index"] = {"points": [[140, 4], [147, 12], [152, 21], [159, 31], [167, 50]]}
    contracts["models"]["alpha"]["eci"] = "Alpha One"
    contracts["routers"]["code"] = {"intelligence_threshold": {"anchor": {"name": "x", "code_epoch": {"a": ["b"]}}, "reason": "x"}}
    scores = copy.deepcopy(cascade_order.SELFTEST_SCORES)
    scores.update(artificial_analysis_read="2026-12-01", epoch_read="2026-12-02", thresholds={"pro": 10, "code": 80.0})
    scores["entries"].update(epsilon={"epoch_eci": 150.0}, zeta={"epoch_eci": 100.0})
    scores["creators"] = {"epsilon": "Alibaba"}
    scores["reference"] = {
        "artificial_analysis": {
            "alpha": {"name": "Alpha", "creator": "Google", "aa_index": 40.0, "aa_price_input": 0.5, "aa_price_output": 2.0},
            "omega-max": {"name": "Omega", "creator": "OpenAI", "level": "max", "aa_index": 45.0, "aa_first_answer_seconds": 30.0,
                          "aa_tokens_per_second": 90.0, "aa_price_input": 1.25, "aa_price_output": 10.0, "release": "2026-01-01"}},
        "epoch": {"omega": {"name": "Omega", "creator": "OpenAI", "epoch_eci": 165.0},
                  "sigma": {"name": "Sigma", "creator": "Anthropic", "epoch_eci": 152.0, "release": "2025-05-05"},
                  "ancient": {"name": "Ancient", "creator": "Google", "epoch_eci": 100.0},
                  "alpha-one": {"name": "Alpha One", "creator": "Google", "epoch_eci": 160.0}}}
    data = ladder(template, contracts, scores)
    text = ladder_text(data)
    point = {item["name"]: item for item in data["points"]}
    page = LADDER_PAGE.read_text(encoding="utf-8")

    def wrong_page(change, phrase):
        found = ladder_page_problems(change(page))
        return None if any(phrase in problem for problem in found) else "not refused for %r: %s" % (phrase, found)

    def status(committed, page_text=page):
        return ladder_check(template, contracts, scores, committed, page_text)

    return [
        ("the ladder is the same bytes from the same sources, JSON with one line per point",
         lambda: None if (ladder_text(ladder(template, contracts, scores)) == text and json.loads(text) == data
                          and len(text.splitlines()) == len(data["points"]) + sum(len(members) + 2 for members in data["cascades"].values()) + 9
                          and text.endswith("]\n}\n"))
         else "not one way"),
        ("every entry of conversation is a point and the reference models the gateway does not serve beside them, once each",
         lambda: None if sorted(point) == sorted(["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "omni", "one", "two",
                                                   "Omega (max)", "Sigma", "Ancient"])
         else "points %r" % sorted(point)),
        ("an entry is placed by its index, measured, or estimated from the capabilities index, and left off below the calibration",
         lambda: None if ((point["alpha"]["index"], point["alpha"]["how"]) == (40.0, "measured")
                          and (point["epsilon"]["index"], point["epsilon"]["how"]) == (17.4, "estimated")
                          and point["zeta"]["index"] is None and point["zeta"]["how"] is None)
         else "%r" % [(name, point[name]["index"], point[name]["how"]) for name in ("alpha", "epsilon", "zeta")]),
        ("a served entry takes the prices of the record its mapping names, and that record is not drawn a second time",
         lambda: None if ((point["alpha"]["price_input"], point["alpha"]["model"], point["alpha"]["served"]) == (0.5, "Alpha", True)
                          and all(not item["served"] for name, item in point.items() if name in ("Omega (max)", "Sigma", "Ancient")))
         else "%r" % point["alpha"]),
        ("a record of Artificial Analysis takes the capabilities index of its twin in Epoch AI, which is not drawn on its own",
         lambda: None if ((point["Omega (max)"]["index"], point["Omega (max)"]["how"], point["Omega (max)"]["eci"],
                           point["Omega (max)"]["level"], point["Omega (max)"]["side"], point["Omega (max)"]["creator"],
                           point["Omega (max)"]["provider"]) == (45.0, "measured", 165.0, "max", "paid", "OpenAI", None)
                          and "Omega" not in point)
         else "%r" % point.get("Omega (max)")),
        ("a model only Epoch AI measures is estimated, and one below the calibration is left off the ruler",
         lambda: None if ((point["Sigma"]["index"], point["Sigma"]["how"], point["Sigma"]["release"]) == (21.0, "estimated", "2025-05-05")
                          and point["Ancient"]["index"] is None)
         else "%r %r" % (point["Sigma"], point["Ancient"])),
        ("the thresholds are those on the index, under the public name of their router, and none of a router on the code scale",
         lambda: None if data["thresholds"] == [{"router": "Auto-Pro", "index": 10}] else "%r" % data["thresholds"]),
        ("an entry of a provider with no free tier is on the paid side",
         lambda: None if entry_is_paid(fake_entry("Mistral", "m")) and not entry_is_paid(fake_entry("Gemini", "g"))
         else "the side is wrong"),
        ("the page builds its elements and sets text, and anything that writes HTML or code from a string is refused",
         lambda: (None if ladder_page_problems(page) == [] else "%r" % ladder_page_problems(page))
         or wrong_page(lambda text: text + "x.innerHTML = y;", "writes HTML")
         or wrong_page(lambda text: text + "x.insertAdjacentHTML('beforeend', y);", "writes HTML")
         or wrong_page(lambda text: text + "eval (y);", "writes HTML")
         or wrong_page(lambda text: text + "new Function(y);", "writes HTML")
         or wrong_page(lambda text: text + "x.setAttribute('onclick', y);", "writes HTML")
         or wrong_page(lambda text: text + '<script src="https://example.com/x.js"></script>', "writes HTML")
         or wrong_page(lambda text: text.replace(LADDER_PAGE_DATA, 'fetch("other.json"'), "does not read")
         or (None if ladder_page_problems(None) else "a missing page was accepted")),
        ("the data file is held to what the sources give, and to a page that keeps it data",
         lambda: None if (status(text) == (0, "") and status(None)[0] == 1 and "does not exist" in status(None)[1]
                          and status(text.replace("Sigma", "Sigma2"))[0] == 1
                          and "is not what the template" in status(text.replace("Sigma", "Sigma2"))[1]
                          and status(text, page + "x.innerHTML = y;")[0] == 1)
         else "%r" % (status(text),)),
        ("an entry's creator is the one its records name, else the vendor its model id names, taught by the records or "
         "matched to a known name, else its provider",
         lambda: None if ({name: point[name]["creator"] for name in ("alpha", "epsilon", "zeta", "gamma", "beta")}
                          == {"alpha": "Google", "epsilon": "Alibaba", "zeta": "Alibaba", "gamma": "Acme-ai", "beta": GATEWAY}
                          and vendor_creators([("meta-llama", None), ("meta", None), ("qwen", "Alibaba"), ("qwen", None),
                                               ("mistralai", None)], {"Mistral"})
                          == {"meta": "Meta", "meta-llama": "Meta", "qwen": "Alibaba", "mistralai": "Mistral"})
         else "%r" % {name: point[name]["creator"] for name in ("alpha", "epsilon", "zeta", "gamma", "beta")}),
        ("a vendor is the part of the id in front of the model, past the prefix, a provider's own route and an alias mark",
         lambda: None if ([vendor_of(fake_entry("Groq", model)) for model in ("openai/gpt-oss-120b", "@cf/meta/llama-3", "gemma")]
                          == ["openai", "meta", None]
                          and [vendor_of({"litellm_params": {"model": "openai/" + model, "api_base": "http://egress_relay:8080/omniroute/v1"}})
                               for model in ("ddgw/gpt-5", "cfp/aisingapore/m", "auto/best-free")] == [None, "aisingapore", None]
                          and vendor_of(fake_entry("OpenRouter", "~z-ai/glm-latest:free")) == "z-ai")
         else "the vendors are wrong"),
        ("each member of a cascade an entry is in is a line with its rank, the head first, so that an entry that moves in it "
         "changes those lines and no point",
         lambda: None if ({router: list(members.items()) for router, members in data["cascades"].items()}
                          == {"Auto-Pro": [(name, rank) for rank, name in enumerate(
                              ["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "omni"], 1)],
                              "Auto-STT": [("one", 1), ("two", 2)]}
                          and '   "beta": 2,' in text.splitlines()
                          and {line for line in difflib.unified_diff(text.splitlines(), ladder_text(ladder(
                              template.replace("        - beta\n        - gamma", "        - gamma\n        - beta"),
                              contracts, scores)).splitlines(), n=0, lineterm="")
                               if line[:1] in "+-" and line[:3] not in ("+++", "---")}
                          == {'-   "beta": 2,', '-   "gamma": 3,', '+   "gamma": 2,', '+   "beta": 3,'})
         else "%r" % data["cascades"]),
    ] + ladder_quota_cases() + [
        ("the catalogue links to the page of the ladder",
         lambda: None if LADDER_URL in build(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, SELFTEST_SCORES, SELFTEST_QUOTAS) else "no link"),
        ("a private twin is shown with its router's figures, and says whose twin it is",
         lambda: None if ranked_as("pro-private") == "pro" and ranked_as("pro") == "pro"
         and router_facts("pro-private", {}, drift.ROUTER_PUBLIC_NAMES)[0][0][0] == "Jumeau privé de"
         and "`Auto-Pro`" in router_facts("pro-private", {}, drift.ROUTER_PUBLIC_NAMES)[0][0][1]
         else "%r" % (router_facts("pro-private", {}, drift.ROUTER_PUBLIC_NAMES),)),
    ]


def ladder_quota_cases():
    """(purpose, a function that returns what is wrong, or None) of the free tokens a day of an entry, which the capacity
    section's own rules give."""
    def entry(provider, model, window=None):
        found = fake_entry(provider, model)
        if window:
            found["model_info"] = {"max_input_tokens": window}
        return found

    quotas = fake_quotas(
        Gemini={"scope": "model", "models": {"g": [{"unit": "requests", "amount": 20, "period": "day"},
                                                   {"unit": "tokens", "amount": 250000, "period": "minute"}]}},
        OpenRouter={"scope": "account", "limits": [{"unit": "requests", "amount": 50, "period": "day"},
                                                   {"unit": "requests", "amount": 20, "period": "minute"}]},
        Cloudflare={"scope": "account", "limits": [{"unit": "neurons", "amount": 10000, "period": "day"}],
                    "neuron_prices": {"c1": 100, "c2": 200}},
        Vercel_AI_Gateway={"scope": "account", "limits": [{"unit": "unknown"}]})
    entries = [entry("Gemini", "g", 1000000), entry("Gemini", "h", 1000), entry("OpenRouter", "o1", 1000),
               entry("OpenRouter", "o2"), entry("Cloudflare", "c1"), entry("Cloudflare", "c2"), entry("Vercel_AI_Gateway", "v"),
               entry("Groq", "q", 1000)]
    routed, windows = routed_models(entries), context_windows(entries)

    def quota(at):
        return entry_quota(quotas, entries[at], routed, windows)

    def wanted(at, **fields):
        found = quota(at)
        return None if found and all(found[key] == value for key, value in fields.items()) else "%r" % found

    return [
        ("a model's own counter gives its tokens, of which only its requests a day times its window are guaranteed",
         lambda: wanted(0, tokens=250000 * 1440, sure=20 * 1000000, ceiling=False, shared=1, read="2026-11-20",
                        limits="20 requêtes par jour, 250\u202f000 jetons par minute")),
        ("a model the file gives no figure is said so and draws nothing",
         lambda: wanted(1, tokens=None, sure=None, limits="aucun chiffre pour ce modèle")),
        ("a counter in requests alone is a ceiling of its requests a day times the entry's window, with nothing guaranteed, "
         "shared by every model routed to that account, and nothing without a window",
         lambda: wanted(2, tokens=50 * 1000, sure=0, ceiling=True, shared=2) or wanted(3, tokens=None, ceiling=False)),
        ("neurons are tokens at the input price of the dearest routed model, the whole pool on each of its entries",
         lambda: wanted(4, tokens=10000 * 1000000 // 200, sure=10000 * 1000000 // 200, ceiling=False, shared=2)
         or wanted(5, tokens=10000 * 1000000 // 200)),
        ("an unknown limit draws nothing and says so, and a provider the file has no row for has no quota",
         lambda: wanted(6, tokens=None, limits="limite inconnue") or (None if quota(7) is None else "%r" % quota(7))),
        ("the capacity section adds the same counters up",
         lambda: None if {row["name"]: row["tokens"] for row in capacity(quotas, entries)["rows"]}
         == {"Gemini": 250000 * 1440, "OpenRouter": None, "Cloudflare": 10000 * 1000000 // 200, "Vercel_AI_Gateway": None}
         else "%r" % capacity(quotas, entries)["rows"]),
    ]


def capacity_cases():
    """The cases of the free capacity: how a total is added up, and what the free quotas file is refused for."""
    def limit(unit, amount, period="day"):
        return {"unit": unit, "amount": amount, "period": period}

    def counted(entries, **providers):
        return capacity(fake_quotas(**providers), entries)

    shared = counted([fake_entry("Aion_Labs", name) for name in ("one", "two", "three")],
                     Aion_Labs={"scope": "account", "limits": [limit("tokens", 20000)]})
    per_model = counted(
        [fake_entry("Gemini", "alpha"), fake_entry("Gemini", "beta"), fake_entry("Gemini", "alpha"),
         fake_entry("Gemini", "gamma", "embedding")],
        Gemini={"scope": "model", "limits": [limit("requests", 20)], "models": {"alpha": [limit("requests", 500)]}})
    unfigured = counted([fake_entry("Gemini", "alpha"), fake_entry("Gemini", "beta")],
                        Gemini={"scope": "model", "models": {"alpha": [limit("requests", 500)]}})
    monthly = counted([fake_entry("OpenRouter", "one")],
                      OpenRouter={"scope": "account", "limits": [limit("requests", 1000, "month")]})
    rates = counted([fake_entry("NVIDIA", "one"), fake_entry("Kilo", "one"), fake_entry("Kilo", "two")],
                    NVIDIA={"scope": "account", "limits": [limit("requests", 40, "minute")]},
                    Kilo={"scope": "ip", "limits": [limit("requests", 200, "hour")]})
    smallest = counted([fake_entry("OpenRouter", "one")], OpenRouter={
        "scope": "account", "limits": [limit("requests", 50), limit("requests", 20, "minute")]})
    per_ip_and_model = counted([fake_entry("OVHcloud", name) for name in ("one", "two", "three")],
                               OVHcloud={"scope": "model", "limits": [limit("requests", 2, "minute")]})
    prices = {"a": 60000, "b": 30000, "unrouted": 100000}
    neurons = counted([fake_entry("Cloudflare", "a"), fake_entry("Cloudflare", "b"), fake_entry("Cloudflare", "c")],
                      Cloudflare={"scope": "account", "limits": [limit("neurons", 10000)], "neuron_prices": prices})
    unpriced = counted([fake_entry("Cloudflare", "c")], Cloudflare={
        "scope": "account", "limits": [limit("neurons", 10000)], "neuron_prices": prices})
    dated = counted([fake_entry("Requesty", "one"), fake_entry("Groq", "one")],
                    Requesty={"scope": "account", "limits": [limit("requests", 200)]},
                    Groq={"scope": "account", "limits": [limit("tokens", 7)]})
    dated["rows"][0]["read"], dated["rows"][1]["read"], dated["read"] = "2026-11-02", "2026-11-19", "2026-11-19"
    stated = counted([fake_entry("Requesty", "one")],
                     Requesty={"scope": "account", "limits": [limit("requests", 200), limit("requests", 20, "minute")]})
    overridden = counted([fake_entry("Requesty", "one")], Requesty={
        "scope": "account", "limits": [limit("requests", 200)], "certainty": "variable", "why": "lu sur un compte"})
    own = counted([fake_entry("Requesty", "one")], Requesty={
        "scope": "account", "certainty": "variable", "why": "du compte",
        "limits": [dict(limit("requests", 200), certainty="guaranteed", why="la page")]})
    bounded_entry = fake_entry("Gemini", "alpha")
    bounded_entry["model_info"] = {"max_input_tokens": 1000}
    bounded = counted([bounded_entry], Gemini={"scope": "model", "limits": [
        limit("requests", 20), limit("tokens", 50, "minute")]})
    unbounded = counted([fake_entry("Gemini", "alpha")], Gemini={"scope": "model", "limits": [
        limit("requests", 20), limit("tokens", 50, "minute")]})
    good = fake_quotas(Gemini={"scope": "model", "limits": [limit("requests", 20)]})

    def refused(change, phrase):
        data = copy.deepcopy(good)
        change(data)
        problems = "; ".join(free_quota_problems(data))
        return None if phrase in problems else "wanted %r, got %r" % (phrase, problems or "no problem")

    def expect(text, *phrases):
        missing = [phrase for phrase in phrases if phrase not in text]
        return "missing %r" % missing if missing else None

    return [
        ("a counter shared by every model of a provider is counted once, whatever their number",
         lambda: None if shared["tokens"] == 20000 and shared["requests"] == 0 else "got %r" % shared["tokens"]),
        ("a counter of a model is added up over the models the template routes, each with its own figure, the levels of "
         "one model and an entry with a mode included",
         lambda: None if per_model["requests"] == 500 + 20 + 20 else "got %r" % per_model["requests"]),
        ("a routed model with no figure is listed and adds nothing",
         lambda: None if unfigured["requests"] == 500 and unfigured["rows"][0]["unfigured"] == ["beta"]
         else "got %r" % unfigured["rows"][0]["unfigured"]),
        ("a monthly quota is shown as it is and is not turned into a day",
         lambda: None if (monthly["requests"] == 0 and monthly["rows"][0]["apart"] == ["%s requêtes par mois" % number(1000)])
         else "got %r" % monthly["rows"][0]["apart"]),
        ("a limit per minute counts for 1 440 minutes and one per hour for 24, and an address counts once",
         lambda: None if (rates["rows"][0]["requests"], rates["rows"][1]["requests"]) == (57600, 4800)
         and rates["sure_requests"] == 62400 else "got %r" % [row["requests"] for row in rates["rows"]]),
        ("where a counter has a limit per day and one per minute, the smallest holds",
         lambda: None if smallest["requests"] == 50 and smallest["sure_requests"] == 50 else "got %r" % smallest["requests"]),
        ("a daily quota the page states is counted as guaranteed, and the smallest limit of a counter gives its why",
         lambda: None if (stated["rows"][0]["sure"]["requests"], stated["sure_requests"]) == (200, 200)
         and "quota par jour" in stated["rows"][0]["whys"]["requests"][0] else "got %r" % stated["rows"][0]["sure"]),
        ("a rate is counted as guaranteed and says it is a rate brought back to 24 hours",
         lambda: None if (rates["rows"][0]["sure"]["requests"], rates["rows"][0]["whys"]["requests"]) == (
             57600, ["débit par minute que le fournisseur énonce, ramené à 24 h"]) else "got %r" % rates["rows"][0]["whys"]),
        ("an explicit certainty of an entry overrides the derived one, and the one of a limit overrides the entry's",
         lambda: None if (overridden["sure_requests"], overridden["rows"][0]["whys"]["requests"],
                          own["sure_requests"]) == (0, ["lu sur un compte"], 200)
         else "got %r" % [overridden["sure_requests"], own["sure_requests"]]),
        ("of a token rate that the requests of a model keep from being reached, only those requests times its window are "
         "guaranteed, and the rest is variable",
         lambda: None if (bounded["tokens"], bounded["sure_tokens"], bounded["rows"][0]["whys"]["tokens"]) == (
             50 * 1440, 20 * 1000, [CAP_WHY]) and unbounded["tokens"] == unbounded["sure_tokens"] == 50 * 1440
         else "got %r" % [bounded["tokens"], bounded["sure_tokens"]]),
        ("a limit per address and per model counts for every routed model",
         lambda: None if per_ip_and_model["requests"] == 3 * 2 * 1440 else "got %r" % per_ip_and_model["requests"]),
        ("neurons are told in tokens at the dearest price of a routed model that has one, and no other",
         lambda: None if neurons["tokens"] == 10000 * 1000000 // 60000 and neurons["rows"][0]["conversion"][1] == "a"
         else "got %r" % neurons["tokens"]),
        ("neurons with no routed model that has a price are not turned into tokens and stay apart",
         lambda: None if unpriced["tokens"] == 0 and unpriced["rows"][0]["apart"] == ["%s « neurons » par jour" % number(10000)]
         else "neurons were converted"),
        ("the line is dated by the newest day a page was read, and not by the day it is written",
         lambda: None if capacity_summary(dated).startswith(
             "Au 19/11/2026, la pile donne accès jusqu'à 200 requêtes par jour (dont 200 garanties ; %s par mois, dont %s "
             "garanties) et 7 jetons par jour (dont 7 garantis)" % (number(6000), number(6000)))
         else capacity_summary(dated)),
        ("a provider with no entry in the template has no capacity",
         lambda: None if capacity(good, [])["rows"] == [] else "a provider with no entry has a row"),
        ("the section has its totals, the chart, the badges, a week and a month, and says it counts round the clock",
         lambda: expect(capacity_section(per_model), "xychart-beta", "bar [540]", '"chartOrientation": "horizontal"',
                        '"width": %d' % CHART_WIDTH, "| Requêtes, jusqu'à | 540 | 3%s780 | %s |" % (
             " ", number(16200)), "img.shields.io/badge/Google%20Gemini", "comme si la pile tournait 24 h sur 24")),
        ("a change of the free quotas makes the catalogue stale",
         lambda: None if check(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, SELFTEST_SCORES,
                               build(SELFTEST_TEMPLATE, SELFTEST_CONTRACTS, SELFTEST_SCORES, SELFTEST_QUOTAS, selftest_history()),
                               fake_quotas(Gemini={"scope": "model", "limits": [limit("requests", 21)]}),
                               selftest_history())[0] == 1
         else "the catalogue was accepted"),
        ("a document without the link to the section is refused, and one with it is not",
         lambda: None if (capacity_link_problems({"README.md": "x", "docs/PROVIDERS.md": "[a](%s)" % CAPACITY_LINK})
                          == ["README.md has no link to %s, where the free capacity is written" % CAPACITY_LINK])
         else "wrong verdict"),
        ("the free quotas file is refused for an unknown unit, period or scope",
         lambda: refused(lambda d: d["providers"]["Gemini"]["limits"].append(limit("gigabytes", 1)), "no unit")
         or refused(lambda d: d["providers"]["Gemini"]["limits"].append(limit("requests", 1, "year")), "period")
         or refused(lambda d: d["providers"]["Gemini"].update(scope="planet"), "scope")),
        ("the free quotas file is refused for a bad certainty, and for a certainty without its why or a why without it",
         lambda: refused(lambda d: d["providers"]["Gemini"].update(certainty="certain", why="x"), "certainty that is none")
         or refused(lambda d: d["providers"]["Gemini"].update(certainty="variable"), "without its why")
         or refused(lambda d: d["providers"]["Gemini"].update(why="x"), "without its why")
         or refused(lambda d: d["providers"]["Gemini"]["limits"].append(dict(limit("requests", 1), certainty="sure", why="x")),
                    "certainty that is none")
         or refused(lambda d: d["providers"]["Gemini"].update(certainty="variable", why=" "), "empty why")),
        ("the free quotas file is refused for a missing source or day, or a day that is not one",
         lambda: refused(lambda d: d["providers"]["Gemini"].pop("source"), "has scope, source, read")
         or refused(lambda d: d["providers"]["Gemini"].pop("read"), "has scope, source, read")
         or refused(lambda d: d["providers"]["Gemini"].update(read="2026-02-30"), "read day")
         or refused(lambda d: d["providers"]["Gemini"].update(source="http://console.groq.com/docs"), "source")
         or refused(lambda d: d["providers"]["Gemini"].update(source="docs/PROVIDERS.md#no-such-heading"), "no heading")),
        ("the free quotas file is refused for a limit with no amount, a figure with a unit that has none, and no limit",
         lambda: refused(lambda d: d["providers"]["Gemini"]["limits"].append({"unit": "requests", "period": "day"}),
                         "exactly a unit")
         or refused(lambda d: d["providers"]["Gemini"]["limits"].append({"unit": "none", "amount": 3}), "nothing but")
         or refused(lambda d: d["providers"]["Gemini"]["limits"].append(limit("requests", 0)), "positive whole number")
         or refused(lambda d: d["providers"]["Gemini"].update(limits=[]), "no limit")),
        ("the free quotas file is refused for models of a counter that is not a model's, and prices with no neurons",
         lambda: refused(lambda d: d["providers"]["Gemini"].update(scope="account", models={"a": [limit("requests", 1)]}),
                         "only a counter of a model")
         or refused(lambda d: d["providers"]["Gemini"].update(neuron_prices={"a": 5}), "no limit in neurons")),
        ("the free quotas file is refused for a provider in both lists, in neither, or that no badge has",
         lambda: refused(lambda d: d["paid"].update(Gemini="x"), "Gemini is in both")
         or refused(lambda d: d["paid"].pop("Groq"), "Groq is in neither")
         or refused(lambda d: d["paid"].update(Nowhere="x"), "no provider of PROVIDER_COLOURS")),
        ("the free quotas file of the repository has its shape, and the README and the registry link to its section",
         lambda: "; ".join(read_free_quotas()[1]) or "; ".join(capacity_link_problems(documents_linking())) or None),
    ]


def run_selftest():
    failures = 0
    for purpose, case in selftest_cases():
        try:
            wrong = case()
        except Exception as error:  # a case that crashes is a case that failed, not a script that did
            wrong = "raised %s: %s" % (error.__class__.__name__, error)
        if wrong:
            failures += 1
            print("selftest: FAILED (%s) -- %s" % (purpose, wrong))
        else:
            print("selftest: ok -- %s" % purpose)
    if failures:
        print("selftest: %d case(s) failed." % failures)
        return 1
    print("selftest: every case passed.")
    return 0


def real_sources():
    """(template text, contracts) of this repository."""
    return read_sources()


def read_sources(template=TEMPLATE, contracts_path=CONTRACTS):
    template_text = template.read_bytes().decode("utf-8")
    contracts, problems = drift.load_contracts(contracts_path)
    if problems:
        raise ValueError(problems[0])
    return template_text, contracts


def today():
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


def parse_arguments(arguments):
    """{mode, template, output, scores, contracts, history, history_output, ladder_output, day}: "check", "selftest" or
    "write", and for a write the template to read, the file to write, the figures file to read, the router contracts to
    read (the pull request that links entries hands over its own), the history to read and the one to write, the data of
    the ladder to write, and the day of the point, or None when the arguments are none of those. A catalogue written
    elsewhere than docs/ is a proposal's, so its history and its ladder go elsewhere too: "--output" asks for
    "--history-output" and "--ladder-output"."""
    found = {"mode": "write", "template": TEMPLATE, "output": CATALOG, "scores": SCORES, "contracts": CONTRACTS,
             "history": HISTORY, "history_output": HISTORY, "ladder_output": LADDER, "day": today()}
    if arguments in (["--selftest"], ["--check"]):
        return dict(found, mode=arguments[0][2:])
    options = {"--template": "template", "--output": "output", "--scores": "scores", "--contracts": "contracts",
               "--history": "history", "--history-output": "history_output", "--ladder-output": "ladder_output",
               "--day": "day"}
    given = set()
    while arguments:
        if len(arguments) < 2 or arguments[0] not in options or arguments[0] in given:
            return None
        given.add(arguments[0])
        key = options[arguments[0]]
        found[key] = arguments[1] if key == "day" else Path(arguments[1])
        arguments = arguments[2:]
    if not ("--output" in given) == ("--history-output" in given) == ("--ladder-output" in given) or not day_is_valid(found["day"]):
        return None
    return found


def main(argv=None):
    parsed = parse_arguments(list(sys.argv[1:] if argv is None else argv))
    if parsed is None:
        print("usage: generate_catalog.py [--check | --selftest | [--template FILE] [--scores FILE] [--contracts FILE] "
              "[--history FILE] [--output FILE --history-output FILE --ladder-output FILE] [--day YYYY-MM-DD]]")
        return 2
    mode, template, output, scores_path, contracts_path = (parsed[key] for key in (
        "mode", "template", "output", "scores", "contracts"))
    if mode == "selftest":
        return run_selftest()
    try:
        template_text, contracts = read_sources(template, contracts_path)
        names = entry_names(template_text)
    except (OSError, UnicodeDecodeError, ValueError, drift.RenderError, yaml.YAMLError) as error:
        print("The template or the router contracts are unreadable (%s)." % error.__class__.__name__)
        return 2
    scores, problems = drift.read_scores(scores_path, names)
    if problems:
        print("The figures file %s is refused:\n- %s\n\nThe daily drift run writes it. By hand, take out of it the entries "
              "that are no longer in the template, and nothing else, then run `%s`." % (
                  scores_path.name, "\n- ".join(problems), COMMAND))
        return 1
    quotas, problems = read_free_quotas()
    if problems:
        print("The free quotas file %s is refused:\n- %s" % (FREE_QUOTAS.name, "\n- ".join(problems)))
        return 1
    history, problems = read_history(parsed["history"])
    if problems:
        print("The history %s is refused:\n- %s\n\nThe generator writes it; take back the change made by hand." % (
            parsed["history"], "\n- ".join(problems)))
        return 1
    if mode == "check":
        try:
            committed = CATALOG.read_bytes().decode("utf-8") if CATALOG.exists() else None
            routage = (ROOT / LIMITS_FILE).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            print("docs/CATALOG.md or %s is unreadable (%s)." % (LIMITS_FILE, error.__class__.__name__))
            return 2
        if routage_problem(routage) or levels_link_problem(routage):
            print(routage_problem(routage) or levels_link_problem(routage))
            return 1
        status, message = check(template_text, contracts, scores, committed, quotas, history)
        if status:
            print(message)
            return status
        try:
            wrong = badge_problems(documents())
        except (OSError, UnicodeDecodeError) as error:
            print("The README or a document of docs/ is unreadable (%s)." % error.__class__.__name__)
            return 2
        try:
            row_wrong = routing_cell_problems(drift.PROVIDER_ROUTING_CELLS, (ROOT / LIMITS_FILE).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as error:
            print("docs/ROUTING.md is unreadable (%s)." % error.__class__.__name__)
            return 2
        if row_wrong:
            print("A provider cell of the rows the drift run writes is not the form of the other rows:\n- %s"
                  % "\n- ".join(row_wrong))
            return 1
        if wrong:
            print("A provider badge has a colour that PROVIDER_COLOURS does not give it. Fix the badge, or the table if "
                  "the logo changed:\n- %s" % "\n- ".join(wrong))
            return 1
        try:
            unlinked = capacity_link_problems(documents_linking())
        except (OSError, UnicodeDecodeError) as error:
            print("The README or docs/PROVIDERS.md is unreadable (%s)." % error.__class__.__name__)
            return 2
        if unlinked:
            print("\n".join(unlinked))
            return 1
        try:
            ladder_committed = LADDER.read_bytes().decode("utf-8") if LADDER.exists() else None
            page = LADDER_PAGE.read_bytes().decode("utf-8") if LADDER_PAGE.exists() else None
        except (OSError, UnicodeDecodeError) as error:
            print("%s or %s is unreadable (%s)." % (LADDER_NAME, LADDER_PAGE_NAME, error.__class__.__name__))
            return 2
        status, message = ladder_check(template_text, contracts, scores, ladder_committed, page, quotas)
        if status:
            print(message)
            return status
        print("Catalogue: docs/CATALOG.md and %s are what the template, the router contracts, the figures and the free "
              "quotas produce, and the newest point of %s is what they measure." % (LADDER_NAME, HISTORY_NAME))
        return 0
    try:
        history = updated_history(history, metrics(template_text, contracts, scores, quotas), parsed["day"])
        text = build(template_text, contracts, scores, quotas, history)
        drawn = ladder(template_text, contracts, scores, quotas)
        data = ladder_text(drawn)
    except (drift.RenderError, yaml.YAMLError) as error:
        print("The template cannot be read: %s" % error)
        return 2
    for path, content in ((parsed["history_output"], history_text(history)), (output, text),
                          (parsed["ladder_output"], data)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))
    print("Catalogue: wrote %s (%d lines), %s (%d days) and %s (%d points)." % (
        output, len(text.splitlines()), parsed["history_output"], len(history["days"]), parsed["ladder_output"],
        len(drawn["points"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
