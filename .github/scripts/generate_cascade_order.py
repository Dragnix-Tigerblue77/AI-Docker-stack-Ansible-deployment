#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
# SPDX-License-Identifier: AGPL-3.0-only

"""Write the order of every router's cascade from the rules, and refuse a template that has another.

WHY THIS SCRIPT EXISTS
----------------------
The order of a cascade used to be written by hand in "templates/LiteLLM_config.yaml.j2" and only REPORTED against the
contracts, so it drifted: a model measured after it was placed, a figure that moved, a new model put "about where it
belongs". The maintainer decided on 2026-12-01 that the order must never drift from the rules, with the placements he
makes by hand kept. So the order is COMPUTED here, and CI refuses any template whose cascades or "head" table differ
from what this script writes.

WHAT IT READS
-------------
1. The template, rendered with every provider key given: the members of each cascade, and the condition (the provider's
   key, or none) each one is written under.
2. The contracts, ".github/LiteLLM_router_contracts.yaml": the ranking of each router (its criterion, its tie margin,
   its threshold, the quota it shares), its last resort tier, and its "placements".
3. The figures, "docs/catalog_scores.json": the intelligence index and the time to the first answer token of each entry at
   the level it is called at, its capabilities index and its code position, and the figure of each threshold.

HOW A CASCADE IS ORDERED
------------------------
The ranking is the one "check_LiteLLM_model_drift.py" reports ("contract_order", and the rows it ranks): this script
adds no rule of its own to it, it feeds it the figures of the file in place of the sites. In order, a cascade is:

1. the members that conform to the threshold, best first (the router's criterion, the shorter time deciding between two
   members less than the margin apart);
2. the members under the threshold, in the same order, which is what the last resort tier means;
3. the members no figure places (no index, no time, no code position, nor a capabilities index to estimate one
   from): at the tail of the free members, in the order they have in the template, so that a figure that arrives later
   moves a member on its own;
4. the members of the last resort tier the contract declares, in the order it declares them (keyless routes, which
   have no record).

Placements written in the contracts are then applied and are never overridden (below). The current order settles a tie
between two members the figures do not tell apart, as the validated rules say; the order this script writes is a fixed
point, which "--check" proves.

PLACEMENTS
----------
A placement is one entry of ".github/LiteLLM_router_contracts.yaml", "placements", under the short id of its router: an
"entry", its place and a "reason" and a "source", in words. The place is exactly one of

* "rank: N": the member stands at place N of the cascade, the head being 1;
* "after: <entry>": the member stands directly behind that entry;
* "last: true": the member closes the cascade, behind the last resort tier, in the order the placements list them.

A placed member takes no part in the ranking: its figures are not read, so that a placement is the one thing that can
say where a member the sources do not rank goes, a virtual route or a model of a router with no leaderboard
(transcription, speech, decision, extraction, fiction, reranking), and what the maintainer puts by hand. A router with no
contract is placed by placements, and a member of it that has none goes to the tail of the free members, in the order
the template has it. A placement that cannot hold (a place taken twice, an "after" that rank separates, an entry that is
not in the cascade, a cycle) is a refusal naming it, never a quiet override.

WHAT IT WRITES
--------------
The lines of each cascade of the template, each member under the condition it had (neighbours under one condition share
a "{% if %}"), the rows of the "head" table (the same function the drift run uses to write them again, so a row that
a person tuned by hand is not touched and is refused by "--check" where it disagrees), and the rows of the tables of
"docs/ROUTING.md", moved to their place with their rank rewritten and, in each table that has the columns, the cells that
say where a member stands: its intelligence index, code position and time to the first word, and its "Raison", which says
what placed it (its figure and the source of the figure, "non mesuré : en queue des gratuits", "route virtuelle : dernier
recours", or the reason of the placement the contracts hold for it). Nothing in those cells is written by hand, so none
goes stale when a figure moves. The other columns (provider, billing, level) stay a person's.

PRIVATE TWINS
-------------
Each router of "PRIVATE_TWINS" in "check_LiteLLM_model_drift.py" has a twin, "<router>-private", the router that the one
key that may reach private data alone holds instead of the router itself: LiteLLM checks a key's groups before each
fallback, but not the head of a router the key names. Its cascade is the router's members whose entries are all in
"Private-Data", in the router's order and each under the condition it has there, so that its head is private for any
keys given. Nothing ranks or places a twin: this script writes its whole block (the comment above it included) after the
last cascade, its row of the "head" table after its router's, its alias, and its section of "docs/ROUTING.md" after its
router's, which holds its router's rows for its members. Each is written again whole on every run, so "--check" refuses
any hand edit of them.

    python3 .github/scripts/generate_cascade_order.py            # writes the three files
    python3 .github/scripts/generate_cascade_order.py --check    # exits 1 when they are not what the rules give
    python3 .github/scripts/generate_cascade_order.py --selftest
"""

import copy
import difflib
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_LiteLLM_model_drift as drift  # noqa: E402  (the ranking, the template reader and the head table)

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = drift.CONFIG
CONTRACTS = drift.CONTRACTS
SCORES = drift.SCORES
ROUTING = ROOT / "docs" / "ROUTING.md"
COMMAND = "python3 .github/scripts/generate_cascade_order.py"

# The line of a member of a cascade, and the two lines that wrap it.
MEMBER_LINE = re.compile(r"        - (?P<name>[^\s#]+)")
IF_LINE = re.compile(r"\{%-?\s*if\s+has\.(?P<provider>\w+)\s*-?%\}")
ENDIF_LINE = re.compile(r"\{%-?\s*endif\s*-?%\}")
ROUTER_LINE = re.compile(r"    - (?P<public>Auto-[A-Za-z-]+):")
END_LINE = re.compile(r"\{%-?\s*endfilter\s*-?%\}")
PLACEMENT_KINDS = ("rank", "after", "last")


class OrderError(ValueError):
    """The order cannot be computed or written: the message says why, in a line a person can act on."""


# ------------------------------------------------------------------------------------------------
# Reading the cascades of the template, as lines
# ------------------------------------------------------------------------------------------------

def cascade_blocks(lines):
    """{router: (first, last, [(name, conditions)])} of the cascades of the template, "first" and "last" being the
    indexes of the lines between the router's own line and its "endfilter" (the span that is rewritten). A member
    is under the conditions of the "if" lines it is written in, each the provider whose key it reads, outermost first
    (a tuple, empty for a member no key is needed for). A line that names a router is the reference to the router it
    falls back on (see references), which this script writes and which is no member. Raises OrderError for a block this
    does not read: a condition that is not one key, a reference under a condition, or a line that is none of these."""
    found = {}
    index = 0
    while index < len(lines):
        match = ROUTER_LINE.fullmatch(lines[index])
        if not match or match.group("public") not in drift.ROUTER_OF_PUBLIC_NAME:
            index += 1
            continue
        router = drift.ROUTER_OF_PUBLIC_NAME[match.group("public")]
        first = index + 1
        members, stack = [], []
        index = first
        while index < len(lines) and not END_LINE.fullmatch(lines[index]):
            line = lines[index]
            if IF_LINE.fullmatch(line):
                stack.append(IF_LINE.fullmatch(line).group("provider"))
            elif ENDIF_LINE.fullmatch(line):
                if not stack:
                    raise OrderError('the cascade of "%s" closes a condition it did not open (line %d)' % (router, index + 1))
                stack.pop()
            elif MEMBER_LINE.fullmatch(line):
                name = MEMBER_LINE.fullmatch(line).group("name")
                if name in drift.ROUTER_OF_PUBLIC_NAME:
                    if stack:
                        raise OrderError('the cascade of "%s" refers to "%s" under a condition (line %d): a router falls back on '
                                         "the router under it whatever the keys" % (router, name, index + 1))
                else:
                    members.append((name, tuple(stack)))
            else:
                raise OrderError('the cascade of "%s" has a line that is no member and no condition (line %d): %r'
                                 % (router, index + 1, line))
            index += 1
        if index >= len(lines) or stack:
            raise OrderError('the cascade of "%s" is not closed by an "endfilter" with every condition closed' % router)
        found[router] = (first, index, members)
    return found


def cascade_lines(members):
    """The lines of a cascade for "members" ([(name, conditions)]), neighbours under the same conditions sharing them."""
    lines, opened = [], ()
    for name, conditions in members:
        common = 0
        while common < min(len(opened), len(conditions)) and opened[common] == conditions[common]:
            common += 1
        lines += ["{% endif %}"] * (len(opened) - common)
        lines += ["{%% if has.%s %%}" % provider for provider in conditions[common:]]
        opened = conditions
        lines.append("        - %s" % name)
    return lines + ["{% endif %}"] * len(opened)


def write_cascades(text, orders, entering=None, referred=None):
    """"text" with the cascade of each router of "orders" ({router: [names]}, head first) written in that order. A
    name is written under the conditions "entering" ({router: {name: conditions}}) gives it in that router, which the homes
    of the ladder alone write (see ladder_homes), and otherwise under those it has; a name a cascade does not hold and
    "entering" does not give is refused. "referred" ({router: (place, public name)})
    is the reference each router of the ladder writes to the router it falls back on, at that place of its order, with
    no condition. Without "referred", each cascade keeps the reference it has, after as many members as before."""
    lines = text.split("\n")
    blocks = cascade_blocks(lines)
    entering = entering or {}
    keep = referred is None
    referred = referred or {}
    for router in sorted(orders, key=lambda name: -blocks[name][0]):
        first, last, members = blocks[router]
        under = dict(members)
        under.update(entering.get(router) or {})
        if len(set(orders[router])) != len(orders[router]) or any(name not in under for name in orders[router]):
            raise OrderError('the order of "%s" names a member twice, or one that is neither in its cascade nor entering it' % router)
        written = [(name, under[name]) for name in orders[router]]
        if router in referred:
            written.insert(referred[router][0], (referred[router][1], ()))
        elif keep:
            held, before = [], 0
            for line in lines[first:last]:
                match = MEMBER_LINE.fullmatch(line)
                if match and match.group("name") in drift.ROUTER_OF_PUBLIC_NAME:
                    held.append((before, match.group("name")))
                elif match:
                    before += 1
            for place, name in reversed(held):
                written.insert(min(place, len(written)), (name, ()))
        lines[first:last] = cascade_lines(written)
    return "\n".join(lines)


# ------------------------------------------------------------------------------------------------
# The figures, as the ranking reads them
# ------------------------------------------------------------------------------------------------

def figures_of(scores):
    """{entry: {figure: value}} of the figures file, or {} when it holds none."""
    entries = scores.get("entries") if isinstance(scores, dict) else None
    return entries if isinstance(entries, dict) else {}


def synthetic_ranking(mappings, entries):
    """What the sites would have said, as the ranking reads it, for the figures the file holds: one record for each
    mapped entry, at the level its mapping says it is called at, so that no family has another level to be confused with.
    An entry with no figure has a record with none, which the ranking judges unrankable; one the mappings give no record
    ("no_record") has none at all, and says so."""
    models = []
    mapped = {}
    for name, mapping in mappings.items():
        if not isinstance(mapping, dict):
            continue
        if "slug" not in mapping:
            mapped[name] = mapping
            continue
        level = mapping.get("level")
        figures = entries.get(name, {})
        models.append({"name": "%s (%s)" % (name, level) if level in drift.LEVEL_ORDER else name, "slug": name,
                       "intelligence": figures.get("aa_index"), "first_answer": figures.get("aa_first_answer_seconds"),
                       "coding": None, "speed": None})
        mapped[name] = dict(mapping, slug=name)
    by_slug, families = drift.ranking_families(models)
    return mapped, by_slug, families


