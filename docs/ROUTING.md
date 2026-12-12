<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

# Routage des modèles

[README](../README.md) · [Services](SERVICES.md) · [Variables](VARIABLES.md) · [Passerelle](GATEWAY.md) · **Routage** · [Fournisseurs](PROVIDERS.md) · [Catalogue](CATALOG.md) · [Veille](DRIFT.md) · [LibreChat](LIBRECHAT.md) · [Open WebUI](OPEN_WEBUI.md) · [Claude Code](CLAUDE_CODE.md) · [Exploitation](OPERATIONS.md)

> [!NOTE]
> Ce document dit quel modèle est où, à quel niveau de réflexion et pourquoi. Ses règles sont écrites à la main ; ses tableaux, non : `.github/scripts/generate_cascade_order.py` écrit l'ordre des lignes, leur rang, l'indice, la position de code, le délai et la raison de chaque membre (ce qui l'a placé : son chiffre et sa source, « non mesuré », « route virtuelle », ou la raison de son placement), et la CI refuse tout autre texte. `.github/scripts/check_routing_document.py` fait échouer la CI s'il dit autre chose que le gabarit `templates/LiteLLM_config.yaml.j2` sur le niveau fixé d'une entrée. Les contrats (`.github/LiteLLM_router_contracts.yaml`) restent la source des chiffres, relus à chaque exécution : ceux d'ici sont ceux d'Artificial Analysis (indice d'intelligence et délai moyen avant le premier mot de la réponse) et d'Epoch AI lus le 2026-11-21, et ceux des limites gratuites aux dates que donne le [registre des fournisseurs](PROVIDERS.md#les-fournisseurs-gratuits-examinés-ceux-retenus-et-ceux-écartés).

Les cascades ci-dessous sont celles du gabarit rendu avec la clé de tous les fournisseurs. Sans la clé d'un fournisseur, ses entrées disparaissent et l'ordre des autres ne change pas.

## Les règles en mots simples

**Une entrée est un modèle à un niveau de réflexion.** Plus le niveau est haut, plus le modèle réfléchit avant de répondre : le score monte, l'attente aussi. Artificial Analysis mesure un score (l'indice d'intelligence) et une attente (le délai moyen avant le premier mot de la réponse) pour chaque niveau d'un même modèle.

**Chaque routeur est classé sur un seul chiffre, et ses sources se prennent par priorité, jamais en moyenne.** Pour l'indice d'intelligence, la première source qui mesure le membre **au niveau où il est appelé** donne son chiffre tel quel : Artificial Analysis ; à défaut, l'indice de capacités d'Epoch AI, converti dans l'échelle de l'indice et dit « estimé » ; à défaut, la note de LMArena (classement de texte, catégorie générale), convertie par une droite ajustée sur les entrées qui ont les deux et dite « estimée » elle aussi. Pour le code, la position d'Epoch AI, puis celle que donnerait l'indice. Pour `Auto-STT`, le taux d'erreur de mots d'Artificial Analysis, le plus bas d'abord ; pour `Auto-TTS`, sa note Elo, la plus haute d'abord ; `Auto-Rerank`, `Auto-Decision` et `Auto-Extraction` n'ont aucune source publique et n'ont que des placements. Un membre qu'aucune source ne mesure va en queue des gratuits, et un placement des contrats passe toujours devant le calcul. Les figures de LMArena sont sous licence CC BY 4.0 : elles viennent de LMArena (jeu de données `lmarena-ai/leaderboard-dataset`), et la colonne « Raison » le dit à chaque ligne qui en dépend.

**Le niveau que garderait un routeur, rapporté et plus appliqué.** Les contrats calculent encore, pour leur rapport, le niveau qu'un routeur garderait si chaque seconde d'attente en plus devait rapporter au moins un certain nombre de points de score : 0,2 par seconde pour `Auto-Pro`, 1 pour `Auto-Flash`, 3 pour `Auto-Flash-Lite`. Exemple avec Gemini 4 Hydrogen, dont le niveau bas donne 26,9 points en 7,6 s, le moyen 41,2 en 13,0 s, le haut 50,8 en 21,5 s et le très haut 53,9 en 47,4 s : du bas au moyen, 14,3 points pour 5,4 s de plus font 2,6 points par seconde ; du moyen au haut, 1,1 ; du haut au très haut, 0,12. Gemini 3.8 Flash donne 22,5 points en 5,1 s (bas), 30,1 en 14,5 s (moyen) et 30,8 en 28,1 s (haut) : du bas au moyen 0,81 point par seconde, du moyen au haut 0,05. Le niveau que le gabarit fixe suit désormais la règle ci-dessous.

**`Auto-Pro`, `Auto-Flash`, `Auto-Code` et `Auto-Code-Agent` : le meilleur score d'abord.** Deux membres à moins de 2 points l'un de l'autre ne sont pas départagés par le score : le plus rapide passe devant. Pour `Auto-Code` et `Auto-Code-Agent`, le score est la position de code mesurée par Epoch AI. L'ordre de `Auto-Pro` et de `Auto-Flash` est celui du gabarit, écrit à la main : les contrats le comparent à leur propre ordre et le rapportent, sans rien changer.

**`Auto-Flash-Lite` : chaque seconde d'attente en plus doit rapporter au moins 3 points de score.** Le routeur sert les demandes simples et courtes, donc l'attente avant le premier mot de la réponse reste sa mesure ; mais entre deux modèles qui répondent à peu près aussi vite, le plus intelligent passe devant. Le score d'un membre est son indice moins 3 fois son délai en secondes (3 est le taux déjà validé entre les niveaux d'un même modèle, repris ici entre les modèles). L'ordre est :

1. les membres qui ont un indice et un délai, par score décroissant ;
2. les membres qui ont un délai mais pas d'indice, le plus rapide d'abord ;
3. les membres dont les chiffres ne s'appliquent pas à coup sûr (niveau non vérifié) ou qui n'en ont aucun : ils gardent leur place d'avant ;
4. les membres qui partagent le quota d'un membre de `Auto-Pro` ou de `Auto-Flash` (voir ci-dessous), dans le même ordre ;
5. le payant, tout à la fin.

**Un membre de `Auto-Flash-Lite` ne mange pas le quota de `Auto-Pro` ou de `Auto-Flash`.** Chez un fournisseur dont le quota gratuit est compté par modèle (voir « Les limites gratuites des fournisseurs » plus bas), un membre de `Auto-Flash-Lite` qui est le même modèle chez le même fournisseur (même identifiant de modèle, même adresse) qu'un membre de `Auto-Pro` ou de `Auto-Flash` dépense le même compteur : il passe après tous les membres de `Auto-Flash-Lite` qui ont un quota à eux. Le rapport de contrat trouve ces membres tout seul dans le gabarit, il n'y en a pas de liste tenue à la main.

**Plusieurs modèles d'un même fournisseur restent dans un même routeur, même quand son quota est compté pour tout le compte.** Quand le quota du compte est épuisé, chacun répond par un refus et la cascade passe au suivant : le second ne coûte qu'un refus d'une fraction de seconde. Mais le routeur passe aussi au membre suivant quand un seul modèle échoue, parce qu'il est en panne ou retiré, que la demande dépasse son contexte ou qu'il tarde à répondre, et là le second modèle du même fournisseur répond. LiteLLM ne sait pas faire la différence pour en tirer parti : il met en pause une entrée qui a échoué, jamais tout son fournisseur (lu dans son code le 2026-11-23). Décision du mainteneur du 2026-11-23.

**Sauf les versions anciennes d'une même gamme.** Chez un fournisseur dont le quota est commun à tous ses modèles (un crédit, un solde, un compte ou une adresse IP), seule la dernière version de chaque gamme est routée : une version ancienne ne rapporte aucun quota, puisqu'elle puise dans le même compteur, et la dernière de sa gamme répond mieux. Une version ancienne reste routée, placée par son chiffre, si elle apporte ce qu'aucune version plus récente de sa gamme restée routée n'a : une fenêtre plus grande, la lecture des images, les appels d'outils, ou le même texte pour au moins 10 % de moins du compteur commun (son prix au jeton, ou l'unité du quota, fois les jetons que compte son tokenizer, d'après les pages du fournisseur ; les jetons de réflexion, qu'aucune page ne donne, ne comptent pas). Elle est comparée à chacune de ces versions plus récentes, et non à la dernière seule : une version ancienne qu'une version intermédiaire couvre déjà est commentée aussi. Le but est le plus de quota gratuit et la meilleure réponse pour ce qu'une requête en consomme. Les autres versions anciennes restent dans le gabarit, commentées avec la version qui les remplace. Les gammes différentes d'un même fournisseur, elles, restent ensemble, pour la raison du paragraphe précédent. Règle du mainteneur du 2026-11-25, la comparaison à toutes les versions plus récentes du 2026-11-26.

**`Auto-Fiction` : les modèles de jeu de rôle d'Aion Labs, à part.** Aion Labs les décrit comme réglés pour le jeu de rôle et la narration, y compris les « thèmes adultes et sombres », et n'en modère aucun. Ils sont donc dans un groupe d'accès à eux, `Fiction`, et non dans `LLM`, et dans un routeur à eux, `Auto-Fiction`, qui ne tient qu'eux : aucun autre routeur n'en tient un, et une clé qui a `LLM` ne les atteint pas. Aucun chiffre ne les place, l'ordre est donc écrit à la main, du plus récent et du plus grand au plus petit. Une clé les atteint quand `Fiction` ou `Auto-Fiction` est nommé dans ses modèles.

**`Auto-Paid` : les modèles d'Anthropic, payés sur un crédit, à part.** Anthropic n'a pas d'offre gratuite : chaque appel est payé sur le solde de l'organisation de la clé, que le crédit mensuel d'un forfait Claude Max, Ultra ou Team alimente, et ce crédit ne couvre pas Claude Code. Ses modèles sont donc dans un routeur à eux, `Auto-Paid`, qui ne tient qu'eux, et dans aucun autre : un routeur gratuit dépenserait le crédit à chaque demande de chaque application, et l'agent Claude Code atteint les routeurs gratuits. Ils restent dans le groupe `LLM`, si bien qu'un compte LibreChat les choisit aussi par leur nom. Le crédit étant un quota commun à tous ses modèles, seule la dernière version de chaque gamme (Fable, Opus, Sonnet, Haiku) y est. L'ordre est celui de l'indice de capacités d'Epoch AI, converti et estimé comme ailleurs, faute d'indice d'Artificial Analysis lu au niveau où chaque modèle est appelé.

**`Auto-Rerank` : les reclasseurs gratuits, et ce que le repli change.** Un reclasseur rend l'ordre de passages selon une question. Un repli le rend à l'identique en forme, et l'ordre d'un appel reste cohérent puisqu'un seul modèle répond à chaque appel ; seuls les scores, d'une échelle propre à chaque modèle, ne se comparent pas d'un appel à l'autre, et qui en a besoin nomme son modèle. Les reclasseurs de Voyage dont la page des tarifs ne donne pas de jetons gratuits sont payants et restent commentés dans le gabarit.

