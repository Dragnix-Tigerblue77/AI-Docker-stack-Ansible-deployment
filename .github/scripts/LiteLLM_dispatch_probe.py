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
shut. LiteLLM's table is what answers, and no request leaves. The process is given, made up, the variables the gateway's
container is given that hold no secret and that a handler reads before it sends anything (GATEWAY_ENVIRONMENT): a handler
that builds its address from one would otherwise stop short of the socket, where the gateway's reaches the provider. A
provider with a configuration of its own reaches its handler, which fails with the marker of the shut socket in its own
message: supported. A provider LiteLLM does
not route for that call is refused before any handler, with a message that says so: unsupported. A provider LiteLLM
falls back to its generic OpenAI-compatible client for fails inside that client, whose message hides the cause: that
shows neither a route nor the lack of one (the generic client works for a provider that has the endpoint), so it is
unknown, and a person reads the provider's page. A call that returns, with no exception, reached no handler either, since
a handler would have hit the shut socket: image generation falls through to an empty response for a provider it has no
branch for, and that is "unsupported", where it used to read as unknown.

Four call types are not driven that way, because their dispatch is a table and no function a caller can call with an
empty hand. A typed decision is routed by the configuration LiteLLM's table holds for the provider
(ProviderConfigManager.get_provider_decisions_config, which litellm.decisions asks and refuses a provider it gives none
for): a configuration is "supported" and none is "unsupported". A typed extraction is routed the same way, by
get_provider_extraction_config, which litellm.extraction asks, and a video generation by get_provider_video_config, which
litellm.video_generation asks; the "openai" prefix is the exception, "unknown" for a video, since the drift script gives it
to every provider it reaches through an OpenAI-compatible base, and OpenAI's video configuration posts to that base's own
/videos, which only the provider can say it serves: the generic client again. A realtime session is routed by LiteLLM's proxy-only
function, which needs a websocket, so it is read from where it decides: the configuration the table holds for the provider
(get_provider_realtime_config), then the providers that function names in its own branches, read from its source in the
installed package, and "Unsupported model" for any other. A source that no longer has that shape is "unknown", never a
refusal.

The reading of the messages is the one thing here that LiteLLM can change without notice, so the canaries are pairs
whose answer is known and different (a provider LiteLLM routes, one it refuses), one of each for every way a verdict is
read; a run where any differs from what it was says "canaries": false, and the drift script then trusts no answer of the
run.
"""

import ast
import json
import os
import re
import socket
import sys

# The text a shut socket fails with: a handler that reaches the network carries it in its own message.
SHUT = "LITELLM-PROBE-NO-NETWORK"
# What call() answers when the dispatch returned without raising: no handler was reached, or the socket would have failed.
RETURNED = "LITELLM-PROBE-RETURNED-WITHOUT-A-REQUEST"

# The variables of GATEWAY_ENVIRONMENT, in the docstring: Cloudflare's handlers build the endpoint's address from the
# account. The values are made up and never leave the process; the selftest holds each name to one the compose template
# gives the gateway's service, so that the probe never has what the gateway lacks.
GATEWAY_ENVIRONMENT = {"CLOUDFLARE_ACCOUNT_ID": "litellm-probe"}
# The compose template, read by the selftest, and the service in it that runs the gateway.
COMPOSE_TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "templates",
                                "Artificial_Intelligence.docker-compose.yml.j2")
GATEWAY_SERVICE = "litellm"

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

# The call types whose route is read from LiteLLM's table and source and not by calling it (see the docstring).
READ_TYPES = ("decision", "extraction", "realtime", "video")

# Pairs whose answer is known: Cohere has a rerank configuration and OpenRouter has none; OpenRouter has a decisions
# configuration and Groq has none; Cloudflare has an extraction configuration and Groq has none; Gemini has a realtime
# configuration, OpenAI is named by the branches of the realtime function, and Groq is in neither; Gemini has a video
# configuration and Groq has none.
CANARY_ANSWERS = {("rerank", "cohere"): "supported", ("rerank", "openrouter"): "unsupported",
                  ("decision", "openrouter"): "supported", ("decision", "groq"): "unsupported",
                  ("extraction", "cloudflare"): "supported", ("extraction", "groq"): "unsupported",
                  ("realtime", "gemini"): "supported", ("realtime", "openai"): "supported",
                  ("realtime", "groq"): "unsupported",
                  ("video", "gemini"): "supported", ("video", "groq"): "unsupported"}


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


def provider_named(prefix):
    """The member of LiteLLM's table of providers that this prefix is, or None."""
    from litellm.types.utils import LlmProviders
    return next((member for member in LlmProviders if member.value == prefix), None)


