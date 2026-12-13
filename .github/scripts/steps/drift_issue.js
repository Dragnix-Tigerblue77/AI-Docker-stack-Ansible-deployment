// SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
// SPDX-License-Identifier: AGPL-3.0-only
//
// The script of the step "Open, update or close the issue of the unreadable catalogues" of "LiteLLM_model_drift.yml".
// The workflow checks this directory out and its step loads this file and runs the function it exports. The body
// is not indented under the function: its multi-line strings would carry the indentation into the texts they write.
module.exports = async ({ github, context, core, getOctokit }) => {
// BEGIN issue
// Opened or updated for one thing only, a catalogue still unreadable at the day's last
// scheduled attempt, or a "read" job cut off before it wrote a status at that attempt, and
// closed by the first run that reads every catalogue. Its text is
// made here, from what is checked first: a provider of the table, a class of the five, the
// times the gate read from GitHub. "check_drift_publish_guard.py" plays this code against
// made-up issues; keep the markers.
const { owner, repo } = context.repo;
const marker = '<!-- LiteLLM-model-drift -->';
const title = 'Catalogue de fournisseur illisible pour la liste de modèles LiteLLM';
// The title the issue had while it reported every drift: one still open is closed by the
// first run that reads every catalogue, or taken over.
const titles = [title, 'Dérive de la liste de modèles LiteLLM'];
const assignee = 'tigerblue77';
const PROVIDERS = {
  openrouter: 'OpenRouter', cerebras: 'Cerebras', sambanova: 'SambaNova', gemini: 'Gemini',
  groq: 'Groq', mistral: 'Mistral', deepseek: 'DeepSeek', cloudflare: 'Cloudflare', kilo: 'Kilo Gateway',
  nvidia: 'NVIDIA', ovhcloud: 'OVHcloud', requesty: 'Requesty', zai: 'Z AI', centai: 'Cent AI', aionlabs: 'Aion Labs', voyageai: 'Voyage AI', axforge: 'AxForge', synap: 'Synap', bazaarlink: 'BazaarLink', meganova: 'MegaNova', typhoon: 'Typhoon', moondream: 'Moondream', sealion: 'SEA-LION', inpherio: 'Inpherio',
  vercel: 'Vercel AI Gateway', anthropic: 'Anthropic',
};
const CLASSES = {
  '3xx': 'HTTP 3xx : une redirection, que le contrôle ne suit jamais puisque la clé voyage dans les en-têtes',
  '4xx': 'HTTP 4xx : la requête est refusée, en général pour une clé invalide, expirée ou révoquée (Gemini répond 400 à une clé invalide)',
  '5xx': 'HTTP 5xx : une erreur du fournisseur',
  network: 'aucune réponse : une erreur de réseau ou un délai dépassé',
  answer: 'une réponse illisible : pas du JSON, vide de liste, ou d\'une forme que le contrôle ne lit pas (la page des modèles de Vercel comprise)',
};
const status = process.env.DRIFT_STATUS;
const readResult = process.env.READ_RESULT;
// The "read" job ended without a status: cancelled, timed out or crashed before its script
// wrote one, so no catalogue was read at all.
const cutOff = readResult !== 'success';
if (!['success', 'failure', 'cancelled'].includes(readResult) || (cutOff && (status !== '' || (process.env.UNREADABLE ?? '') !== ''))) {
  core.setFailed(`The read job ended "${readResult}" with the status "${status}", which do not agree: there is no report to trust.`);
  return;
}
const words = (text) => (text ?? '').trim().split(/\s+/).filter(Boolean);
const unread = [];
for (const word of words(process.env.UNREADABLE)) {
  const match = /^([a-z]+):([0-9a-z]+)$/.exec(word);
  if (!match || !Object.hasOwn(PROVIDERS, match[1]) || !Object.hasOwn(CLASSES, match[2]) ||
      unread.some((each) => each.provider === match[1])) {
    core.setFailed(`The drift check named "${word.slice(0, 60)}" as a catalogue it could not read, which is no provider and class this step knows: there is no report to trust.`);
    return;
  }
  unread.push({ provider: match[1], kind: match[2] });
}
if (!cutOff && (!['0', '1', '2'].includes(status) || (status === '2') !== (unread.length > 0))) {
  core.setFailed(`The drift check reported the status "${status}" and ${unread.length} catalogue(s) it could not read, which do not agree: there is no report to trust.`);
  return;
}
const earlier = words(process.env.EARLIER);
if (earlier.some((time) => !/^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$/.test(time))) {
  core.setFailed('The gate handed over a time of an earlier attempt that is no time: there is no report to trust.');
  return;
}

const issues = await github.paginate(github.rest.issues.listForRepo, {
  owner, repo, state: 'all', per_page: 100,
});
const existing = issues
  .filter((issue) => !issue.pull_request &&
    issue.user?.login === 'github-actions[bot]' &&
    titles.includes(issue.title) &&
    (issue.body ?? '').includes(marker))
  .sort((a, b) => a.number - b.number)[0];
const link = `${context.serverUrl}/${owner}/${repo}/actions/runs/${context.runId}`;
const day = new Date().toISOString().slice(0, 10);

if (unread.length === 0 && !cutOff) {
  if (existing && existing.state === 'open') {
    await github.rest.issues.createComment({
      owner, repo, issue_number: existing.number,
      body: `Fermée par le workflow : l'exécution du ${day} (${link}) a lu le catalogue de chaque fournisseur. Elle se rouvrira si une prochaine exécution ne peut toujours pas en lire un à sa dernière tentative.`,
    });
    await github.rest.issues.update({
      owner, repo, issue_number: existing.number, state: 'closed', state_reason: 'completed',
    });
    core.notice(`Every catalogue was read: #${existing.number} closed.`);
  } else {
    core.notice('Every catalogue was read, and no issue is open: nothing to do.');
  }
  return;
}
const what = cutOff
  ? 'The read job was cut off before it read a catalogue'
  : `${unread.map((each) => PROVIDERS[each.provider]).join(', ')} could not be read`;
if (process.env.LAST_ATTEMPT !== 'true') {
  core.warning(context.eventName === 'schedule'
    ? `${what}: the next attempt, two hours from now, reads every catalogue again, and only the last one of the day opens the issue.`
    : `${what}: a run started by hand opens no issue, and its summary says what failed.`);
  return;
}

const body = [
  marker,
  '',
  ...(cutOff
    ? [
      `Le workflow \`.github/workflows/LiteLLM_model_drift.yml\` n'a lu aucun catalogue à la dernière tentative du jour, l'[exécution du ${day}](${link}) : son job de lecture s'est terminé \`${readResult}\` avant d'avoir rendu un résultat (délai dépassé, annulation ou plantage du script). Le journal de ce job dit où.`,
    ]
    : [
      `Le workflow \`.github/workflows/LiteLLM_model_drift.yml\` n'a pas pu lire le catalogue de ces fournisseurs à la dernière tentative du jour, l'[exécution du ${day}](${link}) :`,
      '',
      '| Fournisseur | Échec |',
      '| --- | --- |',
      ...unread.map((each) => `| ${PROVIDERS[each.provider]} | ${CLASSES[each.kind]} |`),
    ]),
  '',
  earlier.length > 0
    ? `Les tentatives précédentes du jour n'avaient pas pu lire un catalogue non plus ; elles ont démarré à ${earlier.map((time) => `\`${time}\``).join(', ')} (UTC).`
    : 'Aucune tentative précédente du jour n\'a laissé de résultat.',
  '',
  'Tant qu\'un catalogue n\'est pas lu, rien n\'est supprimé pour son fournisseur, et les pull requests qui en dépendent restent ouvertes ; le reste de l\'exécution se fait comme les autres exécutions, et son résumé donne le rapport entier. Une clé qui manque n\'ouvre pas cette issue : le résumé la dit « non couverte ».',
  '',
  'Ce texte est réécrit chaque jour où la dernière tentative échoue encore, et l\'issue se ferme d\'elle-même à la première exécution qui lit le catalogue de chaque fournisseur.',
  '',
].join('\n');
if (existing) {
  await github.rest.issues.update({
    owner, repo, issue_number: existing.number, title, body, state: 'open',
  });
  await github.rest.issues.addAssignees({
    owner, repo, issue_number: existing.number, assignees: [assignee],
  });
  core.notice(`The unreadable catalogues are reported in #${existing.number}.`);
} else {
  const { data: created } = await github.rest.issues.create({
    owner, repo, title, body, assignees: [assignee],
  });
  core.notice(`The unreadable catalogues are reported in the new issue #${created.number}.`);
}
// END issue
};
