#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
# SPDX-License-Identifier: AGPL-3.0-only

"""Refuse any LiteLLM configuration where one person's quota can pay for another's call.

WHY THIS CHECK EXISTS
---------------------
The LiteLLM gateway has no reason to exist unless the two accounts' quotas stay watertight. And
that watertightness is lost in three ways, only one of which shows on a read-through (#2,
specification 4):

  1. a "fallbacks" that explicitly names a model belonging to the other person -- visible;
  2. two entries with the same "model_name" carrying different "api_key" values: the Router treats
     them as two deployments of a single group and spreads the load between them -- invisible, not
     one "fallbacks" line has been written;
  3. the automatic cooldown: inside a group, a deployment that takes a 429 is set aside and the
     traffic goes to the other deployments OF THE SAME GROUP. If the group holds both accounts,
     the two people relay each other the moment one is exhausted. That is the default behaviour,
     it needs no configuration whatsoever to happen, and it is exactly what a provider calls a
     quota circumvention.

Point 3 is the real motive for this file. Nothing else in this CI can see it: the offending
configuration is perfectly valid YAML, which yamllint and ansible-lint both accept without a single
remark. The day the 429s become tiresome, someone will add a fallback in good faith, and the
isolation will disappear without one test failing.

It also refuses a fallback naming a model group the file does not declare (rule 5): a name it
cannot attribute is a name it protects nothing on -- #111 left exactly that at the head of a
cascade, pointing at an entry it had just commented out.

WHAT DECIDES AN ACCOUNT'S IDENTITY
----------------------------------
The name of the key's environment variable, and it alone: an "api_key" reading
"os.environ/GROQ_API_KEY", with no suffix, belongs to the DEFAULT account -- the one this role
deploys today -- and one reading "os.environ/GROQ_API_KEY_<ACCOUNT>" belongs to the account the
caller labelled <ACCOUNT>. It is the key that spends the quota; the "model_name" suffix and
"model_info.access_groups" are only labels, and a label can lie.

The key is usually not written on the entry: an entry says "litellm_credential_name: <name>" and the
"credential_list" of the same file declares that name, with an "api_key" reading the variable. The check
follows the name to the variable, so a credential is attributed exactly as the key it holds would be, and
the account stays the key's. A name no credential declares is reported, for a reason of its own: LiteLLM
starts on it and sends the request with no key but what its provider reads from the environment by default,
which for a provider whose key is set there is the DEFAULT account's -- an entry meant for another account
would then spend the default one's quota with nothing failing. An entry that carries both a credential and
an "api_key" of its own is reported too: LiteLLM gives the entry's own key priority, so the key the reader
sees through the credential is not the one sent, and the attribution follows the one sent.

This script knows no list of accounts, and the role's interface names no person: the account is the
segment that follows "_API_KEY_" in the variable's name, whatever the caller chose to call it, and
the absence of a segment is the default account. A second account, or a billed project kept apart,
work without one line here changing; only the label is the caller's to pick, and it names an
account, never a person. An entry whose key does NOT allow a conclusion (a Jinja variable, a variable
name outside the convention, or no "api_key" at all) is not silently ignored: it is reported,
because an entry the check cannot attribute is exactly an entry on which it protects nothing.

One shape of "no conclusion" is not reported, and is not the same as the others: a LITERAL, non-empty
"api_key" -- neither "os.environ/..." nor a Jinja expression. This repository's own rule is that a
real secret is NEVER written in clear text, so such a value can only be a marker for a backend that
needs no credential at all, never an oversight. #2 uses exactly this shape for OmniRoute, which is
deliberately shared and reachable by every account: there is no quota behind it to attribute, and
none to protect. It is exempt from rules 1 and 2 (nothing to group, nothing to attribute), and it
never appears in "accounts_seen" -- a real account's grouping and labelling rules are unaffected by
its presence.

A second shape needs no key and is not reported either: an entry whose model is LiteLLM's complexity router
("auto_router/complexity_router"). It calls no provider itself, it only rewrites a request's model to the one
a tier names, so there is no quota behind it and no account on it: like a literal key it is exempt from rules 1
to 3. What it does carry is a list of names, and rule 6 holds those: each is a group the file declares, none
is a router, and together they belong to one account at most, since a router that spans two would hand one
person's request to the other's quota under a single name.

WHY THE YAML IS PARSED, AND NO LONGER READ LINE BY LINE
-------------------------------------------------------
The first version of this file read lines with regular expressions, so as to carry no dependency.
It was replaced after measurement: the same cross-account fallback written in BLOCK style rather
than in FLOW style went unseen.

    router_settings:                     router_settings:
      fallbacks:                           fallbacks:
        - a: ["b"]          <- seen          - a:             <- NOT seen
                                                 - b

Both forms produce the same object, "yamllint" accepts them both, and the second is the one every
YAML serialiser produces -- so Ansible's "to_nice_yaml" filter, so the repository's majority style.
A guard rail that depends on the writing style of what it watches is not one. The price paid is a
dependency on PyYAML and a "pip install" step in the job; that is the right side of the trade-off,
and it is taken knowingly here rather than discovered on the day of a quota incident.

The file being targeted is a Jinja TEMPLATE rendered by an Ansible role, which "yaml.safe_load"
would refuse: "{{ ... }}" opens a brace that YAML reads as the start of a dictionary. The Jinja is
therefore neutralised before the parsing (see "neutralise_jinja"). If a file stays unreadable even
so, it is REPORTED and not skipped: a file nobody managed to read is not a compliant file.

WHAT IT DELIBERATELY DOES NOT DO
--------------------------------
* It does not read the gateway's actual state. A virtual key created by hand in "/ui" is invisible
  to it: that is covered by #2's executable negative test, not by a file check.
* It does not see a fallback passed in the BODY of a request ("extra_body={'fallbacks': [...]}").
  No file check can. The counter to that is "disable_fallbacks" on the virtual keys.
* It no longer sees what is COMMENTED OUT, since a YAML parser throws comments away. That is a
  change from the line-by-line version, and it is the sound call: a commented-out fallback is not
  active, and the old version accused a correct entry because of a revoked key kept on record.
* It delivers no verdict on a file it has not found. Until #2 has landed there is nothing to read,
  and it says so rather than returning a green that means nothing.
"""

