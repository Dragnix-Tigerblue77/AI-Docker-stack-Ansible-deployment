// SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
// SPDX-License-Identifier: AGPL-3.0-only
//
// The script of the step "Merge the pull request if every required check passed on its head" of
// "dependabot-auto-merge.yml".
// The workflow checks this directory out and its step loads this file and runs the function it exports. The body
// is not indented under the function: its multi-line strings would carry the indentation into the texts they write.
module.exports = async ({ github, context, core, getOctokit }) => {
const {
  SHEET_LINE, sheetValueFits, sheetIndent, sheetParent, sheetProblem,
  COMPANION_MAPPING, COMPANION_ITEM, COMPANION_ROUTER, COMPANION_DECLARATION, companionNames, companionIndent,
  companionMentions, companionUnits, companionProblem,
  ORDER_ROUTER, ORDER_LADDERS, orderLadder, orderPool, ORDER_END, ORDER_IF, ORDER_ENDIF, ORDER_MEMBER, ORDER_HEAD_BLOCK, ORDER_HAS_BLOCK, ORDER_HEAD_ROW,
  orderCascades, orderLines, ORDER_SLOT, orderProblem, ORDER_TABLE, ORDER_ROW, ORDER_RANK, ORDER_GENERATED,
  orderFixed, orderTables, routingOrderProblem,
  LINK_NAME, LINK_KEY, LINK_NOT, LINK_SLUG, LINK_LEVEL, linkSource, LINK_ROW, LINK_NO_RECORD, LINK_TOOLS,
  LINK_SPEECH, LINK_LINKABLE, linksProblem,
  HISTORY_DAY, historyCanonical, historyDays, historyProblem,
} = require('./drift_guards.js');
const { owner, repo } = context.repo;
const headSha = process.env.HEAD_SHA;

// BEGIN deletion guard
// The question this answers: is every line the patch deletes part of a whole model entry, a cascade slot of one of
// those entries, a comment or a blank line? A whole entry is its header and every line indented under it, whatever
// key that line writes: the deleted lines are main's own, so which lines go is the question, and not what they say.
// A line at the indentation of a setting, a section's heading, a line of Jinja and the "model:" of an entry that
// stays are no model, and a person reads them. "check_auto_merge_gate.py" deletes every entry of the real template
// alone, as the drift run does, and asks this of each.
// A patch, as GitHub writes one, of "afterText" against "beforeText", where the second is the first with lines taken
// out and nothing else: every line of the first is a context line or a deleted one, and the lines of the second
// are matched in order. Null when the second holds a line the first does not, or holds the lines in another order,
// that is, when a line is added. A line is kept as long as it is the next one the second holds, which puts every
// deletion as low as the identical lines around it allow: a whole entry starts at its header, or at the blank and
// comment lines above it, wherever the tool that deleted it said it was.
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
  const SLOT = /^ {8}- ([A-Za-z0-9_.:/-]+)\s*$/;
  // A line indented under an entry's header, whatever it writes, but a line of Jinja, whose output no text shows.
  const INSIDE = /^ {4,}(?![{][%#{])\S/;
  const cut = (text) => (text.length > 60 ? text.slice(0, 57) + '...' : text);

  // Each hunk is read as the lines it holds of the old file, with the runs of deleted ones marked.
  const hunks = [];
  let hunk = null;
  let after = false;
  const rows = patch.split('\n');
  rows.forEach((row, index) => {
    if (row.startsWith('@@')) { hunk = { old: [], runs: [] }; hunks.push(hunk); after = false; return; }
    if (!hunk || row.startsWith('\\') || (row === '' && index === rows.length - 1)) return;
    const tag = row.charAt(0);
    if (tag === '+') hunk.added = true;
    hunk.old.push(row.slice(1));
    if (tag === '-') {
      if (!after) hunk.runs.push({ start: hunk.old.length - 1, length: 0 });
      hunk.runs[hunk.runs.length - 1].length += 1;
      after = true;
    } else {
      after = false;
    }
  });
  if (hunks.some((each) => each.added)) return 'a line is added';
  if (hunks.length === 0) return 'the patch holds no change';

  const kindOf = (line) => (
    BLANK.test(line) ? 'blank' : COMMENT.test(line) ? 'comment' : HEADER.test(line) ? 'header'
      : SLOT.test(line) ? 'slot' : INSIDE.test(line) ? 'inside' : null);

  // What a run of deleted lines is, if it is something the tool deletes: whole entries, or cascade slots. "next" is
  // the first line after it that is neither blank nor a comment, the one that tells an entry cut short: a line
  // indented under an entry, left behind, would be read as part of the entry above.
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
    if (next !== undefined && /^ {3,}\S/.test(next)) {
      return { problem: `the deleted entry is cut short: "${cut(next.trim())}" is left behind` };
    }
    return { entries: lines.filter((line, i) => kinds[i] === 'header').map((line) => HEADER.exec(line)[1].replace(/^["']|["']$/g, '')), slots: [] };
  };
  const nextAfter = (lines, index) => {
    let at = index;
    while (at < lines.length && (BLANK.test(lines[at]) || COMMENT.test(lines[at]))) at += 1;
    return lines[at];
  };

  const entryNames = new Set();
  const slotNames = [];
  for (const each of hunks) {
    for (const run of each.runs) {
      const verdict = judge(each.old.slice(run.start, run.start + run.length), nextAfter(each.old, run.start + run.length));
      if (verdict.problem) return verdict.problem;
      verdict.entries.forEach((name) => entryNames.add(name));
      slotNames.push(...verdict.slots);
    }
  }
  for (const name of slotNames) {
    if (!entryNames.has(name)) return `a cascade slot "${cut(name)}" is deleted but the entry it names is not`;
  }
  return null;
}
// END deletion guard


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
// (a paid model, or one LiteLLM cannot call, under the comment of its own). The lines of the base that may be missing
// are of commented-out entries of two kinds, both read in the base alone: one the run wrote as uncallable, and an older
// chat model whose own comment names, as the version that replaces it, a model the base has no entry of. Either may be
// re-activated: its blank line, its comment and its whole block go, and the active entry of the same name, model and
// mode, with its slot, takes their place. The comment of the second may instead become the one line ADD_NOTE_REPOINTED,
// which names an active chat entry of the same provider, whose catalogue it cites; the entry under it stays as it is, and
// that line routes nothing. An active entry of the base never goes, so the one it names is in the head as well.
// Returns { problem } or { entries: [{ name, commented, windowless, kept, chat }], slots, twinSlots, removed, delta } (how many
// lines of the base are gone, and by how many lines the file grew; "kept" is the day of the note of a person's
// decision above the entry, or null, and "chat" says that it has no mode).
// The same block stands in no other workflow: only the gate asks it. "check_drift_publish_guard.py" holds its
// tables to the builder's, and "check_auto_merge_gate.py" plays it. Keep the markers.
const ADD_ENTRY = /^  (# )?- model_name: ([^\s#]+)\s*$/;
const ADD_FIELD = /^\s+(model|api_key|litellm_credential_name|api_base|mode):\s*(?:"([^"]*)"|(\S+))\s*$/;
const ADD_NAME = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const ADD_NOTE_START = /^  # (?:(?:Proposed|Not routed to: proposed) by the drift run on |Verified by |Paid, from the balance of its provider: )/;
const ADD_NOTE_FREE = /^  # Proposed by the drift run on [0-9]{4}-[0-9]{2}-[0-9]{2}: listed free by "[A-Za-z0-9._\/?=-]+" that day\.$/;
const ADD_NOTE_PAID = /^  # Not routed to: proposed by the drift run on [0-9]{4}-[0-9]{2}-[0-9]{2}, paid: (?!.*[{}])[!-~](?:[ -~]{0,998}[!-~])?\.$/;
// A model a person kept by reacting to its comment on the pull request to verify carries this note instead, active
// or commented out like any other; one a person set aside is the one line ADD_ASIDE, after a blank line, where its
// entry would have gone. Neither can carry a brace, which Jinja would read in a comment of the template.
const ADD_NOTE_VERIFIED = /^  # Verified by [!-~]{1,100} on ([0-9]{4}-[0-9]{2}-[0-9]{2}): [a-z][a-z0-9]{0,30}\/(?!.*[{}])[!-~]{1,200}\.$/;
const ADD_ASIDE = /^  # drift-ignore: [a-z][a-z0-9]{0,30}\/(?!.*[{}])[!-~]{1,200} -- set aside by (?:a person|[A-Za-z0-9-]{1,39}) on [0-9]{4}-[0-9]{2}-[0-9]{2}$/;
const ADD_NOTE_UNCALLABLE = /^  # Not routed to: proposed by the drift run on [0-9]{4}-[0-9]{2}-[0-9]{2}, LiteLLM cannot call it: (?!.*[{}])[!-~](?:[ -~]{0,998}[!-~])?\.$/;
// The comment of an older version: how it opens, and the line the run writes in place of one whose version is gone, with the
// name it gives and the catalogue it cites, which is that of the prefix of the entry's model.
const ADD_REPLACED_OPENING = /^Served, but not routed to: an older (?:version|snapshot) of /;
const ADD_NOTE_REPOINTED = /^  # Served, but not routed to: an older version of its line, replaced by "([a-z0-9]+(?:-[a-z0-9]+)*)", which has at least its context window, image input and tool calls, at prices this one undercuts by less than 10 % \(([a-z0-9.\/-]+), read [0-9]{4}-[0-9]{2}-[0-9]{2} by the drift run\)\.$/;
const ADD_REPLACEMENT_CATALOGUES = { 'vercel_ai_gateway/': 'ai-gateway.vercel.sh/v1/models', 'anthropic/': 'platform.claude.com/docs/en/about-claude/pricing.md' };
// The providers of those whose API costs money: what a version of theirs takes the place of is written otherwise.
const ADD_PAID_PREFIXES = ['anthropic/'];
// The comment above a new paid entry that takes the place of older ones with no person asked, and above each paid one
// it takes the place of. A free one is replaced under ADD_NOTE_REPOINTED.
const ADD_NOTE_REPLACING = /^  # Paid, from the balance of its provider: it (replaces "[a-z0-9]+(?:-[a-z0-9]+)*"(?: and replaces "[a-z0-9]+(?:-[a-z0-9]+)*")*) at prices no higher \(([a-z0-9.\/-]+), read [0-9]{4}-[0-9]{2}-[0-9]{2} by the drift run\)\.$/;
const ADD_NOTE_PAID_REPLACED = /^  # Served, but not routed to: an older version of its line, replaced by "([a-z0-9]+(?:-[a-z0-9]+)*)", which has at least its context window, longest answer, image input and tool calls, (and asks no higher price for input, output or a cache read|at a higher price a person accepted) \(([a-z0-9.\/-]+), read [0-9]{4}-[0-9]{2}-[0-9]{2} by the drift run\)\.$/;
// The settings of "litellm_params" a new entry never copies from the others of its provider.
const ADD_UNCOPIED_SETTINGS = ['model', 'api_key', 'litellm_credential_name', 'api_base', 'extra_headers', 'max_retries', 'num_retries', 'retry_policy', 'allowed_openai_params', 'max_tokens', 'reasoning_effort', 'max_completion_tokens', 'rpm', 'tpm', 'rpd', 'tpd'];
const ADD_ID = /^(?!.*(?:::|\/\/))(?:@cf\/|~)?[A-Za-z0-9][A-Za-z0-9._:\/+~-]{0,198}[A-Za-z0-9]$/;
const ADD_MODES = {
  embedding: 'Embeddings', audio_speech: 'TTS', audio_transcription: 'STT', evaluation: 'Decisions', extraction: 'Extraction',
  realtime: 'LLM', image_generation: 'Images', image_edit: 'Image-Edit', video_generation: 'Videos', rerank: 'Rerank', moderation: 'Moderation', ocr: 'OCR',
};
const ADD_LABELS = [
  'OpenRouter', 'Cerebras', 'SambaNova', 'Gemini', 'Groq', 'Mistral', 'DeepSeek', 'Cloudflare', 'Kilo Gateway', 'NVIDIA',
  'OVHcloud', 'Requesty', 'Z AI', 'Cent AI', 'Aion Labs', 'Vercel AI Gateway', 'Anthropic', 'Voyage AI', 'AxForge', 'Synap', 'BazaarLink', 'MegaNova', 'Typhoon', 'Moondream', 'SEA-LION', 'Inpherio',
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
  '![Synap][badge-Synap]',
  '![BazaarLink][badge-BazaarLink]',
  '![MegaNova][badge-MegaNova]',
  '![Typhoon][badge-Typhoon]',
  '![Moondream][badge-Moondream]',
  '![SEA-LION][badge-SEA_LION]',
  '![Inpherio][badge-Inpherio]',
];
const ADD_ROW_CELLS = [
  'à compléter', 'non fixé : à compléter', 'proposé par la veille en queue de cascade : chiffres, facturation, niveau et place à compléter par une personne',
  'gratuit, lu par la veille sur la page ou dans l\'API de son fournisseur', 'non fixé : la veille ne règle aucun niveau', 'voir la pull request',
  'proposé par la veille en queue de cascade, chiffres dans la pull request : la place se règle à la main si elle doit changer',
  'non mesuré', 'non mesuré : ni Artificial Analysis ni Epoch AI n\'a de chiffre sûr pour lui, donc en queue des membres gratuits de sa cascade',
  'gratuit, vérifié par une personne : voir le commentaire de l\'entrée',
  'au jeton, sur le solde du compte',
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
  'role-play': { en: 'a role-play model', fr: 'un modèle de jeu de rôle' },
  search: { en: 'a search or source-synthesis model', fr: 'un modèle de recherche ou de synthèse de sources' },
  'tool-calls': { en: 'a model that returns tool calls only, never text', fr: "un modèle qui ne renvoie que des appels d'outils, jamais de texte" },
  detector: { en: 'a detector of generated content, deepfakes or other', fr: 'un détecteur (contenu généré, deepfake, ou autre)' },
  classifier: { en: 'a classifier', fr: 'un classifieur' },
  'page-reader': { en: 'an OCR model served on the chat route, which reads a page picture', fr: "un modèle d'OCR servi en chat, qui lit l'image d'une page" },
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
const ADD_FICTION_CASCADE = '- Auto-Fiction:';
const ADD_FICTION_GROUP = 'Fiction';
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
    entry.end = entry.last;
    while (commented && at < end && /^  #( |$)/.test(lines[at])) {
      entry.last = at;
      at += 1;
    }
    entry.uncallable = commented && index >= 2 && lines[index - 2] === '' && ADD_NOTE_UNCALLABLE.test(lines[index - 1]);
    entries.push(entry);
  }
  for (const entry of entries) entry.replaced = addReplacedComment(lines, entries, entry);
  return entries;
};
// The first line of the comment of a commented-out chat entry that names, as the version that replaces it, a model "entries"
// does not hold; null otherwise. That comment is whole and the entry's own (a blank line before it, no line of comment after the
// entry, a name no other entry has), opens like that of an older version, and sets nothing aside and names no other entry.
const addReplacedComment = (lines, entries, entry) => {
  let first = entry.first;
  while (first > 0 && /^  #( |$)/.test(lines[first - 1]) && !ADD_ENTRY.test(lines[first - 1])) first -= 1;
  if (!entry.commented) return null;
  if (entry.fields.mode !== undefined) return null;
  if (entry.last !== entry.end) return null;
  if (lines[first - 1] !== '') return null;
  const prose = lines.slice(first, entry.first).map((line) => line.slice(3).trim()).join(' ');
  if (!ADD_REPLACED_OPENING.test(prose)) return null;
  if (prose.includes('drift-ignore')) return null;
  const replaced = [...prose.matchAll(/replaced by "([^"]*)"/g)].map((m) => m[1]);
  if (replaced.length !== 1) return null;
  if (replaced[0] === entry.name) return null;
  const others = new Set(entries.filter((each) => each !== entry).map((each) => each.name));
  if (others.has(entry.name)) return null;
  if (others.has(replaced[0])) return null;
  if ((prose.match(/[A-Za-z0-9_.-]+/g) ?? []).some((word) => others.has(word.replace(/^\.+|\.+$/g, '')))) return null;
  return first;
};
// The entries that are active in the base and written commented out in the head: those a new version takes the place of.
const addReplacedNames = (baseText, newText) => {
  const lines = new Set(String(newText).split('\n'));
  return new Set((addBaseEntries(String(baseText).split('\n')) ?? [])
    .filter((entry) => !entry.commented && !lines.has(`  - model_name: ${entry.name}`) && lines.has(`  # - model_name: ${entry.name}`))
    .map((entry) => entry.name));
};
// The settings every active entry of the base of one provider and mode holds with the same lines, where there are two at
// least: what the builder copies into a new entry of theirs. A provider is the prefix of its "model:" and its "api_base".
const addCopiedSettings = (lines, entries, prefix, base, mode) => {
  const settingsOf = (entry) => {
    const block = lines.slice(entry.first, entry.end + 1);
    const open = block.indexOf('    litellm_params:');
    const settings = [];
    let current = null;
    for (const line of open < 0 ? [] : block.slice(open + 1)) {
      const head = /^ {6}([A-Za-z_][A-Za-z0-9_]*):.*$/.exec(line);
      if (head) {
        current = ADD_UNCOPIED_SETTINGS.includes(head[1]) ? null : [line];
        if (current) settings.push(current);
      } else if (line.startsWith('       ')) {
        if (current && !line.trimStart().startsWith('#')) current.push(line);
      } else if (!line.startsWith('      #')) break;
    }
    return settings.map((setting) => setting.join('\n'));
  };
  const group = entries.filter((entry) => !entry.commented && `${(entry.fields.model ?? '').split('/')[0]}/` === prefix &&
    entry.fields.api_base === base && entry.fields.mode === mode).map(settingsOf);
  if (group.length < 2) return [];
  return group[0].filter((setting) => group.slice(1).every((other) => other.includes(setting))).flatMap((setting) => setting.split('\n'));
};
// The first line of the comment of an active entry of the base, or null where it is not certainly its own.
const addOwnComment = (lines, entries, entry) => {
  let first = entry.first;
  while (first > 0 && lines[first - 1].startsWith('  #')) first -= 1;
  const next = lines[entry.last + 1] ?? '';
  if (first === entry.first || first === 0 || lines[first - 1] !== '' || (next !== '' && !next.startsWith('{%'))) return null;
  let prose = lines.slice(first, entry.first).map((line) => line.slice(3).trim()).join(' ');
  if (prose.includes('drift-ignore') || prose.includes('====')) return null;
  const others = new Set(entries.filter((each) => each !== entry).map((each) => each.name));
  for (const other of others) {
    const name = `(?<![A-Za-z0-9_.-])${other.replace(/[.]/g, '\\.')}(?![A-Za-z0-9_-])`;
    prose = prose.replace(new RegExp(`replaced by "${name}"|replaces "${name}"|(?:routes (?:API|its) requests|route) to ${name}|nam(?:es?|ing) ${name}(?:, routed above,)? as its replacement`, 'g'), ' ');
  }
  return (prose.match(/[A-Za-z0-9_.-]+/g) ?? []).some((word) => others.has(word.replace(/^\.+|\.+$/g, ''))) ? null : first;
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
  // The cascade of each slot, and the condition it is written under (null for none), in the order of "slots".
  const cascades = [];
  const slotConditions = [];
  // The commented-out entries the run wrote as uncallable, or whose comment names a version that is gone, that the head
  // holds an active entry of the same name for: the blocks it may take out, a blank line, a comment and the entry.
  const claimed = new Map();
  for (const old of bases) {
    if ((old.uncallable || old.replaced !== null) && after.includes(`  - model_name: ${old.name}`)) claimed.set(old.name, old);
  }
  const gone = new Set();
  for (const old of claimed.values()) for (let index = (old.replaced ?? old.first - 1) - 1; index <= old.last; index += 1) gone.add(index);
  const reactivated = new Set();
  // The comments that may be pointed at another version, by their first line in the base, and how many lines those that
  // are lose.
  const stale = new Map(bases.filter((old) => old.replaced !== null).map((old) => [old.replaced, old]));
  let repointed = 0;
  let unsaid = 0;
  let asides = 0;
  // The active entries of the base written commented out, by the first line of their comment, and the commented-out ones
  // whose comment names one of them. What each is pointed at is asked once every new entry is read.
  const replacedNames = addReplacedNames(baseText, newText);
  const swaps = new Map();
  for (const old of bases.filter((each) => replacedNames.has(each.name))) {
    if (old.fields.mode !== undefined) return fail(`${old.name} is commented out and is no chat model`);
    const first = addOwnComment(before, bases, old);
    if (first === null) return fail(`${old.name} is commented out and the comment above it is not certainly its own`);
    swaps.set(first, old);
  }
  const staying = bases.filter((each) => !replacedNames.has(each.name));
  const followers = new Map(staying.filter((each) => each.commented && each.replaced === null)
    .map((old) => [addReplacedComment(before, staying, old), old]).filter(([first]) => first !== null));
  // { old, name } of each comment written, with the name it says replaces the model and, for a paid one, how.
  const pointers = [];
  const olderNote = (line, old) => {
    const prefix = `${(old.fields.model ?? '').split('/')[0]}/`;
    const paid = ADD_PAID_PREFIXES.includes(prefix);
    const found = (paid ? ADD_NOTE_PAID_REPLACED : ADD_NOTE_REPOINTED).exec(line);
    if (!found || found[paid ? 3 : 2] !== ADD_REPLACEMENT_CATALOGUES[prefix]) return null;
    return { old, name: found[1], higher: paid && found[2] === 'at a higher price a person accepted' };
  };
  // Every member line of a replaced entry may be gone.
  before.forEach((line, index) => { if (ADD_MEMBER.test(line) && replacedNames.has(line.slice(10))) gone.add(index); });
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
    if (old !== null && commented) return { problem: `${name} is the name of a commented-out entry this takes out, and is written again commented out` };
    if (old !== null && !ADD_NOTE_FREE.test(note)) return { problem: `the comment above ${name} is not the one the builder writes for a free model, which an entry that is active again has` };
    if (anchor.uncallable) return { problem: `${name} follows an entry this run wrote as uncallable` };
    if (!commented && anchor.commented) return { problem: `${name} is active after an entry that is commented out` };
    const replacing = commented ? null : ADD_NOTE_REPLACING.exec(note);
    if (!replacing && !ADD_NOTE_VERIFIED.test(note) && (commented ? !ADD_NOTE_PAID.test(note) && !ADD_NOTE_UNCALLABLE.test(note) : !ADD_NOTE_FREE.test(note))) return { problem: `the comment above ${name} is not the one the builder writes for ${commented ? 'a paid model or one LiteLLM cannot call' : 'a free model'}` };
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
    if (old !== null && (base ? base[1] : undefined) !== old.fields.api_base) return { problem: `the api_base of ${name} is not the one of the entry it re-activates` };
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
    for (const wanted of addCopiedSettings(before, bases, prefix, base ? base[1] : undefined, own.mode)) {
      if (after[cursor] !== lead + wanted.slice(2)) return { problem: `${name} lacks a setting every entry of its provider holds, or holds it otherwise: ${wanted.trim().slice(0, 80)}` };
      cursor += 1;
    }
    if (old !== null && own.mode !== old.fields.mode) return { problem: `${name} is not of the mode of the entry it re-activates` };
    if (own.mode !== undefined && !Object.hasOwn(ADD_MODES, own.mode)) return { problem: `${name} has a mode the template does not know` };
    const wanted = own.mode === undefined ? 'LLM' : ADD_MODES[own.mode];
    // A commented-out entry written by hand may carry no groups at all: one the builder writes after it routes nothing,
    // and check_compose_template.py holds it to its provider's data group the day it is made active.
    const groupless = commented && anchor.commented && anchor.fields.data === undefined;
    if (!groupless && groups[2] !== anchor.fields.data) return { problem: `${name} is in another data group than the entry it follows` };
    if (groups[1] !== wanted && groups[1] !== anchor.fields.group) return { problem: `${name} is in a type group its mode does not give, and that is not its provider's` };
    if (replacing && (!ADD_PAID_PREFIXES.includes(prefix) || replacing[2] !== ADD_REPLACEMENT_CATALOGUES[prefix])) return { problem: `the comment above ${name} says it replaces a model of a provider that does not charge for one, or cites another catalogue` };
    if (old !== null) reactivated.add(name);
    entries.push({ name, commented, model: model[1], address, windowless: sheet.max_input_tokens !== true, kept, chat: own.mode === undefined, group: groups[1], data: groups[2],
      prefix, base: base ? base[1] : undefined, credential: credential?.[1], key: key?.[1], paidNote: replacing ? [...replacing[1].matchAll(/"([^"]*)"/g)].map((m) => m[1]) : null });
    return { next: cursor };
  };

  // The tail of a cascade: the base line the slot stands before ends the members of an "Auto-..." cascade, and the
  // lines before it down to its heading are members and conditions that close. Returns why not, or null.
  // The cascade a slot written before the base line "at" belongs to: the heading above its members, or null.
  const cascadeOf = (at) => {
    let heading = at - 1;
    while (heading >= 0 && (ADD_MEMBER.test(before[heading]) || ADD_IF.test(before[heading]) || ADD_ENDIF.test(before[heading]))) heading -= 1;
    return heading >= 0 && ADD_CASCADE.test(before[heading]) ? before[heading].trim() : null;
  };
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
    // Where a slot stands in the base, past the members that left the cascade with their entry.
    let end = at;
    while (gone.has(end)) end += 1;
    if (wrapped && slot(index + 1) !== null && after[index + 2] === '{% endif %}') {
      if (!conditions.has(wrapped[1])) return fail(`a slot is written under ${wrapped[1]}, a condition the template does not use`);
      const tail = tailProblem(end);
      if (tail) return fail(tail);
      slots.push(slot(index + 1));
      cascades.push(cascadeOf(end));
      slotConditions.push(wrapped[1]);
      index += 3;
      continue;
    }
    if (slot(index) !== null) {
      const tail = tailProblem(end);
      if (tail) return fail(tail);
      slots.push(slot(index));
      cascades.push(cascadeOf(end));
      slotConditions.push(null);
      index += 1;
      continue;
    }
    while (gone.has(at)) at += 1;
    const swapped = swaps.get(at);
    if (swapped !== undefined && line !== before[at]) {
      const pointer = olderNote(line, swapped);
      if (pointer === null) return fail(`the comment written above ${swapped.name}, commented out, is not the one of a replaced model of its provider`);
      const block = before.slice(swapped.first, swapped.last + 1).map((each) => `  # ${each.slice(2)}`);
      if (block.some((each, offset) => after[index + 1 + offset] !== each)) return fail(`${swapped.name} is changed otherwise than by commenting out its block line for line`);
      pointers.push(pointer);
      swaps.delete(at);
      unsaid += swapped.last + 1 - at;
      at = swapped.last + 1;
      index += 1 + block.length;
      continue;
    }
    const follower = followers.get(at);
    if (follower !== undefined && line !== before[at]) {
      const pointer = olderNote(line, follower);
      if (pointer === null || pointer.higher) return fail(`the comment of ${follower.name} is not the one of an older version of its provider`);
      const named = /replaced by "([^"]*)"/.exec(before.slice(at, follower.first).map((each) => each.slice(3).trim()).join(' '))[1];
      pointers.push({ ...pointer, named });
      followers.delete(at);
      unsaid += follower.first - at;
      at = follower.first;
      index += 1;
      continue;
    }
    const old = stale.get(at);
    const pointed = old === undefined || line === before[at] ? null : ADD_NOTE_REPOINTED.exec(line);
    if (pointed) {
      const prefix = `${(old.fields.model ?? '').split('/')[0]}/`;
      if (pointed[2] !== ADD_REPLACEMENT_CATALOGUES[prefix]) return fail(`the comment of ${old.name} cites a catalogue that is not the one of its provider`);
      const target = bases.find((each) => each.name === pointed[1]);
      if (target === undefined || target.commented || replacedNames.has(target.name)) return fail(`the comment of ${old.name} names ${pointed[1].slice(0, 80)}, which is no active entry of the base`);
      if (target.fields.mode !== undefined || !(target.fields.model ?? '').startsWith(prefix) || target.fields.api_base !== old.fields.api_base) return fail(`the comment of ${old.name} names ${pointed[1].slice(0, 80)}, which is not a chat entry of its provider`);
      repointed += 1;
      unsaid += old.first - at;
      at = old.first;
      index += 1;
      continue;
    }
    if (at < before.length && line === before[at]) {
      at += 1;
      index += 1;
      continue;
    }
    return fail(`line ${index + 1} is neither a line of the base nor one the builder writes: ${line.slice(0, 120)}`);
  }
  while (gone.has(at)) at += 1;
  if (at !== before.length) return fail('a line of the base is changed, moved or missing');
  if ([...claimed.keys()].some((name) => !reactivated.has(name))) return fail('a commented-out block is taken out and not written again as an active entry');
  if (swaps.size > 0) return fail(`${[...swaps.values()][0].name} is commented out under the comment it had`);
  // Each replaced entry names a new one, and each new one is named by those it replaces: by its own note too where that
  // note is what says it costs money. A paid one takes no place under any other note but a person's.
  const took = new Map();
  for (const { old, name, higher, named } of pointers) {
    const entry = entries.find((each) => each.name === name && !each.commented);
    if (entry === undefined || !entry.chat) return fail(`the comment of ${old.name} names ${name.slice(0, 80)}, which is no new active chat entry`);
    const anchored = old.fields;
    if (entry.prefix !== `${(anchored.model ?? '').split('/')[0]}/` || entry.base !== anchored.api_base || entry.credential !== anchored.litellm_credential_name || entry.key !== anchored.api_key) return fail(`${name} is not called the way ${old.name} is`);
    if (higher && entry.kept === null) return fail(`${old.name} is replaced at a higher price with no person's decision above ${name}`);
    if (named !== undefined) {
      if (!pointers.some((each) => each.name === name && each.named === undefined && each.old.name === named)) return fail(`the comment of ${old.name} names ${name}, which does not take the place of the version it named`);
    } else took.set(name, (took.get(name) ?? []).concat([old.name]));
  }
  for (const entry of entries.filter((each) => !each.commented)) {
    const taken = [...(took.get(entry.name) ?? [])].sort();
    if (entry.paidNote !== null && JSON.stringify([...entry.paidNote].sort()) !== JSON.stringify(taken)) return fail(`the comment above ${entry.name} does not name exactly the entries commented out under its name`);
    if (taken.length > 0 && entry.paidNote === null && entry.kept === null && ADD_PAID_PREFIXES.includes(entry.prefix)) return fail(`${entry.name} takes the place of a paid model under a comment that does not say it is paid`);
  }
  if (entries.length === 0 && asides === 0 && repointed === 0) return fail('it adds no entry, sets no model aside and points no comment at another version');
  const active = new Set(entries.filter((each) => !each.commented).map((each) => each.name));
  // A slot in the private twin of a router ("Auto-<router>-private") is the one second slot an entry may have: the twin holds
  // the router's "Private-Data" members alone, so an entry of that group given a slot in a router whose twin the base has is
  // given one in the twin too, under the same condition, and an entry of another group is given none.
  const twinBase = (cascade) => {
    const found = /^- (Auto-[A-Za-z-]+)-private:$/.exec(cascade ?? '');
    return found ? `- ${found[1]}:` : null;
  };
  const twinned = new Set(before.map((line) => /^ {4}- (Auto-[A-Za-z-]+)-private:\s*$/.exec(line)).filter(Boolean).map((m) => `- ${m[1]}:`));
  const plain = slots.filter((name, position) => twinBase(cascades[position]) === null);
  const twins = slots.filter((name, position) => twinBase(cascades[position]) !== null);
  if (new Set(plain).size !== plain.length || new Set(twins).size !== twins.length || slots.some((name) => !active.has(name))) return fail('a slot names an entry that is not a new active one, or names one twice');
  const dataOf = new Map(entries.map((each) => [each.name, each.data]));
  for (const [position, name] of slots.entries()) {
    const base = twinBase(cascades[position]);
    if (base === null) {
      if (twinned.has(cascades[position]) && dataOf.get(name) === 'Private-Data' && !twins.includes(name)) return fail(`the "Private-Data" entry ${name} has a slot in a router whose private twin is given none`);
      continue;
    }
    const at = slots.findIndex((other, where) => other === name && cascades[where] === base);
    if (dataOf.get(name) !== 'Private-Data') return fail(`a slot of a private twin names ${name}, which is not in "Private-Data"`);
    if (at < 0 || slotConditions[at] !== slotConditions[position]) return fail(`a slot of a private twin names ${name}, which has no slot under the same condition in the twin's router`);
  }
  // The group of the router that holds the models kept apart and the cascade of that router agree both ways: a slot of
  // "Auto-Fiction" names an entry of the group "Fiction", and a new active entry of that group has its slot there, so that no
  // model of the general group is routed in the router kept apart and no model kept apart is left reachable by no router.
  const groupOf = new Map(entries.map((each) => [each.name, each.group]));
  const fictionSlots = new Set(slots.filter((name, position) => cascades[position] === ADD_FICTION_CASCADE));
  if ([...fictionSlots].some((name) => groupOf.get(name) !== ADD_FICTION_GROUP)) return fail('a slot of the cascade of Auto-Fiction names an entry that is not in the group Fiction');
  if (entries.some((each) => !each.commented && each.group === ADD_FICTION_GROUP && !fictionSlots.has(each.name))) return fail('an active entry of the group Fiction has no slot in the cascade of Auto-Fiction');
  return { entries: entries.map(({ name, commented, windowless, kept, chat }) => ({ name, commented, windowless, kept, chat })), slots, twinSlots: twins, removed: gone.size + unsaid, delta: after.length - before.length,
    replaced: [...replacedNames], names: [...companionNames(newText)] };
};

// One of the two files beside the template with the rows and declarations of the replaced entries taken out, as a
// deletion takes them: what an addition that replaces them is read against, so that they are to be gone.
const addWithoutReplaced = (path, baseText, found) => {
  const gone = new Set(found.replaced ?? []);
  if (gone.size === 0) return baseText;
  const lines = baseText.split('\n');
  if (path === 'docs/ROUTING.md') {
    const names = new Set([...(found.names ?? []), ...gone]);
    return lines.filter((line) => {
      const named = line.startsWith('|') ? companionMentions(line, names) : [];
      return !(named.length > 0 && named.every((name) => gone.has(name)));
    }).join('\n');
  }
  const taken = new Set(companionUnits(path, lines).units.filter((unit) => gone.has(unit.subject))
    .flatMap((unit) => Array.from({ length: unit.last - unit.first + 1 }, (_, at) => unit.first + at)));
  return lines.filter((_, index) => !taken.has(index)).join('\n');
};

// What an addition may write in the two files beside the template, read whole: only lines of the shape the builder
// writes for one of the slots the template holds, and for a new active chat entry with no slot under the note of a
// person's decision, the declarations of a model called by name, at the end of their table, once each. "found" is
// what additionsProblem returned.
const additionsCompanionProblem = (path, baseText, newText, found) => {
  if (typeof baseText !== 'string' || typeof newText !== 'string') return `${path} is no text`;
  if (baseText.includes('\r') || newText.includes('\r')) return `${path} holds a carriage return`;
  const before = addWithoutReplaced(path, baseText, found).split('\n');
  const after = newText.split('\n');
  const slotted = new Set(found.slots);
  const twinSlotted = new Set(found.twinSlots ?? []);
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
      const found = /^    "([a-z0-9]+(?:-[a-z0-9]+)*)": "the catalogue of ([A-Za-z -]+), read by the drift run that proposed it, states no window: to be read on the provider's page",$/.exec(line);
      return found && ADD_LABELS.includes(found[2]) && windowless.has(found[1]) && slotted.has(found[1]) ? found[1] : null;
    }
    const cells = line.startsWith('| ') && line.endsWith(' |') ? line.slice(2, -2).split(' | ') : null;
    if (!cells || cells.length < 3 || !/^(?:[0-9]{1,4}|—)$/.test(cells[0])) return null;
    const named = /^`([a-z0-9]+(?:-[a-z0-9]+)*)`$/.exec(cells[1]);
    if (!named || !slotted.has(named[1])) return null;
    return cells.slice(2).every((cell) => ADD_PROVIDER_CELLS.includes(cell) || ADD_ROW_CELLS.includes(cell)) ? named[1] : null;
  };
  const declared = new Set();
  // The heading of the section a line stands in: a row is written once to a table, and in the table of a private twin
  // only for an entry given a slot in that twin.
  let section = '';
  for (let index = 0; index < after.length; index += 1) {
    const line = after[index];
    if (line.startsWith('#')) section = line.trimEnd();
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
      const where = close >= 0 ? name : `${section}\u0000${name}`;
      if (seen.has(where)) return `${path} writes a row for ${name} twice`;
      if (close >= 0 && at !== close) return `${path} writes a row of the table of unpublished windows somewhere else than at its end`;
      if (close < 0 && /^### `Auto-[A-Za-z-]+-private`$/.test(section) && !twinSlotted.has(name)) return `${path} writes a row for ${name} in the table of a private twin, which gives it no slot`;
      seen.add(where);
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
  // from it, the figures file the catalogue shows and the history its charts read are the three files
  // the same run rewrites, and they are let through for their identity, not their lines: each must be a file that
  // exists and is changed as text (modified, not added, removed or renamed, and at least one
  // line of it, so that no binary or mode-only change passes), under a cap, whatever lines it
  // gains or loses. What they say is held by the check every pull request runs, which this
  // step has just required green: it refuses a figures file that is not numbers for entries of
  // the template, and a catalogue that is not what the template, the contracts and those
  // figures produce. So what a compromised reader could still do through them is put wrong
  // figures, which reorder the members of the cascades and move nothing else (the order guard holds
  // that), a risk accepted on purpose. The history is the one of the three read further: the check holds its newest
  // point to the sources, and "historyProblem" holds the days before it, which no source can tell again. It changes only
  // when a measure of the catalogue does, so it may be missing where the other two are asked for. The ladder page's data
  // is let through as the catalogue is, and changes only when one of its points does, so it may be missing too. Every
  // count and rule below is of the template's patch alone.
  const generatedNames = [process.env.DRIFT_CATALOG_FILE, process.env.DRIFT_SCORES_FILE, process.env.DRIFT_HISTORY_FILE,
    process.env.DRIFT_LADDER_FILE];
  const historyName = process.env.DRIFT_HISTORY_FILE;
  const optionalNames = [historyName, process.env.DRIFT_LADDER_FILE];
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
  if (adds && companions.some((each) => each.status !== 'modified')) {
    core.notice(`${label} changes ${companionPaths.join(' or ')} otherwise than by putting lines into a file that exists. It is waiting for a human.`);
    return;
  }
  const rewritten = generatedNames.map((name) => generated.filter((each) => each.filename === name));
  if (rewritten.some((same, at) => same.length > 1 || (linksOnly && !optionalNames.includes(generatedNames[at]) && same.length !== 1) ||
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
  if (generated.some((each) => each.filename === historyName)) {
    const historyFlaw = historyProblem(await read(mergeBase, historyName), await read(headSha, historyName), new Date());
    if (historyFlaw) {
      core.notice(`${label} changes ${historyName} otherwise than by writing the point of the day: ${historyFlaw}. It is waiting for a human.`);
      return;
    }
  }
  const baseTemplate = await read(mergeBase);
  const headTemplate = await read(headSha);
  // The order of the cascades, and the rows of the "head" table written from it, are the rules': the check this
  // step requires green, "generate_cascade_order.py --check", holds them to what the rules write. What is asked
  // here is the one thing it cannot, that nothing but the order moved: the same members under the same
  // conditions, less the ones a deletion takes out. Every guard below is then asked of the head with the cascades
  // and the rows put back as the base writes them, and so of a file that holds the same lines in the same places.
  const ordered = orderProblem(baseTemplate, headTemplate, removals, adds, adds ? addReplacedNames(baseTemplate, headTemplate) : new Set());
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
    // What the pull request deletes, as a patch of the whole files: between the base and the head put back in the
    // base's order, a moved line being neither a deletion nor an addition of the model list. Not GitHub's patch, whose
    // three lines of context may not reach the line that tells an entry cut short, past the comments written inside
    // it; GitHub's counts are still compared with it below when nothing moved.
    const patch = deletionPatch(baseTemplate, ordered.rebuilt);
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
    // Lines leave the two files only with the rows of an entry that is replaced.
    if (found.replaced.length === 0 && companions.some((each) => !(each.additions >= 1) || (!reordered(each) && each.deletions !== 0))) {
      core.notice(`${label} changes ${companionPaths.join(' or ')} otherwise than by putting lines into a file that exists. It is waiting for a human.`);
      return;
    }
    for (const each of companions) {
      let headText = await read(headSha, each.filename);
      const headTextRead = headText;
      const baseText = await read(mergeBase, each.filename);
      // The routing document: its rows are the base's, in any order and numbered by the rules, and the rows of the
      // slots the guard above found, which the rules number and fill in as they do for every row.
      if (reordered(each)) {
        const rows = routingOrderProblem(baseText, headText, false, new Set(found.slots), new Set(found.replaced));
        if (rows.problem) {
          core.notice(`${label} does more to ${each.filename} than write its rows in another order and add those of its slots: ${rows.problem}. It is waiting for a human.`);
          return;
        }
        headText = rows.rebuilt;
      }
      // A routing document whose rows only moved gains no row: the figures of the day reordered a cascade while the
      // additions route nothing into a router it has a table for (every one of them commented out, say).
      // The same of a file that only loses the rows of the replaced entries.
      const kept = addWithoutReplaced(each.filename, baseText, found);
      const onlyMoved = headText === kept && (kept !== baseText || (reordered(each) && headTextRead !== baseText));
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
