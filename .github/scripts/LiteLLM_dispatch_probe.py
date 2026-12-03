#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
# SPDX-License-Identifier: AGPL-3.0-only

"""Ask LiteLLM's own dispatch whether it has a route for a kind of model under a provider's prefix.

It runs under the interpreter that has LiteLLM installed, never under the drift script's own, and the drift
script starts it with an environment that holds no key. It reads a JSON list of [usage, prefix] pairs on the
standard input and writes one JSON object on the standard output:

    {"version": "<LiteLLM's version>", "canaries": true|false, "answers": {"<usage> <prefix>": "<verdict>"}}

A verdict is "supported" when the provider's own handler was reached, "unsupported" when LiteLLM refuses the
provider for that call, and "unknown" for anything else, which is never read as a yes.

How a verdict is made: the public function of the call type (litellm.rerank, litellm.embedding, ...) is called
with a model of the provider, a made-up key and an empty-handed request, while every way out of the process is
shut. LiteLLM's table is what answers, and no request leaves. A provider with a configuration of its own reaches
its handler, which fails with the marker of the shut socket in its own message: supported. A provider LiteLLM does
not route for that call is refused before any handler, with a message that says so: unsupported. A provider LiteLLM
falls back to its generic OpenAI-compatible client for fails inside that client, whose message hides the cause: that
shows neither a route nor the lack of one (the generic client works for a provider that has the endpoint), so it is
unknown, and a person reads the provider's page. A call that returns, with no exception, reached no handler either, since
a handler would have hit the shut socket: image generation falls through to an empty response for a provider it has no
branch for, and that is "unsupported", where it used to read as unknown.

The reading of the messages is the one thing here that LiteLLM can change without notice, so the canaries are two
pairs whose answer is known and different (a provider LiteLLM routes, one it refuses); a run where either differs
from what it was says "canaries": false, and the drift script then trusts no answer of the run.
"""

import json
import socket
import sys

# The text a shut socket fails with: a handler that reaches the network carries it in its own message.
SHUT = "LITELLM-PROBE-NO-NETWORK"
# What call() answers when the dispatch returned without raising: no handler was reached, or the socket would have failed.
RETURNED = "LITELLM-PROBE-RETURNED-WITHOUT-A-REQUEST"

# What LiteLLM says when it has no route for the provider and the call, read in the version this was written for.
REFUSALS = (
    "Unsupported provider",
    "does not support audio transcription",
    "Unmapped LLM provider for this endpoint",
    "Unable to map the custom llm provider",
    "invalid provider",
)

# The call types asked, by the usage the drift script names them, with the public function of LiteLLM that
# dispatches each. Moderation is not here: every provider is served by the generic client, so no answer tells.
CALLS = {
    "rerank": "rerank",
    "embeddings": "embedding",
    "transcription": "transcription",
    "speech": "speech",
    "image": "image_generation",
    "ocr": "ocr",
}

# A pair whose answer is known: Cohere has a rerank configuration, and OpenRouter has none.
CANARY_ANSWERS = {("rerank", "cohere"): "supported", ("rerank", "openrouter"): "unsupported"}


def classify(message):
    """"supported", "unsupported" or "unknown" for the message an exception of the dispatch carries."""
    if message == RETURNED:
        return "unsupported"
    if SHUT in message:
        return "supported"
    if any(refusal in message for refusal in REFUSALS):
        return "unsupported"
    return "unknown"


def shut_every_way_out():
    """Make every socket the process opens fail with SHUT, and the address lookups too."""
    def refuse(*arguments, **keywords):
        raise OSError(SHUT)

    socket.socket.connect = refuse
    socket.getaddrinfo = refuse
    socket.create_connection = refuse


def call(litellm, usage, prefix):
    """The exception LiteLLM's dispatch of this call type raises for a model of this prefix, as its text, or RETURNED
    when it raised none."""
    model = prefix + "/probe-model"
    try:
        if usage == "rerank":
            litellm.rerank(model=model, query="q", documents=["a"], api_key="probe", max_retries=0)
        elif usage == "embeddings":
            litellm.embedding(model=model, input=["a"], api_key="probe", max_retries=0)
        elif usage == "transcription":
            with open("/dev/null", "rb") as silence:
                litellm.transcription(model=model, file=silence, api_key="probe", max_retries=0)
        elif usage == "speech":
            litellm.speech(model=model, input="a", voice="probe", api_key="probe", max_retries=0)
        elif usage == "image":
            litellm.image_generation(model=model, prompt="a", api_key="probe", max_retries=0)
        elif usage == "ocr":
            litellm.ocr(model=model, document={"type": "document_url", "document_url": "https://probe.invalid/a.pdf"},
                        api_key="probe", max_retries=0)
        else:
            return "not a call type this asks"
    except BaseException as error:  # noqa: BLE001 -- whatever the dispatch raises is the answer
        return "%s: %s" % (type(error).__name__, error)
    return RETURNED


def main():
    pairs = json.load(sys.stdin)
    shut_every_way_out()
    import importlib.metadata
    import litellm
    litellm.num_retries = 0
    litellm.suppress_debug_info = True
    asked = {(usage, prefix) for usage, prefix in pairs if usage in CALLS} | set(CANARY_ANSWERS)
    answers = {}
    for usage, prefix in sorted(asked):
        answers[(usage, prefix)] = classify(call(litellm, usage, prefix))
    canaries = all(answers[pair] == verdict for pair, verdict in CANARY_ANSWERS.items())
    json.dump({"version": importlib.metadata.version("litellm"), "canaries": canaries,
               "answers": {"%s %s" % pair: verdict for pair, verdict in answers.items()}}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
