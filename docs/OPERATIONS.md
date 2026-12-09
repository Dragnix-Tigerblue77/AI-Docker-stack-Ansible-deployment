<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

# Exploitation : migrations et points qui attendent la bascule Swarm

[README](../README.md) · [Services](SERVICES.md) · [Variables](VARIABLES.md) · [Passerelle](GATEWAY.md) · [Routage](ROUTING.md) · [Fournisseurs](PROVIDERS.md) · [Catalogue](CATALOG.md) · [Veille](DRIFT.md) · [LibreChat](LIBRECHAT.md) · [Open WebUI](OPEN_WEBUI.md) · [Claude Code](CLAUDE_CODE.md) · **Exploitation**

> [!WARNING]
> Ces procédures touchent des données : sauvegarder avant, et lire la procédure en entier avant de lancer la première commande.

## Sommaire

- [Un volume créé avant le rôle dédié de LiteLLM](#un-volume-créé-avant-le-rôle-dédié-de-litellm)
- [Monter PostgreSQL d'un majeur](#monter-postgresql-dun-majeur)
- [Importer une instance Open WebUI existante](#importer-une-instance-open-webui-existante)
- [Sortir la base d'Open WebUI du PostgreSQL de LiteLLM](#sortir-la-base-dopen-webui-du-postgresql-de-litellm)
- [Un point qui attend la bascule Swarm, et un qui ne l'attend plus](#un-point-qui-attend-la-bascule-swarm-et-un-qui-ne-lattend-plus)

## Un volume créé avant le rôle dédié de LiteLLM

> [!WARNING]
> L'image n'exécute `/docker-entrypoint-initdb.d/` que sur un répertoire de données **vide**. Sur un volume
> initialisé avant que LiteLLM cesse d'être le superutilisateur, rien ne change : le rôle de LiteLLM reste le superutilisateur d'amorçage,
> LiteLLM continue de fonctionner, et le rôle `Artificial_Intelligence_PostgreSQL_superuser` n'existe pas
> -- son mot de passe n'est lu nulle part. Rien ne casse, rien ne s'améliore. Si le contenu du volume ne
> compte pas, le supprimer et redéployer suffit.

Pour garder les données (clés virtuelles, comptes, consommation) :

```bash
# « litellm » est le défaut du rôle comme de la base : remplacer par les vôtres s'ils diffèrent.
# 1. Exporter, avec l'ancien superutilisateur -- le rôle de LiteLLM, sur le socket du conteneur
docker exec <conteneur postgres> pg_dump -U litellm --format=custom --no-owner --no-privileges litellm > litellm.dump
# 2. Arrêter le stack, puis supprimer SON volume PostgreSQL (docker volume ls pour son nom exact)
docker volume rm <volume PostgreSQL du stack>
# 3. Redéployer avec le rôle : l'initialisation crée le superutilisateur et le rôle de LiteLLM,
#    et LiteLLM migre une base vide
# 4. Arrêter LiteLLM (docker stop <conteneur litellm> sous Compose, docker service scale <stack>_litellm=0
#    sous Swarm), restaurer EN TANT QUE rôle de LiteLLM, qui possède ainsi tout ce qu'il restaure, puis
#    le relancer (docker start, ou scale à 1)
docker exec -i <conteneur postgres> pg_restore -U litellm -d litellm --clean --if-exists --no-owner --no-privileges --exit-on-error < litellm.dump
```

## Monter PostgreSQL d'un majeur

> [!WARNING]
> **Une migration, pas un changement de tag.** L'image est épinglée en dur dans le template
> (`postgres:18`), et le volume est monté là où l'image de ce majeur range ses données :
> `/var/lib/postgresql/data` jusqu'à 17, `/var/lib/postgresql` à partir de 18, où l'image officielle
> garde chaque cluster dans un sous-répertoire à son nom (`18/docker`). Les deux se changent ensemble,
> dans le même commit : laissé sur l'ancien chemin, 18 refuse de démarrer, même sur un volume vide.

Sur un volume qui porte déjà un cluster, le nouveau majeur le refuse aussi, à l'un comme à l'autre
chemin, et la politique `any` le relance en boucle : rien n'est perdu, rien ne démarre. Le passage :

```bash
# « litellm » est le défaut du rôle comme de la base : remplacer par les vôtres s'ils diffèrent.
# 1. Sous l'ancien majeur, LiteLLM arrêté pour que plus rien n'écrive (docker stop <conteneur litellm>
#    sous Compose, docker service scale <stack>_litellm=0 sous Swarm), exporter la base
docker exec <conteneur postgres> pg_dump -U litellm --format=custom --no-owner --no-privileges litellm > litellm.dump
# 2. Monter le tag de `postgres` dans le template (et le chemin du volume, si l'on franchit 18) ET
#    donner un nouveau nom à Artificial_Intelligence_PostgreSQL_data_Docker_volume_name : le nouveau
#    majeur initialise un volume vide, et l'ancien reste intact pour revenir en arrière
# 3. Redéployer avec le rôle -- LiteLLM migre une base vide --, l'arrêter de nouveau, restaurer,
#    puis le relancer (docker start, ou scale à 1)
docker exec -i <conteneur postgres> pg_restore -U litellm -d litellm --clean --if-exists --no-owner --no-privileges --exit-on-error < litellm.dump
# 4. Une fois le nouveau volume éprouvé, et seulement alors, supprimer l'ancien
docker volume rm <ancien volume PostgreSQL du stack>
```

`pg_upgrade` est l'autre voie, sur place et plus rapide sur une grosse base, mais il lui faut les
binaires des deux majeurs dans un même conteneur, ce que l'image officielle ne fournit pas ; pour une
base de cette taille, l'export est le plus simple des deux. Une tentative refusée, volume monté sur
`/var/lib/postgresql`, laisse un répertoire vide `18/docker` à la racine de l'ancien cluster : 17
redémarre dessus sans le voir.

## Importer une instance Open WebUI existante

Ce qui passe d'une ancienne instance à celle du stack : sa base (comptes, conversations, fichiers, bases de
connaissances, réglages), et les fichiers envoyés, sous `uploads/` de son répertoire de données. Ce qui ne passe
**pas** : ses vecteurs. Faits par l'embedding local d'Open WebUI, rangés par défaut dans son répertoire de données, ils
n'ont ni la dimension ni l'espace de `gemini-embedding-2`, et Qdrant part vide : chaque fichier est
**réindexé** à la fin, ce qui refait son extraction (par Docling s'il est déployé) et ses vecteurs.

> [!IMPORTANT]
> **Les réglages globaux de l'ancienne instance sont effacés** (étape 4). Open WebUI les range dans la table `config`
> de sa base, qu'il ne complète depuis les variables du rôle que pour les clés qui lui manquent : importés, l'ancienne
> connexion directe à Google, l'ancien embedding local, les anciens réglages de recherche web gagneraient sur le
> branchement du stack à la passerelle, à SearXNG et à Docling. Les comptes, les conversations, les fichiers et les
> bases de connaissances sont dans d'autres tables et passent tous : on se connecte avec son ancien compte. Ce qui avait
> été réglé à la main dans l'ancien panneau d'administration est à refaire dans le nouveau.

Ce qu'il faut avant de commencer : le stack déployé une fois avec `Artificial_Intelligence_Open_WebUI_enabled`, sur la
même machine que l'ancienne instance, la clé Gemini donnée, et l'ancienne base sur le même majeur de PostgreSQL ou un
plus ancien. Les commandes se lancent sur l'hôte, dans un répertoire où l'export peut être écrit.

```bash
# Les noms que l'ancien déploiement a choisis : ses conteneurs, le rôle et la base de son PostgreSQL, son volume de données.
ANCIEN_POSTGRES=<conteneur PostgreSQL de l'ancien Open WebUI>
ANCIEN_ROLE=<rôle PostgreSQL de l'ancien Open WebUI>
ANCIENNE_BASE=<base de l'ancien Open WebUI>
ANCIEN_VOLUME=<volume monté sur /app/backend/data par l'ancien Open WebUI>
# Ceux du stack, aux défauts du rôle : à changer seulement si l'appel du rôle les change.
PILE=Artificial_Intelligence
SUPERUTILISATEUR=postgres
ROLE_OPEN_WEBUI=open_webui
BASE_OPEN_WEBUI=open_webui
POSTGRES=$(docker ps -q --filter "label=artificial_intelligence.stack=$PILE" --filter label=artificial_intelligence.service=open_webui_postgres)
NOUVEAU_VOLUME=$(docker volume ls -q --filter name=_Open_WebUI_data)
echo "open_webui_postgres : $POSTGRES ; volume : $NOUVEAU_VOLUME"   # un identifiant et un nom, sinon s'arrêter là
```

**1. Arrêter les deux Open WebUI**, pour que plus rien n'écrive : l'ancien (`docker stop <son conteneur>` sous Compose,
`docker service scale <son service>=0` sous Swarm) et celui du stack :

```bash
# Sous Compose
docker stop "$(docker ps -q --filter "label=artificial_intelligence.stack=$PILE" --filter label=artificial_intelligence.service=open_webui)"
# Sous Swarm : la commande rend la main avant que le conteneur soit arrêté, d'où l'attente
docker service scale "${PILE}_open_webui=0" >/dev/null && until [ -z "$(docker ps -q --filter "label=artificial_intelligence.stack=$PILE" --filter label=artificial_intelligence.service=open_webui)" ]; do sleep 1; done
```

**2. Exporter l'ancienne base**, avec son propre rôle :

```bash
docker exec "$ANCIEN_POSTGRES" pg_dump -U "$ANCIEN_ROLE" --format=custom --no-owner --no-privileges "$ANCIENNE_BASE" > open_webui.dump
ls -l open_webui.dump
```

**3. Repartir d'une base vide**, sur le PostgreSQL d'Open WebUI, et la donner à son rôle :

```bash
docker exec "$POSTGRES" psql -U "$SUPERUTILISATEUR" -d postgres -v ON_ERROR_STOP=1 -c "DROP DATABASE \"$BASE_OPEN_WEBUI\"" -c "CREATE DATABASE \"$BASE_OPEN_WEBUI\" OWNER \"$ROLE_OPEN_WEBUI\""
```

**4. Restaurer en tant que rôle d'Open WebUI**, qui possède ainsi tout ce qu'il restaure, puis effacer les réglages
importés :

```bash
docker exec -i "$POSTGRES" pg_restore -U "$ROLE_OPEN_WEBUI" -d "$BASE_OPEN_WEBUI" --no-owner --no-privileges --exit-on-error < open_webui.dump && echo restauré
```

Puis **effacer les réglages globaux importés**, avant le premier démarrage d'Open WebUI sur cette base. Ancienne ou
récente, la table s'appelle `config` : une version d'Open WebUI d'avant ses réglages par clé y tient un seul document,
que la migration du premier démarrage éclaterait en une ligne par réglage ; une version récente y tient déjà ces lignes.
Vidée, elle est remplie au démarrage depuis les variables du rôle :

```bash
docker exec "$POSTGRES" psql -U "$ROLE_OPEN_WEBUI" -d "$BASE_OPEN_WEBUI" -v ON_ERROR_STOP=1 -c 'DELETE FROM config'
```

> [!NOTE]
> La procédure suppose des vecteurs qui ne sont pas dans PostgreSQL : ceux d'Open WebUI vont par défaut dans son répertoire
> de données. Une ancienne instance réglée sur `VECTOR_DB=pgvector` a l'extension `vector` dans son export, que le rôle
> d'Open WebUI ne peut pas créer, et la restauration s'arrête sur elle : ce cas n'est ni couvert ni essayé ici.

**5. Copier les fichiers envoyés** d'un volume à l'autre, par un conteneur jetable de l'image d'Open WebUI ; le nombre
affiché est celui des fichiers copiés :

```bash
docker run --rm -v "$ANCIEN_VOLUME":/ancien:ro -v "$NOUVEAU_VOLUME":/nouveau --entrypoint sh ghcr.io/open-webui/open-webui \
  -c 'mkdir -p /nouveau/uploads && cp -a /ancien/uploads/. /nouveau/uploads/ && ls /nouveau/uploads | wc -l'
```

Chaque fichier est enregistré dans la base sous son chemin dans le conteneur, `/app/backend/data/uploads/…`, que le
volume du stack monte au même endroit : rien n'est à réécrire.

**6. Relancer Open WebUI** (`docker start <son conteneur>` sous Compose, `docker service scale "${PILE}_open_webui=1"`
sous Swarm) : il migre la base importée jusqu'à sa version, écrit ses réglages depuis les variables du rôle, puis
devient `healthy`. Vérifier ce qui est passé (le dernier nombre est celui des réglages qu'il vient d'écrire) :

```bash
docker exec "$POSTGRES" psql -U "$ROLE_OPEN_WEBUI" -d "$BASE_OPEN_WEBUI" -Atc 'SELECT (SELECT count(*) FROM "user") AS comptes, (SELECT count(*) FROM chat) AS conversations, (SELECT count(*) FROM file) AS fichiers, (SELECT count(*) FROM knowledge) AS connaissances, (SELECT count(*) FROM config) AS reglages'
```

**7. Réindexer chaque fichier**, en administrateur, par l'API d'Open WebUI (`POST /api/v1/retrieval/process/file`). La
commande demande l'adresse de connexion et le mot de passe d'un administrateur de l'ancienne instance, sans les
afficher ni les écrire nulle part, et range le résultat dans `reindexation.log`, une ligne par fichier :

```bash
OPEN_WEBUI=$(docker ps -q --filter "label=artificial_intelligence.stack=$PILE" --filter label=artificial_intelligence.service=open_webui)
read -rp "Adresse de connexion d'un administrateur d'Open WebUI : " COURRIEL
read -rsp "Son mot de passe : " MOT_DE_PASSE; echo
{ printf '%s\n%s\n' "$COURRIEL" "$MOT_DE_PASSE"
  docker exec "$POSTGRES" psql -U "$ROLE_OPEN_WEBUI" -d "$BASE_OPEN_WEBUI" -Atc 'SELECT id FROM file ORDER BY created_at'
} | docker exec -i "$OPEN_WEBUI" python3 -c '
import json, sys, urllib.error, urllib.request
email, password, *files = sys.stdin.read().splitlines()
def call(path, body, token=None):
    headers = {"Content-Type": "application/json"} | ({"Authorization": "Bearer " + token} if token else {})
    request = urllib.request.Request("http://127.0.0.1:8080" + path, data=json.dumps(body).encode(), headers=headers)
    with urllib.request.urlopen(request, timeout=3600) as response:
        return json.load(response)
token = call("/api/v1/auths/signin", {"email": email, "password": password})["token"]
for file_id in filter(None, files):
    try:
        call("/api/v1/retrieval/process/file", {"file_id": file_id}, token)
        print("200", file_id, flush=True)
    except urllib.error.HTTPError as error:
        print(error.code, file_id, error.read().decode()[:300], flush=True)
' > reindexation.log
echo "Fichiers réindexés : $(grep -c '^200 ' reindexation.log)"; grep -v '^200 ' reindexation.log
```

Un fichier en échec y figure avec la réponse d'Open WebUI : une image ou un son sans texte à extraire, le plus
souvent, ou un quota de l'embedding atteint, auquel cas relancer la même commande plus tard réindexe tout de
nouveau sans rien dupliquer. Une **base de connaissances** se réindexe à part, depuis le panneau d'administration
(*Réglages*, *Documents*, réindexer les bases de connaissances).

**8. Garder l'ancienne instance arrêtée** le temps de vérifier, dans le navigateur, une ancienne conversation et une
question posée sur un de ses fichiers. La supprimer, son volume et sa base compris, est une décision à part, qui ne
se défait pas.

## Sortir la base d'Open WebUI du PostgreSQL de LiteLLM

Une version du rôle rangeait la base d'Open WebUI dans le PostgreSQL de LiteLLM. Elle a désormais le sien,
`open_webui_postgres`, avec son volume et son réseau : un serveur partagé liait le majeur, les mises à jour, les pannes,
la mémoire et les sauvegardes des deux applications. Redéployer avec la version actuelle donne à Open WebUI un serveur
**vide**, et cette procédure y recopie sa base, une fois. Ses fichiers envoyés, dans son volume de données, et ses
vecteurs, dans Qdrant, ne bougent pas : rien d'autre n'est à copier ni à réindexer, et ses réglages sont ceux du stack.

> [!WARNING]
> Entre le redéploiement (étape 3) et la restauration (étape 5), Open WebUI tourne sur une base vide, où **le premier
> compte créé devient administrateur**, inscriptions fermées ou non. Sous Swarm, le garde de l'étape 3 le ramène à zéro
> dès que le déploiement lui donne son nouveau serveur, avant qu'il réponde. Sous Compose, le déploiement attend
> qu'Open WebUI soit sain, ce qu'un garde ferait échouer : la fenêtre va de ce moment à son arrêt, et les étapes 3 à 5
> s'enchaînent sans attendre.

```bash
# Aux défauts du rôle : à changer seulement si l'appel du rôle les change. Les deux PostgreSQL ont par défaut le même
# superutilisateur.
PILE=Artificial_Intelligence
SUPERUTILISATEUR=postgres
ROLE_OPEN_WEBUI=open_webui
BASE_OPEN_WEBUI=open_webui
```

**1. Arrêter Open WebUI**, encore sous l'ancienne version du rôle, pour que plus rien n'écrive :

```bash
# Sous Compose
docker stop "$(docker ps -q --filter "label=artificial_intelligence.stack=$PILE" --filter label=artificial_intelligence.service=open_webui)"
# Sous Swarm : la commande rend la main avant que le conteneur soit arrêté, d'où l'attente
docker service scale "${PILE}_open_webui=0" >/dev/null && until [ -z "$(docker ps -q --filter "label=artificial_intelligence.stack=$PILE" --filter label=artificial_intelligence.service=open_webui)" ]; do sleep 1; done
```

**2. Exporter sa base** du PostgreSQL de LiteLLM, que l'ancienne version étiquetait `postgres` tant qu'Open WebUI
était déployé, avec le rôle d'Open WebUI :

```bash
ANCIEN_POSTGRES=$(docker ps -q --filter "label=artificial_intelligence.stack=$PILE" --filter label=artificial_intelligence.service=postgres)
docker exec "$ANCIEN_POSTGRES" pg_dump -U "$ROLE_OPEN_WEBUI" --format=custom --no-owner --no-privileges "$BASE_OPEN_WEBUI" > open_webui.dump
ls -l open_webui.dump
```

**3. Redéployer avec la version actuelle du rôle** : `open_webui_postgres` s'initialise sur son volume vide, et Open
WebUI y démarre. Sous Swarm, lancer d'abord, dans un second terminal, ce garde : chaque seconde, une fois que le
déploiement a donné à Open WebUI son nouveau serveur, il le ramène à zéro et tue son conteneur, qui ignore l'arrêt
pendant son démarrage. Il tient aussi quand le déployeur supprime et recrée la pile, et le déploiement qui attend ses
services aboutit quand même. Il ne s'arrête que par Ctrl-C, à l'étape 6.

```bash
PILE=Artificial_Intelligence   # le même qu'en tête de la procédure : ce terminal ne le connaît pas
while :; do
  if docker service inspect "${PILE}_open_webui" --format '{{json .Spec.TaskTemplate.ContainerSpec.Env}}' 2>/dev/null | grep -q '@open_webui_postgres:5432/'; then
    if [ "$(docker service inspect "${PILE}_open_webui" --format '{{.Spec.Mode.Replicated.Replicas}}')" != 0 ]; then
      docker service scale -d "${PILE}_open_webui=0" >/dev/null && echo "Open WebUI ramené à zéro à $(date +%T)"
    fi
    K=$(docker ps -q --filter "label=artificial_intelligence.stack=$PILE" --filter label=artificial_intelligence.service=open_webui)
    if [ -n "$K" ]; then
      echo "$K" | xargs docker kill >/dev/null && echo "Open WebUI tué à $(date +%T)"
    fi
  fi
  sleep 1
done
```

Sous Compose, arrêter Open WebUI dès la fin du déploiement (commande de l'étape 1). Puis trouver son PostgreSQL :

```bash
POSTGRES=$(docker ps -q --filter "label=artificial_intelligence.stack=$PILE" --filter label=artificial_intelligence.service=open_webui_postgres)
echo "open_webui_postgres : $POSTGRES"   # un identifiant, sinon s'arrêter là
```

**4. Repartir d'une base vide**, qui appartient au rôle d'Open WebUI :

```bash
docker exec "$POSTGRES" psql -U "$SUPERUTILISATEUR" -d postgres -v ON_ERROR_STOP=1 -c "DROP DATABASE \"$BASE_OPEN_WEBUI\"" -c "CREATE DATABASE \"$BASE_OPEN_WEBUI\" OWNER \"$ROLE_OPEN_WEBUI\""
```

**5. Restaurer en tant que rôle d'Open WebUI**, qui possède ainsi tout ce qu'il restaure :

```bash
docker exec -i "$POSTGRES" pg_restore -U "$ROLE_OPEN_WEBUI" -d "$BASE_OPEN_WEBUI" --no-owner --no-privileges --exit-on-error < open_webui.dump && echo restauré
```

**6. Relancer Open WebUI** (`docker start <son conteneur>` sous Compose ; sous Swarm, arrêter le garde par Ctrl-C, puis
`docker service scale "${PILE}_open_webui=1"`), puis vérifier ce qui est passé :

```bash
docker exec "$POSTGRES" psql -U "$ROLE_OPEN_WEBUI" -d "$BASE_OPEN_WEBUI" -Atc 'SELECT (SELECT count(*) FROM "user") AS comptes, (SELECT count(*) FROM chat) AS conversations, (SELECT count(*) FROM file) AS fichiers, (SELECT count(*) FROM knowledge) AS connaissances'
```

**7. Garder l'ancienne base** le temps de vérifier, dans le navigateur, une ancienne conversation et une question posée
sur un de ses fichiers. Supprimer du PostgreSQL de LiteLLM la base et le rôle d'Open WebUI (`DROP DATABASE`, puis
`DROP ROLE`, en superutilisateur) est une décision à part, qui ne se défait pas.

## Un point qui attend la bascule Swarm, et un qui ne l'attend plus

L'interpolation par Ansible plutôt que par un `.env` a réglé le premier problème d'elle-même : rendre
le fichier compose est le travail d'Ansible, pas de l'orchestrateur, donc la bascule Compose → Swarm ne
change rien à la façon dont les secrets y arrivent.

Ce qui reste à traiter à ce moment-là : **LiteLLM lit `os.environ/…`** pour sa clé maîtresse et son URL
de base, valeurs que le compose lui passe en clair via `environment:`. Swarm sait faire pareil, à
l'identique -- ce n'est donc pas un blocage -- mais le jour de la bascule est le bon moment pour se
demander si les secrets natifs de Swarm ne valent pas mieux que des variables en clair dans le fichier
rendu, question que Compose ne se pose de toute façon pas.

`depends_on` relève d'un registre voisin, et il s'écrit **sous sa forme courte**, une simple liste de
services. Compose démarre ces services d'abord, sans attendre qu'ils soient sains ; `docker stack deploy`
accepte la liste et l'ignore. La forme longue (`condition: service_healthy`), qui ferait attendre Compose,
n'est pas ignorée par Swarm, contrairement à ce que ce paragraphe affirmait jusqu'à sa correction : docker/cli
valide le fichier contre son propre schéma, où `depends_on` est une liste de chaînes, et **refuse le
fichier entier** (`services.litellm.depends_on must be a list`) avant même de parler au démon.
`check_compose_template.py` refuse donc toute autre forme que la liste.

LiteLLM doit ainsi tolérer une base pas encore prête, sous les deux déployeurs, et c'est la politique de
redémarrage `any` qui rattrape le cas -- pas l'ordre de démarrage. Mesuré avec une base retenue 45 s :
le premier démarrage de LiteLLM échoue (`Application startup failed. Exiting.`), le conteneur est relancé
une fois, et le second devient sain. Ce que la relance ne rattrape pas : LiteLLM poursuit son démarrage
quand ses migrations échouent (`Database migration failed but continuing startup`), donc une base qui
se met à répondre entre cet échec et la connexion de démarrage le laisse tourner sur un schéma non
migré. C'est `ENFORCE_PRISMA_MIGRATION_CHECK` qui ferme cette fenêtre, sujet traité à part.

**La sonde de santé de `postgres` passe par TCP, sur le port de `DATABASE_URL`, et pas par le socket
Unix.** Au premier démarrage, l'image initialise le volume sur un serveur temporaire qui
n'écoute que sur le socket ; une sonde par socket le déclarait sain alors que le port 5432 refusait
encore tout autre conteneur -- mesuré : `healthy` à 5 s, port ouvert à 21 s sur une initialisation
tenue ouverte 20 s. Une porte `service_healthy` ne vaut que ce que vaut la sonde, et la sonde ne
sert pas qu'à cette porte : c'est elle que lisent `docker compose ps`, `docker compose up --wait`,
et sous Swarm l'état des tâches et la surveillance d'une mise à jour. Le prix est qu'elle échoue
pendant toute l'initialisation : environ 35 s de marge avant `unhealthy` (`start_period` puis
`retries` × `interval`), contre une à deux secondes mesurées pour un premier démarrage ordinaire.