import argparse
import os
import re
import sys

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.stderr.write(
        "PyYAML is required by this check (see requirements.txt): pip install -r requirements.txt\n"
    )
    raise SystemExit(2)

# LiteLLM's four fallback keys. "fallbacks" on its own is not enough: the three others produce the
# same effect by another route, and are declared under "router_settings" just as readily as under
# "litellm_settings".
FALLBACK_KEYS = (
    "fallbacks",
    "default_fallbacks",
    "context_window_fallbacks",
    "content_policy_fallbacks",
)
SETTINGS_SECTIONS = ("router_settings", "litellm_settings")

# "os.environ/GROQ_API_KEY" -> the default account; "os.environ/GROQ_API_KEY_<ACCOUNT>" -> <ACCOUNT>.
ENVIRONMENT_REFERENCE = re.compile(r"^os\.environ/(?P<variable>[A-Za-z0-9_]+)$")
ACCOUNT_FROM_VARIABLE = re.compile(r"_API_KEY(?:_(?P<account>[A-Za-z0-9_]+))?$")

# The model of an entry that routes by the complexity of a request and calls no provider itself.
COMPLEXITY_ROUTER_MODEL = "auto_router/complexity_router"

# The label of the account whose key carries no suffix. Parenthesised so that it can never equal a
# label a caller picks (an environment variable name has no parenthesis), and so that rules 3's
# comparison against a "model_name" suffix or an access group never matches it by accident.
DEFAULT_ACCOUNT = "(default)"

