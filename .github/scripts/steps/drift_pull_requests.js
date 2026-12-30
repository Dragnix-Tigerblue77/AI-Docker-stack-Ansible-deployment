// SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
// SPDX-License-Identifier: AGPL-3.0-only
//
// The script of the step "Open, update or close the drift pull requests" of "LiteLLM_model_drift.yml".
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
const fs = require('fs');
const { owner, repo } = context.repo;
const baseBranch = 'main';
const template = 'templates/LiteLLM_config.yaml.j2';
const catalog = 'docs/CATALOG.md';
const scores = 'docs/catalog_scores.json';
const history = 'docs/catalog_history.json';
// The data the ladder page draws, which the generator writes with the catalogue.
const ladder = 'docs/ladder.json';
// The three files that name entries besides the template: the deletions take the lines of the entries they
// delete out of them (the companion guard below), and the additions write rows into the first and, for a
// window no catalogue states or a model called by name, into the check that holds the template to it.
const routingDocument = 'docs/ROUTING.md';
const contracts = '.github/LiteLLM_router_contracts.yaml';
const composeCheck = '.github/scripts/check_compose_template.py';
// The catalogue and the figures file are text, a few hundred lines each; a file past this is not that.
const CATALOG_MAX_BYTES = 1000000;
// The history keeps a point for every day a measure changed, for up to ten years: a few megabytes at most.
const HISTORY_MAX_BYTES = 16000000;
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

// The history the other job wrote beside a catalogue, when it wrote one: it is written only when a measure of the catalogue
// changed. Pushed when it is a history of a size a history has that keeps every day of main's but the newest, which the
// gate asks too ("historyProblem"); the check that runs on the pull request holds the newest point to the sources. It is
// read raw, since a file past a megabyte comes with no content otherwise, and it is missing from main only until the
// first one is merged.
const handedHistory = async (path, baseRef) => {
  if (!fs.existsSync(path)) return { files: [] };
  const text = fs.readFileSync(path, 'utf8');
  if (!text) return { problem: 'it is empty' };
  if (Buffer.byteLength(text, 'utf8') > HISTORY_MAX_BYTES) return { problem: `it is longer than ${HISTORY_MAX_BYTES} bytes` };
  let baseText = null;
  try {
    ({ data: baseText } = await github.rest.repos.getContent({ owner, repo, path: history, ref: baseRef, mediaType: { format: 'raw' } }));
  } catch (error) {
    if (error.status !== 404) throw error;
  }
  const days = historyDays(text, 'handed');
  const flaw = typeof days === 'string' ? days : baseText === null ? null : historyProblem(baseText, text, new Date());
  return flaw ? { problem: flaw } : { files: [[history, text]] };
};