def decision_verdict(prefix):
    """"supported" when LiteLLM's table holds a decisions configuration for the provider, "unsupported" when it holds none."""
    from litellm.utils import ProviderConfigManager
    provider = provider_named(prefix)
    if provider is None:
        return "unsupported"
    return "unsupported" if ProviderConfigManager.get_provider_decisions_config(model="probe-model", provider=provider) is None else "supported"


def extraction_verdict(prefix):
    """"supported" when LiteLLM's table holds an extraction configuration for the provider, "unsupported" when it holds none."""
    from litellm.utils import ProviderConfigManager
    provider = provider_named(prefix)
    if provider is None:
        return "unsupported"
    return "unsupported" if ProviderConfigManager.get_provider_extraction_config(model="probe-model", provider=provider) is None else "supported"


def video_verdict(prefix):
    """"supported" when LiteLLM's table holds a video generation configuration for the provider, "unsupported" when it holds
    none, and "unknown" for the prefix of the providers reached through an OpenAI-compatible base (see the docstring)."""
    from litellm.utils import ProviderConfigManager
    if prefix == "openai":
        return "unknown"
    provider = provider_named(prefix)
    if provider is None:
        return "unsupported"
    return "unsupported" if ProviderConfigManager.get_provider_video_config(model="probe-model", provider=provider) is None else "supported"


def explicit_realtime_providers(source, constants):
    """The set of providers the function that opens a realtime session names in its own branches, read from its source, or
    None when that source is not the shape this knows: no such function, no branch that names a provider, or no branch that
    refuses the others. A branch is a comparison of the provider with a string, or with a name of "constants" (an object
    with the module's attributes) that is a collection of strings."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return None
    function = next((node for node in ast.walk(tree) if isinstance(node, ast.AsyncFunctionDef) and node.name == "_arealtime"), None)
    if function is None:
        return None
    named, refuses = set(), False
    for node in ast.walk(function):
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and isinstance(node.left, ast.Name) and node.left.id == "_custom_llm_provider":
            operator, other = node.ops[0], node.comparators[0]
            if isinstance(operator, ast.Eq) and isinstance(other, ast.Constant) and isinstance(other.value, str):
                named.add(other.value)
            elif isinstance(operator, ast.In) and isinstance(other, ast.Name):
                value = getattr(constants, other.id, None)
                if isinstance(value, (set, frozenset, tuple, list)) and all(isinstance(each, str) for each in value):
                    named.update(value)
        elif isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call) and getattr(node.exc.func, "id", None) == "ValueError":
            refuses = refuses or any(isinstance(each, ast.Constant) and isinstance(each.value, str) and "Unsupported model" in each.value
                                     for argument in node.exc.args for each in ast.walk(argument))
    return named if named and refuses else None


def realtime_verdict(prefix):
    """"supported" when LiteLLM's table holds a realtime configuration for the provider or the function that opens a session
    names it in a branch of its own, "unsupported" when that function reads as it does and names it nowhere, "unknown" when
    it cannot be read."""
    import importlib.util
    import litellm.constants
    from litellm.utils import ProviderConfigManager
    provider = provider_named(prefix)
    if provider is not None:
        try:
            configuration = ProviderConfigManager.get_provider_realtime_config(
                model="probe-model", provider=provider, drop_params=False, litellm_params={})
        except Exception:  # noqa: BLE001 -- a configuration that needs more than this gives is no answer
            return "unknown"
        if configuration is not None:
            return "supported"
    found = importlib.util.find_spec("litellm.realtime_api.main")
    try:
        with open(found.origin, encoding="utf-8") as handle:
            named = explicit_realtime_providers(handle.read(), litellm.constants)
    except (AttributeError, OSError, UnicodeDecodeError, TypeError):
        return "unknown"
    if named is None:
        return "unknown"
    return "supported" if prefix in named else "unsupported"


def selftest():
    """The reading of the realtime function's source, on made-up sources, without LiteLLM: the exit status of a check."""
    class Constants:
        AUDIO = frozenset({"azure", "azure_ai"})
    shaped = (
        "async def _arealtime(model):\n"
        "    if _custom_llm_provider in LlmProviders._member_map_.values():\n"
        "        pass\n"
        "    elif _custom_llm_provider in AUDIO:\n"
        "        pass\n"
        "    elif _custom_llm_provider == 'openai':\n"
        "        pass\n"
        "    elif _custom_llm_provider == 'xai':\n"
        "        pass\n"
        "    else:\n"
        "        raise ValueError(f'Unsupported model: {model}')\n")
    cases = [
        ("the providers a branch names, directly or through a constant", shaped, {"azure", "azure_ai", "openai", "xai"}),
        ("a source with no function of that name", shaped.replace("_arealtime", "_other"), None),
        ("a function that refuses nothing", shaped.replace("Unsupported model", "something else"), None),
        ("a function that names no provider", "async def _arealtime(model):\n    raise ValueError('Unsupported model')\n", None),
        ("a source that does not parse", "async def (", None),
        ("a constant that is not a collection of strings", shaped.replace("AUDIO", "MISSING"), {"openai", "xai"}),
    ]
    failed = 0
    for name, source, expected in cases:
        found = explicit_realtime_providers(source, Constants)
        if found != expected:
            failed += 1
            print("LiteLLM_dispatch_probe selftest: %s: read %r, expected %r" % (name, found, expected))
    for message, verdict in (("LITELLM-PROBE-RETURNED-WITHOUT-A-REQUEST", "unsupported"), ("x LITELLM-PROBE-NO-NETWORK y", "supported"),
                             ("Unsupported provider: z", "unsupported"), ("something else", "unknown")):
        if classify(message) != verdict:
            failed += 1
            print("LiteLLM_dispatch_probe selftest: %r is not %s" % (message, verdict))
    given = gateway_variables(open(COMPOSE_TEMPLATE, encoding="utf-8").read(), GATEWAY_SERVICE)
    for name in sorted(GATEWAY_ENVIRONMENT):
        if name not in given:
            failed += 1
            print("LiteLLM_dispatch_probe selftest: %s is set for the probe and not given to the %r service of the compose "
                  "template" % (name, GATEWAY_SERVICE))
    shaped_services = ("services:\n  gateway:\n    environment:\n      KNOWN: {{ x }}\n      # A comment\n"
                       "{% if y %}\n      LATER: \"a\"\n{% endif %}\n  other:\n    environment:\n      ELSEWHERE: b\n")
    for name, service, expected in (("the variables of one service, under a condition too", "gateway", {"KNOWN", "LATER"}),
                                    ("no variable of another service", "other", {"ELSEWHERE"}),
                                    ("no service of that name", "missing", set())):
        if gateway_variables(shaped_services, service) != expected:
            failed += 1
            print("LiteLLM_dispatch_probe selftest: %s: read %r" % (name, gateway_variables(shaped_services, service)))
    stand_in_cases = stand_in_selftest()
    failed += sum(1 for _, ok in stand_in_cases if not ok)
    for name, ok in stand_in_cases:
        if not ok:
            print("LiteLLM_dispatch_probe selftest: %s" % name)
    print("LiteLLM_dispatch_probe selftest: %d of %d cases failed" % (failed, len(cases) + 4 + len(GATEWAY_ENVIRONMENT) + 3 + len(stand_in_cases)))
    return 1 if failed else 0