# The access groups that say what a provider does with the data sent to it. Every entry of every account carries
# one, so they are shared by accounts on purpose and are no account's allow list: an account a caller labels
# "private-data" must not turn them into a claim on its key.
DATA_GROUPS = frozenset({"PRIVATE_DATA", "PUBLIC_DATA_ONLY"})

# A sentinel, not a string: it must never compare equal to an account name, be sortable next to one,
# or land in an f-string as if it were one. Every call site that can receive it is written to
# exclude it explicitly rather than rely on it behaving like a normal account.
SHARED = object()

JINJA_EXPRESSION = re.compile(r"\{\{.*?\}\}", re.DOTALL)
JINJA_STATEMENT = re.compile(r"\{%.*?%\}", re.DOTALL)
JINJA_COMMENT = re.compile(r"\{#.*?#\}", re.DOTALL)

# A candidate file is a YAML, rendered by Jinja or not. The NAME is not what identifies it: LiteLLM
# calls its configuration "config.yaml", and a check demanding "litellm" in the name would quietly
# announce "no configuration found" on a repository that has one.
CANDIDATE_SUFFIXES = (".yml", ".yaml", ".yml.j2", ".yaml.j2")
SKIPPED_DIRECTORIES = {".git", ".venv", "venv", "node_modules", "__pycache__", ".ansible"}

SELFTEST_DIRECTORY = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "tests", "LiteLLM_account_isolation"
)


def neutralise_jinja(text):
    """Make a Jinja template parsable by a YAML reader.

    Expressions become an ordinary scalar, statements and comments disappear. This is not a render:
    a "{% for %}" loop does not produce its elements, so what gets parsed is the file's static
    SKELETON. That is enough here -- a "model_list" entry produced by a loop would be undecidable
    on a read-through anyway -- and it is said rather than assumed.
    """
    text = JINJA_COMMENT.sub("", text)
    text = JINJA_STATEMENT.sub("", text)
    text = JINJA_EXPRESSION.sub("JINJA", text)
    lines = [line for line in text.splitlines() if line.strip() != ""]
    return "\n".join(lines)


def account_of_reference(value):
    """The account that owns an "api_key" -- "SHARED" if it deliberately owns none, and why when no
    conclusion at all can be drawn.

    A LITERAL value here -- neither "os.environ/..." nor a Jinja expression -- can only legitimately
    be a backend that needs no credential at all: this repository's own rule is that a real secret is
    NEVER written in clear text, so a literal, non-empty string is a marker rather than an oversight.
    Such a deployment has no quota behind it to protect, which is exactly OmniRoute's role in #2 --
    shared and reachable by every account on purpose, precisely because nothing is at stake.
    """
    if not isinstance(value, str):
        return None, "the value is not a string"
    stripped = value.strip()
    reference = ENVIRONMENT_REFERENCE.match(stripped)
    if not reference:
        if "JINJA" in value:
            return None, "the key comes from a Jinja variable, unreadable here"
        if stripped:
            return SHARED, None
        return None, "the key is not read through \"os.environ/...\""
    account = ACCOUNT_FROM_VARIABLE.search(reference.group("variable"))
    if not account:
        return None, (
            "the name \"%s\" does not follow the \"<PROVIDER>_API_KEY[_<ACCOUNT>]\" convention of #2"
            % reference.group("variable")
        )
    return account.group("account") or DEFAULT_ACCOUNT, None


def normalise_fallbacks(section):
    """Every fallback mapping of a section, however it is written.

    Returns (key, source, [targets]). The source is None for "default_fallbacks", which has none:
    its list applies to ALL the groups at once.

    This is where the YAML parsing pays for itself: block style, flow style and flow style spread
    over several lines all three arrive in the same shape, and there is only one case left to
    handle instead of three to miss.
    """
    found = []
    if not isinstance(section, dict):
        return found
    for key in FALLBACK_KEYS:
        if key not in section:
            continue
        value = section[key]
        if key == "default_fallbacks":
            targets = value if isinstance(value, list) else [value]
            found.append((key, None, [t for t in targets if isinstance(t, str)]))
            continue
        entries = value if isinstance(value, list) else [value]
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            for source, targets in entry.items():
                if not isinstance(targets, list):
                    targets = [targets]
                found.append((key, source, [t for t in targets if isinstance(t, str)]))
    return found


