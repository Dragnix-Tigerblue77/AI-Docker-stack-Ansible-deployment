<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

# Contribuer

## Les deux choses à faire une fois par clone

```bash
git config core.hooksPath .githooks
mkdir -p ~/.ansible/roles && ln -sfn "$(pwd)" ~/.ansible/roles/deploy_Artificial_Intelligence_Docker_stack
```

Un hook git n'est pas versionné : c'est le répertoire `.githooks/` qui l'est, et la première commande
ci-dessus dit à git d'aller l'y chercher. Sans elle, `.githooks/pre-commit` est un fichier inerte.

La seconde existe parce que ce dépôt **est** le rôle -- `tasks/`, `defaults/` et le reste vivent à sa
propre racine plutôt que sous un `roles/<nom>/` à lui, précisément ce qui permet à un appelant de
l'installer par Galaxy ou par un submodule et d'avoir le checkout lui-même résolu comme
`deploy_Artificial_Intelligence_Docker_stack`. Le revers : rien dans le checkout ne porte plus ce nom pour la recherche de
rôles d'Ansible, et `playbook.Artificial_Intelligence.example.yaml` appelle pourtant le rôle par ce nom nu. `~/.ansible/
roles` est l'un des emplacements qu'Ansible cherche par défaut, donc le symlink suffit, sans toucher à
`ansible.cfg`. Il est à refaire si le clone change d'emplacement -- `ln -sfn` ne s'en offusque pas, il
remplace simplement l'ancienne cible.

Il faut aussi que `gitleaks` soit installé — depuis
[ses releases](https://github.com/gitleaks/gitleaks/releases), à la version que la CI épingle, ou
en déposant le binaire à la racine du dépôt sous le nom `gitleaks`. Le hook accepte les deux.

**Ce hook refuse le commit, et le dépôt refuse ensuite la fusion.** Le *ruleset* de
`.github/rulesets/main.json` est importé, sans acteur autorisé à le contourner : GitHub refuse toute
fusion, y compris celle du mainteneur, tant que chaque contrôle qu'il nomme n'a pas réussi sur la
pull request -- tous les jobs de `ansible-ci.yml`, de `gitleaks.yml` et de `sign-off.yml`, par leur
`name:`. Le hook, lui, refuse plus tôt, au commit, et il est local.

`.github/rulesets/main.json` n'est qu'un enregistrement : ce que GitHub applique est le ruleset
importé. Renommer ou ajouter un job, c'est donc modifier ce fichier dans la même pull request
(`check_required_checks.py` échoue tant que ce n'est pas fait), puis le faire réimporter par le
mainteneur. Tant qu'il ne l'a pas fait, la pull request qui renomme un job reste bloquée, le
ruleset en vigueur attendant toujours l'ancien nom, qu'aucun run ne rapporte, et un job ajouté n'est
pas encore exigé : une pull request qui touche ce fichier le dit dans sa description.

Deux fusions sont décidées par la CI elle-même : celles des mises à jour de Dependabot et de la
pull request qui supprime les modèles retirés.
`.github/workflows/dependabot-auto-merge.yml` fusionne une mise à jour mineure ou corrective une
fois que chaque contrôle nommé dans `.github/rulesets/main.json` est vert sur elle, `sign-off`
compris. La pull request de suppression ne le voit démarrer que si la GitHub App du workflow
l'ouvre, et sans elle le ruleset la laisse non fusionnée. Ajouter un job laisse aussi chaque pull
request de Dependabot déjà ouverte attendre un contrôle qu'elle n'a jamais lancé, et rien ne la
réveille : `@dependabot rebase` sur chacune relance tous les workflows.

Cette fusion-là ne lance d'elle-même aucun workflow sur `main` : GitHub n'en démarre aucun pour un
push fait avec `GITHUB_TOKEN`. Le workflow relance donc lui-même `Quality checks` et `Secret scan` sur
`main` juste après avoir fusionné (#180) : ce sont les runs d'événement `workflow_dispatch` qu'on
voit alors sur `main` dans l'onglet Actions. Ces deux workflows gardent pour cela leur déclencheur
`workflow_dispatch:`, qui permet aussi de les lancer à la main, sur n'importe quelle branche.
`sign-off` n'en a pas, et n'est pas relancé : il lit les commits d'une pull request, et une exécution
lancée à la main n'a pas de pull request, donc pas d'intervalle à lire.

Deux propriétés à connaître plutôt qu'à découvrir :

* `git commit --no-verify` le contourne sans rien dire. C'est une propriété de git, et le
  contournement reste un geste délibéré — le workflow `Secret scan` le rattrape à la pull request.
* si `gitleaks` est absent, le hook **refuse le commit** au lieu de se taire. Un hook de sécurité
  qui se désactive tout seul chez qui ne l'a pas installé ment à la personne qui en a le plus
  besoin.

## Le dépôt est le rôle

Ce dépôt est le rôle Ansible `deploy_Artificial_Intelligence_Docker_stack`, et rien d'autre autour de lui. `tasks/`,
`defaults/`, `templates/` et le reste vivent à sa racine plutôt que sous un `roles/<nom>/` à lui : c'est ce qui permet à
un appelant de l'installer directement, par Galaxy, par un submodule ou par un lien symbolique, et d'avoir le checkout
résolu comme le rôle lui-même, sans une couche de dossier en plus qui n'existe que pour ce dépôt. Le revers est le lien
symbolique de la section précédente, et le fait que `quickstart.yml` appelle le rôle par son chemin
(`playbook_dir`) plutôt que par son nom.

Le rôle ne présuppose ni machine, ni domaine, ni compte : tout ce qui identifie un déploiement (inventaire, FQDN,
labels du reverse proxy, réseau publié) est une variable de l'appelant, et il n'y a donc dans ce dépôt aucune adresse
IP, aucun nom d'hôte et aucun domaine. Il présupposait aussi un orchestrateur de l'appelant ; ce n'est plus le cas :
sans `Artificial_Intelligence_Docker_stack_deployment_role_name`, il déploie lui-même avec Docker Compose, et un
appelant sous Swarm nomme son propre rôle de déploiement, que [docs/VARIABLES.md](docs/VARIABLES.md#utiliser-son-propre-déployeur)
décrit.

## Lancer ce que la CI lancera

Aucun de ces contrôles n'a besoin de la moindre machine du homelab.

```bash
pip install -r requirements.txt          # ansible-core, ansible-lint, yamllint, reuse, PyYAML, Jinja2 (épinglés)
ansible-galaxy collection install -r requirements.yml   # community.docker, depuis #76