// The ladder page's data the other job wrote beside a catalogue, when one of its points moved. Its content is the
// generator's to hold, which the check that runs on the pull request does; this step bounds it and asks a JSON object,
// as of the figures.
const handedLadder = (path) => {
  if (!fs.existsSync(path)) return { files: [] };
  const text = fs.readFileSync(path, 'utf8');
  const flaw = scoresProblem(text);
  return flaw ? { problem: flaw } : { files: [[ladder, text]] };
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
  ovhcloud: { prefix: 'openai/', label: 'OVHcloud', free: 'oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions', keyless: true, data: 'Private-Data', cell: '![OVHcloud AI Endpoints][badge-OVHcloud]' },
  requesty: { prefix: 'openai/', label: 'Requesty', free: 'router.eu.requesty.ai/v1/models', data: 'Public-Data-Only', cell: '![Requesty][badge-Requesty]' },
  zai: { prefix: 'zai/', label: 'Z AI', free: 'docs.z.ai/guides/overview/pricing.md', data: 'Public-Data-Only', cell: '![Z AI][badge-Zai]' },
  centai: { prefix: 'openai/', label: 'Cent AI', data: 'Public-Data-Only', cell: '![Cent AI][badge-Cent_AI]' },
  aionlabs: { prefix: 'openai/', label: 'Aion Labs', group: 'Fiction', data: 'Private-Data', cell: '![Aion Labs][badge-Aion_Labs]' },
  vercel: { prefix: 'vercel_ai_gateway/', label: 'Vercel AI Gateway', free: 'vercel.com/ai-gateway/models?freeTier=true', data: 'Public-Data-Only', cell: '![Vercel AI Gateway][badge-Vercel_AI_Gateway]' },
  anthropic: { prefix: 'anthropic/', label: 'Anthropic', data: 'Private-Data', cell: '![Anthropic][badge-Anthropic]' },
  voyageai: { prefix: 'voyage/', label: 'Voyage AI', data: 'Public-Data-Only', cell: '![Voyage AI][badge-Voyage_AI]' },
  axforge: { prefix: 'openai/', label: 'AxForge', free: 'axforge.ai/pricing/', data: 'Private-Data', cell: '![AxForge][badge-AxForge]' },
  synap: { prefix: 'openai/', label: 'Synap', free: 'synap402.com/free.html', data: 'Public-Data-Only', cell: '![Synap][badge-Synap]' },
  bazaarlink: { prefix: 'openai/', label: 'BazaarLink', free: 'api.bazaarlink.ai/v1/models', data: 'Public-Data-Only', cell: '![BazaarLink][badge-BazaarLink]' },
  meganova: { prefix: 'openai/', label: 'MegaNova', free: 'api.meganova.ai/v1/models', data: 'Public-Data-Only', cell: '![MegaNova][badge-MegaNova]' },
  typhoon: { prefix: 'openai/', label: 'Typhoon', free: 'api.opentyphoon.ai/v1/models', data: 'Public-Data-Only', cell: '![Typhoon][badge-Typhoon]' },
  moondream: { prefix: 'openai/', label: 'Moondream', free: 'moondream.ai/pricing', data: 'Public-Data-Only', cell: '![Moondream][badge-Moondream]' },
  sealion: { prefix: 'openai/', label: 'SEA-LION', free: 'docs.sea-lion.ai/overview/readme/faq.md', data: 'Public-Data-Only', cell: '![SEA-LION][badge-SEA_LION]' },
  inpherio: { prefix: 'openai/', label: 'Inpherio', free: 'inpherio.co.uk/free-models', data: 'Public-Data-Only', cell: '![Inpherio][badge-Inpherio]' },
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
// provider's members are written under in a cascade (null for a provider that needs no key). "twin" is the private twin
// of a router, which holds its "Private-Data" members alone: an entry of that group is given a slot there too.
const ADDITION_ROUTERS = {
  'flash-lite': { name: 'Auto-Flash-Lite', twin: 'flash-lite-private' },
  'flash-lite-private': { name: 'Auto-Flash-Lite-private' },
  stt: { name: 'Auto-STT', providers: ['groq', 'gemini', 'meganova'] },
  tts: { name: 'Auto-TTS', providers: ['gemini'] },
  decision: { name: 'Auto-Decision', providers: ['cloudflare'], members: ['gemini', 'openrouter', 'vercel'] },
  extraction: { name: 'Auto-Extraction', providers: ['cloudflare'] },
  rerank: { name: 'Auto-Rerank', providers: ['voyageai', 'axforge'], members: ['vercel'] },
  fiction: { name: 'Auto-Fiction', providers: ['aionlabs', 'meganova'] },
  paid: { name: 'Auto-Paid', providers: ['anthropic'] },
  image: { name: 'Auto-Image', providers: ['vercel'], keylessMembers: true },
  image_edit: { name: 'Auto-Image-Edit', providers: ['vercel'] },
};
const ADDITION_ROUTER_OF_USAGE = { chat: 'flash-lite', speech: 'tts', transcription: 'stt', decision: 'decision', extraction: 'extraction', rerank: 'rerank', image: 'image', image_edit: 'image_edit' };
const ADDITION_SLOT_CONDITIONS = {
  gemini: 'has.Gemini', mistral: 'has.Mistral', groq: 'has.Groq', openrouter: 'has.OpenRouter', deepseek: 'has.DeepSeek',
  cloudflare: 'has.Cloudflare', zai: 'has.Zai', requesty: 'has.Requesty', nvidia: 'has.NVIDIA', centai: 'has.Cent_AI',
  aionlabs: 'has.Aion_Labs', vercel: 'has.Vercel_AI_Gateway', anthropic: 'has.Anthropic', axforge: 'has.AxForge', synap: 'has.Synap', bazaarlink: 'has.BazaarLink', meganova: 'has.MegaNova', typhoon: 'has.Typhoon', moondream: 'has.Moondream', sealion: 'has.SEA_LION', inpherio: 'has.Inpherio', voyageai: 'has.Voyage_AI', kilo: null, ovhcloud: null, omniroute: null,
};
const slotRouter = (provider, usage) => {
  if (provider === 'aionlabs') return usage === 'chat' ? 'fiction' : null;
  if (provider === 'anthropic') return usage === 'chat' ? 'paid' : null;
  return Object.hasOwn(ADDITION_ROUTER_OF_USAGE, usage) ? ADDITION_ROUTER_OF_USAGE[usage] : null;
};
const slotRefusal = (provider, usage, held = null) => {
  const router = held ?? slotRouter(provider, usage);
  if (router === null) return null;
  const providers = ADDITION_ROUTERS[router].providers;
  if (providers !== undefined && !ADDITION_ROUTERS[router].keylessMembers && !providers.includes(provider) && !(ADDITION_ROUTERS[router].members ?? []).includes(provider)) return `${provider} is not one of the providers of the ${ADDITION_ROUTERS[router].name} router, which exists only when one of them has a key`;
  if (!Object.hasOwn(ADDITION_SLOT_CONDITIONS, provider)) return `${provider} has no key variable to write a slot under`;
  return null;
};
const slotLines = (provider, router, name) => {
  const condition = ADDITION_SLOT_CONDITIONS[provider];
  const providers = ADDITION_ROUTERS[router].providers;
  if (condition === null || (providers !== undefined && providers.length === 1 && providers[0] === provider && !ADDITION_ROUTERS[router].keylessMembers && ADDITION_ROUTERS[router].members === undefined && router !== 'paid')) return [`        - ${name}`];
  return [`{% if ${condition} %}`, `        - ${name}`, '{% endif %}'];
};
// The row of a router in the template's "head" table, completed for the providers that have a member of its cascade:
// the first member of a provider the row has no term for is written with "'name' if has.Key else", before the row's
// last alternative, which must be "false" (a row that ends in a model needs none: the router exists whatever the
// keys), and the first member that needs no key, its key null, takes the place of that "false", no member written after it
// being ever the first; a file with no head table has nothing to complete. "terms" is { router: [[key, name]] } in the order the slots were written. Returns { text } or { problem }.
const ADDITION_HEAD_BLOCK = /\{%-?\s*set\s+head\s*=\s*\{([\s\S]*?)\}\s*-?%\}/;
const ADDITION_HEAD_ROW = /^([ \t]*)'([^']+)'[ \t]*:[ \t]*((?:'[^']+'[ \t]+if[ \t]+has\.\w+[ \t]+else[ \t]+)*(?:'[^']+'|false))(,?)[ \t]*$/;
// The rows of the "head" table as { index, chain }; none where there is no table.
const additionHeadRows = (lines) => {
  const text = lines.join('\n');
  const block = ADDITION_HEAD_BLOCK.exec(text);
  if (!block) return [];
  const first = text.slice(0, block.index + block[0].indexOf('{', block[0].indexOf('=')) + 1).split('\n').length - 1;
  return block[1].split('\n').flatMap((row, offset) => {
    const parsed = ADDITION_HEAD_ROW.exec(row);
    return parsed ? [{ index: first + offset, router: parsed[2], chain: parsed[3] }] : [];
  });
};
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
    let last = 'false';
    for (const [key, name] of written) {
      if (key === null) {
        last = `'${name}'`;
        break;
      }
      if (present.has(key)) continue;
      present.add(key);
      fresh += `'${name}' if has.${key} else `;
    }
    lines[row.line] = `${row.lead}'${router}': ${row.chain.slice(0, -'false'.length)}${fresh}${last}${row.comma}`;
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
const ADDITION_TABLE_ROUTERS = ['flash-lite', 'flash-lite-private', 'fiction', 'paid'];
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
const ADDITION_PAID_BILLING = 'au jeton, sur le solde du compte';
const ADDITION_SHEET_FIELDS = ['max_input_tokens', 'max_output_tokens', 'supports_vision'];
// A sheet as a catalogue states it of a text model: one to three of its fields, the counts positive whole
// numbers of at most twelve digits and the image flag a boolean.
const sheetFits = (sheet) => sheet !== null && typeof sheet === 'object' && !Array.isArray(sheet) &&
  Object.keys(sheet).length > 0 && Object.keys(sheet).every((field) => ADDITION_SHEET_FIELDS.includes(field) &&
    (field === 'supports_vision' ? typeof sheet[field] === 'boolean'
      : Number.isInteger(sheet[field]) && sheet[field] >= 1 && sheet[field] <= 999999999999));
