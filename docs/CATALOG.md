<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

# Catalogue de la passerelle LiteLLM

[README](../README.md) · [Services](SERVICES.md) · [Variables](VARIABLES.md) · [Passerelle](GATEWAY.md) · [Routage](ROUTING.md) · [Fournisseurs](PROVIDERS.md) · **Catalogue** · [Veille](DRIFT.md) · [LibreChat](LIBRECHAT.md) · [Open WebUI](OPEN_WEBUI.md) · [Claude Code](CLAUDE_CODE.md) · [Exploitation](OPERATIONS.md)

> [!NOTE]
> Ce fichier est généré par `python3 .github/scripts/generate_catalog.py` à partir du modèle de configuration de LiteLLM (`templates/LiteLLM_config.yaml.j2`), des contrats des routeurs (`.github/LiteLLM_router_contracts.yaml`), des scores lus en ligne (`docs/catalog_scores.json`), des quotas gratuits des fournisseurs (`.github/LiteLLM_free_quotas.yaml`) et de son historique (`docs/catalog_history.json`). Ne le modifiez pas à la main : la CI refuse un fichier qui n'est pas ce que ces sources produisent, et un changement de l'une d'elles le régénère dans le même commit.

Ce catalogue dit tout ce que la passerelle sert : les groupes d'accès, les routeurs et leurs membres, les fournisseurs, et chaque modèle, avec ses limites et ses scores. Il décrit la configuration rendue avec la clé de tous les fournisseurs donnée. Sous chaque tableau, « Évolution » déplie ses mesures jour par jour depuis le premier point, lues dans `docs/catalog_history.json` : un point par jour où une mesure a changé, que le générateur ajoute quand une source change, et chaque jour sans point garde la valeur du précédent.

L'[échelle des modèles](https://dragnix-tigerblue77.github.io/AI-Docker-stack-Ansible-deployment/ladder.html) place chaque entrée de conversation de la passerelle, gratuite à gauche et payante à droite, à côté des modèles payants de Google, d'OpenAI et d'Anthropic qu'elle ne sert pas, sur la règle de l'indice d'intelligence, avec les seuils des routeurs.

## Sommaire