**Un modèle spécialisé reste hors des cascades générales.** `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Code` et `Auto-Code-Agent` servent n'importe quelle demande, et un modèle fait pour une seule tâche ou un seul domaine y répondrait mal, ou pas comme un modèle de conversation. Est spécialisé, d'après la fiche de son fournisseur et non d'après son nom : un modèle d'agent vocal, un modèle de traduction, un classifieur de sécurité ou de garde, un modèle qui applique des modifications de code, un extracteur, un générateur de SVG ou de descriptions d'images, un modèle de résumé, un modèle réglé pour un domaine ou une langue, un modèle de recherche ou de synthèse de sources, un modèle d'OCR servi en chat. Il est appelé par son nom (section « [Entrées appelées par leur nom](#entrées-appelées-par-leur-nom) »), ou placé dans le routeur de son type quand il en existe un qui l'appelle par la route qui lui convient. Être spécialisé le sort des cascades, jamais de la liste : un modèle gratuit qui répond est pris, appelé par son nom, même quand aucun client de la pile ne l'appelle aujourd'hui. Un modèle de code n'est pas spécialisé à ce titre : il répond à toute demande. Décision du mainteneur du 2026-11-29.

**Les groupes de données : `Private-Data` et `Public-Data-Only`.** Chaque entrée porte, après son groupe de type, un de ces deux groupes, d'après ce que les conditions de son fournisseur disent de ce qu'on lui envoie (la table et les phrases sont dans le [README, « Les groupes de données »](GATEWAY.md#les-groupes-de-données--private-data-et-public-data-only)). Une clé pour des données privées reçoit `Private-Data` par son nom et aucun routeur : un routeur est dans aucun groupe, et les cascades ci-dessous mélangent les deux groupes, si bien qu'un repli pourrait quitter les entrées `Private-Data` (non vérifié sur une passerelle réelle).

**Les niveaux fixés : ils suivent la façon dont le fournisseur compte la gratuité.** Décision du mainteneur du 2026-11-24 :

- chez un fournisseur qui compte des **requêtes** (Google Gemini, OpenRouter, Kilo Gateway, Requesty), le niveau le plus haut que le modèle accepte : réfléchir plus ne coûte que du temps ;
- chez un fournisseur qui compte des **jetons** (Groq, Aion Labs, Cloudflare et ses neurones), aucun niveau : c'est « défaut du fournisseur », l'équilibre que le concepteur du modèle a choisi. Monter le niveau coûte du quota, ce que les mesures suivantes chiffrent et qui reste le relevé de ce coût (chez Groq : 8 jetons de réflexion en `low`, 562 en `high` pour une même question ; chez Cloudflare, à travers la passerelle le 2026-11-24, gpt-oss-120b et gpt-oss-20b ont produit 42 et 60 jetons en `low`, 135 et 143 par défaut et 280 et 262 en `high`) ;
- chez un fournisseur **payant** (Mistral, DeepSeek en direct, Anthropic), aucun niveau : le client décide, c'est « défaut du fournisseur » ;
- `Auto-Flash-Lite` est classé sur le délai, donc une entrée qu'il tient n'est jamais montée : un modèle qu'il partage avec un autre routeur a une entrée par niveau, nommée `<entrée>-<niveau>`, le nom sans suffixe portant le plus haut ;
- un niveau n'est fixé que là où l'on sait quelles valeurs le modèle accepte, et `check_compose_template.py` tient chaque niveau à ces valeurs, modèle par modèle : une valeur refusée est une erreur immédiate, et l'entrée ne servirait jamais. LiteLLM ne transmet aucun niveau à NVIDIA ni à Z AI, et à Cloudflare seulement si l'entrée le nomme dans `allowed_openai_params`, ce qu'aucune entrée ne fait puisque ce fournisseur compte des neurones ; aucune page ne donne ces valeurs pour les modèles d'OVHcloud et de Cent AI : ces entrées disent « non fixé », avec la raison ;
- une entrée dont le niveau est plus lent que l'attente du routeur (90 s avant le premier mot) a une attente à elle : l'entrée de Gemini 4 Hydrogen au niveau `xhigh` attend 180 s, plus de deux fois le délai médian de 76 s de ce niveau, et 240 s une réponse sans flux.

Ce niveau n'est qu'une valeur par défaut : si un client envoie son propre niveau, c'est le sien qui compte. Claude Code en envoie toujours un, donc `Auto-Code-Agent` n'est pas piloté par ces niveaux ; LibreChat et n8n n'en envoient pas, ils reçoivent le niveau fixé. Les titres de LibreChat, des réponses courtes qu'un modèle qui réfléchit pourrait laisser vides, sont demandés à `Auto-Flash-Lite`.

| Modèle | `Auto-Pro`, `Auto-Code`, `Auto-Code-Agent` | `Auto-Flash` | `Auto-Flash-Lite` |
| --- | --- | --- | --- |
| Gemini 4 Hydrogen | `xhigh` : `gemini-4-hydrogen` | `xhigh` : `gemini-4-hydrogen` | `low` : `gemini-4-hydrogen-low` |
| Gemini 3.8 Flash | `high` : `gemini-3-8-flash` | `high` : `gemini-3-8-flash` | `low` : `gemini-3-8-flash-low` |

## Les limites gratuites des fournisseurs

Un seul tableau pour tous les fournisseurs que la passerelle appelle et pour tous les types de modèles. La colonne « Comptée par » dit ce qui partage un même compteur : un modèle (ses entrées seules), un compte (toutes les entrées du fournisseur ensemble) ou une adresse IP. Les chiffres viennent du [registre des fournisseurs](PROVIDERS.md#les-fournisseurs-gratuits-examinés-ceux-retenus-et-ceux-écartés), qui donne la page lue et sa date pour chacun ; ceux de Google sont ceux de la page des limites de Google AI Studio du projet de la passerelle, niveau sans frais, lue le 2026-11-22.

<details open>
<summary>Tableau : Fournisseur · Modèles · Limite gratuite · Comptée par · Remise à zéro (26 lignes)</summary>

| Fournisseur | Modèles | Limite gratuite | Comptée par | Remise à zéro |
| --- | --- | --- | --- | --- |
| ![Google Gemini][badge-Gemini] | Gemini 4 Hydrogen, Gemini 3.8 Flash, 3.6 Flash, 3 Flash, 2.5 Flash | 5 requêtes par minute, 250 000 jetons par minute, 20 requêtes par jour | modèle et projet | minuit, heure du Pacifique |
| ![Google Gemini][badge-Gemini] | Gemini 3.5 Flash-Lite, 3.1 Flash-Lite | 15 par minute, 250 000 jetons par minute, 500 par jour | modèle et projet | minuit, heure du Pacifique |
| ![Google Gemini][badge-Gemini] | Gemini 2.5 Flash-Lite | 10 par minute, 250 000 jetons par minute, 20 par jour | modèle et projet | minuit, heure du Pacifique |
| ![Google Gemini][badge-Gemini] | Gemma 4 31B, Gemma 4 26B | 30 par minute, 16 000 jetons par minute, 14 400 par jour | modèle et projet | minuit, heure du Pacifique |
| ![Google Gemini][badge-Gemini] | Gemini Embedding 1 et 2 | 100 par minute, 30 000 jetons par minute, 1 000 par jour | modèle et projet | minuit, heure du Pacifique |
| ![Google Gemini][badge-Gemini] | Synthèse vocale : 3.8 Flash TTS, 3.8 Flash Lite TTS, 3.1 Flash TTS, 2.5 Flash TTS | 3 par minute, 10 000 jetons par minute, 10 par jour | modèle et projet | minuit, heure du Pacifique |
| ![Google Gemini][badge-Gemini] | Gemini 3.5 Transcribe | 3 par minute, 10 000 jetons par minute, 25 par jour | modèle et projet | minuit, heure du Pacifique |
| ![Google Gemini][badge-Gemini] | Gemini 3.1 Pro, 2.5 Pro, Gemini 4 Argon, Neon et Carbon | aucune : pas servis en gratuit | — | — |
| ![Groq][badge-Groq] | gpt-oss, qwen3.8-27b | 30 requêtes par minute, 8 000 jetons par minute ; 1 000 requêtes et 200 000 jetons par jour (tableau du palier gratuit, page des limites relue le 2026-12-06). Les jetons de raisonnement comptent dans le quota de jetons (sonde du 2026-11-22 : effort bas, 8 jetons de raisonnement ; haut, 562) ; une valeur d'effort que Groq ne liste pas peut recevoir un 400 | modèle et organisation | non relevé |
| ![Groq][badge-Groq] | whisper-large-v3, whisper-large-v3-turbo | 20 requêtes par minute et 2 000 par jour, 7 200 secondes d'audio par heure et 28 800 par jour (tableau du palier gratuit, page des limites relue le 2026-12-06), 25 Mo par fichier | modèle et organisation | non relevé |
| ![Groq][badge-Groq] | llama-prompt-guard-2-22m, llama-prompt-guard-2-86m | 30 requêtes par minute, 15 000 jetons par minute ; 14 400 requêtes et 500 000 jetons par jour (tableau du palier gratuit, page des limites lue le 2026-11-30) | modèle et organisation | non relevé |
| ![Groq][badge-Groq] | gpt-oss-safeguard-20b | 3 requêtes par minute, 2 000 jetons par minute ; 1 000 requêtes et 200 000 jetons par jour (tableau du palier gratuit, page des limites lue le 2026-11-30) | modèle et organisation | non relevé |
| ![Cloudflare Workers AI][badge-Cloudflare] | tous | 10 000 « neurons » par jour ; texte : 300 requêtes par minute | compte | 00:00 UTC |
| ![NVIDIA][badge-NVIDIA] (API Catalog) | tous | 40 requêtes par minute ; plafond quotidien inconnu | compte | — |
| ![OpenRouter][badge-OpenRouter] | modèles `:free` | 20 requêtes par minute, 50 par jour (1 000 une fois 10 crédits achetés) | compte | non relevé |
| ![Requesty][badge-Requesty] | modèles gratuits | 20 requêtes par minute, 200 par jour | organisation | non relevé |
| ![Kilo Gateway][badge-Kilo] | modèles gratuits, sans clé | 200 requêtes par heure | adresse IP | — |
| ![OVHcloud AI Endpoints][badge-OVHcloud] | modèles sans clé | 2 requêtes par minute, observées, écrites sur aucune page | adresse IP et modèle | — |
| ![Z AI][badge-Zai] | GLM-4.7-Flash | non publiées hors de la console du compte : inconnues | — | — |
| ![Aion Labs][badge-Aion_Labs] | six modèles de jeu de rôle, `Auto-Fiction` seul | 15 requêtes par minute, 20 000 jetons par minute et 20 000 jetons par jour, tous les modèles ensemble | compte | non relevé |
| ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | sous-ensemble de modèles, dans `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Decision`, `Auto-Rerank`, `Auto-Image` et `Auto-Image-Edit` | crédit gratuit mensuel commun à toutes ses entrées, dont le montant n'est publié sur aucune page lue (une version plus ancienne des pages disait 5 $ tous les 30 jours, sans renouvellement observé) ; limites par modèle abaissées, non chiffrées ; 402 une fois le crédit épuisé | compte | non relevé |
| ![Anthropic][badge-Anthropic] | modèles Claude, `Auto-Paid` seul | aucune : payant, sur le solde de l'organisation de la clé, que le crédit mensuel d'un forfait Claude Max (100 $), Ultra (200 $) ou Team (jusqu'à 500 $) alimente ; ce crédit expire à la fin de chaque cycle de facturation et ne couvre pas Claude Code ; sans autre crédit, une demande est refusée une fois le crédit dépensé | organisation | chaque cycle de facturation du forfait |
| ![Voyage AI][badge-Voyage_AI] | modèles de vecteurs, appelés par leur nom, dans aucun routeur, et reclasseurs, dont `Auto-Rerank` tient les deux gratuits | quota gratuit unique par modèle et par compte (200 ou 50 millions de jetons), puis facturé ; limites écrites pour le palier 1 (2 000 requêtes par minute), qui exige un moyen de paiement | compte | jamais : le quota ne se renouvelle pas |
| ![AxForge][badge-AxForge] | les modèles de texte, `Auto-Pro`, `Auto-Flash`, `Auto-Code` et `Auto-Code-Agent` | 3 millions de jetons par période de 30 jours pour tout le compte, après une vérification de carte sans débit, et un appel à la fois sur un compte gratuit, servi après les clients payants, avec 8 places par modèle de chat partagées entre tous les comptes gratuits ; 120 appels par minute et par clé pour chaque type d'appel, aucune limite par jour (page des limites, relue le 2026-12-07) | compte | glissant, 30 jours |
| ![Synap][badge-Synap] | `qwen3-coder-30b`, dans `Auto-Flash`, `Auto-Code` et `Auto-Code-Agent` | 100 000 jetons et 50 requêtes par jour (10 par minute) les 7 premiers jours d'un compte, puis 50 000 jetons et 10 requêtes par jour ; réponses de 4 096 jetons au plus ; un plafond quotidien commun à tous les comptes gratuits (page de l'offre gratuite, lue le 2026-12-12) | compte Google ou adresse électronique, et adresse IP : la limite atteinte la première joue | 00:00 UTC |
| ![Mistral][badge-Mistral] | tous | aucune : payant, sur un solde prépayé | compte | — |
| ![DeepSeek][badge-DeepSeek] | tous | aucune : payant, sur un solde prépayé | compte | — |
| ![OmniRoute][badge-OmniRoute] | tous | agrégateur local, aucun quota à lui | — | — |
| Playground anonyme de Cloudflare (par OmniRoute) | les entrées `omniroute-cfp-*` | aucune limite lue | — | — |
| AI Horde (par OmniRoute) | les modèles d'image `omniroute-aihorde-*`, membres d'`Auto-Image` | aucune limite lue ; une demande anonyme attend derrière celles des comptes | — | — |

</details>

Gemini 3.7 Flash ne figure pas du tout dans la liste de la page de Google : son point d'accès route vers Gemini 3.8 Flash (page des dépréciations, lue le 2026-11-24) et on ne sait pas s'il a un compteur à lui. Il est donc placé juste derrière Gemini 3.8 Flash, comme un jumeau : si le compteur est partagé, la place coûte un refus immédiat, s'il est à lui, elle donne 20 requêtes de plus par jour. Pour trancher, envoyer une requête à l'entrée de Gemini 3.7 Flash et regarder quel compteur bouge dans la page d'utilisation d'AI Studio.

Ce que ça change, en clair :

- **Quand le compteur est celui d'un modèle**, toutes les entrées de ce modèle chez ce fournisseur le partagent, quel que soit leur niveau de réflexion. Par exemple, les têtes de `Auto-Pro` et de `Auto-Flash` n'ont que 20 requêtes par jour : les entrées de Gemini 4 Hydrogen, à chacun de leurs niveaux, puisent dans les mêmes 20, et celles de Gemini 3.8 Flash dans les mêmes 20 aussi. Les Flash-Lite ont 500 requêtes par jour chacun : c'est pourquoi ils ouvrent `Auto-Flash-Lite` et pourquoi les entrées Hydrogen et 3.8 Flash y sont en dernier.
- **Quand le compteur est celui d'un compte ou d'une adresse IP**, toutes les entrées du fournisseur le partagent, quel que soit le modèle : une fois épuisé, chacune répond par un refus, et la cascade passe au membre suivant.

## Les routeurs

Dans chaque tableau, le rang 1 est la tête du routeur : son alias l'appelle, et la cascade que LiteLLM reçoit commence au rang 2, sans elle. Le gabarit écrit la tête en premier dans la cascade et l'en retire au rendu, parce que LiteLLM rappelle une seconde fois une tête qui a échoué quand sa cascade la tient aussi ([BerriAI/litellm#54968](https://github.com/BerriAI/litellm/issues/54968)) : c'est un contournement, à retirer quand LiteLLM sera corrigé. Sans la clé de son fournisseur, la tête est le premier membre qui reste, et c'est lui que l'alias appelle et que le rendu retire. « Niveau » dit ce que fixe le gabarit : un niveau entre apostrophes inversées s'il en fixe un, sinon « défaut du fournisseur » ou « non fixé », suivi de la raison. « Indice » et « Délai » sont ceux du niveau où l'entrée est appelée, « (estimé) » marquant un indice tiré de l'indice de capacités d'Epoch AI faute d'indice d'Artificial Analysis. Un tiret veut dire qu'aucun chiffre ne s'applique.

`Auto` n'a pas de tableau : il n'a aucun membre à lui. C'est une entrée qui choisit, pour chaque requête, entre `Auto-Flash-Lite` (niveau `SIMPLE`), `Auto-Flash` (`MEDIUM`) et `Auto-Pro` (`COMPLEX` et `REASONING`) par le classement heuristique de LiteLLM, et la cascade qui s'applique ensuite est celle du routeur choisi, décrite ci-dessous. Elle ne change aucune cascade, et le [README](GATEWAY.md#choisir-à-la-place-du-client--le-routeur-auto) dit comment elle se comporte.

### `Auto-Pro`

Raisonnement long, le temps n'est pas borné.

<details open>
<summary>Tableau : Rang · Entrée · Fournisseur · Facturation · Niveau · Indice · Délai · Raison (38 lignes)</summary>

| Rang | Entrée | Fournisseur | Facturation | Niveau | Indice | Délai | Raison |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 (tête) | `gemini-4-hydrogen` | Google AI Studio | à la requête, quota par modèle | `xhigh` | 54,0 | 41,7 s | indice AA 54,0, 41,7 s avant le premier mot |
| 2 | `kimi-k3-1-pro-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 47,0 | 165,5 s | indice AA 47,0, 165,5 s avant le premier mot |
| 3 | `step-5-preview-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 40,0 | 28,1 s | indice AA 40,0, 28,1 s avant le premier mot |
| 4 | `gemini-3-8-flash` | Google AI Studio | à la requête, quota par modèle | `high` | 31,0 | 21,5 s | indice AA 31,0, 21,5 s avant le premier mot |
| 5 | `gemini-3-7-flash` | Google AI Studio | à la requête, quota par modèle | défaut du fournisseur | 29,9 (estimé) | — | placé à la main : Its endpoint routes to gemini-3.8-flash (ai.google.dev/gemini-api/docs/deprecations, read 2026-11-24), so it is a twin of that model, placed directly behind it, and whether it has a counter of its own is not established: if the counter is shared the place costs one refusal, if it is its own the place gives 20 requests a day more. Not placed by its figures, which are an estimate from the capabilities index |
| 6 | `inkling-2-small-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 31,0 | 37,3 s | indice AA 31,0, 37,3 s avant le premier mot |
| 7 | `deepseek-v4-1-flash-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | 31,5 (estimé) | — | indice estimé 31,5 d'après l'ECI Epoch 159,2 |
| 8 | `ling-3-1-flash-1019-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 30,0 | — | indice AA 30,0 |
| 9 | `qwen3-8-flash-next-axforge` | ![AxForge][badge-AxForge] | allocation du compte, 3 millions de jetons par 30 jours | non fixé : valeurs acceptées non publiées | 28,0 | 49,9 s | indice AA 28,0, 49,9 s avant le premier mot |
| 10 | `minimax-m3-1-flash-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 29,0 | 51,6 s | indice AA 29,0, 51,6 s avant le premier mot |
| 11 | `minimax-m3-1-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 29,0 | 51,6 s | indice AA 29,0, 51,6 s avant le premier mot |
| 12 | `glm-5-3-flash-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 28,0 | 90,1 s | indice AA 28,0, 90,1 s avant le premier mot |
| 13 | `glm-5-3-flash-axforge` | ![AxForge][badge-AxForge] | allocation du compte, 3 millions de jetons par 30 jours | non fixé : valeurs acceptées non publiées | 28,0 | 90,1 s | indice AA 28,0, 90,1 s avant le premier mot |
| 14 | `mistral-large-4-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 26,0 | 42,6 s | indice AA 26,0, 42,6 s avant le premier mot |
| 15 | `mimo-v2-6-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 27,0 | 48,4 s | indice AA 27,0, 48,4 s avant le premier mot |
| 16 | `mimo-v2-6-flash-axforge` | ![AxForge][badge-AxForge] | allocation du compte, 3 millions de jetons par 30 jours | non fixé : valeurs acceptées non publiées | 27,0 | 48,4 s | indice AA 27,0, 48,4 s avant le premier mot |
| 17 | `muse-spark-open-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 25,0 | 8,6 s | indice AA 25,0, 8,6 s avant le premier mot |
| 18 | `gpt-5-2-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 24,5 (estimé) | — | indice estimé 24,5 d'après l'ECI Epoch 154,5 |
| 19 | `gpt-5-2-fast-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 24,5 (estimé) | — | indice estimé 24,5 d'après l'ECI Epoch 154,5 |
| 20 | `nemotron-super-vl-free` | ![OpenRouter][badge-OpenRouter] (:free) | à la requête, compteur commun | non fixé : aucun niveau publié pour ce modèle | 14,0 | 9,7 s | sous le plancher de 22,4 : après ceux qui le respectent ; indice AA 14,0, 9,7 s avant le premier mot |
| 21 | `nemotron-super-vl-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 14,0 | 9,7 s | sous le plancher de 22,4 : après ceux qui le respectent ; indice AA 14,0, 9,7 s avant le premier mot |
| 22 | `nemotron-super-vl-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 14,0 | 9,7 s | sous le plancher de 22,4 : après ceux qui le respectent ; indice AA 14,0, 9,7 s avant le premier mot |
| 23 | `nemotron-super-vl-kilo` | ![Kilo Gateway][badge-Kilo] | à la requête, par adresse IP | non fixé : aucun niveau publié pour ce modèle | 14,0 | 9,7 s | sous le plancher de 22,4 : après ceux qui le respectent ; indice AA 14,0, 9,7 s avant le premier mot |
| 24 | `qwen3-5-397b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | 13,6 (estimé) | — | sous le plancher de 22,4 : après ceux qui le respectent ; indice estimé 13,6 d'après l'ECI Epoch 147,9 |
| 25 | `nemotron-ultra-free` | ![OpenRouter][badge-OpenRouter] (:free) | à la requête, compteur commun | `high` | 12,0 | 4,6 s | sous le plancher de 22,4 : après ceux qui le respectent ; indice AA 12,0, 4,6 s avant le premier mot |
| 26 | `nemotron-ultra-requesty` | ![Requesty][badge-Requesty] | à la requête, compteur commun | `max` | 12,0 | 4,6 s | sous le plancher de 22,4 : après ceux qui le respectent ; indice AA 12,0, 4,6 s avant le premier mot |
| 27 | `nemotron-ultra-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 12,0 | 4,6 s | sous le plancher de 22,4 : après ceux qui le respectent ; indice AA 12,0, 4,6 s avant le premier mot |
| 28 | `nemotron-ultra-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 12,0 | 4,6 s | sous le plancher de 22,4 : après ceux qui le respectent ; indice AA 12,0, 4,6 s avant le premier mot |
| 29 | `nemotron-ultra-kilo` | ![Kilo Gateway][badge-Kilo] | à la requête, par adresse IP | `high` | 12,0 | 4,6 s | sous le plancher de 22,4 : après ceux qui le respectent ; indice AA 12,0, 4,6 s avant le premier mot |
| 30 | `gpt-oss-120b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | 4,3 (estimé) | — | sous le plancher de 22,4 : après ceux qui le respectent ; indice estimé 4,3 d'après l'ECI Epoch 140,3 |
| 31 | `nemotron-reasoning-free` | ![OpenRouter][badge-OpenRouter] (:free) | à la requête, compteur commun | non fixé : aucun niveau publié pour ce modèle | — | — | non mesuré : en queue des gratuits |
| 32 | `nemotron-reasoning-requesty` | ![Requesty][badge-Requesty] | à la requête, compteur commun | `max` | — | — | non mesuré : en queue des gratuits |
| 33 | `nemotron-reasoning-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 34 | `nemotron-reasoning-kilo` | ![Kilo Gateway][badge-Kilo] | à la requête, par adresse IP | non fixé : aucun niveau publié pour ce modèle | — | — | non mesuré : en queue des gratuits |
| 35 | `omniroute-free-reasoning` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | route virtuelle : dernier recours |

</details>

### `Auto-Flash`

L'assistant de tous les jours : le meilleur score, au prix d'une attente plus longue.

<details open>
<summary>Tableau : Rang · Entrée · Fournisseur · Facturation · Niveau · Indice · Délai · Raison (116 lignes)</summary>

| Rang | Entrée | Fournisseur | Facturation | Niveau | Indice | Délai | Raison |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 (tête) | `gemini-4-hydrogen` | Google AI Studio | à la requête, quota par modèle | `xhigh` | 54,0 | 41,7 s | indice AA 54,0, 41,7 s avant le premier mot |
| 2 | `kimi-k3-1-pro-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 47,0 | 165,5 s | indice AA 47,0, 165,5 s avant le premier mot |
| 3 | `step-5-preview-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 40,0 | 28,1 s | indice AA 40,0, 28,1 s avant le premier mot |
| 4 | `gemini-3-8-flash` | Google AI Studio | à la requête, quota par modèle | `high` | 31,0 | 21,5 s | indice AA 31,0, 21,5 s avant le premier mot |
| 5 | `gemini-3-7-flash` | Google AI Studio | à la requête, quota par modèle | défaut du fournisseur | 29,9 (estimé) | — | placé à la main : Its endpoint routes to gemini-3.8-flash (ai.google.dev/gemini-api/docs/deprecations, read 2026-11-24), so it is a twin of that model, placed directly behind it, and whether it has a counter of its own is not established: if the counter is shared the place costs one refusal, if it is its own the place gives 20 requests a day more. Not placed by its figures, which are an estimate from the capabilities index |
| 6 | `inkling-2-small-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 31,0 | 37,3 s | indice AA 31,0, 37,3 s avant le premier mot |
| 7 | `deepseek-v4-1-flash-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | 31,5 (estimé) | — | indice estimé 31,5 d'après l'ECI Epoch 159,2 |
| 8 | `ling-3-1-flash-1019-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 30,0 | — | indice AA 30,0 |
| 9 | `muse-ember-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 29,8 (estimé) | — | indice estimé 29,8 d'après l'ECI Epoch 158,1 |
| 10 | `qwen3-8-flash-next-axforge` | ![AxForge][badge-AxForge] | allocation du compte, 3 millions de jetons par 30 jours | non fixé : valeurs acceptées non publiées | 28,0 | 49,9 s | indice AA 28,0, 49,9 s avant le premier mot |
| 11 | `minimax-m3-1-flash-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 29,0 | 51,6 s | indice AA 29,0, 51,6 s avant le premier mot |
| 12 | `minimax-m3-1-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 29,0 | 51,6 s | indice AA 29,0, 51,6 s avant le premier mot |
| 13 | `glm-5-3-flash-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 28,0 | 90,1 s | indice AA 28,0, 90,1 s avant le premier mot |
| 14 | `glm-5-3-flash-axforge` | ![AxForge][badge-AxForge] | allocation du compte, 3 millions de jetons par 30 jours | non fixé : valeurs acceptées non publiées | 28,0 | 90,1 s | indice AA 28,0, 90,1 s avant le premier mot |
| 15 | `mistral-large-4-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 26,0 | 42,6 s | indice AA 26,0, 42,6 s avant le premier mot |
| 16 | `mimo-v2-6-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 27,0 | 48,4 s | indice AA 27,0, 48,4 s avant le premier mot |
| 17 | `mimo-v2-6-flash-axforge` | ![AxForge][badge-AxForge] | allocation du compte, 3 millions de jetons par 30 jours | non fixé : valeurs acceptées non publiées | 27,0 | 48,4 s | indice AA 27,0, 48,4 s avant le premier mot |
| 18 | `gemini-3-6-flash` | Google AI Studio | à la requête, quota par modèle | `high` | 25,5 (estimé) | — | indice estimé 25,5 d'après l'ECI Epoch 155,1 |
| 19 | `muse-spark-open-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 25,0 | 8,6 s | indice AA 25,0, 8,6 s avant le premier mot |
| 20 | `gpt-5-2-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 24,5 (estimé) | — | indice estimé 24,5 d'après l'ECI Epoch 154,5 |
| 21 | `gpt-5-2-fast-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 24,5 (estimé) | — | indice estimé 24,5 d'après l'ECI Epoch 154,5 |
| 22 | `qwen3-8-27b-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 20,0 | 123,3 s | indice AA 20,0, 123,3 s avant le premier mot |
| 23 | `gemini-3-flash-preview` | Google AI Studio | à la requête, quota par modèle | `high` | 21,4 (estimé) | — | indice estimé 21,4 d'après l'ECI Epoch 152,3 |
| 24 | `qwen3-8-27b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | 21,8 (estimé) | — | indice estimé 21,8 d'après l'ECI Epoch 152,6 |
| 25 | `kimi-k2-7-code-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 19,4 (estimé) | — | indice estimé 19,4 d'après l'ECI Epoch 151,1 |
| 26 | `gpt-5-1-thinking-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 19,0 (estimé) | — | indice estimé 19,0 d'après l'ECI Epoch 150,9 |
| 27 | `gpt-5-1-thinking-fast-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 19,0 (estimé) | — | indice estimé 19,0 d'après l'ECI Epoch 150,9 |
| 28 | `nemotron-super-vl-free` | ![OpenRouter][badge-OpenRouter] (:free) | à la requête, compteur commun | non fixé : aucun niveau publié pour ce modèle | 14,0 | 9,7 s | indice AA 14,0, 9,7 s avant le premier mot |
| 29 | `nemotron-super-vl-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 14,0 | 9,7 s | indice AA 14,0, 9,7 s avant le premier mot |
| 30 | `nemotron-super-vl-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 14,0 | 9,7 s | indice AA 14,0, 9,7 s avant le premier mot |
| 31 | `nemotron-super-vl-kilo` | ![Kilo Gateway][badge-Kilo] | à la requête, par adresse IP | non fixé : aucun niveau publié pour ce modèle | 14,0 | 9,7 s | indice AA 14,0, 9,7 s avant le premier mot |
| 32 | `glm-4-7-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 15,4 (estimé) | — | indice estimé 15,4 d'après le score LMArena 1350,7 (LMArena, jeu de données lmarena-ai/leaderboard-dataset, CC BY 4.0) |
| 33 | `glm-4-5v-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 14,4 (estimé) | — | indice estimé 14,4 d'après le score LMArena 1332,6 (LMArena, jeu de données lmarena-ai/leaderboard-dataset, CC BY 4.0) |
| 34 | `qwen3-5-397b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | 13,6 (estimé) | — | indice estimé 13,6 d'après l'ECI Epoch 147,9 |
| 35 | `qwen3-6-plus-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 15,4 (estimé) | — | indice estimé 15,4 d'après l'ECI Epoch 148,9 |
| 36 | `inkling-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 14,4 (estimé) | — | indice estimé 14,4 d'après l'ECI Epoch 148,3 |
| 37 | `qwen3-5-plus-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 12,4 (estimé) | — | indice estimé 12,4 d'après l'ECI Epoch 147,2 |
| 38 | `qwen3-6-27b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 11,7 (estimé) | — | indice estimé 11,7 d'après l'ECI Epoch 146,8 |
| 39 | `gpt-5-4-nano-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 11,3 (estimé) | — | indice estimé 11,3 d'après l'ECI Epoch 146,4 |
| 40 | `deepseek-v3-2-thinking-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 11,1 (estimé) | — | indice estimé 11,1 d'après l'ECI Epoch 146,2 |
| 41 | `gpt-5-mini-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 10,9 (estimé) | — | indice estimé 10,9 d'après l'ECI Epoch 146,0 |
| 42 | `qwen3-8-27b-axforge` | ![AxForge][badge-AxForge] | allocation du compte, 3 millions de jetons par 30 jours | non fixé : valeurs acceptées non publiées | 10,0 | 4,9 s | indice AA 10,0, 4,9 s avant le premier mot |
| 43 | `qwen3-8-27b-groq` | ![Groq][badge-Groq] | au jeton | défaut du fournisseur : ne réfléchit pas par défaut, et `Auto-Flash-Lite` ne monte pas de niveau | 10,0 | 4,9 s | indice AA 10,0, 4,9 s avant le premier mot |
| 44 | `o4-mini-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 10,0 (estimé) | — | indice estimé 10,0 d'après l'ECI Epoch 145,2 |
| 45 | `gemma-4-31b-gemini` | Google AI Studio | à la requête, quota par modèle | non fixé : LiteLLM envoie à Gemma un budget que Google ne documente pas | 8,7 (estimé) | — | indice estimé 8,7 d'après l'ECI Epoch 144,1 |
| 46 | `gemma-4-31b-free` | ![OpenRouter][badge-OpenRouter] (:free) | à la requête, compteur commun | non fixé : aucun niveau publié pour ce modèle | 8,7 (estimé) | — | indice estimé 8,7 d'après l'ECI Epoch 144,1 |
| 47 | `qwen3-6-35b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 8,7 (estimé) | — | indice estimé 8,7 d'après l'ECI Epoch 144,1 |
| 48 | `qwen3-5-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 8,4 (estimé) | — | indice estimé 8,4 d'après l'ECI Epoch 143,9 |
| 49 | `qwen3-6-35b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | 8,7 (estimé) | — | indice estimé 8,7 d'après l'ECI Epoch 144,1 |
| 50 | `glm-4-7-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 7,9 (estimé) | — | indice estimé 7,9 d'après l'ECI Epoch 143,4 |
| 51 | `mistral-medium-3-5-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 5,0 | 25,2 s | indice AA 5,0, 25,2 s avant le premier mot |
| 52 | `gemma-4-31b-requesty` | ![Requesty][badge-Requesty] | à la requête, compteur commun | `high` | 4,0 | 26,9 s | indice AA 4,0, 26,9 s avant le premier mot |
| 53 | `gpt-oss-120b-groq` | ![Groq][badge-Groq] | au jeton | défaut du fournisseur | 4,3 (estimé) | — | indice estimé 4,3 d'après l'ECI Epoch 140,3 |
| 54 | `gpt-oss-120b-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | défaut du fournisseur | 4,3 (estimé) | — | indice estimé 4,3 d'après l'ECI Epoch 140,3 |
| 55 | `gpt-oss-120b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 4,3 (estimé) | — | indice estimé 4,3 d'après l'ECI Epoch 140,3 |
| 56 | `omniroute-cfp-gpt-oss-120b` | ![OmniRoute][badge-OmniRoute] (Cloudflare AI Playground) | gratuit, sans compte, limite non lue | défaut du fournisseur | 4,3 (estimé) | — | indice estimé 4,3 d'après l'ECI Epoch 140,3 |
| 57 | `kimi-k2-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 5,4 (estimé) | — | indice estimé 5,4 d'après l'ECI Epoch 141,2 |
| 58 | `deepseek-v3-1-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 4,9 (estimé) | — | indice estimé 4,9 d'après l'ECI Epoch 140,8 |
| 59 | `gemini-2-5-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 4,9 (estimé) | — | indice estimé 4,9 d'après l'ECI Epoch 140,8 |
| 60 | `gpt-oss-120b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | 4,3 (estimé) | — | indice estimé 4,3 d'après l'ECI Epoch 140,3 |
| 61 | `gpt-5-nano-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 3,1 (estimé) | — | indice estimé 3,1 d'après l'ECI Epoch 139,2 |
| 62 | `qwen-3-14b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 0,0 (estimé) | — | sous le plancher de 4,9 : après ceux qui le respectent ; indice estimé 0,0 d'après l'ECI Epoch 136,1 |
| 63 | `qwen-3-30b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 0,0 (estimé) | — | sous le plancher de 4,9 : après ceux qui le respectent ; indice estimé 0,0 d'après l'ECI Epoch 134,3 |
| 64 | `qwen-3-32b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 0,4 (estimé) | — | sous le plancher de 4,9 : après ceux qui le respectent ; indice estimé 0,4 d'après l'ECI Epoch 136,9 |
| 65 | `llama-3-1-8b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 0,0 (estimé) | — | sous le plancher de 4,9 : après ceux qui le respectent ; indice estimé 0,0 d'après l'ECI Epoch 111,0 |
| 66 | `mistral-nemo-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 0,0 (estimé) | — | sous le plancher de 4,9 : après ceux qui le respectent ; indice estimé 0,0 d'après l'ECI Epoch 114,0 |
| 67 | `o1-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 68 | `glyph-cluster-kilo` | ![Kilo Gateway][badge-Kilo] | à la requête, par adresse IP | non fixé : Kilo ne prend pas `reasoning_effort` pour ce modèle | — | — | non mesuré : en queue des gratuits |
| 69 | `qwen3-coder-30b-a3b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 70 | `qwen3-vl-instruct-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 71 | `qwen3-7-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 72 | `qwen3-8-omni-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 73 | `nova-2-lite-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 74 | `seed-2-1-turbo-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 75 | `apex-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 76 | `mercury-3-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 77 | `ling-3-0-flash-vl-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 78 | `lfm2-5-24b-a2b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 79 | `longcat-2-5-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 80 | `codestral-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 81 | `ministral-14b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 82 | `ministral-3b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 83 | `ministral-8b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 84 | `nemotron-3-super-120b-a12b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 85 | `nemotron-nano-12b-v2-vl-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 86 | `nemotron-nano-9b-v2-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 87 | `gpt-5-1-codex-max-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 88 | `hy4-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 89 | `glm-4-7-flashx-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 90 | `glm-5v-turbo-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 91 | `mistral-small-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 92 | `llama-3-3-70b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 93 | `qwen3-6-27b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 94 | `nemotron3-omni-30b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | — | — | non mesuré : en queue des gratuits |
| 95 | `mistral-small-3-2-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | — | — | non mesuré : en queue des gratuits |
| 96 | `qwen3-coder-30b-synap` | ![Synap][badge-Synap] | un seul modèle gratuit, 100 000 jetons par jour puis 50 000, compteur du compte et de l'adresse | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 97 | `openrouter-auto-free` | ![OpenRouter][badge-OpenRouter] (:free) | à la requête, compteur commun | non fixé : routeur qui choisit un modèle par requête | — | — | route virtuelle : dernier recours |
| 98 | `kilo-auto-free` | ![Kilo Gateway][badge-Kilo] | à la requête, par adresse IP | non fixé : non vérifié chez ce fournisseur | — | — | route virtuelle : dernier recours |
| 99 | `kilo-openrouter-free` | ![Kilo Gateway][badge-Kilo] | à la requête, par adresse IP | non fixé : non vérifié chez ce fournisseur | — | — | route virtuelle : dernier recours |
| 100 | `omniroute-free-auto` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | route virtuelle : dernier recours |

</details>

### `Auto-Flash-Lite`

Demandes simples et courtes : le score moins 3 points par seconde d'attente, puis les membres sans indice, puis ceux qui partagent un quota.

<details open>
<summary>Tableau : Rang · Entrée · Fournisseur · Facturation · Niveau · Indice · Délai · Raison (75 lignes)</summary>

| Rang | Entrée | Fournisseur | Facturation | Niveau | Indice | Délai | Raison |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 (tête) | `gemini-3-5-flash-lite` | Google AI Studio | à la requête, quota par modèle | défaut du fournisseur | 12,0 | 4,8 s | indice AA 12,0, 4,8 s avant le premier mot |
| 2 | `gemini-3-1-flash-lite` | Google AI Studio | à la requête, quota par modèle | défaut du fournisseur | 6,0 | 9,5 s | indice AA 6,0, 9,5 s avant le premier mot |
| 3 | `lfm-3-1-7b-free` | ![OpenRouter][badge-OpenRouter] (:free) | à la requête, compteur commun | non fixé : `Auto-Flash-Lite` ne monte pas de niveau | 6,0 | 9,7 s | indice AA 6,0, 9,7 s avant le premier mot |
| 4 | `nemotron-lightning-free` | ![OpenRouter][badge-OpenRouter] (:free) | à la requête, compteur commun | non fixé : `Auto-Flash-Lite` ne monte pas de niveau | 6,0 | 11,5 s | indice AA 6,0, 11,5 s avant le premier mot |
| 5 | `nemotron-lightning-requesty` | ![Requesty][badge-Requesty] | à la requête, compteur commun | non fixé : `Auto-Flash-Lite` ne monte pas de niveau | 6,0 | 11,5 s | indice AA 6,0, 11,5 s avant le premier mot |
| 6 | `nemotron-lightning-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : `Auto-Flash-Lite` ne monte pas de niveau | 6,0 | 11,5 s | indice AA 6,0, 11,5 s avant le premier mot |
| 7 | `nemotron-lightning-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | 6,0 | 11,5 s | indice AA 6,0, 11,5 s avant le premier mot |
| 8 | `nemotron-lightning-kilo` | ![Kilo Gateway][badge-Kilo] | à la requête, par adresse IP | non fixé : `Auto-Flash-Lite` ne monte pas de niveau | 6,0 | 11,5 s | indice AA 6,0, 11,5 s avant le premier mot |
| 9 | `nemotron-3-5-lightning-axforge` | ![AxForge][badge-AxForge] | gratuit, vérifié par une personne : voir le commentaire de l'entrée | non fixé : la veille ne règle aucun niveau | 6,0 | 11,5 s | indice AA 6,0, 11,5 s avant le premier mot |
| 10 | `inkling-2-small-nvidia` | ![NVIDIA][badge-NVIDIA] | gratuit, vérifié par une personne : voir le commentaire de l'entrée | non fixé : la veille ne règle aucun niveau | 31,0 | 37,3 s | indice AA 31,0, 37,3 s avant le premier mot |
| 11 | `inkling-2-mini-vercel` | Vercel AI Gateway | à compléter | non fixé : à compléter | 20,0 | 35,1 s | indice AA 20,0, 35,1 s avant le premier mot |
| 12 | `inkling-2-mini-axforge` | ![AxForge][badge-AxForge] | gratuit, vérifié par une personne : voir le commentaire de l'entrée | non fixé : la veille ne règle aucun niveau | 20,0 | 35,1 s | indice AA 20,0, 35,1 s avant le premier mot |
| 13 | `inkling-2-mini-nvidia` | ![NVIDIA][badge-NVIDIA] | gratuit, vérifié par une personne : voir le commentaire de l'entrée | non fixé : la veille ne règle aucun niveau | 20,0 | 35,1 s | indice AA 20,0, 35,1 s avant le premier mot |
| 14 | `qwen3-next-80b-a3b-instruct-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 1,0 s | aucun indice, 1,0 s avant le premier mot |
| 15 | `gpt-4-1-nano-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 1,1 s | aucun indice, 1,1 s avant le premier mot |
| 16 | `llama-4-maverick-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 1,1 s | aucun indice, 1,1 s avant le premier mot |
| 17 | `llama-4-scout-17b-16e-instruct-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | non fixé : LiteLLM ne le transmet pas à ce fournisseur | — | 1,1 s | aucun indice, 1,1 s avant le premier mot |
| 18 | `llama-4-scout-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 1,1 s | aucun indice, 1,1 s avant le premier mot |
| 19 | `omniroute-cfp-llama-4-scout` | ![OmniRoute][badge-OmniRoute] (Cloudflare AI Playground) | gratuit, sans compte, limite non lue | défaut du fournisseur | — | 1,1 s | aucun indice, 1,1 s avant le premier mot |
| 20 | `nova-micro-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 1,2 s | aucun indice, 1,2 s avant le premier mot |
| 21 | `qwen3-coder-next-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 1,6 s | aucun indice, 1,6 s avant le premier mot |
| 22 | `nova-lite-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 1,6 s | aucun indice, 1,6 s avant le premier mot |
| 23 | `llama-3-3-70b-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | non fixé : LiteLLM ne le transmet pas à ce fournisseur | — | 1,6 s | aucun indice, 1,6 s avant le premier mot |
| 24 | `llama-3-3-70b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 1,6 s | aucun indice, 1,6 s avant le premier mot |
| 25 | `omniroute-cfp-llama-3-3-70b` | ![OmniRoute][badge-OmniRoute] (Cloudflare AI Playground) | gratuit, sans compte, limite non lue | défaut du fournisseur | — | 1,6 s | aucun indice, 1,6 s avant le premier mot |
| 26 | `gpt-4-1-mini-fast-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 1,8 s | aucun indice, 1,8 s avant le premier mot |
| 27 | `gpt-4-1-mini-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 1,8 s | aucun indice, 1,8 s avant le premier mot |
| 28 | `gpt-4o-mini-fast-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 1,8 s | aucun indice, 1,8 s avant le premier mot |
| 29 | `gpt-4o-mini-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 1,8 s | aucun indice, 1,8 s avant le premier mot |
| 30 | `gpt-4-1-fast-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 1,9 s | aucun indice, 1,9 s avant le premier mot |
| 31 | `gpt-4-1-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 1,9 s | aucun indice, 1,9 s avant le premier mot |
| 32 | `gemma-3-12b-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : `Auto-Flash-Lite` ne monte pas de niveau | — | 2,0 s | aucun indice, 2,0 s avant le premier mot |
| 33 | `gpt-4o-fast-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 2,2 s | aucun indice, 2,2 s avant le premier mot |
| 34 | `gpt-4o-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 2,2 s | aucun indice, 2,2 s avant le premier mot |
| 35 | `gemma-3-4b-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : `Auto-Flash-Lite` ne monte pas de niveau | — | 2,3 s | aucun indice, 2,3 s avant le premier mot |
| 36 | `mistral-large-3-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 3,2 s | aucun indice, 3,2 s avant le premier mot |
| 37 | `nova-pro-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 3,4 s | aucun indice, 3,4 s avant le premier mot |
| 38 | `command-a-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 7,1 s | aucun indice, 7,1 s avant le premier mot |
| 39 | `gpt-5-1-codex-mini-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 9,1 s | aucun indice, 9,1 s avant le premier mot |
| 40 | `gpt-5-1-codex-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 9,7 s | aucun indice, 9,7 s avant le premier mot |
| 41 | `ling-3-0-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 9,7 s | aucun indice, 9,7 s avant le premier mot |
| 42 | `step-3-7-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 12,6 s | aucun indice, 12,6 s avant le premier mot |
| 43 | `deepseek-r1-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 16,3 s | aucun indice, 16,3 s avant le premier mot |
| 44 | `glm-4-5-air-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 22,6 s | aucun indice, 22,6 s avant le premier mot |
| 45 | `minimax-m2-5-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 23,4 s | aucun indice, 23,4 s avant le premier mot |
| 46 | `hy3-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | 34,8 s | aucun indice, 34,8 s avant le premier mot |
| 47 | `gemini-4-hydrogen-low` | Google AI Studio | à la requête, quota par modèle | `low` | 27,0 | 5,7 s | indice AA 27,0, 5,7 s avant le premier mot ; quota partagé avec un autre routeur : après les membres à quota propre |
| 48 | `gemini-3-8-flash-low` | Google AI Studio | à la requête, quota par modèle | `low` | 22,0 | 5,5 s | indice AA 22,0, 5,5 s avant le premier mot ; quota partagé avec un autre routeur : après les membres à quota propre |
| 49 | `qwen3-8-27b-groq` | ![Groq][badge-Groq] | au jeton | défaut du fournisseur : ne réfléchit pas par défaut, et `Auto-Flash-Lite` ne monte pas de niveau | 10,0 | 4,9 s | indice AA 10,0, 4,9 s avant le premier mot ; quota partagé avec un autre routeur : après les membres à quota propre |
| 50 | `minimax-m2-7-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 51 | `gemini-2-5-flash-lite-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 52 | `gpt-oss-20b-groq` | ![Groq][badge-Groq] | au jeton | défaut du fournisseur | — | — | non mesuré : en queue des gratuits |
| 53 | `gpt-oss-20b-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | défaut du fournisseur | — | — | non mesuré : en queue des gratuits |
| 54 | `gpt-oss-20b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 55 | `omniroute-cfp-gpt-oss-20b` | ![OmniRoute][badge-OmniRoute] (Cloudflare AI Playground) | gratuit, sans compte, limite non lue | défaut du fournisseur | — | — | non mesuré : en queue des gratuits |
| 56 | `gemma-4-26b-gemini` | Google AI Studio | à la requête, quota par modèle | défaut du fournisseur | — | — | non mesuré : en queue des gratuits |
| 57 | `gemma-4-26b-free` | ![OpenRouter][badge-OpenRouter] (:free) | à la requête, compteur commun | non fixé : `Auto-Flash-Lite` ne monte pas de niveau | — | — | non mesuré : en queue des gratuits |
| 58 | `gemma-4-26b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 59 | `gemma-4-26b-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | non fixé : LiteLLM ne le transmet pas à ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 60 | `omniroute-cfp-gemma-4-26b` | ![OmniRoute][badge-OmniRoute] (Cloudflare AI Playground) | gratuit, sans compte, limite non lue | défaut du fournisseur | — | — | non mesuré : en queue des gratuits |
| 61 | `qwen2-5-coder-32b-instruct-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | non fixé : LiteLLM ne le transmet pas à ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 62 | `omniroute-cfp-qwen2-5-coder-32b` | ![OmniRoute][badge-OmniRoute] (Cloudflare AI Playground) | gratuit, sans compte, limite non lue | défaut du fournisseur | — | — | non mesuré : en queue des gratuits |
| 63 | `mistral-small-3-1-24b-instruct-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | non fixé : LiteLLM ne le transmet pas à ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 64 | `omniroute-cfp-mistral-small-3-1-24b` | ![OmniRoute][badge-OmniRoute] (Cloudflare AI Playground) | gratuit, sans compte, limite non lue | défaut du fournisseur | — | — | non mesuré : en queue des gratuits |
| 65 | `llama-3-2-11b-vision-instruct-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | non fixé : LiteLLM ne le transmet pas à ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 66 | `mistral-7b-instruct-v0-2-lora-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | défaut du fournisseur | — | — | non mesuré : en queue des gratuits |
| 67 | `granite-4-0-h-micro-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | non fixé : LiteLLM ne le transmet pas à ce fournisseur | — | — | non mesuré : en queue des gratuits |
| 68 | `omniroute-cfp-granite-4-0-h-micro` | ![OmniRoute][badge-OmniRoute] (Cloudflare AI Playground) | gratuit, sans compte, limite non lue | défaut du fournisseur | — | — | non mesuré : en queue des gratuits |
| 69 | `nemotron-bolt-e4b-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : `Auto-Flash-Lite` ne monte pas de niveau | — | — | non mesuré : en queue des gratuits |
| 70 | `gpt-oss-20b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : `Auto-Flash-Lite` ne monte pas de niveau | — | — | non mesuré : en queue des gratuits |
| 71 | `gemma-4-26b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : `Auto-Flash-Lite` ne monte pas de niveau | — | — | non mesuré : en queue des gratuits |
| 72 | `nemotron3-nano-30b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : `Auto-Flash-Lite` ne monte pas de niveau | — | — | non mesuré : en queue des gratuits |
| 73 | `qwen3-5-9b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : `Auto-Flash-Lite` ne monte pas de niveau | — | — | non mesuré : en queue des gratuits |
| 74 | `olala-mini-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : `Auto-Flash-Lite` ne monte pas de niveau | — | — | non mesuré : en queue des gratuits |
| 75 | `gemini-3-7-flash` | Google AI Studio | à la requête, quota par modèle | défaut du fournisseur | — | — | non mesuré : en queue des gratuits |
| 76 | `flint-v1-1-free` | ![OpenRouter][badge-OpenRouter] (:free) | gratuit, lu par la veille sur la page ou dans l'API de son fournisseur | non fixé : la veille ne règle aucun niveau | — | — | non mesuré : en queue des gratuits |
| 77 | `flint-v1-1-kilo` | ![Kilo Gateway][badge-Kilo] | gratuit, lu par la veille sur la page ou dans l'API de son fournisseur | non fixé : la veille ne règle aucun niveau | — | — | non mesuré : en queue des gratuits |
| 78 | `deepseek-v4-1-flash-axforge` | ![AxForge][badge-AxForge] | gratuit, vérifié par une personne : voir le commentaire de l'entrée | non fixé : la veille ne règle aucun niveau | — | — | non mesuré : en queue des gratuits |
| 79 | `gemma-4-26b-a4b-axforge` | ![AxForge][badge-AxForge] | gratuit, vérifié par une personne : voir le commentaire de l'entrée | non fixé : la veille ne règle aucun niveau | — | — | non mesuré : en queue des gratuits |
| 80 | `phi-4-axforge` | ![AxForge][badge-AxForge] | gratuit, vérifié par une personne : voir le commentaire de l'entrée | non fixé : la veille ne règle aucun niveau | — | — | non mesuré : en queue des gratuits |
| 81 | `qwen4-35b-a3b-axforge` | ![AxForge][badge-AxForge] | gratuit, vérifié par une personne : voir le commentaire de l'entrée | non fixé : la veille ne règle aucun niveau | — | — | non mesuré : en queue des gratuits |
| 82 | `beam-contributor-kilo` | ![Kilo Gateway][badge-Kilo] | gratuit, lu par la veille sur la page ou dans l'API de son fournisseur | non fixé : la veille ne règle aucun niveau | — | — | non mesuré : en queue des gratuits |
| 83 | `qwen4-35b-a3b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | gratuit, lu par la veille sur la page ou dans l'API de son fournisseur | non fixé : la veille ne règle aucun niveau | — | — | non mesuré : en queue des gratuits |
| 84 | `ergo-1-0-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | gratuit, lu par la veille sur la page ou dans l'API de son fournisseur | non fixé : la veille ne règle aucun niveau | — | — | non mesuré : en queue des gratuits |
| 85 | `flint-v1-1-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | gratuit, lu par la veille sur la page ou dans l'API de son fournisseur | non fixé : la veille ne règle aucun niveau | — | — | non mesuré : en queue des gratuits |
| 86 | `beam-contributor-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | gratuit, lu par la veille sur la page ou dans l'API de son fournisseur | non fixé : la veille ne règle aucun niveau | — | — | non mesuré : en queue des gratuits |
| 87 | `muse-ember-1-1-free` | ![OpenRouter][badge-OpenRouter] (:free) | gratuit, lu par la veille sur la page ou dans l'API de son fournisseur | non fixé : la veille ne règle aucun niveau | — | — | non mesuré : en queue des gratuits |
| 88 | `muse-ember-1-1-kilo` | ![Kilo Gateway][badge-Kilo] | gratuit, lu par la veille sur la page ou dans l'API de son fournisseur | non fixé : la veille ne règle aucun niveau | — | — | non mesuré : en queue des gratuits |
| 89 | `flint-latest-free` | ![OpenRouter][badge-OpenRouter] (:free) | gratuit, lu par la veille sur la page ou dans l'API de son fournisseur | non fixé : la veille ne règle aucun niveau | — | — | non mesuré : en queue des gratuits |
| 90 | `omniroute-free-fast` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | route virtuelle : dernier recours |

</details>

### `Auto-Code`

Classé par position de code (Epoch AI, plus petite = meilleure).

<details open>
<summary>Tableau : Rang · Entrée · Fournisseur · Facturation · Niveau · Indice · Position de code · Délai · Raison (28 lignes)</summary>

| Rang | Entrée | Fournisseur | Facturation | Niveau | Indice | Position de code | Délai | Raison |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 (tête) | `gemini-4-hydrogen` | Google AI Studio | à la requête, quota par modèle | `xhigh` | 54,0 | 11 % | 41,7 s | position de code Epoch 11 %, 41,7 s avant le premier mot |
| 2 | `kimi-k3-1-pro-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 47,0 | 13 % (estimé) | — | position de code estimée 13 % d'après l'indice 47,0 |
| 3 | `gemini-3-8-flash` | Google AI Studio | à la requête, quota par modèle | `high` | 31,0 | 18 % | 21,5 s | position de code Epoch 18 %, 21,5 s avant le premier mot |
| 4 | `gemini-3-7-flash` | Google AI Studio | à la requête, quota par modèle | défaut du fournisseur | 29,9 (estimé) | 46 % | — | placé à la main : Its endpoint routes to gemini-3.8-flash (ai.google.dev/gemini-api/docs/deprecations, read 2026-11-24), so it is a twin of that model, placed directly behind it, and whether it has a counter of its own is not established: if the counter is shared the place costs one refusal, if it is its own the place gives 20 requests a day more. Not placed by its figures, which are an estimate from the capabilities index |
| 5 | `step-5-preview-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 40,0 | 21 % (estimé) | — | position de code estimée 21 % d'après l'indice 40,0 |
| 6 | `deepseek-v4-1-flash-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | 31,5 (estimé) | 29 % (estimé) | — | position de code estimée 29 % d'après l'indice 31,5 |
| 7 | `minimax-m3-1-flash-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 29,0 | 32 % (estimé) | — | position de code estimée 32 % d'après l'indice 29,0 |
| 8 | `mistral-large-4-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 26,0 | 36 % (estimé) | — | position de code estimée 36 % d'après l'indice 26,0 |
| 9 | `qwen3-8-27b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | 21,8 (estimé) | 43 % (estimé) | — | position de code estimée 43 % d'après l'indice 21,8 |
| 10 | `qwen3-8-27b-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 20,0 | 47 % (estimé) | — | position de code estimée 47 % d'après l'indice 20,0 |
| 11 | `glm-4-7-flash-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 15,4 (estimé) | 58 % (estimé) | — | position de code estimée 58 % d'après l'indice 15,4 |
| 12 | `glm-4-7-flash-zai` | ![Z AI][badge-Zai] | à la requête, limite non publiée | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 15,4 (estimé) | 58 % (estimé) | — | position de code estimée 58 % d'après l'indice 15,4 |
| 13 | `qwen3-5-397b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | 13,6 (estimé) | 62 % (estimé) | — | position de code estimée 62 % d'après l'indice 13,6 |
| 14 | `glm-5-3-flash-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 28,0 | 68 % | 90,1 s | position de code Epoch 68 %, 90,1 s avant le premier mot |
| 15 | `glm-5-3-flash-axforge` | ![AxForge][badge-AxForge] | allocation du compte, 3 millions de jetons par 30 jours | non fixé : valeurs acceptées non publiées | 28,0 | 68 % | 90,1 s | position de code Epoch 68 %, 90,1 s avant le premier mot |
| 16 | `gemini-3-6-flash` | Google AI Studio | à la requête, quota par modèle | `high` | 25,5 (estimé) | 72 % | 11,2 s | position de code Epoch 72 %, 11,2 s avant le premier mot |
| 17 | `qwen3-8-27b-axforge` | ![AxForge][badge-AxForge] | allocation du compte, 3 millions de jetons par 30 jours | non fixé : valeurs acceptées non publiées | 10,0 | 71 % (estimé) | — | position de code estimée 71 % d'après l'indice 10,0 |
| 18 | `qwen3-8-27b-groq` | ![Groq][badge-Groq] | au jeton | défaut du fournisseur : ne réfléchit pas par défaut, et `Auto-Flash-Lite` ne monte pas de niveau | 10,0 | 71 % (estimé) | — | position de code estimée 71 % d'après l'indice 10,0 |
| 19 | `qwen3-6-35b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | 8,7 (estimé) | 74 % (estimé) | — | position de code estimée 74 % d'après l'indice 8,7 |
| 20 | `gpt-oss-120b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | 4,3 (estimé) | 84 % | — | sous le plancher de 83,0 : après ceux qui le respectent ; position de code Epoch 84 % |
| 21 | `laguna-xs-2-1-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | — | — | — | non mesuré : en queue des gratuits |
| 22 | `omniroute-cfp-glm-4-7-flash` | ![OmniRoute][badge-OmniRoute] (Cloudflare AI Playground) | gratuit, sans compte, limite non lue | défaut du fournisseur | — | — | — | non mesuré : en queue des gratuits |
| 23 | `glm-4-5-flash-zai` | ![Z AI][badge-Zai] | à la requête, limite non publiée | non fixé : non vérifié chez ce fournisseur | — | — | — | non mesuré : en queue des gratuits |
| 24 | `laguna-xs-2-1-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : valeurs acceptées non publiées | — | — | — | non mesuré : en queue des gratuits |
| 25 | `qwen3-coder-30b-synap` | ![Synap][badge-Synap] | un seul modèle gratuit, 100 000 jetons par jour puis 50 000, compteur du compte et de l'adresse | non fixé : non vérifié chez ce fournisseur | — | — | — | non mesuré : en queue des gratuits |
| 26 | `omniroute-free-code` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | — | route virtuelle : dernier recours |

</details>

### `Auto-Code-Agent`

Le routeur des agents de code, et pas du seul Claude Code : tout client qui appelle des outils au fil d'une tâche (Claude Code, Codex, opencode, OpenHands…) le demande. Il s'appelait `Auto-Claude-Code` et son groupe `Claude-Code` jusqu'au 2026-12-06 ; `check_compose_template.py` refuse désormais l'ancien nom, et un client qui le demande encore reçoit une erreur de modèle inconnu.

La cascade de `Auto-Code` sans les membres qui ne prennent pas les appels d'outils, dans le même ordre. Ses membres, et eux seuls, sont aussi dans le groupe d'accès `Code-Agent`, celui de la clé de l'agent : LiteLLM vérifie la clé avant chaque secours, et cette clé n'atteint ainsi que des modèles qui prennent les appels d'outils.

<details open>
<summary>Tableau : Rang · Entrée · Fournisseur · Facturation · Niveau · Indice · Position de code · Délai · Raison (20 lignes)</summary>

| Rang | Entrée | Fournisseur | Facturation | Niveau | Indice | Position de code | Délai | Raison |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 (tête) | `gemini-4-hydrogen` | Google AI Studio | à la requête, quota par modèle | `xhigh` | 54,0 | 11 % | 41,7 s | position de code Epoch 11 %, 41,7 s avant le premier mot |
| 2 | `kimi-k3-1-pro-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 47,0 | 13 % (estimé) | — | position de code estimée 13 % d'après l'indice 47,0 |
| 3 | `gemini-3-8-flash` | Google AI Studio | à la requête, quota par modèle | `high` | 31,0 | 18 % | 21,5 s | position de code Epoch 18 %, 21,5 s avant le premier mot |
| 4 | `gemini-3-7-flash` | Google AI Studio | à la requête, quota par modèle | défaut du fournisseur | 29,9 (estimé) | 46 % | — | placé à la main : Its endpoint routes to gemini-3.8-flash (ai.google.dev/gemini-api/docs/deprecations, read 2026-11-24), so it is a twin of that model, placed directly behind it, and whether it has a counter of its own is not established: if the counter is shared the place costs one refusal, if it is its own the place gives 20 requests a day more. Not placed by its figures, which are an estimate from the capabilities index |
| 5 | `step-5-preview-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 40,0 | 21 % (estimé) | — | position de code estimée 21 % d'après l'indice 40,0 |
| 6 | `minimax-m3-1-flash-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 29,0 | 32 % (estimé) | — | position de code estimée 32 % d'après l'indice 29,0 |
| 7 | `mistral-large-4-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 26,0 | 36 % (estimé) | — | position de code estimée 36 % d'après l'indice 26,0 |
| 8 | `qwen3-8-27b-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 20,0 | 47 % (estimé) | — | position de code estimée 47 % d'après l'indice 20,0 |
| 9 | `glm-4-7-flash-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 15,4 (estimé) | 58 % (estimé) | — | position de code estimée 58 % d'après l'indice 15,4 |
| 10 | `glm-4-7-flash-zai` | ![Z AI][badge-Zai] | à la requête, limite non publiée | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 15,4 (estimé) | 58 % (estimé) | — | position de code estimée 58 % d'après l'indice 15,4 |
| 11 | `glm-5-3-flash-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | 28,0 | 68 % | 90,1 s | position de code Epoch 68 %, 90,1 s avant le premier mot |
| 12 | `glm-5-3-flash-axforge` | ![AxForge][badge-AxForge] | allocation du compte, 3 millions de jetons par 30 jours | non fixé : valeurs acceptées non publiées | 28,0 | 68 % | 90,1 s | position de code Epoch 68 %, 90,1 s avant le premier mot |
| 13 | `gemini-3-6-flash` | Google AI Studio | à la requête, quota par modèle | `high` | 25,5 (estimé) | 72 % | 11,2 s | position de code Epoch 72 %, 11,2 s avant le premier mot |
| 14 | `qwen3-8-27b-axforge` | ![AxForge][badge-AxForge] | allocation du compte, 3 millions de jetons par 30 jours | non fixé : valeurs acceptées non publiées | 10,0 | 71 % (estimé) | — | position de code estimée 71 % d'après l'indice 10,0 |
| 15 | `qwen3-8-27b-groq` | ![Groq][badge-Groq] | au jeton | défaut du fournisseur : ne réfléchit pas par défaut, et `Auto-Flash-Lite` ne monte pas de niveau | 10,0 | 71 % (estimé) | — | position de code estimée 71 % d'après l'indice 10,0 |
| 16 | `laguna-xs-2-1-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : LiteLLM ne le transmet pas à ce fournisseur | — | — | — | non mesuré : en queue des gratuits |
| 17 | `glm-4-5-flash-zai` | ![Z AI][badge-Zai] | à la requête, limite non publiée | non fixé : non vérifié chez ce fournisseur | — | — | — | non mesuré : en queue des gratuits |
| 18 | `qwen3-coder-30b-synap` | ![Synap][badge-Synap] | un seul modèle gratuit, 100 000 jetons par jour puis 50 000, compteur du compte et de l'adresse | non fixé : non vérifié chez ce fournisseur | — | — | — | non mesuré : en queue des gratuits |

</details>

### `Auto-Fiction`

Les modèles routés d'Aion Labs et eux seuls, dans le groupe d'accès `Fiction`, du plus récent et du plus grand au plus petit : la dernière version de chaque gamme, Aion et Aion Mini, et Aion RP Llama 3.1 8B. Les versions plus anciennes, Aion 3.0, Aion 3.0 Mini et Aion 2.0, restent commentées dans le gabarit, remplacées par Aion 3.5 et Aion 3.5 Mini : le quota compte les jetons de tous les modèles ensemble, aucune page ne dit qu'un tokenizer en compte moins qu'un autre, et elles n'ont ni fenêtre plus grande, ni lecture d'images, ni appels d'outils en plus (catalogue relu le 2026-11-26). Aucun chiffre ne les place, l'ordre est celui de la main. Le quota gratuit est celui du compte, tous les modèles ensemble : une fois les 20 000 jetons du jour dépensés, chacun répond par un refus, et la cascade n'a plus de membre.

| Rang | Entrée | Fournisseur | Facturation | Niveau | Indice | Délai | Raison |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 (tête) | `aion-3-5-aion-labs` | ![Aion Labs][badge-Aion_Labs] | au jeton, quota du compte | défaut du fournisseur | — | — | placé à la main : The newest and largest model, with 262,144 tokens of context. No figure is read for any member of this router |
| 2 | `aion-3-5-mini-aion-labs` | ![Aion Labs][badge-Aion_Labs] | au jeton, quota du compte | défaut du fournisseur | — | — | placé à la main : The smaller model of the same generation. No figure is read for any member of this router |
| 3 | `aion-rp-llama-3-1-8b-aion-labs` | ![Aion Labs][badge-Aion_Labs] | au jeton, quota du compte | défaut du fournisseur : ne réfléchit pas | — | — | placé à la main : The smallest model, with 32,768 tokens of context. No figure is read for any member of this router |

### `Auto-Paid`

La dernière version de chaque gamme d'Anthropic et elles seules, du meilleur indice de capacités d'Epoch AI au moins bon ; les versions plus anciennes sont commentées dans le gabarit, avec celle qui les remplace. Chaque demande est payée sur le même crédit : une fois dépensé, chacun répond par un refus, et la cascade n'a plus de membre. Chaque entrée demande la mise en cache automatique du début de la demande, qui coûte 1,25 fois le prix d'entrée à l'écriture et 0,1 fois ou moins à chaque lecture dans les cinq minutes, et attend dix minutes : Artificial Analysis mesure jusqu'à 334 s avant le premier mot (Claude Opus 5.5 au niveau le plus haut). Les prix sont ceux de la page des tarifs d'Anthropic, lue le 2026-11-25.

| Rang | Entrée | Fournisseur | Facturation | Niveau | Indice | Délai | Raison |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 (tête) | `claude-fable-5-2-anthropic` | ![Anthropic][badge-Anthropic] | au jeton, sur le crédit du compte (8 $ / 40 $ le million) | défaut du fournisseur (high, réflexion toujours active) | 62,0 | 24,8 s | indice AA 62,0, 24,8 s avant le premier mot |
| 2 | `claude-opus-5-5-anthropic` | ![Anthropic][badge-Anthropic] | au jeton, sur le crédit du compte (4 $ / 20 $ le million) | défaut du fournisseur (medium, réflexion toujours active) | 48,0 | 14,4 s | indice AA 48,0, 14,4 s avant le premier mot |
| 3 | `claude-sonnet-5-5-anthropic` | ![Anthropic][badge-Anthropic] | au jeton, sur le crédit du compte (2 $ / 10 $ le million) | défaut du fournisseur (high, réflexion active par défaut) | 41,0 | 9,2 s | indice AA 41,0, 9,2 s avant le premier mot |
| 4 | `claude-haiku-5-5-anthropic` | ![Anthropic][badge-Anthropic] | au jeton, sur le crédit du compte (0,10 $ / 0,50 $ le million jusqu'à 100 000 jetons de demande, cinq fois plus au-delà) | défaut du fournisseur (medium, réflexion active par défaut) | 25,0 | 10,0 s | indice AA 25,0, 10,0 s avant le premier mot |

### `Auto-Rerank`

Les reclasseurs que la passerelle sait appeler et dont le fournisseur donne des jetons gratuits, pour `/v1/rerank`. Le routeur existe dès que la clé de Voyage AI, celle d'AxForge ou celle de Vercel AI Gateway est donnée. Le code de LiteLLM replie pour un appel `arerank`, ce qu'il ne fait ni pour la modération ni pour une session temps réel (lu le 2026-11-30). Les réponses ont la même forme, une liste d'index avec un score de pertinence, et c'est l'ordre qui sert : une demande est servie en entier par un seul modèle, donc l'ordre rendu est cohérent quel que soit le membre qui répond. Les scores de deux modèles ne sont pas sur la même échelle : qui compare des scores d'un appel à l'autre, ou applique un seuil absolu, appelle son modèle par son nom, chaque entrée restant appelable. Aucun classement de reclasseurs n'est lu, l'ordre est donc écrit à la main : les deux de Voyage dont la page des tarifs donne les 200 millions de jetons gratuits (le complet avant le léger), puis le modèle ouvert d'AxForge, dont le contexte de 4 096 jetons est le plus court mais qui ne peut pas être facturé, puis ceux de la formule gratuite de Vercel AI Gateway, qu'aucun placement ne range et qui restent en queue dans l'ordre où ils sont écrits. Les routeurs mêlent les deux groupes de données, comme les autres : Voyage et Vercel sont `Public-Data-Only`, AxForge `Private-Data`.

**Les reclasseurs de Vercel passent par le fournisseur `cohere/` de LiteLLM** : un palliatif, pas la correction. `litellm.rerank` refuse le préfixe `vercel_ai_gateway/`, et Vercel sert sur son hôte nu une API de reclassement compatible avec celle de Cohere (`POST /v2/rerank`, [sa documentation](https://vercel.com/docs/ai-gateway/sdks-and-apis/cohere-rerank), lue le 2026-12-09) ; c'est cette adresse que le fournisseur `cohere/` appelle. Le jour où LiteLLM sait reclasser sous le préfixe de Vercel, les entrées y reviennent. Le crédit de Vercel est un seul compteur : Rerank 2.5 et 2.5 Lite de Voyage, au même prix et à la même fenêtre que Rerank 3 et 3 Lite, restent commentés ; Rerank 3.5 et 4 de Cohere, facturés à la requête là où Rerank 5 l'est au jeton, coûtent moins du crédit qu'eux sur une longue requête et restent routés (le commentaire du gabarit donne les seuils).

| Rang | Entrée | Fournisseur | Facturation | Raison |
| --- | --- | --- | --- | --- |
| 1 (tête) | `rerank-3-voyage` | ![Voyage AI][badge-Voyage_AI] | 200 millions de jetons gratuits, une fois, par compte | placé à la main : Voyage's full reranker, whose first 200 million tokens per account are free (its pricing page, read 2026-11-30), ahead of the lite one. No ranking of rerankers is read |
| 2 | `rerank-3-lite-voyage` | ![Voyage AI][badge-Voyage_AI] | les mêmes 200 millions de jetons gratuits, par compte | placé à la main : Voyage's lite reranker, with free tokens of its own |
| 3 | `bge-reranker-v2-m3-axforge` | ![AxForge][badge-AxForge] | allocation du compte, 3 millions de jetons par 30 jours | placé à la main : AxForge's open model, whose 4,096 tokens of context are the shortest but which cannot be billed, so it comes after Voyage's two |
| 4 | `rerank-v3-5-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 2 $ les 1 000 requêtes | non mesuré : en queue des gratuits |
| 5 | `rerank-v4-fast-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 2 $ les 1 000 requêtes | non mesuré : en queue des gratuits |
| 6 | `rerank-v4-pro-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 2,50 $ les 1 000 requêtes | non mesuré : en queue des gratuits |
| 7 | `rerank-v5-fast-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,02 $ le million de jetons | non mesuré : en queue des gratuits |
| 8 | `rerank-v5-pro-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,05 $ le million de jetons | non mesuré : en queue des gratuits |
| 9 | `rerank-3-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,05 $ le million de jetons | non mesuré : en queue des gratuits |
| 10 | `rerank-3-lite-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,02 $ le million de jetons | non mesuré : en queue des gratuits |

### `Auto-Image`

Les modèles d'image que la passerelle sait appeler et qui sont gratuits, pour `/v1/images/generations` : 25 de la formule gratuite de Vercel AI Gateway, le Stable Diffusion XL d'OVHcloud et les 111 modèles d'AI Horde qui dessinent à partir d'un texte. Le routeur existe toujours : OVHcloud et AI Horde (par OmniRoute) n'ont pas besoin de clé, la clé de Vercel ajoute les 25 autres. Le code de LiteLLM replie pour un appel `aimage_generation` ; une demande est servie en entier par un seul modèle, donc un repli donne une autre image du même texte, ce que l'appelant demande.

**Le classement.** `ranked_by` (contrats) range ce routeur sur l'Elo de l'arène text-to-image d'Artificial Analysis (point d'accès gratuit `/api/v2/media/text-to-image/models/free`, lu chaque jour avec la clé de la veille), puis, en seconde source, sur la note de celle de LMArena (jeu de données `lmarena-ai/leaderboard-dataset`, configuration `text_to_image`, catégorie `overall`, CC BY 4.0, attribution à LMArena). Jamais de moyenne : un membre que la première mesure garde son Elo tel quel ; celui que seule la seconde mesure reçoit l'Elo que sa note donnerait par une ligne monotone ajustée sur les membres qui ont les deux, dit « estimé » ; celui qu'aucune ne mesure va en queue des gratuits, dans l'ordre du gabarit. La table `speech:` des contrats relie chaque membre à son enregistrement (`id`) et à son nom chez LMArena (`lmarena`) ; la veille relie chaque jour ceux qu'elle trouve. Les chiffres de `docs/catalog_scores.json` ont été écrits le 2026-12-02 d'après les classements publics des deux sites, la session n'ayant pas la clé : le prochain passage de la veille avec la clé les réécrit depuis l'API. Aucun contrat de plancher, et rien n'est jugé inéligible.

**Le crédit de Vercel.** Les 25 entrées de Vercel dépensent le crédit mensuel que partagent les modèles de texte de Vercel (de 0,007 à 0,09 $ l'image) : une fois dépensé, les cascades de texte passent au fournisseur suivant et celle-ci aux membres qui ne demandent pas de clé. `bfl/flux-pro-1.0-fill`, le 26e modèle d'image de la formule gratuite, est laissé de côté : c'est un modèle d'inpainting, qui demande une image source et un masque.

**Les modèles qui éditent une image** (sept modèles d'AI Horde dont le nom finit par `Inpainting`) ne sont pas membres : ils demandent une image source et un masque, qu'une demande de génération ne porte pas. Ils sont appelés par leur nom (section « [Entrées appelées par leur nom](#entrées-appelées-par-leur-nom) »). Les modèles qui éditent à partir d'un texte et d'une image, sans masque, ont leur routeur, `Auto-Image-Edit`, plus bas.

**Ce qui n'est pas dedans.** Les modèles d'image de Cloudflare (FLUX, Leonardo) : LiteLLM ne sait pas générer d'images sous `cloudflare/`. Aucune image n'a été générée par la passerelle depuis la session qui a écrit ceci.

| Rang | Entrée | Fournisseur | Facturation | Raison |
| --- | --- | --- | --- | --- |
| 1 (tête) | `mai-image-2-7-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo AA 1206 |
| 2 | `mai-image-2-6-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo AA 1167 |
| 3 | `mai-image-2-7-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo AA 1161 |
| 4 | `mai-image-2-6-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo AA 1122 |
| 5 | `seedream-5-0-pro-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo AA 1102 |
| 6 | `seedream-4-5-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo AA 1030 |
| 7 | `recraft-v4-1-utility-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo AA 1026 |
| 8 | `flux-2-flex-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo AA 1024 |
| 9 | `grok-imagine-image-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo AA 1022 |
| 10 | `flux-2-max-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo AA 1018 |
| 11 | `omniroute-aihorde-krea2-turbo-fp8` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | Elo AA 1018 |
| 12 | `seedream-5-0-lite-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo AA 1017 |
| 13 | `flux-2-pro-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo AA 1002 |
| 14 | `recraft-v4-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo estimé 978,39 d'après le score LMArena 1116,8 (LMArena, jeu de données lmarena-ai/leaderboard-dataset, CC BY 4.0) |
| 15 | `seedream-4-0-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo estimé 976,51 d'après le score LMArena 1115,7 (LMArena, jeu de données lmarena-ai/leaderboard-dataset, CC BY 4.0) |
| 16 | `recraft-v4-1-flash-v2-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo estimé 948,27 d'après le score LMArena 1099,2 (LMArena, jeu de données lmarena-ai/leaderboard-dataset, CC BY 4.0) |
| 17 | `recraft-v4-1-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo AA 947 |
| 18 | `omniroute-aihorde-z-image-turbo` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | Elo AA 935 |
| 19 | `flux-kontext-max-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo estimé 932,85 d'après le score LMArena 1074,9 (LMArena, jeu de données lmarena-ai/leaderboard-dataset, CC BY 4.0) |
| 20 | `flux-2-klein-9b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo AA 930 |
| 21 | `flux-kontext-pro-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo estimé 903,54 d'après le score LMArena 1058,8 (LMArena, jeu de données lmarena-ai/leaderboard-dataset, CC BY 4.0) |
| 22 | `flux-2-klein-4b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo AA 836 |
| 23 | `recraft-v3-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo estimé 817,34 d'après le score LMArena 1021,8 (LMArena, jeu de données lmarena-ai/leaderboard-dataset, CC BY 4.0) |
| 24 | `flux-pro-1-1-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | Elo estimé 802,83 d'après le score LMArena 1015,6 (LMArena, jeu de données lmarena-ai/leaderboard-dataset, CC BY 4.0) |
| 25 | `omniroute-aihorde-flux-1-schnell-fp8-compact` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | Elo AA 743 |
| 26 | `flux-pro-1-1-ultra-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | non mesuré : en queue des gratuits |
| 27 | `stable-diffusion-xl-base-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | gratuit, 2 par minute et par adresse IP | non mesuré : en queue des gratuits |
| 28 | `recraft-v2-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | non mesuré : en queue des gratuits |
| 29 | `recraft-v4-1-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,007 à 0,09 $ l'image | non mesuré : en queue des gratuits |
| 30 | `omniroute-aihorde-albedobase-xl-sdxl` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 31 | `omniroute-aihorde-albedobase-xl-3-1` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 32 | `omniroute-aihorde-analog-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 33 | `omniroute-aihorde-deliberate` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 34 | `omniroute-aihorde-deliberate-3-0` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 35 | `omniroute-aihorde-dreamlike-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 36 | `omniroute-aihorde-epic-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 37 | `omniroute-aihorde-experience` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 38 | `omniroute-aihorde-faetastic` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 39 | `omniroute-aihorde-sd-silicon` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 40 | `omniroute-aihorde-sci-fi-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 41 | `omniroute-aihorde-stable-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 42 | `omniroute-aihorde-anima-turbo-v1-1` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 43 | `omniroute-aihorde-moss-image-sft` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 44 | `omniroute-aihorde-moss-image-base` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 45 | `omniroute-aihorde-absolutereality` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 46 | `omniroute-aihorde-analog-madness` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 47 | `omniroute-aihorde-cheese-daddys-landscape-mix` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 48 | `omniroute-aihorde-edge-of-realism` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 49 | `omniroute-aihorde-hrl` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 50 | `omniroute-aihorde-icbinp-i-can-t-believe-it-s-not-photography` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 51 | `omniroute-aihorde-juggernaut-xl` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 52 | `omniroute-aihorde-liberty` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 53 | `omniroute-aihorde-movie-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 54 | `omniroute-aihorde-neurogen` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 55 | `omniroute-aihorde-ppp` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 56 | `omniroute-aihorde-photon` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 57 | `omniroute-aihorde-real-dos-mix` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 58 | `omniroute-aihorde-realbiter` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 59 | `omniroute-aihorde-realistic-vision` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 60 | `omniroute-aihorde-reliberate` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 61 | `omniroute-aihorde-urpm` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 62 | `omniroute-aihorde-woop-woop-photo` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 63 | `omniroute-aihorde-zeipher-female-model` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 64 | `omniroute-aihorde-majicmix-realistic` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 65 | `omniroute-aihorde-babes` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 66 | `omniroute-aihorde-bweshmix` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 67 | `omniroute-aihorde-comic-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 68 | `omniroute-aihorde-dan-mumford-style` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 69 | `omniroute-aihorde-double-exposure-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 70 | `omniroute-aihorde-dreamlikesamkuvshinov` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 71 | `omniroute-aihorde-dreamshaper` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 72 | `omniroute-aihorde-dungeons-and-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 73 | `omniroute-aihorde-dungeons-n-waifus` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 74 | `omniroute-aihorde-ether-real-mix` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 75 | `omniroute-aihorde-expmix-line` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 76 | `omniroute-aihorde-gta5-artwork-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 77 | `omniroute-aihorde-inkpunk-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 78 | `omniroute-aihorde-jim-eidomode` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 79 | `omniroute-aihorde-lyriel` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 80 | `omniroute-aihorde-meinamix` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 81 | `omniroute-aihorde-midjourney-paintart` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 82 | `omniroute-aihorde-modernart-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 83 | `omniroute-aihorde-neverending-dream` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 84 | `omniroute-aihorde-nova-flat-xl` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 85 | `omniroute-aihorde-pretty-2-5d` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 86 | `omniroute-aihorde-project-unreal-engine-5` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 87 | `omniroute-aihorde-rpg` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 88 | `omniroute-aihorde-unstable-ink-dream` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 89 | `omniroute-aihorde-western-animation-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 90 | `omniroute-aihorde-icomix` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 91 | `omniroute-aihorde-aio-pixel-art` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 92 | `omniroute-aihorde-app-icon-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 93 | `omniroute-aihorde-art-of-mtg` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 94 | `omniroute-aihorde-fantasy-card-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 95 | `omniroute-aihorde-moonmix-fantasy` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 96 | `omniroute-aihorde-526mix-animated` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 97 | `omniroute-aihorde-acertainthing` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 98 | `omniroute-aihorde-abyss-orangemix` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 99 | `omniroute-aihorde-abyssorangemix-afterdark` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 100 | `omniroute-aihorde-anime-pencil-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 101 | `omniroute-aihorde-anylora` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 102 | `omniroute-aihorde-anything-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 103 | `omniroute-aihorde-anything-v3` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 104 | `omniroute-aihorde-anything-v5` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 105 | `omniroute-aihorde-aurora` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 106 | `omniroute-aihorde-camelliamix-2-5d` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 107 | `omniroute-aihorde-cetus-mix` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 108 | `omniroute-aihorde-counterfeit` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 109 | `omniroute-aihorde-cyriousmix` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 110 | `omniroute-aihorde-duchaiten` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 111 | `omniroute-aihorde-duchaiten-classic-anime` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 112 | `omniroute-aihorde-eimis-anime-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 113 | `omniroute-aihorde-elysium-anime` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 114 | `omniroute-aihorde-flat-2d-animerge` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 115 | `omniroute-aihorde-galena-redux` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 116 | `omniroute-aihorde-ghibli-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 117 | `omniroute-aihorde-ghostmix` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 118 | `omniroute-aihorde-grapefruit-hentai` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 119 | `omniroute-aihorde-healy-s-anime-blend` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 120 | `omniroute-aihorde-hentai-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 121 | `omniroute-aihorde-nova-anime-xl` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 122 | `omniroute-aihorde-pastel-mix` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 123 | `omniroute-aihorde-perfect-world` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 124 | `omniroute-aihorde-rag-illustrious-mix` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 125 | `omniroute-aihorde-rev-animated` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 126 | `omniroute-aihorde-something` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 127 | `omniroute-aihorde-toonyou` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 128 | `omniroute-aihorde-uhmami` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 129 | `omniroute-aihorde-wai-ani-nsfw-ponyxl` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 130 | `omniroute-aihorde-wai-cute-pony` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 131 | `omniroute-aihorde-wai-nsfw-illustrious-sdxl` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 132 | `omniroute-aihorde-waifu-diffusion` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 133 | `omniroute-aihorde-bb95-furry-mix` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 134 | `omniroute-aihorde-bb95-furry-mix-v14` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 135 | `omniroute-aihorde-lawlas-s-yiff-mix` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 136 | `omniroute-aihorde-pony-diffusion-xl` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |
| 137 | `omniroute-aihorde-yiffy` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non mesuré : en queue des gratuits |

### `Auto-Image-Edit`

Les modèles d'édition d'image que la passerelle sait appeler et qui sont gratuits, pour `POST /v1/images/edits` : on envoie une image source et une consigne en texte (« mets-lui une écharpe rouge »), sans masque, on reçoit l'image modifiée. Le routeur existe dès que la clé de Vercel AI Gateway est donnée, qui est son seul fournisseur. Le code de LiteLLM replie pour un appel `aimage_edit` (lu le 2026-12-02, version 1.112.0), et une réponse est une image entière d'un seul modèle : un repli est une autre retouche de la même image, ce qu'un appelant demande.

**Les membres.** Une entrée n'a qu'un mode, donc chaque modèle a ici une entrée d'édition (`*-edit-vercel`, `model_info.mode: image_edit`, groupe `Image-Edit`) à côté de son entrée de génération d'`Auto-Image` : une clé peut recevoir l'édition sans la génération. Vercel nomme, dans la documentation de son API de compatibilité OpenAI (`vercel.com/docs/ai-gateway/modalities/image-generation/openai`, lue le 2026-12-03), les modèles qui acceptent une image : `openai/gpt-image-2` et `google/gemini-3.1-flash-image` (payants), `bfl/flux-pro-1.0-fill` (inpainting, il demande un masque) et les deux qui sont de la formule gratuite, `bfl/flux-kontext-pro` et `spacexai/grok-imagine-image`. Un appel réel à `bfl/flux-kontext-pro` a répondu `200` avec l'image retouchée le 2026-12-02 ; les deux autres membres n'ont pas été appelés. `bfl/flux-kontext-max` n'est pas dans cette liste, mais sa fiche dit qu'il édite comme `bfl/flux-kontext-pro`, même famille sur la même route : il est en queue, non essayé, et sort le jour où un appel lui refuse une image.

**Le classement.** `ranked_by` (contrats) range ce routeur sur l'Elo de l'arène d'édition d'images d'Artificial Analysis (point d'accès gratuit `/api/v2/media/image-editing/models/free`, lu chaque jour avec la clé de la veille), puis, en seconde source, sur la note de celle de LMArena (configuration `image_edit`, catégorie `overall`), convertie et dite estimée. Aucun de ces chiffres n'est encore dans `docs/catalog_scores.json` : le point d'accès d'Artificial Analysis n'a pas pu être lu sans la clé (il répond `401`, donc la route existe, sa réponse n'a pas été vue), et la note de LMArena est lue par la veille. Les membres sont donc, pour l'instant, dans l'ordre du template, derrière celui qu'un appel a vérifié, et la première veille avec la clé les range. LMArena listait le 2026-12-03 : `Grok Imagine Image` 1328, `FLUX.1 Kontext [max]` 1182, `FLUX.1 Kontext [pro]` 1177.

**Les clients.** LibreChat n'a pas de réglage de modèle pour l'édition : son outil `image_edit_oai` lit le modèle de la génération, donc ses retouches vont à `Auto-Image`, dont les membres qui ne savent pas retoucher échouent avant d'atteindre un Kontext (voir `docs/LIBRECHAT.md`). Open WebUI a un réglage d'édition, qui est le client prévu de ce routeur.

**Ce qui n'est pas dedans.** Les sept modèles d'AI Horde dont le nom finit par `Inpainting` et `bfl/flux-pro-1.0-fill` demandent un masque qu'aucun client n'envoie, et OmniRoute n'a pas de route d'édition pour AI Horde. Gemini et `openai/gpt-image-2` sont payants. Cloudflare : LiteLLM n'appelle pas ses modèles d'image.

| Rang | Entrée | Fournisseur | Facturation | Raison |
| --- | --- | --- | --- | --- |
| 1 (tête) | `grok-imagine-image-edit-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,02 $ l'image (prix de génération) | Elo AA 1075 |
| 2 | `flux-kontext-max-edit-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,08 $ l'image (prix de génération) | non mesuré : en queue des gratuits |
| 3 | `flux-kontext-pro-edit-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun, 0,04 $ l'image (prix de génération) | non mesuré : en queue des gratuits |

### Entrées appelées par leur nom

Aucune cascade, aucun alias : on les appelle par leur nom. Aucun chiffre ne les place, ou aucun routeur ne peut les tenir (un niveau sous ce que demande chaque routeur, un modèle de garde ou de traduction qui ne répond pas comme un modèle de conversation), ou ce sont des modèles spécialisés, que la règle des modèles spécialisés tient hors des cascades générales ; elles sont dans la liste pour qu'une personne choisisse dans la liste entière. Ce sont les seules entrées d'un mode qui a un routeur à n'être dans aucune cascade : `check_compose_template.py` refuse toute autre, et `check_routing_document.py` vérifie que cette section liste exactement celles qu'il déclare.

<details open>
<summary>Tableau : Rang · Entrée · Fournisseur · Facturation · Niveau · Indice · Délai · Raison (118 lignes)</summary>

| Rang | Entrée | Fournisseur | Facturation | Niveau | Indice | Délai | Raison |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `gemini-flash-latest` | Google AI Studio | à la requête, quota non établi | défaut du fournisseur | — | — | alias que Google fait pointer sur chaque nouvelle version Flash : suit les sorties sans modifier le gabarit ; version derrière l'alias et quota non lus |
| 2 | `gemini-flash-lite-latest` | Google AI Studio | à la requête, quota non établi | défaut du fournisseur | — | — | l'alias équivalent pour la ligne Flash-Lite |
| 3 | `glm-4-6v-flash-zai` | ![Z AI][badge-Zai] | à la requête, limite non publiée | non fixé : non vérifié chez ce fournisseur | — | — | modèle de vision gratuit : aucun routeur qui exige un contexte ou des outils ne le tient, ni contexte ni outils n'étant lus |
| 4 | `olala-summarise-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : non vérifié chez ce fournisseur | — | — | modèle spécialisé dans le résumé |
| 5 | `olala-translate-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : non vérifié chez ce fournisseur | — | — | modèle spécialisé dans la traduction : demande un champ `source_language` dans le corps de la requête |
| 6 | `qwen3-vl-30b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : non vérifié chez ce fournisseur | — | — | modèle de vision, 32K jetons de contexte |
| 7 | `qwen2-5-vl-72b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : non vérifié chez ce fournisseur | — | — | modèle de vision sans appels d'outils |
| 8 | `qwen3guard-gen-0-6b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : non vérifié chez ce fournisseur | — | — | modèle de garde : répond un verdict sur un texte |
| 9 | `qwen3guard-gen-8b-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : non vérifié chez ce fournisseur | — | — | modèle de garde : répond un verdict sur un texte |
| 10 | `cosmos-reason2-8b-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : non vérifié chez ce fournisseur | — | — | modèle de vision et de raisonnement physique, sans appels d'outils sur sa fiche |
| 11 | `ising-calibration-1-5-31b-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : non vérifié chez ce fournisseur | — | — | modèle d'étalonnage quantique, sans appels d'outils sur sa fiche |
| 12 | `riva-translate-4b-instruct-v2-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : non vérifié chez ce fournisseur | — | — | modèle de traduction, sans appels d'outils sur sa fiche |
| 13 | `nemoguard-topic-control-8b-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : non vérifié chez ce fournisseur | — | — | modèle de garde : répond un verdict sur un texte |
| 14 | `nemotron-safety-guard-8b-v3-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : non vérifié chez ce fournisseur | — | — | modèle de garde : répond un verdict sur un texte |
| 15 | `nemotron-3-5-content-safety-nvidia` | ![NVIDIA][badge-NVIDIA] | à la requête, 40 par minute | non fixé : non vérifié chez ce fournisseur | — | — | modèle de garde : répond un verdict sur un texte |
| 16 | `whisper-large-v3-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : sans objet pour la parole | — | — | transcription, jamais essayée : `Auto-STT` n'en tient aucune, parce que ce routeur n'existe que si un fournisseur à clé peut répondre, ce qu'un membre sans clé changerait |
| 17 | `whisper-large-v3-turbo-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : sans objet pour la parole | — | — | la version turbo du précédent, mêmes raisons, jamais essayée |
| 18 | `nvr-tts-en-us-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : sans objet pour la parole | — | — | voix Riva de NVIDIA en anglais, sans voix française, jamais essayée : `Auto-TTS` n'en tient aucune, parce que ce routeur n'existe que si un fournisseur à clé peut répondre |
| 19 | `nvr-tts-es-es-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : sans objet pour la parole | — | — | voix Riva de NVIDIA en espagnol, mêmes raisons |
| 20 | `nvr-tts-it-it-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : sans objet pour la parole | — | — | voix Riva de NVIDIA en italien, mêmes raisons |
| 21 | `nvr-tts-de-de-ovh` | ![OVHcloud AI Endpoints][badge-OVHcloud] | à la requête, par adresse IP | non fixé : sans objet pour la parole | — | — | voix Riva de NVIDIA en allemand, mêmes raisons |
| 23 | `orpheus-v1-english-groq` | ![Groq][badge-Groq] | à la requête, 10 par minute et 100 par jour | défaut du fournisseur | — | — | synthèse vocale sans voix française, que demande `Auto-TTS` ; jamais essayée : aucune page lue ne confirme la route de LiteLLM pour cet identifiant |
| 24 | `orpheus-arabic-saudi-groq` | ![Groq][badge-Groq] | à la requête, 10 par minute et 100 par jour | défaut du fournisseur | — | — | synthèse vocale en arabe, sans voix française, mêmes raisons ; même quota que le précédent |
| 25 | `phonellm-mini-alpha-2-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | défaut du fournisseur | — | — | modèle d'agent vocal (« tuned for voice agents », sur sa page) : un modèle spécialisé, hors des cascades générales, et aucun routeur d'agents vocaux n'existe ; ses appels d'outils n'ont pas été essayés |
| 26 | `gemma-sea-lion-v4-27b-it-cloudflare` | ![Cloudflare Workers AI][badge-Cloudflare] | au neurone | non fixé : LiteLLM ne le transmet pas à ce fournisseur | — | — | modèle réglé pour les langues d'Asie du Sud-Est (sa page) : un modèle spécialisé, hors des cascades générales |
| 27 | `omniroute-cfp-gemma-sea-lion-v4-27b` | ![OmniRoute][badge-OmniRoute] (Cloudflare AI Playground) | gratuit, sans compte, limite non lue | défaut du fournisseur | — | — | même modèle spécialisé que Gemma SEA-LION v4 27B sur Cloudflare Workers AI, hors des cascades générales pour la même raison |
| 28 | `gpt-oss-safeguard-120b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | modèle de sécurité pour la modération de contenus (sa fiche) : répond un verdict sur un texte |
| 29 | `gpt-oss-safeguard-20b-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | classifieur de sécurité selon une politique que l'appelant fournit (sa fiche) : répond un verdict |
| 30 | `hy-mt2-lite-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | modèle de traduction, 8 000 jetons de contexte (sa fiche) |
| 31 | `hy-mt2-plus-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | modèle de traduction, 8 000 jetons de contexte (sa fiche) |
| 32 | `hy-mt2-pro-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | modèle de traduction, 8 000 jetons de contexte (sa fiche) |
| 33 | `morph-v3-fast-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | applique à un fichier les modifications de code qu'un autre modèle propose (sa fiche) : pas un modèle de conversation |
| 34 | `morph-v3-large-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | applique à un fichier les modifications de code qu'un autre modèle propose (sa fiche) : pas un modèle de conversation |
| 35 | `schematron-v2-small-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | extrait du HTML des données structurées selon un schéma JSON donné (sa fiche), par la route de conversation, que `Auto-Extraction`, fait pour les champs typés de sa propre route, n'appelle pas |
| 36 | `schematron-v2-turbo-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | le même extracteur, réglé pour le débit, mêmes raisons |
| 37 | `interfaze-beta-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | modèles spécialisés joints à un LLM pour l'OCR, l'extraction de pages, la classification et la transcription (sa fiche) |
| 38 | `scaledown-summarize-1-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | modèle de résumé « task-specific » (sa fiche) |
| 39 | `arrow-2-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | génère des SVG (sa fiche) |
| 40 | `arrow-2-telos-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | la variante plus raffinée du précédent (sa fiche), mêmes raisons |
| 41 | `glimpse-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | modèle de raisonnement visuel, pour comprendre et décrire images et vidéos (sa fiche) |
| 42 | `toast-1-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | recherche en plusieurs étapes et synthèse de sources sur un service que l'appelant expose (sa fiche) |
| 43 | `sonar-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | modèle de Perplexity qui répond à partir d'une recherche web (« search grounding », sa fiche) |
| 44 | `ling-3-0-flash-fin-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | réglé pour la finance (« finance-enhanced », sa fiche) |
| 45 | `ling-3-0-flash-sante-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | réglé pour la santé et la médecine (sa fiche) |
| 46 | `ultramarine-1-flash-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | crédit gratuit mensuel, compteur commun | non fixé : non vérifié chez ce fournisseur | — | — | réglé pour le travail de connaissance en opérations d'entreprise, finance, droit et conseil (sa fiche) |
| 47 | `omniroute-auto` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | l'identifiant `auto` nu d'OmniRoute : tous les fournisseurs connectés, stratégie du dernier fournisseur qui a répondu, poids équilibrés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 48 | `omniroute-lkgp` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | la stratégie du dernier fournisseur qui a répondu, écrite en toutes lettres : la même que celle de `auto` nu ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 49 | `omniroute-chat` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | la route de conversation d'OmniRoute, sans profil de poids à elle : poids par défaut sur tous les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 50 | `omniroute-best-chat` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | la route `best-chat` d'OmniRoute, sans profil de poids à elle, comme sa route de conversation ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 51 | `omniroute-cheap` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | le profil d'économie d'OmniRoute : le modèle le moins cher d'abord ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 52 | `omniroute-thrifty` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | le profil d'économie d'OmniRoute avec un palier à lui, `thrifty` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 53 | `omniroute-fast` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | le profil de latence d'OmniRoute, celui que le catalogue donne aussi à `auto/best-fast` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 54 | `omniroute-best-coding-fast` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | la route `best-coding-fast` d'OmniRoute, que son catalogue associe au profil de latence de `auto/best-fast` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 55 | `omniroute-coding` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | le profil de code d'OmniRoute, celui que le catalogue donne aussi à `auto/best-coding` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 56 | `omniroute-coding-fast` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | la catégorie code d'OmniRoute au palier `fast` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 57 | `omniroute-coding-cheap` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | la catégorie code d'OmniRoute au palier `cheap` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 58 | `omniroute-coding-free` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | la catégorie code d'OmniRoute au palier `free` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 59 | `omniroute-coding-reliable` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | la catégorie code d'OmniRoute au palier `reliable` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 60 | `omniroute-reasoning` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | la catégorie raisonnement d'OmniRoute, sans palier ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 61 | `omniroute-smart` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | le profil de qualité d'OmniRoute avec un taux d'exploration plus haut, celui que le catalogue donne aussi à `auto/best-reasoning` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 62 | `omniroute-chaos` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | l'envoi en parallèle d'OmniRoute : une requête part vers plusieurs modèles à la fois, un par fournisseur, et dépense donc le quota de chacun ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 63 | `omniroute-best-chaos` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | l'envoi en parallèle d'OmniRoute sous son autre nom : une requête part vers plusieurs modèles à la fois et dépense le quota de chacun ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 64 | `omniroute-family-deepseek` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `deepseek` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 65 | `omniroute-family-gemini` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `gemini` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 66 | `omniroute-family-gemma` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `gemma` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 67 | `omniroute-family-glm` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `glm` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 68 | `omniroute-family-gpt` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `gpt` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 69 | `omniroute-family-kimi` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `kimi` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 70 | `omniroute-family-llama` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `llama` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 71 | `omniroute-family-minimax` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `minimax` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 72 | `omniroute-family-qwen` | OmniRoute (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `qwen` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 73 | `omniroute-ddgw-claude-haiku-4-5` | OmniRoute (local), DuckDuckGo AI Chat | sans quota | défaut du fournisseur | — | — | un modèle de Duck.ai, anonyme, sans appels d'outils ni vision ; aucun routeur ne le prend, d'où l'appel par le nom ; les conditions de Duck.ai interdisent à la lettre ce qu'une passerelle fait, le mainteneur l'a routé quand même pour son usage ; jamais appelée pour de bon |
| 74 | `omniroute-ddgw-gpt-5-4-mini` | OmniRoute (local), DuckDuckGo AI Chat | sans quota | défaut du fournisseur | — | — | un modèle de Duck.ai, anonyme, sans appels d'outils ni vision ; aucun routeur ne le prend, d'où l'appel par le nom ; les conditions de Duck.ai interdisent à la lettre ce qu'une passerelle fait, le mainteneur l'a routé quand même pour son usage ; jamais appelée pour de bon |
| 75 | `omniroute-ddgw-gpt-5-6-luna` | OmniRoute (local), DuckDuckGo AI Chat | sans quota | défaut du fournisseur | — | — | un modèle de Duck.ai, anonyme, sans appels d'outils ni vision ; aucun routeur ne le prend, d'où l'appel par le nom ; les conditions de Duck.ai interdisent à la lettre ce qu'une passerelle fait, le mainteneur l'a routé quand même pour son usage ; jamais appelée pour de bon |
| 76 | `omniroute-ddgw-mistral-small-2603` | OmniRoute (local), DuckDuckGo AI Chat | sans quota | défaut du fournisseur | — | — | un modèle de Duck.ai, anonyme, sans appels d'outils ni vision ; aucun routeur ne le prend, d'où l'appel par le nom ; les conditions de Duck.ai interdisent à la lettre ce qu'une passerelle fait, le mainteneur l'a routé quand même pour son usage ; jamais appelée pour de bon |
| 77 | `omniroute-ddgw-tinfoil-gemma4-31b` | OmniRoute (local), DuckDuckGo AI Chat | sans quota | défaut du fournisseur | — | — | un modèle de Duck.ai, anonyme, sans appels d'outils ni vision ; aucun routeur ne le prend, d'où l'appel par le nom ; les conditions de Duck.ai interdisent à la lettre ce qu'une passerelle fait, le mainteneur l'a routé quand même pour son usage ; jamais appelée pour de bon |
| 78 | `omniroute-ddgw-tinfoil-gpt-oss-120b` | OmniRoute (local), DuckDuckGo AI Chat | sans quota | défaut du fournisseur | — | — | un modèle de Duck.ai, anonyme, sans appels d'outils ni vision ; aucun routeur ne le prend, d'où l'appel par le nom ; les conditions de Duck.ai interdisent à la lettre ce qu'une passerelle fait, le mainteneur l'a routé quand même pour son usage ; jamais appelée pour de bon |
| 79 | `omniroute-auto` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | l'identifiant `auto` nu d'OmniRoute : tous les fournisseurs connectés, stratégie du dernier fournisseur qui a répondu, poids équilibrés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 80 | `omniroute-lkgp` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | la stratégie du dernier fournisseur qui a répondu, écrite en toutes lettres : la même que celle de `auto` nu ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 81 | `omniroute-chat` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | la route de conversation d'OmniRoute, sans profil de poids à elle : poids par défaut sur tous les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 82 | `omniroute-best-chat` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | la route `best-chat` d'OmniRoute, sans profil de poids à elle, comme sa route de conversation ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 83 | `omniroute-cheap` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | le profil d'économie d'OmniRoute : le modèle le moins cher d'abord ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 84 | `omniroute-thrifty` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | le profil d'économie d'OmniRoute avec un palier à lui, `thrifty` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 85 | `omniroute-fast` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | le profil de latence d'OmniRoute, celui que le catalogue donne aussi à `auto/best-fast` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 86 | `omniroute-best-coding-fast` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | la route `best-coding-fast` d'OmniRoute, que son catalogue associe au profil de latence de `auto/best-fast` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 87 | `omniroute-coding` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | le profil de code d'OmniRoute, celui que le catalogue donne aussi à `auto/best-coding` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 88 | `omniroute-coding-fast` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | la catégorie code d'OmniRoute au palier `fast` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 89 | `omniroute-coding-cheap` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | la catégorie code d'OmniRoute au palier `cheap` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 90 | `omniroute-coding-free` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | la catégorie code d'OmniRoute au palier `free` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 91 | `omniroute-coding-reliable` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | la catégorie code d'OmniRoute au palier `reliable` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 92 | `omniroute-reasoning` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | la catégorie raisonnement d'OmniRoute, sans palier ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 93 | `omniroute-smart` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | le profil de qualité d'OmniRoute avec un taux d'exploration plus haut, celui que le catalogue donne aussi à `auto/best-reasoning` ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 94 | `omniroute-chaos` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | l'envoi en parallèle d'OmniRoute : une requête part vers plusieurs modèles à la fois, un par fournisseur, et dépense donc le quota de chacun ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 95 | `omniroute-best-chaos` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | l'envoi en parallèle d'OmniRoute sous son autre nom : une requête part vers plusieurs modèles à la fois et dépense le quota de chacun ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 96 | `omniroute-family-deepseek` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `deepseek` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 97 | `omniroute-family-gemini` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `gemini` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 98 | `omniroute-family-gemma` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `gemma` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 99 | `omniroute-family-glm` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `glm` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 100 | `omniroute-family-gpt` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `gpt` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 101 | `omniroute-family-kimi` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `kimi` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 102 | `omniroute-family-llama` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `llama` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 103 | `omniroute-family-minimax` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `minimax` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 104 | `omniroute-family-qwen` | ![OmniRoute][badge-OmniRoute] (local) | sans quota | défaut du fournisseur | — | — | le sélecteur de la famille `qwen` d'OmniRoute : la requête va vers un modèle de cette famille parmi les fournisseurs connectés ; aucun routeur ne la prend, d'où l'appel par le nom ; jamais appelée pour de bon |
| 105 | `omniroute-ddgw-claude-haiku-4-5` | ![OmniRoute][badge-OmniRoute] (local), DuckDuckGo AI Chat | sans quota | défaut du fournisseur | — | — | un modèle de Duck.ai, anonyme, sans appels d'outils ni vision ; aucun routeur ne le prend, d'où l'appel par le nom ; les conditions de Duck.ai interdisent à la lettre ce qu'une passerelle fait, le mainteneur l'a routé quand même pour son usage ; jamais appelée pour de bon |
| 106 | `omniroute-ddgw-gpt-5-4-mini` | ![OmniRoute][badge-OmniRoute] (local), DuckDuckGo AI Chat | sans quota | défaut du fournisseur | — | — | un modèle de Duck.ai, anonyme, sans appels d'outils ni vision ; aucun routeur ne le prend, d'où l'appel par le nom ; les conditions de Duck.ai interdisent à la lettre ce qu'une passerelle fait, le mainteneur l'a routé quand même pour son usage ; jamais appelée pour de bon |
| 107 | `omniroute-ddgw-gpt-5-6-luna` | ![OmniRoute][badge-OmniRoute] (local), DuckDuckGo AI Chat | sans quota | défaut du fournisseur | — | — | un modèle de Duck.ai, anonyme, sans appels d'outils ni vision ; aucun routeur ne le prend, d'où l'appel par le nom ; les conditions de Duck.ai interdisent à la lettre ce qu'une passerelle fait, le mainteneur l'a routé quand même pour son usage ; jamais appelée pour de bon |
| 108 | `omniroute-ddgw-mistral-small-2603` | ![OmniRoute][badge-OmniRoute] (local), DuckDuckGo AI Chat | sans quota | défaut du fournisseur | — | — | un modèle de Duck.ai, anonyme, sans appels d'outils ni vision ; aucun routeur ne le prend, d'où l'appel par le nom ; les conditions de Duck.ai interdisent à la lettre ce qu'une passerelle fait, le mainteneur l'a routé quand même pour son usage ; jamais appelée pour de bon |
| 109 | `omniroute-ddgw-tinfoil-gemma4-31b` | ![OmniRoute][badge-OmniRoute] (local), DuckDuckGo AI Chat | sans quota | défaut du fournisseur | — | — | un modèle de Duck.ai, anonyme, sans appels d'outils ni vision ; aucun routeur ne le prend, d'où l'appel par le nom ; les conditions de Duck.ai interdisent à la lettre ce qu'une passerelle fait, le mainteneur l'a routé quand même pour son usage ; jamais appelée pour de bon |
| 110 | `omniroute-ddgw-tinfoil-gpt-oss-120b` | ![OmniRoute][badge-OmniRoute] (local), DuckDuckGo AI Chat | sans quota | défaut du fournisseur | — | — | un modèle de Duck.ai, anonyme, sans appels d'outils ni vision ; aucun routeur ne le prend, d'où l'appel par le nom ; les conditions de Duck.ai interdisent à la lettre ce qu'une passerelle fait, le mainteneur l'a routé quand même pour son usage ; jamais appelée pour de bon |
| 111 | `gpt-oss-safeguard-20b-groq` | ![Groq][badge-Groq] | à la requête, 3 par minute et 1 000 par jour | défaut du fournisseur | — | — | classifieur de sécurité selon une politique que l'appelant fournit (sa fiche, lue le 2026-11-30) : répond un verdict ; modèle de conversation et non de modération, donc écrit sans mode `moderation` que Groq ne sert pas |
| 112 | `omniroute-aihorde-a-zovya-rpg-inpainting` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non fixé : sans objet pour une image | — | — | modèle d'édition d'image (fiche d'AI Horde : inpainting) : demande une image source et un masque, qu'une demande de génération ne porte pas ; `Auto-Image` n'en tient aucun, jamais essayé |
| 113 | `omniroute-aihorde-anything-diffusion-inpainting` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non fixé : sans objet pour une image | — | — | modèle d'édition d'image (fiche d'AI Horde : inpainting) : demande une image source et un masque, qu'une demande de génération ne porte pas ; `Auto-Image` n'en tient aucun, jamais essayé |
| 114 | `omniroute-aihorde-deliberate-inpainting` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non fixé : sans objet pour une image | — | — | modèle d'édition d'image (fiche d'AI Horde : inpainting) : demande une image source et un masque, qu'une demande de génération ne porte pas ; `Auto-Image` n'en tient aucun, jamais essayé |
| 115 | `omniroute-aihorde-dreamshaper-inpainting` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non fixé : sans objet pour une image | — | — | modèle d'édition d'image (fiche d'AI Horde : inpainting) : demande une image source et un masque, qu'une demande de génération ne porte pas ; `Auto-Image` n'en tient aucun, jamais essayé |
| 116 | `omniroute-aihorde-epic-diffusion-inpainting` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non fixé : sans objet pour une image | — | — | modèle d'édition d'image (fiche d'AI Horde : inpainting) : demande une image source et un masque, qu'une demande de génération ne porte pas ; `Auto-Image` n'en tient aucun, jamais essayé |
| 117 | `omniroute-aihorde-realistic-vision-inpainting` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non fixé : sans objet pour une image | — | — | modèle d'édition d'image (fiche d'AI Horde : inpainting) : demande une image source et un masque, qu'une demande de génération ne porte pas ; `Auto-Image` n'en tient aucun, jamais essayé |
| 118 | `omniroute-aihorde-icomix-inpainting` | ![OmniRoute][badge-OmniRoute] (AI Horde) | gratuit, file d'attente anonyme, limite non lue | non fixé : sans objet pour une image | — | — | modèle d'édition d'image (fiche d'AI Horde : inpainting) : demande une image source et un masque, qu'une demande de génération ne porte pas ; `Auto-Image` n'en tient aucun, jamais essayé |
| 119 | `toolcall-free` | ![OpenRouter][badge-OpenRouter] (:free) | gratuit, vérifié par une personne : voir le commentaire de l'entrée | non fixé : la veille ne règle aucun niveau | — | — | un modèle qui ne renvoie que des appels d'outils, jamais de texte, d'après sa fiche ou son identifiant, confirmé par une personne le 2026-12-09 : un modèle spécialisé, appelé par son nom et hors des cascades générales |
| 120 | `toolcall-kilo` | ![Kilo Gateway][badge-Kilo] | gratuit, vérifié par une personne : voir le commentaire de l'entrée | non fixé : la veille ne règle aucun niveau | — | — | un modèle qui ne renvoie que des appels d'outils, jamais de texte, d'après sa fiche ou son identifiant, confirmé par une personne le 2026-12-09 : un modèle spécialisé, appelé par son nom et hors des cascades générales |
| 121 | `gliner2-pii-nvidia` | ![NVIDIA][badge-NVIDIA] | gratuit, vérifié par une personne : voir le commentaire de l'entrée | non fixé : la veille ne règle aucun niveau | — | — | un extracteur de données structurées, d'après sa fiche ou son identifiant, confirmé par une personne le 2026-12-09 : un modèle spécialisé, appelé par son nom et hors des cascades générales |
| 122 | `toolcall-vercel` | ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | gratuit, vérifié par une personne : voir le commentaire de l'entrée | non fixé : la veille ne règle aucun niveau | — | — | un modèle qui ne renvoie que des appels d'outils, jamais de texte, d'après sa fiche ou son identifiant, confirmé par une personne le 2026-12-09 : un modèle spécialisé, appelé par son nom et hors des cascades générales |


</details>

## Ce qui a été regardé et n'a pas été créé

Des niveaux que la règle demanderait, mais qu'on ne peut pas fixer aujourd'hui.

| Candidat | Ce que la règle demande | Pourquoi pas |
| --- | --- | --- |
| Les entrées NVIDIA (GLM-5.3-Flash, Mistral Large 4, Kimi K3.1 Pro...) | le niveau le plus haut | LiteLLM ne transmet pas `reasoning_effort` à `nvidia_nim/` ; GLM-5.3-Flash est déjà à `max` par défaut |
| GLM-4.7-Flash chez Z AI | — | LiteLLM ne transmet que `thinking`, allumé ou éteint |
| Les entrées OVHcloud (DeepSeek V4.1 Flash, gpt-oss...) et Cent AI | le niveau le plus haut | aucune page lue ne dit quelles valeurs ces modèles acceptent |
| `glyph-cluster-kilo` | `xhigh` | le catalogue de Kilo donne ses niveaux, mais pas `reasoning_effort` parmi ses paramètres, et c'est ce champ que LiteLLM envoie |
| Gemma 4 chez Google, Gemini 2.5 Flash, Gemini 3.7 Flash | le niveau le plus haut | LiteLLM envoie un budget de réflexion à Gemma et aux Gemini 2.5, que la page de Google ne documente pas ; Gemini 3.7 Flash n'a pas de ligne sur cette page |
| DeepSeek V4.1 Flash sans réflexion | 18,5 points en 1,0 s, soit un score de 15,4 | meilleur score de `Auto-Flash-Lite` sur le papier, mais on n'a pas vérifié qu'OVHcloud sait couper la réflexion, et ses 2 requêtes par minute le rendent mauvais en tête |

## Les points ouverts

1. **Kimi K3.1 Pro de NVIDIA dans `Auto-Pro` et `Auto-Flash`.** Son indice (46,5) est le deuxième de `Auto-Pro`, mais il met 155 s en moyenne avant son premier mot, au-delà des 90 s de patience du routeur (médiane de 71 s). L'ordre des contrats, au niveau gardé, le mettrait en tête de `Auto-Flash` ; il n'a pas été appliqué. Il garde la deuxième place du gabarit dans `Auto-Pro` et dans `Auto-Flash`, et la décision est à prendre : le descendre, ou le garder.
2. **Les niveaux fixés ne sont que des valeurs par défaut.** Tout client qui envoie son propre niveau l'emporte, et Claude Code en envoie toujours un : `Auto-Code-Agent` ne tient donc pas le niveau que garde son contrat.
3. **Les niveaux fixés sans délai mesuré.** Pour ces entrées, aucun délai n'est mesuré au niveau fixé : elles gardent l'attente du routeur, et un niveau trop lent serait abandonné et passerait au suivant. La liste est générée, dans [le catalogue](CATALOG.md#niveaux-fixés-sans-délai-mesuré), à partir des niveaux fixés par le modèle de configuration et des chiffres de `docs/catalog_scores.json` : elle ne se tient pas à la main.
4. **Les 20 requêtes par jour de Hydrogen et de 3.8 Flash.** Les têtes de `Auto-Pro` et de `Auto-Flash` s'épuisent vite : la cascade passe alors au membre suivant.
5. **Dans `Auto-Flash-Lite`, les membres sans chiffres passent avant l'entrée de Gemini 3.8 Flash au niveau `low`**, parce que la règle veut que les membres à quota partagé viennent après tous ceux qui ont un quota à eux, même ceux dont les chiffres ne s'appliquent pas. À revoir si on préfère que Gemini 3.8 Flash, à 5,1 s, passe devant des modèles de 34 s ou sans chiffre.
6. **`Auto-Paid` est classé sur des indices estimés.** Artificial Analysis publie un enregistrement par niveau de chaque modèle Claude, mais aucun indice n'a été lu au niveau où chaque entrée est appelée : l'ordre suit l'indice de capacités d'Epoch AI, et la veille de modèles le comparera aux chiffres d'Artificial Analysis.

## Tenir ce document à jour

Une pull request qui change l'ordre d'une cascade ou le niveau fixé d'une entrée change ce document dans la même pull request. Pour vérifier avant de pousser :

```bash
python3 .github/scripts/check_routing_document.py
```

<!-- Les pastilles des fournisseurs : même couleur que PROVIDER_COLOURS dans .github/scripts/generate_catalog.py, que `--check` vérifie. -->
[badge-Aion_Labs]: https://img.shields.io/badge/Aion%20Labs-061929
[badge-Anthropic]: https://img.shields.io/badge/Anthropic-D97757
[badge-AxForge]: https://img.shields.io/badge/AxForge-808080
[badge-Cent_AI]: https://img.shields.io/badge/Cent%20AI-FBBF24
[badge-Cerebras]: https://img.shields.io/badge/Cerebras-808080
[badge-Cloudflare]: https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220
[badge-DeepSeek]: https://img.shields.io/badge/DeepSeek-4D6BFE
[badge-Gemini]: https://img.shields.io/badge/Google%20Gemini-3186FF
[badge-Groq]: https://img.shields.io/badge/Groq-F43E01
[badge-Kilo]: https://img.shields.io/badge/Kilo%20Gateway-FFDD00
[badge-Mistral]: https://img.shields.io/badge/Mistral-FA500F
[badge-NVIDIA]: https://img.shields.io/badge/NVIDIA-76B900
[badge-OVHcloud]: https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C
[badge-OmniRoute]: https://img.shields.io/badge/OmniRoute-E54D5E
[badge-OpenRouter]: https://img.shields.io/badge/OpenRouter-7624F4
[badge-Requesty]: https://img.shields.io/badge/Requesty-1677FF
[badge-SambaNova]: https://img.shields.io/badge/SambaNova-808080
[badge-Synap]: https://img.shields.io/badge/Synap-050608
[badge-Vercel_AI_Gateway]: https://img.shields.io/badge/Vercel%20AI%20Gateway-000000
[badge-Voyage_AI]: https://img.shields.io/badge/Voyage%20AI-012E33
[badge-Zai]: https://img.shields.io/badge/Z%20AI-808080