def capabilities(mappings, entries):
    """{display name of the capabilities index: its figure} for the models the entries are mapped to, which is what the
    figures file holds of the archive of Epoch AI: only the models the template routes."""
    return {mapping["eci"]: entries[name]["epoch_eci"] for name, mapping in mappings.items()
            if isinstance(mapping, dict) and isinstance(mapping.get("eci"), str)
            and isinstance(entries.get(name), dict) and "epoch_eci" in entries[name]}


def resolved(contract, router, thresholds):
    """The contract with its threshold read from the figures file ("thresholds", by router; a router that derives from another
    has its base's): the figure and the scale, and nothing to compare, since the anchors are read by the run that wrote it."""
    block = contract["intelligence_threshold"]
    if block.get("none"):
        return dict(contract, intelligence_threshold=dict(block, value=None, text=None, candidates=[], candidate_texts=[]))
    value = thresholds.get(contract.get("derives_from") or router)
    value = value if drift.figure(value) is not None else None
    return dict(contract, intelligence_threshold=dict(
        block, value=value, text="the figures file", scale=drift.anchor_scale(block["anchor"]),
        candidates=[], candidate_texts=[]))


# ------------------------------------------------------------------------------------------------
# The members of the routers the time limits link
# ------------------------------------------------------------------------------------------------

def ladder_of(contracts, lists, blocks):
    """The routers of the time ladder that have a cascade, from the shortest limit up ("flash-lite", "flash", "pro"), or
    [] where fewer than two have one: each of them falls back on the router under it (see references)."""
    ladder = [router for router in drift.time_ladder(contracts.get("routers") or {})
              if router in blocks and (drift.CONTRACT_FALLBACKS, router) in lists]
    return ladder if len(ladder) >= 2 else []


def references(contracts, lists, blocks):
    """{router: the public name of the router it falls back on}: each router of the ladder but the lowest names the
    router under it in its cascade, which LiteLLM then walks in its turn, so that a member written once is reached from
    every router above its own."""
    ladder = ladder_of(contracts, lists, blocks)
    return {upper: drift.ROUTER_PUBLIC_NAMES[lower] for lower, upper in zip(ladder, ladder[1:])}


def ladder_homes(contracts, entries, scores, lists, blocks, active):
    """({router: [names]}, {router: {name: conditions}}, {router: {"entered": [...], "left": [...]}}, [(name, kept name)]) of the
    routers of the time ladder ("flash-lite", "flash", "pro"), judged on the figures file. A member has ONE home among
    them (see drift.ladder_home): the highest router whose threshold and limit it meets, since the routers above it reach
    it through the router each falls back on.

    * The members of a router's last resort, and the members a placement of that router holds, stay where a person put
      them; an entry held in two routers of the ladder is refused, since it would have two homes.
    * One MODEL has one home, at one level: of the entries that are the same model of the same provider (the same model
      id and base address, see drift.quota_identity), only the one that belongs highest is kept, the best index then
      the first in the template deciding between those of one router, and a held one being the one kept. The others
      leave the three routers and are returned last, with the entry kept in their place: one that no other router and
      no client names is then a model nobody calls, which the checks say, and whether it goes or is called by name is a
      person's decision.

    The members that stay keep their order, and those that enter follow, in the order of the ladder from the top, so
    that the ranking places them. Every member is written under the fewest conditions it has in the cascades of the
    ladder, the first of them from the top on a tie, so that a member is never under a key it does not read where
    another cascade has it under fewer; a second run gives the same members."""
    routers = contracts.get("routers") or {}
    ladder = ladder_of(contracts, lists, blocks)
    current = {router: list(lists[(drift.CONTRACT_FALLBACKS, router)]) for router in ladder}
    if not ladder:
        return current, {}, {}, []
    union = []
    for router in reversed(ladder):
        union += [name for name in current[router] if name not in union]
    mappings, by_slug, families = synthetic_ranking(contracts.get("models") or {}, entries)
    scale = drift.eci_scale({"status": "read", "eci": capabilities(contracts.get("models") or {}, entries)}, contracts)
    arena, _ = drift.arena_estimates(entries, union)
    contracts_of = {router: resolved(drift.effective_contract(routers, router), router, scores.get("thresholds") or {})
                    for router in ladder}
    top = ladder[-1]
    rows = {row["name"]: row for row in drift.router_rows(union, contracts_of[top], mappings, by_slug, families, scale=scale,
                                                          points=drift.code_points(contracts), arena=arena)}
    held = {}
    for router in ladder:
        for name in list(contracts_of[router]["last_resort"]["members"]) + [item["entry"] for item in placements_of(contracts, router)]:
            if name in held and held[name] != router:
                raise OrderError('"%s" is held in "%s" and in "%s" (a last resort or a placement), and a member of the ladder has '
                                 "one home" % (name, drift.ROUTER_PUBLIC_NAMES[held[name]], drift.ROUTER_PUBLIC_NAMES[router]))
            held[name] = router
    home = {name: held.get(name) or drift.ladder_home(rows[name]["intelligence"], rows[name]["delay"], contracts_of)
            for name in union}
    groups = {}
    for name in union:
        identity = drift.quota_identity(active[name]) if name in active else None
        if identity is not None:
            groups.setdefault(identity, []).append(name)
    left_out = []
    for names in groups.values():
        if len(names) < 2:
            continue
        pinned = [name for name in names if name in held]
        if len(pinned) > 1:
            raise OrderError("%s are one model of one provider, and each is held in a router of the ladder (a last resort or "
                             "a placement): a model has one home" % ", ".join('"%s"' % name for name in pinned))
        if pinned:
            kept = pinned[0]
        else:
            highest = max(ladder.index(home[name]) for name in names)
            candidates = [name for name in names if ladder.index(home[name]) == highest]
            kept = max(candidates, key=lambda name: (rows[name]["intelligence"] is not None, rows[name]["intelligence"] or 0,
                                                     -union.index(name)))
        left_out += [(name, kept) for name in names if name != kept]
    gone = {name for name, _ in left_out}
    new = {}
    for router in ladder:
        new[router] = [name for name in current[router] if home[name] == router and name not in gone]
        new[router] += [name for name in union if name not in current[router] and home[name] == router and name not in gone]
    conditions = {}
    for router in reversed(ladder):
        for name, under in blocks[router][2]:
            if name not in conditions or len(under) < len(conditions[name]):
                conditions[name] = under
    entering = {router: {name: conditions[name] for name in new[router]} for router in ladder}
    moved = {router: {"entered": [name for name in new[router] if name not in current[router]],
                      "left": [name for name in current[router] if name not in new[router]]} for router in ladder}
    return new, entering, moved, left_out


# ------------------------------------------------------------------------------------------------
# Placements
# ------------------------------------------------------------------------------------------------

def placements_of(contracts, router):
    """The placements the contracts write for "router", a list of mappings, in the order written."""
    block = contracts.get("placements")
    items = block.get(router) if isinstance(block, dict) else None
    return list(items) if isinstance(items, list) else []


def place(base, placements, router):
    """"base" (the computed order of the members nobody placed) with the placements applied: those that say "after"
    first, then the ranks from the smallest, then those that say "last". Raises OrderError for a placement that does not
    hold, which is never settled by moving it."""
    order = list(base)
    names = [item["entry"] for item in placements]
    wanted = {item["entry"] for item in placements}
    if len(wanted) != len(names):
        raise OrderError('"%s" places an entry twice' % router)
    ranks = [item["rank"] for item in placements if "rank" in item]
    for rank in sorted(set(ranks)):
        if ranks.count(rank) > 1:
            raise OrderError('"%s": two placements take the rank %d' % (router, rank))
    pending = [item for item in placements if "after" in item]
    while pending:
        progress = False
        for item in list(pending):
            if item["after"] in order:
                order.insert(order.index(item["after"]) + 1, item["entry"])
                pending.remove(item)
                progress = True
        if not progress:
            raise OrderError('"%s": %s placed after an entry that is not in the cascade, or in a cycle' % (
                router, ", ".join('"%s"' % item["entry"] for item in pending)))
    for item in sorted((item for item in placements if "rank" in item), key=lambda item: item["rank"]):
        order.insert(item["rank"] - 1, item["entry"])
    order += [item["entry"] for item in placements if item.get("last")]
    held = [order.index(item["entry"]) for item in sorted((item for item in placements if "rank" in item),
                                                          key=lambda item: item["rank"])]
    if held != sorted(held):
        raise OrderError('"%s": the placements by rank are not in the order of their ranks' % router)
    for item in placements:
        # A rank is the place itself, or a nearer one when the cascade has fewer members than the rank says, since an entry
        # the template lost leaves a gap and the others keep their order.
        if "rank" in item and order.index(item["entry"]) + 1 > item["rank"]:
            raise OrderError('"%s": the rank %d of "%s" is not held, the placements take places before it' % (
                router, item["rank"], item["entry"]))
        if "after" in item and order.index(item["entry"]) != order.index(item["after"]) + 1:
            raise OrderError('"%s": "%s" is placed after "%s" and a rank separates them' % (
                router, item["entry"], item["after"]))
    return order


# ------------------------------------------------------------------------------------------------
# The order of one router
# ------------------------------------------------------------------------------------------------

def fr(value):
    """A figure as the document writes it: one decimal, a comma."""
    return ("%.1f" % value).replace(".", ",")


def fr_hundredth(value):
    """A time as the document writes it: two decimals, a comma. One decimal hides the hundredths that break a tie between
    two members, so a move would show no reason."""
    return ("%.2f" % value).replace(".", ",")


def fr_media(value):
    """A figure of the media endpoints as the document writes it: the decimals the figures file keeps, a comma. One decimal
    would write a word error rate of 2.65 % as 2,6 %."""
    return "{:g}".format(value).replace(".", ",")


def explain_row(row, tag, threshold, code, eci=None, rating=None, limited=False):
    """What placed a member the ranking placed, in the document's words: its figure and where it comes from, or that no
    figure places it, or that it is a last resort route. "tag" is how the order took the row: main, below, loose or tail.
    "limited" says the router has a time limit, behind which a member with no measured time stands."""
    if tag == "tail":
        return "route virtuelle : dernier recours"
    if tag == "loose":
        return "non mesuré : en queue des gratuits"
    if code and row["code_position"] is not None:
        figure = ("position de code estimée %d %% d'après l'indice %s" % (round(row["code_position"]), fr(row["intelligence"]))
                  if row["code_estimated"] else "position de code Epoch %d %%" % round(row["code_position"]))
    elif row["intelligence"] is not None:
        figure = "indice AA %s" % fr(row["intelligence"]) if not row["estimated"] else (
            "indice estimé %s d'après l'ECI Epoch %s" % (fr(row["intelligence"]), fr(eci)) if eci is not None
            else "indice estimé %s d'après le score LMArena %s (%s)" % (fr(row["intelligence"]), fr(rating), drift.LMARENA_ATTRIBUTION)
            if rating is not None else "indice estimé %s (ECI Epoch)" % fr(row["intelligence"]))
    else:
        figure = "aucun indice"
    if row["first_answer"] is not None:
        figure += ", %s s avant le premier mot" % fr_hundredth(row["first_answer"])
    elif row.get("delay") is not None:
        figure += ", %s s avant le premier mot" % fr_hundredth(row["delay"])
    if limited and row.get("delay") is None:
        figure += " ; délai non mesuré : après ceux qui en ont un"
    if tag == "below":
        figure = "sous le seuil de %s : après ceux qui le respectent ; %s" % (fr(threshold), figure) if threshold is not None else figure
    return figure