def gateway_variables(template, service):
    """The names of the environment variables the compose template gives a service, whatever condition encloses them: the
    keys at the indentation of a service's environment, from the line that opens the service to the next service."""
    names, inside = set(), False
    for line in template.split("\n"):
        if re.fullmatch(r"  [A-Za-z0-9_.-]+:", line):
            inside = line == "  %s:" % service
        elif inside:
            found = re.match(r"      ([A-Z][A-Z0-9_]*):", line)
            if found:
                names.add(found.group(1))
    return names


def stand_in_selftest():
    """[(name, held)] for the verdicts read from tables, asked of a LiteLLM that is made up: its table of providers, the
    configurations of its decisions, extractions, videos and sessions, its constants and the source of the function that opens a
    session."""
    import enum
    import importlib.machinery
    import tempfile
    import types

    def install(decisions, sessions, source, fails=(), extractions=(), videos=()):
        providers = enum.Enum("LlmProviders", {"OPENROUTER": "openrouter", "GROQ": "groq", "GEMINI": "gemini", "GAMMA": "gamma"})

        class Manager:
            @staticmethod
            def get_provider_decisions_config(model, provider):
                return object() if provider.value in decisions else None

            @staticmethod
            def get_provider_extraction_config(model, provider):
                return object() if provider.value in extractions else None

            @staticmethod
            def get_provider_video_config(model, provider):
                return object() if provider.value in videos else None

            @staticmethod
            def get_provider_realtime_config(model, provider, drop_params, litellm_params):
                if provider.value in fails:
                    raise TypeError("needs more")
                return object() if provider.value in sessions else None

        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "main.py")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(source)
        modules = {}
        for name in ("litellm", "litellm.types", "litellm.types.utils", "litellm.utils", "litellm.constants", "litellm.realtime_api",
                     "litellm.realtime_api.main"):
            module = types.ModuleType(name)
            module.__spec__ = importlib.machinery.ModuleSpec(name, None, origin=path if name.endswith("main") else None)
            module.__path__ = []
            modules[name] = module
        modules["litellm.types.utils"].LlmProviders = providers
        modules["litellm.utils"].ProviderConfigManager = Manager
        modules["litellm.constants"].AUDIO = frozenset({"azure"})
        modules["litellm"].constants = modules["litellm.constants"]
        saved = {name: sys.modules.get(name) for name in modules}
        sys.modules.update(modules)
        return saved

    def restore(saved):
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module

    shaped = ("async def _arealtime(model):\n    if _custom_llm_provider in AUDIO:\n        pass\n"
              "    elif _custom_llm_provider == 'gemini':\n        pass\n    elif _custom_llm_provider == 'unlisted':\n        pass\n"
              "    else:\n        raise ValueError(f'Unsupported model: {model}')\n")
    held = []
    saved = install({"openrouter"}, {"groq"}, shaped, fails=("gamma",), extractions={"gemini"}, videos={"gemini"})
    try:
        for name, verdict, expected in (
                ("a provider whose table holds a decisions configuration is supported", decision_verdict("openrouter"), "supported"),
                ("a provider of the table with no decisions configuration is unsupported", decision_verdict("groq"), "unsupported"),
                ("a prefix that is no provider of the table has no decisions route", decision_verdict("nowhere"), "unsupported"),
                ("a provider whose table holds an extraction configuration is supported", extraction_verdict("gemini"), "supported"),
                ("a provider of the table with no extraction configuration is unsupported", extraction_verdict("openrouter"), "unsupported"),
                ("a prefix that is no provider of the table has no extraction route", extraction_verdict("nowhere"), "unsupported"),
                ("a provider whose table holds a video configuration is supported", video_verdict("gemini"), "supported"),
                ("a provider of the table with no video configuration is unsupported", video_verdict("groq"), "unsupported"),
                ("a prefix that is no provider of the table has no video route", video_verdict("nowhere"), "unsupported"),
                ("the prefix of an OpenAI-compatible base says nothing of its video route", video_verdict("openai"), "unknown"),
                ("a provider whose table holds a session configuration is supported", realtime_verdict("groq"), "supported"),
                ("a provider a branch of the function names is supported", realtime_verdict("gemini"), "supported"),
                ("a provider a constant of a branch names is supported", realtime_verdict("azure"), "supported"),
                ("a prefix no table and no branch names is unsupported", realtime_verdict("openrouter"), "unsupported"),
                ("a prefix that is no provider of the table, named by a branch, is supported", realtime_verdict("unlisted"), "supported"),
                ("a configuration that cannot be built from what is given says nothing", realtime_verdict("gamma"), "unknown")):
            held.append(("%s: said %s" % (name, verdict), verdict == expected))
    finally:
        restore(saved)
    saved = install(set(), set(), "async def _other(model):\n    pass\n")
    try:
        held.append(("a function that opens a session no more of that shape says nothing, not that it refuses",
                     realtime_verdict("openrouter") == "unknown"))
    finally:
        restore(saved)
    return held


