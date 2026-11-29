<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

# Catalogue de la passerelle LiteLLM

[README](../README.md) · [Services](SERVICES.md) · [Variables](VARIABLES.md) · [Passerelle](GATEWAY.md) · [Routage](ROUTING.md) · [Fournisseurs](PROVIDERS.md) · **Catalogue** · [Veille](DRIFT.md) · [LibreChat](LIBRECHAT.md) · [Open WebUI](OPEN_WEBUI.md) · [Claude Code](CLAUDE_CODE.md) · [Exploitation](OPERATIONS.md)

> [!NOTE]
> Ce fichier est généré par `python3 .github/scripts/generate_catalog.py` à partir du modèle de configuration de LiteLLM (`templates/LiteLLM_config.yaml.j2`), des contrats des routeurs (`.github/LiteLLM_router_contracts.yaml`), des scores lus en ligne (`docs/catalog_scores.json`) et des quotas gratuits des fournisseurs (`.github/LiteLLM_free_quotas.yaml`). Ne le modifiez pas à la main : la CI refuse un fichier qui n'est pas ce que ces sources produisent, et un changement de l'une d'elles le régénère dans le même commit.

Ce catalogue dit tout ce que la passerelle sert : les groupes d'accès, les routeurs et leurs membres, les fournisseurs, et chaque modèle, avec ses limites et ses scores. Il décrit la configuration rendue avec la clé de tous les fournisseurs donnée.

## Sommaire