yamllint .
ansible-lint
ansible-playbook --syntax-check playbook.*.yaml

python3 .github/scripts/check_compose_template.py --selftest
python3 .github/scripts/check_compose_template.py
python3 .github/scripts/check_LiteLLM_account_isolation.py --selftest
python3 .github/scripts/check_LiteLLM_account_isolation.py
python3 .github/scripts/check_LiteLLM_model_drift.py --selftest   # lance le module ci-dessous ; la CI le joue en quatre parties, un job chacune
python3 .github/scripts/check_LiteLLM_model_drift_selftest.py   # « --part 1 » à « --part 4 » ne joue que la partie d'un job ; « --workers 1 » sans pool, pour déboguer
python3 .github/scripts/check_LiteLLM_model_drift.py       # hors ligne ; « --online » lit les catalogues des fournisseurs (clés requises, jamais lancé par la CI d'une pull request)
python3 .github/scripts/check_no_inventory_data.py --selftest
python3 .github/scripts/check_no_inventory_data.py
python3 .github/scripts/check_routing_document.py --selftest
python3 .github/scripts/check_routing_document.py
python3 .github/scripts/generate_catalog.py --selftest
python3 .github/scripts/generate_catalog.py --check      # sans « --check », il réécrit docs/CATALOG.md : à lancer après un changement du modèle LiteLLM ou des contrats
python3 .github/scripts/check_sign_off.py --selftest
python3 .github/scripts/check_sign_off.py origin/main HEAD   # l'intervalle d'une pull request, comme son job le lit : sort en 1 tant que la branche n'a aucun commit
python3 .github/scripts/check_required_checks.py --selftest
python3 .github/scripts/check_required_checks.py
python3 .github/scripts/check_workflow_installs.py --selftest
python3 .github/scripts/check_workflow_installs.py
python3 .github/scripts/check_workflow_script_size.py --selftest
python3 .github/scripts/check_workflow_script_size.py
python3 .github/scripts/check_workflow_step_files.py --selftest   # demande « node » dans le PATH
python3 .github/scripts/check_workflow_step_files.py
python3 .github/scripts/check_auto_merge_gate.py --selftest   # demande « node » dans le PATH
python3 .github/scripts/check_auto_merge_gate.py
python3 .github/scripts/check_drift_publish_guard.py --selftest   # demande « node » dans le PATH
python3 .github/scripts/check_drift_publish_guard.py

reuse lint
gitleaks dir . --no-banner --redact       # ce que le workflow "Secret scan" lance

# Les deux jobs « role run » : le playbook d'exemple EXÉCUTÉ, pas seulement lu -- il faut Docker,
# le paquet « requests » que requirements.txt épingle et, pour l'agent Claude Code allumé,
# « .github/role_run/stand_in_gateway.py » qui écoute. Voici celui où l'agent est allumé ; l'autre ajoute
# « -e @.github/role_run/vars.claude_code_agent_off.yml ».
ANSIBLE_ROLES_PATH=.github/role_run/roles:~/.ansible/roles ansible-playbook \
  -i .github/role_run/inventory.ini -e @.github/role_run/vars.yml playbook.Artificial_Intelligence.example.yaml