def ranked_order(router, members, contracts, entries, scores, lists, active):
    """The order of the members of a router that has a contract, before its placements: conforming, under the threshold,
    unmeasured, last resort. The ranking is "check_LiteLLM_model_drift.py"'s, fed with the figures file. Also what says why
    each member is where it is: {name: {"row": the ranking's row, "why": the sentence}} for every member, the placed ones included
    (their row is the figures they would have, their sentence the caller's to write)."""
    mappings, by_slug, families = synthetic_ranking(contracts.get("models") or {}, entries)
    scale = drift.eci_scale({"status": "read", "eci": capabilities(contracts.get("models") or {}, entries)}, contracts)
    points = drift.code_points(contracts)
    contract = resolved(drift.effective_contract(contracts["routers"], router), router, scores.get("thresholds") or {})
    ranking = contract["ranking"]
    quality = None
    if ranking["criterion"] == "code_quality":
        quality = {name: {"positions": {}, "position": entries.get(name, {}).get("epoch_code_position"), "why": None}
                   for name in members}
    arena, _ = drift.arena_estimates(entries, members)
    all_rows = drift.router_rows(members, contract, mappings, by_slug, families, quality=quality, scale=scale,
                                 points=points, arena=arena)
    placed = {item["entry"] for item in placements_of(contracts, router)}
    rows = [row for row in all_rows if row["name"] not in placed]
    last_resort = contract["last_resort"]["members"]
    main = [row for row in rows if row["kind"] == "conforming" and not row["last_resort"]]
    below = [dict(row, kind="conforming") for row in rows if row["kind"] == "below_threshold"]
    loose = [row["name"] for row in rows if row["kind"] not in ("conforming", "below_threshold", "over_limit") and not row["last_resort"]]
    # Over the limit: only a member "ladder_homes" does not judge, one a person put there, which then stays where it is.
    over = [row["name"] for row in rows if row["kind"] == "over_limit"]
    tail = [name for name in last_resort if name in {row["name"] for row in rows if row["last_resort"]}]
    limit = contract.get("time_limit")
    order = drift.contract_order(main, ranking, limit) + drift.contract_order(below, ranking, limit) + loose + over + tail
    threshold = contract["intelligence_threshold"].get("value")
    tags = {row["name"]: "main" for row in main} | {row["name"]: "below" for row in below} \
        | {name: "loose" for name in loose} | {name: "tail" for name in tail}
    code = quality is not None
    limited = (limit or {}).get("seconds") is not None
    info = {row["name"]: {"row": row, "why": explain_row(row, tags[row["name"]], threshold, code, entries.get(row["name"], {}).get("epoch_eci"),
                                                         None if row["name"] not in arena else entries[row["name"]].get("lmarena_rating"),
                                                         limited) if row["name"] in tags
                          else row["verdict"] if row["name"] in over else None}
            for row in all_rows}
    return order, info


SPEECH_FIGURES = ("aa_wer_index", "aa_elo", "aa_image_elo")
# The column that shows a figure of the media endpoints, by the figure.
WER_COLUMN, ELO_COLUMN = "Taux d'erreur", "Elo"


def speech_order(router, members, spec, entries, placements):
    """(the order of the members nobody placed, {name: {"row": None, "why": sentence}}) of a router ranked on a figure of
    Artificial Analysis's media endpoints: the members that have it, the best first (the lowest word error rate, the highest Elo),
    then the members that have none, in the order the template has them. A member a placement holds takes no part. For the image
    figure, a member Artificial Analysis does not measure and LMArena's text-to-image leaderboard does is given the Elo its rating
    would have by the monotone line fitted on the members that have both, said estimated, and ordered among the others. Each
    member's facts also carry its figure, a placed one's included: "column", "value" (None when it has none) and "estimated"."""
    key, lower = spec["figure"], spec["figure"] == "aa_wer_index"
    placed = {item["entry"] for item in placements}
    free = [name for name in members if name not in placed]
    value = {name: entries[name][key] for name in members if drift.figure(entries.get(name, {}).get(key)) is not None}
    estimated = {}
    if key == "aa_image_elo" and {"lmarena_image", "lmarena_image_edit"} & set(spec.get("sources", ())):
        pairs = [(figures["lmarena_rating"], figures[key]) for name, figures in entries.items()
                 if name in members and drift.figure(figures.get("lmarena_rating")) is not None
                 and drift.figure(figures.get(key)) is not None]
        points = drift.monotone_points(pairs)
        if points is not None:
            for name in members:
                rating = drift.figure(entries.get(name, {}).get("lmarena_rating"))
                if name not in value and rating is not None:
                    estimated[name] = round(drift.eci_to_index(rating, points), 2)
    value.update(estimated)
    measured = [name for name in free if name in value]
    ordered = sorted(measured, key=lambda name: ((1 if lower else -1) * value[name], members.index(name)))
    loose = [name for name in free if name not in value]
    label = "taux d'erreur AA %s %%" if lower else "Elo AA %s"
    info = {name: {"row": None, "why": label % fr_media(value[name]) if name not in estimated else
                   "Elo estimé %s d'après le score LMArena %s (%s)" % (
                       fr_media(value[name]), fr(entries[name]["lmarena_rating"]), drift.LMARENA_ATTRIBUTION)} for name in measured}
    info.update({name: {"row": None, "why": "non mesuré : en queue des gratuits"} for name in loose})
    info.update({name: {"row": None, "why": None} for name in members if name in placed})
    column = WER_COLUMN if lower else ELO_COLUMN
    for name, facts in info.items():
        facts.update(column=column, value=value.get(name), estimated=name in estimated)
    return ordered + loose, info


def cascade_orders(text, contracts, scores, explain=None, moved=None):
    """{router: [names]} for every cascade of the template, head first, in the order the rules give, or raises
    OrderError. "text" is the template, "contracts" the parsed contracts file and "scores" the parsed figures file. A dict
    given as "explain" is filled with {router: {name: {"row": the ranking's row or None, "why": what placed it}}}, and, for a
    router ranked on a figure of the media endpoints, the "column", "value" and "estimated" of that figure. The routers of
    the time ladder hold the members whose home they are (see ladder_homes): a dict given as "moved" is filled with
    {router: {"entered": [...], "left": [...]}} of those, with "entering": {name: conditions}, with "left_out": [(name, the
    entry of the same model kept)], and with "referred": {router: (place, public name)}, the reference each router of the
    ladder writes to the router it falls back on, before its last resort."""
    template, problems = drift.read_template(text)
    if template is None:
        raise OrderError("the template cannot be read: %s" % "; ".join(problems))
    lists = drift.router_orders(template["document"])
    active = {entry["name"]: entry for entry in template["active"] if isinstance(entry["name"], str)}
    entries = figures_of(scores)
    blocks = cascade_blocks(text.split("\n"))
    ladder, entering, changes, left_out = ladder_homes(contracts, entries, scores, lists, blocks, active)
    lists = dict(lists)
    lists.update({(drift.CONTRACT_FALLBACKS, router): names for router, names in ladder.items()})
    falls_back_on = references(contracts, lists, blocks)
    if moved is not None:
        moved.update(changes)
        moved["entering"] = entering
        moved["left_out"] = left_out
        moved["referred"] = {}
    ranked_by = contracts.get("ranked_by") if isinstance(contracts.get("ranked_by"), dict) else {}
    orders = {}
    for router in drift.ROUTER_PUBLIC_NAMES:
        members = lists.get((drift.CONTRACT_FALLBACKS, router))
        if members is None or router in drift.TWIN_BASES:
            continue
        # A placement of an entry the template has lost is a stale row, said and never refused: a deletion leaves it behind,
        # as it leaves the mapping of the entry, for a person to remove.
        placements = [item for item in placements_of(contracts, router) if item["entry"] in members]
        mapped = {item["entry"] for item in placements}
        spec = ranked_by.get(router)
        if not isinstance(spec, dict):
            raise OrderError('the contracts state no figure for "%s", which has a cascade: "ranked_by" gives the figure that ranks each '
                             "router and its sources, by priority" % router)
        if spec.get("figure") in SPEECH_FIGURES:
            base, info = speech_order(router, members, spec, entries, placements)
        elif router in (contracts.get("routers") or {}):
            base, info = ranked_order(router, members, contracts, entries, scores, lists, active)
        else:
            # No source ranks these members, so a placement says where one stands; one with none goes to the tail of the free
            # members in the order the template has it, which is where the drift run writes an addition.
            base = [name for name in members if name not in mapped]
            info = {name: {"row": None, "why": "non mesuré : en queue des gratuits"} for name in base}
        order = place(base, placements, router)
        if sorted(order) != sorted(members):
            raise OrderError('the order of "%s" is not a permutation of its members' % router)
        orders[router] = order
        if router in falls_back_on and moved is not None:
            # The reference goes after every member of the router's own and before its last resort, so that every model of
            # the ladder is tried before any virtual route; "last" placements stay behind it.
            closing = set(drift.effective_contract(contracts["routers"], router)["last_resort"]["members"]) | {
                item["entry"] for item in placements if item.get("last")}
            moved["referred"][router] = (next((index for index, name in enumerate(order) if name in closing), len(order)),
                                         falls_back_on[router])
        if explain is not None:
            hand = {item["entry"]: item for item in placements}
            explain[router] = {name: dict(info.get(name) or {"row": None},
                                          why=("placé à la main : %s" % hand[name]["reason"].strip().rstrip(".") if name in hand
                                               else (info.get(name) or {}).get("why")))
                               for name in order}
    return orders


# ------------------------------------------------------------------------------------------------
# The files
# ------------------------------------------------------------------------------------------------

def ordered_template(text, contracts, scores, explain=None, moved=None):
    """"text" with its cascades in the order of the rules, the private twins written from them, and its "head" table
    written from the cascades: (the text, the orders, the twins' included). A row of the table that is not what writing it
    from the cascades gives is left as it is, as the drift run leaves it, and "--check" says so; a twin's row is always
    written, since nothing but this script writes it. "moved" is filled as cascade_orders says, and its "untied" with the
    rows left as they are, as rewrite_heads gives them."""
    moved = {} if moved is None else moved
    orders = cascade_orders(text, contracts, scores, explain, moved)
    trusted = drift.trusted_heads(text)
    new_text = write_cascades(text, orders, moved.get("entering"), moved.get("referred"))
    new_text, twin_orders = write_twins(new_text)
    new_text, _ = drift.rewrite_heads(new_text, list(trusted) + list(twin_orders), moved.setdefault("untied", []))
    return new_text, dict(orders, **twin_orders)


# ------------------------------------------------------------------------------------------------
# The private twins: a router's "Private-Data" members, in its order
# ------------------------------------------------------------------------------------------------

TWIN_ALIAS_SECTION = "  model_group_alias:"


def twin_comment(router, number, falls_back_on=None):
    """The comment that opens the cascade of the twin of "router", numbered after the routers'; "falls_back_on" is the
    public name of the twin it falls back on, if any."""
    public = drift.ROUTER_PUBLIC_NAMES[router]
    return [
        '    # %d. %s -- the "Private-Data" members of "%s", in its order, under the same keys.'
        % (number, drift.PRIVATE_TWINS[router].upper(), public),
        "    # For a key that may reach private data alone: its head is private by construction, which a key naming",
        '    # "%s" would not get, since LiteLLM checks a key before each fallback and not the head of the router it names.' % public,
    ] + (['    # Where "%s" falls back on a router, it falls back on that router\'s twin, "%s".' % (public, falls_back_on)]
         if falls_back_on else []) + [
        '    # WRITTEN by "generate_cascade_order.py" from that cascade and the data group of each member, and refused by the CI',
        "    # where it is anything else: never edit it by hand.",
    ]