def tier_names(configuration):
    """Every model group the tiers of a complexity router's configuration name, in the order written. A tier is a
    name, a list of names or an entry with a "model_name", and a router that sets no tier gets LiteLLM's own
    defaults, which this file declares nowhere: it names none here, and rule 6 says so."""
    tiers = configuration.get("tiers") if isinstance(configuration, dict) else None
    names = []
    for value in tiers.values() if isinstance(tiers, dict) else []:
        for item in value if isinstance(value, list) else [value]:
            name = item.get("model_name") if isinstance(item, dict) else item
            if isinstance(name, str):
                names.append(name)
    return names


def read_entries(document):
    """The "model_list" entries, in a usable shape."""
    entries = []
    model_list = document.get("model_list") if isinstance(document, dict) else None
    if not isinstance(model_list, list):
        return entries
    for entry in model_list:
        if not isinstance(entry, dict):
            continue
        parameters = entry.get("litellm_params") or {}
        information = entry.get("model_info") or {}
        groups = information.get("access_groups") if isinstance(information, dict) else None
        is_router = isinstance(parameters, dict) and parameters.get("model") == COMPLEXITY_ROUTER_MODEL
        entries.append({
            "model_name": entry.get("model_name"),
            "api_key": parameters.get("api_key") if isinstance(parameters, dict) else None,
            "credential_name": parameters.get("litellm_credential_name") if isinstance(parameters, dict) else None,
            "access_groups": [g for g in (groups or []) if isinstance(g, str)],
            "is_router": is_router,
            "tiers": tier_names(parameters.get("complexity_router_config")) if is_router else [],
        })
    return entries


def read_credentials(document):
    """({credential_name: its "api_key" as written}, the names declared more than once).

    LiteLLM looks a name up in the list in order and keeps the first match, so a second declaration is dead
    weight at best and, at worst, the one a reader takes for the one in use."""
    credentials = {}
    repeated = []
    declared = document.get("credential_list") if isinstance(document, dict) else None
    for credential in declared if isinstance(declared, list) else []:
        if not isinstance(credential, dict) or not isinstance(credential.get("credential_name"), str):
            continue
        values = credential.get("credential_values")
        name = credential["credential_name"]
        if name in credentials:
            repeated.append(name)
            continue
        credentials[name] = values.get("api_key") if isinstance(values, dict) else None
    return credentials, repeated


def account_of_entry(entry, credentials):
    """The account an entry spends: the one of the key LiteLLM sends, with the reason when there is none.
    A complexity router has no key and no account, like a backend that needs no credential.

    An "api_key" on the entry is the key sent, since LiteLLM gives the entry's own parameters priority over
    its credential's. Otherwise the credential's key is."""
    if entry["is_router"]:
        return SHARED, None
    named = entry["credential_name"]
    if named is None or entry["api_key"] is not None:
        return account_of_reference(entry["api_key"])
    if not isinstance(named, str) or named not in credentials:
        return None, (
            "the credential \"%s\" is not declared in the credential_list, so LiteLLM sends the request with no "
            "key of its own and falls back on the one its provider reads from the environment, the default "
            "account's" % named
        )
    return account_of_reference(credentials[named])