# Le troisième job « role run » : le démarrage rapide, déployeur Compose intégré, sans rien de substitué. Il récupère
# toutes les images (plusieurs gigaoctets) et démarre la pile sur la machine ; il écrit dans /opt/Artificial_Intelligence
# et dans ~/.ansible/Artificial_Intelligence_secrets, qui sont à garder ou à supprimer, selon qu'il s'agit d'un vrai
# déploiement ou d'un essai. Il faut Docker, Compose version 2 et le paquet « requests » de requirements.txt.
cp .github/role_run/vars.quickstart.yml quickstart.vars.yml    # ignoré par git ; une clé factice y tient lieu de clé
ansible-playbook quickstart.yml
```

`check_no_inventory_data.py` et `check_sign_off.py` n'utilisent que la bibliothèque standard.
`check_LiteLLM_account_isolation.py` lit PyYAML, et c'est la seule dépendance de ce contrôle et de
`check_required_checks.py` (qui la lit aussi, puisqu'elle était déjà payée) : sa version ligne à
ligne ne voyait pas un repli inter-comptes écrit en style bloc — la forme même que produit tout
sérialiseur YAML, donc `to_nice_yaml`. Un garde-fou qui dépend du style d'écriture de ce qu'il
surveille n'en est pas un. `check_LiteLLM_model_drift.py` lit aussi PyYAML et y ajoute Jinja2 : il
rend le modèle de configuration avec Jinja2 seul, donc sans les filtres propres à Ansible, au lieu
de deviner ce que ses balises en feraient. `check_routing_document.py` importe ce dernier pour rendre le modèle de la même façon, et a donc les
mêmes dépendances ; `generate_catalog.py` aussi, et lit en plus les tables de `check_compose_template.py`, qu'il importe sans avoir besoin d'ansible-core (le job du workflow de dérive qui le relance n'en a pas).
`check_auto_merge_gate.py` lit PyYAML lui aussi, et demande en plus `node` dans le PATH : la CI
l'installe, une session web en a un.

Chacun sait se vérifier lui-même (`--selftest`) — un contrôle dont personne n'a jamais vu l'échec
est un contrôle que personne ne croit. Le premier compare ses verdicts aux configurations de
`.github/scripts/tests/LiteLLM_account_isolation/`, fautives exprès pour la plupart, chacune annonçant
en tête le verdict qu'elle attend ; celui de `check_no_inventory_data.py` à des lignes construites en mémoire ; celui du
sign-off construit de vrais dépôts git jetables dans un répertoire temporaire, et y rejoue aussi le
hook de démarrage de session ; celui de la porte d'auto-fusion casse le script de l'étape une garde à la
fois et exige qu'un scénario le remarque ; celui du contrôle de dérive des modèles est dans son propre
fichier, `check_LiteLLM_model_drift_selftest.py`, que son `--selftest` lance, et sa CI lui consacre
quatre jobs qui en jouent chacun une partie, côte à côte, sur tous les cœurs de leur machine, et seulement
quand la pull request touche ce que ces cas vérifient (sur `main`, toujours).

> `gitleaks dir .` lancé **en local** sur un arbre contenant un vrai `.env` sort en 1, alors que le
> job de CI est vert : `dir` lit l'arbre de travail et ne consulte pas le `.gitignore`, tandis que
> `actions/checkout` ne matérialise que ce qui est suivi par git. Les deux comportements sont
> corrects ; ce n'est pas une régression à corriger.

## Ce que les contrôles maison refusent, et comment les satisfaire

| Contrôle | Ce qu'il refuse |
| --- | --- |
| `check_LiteLLM_account_isolation.py` | Une configuration où le quota d'une personne peut payer l'appel d'une autre : un `model_name` qui regroupe deux comptes, un repli qui traverse une frontière de compte, une entrée dont l'étiquette ne dit pas la même chose que sa clé. |
| `check_LiteLLM_model_drift.py` | Une liste de modèles qui ne se tient plus : une cascade ou un alias qui nomme une entrée absente ou commentée, un `model_name` en double, une entrée commentée qui ne donne pas sa raison (« not routed », et pourquoi), une ligne `drift-ignore:` mal formée, ou un modèle qui ne se rend plus. Il lit le modèle rendu avec toutes les clés de fournisseur données, par Jinja2 seul : un filtre que seul Ansible fournit lui est refusé. La moitié en ligne, qui compare la liste aux catalogues des fournisseurs, tourne chaque jour dans `LiteLLM_model_drift.yml` et jamais sur une pull request : elle écrit son rapport dans le résumé du run, n'ouvre une issue que pour un catalogue encore illisible après trois reprises, et ouvre une pull request qui supprime les modèles que les fournisseurs ne listent plus, laquelle se fusionne seule quand elle ne retire que des entrées entières et ce qui les nomme, ne laisse rien à relire et passe les contrôles que le workflow de fusion attend (`dependabot-auto-merge.yml` dit les conditions et les seuils). Avec la clé facultative d'Artificial Analysis, l'issue donne aussi les chiffres de chaque nouveau modèle et une place suggérée par routeur, jamais appliquée et jamais proposée, dans `flash` et `flash-lite`, à un modèle plus lent que leur liste ; sans elle, le rapport dit « non couvert » ; `--online --apply` réécrit le fichier en place, donc jamais sur un arbre de travail. |
| `check_no_inventory_data.py` | Une adresse IP ou un nom de domaine écrit en dur. Ils appartiennent à l'inventaire de l'appelant : un rôle qui les porte cesse d'être réutilisable, et publie le homelab au passage. Aussi un nom de personne dans l'interface du rôle (variable, variable d'environnement, service, volume, nom de tâche, lignes des tableaux de variables du README et de `docs/VARIABLES.md`) : le rôle sert à des tiers, on nomme ce que la chose est, pas pour qui elle a été écrite. |
| `check_routing_document.py` | `docs/ROUTING.md`, tenu à la main, qui dit autre chose que le gabarit LiteLLM : l'ordre des membres d'un routeur, tête comprise, que la colonne « Rang » marque « tête », ou le niveau de réflexion fixé d'une entrée (`reasoning_effort`). Une entrée qui fixe un niveau et que le document ne cite pas est refusée aussi. La section des entrées appelées par leur nom doit lister exactement celles que déclare `check_compose_template.py`. Les chiffres et les raisons du document, eux, sont du texte qu'on relit. |
| `generate_catalog.py` | `docs/CATALOG.md`, le catalogue de tout ce que sert la passerelle (groupes d'accès, routeurs, fournisseurs, modèles, quotas et scores), qui n'est plus ce que produisent le modèle LiteLLM, les contrats des routeurs et `docs/catalog_scores.json`, ou ce dernier fichier qui n'est pas des nombres pour des entrées du modèle, dans la forme exacte où le contrôle de dérive l'écrit. Le catalogue est généré : on relance `python3 .github/scripts/generate_catalog.py` et on commite le résultat avec le changement qui l'a rendu périmé, jamais une retouche à la main. La même commande écrit le point du jour dans `docs/catalog_history.json`, l'historique que lisent les courbes du catalogue, commité avec lui : le contrôle refuse un dernier point qui n'est pas ce que mesurent les sources, et un historique absent. Elle écrit aussi `docs/ladder.json`, les données que dessine la page de l'échelle `docs/ladder.html` (tous les modèles servis, gratuits et payants, et les modèles payants de Google, d'OpenAI et d'Anthropic que la passerelle ne sert pas, sur l'indice d'Artificial Analysis, avec le créateur de chacun, les jetons gratuits par jour de chaque entrée gratuite, lus dans `.github/LiteLLM_free_quotas.yaml` selon les règles de la section « Capacité gratuite », et le rang de chaque membre dans les cascades), que le contrôle tient de même à ce que produisent les sources. `docs/catalog_scores.json` est réécrit par le workflow de dérive, qui lit les deux sites que la CI ne peut pas lire ; on ne le retouche pas non plus. Aussi `.github/LiteLLM_free_quotas.yaml`, les quotas gratuits des fournisseurs dont la section « Capacité gratuite » du catalogue fait la somme : sa forme est refusée (unité, période ou portée inconnue, source ou jour manquant), et le README et `docs/PROVIDERS.md` doivent renvoyer vers cette section. |
| `check_required_checks.py` | Une liste de contrôles requis, `.github/rulesets/main.json`, qui ne correspond plus aux workflows : un contexte qu'aucun job ne rapporte (chaque mise à jour de Dependabot attendrait alors un humain sans que rien ne paraisse cassé), ou un job de `ansible-ci.yml`, de `gitleaks.yml` ou de `sign-off.yml` absent de la liste (une mise à jour rouge sur ce seul job fusionnerait quand même). Il refuse aussi un fichier qui ne vise plus la branche par défaut, et une liste de fichiers à relancer, dans `dependabot-auto-merge.yml` ou dans `LiteLLM_model_drift.yml`, qui n'est plus celle de l'autre : le workflow de dérive relance sur sa branche les mêmes contrôles que ceux qu'on attend d'une mise à jour ; et une branche de suppression que le workflow de dérive et la porte d'auto-fusion ne nomment pas pareil, ou que le filtre du job de la porte ne laisse pas passer, ce qui laisserait la pull request ouverte à jamais avec tous ses contrôles verts. |
| `check_workflow_installs.py` | Un job de workflow qui lance un script du dépôt avant d'avoir installé ce que ce script importe en se chargeant (PyYAML, par exemple) : le script s'arrête aussitôt, et rien d'autre ne le voit avant qu'une exécution planifiée, comme la veille des modèles, ne tombe dessus sur `main`. |
| `check_workflow_script_size.py` | Une valeur qu'une étape de workflow passe à une action (le `script:` d'une étape github-script, une entrée `with:`, une variable `env:`) trop proche de 128 Kio : GitHub la remet dans une seule variable d'environnement, que Linux plafonne à 128 Kio, et l'étape échoue avant de démarrer (« Argument list too long »), ce qu'aucune vérification ne voit avant un vrai run. Une marge de 4 Kio reste pour ce que GitHub remplace dans la valeur. Un script trop long vit dans un fichier de `.github/scripts/steps/`, que l'étape charge, comme celui des pull requests de dérive. |
| `check_workflow_step_files.py` | Une étape github-script qui exécute un fichier de `.github/scripts/steps/` autrement que par le seul câblage admis : les deux lignes qui chargent le fichier et l'exécutent, dans un job dont la première étape extrait ce dossier seul, au commit même de la définition du workflow (`github.sha`, jamais le code d'une pull request), sans garder ses identifiants. Aussi un fichier qui exécute autre chose que la définition de sa fonction en se chargeant, un fichier qu'aucune étape n'exécute ou que deux exécutent, et un fichier que Node ne sait pas lire. Les contrôles qui jouent ces scripts les lisent par ce contrôle, donc jouent ce que l'étape exécute. Un fichier partagé, comme les gardes de `drift_guards.js` que la publication de la dérive et la fusion posent toutes deux, ne charge rien, exporte chaque nom qu'il déclare, et le script qui le charge le fait en première instruction en prenant tous ces noms : le contrôle met alors son code à la place de cette instruction, ce qui revient au même. |
| `check_auto_merge_gate.py` | Une garde de l'étape qui fusionne (`dependabot-auto-merge.yml`) qui ne garde plus rien : une comparaison retournée, une condition perdue dans une modification. L'étape a un jeton en écriture, et rien d'autre n'exécute son script. Le contrôle la joue avec Node contre des pull requests inventées (une mise à jour Dependabot, la suppression de modèles : ce qui doit fusionner et chaque forme qui ne le doit pas) et compare ce qu'elle a fusionné à ce qu'elle aurait dû. |
| `check_drift_publish_guard.py` | Une garde du job de `LiteLLM_model_drift.yml` qui pousse la pull request de suppression et ne garde plus rien. Ce job détient le jeton qui écrit et n'accepte du template que le fichier de `main` avec des lignes retirées et des lignes de sa table `head` réécrites, sous une seule forme (des noms d'entrées du fichier, des fournisseurs que le modèle déclare). Rien d'autre n'exécute cette règle : le contrôle en extrait la fonction du script de l'étape, la joue avec Node sur des modèles fictifs et sur le vrai, et son `--selftest` la casse un garde-fou à la fois. Il joue de même le job qui décide si une reprise du jour a quelque chose à faire, sur des journées fictives, et l'étape qui tient l'issue des catalogues illisibles, sur des issues fictives. |
| `check_sign_off.py` | Une pull request dont un commit n'a pas de `Signed-off-by` exploitable : absent, cité au milieu du message plutôt qu'en trailer, sans adresse, ou qui ne nomme que l'agent. Voir *Signer son travail* plus bas. |
| `check_compose_template.py` | Un template qui ne se rend plus, ou dont le rendu ne tient plus ses conventions : il rend le template de compose dans ses **deux** états et analyse le résultat — lire un diff n'est pas une vérification. Voir la section suivante. |

`check_no_inventory_data.py` fonctionne par **liste blanche**, et c'est la seule forme possible : une liste noire
devrait énumérer les domaines interdits, donc écrire le domaine du homelab dans un fichier
versionné — exactement ce que la règle interdit. Un hôte amont légitime s'ajoute à `ALLOWED_HOSTS`
**avec sa raison**, dans le même commit que le code qui le cite.

## Vérifier une modification du template

Le modèle commenté du template (`templates/Artificial_Intelligence.docker-compose.yml.j2`), placé
après les services, porte les conventions qu'un bloc de service doit tenir : image sans tag (ou, pour
une base de données, épinglée avec sa raison), limite mémoire facultative (aucune par défaut), `deploy.restart_policy.condition: any`, aucun port publié pour un
service interne, aucun secret en clair. Elles sont écrites là plutôt que dans un document séparé
parce que c'est là qu'on les oublie.

Lire le diff ne suffit pas, et « Auto-merging » non plus : les conflits qui font mal ici sont sémantiques,
pas textuels. Le template se **rend** et le résultat se **parse** :

```bash
yamllint .
ansible-lint
ansible-playbook --syntax-check playbook.Artificial_Intelligence.example.yaml
python3 .github/scripts/check_compose_template.py
```

Le dernier est celui qui compte pour le template. Il le rend dans ses **deux** états -- réseau publié
renseigné et non renseigné -- parse les deux, compare les objets parsés plutôt que les fichiers, et tient
chaque bloc de service aux conventions que le modèle commenté du template documente : image sans tag ou épinglée avec sa raison,
limite mémoire quand l'appelant en pose une (aucune par défaut), `restart_policy.condition: any`, pas de `container_name`, pas de `build:` (une image se
récupère, elle ne se construit pas ici), et tout réseau ou volume référencé effectivement déclaré.

Il rend aussi `LiteLLM_config.yaml.j2` pour des ensembles de clés fournisseurs, et tient chaque rendu aux règles de [« Les clés fournisseurs »](docs/GATEWAY.md#les-clés-fournisseurs--au-moins-une-et-seuls-les-fournisseurs-dont-la-clé-est-donnée-sont-rendus).

Ce n'est pas chaque ensemble de clés : cela faisait 2^n - 1 rendus, qui doublaient avec chaque fournisseur jusqu'à dépasser le temps des vérifications. Chaque condition du template lit certaines clés (`has.X`, ou la ligne d'un routeur dans `head`, qui lit les clés de sa chaîne). Les ensembles sont tirés de ces conditions : chaque cas des clés de chaque condition (2^t pour une condition qui en lit t), chaque cas de trois clés quelconques, plus chaque clé seule, toutes les clés et toutes sauf une. Chaque cas de chaque condition est donc rendu, et le nombre d'ensembles suit la condition la plus large plutôt que le nombre de clés. Un tableau de couverture de force t sur toutes les clés, où toute combinaison de t clés quelconques figure sous chacune de ses 2^t valeurs, en donnait davantage, mais son calcul croît avec le nombre de groupes de t clés parmi toutes, et une clé de plus dans une chaîne le faisait durer plusieurs minutes dans chaque processus. Le calcul est `key_set_plan` de `check_LiteLLM_model_drift.py`, que les deux vérifications partagent, et `check_compose_template.py` imprime t, le plus grand nombre de clés lues par une seule condition, et le nombre d'ensembles à chaque passage. Une condition qui lit plus de clés que `KEY_SET_STRENGTH_LIMIT` est refusée, avec sa ligne et ses clés : elle se coupe en conditions plus petites, sans quoi la garantie s'éroderait sans bruit.

Il le rend aussi avec les sommes de contrôle des configurations montées renseignées, que les
défauts laissent à `false` : chaque fichier doit être monté par `configs` -- jamais en bind mount dans
`volumes` --, sous une config déclarée au niveau supérieur avec son `file`, nommée d'après le contenu
sans suffixe quand rien n'est renseigné, et sans que rien d'autre ne change entre les deux états.

Il refuse aussi un nom de volume par défaut qui commence par le nom du stack, que Compose et Swarm préfixeraient une seconde fois.

L'état « désactivé » est celui que personne ne regarde, et une condition Jinja qui ne marche que quand la
fonctionnalité est active est un défaut qui part en production. C'est pour cela que les deux états sont
rendus, et que le contrôle refuse qu'activer le réseau publié change autre chose que le bloc `networks:`.

L'agent Claude Code, déployé par défaut, a trois formes que le contrôle rend chacune : son dossier de
travail en volume nommé (le défaut), en chemin d'hôte, et l'agent retiré (`enabled: false`). Il vérifie que
`/workspace` est monté par le volume nommé dans le premier cas et par le chemin dans le second, que le
volume de travail n'est déclaré que dans le premier -- un volume déclaré que rien ne monte est le reste
d'une condition qui n'a pas suivi son interrupteur --, et que la troisième ne laisse ni service ni volume
de l'agent. Sa clé virtuelle n'a pas de défaut : chaque état la reçoit, comme un appelant ; le jeton GitHub,
facultatif, n'est donné qu'à l'état qui le juge.

Avant tout rendu, il résout les valeurs par défaut qui en interpolent d'autres -- un chemin de
destination est un répertoire suivi d'un nom de fichier -- et il les résout comme Ansible : une
référence à un nom que `defaults/main.yml` ne définit pas, et qu'il ne déclare pas non plus obligatoire
par une ligne commentée `# <nom>:`, est un constat et non une chaîne vide ; un défaut qui s'interpole
lui-même aussi ; et un filtre, un test ou une fonction que seul Ansible fournit (`ternary`, `bool`,
`lookup()`…) est signalé comme tel au lieu de faire planter le contrôle. Dans chacun de ces cas, comme
pour un gabarit Jinja2 invalide, le template n'est pas rendu et le contrôle sort en erreur : le rendu
porterait une valeur qu'aucun déploiement n'écrit. Un défaut dérivé d'une variable obligatoire, lui,
est de l'Ansible ordinaire : il se résout comme le rendu écrit la variable elle-même, vide. Les valeurs que l'appelant passe au rôle, dans chacun des états rendus, sont appliquées avant cette
résolution, comme Ansible lit un défaut dérivé : le nom d'une config Docker, construit sur la somme de contrôle de son
fichier, la porte donc bien.