def private_names(text):
    """The names of the entries of the template, rendered with every key given, that are in "Private-Data" wherever they
    are declared: a name declared twice is private only when each of its entries is."""
    template, problems = drift.read_template(text)
    if template is None:
        raise OrderError("the template cannot be read: %s" % "; ".join(problems))
    groups = {}
    for item in template["document"].get("model_list") or []:
        if not isinstance(item, dict) or not isinstance(item.get("model_name"), str):
            continue
        info = item.get("model_info") if isinstance(item.get("model_info"), dict) else {}
        held = info.get("access_groups") if isinstance(info.get("access_groups"), list) else []
        groups.setdefault(item["model_name"], []).append(drift.PRIVATE_DATA_GROUP in held)
    return {name: all(flags) for name, flags in groups.items()}


def twin_block_span(lines, blocks, twin):
    """(first, end) of the lines of the twin's whole block, from the comment that opens it to the "endif" that closes it,
    "end" exclusive; None when the twin has no cascade, or when the lines around it are not the ones this script writes."""
    if twin not in blocks:
        return None
    router_line = blocks[twin][0] - 1
    start = router_line - 2
    if start < 0 or lines[start] != "{%% if head['%s'] %%}" % twin or not lines[start + 1].startswith("{% filter "):
        return None
    while start > 0 and lines[start - 1].startswith("    #"):
        start -= 1
    end = blocks[twin][1] + 1
    if end >= len(lines) or not ENDIF_LINE.fullmatch(lines[end]):
        return None
    return start, end + 1


def twin_lines(router, members, number):
    """The lines of the whole block of the twin of "router", for "members" ([(name, conditions)], head first). A twin holds
    the "Private-Data" members alone, so the one it falls back on can have none under the keys given and not be served, where a
    router always is: the filter that takes the head out of the cascade then takes that name out too, since LiteLLM refuses
    the request that reaches a name nobody serves."""
    twin = drift.PRIVATE_TWINS[router]
    public = drift.ROUTER_PUBLIC_NAMES[twin]
    references = [name for name, _ in members if name in drift.ROUTER_OF_PUBLIC_NAME]
    return twin_comment(router, number, references[0] if references else None) + [
        "{%% if head['%s'] %%}" % twin,
        "{%% filter replace('    - %s:\\n', '    - %s: []\\n') | replace('        - ' ~ head['%s'] ~ '\\n', '', 1) | replace(': []\\n        - ', ':\\n        - ')%s %%}"
        % (public, public, twin, "".join(
            " | replace('' if head['%s'] else '        - %s\\n', '')" % (drift.ROUTER_OF_PUBLIC_NAME[name], name)
            for name in references)),
        "    - %s:" % public,
    ] + cascade_lines(members) + ["{% endfilter %}", "{% endif %}"]


def twin_written(lines, block, private):
    """[(name, conditions)] of the twin of the router whose cascade is "block" (see cascade_blocks), as its lines are
    written: the router's "Private-Data" members in its order, and in place of the router the cascade falls back on, that
    router's twin, so that a twin falls back on the twin of the router under it as its router does. A reference to a
    router with no twin is left out: it could lead the key of the twin off "Private-Data"."""
    first, last, members = block
    queue = list(members)
    written = []
    for line in lines[first:last]:
        match = MEMBER_LINE.fullmatch(line)
        if not match:
            continue
        name = match.group("name")
        if name in drift.ROUTER_OF_PUBLIC_NAME:
            target = drift.PRIVATE_TWINS.get(drift.ROUTER_OF_PUBLIC_NAME[name])
            if target is not None:
                written.append((drift.ROUTER_PUBLIC_NAMES[target], ()))
            continue
        member = queue.pop(0)
        if private.get(member[0]):
            written.append(member)
    return written


def write_twins(text):
    """"text" with the whole block of each private twin written from its router's cascade, a row of the "head" table and
    an alias for each where they are missing (the row is written by rewrite_heads after): (the text, {twin: [names]}, head
    first, the members alone). A twin is written for each router of drift.PRIVATE_TWINS that has a cascade, after the last
    cascade of the template, and its block is replaced whole, so that nothing in it is kept from a hand. A twin falls back on
    the twin of the router its router falls back on (see twin_written). Raises OrderError when the lines around a twin are
    not the ones this script writes."""
    private = private_names(text)
    orders = {}
    numbered = sum(1 for router in drift.ROUTER_PUBLIC_NAMES if router not in drift.TWIN_BASES)
    for number, (router, twin) in enumerate(drift.PRIVATE_TWINS.items(), numbered + 1):
        lines = text.split("\n")
        blocks = cascade_blocks(lines)
        if router not in blocks:
            continue
        members = [(name, conditions) for name, conditions in blocks[router][2] if private.get(name)]
        block = twin_lines(router, twin_written(lines, blocks[router], private), number)
        span = twin_block_span(lines, blocks, twin)
        if span is None and twin in blocks:
            raise OrderError('the cascade of "%s" is not wrapped in the lines this script writes: delete its block and run it again'
                             % drift.ROUTER_PUBLIC_NAMES[twin])
        if span is None:
            last = max(end for _, end, _ in blocks.values()) + 1
            if last >= len(lines) or not ENDIF_LINE.fullmatch(lines[last]):
                raise OrderError("the last cascade of the template is not closed by an \"endif\", after which a twin is written")
            span = (last + 1, last + 1)
            block = [""] + block
        lines[span[0]:span[1]] = block
        lines = ensure_twin_row(lines, router, twin)
        lines = ensure_twin_alias(lines, twin)
        text = "\n".join(lines)
        orders[twin] = [name for name, _ in members]
    return text, orders


def twin_references(text):
    """{twin: the public name of the twin it falls back on} for the twins of "text" that fall back on one."""
    lines = text.split("\n")
    found = {}
    for twin in drift.TWIN_BASES:
        block = cascade_blocks(lines).get(twin)
        named = [match.group("name") for match in map(MEMBER_LINE.fullmatch, lines[block[0]:block[1]] if block else [])
                 if match and match.group("name") in drift.ROUTER_OF_PUBLIC_NAME]
        if named:
            found[twin] = named[0]
    return found


def ensure_twin_row(lines, router, twin):
    """"lines" with a row of the "head" table for "twin", right after its router's, where it has none: a placeholder that
    rewrite_heads writes again from the cascade."""
    rows = drift.read_head("\n".join(lines))
    if rows is None or router not in rows:
        raise OrderError('the "head" table has no row of "%s", after which the row of its twin is written' % router)
    if twin in rows:
        return lines
    row = rows[router]
    if row["comma"]:
        return lines[:row["line"] + 1] + ["%s'%s': false," % (row["lead"], twin)] + lines[row["line"] + 1:]
    # The router's row is the last of the table: it takes the comma, and the twin's row closes the table.
    return (lines[:row["line"]] + [drift.head_row_text(router, dict(row, comma=","), row["chain"]),
                                   "%s'%s': false" % (row["lead"], twin)] + lines[row["line"] + 1:])


def ensure_twin_alias(lines, twin):
    """"lines" with the alias of "twin" at the end of the aliases, where it has none."""
    public = drift.ROUTER_PUBLIC_NAMES[twin]
    alias = '    "%s": "{{ head[\'%s\'] }}"' % (public, twin)
    if alias in lines:
        return lines
    start = next((index for index, line in enumerate(lines) if line == TWIN_ALIAS_SECTION), None)
    if start is None:
        raise OrderError("the template has no line %r, under which the alias of a twin is written" % TWIN_ALIAS_SECTION.strip())
    end = start + 1
    while end < len(lines) and lines[end].strip() and (lines[end].startswith("{%") or lines[end].startswith("    ")):
        end += 1
    return lines[:end] + ["{%% if head['%s'] %%}" % twin, alias, "{% endif %}"] + lines[end:]


def table_rows(lines, router_public):
    """(first, last) of the lines of the rows of the table under "### `Auto-X`" in "lines", without its header and its
    separator, or None."""
    heading = "### `%s`" % router_public
    start = next((index for index, line in enumerate(lines) if line.strip() == heading), None)
    if start is None:
        return None
    index = start + 1
    while index < len(lines) and not lines[index].lstrip().startswith("|"):
        if lines[index].startswith("#"):
            return None
        index += 1
    index += 2
    first = index
    while index < len(lines) and lines[index].lstrip().startswith("|"):
        index += 1
    return first, index


def generated_cells(facts):
    """[(column, text)] of the cells of a table row that the figures and the placements write: the intelligence index, the
    code position, the time to the first word, the figure of a router of the media endpoints and the reason. A member with no row of the ranking (a router with no
    contract) has no figure to write and keeps those cells."""
    row, why = facts["row"], facts["why"]
    cells = []
    if row is not None:
        index = "—" if row["intelligence"] is None else fr(row["intelligence"]) + (" (estimé)" if row["estimated"] else "")
        place = row.get("code_position")
        cells += [("Indice", index),
                  ("Position de code", "—" if place is None else "%d %%%s" % (round(place), " (estimé)" if row["code_estimated"] else "")),
                  ("Délai", "—" if (row["first_answer"] if row["first_answer"] is not None else row.get("delay")) is None
                   else fr_hundredth(row["first_answer"] if row["first_answer"] is not None else row["delay"]) + " s")]
    if facts.get("column"):
        value = facts.get("value")
        cells.append((facts["column"], "—" if value is None else fr_media(value) + (" %" if facts["column"] == WER_COLUMN else "")
                      + (" (estimé)" if facts.get("estimated") else "")))
    if why:
        cells.append(("Raison", why.replace("|", "/")))
    return cells


def entering_rows(lines, orders, moved):
    """{router: {name: line}} of the rows to write for the members that enter a table ("moved", see cascade_orders): the
    member's row in another table, the first one up the ladder that has it, with its cells put in the columns of the table
    it enters by their headings, and a dash where that table has none. The cells a person writes (provider, billing,
    level) are those of the entry, whichever router it is in; the rank and the cells the rules write are written again."""
    found = {}
    for router in orders:
        span = table_rows(lines, drift.ROUTER_PUBLIC_NAMES[router])
        if span is None:
            continue
        header = [cell.strip() for cell in lines[span[0] - 2].strip().strip("|").split("|")]
        for line in lines[span[0]:span[1]]:
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            match = re.fullmatch(r"`([^`]+)`", cells[1]) if len(cells) > 1 else None
            if match and len(cells) == len(header):
                found.setdefault(match.group(1), []).append((router, dict(zip(header, cells))))
    wanted = {}
    routers = [name for name in moved if name in orders]
    for router, change in moved.items():
        if router not in routers or not change["entered"]:
            continue
        span = table_rows(lines, drift.ROUTER_PUBLIC_NAMES[router])
        if span is None:
            continue
        header = [cell.strip() for cell in lines[span[0] - 2].strip().strip("|").split("|")]
        ladder = list(reversed(routers))
        for name in change["entered"]:
            sources = sorted((item for item in found.get(name, []) if item[0] != router),
                             key=lambda item: ladder.index(item[0]) if item[0] in ladder else len(ladder))
            if sources:
                cells = sources[0][1]
                wanted.setdefault(router, {})[name] = "| " + " | ".join(cells.get(column, "—") for column in header) + " |"
    return wanted