def main():
    if "--selftest" in sys.argv[1:]:
        return selftest()
    pairs = json.load(sys.stdin)
    shut_every_way_out()
    os.environ.update(GATEWAY_ENVIRONMENT)
    import importlib.metadata
    import litellm
    litellm.num_retries = 0
    litellm.suppress_debug_info = True
    asked = {(usage, prefix) for usage, prefix in pairs if usage in CALLS or usage in READ_TYPES} | set(CANARY_ANSWERS)
    answers = {}
    for usage, prefix in sorted(asked):
        try:
            if usage == "decision":
                answers[(usage, prefix)] = decision_verdict(prefix)
            elif usage == "extraction":
                answers[(usage, prefix)] = extraction_verdict(prefix)
            elif usage == "realtime":
                answers[(usage, prefix)] = realtime_verdict(prefix)
            elif usage == "video":
                answers[(usage, prefix)] = video_verdict(prefix)
            else:
                answers[(usage, prefix)] = classify(call(litellm, usage, prefix))
        except Exception:  # noqa: BLE001 -- a table that cannot be asked gives no answer, and a canary then fails
            answers[(usage, prefix)] = "unknown"
    canaries = all(answers[pair] == verdict for pair, verdict in CANARY_ANSWERS.items())
    json.dump({"version": importlib.metadata.version("litellm"), "canaries": canaries,
               "answers": {"%s %s" % pair: verdict for pair, verdict in answers.items()}}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
