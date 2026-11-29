<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

# LibreChat : l'interface humaine du stack

[README](../README.md) · [Services](SERVICES.md) · [Variables](VARIABLES.md) · [Passerelle](GATEWAY.md) · [Routage](ROUTING.md) · [Fournisseurs](PROVIDERS.md) · [Catalogue](CATALOG.md) · [Veille](DRIFT.md) · **LibreChat** · [Claude Code](CLAUDE_CODE.md) · [Exploitation](OPERATIONS.md)

> [!NOTE]
> LibreChat est le service que les personnes ouvrent dans un navigateur ; il parle à la passerelle, jamais directement aux fournisseurs.

## Sommaire

- [Ce que le rôle déploie](#ce-que-le-rôle-déploie)

## Ce que le rôle déploie

**`librechat.yaml` (`files/librechat/`) est copié, pas rendu.** Rien n'y a besoin de Jinja, et il ne
porte aucun secret : son `apiKey` vaut `"user_provided"`, chaque compte LibreChat
saisissant lui-même sa propre clé de la passerelle, par l'**engrenage à côté du nom de l'endpoint** (tant qu'aucune clé n'est saisie, LibreChat répond « Aucune clé trouvée » et ne montre que la liste `default` du fichier ; avec une clé il liste les modèles de la passerelle) -- Ansible n'a rien à y interpoler. Repris du POC
fonctionnel de tigerblue77, avec trois corrections : deux identifiants de modèles absents du
`model_list` réel de la passerelle, et une `apiKey` qui portait la clé maîtresse de la passerelle plutôt qu'une
clé virtuelle dédiée.

> [!IMPORTANT]
> **L'inscription est fermée.** Le port `3080` est publié sur le LAN, et une inscription ouverte y
> donnerait à n'importe qui sur le réseau un accès aux quotas des deux comptes.

> [!IMPORTANT]
> **Les quatre secrets de chiffrement sont obligatoires.** Sans eux, LibreChat en génère des temporaires
> au premier démarrage et les écrit dans son propre volume -- ce que sa documentation déconseille
> explicitement en production, précisément parce que rien ne les vaulte nulle part.

**Les comptes de `Artificial_Intelligence_LibreChat_users` se créent tout seuls.** Une fois le stack
déployé, le rôle exécute lui-même `npm run create-user` dans le conteneur `librechat` pour chaque entrée,
puis promeut `ADMIN` celles qui portent `admin: true` par une écriture directe dans MongoDB
(`mongosh ... updateOne`) plutôt que de compter sur le comportement « le premier compte est admin » de
LibreChat -- des retours d'expérience amont le signalent silencieusement inopérant, ce qui en aurait fait
une hypothèse plutôt qu'un fait. Un compte qui existe déjà n'est pas touché (`create-user` le refuse, et le
rôle lit ce refus sur la sortie standard comme sur la sortie d'erreur), donc un compte créé à la main avant
le premier passage reste intact. La promotion filtre sur l'e-mail en minuscules, LibreChat les stockant
ainsi. Le mot de passe voyage en argument de la commande : la tâche est en `no_log`, ce qui le garde hors
des journaux d'Ansible, mais il reste visible un instant dans la liste des processus du conteneur.

Techniquement, deux choses ont été vérifiées en direct plutôt que supposées avant d'écrire ces tâches :

- **`create-user` se bloque si on lui répond par une entrée standard multi-lignes.** Le script ouvre
  une nouvelle interface `readline` par question et la ferme aussitôt après ; si toute la réponse
  arrive d'un coup (comme le fait un `docker exec -i` alimenté par un `printf | ...`), les lignes au-delà
  de la première se perdent entre deux interfaces, et le script attend indéfiniment une question à
  laquelle il a déjà, sans le savoir, reçu une réponse. La solution qui évite complètement le problème :
  passer le mot de passe en 4ᵉ argument positionnel et `--email-verified=true` en option, ce que le
  script lit avant de songer à demander l'un ou l'autre -- aucune invite ne se déclenche.
- **Le conteneur est trouvé par une étiquette que le template pose lui-même**,
  `artificial_intelligence.service=librechat`, et non par un nom deviné ni par une étiquette du
  déployeur. Le nommage ne fait contrat nulle part -- Compose écrit `<projet>-<service>-<n>`, Swarm
  `<stack>_<service>.<n>.<id de tâche>` -- et les étiquettes que chaque déployeur pose ne sont pas les
  mêmes non plus : `com.docker.compose.*` sous `docker compose up`, `com.docker.swarm.*` et
  `com.docker.stack.namespace` sous `docker stack deploy`, sans une seule de l'autre famille dans un
  cas comme dans l'autre. Ce filtre lisait la paire Compose jusqu'à ce qu'un déploiement Swarm en aval
  le mesure sur son nœud géré : la panne est **muette**, le filtre ne correspond à rien, le bloc se
  saute exactement comme son `when` le prévoit, et LibreChat monte sans aucun des deux comptes pendant
  que `ALLOW_REGISTRATION` vaut `false` -- une interface de chat où personne ne peut se connecter,
  sans que rien n'ait échoué.

  Les deux étiquettes sont déclarées dans le template sous `labels` et **non** sous `deploy.labels`,
  pour qu'elles se posent sur le **conteneur** : `deploy.labels` étiquette l'objet *service*, `labels`
  les conteneurs, et `docker compose up` comme `docker stack deploy` les y posent. Rien ne change pour
  la cible Compose -- Compose les applique comme avant, et ses propres étiquettes canoniques sont
  toujours là, simplement ce n'est plus elles que cette tâche lit.

- **Cela suppose toujours un nœud unique.** Sous un Swarm multi-nœuds, le nœud qui exécute cette tâche
  n'est pas forcément celui qui héberge le conteneur `librechat`, et ce rôle n'interroge pas l'API
  Swarm pour le savoir : il ne trouve alors rien et se saute proprement plutôt que d'agir sur le démon
  du mauvais nœud. Cela reste à faire le jour où la cible est un Swarm multi-nœuds.

La mécanique de création de compte a été vérifiée contre un vrai `docker compose up` de ces deux services
(création, ré-exécution idempotente, cas « compte déjà existant », promotion `ADMIN` idempotente), pas
seulement lue dans la documentation amont. Ce que ce `docker compose up` ne pouvait pas montrer, et ce
qui a coûté la correction ci-dessus, c'est précisément l'étiquette : sous Compose l'ancien filtre
fonctionne, et c'est sous Swarm qu'il ne trouve rien.
