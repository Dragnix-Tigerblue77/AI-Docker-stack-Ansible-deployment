#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
# SPDX-License-Identifier: AGPL-3.0-only

"""Hold LiteLLM's model list to its rule, report where it has drifted, and delete what is retired.

WHY THIS CHECK EXISTS
---------------------
CLAUDE.md, "The model list keeps only what can be called": in "templates/LiteLLM_config.yaml.j2" a
model its provider has retired is deleted, entry and cascade slots alike; a model still served but
deliberately not routed to stays commented out, with its reason above it; new models are added as
providers publish them. Every part of that rule decays in silence:

* A retired model breaks nothing anyone sees. LiteLLM only finds out at call time, and inside a
  cascade a refused call just moves the request on to the next entry -- the cascade quietly gets
  shorter. September 2026 alone saw Groq shut three models down, OpenRouter's catalogue lose
  the ":free" ids of three routed models and DeepSeek rename its models for the second time
  that year.
* A cascade slot left behind by a deleted or commented-out entry is not an error LiteLLM reports at
  start-up either. "main" carried one: "code" still named "glm-5-2-free" after its entry
  had been commented out.
* A reason nobody wrote has to be rediscovered by the next audit, which is the cost the rule's
  "commented WITH its reason" exists to stop paying.
* A new model is, by definition, one nobody here has heard of yet.

Nothing else in this CI can see any of that: the file is valid YAML either way. This check, and
the report and pull requests it feeds, exist to see it; the deletion of what a provider has
retired, which nobody should have to do by hand, is its third mode.

HOW THE FILE IS READ
--------------------
The file is a Jinja template: a provider's block is written only when its key is given, and the
cascades and the aliases follow. This check reads it RENDERED, with every provider key given --
a placeholder for each of the variables "Artificial_Intelligence_LiteLLM_<Provider>_API_key" -- in
a sandboxed environment with "trim_blocks" on and an undefined variable an error, as Ansible's
"template" module sets one up. What it holds the file to is therefore the union of every case: each
entry present, each cascade member present, and the aliases of the branch that has a Gemini key. It
needs PyYAML and Jinja2, both pinned in requirements.txt, and nothing else outside the standard
library.

That environment is plain Jinja2, not Ansible's: only Jinja's own filters and tests exist in it.
One that only Ansible provides ("to_json", "regex_replace", "ternary", the "match", "search" and
"version" tests) makes this check exit 2 although Ansible renders the file. The job installs
PyYAML and Jinja2 alone, so the check cannot lean on ansible-core. The day the template needs such
a filter, add it to this check explicitly, as "check_compose_template.py" does for "to_json", keep
the pull-request and the job's environments identical, and install ansible-core in that job
in the same change.

* The YAML parse AND the comment scan (reasons, "drift-ignore:" lines) both run on the rendering,
  so a commented-out entry inside an "{% if %}" block is found, and a statement line between a
  reason and its entry takes nothing away from the reason.
* The branch written only when a key is MISSING -- the aliases of the routers that have no entry of
  their own without Gemini -- is not rendered, so nothing that would only fail there is seen; the
  names it reads are still held to the provider keys, since that check reads the template without
  rendering it. Rendering the file for the other sets of keys and holding each alias to the first member
  of its cascade as written is "check_compose_template.py"'s job.
* A router's cascade is written head first and rendered without its head, which its alias calls: LiteLLM
  calls a failed head a second time when its cascade holds it too (github.com/BerriAI/litellm/issues/54968),
  and the template's filter around each cascade is the workaround. What this reads as a router's order
  (router_orders) is therefore its alias's target followed by its rendered cascade, the order the file
  writes, or the cascade alone where it starts with its head already, so that undoing the workaround
  changes nothing here; what it reads as a cascade (fallback_lists) is what LiteLLM gets.
* A template that does not render -- a Jinja syntax error, a variable that is none of the provider
  keys or of the configuration's switches (TEMPLATE_SWITCHES, rendered at their default), however the
  template reads it -- is a finding that names the problem, and ends the run with
  status 2 like a file that is not YAML. Only Jinja2's own filters and tests exist here (the
  job installs no ansible-core), so a template that uses one that only Ansible provides, "to_json"
  for instance, is reported as unreadable even though Ansible would render it; such a template has
  to be handled deliberately, either by not using the filter in this file or by teaching this check
  about it.
* A finding names an entry, or quotes the text of a line, rather than numbering a line of the
  rendering: that is a number no file contains. A YAML error quotes the line where the parser
  stopped and, when it was parsing something that began higher up, the line that began it; it names
  the nearest "model_name" above them, inside "model_list" only. The entry is where to start
  looking, not a diagnosis. The one number a finding carries is the line Jinja was reading when it
  gave up, in the template as written: for a block left open that is the end of the file, so the
  message names the block's opener instead.
* "--apply" edits the file AS WRITTEN, and has to know which line is which, which the rendering
  cannot say. So it reads the file a second time with its Jinja made parsable -- comments and
  statements blanked, expressions turned into a word, every line left on its own number -- and
  holds that reading to say the same as the rendering: the same entries in the same order, the
  same commented-out entries. If it does not (a branch written only for some of the keys, an
  "else", a loop that repeats an entry), nothing is edited. A model named inside a statement or an
  expression is not deleted either, since nothing here can edit what a statement computes -- except
  the rows of the template's "head" table, which name the model each router is an alias of: they
  copy the order of the cascades, are written again from them after a deletion, and only when
  writing them that way gives the table as it stands (see "THE HEAD TABLE" below). A statement
  that opens or closes a block wider than the entry it sits next to is not part of that entry, and
  stays; the block is left empty, which Jinja renders as nothing.

THREE MODES
-----------
Offline, the default, run on every pull request. It reads the file and nothing else:

  (a) every fallback cascade member (source and targets, under the four fallback keys of both
      "router_settings" and "litellm_settings") and every "model_group_alias" target names an
      ACTIVE "model_name" -- a commented-out entry is not one. A cascade's SOURCE may also be a
      "model_group_alias" key of the same section: LiteLLM looks for fallbacks under the name that was
      asked for, so an alias has a cascade of its own (#300), and the proxy accepts an alias as a name;
  (b) no "model_name" is declared twice, counting commented-out entries: uncommenting one is the
      documented way back, and would then create the duplicate. LiteLLM itself accepts duplicates
      -- it is how it load-balances -- so the day this file wants one, this rule is the line to
      change, knowingly;
  (c) every commented-out entry carries its reason (defined below);
  (d) every "# drift-ignore:" line is well formed and gives its reason;
  (e) every active entry belongs to a provider whose catalogue this check reads, OmniRoute's virtual
      routes apart (see "HOW EACH PROVIDER IS READ"): a model of a provider nobody reads is one that
      nothing would ever report retired;
  (f) for the repository's own template only, every model can be deleted alone with nothing left
      under "À relire", the routing document, the router contracts and the compose check read with it
      (see "DELETING WHAT A PROVIDER HAS RETIRED"): a comment describes only the entry right below it.
      The "after:" line of another entry's placement is the one line let through, being a person's
      decision: the deletion still lists it there.

"--online" reads each provider's model catalogue as well, and reports the drift: it prints a
plain-text report and, with "--summary PATH", writes the whole report that
".github/workflows/LiteLLM_model_drift.yml" puts in the summary of its run. That text is in French,
since it is read on GitHub by the maintainers (CLAUDE.md, "Language"); the printed report is English,
like any run's output. "--unreadable PATH" writes one line "<provider> <class>" per catalogue that
could not be read, the class being that of the HTTP status ("4xx"...), "network" when nothing answered
or "answer" when the answer could not be read, and nothing else: an empty file when every catalogue
was read, no file when the model list itself could not be read. Those lines alone make the workflow
try again two hours later and, at the day's last attempt, open its issue; a missing key is not one of
them.
Exit status: 0 no drift, 1 drift, 2 a provider, or the file itself, could not be read (an error outranks
drift, since it means the report is incomplete), 70 a crash: the script's own bug, or an
answer it could not read at all, which prints the kind of error and where and never its message.
An uncaught exception would exit 1 and be read as drift, which is why a crash has a status of its
own. The offline rules are applied in this mode too: nothing blocks a human's merge here, so a red
pull request can still land on main, and the next run is the next place it shows.
"--coverage PATH" writes "complete" or "partial" to PATH: "partial" when a provider was not read
(no key, or an error), whatever the exit status says, since a provider that is not covered yields
no finding and a run can exit 0 having seen only some of the catalogues. "--undeleted PATH" writes
how many RETIRED and GONE findings the run did not delete (all of them without "--apply"), and no
file at all when the model list could not be read: a deletion pull request is closed over "nothing
left to delete" only when that is 0, since a run that changed nothing may also have refused
everything, and a model it refused to delete is still retired.

"--online --apply" is the same run, and then deletes what can be deleted (see below). It rewrites
the file given by "--config" IN PLACE, so it is run on a checkout that can be thrown away, as the
workflow does. The exit status is the one "--online" gives: a deletion made is still a drift until
it is merged. "--pr-body PATH" and "--commit-message PATH" write the body of the pull request
(French) and the message of the commit (English) that carry the deletions, and only when something
was deleted; a file left at that path by an earlier run is removed first. It writes no catalogue: the
overview of what the gateway serves, "docs/CATALOG.md", is generated from the template by
"generate_catalog.py", which the workflow runs on the template this one edited and on each one it proposes,
so that the pull requests carry the catalogue in the same commit as the template.

WHAT COUNTS AS A REASON
-----------------------
A commented-out entry is a comment line whose text, once its "#" and one space are removed, starts
with "- model_name:", together with the comment lines under it that are indented further. Its
reason is the prose of the comment block directly above it: every comment line walking upwards,
up to the first blank or non-comment line, skipping bare "#" lines. That prose has to say the
entry is "not routed" -- "not route", "not routed" or "not routing", case and line breaks
ignored -- and why. Every reason the file carried when this check was written already used that
phrase ("Served, but not routed to: paid only", "SambaNova -- not routed to: ..."), and requiring
it is what keeps a section banner that merely happens to sit above an entry from passing for its
reason.

Several commented-out entries separated only by bare "#" lines form a run, and share the reason
above the first of them -- the SambaNova block is one such run. An entry after a
blank line starts a new run and needs its own; one with its own prose above it is judged on that
prose alone, and does not inherit the reason of the entry before.

HOW EACH PROVIDER IS READ
-------------------------
An entry belongs to a provider by the prefix of its "model:", which is how LiteLLM itself routes it:
"gemini/<id>", "groq/<id>", "mistral/<id>", "deepseek/<id>", "cerebras/<id>", "openrouter/<id>",
"cloudflare/<id>" (whose id starts with "@cf/"), "zai/<id>", "nvidia_nim/<id>", "vercel_ai_gateway/<id>", "anthropic/<id>",
and, as "openai/<id>" with
an "api_base" on the provider's host, SambaNova ("api.sambanova.ai"), Kilo Gateway and OVHcloud AI Endpoints (both
through the relay of the compose file, "egress_relay:8080/kilo/" and "egress_relay:8080/ovhcloud/"), Requesty ("requesty.ai"), Cent AI
("api.cent-ai.dev") and Aion Labs ("api.aionlabs.ai") and AxForge ("api.axforge.ai") and Synap ("synap402.com") and BazaarLink ("api.bazaarlink.ai") and MegaNova ("api.meganova.ai") and Typhoon ("api.opentyphoon.ai") and Moondream ("api.moondream.ai") and SEA-LION ("api.sea-lion.ai") and Voyage AI ("voyage/"). Every provider the model list routes to has its catalogue read here, one that needs
a key included, and the offline run refuses an active entry of any other: OmniRoute's virtual routes
("openai/auto/..." on a local "api_base"), which no catalogue lists because the machine itself picks the
model, and the Auto router, which calls only other routers, are exempt, and the report says how many
there are. The names a "drift-ignore:" line takes are those of the table below, Cent AI's being "centai" and Aion
Labs' "aionlabs" and Voyage AI's "voyageai" and AxForge's "axforge" and Synap's "synap" and BazaarLink's "bazaarlink" and MegaNova's "meganova" and Typhoon's "typhoon" and Moondream's "moondream" and SEA-LION's "sealion": the workflow's tables read a name as plain letters.

  provider    catalogue, and how its key is sent       what the provider's own filter keeps, for NEW
  openrouter  openrouter.ai/api/v1/models              ":free" and both prices "0"
              ?output_modalities=all -- no key
  cerebras    api.cerebras.ai/public/v1/models         not "deprecated"
              -- no key
  sambanova   api.sambanova.ai/v1/models -- no key     not "deprecated"
  gemini      generativelanguage.googleapis.com/       every model
              v1beta/models, paginated -- header
  groq        api.groq.com/openai/v1/models -- Bearer  "active" not false
  mistral     api.mistral.ai/v1/models -- Bearer       no "deprecation", no "ft:" (a fine-tune)
  deepseek    api.deepseek.com/models -- Bearer        every model
  cloudflare  api.cloudflare.com/client/v4/accounts/   not marked for removal
              {account}/ai/models/search, paginated
              -- Bearer
  kilo        ai-gateway.kilo.ai/api/v1/models         "isFree" true
              -- no key
  nvidia      integrate.api.nvidia.com/v1/models       every model; "supported_endpoints" gives the kind
              -- no key                                of one that does not answer on the chat route
  ovhcloud    oai.endpoints.kepler.ai.cloud.ovh.net/   every model; its catalogue page
              v1/models -- no key                      (OVHCLOUD_PAGE) gives the kind and the price
  requesty    router.eu.requesty.ai/v1/models          "input_price" and "output_price" both 0
              -- no key
  zai         api.z.ai/api/paas/v4/models -- Bearer    every model listed, which omits the free ones
  centai      api.cent-ai.dev/v1/models -- Bearer      every model but the day's event model, whose id
                                                       ends in ":free"
  aionlabs    api.aionlabs.ai/v1/models -- no key      every model not retired ("expires_at")
  vercel      ai-gateway.vercel.sh/v1/models -- no key  "availableToFreeTier" true, read from the models
              page vercel.com/ai-gateway/models?freeTier=true -- no key
  anthropic   api.anthropic.com/v1/models, paginated   every model listed, which is every one the key's
              -- Bearer and "anthropic-version"        organisation may call, none of them free
  voyageai    docs.voyageai.com/docs/choose-a-model.md and /docs/embeddings.md -- no key, Markdown pages
                                                       none: its pages call no model free
  axforge     api.axforge.ai/v1/public/models -- no key  a model its pricing page prices by the token, which the
                                                       account's free tokens pay for, read from axforge.ai/pricing/
                                                       -- no key
  synap       synap402.com/v1/models -- no key         the one model its free-tier page names, read from
                                                       synap402.com/api/account/free-tier -- no key
  bazaarlink  api.bazaarlink.ai/v1/models -- no key    ":free" and both prices "0", but not the gateway's own
                                                       router ("owned_by" "bazaarlink")
  meganova    api.meganova.ai/v1/models -- no key      the tag "free" and both prices "0": the catalogue marks the
                                                       models with a daily free quota, whatever the tier that opens it
  typhoon     api.opentyphoon.ai/v1/models -- no key  every model listed: its FAQ calls the whole API free to use, and
                                                       its list states no price; the kind is told by the id
  moondream   api.moondream.ai/v1/models -- no key     every model listed: the free plan is a monthly credit spent at
                                                       the prices the list gives, so none is priced 0 and none is
                                                       marked; the list names each "moondream/<id>" and the route
                                                       takes the id without the prefix
  sealion     api.sea-lion.ai/v1/models -- Bearer      every model listed: the free proof-of-concept tier is the key's
                                                       and its list states no price; the kind is told by the id

No filter drops a model for what it is for: every provider and every kind of model is on the same
footing, so a new speech, transcription, embedding or image model is reported like a new chat one.
What a NEW finding says of its kind is its "usage", read from the catalogue where it says so and from
the last segment of the id where it does not (USAGE_MARKERS: "tts", "whisper", "embed", "guard", "native-audio"...;
a vendor's segment, "fish-audio/...", says nothing of its models). A model that reads as a chat model is then read
once more, on its card where the catalogue carries one, for whether it is a specialised one (card_usage): a
translator, a summariser, a code-apply model, an extractor, an SVG or image-description generator, a voice-agent
model, a domain or language fine-tune, a retrieval or search-synthesis model, a tool-call-only model, a detector, a classifier, an
OCR model served on the chat route (SPECIALISED_USAGES), or a safety classifier, which is "moderation". CLAUDE.md keeps those out of the general cascades, so none of them gets the slot a
chat model gets: a safety classifier is written in its mode and in no cascade, and the others, which have no mode of
their own, are written as chat entries called by name, with no slot, in the pull request of the models to verify,
since a person confirms what the card or the id suggests, and reach the ready one by a reaction to their comment like
any model to verify. The card is the description
(SPECIALISED_DESCRIPTIONS) and, on Vercel AI Gateway, the tags (SPECIALISED_TAGS); the id markers of the same kinds,
last in USAGE_MARKERS, are the fallback where a catalogue has no card:

  openrouter, kilo, bazaarlink, meganova
                    "output_modalities": text only -> the id, then the description, decides; else the first of "image", "video",
                    "speech", "transcription", "embeddings", "rerank" and "decisions" it holds (OpenRouter's
                    names, read 2026-11-29) -> image, video, speech, transcription, embeddings, rerank,
                    decision; "audio" beside "text" -> audio, alone -> speech
  gemini            "embedContent" with no "generateContent" -> embeddings; "bidiGenerateContent" with neither,
                    the method a Live API session opens with -> realtime; the id, then the description for a model
                    of "generateContent", decides otherwise ("native-audio"
                    and "-live" name a Live API family, "antigravity" and "deep-research" an agent of the Interactions
                    API, whatever the methods), and a model with none of those methods the id does not name is
                    unclassified
  mistral           "completion_chat" true -> the id decides, a chat model if it names nothing;
                    false -> the id decides, unclassified if it names nothing
  cloudflare        the "task": "Automatic Speech Recognition" -> transcription, "Text-to-Speech" ->
                    speech, "Text Embeddings" -> embeddings, "Text-to-Image" -> image, "Text
                    Generation" -> the id, then the description, decides, any other task its own name
  vercel            the "type" of its models page: embedding, image, video, speech, transcription and
                    reranking say so; a chat model -> the id, then the description and the tags of the API
  typhoon           the id decides, whatever it names: an "ocr" part -> an OCR model served on the chat route (a page
                    reader), an "asr" part -> transcription, any other -> a model tuned for Thai (a domain model)
  moondream         every model is a vision-language model tuned for detection, pointing and reading images, so a
                    specialised (domain) one, whatever its id
  sealion           the id decides: "embed" -> an embedding, "guard" -> a safety classifier, any other (the family's
                    own name, "sea-lion") -> a model tuned for Southeast Asian languages (a domain model)
  the others        the id decides, a chat model if it names nothing

Only a chat model goes on to what assumes one: the ranking (THE RANKINGS) and the entry to paste. A NEW
model of another usage is listed in the same sections as the rest, with its usage and the
"model_info.mode" its entry needs (USAGE_MODES), and the pull requests of additions write its entry like
any other (PROPOSING WHAT IS NEW): in the access group of its mode (USAGE_GROUPS, which
check_compose_template.py holds the template to), with a slot at the tail of the cascade of its router
where it has one. A text entry is written with the sheet its catalogue states (THE SHEETS), and where that gives no
window, which check_compose_template.py requires of a cascade member, its pull request declares the entry in
LITELLM_WINDOW_UNPUBLISHED of that check, for a person to replace by the window the provider's page gives. A Live
API model ("realtime") is written in LiteLLM's mode for a session and in the group of the text models, as the
template's own Live entries are, and in no cascade. An agent ("agent"), a music model ("music") and a detector that
reads a video, an image or a sound ("media-detector") have no mode of LiteLLM's that fits and do not answer the chat
route: they are report lines with what they are (UNWRITTEN_USAGES). Cloudflare's Clef and Clairic families are
read as "decision" and "extraction" by their id (CLOUDFLARE_FAMILY_USAGES), since their task is not
documented. Only a model of which the run cannot tell the kind (a usage it did not classify, a Cloudflare
task it does not know) has no mode to write, and is a report line with that reason. The filters narrow
NEW only. Whether a model is RETIRED is decided against everything the provider lists, so that no
filter can ever make a served model look retired -- which is also why OpenRouter is read with
"output_modalities=all", its default being "text" only.

A video generation model served through "generateContent" (Gemini's "omni" one is) is read as a chat
model, and is turned down with a "drift-ignore:" line. Gemini's documentation, read 2026-11-29, says the Deep Research
and Antigravity agents are reached through the Interactions API alone ("You cannot access it through
generate_content"), which LiteLLM serves on a route of its own and no cascade calls. Gemini's model listing has no field that would
tell it apart (name, version, displayName, description, token limits, supportedGenerationMethods,
temperature, thinking), and "omni" is not a marker to add: other vendors' "omni" models are chat
models, one of them routed in the file this check reads.

Requesty lists every model it relays, nearly all of them paid, each with the "input_price" and the
"output_price" per token it states: only a model priced 0 in and out is offered as NEW, and an active entry
whose model is still listed but no longer priced 0 is a NOTICE and never RETIRED, as Kilo's is. A "retires"
timestamp is a NOTICE too, read as seconds since the epoch, which is what its values look like. NVIDIA,
OVHcloud, Z AI and Cent AI are read as plain lists of ids. OVHcloud states a price per token and says nothing
of the keyless access its entries are called through; the headers of its answers do, one model at a time
(add_ovhcloud_limits): a NEW chat model limited by the second, the minute, the hour or the day without a key is free,
one that answers once a year is not, an ACTIVE entry that falls to that is a NOTICE, and a commented-out one that
leaves it is BACK. NVIDIA, Z AI and Cent AI state nothing per model.

Aion Labs' catalogue is public and lists its models with a price each: its free tier is the allowance of
the account and no model's own, so no model of it is ever read as free, and a NEW one is listed to examine and
proposed only in the pull request of models to verify. Its models are in an access group of their own
("Fiction", which ACCESS_GROUPS gives an entry written for it) and in one router of their own.

Vercel AI Gateway lists every model it relays, free tier or not, and its public catalogue (its API) says nothing of
which models the free tier covers: a price of 0 is no proof, since some models priced 0 are outside it. That is
stated on its models page, "vercel.com/ai-gateway/models?freeTier=true", the most structured source there is:
its HTML carries the catalogue in the chunks Next.js streams to the browser, as a "models" array of one object per
model, each with the id Vercel calls it by ("copyString"), a "type" and a boolean "availableToFreeTier". Both are
read, the API first (retirements: "deprecated_at" is a NOTICE, a model it no longer lists is RETIRED) and the page
second (read_vercel_page): only the objects of that array that carry the two fields count, so the flag found
in prose or in another object of the page is never one; the page's models are members too, so that a model
is retired only when neither lists it; a free one the file does not know is NEW, with the usage its "type" gives; a
member the page does not flag free, flagged false or not listed (the batch variants are not on it), is a NOTICE
that it is no longer free, and never RETIRED, as Kilo's is: it stays in the catalogue and answers 403, which is a
person's call. A model the page types "video" is the exception to its flag: Vercel's video generation requires a
minimum balance of purchased credits, which ends the monthly free credit, so such a model is written as paid
(VERCEL_VIDEO_PAID), and paid wins over "LiteLLM cannot call it". The page needs no key. It is not documented, so
a page that holds no such array, no such object or a model twice is that provider's error, which goes through the
retries and the issue like an unreadable catalogue, and what the API alone says stands meanwhile. Its names are
"vercel".

Anthropic lists, to the key of an organisation, the models that organisation may call, "active" or "deprecated",
and leaves a "retired" one out unless it is asked for: a model it no longer lists is RETIRED. Each model has its
"lifecycle", and a "retires_at" once its retirement is scheduled, which is a NOTICE with that day; "active" is the
provider stating the model is not deprecated. The API version that answers with those fields is sent with the key,
which goes as a Bearer token. No model is free: every call is paid from the organisation's balance, which the
monthly credit of a Claude plan may fill, so a NEW one is listed to examine and proposed only in the pull request of
models to verify, with a slot in the router of its own. A model the organisation may not call (one a verification
programme opens, one closed to new adopters) is absent from its list, and is named by a "drift-ignore:" line.

Voyage AI has no list of its models to ask: its documentation is the catalogue. The run reads the page of its
model lifecycles ("Deprecations", one table per kind of model with the status, the deprecation and retirement dates
and the recommended replacement of each) and the page of its text embeddings, as Markdown, which the documentation
serves beside every page, and takes every model they table as a member. A model a lifecycle table gives a status other
than "Active" is a NOTICE, with its retirement date and its replacement; one that is Active is offered as NEW with the
usage of the table it is in, "embeddings" or "rerank", and it is never read as free, since the free quota of Voyage is
written in sentences of its pricing page, where it contradicts itself, and in no table the run reads. A page that
tables no model is that provider's error and deletes nothing. No model is called: the run reads two pages.

AxForge's public catalogue ("/v1/public/models", which answers without a key, where "/v1/models" answers 401
without one) lists every model it serves with its "type" ("chat", "embeddings", "rerank", "transcription",
"speech", "image", "ocr", "decision"), and no price and no free flag: its free tier is the free tokens of the
account, which pay for the models priced by the token and for no other. Its type "ocr" covers two kinds of model: one
its "/v1/ocr" route serves, which reads a whole file page by page and has no context window, and one it serves on chat
completions, which reads a page picture as a prompt and has one; the second is a specialised chat model
(AXFORGE_CHAT_OCR). Its pricing page, read next, tables every
price, a row per part of it with its unit, under the display name the catalogue gives the model: a NEW model the page
prices by the token is free, one it prices by what it makes (an image, a minute, characters, a page) is paid and
written commented out, and one it prices neither way is listed to examine and proposed only in the pull request of
models to verify. Both are read and nothing else: no model is called, so no token of the allowance is spent by the run.

Kilo Gateway lists all of its models, paid ones included, and flags the free ones with "isFree" (and
whether it "mayTrainOnYourPrompts"). Its entries are the keyless ones, served without an account, so only
the free ids are offered as NEW. Every id is a member, though: a model that stops being free is still
listed, and is reported as a NOTICE and never as RETIRED, which is what a deletion would otherwise take
it for. The list is the only route: Kilo documents no way to ask for one model, so a deletion rests on
it alone, as OpenRouter's does. It also lists virtual models that pick another at each request
("kilo-auto/free", "openrouter/free"), which are free and which the template routes like any other entry.

The keys are read from MODEL_DRIFT_GEMINI_API_KEY, MODEL_DRIFT_GROQ_API_KEY,
MODEL_DRIFT_MISTRAL_API_KEY, MODEL_DRIFT_DEEPSEEK_API_KEY, MODEL_DRIFT_ZAI_API_KEY,
MODEL_DRIFT_CENT_AI_API_KEY, MODEL_DRIFT_SEA_LION_API_KEY, MODEL_DRIFT_ANTHROPIC_API_KEY and MODEL_DRIFT_CLOUDFLARE_API_KEY, the last
with MODEL_DRIFT_CLOUDFLARE_ACCOUNT_ID beside it. An unset or empty one leaves its
provider "not covered (no key)", which the report says every time rather than skipping it, and says
which of the two Cloudflare lacks. Gemini's
goes in the "x-goog-api-key" header rather than the "?key=" parameter its examples use, so that no
URL this script builds, prints or reports ever carries a key.

Cloudflare Workers AI is the one catalogue whose address carries a second secret: the account's
identifier is in its path. It is read from MODEL_DRIFT_CLOUDFLARE_ACCOUNT_ID, held to 32 hexadecimal
characters before it goes into an address (a secret with anything else in it is that provider's error,
named by its variable and never by its value), put into the address at the last moment and replaced like a
key by "***" in every message, and the address kept in PROVIDERS, in the report and in the summary has the
placeholder "{account_id}" where it goes. What its answer holds is NOT documented: the API reference types
each model "unknown", so the shape is the one that the documentation's own model catalogue and Cloudflare's
command line tool read -- a "result" list, the model's "name" being the "@cf/..." id LiteLLM calls it by, its
"task" and a "properties" list -- and no run has read the live answer, which needs a token this repository's
sessions do not hold. Anything that shape does not have is skipped or is that provider's error, never a
retirement: a list that repeats a model across its pages, one that ends on a full page after as many
pages as MAX_PAGES allows, or one with no "result" list. The list is asked for with
"include_deprecated=true", which keeps a model whose date has passed for three months, so that it is
retired when it has left the list and is a NOTICE until then. A NOTICE is a model with a
"planned_deprecation_date" property, which is the date the model pages show, or a "deprecated" flag.
The API has no route that answers for one model by its id that this reads, so Cloudflare's models are
deleted from the list alone, as OpenRouter's are, under the same refusals (an empty list, more than half
the file's models missing).

The answers of Z AI and Cent AI are read as the OpenAI-style list ("data", each with an "id") their
documentation describes. Both answer 401 without a key and no session of this repository holds one: the drift
run, which holds the keys, is what reads them, and first did on 2026-11-24. A shape that is not that list is the provider's error, never a retirement.

Z AI's list omits its free "Flash" models although it serves them: a call to glm-4.7-flash on the account's
key was answered with an overload error (HTTP 429, code 1305), which a model the provider does not know is
not. Reading it as complete would delete a served model, so it is declared in INCOMPLETE_CATALOGUES, and the
list alone never makes an entry of it RETIRED or GONE. Z AI has no route that answers for one model, so the
run asks it with the cheapest call that proves a model exists: a chat completion of "max_tokens": 1 on the
key it holds, for each ACTIVE entry the list omits (probe_absences) -- but only once the pricing page below,
which costs no request of the quota, has not listed it free: a model that page names is served and is asked
about nowhere, so a normal day spends none, and the probe is the fallback for a model neither names or for
a page that could not be read that run. HTTP 200, and any 429 (the codes its
error page documents under 429 are limits, a balance and a plan, never an unknown model), say the model is
served: it is listed apart (SERVED), and is no finding. HTTP 400 with code 1211, "Unknown Model", the one
code that page documents for a model that does not exist, makes it RETIRED, deleted like any other. Every
other answer (an authentication code, a code about the call and not the model, a 5xx, a timeout, a code the
page does not list, a body that is not an error of its shape) settles nothing: the entry stays a NOTICE that
says what the probe answered. A commented-out entry is never asked about, since it is one not routed to for
its price and a call to it could cost, so its absence is a NOTICE. A list that holds nothing asks nothing.
Z AI's pricing page, which its documentation serves as Markdown, tables the models free of charge ("Free" in
both the Input and the Output column), and is read as a second source of NEW models the list omits too: they
are listed to examine, labelled as read there, like any NEW model of a provider whose API says nothing of the
free tier. A page that holds no such table is that provider's error and never a retirement. The page is public
and the key is not sent to it. Only a provider known to omit what it serves is declared.

Whether a Cloudflare model is free is not read, and no check for it is made up: the pricing page names, in
a note of prose, the models that need a paid billing method, and every other model draws on the
10,000 neurons a day of the whole account. The models' own records carry a "require_workers_paid" property
for the first, which says nothing of the others, so it is not read either. A NEW Cloudflare model is
therefore listed to examine, linked to the pricing page, and proposed only in the pull request of models to
verify.

WHAT IS REPORTED
----------------
RETIRED    an active entry whose id the catalogue no longer lists: delete it and its cascade slots.
GONE       a commented-out entry whose id the catalogue no longer lists: delete it too -- the rule
           keeps no commented-out corpse of a retired model.
           Neither is said on the list alone of a provider whose catalogue is known to omit models it serves
           (INCOMPLETE_CATALOGUES, Z AI's, which leaves out its free "Flash" models): there an active entry
           is asked about (see above) and is RETIRED only when the provider says the model does not exist,
           and a commented-out one is a NOTICE that says so.
NOTICE     an entry, active or commented out, that a source announces for retirement: the provider's own
           signal, which is OpenRouter's and Kilo's "expiration_date", Requesty's "retires", Aion Labs'
           "expires_at", Mistral's "deprecation" (with "deprecation_replacement_model"), the "deprecated"
           flag of Cerebras and SambaNova, Groq's "active": false, Cloudflare's "planned_deprecation_date",
           or the "deprecation_date" LiteLLM's public price map gives the model (see THE SECOND SOURCE OF
           ANNOUNCED RETIREMENTS), each notice saying which source said it; an active Kilo or Vercel AI Gateway entry that is no longer flagged free,
           since its call would be refused; an active Requesty entry that is no longer priced 0;
           and an entry, active or commented out, that a provider of INCOMPLETE_CATALOGUES does not list
           and that asking it could not settle (a commented-out one is not asked).
SHEET      not a finding: an active entry whose "model_info" declares a context window ("max_input_tokens"), a
           longest answer ("max_output_tokens") or an image input ("supports_vision") that its provider's
           catalogue states otherwise for the same model. The line names the entry, the field, the value the
           file declares and the one the catalogue gives, and sits in its own section of the summary, which
           says it changes nothing: the run's exit status, the deletions and the retries are what they would
           be without it. "--sheets" proposes the correction in a pull request of its own, which merges itself when
           nothing but sheet values changed (see THE SHEET CORRECTIONS). Only a field both sides state is compared, so an entry with no sheet and a catalogue silent
           on a field give nothing (see THE SHEETS and THE SHEET CORRECTIONS).
WARNING    two sources of an announced retirement contradict each other (see THE SECOND SOURCE OF ANNOUNCED
           RETIREMENTS): the earliest day is kept, and both sources and what each says are named. Not a
           finding of its own: it qualifies a NOTICE, and holds nothing back.
BACK       OpenRouter only: a commented-out id without ":free" whose ":free" twin is now free. A
           commented-out ":free" id is never BACK: it is free whenever it exists, so it cannot have
           been commented out for its price, and its being free again is no news -- that is the
           guardrail "nemotron-3.5-content-safety:free", commented out for being no generator.
NEW        an id the file does not know. Known ids are those of the active and the commented-out
           entries, and those a "# drift-ignore: <provider>/<id> -- <reason>" line names, which is
           how a model examined and turned down stops being reported without an entry of its own.
           <provider> is one of the names above: "sambanova/<id>" for SambaNova, "kilo/<id>" for
           Kilo Gateway, "ovhcloud/<id>", "requesty/<id>" and "centai/<id>", "aionlabs/<id>", "anthropic/<id>", "voyageai/<id>", "axforge/<id>", "sealion/<id>", and "nvidia/<id>" for
           the entries that read "nvidia_nim/<id>", where the entry itself reads "openai/<id>". A Mistral id is known when one
           of its "aliases" is. Each carries its usage (see above), shown on its line.

Free-tier eligibility is machine-readable on OpenRouter, as ":free" and a price of "0", on Kilo
Gateway, as "isFree", on Requesty, as the two prices at 0, and on Vercel AI Gateway, as "availableToFreeTier" on
its models page. Every other provider publishes it only in prose, on a pricing page, so a NEW model there is listed as one
to examine, never claimed free, and the summary links the page of each provider listed there
(PRICING_PAGES, a table the selftest holds to the providers it can be needed for): the link is a
convenience, the free tier is still checked by a person.

A NEW id of a chat model that neither pull request of additions carries (see "PROPOSING WHAT IS NEW"
below), or every such id when the run proposes nothing, is listed in the summary, and in the body of the pull
request of the models to verify when there is one, with an entry to complete, ready to paste: the
"model:" with its
provider prefix, a model_name proposed the way the file's own names are made (the id with its dots
turned to dashes, and the provider's name as a suffix for the providers whose names carry one, a
name already taken getting it anyway), and the "litellm_credential_name" (the "api_key" of a keyless
gateway, which is a literal marker) and the "api_base" most of that provider's existing entries use.
A provider with no entry yet gets a placeholder for the credential. Pasted as it is, it is an active entry;
for one that is not routed to, a "# " goes in after the two spaces of indentation of each line, as
the file's other commented-out entries have it (a "# " in front of the indentation is a comment
this check does not read as an entry), and the reason goes above, with the provider's page and the
date, which only a person can write. The snippets are left out when they would take the text past
the size GitHub accepts.

THE SHEETS
----------
The template gives each text entry a sheet in its "model_info", as its provider serves the model, and a catalogue
can say it too, so each reader keeps, per id, the fields of its answer that state one (a count that is not a
positive whole number, 0 being how some lists say "unknown", is no statement). What each states:

  provider    context window            longest answer                   image input
  openrouter  "context_length"          "top_provider".                  "architecture"."input_modalities"
  and kilo,                             "max_completion_tokens"          holds "image"
  bazaarlink,                           (BazaarLink's list has none)
  meganova                              (nor has MegaNova's)
  gemini      "inputTokenLimit"         "outputTokenLimit"               -- (no field)
  groq        "context_window"          -- (only the answer for one      -- (no field)
                                        model has "max_completion_tokens")
  mistral     "max_context_length"      -- (no field)                    "capabilities"."vision"
  deepseek    "context_window"          "max_output_tokens"              "input_modalities" holds "image"
  cloudflare  "context_window" property -- (no property)                 "vision" property, which only a model
                                                                         that takes images has
  requesty    "context_window"          "max_output_tokens"              "supports_vision"
  ovhcloud    "context_length"          "max_completion_tokens"          -- (no field)
  aionlabs    "context_length"          "max_completion_tokens"          the input side of "architecture"."modality"
  anthropic   "max_input_tokens"        "max_tokens"                     "capabilities"."image_input"."supported"
  vercel      "context_window"          "max_tokens"                     "modalities"."input" holds "image"

NVIDIA's list gives an id and nothing else, Z AI and Cent AI document no such field, and no active entry is
Cerebras' or SambaNova's, so none of them is compared. A field a catalogue has no name for is never compared whatever the file says,
and neither is one the file does not declare. What a sheet means is the template's comment, not this one's.

THE SHEET CORRECTIONS
---------------------
"--sheets DIR" proposes, in a pull request of its own, the value each difference above gives, and nothing else of
the file. It is edited text like a deletion, and read back like one. The line it rewrites is the one line
"max_input_tokens", "max_output_tokens" or "supports_vision" of the entry's own "model_info", with its indentation,
spacing and trailing comment kept and only its value replaced; a field the entry does not declare is never
added. It leaves to a person, and says why in the pull request and in the summary, a difference it cannot make
that way: a line written through Jinja, an entry in a loop or in the "else" of a block, a line a block of the entry
makes conditional, a "model_info" in flow style, a value not written as a number or as true or false, a rewrite
that does not read back, or a pull request already carrying its limit. The read-back holds each rewrite alone and
all together to being the original with exactly those values changed: the same lines but those, the file
rendered with every provider key given equal to the original's but for those values, no rule broken that was
not already, and the Jinja blocks unchanged (the lines rewritten hold no Jinja, so the file renders alike for
every other set of keys, which is why that rendering, the slow one a deletion repeats, is not).

Like every pull request of the workflow it carries the catalogue of what the gateway serves and the figures file that
catalogue shows, in the commit of its template: with "--scores" the figures of its entries are written beside the
template as "sheets_scores.json", and the workflow generates the catalogue from the two. The sheet guard of the job that
writes holds the template alone to sheet values.

The pull request is closed, with a comment, only when "sheets.json" says the run is complete -- every provider
of SHEET_PROVIDERS with an entry that declares a sheet had its catalogue read, a missing key or an error
meaning that nothing was seen -- and no difference is left, rewritten or not. Where an entry sets a length
("max_tokens" or "max_completion_tokens"), a new longest answer under it or a new window not above it makes
"check_compose_template.py" refuse the pull request: the body says which entries, and the length is a choice
that stays a person's. Nothing here is a judgment on whether the catalogue is right, but a value its provider
publishes for its own model needs none, so the pull request merges itself under the conditions of
"dependabot-auto-merge.yml" (one commit of the Actions bot, nothing changed in the template but the value of up to
SHEETS_MAX_VALUES sheet lines, the catalogue and the figures file that follow it rewritten beside it as they are in
every pull request of the workflow, no "À relire" section in the body, every check green, the head level with main), and
the body says what a person still reads when it cannot: a value a person disagrees with after the merge is
corrected by a commit on main. The two sections that hold it back, the entries CI will refuse and the differences
left to a person, sit under the one heading "À relire" that the deletions use.

THE SECOND SOURCE OF ANNOUNCED RETIREMENTS
------------------------------------------
Several providers announce nothing in their API (Google's lists no deprecation), so the providers' own
signals alone leave a model that is about to go unreported. LiteLLM's public price map, the
"model_prices_and_context_window.json" of its repository, gives some models a "deprecation_date", and it is
read as a double check of those signals: once per run, with no key, over a public address, and no model is
ever called. Each entry of the file, active or commented out, is looked up in it under the key LiteLLM holds
the model by, "<prefix>/<id>" (the prefix of its "model:" for the native providers, nvidia_nim for NVIDIA,
and the provider's own name for SambaNova and OVHcloud, which the file reaches as "openai/<id>"). Kilo Gateway,
Requesty, Cent AI and Aion Labs have no key in the map, and are skipped rather than looked up as "openai/<id>",
which would read the deprecation of OpenAI's own model of that name. Only a real day of the calendar is read
from it, and only that day is ever shown.

What the two sources say of an entry the provider still lists is combined:

  both silent                                   nothing
  one announces, the other is silent            a NOTICE saying which source said it; the map "silent" is a
  (or does not carry the model)                 model it carries with no date, or one it does not carry
  both announce the same day                    a NOTICE citing both
  the sources contradict: two different days,   the retirement is kept, on the earliest day, and a WARNING
  or the provider states in so many words       names both sources and what each says, in the summary and in
  that the model is active against a day of     the body of the pull request of the deletions
  the map

A provider "states the model is active" only where it says so with a flag: Groq's "active": true, and the
"deprecated": false of Cerebras, SambaNova and Cloudflare. A provider that merely lists a model with no
deprecation field says nothing, and so does a null date. A provider that flags a model with no day
("deprecated": true, "active": false) and a day of the map do not contradict: there is no day to differ. The
map has no way to state that a model is not deprecated, so the opposite contradiction cannot occur. A provider
whose catalogue could not be read leaves the map alone to speak, and the notice says the catalogue was not
read. A day that has passed while the provider still lists the model is a NOTICE like any other, which says
the date has passed: it deletes nothing, since a deletion rests on the provider's catalogue alone, and a model
its catalogue no longer lists is RETIRED whatever the map says of it.

A map that cannot be read (a failed request, an answer that is no JSON object, one in which no entry names a
"litellm_provider") is the error of that source: the summary and the pull request of the deletions say so, and
it changes neither the exit status, nor what is deleted, nor the coverage, nor the retries and the issue, which
are the providers' catalogues' alone. What the providers announce is reported all the same.

DELETING WHAT A PROVIDER HAS RETIRED
------------------------------------
RETIRED and GONE are the one kind of finding that needs no judgment: the provider's own catalogue
no longer lists the id, so the model cannot be called, and CLAUDE.md says what becomes of such a
model.

A list can omit a model that is still served, so on the providers whose API answers for one model
by its id (LOOKUPS: Gemini, Groq, Mistral) a finding is acted on only once the provider has been
asked for the model itself. One it still serves leaves the findings and is listed apart (SERVED in
the report, a section of the summary). One it answers 404 for is deleted. Any other answer leaves the
finding to a person, with that answer in the report, and so does a route that cannot be believed:
it has to answer 200 first for a model the list does name, of the same shape (with a slash in its
id or without, since a slash may not be routed like a plain id). The references document the route
and not the status of an unknown id, which is why nothing is deleted on any answer but a 404. The
other providers, whose API has no such route, are deleted from on their list alone, as before --
bar those of INCOMPLETE_CATALOGUES, whose list is known to omit models that are served: an active
entry is deleted only when asking the provider says the model does not exist, as above.

"--apply" deletes, for each such id, in a single pass over the file:

* every entry attributed to it, active or commented out, and the model_name's slot in each of the
  four fallback keys of both sections. The blank line that separated an active entry from the next
  goes with it, and so does the comment written right above it when that can describe nothing
  else (below).
* of an active entry, the comment lines directly above it, from the last section banner down,
  when they hold no "drift-ignore:" line, name no model_name or id of an entry that stays, and
  no entry that stays follows the deleted one without a comment of its own (past blank lines and
  Jinja statements; a following entry that is deleted too is read through). They are listed under
  "Commentaires supprimés avec elles".
* of a commented-out entry, the reason prose that belongs to it alone. A run of entries shares the
  reason above its first (see above), so the reason stays while an entry of the run does, now over
  the first that stays, and goes when the last one does. A section banner goes with a run only when
  the banner is itself the reason ("SambaNova -- not routed to: ..."); one that is a heading over
  entries that may stay ("Cerebras & Groq") is kept, and so is a "# drift-ignore:" line, which is a
  statement about an id and not about the run. A Jinja statement written between the reason and
  its run ("{% if has.Groq %}" over the entries) is read through, as the rendering does, when it
  closes right after the run: the statement stays and the reason goes with the run, provided it
  says "not routed", names no model that stays, and no entry that stays follows the run once the
  statements are read away (the reason would then be that one's as well). Otherwise it stays, and
  is listed under "À relire".
* when the file is the repository's template, the lines of the other files that are a deleted entry's own, each
  whole (deletion_companions): a row of any table of "docs/ROUTING.md" that names deleted entries and no other; in
  the router contracts, its mapping under "models:" or "speech:" and its item in a list of "routers:" or
  "placements:" (a last resort, a candidate, a placement, with the lines under it), with the key of a router of
  "placements:" left with no item; and its declaration in LITELLM_CALLED_BY_NAME and its row of
  LITELLM_WINDOW_UNPUBLISHED of "check_compose_template.py". Each file is read back as itself less those keys, items and
  declarations, or keeps all its lines; an item that would leave its list empty stays. The job of the workflow that
  writes pushes the three files only as main's less such lines, and the gate merges them only so (the "companion guard"
  both carry). A line that names a deleted entry and is none of its own -- the placement of an entry that stays written
  "after:" it, a row that also names an entry that stays, a comment -- is prose, and is listed under "À relire" with the
  comments of the template.

What it leaves where it is, because only a person can tell, is every comment: none is rewritten, and
a comment can say what is no longer so. Verification reads the structure of the file, not its
prose, so the pull request body lists under "À relire", by their line numbers in the new file,
the places a deletion may have made false:

* the comment above a deleted ACTIVE entry when it was not safe to delete it with the entry (it
  names a model that stays, holds a "drift-ignore:" line, or an entry that stays follows with no
  comment of its own, so that it may describe that one as well), and the reason above a statement
  over a deleted run that it was not safe to delete with it. A model that stays named only as the
  version that replaces the entry or as the model its provider routes its requests to, in the forms
  of CROSS_REFERENCE_FORMS, does not hold the comment back: that comment is still about its own
  entry. The entry's own names are read away first, so that its id as another provider writes it
  ("Verified by ...: <provider>/<id>") is not taken for that provider's entry;
* the reason over a run of commented-out entries some of which are gone, kept over the ones that
  stay, which may count them ("All seven ids below") or name one that is gone;
* a section banner left over no entry at all;
* any other comment line naming a deleted model_name, or a deleted id that no entry that stays
  carries (a word match, so "gemini-3-8-flash" is found and "gemini-3-8-flash-lite" is not). The
  lines of a commented-out entry are YAML and not prose, and of a "drift-ignore:" line only the
  reason is: the provider/id it sets aside may end in the id of another provider's model.

One kind of mention leaves that list: a comment that names a deleted model as the version that replaces another entry,
when the next run corrects it by itself in the ready pull request (AN OLDER VERSION WHOSE REPLACEMENT IS GONE, below). That
is established by the plan the next run follows, made on the file as the deletions leave it (followed_mentions), and
the body then lists the comment under a heading of its own, which does not hold the merge. Where the plan has no
answer, the comment stays under "À relire".

That list is what the tool can find, not everything a deletion may have made false. It does not
see a heading that names a provider none of whose entries is left ("Cerebras & Groq" over the
Groq entries alone), nor a provider-qualified mention ("distinct from Groq's qwen3.8-27b") of an
id that a surviving entry of another provider carries too, which the bare-id match leaves alone.
The pull request is read by a person, whose job this is.

The plain offline run holds the repository's template to giving that list nothing for any model
deleted alone (lone_deletion_problems): it deletes each in turn with the code above, nothing
rendered, and fails wherever review_items or deletion_companions would put something under "À
relire", bar a cross-reference in the forms of CROSS_REFERENCE_FORMS and the "after:" line of
another entry's placement, a person's decision that the deletion still lists for a person to take
again. That is CLAUDE.md's rule that a comment describes only the entry right below it, and what
lets a deletion merge alone. It reads no other file given with --config: a fixture's run of
commented-out entries under one reason is there to test how a deletion handles one.

What it refuses to delete, leaving the finding in the summary and in the body of the deletion pull
request with the reason, and writing nothing
for that model (all of its entries or none):

* a model_name that a cascade starts from (the virtual routers: "pro", "flash"...), or that a
  "model_group_alias" points at, since what should answer for that name is a choice;
* the last target of a cascade, decided on the whole set at once and for each of the sets of provider keys
  separately (key_set_plan says which), not on the union: the cascade that holds the members of a single
  provider is empty for the sets of keys that leave that provider out. Two models that are each the other's only
  companion in a cascade are neither of them deleted;
* a cascade slot that is not a line of its own (a flow list, "- flash: free-one"), which this does
  not edit, and a name that is used anywhere else in the file, which it knows nothing about: in a
  Jinja statement or expression (the rows of a "head" table it can write back apart), or in a place
  the YAML reading does not declare;
* a deletion that would take part of a Jinja block, or a line of a Jinja statement that runs over
  several lines. The statements that open or close a block wider than the entry they sit next to --
  the "{% endif %}" after the last entry of a provider's block, the "{% if %}" of the next block --
  are not part of that entry: they stay, and the block is left empty, which renders as nothing. What
  the net behind that does refuse is a set of lines that takes a statement of a block and leaves
  another part of the same block behind: the "else" branch re-parented under the "if" condition,
  the entry after an "{% endif %}{% if %}" handed the condition of the one deleted. A statement
  that opens no block ("set x = 1", "include") is never taken, and a file whose blocks do not pair
  up is not edited at all;
* anything whose result fails verification, whatever the reason: each deletion is tried alone and
  read back, then all of them together. The result must parse; it must break no offline rule the
  original did not already break; it must have as many Jinja blocks opened as closed, as a second
  net behind the check above; and it must be, parsed, the original model list without the deleted
  entries and the original cascades without their slots, with the commented-out entries and the
  "drift-ignore:" lines the original had besides -- and the same for the file rendered with each
  set of provider keys, none of which may be left with an empty cascade. That comparison is written
  apart from the editing, so that the one is not wrong in the way of the other;
* a commented-out entry whose body goes on past a bare "#" line, which cannot be told from prose;
* every id of a provider whose catalogue lists no model at all: an empty answer is a failed read,
  not a provider that retired everything. A catalogue that could not be read (an HTTP error, a
  wrong shape) yields no finding to begin with, as ever;
* every id of a provider whose catalogue omits more than half of the ids the file holds for it,
  once that is three or more: a short but valid answer (a key that sees another tier, a truncated
  page, a provider in an incident) is what a mass retirement looks like too, and a deletion pull
  request of a hundred lines rewritten at every run on its word is not worth the risk. The summary
  lists them, and a person decides.

THE HEAD TABLE
--------------
A router is an alias of the first model of its cascade, as written, whose provider has a key, and the template
says which in a "set head" table, one row per router: "'flash': 'a' if has.Groq else 'b' if
has.Mistral else 'c'". That is a copy of the order of the cascades, and a deletion that takes a
model a row names has to write the row again. It is written FROM THE CASCADES and never patched: the
file is rendered for the sets of providers that key_set_plan gives with each row naming a model no entry is, so
that no head is left out of its cascade, the first member of each router's cascade is read, and
the row is made of the providers in the order their first member comes in the cascade, with the
model that is there whatever the keys as its last term (or "false" when there is none). The row is
checked against those sets before it is kept. Taking a provider's first model out can
move the provider behind another, which is why a name is not simply replaced.

A row is written again only when the same writing gives exactly the row as it stands in the
untouched file: a row tuned by hand, or already out of step with its cascade, is not trusted, and
its models are refused as before. The result must also leave every router's order, its alias's target and then
its cascade, the original's without the deleted models, for those sets. A pull request that rewrites a row ADDS
lines, so `dependabot-auto-merge.yml` does not merge it by itself: a person reads the rows, which
the pull request lists. And the job of "LiteLLM_model_drift.yml" that pushes it, which holds the
token that writes, accepts a changed line only if it is such a row, naming entries of the file and
providers the template declares ("check_drift_publish_guard.py" plays that rule).

THE RANKINGS
------------
Where a NEW chat model would go in a cascade is a question of figures, which someone used to look up by
hand: the pull requests of additions now carry them, and the summary for a NEW model neither carries.
With MODEL_DRIFT_ARTIFICIAL_ANALYSIS_API_KEY set, the run reads
Artificial Analysis's free API (GET https://artificialanalysis.ai/api/v2/language/models/free, the key
in the "x-api-key" header, 100 requests per 24 hours, one made per page of the answer and at most
MAX_PAGES per run) and the summary gains a table of each
NEW chat model's intelligence index, coding index, output speed and blended price, then a suggested place
per router: before the first member of that router's order (its head, then its cascade) the ranking scores lower on the figure
that decides it (intelligence for "pro", "flash" and "code-agent", coding for "code", speed for
"flash-lite"), or after the last one. The source is named in the summary with its day, as the terms of
use of that API ask, and the figures are shown as published.

* It is optional the way a provider's key is, and no more than that: without the key the report says
  "not covered" and the run is the same; a failed read is reported, with the HTTP status and nothing
  else, and changes neither the exit status, nor what the run covers, nor what it deletes. The
  ranking is not a catalogue of a provider, so it is kept out of "result[providers]" for this. An
  answer is read page by page ("page" parameter) for as long as its "pagination.has_more" says so;
  one still saying so after MAX_PAGES is a failed read, not a partial one, since a table made of a
  part of the models would place a new one against the wrong neighbours. The endpoint this replaces
  (/api/v2/data/llms/models) was retired by Artificial Analysis and answers 410 Gone, which is
  reported like any other status.
* The figures are read from the shape the free tier documents: the indexes under "evaluations", the
  speed under "performance_v3" (its headline mean of the end-to-end output speed) and the two prices
  under "pricing". The "performance" block is not read: its fields were retired, and answer null.
  That tier publishes no blended price, so the one shown is the 3 to 1 blend of input and output
  Artificial Analysis defines for it, computed here, and none when either price is missing. Its
  reference marks the coding index deprecated: when it goes, the figure is none and the table shows a
  dash.
* Those requests are counted per key and per day, and a day holds three attempts and every run the
  rebuilding of a pull request starts: given --artificial-analysis-answers, a run reads again the pages
  an earlier run of the same day (UTC) kept in that file, checked like an answer, and asks only what it
  lacks; it then keeps the pages of every source of Artificial Analysis it read whole, the ranking and
  the speech endpoints, and nothing of one it could not read, which the next run asks again. The
  workflow carries the file from run to run as an artifact of its own "read" job, which its gate finds.
* The matching is a guess and is shown as one. A NEW model is matched to an entry of the ranking
  only when the last segment of its id, or the provider's name for it, equals that entry's slug or
  name once squashed to lower-case letters and digits, of four characters at least ("o3" says too
  little), and only when exactly one entry does: two is no answer. Every matched row says by which
  of the two it was matched, and is to be checked before a place is taken from it. The members of a
  cascade are matched the same way, the ones the ranking does not know being left out of the count,
  which the place states ("3 membre(s) classé(s) sur 5").
* A place is a suggestion, never applied by anything: it compares one figure. The one eligibility it
  does judge is speed, for "flash" and "flash-lite", the routers whose cascade is chosen for it: a
  model slower than the slowest member the ranking knows a speed of is given no place, and one whose
  speed is unknown (or against which no member has a speed) is said not evaluated. A speed of zero or
  less is read as unknown, since the real answer gave 0.0 to models that serve (an inference from what
  was observed: the API's reference does not say what it sends for a speed it did not measure). It says
  nothing of the rest of what makes a model eligible (tool calls and context for "code-agent", the
  free tier, the reasoning-effort variant a match can land on) nor of how a cascade also groups its
  models by provider.
* The answer is untrusted text like a catalogue's: names are cut to plain words, a figure that is
  not a finite number is none, and the key is replaced by "***" wherever an error could carry it. The
  job that writes holds no such key, as with the others.

THE FIGURES THE CATALOGUE SHOWS
-------------------------------
"--scores PATH" is the figures file "docs/catalog_scores.json": the intelligence index and the time to the first answer
token of the Artificial Analysis record each entry is mapped to by the router contracts, at the level it is called at
(never a record whose level is unverified), and the capabilities index and the code position of its model in Epoch AI's
archive, which this run already reads. The file the path names is read first, as the figures of the run before; a source
this run did not read (no key, an error, none asked) keeps what that file held of it, with its day, and one it read
replaces it, a figure it no longer gives being dropped. The file is rewritten in place when "--apply" deleted something,
so that the entries that went take their figures with them, and for each pull request of additions "<kind>_scores.json"
is written beside its template, for the entries of that template, and "sheets_scores.json" beside the template of the
sheet corrections, which has the entries of main's. Nothing is written otherwise, so a run that changes
nothing leaves the file alone. The file is held to its shape by "figures_problems" and written the one way
"render_scores" writes it, which "generate_catalog.py --check" requires of every copy: it is data, numbers within
bounds for entries of the template, and nothing a reader of those sites could write into it is more than a wrong figure.

Its section "reference" keeps, for the ladder page, every record the two sites give of the models of the creators of
REFERENCE_CREATORS, routed or not, one section per site, carried like the entries' figures when a site is not read. A
record is a name of plain characters (REFERENCE_NAME), a creator of that table, a level, figures within REFERENCE_BOUNDS
and a release day, and nothing else: a name a site wrote otherwise is left out, never cut or escaped.

Its section "creators" keeps, for the ladder page, who made the model of each entry, as the record the entry is linked to
says it: the creator of its Artificial Analysis record, else the organisation of its row of LMArena. A source that was not
read keeps what the file held for an entry it gives nothing of, and a name is plain characters (REFERENCE_NAME) or left out.

PROPOSING WHAT IS NEW
--------------------
"--proposals DIR" proposes the NEW models, whatever their kind, in two pull requests of their own, which the
workflow keeps: the ready one merges itself under the "additions guard" of "dependabot-auto-merge.yml", and only a
person merges the one to verify. They are split by how much the run knows of each model,
never by its provider. A model of a usage other than chat is written with its "model_info.mode" and the
access group of that mode, after the provider's last entry of the same mode (its last entry of no mode when
it has none).

An active entry whose mode has a router is also given a slot, because an entry that has a router and is in
none of its cascades is one the template's own checks refuse. The slot is the safe place, the TAIL of the
cascade, written under the provider's key condition ("{% if has.Groq %}") unless the router has that provider
alone, so that the cascade holds no name the rendering does not have; the person who reviews moves it. A text
model goes to the tail of Auto-Flash-Lite (the router that takes every model that answers, held to no threshold),
and the rules that write the cascades ("generate_cascade_order.py") then move it, in the same pull request, to the one
router of Auto-Pro, Auto-Flash and Auto-Flash-Lite its figures give it; Aion Labs' to Auto-Fiction, Anthropic's to Auto-Paid. A slot never changes the "head" table: a tail is never the first member, and it is
verified for the key sets that matter (slot_keysets_problem). A model whose router does not route to its
provider (a Groq speech model, since only Gemini has a key that serves Auto-TTS) cannot be given the slot the
template needs, so it is a report line with that reason, its entry being written by hand along with the "head"
row. A commented-out entry has no slot.

  * embeddings: addressed by its own name alone, the way the template's embedding entries are, so with no slot.
    Cloudflare's are written through its OpenAI-compatible endpoint, with the "api_base" read from the
    environment, modelled on the entry that already has it;
  * speech, transcription, decision, extraction, rerank: written with their mode and group, and a slot at the tail
    of Auto-TTS, Auto-STT, Auto-Decision, Auto-Extraction or Auto-Rerank;
  * image, video, moderation, ocr: the kinds of model the gateway has no router, no client and no key
    group for. They are written with LiteLLM's mode for them and a group named for the kind, with no slot, and
    the pull request of the models to verify says the gateway has nothing for that kind yet, so that the person
    keeps it or turns it down by a "drift-ignore" line;
  * realtime: a Live API session, written with LiteLLM's mode "realtime" in the group of the text models, as the
    template's Live entries are, and called by name, with no slot: a session held open is no request a cascade
    could replay;
  * audio: a model that takes or gives audio beside text through LiteLLM's chat route, written as a chat entry with
    the same remark;
  * a role-play model of a provider whose catalogue tags it so (MegaNova's "best_role_play"), which the router of its
    kind holds (SPECIALISED_ROUTERS): written in the ready pull request, as any model whose free tier is known, in the
    group of that router and at the tail of its cascade, since its kind is the provider's own statement and no reading
    of its card or its id;
  * any other specialised model (SPECIALISED_USAGES): a chat entry with no slot, called by name, in the pull request of the
    models to verify, after an active entry of its provider, whatever the run knows of it, since its kind is a reading
    of its card or its id that a person confirms. The pull request declares it where a model called by name is declared
    (below). A thumbs up on its comment writes it in the ready pull request, under the note of the person who kept it,
    with its two declarations saying so, and still with no slot; a thumbs down sets it aside like any other;
  * agent, music: no mode of LiteLLM's fits them and the chat route does not reach them, so they stay report lines
    that say what they are;
  * a model of which the kind is not known has no mode to write, and stays a report line.

Each text entry carries the sheet its catalogue states ("model_info.max_input_tokens", "max_output_tokens",
"supports_vision", as THE SHEETS reads them), and nothing its catalogue does not state. Against the repository's own
template (main gives "companions" the texts of "docs/ROUTING.md" and "check_compose_template.py"), each pull request
also writes what the checks that hold the template require of an entry it adds: a row at the end of the table of its
router in "docs/ROUTING.md" for each slot in "Auto-Flash-Lite", "Auto-Fiction" or "Auto-Paid", whose level says it is
not set and whose other cells say "à compléter" for a person, and, for such a member whose catalogue states no window,
a row of LITELLM_WINDOW_UNPUBLISHED in "check_compose_template.py" saying so; for a specialised entry, a row at the end
of the section of the entries called by name in "docs/ROUTING.md" and one of LITELLM_CALLED_BY_NAME, each saying what it
is, and, once a person kept it, on which day. They are built from the slots and the specialised items alone, the same
way by the job that writes, carry no day of the run and are read back by "check_routing_document.py"
(routing_problem). A text model of Groq or Cloudflare is left a report line there: that check requires a length of
its answer, which is a choice and which no catalogue gives (SHORT_DEFAULT_ANSWER_PROVIDERS).

A model of a usage other than chat has no ranking to be matched to. It is ready when its provider's API or
page states its free tier and the file already serves the usage through that provider (route_known: an entry of
the mode, active or commented out), which shows LiteLLM has the route under that prefix; any other is to
verify, whose body says which of the two is missing. A kind the gateway has no router for (an image, a moderation
or an OCR model) is no obstacle: a free model that can be called is taken, whether or not a client uses its
kind, and is written in its own mode, in no cascade, called by name; check_compose_template.py judges only the
modes of its routers, so such an entry needs no declaration beside it. Whether LiteLLM has the route is not asked
of LiteLLM's code: it is what the file already serves.

A chat model needs no figure to be ready. One of the ranking of Artificial Analysis (certain_match) or of
Epoch AI's capabilities index (epoch_figure: the one entry whose display name, squashed, is the id's last
segment, squashed) places it, both being read for every model and both shown; with neither, it is written all the
same, marked "unmeasured" in its item, and goes to the tail of the free members of its router, as CLAUDE.md says of
a model no ranking measures. A model is held back for it only when neither source was read, since "not measured"
would then say nothing.

* "ready", ready for review: a model of which the run holds every fact an addition needs -- its free
  tier, stated by its provider's own API or page (FREE_CATALOGUES: OpenRouter's ":free", both prices
  "0", Kilo's "isFree", Requesty's two prices at 0, "availableToFreeTier" on Vercel's page, the Free plan's "freeRows"
  of Groq's rate-limits page, whose row also gives the limits the entry carries, and "Free" in both price columns of
  Z AI's pricing page, a price by the token on AxForge's, a limit without a key by the day or less in the headers of
  OVHcloud's answers; FREE_LISTED names the providers whose page or answers say it), and, for a model that
  is no chat one, a route the file serves already, or one LiteLLM's own dispatch has a handler of its own for (see
  LiteLLMLookup; a refusal sets the model aside instead). A provider whose free tier becomes machine-readable is added to
  FREE_CATALOGUES, and nothing else changes;
* "to_verify", opened as a draft: a model of which at least one of those facts is missing
  (missing_facts: a free tier neither the API nor a page states, no route that the file or LiteLLM's dispatch shows, or neither ranking read). Its body says, for each model, which
  fact is missing and how to get it: for a free tier, the page to open and what to look for on it
  (FREE_TIER_CHECKS, held to PRICING_PAGES by the selftest), the comment with its date to write above
  the entry, and the "drift-ignore" line that sets the model aside if the answer is no; for the
  ranking, where to look the model up; and for every model a command that reads it in the provider's
  catalogue and prints nothing secret (a keyed one runs in the LiteLLM container, whose environment
  holds the key under the name the entry reads it from).

Each entry is modelled on its provider's last entry in "model_list" -- its last active one, else its
last commented-out one -- whose key and base it copies (a keyless gateway's, KEYLESS_GATEWAYS, copies
its literal marker and, for Kilo's, writes the "extra_headers" that blank the Authorization header, which
that gateway answers 401 to otherwise; OVHcloud's go through the relay, which drops it, and write none), and written right after it (after the comment
block, for a commented-out one, so that a run and its reason stay together), under a comment of a
fixed text that says where it comes from and when; it is commented out, with a "not routed" reason
to replace, when the provider has no active entry. Neither pull request puts a model anywhere but at the
tail of a cascade (above): the body gives its figures and its suggested place in each router (THE RANKINGS), which are
suggestions computed on a ranking under revision, or, for a model the ranking does not measure, says
it is not placed by a figure and goes at the end of the free members of the routers that can hold it: a
model with no measure is never set aside for that, only a model that is not free, retired or not
callable is. A model merged, or set aside by "drift-ignore", is known and never proposed again.

What is proposed is a provider, an id, a name and, for a usage other than chat, the usage, or, for a text model whose
catalogue states it, its sheet, written to "proposals.json" with whether every source the kind draws on was read;
the job of the workflow that writes builds the file and its rows from those alone, by the rules build_additions()
and addition_companions() follow, and pushes it only when it is the text this script
built and read back (addition_problem: it renders, breaks no offline rule the file did not, holds the
file's entries and the proposed ones and every cascade as it was). It refuses what this refuses: an
id or a name of another spelling than ADDITION_ID and ADDITION_NAME, a name that is a word of the
file, a ready model of a provider whose API does not state its free tier, an id of such a provider
whose ids all end in a suffix (FREE_SUFFIX: OpenRouter's ":free") that does not, an id already an
entry or set aside, an entry to model one on that does not read its key through a credential (or, on a
keyless gateway, whose key is no plain marker) or whose base is not https, more than PROPOSAL_LIMIT entries. It
also refuses, alone, an entry whose credential the file does not declare: the command of the body reads the
variable behind it, which only this script needs. A NEW
model this cannot propose -- of a spelling the file is not written with, of a provider with no entry,
past the cap, or one whose body would be too long -- is listed, with the reason and its entry to
complete, in the body of the pull request of the models to verify, and in the summary.

AN OLDER VERSION WHOSE REPLACEMENT IS GONE. An older version of a line stays commented out under a reason that names the
version that replaces it. When no entry of the file has that name any more, active or commented out, the reason is false,
and the ready pull request corrects it (replacement_plan), from the file alone, whatever run deleted the entry:

* it is "repointed" when an active version of the same line, newer than it, gives everything it gives: at least its
  window, images and tool calls where it has them, and prices it does not undercut by 10 % for a prompt of any length
  it takes. The newest such version is named, in one line of a fixed text (REPOINTED_NOTE), and the lines of the
  entry stay as they are;
* it is re-activated when no such version covers it, on the terms of a NEW model: listed free by its provider, a known
  route, a sheet, a slot and rows, and a file that reads back;
* it is left to a person, with the reason in the summary and in the body of the pull request of the models to
  verify, when a fact is missing: the version named is not a newer one of the same line by its name, the catalogue was
  not read or no longer lists the model, or states no window, price, image input or tool calls for one of the two.

The line is the name of the entry without its version (versioned_line), a size or a tier being part of it, since the
id of a version that is gone went with its entry. Only a comment that opens as that of an older version, that is
the entry's alone and that names no other entry is touched, and only for a provider whose catalogue states all the
comparison asks (REPLACEMENT_CATALOGUES).

A NEWER VERSION THAT TAKES A PLACE. A new chat model of a provider of REPLACEMENT_CATALOGUES whose name says it is
newer than an active one of its line takes that entry's place in the ready pull request (replacement_of): the older
entry is commented out under a note that names the new one, and loses its slots and rows. A free one asks what a
repoint asks; a paid one a window, a longest answer, images and tool calls at least equal and no price higher at any
length of prompt (covering). A higher price goes to the pull request to verify, where a thumbs up replaces; a missing
fact, something lacking or a line the names do not tell, where it adds beside; an entry a placement of the router
contracts names is never replaced. Of two new versions of a line, the newest alone takes a place.

What no entry is made of rides on the body of the pull request it concerns (carried_sections), which
notifies the people it is assigned to: a commented-out model free again on OpenRouter or OVHcloud on the ready one
(on the one to verify when no ready one is opened), the NEW models no pull request proposes on the
one to verify, and an announced retirement (NOTICE) on the deletion pull request, under a heading that
does not hold its merge. A section that would take a body past the size GitHub accepts loses its
entries, then itself. Whatever has no pull request to ride on that run is in the summary only.

THE ROUTER CONTRACTS
--------------------
".github/LiteLLM_router_contracts.yaml" says what each router is held to: a threshold, written as an
ANCHOR, "at least as good as that model", whose figure is read at every run and never copied into the
file, on one of two scales -- the intelligence index (on the version the file names), from the Artificial
Analysis ranking for an entry of the template or from Epoch AI's capabilities index for a model that
index names, or, for "code", the code position described below -- or NO threshold, for a router that takes
every model that answers. A threshold on the index may carry a "margin", in points of the index and 0 where it
is omitted: a member conforms while its figure is no more than the margin under the threshold, and the report
says the margin wherever it says the threshold. The threshold splits a router into two groups, each ranked by its
figure: every member at or above it first, then every member below it. The file also gives each router's TIME
LIMIT ("time_limit"), how its members are ordered, the members exempt from the threshold on purpose (the last
resort), what each provider's free quota counts ("levels"), and, for each entry of the template, the Artificial
Analysis record that describes it at the reasoning level the entry is called at, with the page that gives that
level, or "unknown". "flash-lite" and "flash" have a limit on the mean time to the first answer token, as
Artificial Analysis measures it at the level an entry is called at, and "pro" has none. The three make a LADDER:
each falls back on the router under it by naming it in its cascade, so a member has ONE home among them, the
highest whose threshold and limit it meets, and is reached from every router above it; a member over its router's
limit is "over_limit", and a member with no measured time stays, after the members that have one. Which members a
router of that ladder holds is written by "generate_cascade_order.py"; this report says the verdict. Otherwise time
only orders: every router puts the best quality first, the time deciding between members whose quality is less than
the router's "tie_margin_points" apart.

The unit of routing is model plus level: Artificial Analysis has one record per level, told apart by the
suffix of its name. The report gives, for each member of the ladder, the level the quota rule gives it: the
highest router of the ladder one of the model's levels belongs in, at the level the climb reaches among those that belong
there (one more index point may cost at most "level_step_seconds" of waiting), since a model has one home among those
routers at one level; where LiteLLM sends the provider no level, none. The rule is reported and never applied: changing the level of an entry, or
adding an entry for another level, changes what a provider is sent and stays a person's. "code-agent" derives from "code": it is ranked as
"code" is, and its cascade is the cascade of "code" without the members that cannot take tools, which the
report checks and whose differences it lists. The file carries a "status", provisional until the
maintainer validates it and validated after, which the summary says.

The capabilities index (ECI) of Epoch AI is read from the same archive as the code positions (the member
"epoch_capabilities_index/eci_scores.csv", a figure per display name, under the same caps and the same
allow-list; the other members of that folder are never opened), with the same attribution. It measures
nearly every model the ranking has no index for, and the file declares how to turn it into the scale of the
intelligence index: calibration points, joined by a line that goes on past its ends with the slope of the
end segment and is never below 0. Every figure so obtained is an ESTIMATE, said "estimé" wherever it is
shown. It is used for two things. A threshold may name a model of that index ("epoch") and then is the
converted figure. A member the ranking has no index for at the level it is called at, whether it has no
record, an index-less record or a level that is not verified, is placed on the converted index of the model
its entry names ("eci"), ordered by it like any other with the margin and the time rule (the time that breaks a
tie is the ranking's, so an estimate has none, while the time limit holds the delay the ranking measures at the
called level whatever placed the index); the index of the ranking always wins where it exists. Where the index
was not read, an anchor on it cannot be read, nothing is judged against it and the summary says so, as for an
entry that cannot be read; a name the index no longer holds is listed as stale, and is information.

"code" is ranked on its CODE POSITION, read from Epoch AI's benchmark data (benchmark_data.zip, free, no
key, CC BY 4.0, to be cited with the day it was read) by the online run that has the contracts, after the
ranking the contracts stand on. Five of its files are read and no other (DeepSWE, SWE-bench Verified,
CursorBench, Terminal-Bench, ALE-Bench: WebDev Arena and any design or interface arena measure design, and
are never opened): the archive is held in memory, its members are found by their exact names, each is cut
at a size, a row that is not a model version with a finite score is left out and counted, and a model
version listed several times keeps its best score. In a file, the position of a score is one more than the
number of model versions of the file whose score is strictly greater, over the number of model versions of
the file, as a percentage: a smaller figure is better, and every version of the file counts, effort
variants included. The position of a member in a file is that of the best score among the versions its
entry lists for that file, and its code position is the median of its positions over the files where it
has one, two at least: with fewer it has none, which is not the same as a bad one. A position belongs to
the member alone and depends on no cascade, so "code-agent", which derives from "code", is ranked as
"code" is. A threshold on this scale is an anchor "code_epoch" naming, per file (two at least), the versions
that stand for a model, with the "name" the report shows; its position is computed exactly as a member's,
and a member conforms while its position is no more than the threshold's plus the margin, which "code" has
none of.

A member with no code position of its own (no version listed, none found, or found in one file only) but
with an effective intelligence (the ranking's index, or the estimate from the capabilities index) is
placed on an ESTIMATED position: the file's "code_fallback" gives points [index, position], the index
going up and the position never, joined by straight segments and kept at the first and the last position
beyond them, since the calibration holds no model there. Such a position is said "estimé" wherever it is
shown, is judged against the threshold like any other, and has no time of its own, as no estimate has. A
member with neither stays where it is, flagged unrankable. The router puts the members that have a
position first, the smallest first, the shorter time deciding between two members whose positions are
less than the router's "tie_margin_points" apart (an estimated member has no time and goes last among
them); the last resort and the members past the threshold go to the tail as for every other router. A read
that fails, whatever the reason (the network, a size, the shape of the archive, no usable row), is
reported as "not read" in that section and changes nothing else: the threshold of "code" is not found and
judges nobody, and the intelligence index orders the cascade, as it did before any of this. The status
the summary shows is what the run read, never what the file declares. The plain run reads no archive.

It is a report and nothing else. The summary gains a section "Contrats par routeur" (and no other
text carries it) with, per router, a table of its members (record, level called, intelligence, time,
speed, the level the quota rule gives, the verdict), the order the contract would give against the
current one, the outcome of each threshold the contract proposes to compare, and for a derived router how its
cascade differs from the one it must be; then the entries without a mapping, those with no record, the
names the file keeps that the template no longer has, the mappings whose slug the ranking no longer has
("stale") and those called at a level the ranking does not cover. A verdict is "conforme", "sous le
seuil" (the member goes to the last resort tier, it is not removed), "au-delà de la limite" (the member leaves
for the next router of the ladder), "inclassable" (no index, or, for a router ranked on code, no code position),
or "variante non
vérifiée" (the level is unknown and the family has several, or the ranking has the family at other levels
only). No member is removed from a cascade by it,
whatever its verdict: a member with no index stays where it is, flagged, until the fallback is read. It is
computed from the ranking the run already read, by the job that holds the key, from the template as it
stood before any deletion; it changes no cascade, no entry and no row of the "head" table, never changes
the exit status, never blocks the deletion pull request, and says only the kind of error when its
computation fails.

The plain offline run reads the file too, and fails on its structure alone: a router that does not exist
or has no contract, a number that is not a number, a value with no reason, a mapping with fields that are
wrong (no tools declaration, say), a threshold anchor that is not well formed or a threshold on two scales, a
conversion of the index into a code position that does not go the way it should, a file that cannot be
read, a key written twice. It reads it only
against the repository's template (or the file given by "--contracts"), since a contract written for one
template means nothing against another. A name the file keeps that is no entry of the template any more,
in a mapping or in a last resort, is NOT a failure: the deletion pull request is merged by a gate
that wants CI green, and a deletion leaves exactly that behind. The plain run prints one notice line for
each such stale row and exits 0, and the summary lists them under "Correspondances sans entrée", for a
person to remove from the file.

UNTRUSTED TEXT
--------------
What a catalogue says -- an id, a name, a date -- ends up in the log, in a summary, in a pull request
and in a snippet someone pastes, and is read as untrusted. An id is offered as NEW only when it is
spelt the way ids are (letters, digits and "._:/+~-", with the "@cf/" Cloudflare puts in front of its
own as the one "@" allowed, no "::", no "//", so that no address and no workflow command can be one);
any other piece of an answer that is shown is cut to plain words, in which no newline, backtick, "@"
(bar that "@cf/"), angle bracket, square bracket or "::" survives, and is shown in a code span. The
catalogue's members are never filtered, since an id is retired by not being among
ALL of them. No key and no response body is ever printed: a failed read says its HTTP status and
nothing else (the reason phrase can carry a key as the body can, and HTTP/2 has none), whatever
else of an error is shown has every key of the run replaced by "***", and the summary shows it in a
code span. A redirect is never followed, since the keys travel in the
headers of the request, which urllib sends again to wherever the redirect points: it is reported
as the HTTP status it is.

A catalogue that could not be read is an error for that provider, reported with the HTTP status and
nothing else: the answer's body is never printed, because a provider may echo the key back in it
(DeepSeek does: "Your api key: ****ogus is invalid", measured with a bogus key). Above all, a failed
read never turns into "every model retired".

WHAT IT DELIBERATELY DOES NOT DO
--------------------------------
* It never adds a model to main, and never writes a reason a person has not. Every claim in the list
  cites the provider's own page and the date it was checked. A deletion can cite the catalogue it
  read and the day it read it, and the pull request body does; an addition is a choice, and a reason
  is somebody's statement, so what the check produces for those -- the pull requests of additions and
  of sheet corrections, BACK, NOTICE -- is where a person's check starts, not a substitute for it.
* It opens no pull request and pushes nothing: it edits a file and writes the texts it is given
  a path for (the summary, the catalogues it could not read, the pull request, the commit message,
  the coverage, the count of what it did not delete, the proposals, the sheet corrections). The workflow that runs it does
  the rest, the issue included, whose text it writes itself.
* It calls no model, bar the one-token probe of a provider of INCOMPLETE_CATALOGUES for an active entry
  its list omits. A listed model can still refuse a given key -- Google restricts
  Gemini 2.5 to accounts that used it before -- and only LiteLLM's own health check on the node
  would see that.
* It does not read OpenRouter's "/api/v1/models/<id>/endpoints". A removed slug answers there with
  200 and "endpoints": [] -- and so does "openrouter/free", the free router "flash" falls back on,
  measured 2026-09-27. The route cannot tell the two apart; the catalogue can.
* It does not report a commented-out entry's deprecation: nothing routes to it. Once it is
  actually retired, it comes back as GONE.
* It does not cover what a key cannot see. A keyed provider's catalogue is the one of the account
  behind the key, so a model reserved to another tier or region is invisible to it.
* It does not read the rate limits, the prices outside OpenRouter, or whether a provider still
  offers a free tier at all -- those live in prose only.
* It does not decide where a model goes. The rankings give a number and a suggested place; the order
  of a cascade stays a choice made by a person, with the router's other constraints in mind.

Its verification cases are Python literals rather than fixture files, for the reason CLAUDE.md
gives: a fixture on disk is reachable by "ansible-lint --fix", which has rewritten one here before.
They live in "check_LiteLLM_model_drift_selftest.py", beside this script, which "--selftest" runs
and which can be run directly. The online cases are fed canned catalogues, so the selftest needs no
network and no key.

Run it from the repository root:

    python3 .github/scripts/check_LiteLLM_model_drift.py --selftest
    python3 .github/scripts/check_LiteLLM_model_drift_selftest.py
    python3 .github/scripts/check_LiteLLM_model_drift.py
    python3 .github/scripts/check_LiteLLM_model_drift.py --online --summary /tmp/summary.md

and, on a checkout you can throw away, what the workflow runs:

    python3 .github/scripts/check_LiteLLM_model_drift.py --online --apply --summary /tmp/summary.md \\
        --unreadable /tmp/unreadable.txt --pr-body /tmp/pull_request.md \\
        --commit-message /tmp/commit.txt --coverage /tmp/coverage.txt \\
        --undeleted /tmp/undeleted.txt --proposals /tmp/proposals --sheets /tmp/sheets
"""

import argparse
import ast
import bisect
import collections
import copy
import csv
import datetime
import decimal
import functools
import html
import http.client
import io
import itertools
import json
import os
import re
import statistics
import sys
import textwrap
import traceback
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.stderr.write(
        "PyYAML is required by this check (see requirements.txt): pip install -r requirements.txt\n"
    )
    raise SystemExit(2)

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "templates" / "LiteLLM_config.yaml.j2"

# LiteLLM's four fallback keys, read under both sections, as "check_LiteLLM_account_isolation.py"
# does: the three besides "fallbacks" name model groups just as well.
FALLBACK_KEYS = (
    "fallbacks",
    "default_fallbacks",
    "context_window_fallbacks",
    "content_policy_fallbacks",
)
SETTINGS_SECTIONS = ("router_settings", "litellm_settings")

COMMENT = re.compile(r"^[ \t]*#(?P<text>.*)$")
COMMENTED_ENTRY = re.compile(r"^-\s+model_name\s*:")
# An entry of the rendered model list, to name the one a YAML error sits in.
ENTRY_NAME = re.compile(r"^\s*-\s+model_name\s*:\s*(?P<name>\S.*?)\s*$")
REASON = re.compile(r"\bnot\s+rout(?:e|ed|ing)\b", re.IGNORECASE)
DRIFT_IGNORE_START = re.compile(r"^\s*drift-ignore\s*:")
DRIFT_IGNORE = re.compile(r"^\s*drift-ignore\s*:\s*(?P<target>\S+)\s+--\s+(?P<reason>\S.*?)\s*$")

# The variables "templates/LiteLLM_config.yaml.j2" reads: a provider's block is written when its
# variable is a non-empty string, and the template reads nothing else but the switches below.
PROVIDER_KEY_VARIABLES = tuple(
    "Artificial_Intelligence_LiteLLM_%s_API_key" % provider
    for provider in ("Gemini", "Mistral", "Groq", "OpenRouter", "DeepSeek", "Cloudflare", "Zai", "Requesty", "NVIDIA",
                     "Cent_AI", "Aion_Labs", "Vercel_AI_Gateway", "Anthropic", "Voyage_AI", "AxForge", "Synap", "BazaarLink", "MegaNova", "Typhoon", "Moondream", "SEA_LION", "Inpherio")
)
# What the template reads besides the keys: switches of the configuration itself, which have no say in its model
# list. They are given here at their default, which is the state every deployment starts in, so that reading one is
# no finding; any other name is still one, since an unknown name would be "not given" without a word.
TEMPLATE_SWITCHES = {"Artificial_Intelligence_LiteLLM_disable_env_credential_login": False}
JINJA_EXPRESSION = re.compile(r"\{\{.*?\}\}", re.DOTALL)
JINJA_STATEMENT = re.compile(r"\{%.*?%\}", re.DOTALL)
JINJA_COMMENT = re.compile(r"\{#.*?#\}", re.DOTALL)
JINJA_COMMENT_LINE = re.compile(r"^\s*\{#.*#\}\s*$")
# What a Jinja expression becomes in the file made parsable: a cascade named by one ("{{ alias }}: *anchor")
# is the list of its anchor under another name, and is not a cascade of its own to name in a message.
JINJA_PLACEHOLDER = "JINJA"
JINJA_TAG = re.compile(r"\{%-?\s*(end)?(\w+)(.*?)-?%\}", re.DOTALL)
# The Jinja statements that open a block and the "end..." that closes it.
JINJA_BLOCKS = ("if", "for", "macro", "call", "filter", "block", "with", "raw", "autoescape")

# Substrings of an id that name a use other than chat, each with that use. The first that an id holds
# decides, so a marker precedes the more general one it contains ("transcribe" before "voxtral", "native-audio"
# before "audio"). Only the last segment of an id is read: a vendor's name ("fish-audio/...") says nothing of what
# one of its models is for. They name a NEW model's usage only, and never touch RETIRED.
USAGE_MARKERS = (
    # A detector that reads a video, an image or a sound answers no route LiteLLM calls: these come before the
    # markers of those media ("image", "speech", "audio") and before the text detector it would otherwise read as.
    ("video-detect", "media-detector"), ("image-detect", "media-detector"), ("audio-detect", "media-detector"),
    ("speech-detect", "media-detector"), ("voice-detect", "media-detector"), ("deepfake", "media-detector"),
    ("whisper", "transcription"), ("transcribe", "transcription"),
    ("tts", "speech"), ("speech", "speech"), ("orpheus", "speech"), ("playai", "speech"),
    ("embed", "embeddings"), ("rerank", "rerank"),
    # BAAI's General Embedding family names neither in its ids; its rerankers say "rerank", which comes first.
    ("bge-", "embeddings"),
    ("imagen", "image"), ("banana", "image"), ("image", "image"),
    ("veo", "video"), ("lyria", "music"), ("music", "music"), ("sound-effect", "music"),
    ("decision", "decision"),
    ("guard", "moderation"), ("moderation", "moderation"),
    ("ocr", "ocr"),
    ("native-audio", "realtime"), ("-live", "realtime"),
    ("audio", "audio"), ("voxtral", "audio"),
    ("antigravity", "agent"), ("computer-use", "agent"), ("deep-research", "agent"),
    ("robotics", "agent"),
    # The specialised models (SPECIALISED_USAGES), by the name of a family whose card says what it is for: the
    # fallback where a catalogue carries no card, after every marker above so that none of those reads otherwise.
    # A product name is a guess, which costs when wrong a report line in place of an addition.
    ("shieldgemma", "moderation"), ("safety", "moderation"),
    ("translat", "translation"), ("-mt", "translation"), ("summar", "summary"),
    ("morph", "code-apply"), ("-apply", "code-apply"), ("schematron", "extractor"), ("arrow", "svg-or-caption"),
    ("sonar", "search"), ("toast", "search"), ("phonellm", "voice-agent"), ("sea-lion", "domain"),
    ("toolcall", "tool-calls"), ("tool-call", "tool-calls"), ("gliner", "extractor"), ("-pii", "extractor"),
    ("detector", "detector"), ("-detect", "detector"),
)
CHAT = "chat"
UNCLASSIFIED = "unclassified"
# The "model_info.mode" an entry of a usage needs where the file has one: an entry of no mode is a text
# model, and each of these modes has an access group of its own (check_compose_template.py holds the groups
# to its own table, and the selftest holds the two tables to each other). The first five are served by a
# router or a client of the gateway; the rest are the modes LiteLLM has for kinds of model the gateway has no
# router, no client and no key for yet, which an addition still writes so that a person keeps it or turns
# it down.
USAGE_MODES = {"transcription": "audio_transcription", "speech": "audio_speech", "embeddings": "embedding",
               "decision": "evaluation", "extraction": "extraction", "realtime": "realtime",
               "image": "image_generation", "image_edit": "image_edit", "video": "video_generation", "rerank": "rerank",
               "moderation": "moderation", "ocr": "ocr"}
# A live session's mode has no group of its own in check_compose_template.py, whose default is the text models'.
USAGE_GROUPS = {"transcription": "STT", "speech": "TTS", "embeddings": "Embeddings",
                "decision": "Decisions", "extraction": "Extraction", "realtime": "LLM",
                "image": "Images", "image_edit": "Image-Edit", "video": "Videos", "rerank": "Rerank",
                "moderation": "Moderation", "ocr": "OCR"}
# The pairs (model_info.mode, provider) that LiteLLM cannot call, kept by hand, each with its reason and the source it
# was read in. The provider is spelled as this script names its catalogue and as "model:" prefixes it ("openrouter"); one
# the two spell differently ("voyageai" and "voyage") needs a row in each spelling.
# A catalogue may list a model of such a kind all the same, and an entry written for it answers an error to every call:
# no entry of a pair is active in the template ("check_compose_template.py" refuses it), and no pull request of
# additions proposes one. A row goes the day LiteLLM calls the pair, and a commented-out entry of it comes back then.
UNCALLABLE_PAIRS = {
    ("moderation", "cloudflare"): (
        "LiteLLM's moderation sends every call to a /moderations route of an OpenAI-style client, and get_llm_provider "
        "(litellm/litellm_core_utils/get_llm_provider_logic.py) has no Cloudflare case to give it another base; "
        "Cloudflare's OpenAI-compatible API serves chat completions, embeddings and, for GPT-OSS, responses, and no "
        "moderations route (read 2026-12-02), so no LiteLLM call reaches a Cloudflare guard model, which only its own "
        "text-generation route runs"),
    ("rerank", "openrouter"): (
        "LiteLLM's rerank has no OpenRouter configuration: get_provider_rerank_config (litellm/utils.py) falls back to "
        "the Cohere one for a provider it does not name, and the generic branch of litellm/rerank_api/main.py raises "
        "'Unsupported provider: openrouter' (read 2026-11-29), although OpenRouter has a /api/v1/rerank route"),
}
# The call types whose route under a provider's prefix LiteLLM's own dispatch can be asked, each with the function of
# LiteLLM that dispatches it, which the report names. The question is put by LiteLLM_dispatch_probe.py in a job of the
# workflow of its own, which holds no key, and its answers reach this script as a file it takes for data: this script
# never runs LiteLLM and never starts an interpreter that has it. The probe's docstring says how a verdict is made and
# why a provider LiteLLM serves through its generic client is neither a yes nor a no. A usage that is not here
# (moderation, whose every provider the generic client serves) has no lookup, and the route of a model of it stays to be
# verified.
LITELLM_DISPATCH = {"rerank": "litellm.rerank", "embeddings": "litellm.embedding",
                    "transcription": "litellm.transcription", "speech": "litellm.speech",
                    "image": "litellm.image_generation", "ocr": "litellm.ocr",
                    "decision": "litellm.decisions", "extraction": "litellm.extraction",
                    "realtime": "litellm._arealtime", "video": "litellm.video_generation"}
# The pairs whose answer is known, which the probe always asks: a provider LiteLLM routes and one it refuses for a call
# type driven by calling it, and one of each for every other way a verdict is read (the probe's docstring says which).
# A file that does not give them as they are is not taken, whatever else it says.
LITELLM_CANARIES = {("rerank", "cohere"): "supported", ("rerank", "openrouter"): "unsupported",
                    ("decision", "openrouter"): "supported", ("decision", "groq"): "unsupported",
                    ("extraction", "cloudflare"): "supported", ("extraction", "groq"): "unsupported",
                    ("realtime", "gemini"): "supported", ("realtime", "openai"): "supported",
                    ("realtime", "groq"): "unsupported",
                    ("video", "gemini"): "supported", ("video", "groq"): "unsupported"}
# What the file of answers may be: a small text, a version of the shape of LiteLLM's releases, and one verdict of three
# for each pair asked and no other.
LITELLM_ROUTES_LIMIT = 65536
LITELLM_VERSION = re.compile(r"[0-9]{1,4}(?:\.[0-9]{1,5}){1,3}(?:\.?(?:post|dev|rc|a|b)[0-9]{1,4})?")
LITELLM_VERDICTS = ("supported", "unsupported", "unknown")
# The lookup of this run, set by main() when the run was given the file of answers: None means no lookup was made, and
# every route stays to be verified.
ROUTE_LOOKUP = None


def litellm_prefix(provider, usage=None):
    """The prefix LiteLLM's dispatch sees for this provider's entries of this usage: the one "model:" starts with, "openai" for a
    provider reached through an OpenAI-compatible base, and for the image models of OPENAI_IMAGE_ROUTES and the rerankers of
    COHERE_RERANK_ROUTES."""
    return addition_model(provider, "model", usage or CHAT).split("/")[0]


def litellm_pairs():
    """The [usage, prefix] pairs the probe is asked, the canaries' included: every call type with a lookup under the prefix of
    every provider this script reads."""
    prefixes = sorted({litellm_prefix(provider) for provider in PROVIDER_LABELS} | {prefix for _, prefix in LITELLM_CANARIES})
    return [[usage, prefix] for usage in LITELLM_DISPATCH for prefix in prefixes]


class LiteLLMLookup:
    """What LiteLLM's dispatch says of each (usage, prefix): "supported", "unsupported" or "unknown", from the version of
    LiteLLM named in "version". A lookup that failed carries "error" instead and answers nothing. It is built by parse() from
    the file the probe job uploaded, which is data from a job that ran a package nobody here reviewed, and by hand in the
    selftest, which is why the answers are an argument."""

    def __init__(self, answers, version, error=None):
        self.answers = dict(answers)
        self.version = version
        self.error = error

    @classmethod
    def parse(cls, text):
        """The lookup that the text of the probe's file gives, or one with the reason it gave none. Anything that is not
        exactly what the probe writes is refused whole: a size, a version, a pair or a verdict that is none of what
        this script asks for."""
        refused = cls({}, None, "le fichier des réponses de LiteLLM ne se valide pas")
        if not isinstance(text, str) or len(text.encode("utf-8")) > LITELLM_ROUTES_LIMIT:
            return refused
        try:
            said = json.loads(text)
        except ValueError:
            return refused
        if not isinstance(said, dict) or set(said) != {"version", "canaries", "answers"}:
            return refused
        version, answers = said["version"], said["answers"]
        if not (isinstance(version, str) and LITELLM_VERSION.fullmatch(version) and isinstance(answers, dict)
                and said["canaries"] is True):
            return refused
        pairs = {tuple(pair) for pair in litellm_pairs()}
        table = {}
        for key, verdict in answers.items():
            parts = key.split(" ") if isinstance(key, str) else []
            if len(parts) != 2 or tuple(parts) not in pairs or verdict not in LITELLM_VERDICTS:
                return refused
            table[tuple(parts)] = verdict
        if any(table.get(pair) != verdict for pair, verdict in LITELLM_CANARIES.items()):
            return cls({}, version, "LiteLLM %s ne répond plus comme les deux cas témoins du sondage le savent : aucune de "
                                    "ses réponses n'est prise" % version)
        return cls(table, version)

    @classmethod
    def read(cls, path):
        """parse() of the file at "path", or a lookup that says the file could not be read."""
        try:
            with open(path, "rb") as handle:
                text = handle.read(LITELLM_ROUTES_LIMIT + 1).decode("utf-8")
        except (OSError, UnicodeDecodeError):
            return cls({}, None, "le fichier des réponses de LiteLLM n'a pas pu être lu")
        return cls.parse(text)

    def verdict(self, usage, provider):
        """"supported" or "unsupported" for this usage under this provider, or None where LiteLLM's dispatch does not say:
        a usage with no lookup, a provider it serves through its generic client, or a lookup that failed."""
        if self.error or usage not in LITELLM_DISPATCH:
            return None
        verdict = self.answers.get((usage, litellm_prefix(provider, usage)))
        return verdict if verdict in ("supported", "unsupported") else None


def litellm_report_line(state):
    """One line, in French, on what the run read of LiteLLM's dispatch: the version and the call types asked, or why nothing
    was, which leaves the route of every non-chat model to be verified."""
    if state.get("error"):
        return ("Routes de LiteLLM : **non lues** à cette exécution (%s), donc la route de chaque nouveau modèle qui n'est "
                "pas du chat reste à vérifier." % state["error"])
    return ("Routes de LiteLLM : lues dans le code de LiteLLM %s, sans IA, pour %s ; les autres types de modèle "
            "(modération) n'ont pas de recherche et restent à vérifier."
            % (state["version"], ", ".join("`%s` (`%s`)" % pair for pair in LITELLM_DISPATCH.items())))


def route_lookup(lookup=None):
    """The lookup a call uses: the one it is given, or this run's."""
    return ROUTE_LOOKUP if lookup is None else lookup


def litellm_verdict(provider, usage, entries, lookup=None):
    """"supported" or "unsupported" for a NEW model of this usage under this provider where the file does not already
    serve the usage through it, and LiteLLM's dispatch says; None otherwise, which leaves the route to be verified."""
    lookup = route_lookup(lookup)
    if lookup is None or usage not in LITELLM_DISPATCH or route_known(entries, provider, usage, lookup):
        return None
    return lookup.verdict(usage, provider)


def litellm_uncallable(provider, usage, entries, lookup=None, date="1970-01-01"):
    """The reason written in the comment of the entry of a NEW model LiteLLM's dispatch refuses, in English, on one line of
    printable ASCII with no brace, or None. It names the function, the prefix and the day, and no version: the run re-asks
    LiteLLM for it at every run and re-activates the entry the day LiteLLM supports it, so the reason cannot go stale, and the
    version is in the report."""
    if litellm_verdict(provider, usage, entries, lookup) != "unsupported":
        return None
    return "%s refuses the %s prefix (read %s)" % (LITELLM_DISPATCH[usage], litellm_prefix(provider, usage), date)


def litellm_source(lookup, usage):
    """Where a verdict was read, in French, for the sentences that carry one."""
    return "`%s` de LiteLLM %s" % (LITELLM_DISPATCH[usage], lookup.version)


# The endpoints LiteLLM sends a kind of model of a provider to through its generic OpenAI client, where the probe can say
# neither yes nor no (that client works for a provider that has the endpoint): the run asks the endpoint itself, with no key
# and an empty body, whether it is there. LiteLLM's "vercel_ai_gateway/" prefix sends speech and transcription to the
# OpenAI-compatible base, while Vercel AI Gateway serves them on endpoints of its own, under /v4/ai/
# (vercel.com/docs/ai-gateway/modalities/text-to-speech and .../speech-to-text, read 2026-12-08).
PROVIDER_ROUTES = {("speech", "vercel"): "https://ai-gateway.vercel.sh/v1/audio/speech",
                   ("transcription", "vercel"): "https://ai-gateway.vercel.sh/v1/audio/transcriptions"}
# What an answer says of the path: 404 is no endpoint there, and a refusal of the request itself (a body it cannot read, a
# method) shows one. Anything else, a refusal for want of a key included, says nothing of the path.
ROUTE_ABSENT_STATUSES = (404,)
ROUTE_SERVED_STATUSES = (400, 405, 415, 422)
ROUTE_READ = 4096


def read_route(opener, url):
    """{"state", "status"}: "absent", "served" or "unread" for the endpoint at "url", asked with an empty JSON body and no key,
    and the HTTP status or the kind of failure that says so."""
    headers = {"User-Agent": USER_AGENT, "Content-Type": "application/json", "Accept": "application/json"}
    try:
        opener(url, headers, ROUTE_READ, b"{}")
    except urllib.error.HTTPError as error:
        state = ("absent" if error.code in ROUTE_ABSENT_STATUSES else "served" if error.code in ROUTE_SERVED_STATUSES
                 else "unread")
        return {"state": state, "status": "HTTP %d" % error.code}
    except urllib.error.URLError as error:
        return {"state": "unread", "status": "network error: %s" % safe_text(error.reason, ERROR_READ)[:80]}
    except (OSError, ValueError, http.client.HTTPException) as error:
        return {"state": "unread", "status": "network error: %s" % error.__class__.__name__}
    return {"state": "served", "status": "HTTP 200"}


def read_provider_routes(opener, result, entries):
    """[{"usage", "provider", "url", "state", "status", "written"}] for each endpoint of PROVIDER_ROUTES the run has a use for:
    one a NEW model of its kind and provider would be sent to, or one entries of the file were written uncallable for, whose
    report says the day the endpoint answers ("written"). The others are not asked."""
    found = []
    for (usage, provider), url in PROVIDER_ROUTES.items():
        report = next((each for each in result["providers"] if each["name"] == provider), None)
        new = report is not None and any(finding["kind"] == "new" and finding.get("usage") == usage
                                         for finding in report["findings"])
        written = any(entry.get("uncallable") and entry["fields"].get("mode") == USAGE_MODES[usage]
                      and (attribute(entry["fields"].get("model"), entry["fields"].get("api_base")) or (None,))[0] == provider
                      for entry in entries)
        if new or written:
            found.append(dict(read_route(opener, url), usage=usage, provider=provider, url=url, written=written))
    return found


def route_absence(result, provider, usage, entries, date="1970-01-01"):
    """The reason written in the comment of the entry of a NEW model whose provider has no endpoint where LiteLLM sends its
    kind, as litellm_uncallable() words one, or None: where the run read that endpoint absent, and the file does not already
    serve the kind through the provider."""
    read = next((each for each in result.get("routes") or () if (each["usage"], each["provider"]) == (usage, provider)), None)
    if read is None or read["state"] != "absent" or route_known(entries, provider, usage):
        return None
    address = read["url"].split("://", 1)[1]
    host, path = address.split("/", 1)
    return "%s answers 404 to POST /%s, where LiteLLM sends it (read %s)" % (host, path, date)


def route_report_lines(result):
    """One line, in French, per endpoint the run asked: what it answered, what follows for the new models of its kind, and,
    where it answers while entries were written uncallable for want of it, that a person reads them again."""
    out = []
    for read in result.get("routes") or ():
        what = "`POST %s`, où LiteLLM envoie un modèle `%s` de %s" % (read["url"], read["usage"], PROVIDER_LABELS[read["provider"]])
        if read["state"] == "absent":
            out.append("Route %s : **absente** (%s, sans clé) ; les nouveaux modèles de ce type s'écrivent en commentaire, "
                       "comme des modèles que LiteLLM ne sait pas appeler." % (what, read["status"]))
        elif read["state"] == "served":
            out.append("Route %s : **elle répond** (%s, sans clé)%s." % (what, read["status"], (
                " ; des entrées de ce type ont été écrites en commentaire parce qu'elle manquait : elles sont à relire, "
                "LiteLLM peut désormais les appeler, et une personne les réactive après un essai" if read["written"] else "")))
        else:
            out.append("Route %s : **non lue** à cette exécution (%s) ; les nouveaux modèles de ce type restent dans ce "
                       "rapport." % (what, read["status"]))
    return out + [""] if out else []


# The usages the gateway has a router or a client for, or serves by name already: a live session is a socket held
# open, which no cascade can replay, and the template's Live API entries are called by their name. Any other typed
# usage is one it has none for: its entry says so in the pull request, and nothing routes to it.
SERVED_USAGES = {"transcription", "speech", "embeddings", "decision", "extraction", "realtime", "rerank", "image", "image_edit"}
# A model that takes or gives audio beside text through the chat route (Voxtral, an OpenRouter model whose outputs
# are text and audio): written like a chat entry, in the group of the text models, and said in the pull request to
# be of a kind the gateway has no client for.
CHAT_LIKE_USAGES = {"audio"}
# Kinds the run can tell but whose entry it cannot write: no mode of LiteLLM's model_info fits them, and the chat
# route the cascades use does not reach them. Each is a report line with this reason, in French.
UNWRITTEN_USAGES = {
    "agent": "un agent (Gemini le sert par l'API Interactions, et « You cannot access it through generate_content » : "
             "ni la route de chat des cascades ni aucun `model_info.mode` de LiteLLM ne l'atteignent)",
    "music": "un modèle de musique ou d'effets sonores, qui ne répond pas en texte et pour lequel LiteLLM n'a aucun `model_info.mode`",
    "media-detector": "un détecteur qui lit une vidéo, une image ou un son et non du texte, et que ni la route de chat des "
                      "cascades ni aucun `model_info.mode` de LiteLLM n'atteignent",
}
KEPT_APART_PROVIDERS = {"aionlabs"}
# The specialised models, which CLAUDE.md keeps out of the general cascades ("A specialised model stays out of the
# general cascades, and in the list"), each with what it is, in French. They answer on the chat route, so they have no
# mode of their own. The pull request of the models to verify writes each as a chat entry with no slot, called by name,
# with the two declarations that needs ("LITELLM_CALLED_BY_NAME" and the section of "docs/ROUTING.md"), since the kind
# is told by a heuristic a person confirms; the ready one never carries it. A safety or guard classifier is "moderation"
# instead, whose entry is written in a mode of its own and in no cascade.
SPECIALISED_USAGES = {
    "voice-agent": "un modèle d'agent vocal",
    "translation": "un modèle de traduction",
    "code-apply": "un modèle qui applique des modifications de code",
    "extractor": "un extracteur de données structurées",
    "svg-or-caption": "un générateur de SVG ou de descriptions d'images",
    "summary": "un modèle de résumé",
    "domain": "un modèle réglé pour un domaine ou une langue",
    "role-play": "un modèle de jeu de rôle",
    "search": "un modèle de recherche ou de synthèse de sources",
    "tool-calls": "un modèle qui ne renvoie que des appels d'outils, jamais de texte",
    "detector": "un détecteur (contenu généré, deepfake, ou autre)",
    "classifier": "un classifieur",
    "page-reader": "un modèle d'OCR servi en chat, qui lit l'image d'une page",
    "specialised": "un modèle que sa fiche dit spécialisé",
}
# The same, in English, for the comment above the entry and its row of LITELLM_CALLED_BY_NAME.
SPECIALISED_KINDS = {
    "voice-agent": "a voice-agent model",
    "translation": "a translation model",
    "code-apply": "a model that applies code changes",
    "extractor": "an extractor of structured data",
    "svg-or-caption": "an SVG or image-description generator",
    "summary": "a summarisation model",
    "domain": "a model tuned for a domain or a language",
    "role-play": "a role-play model",
    "search": "a search or source-synthesis model",
    "tool-calls": "a model that returns tool calls only, never text",
    "detector": "a detector of generated content, deepfakes or other",
    "classifier": "a classifier",
    "page-reader": "an OCR model served on the chat route, which reads a page picture",
    "specialised": "a model its card says is specialised",
}
# What a chat model's own card says that makes it a specialised one, read in its description (and, on Vercel AI Gateway,
# its tags), case and spacing ignored. The first that matches decides, so the generic phrase comes last. Each is
# written to the phrasing of a card that says it, and none matches a general model whose card lists the task among
# its strengths ("recommended for creative writing, translation, ..."; "Google Search grounding and code execution"),
# which every catalogue read on 2026-11-29 was tried against.
SPECIALISED_DESCRIPTIONS = tuple((re.compile(pattern), usage) for pattern, usage in (
    (r"\bvoice[- ]agents?\b", "voice-agent"),
    (r"\bsafety (?:model|classifier|classification)\b|\bcontent moderation\b|\bguardrail model\b", "moderation"),
    (r"\btranslation model\b|\bmodel for translation\b|\bmachine translation model\b", "translation"),
    (r"\bappl(?:y|ies|ying) (?:the )?code (?:changes|edits)\b|\bfast[- ]apply\b", "code-apply"),
    (r"\bnever (?:generates?|produces?|returns?) (?:any )?(?:text|content|prose)\b"
     r"|\bonly (?:returns?|outputs?|emits?) (?:the )?(?:tool|function)[- ]?(?:calls?|invocations?)\b"
     r"|\b(?:tool|function)[- ]calls? only\b|\bconstrained decoding model\b", "tool-calls"),
    (r"\bextract(?:ing|s|ion of)? structured data\b|\bstructured data extraction\b"
     r"|\bpii (?:detection|recognition|extraction|redaction)\b|\b(?:named )?entity (?:recognition|extraction)\b"
     r"|\bdetects? (?:and (?:masks?|redacts?) )?(?:pii|personally identifiable)\b", "extractor"),
    # A detector of a medium other than text is no specialised chat model but a report line (UNWRITTEN_USAGES).
    (r"\b(?:ai[- ]generated|synthetic|deepfake|fake|manipulated|forged) (?:image|video|audio|speech|voice|media)s? "
     r"detect(?:or|ion)s?\b|\b(?:image|video|audio|speech|voice|media) detectors?\b|\bdeepfake detect(?:or|ion)s?\b"
     r"|\bdetects? (?:ai[- ]generated|synthetic|deepfake|fake|manipulated|forged) (?:images?|videos?|audio|speech|voices?"
     r"|media)\b", "media-detector"),
    (r"\b(?:ai[- ]generated|synthetic|fake|manipulated)(?: (?:text|content))? detect(?:or|ion)\b|\bdetectors?\b",
     "detector"),
    (r"\b(?:text|document|content|intent|topic|sentiment|toxicity|spam|prompt[- ]injection) classifier\b"
     r"|\bclassification model\b|\bguard (?:model|rail)s?\b|\bjailbreak (?:detection|classifier)\b", "classifier"),
    (r"\bsvg\b|\b(?:image|video) captioning\b", "svg-or-caption"),
    (r"\bsummari[sz]ation model\b|\bfor (?:abstractive |extractive )?summari[sz]ation\b", "summary"),
    (r"\bwith search grounding\b|\bsearch[- ]grounded (?:answers|model)\b|\bevidence synthesis\b"
     r"|\bmulti-step retrieval\b", "search"),
    (r"\bspeciali[sz]ed (?:for|in) (?:health|medicine|medical|finance|financial|legal|law)\b"
     r"|\b(?:finance|financial|medical|legal|health)[- ](?:enhanced|tuned|specialized|specialised)\b"
     r"|\bfor knowledge work in\b|\btuned for the [\w\s()-]{1,40}\bregion\b", "domain"),
    (r"\btask[- ]specific\b|\bspeciali[sz]ed (?:ai |language |dnn/cnn )?models?\b", "specialised"),
))
# A tag of Vercel AI Gateway's catalogue that makes a chat model a specialised one.
SPECIALISED_TAGS = {"image-generation": "svg-or-caption"}
CARD_TEXT_LIMIT = 4000  # what is read of a card's description: a paragraph, never a page


def servable(provider, usage):
    """Whether the additions pull requests write an entry for a NEW model of this usage: chat, a usage with a
    mode and a group, and the chat-like ones. A model whose kind the run could not tell (a usage it did not
    classify, or a Cloudflare task it does not know) has no entry to write, since it has no mode, and neither has
    one of UNWRITTEN_USAGES, nor a pair of UNCALLABLE_PAIRS, which LiteLLM cannot call."""
    if (USAGE_MODES.get(usage), provider) in UNCALLABLE_PAIRS:
        return False
    return usage == CHAT or usage in USAGE_MODES or usage in CHAT_LIKE_USAGES


def entry_usage(usage):
    """The usage an item carries: a chat-like one is written as chat, and an item says nothing of it."""
    return CHAT if usage in CHAT_LIKE_USAGES else usage


# Cloudflare names the task of most of its models, but the decision and extraction ones (Clef and Clairic
# families) are told by their id, which is what the template's entries are written for.
CLOUDFLARE_FAMILY_USAGES = (("@cf/cloudflare/clef", "decision"), ("@cf/cloudflare/clairic", "extraction"))

# The title of the section of the pull request body that lists what a person has to read.
# "dependabot-auto-merge.yml" lets the pull request merge itself only when the body has no section
# of this title, and "check_auto_merge_gate.py" holds the two to the same text.
REVIEW_HEADING = "## À relire"
# The title of the section that lists the comments the next run corrects by itself, which asks nobody to read.
FOLLOWED_HEADING = "## Commentaires que la prochaine exécution corrige"
# What the gate of "dependabot-auto-merge.yml" asks of the files generated with the template, in the bodies of the
# two pull requests it merges: said once, since it is the same for both.
GENERATED_FILES_CONDITION = (
    "que le catalogue `docs/CATALOG.md` et les scores `docs/catalog_scores.json`, commités avec le modèle, ne sont "
    "que réécrits (jamais ajoutés, supprimés ni renommés), quelles que soient les lignes qu'ils gagnent ou perdent "
    "et sous un plafond de lignes modifiées, que l'historique `docs/catalog_history.json`, quand il vient avec eux, "
    "garde chaque jour de `main` sauf le dernier et ne fait que réécrire celui-ci ou ajouter le jour du passage, et que "
    "les données de l'échelle `docs/ladder.json`, quand elles viennent avec eux, ne sont que réécrites aussi")

# The exit status of a crash: 0, 1 and 2 mean something, and the status of an uncaught exception
# (1) would be read as drift.
CRASH_STATUS = 70

TIMEOUT = 30
MAX_PAGES = 20
MAX_LISTED = 150  # per section of a body, which GitHub caps at 65536 characters
USER_AGENT = "check_LiteLLM_model_drift (AI-Docker-stack-Ansible-deployment)"


# ------------------------------------------------------------------------------------------------
# Reading the file
# ------------------------------------------------------------------------------------------------

class RenderError(Exception):
    """The template does not render. Its message names the problem and is reported as a finding."""


def ansible_only_hint(message):
    """What to add to a Jinja message that is probably a filter or test only Ansible provides."""
    if message.startswith(("No filter named '", "No test named '")):
        return (" -- probably a filter or test that only Ansible provides: only Jinja2's own are "
                "available to this check (see HOW THE FILE IS READ in the docstring of this "
                "script)")
    return ""


def open_block_line(environment, text):
    """The template line of the innermost "if" or "for" never closed, or None when none is found."""
    opened = []
    expecting_tag = False
    try:
        for lineno, kind, value in environment.lex(text):
            if kind == "block_begin":
                expecting_tag = True
            elif kind == "whitespace" or not expecting_tag:
                continue
            else:
                expecting_tag = False
                if kind != "name":
                    continue
                if value in ("if", "for"):
                    opened.append(lineno)
                elif value in ("endif", "endfor") and opened:
                    opened.pop()
    except Exception:  # the lexer failing is for Jinja's own message to say, not for this helper
        return None
    return opened[-1] if opened else None


def jinja_syntax_finding(environment, text, error):
    """The finding for a Jinja error raised before the template could be rendered."""
    hint = ansible_only_hint(error.message)
    if hint:
        return RenderError("the file cannot be rendered with plain Jinja2 (template line %s): %s%s"
                           % (error.lineno, error.message, hint))
    if error.message.startswith("Unexpected end of template"):
        # The line Jinja reports is the one it was reading when the file ran out: a correct
        # "endif" near the end, not the block left open.
        opener = open_block_line(environment, text)
        if opener is not None:
            return RenderError("the file is not valid Jinja (the block opened at template line %s "
                               "is never closed): %s" % (opener, error.message))
        return RenderError("the file is not valid Jinja (a block is still open at the end of the "
                           "file, template line %s): %s" % (error.lineno, error.message))
    return RenderError("the file is not valid Jinja (template line %s): %s"
                       % (error.lineno, error.message))


def render_every_key(text):
    """The file as this check's plain Jinja2 sandbox renders it with every provider key given."""
    return render_with_keys(text, None)


def render_with_keys(text, given):
    """The file as the sandbox renders it with the provider keys of "given" (a collection of the
    variables of PROVIDER_KEY_VARIABLES) given and the others empty, which the template reads as
    not given; every key when "given" is None."""
    # Imported here and not above, so that the message can name the file that pins it.
    try:
        import jinja2
        import jinja2.meta
        from jinja2 import nodes
        from jinja2.sandbox import SandboxedEnvironment
    except ImportError:  # pragma: no cover
        sys.stderr.write("Jinja2 is required by this check (see requirements.txt): "
                         "pip install -r requirements.txt\n")
        raise SystemExit(2)
    # Ansible's own environment is a sandbox, and the drift run holds the providers' keys.
    environment = SandboxedEnvironment(undefined=jinja2.StrictUndefined, trim_blocks=True,
                                       keep_trailing_newline=True)
    # A variable the template reads and this check does not supply would be "not given" without a
    # word: the template tests each key with "is string", and that test is false on an undefined
    # name instead of raising. So the names are read off the parse, not found out by rendering.
    try:
        tree = environment.parse(text)
        # This compiles the tree, which is where an unknown filter or test outside an "if" fails.
        read = jinja2.meta.find_undeclared_variables(tree)
    except jinja2.TemplateSyntaxError as error:
        raise jinja_syntax_finding(environment, text, error) from None
    # A name the template assigns itself is not an input, whatever branch the assignment sits in:
    # Jinja counts a "set" inside an "if" as undeclared.
    assigned = {name.name for name in tree.find_all(nodes.Name) if name.ctx == "store"}
    unknown = sorted(read - assigned - set(PROVIDER_KEY_VARIABLES) - set(TEMPLATE_SWITCHES))
    if unknown:
        raise RenderError("the file reads %s, which is none of the provider keys and no switch of the "
                          "configuration" % ", ".join(unknown))
    context = {variable: "placeholder" if given is None or variable in given else ""
               for variable in PROVIDER_KEY_VARIABLES}
    context.update(TEMPLATE_SWITCHES)
    try:
        return environment.from_string(text).render(context)
    except jinja2.TemplateSyntaxError as error:  # which an unknown filter outside an "if" is too
        raise jinja_syntax_finding(environment, text, error) from None
    except Exception as error:  # whatever the template's own code raised is a finding, not a crash
        hint = ansible_only_hint(str(error))  # an unknown filter inside an "if" is raised here
        if hint:
            raise RenderError("the file cannot be rendered with plain Jinja2: %s%s"
                              % (error, hint)) from None
        raise RenderError("the file could not be rendered with every provider key given: %s: %s"
                          % (error.__class__.__name__, error)) from None


def entry_around(lines, number):
    """The model_name of the entry that line `number` sits in, or None outside "model_list"."""
    while number >= 0:
        line = lines[number]
        if line.strip() and not line.lstrip().startswith("#"):
            match = ENTRY_NAME.match(line)
            if match:
                return match.group("name").strip("\"'")
            if not line[0].isspace():  # a top-level key: this is not the model list
                return None
        number -= 1
    return None


def yaml_error_text(error, lines):
    """What PyYAML objected to, the text of the lines it points at rather than their number, and
    the entry nearest above them."""
    parts = [part for part in (getattr(error, "context", None), getattr(error, "problem", None))
             if part]
    text = "; ".join(parts) or (str(error).splitlines() or [error.__class__.__name__])[0]

    def line_of(name):
        mark = getattr(error, name, None)
        return mark.line if mark is not None and 0 <= mark.line < len(lines) else None

    problem, context = line_of("problem_mark"), line_of("context_mark")
    # The problem mark is where the parser gave up. For an error "while parsing a ..." the line that
    # is wrong is the one it was parsing from, the context mark, which can be well above it.
    if context is not None and context != problem:
        text += " (from: %s)" % lines[context].strip()
    if problem is not None:
        text += " (at: %s)" % lines[problem].strip()
    anchor = context if context is not None else problem
    entry = entry_around(lines, anchor) if anchor is not None else None
    if entry is not None:
        text += ' [entry "%s"]' % entry
    return text


def neutralise_jinja(text):
    """The file with its Jinja made parsable and every line still on its own line number: a comment
    or a statement goes, an expression becomes a word, and the newlines inside either are kept.
    Deleting lines has to be done on the file as written, so this is how it is located -- the
    rendering that every other rule reads has no line numbers of the file's."""
    def keep_lines(replacement):
        return lambda match: replacement + "\n" * match.group(0).count("\n")

    text = JINJA_COMMENT.sub(keep_lines(""), text)
    text = JINJA_STATEMENT.sub(keep_lines(""), text)
    return JINJA_EXPRESSION.sub(keep_lines(JINJA_PLACEHOLDER), text)


def comment_content(line):
    """The text of a comment line without its "#" and one space, or None for any other line."""
    match = COMMENT.match(line)
    if not match:
        return None
    text = match.group("text")
    return text[1:] if text.startswith(" ") else text


# The "model:" prefix LiteLLM routes each provider it has a provider for by, where it is not the name this check
# gives the provider.
LITELLM_PREFIXES = {"nvidia": "nvidia_nim", "vercel": "vercel_ai_gateway", "voyageai": "voyage"}
NATIVE_PROVIDERS = ("gemini", "groq", "mistral", "deepseek", "cerebras", "openrouter", "cloudflare", "nvidia", "zai",
                    "vercel", "anthropic", "voyageai")
# The providers LiteLLM has no provider of its own for, reached as "openai/<id>" on the host their "api_base" names.
# Kilo's and OVHcloud's entries name the relay of the compose file, under the prefix of each, which sends a request one
# of them refused for quota again from a secondary egress, and drops the Authorization header OVHcloud refuses; their
# catalogues are read at their own addresses, below.
OPENAI_HOSTS = {"sambanova": "api.sambanova.ai", "kilo": "egress_relay:8080/kilo/",
                "ovhcloud": "egress_relay:8080/ovhcloud/", "requesty": "requesty.ai",
                "centai": "api.cent-ai.dev", "aionlabs": "api.aionlabs.ai", "axforge": "api.axforge.ai",
                "synap": "synap402.com", "bazaarlink": "api.bazaarlink.ai", "meganova": "api.meganova.ai", "typhoon": "api.opentyphoon.ai", "moondream": "api.moondream.ai", "sealion": "api.sea-lion.ai", "inpherio": "inpherio.co.uk", "vercel": "ai-gateway.vercel.sh"}
# The one provider whose entries no catalogue backs: OmniRoute is a local gateway that picks among the models the
# machine itself holds, so its virtual "auto/..." routes are listed nowhere upstream and no reader could cover them.
# An "api_base" read whole from the environment, because the address holds the account's identifier: LiteLLM's
# "cloudflare/" provider has no embedding route, so Cloudflare's embedding entries are "openai/<id>" on it.
OPENAI_ENV_BASES = {"os.environ/CLOUDFLARE_EMBEDDINGS_API_BASE": "cloudflare"}
# The providers whose image models are called through the "openai/" route of LiteLLM, each with the base its documentation
# gives for it, because LiteLLM has no image configuration under the provider's own prefix (the probe says so for
# "vercel_ai_gateway": its image generation returns nothing). Vercel's documents "/v1/images/generations" on the
# OpenAI-compatible base (vercel.com/docs/ai-gateway/modalities/image-generation/openai, read 2026-12-02). An image
# model of any other provider whose prefix the probe refuses is written commented out as one LiteLLM cannot call.
OPENAI_IMAGE_ROUTES = {"vercel": "https://ai-gateway.vercel.sh/v1"}
# The kinds that route serves: Vercel documents generation and editing on the same OpenAI-compatible base.
IMAGE_USAGES = ("image", "image_edit")
# The providers whose rerankers are called through the "cohere/" route of LiteLLM, each with the bare host their documentation
# gives for it. A stopgap, not the fix: litellm.rerank refuses the "vercel_ai_gateway" prefix, which is LiteLLM's to route, and an
# issue of this repository follows the one asking LiteLLM for it. Vercel documents a Cohere-compatible Rerank API on its bare host,
# "POST /v2/rerank" with the ids of its catalogue (vercel.com/docs/ai-gateway/sdks-and-apis/cohere-rerank, read 2026-12-09), and
# LiteLLM's "cohere/" provider appends "/v2/rerank" to the base and sends the id less its prefix, with the key as a bearer token:
# played against a local stand-in server on 2026-12-09, nothing sent to Vercel. The day LiteLLM routes the provider's own prefix,
# the row goes and the entries are written under that prefix again.
COHERE_RERANK_ROUTES = {"vercel": "https://ai-gateway.vercel.sh"}
# The prefixes an entry on one of those hosts may carry: "openai/" for chat, speech and vectors, "jina_ai/" for
# AxForge's reranker, whose route LiteLLM's "openai/" provider does not have and whose request shape its "jina_ai/"
# provider speaks, and "cohere/" for the rerankers of COHERE_RERANK_ROUTES. The workflow's builder of additions reads
# "jina_ai/" as no provider's, so an entry of that kind is never the one a new model is written after.
OPENAI_PREFIXES = ("openai", "jina_ai", "cohere")
# OmniRoute's entries reach it through the same relay, under its own prefix.
OMNIROUTE_BASE = re.compile(r"http://egress_relay:8080/omniroute/")


def attribute(model, api_base):
    """(provider, id) for a LiteLLM "model:" value, or None when no catalogue here covers it."""
    if not isinstance(model, str) or "/" not in model:
        return None
    prefix, identifier = model.split("/", 1)
    for provider in NATIVE_PROVIDERS:
        if prefix == LITELLM_PREFIXES.get(provider, provider):
            return provider, identifier
    if prefix == "openai" and api_base in OPENAI_ENV_BASES:
        return OPENAI_ENV_BASES[api_base], identifier
    if prefix in OPENAI_PREFIXES and isinstance(api_base, str):
        for provider, host in OPENAI_HOSTS.items():
            if host in api_base:
                return provider, identifier
    return None


# The model of the entry that picks a router by the complexity of a request: it calls no provider and is no model of
# any catalogue, so nothing is attributed to it, mapped for it or read about it.
COMPLEXITY_ROUTER_MODEL = "auto_router/complexity_router"


def entry_of(item):
    parameters = item.get("litellm_params") if isinstance(item, dict) else None
    parameters = parameters if isinstance(parameters, dict) else {}
    return {
        "name": item.get("model_name") if isinstance(item, dict) else None,
        "model": parameters.get("model"),
        "api_base": parameters.get("api_base"),
        "api_key": parameters.get("api_key"),
        "credential": parameters.get("litellm_credential_name"),
        "item": item,
    }


# The name each router is published under, which is the key of its cascade and of its alias in the template. The
# contracts, the "head" table, the document of the routes and everything below call a router by its short id, so
# the one place a cascade's key is read, "fallback_lists", gives it by that id: a name that is no router's is
# left alone.
ROUTER_PUBLIC_NAMES = {
    "pro": "Auto-Pro",
    "flash": "Auto-Flash",
    "flash-lite": "Auto-Flash-Lite",
    "code": "Auto-Code",
    "code-agent": "Auto-Code-Agent",
    "stt": "Auto-STT",
    "tts": "Auto-TTS",
    "decision": "Auto-Decision",
    "extraction": "Auto-Extraction",
    "fiction": "Auto-Fiction",
    "paid": "Auto-Paid",
    "rerank": "Auto-Rerank",
    "image": "Auto-Image",
    "image_edit": "Auto-Image-Edit",
    "pro-private": "Auto-Pro-private",
    "flash-private": "Auto-Flash-private",
    "flash-lite-private": "Auto-Flash-Lite-private",
    "code-private": "Auto-Code-private",
}
ROUTER_OF_PUBLIC_NAME = {public: router for router, public in ROUTER_PUBLIC_NAMES.items()}
# The routers that have a private twin, each with its twin's short id. A twin is a router of its own, held by the one
# key that may reach nothing but "Private-Data" entries (Open WebUI's second connection): its cascade is its router's
# "Private-Data" members, in its router's order and under the same key conditions, so that its head is private by
# construction. LiteLLM checks a key's groups before each fallback but not the head of a router the key names, which is
# why a key for private data holds these and never the router itself. "generate_cascade_order.py" writes a twin's
# cascade, its row of the "head" table, its alias and its table of "docs/ROUTING.md" from its router's, and nothing
# else ranks or places it: the contracts never name a twin. "check_compose_template.py" holds this table to the role's
# list of the routers of that connection.
PRIVATE_TWINS = {
    "pro": "pro-private",
    "flash": "flash-private",
    "flash-lite": "flash-lite-private",
    "code": "code-private",
}
TWIN_BASES = {twin: router for router, twin in PRIVATE_TWINS.items()}
PRIVATE_DATA_GROUP = "Private-Data"


def router_id(name):
    """The short id of the router published under "name", or "name" when none is."""
    return ROUTER_OF_PUBLIC_NAME.get(name, name)


def fallback_lists(document, references=False):
    """{(section.key, source): [targets]} of every fallback list of a parsed file, "source" being
    None for "default_fallbacks" and a router's short id for a router. A cascade with nothing under it is
    an empty list. A target that is the public name of a router is a REFERENCE to that router's cascade, which
    LiteLLM walks in its turn (a router of the ladder falls back on the router under it, see the contracts): it is
    no member, and is left out unless "references" asks for the targets as written."""
    found = {}
    if not isinstance(document, dict):
        return found
    for section_name in SETTINGS_SECTIONS:
        section = document.get(section_name)
        if not isinstance(section, dict):
            continue
        for key in FALLBACK_KEYS:
            if key not in section:
                continue
            value = section[key]
            where = "%s.%s" % (section_name, key)
            if key == "default_fallbacks":
                found[(where, None)] = [name for name in (value if isinstance(value, list) else [value])
                                        if isinstance(name, str)]
                continue
            for mapping in value if isinstance(value, list) else [value]:
                if not isinstance(mapping, dict):
                    continue
                for source, targets in mapping.items():
                    found[(where, router_id(source))] = [name for name in (
                        targets if isinstance(targets, list) else [targets]) if isinstance(name, str)
                        and (references or name not in ROUTER_OF_PUBLIC_NAME)]
    return found


def fallback_references(document):
    """{router: [short ids]} of the routers each router's cascade refers to, in the order written (see fallback_lists)."""
    return {source: [router_id(name) for name in targets if name in ROUTER_OF_PUBLIC_NAME]
            for (where, source), targets in fallback_lists(document, references=True).items()
            if source is not None and any(name in ROUTER_OF_PUBLIC_NAME for name in targets)}


def router_orders(document):
    """fallback_lists, with each cascade of a router that is an alias of the same section led by the model the alias
    calls: the template renders a router's cascade without its head, which LiteLLM would otherwise call a second time
    when it fails, so the order the file writes is that head and then the rendered cascade. A cascade that starts
    with its head already, the shape the file had before that workaround and will have again once LiteLLM is fixed,
    is that order as it stands; that a cascade holds its head is "check_compose_template.py"'s to refuse."""
    found = fallback_lists(document)
    for section_name in SETTINGS_SECTIONS:
        section = document.get(section_name) if isinstance(document, dict) else None
        aliases = section.get("model_group_alias") if isinstance(section, dict) else None
        for alias, target in (aliases.items() if isinstance(aliases, dict) else []):
            if isinstance(target, dict):
                target = target.get("model")
            key = ("%s.fallbacks" % section_name, router_id(alias))
            if key in found and isinstance(target, str) and found[key][:1] != [target]:
                found[key] = [target] + found[key]
    return found


# The key sets a template is rendered for are built from its conditions, not every set: a template that reads n keys
# has 2^n - 1 of them, which doubled with each provider until the checks that render them outran their time. Each
# condition of the file reads some of the keys, "strength" of them at most, and every assignment of the keys of each
# condition is given to some rendering, so every condition meets its whole truth table. A covering array of that
# strength over every key did the same and more, every case of any "strength" keys, but building it grows with the
# number of groups of that many keys among all of them: one key more in a head's chain made it take minutes in
# every process that reads the file. What a condition needs costs 2^strength sets whatever the number of keys. The
# strength is held to this limit: each key more doubles what the widest condition needs, and the condition has to be
# split so that none reads more keys than that. A condition that is a decision list over its keys (a router's head,
# the first provider given along a chain) reads all of them, which is why the limit sits above what one plain
# condition reads.
KEY_SET_STRENGTH_LIMIT = 10

# Every case of any this many keys is rendered besides, whatever the conditions: a block two conditions build
# together, a cascade whose members each have their own, is no one condition's, and this keeps the cases of a few
# keys across conditions in view for a few dozen sets.
KEY_SET_BASE_STRENGTH = 3


class KeySetRefusal(ValueError):
    """The file has a condition that reads more keys than KEY_SET_STRENGTH_LIMIT: it cannot be rendered for sets
    of keys that hold every case of that condition, so nothing is judged until it is split."""


def key_conditions(text, variables=None):
    """[(line, source, keys)] of every condition of a Jinja file that reads at least one of "variables" (the
    provider keys by default): an "if" or an "elif", a conditional expression and the "if" of a loop. "keys" is
    the frozenset of variables the condition reads, directly, through a name the file sets (read as what it holds)
    and through one item of such a name when it is a mapping written out and the item is named with a constant:
    "has.Gemini" reads the keys of the value of 'Gemini' in "has", and "head['pro']" those of the chain written
    for 'pro', not every key "head" mentions. Raises jinja2.TemplateSyntaxError for text that is not Jinja."""
    from jinja2 import nodes
    from jinja2.sandbox import SandboxedEnvironment
    variables = set(PROVIDER_KEY_VARIABLES if variables is None else variables)
    tree = SandboxedEnvironment().parse(text)
    assigned = {}
    for statement in tree.find_all(nodes.Assign):
        if isinstance(statement.target, nodes.Name):
            assigned.setdefault(statement.target.name, []).append(statement.node)

    def reads(node, seen=()):
        if isinstance(node, nodes.Name):
            if node.name in variables:
                return {node.name}
            if node.name in assigned and node.name not in seen:
                return set().union(*(reads(value, seen + (node.name,)) for value in assigned[node.name]))
            return set()
        if isinstance(node, (nodes.Getitem, nodes.Getattr)) and isinstance(node.node, nodes.Name) \
                and node.node.name in assigned and node.node.name not in seen:
            item = node.attr if isinstance(node, nodes.Getattr) else (
                node.arg.value if isinstance(node.arg, nodes.Const) else None)
            found = [pair.value for value in assigned[node.node.name] if isinstance(value, nodes.Dict)
                     for pair in value.items if isinstance(pair.key, nodes.Const) and pair.key.value == item]
            if item is not None and found:
                return set().union(*(reads(value, seen + (node.node.name,)) for value in found))
        return set().union(*(reads(child, seen) for child in node.iter_child_nodes()))

    lines = text.splitlines()
    found = []
    for node in tree.find_all((nodes.If, nodes.CondExpr, nodes.For)):
        keys = frozenset(reads(node.test)) if node.test is not None else frozenset()
        if keys:
            source = lines[node.lineno - 1].strip() if 0 < node.lineno <= len(lines) else ""
            found.append((node.lineno, source, keys))
    return found


@functools.lru_cache(maxsize=None)
def covering_array(columns, strength):
    """Rows of 0 and 1, "columns" wide, in which every assignment of every "strength" columns appears: IPOG, built
    one column at a time, each row taking the value that covers most of what is still missing, and a few rows
    added for what no row could. Nothing in it is chosen at random: the same size gives the same rows."""
    if columns <= strength:
        return tuple(itertools.product((0, 1), repeat=columns))
    rows = [list(row) for row in itertools.product((0, 1), repeat=strength)]
    for column in range(strength, columns):
        groups = list(itertools.combinations(range(column), strength - 1))
        missing = {(group, values, value) for group in groups
                   for values in itertools.product((0, 1), repeat=strength - 1) for value in (0, 1)}
        for row in rows:
            seen = [(group, tuple(row[each] for each in group)) for group in groups]
            gains = [sum((group, values, value) in missing for group, values in seen) for value in (0, 1)]
            row.append(0 if gains[0] >= gains[1] else 1)
            missing.difference_update((group, values, row[column]) for group, values in seen)
        added = []
        for group, values, value in sorted(missing):
            for row in added:
                if row[column] in (None, value) and all(row[each] in (None, wanted)
                                                         for each, wanted in zip(group, values)):
                    break
            else:
                row = [None] * (column + 1)
                added.append(row)
            row[column] = value
            for each, wanted in zip(group, values):
                row[each] = wanted
        rows += [[0 if cell is None else cell for cell in row] for row in added]
    return tuple(tuple(row) for row in rows)


def covering_key_sets(count, groups, with_empty=False):
    """The sets of "count" keys, as tuples of the indexes given, that a template is rendered for when its conditions
    read the keys of "groups" (tuples of indexes, one per condition): every case of the keys of each group, every
    case of any KEY_SET_BASE_STRENGTH keys, and the boundary sets, which are each key alone, every key and every key
    but one. A case no set holds yet is put in a set of its own, or in one made for another case it agrees with on
    their common keys, the keys no case sets missing. Unless "with_empty" the empty set is none of them: each key
    alone leaves every other key missing, so the one case that goes with it, every key of a group missing, is only
    lost for a group of every key, where it is the empty set the role never renders."""
    if count == 0:
        return [()]
    everything = tuple(range(count))
    boundary = [(index,) for index in everything] + [everything] + [
        tuple(other for other in everything if other != index) for index in everything]
    rows = [tuple(int(index in each) for index in everything) for each in boundary]
    rows += covering_array(count, min(KEY_SET_BASE_STRENGTH, count))
    # A group within another has its cases among the larger one's, and the larger ones are placed first.
    unique = {tuple(sorted(set(group))) for group in groups if group}
    wanted = sorted((group for group in unique if not any(set(group) < set(other) for other in unique)),
                    key=lambda group: (-len(group), group))
    added = []
    for group in wanted:
        held = {tuple(row[index] for index in group) for row in rows}
        held |= {tuple(row[index] for index in group) for row in added
                 if all(row[index] is not None for index in group)}
        for values in itertools.product((0, 1), repeat=len(group)):
            if values in held:
                continue
            for row in added:
                if all(row[index] in (None, value) for index, value in zip(group, values)):
                    break
            else:
                row = [None] * count
                added.append(row)
            for index, value in zip(group, values):
                row[index] = value
    rows += [tuple(0 if cell is None else cell for cell in row) for row in added]
    found = list(dict.fromkeys(tuple(index for index, value in enumerate(row) if value) for row in rows))
    if with_empty:
        return list(dict.fromkeys(found + [()]))
    return [each for each in found if each]


KeySetPlan = collections.namedtuple("KeySetPlan", "sets strength conditions keys")


@functools.lru_cache(maxsize=16)
def key_set_plan(text, variables=None, with_empty=False):
    """The sets of keys to render the Jinja file "text" for: KeySetPlan(sets, strength, conditions, keys). "keys"
    are the variables, of "variables" (the provider keys by default), that the file reads, in their order; "sets"
    are tuples of them, none empty unless "with_empty"; "strength" is the most keys a single condition reads, at
    least one; "conditions" are those of key_conditions. A file that reads no key is rendered once, for no key.
    Raises KeySetRefusal for a file whose strength is above KEY_SET_STRENGTH_LIMIT, and
    jinja2.TemplateSyntaxError for text that is not Jinja."""
    import jinja2.meta
    from jinja2.sandbox import SandboxedEnvironment
    variables = tuple(PROVIDER_KEY_VARIABLES if variables is None else variables)
    read = jinja2.meta.find_undeclared_variables(SandboxedEnvironment().parse(text)) & set(variables)
    keys = tuple(variable for variable in variables if variable in read)
    conditions = key_conditions(text, variables)
    strength = max([len(each[2]) for each in conditions] + [1])
    if strength > KEY_SET_STRENGTH_LIMIT:
        widest = max(conditions, key=lambda each: len(each[2]))
        raise KeySetRefusal(
            "line %d of the file has a condition that reads %d provider keys at once (%s): %s\n"
            "    The file is rendered for sets of the keys in which every case of the keys one condition reads is\n"
            "    rendered, and that holds for up to %d keys per condition: each key more doubles the renderings the\n"
            "    condition needs. Split the condition so that none reads more keys, or raise\n"
            "    KEY_SET_STRENGTH_LIMIT of check_LiteLLM_model_drift.py knowing what it costs."
            % (widest[0], len(widest[2]), ", ".join(provider_name(each) for each in keys if each in widest[2]),
               widest[1], KEY_SET_STRENGTH_LIMIT))
    groups = [tuple(index for index, key in enumerate(keys) if key in each[2]) for each in conditions]
    sets = [tuple(keys[index] for index in each) for each in covering_key_sets(len(keys), groups, with_empty)]
    return KeySetPlan(tuple(sets), strength if keys else 0, tuple(conditions), keys)


def keyset_documents(text):
    """[(given, parsed document)] of the file rendered for each of the sets of the provider keys it reads that
    key_set_plan gives, "given" being a tuple of the names of the keys given; the document is None for a set that
    does not render. A file that reads no key renders once. The rest of this check reads the file with every key
    given, and a cascade that holds only the members of one provider is empty for the sets that leave that provider
    out: what is judged here is each of them. Raises KeySetRefusal, which read_layout reports."""
    try:
        sets = key_set_plan(text).sets
    except KeySetRefusal:
        raise
    except Exception:  # the file is not valid Jinja: read_template has said so
        return []
    return [(given, render_keyset(text, given)) for given in sets]


def render_keyset(text, given):
    """The parsed file rendered with the keys of "given" given, or None when it does not render."""
    try:
        return yaml.safe_load(render_with_keys(text, frozenset(given)))
    except (RenderError, yaml.YAMLError):
        return None


# A line at the left margin that can start a key of the file's top-level mapping: not a blank, a comment, or the
# dash of a sequence that is the value of the key above it.
TOP_LEVEL_LINE = re.compile(r"^[^\s#-]", re.M)
ROUTER_SETTINGS_LINE = re.compile(r"^router_settings:", re.M)
# A directive or a document marker changes how the whole stream reads, which a section cut out of it would not see.
STREAM_LINE = re.compile(r"^(%|---|\.\.\.)", re.M)


def render_router_settings(text, given):
    """{"router_settings": ...} of the file rendered with the keys of "given" given, that section parsed on its own;
    the whole parsed file where the section is not there once, does not parse alone or sits in a stream with a
    directive or a document marker, and None when it does not render. A rendering is thousands of lines of entries
    that no fallback list is in, and parsing them for each set of keys was most of what working out the head table
    cost. A rendering broken outside this section is still read here: read_template, which every caller reads the
    file with, parses each rendering whole and says so."""
    try:
        rendered = render_with_keys(text, frozenset(given))
    except RenderError:
        return None
    starts = [match.start() for match in ROUTER_SETTINGS_LINE.finditer(rendered)]
    if len(starts) == 1 and not STREAM_LINE.search(rendered):
        newline = rendered.find("\n", starts[0])
        following = TOP_LEVEL_LINE.search(rendered, newline + 1) if newline >= 0 else None
        try:
            section = yaml.safe_load(rendered[starts[0]:following.start() if following else len(rendered)])
        except yaml.YAMLError:
            section = None
        if isinstance(section, dict) and list(section) == ["router_settings"]:
            return section
    try:
        return yaml.safe_load(rendered)
    except yaml.YAMLError:
        return None


def provider_name(variable):
    """The provider a key variable is for: "Artificial_Intelligence_LiteLLM_<Provider>_API_key", a name that
    may hold underscores ("Cent_AI"), which a count of them from the end would cut."""
    return variable[len("Artificial_Intelligence_LiteLLM_"):-len("_API_key")]


def given_text(given):
    """The providers of a set of key variables, for a message."""
    names = [provider_name(variable) for variable in given]
    return ", ".join(names) if names else "no key"


def commented_blocks(lines):
    """[(start, end, content)] of the commented-out entries: "end" is exclusive, "content" the
    block's lines with their "#" and one space removed, which is what parses as an entry."""
    blocks = []
    index = 0
    while index < len(lines):
        content = comment_content(lines[index])
        if content is None or not COMMENTED_ENTRY.match(content):
            index += 1
            continue
        start = index
        block = [content]
        index += 1
        while index < len(lines):
            following = comment_content(lines[index])
            if following is None or not following.strip() or not following.startswith(" "):
                break
            block.append(following)
            index += 1
        blocks.append((start, index, block))
    return blocks


def read_template(text):
    """Parse the file as render_every_key renders it, with every provider key given.

    Returns (template, problems); template is None when it cannot be read.
    """
    try:
        rendered = render_every_key(text)
    except RenderError as error:
        return None, [str(error)]
    lines = rendered.splitlines()
    try:
        document = yaml.safe_load(rendered)
    except yaml.YAMLError as error:
        return None, ["the file, rendered with every provider key given, is not valid YAML: %s"
                      % yaml_error_text(error, lines)]
    if not isinstance(document, dict) or not isinstance(document.get("model_list"), list):
        return None, ['the file, rendered with every provider key given, has no "model_list" list, '
                      "so there is nothing to check"]

    problems = []
    try:
        key_set_plan(text)
    except KeySetRefusal as refusal:
        problems.append(str(refusal))
    except Exception:  # not Jinja: the rendering above has already said so
        pass
    active = [entry_of(item) for item in document["model_list"] if isinstance(item, dict)]

    # (e) Every active entry belongs to a provider whose catalogue is read: an entry of any other is never
    # retired nor reported, whatever its provider does.
    for entry in active:
        if (attribute(entry["model"], entry["api_base"]) is None
                and not OMNIROUTE_BASE.match(str(entry["api_base"]))
                and entry["model"] != COMPLEXITY_ROUTER_MODEL):
            problems.append(
                'the active entry "%s" (model: %s) belongs to no provider whose catalogue this check reads.\n'
                "    Every provider the list routes to has its catalogue read, one that needs a key included,\n"
                "    so that a model it retires is deleted and one it announces is reported: add its reader to\n"
                "    PROVIDERS and the tables that name the providers (OmniRoute's virtual routes and the Auto\n"
                "    router, which no catalogue lists, are exempt)." % (entry["name"], entry["model"]))

    # Commented-out entries: each block is uncommented and parsed like any other entry.
    commented = []
    owner = {}
    for start, end, block in commented_blocks(lines):
        for number in range(start, end):
            owner[number] = len(commented)
        try:
            parsed = yaml.safe_load("\n".join(block))
        except yaml.YAMLError:
            parsed = None
        if isinstance(parsed, list) and len(parsed) == 1 and isinstance(parsed[0], dict):
            entry = entry_of(parsed[0])
        else:
            entry = entry_of({})
            problems.append(
                'the commented-out entry "%s" is not valid YAML once uncommented. It is\n'
                "    meant to be the way back to routing that model: keep it an entry that would\n"
                "    parse." % block[0]
            )
        # What the messages call it: its name, or failing that the line that opens it.
        entry["shown"] = entry["name"] if isinstance(entry["name"], str) else block[0]
        entry["start"] = start
        entry["end"] = end
        commented.append(entry)

    # (c) Every commented-out entry has its reason. Entries are judged top-down, so that one which
    # shares the run of the entry above it can inherit that entry's verdict.
    for entry in commented:
        prose = []
        inherited = None
        number = entry["start"] - 1
        while number >= 0:
            if number in owner:
                if not prose:
                    inherited = commented[owner[number]]["reasoned"]
                break
            content = comment_content(lines[number])
            if content is None:
                break
            if content.strip() and not DRIFT_IGNORE_START.match(content):
                prose.append(content.strip())
            number -= 1
        if prose:
            entry["reasoned"] = bool(REASON.search(" ".join(reversed(prose))))
        else:
            entry["reasoned"] = bool(inherited)
        if not entry["reasoned"]:
            problems.append(
                'the commented-out entry "%s" gives no reason for not being routed to.\n'
                "    Write it in the comment block directly above the entry, or above the run of\n"
                '    commented-out entries it belongs to: say that it is "not routed" and why --\n'
                "    paid only, bank card required, enterprise only... If its provider no longer\n"
                "    serves it, delete it instead: that is the rule of CLAUDE.md, \"The model list\n"
                '    keeps only what can be called".' % entry["shown"]
            )

    # (e) An entry this run wrote as uncallable comes back only under the model the run would write for it today: one written
    # under a route the script has since left keeps its stale reason for good, since the run re-activates the model it writes and
    # takes the old one for a model it already holds. The change that gives a kind its route writes those entries again.
    usages = {mode: usage for usage, mode in USAGE_MODES.items()}
    for entry in commented:
        number = entry["start"]
        if number < 2 or lines[number - 2].strip() or not UNCALLABLE_NOTE.fullmatch(lines[number - 1]):
            continue
        info = entry["item"].get("model_info") if isinstance(entry["item"], dict) else None
        usage = usages.get(info.get("mode") if isinstance(info, dict) else None, CHAT)
        provider, identifier = attribute(entry["model"], entry["api_base"]) or (None, None)
        if provider is not None and addition_model(provider, identifier, usage) != entry["model"]:
            problems.append(
                'the commented-out entry "%s" was written as uncallable under\n'
                '    "%s", and the run now writes "%s" for it:\n'
                "    it would never re-activate the entry, whose reason would stay as it is. Write it again\n"
                "    under the route the run writes, active if LiteLLM calls it there."
                % (entry["shown"], entry["model"], addition_model(provider, identifier, usage)))

    # (d) "# drift-ignore:" lines.
    ignored = []
    for line in lines:
        content = comment_content(line)
        if content is None or not DRIFT_IGNORE_START.match(content):
            continue
        match = DRIFT_IGNORE.match(content)
        if not match:
            problems.append(
                '"# %s" is malformed: a "drift-ignore:" line must read "drift-ignore:\n'
                "    <provider>/<id> -- <reason>\": the reason is what tells the next audit the\n"
                "    model was looked at and turned down, rather than forgotten." % content.strip()
            )
            continue
        provider, _, identifier = match.group("target").partition("/")
        if provider not in PROVIDER_NAMES or not identifier:
            problems.append(
                '"drift-ignore: %s" names no provider this check reads. Write\n'
                "    <provider>/<id>, <provider> being one of: %s."
                % (match.group("target"), ", ".join(PROVIDER_NAMES))
            )
            continue
        ignored.append((provider, identifier))

    # (b) No model_name twice, commented-out entries included.
    seen = {}
    for kind, entries in (("active", active), ("commented out", commented)):
        for entry in entries:
            if isinstance(entry["name"], str):
                seen.setdefault(entry["name"], []).append(kind)
    for name, kinds in sorted(seen.items()):
        if len(kinds) > 1:
            problems.append(
                'the model_name "%s" is declared %d times (%s).\n'
                "    LiteLLM would make one group of them and spread the load across: give each\n"
                "    entry its own name, or delete the one that should not be there."
                % (name, len(kinds), ", ".join("%d %s" % (kinds.count(kind), kind)
                                               for kind in dict.fromkeys(kinds)))
            )

    # (a) Every cascade member and alias target is an active model_name.
    names = {entry["name"] for entry in active if isinstance(entry["name"], str)}
    commented_names = {entry["name"] for entry in commented if isinstance(entry["name"], str)}

    def require(name, where):
        if isinstance(name, str) and name in names:
            return
        state = ("only a commented-out entry" if name in commented_names
                 else "no entry at all")
        problems.append(
            '%s names "%s", which is no active model_name (%s).\n'
            "    A model deleted or commented out takes its cascade slots and aliases with it, in\n"
            "    the same change." % (where, name, state)
        )

    for section_name in SETTINGS_SECTIONS:
        section = document.get(section_name)
        if not isinstance(section, dict):
            continue
        alias_names = section.get("model_group_alias")
        alias_names = set(alias_names) if isinstance(alias_names, dict) else set()
        for key in FALLBACK_KEYS:
            if key not in section:
                continue
            value = section[key]
            where = '"%s.%s"' % (section_name, key)
            if key == "default_fallbacks":
                for target in value if isinstance(value, list) else [value]:
                    require(target, where)
                continue
            for mapping in value if isinstance(value, list) else [value]:
                if not isinstance(mapping, dict):
                    problems.append("%s holds %r, where a {model: [fallbacks]} mapping was "
                                    "expected." % (where, mapping))
                    continue
                for source, targets in mapping.items():
                    if source not in alias_names:
                        require(source, '%s, the cascade "%s" itself,' % (where, source))
                    for target in targets if isinstance(targets, list) else [targets]:
                        # A router the cascade falls back on (see fallback_lists) is an alias of the same section.
                        if target in ROUTER_OF_PUBLIC_NAME and target in alias_names and target != source:
                            continue
                        require(target, '%s, in the cascade "%s",' % (where, source))
        aliases = section.get("model_group_alias")
        if isinstance(aliases, dict):
            for alias, target in aliases.items():
                if isinstance(target, dict):
                    target = target.get("model")
                require(target,
                        '"%s.model_group_alias", for the alias "%s",' % (section_name, alias))

    template = {"active": active, "commented": commented, "ignored": ignored, "document": document}
    return template, problems


# ------------------------------------------------------------------------------------------------
# Reading the catalogues
# ------------------------------------------------------------------------------------------------

class FetchError(Exception):
    """A catalogue that could not be read. Its message never carries a key nor a response body.
    "status" is the HTTP status when the provider answered with one, and None otherwise."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse to follow a redirect. urllib sends the request's headers again to wherever the
    "Location" names, host included, and the keys travel in those headers: a catalogue that
    redirects is an error to report (HTTP 302...), never a place to send a key to."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def urllib_opener(url, headers, limit=None, data=None):
    """The answer's body, or with a "limit" at most one byte more than it, which says it is too big
    without having held all of it. "data" makes the request a POST of that body."""
    request = urllib.request.Request(url, headers=headers, data=data)
    with urllib.request.build_opener(NoRedirect).open(request, timeout=TIMEOUT) as response:
        return response.read() if limit is None else response.read(limit + 1)


def fetch_raw(opener, url, headers, *limit):
    """The body of an answer, or a FetchError that says no more than the kind of failure."""
    try:
        return opener(url, headers, *limit)
    except urllib.error.HTTPError as error:
        # Neither the body nor the reason phrase is read: a provider may echo the key back in
        # either, and the status says all a person needs to know (HTTP/2 has no phrase at all).
        raise FetchError("HTTP %d" % error.code, error.code) from None
    except urllib.error.URLError as error:
        # Cut after the secrets are replaced (shown_error), not before: a cut through the middle of one
        # leaves the half that no replacement can find.
        raise FetchError("network error: %s" % safe_text(error.reason, ERROR_READ)) from None
    except (OSError, ValueError, http.client.HTTPException) as error:
        raise FetchError("network error: %s" % error.__class__.__name__) from None


def fetch_json(opener, url, headers):
    raw = fetch_raw(opener, url, headers)
    try:
        return json.loads(raw)
    except ValueError:
        raise FetchError("the answer is not JSON") from None
    except RecursionError:
        raise FetchError("the answer is nested too deeply to read") from None


ERROR_READ = 400
ERROR_SHOWN = 95  # the "network error: " and the 80 characters of a reason that a message always had


def shown_error(error, environment):
    """What a failed read says, with every secret replaced and then cut to a line."""
    return scrub(str(error), environment)[:ERROR_SHOWN]


def scrub(text, environment):
    """"text" with every key of the run replaced by "***". No message here is meant to carry one,
    and this is what stands between a surprise and the log, the summary and the pull request."""
    for variable in ([provider[2] for provider in PROVIDERS if provider[2]] + [RANKING_KEY]
                     + list(ACCOUNT_VARIABLES.values())):
        key = (environment.get(variable) or "").strip()
        if key:
            text = text.replace(key, "***")
    return text


def is_zero(price):
    try:
        return float(price) == 0
    except (TypeError, ValueError, OverflowError):
        return False


def usage_of_id(identifier, default=CHAT):
    """What an id says it is for, or "default" when it names no use but its own. The vendor's segment of an id
    is not read (see USAGE_MARKERS)."""
    lowered = identifier.lower().rsplit("/", 1)[-1]
    return next((usage for marker, usage in USAGE_MARKERS if marker in lowered), default)


def card_usage(usage, description=None, tags=None):
    """The usage of a model the catalogue or its id says is a chat one, once its card is read: the specialised kind
    its description (SPECIALISED_DESCRIPTIONS) or a tag (SPECIALISED_TAGS) says, or "usage" unchanged. A card never
    turns a model of another usage into anything, and one that says nothing leaves a chat model a chat model."""
    if usage != CHAT:
        return usage
    tagged = [SPECIALISED_TAGS[tag] for tag in tags if isinstance(tag, str) and tag in SPECIALISED_TAGS] \
        if isinstance(tags, list) else []
    if isinstance(description, str) and description:
        text = " ".join(description[:CARD_TEXT_LIMIT].lower().split())
        found = next((kind for pattern, kind in SPECIALISED_DESCRIPTIONS if pattern.search(text)), None)
        if found:
            return found
    return tagged[0] if tagged else usage


def listed(payload, key="data"):
    items = payload.get(key) if isinstance(payload, dict) else None
    if not isinstance(items, list):
        raise FetchError('the answer holds no "%s" list' % key)
    return [item for item in items if isinstance(item, dict) and isinstance(item.get("id"), str)]


# Everything a provider's answer says is untrusted text, and ends up in a run's log, a summary, a pull
# request and a YAML snippet someone pastes. An id is therefore offered as NEW only when it is spelt
# the way ids are (SAFE_ID), and every other piece of the answer that is shown -- a name, a date, a
# replacement, a reason phrase -- is cut down to plain words by safe_text(): no newline, no
# backtick, no "@" (bar the "@cf/" that opens a Cloudflare id, as a whole text or after a slash), no
# angle bracket, so that it can neither start a workflow command at the head
# of a log line, nor mention somebody, nor close a code span and write markup of its own. The
# catalogue's "members" are never filtered: an id is retired by not being among ALL of them.
SAFE_ID = re.compile(r"(?!.*(?:::|//))[A-Za-z0-9~][A-Za-z0-9._:/+~-]{0,199}")
# A model id is spelt like that, or with the "@cf/" Cloudflare puts in front of every one of its own: the one
# "@" a catalogue's id may carry, and nowhere else in it, so that no mention can be one.
SAFE_MODEL_ID = re.compile(r"(?!.*(?:::|//))(?:@cf/)?[A-Za-z0-9~][A-Za-z0-9._:/+~-]{0,199}")
UNSAFE_TEXT = re.compile(r"(?!(?<![^/])@cf/)[^\w .,:;+()/'-]")


def safe_text(value, limit=80):
    text = " ".join(str(value).split())
    # No two colons side by side either: "::" is how a workflow command starts.
    return re.sub(r":(?=:)", ": ", UNSAFE_TEXT.sub("?", text))[:limit]


def new_catalogue():
    return {"members": set(), "candidates": {}, "usages": {}, "notices": {}, "aliases": {}, "unsafe": 0,
            "not_deprecated": set(), "sheets": {}, "cards": {}, "terms": {}}


def offer(catalogue, identifier, label="", usage=CHAT):
    """Put "identifier" up as a NEW candidate for the "usage" its catalogue or its id gives it, unless
    it is not spelt like an id."""
    if SAFE_MODEL_ID.fullmatch(identifier):
        catalogue["candidates"][identifier] = safe_text(label)
        catalogue["usages"][identifier] = safe_text(usage, 40)
    else:
        catalogue["unsafe"] += 1


# The sheet of an entry, "model_info.max_input_tokens", "max_output_tokens" and "supports_vision", as a catalogue
# states it: each reader puts into catalogue["sheets"][id] the fields its provider's answer gives for that model and
# no other, so that a field the provider says nothing of is never compared. A count is a positive whole number: 0
# is how some lists say "unknown", and Cloudflare's property values are strings.
SHEET_FIELDS = ("max_input_tokens", "max_output_tokens", "supports_vision")
# The providers whose catalogue states a field of a sheet (see THE SHEETS): the readers above that record one.
SHEET_PROVIDERS = frozenset({"openrouter", "kilo", "gemini", "groq", "mistral", "deepseek", "cloudflare", "vercel",
                             "requesty", "ovhcloud", "aionlabs", "anthropic", "bazaarlink", "meganova", "moondream", "inpherio"})


def sheet_number(value):
    if isinstance(value, str) and value.isdigit():
        value = int(value)
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else None


def sheet_of(window=None, output=None, vision=None):
    """The fields of a sheet that a catalogue states: counts that are numbers, a vision flag that is a boolean."""
    sheet = {}
    for field, value in (("max_input_tokens", sheet_number(window)), ("max_output_tokens", sheet_number(output))):
        if value is not None:
            sheet[field] = value
    if isinstance(vision, bool):
        sheet["supports_vision"] = vision
    return sheet


PRICE_TEXT = re.compile(r"[0-9]{1,6}(?:\.[0-9]{1,18})?")


def price_steps(price, tiers=None):
    """What a catalogue asks for a token, as [(prompt length it starts at, price)], or None where it states no price this
    reads: its one price, or the price of each length of prompt where it gives "tiers", the first of which may leave out that
    it starts at 0. A price is a decimal text, since a number would have lost the digits a margin is read on."""
    steps = [(0, price)] if tiers is None else [
        (tier.get("min", 0), tier.get("cost")) if isinstance(tier, dict) else (None, None)
        for tier in (tiers if isinstance(tiers, list) else [None])]
    if (not steps or any(isinstance(start, bool) or not isinstance(start, int) or not isinstance(cost, str)
                         or not PRICE_TEXT.fullmatch(cost) for start, cost in steps)
            or steps[0][0] != 0 or any(one[0] >= other[0] for one, other in zip(steps, steps[1:]))):
        return None
    return [(start, decimal.Decimal(cost)) for start, cost in steps]


def takes_images(modalities):
    """Whether a list of input modalities holds "image", or None when the catalogue gives no such list."""
    if not isinstance(modalities, list) or not modalities:
        return None
    return "image" in modalities


def record_sheet(catalogue, identifiers, sheet):
    if sheet:
        for identifier in identifiers:
            catalogue["sheets"][identifier] = sheet


def gateway_sheet(model):
    """The sheet of an OpenRouter-shaped model, which Kilo Gateway's list has too: the context window, the longest
    completion of the top provider and the input modalities of the architecture."""
    top = model.get("top_provider") if isinstance(model.get("top_provider"), dict) else {}
    architecture = model.get("architecture") if isinstance(model.get("architecture"), dict) else {}
    return sheet_of(model.get("context_length"), top.get("max_completion_tokens"),
                    takes_images(architecture.get("input_modalities")))


# What a model that is not text-only is, by an output modality it lists: the first of these it holds. The names
# are those of "architecture.output_modalities" in OpenRouter's catalogue, read 2026-11-29 ("speech" for a voice,
# "transcription", "rerank", "decisions"). "audio" beside "text" is a chat model that can also speak, and alone
# a voice.
MODALITY_USAGES = (("image", "image"), ("video", "video"), ("speech", "speech"),
                   ("transcription", "transcription"), ("embeddings", "embeddings"), ("rerank", "rerank"),
                   ("decisions", "decision"))


def modalities_usage(model, identifier):
    """The usage of an OpenRouter or Kilo model: by its output modalities when they are no text alone,
    by its id and then its description when they are (card_usage), and unclassified when it lists none."""
    architecture = model.get("architecture")
    modalities = architecture.get("output_modalities") if isinstance(architecture, dict) else None
    if not isinstance(modalities, list) or not modalities:
        return usage_of_id(identifier, UNCLASSIFIED)
    if modalities == ["text"]:
        return card_usage(usage_of_id(identifier), model.get("description"))
    found = next((usage for modality, usage in MODALITY_USAGES if modality in modalities), None)
    if found:
        return found
    if "audio" in modalities:
        return "audio" if "text" in modalities else "speech"
    return usage_of_id(identifier, UNCLASSIFIED)


def read_openrouter(pages, own_router_owner=None, free_tag=None, tag_usages=None):
    """OpenRouter, and every aggregator whose list has its shape: a model is free when its id ends in ":free" and both
    its prices are 0, and the text it takes and gives is told by its "architecture". "own_router_owner" is the
    "owned_by" of the aggregator's own router, which picks a model at each request and is no model to offer: it is a
    member of the list and never NEW. OpenRouter's own router, "openrouter/free", has no ":free" suffix, so it needs
    none. "free_tag" is the tag an aggregator marks its free models with where it has no suffix: the model is then free
    when its "tags" hold it and both prices are 0, and the id says nothing. "tag_usages" maps a tag to the specialised usage
    it gives a model the architecture and the card leave a chat one (card_usage)."""
    catalogue = new_catalogue()
    for model in listed(pages[0]):
        identifier = model["id"]
        catalogue["members"].add(identifier)
        record_sheet(catalogue, (identifier,), gateway_sheet(model))
        if model.get("expiration_date"):
            catalogue["notices"][identifier] = {"what": "expiration",
                                                "date": safe_text(model["expiration_date"])}
        if own_router_owner is not None and model.get("owned_by") == own_router_owner:
            continue
        pricing = model.get("pricing") if isinstance(model.get("pricing"), dict) else {}
        if free_tag is None:
            marked = identifier.endswith(":free")
        else:
            tags = model.get("tags")
            marked = isinstance(tags, list) and free_tag in tags
        if marked and is_zero(pricing.get("prompt")) and is_zero(pricing.get("completion")):
            usage = modalities_usage(model, identifier)
            if usage == CHAT and tag_usages and isinstance(model.get("tags"), list):
                usage = next((tag_usages[tag] for tag in model["tags"] if tag in tag_usages), usage)
            offer(catalogue, identifier, model.get("name") or "", usage)
    return catalogue


def read_bazaarlink(pages):
    """BazaarLink: OpenRouter's shape, with a router of its own ("auto:free", "owned_by" "bazaarlink") that the list
    marks free and that picks one of the free models per request. It also lists some free models under a second id
    with no ":free" suffix, which the suffix rule leaves out, and prices others above 0 under that id."""
    return read_openrouter(pages, own_router_owner="bazaarlink")


def read_meganova(pages):
    """MegaNova: OpenRouter's shape with a "tags" list, where the tag "free" marks the models that have a daily free quota
    and the id carries no suffix. The tag says the model is on its free-quota page, not that a first-tier account can call
    it: a model whose quota is 0 until a deposit opens the second tier carries it too, so the template holds those commented
    out, which keeps them from being offered as NEW. A model priced 0 with no such tag is on no free page and is not free.
    Its role-play models carry the tag "best_role_play", which states their kind and which the router "Auto-Fiction" holds:
    a new free one is written in the ready pull request, in the group "Fiction" and at the tail of that cascade, without
    waiting for a person."""
    return read_openrouter(pages, free_tag="free", tag_usages={"best_role_play": "role-play"})


# Typhoon's list gives an id and a display name and nothing else. Every model of the API is for Thai (its models page says
# "optimized for Thai"), so a chat id is a language model, which CLAUDE.md keeps out of the general cascades, and the id says the
# rest: its OCR models are served on the chat route with a page picture as an "image_url" (docs.opentyphoon.ai/en/ocr and the
# "typhoon-ocr" client, read 2026-12-12), and its speech recognition is OpenAI's "audio.transcriptions" call on the same base
# (docs.opentyphoon.ai/en/asr).
TYPHOON_CHAT_OCR = "page-reader"


def typhoon_usage(identifier):
    """The usage of a Typhoon id: a page reader for an "ocr" part, a transcription for an "asr" part, else a language model."""
    parts = set(re.split(r"[-.]", identifier.lower()))
    if "ocr" in parts:
        return TYPHOON_CHAT_OCR
    return "transcription" if "asr" in parts else "domain"


def read_typhoon(pages):
    """Typhoon: a public list of ids with no price, window or kind. Its FAQ calls the whole API "a research showcase and free
    to use", so nothing here says one model is free: every id is offered as NEW, the kind its id gives it, and the specialised
    ones are called by name. It lists no retirement either: a model is retired by leaving the list. The list is the whole
    answer, a JSON array with no "data" object around it, unlike the OpenAI shape the rest of its API follows."""
    catalogue = new_catalogue()
    if not isinstance(pages[0], list):
        raise FetchError("the answer is no list")
    for model in listed({"data": pages[0]}):
        identifier = model["id"]
        catalogue["members"].add(identifier)
        offer(catalogue, identifier, model.get("display_name") or "", typhoon_usage(identifier))
    return catalogue


# SEA-LION's list answers 401 without a key and is read as the OpenAI-style list its guide shows, which no run has read: its ids
# are "aisingapore/<name>" and the route takes them as they are. The free proof-of-concept tier belongs to the key and states no
# price, so every model the list gives is offered as NEW, and the id says what it is (usage_of_id): the family's own name,
# "sea-lion", makes a model tuned for Southeast Asian languages (a domain one), "embed" an embedding and "guard" a safety
# classifier, each called by name.
def read_sealion(pages):
    """SEA-LION: an OpenAI-style list of ids and nothing else. Every id is offered as NEW, of the usage its id gives it."""
    catalogue = new_catalogue()
    for model in listed(pages[0]):
        catalogue["members"].add(model["id"])
        offer(catalogue, model["id"], usage=usage_of_id(model["id"]))
    return catalogue


# Moondream's list is OpenRouter-shaped and public: a name, a window, the longest answer, the input modalities and a price per
# token, and no flag for free. The free plan is "$5/month usage credits" (moondream.ai/pricing), spent at those prices, so every
# model it lists is covered by it and none is priced 0: like Vercel AI Gateway's monthly credit, the free tier is the credit
# and not a price. The list names a model "moondream/<id>" while the OpenAI-compatible route takes the id alone (the "model"
# parameter of docs.moondream.ai/openai, read 2026-12-12), so the prefix is cut and the entries are written with the id of the
# route. Every model of the provider is a vision-language model for detection, pointing and OCR, hence a specialised one.
MOONDREAM_LIST_PREFIX = "moondream/"


def read_moondream(pages):
    """Moondream Cloud: every model its public list gives is offered as NEW, a specialised one (a domain model) called by name,
    under the id the route takes, which is the list's with its "moondream/" prefix cut. The sheet is the one the list states."""
    catalogue = new_catalogue()
    for model in listed(pages[0]):
        identifier = model["id"][len(MOONDREAM_LIST_PREFIX):] if model["id"].startswith(MOONDREAM_LIST_PREFIX) else model["id"]
        catalogue["members"].add(identifier)
        record_sheet(catalogue, (identifier,), sheet_of(model.get("context_length"), model.get("max_output_length"),
                                                        takes_images(model.get("input_modalities"))))
        offer(catalogue, identifier, model.get("name") or "", "domain")
    return catalogue


# Inpherio's public marketplace listing is a list and not a "data" object: each model has a "model_id", a "type" (llm, embedding, stt,
# decision), tags, a "context_window" and, where it is served free, a "free_tier" with the longest answer of a call. It lists only
# the models some device of its grid serves at that moment, so a model's absence says nothing of its retirement (see
# INCOMPLETE_CATALOGUES). A model is offered when it carries a "free_tier"; the kind comes from the type and the tags. A "free_tier"
# marked "credit_only" is free only for an account in credit, and the account the template is written for holds none, since a call
# past a limit would otherwise be billed: such a model is no free model here, and is not offered.
def read_inpherio(pages):
    """Inpherio: every model the listing gives is a member, and only one with a "free_tier" that is not "credit_only" is offered
    as NEW; one marked "credit_only" is a notice, like a paid one. The sheet is the usable context and the longest answer of a
    call, for a model that answers in text."""
    catalogue = new_catalogue()
    payload = pages[0]
    if not isinstance(payload, list):
        raise FetchError("the answer is no list of models")
    for model in payload:
        if not isinstance(model, dict) or not isinstance(model.get("model_id"), str):
            continue
        identifier = model["model_id"]
        catalogue["members"].add(identifier)
        tags = [tag for tag in model.get("tags") or [] if isinstance(tag, str)]
        kind = model.get("type")
        if kind == "embedding":
            usage = "embeddings"
        elif kind == "stt":
            usage = "transcription"
        elif kind == "decision":
            usage = "decision"
        elif "safety" in tags:
            usage = "moderation"
        elif "router" in tags:
            usage = "tool-calls"
        else:
            usage = CHAT
        free = model.get("free_tier") if isinstance(model.get("free_tier"), dict) else None
        if free and free.get("credit_only") is True:
            catalogue["notices"][identifier] = {"what": "credit"}
            free = None
        if usage in (CHAT, "tool-calls") and free:
            record_sheet(catalogue, (identifier,), sheet_of(model.get("usable_context"), free.get("max_tokens_per_call"),
                                                            "vision" in tags))
        if free:
            offer(catalogue, identifier, usage=usage)
    return catalogue


def read_kilo(pages):
    """Kilo Gateway: every model it lists, paid ones too, with "isFree" saying which ones the keyless
    entries can call. Only a free model is offered as NEW. One that is listed and no longer free
    is a NOTICE and never a retirement: it still answers, to a caller with an account."""
    catalogue = new_catalogue()
    models = listed(pages[0])
    if models and not any("isFree" in model for model in models):
        # Without the flag every model would read as paid, and every active entry as a notice.
        raise FetchError('the answer lists no "isFree" flag')
    for model in models:
        identifier = model["id"]
        catalogue["members"].add(identifier)
        record_sheet(catalogue, (identifier,), gateway_sheet(model))
        if model.get("isFree") is not True:
            catalogue["notices"][identifier] = {"what": "paid"}
            continue
        if model.get("expiration_date"):
            catalogue["notices"][identifier] = {"what": "expiration",
                                                "date": safe_text(model["expiration_date"])}
        offer(catalogue, identifier, model.get("name") or "", modalities_usage(model, identifier))
    return catalogue


def requesty_price(model, key):
    """The price per token Requesty states under "key", or None when it states none that is a number."""
    price = model.get(key)
    return price if isinstance(price, (int, float)) and not isinstance(price, bool) else None


def retirement_date(timestamp):
    """The day of a Unix timestamp in seconds, or None when it is no plausible one."""
    if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)) or not 0 < timestamp < 4102444800:
        return None
    return datetime.datetime.fromtimestamp(timestamp, datetime.timezone.utc).date().isoformat()


def read_requesty(pages):
    """Requesty: every model it lists, nearly all of them paid, each with the prices it states per token. Only
    a model priced 0 in and out is offered as NEW, and one that is listed and priced otherwise is a NOTICE and
    never a retirement, as Kilo's is: it still answers, to a caller who pays. A "retires" date is a NOTICE too."""
    catalogue = new_catalogue()
    models = listed(pages[0])
    if models and not any(requesty_price(model, "input_price") is not None
                          and requesty_price(model, "output_price") is not None for model in models):
        # Without the prices every model would read as paid, and every active entry as a notice.
        raise FetchError("the answer lists no price")
    for model in models:
        identifier = model["id"]
        catalogue["members"].add(identifier)
        record_sheet(catalogue, (identifier,), sheet_of(model.get("context_window"), model.get("max_output_tokens"),
                                                         model.get("supports_vision")))
        retires = retirement_date(model.get("retires"))
        if retires:
            catalogue["notices"][identifier] = {"what": "expiration", "date": retires}
        elif requesty_price(model, "input_price") == 0 and requesty_price(model, "output_price") == 0:
            offer(catalogue, identifier, usage=usage_of_id(identifier))
        else:
            catalogue["notices"][identifier] = {"what": "priced"}
    return catalogue


def read_aionlabs(pages):
    """Aion Labs: a public list of the models, each with a price and, where it is retired, an "expires_at" (and the
    "replacement_model_id" that takes its place). Its free tier is the account's allowance and no model's own, so
    nothing here says one is free: every model not retired is offered as NEW, and the free tier is checked by a
    person. A modality other than text on both sides is read for what it is."""
    catalogue = new_catalogue()
    for model in listed(pages[0]):
        identifier = model["id"]
        catalogue["members"].add(identifier)
        architecture = model.get("architecture")
        modality = architecture.get("modality") if isinstance(architecture, dict) else None
        sides = modality.split("->") if isinstance(modality, str) else []
        record_sheet(catalogue, (identifier,), sheet_of(
            model.get("context_length"), model.get("max_completion_tokens"),
            "image" in sides[0] if len(sides) == 2 else None))
        if model.get("expires_at"):
            replacement = model.get("replacement_model_id")
            catalogue["notices"][identifier] = {
                "what": "expiration", "date": safe_text(model["expires_at"]),
                "replacement": safe_text(replacement) if isinstance(replacement, str) and replacement else None}
            continue
        if len(sides) == 2 and sides[1].strip() != "text":
            usage = next((usage for kind, usage in MODALITY_USAGES if kind in sides[1]),
                         usage_of_id(identifier, UNCLASSIFIED))
        else:
            usage = usage_of_id(identifier, CHAT if sides else UNCLASSIFIED)
        offer(catalogue, identifier, model.get("name") or "", usage)
    return catalogue


def read_anthropic(pages):
    """Anthropic: the models the key's organisation may call, every page of them, each with its "lifecycle" and, once
    its retirement is scheduled, its "retires_at" (a NOTICE with that day, "deprecated" without one); "active" states
    that it is not deprecated. A retired model is not listed. Its sheet is "max_input_tokens", "max_tokens" and
    "capabilities"."image_input"."supported". No model is free, so nothing here says one is: every model not
    deprecated is offered as NEW, a chat model by its id, and checked by a person. Its prices and its tool calls are on
    the pricing page (add_anthropic_pricing_page), which names a model by its "display_name"."""
    catalogue = new_catalogue()
    for page in pages:
        for model in listed(page):
            identifier = model["id"]
            catalogue["members"].add(identifier)
            display = model.get("display_name")
            catalogue["terms"][identifier] = {"display": display if isinstance(display, str) else None, "tools": None,
                                              "input": None, "output": None, "cache_read": None}
            capabilities = model.get("capabilities") if isinstance(model.get("capabilities"), dict) else {}
            image = capabilities.get("image_input")
            record_sheet(catalogue, (identifier,), sheet_of(
                model.get("max_input_tokens"), model.get("max_tokens"),
                image.get("supported") if isinstance(image, dict) else None))
            lifecycle = model.get("lifecycle")
            if lifecycle == "active":
                catalogue["not_deprecated"].add(identifier)
            elif lifecycle in ("deprecated", "retired"):
                day = day_of(model.get("retires_at"))
                catalogue["notices"][identifier] = {"what": "expiration", "date": day} if day else {
                    "what": "deprecation"}
                continue
            offer(catalogue, identifier, model.get("display_name") or "", usage_of_id(identifier))
    return catalogue


def read_vercel(pages):
    """Vercel AI Gateway: every model it relays, free tier or not, each with a "type" and a price and, where it is
    retired, a "deprecated_at" in milliseconds since the epoch. The API says nothing of the free tier, which is a
    monthly credit that covers a subset of the models, and a price of 0 is no proof, since some models priced 0 are
    outside it: the free tier is read from the models page (add_vercel_free_page), after this list. This list
    says what it can, that an entry's model has left the catalogue or is announced to, and its sheet: its
    "context_window", its "max_tokens" and the input "modalities", which the answer carries though Vercel's reference
    of the route does not document them, and which every sheet of the template's Vercel entries agreed with on
    2026-11-29."""
    catalogue = new_catalogue()
    for model in listed(pages[0]):
        identifier = model["id"]
        catalogue["members"].add(identifier)
        modalities = model.get("modalities") if isinstance(model.get("modalities"), dict) else {}
        record_sheet(catalogue, (identifier,), sheet_of(model.get("context_window"), model.get("max_tokens"),
                                                        takes_images(modalities.get("input"))))
        catalogue["cards"][identifier] = (model.get("description"), model.get("tags"))
        # What an older version is compared with a newer one on, beside the sheet (REPLACEMENT_CATALOGUES).
        pricing = model.get("pricing") if isinstance(model.get("pricing"), dict) else {}
        parameters = model.get("supported_parameters")
        catalogue["terms"][identifier] = {
            "tools": "tools" in parameters if isinstance(parameters, list) else None,
            "input": price_steps(pricing.get("input"), pricing.get("input_tiers")),
            "output": price_steps(pricing.get("output"), pricing.get("output_tiers")),
            "cache_read": price_steps(pricing.get("input_cache_read"), pricing.get("input_cache_read_tiers"))}
        retired = model.get("deprecated_at")
        date = retirement_date(retired / 1000) if isinstance(retired, (int, float)) \
            and not isinstance(retired, bool) else None
        if date:
            catalogue["notices"][identifier] = {"what": "expiration", "date": date}
    return catalogue


# The page of Vercel AI Gateway's models, filtered to the free tier. Its HTML carries the whole catalogue in the
# chunks Next.js streams to the browser, self.__next_f.push([1, "<text>"]), and that text holds a "models" array
# of one object per model: the id Vercel calls it by ("copyString"), its "type" and a boolean
# "availableToFreeTier". The filter of the address is applied in the browser, so the false ones are in the page
# too. No JSON of Vercel's states the flag (the catalogue's API has none), and the page's format is not documented.
VERCEL_FREE_PAGE = "https://vercel.com/ai-gateway/models?freeTier=true"
VERCEL_PAGE_LIMIT = 16_000_000
# Why a Vercel video model is paid whatever the page flags: video generation requires a minimum balance of purchased
# AI Gateway credits, and buying credits ends the monthly free credit, so the free tier cannot be used for it.
VERCEL_VIDEO_PAID = ("Vercel AI Gateway requires at least $10 of purchased credits for video generation, which ends its "
                     "monthly free credit (vercel.com/docs/ai-gateway/modalities/video-generation, read 2026-12-15)")
VERCEL_CHUNK = re.compile(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)')
# What a model of the page is for, by its "type", where that is not a chat model; the id decides for a chat model.
VERCEL_TYPE_USAGES = {"embedding": "embeddings", "image": "image", "video": "video", "speech": "speech",
                      "transcription": "transcription", "reranking": "rerank"}


def read_vercel_page(html):
    """{id: (free, type, name)} of the models Vercel's models page lists: the objects of its "models" array that
    have a "copyString" and a boolean "availableToFreeTier", and nothing else. The flag is read from those
    objects alone and never by searching the text for it, which also holds it in prose and in whatever else
    the page says. A page with no such array or object, or that repeats a model, is not one this check can read,
    which is that provider's error and never a model gone."""
    text = ""
    try:
        for chunk in VERCEL_CHUNK.findall(html):
            text += json.loads(chunk)
    except (ValueError, RecursionError):
        raise FetchError("the models page holds a chunk this check does not read") from None
    decoder = json.JSONDecoder()
    start = text.find('"models":[')
    while start >= 0:
        try:
            array, _ = decoder.raw_decode(text, start + len('"models":'))
        except (ValueError, RecursionError):
            array = None
        records = {}
        for model in array if isinstance(array, list) else []:
            if not (isinstance(model, dict) and isinstance(model.get("copyString"), str)
                    and isinstance(model.get("availableToFreeTier"), bool)):
                continue
            if model["copyString"] in records:
                raise FetchError("the models page repeats a model")
            records[model["copyString"]] = (model["availableToFreeTier"], model.get("type"),
                                            model.get("displayName") or "")
        if records:
            return records
        start = text.find('"models":[', start + 1)
    raise FetchError('the models page lists no model with an "availableToFreeTier" flag')


def vercel_usage(identifier, kind, card=(None, None)):
    """What a free model of the page is for: its type where that says, the id and then the description and the
    tags the API gives it (card_usage) for a chat model."""
    # Music and sound effects are typed "speech" by the page, and Vercel serves them on a route of its own that
    # LiteLLM's speech call does not reach: the id says what the page's type does not.
    if usage_of_id(identifier) == "music":
        return "music"
    if kind in VERCEL_TYPE_USAGES:
        return VERCEL_TYPE_USAGES[kind]
    return card_usage(usage_of_id(identifier), *card) if kind in ("chat", None) else safe_text(kind, 40).lower()


def add_vercel_free_page(opener, url, catalogue):
    """Read Vercel's models page for the free tier and add it to the catalogue read from the API. The models of
    the page are members too; one it flags free is offered as NEW, with the usage its type gives, when the API lists
    it as well; a member it does not flag free, whether it flags it false or does not list it (the batch variants
    are not on it), is a NOTICE that it is no longer free, unless the API announced its retirement already. A model
    is retired only when neither the API nor the page lists it. The page is public and no key is sent to it.

    The page also holds ids the API does not list, which are not offered: a second spelling of a model the API
    lists under another id (on 2026-11-29, "alibaba/qwen3-vl-235b-a22b-instruct", whose twin
    "alibaba/qwen3-vl-instruct" names it among its "searchAliases"), and the web search and fetch tools. LiteLLM
    sends the id to the API, which is what answers for a model, so an id it does not list is not shown to be one
    an entry can call."""
    if not catalogue["members"]:
        # A list that holds nothing is a failed read, as it is for every provider (apply_to_result), and the page
        # is not read in its place: its models would make the list look read.
        return
    raw = fetch_raw(opener, url, {"User-Agent": USER_AGENT, "Accept": "text/html"}, VERCEL_PAGE_LIMIT)
    if len(raw) > VERCEL_PAGE_LIMIT:
        raise FetchError("the models page is too big to read")
    try:
        records = read_vercel_page(raw.decode("utf-8"))
    except UnicodeDecodeError:
        raise FetchError("the models page is not text") from None
    free = set()
    priced = set()
    listed_by_api = set(catalogue["members"])
    for identifier, (is_free, kind, name) in sorted(records.items()):
        catalogue["members"].add(identifier)
        if is_free and kind == "video":
            # The flag is true for a video model, yet video generation needs a purchased balance, which ends the monthly
            # credit the free tier is: offered as a priced model, never a free one (VERCEL_VIDEO_PAID).
            if identifier in listed_by_api:
                priced.add(identifier)
                offer(catalogue, identifier, name, vercel_usage(identifier, kind))
        elif is_free:
            free.add(identifier)
            if identifier in listed_by_api:
                usage = vercel_usage(identifier, kind, catalogue["cards"].get(identifier, (None, None)))
                # An image model whose input modalities hold an image takes a source image: the edit router's, where the
                # models that only draw from a text keep the generation one. Vercel's own list of the models that edit is
                # prose, and a model that edits from a text input alone is not told apart here; a person adds it.
                if usage == "image" and catalogue["sheets"].get(identifier, {}).get("supports_vision") is True:
                    usage = "image_edit"
                offer(catalogue, identifier, name, usage)
    catalogue["priced_listed"] = priced
    for identifier in sorted(catalogue["members"] - free):
        catalogue["notices"].setdefault(identifier, {"what": "paid"})


# Groq's rate-limits page. Like Vercel's, its HTML carries the page in the chunks Next.js streams to the browser, and the
# text of those holds two arrays of rows, "freeRows" for the Free plan and "devRows" for the Developer plan, each row
# [model id, requests per minute, requests per day, tokens per minute, tokens per day, audio seconds per hour, audio
# seconds per day], every cell a string ("30", "14.4K", "4M", "-" for no limit stated). A model of "freeRows" is free,
# which Groq's own API does not say, and its row is the limits the entries of the file carry. The page's format is not
# documented: one that holds no such array, or whose rows are not of that shape, is not one this check can read, which
# is that provider's error and never a model that is no longer free.
GROQ_FREE_PAGE = "https://console.groq.com/docs/rate-limits"
GROQ_PAGE_LIMIT = 4_000_000
GROQ_ROW_COLUMNS = ("rpm", "rpd", "tpm", "tpd")
GROQ_COUNT = re.compile(r"([0-9]{1,9}(?:\.[0-9]{1,3})?)([KM]?)")
GROQ_COUNT_LIMIT = 999_999_999_999


def groq_count(cell):
    """A count of the page as a whole number, or None for "-" and for what is no count: "1.2K" is 1200, "4M" is 4000000."""
    match = GROQ_COUNT.fullmatch(cell.strip()) if isinstance(cell, str) else None
    if not match:
        return None
    count = round(float(match.group(1)) * {"": 1, "K": 1000, "M": 1_000_000}[match.group(2)])
    return count if 0 < count <= GROQ_COUNT_LIMIT else None


def read_groq_page(html):
    """{id: {"rpm", "rpd", "tpm", "tpd"}} of the models the Free plan's table lists, each limit a whole number or absent
    where the page states none. Only the "freeRows" array is read, never the text around it, and a repeated model, a row of
    another shape or a page with no such array is a failed read."""
    text = ""
    try:
        for chunk in VERCEL_CHUNK.findall(html):
            text += json.loads(chunk)
    except (ValueError, RecursionError):
        raise FetchError("the rate-limits page holds a chunk this check does not read") from None
    start = text.find('"freeRows":[')
    if start < 0:
        raise FetchError('the rate-limits page holds no "freeRows" table')
    try:
        rows, _ = json.JSONDecoder().raw_decode(text, start + len('"freeRows":'))
    except (ValueError, RecursionError):
        raise FetchError('the "freeRows" table of the rate-limits page is not readable') from None
    free = {}
    for row in rows if isinstance(rows, list) else []:
        if not (isinstance(row, list) and len(row) == 7 and all(isinstance(cell, str) for cell in row)
                and SAFE_MODEL_ID.fullmatch(row[0])):
            raise FetchError('a row of the "freeRows" table of the rate-limits page is not of the shape this check reads')
        if row[0] in free:
            raise FetchError("the rate-limits page repeats a model")
        free[row[0]] = {key: groq_count(cell) for key, cell in zip(GROQ_ROW_COLUMNS, row[1:5])
                        if groq_count(cell) is not None}
    if not free:
        raise FetchError('the "freeRows" table of the rate-limits page lists no model')
    return free


def add_groq_free_page(opener, url, catalogue):
    """Read Groq's rate-limits page for the Free plan and add it to the catalogue read from the API: the models it lists
    are the free ones ("free_listed"), and each carries its limits ("limits"), which a NEW model's entry is written with.
    The page offers no model of its own (the API is the authority on what is served) and deletes nothing. It is public
    and no key is sent to it."""
    raw = fetch_raw(opener, url, {"User-Agent": USER_AGENT, "Accept": "text/html"}, GROQ_PAGE_LIMIT)
    if len(raw) > GROQ_PAGE_LIMIT:
        raise FetchError("the rate-limits page is too big to read")
    try:
        limits = read_groq_page(raw.decode("utf-8"))
    except UnicodeDecodeError:
        raise FetchError("the rate-limits page is not text") from None
    catalogue["free_listed"] = set(limits)
    catalogue["limits"] = limits


CLOUDFLARE_FREE_PAGE = "https://developers.cloudflare.com/workers-ai/platform/pricing/index.md"
CLOUDFLARE_PAID_NOTE = re.compile(r"Some models require a paid billing method\.([^\n]*)")
CLOUDFLARE_MODEL = re.compile(r"`(@cf/[A-Za-z0-9][A-Za-z0-9._/-]*)`")


def read_cloudflare_paid_models(markdown):
    """The ids the pricing page names, in its note of prose, as needing a paid billing method. The free allocation is the
    whole account's ("a total of 10,000 Neurons per day at no charge"), so every other model draws on it; a page that holds
    neither the sentence of the allocation nor the note, or a note naming nothing, is a failed read and nothing is free."""
    if "10,000 Neurons per day at no charge" not in markdown:
        raise FetchError("the pricing page no longer states the free allocation this check reads")
    note = CLOUDFLARE_PAID_NOTE.search(markdown)
    paid = set(CLOUDFLARE_MODEL.findall(note.group(1))) if note else set()
    if not paid:
        raise FetchError("the pricing page names no model that needs a paid billing method, where this check reads them")
    return paid


def add_cloudflare_free_page(opener, url, catalogue):
    """Read Cloudflare's pricing page: the free allocation covers the whole account, so a model of the catalogue is free unless
    the page's note names it as needing a paid billing method ("free_listed" and "priced_listed"). The page offers no model
    of its own and deletes nothing. It is public and no key is sent to it."""
    raw = fetch_raw(opener, url, {"User-Agent": USER_AGENT, "Accept": "text/markdown"}, FREE_LISTING_LIMIT)
    if len(raw) > FREE_LISTING_LIMIT:
        raise FetchError("the pricing page is too big to read")
    try:
        paid = read_cloudflare_paid_models(raw.decode("utf-8"))
    except UnicodeDecodeError:
        raise FetchError("the pricing page is not text") from None
    catalogue["priced_listed"] = paid
    catalogue["free_listed"] = set(catalogue["candidates"]) - paid


# OVHcloud's catalogue page. Its model pages, and this one, are built from one record per model that the page's own
# script payload carries as JSON ("self.__next_f.push", the stream a Next.js page hydrates from): "category" says what
# the model is, and "metadata.usage_information.pricing" lists its prices, each with a "price_unit" and a price in USD
# ("price_usd"). The API's own list prices a speech-to-text or an image model at 0 because its unit is not tokens, and a
# page of a model says "$0.7888 / hour of audio", so what the page says is what is read, one request for the whole
# catalogue and none per model.
OVHCLOUD_PAGE = "https://www.ovhcloud.com/en/public-cloud/ai-endpoints/catalog/"
OVHCLOUD_PAGE_LIMIT = 8_000_000
OVHCLOUD_CATEGORY_USAGES = {"Speech To Text": "transcription", "Text To Speech": "speech", "Image Generation": "image",
                            "Decision": "decision", "Embeddings": "embeddings"}
OVHCLOUD_PRICE_KEYS = ("price_usd", "price")
SCRIPT_PAYLOAD = re.compile(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)')


def read_ovhcloud_page(html):
    """{id: {"usage": the usage its category names or None, "prices": [(unit, price in USD)]}} for the models the page's
    payload carries. A page with no such list, or one whose models carry no price at all, is one this check cannot read,
    which is the provider's error and never a model gone."""
    stream = ""
    for chunk in SCRIPT_PAYLOAD.findall(html):
        try:
            stream += json.loads(chunk)
        except ValueError:
            continue
    start = stream.find('{"models":[')
    if start < 0:
        raise FetchError("the catalogue page carries no list of models this check reads")
    try:
        models = json.JSONDecoder().raw_decode(stream[start:])[0]["models"]
    except (ValueError, KeyError):
        raise FetchError("the catalogue page's list of models is not JSON") from None
    found = {}
    for model in models if isinstance(models, list) else ():
        if not isinstance(model, dict) or not isinstance(model.get("name"), str):
            continue
        metadata = model.get("metadata") if isinstance(model.get("metadata"), dict) else {}
        usage_information = metadata.get("usage_information")
        pricing = usage_information.get("pricing") if isinstance(usage_information, dict) else None
        prices = []
        for row in pricing if isinstance(pricing, list) else ():
            unit = row.get("price_unit") if isinstance(row, dict) else None
            figure = next((row[key] for key in OVHCLOUD_PRICE_KEYS if isinstance(row.get(key), (int, float))
                           and not isinstance(row.get(key), bool)), None) if isinstance(row, dict) else None
            if isinstance(unit, str) and figure is not None and figure >= 0:
                prices.append((safe_text(unit, 40), figure))
        found[model["name"]] = {"usage": OVHCLOUD_CATEGORY_USAGES.get(model.get("category")), "prices": prices}
    if not any(each["prices"] for each in found.values()):
        raise FetchError("the catalogue page's models carry no price this check reads")
    return found


def add_ovhcloud_page(opener, url, catalogue):
    """Read OVHcloud's catalogue page and tell, for each model of the catalogue read from the API, what it is and whether
    it is priced: the kind its category names replaces the one its id suggests, and a model with a price above 0 in any unit
    is a paid one ("priced_listed"). A price of 0 is never read as a free model, in any unit: the API's list shows 0 for every
    unit that is not tokens, and the access without a key that the entries use is on no page, so "free_listed" is not set
    here (add_ovhcloud_limits sets it). The page offers no model of its own and deletes nothing. It is public and no key is
    sent to it."""
    raw = fetch_raw(opener, url, {"User-Agent": USER_AGENT, "Accept": "text/html"}, OVHCLOUD_PAGE_LIMIT)
    if len(raw) > OVHCLOUD_PAGE_LIMIT:
        raise FetchError("the catalogue page is too big to read")
    try:
        models = read_ovhcloud_page(raw.decode("utf-8"))
    except UnicodeDecodeError:
        raise FetchError("the catalogue page is not text") from None
    priced = set()
    for identifier, model in models.items():
        if identifier not in catalogue["members"]:
            continue
        if model["usage"] and identifier in catalogue["usages"]:
            catalogue["usages"][identifier] = model["usage"]
        if any(price > 0 for _, price in model["prices"]):
            priced.add(identifier)
    catalogue["priced_listed"] = priced


# Without a key OVHcloud limits each model for each address, and not all alike: the headers of an answer say by which
# period, "x-ratelimit-limit-minute: 2" or "x-ratelimit-limit-year: 1" (measured 2026-12-29). A conversation with no message
# is refused before anything is generated, and the refusal carries that header, as does the 429 of an address that has
# spent its call: the question costs no text. Only the chat route says it for an empty request.
OVHCLOUD_CHAT = "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions"
OVHCLOUD_LIMIT_HEADER = "x-ratelimit-limit-"
OVHCLOUD_USABLE_PERIODS = ("second", "minute", "hour", "day")
OVHCLOUD_RARE_PERIODS = ("month", "year")


def ovhcloud_limit_period(opener, identifier):
    """The shortest period the limit of "identifier" without a key is counted by, or None where no answer says one."""
    body = json.dumps({"model": identifier, "messages": []}).encode()
    headers = {"User-Agent": USER_AGENT, "Content-Type": "application/json", "Accept": "application/json"}
    try:
        opener(OVHCLOUD_CHAT, headers, PROBE_READ, body)
    except urllib.error.HTTPError as error:
        stated = {name.lower() for name in (error.headers.keys() if error.headers else ())}
        return next((period for period in OVHCLOUD_USABLE_PERIODS + OVHCLOUD_RARE_PERIODS
                     if OVHCLOUD_LIMIT_HEADER + period in stated), None)
    except (OSError, ValueError, http.client.HTTPException):
        return None
    return None


def add_ovhcloud_limits(opener, catalogue, active, commented, ignored):
    """Ask OVHcloud, with no key, how often each chat model it lists may be called: one limited by the day or less is free
    ("free_listed", whatever its page prices it at with a key), an active entry limited by the month or the year is a
    notice, and a commented-out one limited by the day or less is "usable" again. The entries in use are asked first, and at
    most LOOKUP_LIMIT models are asked, one request each. A model whose answer states no period is left as it was: nothing
    is guessed, and nothing is deleted on it. The limit is the one of the machine that asks, by its address, and the
    period is OVHcloud's for everybody."""
    free, usable = set(), set()
    chat = [identifier for identifier in catalogue["members"] if identifier not in ignored
            and entry_usage(catalogue.get("usages", {}).get(identifier, CHAT)) == CHAT]
    for identifier in sorted(chat, key=lambda each: (each not in active, each in commented, each))[:LOOKUP_LIMIT]:
        period = ovhcloud_limit_period(opener, identifier)
        if period in OVHCLOUD_USABLE_PERIODS:
            free.add(identifier)
            if identifier in commented and identifier not in active:
                usable.add(identifier)
        elif period in OVHCLOUD_RARE_PERIODS and identifier in active:
            catalogue["notices"].setdefault(identifier, {"what": "rare"})
    catalogue["free_listed"], catalogue["usable"] = free, usable


def add_groq_answer_lengths(opener, catalogue, headers, known):
    """The longest answer of each NEW free chat model of Groq, which its list omits and the answer for ONE model gives as
    "max_completion_tokens" (LOOKUPS): added to the limits of the model, so that its entry is written with the length
    check_compose_template.py requires of a Groq text entry. At most LOOKUP_LIMIT models are asked, one request each, and a
    model whose answer says no positive whole number keeps none, which leaves its entry to be written by hand: the failure
    is safe, nothing is made up."""
    asked = 0
    for identifier in sorted(catalogue.get("free_listed", ())):
        if identifier in known or identifier not in catalogue["candidates"] or usage_of_id(identifier) != CHAT:
            continue
        if asked >= LOOKUP_LIMIT:
            break
        asked += 1
        try:
            answer = fetch_json(opener, LOOKUPS["groq"] + urllib.parse.quote(identifier, safe="/"), headers)
        except FetchError:
            continue
        length = answer.get("max_completion_tokens") if isinstance(answer, dict) else None
        if isinstance(length, int) and not isinstance(length, bool) and 0 < length <= SHEET_COUNT_LIMIT:
            catalogue.setdefault("limits", {}).setdefault(identifier, {})["max_completion_tokens"] = length


# Voyage AI publishes no list of its models: its documentation is the catalogue, as Markdown pages whose tables carry
# the ids in backticks. The first page tables the lifecycle of every current model of every kind (one table per tab,
# titled by the kind), the second the text embeddings with the older ones.
VOYAGE_PAGES = ("https://docs.voyageai.com/docs/choose-a-model.md", "https://docs.voyageai.com/docs/embeddings.md")
VOYAGE_TABS = {"reranker": "rerank"}
VOYAGE_TAB = re.compile(r'<Tab\s+title="([^"]*)"')
VOYAGE_ID = re.compile(r"`([^`\s|]+)`")
VOYAGE_LIMIT = 1_000_000  # bytes of a page: a page of the documentation is a few tens of kilobytes


def voyage_cells(line):
    """The cells of a Markdown table row, or None for a line that is no row."""
    line = line.strip()
    if not (line.startswith("|") and line.endswith("|")):
        return None
    return [cell.strip() for cell in line.strip("|").split("|")]


def read_voyageai(pages):
    """Voyage AI, from two pages of its documentation: a model a table of either lists is a member, so an entry
    whose id is on neither page has been retired. The lifecycle tables say more: a status other than "Active" is a
    notice with its retirement date and its recommended replacement, and an Active model is offered as NEW with the
    usage of its tab ("rerank" under "Reranker", "embeddings" under the others), never as free. A page with no
    table of models is that provider's error, since a page that moved would otherwise retire everything."""
    catalogue = new_catalogue()
    lifecycle, embeddings = pages
    usage, columns, tables = "embeddings", None, 0
    for line in lifecycle.splitlines():
        tab = VOYAGE_TAB.search(line)
        if tab:
            usage = VOYAGE_TABS.get(tab.group(1).strip().lower(), "embeddings")
            columns = None
            continue
        cells = voyage_cells(line)
        if cells is None:
            columns = None
            continue
        lowered = [cell.lower() for cell in cells]
        if columns is None:
            if "model" in lowered and "status" in lowered:
                columns = {name: lowered.index(name) for name in ("model", "status", "retirement date",
                                                                   "recommended replacement") if name in lowered}
                tables += 1
            continue
        if all(re.fullmatch(r":?-+:?", cell) for cell in cells if cell):
            continue
        found = VOYAGE_ID.fullmatch(cells[columns["model"]]) if columns["model"] < len(cells) else None
        if not found:
            continue
        identifier = found.group(1)
        catalogue["members"].add(identifier)
        status = cells[columns["status"]] if columns["status"] < len(cells) else ""
        if status.lower() == "active":
            offer(catalogue, identifier, usage=usage)
            continue
        date = cells[columns["retirement date"]] if columns.get("retirement date", len(cells)) < len(cells) else ""
        replacement = VOYAGE_ID.search(cells[columns["recommended replacement"]]) \
            if columns.get("recommended replacement", len(cells)) < len(cells) else None
        catalogue["notices"][identifier] = {
            "what": "expiration", "date": safe_text(date) if re.search(r"\d", date) else None,
            "replacement": safe_text(replacement.group(1)) if replacement else None}
    if not tables or not catalogue["members"]:
        raise FetchError("the lifecycle page holds no table of models this check reads")
    for line in embeddings.splitlines():
        cells = voyage_cells(line)
        found = VOYAGE_ID.fullmatch(cells[0]) if cells else None
        if found and found.group(1) not in catalogue["notices"]:
            catalogue["members"].add(found.group(1))
    return catalogue


def voyage_next(url, page):
    return VOYAGE_PAGES[1] if url == VOYAGE_PAGES[0] else None


# The readers of providers whose pages are Markdown and not JSON.
TEXT_READERS = (read_voyageai,)


# What a type of the public catalogue of AxForge is, as the usage the report names it by.
AXFORGE_TYPE_USAGES = {"chat": CHAT, "embeddings": "embeddings", "rerank": "rerank", "transcription": "transcription",
                       "speech": "speech", "image": "image"}
# AxForge types two kinds of model "ocr": one its "/v1/ocr" route serves, which reads a whole PDF or picture page by page,
# and one it serves on chat completions, which reads one page picture as a prompt ("Tables and layouts: OvisOCR3" in
# dev.axforge.ai/llms-full.txt, read 2026-12-11). Its catalogue gives a context window to the second and not to the first,
# which is all that tells them apart there, so the second is this specialised chat model, whose kind a person confirms.
AXFORGE_CHAT_OCR = "page-reader"


def read_axforge(pages):
    """AxForge: a public list of the models it serves, each with a "type" and no price. Its free tier is the
    allowance of the account and no model's own, so nothing here says one is free: every model is offered as NEW,
    with the usage its type gives it, and the free tier is checked by a person. It lists no retirement either:
    a model is retired by leaving the list."""
    catalogue = new_catalogue()
    for model in listed(pages[0]):
        identifier = model["id"]
        catalogue["members"].add(identifier)
        kind = model.get("type")
        usage = AXFORGE_TYPE_USAGES.get(kind) if isinstance(kind, str) else None
        window = model.get("context_length")
        if kind == "ocr" and isinstance(window, int) and not isinstance(window, bool) and window > 0:
            usage = AXFORGE_CHAT_OCR
        offer(catalogue, identifier, model.get("display_name") or "",
              usage or usage_of_id(identifier, UNCLASSIFIED))
    return catalogue


# AxForge's pricing page, read after its catalogue. Its free tier is the account's: free tokens every 30 days, which pay
# for a model priced by the token ("Beyond that, usage is charged at the listed per-token prices"), and for no model priced
# by what it makes (an image, an edit, a minute, characters, a page), each "its own price ... on the same balance". Its
# tables name a model by the display name of the catalogue, a row per part of the price ("Qwen3.8 27B : input"), and the
# unit says which kind of price it is.
AXFORGE_FREE_PAGE = "https://axforge.ai/pricing/"
AXFORGE_FREE_TIER = "3M free serverless tokens every 30 days"
AXFORGE_PRICE_HEADER = ["Model", "Unit", "Price", "Region", "Status"]
AXFORGE_TOKEN_UNIT = "1M tokens"
AXFORGE_PRICE_PART = re.compile(r"\s*:\s*(?:input|cached input|output)$")
HTML_TABLE = re.compile(r"<table\b[^>]*>(.*?)</table>", re.S | re.I)
HTML_ROW = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.S | re.I)
HTML_CELL = re.compile(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", re.S | re.I)


def read_axforge_prices(page):
    """({names priced by the token}, {names priced by the unit}) of the price tables of AxForge's pricing page, a name as
    the row gives it less the part of the price. A page that no longer states the free tier, or prices no model by the
    token, is a failed read: nothing is then free and nothing paid."""
    if AXFORGE_FREE_TIER not in " ".join(page.split()):
        raise FetchError("the pricing page no longer states the free tier this check reads")
    by_token, by_unit = set(), set()
    for table in HTML_TABLE.findall(page):
        rows = [[" ".join(html.unescape(re.sub(r"<[^>]+>", " ", cell)).split()) for cell in HTML_CELL.findall(row)]
                for row in HTML_ROW.findall(table)]
        if not rows or rows[0] != AXFORGE_PRICE_HEADER:
            continue
        for cells in rows[1:]:
            if len(cells) == len(AXFORGE_PRICE_HEADER) and cells[0]:
                name = AXFORGE_PRICE_PART.sub("", cells[0])
                (by_token if cells[1] == AXFORGE_TOKEN_UNIT else by_unit).add(name.casefold())
    if not by_token:
        raise FetchError("the pricing page prices no model by the token, where this check reads it")
    return by_token, by_unit


def axforge_priced_ids(catalogue, names):
    """The ids of the catalogue the names of the pricing page are: the model whose display name the name is, or else the one
    whose display name begins it, the longest such ("FLUX.2 Klein 4B edits" is "FLUX.2 Klein 4B"). A display name two models
    share names neither."""
    owners = collections.defaultdict(set)
    for identifier, label in catalogue["candidates"].items():
        if label:
            owners[label.casefold()].add(identifier)
    found = set()
    for name in names:
        label = name if name in owners else max((label for label in owners if name.startswith(label + " ")),
                                                key=len, default=None)
        if label is not None and len(owners[label]) == 1:
            found |= owners[label]
    return found


def add_axforge_free_page(opener, url, catalogue):
    """Read AxForge's pricing page: a model it prices by the token is free ("free_listed"), and one it prices by what it
    makes is paid ("priced_listed"), whatever else the page says of it. A model the page prices neither way stays to
    examine. The page offers no model of its own and deletes nothing. It is public and no key is sent to it."""
    raw = fetch_raw(opener, url, {"User-Agent": USER_AGENT, "Accept": "text/html"}, FREE_LISTING_LIMIT)
    if len(raw) > FREE_LISTING_LIMIT:
        raise FetchError("the pricing page is too big to read")
    try:
        by_token, by_unit = read_axforge_prices(raw.decode("utf-8"))
    except UnicodeDecodeError:
        raise FetchError("the pricing page is not text") from None
    priced = axforge_priced_ids(catalogue, by_unit)
    catalogue["priced_listed"] = priced
    catalogue["free_listed"] = axforge_priced_ids(catalogue, by_token) - priced


def read_synap(pages):
    """Synap: a public list of the models it serves, each with a price per token, none flagged free ("is_free" is false or
    absent on every one) and no retirement date. Its free tier is one model's, named on its free-tier page and read there
    (add_synap_free_page): every model is offered as NEW with the usage its id gives it. It lists no retirement either: a
    model is retired by leaving the list. No sheet is recorded, since what a free key may ask of a model (an answer of
    4,096 tokens at most) is not what the list states of it."""
    catalogue = new_catalogue()
    for model in listed(pages[0]):
        identifier = model["id"]
        catalogue["members"].add(identifier)
        label = model.get("name")
        offer(catalogue, identifier, label if isinstance(label, str) else "", usage_of_id(identifier))
    return catalogue


# Synap's free tier is one model, "only on GPUs dedicated to this model" with no fallback, and every other model is paid
# from a prepaid credit (a free key that asks for another gets a 402). Its free page, synap402.com/free.html, reads its
# terms live from the address below, which names that model, so this reads the address and not the page's HTML.
SYNAP_FREE_PAGE = "https://synap402.com/api/account/free-tier"


def read_synap_free_model(raw):
    """The id of the one model Synap's free tier serves, as the answer of its free-tier address gives it. An answer that
    is not a JSON object naming a model, or that does not say the tier is live, is a failed read: nothing is then free."""
    try:
        answer = json.loads(raw)
    except (ValueError, RecursionError):
        raise FetchError("the free-tier answer is not JSON") from None
    model = answer.get("model") if isinstance(answer, dict) else None
    if not isinstance(model, str) or not SAFE_MODEL_ID.fullmatch(model):
        raise FetchError("the free-tier answer names no model")
    if answer.get("live") is not True:
        raise FetchError("the free-tier answer does not say the tier is live")
    return model


def add_synap_free_page(opener, url, catalogue):
    """Read Synap's free-tier address after its catalogue: the one model it names is free ("free_listed"), and every other
    model of the catalogue is paid ("priced_listed"), the catalogue giving each a price per token. The page offers no model
    of its own and deletes nothing. It is public and no key is sent to it."""
    raw = fetch_raw(opener, url, {"User-Agent": USER_AGENT, "Accept": "application/json"}, FREE_LISTING_LIMIT)
    if len(raw) > FREE_LISTING_LIMIT:
        raise FetchError("the free-tier answer is too big to read")
    free = read_synap_free_model(raw)
    catalogue["free_listed"] = {free} & set(catalogue["candidates"])
    catalogue["priced_listed"] = set(catalogue["candidates"]) - {free}


def read_flagged(pages):
    """Cerebras and SambaNova: an OpenAI-style list, with a "deprecated" flag where there is one."""
    catalogue = new_catalogue()
    for model in listed(pages[0]):
        identifier = model["id"]
        catalogue["members"].add(identifier)
        if model.get("deprecated") is True:
            catalogue["notices"][identifier] = {"what": "deprecation"}
        else:
            if model.get("deprecated") is False:
                catalogue["not_deprecated"].add(identifier)
            offer(catalogue, identifier, model.get("name") or "", usage_of_id(identifier))
    return catalogue


def read_gemini(pages):
    catalogue = new_catalogue()
    for page in pages:
        models = page.get("models") if isinstance(page, dict) else None
        if not isinstance(models, list):
            raise FetchError('the answer holds no "models" list')
        for model in models:
            name = model.get("name") if isinstance(model, dict) else None
            if not isinstance(name, str):
                continue
            identifier = name[len("models/"):] if name.startswith("models/") else name
            catalogue["members"].add(identifier)
            record_sheet(catalogue, (identifier,), sheet_of(model.get("inputTokenLimit"), model.get("outputTokenLimit")))
            methods = model.get("supportedGenerationMethods")
            methods = methods if isinstance(methods, list) else []
            if "generateContent" in methods:
                usage = card_usage(usage_of_id(identifier), model.get("description"))
            elif "embedContent" in methods:
                usage = "embeddings"
            elif "bidiGenerateContent" in methods:
                # The method a Live API session opens with: a socket, not a request.
                usage = "realtime"
            else:
                usage = usage_of_id(identifier, UNCLASSIFIED)
            # A Live family stays "realtime" without "bidiGenerateContent": the catalogue omits that method for models
            # whose own page says they open a BidiGenerateContent session, so its absence cannot set a model aside.
            offer(catalogue, identifier, model.get("displayName") or "", usage)
    return catalogue


def read_groq(pages):
    catalogue = new_catalogue()
    for model in listed(pages[0]):
        identifier = model["id"]
        catalogue["members"].add(identifier)
        record_sheet(catalogue, (identifier,), sheet_of(model.get("context_window")))
        if model.get("active") is False:
            catalogue["notices"][identifier] = {"what": "inactive"}
        else:
            if model.get("active") is True:
                catalogue["not_deprecated"].add(identifier)
            offer(catalogue, identifier, model.get("owned_by") or "", usage_of_id(identifier))
    return catalogue


def read_mistral(pages):
    catalogue = new_catalogue()
    for model in listed(pages[0]):
        identifier = model["id"]
        aliases = model.get("aliases")
        aliases = {alias for alias in aliases if isinstance(alias, str)} if isinstance(
            aliases, list) else set()
        catalogue["members"].add(identifier)
        catalogue["members"].update(aliases)
        catalogue["aliases"].setdefault(identifier, set()).update(aliases)
        capabilities = model.get("capabilities")
        capabilities = capabilities if isinstance(capabilities, dict) else {}
        record_sheet(catalogue, {identifier} | aliases, sheet_of(model.get("max_context_length"), None,
                                                                  capabilities.get("vision")))
        deprecation = model.get("deprecation")
        if deprecation:
            replacement = model.get("deprecation_replacement_model")
            notice = {"what": "deprecation", "date": safe_text(deprecation),
                      "replacement": safe_text(replacement) if replacement else None}
            for name in {identifier} | aliases:
                catalogue["notices"][name] = notice
            continue
        if not identifier.startswith("ft:"):
            chat = capabilities.get("completion_chat") is True
            offer(catalogue, identifier, model.get("name") or "",
                  usage_of_id(identifier, CHAT if chat else UNCLASSIFIED))
    return catalogue


def read_plain(pages):
    """DeepSeek: an OpenAI-style list and nothing else."""
    catalogue = new_catalogue()
    for model in listed(pages[0]):
        catalogue["members"].add(model["id"])
        offer(catalogue, model["id"], usage=usage_of_id(model["id"]))
    return catalogue


# The id of Cent AI's model of the day: the drawn model's, with this suffix. It changes every day, so it can be neither
# routed nor recorded, and an entry written for it would be deleted the next day ("cent-ai.dev/event", read 2026-12-02).
CENT_AI_EVENT_SUFFIX = ":free"


def read_centai(pages):
    """Cent AI: an OpenAI-style list, less the model of the day, which is no model of its catalogue."""
    catalogue = new_catalogue()
    for model in listed(pages[0]):
        if model["id"].endswith(CENT_AI_EVENT_SUFFIX):
            continue
        catalogue["members"].add(model["id"])
        offer(catalogue, model["id"], usage=usage_of_id(model["id"]))
    return catalogue


# NVIDIA's list names, for a model that does not answer on the chat route, the routes it does answer on, in
# "supported_endpoints" (read 2026-12-06: "/v1/decisions" and "/v1/systemone" for a decision model, and no such key on
# a chat model). Such a model is of the usage of the first of its routes this table knows, and of none the run knows
# otherwise: never a chat model, which every call of a chat cascade would fail on.
NVIDIA_CHAT_ROUTE = "/v1/chat/completions"
NVIDIA_ROUTE_USAGES = {"/v1/decisions": "decision", "/v1/systemone": "decision"}


def read_nvidia(pages):
    """NVIDIA: the plain list, a model that lists its routes and not the chat one being of the usage they say."""
    catalogue = new_catalogue()
    for model in listed(pages[0]):
        catalogue["members"].add(model["id"])
        routes = model.get("supported_endpoints")
        usage = usage_of_id(model["id"])
        if isinstance(routes, list) and routes and NVIDIA_CHAT_ROUTE not in routes:
            usage = next((NVIDIA_ROUTE_USAGES[route] for route in routes
                          if isinstance(route, str) and route in NVIDIA_ROUTE_USAGES), UNCLASSIFIED)
        offer(catalogue, model["id"], usage=usage)
    return catalogue


def read_deepseek(pages):
    """DeepSeek: the plain list, and its sheet: "context_window", "max_output_tokens" and the "input_modalities"."""
    catalogue = read_plain(pages)
    for model in listed(pages[0]):
        record_sheet(catalogue, (model["id"],), sheet_of(model.get("context_window"), model.get("max_output_tokens"),
                                                          takes_images(model.get("input_modalities"))))
    return catalogue


def read_ovhcloud(pages):
    """OVHcloud: the plain list, and its sheet: "context_length" and "max_completion_tokens", which are 0 for a
    model it does not give them for, and say nothing of images."""
    catalogue = read_plain(pages)
    for model in listed(pages[0]):
        record_sheet(catalogue, (model["id"],), sheet_of(model.get("context_length"),
                                                          model.get("max_completion_tokens")))
    return catalogue


# Cloudflare Workers AI answers "GET /accounts/{account_id}/ai/models/search" with the API's usual envelope,
# a "result" list of one object per model, and its own reference types each of them "unknown", so the
# shape read here is the one its documentation's model catalogue and its command line tool read: the id
# LiteLLM calls the model by ("@cf/<vendor>/<model>") is the "name", "task" says what it is for, and the
# "properties" list holds {"property_id", "value"} pairs, one of which, "planned_deprecation_date", is the
# announced retirement the model pages show. A flag "deprecated" is read too, where there is one. Pages are
# asked for the way that tool asks them, "per_page" and "page" until one comes back short.
CLOUDFLARE_PER_PAGE = 50
# The usage a Cloudflare task names; "Text Generation" is every kind of text model, so the id decides.
CLOUDFLARE_TEXT_TASK = "Text Generation"
CLOUDFLARE_TASK_USAGES = {"Automatic Speech Recognition": "transcription", "Text-to-Speech": "speech",
                          "Text Embeddings": "embeddings", "Text-to-Image": "image"}
# Why a Cloudflare model of any other task (translation, a classification, voice activity detection, image-to-text and the
# ones to come) is written by nobody: it is a report line that says so, and no pull request proposes it. The task, which
# the catalogue states, decides, and not the usage the report names it by, which a text model can share.
CLOUDFLARE_RUN_ONLY = (
    "LiteLLM's cloudflare/ prefix sends a call to Cloudflare's OpenAI-compatible /ai/v1 "
    "(litellm/llms/cloudflare/chat/transformation.py), and to the native /ai/run only for the Clef decision and Clairic "
    "extraction models; Cloudflare serves chat completions, embeddings and GPT-OSS responses on /ai/v1 "
    "(developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/, read 2026-12-09), and a model of any other "
    "task on /ai/run alone, which no LiteLLM call reaches")


def cloudflare_property(model, property_id):
    properties = model.get("properties")
    for each in properties if isinstance(properties, list) else []:
        if isinstance(each, dict) and each.get("property_id") == property_id:
            return each.get("value")
    return None


def read_cloudflare(pages):
    catalogue = new_catalogue()
    for page in pages:
        items = page.get("result") if isinstance(page, dict) else None
        if not isinstance(items, list) or page.get("success") is False:
            raise FetchError('the answer holds no "result" list')
        for model in items:
            name = model.get("name") if isinstance(model, dict) else None
            if not isinstance(name, str):
                continue
            if name in catalogue["members"]:
                # The same model on two pages is a server that ignored the page asked for.
                raise FetchError("the pages of the answer repeat a model")
            catalogue["members"].add(name)
            # A "vision" property is there for a model that takes images; one without it states nothing.
            vision = cloudflare_property(model, "vision")
            if isinstance(vision, str):
                vision = {"true": True, "false": False}.get(vision)
            record_sheet(catalogue, (name,), sheet_of(cloudflare_property(model, "context_window"), None, vision))
            planned = cloudflare_property(model, "planned_deprecation_date")
            if model.get("deprecated") is True or (isinstance(planned, str) and planned):
                catalogue["notices"][name] = {"what": "deprecation"}
                if isinstance(planned, str) and planned:
                    catalogue["notices"][name]["date"] = safe_text(planned)
                continue
            if model.get("deprecated") is False:
                catalogue["not_deprecated"].add(name)
            task = model.get("task")
            task = task.get("name") if isinstance(task, dict) else None
            family = next((usage for prefix, usage in CLOUDFLARE_FAMILY_USAGES if name.startswith(prefix)), None)
            if family:
                usage = family
            elif task == CLOUDFLARE_TEXT_TASK or not isinstance(task, str) or not task:
                usage = card_usage(usage_of_id(name, CHAT if task == CLOUDFLARE_TEXT_TASK else UNCLASSIFIED),
                                   model.get("description"))
            else:
                usage = CLOUDFLARE_TASK_USAGES.get(task) or " ".join(task.lower().split())
                if task not in CLOUDFLARE_TASK_USAGES:
                    catalogue.setdefault("run_only", set()).add(name)
            offer(catalogue, name, usage=usage)
    # A last page that is full is not the end of the list: the pages this check reads ran out first, and
    # a list read in part would call the models of the rest retired.
    last = pages[-1].get("result") if isinstance(pages[-1], dict) else None
    if isinstance(last, list) and len(last) >= CLOUDFLARE_PER_PAGE:
        raise FetchError("the list goes on past the last page this check reads")
    return catalogue


def cloudflare_next(url, page):
    items = page.get("result") if isinstance(page, dict) else None
    if not isinstance(items, list) or len(items) < CLOUDFLARE_PER_PAGE:
        return None
    head, _, number = url.rpartition("page=")
    return "%spage=%d" % (head, int(number) + 1)


def gemini_next(url, page):
    token = page.get("nextPageToken") if isinstance(page, dict) else None
    if not (isinstance(token, str) and token):
        return None
    return url.split("&pageToken=")[0] + "&pageToken=" + token


def bearer(key):
    return {"Authorization": "Bearer " + key}


def google_header(key):
    return {"x-goog-api-key": key}


# The version of Anthropic's API whose list of models carries a model's "lifecycle" and "retires_at", and takes the
# key as a Bearer token ("platform.claude.com/docs/en/api/models/list", read 2026-11-25).
ANTHROPIC_VERSION = "2026-10-21"


def anthropic_header(key):
    return {"Authorization": "Bearer " + key, "anthropic-version": ANTHROPIC_VERSION}


def anthropic_next(url, page):
    """The next page of Anthropic's list: the same address after the page's "last_id", while it "has_more"."""
    last = page.get("last_id") if isinstance(page, dict) and page.get("has_more") is True else None
    if not (isinstance(last, str) and SAFE_ID.fullmatch(last)):
        return None
    return url.split("&after_id=")[0] + "&after_id=" + urllib.parse.quote(last, safe="")


# name, catalogue URL, key variable, how the key is sent, how the answer is read, next page.
PROVIDERS = (
    ("openrouter", "https://openrouter.ai/api/v1/models?output_modalities=all", None, None,
     read_openrouter, None),
    ("cerebras", "https://api.cerebras.ai/public/v1/models", None, None, read_flagged, None),
    ("sambanova", "https://api.sambanova.ai/v1/models", None, None, read_flagged, None),
    ("gemini", "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000",
     "MODEL_DRIFT_GEMINI_API_KEY", google_header, read_gemini, gemini_next),
    ("groq", "https://api.groq.com/openai/v1/models", "MODEL_DRIFT_GROQ_API_KEY", bearer,
     read_groq, None),
    ("mistral", "https://api.mistral.ai/v1/models", "MODEL_DRIFT_MISTRAL_API_KEY", bearer,
     read_mistral, None),
    ("deepseek", "https://api.deepseek.com/models", "MODEL_DRIFT_DEEPSEEK_API_KEY", bearer,
     read_deepseek, None),
    # Deprecated models are asked for, which the API lists for three months after their date: a model is
    # then retired when it has left that list, not on the day its date passes.
    ("cloudflare", "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/models/search"
                   "?include_deprecated=true&per_page=%d&page=1" % CLOUDFLARE_PER_PAGE,
     "MODEL_DRIFT_CLOUDFLARE_API_KEY", bearer, read_cloudflare, cloudflare_next),
    ("kilo", "https://ai-gateway.kilo.ai/api/v1/models", None, None, read_kilo, None),
    # NVIDIA's, OVHcloud's and Requesty's catalogues are public. Requesty's is the European one the entries'
    # "api_base" names, and lists the same models as its other address. Z AI's and Cent AI's need a key, and
    # their answer is read as the OpenAI-style list they document, which the drift run first read on 2026-11-24.
    ("nvidia", "https://integrate.api.nvidia.com/v1/models", None, None, read_nvidia, None),
    ("ovhcloud", "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/models", None, None, read_ovhcloud, None),
    ("requesty", "https://router.eu.requesty.ai/v1/models", None, None, read_requesty, None),
    ("zai", "https://api.z.ai/api/paas/v4/models", "MODEL_DRIFT_ZAI_API_KEY", bearer, read_plain, None),
    ("centai", "https://api.cent-ai.dev/v1/models", "MODEL_DRIFT_CENT_AI_API_KEY", bearer, read_centai, None),
    ("aionlabs", "https://api.aionlabs.ai/v1/models", None, None, read_aionlabs, None),
    # Vercel AI Gateway's catalogue is public too, and lists every model it relays, free tier or not. Its models page
    # says which ones are free (FREE_PAGES), the API does not.
    ("vercel", "https://ai-gateway.vercel.sh/v1/models", None, None, read_vercel, None),
    # Anthropic's needs a key, of the organisation whose models it lists; listing them calls no model.
    ("anthropic", "https://api.anthropic.com/v1/models?limit=1000", "MODEL_DRIFT_ANTHROPIC_API_KEY", anthropic_header,
     read_anthropic, anthropic_next),
    # Voyage AI lists no model anywhere but in its documentation, which is read as Markdown, with no key.
    ("voyageai", VOYAGE_PAGES[0], None, None, read_voyageai, voyage_next),
    # AxForge's "/v1/models" answers 401 without a key, and its public catalogue is the same list without one.
    ("axforge", "https://api.axforge.ai/v1/public/models", None, None, read_axforge, None),
    # Synap's catalogue answers without a key and prices every model; its free-tier address names the one that is free.
    ("synap", "https://synap402.com/v1/models", None, None, read_synap, None),
    # BazaarLink's catalogue answers without a key, in OpenRouter's shape, and marks its free models by ":free" and a price of 0.
    ("bazaarlink", "https://api.bazaarlink.ai/v1/models", None, None, read_bazaarlink, None),
    # MegaNova's catalogue answers without a key, in OpenRouter's shape, and marks its free-quota models by the tag "free" and a price of 0.
    ("meganova", "https://api.meganova.ai/v1/models", None, None, read_meganova, None),
    # Typhoon's catalogue answers without a key and lists ids alone, no price, window or kind: its whole API is free, so every id
    # is offered, and the kind is told by the id (read_typhoon).
    ("typhoon", "https://api.opentyphoon.ai/v1/models", None, None, read_typhoon, None),
    # Moondream's catalogue answers without a key, in OpenRouter's shape, with prices and no free flag: its free plan is a monthly
    # credit, so every model it lists is offered (read_moondream).
    ("moondream", "https://api.moondream.ai/v1/models", None, None, read_moondream, None),
    # SEA-LION's catalogue answers 401 without a key: the drift run reads it with a key of its own, and lists no price, so every
    # model it lists is offered (read_sealion).
    ("sealion", "https://api.sea-lion.ai/v1/models", "MODEL_DRIFT_SEA_LION_API_KEY", bearer, read_sealion, None),
    # Inpherio's marketplace listing answers without a key, as a list of the models live on its grid right now, each with the
    # limits of its free tier where it has one (read_inpherio).
    ("inpherio", "https://inpherio.co.uk/api/public/marketplace", None, None, read_inpherio, None),
)
PROVIDER_NAMES = tuple(provider[0] for provider in PROVIDERS)
# The providers whose catalogue omits models they serve. An entry of theirs that the catalogue does not
# list proves nothing by itself, so it is never RETIRED or GONE on the list alone. Only a provider known to
# omit models goes here, with what was observed; a provider whose list is merely thought incomplete does not.
# Each declares:
#   "reason"        why, in English and in French, as a NOTICE says it;
#   "probe"         how to ask the provider about ONE model, when it has no route that answers for it (LOOKUPS
#                   is for those that do): a request that proves the model exists as cheaply as the API
#                   allows, and how its answer is read (probe_verdict). An ACTIVE entry the list omits is
#                   asked about; a commented-out one never is, since it is one not routed to for its price
#                   and a call to it could cost. Without a probe, or when it cannot settle the question,
#                   the absence stays a NOTICE;
#   "free_listing"  a page of the provider's documentation, in Markdown, that tables the models it offers
#                   free, read for the NEW ones the list omits too (read_free_listing).
# Z AI. Its error codes are documented at https://docs.z.ai/api-reference/api-code (read 2026-11-24): the
# error is {"error": {"code": "<code>", "message": ...}} under an HTTP status, 1211 with HTTP 400 is
# "Unknown Model, please check the model code", and every 429 is a limit, a balance or a plan -- 1113
# insufficient balance, 1302 rate limit, 1305 service temporarily overloaded, 1308, 1310, 1311 plan does not
# include the model, and the rest -- which a model that does not exist is never answered with. So 200 and
# 429 say the model is served, and 400 with 1211 is the only answer that says it is not; every other answer
# (an authentication code, 1210 invalid parameter, 1212 and 1220-1222, which speak of the call and not the
# model, a 5xx, a timeout, a code the page does not list) settles nothing. The free models are the
# routed ones, so the probe costs nothing; "max_tokens": 1 keeps it small whatever is routed.
# The pricing page serves its tables as Markdown (https://docs.z.ai/guides/overview/pricing.md, read
# 2026-11-24), where a model free of charge is one whose Input and Output cells both read "Free".
INCOMPLETE_CATALOGUES = {
    "inpherio": {
        "reason": ("its listing holds only the models some device of its grid serves at that moment, so a model it does not "
                   "list may come back",
                   "sa liste ne tient que les modèles qu'un appareil de sa grille sert à cet instant : un modèle absent "
                   "peut revenir"),
    },
    "zai": {
        "reason": ("its catalogue omits its free \"Flash\" models, which are served all the same (a call to one "
                   "is answered, with an overload error at times, and never as an unknown model)",
                   "son catalogue omet ses modèles gratuits « Flash », qui sont servis malgré tout (un appel "
                   "à l'un d'eux reçoit une réponse, une erreur de surcharge parfois, jamais celle d'un modèle "
                   "inconnu)"),
        "probe": {
            "url": "https://api.z.ai/api/paas/v4/chat/completions",
            "body": lambda model: {"model": model, "messages": [{"role": "user", "content": "hi"}],
                                   "max_tokens": 1},
            "served": (200, 429),
            "unknown": ((400, "1211"),),
        },
        "free_listing": "https://docs.z.ai/guides/overview/pricing.md",
    },
}
# What a catalogue's address is made of besides its key: Cloudflare's carries the account's identifier in
# its path, which the secret gives and nothing that is printed may. The address in PROVIDERS keeps the
# placeholder, the identifier is put in at the last moment and is replaced like a key wherever a message
# could carry it.
ACCOUNT_VARIABLES = {"cloudflare": "MODEL_DRIFT_CLOUDFLARE_ACCOUNT_ID"}
ACCOUNT_ID = re.compile(r"[0-9a-fA-F]{32}")
FREE_READABLE = {"openrouter", "kilo", "requesty", "vercel", "bazaarlink", "meganova", "typhoon", "moondream", "sealion", "inpherio"}
# The providers whose API does not say which models are free, and whose pricing page does, model by model: a NEW model
# is free when the page lists it ("free_listed" of its catalogue), and not otherwise. OVHcloud's answers say it instead of a page.
FREE_LISTED = {"groq", "zai", "cloudflare", "axforge", "synap", "ovhcloud"}
# Anthropic's pricing page, as Markdown: what its models API omits of a model, its prices and whether it takes tools. A
# table is read by its header, never its place, and only what reads whole is kept: the page is untrusted data.
ANTHROPIC_PRICING_PAGE = "https://platform.claude.com/docs/en/about-claude/pricing.md"
ANTHROPIC_PRICE_COLUMNS = {"input": "Base input tokens", "cache_read": "Cache hits and refreshes",
                           "output": "Output tokens"}
ANTHROPIC_TOOL_COLUMN = "Tool use system prompt tokens"
ANTHROPIC_PRICE = re.compile(r"\$([0-9]{1,6}(?:\.[0-9]{1,18})?) / MTok")
ANTHROPIC_PROMPT_STEP = re.compile(r"for prompts (up to|over) ([0-9]{1,3}(?:,[0-9]{3}){0,3}) tokens")
FOOTNOTE_MARK = re.compile(r"<sup>[^<]*</sup>")


def markdown_tables(text):
    """[[cells]] of each table of a Markdown text: its header first, the line under it left out."""
    tables, rows = [], []
    for line in text.split("\n") + [""]:
        line = line.strip()
        if line.startswith("|") and line.endswith("|") and len(line) > 1:
            rows.append([cell.strip() for cell in line[1:-1].split("|")])
            continue
        if len(rows) > 2 and all(re.fullmatch(r":?-+:?", cell) for cell in rows[1]):
            tables.append([rows[0]] + rows[2:])
        rows = []
    return tables


def pricing_row_name(cell):
    """(the model's name, what the parenthesis after it says or None) of the first cell of a row: footnote marks off,
    and the last parenthesis, which may hold a link of its own."""
    name = FOOTNOTE_MARK.sub("", cell).strip()
    if not name.endswith(")"):
        return name, None
    depth = 0
    for at in range(len(name) - 1, -1, -1):
        depth += {")": 1, "(": -1}.get(name[at], 0)
        if depth == 0:
            return name[:at].strip(), name[at + 1:-1]
    return name, None


def read_anthropic_pricing(text):
    """({name: {"input", "output", "cache_read"}} as price_steps() gives them, {name of a model that takes tools}) of
    the pricing page. A name whose rows do not give every price, at each length of prompt, gives none."""
    price_table = tool_table = None
    for table in markdown_tables(text):
        header = table[0]
        if header[0] != "Model":
            continue
        if set(ANTHROPIC_PRICE_COLUMNS.values()) <= set(header):
            price_table = price_table or table
        elif len(header) > 1 and header[1].startswith(ANTHROPIC_TOOL_COLUMN):
            tool_table = tool_table or table
    if price_table is None or tool_table is None:
        raise FetchError("the pricing page no longer has its %s table" % ("price" if price_table is None else "tool use"))
    columns = {key: price_table[0].index(title) for key, title in ANTHROPIC_PRICE_COLUMNS.items()}
    rows, spoilt = {}, set()
    for cells in price_table[1:]:
        name, aside = pricing_row_name(cells[0])
        step = ANTHROPIC_PROMPT_STEP.fullmatch(aside or "")
        start = 0 if step is None or step.group(1) == "up to" else int(step.group(2).replace(",", "")) + 1
        found = {key: ANTHROPIC_PRICE.fullmatch(FOOTNOTE_MARK.sub("", cells[at]).strip()) if at < len(cells) else None
                 for key, at in columns.items()}
        if len(cells) != len(price_table[0]) or not all(found.values()) or start in rows.get(name, {}):
            spoilt.add(name)
            continue
        rows.setdefault(name, {})[start] = {key: match.group(1) for key, match in found.items()}
    prices = {}
    for name, steps in rows.items():
        read = {key: price_steps(None, [{"min": start, "cost": steps[start][key]} for start in sorted(steps)])
                for key in columns}
        if name not in spoilt and all(read.values()):
            prices[name] = read
    return prices, {pricing_row_name(cells[0])[0] for cells in tool_table[1:]}


def add_anthropic_pricing_page(opener, url, catalogue):
    """Give each model of the catalogue the prices and the tool calls its page states under its "display_name". The page
    offers no model and deletes nothing. It is public and no key is sent to it."""
    raw = fetch_raw(opener, url, {"User-Agent": USER_AGENT, "Accept": "text/markdown"}, FREE_LISTING_LIMIT)
    if len(raw) > FREE_LISTING_LIMIT:
        raise FetchError("the pricing page is too big to read")
    try:
        prices, tools = read_anthropic_pricing(raw.decode("utf-8"))
    except UnicodeDecodeError:
        raise FetchError("the pricing page is not text") from None
    for terms in catalogue["terms"].values():
        terms.update(prices.get(terms.get("display"), {}))
        # A model the tool table does not list is one the page says nothing of, not one without tools.
        terms["tools"] = True if terms.get("display") in tools else None


# A second source read for a provider, after its catalogue: the page that states which of its models are free,
# or Anthropic's prices, and how it is read into the catalogue. A page that cannot be read is that provider's error, and what the catalogue
# alone says stands (see run_online).
FREE_PAGES = {"vercel": (VERCEL_FREE_PAGE, add_vercel_free_page), "groq": (GROQ_FREE_PAGE, add_groq_free_page),
              "cloudflare": (CLOUDFLARE_FREE_PAGE, add_cloudflare_free_page),
              "ovhcloud": (OVHCLOUD_PAGE, add_ovhcloud_page), "axforge": (AXFORGE_FREE_PAGE, add_axforge_free_page),
              "synap": (SYNAP_FREE_PAGE, add_synap_free_page),
              "anthropic": (ANTHROPIC_PRICING_PAGE, add_anthropic_pricing_page)}
# What each of those pages is called in the provider's error, and, for the one that lists models its API omits (Vercel's),
# the reason an unread page leaves the catalogue incomplete. Groq's lists nothing its API does not: an unread page costs
# its models their free tier, which is a finding left to verify and never a deletion held back.
FREE_PAGE_NAMES = {"vercel": "its models page", "groq": "its rate-limits page", "cloudflare": "its pricing page",
                   "ovhcloud": "its catalogue page", "axforge": "its pricing page", "synap": "its free-tier page",
                   "anthropic": "its pricing page"}

# Where each other provider says what is free, which the report links under "to examine": its API
# does not say, so whoever checks a NEW model is sent to the page that does. Cerebras and Groq are
# linked on their rate-limits page, the one that states their free tier (Groq's "/pricing" leads to
# its home page); every page was opened when the entry was written.
PRICING_PAGES = {
    "cloudflare": "https://developers.cloudflare.com/workers-ai/platform/pricing/",
    "cerebras": "https://inference-docs.cerebras.ai/support/rate-limits",
    "sambanova": "https://cloud.sambanova.ai/plans",
    "gemini": "https://ai.google.dev/gemini-api/docs/pricing",
    "groq": "https://console.groq.com/docs/rate-limits",
    "mistral": "https://mistral.ai/pricing",
    "deepseek": "https://api-docs.deepseek.com/quick_start/pricing",
    "nvidia": "https://build.nvidia.com/",
    "ovhcloud": "https://www.ovhcloud.com/en/public-cloud/ai-endpoints/catalog/",
    "zai": "https://docs.z.ai/guides/overview/pricing",
    "centai": "https://cent-ai.dev/",
    "aionlabs": "https://www.aionlabs.ai/docs/rate-limits/",
    "anthropic": "https://platform.claude.com/docs/en/about-claude/pricing",
    "voyageai": "https://docs.voyageai.com/docs/pricing",
    "axforge": "https://axforge.ai/pricing/",
    "synap": "https://synap402.com/free.html",
}


def pricing_page_problems(providers, free_readable, pages):
    """What is wrong with the table of pricing pages, as sentences: a provider whose NEW models are
    listed to examine and has no page to examine them on, a page of a provider that is never listed
    there, and an address that is not a plain https one."""
    listed = [name for name in providers if name not in free_readable]
    problems = ["%s has no pricing page, so its NEW models are listed to examine with nowhere to "
                "examine them" % name for name in listed if name not in pages]
    problems += ["%s has a pricing page but none of its NEW models is ever listed to examine"
                 % name for name in sorted(pages) if name not in listed]
    problems += ["the pricing page of %s is not a plain https address: %r" % (name, url)
                 for name, url in sorted(pages.items())
                 if name in listed and not (isinstance(url, str) and url.startswith("https://")
                                            and url.isprintable() and " " not in url)]
    return problems


def fetch_text(opener, url, headers):
    raw = fetch_raw(opener, url, dict(headers, Accept="text/markdown"), VOYAGE_LIMIT)
    if len(raw) > VOYAGE_LIMIT:
        raise FetchError("the page is too big to read")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        raise FetchError("the page is not text") from None


def read_catalogue(opener, url, headers, reader, next_page):
    pages = []
    while url and len(pages) < MAX_PAGES:
        page = fetch_text(opener, url, headers) if reader in TEXT_READERS else fetch_json(opener, url, headers)
        pages.append(page)
        url = next_page(url, page) if next_page else None
    try:
        return reader(pages)
    except (TypeError, AttributeError, KeyError, IndexError, ValueError):
        # The readers are written for the shapes the providers document and guard the ones they
        # have thought of. An answer of a shape nobody thought of is that provider's error to
        # report, status 2, and not a crash of the whole run, which would leave every other
        # provider unread as well.
        raise FetchError("the answer has a shape this check does not read") from None


# Where a provider answers for ONE model by its id, on the three whose API reference documents it. A
# list can omit a model that is still served -- Gemini's omits a preview model that answers when asked
# for it -- so a model the list does not name is deleted only once the provider has also said, when
# asked for it directly, that there is no such model. Mistral answers for the subscription tier of the
# key: a model of another tier is missing from its list and answers 404 here, while a chat call to it
# is refused with 403, so for this key that is a retirement and the deletion stands. The references
# document the route and not the status of an unknown id, which is why nothing is deleted on any
# answer but a 404, and why that 404 is trusted only once the same route has answered 200 for a model
# the list does name.
LOOKUPS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta/models/",
    "groq": "https://api.groq.com/openai/v1/models/",
    "mistral": "https://api.mistral.ai/v1/models/",
}
LOOKUP_LIMIT = 30  # per provider and run: a list that omits more than this is not a retirement


def ask_for(opener, provider, identifier, headers):
    """What "provider" says when asked for the model "identifier": "served", "absent" (a 404), or
    why it did not say (a sentence, which never carries a key nor a response body)."""
    url = LOOKUPS[provider] + urllib.parse.quote(identifier, safe="/")
    try:
        answer = fetch_json(opener, url, headers)
    except FetchError as error:
        return "absent" if error.status == 404 else str(error)
    return "served" if isinstance(answer, dict) else "the answer is not an object"


def confirm_absences(provider, report, catalogue, opener, headers):
    """Ask "provider" for each model its list omits, on the providers that can be asked. A model it
    still serves is not retired: it leaves the findings, and is kept in report["served"]. One it
    says it does not know is marked "confirmed". Any other answer marks the finding "unconfirmed"
    with the reason, and the finding stays, to be left to a person."""
    if provider not in LOOKUPS:
        return
    trusted = {}

    def untrusted(slashed):
        # Why the route cannot be believed for ids of this shape (a slash may not be routed the
        # way a plain id is), or None once it has answered 200 for a listed model of that shape.
        if slashed not in trusted:
            sample = next((member for member in sorted(catalogue["members"])
                           if ("/" in member) == slashed), None)
            if sample is None:
                trusted[slashed] = "no listed model of this shape to check the lookup against"
            else:
                verdict = ask_for(opener, provider, sample, headers)
                trusted[slashed] = None if verdict == "served" else (
                    "the lookup of the listed model %s answered %s"
                    % (safe_text(sample), "404" if verdict == "absent" else verdict))
        return trusted[slashed]

    kept, asked = [], 0
    for finding in report["findings"]:
        if finding["kind"] not in ("retired", "gone"):
            kept.append(finding)
            continue
        kept.append(finding)
        reason = untrusted("/" in finding["id"])
        if reason is None and asked >= LOOKUP_LIMIT:
            reason = "more than %d models are missing from the list, too many to look up" % LOOKUP_LIMIT
        if reason is not None:
            finding["unconfirmed"] = reason
            continue
        asked += 1
        verdict = ask_for(opener, provider, finding["id"], headers)
        if verdict == "served":
            kept.pop()
            report.setdefault("served", []).append(finding)
        elif verdict == "absent":
            finding["confirmed"] = True
        else:
            finding["unconfirmed"] = verdict
    report["findings"] = kept


PROBE_READ = 4096  # what is read of a probe's answer: a code and a message, never more


def probe_verdict(probe, status, raw):
    """How a probe's answer reads: ("served", None), ("absent", None), or ("unsettled", why), the reason
    being a sentence that never carries a key nor any of the answer but its status and its numeric code."""
    code = None
    try:
        payload = json.loads(raw) if raw else None
    except (ValueError, RecursionError):
        payload = None
    if isinstance(payload, dict) and isinstance(payload.get("error"), dict):
        value = payload["error"].get("code")
        if isinstance(value, (str, int)) and not isinstance(value, bool) and re.fullmatch(r"\d{1,6}", str(value)):
            code = str(value)
    if (status, code) in probe["unknown"]:
        return "absent", None
    if status == 200:
        if isinstance(payload, dict) and "error" not in payload:
            return "served", None
        return "unsettled", "HTTP 200 with an answer that is not a completion"
    if status in probe["served"]:
        return "served", None
    return "unsettled", "HTTP %d%s" % (status, ", code %s" % code if code else "")


def ask_by_probe(opener, probe, identifier, headers):
    """What "probe" says when asked for the model "identifier": see probe_verdict. A failure of the
    request itself is "unsettled" too, and never "absent"."""
    body = json.dumps(probe["body"](identifier)).encode()
    headers = dict(headers, **{"Content-Type": "application/json"})
    try:
        raw, status = opener(probe["url"], headers, PROBE_READ, body), 200
    except urllib.error.HTTPError as error:
        try:
            raw = error.read(PROBE_READ + 1)
        except (OSError, ValueError, http.client.HTTPException):
            raw = b""
        status = error.code
    except urllib.error.URLError as error:
        return "unsettled", "network error: %s" % safe_text(error.reason, ERROR_READ)
    except (OSError, ValueError, http.client.HTTPException) as error:
        return "unsettled", "network error: %s" % error.__class__.__name__
    if len(raw) > PROBE_READ:
        return "unsettled", "HTTP %d with an answer too long to read" % status
    return probe_verdict(probe, status, raw)


def probe_absences(provider, report, catalogue, opener, headers):
    """For a provider of INCOMPLETE_CATALOGUES that declares a probe, settle each ACTIVE entry its list
    omits. One its free listing names is served and costs no request; the rest are asked about, and a model
    the provider serves leaves the findings and is kept in report["served"]. One it says does not
    exist becomes RETIRED, deleted like any other. Anything else leaves the NOTICE, with why. A commented-out
    entry is never asked about. A list that holds nothing is a failed read, and asks nothing."""
    probe = (INCOMPLETE_CATALOGUES.get(provider) or {}).get("probe")
    if not probe or not catalogue["members"]:
        return
    kept, asked = [], 0
    free_listed = catalogue.get("free_listed", ())
    for finding in report["findings"]:
        notice = finding.get("notice") or {}
        if finding["kind"] != "notice" or notice.get("what") != "unlisted" or notice.get("commented"):
            kept.append(finding)
            continue
        if finding["id"] in free_listed:
            # The provider's own page lists it as free: served, and no request is spent to know it.
            finding["served_by"] = "its pricing page"
            report.setdefault("served", []).append(finding)
            continue
        if asked >= LOOKUP_LIMIT:
            notice["probe"] = "more than %d models are missing from the list, too many to ask about" % LOOKUP_LIMIT
            kept.append(finding)
            continue
        asked += 1
        verdict, why = ask_by_probe(opener, probe, finding["id"], headers)
        if verdict == "served":
            report.setdefault("served", []).append(finding)
        elif verdict == "absent":
            kept.append({"kind": "retired", "id": finding["id"], "names": finding["names"], "confirmed": True})
        else:
            notice["probe"] = why
            kept.append(finding)
    report["findings"] = kept


FREE_LISTING_LIMIT = 1_000_000
FREE_MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def read_free_listing(markdown):
    """The ids of the models a provider's Markdown pricing page tables as free (see read_listing)."""
    return read_listing(markdown)[0]


def read_listing(markdown):
    """(free, priced): the ids of the models a provider's Markdown pricing page tables as free and as priced. A row of
    a table whose header names a "Model", an "Input" and an "Output" column is free with "Free" in both of the last two,
    and priced when it is not free and one of them holds a figure. The id is the name lowercased, which is how this
    provider writes it. A page with no such table is not one this check can read, which is that provider's error and
    never a model gone."""
    free, priced, tables = set(), set(), 0
    columns = None
    for line in markdown.splitlines():
        line = line.strip().lstrip(">").strip()
        if not (line.startswith("|") and line.endswith("|")):
            columns = None
            continue
        cells = [cell.strip().replace("\\", "") for cell in line.strip("|").split("|")]
        if columns is None:
            lowered = [cell.lower() for cell in cells]
            if "model" in lowered and "input" in lowered and "output" in lowered:
                columns = (lowered.index("model"), lowered.index("input"), lowered.index("output"))
                tables += 1
            continue
        if all(re.fullmatch(r":?-+:?", cell) for cell in cells if cell):
            continue
        if max(columns) < len(cells):
            name, price_in, price_out = (cells[column] for column in columns)
            if not FREE_MODEL_NAME.fullmatch(name):
                continue
            if price_in.lower() == "free" and price_out.lower() == "free":
                free.add(name.lower())
            elif any(re.search(r"[0-9]", price) for price in (price_in, price_out)):
                priced.add(name.lower())
    if not tables:
        raise FetchError("the pricing page holds no table of prices this check reads")
    return free, priced


def add_free_listing(opener, url, catalogue):
    """Read the provider's pricing page for its free models and offer the ones the list omits as NEW,
    labelled with where they were read. The key is never sent: the page is public documentation."""
    raw = fetch_raw(opener, url, {"User-Agent": USER_AGENT, "Accept": "text/markdown"}, FREE_LISTING_LIMIT)
    if len(raw) > FREE_LISTING_LIMIT:
        raise FetchError("the pricing page is too big to read")
    try:
        free, priced = read_listing(raw.decode("utf-8"))
    except UnicodeDecodeError:
        raise FetchError("the pricing page is not text") from None
    catalogue["free_listed"] = free
    # A model the page prices is a paid one: it is not free, and a NEW one is written commented out as paid.
    catalogue["priced_listed"] = priced - free
    for identifier in sorted(free):
        if identifier not in catalogue["candidates"]:
            offer(catalogue, identifier, usage=usage_of_id(identifier))
        if identifier in catalogue["candidates"]:
            catalogue["candidates"][identifier] = "listed free on its pricing page"


# ------------------------------------------------------------------------------------------------
# The diff
# ------------------------------------------------------------------------------------------------

def known_ids(entries, provider):
    """{id: [model_name, ...]} of the entries belonging to "provider"."""
    found = {}
    for entry in entries:
        attributed = attribute(entry["model"], entry["api_base"])
        if attributed and attributed[0] == provider:
            found.setdefault(attributed[1], []).append(entry["name"])
    return found


def listed_free(provider, catalogue, identifier):
    """Whether the catalogue that offers "identifier" states that it is free."""
    return ((provider in FREE_READABLE and identifier not in catalogue.get("priced_listed", ()))
            or identifier in catalogue.get("free_listed", ()))


def diff(provider, catalogue, active, commented, ignored):
    """The findings for one provider: dicts with a "kind", an "id" and what explains it."""
    members = catalogue["members"]
    findings = []
    # A catalogue whose second source could not be read is incomplete for the run: Vercel's page lists models its API
    # omits, so what the API alone does not list may be listed by the page.
    incomplete = INCOMPLETE_CATALOGUES.get(provider) or catalogue.get("partial")

    def absent(kind, identifier, names):
        if incomplete:
            return {"kind": "notice", "id": identifier, "names": names,
                    "notice": {"what": "unlisted", "reason": incomplete["reason"],
                               "commented": kind == "gone"}}
        return {"kind": kind, "id": identifier, "names": names}

    for identifier, names in sorted(active.items()):
        if identifier not in members:
            findings.append(absent("retired", identifier, names))
        elif identifier in catalogue["notices"]:
            findings.append({"kind": "notice", "id": identifier, "names": names,
                             "notice": catalogue["notices"][identifier]})
    for identifier, names in sorted(commented.items()):
        if identifier not in members and identifier not in active:
            findings.append(absent("gone", identifier, names))

    back = set()
    if provider == "openrouter":
        for identifier, names in sorted(commented.items()):
            twin = identifier + ":free"
            if (not identifier.endswith(":free") and twin in catalogue["candidates"]
                    and twin not in active):
                findings.append({"kind": "back", "id": twin, "names": names})
                back.add(twin)
    findings += [{"kind": "back", "id": identifier, "names": commented[identifier]}
                 for identifier in sorted(catalogue.get("usable", ()))]

    known = set(active) | set(commented) | set(ignored)
    for identifier, label in sorted(catalogue["candidates"].items()):
        if identifier in known or identifier in back:
            continue
        if catalogue["aliases"].get(identifier, set()) & known:
            continue
        findings.append({"kind": "new", "id": identifier, "label": label,
                         "usage": catalogue.get("usages", {}).get(identifier, CHAT),
                         "free": listed_free(provider, catalogue, identifier),
                         "priced": identifier in catalogue.get("priced_listed", ()),
                         **({"run_only": True} if identifier in catalogue.get("run_only", ()) else {}),
                         **({"limits": catalogue["limits"][identifier]}
                            if identifier in catalogue.get("limits", {}) and catalogue["limits"][identifier] else {})})
    return findings


# ------------------------------------------------------------------------------------------------
# The rankings: figures and a suggested place for each NEW model
# ------------------------------------------------------------------------------------------------
# The order of a cascade follows the intelligence and the speed of its models, which someone looked
# up by hand for each. For a NEW model the report now carries the figures Artificial Analysis publishes
# and where they would put it among the models already in each router's cascade -- a suggestion with
# its source and its day, never applied. It is not a catalogue of a provider, so it is read apart
# from them: without its key the run says "not covered" like for any key it lacks, and a failed
# read is reported and changes neither the exit status nor what the run may delete.

RANKING_KEY = "MODEL_DRIFT_ARTIFICIAL_ANALYSIS_API_KEY"
RANKING_URL = "https://artificialanalysis.ai/api/v2/language/models/free"
RANKING_SITE = "https://artificialanalysis.ai/"
# The router and the figure that decides its place. "code-agent" is held to strict tool calls and
# a long context besides, which a score does not say: the report says so, and nothing here applies. "fiction"
# has a contract and a table in the document of the routes like the others, but none of its members has a
# figure, so no new model is ever placed in it and its report lists them unranked. "paid" is ranked like "pro".
RANKING_ROUTERS = (("pro", "intelligence"), ("flash", "intelligence"), ("flash-lite", "speed"),
                   ("code", "coding"), ("code-agent", "intelligence"), ("fiction", "intelligence"),
                   ("paid", "intelligence"))
# The routers whose cascade is chosen for its speed: a model slower than the slowest of the members
# the ranking knows is not placed there, however high it would rank on the figure above. The template's
# ordering rule makes eligibility a question apart from rank, and a slow model has no place in these.
RANKING_SPEED_ROUTERS = ("flash", "flash-lite")
RANKING_FIGURES = {
    "intelligence": ("indice d'intelligence", "intelligence index"),
    "coding": ("indice de code", "coding index"),
    "speed": ("jetons par seconde", "output tokens per second"),
}
RANKING_MIN_KEY = 4  # a shorter spelling ("o3") says too little to be taken for a model
RANKING_LISTED = 25  # models in the table and the places: each takes up to six lines of a body GitHub caps


def squash(text):
    """Letters and digits only, in lower case: "Gemini 3.1 Flash-Lite" and "gemini-3-1-flash-lite" are
    the same model to anyone, and are the same string here."""
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def figure(value):
    """A finite number, or None: a boolean, a string and "NaN" are not figures."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if value == value and abs(value) != float("inf") else None


def speed_figure(value):
    """A speed in tokens per second, or None. Zero or less is no speed of a model that answers: the
    real answer gave 0.0 to models that serve, so it is read as "not measured". The API's reference
    does not say what it sends for those, this is read off what it did send."""
    speed = figure(value)
    return speed if speed is not None and speed > 0 else None


def blended_price(price_in, price_out):
    """The price per million tokens at three input tokens to one output, as Artificial Analysis blends
    it, or None when either price is not a figure: the free tier publishes the two and not the blend."""
    price_in, price_out = figure(price_in), figure(price_out)
    return None if price_in is None or price_out is None else (3 * price_in + price_out) / 4


def has_more_pages(payload):
    """Whether the page says another follows: only an explicit true does, so a page without
    "pagination" is the last one."""
    pagination = payload.get("pagination") if isinstance(payload, dict) else None
    return isinstance(pagination, dict) and pagination.get("has_more") is True


def read_ranking_models(payload):
    """The models of one page of the free language models endpoint, as documented on its API reference:
    a "data" list of objects with "name", "slug", "evaluations" (the intelligence and coding indexes),
    "pricing" and "performance_v3" (the mean output speed). Anything else in an object is ignored and a
    missing figure is None; what is shown of it is cut to plain words, since the answer is untrusted
    text."""
    items = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(items, list):
        raise FetchError('the answer holds no "data" list')
    models = []
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            continue
        evaluations = item.get("evaluations") if isinstance(item.get("evaluations"), dict) else {}
        pricing = item.get("pricing") if isinstance(item.get("pricing"), dict) else {}
        performance = item.get("performance_v3") if isinstance(item.get("performance_v3"), dict) else {}
        creator = item.get("model_creator") if isinstance(item.get("model_creator"), dict) else {}
        slug = item.get("slug") if isinstance(item.get("slug"), str) else ""
        models.append({
            "name": safe_text(item["name"], 80),
            # Compared with an id, never shown.
            "slug": slug.lower(),
            "creator": safe_text(creator.get("name") or "", 40),
            "keys": {key for key in (squash(slug), squash(item["name"])) if len(key) >= RANKING_MIN_KEY},
            "intelligence": figure(evaluations.get("artificial_analysis_intelligence_index")),
            "coding": figure(evaluations.get("artificial_analysis_coding_index")),
            "speed": speed_figure(performance.get("mean_output_tokens_per_second")),
            "slug": slug if SAFE_ID.fullmatch(slug) else "",
            "first_answer": seconds_figure(performance.get("mean_time_to_first_answer_token_seconds")),
            "price": blended_price(pricing.get("price_1m_input_tokens"), pricing.get("price_1m_output_tokens")),
            # Read for the ladder of reference models alone, which shows them.
            "price_in": figure(pricing.get("price_1m_input_tokens")),
            "price_out": figure(pricing.get("price_1m_output_tokens")),
            "release": reference_day(item.get("release_date")),
        })
    return models


def read_rankings(opener, environment, today):
    """The state of the ranking source: {"status": "no key" | "read" | "error", "key", "date", ...}."""
    ranking = {"status": "read", "key": RANKING_KEY, "date": today, "models": []}
    key = (environment.get(RANKING_KEY) or "").strip()
    if not key:
        ranking["status"] = "no key"
        return ranking
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json", "x-api-key": key}
    try:
        for number in range(1, MAX_PAGES + 1):
            payload = fetch_json(opener, "%s?page=%d" % (RANKING_URL, number), headers)
            ranking["models"] += read_ranking_models(payload)
            ranking["index_version"] = figure(payload.get("intelligence_index_version"))
            if not has_more_pages(payload):
                break
        else:
            raise FetchError("the ranking source still has pages after %d" % MAX_PAGES)
    except FetchError as error:
        ranking["status"] = "error"
        ranking["models"] = []
        ranking["error"] = shown_error(error, environment)
    return ranking


def match_ranking(provider, identifier, label, models):
    """(model, how) for the ranking entry that spells like this model, or (None, why not). The spelling
    of the id's last segment, then the provider's own name for the model, must equal an entry's
    slug or name once squashed; two entries that do are no answer. It is a guess, and shown as one."""
    tails = [("identifiant", squash(re.sub(r":free$", "", identifier.rsplit("/", 1)[-1])))]
    if label:
        tails.append(("nom", squash(re.sub(r"\s*\(free\)\s*$", "", label.split(": ", 1)[-1]))))
    ambiguous = False
    for how, key in tails:
        if len(key) < RANKING_MIN_KEY:
            continue
        found = [model for model in models if key in model["keys"]]
        if len(found) == 1:
            return found[0], how
        ambiguous = ambiguous or len(found) > 1
    return None, "ambigu" if ambiguous else "inconnu"


def suggest_places(model, template, models):
    """{router: {...}} where the figure that decides a router's place puts "model" among the members of
    that router's cascade the ranking knows: before the first of them it beats, or after the last. A
    router whose cascade has no ranked member, or a model with no such figure, is left out. In the
    routers of RANKING_SPEED_ROUTERS the model must first be as fast as the slowest member whose speed
    is known: a slower one gets {"ineligible": "slower", ...} and no place, one whose speed is unknown
    (or against which no member has a speed) gets {"ineligible": "model" | "members"}. A model with no
    figure at all is left out everywhere, not said unevaluated."""
    lists = router_orders(template["document"])
    entries = {entry["name"]: entry for entry in template["active"] if isinstance(entry["name"], str)}
    has_figures = any(model.get(key) is not None for key in ("intelligence", "coding", "speed"))
    places = {}
    for router, metric in RANKING_ROUTERS:
        members = lists.get(("router_settings.fallbacks", router))
        if not members or not has_figures:
            continue
        known_members = []
        for name in members:
            entry = entries.get(name)
            attributed = attribute(entry["model"], entry["api_base"]) if entry else None
            known = match_ranking(attributed[0], attributed[1], "", models)[0] if attributed else None
            if known is not None:
                known_members.append((name, known))
        if router in RANKING_SPEED_ROUTERS:
            speeds = [(name, known["speed"]) for name, known in known_members if known.get("speed") is not None]
            if model.get("speed") is None:
                places[router] = {"ineligible": "model"}
                continue
            if not speeds:
                places[router] = {"ineligible": "members"}
                continue
            slowest = min(speeds, key=lambda member: member[1])
            if model["speed"] < slowest[1]:
                places[router] = {"ineligible": "slower", "speed": model["speed"], "slowest": slowest}
                continue
        value = model.get(metric)
        scored = [(name, known[metric]) for name, known in known_members if known.get(metric) is not None]
        if value is None or not scored:
            continue
        places[router] = {"metric": metric, "value": value, "ranked": len(scored), "of": len(members),
                          "before": next(((name, score) for name, score in scored if score < value), None),
                          "last": scored[-1]}
    return places


def rank_new_models(result, template):
    """One row per NEW chat model: what the ranking source says of it and where it would go. A model of
    another usage is no language model, so the ranking of language models has nothing to say of it."""
    ranking = result["rankings"]
    if ranking["status"] != "read":
        return []
    return [ranking_row(report["name"], finding["id"], finding.get("label", ""), ranking, template)
            for report in result["providers"] for finding in report["findings"]
            if finding["kind"] == "new" and finding["usage"] == CHAT]


def ranking_row(provider, identifier, label, ranking, template):
    """What a ranking that was read says of one chat model, and where it would go."""
    model, how = match_ranking(provider, identifier, label, ranking["models"])
    return {"provider": provider, "id": identifier, "model": model, "how": how,
            "places": suggest_places(model, template, ranking["models"]) if model else {}}


def rank_replaced_models(text, result, template):
    """The same rows for the commented-out models whose comment names a version the file no longer has, which may be routed
    again (replacement_plan)."""
    ranking = result["rankings"]
    if ranking["status"] != "read":
        return []
    return [ranking_row(step["provider"], step["id"], facts["label"], ranking, template)
            for step in replaced_versions(text)
            for facts in [result["standing"].get(step["provider"], {}).get(step["id"])] if facts is not None]


def standing_facts(result, template, catalogues):
    """{provider: {id: facts}} of the models the file holds or the catalogue offers, for each provider of
    REPLACEMENT_CATALOGUES whose every source was read: what an older version is compared with a newer one on, None for what
    the catalogue does not state, and whether it is offered free, with nothing announced against it."""
    standing = {}
    for report in result["providers"]:
        name = report["name"]
        if name not in REPLACEMENT_CATALOGUES or report["status"] != "read":
            continue
        catalogue = catalogues[name]
        standing[name] = {}
        for identifier in {**known_ids(template["active"], name), **known_ids(template["commented"], name),
                           **catalogue["candidates"]}:
            if identifier not in catalogue["members"]:
                continue
            sheet, terms = catalogue["sheets"].get(identifier, {}), catalogue["terms"].get(identifier, {})
            standing[name][identifier] = {
                "label": catalogue["candidates"].get(identifier, ""), "usage": catalogue["usages"].get(identifier),
                "sheet": dict(sheet), "window": sheet.get("max_input_tokens"), "images": sheet.get("supports_vision"),
                "answer": sheet.get("max_output_tokens"), "tools": terms.get("tools"), "input": terms.get("input"),
                "output": terms.get("output"), "cache_read": terms.get("cache_read"),
                "free": (identifier in catalogue["candidates"] and identifier not in catalogue["notices"]
                         and listed_free(name, catalogue, identifier))}
    return standing


# ------------------------------------------------------------------------------------------------
# LiteLLM's model map: a second source of announced retirements
# ------------------------------------------------------------------------------------------------
# A provider's own API is the first source of a retirement it announces, and several publish nothing of the
# kind (Google's lists no deprecation at all), so the drift run could not tell a person that a model was
# about to go. LiteLLM's public price map carries an optional "deprecation_date" per model, read here as a
# double check of the providers' own signals: it is a public file of a public repository, read once per run
# without a key, and no model is ever called. It decides nothing about deletion, which stays driven by the
# provider's catalogue alone; an announced retirement is a NOTICE for a person, whichever source says it.

LITELLM_MAP_URL = "https://raw.githubusercontent.com/BerriAI/litellm/main/model_prices_and_context_window.json"
LITELLM_MAP_SITE = "https://github.com/BerriAI/litellm/blob/main/model_prices_and_context_window.json"
LITELLM_MAP_MAX = 16 * 1024 * 1024
# The providers the map keys as "<prefix>/<id>", the prefix being the one the template's "model:" carries for
# the native ones (LITELLM_PREFIXES where it is not the provider's name) and the provider's own name for the two
# that the template reaches as "openai/<id>" on their host. The others reached that way (Kilo Gateway,
# Requesty, Cent AI, Aion Labs) have no key in the map, and looking one up as "openai/<id>" would read the
# deprecation of OpenAI's own model of that name: their entries are skipped, which says nothing of them. Anthropic's
# models are keyed by their bare id, as the map keys the models of LiteLLM's oldest providers.
LITELLM_MAP_PROVIDERS = frozenset(NATIVE_PROVIDERS) | {"sambanova", "ovhcloud"}
LITELLM_MAP_BARE = frozenset({"anthropic"})
# What a provider's notice says that is a retirement, as opposed to a model that is no longer free.
DEPRECATION_KINDS = ("expiration", "deprecation", "inactive")
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


def day_of(text):
    """The day a text names, "YYYY-MM-DD", or None: a date, or a timestamp that starts with one, and a real
    day of the calendar. What is shown of the map is only ever such a day, never a piece of its text."""
    match = DAY.match(text.strip()) if isinstance(text, str) else None
    if not match:
        return None
    try:
        datetime.date.fromisoformat(match.group(0))
    except ValueError:
        return None
    return match.group(0)


def litellm_map_key(provider, identifier):
    """The key LiteLLM's map holds the model under, or None when the map has none for this provider."""
    if provider not in LITELLM_MAP_PROVIDERS:
        return None
    if provider in LITELLM_MAP_BARE:
        return identifier
    return "%s/%s" % (LITELLM_PREFIXES.get(provider, provider), identifier)


def read_litellm_map(opener, today):
    """The state of LiteLLM's map: {"status": "read" | "error", "date", ...}. "read" holds "dates", the day
    of each key that has a valid "deprecation_date", and "members", every model key it carries. "error"
    says why nothing was read, and is never more than the kind of failure. It raises nothing and changes
    nothing else of the run: the providers' own signals stand, and a deletion rests on a catalogue alone."""
    state = {"status": "read", "date": today, "url": LITELLM_MAP_URL, "dates": {}, "members": set(),
             "matched": 0}
    try:
        raw = fetch_raw(opener, LITELLM_MAP_URL, {"User-Agent": USER_AGENT, "Accept": "application/json"},
                        LITELLM_MAP_MAX)
        if len(raw) > LITELLM_MAP_MAX:
            raise FetchError("the map is larger than %d bytes" % LITELLM_MAP_MAX)
        try:
            payload = json.loads(raw)
        except ValueError:
            raise FetchError("the map is not JSON") from None
        except RecursionError:
            raise FetchError("the map is nested too deeply to read") from None
        if not isinstance(payload, dict):
            raise FetchError("the map is not an object")
        models = {key: value for key, value in payload.items()
                  if isinstance(key, str) and key != "sample_spec" and isinstance(value, dict)}
        if not any("litellm_provider" in value for value in models.values()):
            # Without it any object would read as a map in which no model is deprecated.
            raise FetchError("no entry of the map names a litellm_provider")
        state["members"] = set(models)
        state["dates"] = {key: day for key, value in models.items()
                          if (day := day_of(value.get("deprecation_date")))}
    except FetchError as error:
        return {"status": "error", "date": today, "url": LITELLM_MAP_URL, "error": safe_text(error, 120)}
    except Exception as error:
        return {"status": "error", "date": today, "url": LITELLM_MAP_URL,
                "error": "failed: %s" % error.__class__.__name__}
    return state


def deprecation_notice(provider, denies, litellm_date, label, provider_read, map_read, today, commented):
    """The NOTICE of one entry, from what the provider's catalogue says of it ("provider": its notice when it
    announces a retirement, "denies" when it states in so many words that the model is active, not
    deprecated) and what the map says ("litellm_date": its day, or None when it is silent or carries no such
    model), or None when neither announces anything.

    One source announcing and the other silent is a retirement announced, and the notice says which source
    said it. Both announcing the same day is one notice citing both. The sources contradict when they give
    two days, or when the provider says in so many words that the model is active while the map gives a day:
    the retirement is kept, on the earliest day, and the notice carries the disagreement for a WARNING. A
    provider that announces with no day (a flag) cannot differ from a day the map gives. A day already
    passed is a notice all the same, since the model is still listed: it says so, and deletes nothing."""
    if provider is None and litellm_date is None:
        return None
    provider_date = provider.get("date") if provider else None
    provider_day = day_of(provider_date)
    notice = {"what": provider["what"] if provider else "deprecation",
              "date": provider_date if provider else litellm_date,
              "replacement": provider.get("replacement") if provider else None,
              "provider": label, "provider_read": provider_read, "map_read": map_read,
              "provider_date": provider_date, "litellm_date": litellm_date,
              "sources": (["provider"] if provider else []) + (["litellm"] if litellm_date else []),
              "conflict": None, "commented": commented}
    if provider and litellm_date:
        if provider_day and provider_day != litellm_date:
            notice["conflict"] = "dates"
            notice["date"] = min(provider_day, litellm_date)
        elif provider_day:
            notice["date"] = provider_day
        else:
            notice["date"] = litellm_date
    elif litellm_date and denies:
        notice["conflict"] = "provider_active"
    day = day_of(notice["date"])
    notice["passed"] = bool(day and day < today)
    return notice


def add_litellm_dates(result, template, catalogues, today):
    """Combine, for every entry of the file (active or commented out), the provider's own deprecation signal
    with the map's, and put the result in the provider's findings as a NOTICE: the one the provider's reader
    already made is replaced by it, and an entry only the map or a commented-out one has gets its own. An
    entry its provider's catalogue no longer lists is left to the deletion, and an entry of a provider that
    was not read is judged on the map alone, which the notice says."""
    litellm = result["litellm"]
    read = litellm["status"] == "read"
    for report in result["providers"]:
        name = report["name"]
        catalogue = catalogues.get(name)
        active = known_ids(template["active"], name)
        entries = [(identifier, names, False) for identifier, names in active.items()]
        entries += [(identifier, names, True) for identifier, names
                    in known_ids(template["commented"], name).items() if identifier not in active]
        existing = {finding["id"]: finding for finding in report["findings"]
                    if finding["kind"] == "notice" and finding["notice"].get("what") in DEPRECATION_KINDS}
        for identifier, names, commented in sorted(entries, key=lambda entry: entry[0]):
            listed = catalogue is not None and identifier in catalogue["members"]
            if catalogue is not None and not listed and name not in INCOMPLETE_CATALOGUES:
                continue
            key = litellm_map_key(name, identifier)
            if read and key in litellm["members"]:
                litellm["matched"] += 1
            notice = (catalogue or {}).get("notices", {}).get(identifier) if listed else None
            if notice and notice.get("what") not in DEPRECATION_KINDS:
                notice = None
            notice = deprecation_notice(
                notice, listed and identifier in catalogue.get("not_deprecated", ()),
                litellm["dates"].get(key) if read else None, PROVIDER_LABELS[name], catalogue is not None,
                read, today, commented)
            if notice is None:
                continue
            finding = None if commented else existing.get(identifier)
            if finding is not None:
                finding["notice"] = notice
            else:
                report["findings"].append({"kind": "notice", "id": identifier, "names": names, "notice": notice})


def deprecation_conflicts(result):
    """[(report, finding)] of the notices whose two sources disagree, which the summary and the pull
    request of the deletions both print as a WARNING."""
    return [(report, finding) for report in result["providers"] for finding in report["findings"]
            if finding["kind"] == "notice" and finding["notice"].get("conflict")]


def sheet_differences(template, catalogues):
    """Where the sheet an active entry declares in its "model_info" differs from what its provider's catalogue states
    of the model: [{"provider", "id", "name", "field", "declared", "listed"}], in the order of the file. Only a
    field both sides state is compared, so an entry with no sheet, and a catalogue that is silent on a field, give
    nothing. This is a report and no finding: nothing in it changes the exit status or what is deleted."""
    differences = []
    for entry in template["active"]:
        attributed = attribute(entry["model"], entry["api_base"])
        info = entry["item"].get("model_info") if isinstance(entry["item"], dict) else None
        if not attributed or not isinstance(info, dict) or attributed[0] not in catalogues:
            continue
        provider, identifier = attributed
        stated = catalogues[provider]["sheets"].get(identifier, {})
        for field in SHEET_FIELDS:
            if field not in stated or field not in info:
                continue
            declared = info[field]
            # A boolean is never a count: True == 1 in Python, which is no agreement about a window.
            if declared != stated[field] or isinstance(declared, bool) != isinstance(stated[field], bool):
                differences.append({"provider": provider, "id": identifier, "name": entry["name"], "field": field,
                                    "declared": declared, "listed": stated[field]})
    return differences


def run_online(text, environment, opener, today):
    """Read every catalogue and diff it against the file. Returns the result the renderers read."""
    template, problems = read_template(text)
    result = {"date": today, "rules": problems, "providers": [], "unattributed": [],
              "unreadable": template is None}
    if template is None:
        return result
    result["names"] = sorted({entry["name"] for entry in template["active"] + template["commented"]
                              if isinstance(entry["name"], str)})
    result["unattributed"] = sorted({
        entry["model"] for entry in template["active"]
        if attribute(entry["model"], entry["api_base"]) is None and isinstance(entry["model"], str)
        and entry["model"] != COMPLEXITY_ROUTER_MODEL
    })
    result["placed"] = placed_names(CONTRACTS.read_text(encoding="utf-8"))
    catalogues = {}
    for name, url, key_variable, send_key, reader, next_page in PROVIDERS:
        active = known_ids(template["active"], name)
        commented = known_ids(template["commented"], name)
        ignored = {identifier for provider, identifier in template["ignored"] if provider == name}
        report = {"name": name, "active": len(active), "commented": len(commented),
                  "known": len(set(active) | set(commented)),
                  "key": key_variable, "status": "read", "findings": [],
                  "basis": provider_basis(template["active"] + template["commented"], name)}
        result["providers"].append(report)
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if key_variable:
            key = (environment.get(key_variable) or "").strip()
            account_variable = ACCOUNT_VARIABLES.get(name)
            account = (environment.get(account_variable) or "").strip() if account_variable else ""
            report["unset"] = [variable for variable, value in ((key_variable, key), (account_variable, account))
                               if variable and not value]
            if report["unset"]:
                report["status"] = "no key"
                continue
            headers.update(send_key(key))
            if account_variable:
                if not ACCOUNT_ID.fullmatch(account):
                    # It goes into the path of the address, so it is held to its spelling, and never shown.
                    report["status"] = "error"
                    report["error"] = "%s is not an account identifier of 32 hexadecimal characters" % account_variable
                    report["error_class"] = "answer"
                    continue
                url = url.replace("{account_id}", account)
        try:
            catalogue = read_catalogue(opener, url, headers, reader, next_page)
        except FetchError as error:
            report["status"] = "error"
            report["error"] = shown_error(error, environment)
            report["error_class"] = error_class(error)
            continue
        free_listing = (INCOMPLETE_CATALOGUES.get(name) or {}).get("free_listing")
        if free_listing:
            try:
                add_free_listing(opener, free_listing, catalogue)
            except FetchError as error:
                # The list was read and its findings stand; the page is a second source for NEW models
                # only, and what it could not say deletes nothing. It is the provider's error all the same.
                report["status"] = "error"
                report["error"] = "its pricing page: " + shown_error(error, environment)
                report["error_class"] = error_class(error)
        free_page = FREE_PAGES.get(name)
        if free_page:
            try:
                free_page[1](opener, free_page[0], catalogue)
            except FetchError as error:
                # The page lists models the API omits, so without it an entry the API does not list may be listed
                # all the same: its absence is a NOTICE and deletes nothing. What the API announced stands, and
                # the unread page is the provider's error.
                report["status"] = "error"
                report["error"] = FREE_PAGE_NAMES[name] + ": " + shown_error(error, environment)
                report["error_class"] = error_class(error)
                if name == "vercel":
                    catalogue["partial"] = {"reason": (
                        "its models page, which lists models its API omits, could not be read",
                        "sa page des modèles, qui liste des modèles que son API omet, n'a pas pu être lue")}
        if name == "groq" and report["status"] != "error":
            add_groq_answer_lengths(opener, catalogue, headers, set(active) | set(commented) | set(ignored))
        if name == "ovhcloud":
            add_ovhcloud_limits(opener, catalogue, active, commented, ignored)
        report["members"] = len(catalogue["members"])
        report["candidates"] = len(catalogue["candidates"])
        report["unsafe"] = catalogue["unsafe"]
        report["findings"] = diff(name, catalogue, active, commented, ignored)
        confirm_absences(name, report, catalogue, opener, headers)
        probe_absences(name, report, catalogue, opener, headers)
        catalogues[name] = catalogue
    result["routes"] = read_provider_routes(opener, result, addition_entries(text.split("\n")) or [])
    result["litellm"] = read_litellm_map(opener, today)
    add_litellm_dates(result, template, catalogues, today)
    result["sheets"] = sheet_differences(template, catalogues)
    result["sheet_providers"] = sheet_providers(template)
    # What each catalogue states of the sheet of a NEW model, which the entry an addition writes carries.
    result["new_sheets"] = {"%s/%s" % (report["name"], finding["id"]): dict(catalogues[report["name"]]["sheets"][finding["id"]])
                            for report in result["providers"] if report["name"] in catalogues
                            for finding in report["findings"]
                            if finding["kind"] == "new" and finding["id"] in catalogues[report["name"]]["sheets"]}
    # What each catalogue of REPLACEMENT_CATALOGUES states of the models the file holds (replacement_plan).
    result["standing"] = standing_facts(result, template, catalogues)
    result["rankings"] = read_rankings(opener, environment, today)
    result["ranked"] = rank_new_models(result, template)
    result["ranked_again"] = rank_replaced_models(text, result, template)
    return result


def error_class(error):
    """What kind of failure a FetchError is, in one word the workflow can carry and the issue show:
    the class of its HTTP status, "network" when nothing answered, "answer" when what answered could
    not be read. Never more: the status class says what a person needs, and nothing of a key or a
    body can ride on it."""
    if error.status is not None:
        return "%dxx" % (error.status // 100) if 100 <= error.status <= 599 else "answer"
    return "network" if str(error).startswith("network error") else "answer"


def unreadable_providers(result):
    """[(provider, class)] of the catalogues the run could not read, or None when the model list itself
    could not be read, which reads no catalogue and says nothing of them. These alone make the workflow
    try again two hours later, and open its issue when the day's last attempt still cannot read one."""
    if result["unreadable"]:
        return None
    return [(report["name"], report.get("error_class") or "answer")
            for report in result["providers"] if report["status"] == "error"]


def exit_status(result):
    if result["unreadable"] or any(p["status"] == "error" for p in result["providers"]):
        return 2
    if result["rules"] or any(p["findings"] for p in result["providers"]):
        return 1
    return 0


def is_complete(result):
    """True when every provider's catalogue was read. Not the same as the exit status: a provider
    whose key is missing is reported "not covered" and is no error, so a run that read nothing of it
    can still exit 0 -- and "nothing to delete" then only means "nothing seen" for that provider."""
    return not result["unreadable"] and all(p["status"] == "read" for p in result["providers"])


def undeleted_count(result):
    """How many RETIRED and GONE findings the run did not delete: those it refused to, and all of
    them when it was not asked to delete anything. A deletion pull request is closed over "nothing
    left to delete" only when this is 0 -- "changed nothing" also means "refused everything"."""
    return sum(1 for report in result["providers"] for finding in report["findings"]
               if finding["kind"] in ("retired", "gone")
               and finding.get("removal", {}).get("status") != "applied")


# ------------------------------------------------------------------------------------------------
# Epoch AI's benchmark data: the source of the code positions, and of the capabilities index
# ------------------------------------------------------------------------------------------------

EPOCH_URL = "https://epoch.ai/data/benchmark_data.zip"
EPOCH_SITE = "https://epoch.ai/benchmarks"
EPOCH_ATTRIBUTION = "Epoch AI, benchmark data, CC BY 4.0"
# The benchmark files the code positions are read from, as (key, name shown, the column that holds the score).
# Only these five members of the archive, and the capabilities index below, are ever opened, by their
# exact name: a web interface arena measures design and is left out on purpose, and nothing else of the
# archive is a code position.
EPOCH_FILES = (
    ("deepswe_external", "DeepSWE", "Pass@1"),
    ("swe_bench_verified", "SWE-bench Verified", "mean_score"),
    ("cursorbench_external", "CursorBench", "Score"),
    ("terminalbench_external", "Terminal-Bench", "Accuracy mean"),
    ("ale_bench_external", "ALE-Bench", "Performance"),
)
EPOCH_KEYS = tuple(key for key, _, _ in EPOCH_FILES)
EPOCH_ID_COLUMN = "Model version"
# The capabilities index (ECI) is one figure per model, in a member of its own: the model's display name
# and the index. It is held under its own key where the archive says what it did not read.
EPOCH_ECI_KEY = "eci"
EPOCH_ECI_MEMBER = "epoch_capabilities_index/eci_scores.csv"
EPOCH_ECI_ID_COLUMN = "Display name"
EPOCH_ECI_COLUMN = "eci"
# The archive is downloaded whole and its members are read from memory, never extracted. The caps are
# a few times what the real figures are, so that an answer that is not the archive is refused before
# it is held, and a member that expands far beyond its size is cut.
EPOCH_MAX_ARCHIVE = 8 * 1024 * 1024
EPOCH_MAX_MEMBER = 2 * 1024 * 1024
EPOCH_MAX_ROWS = 20000
EPOCH_MAX_BAD_ROWS = 1000
EPOCH_MAX_ID = 200
# A member has a code position only if this many benchmark files hold a score for it, and a threshold on the
# code scale is read from at least this many files too.
EPOCH_MIN_FILES = 2


def epoch_member_name(key):
    return key + ".csv"


def read_epoch_scores(raw, column, id_column=EPOCH_ID_COLUMN):
    """({name: best score}, rows read, rows left out) of one CSV member, or the reason it is not read
    as a string. A model version listed several times (Terminal-Bench has a row per agent) keeps its
    best score. A row with no name, or no score that is a finite number, is left out and counted, and
    a file that is not a table at all is no file."""
    try:
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig", errors="replace")))
        if id_column not in (reader.fieldnames or ()) or column not in reader.fieldnames:
            return "it has not the columns expected"
        rows = iter(reader)
        scores, read, bad = {}, 0, 0
        while read + bad < EPOCH_MAX_ROWS and bad <= EPOCH_MAX_BAD_ROWS:
            try:
                row = next(rows)
            except StopIteration:
                break
            except csv.Error:
                bad += 1
                continue
            identifier, text = row.get(id_column), row.get(column)
            try:
                score = figure(float(text.strip())) if isinstance(text, str) else None
            except ValueError:
                score = None
            if not isinstance(identifier, str) or not identifier.strip() or score is None \
                    or len(identifier.strip()) > EPOCH_MAX_ID:
                bad += 1
                continue
            read += 1
            identifier = identifier.strip()
            scores[identifier] = max(scores.get(identifier, score), score)
    except (csv.Error, ValueError):
        return "it is not read as a table"
    return (scores, read, bad) if scores else "it has no usable row"


def read_epoch_member(archive, name, column, id_column=EPOCH_ID_COLUMN):
    """The scores of one member of the archive, found by its exact name, as read_epoch_scores gives
    them, or the reason it is not read. At most EPOCH_MAX_MEMBER bytes of it are read, whatever its
    header says."""
    data = epoch_member_bytes(archive, name)
    return data if isinstance(data, str) else read_epoch_scores(data, column, id_column)


def epoch_member_bytes(archive, name):
    """The bytes of one member of the archive, found by its exact name, or the reason it is not read. At most
    EPOCH_MAX_MEMBER bytes of it are read, whatever its header says."""
    info = archive.NameToInfo.get(name)
    if info is None or info.is_dir():
        return "absent from the archive"
    if info.file_size > EPOCH_MAX_MEMBER:
        return "larger than %d bytes" % EPOCH_MAX_MEMBER
    try:
        with archive.open(info) as member:
            data = member.read(EPOCH_MAX_MEMBER + 1)
    except Exception as error:
        return "unreadable (%s)" % error.__class__.__name__
    if len(data) > EPOCH_MAX_MEMBER:
        return "larger than %d bytes" % EPOCH_MAX_MEMBER
    return data


def read_epoch_archive(raw):
    """(files, skipped, eci) from the bytes of the archive: {key: {"scores", "rows", "bad"}} for each of
    the five benchmark members that gave a usable row, {key: reason} for each member that did not
    (the capabilities index under EPOCH_ECI_KEY), and {display name: index} of the capabilities index,
    empty when its member is not read. Raises FetchError when the bytes are no archive. Nothing is
    extracted."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(raw))
    except (zipfile.BadZipFile, ValueError, OSError):
        raise FetchError("the answer is not a zip archive") from None
    files, skipped, eci = {}, {}, {}
    with archive:
        for key, _, column in EPOCH_FILES:
            found = read_epoch_member(archive, epoch_member_name(key), column)
            if isinstance(found, str):
                skipped[key] = found
            else:
                files[key] = {"scores": found[0], "rows": found[1], "bad": found[2]}
        found = read_epoch_member(archive, EPOCH_ECI_MEMBER, EPOCH_ECI_COLUMN, EPOCH_ECI_ID_COLUMN)
        if isinstance(found, str):
            skipped[EPOCH_ECI_KEY] = found
        else:
            eci = found[0]
    return files, skipped, eci


# The capabilities index also says who made each model and when: the ladder of reference models
# ("docs/ladder.html") shows the models of the creators of REFERENCE_CREATORS that the gateway does not route,
# and reads those two columns of the same member for them.
EPOCH_ECI_CREATOR_COLUMN = "Organization"
EPOCH_ECI_DATE_COLUMN = "date"


def read_epoch_reference(raw):
    """{display name: {"creator", "epoch_eci", "release"}} of the models of the capabilities index that a creator of
    REFERENCE_CREATORS made, from the bytes of the archive, or None when the member cannot be read as that table. A row
    whose name is not one the ladder can show, or whose creator is not one creator of the table, is left out: the answer
    is untrusted text, and what is kept of it is a name of plain characters, a creator of the table and a day."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(raw))
        with archive:
            data = epoch_member_bytes(archive, EPOCH_ECI_MEMBER)
        if isinstance(data, str):
            return None
        reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig", errors="replace")))
        wanted = (EPOCH_ECI_ID_COLUMN, EPOCH_ECI_COLUMN, EPOCH_ECI_CREATOR_COLUMN, EPOCH_ECI_DATE_COLUMN)
        if any(column not in (reader.fieldnames or ()) for column in wanted):
            return None
        found, twins = {}, set()
        for count, row in enumerate(reader):
            if count >= EPOCH_MAX_ROWS:
                break
            name = row.get(EPOCH_ECI_ID_COLUMN)
            creator = reference_creator(row.get(EPOCH_ECI_CREATOR_COLUMN))
            try:
                eci = figure(float(row.get(EPOCH_ECI_COLUMN) or ""))
            except ValueError:
                eci = None
            if not isinstance(name, str) or creator is None or eci is None or not REFERENCE_NAME.fullmatch(name.strip()):
                continue
            name = name.strip()
            if name in found:
                twins.add(name)
            found[name] = {"creator": creator, "epoch_eci": eci, "release": reference_day(row.get(EPOCH_ECI_DATE_COLUMN))}
    except (zipfile.BadZipFile, ValueError, OSError, csv.Error):
        return None
    return {name: record for name, record in found.items() if name not in twins}


def read_epoch(opener, today):
    """The state of Epoch AI's archive: {"status": "read" | "error", "date", ...}. "read" holds the
    benchmark files that gave scores, the capabilities index ("eci", empty when its member is not
    read) and, for the members that did not, why not; "error" says why nothing was read, and is never
    more than the kind of failure. It raises nothing and changes nothing else of the run: code
    positions that are not read leave the intelligence index standing in for them."""
    try:
        raw = fetch_raw(opener, EPOCH_URL, {"User-Agent": USER_AGENT, "Accept": "application/zip"},
                        EPOCH_MAX_ARCHIVE)
        if len(raw) > EPOCH_MAX_ARCHIVE:
            raise FetchError("the archive is larger than %d bytes" % EPOCH_MAX_ARCHIVE)
        files, skipped, eci = read_epoch_archive(raw)
        if not files and not eci:
            raise FetchError("no benchmark file of the archive holds a usable row")
    except FetchError as error:
        return {"status": "error", "date": today, "error": safe_text(error, 120)}
    except Exception as error:
        return {"status": "error", "date": today, "error": "failed: %s" % error.__class__.__name__}
    return {"status": "read", "date": today, "files": files, "skipped": skipped, "eci": eci,
            "reference": read_epoch_reference(raw)}

# ------------------------------------------------------------------------------------------------
# LMArena's text leaderboard and Artificial Analysis's speech figures, read like the other sources: untrusted data
# ------------------------------------------------------------------------------------------------

LMARENA_URL = "https://datasets-server.huggingface.co/filter"
LMARENA_DATASET = "lmarena-ai/leaderboard-dataset"
LMARENA_SITE = "https://lmarena.ai/"
LMARENA_ATTRIBUTION = "LMArena, jeu de données lmarena-ai/leaderboard-dataset, CC BY 4.0"
LMARENA_LENGTH = 100
LMARENA_MAX_PAGES = 20
LMARENA_MAX_NAME = 80
SPEECH_URLS = {"stt": "https://artificialanalysis.ai/api/v2/media/speech-to-text/models/free",
               "tts": "https://artificialanalysis.ai/api/v2/media/text-to-speech/models/free",
               "image": "https://artificialanalysis.ai/api/v2/media/text-to-image/models/free",
               "image_edit": "https://artificialanalysis.ai/api/v2/media/image-editing/models/free"}
# The figure each speech kind is ranked on, the key of the answer that holds it and the key of the figures file.
SPEECH_FIGURES = {"stt": ("aa_wer_index", "aa_wer_index"), "tts": ("elo", "aa_elo"), "image": ("elo", "aa_image_elo"),
                 "image_edit": ("elo", "aa_image_elo")}
# What a figure of the answer is multiplied by before it is kept. Artificial Analysis gives the word error rate as a fraction
# of the words (0.045 for 4.5 %), and the figures file keeps two decimals: a fraction so kept would read 1.73 % and 1.95 % as
# the same 0.02, and the documents write it as a percentage.
SPEECH_SCALES = {"stt": 100}
# The second leaderboard of each image router, LMArena's text-to-image and image-edit ones, in the dataset of the text leaderboard.
LMARENA_IMAGE_CONFIGS = {"image": "text_to_image", "image_edit": "image_edit"}
LMARENA_IMAGE_KEYS = {"image": "image_models", "image_edit": "image_edit_models"}
SPEECH_KINDS = tuple(SPEECH_FIGURES)


def arena_level(name):
    """(the name without its level, the level or None): "Gemini 3.7 Flash (High)" carries "high", and a name whose
    parenthesis is anything but a level Artificial Analysis names (a variant, a date) keeps it and has none, which is
    the provider's default level."""
    found = LEVEL_SUFFIX.match(name)
    if found and found.group("level").strip().lower() in LEVEL_ORDER:
        return found.group("base").strip(), found.group("level").strip().lower()
    return name.strip(), None


def read_arena_rows(payload):
    """([models], the total the answer says it holds) of one page of the dataset server: "rows" of {"row": {...}} and
    "num_rows_total". Anything of another shape is refused, a row without a name or a rating is left out, and what is shown
    of a name is cut to plain words, since the answer is untrusted text."""
    rows = payload.get("rows") if isinstance(payload, dict) else None
    total = payload.get("num_rows_total") if isinstance(payload, dict) else None
    if not isinstance(rows, list) or isinstance(total, bool) or not isinstance(total, int) or total < 0:
        raise FetchError('the answer holds no "rows" list and no "num_rows_total"')
    models = []
    for item in rows:
        row = item.get("row") if isinstance(item, dict) else None
        if not isinstance(row, dict) or not isinstance(row.get("model_name"), str):
            continue
        rating = figure(row.get("rating"))
        if rating is None:
            continue
        name = safe_text(row["model_name"], LMARENA_MAX_NAME)
        base, level = arena_level(name)
        key = squash(base)
        models.append({"name": name, "base": base, "level": level, "rating": round(rating, 2),
                       "keys": {key} if len(key) >= RANKING_MIN_KEY else set(),
                       "organization": safe_text(row.get("organization") or "", 40)})
    return models, total


def read_arena(opener, today):
    """The state of LMArena's text leaderboard, category "overall": {"status": "read" | "error", "date", "models"}. It needs
    no key and reads no page: the dataset server's JSON, a hundred rows at a time until the total it announces. It raises
    nothing, keeps nothing of a read that failed, and never says more of a failure than its kind."""
    state = {"status": "read", "date": today, "models": [], **{key: [] for key in LMARENA_IMAGE_KEYS.values()}}
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}

    def read_config(config):
        found, offset = [], 0
        for _ in range(LMARENA_MAX_PAGES):
            query = urllib.parse.urlencode({"dataset": LMARENA_DATASET, "config": config, "split": "latest",
                                            "where": "\"category\"='overall'", "offset": offset, "length": LMARENA_LENGTH})
            models, total = read_arena_rows(fetch_json(opener, "%s?%s" % (LMARENA_URL, query), headers))
            found += models
            offset += LMARENA_LENGTH
            if offset >= total:
                break
        else:
            raise FetchError("the leaderboard still has rows after %d pages" % LMARENA_MAX_PAGES)
        if not found:
            raise FetchError("the leaderboard holds no usable row")
        return found
    try:
        state["models"] = read_config("text")
    except FetchError as error:
        return {"status": "error", "date": today, "models": [], **{key: [] for key in LMARENA_IMAGE_KEYS.values()},
                "error": safe_text(error, 120)}
    except Exception as error:
        return {"status": "error", "date": today, "models": [], **{key: [] for key in LMARENA_IMAGE_KEYS.values()},
                "error": "failed: %s" % error.__class__.__name__}
    # An image leaderboard is a second source of one router: a failure to read it leaves the text one and the other image one read.
    for kind, config in LMARENA_IMAGE_CONFIGS.items():
        try:
            state[LMARENA_IMAGE_KEYS[kind]] = read_config(config)
        except Exception:
            state[LMARENA_IMAGE_KEYS[kind]] = []
    return state


def read_speech_models(payload, kind):
    """{"id", "name", "value"} for each model of one page of a speech endpoint with the figure that ranks the kind, at the
    top of the object or among its "evaluations", a word error rate as a percentage; a model with no such figure is left out."""
    items = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(items, list):
        raise FetchError('the answer holds no "data" list')
    answer_key, _ = SPEECH_FIGURES[kind]
    models = []
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            continue
        evaluations = item.get("evaluations") if isinstance(item.get("evaluations"), dict) else {}
        value = figure(item.get(answer_key) if item.get(answer_key) is not None else evaluations.get(answer_key))
        if value is not None and kind in SPEECH_SCALES:
            value = round(value * SPEECH_SCALES[kind], 4)
        slug = item.get("slug") if isinstance(item.get("slug"), str) else ""
        if value is not None:
            models.append({"slug": slug.lower() if SAFE_ID.fullmatch(slug) else "", "name": safe_text(item["name"], 80), "value": value})
    return models


def read_speech(opener, environment, today):
    """The state of Artificial Analysis's speech figures, one free endpoint a kind, read with the key of the ranking:
    {"status": "no key" | "read" | "error", "date", "stt": [...], "tts": [...]}."""
    state = {"status": "read", "date": today, **{kind: [] for kind in SPEECH_KINDS}}
    key = (environment.get(RANKING_KEY) or "").strip()
    if not key:
        state["status"] = "no key"
        return state
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json", "x-api-key": key}
    try:
        for kind, url in SPEECH_URLS.items():
            for number in range(1, MAX_PAGES + 1):
                payload = fetch_json(opener, "%s?page=%d" % (url, number), headers)
                state[kind] += read_speech_models(payload, kind)
                if not has_more_pages(payload):
                    break
            else:
                raise FetchError("a speech source still has pages after %d" % MAX_PAGES)
    except FetchError as error:
        return {"status": "error", "date": today, **{kind: [] for kind in SPEECH_KINDS}, "error": shown_error(error, environment)}
    return state


# The answers Artificial Analysis gave earlier the same day, read again rather than asked anew. Its free key allows
# a hundred requests a day, a run asks it a page of each of its sources, and a day holds the three attempts and every
# run the rebuilding starts: a few runs used to spend the day's requests. The file comes from an earlier run of this
# workflow's own "read" job, and is data like an answer: what it holds is checked, then read by the same readers.
DAY_ANSWERS_MAX = 16 * 1024 * 1024


def day_answer_source(url):
    """"ranking" or the speech kind whose pages "url" asks for, or None for any other address."""
    for source, base in [("ranking", RANKING_URL)] + list(SPEECH_URLS.items()):
        match = re.fullmatch(re.escape(base) + r"\?page=([1-9][0-9]*)", url)
        if match and int(match.group(1)) <= MAX_PAGES:
            return source
    return None


class DayAnswers:
    """The answers of Artificial Analysis kept in "path" for the day "today" (UTC). "opener()" wraps an opener so
    that an address of that source is answered from the file when it holds it, and asked otherwise; "save()" writes
    back the answers of every source this run read whole, or removes the file when there is none, so that what it
    passes on is never a part of a source."""

    def __init__(self, path, today):
        self.path = Path(path)
        self.today = today
        self.kept = {}
        self.used = {}
        self.served = 0
        self.asked = 0
        self.ignored = self.load()

    def load(self):
        """Why the file is not read, or None when it is, or when there is none."""
        try:
            if not self.path.is_file():
                return None
            if self.path.stat().st_size > DAY_ANSWERS_MAX:
                return "larger than %d bytes" % DAY_ANSWERS_MAX
            document = json.loads(self.path.read_bytes().decode("utf-8"))
        except (OSError, UnicodeDecodeError, ValueError, RecursionError) as error:
            return "unreadable (%s)" % error.__class__.__name__
        if not isinstance(document, dict) or set(document) != {"date", "answers"} \
                or not isinstance(document["answers"], dict):
            return "not a mapping of a date and answers"
        if document["date"] != self.today:
            return "of another day"
        answers = document["answers"]
        if len(answers) > (1 + len(SPEECH_URLS)) * MAX_PAGES:
            return "too many answers"
        for url, body in answers.items():
            if day_answer_source(url) is None:
                return "an address that is not one of the source's pages"
            if not isinstance(body, str):
                return "an answer that is not text"
        self.kept = {url: body.encode("utf-8") for url, body in answers.items()}
        return None

    def opener(self, opener):
        def answered(url, headers, *limit):
            if day_answer_source(url) is None:
                return opener(url, headers, *limit)
            if url in self.kept:
                self.served += 1
                body = self.kept[url]
            else:
                self.asked += 1
                body = opener(url, headers, *limit)
            self.used[url] = body
            return body
        return answered

    def save(self, result):
        """Keep, for the day's next runs, the pages of each source this run read whole, the ones it did not ask as
        they were kept, and nothing of a source it failed to read."""
        states = {"ranking": (result.get("rankings") or {}).get("status")}
        for kind in SPEECH_URLS:
            states[kind] = (result.get("speech") or {}).get("status")
        answers = {}
        for source, state in states.items():
            if state == "read":
                pages = {url: body for url, body in self.used.items() if day_answer_source(url) == source}
            elif state is None:
                pages = {url: body for url, body in self.kept.items() if day_answer_source(url) == source}
            else:
                continue
            try:
                answers.update({url: body.decode("utf-8") for url, body in pages.items()})
            except (AttributeError, UnicodeDecodeError):
                continue
        try:
            if not answers:
                self.path.unlink(missing_ok=True)
                return
            self.path.parent.mkdir(parents=True, exist_ok=True)
            written = self.path.with_name(self.path.name + ".part")
            written.write_text(json.dumps({"date": self.today, "answers": answers}, ensure_ascii=False), encoding="utf-8")
            os.replace(written, self.path)
        except OSError as error:
            print("Artificial Analysis: the answers of the day could not be kept (%s)." % error.__class__.__name__)

    def report(self):
        """One line for the log: what the file gave, or why it gave nothing."""
        if self.ignored:
            return ("Artificial Analysis: the answers kept earlier today are not used, the file being %s; %d page(s) "
                    "asked." % (self.ignored, self.asked))
        return "Artificial Analysis: %d page(s) read again from earlier today, %d asked." % (self.served, self.asked)


def arena_model(arena, display):
    """The one model of the leaderboard that is named "display" (squashed, level included), or None: no model of that
    name, or two that spell alike, is no model."""
    if not isinstance(arena, dict) or arena.get("status") != "read" or not isinstance(display, str):
        return None
    key = squash(display)
    found = [model for model in arena["models"] if squash(model["name"]) == key]
    return found[0] if len(found) == 1 else None


def arena_rating(arena, display):
    """The rating of arena_model, or None."""
    model = arena_model(arena, display)
    return model["rating"] if model else None


def creator_text(value):
    """A source's name of a creator as the file writes it, or None when it is not plain characters."""
    text = " ".join(value.split()) if isinstance(value, str) else ""
    return text if REFERENCE_NAME.fullmatch(text) else None


def arena_image_rating(arena, display, kind="image"):
    """The rating of the one model of LMArena's text-to-image leaderboard (kind "image") or image-edit one (kind "image_edit")
    named "display" (squashed), or None."""
    if not isinstance(arena, dict) or arena.get("status") != "read" or not isinstance(display, str):
        return None
    key = squash(display)
    found = [model for model in arena.get(LMARENA_IMAGE_KEYS[kind]) or [] if squash(model["name"]) == key]
    return found[0]["rating"] if len(found) == 1 else None


def speech_value(speech, kind, identifier):
    """The figure of the one model of the speech endpoint of "kind" whose slug is "identifier", or whose name squashed is
    the identifier squashed; None for none or for two."""
    if not isinstance(speech, dict) or speech.get("status") != "read" or kind not in SPEECH_KINDS or not isinstance(identifier, str):
        return None
    key = squash(identifier)
    found = [model for model in speech.get(kind) or [] if model["slug"] == identifier.lower() or squash(model["name"]) == key]
    return found[0]["value"] if len(found) == 1 else None


ARENA_NEAR_MIN = 8
# What the longer of two names adds to the shorter one when it is a version: a number of one or two digits, "v" or not.
NAME_VERSION = re.compile(r"[^a-z0-9]*v?(?P<version>(?P<number>[0-9]+)(?:\.[0-9]+|-[0-9]{1,2}(?![0-9a-z]))*)(?P<unit>[a-z]*)")
# A month and a day, or a month and a year: the date of a build, which is no version of the model.
NAME_DATE = re.compile(r"[^a-z0-9]*(?:0[1-9]|1[0-2])[^a-z0-9](?:[0-9]{4}|[0-9]{2})(?![0-9])")
NAME_SIZE_UNITS = ("b", "m", "k", "t", "x", "bit")
FIRST_VERSIONS = ("1", "1.0")  # what a name with no version may well be


def added_version(longer, length):
    """The version number the name "longer" adds right after its first "length" letters and digits, or None: "6" for
    "claude-opus-5-6" after "Claude Opus 5", "1.5" for "muse-glimmer-1-5" after "Muse Glimmer". A size ("27b"), a date
    ("05-20", "20260414") and the number of a build ("001") are no version."""
    text, passed, at = str(longer).lower(), 0, 0
    while at < len(text) and passed < length:
        passed += len(squash(text[at]))
        at += 1
    added = NAME_VERSION.match(text, at)
    if (added is None or len(added.group("number")) > 2 or added.group("number").startswith("0")
            or added.group("unit") in NAME_SIZE_UNITS or NAME_DATE.match(text, at)):
        return None
    return added.group("version").replace("-", ".")


def near_names(identifier, name):
    """Whether an id and the name a source gives a model are near enough to ask a person: one starts like the other, and they are
    not two versions of one line, which nobody has to be asked about. They are when the shorter one ends with a number the
    longer one carries on ("Claude Opus 5" and "claude-opus-5-6"), or when the id states a version, its first apart, and the source
    none ("muse-glimmer-1-5" and "Muse Glimmer"). An id with no version stays near a versioned name: it may be an alias of it."""
    key, spelt = squash(identifier), squash(name)
    if min(len(key), len(spelt)) < ARENA_NEAR_MIN or not (key.startswith(spelt) or spelt.startswith(key)):
        return False
    shorter, longer = (spelt, identifier) if len(key) > len(spelt) else (key, name)
    version = added_version(longer, len(shorter))
    if version is None:
        return True
    return not shorter[-1].isdigit() and (longer is name or version in FIRST_VERSIONS)


def match_arena(identifier, level, models):
    """({"certain": the model or None, "doubtful": [models]}) for an entry whose id's last segment, less ":free", is "identifier"
    and whose static level is "level" (None where the template sets none, which is the provider's default). A name that, level
    left out, spells like the id is the match; the level in a display name must be the entry's, and a name with none is the
    provider's default level, so it is certain only for an entry that sets none. Two names that fit, a name that only starts
    like the id or is started by it ("near_names", which another version is not), or a name with no level for an entry that sets
    one, are doubtful and never taken silently."""
    name = re.sub(r":free$", "", str(identifier).rsplit("/", 1)[-1])
    key = squash(name)
    if len(key) < RANKING_MIN_KEY:
        return {"certain": None, "doubtful": []}
    exact, near = [], []
    for model in models:
        if key in model["keys"]:
            exact.append(model)
        elif near_names(name, model["base"]):
            near.append(model)
    fits = [model for model in exact if model["level"] == level]
    other_levels = [model for model in exact if model["level"] != level and model["level"] is not None]
    if len(fits) == 1 and not near:
        return {"certain": fits[0], "doubtful": []}
    nameless = [model for model in exact if model["level"] is None and model not in fits]
    return {"certain": None, "doubtful": [model for model in fits + nameless + near if model not in other_levels]}


# What a "no_record" says when a source could simply not name the model that day, as opposed to saying why no record can
# describe the entry (a router that picks a model per request, a virtual route): only the first kind is looked at again.
LINKABLE_NO_RECORD = re.compile(
    r"^(?:Artificial Analysis lists no .+ on [0-9]{4}-[0-9]{2}-[0-9]{2}|No Artificial Analysis record was matched to .+ on [0-9]{4}-[0-9]{2}-[0-9]{2}"
    r"|Linked by the daily relinking.*)$")
RELINK_CHAT_ROUTERS = ("pro", "flash", "flash-lite", "code", "code-agent", "fiction", "paid")
RELINK_TOOLS = '{support: "unknown", source: "not read: the entry was linked by the daily relinking, which reads no tool support"}'
RELINK_KEYS = ("lmarena", "eci", "slug")
RELINK_LIMIT = 40  # doubtful candidates a run puts up for a decision: one comment each
LINK_DECISION = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*~(?:lmarena|eci|slug)~[a-z0-9]{1,80}")
SLUG_SINGLE_SOURCE = "the family has a single record with no level; the record was linked by the daily relinking"


def slug_level_source(level):
    """The words a linked record's level is sourced to: the template's static level, or that the family has one record."""
    return SLUG_SINGLE_SOURCE if level == LEVEL_NOT_APPLICABLE else (
        "static reasoning_effort %s in the template; the record was linked by the daily relinking" % level)


def decision_id(entry, key, value):
    """The id a candidate link is decided by, in the marker of its comment: the entry, the kind of link and the candidate's name
    squashed, which is all that the comment's reader has to compare with what the run puts up again."""
    return "%s~%s~%s" % (entry, key, squash(value)[:80])


def match_record(identifier, level, ranking):
    """{"certain": {"slug", "level", "name"} or None, "doubtful": [...]}: the record of Artificial Analysis's ranking whose family spells
    like the id's last segment, at the level the entry is called at. A family with the level the entry sets, or the only record of a
    family that has none, gives the link; a name that only starts like the id, or is started by it ("near_names", which another
    version is not), or two families that spell alike, are doubtful; an entry that sets no level and a family with several give no
    link at all, since a record taken at an unknown level describes nothing. A record with no index is no link either."""
    nothing = {"certain": None, "doubtful": []}
    if not isinstance(ranking, dict) or ranking.get("status") != "read":
        return nothing
    identifier = re.sub(r":free$", "", str(identifier).rsplit("/", 1)[-1])
    key = squash(identifier)
    if len(key) < RANKING_MIN_KEY:
        return nothing
    _, families = ranking_families(ranking["models"])
    exact, near = [], []
    for family in families.values():
        name = family[0]["family"]
        if squash(name) == key:
            exact.append(family)
        elif near_names(identifier, name):
            near.append(family)

    def at_level(family):
        if level in LEVEL_ORDER:
            record = next((each for each in family if each["level"] == level), None)
            used, source = level, True
        elif len(family) == 1 and family[0]["level"] is None:
            record, used = family[0], LEVEL_NOT_APPLICABLE
        else:
            return None
        if record is None or record["intelligence"] is None or not record.get("slug"):
            return None
        return {"slug": record["slug"], "level": used, "name": safe_text(record["family"], 80)}

    found = [at_level(family) for family in exact]
    if len(exact) == 1 and found[0] is not None and not near:
        return {"certain": found[0], "doubtful": []}
    return {"certain": None, "doubtful": [each for each in found + [at_level(family) for family in near] if each is not None]}


def rejected(mapping, key, value):
    """Whether a person said that "value" is not the model the mapping's entry is, by a thumbs down: the row holds the line."""
    return isinstance(mapping, dict) and ("not_%s_%s" % (key, squash(value)[:80])) in mapping


def relink_plan(template, contracts, figures, epoch, arena, speech, ranking=None, decisions=None):
    """What the daily relinking finds for the entries that have no figure, in every router: {"certain", "doubtful", "decided"}.
    A link is {"entry", "key" ("lmarena", "eci", "slug" or "speech"), "value" (the display name, the id or the slug), "note"}, with
    its "level" and "level_source" for a slug and its "kind" for speech; a doubtful candidate is the same with its "id", the
    one comment is reacted to by. "decisions" is what a person decided by a reaction ({"link/<id>": {"action", ...}}): a thumbs up
    makes the candidate a link, and a thumbs down a "rejected" line, so that it is not put up again; "decided" holds those candidates
    in the shape of a doubtful one, since their comment stays until main has what the reaction decided. The entries it looks at: those of
    a router's cascade whose mapping has no such link yet (a capabilities index link only for one that no index of "figures", the
    figures file, places; a record only for one that has none), never an entry whose "no_record" says why no record can describe it.
    The matches are the ones that exist ("match_arena" for LMArena, "match_record" for Artificial Analysis, "epoch_figure" for the
    capabilities index, one name for a speech model); a match that is not certain is put up for a decision, never taken silently."""
    plan = {"certain": [], "doubtful": [], "decided": []}
    if not isinstance(contracts, dict) or template is None:
        return plan
    decisions = decisions if isinstance(decisions, dict) else {}
    mappings = contracts.get("models") if isinstance(contracts.get("models"), dict) else {}
    held = figures.get("entries") if isinstance(figures, dict) and isinstance(figures.get("entries"), dict) else {}
    speech_links = contracts.get("speech") if isinstance(contracts.get("speech"), dict) else {}
    lists = router_orders(template["document"])
    entries = {entry["name"]: entry for entry in template["active"] if isinstance(entry["name"], str)}
    chat = {name for router in RELINK_CHAT_ROUTERS for name in lists.get((CONTRACT_FALLBACKS, router), ())}
    voices = {kind: set(lists.get((CONTRACT_FALLBACKS, kind), ())) for kind in SPEECH_KINDS}

    def put(entry, link, candidate):
        """A candidate: a link when a person gave it a thumbs up, a rejection with a thumbs down, else something to decide."""
        decided = decisions.get("link/%s" % decision_id(entry, link["key"], candidate["match"]))
        if decided and decided.get("action") in ("keep", "drop"):
            plan["decided"].append(dict(link, id=decision_id(entry, link["key"], candidate["match"]), name=candidate["match"]))
        if decided and decided.get("action") == "keep":
            plan["certain"].append(dict(link, note="%s ; 👍 de %s le %s" % (link["note"], decided.get("by"), decided.get("on"))))
        elif decided and decided.get("action") == "drop":
            plan["certain"].append({"entry": entry, "key": "not_%s" % link["key"], "match": candidate["match"],
                                    "value": candidate["match"], "note": "👎 de %s le %s" % (decided.get("by"), decided.get("on"))})
        elif len(plan["doubtful"]) < RELINK_LIMIT:
            plan["doubtful"].append(dict(link, id=decision_id(entry, link["key"], candidate["match"]), name=candidate["match"]))

    for name in sorted(entries):
        entry = entries[name]
        attributed = attribute(entry["model"], entry["api_base"])
        identifier = attributed[1] if attributed else None
        mapping = mappings.get(name) if isinstance(mappings.get(name), dict) else None
        if identifier is None:
            continue
        for kind, members in voices.items():
            if name in members and name not in speech_links and isinstance(speech, dict) and speech.get("status") == "read":
                tail = re.sub(r":free$", "", identifier.rsplit("/", 1)[-1])
                found = [model for model in speech.get(kind) or [] if squash(model["name"]) == squash(tail)
                         or (model["slug"] and model["slug"] == tail.lower())]
                if len(found) == 1:
                    plan["certain"].append({"entry": name, "key": "speech", "kind": kind, "value": found[0]["slug"] or found[0]["name"],
                                            "note": found[0]["name"]})
        if name not in chat:
            continue
        no_record = mapping is not None and "no_record" in mapping
        if no_record and not LINKABLE_NO_RECORD.match(str(mapping["no_record"])):
            continue
        level = (entry["item"].get("litellm_params") or {}).get("reasoning_effort") if isinstance(entry["item"], dict) else None
        level = level if level in LEVEL_ORDER else None
        figures_of_entry = held.get(name) if isinstance(held.get(name), dict) else {}
        # An entry no source records yet: the record of Artificial Analysis, at the level the entry is called at, which replaces the
        # "no_record" line that said nothing described it. An entry with no row gets one.
        if (mapping is None or no_record) and "slug" not in (mapping or {}):
            match = match_record(identifier, level, ranking)
            for candidate, certain in [(match["certain"], True)] + [(each, False) for each in match["doubtful"]]:
                if candidate is None or rejected(mapping, "slug", candidate["slug"]):
                    continue
                link = {"entry": name, "key": "slug", "value": candidate["slug"], "level": candidate["level"],
                        "level_source": slug_level_source(candidate["level"]), "note": "enregistrement %s" % candidate["name"],
                        "match": candidate["slug"]}
                if certain:
                    plan["certain"].append(link)
                else:
                    put(name, link, candidate=dict(match=candidate["slug"]))
        if "aa_index" not in figures_of_entry and (mapping is None or "eci" not in mapping) and "epoch_eci" not in figures_of_entry:
            found = epoch_figure(epoch, identifier)
            if found is not None:
                plan["certain"].append({"entry": name, "key": "eci", "value": found["name"], "note": "capabilities index %s" % found["eci"]})
        # An entry the index measures is linked to LMArena all the same: its rating, with its index, is what the line that
        # converts a rating of an entry with no index is fitted on.
        if (mapping is None or "lmarena" not in mapping) and "lmarena_rating" not in figures_of_entry and isinstance(arena, dict) \
                and arena.get("status") == "read":
            match = match_arena(identifier, level, arena["models"])
            if match["certain"] is not None and not rejected(mapping, "lmarena", match["certain"]["name"]):
                plan["certain"].append({"entry": name, "key": "lmarena", "value": match["certain"]["name"],
                                        "note": "rating %s" % match["certain"]["rating"], "match": match["certain"]["name"]})
            for model in match["doubtful"]:
                if not rejected(mapping, "lmarena", model["name"]):
                    put(name, {"entry": name, "key": "lmarena", "value": model["name"], "note": "rating %s" % model["rating"],
                               "match": model["name"]}, candidate=dict(match=model["name"]))
    return plan


def link_line(key, value):
    """The line of a link in a row of "models": a double-quoted string, which is all a display name may be."""
    return '    %s: %s' % (key, json.dumps(value))


def link_lines(link):
    """The lines a link is written as under the header of a row: one line, or for a record its slug, level and where the level comes
    from. A rejection is the line "not_<key>_<the name squashed>"."""
    if link["key"] == "slug":
        return [link_line("slug", link["value"]), "    level: %s" % link["level"], link_line("level_source", link["level_source"])]
    if link["key"].startswith("not_"):
        return [link_line("%s_%s" % (link["key"], squash(link["value"])[:80]), link["value"])]
    return [link_line(link["key"], link["value"])]


def apply_links(text, links, day):
    """The text of the contracts with "links" written in: the lines of a link under the header of the row of its entry (a record's
    replacing the "no_record" line that said none described it), or a new row at the end of "models" for an entry that has none (its
    "no_record" says it was linked, the tools "unknown"), and a line of "speech" for a speech link. Nothing else of the file changes,
    comments and order included. A link the file already holds, or that does not fit the file, is left out, and what is written is
    returned with what was."""
    lines = text.split("\n")
    written = []
    for link in links:
        if link["key"] == "speech":
            start = next((index for index, line in enumerate(lines) if line == "speech:"), None)
            if start is None:
                continue
            end = start + 1
            while end < len(lines) and (lines[end].startswith("  ") or not lines[end].strip()):
                end += 1
            while lines[end - 1].strip() == "":
                end -= 1
            if any(line.startswith("  %s:" % link["entry"]) for line in lines[start + 1:end]):
                continue
            lines.insert(end, "  %s: {id: %s, kind: %s}" % (link["entry"], json.dumps(link["value"]), link["kind"]))
            written.append(link)
            continue
        models = next((index for index, line in enumerate(lines) if line == "models:"), None)
        if models is None:
            continue
        header = "  %s:" % link["entry"]
        row = next((index for index in range(models + 1, len(lines)) if lines[index] == header), None)
        if row is None:
            block = [header, '    no_record: "Linked by the daily relinking on %s: no Artificial Analysis record is matched yet"' % day]
            block = [header] + link_lines(link) if link["key"] == "slug" else block + link_lines(link)
            block.append("    tools: " + RELINK_TOOLS)
            end = len(lines)
            while end > models and lines[end - 1].strip() == "":
                end -= 1
            lines[end:end] = block
            written.append(link)
            continue
        end = row + 1
        while end < len(lines) and lines[end].startswith("    "):
            end += 1
        own = lines[row + 1:end]
        wanted = link_lines(link)
        if any(line.split(":", 1)[0] == wanted[0].split(":", 1)[0] for line in own):
            continue
        if link["key"] == "slug":
            at = next((index for index in range(row + 1, end) if lines[index].startswith("    no_record:")), None)
            if at is None or not LINKABLE_NO_RECORD.match(json.loads(lines[at].split(":", 1)[1].strip())):
                continue
            lines[at:at + 1] = wanted
        else:
            lines[row + 1:row + 1] = wanted
        written.append(link)
    return "\n".join(lines), written


def relink_sources_read(result):
    """Whether this run read every source a match is put up from: Epoch AI's capabilities index, LMArena, and Artificial Analysis's
    ranking and speech endpoints, a missing key being a setting of the run and not a failure of it."""
    epoch = result.get("epoch")
    states = (epoch, result.get("arena"), result.get("speech"), result.get("rankings"))
    return (all(isinstance(state, dict) and state.get("status") in ("read", "no key") for state in states)
            and bool(epoch.get("eci")))


def relink_run(text, contracts_file, arguments, result, decisions=None):
    """The daily relinking of this run, or None where it has nothing to read: {"plan", "links", "text", "contracts"}. "text" is
    the router contracts of main with the certain links written in (see apply_links) and "contracts" what it parses to, so that
    the figures, the order and the catalogue of the pull request that carries it are computed from the links it writes; "links" is
    what was written, and "plan" also holds the doubtful matches, which are only reported. A result that would not be a well-formed
    contracts file is dropped whole, and so is a run that read neither LMArena nor the capabilities index nor the speech endpoints.
    "decisions" are the candidates that get a comment, the ones a reaction decided first, so that a vote stays readable until main
    has what it decided, and "relinked" whether every source of a match was read: a comment is deleted only on a run where it was."""
    if contracts_file is None or result["unreadable"]:
        return None
    contracts, problems = load_contracts(contracts_file)
    template, _ = read_template(text)
    if problems or not isinstance(contracts, dict) or template is None:
        return None
    previous = previous_scores(arguments.scores) if arguments.scores else None
    plan = relink_plan(template, contracts, previous, result.get("epoch"), result.get("arena"), result.get("speech"),
                       result.get("rankings"), decisions)
    original = Path(contracts_file).read_bytes().decode("utf-8")
    new_text, written = apply_links(original, plan["certain"], result["date"])
    outcome = {"plan": plan, "links": [], "text": original, "contracts": None,
               "decisions": [{"id": item["id"], "entry": item["entry"], "key": item["key"], "name": safe_text(item["name"], 80)}
                             for item in (plan["decided"] + plan["doubtful"])[:RELINK_LIMIT]],
               "relinked": relink_sources_read(result)}
    if written:
        try:
            reloaded = yaml.load(new_text, Loader=UniqueKeyLoader)
        except yaml.YAMLError:
            return outcome
        if isinstance(reloaded, dict) and not contracts_problems(reloaded, template):
            outcome.update(links=written, text=new_text, contracts=reloaded)
    result["relink"] = {"links": len(outcome["links"]), "doubtful": len(plan["doubtful"])}
    return outcome


def links_lines(relink):
    """The lines, in French, that say what the relinking wrote and what it leaves to a person: a table of the links, each with
    the model it names and what was read of it, and the doubtful matches with the names they could be."""
    out = []
    if relink["links"]:
        out += ["| Entrée | Lien | Nom | Lu |", "| --- | --- | --- | --- |"]
        for link in relink["links"]:
            key = {"lmarena": "classement de LMArena", "eci": "indice de capacités d'Epoch AI", "slug": "enregistrement d'Artificial Analysis",
                   "speech": "modèle de voix d'Artificial Analysis (%s)" % link.get("kind", ""),
                   "not_lmarena": "écarté (n'est pas ce modèle de LMArena)", "not_slug": "écarté (n'est pas cet enregistrement)",
                   "not_eci": "écarté (n'est pas ce modèle d'Epoch AI)"}[link["key"]]
            out.append("| `%s` | %s | %s | %s |" % (link["entry"], key, code_span(safe_text(link["value"], 80)), safe_text(link["note"], 60)))
    if relink["plan"]["doubtful"]:
        out += ["", "Rapprochements douteux, qui ne sont pas écrits : un nom qui ne tombe pas sur une seule entrée, ou à un autre niveau "
                "que celui où l'entrée est appelée. Chacun a son commentaire sur l'issue « Rapprochements douteux à trancher » : 👍 "
                "écrit le lien comme un lien sûr, 👎 écrit que ce n'est pas ce modèle, pour que ce rapprochement ne soit plus proposé.", ""]
        for item in relink["plan"]["doubtful"][:RELINK_LIMIT]:
            out.append("- `%s` : %s (%s)" % (item["entry"], code_span(safe_text(item["name"], 80)), safe_text(item["note"], 60)))
    return out


ARENA_MIN_PAIRS = 6
ARENA_MAX_POINTS = 8


def monotone_points(pairs, limit=ARENA_MAX_POINTS):
    """[(source figure, index)] for a calibration from the pairs of models measured by both: the index never going down as
    the source figure goes up (pool adjacent violators, the fit the code position uses), the blocks thinned to "limit" points. None
    when the pairs are too few or too alike for a line."""
    data = sorted((float(x), float(y)) for x, y in pairs)
    if len(data) < ARENA_MIN_PAIRS:
        return None
    blocks = []
    for x, y in data:
        blocks.append([x, y, 1])
        while len(blocks) > 1 and blocks[-2][1] / blocks[-2][2] > blocks[-1][1] / blocks[-1][2]:
            last = blocks.pop()
            blocks[-1][0] += last[0]
            blocks[-1][1] += last[1]
            blocks[-1][2] += last[2]
    points = []
    for total_x, total_y, count in blocks:
        point = (total_x / count, total_y / count)
        if not points or point[0] > points[-1][0]:
            points.append(point)
    if len(points) > limit:
        step = (len(points) - 1) / (limit - 1)
        points = [points[round(index * step)] for index in range(limit)]
    return points if len(points) >= 2 else None


def arena_estimates(entries, names):
    """({name: estimated intelligence index}, points) for the entries "names" that have an LMArena rating in the figures
    "entries" and no index of Artificial Analysis: the rating converted by the monotone line fitted on the entries that
    have both. ({}, None) when too few entries have both."""
    pairs = [(figures["lmarena_rating"], figures["aa_index"]) for figures in entries.values()
             if isinstance(figures, dict) and figure(figures.get("lmarena_rating")) is not None and figure(figures.get("aa_index")) is not None]
    points = monotone_points(pairs)
    if points is None:
        return {}, None
    found = {}
    for name in names:
        figures = entries.get(name) if isinstance(entries.get(name), dict) else {}
        if figure(figures.get("lmarena_rating")) is not None and figure(figures.get("aa_index")) is None:
            found[name] = eci_to_index(figures["lmarena_rating"], points)
    return found, points



# ------------------------------------------------------------------------------------------------
# Router contracts: what each router is held to, reported and never enforced
# ------------------------------------------------------------------------------------------------

CONTRACTS = ROOT / ".github" / "LiteLLM_router_contracts.yaml"
CONTRACT_STATUSES = ("provisional", "validated")
CONTRACT_CRITERIA = ("intelligence", "code_quality")
# What a provider's free quota counts, which decides the reasoning level its entries of the ladder are called at: a number
# of requests, a number of tokens, or none where LiteLLM sends the provider no level (see "levels" in the contracts).
LEVEL_COUNTERS = ("requests", "tokens", "none")
CONTRACT_STAND_INS = ("intelligence",)
CONTRACT_REQUIRES = ("tools",)
TOOLS_SUPPORT = ("yes", "no", "unknown")
CONTRACT_FALLBACKS = "router_settings.fallbacks"
# The levels Artificial Analysis names in the suffix of a record, from the one that thinks least to
# the one that thinks most: the level the quota rule gives a model is the highest of these that fits.
# "reasoning" stands alone in a family that has no named level, so where it sits does not matter.
LEVEL_ORDER = ("non-reasoning", "minimal", "low", "medium", "reasoning", "high", "xhigh", "max")
LEVEL_UNKNOWN = "unknown"
LEVEL_NOT_APPLICABLE = "n/a"
LEVEL_SUFFIX = re.compile(r"^(?P<base>.*)\((?P<level>[^()]*)\)\s*$")


def seconds_figure(value):
    """A time in seconds, or None: zero or less is no time of a model that answers, and is read as
    not measured, as a speed of zero is."""
    seconds = figure(value)
    return seconds if seconds is not None and seconds > 0 else None


def split_level(name):
    """(family, level) of a record's name: "Gemini 4 Hydrogen (Low)" is ("Gemini 4 Hydrogen", "low").
    A last parenthesis that is no level ("(Sep '25)", "(Low, Default Fallback)") is part of the
    name, and the level is None."""
    match = LEVEL_SUFFIX.match(name)
    if match and match.group("level").strip().lower() in LEVEL_ORDER:
        return match.group("base").strip(), match.group("level").strip().lower()
    return name.strip(), None


def level_rank(level):
    return LEVEL_ORDER.index(level) if level in LEVEL_ORDER else -1


def ranking_families(models):
    """({slug: record}, {family: [records]}) of the ranking's models, a record being the model with
    its "family" and "level". Two records under one slug make it no address, so it is left out."""
    by_slug, twins, families = {}, set(), {}
    for model in models:
        if not model.get("slug"):
            continue
        family, level = split_level(model["name"])
        record = dict(model, family=family, level=level)
        if model["slug"] in by_slug:
            twins.add(model["slug"])
        by_slug[model["slug"]] = record
        families.setdefault(family.lower(), []).append(record)
    return {slug: record for slug, record in by_slug.items() if slug not in twins}, families


def describe_entry(mapping, by_slug, families):
    """What the ranking says of one mapped entry: "state" is "no_record" (the file says no record
    describes it), "stale" (its slug is no longer in the ranking) or "resolved", and then "record" is
    the one whose figures are the entry's, "family" its levels, and "unverified" says why those
    figures cannot be taken for the called level: "unknown" (the level is not known and the family
    has several) or "uncovered" (the ranking has the family at other levels only)."""
    if "no_record" in mapping:
        return {"state": "no_record", "why": mapping["no_record"]}
    record = by_slug.get(mapping["slug"])
    if record is None:
        return {"state": "stale", "slug": mapping["slug"]}
    family = families[record["family"].lower()]
    level = mapping["level"]
    found = {"state": "resolved", "record": record, "family": family, "called": level,
             "unverified": None, "unstated": False}
    if level == LEVEL_UNKNOWN:
        if len(family) > 1:
            found["unverified"] = "unknown"
    elif level in LEVEL_ORDER:
        at_level = next((other for other in family if other["level"] == level), None)
        if at_level is not None:
            found["record"] = at_level
        elif len(family) == 1 and family[0]["level"] is None:
            found["unstated"] = True
        else:
            found["unverified"] = "uncovered"
    return found


def threshold_figure(value):
    """A threshold as the report writes it: one decimal at most, as the figures of the ranking are, since a
    threshold converted from the capabilities index has more digits than anything says."""
    return "%g" % round(value, 1)


def effective_intelligence(found, estimate):
    """(figure, estimated) of an entry on the scale of the intelligence index: the index of the record
    at the level the entry is called at when there is one and the entry is not "unverified", and
    otherwise the "estimate" given (an index converted from the capabilities index) flagged as such,
    or none."""
    if found["state"] == "resolved" and not found["unverified"] and found["record"]["intelligence"] is not None:
        return found["record"]["intelligence"], False
    return (estimate, True) if estimate is not None else (None, False)


def scale_text(value, code):
    """A figure of a threshold's scale as the report writes it: a code position is a percentage."""
    return ("%s %%" if code else "%s") % threshold_figure(value)


def entry_verdict(found, value, estimated, threshold, last_resort, tools, margin=0, code=False, delay=None, limit=None):
    """(kind, text) of one entry against its router's contract: its threshold, and its time limit where it has one.
    "value" is the figure of the member on the scale of the router: its effective intelligence (see
    effective_intelligence) or, on a router ranked on code, its code position, and "estimated" says it is an estimate.
    A member conforms while it is no further than the threshold's "margin" from the threshold, on the side that is
    worse: under it on the index, over it on the code scale, where a smaller position is better. A member of the last
    resort is exempt from the threshold and from the limit; one past the threshold is not removed but goes to the group
    below it ("below_threshold"). "limit" is {"seconds", "next"} of a router with a time limit: a member whose "delay",
    its mean time to the first answer token at the level it is called at, is over it leaves the router for the next one
    ("over_limit"), and one with no delay stays. "tools" is what the entry's provider declares of tool calls, given only
    to a router that requires them: "no" excludes the entry, and "unknown" is said and excludes nothing."""
    if found["state"] == "unmapped":
        return "unmapped", "sans correspondance"
    if tools == "no":
        return "no_tools", "sans appels d'outils"
    note = " ; appels d'outils inconnus" if tools == "unknown" else ""
    if limit is not None and not last_resort and delay is not None and delay > limit["seconds"]:
        return "over_limit", "au-delà de la limite (%s s contre %g s) : passe à `%s`%s" % (
            "%.1f" % delay, limit["seconds"], ROUTER_PUBLIC_NAMES.get(limit["next"], limit["next"]), note)
    if value is None:
        if found["state"] == "no_record":
            return "no_record", "sans enregistrement" + note
        if found["state"] == "stale":
            return "stale", "correspondance périmée" + note
        if found["unverified"]:
            return "unverified", "variante non vérifiée" + note
        if not last_resort:
            return "unrankable", ("inclassable : pas de position de code" if code
                                  else "inclassable : pas d'indice") + note
    if not last_resort and threshold is not None and value is not None and (
            value > threshold + margin if code else value < threshold - margin):
        return "below_threshold", ("sous le seuil (%s%s contre %s%s) : dernier recours" % (
            scale_text(value, code) if code else "%.1f" % value, " estimé" if estimated else "",
            scale_text(threshold, code), ", marge %g" % margin if margin else "")) + note
    if last_resort:
        return "conforming", "conforme (dernier recours)" + note
    return "conforming", ("conforme (estimé)" if estimated else "conforme") + note


def time_ties(rows, margin, quality=lambda row: row["intelligence"]):
    """The members in the order of their quality, those whose quality is less than "margin" points
    under the best of their group being ordered by time instead, the shortest first, the current
    order settling what is left. A group starts at the first member that is "margin" points or more
    under the best of the one before; a member with no time comes last in its group. "quality" is
    the figure of a row, the higher the better: the intelligence index, or the opposite of a code
    position."""
    def by_time(row):
        seconds = row["first_answer"]
        return (seconds is None, seconds or 0, row["position"])

    ordered, group = [], []
    for row in rows:
        if group and quality(group[0]) - quality(row) >= margin:
            ordered += sorted(group, key=by_time)
            group = []
        group.append(row)
    return ordered + sorted(group, key=by_time)


def epoch_position(score, scores):
    """The position of a score in a benchmark file, as a percentage: one more than the number of models of
    the file whose score is strictly greater, over the number of models of the file, so that a smaller
    figure is better and models with the same score share one. "scores" is {model version: best score}
    for every model of the file."""
    return 100 * (1 + sum(1 for other in scores.values() if other > score)) / len(scores)


def code_positions(listed, epoch):
    """{benchmark file: position} of a model given as {benchmark file: [model versions]} (the "epoch" of an
    entry, or the versions a threshold anchor stands for) in the archive read: in each file, the position of
    the best score among the versions listed for it. A file the archive does not hold, or in which none of
    its versions is, gives nothing."""
    found = {}
    for key in EPOCH_KEYS:
        scores = epoch["files"].get(key, {}).get("scores", {})
        best = [scores[version] for version in listed.get(key, ()) if version in scores] \
            if isinstance(listed, dict) else []
        if best:
            found[key] = epoch_position(max(best), scores)
    return found


def median_position(positions):
    """The code position: the median of the positions of a model, which needs EPOCH_MIN_FILES files at
    least, and none below them."""
    return statistics.median(positions.values()) if len(positions) >= EPOCH_MIN_FILES else None


def member_quality(mapping, epoch):
    """The code quality of one entry from the archive read: {"positions": {file: position}, "position":
    the median or None, "why"}. "why" says why there is no code position (none is not a bad one):
    "no_ids" when the entry lists no model version, "no_scores" when none of them is in the archive, and
    "few_files" when they are in too few files."""
    listed = mapping.get("epoch") if isinstance(mapping, dict) else None
    positions = code_positions(listed, epoch)
    position = median_position(positions)
    why = None
    if position is None:
        why = "no_ids" if not isinstance(listed, dict) else "no_scores" if not positions else "few_files"
    return {"positions": positions, "position": position, "why": why}


def router_quality(members, contract, mappings, epoch):
    """The code quality of the members of a router's cascade, or None where the router is not ranked on it
    or the archive was not read: the intelligence index then orders the cascade as a stand-in. A position
    is a property of the member alone, so a router that derives from another is ranked exactly as the
    other one is without being given its cascade."""
    if epoch is None or contract["ranking"]["criterion"] != "code_quality":
        return None
    return {name: member_quality(mappings.get(name), epoch) for name in members}


def code_points(contracts):
    """The points of the conversion of the index into a code position that the contracts declare, as
    [(index, position)] going up, or None when they declare none or it is not well formed."""
    block = contracts.get("code_fallback")
    points = block.get("points") if isinstance(block, dict) else None
    if not isinstance(points, list) or len(points) < 2 or any(
            not isinstance(point, list) or len(point) != 2 or any(figure(item) is None for item in point)
            for point in points):
        return None
    return [(float(index), float(position)) for index, position in points]


def index_to_position(index, points):
    """The code position that an intelligence index estimates, by the line through "points" ([index,
    position] pairs, the index going up and the position never), clamped to the first and the last
    position beyond them: no extrapolation, since the calibration holds no model there. Every figure it
    gives is an estimate."""
    if index <= points[0][0]:
        return points[0][1]
    if index >= points[-1][0]:
        return points[-1][1]
    (low, first), (high, last) = next(pair for pair in zip(points, points[1:]) if pair[0][0] <= index <= pair[1][0])
    return first + (index - low) * (last - first) / (high - low)


def code_figure(quality, intelligence, points):
    """(position, estimated) of a member on the code scale: its measured code position, or else the one
    its effective intelligence estimates by the declared conversion, or none when it has neither."""
    if quality["position"] is not None:
        return quality["position"], False
    if intelligence is not None and points:
        return index_to_position(intelligence, points), True
    return None, False


def contract_order(rows, ranking, limit=None):
    """The order a router's contract would give: the members that conform, then the last resort tier
    in the order it has now (the members the contract declares exempt and those under the threshold). The
    best quality comes first, time breaking a tie between members less than the router's margin apart.
    Code quality is the code position, measured or estimated, the smallest first; without the archive the
    intelligence index orders them all, as a stand-in. A router with a time limit ("limit", its
    "time_limit") puts the members whose delay is measured before those whose delay is not, each group
    in that order. A member that cannot be judged, or that is over the time limit, is not placed."""
    main = [row for row in rows if row["kind"] == "conforming" and not row["last_resort"]]
    tail = [row["name"] for row in rows if row["last_resort"] or row["kind"] == "below_threshold"]
    groups = [main]
    if limit is not None and limit.get("seconds") is not None:
        groups = [[row for row in main if row.get("delay") is not None], [row for row in main if row.get("delay") is None]]
    code = ranking["criterion"] == "code_quality" and any(row.get("quality") for row in rows)
    order = []
    for group in groups:
        if code:
            group = sorted(group, key=lambda row: (row["code_position"], row["position"]))
            order += [row["name"] for row in time_ties(group, ranking["tie_margin_points"], lambda row: -row["code_position"])]
        else:
            group = sorted(group, key=lambda row: (-row["intelligence"], row["position"]))
            order += [row["name"] for row in time_ties(group, ranking["tie_margin_points"])]
    return order + tail


def effective_contract(routers, name):
    """The contract a router is held to: its own, or for a router that derives from another, that
    one's, with what the derived router requires."""
    contract = routers[name]
    if "derives_from" not in contract:
        return contract
    return dict(routers[contract["derives_from"]], derives_from=contract["derives_from"],
                requires=contract["requires"], reason=contract["reason"])


def eci_to_index(eci, points):
    """The capabilities index "eci" on the scale of the intelligence index, by the piecewise linear
    line through "points" ([capabilities index, intelligence index] pairs, going up). Beyond either end
    the slope of the end segment goes on, since the calibration holds no model there and a constant
    would make every model past the end of the points tie; it is clamped at 0, since an index is not
    negative and the lowest segment runs down through it. None when there are fewer than two points.
    Every figure it gives is an estimate, whatever the calibration."""
    if len(points) < 2:
        return None
    first, last = points[0], points[-1]
    if eci <= first[0]:
        low, high = points[0], points[1]
    elif eci >= last[0]:
        low, high = points[-2], points[-1]
    else:
        low, high = next((low, high) for low, high in zip(points, points[1:]) if low[0] <= eci <= high[0])
    return max(0.0, low[1] + (eci - low[0]) * (high[1] - low[1]) / (high[0] - low[0]))


def eci_scale(epoch, contracts):
    """{"eci": {display name: index}, "points": [...]}, what turns a capabilities index into an
    estimated intelligence index, or None when the archive was not read, it holds no capabilities index,
    or the contracts declare no calibration to convert it by."""
    eci = epoch.get("eci") if epoch and epoch.get("status") == "read" else None
    block = contracts.get("fallback_index")
    points = block.get("points") if isinstance(block, dict) else None
    if not eci or not isinstance(points, list) or len(points) < 2 or any(
            not isinstance(point, list) or len(point) != 2 or any(figure(item) is None for item in point)
            for point in points):
        return None
    return {"eci": eci, "points": [(float(low), float(high)) for low, high in points]}


def anchor_scale(anchor):
    """The scale a threshold anchor is on: "code" for an anchor that names the model versions of Epoch AI's
    benchmark files ("code_epoch"), where a smaller position is better, and the intelligence index
    ("index") for any other."""
    return "code" if isinstance(anchor, dict) and "code_epoch" in anchor else "index"


def anchor_threshold(anchor, mappings, by_slug, families, scale=None, archive=None):
    """(value, text) of a threshold anchor: the index of the record of the entry it names, or, with a
    "level", the index of that level of the entry's family; or, for an anchor that names an "epoch"
    model, its capabilities index converted to the scale of the index, and said estimated; or, for an
    anchor that names the model versions of benchmark files ("code_epoch"), their code position in the
    archive "archive", computed as a member's is. (None, why) when the entry has no mapping, its record
    or the level is not in the ranking, or the record has no index, or the model is not in the
    capabilities index read, or it was not read, or the archive has the versions in too few files: a
    threshold that cannot be read judges nothing, and the report says so."""
    if "code_epoch" in anchor:
        text = "%s (Epoch, position de code)" % safe_text(anchor["name"], 60)
        if archive is None:
            return None, "%s : archive d'Epoch AI non lue" % text
        position = median_position(code_positions(anchor["code_epoch"], archive))
        if position is None:
            return None, "%s : trouvé dans moins de %d benchmarks de l'archive" % (text, EPOCH_MIN_FILES)
        return position, text
    if "epoch" in anchor:
        text = "%s (Epoch, estimé)" % safe_text(anchor["epoch"], 60)
        if scale is None:
            return None, "%s : indice de capacités non lu" % text
        eci = scale["eci"].get(anchor["epoch"])
        if eci is None:
            return None, "%s : absent de l'indice de capacités" % text
        return eci_to_index(eci, scale["points"]), text
    entry = safe_text(anchor["entry"], 60)
    mapping = mappings.get(anchor["entry"])
    if not mapping or "slug" not in mapping:
        return None, "%s : aucun enregistrement associé" % entry
    record = by_slug.get(mapping["slug"])
    if record is None:
        return None, "%s : enregistrement introuvable" % entry
    level = anchor.get("level")
    if level:
        record = next((item for item in families[record["family"].lower()] if item["level"] == level), None)
        if record is None:
            return None, "%s : pas de niveau %s" % (entry, safe_text(level, 20))
    if record["intelligence"] is None:
        return None, "%s : pas d'indice" % safe_text(record["name"], 80)
    return record["intelligence"], safe_text(record["name"], 80)


def resolved_contract(contract, mappings, by_slug, families, scale=None, archive=None):
    """The contract with the anchors of its threshold read: the threshold gets a "value" and a "text" (the
    record it is the index of), a "scale" ("index" or "code") and its "candidates" become the numbers of
    the anchors that could be read, "candidate_texts" naming them. A threshold that cannot be read has no
    value (None), and a router that says it has no threshold ("none") has no value, no text and no
    candidate."""
    block = contract["intelligence_threshold"]
    if block.get("none"):
        return dict(contract, intelligence_threshold=dict(block, value=None, text=None, candidates=[], candidate_texts=[]))
    value, text = anchor_threshold(block["anchor"], mappings, by_slug, families, scale, archive)
    read = [anchor_threshold(anchor, mappings, by_slug, families, scale, archive) for anchor in block.get("candidates") or []]
    return dict(contract, intelligence_threshold=dict(
        block, value=value, text=text, scale=anchor_scale(block["anchor"]),
        candidates=[item[0] for item in read if item[0] is not None],
        candidate_texts=[item[1] for item in read if item[0] is not None]))


def threshold_text(block):
    """The threshold of a resolved contract, as the report says it: its figure, the anchor it is read from and
    the margin it tolerates, if it has one."""
    if block.get("none"):
        return "aucun"
    if block["value"] is None:
        return "introuvable (%s), aucun membre n'est jugé sous le seuil" % block["text"]
    return "%s (%s)%s" % (scale_text(block["value"], block["scale"] == "code"), block["text"],
                          ", marge %g" % block["margin"] if block.get("margin") else "")


def router_rows(members, contract, mappings, by_slug, families, threshold=None, quality=None, scale=None, points=None,
                arena=None):
    """One row per member of a cascade against its router's contract, at the threshold given or the
    contract's own. "quality" is the code quality of the members (see router_quality), or None: the
    members are then judged and ordered on the intelligence index, and otherwise on their code position,
    measured or, for a member that has none, estimated from its index by "points" (see code_points) and
    said so. "scale" is what converts a capabilities index (see eci_scale), or None: a member the
    ranking has no index for at the level it is called at is then placed on the estimate its entry's
    "eci" gives. "arena" is {name: estimated index}, what a member that
    neither the ranking nor the capabilities index measures is placed on when LMArena rates it (see
    arena_estimates), the third source in order. "delay" is the member's mean time to the first answer
    token at the level it is called at, which a router's time limit is held to whatever placed its index;
    "first_answer" is that time where the member's figure is measured, which is what breaks a tie."""
    block = contract["intelligence_threshold"]
    threshold = block["value"] if threshold is None else threshold
    limit = contract.get("time_limit") if (contract.get("time_limit") or {}).get("seconds") is not None else None
    code = quality is not None
    rows = []
    for position, name in enumerate(members):
        mapping = mappings.get(name)
        found = describe_entry(mapping, by_slug, families) if mapping else {"state": "unmapped"}
        last_resort = name in contract["last_resort"]["members"]
        tools = mapping["tools"]["support"] if mapping else "unknown"
        eci = scale["eci"].get(mapping.get("eci")) if scale and mapping else None
        estimate = eci_to_index(eci, scale["points"]) if eci is not None else None
        if estimate is None and arena:
            estimate = arena.get(name)
        value, estimated = effective_intelligence(found, estimate)
        place, place_estimated = code_figure(quality[name], value, points) if code else (None, False)
        record = found.get("record")
        delay = record["first_answer"] if found["state"] == "resolved" and not found["unverified"] else None
        kind, text = entry_verdict(found, place if code else value, place_estimated if code else estimated,
                                   threshold, last_resort, tools if "tools" in contract.get("requires", ()) else None,
                                   block.get("margin", 0), code, delay, limit)
        timed = record is not None and not (place_estimated if code else estimated)
        seconds = record["first_answer"] if timed else None
        rows.append({"name": name, "position": position, "found": found, "kind": kind, "verdict": text,
                     "last_resort": last_resort, "tools": tools,
                     "record": record, "quality": quality[name] if code else None,
                     "intelligence": value, "estimated": estimated,
                     "code_position": place, "code_estimated": place_estimated,
                     "first_answer": seconds, "delay": delay})
    return rows


def quota_identity(entry):
    """What a quota is counted on, as far as the template tells: the provider's model id and its base
    address. Two entries with the same identity draw on the same quota of the same account, whatever
    their names and levels; None for an entry that names no model."""
    return (entry["model"], entry["api_base"]) if isinstance(entry.get("model"), str) else None


def time_ladder(routers):
    """The routers the time limits link, from the one with the shortest limit up the "next" of each to the one with
    none: ["flash-lite", "flash", "pro"] here. [] where no router has a limit, or the limits make more than one ladder,
    which "time_limit_problems" refuses."""
    nexts = {router: contract["time_limit"]["next"] for router, contract in routers.items()
             if isinstance(contract, dict) and isinstance(contract.get("time_limit"), dict)
             and figure(contract["time_limit"].get("seconds")) is not None
             and isinstance(contract["time_limit"].get("next"), str)}
    starts = [router for router in nexts if router not in nexts.values()]
    if len(starts) != 1:
        return []
    chain = [starts[0]]
    while chain[-1] in nexts and nexts[chain[-1]] not in chain:
        chain.append(nexts[chain[-1]])
    return chain


def level_counter(entry, levels):
    """What the free quota of an entry's provider counts, "requests", "tokens" or "none", from the "levels" of the
    contracts, or None for a provider no list names (and an entry no catalogue covers)."""
    found = attribute(entry.get("model"), entry.get("api_base")) if isinstance(entry, dict) else None
    if found is None or not isinstance(levels, dict):
        return None
    return next((counter for counter, block in levels.items()
                 if isinstance(block, dict) and found[0] in (block.get("providers") or ())), None)


def ladder_enters(intelligence, delay, contract):
    """Whether a member, or one level of a model, with this index and this mean time to the first answer token meets the
    rules of a router of the ladder: an index no further under the threshold than its margin, where the router has a
    threshold, and a time within the limit, where it has one. No index does not meet a threshold, nor does a threshold
    that could not be read; no measured time is within any limit, since nothing shows it is not."""
    block = contract["intelligence_threshold"]
    if not block.get("none") and (block.get("value") is None or intelligence is None
                                  or intelligence < block["value"] - block.get("margin", 0)):
        return False
    limit = (contract.get("time_limit") or {}).get("seconds")
    return limit is None or delay is None or delay <= limit


def ladder_home(intelligence, delay, ladder):
    """The one router of the ladder ("ladder" being {router: resolved contract}, from the shortest limit up) a member with
    this index and this time belongs in: the HIGHEST whose rules it meets (see ladder_enters), since a router of the ladder
    falls back on the router under it and a member is therefore reached from every router above its own. One that meets
    the rules of none, an index too low for the routers that have a threshold and a time over the limit of the one that
    has none, belongs in the first router up the ladder whose limit its time is within, under that router's threshold:
    the router at the top has no limit, so every member has a home."""
    routers = list(ladder)
    for router in reversed(routers):
        if ladder_enters(intelligence, delay, ladder[router]):
            return router
    for router in routers:
        limit = (ladder[router].get("time_limit") or {}).get("seconds")
        if limit is None or delay is None or delay <= limit:
            return router
    return routers[-1]


def level_climb(levels, step_seconds):
    """The level the report gives among "levels", the records of one model that belong in its home, in order from the
    lowest. The climb starts at the lowest and takes the next level while each index point it adds costs at most
    "step_seconds" of mean time to the first answer token, and stops at the first step that costs more. A step that
    adds no index is never taken, a step that adds index without adding time always is, and a level with no index or
    no time ends the climb at the last level that has both. A lowest level with neither figure, or no price per point
    in the contracts, gives the highest level."""
    current = levels[0]
    if step_seconds is None or current["intelligence"] is None or current["first_answer"] is None:
        return levels[-1]
    for following in levels[1:]:
        if following["intelligence"] is None or following["first_answer"] is None:
            break
        gain = following["intelligence"] - current["intelligence"]
        if gain <= 0:
            break
        cost = following["first_answer"] - current["first_answer"]
        if cost > 0 and cost / gain > step_seconds:
            break
        current = following
    return current


def level_rule(found, counter, router, ladder, step_seconds=None):
    """What the quota rule gives a member of a router of the ladder ("ladder" being {router: resolved contract}, from the
    shortest limit up), as the report writes it. A model has ONE home among the routers of the ladder, at one level: the
    highest router one of its levels belongs in (see ladder_home), and in that router the level that "level_climb"
    reaches among the levels that belong there, going up while one more index point costs at most "step_seconds" of
    waiting, whether its provider counts requests (a level more costs only time) or tokens (it costs quota, but a model
    is never in two of those routers at two levels any more); one LiteLLM sends no level to keeps the level it is called
    at. Only a person changes a level: this is said, and nothing is written."""
    if router not in ladder:
        return "—"
    if counter is None:
        return "aucune règle : fournisseur absent de « levels »"
    if counter == "none":
        return "non transmis au fournisseur"
    if found["state"] != "resolved":
        return "—"
    records = sorted((record for record in found["family"] if record["level"] in LEVEL_ORDER or len(found["family"]) == 1),
                     key=lambda record: level_rank(record["level"]))
    if not records:
        return "—"
    routers = list(ladder)
    homes = [(record, ladder_home(record["intelligence"], record["first_answer"], ladder)) for record in records]
    best = max(routers.index(home) for _, home in homes)
    chosen = level_climb([record for record, home in homes if routers.index(home) == best], step_seconds)
    return "%s (%s%s), dans `%s`" % (
        level_text(chosen), "sans indice" if chosen["intelligence"] is None else "indice %s" % figure_text(chosen["intelligence"]),
        "" if chosen["first_answer"] is None else ", %s s" % figure_text(chosen["first_answer"]),
        ROUTER_PUBLIC_NAMES.get(routers[best], routers[best]))


def threshold_effects(members, contract, mappings, by_slug, families, quality=None, scale=None, points=None,
                  arena=None):
    """What each threshold the contract proposes to compare does to a cascade: who stays in front and who
    goes to the last resort tier. Who is not placed at all does not depend on the threshold."""
    effects = []
    block = contract["intelligence_threshold"]
    compared = list(zip(block.get("candidates") or [], block.get("candidate_texts") or []))
    for threshold, anchor_name in compared or ([(block["value"], block["text"])] if block["value"] is not None else []):
        rows = router_rows(members, contract, mappings, by_slug, families, threshold, quality, scale, points, arena)
        placed = contract_order(rows, contract["ranking"], contract.get("time_limit"))
        tail = [row["name"] for row in rows if row["last_resort"] or row["kind"] == "below_threshold"]
        effects.append({"threshold": threshold, "text": anchor_name, "main": [name for name in placed if name not in tail], "last": tail})
    return effects


def derivation_differences(base, derived, tools):
    """How a derived cascade differs from the one it must be: the cascade it derives from without the
    members whose tool support is refused, in the same order. "tools" is {name: "yes" | "no" |
    "unknown"}. A member whose support is unknown is neither required nor refused, and is listed."""
    kept = [name for name in base if tools.get(name, "unknown") != "no"]
    common = [name for name in derived if name in base]
    return {
        "extra": [name for name in derived if name not in base],
        "refused": [name for name in derived if tools.get(name, "unknown") == "no"],
        "missing": [name for name in base if tools.get(name, "unknown") == "yes" and name not in derived],
        "unordered": common != [name for name in kept if name in derived],
        "unknown": [name for name in base if tools.get(name, "unknown") == "unknown"],
    }


def epoch_state(epoch):
    """What the report says of the archive of Epoch AI: {"status": "read" | "error" | "unread", ...}.
    "unread" is a run that did not try, and "error" one that failed, with the kind of failure."""
    if not epoch:
        return {"status": "unread"}
    if epoch["status"] != "read":
        return {"status": "error", "date": epoch["date"], "error": epoch["error"]}
    return {"status": "read", "date": epoch["date"], "skipped": dict(epoch["skipped"]),
            "eci": len(epoch.get("eci") or {}),
            "files": {key: dict(rows=data["rows"], bad=data["bad"]) for key, data in epoch["files"].items()}}


def stale_eci_names(contracts, scale):
    """The capabilities index names the contracts keep and the archive read no longer holds, as
    (entry, name), the entry being "" for a name only a threshold anchor holds: information for a person to
    correct, as for a name the template lost. Nothing is stale until the index was read."""
    if scale is None:
        return []
    found = [(name, mapping["eci"]) for name, mapping in contracts["models"].items()
             if isinstance(mapping, dict) and isinstance(mapping.get("eci"), str) and mapping["eci"] not in scale["eci"]]
    anchors = {anchor["epoch"] for _, anchor in contract_anchors(contracts["routers"])
               if isinstance(anchor, dict) and isinstance(anchor.get("epoch"), str)}
    return found + [("", name) for name in sorted(anchors) if name not in scale["eci"]]


def contracts_report(template, ranking, contracts, epoch=None):
    """What the contracts say of the cascades as they stand, from the ranking as it was read, and from
    the archive of Epoch AI where it was read ("epoch", see read_epoch):
    {"status": "computed", "routers": [...], "unmapped": [...], ...}. A pure reading, it changes
    nothing and judges nothing: every violation in it is information."""
    archive = epoch if epoch and epoch["status"] == "read" else None
    lists = router_orders(template["document"])
    names = [entry["name"] for entry in template["active"]
             if isinstance(entry["name"], str) and entry["model"] != COMPLEXITY_ROUTER_MODEL]
    mappings = contracts["models"]
    by_slug, families = ranking_families(ranking["models"])
    tools = {name: mapping["tools"]["support"] for name, mapping in mappings.items()}
    scale, points = eci_scale(archive, contracts), code_points(contracts)
    entries = {entry["name"]: entry for entry in template["active"] if isinstance(entry["name"], str)}
    routers = []
    for router, _ in RANKING_ROUTERS:
        members = lists.get((CONTRACT_FALLBACKS, router))
        if members is None or router not in contracts["routers"]:
            continue
        contract = resolved_contract(effective_contract(contracts["routers"], router), mappings, by_slug, families,
                                     scale, archive)
        base = contract.get("derives_from")
        quality = router_quality(members, contract, mappings, archive)
        rows = router_rows(members, contract, mappings, by_slug, families, quality=quality, scale=scale, points=points)
        routers.append({
            "name": router, "contract": contract, "rows": rows, "current": list(members),
            "proposed": contract_order(rows, contract["ranking"], contract.get("time_limit")),
            "thresholds": threshold_effects(members, contract, mappings, by_slug, families, quality, scale, points),
            "base": base, "quality": quality,
            "differences": derivation_differences(lists.get((CONTRACT_FALLBACKS, base), []), members, tools)
            if base else None})
    judged = {router["name"]: router["contract"] for router in routers}
    ladder = {name: judged[name] for name in time_ladder(contracts["routers"]) if name in judged}
    for router in routers:
        for row in router["rows"]:
            row["level_rule"] = level_rule(row["found"], level_counter(entries.get(row["name"]), contracts.get("levels")),
                                           router["name"], ladder, contracts.get("level_step_seconds"))
    described = {name: describe_entry(mappings[name], by_slug, families) for name in names
                 if name in mappings}
    version, wanted = ranking.get("index_version"), figure(contracts.get("index_version"))
    return {
        "status": "computed", "routers": routers, "date": ranking["date"], "epoch": epoch_state(epoch),
        "unmapped": [name for name in names if name not in mappings],
        "no_record": [name for name in names if described.get(name, {}).get("state") == "no_record"],
        "stale": [(name, found["slug"]) for name, found in described.items() if found["state"] == "stale"],
        "absent": absent_names(contracts, template),
        "eci_stale": stale_eci_names(contracts, scale),
        "uncovered": [(name, found) for name, found in described.items()
                      if found["state"] == "resolved" and found["unverified"] == "uncovered"],
        "provisional": contracts.get("status") != "validated",
        "fallback": contracts.get("fallback_index"), "code_fallback": contracts.get("code_fallback"),
        "version": version, "wanted_version": wanted,
    }


def contract_block_problems(block, where, problems):
    """The block of a value and its reason, or None, adding what is wrong with it to "problems"."""
    if not isinstance(block, dict):
        problems.append('%s is missing or is not a mapping of a value and its "reason"' % where)
        return None
    reason = block.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        problems.append('%s has no "reason": every value says why it is what it is' % where)
    return block


def contracts_problems(contracts, template):
    """The structural problems of a contracts document against the template it is read with: a router
    that does not exist or has no contract, a number that is not a number, a value with no reason, a
    mapping with fields that are wrong. Only the shape is judged, never a figure. A name that is no
    entry of the template any more is no problem, since a deletion leaves it behind: see
    absent_names."""
    problems = []
    if not isinstance(contracts, dict):
        return ["the router contracts file is not a mapping"]
    lists = fallback_lists(template["document"])
    if contracts.get("status") not in CONTRACT_STATUSES:
        problems.append('"status" must be one of %s' % ", ".join(CONTRACT_STATUSES))
    if figure(contracts.get("index_version")) is None:
        problems.append('"index_version" must be a number: the thresholds are on one version of the index')
    routers = contracts.get("routers")
    if not isinstance(routers, dict):
        problems.append('"routers" is missing or is not a mapping')
        routers = {}
    for router in routers:
        if (CONTRACT_FALLBACKS, router) not in lists:
            problems.append('the contract of "%s" is that of no router: the template has no cascade of '
                            "that name" % router)
    for router, _ in RANKING_ROUTERS:
        if router not in routers:
            problems.append('the router "%s" has no contract' % router)
    for router, contract in routers.items():
        where = 'router "%s"' % router
        if not isinstance(contract, dict):
            problems.append("%s is not a mapping" % where)
        elif "derives_from" in contract:
            base = routers.get(contract["derives_from"])
            if not isinstance(base, dict) or "derives_from" in base or contract["derives_from"] == router:
                problems.append('%s derives from "%s", which is no router with a contract of its own'
                                % (where, contract["derives_from"]))
            requires = contract.get("requires")
            if not isinstance(requires, list) or any(item not in CONTRACT_REQUIRES for item in requires):
                problems.append('%s must list what it "requires" among: %s' % (where, ", ".join(CONTRACT_REQUIRES)))
            contract_block_problems(contract, where, problems)
        else:
            full_contract_problems(contract, where, problems)
    time_limit_problems(routers, problems)
    levels_problems(contracts.get("levels"), problems)
    step = contracts.get("level_step_seconds")
    if step is not None and (isinstance(step, bool) or not isinstance(step, (int, float)) or not step > 0):
        problems.append('"level_step_seconds" must be a positive number of seconds')
    mappings = contracts.get("models")
    if not isinstance(mappings, dict):
        problems.append('"models" is missing or is not a mapping')
        mappings = {}
    for name, mapping in mappings.items():
        mapping_problems(name, mapping, problems)
    placement_problems(contracts.get("placements"), routers, lists, problems)
    ranked_by_problems(contracts.get("ranked_by"), routers, lists, problems)
    speech_problems(contracts.get("speech"), mappings, lists, problems)
    for where, anchor in contract_anchors(routers):
        anchor_problems(anchor, where, problems)
        if isinstance(anchor, dict) and isinstance(anchor.get("entry"), str) and anchor["entry"] not in mappings:
            problems.append('%s names "%s", which "models" does not map' % (where, anchor["entry"]))
    inputs = contracts.get("inputs")
    if inputs is not None and not isinstance(inputs, dict):
        problems.append('"inputs" is not a mapping')
    if contracts.get("code_fallback") is not None:
        fallback_problems(contracts["code_fallback"], problems, "code_fallback")
    if contracts.get("fallback_index") is not None:
        fallback_problems(contracts["fallback_index"], problems)
    elif any(isinstance(mapping, dict) and "eci" in mapping for mapping in mappings.values()) or any(
            isinstance(anchor, dict) and "epoch" in anchor for _, anchor in contract_anchors(routers)):
        problems.append('the capabilities index is used ("eci" in a mapping, or an "epoch" anchor) and the file '
                        'declares no "fallback_index" calibration to convert it by')
    return problems


# The figure each router is ranked on and the sources that give it, by priority: the first source that measures a member at the
# level it is called at gives its figure as it is, and the next one is converted to the first one's scale and said estimated.
RANKED_SOURCES_OF = {
    "intelligence": ("artificial_analysis", "epoch_eci", "lmarena"),
    "code_position": ("epoch_code", "estimated_from_index"),
    "aa_wer_index": ("artificial_analysis_speech",),
    "aa_elo": ("artificial_analysis_speech",),
    "aa_image_elo": ("artificial_analysis_image", "lmarena_image", "artificial_analysis_image_edit", "lmarena_image_edit"),
    "none": (),
}
RANKED_BETTER = {"intelligence": "higher", "code_position": "lower", "aa_wer_index": "lower", "aa_elo": "higher", "aa_image_elo": "higher"}
RANKED_CRITERIA = {"intelligence": "intelligence", "code_quality": "code_position"}


def ranked_by_problems(ranked_by, routers, lists, problems):
    """The shape of "ranked_by": for every router that has a cascade, the figure that ranks it ("intelligence", "code_position",
    "aa_wer_index", "aa_elo" or "none") and the sources that give it, by priority, each one of those of that figure, none twice, and
    none at all for "none", with a "reason" in words. A router the contracts rank on a criterion is ranked on the figure that criterion
    reads. Absent altogether, the file states no figure and nothing is judged: the generator refuses it."""
    if ranked_by is None:
        return
    if not isinstance(ranked_by, dict):
        problems.append('"ranked_by" is not a mapping')
        return
    for router in ROUTER_PUBLIC_NAMES:
        if (CONTRACT_FALLBACKS, router) in lists and router not in ranked_by and router not in TWIN_BASES:
            problems.append('"ranked_by" says nothing of the router "%s", which has a cascade' % router)
    for router, block in ranked_by.items():
        where = '"ranked_by" of "%s"' % safe_text(router, 40)
        if router in TWIN_BASES:
            problems.append('%s ranks a private twin, whose cascade is its router\'s "Private-Data" members in its router\'s '
                            'order: rank "%s" instead' % (where, TWIN_BASES[router]))
        elif router not in ROUTER_PUBLIC_NAMES or (CONTRACT_FALLBACKS, router) not in lists:
            problems.append("%s is that of no router: the template has no cascade of that name" % where)
        elif not isinstance(block, dict) or set(block) - {"figure", "sources", "reason"}:
            problems.append('%s is not a mapping of a "figure", its "sources" and a "reason"' % where)
        elif block.get("figure") not in RANKED_SOURCES_OF:
            problems.append('%s has a "figure" that is none of: %s' % (where, ", ".join(RANKED_SOURCES_OF)))
        else:
            sources = block.get("sources")
            allowed = RANKED_SOURCES_OF[block["figure"]]
            if (not isinstance(sources, list) or len(set(map(str, sources))) != len(sources)
                    or any(source not in allowed for source in sources) or (bool(sources) != bool(allowed))):
                problems.append('%s has "sources" that are not, by priority, some of: %s (none for "none")'
                                % (where, ", ".join(allowed) or "no source"))
            if not isinstance(block.get("reason"), str) or not block["reason"].strip():
                problems.append('%s has no "reason", in words' % where)
            criterion = (routers.get(router) or {}).get("ranking", {}).get("criterion") if isinstance(routers.get(router), dict) else None
            if criterion in RANKED_CRITERIA and RANKED_CRITERIA[criterion] != block["figure"]:
                problems.append('%s is ranked on "%s" and its contract ranks on "%s", which reads "%s"' % (
                    where, block["figure"], criterion, RANKED_CRITERIA[criterion]))


def speech_problems(speech, mappings, lists, problems):
    """The shape of "speech", which links an entry of a speech router to the model of Artificial Analysis's speech endpoint it is:
    an "id" (the slug or the name the endpoint gives) and its "kind", "stt" or "tts"."""
    if speech is None:
        return
    if not isinstance(speech, dict):
        problems.append('"speech" is not a mapping')
        return
    for name, link in speech.items():
        where = 'the speech link of "%s"' % safe_text(name, 60)
        if not isinstance(link, dict) or not {"id", "kind"} <= set(link) <= {"id", "kind", "lmarena"} or link["kind"] not in SPEECH_KINDS or not isinstance(
                link["id"], str) or not link["id"].strip() or len(link["id"]) > 120 or (
                "lmarena" in link and (link["kind"] not in LMARENA_IMAGE_CONFIGS or not isinstance(link["lmarena"], str) or not link["lmarena"].strip())):
            problems.append('%s is not a mapping of an "id" and a "kind" among: %s, and for an image a "lmarena" name besides, if any'
                            % (where, ", ".join(SPEECH_KINDS)))


PLACEMENT_KEYS = ("entry", "rank", "after", "last", "reason", "source")
PLACEMENT_PLACES = ("rank", "after", "last")


def placement_problems(placements, routers, lists, problems):
    """The shape of "placements", the places the maintainer gives by hand to members of cascades: under the short id of a
    router that has a cascade, a list of items, each with an "entry", exactly one place ("rank", a whole number from 1;
    "after", another entry; "last", true) and a "reason" and a "source" in words. Whether the places can all be held
    is "generate_cascade_order.py"'s to say, since it needs the cascade. A member of a router with no contract that has
    none goes to the tail of the free members."""
    if placements is None:
        return
    if not isinstance(placements, dict):
        problems.append('"placements" is not a mapping')
        return
    for router, items in placements.items():
        where = 'the placements of "%s"' % safe_text(router, 40)
        if router in TWIN_BASES:
            problems.append('%s place a member of a private twin, whose cascade is its router\'s "Private-Data" members in '
                            'its router\'s order: place it in "%s" instead' % (where, TWIN_BASES[router]))
        elif router not in ROUTER_PUBLIC_NAMES or (CONTRACT_FALLBACKS, router) not in lists:
            problems.append('%s are those of no router: the template has no cascade of that name' % where)
        elif not isinstance(items, list) or not items:
            problems.append("%s are not a list of placements" % where)
        else:
            if router in routers and "derives_from" in routers[router] and any(
                    isinstance(item, dict) and "rank" in item for item in items):
                problems.append('%s place by rank a router that derives from another, whose cascade is the other\'s '
                                "less some members: use after" % where)
            for number, item in enumerate(items, 1):
                if not isinstance(item, dict) or not set(item) <= set(PLACEMENT_KEYS) or not isinstance(item.get("entry"), str):
                    problems.append("%s: item %d is not a mapping of an entry, one place, a reason and a source" % (where, number))
                    continue
                places = [key for key in PLACEMENT_PLACES if key in item]
                if len(places) != 1:
                    problems.append('%s: "%s" has %d places, and it must have exactly one of %s' % (
                        where, safe_text(item["entry"], 60), len(places), ", ".join(PLACEMENT_PLACES)))
                elif "rank" in item and (not isinstance(item["rank"], int) or isinstance(item["rank"], bool) or item["rank"] < 1):
                    problems.append('%s: the rank of "%s" is not a whole number from 1' % (where, safe_text(item["entry"], 60)))
                elif "after" in item and (not isinstance(item["after"], str) or item["after"] == item["entry"]):
                    problems.append('%s: "%s" is placed after something that is not another entry' % (
                        where, safe_text(item["entry"], 60)))
                elif "last" in item and item["last"] is not True:
                    problems.append('%s: "last" of "%s" is not true' % (where, safe_text(item["entry"], 60)))
                for key in ("reason", "source"):
                    if not isinstance(item.get(key), str) or not item[key].strip():
                        problems.append('%s: "%s" has no "%s", in words' % (where, safe_text(item["entry"], 60), key))


def fallback_problems(block, problems, name="fallback_index"):
    """The shape of a declared fallback: "fallback_index", the general intelligence of a member with no
    index, or "code_fallback", the code position of a member that has none. Where it comes from, whether it
    is read, how it was calibrated and how uncertain it is, and the points of the calibration: pairs of
    numbers, the source figure always going up with the index going up for the first and, for the second,
    the position never going up with it."""
    if not isinstance(block, dict):
        problems.append('"%s" is not a mapping' % name)
        return
    for key in ("source", "status", "method", "uncertainty"):
        if not isinstance(block.get(key), str) or not block[key].strip():
            problems.append('"%s" has no "%s", in words' % (name, key))
    points = block.get("points")
    if (not isinstance(points, list) or len(points) < 2
            or any(not isinstance(point, list) or len(point) != 2 or any(figure(item) is None for item in point)
                   for point in points)):
        problems.append('"%s" must list its calibration "points" as pairs of numbers, two at least' % name)
    elif name == "code_fallback":
        if any(later[0] <= earlier[0] or later[1] > earlier[1] for earlier, later in zip(points, points[1:])):
            problems.append('"code_fallback" has calibration "points" whose index does not go up, or whose '
                            "position goes up with it")
    elif any(later[0] <= earlier[0] or later[1] < earlier[1] for earlier, later in zip(points, points[1:])):
        problems.append('"%s" has calibration "points" that do not go up with the source figure' % name)


def anchor_problems(anchor, where, problems):
    """The shape of a threshold anchor: the "entry" it is read from, and optionally the "level" of that
    entry's family to take; or an "epoch" model, named as the capabilities index names it, and then no
    level; or, on the code scale, a "code_epoch": the model versions of the benchmark files that stand for
    the model, with the "name" the report shows. Exactly one of the three is named."""
    if isinstance(anchor, dict) and sum(key in anchor for key in ("entry", "epoch", "code_epoch")) > 1:
        problems.append('%s names more than one of "entry", "epoch" and "code_epoch": exactly one' % where)
    elif isinstance(anchor, dict) and "code_epoch" in anchor:
        versions = anchor["code_epoch"]
        if not isinstance(anchor.get("name"), str) or not anchor["name"].strip():
            problems.append('%s names a "code_epoch" with no "name" to show' % where)
        if "level" in anchor:
            problems.append('%s names a "code_epoch", which has no "level"' % where)
        if (not isinstance(versions, dict) or len(versions) < EPOCH_MIN_FILES or any(
                not isinstance(ids, list) or not ids or any(not isinstance(item, str) or not item.strip()
                                                            for item in ids) for ids in versions.values())):
            problems.append('%s has a "code_epoch" that is not %d benchmark files at least and their model '
                            "versions" % (where, EPOCH_MIN_FILES))
        elif any(key not in EPOCH_KEYS for key in versions):
            problems.append('%s has a "code_epoch" on a benchmark file that is not read: only %s are'
                            % (where, ", ".join(EPOCH_KEYS)))
    elif isinstance(anchor, dict) and "epoch" in anchor:
        if not isinstance(anchor["epoch"], str) or not anchor["epoch"].strip():
            problems.append('%s has an "epoch" that is no model name of the capabilities index' % where)
        elif "level" in anchor:
            problems.append('%s names an "epoch" model, which has no "level"' % where)
    elif not isinstance(anchor, dict) or not isinstance(anchor.get("entry"), str) or not anchor["entry"].strip():
        problems.append('%s must be a mapping that names an "entry", an "epoch" model or a "code_epoch"' % where)
    elif "level" in anchor and anchor["level"] not in LEVEL_ORDER:
        problems.append('%s has a "level" that is none of: %s' % (where, ", ".join(LEVEL_ORDER)))


def contract_anchors(routers):
    """Every anchor of the contracts of "routers" (a mapping), as (where, anchor). A router with no
    threshold ("none") has none."""
    found = []
    for router, contract in routers.items():
        block = contract.get("intelligence_threshold") if isinstance(contract, dict) else None
        if isinstance(block, dict) and not block.get("none"):
            found.append(('router "%s", "intelligence_threshold", "anchor"' % router, block.get("anchor")))
            candidates = block.get("candidates")
            for number, anchor in enumerate(candidates if isinstance(candidates, list) else []):
                found.append(('router "%s", "intelligence_threshold", candidate %d' % (router, number + 1), anchor))
    return found


def time_limit_problems(routers, problems):
    """The ladder the time limits make: the "next" router of a limit is another router with a contract of its own, whose
    limit is none or longer, and following "next" ends on a router with none, so that a member over every limit still has
    a router to go to."""
    for router, contract in routers.items():
        limit = contract.get("time_limit") if isinstance(contract, dict) else None
        if not isinstance(limit, dict) or figure(limit.get("seconds")) is None or not isinstance(limit.get("next"), str):
            continue
        seen, current = {router}, router
        while True:
            following = routers.get(routers[current]["time_limit"]["next"])
            name = routers[current]["time_limit"]["next"]
            above = following.get("time_limit") if isinstance(following, dict) else None
            if (not isinstance(following, dict) or "derives_from" in following or name in seen
                    or not isinstance(above, dict)):
                problems.append('router "%s", "time_limit", names a "next" router that is no router with a contract of its '
                                "own, or a ladder that does not end on a router with no time limit" % router)
                break
            if above.get("none") is True:
                break
            if figure(above.get("seconds")) is None or above["seconds"] < routers[current]["time_limit"]["seconds"] \
                    or not isinstance(above.get("next"), str):
                problems.append('router "%s", "time_limit", names a "next" router whose limit is shorter than its own' % router)
                break
            seen.add(name)
            current = name


def levels_problems(levels, problems):
    """The shape of "levels": what each provider's free quota counts, under "requests", "tokens" or "none", each a list of
    the providers it holds as the drift run names them and a "reason", with no provider in two lists. Absent, no level
    is given by the rule and the report says so."""
    if levels is None:
        return
    if not isinstance(levels, dict) or any(key not in LEVEL_COUNTERS for key in levels):
        problems.append('"levels" must be a mapping whose keys are among: %s' % ", ".join(LEVEL_COUNTERS))
        return
    known = {provider[0] for provider in PROVIDERS}
    seen = set()
    for counter, block in levels.items():
        where = '"levels", "%s",' % counter
        block = contract_block_problems(block, where, problems)
        if block is None:
            continue
        providers = block.get("providers")
        if not isinstance(providers, list) or not providers or any(
                not isinstance(name, str) or name not in known for name in providers):
            problems.append("%s must list its \"providers\" by the names the drift run gives them (%s)"
                            % (where, ", ".join(sorted(known))))
            continue
        twice = sorted(seen & set(providers))
        if twice or len(set(providers)) != len(providers):
            problems.append('%s names a provider another list, or this one, names too: %s'
                            % (where, ", ".join(twice) or "twice in one list"))
        seen |= set(providers)


def full_contract_problems(contract, where, problems):
    block = contract_block_problems(contract.get("time_limit"), '%s, "time_limit",' % where, problems)
    if block is not None:
        if "none" in block:
            if block["none"] is not True or "seconds" in block or "next" in block:
                problems.append('%s, "time_limit", says "none: true" and nothing else, or a number of "seconds" and the "next" '
                                "router a member over them goes to" % where)
        elif figure(block.get("seconds")) is None or block["seconds"] <= 0 or not isinstance(block.get("next"), str):
            problems.append('%s, "time_limit", says "none: true" and nothing else, or a number of "seconds" and the "next" '
                            "router a member over them goes to" % where)
    block = contract_block_problems(contract.get("intelligence_threshold"), '%s, "intelligence_threshold",' % where, problems)
    if block is not None and "none" in block:
        if block["none"] is not True:
            problems.append('%s, "intelligence_threshold", has a "none" that is not true: a router with a threshold says '
                            "no such thing" % where)
        elif "anchor" in block or "candidates" in block:
            problems.append('%s, "intelligence_threshold", says "none" and so names no "anchor" and no "candidates"' % where)
    elif block is not None:
        candidates = block.get("candidates")
        if candidates is not None and not isinstance(candidates, list):
            problems.append('%s, "intelligence_threshold", must list its "candidates" as anchors' % where)
        if "margin" in block and (figure(block["margin"]) is None or block["margin"] < 0):
            problems.append('%s, "intelligence_threshold", has a "margin" that is not a number from 0 up' % where)
        scales = {anchor_scale(anchor) for _, anchor in contract_anchors({"router": contract})}
        wanted = "code" if isinstance(contract.get("ranking"), dict) and contract["ranking"].get("criterion") == "code_quality" else "index"
        if scales and scales != {wanted}:
            problems.append('%s, "intelligence_threshold", must be on one scale, the code scale ("code_epoch" anchors) '
                            'for a router ranked on "code_quality" and the intelligence index for any other'
                            % where)
    if block is not None and block.get("none") is True and "margin" in block:
        problems.append('%s, "intelligence_threshold", says "none" and so has no "margin"' % where)
    block = contract_block_problems(contract.get("ranking"), '%s, "ranking",' % where, problems)
    if block is not None:
        if "shared_quota_with" in block:
            problems.append('%s, "ranking", has a "shared_quota_with", a rule that is gone: a model has one home among the '
                            "routers of the ladder, so no member of one shares its quota with a member of another" % where)
        if block.get("criterion") not in CONTRACT_CRITERIA:
            problems.append('%s, "ranking", must have a "criterion" among: %s'
                            % (where, ", ".join(CONTRACT_CRITERIA)))
        elif figure(block.get("tie_margin_points")) is None or block["tie_margin_points"] < 0:
            problems.append('%s, "ranking", must have a "tie_margin_points" that is a number from 0 up' % where)
        elif block["criterion"] == "code_quality" and (
                block.get("stand_in") not in CONTRACT_STAND_INS
                or any(not isinstance(block.get(key), str) or not block[key].strip()
                       for key in ("source", "source_status"))):
            problems.append('%s, "ranking", on "code_quality" must say its "source", its "source_status" and '
                            'a "stand_in" among: %s' % (where, ", ".join(CONTRACT_STAND_INS)))
    block = contract_block_problems(contract.get("last_resort"), '%s, "last_resort",' % where, problems)
    if block is not None:
        members = block.get("members")
        if not isinstance(members, list):
            problems.append('%s, "last_resort", must list its "members"' % where)
        else:
            if any(not isinstance(name, str) for name in members):
                problems.append('%s, "last_resort", must list its "members" by name' % where)


def mapping_problems(name, mapping, problems):
    where = 'the mapping of "%s"' % name
    if not isinstance(mapping, dict):
        problems.append("%s is not a mapping" % where)
        return
    tools = mapping.get("tools")
    if (not isinstance(tools, dict) or tools.get("support") not in TOOLS_SUPPORT
            or not isinstance(tools.get("source"), str) or not tools["source"].strip()):
        problems.append('%s has no "tools" saying "yes", "no" or "unknown" and its source' % where)
    epoch = mapping.get("epoch", "unknown")
    if epoch != "unknown" and (not isinstance(epoch, dict) or not epoch or any(
            not isinstance(ids, list) or not ids or any(not isinstance(item, str) or not item.strip()
                                                        for item in ids) for ids in epoch.values())):
        problems.append('%s has an "epoch" that is neither "unknown" nor benchmark files and their model ids'
                        % where)
    elif isinstance(epoch, dict) and any(key not in EPOCH_KEYS for key in epoch):
        problems.append('%s has an "epoch" on a benchmark file that is not read: only %s are'
                        % (where, ", ".join(EPOCH_KEYS)))
    if "eci" in mapping and (not isinstance(mapping["eci"], str) or not mapping["eci"].strip()):
        problems.append('%s has an "eci" that is no model name of the capabilities index: a display name, spelt as '
                        "the index has it" % where)
    for key, value in mapping.items():
        if isinstance(key, str) and key.startswith("not_") and (not isinstance(value, str) or not value.strip() or len(value) > LMARENA_MAX_NAME):
            problems.append('%s has a "%s" that is no name: a candidate a person said is not that model' % (where, safe_text(key, 60)))
    if "lmarena" in mapping and (not isinstance(mapping["lmarena"], str) or not mapping["lmarena"].strip()
                                 or len(mapping["lmarena"]) > LMARENA_MAX_NAME):
        problems.append('%s has an "lmarena" that is no model name of the leaderboard: its display name, level included' % where)
    if "no_record" in mapping:
        if "slug" in mapping or not isinstance(mapping["no_record"], str) or not mapping["no_record"].strip():
            problems.append('%s has "no_record" and so says why in it, in words, and names no "slug"' % where)
        return
    slug = mapping.get("slug")
    if not isinstance(slug, str) or not SAFE_ID.fullmatch(slug):
        problems.append('%s has no "slug" spelt like one' % where)
    if mapping.get("level") not in LEVEL_ORDER + (LEVEL_UNKNOWN, LEVEL_NOT_APPLICABLE):
        problems.append('%s has a "level" that is none of: %s' % (
            where, ", ".join(LEVEL_ORDER + (LEVEL_UNKNOWN, LEVEL_NOT_APPLICABLE))))
    source = mapping.get("level_source")
    if not isinstance(source, str) or not source.strip():
        problems.append('%s has no "level_source": the page that gives the level, or "unknown"' % where)


class UniqueKeyLoader(yaml.SafeLoader):
    """A loader that refuses a key written twice in a mapping, which PyYAML would otherwise let the
    second one silently replace."""

    def construct_mapping(self, node, deep=False):
        keys = [self.construct_object(key, deep=deep) for key, _ in node.value]
        for key in keys:
            if keys.count(key) > 1:
                raise yaml.constructor.ConstructorError(None, None, "a key is written twice", node.start_mark)
        return super().construct_mapping(node, deep=deep)


def load_contracts(path):
    """(document, problems): the contracts file parsed, or why it could not be."""
    try:
        return yaml.load(Path(path).read_text(encoding="utf-8"), Loader=UniqueKeyLoader), []
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        return None, ["the router contracts file cannot be read (%s)" % error.__class__.__name__]


def contracts_file_for(arguments):
    """The contracts file this run reads: the one of the repository when the template read is the
    repository's own, none for another template unless one is given, since a contract written for
    one template means nothing against another."""
    if arguments.contracts:
        return Path(arguments.contracts)
    return CONTRACTS if Path(arguments.config).resolve() == CONFIG.resolve() else None


def absent_names(contracts, template):
    """The names the contracts keep that are no active entry of the template any more, as (where,
    name): "models" for a mapping, a router's name for a member of its last resort. A deletion
    leaves them behind, and the plain run must stay green for it, so they are reported as stale and
    never refused."""
    active = {entry["name"] for entry in template["active"] if isinstance(entry["name"], str)}
    found = [("models", name) for name in contracts["models"] if name not in active]
    for router, contract in contracts["routers"].items():
        found += [(router, name) for name in contract.get("last_resort", {}).get("members", [])
                  if name not in active]
    placements = contracts.get("placements") if isinstance(contracts.get("placements"), dict) else {}
    for router, items in placements.items():
        found += [("placements of %s" % router, item["entry"]) for item in items if isinstance(item, dict)
                  and isinstance(item.get("entry"), str) and item["entry"] not in active]
    return found


def repeated_blank_lines(text):
    """The line numbers where a run of two or more blank lines starts. The template reads
    nothing from them, and a deletion or an addition that has to leave one blank line between two
    blocks cannot tell a wanted gap from a doubled one, so CI refuses them rather than a person
    correcting each in review."""
    found, run = [], 0
    for number, line in enumerate(text.splitlines(), 1):
        run = run + 1 if not line.strip() else 0
        if run == 2:
            found.append(number - 1)
    return found


def offline_contract_notices(text, path):
    """One line per stale name of the contracts file at "path" against the template in "text", for
    the plain run to print: an information, never a failure. None while the file has a problem."""
    template, _ = read_template(text)
    if template is None:
        return []
    document, problems = load_contracts(path)
    if problems or contracts_problems(document, template):
        return []
    return ['Router contracts: "%s" (%s) is no entry of the template any more: a stale mapping, its '
            "row is to be removed from %s." % (name, "mapping" if where == "models" else where if where.startswith("placements") else "last resort of %s" % where,
                                              Path(path).name) for where, name in absent_names(document, template)]


def offline_contract_problems(text, path):
    """The structural problems of the contracts file at "path", read against the template in
    "text": what the offline run fails on, and all that it does."""
    template, _ = read_template(text)
    if template is None:
        return []
    document, problems = load_contracts(path)
    return problems or contracts_problems(document, template)


def router_contracts(text, result, path):
    """The contracts' reading of the cascades for the summary, or None where there is nothing to say
    (no path, or the ranking was not read). It never raises and never changes the run: a file that
    is wrong says so in the summary, and so does a computation that failed, by the kind of error."""
    ranking = result.get("rankings")
    if path is None or not ranking or ranking["status"] != "read":
        return None
    try:
        template, _ = read_template(text)
        document, problems = load_contracts(path)
        problems = problems or contracts_problems(document, template)
        if problems:
            return {"status": "invalid", "problems": problems}
        return contracts_report(template, ranking, document, result.get("epoch"))
    except Exception as error:
        return {"status": "error", "kind": error.__class__.__name__}


# ------------------------------------------------------------------------------------------------
# The figures of the catalogue: what this run read of Artificial Analysis and of Epoch AI, per entry
# ------------------------------------------------------------------------------------------------

# "docs/catalog_scores.json" holds the figures that "docs/CATALOG.md" shows for each entry. The CI cannot read the
# sites they come from, so the daily run does, and rewrites the file in each pull request it opens; the check of
# every pull request then holds the file to its shape (below) and the catalogue to the file. The file is data
# and nothing else: the figures are numbers, within bounds that no real figure leaves, and each belongs to an
# entry of the template, so that what a compromised reader could put in it is a wrong figure and nothing else:
# it can reorder the members of a cascade, whose order is computed from it, and never add, remove or change one.
SCORES = ROOT / "docs" / "catalog_scores.json"
SCORE_SOURCES = (
    ("artificial_analysis_read", ("aa_index", "aa_first_answer_seconds")),
    ("epoch_read", ("epoch_eci", "epoch_code_position")),
    ("lmarena_read", ("lmarena_rating",)),
    ("artificial_analysis_speech_read", ("aa_wer_index", "aa_elo", "aa_image_elo")),
)
SCORE_KEYS = tuple(key for _, keys in SCORE_SOURCES for key in keys)
# The widest range each figure can take, a bound and not a judgement: a figure outside it is no figure of its kind.
SCORE_BOUNDS = {"aa_index": (0, 200), "aa_first_answer_seconds": (0, 3600), "epoch_eci": (0, 1000),
                "epoch_code_position": (0, 100), "lmarena_rating": (0, 3000), "aa_wer_index": (0, 100), "aa_elo": (0, 3000), "aa_image_elo": (0, 3000)}
SCORE_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
SCORE_TOP = tuple(read for read, _ in SCORE_SOURCES) + ("entries",)
# The one optional key: the figure of each router's threshold, by router, as the sources gave it that day. It is what the
# order of a cascade is computed against ("generate_cascade_order.py"), the anchors of the thresholds being models the
# template does not route and so having no entry of their own. A router that derives from another has none.
SCORE_THRESHOLDS = "thresholds"
SCORE_THRESHOLD_BOUNDS = (0, 200)
# The other optional key: who made the model of each entry, as the record it is linked to names its creator, which the
# ladder page shows. The sources that give one, in the order one is taken.
SCORE_CREATORS = "creators"
CREATOR_SOURCES = ("artificial_analysis_read", "lmarena_read")


def score_figure(value, key):
    """The figure as the file writes it, or None when it is no figure of this kind: a number, finite, within its
    bounds, to two decimals so that a revised source does not rewrite the file for a digit nobody reads."""
    number = figure(value)
    low, high = SCORE_BOUNDS[key]
    return round(number, 2) if number is not None and low <= number <= high else None


def thresholds_problems(thresholds):
    """Why "thresholds" is not the figures of the thresholds of some routers, as a list: an object of short router ids, each with
    a number within bounds written to two decimals at most."""
    if not isinstance(thresholds, dict) or not thresholds:
        return ["%s is not an object with a figure for at least one router" % SCORE_THRESHOLDS]
    problems = []
    for router, value in thresholds.items():
        number = figure(value)
        if router not in ROUTER_PUBLIC_NAMES or router in TWIN_BASES:
            problems.append("%s: %s is no router with a threshold" % (SCORE_THRESHOLDS, safe_text(router, 40)))
        elif number is None or not SCORE_THRESHOLD_BOUNDS[0] <= number <= SCORE_THRESHOLD_BOUNDS[1]:
            problems.append("%s: the threshold of %s is not a number within %s and %s" % ((SCORE_THRESHOLDS, router) + SCORE_THRESHOLD_BOUNDS))
        elif round(number, 2) != value:
            problems.append("%s: the threshold of %s is not written to two decimals at most" % (SCORE_THRESHOLDS, router))
    return problems


def scores_problems(document, names):
    """Why "document" is not a file of figures for the entries "names", as a list: a list of nothing means the shape
    is the one the generator reads. Every figure is a number, every key one of the four, every entry one of the
    template's, every date a real day or none, and a figure of a source that was never read is refused."""
    if not isinstance(document, dict) or set(document) - {SCORE_THRESHOLDS, SCORE_CREATORS} != set(SCORE_TOP):
        return ["the file is not an object with exactly the keys %s, and %s or %s besides if it holds them"
                % (", ".join(SCORE_TOP), SCORE_THRESHOLDS, SCORE_CREATORS)]
    problems = thresholds_problems(document.get(SCORE_THRESHOLDS)) if SCORE_THRESHOLDS in document else []
    dates = {}
    for read, _ in SCORE_SOURCES:
        value = document[read]
        if value is not None:
            try:
                datetime.date.fromisoformat(value)
            except (TypeError, ValueError):
                value = False
            if value is False or not SCORE_DATE.fullmatch(value):
                problems.append("%s is not a day written YYYY-MM-DD, or null" % read)
                value = None
        dates[read] = value
    entries = document["entries"]
    if not isinstance(entries, dict):
        return problems + ["entries is not an object"]
    for name, figures in entries.items():
        if name not in names:
            problems.append("%s is no entry of the template" % safe_text(name, 60))
        elif not isinstance(figures, dict) or not figures:
            problems.append("%s holds no figure" % name)
        else:
            for key, value in figures.items():
                if key not in SCORE_KEYS:
                    problems.append("%s: %s is no kind of figure" % (name, safe_text(key, 40)))
                elif score_figure(value, key) is None:
                    problems.append("%s: %s is not a number within %s and %s" % ((name, key) + SCORE_BOUNDS[key]))
                elif score_figure(value, key) != value:
                    problems.append("%s: %s is not written to two decimals at most" % (name, key))
                elif dates[next(read for read, keys in SCORE_SOURCES if key in keys)] is None:
                    problems.append("%s: %s comes from a source the file says was never read" % (name, key))
    return problems + creators_problems(document.get(SCORE_CREATORS, {}), names, dates)


def creators_problems(creators, names, dates):
    """Why "creators" is not the creators of entries of the template, each a name of plain characters from a source the
    file says was read, as a list."""
    if not isinstance(creators, dict):
        return ["%s is not an object" % SCORE_CREATORS]
    if creators and all(dates.get(read) is None for read in CREATOR_SOURCES):
        return ["%s comes from sources the file says were never read" % SCORE_CREATORS]
    return ["%s: %s is %s" % (SCORE_CREATORS, safe_text(name, 60), "no entry of the template" if name not in names
                              else "not a name of plain characters")
            for name, value in creators.items() if name not in names or creator_text(value) != value]


def render_scores(document):
    """The file as it is written, and the only way it is: the entries by name, the figures in the order of
    SCORE_KEYS, one space of indentation, a newline at the end. A copy that is not exactly this is refused, so that
    the file has one spelling and no room in it."""
    ordered = {read: document[read] for read, _ in SCORE_SOURCES}
    if SCORE_THRESHOLDS in document:
        ordered[SCORE_THRESHOLDS] = {router: document[SCORE_THRESHOLDS][router] for router in sorted(document[SCORE_THRESHOLDS])}
    ordered["entries"] = {name: {key: document["entries"][name][key] for key in SCORE_KEYS
                                 if key in document["entries"][name]} for name in sorted(document["entries"])}
    if SCORE_CREATORS in document:
        ordered[SCORE_CREATORS] = {name: document[SCORE_CREATORS][name] for name in sorted(document[SCORE_CREATORS])}
    text = json.dumps(ordered, indent=1) + "\n"
    if SCORE_REFERENCE in document:
        text = text[:-len("\n}\n")] + ",\n" + reference_text(ordered_reference(document[SCORE_REFERENCE])) + "\n}\n"
    return text


def reference_text(reference):
    """The section of the reference models as the file writes it: one line per record, so that the first day a source
    is read adds a line a model and a figure that moves changes one line, which keeps a pull request of the drift run
    within what its gate lets a generated file change."""
    sections = []
    for source, records in reference.items():
        rows = ['   %s: %s' % (json.dumps(key), json.dumps(record, separators=(", ", ": "))) for key, record in records.items()]
        sections.append('  %s: %s' % (json.dumps(source), "{\n" + ",\n".join(rows) + "\n  }" if rows else "{}"))
    return ' %s: {\n%s\n }' % (json.dumps(SCORE_REFERENCE), ",\n".join(sections))


def parse_scores(text):
    """(document, problems) of the text of the file: a key written twice and anything but an object are refused."""
    def pairs(items):
        keys = [key for key, _ in items]
        if len(set(keys)) != len(keys):
            raise ValueError("a key is written twice")
        return dict(items)
    try:
        return json.loads(text, object_pairs_hook=pairs), []
    except (ValueError, RecursionError) as error:
        return None, ["the file is not JSON (%s)" % error.__class__.__name__]


def scores_file_problems(text, names):
    """(document, problems) of the text of the figures file against the entries "names": the problems of its shape, or
    that it is not written the one way it is."""
    document, problems = parse_scores(text)
    problems = problems or figures_problems(document, names)
    if not problems and text != render_scores(document):
        problems = ["the file is not written the way the generator writes it (entries by name, one space of "
                    "indentation, a newline at the end)"]
    return document, problems


def read_scores(path, names):
    """(document, problems) of the file at "path" against the entries "names". A file that is absent is a problem, so
    that nothing is checked against figures nobody committed."""
    try:
        text = Path(path).read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        return None, ["the file cannot be read (%s)" % error.__class__.__name__]
    return scores_file_problems(text, names)


def code_position_of(mapping, archive):
    """The measured code position of an entry in the archive read, or None."""
    return member_quality(mapping, archive)["position"]


def catalog_scores(text, contracts, ranking, epoch, previous, today, arena=None, speech=None):
    """The document of the figures for the template "text": what this run read of each source for each entry the
    contracts map, and, for a source this run did not read (no key, an error, none asked), what the file already
    held of it, with its day. An entry that is no entry of the template is left out whichever source says
    something of it, which is how a deletion takes its figures with it. "arena" is the state of LMArena's leaderboard
    and "speech" that of Artificial Analysis's speech endpoints: an entry's rating is the one of the model its mapping's
    "lmarena" names, and its speech figure that of the model the "speech" table of the contracts maps it to. Never raises: a
    source that cannot be turned into figures counts as not read."""
    template, _ = read_template(text)
    names = [entry["name"] for entry in template["active"] if isinstance(entry["name"], str)]
    held = previous.get("entries") if isinstance(previous, dict) and isinstance(previous.get("entries"), dict) else {}
    mappings = contracts.get("models") if isinstance(contracts, dict) and isinstance(contracts.get("models"), dict) else {}
    fresh = {name: {} for name in names}
    read = {}
    # The creators each source read this run gives, by entry; None for a source not read.
    given = {source: None for source in CREATOR_SOURCES}
    for source, keys in SCORE_SOURCES:
        before = previous.get(source) if isinstance(previous, dict) else None
        read[source] = before if isinstance(before, str) else None
        try:
            if source == "artificial_analysis_read" and (ranking or {}).get("status") == "read":
                by_slug, families = ranking_families(ranking["models"])
                given[source] = {}
                for name in names:
                    mapping = mappings.get(name)
                    found = describe_entry(mapping, by_slug, families) if isinstance(mapping, dict) else None
                    if found and found["state"] == "resolved" and not found["unverified"]:
                        record = found["record"]
                        for key, value in (("aa_index", record["intelligence"]),
                                           ("aa_first_answer_seconds", record["first_answer"])):
                            if score_figure(value, key) is not None:
                                fresh[name][key] = score_figure(value, key)
                        if creator_text(record.get("creator")):
                            given[source][name] = creator_text(record["creator"])
                read[source] = today
                continue
            if source == "lmarena_read" and (arena or {}).get("status") == "read":
                given[source] = {}
                for name in names:
                    mapping = mappings.get(name)
                    model = arena_model(arena, mapping.get("lmarena")) if isinstance(mapping, dict) else None
                    if score_figure((model or {}).get("rating"), "lmarena_rating") is not None:
                        fresh[name]["lmarena_rating"] = score_figure(model["rating"], "lmarena_rating")
                    if creator_text((model or {}).get("organization")):
                        given[source][name] = creator_text(model["organization"])
                # An image entry has no row of "models": its rating is the one of the text-to-image leaderboard that its link names.
                table = contracts.get("speech") if isinstance(contracts, dict) and isinstance(contracts.get("speech"), dict) else {}
                for name in names:
                    link = table.get(name)
                    if isinstance(link, dict) and link.get("kind") in LMARENA_IMAGE_CONFIGS and "lmarena" in link:
                        rating = arena_image_rating(arena, link["lmarena"], link["kind"])
                        if score_figure(rating, "lmarena_rating") is not None:
                            fresh[name]["lmarena_rating"] = score_figure(rating, "lmarena_rating")
                read[source] = today
                continue
            if source == "artificial_analysis_speech_read" and (speech or {}).get("status") == "read":
                table = contracts.get("speech") if isinstance(contracts, dict) and isinstance(contracts.get("speech"), dict) else {}
                for name in names:
                    link = table.get(name)
                    kind = link.get("kind") if isinstance(link, dict) else None
                    if kind in SPEECH_KINDS:
                        value = speech_value(speech, kind, link.get("id"))
                        key = SPEECH_FIGURES[kind][1]
                        if score_figure(value, key) is not None:
                            fresh[name][key] = score_figure(value, key)
                read[source] = today
                continue
            if source == "epoch_read" and (epoch or {}).get("status") == "read":
                for name in names:
                    mapping = mappings.get(name)
                    if not isinstance(mapping, dict):
                        continue
                    found = {"epoch_eci": (epoch.get("eci") or {}).get(mapping.get("eci")),
                             "epoch_code_position": code_position_of(mapping, epoch)}
                    for key, value in found.items():
                        if score_figure(value, key) is not None:
                            fresh[name][key] = score_figure(value, key)
                read[source] = today
                continue
        except Exception:
            fresh = {name: {key: value for key, value in figures.items() if key not in keys}
                     for name, figures in fresh.items()}
            if source in given:
                given[source] = None
        if read[source] is None:
            continue
        for name in names:
            old = held.get(name) if isinstance(held.get(name), dict) else {}
            for key in keys:
                if key in old and score_figure(old[key], key) == old[key]:
                    fresh[name][key] = old[key]
    document = {source: read[source] for source, _ in SCORE_SOURCES}
    thresholds = score_thresholds(contracts, ranking, epoch, previous)
    if thresholds:
        document[SCORE_THRESHOLDS] = thresholds
    document["entries"] = {name: figures for name, figures in fresh.items() if figures}
    creators = score_creators(names, given, previous)
    if creators:
        document[SCORE_CREATORS] = creators
    reference = score_reference(ranking, epoch, previous)
    if reference:
        document[SCORE_REFERENCE] = reference
    return document


def score_creators(names, given, previous):
    """{entry: its creator}, from the first source of CREATOR_SOURCES that this run read and that gives one, and for an
    entry none of them gives, what the file held when one of those sources was not read this run, so that a day with a
    source down does not lose the names it gave."""
    held = previous.get(SCORE_CREATORS) if isinstance(previous, dict) and isinstance(previous.get(SCORE_CREATORS), dict) else {}
    carried = any(given[source] is None for source in CREATOR_SOURCES)
    found = {}
    for name in names:
        taken = next((given[source][name] for source in CREATOR_SOURCES if name in (given[source] or {})), None)
        if taken is None and carried and creator_text(held.get(name)) == held.get(name):
            taken = held.get(name)
        if taken is not None:
            found[name] = taken
    return found


def score_thresholds(contracts, ranking, epoch, previous):
    """{router: the figure of its threshold} as the sources read now give it, and for a threshold they cannot give (a source not
    read, an anchor that is not in it) what the file held, so that a day with one source down does not lose the thresholds of the
    other. The anchors are read as the report reads them (anchor_threshold), at two decimals."""
    mappings = contracts.get("models") if isinstance(contracts, dict) and isinstance(contracts.get("models"), dict) else {}
    routers = contracts.get("routers") if isinstance(contracts, dict) and isinstance(contracts.get("routers"), dict) else {}
    held = previous.get(SCORE_THRESHOLDS) if isinstance(previous, dict) and isinstance(previous.get(SCORE_THRESHOLDS), dict) else {}
    archive = epoch if epoch and epoch.get("status") == "read" else None
    by_slug, families = ranking_families(ranking["models"]) if (ranking or {}).get("status") == "read" else ({}, {})
    try:
        scale = eci_scale(archive, contracts)
    except Exception:
        scale = None
    found = {}
    for router, contract in routers.items():
        block = contract.get("intelligence_threshold") if isinstance(contract, dict) else None
        if not isinstance(block, dict) or block.get("none") or "derives_from" in contract:
            continue
        value = None
        try:
            value, _ = anchor_threshold(block["anchor"], mappings, by_slug, families, scale, archive)
        except Exception:
            value = None
        if value is not None and 0 <= value <= SCORE_THRESHOLD_BOUNDS[1]:
            found[router] = round(value, 2)
        elif router in held and thresholds_problems({router: held[router]}) == []:
            found[router] = held[router]
    return found


# ------------------------------------------------------------------------------------------------
# The reference models of the ladder: what the creators of REFERENCE_CREATORS publish, routed or not
# ------------------------------------------------------------------------------------------------

# The ladder page ("docs/ladder.html", its data "docs/ladder.json", written by "generate_catalog.py") shows where the
# entries stand against the models the gateway does not route because they are paid. The two sources read for the
# entries also measure those models, and the figures file keeps, under SCORE_REFERENCE, every record of these creators
# that each source gives, one section per source, so that a day when one is not read carries its section as the
# entries' figures are carried. A creator is one line: its name as the page shows it, and its spellings in the
# sources, in lower case (the capabilities index names some organisations twice, "Google DeepMind,Google").
REFERENCE_CREATORS = (
    ("Google", ("google", "google deepmind")),
    ("OpenAI", ("openai",)),
    ("Anthropic", ("anthropic",)),
)
SCORE_REFERENCE = "reference"
# The section of each source, the day that says whether it was read, and the fields of one of its records, in the order
# the file writes them. "name" and "creator" are always there, the rest only when the source gave it.
REFERENCE_SOURCES = {
    "artificial_analysis": ("artificial_analysis_read", ("name", "creator", "level", "aa_index", "aa_first_answer_seconds",
                                                         "aa_tokens_per_second", "aa_price_input", "aa_price_output", "release")),
    "epoch": ("epoch_read", ("name", "creator", "epoch_eci", "release")),
}
# The widest range of each figure, a bound and not a judgement, and the decimals it is written to: a price per million
# tokens keeps three, since the cheapest are a few hundredths.
REFERENCE_BOUNDS = {"aa_index": (0, 200, 2), "aa_first_answer_seconds": (0, 3600, 2), "aa_tokens_per_second": (0, 100000, 2),
                    "aa_price_input": (0, 100000, 3), "aa_price_output": (0, 100000, 3), "epoch_eci": (0, 1000, 2)}
# What a source's text may be once in the file: the page shows it, through a pull request that merges by itself, so a
# name is plain characters of a model's name and nothing a page or a Markdown table could read as markup, and a key is
# the record's address in lower case. A record or a source past these is left out, never cut.
REFERENCE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,:;+()/'_-]{0,79}")
REFERENCE_KEY = re.compile(r"[a-z0-9][a-z0-9.-]{0,99}")
REFERENCE_MAX_RECORDS = 1000
REFERENCE_FIRST_DAY = datetime.date(2015, 1, 1)


def reference_day(value):
    """The day "value" names, written YYYY-MM-DD, or None when it is no day a model was released on."""
    if not isinstance(value, str) or not SCORE_DATE.fullmatch(value.strip()):
        return None
    try:
        day = datetime.date.fromisoformat(value.strip())
    except ValueError:
        return None
    return day.isoformat() if REFERENCE_FIRST_DAY <= day <= datetime.date(2100, 1, 1) else None


def reference_creator(value):
    """The creator of REFERENCE_CREATORS that the source names in "value", or None: every name a comma parts must be one
    of the same creator's spellings, so that a model made with another organisation is not given to either."""
    if not isinstance(value, str):
        return None
    found = set()
    for part in value.split(","):
        part = " ".join(part.split()).lower()
        creator = next((name for name, spellings in REFERENCE_CREATORS if part in spellings), None)
        if creator is None:
            return None
        found.add(creator)
    return found.pop() if len(found) == 1 else None


def reference_figure(value, key):
    """The figure as the file writes it, or None when it is no figure of this kind."""
    number = figure(value)
    low, high, decimals = REFERENCE_BOUNDS[key]
    return round(number, decimals) if number is not None and low <= number <= high else None


def reference_key(name):
    """The address of a record of the capabilities index, which has none of its own: its name in lower case, every run
    of other characters a hyphen."""
    return re.sub(r"[^a-z0-9.]+", "-", name.lower()).strip("-")


def reference_from_ranking(models):
    """{slug: record} of the records of Artificial Analysis made by a creator of REFERENCE_CREATORS, each level its own
    record. Two records under one slug make it no address, and both are left out."""
    found, twins = {}, set()
    for model in models:
        creator = reference_creator(model.get("creator"))
        slug = (model.get("slug") or "").lower()
        if creator is None or not REFERENCE_KEY.fullmatch(slug) or not REFERENCE_NAME.fullmatch(model.get("name") or ""):
            continue
        family, level = split_level(model["name"])
        record = {"name": family, "creator": creator}
        if level is not None:
            record["level"] = level
        for key, value in (("aa_index", model.get("intelligence")), ("aa_first_answer_seconds", model.get("first_answer")),
                           ("aa_tokens_per_second", model.get("speed")), ("aa_price_input", model.get("price_in")),
                           ("aa_price_output", model.get("price_out"))):
            if reference_figure(value, key) is not None:
                record[key] = reference_figure(value, key)
        if model.get("release"):
            record["release"] = model["release"]
        if slug in found:
            twins.add(slug)
        found[slug] = record
    return {slug: record for slug, record in found.items() if slug not in twins}


def reference_from_epoch(reference):
    """{key: record} of the models of the capabilities index that "read_epoch_reference" kept. Two names that give one
    key make it no address, and both are left out."""
    found, twins = {}, set()
    for name, row in reference.items():
        key = reference_key(name)
        if not REFERENCE_KEY.fullmatch(key):
            continue
        record = {"name": name, "creator": row["creator"]}
        if reference_figure(row.get("epoch_eci"), "epoch_eci") is not None:
            record["epoch_eci"] = reference_figure(row["epoch_eci"], "epoch_eci")
        if row.get("release"):
            record["release"] = row["release"]
        if key in found:
            twins.add(key)
        found[key] = record
    return {key: record for key, record in found.items() if key not in twins}


def reference_source_problems(source, records):
    """Why "records" is not the section of "source" of the reference models, as a list."""
    fields = REFERENCE_SOURCES[source][1]
    creators = {name for name, _ in REFERENCE_CREATORS}
    if not isinstance(records, dict):
        return ["%s.%s is not an object" % (SCORE_REFERENCE, source)]
    if len(records) > REFERENCE_MAX_RECORDS:
        return ["%s.%s holds more than %d records" % (SCORE_REFERENCE, source, REFERENCE_MAX_RECORDS)]
    problems = []
    for key, record in records.items():
        where = "%s.%s.%s" % (SCORE_REFERENCE, source, safe_text(key, 60))
        if not isinstance(key, str) or not REFERENCE_KEY.fullmatch(key):
            problems.append("%s is not a key of lower-case letters, digits, dots and hyphens" % where)
        elif not isinstance(record, dict) or set(record) - set(fields) or not {"name", "creator"} <= set(record):
            problems.append("%s is not an object of %s with a name and a creator" % (where, ", ".join(fields)))
        else:
            for field, value in record.items():
                if field == "name":
                    wrong = not isinstance(value, str) or not REFERENCE_NAME.fullmatch(value)
                elif field == "creator":
                    wrong = value not in creators
                elif field == "level":
                    wrong = value not in LEVEL_ORDER
                elif field == "release":
                    wrong = reference_day(value) != value
                else:
                    wrong = reference_figure(value, field) is None or reference_figure(value, field) != value
                if wrong:
                    problems.append("%s: %s is not what the file accepts there" % (where, field))
    return problems


def reference_problems(reference, document):
    """Why "reference" is not the section of the reference models of the figures file "document", as a list: an object
    of the sections of REFERENCE_SOURCES, each of records of the shape the page shows, and none of a source the file says
    was never read."""
    if not isinstance(reference, dict) or set(reference) != set(REFERENCE_SOURCES):
        return ["%s is not an object with exactly the keys %s" % (SCORE_REFERENCE, ", ".join(REFERENCE_SOURCES))]
    problems = []
    for source, (read, _) in REFERENCE_SOURCES.items():
        problems += reference_source_problems(source, reference[source])
        if reference[source] and not isinstance(document.get(read), str):
            problems.append("%s.%s holds records of a source the file says was never read" % (SCORE_REFERENCE, source))
    return problems


def figures_problems(document, names):
    """scores_problems of the figures file, and the problems of its section of the reference models when it has one."""
    if not isinstance(document, dict) or SCORE_REFERENCE not in document:
        return scores_problems(document, names)
    rest = {key: value for key, value in document.items() if key != SCORE_REFERENCE}
    return scores_problems(rest, names) + reference_problems(document[SCORE_REFERENCE], document)


def ordered_reference(reference):
    """The section of the reference models as the file writes it: the sources in the order of REFERENCE_SOURCES, the
    records by key, the fields in the order of their source."""
    return {source: {key: {field: reference[source][key][field] for field in fields if field in reference[source][key]}
                     for key in sorted(reference[source])}
            for source, (_, fields) in REFERENCE_SOURCES.items()}


def score_reference(ranking, epoch, previous):
    """The section of the reference models as the sources read now give it, and for a source not read (no key, an error,
    none asked, a member of the archive that could not be read) what the file held of it when that is of the right
    shape. {} when no source gives a record, which the file then leaves out."""
    held = previous.get(SCORE_REFERENCE) if isinstance(previous, dict) else None
    held = held if isinstance(held, dict) else {}
    found = {}
    for source in REFERENCE_SOURCES:
        records = None
        try:
            if source == "artificial_analysis" and (ranking or {}).get("status") == "read":
                records = reference_from_ranking(ranking["models"])
            elif source == "epoch" and (epoch or {}).get("status") == "read" and isinstance(epoch.get("reference"), dict):
                records = reference_from_epoch(epoch["reference"])
        except Exception:
            records = None
        if records is None or reference_source_problems(source, records):
            records = held.get(source) if not reference_source_problems(source, held.get(source)) else {}
        found[source] = records
    return found if any(found.values()) else {}


def scores_text(text, contracts, ranking, epoch, previous, today, arena=None, speech=None):
    """The text of the figures file for the template "text", as it is written, or None when the template cannot be
    read."""
    template, _ = read_template(text)
    if template is None:
        return None
    return render_scores(catalog_scores(text, contracts, ranking, epoch, previous, today, arena, speech))


def previous_scores(path):
    """The figures file as the checkout has it, or None when it is absent or no figures file: a run then holds on to
    nothing and writes what it read."""
    try:
        document, _ = parse_scores(Path(path).read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError):
        return None
    return document if isinstance(document, dict) else None


def level_text(record):
    return record["level"] if record["level"] else "niveau unique"


def contract_cells(row):
    """The cells of a member's row in the summary: the record, the level called, its figures, the level
    the quota rule gives (see level_rule), and the verdict."""
    found, record = row["found"], row["record"]
    name = "`%s`%s" % (safe_text(row["name"], 60), " (dernier recours)" if row["last_resort"] else "")
    rule = row.get("level_rule", "—")
    if record is None:
        return [name, "—", "—", "%s (estimé)" % figure_text(row["intelligence"]) if row["estimated"] else "—",
                "—", "—", rule, row["verdict"]]
    called = found["called"] if found["called"] != LEVEL_NOT_APPLICABLE else "sans niveau"
    return [name, safe_text(record["name"], 80), "inconnu" if called == LEVEL_UNKNOWN else called,
            "%s (estimé)" % figure_text(row["intelligence"]) if row["estimated"] else figure_text(record["intelligence"]),
            figure_text(record["first_answer"]), figure_text(record["speed"]), rule, row["verdict"]]


def names_text(names):
    return ", ".join("`%s`" % safe_text(name, 60) for name in names) or "—"


def epoch_status_text(epoch):
    """The state of the archive of Epoch AI in a sentence: what this run read, never what the
    contracts file declares."""
    if epoch["status"] == "read":
        return "lue le %s" % epoch["date"]
    return "non lue" + (" (%s)" % safe_text(epoch["error"], 120) if epoch["status"] == "error" else "")


def limit_text(contract):
    """The time limit of a router as the report says it."""
    limit = contract.get("time_limit") or {}
    if limit.get("seconds") is None:
        return "aucune limite de délai"
    return ("limite de %g s avant le premier jeton de la réponse (un membre plus lent a sa place plus haut, à partir de "
            "`%s` ; un membre sans délai mesuré reste, après ceux qui en ont un)" % (
                limit["seconds"], ROUTER_PUBLIC_NAMES.get(limit["next"], limit["next"])))


def ranking_text(contract, epoch):
    ranking = contract["ranking"]
    margin = ", le délai départageant deux membres à moins de %g points d'écart" % ranking["tie_margin_points"]
    if ranking["criterion"] != "code_quality":
        return "l'indice d'intelligence" + margin
    source = "source : %s, %s" % (safe_text(ranking["source"], 200), epoch_status_text(epoch))
    if epoch["status"] == "read":
        return ("la position de code (%s), la médiane des positions sur les benchmarks, la plus petite en tête, "
                "le délai départageant deux membres à moins de %g points de position d'écart ; un membre qui n'en a "
                "pas reçoit une position estimée d'après son indice d'intelligence"
                % (source, ranking["tie_margin_points"]))
    return ("la position de code (%s) ; Artificial Analysis n'a pas d'indice de code, l'indice d'intelligence "
            "en tient lieu à titre provisoire%s" % (source, margin))


def derivation_lines(router):
    """What the derived router's cascade is, against the one it must be."""
    base, differences = router["base"], router["differences"]
    unknown = differences["unknown"]
    out = []
    for key, text in (("extra", "dans `%s` mais pas dans `%s`" % (router["name"], base)),
                      ("refused", "sans appels d'outils déclarés, pourtant dans `%s`" % router["name"]),
                      ("missing", "avec appels d'outils, dans `%s` mais pas dans `%s`" % (base, router["name"]))):
        if differences[key]:
            out.append("- %s : %s" % (text, names_text(differences[key])))
    if differences["unordered"]:
        out.append("- l'ordre des membres communs n'est pas celui de `%s`" % base)
    if unknown:
        out.append("- appels d'outils inconnus (ni exigés ni refusés, à vérifier) : %s" % names_text(unknown))
    same = not (differences["extra"] or differences["refused"] or differences["missing"] or differences["unordered"])
    return ["La cascade de `%s` %s la cascade de `%s` sans les membres sans outils, dans le même ordre."
            % (router["name"], "est" if same else "n'est **pas**", base), ""] + out + ([""] if out else [])


def position_text(position, estimated=False):
    """A code position as the report writes it: "18 %", and "56 % (estimé)" for an estimated one."""
    return scale_text(position, True) + (" (estimé)" if estimated else "")


def quality_lines(router, epoch, fallback=None):
    """The code position of a router's members, in French: the position of each in each benchmark of the
    archive of Epoch AI, the code position that is their median, the place it gives, which members have
    none measured and are placed on an estimate from their index, and which are not placed at all."""
    quality = router["quality"]
    if quality is None:
        return []
    by_name = {row["name"]: row for row in router["rows"]}
    kept = [name for name in router["proposed"] if by_name[name]["kind"] == "conforming"
            and not by_name[name]["last_resort"]]
    out = ["Position de code, d'après %s (<%s>, archive lue le %s). Dans chaque benchmark, la position d'un "
           "score est (1 + le nombre de modèles du fichier dont le score est strictement meilleur) / le nombre "
           "de modèles du fichier, en pourcentage : plus elle est petite, meilleur est le modèle, et les "
           "variantes d'effort d'un modèle comptent chacune pour un modèle. La position d'un membre dans un "
           "benchmark est celle du meilleur score parmi les modèles que son entrée y liste, et sa position de "
           "code est la médiane de ses positions, sur %d benchmarks au moins. Un membre est sous le seuil "
           "quand sa position de code le dépasse de plus que la marge du seuil. %s WebDev Arena et toute "
           "arène de design ou d'interface ne sont pas lues."
           % (EPOCH_ATTRIBUTION, EPOCH_SITE, epoch["date"], EPOCH_MIN_FILES,
              "Un membre qui n'a aucune position de code mesurée en reçoit une, estimée d'après son indice "
              "d'intelligence par la conversion du fichier (%s), marquée « estimé » partout, et sans délai "
              "propre." % safe_text(fallback["source"], 120) if fallback else
              "Le fichier ne déclare aucune conversion de l'indice en position : un membre sans position de "
              "code mesurée n'est pas placé."), "",
           "| Membre | %s | Position de code | Place |" % " | ".join(label for _, label, _ in EPOCH_FILES),
           "| %s |" % " | ".join(["---"] * (len(EPOCH_FILES) + 3))]
    for row in router["rows"]:
        found = quality[row["name"]]
        if row["name"] in kept:
            place = str(kept.index(row["name"]) + 1)
        elif row["last_resort"]:
            place = "dernier recours"
        else:
            place = "sous le seuil" if row["kind"] == "below_threshold" else row["verdict"]
        out.append("| `%s` | %s | %s | %s |" % (
            safe_text(row["name"], 60),
            " | ".join(position_text(found["positions"][key]) if key in found["positions"] else "—"
                       for key in EPOCH_KEYS),
            "—" if row["code_position"] is None else position_text(row["code_position"], row["code_estimated"]),
            place))
    unread = ["%s (`%s`)" % (label, safe_text(epoch["skipped"][key], 80))
              for key, label, _ in EPOCH_FILES if key in epoch["skipped"]]
    why = {"no_ids": "aucun identifiant Epoch connu", "no_scores": "aucun score dans l'archive pour ses identifiants",
           "few_files": "moins de %d benchmarks où il a un score" % EPOCH_MIN_FILES}
    estimated = ["`%s` (%s)" % (safe_text(row["name"], 60), why[quality[row["name"]]["why"]])
                 for row in router["rows"] if row["code_estimated"]]
    unranked = ["`%s`" % safe_text(row["name"], 60) for row in router["rows"] if row["kind"] == "unrankable"]
    out.append("")
    if unread:
        out += ["Fichiers de l'archive non lus : %s." % ", ".join(unread), ""]
    if estimated:
        out += ["Sans position de code mesurée, placés sur une position estimée d'après leur indice d'intelligence : "
                "%s." % ", ".join(estimated), ""]
    if unranked:
        out += ["Inclassables, faute de position de code (mesurée, ou estimée d'après un indice d'intelligence), donc non placés : %s."
                % ", ".join(unranked), ""]
    return out


def contracts_section(result):
    """The section "Contrats par routeur" of the summary, in French: one table per router, the
    order the contract would give against the current one, the thresholds side by side, and what the
    mapping does not cover. A report, whose every violation is information."""
    report = result.get("contracts")
    if not report:
        return []
    out = ["## Contrats par routeur", ""]
    if report["status"] == "invalid":
        out += ["Le fichier `.github/LiteLLM_router_contracts.yaml` n'a pas la forme attendue, rien n'est "
                "calculé dans cette exécution :", ""]
        return out + capped(["- " + " ".join(problem.split()) for problem in report["problems"]]) + [""]
    if report["status"] == "error":
        return out + ["Le calcul a échoué (%s) : rien n'est calculé dans cette exécution, et rien d'autre n'en "
                      "dépend." % code_span(report["kind"]), ""]
    fallback, epoch = report["fallback"], report["epoch"]
    estimating = epoch["status"] == "read" and epoch["eci"] > 0
    out += ["Les cascades lues contre `.github/LiteLLM_router_contracts.yaml`, d'après les chiffres "
            "d'Artificial Analysis lus le %s (<%s>)%s. **C'est un rapport** : rien ne change une cascade, une "
            "entrée ni une ligne `head`, et un écart n'est qu'une information : l'ordre et les membres des cascades "
            "sont écrits par `generate_cascade_order.py`. Le seuil partage un routeur en deux groupes, chacun classé "
            "par son chiffre : les membres qui le respectent, puis ceux qui sont dessous ; un membre sous le seuil "
            "n'est retiré d'aucune cascade. `Auto-Flash-Lite` et `Auto-Flash` ont une limite de délai moyen avant le "
            "premier jeton de la réponse, mesuré par Artificial Analysis au niveau appelé : un membre au-delà a sa place "
            "plus haut, et un membre sans délai mesuré reste, après ceux qui en ont un. Un modèle n'a qu'un routeur parmi "
            "`Auto-Pro`, `Auto-Flash` et `Auto-Flash-Lite`, le plus haut où l'un de ses niveaux a sa place, et le niveau "
            "selon le quota est le plus haut de ses niveaux qui a sa place là, que le fournisseur compte les requêtes ou "
            "les jetons (`levels`) ; aucun quand LiteLLM n'en transmet pas. Il est rapporté et jamais écrit : changer un "
            "niveau reste l'affaire d'une personne. La marge d'un seuil, quand il en a une, est tolérée : un membre qui "
            "en reste à moins de cette marge n'est pas dessous. L'échelle "
            "d'intelligence est comprimée dans le bas, où deux points séparent des modèles qu'on ne mettrait "
            "pas dans la même classe, et la plupart des enregistrements n'ont aucun indice : %s."
            % (report["date"], RANKING_SITE,
               "" if not report["provisional"] else " ; les contrats sont **provisoires** jusqu'à validation "
               "du mainteneur",
               "un membre qui n'en a pas au niveau où il est appelé est placé sur une estimation tirée de "
               "l'indice de capacités d'Epoch AI quand celui-ci le couvre, et signalé inclassable sinon "
               "(il reste alors où il est)" if estimating else
               "ces membres restent où ils sont, signalés inclassables%s" % (
                   "" if not fallback else ", tant que l'indice de repli (%s) n'est pas lu"
                   % safe_text(fallback["source"], 80))), ""]
    if estimating:
        out += ["Indice de capacités d'Epoch AI (ECI), lu le %s dans la même archive : %s (<%s>). Il est converti à "
                "l'échelle de l'indice d'intelligence par les points de calibration du fichier, une droite par "
                "morceaux prolongée au-delà de ses extrémités par la pente du dernier segment et bornée à 0 : "
                "tout chiffre ainsi obtenu est une **estimation**, marquée « estimé » partout où il sert, soit "
                "pour un seuil qui nomme un modèle d'Epoch AI, soit pour placer un membre qui n'a pas d'indice "
                "au niveau où il est appelé (le délai reste celui d'Artificial Analysis, et la limite de délai d'un routeur s'y applique)."
                % (epoch["date"], EPOCH_ATTRIBUTION, EPOCH_SITE), ""]
    else:
        out += ["L'indice de capacités d'Epoch AI (ECI) n'est pas lu%s : un seuil qui s'y ancre est introuvable et "
                "ne juge personne, et aucun membre n'est placé sur une estimation."
                % (", l'archive étant %s" % epoch_status_text(epoch) if epoch["status"] != "read"
                   else " (%s)" % safe_text(epoch["skipped"].get(EPOCH_ECI_KEY, "il ne contient aucun modèle"), 80)), ""]
    if (report["version"] is not None and report["wanted_version"] is not None
            and report["version"] != report["wanted_version"]):
        out += ["**L'indice d'intelligence est maintenant en version %g, les seuils sont écrits pour la "
                "version %g : à revoir avant de se fier à une ligne.**" % (report["version"],
                                                                         report["wanted_version"]), ""]
    for router in report["routers"]:
        contract = router["contract"]
        out += ["### `%s`" % router["name"], ""]
        if router["base"]:
            out += ["Dérivé de `%s` : mêmes seuil (%s), limite de délai et classement, et les modèles sans appels "
                    "d'outils en sont exclus." % (router["base"], threshold_text(contract["intelligence_threshold"])), ""]
        else:
            out += ["%s, %s, classé par %s." % (
                "Aucun seuil" if contract["intelligence_threshold"].get("none")
                else "Seuil %s" % threshold_text(contract["intelligence_threshold"]), limit_text(contract),
                ranking_text(contract, report["epoch"])), ""]
        out += ["| Membre | Enregistrement | Appelé à | Indice | Délai (s) | Jetons/s | Niveau selon le quota | Verdict |",
                "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        out += ["| %s |" % " | ".join(contract_cells(row)) for row in router["rows"]]
        out += ["", "Ordre actuel : %s." % " > ".join("`%s`" % safe_text(name, 60) for name in router["current"]),
                "", "Ordre des contrats : %s." % (" > ".join("`%s`" % safe_text(name, 60)
                                                           for name in router["proposed"]) or "aucun membre"), ""]
        if report["epoch"]["status"] == "read":
            out += quality_lines(router, report["epoch"], report["code_fallback"])
        if router["base"]:
            out += derivation_lines(router)
        if len(router["thresholds"]) > 1:
            margin = contract["intelligence_threshold"].get("margin")
            out += ["Effet de chaque seuil%s :" % (", avec la marge de %g" % margin if margin else ""), "",
                    "| Seuil | En tête | Dernier recours |", "| --- | --- | --- |"]
            out += ["| %s (%s)%s | %s | %s |" % (
                scale_text(effect["threshold"], contract["intelligence_threshold"]["scale"] == "code"), effect["text"],
                " (proposé)" if effect["threshold"] == contract["intelligence_threshold"]["value"] else "",
                names_text(effect["main"]), names_text(effect["last"])) for effect in router["thresholds"]]
            out.append("")
    for title, entries in (
            ("Entrées sans correspondance (à ajouter au fichier des contrats)",
             ["`%s`" % safe_text(name, 60) for name in report["unmapped"]]),
            ("Entrées sans enregistrement chez Artificial Analysis",
             ["`%s`" % safe_text(name, 60) for name in report["no_record"]]),
            ("Correspondances sans entrée (l'entrée n'est plus au modèle, la ligne est à retirer du fichier des contrats)",
             ["`%s` (%s)" % (safe_text(name, 60), "correspondance" if where == "models"
                             else "placement de `%s`" % safe_text(where[len("placements of "):], 20)
                             if where.startswith("placements of ")
                             else "dernier recours de `%s`" % safe_text(where, 20)) for where, name in report["absent"]]),
            ("Noms absents de l'indice de capacités d'Epoch AI (le nom est à corriger dans le fichier des contrats)",
             ["`%s` : `%s`" % (safe_text(entry, 60), safe_text(name, 60)) if entry
              else "ancre d'un seuil : `%s`" % safe_text(name, 60) for entry, name in report["eci_stale"]]),
            ("Correspondances périmées (l'enregistrement n'est plus au classement)",
             ["`%s` : `%s`" % (safe_text(name, 60), safe_text(slug, 80)) for name, slug in report["stale"]]),
            ("Appelées à un niveau que le classement ne couvre pas",
             ["`%s` appelé à `%s`, classé à : %s" % (
                 safe_text(name, 60), safe_text(found["called"], 20),
                 ", ".join(sorted({level_text(other) for other in found["family"]}, key=level_rank)))
              for name, found in report["uncovered"]])):
        if entries:
            out += ["%s :" % title, ""] + capped(["- " + entry for entry in entries]) + [""]
    return out


# ------------------------------------------------------------------------------------------------
# Deleting what a provider has retired
# ------------------------------------------------------------------------------------------------

BANNER_RULE = re.compile(r"^\s*#\s*={8,}\s*$")

# Why a deletion is left to a human: (the run's report, in English; the summary, in French). The %s is
# the place the reason is about, which is always a name or a position read from the file itself.
REFUSALS = {
    "source": (
        "it is the entry point of %s, and choosing what answers for that name is not mechanical",
        "c'est le point d'entrée de %s : choisir ce qui répond à ce nom n'a rien de mécanique",
    ),
    "alias": (
        "the alias %s points at it and would be left with no active target",
        "l'alias %s pointe vers lui et n'aurait plus de cible active",
    ),
    "emptied": (
        "it is the last target of %s, which would be left with none",
        "c'est la dernière cible de %s, qui n'en aurait plus",
    ),
    "form": (
        "its place in %s is not a plain list line, which this tool does not edit",
        "sa place dans %s n'est pas une ligne de liste simple, que cet outil ne sait pas modifier",
    ),
    "stray": (
        "its name is also used at line %s, in a Jinja statement or a place of the file this tool does "
        "not edit (a \"head\" table it cannot write back from the cascades, for instance)",
        "son nom est aussi utilisé à la ligne %s, dans une instruction Jinja ou un endroit du fichier "
        "que cet outil ne modifie pas (une table `head` qu'il ne sait pas réécrire à partir des "
        "cascades, par exemple)",
    ),
    "verification": (
        "deleting it makes the result fail verification: %s",
        "sa suppression ne passe pas la vérification du résultat : %s",
    ),
    "unlocated": (
        "it could not be located in the file reliably: %s",
        "il n'a pas pu être localisé de façon fiable dans le fichier : %s",
    ),
    "unconfirmed": (
        "its provider's list omits it, and asking the provider for the model itself did not "
        "confirm that it is gone: %s",
        "la liste de son fournisseur l'omet, et lui demander directement le modèle n'a pas "
        "confirmé qu'il a disparu : %s",
    ),
    "empty": (
        "its catalogue lists no model at all, which reads as a failed fetch and not as everything "
        "retired",
        "son catalogue ne liste aucun modèle, ce qui se lit comme une lecture ratée et non comme "
        "un retrait de tout",
    ),
    "implausible": (
        "its catalogue omits %d of the %d ids this file holds for that provider, which reads as a "
        "partial answer and not as that many retirements at once",
        "son catalogue ne liste pas %d des %d identifiants que ce fichier compte pour ce "
        "fournisseur, ce qui se lit comme une réponse partielle et non comme autant de retraits "
        "d'un coup",
    ),
}


def refusal_text(removal, french=False):
    code, detail = removal["reason"]
    template = REFUSALS[code][1 if french else 0]
    return template % detail if "%" in template else template


def is_comment(line):
    return comment_content(line) is not None


def indentation(line):
    return len(line) - len(line.lstrip())


def is_bare(line):
    """A comment line with nothing after its "#": what separates the entries of a run."""
    content = comment_content(line)
    return content is not None and not content.strip()


def is_statement(line):
    """A line that holds Jinja statements and nothing else: the template writes nothing for it."""
    return bool(JINJA_STATEMENT.search(line)) and not JINJA_STATEMENT.sub("", line).strip()


def place(group):
    """How a cascade or an alias is named in a message: the section and key, then its source."""
    where, source = group
    return '"%s"%s' % (where, ', cascade "%s"' % source if source else "")


def find_references(neutral, names):
    """Every place the settings name a model group, with the line it sits on, the lines where one
    of "names" turns up in a place nothing here knows about, and the first and last line of each
    entry of the model list. Read from the YAML nodes rather than the parsed values, since a node
    knows its line and a value does not -- and knows where a mapping ends, comments inside it
    included, which indentation does not."""
    root = yaml.compose(neutral)
    rows = neutral.splitlines()
    references = []
    spans = []
    known = set()

    def after(mark):
        """The index of the first line a node that ends at "mark" does not cover. A node ends where
        the next token begins, which is at the start of the line it is on -- unless the file ends
        on no newline, when the node ends after the content of its own last line."""
        if mark.line < len(rows) and rows[mark.line][:mark.column].strip():
            return mark.line + 1
        return mark.line

    def add(role, node, group):
        if isinstance(node, yaml.ScalarNode):
            known.add(id(node))
            references.append({"role": role, "name": node.value, "line": node.start_mark.line,
                               "group": group})

    def sequence_of(node):
        return node.value if isinstance(node, yaml.SequenceNode) else [node]

    for section_key, section in root.value if isinstance(root, yaml.MappingNode) else []:
        if section_key.value == "model_list" and isinstance(section, yaml.SequenceNode):
            for item in section.value:
                if isinstance(item, yaml.MappingNode):
                    spans.append([item.start_mark.line, after(item.end_mark), None])
                for key, value in item.value if isinstance(item, yaml.MappingNode) else []:
                    if key.value == "model_name":
                        known.add(id(value))
                        spans[-1][2] = value.value
        if section_key.value not in SETTINGS_SECTIONS or not isinstance(section, yaml.MappingNode):
            continue
        for key_node, value in section.value:
            key = key_node.value
            where = "%s.%s" % (section_key.value, key)
            if key == "default_fallbacks":
                for item in sequence_of(value):
                    add("default", item, (where, None))
            elif key in FALLBACK_KEYS:
                for mapping in sequence_of(value):
                    for source_node, targets in mapping.value if isinstance(
                            mapping, yaml.MappingNode) else []:
                        add("source", source_node, (where, source_node.value))
                        for target in sequence_of(targets):
                            add("target", target, (where, source_node.value))
            elif key == "model_group_alias" and isinstance(value, yaml.MappingNode):
                for alias_node, target in value.value:
                    if isinstance(target, yaml.MappingNode):
                        target = next((inner for name, inner in target.value
                                       if name.value == "model"), target)
                    add("alias", target, (where, alias_node.value))

    strays = {}
    seen = set()

    def walk(node):
        if id(node) in seen:
            return
        seen.add(id(node))
        if isinstance(node, yaml.ScalarNode):
            if id(node) not in known and node.value in names:
                strays.setdefault(node.value, []).append(node.start_mark.line + 1)
        elif isinstance(node, yaml.SequenceNode):
            for item in node.value:
                walk(item)
        elif isinstance(node, yaml.MappingNode):
            for key, value in node.value:
                walk(key)
                walk(value)

    walk(root)
    return references, strays, spans


# ------------------------------------------------------------------------------------------------
# The "head" table: which model a router stands for
# ------------------------------------------------------------------------------------------------
# The template says it twice: the order of a router's cascade, and, in a "set head" table, the first
# model of that cascade whose provider has a key, which is what the router is an alias of. The second
# is a copy of the first, so a deletion that takes a model a row names has to write the row again,
# and it is written FROM THE CASCADES, never patched: removing the first model of a provider can move
# that provider behind another one, which no edit of a name can express.

HEAD_STATEMENT = re.compile(r"\{%-?\s*set\s+head\s*=\s*\{(?P<body>.*?)\}\s*-?%\}", re.DOTALL)
HEAD_ROW = re.compile(r"(?P<lead>[ \t]*)'(?P<router>[^']+)'[ \t]*:[ \t]*(?P<chain>[^,\n]*?)"
                      r"(?P<comma>,?)[ \t]*")
HEAD_CHAIN = re.compile(r"(?:'[^']+'[ \t]+if[ \t]+has\.\w+[ \t]+else[ \t]+)*(?:'[^']+'|false)")
HEAD_PLACEHOLDER = "'head-placeholder'"
HEAD_PROVIDERS = tuple(provider_name(variable) for variable in PROVIDER_KEY_VARIABLES)


def read_head(text):
    """{router: {"line", "lead", "chain", "comma"}} for the rows of the "head" table, "line" counting
    from 0 in "text"; None when there is no such table or a row of it is not
    "'router': 'name' if has.Provider else ... else 'name' (or false)", which is all this reads."""
    match = HEAD_STATEMENT.search(text)
    if not match:
        return None
    first = text.count("\n", 0, match.start("body"))
    rows = {}
    for offset, row in enumerate(match.group("body").split("\n")):
        if not row.strip():
            continue
        parsed = HEAD_ROW.fullmatch(row)
        if not parsed or not HEAD_CHAIN.fullmatch(parsed.group("chain")):
            return None
        rows[parsed.group("router")] = {"line": first + offset, "lead": parsed.group("lead"),
                                        "chain": parsed.group("chain"), "comma": parsed.group("comma")}
    return rows or None


def head_row_text(router, row, chain):
    return "%s'%s': %s%s" % (row["lead"], router, chain, row["comma"])


class HeadFallbacks(dict):
    """The cascades of head_fallbacks, which is keyed by the sets of the providers the file reads: "read" is
    them, and a set of any providers stands for its intersection with it."""
    read = frozenset()


def head_probe(text, rows):
    """"text" with each row of its head table, of "rows", replaced by a name that is always set."""
    lines = text.split("\n")
    for router, row in rows.items():
        lines[row["line"]] = head_row_text(router, row, HEAD_PLACEHOLDER)
    return "\n".join(lines)


def head_fallbacks(text, rows):
    """{frozenset of providers: {router: [members]}} of the fallback cascades for the sets of providers that
    key_set_plan gives, empty set included, read from "text" with each row of the table replaced by a name that
    is always set: a router whose row is empty would have no cascade to read, and the row is what is being worked
    out. None when a set does not render or the file reads more keys in a condition than the sets can cover."""
    probe = head_probe(text, rows)
    found = HeadFallbacks()
    try:
        plan = key_set_plan(probe, with_empty=True)
    except KeySetRefusal:
        return None
    found.read = frozenset(provider_name(variable) for variable in plan.keys)
    for given in plan.sets:
        document = render_router_settings(probe, given)
        if not isinstance(document, dict):
            return None
        found[frozenset(provider_name(variable) for variable in given)] = {
            source: members for (where, source), members in fallback_lists(document).items()
            if where == "router_settings.fallbacks" and source is not None}
    return found


def head_chains(text, rows):
    """{router: the row's chain, written from the cascades} for each router of "rows" that has a
    cascade; None when a row cannot be written so that it gives, for each of the sets of providers, the
    first member of the cascade -- the table is a decision list over providers, and a cascade that
    is not one is not something to rewrite."""
    fallbacks = head_fallbacks(text, rows)
    if fallbacks is None:
        return None
    everything = frozenset(HEAD_PROVIDERS)
    chains = {}
    for router in rows:
        if not any(router in cascades for cascades in fallbacks.values()):
            continue

        def first(chosen):
            members = fallbacks[frozenset(chosen) & fallbacks.read].get(router)
            return members[0] if members else None

        full = fallbacks[everything & fallbacks.read].get(router) or []
        default = first(())
        if default is not None and default not in full:
            return None
        terms = []
        for provider in HEAD_PROVIDERS:
            name = first((provider,))
            if name is None or name == default:
                continue
            if name not in full:
                return None
            terms.append((full.index(name), provider, name))
        if default is not None:
            terms = [term for term in terms if term[0] < full.index(default)]
        terms.sort()
        for chosen in fallbacks:
            written = next((name for _, provider, name in terms if provider in chosen), default)
            if written != first(chosen):
                return None
        chains[router] = "".join("'%s' if has.%s else " % (name, provider)
                                 for _, provider, name in terms) + (
                                     "'%s'" % default if default is not None else "false")
    return chains


def trusted_heads(text):
    """{router: row} of the rows this tool may write again: those that are exactly what writing
    them from the cascades gives. A row that is not -- tuned by hand, or out of step with its
    cascade already -- is not touched and its models stay out of reach of a deletion, as before."""
    rows = read_head(text)
    chains = head_chains(text, rows) if rows else None
    if not chains:
        return {}
    return {router: rows[router] for router, chain in chains.items()
            if chain == rows[router]["chain"]}


def rewrite_heads(text, trusted, untied=None):
    """"text" with each row of "trusted" written again from the cascades "text" holds, and what
    changed as [(router, before, after)]. The text as it was when a row cannot be written. "untied" is a
    list filled with [(router, the row, what its cascade gives)] for the rows left out of step with their
    cascade, the last one None where no row can be written from the cascades."""
    rows = read_head(text)
    chains = head_chains(text, rows) if rows else None
    if untied is not None:
        untied.extend((router, row["chain"], (chains or {}).get(router)) for router, row in (rows or {}).items()
                      if not chains or (router not in trusted and chains.get(router, row["chain"]) != row["chain"]))
    if not chains:
        return text, []
    lines = text.split("\n")
    changes = []
    for router in trusted:
        if router in chains and router in rows and chains[router] != rows[router]["chain"]:
            lines[rows[router]["line"]] = head_row_text(router, rows[router], chains[router])
            changes.append((router, rows[router]["chain"], chains[router]))
    return "\n".join(lines), changes


def changed_heads(before, after):
    """[(router, before, after)] of the rows of the "head" table that differ between two texts."""
    old, new = read_head(before) or {}, read_head(after) or {}
    return [(router, old[router]["chain"], row["chain"]) for router, row in new.items()
            if router in old and old[router]["chain"] != row["chain"]]


def repoint_aliases(document, gone, slots):
    """"document" with each alias that pointed at a deleted model ("gone") pointing at the first member of its
    router's order (router_orders) whose slots are not deleted ("slots"), which is what the table is meant to say,
    and that member taken out of the cascade where the cascade is rendered without its head: the oracle of
    verify_removal for the aliases, written from the cascades and not from the rows that were written. The deleted
    slots are still in the cascades: strip_names takes them out after."""
    fixed = copy.deepcopy(document)
    for section_name in SETTINGS_SECTIONS:
        section = fixed.get(section_name)
        aliases = section.get("model_group_alias") if isinstance(section, dict) else None
        if not isinstance(aliases, dict):
            continue
        cascades = {router_id(source): targets for mapping in section.get("fallbacks") or []
                    if isinstance(mapping, dict) for source, targets in mapping.items() if isinstance(targets, list)}
        for alias, target in list(aliases.items()):
            members = cascades.get(router_id(alias))
            if not isinstance(target, str) or target not in gone or members is None:
                continue
            headless = members[:1] != [target]
            left = [name for name in ([target] + members if headless else members) if name not in slots]
            if left:
                aliases[alias] = left[0]
                if headless and left[0] in members:
                    members.remove(left[0])
    return fixed


def alias_targets(document):
    """{router's short id: the model its alias calls} of a parsed file."""
    found = {}
    if not isinstance(document, dict):
        return found
    for section_name in SETTINGS_SECTIONS:
        section = document.get(section_name)
        aliases = section.get("model_group_alias") if isinstance(section, dict) else None
        for alias, target in (aliases.items() if isinstance(aliases, dict) else []):
            if isinstance(target, str):
                found[router_id(alias)] = target
    return found


def alias_drift(document):
    """{alias: (target, its cascade)} for the aliases of a rendering whose cascade, kept under their own name,
    holds the model the alias calls: the template renders a cascade without its head, and a head left in it is
    called twice when it fails. That the head is the first member as written is held by the comparison of the
    routers' orders, which a wrong head changes."""
    drifted = {}
    if not isinstance(document, dict):
        return drifted
    lists = fallback_lists(document)
    for section_name in SETTINGS_SECTIONS:
        section = document.get(section_name)
        aliases = section.get("model_group_alias") if isinstance(section, dict) else None
        for alias, target in (aliases.items() if isinstance(aliases, dict) else []):
            members = lists.get(("%s.fallbacks" % section_name, router_id(alias)))
            if members and target in members:
                drifted[alias] = (target, members)
    return drifted


def read_layout(text, template, for_deletion=True):
    """Where everything a deletion has to touch sits in "text". Returns (layout, None), or
    (None, why) when the file cannot be located reliably, in which case nothing is edited.

    "template" is what read_template made of the RENDERED file, which has no line numbers of the
    file's: the lines are found in the file as written, Jinja made parsable, and the two are held
    to say the same thing before a line is trusted. What a deletion alone needs, the rows of the "head"
    table it may write again and the file rendered for each set of provider keys, takes most of the time
    (a render for each set): "for_deletion" False leaves both out, for an edit of a single line."""
    lines = text.splitlines()
    keysets = None
    if for_deletion:
        try:
            keysets = keyset_documents(text)
        except KeySetRefusal as refusal:
            return None, str(refusal)
    neutral = neutralise_jinja(text)
    if len(neutral.splitlines()) != len(lines):
        return None, "the file with its Jinja made parsable does not keep its line numbers"
    structure = jinja_structure(lines)
    if structure is None:
        return None, "the Jinja statements of the file do not pair up, so a block cannot be told"
    names = {entry["name"] for entry in template["active"] + template["commented"]
             if isinstance(entry["name"], str)}
    try:
        references, strays, spans = find_references(neutral, names)
    except yaml.YAMLError as error:
        return None, "the file does not compose: %s" % str(error).splitlines()[0]
    # The entries read from the file as written are the entries of the rendering, in the same
    # order: a block written only for some of the keys, or a loop, would break that.
    if [name for _, _, name in spans] != [entry["name"] for entry in template["active"]]:
        return None, ("the entries of the model list, read without rendering the file, are not "
                      "those of the rendering")
    # What the Jinja statements and expressions name is read by the template, not by the settings
    # above: "head" says which model a router stands for when it has no entry of its own.
    for match in list(JINJA_STATEMENT.finditer(text)) + list(JINJA_EXPRESSION.finditer(text)):
        first = text.count("\n", 0, match.start())
        for offset, row in enumerate(match.group(0).split("\n")):
            for name in names:
                # The substring test first: a pattern per name is more than re's cache holds, so
                # each search would compile again, for every name and every row.
                if name in row and re.search(r"[\"']%s[\"']" % re.escape(name), row):
                    strays.setdefault(name, []).append(first + offset + 1)
    # The rows of the "head" table are written again after a deletion (rewrite_heads), so a name that
    # only they hold is not out of reach: every other place a Jinja statement names it still is.
    heads = trusted_heads(text) if for_deletion else {}
    written = {row["line"] + 1 for row in heads.values()}
    for name in list(strays):
        strays[name] = [number for number in strays[name] if number not in written]
        if not strays[name]:
            del strays[name]
    entries = []
    for entry, (start, end, _) in zip(template["active"], spans):
        # A node ends where the next token begins: the blank lines and the comments between two
        # entries are before that, and belong to neither. A comment indented deeper than the
        # entry's dash is the entry's own, though: nothing but its body is written that far in.
        dash = indentation(lines[start])

        def of_a_block_beyond(number):
            """A statement of a block that does not lie wholly within the entry: the "endif" that
            closes the provider's block the last entry sits in, the "if" that opens the next."""
            return any(number in block and (min(block) < start or max(block) >= end)
                       for block in structure[0])

        def of_a_block_with_no_entry(number):
            """A statement of a block that lies within the span but writes no entry: a provider's block
            left with comments only, which the YAML node does not stop at since no token follows it, so
            that the entry above it would otherwise reach through it and take the "endif" of its own block."""
            return any(number in block and all(
                not lines[each].strip() or JINJA_COMMENT_LINE.match(lines[each]) or is_statement(lines[each])
                or (is_comment(lines[each]) and indentation(lines[each]) <= dash)
                for each in range(min(block), max(block) + 1)) for block in structure[0])

        while end > start + 1 and (
                not lines[end - 1].strip() or JINJA_COMMENT_LINE.match(lines[end - 1])
                or (is_comment(lines[end - 1]) and indentation(lines[end - 1]) <= dash)
                or of_a_block_beyond(end - 1) or of_a_block_with_no_entry(end - 1)):
            end -= 1
        entries.append(dict(entry, state="active", start=start, end=end))
    # The commented-out entries, where the file as written has them: the rendering numbers its own
    # lines, so what it found is kept as it is and only the position is replaced.
    blocks = commented_blocks(lines)
    if len(blocks) != len(template["commented"]):
        return None, ("the commented-out entries of the file as written are not those of the "
                      "rendering")
    commented = []
    for entry, (start, end, _) in zip(template["commented"], blocks):
        commented.append(dict(entry, state="commented", rendered_start=entry["start"],
                              start=start, end=end))
    for entry in commented:
        # A bare "#" ends a commented-out entry, as it separates two of a run. An entry whose body
        # goes on past one -- indented comment lines after it -- would be cut short, and what it has
        # left would be mistaken for prose: this tool does not delete such an entry.
        following = entry["end"]
        while following < len(lines) and is_bare(lines[following]):
            following += 1
        content = comment_content(lines[following]) if following < len(lines) else None
        entry["continues"] = bool(following > entry["end"] and content and content.strip()
                                  and content.startswith(" "))
    entries += commented
    by_key = {}
    for entry in entries:
        entry["key"] = attribute(entry["model"], entry["api_base"])
        if entry["key"]:
            by_key.setdefault(entry["key"], []).append(entry)

    owner = {number: index for index, entry in enumerate(commented)
             for number in range(entry["start"], entry["end"])}
    # A run is what the offline rules call one: commented-out entries with nothing but bare "#"
    # lines between them, which share the reason written above the first.
    runs = []
    for index, entry in enumerate(commented):
        previous = commented[index - 1] if index else None
        if previous and all(is_bare(lines[number])
                            for number in range(previous["end"], entry["start"])):
            runs[-1].append(index)
        else:
            runs.append([index])

    groups = {}
    for reference in references:
        name = reference["name"]
        line = lines[reference["line"]] if reference["line"] < len(lines) else ""
        # A slot is deletable as a line when that line holds the slot and nothing else.
        reference["editable"] = bool(re.fullmatch(
            r"\s*-\s+(?:\"%s\"|'%s'|%s)\s*(?:#.*)?" % ((re.escape(name),) * 3), line))
        if reference["role"] in ("target", "default"):
            groups.setdefault(reference["group"], []).append(reference)
    # The lines a Jinja statement runs over when it takes more than one: jinja_structure reads a
    # line at a time and cannot see it, and a deletion that took one of its lines would leave half of
    # a statement behind.
    spanning = set()
    for match in JINJA_STATEMENT.finditer(text):
        first, last = text.count("\n", 0, match.start()), text.count("\n", 0, match.end())
        if last > first:
            spanning.update(range(first, last + 1))
    return {"lines": lines, "raw": text.splitlines(keepends=True), "entries": entries,
            "commented": commented, "owner": owner, "runs": runs, "by_key": by_key,
            "references": references, "groups": groups, "strays": strays, "heads": heads,
            "jinja": structure[0], "jinja_single": structure[1], "jinja_spanning": spanning,
            "keysets": keysets}, None


def comments_above(layout, start, entry=None):
    """The comment lines directly above line "start", top to bottom, up to the first blank line, the
    first line that is not a comment, or the first line of a commented-out entry. With the "entry"
    that starts there, or the last one of the run that does, the one statement line that opens a
    block closing right after it is stepped over: prose written above "{% if x %}" and the entry it
    wraps is about that entry, as the rendering, which has no such line, reads it."""
    found = []
    number = start - 1
    while number >= 0 and number not in layout["owner"]:
        line = layout["lines"][number]
        if comment_content(line) is not None:
            found.append(number)
        elif entry is not None and number == start - 1 and any(
                min(block) == number and max(block) - entry["end"] <= 2
                for block in layout["jinja"]):
            pass
        else:
            break
        number -= 1
    return found[::-1]


def left_behind(layout, entry):
    """The comment lines directly above an active entry, from the last section banner down (a
    banner heads a section, and may cover entries that stay, so it is cut off with everything over
    it). plan_lines deletes them with the entry when they can only describe it (goes_with_the_entry),
    and otherwise leaves them where they are, for a person to read."""
    found = comments_above(layout, entry["start"], entry)
    cut = max((position for position, number in enumerate(found)
               if BANNER_RULE.match(layout["lines"][number])), default=-1)
    found = found[cut + 1:]
    while found and is_bare(layout["lines"][found[0]]):
        found.pop(0)
    return found


# The two ways a comment may name another entry, since CLAUDE.md asks for both: an older version names the version
# that replaces it, and a model its provider redirects names its target. Each is a form of words around the name
# ("{}"); only the name inside the form is the exception, and any other mention of it in the same comment is not.
CROSS_REFERENCE_FORMS = (
    r'replaced by "{}"',
    r"(?:routes (?:API|its) requests|route) to {}",
    r"nam(?:es?|ing) {}(?:, routed above,)? as its replacement",
)


@functools.lru_cache(maxsize=None)
def cross_reference_pattern(token):
    """The forms of CROSS_REFERENCE_FORMS that name "token", as one pattern, compiled once per name."""
    name = mention_pattern(token).pattern
    return re.compile("|".join("(?:%s)" % form.format(name) for form in CROSS_REFERENCE_FORMS))


def without_cross_references(text, token):
    """"text" without the forms of CROSS_REFERENCE_FORMS that name "token"."""
    return cross_reference_pattern(token).sub(" ", text)


def names_a_model_that_stays(layout, keys, text):
    """Whether "text" names, by its model_name or by its id, an entry that stays when "keys" go, other than as
    the version that replaces it or the model it is redirected to: a comment that names one only so is about
    its own entry still, and goes with it. The names and ids of the entries that go are read away first, so
    that an id another provider serves too ("Verified by ...: axforge/<id>") is the entry's own."""
    own = {token for entry in layout["entries"] if entry["key"] in keys
           for token in (entry["name"], entry["key"] and entry["key"][1]) if isinstance(token, str)}
    for token in sorted(own, key=len, reverse=True):
        text = mention_pattern(token).sub(" ", text)
    return any(
        entry["key"] not in keys and any(
            isinstance(token, str) and mention_pattern(token).search(text)
            and mention_pattern(token).search(without_cross_references(text, token))
            for token in (entry["name"], entry["key"] and entry["key"][1]))
        for entry in layout["entries"])


def goes_with_the_entry(layout, keys, entry, block):
    """Whether "block", the comment lines left_behind found above the deleted active "entry", goes
    with it: it can then describe nothing else. It holds no "drift-ignore:" line, which declares
    something about an id and not about the entry; it names no model that stays; and no entry that
    stays follows without a comment of its own, since the block would then be that one's as well.
    Past the blank lines and the Jinja statements, a comment line is another entry's own prose (or
    a banner) and the end of the model list is nobody's, so neither shares the block; an entry that
    starts there goes on to the next only if it goes too."""
    lines = layout["lines"]
    if any(DRIFT_IGNORE_START.match(comment_content(lines[number])) for number in block):
        return False
    if names_a_model_that_stays(
            layout, keys, " ".join(comment_content(lines[number]).strip() for number in block)):
        return False
    starts = {other["start"]: other for other in layout["entries"]}
    number = entry["end"]
    while True:
        while number < len(lines) and (not lines[number].strip() or is_bare(lines[number])
                                       or is_statement(lines[number])):
            number += 1
        follower = starts.get(number)
        if follower is None and number in layout["owner"]:
            follower = layout["commented"][layout["owner"][number]]
        if follower is None or follower["start"] != number:
            return True
        if follower["key"] not in keys:
            return False
        number = follower["end"]


def reason_lines(layout, prose):
    """Which of the comment lines above a run that is deleted whole go with it: the free prose, and
    a section banner only when the banner is itself the reason ("SambaNova -- not routed to: ...").
    A banner that is merely a heading -- "Cerebras & Groq" -- may head entries that stay, and a
    "drift-ignore:" line is a declaration about an id, not about the run."""
    lines = layout["lines"]
    keep = set()
    opened = None
    spans = []
    for position, number in enumerate(prose):
        if BANNER_RULE.match(lines[number]):
            if opened is None:
                opened = position
            else:
                spans.append((opened, position))
                opened = None
    if opened is not None:
        spans.append((opened, len(prose) - 1))
    for first, last in spans:
        text = " ".join(comment_content(lines[number]).strip() for number in prose[first:last + 1])
        if not REASON.search(text):
            keep.update(prose[first:last + 1])
    for number in prose:
        if DRIFT_IGNORE_START.match(comment_content(lines[number])):
            keep.add(number)
    kept_text = [number for number in keep if not is_bare(lines[number])]
    for number in prose:
        # A bare line stays only between two lines that stay.
        if is_bare(lines[number]) and any(k < number for k in kept_text) \
                and any(k > number for k in kept_text):
            keep.add(number)
    return [number for number in prose if number not in keep]


def goes_with_the_run(layout, keys, members, prose):
    """Whether "prose", the reason written above a Jinja statement that wraps the run "members" (all
    of which go), goes with the run. The rendering has no such statement, so by the offline rules
    the prose is the run's reason; but it was written above a statement, where a person may as well
    have been writing about the block, and only what is plainly the run's own goes: it says "not
    routed", it names no model that stays, and no entry that stays follows the run once the
    statements are read away, since the prose would then be that one's reason too."""
    lines = layout["lines"]
    text = " ".join(comment_content(lines[number]).strip() for number in prose)
    if not REASON.search(text):
        return False
    if names_a_model_that_stays(layout, keys, text):
        return False
    number = members[-1]["end"]
    while True:
        while number < len(lines) and (is_bare(lines[number]) or is_statement(lines[number])):
            number += 1
        follower = layout["owner"].get(number)
        if follower is None:
            return True
        if layout["commented"][follower]["key"] not in keys:
            return False
        number = layout["commented"][follower]["end"]


def plan_lines(layout, keys):
    """The line numbers to delete so that every entry attributed to a key of "keys" is gone with
    its cascade slots, and what was done for each key. Nothing is edited here."""
    lines = layout["lines"]
    entries = [entry for entry in layout["entries"] if entry["key"] in keys]
    surviving = {entry["name"] for entry in layout["entries"] if entry["key"] not in keys}
    owners = {entry["name"]: entry["key"] for entry in entries if isinstance(entry["name"], str)}
    slot_names = {name for name in owners if name not in surviving}
    marks = set()
    notes = {key: {"entries": [], "slots": [], "prose": [], "left": []} for key in keys}

    for entry in entries:
        note = notes[entry["key"]]
        note["entries"].append({"name": entry["name"], "state": entry["state"],
                                "line": entry["start"] + 1})
        if entry["state"] != "active":
            continue
        marks.update(range(entry["start"], entry["end"]))
        left = left_behind(layout, entry)
        if left and goes_with_the_entry(layout, keys, entry, left):
            marks.update(left)
            text = [comment_content(lines[number]).strip() for number in left]
            note["prose"].append({"lines": len(left), "first": next(
                (line for line in text if re.search(r"[A-Za-z]", line)), "")})
            left = []
        if left:
            note["left"].append(left)
        elif entry["end"] < len(lines) and not lines[entry["end"]].strip():
            marks.add(entry["end"])

    for run in layout["runs"]:
        members = [layout["commented"][index] for index in run]
        gone = [member for member in members if member["key"] in keys]
        if not gone:
            continue
        if len(gone) == len(members):
            marks.update(range(members[0]["start"], members[-1]["end"]))
            found = comments_above(layout, members[0]["start"], members[-1])
            prose = reason_lines(layout, found)
            if found and found[-1] != members[0]["start"] - 1:
                # A statement stands between the prose and the run. Bare "#" lines alone are not
                # a reason, and nothing there is worth a person's reading.
                if all(is_bare(lines[number]) for number in prose):
                    prose = []
                elif not goes_with_the_run(layout, keys, members, prose):
                    notes[members[0]["key"]]["left"].append(prose)
                    prose = []
            marks.update(prose)
            if prose:
                text = [comment_content(lines[number]).strip() for number in prose]
                first = next((line for line in text if re.search(r"[A-Za-z]", line)), "")
                notes[members[0]["key"]]["prose"].append({"lines": len(prose), "first": first})
            continue
        for member in gone:
            marks.update(range(member["start"], member["end"]))
        # Of the separators, a run keeps one between two entries that stay, and no other.
        for position in range(len(members) - 1):
            stays = members[position]["key"] not in keys and \
                any(later["key"] not in keys for later in members[position + 1:])
            if not stays:
                marks.update(range(members[position]["end"], members[position + 1]["start"]))

    for reference in layout["references"]:
        if reference["role"] in ("target", "default") and reference["name"] in slot_names:
            marks.add(reference["line"])
            notes[owners[reference["name"]]]["slots"].append(reference["group"])
    return marks, notes, slot_names


def assemble(layout, marks):
    """The text without the marked lines, and without the double blank line a deletion would have
    left where it took out what lay between two blank lines, nor the blank line it would have left
    at the end of a file that did not end on one. A file's last line keeps the ending it had: with
    none, the file still has none."""
    raw = layout["raw"]
    kept = []
    for number in range(len(raw)):
        if number in marks:
            continue
        if kept and not raw[number].strip() and not raw[kept[-1]].strip() and number != kept[-1] + 1:
            continue
        kept.append(number)
    if raw and raw[-1].strip():
        while kept and not raw[kept[-1]].strip():
            kept.pop()
    text = "".join(raw[number] for number in kept)
    if raw and not raw[-1].endswith(("\n", "\r")) and kept and kept[-1] != len(raw) - 1:
        text = re.sub(r"\r?\n\Z", "", text)
    return text, kept


def strip_names(document, names):
    """"document" without "names" in its cascades: the oracle of verify_removal, written apart from
    the code that edits the text, so that the one cannot be wrong in the way of the other."""
    stripped = copy.deepcopy(document)
    for section_name in SETTINGS_SECTIONS:
        section = stripped.get(section_name)
        if not isinstance(section, dict):
            continue
        for key in FALLBACK_KEYS:
            value = section.get(key)
            if key == "default_fallbacks" and isinstance(value, list):
                section[key] = [target for target in value if target not in names]
            elif isinstance(value, list):
                for mapping in value:
                    if isinstance(mapping, dict):
                        for source, targets in list(mapping.items()):
                            if isinstance(targets, list):
                                mapping[source] = [t for t in targets if t not in names]
    return stripped


def normalised(problems):
    return [re.sub(r"\bline (?:\d+|\?)", "line N", " ".join(problem.split()))
            for problem in problems]


def jinja_structure(lines):
    """(blocks, single) of the Jinja statements of "lines", or None when they do not pair up.
    "blocks" holds, for each block, the set of the line indexes of its opening statement, of each
    "else" and "elif" of it, and of its "end"; "single" the line indexes of the statements that
    open no block and are not an "else" ("set x = 1", "include", "import"...). Statements and
    comments that span lines are not read: read_layout has refused the file by then."""
    blocks = []
    single = set()
    stack = []
    for number, line in enumerate(lines):
        for match in JINJA_TAG.finditer(JINJA_COMMENT.sub("", line)):
            closing, tag, rest = match.groups()
            if stack and stack[-1][0] == "raw" and not (closing and tag == "raw"):
                continue
            if closing:
                if not stack or stack[-1][0] != tag:
                    return None
                stack[-1][1].add(number)
                blocks.append(frozenset(stack.pop()[1]))
            elif tag in JINJA_BLOCKS or (tag == "set" and "=" not in rest):
                stack.append((tag, {number}))
            elif tag in ("else", "elif"):
                if not stack or stack[-1][0] not in (("if", "for") if tag == "else" else ("if",)):
                    return None
                stack[-1][1].add(number)
            else:
                single.add(number)
    return None if stack else (blocks, single)


def jinja_refusal(layout, marks):
    """None, or why the lines "marks" cannot be deleted from a file with Jinja statements in it.
    A statement is part of the block it belongs to, and a block's parts hold each other up: an
    "{% endif %}" taken with the entry above it while its "{% if %}" stays, an "{% else %}" taken
    with the entry of the branch before it (which re-parents the branch after it), an "{% endif %}"
    and the "{% if %}" of the next block taken together (which hands the next entry the condition
    of the one deleted) all leave a template that still parses as YAML, and renders another model
    list. So a block is taken whole -- its statements and everything between -- or not at all, and
    a statement that opens no block is not taken, since nothing here knows what it set."""
    lines = layout["lines"]
    for block in layout["jinja"]:
        if not block & marks:
            continue
        # Some statement of the block goes: so must every line from its first statement to its last,
        # the other statements and what they enclose.
        first, last = min(block), max(block)
        left = [number for number in range(first, last + 1)
                if number not in marks and lines[number].strip()]
        if left:
            return ("it would take a statement of the Jinja block that runs from line %d to line %d "
                    "and leave line %d, which is part of it or inside it, behind"
                    % (first + 1, last + 1, left[0] + 1))
    spanning = layout["jinja_spanning"] & marks
    if spanning:
        return ("it would take a line of the Jinja statement that runs over several lines at line "
                "%d, whose effect on the rest of the file this tool cannot read" % (min(spanning) + 1))
    statement = layout["jinja_single"] & marks
    if statement:
        return ("it would take the Jinja statement at line %d, whose effect on the rest of the "
                "file this tool cannot read" % (min(statement) + 1))
    return None


def jinja_balance(text):
    """{block statement: opened minus closed} of the Jinja in "text", the statements that balance
    left out. The YAML check cannot see Jinja -- the statements are blanked before the parse -- so
    an "{% endif %}" taken with the entry above it, its "{% if %}" left behind, reads as fine."""
    balance = collections.Counter()
    for match in JINJA_TAG.finditer(JINJA_COMMENT.sub("", text)):
        closing, tag, rest = match.groups()
        # "{% set x %}" opens a block, "{% set x = 1 %}" does not.
        if tag in JINJA_BLOCKS or (tag == "set" and "=" not in rest):
            balance[tag] += -1 if closing else 1
    return {tag: count for tag, count in balance.items() if count}


def verify_removal(text, keys, new_text, original=None):
    """None when "new_text" is "text" minus the entries of "keys" and their cascade slots, and
    breaks no rule "text" did not already break; otherwise why not. The deletion is edited text, and
    text can be wrong in ways its author cannot see: this reads the result back, and compares what it
    says with what it should say. "original" is (template, problems, layout) of "text" when the
    caller has them, since each deletion is verified on its own and the original does not change."""
    if original is None:
        template, problems = read_template(text)
        layout = read_layout(text, template)[0] if template else None
        original = (template, problems, layout)
    template, problems, layout = original
    if layout is None:
        return "the original could not be read back"
    result, result_problems = read_template(new_text)
    if result is None:
        return "the result is not readable: %s" % result_problems[0]
    worse = collections.Counter(normalised(result_problems)) - collections.Counter(
        normalised(problems))
    if worse:
        return "the offline rules fail on the result: %s" % next(iter(worse))
    if jinja_balance(text) != jinja_balance(new_text):
        return ("the deletion takes a Jinja block statement and leaves the other end of its block "
                "behind, so the template would no longer render")
    deleted = [entry for entry in layout["entries"] if entry["key"] in keys]
    surviving = {entry["name"] for entry in layout["entries"] if entry["key"] not in keys}
    slot_names = {entry["name"] for entry in deleted} - surviving
    removed = {id(entry["item"]) for entry in deleted if entry["state"] == "active"}
    deleted_active = {entry["name"] for entry in deleted if entry["state"] == "active"}
    expected = dict(template["document"])
    expected["model_list"] = [item for item in template["document"]["model_list"]
                              if id(item) not in removed]
    if strip_names(repoint_aliases(expected, slot_names | deleted_active, slot_names), slot_names) != result["document"]:
        return "the result is not the original without the deleted entries and their cascade slots"

    # And on every set of keys, which is where a cascade is emptied: the model list is the original's
    # without the deleted entries, each fallback list the original's without the deleted slots, and
    # none that had members has none left.
    deleted_names = {entry["name"] for entry in deleted if entry["state"] == "active"}
    for given, before in layout["keysets"]:
        if not isinstance(before, dict):
            continue
        after = render_keyset(new_text, given)
        if not isinstance(after, dict):
            return "the result does not render when only %s given" % given_text(given)
        names = [item.get("model_name") for item in before.get("model_list") or []
                 if isinstance(item, dict)]
        left_names = [item.get("model_name") for item in after.get("model_list") or []
                      if isinstance(item, dict)]
        if left_names != [name for name in names if name not in deleted_names]:
            return "the model list of the result is not the original's without the deleted entries " \
                   "when only %s given" % given_text(given)
        # A router's order is the model its alias calls and then its cascade, which the template renders without
        # that head: a deletion that leaves an alias on a model that is gone, or on another than the first, is the
        # "head" table written wrong, and shows in the order. Only what the original did right is held against
        # the result.
        settings = after.get("router_settings")
        aliases = settings.get("model_group_alias") if isinstance(settings, dict) else None
        for alias, target in (aliases.items() if isinstance(aliases, dict) else []):
            if isinstance(target, dict):
                target = target.get("model")
            if isinstance(target, str) and target in deleted_names and target not in left_names:
                return "the alias %s points at %s, a model deleted, when only %s given" % (alias, target,
                                                                                           given_text(given))
        lists_before, lists_after = router_orders(before), router_orders(after)
        for alias, (target, members) in alias_drift(after).items():
            if alias not in alias_drift(before):
                return "the alias %s points at %s, which its cascade holds too, when only %s given" \
                       % (alias, target, given_text(given))
        if set(lists_after) - set(lists_before):
            return "the result has a fallback list the original did not when only %s given" \
                   % given_text(given)
        for group, targets in lists_before.items():
            wanted = [name for name in targets if name not in slot_names]
            if lists_after.get(group, []) != wanted:
                return "%s is not the original's without the deleted slots when only %s given" \
                       % (place(group), given_text(given))
            if targets and not wanted:
                return "%s is left with no member when only %s given" % (place(group),
                                                                         given_text(given))

    def summary(entries):
        return [(entry["name"], entry["model"], entry["api_base"]) for entry in entries]

    gone = {entry["rendered_start"] for entry in deleted if entry["state"] == "commented"}
    left = [entry for entry in template["commented"] if entry["start"] not in gone]
    if summary(result["commented"]) != summary(left):
        return "the commented-out entries of the result are not the original ones minus the deleted"
    if result["ignored"] != template["ignored"]:
        return 'the "drift-ignore:" lines of the result are not the original ones'
    return None


def refuse(outcome, code, detail=""):
    outcome["status"] = "refused"
    outcome["reason"] = (code, detail)


def static_refusals(layout, keys):
    """{key: (code, detail)} for every key of "keys" whose deletion would leave the settings
    pointing at nothing, or at a place this tool cannot edit. Decided on the whole set together: two
    models that are each one of a cascade's two targets are not deletable one after the other."""
    surviving = {entry["name"] for entry in layout["entries"] if entry["key"] not in keys}
    owners = {}
    for entry in layout["entries"]:
        if entry["key"] in keys and isinstance(entry["name"], str) and entry["name"] not in surviving:
            owners.setdefault(entry["name"], set()).add(entry["key"])
    found = {}
    for entry in layout["commented"]:
        if entry["key"] in keys and entry["continues"]:
            found.setdefault(entry["key"], (
                "unlocated", "the commented-out entry at line %d goes on after a bare # line, "
                "which cannot be told from prose" % (entry["start"] + 1)))

    def refuse_name(name, code, detail):
        for key in owners[name]:
            found.setdefault(key, (code, detail))

    for reference in layout["references"]:
        name = reference["name"]
        if name not in owners:
            continue
        if reference["role"] == "source":
            refuse_name(name, "source", place(reference["group"]))
        elif reference["role"] == "alias":
            refuse_name(name, "alias", '"%s"' % reference["group"][1])
        elif not reference["editable"]:
            refuse_name(name, "form", place(reference["group"]))
    for group, members in layout["groups"].items():
        gone = [member for member in members if member["name"] in owners]
        if gone and len(gone) == len(members):
            for member in gone:
                refuse_name(member["name"], "emptied", place(group))
    for name in owners:
        if layout["strays"].get(name):
            refuse_name(name, "stray", str(layout["strays"][name][0]))
    # A cascade that is left with nothing is judged for each set of keys, not on the union: the one
    # that holds the members of a single provider is empty for every set that leaves it out.
    for given, document in layout["keysets"]:
        for group, targets in router_orders(document).items():
            if targets and all(target in owners for target in targets):
                for target in targets:
                    refuse_name(target, "emptied", "%s, when only %s given" % (place(group),
                                                                               given_text(given)))
    return found


def banner_blocks(layout):
    """[(first, last)] of the comment blocks that open with a banner rule: the contiguous comment
    lines from a rule that follows a blank or a non-comment line, up to the first blank line, the
    first line that is no comment, or the first line of a commented-out entry. A banner that is
    closed by a second rule is one block with whatever prose follows it, and so is one that is not
    (the DeepSeek one), which is why a rule is not paired with the next."""
    lines = layout["lines"]
    blocks = []
    number = 0
    while number < len(lines):
        if BANNER_RULE.match(lines[number]) and (number == 0 or not is_comment(lines[number - 1])):
            last = number
            while last + 1 < len(lines) and is_comment(lines[last + 1]) \
                    and last + 1 not in layout["owner"]:
                last += 1
            blocks.append((number, last))
            number = last
        number += 1
    return blocks


# A page address as a comment cites it, with or without its scheme: a host with a dot, then a path. What stands in
# its path is the page's, never a mention of an entry.
PAGE_ADDRESS = re.compile(r"(?<![A-Za-z0-9_.@/-])(?:[A-Za-z][A-Za-z0-9+.-]*://)?[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+/[^\s\"'`)>\]]*")


@functools.lru_cache(maxsize=4096)
def without_page_addresses(text):
    """"text" with the page addresses it cites blanked out. Cached: a deletion reads one text for every name of
    the file."""
    return PAGE_ADDRESS.sub(" ", text)


class MentionPattern:
    """What mention_pattern gives: the compiled pattern of a token, applied to a text read without the page
    addresses it cites. Every reader of prose goes through it, so none has to remember to."""

    def __init__(self, token):
        self.token = token
        # A name that is a plain word is an ordinary word of prose until it is quoted or in backticks.
        quoted = r"(?<=[\"'`])" if token.isalpha() else ""
        after = r"(?=[\"'`])" if token.isalpha() else ""
        self.pattern = r"(?<![A-Za-z0-9_.-])%s%s%s(?![A-Za-z0-9_-]|[.:][A-Za-z0-9])" % (quoted, re.escape(token), after)
        self.compiled = re.compile(self.pattern)

    def search(self, text):
        # Most texts do not hold the token at all, and a substring test is far cheaper than a pattern.
        if self.token not in text:
            return None
        return self.compiled.search(without_page_addresses(text))

    def sub(self, replacement, text):
        return self.compiled.sub(replacement, without_page_addresses(text))


@functools.lru_cache(maxsize=None)
def mention_pattern(token):
    """A MentionPattern for "token" standing alone in prose: not inside a longer id, though the full stop or the
    colon that ends a clause does not make it part of one, and not inside a page address. Cached: a deletion
    asks it for every entry of the file, more names than the module "re" keeps compiled."""
    return MentionPattern(token)


def review_items(layout, accepted, notes, slot_names, position):
    """{key: [item]} of the places in the NEW file a person has to read after the deletions of
    "accepted", since a comment can say what is no longer so and no edit here could tell. Each
    item is {"line", "last", "first", "why", "subject"}, "why" being one of:

    left     prose above a deleted active entry that was not safe to delete with it (it names a
             model that stays, holds a "drift-ignore:" line, or an entry that stays has no comment
             of its own after it), left where it was
    kept     the reason over a run of commented-out entries some of which are gone, kept over the
             ones that stay: it may count them, or name one that is gone
    banner   a section heading, now over no entry at all
    mention  a comment line naming a deleted model_name or id, the "subject"

    "position" maps a kept line's index in the old file to its number in the new one."""
    lines = layout["lines"]
    old_index = {new: old for old, new in position.items()}
    items = {key: [] for key in accepted}
    pointed = set()

    def point(key, numbers, why, subject=None):
        spans = []
        for number in sorted(position[n] for n in numbers if n in position):
            if spans and number == spans[-1][1] + 1:
                spans[-1][1] = number
            else:
                spans.append([number, number])
        for first, last in spans:
            if pointed & set(range(first, last + 1)):
                continue
            pointed.update(range(first, last + 1))
            prose = [comment_content(lines[old_index[number]]) or ""
                     for number in range(first, last + 1)
                     if not BANNER_RULE.match(lines[old_index[number]])]
            items[key].append({"line": first, "last": last, "why": why, "subject": subject,
                               "first": next((text.strip() for text in prose
                                              if re.search(r"[A-Za-z]", text)), "")})

    for key in sorted(accepted):
        for group in notes[key]["left"]:
            point(key, group, "left")

    for run in layout["runs"]:
        members = [layout["commented"][index] for index in run]
        gone = [member for member in members if member["key"] in accepted]
        if gone and len(gone) < len(members):
            point(gone[0]["key"], comments_above(layout, members[0]["start"], members[-1]), "kept")

    blocks = banner_blocks(layout)
    for index, (first, last) in enumerate(blocks):
        until = blocks[index + 1][0] if index + 1 < len(blocks) else len(lines)
        section = [entry for entry in layout["entries"] if last < entry["start"] < until]
        if section and all(entry["key"] in accepted for entry in section):
            point(section[0]["key"], range(first, last + 1), "banner")

    # What each deleted model is called in prose: its provider-qualified id, its bare id unless a
    # surviving entry carries the same one (the same name at another provider is not a stale
    # mention), and its model_name unless a surviving entry carries that.
    survivors = [entry["model"] for entry in layout["entries"]
                 if entry["key"] not in accepted and isinstance(entry["model"], str)]
    names = {}
    for provider, identifier in accepted:
        called = [litellm_id(provider, identifier)[0]]
        if not any(mention_pattern(identifier).search(model) for model in survivors):
            called.append(identifier)
        called += [entry["name"] for entry in layout["entries"]
                   if entry["key"] == (provider, identifier) and entry["name"] in slot_names]
        names[(provider, identifier)] = [(token, mention_pattern(token))
                                         for token in dict.fromkeys(called)]
    for number in sorted(position):
        content = comment_content(lines[number])
        # A commented-out entry is YAML and not prose: its own "model:" naming the same id at another
        # provider says nothing that the deletion made false.
        if content is None or number in layout["owner"]:
            continue
        # A "drift-ignore:" line names the provider/id it sets aside, whose last part may be the id of a
        # model of another provider: only its reason is prose.
        ignored = DRIFT_IGNORE.match(content)
        if ignored:
            content = ignored.group("reason")
        for key in sorted(names):
            hit = next((token for token, pattern in names[key] if pattern.search(content)), None)
            if hit:
                point(key, [number], "mention", hit)
                break
    return items


def finished(layout, marks):
    """What "assemble" gives, with the rows of the "head" table written again from the cascades the
    deletion leaves, so that a router never stands for a model that is gone. The file keeps its
    line numbers: a row is replaced by a row."""
    text, kept = assemble(layout, marks)
    if layout["heads"]:
        text = rewrite_heads(text, layout["heads"])[0]
    return text, kept


def apply_removals(text, wanted):
    """Delete from "text" every entry the providers have retired that can be deleted without
    anybody's judgment. "wanted" is a list of (provider, id, kind). Returns (new_text, outcomes),
    one outcome per wanted item, in order: "status" is "applied" or "refused", and a refusal
    carries its "reason" -- a deletion that is not safe on its own terms is not made, and the
    finding stays where a person reads it. Nothing is written anywhere here."""
    # One outcome per (provider, id): a finding asked for twice is one deletion.
    wanted = list({(provider, identifier): (provider, identifier, kind)
                   for provider, identifier, kind in wanted}.values())
    outcomes = [{"provider": provider, "id": identifier, "kind": kind, "status": "refused",
                 "reason": None, "entries": [], "slots": [], "prose": [], "review": []}
                for provider, identifier, kind in wanted]
    by_key = {(o["provider"], o["id"]): o for o in outcomes}
    template, problems = read_template(text)
    layout, why = read_layout(text, template) if template else (None, problems[0])
    if layout is None:
        for outcome in outcomes:
            refuse(outcome, "unlocated", why)
        return text, outcomes

    accepted = set()
    for key, outcome in by_key.items():
        if layout["by_key"].get(key):
            accepted.add(key)
        else:
            refuse(outcome, "unlocated", "no entry of the file is attributed to it")
    while accepted:
        refusals = static_refusals(layout, accepted)
        if not refusals:
            break
        for key, (code, detail) in refusals.items():
            refuse(by_key[key], code, detail)
            accepted.discard(key)

    # What a Jinja block takes along is judged on each deletion alone, since it costs no render and
    # taken together two deletions can complete a block that neither completes by itself.
    alone = {}
    for key in sorted(accepted):
        alone[key] = plan_lines(layout, {key})[0]
        problem = jinja_refusal(layout, alone[key])
        if problem:
            refuse(by_key[key], "verification", problem)
            accepted.discard(key)

    original = (template, problems, layout)

    def together():
        """(notes, slot_names, new_text, kept, problem) of the deletion of "accepted"."""
        marks, notes, slot_names = plan_lines(layout, accepted)
        new_text, kept = finished(layout, marks)
        problem = jinja_refusal(layout, marks) or verify_removal(text, accepted, new_text, original)
        return notes, slot_names, new_text, kept, problem

    # Reading a deletion back renders the file for every set of keys, and that is where the time
    # goes, so the deletions are verified together first, which is one reading. Only when that fails
    # is each tried alone, and read back: what fails does so under its own name, and the others
    # still go through.
    if not accepted:
        return text, outcomes
    notes, slot_names, new_text, kept, problem = together()
    if problem:
        alone_refused = False
        for key in sorted(accepted):
            single = verify_removal(text, {key}, finished(layout, alone[key])[0], original)
            if single:
                refuse(by_key[key], "verification", single)
                accepted.discard(key)
                alone_refused = True
        if not accepted:
            return text, outcomes
        # The survivors are read again only when they are not the set that has just failed.
        if alone_refused:
            notes, slot_names, new_text, kept, problem = together()
        if problem:
            for key in accepted:
                refuse(by_key[key], "verification", "taken together, " + problem)
            return text, outcomes
    # Positions in the new file, for the places a person is asked to look at.
    position = {number: index + 1 for index, number in enumerate(kept)}
    reviews = review_items(layout, accepted, notes, slot_names, position)
    for key in accepted:
        outcome = by_key[key]
        outcome["status"] = "applied"
        outcome.update({name: notes[key][name] for name in ("entries", "slots", "prose")})
        outcome["review"] = reviews[key]
    return new_text, outcomes


# A catalogue that omits MORE than this share of the ids the file holds for its provider, and at
# least this many of them, is not believed either: a key that sees another tier, a truncated page or
# a provider in the middle of an incident all answer 200 with a short list, and a short list is
# exactly what a mass retirement looks like. Such a run is a person's to read, in the summary.
IMPLAUSIBLE_SHARE = 0.5
IMPLAUSIBLE_FLOOR = 3


def refused_outcome(report, finding, code, detail=""):
    return {"provider": report["name"], "id": finding["id"], "kind": finding["kind"],
            "status": "refused", "reason": (code, detail), "entries": [], "slots": [],
            "prose": [], "review": []}


def apply_to_result(text, result):
    """Apply the RETIRED and GONE findings of "result" to "text". Each finding gets a "removal"
    outcome, and the new text is returned. A provider whose catalogue lists nothing is not believed:
    a fetch that answers 200 with an empty list is a failed read, not a provider with no model. Nor
    is one whose catalogue omits most of what the file holds for it (IMPLAUSIBLE_SHARE)."""
    wanted = []
    for report in result["providers"]:
        deletable = [finding for finding in report["findings"]
                     if finding["kind"] in ("retired", "gone")]
        omitted = len({finding["id"] for finding in deletable})
        implausible = (omitted >= IMPLAUSIBLE_FLOOR
                       and omitted > IMPLAUSIBLE_SHARE * report.get("known", 0))
        for finding in deletable:
            if report.get("members") == 0:
                finding["removal"] = refused_outcome(report, finding, "empty")
            elif implausible:
                finding["removal"] = refused_outcome(report, finding, "implausible",
                                                     (omitted, report["known"]))
            elif finding.get("unconfirmed"):
                finding["removal"] = refused_outcome(report, finding, "unconfirmed",
                                                     finding["unconfirmed"])
            else:
                wanted.append((report["name"], finding["id"], finding["kind"]))
    new_text, outcomes = apply_removals(text, wanted)
    by_key = {(outcome["provider"], outcome["id"]): outcome for outcome in outcomes}
    for report in result["providers"]:
        for finding in report["findings"]:
            if (report["name"], finding["id"]) in by_key and "removal" not in finding:
                finding["removal"] = by_key[(report["name"], finding["id"])]
    result["removals"] = {
        "outcomes": [finding["removal"] for report in result["providers"]
                     for finding in report["findings"] if "removal" in finding],
        "changed": new_text != text,
        "heads": changed_heads(text, new_text),
    }
    return new_text


# The files that name entries of the template besides it hold lines that speak of one entry alone, which a deletion takes
# with the entry, each whole and nothing else of them: in docs/ROUTING.md, a row of any table that names deleted entries
# and no other; in the router contracts, the mapping of a deleted entry under "models:" or "speech:" with every line
# under it, and an item of a list of "routers:" or "placements:" whose own entry is a deleted one ("- name",
# "- {entry: name, ...}", "- entry: name" with the lines under it), with the key of a router of "placements:" whose
# every item goes; and in check_compose_template.py, the declaration of a deleted entry in LITELLM_CALLED_BY_NAME and
# its row of LITELLM_WINDOW_UNPUBLISHED. A line that names a deleted entry and is none of those -- the placement of an
# entry that stays, written "after:" the deleted one, a row that names an entry that stays too -- is prose: it stays,
# and is listed for a person to read. The job of the workflow that writes, and the gate that merges, hold the three
# files to that (the "companion guard" both carry).
COMPANION_PATHS = {"routing": "docs/ROUTING.md", "contracts": ".github/LiteLLM_router_contracts.yaml",
                   "compose": ".github/scripts/check_compose_template.py"}
ENTRY_HEADER = re.compile(r"^[ \t]*(?:#[ \t]*)?-[ \t]+model_name:[ \t]*(\S+)[ \t]*$", re.M)
COMPANION_NAME = r"[A-Za-z0-9][A-Za-z0-9._-]*"
CONTRACT_MAPPING = re.compile(r"  (%s):(?:[ \t].*)?" % COMPANION_NAME)
CONTRACT_MAPPING_BODY = "    "
CONTRACT_MAPPING_SECTIONS = ("models", "speech")
CONTRACT_ITEM = re.compile(r"( *)-[ \t]+(?:\{[ \t]*entry:[ \t]*(%s)[ \t]*[,}].*|entry:[ \t]*(%s)(?:[ \t]+#.*)?[ \t]*|"
                           r"(%s)(?:[ \t]+#.*)?[ \t]*)" % ((COMPANION_NAME,) * 3))
CONTRACT_ITEM_SECTIONS = ("routers", "placements")
CONTRACT_ROUTER = re.compile(r"  (%s):[ \t]*" % COMPANION_NAME)
CALLED_BY_NAME_ITEM = re.compile(r'    "(%s)":(?:[ \t].*)?' % COMPANION_NAME)
YAML_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


@functools.lru_cache(maxsize=4)
def entry_header_names(text):
    """The names of the entries a template writes, active or commented out, read as written. Cached: a deletion of each
    entry in turn asks it of the same template."""
    return frozenset(ENTRY_HEADER.findall(text))


def line_indent(line):
    """How many spaces "line" starts with."""
    return len(line) - len(line.lstrip(" "))


# The characters a name is not read inside of, before it and after it, as mention_pattern reads one.
MENTION_BEFORE = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.-")
MENTION_AFTER = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-")
MENTION_AFTER_PUNCTUATION = frozenset(".:")
MENTION_ALPHANUMERIC = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789")
# What has to stand on both sides of a name that is a plain word, for it to be a name and not a word of prose.
MENTION_QUOTES = frozenset("\"'`")


@functools.lru_cache(maxsize=16)
def line_mentions(text, names):
    """{line index: frozenset of the names among "names" the line names}, of the lines of "text" that name one, a name
    read as mention_pattern reads it. Cached: a deletion of each entry in turn asks it of the same files."""
    starts = [0] + [match.end() for match in re.finditer("\n", text)]
    # Blanked to the same length, so that a position still tells its line.
    text = PAGE_ADDRESS.sub(lambda match: " " * len(match.group()), text)
    found = collections.defaultdict(set)
    for name in names:
        position = text.find(name)
        while position != -1:
            end = position + len(name)
            if name.isalpha():
                named = position and text[position - 1] in MENTION_QUOTES and text[end:end + 1] in MENTION_QUOTES
            else:
                named = not (position and text[position - 1] in MENTION_BEFORE) and not (
                    end < len(text) and (text[end] in MENTION_AFTER or (
                        text[end] in MENTION_AFTER_PUNCTUATION and text[end + 1:end + 2] in MENTION_ALPHANUMERIC)))
            if named:
                found[bisect.bisect_right(starts, position) - 1].add(name)
            position = text.find(name, position + 1)
    return {number: frozenset(named) for number, named in found.items()}


@functools.lru_cache(maxsize=16)
def contract_units(text):
    """[unit] of the lines of the router contracts that speak of one entry alone, each {"first", "last", "subject",
    "kind", "parent"}: a "mapping", an entry's key under "models:" or "speech:" with the lines under it that start with
    four spaces, or an "item" of a list of "routers:" or "placements:" whose own entry is "subject", with the lines under
    it indented further than its dash, "parent" being the line the list hangs from. No unit holds another."""
    lines = text.split("\n")
    units, number, section = [], 0, None
    while number < len(lines):
        line = lines[number]
        if re.match(r"[A-Za-z_]", line):
            section = line.split(":", 1)[0]
        head = CONTRACT_MAPPING.fullmatch(line) if section in CONTRACT_MAPPING_SECTIONS else None
        item = CONTRACT_ITEM.fullmatch(line) if section in CONTRACT_ITEM_SECTIONS else None
        last, unit = number, None
        if head:
            while last + 1 < len(lines) and lines[last + 1].startswith(CONTRACT_MAPPING_BODY):
                last += 1
            unit = {"first": number, "last": last, "subject": head.group(1), "kind": "mapping", "parent": None}
        elif item:
            dash = len(item.group(1))
            while last + 1 < len(lines) and lines[last + 1].strip() and line_indent(lines[last + 1]) > dash:
                last += 1
            parent = number - 1
            while parent >= 0 and (not lines[parent].strip() or lines[parent].lstrip().startswith("#")
                                   or line_indent(lines[parent]) >= dash):
                parent -= 1
            unit = {"first": number, "last": last, "subject": item.group(2) or item.group(3) or item.group(4),
                    "kind": "item", "parent": parent}
        if unit:
            units.append(unit)
        number = last + 1
    return tuple(units)


PLACEMENT_ANCHOR = re.compile(r"[ \t]+after:[ \t]*(%s)" % COMPANION_NAME)


def placement_anchors(contracts_text):
    """{line index: name} of the router contracts' lines that place one entry after another: "after: <name>" alone on
    its line, in an item of "placements:" whose own entry is another."""
    lines, sections, section = contracts_text.split("\n"), [], None
    for line in lines:
        if re.match(r"[A-Za-z_]", line):
            section = line.split(":", 1)[0]
        sections.append(section)
    anchors = {}
    for unit in contract_units(contracts_text):
        if unit["kind"] != "item" or sections[unit["first"]] != "placements":
            continue
        for number in range(unit["first"] + 1, unit["last"] + 1):
            anchor = PLACEMENT_ANCHOR.fullmatch(lines[number])
            if anchor and anchor.group(1) != unit["subject"]:
                anchors[number] = anchor.group(1)
    return anchors


def contract_taken(contracts_text, gone):
    """({line index}, [first line of each key or item]) of what a deletion of the entries "gone" takes out of the router
    contracts: the units of those entries, bar the items of a list that would be left with none, which all stay, unless
    the list is a router's of "placements:" and holds nothing else, whose key then goes too, as long as another router
    stays there."""
    lines = contracts_text.split("\n")
    units, siblings, routers, by_subject = contract_structure(contracts_text)
    taken, firsts, emptied = set(), [], set()
    for unit in sorted((unit for name in gone for unit in by_subject.get(name, ())), key=lambda unit: unit["first"]):
        if unit["kind"] == "item" and all(each["subject"] in gone for each in siblings[unit["parent"]]):
            emptied.add(unit["parent"])
            continue
        taken.update(range(unit["first"], unit["last"] + 1))
        firsts.append(unit["first"])
    for parent in sorted(emptied & routers):
        last = parent
        while last + 1 < len(lines) and lines[last + 1].strip() and line_indent(lines[last + 1]) > 2:
            last += 1
        held = set().union(*(range(each["first"], each["last"] + 1) for each in siblings[parent]))
        if held == set(range(parent + 1, last + 1)) and routers - emptied:
            taken.update(range(parent, last + 1))
            firsts.append(parent)
    return taken, sorted(firsts)


@functools.lru_cache(maxsize=16)
def contract_structure(contracts_text):
    """(units, {parent: [item]}, {line of a router of "placements:"}, {subject: [unit]}) of the router contracts."""
    lines = contracts_text.split("\n")
    units = contract_units(contracts_text)
    siblings, by_subject = collections.defaultdict(list), collections.defaultdict(list)
    for unit in units:
        by_subject[unit["subject"]].append(unit)
        if unit["kind"] == "item":
            siblings[unit["parent"]].append(unit)
    routers, section = set(), None
    for number, line in enumerate(lines):
        if re.match(r"[A-Za-z_]", line):
            section = line.split(":", 1)[0]
        elif section == "placements" and CONTRACT_ROUTER.fullmatch(line):
            routers.add(number)
    return units, siblings, routers, by_subject


@functools.lru_cache(maxsize=16)
def contract_document(contracts_text):
    """({line index: path}, the document) of the router contracts: the path, in the loaded document, of the outermost
    key or list item that starts on each line."""
    paths = {}

    def walk(node, path):
        if isinstance(node, yaml.MappingNode):
            for key, value in node.value:
                paths.setdefault(key.start_mark.line, path + (key.value,))
                walk(value, path + (key.value,))
        elif isinstance(node, yaml.SequenceNode):
            for index, value in enumerate(node.value):
                paths.setdefault(value.start_mark.line, path + (index,))
                walk(value, path + (index,))

    walk(yaml.compose(contracts_text, Loader=YAML_LOADER), ())
    return paths, yaml.load(contracts_text, Loader=YAML_LOADER)


def contract_read_back(lines, taken, document, paths):
    """Whether the router contracts, whose "lines" load as "document", read once the lines "taken" are out as
    "document" without the keys and the items at "paths" and nothing else. Only the top-level sections that lose lines
    are loaded again: the others are the same lines."""
    sections, current = collections.defaultdict(list), None
    for number, line in enumerate(lines):
        if re.match(r"[A-Za-z_]", line):
            current = line.split(":", 1)[0]
        if number not in taken:
            sections[current].append(line)
    for section in sorted({path[0] for path in paths}):
        try:
            loaded = yaml.load("\n".join(sections[section]), Loader=YAML_LOADER)
        except yaml.YAMLError:
            return False
        if not isinstance(loaded, dict) or list(loaded) != [section] or loaded[section] != pruned(
                document.get(section), {path[1:] for path in paths if path[0] == section}):
            return False
    return True


def pruned(document, paths):
    """"document" without the keys and the list items at "paths", what is left shared with it."""
    if not paths:
        return document
    here = {path[0] for path in paths if len(path) == 1}
    under = collections.defaultdict(set)
    for path in paths:
        if len(path) > 1:
            under[path[0]].add(path[1:])
    if isinstance(document, dict):
        return {key: pruned(value, under.get(key)) for key, value in document.items() if key not in here}
    return [pruned(value, under.get(index)) for index, value in enumerate(document) if index not in here]


def compose_tables():
    """The opening lines of the two tables of check_compose_template.py a deletion takes the rows of a deleted entry out
    of: the entries called by name, and the windows their provider publishes none of."""
    return (NAMED_TABLE_OPEN, WINDOW_TABLE_OPEN)


def called_by_name_table(compose_text, opening=None):
    """(first, last) line indices of the table of check_compose_template.py that "opening" opens (LITELLM_CALLED_BY_NAME
    by default), from the line that opens it to the first bare "}" after it, or None."""
    lines = compose_text.split("\n")
    start = next((number for number, line in enumerate(lines) if line == (opening or NAMED_TABLE_OPEN)), None)
    close = None if start is None else next(
        (number for number in range(start + 1, len(lines)) if lines[number] == WINDOW_TABLE_CLOSE), None)
    return None if close is None else (start, close)


@functools.lru_cache(maxsize=16)
def called_by_name_units(compose_text, opening=None):
    """[unit] of the rows of the table "opening" opens, each {"first", "last", "subject"}: its line, four spaces
    and the quoted name, and the lines under it indented further."""
    table = called_by_name_table(compose_text, opening)
    if table is None:
        return ()
    lines, units, number = compose_text.split("\n"), [], table[0] + 1
    while number < table[1]:
        last = number
        while last + 1 < table[1] and lines[last + 1].strip() and line_indent(lines[last + 1]) > 4:
            last += 1
        head = CALLED_BY_NAME_ITEM.fullmatch(lines[number])
        if head:
            units.append({"first": number, "last": last, "subject": head.group(1)})
        number = last + 1
    return tuple(units)


def called_by_name_pairs(compose_text, opening=None):
    """[(name or None, the item as Python reads it)] of the table "opening" opens, or None where it cannot be read."""
    table = called_by_name_table(compose_text, opening)
    if table is None:
        return None
    try:
        node = ast.parse("\n".join(compose_text.split("\n")[table[0]:table[1] + 1])).body[0].value
    except (SyntaxError, IndexError, AttributeError):
        return None
    if not isinstance(node, ast.Dict):
        return None
    return [(key.value if isinstance(key, ast.Constant) else None, ast.dump(key) if key else None, ast.dump(value))
            for key, value in zip(node.keys, node.values)]


def companion_taken(kind, body, names, gone):
    """({line index}, {name}) of what a deletion of the entries "gone" takes out of "body", the file COMPANION_PATHS
    gives for "kind", "names" being every entry of the template before it: its lines, and the entries they were
    taken for. Each is read back, and a file that does not read as itself less those entries' lines alone loses none."""
    lines = body.split("\n")
    taken, subjects = set(), set()
    if kind == "routing":
        for number, named in line_mentions(body, names).items():
            if lines[number].startswith("|") and named <= gone:
                taken.add(number)
                subjects |= named
        return taken, subjects
    if kind == "contracts":
        taken, firsts = contract_taken(body, gone)
        if not taken:
            return set(), set()
        try:
            paths, document = contract_document(body)
        except yaml.YAMLError:
            return set(), set()
        if any(first not in paths for first in firsts) or not contract_read_back(lines, taken, document,
                                                                               [paths[first] for first in firsts]):
            return set(), set()
        units = {unit["first"]: unit for unit in contract_units(body)}
        return taken, {unit["subject"] for first, unit in units.items() if first in taken}
    # Each table stands or falls alone: one that cannot be read back loses no row.
    for opening in compose_tables():
        units = [unit for unit in called_by_name_units(body, opening) if unit["subject"] in gone]
        rows = {number for unit in units for number in range(unit["first"], unit["last"] + 1)}
        if not rows:
            continue
        pairs = called_by_name_pairs(body, opening)
        new_pairs = called_by_name_pairs("\n".join(line for number, line in enumerate(lines) if number not in rows),
                                         opening)
        subject = {unit["subject"] for unit in units}
        if pairs is None or new_pairs != [pair for pair in pairs if pair[0] not in subject]:
            continue
        taken |= rows
        subjects |= subject
    return taken, subjects


def deletion_companions(text, new_text, routing_text, contracts_text, compose_text=None):
    """{"routing", "contracts", "compose", "mentions", "removed"} of a deletion: each of the three files of
    COMPANION_PATHS without the lines of the entries "new_text" no longer has (None where the file is not given), the
    names of the entries each lost lines for, and the lines that name such an entry still, read back from the files as
    the deletion leaves them (of check_compose_template.py, those of LITELLM_CALLED_BY_NAME and of
    LITELLM_WINDOW_UNPUBLISHED), each
    {"file", "line", "first", "subject"}: what a person reads."""
    names = frozenset(entry_header_names(text))
    gone = frozenset(names - entry_header_names(new_text))
    out = {"routing": None, "contracts": None, "compose": None, "mentions": [],
           "removed": {kind: [] for kind in COMPANION_PATHS}}
    for kind, body in (("routing", routing_text), ("contracts", contracts_text), ("compose", compose_text)):
        if body is None:
            continue
        taken, subjects = companion_taken(kind, body, names, gone) if gone else (set(), set())
        lines = body.split("\n")
        out[kind] = "\n".join(line for number, line in enumerate(lines) if number not in taken)
        out["removed"][kind] = sorted(subjects & gone)
        read = range(len(lines))
        if kind == "compose":
            tables = [called_by_name_table(body, opening) for opening in compose_tables()]
            read = {number for table in tables if table for number in range(table[0], table[1] + 1)}
        before = sorted(taken)
        named_lines = line_mentions(body, names)
        for number in sorted(number for number, named in named_lines.items() if named & gone):
            named = named_lines[number] & gone
            if number in read and number not in taken:
                out["mentions"].append({"file": COMPANION_PATHS[kind],
                                        "line": number - bisect.bisect_left(before, number) + 1,
                                        "first": lines[number].strip()[:100], "subject": min(named)})
    return out


# ------------------------------------------------------------------------------------------------
# What a deletion would leave for a person to read, one entry at a time
# ------------------------------------------------------------------------------------------------
# The deletion pull request merges itself only when its body leaves nothing under "À relire", and what lands there is
# what review_items and deletion_companions find: a comment that speaks of another entry than the one below it, and a
# line of a companion file that names a deleted entry and is none of its own (a placement written "after:" it, a row
# that also names an entry that stays). So the offline check deletes every entry in turn, with the very code the run
# deletes with, and refuses the file wherever that leaves something to read, bar the cross-references of
# CROSS_REFERENCE_FORMS and the "after:" line of another entry's placement, which is a person's decision rather than a
# line written wrong: the deletion still lists it, so that a person decides it again. Nothing is rendered: what a
# person is asked to read depends on the lines of the files alone.
LONE_DELETION_WHY = {
    "left": "stays above where the entry was, since it names an entry that stays, holds a \"drift-ignore:\" line or "
            "may describe the entry after it",
    "kept": "is the reason of a run of commented-out entries, kept over the ones that stay",
    "banner": "is a section banner left over no entry",
    "mention": "names %s",
}


def comment_block(layout, number):
    """The comment lines around line "number", none of them a commented-out entry: the prose it belongs to."""
    lines, owner = layout["lines"], layout["owner"]
    first = last = number
    while first > 0 and is_comment(lines[first - 1]) and first - 1 not in owner:
        first -= 1
    while last + 1 < len(lines) and is_comment(lines[last + 1]) and last + 1 not in owner:
        last += 1
    return range(first, last + 1)


def is_cross_reference(layout, number, token):
    """Whether the comment that line "number" belongs to names "token" in the forms of CROSS_REFERENCE_FORMS alone."""
    text = " ".join(comment_content(layout["lines"][each]).strip() for each in comment_block(layout, number))
    return not mention_pattern(token).search(without_cross_references(text, token))


def lone_deletion_problems(text, template, routing_text=None, contracts_text=None, compose_text=None):
    """[problem] of what the drift run would leave for a person to read if a provider retired any one model of
    "text", whose rendering read_template gave as "template": each model is deleted alone, by plan_lines and
    finished, and what review_items finds in the model list is a problem, bar the cross-references above, and so is
    every line of the companion files that deletion_companions leaves naming a deleted entry, bar the "after:" line
    of another entry's placement (placement_anchors), which the deletion pull request still lists under "À relire".
    The companion files are read only when given."""
    layout, why = read_layout(text, template, for_deletion=False)
    if layout is None:
        return ["the model list cannot be located for a deletion: %s" % why]
    problems = []
    for key in sorted(each for each in layout["by_key"] if each):
        marks, notes, slot_names = plan_lines(layout, {key})
        new_text, kept = finished(layout, marks)
        position = {number: index + 1 for index, number in enumerate(kept)}
        original = {new: old for old, new in position.items()}
        names = ", ".join(sorted({str(entry["name"]) for entry in layout["by_key"][key]}))
        deleting = "deleting %s (%s)" % (names, litellm_id(*key)[0])
        for item in review_items(layout, {key}, notes, slot_names, position)[key]:
            first, last = original[item["line"]], original[item["last"]]
            if item["why"] == "mention" and is_cross_reference(layout, first, item["subject"]):
                continue
            where = "line %d" % (first + 1) if first == last else "lines %d to %d" % (first + 1, last + 1)
            what = LONE_DELETION_WHY[item["why"]]
            problems.append("Model list, %s: %s, the comment there %s: %s" % (
                where, deleting, what % item["subject"] if "%s" in what else what, item["first"][:100]))
        companions, anchors = deletion_companions(text, new_text, routing_text, contracts_text, compose_text), None
        for mention in companions["mentions"]:
            if mention["file"] == COMPANION_PATHS["contracts"]:
                anchors = placement_anchors(companions["contracts"]) if anchors is None else anchors
                if anchors.get(mention["line"] - 1) == mention["subject"]:
                    continue
            problems.append("%s, line %d once the deletion has taken the lines of its entries: %s, the line there "
                            "names %s: %s" % (mention["file"], mention["line"], deleting, mention["subject"],
                                              mention["first"]))
    return problems


# ------------------------------------------------------------------------------------------------
# Correcting the sheets: edited text, read back, like the deletions
# ------------------------------------------------------------------------------------------------
# A line of "model_info" is rewritten only where it is a plain "max_input_tokens", "max_output_tokens" or
# "supports_vision" line of the entry, with its indentation, its spacing and its trailing comment kept, and
# only its value replaced. What takes more than that is left to a person, and said.
SHEET_MODEL_INFO = re.compile(r"[ \t]*model_info:[ \t]*(?:#.*)?")
SHEET_LINE = re.compile(r"(?P<lead>[ \t]+)(?P<field>max_input_tokens|max_output_tokens|supports_vision):"
                        r"(?P<gap>[ \t]+)(?P<value>[0-9]+|true|false)(?P<tail>(?:[ \t]+#.*)?[ \t]*)")
# What the sheets of one pull request carry at most: the rest stays in the summary, for the next run.
SHEETS_LIMIT = 150
SHEET_REFUSALS = {
    "unlocated": "l'entrée ou la ligne de sa fiche n'est pas là où ce workflow sait la lire",
    "jinja": "la ligne est écrite avec du Jinja, dont le résultat ne se lit pas dans le texte",
    "loop": "l'entrée est dans un bloc Jinja qui n'est pas un `if` (une boucle, par exemple), que le workflow ne réécrit pas",
    "branch": "l'entrée est dans la branche « else » ou « elif » d'un bloc Jinja, que le workflow ne réécrit pas",
    "conditional": "la ligne est dans un bloc Jinja de l'entrée, qui la rend conditionnelle",
    "form": "la ligne n'est pas de la forme `champ: valeur` (un nombre ou `true`/`false`) que ce workflow réécrit",
    "verification": "le fichier réécrit ne se relit pas comme l'original dont seules ces valeurs ont changé",
    "limit": "au-delà des corrections qu'une pull request porte, à une prochaine exécution",
}


def jinja_tags(line):
    """The names of the Jinja statements that open or continue a block on "line"."""
    return [match.group(2) for match in JINJA_TAG.finditer(JINJA_COMMENT.sub("", line)) if not match.group(1)]


def sheet_jinja_refusal(layout, entry, number):
    """None, or the refusal code for line "number" of "entry": it takes part in a Jinja construct whose effect
    the text does not show. An entry inside a plain "{% if %}" is the usual one and is edited like any other;
    one inside a loop, or in the "else" of a block, or a line that a block of the entry itself makes conditional,
    is not."""
    lines = layout["lines"]
    if number in layout["jinja_spanning"]:
        return "jinja"
    for block in layout["jinja"]:
        first, last = min(block), max(block)
        if not first <= number <= last:
            continue
        if first > entry["start"]:
            return "conditional"
        if "if" not in jinja_tags(lines[first]):
            return "loop"
        if any(tag in ("else", "elif") for each in block if first < each < entry["start"]
               for tag in jinja_tags(lines[each])):
            return "branch"
    return None


def locate_sheet_line(layout, entry, field):
    """(line number, None) of the line of "model_info" in "entry" that gives "field", or (None, (code, detail))."""
    lines = layout["lines"]
    dash = indentation(lines[entry["start"]])
    info = next((number for number in range(entry["start"] + 1, entry["end"])
                 if SHEET_MODEL_INFO.fullmatch(lines[number]) and indentation(lines[number]) > dash), None)
    if info is None:
        return None, ("unlocated", "no `model_info:` line of its own in the entry")
    block = []
    for number in range(info + 1, entry["end"]):
        line = lines[number]
        if not line.strip() or is_comment(line) or is_statement(line):
            continue
        if indentation(line) <= indentation(lines[info]):
            break
        block.append(number)
    child = indentation(lines[block[0]]) if block else None
    found = [number for number in block if re.match(r"[ \t]*%s[ \t]*:" % field, lines[number])]
    if len(found) != 1 or indentation(lines[found[0]]) != child:
        return None, ("unlocated", "the field is not written once, as a line of `model_info`")
    number = found[0]
    refusal = sheet_jinja_refusal(layout, entry, number)
    if refusal:
        return None, (refusal, "")
    return number, None


def sheet_ci_problem(item, field, value):
    """What "check_compose_template.py" will refuse once the sheet of the entry "item" says "value" for "field",
    as (kind, length): the length the entry sets, which a longest answer under it or a window not above it leaves
    unusable. None when the entry sets no length, or when it fits."""
    parameters = item.get("litellm_params") if isinstance(item, dict) else None
    parameters = parameters if isinstance(parameters, dict) else {}
    length = next((each for each in (parameters.get("max_tokens"), parameters.get("max_completion_tokens"))
                   if isinstance(each, int) and not isinstance(each, bool) and each > 0), None)
    if length is None or isinstance(value, bool):
        return None
    if field == "max_output_tokens" and length > value:
        return ("output", length)
    if field == "max_input_tokens" and length >= value:
        return ("window", length)
    return None


def verify_sheets(text, original, new_text, changes):
    """None when "new_text" is "text" with the value of each of "changes" ({"line", "name", "field", "value"})
    replaced on its own line and nothing else, and breaks no rule "text" did not already break; otherwise why
    not. "original" is (template, problems) of "text". Only lines with no Jinja in them are rewritten, so what
    the file renders for any set of provider keys differs by those values alone: the rendering with every key
    given is read back, and the lines are compared one by one."""
    template, problems = original
    before, after = text.splitlines(), new_text.splitlines()
    if len(before) != len(after):
        return "the result does not have the lines of the original"
    changed = [number for number, (old, new) in enumerate(zip(before, after)) if old != new]
    if changed != sorted(change["line"] for change in changes):
        return "the result differs from the original on other lines than the ones rewritten"
    if any("{" in before[number] or "}" in before[number] or "{" in after[number] or "}" in after[number]
           for number in changed):
        return "a line rewritten holds a Jinja delimiter"
    result, result_problems = read_template(new_text)
    if result is None:
        return "the result is not readable: %s" % result_problems[0]
    worse = collections.Counter(normalised(result_problems)) - collections.Counter(normalised(problems))
    if worse:
        return "the offline rules fail on the result: %s" % next(iter(worse))
    if jinja_balance(text) != jinja_balance(new_text):
        return "the Jinja blocks of the result are not those of the original"
    expected = copy.deepcopy(template["document"])
    for change in changes:
        info = next((item.get("model_info") for item in expected["model_list"]
                     if isinstance(item, dict) and item.get("model_name") == change["name"]), None)
        if not isinstance(info, dict):
            return "the entry %s has no model_info mapping to change" % change["name"]
        info[change["field"]] = change["value"]
    if expected != result["document"]:
        return "the result does not read back as the original with exactly these values changed"
    return None


def apply_sheets(text, differences):
    """Rewrite in "text" the value of each of "differences" (from sheet_differences) with the one its catalogue
    states. Returns (new_text, outcomes), one outcome per difference, in order: "status" is "applied" or
    "refused", a refusal carries its "reason" (a code of SHEET_REFUSALS and a detail), an applied one the "line"
    it rewrote, and "ci" says what "check_compose_template.py" will refuse on that entry once it is merged (see
    sheet_ci_problem). Only the one line of the entry's own "model_info" is edited, and a field the entry does
    not declare is never added. Each rewrite is read back alone, and all together, like a deletion: what does
    not read back as the original with those values changed is not made. Nothing is written anywhere here."""
    outcomes = [dict(difference, status="refused", reason=None, line=None, ci=None) for difference in differences]
    template, problems = read_template(text)
    layout, why = read_layout(text, template, for_deletion=False) if template else (None, problems[0])
    if layout is None:
        for outcome in outcomes:
            outcome["reason"] = ("unlocated", why)
        return text, outcomes
    by_name = {entry["name"]: entry for entry in layout["entries"] if entry["state"] == "active"}
    items = {item.get("model_name"): item for item in template["document"]["model_list"] if isinstance(item, dict)}
    raw = layout["raw"]
    planned = []
    for outcome in outcomes:
        entry = by_name.get(outcome["name"])
        if entry is None:
            outcome["reason"] = ("unlocated", "no entry of that name")
            continue
        number, reason = locate_sheet_line(layout, entry, outcome["field"])
        if reason:
            outcome["reason"] = reason
            continue
        line = layout["lines"][number]
        if "{" in line or "}" in line:
            outcome["reason"] = ("jinja", "")
            continue
        parsed = SHEET_LINE.fullmatch(line)
        if not parsed or parsed.group("field") != outcome["field"] or (
                (parsed.group("value") in ("true", "false")) != (outcome["field"] == "supports_vision")):
            outcome["reason"] = ("form", "")
            continue
        ending = raw[number][len(line):]
        if ending not in ("", "\n", "\r\n"):
            outcome["reason"] = ("form", "")
            continue
        value = sheet_value(outcome["listed"])
        rewritten = "%s%s:%s%s%s%s" % (parsed.group("lead"), outcome["field"], parsed.group("gap"), value,
                                      parsed.group("tail"), ending)
        planned.append((outcome, number, rewritten, {"line": number, "name": outcome["name"],
                                                     "field": outcome["field"], "value": outcome["listed"]}))

    def written(chosen):
        lines = list(raw)
        for _, number, rewritten, _ in chosen:
            lines[number] = rewritten
        return "".join(lines)

    kept = []
    for each in planned:
        problem = verify_sheets(text, (template, problems), written([each]), [each[3]])
        if problem:
            each[0]["reason"] = ("verification", problem)
        else:
            kept.append(each)
    if not kept:
        return text, outcomes
    new_text = written(kept)
    problem = verify_sheets(text, (template, problems), new_text, [each[3] for each in kept])
    if problem:
        for outcome, *_ in kept:
            outcome["reason"] = ("verification", "taken together, " + problem)
        return text, outcomes
    for outcome, number, _, _ in kept:
        outcome["status"], outcome["line"] = "applied", number + 1
        outcome["ci"] = sheet_ci_problem(items.get(outcome["name"]), outcome["field"], outcome["listed"])
    return new_text, outcomes


# ------------------------------------------------------------------------------------------------
# The renderings: the run's report in English, the summary, pull request and commit in the language
# the people who read each of them write in
# ------------------------------------------------------------------------------------------------

KINDS = ("retired", "gone", "notice", "back", "new")

PROVIDER_LABELS = {
    "openrouter": "OpenRouter", "cerebras": "Cerebras", "sambanova": "SambaNova",
    "gemini": "Gemini", "groq": "Groq", "mistral": "Mistral", "deepseek": "DeepSeek",
    "cloudflare": "Cloudflare",
    "kilo": "Kilo Gateway",
    "nvidia": "NVIDIA", "ovhcloud": "OVHcloud", "requesty": "Requesty", "zai": "Z AI", "centai": "Cent AI",
    "aionlabs": "Aion Labs", "vercel": "Vercel AI Gateway", "anthropic": "Anthropic", "voyageai": "Voyage AI", "axforge": "AxForge",
    "synap": "Synap", "bazaarlink": "BazaarLink", "meganova": "MegaNova", "typhoon": "Typhoon", "moondream": "Moondream", "sealion": "SEA-LION",
    "inpherio": "Inpherio",
}
# How a row of docs/ROUTING.md shows a provider: its badge alone, labelled with the display name of PROVIDER_DISPLAY_NAMES
# in generate_catalog.py and referenced by the provider's key there, then what is not part of the name in parentheses
# (every OpenRouter model of a row is ":free"). generate_catalog.py holds this table to its own.
PROVIDER_ROUTING_CELLS = {
    "openrouter": "![OpenRouter][badge-OpenRouter] (:free)", "cerebras": "![Cerebras][badge-Cerebras]",
    "sambanova": "![SambaNova][badge-SambaNova]", "gemini": "![Google Gemini][badge-Gemini]",
    "groq": "![Groq][badge-Groq]", "mistral": "![Mistral][badge-Mistral]", "deepseek": "![DeepSeek][badge-DeepSeek]",
    "cloudflare": "![Cloudflare Workers AI][badge-Cloudflare]", "kilo": "![Kilo Gateway][badge-Kilo]",
    "nvidia": "![NVIDIA][badge-NVIDIA]", "ovhcloud": "![OVHcloud AI Endpoints][badge-OVHcloud]",
    "requesty": "![Requesty][badge-Requesty]", "zai": "![Z AI][badge-Zai]", "centai": "![Cent AI][badge-Cent_AI]",
    "aionlabs": "![Aion Labs][badge-Aion_Labs]", "vercel": "![Vercel AI Gateway][badge-Vercel_AI_Gateway]",
    "anthropic": "![Anthropic][badge-Anthropic]", "voyageai": "![Voyage AI][badge-Voyage_AI]",
    "axforge": "![AxForge][badge-AxForge]", "synap": "![Synap][badge-Synap]",
    "bazaarlink": "![BazaarLink][badge-BazaarLink]", "meganova": "![MegaNova][badge-MegaNova]",
    "typhoon": "![Typhoon][badge-Typhoon]", "moondream": "![Moondream][badge-Moondream]",
    "sealion": "![SEA-LION][badge-SEA_LION]", "inpherio": "![Inpherio][badge-Inpherio]",
}
# GitHub refuses an issue or pull request body past 65536 characters, and the run's summary is held
# to the same size.
BODY_LIMIT = 60000
UNCARRIED_HEADING = "## Nouveaux modèles qu'aucun ajout ne porte"
UNPROPOSED_ELSEWHERE = (" La pull request des modèles à vérifier liste aussi ceux qu'aucun ajout ne "
                        "porte, quand cette exécution l'ouvre ou la réécrit.")


def notice_text(notice, french=False):
    what = notice.get("what")
    date = notice.get("date")
    replacement = notice.get("replacement")
    if what == "unlisted":
        if french:
            extra = (", et une entrée commentée n'est jamais interrogée" if notice.get("commented")
                     else ", et interroger le fournisseur sur ce modèle n'a pas tranché (%s)" % notice["probe"]
                     if notice.get("probe") else "")
            return "non listé ; %s%s : ce n'est pas un retrait" % (notice["reason"][1], extra)
        extra = (", and a commented-out entry is never asked about" if notice.get("commented")
                 else ", and asking the provider about the model could not settle it (%s)" % notice["probe"]
                 if notice.get("probe") else "")
        return "not listed; %s%s, so the absence is not a retirement" % (notice["reason"][0], extra)
    text = notice_head(what, date, french)
    if replacement:
        text += (", remplaçant désigné : `%s`" if french else ", replacement: %s") % replacement
    return text + sources_text(notice, french)


def notice_head(what, date, french=False):
    """What a notice says of a model, and the day where it has one: "expires on 2026-12-01"."""
    if french:
        text = {"expiration": "expiration annoncée", "deprecation": "déprécié",
                "inactive": "marqué inactif", "paid": "n'est plus gratuit",
                "credit": "gratuit seulement pour un compte qui a du crédit",
                "priced": "n'est plus à 0 $",
                "rare": "ne répond plus sans clé qu'une fois par mois ou par an"}.get(what, what)
        return text + (" (`%s`)" % date if date else "")
    text = {"expiration": "expires", "deprecation": "deprecated",
            "inactive": "listed as inactive", "paid": "no longer flagged free",
            "credit": "free only for an account in credit",
            "priced": "no longer priced at 0",
            "rare": "answers without a key only once a month or a year"}.get(what, what)
    return text + (" on %s" % date if date else "")


def sources_text(notice, french=False):
    """Which source said a retirement, and what the other one says of it, appended to the notice. A notice
    no map was ever asked about carries no "sources", and says nothing here."""
    sources = notice.get("sources")
    if not sources:
        return ""
    provider = notice["provider"]
    litellm = "la carte de LiteLLM" if french else "LiteLLM's map"
    silent = " n'en dit rien" if french else " says nothing of it"
    conflict = notice.get("conflict")
    if len(sources) == 2:
        if conflict:
            says = ("%s et %s divergent, voir l'avertissement" if french
                    else "%s and %s disagree, see the warning") % (provider, litellm)
        else:
            says = "%s %s %s" % (provider, "et" if french else "and", litellm)
    elif sources == ["provider"]:
        says = provider + (("%s %s" % (" ;" if french else ";", litellm + silent)) if notice["map_read"] else "")
    elif conflict:
        says = ("%s ; %s l'indique actif, voir l'avertissement" if french
                else "%s; %s lists it as active, see the warning") % (litellm, provider)
    elif notice["provider_read"]:
        says = "%s%s %s%s" % (litellm, " ;" if french else ";", provider, silent)
    else:
        says = "%s%s %s" % (litellm, " ;" if french else ";",
                            "le catalogue de %s n'a pas été lu" % provider if french
                            else "the %s catalogue was not read" % provider)
    text = " (%s)" % says
    if notice.get("commented"):
        text += " -- entrée commentée" if french else " -- commented-out entry"
    if notice.get("passed"):
        text += " -- cette date est dépassée" if french else " -- this date has passed"
    return text


def conflict_text(notice, french=False):
    """What a WARNING says of a notice whose sources disagree: both of them, and what each says."""
    provider = notice["provider"]
    litellm = notice_head("deprecation", notice["litellm_date"], french)
    if notice["conflict"] == "provider_active":
        if french:
            return ("les sources divergent : %s indique le modèle actif, non déprécié, la carte de LiteLLM le "
                    "dit %s ; la dépréciation est retenue" % (provider, litellm))
        return ("the sources disagree: %s lists the model as active, not deprecated, LiteLLM's map says it is %s; "
                "the deprecation is kept" % (provider, litellm))
    said = notice_head(notice["what"], notice["provider_date"], french)
    if french:
        return ("les sources divergent : %s dit %s, la carte de LiteLLM dit %s ; la date la plus proche, %s, "
                "est retenue" % (provider, said, litellm, "`%s`" % notice["date"]))
    return ("the sources disagree: %s says %s, LiteLLM's map says %s; the earliest date, %s, is kept"
            % (provider, said, litellm, notice["date"]))


# The providers whose entries are "openai/<id>" with the provider's "api_base", by the name the report gives them.
OPENAI_COMPATIBLE = {"sambanova": "SambaNova", "kilo": "Kilo Gateway", "ovhcloud": "OVHcloud",
                     "requesty": "Requesty", "centai": "Cent AI",
                     "aionlabs": "Aion Labs", "axforge": "AxForge", "synap": "Synap",
                     "bazaarlink": "BazaarLink", "meganova": "MegaNova", "typhoon": "Typhoon", "moondream": "Moondream", "sealion": "SEA-LION", "inpherio": "Inpherio"}


def litellm_id(provider, identifier):
    """The id as the file writes it in "model:"; the "openai/" ones need their provider named beside them."""
    if provider in OPENAI_COMPATIBLE:
        return "openai/%s" % identifier, " on %s" % OPENAI_COMPATIBLE[provider]
    return "%s/%s" % (LITELLM_PREFIXES.get(provider, provider), identifier), ""


def by_hand_text(usage, provider=None):
    """What a NEW model of a usage other than chat gets, in English: an entry the pull requests of additions
    write, or none when the run cannot tell what the model is or its router does not route to its provider."""
    mode = USAGE_MODES.get(usage)
    if (mode, provider) in UNCALLABLE_PAIRS:
        return "no entry is written: LiteLLM cannot call this kind of model for this provider (UNCALLABLE_PAIRS)"
    if provider and servable(provider, usage) and slot_refusal(provider, entry_usage(usage)):
        return "its entry is written by hand, with model_info.mode %s, and a slot its router does not route to" % mode
    if mode:
        return "its entry is proposed, with model_info.mode %s" % mode + (
            "" if usage in SERVED_USAGES else " (the gateway has no router or client for it yet)")
    if usage in CHAT_LIKE_USAGES:
        return "its entry is proposed as a chat one (the gateway has no client for this kind yet)"
    if usage in UNWRITTEN_USAGES:
        return "its entry is written by hand, if at all: no model_info.mode of LiteLLM fits it"
    if usage in SPECIALISED_USAGES:
        return ("its entry is proposed in the pull request of the models to verify, after an active entry of its provider, "
                "called by name and with no slot, until a reaction to its comment settles it: a specialised model stays out "
                "of the general cascades")
    return "its entry is written by hand, the kind of model being unknown"


def by_hand_reason(usage, provider=None):
    """The same, in French, as the reason no pull request of additions carries such a model."""
    if (USAGE_MODES.get(usage), provider) in UNCALLABLE_PAIRS:
        return ("LiteLLM ne sait pas appeler ce type de modèle chez ce fournisseur, donc l'entrée répondrait une erreur "
                "à chaque appel et n'est pas écrite (`UNCALLABLE_PAIRS` de `check_LiteLLM_model_drift.py`) : %s"
                % UNCALLABLE_PAIRS[(USAGE_MODES[usage], provider)])
    if usage in UNWRITTEN_USAGES:
        return "c'est %s : l'entrée s'écrit à la main, s'il y a lieu" % UNWRITTEN_USAGES[usage]
    if usage in SPECIALISED_USAGES:
        return ("c'est %s, d'après sa fiche ou son identifiant : un modèle spécialisé reste hors des cascades générales "
                "et dans la liste, et le workflow écrit son entrée, appelée par son nom, dans la pull request des modèles à "
                "vérifier, où une réaction la garde ou l'écarte, après une entrée active de son fournisseur et pour un "
                "modèle qui n'est ni payant ni impossible à appeler ; ici, une personne écrit son entrée, appelée par son "
                "nom (`LITELLM_CALLED_BY_NAME` de `check_compose_template.py` et la section des entrées appelées par leur "
                "nom de `docs/ROUTING.md`), "
                "ou la place dans le routeur de son type s'il en a un qui l'appelle par sa route" % SPECIALISED_USAGES[usage])
    return ("le workflow ne sait pas de quel type de modèle il s'agit (`%s`), donc quel `model_info.mode` écrire : "
            "l'entrée s'écrit à la main" % usage)


def sheet_value(value):
    """A sheet's figure as it is written in the file: a count as it is, a flag as YAML spells it."""
    return str(value).lower() if isinstance(value, bool) else str(value)


def sheets_section(result):
    """The differences between the sheets of the active entries and their catalogues, in French, for the summary:
    each entry with the field and both values, and, when the run proposes the corrections in a pull request, which
    of them it carries. Information only: it holds back nothing and fails nothing."""
    sheets = result.get("sheets") or []
    if not sheets:
        return []
    proposal = result.get("sheet_proposal")
    out = ["## Fiches qui diffèrent du catalogue", "",
           "Le `model_info` de ces entrées actives (`max_input_tokens`, `max_output_tokens`, `supports_vision`) "
           "ne dit pas ce que le catalogue de leur fournisseur publie du modèle. Seul un champ que les deux "
           "donnent est comparé. Cette section ne fait échouer ni l'exécution ni une pull request, et ne "
           "supprime rien."]
    if proposal is None:
        out[-1] += (" Rien n'est modifié : une personne vérifie sur la page du fournisseur, puis corrige la "
                    "fiche à la main avec la date de lecture.")
    else:
        link = branch_link(SHEETS_BRANCH)
        out[-1] += (" Le workflow propose %s dans une pull request à part%s, que rien ne fusionne seul : une "
                    "personne vérifie chaque valeur sur la page du fournisseur avant de la fusionner."
                    % (count_phrase(proposal["changes"], "correction", "corrections")
                       if proposal["changes"] else "aucune correction",
                       " ([la pull request](%s))" % link if link and proposal["changes"] else ""))
        if proposal["left"]:
            out[-1] += (" Les %d autres, qu'il n'a pas su réécrire, sont marquées ci-dessous : une personne les "
                        "corrige à la main, avec la date de lecture." % proposal["left"]
                        if proposal["changes"] else
                        " Il n'a su réécrire aucun de ces écarts, marqués ci-dessous : une personne les corrige à "
                        "la main, avec la date de lecture.")
    out.append("")
    lines = []
    for difference in sheets:
        line = ("- `%s` (`%s`%s) : `%s` vaut `%s` ici et `%s` au catalogue"
                % ((difference["name"],) + tuple(part.replace(" on ", " chez ") for part in litellm_id(
                    difference["provider"], difference["id"])) + (difference["field"], sheet_value(
                        difference["declared"]), sheet_value(difference["listed"]))))
        rewrite = difference.get("rewrite")
        if rewrite and rewrite["status"] == "applied":
            line += " -- dans la pull request"
            if rewrite["ci"]:
                line += ", où `check_compose_template.py` la refusera tant qu'une longueur n'est pas adaptée"
        elif rewrite:
            line += " -- à corriger à la main : %s" % SHEET_REFUSALS[rewrite["reason"][0]]
        lines.append(line)
    return out + capped(lines) + [""]


def removals_of(result, status):
    """[(report, finding)] of the RETIRED and GONE findings a run deleted, or left to a person."""
    return [(report, finding) for report in result["providers"] for finding in report["findings"]
            if finding.get("removal", {}).get("status") == status]


def render_text(result, config_name):
    out = ["LiteLLM model drift: %s against each provider's catalogue, %s"
           % (config_name, result["date"]), ""]
    if result["unreadable"]:
        out += ["ERROR: the file could not be read:"] + ["  " + p for p in result["rules"]]
        return "\n".join(out) + "\n"
    for report in result["providers"]:
        known = "%d active, %d commented-out id(s) here" % (report["active"], report["commented"])
        if report["status"] == "no key":
            unset = report["unset"]
            state = "not covered (no key): %s %s unset" % (" and ".join(unset), "are" if len(unset) > 1 else "is")
        elif report["status"] == "error":
            state = "ERROR, not read: %s" % report["error"]
        else:
            state = "read, %d model(s), %d candidate(s)" % (report["members"], report["candidates"])
            if report.get("unsafe"):
                state += ", %d id(s) of an unusual spelling left out" % report["unsafe"]
        out.append("%-11s %s; %s" % (report["name"], state, known))
    if result["unattributed"]:
        count = len(result["unattributed"])
        out.append("%-11s %d active entr%s of no catalogue read here: %s"
                   % ("(none)", count, "y" if count == 1 else "ies",
                      ", ".join(result["unattributed"])))
    ranking = result.get("rankings")
    if ranking:
        if ranking["status"] == "no key":
            state = "not covered (no key): %s is unset" % ranking["key"]
        elif ranking["status"] == "error":
            state = "ERROR, not read: %s" % ranking["error"]
        else:
            rows = result.get("ranked") or []
            state = ("read, %d model(s), %d of the %d NEW chat model(s) matched; source: Artificial "
                     "Analysis, %s" % (len(ranking["models"]), sum(1 for row in rows if row["model"]),
                                       len(rows), RANKING_SITE))
        out.append("%-11s %s" % ("rankings", state))
    arena = result.get("arena")
    if arena:
        out.append("%-11s %s" % ("lmarena", "read, %d model(s); source: LMArena, %s (%s)" % (len(arena["models"]), LMARENA_SITE, "CC BY 4.0")
                                 if arena["status"] == "read" else "ERROR, not read: %s" % arena.get("error", "")))
    speech = result.get("speech")
    if speech:
        out.append("%-11s %s" % ("speech", "read, %d transcription, %d speech, %d image and %d image-edit model(s); source: Artificial Analysis"
                                 % (len(speech["stt"]), len(speech["tts"]), len(speech["image"]), len(speech["image_edit"])) if speech["status"] == "read"
                                 else "not covered (no key): %s is unset" % RANKING_KEY if speech["status"] == "no key"
                                 else "ERROR, not read: %s" % speech.get("error", "")))
    relink = result.get("relink")
    if relink:
        out.append("%-11s %d link(s) written, %d doubtful match(es) left to a person" % ("relinking", relink["links"], relink["doubtful"]))
    litellm = result.get("litellm")
    if litellm:
        if litellm["status"] == "error":
            state = "ERROR, not read: %s" % litellm["error"]
        else:
            state = ("read, %d model(s), %d with a deprecation date, %d of the entries here matched; source: "
                     "LiteLLM, %s" % (len(litellm["members"]), len(litellm["dates"]), litellm["matched"],
                                      LITELLM_MAP_SITE))
        out.append("%-11s %s" % ("litellm", state))
    epoch = result.get("epoch")
    if epoch:
        if epoch["status"] == "error":
            state = "ERROR, not read: %s" % epoch["error"]
        else:
            state = "read, %d of the %d benchmark file(s) and %d model(s) of the capabilities index%s; source: %s, %s" % (
                len(epoch["files"]), len(EPOCH_FILES), len(epoch.get("eci") or {}),
                "".join(" (%s: %s)" % (key, reason) for key, reason in epoch["skipped"].items()),
                EPOCH_ATTRIBUTION, EPOCH_SITE)
        out.append("%-11s %s" % ("epoch", state))
    out.append("")

    labels = {
        "retired": "RETIRED  active here, no longer listed -- delete it and its cascade slots",
        "gone": "GONE     commented out here, no longer listed -- delete the commented-out entry",
        "notice": "NOTICE   marked for removal by the provider or by LiteLLM's map, or not listed by a catalogue that omits served models",
        "back": "BACK     commented out here, free again on OpenRouter or OVHcloud -- reconsider its reason",
        "new": "NEW      listed upstream, unknown here",
    }
    count = 0
    for kind in KINDS:
        lines = []
        for report in result["providers"]:
            for finding in report["findings"]:
                if finding["kind"] != kind:
                    continue
                line = "  %s%s" % litellm_id(report["name"], finding["id"])
                if finding.get("names"):
                    line += " (%s)" % ", ".join(str(name) for name in finding["names"])
                if kind == "notice":
                    line += ": " + notice_text(finding["notice"])
                if kind == "new":
                    line += (": free" if finding["free"]
                             else ": to examine, its free tier is not machine-readable")
                    line += " -- usage: " + finding["usage"]
                    if finding.get("run_only"):
                        line += ", no entry is written: LiteLLM reaches no %s model of this task (CLOUDFLARE_RUN_ONLY)" % (
                            PROVIDER_LABELS[report["name"]])
                    elif finding["usage"] != CHAT:
                        line += ", " + by_hand_text(finding["usage"], report["name"])
                removal = finding.get("removal")
                if removal and removal["status"] == "applied":
                    line += " -- DELETED from the file"
                elif removal:
                    line += " -- NOT DELETED, left to a person: " + refusal_text(removal)
                elif finding.get("unconfirmed"):
                    line += (" -- not confirmed by asking the provider for the model itself: "
                             + finding["unconfirmed"])
                lines.append(line)
        if lines:
            out += [labels[kind]] + lines + [""]
            count += len(lines)
    conflicts = deprecation_conflicts(result)
    if conflicts:
        out += ["WARNING  the sources of an announced retirement disagree -- the retirement is kept, on the earliest date"]
        for report, finding in conflicts:
            line = "  %s%s" % litellm_id(report["name"], finding["id"])
            if finding.get("names"):
                line += " (%s)" % ", ".join(str(name) for name in finding["names"])
            out.append(line + ": " + conflict_text(finding["notice"]))
        out.append("")
    served = [(report, finding) for report in result["providers"]
              for finding in report.get("served", ())]
    if served:
        out += ["SERVED   missing from the provider's list, yet it answers when asked for the model "
                "itself, or its provider's own page lists it free -- kept, nothing to delete"]
        for report, finding in served:
            line = "  %s%s" % litellm_id(report["name"], finding["id"])
            if finding.get("names"):
                line += " (%s)" % ", ".join(str(name) for name in finding["names"])
            out.append(line)
        out.append("")
    sheets = result.get("sheets") or []
    if sheets:
        out.append("SHEET    an active entry's model_info differs from what its provider's catalogue states -- "
                   "information only, nothing is changed or deleted")
        out += ["  %s (%s%s): %s: declared here %s, catalogue says %s"
                % ((difference["name"],) + litellm_id(difference["provider"], difference["id"])
                   + (difference["field"], sheet_value(difference["declared"]), sheet_value(difference["listed"])))
                for difference in sheets]
        out.append("")
    if result["rules"]:
        out.append("RULES    the file breaks the rules the offline mode holds it to")
        out += ["  " + problem for problem in result["rules"]] + [""]
        count += len(result["rules"])

    errors = sum(1 for report in result["providers"] if report["status"] == "error")
    uncovered = sum(1 for report in result["providers"] if report["status"] == "no key")
    summary = ("%d finding(s), %d provider(s) in error, %d not covered (no key)."
               % (count, errors, uncovered))
    if sheets:
        summary += " %d sheet difference(s), which are no finding." % len(sheets)
    if "removals" in result:
        summary += (" %d deletion(s) made, %d left to a person."
                    % (len(removals_of(result, "applied")), len(removals_of(result, "refused"))))
    out.append(summary)
    return "\n".join(out) + "\n"


def run_link():
    server = os.environ.get("GITHUB_SERVER_URL")
    repository = os.environ.get("GITHUB_REPOSITORY")
    run = os.environ.get("GITHUB_RUN_ID")
    if server and repository and run:
        return "%s/%s/actions/runs/%s" % (server, repository, run)
    return None


def pulls_link():
    """Where the deletion pull request is, found by its branch, which the workflow names in
    REMOVALS_BRANCH: the number is not known when the summary is written."""
    server = os.environ.get("GITHUB_SERVER_URL")
    repository = os.environ.get("GITHUB_REPOSITORY")
    branch = os.environ.get("REMOVALS_BRANCH")
    if server and repository and branch:
        return "%s/%s/pulls?q=is%%3Apr+is%%3Aopen+head%%3A%s" % (
            server, repository, urllib.parse.quote(branch, safe=""))
    return None


def capped(lines):
    if len(lines) <= MAX_LISTED:
        return lines
    return lines[:MAX_LISTED] + ["- … et %d de plus, voir le journal de l'exécution" %
                                 (len(lines) - MAX_LISTED)]


# What a NEW entry is modelled on. The model_name follows the file's own habit (the id, dots turned
# to dashes, the provider's name as a suffix where the provider's names carry one -- not Mistral's
# nor Gemini's, which only name the entries another provider's model is hosted by or a Gemma by it,
# and a name already taken gets the provider's name anyway), the key and the api_base are those
# most of the provider's existing entries use. Only a spelling the file itself
# could hold is copied: a snippet is something a person pastes, and the file is trusted more than
# a catalogue.
NAME_SUFFIXES = {"openrouter": "", "gemini": "", "groq": "-groq", "mistral": "",
                 "cerebras": "-cerebras", "sambanova": "-sambanova", "deepseek": "-direct",
                 "cloudflare": "-cloudflare", "kilo": "-kilo", "nvidia": "-nvidia", "zai": "-zai",
                 "ovhcloud": "-ovh", "requesty": "-requesty", "centai": "-cent-ai",
                 "aionlabs": "-aion-labs", "vercel": "-vercel", "anthropic": "-anthropic", "voyageai": "-voyage", "axforge": "-axforge", "synap": "-synap",
                 "bazaarlink": "-bazaarlink", "meganova": "-meganova", "typhoon": "-typhoon", "moondream": "-moondream", "sealion": "-sea-lion", "inpherio": "-inpherio"}
DEFAULT_BASES = {"sambanova": "https://api.sambanova.ai/v1", "kilo": "http://egress_relay:8080/kilo/api/v1",
                 "ovhcloud": "http://egress_relay:8080/ovhcloud/v1",
                 "requesty": "https://router.eu.requesty.ai/v1", "centai": "https://api.cent-ai.dev/v1",
                 "aionlabs": "https://api.aionlabs.ai/v1", "axforge": "https://api.axforge.ai/v1",
                 "synap": "https://synap402.com/v1", "bazaarlink": "https://api.bazaarlink.ai/v1",
                 "meganova": "https://api.meganova.ai/v1", "typhoon": "https://api.opentyphoon.ai/v1", "moondream": "https://api.moondream.ai/v1",
                 "sealion": "https://api.sea-lion.ai/v1", "inpherio": "https://inpherio.co.uk/v1"}
# The access group of an entry written for a provider whose models are kept out of "LLM" on purpose, and the one
# every other provider's entries are in. "check_compose_template.py" holds the template to the same table.
ACCESS_GROUPS = {"aionlabs": "Fiction"}
DEFAULT_ACCESS_GROUP = "LLM"
# The second group of every entry, what its provider does with the data sent to it, written after the first. The
# verdicts and their reasons are LITELLM_DATA_GROUPS of "check_compose_template.py", which holds the template to
# them, so an entry written here with the wrong one fails that check on the pull request that adds it. A provider
# whose terms were not read is "Public-Data-Only", which is also what a provider this table lacks gets.
DATA_GROUPS = {"gemini": "Private-Data", "mistral": "Private-Data", "cloudflare": "Private-Data",
               "aionlabs": "Private-Data", "ovhcloud": "Private-Data", "anthropic": "Private-Data", "axforge": "Private-Data",
               "openrouter": "Public-Data-Only", "groq": "Public-Data-Only", "deepseek": "Public-Data-Only",
               "zai": "Public-Data-Only", "requesty": "Public-Data-Only", "nvidia": "Public-Data-Only",
               "centai": "Public-Data-Only", "kilo": "Public-Data-Only", "cerebras": "Public-Data-Only",
               "sambanova": "Public-Data-Only", "vercel": "Public-Data-Only", "voyageai": "Public-Data-Only",
               "synap": "Public-Data-Only", "bazaarlink": "Public-Data-Only", "meganova": "Public-Data-Only", "typhoon": "Public-Data-Only", "moondream": "Public-Data-Only", "sealion": "Public-Data-Only", "inpherio": "Public-Data-Only"}
DEFAULT_DATA_GROUP = "Public-Data-Only"


# The specialised kinds that a router of their own holds: the model is written in the group of that router and given a slot
# in its cascade, and not called by name in "LLM". A role-play model of a provider that keeps only some of its models apart
# (MegaNova) is a member of the fiction router exactly as the compose check reads it.
SPECIALISED_GROUPS = {"role-play": "Fiction"}
SPECIALISED_ROUTERS = {"role-play": "fiction"}


def addition_group(provider, usage=CHAT, specialised=None):
    """The first group of an entry: the models kept out of "LLM" on purpose are in the group of their own
    whatever their mode, as check_compose_template.py holds them to, and any other is in the group of its
    usage."""
    return (ACCESS_GROUPS.get(provider) or SPECIALISED_GROUPS.get(specialised) or USAGE_GROUPS.get(usage)
            or DEFAULT_ACCESS_GROUP)


def access_groups(provider, usage=CHAT, specialised=None):
    """The groups of an entry written for this provider and usage, as the template writes them."""
    return [addition_group(provider, usage, specialised), DATA_GROUPS.get(provider, DEFAULT_DATA_GROUP)]


def access_groups_text(provider, usage=CHAT, specialised=None):
    return '["%s", "%s"]' % tuple(access_groups(provider, usage, specialised))


SAFE_CREDENTIAL = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
SAFE_BASE = re.compile(r"https?://[A-Za-z0-9._:/-]+")
# The gateways that need no key. Their entries carry a literal marker for "api_key", which LiteLLM sends as
# a bearer token. Kilo's gateway refuses it with a 401, so its entries blank the Authorization header with
# "extra_headers": an entry written without it fails at run time, behind a cascade that hides the failure.
# OVHcloud's endpoint refuses an empty header as well, and its entries go through the relay of the compose file,
# which drops the header, so they carry none of their own. Their names are the model's and the gateway's
# ("beam-kilo"), where ":free" is no word of the name.
KEYLESS_GATEWAYS = {"kilo", "ovhcloud"}
BLANKED_AUTHORIZATION_GATEWAYS = {"kilo"}
# The providers whose entries are named after the model and the provider ("hy4-flash-cent-ai"), the ":free" of an id
# being no word of the name: the keyless gateways', and the one reseller whose only free model is spelt so.
FREE_NOT_IN_NAME = KEYLESS_GATEWAYS | {"centai"}


def keyless_header_lines(indent):
    """The two lines that blank the Authorization header of an entry whose "api_key" is at "indent"."""
    return [indent + "extra_headers:", indent + '  Authorization: ""']


ADDITION_MARKER = re.compile(r"[a-z][a-z0-9-]{0,63}")


def provider_basis(entries, provider):
    keys = collections.Counter()
    bases = collections.Counter()
    # A keyless gateway's entry carries a literal marker as its "api_key", every other provider's entry
    # names the credential that holds its key.
    field = "api_key" if provider in KEYLESS_GATEWAYS else "credential"
    for entry in entries:
        attributed = attribute(entry["model"], entry["api_base"])
        if attributed and attributed[0] == provider:
            keys[entry[field]] += 1
            bases[entry["api_base"]] += 1
    safe = ADDITION_MARKER if provider in KEYLESS_GATEWAYS else SAFE_CREDENTIAL
    key = next((k for k, _ in keys.most_common() if isinstance(k, str) and safe.fullmatch(k)), None)
    base = bases.most_common(1)[0][0] if bases else DEFAULT_BASES.get(provider)
    if not (isinstance(base, str) and SAFE_BASE.fullmatch(base)):
        base = None
    # The entries of a provider do not all agree on the "api_base" (Gemini's Gemma ones have none):
    # the snippet gets the majority's, and the summary says the choice is open.
    return {"api_key": key, "api_base": base, "mixed": len(bases) > 1}  # the marker, or the credential's name


def name_stem(identifier):
    """The last segment of an id in the spelling of the file's names: lower case, dashes."""
    stem = identifier.split("/")[-1].lower().replace(":free", "-free")
    return re.sub(r"[^a-z0-9]+", "-", stem).strip("-") or "model"


def suffixed_stem(provider, stem):
    """The stem with the provider's suffix: OpenRouter's names end in "-free" for the ":free" of the id, and
    the other providers' get their own, FREE_NOT_IN_NAME's replacing the "-free" rather than following it."""
    if provider in FREE_NOT_IN_NAME:
        stem = re.sub(r"-free$", "", stem) or stem
        return stem + NAME_SUFFIXES.get(provider, "")
    return stem + ("" if stem.endswith("-free") else NAME_SUFFIXES.get(provider, ""))


def propose_name(provider, identifier, taken):
    name = suffixed_stem(provider, name_stem(identifier))
    for suffix in ("", "-" + provider, "-new"):
        if name + suffix not in taken:
            name += suffix
            break
    taken.add(name)
    return name


# What an entry carries so that its client makes one attempt and not three: the template's header says why, and
# check_compose_template.py refuses an entry without it. An "openai/" entry sets "max_retries: 0"; "nvidia_nim/" and
# "zai/" also list it in "allowed_openai_params", a workaround for LiteLLM dropping it for them.
NO_CLIENT_RETRIES = "max_retries: 0"
RETRIES_LET_THROUGH = 'allowed_openai_params: ["max_retries"]'
RETRIES_FILTERED_PREFIXES = ("nvidia_nim/", "zai/")


def client_retries_off(model, lead):
    """The lines that turn the client's own retries off, for a "model:" value that goes through one."""
    if model.startswith("openai/"):
        return [lead + NO_CLIENT_RETRIES]
    if model.startswith(RETRIES_FILTERED_PREFIXES):
        return [lead + NO_CLIENT_RETRIES, lead + RETRIES_LET_THROUGH]
    return []


def snippet(provider, identifier, basis, name):
    model = litellm_id(provider, identifier)[0]
    lines = ["  - model_name: %s" % name,
             "    model_info:",
             "      access_groups: %s" % access_groups_text(provider),
             "    litellm_params:",
             "      model: %s" % model] + client_retries_off(model, "      ")
    if basis["api_base"]:
        lines.append('      api_base: "%s"' % basis["api_base"])
    if provider in KEYLESS_GATEWAYS:
        lines.append('      api_key: "%s"' % (basis["api_key"] or "%s-no-key-needed" % provider))
        return lines + (keyless_header_lines("      ") if provider in BLANKED_AUTHORIZATION_GATEWAYS else [])
    lines.append('      litellm_credential_name: "%s"' % (basis["api_key"] or "%s-<ACCOUNT>" % provider))
    return lines


def figure_text(value):
    return "—" if value is None else "%.1f" % value


def place_text(router, place):
    if place.get("ineligible") == "slower":
        return ("`%s` : pas suggéré, plus lent que la liste (%s jetons par seconde contre %s pour %s, le plus "
                "lent des membres dont la vitesse est connue)"
                % (router, figure_text(place["speed"]), figure_text(place["slowest"][1]),
                   code_span(place["slowest"][0], 60)))
    if place.get("ineligible") == "model":
        return "`%s` : pas évalué : vitesse inconnue pour ce modèle, et ce routeur n'accepte pas un modèle sans elle" % router
    if place.get("ineligible") == "members":
        return ("`%s` : pas évalué : vitesse inconnue pour tous les membres de la liste, il n'y a aucune "
                "vitesse à laquelle comparer ce modèle" % router)
    label = RANKING_FIGURES[place["metric"]][0]
    if place["before"]:
        where = "avant %s (%s : %s contre %s pour ce modèle)" % (
            code_span(place["before"][0], 60), label, figure_text(place["before"][1]),
            figure_text(place["value"]))
    else:
        where = "après %s, le dernier classé (%s : %s contre %s pour ce modèle)" % (
            code_span(place["last"][0], 60), label, figure_text(place["last"][1]),
            figure_text(place["value"]))
    return "`%s` : %s, %d membre(s) classé(s) sur %d" % (router, where, place["ranked"], place["of"])


def ranking_caveat(ranking):
    """Where the figures come from and what a suggested place does not judge, in French: the summary
    and the addition pull requests both say it above the places they suggest."""
    return ("Chiffres lus le %s dans l'API gratuite d'Artificial Analysis, <%s> (source à citer ; "
            "ses « Terms of Use » et « Data Platform Terms » s'appliquent). Le rapprochement entre "
            "l'identifiant du fournisseur et le nom du classement est **approximatif** : chaque ligne "
            "est à vérifier avant d'en tirer une place. La place suggérée compare le chiffre "
            "qui compte pour le routeur (indice d'intelligence pour `pro`, `flash` et `code-agent`, "
            "indice de code pour `code`, vitesse pour `flash-lite`) à celui des membres déjà classés "
            "de sa liste. Pour `flash` et `flash-lite`, un modèle plus lent que le plus lent de ces "
            "membres n'a pas de place suggérée, et un modèle dont la vitesse est inconnue n'est pas "
            "évalué : une vitesse nulle est lue comme non mesurée. Elle ne juge pas le reste de "
            "l'éligibilité (la gratuité, les appels d'outils et le contexte pour `code-agent`, la "
            "variante d'effort de raisonnement sur laquelle un rapprochement peut tomber, comme "
            "« Gemini 4 Argon (High) ») ni la façon dont la liste regroupe aussi les modèles par "
            "fournisseur : ce n'est jamais une décision, et rien ne l'applique."
            % (ranking["date"], RANKING_SITE))


def ranking_section(result):
    """The table of figures of the NEW models and the place each would take, in French: a suggestion
    with its source and its day, whose every row is to be checked, and which nothing applies."""
    ranking = result.get("rankings")
    # A model an addition pull request carries is ranked there, beside its entry.
    rows = [row for row in result.get("ranked") or [] if not proposed(result, row["provider"], row["id"])]
    if not ranking or ranking["status"] != "read" or not rows:
        return []
    out = ["## Classement des nouveaux modèles", "", ranking_caveat(ranking), "",
           "| Modèle | Rapprochement | Intelligence | Code | Vitesse (jetons/s) | Prix mixte ($/M jetons) |",
           "| --- | --- | --- | --- | --- | --- |"]
    # The matched ones first, since they are the ones with figures to read.
    rows = sorted(rows, key=lambda row: row["model"] is None)
    unlisted, rows = len(rows) - min(len(rows), RANKING_LISTED), rows[:RANKING_LISTED]
    for row in rows:
        identifier, where = litellm_id(row["provider"], row["id"])
        name = "`%s`%s" % (safe_text(identifier, 120), where.replace(" on ", " chez "))
        model = row["model"]
        if model:
            out.append("| %s | %s, par %s : à vérifier | %s | %s | %s | %s |" % (
                name, safe_text(model["name"], 80), "l'identifiant" if row["how"] == "identifiant"
                else "le nom", figure_text(model["intelligence"]), figure_text(model["coding"]),
                figure_text(model["speed"]), figure_text(model["price"])))
        else:
            out.append("| %s | %s | — | — | — | — |" % (
                name, "plusieurs entrées portent ce nom, aucune retenue" if row["how"] == "ambigu"
                else "inconnu de la source"))
    out.append("")
    if unlisted:
        out += ["… et %d autre(s) nouveau(x) modèle(s) sans chiffres ici, à voir dans « Nouveaux modèles à "
                "examiner »." % unlisted, ""]
    places = []
    for row in rows:
        if row["places"]:
            identifier, where = litellm_id(row["provider"], row["id"])
            places.append(["- `%s`%s :" % (safe_text(identifier, 120), where.replace(" on ", " chez "))]
                          + ["  - " + place_text(router, row["places"][router])
                             for router, _ in RANKING_ROUTERS if router in row["places"]])
    if places:
        out += ["Places suggérées, routeur par routeur :", ""] + [line for block in places for line in block] + [""]
    return out


def render_summary(result, config_name, link=None):
    """The whole report of a run, in French, for the run's summary: what the pull requests carry and
    what none of them does. It notifies nobody, which is why the issue is kept for the one finding
    nothing else carries, a catalogue that stays unreadable."""
    body = summary_body(result, config_name, link, snippets=True)
    if len(body) > BODY_LIMIT:
        body = summary_body(result, config_name, link, snippets=False)
    return body


def left_outside_pull_requests(result):
    """Whether the run found anything that no pull request of additions carries: a broken rule, a
    provider in error, or a finding that is not a NEW model one of them proposes."""
    return exit_status(result) != 0 and (
        exit_status(result) == 2 or bool(result["rules"]) or any(
            not finding.get("proposed") for report in result["providers"] for finding in report["findings"]))


def summary_body(result, config_name, link, snippets):
    applying = "removals" in result
    out = []
    out.append(
        "Rapport de `.github/workflows/LiteLLM_model_drift.yml` : il compare `%s` sur `main` au "
        "catalogue que publie chaque fournisseur. Ce résumé est le rapport entier de l'exécution, et "
        "le seul endroit où figure ce qu'aucune pull request ne porte ; il n'envoie aucune "
        "notification. Les retraits annoncés sont aussi dans la pull request des suppressions, et les "
        "modèles redevenus gratuits et les nouveaux modèles qu'aucun ajout ne peut porter dans les "
        "pull requests d'ajout, quand cette exécution les ouvre ou les met à jour. Une issue n'est "
        "ouverte que pour un catalogue de fournisseur encore illisible à la dernière tentative du jour." % config_name
    )
    out.append("")
    if applying:
        out.append(
            "Une seule sorte de constat se traite sans jugement : un modèle que son fournisseur ne "
            "liste plus. Le workflow le supprime lui-même, sans IA, dans une pull request, en "
            "citant le catalogue lu et la date ; ce qu'il ne peut pas supprimer sans risque est "
            "listé ici avec sa raison. Tout le reste se décide après vérification sur la page du "
            "fournisseur (`CLAUDE.md`, « The model list keeps only what can be called » : chaque "
            "affirmation de la liste cite la page du fournisseur et la date) : ajouter un modèle "
            "est un choix, et un retrait annoncé n'est pas encore un retrait."
        )
    else:
        out.append(
            "Rien n'est modifié automatiquement. La règle (`CLAUDE.md`, « The model list keeps "
            "only what can be called ») demande qu'un humain vérifie chaque constat sur la page du "
            "fournisseur, et en cite la date, avant de toucher à la liste."
        )
    out.append("")
    run = "Exécution du %s" % result["date"]
    out.append(run + (" : %s" % link if link else "") + ".")
    out.append("")
    if result.get("litellm_routes"):
        out += [litellm_report_line(result["litellm_routes"]), ""]
    out += route_report_lines(result)

    if result["unreadable"]:
        out += ["## Fichier illisible", ""]
        out += ["- " + problem.replace("\n", " ") for problem in result["rules"]]
        return "\n".join(out) + "\n"

    pulls = pulls_link()
    branch = os.environ.get("REMOVALS_BRANCH")
    help_text = ("Chaque identifiant d'un modèle de chat vient avec une entrée à compléter : le nom de "
                 "modèle est une proposition, la clé et l'`api_base` sont ceux de la plupart des "
                 "entrées existantes du même fournisseur. La coller telle quelle l'active ; pour la "
                 "laisser inactive, insérer `# ` après les deux espaces d'indentation de chaque "
                 "ligne (`  # - model_name: ...`, comme les autres entrées commentées du "
                 "fichier) et écrire au-dessus « Served, but not routed to: <raison> », avec la "
                 "page du fournisseur et la date de la vérification. L'entrée d'un modèle d'un autre "
                 "usage que le chat s'écrit à la main.")
    mixed = sorted(report["name"] for report in result["providers"]
                   if report["basis"].get("mixed") and any(
                       finding["kind"] == "new" for finding in report["findings"]))
    if mixed:
        help_text += (" Les entrées existantes de %s ne s'accordent pas toutes sur l'`api_base` : "
                      "l'entrée proposée a celle de la majorité, à retirer si le modèle ressemble "
                      "à celles qui n'en ont pas." % ", ".join("`%s`" % name for name in mixed))
    sections = {
        "removed": ("Supprimés par la pull request",
                    "Le fournisseur ne les liste plus : le workflow en propose la suppression sur "
                    "%s, entrée, places dans les cascades et commentaire de raison qui ne servait "
                    "qu'à elles. Il ouvre la pull request quand le réglage « Allow GitHub Actions "
                    "to create and approve pull requests » le permet%s ; sinon la branche est là "
                    "et la pull request est à ouvrir. Ils disparaissent de ce rapport une fois la "
                    "suppression fusionnée." % (
                        "la branche %s" % code_span(branch) if branch else "sa branche",
                        " ([la pull request, si elle est ouverte](%s))" % pulls if pulls else ""),),
        "retired": ("Retirés : à supprimer" if not applying
                    else "Retirés : à supprimer à la main",
                    "Entrées actives dont l'identifiant n'est plus au catalogue du fournisseur. "
                    "Supprimer l'entrée **et** ses places dans les cascades."
                    + (" Le workflow ne l'a pas fait, pour la raison donnée à chaque ligne."
                       if applying else "")),
        "gone": ("Entrées commentées retirées : à supprimer" if not applying
                 else "Entrées commentées retirées : à supprimer à la main",
                 "Le fournisseur ne les sert plus : la règle ne garde pas de modèle retiré en "
                 "commentaire, git en garde la trace."
                 + (" Le workflow ne l'a pas fait, pour la raison donnée à chaque ligne."
                    if applying else "")),
        "notice": ("Retraits annoncés",
                   "Entrées, actives ou commentées, dont le fournisseur, la carte des prix de LiteLLM "
                   "(`deprecation_date`) ou les deux annoncent le retrait, la source étant citée à chaque "
                   "ligne : prévoir leur remplacement dans les cascades. Un seul des deux suffit à "
                   "l'annoncer ; une date dépassée alors que le modèle est toujours listé reste une "
                   "alerte, rien n'est supprimé pour autant. La pull request des suppressions les liste "
                   "aussi quand cette exécution l'ouvre ou la réécrit."),
        "unlisted": ("Absents d'un catalogue incomplet",
                     "Entrées, actives ou commentées, que le catalogue de leur fournisseur ne liste pas, "
                     "alors qu'il omet des modèles qu'il sert : l'absence ne prouve pas un retrait, donc "
                     "rien n'est supprimé. À vérifier à la main, par un appel au modèle."),
        "back": ("De nouveau gratuits",
                 "Entrées commentées dont la variante `:free` est au catalogue d'OpenRouter, à 0 $, ou qu'OVHcloud sert "
                 "de nouveau sans clé avec une limite comptée au jour ou moins : relire la "
                 "raison écrite au-dessus, et décommenter si elle ne tient plus. La pull request "
                 "des modèles prêts les liste aussi quand elle est ouverte, sinon celle des modèles "
                 "à vérifier."),
        "new_free": ("Nouveaux modèles gratuits",
                     "Gratuité lue dans l'API de leur fournisseur (OpenRouter : `:free` et à 0 $ ; Kilo Gateway : "
                     "`isFree` ; Requesty : prix d'entrée et de sortie à 0) ou sur sa page des modèles (Vercel AI "
                     "Gateway : `availableToFreeTier`), quel que soit l'usage du modèle. À ajouter, ou à commenter avec "
                     "sa raison, ou à écarter par une ligne `# drift-ignore: <fournisseur>/<id> -- "
                     "<raison>` dans le fichier." + UNPROPOSED_ELSEWHERE
                     + (" " + help_text if snippets else "")),
        "new_examine": ("Nouveaux modèles à examiner",
                        "Leur gratuité ne se lit pas dans l'API du fournisseur : la vérifier sur "
                        "sa page de tarifs avant de les router, et sinon les écarter comme "
                        "ci-dessus." + UNPROPOSED_ELSEWHERE + (" " + help_text if snippets else "")),
    }
    taken = set(result.get("names", ()))
    for kind in ("removed", "retired", "gone", "notice", "unlisted", "back", "new_free", "new_examine"):
        lines = []
        listed = []
        for report in result["providers"]:
            for finding in report["findings"]:
                finding_kind = finding["kind"]
                removal = finding.get("removal")
                if finding.get("proposed"):
                    continue
                if finding_kind == "notice" and finding["notice"].get("what") == "unlisted":
                    finding_kind = "unlisted"
                elif finding_kind == "new":
                    finding_kind = "new_free" if finding["free"] else "new_examine"
                elif removal and removal["status"] == "applied":
                    finding_kind = "removed"
                if finding_kind != kind:
                    continue
                if kind.startswith("new"):
                    lines.append(new_model_line(report, finding, snippets, taken))
                else:
                    lines.append(finding_line(report, finding))
                if report["name"] not in listed:
                    listed.append(report["name"])
        if lines:
            title, explanation = sections[kind][0], sections[kind][1]
            out += ["## %s" % title, "", explanation, ""]
            if kind == "new_examine":
                pages = ["[%s](%s)" % (name, PRICING_PAGES[name])
                         for name in listed if name in PRICING_PAGES]
                if pages:
                    out += ["Pages de tarifs des fournisseurs de cette liste : %s." % ", ".join(pages),
                            ""]
            out += capped(lines) + [""]

    out += conflicts_section(result)

    served = [(report, finding) for report in result["providers"]
              for finding in report.get("served", ())]
    if served:
        out += ["## Absents de la liste, mais toujours servis", "",
                "La liste de leur fournisseur ne les nomme pas, mais il répond quand on lui demande "
                "le modèle lui-même, ou sa page de tarifs les donne gratuits : ils ne sont pas retirés, "
                "rien n'est supprimé, et cette section n'est qu'une information.", ""]
        out += capped(["- `%s`%s%s" % (litellm_id(report["name"], finding["id"])[0],
                                      litellm_id(report["name"], finding["id"])[1].replace(
                                          " on ", " chez "),
                                      " (%s)" % ", ".join("`%s`" % name for name in finding["names"])
                                      if finding.get("names") else "")
                       for report, finding in served]) + [""]

    out += sheets_section(result)
    out += proposals_section(result)
    out += replacements_section(result)
    out += ranking_section(result)
    out += contracts_section(result)

    if result["rules"]:
        out += ["## Règles du fichier", "",
                "Ce que le mode hors ligne du contrôle refuse, et qui est pourtant sur `main` : "
                "rien ne bloque la fusion d'un humain ici.", ""]
        out += capped(["- " + " ".join(problem.split()) for problem in result["rules"]]) + [""]

    errors = [report for report in result["providers"] if report["status"] == "error"]
    if errors:
        out += ["## Erreurs", "",
                "Catalogues qui n'ont pas pu être lus : leurs modèles ne sont ni confirmés ni "
                "déclarés retirés. Un `401` ou un `403` désigne en général une clé invalide, "
                "expirée ou révoquée, et Gemini répond `400` à une clé invalide. Le "
                "workflow refait l'exécution deux heures plus tard, trois fois au plus, tant qu'un "
                "catalogue reste illisible, et n'ouvre son issue que si la dernière tentative ne le "
                "lit toujours pas.", ""]
        out += ["- %s : %s" % (report["name"], code_span(report["error"]))
                for report in errors] + [""]

    ranking = result.get("rankings")
    if ranking and ranking["status"] == "error":
        out += ["## Classements non lus", "",
                "La source des classements n'a pas pu être lue : aucune place n'est suggérée "
                "dans cette exécution pour les nouveaux modèles. Rien d'autre n'en dépend, ni les suppressions ni "
                "l'issue du workflow.", "", "- Artificial Analysis : %s"
                % code_span(ranking["error"]), ""]

    litellm = result.get("litellm")
    if litellm and litellm["status"] == "error":
        out += ["## Carte de LiteLLM non lue", "",
                "La carte des prix de LiteLLM, seconde source des retraits annoncés, n'a pas pu être lue : "
                "cette exécution ne rapporte que les retraits que les fournisseurs annoncent eux-mêmes. "
                "Rien d'autre n'en dépend, ni les suppressions ni l'issue du workflow.", "",
                "- LiteLLM : %s" % code_span(litellm["error"]), ""]

    out += ["## Couverture", "",
            "| Fournisseur | État | Modèles au catalogue | Identifiants actifs ici "
            "| Commentés ici |",
            "| --- | --- | --- | --- | --- |"]
    for report in result["providers"]:
        if report["status"] == "no key":
            state = "non couvert (pas de clé : %s %s)" % (
                "secrets" if len(report["unset"]) > 1 else "secret",
                " et ".join("`%s`" % variable for variable in report["unset"]))
            members = "—"
        elif report["status"] == "error":
            state = "erreur"
            members = "—"
        else:
            state = "lu"
            members = str(report["members"])
        out.append("| %s | %s | %s | %d | %d |" % (report["name"], state, members,
                                                    report["active"], report["commented"]))
    if ranking:
        if ranking["status"] == "no key":
            state, members = "non couvert (pas de clé : secret `%s`)" % ranking["key"], "—"
        elif ranking["status"] == "error":
            state, members = "erreur", "—"
        else:
            state, members = "lu", str(len(ranking["models"]))
        out.append("| Artificial Analysis (classements) | %s | %s | — | — |" % (state, members))
    if litellm:
        if litellm["status"] == "error":
            state, members = "erreur", "—"
        else:
            state, members = "lu", str(len(litellm["members"]))
        out.append("| Carte de LiteLLM (dates de dépréciation) | %s | %s | — | — |" % (state, members))
    out.append("")
    if result["unattributed"]:
        out.append("Entrées actives d'aucun catalogue lu ici : %s."
                   % ", ".join("`%s`" % model for model in result["unattributed"]))
        out.append("")
    if not left_outside_pull_requests(result) and not replacements_left(result):
        out += ["Aucune dérive.", ""]
    return "\n".join(out) + "\n"


def conflicts_section(result):
    """The WARNING of a retirement the two sources disagree about, in French, for the summary and for the
    pull request of the deletions: each entry, both sources and what each says of it. It is no section that
    asks for a reading, and holds back nothing."""
    conflicts = deprecation_conflicts(result)
    if not conflicts:
        return []
    out = ["## Avertissement : sources en désaccord sur un retrait", "",
           "Le fournisseur et la carte des prix de LiteLLM ne disent pas la même chose de ces entrées. Le "
           "retrait est retenu à la date la plus proche, et rien n'est supprimé pour autant : une personne "
           "vérifie sur la page du fournisseur laquelle des deux sources a raison.", ""]
    return out + capped(["%s -- **avertissement** : %s" % (finding_line(report, finding),
                                                       conflict_text(finding["notice"], True))
                         for report, finding in conflicts]) + [""]


def finding_line(report, finding):
    """A finding as a list item, in French: the id, the names it has here, and what is said of it."""
    identifier, where = litellm_id(report["name"], finding["id"])
    line = "- `%s`%s" % (identifier, where.replace(" on ", " chez "))
    if finding.get("names"):
        line += " (%s)" % ", ".join("`%s`" % name for name in finding["names"])
    if finding["kind"] == "notice":
        line += " : " + notice_text(finding["notice"], french=True)
    removal = finding.get("removal")
    if removal and removal["status"] == "refused":
        line += " : **non supprimé par le workflow** : " + refusal_text(removal, True)
    return line


def new_model_line(report, finding, snippets, taken):
    """A NEW model no pull request of additions carries, as a list item in French: its label, why it is
    not proposed, and, with "snippets", the entry to complete, ready to paste. The summary and the pull
    request of the models to verify both list them this way. Every line says the model's usage; only a chat
    model, or a specialised one, which answers on the chat route too, gets an entry to paste, and never one
    LiteLLM cannot reach."""
    line = finding_line(report, finding)
    if finding.get("label"):
        line += " : `%s`" % finding["label"]
    line += " : usage `%s`" % finding["usage"]
    if finding.get("unproposed"):
        line += " : **pas proposé par pull request** : " + finding["unproposed"]
    if snippets and not finding.get("run_only") and (finding["usage"] == CHAT or finding["usage"] in SPECIALISED_USAGES):
        name = propose_name(report["name"], finding["id"], taken)
        block = snippet(report["name"], finding["id"], report["basis"], name)
        line += "\n" + "\n".join(["  ```yaml"] + ["  " + code for code in block] + ["  ```"])
    return line


def code_span(text, limit=100):
    """"text" as a markdown code span, which shows it as it is and makes nothing of it: no link, no
    mention, no markup. The one character that could end the span is replaced, and a text longer
    than "limit" is cut between two words and says so."""
    flat = " ".join(str(text).split()).replace("`", "'")
    if len(flat) > limit:
        head = flat[:limit]
        flat = (head.rsplit(" ", 1)[0] if " " in head else head).rstrip(" ,;:") + "…"
    return "`%s`" % flat


def slots_text(slots):
    """Where an entry's cascade slots were, for a person: the cascades, grouped by section."""
    by_where = {}
    for where, source in slots:
        sources = by_where.setdefault(where, [])
        if source and source != JINJA_PLACEHOLDER and source not in sources:
            sources.append(source)
    parts = []
    for where, sources in by_where.items():
        if not sources:
            parts.append("`%s`" % where)
        else:
            quoted = ["`%s`" % source for source in sources]
            parts.append("%s %s de `%s`" % (
                "la cascade" if len(quoted) == 1 else "les cascades",
                ", ".join(quoted[:-1]) + (" et " if len(quoted) > 1 else "") + quoted[-1], where))
    return "; ".join(parts)


def count_phrase(count, singular, plural):
    return "%d %s" % (count, singular if count == 1 else plural)


def catalogue_url(provider):
    return next(url for name, url, _, _, _, _ in PROVIDERS if name == provider)


def render_pr_body(result, link=None):
    """The body of the pull request that carries the deletions, in French: for every deletion the
    provider, the id, the catalogue that was read and the day it was read."""
    applied = removals_of(result, "applied")
    refused = removals_of(result, "refused")
    out = [
        "Suppressions faites **sans IA** par `.github/workflows/LiteLLM_model_drift.yml`, à "
        "l'exécution du %s%s. Chaque modèle ci-dessous est absent du catalogue que son fournisseur "
        "publie ce jour-là, et la règle de `CLAUDE.md` (« The model list keeps only what can be "
        "called ») veut qu'un modèle retiré soit **supprimé**, entrée et places de cascade "
        "ensemble : git en garde la trace." % (result["date"], " (%s)" % link if link else ""),
        "",
        "Cette pull request est réécrite à chaque exécution à partir de `main`, titre et corps "
        "compris (une modification à la main de l'un ou de l'autre est perdue à la suivante), tant "
        "que sa branche ne porte que des commits du workflow ou des commits de fusion (celui du "
        "bouton « Update branch » en est un). Un commit ajouté par quelqu'un d'autre la fige : le "
        "workflow n'y touche plus, même s'il n'y a plus rien à supprimer, et son exécution "
        "échoue chaque jour pour le dire, jusqu'à ce que la branche soit supprimée. "
        "Fermée sans être fusionnée, elle est remplacée par une nouvelle à l'exécution suivante si "
        "les fournisseurs ne listent toujours pas ces modèles ; fusionnée, ces modèles "
        "disparaissent du rapport à l'exécution d'après.",
        "",
        "Elle se fusionne seule quand aucune section « À relire » n'y figure, que les lignes "
        "supprimées du modèle sont uniquement des entrées entières, les places de cascade qui les "
        "nomment, des commentaires ou des lignes vides, que les lignes supprimées de `docs/ROUTING.md`, de "
        "`.github/LiteLLM_router_contracts.yaml` et de `.github/scripts/check_compose_template.py`, quand il y en a, "
        "sont celles des entrées supprimées (une ligne de tableau qui ne nomme qu'elles, une correspondance, un élément "
        "de liste ou une déclaration, entiers) et rien d'autre, %s, qu'elle reste sous "
        "les plafonds d'entrées et de lignes fixés par `.github/workflows/dependabot-auto-merge.yml`, "
        "que sa branche contient tout `main` et que les contrôles que ce workflow attend sont verts. "
        "Sinon elle attend une personne." % GENERATED_FILES_CONDITION,
        "",
        "## %s" % ("Suppression" if len(applied) == 1 else "Suppressions"),
        "",
    ]
    lines = []
    for report, finding in applied:
        removal = finding["removal"]
        identifier = safe_text(litellm_id(report["name"], finding["id"])[0], 120)
        names = ", ".join("`%s`" % safe_text(entry["name"], 80) for entry in removal["entries"])
        states = {entry["state"] for entry in removal["entries"]}
        what = ("entrée active" if states == {"active"} else
                "entrée commentée" if states == {"commented"} else "entrées")
        line = "- `%s` chez %s : %s %s supprimée" % (
            identifier, PROVIDER_LABELS[report["name"]], what, names)
        if removal["slots"]:
            line += ", avec ses places dans " + slots_text(removal["slots"])
        line += ". Absent du catalogue <%s>, lu le %s." % (catalogue_url(report["name"]),
                                                          result["date"])
        companions = [what for what, names_of in (("ses lignes de tableau dans `docs/ROUTING.md`", "routing"),
                                                   ("ses lignes dans les contrats des routeurs", "contracts"),
                                                   ("ses lignes dans `LITELLM_CALLED_BY_NAME` et `LITELLM_WINDOW_UNPUBLISHED`", "compose"))
                      if any(entry["name"] in (result.get("removals", {}).get("companion_names", {}).get(names_of) or ())
                             for entry in removal["entries"])]
        if companions:
            line += " Supprimées avec elle : %s." % " et ".join([", ".join(companions[:-1])] * (len(companions) > 1)
                                                               + companions[-1:])
        if finding.get("confirmed"):
            line += " Interrogé sur ce modèle, le fournisseur répond qu'il n'existe pas."
        lines.append(line)
    out += capped(lines) + [""]

    heads = (result.get("removals") or {}).get("heads") or []
    if heads:
        out += ["## Table `head` réécrite", "",
                "La table `head` du template dit quel modèle répond à chaque routeur selon les clés "
                "fournisseurs données : elle recopie l'ordre des listes de secours. Une suppression "
                "qui retire le premier modèle d'un fournisseur la change, et le workflow a **réécrit "
                "les lignes concernées à partir des listes qui restent**, puis relu le résultat pour "
                "les ensembles de clés qui couvrent chaque cas. Cette pull request ajoute donc des lignes : elle ne se "
                "fusionne pas seule, une personne relit celles-ci.", "", "```diff"]
        for router, before, after in heads:
            out += ["-  '%s': %s" % (router, before), "+  '%s': %s" % (router, after)]
        out += ["```", ""]

    prose = [(report, finding) for report, finding in applied if finding["removal"]["prose"]]
    if prose:
        out += ["## Commentaires supprimés avec elles", "",
                "Un commentaire qui ne peut décrire que les entrées retirées part avec elles : celui "
                "collé à une entrée active supprimée, et la raison d'un groupe d'entrées commentées "
                "(le « not routed to: » que le contrôle exige) quand toutes ses entrées partent. "
                "Git garde le texte.", ""]
        for report, finding in prose:
            for removed in finding["removal"]["prose"]:
                out.append("- avec `%s` : %s, dont la première est %s." % (
                    safe_text(litellm_id(report["name"], finding["id"])[0], 120),
                    count_phrase(removed["lines"], "ligne de commentaire", "lignes de commentaire"),
                    code_span(removed["first"])))
        out.append("")

    review = sorted(((report, finding, item) for report, finding in applied
                     for item in finding["removal"]["review"]), key=lambda row: row[2]["line"])
    mentions = result.get("removals", {}).get("mentions") or []
    if review or mentions:
        # "dependabot-auto-merge.yml" lets the pull request merge itself only when its body has no
        # section of this exact title: a person has to read what this lists.
        out += [REVIEW_HEADING, "",
                "Le workflow ne réécrit aucune prose, et le contrôle ne lit pas les commentaires : "
                "un commentaire peut dire ce qui n'est plus vrai une fois ces entrées parties, ou "
                "décrire une entrée voisine, et seule une personne le voit. Ces lignes du nouveau "
                "fichier sont celles à relire :", ""]
        lines = []
        for report, finding, item in review:
            where = ("ligne %d" % item["line"] if item["line"] == item["last"]
                     else "lignes %d à %d" % (item["line"], item["last"]))
            deleted = safe_text(litellm_id(report["name"], finding["id"])[0], 120)
            text = {
                "left": "restées au-dessus de l'entrée supprimée `%s`" % deleted,
                "kept": "la raison d'un groupe d'entrées commentées dont `%s` a été retirée, "
                        "gardée au-dessus de celles qui restent : elle peut les compter, ou "
                        "nommer une entrée qui n'est plus là" % deleted,
                "banner": "l'en-tête d'une section qui n'a plus aucune entrée depuis la "
                          "suppression de `%s`" % deleted,
                "mention": "cite `%s`, supprimé" % safe_text(item["subject"] or "", 120),
            }[item["why"]]
            lines.append("- %s (%s) : %s." % (where, code_span(item["first"]), text))
        # The rows and the mappings of the deleted entries went with them; a line of those files that names one
        # elsewhere is prose, like a comment of the template.
        for item in mentions:
            lines.append("- `%s`, ligne %d (%s) : cite `%s`, supprimé." % (
                item["file"], item["line"], code_span(item["first"]), safe_text(item["subject"], 120)))
        out += capped(lines) + [""]

    followed = sorted(((finding, item) for _, finding in applied for item in finding["removal"].get("followed", ())),
                      key=lambda row: row[1]["line"])
    if followed:
        # Not the section that asks for a reading: the next run corrects these by itself, or says that it cannot.
        out += [FOLLOWED_HEADING, "",
                "Le commentaire de ces entrées commentées dit qu'un modèle supprimé ici les remplace. Il n'y a rien à lire "
                "ici : une fois cette pull request fusionnée, la prochaine exécution le corrige dans la pull request des "
                "modèles prêts, d'après le catalogue lu aujourd'hui. Si ce catalogue change d'ici là, elle dit dans son "
                "résumé ce qu'elle laisse à une personne.", ""]
        out += capped(["- ligne %d (%s) : cite `%s`, supprimé ; `%s` %s." % (
            item["line"], code_span(item["first"]), safe_text(item["subject"] or "", 120), item["step"]["name"],
            "sera dit remplacé par `%s`" % item["step"]["repoint"] if item["step"]["repoint"] else
            "sera remis en service, aucune version plus récente de sa lignée ne donnant tout ce qu'il donne")
            for _, item in followed]) + [""]

    if refused:
        out += ["## Non supprimé par le workflow", "",
                "Ces modèles sont retirés eux aussi, mais les supprimer demande un choix : ils "
                "restent dans le résumé de chaque exécution, avec la raison, jusqu'à ce qu'une "
                "personne le fasse.", ""]
        out += capped(["- `%s` : %s." % (safe_text(litellm_id(report["name"], finding["id"])[0],
                                                    120),
                                           refusal_text(finding["removal"], True))
                       for report, finding in refused]) + [""]

    notices = [(report, finding) for report in result["providers"] for finding in report["findings"]
               if finding["kind"] == "notice" and finding["notice"].get("what") != "unlisted"]
    if notices:
        # Not the section that asks for a reading: an announced retirement does not hold back the
        # deletions this pull request makes.
        out += ["## Retraits annoncés", "",
                "Le fournisseur, la carte des prix de LiteLLM ou les deux annoncent le retrait de ces "
                "entrées (la source est citée à chaque ligne) sans que leur catalogue les ait encore "
                "retirées : cette pull request ne les supprime pas, et ne s'en fusionne pas moins "
                "seule. Prévoir leur remplacement dans les cascades ; elles viendront ici, supprimées, "
                "l'exécution où leur catalogue ne les listera plus.", ""]
        out += capped([finding_line(report, finding) for report, finding in notices]) + [""]
        out += conflicts_section(result)

    litellm = result.get("litellm")
    if litellm and litellm["status"] == "error":
        out += ["## Carte de LiteLLM non lue", "",
                "La carte des prix de LiteLLM, seconde source des retraits annoncés, n'a pas pu être lue à "
                "cette exécution : la section des retraits annoncés ne porte que ce que les fournisseurs "
                "annoncent eux-mêmes. Les suppressions ne dépendent que des catalogues.", ""]

    unread = [report["name"] for report in result["providers"] if report["status"] != "read"]
    if unread:
        out += ["## Catalogues non lus", "",
                "Ces catalogues n'ont pas été lus à cette exécution (pas de clé, ou erreur) : %s. "
                "Cette pull request ne dit rien de leurs modèles, et une suppression qui les "
                "concerne n'y viendra qu'à une exécution qui les lira." % ", ".join(
                    "`%s`" % name for name in unread), ""]

    out += ["## Vérification", "",
            "Le résultat est relu avant d'être écrit : il doit se lire comme le fichier d'origine "
            "moins ces entrées et leurs places de cascade, et ne casser aucune règle du mode hors "
            "ligne que le fichier d'origine ne cassait pas déjà. Cette relecture porte sur la "
            "structure du fichier, pas sur ses commentaires : ce qui peut avoir changé de sens "
            "est listé plus haut. Une pull request ouverte avec le jeton du workflow ne lance "
            "aucun contrôle : le workflow relance `ansible-ci.yml` et `gitleaks.yml` sur la "
            "branche, leurs résultats s'affichent ici.",
            ""]
    return "\n".join(out)


def wrapped(text):
    return textwrap.fill(text, width=100)


def render_commit_message(result):
    """The commit that carries the deletions, in English like every commit here."""
    applied = removals_of(result, "applied")
    counts = collections.Counter(PROVIDER_LABELS[report["name"]] for report, _ in applied)
    by_provider = ", ".join("%s (%d)" % (label, count) for label, count in sorted(counts.items()))
    heads = (result.get("removals") or {}).get("heads") or []
    written_again = ("\n\n" + wrapped(
        "The head table of the template repeats the order of the cascades and names the model each "
        "router is an alias of. A deletion took a model it names, so its rows were written again "
        "from the cascades that are left, and the result was read back for the sets of provider "
        "keys that cover each case of the keys a condition reads.")) if heads else ""
    return (
        "Delete the models their provider has retired from the LiteLLM model list (#243)\n\n"
        + wrapped("The drift check read each provider's own model catalogue on %s "
                  "and found %s it no longer lists, from %s. The pull request that carries this "
                  "commit names each of them and the catalogue it was missing from."
                  % (result["date"], count_phrase(len(applied), "id", "ids"), by_provider))
        + "\n\n"
        + wrapped("Their entries, their slots in the fallback cascades and the comment that gave "
                  "a commented-out group its reason, where every entry of the group is going, are "
                  "deleted, which is what the rule of CLAUDE.md asks of a model its provider has "
                  "retired.")
        + "\n\n"
        + wrapped("Nothing here was a judgment, which is why no person and no model made it: "
                  "check_LiteLLM_model_drift.py --apply deletes a model only when the catalogue "
                  "no longer lists it (and, where the provider's API can be asked about one "
                  "model, when asking for it directly says it does not exist), only when the "
                  "cascades and aliases it leaves behind still "
                  "name an active entry, and only after reading the result back against the "
                  "original. What it could not delete without choosing is listed in the pull "
                  "request and in the run's summary, with the reason; announced retirements are "
                  "listed in the pull request too, and additions get pull requests of their own, "
                  "since they are choices.")
        + written_again
        + "\n")


# ------------------------------------------------------------------------------------------------
# Proposing the NEW models: two pull requests, the ready one merging itself under the gate's guard
# ------------------------------------------------------------------------------------------------
# "--proposals DIR" writes what the drift workflow needs to keep two pull requests of additions,
# split by how much the run knows of each model, never by provider: "ready" for a model of which it
# holds every fact a person would need (a free tier the provider's own API states, and a figure of the
# ranking matched for certain), "to_verify", opened as a draft, for any model one fact of which is
# missing, with which one and how to get it. Neither puts a model in a cascade: the places are
# suggestions in the body, computed on a ranking that is itself under revision. The job that writes
# builds the file itself, from nothing but a provider, an id and a name per model, and pushes it only
# if its text is the one built here: its "additions builder" mirrors addition_entries() and
# build_additions() line for line, and "check_drift_publish_guard.py" holds the two to the same output.

PROPOSAL_KINDS = ("ready", "to_verify")
PROPOSAL_LIMIT = 25  # entries per pull request, which the builder of the workflow holds too
PROPOSAL_BRANCHES = {"ready": "ADDITIONS_BRANCH", "to_verify": "ADDITIONS_TO_VERIFY_BRANCH"}
# What the job that writes accepts, and so all this proposes: an id that ends in a letter or a digit
# (a trailing ":" would make a YAML key of it), with one "~" in front at most (OpenRouter's ids of the
# latest version of a model, "~vendor/model-latest"), a name in the file's own spelling, a key read from
# the environment, an "https" base.
ADDITION_ID = re.compile(r"(?!.*(?:::|//))(?:@cf/|~)?[A-Za-z0-9][A-Za-z0-9._:/+~-]{0,198}[A-Za-z0-9]")
ADDITION_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
ADDITION_NAME_LIMIT = 80
ADDITION_CREDENTIAL = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
# An address a new entry may copy: a plain https one, or the relay of the compose file in front of Kilo and OVHcloud,
# which is reached over the stack's own network and so over plain http.
ADDITION_BASE = re.compile(r"https://[a-z0-9.-]+(?::[0-9]{1,5})?(?:/[A-Za-z0-9._-]+)*/?"
                           r"|http://egress_relay:8080(?:/[A-Za-z0-9._-]+)*/?")
ADDITION_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
# The reason written in the comment above the entry of a paid model: one line of printable ASCII, with no brace, since
# the template is Jinja and a comment of it is read as such.
PAID_REASON = re.compile(r"(?!.*[{}])[!-~](?:[ -~]{0,998}[!-~])?")
# The file as written, read line by line the way the builder of the workflow reads it.
ADDITION_ENTRY = re.compile(r"  (# )?- model_name: ([^\s#]+)\s*")
ADDITION_FIELD = re.compile(r"\s+(model|api_key|litellm_credential_name|api_base|mode):\s*(?:\"([^\"]*)\"|(\S+))\s*")
ADDITION_GROUP = re.compile(r'\s+access_groups:\s*\["([^"]*)"')
ADDITION_ACTIVE_BODY = re.compile(r" {4,}\S")
ADDITION_COMMENTED_BODY = re.compile(r"  # {2,}\S")
ADDITION_COMMENT_RUN = re.compile(r"  #( |$)")
TOP_LEVEL_KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_]*:")
WORD = re.compile(r"[A-Za-z0-9_.-]+")
IGNORED_TARGET = re.compile(r"^\s*#\s*drift-ignore\s*:\s*(\S+)\s+--", re.M)
# What to look for on each provider's pricing page, in French, from what the file's own comments
# cite of those pages. The selftest holds it to PRICING_PAGES.
FREE_TIER_CHECKS = {
    "gemini": "dans le tableau de tarifs du modèle, la colonne « Free Tier » : « Free of charge » "
              "pour le prix d'entrée et pour celui de sortie veut dire gratuit, « Not available » "
              "veut dire payant seulement (la mention que citent les entrées Gemini commentées)",
    "groq": "le tableau « Free Plan Limits » : le modèle doit y avoir sa ligne (requêtes et jetons "
            "par minute et par jour) ; absent du tableau, il n'a pas de quota gratuit. Sa fiche, "
            "depuis <https://console.groq.com/docs/models>, dit aussi s'il est parmi les « Preview "
            "Models », que Groq peut arrêter à bref délai",
    "mistral": "son prix par million de jetons : Mistral n'a pas d'offre gratuite pour l'API (le mode « Free » ne "
               "couvre que Vibe et Studio, d'après sa documentation, et un appel sans solde répond 402), et toutes ses "
               "entrées sont commentées, comme celles de DeepSeek : le modèle reste commenté tant que cette offre n'existe "
               "pas ; l'ajouter à une cascade, c'est accepter ce prix, ce que la passerelle ne fait pas",
    "deepseek": "son prix par million de jetons : DeepSeek n'a pas d'offre gratuite, et ses entrées sont commentées : "
                "le modèle reste commenté tant que cette offre n'existe pas",
    "cerebras": "la réponse de la FAQ à « Is there a permanently free tier? » : tant qu'elle est "
                "« No. », le modèle reste commenté, comme les autres entrées Cerebras",
    "sambanova": "l'offre « Free » : tant qu'elle demande « Add a payment method and purchase "
                 "credits to run your first requests », le modèle reste commenté, comme les autres "
                 "entrées SambaNova",
    "nvidia": "la page d'accueil du catalogue et la fiche du modèle : l'offre est celle d'un service d'essai, "
              "annoncée pour le service et non modèle par modèle, et l'API ne dit rien de la gratuité d'un modèle",
    "ovhcloud": "la fiche du modèle dans le catalogue : elle donne son prix avec une clé et l'unité dont il est facturé (un "
                "modèle à plus de 0 est écrit payant), mais l'accès sans clé que les entrées d'OVHcloud utilisent n'y est pas "
                "décrit : l'appeler sans clé et lire l'en-tête de sa réponse, `x-ratelimit-limit-minute` pour un modèle "
                "utilisable, `x-ratelimit-limit-year` pour un modèle qui ne répond qu'une fois par an, donc à écarter",
    "zai": "la page des tarifs, qui nomme les modèles gratuits : la gratuité d'un modèle n'est lue nulle part "
           "dans l'API de Z AI, dont la réponse n'est pas documentée",
    "centai": "la page d'accueil, qui annonce le modèle gratuit avec sa date de fin : la gratuité d'un modèle "
              "n'est lue nulle part dans l'API de Cent AI",
    "aionlabs": "la page « Rate limits » de sa documentation : l'offre gratuite est celle du compte (15 requêtes "
                "par minute, 20 000 jetons par minute et par jour, tous les modèles ensemble) et non celle d'un "
                "modèle, dont le catalogue donne un prix ; ses conditions la disent « a courtesy that we may "
                "change or withdraw at any time ». Un modèle d'Aion Labs n'entre que dans `Auto-Fiction`, avec le "
                "groupe d'accès `Fiction`, jamais dans `LLM` ni dans un autre routeur",
    "anthropic": "le prix par million de jetons du modèle, et sa fiche : Anthropic n'a pas d'offre gratuite, chaque "
                 "appel est payé sur le solde de l'organisation de la clé, que le crédit mensuel d'un forfait Claude "
                 "Max, Ultra ou Team peut alimenter et qui ne couvre pas Claude Code. Vérifier sur la fiche que le "
                 "modèle n'est pas réservé aux organisations vérifiées (les modèles Mythos le sont). Un modèle "
                 "d'Anthropic n'entre que dans `Auto-Paid`, jamais dans un autre routeur, et le crédit étant un "
                 "quota commun à tous ses modèles, seule la dernière version de chaque gamme est routée : la pull "
                 "request qui en ajoute une nouvelle commente celle qu'elle remplace",
    "voyageai": "la page « Pricing » : le quota gratuit de Voyage AI est écrit dans des phrases de cette page, qui se "
                "contredit sur quelques modèles, et dans un tableau par type de modèle ; aucun catalogue ne le dit par "
                "modèle. Un modèle de Voyage AI est un modèle de vecteurs ou de reclassement, jamais de texte, et "
                "s'appelle par son nom, hors de toute cascade",
    "axforge": "la page « Pricing » : l'offre gratuite est celle du compte (3 millions de jetons par période de 30 "
               "jours, après une vérification de carte sans débit), qui paie les modèles tarifés au jeton et que le "
               "workflow lit sur cette page ; un modèle à vérifier n'y est tarifé ni au jeton ni à ce qu'il produit, "
               "et son prix se cherche ailleurs sur la page ou sur sa fiche ; ses conditions disent l'offre « a "
               "launch offer » qui peut changer",
    "synap": "la page de l'offre gratuite : un seul modèle est gratuit (Qwen3 Coder 30B), et les autres, tarifés au jeton "
             "sur le crédit prépayé, sont écrits payants ; ses conditions disent « One person, one account; do not "
             "share your API keys », et le catalogue ne marque aucun modèle gratuit",
    "cloudflare": "la note qui nomme les modèles demandant un moyen de facturation payant : un modèle qui "
                  "n'y est pas est gratuit dans la limite des 10 000 neurons par jour de tout le compte, "
                  "mais la page ne le dit pas, et rien dans l'API ne le dit : c'est une déduction, que "
                  "chaque entrée Cloudflare du fichier dit « Free status unconfirmed » tant que le compte "
                  "ne l'a pas confirmée",
}

# The bodies the workflow writes are signed like everything posted from a session here, with the
# session that wrote this generator, and end with an open HTML comment that hides any footer added
# after them.
PROPOSAL_SIGNATURE = ("---\n\n_Generated by [Claude Code](https://claude.ai/code/"
                      "session_01RFPPZ73Abj4AkXu1wRnrtu) and supervised by @tigerblue77._\n\n<!--\n")


def proposed(result, provider, identifier):
    """Whether an addition pull request carries the NEW model "identifier" of "provider"."""
    return any(finding.get("proposed") for report in result["providers"] if report["name"] == provider
               for finding in report["findings"]
               if finding["kind"] == "new" and finding["id"] == identifier)


CREDENTIAL_NAME = re.compile(r"\s*(?:#\s*)?-\s+credential_name:\s*(\S+)\s*")
CREDENTIAL_KEY = re.compile(r"\s*(?:#\s*)?api_key:\s*\"os\.environ/([A-Z][A-Z0-9_]*)\"\s*")


def credential_variables(lines):
    """{credential name: the environment variable it reads} of the credentials the file declares, those
    commented out with their entries too, read line by line like the entries are."""
    found = {}
    name = None
    for line in lines:
        if "- model_name:" in line:
            name = None
        declared = CREDENTIAL_NAME.fullmatch(line)
        if declared:
            name = declared.group(1)
            continue
        key = CREDENTIAL_KEY.fullmatch(line)
        if key and name is not None:
            found.setdefault(name, key.group(1))
    return found


def addition_entries(lines):
    """The entries of the "model_list" section as written, active and commented out: {"name",
    "commented", "fields" (model, api_key, litellm_credential_name, api_base as written), "variable" (the
    environment variable the credential its fields name reads, or None), "last" (the index of the line a new
    entry would follow)}. None when there is no "model_list:" line."""
    if "model_list:" not in lines:
        return None
    start = lines.index("model_list:")
    end = next((index for index in range(start + 1, len(lines)) if TOP_LEVEL_KEY.match(lines[index])),
               len(lines))
    entries = []
    variables = credential_variables(lines)
    for index in range(start + 1, end):
        head = ADDITION_ENTRY.fullmatch(lines[index])
        if not head:
            continue
        commented = head.group(1) is not None
        entry = {"name": head.group(2), "commented": commented, "fields": {}, "last": index, "start": index}
        body = ADDITION_COMMENTED_BODY if commented else ADDITION_ACTIVE_BODY
        at = index + 1
        while at < end and body.match(lines[at]):
            field = ADDITION_FIELD.fullmatch(lines[at][4:] if commented else lines[at])
            group = ADDITION_GROUP.match(lines[at][4:] if commented else lines[at])
            if group and "group" not in entry:
                entry["group"] = group.group(1)
            if field and field.group(1) not in entry["fields"]:
                entry["fields"][field.group(1)] = (field.group(2) if field.group(2) is not None
                                                   else field.group(3))
            entry["last"] = at
            at += 1
        entry["end"] = entry["last"]
        # One this run wrote as uncallable is never the model of a new entry: it is commented out, and an addition modelled on it
        # would follow a commented-out entry.
        entry["uncallable"] = bool(commented and index >= 2 and lines[index - 2] == ""
                                   and UNCALLABLE_NOTE.fullmatch(lines[index - 1]))
        # A commented-out entry is followed after the comment block that holds it, so that a run of
        # them and the reason they share stay together.
        while commented and at < end and ADDITION_COMMENT_RUN.match(lines[at]):
            entry["last"] = at
            at += 1
        entry["variable"] = variables.get(entry["fields"].get("litellm_credential_name"))
        entries.append(entry)
    return entries


def addition_anchor(entries, provider, usage=CHAT, specialised=None):
    """The entry a new one of "provider" and "usage" is modelled on and written after: for a usage other than
    chat, the provider's last entry of the same mode, active before commented out; failing that, and for chat,
    its last entry of no mode, then any of its entries, with the same preference. An entry whose "api_base" is
    read from the environment is only the model of an embedding, which a chat model is not written after."""
    own = [entry for entry in entries if not entry.get("uncallable")
           and (attribute(entry["fields"].get("model"), entry["fields"].get("api_base")) or (None,))[0] == provider]
    usable = [entry for entry in own if entry["fields"].get("api_base") not in OPENAI_ENV_BASES]
    # A model of a router of its own is modelled on the provider's last active entry of that router's group.
    if specialised in SPECIALISED_GROUPS:
        held = [entry for entry in usable if entry.get("group") == SPECIALISED_GROUPS[specialised] and not entry["commented"]]
        return held[-1] if held else None
    mode = USAGE_MODES.get(usage)
    if mode:
        same = [entry for entry in own if entry["fields"].get("mode") == mode]
        if same:
            return ([entry for entry in same if not entry["commented"]] or same)[-1]
    pool = [entry for entry in usable if "mode" not in entry["fields"]] or usable
    return ([entry for entry in pool if not entry["commented"]] or pool or [None])[-1]


# The catalogue that states a provider's free tier, for the providers whose API does (FREE_READABLE,
# which the selftest holds it to): the comment above the entry of such a model cites it.
FREE_CATALOGUES = {"openrouter": "openrouter.ai/api/v1/models", "kilo": "ai-gateway.kilo.ai/api/v1/models",
                   "requesty": "router.eu.requesty.ai/v1/models",
                   "vercel": "vercel.com/ai-gateway/models?freeTier=true",
                   "groq": "console.groq.com/docs/rate-limits", "zai": "docs.z.ai/guides/overview/pricing.md",
                   "cloudflare": "developers.cloudflare.com/workers-ai/platform/pricing/",
                   "axforge": "axforge.ai/pricing/", "synap": "synap402.com/free.html",
                   "ovhcloud": OVHCLOUD_CHAT.split("://", 1)[1],
                   "bazaarlink": "api.bazaarlink.ai/v1/models", "meganova": "api.meganova.ai/v1/models", "typhoon": "api.opentyphoon.ai/v1/models", "moondream": "moondream.ai/pricing",
                   "sealion": "docs.sea-lion.ai/overview/readme/faq.md", "inpherio": "inpherio.co.uk/free-models"}
# The providers that spend one quota or balance for every model, and state everything an older version is compared with a
# newer one on (standing_facts): the window, the longest answer, the images, the tool calls and the prices, which their
# readers record in "sheets" and in "terms". A newer version of a line takes the place of the active one, and the comment of
# an older version names another under this address and the day, for no other provider.
REPLACEMENT_CATALOGUES = {"vercel": "ai-gateway.vercel.sh/v1/models",
                          "anthropic": "platform.claude.com/docs/en/about-claude/pricing.md"}
# Of the providers of FREE_CATALOGUES, the ones whose free ids all end in a suffix: OpenRouter's ":free". Kilo flags a model free and
# spells some of them without it ("reflection/beam-free", "stealth/glyph-cluster"), and Requesty prices them at 0
# under ids that say nothing of it, so no suffix is asked.
FREE_SUFFIX = {"openrouter": ":free", "bazaarlink": ":free"}


@functools.lru_cache(maxsize=None)
def free_api_tier_table():
    """LITELLM_FREE_API_TIER of check_compose_template.py, the one table that says whether a provider's API is free:
    {the key variable: (free, why, the page and the day read)}. That module imports this one for the sets of keys, so
    it is imported when a table is wanted, and this module stands in for itself while it loads."""
    sys.modules.setdefault("check_LiteLLM_model_drift", sys.modules[__name__])
    if str(Path(__file__).resolve().parent) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    import check_compose_template
    return check_compose_template.LITELLM_FREE_API_TIER


def paid_reason(provider, anchor):
    """Why a new model of "provider" is written as paid, or None: the evidence of its row of LITELLM_FREE_API_TIER, as
    "why (the page and the day read)", for a provider whose row says its API has no free tier and which the file holds
    entries of commented out only. A provider with a router of its own for paid models, a keyless one, one with no
    row and one whose row says free are none of those, and are proposed as ever."""
    if (anchor is None or not anchor["commented"] or provider in ROUTER_OF_PROVIDER or provider in KEYLESS_GATEWAYS
            or anchor.get("variable") is None):
        return None
    row = free_api_tier_table().get(anchor["variable"])
    if row is None or row[0]:
        return None
    return "%s (%s)" % (row[1], row[2])


# The page each provider states a price on, for a model its API does not say is paid: those whose pricing page lists
# the free models (FREE_LISTED), OVHcloud's being its catalogue page, which prices every model in the unit it is billed in.
PRICE_PAGES = {**{name: FREE_CATALOGUES[name] for name in FREE_LISTED},
               "ovhcloud": "www.ovhcloud.com/en/public-cloud/ai-endpoints/catalog/"}


def priced_reason(provider, finding, date):
    """Why a NEW model of "provider" is written as paid on its own account, or None: the page of a provider of PRICE_PAGES
    states a price for it, in the page's own table, which is read the day of the run. A Vercel AI Gateway video model is
    priced whatever its page flags (VERCEL_VIDEO_PAID)."""
    if provider == "vercel" and finding.get("usage") == "video" and finding.get("priced"):
        return VERCEL_VIDEO_PAID
    if provider not in PRICE_PAGES or not finding.get("priced") or finding.get("free"):
        return None
    return "%s prices it on its pricing page (%s, %s)" % (PROVIDER_LABELS[provider], PRICE_PAGES[provider], date)


def addition_note(kind, date, provider, commented, paid=None, uncallable=None, verified=None, identifier=None,
                  specialised=None, replaces=None):
    """The comment written above a proposed entry. A commented-out one says "not routed", which is
    what the offline rule asks of its reason; a paid one says what its provider's row of LITELLM_FREE_API_TIER does; a
    specialised one adds what it is and that it is called by name."""
    note = free_note(kind, date, provider, commented, paid, uncallable, verified, identifier)
    # A paid one that takes the place of its older version with no person asked says so: nothing else says it costs money.
    # It does not name that version, whose own comment names this one: a name here would outlive the entry it names.
    if replaces and not verified and provider not in FREE_CATALOGUES:
        return ("Paid, from the balance of its provider, in the place of an older version of its line, at prices no higher "
                "(%s, read %s by the drift run)." % (REPLACEMENT_CATALOGUES[provider], date))
    # A kept one carries the note of a person's decision alone, which the gate reads as it is.
    if specialised in SPECIALISED_ROUTERS and not verified:
        # A model its provider's catalogue tags with the kind and a router holds is a ready one like any other, under the
        # plain free-tier note; only one that waits for a person says that its kind is a guess.
        if kind == "ready":
            return note
        return "%s; %s by its card or its id, kept out of the general cascades." % (note[:-1], SPECIALISED_KINDS[specialised])
    if specialised and not verified:
        return "%s; %s by its card or its id, called by name and in no general cascade." % (
            note[:-1], SPECIALISED_KINDS[specialised])
    return note


def free_note(kind, date, provider, commented, paid=None, uncallable=None, verified=None, identifier=None):
    """The comment above a proposed entry as addition_note() writes it for any model: where it comes from and its free tier."""
    label = PROVIDER_LABELS[provider]
    if verified:
        return "Verified by %s on %s: %s/%s." % (verified["by"], verified["on"], provider, identifier)
    if uncallable:
        return "Not routed to: proposed by the drift run on %s, LiteLLM cannot call it: %s." % (date, uncallable)
    if paid:
        return "Not routed to: proposed by the drift run on %s, paid: %s." % (date, paid)
    if commented:
        return ("Not routed to: proposed by the drift run on %s, its free tier on %s not "
                "verified yet." % (date, label))
    # A provider whose page lists the free models one by one (FREE_LISTED) gets the citation only in the pull request of
    # ready models, where the model was read free: the other one holds models that page does not list, and citing it for
    # them would state a gratuity nothing read. A provider whose API says it is free for every model it lists is cited in both.
    if provider in FREE_CATALOGUES and (kind == "ready" or provider not in FREE_LISTED):
        return 'Proposed by the drift run on %s: listed free by "%s" that day.' % (
            date, FREE_CATALOGUES[provider])
    return "Proposed by the drift run on %s: its free tier on %s is not verified yet." % (
        date, label)


def addition_model(provider, identifier, usage=CHAT):
    """The "model:" value of an entry for this id and usage: Cloudflare's embeddings go through its
    OpenAI-compatible endpoint, since LiteLLM's "cloudflare/" provider has no embedding route, the image models of
    OPENAI_IMAGE_ROUTES through LiteLLM's "openai/" route and the rerankers of COHERE_RERANK_ROUTES through its "cohere/" one."""
    if (provider == "cloudflare" and usage == "embeddings") or (usage in IMAGE_USAGES and provider in OPENAI_IMAGE_ROUTES):
        return "openai/%s" % identifier
    if usage == "rerank" and provider in COHERE_RERANK_ROUTES:
        return "cohere/%s" % identifier
    return litellm_id(provider, identifier)[0]


SETTING_LINE = re.compile(r"      ([A-Za-z_][A-Za-z0-9_]*):.*")


def entry_settings(lines, entry):
    """Each setting of the "litellm_params" of an active entry but the UNCOPIED_SETTINGS, as the tuple of its lines,
    nested ones included."""
    block = lines[entry["start"]:entry["end"] + 1]
    if "    litellm_params:" not in block:
        return []
    settings, current = [], None
    for line in block[block.index("    litellm_params:") + 1:]:
        head = SETTING_LINE.fullmatch(line)
        if head:
            current = None if head.group(1) in UNCOPIED_SETTINGS else [line]
            if current:
                settings.append(current)
        elif line.startswith("       "):
            if current and not line.lstrip().startswith("#"):
                current.append(line)
        elif not line.startswith("      #"):
            break
    return [tuple(setting) for setting in settings]


def copied_settings(lines, entries, model, base, mode):
    """The lines of the settings every active entry of this provider and mode holds with the same text, where there are
    two at least. A provider is the prefix of its "model:" and its "api_base"."""
    group = [entry_settings(lines, entry) for entry in entries
             if not entry["commented"] and str(entry["fields"].get("model")).split("/")[0] == model.split("/")[0]
             and entry["fields"].get("api_base") == base and entry["fields"].get("mode") == mode]
    if len(group) < 2:
        return []
    return [line for setting in group[0] if all(setting in other for other in group[1:]) for line in setting]


def addition_block(kind, date, item, anchor, lines=(), entries=()):
    """The lines a proposed entry adds after its anchor: a blank line, its comment, the entry. "lines" and "entries"
    are the file's, whose shared settings it copies."""
    lead = "  # " if anchor["commented"] or "uncallable" in item or "paid" in item else "  "
    usage = item.get("usage", CHAT)
    block = ["", "  # " + addition_note(kind, date, item["provider"], anchor["commented"], item.get("paid"),
                                       item.get("uncallable"), item.get("verified"), item["id"], item.get("specialised"),
                                       item.get("replaces")),
             "%s- model_name: %s" % (lead, item["name"]), "%s  model_info:" % lead]
    if usage in USAGE_MODES:
        block.append("%s    mode: %s" % (lead, USAGE_MODES[usage]))
    model = addition_model(item["provider"], item["id"], usage)
    block.append("%s    access_groups: %s" % (lead, access_groups_text(item["provider"], usage, item.get("specialised"))))
    for field in SHEET_FIELDS:
        if field in item.get("sheet", {}):
            block.append("%s    %s: %s" % (lead, field, sheet_value(item["sheet"][field])))
    block += ["%s  litellm_params:" % lead,
              "%s    model: %s" % (lead, model)] + client_retries_off(model, lead + "    ")
    if usage in IMAGE_USAGES and item["provider"] in OPENAI_IMAGE_ROUTES:
        block.append('%s    api_base: "%s"' % (lead, OPENAI_IMAGE_ROUTES[item["provider"]]))
    elif usage == "rerank" and item["provider"] in COHERE_RERANK_ROUTES:
        block.append('%s    api_base: "%s"' % (lead, COHERE_RERANK_ROUTES[item["provider"]]))
    elif anchor["fields"].get("api_base") is not None:
        block.append('%s    api_base: "%s"' % (lead, anchor["fields"]["api_base"]))
    if item["provider"] in KEYLESS_GATEWAYS:
        block.append('%s    api_key: "%s"' % (lead, anchor["fields"]["api_key"]))
        if item["provider"] in BLANKED_AUTHORIZATION_GATEWAYS:
            block += keyless_header_lines(lead + "    ")
    else:
        block.append('%s    litellm_credential_name: "%s"' % (lead, anchor["fields"]["litellm_credential_name"]))
    for field in LIMIT_FIELDS:
        if field in item.get("limits", {}):
            block.append("%s    %s: %d" % (lead, field, item["limits"][field]))
    base = next((line.split('"')[1] for line in block if line.startswith(lead + "    api_base: ")), None)
    return block + [lead + line[2:] for line in copied_settings(lines, entries, model, base, USAGE_MODES.get(usage))]


# The cascade an active entry is given a slot in, at its tail, which is where a person reorders it from: an
# entry whose mode has a router is in a cascade or is an alias target, or the template fails its checks. A text
# entry goes to "Auto-Flash-Lite", the router that holds every model that answers; Aion Labs' and Anthropic's to the
# router of their own; a typed one to the router of its mode. Embeddings and the kinds the gateway has no router for are
# reached by their own name and get no slot.
ROUTER_OF_USAGE = {CHAT: "flash-lite", "speech": "tts", "transcription": "stt", "decision": "decision",
                   "extraction": "extraction", "rerank": "rerank", "image": "image",
                   "image_edit": "image_edit"}
ROUTER_OF_PROVIDER = {"aionlabs": "fiction", "anthropic": "paid"}
# The providers a router routes to (check_compose_template.py's LITELLM_MEDIA_ROUTERS): the router exists
# when one of them has a key, so a member of another provider could be in none of its renderings.
ROUTER_PROVIDERS = {"stt": {"groq", "gemini", "meganova"}, "tts": {"gemini"}, "decision": {"cloudflare"},
                    "extraction": {"cloudflare"}, "rerank": {"voyageai", "axforge"}, "fiction": {"aionlabs", "meganova"},
                    "paid": {"anthropic"}, "image": {"vercel"}, "image_edit": {"vercel"}}
# The providers beside those whose models a router also holds, which LiteLLM calls for that kind and the gateway has a key
# of. The router exists through its row of the template's head table, which has a term for each provider that has a
# member of its cascade: the first member of such a provider is written together with that term (head_extension), so that
# the router exists on that provider's key alone, and every member of the router, ROUTER_PROVIDERS' included, is written
# under its key's condition, since the router no longer exists only when its own key is given.
ROUTER_MEMBER_PROVIDERS = {"decision": {"gemini", "openrouter", "vercel"}, "rerank": {"vercel"}}
# The routers that also hold members needing no key, which stay served whatever the keys: they take a member of any
# provider, written under its key's condition where it needs one, since the router exists in every rendering.
ROUTER_KEYLESS_MEMBERS = {"image"}
# The condition each provider's members are written under in a cascade, None where the provider needs no key.
SLOT_CONDITIONS = {"gemini": "has.Gemini", "mistral": "has.Mistral", "groq": "has.Groq",
                   "openrouter": "has.OpenRouter", "deepseek": "has.DeepSeek", "cloudflare": "has.Cloudflare",
                   "zai": "has.Zai", "requesty": "has.Requesty", "nvidia": "has.NVIDIA", "centai": "has.Cent_AI",
                   "aionlabs": "has.Aion_Labs", "vercel": "has.Vercel_AI_Gateway", "anthropic": "has.Anthropic", "axforge": "has.AxForge", "synap": "has.Synap", "bazaarlink": "has.BazaarLink", "meganova": "has.MegaNova", "typhoon": "has.Typhoon", "moondream": "has.Moondream", "sealion": "has.SEA_LION", "inpherio": "has.Inpherio",
                   "voyageai": "has.Voyage_AI", "kilo": None, "ovhcloud": None, "omniroute": None}
ROUTER_NAMES = ROUTER_PUBLIC_NAMES
SLOT_INDENT = "        - "
JINJA_IF_LINE = re.compile(r"\{%-?\s*if\b.*%\}")
JINJA_ENDIF_LINE = re.compile(r"\{%-?\s*endif\s*-?%\}")
JINJA_OTHER_BRANCH = re.compile(r"\{%-?\s*(else|elif)\b.*%\}")


def slot_router(provider, usage):
    """The short id of the router an entry of this provider and usage is given a slot in, or None."""
    if provider in ROUTER_OF_PROVIDER:
        return ROUTER_OF_PROVIDER[provider] if usage == CHAT else None
    return ROUTER_OF_USAGE.get(usage)


def slot_refusal(provider, usage, router=None):
    """Why an entry of this provider and usage cannot be given the slot its router needs, or None."""
    router = router or slot_router(provider, usage)
    if router is None:
        return None
    if router in ROUTER_PROVIDERS and router not in ROUTER_KEYLESS_MEMBERS and provider not in ROUTER_PROVIDERS[router] | ROUTER_MEMBER_PROVIDERS.get(router, set()):
        return ("%s is not one of the providers of the %s router, which exists only when one of them has a key"
                % (provider, ROUTER_NAMES[router]))
    if provider not in SLOT_CONDITIONS:
        return "%s has no key variable to write a slot under" % provider
    return None


def slot_condition(provider, router):
    """The condition the slot of a member of this provider is written under in the cascade of this router, or None when it is
    written bare: for a provider that needs no key, and for the one provider of a router that exists only when its key is
    given, which has no other provider's member beside it. Not in "Auto-Paid", whose members the template writes under
    their key: the order of the cascades refuses a bare one beside them."""
    condition = SLOT_CONDITIONS[provider]
    if condition is None or (ROUTER_PROVIDERS.get(router) == {provider} and router not in ROUTER_KEYLESS_MEMBERS
                             and router not in ROUTER_MEMBER_PROVIDERS and router != "paid"):
        return None
    return condition


def twin_slot(provider, router, lines):
    """The private twin a slot of this provider in "router" is written in as well, or None: the twin holds its router's
    "Private-Data" members alone, so an entry of that group is given a slot there too, under the same condition, where the
    template has the twin's cascade."""
    twin = PRIVATE_TWINS.get(router)
    if twin is None or DATA_GROUPS.get(provider, DEFAULT_DATA_GROUP) != PRIVATE_DATA_GROUP or cascade_tail(lines, twin) is None:
        return None
    return twin


def slot_lines(provider, router, name):
    """The lines that put "name" at the tail of a cascade: under its provider's key, unless slot_condition says bare."""
    condition = slot_condition(provider, router)
    if condition is None:
        return [SLOT_INDENT + name]
    return ["{%% if %s %%}" % condition, SLOT_INDENT + name, "{% endif %}"]


HEAD_TERM = re.compile(r"'(?P<name>[^']+)'[ \t]+if[ \t]+has\.(?P<key>\w+)[ \t]+else[ \t]+")


def head_extension(text, terms):
    """The text with the row of each router in "terms" ({router: [(key, name)]}, in the order the slots were written) completed
    for the keys it has no term for: one "'name' if has.Key else" before its last alternative, which must be "false", for the
    first member the same change writes for that key. A member that needs no key, its key None, takes the place of that
    "false", since the router exists whatever the keys from then on, and no member written after it is ever the first. A row
    whose last alternative is a model needs nothing, for the same reason. A file with no head table has nothing to complete.
    (the text, None), or (None, why) for a row that cannot be written."""
    if not terms or not HEAD_STATEMENT.search(text):
        return text, None
    rows = read_head(text)
    if rows is None:
        return None, "the head table of the template cannot be read, where a row has to be completed for a provider's first member"
    lines = text.split("\n")
    for router, written in terms.items():
        if router not in rows:
            return None, "the head table of the template has no row for %s" % router
        row = rows[router]
        if not row["chain"].endswith("false"):
            continue
        present = {each.group("key") for each in HEAD_TERM.finditer(row["chain"])}
        fresh, last = [], "false"
        for key, name in written:
            if key is None:
                last = "'%s'" % name
                break
            if key not in present:
                present.add(key)
                fresh.append("'%s' if has.%s else " % (name, key))
        lines[row["line"]] = head_row_text(router, row, row["chain"][:-len("false")] + "".join(fresh) + last)
    return "\n".join(lines), None


def cascades_holding(lines, name):
    """The public names of the routers whose cascade holds this member, as the lines of the template write them."""
    held, router = set(), None
    for line in lines:
        heading = re.fullmatch(r"    - ([A-Za-z0-9-]+):.*", line)
        router = heading.group(1) if heading else None if TOP_LEVEL_KEY.match(line) else router
        if router and line.rstrip() == SLOT_INDENT + name:
            held.add(router)
    return held


def cascade_tail(lines, router):
    """The index of the line a slot at the tail of the cascade of "router" is written before: the
    "{% endif %}" that closes the router's own block, or the first line that is no member. None when the
    template has no such cascade, "" when it has one that cannot be read (an else branch)."""
    heading = "    - %s:" % ROUTER_NAMES[router]
    start = next((index for index, line in enumerate(lines) if line.rstrip() == heading), None)
    if start is None:
        return None
    depth = 0
    for index in range(start + 1, len(lines)):
        line = lines[index]
        if JINJA_OTHER_BRANCH.fullmatch(line):
            return ""
        if JINJA_IF_LINE.fullmatch(line):
            depth += 1
        elif JINJA_ENDIF_LINE.fullmatch(line):
            if depth == 0:
                return index
            depth -= 1
        elif not re.fullmatch(r"        - [^\s#]+", line):
            return index
    return len(lines)


# The largest count a sheet line takes, as the sheet guard of the workflow reads one: twelve digits.
SHEET_COUNT_LIMIT = 999_999_999_999


# The keys an item of an addition may carry beside its provider, its id and its name.
ITEM_KEYS = {"id", "name", "provider", "usage", "sheet", "paid", "limits", "unmeasured", "uncallable", "reactivate",
             "repoint", "verified", "dropped", "specialised", "replaces", "repoints", "dearer"}
# What an item that re-activates an entry may carry, by its mark: True for one this run wrote as uncallable, REPLACED for an
# older chat model whose comment names a version the file no longer has, which is written as any ready model is.
REPLACED = "replaced"
REACTIVATED_ITEM_KEYS = {True: {"id", "name", "provider", "usage", "reactivate"},
                         REPLACED: {"id", "name", "provider", "reactivate", "sheet", "unmeasured"}}
# What a specialised item may carry beside its kind: it is a chat entry with no slot, and nothing else but, in the ready pull
# request, the decision of the person who kept it.
SPECIALISED_ITEM_KEYS = {"id", "name", "provider", "specialised", "sheet", "limits", "verified"}
# Who may decide a model of the pull request to verify by reacting to its comment: the maintainer, and nobody else. The
# gate job of the workflow reads who reacted; the job that writes holds the same list.
DECIDERS = ("tigerblue77",)
# The comment this run writes above an entry it wrote as uncallable, and the only one whose entry it re-activates.
UNCALLABLE_NOTE = re.compile(r"  # Not routed to: proposed by the drift run on [0-9]{4}-[0-9]{2}-[0-9]{2}, "
                             r"LiteLLM cannot call it: [!-~](?:[ -~]*[!-~])?\.")
# The limits a provider's page states of a model, in the order its entries write them.
LIMIT_FIELDS = ("rpm", "tpm", "rpd", "tpd", "max_completion_tokens")
# What a new entry never copies from those of its provider: what the builder writes itself, and the limits and the level
# that are one model's own.
UNCOPIED_SETTINGS = frozenset(("model", "api_key", "litellm_credential_name", "api_base", "extra_headers", "max_retries",
                               "num_retries", "retry_policy", "allowed_openai_params", "max_tokens", "reasoning_effort")
                              + LIMIT_FIELDS)


def addition_limits_fit(limits):
    """Whether an item's "limits" is what a rate-limits page states of a model: one to four of LIMIT_FIELDS, each a positive
    whole number of at most twelve digits."""
    return (isinstance(limits, dict) and bool(limits) and set(limits) <= set(LIMIT_FIELDS)
            and all(isinstance(value, int) and not isinstance(value, bool) and 0 < value <= SHEET_COUNT_LIMIT
                    for value in limits.values()))


def addition_sheet_fits(sheet):
    """Whether an item's "sheet" is what a catalogue states of a text model: one to three of the fields of a sheet,
    the counts positive whole numbers of at most twelve digits and the image flag a boolean."""
    if not isinstance(sheet, dict) or not sheet or not set(sheet) <= set(SHEET_FIELDS):
        return False
    for field, value in sheet.items():
        if field == "supports_vision":
            if not isinstance(value, bool):
                return False
        elif isinstance(value, bool) or not isinstance(value, int) or not 0 < value <= SHEET_COUNT_LIMIT:
            return False
    return True


def addition_decision_fits(item):
    """Whether the "verified" or "dropped" of an item is what a decision of a person is: "verified" is {by, on}, "by" one
    of DECIDERS and "on" a day, and "dropped" is the same; the one excludes the other, and a dropped item carries
    nothing but its provider, id and name, since the only line it writes is the one that sets the model aside."""
    if "verified" in item and "dropped" in item:
        return False
    if "verified" in item:
        decision = item["verified"]
        return (isinstance(decision, dict) and set(decision) == {"by", "on"} and decision["by"] in DECIDERS
                and "uncallable" not in item and "reactivate" not in item
                and isinstance(decision["on"], str) and bool(ADDITION_DATE.fullmatch(decision["on"])))
    if "dropped" in item:
        decision = item["dropped"]
        return (isinstance(decision, dict) and set(decision) == {"by", "on"} and decision["by"] in DECIDERS
                and isinstance(decision["on"], str) and bool(ADDITION_DATE.fullmatch(decision["on"]))
                and set(item) == {"id", "name", "provider", "dropped"})
    return True


# How the comment of an older version opens, and the one name it gives the version that replaces it.
REPLACED_OPENING = re.compile(r"Served, but not routed to: an older (?:version|snapshot) of ")
REPLACED_BY = re.compile(r'replaced by "([^"]*)"')
# The comment this run writes in place of one whose version the file no longer has: it says what replacement_plan compared
# and nothing else, and opens like any comment of an older version, so that it is followed in its turn.
REPOINTED_NOTE = re.compile(
    r"  # Served, but not routed to: an older version of its line, replaced by \"([a-z0-9]+(?:-[a-z0-9]+)*)\", which has at "
    r"least its context window, image input and tool calls, at prices this one undercuts by less than 10 % "
    r"\(([a-z0-9./-]+), read [0-9]{4}-[0-9]{2}-[0-9]{2} by the drift run\)\.")


def repointed_note(provider, name, date):
    """The line REPOINTED_NOTE matches, for the active entry "name" of "provider"."""
    return ('  # Served, but not routed to: an older version of its line, replaced by "%s", which has at least its context '
            "window, image input and tool calls, at prices this one undercuts by less than 10 %% (%s, read %s by the drift run)."
            % (name, REPLACEMENT_CATALOGUES[provider], date))


def replaced_comment(lines, entries, entry):
    """(the first line of the comment above a commented-out "entry", the name it says replaces it) when the comment is that
    of an older version, whole and its own, and the file has no entry of that name, active or commented out; None otherwise.
    Its own means after a blank line and with nothing right after the entry that it could speak of as well; a comment that
    holds a "drift-ignore:" line or the name of another entry says more than this, and is a person's."""
    first = entry["start"]
    while first > 0 and ADDITION_COMMENT_RUN.match(lines[first - 1]) and not ADDITION_ENTRY.fullmatch(lines[first - 1]):
        first -= 1
    if entry["last"] != entry["end"] or first == 0 or lines[first - 1] != "":
        return None
    prose = " ".join(line[3:].strip() for line in lines[first:entry["start"]])
    replaced = REPLACED_BY.findall(prose)
    others = {each["name"] for each in entries if each is not entry}
    if (not REPLACED_OPENING.match(prose) or "drift-ignore" in prose or len(replaced) != 1 or replaced[0] in others | {entry["name"]}
            or entry["name"] in others or others & {word.strip(".") for word in WORD.findall(prose)}):
        return None
    return first, replaced[0]


# A part of a name that ends in digits and is a precision, not a version.
PRECISION_WORD = re.compile(r"(?:fp|bf|int|q)[0-9]+")


def versioned_line(provider, name):
    """(line, version, day) of a model by the name of its entry, or None where it has no version or not the suffix of its
    provider: the line is the name without its numbers, so that a size (70b) or a tier (flash, codex) stays part of it, the
    version is those numbers, and the day the snapshot that a number of four digits or more opens."""
    suffix = NAME_SUFFIXES.get(provider, "")
    if not name.endswith(suffix):
        return None
    line, version, day = [], [], []
    for word in name[:len(name) - len(suffix)].split("-"):
        letters = re.fullmatch(r"([a-z]*)([0-9]+)", word)
        if letters is None or PRECISION_WORD.fullmatch(word):
            line.append(word)
            continue
        if letters.group(1):
            line.append(letters.group(1))
        (day if day or len(letters.group(2)) >= 4 else version).append(letters.group(2))
    return (tuple(line), tuple(int(number) for number in version), tuple(day)) if version else None


def newer_version(provider, name, other):
    """Whether the model named "name" is a newer version than the one named "other", of the same line: True, False where it
    is an older one, or None where they are of two lines or the names do not tell. A snapshot is newer than the version it is
    of, and two snapshots are told apart only by days that hold a year."""
    one, two = versioned_line(provider, name), versioned_line(provider, other)
    if one is None or two is None or one[0] != two[0]:
        return None
    if one[1] != two[1]:
        return one[1] > two[1]
    if not one[2] or not two[2]:
        return None if one[2] == two[2] else bool(one[2])
    dated = [re.fullmatch(r"20[0-9]{2}(?:0[1-9]|1[0-2])[0-9]{2}", "".join(day)) for day in (one[2], two[2])]
    return "".join(one[2]) > "".join(two[2]) if all(dated) and one[2] != two[2] else None


def undercuts(older, newer, window):
    """Whether a price, as price_steps() gives it, is at least 10 % lower than another for a prompt of some length the
    "window" of the older model takes."""
    def at(steps, length):
        return [cost for start, cost in steps if start <= length][-1]
    return any(at(older, start) < at(newer, start) and 10 * at(older, start) <= 9 * at(newer, start)
               for start, _ in older + newer if start < window)


def gives_everything(newer, older):
    """Whether what a catalogue states of a newer model covers all it states of an older one (standing_facts), or None where
    it does not state it all: the window, the images, the tool calls, and prices the older one does not undercut by 10 %."""
    if any(facts is None or facts["usage"] not in (CHAT, *CHAT_LIKE_USAGES) or not facts["free"] or any(
            facts[key] is None for key in ("window", "images", "tools", "input", "output")) for facts in (newer, older)):
        return None
    return (newer["window"] >= older["window"] and newer["images"] >= older["images"] and newer["tools"] >= older["tools"]
            and not any(undercuts(older[key], newer[key], older["window"]) for key in ("input", "output")))


def replaced_versions(text):
    """[{"entry", "first", "gone", "name", "provider", "id"}] of the commented-out entries whose comment names, as the
    version that replaces them, a model the file no longer has. The provider and the id are None where they are not read."""
    lines = text.split("\n")
    entries = addition_entries(lines) or []
    found = []
    for entry in entries:
        comment = replaced_comment(lines, entries, entry) if entry["commented"] else None
        if comment is not None:
            provider, identifier = attribute(entry["fields"].get("model"), entry["fields"].get("api_base")) or (None, None)
            found.append({"entry": entry, "first": comment[0], "gone": comment[1], "name": entry["name"],
                          "provider": provider, "id": identifier})
    return found


# What a paid replacement writes above the version it comments out; a free one writes repointed_note().
PAID_REPLACED_NOTE = ("  # Served, but not routed to: an older version of its line, replaced by \"%s\", which has at least its "
                      "context window, longest answer, image input and tool calls, %s (%s, read %s by the drift run).")
NO_HIGHER_PRICE = "and asks no higher price for input, output or a cache read"
HIGHER_PRICE_ACCEPTED = "at a higher price a person accepted"


def older_note(provider, name, date, voted=False):
    """The comment of a version that "name" takes the place of."""
    if provider in FREE_CATALOGUES:
        return repointed_note(provider, name, date)
    return PAID_REPLACED_NOTE % (name, HIGHER_PRICE_ACCEPTED if voted else NO_HIGHER_PRICE,
                                 REPLACEMENT_CATALOGUES[provider], date)


def own_comment(lines, entries, entry):
    """The index of the first line of the comment of an active entry, or None where it is not certainly its own: it
    follows a blank line, shares no heading, names no other entry but as CROSS_REFERENCE_FORMS do, holds no
    "drift-ignore:" line, and the entry is followed by a blank line or the end of a block."""
    first = entry["start"]
    while first and lines[first - 1].startswith("  #"):
        first -= 1
    after = lines[entry["last"] + 1] if entry["last"] + 1 < len(lines) else ""
    if first == entry["start"] or first == 0 or lines[first - 1] != "" or (after and not after.startswith("{%")):
        return None
    prose = " ".join(line[3:].strip() for line in lines[first:entry["start"]])
    if "drift-ignore" in prose or "====" in prose:
        return None
    for each in entries:
        if each is not entry and without_cross_references(prose, each["name"]) != prose:
            prose = without_cross_references(prose, each["name"])
    words = {word.strip(".") for word in WORD.findall(prose)}
    return None if words & {each["name"] for each in entries if each is not entry} else first


def replacement_edits(lines, entries, item, date, anchor):
    """(({indices of lines to delete}, {index: line that takes its place}), None) of what an item with "replaces" does
    to the comments of "model_list" beside adding its entry, or (None, why not): each entry it names is commented out
    under one note, and each version of "repoints" names it too."""
    provider, name, gone = item["provider"], item["name"], item["replaces"]
    deleted, rewritten = set(), {}
    for old in gone:
        entry = next((each for each in entries if not each["commented"] and each["name"] == old), None)
        if (entry is None or "mode" in entry["fields"]
                or (attribute(entry["fields"].get("model"), entry["fields"].get("api_base")) or (None,))[0] != provider
                or any(entry["fields"].get(field) != anchor["fields"].get(field)
                       for field in ("api_base", "litellm_credential_name", "api_key"))):
            return None, "%s is no active chat model of the provider of %s, with its base and credential" % (old, name)
        first = own_comment(lines, entries, entry)
        if first is None:
            return None, "the comment above %s is not certainly its own" % old
        deleted.update(range(first + 1, entry["start"]))
        rewritten[first] = older_note(provider, name, date, "dearer" in item)
        for index in range(entry["start"], entry["last"] + 1):
            rewritten[index] = "  # " + lines[index][2:]
    for old in item.get("repoints", ()):
        entry = next((each for each in entries if each["commented"] and each["name"] == old), None)
        # Read as it will be once the entries replaced are commented out: the version it names is still active here.
        replaced = (replaced_comment(lines, [each for each in entries if each["name"] not in gone], entry)
                    if entry is not None else None)
        if (replaced is None or replaced[1] not in gone
                or (attribute(entry["fields"].get("model"), entry["fields"].get("api_base")) or (None,))[0] != provider):
            return None, "the comment of %s does not name a version that %s replaces" % (old, name)
        deleted.update(range(replaced[0] + 1, entry["start"]))
        rewritten[replaced[0]] = older_note(provider, name, date)
    return (deleted, rewritten), None


def unslot(lines, renames):
    """(({indices of lines to delete}, {index: line that takes its place}), None) of the places the entries of "renames"
    ({replaced name: the one that takes its place}), now commented out, leave: their slots in every cascade, an emptied
    "{% if %}" with them, and the rows of the "head" table, which name the new one. Or (None, why not) where one is named
    anywhere else outside the comments."""
    deleted = {index for index, line in enumerate(lines) if line.startswith("        - ") and line[10:] in renames}
    slots, rewritten = set(deleted), {}
    for index, line in enumerate(lines):
        if JINJA_IF_LINE.fullmatch(line):
            end = index + 1
            while end in slots:
                end += 1
            if end > index + 1 and end < len(lines) and JINJA_ENDIF_LINE.fullmatch(lines[end]):
                deleted.update((index, end))
    text = "\n".join(lines)
    for row in ((read_head(text) if HEAD_STATEMENT.search(text) else None) or {}).values():
        line = lines[row["line"]]
        for old, new in renames.items():
            line = line.replace("'%s'" % old, "'%s'" % new)
        if line != lines[row["line"]]:
            rewritten[row["line"]] = line
    left = set()
    block = False
    for index, line in enumerate(lines):
        line = rewritten.get(index, line)
        if line == "model_list:" or (block and TOP_LEVEL_KEY.match(line)):
            block = line == "model_list:"
        if not block and index not in deleted and not line.lstrip().startswith("#"):
            left |= set(WORD.findall(line)) & set(renames)
    if left:
        return None, "the template names %s where this cannot follow it" % ", ".join(sorted(left))
    return (deleted, rewritten), None


def headed_replacements(text, items):
    """{(router, name)} of the entries of "items" that take the place of the head of their own router: the slot of each
    is written first, where the head stands, since a cascade never holds the model its router is called by."""
    rows = (read_head(text) if HEAD_STATEMENT.search(text) else None) or {}
    return {(router, item["name"]) for item in items for router, row in rows.items()
            if any("'%s'" % old in row["chain"] for old in item.get("replaces", ()))}


def replaced_names(items):
    """The entries the items of a pull request take the place of."""
    return {name for item in items for name in item.get("replaces", ())}


def replacement_plan(text, result, companions=None, lookup=None):
    """replaced_versions(), each with what this run does of it: "repoint", the newest active version that gives everything
    the older one does, "reactivate" when none does and the older one can be written as a ready addition is, or neither, and
    then "why", in French, for the person it is left to. No fact is guessed: one the catalogue does not state leaves the
    comment as it is."""
    entries = addition_entries(text.split("\n")) or []
    steps = replaced_versions(text)
    for step in steps:
        step.update({"repoint": None, "reactivate": None, "why": None})
        provider, name = step["provider"], step["name"]
        if provider not in REPLACEMENT_CATALOGUES or provider not in FREE_CATALOGUES:
            step["why"] = ("le catalogue de ce fournisseur ne donne pas tout ce que la comparaison demande"
                           if provider not in REPLACEMENT_CATALOGUES else "une personne décide de remettre en service un modèle payant")
            continue
        if "mode" in step["entry"]["fields"]:
            step["why"] = "seuls les modèles de conversation se comparent ainsi"
            continue
        if newer_version(provider, step["gone"], name) is not True:
            step["why"] = "d'après leurs noms, `%s` n'est pas une version plus récente de la même lignée" % step["gone"]
            continue
        standing = (result.get("standing") or {}).get(provider)
        if standing is None:
            step["why"] = "le catalogue de %s n'a pas été lu en entier" % PROVIDER_LABELS[provider]
            continue
        own = standing.get(step["id"])
        if own is None:
            step["why"] = "le catalogue de %s ne liste plus `%s`" % (PROVIDER_LABELS[provider], step["id"])
            continue
        line, verdicts = versioned_line(provider, name)[0], {}
        for entry in entries:
            each, identifier = attribute(entry["fields"].get("model"), entry["fields"].get("api_base")) or (None, None)
            version = versioned_line(provider, entry["name"])
            if entry["commented"] or each != provider or "mode" in entry["fields"] or version is None or version[0] != line:
                continue
            newer = newer_version(provider, entry["name"], name)
            if newer is not False:
                verdicts[entry["name"]] = (version[1:], gives_everything(standing.get(identifier), own) if newer else None)
        covering = [(version, other) for other, (version, covers) in verdicts.items() if covers]
        if covering:
            step["repoint"] = max(covering)[1]
            continue
        unknown = sorted(other for other, (_, covers) in verdicts.items() if covers is None)
        if unknown:
            step["why"] = ("la comparaison avec %s est incomplète : un fait que le catalogue ne donne pas, une gratuité perdue "
                           "ou deux noms qui ne disent pas lequel est le plus récent" % ", ".join("`%s`" % each for each in unknown))
            continue
        step["why"] = reactivation_refusal(text, entries, step, own, result, companions, lookup)
        if step["why"] is None:
            step["reactivate"] = replaced_finding(step, own, result)
    return steps


def replaced_finding(step, own, result):
    """The finding of an older version routed again, which propose_additions carries like that of a ready model."""
    return {"id": step["id"], "usage": CHAT, "kind": "reactivated", "reactivated": REPLACED, "gone": step["gone"],
            "missing": [], "label": own["label"], "sheet": own["sheet"], "free": True,
            "unmeasured": is_unmeasured(result, step["provider"], step["id"])}


def replaced_item(provider, name, finding):
    """The item of the ready pull request that routes an older version again."""
    item = {"provider": provider, "id": finding["id"], "name": name, "reactivate": REPLACED}
    if addition_sheet_fits(finding["sheet"]):
        item["sheet"] = dict(finding["sheet"])
    if finding["unmeasured"]:
        item["unmeasured"] = True
    return item


def replacement_candidates(text, result, companions=None, lookup=None):
    """[(report, finding, name)] of what replacement_plan makes of the file as main has it, for the ready pull request, the plan
    being kept in the result: what no pull request carries in the end is said by replacements_left()."""
    reports = {report["name"]: report for report in result["providers"]}
    result["replaced"] = replacement_plan(text, result, companions, lookup)
    for step in result["replaced"]:
        step["finding"] = step["reactivate"] or (step["repoint"] and {
            "id": step["id"], "usage": CHAT, "kind": "repointed", "repointed": step["repoint"], "gone": step["gone"], "missing": []})
    return [(reports[step["provider"]], step["finding"], step["name"]) for step in result["replaced"] if step["finding"]]


def replacements_left(result):
    """One line, in French, per comment that names a version the file no longer has and that no pull request of this run
    corrects, with why."""
    out = []
    for step in result.get("replaced") or ():
        finding = step["finding"] or {}
        if not finding.get("proposed"):
            out.append("- `%s` (ligne %d) dit être remplacé par `%s`, qui n'est plus dans le fichier : %s." % (
                step["name"], step["first"] + 1, safe_text(step["gone"], 80), finding.get("unproposed") or step["why"]))
    return out


def replacements_section(result):
    """The section that lists replacements_left(), for the summary and for the pull request of the models to verify."""
    left = replacements_left(result)
    if not left:
        return []
    return ["## Commentaires à corriger à la main", "",
            "Le commentaire de ces entrées commentées nomme, comme version qui les remplace, un modèle que le fichier n'a plus, et "
            "l'exécution n'a pas tout ce qu'il lui faut pour le corriger seule : une personne nomme la version qui les remplace, ou "
            "remet l'entrée en service.", ""] + capped(left) + [""]


def followed_mentions(text, result, companions=None, lookup=None):
    """Move out of what a person has to read ("review") each line of a comment that names a deleted model as the version that
    replaces another, where the same plan, made on the file as the deletions leave it, says the next run corrects that
    comment by itself. The plan is the one propose_additions follows, so that nothing is promised that it would not do."""
    corrected = {}
    for step in replacement_plan(text, result, companions, lookup):
        if step["repoint"] or step["reactivate"]:
            corrected.update({number + 1: step for number in range(step["first"], step["entry"]["start"])})
    for report in result["providers"]:
        for finding in report["findings"]:
            removal = finding.get("removal") or {}
            if removal.get("status") != "applied":
                continue
            followed = [item for item in removal["review"] if item["why"] == "mention" and all(
                number in corrected and corrected[number]["gone"] == item["subject"]
                for number in range(item["line"], item["last"] + 1))]
            removal["review"] = [item for item in removal["review"] if item not in followed]
            removal["followed"] = [dict(item, step=corrected[item["line"]]) for item in followed]


def reactivation_refusal(text, entries, step, own, result, companions, lookup):
    """Why an older version no active one covers is not written as a ready addition, in French, or None: the conditions are
    those of a NEW model, and it is built alone and read back."""
    provider = step["provider"]
    if not own["free"]:
        return "le catalogue de %s ne le dit pas gratuit, ou annonce son retrait" % PROVIDER_LABELS[provider]
    if own["usage"] not in (CHAT, *CHAT_LIKE_USAGES):
        return "d'après sa fiche ou son identifiant, ce n'est pas un modèle de conversation"
    if any(entry["name"] != step["name"] and attribute(entry["fields"].get("model"), entry["fields"].get("api_base")) == (
            provider, step["id"]) for entry in entries):
        return "une autre entrée appelle déjà ce modèle"
    finding = replaced_finding(step, own, result)
    missing = missing_facts(result, provider, finding, entries, lookup)
    if missing:
        return " ; ".join(sentence for _, sentence in missing)
    problem = addition_set(text, result["date"], "ready", [replaced_item(provider, step["name"], finding)], companions)[2]
    return None if problem is None else "le fichier que la pull request porterait ne se relit pas : %s" % code_span(problem)


def build_additions(text, date, kind, items):
    """(the file with the entries of "items" added, None), or (None, why not), refusing whatever the
    builder of the workflow refuses: the two must give the same text, and the selftest of
    "check_drift_publish_guard.py" compares them."""
    if not isinstance(text, str) or "\r" in text:
        return None, "the base template is not a text with plain line feeds"
    if not isinstance(date, str) or not ADDITION_DATE.fullmatch(date):
        return None, "the date is no date"
    if kind not in PROPOSAL_KINDS:
        return None, "the kind is neither ready nor to_verify"
    if not isinstance(items, list) or not 0 < len(items) <= PROPOSAL_LIMIT:
        return None, "there are no items, or more than %d" % PROPOSAL_LIMIT
    lines = text.split("\n")
    entries = addition_entries(lines)
    if entries is None:
        return None, 'the base template has no "model_list:" line'
    words = set(WORD.findall(text))
    ignored = set(IGNORED_TARGET.findall(text))
    # The providers reached through one OpenAI-compatible prefix share their ids and differ by their address alone, so a
    # model is already an entry only where an entry of the same provider, or of none this reads, holds it.
    known = {(entry["fields"]["model"], (attribute(entry["fields"]["model"], entry["fields"].get("api_base")) or (None,))[0])
             for entry in entries if entry["fields"].get("model")}
    names = set()
    after = {}
    slots = {}
    terms = {}
    deleted = set()
    rewritten = {}
    renames = {}
    for item in items:
        if not isinstance(item, dict) or not {"id", "name", "provider"} <= set(item) <= ITEM_KEYS or (
                "sheet" in item and "usage" in item):
            return None, ("an item is not {provider, id, name} with, at most, a usage or a sheet, a paid reason, the "
                          "limits of its free plan and the mark that no ranking measures it")
        if not addition_decision_fits(item):
            return None, "an item's decision is not one a person of DECIDERS made on a day, nor a dropped item's alone"
        if ("verified" in item or "dropped" in item) and (kind != "ready" or "paid" in item):
            return None, "a decided addition goes in the ready pull request, and only there, and is not a paid one"
        if "paid" in item and not (isinstance(item["paid"], str) and PAID_REASON.fullmatch(item["paid"])):
            return None, "an item's paid reason is not one plain line"
        if "paid" in item and kind != "ready":
            return None, "a paid addition goes in the ready pull request, and only there"
        if "uncallable" in item and not (isinstance(item["uncallable"], str) and PAID_REASON.fullmatch(item["uncallable"])):
            return None, "an item's uncallable reason is not one plain line"
        if "uncallable" in item and (kind != "ready" or set(item) - {"id", "name", "provider", "usage", "uncallable"}):
            return None, "an uncallable addition goes in the ready pull request, and only there, with no more than its usage"
        if "reactivate" in item and (not (item["reactivate"] is True or item["reactivate"] == REPLACED) or kind != "ready"
                                     or set(item) - REACTIVATED_ITEM_KEYS[item["reactivate"]]):
            return None, ("a reactivated model goes in the ready pull request, and only there, with no more than its usage, or "
                          "the sheet and the mark of a ready model for an older version whose replacement is gone")
        if "repoint" in item and (kind != "ready" or set(item) != {"id", "name", "provider", "repoint"} or not (
                isinstance(item["repoint"], str) and ADDITION_NAME.fullmatch(item["repoint"]))):
            return None, "a comment is pointed at another version in the ready pull request, and only there, with nothing else"
        if "limits" in item and not addition_limits_fit(item["limits"]):
            return None, "an item's limits are not the requests and tokens per minute and per day its provider's page states"
        if "unmeasured" in item and (item["unmeasured"] is not True or kind != "ready"):
            return None, "only an item of the ready pull request is marked as measured by no ranking, and by true"
        if "sheet" in item and not addition_sheet_fits(item["sheet"]):
            return None, "an item's sheet is not a context window, a longest answer or an image flag its catalogue states"
        if "specialised" in item and (not isinstance(item["specialised"], str) or item["specialised"] not in SPECIALISED_KINDS
                                      or ((kind == "ready") != ("verified" in item)
                                          and not (kind == "ready" and item["specialised"] in SPECIALISED_ROUTERS))
                                      or not set(item) <= SPECIALISED_ITEM_KEYS):
            return None, ("a specialised model goes in the pull request to verify, or in the ready one once a person kept "
                          "it, as one of the kinds it knows, with no more than its sheet and its limits; one whose kind its "
                          "provider's catalogue states and a router holds goes in the ready one at once")
        provider, identifier, name = item["provider"], item["id"], item["name"]
        usage = item.get("usage", CHAT)
        if not isinstance(provider, str) or provider not in PROVIDER_LABELS:
            return None, "an item names no provider this reads"
        if "usage" in item and not (isinstance(usage, str) and usage in USAGE_MODES):
            return None, "an item's usage is none the template has a mode for"
        if "dearer" in item and (item["dearer"] is not True or "replaces" not in item or "verified" not in item):
            return None, "a higher price is one a person accepted, for a model that takes the place of others"
        if "replaces" in item or "repoints" in item:
            named = [item.get("replaces")] + ([item["repoints"]] if "repoints" in item else [])
            if (kind != "ready" or provider not in REPLACEMENT_CATALOGUES or usage != CHAT
                    or not all(isinstance(each, list) and each and all(isinstance(one, str) for one in each)
                               and len(set(each)) == len(each) for each in named)
                    or {"paid", "uncallable", "specialised", "reactivate", "repoint", "dropped"} & set(item)):
                return None, "only a ready chat model of a provider with one quota takes the place of others"
        if kind == "ready" and provider not in FREE_CATALOGUES and "paid" not in item and "uncallable" not in item \
                and "verified" not in item and "dropped" not in item and "replaces" not in item:
            return None, "a ready addition is of a provider whose API states its free tier, and only"
        if not isinstance(identifier, str) or not ADDITION_ID.fullmatch(identifier):
            return None, "an id is not spelt like one"
        if provider in FREE_SUFFIX and not identifier.endswith(FREE_SUFFIX[provider]):
            return None, 'an id of a provider whose API states its free tier does not end in ":free"'
        if (not isinstance(name, str) or len(name) > ADDITION_NAME_LIMIT
                or not ADDITION_NAME.fullmatch(name)):
            return None, "a name is not spelt like the file's"
        old = None
        if "reactivate" in item or "repoint" in item:
            old = next((entry for entry in entries if entry["commented"] and entry["name"] == name
                        and entry["fields"].get("model") == addition_model(provider, identifier, usage)
                        and (attribute(entry["fields"]["model"], entry["fields"].get("api_base")) or (None,))[0] == provider), None)
            if old is None:
                return None, "the template holds no commented-out entry of that name, model and provider to re-activate or to point elsewhere"
            if name in names:
                return None, "the name %s is already another item's" % name
            replaced = replaced_comment(lines, entries, old) if "mode" not in old["fields"] else None
            if item.get("reactivate") is True:
                if old["start"] < 2 or lines[old["start"] - 2] != "" or not UNCALLABLE_NOTE.fullmatch(lines[old["start"] - 1]):
                    return None, "the entry %s is not one this run wrote as uncallable" % name
                deleted.update(range(old["start"] - 2, old["end"] + 1))
            elif replaced is None:
                return None, "the comment of the chat model %s does not name a version the template no longer has" % name
            elif "reactivate" in item:
                deleted.update(range(replaced[0] - 1, old["end"] + 1))
            else:
                if provider not in REPLACEMENT_CATALOGUES:
                    return None, "a comment is pointed at another version only where the catalogue states what the two give"
                if not any(not entry["commented"] and entry["name"] == item["repoint"] and "mode" not in entry["fields"]
                           and (attribute(entry["fields"].get("model"), entry["fields"].get("api_base")) or (None,))[0] == provider
                           for entry in entries):
                    return None, "the comment of %s would name no active chat model of its provider" % name
                deleted.update(range(replaced[0], old["start"]))
                rewritten[replaced[0]] = repointed_note(provider, item["repoint"], date)
                names.add(name)
                continue
        elif name in words or name in names:
            return None, "the name %s is already a word of the template or another item's" % name
        names.add(name)
        model = addition_model(provider, identifier, usage)
        if old is None and ((model, provider) in known or (model, None) in known):
            return None, "%s/%s is already an entry" % (provider, identifier)
        known.add((model, provider))
        if "%s/%s" % (provider, identifier) in ignored:
            return None, "%s/%s is set aside by a drift-ignore line" % (provider, identifier)
        anchor = addition_anchor([entry for entry in entries if entry is not old], provider, usage, item.get("specialised"))
        if anchor is None:
            return None, "the template has no entry of %s to model one on" % provider
        key, base = anchor["fields"].get("api_key"), anchor["fields"].get("api_base")
        credential = anchor["fields"].get("litellm_credential_name")
        # Cloudflare's embeddings are the one entry with a base read from the environment, and only one
        # that already has it is modelled on, since the base holds the account's identifier.
        if provider == "cloudflare" and usage == "embeddings":
            if base not in OPENAI_ENV_BASES:
                return None, "the template has no embedding entry of cloudflare to model one on"
            base = None
        if provider in KEYLESS_GATEWAYS:
            if not isinstance(key, str) or not ADDITION_MARKER.fullmatch(key):
                return None, "the key of the entry %s is not a plain marker, as a keyless gateway's is" % anchor["name"]
        elif not isinstance(credential, str) or not ADDITION_CREDENTIAL.fullmatch(credential):
            return None, "the entry %s does not read its key through a credential" % anchor["name"]
        elif keyed(provider) and anchor["variable"] is None:
            # Only this script reads the variable (the command of the body below runs in the container that
            # holds it), so the step that writes the file does not ask.
            return None, "the credential of the entry %s is declared by no credential_list" % anchor["name"]
        if base is not None and not ADDITION_BASE.fullmatch(base):
            return None, "the api_base of the entry %s is not a plain https address, nor the relay's" % anchor["name"]
        if "dropped" in item:
            # The model is set aside: the one line that says so, where its entry would have gone, and nothing else.
            after.setdefault(anchor["last"], []).extend(
                ["", "  # drift-ignore: %s/%s -- set aside by %s on %s" % (provider, identifier, item["dropped"]["by"],
                                                                    item["dropped"]["on"])])
            continue
        if kind == "ready" and anchor["commented"] and "paid" not in item and "uncallable" not in item:
            return None, "a ready addition follows an active entry"
        if "specialised" in item and anchor["commented"]:
            return None, "a specialised model follows an active entry, since it is declared called by name"
        after.setdefault(anchor["last"], []).extend(addition_block(kind, date, item, anchor, lines, entries))
        if "replaces" in item:
            edits, problem = replacement_edits(lines, entries, item, date, anchor)
            if problem:
                return None, problem
            if set(renames) & set(item["replaces"]):
                return None, "two items take the place of one entry"
            renames.update({old: name for old in item["replaces"]})
            deleted.update(edits[0])
            rewritten.update(edits[1])
        if "specialised" in item and item["specialised"] not in SPECIALISED_ROUTERS:
            continue
        held_by = SPECIALISED_ROUTERS.get(item.get("specialised"))
        refusal = slot_refusal(provider, usage, held_by)
        if refusal and not anchor["commented"] and "uncallable" not in item and "paid" not in item:
            return None, refusal
        router = held_by or slot_router(provider, usage)
        if router and not anchor["commented"] and "uncallable" not in item and "paid" not in item:
            slots.setdefault(router, []).extend(slot_lines(provider, router, name))
            key = SLOT_CONDITIONS[provider][len("has."):] if SLOT_CONDITIONS[provider] else None
            if cascade_tail(lines, router) is not None:
                terms.setdefault(router, []).append((key, name))
            twin = twin_slot(provider, router, lines)
            if twin:
                slots.setdefault(twin, []).extend(slot_lines(provider, router, name))
                terms.setdefault(twin, []).append((key, name))
    text, problem = head_extension(text, terms)
    if problem:
        return None, problem
    headed = headed_replacements(text, items)
    lines = text.split("\n")
    if renames:
        edits, problem = unslot(lines, renames)
        if problem:
            return None, problem
        deleted.update(edits[0])
        rewritten.update(edits[1])
    before = {}
    for router, written in slots.items():
        tail = cascade_tail(lines, router)
        if tail == "":
            return None, "the cascade of %s has an else branch, where a slot cannot be written" % ROUTER_NAMES[router]
        if tail is None:
            continue
        at = 0
        while at < len(written):
            width = 1 + 2 * written[at].startswith("{%")
            block = written[at:at + width]
            at += width
            name = block[width // 2].strip()[2:]
            index = next(index for index, line in enumerate(lines) if line.rstrip() == "    - %s:" % ROUTER_NAMES[router]) + 1
            before.setdefault(index if (router, name) in headed else tail, []).extend(block)
    out = []
    for index, line in enumerate(lines):
        out += before.get(index, []) if index else []
        if index in rewritten:
            out.append(rewritten[index])
        elif index not in deleted:
            out.append(line)
        out += after.get(index, [])
    out += before.get(len(lines), [])
    return "\n".join(out), None


# What an addition writes beside the template, because a check holds the template to each: the table of each router
# that "docs/ROUTING.md" keeps (check_routing_document.py), and LITELLM_WINDOW_UNPUBLISHED of
# "check_compose_template.py", for a member of a text cascade whose catalogue states no window; and, for a specialised
# model, which no router reaches, its row of the section of the entries called by name and of LITELLM_CALLED_BY_NAME.
# They are built from the slots and the specialised items alone, the same way by the builder of the workflow, and carry
# no day of the run, so that a branch kept for its template's days is kept whole: the one day a row may carry is that of
# the decision of the person who kept a specialised model, which the next run writes alike.
ROUTING = ROOT / "docs" / "ROUTING.md"
COMPOSE_CHECK = ROOT / ".github" / "scripts" / "check_compose_template.py"
# The routers a slot goes to whose table docs/ROUTING.md keeps: the text ones.
ROUTING_TABLE_ROUTERS = ("flash-lite", "flash-lite-private", "fiction", "paid")
ROUTING_NOT_KNOWN = "à compléter"
ROUTING_LEVEL = "non fixé : à compléter"
ROUTING_REASON = ("proposé par la veille en queue de cascade : chiffres, facturation, niveau et place à compléter par "
                  "une personne")
# What the row of a ready model says, which the run knows more of than of a model to verify: its free tier is read, and
# no level is set by the entry. A model that no ranking measures for certain says so where its figures would be.
ROUTING_UNMEASURED = "non mesuré"
READY_ROW_CELLS = {"Facturation": "gratuit, lu par la veille sur la page ou dans l'API de son fournisseur",
                   "Niveau": "non fixé : la veille ne règle aucun niveau",
                   "Indice": "voir la pull request", "Délai": "voir la pull request",
                   "Raison": "proposé par la veille en queue de cascade, chiffres dans la pull request : la place "
                             "se règle à la main si elle doit changer"}
# The row of a model a person kept: its free tier is no reading of the run's but the person's, which the entry's comment names.
ROUTING_PAID_BILLING = "au jeton, sur le solde du compte"
ROUTING_VERIFIED_BILLING = "gratuit, vérifié par une personne : voir le commentaire de l'entrée"
ROUTING_UNMEASURED_REASON = ("non mesuré : ni Artificial Analysis ni Epoch AI n'a de chiffre sûr pour lui, donc en "
                             "queue des membres gratuits de sa cascade")
WINDOW_TABLE_OPEN = "LITELLM_WINDOW_UNPUBLISHED = {"
WINDOW_TABLE_CLOSE = "}"
# The section of docs/ROUTING.md and the table of check_compose_template.py that declare a specialised model called by
# name, and what its row says, in French and in English, after what it is.
NAMED_SECTION_HEADING = "### Entrées appelées par leur nom"
NAMED_TABLE_OPEN = "LITELLM_CALLED_BY_NAME = {"
ROUTING_SPECIALISED_REASON = ("d'après sa fiche ou son identifiant, proposé par la veille : un modèle spécialisé, appelé "
                              "par son nom et hors des cascades générales ; à confirmer par une personne")
NAMED_REASON = "by its card or its id, proposed by the drift run: a specialised model, which the general cascades do not hold"
# The same, once a person kept it by reacting to its comment: it no longer waits for anybody, and says on which day.
ROUTING_SPECIALISED_VERIFIED_REASON = ("d'après sa fiche ou son identifiant, confirmé par une personne le %s : un modèle "
                                       "spécialisé, appelé par son nom et hors des cascades générales")
NAMED_VERIFIED_REASON = ("by its card or its id, confirmed by a person on %s: a specialised model, which the general cascades "
                         "do not hold")


def addition_slots(text, items):
    """[(provider, router, name, windowless, unmeasured, verified)] of the slots build_additions gives the items, in their order: an active
    entry whose mode has a router whose cascade the file has. "windowless" says that the entry is a member of a text
    cascade whose catalogue states no window, which check_compose_template.py refuses unless it is declared."""
    lines = text.split("\n")
    entries = addition_entries(lines) or []
    slotted = []
    for item in items:
        if "repoint" in item:
            continue
        usage = item.get("usage", CHAT)
        anchor = addition_anchor([entry for entry in entries if entry["name"] != item["name"] or "reactivate" not in item],
                                 item["provider"], usage, item.get("specialised"))
        router = SPECIALISED_ROUTERS.get(item.get("specialised")) or slot_router(item["provider"], usage)
        if (anchor is None or anchor["commented"] or "uncallable" in item or "paid" in item
                or ("specialised" in item and item["specialised"] not in SPECIALISED_ROUTERS)
                or router is None or cascade_tail(lines, router) in (None, "")):
            continue
        windowless = router in ROUTING_TABLE_ROUTERS and "max_input_tokens" not in item.get("sheet", {})
        slotted.append((item["provider"], router, item["name"], windowless, item.get("unmeasured", False),
                        "verified" in item))
        # Its slot in the router's private twin has a row of the twin's table too, and no window of its own to declare.
        twin = twin_slot(item["provider"], router, lines)
        if twin:
            slotted.append((item["provider"], twin, item["name"], False, item.get("unmeasured", False), "verified" in item))
    return slotted


def split_table_row(line):
    """The cells of a Markdown table row, as check_routing_document.py reads them."""
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def addition_named(items):
    """[(provider, name, specialised, the day a person kept it or None)] of the specialised items, in their order: the
    entries build_additions writes active, after an active entry, and in no cascade, which a check refuses unless they are
    declared called by name."""
    return [(item["provider"], item["name"], item["specialised"], (item.get("verified") or {}).get("on"))
            for item in items if "specialised" in item and item["specialised"] not in SPECIALISED_ROUTERS]


def table_rows(lines, heading, rows):
    """((the index of the last line of the table under "heading", [its new rows as lines]), None), or (None, why not):
    each of "rows" is {column: cell}, a column it does not name says ROUTING_NOT_KNOWN, and "Rang" goes on from the
    table's last rank, or is "—" after a last rank that is no number."""
    start = next((index for index, line in enumerate(lines) if line.rstrip() == heading), None)
    if start is None:
        return None, "docs/ROUTING.md has no section headed %s" % heading
    header = next((index for index in range(start + 1, len(lines))
                   if lines[index].startswith("|") or lines[index].startswith("#")), None)
    if header is None or not lines[header].startswith("|"):
        return None, "the section %s of docs/ROUTING.md has no table" % heading
    end = header
    while end < len(lines) and lines[end].startswith("|"):
        end += 1
    columns = split_table_row(lines[header])
    if "Rang" not in columns or "Entrée" not in columns or "Niveau" not in columns:
        return None, "the table of %s in docs/ROUTING.md has no column Rang, Entrée or Niveau" % heading
    rank = 1
    if end - header > 2:
        last = split_table_row(lines[end - 1])[0]
        rank = int(last) + 1 if re.fullmatch(r"[0-9]{1,4}", last) else None
    written = []
    for cells in rows:
        cells = dict(cells, Rang="—" if rank is None else str(rank))
        written.append("| %s |" % " | ".join(cells.get(column, ROUTING_NOT_KNOWN) for column in columns))
        rank = None if rank is None else rank + 1
    return (end - 1, written), None


def named_row(provider, name, specialised, kept):
    """The cells of the row of a specialised entry in the section of the entries called by name: one to verify leaves its
    billing and its level to a person; one a person kept on the day "kept" says so, as the row of a kept member of a
    router does."""
    if kept is None:
        return {"Entrée": "`%s`" % name, "Fournisseur": PROVIDER_ROUTING_CELLS[provider], "Niveau": ROUTING_LEVEL,
                "Indice": "—", "Délai": "—", "Raison": "%s, %s" % (SPECIALISED_USAGES[specialised], ROUTING_SPECIALISED_REASON)}
    return {"Entrée": "`%s`" % name, "Fournisseur": PROVIDER_ROUTING_CELLS[provider], "Facturation": ROUTING_VERIFIED_BILLING,
            "Niveau": READY_ROW_CELLS["Niveau"], "Indice": "—", "Délai": "—",
            "Raison": "%s, %s" % (SPECIALISED_USAGES[specialised], ROUTING_SPECIALISED_VERIFIED_REASON % kept)}


def named_line(name, specialised, kept):
    """The row of LITELLM_CALLED_BY_NAME of a specialised entry, to verify or kept by a person on the day "kept"."""
    return '    "%s": "%s, %s",' % (name, SPECIALISED_KINDS[specialised],
                                    NAMED_REASON if kept is None else NAMED_VERIFIED_REASON % kept)


def routing_rows(routing_text, slotted, kind="to_verify", named=()):
    """(docs/ROUTING.md with a row at the end of its router's table for each slot of a text router, and one at the end of
    the section of the entries called by name for each specialised entry, None), or (None, why not). The row says what
    the run knows, the entry and its provider, and marks the rest to be completed: its level is not set, as the entry
    sets none."""
    lines = routing_text.split("\n")
    rows_after = {}
    tables = []
    for router in ROUTING_TABLE_ROUTERS:
        members = [(provider, name, unmeasured, verified) for provider, slot_router_id, name, _, unmeasured, verified in slotted
                   if slot_router_id == router]
        if not members:
            continue
        rows = []
        for provider, name, unmeasured, verified in members:
            cells = {"Entrée": "`%s`" % name, "Fournisseur": PROVIDER_ROUTING_CELLS[provider], "Niveau": ROUTING_LEVEL,
                     "Raison": ROUTING_REASON}
            if kind == "ready":
                cells.update(READY_ROW_CELLS)
                if verified:
                    cells["Facturation"] = ROUTING_VERIFIED_BILLING
                if ROUTER_OF_PROVIDER.get(provider) == "paid":
                    cells["Facturation"] = ROUTING_PAID_BILLING
                if unmeasured:
                    cells.update({"Indice": ROUTING_UNMEASURED, "Délai": ROUTING_UNMEASURED,
                                  "Raison": ROUTING_UNMEASURED_REASON})
            rows.append(cells)
        tables.append(("### `%s`" % ROUTER_PUBLIC_NAMES[router], rows))
    if named:
        tables.append((NAMED_SECTION_HEADING, [named_row(provider, name, specialised, kept)
                                               for provider, name, specialised, kept in named]))
    for heading, rows in tables:
        placed, problem = table_rows(lines, heading, rows)
        if problem:
            return None, problem
        rows_after[placed[0]] = placed[1]
    out = []
    for index, line in enumerate(lines):
        out.append(line)
        out += rows_after.get(index, [])
    return "\n".join(out), None


def table_lines(compose_text, opening, rows):
    """(check_compose_template.py with "rows" written at the end of the table that "opening" opens, None), or (None, why
    not): the table is closed by the first line that is a bare "}" after it."""
    if not rows:
        return compose_text, None
    lines = compose_text.split("\n")
    start = next((index for index, line in enumerate(lines) if line == opening), None)
    close = None if start is None else next(
        (index for index in range(start + 1, len(lines)) if lines[index] == WINDOW_TABLE_CLOSE), None)
    if close is None:
        return None, "check_compose_template.py has no table %s closed by a line %s" % (opening, WINDOW_TABLE_CLOSE)
    return "\n".join(lines[:close] + rows + lines[close:]), None


def window_rows(compose_text, slotted, named=()):
    """(check_compose_template.py with a row of LITELLM_WINDOW_UNPUBLISHED for each windowless slot and one of
    LITELLM_CALLED_BY_NAME for each specialised entry, None), or (None, why not)."""
    rows = ['    "%s": "the catalogue of %s, read by the drift run that proposed it, states no window: to be read on '
            "the provider's page\"," % (name, PROVIDER_LABELS[provider])
            for provider, _, name, windowless, _, _ in slotted if windowless]
    compose_text, problem = table_lines(compose_text, WINDOW_TABLE_OPEN, rows)
    if problem:
        return None, problem
    return table_lines(compose_text, NAMED_TABLE_OPEN, [named_line(name, specialised, kept)
                                                       for _, name, specialised, kept in named])


def addition_companions(routing_text, compose_text, text, items, kind="to_verify", built=None):
    """({"routing", "compose"}, None) of what the pull request of these items carries beside its template, built on
    those two files as main has them, or (None, why not). The rows of a replaced entry leave them, as a deleted one's,
    and "built", the template the pull request carries, says which new row stands first."""
    gone, names = frozenset(replaced_names(items)), frozenset(entry_header_names(text))
    if gone:
        routing_text, compose_text = (
            "\n".join(line for number, line in enumerate(body.split("\n"))
                      if number not in companion_taken(kind_of, body, names, gone)[0])
            for kind_of, body in (("routing", routing_text), ("compose", compose_text)))
    slotted = addition_slots(text, items)
    named = addition_named(items)
    routing, problem = routing_rows(routing_text, slotted, kind, named)
    if problem:
        return None, problem
    compose, problem = window_rows(compose_text, slotted, named)
    if problem:
        return None, problem
    if gone and built is not None:
        routing = head_rows(routing, built, slotted)
    return {"routing": routing, "compose": compose}, None


def head_rows(routing_text, text, slotted):
    """"routing_text" with the row of each slot that stands first in its cascade of "text", which a model that takes the
    place of a head is written as, moved to the first rank of its router's table: the document is read in that order."""
    lines = routing_text.split("\n")
    template = text.split("\n")
    for _, router, name, *_ in slotted:
        if router not in ROUTING_TABLE_ROUTERS:
            continue
        opening = "    - %s:" % ROUTER_NAMES[router]
        start = next(index for index, line in enumerate(template) if line.rstrip() == opening)
        if next((line for line in template[start + 1:] if not line.startswith("{%")), "") != "        - %s" % name:
            continue
        table = next(index for index, line in enumerate(lines) if line.rstrip() == "### `%s`" % ROUTER_PUBLIC_NAMES[router])
        header = next(index for index in range(table + 1, len(lines)) if lines[index].startswith("|"))
        row = next(index for index in range(header + 2, len(lines)) if "| `%s` |" % name in lines[index])
        lines.insert(header + 2, re.sub(r"^\| [^|]* \|", "| 1 (tête) |", lines.pop(row)))
    return "\n".join(lines)


def routing_problem(text, new_text, routing_text, new_routing, named=()):
    """Why docs/ROUTING.md with the rows of the additions says something the file with their slots does not, where
    it said what the file said before, or None: the rows are read back by the check that holds the document, which
    holds the section of the entries called by name to LITELLM_CALLED_BY_NAME with the names of "named" declared."""
    sys.modules.setdefault("check_LiteLLM_model_drift", sys.modules[__name__])
    if str(Path(__file__).resolve().parent) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    import check_routing_document
    declared = set(check_routing_document.check_compose_template.LITELLM_CALLED_BY_NAME)
    _, before, _ = check_routing_document.check(text, routing_text, declared)
    _, after, _ = check_routing_document.check(new_text, new_routing, declared | {name for _, name, _, _ in named})
    fresh = [problem for problem in after if problem not in before]
    return fresh[0] if fresh else None


@functools.lru_cache(maxsize=256)
def keyset_render(text, given):
    return render_keyset(text, given)


def key_variable(provider):
    """The key variable of a provider, or None for one that needs none."""
    condition = SLOT_CONDITIONS.get(provider)
    return None if condition is None else "Artificial_Intelligence_LiteLLM_%s_API_key" % condition[len("has."):]


def slot_keysets_problem(text, new_text, slotted, written, gone=frozenset(), headed=frozenset()):
    """Why the slots written do not hold when only some of the keys are given, or None. Rendered with every
    key, a slot is easy; it is with a provider's key alone, or without it, that a cascade is emptied, a slot
    names an entry that is not there, or an entry of a router is left in none."""
    if not slotted:
        return None
    every = list(PROVIDER_KEY_VARIABLES)
    sets = []
    for provider in dict.fromkeys(provider for provider, _, _ in slotted):
        variable = key_variable(provider)
        sets += [(variable,) if variable else (every[0],), tuple(v for v in every if v != variable)]
    for given in dict.fromkeys(tuple(each) for each in sets):
        before, after = keyset_render(text, given), keyset_render(new_text, given)
        if not isinstance(before, dict):
            continue
        if not isinstance(after, dict):
            return "the file does not render when only %s given" % given_text(given)
        names_before = [item.get("model_name") for item in before.get("model_list") or [] if isinstance(item, dict)]
        names_after = [item.get("model_name") for item in after.get("model_list") or [] if isinstance(item, dict)]
        if [name for name in names_after if name not in written] != [name for name in names_before if name not in gone]:
            return "the model list is not the file's when only %s given" % given_text(given)
        lists_before, lists_after = fallback_lists(before), fallback_lists(after)
        for key, members in lists_before.items():
            wanted = [member for member in members if member not in gone] + [
                name for _, router, name in slotted if key[1] == router and name in names_after
                and key[0].endswith(".fallbacks") and (router, name) not in headed]
            if lists_after.get(key) != wanted:
                return "%s is not what it was plus the slots when only %s given" % (place(key), given_text(given))
        # A router the keys did not serve appears when the row of the head table gained a term for the key given: its
        # head, the first slot that renders, is the alias, and its cascade is the other slots, as the template renders it.
        for key in set(lists_after) - set(lists_before):
            slots_rendered = [name for _, router, name in slotted if key[1] == router and name in names_after]
            if not key[0].endswith(".fallbacks") or lists_after[key] != slots_rendered[1:]:
                return "a cascade appears or disappears when only %s given" % given_text(given)
        if set(lists_before) - set(lists_after):
            return "a cascade appears or disappears when only %s given" % given_text(given)
        if set(alias_drift(after)) - set(alias_drift(before)):
            return "an alias calls a model its cascade holds too when only %s given" % given_text(given)
        # A slot whose entry renders is in a cascade, and a cascade that renders names entries that render.
        targets = alias_targets(after)
        for _, router, name in slotted:
            if name in names_after and not any(name in members for key, members in lists_after.items()
                                               if key[1] == router) and targets.get(router) != name:
                return "the entry %s is in no cascade when only %s given" % (name, given_text(given))
    return None


def addition_set(text, date, kind, items, companions):
    """(the file with "items" added, the companion files written, None), or a problem as the third: what the
    pull request of "kind" would carry, read back the way it is before anything is proposed."""
    built, problem = build_additions(text, date, kind, items)
    entries_of = [each for each in items if "dropped" not in each]
    problem = problem or addition_problem(text, built, entries_of)
    written = None
    if not problem and companions:
        written, problem = addition_companions(companions[0], companions[1], text, entries_of, kind, built)
        problem = problem or routing_problem(text, built, companions[0], written["routing"], addition_named(entries_of))
    return built, written, problem


def addition_problem(text, new_text, items):
    """Why the file with the entries added does not read back as the file plus those entries, or
    None. It must render, break no offline rule the file did not already break, hold exactly the
    entries of the file and the proposed ones, and hold every cascade as it was. A comment pointed at another version
    changes none of it."""
    items = [item for item in items if "repoint" not in item]
    before, old_problems = read_template(text)
    after, problems = read_template(new_text)
    if after is None:
        return problems[0]
    fresh = [problem for problem in problems if problem not in old_problems]
    if fresh:
        return fresh[0]

    def pairs(template):
        return {(entry["name"], entry["model"]) for entry in template["active"] + template["commented"]}

    wanted = pairs(before) | {(item["name"], addition_model(item["provider"], item["id"], item.get("usage", CHAT)))
                              for item in items}
    if pairs(after) != wanted or len(after["active"]) + len(after["commented"]) != (
            len(before["active"]) + len(before["commented"]) + sum(1 for item in items if "reactivate" not in item)):
        return "the entries it reads are not the file's and the proposed ones"
    # Every cascade is what it was, plus the slots the active entries were given at the tail of their router's.
    lines_before = text.split("\n")
    headed = headed_replacements(text, items)
    active_names = {entry["name"] for entry in after["active"]}
    gone = replaced_names(items)
    if gone & active_names or not gone <= {entry["name"] for entry in after["commented"]}:
        return "an entry that is replaced is not commented out"
    expected = {key: [member for member in members if member not in gone]
                for key, members in fallback_lists(before["document"]).items()}
    slotted = []
    for item in items:
        router = (SPECIALISED_ROUTERS.get(item["specialised"]) if "specialised" in item
                  else slot_router(item["provider"], item.get("usage", CHAT)))
        if router and item["name"] in active_names and cascade_tail(lines_before, router) is not None:
            key = next((key for key in expected if key[1] == router and key[0].endswith(".fallbacks")), None)
            if key is None:
                return "the cascade of %s is not one the file reads" % ROUTER_NAMES[router]
            if (router, item["name"]) not in headed:
                expected[key].append(item["name"])
            slotted.append((item["provider"], router, item["name"]))
            twin = twin_slot(item["provider"], router, lines_before)
            if twin:
                key = next((key for key in expected if key[1] == twin and key[0].endswith(".fallbacks")), None)
                if key is None:
                    return "the cascade of %s is not one the file reads" % ROUTER_NAMES[twin]
                if (twin, item["name"]) not in headed:
                    expected[key].append(item["name"])
                slotted.append((item["provider"], twin, item["name"]))
    if fallback_lists(after["document"]) != expected:
        return "a cascade is not what it was plus the slots of the entries written"
    problem = slot_keysets_problem(text, new_text, slotted, {item["name"] for item in items}, replaced_names(items), headed)
    if problem:
        return problem
    # An entry is in the one access group its mode makes it: a key limited to a type of models reaches that
    # type and no other, which check_compose_template.py holds the template to.
    for item in items:
        entry = next(entry for entry in after["active"] + after["commented"] if entry["name"] == item["name"])
        info = entry["item"].get("model_info") if isinstance(entry["item"], dict) else None
        info = info if isinstance(info, dict) else {}
        usage = item.get("usage", CHAT)
        if info.get("mode") != USAGE_MODES.get(usage) or info.get("access_groups") != access_groups(
                item["provider"], usage, item.get("specialised")):
            return "the entry %s is not in the mode and the access group of its usage" % item["name"]
    # A keyless gateway's entry that does not blank the Authorization header is refused with a 401 at run time.
    for item in items:
        if item.get("provider") in BLANKED_AUTHORIZATION_GATEWAYS:
            entry = next(entry for entry in after["active"] + after["commented"] if entry["name"] == item["name"])
            parameters = entry["item"].get("litellm_params") if isinstance(entry["item"], dict) else None
            if not isinstance(parameters, dict) or parameters.get("extra_headers") != {"Authorization": ""}:
                return "the entry %s of a keyless gateway does not blank the Authorization header" % item["name"]
    return None


# A trailing parenthesis on a ranking entry's name ("(Reasoning)", "(Xhigh)", "(Low)") names the
# configuration its figure was measured in, which may not be the one the entry calls.
VARIANT_MARKER = re.compile(r"\([^()]*\)\s*$")


def certain_match(row):
    """Whether the ranking's entry is certainly the model: match_ranking() took it by the id, whose
    last segment less ":free", squashed, is the squashed slug or name of that one entry of the whole
    ranking and of no other, and its name carries no variant marker. A match by the provider's name
    for the model, or onto a variant, is a guess, and a ready model is not one."""
    model = row.get("model") if row else None
    return bool(model) and row["how"] == "identifiant" and not VARIANT_MARKER.search(model["name"])


def route_known(entries, provider, usage, lookup=None):
    """Whether the file already serves this usage through this provider (an entry of the mode, active or
    commented out), which is what shows LiteLLM has a route for it under the provider's prefix. An entry this run
    wrote as uncallable shows the opposite, and is not counted; nor is one written under a prefix the given lookup
    reads LiteLLM's dispatch refusing for the usage, which answers an error to every call and so proves nothing."""
    return any(not entry.get("uncallable") and entry["fields"].get("mode") == USAGE_MODES[usage]
               and (attribute(entry["fields"].get("model"), entry["fields"].get("api_base")) or (None,))[0] == provider
               and not refused_prefix(entry, usage, lookup)
               for entry in entries)


def refused_prefix(entry, usage, lookup):
    """Whether the lookup, one that did not fail, reads LiteLLM's dispatch refusing this usage under the prefix the
    entry's own "model:" starts with."""
    model = entry["fields"].get("model")
    return bool(lookup is not None and not lookup.error and isinstance(model, str)
                and lookup.answers.get((usage, model.split("/")[0])) == "unsupported")


def epoch_figure(epoch, identifier):
    """{"name", "eci"}: the capabilities index of Epoch AI for the one entry of it whose display name, squashed, is the id's
    last segment less ":free", squashed, or None: an entry that spells otherwise, two that spell alike or a figure that is
    no number is no figure. Epoch's index names a model by its display name, which carries no slug, so this is the one
    match it allows, and it is as sure as the match of the ranking by the identifier."""
    eci = epoch.get("eci") if isinstance(epoch, dict) and epoch.get("status") == "read" else None
    key = squash(re.sub(r":free$", "", identifier.rsplit("/", 1)[-1]))
    if not eci or len(key) < RANKING_MIN_KEY:
        return None
    found = [name for name in eci if squash(name) == key]
    value = figure(eci[found[0]]) if len(found) == 1 else None
    return None if value is None else {"name": safe_text(found[0], 80), "eci": value}


def sure_ranking_row(result, provider, identifier):
    """The row of the ranking of Artificial Analysis for a NEW model, when the match is certain and the ranking has a figure
    for it, or None."""
    row = ranked_row(result, provider, identifier)
    model = row["model"] if row else None
    if (model is None or (result.get("rankings") or {}).get("status") != "read" or not certain_match(row)
            or all(model.get(key) is None for key in ("intelligence", "coding", "speed"))):
        return None
    return row


def is_unmeasured(result, provider, identifier):
    """Whether neither Artificial Analysis nor Epoch AI has a figure for this NEW chat model that is matched for certain:
    it is then written all the same, at the tail of the free members of its router, and said not measured."""
    return (sure_ranking_row(result, provider, identifier) is None
            and epoch_figure(result.get("epoch"), identifier) is None)


def missing_facts(result, provider, finding, entries=(), lookup=None):
    """[(what, sentence)] of what the run does not know of a NEW model, in French. A model is ready when it knows its free
    tier, from its provider's own page or API, and, for a model that is no chat one, a route: the file already serves the
    usage through the provider, or LiteLLM's own dispatch has a handler for it under the provider's prefix. A kind with no router is no obstacle, since a free model that can be called is taken
    and called by name. A chat model needs no figure: one of Artificial Analysis or of Epoch AI places it, and without
    either it goes to the tail of the free members of its router, not measured. All it needs is that one of the two
    sources was read, so that "not measured" is what the sources say and not a failed read. A specialised model needs its
    free tier alone, and goes to the pull request to verify whatever it lacks, its kind being the run's guess."""
    missing = []
    if not finding.get("free"):
        missing.append(("free", "sa gratuité ne se lit pas dans l'API de %s" % PROVIDER_LABELS[provider]
                        if provider not in FREE_LISTED else
                        "sans clé, les réponses d'OVHcloud n'énoncent pour lui aucune limite comptée au jour ou moins"
                        if provider == "ovhcloud" else
                        "sa gratuité se lit sur la page de %s, qui ne le liste pas gratuit" % PROVIDER_LABELS[provider]))
    # A specialised model is called by name, so no figure places it, and it answers on the chat route.
    if finding["usage"] in SPECIALISED_USAGES:
        return missing
    if entry_usage(finding["usage"]) != CHAT:
        if not route_known(entries, provider, finding["usage"], route_lookup(lookup)) and litellm_verdict(
                provider, finding["usage"], entries, lookup) != "supported":
            missing.append(("route", "le fichier ne sert encore l'usage `%s` par aucune entrée de %s : rien ne montre "
                            "que LiteLLM le route sous ce préfixe" % (finding["usage"], PROVIDER_LABELS[provider])))
        return missing
    if (result.get("rankings") or {"status": "no key"})["status"] != "read" and (
            result.get("epoch") or {"status": "no key"})["status"] != "read":
        missing.append(("ranking", "ni le classement d'Artificial Analysis ni l'indice d'Epoch AI n'a été lu à cette "
                        "exécution : sans l'un des deux, « non mesuré » ne dirait rien"))
    return missing


def addition_name(provider, identifier, taken):
    """A name for a proposed entry, the way propose_name() makes them, that is no word of the file nor
    another proposal's, or None."""
    stem = suffixed_stem(provider, name_stem(identifier)[:60].strip("-") or "model")
    for extra in ["", "-" + provider, "-new"] + ["-%d" % number for number in range(2, 100)]:
        if stem + extra not in taken:
            taken.add(stem + extra)
            return stem + extra
    return None


# The providers whose text entries check_compose_template.py requires to state the length of their answer
# (LITELLM_SHORT_DEFAULT_ANSWER_PREFIXES), which no catalogue read here gives: an entry is not written for them.
SHORT_DEFAULT_ANSWER_PROVIDERS = {"groq", "cloudflare"}


def companions_for(arguments):
    """The texts of docs/ROUTING.md and check_compose_template.py an addition is written beside, when the template
    read is the repository's own, and None for another one, whose routers those files do not describe."""
    if Path(arguments.config).resolve() != CONFIG.resolve():
        return None
    return ROUTING.read_bytes().decode("utf-8"), COMPOSE_CHECK.read_bytes().decode("utf-8")


# What the gate job hands over of the decisions a person took by reacting to the comment of a model of the pull request to verify, as the
# workflow gives it in "DRIFT_DECISIONS": {"decisions": [{action, provider, id, by, on}], "notes": [{provider, id,
# code}]}. Anything of another shape is no decision at all, and the notes it carries are bounded to a few codes, each
# said in French by the body.
DECISION_NOTES = {
    "both": "les deux réactions, 👍 et 👎, sont sur le commentaire de ce modèle : il reste tel quel, et il suffit de n'en laisser qu'une",
}


def load_decisions(raw):
    """({"provider/id": {"action", "by", "on"}}, [(provider/id, code)]) from what the workflow hands over, ({}, []) for
    anything that is not exactly that shape."""
    try:
        data = json.loads(raw) if raw else None
    except ValueError:
        data = None
    if not isinstance(data, dict) or set(data) != {"decisions", "notes"} or not all(
            isinstance(data[key], list) and len(data[key]) <= 2 * PROPOSAL_LIMIT for key in data):
        return {}, []
    decisions, notes = {}, []
    for each in data["decisions"]:
        if (isinstance(each, dict) and set(each) == {"action", "provider", "id", "by", "on"}
                and each["action"] in ("keep", "drop") and isinstance(each["provider"], str) and isinstance(each["id"], str)
                and ((each["provider"] in PROVIDER_LABELS and ADDITION_ID.fullmatch(each["id"]))
                     or (each["provider"] == "link" and LINK_DECISION.fullmatch(each["id"]))) and each["by"] in DECIDERS
                and isinstance(each["on"], str) and ADDITION_DATE.fullmatch(each["on"])):
            decisions["%s/%s" % (each["provider"], each["id"])] = {key: each[key] for key in ("action", "by", "on")}
    for each in data["notes"]:
        if (isinstance(each, dict) and set(each) == {"provider", "id", "code"} and each["code"] in DECISION_NOTES
                and isinstance(each["provider"], str) and isinstance(each["id"], str)
                and ((each["provider"] in PROVIDER_LABELS and ADDITION_ID.fullmatch(each["id"]))
                     or (each["provider"] == "link" and LINK_DECISION.fullmatch(each["id"])))):
            notes.append(("%s/%s" % (each["provider"], each["id"]), each["code"]))
    return decisions, notes


def reactivations(text, entries, result, lookup=None):
    """[(report, finding, name)] of the entries this run wrote as uncallable (the comment above them says so, in the words it
    writes them in, and no other) that LiteLLM's dispatch now supports, each to be re-activated in the ready pull request as an
    addition would be: only under a provider whose API states its free tier and whose catalogue was read, and only where the
    builder accepts it on its own, so that one of them can never stop the pull request of the others."""
    lookup = route_lookup(lookup)
    if lookup is None:
        return []
    lines = text.split("\n")
    reports = {report["name"]: report for report in result["providers"]}
    found = []
    for entry in entries:
        model, mode = entry["fields"].get("model"), entry["fields"].get("mode")
        if (not entry["commented"] or entry["start"] < 2 or lines[entry["start"] - 2] != ""
                or not UNCALLABLE_NOTE.fullmatch(lines[entry["start"] - 1]) or not model):
            continue
        provider = (attribute(model, entry["fields"].get("api_base")) or (None,))[0]
        usage = next((each for each, each_mode in USAGE_MODES.items() if each_mode == mode), CHAT)
        # What OVHcloud serves without a key is read for its chat models only, and an uncallable one is of another kind.
        if (provider not in FREE_CATALOGUES or provider == "ovhcloud" or provider not in reports or reports[provider]["status"] != "read"
                or usage not in LITELLM_DISPATCH or lookup.verdict(usage, provider) != "supported"):
            continue
        prefix = litellm_id(provider, "")[0]
        if not model.startswith(prefix):
            continue
        item = {"provider": provider, "id": model[len(prefix):], "name": entry["name"], "reactivate": True}
        if usage != CHAT:
            item["usage"] = usage
        built, problem = build_additions(text, result["date"], "ready", [item])
        if problem or addition_problem(text, built, [item]):
            continue
        found.append((reports[provider], {"id": item["id"], "usage": usage, "kind": "reactivated", "reactivated": True,
                                          "missing": [], "route_by": litellm_source(lookup, usage)}, entry["name"]))
    return found


# What a paid version is compared with its older one on, beside the prices, by the name the report gives it.
COVERED_FACTS = (("window", "la fenêtre de contexte"), ("answer", "la réponse la plus longue"),
                 ("images", "la lecture d'images"), ("tools", "les appels d'outils"))
PRICE_FACTS = (("input", "d'entrée"), ("output", "de sortie"), ("cache_read", "de lecture du cache"))
# A catalogue states a price for a token (Vercel's API) or for a million of them (Anthropic's page).
PRICE_PER_MILLION = {"vercel": 1_000_000, "anthropic": 1}


def price_at(steps, length):
    return [cost for start, cost in steps if start <= length][-1]


def price_text(provider, cost):
    return "%s $" % format((cost * PRICE_PER_MILLION[provider]).normalize(), "f").replace(".", ",")


def prices_text(provider, facts):
    """"entrée 4 $, sortie 20 $, lecture du cache 0,2 $" a million tokens, each length of prompt apart."""
    out = []
    for key, label in (("input", "entrée"), ("output", "sortie"), ("cache_read", "lecture du cache")):
        steps = facts.get(key)
        if steps:
            out.append("%s %s%s" % (label, price_text(provider, steps[0][1]), "".join(
                " puis %s à partir de %d jetons" % (price_text(provider, cost), start) for start, cost in steps[1:])))
    return ", ".join(out)


def covering(provider, newer, older):
    """(why the newer version does not cover the older, the prices it raises), each a list of French phrases: the first
    for a fact the catalogue does not state or something the newer one lacks. A free one is read by gives_everything();
    a paid one must also answer as long and ask no higher price for input, output or a cache read, at every length of
    prompt the older one takes."""
    if provider in FREE_CATALOGUES:
        return [] if gives_everything(newer, older) else ["le catalogue ne montre pas qu'il donne tout ce que l'ancien donne"], []
    missing = [label for key, label in COVERED_FACTS + tuple((key, "le prix %s" % label) for key, label in PRICE_FACTS)
               if newer is None or older is None or newer.get(key) is None or older.get(key) is None]
    if missing or newer["usage"] != CHAT or older["usage"] not in (CHAT, *CHAT_LIKE_USAGES, None):
        return ["il manque au catalogue %s" % ", ".join(missing or ["le type de l'un des deux"])], []
    lacks = ["il n'a pas au moins %s de l'ancien" % label for key, label in COVERED_FACTS if newer[key] < older[key]]
    dearer = []
    for key, label in PRICE_FACTS:
        for start in sorted({start for start, _ in older[key] + newer[key] if start < older["window"]}):
            was, now = price_at(older[key], start), price_at(newer[key], start)
            if now > was:
                dearer.append("le prix %s passe de %s à %s le million de jetons%s" % (
                    label, price_text(provider, was), price_text(provider, now),
                    "" if not start else " à partir de %d jetons de demande" % start))
                break
    return lacks, dearer


def placed_names(contracts_text):
    """The entries a placement of the router contracts names: its own, or the one it is placed after."""
    lines = contracts_text.split("\n")
    anchors = placement_anchors(contracts_text)
    named, section = set(anchors.values()), None
    units = {unit["first"]: unit for unit in contract_units(contracts_text) if unit["kind"] == "item"}
    for number, line in enumerate(lines):
        if re.match(r"[A-Za-z_]", line):
            section = line.split(":", 1)[0]
        if section == "placements" and number in units:
            named.add(units[number]["subject"])
    return named


def replacement_of(result, report, finding, name, entries, lines, placed):
    """What a NEW chat model that is a newer version of an active entry of its line does of it: {"replaces", "repoints",
    "dearer", "compared", "blockers"}. None where it is a newer version of none. "replaces" is empty where "blockers" say
    why it takes no place."""
    provider = report["name"]
    standing = (result.get("standing") or {}).get(provider)
    anchor = addition_anchor(entries, provider, CHAT)
    if anchor is None or anchor["commented"] or versioned_line(provider, name) is None:
        return None

    def ours(entry):
        return ((attribute(entry["fields"].get("model"), entry["fields"].get("api_base")) or (None,))[0] == provider
                and "mode" not in entry["fields"] and versioned_line(provider, entry["name"]) is not None
                and versioned_line(provider, entry["name"])[0] == versioned_line(provider, name)[0])

    def facts(identifier):
        return None if standing is None else standing.get(identifier)

    # The cascades the slot of a new entry reaches: its router's or, in the ladder, the ones the rules move it between,
    # and their private twins.
    router = slot_router(provider, CHAT)
    reached = {"pro", "flash", "flash-lite"} if router == "flash-lite" else {router}
    reached = {ROUTER_NAMES[each] for each in reached | {PRIVATE_TWINS[each] for each in reached if each in PRIVATE_TWINS}}
    new = facts(finding["id"])
    out = {"replaces": [], "repoints": [], "dearer": [], "compared": [], "blockers": []}
    covered, older_facts = [], {}
    for entry in entries:
        if entry["commented"] or not ours(entry):
            continue
        newer = newer_version(provider, name, entry["name"])
        if newer is False:
            continue
        old = entry["name"]
        identifier = attribute(entry["fields"]["model"], entry["fields"].get("api_base"))[1]
        if newer is None:
            out["blockers"].append("leurs noms ne disent pas s'il est plus récent que `%s`" % old)
            continue
        if old in placed:
            out["blockers"].append("un placement des contrats de routeurs nomme `%s` : une personne décide de sa place" % old)
            continue
        if any(entry["fields"].get(field) != anchor["fields"].get(field)
               for field in ("api_base", "litellm_credential_name", "api_key")):
            out["blockers"].append("`%s` est appelé avec un autre compte ou une autre adresse" % old)
            continue
        if own_comment(lines, entries, entry) is None:
            out["blockers"].append("le commentaire au-dessus de `%s` n'est pas sûrement le sien" % old)
            continue
        elsewhere = sorted(cascades_holding(lines, old) - reached)
        if elsewhere:
            out["blockers"].append("`%s` a une place dans %s, que le nouveau n'aurait pas" % (
                old, " et ".join("`%s`" % each for each in elsewhere)))
            continue
        if standing is None:
            out["blockers"].append("le catalogue de %s n'a pas été lu en entier" % PROVIDER_LABELS[provider])
            continue
        why, dearer = covering(provider, new, facts(identifier))
        if why:
            out["blockers"] += ["`%s` : %s" % (old, each) for each in why]
            continue
        older_facts[old] = facts(identifier)
        out["dearer"] += ["face à `%s`, %s" % (old, each) for each in dearer]
        covered.append(old)
    if not covered and not out["blockers"]:
        return None
    out["replaces"] = covered
    for old, was in older_facts.items():
        out["compared"].append(
            "prend la place de `%s` : fenêtre %s contre %s jetons%s, images et appels d'outils au moins égaux ; par "
            "million de jetons, %s contre %s" % (
                old, new["window"], was["window"],
                "" if provider in FREE_CATALOGUES else ", réponse la plus longue %s contre %s" % (new["answer"], was["answer"]),
                prices_text(provider, new), prices_text(provider, was)))
    for entry in entries:
        if not covered or not entry["commented"] or not ours(entry):
            continue
        replaced = replaced_comment(lines, [each for each in entries if each["name"] not in covered], entry)
        theirs = attribute(entry["fields"].get("model"), entry["fields"].get("api_base"))
        if replaced and replaced[1] in covered and theirs and covering(provider, new, facts(theirs[1])) == ([], []):
            out["repoints"].append(entry["name"])
    return out


def newest_of_lines(result):
    """{(provider, line): name} of the newest of the new chat models of each line of a provider of
    REPLACEMENT_CATALOGUES: the only one that takes a place when two arrive together."""
    newest = {}
    for report in result["providers"]:
        provider = report["name"]
        if provider not in REPLACEMENT_CATALOGUES:
            continue
        for finding in report["findings"]:
            if finding["kind"] != "new" or finding["usage"] != CHAT:
                continue
            name = addition_name(provider, finding["id"], set())
            version = name and versioned_line(provider, name)
            if version and newer_version(provider, name, newest.get((provider, version[0]), name)) is not False:
                newest[(provider, version[0])] = name
    return newest


def propose_additions(text, result, link=None, companions=None, lookup=None, decisions=None):
    """{kind: {"complete", "items", "text", "body", "commit"}} for the two
    addition pull requests, every NEW finding being marked "proposed" (the kind that carries it) or
    "unproposed" (why not, in French, which the summary and the pull request of the models to verify
    show), and "missing" (what the run does not know of it, empty for a ready one). "complete" says
    whether every source the kind draws on was read: a pull request is closed over "nothing left to
    propose" only then. The bodies also carry what no entry is made of (carried_sections). With
    "companions", the texts of docs/ROUTING.md and check_compose_template.py that hold the repository's template, each
    kind also gets the two as its pull request writes them beside the template ("routing", "compose"), read back by
    the check of the document, and a text model of a provider that check requires a length of the answer of
    (SHORT_DEFAULT_ANSWER_PROVIDERS) is left to a person, no catalogue stating one. With "lookup" (by default this run's
    ROUTE_LOOKUP), what LiteLLM's own dispatch says of a kind of model under its provider settles its route: a handler of
    its own makes the model ready, and a refusal writes it commented out and not routed, as a pair of UNCALLABLE_PAIRS is.
    "decisions" is what load_decisions() returns: a model to verify that a person decided, by a reaction to its comment, is
    written as the decision says, in the ready pull request: kept, as a final entry that says who verified it and when, or
    set aside by a "drift-ignore" line; one whose entry would not read back stays to verify, and says why."""
    decisions, decision_notes = decisions if decisions is not None else ({}, [])
    result["decision_notes"] = list(decision_notes)
    result["decided"] = []
    proposals = {kind: {"complete": False, "items": []} for kind in PROPOSAL_KINDS}
    if result["unreadable"]:
        return proposals
    read = {report["name"]: report["status"] == "read" for report in result["providers"]}
    ranking = (result.get("rankings") or {"status": "no key"})["status"]
    entries = addition_entries(text.split("\n")) or []
    # The ready pull request also carries the new models of the providers recorded as paid, so it is only closed over
    # "nothing left" once their catalogues were read too.
    paid_providers = {report["name"] for report in result["providers"]
                      if paid_reason(report["name"], addition_anchor(entries, report["name"], CHAT))}
    proposals["ready"]["complete"] = all(read.get(name) for name in (*FREE_CATALOGUES, *paid_providers)) \
        and not any(report["status"] == "error" for report in result["providers"]
                    if report["name"] in REPLACEMENT_CATALOGUES) \
        and not (ranking == "error" and (result.get("epoch") or {}).get("status") != "read")
    proposals["to_verify"]["complete"] = all(read.values())
    taken = set(WORD.findall(text))
    lines = result["template_lines"] = text.split("\n")
    newest = newest_of_lines(result)
    placed = result["placed"] if "placed" in result else placed_names(CONTRACTS.read_text(encoding="utf-8"))
    claimed = set()
    candidates = {kind: [] for kind in PROPOSAL_KINDS}
    decided = []
    kept = {}
    for report in result["providers"]:
        for finding in report["findings"]:
            if finding["kind"] != "new":
                continue
            anchor = addition_anchor(entries, report["name"], finding["usage"], finding["usage"])
            name = None
            absent = route_absence(result, report["name"], finding["usage"], entries, result["date"])
            refusal = absent is not None or litellm_verdict(report["name"], finding["usage"], entries, lookup) == "unsupported"
            specialised = finding["usage"] in SPECIALISED_USAGES
            if finding.get("run_only"):
                finding["unproposed"] = (
                    "LiteLLM n'atteint aucun modèle de %s de cette tâche, que seule sa route `/ai/run` sert, donc l'entrée "
                    "répondrait une erreur à chaque appel et n'est pas écrite (`CLOUDFLARE_RUN_ONLY` de "
                    "`check_LiteLLM_model_drift.py`) : %s" % (PROVIDER_LABELS[report["name"]], CLOUDFLARE_RUN_ONLY))
            elif not servable(report["name"], finding["usage"]) and not specialised:
                finding["unproposed"] = by_hand_reason(finding["usage"], report["name"])
            elif not ADDITION_ID.fullmatch(finding["id"]):
                finding["unproposed"] = "son identifiant n'a pas une forme que le workflow écrit dans le fichier"
            elif anchor is None:
                finding["unproposed"] = "le fichier n'a aucune entrée de ce fournisseur sur laquelle modeler la sienne"
            elif specialised and (anchor["commented"] or refusal or priced_reason(report["name"], finding, result["date"])):
                finding["unproposed"] = by_hand_reason(finding["usage"], report["name"])
            elif (companions and not anchor["commented"] and (entry_usage(finding["usage"]) == CHAT or specialised)
                  and report["name"] in SHORT_DEFAULT_ANSWER_PROVIDERS and not finding.get("priced")
                  and not (finding.get("limits") or {}).get("max_completion_tokens")):
                finding["unproposed"] = ("`check_compose_template.py` exige d'une entrée de texte de %s la longueur de "
                                         "sa réponse (`max_tokens` ou `max_completion_tokens`), qu'aucun catalogue lu "
                                         "ne donne : l'entrée s'écrit à la main, avec la longueur choisie"
                                         % PROVIDER_LABELS[report["name"]])
            elif (not refusal and not priced_reason(report["name"], finding, result["date"]) and not anchor["commented"]
                  and slot_refusal(report["name"], entry_usage(finding["usage"]), SPECIALISED_ROUTERS.get(finding["usage"]))):
                finding["unproposed"] = ("le workflow ne sait pas lui donner la place que son routeur exige : %s ; "
                                         "son entrée s'écrit à la main, avec la table `head` du modèle de "
                                         "configuration" % slot_refusal(report["name"], entry_usage(finding["usage"]),
                                                                        SPECIALISED_ROUTERS.get(finding["usage"])))
            elif (report["name"], finding["usage"]) == ("cloudflare", "embeddings") and anchor["fields"].get(
                    "api_base") not in OPENAI_ENV_BASES:
                finding["unproposed"] = ("le fichier n'a aucune entrée d'embeddings de Cloudflare, dont l'`api_base` "
                                         "se lit dans l'environnement, sur laquelle modeler la sienne")
            else:
                name = addition_name(report["name"], finding["id"], taken)
                if name is None:
                    finding["unproposed"] = "aucun nom libre pour son entrée"
            if name is not None:
                # A provider whose row says its API has no free tier: the answer is known, and is written as the
                # entry, commented out and paid, which a person has nothing to decide on.
                # A kind LiteLLM's dispatch refuses under the provider's prefix is written the same way, commented out and
                # not routed, and for the same reason nothing is left to a person: it would answer an error to every call.
                # Paid wins over uncallable: a model that costs money stays paid the day LiteLLM learns to call it.
                finding["paid"] = (paid_reason(report["name"], anchor)
                                   or priced_reason(report["name"], finding, result["date"]))
                finding["uncallable"] = None if finding["paid"] or not refusal else (
                    absent or litellm_uncallable(report["name"], finding["usage"], entries, lookup, result["date"]))
                finding["set_aside"] = bool(finding["uncallable"])
                finding["missing"] = [] if finding["paid"] or finding["uncallable"] else missing_facts(
                    result, report["name"], finding, entries, lookup)
                version = versioned_line(report["name"], name)
                if (report["name"] in REPLACEMENT_CATALOGUES and finding["usage"] == CHAT and version
                        and not finding["paid"] and not finding["uncallable"]
                        and newest.get((report["name"], version[0])) == addition_name(report["name"], finding["id"], set())):
                    plan = replacement_of(result, report, finding, name, entries, lines, placed)
                    if plan and not set(plan["replaces"]) & claimed:
                        paid_provider = report["name"] not in FREE_CATALOGUES
                        if plan["replaces"] and (paid_provider or not finding["missing"]):
                            claimed.update(plan["replaces"])
                            finding["replacement"] = plan
                            if paid_provider:
                                # Its price is no obstacle once it takes the place of one that costs as much.
                                finding["missing"] = [each for each in finding["missing"] if each[0] != "free"]
                                finding["missing"] += [("price", each) for each in plan["dearer"]]
                        elif paid_provider:
                            finding["missing"] += [("replace", "il ne prend la place d'aucune entrée : %s" % each)
                                                   for each in plan["blockers"]]
                        # A free one goes beside an older version it cannot replace, as a paid one does that replaces another.
                        if plan["blockers"] and (finding.get("replacement") or not paid_provider):
                            finding["kept_beside"] = " ; ".join(plan["blockers"])
                if (not finding["missing"] and not finding["paid"] and not finding["uncallable"]
                        and litellm_verdict(report["name"], finding["usage"], entries, lookup) == "supported"):
                    finding["route_by"] = litellm_source(route_lookup(lookup), finding["usage"])
                # A chat model no ranking measures for certain is not held back: it goes to the tail of the free members.
                finding["unmeasured"] = bool(not finding["missing"] and not finding["paid"] and not finding["uncallable"]
                                             and entry_usage(finding["usage"]) == CHAT and is_unmeasured(result, report["name"], finding["id"]))
                full = "%s/%s" % (report["name"], finding["id"])
                # A specialised model is to verify whatever the run knows of it, so a reaction to its comment decides it too.
                # A model whose kind its provider's catalogue states by a tag, and that a router holds, is not a guess a person
                # confirms: it is ready as soon as its free tier is known.
                to_confirm = specialised and finding["usage"] not in SPECIALISED_ROUTERS
                decision = decisions.get(full) if ((finding["missing"] or to_confirm) and not finding["paid"]
                                                   and not finding["uncallable"]) else None
                if decision is not None:
                    trial = decided_item(report, finding, name, decision, result)
                    built, problem = build_additions(text, result["date"], "ready", [trial])
                    kept_trial = [] if "dropped" in trial else [trial]
                    problem = problem or (addition_problem(text, built, kept_trial) if kept_trial else None)
                    if not problem and companions and kept_trial:
                        written, problem = addition_companions(companions[0], companions[1], text, kept_trial, "ready", built)
                        problem = problem or routing_problem(text, built, companions[0], written["routing"],
                                                             addition_named(kept_trial))
                    if problem:
                        result["decision_notes"].append((full, "refused: " + code_span(problem)))
                    else:
                        finding["decided"] = decision
                        finding["missing"] = []
                        finding["unmeasured"] = bool(trial.get("unmeasured"))
                        result["decided"].append((full, decision))
                        decided.append((report, finding, name))
                        continue
                # A person confirms the kind, which the card or the id only suggests.
                candidates["to_verify" if finding["missing"] or to_confirm else "ready"].append((report, finding, name))
    candidates["ready"] += reactivations(text, entries, result, lookup) + replacement_candidates(text, result, companions, lookup)
    # The models an entry routes come before what routes nothing, paid, uncallable or a comment pointed at another version,
    # so that a batch of the second never pushes one of the first past the cap: those wait a run, and would route nothing
    # meanwhile. The sort is stable.
    candidates["ready"].sort(key=lambda each: bool(each[1].get("paid") or each[1].get("uncallable") or each[1].get("repointed")))
    # A person's decision is not capped out by the models the run found.
    candidates["ready"] = decided + candidates["ready"]

    for kind in PROPOSAL_KINDS:
        chosen = candidates[kind]
        for _, finding, _ in chosen[PROPOSAL_LIMIT:]:
            finding["unproposed"] = "au-delà des %d entrées qu'une pull request porte" % PROPOSAL_LIMIT
        chosen = chosen[:PROPOSAL_LIMIT]
        sheets = result.get("new_sheets") or {}
        while chosen:
            items = []
            for report, finding, name in chosen:
                if finding.get("decided"):
                    items.append(decided_item(report, finding, name, finding["decided"], result))
                    continue
                if finding.get("repointed"):
                    items.append({"provider": report["name"], "id": finding["id"], "name": name, "repoint": finding["repointed"]})
                    continue
                if finding.get("reactivated") == REPLACED:
                    items.append(replaced_item(report["name"], name, finding))
                    continue
                item = {"provider": report["name"], "id": finding["id"], "name": name}
                sheet = sheets.get("%s/%s" % (report["name"], finding["id"]))
                if finding["usage"] in SPECIALISED_USAGES:
                    item["specialised"] = finding["usage"]
                    if sheet and addition_sheet_fits(sheet):
                        item["sheet"] = dict(sheet)
                elif entry_usage(finding["usage"]) != CHAT:
                    item["usage"] = finding["usage"]
                elif sheet and addition_sheet_fits(sheet):
                    item["sheet"] = dict(sheet)
                if finding.get("reactivated"):
                    item["reactivate"] = True
                elif finding.get("uncallable"):
                    item["uncallable"] = finding["uncallable"]
                elif finding.get("paid"):
                    item["paid"] = finding["paid"]
                elif finding.get("limits") and addition_limits_fit(finding["limits"]):
                    item["limits"] = dict(finding["limits"])
                if kind == "ready" and finding.get("unmeasured"):
                    item["unmeasured"] = True
                if kind == "ready":
                    item.update(replacement_keys(finding))
                items.append(item)
            built, written, problem = addition_set(text, result["date"], kind, items, companions)
            if problem:
                # What the file cannot take costs that model alone: each is tried on its own, and those refused
                # alone are set aside with their own reason, the others tried again together. Where none is
                # refused alone, it is their sum that is, and the whole set goes.
                alone = [addition_set(text, result["date"], kind, [item], companions)[2] for item in items] \
                    if len(items) > 1 else [problem]
                if not any(alone):
                    alone = [problem] * len(items)
                for (_, finding, _), why in zip(chosen, alone):
                    if why:
                        finding["unproposed"] = ("le fichier que la pull request porterait ne se relit pas : %s"
                                                 % code_span(why))
                # A pull request whose models were refused is not one left with nothing to propose, and is not closed.
                proposals[kind]["complete"] = False
                chosen = [each for each, why in zip(chosen, alone) if not why]
                continue
            body = render_additions_body(result, kind, chosen, entries, link, items=items)
            if len(body) <= BODY_LIMIT:
                proposals[kind].update(items=items, text=built, body=body,
                                       commit=render_additions_commit(result, kind, chosen))
                if written:
                    proposals[kind].update(written)
                kept[kind] = chosen
                break
            chosen.pop()[1]["unproposed"] = "le corps de la pull request dépasserait la taille que GitHub accepte"
        for _, finding, _ in chosen:
            finding["proposed"] = kind
    # Once every NEW finding is marked, so that what a body carries apart is final. The ready pull
    # request carries the models free again, its free tier being the same fact; the other one when it
    # alone is open. A section that would take a body past the limit loses its entries first, then
    # itself: it is in the run's summary all the same.
    back = next((kind for kind in PROPOSAL_KINDS if proposals[kind]["items"]), None)
    for kind, chosen in kept.items():
        for snippets in (True, False):
            carried = carried_sections(result, kind, back, snippets)
            if not carried:
                break
            body = render_additions_body(result, kind, chosen, entries, link, carried, proposals[kind]["items"])
            if len(body) <= BODY_LIMIT:
                proposals[kind]["body"] = body
                break
    result["proposals"] = {kind: len(proposals[kind]["items"]) for kind in PROPOSAL_KINDS}
    result["repointed"] = sum(len(item.get("repoints", ())) + ("repoint" in item) for item in proposals["ready"]["items"])
    return proposals


def replacement_keys(finding):
    """The keys of the item of a model that takes the place of others: the entries it replaces, the older versions whose
    comment then names it, and whether a person accepted a higher price."""
    plan = finding.get("replacement")
    if not plan:
        return {}
    keys = {"replaces": list(plan["replaces"])}
    if plan["repoints"]:
        keys["repoints"] = list(plan["repoints"])
    if plan["dearer"]:
        keys["dearer"] = True
    return keys


def decided_item(report, finding, name, decision, result):
    """The item of the ready pull request that a person's decision makes of a model to verify: the item the run would
    have written for a ready one, marked verified by the person and the day, or only the three fields and the mark of a
    model set aside."""
    base = {"provider": report["name"], "id": finding["id"], "name": name}
    if decision["action"] == "drop":
        return dict(base, dropped={"by": decision["by"], "on": decision["on"]})
    item = dict(base)
    sheet = (result.get("new_sheets") or {}).get("%s/%s" % (report["name"], finding["id"]))
    specialised = finding["usage"] in SPECIALISED_USAGES
    if specialised:
        item["specialised"] = finding["usage"]
    elif entry_usage(finding["usage"]) != CHAT:
        item["usage"] = finding["usage"]
    if sheet and addition_sheet_fits(sheet) and "usage" not in item:
        item["sheet"] = dict(sheet)
    if finding.get("limits") and addition_limits_fit(finding["limits"]):
        item["limits"] = dict(finding["limits"])
    # A specialised model is called by name, so no figure places it.
    if not specialised and entry_usage(finding["usage"]) == CHAT and is_unmeasured(result, report["name"], finding["id"]):
        item["unmeasured"] = True
    item.update(replacement_keys(finding))
    return dict(item, verified={"by": decision["by"], "on": decision["on"]})


def carried_sections(result, kind, back, snippets):
    """What the addition pull request of "kind" carries beside its entries, in French: the commented-out
    models free again (kind "back"), in the pull request "back" names,
    and, in the one of the models to verify, every NEW model no pull request proposes, with why and the
    entry to complete, and the comments this run could not correct (replacements_section)."""
    out = []
    returning = [(report, finding) for report in result["providers"] for finding in report["findings"]
                 if finding["kind"] == "back"]
    if returning and kind == back:
        out += ["## De nouveau gratuits", "",
                "Entrées commentées du fichier dont la variante `:free` est au catalogue d'OpenRouter, à "
                "0 $, ou qu'OVHcloud sert de nouveau sans clé avec une limite comptée au jour ou moins : "
                "relire la raison écrite au-dessus de chacune, et la décommenter, dans un commit à "
                "part, si elle ne tient plus. Cette pull request ne les touche pas.", ""]
        out += capped([finding_line(report, finding) for report, finding in returning]) + [""]
    left = [(report, finding) for report in result["providers"] for finding in report["findings"]
            if finding["kind"] == "new" and not finding.get("proposed")]
    if left and kind == "to_verify":
        taken = set(result.get("names", ()))
        out += [UNCARRIED_HEADING, "",
                "Le fichier ne les connaît pas, mais le workflow ne sait pas écrire leur entrée, pour la "
                "raison donnée à chacun : ils sont listés ici, avec l'entrée à compléter quand c'est "
                "un modèle de chat, à ajouter dans un commit sur cette branche, à commenter avec sa "
                "raison, ou à écarter par une ligne "
                "`# drift-ignore: <fournisseur>/<id> -- <raison>`." + (
                    " Coller l'entrée telle quelle l'active ; la clé et l'`api_base` sont ceux de la "
                    "plupart des entrées existantes du même fournisseur." if snippets else ""), ""]
        out += capped([new_model_line(report, finding, snippets, taken) for report, finding in left]) + [""]
    return out + (replacements_section(result) if kind == "to_verify" else [])


def write_ordered(folder, prefix, ordering, template_text, routing_text, scores_text):
    """Beside "<prefix>_template.j2", the same template with its cascades in the order the rules give from the figures
    "<prefix>_scores.json" holds, as "<prefix>_template_ordered.j2", and the routing document the pull request carries in
    that order as "<prefix>_routing_ordered.md". The files of an earlier run are removed first; none is written where the
    order cannot be computed, and the job that writes then pushes the template as it is, which the check of the pull
    request refuses and says why."""
    for suffix in ("template_ordered.j2", "routing_ordered.md"):
        (folder / ("%s_%s" % (prefix, suffix))).unlink(missing_ok=True)
    ordered = (ordering(template_text, routing_text, scores_text)
               if ordering and template_text is not None and scores_text is not None else None)
    if ordered:
        (folder / ("%s_template_ordered.j2" % prefix)).write_bytes(ordered[0].encode("utf-8"))
        if routing_text is not None:
            (folder / ("%s_routing_ordered.md" % prefix)).write_bytes(ordered[1].encode("utf-8"))


def write_proposals(directory, proposals, date, scores=None, ordering=None):
    """"proposals.json" (the date, and for each kind whether it is complete and its items: what the job
    that writes builds from), and for each kind that has items its body, its commit message and the
    file as built here, which that job requires its own to equal, and, when "scores" is given (a function
    of the text of a template that returns the figures file for it, or None), the figures of the
    entries of that file. A file of an earlier run is removed first."""
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    data = {"date": date}
    for kind in PROPOSAL_KINDS:
        part = proposals[kind]
        data[kind] = {"complete": part["complete"], "items": part["items"]}
        for suffix, key in (("body.md", "body"), ("commit.txt", "commit"), ("template.j2", "text")):
            path = folder / ("%s_%s" % (kind, suffix))
            path.unlink(missing_ok=True)
            if part["items"]:
                path.write_bytes(part[key].encode("utf-8"))
        path = folder / ("%s_scores.json" % kind)
        path.unlink(missing_ok=True)
        written = scores(part["text"]) if scores and part["items"] else None
        if written is not None:
            path.write_bytes(written.encode("utf-8"))
        write_ordered(folder, kind, ordering, part["text"] if part["items"] else None, part.get("routing"), written)
    (folder / "proposals.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


def branch_link(variable):
    """Where the open pull request of the branch the workflow names in "variable" is."""
    server = os.environ.get("GITHUB_SERVER_URL")
    repository = os.environ.get("GITHUB_REPOSITORY")
    branch = os.environ.get(variable)
    if server and repository and branch:
        return "%s/%s/pulls?q=is%%3Apr+is%%3Aopen+head%%3A%s" % (
            server, repository, urllib.parse.quote(branch, safe=""))
    return None


def keyed(provider):
    """Whether the catalogue of "provider" is read with a key."""
    return next(variable for name, _, variable, _, _, _ in PROVIDERS if name == provider) is not None


def catalogue_command(provider, identifier, variable):
    """A command that prints what "provider" says of the model "identifier", and nothing secret: the
    provider's own route for one model where it has one, else its list filtered to that id. A keyed
    one runs in the LiteLLM container, whose environment holds the key under the name the entry reads
    it from, and prints the model's description, never the key. "identifier" is an ADDITION_ID and
    "variable" the name an environment variable is read under, so neither can end a quoted string of the
    shell or of Python."""
    pick = "answer"
    if provider in LOOKUPS:
        url = '"%s"' % (LOOKUPS[provider] + urllib.parse.quote(identifier, safe="/"))
    elif provider in ACCOUNT_VARIABLES:
        # The account's identifier is read where the key is, in the container, and never written here.
        head, tail = catalogue_url(provider).split("{account_id}")
        url = '"%s" + os.environ["CLOUDFLARE_ACCOUNT_ID"] + "%s&search=%s"' % (
            head, tail.split("?")[0] + "?per_page=%d" % CLOUDFLARE_PER_PAGE,
            urllib.parse.quote(identifier.rsplit("/", 1)[-1], safe=""))
        pick = '[model for model in answer.get("result", []) if model.get("name") == "%s"]' % identifier
    else:
        url = '"%s"' % catalogue_url(provider)
        pick = '[model for model in answer.get("data", []) if model.get("id") == "%s"]' % identifier
    headers = '"User-Agent": "%s"' % USER_AGENT
    if keyed(provider):
        headers += (', "x-goog-api-key": os.environ["%s"]' % variable if provider == "gemini"
                    else ', "Authorization": "Bearer " + os.environ["%s"]' % variable)
    program = ('import json, os, urllib.request; request = urllib.request.Request(%s, headers={%s}); '
               "answer = json.load(urllib.request.urlopen(request, timeout=30)); "
               "print(json.dumps(%s, indent=1))" % (url, headers, pick))
    if keyed(provider):
        return ('docker exec "$(docker ps --quiet --filter name=litellm | head -n 1)" python3 -c \'%s\''
                % program)
    return "python3 -c '%s'" % program


def proposals_section(result):
    """The pointer of the summary to the two addition pull requests, in French."""
    counts = result.get("proposals")
    if not counts or not any(counts.values()):
        return []
    repointed = result.get("repointed", 0)
    out = ["## Ajouts proposés par pull request", "",
           "Les nouveaux modèles ne sont plus listés ici : chacun est proposé, avec son entrée, par l'une de "
           "deux pull requests que le workflow tient à jour, celle des modèles prêts se fusionnant seule sous ses conditions.", ""]
    for kind, text in (("ready", "prêts, dont l'exécution sait tout ce qu'un ajout demande"),
                       ("to_verify", "à vérifier, en brouillon, avec pour chacun l'information qui manque "
                                     "et comment l'obtenir")):
        if counts.get(kind):
            link = branch_link(PROPOSAL_BRANCHES[kind])
            corrected = repointed if kind == "ready" else 0
            what = [count_phrase(count, *words) for count, words in (
                (counts[kind] - corrected, ("modèle", "modèles")),
                (corrected, ("commentaire d'une version plus ancienne corrigé", "commentaires de versions plus anciennes corrigés")))
                if count]
            out.append("- %s : %s%s." % (text, " et ".join(what), " ([la pull request](%s))" % link if link else ""))
    return out + [""]


def figures_text(model, how, certain=False):
    return ("intelligence %s, code %s, vitesse %s jetons/s, prix mixte %s $/M jetons, d'après « %s », %s" % (
        figure_text(model["intelligence"]), figure_text(model["coding"]), figure_text(model["speed"]),
        figure_text(model["price"]), safe_text(model["name"], 80),
        "rapprochement sûr" if certain else "rapproché par %s : à vérifier" % (
            "l'identifiant" if how == "identifiant" else "le nom")))


def ranked_row(result, provider, identifier):
    return next((row for row in (result.get("ranked") or []) + (result.get("ranked_again") or [])
                 if (row["provider"], row["id"]) == (provider, identifier)), None)


# The router each usage other than embeddings is served through, by the name a client types.
USAGE_ROUTERS = {"speech": "tts", "transcription": "stt", "decision": "decision", "extraction": "extraction",
                 "rerank": "rerank", "image": "image", "image_edit": "image_edit"}


def usage_lines(usage):
    """What a proposed model of a usage other than chat is placed by, as list items in French: no ranking
    measures it, and where it goes is a person's to say."""
    if usage == "embeddings":
        return ["**Aucun routeur** : un modèle d'embeddings s'appelle par son nom, seul, et aucune cascade ni "
                "aucun alias ne le porte (les vecteurs de deux modèles ne se comparent pas). Dimension du "
                "vecteur à lire sur la première réponse, pas sur une page."]
    if usage == "realtime":
        return ["**Aucun routeur** : un modèle de l'API Live tient une session ouverte, qu'aucune cascade ne rejoue "
                "sur un autre membre ; il s'appelle par son nom, comme les entrées Live du fichier."]
    if usage in SPECIALISED_ROUTERS:
        return ["**Routeur de son type** : un modèle de jeu de rôle va dans le groupe `%s` et en queue de la cascade de `%s`, "
                "avec ses lignes dans `docs/ROUTING.md` ; sa place se règle ensuite par les contrats." % (
                    SPECIALISED_GROUPS[usage], ROUTER_PUBLIC_NAMES[SPECIALISED_ROUTERS[usage]])]
    if usage in SPECIALISED_USAGES:
        return ["**Aucun routeur** : un modèle spécialisé reste hors des cascades générales et s'appelle par son nom ; "
                "le commit le déclare dans `LITELLM_CALLED_BY_NAME` de `check_compose_template.py` et dans la section des "
                "entrées appelées par leur nom de `docs/ROUTING.md`. S'il a un routeur de son type qui l'appelle par sa "
                "route, c'est là qu'il va, ses deux déclarations retirées."]
    if usage not in USAGE_ROUTERS:
        return ["**Aucun routeur** : la passerelle n'a ni routeur ni client pour ce type de modèle, et l'entrée "
                "s'appelle par son nom, hors de toute cascade : un modèle gratuit qui s'appelle est pris, que "
                "l'un de ses clients s'en serve ou non, et aucune déclaration de plus n'est requise d'un type que "
                "aucun routeur ne juge. L'écarter, c'est la ligne `drift-ignore`."]
    router = ROUTER_PUBLIC_NAMES[USAGE_ROUTERS[usage]]
    return ["**Place laissée à une personne** : aucun classement ne mesure ce modèle, et l'ordre de la cascade de "
            "`%s` se règle à la main, sans règle qui dise où il va : l'entrée est en queue de cette cascade, la "
            "place sûre, et se déplace dans un commit sur cette branche (avec la table `head` du modèle de "
            "configuration si elle devient le premier membre)." % router]


def slot_sentence(provider, usage, name, commented):
    """Where the entry written for a model is put in the cascades, in French."""
    router = SPECIALISED_ROUTERS.get(usage) or slot_router(provider, entry_usage(usage))
    if commented:
        return "Aucune cascade : l'entrée est commentée, sa raison étant provisoire."
    if router is None:
        return ("Aucune cascade : un modèle d'embeddings s'appelle par son nom, et la passerelle n'a pas de routeur "
                "pour ce type de modèle." if usage == "embeddings" else
                "Aucune cascade : une session de l'API Live s'appelle par son nom." if usage == "realtime" else
                "Aucune cascade : un modèle spécialisé s'appelle par son nom, déclaré comme tel à côté du modèle de "
                "configuration." if usage in SPECIALISED_USAGES else
                "Aucune cascade : la passerelle n'a pas de routeur pour ce type de modèle, l'entrée s'appelle par "
                "son nom.")
    condition = slot_condition(provider, router)
    member = provider in ROUTER_MEMBER_PROVIDERS.get(router, ())
    return ("Cascade : en **queue** de `%s`%s, la place sûre, à déplacer à la relecture.%s" % (
        ROUTER_NAMES[router], " sous `{%% if %s %%}`" % condition if condition else "",
        " Ce fournisseur est membre du routeur sans en être la clé : la ligne `head` du modèle de configuration reçoit "
        "un terme `if %s` pour son premier membre (s'il n'en a pas déjà un), de sorte que le routeur existe aussi avec "
        "sa seule clé." % condition if member and condition else ""))


def placing_lines(result, provider, identifier, usage=CHAT):
    """What the rankings say of a proposed model, as list items: its figures of Artificial Analysis and the place they
    would give it in each router, the capabilities index of Epoch AI, or that neither measures it for certain, which
    sends it to the end of the free members and never out of the list. The second value is always None: an
    unmeasured model is no reason to set it aside. A model of another usage has no ranking: see usage_lines()."""
    if entry_usage(usage) != CHAT:
        return usage_lines(usage), None
    ranking = result.get("rankings") or {"status": "no key"}
    epoch = result.get("epoch") or {"status": "no key"}
    row = ranked_row(result, provider, identifier)
    model = row["model"] if row else None
    lines = []
    if ranking["status"] != "read":
        lines.append("Artificial Analysis : classement non lu à cette exécution, aucun chiffre pour le placer.")
    elif model is None or all(model.get(key) is None for key in ("intelligence", "coding", "speed")):
        why = ("plusieurs entrées du classement portent ce nom, aucune n'est retenue"
               if row and row["how"] == "ambigu" else
               "le classement le connaît, sans aucun chiffre" if model else
               "aucune entrée du classement ne s'écrit comme lui")
        lines.append("Artificial Analysis : %s." % why)
    else:
        lines.append("Classement : %s." % figures_text(model, row["how"], certain_match(row)))
        if row["places"]:
            lines += ["Places suggérées :"] + ["  - " + place_text(router, row["places"][router])
                                               for router, _ in RANKING_ROUTERS if router in row["places"]]
        else:
            lines.append("Aucune place suggérée : aucun routeur n'a de membre classé sur le chiffre qui "
                         "le départage.")
    found = epoch_figure(epoch, identifier)
    if found:
        lines.append("Epoch AI : indice de capacités %s, d'après « %s », rapprochement sûr (son nom, une fois ramené aux "
                     "lettres et chiffres, est celui de l'identifiant)." % (figure_text(found["eci"]), found["name"]))
    elif epoch["status"] == "read":
        lines.append("Epoch AI : aucune entrée de son indice de capacités ne s'écrit comme lui.")
    else:
        lines.append("Epoch AI : archive non lue à cette exécution.")
    if is_unmeasured(result, provider, identifier):
        if ranking["status"] == "read" or epoch["status"] == "read":
            lines.append("**Non mesuré** : ni Artificial Analysis ni Epoch AI n'a de chiffre sûr pour lui. Il va en queue "
                         "des membres gratuits des routeurs qui le tiennent, jamais hors de la liste.")
        else:
            lines.append("**Non placé** : ni Artificial Analysis ni Epoch AI n'a été lu à cette exécution, rien ne le "
                         "place. Il va en queue des membres gratuits des routeurs qui le tiennent, jamais hors de la liste.")
    return lines, None


def yaml_fence(lines, indent=""):
    return ["%s```yaml" % indent] + ["%s%s" % (indent, line) for line in lines] + ["%s```" % indent]


# How to get each fact a model to verify lacks, in French.
MISSING_HOWTO = {
    "ranking": "attendre l'exécution suivante, qui lit l'un des deux (Artificial Analysis, <%s>, ou Epoch AI) ; sans "
               "chiffre sûr d'aucun des deux, le modèle est écrit « non mesuré », en queue des membres gratuits" % RANKING_SITE,
    "route": "la recherche dans le code de LiteLLM n'a pas tranché (type de modèle sans recherche, fournisseur servi par son "
             "client générique, ou LiteLLM non lu à cette exécution, ce que dit le début du rapport) : appeler le modèle par son "
             "nom depuis la passerelle une fois l'entrée fusionnée, ou lire la documentation de LiteLLM pour ce fournisseur et "
             "cet usage ; si la route n'existe pas, supprimer l'entrée et écrire la ligne `drift-ignore` ci-dessous",
}


# How each catalogue that states a free tier says it, for the body of the pull request of the ready models.
FREE_READINGS = {"openrouter": "un identifiant `:free`, un prix de 0 en entrée comme en sortie, le texte pour seule sortie",
                 "kilo": "le drapeau `isFree`, le texte pour seule sortie",
                 "requesty": "`input_price` et `output_price` à 0",
                 "vercel": "`availableToFreeTier` à `true` sur sa page des modèles (son API ne le dit pas)",
                 "groq": "le modèle figure au tableau du plan gratuit (`freeRows`) de sa page des limites, dont la ligne "
                         "donne aussi les limites que l'entrée écrit (son API ne dit rien de la gratuité)",
                 "zai": "ses colonnes « Input » et « Output » disent toutes deux « Free » sur sa page des prix (son API "
                        "ne dit rien de la gratuité)",
                 "cloudflare": "l'allocation gratuite de 10 000 « Neurons » par jour est celle du compte entier : tout "
                               "modèle est gratuit, sauf ceux que la note de sa page des prix dit exiger un moyen de paiement "
                               "(son API ne dit rien de la gratuité)",
                 "axforge": "les 3 millions de jetons gratuits par période de 30 jours sont ceux du compte et paient les "
                            "modèles que sa page des prix tarife au jeton ; un modèle qu'elle tarife à ce qu'il produit (une "
                            "image, une minute, des caractères, une page) est écrit payant (son API ne dit aucun prix)",
                 "ovhcloud": "cette page donne le prix avec une clé ; sans clé, l'en-tête des réponses dit la limite de chaque "
                             "modèle de texte, et un modèle est gratuit quand elle est comptée au jour ou moins (un appel par "
                             "an, la limite de la plupart, n'en fait pas un modèle gratuit)",
                 "synap": "le seul modèle que sa page de l'offre gratuite nomme, lue à l'adresse que la page lit elle-même, est "
                          "gratuit, et tout autre modèle de son catalogue est écrit payant (son catalogue ne marque aucun "
                          "modèle gratuit)",
                 "bazaarlink": "un identifiant `:free` et un prix de 0 en entrée comme en sortie, le texte pour seule sortie ; "
                               "le routeur de la passerelle elle-même (`owned_by` `bazaarlink`) n'est jamais proposé",
                 "meganova": "l'étiquette `free` de son catalogue et un prix de 0 en entrée comme en sortie, quel que soit le palier "
                             "de compte qui ouvre le quota (un modèle dont le quota est nul au premier palier porte la même "
                             "étiquette, et le gabarit le garde commenté)",
                 "typhoon": "sa FAQ dit que toute l'API est gratuite (« a research showcase and free to use ») et son catalogue ne "
                            "donne aucun prix : tout identifiant listé est donc proposé gratuit, et son genre vient de l'identifiant "
                            "(`ocr` : un lecteur de page servi en chat, `asr` : une transcription, sinon un modèle réglé pour le thaï)",
                 "moondream": "sa page des tarifs donne à chaque compte 5 $ de crédit d'usage par mois, dépensés aux prix que son catalogue "
                              "donne : aucun modèle n'y est à 0 ni marqué gratuit, donc tout modèle listé est proposé gratuit, et "
                              "c'est un modèle de vision réglé pour la détection et la lecture d'images, appelé par son nom",
                 "inpherio": "sa liste publique de la place de marché donne à un modèle gratuit un `free_tier` (appels par heure, "
                             "réponse la plus longue d'un appel), et son genre vient du type (`embedding`, `stt`, `decision`) et des "
                             "étiquettes (`safety` : un classifieur de sécurité, `router` : un modèle qui ne rend que des appels d'outils) ; "
                             "elle ne tient que les modèles servis à cet instant, d'où l'absence qui n'est jamais une disparition",
                 "sealion": "sa FAQ dit que l'API gratuite est un palier d'essai de 10 requêtes par minute et son catalogue, que seule "
                            "une clé lit, ne donne aucun prix : tout identifiant listé est donc proposé gratuit, et son genre vient de "
                            "l'identifiant (`embed` : un modèle de vecteurs, `guard` : un classifieur de sécurité, sinon un modèle réglé "
                            "pour les langues d'Asie du Sud-Est), appelé par son nom"}
FREE_READING = " ; ".join("chez %s, <%s> : %s" % (
    PROVIDER_LABELS[name], FREE_PAGES[name][0] if name in FREE_PAGES
    else INCOMPLETE_CATALOGUES[name]["free_listing"] if name in FREE_LISTED else catalogue_url(name), reading)
    for name, reading in FREE_READINGS.items())


# What the commit writes beside each entry, said in the body of both pull requests of additions.
ADDITIONS_COMPANIONS_TEXT = (
    "L'entrée de texte porte la fiche que le catalogue de son fournisseur donne (`max_input_tokens`, "
    "`max_output_tokens`, `supports_vision`, et seulement ce qu'il en donne). Un membre de la cascade de `Auto-Flash-Lite`, "
    "`Auto-Fiction` ou `Auto-Paid` a aussi sa ligne à la fin du tableau de son routeur dans `docs/ROUTING.md`, la "
    "facturation, le niveau, les chiffres et la raison y étant marqués « à compléter », et, si son catalogue ne donne "
    "pas de fenêtre de contexte, sa ligne dans `LITELLM_WINDOW_UNPUBLISHED` de `check_compose_template.py`, qui le "
    "dispense d'en déclarer une : chaque contrôle passe, et ce qui reste à écrire est marqué.")


# What the body of the ready pull request says of the models recorded as paid.
ADDITIONS_PAID_TEXT = ("Les nouveaux modèles d'un fournisseur dont la ligne de `LITELLM_FREE_API_TIER` dit que son API "
                       "n'a pas d'offre gratuite sont écrits ici directement, commentés et payants, plutôt que "
                       "proposés « à vérifier » : la réponse est connue d'avance. Le jour où une personne change "
                       "cette ligne, ses nouveaux modèles sont proposés comme les autres. De même, un nouveau modèle dont le type est "
                       "refusé par l'aiguillage de LiteLLM chez son fournisseur est écrit commenté, la fonction et la version "
                       "qui refusent dans sa raison : il revient le jour où LiteLLM sait l'appeler.")


def render_additions_body(result, kind, chosen, entries, link=None, carried=(), items=None):
    """The body of one addition pull request, in French: what it is, how to decide, and each model with
    its entry, its figures and places, and, for the one to verify, which fact is missing and how to
    get it; then the sections "carried" holds. "items" are the ones the template is built from, each entry
    being shown as it is written."""
    date = result["date"]
    ready = kind == "ready"
    other = os.environ.get(PROPOSAL_BRANCHES["to_verify" if ready else "ready"])
    branch = os.environ.get(PROPOSAL_BRANCHES[kind])
    run = "à l'exécution du %s%s" % (date, " (%s)" % link if link else "")
    # The models of a provider recorded as paid are written commented out, and listed in a section of their own.
    version = (result.get("litellm_routes") or {}).get("version")
    paid = {item["name"]: ("payant, %s" % item["paid"]) if item.get("paid") else
            "LiteLLM ne sait pas l'appeler, %s%s" % (item["uncallable"], (" (LiteLLM %s)" % version) if version else "")
            for item in items or () if item.get("paid") or item.get("uncallable")}
    paid_chosen = [each for each in chosen if each[2] in paid]
    repointed = [each for each in chosen if each[1].get("repointed")]
    replaced = [each for each in chosen if each[1].get("reactivated") == REPLACED]
    chosen = [each for each in chosen if each[2] not in paid and not each[1].get("repointed")]
    if ready and not chosen and not paid_chosen:
        out = ["Commentaires **corrigés**, **sans IA**, par `.github/workflows/LiteLLM_model_drift.yml`, %s. Aucun modèle n'est "
               "ajouté ni routé : le commit ne change que le commentaire d'entrées déjà commentées, qui nommait, comme version "
               "qui les remplace, un modèle que le fichier n'a plus." % run]
    elif ready and not chosen:
        out = ["Ajouts **enregistrés comme payants ou non appelables**, proposés **sans IA** par "
               "`.github/workflows/LiteLLM_model_drift.yml`, %s. Aucun modèle ci-dessous n'est à décider : le "
               "fournisseur de chacun n'a pas d'offre gratuite pour son API (ce que dit sa ligne de "
               "`LITELLM_FREE_API_TIER` dans `check_compose_template.py`) ou LiteLLM ne sait pas appeler son type "
               "de modèle chez ce fournisseur, et la règle du dépôt est qu'un tel modèle reste dans le fichier, commenté, "
               "avec sa raison. %s" % (
                   run, ADDITIONS_PAID_TEXT)]
    elif ready:
        out = ["Ajouts **prêts**, proposés **sans IA** par `.github/workflows/LiteLLM_model_drift.yml`, %s. "
               "Pour chaque modèle ci-dessous, l'exécution tient tout ce qu'il faut pour l'ajouter sans y "
               "réfléchir : sa gratuité, lue dans l'API de son fournisseur ou sur sa page (%s), ou, pour un modèle payant, la "
               "version plus ancienne dont il prend la place ; pour un modèle "
               "qui n'est pas du chat (embeddings, voix, transcription, décisions, extraction, modération et les autres types), une route déjà servie par "
               "le fichier chez le même fournisseur ou un traitement propre que le code de LiteLLM a pour ce type chez lui (lu à "
               "l'exécution, voir plus bas), un type sans routeur n'étant pas un obstacle (l'entrée s'appelle par son "
               "nom, hors de toute cascade). Pour un modèle de chat, aucun chiffre n'est exigé : un chiffre d'Artificial Analysis ou "
               "l'indice d'Epoch AI, rapproché de façon sûr (son identifiant, sans `:free`, s'écrit à la casse et à la ponctuation près comme "
               "le slug ou le nom d'une seule entrée du classement, sans marque de variante entre parenthèses, ou comme le nom d'une seule entrée "
               "de l'indice d'Epoch AI) le place ; sans chiffre sûr des deux, il est écrit **non mesuré**, en queue des membres "
               "gratuits de sa cascade, comme la règle du dépôt le veut. Les nouveaux "
               "modèles auxquels il manque la gratuité, la route ou toute lecture du classement, de quelque fournisseur qu'ils soient, sont "
               "dans une pull request à part, en brouillon%s." % (
                   run, FREE_READING, " (branche %s)" % code_span(other) if other else ""),
               "",
               "Le commit ajoute chaque entrée après la dernière entrée de son fournisseur du même usage (de chat, "
               "à défaut), sous un commentaire qui cite le catalogue et le jour, avec le `model_info.mode` et le "
               "groupe d'accès de son usage quand ce n'est pas du chat, et la met en **queue** de la cascade de son routeur "
               "(`Auto-Flash-Lite` pour le texte, celui de son mode pour la voix, la transcription, les "
               "décisions, l'extraction et le reclassement ; aucune cascade pour les embeddings et les types sans routeur), car "
               "une entrée qui a un routeur est dans une cascade. Les "
               "places données plus bas sont des **suggestions, calculées sur le classement actuel, qui est "
               "en cours de révision** : son chiffre est celui d'une seule variante d'effort de "
               "raisonnement, et sa vitesse en jetons par seconde ne dit rien du temps jusqu'à la réponse "
               "d'un modèle qui raisonne. Rien ne les applique. " + ADDITIONS_COMPANIONS_TEXT
               + (" " + ADDITIONS_PAID_TEXT if paid_chosen else "")]
    else:
        out = ["**Brouillon : à ne pas fusionner avant d'avoir fait, pour chaque modèle, les vérifications "
               "listées sous lui.** Ajouts **à vérifier**, proposés **sans IA** par "
               "`.github/workflows/LiteLLM_model_drift.yml`, %s. À chaque modèle ci-dessous, il manque au "
               "moins une information pour l'ajouter sans y réfléchir : sa gratuité, quand l'API de son "
               "fournisseur ne la dit pas (et que sa page des prix ou des limites ne la dit pas non plus), une "
               "route que le fichier sert déjà chez ce fournisseur (pour un modèle qui n'est pas du chat), ou la lecture "
               "d'au moins un des deux classements, Artificial Analysis ou Epoch AI (pour un modèle de chat). Ce qui manque est dit sous chacun, avec la façon de l'obtenir. Les modèles dont "
               "l'exécution sait tout sont dans une pull request à part, prête à relire%s." % (
                   run, " (branche %s)" % code_span(other) if other else ""),
               "",
               "Le commit ajoute chaque entrée après la dernière entrée de son fournisseur du même usage (de chat, "
               "à défaut), sous un commentaire qui dit d'où elle vient et quand, avec le `model_info.mode` et le "
               "groupe d'accès de son usage quand ce n'est pas du chat. L'entrée est active, sauf chez un fournisseur "
               "dont le fichier n'a aucune entrée active : elle suit alors, commentée, sa dernière entrée "
               "commentée, avec une raison provisoire. Elle est mise en **queue** de la cascade de son routeur (celle de "
               "`Auto-Flash-Lite` pour le texte, de son mode pour la voix, la transcription, les décisions, "
               "l'extraction et le reclassement), la place sûre ; les types sans routeur et les embeddings n'ont aucune cascade. Les "
               "places données plus bas, quand elles se calculent, sont des suggestions. " + ADDITIONS_COMPANIONS_TEXT]
    decided_here = [(each[1], each[1]["decided"]) for each in chosen if each[1].get("decided")]
    if ready and decided_here:
        out += ["", "%s de ces modèles viennent de la pull request des modèles à vérifier, où une personne a réagi par un 👍 ou un 👎 au "
                "commentaire de chacun : l'exécution a écrit son choix, sans que personne ait eu à éditer la "
                "branche. Un modèle gardé est une entrée définitive, dont le commentaire dit qui l'a vérifiée et quand ; "
                "un modèle écarté n'est plus qu'une ligne `drift-ignore`, avec le jour." % (
                    "Un" if len(decided_here) == 1 else "%d" % len(decided_here))]
    if ready:
        out += ["",
                "**Elle se fusionne seule** quand `.github/workflows/dependabot-auto-merge.yml` ne trouve dans le modèle que "
                "des entrées entières, autant qu'elle en apporte, calquées sur une entrée du même fournisseur que le fichier a déjà (sa "
                "clé, son adresse, ses en-têtes et son groupe de données sont les siens), leurs places en queue d'une "
                "cascade, et à côté, dans `docs/ROUTING.md` et `check_compose_template.py`, les lignes que ces places "
                "demandent et, pour un modèle spécialisé qu'une personne a gardé, les deux qui le déclarent appelé par son "
                "nom, sans une ligne de `main` changée%s%s ; qu'aucune section « À relire » n'y figure, que sa branche%s "
                "contient tout `main` et que les contrôles qu'il attend sont verts. Sinon elle attend tigerblue77. Une "
                "entrée payante n'est qu'un commentaire et ne route rien, sauf celle qui prend la place d'une version plus "
                "ancienne ; une entrée active met un modèle que personne "
                "n'a lu en queue de cascade : c'est le risque de la fusion automatique, que ces conditions bornent aux "
                "fournisseurs que le fichier connaît, en queue ou par son nom." % (
                    ", bar le commentaire d'une version plus ancienne dont la remplaçante n'est plus dans le fichier, pointé vers "
                    "une entrée active du même fournisseur ou retiré avec l'entrée commentée qu'il remet en service"
                    if repointed or replaced else "",
                    ", bar l'entrée d'une version plus ancienne, commentée sous une note qui nomme celle qui prend sa place, ses places "
                    "de cascade et ses lignes" if any(finding.get("replacement") for _, finding, _ in chosen) else "",
                    " (%s)" % code_span(branch) if branch else ""),
                "",]
    else:
        out += ["",
                "**Rien ne la fusionne seule** : `.github/workflows/dependabot-auto-merge.yml` ne reconnaît que les "
                "branches des suppressions, des fiches et des ajouts prêts, et celle-ci%s attend tigerblue77." % (
                    ", %s," % code_span(branch) if branch else ""),
                "",]
    out += ["## Décider",
            ""]
    if not ready and chosen:
        out += ["- **Réagir au commentaire du modèle**, plutôt que d'éditer la branche : le workflow poste, sur cette pull "
                "request, un commentaire par modèle ci-dessous. 👍 le garde (ce qui manque est vérifié), 👎 l'écarte. À "
                "l'exécution suivante, il lit les réactions et écrit le choix lui-même, dans la pull request des modèles "
                "prêts ; le modèle quitte celle-ci. Seule compte la réaction de %s, sur un commentaire que le workflow a "
                "écrit ; 👍 et 👎 ensemble, ou aucune, laissent le modèle tel quel." % ", ".join(DECIDERS)]
        if any(finding["usage"] in SPECIALISED_USAGES and finding["usage"] not in SPECIALISED_ROUTERS for _, finding, _ in chosen):
            out += ["- **Un modèle spécialisé se décide de même** : 👍 confirme son type et l'écrit dans la pull request des "
                    "modèles prêts, appelé par son nom, sans place dans une cascade et avec ses deux déclarations ; 👎 "
                    "l'écarte par sa ligne `drift-ignore`."]
        if any(finding["usage"] in SPECIALISED_ROUTERS for _, finding, _ in chosen):
            out += ["- **Un modèle de jeu de rôle se décide de même** : 👍 confirme son type et l'écrit dans la pull request "
                    "des modèles prêts, dans le groupe `Fiction` et en queue de la cascade de `Auto-Fiction` ; 👎 l'écarte "
                    "par sa ligne `drift-ignore`."]
    if chosen:
        out.append("- **Garder un modèle** : %spour qu'un routeur s'en serve, ajouter son nom à la cascade de "
                   "ce routeur, à la place choisie, dans un commit sur cette branche (et dans la table `head` du "
                   "modèle de configuration s'il en devient le premier membre) ; fusionnée sans cela, l'entrée "
                   "s'appelle par son nom." % ("" if ready else "faire ses vérifications, puis, "))
        out += ["- **Compléter ce qui est marqué** : dans `docs/ROUTING.md`, les cellules « à compléter » ou « voir la pull "
                "request » de la ligne de chaque modèle gardé (celles d'un modèle prêt disent « non mesuré » quand "
                "aucun classement ne le mesure) ; dans `check_compose_template.py`, la ligne de `LITELLM_WINDOW_UNPUBLISHED` d'un "
                "modèle gardé dont la page du fournisseur donne la fenêtre, à remplacer par `model_info.max_input_tokens` "
                "dans son entrée ; et, pour un modèle écarté, ses deux lignes avec lui."]
    else:
        out += ["- **Rien à décider** : chaque entrée est commentée, sans cascade ni ligne dans `docs/ROUTING.md`, "
                "et fusionnée telle quelle elle ne change rien de ce que sert la passerelle."]
    if chosen or paid_chosen:
        out += ["- **Écarter un modèle** : remplacer son entrée et le commentaire au-dessus par une ligne "
                "`# drift-ignore: <fournisseur>/<id> -- <raison>`%s, dans un commit sur cette branche. Une fois "
                "fusionnée, le modèle n'est plus jamais proposé." % (
                    "" if ready else " ; celle qui est donnée plus bas est prête à coller")]
    out += ["- **Fermer sans fusionner ne décide rien** : la pull request revient à l'exécution suivante "
            "avec %s." % ("les modèles que le fichier ne connaît toujours pas" if chosen or paid_chosen else
                          "les commentaires qui nomment toujours un modèle que le fichier n'a plus"),
            "",
            ] + (["## %s" % ("Modèle proposé" if len(chosen) == 1 else "Modèles proposés"), ""] if chosen else [])
    anchors = {}
    for report, finding, name in chosen:
        provider, identifier = report["name"], finding["id"]
        usage = finding["usage"]
        if finding.get("reactivated"):
            anchor = addition_anchor([entry for entry in entries if entry["name"] != name], provider, usage, usage)
        else:
            anchor = anchors.setdefault((provider, usage), addition_anchor(entries, provider, usage, usage))
        item = next((each for each in items or () if each["name"] == name), None) or dict(
            {"provider": provider, "id": identifier, "name": name},
            **({"usage": usage} if entry_usage(usage) != CHAT else {}))
        block = addition_block(kind, date, item, anchor, result.get("template_lines", ()), entries)[1:]
        commented = anchor["commented"] or "paid" in item or "uncallable" in item
        full = "%s/%s" % (provider, identifier)
        decision = finding.get("decided")
        if decision and decision["action"] == "drop":
            out += ["### %s, écarté" % code_span(full, 220), "",
                    "Écarté par %s le %s, par un 👎 sur son commentaire dans la pull request des modèles à vérifier. Le commit "
                    "n'écrit aucune entrée : il écrit, là où elle serait allée, la ligne qui fait que le modèle n'est plus "
                    "jamais proposé :" % (decision["by"], decision["on"]), ""]
            out += yaml_fence(["  # drift-ignore: %s -- set aside by %s on %s" % (full, decision["by"], decision["on"])], "  ")
            out.append("")
            continue
        out += ["### %s → %s" % (code_span(litellm_id(provider, identifier)[0], 220), code_span(name)), ""]
        if decision:
            out += ["Gardé par %s le %s, par un 👍 sur le commentaire du modèle dans la pull request des modèles à vérifier : ce qui "
                    "manquait est vérifié, et le commentaire de l'entrée le dit." % (decision["by"], decision["on"]), ""]
        if finding.get("label"):
            # Groq's catalogue names no model, only who owns it, which is what its label holds.
            out += ["%s chez %s : %s." % ("Propriétaire" if provider == "groq" else "Nom",
                                         PROVIDER_LABELS[provider], code_span(finding["label"])), ""]
        out += ["Entrée %s par le commit :" % ("commentée ajoutée" if commented else "ajoutée"), ""]
        out += yaml_fence(block) + [""]
        out += [slot_sentence(provider, usage, name, commented), ""]
        placing, _ = placing_lines(result, provider, identifier, usage)
        if usage in USAGE_MODES:
            out.append("Usage : `%s`, `model_info.mode: %s`, groupe d'accès `%s`." % (
                usage, USAGE_MODES[usage], addition_group(provider, usage)))
            out.append("")
        elif usage != CHAT:
            out += ["Usage : `%s`, écrit comme une entrée de chat, LiteLLM le servant par sa route de chat." % usage, ""]
        if ready:
            if decision and usage in SPECIALISED_ROUTERS:
                out.append("- Type : %s, confirmé par %s le %s : l'entrée est dans le groupe `%s` et en queue de la cascade de "
                           "`%s`, avec sa ligne dans `docs/ROUTING.md`." % (
                               SPECIALISED_USAGES[usage], decision["by"], decision["on"], SPECIALISED_GROUPS[usage],
                               ROUTER_PUBLIC_NAMES[SPECIALISED_ROUTERS[usage]]))
            elif usage in SPECIALISED_ROUTERS and not decision:
                out.append("- Type : %s, d'après l'étiquette que le catalogue de %s lui donne, sans attendre une personne : "
                           "l'entrée est dans le groupe `%s` et en queue de la cascade de `%s`, avec sa ligne dans "
                           "`docs/ROUTING.md`." % (
                               SPECIALISED_USAGES[usage], PROVIDER_LABELS[provider], SPECIALISED_GROUPS[usage],
                               ROUTER_PUBLIC_NAMES[SPECIALISED_ROUTERS[usage]]))
            elif decision and usage in SPECIALISED_USAGES:
                out.append("- Type : %s, confirmé par %s le %s : l'entrée s'appelle par son nom, sans place dans une cascade, "
                           "déclarée dans `LITELLM_CALLED_BY_NAME` de `check_compose_template.py` et dans la section des "
                           "entrées appelées par leur nom de `docs/ROUTING.md`." % (
                               SPECIALISED_USAGES[usage], decision["by"], decision["on"]))
            if decision:
                out.append("- Gratuité : vérifiée par %s le %s, la veille ne pouvant pas la lire." % (decision["by"], decision["on"]))
            elif finding.get("reactivated") == REPLACED:
                out.append("- Gratuité : lue dans <https://%s>, le %s." % (FREE_CATALOGUES[provider], date))
                out.append("- Remise en service : l'entrée était commentée comme une version plus ancienne que remplaçait `%s`, qui "
                           "n'est plus dans le fichier, et d'après <https://%s>, lu le %s, aucune version active plus récente de sa "
                           "lignée ne donne tout ce qu'elle donne. L'entrée active prend la place de l'entrée commentée et de son "
                           "commentaire, avec les mêmes gardes qu'une entrée neuve." % (
                               safe_text(finding["gone"], 80), REPLACEMENT_CATALOGUES[provider], date))
            elif finding.get("replacement") and provider not in FREE_CATALOGUES:
                out.append("- Payant : au jeton, sur le solde du compte. %s" % (
                    "Un prix monte, et une personne l'a accepté." if finding["replacement"]["dearer"]
                    else "Aucun prix n'est plus haut que celui de la version remplacée."))
            elif finding.get("reactivated"):
                out.append("- Réactivation : l'entrée était écrite commentée parce que LiteLLM refusait ce type de modèle chez "
                           "ce fournisseur ; %s a maintenant un traitement propre sous le préfixe `%s`, lu à cette exécution "
                           "sans IA. Elle prend la place d'une entrée neuve, avec les mêmes gardes." % (
                               finding["route_by"], litellm_prefix(provider, finding["usage"])))
            else:
                out.append("- Gratuité : lue dans <https://%s>, le %s." % (FREE_CATALOGUES[provider], date))
            if finding.get("route_by"):
                out.append("- Route : %s a un traitement propre à ce type de modèle sous le préfixe `%s`, lu à cette "
                           "exécution sans IA." % (finding["route_by"], litellm_prefix(provider, finding["usage"])))
            out += ["- Remplacement : il %s (<https://%s>, lu le %s). L'ancienne entrée est commentée dans le même commit, et "
                    "quitte les cascades." % (each, REPLACEMENT_CATALOGUES[provider], date)
                    for each in (finding.get("replacement") or {}).get("compared", ())]
            if finding.get("kept_beside"):
                out.append("- Une version plus ancienne reste à côté de lui : %s." % finding["kept_beside"])
            out += [line if line.startswith("  - ") else "- " + line for line in placing]
            out.append("")
            continue
        missing = finding.get("missing") or []
        kind_sentences = (["son type : c'est %s d'après sa fiche ou son identifiant, ce que l'exécution suppose sans le "
                           "savoir" % SPECIALISED_USAGES[usage]] if usage in SPECIALISED_USAGES else [])
        out += ["**Ce qui manque** :", ""] + ["- %s." % sentence for _, sentence in missing] + [
            "- %s." % sentence for sentence in kind_sentences] + [""]
        if finding.get("replacement"):
            out += ["- Un 👍 le fait prendre la place de %s, commentée dans le même commit (<https://%s>, lu le %s)." % (
                ", ".join("`%s`" % each for each in finding["replacement"]["replaces"]), REPLACEMENT_CATALOGUES[provider],
                date)] + ["- Comparaison : il %s." % each for each in finding["replacement"]["compared"]]
        if any(what == "free" for what, _ in missing):
            page = PRICING_PAGES.get(provider, "")
            out.append("- [ ] **Gratuité.** Ouvrir <%s> et y chercher, pour %s, %s." % (
                page, code_span(identifier, 220), FREE_TIER_CHECKS.get(provider, "s'il est gratuit")))
        elif provider in FREE_CATALOGUES:
            out.append("- Gratuité : lue dans <https://%s>, le %s ; rien à vérifier." % (
                FREE_CATALOGUES[provider], date))
        if kind_sentences:
            out.append("- [ ] **Type.** Lire sa fiche chez %s : si c'est bien %s, 👍, et l'entrée reste appelée par son "
                       "nom ; sinon, l'écrire à la main là où son type la met, ce qui la retire d'ici." % (
                           PROVIDER_LABELS[provider], SPECIALISED_USAGES[usage]))
        out += ["- [ ] **Catalogue.** Vérifier que %s sert toujours ce modèle : la commande n'affiche "
                "que sa fiche, aucune clé%s." % (
                    PROVIDER_LABELS[provider],
                    ", et se lance en root sur la machine qui fait tourner la pile, car elle lit la clé "
                    "dans le conteneur LiteLLM" if keyed(provider) else ""),
                "",
                "  ```sh",
                "  " + catalogue_command(provider, identifier, anchor["variable"]),
                "  ```",
                ""]
        for what, _ in missing:
            if what in MISSING_HOWTO:
                out.append("- [ ] **%s.** %s." % (
                    {"ranking": "Classement", "route": "Route"}[what], MISSING_HOWTO[what][0].upper() + MISSING_HOWTO[what][1:]))
        if any(what == "route" for what, _ in missing):
            reason = "no route for %s in LiteLLM under this prefix" % usage
            out += ["", "  Pour l'écarter, la ligne est :", ""]
            out += yaml_fence(["  # drift-ignore: %s -- %s (read %s)" % (full, reason, date)], "  ")
            out.append("")
        if usage == "embeddings" or usage in SPECIALISED_USAGES:
            out += ["- " + line for line in placing]
        else:
            out.append("- [ ] **Place.** Choisir sa place dans les routeurs :")
            out += ["  - " + line if not line.startswith("  - ") else "  " + line for line in placing]
        if any(what == "free" for what, _ in missing):
            page_name = PRICING_PAGES.get(provider, "").split("://", 1)[-1]
            out += ["",
                    "- [ ] **Commentaire.** Remplacer le commentaire provisoire au-dessus de l'entrée par la "
                    "source et la date de la vérification, la date étant celle du jour où la page a été lue "
                    "(AAAA-MM-JJ), par exemple :",
                    ""]
            if anchor["commented"]:
                out += yaml_fence(['  # Not routed to: <la raison>, per "%s", checked %s.' % (page_name, date)],
                                  "  ")
            else:
                out += yaml_fence(['  # Free per "%s", checked %s: "<la mention lue>".' % (page_name, date)],
                                  "  ")
            out += ["",
                    "- **Si la réponse est non** : supprimer l'entrée et son commentaire, et écrire à leur place :",
                    ""]
            out += yaml_fence(['  # drift-ignore: %s -- not free per "%s" (read %s)' % (full, page_name, date)],
                              "  ")
        out.append("")
    if paid_chosen:
        only_paid = all(paid[name].startswith("payant") for _, _, name in paid_chosen)
        out += ["## %s" % (("Modèle enregistré comme payant" if len(paid_chosen) == 1 else "Modèles enregistrés comme payants")
                           if only_paid else
                           "Modèle enregistré, commenté" if len(paid_chosen) == 1 else "Modèles enregistrés, commentés"), "",
                "Chacun est écrit **commenté**, sous une raison « not routed » qui cite la ligne de son fournisseur "
                "dans `LITELLM_FREE_API_TIER` (payant) ou la fonction de LiteLLM qui refuse son type de modèle chez ce "
                "fournisseur (non appelable), sans cascade, sans ligne de `docs/ROUTING.md` et sans cellule à compléter.",
                ""]
        for report, finding, name in paid_chosen:
            out.append("- %s → %s : %s" % (
                code_span(litellm_id(report["name"], finding["id"])[0], 220), code_span(name), paid[name]))
        out.append("")
    if repointed:
        out += ["## %s" % ("Commentaire corrigé" if len(repointed) == 1 else "Commentaires corrigés"), "",
                "Chacune de ces entrées reste commentée : son commentaire nommait, comme version qui la remplace, un modèle que le "
                "fichier n'a plus, et nomme maintenant la version active la plus récente de sa lignée qui donne au moins sa fenêtre "
                "de contexte, ses images et ses appels d'outils, et dont elle n'est pas moins chère d'au moins 10 % par jeton, en "
                "entrée ou en sortie, d'après le catalogue de son fournisseur, lu à cette exécution.", ""]
        out += ["- %s (%s) : remplacé par `%s`, et non plus par `%s` (<https://%s>, lu le %s)." % (
            code_span(name), code_span(litellm_id(report["name"], finding["id"])[0], 220), finding["repointed"],
            safe_text(finding["gone"], 80), REPLACEMENT_CATALOGUES[report["name"]], date)
            for report, finding, name in repointed] + [""]
    if not ready and (result.get("decided") or result.get("decision_notes")):
        out += ["## Décisions lues", "",
                "Ce que le workflow a lu des réactions 👍 et 👎 aux commentaires de cette pull request à cette exécution.", ""]
        for full, decision in result.get("decided") or ():
            out.append("- `%s` : %s par %s le %s, dans la pull request des modèles prêts." % (
                full, "gardé" if decision["action"] == "keep" else "écarté", decision["by"], decision["on"]))
        for full, code in result.get("decision_notes") or ():
            out.append("- `%s` : %s." % (full, DECISION_NOTES[code] if code in DECISION_NOTES
                                         else "non appliqué, le fichier que la pull request porterait ne se relit pas : "
                                         + code.split(": ", 1)[-1]))
        out.append("")
    out += list(carried)
    if not chosen and not paid_chosen:
        out += ["## Comment elle évolue", "",
                "Elle est refaite à chaque exécution depuis `main`, comme celle des modèles prêts qui portent une entrée active : "
                "un modèle prêt trouvé d'ici là s'y ajoute, et un commentaire fusionné n'y revient que si la version qu'il nomme "
                "quitte à son tour le fichier.",
                "", PROPOSAL_SIGNATURE]
        return "\n".join(out)
    if not chosen:
        out += ["## Comment elle évolue", "",
                "Elle est refaite à chaque exécution depuis `main`, comme celle des modèles prêts qui portent une "
                "entrée active. Un modèle fusionné, ou écarté par sa ligne `drift-ignore`, n'y revient plus. Le jour "
                "où une personne change la ligne de ce fournisseur dans `LITELLM_FREE_API_TIER` pour dire que son API "
                "a une offre gratuite, ses nouveaux modèles sont de nouveau proposés comme n'importe quels autres.",
                "", PROPOSAL_SIGNATURE]
        return "\n".join(out)
    ranking = result.get("rankings") or {"status": "no key"}
    out += ["## Classement", ""]
    if ranking["status"] == "read":
        out += [ranking_caveat(ranking)
                + (" Ici, chaque modèle est soit rapproché de façon sûre d'une entrée d'Artificial Analysis ou "
                   "de l'indice d'Epoch AI (le rapprochement est sûr, pas la place, que le classement en révision "
                   "changera), soit marqué **non mesuré** et mis en queue des membres gratuits." if ready else ""), ""]
    else:
        out += ["Le classement d'Artificial Analysis n'a pas été lu à cette exécution (%s) : aucun modèle "
                "n'est placé sur lui." % ("pas de clé : secret `%s`" % RANKING_KEY if ranking["status"] == "no key"
                                          else "erreur : %s" % code_span(ranking.get("error", ""))), ""]
    epoch = result.get("epoch") or {"status": "no key"}
    out += ["L'indice de capacités d'Epoch AI (<%s>, %s) est lu pour chaque modèle de chat, en plus du classement : %s" % (
        EPOCH_SITE, EPOCH_ATTRIBUTION,
        "son chiffre est donné sous chaque modèle qu'il connaît de façon sûre." if epoch["status"] == "read"
        else "l'archive n'a pas été lue à cette exécution%s." % (
            " (%s)" % code_span(epoch["error"]) if epoch.get("status") == "error" else "")), ""]
    out += ["## Comment elle évolue", "",
            "Elle est refaite à chaque exécution depuis `main` : sa branche est `main` plus un commit du "
            "workflow, et son titre et son corps sont réécrits (une case cochée reste cochée tant que sa "
            "ligne ne change pas). Une exécution qui ne change que les dates des commentaires ne pousse rien : "
            "chaque entrée garde le jour où elle a été proposée. Un modèle fusionné, ou écarté par sa ligne "
            "`drift-ignore`, n'y revient plus ; un modèle à qui il manquait une information passe dans la "
            "pull request des modèles prêts à l'exécution qui l'a. Un commit d'une personne sur la "
            "branche la fige : tant que la pull request est ouverte, le workflow n'y touche plus, ni pour "
            "l'enrichir ni pour la fermer ; une fois qu'elle est fermée sans être fusionnée, son exécution "
            "échoue chaque jour jusqu'à ce que la branche soit supprimée. Elle se ferme quand plus rien "
            "n'est à proposer, à condition que l'exécution ait lu chacune des sources dont elle dépend%s." % (
                "" if ready else " et qu'elle reste en brouillon tant qu'une personne ne la passe pas "
                "« Ready for review » (là où le dépôt refuse les brouillons, elle est ouverte prête à "
                "relire, et ce corps seul dit d'attendre)"),
            "", PROPOSAL_SIGNATURE]
    return "\n".join(out)


# What the commit says of who merges the pull request it opens: the gate merges the ready one under conditions of its
# own, and nothing but a person merges the other.
ADDITIONS_MERGE_NOTE = {
    "ready": "It merges itself only if the gate finds nothing in it but whole entries copied from entries of providers "
             "the file already has, their slots at the tail of a cascade, the rows they call for, the older versions they "
             "take the place of, commented out, and the comments of replaced models pointed at an active entry of their "
             "provider; otherwise a person merges it.",
    "to_verify": "Nothing merges it but a person.",
}


def render_additions_commit(result, kind, chosen):
    """The commit that carries the proposed entries, in English like every commit here."""
    paid = [each for each in chosen if each[1].get("paid") or each[1].get("uncallable")]
    repointed = [each for each in chosen if each[1].get("repointed")]
    chosen = [each for each in chosen if not (each[1].get("paid") or each[1].get("uncallable") or each[1].get("repointed"))]
    corrected = ("" if not repointed else
                 "The comment of %s named, as the version that replaces the model, one the list no longer holds, and now names the "
                 "newest active version of its line that gives everything it gives by the provider's catalogue: %s." % (
                     count_phrase(len(repointed), "commented-out entry", "commented-out entries, each,"),
                     ", ".join(addition_model(report["name"], finding["id"]) for report, finding, _ in repointed)))
    if kind == "ready" and not chosen and not paid:
        return ("Point the comments of replaced LiteLLM models at the version that replaces them now\n\n"
                + wrapped("%s Nothing else changes, and nothing is routed." % corrected) + "\n\n"
                + wrapped(ADDITIONS_MERGE_NOTE[kind]) + "\n")
    identifiers = ", ".join(addition_model(report["name"], finding["id"], entry_usage(finding["usage"]))
                            for report, finding, _ in chosen)
    count = count_phrase(len(chosen), "model", "models")
    replacing = "".join(
        " %s takes the place of %s, commented out: by %s it is at least its equal%s." % (
            addition_model(report["name"], finding["id"]), " and of ".join(finding["replacement"]["replaces"]),
            REPLACEMENT_CATALOGUES[report["name"]],
            ", at a higher price a person accepted" if finding["replacement"]["dearer"] else "")
        for report, finding, _ in chosen if finding.get("replacement"))
    if kind == "ready" and not chosen:
        subject = "Record the new LiteLLM models that cannot be routed to, commented out"
        found = ("The drift check found on %s %s that cannot be routed to, because their provider's row of "
                 "LITELLM_FREE_API_TIER says its API has no free tier or because LiteLLM's dispatch refuses their "
                 "kind of model under their provider's prefix: %s. Each is added commented out after the last entry "
                 "of its provider, under a \"not routed\" comment that says which, and is in no cascade." % (
                     result["date"], count_phrase(len(paid), "model", "models"),
                     ", ".join(addition_model(report["name"], finding["id"], entry_usage(finding["usage"]))
                               for report, finding, _ in paid)))
        if corrected:
            found += " " + corrected
        return subject + "\n\n" + wrapped(found) + "\n\n" + wrapped(ADDITIONS_MERGE_NOTE[kind]) + "\n"
    if kind == "ready":
        subject = "Propose the new LiteLLM models the drift check knows everything of (#346)"
        found = ("The drift check found on %s %s the model list does not route to and of which it holds "
                 "every fact an addition needs: a free tier its provider's API or page states (or, for a paid one, "
                 "an older version it takes the place of), and, for a model that is "
                 "no chat one, a route the file already serves through the provider (a kind with no router is "
                 "written in its own mode, in no cascade, and called by name). A chat model needs no figure: one "
                 "of Artificial Analysis or of Epoch AI places it, and without either it goes to the tail of the "
                 "free members, marked as not measured: %s. Each is added after the last "
                 "entry of its provider of the same usage, modelled on it, with the mode and the access group "
                 "of its usage, under a comment citing the catalogue and the day, "
                 "at the tail of its router's cascade: the places the pull request suggests are computed on a ranking that is "
                 "under revision." % (result["date"], count, identifiers)) + replacing
        again = [each for each in chosen if each[1].get("reactivated") is True]
        if again:
            found += (" It re-activates %s that an earlier run wrote commented out because LiteLLM's dispatch refused them "
                      "and that it now supports: %s." % (count_phrase(len(again), "model", "models"), ", ".join(
                          addition_model(report["name"], finding["id"], entry_usage(finding["usage"]))
                          for report, finding, _ in again)))
        replaced = [each for each in chosen if each[1].get("reactivated") == REPLACED]
        if replaced:
            found += (" It routes to %s again, commented out until now as an older version of a model the list no longer holds, "
                      "since no newer active version of its line gives everything it gives: %s." % (
                          count_phrase(len(replaced), "model", "models"),
                          ", ".join(addition_model(report["name"], finding["id"]) for report, finding, _ in replaced)))
        if paid:
            found += (" It also records %s that cannot be routed to (their provider's API has no free tier, or LiteLLM does "
                      "not call that kind of model there), commented out and in no cascade: %s." % (
                          count_phrase(len(paid), "model", "models"),
                          ", ".join(addition_model(report["name"], finding["id"], entry_usage(finding["usage"]))
                                    for report, finding, _ in paid)))
        if corrected:
            found += " " + corrected
    else:
        subject = "Propose the new LiteLLM models a person has to check before adding (#346)"
        found = ("The drift check found on %s %s the model list does not know and of which at least "
                 "one fact an addition needs is missing (a free tier the provider's API does not state, a "
                 "figure of the ranking, a certain match with it, or, for a model that is no chat one, a route "
                 "the file serves through the provider): %s. Each is added after the last "
                 "entry of its provider of the same usage, modelled on it, at the tail of its router's cascade, and the draft pull request says what "
                 "is missing for each and how to get it." % (result["date"], count, identifiers))
    return subject + "\n\n" + wrapped(found) + "\n\n" + wrapped(ADDITIONS_MERGE_NOTE[kind]) + "\n"


# ------------------------------------------------------------------------------------------------
# Proposing the sheet corrections: one pull request, which merges itself when nothing but sheet values changed
# ------------------------------------------------------------------------------------------------
# "--sheets DIR" writes what the drift workflow keeps a pull request of its own with: "sheets.json", and, when
# the run can correct something, the body, the commit message, the file with the values rewritten and, with
# "--scores", the figures of its entries. The job
# that writes does not build that file: it takes it as data, and pushes it only if it is the template on main
# with the value of sheet lines written again and nothing else (its "sheet guard", which
# "check_drift_publish_guard.py" plays). "dependabot-auto-merge.yml" merges it under conditions of its own, and
# a person reads each value on the provider's page afterwards: a catalogue is not the page the file cites.

SHEETS_BRANCH = "SHEETS_BRANCH"
# Signed like everything posted from a session here, and ended with an open HTML comment that hides any footer
# added after it.
SHEETS_SIGNATURE = ("---\n\n_Generated by [Claude Code](https://claude.ai/code/"
                    "session_01B988iHZauw519utAMzW3AH) and supervised by @tigerblue77._\n\n<!--\n")


def table_cell(text):
    return code_span(text).replace("|", "\\|")


def sheets_ci_text(outcome):
    """In French, what CI will refuse on an entry whose rewritten value meets the length it sets."""
    kind, length = outcome["ci"]
    if kind == "output":
        return ("`%s` : la longueur de %d jetons que l'entrée fixe dépasse le nouveau `max_output_tokens` de %s"
                % (outcome["name"], length, outcome["listed"]))
    return ("`%s` : la longueur de %d jetons que l'entrée fixe n'est plus sous la nouvelle fenêtre `max_input_tokens` "
            "de %s" % (outcome["name"], length, outcome["listed"]))


def render_sheets_body(result, applied, left, link=None, urls=True):
    """The body of the pull request of the sheet corrections, in French: what it is, that a person reads each
    value on the provider's page, then each correction with the catalogue it was read in, what CI will refuse
    and what the workflow could not rewrite."""
    date = result["date"]
    branch = os.environ.get(SHEETS_BRANCH)
    out = ["Corrections de fiches proposées **sans IA** par `.github/workflows/LiteLLM_model_drift.yml`, à "
           "l'exécution du %s%s. Le `model_info` de chaque entrée ci-dessous (`max_input_tokens`, "
           "`max_output_tokens`, `supports_vision`) ne dit pas ce que le catalogue de son fournisseur publie du "
           "même modèle. Le commit remplace **la seule valeur qui diffère**, sur sa ligne, par celle du "
           "catalogue, et ne change rien d'autre : ni ajout d'un champ que l'entrée ne déclare pas, ni entrée, "
           "ni commentaire, ni date de lecture." % (date, " (%s)" % link if link else ""),
           "",
           "**Elle se fusionne seule** quand `.github/workflows/dependabot-auto-merge.yml` ne trouve dans le modèle "
           "que la valeur de lignes de fiche réécrites sur place, en nombre sous le plafond qu'il fixe, %s, qu'aucune "
           "section « À relire » n'y figure, que sa branche%s contient tout `main` et que les contrôles qu'il "
           "attend sont verts, `check_compose_template.py` refusant une fiche qui contredit la longueur qu'une "
           "entrée fixe. Sinon elle attend tigerblue77, qui lit la valeur sur la page du fournisseur que le "
           "fichier cite pour sa fiche : un catalogue n'est pas cette page, et la fiche dit ce que le "
           "fournisseur sert au modèle. Une valeur que la page ne confirme pas se corrige par un commit, sur la "
           "branche tant que la pull request est ouverte, sur `main` une fois fusionnée."
           % (GENERATED_FILES_CONDITION, " (%s)" % code_span(branch) if branch else ""),
           "",
           "Elle est réécrite à chaque exécution qui trouve encore un écart, titre et corps compris, à partir de "
           "`main`. Un commit d'une personne sur la branche la fige, et la fait attendre une personne : tant que "
           "la pull request est ouverte, le workflow n'y touche plus ; une fois fermée sans être fusionnée, son "
           "exécution échoue chaque jour jusqu'à ce que la branche soit supprimée. Elle se ferme quand plus aucun "
           "écart ne reste, à condition que l'exécution ait lu le catalogue de chaque fournisseur qui publie une "
           "fiche et dont le fichier en déclare une.",
           "",
           "## %s" % ("Correction" if len(applied) == 1 else "Corrections"), ""]
    if urls:
        out += ["| Entrée | Fournisseur | Identifiant au catalogue | Champ | Dans le fichier | Au catalogue | "
                "Catalogue lu |", "| --- | --- | --- | --- | --- | --- | --- |"]
    else:
        out += ["Chaque catalogue a été lu le %s :" % date, ""]
        out += ["- %s : <%s>" % (PROVIDER_LABELS[name], catalogue_url(name))
                for name in sorted({outcome["provider"] for outcome in applied})]
        out += ["", "| Entrée | Fournisseur | Identifiant au catalogue | Champ | Dans le fichier | Au catalogue |",
                "| --- | --- | --- | --- | --- | --- |"]
    for outcome in applied:
        row = [table_cell(outcome["name"]), PROVIDER_LABELS[outcome["provider"]], table_cell(outcome["id"]),
               table_cell(outcome["field"]), table_cell(sheet_value(outcome["declared"])),
               table_cell(sheet_value(outcome["listed"]))]
        if urls:
            row.append("<%s>, lu le %s" % (catalogue_url(outcome["provider"]), date))
        out.append("| %s |" % " | ".join(row))
    out.append("")

    refused_by_ci = [outcome for outcome in applied if outcome["ci"]]
    if refused_by_ci or left:
        # "dependabot-auto-merge.yml" lets the pull request merge itself only when its body has no section of
        # this exact title: a person has to read what this lists.
        out += [REVIEW_HEADING, "",
                "Cette pull request ne se fusionne pas seule tant que cette section y figure : une personne la lit "
                "et agit, ou ferme la pull request.", ""]
    if refused_by_ci:
        out += ["### À ajuster à la main : `check_compose_template.py` refusera cette pull request", "",
                "Ces entrées fixent une longueur de réponse (`max_tokens` ou `max_completion_tokens`) que leur nouvelle "
                "fiche ne permet plus : le contrôle refuse une longueur au-dessus du `max_output_tokens`, ou qui ne "
                "laisse aucune place dans la fenêtre. Le workflow ne touche pas cette longueur, qui est un choix : une "
                "personne l'adapte à la main, dans un commit sur la branche, ou retire la correction.", ""]
        out += capped(["- " + sheets_ci_text(outcome) + "." for outcome in refused_by_ci]) + [""]

    if left:
        out += ["### Écarts que le workflow n'a pas réécrits", "",
                "Ces écarts sont dans le résumé de l'exécution ; une personne les corrige à la main, avec la "
                "page du fournisseur et la date de lecture.", ""]
        out += capped(["- `%s` (`%s`) : `%s` vaut `%s` ici et `%s` au catalogue : %s." % (
            outcome["name"], outcome["id"], outcome["field"], sheet_value(outcome["declared"]),
            sheet_value(outcome["listed"]), SHEET_REFUSALS[outcome["reason"][0]]) for outcome in left]) + [""]

    out += ["## Vérification", "",
            "Le résultat est relu avant d'être écrit : il doit se lire comme le fichier d'origine dont seules ces "
            "valeurs ont changé, ligne par ligne et une fois rendu, et ne casser aucune règle du mode hors ligne "
            "que le fichier d'origine ne cassait pas déjà. Cette relecture ne dit rien de la justesse d'une "
            "valeur : c'est la page du fournisseur, lue par une personne. Une pull request ouverte avec le jeton "
            "du workflow ne lance aucun contrôle : le workflow relance `ansible-ci.yml` et `gitleaks.yml` sur la "
            "branche, leurs résultats s'affichent ici.", "", SHEETS_SIGNATURE]
    return "\n".join(out)


def render_links_commit(result, links, title=False):
    """The commit text for the links written in the router contracts, in English like every commit here."""
    kinds = ", ".join(sorted({link["key"] for link in links}))
    head = "Link the entries that have no figure to the models the sources rank\n\n" if title else ""
    return head + wrapped(
        "The drift check read the leaderboards on %s and found, for %s that had no link, a model whose name matches only one entry "
        "and level (%s). Each link is written under the entry in the router contracts and nothing else of the file changes; the "
        "figures, the order of the cascades and the catalogue follow it, as in every pull request of the drift workflow."
        % (result["date"], count_phrase(len(links), "entry", "entries"), kinds)) + "\n"


def render_sheets_commit(result, applied):
    """The commit that carries the corrected sheets, in English like every commit here."""
    counts = collections.Counter(PROVIDER_LABELS[outcome["provider"]] for outcome in applied)
    by_provider = ", ".join("%s (%d)" % (label, count) for label, count in sorted(counts.items()))
    return (
        "Correct the model sheets that differ from what their provider's catalogue states\n\n"
        + wrapped("The drift check read each provider's own model catalogue on %s and found %s in the "
                  "\"model_info\" of an active entry that the catalogue states otherwise for the same model, "
                  "from %s. Each is rewritten on its own line, with the value the catalogue gives, and "
                  "nothing else of the template changes; the catalogue of what the gateway serves and the "
                  "figures it shows follow it, as in every pull request of the drift workflow."
                  % (result["date"], count_phrase(len(applied), "value", "values"), by_provider))
        + "\n\n"
        + wrapped("The result was read back against the original, alone for each value and all together. "
                  "Nothing here says the value is right: a catalogue is not the page the file cites for the "
                  "sheet, so a person reads each value there, before the merge when the pull request waits for "
                  "one and after it when it merged itself, and corrects one the page does not confirm.")
        + "\n")


def sheet_providers(template):
    """The providers of SHEET_PROVIDERS with an active entry whose "model_info" declares a field of a sheet:
    only the catalogues of those have to be read for "no difference" to mean that there is none."""
    found = set()
    for entry in template["active"]:
        attributed = attribute(entry["model"], entry["api_base"])
        info = entry["item"].get("model_info") if isinstance(entry["item"], dict) else None
        if attributed and attributed[0] in SHEET_PROVIDERS and isinstance(info, dict) and any(
                field in info for field in SHEET_FIELDS):
            found.add(attributed[0])
    return sorted(found)


def propose_sheets(text, result, link=None, relink=None):
    """{"complete", "changes", "left", "text", "body", "commit"} for the pull request of the sheet corrections.
    "changes" is how many differences the file is rewritten for (SHEETS_LIMIT at most), "left" how many are
    not, each of them marked with its "rewrite" outcome for the summary. "complete" says whether the catalogue of
    every provider whose entries declare a sheet was read: the pull request is closed over "no difference left"
    only then, since a catalogue not read says nothing. Without a readable file, nothing is proposed and nothing
    is complete."""
    proposal = {"complete": False, "changes": 0, "left": 0, "links": 0}
    if result["unreadable"]:
        return proposal
    links = relink["links"] if relink else []
    proposal["links"] = len(links)
    proposal["decisions"] = relink["decisions"] if relink else []
    proposal["relinked"] = bool(relink and relink["relinked"])
    read = {report["name"]: report["status"] == "read" for report in result["providers"]}
    proposal["complete"] = all(read.get(name) for name in result.get("sheet_providers", ()))
    differences = result.get("sheets") or []
    new_text, outcomes = apply_sheets(text, differences[:SHEETS_LIMIT])
    outcomes += [dict(difference, status="refused", reason=("limit", ""), line=None, ci=None)
                 for difference in differences[SHEETS_LIMIT:]]
    for difference, outcome in zip(differences, outcomes):
        difference["rewrite"] = outcome
    applied = [outcome for outcome in outcomes if outcome["status"] == "applied"]
    left = [outcome for outcome in outcomes if outcome["status"] != "applied"]
    proposal.update(changes=len(applied), left=len(left))
    if applied:
        body = render_sheets_body(result, applied, left, link)
        if len(body) > BODY_LIMIT:
            body = render_sheets_body(result, applied, left, link, urls=False)
        commit = render_sheets_commit(result, applied)
        proposal.update(text=new_text, body=body, commit=commit)
    doubtful = bool(relink and relink["plan"]["doubtful"])
    if links or (doubtful and applied):
        section = ["## Rapprochements", "",
                   "Les entrées ci-dessous n'avaient aucun chiffre ou aucun lien : la veille les a rapprochées d'un modèle qu'une source "
                   "classe, par un nom qui ne tombe que sur lui (au niveau où l'entrée est appelée), et écrit le lien dans "
                   ".github/LiteLLM_router_contracts.yaml, sans toucher à rien d'autre de ce fichier. Les figures, l'ordre des "
                   "cascades et le catalogue qui en découlent sont dans la même pull request. Le classement de LMArena est sous "
                   "licence CC BY 4.0 (attribution : LMArena).", ""] + links_lines(relink) + [""]
        if applied:
            proposal["body"] = proposal["body"].replace("## Vérification", "\n".join(section) + "\n## Vérification", 1)
            if links:
                proposal["commit"] = proposal["commit"] + "\n" + render_links_commit(result, links)
        else:
            proposal.update(text=new_text, body="\n".join(
                ["Rapprochements proposés **sans IA** par `.github/workflows/LiteLLM_model_drift.yml`, à l'exécution du %s." % result["date"],
                 ""] + section + ["## Vérification", "",
                                  "Le résultat est relu avant d'être poussé : le fichier des contrats doit être celui de `main` à ces lignes "
                                  "de lien près, et rien d'autre. Une pull request ouverte avec le jeton du workflow ne lance aucun "
                                  "contrôle : le workflow relance `ansible-ci.yml` et `gitleaks.yml` sur la branche.", "", SHEETS_SIGNATURE]),
                commit=render_links_commit(result, links, title=True))
    result["sheet_proposal"] = {"changes": proposal["changes"], "left": proposal["left"], "links": proposal["links"]}
    return proposal


def write_sheets(directory, proposal, date, scores=None, ordering=None, routing_text=None, relink=None):
    """"sheets.json" (the date, whether the run is complete, how many values the file is rewritten for and how
    many differences are left), and, when there is something to rewrite, the body, the commit message and the
    file, which the job that writes checks and pushes, and, when "scores" is given (a function of the text of a
    template that returns the figures file for it, or None), the figures of the entries of that file, as
    "write_proposals" writes them for each pull request of additions. A file of an earlier run is removed first."""
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    proposed = bool(proposal["changes"] or proposal.get("links"))
    for suffix, key in (("body.md", "body"), ("commit.txt", "commit"), ("template.j2", "text")):
        path = folder / ("sheets_%s" % suffix)
        path.unlink(missing_ok=True)
        if proposed:
            path.write_bytes(proposal[key].encode("utf-8"))
    path = folder / "sheets_contracts.yaml"
    path.unlink(missing_ok=True)
    if proposal.get("links") and relink:
        path.write_bytes(relink["text"].encode("utf-8"))
    path = folder / "sheets_scores.json"
    path.unlink(missing_ok=True)
    written = scores(proposal["text"]) if scores and proposed else None
    if written is not None:
        path.write_bytes(written.encode("utf-8"))
    write_ordered(folder, "sheets", ordering, proposal["text"] if proposed else None, routing_text, written)
    data = {"date": date, "complete": proposal["complete"], "changes": proposal["changes"],
            "left": proposal["left"], "links": proposal.get("links", 0), "decisions": proposal.get("decisions", []),
            "relinked": proposal.get("relinked", False)}
    (folder / "sheets.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


# ------------------------------------------------------------------------------------------------

def main(argv=None, opener=urllib_opener, environment=None):
    """The command line. "opener" and "environment" are what the selftest replaces: how a catalogue
    is fetched, and where the keys are read from."""
    environment = os.environ if environment is None else environment
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--selftest", action="store_true",
                        help="verify the check against its in-memory cases, with no network")
    parser.add_argument("--online", action="store_true",
                        help="read every provider's catalogue and report the drift")
    parser.add_argument("--apply", action="store_true",
                        help="with --online, delete from --config every RETIRED and GONE entry "
                             "that can be deleted without anybody's judgment, and rewrite it "
                             "IN PLACE: run it on a checkout you can throw away")
    parser.add_argument("--summary", metavar="PATH",
                        help="with --online, write the whole report (French) to PATH, for the run's "
                             "summary")
    parser.add_argument("--unreadable", metavar="PATH",
                        help="with --online, write to PATH one line \"<provider> <class>\" per "
                             "catalogue that could not be read, the class being that of its HTTP "
                             "status, \"network\" or \"answer\"; no file when the model list "
                             "itself could not be read")
    parser.add_argument("--pr-body", metavar="PATH",
                        help="with --apply, write the deletion pull request's body (French) to "
                             "PATH, when something was deleted")
    parser.add_argument("--commit-message", metavar="PATH",
                        help="with --apply, write the deletion commit's message to PATH, when "
                             "something was deleted")
    parser.add_argument("--coverage", metavar="PATH",
                        help="with --online, write \"complete\" to PATH when every provider's "
                             "catalogue was read, \"partial\" when one was not (no key, or an "
                             "error): a run that read only some of them cannot say that nothing "
                             "is left to delete")
    parser.add_argument("--undeleted", metavar="PATH",
                        help="with --online, write to PATH how many RETIRED and GONE findings the "
                             "run did not delete (all of them without --apply): a deletion pull "
                             "request is closed over \"nothing left to delete\" only at 0, "
                             "since a model the run refused to delete is still retired")
    parser.add_argument("--proposals", metavar="DIR",
                        help="with --online, propose the NEW models in two pull requests, and write "
                             "to DIR what the workflow keeps them with: "
                             "proposals.json, and for each pull request with something to propose its "
                             "body, its commit message and the file with the entries added")
    parser.add_argument("--scores", metavar="PATH",
                        help="with --online, the file of the figures the catalogue shows (Artificial Analysis "
                             "and Epoch AI, per entry): it is read as the figures of the run before, rewritten "
                             "in place when --apply deleted something, and written for each pull request of "
                             "additions beside its template, as \"<kind>_scores.json\", and for the sheet "
                             "corrections as \"sheets_scores.json\"")
    parser.add_argument("--artificial-analysis-answers", metavar="PATH",
                        help="with --online, the file of the answers Artificial Analysis gave earlier the same day "
                             "(UTC): the pages it holds are read again rather than asked, and it is rewritten with "
                             "the pages of every source of Artificial Analysis this run read whole, or removed when "
                             "there is none, for the day's next runs")
    parser.add_argument("--sheets", metavar="DIR",
                        help="with --online, write to DIR what the workflow keeps the pull request of the "
                             "sheet corrections with: sheets.json, and when a sheet can be rewritten its body, "
                             "its commit message, the file with the values rewritten and, with --scores, "
                             "the figures of its entries")
    parser.add_argument("--config", metavar="PATH", default=str(CONFIG),
                        help="the LiteLLM configuration to read (default: %(default)s)")
    parser.add_argument("--litellm-routes", metavar="PATH",
                        help="the file LiteLLM_dispatch_probe.py wrote in the job that installs LiteLLM, taken as data: "
                             "which kinds of model LiteLLM's own dispatch routes under each provider's prefix, which "
                             "settles the route of a new model that is not a chat one. Without it, or when it does not "
                             "validate, every such route stays to be verified")
    parser.add_argument("--litellm-pairs", action="store_true",
                        help="print the [usage, prefix] pairs the probe is asked, as JSON, and exit")
    parser.add_argument("--contracts", metavar="PATH",
                        help="the router contracts to read, by default the repository's own when "
                             "--config is the repository's template, and none for another one")
    arguments = parser.parse_args(argv)

    if arguments.litellm_pairs:
        print(json.dumps(litellm_pairs()))
        return 0
    if arguments.selftest:
        # Imported here: nothing else of this script needs the cases, or the modules they use.
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import check_LiteLLM_model_drift_selftest
        return check_LiteLLM_model_drift_selftest.run_selftest()
    if (arguments.summary or arguments.coverage or arguments.undeleted or arguments.proposals
            or arguments.unreadable or arguments.scores or arguments.sheets
            or arguments.artificial_analysis_answers) and not arguments.online:
        parser.error("--summary, --coverage, --undeleted, --proposals, --sheets, --unreadable, --scores and "
                     "--artificial-analysis-answers need --online")
    if arguments.apply and not arguments.online:
        parser.error("--apply needs --online")
    if (arguments.pr_body or arguments.commit_message) and not arguments.apply:
        parser.error("--pr-body and --commit-message need --apply")

    path = Path(arguments.config)
    try:
        shown = str(path.resolve().relative_to(ROOT))
    except ValueError:
        shown = str(path)
    try:
        # Bytes, so that a file's line endings come back exactly as they were read.
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        print("%s: unreadable (%s)." % (shown, error.__class__.__name__))
        return 2

    if not arguments.online:
        template, problems = read_template(text)
        if template is None:
            print("%s: %s" % (shown, problems[0]))
            return 2
        if problems:
            print("LiteLLM model list: %d problem(s) in %s.\n" % (len(problems), shown))
            for problem in problems:
                print(problem + "\n")
            return 1
        doubled = repeated_blank_lines(text)
        if doubled:
            print("%s: %d run(s) of two or more blank lines, starting at line(s) %s.\n"
                  "    Keep one blank line between two blocks: a second one means nothing here and the "
                  "drift run's\n    deletions and additions cannot tell it from the gap they must keep."
                  % (shown, len(doubled), ", ".join(map(str, doubled[:10]))))
            return 1
        print("LiteLLM model list: %s, rendered with every provider key given, holds %d active and "
              "%d commented-out entries, every cascade and alias names an active one, no name "
              "twice, every commented-out entry gives its reason."
              % (shown, len(template["active"]), len(template["commented"])))
        contracts_file = contracts_file_for(arguments)
        if contracts_file:
            problems = offline_contract_problems(text, contracts_file)
            if problems:
                print("\nRouter contracts: %d problem(s) in %s.\n" % (len(problems), contracts_file.name))
                for problem in problems:
                    print(problem + "\n")
                return 1
            for notice in offline_contract_notices(text, contracts_file):
                print(notice)
            print("Router contracts: %s holds a contract for each router, and its mappings are well formed."
                  % contracts_file.name)
        # The rule is how this repository writes its own model list; another file given with --config is a
        # fixture, whose runs of commented-out entries under one reason test how a deletion handles them.
        if path.resolve() != CONFIG.resolve():
            return 0
        companions = [companion.read_bytes().decode("utf-8") if contracts_file == CONTRACTS else None
                      for companion in (ROUTING, CONTRACTS, COMPOSE_CHECK)]
        problems = lone_deletion_problems(text, template, *companions)
        if problems:
            print("\nComments about other entries: %d place(s) a deletion pull request would leave for a person to "
                  "read.\n    A comment describes only the entry right below it, and a section heading names no entry "
                  "and counts\n    nothing (CLAUDE.md), so that the drift run's deletion takes the comment with its "
                  "entry and its\n    pull request merges alone. A line of the routing document, the router contracts "
                  "or the tables of the compose check\n    goes with an entry only when it is its own: a row that names it and no "
                  "other, its mapping,\n    its item or its declaration.\n" % len(problems))
            for problem in problems:
                print(problem + "\n")
            return 1
        print("Deletions: no model deleted alone leaves a comment%s for a person to read%s."
              % ((" or a line of the routing document, the contracts or the compose check's tables",
                  ", but for the placement of another entry written \"after:\" it")
                 if companions[0] is not None else ("", "")))
        return 0

    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    answers = DayAnswers(arguments.artificial_analysis_answers, today) if arguments.artificial_analysis_answers else None
    if answers is not None:
        opener = answers.opener(opener)
    result = run_online(text, environment, opener, today)
    global ROUTE_LOOKUP
    ROUTE_LOOKUP = LiteLLMLookup.read(arguments.litellm_routes) if arguments.litellm_routes else None
    result["litellm_routes"] = {"version": ROUTE_LOOKUP.version if ROUTE_LOOKUP else None,
                                "error": ("aucune réponse de LiteLLM n'a été donnée" if ROUTE_LOOKUP is None
                                          else ROUTE_LOOKUP.error)}
    contracts_file = contracts_file_for(arguments)
    # The archive of Epoch AI is read only where the contracts are, and after the ranking they stand on:
    # a run that has no section of contracts has no use for it.
    if contracts_file is not None:
        result["epoch"] = read_epoch(opener, today)
        result["arena"] = read_arena(opener, today)
        result["speech"] = read_speech(opener, environment, today)
    if answers is not None:
        answers.save(result)
        print(answers.report())
    result["contracts"] = router_contracts(text, result, contracts_file)
    scores = scores_writer(arguments, contracts_file, result, today)
    ordering = order_writer(arguments, contracts_file)
    # The additions and the sheet corrections are built on the files as main has them, and the deletions below rewrite
    # the routing document and the contracts in place: what main holds is read first, for what is built on main.
    main_companions = companions_for(arguments)
    main_routing = ROUTING.read_bytes().decode("utf-8") if contracts_file == CONTRACTS else None
    main_ordering = order_writer(arguments, contracts_file,
                                 contracts_file.read_bytes().decode("utf-8") if contracts_file is not None else None)
    # What the relinking would write is worked out on main's files before the deletion rewrites them, and only the pull request of
    # the sheets carries it: the figures, the order and the catalogue of that pull request are computed from the contracts with it.
    relink = relink_run(text, contracts_file, arguments, result, load_decisions(os.environ.get("DRIFT_DECISIONS"))[0])
    if relink and relink["links"]:
        sheet_scores = scores_writer(arguments, contracts_file, result, today, relink["contracts"])
        sheet_ordering = order_writer(arguments, contracts_file, contracts=relink["contracts"])
    else:
        sheet_scores, sheet_ordering = scores, main_ordering
    if arguments.apply and not result["unreadable"]:
        new_text = apply_to_result(text, result)
        if new_text != text:
            path.write_bytes(new_text.encode("utf-8"))
            # The lines of the entries deleted go with them, where the files are the repository's.
            routing_file = ROUTING if contracts_file == CONTRACTS else None
            compose_file = COMPOSE_CHECK if routing_file else None
            companions = deletion_companions(
                text, new_text, routing_file.read_bytes().decode("utf-8") if routing_file else None,
                contracts_file.read_bytes().decode("utf-8") if contracts_file else None,
                compose_file.read_bytes().decode("utf-8") if compose_file else None)
            for target, key in ((routing_file, "routing"), (contracts_file, "contracts"), (compose_file, "compose")):
                if target is not None and companions[key] is not None:
                    target.write_bytes(companions[key].encode("utf-8"))
            result["removals"]["mentions"] = companions["mentions"]
            result["removals"]["companion_names"] = companions["removed"]
            followed_mentions(new_text, result, main_companions and tuple(
                companions[key] if companions[key] is not None else held
                for key, held in zip(("routing", "compose"), main_companions)))
            # The figures follow the template in the same pull request, and lose those of the entries it lost.
            written = scores(new_text) if scores else None
            if written is not None:
                Path(arguments.scores).write_bytes(written.encode("utf-8"))
                # And the order the rules give from those figures: the cascades, the "head" table and the rows of the
                # routing document, written in the same pull request, so that the check that holds them to the rules is green.
                routing_now = routing_file.read_bytes().decode("utf-8") if routing_file else None
                ordered = ordering(new_text, routing_now, written) if ordering and routing_file else None
                if ordered:
                    path.write_bytes(ordered[0].encode("utf-8"))
                    routing_file.write_bytes(ordered[1].encode("utf-8"))
    if arguments.proposals:
        # Made on the file as main has it, whatever was deleted: the additions are pull requests of
        # their own, built on main.
        write_proposals(arguments.proposals,
                        propose_additions(text, result, run_link(), main_companions,
                                          decisions=load_decisions(os.environ.get("DRIFT_DECISIONS"))),
                        today, scores, main_ordering)
    if arguments.sheets:
        # Made on the file as main has it too: a pull request of its own, which only changes values of lines,
        # and which carries the figures of its entries beside its template as the additions do.
        write_sheets(arguments.sheets, propose_sheets(text, result, run_link(), relink), today, sheet_scores, sheet_ordering, main_routing, relink)
    sys.stdout.write(render_text(result, shown))
    if arguments.coverage:
        Path(arguments.coverage).write_text(
            "complete\n" if is_complete(result) else "partial\n", encoding="utf-8")
    if arguments.undeleted:
        # A file that could not be read has no findings, which is no reason to say that none is
        # left: no file is written for it, and the workflow reads that as "unknown".
        Path(arguments.undeleted).unlink(missing_ok=True)
        if not result["unreadable"]:
            Path(arguments.undeleted).write_text("%d\n" % undeleted_count(result),
                                                 encoding="utf-8")
    if arguments.unreadable:
        # No file is no answer: the workflow neither tries again nor opens or closes its issue over a
        # model list it could not read.
        Path(arguments.unreadable).unlink(missing_ok=True)
        unread = unreadable_providers(result)
        if unread is not None:
            Path(arguments.unreadable).write_text(
                "".join("%s %s\n" % pair for pair in unread), encoding="utf-8")
    if arguments.summary:
        Path(arguments.summary).write_text(render_summary(result, shown, link=run_link()),
                                           encoding="utf-8")
    deleted = result.get("removals", {}).get("changed")
    for target, render in ((arguments.pr_body, lambda: render_pr_body(result, run_link())),
                           (arguments.commit_message, lambda: render_commit_message(result))):
        if target:
            # A file left over from an earlier run would be taken for this run's.
            Path(target).unlink(missing_ok=True)
            if deleted:
                Path(target).write_text(render(), encoding="utf-8")
    return exit_status(result)


def scores_writer(arguments, contracts_file, result, today, contracts=None):
    """A function of the text of a template that returns the figures file for it, or None where there is nothing to
    write them from: no "--scores", no contracts, a model list that could not be read or contracts that are not
    well formed. What the file held before the run is read once, here, since the deletion rewrites it before the
    proposals are made."""
    if not arguments.scores or contracts_file is None or result["unreadable"]:
        return None
    problems = []
    if contracts is None:
        contracts, problems = load_contracts(contracts_file)
    if problems or not isinstance(contracts, dict):
        return None
    previous = previous_scores(arguments.scores)
    return lambda body: scores_text(body, contracts, result.get("rankings"), result.get("epoch"), previous, today,
                                    result.get("arena"), result.get("speech"))


def order_writer(arguments, contracts_file, contracts_text=None, contracts=None):
    """A function of (the text of a template, the text of docs/ROUTING.md or None, the text of the figures file) that returns
    the first two in the order the rules give ("generate_cascade_order.py": the cascades and the "head" table of the template,
    the rows of the routing document), or None when they cannot be computed: no contracts, or a refusal of the generator
    (a placement that cannot hold), which it says on the error stream
    and which the check every pull request runs says again, so that a pull request is never pushed with a quiet half of
    the work. None as well where nothing is written ("--scores" not given), since the order is computed from the figures
    that go with the template. With "contracts_text", the order reads that text rather than the file as it is when the order
    is asked for, which the deletions rewrite in place."""
    if not arguments.scores or contracts_file is None:
        return None

    def ordering(template_text, routing_text, scores_text):
        # Imported here: the generator imports this module.
        import generate_cascade_order as generator
        try:
            if contracts is not None:
                held, problems = contracts, []
            elif contracts_text is None:
                held, problems = load_contracts(contracts_file)
            else:
                try:
                    held, problems = yaml.load(contracts_text, Loader=UniqueKeyLoader), []
                except yaml.YAMLError:
                    held, problems = None, ["the router contracts cannot be read"]
            scores, bad = parse_scores(scores_text)
            if problems or bad or not isinstance(held, dict) or not isinstance(scores, dict):
                raise generator.OrderError("the contracts or the figures cannot be read")
            return generator.outputs(template_text, held, scores, routing_text if routing_text is not None else "")
        except (generator.OrderError, KeyError, TypeError, ValueError, AttributeError) as error:
            sys.stderr.write("check_LiteLLM_model_drift: the cascades are not put in order: %s\n"
                             % (error if isinstance(error, generator.OrderError) else error.__class__.__name__))
            return None
    return ordering


def guarded(entry, argv=None):
    """The exit status of "entry(argv)", a crash having the status of its own."""
    try:
        return entry(argv)
    except Exception as error:
        return crashed(error)


def crashed(error):
    """What a crash is allowed to say: the kind of error and where, never its message, which can
    carry a piece of what a provider answered."""
    frames = traceback.extract_tb(error.__traceback__)
    where = " in %s (line %d)" % (frames[-1].name, frames[-1].lineno) if frames else ""
    sys.stderr.write("check_LiteLLM_model_drift: crashed, %s%s. The status %d is neither 0, 1 nor "
                     "2: nothing this run says can be trusted.\n"
                     % (error.__class__.__name__, where, CRASH_STATUS))
    return CRASH_STATUS


if __name__ == "__main__":
    # An uncaught exception exits 1 -- "drift" -- and a workflow that read it so would act on a
    # report nobody wrote: it would close a pull request over "nothing left to delete". A crash
    # exits with a status of its own.
    # The selftest has no provider's answer to keep out of the log, and wants its traceback.
    sys.exit(main() if "--selftest" in sys.argv[1:] else guarded(main))
