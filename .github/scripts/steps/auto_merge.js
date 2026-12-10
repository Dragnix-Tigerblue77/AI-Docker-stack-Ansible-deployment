// SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
// SPDX-License-Identifier: AGPL-3.0-only
//
// The script of the step "Merge the pull request if every required check passed on its head" of
// "dependabot-auto-merge.yml".
// The workflow checks this directory out and its step loads this file and runs the function it exports. The body
// is not indented under the function: its multi-line strings would carry the indentation into the texts they write.
module.exports = async ({ github, context, core, getOctokit }) => {
const { owner, repo } = context.repo;
const headSha = process.env.HEAD_SHA;

// The question this answers: is every line the patch deletes part of a whole model entry, a
// cascade slot of one of those entries, a comment or a blank line? Anything else -- a setting,
// the "model:" of an entry that stays, an "api_base" -- is not a model, whatever else the patch
// is, and a person reads it. The entries of a keyless gateway hold two lines more, the header that
// blanks Authorization, which are part of the entry only written as the template writes them. Every entry also holds the two lines of its
// groups, "LLM" for a text model and the one that says what its provider does with the data, and "Code-Agent" after
// them for a member of the agent's cascade: one in another type group, or in an order the template does not write,
// has other lines and is a person's. A
// diff may put one deletion a few identical lines higher or lower
// than another would: the question is asked of the file that results, so any placement that is
// a whole deletion counts.
// A patch, as GitHub writes one, of "afterText" against "beforeText", where the second is the first with lines taken
// out and nothing else: every line of the first is a context line or a deleted one, and the lines of the second
// are matched in order. Null when the second holds a line the first does not, or holds the lines in another order,
// that is, when a line is added.
function deletionPatch(beforeText, afterText) {
  const before = beforeText.split('\n');
  const rows = ['@@ -1,' + before.length + ' +1 @@'];
  const after = afterText.split('\n');
  let at = 0;
  for (const line of before) {
    if (at < after.length && after[at] === line) {
      rows.push(' ' + line);
      at += 1;
    } else {
      rows.push('-' + line);
    }
  }
  return at === after.length ? rows.join('\n') : null;
}

function removalsPatchProblem(patch) {
  const BLANK = /^\s*$/;
  const COMMENT = /^\s*#/;
  const HEADER = /^ {2}- model_name:\s*(\S.*?)\s*$/;
  const BODY = /^( {4}model_info:| {6}access_groups:\s*\["LLM", "(?:Private-Data|Public-Data-Only)"(?:, "Code-Agent")?\]| {4}litellm_params:| {6}(model|api_key|litellm_credential_name|api_base):\s*\S.*?| {6}extra_headers:| {8}Authorization:\s*"")\s*$/;
  const SLOT = /^ {8}- ([A-Za-z0-9_.:/-]+)\s*$/;
  const REACH = 3;
  const cut = (text) => (text.length > 60 ? text.slice(0, 57) + '...' : text);

  // Each hunk is read as the lines it holds of the old file, with the runs of deleted ones marked.
  const hunks = [];
  let hunk = null;
  let after = false;
  const rows = patch.split('\n');
  rows.forEach((row, index) => {
    if (row.startsWith('@@')) { hunk = { old: [], owner: [], runs: [] }; hunks.push(hunk); after = false; return; }
    if (!hunk || row.startsWith('\\') || (row === '' && index === rows.length - 1)) return;
    const tag = row.charAt(0);
    if (tag === '+') hunk.added = true;
    hunk.old.push(row.slice(1));
    if (tag === '-') {
      if (!after) hunk.runs.push({ start: hunk.old.length - 1, length: 0 });
      hunk.runs[hunk.runs.length - 1].length += 1;
      hunk.owner.push(hunk.runs.length - 1);
      after = true;
    } else {
      hunk.owner.push(-1);
      after = false;
    }
  });
  if (hunks.some((each) => each.added)) return 'a line is added';
  if (hunks.length === 0) return 'the patch holds no change';

  const kindOf = (line) => (
    BLANK.test(line) ? 'blank' : COMMENT.test(line) ? 'comment' : HEADER.test(line) ? 'header'
      : BODY.test(line) ? 'body' : SLOT.test(line) ? 'slot' : null);

  // What a run of deleted lines is, if it is something the tool deletes: whole entries, or cascade slots.
  const judge = (lines, next) => {
    const kinds = lines.map(kindOf);
    const odd = kinds.indexOf(null);
    if (odd >= 0) return { problem: `a deleted line is not a model entry, a cascade slot, a comment or a blank line: "${cut(lines[odd].trim())}"` };
    const significant = kinds.filter((kind) => kind !== 'blank' && kind !== 'comment');
    if (significant.length === 0) return { entries: [], slots: [] };
    if (significant[0] === 'slot') {
      if (significant.some((kind) => kind !== 'slot')) return { problem: 'a run of deleted cascade slots is mixed with something else' };
      return { entries: [], slots: lines.filter((line, i) => kinds[i] === 'slot').map((line) => SLOT.exec(line)[1]) };
    }
    if (significant[0] !== 'header') return { problem: 'a run of deleted lines starts inside an entry, not at its first line' };
    if (significant.includes('slot')) return { problem: 'a run of deleted lines mixes entries and cascade slots' };
    if (next !== undefined && /^ {3,}\S/.test(next) && !COMMENT.test(next)) {
      return { problem: `the deleted entry is cut short: "${cut(next.trim())}" is left behind` };
    }
    return { entries: lines.filter((line, i) => kinds[i] === 'header').map((line) => HEADER.exec(line)[1].replace(/^["']|["']$/g, '')), slots: [] };
  };

  const entryNames = new Set();
  const slotNames = [];
  for (const each of hunks) {
    each.runs.forEach((run, id) => {
      if (run.verdict) return;
      // A diff may put the same deletion a few identical lines higher or lower (the "api_key" of the entry
      // above instead of the entry below): the file that results is the same, so any placement that is a
      // whole deletion makes it one.
      const without = (start) => each.old.slice(0, start).concat(each.old.slice(start + run.length)).join('\n');
      const result = without(run.start);
      let first = null;
      for (let shift = 0; shift <= 2 * REACH && !run.verdict; shift++) {
        const move = shift === 0 ? 0 : (shift % 2 === 1 ? 1 : -1) * Math.ceil(shift / 2);
        const start = run.start + move;
        if (start < 0 || start + run.length > each.old.length) continue;
        if (each.owner.slice(start, start + run.length).some((owner) => owner !== -1 && owner !== id)) continue;
        if (move !== 0 && without(start) !== result) continue;
        const verdict = judge(each.old.slice(start, start + run.length), each.old[start + run.length]);
        if (first === null) first = verdict;
        if (!verdict.problem) run.verdict = verdict;
      }
      if (!run.verdict) run.verdict = first;
    });
    for (const run of each.runs) {
      if (run.verdict.problem) return run.verdict.problem;
      run.verdict.entries.forEach((name) => entryNames.add(name));
      slotNames.push(...run.verdict.slots);
    }
  }
  for (const name of slotNames) {
    if (!entryNames.has(name)) return `a cascade slot "${cut(name)}" is deleted but the entry it names is not`;
  }
  return null;
}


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
// BEGIN additions guard
// What the pull request of the ready additions may hand over, read in the whole files, not in the patch: the
// template on the commit it was made on with new entries written in and nothing else changed (no line of the
// base is changed, moved or removed), and, beside it, the lines such an addition writes in the routing document
// and in the compose check. Everything inserted is read line by line against the exact shape the job that writes
// the additions gives it, so that no key name, address, header or group of the entry it follows, nor any other
// line, can be written by what that job handed over: an entry is a whole block copied from the entry it follows,
// an active one under a free-tier note and a commented-out one under a paid note, never a line more than the
// builder writes; a cascade slot names one of those new active entries and stands at the tail of a cascade,
// alone or under a condition the template already uses; a row of the routing document and a row of the compose
// check's table of unpublished windows name one of those slots and say only what the builder says; a new active
// chat entry under the note of a person's decision and with no slot, a specialised model the person kept, may
// have one row at the end of the section of the entries called by name and one at the end of
// LITELLM_CALLED_BY_NAME, each saying only what the builder says of such a model kept on that day. At least
// one entry or one model set aside, and no cap on either. A commented-out entry may also follow an active one
// (a paid model, or one LiteLLM cannot call, under the comment of its own), and a commented-out entry the run
// wrote as uncallable may be re-activated: its blank line, comment and whole block are the only lines of the base
// that may be missing, and the active entry of the same name and model, with its slot, takes their place.
// Returns { problem } or { entries: [{ name, commented, windowless, kept, chat }], slots, removed, delta } (how many
// lines of the base are gone, and by how many lines the file grew; "kept" is the day of the note of a person's
// decision above the entry, or null, and "chat" says that it has no mode).
// The same block stands in no other workflow: only the gate asks it. "check_drift_publish_guard.py" holds its
// tables to the builder's, and "check_auto_merge_gate.py" plays it. Keep the markers.
const ADD_ENTRY = /^  (# )?- model_name: ([^\s#]+)\s*$/;
const ADD_FIELD = /^\s+(model|api_key|litellm_credential_name|api_base|mode):\s*(?:"([^"]*)"|(\S+))\s*$/;
const ADD_NAME = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const ADD_NOTE_START = /^  # (?:(?:Proposed|Not routed to: proposed) by the drift run on |Verified by )/;
const ADD_NOTE_FREE = /^  # Proposed by the drift run on [0-9]{4}-[0-9]{2}-[0-9]{2}: listed free by "[A-Za-z0-9._\/?=-]+" that day\.$/;
const ADD_NOTE_PAID = /^  # Not routed to: proposed by the drift run on [0-9]{4}-[0-9]{2}-[0-9]{2}, paid: (?!.*[{}])[!-~](?:[ -~]{0,998}[!-~])?\.$/;
// A model a person kept by reacting to its comment on the pull request to verify carries this note instead, active
// or commented out like any other; one a person set aside is the one line ADD_ASIDE, after a blank line, where its
// entry would have gone. Neither can carry a brace, which Jinja would read in a comment of the template.
const ADD_NOTE_VERIFIED = /^  # Verified by [!-~]{1,100} on ([0-9]{4}-[0-9]{2}-[0-9]{2}): [a-z][a-z0-9]{0,30}\/(?!.*[{}])[!-~]{1,200}\.$/;
const ADD_ASIDE = /^  # drift-ignore: [a-z][a-z0-9]{0,30}\/(?!.*[{}])[!-~]{1,200} -- set aside by (?:a person|[A-Za-z0-9-]{1,39}) on [0-9]{4}-[0-9]{2}-[0-9]{2}$/;
const ADD_NOTE_UNCALLABLE = /^  # Not routed to: proposed by the drift run on [0-9]{4}-[0-9]{2}-[0-9]{2}, LiteLLM cannot call it: (?!.*[{}])[!-~](?:[ -~]{0,998}[!-~])?\.$/;
const ADD_ID = /^(?!.*(?:::|\/\/))(?:@cf\/|~)?[A-Za-z0-9][A-Za-z0-9._:\/+~-]{0,198}[A-Za-z0-9]$/;
const ADD_MODES = {
  embedding: 'Embeddings', audio_speech: 'TTS', audio_transcription: 'STT', evaluation: 'Decisions', extraction: 'Extraction',
  realtime: 'LLM', image_generation: 'Images', image_edit: 'Image-Edit', video_generation: 'Videos', rerank: 'Rerank', moderation: 'Moderation', ocr: 'OCR',
};
const ADD_LABELS = [
  'OpenRouter', 'Cerebras', 'SambaNova', 'Gemini', 'Groq', 'Mistral', 'DeepSeek', 'Cloudflare', 'Kilo Gateway', 'NVIDIA',
  'OVHcloud', 'Requesty', 'Z AI', 'Cent AI', 'Aion Labs', 'Vercel AI Gateway', 'Anthropic', 'Voyage AI', 'AxForge',
];
// How a row of docs/ROUTING.md shows the provider: its badge alone, then what is not part of the name in
// parentheses, as every other row of the document does.
const ADD_PROVIDER_CELLS = [
  '![OpenRouter][badge-OpenRouter] (:free)',
  '![Cerebras][badge-Cerebras]',
  '![SambaNova][badge-SambaNova]',
  '![Google Gemini][badge-Gemini]',
  '![Groq][badge-Groq]',
  '![Mistral][badge-Mistral]',
  '![DeepSeek][badge-DeepSeek]',
  '![Cloudflare Workers AI][badge-Cloudflare]',
  '![Kilo Gateway][badge-Kilo]',
  '![NVIDIA][badge-NVIDIA]',
  '![OVHcloud AI Endpoints][badge-OVHcloud]',
  '![Requesty][badge-Requesty]',
  '![Z AI][badge-Zai]',
  '![Cent AI][badge-Cent_AI]',
  '![Aion Labs][badge-Aion_Labs]',
  '![Vercel AI Gateway][badge-Vercel_AI_Gateway]',
  '![Anthropic][badge-Anthropic]',
  '![Voyage AI][badge-Voyage_AI]',
  '![AxForge][badge-AxForge]',
];
const ADD_ROW_CELLS = [
  'à compléter', 'non fixé : à compléter', 'proposé par la veille en queue de cascade : chiffres, facturation, niveau et place à compléter par une personne',
  'gratuit, lu par la veille sur la page ou dans l\'API de son fournisseur', 'non fixé : la veille ne règle aucun niveau', 'voir la pull request',
  'proposé par la veille en queue de cascade, chiffres dans la pull request : la place se règle à la main si elle doit changer',
  'non mesuré', 'non mesuré : ni Artificial Analysis ni Epoch AI n\'a de chiffre sûr pour lui, donc en queue des membres gratuits de sa cascade',
  'gratuit, vérifié par une personne : voir le commentaire de l\'entrée',
];
// What the builder writes of a specialised model a person kept, which is called by name: its kind, in English in its
// row of LITELLM_CALLED_BY_NAME and in French in its row of docs/ROUTING.md, then the reason with the day of the
// decision, and the cells of that row.
const ADD_SPECIALISED = {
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
const ADD_SPECIALISED_KEPT_REASON = (day) => `d'après sa fiche ou son identifiant, confirmé par une personne le ${day} : un modèle spécialisé, appelé par son nom et hors des cascades générales`;
const ADD_NAMED_KEPT_REASON = (day) => `by its card or its id, confirmed by a person on ${day}: a specialised model, which the general cascades do not hold`;
const ADD_NAMED_CELLS = {
  Facturation: 'gratuit, vérifié par une personne : voir le commentaire de l\'entrée',
  Niveau: 'non fixé : la veille ne règle aucun niveau',
  Indice: '—',
  Délai: '—',
};
const ADD_NAMED_HEADING = '### Entrées appelées par leur nom';
const ADD_MEMBER = /^ {8}- [^\s#]+$/;
const ADD_IF = /^\{%-?\s*if\b.*%\}$/;
const ADD_ENDIF = /^\{%-?\s*endif\s*-?%\}$/;
const ADD_CASCADE = /^    - Auto-[A-Za-z-]+:\s*$/;
const addBaseEntries = (lines) => {
  const start = lines.indexOf('model_list:');
  if (start < 0) return null;
  let end = lines.findIndex((line, index) => index > start && /^[A-Za-z_][A-Za-z0-9_]*:/.test(line));
  if (end < 0) end = lines.length;
  const entries = [];
  for (let index = start + 1; index < end; index++) {
    const head = ADD_ENTRY.exec(lines[index]);
    if (!head) continue;
    const commented = head[1] !== undefined;
    const entry = { name: head[2], commented, fields: {}, first: index, last: index };
    const body = commented ? /^  # {2,}\S/ : /^ {4,}\S/;
    let at = index + 1;
    while (at < end && body.test(lines[at])) {
      const text = commented ? lines[at].slice(4) : lines[at];
      const field = ADD_FIELD.exec(text);
      if (field && !Object.hasOwn(entry.fields, field[1])) entry.fields[field[1]] = field[2] ?? field[3];
      const header = /^\s+Authorization:\s*"([^"]*)"\s*$/.exec(text);
      if (header && !Object.hasOwn(entry.fields, 'Authorization')) entry.fields.Authorization = header[1];
      const groups = /^\s+access_groups:\s*\[\s*"([^"]+)"\s*,\s*"([^"]+)"/.exec(text);
      if (groups && !Object.hasOwn(entry.fields, 'group')) { entry.fields.group = groups[1]; entry.fields.data = groups[2]; }
      entry.last = at;
      at += 1;
    }
    while (commented && at < end && /^  #( |$)/.test(lines[at])) {
      entry.last = at;
      at += 1;
    }
    entry.uncallable = commented && index >= 2 && lines[index - 2] === '' && ADD_NOTE_UNCALLABLE.test(lines[index - 1]);
    entries.push(entry);
  }
  return entries;
};
const additionsProblem = (baseText, newText) => {
  const fail = (problem) => ({ problem });
  if (typeof baseText !== 'string' || typeof newText !== 'string') return fail('a template is no text');
  if (baseText.includes('\r') || newText.includes('\r')) return fail('a template holds a carriage return');
  const before = baseText.split('\n');
  const after = newText.split('\n');
  const bases = addBaseEntries(before);
  if (!bases) return fail('the base template has no "model_list:" line');
  const endsAt = new Map(bases.map((entry) => [entry.last, entry]));
  // A model and the address it is called at: the providers reached through one OpenAI-compatible prefix share their
  // ids and differ by their address alone.
  const baseModels = new Set(bases.filter((entry) => entry.fields.model).map((entry) => `${entry.fields.model}\u0000${entry.fields.api_base ?? ''}`));
  const words = new Set(baseText.match(/[A-Za-z0-9_.-]+/g) ?? []);
  const conditions = new Set(before.map((line) => /^\{% if (has\.[A-Za-z][A-Za-z0-9_]*) %\}$/.exec(line)).filter(Boolean).map((m) => m[1]));
  const entries = [];
  const slots = [];
  // The commented-out entries the run wrote as uncallable that the head holds an active entry of the same name for:
  // the blocks it may take out, a blank line, a comment and the entry.
  const claimed = new Map();
  for (const old of bases) {
    if (old.uncallable && after.includes(`  - model_name: ${old.name}`)) claimed.set(old.name, old);
  }
  const gone = new Set();
  for (const old of claimed.values()) for (let index = old.first - 2; index <= old.last; index += 1) gone.add(index);
  const reactivated = new Set();
  let asides = 0;
  const isNewName = (name) => ADD_NAME.test(name) && name.length <= 80 && (!words.has(name) || claimed.has(name));

  // One block, from its note: the lines of an entry exactly as the builder writes them, each checked against the
  // entry it follows. Returns { next } or { problem }.
  const block = (at, anchor) => {
    const note = after[at];
    const head = ADD_ENTRY.exec(after[at + 1] ?? '');
    const commented = head[1] !== undefined;
    const name = head[2];
    if (!isNewName(name) || entries.some((each) => each.name === name)) return { problem: `the name ${name.slice(0, 80)} is no new name spelt like the file's` };
    const old = claimed.get(name) ?? null;
    if (old !== null && commented) return { problem: `${name} is the name of an entry this run wrote as uncallable, and is written again commented out` };
    if (anchor.uncallable) return { problem: `${name} follows an entry this run wrote as uncallable` };
    if (!commented && anchor.commented) return { problem: `${name} is active after an entry that is commented out` };
    if (!ADD_NOTE_VERIFIED.test(note) && (commented ? !ADD_NOTE_PAID.test(note) && !ADD_NOTE_UNCALLABLE.test(note) : !ADD_NOTE_FREE.test(note))) return { problem: `the comment above ${name} is not the one the builder writes for ${commented ? 'a paid model or one LiteLLM cannot call' : 'a free model'}` };
    const kept = ADD_NOTE_VERIFIED.exec(note)?.[1] ?? null;
    const lead = commented ? '  # ' : '  ';
    let cursor = at + 2;
    const take = (pattern) => {
      const found = new RegExp(`^${lead}${pattern}$`).exec(after[cursor] ?? '');
      if (found) cursor += 1;
      return found;
    };
    const own = {};
    if (!take(' {2}model_info:')) return { problem: `${name} has no model_info where the builder writes it` };
    const mode = take(' {4}mode: ([a-z_]+)');
    if (mode) own.mode = mode[1];
    const groups = take(' {4}access_groups: \\["([A-Za-z-]+)", "(Private-Data|Public-Data-Only)"\\]');
    if (!groups) return { problem: `${name} has no access_groups of exactly a type group and a data group` };
    const sheet = {};
    for (const [key, shape] of [['max_input_tokens', '[1-9][0-9]{0,11}'], ['max_output_tokens', '[1-9][0-9]{0,11}'], ['supports_vision', '(?:true|false)']]) {
      if (take(` {4}${key}: (${shape})`)) sheet[key] = true;
    }
    if (!take(' {2}litellm_params:')) return { problem: `${name} has no litellm_params where the builder writes them` };
    const model = take(' {4}model: (\\S+)');
    if (!model) return { problem: `${name} has no model line where the builder writes it` };
    const slash = model[1].indexOf('/');
    const prefix = slash > 0 ? model[1].slice(0, slash + 1) : '';
    const id = slash > 0 ? model[1].slice(slash + 1) : '';
    const anchorModel = anchor.fields.model ?? '';
    const anchorPrefix = anchorModel.includes('/') ? anchorModel.slice(0, anchorModel.indexOf('/') + 1) : null;
    if (!prefix || prefix !== anchorPrefix || !ADD_ID.test(id)) return { problem: `the model of ${name} is not an id under the prefix of the entry it follows` };
    if (old !== null && model[1] !== old.fields.model) return { problem: `the model of ${name} is not the one of the entry it re-activates` };
    const retries = take(' {4}max_retries: 0');
    const allowed = take(' {4}allowed_openai_params: \\["max_retries"\\]');
    if (Boolean(retries) !== ['openai/', 'nvidia_nim/', 'zai/'].includes(prefix) || Boolean(allowed) !== ['nvidia_nim/', 'zai/'].includes(prefix)) {
      return { problem: `${name} carries a retry setting the builder does not write for its prefix` };
    }
    const base = take(' {4}api_base: "([^"\\n]+)"');
    if ((base ? base[1] : undefined) !== anchor.fields.api_base) return { problem: `the api_base of ${name} differs from the one of the entry it follows` };
    const address = base ? base[1] : '';
    if ((old === null && baseModels.has(`${model[1]}\u0000${address}`)) || entries.some((each) => each.model === model[1] && each.address === address)) return { problem: `the model of ${name} is already an entry` };
    const key = take(' {4}api_key: "([a-z][a-z0-9-]{0,63})"');
    let credential = null;
    if (key) {
      if (key[1] !== anchor.fields.api_key || anchor.fields.litellm_credential_name !== undefined) return { problem: `the api_key of ${name} differs from the one of the entry it follows` };
      const header = take(' {4}extra_headers:');
      if (header) {
        if (!take(' {6}Authorization: ""')) return { problem: `the header of ${name} is not the blank Authorization of a keyless gateway` };
      }
      if (header ? anchor.fields.Authorization !== '' : anchor.fields.Authorization !== undefined) return { problem: `the headers of ${name} differ from the ones of the entry it follows` };
    } else {
      credential = take(' {4}litellm_credential_name: "([a-z][a-z0-9]*(?:-[a-z0-9]+)*)"');
      if (!credential || credential[1] !== anchor.fields.litellm_credential_name || anchor.fields.api_key !== undefined || anchor.fields.Authorization !== undefined) {
        return { problem: `${name} reads no credential, or another one than the entry it follows` };
      }
    }
    for (const field of ['rpm', 'tpm', 'rpd', 'tpd', 'max_completion_tokens']) take(` {4}${field}: [1-9][0-9]{0,11}`);
    if (own.mode !== undefined && !Object.hasOwn(ADD_MODES, own.mode)) return { problem: `${name} has a mode the template does not know` };
    const wanted = own.mode === undefined ? 'LLM' : ADD_MODES[own.mode];
    if (groups[2] !== anchor.fields.data) return { problem: `${name} is in another data group than the entry it follows` };
    if (groups[1] !== wanted && groups[1] !== anchor.fields.group) return { problem: `${name} is in a type group its mode does not give, and that is not its provider's` };
    if (old !== null) reactivated.add(name);
    entries.push({ name, commented, model: model[1], address, windowless: sheet.max_input_tokens !== true, kept, chat: own.mode === undefined });
    return { next: cursor };
  };

  // The tail of a cascade: the base line the slot stands before ends the members of an "Auto-..." cascade, and the
  // lines before it down to its heading are members and conditions that close. Returns why not, or null.
  const tailProblem = (at) => {
    let heading = at - 1;
    while (heading >= 0 && (ADD_MEMBER.test(before[heading]) || ADD_IF.test(before[heading]) || ADD_ENDIF.test(before[heading]))) heading -= 1;
    if (heading < 0 || !ADD_CASCADE.test(before[heading])) return 'a slot is written outside the members of a cascade';
    let depth = 0;
    for (let index = heading + 1; index < at; index += 1) {
      if (ADD_IF.test(before[index])) depth += 1;
      else if (ADD_ENDIF.test(before[index])) depth -= 1;
      if (depth < 0) return 'a slot is written in a cascade whose conditions do not close';
    }
    if (depth !== 0) return 'a slot is written inside a condition of its cascade';
    const next = before[at];
    if (next !== undefined && (ADD_MEMBER.test(next) || ADD_IF.test(next))) return 'a slot is written before another member of its cascade, not at its tail';
    return null;
  };

  let at = 0;
  let index = 0;
  while (index < after.length) {
    const line = after[index];
    const header = line === '' && ADD_NOTE_START.test(after[index + 1] ?? '') ? ADD_ENTRY.exec(after[index + 2] ?? '') : null;
    if (header && isNewName(header[2])) {
      const anchor = endsAt.get(at - 1);
      if (!anchor) return fail(`the entry ${header[2].slice(0, 80)} is written somewhere that is not right after another entry`);
      const parsed = block(index + 1, anchor);
      if (parsed.problem) return fail(parsed.problem);
      index = parsed.next;
      continue;
    }
    if (line === '' && ADD_ASIDE.test(after[index + 1] ?? '') && !before.includes(after[index + 1]) && endsAt.get(at - 1)) {
      asides += 1;
      index += 2;
      continue;
    }
    const slot = (position) => {
      const found = /^ {8}- ([a-z0-9]+(?:-[a-z0-9]+)*)$/.exec(after[position] ?? '');
      return found && (!words.has(found[1]) || claimed.has(found[1])) ? found[1] : null;
    };
    const wrapped = /^\{% if (has\.[A-Za-z][A-Za-z0-9_]*) %\}$/.exec(line);
    if (wrapped && slot(index + 1) !== null && after[index + 2] === '{% endif %}') {
      if (!conditions.has(wrapped[1])) return fail(`a slot is written under ${wrapped[1]}, a condition the template does not use`);
      const tail = tailProblem(at);
      if (tail) return fail(tail);
      slots.push(slot(index + 1));
      index += 3;
      continue;
    }
    if (slot(index) !== null) {
      const tail = tailProblem(at);
      if (tail) return fail(tail);
      slots.push(slot(index));
      index += 1;
      continue;
    }
    while (gone.has(at)) at += 1;
    if (at < before.length && line === before[at]) {
      at += 1;
      index += 1;
      continue;
    }
    return fail(`line ${index + 1} is neither a line of the base nor one the builder writes: ${line.slice(0, 120)}`);
  }
  while (gone.has(at)) at += 1;
  if (at !== before.length) return fail('a line of the base is changed, moved or missing');
  if ([...claimed.keys()].some((name) => !reactivated.has(name))) return fail('a block this run wrote as uncallable is taken out and not written again as an active entry');
  if (entries.length === 0 && asides === 0) return fail('it adds no entry and sets no model aside');
  const active = new Set(entries.filter((each) => !each.commented).map((each) => each.name));
  if (new Set(slots).size !== slots.length || slots.some((name) => !active.has(name))) return fail('a slot names an entry that is not a new active one, or names one twice');
  return { entries: entries.map(({ name, commented, windowless, kept, chat }) => ({ name, commented, windowless, kept, chat })), slots, removed: gone.size, delta: after.length - before.length };
};

// What an addition may write in the two files beside the template, read whole: only lines of the shape the builder
// writes for one of the slots the template holds, and for a new active chat entry with no slot under the note of a
// person's decision, the declarations of a model called by name, at the end of their table, once each. "found" is
// what additionsProblem returned.
const additionsCompanionProblem = (path, baseText, newText, found) => {
  if (typeof baseText !== 'string' || typeof newText !== 'string') return `${path} is no text`;
  if (baseText.includes('\r') || newText.includes('\r')) return `${path} holds a carriage return`;
  const before = baseText.split('\n');
  const after = newText.split('\n');
  const slotted = new Set(found.slots);
  const windowless = new Set(found.entries.filter((each) => each.windowless && !each.commented).map((each) => each.name));
  // The specialised models a person kept: the only entries with no slot a row may name, with the day of their note.
  const kept = new Map(found.entries.filter((each) => !each.commented && each.chat && typeof each.kept === 'string' && !slotted.has(each.name)).map((each) => [each.name, each.kept]));
  const baseWords = new Set(baseText.match(/[A-Za-z0-9_.-]+/g) ?? []);
  const inserted = new Set();
  const seen = new Set();
  let at = 0;
  let close = -1;
  // Where the declarations of a model called by name end in the base: the closing line of LITELLM_CALLED_BY_NAME, or
  // the line after the last row of the table of the section of the entries called by name; -1 where there is none.
  let namedEnd = -1;
  let namedColumns = null;
  if (path === '.github/scripts/check_compose_template.py') {
    const open = before.indexOf('LITELLM_WINDOW_UNPUBLISHED = {');
    close = open < 0 ? -1 : before.indexOf('}', open + 1);
    if (close < 0) return `${path} has no table LITELLM_WINDOW_UNPUBLISHED = { closed by a line }`;
    const named = before.indexOf('LITELLM_CALLED_BY_NAME = {');
    namedEnd = named < 0 ? -1 : before.indexOf('}', named + 1);
  } else if (path === 'docs/ROUTING.md') {
    const heading = before.findIndex((line) => line.trimEnd() === ADD_NAMED_HEADING);
    let header = heading < 0 ? -1 : heading + 1;
    while (header >= 0 && header < before.length && !before[header].startsWith('|') && !before[header].startsWith('#')) header += 1;
    if (header >= 0 && header < before.length && before[header].startsWith('|')) {
      namedColumns = before[header].slice(1, -1).split('|').map((cell) => cell.trim());
      namedEnd = header;
      while (namedEnd < before.length && before[namedEnd].startsWith('|')) namedEnd += 1;
    }
  } else {
    return `${path} is no file an addition may change beside the template`;
  }
  // The declaration of a specialised model a person kept, exactly as the builder writes it for that day, or null.
  const namedRow = (line) => {
    if (close >= 0) {
      const found = /^    "([a-z0-9]+(?:-[a-z0-9]+)*)": "(.*)",$/.exec(line);
      if (!found || !kept.has(found[1])) return null;
      return Object.values(ADD_SPECIALISED).some(({ en }) => found[2] === `${en}, ${ADD_NAMED_KEPT_REASON(kept.get(found[1]))}`) ? found[1] : null;
    }
    const cells = line.startsWith('| ') && line.endsWith(' |') ? line.slice(2, -2).split(' | ') : null;
    if (!cells || namedColumns === null || cells.length !== namedColumns.length) return null;
    const named = /^`([a-z0-9]+(?:-[a-z0-9]+)*)`$/.exec(cells[namedColumns.indexOf('Entrée')] ?? '');
    if (!named || !kept.has(named[1])) return null;
    const day = kept.get(named[1]);
    const fits = namedColumns.every((column, index) => {
      const cell = cells[index];
      if (column === 'Rang') return /^(?:[0-9]{1,4}|—)$/.test(cell);
      if (column === 'Entrée') return true;
      if (column === 'Fournisseur') return ADD_PROVIDER_CELLS.includes(cell);
      if (column === 'Raison') return Object.values(ADD_SPECIALISED).some(({ fr }) => cell === `${fr}, ${ADD_SPECIALISED_KEPT_REASON(day)}`);
      return cell === (Object.hasOwn(ADD_NAMED_CELLS, column) ? ADD_NAMED_CELLS[column] : 'à compléter');
    });
    return fits ? named[1] : null;
  };
  const row = (line) => {
    if (close >= 0) {
      const found = /^    "([a-z0-9]+(?:-[a-z0-9]+)*)": "the catalogue of ([A-Za-z ]+), read by the drift run that proposed it, states no window: to be read on the provider's page",$/.exec(line);
      return found && ADD_LABELS.includes(found[2]) && windowless.has(found[1]) && slotted.has(found[1]) ? found[1] : null;
    }
    const cells = line.startsWith('| ') && line.endsWith(' |') ? line.slice(2, -2).split(' | ') : null;
    if (!cells || cells.length < 3 || !/^(?:[0-9]{1,4}|—)$/.test(cells[0])) return null;
    const named = /^`([a-z0-9]+(?:-[a-z0-9]+)*)`$/.exec(cells[1]);
    if (!named || !slotted.has(named[1])) return null;
    return cells.slice(2).every((cell) => ADD_PROVIDER_CELLS.includes(cell) || ADD_ROW_CELLS.includes(cell)) ? named[1] : null;
  };
  const declared = new Set();
  for (let index = 0; index < after.length; index += 1) {
    const line = after[index];
    const called = namedRow(line);
    if (called !== null && !baseWords.has(called)) {
      if (declared.has(called)) return `${path} declares ${called} called by name twice`;
      if (at !== namedEnd) return `${path} declares ${called} called by name somewhere else than at the end of its table`;
      declared.add(called);
      inserted.add(index);
      continue;
    }
    const name = row(line);
    if (name !== null && !baseWords.has(name)) {
      if (seen.has(name)) return `${path} writes a row for ${name} twice`;
      if (close >= 0 && at !== close) return `${path} writes a row of the table of unpublished windows somewhere else than at its end`;
      seen.add(name);
      inserted.add(index);
      continue;
    }
    if (at < before.length && line === before[at]) {
      at += 1;
      continue;
    }
    return `${path} holds a line that is neither its base's nor a row the builder writes: ${line.slice(0, 120)}`;
  }
  if (at !== before.length) return `${path} loses or moves a line of its base`;
  if (inserted.size === 0) return `${path} gains no row`;
  if (close < 0) {
    for (const index of inserted) {
      if (inserted.has(index - 1)) continue;
      let last = index;
      while (inserted.has(last + 1)) last += 1;
      if (!(after[index - 1] ?? '').startsWith('|') || (after[last + 1] ?? '').startsWith('|')) return `${path} writes a row elsewhere than at the end of a table`;
    }
  }
  return null;
};
// END additions guard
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


const defaultBranch = context.payload.repository.default_branch;
const allowedUpdateTypes = new Set([
  'version-update:semver-minor',
  'version-update:semver-patch',
]);

// Read from main, never from the pull request: see the header.
const { data: file } = await github.rest.repos.getContent({
  owner, repo, path: '.github/rulesets/main.json', ref: defaultBranch,
});
const ruleset = JSON.parse(Buffer.from(file.content, 'base64').toString('utf8'));
const rules = ruleset.rules.filter((rule) => rule.type === 'required_status_checks');
if (rules.length !== 1) {
  core.setFailed(`.github/rulesets/main.json holds ${rules.length} required_status_checks rules, expected exactly one.`);
  return;
}
const required = rules[0].parameters.required_status_checks.map((check) => check.context);
if (required.length === 0) {
  core.setFailed('.github/rulesets/main.json requires no check at all, which would merge unchecked updates.');
  return;
}

const { data: associated } = await github.rest.repos.listPullRequestsAssociatedWithCommit({
  owner, repo, commit_sha: headSha,
});
const candidates = associated.filter((pr) =>
  pr.state === 'open' &&
  pr.head.sha === headSha &&
  pr.base.ref === defaultBranch &&
  pr.head.repo?.full_name === `${owner}/${repo}`);
if (candidates.length !== 1) {
  core.notice(`${headSha} is the head of ${candidates.length} open pull request(s) against ${defaultBranch}, not exactly one. Nothing to merge.`);
  return;
}
const pr = candidates[0];
const label = `#${pr.number} (${pr.title})`;

const dependabot = pr.user.login === 'dependabot[bot]';
// The model-drift deletions and sheet corrections: opened with the workflow's own token or
// with its GitHub App's, each on its one fixed branch. What else either opens is none of
// this step's business. Only the author widens with the App: the one commit below is
// still the Actions bot's.
const appSlug = process.env.MODEL_DRIFT_APP_SLUG ?? '';
const driftAuthors = ['github-actions[bot]'];
if (/^[a-z0-9-]+$/.test(appSlug)) driftAuthors.push(`${appSlug}[bot]`);
const removals = driftAuthors.includes(pr.user.login) &&
  pr.head.ref === process.env.REMOVALS_BRANCH;
const sheets = driftAuthors.includes(pr.user.login) &&
  pr.head.ref === process.env.SHEETS_BRANCH;
const adds = driftAuthors.includes(pr.user.login) &&
  pr.head.ref === process.env.ADDITIONS_BRANCH;
if ((!dependabot && !removals && !sheets && !adds) || pr.draft) {
  core.notice(`${label} is neither a Dependabot pull request nor the model deletions nor the sheet corrections nor the ready additions, or is a draft. Left alone.`);
  return;
}

const commits = await github.paginate(github.rest.pulls.listCommits, {
  owner, repo, pull_number: pr.number, per_page: 100,
});
if (dependabot) {
  const updateTypes = [];
  for (const commit of commits) {
    const author = commit.author?.login;
    const signed = commit.commit.verification?.verified === true;
    if (author !== 'dependabot[bot]' || !signed) {
      core.notice(`${label} carries ${commit.sha}, which is not a signed Dependabot commit. It is waiting for a human.`);
      return;
    }
    for (const match of commit.commit.message.matchAll(/^\s*update-type:\s*(\S+)\s*$/gm)) {
      updateTypes.push(match[1]);
    }
  }
  if (updateTypes.length === 0) {
    core.notice(`${label}: no update-type found in Dependabot's commit metadata. It is waiting for a human.`);
    return;
  }
  const refused = updateTypes.filter((type) => !allowedUpdateTypes.has(type));
  if (refused.length > 0) {
    core.notice(`${label} includes ${[...new Set(refused)].join(', ')}. Only minor and patch updates merge themselves; this one is waiting for a human.`);
    return;
  }
} else {
  // Not signed, unlike Dependabot's: the workflow makes its commit through the API with
  // an author of its own, which GitHub does not sign. The author is told by name, and
  // is no boundary against someone who can push here -- they can push to main. What
  // bounds this merge is what the file can change, below: lines taken away for the
  // deletions, the value of sheet lines for the corrections.
  if (commits.length !== 1 || commits[0].author?.login !== 'github-actions[bot]') {
    core.notice(`${label}: the branch is not main plus the one commit the workflow made. It is waiting for a human.`);
    return;
  }
  const heading = (removals ? process.env.REMOVALS_REVIEW_HEADING : adds ? process.env.ADDITIONS_REVIEW_HEADING : process.env.SHEETS_REVIEW_HEADING)
    .replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  if (new RegExp(`^${heading}\\s*$`, 'm').test(pr.body ?? '')) {
    core.notice(`${label} lists what a person has to read ${removals ? 'once these models are gone' : adds ? 'before these models are added' : 'before these sheets are corrected'}. It is waiting for a human.`);
    return;
  }
  const files = await github.paginate(github.rest.pulls.listFiles, {
    owner, repo, pull_number: pr.number, per_page: 100,
  });
  // The template is the one file whose lines are read below. Beside it, the catalogue generated
  // from it and the figures file the catalogue shows are the two files the same run rewrites,
  // and they are let through for their identity, not their lines: each must be a file that
  // exists and is changed as text (modified, not added, removed or renamed, and at least one
  // line of it, so that no binary or mode-only change passes), under a cap, whatever lines it
  // gains or loses. What they say is held by the check every pull request runs, which this
  // step has just required green: it refuses a figures file that is not numbers for entries of
  // the template, and a catalogue that is not what the template, the contracts and those
  // figures produce. So what a compromised reader could still do through them is put wrong
  // figures, which reorder the members of the cascades and move nothing else (the order guard holds
  // that), a risk accepted on purpose. Every count and rule below is of the
  // template's patch alone.
  const generatedNames = [process.env.DRIFT_CATALOG_FILE, process.env.DRIFT_SCORES_FILE];
  const generated = files.filter((each) => generatedNames.includes(each.filename));
  // A deletion may also take, out of the routing document, the router contracts and the compose check, the lines
  // of the entries it deletes: the contracts and the compose check must exist and lose lines and gain none, and what
  // they lose is read in the whole files below. The routing document may also have its rows in another order and with other ranks,
  // which the rules write, for a deletion, a sheet correction and an addition alike, and is read in the whole files
  // too. The sheet corrections change nothing else. An addition puts lines into the routing document and into the
  // compose check, read in the whole files below as well.
  const companionPaths = removals ? [process.env.DRIFT_ROUTING_FILE, process.env.DRIFT_CONTRACTS_FILE, process.env.DRIFT_COMPOSE_FILE]
    : adds ? [process.env.DRIFT_ROUTING_FILE, process.env.DRIFT_COMPOSE_FILE]
      : [process.env.DRIFT_ROUTING_FILE, process.env.DRIFT_CONTRACTS_FILE];
  const companions = files.filter((each) => companionPaths.includes(each.filename));
  const others = files.filter((each) => !generatedNames.includes(each.filename) && !companionPaths.includes(each.filename));
  const file = others[0] ?? {};
  // A pull request of the sheet corrections whose template is unchanged: the links the daily relinking found move nothing
  // where a record of Artificial Analysis already ranks the entry, so the pull request holds the contracts with their new
  // lines and the two generated files, and no change of the template. The template is then asked to be the same text on
  // main and on the head, and everything else is asked as it is for any other: the links guard, the caps, the checks.
  const contractsLinked = (each) => sheets && each.filename === process.env.DRIFT_CONTRACTS_FILE;
  const linksOnly = sheets && !removals && !adds && others.length === 0 && companions.some(contractsLinked);
  if (!linksOnly && (others.length !== 1 || file.filename !== process.env.DRIFT_FILE ||
      file.status !== 'modified' || (adds && !(file.additions >= 1)) || !file.patch)) {
    core.notice(`${label} is not ${removals ? 'a deletion of lines from' : adds ? 'lines added to' : 'a rewrite of sheet values in'} ${process.env.DRIFT_FILE} alone, beside ${generatedNames.join(' and ')}. It is waiting for a human.`);
    return;
  }
  // A cap that is not a number would let every comparison below pass: refuse to merge
  // anything, loudly, rather than merge without it.
  const maxGenerated = Number(process.env.DRIFT_GENERATED_MAX_CHANGES);
  if (!Number.isInteger(maxGenerated) || maxGenerated < 1) {
    core.setFailed(`DRIFT_GENERATED_MAX_CHANGES ("${process.env.DRIFT_GENERATED_MAX_CHANGES}") must be a positive whole number: no drift pull request merges until it is.`);
    return;
  }
  const reordered = (each) => each.filename === process.env.DRIFT_ROUTING_FILE;
  // The router contracts and the compose check: a deletion takes lines out of them, and the sheet corrections put links into
  // the contracts, read in the whole files below. A link may take the place of the dated "no_record" line it answers, so the sheet corrections may
  // lose lines too, and the links guard is what says which.
  if ((!adds && companions.some((each) => !(each.status === 'modified' &&
        (reordered(each) ? each.changes >= 1
          : contractsLinked(each) ? each.additions >= 1 : each.additions === 0 && each.deletions >= 1)))) ||
      new Set(companions.map((each) => each.filename)).size !== companions.length) {
    core.notice(`${label} changes ${companionPaths.join(' or ')} otherwise than by taking lines out of the contracts or the compose check (a deletion), putting links into the contracts (the sheet corrections) or writing the rows of the routing document in another order. It is waiting for a human.`);
    return;
  }
  // What an addition writes beside the template is lines put in, never taken out, bar the rows of the routing document
  // the rules write in another order: each file must exist and gain at least one line, the compose check lose none,
  // and what they gain is read in the whole files below.
  if (adds && companions.some((each) => !(each.additions >= 1) || each.status !== 'modified' || (!reordered(each) && each.deletions !== 0))) {
    core.notice(`${label} changes ${companionPaths.join(' or ')} otherwise than by putting lines into a file that exists. It is waiting for a human.`);
    return;
  }
  const rewritten = generatedNames.map((name) => generated.filter((each) => each.filename === name));
  if (rewritten.some((same) => same.length > 1 || (linksOnly && same.length !== 1) ||
      same.some((each) => each.status !== 'modified' || !(each.changes >= 1) || !(each.changes <= maxGenerated)))) {
    core.notice(`${label} does not rewrite ${generatedNames.join(' and ')} as files that exist, changed as text and under ${maxGenerated} changed lines each. It is waiting for a human.`);
    return;
  }
  // The checks ran on this head, and what lands is this head merged into main as it is
  // now: only a head that contains all of main makes the two the same tree.
  const { data: comparison } = await github.rest.repos.compareCommitsWithBasehead({
    owner, repo, basehead: `${defaultBranch}...${headSha}`, per_page: 1,
  });
  if (comparison.behind_by !== 0) {
    core.notice(`${label} is ${comparison.behind_by} commit(s) behind ${defaultBranch}, so the checks did not run on the tree that would land. The next run rebuilds it.`);
    return;
  }
  // A whole file on a commit, not the patch alone: a patch shows three lines around a change, too few to
  // tell which "model_info" of which entry a line belongs to, or whose mapping a line of the contracts is.
  // The merge base is main as it is, the head being level with it.
  const read = async (ref, path = process.env.DRIFT_FILE) => {
    const { data: text } = await github.rest.repos.getContent({
      owner, repo, path, ref, mediaType: { format: 'raw' },
    });
    return text;
  };
  const mergeBase = comparison.merge_base_commit.sha;
  const baseTemplate = await read(mergeBase);
  const headTemplate = await read(headSha);
  // The order of the cascades, and the rows of the "head" table written from it, are the rules': the check this
  // step requires green, "generate_cascade_order.py --check", holds them to what the rules write. What is asked
  // here is the one thing it cannot, that nothing but the order moved: the same members under the same
  // conditions, less the ones a deletion takes out. Every guard below is then asked of the head with the cascades
  // and the rows put back as the base writes them, and so of a file that holds the same lines in the same places.
  const ordered = orderProblem(baseTemplate, headTemplate, removals, adds);
  if (ordered.problem) {
    core.notice(`${label} does more to the cascades of ${process.env.DRIFT_FILE} than write them in another order: ${ordered.problem}. It is waiting for a human.`);
    return;
  }
  if (removals) {
    // A cap that is not a number would let every comparison below pass: refuse to merge
    // anything, loudly, rather than merge without it.
    const maxEntries = Number(process.env.REMOVALS_MAX_ENTRIES);
    const maxLines = Number(process.env.REMOVALS_MAX_LINES);
    if (!Number.isInteger(maxEntries) || !Number.isInteger(maxLines) || maxEntries < 1 || maxLines < 1) {
      core.setFailed(`REMOVALS_MAX_ENTRIES ("${process.env.REMOVALS_MAX_ENTRIES}") and REMOVALS_MAX_LINES ("${process.env.REMOVALS_MAX_LINES}") must be positive whole numbers: no deletion pull request merges until they are.`);
      return;
    }
    // What the pull request deletes, as a patch of the whole files: GitHub's own when the order of nothing moved,
    // and else the one between the base and the head put back in the base's order, which the same rules read, a
    // moved line being neither a deletion nor an addition of the model list.
    const patch = ordered.moved ? deletionPatch(baseTemplate, ordered.rebuilt) : file.patch;
    if (patch === null) {
      core.notice(`${label}: a line is added. It is waiting for a human.`);
      return;
    }
    // Every line of a patch that starts with "-" is a deleted one, a YAML list item
    // included ("-  - model_name: x"): the patch carries no "---" file header.
    const deleted = patch.split('\n').filter((line) => line.startsWith('-'));
    const entries = deleted.filter((line) => /^-\s*(?:#\s*)?-\s+model_name\s*:/.test(line)).length;
    if ((!ordered.moved && (file.additions !== 0 || deleted.length !== file.deletions)) || entries === 0 || !(entries <= maxEntries) || !(deleted.length <= maxLines)) {
      core.notice(`${label} deletes ${entries} entries in ${deleted.length} line(s) (${file.deletions} counted by GitHub${ordered.moved ? ', whose count includes the lines moved' : ''}); only 1 to ${maxEntries} entries and ${maxLines} lines merge themselves, and none is added. It is waiting for a human.`);
      return;
    }
    const shape = removalsPatchProblem(patch);
    if (shape) {
      core.notice(`${label}: ${shape}. It is waiting for a human.`);
      return;
    }
  } else if (!adds) {
    const maxValues = Number(process.env.SHEETS_MAX_VALUES);
    if (!Number.isInteger(maxValues) || maxValues < 1) {
      core.setFailed(`SHEETS_MAX_VALUES ("${process.env.SHEETS_MAX_VALUES}") must be a positive whole number: no sheet pull request merges until it is.`);
      return;
    }
    if (!Number.isInteger(Number(process.env.SHEETS_MAX_LINKS)) || Number(process.env.SHEETS_MAX_LINKS) < 1) {
      core.setFailed(`SHEETS_MAX_LINKS ("${process.env.SHEETS_MAX_LINKS}") must be a positive whole number: no sheet pull request merges until it is.`);
      return;
    }
    // One line taken out and one put in for each value, as GitHub counts them and as the
    // patch holds them; that they stand at the same place, and are sheet lines, is asked
    // of the two texts below. When the order of the cascades moved too, GitHub counts the lines moved with them,
    // and the lines that differ are counted between the two whole files, put back in the base's order.
    let taken;
    let put;
    if (linksOnly) {
      if (baseTemplate !== headTemplate) {
        core.notice(`${label} lists no change of ${process.env.DRIFT_FILE} and holds another text of it than main's. It is waiting for a human.`);
        return;
      }
      taken = 0;
      put = 0;
    } else if (ordered.moved) {
      const before = baseTemplate.split('\n');
      const after = ordered.rebuilt.split('\n');
      taken = before.length === after.length ? before.filter((line, index) => line !== after[index]).length : -1;
      put = taken;
    } else {
      const patchRows = file.patch.split('\n');
      taken = patchRows.filter((line) => line.startsWith('-')).length;
      put = patchRows.filter((line) => line.startsWith('+')).length;
    }
    if ((!linksOnly && !ordered.moved && (taken !== file.deletions || put !== file.additions)) || taken !== put || (taken <= 0 && !companions.some(contractsLinked)) || !(taken <= maxValues)) {
      core.notice(`${label} takes out ${taken} line(s) and puts in ${put} (${file.deletions} and ${file.additions} counted by GitHub); only 1 to ${maxValues} sheet values merge themselves, each one line for one line. It is waiting for a human.`);
      return;
    }
  }
  if (companions.length > 0 && !adds) {
    const kept = companionNames(headTemplate);
    const gone = new Set([...companionNames(baseTemplate)].filter((name) => !kept.has(name)));
    for (const each of companions) {
      const baseText = await read(mergeBase, each.filename);
      let headText = await read(headSha, each.filename);
      // The routing document is the one companion the rules write the order of: its rows in the order of the
      // cascades and numbered by it, each otherwise the base's row whole. The guard below is asked of it put back
      // in the base's order.
      if (reordered(each)) {
        const rows = routingOrderProblem(baseText, headText, removals);
        if (rows.problem) {
          core.notice(`${label} does more to ${each.filename} than write its rows in another order: ${rows.problem}. It is waiting for a human.`);
          return;
        }
        headText = rows.rebuilt;
        if (headText === baseText) continue;
      }
      if (contractsLinked(each)) {
        // The links the daily relinking writes, each of the shape its writer gives, and the "no_record" lines records replace.
        if (each.additions - each.deletions !== headText.split('\n').length - baseText.split('\n').length) {
          core.notice(`${label} puts in ${each.additions} and takes out ${each.deletions} line(s) of ${each.filename} according to GitHub, which the two files do not bear out. It is waiting for a human.`);
          return;
        }
        const written = linksProblem(baseText, headText, companionNames(headTemplate), Number(process.env.SHEETS_MAX_LINKS));
        if (written.problem) {
          core.notice(`${label} puts into ${each.filename} more than the links of the entries it relinks: ${written.problem}. It is waiting for a human.`);
          return;
        }
        continue;
      }
      const problem = companionProblem(each.filename, baseText, headText, gone, kept);
      if (problem) {
        core.notice(`${label} takes out of ${each.filename} more than the lines of the entries it deletes: ${problem}. It is waiting for a human.`);
        return;
      }
    }
  }
  if (adds) {
    // The additions guard is asked of the head with its cascades put back as the base has them and the new slots at the
    // tail of each (the order guard above), which is what the builder writes before the rules put the order on it.
    const found = additionsProblem(baseTemplate, ordered.rebuilt);
    if (found.problem) {
      core.notice(`${label} is not ${process.env.DRIFT_FILE} on ${defaultBranch} with new entries written in: ${found.problem}. It is waiting for a human.`);
      return;
    }
    // GitHub's own account of the file must agree with the two whole texts: the file grew by as many lines as
    // it gained minus lost, and cannot lose more than the lines the guard saw taken out. When the order moved
    // too, GitHub counts the lines moved with the others: the growth is then asked of the head itself, and
    // what the guard saw taken out of the rebuilt text still bounds what the head loses of the base's own lines.
    const grown = headTemplate.split('\n').length - baseTemplate.split('\n').length;
    if (file.additions - file.deletions !== grown || (!ordered.moved && file.deletions > found.removed)) {
      core.notice(`${label} puts in ${file.additions} and takes out ${file.deletions} line(s) of ${process.env.DRIFT_FILE} according to GitHub, which the two files do not bear out (${found.delta} more, ${found.removed} taken out). It is waiting for a human.`);
      return;
    }
    for (const each of companions) {
      let headText = await read(headSha, each.filename);
      const headTextRead = headText;
      const baseText = await read(mergeBase, each.filename);
      // The routing document: its rows are the base's, in any order and numbered by the rules, and the rows of the
      // slots the guard above found, which the rules number and fill in as they do for every row.
      if (reordered(each)) {
        const rows = routingOrderProblem(baseText, headText, false, new Set(found.slots));
        if (rows.problem) {
          core.notice(`${label} does more to ${each.filename} than write its rows in another order and add those of its slots: ${rows.problem}. It is waiting for a human.`);
          return;
        }
        headText = rows.rebuilt;
      }
      // A routing document whose rows only moved gains no row: the figures of the day reordered a cascade while the
      // additions route nothing into a router it has a table for (every one of them commented out, say).
      const onlyMoved = reordered(each) && headText === baseText && headTextRead !== baseText;
      const problem = onlyMoved ? null : additionsCompanionProblem(each.filename, baseText, headText, found);
      if (problem) {
        core.notice(`${label} puts into ${each.filename} more than the rows of the entries it adds: ${problem}. It is waiting for a human.`);
        return;
      }
      // GitHub's own account of the routing document, whose rows moved, must bear out the whole files: it grew by as
      // many lines as it gained minus lost.
      if (reordered(each) && each.additions - each.deletions !== headTextRead.split('\n').length - baseText.split('\n').length) {
        core.notice(`${label} puts in ${each.additions} and takes out ${each.deletions} line(s) of ${each.filename} according to GitHub, which the two files do not bear out. It is waiting for a human.`);
        return;
      }
    }
  }
  if (sheets) {
    const problem = sheetProblem(baseTemplate, ordered.rebuilt);
    if (problem) {
      core.notice(`${label} is not ${process.env.DRIFT_FILE} on ${defaultBranch} with the value of sheet lines written again: ${problem}. It is waiting for a human.`);
      return;
    }
  }
}

const checkRuns = await github.paginate(github.rest.checks.listForRef, {
  owner, repo, ref: headSha, per_page: 100,
});
for (const context of required) {
  // Only GitHub Actions' own check runs count: a check of the same name posted by
  // anything else is not the job the ruleset means.
  const runs = checkRuns
    .filter((run) => run.name === context && run.app?.slug === 'github-actions')
    .sort((a, b) => (b.started_at ?? '').localeCompare(a.started_at ?? ''));
  if (runs.length === 0) {
    core.notice(`${label}: "${context}" has not reported on ${headSha} yet. The run that completes it will try again.`);
    return;
  }
  const latest = runs[0];
  if (latest.status !== 'completed') {
    core.notice(`${label}: "${context}" is still ${latest.status} on ${headSha}. The run that completes it will try again.`);
    return;
  }
  if (latest.conclusion !== 'success') {
    core.notice(`${label}: "${context}" concluded ${latest.conclusion} on ${headSha}. It is waiting for a human.`);
    return;
  }
}

try {
  // "sha" is what pins the merge to the commit the checks above were read on: if the
  // branch moved since, GitHub answers 409 and merges nothing. "merge" rather than
  // "squash", because every pull request here lands as a merge commit.
  await github.rest.pulls.merge({
    owner, repo, pull_number: pr.number, sha: headSha, merge_method: 'merge',
  });
} catch (error) {
  if (error.status === 405 || error.status === 409) {
    core.notice(`${label} was not merged: ${error.message}`);
    return;
  }
  throw error;
}
core.notice(`${label} merged: ${required.map((context) => `"${context}"`).join(', ')} green on ${headSha}.`);
core.setOutput('merged', 'true');
};
