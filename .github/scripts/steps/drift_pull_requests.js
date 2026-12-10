// SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
// SPDX-License-Identifier: AGPL-3.0-only
//
// The script of the step "Open, update or close the drift pull requests" of "LiteLLM_model_drift.yml".
// The workflow checks this directory out and its step loads this file and runs the function it exports. The body
// is not indented under the function: its multi-line strings would carry the indentation into the texts they write.
module.exports = async ({ github, context, core, getOctokit }) => {
const fs = require('fs');
const { owner, repo } = context.repo;
const baseBranch = 'main';
const template = 'templates/LiteLLM_config.yaml.j2';
const catalog = 'docs/CATALOG.md';
const scores = 'docs/catalog_scores.json';
// The three files that name entries besides the template: the deletions take the lines of the entries they
// delete out of them (the companion guard below), and the additions write rows into the first and, for a
// window no catalogue states or a model called by name, into the check that holds the template to it.
const routingDocument = 'docs/ROUTING.md';
const contracts = '.github/LiteLLM_router_contracts.yaml';
const composeCheck = '.github/scripts/check_compose_template.py';
// The catalogue and the figures file are text, a few hundred lines each; a file past this is not that.
const CATALOG_MAX_BYTES = 1000000;
const workflows = process.env.WORKFLOW_FILES.split(/\s+/).filter(Boolean);
const bot = { name: 'github-actions[bot]', email: '41898282+github-actions[bot]@users.noreply.github.com' };
const status = process.env.DRIFT_STATUS;
const base = process.env.BASE_SHA;
const same = (a, b) => (a ?? '').replace(/\r\n/g, '\n').trim() === (b ?? '').replace(/\r\n/g, '\n').trim();
// The pull requests this step opened or updated, for the step that assigns them.
const numbers = [];

// BEGIN template guard
// What the job that made the template may hand over: the template on the commit it worked
// on with lines taken out, and with rows of its "head" table written again. A row is the
// one form "'router': 'name' if has.Provider else ... else 'name'" (or "false"), for a
// router the table already has, naming only models that are entries of the file handed
// over and providers the template's "has" table declares: nothing a template could run.
// Anything else added or changed, or any line out of its order, is refused. Returns why,
// or null. "check_drift_publish_guard.py" plays this function; keep the markers.
const HEAD_BLOCK = /\{%-?\s*set\s+head\s*=\s*\{([\s\S]*?)\}\s*-?%\}/;
const HAS_BLOCK = /\{%-?\s*set\s+has\s*=\s*\{([\s\S]*?)\}\s*-?%\}/;
const HEAD_ROW = /^([ \t]*)'([^']+)'[ \t]*:[ \t]*((?:'[^']+'[ \t]+if[ \t]+has\.\w+[ \t]+else[ \t]+)*(?:'[^']+'|false))(,?)[ \t]*$/;
const headRows = (text) => {
  const block = HEAD_BLOCK.exec(text);
  const rows = new Map();
  for (const line of block ? block[1].split('\n') : []) {
    const row = HEAD_ROW.exec(line);
    if (row) rows.set(row[2], line);
  }
  return rows;
};
const declaredProviders = (text) => {
  const block = HAS_BLOCK.exec(text);
  return new Set(block ? [...block[1].matchAll(/^[ \t]*'(\w+)'[ \t]*:/gm)].map((m) => m[1]) : []);
};
const entryNames = (text) =>
  new Set([...text.matchAll(/^[ \t]*-[ \t]+model_name:[ \t]*(\S+)[ \t]*$/gm)].map((m) => m[1]));
const templateProblem = (baseText, newText) => {
  const baseLines = baseText.split('\n');
  const rows = headRows(baseText);
  const providers = declaredProviders(baseText);
  const names = entryNames(newText);
  let at = 0;
  for (const line of newText.split('\n')) {
    let wanted = line;
    const row = HEAD_ROW.exec(line);
    const original = row ? rows.get(row[2]) : undefined;
    if (original !== undefined && original !== line) {
      for (const term of row[3].matchAll(/'([^']+)'(?:[ \t]+if[ \t]+has\.(\w+))?/g)) {
        if (!names.has(term[1])) return `the row of "${row[2]}" names "${term[1]}", which is no entry of the file`;
        if (term[2] !== undefined && !providers.has(term[2])) return `the row of "${row[2]}" tests the provider "${term[2]}", which the template does not declare`;
      }
      wanted = original;
    }
    while (at < baseLines.length && baseLines[at] !== wanted) at += 1;
    if (at === baseLines.length) return `it holds a line the base does not hold, or holds the lines in another order: ${line.slice(0, 120)}`;
    at += 1;
  }
  return null;
};
// END template guard

