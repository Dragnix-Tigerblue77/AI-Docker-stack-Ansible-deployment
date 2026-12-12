// SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
// SPDX-License-Identifier: AGPL-3.0-only
//
// The script of the step "Open, update or close the issue of the free providers to examine" of
// "free_provider_watch.yml". The workflow checks this directory out and its step loads this file and runs the
// function it exports. The body is not indented under the function: its multi-line strings would carry the
// indentation into the texts they write.
module.exports = async ({ github, context, core, getOctokit }) => {
// BEGIN watch
// The public list is read as data: a provider is kept only in the shape checked below, and the issue quotes
// nothing of it but its identifier and two words of a fixed alphabet, so no text of the list reaches the issue.
// "check_free_provider_watch.py" plays this code against made-up lists and issues; keep the markers.
const { owner, repo } = context.repo;
const SOURCE = 'https://freellmapihub.com/providers.json';
const PAGE = 'https://freellmapihub.com/p/';
const WATCHED = '.github/free_provider_watch.json';
const marker = '<!-- free-provider-watch -->';
const title = 'Fournisseurs gratuits à examiner';
const assignee = 'tigerblue77';
const SLUG = /^[a-z0-9][a-z0-9-]{0,59}$/;
const WORD = /^[a-z][a-z-]{0,29}$/;
const MAX_BYTES = 5 * 1024 * 1024;
const MAX_PROVIDERS = 2000;
const FIELDS = ['category', 'free_type', 'card_required'];

const fail = (message) => {
  core.setFailed(message);
  return null;
};
// One provider of the list, or of the watched file, reduced to the three fields compared; null when its shape is
// not the one this step knows.
const shape = (each) => {
  if (!each || typeof each !== 'object') return null;
  const card = each.card_required ?? null;
  const word = (value) => value === null || value === undefined || (typeof value === 'string' && WORD.test(value));
  if (!word(each.category) || !word(each.free_type) || ![true, false, null].includes(card)) return null;
  return { category: each.category ?? null, free_type: each.free_type ?? null, card_required: card };
};

let text;
try {
  const answer = await fetch(SOURCE, { redirect: 'error', signal: AbortSignal.timeout(60000) });
  if (!answer.ok) throw new Error(`HTTP ${answer.status}`);
  if (Number(answer.headers.get('content-length') ?? 0) > MAX_BYTES) throw new Error('larger than 5 MiB');
  text = await answer.text();
} catch (error) {
  return fail(`The list of free providers could not be read at ${SOURCE}: ${String(error?.message ?? error).slice(0, 200)}. Nothing was changed.`);
}
if (text.length > MAX_BYTES) return fail(`The list at ${SOURCE} is larger than 5 MiB. Nothing was changed.`);
let listed;
try {
  listed = JSON.parse(text);
} catch {
  return fail(`The list at ${SOURCE} is not JSON. Nothing was changed.`);
}
if (!listed || !Array.isArray(listed.providers) || listed.providers.length === 0 || listed.providers.length > MAX_PROVIDERS) {
  return fail(`The list at ${SOURCE} holds no "providers" array of 1 to ${MAX_PROVIDERS} entries. Nothing was changed.`);
}
const current = new Map();
for (const [index, each] of listed.providers.entries()) {
  const kept = shape(each);
  if (!kept || typeof each.slug !== 'string' || !SLUG.test(each.slug) || current.has(each.slug)) {
    return fail(`Provider ${index} of the list at ${SOURCE} is not in the shape this step reads (an identifier of lowercase letters, digits and dashes, given once, a category and a type of offer in lowercase words, a card required or not). Nothing was changed.`);
  }
  current.set(each.slug, kept);
}

const { data: file } = await github.rest.repos.getContent({ owner, repo, path: WATCHED, ref: context.sha });
let watched;
try {
  watched = JSON.parse(Buffer.from(file.content, 'base64').toString('utf8'));
} catch {
  return fail(`${WATCHED} is not JSON: "check_free_provider_watch.py" says why.`);
}
if (!watched || typeof watched !== 'object' || Array.isArray(watched) ||
    Object.entries(watched).some(([slug, each]) => !SLUG.test(slug) || !shape(each))) {
  return fail(`${WATCHED} is not in the shape "check_free_provider_watch.py" holds it to.`);
}

const fresh = [...current.keys()].filter((slug) => current.get(slug).category === 'ongoing' && !Object.hasOwn(watched, slug)).sort();
const moved = Object.keys(watched).filter((slug) => current.has(slug) && FIELDS.some((field) => (watched[slug][field] ?? null) !== current.get(slug)[field])).sort();
const gone = Object.keys(watched).filter((slug) => !current.has(slug)).sort();

const issues = await github.paginate(github.rest.issues.listForRepo, {
  owner, repo, state: 'all', per_page: 100,
});
const existing = issues
  .filter((issue) => !issue.pull_request &&
    issue.user?.login === 'github-actions[bot]' &&
    issue.title === title &&
    (issue.body ?? '').includes(marker))
  .sort((a, b) => a.number - b.number)[0];
const link = `${context.serverUrl}/${owner}/${repo}/actions/runs/${context.runId}`;
const day = new Date().toISOString().slice(0, 10);

if (fresh.length === 0 && moved.length === 0 && gone.length === 0) {
  if (existing && existing.state === 'open') {
    await github.rest.issues.createComment({
      owner, repo, issue_number: existing.number,
      body: `Fermée par le workflow : l'exécution du ${day} (${link}) ne trouve plus aucun fournisseur à examiner. Elle se rouvrira quand la liste en nommera un nouveau.`,
    });
    await github.rest.issues.update({
      owner, repo, issue_number: existing.number, state: 'closed', state_reason: 'completed',
    });
    core.notice(`Nothing left to examine: #${existing.number} closed.`);
  } else {
    core.notice('Nothing to examine, and no issue is open: nothing to do.');
  }
  return;
}

const code = (value) => (value === null ? '—' : `\`${value}\``);
const card = (value) => ({ true: 'oui', false: 'non', null: '?' })[String(value)];
const name = (slug) => `[\`${slug}\`](${PAGE}${slug})`;
const said = (each) => `${code(each.category)}, ${code(each.free_type)}, carte : ${card(each.card_required)}`;
const body = [
  marker,
  '',
  `La liste publique des paliers gratuits [freellmapihub.com](https://freellmapihub.com/), lue par l'[exécution du ${day}](${link}) du workflow \`.github/workflows/free_provider_watch.yml\`, nomme des fournisseurs que le registre n'a pas encore lus, ou dont l'offre a changé depuis qu'il les a lus. Ce que la liste dit n'est pas une preuve : chaque fournisseur se lit sur ses propres pages, comme le registre le demande.`,
  ...(fresh.length > 0
    ? [
      '',
      '## Jamais examinés, avec une offre qui dure',
      '',
      '| Fournisseur | Type d\'offre | Carte |',
      '| --- | --- | --- |',
      ...fresh.map((slug) => `| ${name(slug)} | ${code(current.get(slug).free_type)} | ${card(current.get(slug).card_required)} |`),
    ]
    : []),
  ...(moved.length > 0
    ? [
      '',
      '## Offre changée depuis la lecture du registre',
      '',
      '| Fournisseur | Lu par le registre | Maintenant |',
      '| --- | --- | --- |',
      ...moved.map((slug) => `| ${name(slug)} | ${said(watched[slug])} | ${said(current.get(slug))} |`),
    ]
    : []),
  ...(gone.length > 0
    ? [
      '',
      '## Retirés de la liste',
      '',
      'La liste ne les nomme plus, ce qui peut vouloir dire que leur offre a pris fin.',
      '',
      ...gone.map((slug) => `- \`${slug}\``),
    ]
    : []),
  '',
  '## Ce qu\'il faut faire',
  '',
  `Pour chacun : lire ses pages (offre, limites, conditions, données), écrire son verdict dans \`docs/PROVIDERS.md\`, ou dans \`docs/GATEWAY.md\` pour la voix et l'OCR, et le router s'il passe ; puis écrire dans \`${WATCHED}\` son identifiant, le fichier qui le nomme et ce que la liste dit de lui ce jour-là. Un fournisseur retiré de la liste en sort aussi.`,
  '',
  'Ce texte est réécrit à chaque exécution, chaque semaine, et l\'issue se ferme d\'elle-même à la première qui ne trouve plus rien.',
  '',
].join('\n');
if (existing) {
  await github.rest.issues.update({
    owner, repo, issue_number: existing.number, title, body, state: 'open',
  });
  await github.rest.issues.addAssignees({
    owner, repo, issue_number: existing.number, assignees: [assignee],
  });
  core.notice(`The free providers to examine are listed in #${existing.number}.`);
} else {
  const { data: created } = await github.rest.issues.create({
    owner, repo, title, body, assignees: [assignee],
  });
  core.notice(`The free providers to examine are listed in the new issue #${created.number}.`);
}
// END watch
};