def check_document(path, document):
    """The problems of an already parsed configuration."""
    problems = []
    entries = read_entries(document)
    if not entries:
        return problems

    credentials, repeated = read_credentials(document)
    for entry in entries:
        entry["account"], entry["reason"] = account_of_entry(entry, credentials)

    accounts_seen = set()
    for entry in entries:
        account = entry["account"]
        if account and account is not SHARED:
            accounts_seen.add(account)

    # Rule 1 -- a "model_name" never groups two accounts together.
    # This is the one that closes the automatic cooldown, so the most important of them all.
    # "SHARED" is excluded from the grouping itself, not just from "accounts_seen": it is not a
    # second account to detect a mix with, it is the absence of one, same as an entry the check
    # cannot read at all -- and unlike a real account, it cannot be sorted next to one.
    by_name = {}
    for entry in entries:
        if isinstance(entry["model_name"], str):
            by_name.setdefault(entry["model_name"], []).append(entry)

    account_of_model = {}
    for name, group in sorted(by_name.items()):
        accounts = sorted({
            entry["account"] for entry in group
            if entry["account"] and entry["account"] is not SHARED
        })
        if len(accounts) == 1:
            account_of_model[name] = accounts[0]
        elif len(accounts) > 1:
            problems.append(
                "%s: the model_name \"%s\" groups deployments from several accounts (%s).\n"
                "    The Router treats them as a single group: it spreads the load between them, and\n"
                "    automatically puts the one that takes a 429 into cooldown so as to route to the\n"
                "    other. The two people therefore relay each other the moment one is exhausted,\n"
                "    without one \"fallbacks\" line having been written. Give each account a distinct\n"
                "    model_name."
                % (path, name, ", ".join(accounts))
            )

    # Rule 2 -- an entry the check cannot attribute is reported, not ignored.
    for entry in entries:
        if entry["account"]:
            continue
        problems.append(
            "%s: the entry \"%s\" has no identifiable account: %s.\n"
            "    None of the isolation rules can apply to it. Give it a \"litellm_credential_name\" the\n"
            "    credential_list declares, with an \"api_key: os.environ/<PROVIDER>_API_KEY[_<ACCOUNT>]\",\n"
            "    or write that api_key on the entry, as #2 prescribes."
            % (path, entry["model_name"], entry["reason"])
        )

    # Rule 3 -- the label has to say the same thing as the key.
    # A mislabelled entry is not a typo: it is what makes rule 4 unreadable, since a reviewer
    # judges a fallback on the name they see.
    for entry in entries:
        account = entry["account"]
        if not account or account is SHARED or not isinstance(entry["model_name"], str):
            continue
        # A label is written the way an environment variable suffix is, in upper case with
        # underscores, and the other places write it in lower case with hyphens ("team-a" for
        # "TEAM_A"): compare them in the first form. The longest account the name ends with wins, so
        # that "TEAM_A" is not also read as an account called "A".
        normalised = entry["model_name"].upper().replace("-", "_")
        announced = max((a for a in accounts_seen if a != DEFAULT_ACCOUNT and normalised.endswith("_" + a)),
                        key=len, default=None)
        if announced and announced != account:
            problems.append(
                "%s: the model_name \"%s\" announces account \"%s\" but its key belongs to \"%s\".\n"
                "    The label lies: a reviewer judging a fallback on the name they read gets it wrong."
                % (path, entry["model_name"], announced, account)
            )
        for group in entry["access_groups"]:
            group_label = group.upper().replace("-", "_")
            if group_label in DATA_GROUPS:
                continue
            if group_label != account and group_label in accounts_seen:
                problems.append(
                    "%s: \"%s\" is in the access_group \"%s\" but its key belongs to \"%s\".\n"
                    "    One team's allow list would hand out access to the other's key."
                    % (path, entry["model_name"], group, account)
                )

    # Rule 4 -- the fallbacks. A cascade keyed on an alias is the cascade of the model the alias calls: a router's
    # alias calls its head, and the cascade under the router's name, which the template renders without that head
    # so that LiteLLM does not call it twice, is where a failed head falls back. The head is judged against it
    # as any other source would be. A target that is an alias, a router the cascade falls back on, is the model
    # that alias calls, whose own cascade is judged the same way, so that the chain stays in one account link by link.
    alias_targets = {}
    for section_name in SETTINGS_SECTIONS:
        section = document.get(section_name) if isinstance(document, dict) else None
        aliases = section.get("model_group_alias") if isinstance(section, dict) else None
        if isinstance(aliases, dict):
            alias_targets.update({name: target for name, target in aliases.items()
                                  if isinstance(name, str) and isinstance(target, str)})
    for section_name in SETTINGS_SECTIONS:
        section = document.get(section_name) if isinstance(document, dict) else None
        for key, source, targets in normalise_fallbacks(section):
            if source is None:
                problems.append(
                    "%s: \"%s.%s\" applies to ALL the model groups at once, so also to those of the\n"
                    "    other account: it crosses every boundary in one go. Write the fallbacks one by\n"
                    "    one under \"fallbacks\", or have none at all."
                    % (path, section_name, key)
                )
                continue
            head = alias_targets.get(source, source)
            source_account = account_of_model.get(head)
            if source_account is None:
                continue
            for target in targets:
                target_account = account_of_model.get(alias_targets.get(target, target))
                if target_account is not None and target_account != source_account:
                    problems.append(
                        "%s: \"%s.%s\" makes \"%s\" (account %s) fall back on \"%s\" (account %s).\n"
                        "    A legitimate call by one would spend the other's quota. A fallback stays\n"
                        "    inside the keys of ONE SINGLE person."
                        % (path, section_name, key, source if head == source else "%s, the head of %s" % (head, source),
                           source_account, target, target_account)
                    )

    # Rule 5 -- a fallback names only model groups this file declares.
    # Rule 4 can only judge a name it can attribute, and it used to let every OTHER name through
    # without a word -- which is the opposite of rule 2's whole point: a name the check cannot
    # attribute is a name on which it protects nothing. It is also a plain defect on its own: #111
    # commented "glm-5-2-free" out of the model_list and left it at the HEAD of the "code" cascade,
    # where every "code" request that fails over tries a group that does not exist first. And the day
    # someone declares that name again, under whichever account's key, the cascade silently starts
    # pointing at it. "model_group_alias" keys count as declared: the Router resolves them.
    declared = {entry["model_name"] for entry in entries if isinstance(entry["model_name"], str)}
    for section_name in SETTINGS_SECTIONS:
        section = document.get(section_name) if isinstance(document, dict) else None
        aliases = section.get("model_group_alias") if isinstance(section, dict) else None
        if isinstance(aliases, dict):
            declared.update(name for name in aliases if isinstance(name, str))
    for section_name in SETTINGS_SECTIONS:
        section = document.get(section_name) if isinstance(document, dict) else None
        for key, source, targets in normalise_fallbacks(section):
            for name in ([source] if source is not None else []) + targets:
                if name not in declared:
                    problems.append(
                        "%s: \"%s.%s\" names \"%s\", which no model_list entry declares.\n"
                        "    A fallback to a group that does not exist is a wasted step at best, and a\n"
                        "    cascade that silently changes owner the day that name is declared again.\n"
                        "    Remove it from the cascade, or declare it."
                        % (path, section_name, key, name)
                    )

    # Rule 6 -- a complexity router's tiers name groups this file declares, that are no router, of one account.
    # LiteLLM does not look at a tier's name when the file loads, and a request that lands on a name nobody
    # serves fails then (measured), so a tier naming a retired or misspelt group breaks the requests of that
    # tier and nothing at start-up shows it. A router naming a router is a loop or a second hop nobody decided.
    # And a router whose tiers span two accounts is a group of two accounts under one name: rule 1's failure,
    # reached through the tiers instead of a shared "model_name".
    routers = {entry["model_name"] for entry in entries if entry["is_router"]}
    for entry in entries:
        if not entry["is_router"]:
            continue
        if not entry["tiers"]:
            problems.append(
                "%s: the complexity router \"%s\" names no tier.\n"
                "    LiteLLM then sends each request to the models it ships as defaults, which this file\n"
                "    declares nowhere. Name every tier."
                % (path, entry["model_name"])
            )
        tier_accounts = set()
        for name in entry["tiers"]:
            if name not in declared:
                problems.append(
                    "%s: a tier of the complexity router \"%s\" names \"%s\", which no model_list entry or\n"
                    "    alias declares. LiteLLM loads the file all the same and fails the requests that\n"
                    "    land on that tier. Declare the name or change the tier."
                    % (path, entry["model_name"], name)
                )
                continue
            if name in routers:
                problems.append(
                    "%s: a tier of the complexity router \"%s\" names the complexity router \"%s\".\n"
                    "    A router over a router is a loop at best and a second hop nobody decided at worst."
                    % (path, entry["model_name"], name)
                )
                continue
            account = account_of_model.get(alias_targets.get(name, name))
            if account is not None:
                tier_accounts.add(account)
        if len(tier_accounts) > 1:
            problems.append(
                "%s: the tiers of the complexity router \"%s\" belong to several accounts (%s).\n"
                "    One name would then send a person's request to another's quota: give each account\n"
                "    a router of its own."
                % (path, entry["model_name"], ", ".join(sorted(tier_accounts)))
            )

    # Rule 7 -- a credential is declared once, and an entry has one source for its key.
    # The first of two declarations is the one LiteLLM uses, and the second is the one a reader may take
    # for it. An entry that carries a credential AND a key of its own sends the entry's, so the credential
    # it names is not the account that pays.
    for name in sorted(set(repeated)):
        problems.append(
            "%s: the credential \"%s\" is declared more than once in credential_list.\n"
            "    LiteLLM uses the first and ignores the others, so the key a reader sees under the second\n"
            "    is not necessarily the one sent. Declare it once."
            % (path, name)
        )
    for entry in entries:
        if entry["credential_name"] is not None and entry["api_key"] is not None:
            problems.append(
                "%s: the entry \"%s\" carries both the credential \"%s\" and an api_key of its own.\n"
                "    LiteLLM sends the entry's own key and ignores the credential's, so the account the\n"
                "    credential suggests is not the one that pays. Keep one of the two."
                % (path, entry["model_name"], entry["credential_name"])
            )
    return problems