Il fait aussi un rendu de plus, avec un chemin d'hôte pour l'agent Claude Code, où portent `$`, `${`, `$$`, `/`, `@` et
`#` : toute variable que le template lit et que `defaults/main.yml` ne définit pas ou laisse vide (`""`)
-- les obligatoires, donc aussi le secret du prochain service, et les optionnelles vides comme la clé
GitHub Models -- ainsi que les valeurs libres à vrai défaut que le script énumère dans
`FREE_FORM_WITH_A_DEFAULT`. Il refuse alors toute chaîne du résultat où un `$` n'appartient pas à un
`$$`, c'est-à-dire tout ce que Compose réinterpréterait. Les emplacements qu'une autre pull request
réécrit déjà y sont exemptés un par un, avec leur numéro, et une exemption qui n'exempte plus rien fait
échouer le contrôle.

Ce n'est pas toute valeur de l'appelant : une nouvelle valeur libre dotée d'un vrai défaut, ou d'un
défaut `false`, n'est rendue avec un `$` qu'une fois ajoutée à cette liste. Rien dans un défaut ne dit si
sa grammaire admet un `$`, et `false` écrit aussi un interrupteur. L'avant-dernière ligne du contrôle
donne le nombre de valeurs effectivement rendues avec un `$` : s'il baisse, une valeur est sortie du
rendu.