// BEGIN sheet guard
// What the job that made the template may hand over for the pull request of the sheet
// corrections: the template on the commit it worked on with the value of lines written
// again, each a "max_input_tokens", "max_output_tokens" or "supports_vision" line of the
// "model_info" of an entry, kept as it is but for that value (a positive whole number, or
// true or false for the image flag). A line added, removed or changed otherwise, a changed
// key, indentation or comment, a line outside the "model_info" of an entry, is refused.
// Returns why, or null. The same block stands in LiteLLM_model_drift.yml, where the job that
// writes asks it of the template it was handed, and in dependabot-auto-merge.yml, where the gate
// asks it of a pull request: neither can load a file of the repository, so each holds its copy.
// "check_drift_publish_guard.py" plays both on the same cases and refuses a pair that differs.
// Keep the markers.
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
// In check_compose_template.py, the declaration of a deleted entry in LITELLM_CALLED_BY_NAME, with the lines
// under it indented further. Nothing is added, changed or moved, and a line that names a deleted entry without
// being one of its own (the placement of an entry that stays, written after it) is never taken. "gone" is the
// set of the names of the entries the template lost, "kept" of those it keeps. Returns why, or null.
// The same block stands in LiteLLM_model_drift.yml, where the job that writes asks it of the files it was
// handed, and in dependabot-auto-merge.yml, where the gate asks it of a pull request: neither can load a
// file of the repository, so each holds its copy. "check_drift_publish_guard.py" plays both on the same
// cases and refuses a pair that differs. Keep the markers.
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
    const open = lines.indexOf('LITELLM_CALLED_BY_NAME = {');
    const close = open < 0 ? -1 : lines.indexOf('}', open + 1);
    for (let number = open + 1; number < close;) {
      let last = number;
      while (last + 1 < close && lines[last + 1].trim() !== '' && companionIndent(lines[last + 1]) > 4) last += 1;
      const head = COMPANION_DECLARATION.exec(lines[number]);
      if (head) units.push({ first: number, last, subject: head[1], kind: 'declaration', parent: open });
      number = last + 1;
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
// reason), in any order. Where "additions" is asked of "orderProblem", and a set of slots of "routingOrderProblem", an
// addition's new slots are taken out of the order and written at the tail of their cascade, one to a condition, and
// its new rows at the end of their table with the cells the rules write blanked: what the additions guard reads is then
// the base with the new entries written in, as the builder writes it, and whether they are new active entries is that
// guard's to say. The same block stands in
// dependabot-auto-merge.yml, where the gate asks it of a pull request, and in LiteLLM_model_drift.yml, where the
// job that writes asks it of what it was handed: neither can load a file of the repository, so each holds its
// copy, and "check_drift_publish_guard.py" plays both on the same cases and refuses a pair that differs.
// Keep the markers.
const ORDER_ROUTER = /^ {4}- (Auto-[A-Za-z-]+):$/;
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
const orderProblem = (baseText, newText, deletions, additions = false) => {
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
        if (additions && !under.has(member.name) && ORDER_SLOT.test(member.name) && member.name.length <= 80 && member.conditions.length <= 1) {
          fresh.push(member);
          const where = `${head.router}\u0000${member.conditions.join(',')}`;
          if (!firstFresh.has(where)) firstFresh.set(where, member.name);
          continue;
        }
        if (under.get(member.name) !== member.conditions.join(',')) {
          return { problem: `the cascade of ${head.router} holds "${member.name}", which the base does not hold under those conditions` };
        }
      }
      if (!deletions && head.members.length - fresh.length !== base.members.length) return { problem: `the cascade of ${head.router} loses a member` };
      const written = after.slice(head.first, head.last);
      const canonical = orderLines(head.members);
      if (written.length !== canonical.length || written.some((line, n) => line !== canonical[n])) {
        return { problem: `the cascade of ${head.router} is not written the way the generator writes it` };
      }
      for (const line of before.slice(base.first, base.last)) {
        const member = ORDER_MEMBER.exec(line);
        if (!member || seen.has(member[1])) rebuilt.push(line);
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
  // to it whole: each such term stands directly before the row's last alternative, which is the base's, names the first
  // new slot of its router's cascade under exactly that provider's condition, and is the only one for its provider; the
  // terms the base had stay as they were, in their order. A row written again that gains no such term (the order the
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
    if (was.last !== 'false' || now.last !== 'false' || JSON.stringify(now.keyed) !== JSON.stringify(was.keyed.concat(gained))) {
      return { problem: `the row of "${written.router}" is not the base's, ending in "false", with a term for each new provider written before it` };
    }
    for (const [name, key] of gained) {
      const found = [...firstFresh].some(([where, first]) => first === name && where.split('\u0000')[1] === key && routerOf(where.split('\u0000')[0]) === written.router.toLowerCase().replace(/_/g, '-'));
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
const routingOrderProblem = (baseText, newText, deletions, fresh = null) => {
  if (typeof baseText !== 'string' || typeof newText !== 'string') return { problem: 'a document is no text' };
  if (baseText.includes('\r') || newText.includes('\r')) return { problem: 'a document holds a carriage return' };
  const before = baseText.split('\n');
  const after = newText.split('\n');
  const was = orderTables(before);
  const now = orderTables(after);
  if (was.length !== now.length || was.some((table, n) => table.router !== now[n].router)) {
    return { problem: 'the tables of the routers are not the base\'s, or are not in its order' };
  }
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
      if (!deletions && seen.size - added.length !== rest.size) return { problem: `the table of ${head.router} loses a row` };
      for (const line of before.slice(base.first, base.last)) {
        const row = ORDER_ROW.exec(line);
        if (!row || seen.has(row[3])) rebuilt.push(line);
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
// or { added }. The same block stands in the gate, which asks it of a pull request, and in LiteLLM_model_drift.yml, which
// asks it of what it was handed before it pushes: neither can load a file of the repository, so each holds its copy,
// and "check_drift_publish_guard.py" plays both on the same cases and refuses a pair that differs. Keep the markers.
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
const LINK_SPEECH = new RegExp(`^  ([a-z0-9]+(?:-[a-z0-9]+)*): \\{id: "(${LINK_NAME})", kind: (stt|tts)\\}$`);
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

// Why the catalogue the other job generated may not be pushed, or null. What it says is the
// generator's, and the check that runs on the pull request holds it to what the template, the
// contracts and the figures produce, so this bounds the file and no more: a text of a size a
// catalogue has.
const catalogProblem = (text) => {
  if (typeof text !== 'string' || text.length === 0) return 'it is empty';
  if (Buffer.byteLength(text, 'utf8') > CATALOG_MAX_BYTES) return `it is longer than ${CATALOG_MAX_BYTES} bytes`;
  return null;
};

// The same for the figures file, which is also JSON, an object. Its shape (numbers, within
// bounds, for entries of the template) is the generator's to hold, and the check that runs on
// the pull request does; this step runs nothing of the repository, so it bounds and no more.
const scoresProblem = (text) => {
  const flaw = catalogProblem(text);
  if (flaw) return flaw;
  try {
    const parsed = JSON.parse(text);
    if (parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)) return 'it is not a JSON object';
  } catch (error) {
    return 'it is not JSON';
  }
  return null;
};

// BEGIN additions builder
// The template an addition pull request carries, built here from nothing but what each
// item names once it is validated: a provider of this table, an id spelt like one and a
// name spelt like the file's, which no word of the template already is. Each entry copies
// the key and the base of its provider's last entry (its last active one, else its last
// commented-out one, which it then follows commented out), so that no key name and no
// address can come from elsewhere, and is written after that entry, under a comment of a
// fixed text, in no cascade. An item with a "usage" other than chat (ADDITION_USAGES) is modelled on
// the provider's last entry of that usage's mode instead, falling back on its last entry of no mode,
// and is written with that mode and its access group. A provider with "free" states its free tier in that catalogue,
// and only its models can be ready, those of one with a "freeSuffix" only when their id ends
// in it. A "keyless" provider's key is a literal marker, copied, and the entry of one that
// "blanksAuthorization" blanks that header, which its gateway refuses a bearer marker for (OVHcloud's
// entries reach a relay that drops it, and carry none). A provider with a "group" is
// one whose models are kept out of "LLM" on purpose, and its entry is written in that group, whatever its mode. Every
// provider has a "data" group, written after the first: what its terms do with the data sent to it
// ("Private-Data", or "Public-Data-Only" where it is not read or not good enough). Returns { text } or { problem }. "check_drift_publish_guard.py" plays these functions, and holds
// them to the script's own build_additions; keep the markers. The "cell" is how a row of docs/ROUTING.md shows the provider:
// its badge alone, labelled with the display name of PROVIDER_DISPLAY_NAMES in generate_catalog.py and
// referenced by the provider's key there, then what is not part of the name in parentheses (OpenRouter's models are all ":free").
// "label" is the name the prose uses.
const ADDITION_PROVIDERS = {
  openrouter: { prefix: 'openrouter/', label: 'OpenRouter', free: 'openrouter.ai/api/v1/models', freeSuffix: ':free', data: 'Public-Data-Only', cell: '![OpenRouter][badge-OpenRouter] (:free)' },
  cerebras: { prefix: 'cerebras/', label: 'Cerebras', data: 'Public-Data-Only', cell: '![Cerebras][badge-Cerebras]' },
  sambanova: { prefix: 'openai/', label: 'SambaNova', data: 'Public-Data-Only', cell: '![SambaNova][badge-SambaNova]' },
  gemini: { prefix: 'gemini/', label: 'Gemini', data: 'Private-Data', cell: '![Google Gemini][badge-Gemini]' },
  groq: { prefix: 'groq/', label: 'Groq', free: 'console.groq.com/docs/rate-limits', data: 'Public-Data-Only', cell: '![Groq][badge-Groq]' },
  mistral: { prefix: 'mistral/', label: 'Mistral', data: 'Private-Data', cell: '![Mistral][badge-Mistral]' },
  deepseek: { prefix: 'deepseek/', label: 'DeepSeek', data: 'Public-Data-Only', cell: '![DeepSeek][badge-DeepSeek]' },
  cloudflare: { prefix: 'cloudflare/', label: 'Cloudflare', free: 'developers.cloudflare.com/workers-ai/platform/pricing/', data: 'Private-Data', cell: '![Cloudflare Workers AI][badge-Cloudflare]' },
  kilo: { prefix: 'openai/', label: 'Kilo Gateway', free: 'ai-gateway.kilo.ai/api/v1/models', keyless: true, blanksAuthorization: true, data: 'Public-Data-Only', cell: '![Kilo Gateway][badge-Kilo]' },
  nvidia: { prefix: 'nvidia_nim/', label: 'NVIDIA', data: 'Public-Data-Only', cell: '![NVIDIA][badge-NVIDIA]' },
  ovhcloud: { prefix: 'openai/', label: 'OVHcloud', keyless: true, data: 'Private-Data', cell: '![OVHcloud AI Endpoints][badge-OVHcloud]' },
  requesty: { prefix: 'openai/', label: 'Requesty', free: 'router.eu.requesty.ai/v1/models', data: 'Public-Data-Only', cell: '![Requesty][badge-Requesty]' },
  zai: { prefix: 'zai/', label: 'Z AI', free: 'docs.z.ai/guides/overview/pricing.md', data: 'Public-Data-Only', cell: '![Z AI][badge-Zai]' },
  centai: { prefix: 'openai/', label: 'Cent AI', data: 'Public-Data-Only', cell: '![Cent AI][badge-Cent_AI]' },
  aionlabs: { prefix: 'openai/', label: 'Aion Labs', group: 'Fiction', data: 'Private-Data', cell: '![Aion Labs][badge-Aion_Labs]' },
  vercel: { prefix: 'vercel_ai_gateway/', label: 'Vercel AI Gateway', free: 'vercel.com/ai-gateway/models?freeTier=true', data: 'Public-Data-Only', cell: '![Vercel AI Gateway][badge-Vercel_AI_Gateway]' },
  anthropic: { prefix: 'anthropic/', label: 'Anthropic', data: 'Private-Data', cell: '![Anthropic][badge-Anthropic]' },
  voyageai: { prefix: 'voyage/', label: 'Voyage AI', data: 'Public-Data-Only', cell: '![Voyage AI][badge-Voyage_AI]' },
  axforge: { prefix: 'openai/', label: 'AxForge', free: 'axforge.ai/pricing/', data: 'Private-Data', cell: '![AxForge][badge-AxForge]' },
};
// The usages other than chat an item may carry, each with the "model_info.mode" and the access
// group the template holds its entries to (check_compose_template.py). The first five are served
// by a router or a client of the gateway, and a Live API session is called by its name, in the group of
// the text models; the others are kinds of model it has none for yet, written all the same so that a
// person keeps one or turns it down. A model served by LiteLLM's chat route that also takes or gives
// audio is an item with no usage, written as chat.
// A provider with a "group" of its own is in that group whatever the mode.
const ADDITION_USAGES = {
  embeddings: { mode: 'embedding', group: 'Embeddings' },
  speech: { mode: 'audio_speech', group: 'TTS' },
  transcription: { mode: 'audio_transcription', group: 'STT' },
  decision: { mode: 'evaluation', group: 'Decisions' },
  extraction: { mode: 'extraction', group: 'Extraction' },
  realtime: { mode: 'realtime', group: 'LLM' },
  image: { mode: 'image_generation', group: 'Images' },
  image_edit: { mode: 'image_edit', group: 'Image-Edit' },
  video: { mode: 'video_generation', group: 'Videos' },
  rerank: { mode: 'rerank', group: 'Rerank' },
  moderation: { mode: 'moderation', group: 'Moderation' },
  ocr: { mode: 'ocr', group: 'OCR' },
};
// An "api_base" read whole from the environment, which only Cloudflare's embeddings carry: they go
// through its OpenAI-compatible endpoint, whose address holds the account's identifier.
const ADDITION_ENV_BASES = { 'os.environ/CLOUDFLARE_EMBEDDINGS_API_BASE': 'cloudflare' };
// The providers whose image models are called through LiteLLM's "openai/" route, with the base their documentation gives.
const ADDITION_IMAGE_ROUTES = { vercel: 'https://ai-gateway.vercel.sh/v1' };
// The providers whose rerankers are called through LiteLLM's "cohere/" route, with the bare host their documentation
// gives: a stopgap while LiteLLM's rerank refuses the provider's own prefix.
const ADDITION_RERANK_ROUTES = { vercel: 'https://ai-gateway.vercel.sh' };
// The cascade an active entry is given a slot in, at its tail: an entry whose mode has a router is in
// a cascade, or the template fails its checks. A text entry goes to "Auto-Flash-Lite", Aion Labs' and
// Anthropic's to the router of their own, a typed one to the router of its mode; embeddings and the kinds the gateway
// has no router for get none. "providers" are those a router routes to, and "slotIf" the condition a
// provider's members are written under in a cascade (null for a provider that needs no key).
const ADDITION_ROUTERS = {
  'flash-lite': { name: 'Auto-Flash-Lite' },
  stt: { name: 'Auto-STT', providers: ['groq', 'gemini'] },
  tts: { name: 'Auto-TTS', providers: ['gemini'] },
  decision: { name: 'Auto-Decision', providers: ['cloudflare'], members: ['gemini', 'openrouter', 'vercel'] },
  extraction: { name: 'Auto-Extraction', providers: ['cloudflare'] },
  rerank: { name: 'Auto-Rerank', providers: ['voyageai', 'axforge'], members: ['vercel'] },
  fiction: { name: 'Auto-Fiction', providers: ['aionlabs'] },
  paid: { name: 'Auto-Paid', providers: ['anthropic'] },
  image: { name: 'Auto-Image', providers: ['vercel'], keylessMembers: true },
  image_edit: { name: 'Auto-Image-Edit', providers: ['vercel'] },
};
const ADDITION_ROUTER_OF_USAGE = { chat: 'flash-lite', speech: 'tts', transcription: 'stt', decision: 'decision', extraction: 'extraction', rerank: 'rerank', image: 'image', image_edit: 'image_edit' };
const ADDITION_SLOT_CONDITIONS = {
  gemini: 'has.Gemini', mistral: 'has.Mistral', groq: 'has.Groq', openrouter: 'has.OpenRouter', deepseek: 'has.DeepSeek',
  cloudflare: 'has.Cloudflare', zai: 'has.Zai', requesty: 'has.Requesty', nvidia: 'has.NVIDIA', centai: 'has.Cent_AI',
  aionlabs: 'has.Aion_Labs', vercel: 'has.Vercel_AI_Gateway', anthropic: 'has.Anthropic', axforge: 'has.AxForge', voyageai: 'has.Voyage_AI', kilo: null, ovhcloud: null, omniroute: null,
};
const slotRouter = (provider, usage) => {
  if (provider === 'aionlabs') return usage === 'chat' ? 'fiction' : null;
  if (provider === 'anthropic') return usage === 'chat' ? 'paid' : null;
  return Object.hasOwn(ADDITION_ROUTER_OF_USAGE, usage) ? ADDITION_ROUTER_OF_USAGE[usage] : null;
};
const slotRefusal = (provider, usage) => {
  const router = slotRouter(provider, usage);
  if (router === null) return null;
  const providers = ADDITION_ROUTERS[router].providers;
  if (providers !== undefined && !ADDITION_ROUTERS[router].keylessMembers && !providers.includes(provider) && !(ADDITION_ROUTERS[router].members ?? []).includes(provider)) return `${provider} is not one of the providers of the ${ADDITION_ROUTERS[router].name} router, which exists only when one of them has a key`;
  if (!Object.hasOwn(ADDITION_SLOT_CONDITIONS, provider)) return `${provider} has no key variable to write a slot under`;
  return null;
};
const slotLines = (provider, router, name) => {
  const condition = ADDITION_SLOT_CONDITIONS[provider];
  const providers = ADDITION_ROUTERS[router].providers;
  if (condition === null || (providers !== undefined && providers.length === 1 && providers[0] === provider && !ADDITION_ROUTERS[router].keylessMembers && ADDITION_ROUTERS[router].members === undefined)) return [`        - ${name}`];
  return [`{% if ${condition} %}`, `        - ${name}`, '{% endif %}'];
};
// The row of a router in the template's "head" table, completed for the providers that have a member of its cascade:
// the first member of a provider the row has no term for is written with "'name' if has.Key else", before the row's
// last alternative, which must be "false" (a row that ends in a model needs none: the router exists whatever the
// keys); a file with no head table has nothing to complete. "terms" is { router: [[key, name]] } in the order the slots were written. Returns { text } or { problem }.
const ADDITION_HEAD_BLOCK = /\{%-?\s*set\s+head\s*=\s*\{([\s\S]*?)\}\s*-?%\}/;
const ADDITION_HEAD_ROW = /^([ \t]*)'([^']+)'[ \t]*:[ \t]*((?:'[^']+'[ \t]+if[ \t]+has\.\w+[ \t]+else[ \t]+)*(?:'[^']+'|false))(,?)[ \t]*$/;
const additionHeadExtension = (text, terms) => {
  const block = ADDITION_HEAD_BLOCK.exec(text);
  if (terms.size === 0 || !block) return { text };
  const lines = text.split('\n');
  const first = text.slice(0, block.index + block[0].indexOf('{', block[0].indexOf('=')) + 1).split('\n').length - 1;
  const rows = new Map();
  let unreadable = false;
  block[1].split('\n').forEach((line, offset) => {
    if (line.trim() === '') return;
    const row = ADDITION_HEAD_ROW.exec(line);
    if (row === null) unreadable = true;
    else rows.set(row[2], { line: first + offset, lead: row[1], chain: row[3], comma: row[4] });
  });
  if (unreadable || rows.size === 0) return { problem: "the head table of the template cannot be read, where a row has to be completed for a provider's first member" };
  for (const [router, written] of terms) {
    if (!rows.has(router)) return { problem: `the head table of the template has no row for ${router}` };
    const row = rows.get(router);
    if (!row.chain.endsWith('false')) continue;
    const present = new Set([...row.chain.matchAll(/'[^']+'[ \t]+if[ \t]+has\.(\w+)[ \t]+else[ \t]+/g)].map((m) => m[1]));
    let fresh = '';
    for (const [key, name] of written) {
      if (present.has(key)) continue;
      present.add(key);
      fresh += `'${name}' if has.${key} else `;
    }
    if (fresh !== '') lines[row.line] = `${row.lead}'${router}': ${row.chain.slice(0, -'false'.length)}${fresh}false${row.comma}`;
  }
  return { text: lines.join('\n') };
};
// The index of the line a slot at the tail of a router's cascade is written before: the "endif"
// that closes the router's own block, or the first line that is no member. null without such a
// cascade, and -1 for one that cannot be read (an else branch).
const cascadeTail = (lines, router) => {
  const heading = `    - ${ADDITION_ROUTERS[router].name}:`;
  const start = lines.findIndex((line) => line.trimEnd() === heading);
  if (start < 0) return null;
  let depth = 0;
  for (let index = start + 1; index < lines.length; index++) {
    const line = lines[index];
    if (/^\{%-?\s*(else|elif)\b.*%\}$/.test(line)) return -1;
    if (/^\{%-?\s*if\b.*%\}$/.test(line)) depth += 1;
    else if (/^\{%-?\s*endif\s*-?%\}$/.test(line)) {
      if (depth === 0) return index;
      depth -= 1;
    } else if (!/^        - [^\s#]+$/.test(line)) return index;
  }
  return lines.length;
};
// The routers whose table docs/ROUTING.md keeps among those a slot goes to, and what a row says of an entry
// the run knows no more of: check_routing_document.py reads the entry and the level, and a person the rest.
const ADDITION_TABLE_ROUTERS = ['flash-lite', 'fiction', 'paid'];
const ADDITION_NOT_KNOWN = 'à compléter';
const ADDITION_LEVEL = 'non fixé : à compléter';
const ADDITION_REASON = 'proposé par la veille en queue de cascade : chiffres, facturation, niveau et place à compléter par une personne';
// What the row of a ready model says, which the run knows more of than of a model to verify, and what the row of
// one that no ranking measures for certain says where its figures would be.
const ADDITION_UNMEASURED = 'non mesuré';
const ADDITION_READY_CELLS = {
  Facturation: 'gratuit, lu par la veille sur la page ou dans l\'API de son fournisseur',
  Niveau: 'non fixé : la veille ne règle aucun niveau',
  Indice: 'voir la pull request',
  Délai: 'voir la pull request',
  Raison: 'proposé par la veille en queue de cascade, chiffres dans la pull request : la place se règle à la main si elle doit changer',
};
const ADDITION_VERIFIED_BILLING = 'gratuit, vérifié par une personne : voir le commentaire de l\'entrée';
const ADDITION_UNMEASURED_REASON = 'non mesuré : ni Artificial Analysis ni Epoch AI n\'a de chiffre sûr pour lui, donc en queue des membres gratuits de sa cascade';
const ADDITION_SHEET_FIELDS = ['max_input_tokens', 'max_output_tokens', 'supports_vision'];
// A sheet as a catalogue states it of a text model: one to three of its fields, the counts positive whole
// numbers of at most twelve digits and the image flag a boolean.
const sheetFits = (sheet) => sheet !== null && typeof sheet === 'object' && !Array.isArray(sheet) &&
  Object.keys(sheet).length > 0 && Object.keys(sheet).every((field) => ADDITION_SHEET_FIELDS.includes(field) &&
    (field === 'supports_vision' ? typeof sheet[field] === 'boolean'
      : Number.isInteger(sheet[field]) && sheet[field] >= 1 && sheet[field] <= 999999999999));
// The keys an item may carry beside its provider, its id and its name, and the limits a provider's page states of a
// model, in the order its entries write them: one to four, each a positive whole number of at most twelve digits.
const ADDITION_ITEM_KEYS = ['id', 'name', 'provider', 'usage', 'sheet', 'paid', 'limits', 'unmeasured', 'uncallable', 'reactivate', 'verified', 'dropped', 'specialised'];
// The kinds of specialised model an item may be, each with what it is in English (the comment above its entry and its row of
// LITELLM_CALLED_BY_NAME) and in French (its row of docs/ROUTING.md): a chat entry with no slot, called by name, in the pull
// request to verify, or in the ready one once a person kept it, with no more than its sheet and its limits.
const ADDITION_SPECIALISED = {
  'voice-agent': { en: 'a voice-agent model', fr: "un modèle d'agent vocal" },
  translation: { en: 'a translation model', fr: 'un modèle de traduction' },
  'code-apply': { en: 'a model that applies code changes', fr: 'un modèle qui applique des modifications de code' },
  extractor: { en: 'an extractor of structured data', fr: 'un extracteur de données structurées' },
  'svg-or-caption': { en: 'an SVG or image-description generator', fr: "un générateur de SVG ou de descriptions d'images" },
  summary: { en: 'a summarisation model', fr: 'un modèle de résumé' },
  domain: { en: 'a model tuned for a domain or a language', fr: 'un modèle réglé pour un domaine ou une langue' },
  search: { en: 'a search or source-synthesis model', fr: 'un modèle de recherche ou de synthèse de sources' },
  'tool-calls': { en: 'a model that returns tool calls only, never text', fr: "un modèle qui ne renvoie que des appels d'outils, jamais de texte" },
  detector: { en: 'a detector of generated content, deepfakes or other', fr: 'un détecteur (contenu généré, deepfake, ou autre)' },
  classifier: { en: 'a classifier', fr: 'un classifieur' },
  specialised: { en: 'a model its card says is specialised', fr: 'un modèle que sa fiche dit spécialisé' },
};
const ADDITION_SPECIALISED_KEYS = ['id', 'name', 'provider', 'specialised', 'sheet', 'limits', 'verified'];
const ADDITION_SPECIALISED_REASON = "d'après sa fiche ou son identifiant, proposé par la veille : un modèle spécialisé, appelé par son nom et hors des cascades générales ; à confirmer par une personne";
const ADDITION_NAMED_REASON = 'by its card or its id, proposed by the drift run: a specialised model, which the general cascades do not hold';
// The same, once a person kept it by reacting to its comment, with the day of the decision.
const ADDITION_SPECIALISED_VERIFIED_REASON = (day) => `d'après sa fiche ou son identifiant, confirmé par une personne le ${day} : un modèle spécialisé, appelé par son nom et hors des cascades générales`;
const ADDITION_NAMED_VERIFIED_REASON = (day) => `by its card or its id, confirmed by a person on ${day}: a specialised model, which the general cascades do not hold`;
// Who may decide a model of the pull request to verify by reacting to its comment: the maintainer. The gate job
// reads who reacted; the script holds the same list (DECIDERS).
const DECIDERS = ['tigerblue77'];
const ADDITION_LIMIT_FIELDS = ['rpm', 'tpm', 'rpd', 'tpd', 'max_completion_tokens'];
const limitsFit = (limits) => limits !== null && typeof limits === 'object' && !Array.isArray(limits) &&
  Object.keys(limits).length > 0 && Object.keys(limits).every((field) => ADDITION_LIMIT_FIELDS.includes(field) &&
    Number.isInteger(limits[field]) && limits[field] >= 1 && limits[field] <= 999999999999);
// The "verified" and the "dropped" of an item are { by, on }, by one of DECIDERS and on a day; the "dropped" is all an
// item set aside carries beside its provider, its id and its name. The one excludes the other.
const isDay = (value) => typeof value === 'string' && ADDITION_DATE.test(value);
const isPlain = (value) => value !== null && typeof value === 'object' && !Array.isArray(value);
const decisionFits = (item) => {
  if (Object.hasOwn(item, 'verified') && Object.hasOwn(item, 'dropped')) return false;
  if (Object.hasOwn(item, 'verified')) {
    const { verified } = item;
    return isPlain(verified) && Object.keys(verified).length === 2 && DECIDERS.includes(verified.by) && isDay(verified.on) &&
      !Object.hasOwn(item, 'uncallable') && !Object.hasOwn(item, 'reactivate');
  }
  if (Object.hasOwn(item, 'dropped')) {
    const { dropped } = item;
    return isPlain(dropped) && Object.keys(dropped).length === 2 && DECIDERS.includes(dropped.by) && isDay(dropped.on) &&
      Object.keys(item).length === 4 && ['id', 'name', 'provider'].every((key) => Object.hasOwn(item, key));
  }
  return true;
};
const ADDITION_KINDS = ['ready', 'to_verify'];
const ADDITION_LIMIT = 25;
const ADDITION_ID = /^(?!.*(?:::|\/\/))(?:@cf\/|~)?[A-Za-z0-9][A-Za-z0-9._:\/+~-]{0,198}[A-Za-z0-9]$/;
const ADDITION_NAME = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const ADDITION_CREDENTIAL = /^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/;
const ADDITION_MARKER = /^[a-z][a-z0-9-]{0,63}$/;
const ADDITION_BASE = /^(?:https:\/\/[a-z0-9.-]+(?::[0-9]{1,5})?|http:\/\/ovhcloud_relay:8080)(?:\/[A-Za-z0-9._-]+)*\/?$/;
const ADDITION_DATE = /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/;
// The reason an item of a provider recorded as paid carries, written in a comment: one line of printable ASCII
// with no brace, since the template is Jinja and a comment of it is read as such.
const ADDITION_PAID = /^(?!.*[{}])[!-~](?:[ -~]{0,998}[!-~])?$/;
// The comment this run writes above an entry it wrote as uncallable, and the only one whose entry it re-activates.
const ADDITION_UNCALLABLE_NOTE = /^  # Not routed to: proposed by the drift run on [0-9]{4}-[0-9]{2}-[0-9]{2}, LiteLLM cannot call it: [!-~](?:[ -~]*[!-~])?\.$/;
const ADDITION_ENTRY = /^  (# )?- model_name: ([^\s#]+)\s*$/;
const ADDITION_FIELD = /^\s+(model|api_key|litellm_credential_name|api_base|mode):\s*(?:"([^"]*)"|(\S+))\s*$/;
const providerOf = (model, apiBase) => {
  if (typeof model !== 'string' || !model.includes('/')) return null;
  const prefix = model.slice(0, model.indexOf('/'));
  if (['gemini', 'groq', 'mistral', 'deepseek', 'cerebras', 'openrouter', 'cloudflare', 'zai', 'anthropic'].includes(prefix)) return prefix;
  if (prefix === 'nvidia_nim') return 'nvidia';
  if (prefix === 'vercel_ai_gateway') return 'vercel';
  if (prefix === 'openai' && typeof apiBase === 'string' && Object.hasOwn(ADDITION_ENV_BASES, apiBase)) return ADDITION_ENV_BASES[apiBase];
  if (prefix === 'voyage') return 'voyageai';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('api.sambanova.ai')) return 'sambanova';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('ai-gateway.kilo.ai')) return 'kilo';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('ovhcloud_relay')) return 'ovhcloud';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('requesty.ai')) return 'requesty';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('api.cent-ai.dev')) return 'centai';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('api.aionlabs.ai')) return 'aionlabs';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('api.axforge.ai')) return 'axforge';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('ai-gateway.vercel.sh')) return 'vercel';
  if (prefix === 'cohere' && typeof apiBase === 'string' && apiBase.includes('ai-gateway.vercel.sh')) return 'vercel';
  return null;
};
const additionEntries = (lines) => {
  const start = lines.indexOf('model_list:');
  if (start < 0) return null;
  let end = lines.findIndex((line, index) => index > start && /^[A-Za-z_][A-Za-z0-9_]*:/.test(line));
  if (end < 0) end = lines.length;
  const entries = [];
  for (let index = start + 1; index < end; index++) {
    const head = ADDITION_ENTRY.exec(lines[index]);
    if (!head) continue;
    const commented = head[1] !== undefined;
    const entry = { name: head[2], commented, fields: {}, last: index, start: index };
    const body = commented ? /^  # {2,}\S/ : /^ {4,}\S/;
    let at = index + 1;
    while (at < end && body.test(lines[at])) {
      const field = ADDITION_FIELD.exec(commented ? lines[at].slice(4) : lines[at]);
      if (field && !Object.hasOwn(entry.fields, field[1])) entry.fields[field[1]] = field[2] ?? field[3];
      entry.last = at;
      at += 1;
    }
    entry.end = entry.last;
    entry.uncallable = commented && index >= 2 && lines[index - 2] === '' && ADDITION_UNCALLABLE_NOTE.test(lines[index - 1]);
    while (commented && at < end && /^  #( |$)/.test(lines[at])) {
      entry.last = at;
      at += 1;
    }
    entries.push(entry);
  }
  return entries;
};
const additionsTemplate = (baseText, date, kind, items) => {
  if (typeof baseText !== 'string' || baseText.includes('\r')) return { problem: 'the base template is not a text with plain line feeds' };
  if (typeof date !== 'string' || !ADDITION_DATE.test(date)) return { problem: 'the date is no date' };
  if (!ADDITION_KINDS.includes(kind)) return { problem: 'the kind is neither ready nor to_verify' };
  if (!Array.isArray(items) || items.length === 0 || items.length > ADDITION_LIMIT) return { problem: `there are no items, or more than ${ADDITION_LIMIT}` };
  const lines = baseText.split('\n');
  const entries = additionEntries(lines);
  if (!entries) return { problem: 'the base template has no "model_list:" line' };
  const words = new Set(baseText.match(/[A-Za-z0-9_.-]+/g) ?? []);
  const ignored = new Set([...baseText.matchAll(/^\s*#\s*drift-ignore\s*:\s*(\S+)\s+--/gm)].map((m) => m[1]));
  // The providers reached through one OpenAI-compatible prefix share their ids and differ by their address alone, so a
  // model is already an entry only where an entry of the same provider, or of none this reads, holds it.
  const known = new Set(entries.filter((entry) => entry.fields.model).map((entry) => `${entry.fields.model}\u0000${providerOf(entry.fields.model, entry.fields.api_base) ?? ''}`));
  const names = new Set();
  const after = new Map();
  const slots = new Map();
  const terms = new Map();
  const slotted = [];
  const named = [];
  const deleted = new Set();
  for (const item of items) {
    if (item === null || typeof item !== 'object' || Array.isArray(item) || !['id', 'name', 'provider'].every((key) => Object.hasOwn(item, key)) || !Object.keys(item).every((key) => ADDITION_ITEM_KEYS.includes(key)) || (Object.hasOwn(item, 'sheet') && Object.hasOwn(item, 'usage'))) return { problem: 'an item is not {provider, id, name} with, at most, a usage or a sheet, a paid reason, the limits of its free plan and the mark that no ranking measures it' };
    if (!decisionFits(item)) return { problem: 'an item\'s decision is not one a person of DECIDERS made on a day, nor a dropped item\'s alone' };
    if ((Object.hasOwn(item, 'verified') || Object.hasOwn(item, 'dropped')) && (kind !== 'ready' || Object.hasOwn(item, 'paid'))) return { problem: 'a decided addition goes in the ready pull request, and only there, and is not a paid one' };
    if (Object.hasOwn(item, 'limits') && !limitsFit(item.limits)) return { problem: 'an item\'s limits are not the requests and tokens per minute and per day its provider\'s page states' };
    if (Object.hasOwn(item, 'unmeasured') && (item.unmeasured !== true || kind !== 'ready')) return { problem: 'only an item of the ready pull request is marked as measured by no ranking, and by true' };
    if (Object.hasOwn(item, 'paid') && !(typeof item.paid === 'string' && ADDITION_PAID.test(item.paid))) return { problem: 'an item\'s paid reason is not one plain line' };
    if (Object.hasOwn(item, 'paid') && kind !== 'ready') return { problem: 'a paid addition goes in the ready pull request, and only there' };
    if (Object.hasOwn(item, 'uncallable') && !(typeof item.uncallable === 'string' && ADDITION_PAID.test(item.uncallable))) return { problem: 'an item\'s uncallable reason is not one plain line' };
    if (Object.hasOwn(item, 'uncallable') && (kind !== 'ready' || !Object.keys(item).every((key) => ['id', 'name', 'provider', 'usage', 'uncallable'].includes(key)))) return { problem: 'an uncallable addition goes in the ready pull request, and only there, with no more than its usage' };
    if (Object.hasOwn(item, 'reactivate') && (item.reactivate !== true || kind !== 'ready' || !Object.keys(item).every((key) => ['id', 'name', 'provider', 'usage', 'reactivate'].includes(key)))) return { problem: 'a reactivated model goes in the ready pull request, and only there, with no more than its usage' };
    if (Object.hasOwn(item, 'sheet') && !sheetFits(item.sheet)) return { problem: 'an item\'s sheet is not a context window, a longest answer or an image flag its catalogue states' };
    if (Object.hasOwn(item, 'specialised') && (typeof item.specialised !== 'string' || !Object.hasOwn(ADDITION_SPECIALISED, item.specialised) || (kind === 'ready') !== Object.hasOwn(item, 'verified') || !Object.keys(item).every((key) => ADDITION_SPECIALISED_KEYS.includes(key)))) return { problem: 'a specialised model goes in the pull request to verify, or in the ready one once a person kept it, as one of the kinds it knows, with no more than its sheet and its limits' };
    const { provider, id, name } = item;
    if (typeof provider !== 'string' || !Object.hasOwn(ADDITION_PROVIDERS, provider)) return { problem: 'an item names no provider this reads' };
    const spec = ADDITION_PROVIDERS[provider];
    const hasUsage = Object.hasOwn(item, 'usage');
    if (hasUsage && (typeof item.usage !== 'string' || !Object.hasOwn(ADDITION_USAGES, item.usage))) return { problem: 'an item\'s usage is none the template has a mode for' };
    const usage = hasUsage ? ADDITION_USAGES[item.usage] : null;
    const embedsThroughEnv = provider === 'cloudflare' && item.usage === 'embeddings';
    const imageThroughOpenAI = (item.usage === 'image' || item.usage === 'image_edit') && Object.hasOwn(ADDITION_IMAGE_ROUTES, provider);
    const rerankThroughCohere = item.usage === 'rerank' && Object.hasOwn(ADDITION_RERANK_ROUTES, provider);
    const prefix = embedsThroughEnv || imageThroughOpenAI ? 'openai/' : rerankThroughCohere ? 'cohere/' : spec.prefix;
    if (kind === 'ready' && spec.free === undefined && !Object.hasOwn(item, 'paid') && !Object.hasOwn(item, 'uncallable') && !Object.hasOwn(item, 'verified') && !Object.hasOwn(item, 'dropped')) return { problem: 'a ready addition is of a provider whose API states its free tier, and only' };
    if (typeof id !== 'string' || !ADDITION_ID.test(id)) return { problem: 'an id is not spelt like one' };
    if (spec.freeSuffix !== undefined && !id.endsWith(spec.freeSuffix)) return { problem: 'an id of a provider whose API states its free tier does not end in ":free"' };
    if (typeof name !== 'string' || name.length > 80 || !ADDITION_NAME.test(name)) return { problem: 'a name is not spelt like the file\'s' };
    let old = null;
    if (Object.hasOwn(item, 'reactivate')) {
      old = entries.find((entry) => entry.commented && entry.name === name && entry.fields.model === prefix + id) ?? null;
      if (old === null) return { problem: 'the template holds no commented-out entry of that name and model to re-activate' };
      if (old.start < 2 || lines[old.start - 2] !== '' || !ADDITION_UNCALLABLE_NOTE.test(lines[old.start - 1])) return { problem: `the entry ${name} is not one this run wrote as uncallable` };
      if (names.has(name)) return { problem: `the name ${name} is already another item's` };
      for (let at = old.start - 2; at <= old.end; at++) deleted.add(at);
    } else if (words.has(name) || names.has(name)) return { problem: `the name ${name} is already a word of the template or another item's` };
    names.add(name);
    if (old === null && (known.has(`${prefix}${id}\u0000${provider}`) || known.has(`${prefix}${id}\u0000`))) return { problem: `${provider}/${id} is already an entry` };
    known.add(`${prefix}${id}\u0000${provider}`);
    if (ignored.has(`${provider}/${id}`)) return { problem: `${provider}/${id} is set aside by a drift-ignore line` };
    const own = entries.filter((entry) => entry !== old && !entry.uncallable).filter((entry) => providerOf(entry.fields.model, entry.fields.api_base) === provider);
    const lastOf = (pool) => [...pool].reverse().find((entry) => !entry.commented) ?? pool[pool.length - 1];
    const usable = own.filter((entry) => !Object.hasOwn(ADDITION_ENV_BASES, entry.fields.api_base));
    const same = usage ? own.filter((entry) => entry.fields.mode === usage.mode) : [];
    const modeless = usable.filter((entry) => entry.fields.mode === undefined);
    const anchor = same.length > 0 ? lastOf(same) : lastOf(modeless.length > 0 ? modeless : usable);
    if (!anchor) return { problem: `the template has no entry of ${provider} to model one on` };
    const key = anchor.fields.api_key;
    let apiBase = anchor.fields.api_base;
    const envBase = embedsThroughEnv ? apiBase : undefined;
    if (embedsThroughEnv) {
      if (envBase === undefined || !Object.hasOwn(ADDITION_ENV_BASES, envBase)) return { problem: 'the template has no embedding entry of cloudflare to model one on' };
      apiBase = undefined;
    }
    if (imageThroughOpenAI) apiBase = ADDITION_IMAGE_ROUTES[provider];
    if (rerankThroughCohere) apiBase = ADDITION_RERANK_ROUTES[provider];
    const credential = anchor.fields.litellm_credential_name;
    if (spec.keyless) {
      if (typeof key !== 'string' || !ADDITION_MARKER.test(key)) return { problem: `the key of the entry ${anchor.name} is not a plain marker, as a keyless gateway's is` };
    } else if (typeof credential !== 'string' || !ADDITION_CREDENTIAL.test(credential)) return { problem: `the entry ${anchor.name} does not read its key through a credential` };
    if (apiBase !== undefined && !ADDITION_BASE.test(apiBase)) return { problem: `the api_base of the entry ${anchor.name} is not a plain https address, nor the relay's` };
    if (Object.hasOwn(item, 'dropped')) {
      // The model is set aside: the one line that says so, where its entry would have gone, and nothing else.
      after.set(anchor.last, (after.get(anchor.last) ?? []).concat([['', `  # drift-ignore: ${provider}/${id} -- set aside by ${item.dropped.by} on ${item.dropped.on}`]]));
      continue;
    }
    if (kind === 'ready' && anchor.commented && !Object.hasOwn(item, 'paid') && !Object.hasOwn(item, 'uncallable')) return { problem: 'a ready addition follows an active entry' };
    if (Object.hasOwn(item, 'specialised') && anchor.commented) return { problem: 'a specialised model follows an active entry, since it is declared called by name' };
    const lead = anchor.commented || Object.hasOwn(item, 'uncallable') || Object.hasOwn(item, 'paid') ? '  # ' : '  ';
    let note;
    if (Object.hasOwn(item, 'verified')) note = `Verified by ${item.verified.by} on ${item.verified.on}: ${provider}/${id}.`;
    else if (Object.hasOwn(item, 'uncallable')) note = `Not routed to: proposed by the drift run on ${date}, LiteLLM cannot call it: ${item.uncallable}.`;
    else if (Object.hasOwn(item, 'paid')) note = `Not routed to: proposed by the drift run on ${date}, paid: ${item.paid}.`;
    else if (anchor.commented) note = `Not routed to: proposed by the drift run on ${date}, its free tier on ${spec.label} not verified yet.`;
    else if (spec.free !== undefined && (kind === 'ready' || !['groq', 'zai', 'cloudflare', 'axforge'].includes(provider))) note = `Proposed by the drift run on ${date}: listed free by "${spec.free}" that day.`;
    else note = `Proposed by the drift run on ${date}: its free tier on ${spec.label} is not verified yet.`;
    // A kept one carries the note of a person's decision alone, which the gate reads as it is.
    if (Object.hasOwn(item, 'specialised') && !Object.hasOwn(item, 'verified')) note = `${note.slice(0, -1)}; ${ADDITION_SPECIALISED[item.specialised].en} by its card or its id, called by name and in no general cascade.`;
    const block = ['', `  # ${note}`, `${lead}- model_name: ${name}`, `${lead}  model_info:`];
    if (usage) block.push(`${lead}    mode: ${usage.mode}`);
    block.push(`${lead}    access_groups: ["${spec.group ?? (usage ? usage.group : 'LLM')}", "${spec.data}"]`);
    for (const field of ADDITION_SHEET_FIELDS) {
      if (Object.hasOwn(item, 'sheet') && Object.hasOwn(item.sheet, field)) block.push(`${lead}    ${field}: ${item.sheet[field]}`);
    }
    block.push(`${lead}  litellm_params:`, `${lead}    model: ${prefix}${id}`);
    // The client under LiteLLM retries twice by itself unless the entry says "max_retries: 0", which check_compose_template.py requires of an "openai/" entry; "nvidia_nim/" and "zai/" also list it in "allowed_openai_params", a workaround for LiteLLM dropping it for them.
    if (['openai/', 'nvidia_nim/', 'zai/'].includes(prefix)) block.push(`${lead}    max_retries: 0`);
    if (['nvidia_nim/', 'zai/'].includes(prefix)) block.push(`${lead}    allowed_openai_params: ["max_retries"]`);
    if (envBase !== undefined) block.push(`${lead}    api_base: "${envBase}"`);
    else if (apiBase !== undefined) block.push(`${lead}    api_base: "${apiBase}"`);
    if (spec.keyless) {
      block.push(`${lead}    api_key: "${key}"`);
      if (spec.blanksAuthorization) block.push(`${lead}    extra_headers:`, `${lead}      Authorization: ""`);
    } else block.push(`${lead}    litellm_credential_name: "${credential}"`);
    for (const field of ADDITION_LIMIT_FIELDS) {
      if (Object.hasOwn(item, 'limits') && Object.hasOwn(item.limits, field)) block.push(`${lead}    ${field}: ${item.limits[field]}`);
    }
    after.set(anchor.last, (after.get(anchor.last) ?? []).concat([block]));
    if (Object.hasOwn(item, 'specialised')) named.push({ provider, name, specialised: item.specialised, kept: Object.hasOwn(item, 'verified') ? item.verified.on : null });
    else if (!anchor.commented && !Object.hasOwn(item, 'uncallable') && !Object.hasOwn(item, 'paid')) {
      const refusal = slotRefusal(provider, hasUsage ? item.usage : 'chat');
      if (refusal !== null) return { problem: refusal };
      const router = slotRouter(provider, hasUsage ? item.usage : 'chat');
      if (router !== null) {
        slots.set(router, (slots.get(router) ?? []).concat(slotLines(provider, router, name)));
        if (ADDITION_SLOT_CONDITIONS[provider] !== null && cascadeTail(lines, router) !== null) terms.set(router, (terms.get(router) ?? []).concat([[ADDITION_SLOT_CONDITIONS[provider].slice('has.'.length), name]]));
        const windowless = ADDITION_TABLE_ROUTERS.includes(router) && !(Object.hasOwn(item, 'sheet') && Object.hasOwn(item.sheet, 'max_input_tokens'));
        slotted.push({ provider, router, name, windowless, unmeasured: Object.hasOwn(item, 'unmeasured'), verified: Object.hasOwn(item, 'verified') });
      }
    }
  }
  const headed = additionHeadExtension(baseText, terms);
  if (headed.problem !== undefined) return { problem: headed.problem };
  const rowLines = headed.text.split('\n');
  const slotsBefore = new Map();
  for (const [router, written] of slots) {
    const tail = cascadeTail(lines, router);
    if (tail === -1) return { problem: `the cascade of ${ADDITION_ROUTERS[router].name} has an else branch, where a slot cannot be written` };
    if (tail !== null) slotsBefore.set(tail, written);
  }
  // "notes" holds the index of each comment this wrote, the line after the blank one a
  // block opens with: only the builder knows them, since a base line can read the same.
  const out = [];
  const notes = [];
  lines.forEach((line, index) => {
    if (index > 0) out.push(...(slotsBefore.get(index) ?? []));
    if (!deleted.has(index)) out.push(rowLines[index]);
    for (const block of after.get(index) ?? []) {
      notes.push(out.length + 1);
      out.push(...block);
    }
  });
  out.push(...(slotsBefore.get(lines.length) ?? []));
  return { text: out.join('\n'), notes, slotted: slotted.filter((each) => cascadeTail(lines, each.router) !== null), named };
};
// What a pull request of additions writes beside the template, from its slots and its specialised items alone: a row at
// the end of the table of each text router in docs/ROUTING.md, and a row of LITELLM_WINDOW_UNPUBLISHED in
// check_compose_template.py for a member of a text cascade whose catalogue states no window; for a specialised entry,
// which no router reaches, a row at the end of the section of the entries called by name and one of
// LITELLM_CALLED_BY_NAME. No date, so that a branch kept for its template's days is kept whole. Returns { routing, compose }
// or { problem }.
const tableCells = (line) => line.trim().replace(/^\|+|\|+$/g, '').split('|').map((cell) => cell.trim());
// The rows "rows" ({ column: cell }, a column not named saying "à compléter") at the end of the table under "heading",
// ranked after its last rank: { at, written } or { problem }.
const tableRows = (lines, heading, rows) => {
  const start = lines.findIndex((line) => line.trimEnd() === heading);
  if (start < 0) return { problem: `docs/ROUTING.md has no section headed ${heading}` };
  let header = -1;
  for (let index = start + 1; index < lines.length; index++) {
    if (lines[index].startsWith('|') || lines[index].startsWith('#')) { header = index; break; }
  }
  if (header < 0 || !lines[header].startsWith('|')) return { problem: `the section ${heading} of docs/ROUTING.md has no table` };
  let end = header;
  while (end < lines.length && lines[end].startsWith('|')) end += 1;
  const columns = tableCells(lines[header]);
  if (!['Rang', 'Entrée', 'Niveau'].every((column) => columns.includes(column))) return { problem: `the table of ${heading} in docs/ROUTING.md has no column Rang, Entrée or Niveau` };
  let rank = 1;
  if (end - header > 2) {
    const last = tableCells(lines[end - 1])[0];
    rank = /^[0-9]{1,4}$/.test(last) ? Number(last) + 1 : null;
  }
  const written = [];
  for (const row of rows) {
    const cells = { ...row, Rang: rank === null ? '—' : String(rank) };
    written.push(`| ${columns.map((column) => (Object.hasOwn(cells, column) ? cells[column] : ADDITION_NOT_KNOWN)).join(' | ')} |`);
    rank = rank === null ? null : rank + 1;
  }
  return { at: end - 1, written };
};
// The rows "rows" at the end of the table of check_compose_template.py that "opening" opens, closed by the first bare "}":
// { text } or { problem }.
const tableLines = (text, opening, rows) => {
  if (rows.length === 0) return { text };
  const lines = text.split('\n');
  const open = lines.indexOf(opening);
  const close = open < 0 ? -1 : lines.indexOf('}', open + 1);
  if (close < 0) return { problem: `check_compose_template.py has no table ${opening} closed by a line }` };
  return { text: lines.slice(0, close).concat(rows, lines.slice(close)).join('\n') };
};
const additionCompanions = (routingText, composeText, slotted, kind, named) => {
  if (typeof routingText !== 'string' || typeof composeText !== 'string') return { problem: 'docs/ROUTING.md or check_compose_template.py is no text' };
  if (!Array.isArray(slotted) || !Array.isArray(named)) return { problem: 'the slots or the specialised entries are no list' };
  const lines = routingText.split('\n');
  const rowsAfter = new Map();
  const tables = [];
  for (const router of ADDITION_TABLE_ROUTERS) {
    const members = slotted.filter((each) => each.router === router);
    if (members.length === 0) continue;
    tables.push([`### \`${ADDITION_ROUTERS[router].name}\``, members.map(({ provider, name, unmeasured, verified }) => {
      const cells = { Entrée: `\`${name}\``, Fournisseur: ADDITION_PROVIDERS[provider].cell, Niveau: ADDITION_LEVEL, Raison: ADDITION_REASON };
      if (kind === 'ready') {
        Object.assign(cells, ADDITION_READY_CELLS);
        if (verified) cells.Facturation = ADDITION_VERIFIED_BILLING;
        if (unmeasured) Object.assign(cells, { Indice: ADDITION_UNMEASURED, Délai: ADDITION_UNMEASURED, Raison: ADDITION_UNMEASURED_REASON });
      }
      return cells;
    })]);
  }
  if (named.length > 0) {
    tables.push(['### Entrées appelées par leur nom', named.map(({ provider, name, specialised, kept }) => (kept === null ? {
      Entrée: `\`${name}\``, Fournisseur: ADDITION_PROVIDERS[provider].cell, Niveau: ADDITION_LEVEL, Indice: '—', Délai: '—',
      Raison: `${ADDITION_SPECIALISED[specialised].fr}, ${ADDITION_SPECIALISED_REASON}`,
    } : {
      Entrée: `\`${name}\``, Fournisseur: ADDITION_PROVIDERS[provider].cell, Facturation: ADDITION_VERIFIED_BILLING,
      Niveau: ADDITION_READY_CELLS.Niveau, Indice: '—', Délai: '—',
      Raison: `${ADDITION_SPECIALISED[specialised].fr}, ${ADDITION_SPECIALISED_VERIFIED_REASON(kept)}`,
    }))]);
  }
  for (const [heading, rows] of tables) {
    const placed = tableRows(lines, heading, rows);
    if (placed.problem !== undefined) return { problem: placed.problem };
    rowsAfter.set(placed.at, placed.written);
  }
  const routing = [];
  lines.forEach((line, index) => routing.push(line, ...(rowsAfter.get(index) ?? [])));
  const windows = tableLines(composeText, 'LITELLM_WINDOW_UNPUBLISHED = {', slotted.filter((each) => each.windowless).map(({ provider, name }) => `    "${name}": "the catalogue of ${ADDITION_PROVIDERS[provider].label}, read by the drift run that proposed it, states no window: to be read on the provider's page",`));
  if (windows.problem !== undefined) return { problem: windows.problem };
  const declared = tableLines(windows.text, 'LITELLM_CALLED_BY_NAME = {', named.map(({ name, specialised, kept }) => `    "${name}": "${ADDITION_SPECIALISED[specialised].en}, ${kept === null ? ADDITION_NAMED_REASON : ADDITION_NAMED_VERIFIED_REASON(kept)}",`));
  if (declared.problem !== undefined) return { problem: declared.problem };
  return { routing: routing.join('\n'), compose: declared.text };
};
// What "proposals.json" says of one kind: { complete, items } once its shape is checked,
// or { problem }. The items themselves are judged by additionsTemplate.
const additionPart = (proposals, kind) => {
  if (proposals === null || typeof proposals !== 'object' || Array.isArray(proposals)) return { problem: 'the proposals are not an object' };
  if (typeof proposals.date !== 'string' || !ADDITION_DATE.test(proposals.date)) return { problem: 'the proposals carry no date' };
  const part = Object.hasOwn(proposals, kind) ? proposals[kind] : null;
  if (part === null || typeof part !== 'object' || typeof part.complete !== 'boolean' || !Array.isArray(part.items)) return { problem: `the proposals hold no "${kind}" part of the expected shape` };
  return { complete: part.complete, items: part.items };
};
// END additions builder

// A checkbox a person ticked in a body stays ticked when the body is written again with
// the same line.
const keepTicks = (body, previous) => {
  const ticked = new Set((previous ?? '').replace(/\r\n/g, '\n').split('\n')
    .filter((line) => /^\s*- \[[xX]\] /.test(line)).map((line) => line.replace(/^(\s*- )\[[xX]\]/, '$1[ ]')));
  return body.split('\n').map((line) => (ticked.has(line) ? line.replace(/^(\s*- )\[ \]/, '$1[x]') : line)).join('\n');
};

// The open pull request of a branch, if any.
const openPullRequest = async (branch) => (await github.rest.pulls.list({
  owner, repo, state: 'open', head: `${owner}:${branch}`, base: baseBranch, per_page: 10,
})).data[0];

// The branch is the workflow's own, but a person may have added a commit to it. Returns
// its head (or null) and, when there is one, the first commit the workflow did not make,
// or a sentence saying it holds more commits than this reads. A merge commit is not a
// person's work (the "Update branch" button adds one): the next run rebuilds the branch
// from main without it.
const branchState = async (branch) => {
  let head = null;
  try {
    head = (await github.rest.git.getRef({ owner, repo, ref: `heads/${branch}` })).data.object.sha;
  } catch (error) {
    if (error.status !== 404) throw error;
  }
  if (!head) return { head, foreign: null };
  const { data: comparison } = await github.rest.repos.compareCommitsWithBasehead({
    owner, repo, basehead: `${baseBranch}...${head}`, per_page: 100,
  });
  const foreign = comparison.commits.filter((commit) =>
    commit.commit.author?.name !== bot.name && commit.parents.length < 2);
  const unseen = comparison.total_commits - comparison.commits.length;
  if (foreign.length > 0) return { head, foreign: `a commit the workflow did not make, ${foreign[0].sha}` };
  if (unseen > 0) return { head, foreign: 'more commits than this step reads' };
  return { head, foreign: null };
};

// Why the commit the other job worked on may not be built on, or null: the branch is main
// plus one commit and nothing else.
const baseProblem = async () => {
  if (!/^[0-9a-f]{40}$/.test(base)) return `the drift check reported "${base}" as the commit it worked on, which is no commit`;
  const { data: ancestry } = await github.rest.repos.compareCommitsWithBasehead({
    owner, repo, basehead: `${base}...${baseBranch}`, per_page: 1,
  });
  if (!['ahead', 'identical'].includes(ancestry.status)) return `${base} is not on ${baseBranch} (${ancestry.status}): the commit was made on a commit this branch must not be built on`;
  return null;
};

// A file on a commit, the template by default, as text, or null when it is not a file this step can read.
const templateAt = async (ref, path = template) => {
  const { data: original } = await github.rest.repos.getContent({ owner, repo, path, ref });
  if (original.type !== 'file' || original.encoding !== 'base64') return null;
  return Buffer.from(original.content, 'base64').toString('utf8');
};

// The comment above a proposed entry carries the day it was proposed. A branch whose
// template differs from the new build only by those days, on the lines the build wrote
// them on, is kept as it is: a run with nothing new then pushes nothing and starts no
// check, and each entry keeps the day it was first proposed. The lines are the builder's
// own account, not the ones the base lacks: the comment does not name its model, so an
// entry merged from an earlier proposal of the same day and source holds the same line.
const undated = (line) => line.replace(/^(  # (?:Proposed|Not routed to: proposed) by the drift run on )[0-9]{4}-[0-9]{2}-[0-9]{2}/, '$1');
const onlyDaysDiffer = (kept, built) => {
  const keptLines = kept.split('\n');
  const builtLines = built.text.split('\n');
  const notes = new Set(built.notes);
  return keptLines.length === builtLines.length && keptLines.every((line, index) => line === builtLines[index] ||
    (notes.has(index) && undated(line) === undated(builtLines[index])));
};

// Writes "files", the template and the catalogue generated from it, as [path, content]
// pairs, in one commit on "base", and points the branch at it unless it already holds that
// tree. Returns the branch's new tip, or null when the branch moved while this ran, which
// is left alone.
const pushCommit = async (branch, head, files, message) => {
  const { data: baseCommit } = await github.rest.git.getCommit({ owner, repo, commit_sha: base });
  // A path keeps the mode it has on "base", so that an executable script stays one; a new path is a plain file.
  const { data: baseTree } = await github.rest.git.getTree({
    owner, repo, tree_sha: baseCommit.tree.sha, recursive: 'true',
  });
  const modes = new Map(baseTree.tree.map((item) => [item.path, item.mode]));
  const entries = [];
  for (const [path, content] of files) {
    const { data: blob } = await github.rest.git.createBlob({
      owner, repo, content: Buffer.from(content).toString('base64'), encoding: 'base64',
    });
    entries.push({ path, mode: modes.get(path) ?? '100644', type: 'blob', sha: blob.sha });
  }
  const { data: tree } = await github.rest.git.createTree({
    owner, repo, base_tree: baseCommit.tree.sha, tree: entries,
  });
  const current = head ? (await github.rest.git.getCommit({ owner, repo, commit_sha: head })).data : null;
  if (current && current.tree.sha === tree.sha) {
    core.notice(`${branch} already holds this commit's content.`);
    return head;
  }
  const stamp = { ...bot, date: new Date().toISOString() };
  const { data: commit } = await github.rest.git.createCommit({
    owner, repo, message, tree: tree.sha, parents: [base], author: stamp, committer: stamp,
  });
  if (head) {
    // The API has no compare-and-swap, so look again just before: a person who pushed
    // since the check above is not overwritten either.
    const { data: now } = await github.rest.git.getRef({ owner, repo, ref: `heads/${branch}` });
    if (now.object.sha !== head) {
      core.warning(`${branch} moved while this run was working (${head} to ${now.object.sha}): neither the branch nor the pull request is touched.`);
      return null;
    }
    try {
      await github.rest.git.updateRef({ owner, repo, ref: `heads/${branch}`, sha: commit.sha, force: true });
    } catch (error) {
      if (error.status === 403) {
        throw new Error(`${branch} could not be moved onto ${base} (${error.message}): GitHub refuses it when a workflow file changed on main since the branch was last written, to a token without the Workflows permission. Give the App the repository permission Workflows, read and write, and accept it on its installation.`);
      }
      throw error;
    }
  } else {
    await github.rest.git.createRef({ owner, repo, ref: `refs/heads/${branch}`, sha: commit.sha });
  }
  core.notice(`${branch} now holds ${commit.sha}.`);
  return commit.sha;
};

// Opens the pull request of "branch", or brings the title and the body of the open one
// up to date. Returns it, or null when GitHub refused to open it, which fails the step.
const openOrUpdate = async ({ branch, title, body, existing, draft }) => {
  try {
    if (existing) {
      if (existing.title !== title || !same(existing.body, body)) {
        await github.rest.pulls.update({ owner, repo, pull_number: existing.number, title, body });
      }
      core.notice(`Pull request #${existing.number} is up to date.`);
      return existing;
    }
    let created;
    try {
      ({ data: created } = await github.rest.pulls.create({ owner, repo, title, head: branch, base: baseBranch, body, draft }));
    } catch (error) {
      // Where GitHub refuses a draft pull request, as on a private repository of its
      // free plan, the body says to wait, and the run says why it is not a draft.
      if (!draft || error.status !== 422 || !/draft/i.test(error.message)) throw error;
      core.warning(`GitHub refused a draft pull request (${error.message}): ${branch} is opened ready for review, and its body alone says to wait.`);
      ({ data: created } = await github.rest.pulls.create({ owner, repo, title, head: branch, base: baseBranch, body, draft: false }));
    }
    core.notice(`Opened pull request #${created.number}.`);
    return created;
  } catch (error) {
    if (error.status === 403 && /not permitted to create or approve pull requests/i.test(error.message)) {
      core.setFailed(`GitHub refused to open the pull request: the repository setting "Allow GitHub Actions to create and approve pull requests" is off. Turn it on at https://github.com/${owner}/${repo}/settings/actions (under "Workflow permissions"; if the box is greyed out, the same setting at the organisation level), then run this workflow again. The commit is already on the branch ${branch}.`);
      return null;
    }
    throw error;
  }
};

// The checks of this commit, where GitHub starts none: asked for whichever of them has no
// run on it yet, whatever this run did or did not do before, so that a run that failed
// half way is repaired by the next one. With the App's token GitHub starts them itself,
// and a dispatch would only double them.
const dispatchChecks = async (branch, tip, number) => {
  const problems = [];
  for (const workflow of process.env.NATIVE_CHECKS === 'true' ? [] : workflows) {
    try {
      const { data: runs } = await github.rest.actions.listWorkflowRuns({
        owner, repo, workflow_id: workflow, head_sha: tip, per_page: 1,
      });
      if (runs.total_count > 0) {
        console.log(`${workflow} has already run on ${tip}.`);
        continue;
      }
      await github.rest.actions.createWorkflowDispatch({ owner, repo, workflow_id: workflow, ref: branch });
      core.notice(`${workflow} dispatched on ${branch}.`);
    } catch (error) {
      problems.push(workflow);
      core.error(`${workflow} could not be dispatched on ${branch}: ${error.message}`);
    }
  }
  if (problems.length > 0) {
    core.setFailed(`The pull request #${number} is open, but ${problems.join(' and ')} could not be dispatched: see the errors above. The next run tries again.`);
  }
};

// Writes the commit, opens or updates the pull request, hands its number to the step that
// assigns it and asks for its checks.
const publish = async (branch, head, files, message, request) => {
  const tip = await pushCommit(branch, head, files, message);
  if (!tip) return null;
  const pr = await openOrUpdate({ branch, ...request });
  if (!pr) return null;
  numbers.push(pr.number);
  await dispatchChecks(branch, tip, pr.number);
  return pr;
};

// The pull request that deletes what the providers retired, which the gate may merge.
const removals = async () => {
  const branch = process.env.REMOVALS_BRANCH;
  const title = 'Supprimer de la liste LiteLLM les modèles que leur fournisseur a retirés';
  const covered = process.env.COVERED;
  const changed = process.env.CHANGED;
  const undeleted = process.env.UNDELETED;

  // What the other job reports is data, and is checked before anything is done with it.
  if (!['0', '1', '2'].includes(status) || !['complete', 'partial'].includes(covered) ||
      !['true', 'false', 'invalid'].includes(changed) || !/^([0-9]+|unknown)$/.test(undeleted)) {
    core.setFailed(`The drift check reported something this step does not know: status "${status}", coverage "${covered}", changed "${changed}", undeleted "${undeleted}".`);
    return;
  }
  if (changed === 'invalid') {
    core.setFailed('The drift check changed something other than ' + template + '. Nothing is pushed.');
    return;
  }

  const existing = await openPullRequest(branch);
  if (changed === 'false' && !existing) {
    core.notice('Nothing to delete, and no deletion pull request open.');
    return;
  }

  // A person's commit is never overwritten, and the pull request it belongs to is neither
  // updated nor closed: the step fails so that somebody knows, every day, until the
  // branch is deleted.
  const { head, foreign } = await branchState(branch);
  if (foreign) {
    core.setFailed(`${branch} holds ${foreign}, so neither the branch nor its pull request is touched. Delete the branch (merge or close its pull request first if somebody is working on it) and the next run makes it again from ${baseBranch}.`);
    return;
  }

  if (changed === 'false') {
    // 2, or a provider without its key: "nothing to delete" may only be "nothing seen". A
    // retired model the script refused to delete is still retired, and nothing here may
    // call it gone. And a report whose issue step failed is one nobody trusted.
    if (status === '2' || covered !== 'complete' || undeleted !== '0' ||
        process.env.ISSUE_OUTCOME !== 'success') {
      core.notice(`Nothing was deleted in this run, but it did not see every catalogue, or a retired model was left to a person, or its report is not trusted: #${existing.number} is left open.`);
      return;
    }
    await github.rest.issues.createComment({
      owner, repo, issue_number: existing.number,
      body: 'Plus rien à supprimer : le catalogue de chaque fournisseur, lu à la dernière exécution de `.github/workflows/LiteLLM_model_drift.yml`, liste toutes les entrées de `main` (ou ces suppressions ont été faites par ailleurs). Pull request fermée par le workflow.',
    });
    await github.rest.pulls.update({ owner, repo, pull_number: existing.number, state: 'closed' });
    core.notice(`Nothing left to delete: #${existing.number} closed.`);
    return;
  }

  const unbuildable = await baseProblem();
  if (unbuildable) {
    core.setFailed(`The deletions are not pushed: ${unbuildable}.`);
    return;
  }

  // Signed as Dependabot signs its commits: the certificate asks for a Name <address>
  // and the commit adds nothing a person could certify, only deletions and rows of the
  // "head" table, which the pull request lists for a person to read.
  const message = fs.readFileSync(process.env.COMMIT_MESSAGE, 'utf8').trimEnd() +
    `\n\nSigned-off-by: ${bot.name} <${bot.email}>\n`;
  const body = fs.readFileSync(process.env.PR_BODY, 'utf8');
  const content = fs.readFileSync(process.env.TEMPLATE_FILE);
  const catalogText = fs.readFileSync(process.env.CATALOG_FILE, 'utf8');
  const scoresText = fs.readFileSync(process.env.SCORES_FILE, 'utf8');

  // The job that made the template is trusted with deleting lines and with writing the rows
  // of the "head" table again, and nothing else (see "templateProblem" above): the file it
  // handed over must be the template on that commit so changed, or nothing is pushed.
  const { data: original } = await github.rest.repos.getContent({
    owner, repo, path: template, ref: base,
  });
  if (original.type !== 'file' || original.encoding !== 'base64') {
    core.setFailed(`${template} on ${base} is not a file this step can read.`);
    return;
  }
  // The order of the cascades is the rules', written by "generate_cascade_order.py" in the job that made the
  // template, and what is asked here is that nothing but the order moved (see "orderProblem" above): the template
  // is then read, as the rules of the deletion read it, with the cascades and the rows of the "head" table
  // put back as the base writes them.
  const baseTemplate = Buffer.from(original.content, 'base64').toString('utf8');
  const ordered = orderProblem(baseTemplate, content.toString('utf8'), true);
  const problem = ordered.problem || templateProblem(baseTemplate, ordered.rebuilt);
  if (problem) {
    core.setFailed(`The template the other job handed over is not ${template} on ${base} with lines deleted, the cascades written in another order and the rows of its "head" table written again, and nothing is pushed: ${problem}.`);
    return;
  }

  // The catalogue and the figures it shows go with it, so that the pull request never carries a
  // template whose catalogue is stale; "check_auto_merge_gate.py" says what the gate lets
  // through of them.
  const catalogFlaw = catalogProblem(catalogText);
  if (catalogFlaw) {
    core.setFailed(`The catalogue the other job handed over is refused, and nothing is pushed: ${catalogFlaw}.`);
    return;
  }
  const scoresFlaw = scoresProblem(scoresText);
  if (scoresFlaw) {
    core.setFailed(`The figures file the other job handed over is refused, and nothing is pushed: ${scoresFlaw}.`);
    return;
  }

  // The lines of the entries deleted, which the other job took out of the three files that name entries
  // besides the template: pushed only when they are the files on that commit with those taken out and
  // nothing else (see "companionProblem" above).
  const kept = companionNames(content.toString('utf8'));
  const gone = new Set([...companionNames(baseTemplate)].filter((name) => !kept.has(name)));
  const companionFiles = [];
  for (const [path, file] of [[routingDocument, process.env.ROUTING_FILE], [contracts, process.env.CONTRACTS_FILE],
    [composeCheck, process.env.COMPOSE_FILE]]) {
    if (!fs.existsSync(file)) continue;
    const handedText = fs.readFileSync(file, 'utf8');
    const baseText = await templateAt(base, path);
    // The routing document may also have its rows in the order of the cascades, and numbered by it.
    let asked = handedText;
    if (path === routingDocument) {
      const rows = routingOrderProblem(baseText, handedText, true);
      if (rows.problem) {
        core.setFailed(`The ${path} the other job handed over is not the one on ${base} with its rows in another order and without those of the entries deleted, and nothing is pushed: ${rows.problem}.`);
        return;
      }
      asked = rows.rebuilt;
    }
    const flaw = asked === baseText && path === routingDocument ? null : companionProblem(path, baseText, asked, gone, kept);
    if (flaw) {
      core.setFailed(`The ${path} the other job handed over is not the one on ${base} without the lines of the entries deleted, and nothing is pushed: ${flaw}.`);
      return;
    }
    companionFiles.push([path, handedText]);
  }

  await publish(branch, head, [[template, content], [catalog, catalogText], [scores, scoresText], ...companionFiles], message,
    { title, body, existing, draft: false });
};

// The two pull requests that propose additions: the gate merges the ready one under its additions guard,
// and the one to verify is a draft, which nothing but a person merges.
const ADDITION_TITLES = {
  ready: 'Ajouter à la liste LiteLLM les nouveaux modèles prêts, dont le run connaît tout',
  to_verify: "Vérifier, puis ajouter à la liste LiteLLM, les nouveaux modèles auxquels il manque une information",
};
// The decisions the gate job attested, by "provider/id": the ticks of a person it read in the body of the pull request
// to verify, and those it found already written on the branch of the ready one. Anything of another shape is none.
const attestedDecisions = () => {
  let data = null;
  try {
    data = JSON.parse(process.env.DECISIONS ?? '');
  } catch (error) {
    return new Map();
  }
  const found = new Map();
  if (!isPlain(data) || !Array.isArray(data.decisions)) return found;
  for (const each of data.decisions) {
    if (isPlain(each) && ['keep', 'drop'].includes(each.action) && typeof each.provider === 'string' &&
        Object.hasOwn(ADDITION_PROVIDERS, each.provider) && typeof each.id === 'string' && ADDITION_ID.test(each.id) &&
        DECIDERS.includes(each.by) && isDay(each.on)) found.set(`${each.provider}/${each.id}`, each);
  }
  return found;
};
const additions = async (kind) => {
  const spec = kind === 'ready'
    ? { branch: process.env.ADDITIONS_BRANCH, draft: false }
    : { branch: process.env.ADDITIONS_TO_VERIFY_BRANCH, draft: true };
  const folder = process.env.PROPOSALS;
  if (!['0', '1', '2'].includes(status)) {
    core.setFailed(`The drift check reported the status "${status}", which this step does not know: nothing is done for ${spec.branch}.`);
    return;
  }
  let proposals;
  try {
    proposals = JSON.parse(fs.readFileSync(`${folder}/proposals.json`, 'utf8'));
  } catch (error) {
    core.setFailed(`The drift check wrote no proposals this step can read (${error.name}).`);
    return;
  }
  const part = additionPart(proposals, kind);
  if (part.problem) {
    core.setFailed(`The proposals are refused, and nothing is pushed for ${spec.branch}: ${part.problem}.`);
    return;
  }
  // An item that says a person decided it is written only where the gate job said so, of that model, with that
  // choice and on that day: the other job holds the providers' keys next to libraries nobody reviewed, and
  // cannot make a person decide.
  const attested = attestedDecisions();
  for (const item of part.items) {
    const choice = item !== null && typeof item === 'object' ? (Object.hasOwn(item, 'verified') ? 'keep' : Object.hasOwn(item, 'dropped') ? 'drop' : null) : null;
    if (choice === null) continue;
    const said = attested.get(`${item.provider}/${item.id}`);
    const stated = choice === 'keep' ? item.verified : item.dropped;
    if (!said || said.action !== choice || !isPlain(stated) || said.on !== stated.on || said.by !== stated.by) {
      core.setFailed(`The proposals say a person decided ${item.provider}/${item.id}, which the gate job did not attest: nothing is pushed for ${spec.branch}.`);
      return;
    }
  }

  const existing = await openPullRequest(spec.branch);
  if (part.items.length === 0 && !existing) {
    core.notice(`Nothing to propose on ${spec.branch}, and no pull request open.`);
    return;
  }
  // A person's commit means somebody is deciding: while the pull request is open, it is
  // left as it is. Without one, the branch is in the way of the next proposals, and the
  // step fails until it is deleted.
  const { head, foreign } = await branchState(spec.branch);
  if (foreign && existing) {
    core.notice(`${spec.branch} holds ${foreign}: #${existing.number} is left as it is while it is open.`);
    return;
  }
  if (foreign) {
    core.setFailed(`${spec.branch} holds ${foreign}, and no pull request is open for it: delete the branch and the next run proposes again from ${baseBranch}.`);
    return;
  }

  if (part.items.length === 0) {
    // A catalogue not read may hold the models still to propose, and a report whose issue
    // step failed is one nobody trusted.
    if (status === '2' || !part.complete || process.env.ISSUE_OUTCOME !== 'success') {
      core.notice(`Nothing to propose on ${spec.branch} in this run, but it did not read every catalogue it draws on, or its report is not trusted: #${existing.number} is left open.`);
      return;
    }
    await github.rest.issues.createComment({
      owner, repo, issue_number: existing.number,
      body: 'Plus rien à proposer : chaque modèle qu\'elle proposait est maintenant dans `main`, écarté par une ligne `drift-ignore`, décidé par une case cochée (il est alors dans la pull request des modèles prêts), ou n\'est plus au catalogue de son fournisseur, lu à la dernière exécution de `.github/workflows/LiteLLM_model_drift.yml`. Pull request fermée par le workflow.',
    });
    await github.rest.pulls.update({ owner, repo, pull_number: existing.number, state: 'closed' });
    core.notice(`Nothing left to propose: #${existing.number} closed.`);
    return;
  }

  const unbuildable = await baseProblem();
  if (unbuildable) {
    core.setFailed(`Nothing is pushed for ${spec.branch}: ${unbuildable}.`);
    return;
  }
  const baseText = await templateAt(base);
  if (baseText === null) {
    core.setFailed(`${template} on ${base} is not a file this step can read.`);
    return;
  }
  // Built here, from the validated items alone; the script's own build, which it read back,
  // has to be the same text, or the two disagree and nothing is pushed.
  const built = additionsTemplate(baseText, proposals.date, kind, part.items);
  if (built.problem) {
    core.setFailed(`The additions proposed for ${spec.branch} are refused, and nothing is pushed: ${built.problem}.`);
    return;
  }
  let handed;
  let handedCatalog;
  let handedScores;
  let body;
  let message;
  try {
    handed = fs.readFileSync(`${folder}/${kind}_template.j2`, 'utf8');
    handedCatalog = fs.readFileSync(`${folder}/${kind}_catalog.md`, 'utf8');
    handedScores = fs.readFileSync(`${folder}/${kind}_scores.json`, 'utf8');
    body = fs.readFileSync(`${folder}/${kind}_body.md`, 'utf8');
    message = fs.readFileSync(`${folder}/${kind}_commit.txt`, 'utf8');
  } catch (error) {
    core.setFailed(`The drift check proposed additions for ${spec.branch} without the files that go with them (${error.name}).`);
    return;
  }
  if (handed !== built.text) {
    core.setFailed(`The template built here for ${spec.branch} is not the one the drift check built and read back: nothing is pushed.`);
    return;
  }
  // The rows the slots call for, built here too, on the files of the commit the template is built on.
  const companions = additionCompanions(await templateAt(base, routingDocument), await templateAt(base, composeCheck), built.slotted, kind, built.named);
  if (companions.problem) {
    core.setFailed(`The rows the additions of ${spec.branch} call for cannot be written, and nothing is pushed: ${companions.problem}.`);
    return;
  }
  if (body.length > 65000) {
    core.setFailed(`The body proposed for ${spec.branch} is longer than GitHub accepts.`);
    return;
  }
  const catalogFlaw = catalogProblem(handedCatalog);
  if (catalogFlaw) {
    core.setFailed(`The catalogue handed over for ${spec.branch} is refused, and nothing is pushed: ${catalogFlaw}.`);
    return;
  }
  const scoresFlaw = scoresProblem(handedScores);
  if (scoresFlaw) {
    core.setFailed(`The figures file handed over for ${spec.branch} is refused, and nothing is pushed: ${scoresFlaw}.`);
    return;
  }
  // The rules write the order of the cascades and the rows that follow it ("generate_cascade_order.py"), and the job
  // that built the template wrote them beside it, the catalogue being generated from that order: pushed only when
  // each is the file built here with nothing moved but the order (see "orderProblem" above).
  let orderedText = built.text;
  let orderedRouting = companions.routing;
  if (fs.existsSync(`${folder}/${kind}_template_ordered.j2`)) {
    const text = fs.readFileSync(`${folder}/${kind}_template_ordered.j2`, 'utf8');
    const moved = orderProblem(built.text, text, false);
    if (moved.problem || moved.rebuilt !== built.text) {
      core.setFailed(`The template ordered for ${spec.branch} is not the one built here with nothing moved but the order of its cascades, and nothing is pushed: ${moved.problem ?? 'it holds another line'}.`);
      return;
    }
    orderedText = text;
    if (fs.existsSync(`${folder}/${kind}_routing_ordered.md`)) {
      const rows = fs.readFileSync(`${folder}/${kind}_routing_ordered.md`, 'utf8');
      const movedRows = routingOrderProblem(companions.routing, rows, false);
      if (movedRows.problem || movedRows.rebuilt !== companions.routing) {
        core.setFailed(`The routing document ordered for ${spec.branch} is not the one built here with nothing moved but its rows, and nothing is pushed: ${movedRows.problem ?? 'it holds another line'}.`);
        return;
      }
      orderedRouting = rows;
    }
  }
  // Signed as the deletions are: the commit is a proposal a person reads before merging.
  message = message.trimEnd() + `\n\nSigned-off-by: ${bot.name} <${bot.email}>\n`;
  const kept = head ? await templateAt(head) : null;
  const content = kept !== null && onlyDaysDiffer(kept, { text: orderedText, notes: built.notes }) ? kept : orderedText;

  const pr = await publish(spec.branch, head, [[template, content], [catalog, handedCatalog], [scores, handedScores],
    [routingDocument, orderedRouting], [composeCheck, companions.compose]], message, {
    title: ADDITION_TITLES[kind], existing, draft: spec.draft, body: keepTicks(body, existing?.body),
  });
  // One comment per model of the pull request to verify, which a person reacts to.
  if (kind === 'to_verify' && pr) await syncDecisionComments(pr, part.items);
};

// BEGIN decision comments
// The comment a model of the pull request to verify carries, which the maintainer reacts to: a thumbs up keeps the model,
// a thumbs down sets it aside. Built here from a provider and an id the item validation has passed, never from text the
// other job handed over. Its first line is the marker the gate finds it by, and it ends with the signature and the line
// that hides the platform's own footer. A model that is no longer to verify has its comment deleted: what was decided
// lives in the ready pull request's template, and a comment left behind only buries the ones still asking.
// "check_drift_publish_guard.py" plays this code and reads the gate's reading of what it writes; keep the markers.
const DECISION_SIGNATURE = '---\n\n_Generated by [Claude Code](https://claude.ai/code/session_01RFPPZ73Abj4AkXu1wRnrtu) and supervised by @tigerblue77._\n\n<!--\n';
const LINK_KINDS = { lmarena: 'le classement de LMArena', eci: "l'indice de capacités d'Epoch AI", slug: "l'enregistrement d'Artificial Analysis" };
// The comment of a doubtful link, built from an entry, a kind and a name that "linkItems" has passed, never from other text.
const linkComment = (item) =>
  `<!-- LiteLLM-model-drift-decision: link/${item.id} -->\n\n**\`${item.entry}\`** est peut-être **\`${item.name}\`**, d'après ${LINK_KINDS[item.key]} : ` +
  `rapprochement douteux, voir la description de cette issue.\n\n` +
  `👍 sur ce commentaire **écrit le lien** dans \`.github/LiteLLM_router_contracts.yaml\`, dans la pull request des fiches, comme un lien sûr.\n\n` +
  `👎 écrit que **ce n'est pas** ce modèle (une ligne \`not_${item.key}_…\` sous l'entrée), pour que ce rapprochement ne soit plus proposé : l'entrée reste dans la liste et ses cascades.\n\n` +
  `Seule compte la réaction de ${DECIDERS.join(', ')}, posée après la dernière modification de ce commentaire. Les deux ensemble, ou aucune, ne changent rien.\n\n${DECISION_SIGNATURE}`;
const decisionComment = (provider, id, item = null) => provider === 'link' && item
  ? linkComment(item)
  : `<!-- LiteLLM-model-drift-decision: ${provider}/${id} -->\n\n**\`${provider}/${id}\`** : à vérifier, voir le corps de cette pull request.\n\n` +
    `👍 sur ce commentaire **garde** le modèle : l'entrée est écrite telle quelle, active, dans la pull request des modèles prêts, sous un commentaire qui dit qui l'a vérifiée et quand.\n\n` +
    `👎 **l'écarte** : une ligne \`drift-ignore\` prend la place de l'entrée, dans la même pull request.\n\n` +
    `Seule compte la réaction de ${DECIDERS.join(', ')}, posée après la dernière modification de ce commentaire. Les deux ensemble, ou aucune, ne changent rien.\n\n${DECISION_SIGNATURE}`;
// "decided" is the marker comments of models no longer to verify were once rewritten under: they are deleted as well.
const DECISION_MARKER = /^<!-- LiteLLM-model-drift-(decision|decided): ([a-z][a-z0-9]{0,30})\/(\S+) -->\n/;
// Who writes the pull requests: the Actions bot, or the App's bot when one is configured.
const botLogins = () => ['github-actions[bot]'].concat(/^[A-Za-z0-9-]{1,100}$/.test(process.env.APP_SLUG ?? '') && process.env.APP_SLUG ? [`${process.env.APP_SLUG}[bot]`] : []);
const syncDecisionComments = async (pull, items, client = github) => {
  const bots = botLogins();
  const comments = await client.paginate(client.rest.issues.listComments, { owner, repo, issue_number: pull.number, per_page: 100 });
  const ours = comments.filter((comment) => bots.includes(comment.user?.login) && DECISION_MARKER.test(comment.body ?? ''));
  const wanted = new Map(items.map((item) => [`${item.provider}/${item.id}`, item]));
  for (const [full, item] of wanted) {
    const text = decisionComment(item.provider, item.id, item);
    const found = ours.find((comment) => DECISION_MARKER.exec(comment.body)?.slice(2, 4).join('/') === full);
    if (!found) {
      await client.rest.issues.createComment({ owner, repo, issue_number: pull.number, body: text });
    } else if (found.body !== text) {
      await client.rest.issues.updateComment({ owner, repo, comment_id: found.id, body: text });
    }
  }
  for (const comment of ours) {
    const [, , provider, id] = DECISION_MARKER.exec(comment.body);
    if (!wanted.has(`${provider}/${id}`)) await client.rest.issues.deleteComment({ owner, repo, comment_id: comment.id });
  }
};
// The issue of the doubtful links: opened by the first one to put up, its comments kept as the ones of the pull request
// to verify are, and closed once none is left. An issue because the pull request of the sheets merges itself before the
// next run could read a vote on it. Its text is fixed here; the items are those "linkItems" has passed.
const VOTES_BODY = [
  process.env.VOTES_ISSUE_MARKER,
  '',
  "La veille quotidienne de `.github/workflows/LiteLLM_model_drift.yml` cherche un chiffre pour chaque entrée qui n'en a pas, en la rapprochant d'un modèle qu'une source classe (LMArena, l'indice de capacités d'Epoch AI, Artificial Analysis). Un nom qui ne tombe que sur un modèle, au niveau où l'entrée est appelée, est écrit tout seul ; les rapprochements douteux sont mis ici, un commentaire chacun.",
  '',
  "- 👍 sur un commentaire écrit le lien, comme un lien sûr, dans la pull request des fiches de l'exécution suivante.",
  "- 👎 écrit que l'entrée n'est pas ce modèle, pour que ce rapprochement ne soit plus proposé. **L'entrée reste dans la liste et ses cascades** : seul son chiffre attend un autre rapprochement.",
  '- Aucune réaction, ou les deux, ne change rien.',
  '',
  "Un commentaire reste jusqu'à ce que son vote soit sur `main`, ou qu'il ne soit plus douteux, puis il est effacé. L'issue se ferme d'elle-même quand il n'en reste aucun.",
  '',
  DECISION_SIGNATURE,
].join('\n');
const syncVotesIssue = async (items) => {
  const client = getOctokit(process.env.VOTES_TOKEN);
  const issues = await client.paginate(client.rest.issues.listForRepo, { owner, repo, state: 'open', per_page: 100 });
  const issue = issues.filter((each) => !each.pull_request && each.user?.login === 'github-actions[bot]' &&
    each.title === process.env.VOTES_ISSUE_TITLE && (each.body ?? '').startsWith(process.env.VOTES_ISSUE_MARKER))
    .sort((a, b) => a.number - b.number)[0];
  if (items.length === 0) {
    if (!issue) return;
    await syncDecisionComments(issue, [], client);
    await client.rest.issues.update({ owner, repo, issue_number: issue.number, state: 'closed', state_reason: 'completed' });
    core.notice(`No doubtful link is left to decide: #${issue.number} closed.`);
    return;
  }
  let target = issue;
  if (!target) {
    target = (await client.rest.issues.create({ owner, repo, title: process.env.VOTES_ISSUE_TITLE, body: VOTES_BODY, assignees: ['tigerblue77'] })).data;
    core.notice(`The doubtful links are put up for a decision in the new issue #${target.number}.`);
  } else if (target.body !== VOTES_BODY) {
    await client.rest.issues.update({ owner, repo, issue_number: target.number, body: VOTES_BODY });
  }
  await syncDecisionComments(target, items, client);
};
// END decision comments

// The pull request that corrects the sheets, which the gate merges when nothing but the value
// of sheet lines changed. The template it carries is the one the other job wrote, pushed
// only when it is main's with the value of sheet lines written again.
const SHEETS_TITLE = 'Corriger dans la liste LiteLLM les fiches des modèles qui diffèrent du catalogue de leur fournisseur';
// The most links one pull request carries and still merges itself, as the gate holds it.
const SHEETS_MAX_LINKS = 80;
// The doubtful links the other job puts up for a decision, one comment each: an entry, a kind, a name, and the id the
// marker of the comment carries, which must be the entry, the kind and the name squashed. Anything else is refused whole.
const LINK_ITEM_NAME = /^[A-Za-z0-9][A-Za-z0-9 .,:+()\/_-]{0,79}$/;
const linkItems = (list) => {
  if (!Array.isArray(list) || list.length > 40) return null;
  const items = [];
  for (const item of list) {
    if (item === null || typeof item !== 'object' || Object.keys(item).sort().join() !== 'entry,id,key,name') return null;
    const { entry, id, key, name } = item;
    if (typeof entry !== 'string' || typeof id !== 'string' || typeof name !== 'string' || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(entry) ||
        !['lmarena', 'eci', 'slug'].includes(key) || !LINK_ITEM_NAME.test(name) ||
        id !== `${entry}~${key}~${name.toLowerCase().replace(/[^a-z0-9]/g, '').slice(0, 80)}`) return null;
    items.push({ provider: 'link', id, entry, key, name });
  }
  return items;
};
const sheetCorrections = async () => {
  const sheetBranch = process.env.SHEETS_BRANCH;
  const folder = process.env.SHEETS;
  const known = ['0', '1', '2'].includes(status);
  if (!known) {
    core.setFailed(`The drift check reported the status "${status}", which this step does not know: nothing is done for ${sheetBranch}.`);
    return;
  }
  let sheets;
  try {
    sheets = JSON.parse(fs.readFileSync(`${folder}/sheets.json`, 'utf8'));
  } catch (error) {
    core.setFailed(`The drift check wrote no sheets this step can read (${error.name}).`);
    return;
  }
  const whole = (value) => Number.isInteger(value) && value >= 0 && value <= 100000;
  if (sheets === null || typeof sheets !== 'object' || Array.isArray(sheets) || typeof sheets.date !== 'string' ||
      !ADDITION_DATE.test(sheets.date) || typeof sheets.complete !== 'boolean' || !whole(sheets.changes) || !whole(sheets.left) ||
      !whole(sheets.links) || typeof sheets.relinked !== 'boolean' || linkItems(sheets.decisions) === null) {
    core.setFailed(`The sheet corrections are refused, and nothing is pushed for ${sheetBranch}: they are not of the expected shape.`);
    return;
  }
  // The doubtful links are kept whether or not a pull request is: a run that did not read every source of a match leaves
  // the issue as it is, since a match it did not see may still be doubtful. A failure there fails the step and keeps
  // nothing of the sheets from being pushed.
  if (sheets.relinked) {
    try {
      await syncVotesIssue(linkItems(sheets.decisions));
    } catch (error) {
      core.setFailed(`the issue of the doubtful links: ${error.message}`);
    }
  }

  const existing = await openPullRequest(sheetBranch);
  const nothing = sheets.changes === 0 && sheets.links === 0;
  if (nothing && !existing) {
    core.notice(`No sheet to correct and no entry to link, and no pull request open on ${sheetBranch}.`);
    return;
  }
  // A person's commit means somebody is deciding, as on the additions' branches.
  const { head, foreign } = await branchState(sheetBranch);
  if (existing && foreign) {
    core.notice(`${sheetBranch} holds ${foreign}: #${existing.number} is left as it is while it is open.`);
    return;
  }
  if (foreign) {
    core.setFailed(`${sheetBranch} holds ${foreign}, and no pull request is open for it: delete the branch and the next run proposes again from ${baseBranch}.`);
    return;
  }

  if (nothing) {
    // A catalogue not read says nothing of its sheets, a difference left to a person is still
    // there, and a report whose issue step failed is one nobody trusted.
    if (status === '2' || !sheets.complete || sheets.left !== 0 || process.env.ISSUE_OUTCOME !== 'success') {
      core.notice(`No sheet was rewritten in this run, but it did not read every catalogue it draws on, or a difference was left to a person, or its report is not trusted: #${existing.number} is left open.`);
      return;
    }
    await github.rest.issues.createComment({
      owner, repo, issue_number: existing.number,
      body: 'Plus aucun écart : les fiches des entrées de `main` disent ce que le catalogue de leur fournisseur publie, lu à la dernière exécution de `.github/workflows/LiteLLM_model_drift.yml` (ou ces corrections ont été faites par ailleurs). Pull request fermée par le workflow.',
    });
    await github.rest.pulls.update({ owner, repo, pull_number: existing.number, state: 'closed' });
    core.notice(`No sheet left to correct: #${existing.number} closed.`);
    return;
  }

  const unbuildable = await baseProblem();
  if (unbuildable) {
    core.setFailed(`Nothing is pushed for ${sheetBranch}: ${unbuildable}.`);
    return;
  }
  const baseText = await templateAt(base);
  if (baseText === null) {
    core.setFailed(`${template} on ${base} is not a file this step can read.`);
    return;
  }
  let content;
  let sheetCatalog;
  let sheetScores;
  let sheetContracts = null;
  let body;
  let message;
  try {
    if (sheets.links > 0) sheetContracts = fs.readFileSync(`${folder}/sheets_contracts.yaml`, 'utf8');
    content = fs.readFileSync(`${folder}/sheets_template.j2`, 'utf8');
    sheetCatalog = fs.readFileSync(`${folder}/sheets_catalog.md`, 'utf8');
    sheetScores = fs.readFileSync(`${folder}/sheets_scores.json`, 'utf8');
    body = fs.readFileSync(`${folder}/sheets_body.md`, 'utf8');
    message = fs.readFileSync(`${folder}/sheets_commit.txt`, 'utf8');
  } catch (error) {
    core.setFailed(`The drift check proposed sheet corrections for ${sheetBranch} without the files that go with them (${error.name}).`);
    return;
  }
  const problem = sheetProblem(baseText, content);
  if (problem) {
    core.setFailed(`The template the other job handed over is not ${template} on ${base} with the value of sheet lines written again, and nothing is pushed for ${sheetBranch}: ${problem}.`);
    return;
  }
  if (body.length > 65000) {
    core.setFailed(`The body proposed for ${sheetBranch} is longer than GitHub accepts.`);
    return;
  }
  // The catalogue and the figures go with the template, bounded as for every other pull request:
  // the sheet guard above reads the template alone, which is all the gate holds to sheet values.
  const sheetCatalogFlaw = catalogProblem(sheetCatalog);
  if (sheetCatalogFlaw) {
    core.setFailed(`The catalogue handed over for ${sheetBranch} is refused, and nothing is pushed: ${sheetCatalogFlaw}.`);
    return;
  }
  const sheetScoresFlaw = scoresProblem(sheetScores);
  if (sheetScoresFlaw) {
    core.setFailed(`The figures file handed over for ${sheetBranch} is refused, and nothing is pushed: ${sheetScoresFlaw}.`);
    return;
  }
  // The rules' order, written beside the template by the job that made it, is pushed in its place when it is that
  // template with nothing moved but the order of the cascades (see "orderProblem" above), and the routing
  // document with it when it is the one on main with nothing moved but its rows.
  const pushed = [[template, content], [catalog, sheetCatalog], [scores, sheetScores]];
  // The links the relinking found go into the router contracts, which the job that made them handed over whole: pushed
  // only when it is main's file with nothing but links written in (see "linksProblem" above).
  if (sheetContracts !== null) {
    const contractsBase = await templateAt(base, contracts);
    const written = contractsBase === null ? { problem: 'the contracts on main cannot be read' }
      : linksProblem(contractsBase, sheetContracts, companionNames(content), SHEETS_MAX_LINKS);
    if (written.problem) {
      core.setFailed(`The router contracts handed over for ${sheetBranch} are not main's with nothing but links written in, and nothing is pushed: ${written.problem}.`);
      return;
    }
    pushed.push([contracts, sheetContracts]);
  }
  if (fs.existsSync(`${folder}/sheets_template_ordered.j2`)) {
    const text = fs.readFileSync(`${folder}/sheets_template_ordered.j2`, 'utf8');
    const moved = orderProblem(baseText, text, false);
    if (moved.problem || moved.rebuilt !== content) {
      core.setFailed(`The template ordered for ${sheetBranch} is not the sheet corrections with nothing moved but the order of its cascades, and nothing is pushed: ${moved.problem ?? 'it holds another line'}.`);
      return;
    }
    pushed[0] = [template, text];
    if (fs.existsSync(`${folder}/sheets_routing_ordered.md`)) {
      const rows = fs.readFileSync(`${folder}/sheets_routing_ordered.md`, 'utf8');
      const routingBase = await templateAt(base, routingDocument);
      const movedRows = routingOrderProblem(routingBase, rows, false);
      if (movedRows.problem || movedRows.rebuilt !== routingBase) {
        core.setFailed(`The routing document ordered for ${sheetBranch} is not the one on ${base} with nothing moved but its rows, and nothing is pushed: ${movedRows.problem ?? 'it holds another line'}.`);
        return;
      }
      if (rows !== routingBase) pushed.push([routingDocument, rows]);
    }
  }
  // Signed as the other commits are: it is a proposal a person reads before merging.
  message = message.trimEnd() + `\n\nSigned-off-by: ${bot.name} <${bot.email}>\n`;
  await publish(sheetBranch, head, pushed, message, { title: SHEETS_TITLE, existing, draft: false, body });
};

for (const [what, handle] of [
  ['the deletion pull request', removals],
  ['the pull request of ready additions', () => additions('ready')],
  ['the pull request of additions to verify', () => additions('to_verify')],
  ['the pull request of sheet corrections', sheetCorrections],
]) {
  try {
    await handle();
  } catch (error) {
    core.setFailed(`${what}: ${error.message}`);
  }
}
core.setOutput('numbers', numbers.join(' '));
};