// The keys an item may carry beside its provider, its id and its name, and the limits a provider's page states of a
// model, in the order its entries write them: one to four, each a positive whole number of at most twelve digits.
const ADDITION_ITEM_KEYS = ['id', 'name', 'provider', 'usage', 'sheet', 'paid', 'limits', 'unmeasured', 'uncallable', 'reactivate', 'repoint', 'verified', 'dropped', 'specialised', 'replaces', 'repoints', 'dearer'];
// What an item that re-activates an entry may carry: "reactivate" is true for one this run wrote as uncallable, and
// "replaced" for an older chat model whose comment names a version the file no longer has, written as any ready model is.
const ADDITION_REPLACED = 'replaced';
const ADDITION_REACTIVATED_KEYS = new Map([
  [true, ['id', 'name', 'provider', 'usage', 'reactivate']],
  [ADDITION_REPLACED, ['id', 'name', 'provider', 'reactivate', 'sheet', 'unmeasured']],
]);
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
  'role-play': { en: 'a role-play model', fr: 'un modèle de jeu de rôle' },
  search: { en: 'a search or source-synthesis model', fr: 'un modèle de recherche ou de synthèse de sources' },
  'tool-calls': { en: 'a model that returns tool calls only, never text', fr: "un modèle qui ne renvoie que des appels d'outils, jamais de texte" },
  detector: { en: 'a detector of generated content, deepfakes or other', fr: 'un détecteur (contenu généré, deepfake, ou autre)' },
  classifier: { en: 'a classifier', fr: 'un classifieur' },
  'page-reader': { en: 'an OCR model served on the chat route, which reads a page picture', fr: "un modèle d'OCR servi en chat, qui lit l'image d'une page" },
  specialised: { en: 'a model its card says is specialised', fr: 'un modèle que sa fiche dit spécialisé' },
};
// The kinds a router of their own holds: such an item is written in that router's group and given a slot in its cascade, and
// is modelled on the provider's last active entry of that group, instead of being called by name.
const ADDITION_SPECIALISED_GROUPS = { 'role-play': 'Fiction' };
const ADDITION_SPECIALISED_ROUTERS = { 'role-play': 'fiction' };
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
const ADDITION_BASE = /^(?:https:\/\/[a-z0-9.-]+(?::[0-9]{1,5})?|http:\/\/egress_relay:8080)(?:\/[A-Za-z0-9._-]+)*\/?$/;
const ADDITION_DATE = /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/;
// The reason an item of a provider recorded as paid carries, written in a comment: one line of printable ASCII
// with no brace, since the template is Jinja and a comment of it is read as such.
const ADDITION_PAID = /^(?!.*[{}])[!-~](?:[ -~]{0,998}[!-~])?$/;
// The comment this run writes above an entry it wrote as uncallable, and the only one whose entry it re-activates.
const ADDITION_UNCALLABLE_NOTE = /^  # Not routed to: proposed by the drift run on [0-9]{4}-[0-9]{2}-[0-9]{2}, LiteLLM cannot call it: [!-~](?:[ -~]*[!-~])?\.$/;
// How the comment of an older version opens, and the providers whose catalogue states all that such a version is compared
// with a newer one on: the comment this run writes in place of one whose version is gone cites it.
const ADDITION_REPLACED_OPENING = /^Served, but not routed to: an older (?:version|snapshot) of /;
const ADDITION_REPLACEMENT_CATALOGUES = { vercel: 'ai-gateway.vercel.sh/v1/models', anthropic: 'platform.claude.com/docs/en/about-claude/pricing.md' };
const additionRepointedNote = (provider, name, date) => `  # Served, but not routed to: an older version of its line, replaced by "${name}", which has at least its context window, image input and tool calls, at prices this one undercuts by less than 10 % (${ADDITION_REPLACEMENT_CATALOGUES[provider]}, read ${date} by the drift run).`;
// The comment above a paid model that takes the place of an older one with no person asked. It does not name that one,
// whose own comment names this model: a name here would outlive the entry it names.
const additionReplacingNote = (provider, date) => `Paid, from the balance of its provider, in the place of an older version of its line, at prices no higher (${ADDITION_REPLACEMENT_CATALOGUES[provider]}, read ${date} by the drift run).`;
// What a paid replacement writes above the version it comments out; a free one writes additionRepointedNote().
const additionOlderNote = (provider, name, date, voted = false) => (ADDITION_PROVIDERS[provider].free !== undefined
  ? additionRepointedNote(provider, name, date)
  : `  # Served, but not routed to: an older version of its line, replaced by "${name}", which has at least its context window, longest answer, image input and tool calls, ${voted ? 'at a higher price a person accepted' : 'and asks no higher price for input, output or a cache read'} (${ADDITION_REPLACEMENT_CATALOGUES[provider]}, read ${date} by the drift run).`);