Les mêmes valeurs portent aussi `"`, `'`, `\t`, `\x41`, `\\` et un emoji, et le contrôle suit
chacune dans le résultat parsé : partout où elle est écrite telle quelle, elle doit arriver entière,
telle que Compose la lira. Il la reconnaît à son marqueur -- le nom de la variable, `@` et `Ab` -- et ne
suit pas un emplacement qui l'encode exprès, comme une URL de connexion, où `@` devient `%40`. Le filtre
`to_json` de ce rendu est celui d'Ansible, importé : le fichier rendu est celui qu'écrirait le module
`template`. Les variables qu'une ligne écrit encore brute, parce qu'une autre pull request réécrit cette
ligne, sont rendues sans ces caractères -- un `"` brut ferait refuser tout le rendu -- et nommées une par
une avec leur pull request ; là encore, une exemption qui n'exempte plus rien fait échouer le contrôle.

Pour l'agent Claude Code, dont le jeton GitHub est facultatif, le contrôle rend l'état activé **sans** le
jeton -- le défaut --, où ni `GH_TOKEN` ni `GITHUB_TOKEN` ne doivent figurer, puis **avec**, où les deux doivent porter
la valeur passée, sans que rien d'autre ne change entre les deux. Le jeton a pour défaut `false` : il est donc dans
`FREE_FORM_WITH_A_DEFAULT`, et le rendu qui porte des `$` vérifie que les deux variables arrivent bien, avec leur `$`
doublé. Le contrôle exige aussi que ce défaut soit exactement `false` : supprimé, il ne se verrait dans aucun rendu,
puisque le contrôle y traite une variable sans valeur comme vide, alors qu'Ansible échoue sur `is string` d'une variable
non définie, pour tout appelant qui laisse le jeton de côté.