def load(path):
    """(document, error). One of the two is None."""
    try:
        with open(path, encoding="utf-8") as handle:
            raw = handle.read()
    except (OSError, UnicodeDecodeError) as error:
        return None, "unreadable (%s)" % error.__class__.__name__
    try:
        return yaml.safe_load(neutralise_jinja(raw)), None
    except yaml.YAMLError as error:
        return None, "invalid YAML even once the Jinja is neutralised (%s)" % (
            str(error).splitlines()[0] if str(error) else error.__class__.__name__
        )


def check_file(path):
    """The problems of a file. A file that cannot be read IS a problem."""
    document, error = load(path)
    if error:
        if not is_litellm_configuration_by_text(path):
            return []
        return [
            "%s: %s.\n"
            "    A file the check cannot read is not a compliant file: for as long as it is not\n"
            "    parsable, nobody at all is verifying the isolation of the accounts in it."
            % (path, error)
        ]
    return check_document(path, document)


def is_litellm_configuration_by_text(path):
    """Last resort when the parsing fails: does the file TALK about model_list?"""
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return "model_list" in handle.read()
    except OSError:
        return False


def configuration_files(root):
    """The files that declare a "model_list", recognised by their CONTENT."""
    paths = []
    for directory, subdirectories, files in os.walk(root):
        subdirectories[:] = [d for d in subdirectories if d not in SKIPPED_DIRECTORIES]
        if os.path.abspath(directory).startswith(SELFTEST_DIRECTORY):
            continue
        for name in sorted(files):
            if not name.endswith(CANDIDATE_SUFFIXES):
                continue
            path = os.path.join(directory, name)
            document, error = load(path)
            if error:
                if is_litellm_configuration_by_text(path):
                    paths.append(path)
                continue
            if isinstance(document, dict) and "model_list" in document:
                paths.append(path)
    return sorted(paths)