def ordered_routing(text, orders, heads=None, explain=None, moved=None):
    """"text" (docs/ROUTING.md) with the rows of each router's table in the order of "orders", ranks rewritten, the head's
    "tête" on the first row and no other, and the rows of entries the template no longer has left at the end. A member
    that entered a table of the ladder gets the row it has in another table (see entering_rows), and the row of a member
    that left one goes. A table whose rows are not exactly the members is left to "check_routing_document.py", which says
    so."""
    lines = text.split("\n")
    moved = moved or {}
    fresh = entering_rows(lines, orders, moved)
    for router in drift.ROUTER_PUBLIC_NAMES:
        if router not in orders or router in drift.TWIN_BASES:
            continue
        span = table_rows(lines, drift.ROUTER_PUBLIC_NAMES[router])
        if span is None:
            continue
        rows = dict(fresh.get(router, {}))
        extra = []
        left = set((moved.get(router) or {}).get("left", ()))
        for line in lines[span[0]:span[1]]:
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            match = re.fullmatch(r"`([^`]+)`", cells[1]) if len(cells) > 1 else None
            if match and match.group(1) in orders[router] and match.group(1) not in rows:
                rows[match.group(1)] = line
            elif not (match and match.group(1) in left):
                extra.append(line)
        if set(rows) != set(orders[router]):
            continue
        header = [cell.strip() for cell in lines[span[0] - 2].strip().strip("|").split("|")]
        written = []
        for number, name in enumerate(orders[router], 1):
            cells = [cell.strip() for cell in rows[name].strip().strip("|").split("|")]
            cells[0] = "1 (tête)" if number == 1 else str(number)
            facts = (explain or {}).get(router, {}).get(name)
            if facts and len(cells) == len(header):
                for column, text_of in generated_cells(facts):
                    if column in header:
                        cells[header.index(column)] = text_of
            written.append("| " + " | ".join(cells) + " |")
        lines[span[0]:span[1]] = written + extra
    return "\n".join(lines)


# What the section of a twin says above its table, in French as the document is: the router it is the twin of, three times.
TWIN_SECTION_TEXT = (
    "Les membres `Private-Data` de `%s`, dans son ordre et sous les mêmes clés : le routeur que tient la clé qui ne doit "
    "atteindre que des données privées, celle de la seconde connexion d'Open WebUI. Sa tête est privée par construction, ce "
    "que n'aurait pas une clé qui nommerait `%s` lui-même : LiteLLM vérifie la clé avant chaque secours, mais pas la tête du "
    "routeur qu'elle nomme. `generate_cascade_order.py` écrit ce tableau à partir de celui de `%s`, comme il écrit la "
    "cascade : il ne se modifie pas à la main.")


# What it adds for a twin that falls back on another: the twin, and the router whose fallback it follows.
TWIN_FALLBACK_TEXT = " Après ses membres, il se replie sur `%s`, le jumeau du routeur sur lequel se replie `%s`."


def section_span(lines, heading):
    """(first, end) of the lines of the section under "heading", up to the next heading, "end" exclusive, or None."""
    start = next((index for index, line in enumerate(lines) if line.strip() == heading), None)
    if start is None:
        return None
    end = next((index for index in range(start + 1, len(lines)) if lines[index].startswith("#")), len(lines))
    return start, end


def twin_sections(text, orders, references=None):
    """"text" (docs/ROUTING.md) with the section of each private twin of "orders" written again, right after its router's:
    its router's rows for the twin's members, in the twin's order, ranks rewritten and the head's "tête" on the first. A
    twin whose router has no table, or no section, gets none, which "check_routing_document.py" says. "references" ({twin:
    the public name of the twin it falls back on}, see twin_references) adds the sentence that names it."""
    references = references or {}
    lines = text.split("\n")
    for twin in drift.TWIN_BASES:
        span = section_span(lines, "### `%s`" % drift.ROUTER_PUBLIC_NAMES[twin])
        if span is not None:
            del lines[span[0]:span[1]]
    for router, twin in drift.PRIVATE_TWINS.items():
        public = drift.ROUTER_PUBLIC_NAMES[router]
        span = table_rows(lines, public)
        section = section_span(lines, "### `%s`" % public)
        if twin not in orders or span is None or section is None:
            continue
        header = lines[span[0] - 2]
        rows = {}
        for line in lines[span[0]:span[1]]:
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            match = re.fullmatch(r"`([^`]+)`", cells[1]) if len(cells) > 1 else None
            if match:
                rows.setdefault(match.group(1), cells)
        written = []
        for name in orders[twin]:
            if name in rows:
                cells = list(rows[name])
                cells[0] = "1 (tête)" if not written else str(len(written) + 1)
                written.append("| " + " | ".join(cells) + " |")
        columns = [cell.strip() for cell in header.strip().strip("|").split("|")]
        lines[section[1]:section[1]] = [
            "### `%s`" % drift.ROUTER_PUBLIC_NAMES[twin], "", TWIN_SECTION_TEXT % (public, public, public)
            + (TWIN_FALLBACK_TEXT % (references[twin], public) if twin in references else ""), "", "<details open>",
            "<summary>Tableau : %s</summary>" % " · ".join(columns), "", header, lines[span[0] - 1]] + written + ["", "</details>", ""]
    return "\n".join(lines)


def outputs(template_text, contracts, scores, routing_text, moved=None):
    """(the template, the routing document) as the rules write them. "moved" is filled as cascade_orders says."""
    explain = {}
    moved = {} if moved is None else moved
    new_template, orders = ordered_template(template_text, contracts, scores, explain, moved)
    return new_template, twin_sections(ordered_routing(routing_text, orders, explain=explain, moved=moved), orders,
                                       twin_references(new_template))


def load(template_path, contracts_path, scores_path):
    text = Path(template_path).read_text(encoding="utf-8")
    contracts, problems = drift.load_contracts(contracts_path)
    if problems or not isinstance(contracts, dict):
        raise OrderError("; ".join(problems) or "the contracts are no mapping")
    scores, problems = drift.parse_scores(Path(scores_path).read_text(encoding="utf-8"))
    if problems or not isinstance(scores, dict):
        raise OrderError("; ".join(problems) or "the figures file is no object")
    return text, contracts, scores


def moves(old, new):
    """[(router, name, old place, new place)] of the members whose place differs, for the cascades of two texts, 0 being
    the place of a member a cascade does not hold."""
    before = cascade_blocks(old.split("\n"))
    after = cascade_blocks(new.split("\n"))
    found = []
    for router in drift.ROUTER_PUBLIC_NAMES:
        if router not in before or router not in after:
            continue
        old_order = [name for name, _ in before[router][2]]
        new_order = [name for name, _ in after[router][2]]
        for name in new_order:
            if name not in old_order or old_order.index(name) != new_order.index(name):
                found.append((router, name, old_order.index(name) + 1 if name in old_order else 0, new_order.index(name) + 1))
        found += [(router, name, old_order.index(name) + 1, 0) for name in old_order if name not in new_order]
    return found


def problems_of(template_text, contracts, scores, routing_text):
    """[(path, old, new)] of the files that are not what the rules write, or raises OrderError."""
    new_template, new_routing = outputs(template_text, contracts, scores, routing_text)
    return [(path, old, new) for path, old, new in ((TEMPLATE, template_text, new_template), (ROUTING, routing_text, new_routing))
            if old != new]


def notices(contracts, template_text):
    """The placements of entries the template no longer has, as lines for a person to remove: said and never refused."""
    template, _ = drift.read_template(template_text)
    if template is None:
        return []
    return ['Placement of "%s" (%s) is for an entry the template no longer has: remove it from %s.' % (
        name, where[len("placements of "):], CONTRACTS.name) for where, name in drift.absent_names(contracts, template)
        if where.startswith("placements of ")]


def untied_problems(untied):
    """The rows of the "head" table that do not follow their cascade, "untied" as rewrite_heads fills it, as lines. Such a
    row may be right today and is wrong the day a figure moves another member to the head: the cascade is written in its
    new order, the row keeps the old head, and every pull request of the drift run is refused until a person finds out
    why."""
    return ['the row of "%s" in the "head" table does not follow its cascade: it says %s, and the cascade gives %s. Write each '
            "member of the cascade under the condition of its provider's key, and the row as the cascade gives it" % (
                router, row, "nothing that can be read" if chain is None else chain) for router, row, chain in untied]


def main(argv=None):
    arguments = list(sys.argv[1:] if argv is None else argv)
    if "--selftest" in arguments:
        return selftest()
    check = "--check" in arguments
    report = "--moves" in arguments
    try:
        text, contracts, scores = load(TEMPLATE, CONTRACTS, SCORES)
        routing = ROUTING.read_text(encoding="utf-8")
        moved = {}
        new_text, new_routing = outputs(text, contracts, scores, routing, moved)
    except OrderError as error:
        print("generate_cascade_order: %s" % error)
        return 2
    for line in notices(contracts, text):
        print("generate_cascade_order: %s" % line)
    for name, kept in moved.get("left_out", ()):
        # A person's decision, never the script's: the entry stays in the model list, and the drift check says so if nothing
        # calls it any more.
        print('generate_cascade_order: NOTICE: "%s" is the same model of the same provider as "%s", which holds that model\'s one '
              "home among %s, so it is in none of them: delete it, or call it by name" % (
                  name, kept, ", ".join(drift.ROUTER_PUBLIC_NAMES[router] for router in drift.time_ladder(contracts["routers"]))))
    if report:
        for router, name, before, after in moves(text, new_text):
            print("%s\t%s\t%d\t%d" % (drift.ROUTER_PUBLIC_NAMES[router], name, before, after))
        return 0
    stale = [(path, old, new) for path, old, new in ((TEMPLATE, text, new_text), (ROUTING, routing, new_routing)) if old != new]
    untied = untied_problems(moved["untied"])
    for line in untied:
        print("generate_cascade_order: %s." % line)
    if check:
        if stale:
            print("generate_cascade_order: %s is not in the order the rules give. Run \"%s\" and commit the result."
                  % (" and ".join(str(Path(path).relative_to(ROOT)) for path, _, _ in stale), COMMAND))
            for _, old, new in stale:
                for line in list(difflib.unified_diff(old.split("\n"), new.split("\n"), lineterm="", n=0))[:40]:
                    print("  " + line)
        if stale or untied:
            return 1
        print("Cascade order: the cascades, the head table and docs/ROUTING.md are in the order the contracts, the placements and the "
              "figures give.")
        return 0
    for path, _, new in stale:
        Path(path).write_text(new, encoding="utf-8")
    print("Cascade order: wrote %d file(s)." % len(stale))
    return 1 if untied else 0


# ------------------------------------------------------------------------------------------------
# Verification cases: Python literals, for the reason CLAUDE.md gives (a fixture on disk is reachable by --fix)
# ------------------------------------------------------------------------------------------------