Pour l'agent Claude Code encore, chaque rendu qui le porte -- l'état activé, avec le jeton, avec un dossier hôte, et
le rendu qui porte des `$` -- est tenu de poser les cinq variables de modèle sur l'alias : l'une absente, ou à une autre
valeur, fait échouer le contrôle, et dans le rendu à `$` l'alias arrive avec ses `$` doublés comme le reste. L'alias est dans
`FREE_FORM_WITH_A_DEFAULT` pour cette raison.

## Pourquoi tout vit sous `deploy:`

Le modèle commenté dans le template écrit les limites de ressources et la politique de redémarrage sous
`deploy:`, et jamais sous leurs équivalents de premier niveau. C'est la seule forme que **Compose et Swarm
honorent tous les deux**, et c'est ce qui permet au rôle de ne présupposer ni Swarm, ni Compose, ni aucune
machine : le rôle de déploiement que l'appelant nomme décide, et passer de l'un à l'autre ne doit pas rouvrir
ce fichier.

Écrites autrement, les mêmes intentions se perdent en silence :

| Clé | Compose | Swarm |
|---|---|---|
| `restart: unless-stopped` | fonctionne | **ignoré** — il faut `deploy.restart_policy.condition: any` |
| `mem_limit` / `cpus` | fonctionnent | **ignorés** — remplacés par `deploy.resources.limits` |
| `depends_on` en liste | démarre les services listés d'abord, sans attendre qu'ils soient sains | accepté, **sans effet** |
| `depends_on` en forme longue (`condition:`) | attend la condition | **fichier entier refusé** — n'écrire que la liste |
| `deploy.update_config.failure_action: rollback` | sans effet | une mise à jour qui échoue **revient à l'image précédente** ; sans la clé, le service reste en pause sur la version cassée |
| `shm_size` | fonctionne | **ignoré** |
| `container_name` | fonctionne | déprécié — ne jamais s'en servir comme nom d'hôte |
| Secrets | fichier ou variable | secrets natifs de l'orchestrateur |

Sur les limites mémoire : le rôle n'en pose aucune par défaut, et seul l'appelant en demande une, en donnant une taille (`"2g"`) à la variable `*_memory_limit` du service ; `false` laisse le service sans limite, et le rôle refuse toute autre valeur qu'une taille (un nombre, `true` ou une chaîne vide seraient sinon ignorés sans un mot ou écrits comme une limite invalide). Les tailles que le rôle a portées un temps n'ont jamais été mesurées, et sans limite un conteneur qui s'emballe peut entraîner les autres par OOM : c'est un arbitrage que le rôle laisse à l'appelant, qui connaît sa machine. Posée, la limite s'écrit sous `deploy.resources.limits.memory`, la seule forme que Compose et Swarm honorent tous les deux.

Sur `restart_policy` : `condition: any`, jamais `on-failure`. Quand un conteneur devient malsain,
l'orchestrateur l'arrête **proprement** ; le processus sort avec le code 0 ; et `on-failure` ne remplace
jamais une tâche sortie proprement. Le service reste à 0 réplique, le reverse proxy ne construit plus de
route à partir des tâches en cours d'exécution, et l'URL répond un 404 nu sans que rien ne soit journalisé
nulle part. Ce n'est pas une hypothèse : c'est une panne déjà payée une fois.