- [Capacité gratuite](#capacité-gratuite)
- [Les groupes d'accès et les types de LiteLLM](#les-groupes-daccès-et-les-types-de-litellm)
- [Les routeurs](#les-routeurs)
  - [`Auto`](#auto)
  - [`Auto-Pro`](#auto-pro)
  - [`Auto-Flash`](#auto-flash)
  - [`Auto-Flash-Lite`](#auto-flash-lite)
  - [`Auto-Code`](#auto-code)
  - [`Auto-Claude-Code`](#auto-claude-code)
  - [`Auto-STT`](#auto-stt)
  - [`Auto-TTS`](#auto-tts)
  - [`Auto-Decision`](#auto-decision)
  - [`Auto-Extraction`](#auto-extraction)
  - [`Auto-Fiction`](#auto-fiction)
  - [`Auto-Paid`](#auto-paid)
- [Les fournisseurs](#les-fournisseurs)
- [Les modèles](#les-modèles)
  - [Les scores d'Artificial Analysis et d'Epoch AI](#les-scores-dartificial-analysis-et-depoch-ai)

## Capacité gratuite

Ce que la pile offre gratuitement, tel que les pages des fournisseurs le disent, avec le jour de leur lecture. Au 29/11/2026, la pile donne accès jusqu'à 237 575 requêtes par jour (dont 172 775 garanties ; 7 127 250 par mois, dont 5 183 250 garanties) et 2 293 273 866 jetons par jour (dont 936 552 746 garantis) ; à part : sans limite annoncée : Cent AI, OmniRoute ; chiffre inconnu : Vercel AI Gateway, Zai, Voyage AI ; par mois : 3 000 000 jetons par mois de AxForge.

La pile donne accès jusqu'à ces totaux, et chaque chiffre dit s'il est garanti ou variable. **Garanti** veut dire connu avec une bonne certitude, sauf changement du fournisseur : ce n'est pas un engagement de sa part. C'est toute limite que le fournisseur énonce pour notre compte, sur une page publique ou sur celle du compte, y compris un débit par minute ou par heure ramené à 24 h (la capacité est là, seul son usage suppose que la pile tourne sans arrêt), une limite par adresse IP (la pile n'en a qu'une) et une offre temporaire, dont les chiffres d'aujourd'hui sont repris et mis à jour plus tard. **Variable** ne vaut que dans trois cas : un fournisseur qui dit lui-même que sa limite change selon le modèle ou la charge, la part d'un débit de jetons que les requêtes du même modèle empêchent d'atteindre (seules les requêtes par jour × la fenêtre de contexte du modèle sont garanties), et un chiffre dont sa propre source dit qu'il peut ne pas être le nôtre. La raison de chacun est dans la colonne « Garanti ou variable, pourquoi ».

Les totaux sont calculés comme si la pile tournait 24 h sur 24 : une limite par minute vaut 1 440 minutes, une limite par heure 24 heures, et là où un modèle en a plusieurs c'est la plus petite qui tient. Un compteur de compte ou d'adresse IP compte une fois, un compteur de modèle pour chaque modèle que le modèle de configuration route. Un quota mensuel est donné tel quel, à part. Les « neurons » de Cloudflare sont dits en jetons au prix d'entrée du modèle routé le plus cher qui en a un, donc au plus bas. Une limite que nulle page ne donne reste inconnue et n'est pas comptée. Le graphique montre le maximum de chaque fournisseur, garanti et variable ensemble. Les chiffres viennent de `.github/LiteLLM_free_quotas.yaml`, que `python3 .github/scripts/generate_catalog.py` additionne ; ils se changent là, avec le jour de la page lue.

| Mesure | Par jour | Par semaine (× 7) | Par mois (× 30) |
| --- | --- | --- | --- |
| Requêtes, jusqu'à | 237 575 | 1 663 025 | 7 127 250 |
| dont requêtes garanties | 172 775 | 1 209 425 | 5 183 250 |
| Jetons, jusqu'à | 2 293 273 866 | 16 052 917 062 | 68 798 215 980 |
| dont jetons garantis | 936 552 746 | 6 555 869 222 | 28 096 582 380 |

```mermaid
xychart-beta
    title "Requêtes gratuites par jour et par fournisseur, au maximum"
    x-axis ["OVHcloud", "NVIDIA", "Gemini", "Azure Speech", "Aion Labs", "Groq", "Kilo", "Requesty", "OpenRouter"]
    y-axis "requêtes par jour" 0 --> 90000
    bar [86400, 57600, 30925, 28800, 21600, 7200, 4800, 200, 50]
```

| Fournisseur | Compteur | Requêtes par jour garanties | Requêtes par jour variables | Jetons par jour garantis | Jetons par jour variables | Garanti ou variable, pourquoi | Calcul | À part, non additionné | Lu le | Page |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | modèle | 30 925 | 0 | 936 366 080 | 1 356 113 920 | requêtes : quota par jour que le fournisseur énonce ; jetons : débit de jetons ramené à 24 h : garanti jusqu'aux requêtes par jour × la fenêtre de contexte du modèle, variable au-delà ; jetons : débit par minute que le fournisseur énonce, ramené à 24 h | 25 modèles routés, dont 13 sans chiffre | figures de la page des limites d'AI Studio du projet, qui n'est pas publique : la page publique lue le 2026-11-29 n'en donne aucune par modèle | 22/11/2026 | [registre](ROUTING.md#les-limites-gratuites-des-fournisseurs) |
| ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | modèle | 0 | 7 200 | 0 | 607 200 | requêtes et jetons : les chiffres lus sont les limites de base du palier Developer, et le registre ne confirme pas qu'elles valent pour le palier gratuit | 8 modèles routés, dont 1 sans chiffre | la page donne les limites de base du palier Developer et renvoie à la console du compte pour le palier gratuit : à confirmer ; les secondes d'audio des modèles de voix ne sont pas des requêtes ni des jetons | 29/11/2026 | [console.groq.com](https://console.groq.com/docs/rate-limits) |
| ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | compte | — | — | 166 666 | 0 | jetons : quota par jour que le fournisseur énonce | 10 000 « neurons » au prix d'entrée de `@cf/qwen/qwen2.5-coder-32b-instruct`, le plus cher des 13 modèles routés qui en ont un (60 000 par million de jetons) | 10 000 « neurons » par jour ; 300 requêtes par minute pour le texte, non comptées : les neurons plafonnent bien avant ; un modèle routé sans prix à la page n'entre pas dans la conversion | 29/11/2026 | [developers.cloudflare.com](https://developers.cloudflare.com/workers-ai/platform/pricing/) |
| ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | compte | 50 | 0 | — | — | requêtes : quota par jour que le fournisseur énonce |  | 1 000 par jour une fois 10 crédits achetés, ce que le compte n'a pas fait | 29/11/2026 | [openrouter.ai](https://openrouter.ai/docs/api_reference/limits) |
| ![Requesty](https://img.shields.io/badge/Requesty-1677FF) Requesty | compte | 200 | 0 | — | — | requêtes : quota par jour que le fournisseur énonce |  | par organisation neuve, tous les modèles gratuits ensemble ; 1 000 par jour et 60 par minute pour une organisation qui paie | 29/11/2026 | [docs.requesty.ai](https://docs.requesty.ai/features/free-models) |
| ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) Aion Labs | compte | 21 600 | 0 | 20 000 | 0 | requêtes : débit par minute que le fournisseur énonce, ramené à 24 h ; jetons : quota par jour que le fournisseur énonce |  | la page ne dit pas si c'est par compte ou par modèle : le registre lit un compteur de compte (conditions du 2026-11-23) | 29/11/2026 | [www.aionlabs.ai](https://www.aionlabs.ai/docs/rate-limits/) |
| ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | compte | 0 | 57 600 | — | — | requêtes : NVIDIA dit que sa limite varie selon le modèle et la charge ; 40 par minute est le chiffre de la page du compte |  | 40 est le chiffre de la page du compte ; NVIDIA dit que la limite varie par modèle et ne la publie pas, aucune page publique ne la donne | 22/11/2026 | [registre](PROVIDERS.md#nvidia--un-service-dessai-des-limites-inconnues-et-une-place-dans-chaque-cascade) |
| ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | adresse IP | 4 800 | 0 | — | — | requêtes : débit par heure que le fournisseur énonce, ramené à 24 h |  | tous les modèles gratuits ensemble, par adresse IP | 29/11/2026 | [kilo.ai](https://kilo.ai/docs/gateway/authentication) |
| ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | modèle | 86 400 | 0 | — | — | requêtes : débit par minute que le fournisseur énonce, ramené à 24 h | 30 modèles routés | par adresse IP et par modèle, sans clé ; 400 par minute avec une clé, mais un moyen de paiement est alors exigé | 29/11/2026 | [docs.ovhcloud.com](https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-getting-started) |
| ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | compte | — | — | — | — | — |  | limite inconnue ; crédit mensuel gratuit commun, dont ni la page des tarifs ni celle des limites ne donne le montant ; limites par modèle non chiffrées | 29/11/2026 | [vercel.com](https://vercel.com/docs/ai-gateway/pricing) |
| ![Zai](https://img.shields.io/badge/Zai-808080) Zai | compte | — | — | — | — | — |  | limite inconnue ; trois modèles gratuits, aucune limite écrite sur la page | 29/11/2026 | [docs.z.ai](https://docs.z.ai/guides/overview/pricing) |
| ![Cent AI](https://img.shields.io/badge/Cent%20AI-FBBF24) Cent AI | compte | — | — | — | — | — |  | aucune limite annoncée ; gratuit jusqu'à la fin de novembre, la suite est inconnue | 22/11/2026 | [registre](PROVIDERS.md#cent-ai--un-modèle-gratuit-jusquau-30-novembre-et-ce-qui-suit-est-inconnu) |
| ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | compte | 28 800 | 0 | — | — | requêtes : débit par minute que le fournisseur énonce, ramené à 24 h |  | ressource F0 : 0,5 million de caractères neuronaux par mois, une unité que le tableau ne compte pas, et 10 minutes d'audio au plus par requête ; les 20 requêtes par 60 secondes sont les « transactions » de la page des quotas | 24/11/2026 | [azure.microsoft.com](https://azure.microsoft.com/en-us/pricing/details/cognitive-services/speech-services/) |
| ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | modèle | — | — | — | — | — | 18 modèles routés | limite inconnue ; un quota gratuit unique par modèle, sans renouvellement écrit : 200 millions de jetons pour la plupart des modèles courants, 50 millions pour les modèles de domaine plus anciens ; la page ne le donne pas par période, donc aucun chiffre n'est compté | 24/11/2026 | [docs.voyageai.com](https://docs.voyageai.com/docs/pricing) |
| ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | compte | — | — | — | — | — |  | 3 000 000 jetons par mois ; 3 millions de jetons par période glissante de 30 jours pour tout le compte, après une vérification de carte sans débit ; un appel à la fois sur un compte gratuit, servi après les clients payants (console, 2026-11-29) ; la page dit « a launch offer » qui peut changer | 24/11/2026 | [axforge.ai](https://axforge.ai/pricing/) |
| ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | compte | — | — | — | — | — |  | aucune limite annoncée ; agrégateur local sans quota à lui | 21/11/2026 | [registre](PROVIDERS.md#les-fournisseurs-gratuits-examinés-ceux-retenus-et-ceux-écartés) |

Payants, sans palier gratuit : ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral, ![DeepSeek](https://img.shields.io/badge/DeepSeek-4D6BFE) DeepSeek, ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) Anthropic.

[↑ Retour en haut](#catalogue-de-la-passerelle-litellm)

## Les groupes d'accès et les types de LiteLLM

Chaque entrée est dans le groupe de son type, ce qui permet de limiter une clé virtuelle à un type de modèles dans l'interface de LiteLLM. Les groupes sont des étiquettes que ce dépôt pose sur les entrées (`model_info.access_groups`), alors que le type est le `model_info.mode` de LiteLLM, un ensemble borné : une entrée sans `mode` est un modèle de conversation. Un routeur suit sa tête : une clé qui atteint l'entrée atteint les routeurs dont elle est la tête.

| Groupe | Type LiteLLM | Usage | Remarque |
| --- | --- | --- | --- |
| `LLM` | chat (aucun `mode`) | Texte : conversation et complétion | — |
| `STT` | `audio_transcription` | Transcription de la parole (`/audio/transcriptions`) | — |
| `TTS` | `audio_speech` | Synthèse vocale (`/audio/speech`) | — |
| `Embeddings` | `embedding` | Vecteurs d'un texte (`/embeddings`) | — |
| `Decisions` | `evaluation` | Décisions typées | — |
| `Extraction` | `extraction` | Extraction typée | — |
| `Images` | `image_generation` | Génération d'images (`/images/generations`) | — |
| `Videos` | `video_generation` | Génération de vidéos (`/videos`) | — |
| `Rerank` | `rerank` | Reclassement de documents (`/rerank`) | — |
| `Moderation` | `moderation` | Modération de contenu (`/moderations`) | — |
| `OCR` | `ocr` | Lecture du texte d'une image ou d'un PDF (`/ocr`) | — |
| `Fiction` | chat (aucun `mode`) | Texte : conversation et complétion | mis à part : seules les entrées qui lisent la clé de Aion Labs en font partie, et aucune clé qui n'a que `LLM` ne les atteint |

Ces groupes s'ajoutent au groupe du type : une entrée qui en porte un est aussi dans celui de son type, et la ligne dit sur quel groupe de type il se trouve.

| Groupe supplémentaire | Groupe de type |
| --- | --- |
| `Private-Data` | `Decisions` |
| `Private-Data` | `Embeddings` |
| `Private-Data` | `Extraction` |
| `Private-Data` | `Fiction` |
| `Private-Data` | `LLM` |
| `Private-Data` | `Rerank` |
| `Private-Data` | `STT` |
| `Private-Data` | `TTS` |
| `Claude-Code` | `LLM` |
| `Public-Data-Only` | `Embeddings` |
| `Public-Data-Only` | `Images` |
| `Public-Data-Only` | `LLM` |
| `Public-Data-Only` | `Moderation` |
| `Public-Data-Only` | `Rerank` |
| `Public-Data-Only` | `STT` |
| `Public-Data-Only` | `TTS` |

[↑ Retour en haut](#catalogue-de-la-passerelle-litellm)

## Les routeurs

Un routeur est un nom que le client écrit et derrière lequel LiteLLM essaie les membres de sa cascade dans l'ordre, en passant au suivant quand un membre échoue. Les cascades ci-dessous sont celles du modèle rendu avec la clé de tous les fournisseurs : sans la clé d'un fournisseur, ses entrées disparaissent et l'ordre des autres ne change pas. Le rôle d'un routeur est la première phrase du commentaire qui ouvre sa cascade dans le modèle, en anglais comme lui ; le reste vient des contrats des routeurs. Les membres d'une cascade sont dans l'ordre de ses lignes, le premier d'abord. Le premier est la tête, que l'alias du routeur appelle : le modèle la retire de la cascade qu'il rend, parce que LiteLLM rappelle une seconde fois une tête qui a échoué quand sa cascade la tient aussi, un contournement à retirer quand LiteLLM sera corrigé.

| Routeur | Rôle | Tête |
| --- | --- | --- |
| `Auto` | Aiguille chaque requête vers `Auto-Flash-Lite`, `Auto-Flash`, `Auto-Pro` selon sa complexité | — |
| `Auto-Pro` | Pure reasoning, multi-step logic, architecture | `gemini-4-hydrogen` |
| `Auto-Flash` | Balanced daily driver | `gemini-4-hydrogen` |
| `Auto-Flash-Lite` | Simple, short asks | `gemini-3-5-flash-lite` |
| `Auto-Code` | Refactoring, Ansible playbooks, Bash/Python scripts | `gemini-4-hydrogen` |
| `Auto-Claude-Code` | 100% agentic CLI (strict tool/function calling, 128k+ context) | `gemini-4-hydrogen` |
| `Auto-STT` | Speech to text, for "/audio/transcriptions" | `whisper-large-v3-groq` |
| `Auto-TTS` | Text to speech, for /audio/speech | `gemini-3-8-flash-tts` |
| `Auto-Decision` | Clef's typed decisions, for "/v1/systemone" and "/v1/decisions" | `clef-cloudflare` |
| `Auto-Extraction` | Clairic's typed extraction, for "/v1/extraction" | `clairic-cloudflare` |
| `Auto-Fiction` | The role-play and fiction models of Aion Labs, and only those | `aion-3-5-aion-labs` |
| `Auto-Paid` | The models paid from a credit, Anthropic's, and only those | `claude-fable-5-2-anthropic` |

### `Auto`

Cette entrée n'a pas de cascade : le routeur qu'elle choisit a la sienne.

| Complexité de la requête | Routeur choisi |
| --- | --- |
| `SIMPLE` | `Auto-Flash-Lite` |
| `MEDIUM` | `Auto-Flash` |
| `COMPLEX` | `Auto-Pro` |
| `REASONING` | `Auto-Pro` |

### `Auto-Pro`

- Classement : indice d'intelligence
- Derniers recours : `deepseek-v4-pro-direct`, `omniroute-free-reasoning`

| Entrée | Fournisseur | Niveau | Remarque |
| --- | --- | --- | --- |
| `gemini-4-hydrogen` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `high` | tête, appelée par l'alias |
| `kimi-k3-1-pro-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `gemini-3-8-flash` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `high` | — |
| `gemini-3-7-flash` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | — | — |
| `inkling-2-small-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `step-5-preview-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `minimax-m3-1-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `minimax-m3-1-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `mistral-large-4-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | défaut : high | — |
| `glm-5-3-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | défaut : max | — |
| `ling-3-1-flash-1019-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `muse-spark-open-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `mimo-v2-6-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-5-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-5-2-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `mimo-v2-6-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | — | — |
| `glm-5-3-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | — | — |
| `qwen3-8-flash-next-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | — | — |
| `beam-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | — | — |
| `nemotron-ultra-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | `high` | — |
| `nemotron-ultra-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) Requesty | `max` | — |
| `nemotron-ultra-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `nemotron-ultra-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `nemotron-ultra-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | `high` | — |
| `nemotron-reasoning-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | — | — |
| `nemotron-reasoning-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) Requesty | `max` | — |
| `nemotron-reasoning-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `nemotron-reasoning-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | — | — |
| `nemotron-super-vl-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | — | — |
| `nemotron-super-vl-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `nemotron-super-vl-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `nemotron-super-vl-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | — | — |
| `hy4-flash-cent-ai` | ![Cent AI](https://img.shields.io/badge/Cent%20AI-FBBF24) Cent AI | — | — |
| `deepseek-v4-1-flash-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `qwen3-5-397b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `gpt-oss-120b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `deepseek-v4-pro-direct` | ![DeepSeek](https://img.shields.io/badge/DeepSeek-4D6BFE) DeepSeek | défaut : high | dernier recours |
| `omniroute-free-reasoning` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | — | dernier recours |

### `Auto-Flash`

- Classement : indice d'intelligence
- Derniers recours : `deepseek-flash-direct`, `omniroute-free-auto`, `openrouter-auto-free`

| Entrée | Fournisseur | Niveau | Remarque |
| --- | --- | --- | --- |
| `gemini-4-hydrogen` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `high` | tête, appelée par l'alias |
| `kimi-k3-1-pro-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `gemini-3-8-flash` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `high` | — |
| `gemini-3-7-flash` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | — | — |
| `inkling-2-small-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `step-5-preview-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `minimax-m3-1-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `minimax-m3-1-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `mistral-large-4-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | défaut : high | — |
| `glm-5-3-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | défaut : max | — |
| `ling-3-1-flash-1019-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `muse-spark-open-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `mimo-v2-6-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `mimo-v2-6-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | — | — |
| `glm-5-3-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | — | — |
| `qwen3-8-flash-next-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | — | — |
| `gemini-3-6-flash` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `high` | — |
| `gpt-5-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-5-2-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gemini-3-flash-preview` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `high` | — |
| `kimi-k2-7-code-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-5-1-thinking-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-5-1-thinking-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `qwen3-6-plus-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `inkling-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `o3-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `qwen3-5-plus-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `o3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `o3-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `qwen3-6-27b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-5-4-nano-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `deepseek-v3-2-thinking-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-5-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-5-mini-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `o4-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `qwen3-8-27b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | — | — |
| `gpt-oss-120b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | défaut : medium | — |
| `gpt-oss-120b-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | défaut : medium | — |
| `gpt-oss-120b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `omniroute-cfp-gpt-oss-120b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | défaut : medium | — |
| `qwen3-8-27b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | défaut : non-reasoning | — |
| `gemma-4-31b-gemini` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | — | — |
| `gemma-4-31b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | — | — |
| `gemma-4-31b-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) Requesty | `high` | — |
| `qwen3-6-35b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `qwen3-5-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `glm-4-7-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `kimi-k2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `deepseek-v3-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gemini-2-5-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `mistral-medium-3-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-5-nano-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `particle-1-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | `xhigh` | — |
| `particle-1-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | `max` | — |
| `ernie-5-5-flash-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | `high` | — |
| `ernie-5-5-flash-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | `high` | — |
| `beam-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | — | — |
| `nemotron-super-vl-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | — | — |
| `nemotron-super-vl-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `nemotron-super-vl-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `nemotron-super-vl-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | — | — |
| `flint-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | — | — |
| `flint-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | — | — |
| `glyph-cluster-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | — | — |
| `openrouter-auto-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | — | dernier recours |
| `kilo-auto-free` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | — | — |
| `kilo-openrouter-free` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | — | — |
| `hy4-flash-cent-ai` | ![Cent AI](https://img.shields.io/badge/Cent%20AI-FBBF24) Cent AI | — | — |
| `qwen-3-14b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `qwen-3-30b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `qwen-3-32b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `qwen3-coder-30b-a3b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `qwen3-vl-instruct-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `qwen3-7-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `qwen3-8-omni-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `nova-2-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `seed-2-1-turbo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `apex-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `mercury-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `ling-3-0-flash-vl-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `lfm2-5-24b-a2b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `longcat-2-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `llama-3-1-8b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `muse-ember-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `codestral-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `ministral-14b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `ministral-3b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `ministral-8b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `mistral-nemo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `nemotron-3-super-120b-a12b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `nemotron-nano-12b-v2-vl-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `nemotron-nano-9b-v2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-5-1-codex-max-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `flint-v1-0-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `hy4-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `glm-4-5v-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `glm-4-7-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `glm-4-7-flashx-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `glm-5v-turbo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `mistral-small-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `deepseek-v4-1-flash-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `qwen3-5-397b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `gpt-oss-120b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `llama-3-3-70b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `qwen3-8-27b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `qwen3-6-27b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `qwen3-8-27b-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | défaut : xhigh | — |
| `qwen3-6-35b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `nemotron3-omni-30b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `mistral-small-3-2-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `mistral-medium` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | — | — |
| `mistral-small` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | — | — |
| `ministral-14b` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | — | — |
| `ministral-8b` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | — | — |
| `deepseek-flash-direct` | ![DeepSeek](https://img.shields.io/badge/DeepSeek-4D6BFE) DeepSeek | défaut : high | dernier recours |
| `omniroute-free-auto` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | — | dernier recours |

### `Auto-Flash-Lite`

- Classement : indice d'intelligence, moins le temps jusqu'au premier jeton de la réponse
- Quota partagé avec : `Auto-Pro`, `Auto-Flash` : un membre qui est le même modèle chez le même fournisseur que l'un de leurs membres passe en dernier
- Derniers recours : `ministral-3b`, `omniroute-free-fast`

| Entrée | Fournisseur | Niveau | Remarque |
| --- | --- | --- | --- |
| `gemini-3-5-flash-lite` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | défaut : minimal | tête, appelée par l'alias |
| `gemini-3-1-flash-lite` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | défaut : minimal | — |
| `lfm-3-1-7b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | — | — |
| `lfm-3-1-7b-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | — | — |
| `nemotron-lightning-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | — | — |
| `nemotron-lightning-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) Requesty | — | — |
| `nemotron-lightning-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `nemotron-lightning-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `nemotron-lightning-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | — | — |
| `gemini-2-5-flash-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-4-1-nano-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `llama-4-scout-17b-16e-instruct-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | — | — |
| `llama-4-scout-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `llama-4-maverick-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `nova-micro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `qwen3-next-80b-a3b-instruct-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `qwen3-coder-next-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-4-1-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-4-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-4-1-mini-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-4-1-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `omniroute-cfp-llama-4-scout` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | — | — |
| `gemma-3-4b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `gpt-4o-mini-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-4o-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `nova-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-4o-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-4o-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `llama-3-3-70b-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | — | — |
| `llama-3-3-70b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `omniroute-cfp-llama-3-3-70b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | — | — |
| `gemma-3-12b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `nova-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `mistral-large-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `command-a-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `ling-3-0-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-5-1-codex-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-5-1-codex-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `glm-4-5-air-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `deepseek-r1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `step-3-7-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `minimax-m2-7-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `minimax-m2-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `hy3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gpt-oss-20b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | défaut : medium | — |
| `gpt-oss-20b-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | défaut : medium | — |
| `gpt-oss-20b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `omniroute-cfp-gpt-oss-20b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | défaut : medium | — |
| `gemma-4-26b-gemini` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | — | — |
| `gemma-4-26b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | — | — |
| `gemma-4-26b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |
| `gemma-4-26b-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | — | — |
| `omniroute-cfp-gemma-4-26b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | — | — |
| `qwen2-5-coder-32b-instruct-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | — | — |
| `omniroute-cfp-qwen2-5-coder-32b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | — | — |
| `mistral-small-3-1-24b-instruct-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | — | — |
| `omniroute-cfp-mistral-small-3-1-24b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | — | — |
| `llama-3-2-11b-vision-instruct-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | — | — |
| `mistral-7b-instruct-v0-2-lora-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | — | — |
| `granite-4-0-h-micro-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | — | — |
| `omniroute-cfp-granite-4-0-h-micro` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | — | — |
| `nemotron-bolt-e4b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `gpt-oss-20b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `gemma-4-26b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `nemotron3-nano-30b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `qwen3-5-9b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `olala-mini-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `gemini-3-8-flash-low` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `low` | — |
| `gemini-3-7-flash` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | — | — |
| `gemini-4-hydrogen-low` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `low` | — |
| `qwen3-8-27b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | défaut : non-reasoning | — |
| `hy4-flash-cent-ai` | ![Cent AI](https://img.shields.io/badge/Cent%20AI-FBBF24) Cent AI | — | — |
| `ministral-3b` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | — | dernier recours |
| `omniroute-free-fast` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | — | dernier recours |
| `inkling-2-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | — | — |

### `Auto-Code`

- Classement : position dans les benchmarks de code
- Derniers recours : `deepseek-v4-pro-direct`, `omniroute-free-code`

| Entrée | Fournisseur | Niveau | Remarque |
| --- | --- | --- | --- |
| `gemini-4-hydrogen` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `high` | tête, appelée par l'alias |
| `gemini-3-8-flash` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `high` | — |
| `gemini-3-7-flash` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | — | — |
| `glm-5-3-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | défaut : max | — |
| `glm-5-3-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | — | — |
| `kimi-k3-1-pro-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `step-5-preview-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `minimax-m3-1-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `mistral-large-4-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | défaut : high | — |
| `qwen3-8-27b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | — | — |
| `qwen3-8-27b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | défaut : non-reasoning | — |
| `gemini-3-6-flash` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `high` | — |
| `laguna-xs-2-1-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `glm-4-7-flash-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | — | — |
| `glm-4-7-flash-zai` | ![Zai](https://img.shields.io/badge/Zai-808080) Zai | — | — |
| `omniroute-cfp-glm-4-7-flash` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | — | — |
| `glm-4-5-flash-zai` | ![Zai](https://img.shields.io/badge/Zai-808080) Zai | — | — |
| `deepseek-v4-1-flash-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `qwen3-5-397b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `gpt-oss-120b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `qwen3-8-27b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `qwen3-8-27b-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | défaut : xhigh | — |
| `qwen3-6-35b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `laguna-xs-2-1-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | — | — |
| `codestral` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | — | — |
| `codestral-2508` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | — | — |
| `deepseek-v4-pro-direct` | ![DeepSeek](https://img.shields.io/badge/DeepSeek-4D6BFE) DeepSeek | défaut : high | dernier recours |
| `omniroute-free-code` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | — | dernier recours |

### `Auto-Claude-Code`

- Dérive de : `Auto-Code`, ordonné de la même façon, sans les membres qui ne répondent pas aux exigences ci-dessous
- Exige des membres : les appels d'outils

| Entrée | Fournisseur | Niveau | Remarque |
| --- | --- | --- | --- |
| `gemini-4-hydrogen` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `high` | tête, appelée par l'alias |
| `gemini-3-8-flash` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `high` | — |
| `gemini-3-7-flash` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | — | — |
| `glm-5-3-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | défaut : max | — |
| `glm-5-3-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | — | — |
| `kimi-k3-1-pro-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `step-5-preview-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `minimax-m3-1-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `mistral-large-4-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | défaut : high | — |
| `qwen3-8-27b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | — | — |
| `qwen3-8-27b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | défaut : non-reasoning | — |
| `gemini-3-6-flash` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `high` | — |
| `laguna-xs-2-1-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | — | — |
| `glm-4-7-flash-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | — | — |
| `glm-4-7-flash-zai` | ![Zai](https://img.shields.io/badge/Zai-808080) Zai | — | — |
| `glm-4-5-flash-zai` | ![Zai](https://img.shields.io/badge/Zai-808080) Zai | — | — |
| `qwen3-8-27b-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | défaut : xhigh | — |
| `codestral` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | — | — |
| `codestral-2508` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | — | — |
| `deepseek-v4-pro-direct` | ![DeepSeek](https://img.shields.io/badge/DeepSeek-4D6BFE) DeepSeek | défaut : high | — |

### `Auto-STT`


| Entrée | Fournisseur | Niveau | Remarque |
| --- | --- | --- | --- |
| `whisper-large-v3-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | — | tête, appelée par l'alias |
| `whisper-large-v3-turbo-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | — | — |
| `gemini-3-5-transcribe` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | — | — |
| `voxtral-mini-mistral` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | — | — |

### `Auto-TTS`


| Entrée | Fournisseur | Niveau | Remarque |
| --- | --- | --- | --- |
| `gemini-3-8-flash-tts` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | — | tête, appelée par l'alias |
| `gemini-3-8-flash-lite-tts` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | — | — |
| `gemini-2-5-flash-preview-tts` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | — | — |
| `gemini-3-1-flash-tts-preview` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | — | — |
| `fr-fr-henri-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | — | — |

### `Auto-Decision`


| Entrée | Fournisseur | Niveau | Remarque |
| --- | --- | --- | --- |
| `clef-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | — | tête, appelée par l'alias |
| `clef-omni-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | — | — |
| `clef-flash-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | — | — |

### `Auto-Extraction`


| Entrée | Fournisseur | Niveau | Remarque |
| --- | --- | --- | --- |
| `clairic-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | — | tête, appelée par l'alias |
| `clairic-flash-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | — | — |

### `Auto-Fiction`

- Classement : indice d'intelligence

| Entrée | Fournisseur | Niveau | Remarque |
| --- | --- | --- | --- |
| `aion-3-5-aion-labs` | ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) Aion Labs | — | tête, appelée par l'alias |
| `aion-3-5-mini-aion-labs` | ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) Aion Labs | — | — |
| `aion-rp-llama-3-1-8b-aion-labs` | ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) Aion Labs | — | — |

### `Auto-Paid`

- Classement : indice d'intelligence

| Entrée | Fournisseur | Niveau | Remarque |
| --- | --- | --- | --- |
| `claude-fable-5-2-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) Anthropic | défaut : high | tête, appelée par l'alias |
| `claude-opus-5-5-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) Anthropic | défaut : medium | — |
| `claude-sonnet-5-5-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) Anthropic | défaut : high | — |
| `claude-haiku-5-5-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) Anthropic | défaut : medium | — |

[↑ Retour en haut](#catalogue-de-la-passerelle-litellm)

## Les fournisseurs

Un fournisseur est celui que lit l'entrée : la clé dont la variable est donnée, ou une passerelle qui n'en demande aucune. Un fournisseur dont la clé n'est pas donnée n'a aucune entrée dans la configuration rendue. La couleur de la pastille est celle du logo du fournisseur, et le générateur dit d'où chacune vient.

Les limites gratuites de chaque fournisseur, avec la page lue et le jour, sont dans [le tableau de ROUTING.md](ROUTING.md#les-limites-gratuites-des-fournisseurs) et additionnées dans [la capacité gratuite](#capacité-gratuite). Celles que le modèle de configuration fixe à une entrée, `rpm`, `tpm` et `rpd`, sont dans le tableau des modèles.

| Fournisseur | Variable de la clé |
| --- | --- |
| ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `Artificial_Intelligence_LiteLLM_Gemini_API_key` |
| ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | `Artificial_Intelligence_LiteLLM_Mistral_API_key` |
| ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | `Artificial_Intelligence_LiteLLM_Groq_API_key` |
| ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | `Artificial_Intelligence_LiteLLM_OpenRouter_API_key` |
| ![DeepSeek](https://img.shields.io/badge/DeepSeek-4D6BFE) DeepSeek | `Artificial_Intelligence_LiteLLM_DeepSeek_API_key` |
| ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | `Artificial_Intelligence_LiteLLM_Cloudflare_API_key` |
| ![Zai](https://img.shields.io/badge/Zai-808080) Zai | `Artificial_Intelligence_LiteLLM_Zai_API_key` |
| ![Requesty](https://img.shields.io/badge/Requesty-1677FF) Requesty | `Artificial_Intelligence_LiteLLM_Requesty_API_key` |
| ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | `Artificial_Intelligence_LiteLLM_NVIDIA_API_key` |
| ![Cent AI](https://img.shields.io/badge/Cent%20AI-FBBF24) Cent AI | `Artificial_Intelligence_LiteLLM_Cent_AI_API_key` |
| ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) Aion Labs | `Artificial_Intelligence_LiteLLM_Aion_Labs_API_key` |
| ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `Artificial_Intelligence_LiteLLM_Vercel_AI_Gateway_API_key` |
| ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) Anthropic | `Artificial_Intelligence_LiteLLM_Anthropic_API_key` |
| ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `Artificial_Intelligence_LiteLLM_Azure_Speech_API_key` |
| ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `Artificial_Intelligence_LiteLLM_Voyage_AI_API_key` |
| ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | `Artificial_Intelligence_LiteLLM_AxForge_API_key` |
| ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | sans clé |
| ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | sans clé |
| ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | sans clé |

### ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Gemini_API_key`
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Claude-Code`, `Auto-STT`, `Auto-TTS`

### ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Mistral_API_key`
- Routeurs où il figure : `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Claude-Code`, `Auto-STT`

### ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Groq_API_key`
- Routeurs où il figure : `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Claude-Code`, `Auto-STT`

### ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter

- Variable de la clé : `Artificial_Intelligence_LiteLLM_OpenRouter_API_key`
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`

### ![DeepSeek](https://img.shields.io/badge/DeepSeek-4D6BFE) DeepSeek

- Variable de la clé : `Artificial_Intelligence_LiteLLM_DeepSeek_API_key`
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Code`, `Auto-Claude-Code`

### ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Cloudflare_API_key`
- Routeurs où il figure : `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Claude-Code`, `Auto-Decision`, `Auto-Extraction`

### ![Zai](https://img.shields.io/badge/Zai-808080) Zai

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Zai_API_key`
- Routeurs où il figure : `Auto-Code`, `Auto-Claude-Code`

### ![Requesty](https://img.shields.io/badge/Requesty-1677FF) Requesty

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Requesty_API_key`
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`

### ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA

- Variable de la clé : `Artificial_Intelligence_LiteLLM_NVIDIA_API_key`
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Claude-Code`

### ![Cent AI](https://img.shields.io/badge/Cent%20AI-FBBF24) Cent AI

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Cent_AI_API_key`
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`

### ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) Aion Labs

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Aion_Labs_API_key`
- Routeurs où il figure : `Auto-Fiction`

### ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Vercel_AI_Gateway_API_key`
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`

### ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) Anthropic

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Anthropic_API_key`
- Routeurs où il figure : `Auto-Paid`

### ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Azure_Speech_API_key`
- Routeurs où il figure : `Auto-TTS`

### ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Voyage_AI_API_key`
- Routeurs où il figure : —

### ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge

- Variable de la clé : `Artificial_Intelligence_LiteLLM_AxForge_API_key`
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Code`, `Auto-Claude-Code`

### ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo

- Variable de la clé : aucune, il est sans clé
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`

### ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud

- Variable de la clé : aucune, il est sans clé
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`

### ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute

- Variable de la clé : aucune, il est sans clé
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`

[↑ Retour en haut](#catalogue-de-la-passerelle-litellm)

## Les modèles

Une ligne par entrée de la liste des modèles, dans l'ordre du modèle. La fenêtre de contexte et la réponse la plus longue sont celles que le fournisseur sert, `model_info.max_input_tokens` et `model_info.max_output_tokens`. Le niveau est le `reasoning_effort` que le modèle fixe, sinon celui auquel les contrats disent que le fournisseur appelle l'entrée par défaut. `rpm`, `tpm` et `rpd` sont les limites que le modèle de configuration pose à l'entrée, `litellm_params.rpm`, `tpm` et `rpd` : des requêtes par minute, des jetons par minute et des requêtes par jour, que LiteLLM applique à l'entrée. Un tiret veut dire qu'aucune source ne donne la valeur, ou que le modèle de configuration n'en fixe aucune : les limites d'un fournisseur entier sont dans [le tableau de ROUTING.md](ROUTING.md#les-limites-gratuites-des-fournisseurs). Les scores d'Artificial Analysis et d'Epoch AI sont dans la section qui suit.

<details>
<summary>Le tableau des modèles (526 entrées)</summary>

| Entrée | Fournisseur | Type | Groupes | Routeurs | Niveau | Contexte | Sortie max | rpm | tpm | rpd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `gemini-4-hydrogen` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | chat | `LLM`, `Private-Data`, `Claude-Code` | `Auto-Pro`, `Auto-Flash`, `Auto-Code`, `Auto-Claude-Code` | `high` | 1 048 576 | 65 536 | 5 | 250 000 | 20 |
| `gemini-4-hydrogen-low` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | `low` | 1 048 576 | 65 536 | 5 | 250 000 | 20 |
| `gemini-3-8-flash` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | chat | `LLM`, `Private-Data`, `Claude-Code` | `Auto-Pro`, `Auto-Flash`, `Auto-Code`, `Auto-Claude-Code` | `high` | 1 048 576 | 65 536 | 5 | 250 000 | 20 |
| `gemini-3-8-flash-low` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | `low` | 1 048 576 | 65 536 | 5 | 250 000 | 20 |
| `gemini-3-7-flash` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | chat | `LLM`, `Private-Data`, `Claude-Code` | `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Claude-Code` | — | 1 048 576 | 65 536 | — | — | — |
| `gemini-3-6-flash` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | chat | `LLM`, `Private-Data`, `Claude-Code` | `Auto-Flash`, `Auto-Code`, `Auto-Claude-Code` | `high` | 1 048 576 | 65 536 | 5 | 250 000 | 20 |
| `gemini-3-5-flash-lite` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | défaut : minimal | 1 048 576 | 65 536 | 15 | 250 000 | 500 |
| `gemini-3-1-flash-lite` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | défaut : minimal | 1 048 576 | 65 536 | 15 | 250 000 | 500 |
| `gemini-3-flash-preview` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | chat | `LLM`, `Private-Data` | `Auto-Flash` | `high` | 1 048 576 | 65 536 | 5 | 250 000 | 20 |
| `gemma-4-31b-gemini` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | chat | `LLM`, `Private-Data` | `Auto-Flash` | — | 262 144 | — | 30 | 16 000 | 14 400 |
| `gemma-4-26b-gemini` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | — | 262 144 | — | 30 | 16 000 | 14 400 |
| `gemini-flash-latest` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | chat | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-flash-lite-latest` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | chat | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-3-8-live` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-3-8-live-extended-thinking` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-3-1-flash-live-preview` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-3-5-live-translate-preview` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-2-5-flash-native-audio-preview-12-2025` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-3-5-transcribe-live` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-robotics-er-2-streaming-preview` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-embedding-2` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | 100 | 30 000 | 1 000 |
| `gemini-embedding-001-gemini` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-3-8-flash-tts` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `audio_speech` | `TTS`, `Private-Data` | `Auto-TTS` | — | — | — | 3 | 10 000 | 10 |
| `gemini-3-8-flash-lite-tts` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `audio_speech` | `TTS`, `Private-Data` | `Auto-TTS` | — | — | — | 3 | 10 000 | 10 |
| `gemini-2-5-flash-preview-tts` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `audio_speech` | `TTS`, `Private-Data` | `Auto-TTS` | — | — | — | — | — | — |
| `gemini-3-1-flash-tts-preview` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `audio_speech` | `TTS`, `Private-Data` | `Auto-TTS` | — | — | — | — | — | — |
| `gemini-3-5-transcribe` | ![Gemini](https://img.shields.io/badge/Gemini-3186FF) Gemini | `audio_transcription` | `STT`, `Private-Data` | `Auto-STT` | — | — | — | 3 | 10 000 | 25 |
| `codestral` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | chat | `LLM`, `Private-Data`, `Claude-Code` | `Auto-Code`, `Auto-Claude-Code` | — | 256 000 | — | — | — | — |
| `codestral-2508` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | chat | `LLM`, `Private-Data`, `Claude-Code` | `Auto-Code`, `Auto-Claude-Code` | — | 256 000 | — | — | — | — |
| `mistral-medium` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | chat | `LLM`, `Private-Data` | `Auto-Flash` | — | 262 144 | — | — | — | — |
| `mistral-small` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | chat | `LLM`, `Private-Data` | `Auto-Flash` | — | 262 144 | — | — | — | — |
| `ministral-14b` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | chat | `LLM`, `Private-Data` | `Auto-Flash` | — | 262 144 | — | — | — | — |
| `ministral-8b` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | chat | `LLM`, `Private-Data` | `Auto-Flash` | — | 262 144 | — | — | — | — |
| `ministral-3b` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | — | 131 072 | — | — | — | — |
| `mistral-embed` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `codestral-embed` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `voxtral-mini-mistral` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | `audio_transcription` | `STT`, `Private-Data` | `Auto-STT` | — | — | — | — | — | — |
| `voxtral-mini-tts-mistral` | ![Mistral](https://img.shields.io/badge/Mistral-FA500F) Mistral | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `gpt-oss-120b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | défaut : medium | 131 072 | 65 536 | 30 | 8 000 | 1 000 |
| `gpt-oss-20b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | défaut : medium | 131 072 | 65 536 | 30 | 8 000 | 1 000 |
| `qwen3-8-27b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | chat | `LLM`, `Public-Data-Only`, `Claude-Code` | `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Claude-Code` | défaut : non-reasoning | 131 072 | 16 384 | 30 | 8 000 | 1 000 |
| `llama-prompt-guard-2-22m-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | `moderation` | `Moderation`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `whisper-large-v3-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | `audio_transcription` | `STT`, `Public-Data-Only` | `Auto-STT` | — | — | — | 20 | — | 2 000 |
| `whisper-large-v3-turbo-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | `audio_transcription` | `STT`, `Public-Data-Only` | `Auto-STT` | — | — | — | 20 | — | 2 000 |
| `orpheus-v1-english-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | `audio_speech` | `TTS`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `orpheus-arabic-saudi-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) Groq | `audio_speech` | `TTS`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `deepseek-v4-pro-direct` | ![DeepSeek](https://img.shields.io/badge/DeepSeek-4D6BFE) DeepSeek | chat | `LLM`, `Public-Data-Only`, `Claude-Code` | `Auto-Pro`, `Auto-Code`, `Auto-Claude-Code` | défaut : high | 1 048 576 | 393 216 | — | — | — |
| `deepseek-flash-direct` | ![DeepSeek](https://img.shields.io/badge/DeepSeek-4D6BFE) DeepSeek | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | défaut : high | 1 048 576 | 393 216 | — | — | — |
| `nemotron-ultra-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | `high` | 1 000 000 | 65 536 | — | — | — |
| `nemotron-reasoning-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 256 000 | 65 536 | — | — | — |
| `nemotron-lightning-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 000 000 | 65 536 | — | — | — |
| `nemotron-super-vl-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | chat | `LLM`, `Public-Data-Only` | `Auto-Pro`, `Auto-Flash` | — | 1 000 000 | 131 072 | — | — | — |
| `gemma-4-31b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 32 768 | — | — | — |
| `gemma-4-26b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 32 768 | — | — | — |
| `openrouter-auto-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | — | — | — | — | — |
| `particle-1-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | `xhigh` | 1 048 576 | 943 718 | — | — | — |
| `ernie-5-5-flash-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | `high` | 1 024 000 | 921 600 | — | — | — |
| `lfm-3-1-7b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 8 192 | — | — | — |
| `flint-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 235 929 | — | — | — |
| `nemotron-3-5-rerank-8b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | `rerank` | `Rerank`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemotron-3-embed-1b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemotron-3-5-embed-1b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemotron-3-5-embed-8b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) OpenRouter | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `gpt-oss-120b-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | chat | `LLM`, `Private-Data` | `Auto-Flash` | défaut : medium | 128 000 | — | — | — | — |
| `gpt-oss-20b-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | défaut : medium | 128 000 | — | — | — | — |
| `gemma-4-26b-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | — | 256 000 | — | — | — | — |
| `llama-3-3-70b-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | — | 24 000 | — | — | — | — |
| `glm-4-7-flash-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | chat | `LLM`, `Private-Data`, `Claude-Code` | `Auto-Code`, `Auto-Claude-Code` | — | 131 072 | — | — | — | — |
| `phonellm-mini-alpha-2-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | chat | `LLM`, `Private-Data` | — | — | 262 140 | — | — | — | — |
| `gemma-sea-lion-v4-27b-it-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | chat | `LLM`, `Private-Data` | — | — | 128 000 | — | — | — | — |
| `clef-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | `evaluation` | `Decisions`, `Private-Data` | `Auto-Decision` | — | — | — | — | — | — |
| `clef-omni-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | `evaluation` | `Decisions`, `Private-Data` | `Auto-Decision` | — | — | — | — | — | — |
| `clef-flash-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | `evaluation` | `Decisions`, `Private-Data` | `Auto-Decision` | — | — | — | — | — | — |
| `clairic-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | `extraction` | `Extraction`, `Private-Data` | `Auto-Extraction` | — | — | — | — | — | — |
| `clairic-flash-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | `extraction` | `Extraction`, `Private-Data` | `Auto-Extraction` | — | — | — | — | — | — |
| `granite-4-0-h-micro-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | — | 131 000 | — | — | — | — |
| `llama-3-2-11b-vision-instruct-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | — | 128 000 | — | — | — | — |
| `llama-4-scout-17b-16e-instruct-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | — | 131 000 | — | — | — | — |
| `mistral-7b-instruct-v0-2-lora-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | — | 15 000 | — | — | — | — |
| `mistral-small-3-1-24b-instruct-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | — | 128 000 | — | — | — | — |
| `qwen2-5-coder-32b-instruct-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | — | 32 768 | — | — | — | — |
| `qwen3-8-27b-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | chat | `LLM`, `Private-Data`, `Claude-Code` | `Auto-Flash`, `Auto-Code`, `Auto-Claude-Code` | défaut : xhigh | 262 144 | — | — | — | — |
| `bge-m3-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `embeddinggemma-2-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `qwen3-embedding-0-6b-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `plamo-embedding-1b-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `bge-small-en-v1-5-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `bge-base-en-v1-5-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `bge-large-en-v1-5-cloudflare` | ![Cloudflare](https://img.shields.io/badge/Cloudflare-F48220) Cloudflare | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `glm-4-7-flash-zai` | ![Zai](https://img.shields.io/badge/Zai-808080) Zai | chat | `LLM`, `Public-Data-Only`, `Claude-Code` | `Auto-Code`, `Auto-Claude-Code` | — | 200 000 | 128 000 | — | — | — |
| `glm-4-5-flash-zai` | ![Zai](https://img.shields.io/badge/Zai-808080) Zai | chat | `LLM`, `Public-Data-Only`, `Claude-Code` | `Auto-Code`, `Auto-Claude-Code` | — | 128 000 | 96 000 | — | — | — |
| `glm-4-6v-flash-zai` | ![Zai](https://img.shields.io/badge/Zai-808080) Zai | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemotron-ultra-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | `high` | 1 000 000 | 65 536 | — | — | — |
| `nemotron-reasoning-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 256 000 | 65 536 | — | — | — |
| `nemotron-lightning-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 000 000 | 65 536 | — | — | — |
| `nemotron-super-vl-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | chat | `LLM`, `Public-Data-Only` | `Auto-Pro`, `Auto-Flash` | — | 1 000 000 | 131 072 | — | — | — |
| `particle-1-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | `max` | 1 048 576 | 943 718 | — | — | — |
| `ernie-5-5-flash-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | `high` | 1 024 000 | 921 600 | — | — | — |
| `lfm-3-1-7b-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 8 192 | — | — | — |
| `beam-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | chat | `LLM`, `Public-Data-Only` | `Auto-Pro`, `Auto-Flash` | — | 1 048 576 | 131 072 | — | — | — |
| `flint-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 235 929 | — | — | — |
| `glyph-cluster-kilo` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 256 000 | 256 000 | — | — | — |
| `kilo-auto-free` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 256 000 | 32 768 | — | — | — |
| `kilo-openrouter-free` | ![Kilo](https://img.shields.io/badge/Kilo-FFDD00) Kilo | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 200 000 | — | — | — | — |
| `deepseek-v4-1-flash-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | `Auto-Pro`, `Auto-Flash`, `Auto-Code` | — | 1 048 576 | 262 144 | — | — | — |
| `qwen3-5-397b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | `Auto-Pro`, `Auto-Flash`, `Auto-Code` | — | 262 144 | 262 144 | — | — | — |
| `gpt-oss-120b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | `Auto-Pro`, `Auto-Flash`, `Auto-Code` | — | 131 072 | 131 072 | — | — | — |
| `qwen3-8-27b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | `Auto-Flash`, `Auto-Code` | — | 262 144 | 262 144 | — | — | — |
| `qwen3-6-35b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | `Auto-Flash`, `Auto-Code` | — | 262 144 | 65 536 | — | — | — |
| `nemotron3-omni-30b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | `Auto-Flash` | — | 131 072 | 65 536 | — | — | — |
| `mistral-small-3-2-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | `Auto-Flash` | — | 131 072 | 131 072 | — | — | — |
| `gpt-oss-20b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | — | 131 072 | 65 536 | — | — | — |
| `gemma-4-26b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | — | 262 144 | 65 536 | — | — | — |
| `nemotron3-nano-30b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | — | 262 144 | 65 536 | — | — | — |
| `qwen3-5-9b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | — | 262 144 | 65 536 | — | — | — |
| `olala-mini-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite` | — | 32 768 | 16 384 | — | — | — |
| `laguna-xs-2-1-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | `Auto-Code` | — | 131 072 | 65 536 | — | — | — |
| `llama-3-3-70b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | `Auto-Flash` | — | 131 072 | 131 072 | — | — | — |
| `qwen3-6-27b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | `Auto-Flash` | — | 262 144 | 262 144 | — | — | — |
| `olala-summarise-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | — | — | 32 768 | 16 384 | — | — | — |
| `olala-translate-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | — | — | 8 192 | 8 192 | — | — | — |
| `qwen3-vl-30b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | — | — | 32 768 | 16 384 | — | — | — |
| `qwen2-5-vl-72b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | — | — | 32 768 | 32 768 | — | — | — |
| `qwen3guard-gen-0-6b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | — | — | 32 768 | 16 384 | — | — | — |
| `qwen3guard-gen-8b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | chat | `LLM`, `Private-Data` | — | — | 32 768 | 16 384 | — | — | — |
| `bge-m3-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `bge-multilingual-gemma2-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `qwen3-embedding-8b-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `whisper-large-v3-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | `audio_transcription` | `STT`, `Private-Data` | — | — | — | — | — | — | — |
| `whisper-large-v3-turbo-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | `audio_transcription` | `STT`, `Private-Data` | — | — | — | — | — | — | — |
| `nvr-tts-en-us-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `nvr-tts-es-es-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `nvr-tts-it-it-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `nvr-tts-de-de-ovh` | ![OVHcloud](https://img.shields.io/badge/OVHcloud-000E9C) OVHcloud | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `nemotron-ultra-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) Requesty | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | `max` | 1 048 576 | 65 536 | — | — | — |
| `nemotron-reasoning-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) Requesty | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | `max` | 131 072 | 20 480 | — | — | — |
| `nemotron-lightning-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) Requesty | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 65 536 | — | — | — |
| `gemma-4-31b-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) Requesty | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | `high` | 262 144 | 8 192 | — | — | — |
| `fr-fr-alain-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-fr-brigitte-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-fr-celeste-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-fr-claude-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-fr-coralie-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-fr-denise-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-fr-eloise-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-fr-henri-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | `Auto-TTS` | — | — | — | — | — | — |
| `fr-fr-jacqueline-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-fr-jerome-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-fr-josephine-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-fr-maurice-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-fr-yves-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-fr-yvette-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-fr-lucien-multilingual-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-fr-remy-multilingual-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-fr-vivienne-multilingual-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-ca-antoine-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-ca-jean-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-ca-sylvie-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-ca-thierry-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-ch-ariane-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-ch-fabrice-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-be-charline-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `fr-be-gerard-azure` | ![Azure Speech](https://img.shields.io/badge/Azure%20Speech-0078D4) Azure Speech | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `kimi-k3-1-pro-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only`, `Claude-Code` | `Auto-Pro`, `Auto-Flash`, `Auto-Code`, `Auto-Claude-Code` | — | 1 048 576 | — | — | — | — |
| `mistral-large-4-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only`, `Claude-Code` | `Auto-Pro`, `Auto-Flash`, `Auto-Code`, `Auto-Claude-Code` | défaut : high | 1 048 576 | — | — | — | — |
| `nemotron-ultra-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 1 048 576 | — | — | — | — |
| `nemotron-reasoning-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 262 144 | — | — | — | — |
| `nemotron-lightning-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | — | — | — | — |
| `nemotron-super-vl-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only` | `Auto-Pro`, `Auto-Flash` | — | 1 048 576 | — | — | — | — |
| `nemotron-bolt-e4b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 65 536 | — | — | — | — |
| `glm-5-3-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only`, `Claude-Code` | `Auto-Pro`, `Auto-Flash`, `Auto-Code`, `Auto-Claude-Code` | défaut : max | — | — | — | — | — |
| `minimax-m3-1-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only`, `Claude-Code` | `Auto-Pro`, `Auto-Flash`, `Auto-Code`, `Auto-Claude-Code` | — | 1 000 000 | — | — | — | — |
| `step-5-preview-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only`, `Claude-Code` | `Auto-Pro`, `Auto-Flash`, `Auto-Code`, `Auto-Claude-Code` | — | 1 000 000 | 1 000 000 | — | — | — |
| `laguna-xs-2-1-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only`, `Claude-Code` | `Auto-Code`, `Auto-Claude-Code` | — | 262 144 | — | — | — | — |
| `gemma-3-12b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | — | — | — | — | — |
| `gemma-3-4b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | — | — | — | — | — |
| `cosmos-reason2-8b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `ising-calibration-1-5-31b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `riva-translate-4b-instruct-v2-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemoguard-topic-control-8b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemotron-safety-guard-8b-v3-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemotron-3-5-content-safety-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `embed-qa-4-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemoretriever-1b-vlm-embed-v1-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nv-embedqa-1b-v1-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemotron-3-5-embed-1b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemotron-3-5-embed-8b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nv-embedqa-mistral-7b-v2-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `arctic-embed-l-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nvclip-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) NVIDIA | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `hy4-flash-cent-ai` | ![Cent AI](https://img.shields.io/badge/Cent%20AI-FBBF24) Cent AI | chat | `LLM`, `Public-Data-Only` | `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite` | — | 1 048 576 | — | — | — | — |
| `qwen3-8-27b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | chat | `LLM`, `Private-Data`, `Claude-Code` | `Auto-Flash`, `Auto-Code`, `Auto-Claude-Code` | — | 262 144 | 65 536 | — | — | — |
| `qwen3-8-flash-next-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | chat | `LLM`, `Private-Data` | `Auto-Pro`, `Auto-Flash` | — | 500 000 | 65 536 | — | — | — |
| `glm-5-3-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | chat | `LLM`, `Private-Data`, `Claude-Code` | `Auto-Pro`, `Auto-Flash`, `Auto-Code`, `Auto-Claude-Code` | — | 500 000 | 65 536 | — | — | — |
| `mimo-v2-6-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | chat | `LLM`, `Private-Data` | `Auto-Pro`, `Auto-Flash` | — | 262 144 | 65 536 | — | — | — |
| `qwen3-embed-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `bge-reranker-v2-m3-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) AxForge | `rerank` | `Rerank`, `Private-Data` | — | — | — | — | — | — | — |
| `aion-3-5-aion-labs` | ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) Aion Labs | chat | `Fiction`, `Private-Data` | `Auto-Fiction` | — | 262 144 | 32 768 | — | — | — |
| `aion-3-5-mini-aion-labs` | ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) Aion Labs | chat | `Fiction`, `Private-Data` | `Auto-Fiction` | — | 262 144 | 32 768 | — | — | — |
| `aion-rp-llama-3-1-8b-aion-labs` | ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) Aion Labs | chat | `Fiction`, `Private-Data` | `Auto-Fiction` | — | 32 768 | 32 768 | — | — | — |
| `voyage-4-large-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-4-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-4-lite-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-code-4-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-finance-2-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-law-2-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-code-2-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-context-4-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-multimodal-3-5-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-multimodal-3-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-code-3-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-multilingual-2-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `rerank-3-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `rerank` | `Rerank`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `rerank-3-lite-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `rerank` | `Rerank`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `rerank-2-5-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `rerank` | `Rerank`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `rerank-2-5-lite-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `rerank` | `Rerank`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `rerank-2-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `rerank` | `Rerank`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `rerank-2-lite-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) Voyage AI | `rerank` | `Rerank`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `muse-spark-open-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Pro`, `Auto-Flash` | — | 1 048 576 | 1 048 576 | — | — | — |
| `inkling-2-small-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Pro`, `Auto-Flash` | — | 1 048 576 | 262 144 | — | — | — |
| `mimo-v2-6-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Pro`, `Auto-Flash` | — | 1 048 576 | 131 072 | — | — | — |
| `ling-3-1-flash-1019-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Pro`, `Auto-Flash` | — | 1 000 000 | 262 144 | — | — | — |
| `inkling-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 256 000 | 256 000 | — | — | — |
| `gpt-5-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Pro`, `Auto-Flash` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-4-nano-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 400 000 | 128 000 | — | — | — |
| `o3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 200 000 | 100 000 | — | — | — |
| `o4-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 200 000 | 100 000 | — | — | — |
| `qwen3-6-plus-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 000 000 | 64 000 | — | — | — |
| `qwen3-5-plus-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 000 000 | 64 000 | — | — | — |
| `qwen3-5-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 000 000 | 64 000 | — | — | — |
| `qwen3-6-35b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 65 536 | — | — | — |
| `deepseek-v3-2-thinking-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 128 000 | 8 000 | — | — | — |
| `deepseek-v3-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 163 840 | 128 000 | — | — | — |
| `kimi-k2-7-code-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 256 000 | 32 768 | — | — | — |
| `kimi-k2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 131 072 | 131 072 | — | — | — |
| `glm-4-7-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 200 000 | 120 000 | — | — | — |
| `mistral-medium-3-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 256 000 | — | — | — |
| `gemini-2-5-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 000 000 | 65 535 | — | — | — |
| `gpt-oss-120b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 131 072 | 131 072 | — | — | — |
| `gpt-oss-20b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 131 072 | 8 192 | — | — | — |
| `gemini-2-5-flash-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 65 535 | — | — | — |
| `gemma-4-26b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 131 072 | — | — | — |
| `nemotron-ultra-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 1 000 000 | 65 000 | — | — | — |
| `nemotron-super-vl-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Pro`, `Auto-Flash` | — | 1 048 576 | 1 048 576 | — | — | — |
| `nemotron-lightning-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 000 000 | 65 000 | — | — | — |
| `minimax-m3-1-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Pro`, `Auto-Flash` | — | 1 000 000 | 524 288 | — | — | — |
| `llama-4-scout-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 8 192 | — | — | — |
| `llama-3-3-70b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 8 192 | — | — | — |
| `qwen-3-14b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 40 960 | 16 384 | — | — | — |
| `qwen-3-30b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 40 960 | 16 384 | — | — | — |
| `qwen-3-32b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 128 000 | 8 192 | — | — | — |
| `qwen3-coder-30b-a3b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 8 192 | — | — | — |
| `qwen3-coder-next-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 256 000 | 256 000 | — | — | — |
| `qwen3-next-80b-a3b-instruct-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 32 768 | — | — | — |
| `qwen3-vl-instruct-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 262 144 | — | — | — |
| `qwen3-6-27b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 256 000 | 256 000 | — | — | — |
| `qwen3-7-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 991 000 | 64 000 | — | — | — |
| `qwen3-8-omni-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 000 000 | 131 072 | — | — | — |
| `nova-2-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 000 000 | 1 000 000 | — | — | — |
| `nova-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 300 000 | 8 192 | — | — | — |
| `nova-micro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 8 192 | — | — | — |
| `nova-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 300 000 | 8 192 | — | — | — |
| `seed-2-1-turbo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 262 144 | — | — | — |
| `apex-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 131 072 | — | — | — |
| `command-a-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 256 000 | 8 000 | — | — | — |
| `deepseek-r1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 8 192 | — | — | — |
| `glimpse-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 220 000 | 4 096 | — | — | — |
| `mercury-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 000 000 | 131 072 | — | — | — |
| `ling-3-0-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 256 000 | 32 000 | — | — | — |
| `ling-3-0-flash-fin-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 256 000 | 32 000 | — | — | — |
| `ling-3-0-flash-sante-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 256 000 | 32 000 | — | — | — |
| `ling-3-0-flash-vl-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 256 000 | 32 000 | — | — | — |
| `schematron-v2-small-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 128 000 | 4 096 | — | — | — |
| `schematron-v2-turbo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 128 000 | 8 192 | — | — | — |
| `interfaze-beta-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 1 000 000 | 32 000 | — | — | — |
| `lfm2-5-24b-a2b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 128 000 | 8 200 | — | — | — |
| `longcat-2-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 048 576 | 131 072 | — | — | — |
| `llama-3-1-8b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 128 000 | 8 192 | — | — | — |
| `llama-4-maverick-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 8 192 | — | — | — |
| `muse-ember-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 048 576 | 1 048 576 | — | — | — |
| `minimax-m2-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 000 000 | 8 192 | — | — | — |
| `minimax-m2-7-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 204 800 | 131 072 | — | — | — |
| `codestral-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 128 000 | 4 000 | — | — | — |
| `ministral-14b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 256 000 | — | — | — |
| `ministral-3b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 131 072 | 4 000 | — | — | — |
| `ministral-8b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 4 000 | — | — | — |
| `mistral-large-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 256 000 | — | — | — |
| `mistral-nemo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 131 072 | 131 072 | — | — | — |
| `toast-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 131 000 | 4 000 | — | — | — |
| `morph-v3-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 81 920 | 16 384 | — | — | — |
| `morph-v3-large-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 81 920 | 16 384 | — | — | — |
| `nemotron-3-super-120b-a12b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 256 000 | 32 000 | — | — | — |
| `nemotron-nano-12b-v2-vl-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 131 072 | 131 072 | — | — | — |
| `nemotron-nano-9b-v2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 131 072 | 131 072 | — | — | — |
| `gpt-4-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 047 576 | 32 768 | — | — | — |
| `gpt-4-1-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 047 576 | 32 768 | — | — | — |
| `gpt-4-1-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 047 576 | 32 768 | — | — | — |
| `gpt-4-1-mini-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 047 576 | 32 768 | — | — | — |
| `gpt-4-1-nano-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 047 576 | 32 768 | — | — | — |
| `gpt-4o-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 16 384 | — | — | — |
| `gpt-4o-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 16 384 | — | — | — |
| `gpt-4o-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 16 384 | — | — | — |
| `gpt-4o-mini-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 16 384 | — | — | — |
| `gpt-5-mini-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-nano-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-1-codex-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-1-codex-max-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-1-codex-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-1-thinking-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-1-thinking-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-2-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Pro`, `Auto-Flash` | — | 400 000 | 128 000 | — | — | — |
| `gpt-oss-safeguard-120b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 128 000 | 16 000 | — | — | — |
| `gpt-oss-safeguard-20b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 128 000 | 16 000 | — | — | — |
| `o3-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 200 000 | 100 000 | — | — | — |
| `o3-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 200 000 | 100 000 | — | — | — |
| `ultramarine-1-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 1 048 576 | 131 000 | — | — | — |
| `sonar-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 127 000 | 8 000 | — | — | — |
| `arrow-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 131 072 | 131 072 | — | — | — |
| `arrow-2-telos-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 131 072 | 131 072 | — | — | — |
| `flint-v1-0-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 262 144 | — | — | — |
| `scaledown-summarize-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 1 000 000 | 1 000 | — | — | — |
| `step-3-7-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 256 000 | 256 000 | — | — | — |
| `hy-mt2-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 8 000 | 4 000 | — | — | — |
| `hy-mt2-plus-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 8 000 | 4 000 | — | — | — |
| `hy-mt2-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | — | — | 8 000 | 4 000 | — | — | — |
| `hy3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 262 144 | — | — | — |
| `hy4-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 024 000 | 64 000 | — | — | — |
| `glm-4-5-air-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 96 000 | — | — | — |
| `glm-4-5v-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 66 000 | 16 000 | — | — | — |
| `glm-4-7-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 200 000 | 131 000 | — | — | — |
| `glm-4-7-flashx-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 200 000 | 128 000 | — | — | — |
| `glm-5v-turbo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 200 000 | 128 000 | — | — | — |
| `mistral-small-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 4 000 | — | — | — |
| `inkling-2-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 1 000 000 | — | — | — |
| `qwen3-embedding-0-6b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `qwen3-embedding-4b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `qwen3-embedding-8b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `titan-embed-text-v2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `embed-v4-0-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `embed-v5-0-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `embed-v5-0-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `gemini-embedding-001-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `text-embedding-005-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `text-multilingual-embedding-002-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `codestral-embed-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `mistral-embed-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-3-large-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-3-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-3-5-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-4-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-4-large-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-4-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-code-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-code-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-finance-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-law-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) Vercel AI Gateway | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `claude-fable-5-2-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) Anthropic | chat | `LLM`, `Private-Data` | `Auto-Paid` | défaut : high | 1 000 000 | 128 000 | — | — | — |
| `claude-opus-5-5-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) Anthropic | chat | `LLM`, `Private-Data` | `Auto-Paid` | défaut : medium | 1 000 000 | 128 000 | — | — | — |
| `claude-sonnet-5-5-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) Anthropic | chat | `LLM`, `Private-Data` | `Auto-Paid` | défaut : high | 1 000 000 | 128 000 | — | — | — |
| `claude-haiku-5-5-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) Anthropic | chat | `LLM`, `Private-Data` | `Auto-Paid` | défaut : medium | 1 000 000 | 128 000 | — | — | — |
| `omniroute-free-auto` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | — | — | — | — | — |
| `omniroute-free-code` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | `Auto-Code` | — | — | — | — | — | — |
| `omniroute-free-reasoning` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | — | — | — | — | — |
| `omniroute-free-fast` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | — | — | — | — | — |
| `omniroute-auto` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-lkgp` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-chat` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-best-chat` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-cheap` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-thrifty` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-fast` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-best-coding-fast` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-coding` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-coding-fast` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-coding-cheap` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-coding-free` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-coding-reliable` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-reasoning` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-smart` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-chaos` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-best-chaos` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-deepseek` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-gemini` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-gemma` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-glm` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-gpt` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-kimi` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-llama` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-minimax` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-qwen` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-cfp-gpt-oss-120b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | défaut : medium | 128 000 | — | — | — | — |
| `omniroute-cfp-gpt-oss-20b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | défaut : medium | 128 000 | — | — | — | — |
| `omniroute-cfp-gemma-4-26b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 256 000 | — | — | — | — |
| `omniroute-cfp-llama-3-3-70b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 24 000 | — | — | — | — |
| `omniroute-cfp-llama-4-scout` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 131 000 | — | — | — | — |
| `omniroute-cfp-qwen2-5-coder-32b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 32 768 | — | — | — | — |
| `omniroute-cfp-gemma-sea-lion-v4-27b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | 128 000 | — | — | — | — |
| `omniroute-cfp-mistral-small-3-1-24b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | — | — | — | — |
| `omniroute-cfp-granite-4-0-h-micro` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 131 000 | — | — | — | — |
| `omniroute-cfp-glm-4-7-flash` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | `Auto-Code` | — | 131 072 | — | — | — | — |
| `omniroute-ddgw-claude-haiku-4-5` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-ddgw-gpt-5-4-mini` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-ddgw-gpt-5-6-luna` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-ddgw-mistral-small-2603` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-ddgw-tinfoil-gemma4-31b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-ddgw-tinfoil-gpt-oss-120b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-526mix-animated` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-a-zovya-rpg-inpainting` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-acertainthing` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-aio-pixel-art` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-absolutereality` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-abyss-orangemix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-abyssorangemix-afterdark` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-albedobase-xl-sdxl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-albedobase-xl-3-1` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-analog-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-analog-madness` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-anima-turbo-v1-1` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-anime-pencil-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-anylora` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-anything-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-anything-diffusion-inpainting` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-anything-v3` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-anything-v5` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-app-icon-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-art-of-mtg` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-aurora` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-bb95-furry-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-bb95-furry-mix-v14` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-babes` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-bweshmix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-camelliamix-2-5d` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-cetus-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-cheese-daddys-landscape-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-comic-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-counterfeit` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-cyriousmix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-dan-mumford-style` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-deliberate` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-deliberate-3-0` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-deliberate-inpainting` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-double-exposure-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-dreamlikesamkuvshinov` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-dreamshaper-inpainting` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-dreamlike-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-dreamshaper` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-duchaiten` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-duchaiten-classic-anime` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-dungeons-and-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-dungeons-n-waifus` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-edge-of-realism` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-eimis-anime-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-elysium-anime` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-epic-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-epic-diffusion-inpainting` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-ether-real-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-expmix-line` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-experience` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-faetastic` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-fantasy-card-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-flat-2d-animerge` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-flux-1-schnell-fp8-compact` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-gta5-artwork-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-galena-redux` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-ghibli-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-ghostmix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-grapefruit-hentai` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-hrl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-healy-s-anime-blend` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-hentai-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-icbinp-i-can-t-believe-it-s-not-photography` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-inkpunk-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-jim-eidomode` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-juggernaut-xl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-krea2-turbo-fp8` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-lawlas-s-yiff-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-liberty` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-lyriel` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-moss-image-sft` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-meinamix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-midjourney-paintart` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-modernart-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-moonmix-fantasy` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-moss-image-base` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-movie-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-neurogen` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-neverending-dream` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-nova-anime-xl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-nova-flat-xl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-ppp` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-pastel-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-perfect-world` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-photon` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-pony-diffusion-xl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-pretty-2-5d` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-project-unreal-engine-5` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-rpg` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-rag-illustrious-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-real-dos-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-realbiter` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-realistic-vision` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-realistic-vision-inpainting` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-reliberate` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-rev-animated` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-sd-silicon` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-sci-fi-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-something` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-toonyou` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-urpm` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-uhmami` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-unstable-ink-dream` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-wai-ani-nsfw-ponyxl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-wai-cute-pony` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-wai-nsfw-illustrious-sdxl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-western-animation-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-woop-woop-photo` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-yiffy` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-z-image-turbo` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-zeipher-female-model` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-icomix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-icomix-inpainting` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-majicmix-realistic` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-stable-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-waifu-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) OmniRoute | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `Auto` | LiteLLM | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |

</details>

### Les scores d'Artificial Analysis et d'Epoch AI

Les chiffres sont ceux d'Artificial Analysis et d'Epoch AI : l'enregistrement et le niveau d'Artificial Analysis, et le modèle d'Epoch AI, sont ceux que dit `.github/LiteLLM_router_contracts.yaml` de l'entrée. La CI ne peut lire aucun de ces deux sites : la vérification quotidienne des modèles les lit et réécrit [`docs/catalog_scores.json`](catalog_scores.json) dans chaque pull request qu'elle ouvre. La CI tient ce fichier à sa forme (des nombres, et des entrées du modèle de configuration) et ce catalogue à ce fichier. Jours de lecture : Artificial Analysis le 2026-11-29, Epoch AI le 2026-11-29. Un tiret veut dire qu'aucune source ne donne le chiffre : l'enregistrement est introuvable ou n'est pas celui du niveau où l'entrée est appelée, le modèle n'est pas à l'indice d'Epoch AI, ou moins de deux de ses benchmarks de code ont un score pour lui.

- **Indice AA** : l'indice d'intelligence de l'enregistrement, plus haut est meilleur.
- **Premier mot AA** : le temps moyen jusqu'au premier jeton de la réponse, en secondes, que le temps de réflexion compte.
- **ECI Epoch** : l'indice de capacités du modèle, plus haut est meilleur.
- **Position de code Epoch** : la médiane, en pour cent, de la position du modèle dans les benchmarks de code où il a un score, deux au moins, où 100 est le dernier : plus petit est meilleur.

Sources : Artificial Analysis (artificialanalysis.ai) et Epoch AI, benchmark data, CC BY 4.0.

<details>
<summary>Le tableau des scores (155 entrées)</summary>

| Entrée | Enregistrement AA | Indice AA | Premier mot AA (s) | Modèle Epoch | ECI Epoch | Position de code Epoch (%) |
| --- | --- | --- | --- | --- | --- | --- |
| `gemini-4-hydrogen` | `gemini-4-hydrogen` (`high`) | 54,1 | 44,89 | `Gemini 4 Hydrogen` | 166,53 | 10,53 |
| `gemini-4-hydrogen-low` | `gemini-4-hydrogen-low` (`low`) | 26,9 | 6,66 | `Gemini 4 Hydrogen` | 166,53 | — |
| `gemini-3-8-flash` | `gemini-3-8-flash-medium` (`high`) | 30,7 | 27,42 | `Gemini 3.8 Flash` | 158,8 | 18 |
| `gemini-3-8-flash-low` | `gemini-3-8-flash-low` (`low`) | 22,5 | 6,11 | `Gemini 3.8 Flash` | 158,8 | — |
| `gemini-3-7-flash` | `gemini-3-7-flash` | — | — | `Gemini 3.7 Flash` | 158,39 | 46,16 |
| `gemini-3-6-flash` | `gemini-3-6-flash` (`high`) | — | 12,56 | `Gemini 3.6 Flash` | 155,25 | 71,75 |
| `gemini-3-5-flash-lite` | `gemini-3-5-flash-lite` (`minimal`) | 11,7 | 4,37 | `Gemini 3.5 Flash-Lite` | 145,63 | — |
| `gemini-3-1-flash-lite` | `gemini-3-1-flash-lite-preview` (`minimal`) | 6,2 | 5,42 | `Gemini 3.1 Flash-Lite` | 145,05 | — |
| `gemini-3-flash-preview` | `gemini-3-flash-reasoning` (`reasoning`) | — | 5,72 | `Gemini 3 Flash` | 152,37 | 27,7 |
| `gemma-4-31b-gemini` | `gemma-4-31b` | — | — | `Gemma 4 31B IT` | 144,2 | — |
| `gemma-4-26b-gemini` | `gemma-4-26b-a4b` | — | — | `Gemma 4 26B A4B` | 141,59 | — |
| `mistral-medium` | `mistral-medium-3-5` | 4,6 | 24,55 | `Mistral Medium 3.5` | 141,65 | — |
| `mistral-small` | `mistral-small-4` | — | — | — | — | — |
| `ministral-14b` | `ministral-3-14b` | — | 2,45 | — | — | — |
| `ministral-8b` | `ministral-3-8b` | — | 2,21 | — | — | — |
| `ministral-3b` | `ministral-3-3b` | — | 2,32 | — | — | — |
| `gpt-oss-120b-groq` | `gpt-oss-120b` (`medium`) | — | — | `gpt-oss-120b` | 140,22 | 84,27 |
| `gpt-oss-20b-groq` | `gpt-oss-20b` (`medium`) | — | — | `gpt-oss-20b` | 134,93 | 89,69 |
| `qwen3-8-27b-groq` | `qwen3-8-27b-non-reasoning` (`non-reasoning`) | 10 | 4,8 | `Qwen 3.8 27B` | 152,69 | — |
| `deepseek-v4-pro-direct` | `deepseek-v4-pro-high` (`high`) | 20,8 | 54,05 | `DeepSeek V4 Pro 0813` | 155,98 | 22,6 |
| `deepseek-flash-direct` | `deepseek-v4-1-flash-1017-high` (`high`) | 28,7 | 18,02 | `DeepSeek V4.1 Flash 1017` | 159,39 | — |
| `nemotron-ultra-free` | `nvidia-nemotron-3-ultra-550b-a55b` (`reasoning`) | 11,8 | 3,56 | `Nemotron 3 Ultra` | 147 | — |
| `nemotron-reasoning-free` | `nemotron-3-nano-omni-30b-a3b` | — | — | — | — | — |
| `nemotron-lightning-free` | `nemotron-3-5-lightning` | 5,5 | 9,88 | — | — | — |
| `nemotron-super-vl-free` | `nemotron-3-5-super-vl` | 13,6 | 8,39 | — | — | — |
| `gemma-4-31b-free` | `gemma-4-31b` | — | — | `Gemma 4 31B IT` | 144,2 | — |
| `gemma-4-26b-free` | `gemma-4-26b-a4b` | — | — | `Gemma 4 26B A4B` | 141,59 | — |
| `lfm-3-1-7b-free` | `lfm3-1-7b` | 6 | 7,93 | — | — | — |
| `gpt-oss-120b-cloudflare` | `gpt-oss-120b` (`medium`) | — | — | `gpt-oss-120b` | 140,22 | 84,27 |
| `gpt-oss-20b-cloudflare` | `gpt-oss-20b` (`medium`) | — | — | `gpt-oss-20b` | 134,93 | 89,69 |
| `gemma-4-26b-cloudflare` | `gemma-4-26b-a4b` | — | — | `Gemma 4 26B A4B` | 141,59 | — |
| `llama-3-3-70b-cloudflare` | `llama-3-3-instruct-70b` | — | 2,28 | `Llama 3.3 70B` | 126,18 | — |
| `glm-4-7-flash-cloudflare` | `glm-4-7-flash` | — | — | — | — | — |
| `llama-4-scout-17b-16e-instruct-cloudflare` | `llama-4-scout` | — | 1,11 | `Llama 4 Scout` | 127,69 | — |
| `qwen3-8-27b-cloudflare` | `qwen3-8-27b` (`xhigh`) | 20,1 | 112,76 | `Qwen 3.8 27B` | 152,69 | — |
| `glm-4-7-flash-zai` | `glm-4-7-flash` | — | — | — | — | — |
| `nemotron-ultra-kilo` | `nvidia-nemotron-3-ultra-550b-a55b` (`reasoning`) | 11,8 | 3,56 | `Nemotron 3 Ultra` | 147 | — |
| `nemotron-reasoning-kilo` | `nemotron-3-nano-omni-30b-a3b` | — | — | — | — | — |
| `nemotron-lightning-kilo` | `nemotron-3-5-lightning` | 5,5 | 9,88 | — | — | — |
| `nemotron-super-vl-kilo` | `nemotron-3-5-super-vl` | 13,6 | 8,39 | — | — | — |
| `lfm-3-1-7b-kilo` | `lfm3-1-7b` | 6 | 7,93 | — | — | — |
| `beam-kilo` | `reflection-beam` | 17,7 | 4,84 | `Beam 1.0` | 150,85 | — |
| `deepseek-v4-1-flash-ovh` | `deepseek-v4-1-flash-1017-high` | — | — | `DeepSeek V4.1 Flash 1017` | 159,39 | — |
| `gpt-oss-120b-ovh` | `gpt-oss-120b` | — | — | `gpt-oss-120b` | 140,22 | 84,27 |
| `qwen3-8-27b-ovh` | — | — | — | `Qwen 3.8 27B` | 152,69 | — |
| `nemotron3-omni-30b-ovh` | `nemotron-3-nano-omni-30b-a3b` | — | — | — | — | — |
| `gpt-oss-20b-ovh` | `gpt-oss-20b` | — | — | `gpt-oss-20b` | 134,93 | 89,69 |
| `gemma-4-26b-ovh` | `gemma-4-26b-a4b` | — | — | `Gemma 4 26B A4B` | 141,59 | — |
| `nemotron-ultra-requesty` | `nvidia-nemotron-3-ultra-550b-a55b` (`reasoning`) | 11,8 | 3,56 | `Nemotron 3 Ultra` | 147 | — |
| `nemotron-reasoning-requesty` | `nemotron-3-nano-omni-30b-a3b` (`max`) | — | — | — | — | — |
| `nemotron-lightning-requesty` | `nemotron-3-5-lightning` | 5,5 | 9,88 | — | — | — |
| `gemma-4-31b-requesty` | `gemma-4-31b` (`reasoning`) | 4,4 | 32,25 | `Gemma 4 31B IT` | 144,2 | — |
| `kimi-k3-1-pro-nvidia` | `kimi-k3-1-pro` | 46,6 | 151,24 | `Kimi K3.1 Pro` | 161,11 | — |
| `mistral-large-4-nvidia` | `mistral-large-4` (`high`) | 26,1 | 52,92 | `Mistral Large 4` | 154,6 | — |
| `nemotron-ultra-nvidia` | `nvidia-nemotron-3-ultra-550b-a55b` | 11,8 | 3,56 | `Nemotron 3 Ultra` | 147 | — |
| `nemotron-reasoning-nvidia` | `nemotron-3-nano-omni-30b-a3b` | — | — | — | — | — |
| `nemotron-lightning-nvidia` | `nemotron-3-5-lightning` | 5,5 | 9,88 | — | — | — |
| `nemotron-super-vl-nvidia` | `nemotron-3-5-super-vl` | 13,6 | 8,39 | — | — | — |
| `glm-5-3-flash-nvidia` | `glm-5-3-flash` (`max`) | 27,7 | 91,12 | `GLM-5.3-Flash` | 153,76 | 68,36 |
| `minimax-m3-1-flash-nvidia` | `minimax-m3-1-flash` | 29,1 | 49,46 | — | — | — |
| `step-5-preview-nvidia` | `step-5` | 28,5 | 55,55 | — | — | — |
| `gemma-3-12b-nvidia` | `gemma-3-12b` | — | 2,02 | — | — | — |
| `gemma-3-4b-nvidia` | `gemma-3-4b` | — | 1,43 | — | — | — |
| `qwen3-8-27b-axforge` | `qwen3-8-27b` | — | — | `Qwen 3.8 27B` | — | — |
| `qwen3-8-flash-next-axforge` | `qwen3-8-flash-next` | — | — | — | — | — |
| `glm-5-3-flash-axforge` | `glm-5-3-flash` | — | — | `GLM-5.3-Flash` | — | — |
| `mimo-v2-6-flash-axforge` | `mimo-v2-6-flash` | — | — | — | — | — |
| `muse-spark-open-vercel` | `muse-spark-open` | 24,9 | 8,51 | `Muse Spark Open` | 155,47 | — |
| `inkling-2-small-vercel` | `inkling-2-small` | 30,7 | 44,87 | — | — | — |
| `mimo-v2-6-flash-vercel` | `mimo-v2-6-flash` | 26,8 | 31,19 | — | — | — |
| `ling-3-1-flash-1019-vercel` | `ling-3-1-flash` | 29,7 | — | — | — | — |
| `inkling-vercel` | `inkling` | — | — | `Inkling` | 148,44 | — |
| `gpt-5-2-vercel` | `gpt-5-2` | — | — | `GPT-5.2` | 154,52 | 32,43 |
| `gpt-5-mini-vercel` | `gpt-5-mini` | — | — | `GPT-5 mini` | 146,06 | 66,1 |
| `gpt-5-4-nano-vercel` | `gpt-5-4-nano` | — | — | `GPT-5.4 Nano` | 146,38 | — |
| `o3-vercel` | `o3` | — | 4,64 | `o3` | 147,06 | 69,11 |
| `o4-mini-vercel` | `o4-mini` | — | 23,42 | `o4-mini` | 145,28 | — |
| `qwen3-6-plus-vercel` | `qwen3-6-plus` | — | 46,78 | `Qwen 3.6 Plus` | 148,88 | 81,6 |
| `qwen3-5-plus-vercel` | — | — | — | `Qwen 3.5 Plus (hosted 397B-A17B)` | 147,29 | — |
| `qwen3-5-flash-vercel` | — | — | — | `Qwen 3.5 Flash (hosted 35B-A3B)` | 143,88 | — |
| `qwen3-6-35b-vercel` | — | — | — | `Qwen 3.6 35B-A3B` | 144,08 | — |
| `deepseek-v3-2-thinking-vercel` | `deepseek-v3-2-reasoning` | — | — | `DeepSeek-V3.2` | 146,24 | — |
| `deepseek-v3-1-vercel` | `deepseek-v3-1-reasoning` | — | — | `DeepSeek-V3.1` | 140,88 | — |
| `kimi-k2-7-code-vercel` | `kimi-k2-7-code` | — | 27,74 | `Kimi K2.7 Code` | 151,13 | 73,98 |
| `kimi-k2-vercel` | `kimi-k2` | — | 1,92 | `Kimi K2 (Jul 2025)` | 141,23 | — |
| `glm-4-7-vercel` | `glm-4-7` | — | — | `GLM-4.7` | 143,37 | 77,48 |
| `mistral-medium-3-5-vercel` | `mistral-medium-3-5` | 4,6 | 24,55 | `Mistral Medium 3.5` | 141,65 | — |
| `gemini-2-5-flash-vercel` | `gemini-2-5-flash-reasoning` | — | — | `Gemini 2.5 Flash (Jun 2025)` | 140,79 | 83,1 |
| `gpt-oss-120b-vercel` | `gpt-oss-120b` | — | — | `gpt-oss-120b` | 140,22 | 84,27 |
| `gpt-oss-20b-vercel` | `gpt-oss-20b` | — | — | `gpt-oss-20b` | 134,93 | 89,69 |
| `gemini-2-5-flash-lite-vercel` | `gemini-2-5-flash-lite` | — | — | `Gemini 2.5 Flash-Lite (Jun 2025)` | 133,02 | — |
| `gemma-4-26b-vercel` | `gemma-4-26b-a4b` | — | — | `Gemma 4 26B A4B` | 141,59 | — |
| `nemotron-ultra-vercel` | `nvidia-nemotron-3-ultra-550b-a55b` | 11,8 | 3,56 | `Nemotron 3 Ultra` | 147 | — |
| `nemotron-super-vl-vercel` | `nemotron-3-5-super-vl` | 13,6 | 8,39 | — | — | — |
| `nemotron-lightning-vercel` | `nemotron-3-5-lightning` | 5,5 | 9,88 | — | — | — |
| `minimax-m3-1-flash-vercel` | `minimax-m3-1-flash` | 29,1 | 49,46 | — | — | — |
| `llama-4-scout-vercel` | `llama-4-scout` | — | 1,11 | `Llama 4 Scout` | 127,69 | — |
| `llama-3-3-70b-vercel` | `llama-3-3-instruct-70b` | — | 2,28 | `Llama 3.3 70B` | 126,18 | — |
| `qwen-3-14b-vercel` | — | — | — | `Qwen3-14B` | 136,09 | — |
| `qwen-3-30b-vercel` | — | — | — | `Qwen3-30B-A3B` | 134,18 | — |
| `qwen-3-32b-vercel` | — | — | — | `Qwen3-32B` | 136,87 | — |
| `qwen3-coder-next-vercel` | `qwen3-coder-next` | — | 1,36 | — | — | — |
| `qwen3-next-80b-a3b-instruct-vercel` | `qwen3-next-80b-a3b-instruct` | — | 1,09 | — | — | — |
| `qwen3-6-27b-vercel` | `qwen3-6-27b` | — | — | `Qwen3.6 27B` | 146,75 | — |
| `nova-lite-vercel` | `nova-lite` | — | 1,65 | — | — | — |
| `nova-micro-vercel` | `nova-micro` | — | 1,3 | — | — | — |
| `nova-pro-vercel` | `nova-pro` | — | 2,7 | — | — | — |
| `command-a-vercel` | `command-a` | — | 4,68 | — | — | — |
| `deepseek-r1-vercel` | `deepseek-r1-0120` | — | 10,7 | `DeepSeek-R1` | 138,56 | — |
| `ling-3-0-flash-vercel` | `ling-3-0-flash` | — | 7,96 | — | — | — |
| `ling-3-0-flash-fin-vercel` | `ling-3-0-flash-fin` | — | — | — | — | — |
| `ling-3-0-flash-vl-vercel` | `ling-3-0-flash-vl` | — | — | — | — | — |
| `llama-3-1-8b-vercel` | — | — | — | `Llama 3.1-8B` | 110,95 | — |
| `llama-4-maverick-vercel` | `llama-4-maverick` | — | 1,32 | `Llama 4 Maverick` | 132,19 | — |
| `muse-ember-vercel` | `muse-ember` | — | — | — | — | — |
| `minimax-m2-5-vercel` | `minimax-m2-5` | — | 11,43 | — | — | — |
| `minimax-m2-7-vercel` | `minimax-m2-7` | — | 13,79 | — | — | — |
| `mistral-large-3-vercel` | `mistral-large-3` | — | 2,52 | — | — | — |
| `mistral-nemo-vercel` | — | — | — | `Mistral NeMo` | 113,85 | — |
| `gpt-4-1-vercel` | `gpt-4-1` | — | 1,72 | `GPT-4.1` | 136,08 | — |
| `gpt-4-1-fast-vercel` | `gpt-4-1` | — | 1,72 | `GPT-4.1` | 136,08 | — |
| `gpt-4-1-mini-vercel` | `gpt-4-1-mini` | — | 1,93 | `GPT-4.1 mini` | 134,21 | — |
| `gpt-4-1-mini-fast-vercel` | `gpt-4-1-mini` | — | 1,93 | `GPT-4.1 mini` | 134,21 | — |
| `gpt-4-1-nano-vercel` | `gpt-4-1-nano` | — | 0,94 | `GPT-4.1 nano` | 126,76 | — |
| `gpt-4o-vercel` | `gpt-4o` | — | 1,82 | — | — | — |
| `gpt-4o-fast-vercel` | `gpt-4o` | — | 1,82 | — | — | — |
| `gpt-4o-mini-vercel` | `gpt-4o-mini` | — | 2,45 | `GPT-4o mini` | 123,79 | — |
| `gpt-4o-mini-fast-vercel` | `gpt-4o-mini` | — | 2,45 | `GPT-4o mini` | 123,79 | — |
| `gpt-5-mini-fast-vercel` | `gpt-5-mini` | — | — | `GPT-5 mini` | 146,06 | — |
| `gpt-5-nano-vercel` | `gpt-5-nano` | — | — | `GPT-5 nano` | 139,1 | — |
| `gpt-5-1-codex-vercel` | `gpt-5-1-codex` | — | 12,91 | — | — | — |
| `gpt-5-1-codex-mini-vercel` | `gpt-5-1-codex-mini` | — | 14,62 | — | — | — |
| `gpt-5-1-thinking-vercel` | — | — | — | `GPT-5.1` | 150,96 | — |
| `gpt-5-1-thinking-fast-vercel` | — | — | — | `GPT-5.1` | 150,96 | — |
| `gpt-5-2-fast-vercel` | `gpt-5-2` | — | — | `GPT-5.2` | 154,52 | — |
| `o3-fast-vercel` | `o3` | — | 4,64 | `o3` | 147,06 | — |
| `o3-pro-vercel` | `o3-pro` | — | — | `o3-pro` | 147,46 | — |
| `sonar-vercel` | `sonar` | — | — | — | — | — |
| `step-3-7-flash-vercel` | `step-3-7-flash` | — | 15,99 | — | — | — |
| `hy3-vercel` | `hy3` | — | 46 | — | — | — |
| `glm-4-5-air-vercel` | `glm-4-5-air` | — | 18,59 | — | — | — |
| `glm-4-5v-vercel` | `glm-4-5v` | — | — | — | — | — |
| `glm-4-7-flash-vercel` | `glm-4-7-flash` | — | — | — | — | — |
| `glm-5v-turbo-vercel` | `glm-5v-turbo` | — | — | — | — | — |
| `mistral-small-vercel` | `mistral-small-4` | — | — | — | — | — |
| `claude-fable-5-2-anthropic` | `claude-fable-5-2-high` (`high`) | 61,9 | 25,49 | `Claude Fable 5.2` | 173,16 | 7,08 |
| `claude-opus-5-5-anthropic` | `claude-opus-5-5-medium` (`medium`) | 48,3 | 14,03 | `Claude Opus 5.5` | 168,51 | 11,6 |
| `claude-sonnet-5-5-anthropic` | `claude-sonnet-5-5-high` (`high`) | 41,5 | 11,73 | `Claude Sonnet 5.5` | 166,43 | 23,13 |
| `claude-haiku-5-5-anthropic` | `claude-haiku-5-5-medium` (`medium`) | 24,6 | 9,74 | `Claude Haiku 5.5` | 160,19 | 32,17 |
| `omniroute-cfp-gpt-oss-120b` | `gpt-oss-120b` (`medium`) | — | — | `gpt-oss-120b` | — | — |
| `omniroute-cfp-gpt-oss-20b` | `gpt-oss-20b` (`medium`) | — | — | `gpt-oss-20b` | — | — |
| `omniroute-cfp-gemma-4-26b` | `gemma-4-26b-a4b` | — | — | `Gemma 4 26B A4B` | — | — |
| `omniroute-cfp-llama-3-3-70b` | `llama-3-3-instruct-70b` | — | — | `Llama 3.3 70B` | — | — |
| `omniroute-cfp-llama-4-scout` | `llama-4-scout` | — | — | `Llama 4 Scout` | — | — |
| `omniroute-cfp-glm-4-7-flash` | `glm-4-7-flash` | — | — | — | — | — |

</details>

[↑ Retour en haut](#catalogue-de-la-passerelle-litellm)