SELFTEST_TEMPLATE = """\
{% set has = {
  'Gemini': Artificial_Intelligence_LiteLLM_Gemini_API_key is string and Artificial_Intelligence_LiteLLM_Gemini_API_key | length > 0,
  'Groq': Artificial_Intelligence_LiteLLM_Groq_API_key is string and Artificial_Intelligence_LiteLLM_Groq_API_key | length > 0
} %}
{% set head = {
  'pro': 'alpha' if has.Gemini else 'beta',
  'stt': 'one' if has.Groq else false
} %}
model_list:
  - model_name: alpha
    litellm_params: {model: gemini/alpha, api_key: k}
  - model_name: beta
    litellm_params: {model: openrouter/beta, api_key: k}
  - model_name: gamma
    litellm_params: {model: openrouter/gamma, api_key: k}
  - model_name: delta
    litellm_params: {model: groq/delta, api_key: k}
  - model_name: epsilon
    litellm_params: {model: openrouter/epsilon, api_key: k}
  - model_name: zeta
    litellm_params: {model: openrouter/zeta, api_key: k}
  - model_name: omni
    litellm_params: {model: openai/omni, api_key: k, api_base: "http://egress_relay:8080/omniroute/v1"}
  - model_name: one
    litellm_params: {model: groq/one, api_key: k}
  - model_name: two
    litellm_params: {model: groq/two, api_key: k}
router_settings:
  fallbacks:
{% if head['pro'] %}
{% filter replace('    - Auto-Pro:\n', '    - Auto-Pro: []\n') | replace('        - ' ~ head['pro'] ~ '\n', '', 1) | replace(': []\n        - ', ':\n        - ') %}
    - Auto-Pro:
{% if has.Gemini %}
        - alpha
{% endif %}
        - beta
        - gamma
{% if has.Groq %}
        - delta
{% endif %}
        - epsilon
        - zeta
        - omni
{% endfilter %}
{% endif %}
{% if head['stt'] %}
{% filter replace('    - Auto-STT:\n', '    - Auto-STT: []\n') | replace('        - ' ~ head['stt'] ~ '\n', '', 1) | replace(': []\n        - ', ':\n        - ') %}
    - Auto-STT:
{% if has.Groq %}
        - one
        - two
{% endif %}
{% endfilter %}
{% endif %}
  model_group_alias:
{% if head['pro'] %}
    "Auto-Pro": "{{ head['pro'] }}"
{% endif %}
{% if head['stt'] %}
    "Auto-STT": "{{ head['stt'] }}"
{% endif %}
"""

SELFTEST_CONTRACTS = {
    "routers": {"pro": {
        "intelligence_threshold": {"anchor": {"entry": "alpha"}, "margin": 0, "reason": "x"},
        "ranking": {"criterion": "intelligence", "tie_margin_points": 2, "reason": "x"},
        "last_resort": {"members": ["omni"], "reason": "x"}}},
    "ranked_by": {
        "pro": {"figure": "intelligence", "sources": ["artificial_analysis", "epoch_eci", "lmarena"], "reason": "x"},
        "stt": {"figure": "none", "sources": [], "reason": "x"}},
    "models": {name: {"slug": name, "level": "unknown", "level_source": "x", "tools": {"support": "yes", "source": "x"},
                      "epoch": "unknown"} for name in ("alpha", "beta", "gamma", "delta", "epsilon", "zeta")}
    | {name: {"no_record": "x", "tools": {"support": "yes", "source": "x"}} for name in ("omni", "one", "two")},
}
SELFTEST_SCORES = {"thresholds": {"pro": 10}, "entries": {
    "alpha": {"aa_index": 40.0, "aa_first_answer_seconds": 10.0},
    "beta": {"aa_index": 30.0, "aa_first_answer_seconds": 5.0},
    "gamma": {"aa_index": 30.5, "aa_first_answer_seconds": 9.0},
    "delta": {"aa_index": 5.0, "aa_first_answer_seconds": 2.0},
}}
# By the rules: alpha first, beta and gamma less than the margin apart so the shorter time decides (beta), delta under the
# threshold, epsilon and zeta with no figure in the order the template has them, the virtual route last.
SELFTEST_PRO = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "omni"]


# A member as the ranking writes its row: two members a tenth of a second apart differ in the hundredths, which is what
# the document has to show.
TIMED_ROW = {"intelligence": 6.0, "estimated": False, "code_position": None, "code_estimated": False, "first_answer": 11.04}


# The three routers of the time ladder, each written with members of the others, references to none, and conditions that
# differ from one cascade to the next. By the rules: p1 and twin-high pass the threshold of pro, and veryslow is over the
# limit of flash with too low an index for any threshold, so pro is their home; f1 and nest pass the threshold of flash
# within its limit, and slow is over the limit of flash-lite with too low an index, so flash is theirs; l1 and un (no
# figure, so within every limit and under no threshold) answer within the limit of flash-lite. twin-low is the same model
# of the same provider as twin-high, whose home is higher, so it leaves the three routers.
LADDER_HEADS = ("pro", "flash", "flash-lite")
LADDER_MODELS = (
    ("p1", "gemini/p1"), ("f1", "openrouter/f1"), ("l1", "openrouter/l1"), ("slow", "openrouter/slow"),
    ("veryslow", "openrouter/veryslow"), ("un", "openrouter/un"), ("nest", "groq/nest"), ("twin-low", "groq/twin"),
    ("twin-high", "groq/twin"), ("omni", "openai/omni"), ("omni2", "openai/omni2"))
LADDER_TEMPLATE = """\
{% set has = {
  'Gemini': Artificial_Intelligence_LiteLLM_Gemini_API_key is string and Artificial_Intelligence_LiteLLM_Gemini_API_key | length > 0,
  'Groq': Artificial_Intelligence_LiteLLM_Groq_API_key is string and Artificial_Intelligence_LiteLLM_Groq_API_key | length > 0
} %}
{% set head = {
  'pro': 'p1',
  'flash': 'f1',
  'flash-lite': 'l1'
} %}
model_list:
""" + "".join("""  - model_name: %s
    litellm_params: {model: %s, api_key: k}
""" % (name, model) for name, model in LADDER_MODELS) + """\
router_settings:
  fallbacks:
""" + "".join("""{%% if head['%(id)s'] %%}
{%% filter replace('    - %(public)s:\\n', '    - %(public)s: []\\n') | replace('        - ' ~ head['%(id)s'] ~ '\\n', '', 1) | replace(': []\\n        - ', ':\\n        - ') %%}
    - %(public)s:
%(members)s{%% endfilter %%}
{%% endif %%}
""" % dict(id=router, public=drift.ROUTER_PUBLIC_NAMES[router], members=members) for router, members in (
    ("pro", "        - p1\n{% if has.Gemini %}\n{% if has.Groq %}\n        - nest\n{% endif %}\n{% endif %}\n        - f1\n        - omni\n"),
    ("flash", "        - f1\n        - l1\n        - omni2\n"),
    ("flash-lite", "        - l1\n        - slow\n        - veryslow\n        - un\n"
                   "{% if has.Groq %}\n        - twin-low\n        - twin-high\n        - nest\n{% endif %}\n"))) + """\
  model_group_alias:
""" + "".join("""{%% if head['%s'] %%}
    "%s": "{{ head['%s'] }}"
{%% endif %%}
""" % (router, drift.ROUTER_PUBLIC_NAMES[router], router) for router in LADDER_HEADS)

LADDER_CONTRACTS = {
    "routers": {
        "pro": {"intelligence_threshold": {"anchor": {"entry": "p1"}, "margin": 0, "reason": "x"},
                "time_limit": {"none": True, "reason": "x"},
                "ranking": {"criterion": "intelligence", "tie_margin_points": 2, "reason": "x"},
                "last_resort": {"members": ["omni"], "reason": "x"}},
        "flash": {"intelligence_threshold": {"anchor": {"entry": "f1"}, "margin": 0, "reason": "x"},
                  "time_limit": {"seconds": 30, "next": "pro", "reason": "x"},
                  "ranking": {"criterion": "intelligence", "tie_margin_points": 2, "reason": "x"},
                  "last_resort": {"members": ["omni2"], "reason": "x"}},
        "flash-lite": {"intelligence_threshold": {"none": True, "reason": "x"},
                       "time_limit": {"seconds": 15, "next": "flash", "reason": "x"},
                       "ranking": {"criterion": "intelligence", "tie_margin_points": 2, "reason": "x"},
                       "last_resort": {"members": [], "reason": "x"}}},
    "ranked_by": {router: {"figure": "intelligence", "sources": ["artificial_analysis"], "reason": "x"} for router in LADDER_HEADS},
    "models": {name: {"slug": name, "level": "unknown", "level_source": "x", "tools": {"support": "yes", "source": "x"},
                      "epoch": "unknown"} for name in ("p1", "f1", "l1", "slow", "veryslow", "un", "nest", "twin-low", "twin-high")}
    | {name: {"no_record": "x", "tools": {"support": "yes", "source": "x"}} for name in ("omni", "omni2")},
}
LADDER_SCORES = {"thresholds": {"pro": 30, "flash": 10}, "entries": {
    "p1": {"aa_index": 40.0, "aa_first_answer_seconds": 10.0},
    "twin-high": {"aa_index": 35.0, "aa_first_answer_seconds": 25.0},
    "veryslow": {"aa_index": 5.0, "aa_first_answer_seconds": 40.0},
    "f1": {"aa_index": 15.0, "aa_first_answer_seconds": 20.0},
    "nest": {"aa_index": 12.0, "aa_first_answer_seconds": 18.0},
    "twin-low": {"aa_index": 12.0, "aa_first_answer_seconds": 4.0},
    "slow": {"aa_index": 5.0, "aa_first_answer_seconds": 20.0},
    "l1": {"aa_index": 5.0, "aa_first_answer_seconds": 3.0},
}}
LADDER_ORDERS = {"pro": ["p1", "twin-high", "veryslow", "omni"], "flash": ["f1", "nest", "slow", "omni2"], "flash-lite": ["l1", "un"]}


def ladder_cascades(text):
    """{router: [the lines of its cascade]} of a template written from LADDER_TEMPLATE."""
    lines = text.split("\n")
    return {router: lines[first:last] for router, (first, last, _) in cascade_blocks(lines).items()}


def selftest_contracts(**placements):
    contracts = copy.deepcopy(SELFTEST_CONTRACTS)
    contracts["placements"] = {"stt": [
        {"entry": "one", "rank": 1, "reason": "x", "source": "x"}, {"entry": "two", "rank": 2, "reason": "x", "source": "x"}]}
    for router, items in placements.items():
        contracts["placements"][router] = [dict(item, reason="x", source="x") for item in items]
    return contracts


def selftest_orders(text=SELFTEST_TEMPLATE, scores=None, **placements):
    return cascade_orders(text, selftest_contracts(**placements), SELFTEST_SCORES if scores is None else scores)


def selftest_refusal(action, phrase):
    """True when "action" raises an OrderError whose message holds "phrase"."""
    try:
        action()
    except OrderError as error:
        return phrase in str(error)
    return False