Que Compose honore bien `deploy.resources.limits` et `deploy.restart_policy` est l'hypothèse sur
laquelle repose ce choix. Elle est documentée par Compose ; la CI de ce dépôt ne démarre aucun conteneur du
stack (`docker compose config` ne fait qu'accepter le fichier rendu), donc elle ne la prouve pas.

## Conventions

* **En français :** les issues, les pull requests, `README.md`, `CONTRIBUTING.md` et les modèles
  d'issue. **En anglais :** les messages de commit, le code, les commentaires, les noms de tâches
  Ansible, les messages d'erreur, `NOTICE` et `LICENSE-COMMERCIAL.md`. La règle : ce qu'un tiers lit
  dans le code ou dans la sortie d'un run reste en anglais. La section *Language* de `CLAUDE.md`
  en donne la raison.
* Aucun secret en clair, jamais, y compris dans un exemple.
* Aucune adresse IP ni nom d'hôte dans le code **ni dans les issues**. `gitleaks` ne lit que l'arbre
  de travail et le *secret scanning* de GitHub demanderait un plan que l'organisation n'a pas : le
  contenu des issues n'est couvert par **aucun** filet automatique, c'est une vigilance humaine.
* Chaque commit d'une pull request porte un `Signed-off-by` : voir *Signer son travail* plus bas.
* Les pull requests ne sont **jamais ouvertes en draft**. Ce qui n'est pas vérifié se dit dans le
  corps de la pull request.
* En-tête SPDX sur chaque fichier, **vérifié par `reuse lint` en CI** (#52) — à une exception près :
  un fichier racine nommé `LICENSE*` n'est pas contrôlé du tout, `reuse` le lisant comme un texte de
  licence. Mesuré : un `LICENSE-COMMERCIAL.md` passe à l'identique avec ou sans en-tête. Les deux familles qui
  n'en portent pas — les templates de rôle, rendus sur le nœud géré, et le JSON, qui n'a pas de
  syntaxe de commentaire — sont déclarées dans `REUSE.toml`, chacune avec sa raison.
  `LICENSE` porte le texte de la licence, et `LICENSES/AGPL-3.0-only.txt`, que `reuse` exige, est un
  **lien symbolique** vers lui : les deux sont ainsi les mêmes octets, pas deux copies libres de
  diverger. Le lien va dans ce sens parce que GitHub ne reconnaissait pas la licence tant que
  `LICENSE` était le lien : il lit un fichier ordinaire.

## La licence de vos contributions

Le dépôt est en **double licence** : [AGPL-3.0-only](LICENSE) pour tout le monde, ou une
[licence commerciale](LICENSE-COMMERCIAL.md) négociée séparément avec le titulaire des droits.

Une double licence ne tient que si **chaque ligne de l'arbre peut être offerte sous les deux arms**.
Une seule contribution arrivée sous l'AGPL seule rendrait l'arm commercial impossible à accorder
honnêtement à partir de là — et ça ne se répare pas à peu de frais : il faut retrouver son auteur et
lui demander son accord, contribution par contribution.

Donc, **en soumettant une contribution à ce dépôt, vous acceptez que** :

1. votre contribution soit **licenciée au public sous la GNU Affero General Public License,
   version 3** (`AGPL-3.0-only`), aux mêmes termes que le reste du projet ; et
2. vous accordiez à **Tigerblue77** ([@tigerblue77](https://github.com/tigerblue77)) une licence
   perpétuelle, mondiale, non exclusive, gratuite et irrévocable de reproduire, préparer des œuvres
   dérivées de, afficher publiquement, sous-licencier et distribuer votre contribution **sous
   d'autres termes également, y compris des termes commerciaux propriétaires** ; et
3. vous ayez le droit d'accorder les deux — le travail est le vôtre, ou vous êtes autorisé à le
   soumettre (politique de propriété intellectuelle de votre employeur comprise).

### Ce que ce n'est pas

- **Ce n'est pas une cession de droits d'auteur.** Vous gardez l'intégralité du droit d'auteur sur ce
  que vous avez écrit. Vous pouvez relicencier, réutiliser ou vendre votre propre contribution
  ailleurs, exactement comme vous le pouviez avant.
- **Ce n'est pas exclusif.** Le point 2 donne au titulaire une licence *à côté* de la vôtre, pas *à
  la place* de la vôtre.
- **Ça ne met pas votre travail derrière un péage.** Tout ce que vous contribuez reste disponible
  sous l'AGPL, et le reste : une licence accordée sur une copie ne peut pas être retirée à qui la
  détient. Le point 2 permet seulement au titulaire d'offrir *en plus* le même code à une partie qui
  paie pour des termes que l'AGPL ne peut pas lui donner.

### Si vous contribuez régulièrement

Ce dépôt est partagé, et le point 2 est écrit pour un pair autant que pour un contributeur de
passage. Concrètement, pour quelqu'un qui commite ici toutes les semaines : vous restez titulaire de
tout ce que vous écrivez, vous pouvez le reprendre ailleurs sans rien demander à personne, et la
seule chose que vous accordez est le droit d'en faire **aussi** un autre usage — celui que l'AGPL
seule interdirait.

Le `NOTICE` est l'endroit où cela se voit : sa ligne de copyright nomme déjà les contributeurs dans
leur ensemble (« Tigerblue77 and the AI Docker stack Ansible deployment contributors »), et qui
préfère y être nommé plutôt que couvert par elle le dit dans sa pull request. Ni l'un ni l'autre n'est une condition pour contribuer.

### Si le point 2 ne vous convient pas

Dites-le dans votre pull request plutôt que de vous taire. Une contribution peut être fusionnée sans
le point 2 — il suffit de le signaler avant la fusion — et la partie de l'arbre qu'elle couvre est
alors inscrite dans le [`NOTICE`](NOTICE), parce qu'un licencié commercial n'a aucun autre moyen
d'apprendre où l'arm commercial ne va pas. Une contribution qui ne peut pas être doublement
licenciée vaut mieux repérée en relecture qu'après la fusion.

### Pourquoi cette clause existe dès le début

Parce qu'elle ne peut parler que des contributions soumises **après** son existence. `git shortlog -sne`
sur `main` ne nomme que le titulaire des droits, l'agent qui a commité pour lui et à sa demande, et des
automatisations (Dependabot, GitHub Actions) : aucune contribution extérieure n'a précédé la clause, donc
elle les couvre toutes — il n'y a rien derrière elle à rattraper. Écrite plus tard, elle aurait laissé un trou.

## Signer son travail — le *Developer Certificate of Origin*

Chaque commit d'une pull request porte une ligne `Signed-off-by`. L'ajouter, c'est votre attestation du
[Developer Certificate of Origin 1.1](https://developercertificate.org/), dont seul le texte anglais
fait foi :

> By making a contribution to this project, I certify that:
>
> (a) The contribution was created in whole or in part by me and I have the right to submit it under the open source license indicated in the file; or
>
> (b) The contribution is based upon previous work that, to the best of my knowledge, is covered under an appropriate open source license and I have the right under that license to submit that work with modifications, whether created in whole or in part by me, under the same open source license (unless I am permitted to submit under a different license), as indicated in the file; or
>
> (c) The contribution was provided directly to me by some other person who certified (a), (b) or (c) and I have not modified it.
>
> (d) I understand and agree that this project and the contribution are public and that a record of the contribution (including all personal information I submit with it, including my sign-off) is maintained indefinitely and may be redistributed consistent with this project or the open source license(s) involved.

Le sign-off atteste le DCO, et lui seul : le droit de soumettre la contribution sous la licence
libre « indiquée dans le fichier », ici l'AGPL-3.0-only. Il ne dit rien de l'arm commercial, qui
repose sur le grant de la section précédente (points 1 à 3), donné en soumettant la contribution,
qu'une ligne `Signed-off-by` soit présente ou non. Le sign-off ne le remplace pas et n'en change pas
les termes ; il y ajoute une trace, commit par commit, de l'engagement de l'auteur sur son droit de
soumettre ce qu'il soumet, un droit que le point 3 du grant suppose lui aussi, mais pour les deux
licences.

Signez avec l'option `-s`, sous votre vrai nom et avec une adresse joignable :

```bash
git commit -s -m "Say what the change does"
```

qui ajoute :

```
Signed-off-by: Random J Developer <random@example.invalid>
```

Oublié sur le dernier commit ? `git commit --amend -s`. Sur plusieurs ? `git rebase --signoff <base>`, puis
`git push --force-with-lease`.

Le job **sign-off** (`.github/workflows/sign-off.yml`) lit les commits de chaque pull request et
passe au rouge sur celle où l'un d'eux n'a pas de sign-off exploitable. Comme tous les contrôles de
ce dépôt, il est exigé par le ruleset importé : tant qu'il n'a pas réussi, GitHub refuse la
fusion, celle du mainteneur comprise. Le hook ci-dessus, lui, ne lit pas les sign-offs. Les règles
exactes, et pourquoi elles sont ce qu'elles sont, sont dans la docstring de
`.github/scripts/check_sign_off.py` ; ce qu'il faut en savoir :

* il lit un *trailer* au sens de git, de la forme `Signed-off-by: Nom <adresse>` : une ligne citée au
  milieu d'un message n'en est pas un, et une ligne vide ou sans adresse ne certifie personne ;
* les commits de fusion sont ignorés : git les écrit lui-même, ils n'apportent rien à attester, et ce
  qu'ils amènent a été signé là où cela a été écrit ;
* il ne regarde que les commits de la pull request. L'historique d'avant la règle n'en porte pour ainsi
  dire pas, les commits de Dependabot mis à part, et n'est pas réécrit : signer une branche publiée
  après coup demanderait de la réécrire ;
* Dependabot signe lui-même ses commits, donc ses mises à jour n'ont besoin d'aucune exception ;
* un commit fait dans l'éditeur web de GitHub n'en porte un que si le dépôt le demande, ce qui est
  un réglage (« Require contributors to sign off on web-based commits ») et non un fichier ; un
  commit écrit par un outil d'API de fichiers (`push_files`, `create_or_update_file`) n'en porte un
  que si l'appel l'a écrit dans son message, et c'est pourquoi une session commite par git et par
  l'alias, pas par l'API.

### Contributions écrites par un agent

Une partie de ce qui est ici est écrite par un agent de code, sur instruction du mainteneur. Le DCO
ne plie pas pour cela : un commit écrit par un outil a autant besoin qu'un autre d'une attestation
faite par quelqu'un qui puisse la faire.

Un agent est un outil. Un outil ne certifie rien, et un `Signed-off-by` qui en nommerait un serait un
trailer qui satisfait un contrôle en ne nommant personne qui puisse faire l'attestation ci-dessus. Mais
c'est aussi lui qui a écrit le code, et un commit a la place de dire les deux. Pour ces commits :

* **l'auteur est l'agent** (`Claude <noreply@anthropic.com>`). `git log`, `git blame`, `git shortlog` et
  le graphe des contributeurs de GitHub lisent ce champ : c'est le seul endroit où consigner qui a écrit
  le travail compte. Y mettre le mainteneur dirait qu'il a tapé ce qu'un outil a écrit ;
* **le `Signed-off-by` est celui du mainteneur** (`Tigerblue77 <37409593+tigerblue77@users.noreply.github.com>`),
  parce que l'attestation est la sienne. Elle ne peut pas venir de `git commit -s`, qui dérive le
  trailer de l'identité configurée — celle qui doit rester l'agent. Elle est donc passée explicitement
  par l'alias `git signoff` que `.claude/hooks/session-start.sh` pose au début de chaque session Claude
  Code on the web sur la copie du mainteneur : une règle qu'il faut se rappeler à chaque fois est une
  règle qu'on oublie. Une session locale commite sous le nom de la personne au clavier, qui signe avec
  `-s` comme n'importe qui ;
* **l'attestation est l'acte du mainteneur : relire, puis fusionner.** Le trailer l'énonce, la
  relecture le rend vrai. Une pull request fusionnée sans être lue porte un sign-off qui ne veut
  rien dire, et aucun workflow ne sait faire la différence. Le contrôle lit la forme du trailer et,
  sur un commit dont l'agent est l'auteur, à quelle adresse il est : il signale un sign-off qui ne
  nomme que l'agent, et un commit de l'agent signé par quelqu'un d'autre que le mainteneur. Que la
  personne derrière l'adresse ait réellement relu quoi que ce soit, il ne peut pas le voir, et ne le
  verra jamais.

Le trailer `Co-Authored-By` que l'agent ajoute à ses commits reste en place : le contrôle n'en tient aucun
compte.

Si vous êtes un contributeur et non le mainteneur, presque rien de tout cela ne vous concerne :
signez votre propre travail, sous votre nom. Une seule règle vaut pour tous : un commit dont
l'auteur porte l'adresse de l'agent (`noreply@anthropic.com`) ne passe le contrôle qu'avec le
sign-off du mainteneur. Le hook connaît la différence : il ne pose l'identité de l'agent que là où
`origin` est un dépôt de l'organisation qui héberge celui-ci, et le dit sur un fork.