// The settings of "litellm_params" no new entry copies from the others of its provider: what names the model and how it
// is reached, what the builder writes itself, its limits, and what a person chose for one model.
const ADDITION_UNCOPIED_SETTINGS = ['model', 'api_key', 'litellm_credential_name', 'api_base', 'extra_headers', 'max_retries', 'num_retries', 'retry_policy', 'allowed_openai_params', 'max_tokens', 'reasoning_effort', ...ADDITION_LIMIT_FIELDS];
const additionEntrySettings = (lines, entry) => {
  const block = lines.slice(entry.start, entry.end + 1);
  const open = block.indexOf('    litellm_params:');
  if (open < 0) return [];
  const settings = [];
  let current = null;
  for (const line of block.slice(open + 1)) {
    const head = /^ {6}([A-Za-z_][A-Za-z0-9_]*):.*$/.exec(line);
    if (head) {
      current = ADDITION_UNCOPIED_SETTINGS.includes(head[1]) ? null : [line];
      if (current) settings.push(current);
    } else if (line.startsWith('       ')) {
      if (current && !line.trimStart().startsWith('#')) current.push(line);
    } else if (!line.startsWith('      #')) break;
  }
  return settings.map((setting) => setting.join('\n'));
};
// The lines of the settings every active entry of this provider and mode holds with the same text, where there are
// two at least. A provider is the prefix of its "model:" and its "api_base".
const additionCopiedSettings = (lines, entries, model, base, mode) => {
  const group = entries.filter((entry) => !entry.commented && String(entry.fields.model).split('/')[0] === model.split('/')[0] &&
    entry.fields.api_base === base && entry.fields.mode === mode).map((entry) => additionEntrySettings(lines, entry));
  if (group.length < 2) return [];
  return group[0].filter((setting) => group.slice(1).every((other) => other.includes(setting))).flatMap((setting) => setting.split('\n'));
};
// The index of the first line of the comment of an active entry, or null where it is not certainly its own: it follows a
// blank line, shares no heading, names no other entry but in the forms of a cross-reference, holds no "drift-ignore:"
// line, and the entry is followed by a blank line or the end of a block.
const additionOwnComment = (lines, entries, entry) => {
  let first = entry.start;
  while (first > 0 && lines[first - 1].startsWith('  #')) first -= 1;
  const after = lines[entry.last + 1] ?? '';
  if (first === entry.start || first === 0 || lines[first - 1] !== '' || (after !== '' && !after.startsWith('{%'))) return null;
  let prose = lines.slice(first, entry.start).map((line) => line.slice(3).trim()).join(' ');
  if (prose.includes('drift-ignore') || prose.includes('====')) return null;
  const others = new Set(entries.filter((each) => each !== entry).map((each) => each.name));
  for (const other of others) {
    const name = `(?<![A-Za-z0-9_.-])${other.replace(/[.]/g, '\\.')}(?![A-Za-z0-9_-])`;
    prose = prose.replace(new RegExp(`replaced by "${name}"|(?:routes (?:API|its) requests|route) to ${name}|nam(?:es?|ing) ${name}(?:, routed above,)? as its replacement`, 'g'), ' ');
  }
  return prose.split(/[^A-Za-z0-9_.-]+/).some((word) => others.has(word.replace(/^\.+|\.+$/g, ''))) ? null : first;
};
// What an item with "replaces" does to the comments of "model_list" beside adding its entry: each entry it names is
// commented out under one note, and each version of "repoints" names it too. { deleted, rewritten } or { problem }.
const additionReplacementEdits = (lines, entries, item, date, anchor) => {
  const { provider, name, replaces: gone } = item;
  const deleted = [];
  const rewritten = [];
  const own = (entry) => providerOf(entry.fields.model, entry.fields.api_base) === provider;
  for (const old of gone) {
    const entry = entries.find((each) => !each.commented && each.name === old);
    if (entry === undefined || entry.fields.mode !== undefined || !own(entry) || ['api_base', 'litellm_credential_name', 'api_key'].some((field) => entry.fields[field] !== anchor.fields[field])) return { problem: `${old} is no active chat model of the provider of ${name}, with its base and credential` };
    const first = additionOwnComment(lines, entries, entry);
    if (first === null) return { problem: `the comment above ${old} is not certainly its own` };
    for (let at = first + 1; at < entry.start; at++) deleted.push(at);
    rewritten.push([first, additionOlderNote(provider, name, date, Object.hasOwn(item, 'dearer'))]);
    for (let at = entry.start; at <= entry.last; at++) rewritten.push([at, `  # ${lines[at].slice(2)}`]);
  }
  for (const old of item.repoints ?? []) {
    const entry = entries.find((each) => each.commented && each.name === old);
    // Read as it will be once the entries replaced are commented out: the version it names is still active here.
    const first = entry === undefined ? null : additionReplacedComment(lines, entries.filter((each) => !gone.includes(each.name)), entry);
    const named = first === null ? null : /replaced by "([^"]*)"/.exec(lines.slice(first, entry.start).map((line) => line.slice(3).trim()).join(' '))[1];
    if (named === null || !gone.includes(named) || !own(entry)) return { problem: `the comment of ${old} does not name a version that ${name} replaces` };
    for (let at = first + 1; at < entry.start; at++) deleted.push(at);
    rewritten.push([first, additionOlderNote(provider, name, date)]);
  }
  return { deleted, rewritten };
};
// The places the entries of "renames" (Map of a replaced name to the one that takes its place), now commented out,
// leave: their slots in every cascade, an emptied "{% if %}" with them, and the rows of the "head" table, which name the
// new one. { deleted, rewritten } or { problem } where one is named anywhere else outside the comments.
const additionUnslot = (lines, renames) => {
  const deleted = new Set();
  lines.forEach((line, index) => { if (line.startsWith('        - ') && renames.has(line.slice(10))) deleted.add(index); });
  const slots = new Set(deleted);
  lines.forEach((line, index) => {
    if (!/^\{%-?\s*if\b.*%\}$/.test(line)) return;
    let end = index + 1;
    while (slots.has(end)) end += 1;
    if (end > index + 1 && /^\{%-?\s*endif\s*-?%\}$/.test(lines[end] ?? '')) deleted.add(index).add(end);
  });
  const rewritten = new Map();
  for (const row of additionHeadRows(lines)) {
    let line = lines[row.index];
    for (const [old, name] of renames) line = line.split(`'${old}'`).join(`'${name}'`);
    if (line !== lines[row.index]) rewritten.set(row.index, line);
  }
  const left = new Set();
  let block = false;
  lines.forEach((original, index) => {
    const line = rewritten.get(index) ?? original;
    if (line === 'model_list:' || (block && /^[A-Za-z_][A-Za-z0-9_]*:/.test(line))) block = line === 'model_list:';
    if (!block && !deleted.has(index) && !line.trimStart().startsWith('#')) {
      for (const word of line.match(/[A-Za-z0-9_.-]+/g) ?? []) if (renames.has(word)) left.add(word);
    }
  });
  if (left.size > 0) return { problem: `the template names ${[...left].sort().join(', ')} where this cannot follow it` };
  return { deleted, rewritten };
};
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
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('egress_relay:8080/kilo/')) return 'kilo';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('egress_relay:8080/ovhcloud/')) return 'ovhcloud';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('requesty.ai')) return 'requesty';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('api.cent-ai.dev')) return 'centai';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('api.aionlabs.ai')) return 'aionlabs';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('api.axforge.ai')) return 'axforge';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('synap402.com')) return 'synap';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('api.bazaarlink.ai')) return 'bazaarlink';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('api.meganova.ai')) return 'meganova';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('api.opentyphoon.ai')) return 'typhoon';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('api.moondream.ai')) return 'moondream';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('api.sea-lion.ai')) return 'sealion';
  if (prefix === 'openai' && typeof apiBase === 'string' && apiBase.includes('inpherio.co.uk')) return 'inpherio';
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
      const group = /^\s+access_groups:\s*\["([^"]*)"/.exec(commented ? lines[at].slice(4) : lines[at]);
      if (group && entry.group === undefined) entry.group = group[1];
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
// The first line of the comment above a commented-out entry when that comment, whole and its own, is the one of an older
// version and names, as the version that replaces it, a model the file has no entry of; null otherwise. The script reads it
// the same way ("replaced_comment").
const additionReplacedComment = (lines, entries, entry) => {
  let first = entry.start;
  while (first > 0 && /^  #( |$)/.test(lines[first - 1]) && !ADDITION_ENTRY.test(lines[first - 1])) first -= 1;
  if (entry.last !== entry.end || lines[first - 1] !== '') return null;
  const prose = lines.slice(first, entry.start).map((line) => line.slice(3).trim()).join(' ');
  const replaced = [...prose.matchAll(/replaced by "([^"]*)"/g)].map((m) => m[1]);
  const others = new Set(entries.filter((each) => each !== entry).map((each) => each.name));
  if (!ADDITION_REPLACED_OPENING.test(prose) || prose.includes('drift-ignore') || replaced.length !== 1 || replaced[0] === entry.name || others.has(entry.name) || others.has(replaced[0]) ||
      (prose.match(/[A-Za-z0-9_.-]+/g) ?? []).some((word) => others.has(word.replace(/^\.+|\.+$/g, '')))) return null;
  return first;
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
  const rewritten = new Map();
  const renames = new Map();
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
    if (Object.hasOwn(item, 'reactivate') && (!Object.keys(item).every((key) => (ADDITION_REACTIVATED_KEYS.get(item.reactivate) ?? []).includes(key)) || kind !== 'ready')) return { problem: 'a reactivated model goes in the ready pull request, and only there, with no more than its usage, or the sheet and the mark of a ready model for an older version whose replacement is gone' };
    if (Object.hasOwn(item, 'repoint') && (kind !== 'ready' || Object.keys(item).length !== 4 || typeof item.repoint !== 'string' || !ADDITION_NAME.test(item.repoint))) return { problem: 'a comment is pointed at another version in the ready pull request, and only there, with nothing else' };
    if (Object.hasOwn(item, 'sheet') && !sheetFits(item.sheet)) return { problem: 'an item\'s sheet is not a context window, a longest answer or an image flag its catalogue states' };
    if (Object.hasOwn(item, 'specialised') && (typeof item.specialised !== 'string' || !Object.hasOwn(ADDITION_SPECIALISED, item.specialised) || ((kind === 'ready') !== Object.hasOwn(item, 'verified') && !(kind === 'ready' && Object.hasOwn(ADDITION_SPECIALISED_ROUTERS, item.specialised))) || !Object.keys(item).every((key) => ADDITION_SPECIALISED_KEYS.includes(key)))) return { problem: 'a specialised model goes in the pull request to verify, or in the ready one once a person kept it, as one of the kinds it knows, with no more than its sheet and its limits; one whose kind its provider\'s catalogue states and a router holds goes in the ready one at once' };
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
    if (Object.hasOwn(item, 'dearer') && (item.dearer !== true || !Object.hasOwn(item, 'replaces') || !Object.hasOwn(item, 'verified'))) return { problem: 'a higher price is one a person accepted, for a model that takes the place of others' };
    if (Object.hasOwn(item, 'replaces') || Object.hasOwn(item, 'repoints')) {
      const lists = [item.replaces].concat(Object.hasOwn(item, 'repoints') ? [item.repoints] : []);
      if (kind !== 'ready' || !Object.hasOwn(ADDITION_REPLACEMENT_CATALOGUES, provider) || hasUsage ||
          !lists.every((list) => Array.isArray(list) && list.length > 0 && list.every((one) => typeof one === 'string') && new Set(list).size === list.length) ||
          ['paid', 'uncallable', 'specialised', 'reactivate', 'repoint', 'dropped'].some((key) => Object.hasOwn(item, key))) return { problem: 'only a ready chat model of a provider with one quota takes the place of others' };
    }
    if (kind === 'ready' && spec.free === undefined && !Object.hasOwn(item, 'paid') && !Object.hasOwn(item, 'uncallable') && !Object.hasOwn(item, 'verified') && !Object.hasOwn(item, 'dropped') && !Object.hasOwn(item, 'replaces')) return { problem: 'a ready addition is of a provider whose API states its free tier, and only' };
    if (typeof id !== 'string' || !ADDITION_ID.test(id)) return { problem: 'an id is not spelt like one' };
    if (spec.freeSuffix !== undefined && !id.endsWith(spec.freeSuffix)) return { problem: 'an id of a provider whose API states its free tier does not end in ":free"' };
    if (typeof name !== 'string' || name.length > 80 || !ADDITION_NAME.test(name)) return { problem: 'a name is not spelt like the file\'s' };
    let old = null;
    if (Object.hasOwn(item, 'reactivate') || Object.hasOwn(item, 'repoint')) {
      old = entries.find((entry) => entry.commented && entry.name === name && entry.fields.model === prefix + id && providerOf(entry.fields.model, entry.fields.api_base) === provider) ?? null;
      if (old === null) return { problem: 'the template holds no commented-out entry of that name, model and provider to re-activate or to point elsewhere' };
      if (names.has(name)) return { problem: `the name ${name} is already another item's` };
      const first = old.fields.mode === undefined ? additionReplacedComment(lines, entries, old) : null;
      if (item.reactivate === true) {
        if (old.start < 2 || lines[old.start - 2] !== '' || !ADDITION_UNCALLABLE_NOTE.test(lines[old.start - 1])) return { problem: `the entry ${name} is not one this run wrote as uncallable` };
        for (let at = old.start - 2; at <= old.end; at++) deleted.add(at);
      } else if (first === null) return { problem: `the comment of the chat model ${name} does not name a version the template no longer has` };
      else if (Object.hasOwn(item, 'reactivate')) for (let at = first - 1; at <= old.end; at++) deleted.add(at);
      else {
        if (!Object.hasOwn(ADDITION_REPLACEMENT_CATALOGUES, provider)) return { problem: 'a comment is pointed at another version only where the catalogue states what the two give' };
        if (!entries.some((entry) => !entry.commented && entry.name === item.repoint && entry.fields.mode === undefined && providerOf(entry.fields.model, entry.fields.api_base) === provider)) return { problem: `the comment of ${name} would name no active chat model of its provider` };
        for (let at = first; at < old.start; at++) deleted.add(at);
        rewritten.set(first, additionRepointedNote(provider, item.repoint, date));
        names.add(name);
        continue;
      }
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
    const heldGroup = Object.hasOwn(item, 'specialised') && Object.hasOwn(ADDITION_SPECIALISED_GROUPS, item.specialised) ? ADDITION_SPECIALISED_GROUPS[item.specialised] : null;
    const held = heldGroup === null ? [] : usable.filter((entry) => entry.group === heldGroup && !entry.commented);
    const anchor = heldGroup !== null ? held[held.length - 1] : same.length > 0 ? lastOf(same) : lastOf(modeless.length > 0 ? modeless : usable);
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
    else if (spec.free !== undefined && (kind === 'ready' || !['groq', 'zai', 'cloudflare', 'axforge', 'synap', 'ovhcloud'].includes(provider))) note = `Proposed by the drift run on ${date}: listed free by "${spec.free}" that day.`;
    else note = `Proposed by the drift run on ${date}: its free tier on ${spec.label} is not verified yet.`;
    // A paid one that takes the place of its older version with no person asked says so: nothing else says it costs money.
    if (Object.hasOwn(item, 'replaces') && !Object.hasOwn(item, 'verified') && spec.free === undefined) note = additionReplacingNote(provider, date);
    // A kept one carries the note of a person's decision alone, which the gate reads as it is.
    // A model its provider's catalogue tags with the kind and a router holds is a ready one like any other, under the plain free-tier note.
    if (Object.hasOwn(item, 'specialised') && !Object.hasOwn(item, 'verified') && !(kind === 'ready' && heldGroup !== null)) note = `${note.slice(0, -1)}; ${ADDITION_SPECIALISED[item.specialised].en} by its card or its id, ${heldGroup !== null ? 'kept out of the general cascades' : 'called by name and in no general cascade'}.`;
    const block = ['', `  # ${note}`, `${lead}- model_name: ${name}`, `${lead}  model_info:`];
    if (usage) block.push(`${lead}    mode: ${usage.mode}`);
    block.push(`${lead}    access_groups: ["${spec.group ?? heldGroup ?? (usage ? usage.group : 'LLM')}", "${spec.data}"]`);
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
    const written = block.find((line) => line.startsWith(`${lead}    api_base: `));
    block.push(...additionCopiedSettings(lines, entries, `${prefix}${id}`, written?.split('"')[1], usage?.mode).map((line) => lead + line.slice(2)));
    after.set(anchor.last, (after.get(anchor.last) ?? []).concat([block]));
    if (Object.hasOwn(item, 'replaces')) {
      const edits = additionReplacementEdits(lines, entries, item, date, anchor);
      if (edits.problem !== undefined) return { problem: edits.problem };
      if (item.replaces.some((old) => renames.has(old))) return { problem: 'two items take the place of one entry' };
      for (const old of item.replaces) renames.set(old, name);
      for (const at of edits.deleted) deleted.add(at);
      for (const [at, line] of edits.rewritten) rewritten.set(at, line);
    }
    if (Object.hasOwn(item, 'specialised') && heldGroup === null) named.push({ provider, name, specialised: item.specialised, kept: Object.hasOwn(item, 'verified') ? item.verified.on : null });
    else if (!anchor.commented && !Object.hasOwn(item, 'uncallable') && !Object.hasOwn(item, 'paid')) {
      const heldRouter = heldGroup === null ? null : ADDITION_SPECIALISED_ROUTERS[item.specialised];
      const refusal = slotRefusal(provider, hasUsage ? item.usage : 'chat', heldRouter);
      if (refusal !== null) return { problem: refusal };
      const router = heldRouter ?? slotRouter(provider, hasUsage ? item.usage : 'chat');
      if (router !== null) {
        slots.set(router, (slots.get(router) ?? []).concat(slotLines(provider, router, name)));
        const key = ADDITION_SLOT_CONDITIONS[provider] === null ? null : ADDITION_SLOT_CONDITIONS[provider].slice('has.'.length);
        if (cascadeTail(lines, router) !== null) terms.set(router, (terms.get(router) ?? []).concat([[key, name]]));
        const windowless = ADDITION_TABLE_ROUTERS.includes(router) && !(Object.hasOwn(item, 'sheet') && Object.hasOwn(item.sheet, 'max_input_tokens'));
        slotted.push({ provider, router, name, windowless, unmeasured: Object.hasOwn(item, 'unmeasured'), verified: Object.hasOwn(item, 'verified') });
        // The private twin of the router, where the template has one, holds the entry too when it is in "Private-Data",
        // under the same condition: its row is the one of the router's table, and its window is declared once.
        const twin = ADDITION_ROUTERS[router].twin;
        if (twin !== undefined && spec.data === 'Private-Data' && cascadeTail(lines, twin) !== null) {
          slots.set(twin, (slots.get(twin) ?? []).concat(slotLines(provider, router, name)));
          terms.set(twin, (terms.get(twin) ?? []).concat([[key, name]]));
          slotted.push({ provider, router: twin, name, windowless: false, unmeasured: Object.hasOwn(item, 'unmeasured'), verified: Object.hasOwn(item, 'verified') });
        }
      }
    }
  }
  const headed = additionHeadExtension(baseText, terms);
  if (headed.problem !== undefined) return { problem: headed.problem };
  const rowLines = headed.text.split('\n');
  // A model that takes the place of the head of a router is written first in its cascade, where that head stood.
  const headedSlots = new Set(additionHeadRows(rowLines).flatMap((row) => items.filter((item) => (item.replaces ?? []).some((old) => row.chain.includes(`'${old}'`))).map((item) => `${row.router}\u0000${item.name}`)));
  if (renames.size > 0) {
    const edits = additionUnslot(rowLines, renames);
    if (edits.problem !== undefined) return { problem: edits.problem };
    for (const at of edits.deleted) deleted.add(at);
    for (const [at, line] of edits.rewritten) rewritten.set(at, line);
  }
  const slotsBefore = new Map();
  for (const [router, written] of slots) {
    const tail = cascadeTail(lines, router);
    if (tail === -1) return { problem: `the cascade of ${ADDITION_ROUTERS[router].name} has an else branch, where a slot cannot be written` };
    if (tail === null) continue;
    for (let at = 0, width; at < written.length; at += width) {
      width = written[at].startsWith('{%') ? 3 : 1;
      const part = written.slice(at, at + width);
      const member = part[width >> 1].trim().slice(2);
      const where = headedSlots.has(`${router}\u0000${member}`)
        ? lines.findIndex((line) => line.trimEnd() === `    - ${ADDITION_ROUTERS[router].name}:`) + 1 : tail;
      slotsBefore.set(where, (slotsBefore.get(where) ?? []).concat(part));
    }
  }
  // "notes" holds the index of each comment this wrote, the line after the blank one a
  // block opens with, or the one written in place of another: only the builder knows them,
  // since a base line can read the same.
  const out = [];
  const notes = [];
  lines.forEach((line, index) => {
    if (index > 0) out.push(...(slotsBefore.get(index) ?? []));
    if (rewritten.has(index)) {
      if (rewritten.get(index).startsWith('  #')) notes.push(out.length);
      out.push(rewritten.get(index));
    } else if (!deleted.has(index)) out.push(rowLines[index]);
    for (const block of after.get(index) ?? []) {
      notes.push(out.length + 1);
      out.push(...block);
    }
  });
  out.push(...(slotsBefore.get(lines.length) ?? []));
  return { text: out.join('\n'), notes, slotted: slotted.filter((each) => cascadeTail(lines, each.router) !== null), named, replaced: [...renames.keys()] };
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
// The row of each slot that stands first in its cascade, which a model that takes the place of a head is written as, moved
// to the first rank of its router's table: the document is read in that order.
const additionHeadFirst = (routingText, templateText, slotted) => {
  const lines = routingText.split('\n');
  const template = templateText.split('\n');
  for (const { router, name } of slotted.filter((each) => ADDITION_TABLE_ROUTERS.includes(each.router))) {
    const start = template.findIndex((line) => line.trimEnd() === `    - ${ADDITION_ROUTERS[router].name}:`);
    if (template.slice(start + 1).find((line) => !line.startsWith('{%')) !== `        - ${name}`) continue;
    const table = lines.findIndex((line) => line.trimEnd() === `### \`${ADDITION_ROUTERS[router].name}\``);
    const header = lines.findIndex((line, index) => index > table && line.startsWith('|'));
    const row = lines.findIndex((line, index) => index >= header + 2 && line.includes(`| \`${name}\` |`));
    const [moved] = lines.splice(row, 1);
    lines.splice(header + 2, 0, moved.replace(/^\| [^|]* \|/, '| 1 (tête) |'));
  }
  return lines.join('\n');
};
const additionCompanions = (routingText, composeText, slotted, kind, named, replaced = [], templateText = '') => {
  if (typeof routingText !== 'string' || typeof composeText !== 'string') return { problem: 'docs/ROUTING.md or check_compose_template.py is no text' };
  if (!Array.isArray(slotted) || !Array.isArray(named)) return { problem: 'the slots or the specialised entries are no list' };
  // The rows of a replaced entry leave the two files, as a deleted one's.
  const gone = new Set(replaced);
  const names = gone.size > 0 ? companionNames(templateText) : new Set();
  for (const old of gone) names.add(old);
  const lines = routingText.split('\n').filter((line) => {
    const mentioned = gone.size > 0 && line.startsWith('|') ? companionMentions(line, names) : [];
    return mentioned.length === 0 || mentioned.some((name) => !gone.has(name));
  });
  const composeLines = composeText.split('\n');
  const declaredGone = new Set(gone.size === 0 ? [] : companionUnits('.github/scripts/check_compose_template.py', composeLines).units
    .filter((unit) => gone.has(unit.subject)).flatMap((unit) => Array.from({ length: unit.last - unit.first + 1 }, (_, at) => unit.first + at)));
  const composeKept = composeLines.filter((_, index) => !declaredGone.has(index)).join('\n');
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
        if (provider === 'anthropic') cells.Facturation = ADDITION_PAID_BILLING;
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
  const windows = tableLines(composeKept, 'LITELLM_WINDOW_UNPUBLISHED = {', slotted.filter((each) => each.windowless).map(({ provider, name }) => `    "${name}": "the catalogue of ${ADDITION_PROVIDERS[provider].label}, read by the drift run that proposed it, states no window: to be read on the provider's page",`));
  if (windows.problem !== undefined) return { problem: windows.problem };
  const declared = tableLines(windows.text, 'LITELLM_CALLED_BY_NAME = {', named.map(({ name, specialised, kept }) => `    "${name}": "${ADDITION_SPECIALISED[specialised].en}, ${kept === null ? ADDITION_NAMED_REASON : ADDITION_NAMED_VERIFIED_REASON(kept)}",`));
  if (declared.problem !== undefined) return { problem: declared.problem };
  return { routing: gone.size > 0 ? additionHeadFirst(routing.join('\n'), templateText, slotted) : routing.join('\n'), compose: declared.text };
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
const undated = (line) => line.replace(/^(  # (?:Proposed|Not routed to: proposed) by the drift run on )[0-9]{4}-[0-9]{2}-[0-9]{2}/, '$1')
  .replace(/^(  # Served, but not routed to: .*, read )[0-9]{4}-[0-9]{2}-[0-9]{2}( by the drift run\)\.)$/, '$1$2');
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
  const historyHanded = await handedHistory(process.env.HISTORY_FILE, base);
  if (historyHanded.problem) {
    core.setFailed(`The history the other job handed over is refused, and nothing is pushed: ${historyHanded.problem}.`);
    return;
  }
  const ladderHanded = handedLadder(process.env.LADDER_FILE);
  if (ladderHanded.problem) {
    core.setFailed(`The ladder data the other job handed over is refused, and nothing is pushed: ${ladderHanded.problem}.`);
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

  await publish(branch, head, [[template, content], [catalog, catalogText], [scores, scoresText], ...historyHanded.files, ...ladderHanded.files, ...companionFiles], message,
    { title, body, existing, draft: false });
};

// The two pull requests that propose additions: the gate merges the ready one under its additions guard,
// and the one to verify is a draft, which nothing but a person merges.
const ADDITION_TITLES = {
  ready: 'Ajouter à la liste LiteLLM les nouveaux modèles prêts, dont le run connaît tout',
  to_verify: "Vérifier, puis ajouter à la liste LiteLLM, les nouveaux modèles auxquels il manque une information",
  repointed: 'Corriger dans la liste LiteLLM les commentaires qui nomment une version disparue',
};
// The ready pull request that brings no model, only comments pointed at another version, says so.
const additionTitle = (kind, items) => ADDITION_TITLES[items.every((item) => Object.hasOwn(item, 'repoint')) ? 'repointed' : kind];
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
      body: 'Plus rien à proposer : chaque commentaire qu\'elle corrigeait l\'est dans `main` ou ne peut plus l\'être seul, et chaque modèle qu\'elle proposait est maintenant dans `main`, écarté par une ligne `drift-ignore`, tranché par une réaction 👍 ou 👎 sur son commentaire (il est alors dans la pull request des modèles prêts), ou n\'est plus au catalogue de son fournisseur, lu à la dernière exécution de `.github/workflows/LiteLLM_model_drift.yml`. Pull request fermée par le workflow.',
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
  const companions = additionCompanions(await templateAt(base, routingDocument), await templateAt(base, composeCheck), built.slotted, kind, built.named, built.replaced, built.text);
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
  const historyHanded = await handedHistory(`${folder}/${kind}_history.json`, base);
  if (historyHanded.problem) {
    core.setFailed(`The history handed over for ${spec.branch} is refused, and nothing is pushed: ${historyHanded.problem}.`);
    return;
  }
  const ladderHanded = handedLadder(`${folder}/${kind}_ladder.json`);
  if (ladderHanded.problem) {
    core.setFailed(`The ladder data handed over for ${spec.branch} is refused, and nothing is pushed: ${ladderHanded.problem}.`);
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
    ...historyHanded.files, ...ladderHanded.files, [routingDocument, orderedRouting], [composeCheck, companions.compose]], message, {
    title: additionTitle(kind, part.items), existing, draft: spec.draft, body: keepTicks(body, existing?.body),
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
  const sheetHistory = await handedHistory(`${folder}/sheets_history.json`, base);
  if (sheetHistory.problem) {
    core.setFailed(`The history handed over for ${sheetBranch} is refused, and nothing is pushed: ${sheetHistory.problem}.`);
    return;
  }
  const sheetLadder = handedLadder(`${folder}/sheets_ladder.json`);
  if (sheetLadder.problem) {
    core.setFailed(`The ladder data handed over for ${sheetBranch} is refused, and nothing is pushed: ${sheetLadder.problem}.`);
    return;
  }
  // The rules' order, written beside the template by the job that made it, is pushed in its place when it is that
  // template with nothing moved but the order of the cascades (see "orderProblem" above), and the routing
  // document with it when it is the one on main with nothing moved but its rows.
  const pushed = [[template, content], [catalog, sheetCatalog], [scores, sheetScores], ...sheetHistory.files, ...sheetLadder.files];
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