def run_selftest():
    """Prove that the check catches what it claims to catch.

    #32's Definition of Done asks that the check "fail on a deliberately faulty configuration --
    tested, not assumed". That is what this function does, and it is also what gives the file a
    value TODAY, before #2 has produced the slightest real configuration to read.

    Each fixture announces, in its first few lines, the number of problems expected AND a fragment
    the first of them has to contain. Comparing a NUMBER alone was not enough: half of the watched
    surface could disappear without the count moving.
    """
    if not os.path.isdir(SELFTEST_DIRECTORY):
        print("selftest: fixture directory not found: %s" % SELFTEST_DIRECTORY)
        return 1

    failures = 0
    names = sorted(name for name in os.listdir(SELFTEST_DIRECTORY)
                   if os.path.isfile(os.path.join(SELFTEST_DIRECTORY, name)))
    if not names:
        print("selftest: no fixture")
        return 1

    for name in names:
        path = os.path.join(SELFTEST_DIRECTORY, name)
        # The declaration is looked for in the first few lines rather than on line 1, so that a
        # fixture can carry a NORMAL SPDX header like every other file of the repository.
        #
        # It used to share line 1 with both SPDX tags, and "reuse lint" saw a copyright there but no
        # licence. The reason is NOT that a tag must start its line -- measured, a tag placed mid-line
        # after a "--" IS read. It is that a tag's value runs to the END of its line, so the
        # copyright tag swallowed the licence tag that followed it on the same line as part of the
        # holder's name, and no licence tag was left. Two tags cannot share one line. The nine
        # fixtures were the only files the tool reported.
        #
        # ! The paragraph above quoted that malformed line in full, and "reuse lint" then read the
        #   quotation as a REAL tag and failed on the prose that followed it as an invalid licence
        #   expression -- the comment explaining the trap fell into it. REUSE's own escape hatch is
        #   a REUSE-IgnoreStart / REUSE-IgnoreEnd pair. Here the quotation is simply gone instead:
        #   not naming the tag says the same thing and costs nothing.
        with open(path, encoding="utf-8") as handle:
            head = "".join(handle.readline() for _ in range(6))
        expected = re.search(r"EXPECTED\s*:\s*(\d+)", head)
        fragment = re.search(r"CONTAINS\s*:\s*(.+?)\s*$", head, re.MULTILINE)
        if not expected:
            print("selftest: %s does not announce its expected number of problems" % name)
            failures += 1
            continue
        problems = check_file(path)
        count = int(expected.group(1))
        if len(problems) != count:
            failures += 1
            print("selftest: %s -> %d problem(s), %d expected" % (name, len(problems), count))
            for problem in problems:
                print("    " + problem.splitlines()[0])
            continue
        if count and fragment:
            wanted = fragment.group(1)
            if not any(wanted in problem for problem in problems):
                failures += 1
                print("selftest: %s -> the right NUMBER of problems, but none of them contains \"%s\""
                      % (name, wanted))
                for problem in problems:
                    print("    " + problem.splitlines()[0])
                continue
        print("selftest: %s -> %d problem(s), conforming" % (name, len(problems)))
    return 1 if failures else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--selftest",
        action="store_true",
        help="verify the check against its fixtures instead of reading the repository",
    )
    parser.add_argument("--root", default=".", help="root of the repository to walk")
    arguments = parser.parse_args()

    if arguments.selftest:
        return run_selftest()

    paths = configuration_files(arguments.root)
    if not paths:
        # Green, but talkative: nobody is to believe this check has validated anything at all.
        print(
            "No LiteLLM configuration found: #2 has not produced it yet, so there is nothing to\n"
            "read. This check becomes effective without anyone touching it the day the file exists,\n"
            "whatever its name -- it is recognised by its \"model_list\", not by its file name.\n"
            "Its ability to spot a fault is verified right now by \"--selftest\"."
        )
        return 0

    problems = []
    for path in paths:
        problems.extend(check_file(path))

    if problems:
        print("LiteLLM account isolation: %d problem(s).\n" % len(problems))
        for problem in problems:
            print(problem + "\n")
        return 1

    print("LiteLLM account isolation: %d file(s) read, no problem." % len(paths))
    return 0


if __name__ == "__main__":
    sys.exit(main())