- [Capacité gratuite](#capacité-gratuite)
- [Les groupes d'accès et les types de LiteLLM](#les-groupes-daccès-et-les-types-de-litellm)
- [Les routeurs](#les-routeurs)
  - [`Auto`](#auto)
  - [`Auto-Pro`](#auto-pro)
  - [`Auto-Flash`](#auto-flash)
  - [`Auto-Flash-Lite`](#auto-flash-lite)
  - [`Auto-Code`](#auto-code)
  - [`Auto-Code-Agent`](#auto-code-agent)
  - [`Auto-STT`](#auto-stt)
  - [`Auto-TTS`](#auto-tts)
  - [`Auto-Decision`](#auto-decision)
  - [`Auto-Extraction`](#auto-extraction)
  - [`Auto-Fiction`](#auto-fiction)
  - [`Auto-Paid`](#auto-paid)
  - [`Auto-Rerank`](#auto-rerank)
  - [`Auto-Image`](#auto-image)
  - [`Auto-Image-Edit`](#auto-image-edit)
  - [`Auto-Pro-private`](#auto-pro-private)
  - [`Auto-Flash-private`](#auto-flash-private)
  - [`Auto-Flash-Lite-private`](#auto-flash-lite-private)
  - [`Auto-Code-private`](#auto-code-private)
- [Niveaux fixés sans délai mesuré](#niveaux-fixés-sans-délai-mesuré)
- [Les fournisseurs](#les-fournisseurs)
- [Les modèles](#les-modèles)
  - [Les scores d'Artificial Analysis, d'Epoch AI et de LMArena](#les-scores-dartificial-analysis-depoch-ai-et-de-lmarena)

## Capacité gratuite

Ce que la pile offre gratuitement, tel que les pages des fournisseurs le disent, avec le jour de leur lecture. Au 13/12/2026, la pile donne accès jusqu'à 765 660 requêtes par jour (dont 703 000 garanties ; 22 969 800 par mois, dont 21 090 000 garanties) et 4 461 723 866 jetons par jour (dont 3 105 609 946 garantis) ; à part : sans limite annoncée : OmniRoute ; chiffre inconnu : Vercel AI Gateway, Z AI, Voyage AI, Typhoon ; par mois : 3 000 000 jetons par mois de AxForge, 5 $ de crédit par mois de Moondream.

La pile donne accès jusqu'à ces totaux, et chaque chiffre dit s'il est garanti ou variable. **Garanti** veut dire connu avec une bonne certitude, sauf changement du fournisseur : ce n'est pas un engagement de sa part. C'est toute limite que le fournisseur énonce pour notre compte, sur une page publique ou sur celle du compte, y compris un débit par minute ou par heure ramené à 24 h (la capacité est là, seul son usage suppose que la pile tourne sans arrêt), une limite par adresse IP (la pile n'en a qu'une) et une offre temporaire, dont les chiffres d'aujourd'hui sont repris et mis à jour plus tard. **Variable** ne vaut que dans trois cas : un fournisseur qui dit lui-même que sa limite change selon le modèle ou la charge, la part d'un débit de jetons que les requêtes du même modèle empêchent d'atteindre (seules les requêtes par jour × la fenêtre de contexte du modèle sont garanties), et un chiffre dont sa propre source dit qu'il peut ne pas être le nôtre. La raison de chacun est dans la colonne « Garanti ou variable, pourquoi ».

Les totaux sont calculés comme si la pile tournait 24 h sur 24 : une limite par minute vaut 1 440 minutes, une limite par heure 24 heures, et là où un modèle en a plusieurs c'est la plus petite qui tient. Un compteur de compte ou d'adresse IP compte une fois, un compteur de modèle pour chaque modèle que le modèle de configuration route. Un quota mensuel est donné tel quel, à part. Les « neurons » de Cloudflare sont dits en jetons au prix d'entrée du modèle routé le plus cher qui en a un, donc au plus bas. Une limite que nulle page ne donne reste inconnue et n'est pas comptée. Le graphique montre le maximum de chaque fournisseur, garanti et variable ensemble. Les chiffres viennent de `.github/LiteLLM_free_quotas.yaml`, que `python3 .github/scripts/generate_catalog.py` additionne ; ils se changent là, avec le jour de la page lue.

| Mesure | Par jour | Par semaine (× 7) | Par mois (× 30) |
| --- | --- | --- | --- |
| Requêtes, jusqu'à | 765 660 | 5 359 620 | 22 969 800 |
| dont requêtes garanties | 703 000 | 4 921 000 | 21 090 000 |
| Jetons, jusqu'à | 4 461 723 866 | 31 232 067 062 | 133 851 715 980 |
| dont jetons garantis | 3 105 609 946 | 21 739 269 622 | 93 168 298 380 |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Requêtes gratuites par jour"
    x-axis "du 29/11/2026 au 30/12/2026, un point par jour" 1 --> 32
    y-axis "requêtes par jour" 0 --> 900000
    line [208775, 238575, 238575, 238575, 241455, 241455, 241455, 242475, 242475, 242475, 242475, 242475, 242475, 755360, 765660, 765660, 765660, 765660, 765660, 765660, 765660, 765660, 765660, 765660, 765660, 765660, 765660, 765660, 765660, 765660, 765660, 765660]
    line [143975, 143975, 143975, 143975, 146855, 146855, 146855, 184875, 184875, 184875, 184875, 184875, 184875, 692700, 703000, 703000, 703000, 703000, 703000, 703000, 703000, 703000, 703000, 703000, 703000, 703000, 703000, 703000, 703000, 703000, 703000, 703000]
```

La courbe bleue est le maximum, l'orange sa part garantie.

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Jetons gratuits par jour, en millions"
    x-axis "du 29/11/2026 au 30/12/2026, un point par jour" 1 --> 32
    y-axis "millions de jetons par jour" 500 --> 5000
    line [2293.27, 2294.47, 2294.47, 2294.47, 2294.47, 2294.47, 2294.47, 2366.47, 2366.47, 2366.47, 2366.47, 2366.47, 2366.47, 2366.52, 4461.72, 4461.72, 4461.72, 4461.72, 4461.72, 4461.72, 4461.72, 4461.72, 4461.72, 4461.72, 4461.72, 4461.72, 4461.72, 4461.72, 4461.72, 4461.72, 4461.72, 4461.72]
    line [936.55, 936.55, 936.55, 936.55, 936.55, 936.55, 936.55, 1010.36, 1010.36, 1010.36, 1010.36, 1010.36, 1010.36, 1010.41, 3105.61, 3105.61, 3105.61, 3105.61, 3105.61, 3105.61, 3105.61, 3105.61, 3105.61, 3105.61, 3105.61, 3105.61, 3105.61, 3105.61, 3105.61, 3105.61, 3105.61, 3105.61]
```

La courbe bleue est le maximum, l'orange sa part garantie.

</details>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6"}}, "xyChart": {"chartOrientation": "horizontal", "width": 1000}}}%%
xychart-beta
    title "Requêtes gratuites par jour et par fournisseur, au maximum"
    x-axis ["Typhoon", "OVHcloud AI Endpoints", "NVIDIA", "Google Gemini", "Groq", "Aion Labs", "SEA-LION", "MegaNova", "Kilo Gateway", "Requesty", "BazaarLink", "OpenRouter", "Inpherio"]
    y-axis "requêtes par jour" 0 --> 500000
    bar [489600, 89280, 57600, 42245, 37000, 21600, 14400, 8800, 4800, 200, 60, 50, 25]
```

| Fournisseur | Compteur | Requêtes par jour garanties | Requêtes par jour variables | Jetons par jour garantis | Jetons par jour variables | Garanti ou variable, pourquoi | Calcul | À part, non additionné | Lu le | Page |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | modèle | 42 245 | 0 | 3 103 566 080 | 1 356 113 920 | requêtes : quota par jour que le fournisseur énonce ; jetons : débit par minute que le fournisseur énonce, ramené à 24 h ; jetons : débit de jetons ramené à 24 h : garanti jusqu'aux requêtes par jour × la fenêtre de contexte du modèle, variable au-delà | 34 modèles routés, dont 9 sans chiffre | figures de la page des limites d'AI Studio du projet, qui n'est pas publique : la page publique lue le 2026-11-29 n'en donne aucune par modèle ; les modèles de l'API Live n'y ont qu'un débit de jetons, leurs requêtes étant « illimitées » ; sans chiffre : gemini-3.1-flash-live-preview (la page ne nomme qu'un « 3 Flash Live »), gemini-robotics-er-2-streaming-preview (la page ne nomme que « Robotics ER 2 Preview », aux limites d'un modèle sans session), gemini-3.7-flash et les deux alias « latest », absents de la page | 13/12/2026 | [registre](ROUTING.md#les-limites-gratuites-des-fournisseurs) |
| ![Groq](https://img.shields.io/badge/Groq-F43E01) | modèle | 37 000 | 0 | 1 807 200 | 0 | requêtes et jetons : quota par jour que le fournisseur énonce | 10 modèles routés | tableau « Free Plan Limits » de la page ; les secondes d'audio des modèles de voix ne sont pas des requêtes ni des jetons | 13/12/2026 | [console.groq.com](https://console.groq.com/docs/rate-limits) |
| ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | compte | — | — | 166 666 | 0 | jetons : quota par jour que le fournisseur énonce | 10 000 « neurons » au prix d'entrée de `@cf/qwen/qwen2.5-coder-32b-instruct`, le plus cher des 13 modèles routés qui en ont un (60 000 par million de jetons) | 10 000 « neurons » par jour ; 300 requêtes par minute pour le texte, non comptées : les neurons plafonnent bien avant ; un modèle routé sans prix à la page n'entre pas dans la conversion | 13/12/2026 | [developers.cloudflare.com](https://developers.cloudflare.com/workers-ai/platform/pricing/) |
| ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | compte | 50 | 0 | — | — | requêtes : quota par jour que le fournisseur énonce |  | 1 000 par jour une fois 10 crédits achetés, ce que le compte n'a pas fait | 13/12/2026 | [openrouter.ai](https://openrouter.ai/docs/api_reference/limits) |
| ![Requesty](https://img.shields.io/badge/Requesty-1677FF) | compte | 200 | 0 | — | — | requêtes : quota par jour que le fournisseur énonce |  | par organisation neuve, tous les modèles gratuits ensemble ; 1 000 par jour et 60 par minute pour une organisation qui paie | 13/12/2026 | [docs.requesty.ai](https://docs.requesty.ai/features/free-models) |
| ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) | compte | 21 600 | 0 | 20 000 | 0 | requêtes : débit par minute que le fournisseur énonce, ramené à 24 h ; jetons : quota par jour que le fournisseur énonce |  | la page ne dit pas si c'est par compte ou par modèle : le registre lit un compteur de compte (conditions du 2026-11-23) | 13/12/2026 | [www.aionlabs.ai](https://www.aionlabs.ai/docs/rate-limits/) |
| ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | compte | 0 | 57 600 | — | — | requêtes : NVIDIA dit que sa limite varie selon le modèle et la charge ; 40 par minute est le chiffre de la page du compte |  | 40 est le chiffre de la page du compte ; NVIDIA dit que la limite varie par modèle et ne la publie pas, aucune page publique ne la donne | 22/11/2026 | [registre](PROVIDERS.md#nvidia--un-service-dessai-des-limites-inconnues-et-une-place-dans-chaque-cascade) |
| ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | adresse IP | 4 800 | 0 | — | — | requêtes : débit par heure que le fournisseur énonce, ramené à 24 h |  | tous les modèles gratuits ensemble, par adresse IP | 13/12/2026 | [kilo.ai](https://kilo.ai/docs/gateway/authentication) |
| ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | modèle | 89 280 | 0 | — | — | requêtes : débit par minute que le fournisseur énonce, ramené à 24 h | 31 modèles routés | par adresse IP et par modèle, sans clé ; 400 par minute, par projet et par modèle, avec une clé, mais un moyen de paiement est alors exigé | 13/12/2026 | [docs.ovhcloud.com](https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-getting-started) |
| ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | compte | — | — | — | — | — |  | limite inconnue ; crédit mensuel gratuit commun, dont ni la page des tarifs ni celle des limites ne donne le montant ; limites par modèle non chiffrées | 13/12/2026 | [vercel.com](https://vercel.com/docs/ai-gateway/pricing) |
| ![Z AI](https://img.shields.io/badge/Z%20AI-808080) | compte | — | — | — | — | — |  | limite inconnue ; trois modèles gratuits, aucune limite écrite sur la page | 13/12/2026 | [docs.z.ai](https://docs.z.ai/guides/overview/pricing) |
| ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) | modèle | — | — | — | — | — | 11 modèles routés | limite inconnue ; un quota gratuit unique par modèle, sans renouvellement écrit : 200 millions de jetons pour voyage-4-large, voyage-4, voyage-4-lite, voyage-context-4 et voyage-code-4, 50 millions pour voyage-finance-2 et voyage-law-2 ; la page ne le donne pas par période, donc aucun chiffre n'est compté | 13/12/2026 | [docs.voyageai.com](https://docs.voyageai.com/docs/pricing) |
| ![AxForge](https://img.shields.io/badge/AxForge-808080) | compte | — | — | — | — | — |  | 3 000 000 jetons par mois ; 3 millions de jetons tous les 30 jours pour le compte, après une vérification de carte sans débit ; un appel à la fois sur un compte gratuit, servi après les clients payants ; les conditions du 2026-11-21 le disent « a launch offer », et la page des tarifs parle de prix d'ouverture, sans échéance fixée, qui peuvent changer dans les deux sens | 13/12/2026 | [axforge.ai](https://axforge.ai/pricing/) |
| ![Synap](https://img.shields.io/badge/Synap-050608) | compte | — | — | 50 000 | 0 | jetons : quota par jour que le fournisseur énonce |  | un seul modèle gratuit, Qwen3 Coder 30B : 100 000 jetons et 50 requêtes par jour les 7 premiers jours d'un compte, puis 50 000 jetons et 10 requêtes par jour (le chiffre compté est celui d'après les 7 jours) ; une allocation par compte Google ou adresse électronique et par adresse IP, et un plafond quotidien commun à tous les comptes gratuits ; sans carte, sans date de fin écrite, la page d'accueil disant le palier « not unlimited » | 12/12/2026 | [synap402.com](https://synap402.com/free.html) |
| ![BazaarLink](https://img.shields.io/badge/BazaarLink-000000) | compte | 0 | 60 | — | — | requêtes : la page compte 60 unités pondérées par jour, et dit qu'une entrée plus longue en consomme davantage ; elle n'en donne pas le poids, donc 60 requêtes est un plafond et non un chiffre sûr |  | 10 requêtes par minute et 60 unités pondérées par jour pour un compte sans crédit (20 et 120 avec un crédit, ce que le compte n'a pas), un compteur commun à tous les modèles gratuits, 2 requêtes gratuites à la fois par compte, un garde-fou par adresse IP et un plafond de 20 requêtes par minute pour tout le site, remis à zéro à 00:00 UTC ; sans carte et sans date de fin écrite, la page disant la liste des modèles gratuits changeante | 12/12/2026 | [bazaarlink.ai](https://bazaarlink.ai/free) |
| ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | modèle | 3 800 | 5 000 | — | — | requêtes : quota par jour que le fournisseur énonce ; requêtes : la page du quota gratuit donne 5 000 par jour au deuxième palier sans en dire l'unité, et la page du deuxième palier 300 requêtes par jour : les deux pages se contredisent | 12 modèles routés | quotas du deuxième palier, qu'un dépôt unique de 1 $ ouvre (le premier palier donne 50 par jour à la plupart des modèles et rien à Manta Pro, GLM-4.7-Flash et Faster-Whisper), remis à zéro à 00:00 UTC ; la page ne dit pas l'unité, les pages des paliers parlent de requêtes par jour ; la page du quota gratuit donne 5 000 à Faster-Whisper et la page du deuxième palier 300 requêtes par jour, d'où le chiffre variable | 12/12/2026 | [docs.meganova.ai](https://docs.meganova.ai/free-model-quota) |
| ![Typhoon](https://img.shields.io/badge/Typhoon-726BDF) | modèle | 489 600 | 0 | — | — | requêtes : débit par minute que le fournisseur énonce, ramené à 24 h | 5 modèles routés | limite inconnue ; la page des limites donne à chaque modèle des requêtes par seconde et par minute, et aucun plafond de jetons ni de jour ; la FAQ dit l'API « free to use » sans date de fin ; chat : 5 par seconde et 200 par minute, OCR : 2 par seconde et 20 par minute, reconnaissance vocale : 100 par minute, sans limite par seconde ; l'id typhoon-ocr-v1.5 est dans le catalogue et pas sur la page des limites, d'où son absence de chiffre | 12/12/2026 | [docs.opentyphoon.ai](https://docs.opentyphoon.ai/en/rate-limits/) |
| ![Moondream](https://img.shields.io/badge/Moondream-000000) | compte | — | — | — | — | — |  | 5 $ de crédit par mois ; crédit d'usage de 5 $ par mois et par espace de travail du plan gratuit, dépensé aux prix du catalogue (aucun modèle n'est à 0) ; la page des tarifs ne dit pas si le crédit se reporte ; 2 requêtes par seconde et par modèle, 10 une fois un solde de 10 $ acquis (page des limites) | 12/12/2026 | [moondream.ai](https://moondream.ai/pricing) |
| ![SEA-LION](https://img.shields.io/badge/SEA--LION-00004A) | compte | 14 400 | 0 | — | — | requêtes : débit par minute que le fournisseur énonce, ramené à 24 h |  | palier d'essai « for proof-of-concept (POC) development », 10 requêtes par minute et par utilisateur, que la FAQ dit ne pas pouvoir relever ; une seule clé d'essai par utilisateur, donc un seul compteur pour tous les modèles du compte ; aucun plafond de jetons ni de jour écrit ; la FAQ cite une clé « expired » sans en dire la durée de vie | 12/12/2026 | [docs.sea-lion.ai](https://docs.sea-lion.ai/overview/readme/faq.md) |
| ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | compte | 25 | 0 | — | — | requêtes : quota par jour que le fournisseur énonce |  | un compteur pour tout le compte, tous les modèles gratuits confondus : 25 appels par jour au total selon la page des modèles gratuits et sa FAQ (un billet de blog du même site en annonce 100, et le plus bas est suivi), et par modèle 10 appels par heure (20 pour un modèle de vecteurs, 5 pour la transcription), une seule requête gratuite à la fois, un classifieur de sécurité sur chaque requête dont plusieurs blocages dans la journée suspendent l'usage gratuit 24 heures, et aucun crédit sur le compte, le dépassement étant sinon facturé ; les modèles « Free with credit » (credit_only), gratuits seulement pour un compte qui a du crédit, ne sont donc pas routés | 12/12/2026 | [inpherio.co.uk](https://inpherio.co.uk/free-models) |
| ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | compte | — | — | — | — | — |  | aucune limite annoncée ; agrégateur local sans quota à lui | 21/11/2026 | [registre](PROVIDERS.md#les-fournisseurs-gratuits-examinés-ceux-retenus-et-ceux-écartés) |

Payants, sans palier gratuit : ![Mistral](https://img.shields.io/badge/Mistral-FA500F), ![DeepSeek](https://img.shields.io/badge/DeepSeek-4D6BFE), ![Cent AI](https://img.shields.io/badge/Cent%20AI-FBBF24), ![Anthropic](https://img.shields.io/badge/Anthropic-D97757).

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
| `Image-Edit` | `image_edit` | Édition d'images (`/images/edits`) | — |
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
| `Private-Data` | `Images` |
| `Private-Data` | `LLM` |
| `Private-Data` | `Rerank` |
| `Private-Data` | `STT` |
| `Private-Data` | `TTS` |
| `Code-Agent` | `LLM` |
| `Public-Data-Only` | `Decisions` |
| `Public-Data-Only` | `Embeddings` |
| `Public-Data-Only` | `Image-Edit` |
| `Public-Data-Only` | `Images` |
| `Public-Data-Only` | `LLM` |
| `Public-Data-Only` | `Moderation` |
| `Public-Data-Only` | `Rerank` |
| `Public-Data-Only` | `STT` |
| `Public-Data-Only` | `TTS` |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Lignes des deux tableaux des groupes"
    x-axis "du 13/09/2026 au 30/12/2026, un point par jour" 1 --> 109
    y-axis "groupes" 10 --> 35
    line [13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 25, 25, 25, 25, 25, 29, 29, 29, 29, 31, 31, 31, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32]
```

</details>

[↑ Retour en haut](#catalogue-de-la-passerelle-litellm)

## Les routeurs

Un routeur est un nom que le client écrit et derrière lequel LiteLLM essaie les membres de sa cascade dans l'ordre, en passant au suivant quand un membre échoue. Les cascades ci-dessous sont celles du modèle rendu avec la clé de tous les fournisseurs : sans la clé d'un fournisseur, ses entrées disparaissent et l'ordre des autres ne change pas. Le rôle d'un routeur est la première phrase du commentaire qui ouvre sa cascade dans le modèle, en anglais comme lui ; le reste vient des contrats des routeurs. Les membres d'une cascade sont dans l'ordre de ses lignes, le premier d'abord. Le premier est la tête, que l'alias du routeur appelle : le modèle la retire de la cascade qu'il rend, parce que LiteLLM rappelle une seconde fois une tête qui a échoué quand sa cascade la tient aussi, un contournement à retirer quand LiteLLM sera corrigé. La colonne du chiffre qui classe un routeur (son indice d'intelligence, sa position de code, son taux d'erreur ou sa note Elo) est celle de `docs/ROUTING.md`, calculée de la même façon : « estimé » dit un chiffre converti à l'échelle de la première source depuis la suivante, Epoch AI ou LMArena (LMArena, jeu de données lmarena-ai/leaderboard-dataset, CC BY 4.0), et un tiret un membre qu'aucune source ne mesure. Un routeur classé sur l'indice ou la position de code montre aussi le délai avant le premier mot, au centième, qui départage deux membres que sa marge ne sépare pas. Un routeur qui se replie sur un autre en montre le nom à l'endroit où il l'essaie, et la cascade de l'autre sous son propre titre.

| Routeur | Rôle | Tête |
| --- | --- | --- |
| `Auto` | Aiguille chaque requête vers `Auto-Flash-Lite`, `Auto-Flash`, `Auto-Pro` selon sa complexité | — |
| `Auto-Pro` | Pure reasoning, multi-step logic, architecture; then the cascade of "Auto-Flash" | `gemini-4-hydrogen` |
| `Auto-Flash` | Balanced daily driver, answering its first token within 30 s; then the cascade of "Auto-Flash-Lite" | `qwen3-8-27b-axforge` |
| `Auto-Flash-Lite` | Simple, short asks | `deepseek-r1-vercel` |
| `Auto-Code` | Refactoring, Ansible playbooks, Bash/Python scripts | `gemini-4-hydrogen` |
| `Auto-Code-Agent` | — | `gemini-4-hydrogen` |
| `Auto-STT` | Speech to text, for "/audio/transcriptions" | `gemini-transcribe-1-gemini` |
| `Auto-TTS` | Text to speech, for /audio/speech | `gemini-3-8-flash-tts` |
| `Auto-Decision` | Clef's typed decisions, for "/v1/systemone" and "/v1/decisions" | `clef-cloudflare` |
| `Auto-Extraction` | Clairic's typed extraction, for "/v1/extraction" | `clairic-cloudflare` |
| `Auto-Fiction` | The role-play and fiction models of Aion Labs and the role-play ones of MegaNova, and only those | `aion-3-5-aion-labs` |
| `Auto-Paid` | The models paid from a credit, Anthropic's, and only those | `claude-opus-5-6-anthropic` |
| `Auto-Rerank` | Rerankers, for "/v1/rerank" | `rerank-3-voyage` |
| `Auto-Image` | Image generation, for "/v1/images/generations" | `mai-image-2-7-vercel` |
| `Auto-Image-Edit` | — | `grok-imagine-image-edit-vercel` |
| `Auto-Pro-private` | The "Private-Data" members of "Auto-Pro", in its order, under the same keys | `gemini-4-hydrogen` |
| `Auto-Flash-private` | The "Private-Data" members of "Auto-Flash", in its order, under the same keys | `qwen3-8-27b-axforge` |
| `Auto-Flash-Lite-private` | The "Private-Data" members of "Auto-Flash-Lite", in its order, under the same keys | `llama-4-scout-17b-16e-instruct-cloudflare` |
| `Auto-Code-private` | The "Private-Data" members of "Auto-Code", in its order, under the same keys | `gemini-4-hydrogen` |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Routeurs"
    x-axis "du 13/09/2026 au 30/12/2026, un point par jour" 1 --> 109
    y-axis "routeurs" 2 --> 22
    line [5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 7, 9, 11, 11, 12, 12, 12, 12, 13, 13, 13, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 19, 19, 19, 19, 19, 19, 19, 19, 19, 19, 19, 19, 19, 19, 19]
```

</details>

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
- Se replie ensuite sur : `Auto-Flash`, dont il essaie toute la cascade après ses propres membres et avant ses derniers recours : un modèle n'est écrit que dans un routeur de l'échelle, le plus haut où il entre
- Derniers recours : `omniroute-free-reasoning`

| Entrée | Fournisseur | Niveau | Indice | Délai | Remarque |
| --- | --- | --- | --- | --- | --- |
| `gemini-4-hydrogen` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `xhigh` | 51,0 | 51,37 s | tête, appelée par l'alias |
| `gemini-helium` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | 50,0 (estimé) | — | — |
| `step-5-preview-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | 37,0 | 26,79 s | — |
| `kimi-k3-1-pro-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | 36,2 (estimé) | — | — |
| `deepseek-v4-1-flash-1214-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 34,2 (estimé) | — | — |
| `gemini-3-8-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `high` | 30,1 (estimé) | 15,59 s | — |
| `gemini-3-7-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | 30,2 (estimé) | — | — |
| `deepseek-v4-1-flash-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 30,8 (estimé) | — | — |
| `muse-ember-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 29,2 (estimé) | — | — |
| `mimo-v2-6-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 29,4 (estimé) | 24,42 s | — |
| `mimo-v2-6-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 29,4 (estimé) | 24,42 s | — |
| `mistral-large-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 28,8 (estimé) | 2,87 s | — |
| `deepseek-v4-1-flash-1017-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 30,8 (estimé) | — | — |
| `inkling-2-small-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 28,0 | 39,81 s | — |
| `inkling-2-small-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | 28,0 | 39,81 s | — |
| `glm-5-3-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | 27,8 (estimé) | — | — |
| `deepseek-v4-1-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 27,7 (estimé) | — | — |
| `qwen3-next-80b-a3b-instruct-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 28,5 (estimé) | 0,95 s | — |
| `muse-glimmer-1-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 27,3 (estimé) | — | — |
| `deepseek-v4-1-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 27,7 (estimé) | — | — |
| `glm-5-3-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | défaut : max | 26,0 | 99,96 s | — |
| `glm-5-3-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 26,0 | 99,96 s | — |
| `gemini-3-6-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `high` | 25,2 (estimé) | 11,03 s | — |
| `muse-spark-open-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 25,8 (estimé) | 10,47 s | — |
| `gpt-5-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 24,4 (estimé) | — | — |
| `gpt-5-2-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 24,4 (estimé) | — | — |
| `glm-4-5-air-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 25,4 (estimé) | 16,60 s | — |
| `solar-mini-4-5-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | — | 23,0 | 22,27 s | — |
| `gemini-3-flash-preview` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `high` | 21,3 (estimé) | 5,17 s | — |
| `glm-4-7-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 20,3 (estimé) | — | — |
| `glm-4-7-flash-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | — | 20,3 (estimé) | — | — |
| `inkling-2-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 19,0 | 34,13 s | — |
| `inkling-2-mini-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 19,0 | 34,13 s | — |
| `inkling-2-mini-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | 19,0 | 34,13 s | — |
| `qwen3-8-27b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | défaut : xhigh | 18,6 (estimé) | 103,81 s | — |
| `qwen3-6-plus-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 14,8 (estimé) | 37,00 s | — |
| `qwen3-8-flash-next-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | — | 76,19 s | — |
| `minimax-m3-1-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | — | 53,06 s | — |
| `minimax-m3-1-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | 53,06 s | — |
| `hy3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | 37,72 s | — |
| `Auto-Flash` | — | — | — | — | repli sur toute la cascade de ce routeur, sous son titre |
| `omniroute-free-reasoning` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — | dernier recours |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Membres de Auto-Pro"
    x-axis "du 13/09/2026 au 30/12/2026, un point par jour" 1 --> 109
    y-axis "membres" 0 --> 45
    line [10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 25, 25, 27, 36, 36, 36, 36, 37, 37, 37, 36, 35, 35, 35, 35, 35, 35, 35, 35, 35, 35, 35, 35, 34, 34, 36, 37, 37, 37, 35, 35, 35, 39, 39, 39, 39, 39, 39, 41]
```

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Meilleur membre et médiane de Auto-Pro"
    x-axis "du 02/12/2026 au 30/12/2026, un point par jour" 1 --> 29
    y-axis "indice d'intelligence" 20 --> 60
    line [51, 51, 51, 51, 54, 54, 54, 54, 54, 54, 54, 54, 54, 54, 54, 54, 54, 54, 54, 50, 50, 50, 51, 51, 51, 51, 51, 51, 51]
    line [26.1, 26.5, 26.5, 26.5, 26.5, 26.5, 26.5, 26.5, 26.5, 26.5, 26.5, 26.5, 26.5, 27, 27, 27.5, 27.89, 27.89, 27.89, 27.44, 27.44, 27.44, 27.76, 27.76, 27.76, 27.76, 27.76, 27.76, 27.69]
```

La courbe bleue est le meilleur membre, l'orange la médiane des membres qu'une source mesure.

</details>

### `Auto-Flash`

- Classement : indice d'intelligence
- Limite de délai : 30 s avant le premier mot de la réponse : un modèle plus lent a sa place plus haut
- Se replie ensuite sur : `Auto-Flash-Lite`, dont il essaie toute la cascade après ses propres membres et avant ses derniers recours : un modèle n'est écrit que dans un routeur de l'échelle, le plus haut où il entre
- Derniers recours : `openrouter-auto-free`, `kilo-auto-free`, `kilo-openrouter-free`, `omniroute-free-auto`

| Entrée | Fournisseur | Niveau | Indice | Délai | Remarque |
| --- | --- | --- | --- | --- | --- |
| `qwen3-8-27b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | défaut : non-reasoning | 18,6 (estimé) | 4,69 s | tête, appelée par l'alias |
| `qwen3-8-27b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | défaut : non-reasoning | 18,6 (estimé) | 4,69 s | — |
| `gemma-3-12b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | 17,8 (estimé) | 1,92 s | — |
| `command-a-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 17,3 (estimé) | 6,18 s | — |
| `nemotron-super-vl-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | 13,0 | 9,76 s | — |
| `nemotron-super-vl-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | 13,0 | 9,76 s | — |
| `nemotron-super-vl-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 13,0 | 9,76 s | — |
| `nemotron-super-vl-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | — | 13,0 | 9,76 s | — |
| `nemotron-ultra-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | `high` | 11,8 (estimé) | 3,37 s | — |
| `nemotron-ultra-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) | `max` | 11,8 (estimé) | 3,37 s | — |
| `nemotron-ultra-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | 11,8 (estimé) | 3,37 s | — |
| `nemotron-ultra-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 11,8 (estimé) | 3,37 s | — |
| `gemma-3-4b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | 11,1 (estimé) | 1,16 s | — |
| `gemini-3-5-flash-lite` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | défaut : minimal | 10,5 (estimé) | 4,68 s | — |
| `gemini-3-1-flash-lite` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | défaut : minimal | 9,1 (estimé) | 3,67 s | — |
| `minimax-m2-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 10,5 (estimé) | 11,50 s | — |
| `gemma-4-31b-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) | `high` | 10,7 (estimé) | 27,52 s | — |
| `mistral-medium-3-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 4,1 (estimé) | 24,76 s | — |
| `qwen3-8-27b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 18,6 (estimé) | — | — |
| `gpt-5-1-thinking-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 18,7 (estimé) | — | — |
| `gpt-5-1-thinking-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 18,7 (estimé) | — | — |
| `qwen4-35b-a3b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 18,6 (estimé) | — | — |
| `qwen4-35b-a3b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 18,6 (estimé) | — | — |
| `qwen4-35b-a3b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | 18,6 (estimé) | — | — |
| `glm-4-5v-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 17,5 (estimé) | — | — |
| `qwen3-5-397b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 13,1 (estimé) | — | — |
| `qwen3-5-plus-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 11,8 (estimé) | — | — |
| `qwen3-6-27b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 11,6 (estimé) | — | — |
| `gpt-5-4-nano-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 11,5 (estimé) | — | — |
| `gemma-4-31b-gemini` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | 10,7 (estimé) | — | — |
| `gemma-4-31b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | 10,7 (estimé) | — | — |
| `deepseek-v3-2-thinking-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 10,9 (estimé) | — | — |
| `gpt-5-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 10,7 (estimé) | — | — |
| `qwen3-6-35b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 8,4 (estimé) | — | — |
| `qwen3-5-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 8,7 (estimé) | — | — |
| `qwen3-6-35b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 8,4 (estimé) | — | — |
| `glm-4-7-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 8,3 (estimé) | — | — |
| `gemma-4-26b-gemini` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | 5,4 (estimé) | — | — |
| `gemma-4-26b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | 5,4 (estimé) | — | — |
| `gemma-4-26b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 5,4 (estimé) | — | — |
| `gemma-4-26b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | 5,4 (estimé) | — | — |
| `omniroute-cfp-gemma-4-26b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | 5,4 (estimé) | — | — |
| `gemma-4-26b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 5,4 (estimé) | — | — |
| `gemma-4-26b-a4b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 5,4 (estimé) | — | — |
| `deepseek-v3-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 4,9 (estimé) | — | — |
| `gemini-2-5-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 5,6 (estimé) | — | — |
| `o3-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 4,4 (estimé) | — | — |
| `gpt-5-1-codex-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | 15,25 s | — |
| `Auto-Flash-Lite` | — | — | — | — | repli sur toute la cascade de ce routeur, sous son titre |
| `openrouter-auto-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — | — | dernier recours |
| `kilo-auto-free` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | — | — | — | dernier recours |
| `kilo-openrouter-free` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | — | — | — | dernier recours |
| `omniroute-free-auto` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — | dernier recours |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Membres de Auto-Flash"
    x-axis "du 13/09/2026 au 30/12/2026, un point par jour" 1 --> 109
    y-axis "membres" 0 --> 160
    line [18, 18, 18, 18, 18, 18, 18, 18, 18, 18, 18, 18, 18, 18, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 16, 41, 42, 55, 146, 138, 138, 138, 111, 111, 109, 108, 104, 104, 104, 104, 104, 102, 102, 102, 99, 100, 100, 100, 99, 99, 72, 73, 73, 73, 60, 60, 60, 62, 53, 60, 60, 60, 60, 52]
```

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Meilleur membre et médiane de Auto-Flash"
    x-axis "du 02/12/2026 au 30/12/2026, un point par jour" 1 --> 29
    y-axis "indice d'intelligence" 0 --> 60
    line [51, 51, 51, 51, 54, 54, 54, 54, 54, 54, 54, 54, 54, 54, 54, 20.08, 20.08, 20.08, 20.08, 19.7, 19.7, 19.7, 19.7, 19.76, 19.76, 19.76, 19.76, 19.76, 18.66]
    line [13.6, 13.39, 13.39, 14, 14, 13.18, 13.79, 13.79, 13.79, 14, 14, 13.98, 13.98, 13.6, 13.6, 8.83, 8.83, 8.83, 8.83, 10.8, 10.8, 10.8, 11.69, 11.62, 11.62, 11.62, 11.62, 11.62, 11.13]
```

La courbe bleue est le meilleur membre, l'orange la médiane des membres qu'une source mesure.

</details>

### `Auto-Flash-Lite`

- Classement : indice d'intelligence
- Limite de délai : 15 s avant le premier mot de la réponse : un modèle plus lent a sa place plus haut
- Derniers recours : `omniroute-free-fast`

| Entrée | Fournisseur | Niveau | Indice | Délai | Remarque |
| --- | --- | --- | --- | --- | --- |
| `deepseek-r1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 2,4 (estimé) | 9,90 s | tête, appelée par l'alias |
| `gpt-4-1-nano-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | 1,00 s | — |
| `llama-4-maverick-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | 1,37 s | — |
| `llama-4-scout-17b-16e-instruct-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | 0,0 (estimé) | 1,04 s | — |
| `llama-4-scout-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | 1,04 s | — |
| `omniroute-cfp-llama-4-scout` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | 0,0 (estimé) | 1,04 s | — |
| `llama-3-3-70b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | 0,0 (estimé) | 1,68 s | — |
| `llama-3-3-70b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | 1,68 s | — |
| `omniroute-cfp-llama-3-3-70b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | 0,0 (estimé) | 1,68 s | — |
| `gpt-4o-mini-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | 2,11 s | — |
| `gpt-4o-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | 2,11 s | — |
| `gpt-4-1-mini-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | 2,02 s | — |
| `gpt-4-1-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | 2,02 s | — |
| `gpt-4-1-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | 1,84 s | — |
| `gpt-4-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | 1,84 s | — |
| `gpt-5-nano-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 2,7 (estimé) | — | — |
| `qwen3-5-9b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 3,3 (estimé) | — | — |
| `gpt-oss-120b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | défaut : medium | 3,5 (estimé) | — | — |
| `gpt-oss-120b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | défaut : medium | 3,5 (estimé) | — | — |
| `gpt-oss-120b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 3,5 (estimé) | — | — |
| `omniroute-cfp-gpt-oss-120b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | défaut : medium | 3,5 (estimé) | — | — |
| `gpt-oss-120b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 3,5 (estimé) | — | — |
| `gemini-2-5-flash-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | — | — |
| `gpt-oss-20b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | défaut : medium | 0,0 (estimé) | — | — |
| `gpt-oss-20b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | défaut : medium | 0,0 (estimé) | — | — |
| `gpt-oss-20b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | — | — |
| `omniroute-cfp-gpt-oss-20b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | défaut : medium | 0,0 (estimé) | — | — |
| `gpt-oss-20b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 0,0 (estimé) | — | — |
| `phi-4-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 0,0 (estimé) | — | — |
| `qwen-3-14b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | — | — |
| `qwen-3-30b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | — | — |
| `qwen-3-32b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,2 (estimé) | — | — |
| `llama-3-1-8b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | — | — |
| `mistral-nemo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 0,0 (estimé) | — | — |
| `qwen2-5-coder-1-5b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | — | 0,0 (estimé) | — | — |
| `nova-micro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | 1,24 s | — |
| `qwen3-coder-next-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | 1,37 s | — |
| `nova-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | 1,79 s | — |
| `gpt-4o-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | 2,22 s | — |
| `gpt-4o-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | 2,22 s | — |
| `nova-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | 2,62 s | — |
| `ling-3-0-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | 4,19 s | — |
| `gpt-5-1-codex-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | 10,84 s | — |
| `qwen2-5-coder-32b-instruct-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — | — | — |
| `omniroute-cfp-qwen2-5-coder-32b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — | — |
| `mistral-small-3-1-24b-instruct-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — | — | — |
| `omniroute-cfp-mistral-small-3-1-24b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — | — |
| `llama-3-2-11b-vision-instruct-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — | — | — |
| `mistral-7b-instruct-v0-2-lora-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — | — | — |
| `granite-4-0-h-micro-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — | — | — |
| `omniroute-cfp-granite-4-0-h-micro` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — | — |
| `nemotron-bolt-e4b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | — | — | — |
| `nemotron3-nano-30b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | — | — | — |
| `olala-mini-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | — | — | — |
| `flint-v1-1-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — | — | — |
| `flint-v1-1-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | — | — | — | — |
| `ergo-1-0-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `flint-v1-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `beam-contributor-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `flint-latest-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — | — | — |
| `deepseek-flash-bazaarlink` | ![BazaarLink](https://img.shields.io/badge/BazaarLink-000000) | — | — | — | — |
| `qwen3-7-flash-bazaarlink` | ![BazaarLink](https://img.shields.io/badge/BazaarLink-000000) | — | — | — | — |
| `glyph-cluster-bazaarlink` | ![BazaarLink](https://img.shields.io/badge/BazaarLink-000000) | — | — | — | — |
| `beam-contributor-bazaarlink` | ![BazaarLink](https://img.shields.io/badge/BazaarLink-000000) | — | — | — | — |
| `mistral-small-3-2-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | — | — | — | — |
| `falcon3-1b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | — | — | — | — |
| `llama3-2-1b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | — | — | — | — |
| `qwen2-5-0-5b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | — | — | — | — |
| `qwen3-5-0-8b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | — | — | — | — |
| `qwen3-0-6b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | — | — | — | — |
| `smollm2-360m-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | — | — | — | — |
| `glm-latest-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — | — | — |
| `nemotron-reasoning-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — | — | — |
| `nemotron-reasoning-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) | `max` | — | — | — |
| `nemotron-reasoning-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | — | — | — |
| `nemotron-reasoning-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | — | — | — | — |
| `glyph-cluster-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | — | — | — | — |
| `qwen3-coder-30b-a3b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `qwen3-vl-instruct-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `qwen3-7-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `qwen3-8-omni-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `nova-2-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `seed-2-1-turbo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `apex-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `ling-3-0-flash-vl-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `lfm2-5-24b-a2b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `longcat-2-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `codestral-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `ministral-14b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `ministral-3b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `ministral-8b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `nemotron-3-super-120b-a12b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `nemotron-nano-12b-v2-vl-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `nemotron-nano-9b-v2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `gpt-5-1-codex-max-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `hy4-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `glm-4-7-flashx-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `glm-5v-turbo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `mistral-small-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `llama-3-3-70b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | — | — | — |
| `qwen3-6-27b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | — | — | — |
| `nemotron3-omni-30b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | — | — | — |
| `mistral-small-3-2-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | — | — | — |
| `qwen3-coder-30b-synap` | ![Synap](https://img.shields.io/badge/Synap-050608) | — | — | — | — |
| `gemma4-e4b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | — | — | — | — |
| `flint-latest-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | — | — | — | — |
| `mistral-5-nano-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `deepseek-coder-1-3b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | — | — | — | — |
| `gemma3-1b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | — | — | — | — |
| `qwen3-1-7b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | — | — | — | — |
| `ling-3-1-flash-1019-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `lfm-3-1-7b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — | 8,46 s | — |
| `intellect-4-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — | — | — |
| `lfm-3-1-7b-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | — | — | — | — |
| `intellect-4-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | — | — | — | — |
| `beam-contributor-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | — | — | — | — |
| `gemini-4-helium` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | — | — | — |
| `particle-1-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — | — | — |
| `particle-1-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | — | — | — | — |
| `hy4-1-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — | — |
| `step-3-7-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | 13,81 s | — |
| `nemotron-lightning-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — | 9,20 s | — |
| `nemotron-lightning-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) | — | — | 9,20 s | — |
| `nemotron-lightning-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | — | 9,20 s | — |
| `nemotron-lightning-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | 9,20 s | — |
| `nemotron-lightning-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | — | — | 9,20 s | — |
| `nemotron-3-5-lightning-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | — | 9,20 s | — |
| `nemotron-lightning-bazaarlink` | ![BazaarLink](https://img.shields.io/badge/BazaarLink-000000) | — | — | 9,20 s | — |
| `omniroute-free-fast` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — | dernier recours |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Membres de Auto-Flash-Lite"
    x-axis "du 13/09/2026 au 30/12/2026, un point par jour" 1 --> 109
    y-axis "membres" 0 --> 160
    line [15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 9, 26, 34, 38, 72, 70, 70, 70, 74, 74, 74, 73, 73, 77, 77, 86, 88, 92, 94, 92, 90, 106, 102, 106, 105, 102, 111, 109, 109, 109, 123, 123, 123, 124, 132, 125, 125, 125, 125, 129]
```

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Meilleur membre et médiane de Auto-Flash-Lite"
    x-axis "du 02/12/2026 au 30/12/2026, un point par jour" 1 --> 29
    y-axis "indice d'intelligence" 0 --> 35
    line [26.9, 27, 27, 27, 27, 27, 31, 31, 31, 31, 31, 31, 31, 31, 31, 2.43, 2.43, 2.43, 2.43, 3.36, 3.36, 3.36, 3.65, 3.65, 3.65, 3.65, 3.65, 3.65, 3.54]
    line [6, 6, 6, 6, 6, 6, 6, 6, 6, 8, 6, 6, 6, 6, 6, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
```

La courbe bleue est le meilleur membre, l'orange la médiane des membres qu'une source mesure.

</details>

### `Auto-Code`

- Classement : position dans les benchmarks de code
- Derniers recours : `omniroute-free-code`

| Entrée | Fournisseur | Niveau | Indice | Position de code | Délai | Remarque |
| --- | --- | --- | --- | --- | --- | --- |
| `gemini-4-hydrogen` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `xhigh` | 51,0 | 13 % | 51,37 s | tête, appelée par l'alias |
| `gemini-3-8-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `high` | 30,1 (estimé) | 19 % | 15,59 s | — |
| `gemini-3-7-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | 30,2 (estimé) | 47 % | — | — |
| `step-5-preview-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | 37,0 | 24 % (estimé) | 26,79 s | — |
| `kimi-k3-1-pro-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | 36,2 (estimé) | 24 % (estimé) | — | — |
| `deepseek-v4-1-flash-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 30,8 (estimé) | 30 % (estimé) | — | — |
| `glm-4-7-flash-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | 20,3 (estimé) | 46 % (estimé) | — | — |
| `glm-4-7-flash-zai` | ![Z AI](https://img.shields.io/badge/Z%20AI-808080) | — | 20,3 (estimé) | 46 % (estimé) | — | — |
| `qwen3-8-27b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 18,6 (estimé) | 51 % (estimé) | — | — |
| `qwen3-8-27b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | défaut : xhigh | 18,6 (estimé) | 51 % (estimé) | 103,81 s | — |
| `qwen3-8-27b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | défaut : non-reasoning | 18,6 (estimé) | 51 % (estimé) | 4,69 s | — |
| `qwen3-8-27b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | défaut : non-reasoning | 18,6 (estimé) | 51 % (estimé) | 4,69 s | — |
| `qwen3-5-397b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 13,1 (estimé) | 64 % (estimé) | — | — |
| `glm-5-3-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | défaut : max | 26,0 | 68 % | 99,96 s | — |
| `glm-5-3-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 26,0 | 68 % | 99,96 s | — |
| `gemini-3-6-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `high` | 25,2 (estimé) | 72 % | 11,03 s | — |
| `qwen3-6-35b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 8,4 (estimé) | 75 % (estimé) | — | — |
| `gpt-oss-120b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 3,5 (estimé) | 87 % | — | — |
| `minimax-m3-1-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | — | — | 53,06 s | — |
| `laguna-xs-2-1-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | — | — | — | — |
| `omniroute-cfp-glm-4-7-flash` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — | — | — |
| `glm-4-5-flash-zai` | ![Z AI](https://img.shields.io/badge/Z%20AI-808080) | — | — | — | — | — |
| `laguna-xs-2-1-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | — | — | — | — |
| `qwen3-coder-30b-synap` | ![Synap](https://img.shields.io/badge/Synap-050608) | — | — | — | — | — |
| `omniroute-free-code` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — | — | dernier recours |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Membres de Auto-Code"
    x-axis "du 13/09/2026 au 30/12/2026, un point par jour" 1 --> 109
    y-axis "membres" 5 --> 30
    line [15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 10, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 8, 23, 24, 27, 27, 27, 27, 27, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 26, 26, 26, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25]
```

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Meilleur membre et médiane de Auto-Code"
    x-axis "du 02/12/2026 au 30/12/2026, un point par jour" 1 --> 29
    y-axis "position de code (%)" 0 --> 70
    line [10.53, 10.53, 10.53, 10.53, 10.53, 10.53, 10.53, 10.53, 10.53, 10.53, 10.53, 10.53, 10.53, 12.79, 12.79, 13.08, 13.08, 13.08, 13.08, 13.08, 13.08, 13.08, 13.13, 13.13, 13.13, 13.13, 13.13, 13.13, 13.41]
    line [42.42, 42.87, 42.87, 46.63, 46.63, 54.42, 47.08, 47.08, 47.08, 52.69, 52.92, 54.61, 54.61, 62.45, 62.45, 62.45, 62.45, 62.45, 62.45, 50.2, 50.2, 50.2, 50.37, 50.37, 50.37, 50.37, 50.37, 50.37, 50.54]
```

La courbe bleue est le meilleur membre, le plus petit chiffre étant le meilleur, l'orange la médiane des membres qu'une source mesure.

</details>

### `Auto-Code-Agent`

- Dérive de : `Auto-Code`, ordonné de la même façon, sans les membres qui ne répondent pas aux exigences ci-dessous
- Exige des membres : les appels d'outils

| Entrée | Fournisseur | Niveau | Indice | Position de code | Délai | Remarque |
| --- | --- | --- | --- | --- | --- | --- |
| `gemini-4-hydrogen` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `xhigh` | 51,0 | 13 % | 51,37 s | tête, appelée par l'alias |
| `gemini-3-8-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `high` | 30,1 (estimé) | 19 % | 15,59 s | — |
| `gemini-3-7-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | 30,2 (estimé) | 47 % | — | — |
| `step-5-preview-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | 37,0 | 24 % (estimé) | 26,79 s | — |
| `kimi-k3-1-pro-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | 36,2 (estimé) | 24 % (estimé) | — | — |
| `glm-4-7-flash-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | 20,3 (estimé) | 46 % (estimé) | — | — |
| `glm-4-7-flash-zai` | ![Z AI](https://img.shields.io/badge/Z%20AI-808080) | — | 20,3 (estimé) | 46 % (estimé) | — | — |
| `qwen3-8-27b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | défaut : xhigh | 18,6 (estimé) | 51 % (estimé) | 103,81 s | — |
| `qwen3-8-27b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | défaut : non-reasoning | 18,6 (estimé) | 51 % (estimé) | 4,69 s | — |
| `qwen3-8-27b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | défaut : non-reasoning | 18,6 (estimé) | 51 % (estimé) | 4,69 s | — |
| `glm-5-3-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | défaut : max | 26,0 | 68 % | 99,96 s | — |
| `glm-5-3-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 26,0 | 68 % | 99,96 s | — |
| `gemini-3-6-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `high` | 25,2 (estimé) | 72 % | 11,03 s | — |
| `minimax-m3-1-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | — | — | 53,06 s | — |
| `laguna-xs-2-1-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | — | — | — | — | — |
| `glm-4-5-flash-zai` | ![Z AI](https://img.shields.io/badge/Z%20AI-808080) | — | — | — | — | — |
| `qwen3-coder-30b-synap` | ![Synap](https://img.shields.io/badge/Synap-050608) | — | — | — | — | — |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Membres de Auto-Code-Agent"
    x-axis "du 13/09/2026 au 30/12/2026, un point par jour" 1 --> 109
    y-axis "membres" 4 --> 22
    line [8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 16, 17, 20, 20, 20, 20, 20, 17, 17, 17, 17, 17, 17, 17, 17, 17, 17, 17, 17, 17, 18, 18, 18, 17, 17, 17, 17, 17, 17, 17, 17, 17, 17, 17, 17, 17, 17, 17, 17]
```

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Meilleur membre et médiane de Auto-Code-Agent"
    x-axis "du 06/12/2026 au 30/12/2026, un point par jour" 1 --> 25
    y-axis "position de code (%)" 0 --> 70
    line [10.53, 10.53, 10.53, 10.53, 10.53, 10.53, 10.53, 10.53, 10.53, 12.79, 12.79, 13.08, 13.08, 13.08, 13.08, 13.08, 13.08, 13.08, 13.13, 13.13, 13.13, 13.13, 13.13, 13.13, 13.41]
    line [46.16, 47.17, 47.08, 47.08, 47.08, 47.17, 47.17, 47.17, 47.17, 56.42, 57.18, 57.18, 57.18, 57.18, 57.18, 47.89, 47.89, 47.89, 47.89, 47.75, 47.75, 47.75, 47.75, 47.75, 46.59]
```

La courbe bleue est le meilleur membre, le plus petit chiffre étant le meilleur, l'orange la médiane des membres qu'une source mesure.

</details>

### `Auto-STT`


| Entrée | Fournisseur | Niveau | Taux d'erreur | Remarque |
| --- | --- | --- | --- | --- |
| `gemini-transcribe-1-gemini` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | 2,14 % | tête, appelée par l'alias |
| `whisper-large-v3-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | — | — | — |
| `gemini-3-5-transcribe` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | 2,54 % | — |
| `whisper-large-v3-turbo-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | — | — | — |
| `faster-whisper-large-v3-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | — | — | — |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Membres de Auto-STT"
    x-axis "du 22/11/2026 au 30/12/2026, un point par jour" 1 --> 39
    y-axis "membres" 2 --> 7
    line [4, 4, 4, 4, 4, 4, 4, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 4, 4, 6, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5]
```

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Meilleur membre et médiane de Auto-STT"
    x-axis "du 05/12/2026 au 30/12/2026, un point par jour" 1 --> 26
    y-axis "taux d'erreur de mots (%)" 0 --> 3
    line [0.03, 0.03, 0.03, 0.03, 0.03, 2.6, 2.18, 2.18, 2.18, 2.18, 2.18, 2.18, 2.14, 2.14, 2.14, 2.14, 2.14, 2.14, 2.14, 2.14, 2.14, 2.14, 2.14, 2.14, 2.14, 2.14]
    line [0.03, 0.03, 0.03, 0.03, 0.03, 2.6, 2.39, 2.39, 2.39, 2.39, 2.39, 2.39, 2.34, 2.34, 2.34, 2.34, 2.34, 2.34, 2.34, 2.34, 2.34, 2.34, 2.34, 2.34, 2.34, 2.34]
```

La courbe bleue est le meilleur membre, le plus petit chiffre étant le meilleur, l'orange la médiane des membres qu'une source mesure.

</details>

### `Auto-TTS`


| Entrée | Fournisseur | Niveau | Elo | Remarque |
| --- | --- | --- | --- | --- |
| `gemini-3-8-flash-tts` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | 1288 | tête, appelée par l'alias |
| `gemini-3-8-flash-lite-tts` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | 1271 | — |
| `gemini-2-5-flash-preview-tts` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | — | — |
| `gemini-3-1-flash-tts-preview` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | — | — |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Membres de Auto-TTS"
    x-axis "du 22/11/2026 au 30/12/2026, un point par jour" 1 --> 39
    y-axis "membres" 1 --> 5
    line [2, 2, 2, 2, 2, 2, 2, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4]
```

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Meilleur membre et médiane de Auto-TTS"
    x-axis "du 05/12/2026 au 30/12/2026, un point par jour" 1 --> 26
    y-axis "note Elo" 1274 --> 1292
    line [1286, 1286, 1286, 1284, 1284, 1286, 1286, 1286, 1286, 1286, 1286, 1286, 1287, 1286, 1286, 1286, 1287, 1287, 1287, 1289, 1288, 1288, 1288, 1288, 1288, 1288]
    line [1276.5, 1276.5, 1276.5, 1276, 1276.5, 1277.5, 1277.5, 1277.5, 1277.5, 1277.5, 1277.5, 1277.5, 1278, 1278, 1278, 1278, 1278.5, 1278.5, 1278.5, 1279, 1279, 1279, 1279, 1279, 1279, 1279.5]
```

La courbe bleue est le meilleur membre, l'orange la médiane des membres qu'une source mesure.

</details>

### `Auto-Decision`


| Entrée | Fournisseur | Niveau | Remarque |
| --- | --- | --- | --- |
| `clef-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | tête, appelée par l'alias |
| `clef-omni-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — |
| `clef-flash-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — |
| `gemini-decision-1` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | — |
| `lingdt-decision-fast-1-0-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — |
| `pplx-decider-flash-v1-3-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — |
| `pplx-decider-v1-3-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — |
| `span-01-lite-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — |
| `bison-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `elephant-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `groundhog-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `joey-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `mammoth-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `laya-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `heygen-decision-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `heygen-decision-1-turbo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `d1-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `d1-2-ultra-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `d1-3-ultra-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `decision-1-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `mo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `parallel-decisions-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `pplx-decider-flash-v1-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `pplx-decider-v1-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `pplx-decider-v1-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `scaledown-classify-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `pplx-decider-flash-latest-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — |
| `pplx-decider-latest-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — |
| `clef-2-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — |
| `drex-max-v2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `gemini-decision-2` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | — |
| `raven-1-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | — | — |
| `subq-snap-1-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `raven-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `drex-max-v2-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Membres de Auto-Decision"
    x-axis "du 23/11/2026 au 30/12/2026, un point par jour" 1 --> 38
    y-axis "membres" 0 --> 40
    line [2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 8, 14, 29, 31, 31, 31, 32, 32, 33, 32, 32, 36, 35, 35, 35, 36, 36, 36, 36, 36, 36, 36, 36, 36, 35]
```

</details>

### `Auto-Extraction`


| Entrée | Fournisseur | Niveau | Remarque |
| --- | --- | --- | --- |
| `clairic-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | tête, appelée par l'alias |
| `clairic-flash-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Membres de Auto-Extraction"
    x-axis "du 23/11/2026 au 30/12/2026, un point par jour" 1 --> 38
    y-axis "membres" 1 --> 3
    line [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]
```

</details>

### `Auto-Fiction`

- Classement : indice d'intelligence

| Entrée | Fournisseur | Niveau | Indice | Délai | Remarque |
| --- | --- | --- | --- | --- | --- |
| `aion-3-5-aion-labs` | ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) | — | — | — | tête, appelée par l'alias |
| `aion-3-5-mini-aion-labs` | ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) | — | — | — | — |
| `aion-rp-llama-3-1-8b-aion-labs` | ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) | — | — | — | — |
| `sapphira-l3-3-70b-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | — | — | — | — |
| `l3-3-ms-nevoria-70b-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | — | — | — | — |
| `l3-70b-euryale-v2-1-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | — | — | — | — |
| `mn-violet-lotus-12b-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | — | — | — | — |
| `l3-8b-stheno-v3-2-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | — | — | — | — |
| `manta-pro-1-0-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | — | — | — | — |
| `manta-flash-1-0-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | — | — | — | — |
| `manta-mini-1-0-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | — | — | — | — |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Membres de Auto-Fiction"
    x-axis "du 24/11/2026 au 30/12/2026, un point par jour" 1 --> 37
    y-axis "membres" 2 --> 12
    line [6, 6, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11]
```

</details>

### `Auto-Paid`

- Classement : indice d'intelligence

| Entrée | Fournisseur | Niveau | Indice | Délai | Remarque |
| --- | --- | --- | --- | --- | --- |
| `claude-opus-5-6-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) | défaut : medium | 59,0 | 11,71 s | tête, appelée par l'alias |
| `claude-fable-5-2-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) | défaut : high | 58,0 | 32,10 s | — |
| `claude-sonnet-5-6-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) | défaut : medium | 49,0 | 8,59 s | — |
| `claude-haiku-5-5-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) | défaut : medium | 22,0 | 12,20 s | — |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Membres de Auto-Paid"
    x-axis "du 26/11/2026 au 30/12/2026, un point par jour" 1 --> 35
    y-axis "membres" 3 --> 5
    line [4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4]
```

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Meilleur membre et médiane de Auto-Paid"
    x-axis "du 02/12/2026 au 30/12/2026, un point par jour" 1 --> 29
    y-axis "indice d'intelligence" 35 --> 65
    line [61.9, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 62, 58, 59, 59, 59, 59, 59, 59, 59, 59, 59]
    line [44.9, 44.5, 44.5, 44.5, 44.5, 44.5, 44.5, 44.5, 44.5, 44.5, 44.5, 44.5, 44.5, 44.5, 44.5, 44.5, 44.5, 44.5, 44.5, 41.5, 53.5, 53.5, 53.5, 53.5, 53.5, 53.5, 53.5, 53.5, 53.5]
```

La courbe bleue est le meilleur membre, l'orange la médiane des membres qu'une source mesure.

</details>

### `Auto-Rerank`


| Entrée | Fournisseur | Niveau | Remarque |
| --- | --- | --- | --- |
| `rerank-3-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) | — | tête, appelée par l'alias |
| `rerank-3-lite-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) | — | — |
| `bge-reranker-v2-m3-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | — |
| `rerank-v3-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `rerank-v4-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `rerank-v4-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `rerank-v5-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `rerank-v5-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `rerank-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |
| `rerank-3-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Membres de Auto-Rerank"
    x-axis "du 30/11/2026 au 30/12/2026, un point par jour" 1 --> 31
    y-axis "membres" 2 --> 11
    line [3, 3, 3, 3, 3, 3, 3, 3, 3, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10]
```

</details>

### `Auto-Image`


| Entrée | Fournisseur | Niveau | Elo | Remarque |
| --- | --- | --- | --- | --- |
| `mai-image-2-7-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 1206 | tête, appelée par l'alias |
| `kling-image-4-0-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 1178 | — |
| `mai-image-2-6-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 1169 | — |
| `mai-image-2-7-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 1163 | — |
| `mai-image-2-6-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 1124 | — |
| `seedream-5-0-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 1105 | — |
| `seedream-4-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 1030 | — |
| `recraft-v4-1-utility-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 1025 | — |
| `flux-2-flex-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 1024 | — |
| `grok-imagine-image-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 1023 | — |
| `flux-2-max-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 1020 | — |
| `omniroute-aihorde-krea2-turbo-fp8` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | 1018 | — |
| `seedream-5-0-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 1016 | — |
| `flux-2-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 1002 | — |
| `flux-2-dev-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | 1000 | — |
| `recraft-v4-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 979,61 (estimé) | — |
| `seedream-4-0-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 977,49 (estimé) | — |
| `recraft-v4-1-flash-v2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 949,66 (estimé) | — |
| `recraft-v4-1-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 949 | — |
| `omniroute-aihorde-z-image-turbo` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | 935 | — |
| `flux-kontext-max-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 932,34 (estimé) | — |
| `flux-2-klein-9b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 929 | — |
| `flux-2-klein-9b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | 929 | — |
| `flux-kontext-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 902,14 (estimé) | — |
| `flux-2-klein-4b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 835 | — |
| `flux-2-klein-4b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | 835 | — |
| `recraft-v3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 815,68 (estimé) | — |
| `flux-pro-1-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 801,24 (estimé) | — |
| `omniroute-aihorde-flux-1-schnell-fp8-compact` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | 743 | — |
| `flux-1-schnell-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | 743 | — |
| `flux-pro-1-1-ultra-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — |
| `stable-diffusion-xl-base-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | — | — |
| `recraft-v2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — |
| `recraft-v4-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — |
| `omniroute-aihorde-albedobase-xl-sdxl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-albedobase-xl-3-1` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-analog-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-deliberate` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-deliberate-3-0` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-dreamlike-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-epic-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-experience` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-faetastic` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-sd-silicon` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-sci-fi-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-stable-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-anima-turbo-v1-1` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-moss-image-sft` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-moss-image-base` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-absolutereality` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-analog-madness` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-cheese-daddys-landscape-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-edge-of-realism` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-hrl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-icbinp-i-can-t-believe-it-s-not-photography` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-juggernaut-xl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-liberty` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-movie-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-neurogen` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-ppp` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-photon` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-real-dos-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-realbiter` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-realistic-vision` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-reliberate` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-urpm` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-woop-woop-photo` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-zeipher-female-model` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-majicmix-realistic` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-babes` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-bweshmix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-comic-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-dan-mumford-style` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-double-exposure-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-dreamlikesamkuvshinov` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-dreamshaper` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-dungeons-and-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-dungeons-n-waifus` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-ether-real-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-expmix-line` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-gta5-artwork-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-inkpunk-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-jim-eidomode` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-lyriel` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-meinamix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-midjourney-paintart` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-modernart-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-neverending-dream` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-nova-flat-xl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-pretty-2-5d` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-project-unreal-engine-5` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-rpg` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-unstable-ink-dream` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-western-animation-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-icomix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-aio-pixel-art` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-app-icon-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-art-of-mtg` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-fantasy-card-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-moonmix-fantasy` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-526mix-animated` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-acertainthing` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-abyss-orangemix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-abyssorangemix-afterdark` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-anime-pencil-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-anylora` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-anything-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-anything-v3` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-anything-v5` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-aurora` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-camelliamix-2-5d` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-cetus-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-counterfeit` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-cyriousmix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-duchaiten` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-duchaiten-classic-anime` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-eimis-anime-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-elysium-anime` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-flat-2d-animerge` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-galena-redux` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-ghibli-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-ghostmix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-grapefruit-hentai` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-healy-s-anime-blend` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-hentai-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-nova-anime-xl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-pastel-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-perfect-world` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-rag-illustrious-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-rev-animated` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-something` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-toonyou` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-uhmami` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-wai-ani-nsfw-ponyxl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-wai-cute-pony` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-wai-nsfw-illustrious-sdxl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-waifu-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-bb95-furry-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-bb95-furry-mix-v14` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-lawlas-s-yiff-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-pony-diffusion-xl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `omniroute-aihorde-yiffy` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | — | — | — |
| `lucid-origin-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — | — |
| `phoenix-1-0-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — | — |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Membres de Auto-Image"
    x-axis "du 03/12/2026 au 30/12/2026, un point par jour" 1 --> 28
    y-axis "membres" 136 --> 145
    line [137, 137, 137, 137, 137, 137, 137, 137, 137, 137, 137, 138, 138, 138, 144, 144, 144, 144, 144, 144, 144, 144, 144, 144, 144, 144, 144, 144]
```

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Meilleur membre et médiane de Auto-Image"
    x-axis "du 03/12/2026 au 30/12/2026, un point par jour" 1 --> 28
    y-axis "note Elo" 950 --> 1250
    line [1215, 1215, 1215, 1215, 1214, 1214, 1206, 1206, 1206, 1206, 1206, 1206, 1206, 1206, 1206, 1206, 1206, 1206, 1206, 1206, 1206, 1206, 1206, 1206, 1206, 1206, 1206, 1206]
    line [994.21, 994.21, 994.21, 994.21, 994.21, 1018, 985.91, 985.91, 1002, 1020, 1001, 1001, 1001, 1009, 1009, 989.81, 989.81, 989.81, 989.81, 989.81, 989.81, 989.81, 989.81, 989.81, 989.81, 989.81, 989.81, 989.81]
```

La courbe bleue est le meilleur membre, l'orange la médiane des membres qu'une source mesure.

</details>

### `Auto-Image-Edit`


| Entrée | Fournisseur | Niveau | Elo | Remarque |
| --- | --- | --- | --- | --- |
| `grok-imagine-image-edit-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | 1074 | tête, appelée par l'alias |
| `flux-kontext-max-edit-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — |
| `flux-kontext-pro-edit-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | — | — | — |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Membres de Auto-Image-Edit"
    x-axis "du 03/12/2026 au 30/12/2026, un point par jour" 1 --> 28
    y-axis "membres" 2 --> 4
    line [3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3]
```

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Meilleur membre et médiane de Auto-Image-Edit"
    x-axis "du 03/12/2026 au 30/12/2026, un point par jour" 1 --> 28
    y-axis "note Elo" 900 --> 1100
    line [1076, 1076, 1076, 1076, 1076, 1076, 1075, 1075, 1075, 1075, 1075, 1075, 1074, 1074, 1074, 1072, 1072, 1072, 1073, 1073, 1073, 1073, 1073, 1073, 1073, 1073, 1073, 1074]
    line [930, 930, 930, 930, 930, 931, 931, 931, 1075, 1075, 1075, 1075, 1074, 1074, 1074, 1072, 1072, 1072, 1073, 1073, 1073, 1073, 1073, 1073, 1073, 1073, 1073, 1074]
```

La courbe bleue est le meilleur membre, l'orange la médiane des membres qu'une source mesure.

</details>

### `Auto-Pro-private`

- Jumeau privé de : `Auto-Pro`, dont il tient les membres `Private-Data` dans son ordre, pour la clé qui ne doit atteindre que des données privées

| Entrée | Fournisseur | Niveau | Indice | Délai | Remarque |
| --- | --- | --- | --- | --- | --- |
| `gemini-4-hydrogen` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `xhigh` | 51,0 | 51,37 s | tête, appelée par l'alias |
| `gemini-helium` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | 50,0 (estimé) | — | — |
| `gemini-3-8-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `high` | 30,1 (estimé) | 15,59 s | — |
| `gemini-3-7-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | 30,2 (estimé) | — | — |
| `deepseek-v4-1-flash-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 30,8 (estimé) | — | — |
| `mimo-v2-6-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 29,4 (estimé) | 24,42 s | — |
| `deepseek-v4-1-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 27,7 (estimé) | — | — |
| `glm-5-3-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 26,0 | 99,96 s | — |
| `gemini-3-6-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `high` | 25,2 (estimé) | 11,03 s | — |
| `gemini-3-flash-preview` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `high` | 21,3 (estimé) | 5,17 s | — |
| `inkling-2-mini-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 19,0 | 34,13 s | — |
| `qwen3-8-27b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | défaut : xhigh | 18,6 (estimé) | 103,81 s | — |
| `qwen3-8-flash-next-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | — | 76,19 s | — |
| `Auto-Flash-private` | — | — | — | — | repli sur toute la cascade de ce routeur, sous son titre |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000}}}%%
xychart-beta
    title "Membres de Auto-Pro-private"
    x-axis "du 16/12/2026 au 30/12/2026, un point par jour" ["16/12", "17/12", "18/12", "19/12", "20/12", "21/12", "22/12", "23/12", "24/12", "25/12", "26/12", "27/12", "28/12", "29/12", "30/12"]
    y-axis "membres" 8 --> 14
    line [9, 11, 12, 12, 12, 12, 12, 12, 13, 13, 13, 13, 13, 13, 13]
```

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000}}}%%
xychart-beta
    title "Meilleur membre et médiane de Auto-Pro-private"
    x-axis "du 16/12/2026 au 30/12/2026, un point par jour" ["16/12", "17/12", "18/12", "19/12", "20/12", "21/12", "22/12", "23/12", "24/12", "25/12", "26/12", "27/12", "28/12", "29/12", "30/12"]
    y-axis "indice d'intelligence" 25 --> 60
    line [54, 54, 54, 54, 54, 50, 50, 50, 51, 51, 51, 51, 51, 51, 51]
    line [28, 28, 27.94, 27.94, 27.94, 27.69, 27.69, 27.69, 28.53, 28.53, 28.53, 28.53, 28.53, 28.53, 28.54]
```

La courbe bleue est le meilleur membre, l'orange la médiane des membres qu'une source mesure.

</details>

### `Auto-Flash-private`

- Jumeau privé de : `Auto-Flash`, dont il tient les membres `Private-Data` dans son ordre, pour la clé qui ne doit atteindre que des données privées

| Entrée | Fournisseur | Niveau | Indice | Délai | Remarque |
| --- | --- | --- | --- | --- | --- |
| `qwen3-8-27b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | défaut : non-reasoning | 18,6 (estimé) | 4,69 s | tête, appelée par l'alias |
| `gemini-3-5-flash-lite` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | défaut : minimal | 10,5 (estimé) | 4,68 s | — |
| `gemini-3-1-flash-lite` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | défaut : minimal | 9,1 (estimé) | 3,67 s | — |
| `qwen3-8-27b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 18,6 (estimé) | — | — |
| `qwen4-35b-a3b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 18,6 (estimé) | — | — |
| `qwen3-5-397b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 13,1 (estimé) | — | — |
| `gemma-4-31b-gemini` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | 10,7 (estimé) | — | — |
| `qwen3-6-35b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 8,4 (estimé) | — | — |
| `gemma-4-26b-gemini` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | 5,4 (estimé) | — | — |
| `gemma-4-26b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | 5,4 (estimé) | — | — |
| `gemma-4-26b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 5,4 (estimé) | — | — |
| `gemma-4-26b-a4b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 5,4 (estimé) | — | — |
| `Auto-Flash-Lite-private` | — | — | — | — | repli sur toute la cascade de ce routeur, sous son titre |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000}}}%%
xychart-beta
    title "Membres de Auto-Flash-private"
    x-axis "du 16/12/2026 au 30/12/2026, un point par jour" ["16/12", "17/12", "18/12", "19/12", "20/12", "21/12", "22/12", "23/12", "24/12", "25/12", "26/12", "27/12", "28/12", "29/12", "30/12"]
    y-axis "membres" 10 --> 22
    line [21, 16, 16, 16, 16, 14, 14, 14, 13, 12, 13, 13, 13, 13, 12]
```

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000}}}%%
xychart-beta
    title "Meilleur membre et médiane de Auto-Flash-private"
    x-axis "du 16/12/2026 au 30/12/2026, un point par jour" ["16/12", "17/12", "18/12", "19/12", "20/12", "21/12", "22/12", "23/12", "24/12", "25/12", "26/12", "27/12", "28/12", "29/12", "30/12"]
    y-axis "indice d'intelligence" 0 --> 60
    line [54, 20.08, 20.08, 20.08, 20.08, 19, 19, 19, 18.98, 18.98, 18.98, 18.98, 18.98, 18.98, 18.64]
    line [21.41, 6.02, 6.02, 6.02, 6.02, 8.67, 8.67, 8.67, 9.55, 9.55, 9.55, 9.55, 9.55, 9.55, 9.81]
```

La courbe bleue est le meilleur membre, l'orange la médiane des membres qu'une source mesure.

</details>

### `Auto-Flash-Lite-private`

- Jumeau privé de : `Auto-Flash-Lite`, dont il tient les membres `Private-Data` dans son ordre, pour la clé qui ne doit atteindre que des données privées

| Entrée | Fournisseur | Niveau | Indice | Délai | Remarque |
| --- | --- | --- | --- | --- | --- |
| `llama-4-scout-17b-16e-instruct-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | 0,0 (estimé) | 1,04 s | tête, appelée par l'alias |
| `llama-3-3-70b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | 0,0 (estimé) | 1,68 s | — |
| `qwen3-5-9b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 3,3 (estimé) | — | — |
| `gpt-oss-120b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | défaut : medium | 3,5 (estimé) | — | — |
| `gpt-oss-120b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 3,5 (estimé) | — | — |
| `gpt-oss-20b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | défaut : medium | 0,0 (estimé) | — | — |
| `gpt-oss-20b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 0,0 (estimé) | — | — |
| `phi-4-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 0,0 (estimé) | — | — |
| `qwen2-5-coder-32b-instruct-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — | — | — |
| `mistral-small-3-1-24b-instruct-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — | — | — |
| `llama-3-2-11b-vision-instruct-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — | — | — |
| `mistral-7b-instruct-v0-2-lora-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — | — | — |
| `granite-4-0-h-micro-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | — | — | — |
| `nemotron3-nano-30b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | — | — | — |
| `olala-mini-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | — | — | — |
| `llama-3-3-70b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | — | — | — |
| `qwen3-6-27b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | — | — | — |
| `nemotron3-omni-30b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | — | — | — |
| `mistral-small-3-2-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | — | — | — |
| `gemini-4-helium` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | — | — | — |
| `nemotron-3-5-lightning-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | — | 9,20 s | — |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000}}}%%
xychart-beta
    title "Membres de Auto-Flash-Lite-private"
    x-axis "du 16/12/2026 au 30/12/2026, un point par jour" ["16/12", "17/12", "18/12", "19/12", "20/12", "21/12", "22/12", "23/12", "24/12", "25/12", "26/12", "27/12", "28/12", "29/12", "30/12"]
    y-axis "membres" 15 --> 24
    line [23, 17, 16, 16, 16, 20, 20, 20, 20, 21, 20, 20, 20, 20, 21]
```

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000}}}%%
xychart-beta
    title "Meilleur membre et médiane de Auto-Flash-Lite-private"
    x-axis "du 16/12/2026 au 30/12/2026, un point par jour" ["16/12", "17/12", "18/12", "19/12", "20/12", "21/12", "22/12", "23/12", "24/12", "25/12", "26/12", "27/12", "28/12", "29/12", "30/12"]
    y-axis "indice d'intelligence" 0 --> 25
    line [20, 0, 0, 0, 0, 3.36, 3.36, 3.36, 3.65, 3.65, 3.65, 3.65, 3.65, 3.65, 3.54]
    line [9, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
```

La courbe bleue est le meilleur membre, l'orange la médiane des membres qu'une source mesure.

</details>

### `Auto-Code-private`

- Jumeau privé de : `Auto-Code`, dont il tient les membres `Private-Data` dans son ordre, pour la clé qui ne doit atteindre que des données privées

| Entrée | Fournisseur | Niveau | Indice | Position de code | Délai | Remarque |
| --- | --- | --- | --- | --- | --- | --- |
| `gemini-4-hydrogen` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `xhigh` | 51,0 | 13 % | 51,37 s | tête, appelée par l'alias |
| `gemini-3-8-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `high` | 30,1 (estimé) | 19 % | 15,59 s | — |
| `gemini-3-7-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | — | 30,2 (estimé) | 47 % | — | — |
| `deepseek-v4-1-flash-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 30,8 (estimé) | 30 % (estimé) | — | — |
| `glm-4-7-flash-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | — | 20,3 (estimé) | 46 % (estimé) | — | — |
| `qwen3-8-27b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 18,6 (estimé) | 51 % (estimé) | — | — |
| `qwen3-8-27b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | défaut : xhigh | 18,6 (estimé) | 51 % (estimé) | 103,81 s | — |
| `qwen3-8-27b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | défaut : non-reasoning | 18,6 (estimé) | 51 % (estimé) | 4,69 s | — |
| `qwen3-5-397b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 13,1 (estimé) | 64 % (estimé) | — | — |
| `glm-5-3-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | — | 26,0 | 68 % | 99,96 s | — |
| `gemini-3-6-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `high` | 25,2 (estimé) | 72 % | 11,03 s | — |
| `qwen3-6-35b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 8,4 (estimé) | 75 % (estimé) | — | — |
| `gpt-oss-120b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | 3,5 (estimé) | 87 % | — | — |
| `laguna-xs-2-1-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | — | — | — | — | — |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000}}}%%
xychart-beta
    title "Membres de Auto-Code-private"
    x-axis "du 16/12/2026 au 30/12/2026, un point par jour" ["16/12", "17/12", "18/12", "19/12", "20/12", "21/12", "22/12", "23/12", "24/12", "25/12", "26/12", "27/12", "28/12", "29/12", "30/12"]
    y-axis "membres" 13 --> 15
    line [14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14]
```

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000}}}%%
xychart-beta
    title "Meilleur membre et médiane de Auto-Code-private"
    x-axis "du 16/12/2026 au 30/12/2026, un point par jour" ["16/12", "17/12", "18/12", "19/12", "20/12", "21/12", "22/12", "23/12", "24/12", "25/12", "26/12", "27/12", "28/12", "29/12", "30/12"]
    y-axis "position de code (%)" 0 --> 70
    line [12.79, 13.08, 13.08, 13.08, 13.08, 13.08, 13.08, 13.08, 13.13, 13.13, 13.13, 13.13, 13.13, 13.13, 13.41]
    line [62.45, 62.45, 62.45, 62.45, 62.45, 50.2, 50.2, 50.2, 50.37, 50.37, 50.37, 50.37, 50.37, 50.37, 50.54]
```

La courbe bleue est le meilleur membre, le plus petit chiffre étant le meilleur, l'orange la médiane des membres qu'une source mesure.

</details>

[↑ Retour en haut](#catalogue-de-la-passerelle-litellm)

## Niveaux fixés sans délai mesuré

Une entrée dont le modèle de configuration fixe un `reasoning_effort` et dont aucune source ne donne le délai avant la première réponse : on ne sait pas combien de temps ce niveau prend, l'entrée garde donc l'attente du routeur, et un niveau trop lent serait abandonné au profit du membre suivant.

| Entrée | Niveau fixé |
| --- | --- |
| `nemotron-reasoning-requesty` | `max` |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Entrées à niveau fixé sans délai mesuré"
    x-axis "du 24/11/2026 au 30/12/2026, un point par jour" 1 --> 37
    y-axis "entrées" 0 --> 18
    line [15, 15, 15, 15, 15, 5, 5, 3, 3, 3, 3, 3, 3, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
```

</details>

[↑ Retour en haut](#catalogue-de-la-passerelle-litellm)

## Les fournisseurs

Un fournisseur est celui que lit l'entrée : la clé dont la variable est donnée, ou une passerelle qui n'en demande aucune. Un fournisseur dont la clé n'est pas donnée n'a aucune entrée dans la configuration rendue. La couleur de la pastille est celle du logo du fournisseur, et le générateur dit d'où chacune vient.

Les limites gratuites de chaque fournisseur, avec la page lue et le jour, sont dans [le tableau de ROUTING.md](ROUTING.md#les-limites-gratuites-des-fournisseurs) et additionnées dans [la capacité gratuite](#capacité-gratuite). Celles que le modèle de configuration fixe à une entrée, `rpm`, `tpm` et `rpd`, sont dans le tableau des modèles.

| Fournisseur | Variable de la clé |
| --- | --- |
| ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `Artificial_Intelligence_LiteLLM_Gemini_API_key` |
| ![Groq](https://img.shields.io/badge/Groq-F43E01) | `Artificial_Intelligence_LiteLLM_Groq_API_key` |
| ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | `Artificial_Intelligence_LiteLLM_OpenRouter_API_key` |
| ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `Artificial_Intelligence_LiteLLM_Cloudflare_API_key` |
| ![Z AI](https://img.shields.io/badge/Z%20AI-808080) | `Artificial_Intelligence_LiteLLM_Zai_API_key` |
| ![Requesty](https://img.shields.io/badge/Requesty-1677FF) | `Artificial_Intelligence_LiteLLM_Requesty_API_key` |
| ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | `Artificial_Intelligence_LiteLLM_NVIDIA_API_key` |
| ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) | `Artificial_Intelligence_LiteLLM_Aion_Labs_API_key` |
| ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `Artificial_Intelligence_LiteLLM_Vercel_AI_Gateway_API_key` |
| ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) | `Artificial_Intelligence_LiteLLM_Anthropic_API_key` |
| ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) | `Artificial_Intelligence_LiteLLM_Voyage_AI_API_key` |
| ![AxForge](https://img.shields.io/badge/AxForge-808080) | `Artificial_Intelligence_LiteLLM_AxForge_API_key` |
| ![Synap](https://img.shields.io/badge/Synap-050608) | `Artificial_Intelligence_LiteLLM_Synap_API_key` |
| ![BazaarLink](https://img.shields.io/badge/BazaarLink-000000) | `Artificial_Intelligence_LiteLLM_BazaarLink_API_key` |
| ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | `Artificial_Intelligence_LiteLLM_MegaNova_API_key` |
| ![Typhoon](https://img.shields.io/badge/Typhoon-726BDF) | `Artificial_Intelligence_LiteLLM_Typhoon_API_key` |
| ![Moondream](https://img.shields.io/badge/Moondream-000000) | `Artificial_Intelligence_LiteLLM_Moondream_API_key` |
| ![SEA-LION](https://img.shields.io/badge/SEA--LION-00004A) | `Artificial_Intelligence_LiteLLM_SEA_LION_API_key` |
| ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | `Artificial_Intelligence_LiteLLM_Inpherio_API_key` |
| ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | sans clé |
| ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | sans clé |
| ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | sans clé |

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Fournisseurs"
    x-axis "du 13/09/2026 au 30/12/2026, un point par jour" 1 --> 109
    y-axis "fournisseurs" 4 --> 24
    line [7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 12, 12, 13, 15, 16, 16, 16, 16, 16, 16, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22]
```

</details>

### ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Gemini_API_key`
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Code-Agent`, `Auto-STT`, `Auto-TTS`, `Auto-Decision`, `Auto-Pro-private`, `Auto-Flash-private`, `Auto-Flash-Lite-private`, `Auto-Code-private`

### ![Groq](https://img.shields.io/badge/Groq-F43E01)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Groq_API_key`
- Routeurs où il figure : `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Code-Agent`, `Auto-STT`

### ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_OpenRouter_API_key`
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Decision`

### ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Cloudflare_API_key`
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Code-Agent`, `Auto-Decision`, `Auto-Extraction`, `Auto-Image`, `Auto-Pro-private`, `Auto-Flash-private`, `Auto-Flash-Lite-private`, `Auto-Code-private`

### ![Z AI](https://img.shields.io/badge/Z%20AI-808080)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Zai_API_key`
- Routeurs où il figure : `Auto-Code`, `Auto-Code-Agent`

### ![Requesty](https://img.shields.io/badge/Requesty-1677FF)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Requesty_API_key`
- Routeurs où il figure : `Auto-Flash`, `Auto-Flash-Lite`

### ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_NVIDIA_API_key`
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Code-Agent`

### ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Aion_Labs_API_key`
- Routeurs où il figure : `Auto-Fiction`

### ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Vercel_AI_Gateway_API_key`
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Decision`, `Auto-Rerank`, `Auto-Image`, `Auto-Image-Edit`

### ![Anthropic](https://img.shields.io/badge/Anthropic-D97757)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Anthropic_API_key`
- Routeurs où il figure : `Auto-Paid`

### ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Voyage_AI_API_key`
- Routeurs où il figure : `Auto-Rerank`

### ![AxForge](https://img.shields.io/badge/AxForge-808080)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_AxForge_API_key`
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Code-Agent`, `Auto-Rerank`, `Auto-Pro-private`, `Auto-Flash-private`, `Auto-Flash-Lite-private`, `Auto-Code-private`

### ![Synap](https://img.shields.io/badge/Synap-050608)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Synap_API_key`
- Routeurs où il figure : `Auto-Flash-Lite`, `Auto-Code`, `Auto-Code-Agent`

### ![BazaarLink](https://img.shields.io/badge/BazaarLink-000000)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_BazaarLink_API_key`
- Routeurs où il figure : `Auto-Flash-Lite`

### ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_MegaNova_API_key`
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash-Lite`, `Auto-STT`, `Auto-Fiction`

### ![Typhoon](https://img.shields.io/badge/Typhoon-726BDF)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Typhoon_API_key`
- Routeurs où il figure : —

### ![Moondream](https://img.shields.io/badge/Moondream-000000)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Moondream_API_key`
- Routeurs où il figure : —

### ![SEA-LION](https://img.shields.io/badge/SEA--LION-00004A)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_SEA_LION_API_key`
- Routeurs où il figure : —

### ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B)

- Variable de la clé : `Artificial_Intelligence_LiteLLM_Inpherio_API_key`
- Routeurs où il figure : `Auto-Flash-Lite`

### ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00)

- Variable de la clé : aucune, il est sans clé
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`

### ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C)

- Variable de la clé : aucune, il est sans clé
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Image`, `Auto-Pro-private`, `Auto-Flash-private`, `Auto-Flash-Lite-private`, `Auto-Code-private`

### ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E)

- Variable de la clé : aucune, il est sans clé
- Routeurs où il figure : `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code`, `Auto-Image`

[↑ Retour en haut](#catalogue-de-la-passerelle-litellm)

## Les modèles

Une ligne par entrée de la liste des modèles, dans l'ordre du modèle. La fenêtre de contexte et la réponse la plus longue sont celles que le fournisseur sert, `model_info.max_input_tokens` et `model_info.max_output_tokens`. Le niveau est le `reasoning_effort` que le modèle fixe, sinon celui auquel les contrats disent que le fournisseur appelle l'entrée par défaut. `rpm`, `tpm` et `rpd` sont les limites que le modèle de configuration pose à l'entrée, `litellm_params.rpm`, `tpm` et `rpd` : des requêtes par minute, des jetons par minute et des requêtes par jour, que LiteLLM applique à l'entrée. Un tiret veut dire qu'aucune source ne donne la valeur, ou que le modèle de configuration n'en fixe aucune : les limites d'un fournisseur entier sont dans [le tableau de ROUTING.md](ROUTING.md#les-limites-gratuites-des-fournisseurs). Les scores d'Artificial Analysis, d'Epoch AI et de LMArena sont dans la section qui suit.

<details>
<summary>Le tableau des modèles (629 entrées)</summary>

| Entrée | Fournisseur | Type | Groupes | Routeurs | Niveau | Contexte | Sortie max | rpm | tpm | rpd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `gemini-4-hydrogen` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | chat | `LLM`, `Private-Data`, `Code-Agent` | `Auto-Pro`, `Auto-Code`, `Auto-Code-Agent`, `Auto-Pro-private`, `Auto-Code-private` | `xhigh` | 1 048 576 | 65 536 | 5 | 250 000 | 20 |
| `gemini-3-8-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | chat | `LLM`, `Private-Data`, `Code-Agent` | `Auto-Pro`, `Auto-Code`, `Auto-Code-Agent`, `Auto-Pro-private`, `Auto-Code-private` | `high` | 1 048 576 | 65 536 | 5 | 250 000 | 20 |
| `gemini-3-7-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | chat | `LLM`, `Private-Data`, `Code-Agent` | `Auto-Pro`, `Auto-Code`, `Auto-Code-Agent`, `Auto-Pro-private`, `Auto-Code-private` | — | 1 048 576 | 65 536 | — | — | — |
| `gemini-3-6-flash` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | chat | `LLM`, `Private-Data`, `Code-Agent` | `Auto-Pro`, `Auto-Code`, `Auto-Code-Agent`, `Auto-Pro-private`, `Auto-Code-private` | `high` | 1 048 576 | 65 536 | 5 | 250 000 | 20 |
| `gemini-3-5-flash-lite` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | chat | `LLM`, `Private-Data` | `Auto-Flash`, `Auto-Flash-private` | défaut : minimal | 1 048 576 | 65 536 | 15 | 250 000 | 500 |
| `gemini-3-1-flash-lite` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | chat | `LLM`, `Private-Data` | `Auto-Flash`, `Auto-Flash-private` | défaut : minimal | 1 048 576 | 65 536 | 15 | 250 000 | 500 |
| `gemini-3-flash-preview` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | chat | `LLM`, `Private-Data` | `Auto-Pro`, `Auto-Pro-private` | `high` | 1 048 576 | 65 536 | 5 | 250 000 | 20 |
| `gemma-4-31b-gemini` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | chat | `LLM`, `Private-Data` | `Auto-Flash`, `Auto-Flash-private` | — | 262 144 | — | 30 | 16 000 | 14 400 |
| `gemma-4-26b-gemini` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | chat | `LLM`, `Private-Data` | `Auto-Flash`, `Auto-Flash-private` | — | 262 144 | — | 30 | 16 000 | 14 400 |
| `gemini-flash-latest` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | chat | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-flash-lite-latest` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | chat | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-helium` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | chat | `LLM`, `Private-Data` | `Auto-Pro`, `Auto-Pro-private` | — | 1 048 576 | 65 536 | — | — | — |
| `gemini-4-helium` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 1 048 576 | 65 536 | — | — | — |
| `gemini-decision-1` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `evaluation` | `Decisions`, `Private-Data` | `Auto-Decision` | — | — | — | — | — | — |
| `gemini-decision-2` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `evaluation` | `Decisions`, `Private-Data` | `Auto-Decision` | — | — | — | — | — | — |
| `gemini-3-8-live` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-3-8-live-extended-thinking` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-3-1-flash-live-preview` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-3-5-live-translate-preview` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-2-5-flash-native-audio-preview-12-2025` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-3-5-transcribe-live` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-robotics-er-2-streaming-preview` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-4-live` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-4-live-translate` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-transcribe-live-1-gemini` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-live-1` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `realtime` | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-embedding-2` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | 100 | 30 000 | 1 000 |
| `gemini-embedding-001-gemini` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `gemini-3-8-flash-tts` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `audio_speech` | `TTS`, `Private-Data` | `Auto-TTS` | — | — | — | 3 | 10 000 | 10 |
| `gemini-3-8-flash-lite-tts` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `audio_speech` | `TTS`, `Private-Data` | `Auto-TTS` | — | — | — | 3 | 10 000 | 10 |
| `gemini-2-5-flash-preview-tts` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `audio_speech` | `TTS`, `Private-Data` | `Auto-TTS` | — | — | — | — | — | — |
| `gemini-3-1-flash-tts-preview` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `audio_speech` | `TTS`, `Private-Data` | `Auto-TTS` | — | — | — | — | — | — |
| `gemini-3-5-transcribe` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `audio_transcription` | `STT`, `Private-Data` | `Auto-STT` | — | — | — | 3 | 10 000 | 25 |
| `gemini-transcribe-1-gemini` | ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3186FF) | `audio_transcription` | `STT`, `Private-Data` | `Auto-STT` | — | — | — | — | — | — |
| `gpt-oss-120b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | défaut : medium | 131 072 | 65 536 | 30 | 8 000 | 1 000 |
| `gpt-oss-20b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | défaut : medium | 131 072 | 65 536 | 30 | 8 000 | 1 000 |
| `qwen3-8-27b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | chat | `LLM`, `Public-Data-Only`, `Code-Agent` | `Auto-Flash`, `Auto-Code`, `Auto-Code-Agent` | défaut : non-reasoning | 131 072 | 16 384 | 30 | 8 000 | 1 000 |
| `llama-prompt-guard-2-22m-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | `moderation` | `Moderation`, `Public-Data-Only` | — | — | — | — | 30 | 15 000 | 14 400 |
| `llama-prompt-guard-2-86m-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | `moderation` | `Moderation`, `Public-Data-Only` | — | — | — | — | 30 | 15 000 | 14 400 |
| `gpt-oss-safeguard-20b-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | chat | `LLM`, `Public-Data-Only` | — | — | 131 072 | 65 536 | 3 | 2 000 | 1 000 |
| `whisper-large-v3-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | `audio_transcription` | `STT`, `Public-Data-Only` | `Auto-STT` | — | — | — | 20 | — | 2 000 |
| `whisper-large-v3-turbo-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | `audio_transcription` | `STT`, `Public-Data-Only` | `Auto-STT` | — | — | — | 20 | — | 2 000 |
| `orpheus-v1-english-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | `audio_speech` | `TTS`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `orpheus-arabic-saudi-groq` | ![Groq](https://img.shields.io/badge/Groq-F43E01) | `audio_speech` | `TTS`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemotron-ultra-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | `high` | 1 000 000 | 65 536 | — | — | — |
| `nemotron-reasoning-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 256 000 | 65 536 | — | — | — |
| `nemotron-lightning-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 000 000 | 65 536 | — | — | — |
| `nemotron-super-vl-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 000 000 | 131 072 | — | — | — |
| `gemma-4-31b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 32 768 | — | — | — |
| `gemma-4-26b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 32 768 | — | — | — |
| `openrouter-auto-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | — | — | — | — | — |
| `lfm-3-1-7b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 8 192 | — | — | — |
| `flint-v1-1-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 235 929 | — | — | — |
| `toolcall-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | chat | `LLM`, `Public-Data-Only` | — | — | 1 000 000 | 900 000 | — | — | — |
| `flint-latest-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 235 929 | — | — | — |
| `glm-5-3-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 1 048 576 | 943 718 | — | — | — |
| `glm-latest-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 943 718 | — | — | — |
| `intellect-4-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 131 072 | — | — | — |
| `particle-1-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 943 718 | — | — | — |
| `lingdt-decision-fast-1-0-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `pplx-decider-flash-v1-3-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `pplx-decider-v1-3-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `span-01-lite-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `pplx-decider-flash-latest-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `pplx-decider-latest-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `raven-1-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `nemotron-3-5-embed-8b-free` | ![OpenRouter](https://img.shields.io/badge/OpenRouter-7624F4) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `gpt-oss-120b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | défaut : medium | 128 000 | — | — | — | — |
| `gpt-oss-20b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | défaut : medium | 128 000 | — | — | — | — |
| `gemma-4-26b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | chat | `LLM`, `Private-Data` | `Auto-Flash`, `Auto-Flash-private` | — | 256 000 | — | — | — | — |
| `llama-3-3-70b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 24 000 | — | — | — | — |
| `glm-4-7-flash-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | chat | `LLM`, `Private-Data`, `Code-Agent` | `Auto-Code`, `Auto-Code-Agent`, `Auto-Code-private` | — | 131 072 | — | — | — | — |
| `phonellm-mini-alpha-2-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | chat | `LLM`, `Private-Data` | — | — | 262 140 | — | — | — | — |
| `gemma-sea-lion-v4-27b-it-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | chat | `LLM`, `Private-Data` | — | — | 128 000 | — | — | — | — |
| `clef-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `evaluation` | `Decisions`, `Private-Data` | `Auto-Decision` | — | — | — | — | — | — |
| `clef-omni-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `evaluation` | `Decisions`, `Private-Data` | `Auto-Decision` | — | — | — | — | — | — |
| `clef-flash-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `evaluation` | `Decisions`, `Private-Data` | `Auto-Decision` | — | — | — | — | — | — |
| `clef-2-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `evaluation` | `Decisions`, `Private-Data` | `Auto-Decision` | — | — | — | — | — | — |
| `clairic-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `extraction` | `Extraction`, `Private-Data` | `Auto-Extraction` | — | — | — | — | — | — |
| `clairic-flash-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `extraction` | `Extraction`, `Private-Data` | `Auto-Extraction` | — | — | — | — | — | — |
| `granite-4-0-h-micro-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 131 000 | — | — | — | — |
| `llama-3-2-11b-vision-instruct-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 128 000 | — | — | — | — |
| `llama-4-scout-17b-16e-instruct-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 131 000 | — | — | — | — |
| `mistral-7b-instruct-v0-2-lora-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 15 000 | — | — | — | — |
| `mistral-small-3-1-24b-instruct-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 128 000 | — | — | — | — |
| `qwen2-5-coder-32b-instruct-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 32 768 | — | — | — | — |
| `qwen3-8-27b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | chat | `LLM`, `Private-Data`, `Code-Agent` | `Auto-Pro`, `Auto-Code`, `Auto-Code-Agent`, `Auto-Pro-private`, `Auto-Code-private` | défaut : xhigh | 262 144 | — | — | — | — |
| `flux-1-schnell-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `image_generation` | `Images`, `Private-Data` | `Auto-Image` | — | — | — | — | — | — |
| `flux-2-dev-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `image_generation` | `Images`, `Private-Data` | `Auto-Image` | — | — | — | — | — | — |
| `flux-2-klein-4b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `image_generation` | `Images`, `Private-Data` | `Auto-Image` | — | — | — | — | — | — |
| `flux-2-klein-9b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `image_generation` | `Images`, `Private-Data` | `Auto-Image` | — | — | — | — | — | — |
| `lucid-origin-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `image_generation` | `Images`, `Private-Data` | `Auto-Image` | — | — | — | — | — | — |
| `phoenix-1-0-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `image_generation` | `Images`, `Private-Data` | `Auto-Image` | — | — | — | — | — | — |
| `bge-m3-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `embeddinggemma-2-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `qwen3-embedding-0-6b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `plamo-embedding-1b-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `bge-small-en-v1-5-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `bge-base-en-v1-5-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `bge-large-en-v1-5-cloudflare` | ![Cloudflare Workers AI](https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220) | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `glm-4-7-flash-zai` | ![Z AI](https://img.shields.io/badge/Z%20AI-808080) | chat | `LLM`, `Public-Data-Only`, `Code-Agent` | `Auto-Code`, `Auto-Code-Agent` | — | 200 000 | 128 000 | — | — | — |
| `glm-4-5-flash-zai` | ![Z AI](https://img.shields.io/badge/Z%20AI-808080) | chat | `LLM`, `Public-Data-Only`, `Code-Agent` | `Auto-Code`, `Auto-Code-Agent` | — | 128 000 | 96 000 | — | — | — |
| `glm-4-6v-flash-zai` | ![Z AI](https://img.shields.io/badge/Z%20AI-808080) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemotron-reasoning-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 256 000 | 65 536 | — | — | — |
| `nemotron-lightning-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 000 000 | 65 000 | — | — | — |
| `nemotron-super-vl-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 000 000 | 131 072 | — | — | — |
| `glyph-cluster-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 256 000 | 256 000 | — | — | — |
| `kilo-auto-free` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 256 000 | 32 768 | — | — | — |
| `kilo-openrouter-free` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 200 000 | — | — | — | — |
| `flint-v1-1-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 235 929 | — | — | — |
| `toolcall-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | chat | `LLM`, `Public-Data-Only` | — | — | 1 000 000 | 900 000 | — | — | — |
| `solar-mini-4-5-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 524 288 | 131 072 | — | — | — |
| `flint-latest-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 235 929 | — | — | — |
| `lfm-3-1-7b-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 8 192 | — | — | — |
| `intellect-4-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 131 072 | — | — | — |
| `beam-contributor-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 131 072 | — | — | — |
| `particle-1-kilo` | ![Kilo Gateway](https://img.shields.io/badge/Kilo%20Gateway-FFDD00) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 943 718 | — | — | — |
| `deepseek-v4-1-flash-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | `Auto-Pro`, `Auto-Code`, `Auto-Pro-private`, `Auto-Code-private` | — | 1 048 576 | 262 144 | — | — | — |
| `qwen3-5-397b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | `Auto-Flash`, `Auto-Code`, `Auto-Flash-private`, `Auto-Code-private` | — | 262 144 | 262 144 | — | — | — |
| `gpt-oss-120b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Code`, `Auto-Flash-Lite-private`, `Auto-Code-private` | — | 131 072 | 131 072 | — | — | — |
| `qwen3-8-27b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | `Auto-Flash`, `Auto-Code`, `Auto-Flash-private`, `Auto-Code-private` | — | 262 144 | 262 144 | — | — | — |
| `qwen3-6-35b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | `Auto-Flash`, `Auto-Code`, `Auto-Flash-private`, `Auto-Code-private` | — | 262 144 | 65 536 | — | — | — |
| `nemotron3-omni-30b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 131 072 | 65 536 | — | — | — |
| `mistral-small-3-2-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 131 072 | 131 072 | — | — | — |
| `gpt-oss-20b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 131 072 | 65 536 | — | — | — |
| `gemma-4-26b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | `Auto-Flash`, `Auto-Flash-private` | — | 262 144 | 65 536 | — | — | — |
| `nemotron3-nano-30b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 262 144 | 65 536 | — | — | — |
| `qwen3-5-9b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 262 144 | 65 536 | — | — | — |
| `olala-mini-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 32 768 | 16 384 | — | — | — |
| `laguna-xs-2-1-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | `Auto-Code`, `Auto-Code-private` | — | 131 072 | 65 536 | — | — | — |
| `llama-3-3-70b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 131 072 | 131 072 | — | — | — |
| `qwen3-6-27b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | 262 144 | 262 144 | — | — | — |
| `olala-summarise-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | — | — | 32 768 | 16 384 | — | — | — |
| `olala-translate-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | — | — | 8 192 | 8 192 | — | — | — |
| `qwen3-vl-30b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | — | — | 32 768 | 16 384 | — | — | — |
| `qwen2-5-vl-72b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | — | — | 32 768 | 32 768 | — | — | — |
| `qwen3guard-gen-0-6b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | — | — | 32 768 | 16 384 | — | — | — |
| `qwen3guard-gen-8b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | chat | `LLM`, `Private-Data` | — | — | 32 768 | 16 384 | — | — | — |
| `bge-m3-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `bge-multilingual-gemma2-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `qwen3-embedding-8b-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `whisper-large-v3-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | `audio_transcription` | `STT`, `Private-Data` | — | — | — | — | — | — | — |
| `whisper-large-v3-turbo-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | `audio_transcription` | `STT`, `Private-Data` | — | — | — | — | — | — | — |
| `nvr-tts-en-us-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `nvr-tts-es-es-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `nvr-tts-it-it-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `nvr-tts-de-de-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | `audio_speech` | `TTS`, `Private-Data` | — | — | — | — | — | — | — |
| `stable-diffusion-xl-base-ovh` | ![OVHcloud AI Endpoints](https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C) | `image_generation` | `Images`, `Private-Data` | `Auto-Image` | — | — | — | — | — | — |
| `nemotron-ultra-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | `max` | 1 048 576 | 65 536 | — | — | — |
| `nemotron-reasoning-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | `max` | 131 072 | 20 480 | — | — | — |
| `nemotron-lightning-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 65 536 | — | — | — |
| `gemma-4-31b-requesty` | ![Requesty](https://img.shields.io/badge/Requesty-1677FF) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | `high` | 262 144 | 8 192 | — | — | — |
| `kimi-k3-1-pro-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only`, `Code-Agent` | `Auto-Pro`, `Auto-Code`, `Auto-Code-Agent` | — | 1 048 576 | — | — | — | — |
| `nemotron-ultra-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 048 576 | — | — | — | — |
| `nemotron-reasoning-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | — | — | — | — |
| `nemotron-lightning-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | — | — | — | — |
| `nemotron-super-vl-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 048 576 | — | — | — | — |
| `nemotron-bolt-e4b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 65 536 | — | — | — | — |
| `glm-5-3-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only`, `Code-Agent` | `Auto-Pro`, `Auto-Code`, `Auto-Code-Agent` | défaut : max | — | — | — | — | — |
| `minimax-m3-1-flash-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only`, `Code-Agent` | `Auto-Pro`, `Auto-Code`, `Auto-Code-Agent` | — | 1 000 000 | — | — | — | — |
| `step-5-preview-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only`, `Code-Agent` | `Auto-Pro`, `Auto-Code`, `Auto-Code-Agent` | — | 1 000 000 | 1 000 000 | — | — | — |
| `laguna-xs-2-1-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only`, `Code-Agent` | `Auto-Code`, `Auto-Code-Agent` | — | 262 144 | — | — | — | — |
| `gemma-3-12b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | — | — | — | — | — |
| `gemma-3-4b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | — | — | — | — | — |
| `cosmos-reason2-8b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `ising-calibration-1-5-31b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `riva-translate-4b-instruct-v2-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemoguard-topic-control-8b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemotron-safety-guard-8b-v3-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `inkling-2-small-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | — | — | — | — | — |
| `gliner2-pii-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `inkling-2-mini-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | — | — | — | — | — |
| `qwen4-35b-a3b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | — | — | — | — | — |
| `embed-qa-4-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemoretriever-1b-vlm-embed-v1-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nv-embedqa-1b-v1-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemotron-3-5-embed-1b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemotron-3-5-embed-8b-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nv-embedqa-mistral-7b-v2-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `arctic-embed-l-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nvclip-nvidia` | ![NVIDIA](https://img.shields.io/badge/NVIDIA-76B900) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `qwen3-8-27b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | chat | `LLM`, `Private-Data`, `Code-Agent` | `Auto-Flash`, `Auto-Code`, `Auto-Code-Agent`, `Auto-Flash-private`, `Auto-Code-private` | défaut : non-reasoning | 262 144 | 65 536 | — | — | — |
| `qwen3-8-flash-next-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | chat | `LLM`, `Private-Data` | `Auto-Pro`, `Auto-Pro-private` | — | 500 000 | 65 536 | — | — | — |
| `glm-5-3-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | chat | `LLM`, `Private-Data`, `Code-Agent` | `Auto-Pro`, `Auto-Code`, `Auto-Code-Agent`, `Auto-Pro-private`, `Auto-Code-private` | — | 500 000 | 65 536 | — | — | — |
| `mimo-v2-6-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | chat | `LLM`, `Private-Data` | `Auto-Pro`, `Auto-Pro-private` | — | 262 144 | 65 536 | — | — | — |
| `gemma-4-26b-a4b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | chat | `LLM`, `Private-Data` | `Auto-Flash`, `Auto-Flash-private` | — | — | — | — | — | — |
| `inkling-2-mini-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | chat | `LLM`, `Private-Data` | `Auto-Pro`, `Auto-Pro-private` | — | — | — | — | — | — |
| `nemotron-3-5-lightning-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | — | — | — | — | — |
| `phi-4-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | chat | `LLM`, `Private-Data` | `Auto-Flash-Lite`, `Auto-Flash-Lite-private` | — | — | — | — | — | — |
| `qwen3-embedding-0-6b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | `embedding` | `Embeddings`, `Private-Data` | — | — | — | — | — | — | — |
| `qwen4-35b-a3b-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | chat | `LLM`, `Private-Data` | `Auto-Flash`, `Auto-Flash-private` | — | — | — | — | — | — |
| `ovisocr3-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | chat | `LLM`, `Private-Data` | — | — | — | — | — | — | — |
| `deepseek-v4-1-flash-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | chat | `LLM`, `Private-Data` | `Auto-Pro`, `Auto-Pro-private` | — | — | — | — | — | — |
| `bge-reranker-v2-m3-axforge` | ![AxForge](https://img.shields.io/badge/AxForge-808080) | `rerank` | `Rerank`, `Private-Data` | `Auto-Rerank` | — | — | — | — | — | — |
| `qwen3-coder-30b-synap` | ![Synap](https://img.shields.io/badge/Synap-050608) | chat | `LLM`, `Public-Data-Only`, `Code-Agent` | `Auto-Flash-Lite`, `Auto-Code`, `Auto-Code-Agent` | — | 131 072 | 4 096 | — | — | — |
| `deepseek-flash-bazaarlink` | ![BazaarLink](https://img.shields.io/badge/BazaarLink-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | — | — | — | — |
| `qwen3-7-flash-bazaarlink` | ![BazaarLink](https://img.shields.io/badge/BazaarLink-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 000 000 | — | — | — | — |
| `nemotron-lightning-bazaarlink` | ![BazaarLink](https://img.shields.io/badge/BazaarLink-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 000 000 | — | — | — | — |
| `glyph-cluster-bazaarlink` | ![BazaarLink](https://img.shields.io/badge/BazaarLink-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 256 000 | — | — | — | — |
| `beam-contributor-bazaarlink` | ![BazaarLink](https://img.shields.io/badge/BazaarLink-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | — | — | — | — |
| `sapphira-l3-3-70b-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | chat | `Fiction`, `Public-Data-Only` | `Auto-Fiction` | — | 65 536 | — | — | — | — |
| `l3-3-ms-nevoria-70b-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | chat | `Fiction`, `Public-Data-Only` | `Auto-Fiction` | — | 65 536 | — | — | — | — |
| `l3-70b-euryale-v2-1-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | chat | `Fiction`, `Public-Data-Only` | `Auto-Fiction` | — | 8 192 | — | — | — | — |
| `mn-violet-lotus-12b-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | chat | `Fiction`, `Public-Data-Only` | `Auto-Fiction` | — | 65 536 | — | — | — | — |
| `l3-8b-stheno-v3-2-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | chat | `Fiction`, `Public-Data-Only` | `Auto-Fiction` | — | 8 192 | — | — | — | — |
| `manta-flash-1-0-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | chat | `Fiction`, `Public-Data-Only` | `Auto-Fiction` | — | 16 384 | — | — | — | — |
| `manta-mini-1-0-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | chat | `Fiction`, `Public-Data-Only` | `Auto-Fiction` | — | 8 192 | — | — | — | — |
| `mistral-small-3-2-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 8 192 | — | — | — | — |
| `qwen3-embedding-8b-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `manta-pro-1-0-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | chat | `Fiction`, `Public-Data-Only` | `Auto-Fiction` | — | 65 536 | — | — | — | — |
| `glm-4-7-flash-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 131 072 | — | — | — | — |
| `faster-whisper-large-v3-meganova` | ![MegaNova](https://img.shields.io/badge/MegaNova-4D5EF6) | `audio_transcription` | `STT`, `Public-Data-Only` | `Auto-STT` | — | — | — | — | — | — |
| `typhoon-v2-5-30b-a3b-instruct-typhoon` | ![Typhoon](https://img.shields.io/badge/Typhoon-726BDF) | chat | `LLM`, `Public-Data-Only` | — | — | 131 072 | — | — | — | — |
| `typhoon-ocr-typhoon` | ![Typhoon](https://img.shields.io/badge/Typhoon-726BDF) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `typhoon-ocr-v1-5-typhoon` | ![Typhoon](https://img.shields.io/badge/Typhoon-726BDF) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `typhoon-ocr-preview-typhoon` | ![Typhoon](https://img.shields.io/badge/Typhoon-726BDF) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `typhoon-asr-realtime-typhoon` | ![Typhoon](https://img.shields.io/badge/Typhoon-726BDF) | `audio_transcription` | `STT`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `moondream3-preview-moondream` | ![Moondream](https://img.shields.io/badge/Moondream-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 32 000 | 4 096 | — | — | — |
| `qwen-sea-lion-v4-5-27b-it-sea-lion` | ![SEA-LION](https://img.shields.io/badge/SEA--LION-00004A) | chat | `LLM`, `Public-Data-Only` | — | — | 262 144 | — | — | — | — |
| `gemma-sea-lion-v4-27b-it-sea-lion` | ![SEA-LION](https://img.shields.io/badge/SEA--LION-00004A) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `nemotron-sea-lion-v4-8-120b-a12b-sea-lion` | ![SEA-LION](https://img.shields.io/badge/SEA--LION-00004A) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `qwen-sea-lion-v5-27b-sea-lion` | ![SEA-LION](https://img.shields.io/badge/SEA--LION-00004A) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `qwen-sea-lion-v5-397b-a17b-plus-nvfp4-sea-lion` | ![SEA-LION](https://img.shields.io/badge/SEA--LION-00004A) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `sea-lion-modernbert-embedding-600m-sea-lion` | ![SEA-LION](https://img.shields.io/badge/SEA--LION-00004A) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `bge-m3-sea-lion` | ![SEA-LION](https://img.shields.io/badge/SEA--LION-00004A) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `sea-lion-e5-embedding-600m-sea-lion` | ![SEA-LION](https://img.shields.io/badge/SEA--LION-00004A) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `sea-lion-modernbert-embedding-300m-sea-lion` | ![SEA-LION](https://img.shields.io/badge/SEA--LION-00004A) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `sea-guard-sea-lion` | ![SEA-LION](https://img.shields.io/badge/SEA--LION-00004A) | `moderation` | `Moderation`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `gemma-sea-lion-guard-v2-31b-sea-lion` | ![SEA-LION](https://img.shields.io/badge/SEA--LION-00004A) | `moderation` | `Moderation`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `falcon3-1b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 8 192 | 400 | — | — | — |
| `llama3-2-1b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 131 072 | 400 | — | — | — |
| `qwen2-5-0-5b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 32 768 | 400 | — | — | — |
| `qwen3-5-0-8b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 600 | — | — | — |
| `qwen3-0-6b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 40 960 | 400 | — | — | — |
| `smollm2-360m-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 8 192 | 400 | — | — | — |
| `gemma4-e4b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 131 072 | 1 000 | — | — | — |
| `deepseek-coder-1-3b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 16 384 | 400 | — | — | — |
| `gemma3-1b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 32 768 | 400 | — | — | — |
| `qwen2-5-coder-1-5b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 32 768 | 400 | — | — | — |
| `qwen3-1-7b-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 40 960 | 400 | — | — | — |
| `all-minilm-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `embeddinggemma-2-270m-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `granite-embedding-30m-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `bge-m3-latest-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `mxbai-embed-large-latest-inpherio` | ![Inpherio](https://img.shields.io/badge/Inpherio-FFC24B) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `aion-3-5-aion-labs` | ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) | chat | `Fiction`, `Private-Data` | `Auto-Fiction` | — | 262 144 | 32 768 | — | — | — |
| `aion-3-5-mini-aion-labs` | ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) | chat | `Fiction`, `Private-Data` | `Auto-Fiction` | — | 262 144 | 32 768 | — | — | — |
| `aion-rp-llama-3-1-8b-aion-labs` | ![Aion Labs](https://img.shields.io/badge/Aion%20Labs-061929) | chat | `Fiction`, `Private-Data` | `Auto-Fiction` | — | 32 768 | 32 768 | — | — | — |
| `voyage-4-large-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-4-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-4-lite-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-code-4-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-finance-2-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-law-2-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-context-4-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-multimodal-3-5-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-multimodal-3-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `rerank-3-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) | `rerank` | `Rerank`, `Public-Data-Only` | `Auto-Rerank` | — | — | — | — | — | — |
| `rerank-3-lite-voyage` | ![Voyage AI](https://img.shields.io/badge/Voyage%20AI-012E33) | `rerank` | `Rerank`, `Public-Data-Only` | `Auto-Rerank` | — | — | — | — | — | — |
| `muse-spark-open-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 1 048 576 | 1 048 576 | — | — | — |
| `inkling-2-small-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 1 048 576 | 131 072 | — | — | — |
| `mimo-v2-6-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 1 048 576 | 131 072 | — | — | — |
| `ling-3-1-flash-1019-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 000 000 | 262 144 | — | — | — |
| `gpt-5-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-4-nano-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 400 000 | 128 000 | — | — | — |
| `qwen3-6-plus-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 1 000 000 | 64 000 | — | — | — |
| `qwen3-5-plus-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 000 000 | 64 000 | — | — | — |
| `qwen3-5-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 000 000 | 64 000 | — | — | — |
| `qwen3-6-35b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 65 536 | — | — | — |
| `deepseek-v3-2-thinking-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 128 000 | 8 000 | — | — | — |
| `deepseek-v3-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 163 840 | 128 000 | — | — | — |
| `glm-4-7-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 200 000 | 120 000 | — | — | — |
| `mistral-medium-3-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 256 000 | — | — | — |
| `gemini-2-5-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 000 000 | 65 535 | — | — | — |
| `gpt-oss-120b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 131 072 | 131 072 | — | — | — |
| `gpt-oss-20b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 131 072 | 8 192 | — | — | — |
| `gemini-2-5-flash-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 65 535 | — | — | — |
| `gemma-4-26b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 262 144 | 131 072 | — | — | — |
| `nemotron-ultra-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 000 000 | 65 000 | — | — | — |
| `nemotron-super-vl-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 048 576 | 1 048 576 | — | — | — |
| `nemotron-lightning-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 000 000 | 65 000 | — | — | — |
| `minimax-m3-1-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 1 000 000 | 524 288 | — | — | — |
| `llama-4-scout-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 8 192 | — | — | — |
| `llama-3-3-70b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 8 192 | — | — | — |
| `qwen-3-14b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 40 960 | 16 384 | — | — | — |
| `qwen-3-30b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 40 960 | 16 384 | — | — | — |
| `qwen-3-32b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 8 192 | — | — | — |
| `qwen3-coder-30b-a3b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 8 192 | — | — | — |
| `qwen3-coder-next-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 256 000 | 256 000 | — | — | — |
| `qwen3-next-80b-a3b-instruct-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 262 144 | 32 768 | — | — | — |
| `qwen3-vl-instruct-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 262 144 | — | — | — |
| `qwen3-6-27b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 256 000 | 256 000 | — | — | — |
| `qwen3-7-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 991 000 | 64 000 | — | — | — |
| `qwen3-8-omni-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 000 000 | 131 072 | — | — | — |
| `nova-2-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 000 000 | 1 000 000 | — | — | — |
| `nova-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 300 000 | 8 192 | — | — | — |
| `nova-micro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 8 192 | — | — | — |
| `nova-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 300 000 | 8 192 | — | — | — |
| `seed-2-1-turbo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 262 144 | — | — | — |
| `apex-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 131 072 | — | — | — |
| `command-a-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 256 000 | 8 000 | — | — | — |
| `deepseek-r1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 8 192 | — | — | — |
| `glimpse-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 220 000 | 4 096 | — | — | — |
| `ling-3-0-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 256 000 | 32 000 | — | — | — |
| `ling-3-0-flash-fin-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 256 000 | 32 000 | — | — | — |
| `ling-3-0-flash-sante-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 256 000 | 32 000 | — | — | — |
| `ling-3-0-flash-vl-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 256 000 | 32 000 | — | — | — |
| `schematron-v2-small-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 128 000 | 4 096 | — | — | — |
| `schematron-v2-turbo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 128 000 | 8 192 | — | — | — |
| `interfaze-beta-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 1 000 000 | 32 000 | — | — | — |
| `lfm2-5-24b-a2b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 8 200 | — | — | — |
| `longcat-2-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 131 072 | — | — | — |
| `llama-3-1-8b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 8 192 | — | — | — |
| `llama-4-maverick-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 8 192 | — | — | — |
| `muse-ember-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 1 048 576 | 1 048 576 | — | — | — |
| `minimax-m2-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 000 000 | 8 192 | — | — | — |
| `codestral-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 4 000 | — | — | — |
| `ministral-14b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 256 000 | — | — | — |
| `ministral-3b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 131 072 | 4 000 | — | — | — |
| `ministral-8b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 4 000 | — | — | — |
| `mistral-large-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 262 144 | 256 000 | — | — | — |
| `mistral-nemo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 131 072 | 131 072 | — | — | — |
| `toast-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 131 000 | 4 000 | — | — | — |
| `morph-v3-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 81 920 | 16 384 | — | — | — |
| `morph-v3-large-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 81 920 | 16 384 | — | — | — |
| `nemotron-3-super-120b-a12b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 256 000 | 32 000 | — | — | — |
| `nemotron-nano-12b-v2-vl-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 131 072 | 131 072 | — | — | — |
| `nemotron-nano-9b-v2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 131 072 | 131 072 | — | — | — |
| `gpt-4-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 047 576 | 32 768 | — | — | — |
| `gpt-4-1-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 047 576 | 32 768 | — | — | — |
| `gpt-4-1-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 047 576 | 32 768 | — | — | — |
| `gpt-4-1-mini-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 047 576 | 32 768 | — | — | — |
| `gpt-4-1-nano-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 047 576 | 32 768 | — | — | — |
| `gpt-4o-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 16 384 | — | — | — |
| `gpt-4o-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 16 384 | — | — | — |
| `gpt-4o-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 16 384 | — | — | — |
| `gpt-4o-mini-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | 16 384 | — | — | — |
| `gpt-5-nano-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-1-codex-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-1-codex-max-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-1-codex-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-1-thinking-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-1-thinking-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 400 000 | 128 000 | — | — | — |
| `gpt-5-2-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 400 000 | 128 000 | — | — | — |
| `gpt-oss-safeguard-120b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 128 000 | 16 000 | — | — | — |
| `gpt-oss-safeguard-20b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 128 000 | 16 000 | — | — | — |
| `ultramarine-1-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 1 048 576 | 131 000 | — | — | — |
| `sonar-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 127 000 | 8 000 | — | — | — |
| `arrow-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 131 072 | 131 072 | — | — | — |
| `arrow-2-telos-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 131 072 | 131 072 | — | — | — |
| `scaledown-summarize-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 1 000 000 | 1 000 | — | — | — |
| `step-3-7-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 256 000 | 256 000 | — | — | — |
| `hy-mt2-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 8 000 | 4 000 | — | — | — |
| `hy-mt2-plus-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 8 000 | 4 000 | — | — | — |
| `hy-mt2-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 8 000 | 4 000 | — | — | — |
| `hy3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 262 144 | 262 144 | — | — | — |
| `hy4-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 64 000 | — | — | — |
| `glm-4-5-air-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 128 000 | 96 000 | — | — | — |
| `glm-4-5v-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 66 000 | 16 000 | — | — | — |
| `glm-4-7-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 200 000 | 131 000 | — | — | — |
| `glm-4-7-flashx-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 200 000 | 128 000 | — | — | — |
| `glm-5v-turbo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 200 000 | 128 000 | — | — | — |
| `mistral-small-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 4 000 | — | — | — |
| `inkling-2-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 1 048 576 | 1 000 000 | — | — | — |
| `qwen4-35b-a3b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 1 048 576 | 262 144 | — | — | — |
| `ergo-1-0-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 131 072 | — | — | — |
| `flint-v1-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 262 144 | 262 144 | — | — | — |
| `beam-contributor-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 131 072 | — | — | — |
| `toolcall-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 1 000 000 | — | — | — | — |
| `arrow-2-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 131 072 | 65 536 | — | — | — |
| `arrow-2-5-telos-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | — | — | 131 072 | 125 000 | — | — | — |
| `mistral-5-nano-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 262 144 | — | — | — |
| `muse-glimmer-1-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 1 048 576 | 1 048 576 | — | — | — |
| `deepseek-v4-1-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 1 048 576 | 32 768 | — | — | — |
| `deepseek-v4-1-flash-1017-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 1 048 576 | 262 144 | — | — | — |
| `deepseek-v4-1-flash-1214-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | 1 048 576 | 262 144 | — | — | — |
| `hy4-1-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 1 048 576 | 131 072 | — | — | — |
| `o3-mini-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 200 000 | 100 000 | — | — | — |
| `llama-guard-4-12b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `moderation` | `Moderation`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `rerank-v3-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `rerank` | `Rerank`, `Public-Data-Only` | `Auto-Rerank` | — | — | — | — | — | — |
| `rerank-v4-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `rerank` | `Rerank`, `Public-Data-Only` | `Auto-Rerank` | — | — | — | — | — | — |
| `rerank-v4-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `rerank` | `Rerank`, `Public-Data-Only` | `Auto-Rerank` | — | — | — | — | — | — |
| `rerank-v5-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `rerank` | `Rerank`, `Public-Data-Only` | `Auto-Rerank` | — | — | — | — | — | — |
| `rerank-v5-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `rerank` | `Rerank`, `Public-Data-Only` | `Auto-Rerank` | — | — | — | — | — | — |
| `rerank-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `rerank` | `Rerank`, `Public-Data-Only` | `Auto-Rerank` | — | — | — | — | — | — |
| `rerank-3-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `rerank` | `Rerank`, `Public-Data-Only` | `Auto-Rerank` | — | — | — | — | — | — |
| `bison-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `elephant-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `groundhog-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `joey-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `mammoth-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `laya-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `heygen-decision-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `heygen-decision-1-turbo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `d1-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `d1-2-ultra-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `d1-3-ultra-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `decision-1-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `mo-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `parallel-decisions-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `pplx-decider-flash-v1-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `pplx-decider-v1-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `pplx-decider-v1-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `scaledown-classify-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `drex-max-v2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `subq-snap-1-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `raven-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `drex-max-v2-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `evaluation` | `Decisions`, `Public-Data-Only` | `Auto-Decision` | — | — | — | — | — | — |
| `qwen3-embedding-0-6b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `qwen3-embedding-4b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `qwen3-embedding-8b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `titan-embed-text-v2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `embed-v4-0-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `embed-v5-0-fast-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `embed-v5-0-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `gemini-embedding-001-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `text-embedding-005-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `text-multilingual-embedding-002-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `codestral-embed-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `mistral-embed-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-3-large-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-3-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-3-5-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-4-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-4-large-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-4-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-code-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-code-3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-finance-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `voyage-law-2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `embedding` | `Embeddings`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `flux-2-flex-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `flux-2-klein-4b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `flux-2-klein-9b-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `flux-2-max-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `flux-2-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `flux-kontext-max-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `flux-kontext-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `flux-pro-1-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `flux-pro-1-1-ultra-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `seedream-4-0-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `seedream-4-5-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `seedream-5-0-lite-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `seedream-5-0-pro-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `mai-image-2-6-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `mai-image-2-6-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `mai-image-2-7-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `mai-image-2-7-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `recraft-v2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `recraft-v3-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `recraft-v4-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `recraft-v4-1-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `recraft-v4-1-flash-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `recraft-v4-1-flash-v2-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `recraft-v4-1-utility-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `grok-imagine-image-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `kling-image-4-0-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `flux-kontext-pro-edit-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_edit` | `Image-Edit`, `Public-Data-Only` | `Auto-Image-Edit` | — | — | — | — | — | — |
| `grok-imagine-image-edit-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_edit` | `Image-Edit`, `Public-Data-Only` | `Auto-Image-Edit` | — | — | — | — | — | — |
| `flux-kontext-max-edit-vercel` | ![Vercel AI Gateway](https://img.shields.io/badge/Vercel%20AI%20Gateway-000000) | `image_edit` | `Image-Edit`, `Public-Data-Only` | `Auto-Image-Edit` | — | — | — | — | — | — |
| `claude-fable-5-2-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) | chat | `LLM`, `Private-Data` | `Auto-Paid` | défaut : high | 1 000 000 | 128 000 | — | — | — |
| `claude-opus-5-6-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) | chat | `LLM`, `Private-Data` | `Auto-Paid` | défaut : medium | 1 000 000 | 128 000 | — | — | — |
| `claude-sonnet-5-6-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) | chat | `LLM`, `Private-Data` | `Auto-Paid` | défaut : medium | 1 000 000 | 128 000 | — | — | — |
| `claude-haiku-5-5-anthropic` | ![Anthropic](https://img.shields.io/badge/Anthropic-D97757) | chat | `LLM`, `Private-Data` | `Auto-Paid` | défaut : medium | 1 000 000 | 128 000 | — | — | — |
| `omniroute-free-auto` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | — | — | — | — | — |
| `omniroute-free-code` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | `Auto-Code` | — | — | — | — | — | — |
| `omniroute-free-reasoning` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | `Auto-Pro` | — | — | — | — | — | — |
| `omniroute-free-fast` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | — | — | — | — | — |
| `omniroute-auto` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-lkgp` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-chat` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-best-chat` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-cheap` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-thrifty` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-fast` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-best-coding-fast` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-coding` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-coding-fast` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-coding-cheap` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-coding-free` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-coding-reliable` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-reasoning` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-smart` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-chaos` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-best-chaos` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-deepseek` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-gemini` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-gemma` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-glm` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-gpt` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-kimi` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-llama` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-minimax` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-family-qwen` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-cfp-gpt-oss-120b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | défaut : medium | 128 000 | — | — | — | — |
| `omniroute-cfp-gpt-oss-20b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | défaut : medium | 128 000 | — | — | — | — |
| `omniroute-cfp-gemma-4-26b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash` | — | 256 000 | — | — | — | — |
| `omniroute-cfp-llama-3-3-70b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 24 000 | — | — | — | — |
| `omniroute-cfp-llama-4-scout` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 131 000 | — | — | — | — |
| `omniroute-cfp-qwen2-5-coder-32b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 32 768 | — | — | — | — |
| `omniroute-cfp-gemma-sea-lion-v4-27b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | 128 000 | — | — | — | — |
| `omniroute-cfp-mistral-small-3-1-24b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 128 000 | — | — | — | — |
| `omniroute-cfp-granite-4-0-h-micro` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | `Auto-Flash-Lite` | — | 131 000 | — | — | — | — |
| `omniroute-cfp-glm-4-7-flash` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | `Auto-Code` | — | 131 072 | — | — | — | — |
| `omniroute-ddgw-claude-haiku-4-5` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-ddgw-gpt-5-4-mini` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-ddgw-gpt-5-6-luna` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-ddgw-mistral-small-2603` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-ddgw-tinfoil-gemma4-31b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-ddgw-tinfoil-gpt-oss-120b` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-526mix-animated` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-a-zovya-rpg-inpainting` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-acertainthing` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-aio-pixel-art` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-absolutereality` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-abyss-orangemix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-abyssorangemix-afterdark` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-albedobase-xl-sdxl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-albedobase-xl-3-1` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-analog-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-analog-madness` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-anima-turbo-v1-1` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-anime-pencil-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-anylora` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-anything-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-anything-diffusion-inpainting` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-anything-v3` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-anything-v5` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-app-icon-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-art-of-mtg` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-aurora` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-bb95-furry-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-bb95-furry-mix-v14` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-babes` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-bweshmix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-camelliamix-2-5d` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-cetus-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-cheese-daddys-landscape-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-comic-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-counterfeit` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-cyriousmix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-dan-mumford-style` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-deliberate` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-deliberate-3-0` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-deliberate-inpainting` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-double-exposure-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-dreamlikesamkuvshinov` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-dreamshaper-inpainting` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-dreamlike-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-dreamshaper` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-duchaiten` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-duchaiten-classic-anime` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-dungeons-and-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-dungeons-n-waifus` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-edge-of-realism` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-eimis-anime-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-elysium-anime` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-epic-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-epic-diffusion-inpainting` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-ether-real-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-expmix-line` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-experience` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-faetastic` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-fantasy-card-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-flat-2d-animerge` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-flux-1-schnell-fp8-compact` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-gta5-artwork-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-galena-redux` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-ghibli-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-ghostmix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-grapefruit-hentai` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-hrl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-healy-s-anime-blend` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-hentai-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-icbinp-i-can-t-believe-it-s-not-photography` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-inkpunk-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-jim-eidomode` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-juggernaut-xl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-krea2-turbo-fp8` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-lawlas-s-yiff-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-liberty` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-lyriel` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-moss-image-sft` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-meinamix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-midjourney-paintart` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-modernart-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-moonmix-fantasy` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-moss-image-base` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-movie-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-neurogen` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-neverending-dream` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-nova-anime-xl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-nova-flat-xl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-ppp` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-pastel-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-perfect-world` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-photon` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-pony-diffusion-xl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-pretty-2-5d` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-project-unreal-engine-5` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-rpg` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-rag-illustrious-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-real-dos-mix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-realbiter` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-realistic-vision` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-realistic-vision-inpainting` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-reliberate` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-rev-animated` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-sd-silicon` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-sci-fi-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-something` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-toonyou` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-urpm` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-uhmami` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-unstable-ink-dream` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-wai-ani-nsfw-ponyxl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-wai-cute-pony` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-wai-nsfw-illustrious-sdxl` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-western-animation-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-woop-woop-photo` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-yiffy` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-z-image-turbo` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-zeipher-female-model` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-icomix` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-icomix-inpainting` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | — | — | — | — | — | — | — |
| `omniroute-aihorde-majicmix-realistic` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-stable-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `omniroute-aihorde-waifu-diffusion` | ![OmniRoute](https://img.shields.io/badge/OmniRoute-E54D5E) | `image_generation` | `Images`, `Public-Data-Only` | `Auto-Image` | — | — | — | — | — | — |
| `Auto` | LiteLLM | chat | `LLM`, `Public-Data-Only` | — | — | — | — | — | — | — |

</details>

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Entrées de la liste des modèles"
    x-axis "du 13/09/2026 au 30/12/2026, un point par jour" 1 --> 109
    y-axis "entrées" 0 --> 700
    line [58, 58, 58, 58, 58, 58, 58, 58, 58, 58, 58, 58, 58, 58, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 52, 45, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 35, 93, 108, 181, 329, 320, 320, 320, 488, 482, 480, 479, 504, 508, 507, 524, 532, 556, 571, 571, 558, 611, 605, 611, 606, 603, 629, 629, 629, 629, 629, 629, 629, 634, 633, 633, 633, 633, 633, 629]
```

</details>

### Les scores d'Artificial Analysis, d'Epoch AI et de LMArena

Les chiffres sont ceux d'Artificial Analysis, d'Epoch AI et de LMArena : l'enregistrement et le niveau d'Artificial Analysis, le modèle d'Epoch AI et le nom au classement de LMArena sont ceux que dit `.github/LiteLLM_router_contracts.yaml` de l'entrée. La CI ne peut lire aucun de ces sites : la vérification quotidienne des modèles les lit et réécrit [`docs/catalog_scores.json`](catalog_scores.json) dans chaque pull request qu'elle ouvre. La CI tient ce fichier à sa forme (des nombres, et des entrées du modèle de configuration) et ce catalogue à ce fichier. Jours de lecture : Artificial Analysis le 2026-12-30, Epoch AI le 2026-12-30, LMArena le 2026-12-30, la voix d'Artificial Analysis le 2026-12-30. Un tiret veut dire qu'aucune source ne donne le chiffre : l'enregistrement est introuvable ou n'est pas celui du niveau où l'entrée est appelée, le modèle n'est pas à l'indice d'Epoch AI, ou moins de deux de ses benchmarks de code ont un score pour lui.

- **Indice AA** : l'indice d'intelligence de l'enregistrement, plus haut est meilleur.
- **Premier mot AA** : le temps moyen jusqu'au premier jeton de la réponse, en secondes, que le temps de réflexion compte.
- **ECI Epoch** : l'indice de capacités du modèle, plus haut est meilleur.
- **Position de code Epoch** : la médiane, en pour cent, de la position du modèle dans les benchmarks de code où il a un score, deux au moins, où 100 est le dernier : plus petit est meilleur.
- **Score LMArena** : la note du modèle au classement de texte de LMArena, catégorie générale, au niveau que dit son nom : plus haut est meilleur. Une préférence de votants, jamais une moyenne avec les autres sources : elle ne sert qu'à un membre que ni Artificial Analysis ni Epoch AI ne mesure, converti à l'échelle de l'indice et dit « estimé ».
- **Taux d'erreur AA** et **Elo AA** : les chiffres des modèles de voix d'Artificial Analysis, le taux d'erreur de mots d'une transcription, en pourcentage (plus petit est meilleur), et la note Elo d'une synthèse vocale ou d'une image (plus haut est meilleur).

Sources : Artificial Analysis (artificialanalysis.ai), Epoch AI, benchmark data, CC BY 4.0 et LMArena, jeu de données lmarena-ai/leaderboard-dataset, CC BY 4.0.

<details>
<summary>Le tableau des scores (197 entrées)</summary>

| Entrée | Enregistrement AA | Indice AA | Premier mot AA (s) | Modèle Epoch | ECI Epoch | Position de code Epoch (%) | Nom LMArena | Score LMArena | Taux d'erreur AA (%) | Elo AA |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `gemini-4-hydrogen` | `gemini-4-hydrogen` (`xhigh`) | 51 | 51,37 | `Gemini 4 Hydrogen` | 165,76 | 13,41 | `Gemini 4 Hydrogen (xHigh)` | 1509,33 | — | — |
| `gemini-3-8-flash` | `gemini-3-8-flash-medium` (`high`) | — | 15,59 | `Gemini 3.8 Flash` | 158,35 | 18,67 | `Gemini 3.8 Flash (High)` | 1501,54 | — | — |
| `gemini-3-7-flash` | `gemini-3-7-flash` | — | — | `Gemini 3.7 Flash` | 158,43 | 46,59 | — | — | — | — |
| `gemini-3-6-flash` | `gemini-3-6-flash` (`high`) | — | 11,03 | `Gemini 3.6 Flash` | 154,92 | 72,06 | `Gemini 3.6 Flash (High)` | 1479,69 | — | — |
| `gemini-3-5-flash-lite` | `gemini-3-5-flash-lite` (`minimal`) | — | 4,68 | `Gemini 3.5 Flash-Lite` | 145,67 | — | `Gemini 3.5 Flash-Lite` | 1435,26 | — | — |
| `gemini-3-1-flash-lite` | `gemini-3-1-flash-lite-preview` (`minimal`) | — | 3,67 | `Gemini 3.1 Flash-Lite` | 144,49 | — | `Gemini 3.1 Flash-Lite Preview` | 1415,98 | — | — |
| `gemini-3-flash-preview` | `gemini-3-flash-reasoning` (`reasoning`) | — | 5,17 | `Gemini 3 Flash` | 152,21 | 29,14 | `Gemini 3 Flash` | 1466,13 | — | — |
| `gemma-4-31b-gemini` | `gemma-4-31b` | — | — | `Gemma 4 31B IT` | 145,9 | — | `Gemma 4 31B` | 1442,88 | — | — |
| `gemma-4-26b-gemini` | `gemma-4-26b-a4b` | — | — | `Gemma 4 26B A4B` | 141,24 | — | `Gemma 4 26B A4B` | 1434,57 | — | — |
| `gemini-helium` | — | — | — | `Gemini Helium` | 167 | — | — | — | — | — |
| `gemini-3-8-flash-tts` | — | — | — | — | — | — | — | — | — | 1288 |
| `gemini-3-8-flash-lite-tts` | — | — | — | — | — | — | — | — | — | 1271 |
| `gemini-3-5-transcribe` | — | — | — | — | — | — | — | — | 2,54 | — |
| `gemini-transcribe-1-gemini` | — | — | — | — | — | — | — | — | 2,14 | — |
| `gpt-oss-120b-groq` | `gpt-oss-120b` (`medium`) | — | — | `gpt-oss-120b` | 139,6 | 86,99 | `gpt-oss-120b` | 1365,66 | — | — |
| `gpt-oss-20b-groq` | `gpt-oss-20b` (`medium`) | — | — | `gpt-oss-20b` | 134,72 | 90,73 | `gpt-oss-20b` | 1287,74 | — | — |
| `qwen3-8-27b-groq` | `qwen3-8-27b-non-reasoning` (`non-reasoning`) | — | 4,69 | `Qwen 3.8 27B` | 150,66 | — | `Qwen3.8-27B` | — | — | — |
| `nemotron-ultra-free` | `nvidia-nemotron-3-ultra-550b-a55b` (`reasoning`) | — | 3,37 | `Nemotron 3 Ultra` | 146,85 | — | — | — | — | — |
| `nemotron-reasoning-free` | `nemotron-3-nano-omni-30b-a3b` | — | — | — | — | — | — | — | — | — |
| `nemotron-lightning-free` | `nemotron-3-5-lightning` | — | 9,2 | — | — | — | — | — | — | — |
| `nemotron-super-vl-free` | `nemotron-3-5-super-vl` | 13 | 9,76 | — | — | — | — | — | — | — |
| `gemma-4-31b-free` | `gemma-4-31b` | — | — | `Gemma 4 31B IT` | 145,9 | — | `Gemma 4 31B` | 1442,88 | — | — |
| `gemma-4-26b-free` | `gemma-4-26b-a4b` | — | — | `Gemma 4 26B A4B` | 141,24 | — | `Gemma 4 26B A4B` | 1434,57 | — | — |
| `lfm-3-1-7b-free` | `lfm3-1-7b` | — | 8,46 | — | — | — | — | — | — | — |
| `glm-5-3-free` | — | — | — | `GLM-5.3` | 156,76 | — | — | — | — | — |
| `gpt-oss-120b-cloudflare` | `gpt-oss-120b` (`medium`) | — | — | `gpt-oss-120b` | 139,6 | 86,99 | `gpt-oss-120b` | 1365,66 | — | — |
| `gpt-oss-20b-cloudflare` | `gpt-oss-20b` (`medium`) | — | — | `gpt-oss-20b` | 134,72 | 90,73 | `gpt-oss-20b` | 1287,74 | — | — |
| `gemma-4-26b-cloudflare` | `gemma-4-26b-a4b` | — | — | `Gemma 4 26B A4B` | 141,24 | — | `Gemma 4 26B A4B` | 1434,57 | — | — |
| `llama-3-3-70b-cloudflare` | `llama-3-3-instruct-70b` | — | 1,68 | `Llama 3.3 70B` | 126,54 | — | `Llama 3.3 70B Instruct` | 1274,25 | — | — |
| `glm-4-7-flash-cloudflare` | `glm-4-7-flash` | — | — | — | — | — | `GLM-4.7-Flash` | 1350,7 | — | — |
| `llama-4-scout-17b-16e-instruct-cloudflare` | `llama-4-scout` | — | 1,04 | `Llama 4 Scout` | 128,18 | — | `Llama 4 Scout 17B 16E Instruct` | 1279,17 | — | — |
| `qwen3-8-27b-cloudflare` | `qwen3-8-27b` (`xhigh`) | — | 103,81 | `Qwen 3.8 27B` | 150,66 | — | `Qwen3.8-27B` | — | — | — |
| `flux-1-schnell-cloudflare` | — | — | — | — | — | — | — | — | — | 743 |
| `flux-2-dev-cloudflare` | — | — | — | — | — | — | — | — | — | 1000 |
| `flux-2-klein-4b-cloudflare` | — | — | — | — | — | — | — | — | — | 835 |
| `flux-2-klein-9b-cloudflare` | — | — | — | — | — | — | — | — | — | 929 |
| `glm-4-7-flash-zai` | `glm-4-7-flash` | — | — | — | — | — | `GLM-4.7-Flash` | 1350,7 | — | — |
| `nemotron-reasoning-kilo` | `nemotron-3-nano-omni-30b-a3b` | — | — | — | — | — | — | — | — | — |
| `nemotron-lightning-kilo` | `nemotron-3-5-lightning` | — | 9,2 | — | — | — | — | — | — | — |
| `nemotron-super-vl-kilo` | `nemotron-3-5-super-vl` | 13 | 9,76 | — | — | — | — | — | — | — |
| `solar-mini-4-5-kilo` | `solar-mini-4-5` | 23 | 22,27 | — | — | — | — | — | — | — |
| `deepseek-v4-1-flash-ovh` | `deepseek-v4-1-flash-1017-high` | — | — | `DeepSeek V4.1 Flash 1017` | 158,84 | — | — | — | — | — |
| `qwen3-5-397b-ovh` | — | — | — | `Qwen3.5 397B-A17B` | 147,61 | — | `Qwen3.5-397B-A17B` | 1437,42 | — | — |
| `gpt-oss-120b-ovh` | `gpt-oss-120b` | — | — | `gpt-oss-120b` | 139,6 | 86,99 | `gpt-oss-120b` | 1365,66 | — | — |
| `qwen3-8-27b-ovh` | — | — | — | `Qwen 3.8 27B` | 150,66 | — | `Qwen3.8-27B` | — | — | — |
| `qwen3-6-35b-ovh` | — | — | — | `Qwen 3.6 35B-A3B` | 143,84 | — | — | — | — | — |
| `nemotron3-omni-30b-ovh` | `nemotron-3-nano-omni-30b-a3b` | — | — | — | — | — | — | — | — | — |
| `gpt-oss-20b-ovh` | `gpt-oss-20b` | — | — | `gpt-oss-20b` | 134,72 | 90,73 | `gpt-oss-20b` | 1287,74 | — | — |
| `gemma-4-26b-ovh` | `gemma-4-26b-a4b` | — | — | `Gemma 4 26B A4B` | 141,24 | — | `Gemma 4 26B A4B` | 1434,57 | — | — |
| `qwen3-5-9b-ovh` | — | — | — | `Qwen3.5-9B` | 139,35 | — | — | — | — | — |
| `nemotron-ultra-requesty` | `nvidia-nemotron-3-ultra-550b-a55b` (`reasoning`) | — | 3,37 | `Nemotron 3 Ultra` | 146,85 | — | — | — | — | — |
| `nemotron-reasoning-requesty` | `nemotron-3-nano-omni-30b-a3b` (`max`) | — | — | — | — | — | — | — | — | — |
| `nemotron-lightning-requesty` | `nemotron-3-5-lightning` | — | 9,2 | — | — | — | — | — | — | — |
| `gemma-4-31b-requesty` | `gemma-4-31b` (`reasoning`) | — | 27,52 | `Gemma 4 31B IT` | 145,9 | — | — | — | — | — |
| `kimi-k3-1-pro-nvidia` | `kimi-k3-1-pro` | — | — | `Kimi K3.1 Pro` | 161,21 | — | — | — | — | — |
| `nemotron-ultra-nvidia` | `nvidia-nemotron-3-ultra-550b-a55b` | — | 3,37 | `Nemotron 3 Ultra` | 146,85 | — | — | — | — | — |
| `nemotron-reasoning-nvidia` | `nemotron-3-nano-omni-30b-a3b` | — | — | — | — | — | — | — | — | — |
| `nemotron-lightning-nvidia` | `nemotron-3-5-lightning` | — | 9,2 | — | — | — | — | — | — | — |
| `nemotron-super-vl-nvidia` | `nemotron-3-5-super-vl` | 13 | 9,76 | — | — | — | — | — | — | — |
| `glm-5-3-flash-nvidia` | `glm-5-3-flash` (`max`) | 26 | 99,96 | `GLM-5.3-Flash` | 153,43 | 68,43 | `GLM-5.3-Flash` | 1470,23 | — | — |
| `minimax-m3-1-flash-nvidia` | `minimax-m3-1-flash` | — | 53,06 | — | — | — | — | — | — | — |
| `step-5-preview-nvidia` | `step-5` | 37 | 26,79 | — | — | — | `Step 5 Preview` | 1443,21 | — | — |
| `gemma-3-12b-nvidia` | `gemma-3-12b` | — | 1,92 | — | — | — | `Gemma 3 12B IT` | 1334,24 | — | — |
| `gemma-3-4b-nvidia` | `gemma-3-4b` | — | 1,16 | — | — | — | `Gemma 3 4B IT` | 1290,82 | — | — |
| `inkling-2-small-nvidia` | `inkling-2-small` | 28 | 39,81 | — | — | — | `Inkling 2 Small` | 1400,52 | — | — |
| `inkling-2-mini-nvidia` | `inkling-2-mini` | 19 | 34,13 | `Inkling 2 Mini` | 150,88 | — | `Inkling 2 Mini` | 1342,01 | — | — |
| `qwen4-35b-a3b-nvidia` | — | — | — | `Qwen4-35B-A3B` | 150,69 | — | — | — | — | — |
| `qwen3-8-27b-axforge` | `qwen3-8-27b-non-reasoning` (`non-reasoning`) | — | 4,69 | `Qwen 3.8 27B` | 150,66 | — | `Qwen3.8-27B` | — | — | — |
| `qwen3-8-flash-next-axforge` | `qwen3-8-flash-next` | — | 76,19 | — | — | — | — | — | — | — |
| `glm-5-3-flash-axforge` | `glm-5-3-flash` | 26 | 99,96 | `GLM-5.3-Flash` | 153,43 | 68,43 | `GLM-5.3-Flash` | 1470,23 | — | — |
| `mimo-v2-6-flash-axforge` | `mimo-v2-6-flash` | — | 24,42 | — | — | — | `MiMo-V2.6-Flash` | 1451,38 | — | — |
| `gemma-4-26b-a4b-axforge` | — | — | — | `Gemma 4 26B A4B` | 141,24 | — | `Gemma 4 26B A4B` | 1434,57 | — | — |
| `inkling-2-mini-axforge` | `inkling-2-mini` | 19 | 34,13 | `Inkling 2 Mini` | 150,88 | — | `Inkling 2 Mini` | 1342,01 | — | — |
| `nemotron-3-5-lightning-axforge` | `nemotron-3-5-lightning` | — | 9,2 | — | — | — | — | — | — | — |
| `phi-4-axforge` | — | — | — | `Phi-4` | 129,67 | — | `Phi-4` | 1216,72 | — | — |
| `qwen4-35b-a3b-axforge` | — | — | — | `Qwen4-35B-A3B` | 150,69 | — | — | — | — | — |
| `deepseek-v4-1-flash-axforge` | — | — | — | `DeepSeek V4.1 Flash` | 156,68 | — | — | — | — | — |
| `nemotron-lightning-bazaarlink` | `nemotron-3-5-lightning` | — | 9,2 | — | — | — | — | — | — | — |
| `glm-4-7-flash-meganova` | `glm-4-7-flash` | — | — | — | — | — | `GLM-4.7-Flash` | 1350,7 | — | — |
| `faster-whisper-large-v3-meganova` | — | — | — | — | — | — | — | — | — | — |
| `qwen2-5-coder-1-5b-inpherio` | — | — | — | `Qwen2.5-Coder (1.5B)` | 87,83 | — | — | — | — | — |
| `muse-spark-open-vercel` | `muse-spark-open` | — | 10,47 | `Muse Spark Open` | 155,39 | — | — | — | — | — |
| `inkling-2-small-vercel` | `inkling-2-small` | 28 | 39,81 | — | — | — | `Inkling 2 Small` | 1400,52 | — | — |
| `mimo-v2-6-flash-vercel` | `mimo-v2-6-flash` | — | 24,42 | — | — | — | `MiMo-V2.6-Flash` | 1451,38 | — | — |
| `ling-3-1-flash-1019-vercel` | `ling-3-1-flash` | — | — | — | — | — | — | — | — | — |
| `gpt-5-2-vercel` | `gpt-5-2` | — | — | `GPT-5.2` | 154,4 | 33,77 | `GPT-5.2` | 1412,15 | — | — |
| `gpt-5-mini-vercel` | `gpt-5-mini` | — | — | `GPT-5 mini` | 145,83 | 68,18 | — | — | — | — |
| `gpt-5-4-nano-vercel` | `gpt-5-4-nano` | — | — | `GPT-5.4 Nano` | 146,56 | — | — | — | — | — |
| `qwen3-6-plus-vercel` | `qwen3-6-plus` | — | 37 | `Qwen 3.6 Plus` | 148,58 | 81,88 | `Qwen3.6-Plus` | 1436,16 | — | — |
| `qwen3-5-plus-vercel` | — | — | — | `Qwen 3.5 Plus (hosted 397B-A17B)` | 146,85 | — | — | — | — | — |
| `qwen3-5-flash-vercel` | — | — | — | `Qwen 3.5 Flash (hosted 35B-A3B)` | 144,07 | — | — | — | — | — |
| `qwen3-6-35b-vercel` | — | — | — | `Qwen 3.6 35B-A3B` | 143,84 | — | — | — | — | — |
| `deepseek-v3-2-thinking-vercel` | `deepseek-v3-2-reasoning` | — | — | `DeepSeek-V3.2` | 146,03 | — | `DeepSeek-V3.2 (Thinking)` | 1420,19 | — | — |
| `deepseek-v3-1-vercel` | `deepseek-v3-1-reasoning` | — | — | `DeepSeek-V3.1` | 140,77 | — | `DeepSeek-V3.1` | 1419,83 | — | — |
| `glm-4-7-vercel` | `glm-4-7` | — | — | `GLM-4.7` | 143,8 | 78,94 | `GLM-4.7` | 1435,61 | — | — |
| `mistral-medium-3-5-vercel` | `mistral-medium-3-5` | — | 24,76 | `Mistral Medium 3.5` | 140,07 | — | `Mistral Medium 3.5` | 1420,5 | — | — |
| `gemini-2-5-flash-vercel` | `gemini-2-5-flash-reasoning` | — | — | `Gemini 2.5 Flash (Jun 2025)` | 141,41 | 84,48 | `Gemini 2.5 Flash` | 1416,77 | — | — |
| `gpt-oss-120b-vercel` | `gpt-oss-120b` | — | — | `gpt-oss-120b` | 139,6 | 86,99 | `gpt-oss-120b` | 1365,66 | — | — |
| `gpt-oss-20b-vercel` | `gpt-oss-20b` | — | — | `gpt-oss-20b` | 134,72 | 90,73 | `gpt-oss-20b` | 1287,74 | — | — |
| `gemini-2-5-flash-lite-vercel` | `gemini-2-5-flash-lite` | — | — | `Gemini 2.5 Flash-Lite (Jun 2025)` | 133,07 | — | — | — | — | — |
| `gemma-4-26b-vercel` | `gemma-4-26b-a4b` | — | — | `Gemma 4 26B A4B` | 141,24 | — | `Gemma 4 26B A4B` | 1434,57 | — | — |
| `nemotron-ultra-vercel` | `nvidia-nemotron-3-ultra-550b-a55b` | — | 3,37 | `Nemotron 3 Ultra` | 146,85 | — | — | — | — | — |
| `nemotron-super-vl-vercel` | `nemotron-3-5-super-vl` | 13 | 9,76 | — | — | — | — | — | — | — |
| `nemotron-lightning-vercel` | `nemotron-3-5-lightning` | — | 9,2 | — | — | — | — | — | — | — |
| `minimax-m3-1-flash-vercel` | `minimax-m3-1-flash` | — | 53,06 | — | — | — | — | — | — | — |
| `llama-4-scout-vercel` | `llama-4-scout` | — | 1,04 | `Llama 4 Scout` | 128,18 | — | `Llama 4 Scout 17B 16E Instruct` | 1279,17 | — | — |
| `llama-3-3-70b-vercel` | `llama-3-3-instruct-70b` | — | 1,68 | `Llama 3.3 70B` | 126,54 | — | `Llama 3.3 70B Instruct` | 1274,25 | — | — |
| `qwen-3-14b-vercel` | — | — | — | `Qwen3-14B` | 135,8 | — | — | — | — | — |
| `qwen-3-30b-vercel` | — | — | — | `Qwen3-30B-A3B` | 133,97 | — | `Qwen3-30B-A3B` | 1316,89 | — | — |
| `qwen-3-32b-vercel` | — | — | — | `Qwen3-32B` | 136,66 | — | `Qwen3-32B` | 1340,1 | — | — |
| `qwen3-coder-next-vercel` | `qwen3-coder-next` | — | 1,37 | — | — | — | — | — | — | — |
| `qwen3-next-80b-a3b-instruct-vercel` | `qwen3-next-80b-a3b-instruct` | — | 0,95 | — | — | — | `Qwen3-Next-80B-A3B-Instruct` | 1417,46 | — | — |
| `qwen3-6-27b-vercel` | `qwen3-6-27b` | — | — | `Qwen3.6 27B` | 146,67 | — | — | — | — | — |
| `nova-lite-vercel` | `nova-lite` | — | 1,79 | — | — | — | — | — | — | — |
| `nova-micro-vercel` | `nova-micro` | — | 1,24 | — | — | — | — | — | — | — |
| `nova-pro-vercel` | `nova-pro` | — | 2,62 | — | — | — | — | — | — | — |
| `command-a-vercel` | `command-a` | — | 6,18 | — | — | — | `Command A (03-2025)` | 1331,12 | — | — |
| `deepseek-r1-vercel` | `deepseek-r1-0120` | — | 9,9 | `DeepSeek-R1` | 138,6 | — | `DeepSeek-R1` | 1372,71 | — | — |
| `ling-3-0-flash-vercel` | `ling-3-0-flash` | — | 4,19 | — | — | — | — | — | — | — |
| `ling-3-0-flash-fin-vercel` | `ling-3-0-flash-fin` | — | — | — | — | — | — | — | — | — |
| `ling-3-0-flash-vl-vercel` | `ling-3-0-flash-vl` | — | — | — | — | — | — | — | — | — |
| `llama-3-1-8b-vercel` | — | — | — | `Llama 3.1-8B` | 110,82 | — | `Llama 3.1 8B Instruct` | 1186,6 | — | — |
| `llama-4-maverick-vercel` | `llama-4-maverick` | — | 1,37 | `Llama 4 Maverick` | 132,24 | — | `Llama 4 Maverick 17B 128E Instruct` | 1287,37 | — | — |
| `muse-ember-vercel` | `muse-ember` | — | — | `Muse Ember` | 157,77 | — | — | — | — | — |
| `minimax-m2-5-vercel` | `minimax-m2-5` | — | 11,5 | `MiniMax-M2.5` | 145,66 | — | `MiniMax-M2.5` | 1359,19 | — | — |
| `mistral-large-3-vercel` | `mistral-large-3` | — | 2,87 | — | — | — | `Mistral Large 3` | 1428,72 | — | — |
| `mistral-nemo-vercel` | — | — | — | `Mistral NeMo` | 114,29 | — | — | — | — | — |
| `gpt-4-1-vercel` | `gpt-4-1` | — | 1,84 | `GPT-4.1` | 136,25 | — | — | — | — | — |
| `gpt-4-1-fast-vercel` | `gpt-4-1` | — | 1,84 | `GPT-4.1` | 136,25 | — | — | — | — | — |
| `gpt-4-1-mini-vercel` | `gpt-4-1-mini` | — | 2,02 | `GPT-4.1 mini` | 134,55 | — | `GPT-4.1 mini (2025-04-14)` | 1340,61 | — | — |
| `gpt-4-1-mini-fast-vercel` | `gpt-4-1-mini` | — | 2,02 | `GPT-4.1 mini` | 134,55 | — | — | — | — | — |
| `gpt-4-1-nano-vercel` | `gpt-4-1-nano` | — | 1 | `GPT-4.1 nano` | 126,97 | — | `GPT-4.1 nano (2025-04-14)` | 1284,82 | — | — |
| `gpt-4o-vercel` | `gpt-4o` | — | 2,22 | — | — | — | — | — | — | — |
| `gpt-4o-fast-vercel` | `gpt-4o` | — | 2,22 | — | — | — | — | — | — | — |
| `gpt-4o-mini-vercel` | `gpt-4o-mini` | — | 2,11 | `GPT-4o mini` | 123,37 | — | `GPT-4o mini (2024-07-18)` | 1286,4 | — | — |
| `gpt-4o-mini-fast-vercel` | `gpt-4o-mini` | — | 2,11 | `GPT-4o mini` | 123,37 | — | — | — | — | — |
| `gpt-5-nano-vercel` | `gpt-5-nano` | — | — | `GPT-5 nano` | 138,83 | — | — | — | — | — |
| `gpt-5-1-codex-vercel` | `gpt-5-1-codex` | — | 15,25 | — | — | — | — | — | — | — |
| `gpt-5-1-codex-mini-vercel` | `gpt-5-1-codex-mini` | — | 10,84 | — | — | — | — | — | — | — |
| `gpt-5-1-thinking-vercel` | — | — | — | `GPT-5.1` | 150,7 | — | — | — | — | — |
| `gpt-5-1-thinking-fast-vercel` | — | — | — | `GPT-5.1` | 150,7 | — | — | — | — | — |
| `gpt-5-2-fast-vercel` | `gpt-5-2` | — | — | `GPT-5.2` | 154,4 | — | — | — | — | — |
| `sonar-vercel` | `sonar` | — | — | — | — | — | — | — | — | — |
| `step-3-7-flash-vercel` | `step-3-7-flash` | — | 13,81 | — | — | — | — | — | — | — |
| `hy3-vercel` | `hy3` | — | 37,72 | — | — | — | — | — | — | — |
| `glm-4-5-air-vercel` | `glm-4-5-air` | — | 16,6 | — | — | — | `GLM-4.5-Air` | 1383,71 | — | — |
| `glm-4-5v-vercel` | `glm-4-5v` | — | — | — | — | — | `GLM-4.5V` | 1332,06 | — | — |
| `glm-4-7-flash-vercel` | `glm-4-7-flash` | — | — | — | — | — | `GLM-4.7-Flash` | 1350,7 | — | — |
| `glm-5v-turbo-vercel` | `glm-5v-turbo` | — | — | — | — | — | — | — | — | — |
| `mistral-small-vercel` | `mistral-small-4` | — | — | — | — | — | — | — | — | — |
| `inkling-2-mini-vercel` | `inkling-2-mini` | 19 | 34,13 | `Inkling 2 Mini` | 150,88 | — | `Inkling 2 Mini` | 1342,01 | — | — |
| `qwen4-35b-a3b-vercel` | — | — | — | `Qwen4-35B-A3B` | 150,69 | — | — | — | — | — |
| `muse-glimmer-1-5-vercel` | — | — | — | `Muse Glimmer 1.5` | 156,39 | — | — | — | — | — |
| `deepseek-v4-1-flash-vercel` | — | — | — | `DeepSeek V4.1 Flash` | 156,68 | — | — | — | — | — |
| `deepseek-v4-1-flash-1017-vercel` | — | — | — | `DeepSeek V4.1 Flash 1017` | 158,84 | — | — | — | — | — |
| `deepseek-v4-1-flash-1214-vercel` | — | — | — | `DeepSeek V4.1 Flash 1214` | 160,33 | — | — | — | — | — |
| `o3-mini-vercel` | — | — | — | `o3-mini` | 140,39 | — | `o3-mini` | 1319,7 | — | — |
| `flux-2-flex-vercel` | — | — | — | — | — | — | `FLUX.2 [flex]` | 1156,5 | — | 1024 |
| `flux-2-klein-4b-vercel` | — | — | — | — | — | — | `FLUX.2 [klein] 4B` | 1030,02 | — | 835 |
| `flux-2-klein-9b-vercel` | — | — | — | — | — | — | `FLUX.2 [klein] 9B` | 1070,2 | — | 929 |
| `flux-2-max-vercel` | — | — | — | — | — | — | `FLUX.2 [max]` | 1161,01 | — | 1020 |
| `flux-2-pro-vercel` | — | — | — | — | — | — | `FLUX.2 [pro]` | 1152,57 | — | 1002 |
| `flux-kontext-max-vercel` | — | — | — | — | — | — | `FLUX.1 Kontext [max]` | 1074,94 | — | — |
| `flux-kontext-pro-vercel` | — | — | — | — | — | — | `FLUX.1 Kontext [pro]` | 1058,72 | — | — |
| `flux-pro-1-1-vercel` | — | — | — | — | — | — | `FLUX1.1 [pro]` | 1015,59 | — | — |
| `flux-pro-1-1-ultra-vercel` | — | — | — | — | — | — | — | — | — | — |
| `seedream-4-0-vercel` | — | — | — | — | — | — | `Seedream 4.0 (fal)` | 1115,74 | — | — |
| `seedream-4-5-vercel` | — | — | — | — | — | — | `Seedream 4.5` | 1147,57 | — | 1030 |
| `seedream-5-0-lite-vercel` | — | — | — | — | — | — | `Seedream 5.0 Lite` | 1142,12 | — | 1016 |
| `seedream-5-0-pro-vercel` | — | — | — | — | — | — | `Seedream 5.0 Pro` | 1246,74 | — | 1105 |
| `mai-image-2-6-vercel` | — | — | — | — | — | — | `MAI-Image-2.6` | 1328,73 | — | 1169 |
| `mai-image-2-6-flash-vercel` | — | — | — | — | — | — | — | — | — | 1124 |
| `mai-image-2-7-vercel` | — | — | — | — | — | — | `MAI-Image-2.7` | 1377,54 | — | 1206 |
| `mai-image-2-7-flash-vercel` | — | — | — | — | — | — | — | — | — | 1163 |
| `recraft-v3-vercel` | — | — | — | — | — | — | `Recraft V3` | 1021,76 | — | — |
| `recraft-v4-vercel` | — | — | — | — | — | — | `Recraft V4` | 1117,02 | — | — |
| `recraft-v4-1-flash-vercel` | — | — | — | — | — | — | `Recraft V4.1 Flash` | 1098,57 | — | 949 |
| `recraft-v4-1-flash-v2-vercel` | — | — | — | — | — | — | `Recraft V4.1 Flash V2` | 1098,97 | — | — |
| `recraft-v4-1-utility-vercel` | — | — | — | — | — | — | — | — | — | 1025 |
| `grok-imagine-image-vercel` | — | — | — | — | — | — | `Grok Imagine Image` | 1168,83 | — | 1023 |
| `kling-image-4-0-vercel` | — | — | — | — | — | — | — | — | — | 1178 |
| `flux-kontext-pro-edit-vercel` | — | — | — | — | — | — | `FLUX.1 Kontext [pro]` | 1177,27 | — | — |
| `grok-imagine-image-edit-vercel` | — | — | — | — | — | — | `Grok Imagine Image` | 1328,44 | — | 1074 |
| `flux-kontext-max-edit-vercel` | — | — | — | — | — | — | `FLUX.1 Kontext [max]` | 1182,11 | — | — |
| `claude-fable-5-2-anthropic` | `claude-fable-5-2-high` (`high`) | 58 | 32,1 | `Claude Fable 5.2` | 172,61 | 9,5 | — | — | — | — |
| `claude-opus-5-6-anthropic` | `claude-opus-5-6-medium` (`medium`) | 59 | 11,71 | — | — | — | — | — | — | — |
| `claude-sonnet-5-6-anthropic` | `claude-sonnet-5-6-medium` (`medium`) | 49 | 8,59 | — | — | — | — | — | — | — |
| `claude-haiku-5-5-anthropic` | `claude-haiku-5-5-medium` (`medium`) | 22 | 12,2 | `Claude Haiku 5.5` | 160,03 | 38,07 | — | — | — | — |
| `omniroute-cfp-gpt-oss-120b` | `gpt-oss-120b` (`medium`) | — | — | `gpt-oss-120b` | 139,6 | 86,99 | — | — | — | — |
| `omniroute-cfp-gpt-oss-20b` | `gpt-oss-20b` (`medium`) | — | — | `gpt-oss-20b` | 134,72 | 90,73 | — | — | — | — |
| `omniroute-cfp-gemma-4-26b` | `gemma-4-26b-a4b` | — | — | `Gemma 4 26B A4B` | 141,24 | — | — | — | — | — |
| `omniroute-cfp-llama-3-3-70b` | `llama-3-3-instruct-70b` | — | 1,68 | `Llama 3.3 70B` | 126,54 | — | — | — | — | — |
| `omniroute-cfp-llama-4-scout` | `llama-4-scout` | — | 1,04 | `Llama 4 Scout` | 128,18 | — | — | — | — | — |
| `omniroute-cfp-glm-4-7-flash` | `glm-4-7-flash` | — | — | — | — | — | — | — | — | — |
| `omniroute-aihorde-flux-1-schnell-fp8-compact` | — | — | — | — | — | — | — | — | — | 743 |
| `omniroute-aihorde-krea2-turbo-fp8` | — | — | — | — | — | — | `Krea 2 Turbo` | 1114,76 | — | 1018 |
| `omniroute-aihorde-z-image-turbo` | — | — | — | — | — | — | `Z-Image-Turbo` | 1081,45 | — | 935 |

</details>

<details>
<summary>Évolution</summary>

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2f6fd6, #e08a00"}}, "xyChart": {"width": 1000, "xAxis": {"showLabel": false}}}}%%
xychart-beta
    title "Entrées du tableau des scores"
    x-axis "du 24/11/2026 au 30/12/2026, un point par jour" 1 --> 37
    y-axis "entrées" 40 --> 220
    line [67, 154, 149, 149, 149, 148, 148, 148, 150, 178, 178, 183, 183, 183, 190, 190, 191, 186, 193, 191, 193, 192, 191, 191, 198, 198, 198, 194, 194, 194, 198, 197, 197, 197, 197, 197, 197]
```

</details>

[↑ Retour en haut](#catalogue-de-la-passerelle-litellm)
