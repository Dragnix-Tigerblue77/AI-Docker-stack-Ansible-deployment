// SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
// SPDX-License-Identifier: AGPL-3.0-only
//
// The guards two steps ask of what the model-drift run hands over: "Open, update or close the drift pull requests"
// of "LiteLLM_model_drift.yml" before it pushes, and "Merge the pull request if every required check passed on its
// head" of "dependabot-auto-merge.yml" before it merges. Both scripts load this file, so the two ask the same
// questions by construction. It loads nothing and exports every name it declares, which is what lets
// "check_workflow_step_files.py" hand the checks each script with this code in place of the line that loads it.

// BEGIN sheet guard
// What the job that made the template may hand over for the pull request of the sheet
// corrections: the template on the commit it worked on with the value of lines written
// again, each a "max_input_tokens", "max_output_tokens" or "supports_vision" line of the
// "model_info" of an entry, kept as it is but for that value (a positive whole number, or
// true or false for the image flag). A line added, removed or changed otherwise, a changed
// key, indentation or comment, a line outside the "model_info" of an entry, is refused.
// Returns why, or null. The job that writes, in LiteLLM_model_drift.yml, asks it of the template
// it was handed, and the gate, in dependabot-auto-merge.yml, asks it of a pull request: both load
// this one text, which "check_drift_publish_guard.py" plays on its cases. Keep the markers.
const SHEET_LINE = /^([ \t]+)(max_input_tokens|max_output_tokens|supports_vision):([ \t]+)([0-9]+|true|false)((?:[ \t]+#.*)?[ \t]*)$/;
const sheetValueFits = (key, value) =>
  (key === 'supports_vision' ? /^(true|false)$/ : /^[1-9][0-9]{0,11}$/).test(value);
const sheetIndent = (line) => line.length - line.trimStart().length;
const sheetParent = (lines, index) => {
  const own = sheetIndent(lines[index]);
  for (let at = index - 1; at >= 0; at -= 1) {
    if (lines[at].trim() === '' || /^\s*#/.test(lines[at])) continue;
    if (sheetIndent(lines[at]) < own) return { at, line: lines[at] };
  }
  return null;
};
const sheetProblem = (baseText, newText) => {
  if (typeof baseText !== 'string' || typeof newText !== 'string') return 'a template is no text';
  if (baseText.includes('\r') || newText.includes('\r')) return 'a template holds a carriage return';
  const before = baseText.split('\n');
  const after = newText.split('\n');
  if (before.length !== after.length) return `it has ${after.length} lines and the base ${before.length}: a line was added or removed`;
  for (let index = 0; index < before.length; index += 1) {
    if (before[index] === after[index]) continue;
    const was = SHEET_LINE.exec(before[index]);
    const now = SHEET_LINE.exec(after[index]);
    if (!was || !now) return `line ${index + 1} is changed and is not a sheet line of the base: ${after[index].slice(0, 120)}`;
    if (was[1] !== now[1] || was[2] !== now[2] || was[3] !== now[3] || was[5] !== now[5]) return `line ${index + 1} changes more than the value of its sheet field`;
    if (!sheetValueFits(was[2], was[4]) || !sheetValueFits(now[2], now[4])) return `line ${index + 1} gives ${now[2]} a value that is no positive whole number or flag`;
    const info = sheetParent(before, index);
    if (!info || !/^\s*model_info:\s*(?:#.*)?$/.test(info.line)) return `line ${index + 1} is not in a model_info`;
    const entry = sheetParent(before, info.at);
    if (!entry || !/^\s*-\s+model_name:\s*\S+\s*$/.test(entry.line)) return `line ${index + 1} is in a model_info that is no entry's`;
  }
  return null;
};
// END sheet guard

// BEGIN companion guard
// What a deletion may take out of the three files that name entries besides the template: the lines that speak
// of a deleted entry alone, each whole, and nothing else. In docs/ROUTING.md, a table row that names deleted
// entries and no entry that stays. In the router contracts, the mapping of a deleted entry under "models:" or
// "speech:" (its key and every line under it that starts with four spaces), the item of a deleted entry in a
// list of "routers:" or "placements:" ("- name", "- {entry: name, ...}" or "- entry: name", and every line under
// it indented further than its dash) as long as its list keeps an item, and the key of a router of
// "placements:" with every item under it, when they are all items of deleted entries and another router stays.
// In check_compose_template.py, the declaration of a deleted entry in LITELLM_CALLED_BY_NAME and its row of
// LITELLM_WINDOW_UNPUBLISHED, each with the lines under it indented further. Nothing is added, changed or moved, and a
// line that names a deleted entry without being one of its own (the placement of an entry that stays, written after it)
// is never taken. "gone" is the set of the names of the entries the template lost, "kept" of those it keeps. Returns
// why, or null. The job that writes, in LiteLLM_model_drift.yml, asks it of the files it was handed, and the gate, in
// dependabot-auto-merge.yml, asks it of a pull request: both load this one text, which
// "check_drift_publish_guard.py" plays on its cases. Keep the markers.
const COMPANION_MAPPING = /^ {2}([A-Za-z0-9][A-Za-z0-9._-]*):(?:[ \t].*)?$/;
const COMPANION_ITEM = /^( *)-[ \t]+(?:\{[ \t]*entry:[ \t]*([A-Za-z0-9][A-Za-z0-9._-]*)[ \t]*[,}].*|entry:[ \t]*([A-Za-z0-9][A-Za-z0-9._-]*)(?:[ \t]+#.*)?[ \t]*|([A-Za-z0-9][A-Za-z0-9._-]*)(?:[ \t]+#.*)?[ \t]*)$/;
const COMPANION_ROUTER = /^ {2}([A-Za-z0-9][A-Za-z0-9._-]*):[ \t]*$/;
const COMPANION_DECLARATION = /^ {4}"([A-Za-z0-9][A-Za-z0-9._-]*)":(?:[ \t].*)?$/;
const companionNames = (text) =>
  new Set([...text.matchAll(/^[ \t]*(?:#[ \t]*)?-[ \t]+model_name:[ \t]*(\S+)[ \t]*$/gm)].map((m) => m[1]));
const companionIndent = (line) => line.length - line.replace(/^ +/, '').length;
// The names among "names" that "line" names standing alone: not inside a longer id, though the full stop or the
// colon that ends a clause does not make them part of one, not inside a page address, and, for a name that is a
// plain word, only quoted or in backticks.
const companionMentions = (line, names) => {
  const read = line.replace(/(?<![A-Za-z0-9_.@\/-])(?:[A-Za-z][A-Za-z0-9+.-]*:\/\/)?[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+\/[^\s"'`)>\]]*/g, (address) => ' '.repeat(address.length));
  return [...names].filter((name) => {
    for (let at = read.indexOf(name); at !== -1; at = read.indexOf(name, at + 1)) {
      const end = at + name.length;
      if (/^\p{L}+$/u.test(name)) {
        if (at > 0 && '"\'`'.includes(read[at - 1]) && end < read.length && '"\'`'.includes(read[end])) return true;
        continue;
      }
      if (at > 0 && /[A-Za-z0-9_.-]/.test(read[at - 1])) continue;
      if (end < read.length && (/[A-Za-z0-9_-]/.test(read[end]) || ('.:'.includes(read[end]) && /[A-Za-z0-9]/.test(read[end + 1] ?? '')))) continue;
      return true;
    }
    return false;
  });
};
// The units of the lines of "lines" that speak of one entry alone, each {first, last, subject, kind, parent}, and
// the lines of the keys of the routers of "placements:", read as the drift script reads them.
const companionUnits = (path, lines) => {
  const units = [];
  const routers = new Set();
  if (path === '.github/scripts/check_compose_template.py') {
    for (const opening of ['LITELLM_CALLED_BY_NAME = {', 'LITELLM_WINDOW_UNPUBLISHED = {']) {
      const open = lines.indexOf(opening);
      const close = open < 0 ? -1 : lines.indexOf('}', open + 1);
      for (let number = open + 1; number < close;) {
        let last = number;
        while (last + 1 < close && lines[last + 1].trim() !== '' && companionIndent(lines[last + 1]) > 4) last += 1;
        const head = COMPANION_DECLARATION.exec(lines[number]);
        if (head) units.push({ first: number, last, subject: head[1], kind: 'declaration', parent: open });
        number = last + 1;
      }
    }
    return { units, routers };
  }
  let section = null;
  for (let number = 0; number < lines.length;) {
    const line = lines[number];
    if (/^[A-Za-z_]/.test(line)) section = line.split(':')[0];
    const head = ['models', 'speech'].includes(section) ? COMPANION_MAPPING.exec(line) : null;
    const item = ['routers', 'placements'].includes(section) ? COMPANION_ITEM.exec(line) : null;
    let last = number;
    if (head) {
      while (last + 1 < lines.length && lines[last + 1].startsWith('    ')) last += 1;
      units.push({ first: number, last, subject: head[1], kind: 'mapping', parent: null });
    } else if (item) {
      const dash = item[1].length;
      while (last + 1 < lines.length && lines[last + 1].trim() !== '' && companionIndent(lines[last + 1]) > dash) last += 1;
      let parent = number - 1;
      while (parent >= 0 && (lines[parent].trim() === '' || lines[parent].trimStart().startsWith('#') || companionIndent(lines[parent]) >= dash)) parent -= 1;
      units.push({ first: number, last, subject: item[2] ?? item[3] ?? item[4], kind: 'item', parent });
    }
    number = last + 1;
  }
  section = null;
  lines.forEach((line, number) => {
    if (/^[A-Za-z_]/.test(line)) section = line.split(':')[0];
    else if (section === 'placements' && COMPANION_ROUTER.test(line)) routers.add(number);
  });
  return { units, routers };
};
const companionProblem = (path, baseText, newText, gone, kept) => {
  if (typeof baseText !== 'string' || typeof newText !== 'string') return `${path} is no text`;
  if (baseText.includes('\r') || newText.includes('\r')) return `${path} holds a carriage return`;
  const before = baseText.split('\n');
  const after = newText.split('\n');
  const removed = new Set();
  let at = 0;
  for (const line of after) {
    while (at < before.length && before[at] !== line) { removed.add(at); at += 1; }
    if (at === before.length) return `${path} holds a line its base does not hold, or holds its lines in another order: ${line.slice(0, 120)}`;
    at += 1;
  }
  for (; at < before.length; at += 1) removed.add(at);
  if (removed.size === 0) return `${path} takes out no line`;
  const quoted = (index) => `line ${index + 1} of ${path}`;
  if (path === 'docs/ROUTING.md') {
    const names = new Set([...gone, ...kept]);
    for (const index of removed) {
      const named = companionMentions(before[index], names);
      if (!before[index].startsWith('|') || named.length === 0 || named.some((name) => !gone.has(name))) {
        return `${quoted(index)} is no table row that names deleted entries and no other: ${before[index].slice(0, 120)}`;
      }
    }
    return null;
  }
  if (path !== '.github/LiteLLM_router_contracts.yaml' && path !== '.github/scripts/check_compose_template.py') {
    return `${path} is no file a deletion may change beside the template`;
  }
  const read = companionUnits(path, before);
  const owner = new Map();
  const lists = new Map();
  for (const unit of read.units) {
    for (let index = unit.first; index <= unit.last; index += 1) owner.set(index, unit);
    if (unit.kind === 'item') lists.set(unit.parent, [...(lists.get(unit.parent) ?? []), unit]);
  }
  for (const index of [...removed].sort((a, b) => a - b)) {
    const unit = owner.get(index);
    if (unit) {
      if (!gone.has(unit.subject)) return `${quoted(index)} is a line of "${unit.subject}", which the template keeps: ${before[index].slice(0, 120)}`;
      for (let each = unit.first; each <= unit.last; each += 1) {
        if (!removed.has(each)) return `the lines of "${unit.subject}" are not taken whole: ${quoted(each)} stays`;
      }
    } else if (read.routers.has(index)) {
      let last = index;
      while (last + 1 < before.length && before[last + 1].trim() !== '' && companionIndent(before[last + 1]) > 2) last += 1;
      if (last === index) return `the router of ${quoted(index)} holds no item`;
      for (let each = index + 1; each <= last; each += 1) {
        if (!removed.has(each)) return `the router of ${quoted(index)} goes without every line under it: ${quoted(each)} stays`;
      }
    } else {
      return `${quoted(index)} is no line of a deleted entry's own: ${before[index].slice(0, 120)}`;
    }
  }
  for (const [parent, items] of lists) {
    if (!removed.has(parent) && items.every((unit) => removed.has(unit.first))) {
      return `the list under ${quoted(parent)} is left with no item`;
    }
  }
  if (read.routers.size > 0 && [...read.routers].every((index) => removed.has(index))) return `${path} is left with no router under "placements:"`;
  return null;
};
// END companion guard

// BEGIN order guard
// What a pull request of the drift run may do to the ORDER of the cascades: the rules write it ("generate_cascade_order.py"),
// the check every pull request runs holds the files to what they write, and this block asks the one thing that check
// cannot, that nothing but the order moved. "orderProblem" reads the template on the merge base and on the head,
// each cascade as a list of members under their conditions (the "if has.Provider" lines around them), and
// answers { problem } or { rebuilt, moved }: "rebuilt" is the head with every cascade written as the base writes it
// less the slots of the members the head lost (those of "deletions" only) and every row of its "head" table
// that was written again, in the one form that names only entries of the file and providers the template declares,
// put back as the base has it, so that the guards that follow (lines taken out, the value of sheet lines) are
// asked of a file that holds the same lines in the same places. Refused: a member the base does not hold, or under
// other conditions, or twice; a member lost where nothing may be deleted; a cascade, or a router, that the head
// adds or drops; a line in a cascade that is no member and no condition; a cascade not written the way the generator
// writes it. "routingOrderProblem" does the same for the tables of "docs/ROUTING.md": each router's rows are the
// base's rows, whole but for the cells the rules write (the rank, the index, the code position, the time and the
// reason), in any order. The three routers of each time ladder ("ORDER_LADDERS": the public one and its private twins)
// are read as one where the base gives each of their members one home, no entry standing in two of their cascades or two
// of their tables: the rules write a member in the one of them its figures place it in, so a member, or its row, may move
// from one of them to another of the same ladder, under the same conditions and whole as before, held once among the
// three; a line that names a router (the cascade a router falls back on) stays in its own cascade. Where "additions" is asked of "orderProblem", and a set of slots of "routingOrderProblem", an
// addition's new slots are taken out of the order and written at the tail of their cascade, one to a condition, and
// its new rows at the end of their table with the cells the rules write blanked: what the additions guard reads is then
// the base with the new entries written in, as the builder writes it, and whether they are new active entries is that
// guard's to say. The gate, in dependabot-auto-merge.yml, asks it of a pull request, and the job that writes, in
// LiteLLM_model_drift.yml, of what it was handed: both load this one text, which "check_drift_publish_guard.py"
// plays on its cases. Keep the markers.
const ORDER_ROUTER = /^ {4}- (Auto-[A-Za-z-]+):$/;
const ORDER_LADDERS = [
  new Set(['Auto-Pro', 'Auto-Flash', 'Auto-Flash-Lite']),
  new Set(['Auto-Pro-private', 'Auto-Flash-private', 'Auto-Flash-Lite-private']),
];
const orderLadder = (router) => ORDER_LADDERS.findIndex((ladder) => ladder.has(router));
// For each ladder, the members of its cascades as one pool, each name with its conditions, when no entry stands in two of
// them (a line that names a router apart), or null when one does, that ladder being then read cascade by cascade.
const orderPool = (regions) => {
  const routers = new Set(regions.map((region) => region.router));
  return ORDER_LADDERS.map((ladder) => {
    const pool = new Map();
    for (const region of regions.filter((each) => ladder.has(each.router))) {
      for (const member of region.members.filter((each) => !routers.has(each.name))) {
        if (pool.has(member.name)) return null;
        pool.set(member.name, member.conditions.join(','));
      }
    }
    return pool;
  });
};
const ORDER_END = /^\{%-?\s*endfilter\s*-?%\}$/;
const ORDER_IF = /^\{%-?\s*if\s+has\.(\w+)\s*-?%\}$/;
const ORDER_ENDIF = /^\{%-?\s*endif\s*-?%\}$/;
const ORDER_MEMBER = /^ {8}- ([^\s#]+)$/;
const ORDER_HEAD_BLOCK = /\{%-?\s*set\s+head\s*=\s*\{([\s\S]*?)\}\s*-?%\}/;
const ORDER_HAS_BLOCK = /\{%-?\s*set\s+has\s*=\s*\{([\s\S]*?)\}\s*-?%\}/;
const ORDER_HEAD_ROW = /^([ \t]*)'([^']+)'[ \t]*:[ \t]*((?:'[^']+'[ \t]+if[ \t]+has\.\w+[ \t]+else[ \t]+)*(?:'[^']+'|false))(,?)[ \t]*$/;
const orderCascades = (lines) => {
  const found = [];
  let index = 0;
  while (index < lines.length) {
    const router = ORDER_ROUTER.exec(lines[index]);
    if (!router) { index += 1; continue; }
    const first = index + 1;
    const members = [];
    const open = [];
    index = first;
    while (index < lines.length && !ORDER_END.test(lines[index])) {
      const line = lines[index];
      const condition = ORDER_IF.exec(line);
      const member = ORDER_MEMBER.exec(line);
      if (condition) {
        open.push(condition[1]);
      } else if (ORDER_ENDIF.test(line)) {
        if (open.length === 0) return `the cascade of ${router[1]} closes a condition it did not open`;
        open.pop();
      } else if (member) {
        members.push({ name: member[1], conditions: open.slice() });
      } else {
        return `the cascade of ${router[1]} holds a line that is no member and no condition: ${line.slice(0, 120)}`;
      }
      index += 1;
    }
    if (index >= lines.length || open.length > 0) return `the cascade of ${router[1]} is not closed`;
    found.push({ router: router[1], first, last: index, members });
  }
  return found;
};
const orderLines = (members) => {
  const lines = [];
  let open = [];
  for (const member of members) {
    let common = 0;
    while (common < Math.min(open.length, member.conditions.length) && open[common] === member.conditions[common]) common += 1;
    for (let n = open.length; n > common; n -= 1) lines.push('{% endif %}');
    for (const provider of member.conditions.slice(common)) lines.push(`{% if has.${provider} %}`);
    open = member.conditions;
    lines.push(`        - ${member.name}`);
  }
  for (let n = open.length; n > 0; n -= 1) lines.push('{% endif %}');
  return lines;
};
const ORDER_SLOT = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const orderProblem = (baseText, newText, deletions, additions = false, dropped = new Set()) => {
  if (typeof baseText !== 'string' || typeof newText !== 'string') return { problem: 'a template is no text' };
  if (baseText.includes('\r') || newText.includes('\r')) return { problem: 'a template holds a carriage return' };
  const before = baseText.split('\n');
  const after = newText.split('\n');
  const was = orderCascades(before);
  const now = orderCascades(after);
  if (typeof was === 'string') return { problem: `the base: ${was}` };
  if (typeof now === 'string') return { problem: now };
  if (was.length !== now.length || was.some((region, n) => region.router !== now[n].router)) {
    return { problem: 'the routers that have a cascade are not the base\'s, or are not in its order' };
  }
  const headBlock = ORDER_HEAD_BLOCK.exec(baseText);
  const rows = new Map();
  for (const line of headBlock ? headBlock[1].split('\n') : []) {
    const row = ORDER_HEAD_ROW.exec(line);
    if (row) rows.set(row[2], line);
  }
  const hasBlock = ORDER_HAS_BLOCK.exec(baseText);
  const providers = new Set(hasBlock ? [...hasBlock[1].matchAll(/^[ \t]*'(\w+)'[ \t]*:/gm)].map((m) => m[1]) : []);
  const names = new Set([...newText.matchAll(/^[ \t]*-[ \t]+model_name:[ \t]*(\S+)[ \t]*$/gm)].map((m) => m[1]));
  // Each ladder read as one pool, when the base gives each member one home: what the head holds in it, and whether it lost one.
  const routerNames = new Set(was.map((region) => region.router));
  const pools = orderPool(was);
  // The pool a member of a router's cascade is read in, or null where it is read in that cascade alone.
  const poolOf = (router, name) => {
    const ladder = orderLadder(router);
    return ladder < 0 || routerNames.has(name) ? null : pools[ladder];
  };
  const pooled = (router, name) => poolOf(router, name) !== null;
  const poolHeld = pools.map(() => new Set());
  for (const region of now) {
    for (const member of region.members) {
      const pool = poolOf(region.router, member.name);
      if (pool !== null && pool.has(member.name)) poolHeld[orderLadder(region.router)].add(member.name);
    }
  }
  if (!deletions && pools.some((pool, ladder) => pool !== null && [...pool.keys()].some((name) => !dropped.has(name) && !poolHeld[ladder].has(name)))) {
    return { problem: 'the ladder loses a member of its cascades' };
  }
  const poolSeen = pools.map(() => new Set());
  const rebuilt = [];
  // Where "additions" is asked: the first new slot of each cascade under each condition, as "router\u0000condition":
  // name, and the rows of the head table that were written again, held to them once every cascade is read (the table
  // stands above the cascades).
  const firstFresh = new Map();
  const writtenRows = [];
  let region = 0;
  for (let index = 0; index < after.length; index += 1) {
    if (region < now.length && index === now[region].first) {
      const base = was[region];
      const head = now[region];
      const under = new Map(base.members.map((member) => [member.name, member.conditions.join(',')]));
      const seen = new Set();
      // Where "additions" is asked, a member the base does not hold in this cascade, spelt like an entry's name and under at
      // most one condition, is a new slot: it is taken out of the order and written again at the cascade's tail, one
      // slot to a condition, which is where the additions guard reads it. That it names a new active entry, and
      // nothing else, is that guard's to say, asked of the text rebuilt here.
      const fresh = [];
      for (const member of head.members) {
        if (seen.has(member.name)) return { problem: `the cascade of ${head.router} holds "${member.name}" twice` };
        seen.add(member.name);
        const pool = poolOf(head.router, member.name);
        if (pool !== null) {
          const ladderSeen = poolSeen[orderLadder(head.router)];
          if (ladderSeen.has(member.name)) return { problem: `the cascades of the ladder hold "${member.name}" twice` };
          ladderSeen.add(member.name);
          if (pool.has(member.name)) {
            if (pool.get(member.name) !== member.conditions.join(',')) {
              return { problem: `the cascade of ${head.router} holds "${member.name}", which the base does not hold under those conditions` };
            }
            continue;
          }
        }
        if (additions && !under.has(member.name) && !(pool !== null && pool.has(member.name))
            && ORDER_SLOT.test(member.name) && member.name.length <= 80 && member.conditions.length <= 1) {
          fresh.push(member);
          const where = `${head.router}\u0000${member.conditions.join(',')}`;
          if (!firstFresh.has(where)) firstFresh.set(where, member.name);
          continue;
        }
        if (under.get(member.name) !== member.conditions.join(',')) {
          return { problem: `the cascade of ${head.router} holds "${member.name}", which the base does not hold under those conditions` };
        }
      }
      const own = (members) => members.filter((member) => !pooled(head.router, member.name)).length;
      if (!deletions && own(head.members) - own(fresh) !== own(base.members.filter((member) => !dropped.has(member.name)))) return { problem: `the cascade of ${head.router} loses a member` };
      const written = after.slice(head.first, head.last);
      const canonical = orderLines(head.members);
      if (written.length !== canonical.length || written.some((line, n) => line !== canonical[n])) {
        return { problem: `the cascade of ${head.router} is not written the way the generator writes it` };
      }
      for (const line of before.slice(base.first, base.last)) {
        const member = ORDER_MEMBER.exec(line);
        if (!member || (pooled(head.router, member[1]) ? poolHeld[orderLadder(head.router)].has(member[1]) : seen.has(member[1]))) rebuilt.push(line);
      }
      for (const member of fresh) rebuilt.push(...orderLines([member]));
      index = head.last - 1;
      region += 1;
      continue;
    }
    const line = after[index];
    const row = ORDER_HEAD_ROW.exec(line);
    const original = row ? rows.get(row[2]) : undefined;
    if (original !== undefined && original !== line) {
      for (const term of row[3].matchAll(/'([^']+)'(?:[ \t]+if[ \t]+has\.(\w+))?/g)) {
        if (!names.has(term[1])) return { problem: `the row of "${row[2]}" names "${term[1]}", which is no entry of the file` };
        if (term[2] !== undefined && !providers.has(term[2])) return { problem: `the row of "${row[2]}" tests the provider "${term[2]}", which the template does not declare` };
      }
      if (additions) writtenRows.push({ router: row[2], chain: row[3], was: ORDER_HEAD_ROW.exec(original)[3] });
      rebuilt.push(original);
    } else {
      rebuilt.push(line);
    }
  }
  // A row that gains a term for a provider the base's row has none for is the one extension the builder writes, and is held
  // to it whole: each such term stands directly before the row's last alternative, names the first new slot of its
  // router's cascade under exactly that provider's condition, and is the only one for its provider; the terms the base had
  // stay as they were, in their order. The last alternative is the base's "false", or the first new slot of the cascade that
  // is under no condition, which serves the router whatever the keys. A row written again that gains no such term (the order the
  // figures give) is only held to naming entries of the file, as above, and to what the check of every pull request
  // says of the order.
  const KEYED = /'([^']+)'[ \t]+if[ \t]+has\.(\w+)[ \t]+else[ \t]+/g;
  const splitChain = (chain) => {
    const keyed = [];
    let end = 0;
    for (const m of chain.matchAll(KEYED)) {
      keyed.push([m[1], m[2]]);
      end = m.index + m[0].length;
    }
    return { keyed, last: chain.slice(end) };
  };
  const routerOf = (name) => name.replace(/^Auto-/, '').toLowerCase().replace(/_/g, '-');
  for (const written of writtenRows) {
    const was = splitChain(written.was);
    const now = splitChain(written.chain);
    const wasKeys = new Set(was.keyed.map((term) => term[1]));
    const gained = now.keyed.filter((term) => !wasKeys.has(term[1]));
    if (gained.length === 0) continue;
    if (new Set(gained.map((term) => term[1])).size !== gained.length) return { problem: `the row of "${written.router}" gains two terms for one provider` };
    const firstSlot = (name, key) => [...firstFresh].some(([where, first]) => first === name && where.split('\u0000')[1] === key && routerOf(where.split('\u0000')[0]) === written.router.toLowerCase().replace(/_/g, '-'));
    const ends = /^'([^']+)'$/.exec(now.last);
    const keyless = ends !== null && firstSlot(ends[1], '');
    if (was.last !== 'false' || (now.last !== 'false' && !keyless) || JSON.stringify(now.keyed) !== JSON.stringify(was.keyed.concat(gained))) {
      return { problem: `the row of "${written.router}" is not the base's, ending in "false", with a term for each new provider written before it` };
    }
    for (const [name, key] of gained) {
      const found = firstSlot(name, key);
      if (!found) return { problem: `the row of "${written.router}" gains the term "${name}", which is not the first new slot of its cascade under exactly the condition of its provider` };
    }
  }
  const text = rebuilt.join('\n');
  return { rebuilt: text, moved: text !== newText };
};
const ORDER_TABLE = /^### `(Auto-[A-Za-z-]+)`\s*$/;
const ORDER_ROW = /^(\|[^|\n]*)(\|[ \t]*`([^`\n]+)`[ \t]*\|.*)$/;
const ORDER_RANK = /^\| (?:[0-9]+|[0-9]+ \(tête\)) $/;
// The columns the generator writes from the figures and the placements, which a refresh of the figures rewrites
// along with the order: the rank, the figures and the reason. Every other cell of a row is the base's.
const ORDER_GENERATED = new Set(['Rang', 'Indice', 'Position de code', 'Délai', 'Raison']);
const orderFixed = (line, header) => {
  const names = header.split('|').map((name) => name.trim());
  return line.split('|').map((cell, at) => (ORDER_GENERATED.has(names[at]) ? '' : cell)).join('|');
};
const orderTables = (lines) => {
  const found = [];
  for (let index = 0; index < lines.length; index += 1) {
    const heading = ORDER_TABLE.exec(lines[index]);
    if (!heading) continue;
    let at = index + 1;
    while (at < lines.length && !lines[at].startsWith('|') && !lines[at].startsWith('#')) at += 1;
    if (at >= lines.length || !lines[at].startsWith('|')) continue;
    const first = at + 2;
    let last = first;
    while (last < lines.length && lines[last].startsWith('|')) last += 1;
    found.push({ router: heading[1], first, last, header: lines[at] });
    index = last - 1;
  }
  return found;
};
const routingOrderProblem = (baseText, newText, deletions, fresh = null, dropped = new Set()) => {
  if (typeof baseText !== 'string' || typeof newText !== 'string') return { problem: 'a document is no text' };
  if (baseText.includes('\r') || newText.includes('\r')) return { problem: 'a document holds a carriage return' };
  const before = baseText.split('\n');
  const after = newText.split('\n');
  const was = orderTables(before);
  const now = orderTables(after);
  if (was.length !== now.length || was.some((table, n) => table.router !== now[n].router)) {
    return { problem: 'the tables of the routers are not the base\'s, or are not in its order' };
  }
  // Each ladder's tables read as one pool, when the base gives each of its rows one table: a row may move from one of them
  // to another of the same ladder, held once among the three.
  const rowsOf = (lines, each) => lines.slice(each.first, each.last).map((line) => ORDER_ROW.exec(line)).filter(Boolean);
  const pools = ORDER_LADDERS.map((ladder) => {
    let pool = new Map();
    for (const each of was.filter((one) => ladder.has(one.router))) {
      for (const row of rowsOf(before, each)) {
        if (pool === null || pool.has(row[3])) { pool = null; break; }
        pool.set(row[3], { line: row[0], header: each.header });
      }
    }
    return pool;
  });
  // The pool a router's table is read in, or null where it is read alone.
  const poolOf = (router) => {
    const ladder = orderLadder(router);
    return ladder < 0 ? null : pools[ladder];
  };
  const poolHeld = pools.map(() => new Set());
  for (const each of now.filter((one) => poolOf(one.router) !== null)) {
    for (const row of rowsOf(after, each)) poolHeld[orderLadder(each.router)].add(row[3]);
  }
  if (!deletions && pools.some((pool, ladder) => pool !== null && [...pool.keys()].some((name) => !dropped.has(name) && !poolHeld[ladder].has(name)))) {
    return { problem: 'the ladder loses a row of its tables' };
  }
  const poolSeen = pools.map(() => new Set());
  const rebuilt = [];
  let table = 0;
  for (let index = 0; index < after.length; index += 1) {
    if (table < now.length && index === now[table].first) {
      const base = was[table];
      const head = now[table];
      const rest = new Map();
      for (const line of before.slice(base.first, base.last)) {
        const row = ORDER_ROW.exec(line);
        if (row) rest.set(row[3], line);
      }
      const seen = new Set();
      const added = [];
      for (const line of after.slice(head.first, head.last)) {
        const row = ORDER_ROW.exec(line);
        if (!row) return { problem: `a line of the table of ${head.router} is no row of an entry: ${line.slice(0, 120)}` };
        if (!ORDER_RANK.test(`${row[1]}`)) return { problem: `the rank of "${row[3]}" in the table of ${head.router} is no rank: ${row[1].slice(0, 40)}` };
        if (seen.has(row[3])) return { problem: `the table of ${head.router} holds "${row[3]}" twice` };
        seen.add(row[3]);
        const pool = poolOf(head.router);
        if (pool !== null) {
          const ladderSeen = poolSeen[orderLadder(head.router)];
          if (ladderSeen.has(row[3])) return { problem: `the tables of the ladder hold "${row[3]}" twice` };
          ladderSeen.add(row[3]);
          const kept = pool.get(row[3]);
          if (kept !== undefined) {
            if (head.header !== kept.header || orderFixed(kept.line, kept.header) !== orderFixed(line, head.header)) {
              return { problem: `the row of "${row[3]}" in the table of ${head.router} is not the base's but for its rank and the cells the figures write` };
            }
            continue;
          }
        }
        const original = rest.get(row[3]);
        // Where "fresh" is given (the slots an addition writes), a row of one of them that the base has no row for is
        // new: written again with the cells the rules write blanked as the builder leaves them, at the end of the table.
        if (original === undefined && fresh !== null && fresh.has(row[3]) && head.header === base.header) {
          const names = head.header.split('|').map((name) => name.trim());
          const cells = line.split('|');
          if (cells.length !== names.length) return { problem: `the new row of "${row[3]}" in the table of ${head.router} does not have the columns of its table` };
          // What the rules write in the cells they write is prose, never markup that would reach a reader as more: no brace,
          // no angle bracket, no bracket, and not an unbounded length.
          if (cells.some((cell, at) => ORDER_GENERATED.has(names[at]) && !/^[^{}<>\[\]]{0,1500}$/.test(cell))) {
            return { problem: `the new row of "${row[3]}" in the table of ${head.router} writes a generated cell that is not plain text` };
          }
          added.push(cells.map((cell, at) => (names[at] === 'Rang' ? ' — ' : ORDER_GENERATED.has(names[at]) ? ' à compléter ' : cell)).join('|'));
          continue;
        }
        if (original === undefined || head.header !== base.header || orderFixed(original, base.header) !== orderFixed(line, head.header)) {
          return { problem: `the row of "${row[3]}" in the table of ${head.router} is not the base's but for its rank and the cells the figures write` };
        }
      }
      if (poolOf(head.router) === null && !deletions && seen.size - added.length !== [...rest.keys()].filter((name) => !dropped.has(name)).length) return { problem: `the table of ${head.router} loses a row` };
      for (const line of before.slice(base.first, base.last)) {
        const row = ORDER_ROW.exec(line);
        if (!row || (poolOf(head.router) !== null ? poolHeld[orderLadder(head.router)].has(row[3]) : seen.has(row[3]))) rebuilt.push(line);
      }
      rebuilt.push(...added);
      index = head.last - 1;
      table += 1;
      continue;
    }
    rebuilt.push(after[index]);
  }
  const text = rebuilt.join('\n');
  return { rebuilt: text, moved: text !== newText };
};
// END order guard

// BEGIN links guard
// What the pull request of the sheet corrections may do to the router contracts: write the links the daily relinking
// finds, and nothing else. Read in the whole files, base and head: every line of the base is in the head, in its
// order, and every line the head adds is one of three shapes the writer ("apply_links") gives it, where it gives it.
// An "lmarena" or an "eci" line, or a line that says a candidate is not the model ("not_<kind>_<the name squashed>", a person's
// thumbs down), right under the header of a row of "models" that the base has, once, and not in a row whose "no_record" says
// why no record can describe the entry (a router that picks a model per request, a route); the three lines of a record
// ("slug", "level" and the "level_source" that says where the level comes from) that take the place of a dated "no_record" line,
// which only said that no record described the entry; a new row, at the end of "models", for an entry the head's template has and
// "models" had no row for, as the writer leaves it: its header, then the links found after the first one, each right under the
// header and so the last found first, then the first one's own lines (a "no_record" that says it was linked and that link, or
// the three lines of a record, which a record found later puts in the place of that "no_record", over the link), then the tools
// "unknown", one line of each kind and each counted as a link; and a line of "speech" at the end of its section,
// of an entry of the template, an id and a kind. A name or an id is plain words:
// no brace, no hash, no backslash, no quote, a bounded length. At most "cap" lines, at least one. Returns { problem }
// or { added }. The gate asks it of a pull request, and the job that writes, in LiteLLM_model_drift.yml, of what it was
// handed before it pushes: both load this one text, which "check_drift_publish_guard.py" plays on its cases. Keep the
// markers.
const LINK_NAME = '[A-Za-z0-9][A-Za-z0-9 .,:+()/_-]{0,79}';
const LINK_KEY = new RegExp(`^    (lmarena|eci): "(${LINK_NAME})"$`);
const LINK_NOT = new RegExp(`^    not_(lmarena|eci|slug)_([a-z0-9]{1,80}): "(${LINK_NAME})"$`);
const LINK_SLUG = /^    slug: "([a-z0-9][a-z0-9._-]{0,98})"$/;
const LINK_LEVEL = /^    level: (non-reasoning|minimal|low|medium|reasoning|high|xhigh|max|n\/a)$/;
const linkSource = (level) => (level === 'n/a'
  ? '    level_source: "the family has a single record with no level; the record was linked by the daily relinking"'
  : `    level_source: "static reasoning_effort ${level} in the template; the record was linked by the daily relinking"`);
const LINK_ROW = /^  ([a-z0-9]+(?:-[a-z0-9]+)*):$/;
const LINK_NO_RECORD = /^    no_record: "Linked by the daily relinking on [0-9]{4}-[0-9]{2}-[0-9]{2}: no Artificial Analysis record is matched yet"$/;
const LINK_TOOLS = '    tools: {support: "unknown", source: "not read: the entry was linked by the daily relinking, which reads no tool support"}';
const LINK_SPEECH = new RegExp(`^  ([a-z0-9]+(?:-[a-z0-9]+)*): \\{id: "(${LINK_NAME})", kind: (stt|tts|image|image_edit)\\}$`);
const LINK_LINKABLE = /^    no_record: "(?:Artificial Analysis lists no .+ on [0-9]{4}-[0-9]{2}-[0-9]{2}|No Artificial Analysis record was matched to .+ on [0-9]{4}-[0-9]{2}-[0-9]{2}|Linked by the daily relinking.*)"$/;
const linksProblem = (baseText, headText, names, cap) => {
  const fail = (problem) => ({ problem });
  if (typeof baseText !== 'string' || typeof headText !== 'string') return fail('a contracts file is no text');
  if (baseText.includes('\r') || headText.includes('\r')) return fail('a contracts file holds a carriage return');
  if (!(names instanceof Set) || !Number.isInteger(cap) || cap < 1) return fail('the entries or the cap are not given');
  const before = baseText.split('\n');
  const after = headText.split('\n');
  const rowsOf = new Map();
  const speechOf = new Set();
  let section = null;
  let current = null;
  for (const line of before) {
    const top = /^([a-z_]+):/.exec(line);
    if (top) { section = top[1]; current = null; continue; }
    const linked = section === 'speech' ? /^  ([a-z0-9]+(?:-[a-z0-9]+)*):/.exec(line) : null;
    if (linked) speechOf.add(linked[1]);
    const row = section === 'models' ? LINK_ROW.exec(line) : null;
    if (row) { current = row[1]; rowsOf.set(current, []); continue; }
    if (current !== null && line.startsWith('    ')) rowsOf.get(current).push(line);
  }
  let at = 0;
  let index = 0;
  let added = 0;
  section = null;
  let row = null;
  let underHeader = false;
  let rowKeys = new Set();
  const restBlank = (from) => before.slice(from).every((line) => line.trim() === '');
  // The three lines of a record, from "at" in the head, or null.
  const recordAt = (from) => {
    const slug = LINK_SLUG.exec(after[from] ?? '');
    const level = LINK_LEVEL.exec(after[from + 1] ?? '');
    return slug && level && after[from + 2] === linkSource(level[1]) ? 3 : 0;
  };
  // The new row the writer leaves from "from" in the head, or null: { length, links, twice }, "twice" naming a kind written twice.
  const newRowAt = (from) => {
    let cursor = from + 1;
    const keys = [];
    while (keyOf(after[cursor] ?? '') !== null) {
      keys.push(keyOf(after[cursor]));
      cursor += 1;
    }
    if (LINK_NO_RECORD.test(after[cursor] ?? '') && keyOf(after[cursor + 1] ?? '') !== null) {
      keys.push(keyOf(after[cursor + 1]));
      cursor += 2;
    } else if (recordAt(cursor) === 3) {
      keys.push('slug');
      cursor += 3;
      if (keyOf(after[cursor] ?? '') !== null) {
        keys.push(keyOf(after[cursor]));
        cursor += 1;
      }
    } else return null;
    if (after[cursor] !== LINK_TOOLS) return null;
    return { length: cursor + 1 - from, links: keys.length, twice: keys.find((key, place) => keys.indexOf(key) !== place) ?? null };
  };
  // The key a line of link is, once, or null: a rejection names its candidate, squashed, as the writer squashes it.
  const keyOf = (text) => {
    const link = LINK_KEY.exec(text);
    if (link) return link[1];
    const not = LINK_NOT.exec(text);
    return not && not[3].toLowerCase().replace(/[^a-z0-9]/g, '').slice(0, 80) === not[2] ? `not_${not[1]}_${not[2]}` : null;
  };
  while (index < after.length) {
    const line = after[index];
    if (at < before.length && line === before[at]) {
      const top = /^([a-z_]+):/.exec(line);
      if (top) { section = top[1]; row = null; underHeader = false; }
      else if (section === 'models' && LINK_ROW.test(line)) { row = LINK_ROW.exec(line)[1]; underHeader = true; rowKeys = new Set(); }
      else underHeader = false;
      at += 1;
      index += 1;
      continue;
    }
    const key = keyOf(line);
    if (key !== null && section === 'models' && row !== null && underHeader) {
      const own = rowsOf.get(row) ?? [];
      const no = own.find((each) => each.startsWith('    no_record:'));
      if (own.some((each) => each.startsWith(`    ${key}:`)) || rowKeys.has(key)) return fail(`the row of ${row} has a ${key} already`);
      rowKeys.add(key);
      if (no !== undefined && !LINK_LINKABLE.test(no)) return fail(`the row of ${row} says why no record describes it and is not linked`);
      added += 1;
      index += 1;
      continue;
    }
    if (at < before.length && section === 'models' && row !== null && LINK_LINKABLE.test(before[at]) && recordAt(index) === 3) {
      const own = rowsOf.get(row) ?? [];
      if (own.some((each) => each.startsWith('    slug:')) || rowKeys.has('slug')) return fail(`the row of ${row} has a slug already`);
      rowKeys.add('slug');
      at += 1;
      added += 1;
      index += 3;
      continue;
    }
    const speech = LINK_SPEECH.exec(line);
    if (speech && section === 'speech' && names.has(speech[1]) && (at >= before.length || !before[at].startsWith('  ') || before[at].trim() === '')) {
      if (speechOf.has(speech[1])) return fail(`the speech link of ${speech[1]} is written twice`);
      speechOf.add(speech[1]);
      added += 1;
      index += 1;
      continue;
    }
    const header = LINK_ROW.exec(line);
    const fresh = header && section === 'models' && restBlank(at) && names.has(header[1]) && !rowsOf.has(header[1]) && newRowAt(index);
    if (fresh) {
      if (after.slice(0, index).some((each) => each === line)) return fail(`the row of ${header[1]} is written twice`);
      if (fresh.twice !== null) return fail(`the row of ${header[1]} has a ${fresh.twice} already`);
      added += fresh.links;
      index += fresh.length;
      continue;
    }
    return fail(`line ${index + 1} is neither a line of the base nor a link the writer gives: ${line.slice(0, 120)}`);
  }
  if (at !== before.length) return fail('a line of the contracts is changed, moved or missing');
  if (added === 0) return fail('it writes no link');
  if (added > cap) return fail(`it writes more than ${cap} links`);
  return { added };
};
// END links guard

// BEGIN history guard
// Why the history of the catalogue on a head may not follow the one on its base, or null. The generator adds a point for the
// day it runs, or rewrites the newest one, and the check every pull request runs holds that newest point to what the sources
// measure; the days before it are what no source can tell again, so they are held here. Every day of the base but the newest
// stays as it is, and the head either rewrites the newest or keeps it and adds one day after it, no later than the day after
// "today": a day written ahead of time would make every later run rewrite it rather than add its own. A text may come parsed
// already, which is what a JSON file read through the API can be.
const HISTORY_DAY = /^\d{4}-\d{2}-\d{2}$/;
const historyCanonical = (value) => (value !== null && typeof value === 'object' && !Array.isArray(value)
  ? `{${Object.keys(value).sort().map((key) => `${JSON.stringify(key)}:${historyCanonical(value[key])}`).join(',')}}`
  : JSON.stringify(value));
const historyDays = (text, which) => {
  let value = text;
  if (typeof text === 'string') {
    try {
      value = JSON.parse(text);
    } catch (error) {
      return `the ${which} history is not JSON`;
    }
  }
  if (value === null || typeof value !== 'object' || Array.isArray(value) || Object.keys(value).join() !== 'days' ||
      value.days === null || typeof value.days !== 'object' || Array.isArray(value.days)) {
    return `the ${which} history is not a mapping of one key, "days", holding a mapping`;
  }
  const keys = Object.keys(value.days).sort();
  if (keys.length === 0 || keys.some((day) => !HISTORY_DAY.test(day))) return `the ${which} history holds no day, or a key that is not a day`;
  return { keys, points: value.days };
};
const historyProblem = (baseText, headText, today) => {
  const base = historyDays(baseText, 'base');
  if (typeof base === 'string') return base;
  const head = historyDays(headText, 'head');
  if (typeof head === 'string') return head;
  const same = (day) => Object.hasOwn(head.points, day) && historyCanonical(head.points[day]) === historyCanonical(base.points[day]);
  const newest = base.keys[base.keys.length - 1];
  const changed = base.keys.slice(0, -1).find((day) => !same(day));
  if (changed !== undefined) return `the point of ${changed}, before the newest, is changed or gone`;
  if (!Object.hasOwn(head.points, newest)) return `the newest point of the base, that of ${newest}, is gone`;
  const added = head.keys.filter((day) => !Object.hasOwn(base.points, day));
  if (added.length === 0) return null;
  if (added.length > 1) return `it adds ${added.length} days, where a run adds one`;
  if (!(added[0] > newest)) return `the day it adds, ${added[0]}, is not after the newest of the base, ${newest}`;
  if (!same(newest)) return `it adds ${added[0]} and also changes the point of ${newest}`;
  const latest = new Date(Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate() + 1)).toISOString().slice(0, 10);
  if (added[0] > latest) return `the day it adds, ${added[0]}, is after ${latest}`;
  return null;
};
// END history guard

module.exports = {
  SHEET_LINE, sheetValueFits, sheetIndent, sheetParent, sheetProblem,
  COMPANION_MAPPING, COMPANION_ITEM, COMPANION_ROUTER, COMPANION_DECLARATION, companionNames, companionIndent,
  companionMentions, companionUnits, companionProblem,
  ORDER_ROUTER, ORDER_LADDERS, orderLadder, orderPool, ORDER_END, ORDER_IF, ORDER_ENDIF, ORDER_MEMBER, ORDER_HEAD_BLOCK, ORDER_HAS_BLOCK, ORDER_HEAD_ROW,
  orderCascades, orderLines, ORDER_SLOT, orderProblem, ORDER_TABLE, ORDER_ROW, ORDER_RANK, ORDER_GENERATED,
  orderFixed, orderTables, routingOrderProblem,
  LINK_NAME, LINK_KEY, LINK_NOT, LINK_SLUG, LINK_LEVEL, linkSource, LINK_ROW, LINK_NO_RECORD, LINK_TOOLS,
  LINK_SPEECH, LINK_LINKABLE, linksProblem,
  HISTORY_DAY, historyCanonical, historyDays, historyProblem,
};