def selftest_cases():
    shuffled = SELFTEST_TEMPLATE.replace("        - beta\n        - gamma\n", "        - gamma\n        - beta\n")
    figures = copy.deepcopy(SELFTEST_SCORES)
    figures["entries"]["zeta"] = {"aa_index": 31.0, "aa_first_answer_seconds": 1.0}
    written, orders = ordered_template(shuffled, selftest_contracts(), SELFTEST_SCORES)
    document = ("# Routage\n\n### `Auto-Pro`\n\n| Rang | Entrée | Raison |\n| --- | --- | --- |\n"
                "| 1 (tête) | `alpha` | a |\n| 2 | `gamma` | g |\n| 3 | `ghost` | retired |\n| 4 | `beta` | b |\n\nafter\n")
    explain = {}
    cascade_orders(SELFTEST_TEMPLATE, selftest_contracts(pro=[{"entry": "zeta", "rank": 2}]), SELFTEST_SCORES, explain)
    wording = {name: facts["why"] for name, facts in explain["pro"].items()}
    table = ("### `Auto-Pro`\n\n| Rang | Entrée | Fournisseur | Indice | Délai | Raison |\n| --- | --- | --- | --- | --- | --- |\n"
             + "\n".join("| %d | `%s` | Acme | 0 | 0 | à la main |" % (number, name) for number, name in enumerate(
                 ["alpha", "zeta", "beta", "gamma", "delta", "epsilon", "omni"], 1)) + "\n")
    rewritten = ordered_routing(table, {"pro": ["alpha", "zeta", "beta", "gamma", "delta", "epsilon", "omni"]}, explain=explain)
    speech = selftest_contracts()
    speech["ranked_by"]["stt"] = {"figure": "aa_wer_index", "sources": ["artificial_analysis_speech"], "reason": "x"}
    del speech["placements"]["stt"]

    def speech_of(entries, **placements):
        contracts = copy.deepcopy(speech)
        if placements:
            contracts["placements"]["stt"] = [dict(item, reason="x", source="x") for item in placements["stt"]]
        scores = copy.deepcopy(SELFTEST_SCORES)
        scores["entries"].update(entries)
        return cascade_orders(SELFTEST_TEMPLATE, contracts, scores)["stt"]

    speech_explained = {}
    speech_placed = copy.deepcopy(speech)
    speech_placed["placements"]["stt"] = [{"entry": "one", "rank": 1, "reason": "x", "source": "x"}]
    speech_scores = copy.deepcopy(SELFTEST_SCORES)
    speech_scores["entries"].update({"one": {"aa_wer_index": 5.0}, "two": {"aa_wer_index": 2.65}})
    cascade_orders(SELFTEST_TEMPLATE, speech_placed, speech_scores, speech_explained)
    speech_cells = {name: dict(generated_cells(facts)) for name, facts in speech_explained["stt"].items()}

    pairs = copy.deepcopy(SELFTEST_SCORES)
    pairs["entries"].update({"alpha": {"aa_index": 40.0, "lmarena_rating": 1300.0}, "beta": {"aa_index": 30.0, "lmarena_rating": 1240.0},
                             "gamma": {"aa_index": 30.5, "lmarena_rating": 1250.0}, "delta": {"aa_index": 5.0, "lmarena_rating": 1000.0},
                             "zeta": {"lmarena_rating": 1280.0}, "epsilon": {"lmarena_rating": 900.0}})
    saved, drift.ARENA_MIN_PAIRS = drift.ARENA_MIN_PAIRS, 4
    try:
        arena_order = selftest_orders(scores=pairs)["pro"]
        arena_alone = selftest_orders(scores=dict(pairs, entries={**pairs["entries"], "alpha": {"aa_index": 40.0}}))["pro"]
        arena_explained = {}
        cascade_orders(SELFTEST_TEMPLATE, selftest_contracts(), pairs, arena_explained)
    finally:
        drift.ARENA_MIN_PAIRS = saved
    ladder_moved = {}
    ladder_written, ladder_orders = ordered_template(LADDER_TEMPLATE, LADDER_CONTRACTS, LADDER_SCORES, moved=ladder_moved)
    ladder_lines = ladder_cascades(ladder_written)
    held_twice = copy.deepcopy(LADDER_CONTRACTS)
    held_twice["placements"] = {"pro": [{"entry": "un", "last": True, "reason": "x", "source": "x"}],
                                "flash-lite": [{"entry": "un", "rank": 1, "reason": "x", "source": "x"}]}
    held_low = copy.deepcopy(LADDER_CONTRACTS)
    held_low["placements"] = {"flash-lite": [{"entry": "twin-low", "last": True, "reason": "x", "source": "x"}]}
    bare = SELFTEST_TEMPLATE.replace("{% if has.Groq %}\n        - one\n        - two\n{% endif %}\n", "        - one\n        - two\n")
    unsaid = []
    drift.rewrite_heads(SELFTEST_TEMPLATE.replace("{% if has.Groq %}\n        - one\n", "{% if has.Groq and has.Gemini %}\n        - one\n"
                                                  "{% endif %}\n{% if has.Groq %}\n"), [], unsaid)
    private = SELFTEST_TEMPLATE
    for name, model in (("alpha", "gemini/alpha"), ("gamma", "openrouter/gamma"), ("delta", "groq/delta")):
        private = private.replace("    litellm_params: {model: %s, api_key: k}\n" % model,
                                  "    litellm_params: {model: %s, api_key: k}\n    model_info: {access_groups: [LLM, Private-Data]}\n" % model)
    twinned, twin_orders = ordered_template(private, selftest_contracts(), SELFTEST_SCORES)
    twin_block = twinned[twinned.index("\n    - Auto-Pro-private:\n") + 1:]
    twin_block = twin_block[:twin_block.index("{% endfilter %}")]
    tampered = twinned.replace("    - Auto-Pro-private:\n{% if has.Gemini %}\n", "    - Auto-Pro-private:\n        - beta\n{% if has.Gemini %}\n")
    unwrapped = twinned.replace("{% if head['pro-private'] %}\n{% filter", "{% if head['pro-private'] and true %}\n{% filter")
    twin_document = ("# Routage\n\n### `Auto-Pro`\n\n<details open>\n\n| Rang | Entrée | Raison |\n| --- | --- | --- |\n"
                     + "\n".join("| %d | `%s` | r%s |" % (number, name, name) for number, name in enumerate(SELFTEST_PRO, 1))
                     + "\n\n</details>\n\n### `Auto-STT`\n\nafter\n")
    twin_routing = twin_sections(twin_document, twin_orders)
    twin_rows = [line for line in twin_routing[twin_routing.index("### `Auto-Pro-private`"):].split("\n") if line.startswith("| ")]
    ladder_private = LADDER_TEMPLATE
    for name in ("p1", "f1", "nest", "l1"):
        ladder_private = ladder_private.replace(
            "  - model_name: %s\n    litellm_params: {model: %s, api_key: k}\n" % (name, dict(LADDER_MODELS)[name]),
            "  - model_name: %s\n    litellm_params: {model: %s, api_key: k}\n    model_info: {access_groups: [LLM, Private-Data]}\n"
            % (name, dict(LADDER_MODELS)[name]))
    nested_written, nested_orders = ordered_template(ladder_private, LADDER_CONTRACTS, LADDER_SCORES)
    nested_lines = ladder_cascades(nested_written)
    nested_routing = twin_sections("# Routage\n\n### `Auto-Pro`\n\n| Rang | Entrée | Raison |\n| --- | --- | --- |\n"
                                   "| 1 (tête) | `p1` | r |\n\n### `Auto-STT`\n\nafter\n", nested_orders,
                                   twin_references(nested_written))
    return [
        ("each member of the ladder is written in its one home: the highest router whose threshold and limit it meets, "
         "or the first up whose limit its time is within", {router: ladder_orders.get(router) for router in LADDER_HEADS} == LADDER_ORDERS),
        ("a router of the ladder names the router under it after its own members and before its last resort, with no condition",
         ladder_lines["pro"][-3:] == ["        - veryslow", "        - Auto-Flash", "        - omni"]
         and ladder_lines["flash"][-3:] == ["        - slow", "        - Auto-Flash-Lite", "        - omni2"]
         and not any("Auto-" in line for line in ladder_lines["flash-lite"])),
        ("a member that moves to another router of the ladder keeps the fewest conditions it had in any of them",
         "{% if has.Groq %}\n        - nest\n{% endif %}" in "\n".join(ladder_lines["flash"])
         and "has.Gemini" not in "\n".join(ladder_lines["flash"])),
        ("the same model of the same provider has one home: the entry that belongs highest is kept, the other is named",
         ladder_moved["left_out"] == [("twin-low", "twin-high")]
         and not any("twin-low" in line for lines in ladder_lines.values() for line in lines)),
        ("a template written with its references is read back the same: the references are no members, and writing again "
         "changes nothing", ordered_template(ladder_written, LADDER_CONTRACTS, LADDER_SCORES)[0] == ladder_written),
        ("a member a person holds in a router of the ladder stays there, and the other entry of its model leaves",
         (lambda moved: cascade_orders(LADDER_TEMPLATE, held_low, LADDER_SCORES, moved=moved)["flash-lite"][-1] == "twin-low"
          and moved["left_out"] == [("twin-high", "twin-low")])({})),
        ("a cascade written in another order with no plan of references keeps its reference after as many members as before, "
         "and with a plan that names none for it, loses it",
         (lambda turned, dropped: turned["pro"][-3:] == ["        - p1", "        - Auto-Flash", "        - omni"]
          and not any("Auto-" in line for line in dropped["pro"]))(
             ladder_cascades(write_cascades(ladder_written, {"pro": ["twin-high", "veryslow", "p1", "omni"]})),
             ladder_cascades(write_cascades(ladder_written, {"pro": ["twin-high", "veryslow", "p1", "omni"]}, referred={})))),
        ("an entry held in two routers of the ladder is a refusal", selftest_refusal(
            lambda: cascade_orders(LADDER_TEMPLATE, held_twice, LADDER_SCORES), "is held in")),
        ("a reference to a router under a condition is a refusal", selftest_refusal(lambda: cascade_blocks(
            ladder_written.replace("        - Auto-Flash\n", "{% if has.Groq %}\n        - Auto-Flash\n{% endif %}\n").split("\n")),
            "under a condition")),
        ("a router's twin holds its Private-Data members alone, in its order, each under the condition it has there",
         twin_orders.get("pro-private") == ["alpha", "gamma", "delta"]
         and twin_block == "    - Auto-Pro-private:\n{% if has.Gemini %}\n        - alpha\n{% endif %}\n        - gamma\n"
                           "{% if has.Groq %}\n        - delta\n{% endif %}\n"),
        ("a twin's head row is written from its cascade, after its router's", "  'pro-private': 'alpha' if has.Gemini else 'gamma',"
         in twinned.split("\n") and twinned.index("'pro-private'") > twinned.index("  'pro':")),
        ("a twin's alias is written beside the routers'", "{% if head['pro-private'] %}\n    \"Auto-Pro-private\": \"{{ head['pro-private'] }}\"\n"
         "{% endif %}\n" in twinned),
        ("a twin of a router with no Private-Data member is written empty, and nothing serves it", "  'pro-private': false,"
         in ordered_template(SELFTEST_TEMPLATE, selftest_contracts(), SELFTEST_SCORES)[0].split("\n")),
        ("writing the twins again changes nothing", ordered_template(twinned, selftest_contracts(), SELFTEST_SCORES)[0] == twinned),
        ("a member written into a twin by hand is written out again", ordered_template(tampered, selftest_contracts(), SELFTEST_SCORES)[0]
         == twinned),
        ("a twin whose lines are not the ones written is refused", selftest_refusal(lambda: ordered_template(
            unwrapped, selftest_contracts(), SELFTEST_SCORES), "is not wrapped in the lines this script writes")),
        ("a twin's table is its router's rows for its members, in its order, the head marked and ranks rewritten",
         twin_rows[2:] == ["| 1 (tête) | `alpha` | ralpha |", "| 2 | `gamma` | rgamma |", "| 3 | `delta` | rdelta |"]
         and twin_routing.index("### `Auto-Pro-private`") < twin_routing.index("### `Auto-STT`")),
        ("a twin's table is written again whole, and writing it again changes nothing",
         twin_sections(twin_routing.replace("| 2 | `gamma` | rgamma |", "| 2 | `gamma` | by hand |"), twin_orders) == twin_routing
         and twin_sections(twin_routing, twin_orders) == twin_routing),
        ("a router's twin falls back on the twin of the router its router falls back on, after its own members and with no "
         "condition, and the twin of the lowest router on none",
         nested_lines.get("pro-private") == ["        - p1", "        - Auto-Flash-private"]
         and nested_lines.get("flash-private") == ["        - f1", "{% if has.Groq %}", "        - nest", "{% endif %}",
                                                   "        - Auto-Flash-Lite-private"]
         and nested_lines.get("flash-lite-private") == ["        - l1"]),
        ("a twin that falls back drops the name of the twin under it where that one is not served, and the lowest twin has no "
         "such filter", nested_written.count("| replace('' if head['flash-lite-private'] else '        - Auto-Flash-Lite-private\\n', '') %}")
         == 1 and nested_written.count("| replace('' if head[") == 2),
        ("a twin's order holds its members alone, not the twin it falls back on",
         nested_orders.get("pro-private") == ["p1"] and nested_orders.get("flash-private") == ["f1", "nest"]),
        ("the comment above a twin that falls back names the twin it falls back on, and that of the lowest names none",
         '    # Where "Auto-Pro" falls back on a router, it falls back on that router\'s twin, "Auto-Flash-private".'
         in nested_written.split("\n") and "Auto-Flash-Lite\" falls back" not in nested_written),
        ("writing twins that fall back again changes nothing",
         ordered_template(nested_written, LADDER_CONTRACTS, LADDER_SCORES)[0] == nested_written),
        ("a twin's section says which twin it falls back on",
         "Après ses membres, il se replie sur `Auto-Flash-private`" in nested_routing),
        ("a speech member's figure is written with the decimals it has, a placed member's included",
         speech_cells["two"].get(WER_COLUMN) == "2,65 %" and speech_cells["one"].get(WER_COLUMN) == "5 %"),
        ("a speech router is ranked on its figure, the lowest word error rate first", speech_of(
            {"one": {"aa_wer_index": 5.0}, "two": {"aa_wer_index": 3.0}}) == ["two", "one"]),
        ("a speech member with no figure goes after those that have one", speech_of({"two": {"aa_wer_index": 3.0}}) == ["two", "one"]
         and speech_of({"one": {"aa_wer_index": 9.0}}) == ["one", "two"]),
        ("a speech router with no figure keeps the order of the template", speech_of({}) == ["one", "two"]),
        ("a placement wins over a speech figure", speech_of({"one": {"aa_wer_index": 5.0}, "two": {"aa_wer_index": 3.0}},
                                                          stt=[{"entry": "one", "rank": 1}]) == ["one", "two"]),
        ("a rating of LMArena places a member no other source measures, between the members whose index brackets it",
         arena_order.index("alpha") < arena_order.index("zeta") < arena_order.index("beta")),
        ("a member LMArena rates far below the others goes behind them", arena_order.index("epsilon") > arena_order.index("beta")),
        ("too few pairs for a calibration leave a rating no place", arena_alone.index("zeta") > arena_alone.index("delta")),
        ("the reason of a member placed by a rating says whose it is", "LMArena" in (arena_explained["pro"]["zeta"]["why"] or "")
         and "estimé" in arena_explained["pro"]["zeta"]["why"]),
        ("a member's reason is its figure and where it comes from", wording["alpha"] == "indice AA 40,0, 10,00 s avant le premier mot"),
        ("the time is written at the hundredth, in the reason and in cells",
         explain_row(TIMED_ROW, "main", None, False) == "indice AA 6,0, 11,04 s avant le premier mot"
         and dict(generated_cells({"row": TIMED_ROW, "why": "w"})).get("Délai") == "11,04 s"),
        ("a member with no measured time in a router with a limit says it stands behind those that have one",
         explain_row(dict(TIMED_ROW, first_answer=None), "main", None, False, limited=True)
         == "indice AA 6,0 ; délai non mesuré : après ceux qui en ont un"),
        ("a member under the threshold says so", wording["delta"].startswith("sous le seuil de 10,0 : après ceux qui le respectent")),
        ("a member no figure places says it is unmeasured and at the tail of the free ones",
         wording["epsilon"] == "non mesuré : en queue des gratuits"),
        ("a last resort route says so", wording["omni"] == "route virtuelle : dernier recours"),
        ("a placed member's reason is its placement's own", wording["zeta"] == "placé à la main : x"),
        ("the index, the time and the reason of a row are written from the figures, the provider cell left alone",
         "| 1 (tête) | `alpha` | Acme | 40,0 | 10,00 s | indice AA 40,0, 10,00 s avant le premier mot |" in rewritten.split("\n")
         and "| 3 | `beta` | Acme | 30,0 | 5,00 s | indice AA 30,0, 5,00 s avant le premier mot |" in rewritten.split("\n")
         and "| 6 | `epsilon` | Acme | — | — | non mesuré : en queue des gratuits |" in rewritten.split("\n")),
        ("a row edited by hand is written back", ordered_routing(rewritten.replace("indice AA 30,0", "indice AA 99"), {
            "pro": ["alpha", "zeta", "beta", "gamma", "delta", "epsilon", "omni"]}, explain=explain) == rewritten),
        ("the rules order a cascade: best first, the time deciding inside the margin, the threshold, no figure, the last resort",
         selftest_orders()["pro"] == SELFTEST_PRO),
        ("a router with no contract is placed by its placements alone", selftest_orders()["stt"] == ["one", "two"]),
        ("a member of a router with no contract that has no placement goes to the tail of the free members, said so", (
            lambda explain: cascade_orders(SELFTEST_TEMPLATE, dict(SELFTEST_CONTRACTS, placements={"stt": [
                {"entry": "two", "rank": 1, "reason": "x", "source": "x"}]}), SELFTEST_SCORES, explain) == {
                    "pro": SELFTEST_PRO, "stt": ["two", "one"]} and explain["stt"]["one"]["why"] == "non mesuré : en queue des gratuits"
            and explain["stt"]["two"]["why"] == "placé à la main : x")({})),
        ("a figure that arrives moves a member on its own", selftest_orders(scores=figures)["pro"][:4] == ["alpha", "zeta", "beta", "gamma"]),
        ("a placement by rank is respected", selftest_orders(pro=[{"entry": "zeta", "rank": 2}])["pro"][:3] == ["alpha", "zeta", "beta"]),
        ("a placement by rank is respected whatever the figures say", selftest_orders(
            pro=[{"entry": "alpha", "rank": 5}], scores=figures)["pro"][4] == "alpha"),
        ("a placement after an entry stands directly behind it", selftest_orders(
            pro=[{"entry": "zeta", "after": "gamma"}])["pro"][2:4] == ["gamma", "zeta"]),
        ("a placement as last closes the cascade behind the last resort tier", selftest_orders(
            pro=[{"entry": "alpha", "last": True}])["pro"][-2:] == ["omni", "alpha"]),
        ("a placed member takes no part in the ranking", "alpha" not in selftest_orders(pro=[{"entry": "alpha", "rank": 7}])["pro"][:6]),
        ("a rank another placement takes is a refusal", selftest_refusal(lambda: selftest_orders(
            pro=[{"entry": "zeta", "rank": 2}, {"entry": "epsilon", "rank": 2}]), "take the rank 2")),
        ("an after that a rank separates is a refusal", selftest_refusal(lambda: selftest_orders(
            pro=[{"entry": "zeta", "after": "gamma"}, {"entry": "epsilon", "rank": 4}]), "a rank separates them")),
        ("an after of an entry that is not in the cascade is a refusal", selftest_refusal(lambda: selftest_orders(
            pro=[{"entry": "zeta", "after": "nowhere"}]), "not in the cascade, or in a cycle")),
        ("two afters that wait for each other are a refusal", selftest_refusal(lambda: selftest_orders(
            pro=[{"entry": "zeta", "after": "epsilon"}, {"entry": "epsilon", "after": "zeta"}]), "in a cycle")),
        ("an entry placed twice is a refusal", selftest_refusal(lambda: selftest_orders(
            pro=[{"entry": "zeta", "rank": 2}, {"entry": "zeta", "last": True}]), "places an entry twice")),
        ("the placement of an entry the template lost is stale and ignored", selftest_orders(
            pro=[{"entry": "nowhere", "rank": 1}])["pro"] == SELFTEST_PRO),
        ("the cascade is written in that order, each member under its condition", written.index("- gamma") > written.index("- beta")
         and "{% if has.Gemini %}\n        - alpha\n{% endif %}" in written and "{% if has.Groq %}\n        - delta\n{% endif %}" in written),
        ("what is written is what the rules give: writing again changes nothing", ordered_template(written, selftest_contracts(), SELFTEST_SCORES)[0] == written),
        ("a template in another order is refused by the comparison", written != shuffled and orders["pro"] == SELFTEST_PRO),
        ("the row of a router whose head a figure moves is written from the new order", "  'pro': 'zeta'," in ordered_template(
            SELFTEST_TEMPLATE, selftest_contracts(), dict(figures, entries=dict(figures["entries"], zeta={
                "aa_index": 90.0, "aa_first_answer_seconds": 1.0})))[0].split("\n")),
        ("so is the row of a router of one provider, under its key's condition", "  'stt': 'two' if has.Groq else false" in ordered_template(
            SELFTEST_TEMPLATE, selftest_contracts(stt=[{"entry": "two", "rank": 1}]), SELFTEST_SCORES)[0].split("\n")),
        ("a head table whose every row is what its cascade gives has nothing to say", selftest_untied(SELFTEST_TEMPLATE) == []),
        ("a row whose condition its cascade does not have is named, with what the cascade gives, though it is right today", [
            "'one' if has.Groq else false" in line and "the cascade gives 'one'." in line and 'the row of "stt"' in line
            for line in selftest_untied(bare)] == [True]),
        ("a cascade no row can say names every row, since none is written any more", [
            "the cascade gives nothing that can be read" in line for line in untied_problems(unsaid)] == [True, True]),
        ("the rows of the routing document follow, the head marked, ranks rewritten, a row of an entry the template lost left at the end",
         ordered_routing(document, {"pro": ["alpha", "beta", "gamma"]}).split("\n")[6:10]
         == ["| 1 (tête) | `alpha` | a |", "| 2 | `beta` | b |", "| 3 | `gamma` | g |", "| 3 | `ghost` | retired |"]),
        ("a table that is not the members is left to the routing check", ordered_routing(
            document, {"pro": ["alpha", "beta", "gamma", "zeta"]}) == document),
        ("a cascade with a line that is no member is not read", selftest_refusal(lambda: write_cascades(
            SELFTEST_TEMPLATE.replace("        - zeta\n", "        - zeta\n        # a comment\n"), {}) or cascade_blocks(
            SELFTEST_TEMPLATE.replace("        - zeta\n", "        - zeta\n        # a comment\n").split("\n")), "no member and no condition")),
        ("a placement of an unknown shape is refused by the contracts' own check", any(
            "exactly one" in message for message in selftest_placement_problems([{"entry": "a", "rank": 1, "last": True,
                                                                                 "reason": "x", "source": "x"}]))),
        ("a placement with no reason is refused by the contracts' own check", any(
            '"reason"' in message for message in selftest_placement_problems([{"entry": "a", "rank": 1, "source": "x"}]))),
        ("a placement that holds is no problem of the contracts", selftest_placement_problems(
            [{"entry": "a", "after": "b", "reason": "x", "source": "x"}]) == []),
    ]


def selftest_untied(text):
    moved = {}
    ordered_template(text, selftest_contracts(), SELFTEST_SCORES, moved=moved)
    return untied_problems(moved["untied"])


def selftest_placement_problems(items):
    problems = []
    drift.placement_problems({"pro": items}, {}, {(drift.CONTRACT_FALLBACKS, "pro"): ["a", "b"]}, problems)
    return problems


def selftest():
    failed = 0
    for purpose, ok in selftest_cases():
        if ok:
            print("selftest: ok -- %s" % purpose)
        else:
            failed += 1
            print("selftest: FAILED -- %s" % purpose)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
