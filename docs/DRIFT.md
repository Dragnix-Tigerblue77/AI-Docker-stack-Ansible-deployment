<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

# La veille quotidienne des modèles

[README](../README.md) · [Services](SERVICES.md) · [Variables](VARIABLES.md) · [Passerelle](GATEWAY.md) · [Routage](ROUTING.md) · [Fournisseurs](PROVIDERS.md) · [Catalogue](CATALOG.md) · **Veille** · [LibreChat](LIBRECHAT.md) · [Open WebUI](OPEN_WEBUI.md) · [Claude Code](CLAUDE_CODE.md) · [Exploitation](OPERATIONS.md)

> [!NOTE]
> Les fournisseurs retirent et publient des modèles sans prévenir `LiteLLM_config.yaml.j2`. Ce document dit ce que le workflow quotidien lit, ce qu'il propose et ce qu'il laisse à une personne.
> Les secrets et variables qu'il demande, et le jeton qui écrit, sont dans les sections qui suivent.

## Sommaire

- [Vue d'ensemble](#vue-densemble)
- [Chaque jour : une pull request pour ce qui se supprime, deux pour ce qui s'ajoute, une pour les fiches qui diffèrent, une issue pour un catalogue illisible](#chaque-jour--une-pull-request-pour-ce-qui-se-supprime-deux-pour-ce-qui-sajoute-une-pour-les-fiches-qui-diffèrent-une-issue-pour-un-catalogue-illisible)
- [Où va ce que le workflow trouve](#où-va-ce-que-le-workflow-trouve)
- [Un catalogue illisible : trois tentatives, puis une issue](#un-catalogue-illisible--trois-tentatives-puis-une-issue)
- [Ce qui se supprime : une pull request qui se fusionne seule](#ce-qui-se-supprime--une-pull-request-qui-se-fusionne-seule)
- [L'ordre des cascades : calculé, écrit par la veille, vérifié par la CI](#lordre-des-cascades--calculé-écrit-par-la-veille-vérifié-par-la-ci)
- [Ce qui se décide à la main](#ce-qui-se-décide-à-la-main)
- [Les retraits annoncés](#les-retraits-annoncés)
- [Ce qui s'ajoute : deux pull requests](#ce-qui-sajoute--deux-pull-requests)
- [Trancher un modèle par une réaction](#trancher-un-modèle-par-une-réaction)
- [Les fiches qui diffèrent du catalogue](#les-fiches-qui-diffèrent-du-catalogue)
- [Le classement des nouveaux modèles](#le-classement-des-nouveaux-modèles)
- [La route d'un modèle hors chat](#la-route-dun-modèle-hors-chat)
- [Les contrats par routeur](#les-contrats-par-routeur)
- [Réglages et secrets à prévoir](#réglages-et-secrets-à-prévoir)
- [Les catalogues lus](#les-catalogues-lus)
- [Z AI, Cent AI et Cloudflare : ce que leurs catalogues disent mal](#z-ai-cent-ai-et-cloudflare--ce-que-leurs-catalogues-disent-mal)
- [Les trois travaux et le jeton qui écrit](#les-trois-travaux-et-le-jeton-qui-écrit)

## Vue d'ensemble

Chaque jour à 3 h 17 UTC (4 h 17 à Paris en hiver, 5 h 17 en été), le workflow `.github/workflows/LiteLLM_model_drift.yml` lit le catalogue de chaque fournisseur et compare ce qu'il liste à `templates/LiteLLM_config.yaml.j2`.

```mermaid
flowchart TD
    T1["3 h 17 UTC : tentative 1"] --> G{"gate : cette tentative tourne-t-elle ?"}
    T2["5 h 17 UTC : tentative 2"] --> G
    T3["7 h 17 UTC : tentative 3"] --> G
    G -- "non : la tentative d'avant a tout lu" --> X["fin, sans rien faire"]
    G -- oui --> R["read : lit les catalogues<br/>(clés des fournisseurs, jeton en lecture seule)"]
    R --> S["résumé du run"]
    R -- "artefact" --> P["publish : jeton qui écrit,<br/>aucune clé de fournisseur"]
    R -. "3e tentative, catalogue toujours illisible" .-> I["issue : catalogue illisible"]
    P --> A["pull request des suppressions"]
    P --> B["pull request des ajouts prêts"]
    P --> C["pull request des ajouts à vérifier"]
    P --> D["pull request des fiches"]
    P --> V["issue : rapprochements douteux à trancher"]
    A -. "conditions remplies" .-> M["dependabot-auto-merge.yml fusionne"]
    B -. "conditions remplies" .-> M
    D -. "conditions remplies" .-> M
```

| Ce que le workflow produit | Branche | Qui fusionne |
| --- | --- | --- |
| Les suppressions : modèles que leur fournisseur ne liste plus | `claude/LiteLLM-model-drift-removals` | Le workflow de fusion, sous conditions ; sinon une personne |
| Les ajouts prêts : toutes les informations d'une entrée sont connues | `claude/LiteLLM-model-additions` | Le workflow de fusion, sous conditions ; sinon une personne |
| Les ajouts à vérifier : il manque au moins une information | `claude/LiteLLM-model-additions-to-verify` | Une personne, après avoir comblé ce qui manque |
| Les fiches qui diffèrent du catalogue du fournisseur | `claude/LiteLLM-model-drift-sheets` | Le workflow de fusion, sous conditions ; sinon une personne |
| Un catalogue illisible après trois tentatives | une issue | Elle se ferme à la première lecture réussie |
| Les rapprochements douteux, un commentaire chacun, à trancher d'une réaction | l'issue « Rapprochements douteux à trancher » | Elle se ferme quand il n'en reste aucun |

> [!NOTE]
> **Dès que `main` avance, la veille repart.** La porte ne fusionne pas une pull request en retard sur `main`, et toute fusion
> (d'une personne, de Dependabot ou de la porte elle-même) laisse les autres en retard. `.github/workflows/LiteLLM_model_drift_rebuild.yml`
> relance alors la veille, en une seule tentative comme une exécution lancée à la main, qui les reconstruit sur `main`. Il ne la
> relance pas pour un brouillon ni pour une pull request qui a une section « À relire », que la porte ne fusionne jamais, ni quand une
> exécution tourne déjà sur le dernier commit de `main`.

> [!TIP]
> Les sections qui suivent détaillent chaque ligne de ce tableau. Les paragraphes les plus techniques (les contrats par routeur, les cas de Z AI et de Cloudflare) sont repliés.

## Chaque jour : une pull request pour ce qui se supprime, deux pour ce qui s'ajoute, une pour les fiches qui diffèrent, une issue pour un catalogue illisible

La règle du `model_list` ne se tient pas seule : les fournisseurs retirent et publient des modèles
sans prévenir ce fichier. `check_LiteLLM_model_drift.py` en tient la moitié qui se lit dans le
fichier à chaque pull request, en le lisant **rendu** par Jinja2 seul, toutes les clés de
fournisseur données (il lui faut PyYAML et Jinja2, épinglés dans `requirements.txt`) -- chaque place
de cascade et chaque alias nomment une entrée active, aucun nom n'est déclaré deux fois, chaque entrée
commentée dit au-dessus d'elle qu'elle est « not routed », et pourquoi. L'autre moitié,
`.github/workflows/LiteLLM_model_drift.yml` la lit chaque jour à 3 h 17 UTC (4 h 17 à Paris en hiver, 5 h 17 en été), dans le catalogue des fournisseurs. Chaque jour, pour qu'un modèle qu'un fournisseur publie ou
retire attende au plus un jour avant qu'une pull request le propose ou le supprime ; à 3 h 17 UTC parce que ce n'est pas le haut de l'heure, quand tous les workflows planifiés de GitHub démarrent en
même temps, et que ce qu'il propose est prêt avant l'usage de la pile (de 17 h à 22 h en semaine, de
10 h à 22 h le week-end et les jours fériés).

## Où va ce que le workflow trouve

Le rapport entier, section « Contrats par routeur » comprise, va dans le **résumé du run** (l'onglet
*Summary* de l'exécution), qui ne notifie personne. Le résumé donne aussi, dans une section à part, les
entrées actives dont la fiche (`max_input_tokens`, `max_output_tokens`, `supports_vision`) dit autre chose
que le catalogue de leur fournisseur, quand ce catalogue publie le champ, avec ce que la pull request des
fiches (plus bas) en porte et ce qu'elle laisse à corriger à la main. Ce qu'une personne doit lire va dans le
corps de la pull request qu'il concerne, assignée à tigerblue77 : les retraits annoncés dans celle des
suppressions, les modèles redevenus gratuits sur OpenRouter ou chez OVHcloud dans celle des modèles prêts (dans celle
des modèles à vérifier quand la première n'est pas ouverte), et les nouveaux modèles qu'aucun ajout ne
peut porter -- un identifiant d'une autre forme, un fournisseur sans entrée, au-delà du plafond, un
corps trop long --, avec leur entrée à compléter et la raison, dans celle des modèles à vérifier. Une
exécution sans pull request pour le porter, cela n'est que dans le résumé.

## Un catalogue illisible : trois tentatives, puis une issue

> [!NOTE]
> **Une issue pour un catalogue qui reste illisible** (l'autre issue du workflow porte les rapprochements douteux à trancher, plus bas). Un catalogue qui ne se lit
> pas (une erreur HTTP, pas de réponse, une réponse illisible) est relu le même jour à 5 h 17 et 7 h 17 UTC :
> trois tentatives en tout. Une reprise ne refait le run que si la tentative d'avant n'a
> pas pu lire un catalogue, ce que dit aussi un job de lecture annulé, arrivé à son délai ou planté sans rien laisser (sauf quand c'est la liste de modèles elle-même qui est illisible, qu'une reprise ne guérit pas), et se termine sinon en quelques secondes sans rien faire. Si la troisième
> tentative ne le lit toujours
> pas, le workflow ouvre l'issue « Catalogue de fournisseur illisible pour la liste de modèles LiteLLM »,
> assignée à tigerblue77, ou rouvre la même, avec les fournisseurs, la classe de leur statut HTTP (jamais
> une clé ni une réponse) et l'heure des deux tentatives précédentes ; la première exécution qui lit
> chaque catalogue la ferme. Si le job de lecture de la dernière tentative est lui-même coupé avant d'avoir rendu un
> résultat (délai dépassé, annulation, plantage du script), l'issue s'ouvre aussi, sans nommer de fournisseur : aucun
> catalogue n'a été lu, et rien d'autre ne le dirait. Une clé absente n'est pas un échec de lecture : le résumé dit le fournisseur
> « non couvert ». Une exécution lancée à la main est une seule tentative : elle peut fermer l'issue,
> jamais l'ouvrir. D'une tentative à l'autre, rien n'est gardé que GitHub ne garde déjà : le numéro de la
> tentative est la place de la planification qui l'a lancée, et ce qu'a donné la précédente est le nom
> d'un artefact de son run, lu par un job sans clé et au jeton en lecture seule.

## Ce qui se supprime : une pull request qui se fusionne seule

Une seule sorte de constat se traite sans jugement, et le workflow la traite lui-même, **sans IA** :
un modèle que son fournisseur ne liste plus (et, chez ceux dont l'API sait répondre pour un modèle
donné, qui répond à son tour qu'il n'existe pas : une liste peut omettre un modèle encore servi).
`check_LiteLLM_model_drift.py --online --apply` le supprime du `model_list` avec ses places dans les quatre listes de repli, et avec la raison écrite
au-dessus quand elle ne motivait que lui (une raison partagée avec une entrée qui reste est
conservée). Le workflow en fait **une seule pull request**, sur la branche
`claude/LiteLLM-model-drift-removals`, assignée à tigerblue77 : son corps cite, pour chaque
suppression, le fournisseur, l'identifiant, le catalogue lu et la date. Elle est ouverte avec le jeton
d'une App GitHub quand le dépôt en configure une (voir plus bas), et GitHub en lance alors lui-même les
contrôles, `sign-off` compris ; sans App, le workflow écrit avec son propre jeton, qui ne déclenche rien,
et relance lui-même `ansible-ci.yml` et `gitleaks.yml` sur la branche, mais les runs de la pull request
attendent l'approbation d'une personne et la fusion aussi. Elle est réécrite à chaque exécution qui trouve quelque chose à
supprimer (titre et corps compris : une modification à la main est perdue), et fermée avec un commentaire quand plus rien ne se supprime --
sauf si un fournisseur n'a pas pu être lu ou n'a pas de clé, ou si un modèle retiré n'a pas pu être
supprimé, car « rien à supprimer » voudrait alors dire « rien vu » ou « rien que je puisse
supprimer ».

> [!NOTE]
> **Elle se fusionne seule, à des conditions qui tiennent toutes à ce que GitHub dit d'elle** et à rien
> de ce que le workflow y a écrit, sauf une : `.github/workflows/dependabot-auto-merge.yml`, le même qui
> fusionne les mises à jour de Dependabot, la fusionne quand elle est ouverte par le bot Actions ou par
> l'App du workflow (dont la variable `MODEL_DRIFT_APP_SLUG` donne le nom) et porte un seul commit, celui
> du bot Actions dans les deux cas ; qu'elle ne touche que le modèle de configuration, sans y ajouter aucune ligne, `docs/ROUTING.md`, `.github/LiteLLM_router_contracts.yaml` et `.github/scripts/check_compose_template.py` quand ils perdent les lignes propres aux entrées supprimées (des lignes entières, chacune nommant une entrée que le modèle perd dans la même pull request, rien d'ajouté, rien de changé, rien de déplacé : la fusion relit les trois fichiers entiers, sur `main` et sur la tête, et le détail est plus bas), et les deux fichiers générés avec lui, le catalogue `docs/CATALOG.md` et les scores `docs/catalog_scores.json` d'Artificial Analysis et d'Epoch AI, que le job de lecture réécrit dans chaque pull request qu'il ouvre : chacun doit être réécrit (modifié, ni ajouté, ni supprimé, ni renommé, une ligne au moins et au plus 4 000), quelles que soient les lignes qu'il gagne ou perd, jamais sans le modèle, et c'est le contrôle des règles du dépôt, exigé vert, qui prouve que les scores sont des nombres pour des entrées du modèle et que le catalogue est ce que le modèle, les contrats et les scores produisent. Quand une mesure du catalogue a changé, l'historique `docs/catalog_history.json` vient avec eux, aux mêmes conditions de forme, et la fusion le relit en entier, sur `main` et sur la tête : chaque jour de `main` sauf le dernier reste tel quel, et la tête réécrit ce dernier ou garde ce dernier et ajoute un seul jour après lui, au plus tard le lendemain du passage (`historyProblem`, dans `.github/scripts/steps/drift_guards.js`, que les deux workflows chargent) ; le contrôle exigé vert tient le dernier point à ce que mesurent les sources. Quand un point de l'échelle a bougé, les données de la page de l'échelle `docs/ladder.json` viennent avec eux aussi, aux mêmes conditions de forme, et le contrôle exigé vert prouve qu'elles sont ce que le modèle, les contrats et les scores produisent. Ce que cela ouvre : un job de lecture compromis pourrait publier de faux scores, sans que personne les voie, dans une pull request qui fusionne seule ; ils ne pilotent aucun routage ; que les
> lignes qu'elle retire sont, une à une, des entrées de modèle entières, les places de cascade qui
> nomment une entrée retirée dans la même pull request, des commentaires ou des lignes vides, et rien
> d'autre (un réglage, une adresse ou le modèle d'une entrée qui reste n'en sont pas) ; qu'elle
> supprime une entrée au moins et dix au plus (les entrées commentées comptent), en deux cents lignes
> au plus ; que son corps n'a pas de section « À relire » (voir plus bas) ; que sa branche contient
> tout `main`, faute de quoi les contrôles n'ont pas tourné sur l'arbre qui serait fusionné ; et que
> chaque contrôle que le jeu de règles nomme est vert sur son dernier commit. Le contrôle `sign-off`
> n'est pas attendu s'il n'a pas démarré : il lit les commits d'une pull request que GitHub ne lance
> jamais pour une pull request ouverte avec le jeton du workflow (il le lance pour celle de l'App, et il
> doit alors être vert), et il certifie le droit de soumettre ce qu'un commit ajoute, ce que celui-ci ne
> fait pas. Une pull request qui sort de ces conditions
> reste ouverte et attend tigerblue77, comme avant ; les deux plafonds sont `REMOVALS_MAX_ENTRIES` et
> `REMOVALS_MAX_LINES` dans le workflow de fusion, et `check_auto_merge_gate.py` joue ces conditions
> contre des pull requests inventées : celles qui doivent fusionner et, une à une, celles qui ne le
> doivent pas. La pull request des fiches, plus bas, se fusionne de la même façon, à ses conditions à elle.

> [!WARNING]
> **Un commit de quelqu'un d'autre sur la branche arrête tout, et l'exécution échoue pour le dire**,
> chaque jour, jusqu'à ce que la branche soit supprimée (le workflow la refait alors depuis
> `main`) : écraser le travail d'une personne, ou fermer ce sur quoi elle travaille, est la seule chose
> qu'une tâche planifiée ne doit pas faire. Un commit de fusion, comme celui du bouton
> « Update branch », n'est le travail de personne : le workflow reconstruit la branche sans lui. Le
> commit d'une personne qu'une fusion « squash » ou « rebase » de la pull request n'a pas fait entrer
> dans l'historique de `main` continue de compter, tant que la branche n'est pas supprimée.

Quand une suppression retire le premier modèle d'un fournisseur dans la table `head`, la pull request **ajoute** des
lignes (les lignes de la table, réécrites) : elle ne se fusionne pas seule, une personne relit ces lignes, que le corps
de la pull request liste. Le job qui pousse, seul à détenir un jeton qui écrit, n'accepte une ligne changée que sous
cette forme, et seulement avec des noms d'entrées du fichier et des fournisseurs que le modèle déclare
(`check_drift_publish_guard.py` joue cette règle).

Ce que le workflow ne supprime pas est listé, avec la raison, dans la pull request des suppressions et
dans le résumé du run, et la liste complète en est
dans la docstring de `check_LiteLLM_model_drift.py` (« DELETING WHAT A PROVIDER HAS RETIRED ») : un
routeur virtuel (`Auto-Pro`, `Auto-Flash`...), un modèle qu'un alias désigne, la dernière cible d'une cascade (pour chaque jeu de clés de fournisseur,
pas sur leur union), un modèle que le modèle de configuration nomme dans une instruction Jinja (rien ici ne sait
modifier ce qu'une instruction calcule, hors les lignes de la table `head`, qui dit quel modèle un routeur désigne et
que l'outil réécrit à partir des cascades quand elles redonnent exactement la table telle qu'elle est), un fichier dont la lecture sans rendu ne donne pas les mêmes entrées que son
rendu (un `else`, une boucle qui répète une entrée), un catalogue vide ou qui omet plus de la
moitié des identifiants du fichier pour son fournisseur, à partir de trois (une réponse tronquée ressemble à un retrait
massif), et tout ce dont le résultat, relu, n'est pas le fichier d'origine moins la suppression.
Les instructions Jinja qui entourent une entrée supprimée restent : le bloc d'un fournisseur dont
la dernière entrée part est laissé vide, et le rendu n'en change pas.

Les lignes qui ne parlent que d'une entrée supprimée partent avec elle, chacune entière : les contrôles ne feraient
que les signaler, et elles attendraient une personne. Ce sont, dans [`ROUTING.md`](ROUTING.md), toute ligne de tableau
qui ne nomme que des entrées supprimées (celle de chaque routeur dont elle était membre, celle de la section des
entrées appelées par leur nom) ; dans `.github/LiteLLM_router_contracts.yaml`, sa correspondance sous `models:` ou
`speech:` avec les lignes en dessous, son élément d'une liste de `routers:` (un dernier recours, un candidat, en bloc
ou en ligne `{entry: ...}`) et son placement avec ses lignes, ainsi que la clé d'un routeur de `placements:` dont elle
était le seul élément ; dans `check_compose_template.py`, sa déclaration de `LITELLM_CALLED_BY_NAME` et sa ligne de
`LITELLM_WINDOW_UNPUBLISHED`, sur une ligne ou plus. Chaque fichier est relu comme lui-même moins ces lignes, ou garde
toutes les siennes ; un élément qui viderait sa liste reste. Un nom se lit comme partout ailleurs dans la veille : seul,
pas dans un identifiant plus long, pas dans l'adresse d'une page, et, pour un nom qui est un mot ordinaire (`Auto`),
entre guillemets ou entre accents graves seulement. Le job qui pousse ne pousse ces trois fichiers que s'ils sont ceux
de `main` avec des lignes entières en moins, chacune nommant une entrée que le modèle perd, rien d'ajouté, de changé ou
de déplacé, et la fusion automatique ne les accepte qu'ainsi (le « companion guard » que portent les deux workflows, que
`check_drift_publish_guard.py` tient identiques et que `check_auto_merge_gate.py` joue, une condition à la fois).

Aucun commentaire n'est réécrit, et la relecture du résultat porte sur la structure du fichier, pas
sur sa prose. Un commentaire qui ne peut décrire que l'entrée supprimée part avec elle : le bloc collé juste au-dessus
d'une entrée active (le bandeau de section reste), s'il ne contient aucune ligne `# drift-ignore:`, ne nomme aucun
modèle qui reste, et si aucune entrée qui reste ne le partage (celle qui suit, au-delà des lignes vides et des
instructions Jinja, a son propre commentaire, ou n'existe pas, ou part aussi). La pull request les liste sous
« Commentaires supprimés avec elles ». Ce qui reste est listé sous « À relire », car une suppression a pu le rendre faux
-- un commentaire d'entrée qu'il n'était pas sûr de retirer (il nomme un modèle qui reste autrement que comme la
version qui le remplace ou le modèle vers lequel son fournisseur le redirige, porte une ligne
`# drift-ignore:`, ou précède une entrée qui reste sans commentaire à elle), la raison gardée au-dessus des entrées
commentées qui restent d'un groupe dont certaines sont parties (elle peut les compter), l'en-tête
d'une section restée sans entrée, toute ligne de commentaire qui cite un nom ou un identifiant
supprimé, et toute ligne de `docs/ROUTING.md`, des contrats ou de `check_compose_template.py` qui nomme encore une
entrée supprimée sans être l'une des siennes (le placement d'une entrée qui reste, écrit `after:` elle, une ligne de
tableau qui nomme aussi une entrée qui reste, une ligne de prose, le seul élément d'une liste). Une pull request qui a cette section ne se fusionne pas seule : c'est ce qui laisse à une
personne de quoi relire. Les autres partent, elles, sans que personne n'ait rien à faire.

Pour que cette section reste vide, un commentaire de la liste ne décrit que l'entrée juste en dessous : il ne nomme
aucune autre entrée et ne compte rien, et ce qui vaut pour un groupe est un en-tête séparé des entrées par une ligne
vide, qui ne nomme ni ne compte aucune entrée (CLAUDE.md). Deux renvois restent permis, sous ces formes seulement :
`replaced by "<model_name>"` pour une version plus ancienne, et `routes API requests to <id>`, `routes its requests
to <id>`, `route to <id>` ou `names <id> as its replacement` pour un modèle que son fournisseur redirige. Le contrôle
hors ligne, `check_LiteLLM_model_drift.py` sans option, y tient le modèle de la passerelle : il supprime chaque modèle
seul, avec le code du run, et échoue partout où la pull request aurait quelque chose à mettre sous « À relire »,
dans le modèle, dans `docs/ROUTING.md`, dans les contrats ou dans `check_compose_template.py`. Le premier renvoi, lui,
devient faux quand la version qu'il nomme est supprimée : [la veille le corrige](#une-version-plus-ancienne-dont-la-remplaçante-a-disparu)
à l'exécution suivante. Quand elle sait qu'elle le fera, la pull request des suppressions liste ce commentaire sous
« Commentaires que la prochaine exécution corrige », qui ne retient pas la fusion ; sinon il reste sous « À relire ».
Une ligne de ces trois
fichiers qui nomme une entrée sans être l'une des siennes fait échouer le contrôle, sauf la ligne `after:` du placement
d'une autre entrée : c'est une décision d'une personne, pas une ligne mal écrite, et la pull request des suppressions la
liste toujours sous « À relire », pour qu'une personne la reprenne.

## L'ordre des cascades : calculé, écrit par la veille, vérifié par la CI

Depuis la décision du mainteneur du 2026-12-01 (l'ordre ne doit jamais dériver des règles, les placements faits à la main restant), l'ordre de chaque cascade et les lignes de la table `head` sont **calculés** par `.github/scripts/generate_cascade_order.py` à partir des contrats par routeur, de leurs `placements` et des chiffres de `docs/catalog_scores.json`, qui porte aussi le chiffre de chaque seuil (`thresholds`). La CI en refuse tout autre ordre, avec la commande à lancer.

- **Ce que la veille écrit.** Quand une exécution rafraîchit les chiffres dans une pull request (suppressions, ajouts, fiches), elle y écrit aussi l'ordre qu'ils donnent : cascades, table `head` et lignes de `docs/ROUTING.md`, le catalogue étant généré depuis ce gabarit rangé. Si l'ordre ne peut pas être calculé (un placement qui ne tient plus, un membre d'un routeur sans contrat qui n'a pas de placement), l'exécution le dit sur la sortie d'erreur et pousse le gabarit tel quel, que la CI refuse.
- **Ce que la fusion automatique accepte.** Les pull requests de suppressions, de fiches et d'ajouts prêts peuvent changer l'ordre sans qu'une personne le relise, à une condition que le workflow de fusion lit dans les deux fichiers entiers : les mêmes membres sous les mêmes conditions (moins ceux qu'une suppression retire, plus ceux qu'un ajout apporte), chaque cascade écrite comme le générateur l'écrit, les lignes de `docs/ROUTING.md` les mêmes à leur rang près. Les trois routeurs de l'échelle des délais (`Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`) sont lus comme un seul ensemble, et leurs trois jumeaux privés (`Auto-Pro-private`, `Auto-Flash-private`, `Auto-Flash-Lite-private`) comme un second : un membre, et sa ligne de `docs/ROUTING.md`, peut passer d'un routeur à un autre du même ensemble sous les mêmes conditions quand ses chiffres changent, une seule fois parmi les trois, jamais d'un ensemble à l'autre, et la ligne qui nomme le routeur sur lequel une cascade se replie reste dans la sienne. Le mainteneur l'a accepté avec les limites de délai le 2026-12-14. Que l'ordre soit **le bon** est ce que la CI prouve, par une étape qu'il exige verte, au lieu que le workflow refasse le calcul. Tous les autres garde-fous (suppressions seules, au plus dix entrées, valeurs de fiches seules ; pour un ajout, des entrées entières, sans plafond) sont lus sur le fichier remis dans l'ordre de `main`. Un ajout prêt peut donc arriver en tête d'un routeur si ses chiffres l'y mettent : l'ancienne tête devient la deuxième, et rien n'est retiré. Le mainteneur l'a accepté le 2026-12-02 plutôt que de relire chaque nouvelle tête.
- **Ce qu'une personne garde.** Les placements : le rang, la place « derrière telle entrée » ou « en dernier » d'un membre qu'aucune source ne classe, avec la raison et la source, toujours respectés et jamais écrasés par un chiffre. Les membres que les contrats rangent « sans chiffre » vont en queue des membres gratuits et remontent d'eux-mêmes le jour où un chiffre arrive. Il en va de même sur un routeur qu'aucune source ne classe (décision, extraction, reranking) : un membre que la veille y ajoute n'a pas de placement et se range à la queue, dans l'ordre où elle l'a écrit, sans geste d'une personne.

## Les sources de chaque routeur, et le rapprochement quotidien

Chaque routeur dit, dans la section `ranked_by` de `.github/LiteLLM_router_contracts.yaml`, **le chiffre qui le classe et ses sources, par priorité**, et les mêmes règles valent partout.

| Routeur | Chiffre | Sources, par priorité |
| --- | --- | --- |
| `Auto-Pro`, `Auto-Flash`, `Auto-Flash-Lite`, `Auto-Fiction`, `Auto-Paid` | indice d'intelligence | Artificial Analysis, puis l'indice de capacités d'Epoch AI, puis LMArena |
| `Auto-Code`, `Auto-Code-Agent` | position sur les épreuves de code | Epoch AI, puis estimée depuis l'indice |
| `Auto-STT` | taux d'erreur de mots (`aa_wer_index`), en pourcentage (Artificial Analysis le donne en fraction, la dérive le multiplie par 100), le plus bas d'abord | Artificial Analysis, point d'accès gratuit `speech-to-text` |
| `Auto-TTS` | note Elo (`elo`), la plus haute d'abord | Artificial Analysis, point d'accès gratuit `text-to-speech` |
| `Auto-Image` | note Elo (`aa_image_elo`), la plus haute d'abord | Artificial Analysis, point d'accès gratuit `text-to-image`, puis LMArena, configuration `text_to_image`, convertie et dite estimée |
| `Auto-Image-Edit` | note Elo (`aa_image_elo`), la plus haute d'abord | Artificial Analysis, point d'accès gratuit `image-editing`, puis LMArena, configuration `image_edit`, convertie et dite estimée |
| `Auto-Rerank`, `Auto-Decision`, `Auto-Extraction` | aucun | aucune source publique : les placements des contrats |

- **Les sources se combinent par priorité, jamais par moyenne.** Le chiffre de la première source qui mesure le membre **au niveau où il est appelé** est pris tel quel ; à défaut, celui de la suivante, converti dans l'échelle de la première par une calibration monotone ajustée sur les entrées qui ont les deux (la droite de `fallback_index` pour Epoch AI, une droite ajustée par la veille pour LMArena), et dit « estimé » partout. Une moyenne déplacerait un modèle selon les sources qui le couvrent : seule Artificial Analysis mesure au niveau de réflexion exact, et LMArena mesure une préférence de votants, non une capacité.
- **LMArena** est lu par le job de lecture seul, comme Artificial Analysis et Epoch AI, dans le jeu de données officiel `lmarena-ai/leaderboard-dataset` (configuration `text`, partie `latest`, catégorie `overall`), par l'API JSON de Hugging Face, sans clé et sans lecture de page, cent lignes à la fois jusqu'au total qu'elle annonce. Licence CC BY 4.0 : le classement est attribué à LMArena partout où un de ses chiffres est montré (`docs/CATALOG.md`, la colonne « Raison » de `docs/ROUTING.md`). Un nom qui porte un niveau (« Gemini 3.7 Flash (High) ») ne correspond qu'à une entrée de ce niveau, et un nom sans niveau est le niveau par défaut du fournisseur ; un nom que deux modèles épellent pareil, ou qui n'en épelle qu'un début, n'est jamais pris en silence. Le lien d'une entrée est la ligne `lmarena:` de sa correspondance dans les contrats, le nom d'affichage niveau compris.
- **Le créateur** de chaque entrée liée est gardé au passage, dans la section `creators` de `docs/catalog_scores.json` : celui de la fiche d'Artificial Analysis d'abord, l'organisation de LMArena ensuite, reporté du fichier quand la source n'a pu être lue. Seule la page de l'échelle `docs/ladder.html` le lit, pour son filtre « Créateur » ; une entrée sans créateur lu y prend le préfixe éditeur de son identifiant, ou à défaut son fournisseur.
- **La voix** : Artificial Analysis publie le taux d'erreur de mots des modèles de transcription et la note Elo des modèles de synthèse vocale, lus avec la même clé et la même attribution. La table `speech:` des contrats relie chaque entrée à son modèle (`id` et `kind`). Un membre sans chiffre garde son placement, ou va en queue.
- **Le rapprochement est relancé chaque jour** pour chaque entrée sans lien, dans chaque routeur : les lignes `no_record` datées (« Artificial Analysis lists no X on <date> »), les liens Epoch AI jamais cherchés, les entrées sans ligne de contrat. Une correspondance **certaine** (un seul nom, au bon niveau) est écrite dans les contrats, dans la pull request des fiches, qui fusionne seule sous son garde ; une correspondance douteuse (plusieurs noms possibles, un nom qui n'en épelle qu'un début, un nom sans niveau pour une entrée qui en fixe un) est **mise à trancher** : un commentaire par candidat sur l'issue « Rapprochements douteux à trancher », auquel 👍 ou 👎 répond (section suivante), jamais écrite d'elle-même. L'enregistrement d'Artificial Analysis relève du même rapprochement : une ligne `no_record` datée est remplacée par `slug`, `level` et `level_source` quand une seule famille épelle comme l'identifiant et qu'elle a l'enregistrement du niveau que l'entrée fixe (ou son seul enregistrement, sans niveau) ; une entrée qui ne fixe aucun niveau devant une famille de plusieurs ne reçoit rien, un enregistrement pris à un niveau inconnu ne décrivant rien. Les lignes `no_record` qui disent pourquoi aucun enregistrement ne peut décrire l'entrée (un routeur qui choisit un modèle par requête, une route virtuelle) ne sont jamais touchées.
- **Ce que la fusion automatique accepte** de ces liens : le « garde des liens » (`linksProblem`, écrit une fois dans `.github/scripts/steps/drift_guards.js`, que les deux workflows chargent) lit les deux fichiers entiers : chaque ligne de `main` est dans la tête, dans son ordre, et chaque ligne ajoutée est de la forme que donne l'écrivain, là où il la met (une ligne `lmarena:` ou `eci:` sous l'en-tête d'une ligne de `models:`, une nouvelle ligne en fin de `models:` pour une entrée du gabarit qui n'en avait pas, avec tous les liens trouvés pour elle, chacun compté, une ligne de `speech:`), dans une ligne qui ne dit pas pourquoi aucun enregistrement ne la décrit, et au plus `SHEETS_MAX_LINKS`. Une pull request qui ne porte que des liens, sans changement du gabarit (un lien qui ne déplace rien, parce qu'un enregistrement d'Artificial Analysis classe déjà l'entrée), ne liste que les contrats et les deux fichiers générés : la fusion lit alors le gabarit en entier, sur `main` et sur la tête, qui doit être le même texte, exige les deux fichiers générés réécrits et pose le même garde des liens et les mêmes plafonds. Comme un chiffre, un lien décide quel enregistrement décrit une entrée : fusionné sans relecture, il peut réordonner une cascade, têtes comprises, sans jamais ajouter, retirer ni modifier une entrée. Le mainteneur l'a accepté le 2026-12-02, avec le risque des chiffres.

## Ce qui se décide à la main

Tout le reste se décide à la main, et c'est voulu : ajouter un modèle est un choix (gratuit ? dans
quelle cascade, à quel rang ?), un retrait seulement annoncé n'en est pas encore un, un modèle
redevenu gratuit rouvre une raison que quelqu'un a écrite -- et la règle veut que chaque affirmation
de la liste cite la page du fournisseur et la date de la vérification. Un modèle examiné et écarté
cesse d'être signalé par une ligne `# drift-ignore: <fournisseur>/<id> -- <raison>` dans le fichier. La raison est qu'il n'est pas gratuit, qu'il n'est pas servi ou pas appelable : jamais qu'il serait redondant, sans mesure ou inutile.

## Les retraits annoncés

**Un retrait annoncé a deux sources, et l'une vérifie l'autre.** Beaucoup de fournisseurs n'annoncent
rien dans leur API (celle de Google ne publie aucune dépréciation), alors que la carte des prix publique
de LiteLLM (`model_prices_and_context_window.json`, dans son dépôt GitHub) porte une `deprecation_date`
pour les modèles qu'elle sait condamnés. Le contrôle lit cette carte une fois par run, sans clé et sans
jamais appeler un modèle, et rapproche pour chaque entrée, active ou commentée, le signal du fournisseur
et la date de la carte. Les deux se taisent : rien. Une seule des deux sources annonce (l'autre se tait
ou ne connaît pas le modèle) : le retrait est annoncé, et la ligne dit laquelle l'a dit. Les deux
annoncent le même jour : une alerte qui cite les deux. Elles se contredisent (deux jours différents, ou
le fournisseur qui indique le modèle actif, `active: true` chez Groq ou `deprecated: false` chez
Cerebras, SambaNova et Cloudflare, contre une date de la carte) : la plus proche est retenue, et un
**avertissement** nomme les deux sources et ce que chacune dit, dans le résumé et dans le corps de la
pull request des suppressions. Une date dépassée alors que le fournisseur liste toujours le modèle reste
une alerte, qui le dit. La carte ne supprime jamais rien : la suppression ne dépend que du catalogue du
fournisseur, et une carte illisible est l'erreur de cette source seule, dite dans le résumé, sans effet
sur les suppressions, les reprises ni l'issue, et sans cacher ce que les fournisseurs annoncent
eux-mêmes. Les entrées que LiteLLM atteint par `openai/<id>` chez Kilo Gateway, Requesty, Cent AI et
Aion Labs n'ont pas de clé dans la carte et ne sont pas rapprochées.

## Ce qui s'ajoute : deux pull requests

**Les nouveaux modèles de tous les usages sont signalés, chacun avec son usage.** Aucun filtre n'écarte
un modèle parce qu'il sert à autre chose que le chat : un nouveau modèle de transcription, de synthèse
vocale, d'embeddings, d'image ou de modération est listé comme les autres, dans les mêmes sections («
Nouveaux modèles gratuits » ou « à examiner », selon que l'API du fournisseur dit la gratuité ou non),
et sa ligne dit son usage. L'usage vient du catalogue quand il le dit (la tâche chez Cloudflare, les
modalités de sortie chez OpenRouter et Kilo Gateway, dont `speech`, `transcription`, `rerank` et `decisions`, les
méthodes chez Gemini, où `bidiGenerateContent` seul est une session de l'API Live, `completion_chat` chez
Mistral) et de la fin de l'identifiant sinon (`USAGE_MARKERS` dans `check_LiteLLM_model_drift.py` ; le nom du
vendeur, comme `fish-audio/`, ne compte pas) ; un modèle que ni l'un ni l'autre ne classe est dit « unclassified ».
Un agent (Deep Research, Antigravity, qu'on n'atteint que par l'API Interactions de Gemini), un modèle de musique
et un détecteur qui lit une vidéo, une image ou un son (le détecteur de vidéos synthétiques de NVIDIA) n'ont aucun
`model_info.mode` de LiteLLM qui leur convienne : ils restent des lignes du rapport, qui disent ce qu'ils sont ; un
détecteur de texte généré, lui, est un modèle spécialisé, appelé par son nom. Seul un modèle de chat va plus loin : le
classement d'Artificial Analysis et l'entrée à coller ne portent que lui. Les pull requests d'ajout
ci-dessous écrivent, elles, l'entrée de **tous** les usages, avec le `model_info.mode` de leur usage et
le groupe d'accès qui va avec (voir [« Les groupes d'accès »](GATEWAY.md#les-groupes-daccès--limiter-une-clé-à-un-type-de-modèles)) ; seul un modèle dont l'exécution ne sait
pas dire le type (un usage qu'elle ne classe pas, une tâche Cloudflare qu'elle ne connaît pas), ou dont le type n'a
pas de `mode` (un agent, un modèle de musique, un détecteur de vidéos, d'images ou de sons), reste une ligne du
rapport, son entrée s'écrivant alors à la main.

**Les ajouts arrivent en deux pull requests : celle des modèles prêts se fusionne seule, à des conditions strictes, celle des modèles à vérifier reste à une personne.** Le workflow les
tient à jour comme celle des suppressions (`main` plus un commit du bot Actions, refaite à chaque
exécution, écrite avec le jeton de l'App quand il y en a une, assignée à tigerblue77), chacune sur sa
branche, et `dependabot-auto-merge.yml` ne reconnaît que la branche des prêts, la sienne, parmi les deux
(`check_auto_merge_gate.py` joue les deux branches contre lui). Elles se partagent
les modèles selon ce que l'exécution sait d'eux, jamais selon leur fournisseur :

- **`claude/LiteLLM-model-additions`, les modèles prêts, qui se fusionnent seuls sous les conditions de l'encadré ci-dessous** : ceux dont l'exécution tient ce qu'un ajout
  demande, et rien de plus -- une gratuité que le fournisseur dit lui-même, dans son API ou sur sa page
  (les modèles `:free` d'OpenRouter à 0 $, les modèles `isFree` de Kilo Gateway, les modèles
  `availableToFreeTier` de la page des modèles de Vercel AI Gateway, les modèles du tableau du plan gratuit
  (`freeRows`) de la page des limites de Groq, dont la ligne donne aussi les `rpm`, `tpm`, `rpd` et `tpd` que l'entrée écrit, et
  les modèles dont la page des prix de Z AI dit « Free » en entrée comme en sortie), et, **hors chat**, une
  route que le fichier sert déjà chez le même fournisseur (une entrée du même `mode`, sous un préfixe que le code de
  LiteLLM ne refuse pas pour ce type), ce qui montre que LiteLLM la connaît sous ce préfixe, ou que le code de LiteLLM lui-même a un traitement propre pour ce type chez ce
  fournisseur (voir « La route d'un modèle hors chat » plus bas). Un type de modèle que la passerelle n'a aucun routeur pour
  (image, vidéo, modération, OCR) n'est plus un obstacle : un modèle gratuit qui s'appelle est pris, que l'un
  de ses clients s'en serve ou non, et son entrée est écrite avec le `mode` de LiteLLM pour ce type et un
  groupe nommé pour lui, dans aucune cascade, appelée par son nom (aucune déclaration de plus n'est requise
  d'un type que `check_compose_template.py` ne juge pas). **Pour le chat, aucun chiffre n'est exigé** : un
  chiffre d'Artificial Analysis rapproché de façon sûre (la fin de l'identifiant, sans `:free`, s'écrit à la casse et à la
  ponctuation près comme le slug ou le nom d'une seule entrée du classement, sans marque de variante entre
  parenthèses) **ou** l'indice de capacités d'Epoch AI (le nom d'une seule entrée de l'indice, une fois ramené aux
  lettres et aux chiffres, est celui de la fin de l'identifiant) le place, les deux étant lus pour chaque modèle et
  donnés dans le corps. Sans chiffre sûr de l'un ni de l'autre, le modèle est écrit quand même, **non mesuré**, en queue
  des membres gratuits de sa cascade, et la ligne de `docs/ROUTING.md` le dit (« non mesuré » dans ses cellules d'indice et de délai). Il ne lui manque
  alors que de ne rien savoir du tout : ni l'un ni l'autre des deux classements n'a été lu à cette exécution. La route
  qu'une entrée de plus d'un type demande reste ce que le fichier montre, et le script ne demande pas à LiteLLM si elle existe. Un fournisseur dont la gratuité deviendrait
  lisible dans son API ou sur sa page y arriverait sans que la règle change. Une page qui ne se lit pas est l'erreur de ce
  fournisseur, et ses modèles reviennent « à vérifier », jamais « gratuits ». Y vont aussi, **enregistrés comme payants**, les
  nouveaux modèles d'un fournisseur dont la ligne de `LITELLM_FREE_API_TIER` (dans `check_compose_template.py`) dit
  que son API n'a pas d'offre gratuite, quand le fichier n'a de lui que des entrées commentées (aujourd'hui Mistral,
  DeepSeek et Cent AI) : la réponse est connue d'avance, donc l'entrée est écrite directement **commentée**, sous une raison
  « not routed » qui reprend la raison, la page et le jour de cette ligne, sans cascade, sans ligne de
  `docs/ROUTING.md` et sans cellule à compléter. Le corps les liste à raison d'une ligne par modèle, sous un titre à
  part. La ligne est lue par le script en important `check_compose_template.py` à la demande, et le job qui écrit ne
  reçoit que le texte de la raison, qu'il borne (une ligne d'ASCII imprimable, sans accolade) : il ne peut écrire un
  modèle payant qu'en commentaire. Le jour où une personne change la ligne du fournisseur pour dire que son API a une
  offre gratuite, ses nouveaux modèles sont de nouveau proposés comme les autres. Un fournisseur sans ligne, ou dont
  le fichier a une entrée active, reste proposé « à vérifier » : c'est alors à une personne de répondre ;
- **`claude/LiteLLM-model-additions-to-verify`, les modèles à vérifier, en brouillon** : tous ceux à qui
  il manque au moins une de ces informations, quel que soit leur fournisseur -- une gratuité que ni
  l'API ni la page du fournisseur ne disent (Gemini, Cerebras, SambaNova, NVIDIA, Cent AI,
  Mistral, DeepSeek, et tout modèle que la page de Groq ou de Z AI ne liste pas ou qu'OVHcloud ne sert pas sans clé à
  un rythme utilisable), une lecture des deux classements qui a échoué, ou, hors chat, une
  route que le fichier ne sert encore chez aucune entrée du même fournisseur et que la recherche dans LiteLLM n'a pas tranchée. L'entrée est écrite quand même, avec le `mode`
  de LiteLLM pour son type, dans aucune cascade s'il n'a pas de routeur, et la personne la garde ou l'écarte par une
  ligne `drift-ignore`. Y va aussi, quoi que l'exécution sache de lui, un **modèle spécialisé** (un traducteur, un
  résumeur, un classifieur, un modèle affiné pour un domaine et les autres de `SPECIALISED_USAGES`) : son type se lit
  sur sa fiche ou son identifiant, ce qu'une personne confirme (sauf un modèle de jeu de rôle que son catalogue étiquette, que la pull request des ajouts prêts écrit d'emblée dans son routeur, voir la ligne de MegaNova plus bas). Il est écrit comme une entrée de chat, sans place dans
  une cascade, appelée par son nom, avec à côté sa ligne de `LITELLM_CALLED_BY_NAME` et sa ligne de la section des
  entrées appelées par leur nom de [`ROUTING.md`](ROUTING.md), et il se tranche par une réaction comme les autres
  (voir plus bas). Son corps dit, pour chaque
  modèle, ce qui manque et comment l'obtenir : la page de tarifs à ouvrir et ce qu'il faut y chercher,
  l'endroit du classement où le chercher, une commande qui lit le modèle dans le catalogue du
  fournisseur sans rien afficher de secret (celles qui demandent une clé se lancent en root sur la
  machine qui fait tourner la pile, et lisent la clé dans le conteneur LiteLLM), le commentaire daté à
  écrire au-dessus de l'entrée, et la ligne `drift-ignore` toute prête si la réponse est non. Là où
  GitHub refuse un brouillon, comme sur un dépôt privé de son plan gratuit, elle est ouverte prête à
  relire, et son corps seul dit d'attendre.

> [!WARNING]
> **Ce que la fusion automatique des ajouts prêts risque, et ce qui le borne.** Une pull request de modèles prêts qui
> se fusionne sans que personne la lise branche la passerelle sur un modèle de plus que personne n'a regardé :
> l'entrée est servie, et, si elle a une place dans une cascade, des requêtes y passent. Ce qui le borne tient à ce que
> `.github/workflows/dependabot-auto-merge.yml` lit, dans les deux fichiers entiers du modèle de configuration (sur
> `main` et sur la tête) et jamais dans le corps que le workflow a écrit :
>
> - **elle ne fait qu'ajouter** : chaque ligne de `main` est là, dans le même ordre, et rien d'autre que des lignes
>   d'une forme que le constructeur écrit n'y est ajouté ; une ligne changée ou déplacée la laisse à une personne, et une
>   ligne retirée aussi, sauf une **réactivation** : le bloc d'une entrée que la veille a elle-même écrite comme « LiteLLM ne
>   sait pas l'appeler » (sa ligne vide, son commentaire et l'entrée commentée, rien d'autre) s'en va quand la tête écrit à
>   sa place l'entrée active de même nom et de même modèle, avec sa place de cascade ; les
>   comptes de lignes de GitHub doivent s'accorder avec les deux fichiers entiers ;
> - **une version peut en remplacer une autre** : des entrées actives de `main` sont commentées ligne pour ligne, sous une
>   note qui nomme une nouvelle entrée active de chat du même fournisseur, à la même adresse et avec le même crédit ; un modèle
>   payant n'est actif que si l'une d'elles le nomme, un prix plus haut n'est accepté que sous la note d'une personne, et
>   seules leurs places de cascade et leurs lignes s'en vont. La porte ne compare ni prix ni capacités, ce que fait le job qui
>   lit le catalogue. Un modèle payant n'est routé sans personne que dans ce cas, à un prix égal ou plus bas (choix du
>   mainteneur, 2026-12-24) ;
> - **le commentaire d'une version plus ancienne peut être corrigé**, quand la version qu'il dit la remplacer n'est plus le nom
>   d'aucune entrée de `main` : il devient, en entier, la seule ligne que la veille écrit, qui nomme une entrée **active** de chat
>   du même fournisseur, présente sur `main`, et ne route rien ; ou bien l'entrée est réactivée comme ci-dessus. La porte relit
>   dans les deux fichiers que le nom a disparu, que le commentaire n'est qu'à cette entrée (ni `drift-ignore`, ni nom d'une
>   autre entrée) et que les lignes de l'entrée ne changent pas ; la comparaison des deux versions reste celle du job qui lit
>   le catalogue ;
> - **autant d'entrées qu'elle en apporte**, sans plafond depuis le 2026-12-06 : un plafond bornait ce qu'apporte un run, pas ce qu'apportent les suivants, et retenait chaque lot de modèles qu'une personne avait gardés, alors que le job qui écrit la pull request n'en accepte de toute façon qu'un nombre borné (`ADDITION_LIMIT` de `LiteLLM_model_drift.yml`) ; **toutes d'un fournisseur que le
>   fichier a déjà** : une entrée suit l'entrée de son fournisseur qui la précède, et en reprend le préfixe de modèle,
>   l'`api_base`, la clé ou le nom du crédit, l'en-tête `Authorization` et le groupe de données, sans en changer un
>   caractère (aucun nouveau fournisseur, aucun nouveau crédit, aucune nouvelle adresse) ; son groupe de type est celui
>   que son `mode` donne, jamais `Code-Agent` ni un autre ; son nom n'est aucun mot du fichier, et aucune autre entrée
>   n'appelle son modèle à son adresse ;
> - **une entrée active porte le commentaire d'un modèle gratuit, une entrée commentée celui d'un modèle payant ou que
>   LiteLLM ne sait pas appeler**, et elle peut suivre une entrée active ou commentée du même fournisseur (jamais une
>   entrée écrite comme inappelable) : elle n'est donc qu'un commentaire, dans aucune cascade, qui ne route rien ;
> - **ses places de cascade sont seulement pour ces entrées** : une place nomme une des nouvelles entrées actives, une
>   fois, dans une cascade `Auto-...`, seule ou sous une condition que le fichier utilise déjà, au rang où ses chiffres la
>   mettent, la tête comprise (le garde la lit en queue, sur la pull request remise dans l'ordre de `main`) ; une place
>   sous une condition inconnue ou pour une autre entrée la laisse à une personne. Un modèle appelé par son nom n'en a aucune ;
> - **la ligne `head` d'un routeur n'est complétée que d'une façon** : quand le premier membre d'un fournisseur entre dans la
>   cascade d'un routeur dont la ligne finit par `false`, elle gagne `'<entrée>' if has.<Clé> else`, juste avant ce `false`, pour
>   le premier nouveau membre de la cascade sous exactement cette clé, un seul terme par fournisseur, et les termes de `main`
>   restent, dans leur ordre. Un terme qui nomme une entrée qui n'est pas ce membre, un autre fournisseur ou la cascade d'un autre
>   routeur, un terme de `main` changé ou déplacé : la pull request attend une personne. Le `false` final ne cède sa place
>   qu'au premier nouveau membre de la cascade écrit sans condition, celui d'un fournisseur sans clé, qui sert le routeur
>   quelles que soient les clés ; toute autre fin de ligne attend une personne.
>   Une ligne réécrite sans terme neuf (l'ordre que donnent les chiffres) reste tenue par ce que la CI dit de l'ordre ;
> - **les lignes écrites à côté sont celles que ses places demandent** : une ligne de tableau de `docs/ROUTING.md` (à la fin
>   d'un tableau, dont chaque cellule est une de celles que le constructeur écrit, le fournisseur y étant sa pastille seule, comme dans toutes les autres lignes : `![Google Gemini][badge-Gemini]`, et `![OpenRouter][badge-OpenRouter] (:free)` pour OpenRouter, dont les modèles sont tous `:free`) et une ligne de `LITELLM_WINDOW_UNPUBLISHED`
>   dans `check_compose_template.py` (juste avant la ligne qui ferme la table), chacune pour une place ; et, pour un
>   **modèle spécialisé qu'une personne a gardé** (une nouvelle entrée active de chat, sans place, sous la note
>   `# Verified by ...` d'une décision), une ligne à la fin de la section des entrées appelées par leur nom de
>   `docs/ROUTING.md` et une ligne à la fin de `LITELLM_CALLED_BY_NAME`, dans les mots exacts du constructeur pour le
>   jour de cette note. Rien d'autre : aucune de ces deux lignes pour une entrée sans cette note, pour une entrée qui a
>   une place ou que `main` a déjà, deux fois pour la même, ni ailleurs, et ces deux fichiers ne perdent aucune ligne.
>   La note suffit au garde parce que seul le job qui écrit de la veille pousse sur cette branche, et qu'il n'écrit cette
>   note que pour une décision que le `gate` de la veille a lue sur une réaction ;
> - **son corps n'a pas de section « À relire »**, sa tête contient tout `main`, elle porte un seul commit du bot Actions, et chaque
>   contrôle du jeu de règles est vert sur le dernier commit, `sign-off` compris ; le catalogue et les scores sont réécrits à
>   côté comme pour les autres pull requests.
>
> Les cellules « à compléter » de `docs/ROUTING.md` et les lignes de `LITELLM_WINDOW_UNPUBLISHED` restent donc à une personne,
> après la fusion : l'ajout est sûr, il n'est pas fini. La pull request des ajouts à vérifier n'est jamais fusionnée seule : elle est
> en brouillon, et ses commentaires disent « pas encore vérifié ».

Le commit ajoute chaque entrée après la dernière entrée de son fournisseur et du même usage (la dernière
active, sinon la dernière commentée ; à défaut d'entrée du même `mode`, la dernière entrée de texte),
dont elle reprend la clé et l'`api_base` (les embeddings de Cloudflare reprennent ceux de leur entrée,
qui lit la base dans l'environnement), sous un commentaire qui dit d'où elle vient et quand ; elle est
commentée, avec une raison provisoire, chez un fournisseur qui n'a aucune entrée active. Une entrée
active d'un usage qui a un routeur est mise en **queue** de la cascade de ce routeur, sous la condition
de la clé de son fournisseur, puisqu'une telle entrée est toujours dans une cascade : `Auto-Flash-Lite`,
le routeur sans seuil, pour le texte, d'où les règles qui écrivent les cascades la déplacent, dans la même pull request,
dans celui de `Auto-Pro`, `Auto-Flash` et `Auto-Flash-Lite` que ses chiffres lui donnent (`Auto-Fiction` pour Aion Labs,
`Auto-Paid` pour Anthropic), `Auto-TTS`, `Auto-STT`,
`Auto-Decision`, `Auto-Extraction` ou `Auto-Rerank` pour la voix, la transcription, les décisions, l'extraction et le reclassement.
Une entrée d'un fournisseur `Private-Data` mise dans `Auto-Flash-Lite` l'est aussi, sous la même condition, en queue de
son jumeau privé `Auto-Flash-Lite-private`, avec sa ligne dans le tableau de celui-ci, et passe dans le jumeau du routeur
où les règles la déplacent : le jumeau tient les membres `Private-Data` de son routeur, et le contrôle de la fusion
n'accepte ce second emplacement que pour eux. Une entrée
de texte porte la fiche que le catalogue de son fournisseur donne (`model_info.max_input_tokens`,
`max_output_tokens`, `supports_vision`, et seulement ce qu'il en donne). Pour que chaque contrôle de la pull request
passe, le commit écrit aussi, à côté du modèle de configuration, la ligne de chaque membre de `Auto-Flash-Lite`,
`Auto-Fiction` ou `Auto-Paid` à la fin du tableau de son routeur dans [`ROUTING.md`](ROUTING.md) (niveau « non
fixé », le reste marqué « à compléter » pour une personne), et, quand le catalogue ne donne pas de fenêtre de contexte,
sa ligne dans `LITELLM_WINDOW_UNPUBLISHED` de `check_compose_template.py`, à remplacer par la fenêtre que donne la
page du fournisseur. Une entrée de texte de Groq ou de Cloudflare n'est pas écrite : `check_compose_template.py` exige
d'elle une longueur de réponse, qui est un choix et qu'aucun catalogue ne donne ; elle reste une ligne du rapport. Un
modèle de l'API Live est écrit avec le `mode` d'une session (`realtime`) dans le groupe des modèles de texte, comme les
entrées Live du fichier, et s'appelle par son nom. Les embeddings et les types sans routeur n'ont aucune cascade. Un modèle dont le routeur ne route pas vers
son fournisseur (la voix chez Groq, par exemple, `Auto-TTS` n'étant servi que par une clé Gemini) reste
une ligne du rapport, son entrée s'écrivant à la main avec la table `head`. Le corps donne ses chiffres
et sa place suggérée dans chaque routeur (voir le classement ci-dessous), une suggestion calculée sur un
classement lui-même en révision, et un modèle que le classement ne mesure pas n'est pas placé par un chiffre : il reste en
queue de la cascade où l'entrée l'a mis, jamais écarté pour cela. Pour **trancher** un modèle, on réagit à son commentaire, sans éditer la branche
(voir [Trancher un modèle par une réaction](#trancher-un-modèle-par-une-réaction)) ; pour **placer** un
modèle gardé ailleurs qu'en queue, on déplace son nom, dans un commit sur la branche, à la place voulue des
cascades, la queue n'étant que la place sûre.
Un modèle fusionné ou écarté ne revient plus ; fermer sans fusionner ne décide rien, la pull request
revient le lendemain. Un commit d'une personne fige la branche : tant que sa pull request est ouverte,
le workflow n'y touche plus, sans échouer ; une fois qu'elle est fermée sans être fusionnée, l'exécution
échoue jusqu'à ce que la branche soit supprimée. Une case cochée dans le corps reste cochée tant que sa
ligne ne change pas, et une exécution qui ne change que les dates des commentaires ne pousse rien (aucun
contrôle ne repart) : chaque entrée garde le jour où elle a été proposée, les lignes écrites à côté ne portant
aucune date. Chacune se ferme, avec un
commentaire, quand plus rien n'est à proposer, sauf si une source dont elle dépend (un catalogue, ou le
classement pour celle des modèles prêts) n'a pas pu être lue, ou si un de ses modèles a été écarté parce que le
fichier ne se relisait pas avec lui. Un tel modèle est écarté seul, sa raison dans le résumé, et les autres sont
proposés sans lui ; ce n'est que si aucun n'est refusé seul que tous le sont. Un modèle est déjà une entrée quand
une entrée du même fournisseur le porte : les fournisseurs atteints par le même préfixe compatible OpenAI
(OVHcloud et AxForge, par exemple) partagent leurs identifiants et ne diffèrent que par leur adresse. Le job qui écrit ne reçoit, par modèle,
qu'un fournisseur, un identifiant, un nom et, hors chat, un usage, ou, pour un modèle de texte, la fiche que son
catalogue donne, qu'il valide, et construit lui-même le fichier et les lignes écrites à côté ; il ne pousse que si c'est le texte que le script a construit et relu
(`check_drift_publish_guard.py` tient les deux au même résultat).

## Trancher un modèle par une réaction

Sur la pull request des ajouts à vérifier, le workflow poste **un commentaire par modèle**, repéré par une première ligne cachée qui porte l'identifiant du modèle. 👍 sur ce commentaire **garde** le modèle, 👎 l'**écarte**. Il n'y a rien d'autre à faire, aucune session à ouvrir ni aucune branche à éditer : l'exécution suivante lit les réactions et écrit le choix.

| Réaction de tigerblue77 | Ce que l'exécution écrit | Où |
| --- | --- | --- |
| 👍 | L'entrée, définitive et active, à la place où le workflow écrit un modèle prêt, sous le commentaire `# Verified by tigerblue77 on <jour>: <fournisseur>/<id>.` à la place du commentaire provisoire ; pour un modèle spécialisé, sans place dans une cascade, avec ses deux déclarations d'entrée appelée par son nom, qui disent « confirmé par une personne le <jour> » | La pull request des ajouts prêts ; le modèle quitte celle des ajouts à vérifier |
| 👎 | Aucune entrée, mais la ligne `# drift-ignore: <fournisseur>/<id> -- set aside by tigerblue77 on <jour>`, là où l'entrée serait allée | La pull request des ajouts prêts ; le modèle quitte celle des ajouts à vérifier |
| Les deux, ou aucune | Rien : le modèle reste tel quel, et le corps le dit sous « Décisions lues » quand les deux sont là | |

Le choix d'une réaction plutôt que d'une case à cocher tient à l'API : l'API REST de GitHub donne l'auteur d'une réaction (`user.login`), et ne donne pas l'auteur d'une modification du corps d'une pull request (ni la chronologie ni les événements d'une issue n'en portent, et le GraphQL n'est pas disponible depuis une session). Avec une case, il aurait fallu deviner qui l'avait cochée ; avec une réaction, GitHub le dit.

Une réaction, un commentaire : tout ce qui n'est pas le fait de tigerblue77 sur un commentaire du workflow est ignoré.

Les deux lignes nomment la personne qui a tranché, pour que la décision reste traçable une fois le commentaire supprimé : c'est l'une des exceptions de `PERSON_ALLOWED` dans `check_no_inventory_data.py`. Une ligne `drift-ignore` écrite avant qu'elle ne la nomme (`set aside by a person`) se relit toujours, comme une décision de tigerblue77.

- Le commentaire doit être du workflow : son auteur est le bot des Actions, ou le bot de la GitHub App quand `MODEL_DRIFT_APP_SLUG` est donné, et sa première ligne est le marqueur. Le commentaire de quelqu'un d'autre qui porterait le même marqueur n'est pas lu, et ses réactions ne sont même pas demandées.
- La réaction doit être de tigerblue77, de type 👍 ou 👎, et postée **après** la dernière modification du commentaire : une édition du texte par une autre personne, après coup, annule ce qui a été réagi avant.
- Le workflow réécrit son commentaire plutôt que d'en poster un autre, et seulement quand son texte change ; il ne le réécrit pas à chaque exécution, ce qui ferait tomber les réactions.
- Le jour d'une décision est celui de la réaction, lu dans les données de GitHub.
- Ce que la réaction provoque est borné comme n'importe quel ajout : une entrée de la forme de celles du fichier, ou une ligne `drift-ignore`, et aucune autre ligne, sinon, pour un modèle spécialisé gardé, ses deux déclarations d'entrée appelée par son nom. Le job qui écrit ne reçoit la décision que du `gate`, qui n'a ni clé ni code non relu, et refuse tout élément « verified » ou « dropped » que le `gate` n'a pas attesté, du même modèle, du même choix et du même jour. Le job qui lit, qui tient les clés des fournisseurs à côté de bibliothèques qu'aucune personne n'a relues, ne peut donc faire décider personne.
- La décision survit jusqu'à la fusion : le lendemain, le `gate` la relit dans le commit de la branche des ajouts prêts (la note « Verified by » ou la ligne `drift-ignore` qu'il ajoute à `main`), à condition que tous les commits de la branche soient ceux du bot. Le commentaire du modèle, lui, est supprimé quand le modèle n'est plus à vérifier : ce qui a été décidé vit dans le modèle de la branche des ajouts prêts, et un commentaire laissé en place ne ferait que noyer ceux qui attendent encore une réaction.

Un modèle spécialisé se tranche de même : 👍 confirme le type que la veille a lu sur sa fiche ou son identifiant, et le modèle passe dans la pull request des ajouts prêts, appelé par son nom, sans place dans une cascade, avec sa ligne de `LITELLM_CALLED_BY_NAME` et sa ligne de la section des entrées appelées par leur nom de `docs/ROUTING.md` ; ces deux lignes disent qu'une personne l'a confirmé, et quel jour, sans la nommer, et le garde de la fusion automatique les accepte pour cette seule entrée. 👎 l'écarte par sa ligne `drift-ignore`, comme un autre.

Un modèle dont l'entrée, une fois décidée, ne se relirait pas (un fournisseur dont toutes les entrées sont commentées, une route que le fichier ne sert pas) reste à vérifier, et « Décisions lues » en donne la raison.

> [!NOTE]
> Pour changer qui peut trancher, la liste `DECIDERS` est écrite à trois endroits que `check_drift_publish_guard.py` tient égaux : le script de la veille, l'étape du `gate` et le constructeur du job qui écrit.

### Les liens douteux, tranchés de la même façon

Le rapprochement quotidien met à trancher ce qu'il ne peut pas écrire seul, par le même mécanisme et les mêmes règles que les modèles à vérifier (mêmes fonctions du workflow, **la même liste `DECIDERS`**, la même lecture par le `gate`) : **un commentaire par candidat**, repéré par une première ligne cachée `LiteLLM-model-drift-decision: link/<entrée>~<lien>~<nom>`, posté par le workflow sur **l'issue « Rapprochements douteux à trancher »**, réécrit seulement quand son texte change, réagi par tigerblue77 seul, après sa dernière modification.

- **Ce qui est douteux** : deux modèles qui portent le même nom, un nom sans niveau pour une entrée qui en fixe un, ou un nom qui commence comme l'autre (« GLM-5.3-Flash » pour `glm-5.3-flashx`). **Deux versions d'une même lignée ne le sont pas** (« Claude Opus 5 » pour `claude-opus-5-6`, « Muse Glimmer » pour `muse-glimmer-1.5`) : ce sont deux modèles, rien n'est demandé, et l'ancienne version n'empêche pas la bonne d'être liée. Une taille (`24b`), une date (`05-20`, `2512`) ou un numéro de fabrication (`001`) n'est pas une version, et un identifiant sans version reste proposé face à un nom qui en porte une, puisqu'il peut en être l'alias.
- **Pourquoi une issue et pas la pull request des fiches** : celle-ci fusionne seule dans l'heure qui suit l'exécution, alors que la réaction n'est lue qu'à l'exécution suivante, le lendemain ; un vote posé sur elle n'était donc jamais lu, et ses commentaires étaient reposés à chaque nouvelle pull request. L'issue est ouverte par le premier rapprochement douteux, assignée à tigerblue77, écrite avec le jeton du workflow (l'App n'a pas la permission des issues, et le `gate` ne lit que les commentaires du bot des Actions), et se ferme d'elle-même quand il n'en reste aucun.
- **👍** : le lien est écrit comme un lien sûr (sa note dit qui l'a décidé et quand), dans la pull request des fiches de l'exécution suivante.
- **👎** : le contrat de l'entrée reçoit une ligne `not_<lien>_<le nom>: "<nom>"` sous l'en-tête de sa ligne de `models:` (une entrée qui n'a pas de ligne en reçoit une). **C'est cette ligne qui est la trace** : ce candidat n'est plus jamais proposé pour cette entrée, et elle passe par le même garde des liens que les liens, donc la pull request fusionne seule. **L'entrée reste dans la liste et dans ses cascades** : 👎 ne dit que « ce n'est pas ce modèle-là », et le rapprochement continue de chercher son chiffre sous un autre nom. Écarter un modèle lui-même est l'affaire de 👎 sur un modèle à vérifier (ligne `drift-ignore`), jamais d'un lien.
- Le commentaire reste tant que ce que sa réaction a décidé n'est pas sur `main` : la pull request des fiches peut ne pas fusionner avant l'exécution suivante, qui doit relire le vote pour l'écrire encore. Il est supprimé une fois le lien ou le rejet sur `main`, ou quand le candidat n'est plus douteux (entrée supprimée, lien trouvé autrement), mais seulement à une exécution qui a lu chaque source d'un rapprochement : une source non lue laisserait croire qu'un candidat a disparu.

## Les fiches qui diffèrent du catalogue

**Les fiches qui diffèrent du catalogue ont leur pull request, qui se fusionne seule quand elle ne change, dans le modèle de configuration, que la valeur de lignes de fiche.**
Le `model_info` d'une entrée active porte sa fiche (`max_input_tokens`, `max_output_tokens`, `supports_vision`), que
le routeur lit pour ne pas envoyer une requête à un membre où elle ne tient pas. Quand le catalogue du fournisseur
publie le même champ (la table est dans la docstring du script) et dit autre chose, le workflow écrit la valeur du
catalogue dans une pull request de la branche `claude/LiteLLM-model-drift-sheets`, tenue comme celles des ajouts :
prête à relire et jamais en brouillon, assignée à tigerblue77, réécrite à chaque exécution qui trouve encore un écart,
avec le catalogue `docs/CATALOG.md` et les scores `docs/catalog_scores.json` qui suivent son modèle, et l'historique
`docs/catalog_history.json` quand une mesure a changé, et les données de l'échelle `docs/ladder.json` quand un de ses points a bougé, comme dans toute pull request du workflow, et `dependabot-auto-merge.yml` la fusionne, à des conditions que GitHub seul atteste, comme pour les suppressions :
ouverte par le bot Actions ou par l'App du workflow sur cette branche, un seul commit, celui du bot Actions, un seul
fichier lu, le modèle de configuration, avec le catalogue et les scores réécrits à côté, aux conditions des suppressions
(chacun modifié, ni ajouté, ni supprimé, ni renommé, une ligne au moins et au plus 4 000, quelles que soient les lignes
qu'il gagne ou perd, jamais sans le modèle, et aucun autre fichier), et, pour le modèle seul, lues dans le fichier
entier de `main` et dans celui de sa tête, non dans le
seul patch, qui montre trop peu de lignes pour dire de quelle entrée une ligne est : rien d'ajouté, rien de retiré, et
sur chaque ligne changée la même clé (`max_input_tokens`, `max_output_tokens` ou `supports_vision`), la même
indentation, le même espacement et le même commentaire, seule la valeur différant (un entier strictement positif, ou
`true` ou `false` pour `supports_vision`), dans le `model_info` d'une entrée ; au plus `SHEETS_MAX_VALUES` valeurs
(un catalogue qui devient faux d'un coup attend une personne) ; un corps sans section « À relire » ; une branche qui
contient tout `main` ; et chaque contrôle du jeu de règles vert sur son dernier commit, `check_compose_template.py`
refusant la fiche qui contredit une longueur de réponse qu'une entrée fixe. Le texte de la règle sur les lignes est
écrit une fois, dans `.github/scripts/steps/drift_guards.js`, que chargent le travail qui pousse et la fusion :
`check_drift_publish_guard.py` le joue sur ses cas, et `check_auto_merge_gate.py` joue la fusion. Le script ne change que la valeur, sur sa ligne : aucun champ n'est
ajouté, aucun commentaire touché, et il relit chaque réécriture contre le fichier d'origine. Un écart qu'il ne sait pas écrire ainsi (une ligne écrite avec du Jinja, une
entrée dans une boucle ou dans un `else`...) reste dans le résumé, et le corps de la pull request le liste. Ce corps
cite, par valeur, l'entrée, le fournisseur, l'identifiant au catalogue, le champ, la valeur du fichier et celle du
catalogue, le catalogue lu et le jour, et dit ce qu'une personne fait ensuite : rien tant que la pull request se
fusionne seule, sinon lire la valeur sur la page du fournisseur que le fichier cite pour sa fiche, un catalogue n'étant
pas cette page, et corriger par un commit une valeur qu'elle ne confirme pas. Les deux choses qui retiennent la
fusion sont listées sous une section « À relire », comme pour les suppressions : les écarts que le script n'a pas su
réécrire, et les entrées dont `check_compose_template.py` refusera la fiche, parce qu'elles fixent une longueur de
réponse (`max_tokens`) que la nouvelle ne permet plus, longueur qui est un choix et qui s'adapte à la main dans un
commit sur la branche. Un commit d'une personne fait attendre la fusion, le texte demandant un seul commit. La pull request se ferme, avec un
commentaire, quand plus aucun écart ne reste, sauf si le catalogue d'un fournisseur dont une entrée déclare une fiche
n'a pas pu être lu (« rien vu » n'est pas « rien à corriger »), si un écart attend une personne ou si le rapport n'est
pas fiable ; le commit d'une personne la fige comme les autres. Un `read` compromis lui ferait au pire fusionner,
sous ce plafond, des valeurs de fiche fausses, et de faux scores, dont l'ordre des cascades se calcule : ils peuvent
réordonner les membres d'une cascade, têtes comprises, sans jamais en ajouter, en retirer ni en modifier un. Le
mainteneur a accepté ce risque le 2026-12-02 plutôt que de relire chaque reclassement ; un `revert` défait l'un et
l'autre.

## Le classement des nouveaux modèles

**Le classement des nouveaux modèles.** Où placer un nouveau modèle dans une cascade se décide sur des
chiffres que quelqu'un allait chercher à la main : avec le secret `MODEL_DRIFT_ARTIFICIAL_ANALYSIS_API_KEY`,
les pull requests d'ajout (et le résumé du run, pour un nouveau modèle qu'aucune ne porte) donnent pour chaque nouveau
modèle son indice d'intelligence, son indice de code, sa vitesse de sortie et son prix mixte, lus dans l'API
gratuite d'Artificial Analysis (<https://artificialanalysis.ai/>, la source est citée avec le jour de la lecture,
comme ses conditions d'utilisation le demandent), puis
une **place suggérée** par routeur : avant le premier membre de la cascade que le classement note plus bas sur le
chiffre qui compte (intelligence pour `Auto-Pro`, `Auto-Flash` et `Auto-Code-Agent`, code pour `Auto-Code`, vitesse pour
`Auto-Flash-Lite`), sinon après le dernier. Pour `Auto-Flash` et `Auto-Flash-Lite`, dont la cascade est choisie pour sa
rapidité, un modèle plus lent que le plus lent des membres dont la vitesse est connue n'a pas de place
suggérée, et un modèle dont la vitesse est inconnue est dit « pas évalué » ; une vitesse de 0 est lue comme
non mesurée (déduit des réponses observées : l'API ne documente pas ce qu'elle envoie dans ce cas). Ce n'est
qu'une suggestion, que rien n'applique : elle ne juge pas le reste de l'éligibilité (appels d'outils et contexte
pour `Auto-Code-Agent`, gratuité, variante d'effort de raisonnement sur laquelle un rapprochement peut tomber),
ni le regroupement par fournisseur que la cascade garde aussi. Le rapprochement entre l'identifiant du fournisseur et le nom du classement est une
**supposition** -- l'identifiant, puis le nom du fournisseur, doivent s'écrire comme exactement une entrée du
classement, à la casse et à la ponctuation près, au moins quatre caractères -- et chaque ligne est marquée
« à vérifier ». Sans le secret, le résumé dit « non couvert » comme pour n'importe quelle clé, et aucun modèle n'est placé ;
une lecture qui échoue est signalée et ne change ni le statut du run, ni ce qui est supprimé. Les réponses simulées du test
suivent la forme que documente l'API (aucune clé n'était disponible pour en enregistrer une vraie).

**Où chaque modèle est placé, à quel niveau de réflexion et pourquoi** : [`docs/ROUTING.md`](ROUTING.md), écrit à la main sauf l'ordre de ses tableaux, que `generate_cascade_order.py` calcule. Il dit les
règles en mots simples (le niveau de réflexion de chaque entrée, les limites de délai de `Auto-Flash` et de `Auto-Flash-Lite`,
le routeur unique de chaque modèle parmi les trois et le repli de chacun sur celui du dessous, les limites gratuites de Google), puis, par routeur, l'ordre de la cascade avec le niveau fixé de
chaque entrée, et les points ouverts. Seuls l'ordre des membres et les niveaux fixés y sont tenus au gabarit, par
`check_routing_document.py`, qui échoue sinon ; les tableaux ne sont pas recopiés ici. Pour une vue d'ensemble de tout ce que sert la passerelle (groupes d'accès, routeurs et leurs membres, fournisseurs avec la couleur de leur logo, modèles avec leurs quotas `rpm`, `tpm` et `rpd`, et leurs scores d'Artificial Analysis et d'Epoch AI), voir `docs/CATALOG.md`, généré à partir du gabarit, des contrats et de `docs/catalog_scores.json`. Les limites gratuites de chaque fournisseur ne sont pas recopiées : le catalogue renvoie au tableau ci-dessous. Les scores sont lus en ligne, ce que la CI ne peut pas faire : le job de lecture du workflow de dérive les réécrit dans `docs/catalog_scores.json` (des nombres, pour des entrées du gabarit, avec le jour de lecture de chaque source, qu'il garde du fichier précédent quand une source n'a pas pu être lue) à chaque pull request qu'il ouvre. Le catalogue n'est jamais en retard : toute modification du gabarit embarque le catalogue régénéré dans le même commit, celles du workflow de dérive comprises (son job `read` le génère à partir du gabarit qu'il édite ou qu'il propose, son job `publish` commite le gabarit, le catalogue et les scores ensemble), et `generate_catalog.py --check`, contrôle requis, prouve que les scores ont la forme attendue et que le catalogue est bien ce que produisent le gabarit, les contrats et les scores. C'est ce contrôle qui permet à la porte d'auto-fusion de laisser la pull request de suppression réécrire ces deux fichiers sans en lire les lignes. Sous chaque tableau du catalogue, des courbes montrent comment ses mesures ont bougé depuis le premier jour de l'historique ; elles se lisent dans `docs/catalog_history.json`, un point par jour où une mesure a changé, que la même commande écrit (le point du jour réécrit, ou un jour ajouté) et que le dépôt garde pour toujours, puisque aucune source ne peut redire un jour passé. Il a été rempli une fois à partir du passé du dépôt, le dernier commit de chaque jour sur `main`, et commence là.

## Les contrats par routeur

<details>
<summary>Le détail des contrats par routeur : seuils, échelles, estimations</summary>

**Les contrats par routeur.** `.github/LiteLLM_router_contracts.yaml` dit ce que chaque routeur exige : un seuil,
écrit comme une ancre (« au moins aussi bon que tel modèle », dont le chiffre est lu à chaque exécution et jamais copié
dans le fichier), sur l'une de deux échelles, ou aucun seuil. Sur l'indice d'intelligence (plus il est grand,
meilleur c'est), l'ancre nomme soit une entrée du modèle de configuration, lue dans le classement d'Artificial Analysis,
soit un modèle de l'indice de capacités d'Epoch AI. Sur l'échelle de code (plus la position est petite, meilleur c'est),
qui est celle de `Auto-Code` et de `Auto-Code-Agent`, l'ancre nomme les versions de modèle des benchmarks d'Epoch AI qui
représentent un modèle (`code_epoch`). Un seuil sur l'indice peut porter une `margin`, en points d'indice (0 si elle
est omise) : un membre est conforme tant que son chiffre n'est pas plus de la marge sous le seuil, et le rapport dit
la marge partout où il dit le seuil. Le fichier dit aussi la limite de délai de `Auto-Flash` (30 s) et de
`Auto-Flash-Lite` (15 s) (`time_limit`, avec le routeur du dessus où va un membre plus lent), la façon d'ordonner les
membres, les membres exemptés du
seuil à dessein (le « dernier recours »), et, pour chaque entrée du modèle de configuration, l'enregistrement
d'Artificial Analysis qui la décrit au niveau de raisonnement où elle est appelée, avec la page du fournisseur qui donne
ce niveau, ou « unknown ». **Le délai n'écarte aucun modèle** : le but est d'utiliser au maximum les modèles gratuits,
et une limite de délai dit seulement où un modèle a sa place. `Auto-Flash-Lite`, `Auto-Flash` et `Auto-Pro` forment une
échelle : chacun nomme dans sa cascade celui du dessous, après ses membres et avant son dernier recours, et un modèle
(même identifiant et même adresse chez un fournisseur) n'est écrit que dans un des trois, le plus haut dont il respecte
le seuil et la limite, à un seul niveau ; celui qui n'en respecte aucun va dans le premier en montant dont il respecte la
limite. Dans un routeur, la meilleure qualité vient d'abord, le délai départage deux membres dont la qualité diffère de
moins de la marge du routeur (`tie_margin_points`), et un membre sans délai mesuré passe après ceux qui en ont un.
L'unité de routage est « modèle + niveau » : le niveau rapporté d'un modèle est le plus haut de ceux qui ont leur place
dans son routeur. `Auto-Code-Agent` dérive de `Auto-Code` (même
classement, sa cascade est celle de `Auto-Code` sans les membres qui ne prennent pas d'outils). `Auto-Code` se classe sur la
**position de code**, lue par l'exécution en ligne dans les données d'Epoch AI (`benchmark_data.zip`,
<https://epoch.ai/benchmarks>, CC BY 4.0, citées dans le résumé avec le jour de la lecture), sans WebDev Arena : la
qualité d'une interface web est du design, pas du code. Dans chacun de cinq benchmarks (DeepSWE, SWE-bench Verified,
CursorBench, Terminal-Bench, ALE-Bench), la position d'un score est (1 + le nombre de modèles du fichier dont le score
est strictement meilleur) / le nombre de modèles du fichier, en pourcentage : plus elle est petite, meilleur est le
modèle, et les variantes d'effort d'un modèle comptent chacune pour un modèle. La position d'un membre dans un benchmark
est celle du meilleur score parmi les versions que son entrée y liste, et sa position de code est la médiane de ses
positions, sur deux benchmarks au moins, sinon il n'en a pas ; elle ne dépend d'aucune cascade. Un membre qui n'a pas de
position de code mais a un indice d'intelligence (celui du classement, ou l'estimation tirée de l'indice de capacités)
reçoit une position **estimée**, par la conversion que déclare le fichier (`code_fallback` : des points indice-position
reliés par des segments, bornés aux deux bouts sans extrapolation), marquée « estimé » partout, jugée contre le seuil
comme les autres et sans délai propre ; un membre qui n'a ni l'un ni l'autre reste où il est, signalé inclassable. Les
membres qui ont une position viennent en premier, la plus petite en tête, le délai départageant deux membres dont les
positions diffèrent de moins de `tie_margin_points` (un membre estimé n'a pas de délai et passe après), et le dernier
recours et les membres sous le seuil restent en queue. Une lecture qui échoue est signalée « non lue » dans la
section : le seuil de `Auto-Code` est alors introuvable et ne juge personne, et l'indice d'intelligence ordonne toute la
cascade ; l'exécution hors ligne ne lit rien. L'**indice de capacités** d'Epoch AI (ECI) est lu dans la même archive (le
membre `epoch_capabilities_index/eci_scores.csv`, mêmes plafonds, même liste de noms permis, même citation) : il couvre
presque tous les modèles qu'Artificial Analysis n'a pas notés, et le fichier dit comment le ramener à l'échelle de
l'indice d'intelligence (des points de calibration reliés par une droite, prolongée au-delà de ses extrémités par la
pente du dernier segment et jamais sous 0). Tout chiffre ainsi obtenu est une **estimation**, marquée « estimé »
partout. Les seuils de `Auto-Pro` et de `Auto-Flash` y sont ancrés : `Auto-Pro` doit être au moins aussi bon que Gemini 3 Pro et
`Auto-Flash` que Gemini 2.5 Flash, avec une marge de 2 points, parce que l'indice ne donne qu'un chiffre par modèle, avec un
intervalle d'environ deux points, si bien qu'un modèle à moins de cette marge du seuil ne s'en distingue pas. `Auto-Code`
et `Auto-Code-Agent` ont pour seuil la position de code de Gemini 2.5 Flash, sans marge, et `Auto-Flash-Lite` n'a aucun
seuil (tout membre qui répond en 15 s est admis, la meilleure qualité d'abord). Un membre pour lequel
le classement n'a pas d'indice au niveau où il est appelé est placé sur l'estimation du modèle que nomme son entrée
(`eci`) ; l'indice du classement l'emporte partout où il existe. Si l'archive ou l'indice n'est pas lu, une ancre
sur l'indice est introuvable, ne juge personne, et le résumé le dit ; un nom que l'indice ne contient plus est listé
comme périmé, sans jamais être un échec. Le mainteneur a
**validé** le fichier le 2026-11-22 (son champ `status`) ; le quota et la disponibilité des fournisseurs y restent
déclarés sans rien imposer. Le résumé de chaque run porte une section « Contrats par routeur » : par routeur, un tableau
des membres (chiffres, niveau appelé, niveau retenu, verdict), l'ordre que le contrat donnerait comparé à l'ordre
actuel, pour `Auto-Code` et `Auto-Code-Agent` la position de chaque membre dans chaque benchmark et sa position de code (« 18 %
», ou « 56 % (estimé) »), l'effet de chaque seuil proposé (un membre sous le seuil passe au dernier recours, il
n'est pas retiré), puis les entrées sans correspondance, celles sans enregistrement, les correspondances dont
l'enregistrement a disparu et celles appelées à un niveau que le classement ne couvre pas. C'est un rapport : il ne
change aucune cascade, aucune entrée, aucune ligne `head`, ne retire aucun membre (un membre sans indice ni position
reste où il est, signalé inclassable, tant qu'aucune estimation ne le couvre), ne change pas le statut du run et ne
bloque pas la pull request de suppression. Seule l'exécution hors ligne, celle de la CI, échoue, et seulement sur la
forme du fichier (un routeur qui n'existe pas, un nombre qui n'en est pas un, une valeur sans raison, une ancre mal
formée ou un seuil sur deux échelles, une conversion de l'indice en position qui ne va pas dans le bon sens, une
ligne ou un fichier mal formé, une clé écrite deux fois). Un nom que le fichier garde et qui n'est plus une entrée du
modèle n'est **pas** un échec : la suppression se fusionne seule quand la CI est verte, et supprimer une
entrée met presque toujours une ligne dans ce cas. L'exécution hors ligne affiche alors une ligne d'avis et sort en 0,
et le résumé liste ces « correspondances sans entrée », qu'une personne retire du fichier.

</details>

## Réglages et secrets à prévoir

> [!IMPORTANT]
> **Une condition, une seule fois**, tant que le workflow écrit avec son propre jeton (pas d'App
> configurée, voir plus bas) : cocher *Allow GitHub Actions to create and approve pull requests*
> dans *Settings → Actions → General → Workflow permissions*
> (<https://github.com/Dragnix-Tigerblue77/AI-Docker-stack-Ansible-deployment/settings/actions>), ou,
> si la case est grisée, le même réglage au niveau de l'organisation. Tant qu'elle ne l'est pas, le
> workflow pousse les branches, écrit son résumé et échoue à l'étape qui ouvre les pull requests, en
> nommant ce réglage et en donnant son lien.

> [!TIP]
> **Facultatif : une App GitHub qui ouvre les pull requests.** Un push et une pull request faits avec le jeton
> du workflow ne lancent aucun workflow : GitHub garde les runs de la pull request jusqu'à ce qu'une
> personne les approuve, ne lance jamais `sign-off`, et n'avertit pas `dependabot-auto-merge.yml` d'un run
> que ce jeton a lancé à la main, qui ne voit alors jamais la pull request. Avec une App, les branches et les
> pull requests (celle des suppressions comme celles des ajouts) sont écrites avec son jeton, restreint à
> *Contents*, *Pull requests* et *Workflows* en lecture et écriture (l'assignation, qui est celle d'une issue, se fait
> avec le jeton du workflow) : GitHub lance lui-même les contrôles, la fusion automatique les voit (et ne
> prend que celle des suppressions), et le workflow n'en relance plus aucun à la main. *Workflows* sert à
> faire avancer une branche sur une `main` qui a changé un fichier de `.github/workflows/` depuis : GitHub le
> refuse à tout jeton qui ne l'a pas, celui du workflow compris. Le job n'écrit que des chemins fixes, jamais
> un workflow.
> Pour l'activer : une App GitHub installée sur ce dépôt avec ces trois permissions de dépôt, la variable
> `MODEL_DRIFT_APP_CLIENT_ID` (l'identifiant client affiché sur la page de l'App, pas son identifiant
> d'App), la variable `MODEL_DRIFT_APP_SLUG` (son nom court, que seule la
> fusion automatique lit) et le secret `MODEL_DRIFT_APP_PRIVATE_KEY`. Sans la première variable, le workflow
> fait ce qu'il faisait avant. La clé privée n'atteint que `publish`, qui n'extrait du dépôt que les scripts
> de ses étapes, au commit même de la définition du workflow, et n'y exécute rien d'autre ; l'issue des
> catalogues illisibles garde le jeton du workflow.

## Les catalogues lus

**Tout fournisseur que le `model_list` route est lu**, un fournisseur à clé compris, et le mode hors ligne du
contrôle échoue sur une entrée active d'un fournisseur qu'aucune lecture ne couvre, en la nommant : un modèle que
l'un d'eux retire ne reste donc jamais inaperçu. Seules les routes virtuelles d'OmniRoute (`openai/auto/...`,
choisies par la machine elle-même et listées par aucun catalogue) et le routeur `Auto`, qui n'appelle que
d'autres routeurs, en sont exemptés.

<details>
<summary>Tableau : Fournisseur · Catalogue lu · Secret · Ce que l'API dit de la gratuité (18 lignes)</summary>

| Fournisseur | Catalogue lu | Secret | Ce que l'API dit de la gratuité |
| --- | --- | --- | --- |
| ![OpenRouter][badge-OpenRouter] | `openrouter.ai/api/v1/models` | aucun | `:free` et un prix de 0 |
| Cerebras | `api.cerebras.ai/public/v1/models` | aucun | rien |
| SambaNova | `api.sambanova.ai/v1/models` | aucun | rien |
| ![Google Gemini][badge-Gemini] | `generativelanguage.googleapis.com/v1beta/models` | `MODEL_DRIFT_GEMINI_API_KEY` | rien |
| ![Groq][badge-Groq] | `api.groq.com/openai/v1/models`, puis la page des limites `console.groq.com/docs/rate-limits` | `MODEL_DRIFT_GROQ_API_KEY` | rien dans l'API ; la page donne le tableau du plan gratuit (`freeRows`, une ligne `[modèle, rpm, rpd, tpm, tpd, ash, asd]`) : un modèle qui y figure est gratuit, avec ses limites. Le HTML de la page porte son contenu dans les morceaux que Next.js envoie au navigateur, et seul le tableau `freeRows` est lu, jamais le texte autour ni le tableau `devRows` du plan Developer |
| ![Mistral][badge-Mistral] | `api.mistral.ai/v1/models` | `MODEL_DRIFT_MISTRAL_API_KEY` | rien |
| ![DeepSeek][badge-DeepSeek] | `api.deepseek.com/models` | `MODEL_DRIFT_DEEPSEEK_API_KEY` | rien |
| ![Cloudflare Workers AI][badge-Cloudflare] | `api.cloudflare.com/client/v4/accounts/<compte>/ai/models/search` | `MODEL_DRIFT_CLOUDFLARE_API_KEY` et `MODEL_DRIFT_CLOUDFLARE_ACCOUNT_ID` | rien |
| ![Kilo Gateway][badge-Kilo] | `ai-gateway.kilo.ai/api/v1/models` | aucun | le drapeau `isFree` |
| ![NVIDIA][badge-NVIDIA] | `integrate.api.nvidia.com/v1/models` | aucun | rien |
| ![OVHcloud AI Endpoints][badge-OVHcloud] | `oai.endpoints.kepler.ai.cloud.ovh.net/v1/models`, puis la page du catalogue `www.ovhcloud.com/en/public-cloud/ai-endpoints/catalog/`, puis une question par modèle de texte à `/v1/chat/completions` | aucun | rien dans l'API, dont le prix est à 0 pour toute unité qui n'est pas le jeton (une heure d'audio, par exemple) ; la page porte, pour chaque modèle, sa catégorie (qui dit son type : décision, transcription, voix, image, vecteurs) et ses prix avec leur unité (`price_unit`), lus dans les données que Next.js envoie au navigateur, en une seule requête pour tout le catalogue. Un modèle à plus de 0 est écrit payant, commenté ; un prix à 0 ne fait jamais un modèle gratuit. Ce que le modèle accepte **sans clé** se lit dans les en-têtes de ses réponses : la veille lui envoie une conversation vide, qu'OVHcloud refuse sans rien générer en énonçant quand même la limite. `x-ratelimit-limit-minute` (ou `-hour`, `-day`) fait un modèle gratuit, quel que soit son prix avec une clé ; `x-ratelimit-limit-year`, un modèle qui ne répond qu'une fois par an : un nouveau n'est pas gratuit, une entrée active est signalée. Une entrée commentée dont la limite redevient utilisable est listée sous « De nouveau gratuits » |
| ![Requesty][badge-Requesty] | `router.eu.requesty.ai/v1/models` | aucun | `input_price` et `output_price` à 0 |
| ![Z AI][badge-Zai] | `api.z.ai/api/paas/v4/models`, puis la page des prix `docs.z.ai/guides/overview/pricing.md` | `MODEL_DRIFT_ZAI_API_KEY` | rien dans l'API ; la page dit « Free » en entrée et en sortie pour un modèle gratuit, et ce modèle est alors gratuit |
| ![Cent AI][badge-Cent_AI] | `api.cent-ai.dev/v1/models` | `MODEL_DRIFT_CENT_AI_API_KEY` | rien |
| ![Aion Labs][badge-Aion_Labs] | `api.aionlabs.ai/v1/models` | aucun | rien : l'allocation gratuite est celle du compte, et le catalogue donne un prix à chaque modèle |
| ![Vercel AI Gateway][badge-Vercel_AI_Gateway] | `ai-gateway.vercel.sh/v1/models`, puis la page des modèles `vercel.com/ai-gateway/models?freeTier=true` | aucun | `availableToFreeTier` sur la page, jamais dans l'API : le HTML de la page porte le catalogue dans le tableau `models` des morceaux que Next.js envoie au navigateur, un objet par modèle (`copyString`, `type`, `availableToFreeTier`), et seuls les objets de ce tableau comptent. Un modèle de type `video` est payant quoi que la page en dise (la génération de vidéo exige au moins 10 $ de crédits achetés, ce qui met fin au crédit mensuel gratuit) : il s'écrit commenté et payant, jamais comme « LiteLLM ne sait pas l'appeler » ; un modèle que la page ne marque plus gratuit est signalé, jamais supprimé ; un identifiant que la page porte et que l'API ne liste pas (une seconde écriture d'un modèle que l'API liste sous un autre nom, un outil de recherche) n'est pas proposé ; une page qui n'a plus cette forme est une erreur du fournisseur |
| ![Anthropic][badge-Anthropic] | `api.anthropic.com/v1/models` | `MODEL_DRIFT_ANTHROPIC_API_KEY` | rien : aucun modèle n'est gratuit ; la liste ne nomme que les modèles que l'organisation de la clé peut appeler, avec leur cycle de vie et leur date de retrait |
| ![Voyage AI][badge-Voyage_AI] | `docs.voyageai.com/docs/choose-a-model.md` et `/docs/embeddings.md`, deux pages de documentation en Markdown : Voyage AI ne publie aucune liste de ses modèles | aucun | rien : le quota gratuit est écrit dans des phrases de la page des tarifs, qui se contredit sur quelques modèles |
| ![AxForge][badge-AxForge] | `api.axforge.ai/v1/public/models` | aucun | rien : l'allocation gratuite est celle du compte, et le catalogue ne donne ni prix ni gratuité ; il donne le type de chaque modèle, et un modèle de type `ocr` qui a une fenêtre de contexte est celui qu'AxForge sert en chat et non sur `/v1/ocr`, proposé comme modèle spécialisé à vérifier |
| ![Synap][badge-Synap] | `synap402.com/v1/models` | aucun | le seul modèle que nomme `synap402.com/api/account/free-tier`, l'adresse que la page de l'offre gratuite lit pour afficher ses limites ; le catalogue tarife chaque modèle au jeton et n'en marque aucun gratuit, donc tout autre modèle est lu payant et proposé écrit en commentaire |
| ![BazaarLink][badge-BazaarLink] | `api.bazaarlink.ai/v1/models` | aucun | un identifiant `:free` et un prix de 0 en entrée comme en sortie, comme pour OpenRouter ; le routeur de la passerelle elle-même (`auto:free`, `owned_by` `bazaarlink`), qui choisit un modèle gratuit à chaque requête, est un membre de la liste et n'est jamais proposé ; les identifiants sans le suffixe que la liste donne aussi (des alias de ces modèles, ou des modèles payants) ne sont pas lus gratuits |
| ![MegaNova][badge-MegaNova] | `api.meganova.ai/v1/models` | aucun | l'étiquette `free` dans `tags` et un prix de 0 en entrée comme en sortie ; un modèle étiqueté `best_role_play` est écrit d'emblée dans la pull request des ajouts prêts, dans le groupe `Fiction` avec une place en queue de `Auto-Fiction` plutôt qu'appelé par son nom, sans attendre une réaction : son type est l'étiquette de son catalogue, que ce routeur tient, et non une lecture de sa fiche ; les autres selon leur type |
| ![Typhoon][badge-Typhoon] | `api.opentyphoon.ai/v1/models` | aucun | tout identifiant listé : sa FAQ dit toute l'API gratuite et son catalogue ne donne que des identifiants, sans prix ni genre ; le genre se lit dans l'identifiant, un `ocr` est un lecteur de page servi en conversation et un `asr` une transcription, tout autre est un modèle réglé pour le thaï, et chacun est proposé comme spécialisé, appelé par son nom |
| ![Moondream][badge-Moondream] | `api.moondream.ai/v1/models` | aucun | tout modèle listé : le plan gratuit est un crédit mensuel dépensé aux prix du catalogue, aucun modèle n'y est à 0 ni marqué gratuit ; l'identifiant du catalogue porte le préfixe `moondream/` que la route ne prend pas, et la veille l'ôte ; chaque modèle est proposé comme spécialisé (vision : détection, pointage, OCR), appelé par son nom |
| ![SEA-LION][badge-SEA_LION] | `api.sea-lion.ai/v1/models` | `MODEL_DRIFT_SEA_LION_API_KEY` | tout modèle listé : la FAQ dit l'API gratuite un palier d'essai et le catalogue, que seule une clé lit, ne donne aucun prix ; le genre se lit dans l'identifiant, `embed` est un modèle de vecteurs, `guard` un classifieur de sécurité et tout autre un modèle réglé pour les langues d'Asie du Sud-Est, proposé comme spécialisé et appelé par son nom ; la réponse est lue comme la liste de style OpenAI du guide, qu'aucune exécution n'a encore lue |
| ![Inpherio][badge-Inpherio] | `inpherio.co.uk/api/public/marketplace` | aucun | tout modèle portant un `free_tier` : la liste est un tableau et non un objet `data`, et ne tient que les modèles servis à cet instant, d'où l'absence d'un modèle qui n'est jamais une disparition (sa disparition est un avis, jamais une suppression) ; le genre se lit dans le `type` (`embedding`, `stt`, `decision`) et les étiquettes (`safety` : un classifieur de sécurité, `router` : un modèle qui ne rend que des appels d'outils), et la fiche donne le contexte utilisable et la réponse la plus longue d'un appel |

</details>

Dans une ligne `drift-ignore`, le fournisseur s'écrit `openrouter`, `cerebras`, `sambanova`, `gemini`, `groq`, `mistral`, `deepseek`, `cloudflare`, `kilo`, `nvidia`, `ovhcloud`, `requesty`, `zai`, `centai`, `aionlabs`, `vercel`, `anthropic` ou `voyageai` ou `axforge` ou `synap` ou `bazaarlink` ou `meganova` ou `typhoon` ou `moondream` ou `sealion` ou `inpherio`, et l'identifiant est celui du catalogue, pas celui du `model:` de l'entrée (`nvidia/<id>` pour une entrée `nvidia_nim/<id>`).

Pour couvrir ceux qui demandent un secret, créer dans *Settings → Secrets and variables → Actions* ceux du tableau, dont
**deux** pour Cloudflare Workers AI : `MODEL_DRIFT_CLOUDFLARE_API_KEY`, un jeton d'API du compte dont la seule
permission est *Account → Workers AI → Read*, et `MODEL_DRIFT_CLOUDFLARE_ACCOUNT_ID`, l'identifiant du compte
(32 caractères hexadécimaux), que l'adresse du catalogue contient et que le contrôle remplace par `***` partout
où un message pourrait l'afficher, comme une clé. Chacun est facultatif, de préférence une clé dédiée, révocable
sans toucher à celles de LiteLLM, et les deux de Cloudflare vont ensemble : l'un sans l'autre, le résumé dit
lequel manque. Le contrôle n'appelle aucun modèle, à une exception près (Z AI, ci-dessous) : une requête de liste par
fournisseur et par exécution, aucun jeton dépensé, et les clés ne voyagent que dans des en-têtes. Sans l'un d'eux, le résumé dit à chaque exécution que son
fournisseur est « non couvert », et ce n'est pas une lecture ratée : aucune issue, aucune reprise. Les entrées
d'OmniRoute sont listées dans le résumé comme « d'aucun catalogue lu ici ».

## Z AI, Cent AI et Cloudflare : ce que leurs catalogues disent mal

![Z AI][badge-Zai] ![Cent AI][badge-Cent_AI] ![Cloudflare Workers AI][badge-Cloudflare]

<details>
<summary>Z AI, Cent AI, Cloudflare : le détail</summary>

Les catalogues de Z AI et de Cent AI répondent `401` sans clé, et aucune session de ce dépôt n'en détient une : seul
le run de la veille, qui tient les clés, les lit, pour la première fois le 2026-11-24. Le contrôle les lit comme la liste au format OpenAI que l'on attend d'elles
(`{"data": [{"id": ...}]}`) ; une réponse d'une autre forme est l'erreur de ce fournisseur, jamais un retrait. Le catalogue de
Cent AI liste aussi le modèle « événement » du jour, tiré chaque jour, sous l'identifiant du modèle tiré suivi de `:free`
(<https://cent-ai.dev/event>, lue le 2026-12-02) : le contrôle ne le lit pas, car un identifiant qui change chaque jour ne
se route pas, et une entrée écrite pour lui serait supprimée le lendemain.

> [!NOTE]
> **Le catalogue de Z AI omet ses modèles gratuits « Flash »** (GLM-4.7-Flash, GLM-4.5-Flash et GLM-4.6V-Flash n'y figurent pas, alors
> que Z AI les sert : un appel à GLM-4.7-Flash a reçu, le 2026-11-24, un `429` de code `1305`, une surcharge, et non l'erreur d'un modèle
> inconnu). Pour ce fournisseur, une entrée absente du catalogue ne prouve donc pas un retrait, et Z AI n'a pas de route qui réponde pour
> un seul modèle : pour chaque entrée **active** que la liste omet, le contrôle regarde d'abord la page des tarifs de Z AI (plus bas), qui
> liste ses modèles gratuits en Markdown et ne coûte aucune requête du quota : un modèle qu'elle nomme est servi, sans aucun appel. Un jour
> normal, tous les modèles routés y sont, et le contrôle n'appelle donc rien. Seul un modèle que ni la liste ni cette page ne nomment (ou
> une page illisible ce jour-là) est interrogé par la requête la moins chère qui prouve qu'un modèle existe, une complétion de chat de
> `max_tokens: 1` avec la clé `MODEL_DRIFT_ZAI_API_KEY`, gratuite pour les modèles routés. La page des codes d'erreur de Z AI (<https://docs.z.ai/api-reference/api-code>, lue le 2026-11-24)
> décide de la réponse : `200` et tout `429` (limites, solde, forfait : jamais un modèle inconnu) disent que le modèle est servi, et le
> résumé le liste à part, dans « Absents de la liste, mais toujours servis », sans que l'exécution sorte en échec ; `400` avec le code `1211`
> (« Unknown Model ») est le seul code que cette page donne pour un modèle qui n'existe pas, et fait de l'entrée un retrait, supprimé
> comme les autres sous `--apply` ; toute autre réponse (`401`, `5xx`, délai dépassé, code inconnu, corps inattendu) ne tranche rien, et
> l'entrée reste une alerte (« NOTICE ») qui dit ce que Z AI a répondu. Une entrée **commentée** n'est jamais interrogée (c'est une entrée
> non routée, souvent pour son prix, et un appel pourrait coûter) : son absence reste une alerte, sans suppression. Les fournisseurs dans
> ce cas sont déclarés dans `INCOMPLETE_CATALOGUES`, en tête de `.github/scripts/check_LiteLLM_model_drift.py`, chacun avec sa raison ;
> aucun autre n'est connu pour omettre des modèles qu'il sert.

Les nouveaux modèles gratuits de Z AI sont masqués par la même omission. Le contrôle lit donc la page des tarifs, que la
documentation de Z AI sert en Markdown (<https://docs.z.ai/guides/overview/pricing.md>, lue le 2026-11-24) : un modèle dont les colonnes
« Input » et « Output » valent `Free` est proposé comme nouveau, à examiner, avec la mention « listed free on its pricing page ». Ce
n'est pas une gratuité lue dans l'API : la page nomme les modèles par leur nom d'affichage (l'identifiant est ce nom en minuscules), et sa
mise en page peut changer. Une page sans tableau de prix lisible est l'erreur de ce fournisseur, jamais un retrait ; la clé n'est pas
envoyée à cette page, qui est publique.
Seule la pull request des modèles prêts écrit au-dessus d'une entrée « listed free by » suivi de la page : le commentaire
d'une entrée de la pull request à vérifier dit que sa gratuité n'est pas vérifiée, car un modèle que la page ne liste pas
gratuit n'y est justement que pour cela.

Le type d'un modèle se lit dans l'identifiant quand la page ou l'API du fournisseur le contredit ou n'en dit rien :
`decision` (le `gemini-decision-1` de Gemini, que ses méthodes de génération ne classent pas) donne un modèle de décision, et
`music` ou `sound-effect` un modèle de musique ou d'effets sonores, que Vercel type « speech » alors qu'il le sert sur
`POST /v4/ai/speech-model`, route que LiteLLM n'appelle pas : l'identifiant décide avant le type de la page. `Auto-Decision`
accepte, en plus de Cloudflare, les modèles de décision de Gemini, d'OpenRouter et de Vercel, que LiteLLM appelle
(`get_provider_decisions_config`) ; ils en sont membres sans en être la clé, le routeur existant par la ligne `head` du modèle de
configuration, que le premier membre de chaque fournisseur complète d'un terme `'<entrée>' if has.<Clé> else` avant le `false` final
(l'écriture est celle de `head_extension`, que le travail qui écrit reproduit à l'identique), de sorte que le routeur existe aussi
quand seule la clé de ce fournisseur est donnée. Tous les membres de la cascade, ceux de Cloudflare compris, sont écrits sous la
condition de leur clé, puisque le routeur n'existe plus par la seule clé de Cloudflare. Un modèle d'images de Vercel
s'écrit `openai/<id>` avec la base `https://ai-gateway.vercel.sh/v1` (`OPENAI_IMAGE_ROUTES`), LiteLLM n'ayant aucune configuration
d'images sous le préfixe `vercel_ai_gateway` ; un modèle d'images d'un fournisseur dont la sonde refuse le préfixe, et qui n'a
pas de telle route, est écrit commenté, « LiteLLM cannot call it ».

La réponse du catalogue de Cloudflare n'est pas documentée par son API, qui type chaque modèle « unknown » : le
contrôle lit la forme que lisent la documentation de ses modèles et son outil en ligne de commande, et aucune
exécution n'a lu la réponse réelle. Un modèle est retiré quand il a quitté la liste, demandée avec les modèles
dépréciés que l'API garde trois mois après leur date ; une date de dépréciation annoncée (propriété
`planned_deprecation_date`) ou un indicateur `deprecated` est une alerte, comme chez les autres fournisseurs. La
gratuité d'un modèle Cloudflare ne se lit nulle part : la page des tarifs la dit en prose, par la note qui nomme les
modèles qui exigent un moyen de facturation payant, et le contrôle n'en invente pas la lecture. Un nouveau modèle est
donc seulement proposé à vérifier, jamais prêt. Un secret de plus, `MODEL_DRIFT_ARTIFICIAL_ANALYSIS_API_KEY`, n'est
celui d'aucun fournisseur : c'est la clé gratuite d'Artificial Analysis (cent requêtes par jour, une par page de
chacune de ses sources), qui alimente le classement ci-dessus, et il est tenu par `read` comme les autres, jamais par
`publish`. Une journée compte trois tentatives et chaque run que relance la reconstruction d'une pull request, ce qui
épuisait ces cent requêtes : le premier run du jour (UTC) qui lit une source en entier garde ses réponses dans un
artefact de son job `read`, la porte des runs suivants du même jour le trouve, et leur job `read` relit ces réponses,
vérifiées comme une réponse, au lieu de redemander. Une source qui n'a pas pu être lue n'est pas gardée : le run
suivant la redemande.

</details>

## Les trois travaux et le jeton qui écrit

Le workflow tient les clés des fournisseurs et un jeton qui écrit, et aucun travail ne doit tenir
ce jeton à côté de code que personne n'a relu (une mise à jour de PyYAML ou de Jinja2, que Dependabot
fusionne seule, en est). Il se fait donc en **trois travaux** : `gate`, qui décide si la tentative tourne, lit les réactions d'une personne (voir plus haut) et ne tient ni clé ni jeton qui écrit, puis `read` (les clés, un
jeton en lecture seule, le script) et `publish` (le jeton qui écrit, aucune clé de fournisseur, aucun
script du dépôt), reliés par un artefact. Un quatrième, `routes`, installe LiteLLM sans clé ni jeton qui écrit et ne rend qu'un petit fichier que `read` prend pour une donnée (voir « La route d'un modèle hors chat »). Le découpage borne le jeton qui écrit : un `read` compromis peut au pire lui faire ouvrir une
pull request qui supprime des lignes du fichier, et cette pull request peut se fusionner seule (voir
plus haut), à des conditions qui bornent les lignes retirées (dix entrées et deux cents lignes au plus,
et rien d'autre que des entrées de modèle, leurs places de cascade, des commentaires et des lignes vides),
dans un commit que git garde et qu'un `revert` défait -- jamais une ligne ajoutée. Il peut aussi lui faire
ouvrir, pour les fiches, une pull request qui se fusionne seule sous un plafond de valeurs et ne change, dans le
modèle, que la valeur de lignes de fiche existantes (le catalogue et les scores réécrits à côté, comme pour les
suppressions), ou les deux pull requests d'ajout, avec des entrées d'une forme fixe,
calquées sur celles du fichier (une clé et une adresse qu'il a déjà, un identifiant et un nom d'une orthographe
étroite, des valeurs de fiche qui sont des nombres ou un drapeau) et des lignes d'une forme fixe qui les nomment ;
celle des modèles à vérifier, une personne seule la fusionne, celle des modèles prêts se fusionne seule sous les conditions de l'encadré des ajouts. La pull request des suppressions peut aussi retirer de `docs/ROUTING.md`, des
contrats et de `check_compose_template.py` les lignes propres aux entrées supprimées, et rien d'autre. Il ne garde pas les clés de PyYAML et de Jinja2, avec qui elles
partagent `read` : c'est pourquoi elles doivent être dédiées et révocables, comme dit plus haut. L'en-tête du workflow développe le pourquoi. Il ne
s'exécute que sur `main`, jamais sur une pull request : cela protège d'un lancement fait par erreur
depuis une autre branche, pas d'une personne qui peut pousser sur le dépôt, `main` n'y étant pas
plus protégée qu'une autre branche.

<!-- Les pastilles des fournisseurs : même couleur que PROVIDER_COLOURS dans .github/scripts/generate_catalog.py, que `--check` vérifie. -->
[badge-Aion_Labs]: https://img.shields.io/badge/Aion%20Labs-061929
[badge-Anthropic]: https://img.shields.io/badge/Anthropic-D97757
[badge-AxForge]: https://img.shields.io/badge/AxForge-808080
[badge-BazaarLink]: https://img.shields.io/badge/BazaarLink-000000
[badge-MegaNova]: https://img.shields.io/badge/MegaNova-4D5EF6
[badge-Typhoon]: https://img.shields.io/badge/Typhoon-726BDF
[badge-Moondream]: https://img.shields.io/badge/Moondream-000000
[badge-SEA_LION]: https://img.shields.io/badge/SEA--LION-00004A
[badge-Inpherio]: https://img.shields.io/badge/Inpherio-FFC24B
[badge-Cent_AI]: https://img.shields.io/badge/Cent%20AI-FBBF24
[badge-Cloudflare]: https://img.shields.io/badge/Cloudflare%20Workers%20AI-F48220
[badge-DeepSeek]: https://img.shields.io/badge/DeepSeek-4D6BFE
[badge-Gemini]: https://img.shields.io/badge/Google%20Gemini-3186FF
[badge-Groq]: https://img.shields.io/badge/Groq-F43E01
[badge-Kilo]: https://img.shields.io/badge/Kilo%20Gateway-FFDD00
[badge-Mistral]: https://img.shields.io/badge/Mistral-FA500F
[badge-NVIDIA]: https://img.shields.io/badge/NVIDIA-76B900
[badge-OVHcloud]: https://img.shields.io/badge/OVHcloud%20AI%20Endpoints-000E9C
[badge-OpenRouter]: https://img.shields.io/badge/OpenRouter-7624F4
[badge-Requesty]: https://img.shields.io/badge/Requesty-1677FF
[badge-Synap]: https://img.shields.io/badge/Synap-050608
[badge-Vercel_AI_Gateway]: https://img.shields.io/badge/Vercel%20AI%20Gateway-000000
[badge-Voyage_AI]: https://img.shields.io/badge/Voyage%20AI-012E33
[badge-Zai]: https://img.shields.io/badge/Z%20AI-808080

## La route d'un modèle hors chat

Pour un nouveau modèle qui n'est pas du chat, l'exécution n'a plus à deviner si LiteLLM sait l'appeler chez son
fournisseur : elle le lui demande, **sans IA**. Un travail à part du workflow, `routes`, installe la dernière
version de LiteLLM publiée sur PyPI (celle que la passerelle tire, son image n'ayant pas d'étiquette), dans un
environnement virtuel, et lance `.github/scripts/LiteLLM_dispatch_probe.py` : la sonde appelle la fonction
publique de LiteLLM de chaque type de modèle avec un modèle du préfixe du fournisseur, toutes les connexions
refusées, et lit comment son aiguillage répond. La sonde reçoit, avec une valeur inventée, les variables sans secret
que la passerelle reçoit et qu'un gestionnaire de LiteLLM lit avant d'envoyer quoi que ce soit : l'identifiant de
compte Cloudflare, sans lequel la génération d'images de Cloudflare s'arrête avant la connexion et la réponse reste
« inconnue ». Ses propres cas vérifient que chacune est bien donnée au service de la passerelle dans le modèle Compose.
Ce travail **ne tient aucun secret** et n'a qu'un jeton en lecture ; il remet ses réponses dans un petit fichier JSON,
un artefact.

Le travail de lecture, qui tient les clés, **n'installe ni n'exécute jamais LiteLLM** : il télécharge ce fichier et le
prend pour une donnée venue d'un travail qui a exécuté un paquet que personne n'a relu (une version piégée de LiteLLM
a déjà existé, avec un fichier `.pth` qui s'exécute au démarrage de l'interpréteur, avant tout code de la sonde, sous le
même utilisateur : un sous-processus à l'environnement vidé ne protège de rien, un travail à part si). Le script
valide le fichier en entier et l'ignore en entier sinon : une taille bornée, une version de la forme de celles de
LiteLLM, seulement les couples (type, préfixe) qu'il a demandés, l'un de trois verdicts, et les cas témoins tels
qu'ils doivent être. Un fichier absent ou invalide laisse la route à vérifier.

| Type de modèle | Fonction de LiteLLM interrogée |
| --- | --- |
| Reclassement (`rerank`) | `litellm.rerank` |
| Embeddings | `litellm.embedding` |
| Transcription | `litellm.transcription` |
| Voix (`speech`) | `litellm.speech` |
| Image | `litellm.image_generation` |
| OCR | `litellm.ocr` |
| Décision (`decision`) | `litellm.decisions` |
| Extraction (`extraction`) | `litellm.extraction` |
| Session en direct (`realtime`) | `litellm._arealtime` |
| Vidéo (`video`) | `litellm.video_generation` |

Trois réponses, et une seule fait avancer un modèle :

| Réponse | Ce que LiteLLM a fait | Ce que devient le modèle |
| --- | --- | --- |
| **Pris en charge** | le traitement propre au fournisseur est atteint (il échoue sur la connexion fermée) | « route » n'est plus manquante : le modèle est **prêt** si sa gratuité est connue, et le corps de la pull request dit la fonction et la version lues |
| **Refusé** | LiteLLM écarte le fournisseur avant tout traitement (« Unsupported provider », « does not support audio transcription », « Unmapped LLM provider for this endpoint »...) | le modèle est **écrit commenté**, « not routed », dans la pull request des modèles prêts, après la dernière entrée de son fournisseur et dans aucune cascade, sa raison nommant la fonction, le préfixe et le jour de la lecture (pas la version, qui est dans le rapport) : rien à vérifier, et il n'est pas reproposé à chaque exécution |
| **Inconnue** | LiteLLM passe par son client générique compatible OpenAI, dont l'échec ne dit rien du fournisseur, ou la recherche n'a pas pu tourner | la route reste **à vérifier**, comme avant, sauf quand l'exécution sait où ce client l'envoie (ci-dessous) |

Le client générique n'est ni un oui ni un non : un fournisseur qui expose le point d'accès est appelé par lui, et
un qui ne l'expose pas aussi, donc conclure « refusé » écarterait des modèles qui s'appellent. La modération n'a pas de
recherche (tous les fournisseurs y passent par le client générique) : sa route reste à vérifier.

La décision, l'extraction, la vidéo et la session en direct ne se lisent pas en appelant une fonction, car LiteLLM n'y
route pas par le préfixe du modèle. La décision se lit dans sa table : `ProviderConfigManager.get_provider_decisions_config` rend une
configuration pour les fournisseurs qui la servent et rien pour les autres (refusé), le préfixe d'un fournisseur que LiteLLM
ne connaît pas étant refusé aussi. L'extraction se lit de même dans `get_provider_extraction_config`, que `litellm.extraction`
interroge avant tout appel, et la vidéo dans `get_provider_video_config`, que `litellm.video_generation` interroge de
même. Pour la vidéo, le préfixe `openai`, celui de tous les fournisseurs appelés par une adresse compatible OpenAI, répond
« inconnue » : la configuration vidéo d'OpenAI enverrait la requête au `/videos` de cette adresse, que seule la page du
fournisseur dit servir. La session en direct se lit dans deux endroits, la table `get_provider_realtime_config` puis les branches
explicites de `litellm/realtime_api/main.py` (`_arealtime`), dont la sonde lit le source par son arbre syntaxique sans
l'exécuter : un fournisseur que ni l'un ni l'autre ne nomme est refusé, et tout source qui n'a plus la forme attendue répond
« inconnue », jamais « refusé ». Rien n'est écrit en dur dans le script : si LiteLLM ajoute une route, la lecture suivante la
voit.

Des cas témoins (le reclassement de Cohere est pris en charge, celui d'OpenRouter est refusé ; la décision d'OpenRouter est
prise en charge, celle de Groq est refusée ; l'extraction de Cloudflare est prise en charge, celle de Groq est refusée ; la
session en direct de Gemini et d'OpenAI est prise en charge, celle de Groq est refusée) accompagnent chaque sonde : si l'un répond autrement, LiteLLM a changé ses messages ou son source, et **aucune réponse
de l'exécution n'est prise**, le rapport le dit. Il dit aussi pourquoi la recherche n'a rien lu quand l'installation échoue. Un appel qui revient sans lever d'erreur, la prise de courant fermée, n'a atteint aucun traitement : la génération
d'images de LiteLLM renvoie une réponse vide, sans erreur, pour un fournisseur qu'elle ne sait pas servir (Cloudflare,
par exemple), et c'est une réponse **refusée**. Un modèle
déjà servi par le fichier chez le même fournisseur garde sa route connue, sauf si l'entrée qui la sert est écrite sous le
préfixe même que LiteLLM refuse pour ce type : elle répond une erreur à chaque appel et ne prouve rien, si bien que le
refus l'emporte. `UNCALLABLE_PAIRS` reste la table
tenue à la main des paires que LiteLLM ne sait pas appeler : elle ne grossit pas avec la recherche, qui refait sa
réponse à chaque exécution. Elle porte ce que la recherche ne peut pas dire : la modération passe par le client
générique, qui appelle une route `/moderations` que seul le fournisseur peut dire qu'il expose, et celle de Cloudflare
n'existe pas ; ses modèles de garde ne sont donc pas écrits. Le jour où LiteLLM sait appeler la paire, l'exécution la
réactive d'elle-même (voir plus bas), de sorte qu'une raison écrite ne peut pas rester vraie à tort.

### Quand le client générique envoie le modèle à une adresse que le fournisseur n'a pas

Pour certains couples, l'exécution sait où le client générique de LiteLLM enverrait l'appel, et le demande au fournisseur
lui-même : c'est la table `PROVIDER_ROUTES` du script. Le préfixe `vercel_ai_gateway/` envoie la voix à
`https://ai-gateway.vercel.sh/v1/audio/speech` et la transcription à `.../v1/audio/transcriptions`, alors que Vercel AI Gateway
sert ces deux types sur des points d'accès à lui, sous `/v4/ai/` (sa documentation, lue le 2026-12-08). L'exécution poste un
corps JSON vide à l'adresse, **sans clé** :

| Réponse | Ce qu'elle montre | Ce que deviennent les nouveaux modèles du type |
| --- | --- | --- |
| `404` | aucun point d'accès à ce chemin | **écrits commentés**, comme un refus de LiteLLM, avec la raison « `<hôte>` answers 404 to POST `<chemin>`, where LiteLLM sends it (read `<jour>`) » : ils sortent du rapport |
| `400`, `405`, `415`, `422` | un point d'accès qui refuse la requête elle-même | **inchangés** : ils restent où ils étaient, et le rapport dit que la route répond |
| autre chose (`401`, `5xx`, réseau) | rien sur le chemin | **inchangés**, et le rapport dit que la route n'a pas été lue |

L'adresse n'est demandée que lorsqu'elle sert : un nouveau modèle de son type chez ce fournisseur, ou une entrée que le
fichier porte commentée pour cette raison. Le jour où elle répond alors que de telles entrées existent, le rapport dit qu'elles
sont à relire ; elles ne sont pas réactivées d'elles-mêmes, puisque LiteLLM n'en dit toujours ni oui ni non : une personne
essaie l'appel avant de les rendre actives.

Une entrée écrite commentée parce que LiteLLM ne sait pas l'appeler ne montre pas non plus de route : le modèle suivant du
même type chez le même fournisseur est refusé de même, au lieu d'attendre dans le rapport. Sous la limite d'entrées d'une pull
request, les modèles qu'une entrée route passent avant ceux qui s'écrivent commentés, payants ou non appelables : un lot de
ces derniers ne retient jamais un modèle utilisable, il attend l'exécution suivante.

### Les entrées écartées sont relues à chaque exécution

La sonde interroge chaque type pour chaque préfixe à chaque exécution, donc aussi les couples des entrées que le
fichier porte commentées avec la raison « LiteLLM cannot call it ». Si LiteLLM prend désormais le couple en charge,
la pull request des modèles prêts **réactive** l'entrée : ses lignes commentées et leur commentaire disparaissent,
et l'entrée est écrite comme un ajout neuf (même commentaire d'ajout, même mode et même groupe d'accès, et la place en
queue de la cascade de son routeur quand il en a un). Les gardes sont celles d'un ajout : un fournisseur dont l'API dit
la gratuité du modèle et dont le catalogue a été lu à cette exécution, un identifiant et un nom qui correspondent à
l'entrée commentée, et rien de plus que son usage dans l'élément (`reactivate`). Seule l'entrée dont le commentaire
est exactement celui que l'exécution écrit est réactivée ainsi ; de celles commentées à la main, seule une version plus
ancienne dont la remplaçante a disparu peut l'être (section suivante). Une paire encore
refusée, inconnue ou non lue laisse l'entrée telle quelle. Le commentaire n'a donc besoin d'aucune version : il dit
« `<fonction>` refuses the `<préfixe>` prefix (read `<jour>`) », et la version de LiteLLM lue est dans le rapport et
dans le corps de la pull request. Les entrées commentées de cette sorte ne servent jamais de modèle à une entrée neuve.
La gratuité du modèle n'est pas relue à ce moment : elle est celle qu'avait écrite l'ajout, et le retrait d'un modèle
que son fournisseur ne liste plus reste affaire de la pull request des suppressions.

### Une version plus ancienne dont la remplaçante a disparu

Une version plus ancienne d'une gamme reste commentée dans le modèle, sous une raison qui nomme celle qui la remplace
(`replaced by "<model_name>"`). Quand plus aucune entrée ne porte ce nom, active ou commentée, la raison est fausse, et la
pull request des modèles prêts la corrige. L'exécution part du fichier tel qu'il est, et non de ce qu'elle vient de
supprimer : une correction manquée un jour est reprise le lendemain.

Elle compare la version commentée à chaque entrée **active** plus récente de la même gamme, chez le même fournisseur,
d'après le catalogue lu à cette exécution :

| Ce que dit la comparaison | Ce que la pull request écrit |
| --- | --- |
| Une version active donne tout ce que l'ancienne donne : au moins sa fenêtre, les images et les appels d'outils si elle en a, et un prix que l'ancienne ne bat pas de 10 % | le commentaire, en une ligne, nomme la plus récente de ces versions ; l'entrée reste commentée |
| Aucune ne donne tout, et le fournisseur dit l'ancienne gratuite | l'entrée est **réactivée**, écrite comme un ajout prêt : fiche, place de cascade et lignes de `docs/ROUTING.md` |
| Un fait manque : prix, fenêtre ou gratuité non dits, modèle absent du catalogue, catalogue non lu, noms qui ne sont pas de la même gamme | rien ; le résumé et la pull request des modèles à vérifier le disent, avec la raison |

La gamme se lit sur le nom de l'entrée sans son numéro de version, une taille (`70b`) ou un palier (`flash`, `codex`) en
faisant partie. L'exécution vérifie d'abord que la version disparue et l'ancienne sont bien de la même gamme à cette
lecture : si ce n'est pas le cas, elle ne touche à rien.

### Une version plus récente prend la place de l'ancienne

Chez un fournisseur dont tous les modèles puisent dans un même compteur (Vercel, Anthropic), un **nouveau** modèle de chat
dont le nom dit qu'il est plus récent qu'une entrée **active** de la même gamme la remplace : la nouvelle entrée est écrite,
l'ancienne est commentée sous une note qui la nomme, et ses places dans les cascades et ses lignes de `docs/ROUTING.md` s'en
vont.

| Ce que dit le catalogue | Ce que la veille fait |
| --- | --- |
| Gratuit (Vercel) : il donne tout ce que l'ancien donne | remplacement, dans la pull request prête |
| Payant (Anthropic) : fenêtre, réponse la plus longue, images et outils au moins égaux, et aucun prix (entrée, sortie, lecture du cache) plus haut, à aucune longueur de demande | remplacement, dans la pull request prête, sans vote |
| Payant, mêmes capacités, un prix plus haut | pull request à vérifier, qui dit quel prix monte et de combien ; un 👍 remplace |
| Payant, un fait manque, il lui manque quelque chose, ou les noms ne disent pas la gamme | pull request à vérifier, qui dit quoi ; un 👍 l'ajoute **à côté** de l'ancien |
| Un placement des contrats de routeurs nomme l'ancien, ou une personne lui a donné une place que le nouveau n'aurait pas (`Auto-Code`, par exemple) | jamais de remplacement automatique : une personne décide de sa place |

De deux nouvelles versions d'une même gamme, seule la plus récente prend la place. Les prix et la prise en charge des outils
d'Anthropic viennent de sa page de tarifs, lue en plus de son API ; illisible, elle ne retire que ces faits, et le résumé le
dit. Une nouvelle entrée reprend aussi les réglages que toutes les entrées actives de son fournisseur et de son mode portent à
l'identique (au moins deux).

> [!NOTE]
> Seuls les fournisseurs dont le catalogue donne tout ce que la comparaison demande sont couverts
> (`REPLACEMENT_CATALOGUES` dans `check_LiteLLM_model_drift.py`), et seulement leurs modèles de chat. Un commentaire qui porte une
> ligne `drift-ignore:`, nomme une autre entrée ou ne commence pas comme celui d'une version plus ancienne n'est jamais
> touché.
