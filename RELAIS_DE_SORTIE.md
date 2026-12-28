<!--
SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
SPDX-License-Identifier: AGPL-3.0-only
-->

# Le relais de sortie

Ce document dit ce qu'est le relais `egress_relay`, pourquoi il existe, comment il fonctionne, ce qu'il fait de chaque requête, ce que font les adresses de sortie secondaires qu'on peut lui donner, pourquoi chaque réglage de son nginx est ce qu'il est, et comment le tester après un déploiement. Il est tenu à la main. Une partie de ses affirmations est tenue à la configuration par `.github/scripts/check_compose_template.py`, qui rend le gabarit `templates/egress_relay.conf.j2` dans ses formes (sans sortie secondaire, avec une, avec deux, et sur un nœud de sortie) et échoue sinon : le relais a un emplacement par source, retire l'en-tête `Authorization` vers OVHcloud, vérifie les certificats à une profondeur qui accepte les deux intermédiaires de la chaîne d'OVHcloud, attend au moins aussi longtemps que le routeur de LiteLLM, et, avec des sorties secondaires, lit chaque corps en entier, renvoie un refus `429` de chaque source par un seul `error_page` vers un emplacement nommé qui n'intercepte rien, et confie la requête à un groupe `upstream` qui liste chaque sortie une fois, dans l'ordre, sur son port, sans jamais l'écarter (`max_fails=0`), résolue pendant que nginx tourne (`resolve`), et qui passe à la suivante sur une erreur, un délai dépassé et chaque code que la source renvoie, un `POST` compris (`non_idempotent`). Le reste est du texte qu'une personne relit.

Le relais s'appelait `ovhcloud_relay` et ne servait qu'OVHcloud ; il sert désormais les trois sources sans clé dont la limite gratuite est comptée par adresse publique.

## En une phrase

Le relais est un nginx posé entre LiteLLM et trois sources sans clé, OVHcloud AI Endpoints, Kilo Gateway et l'OmniRoute du stack : il retire l'en-tête `Authorization` qu'OVHcloud refuse, et, si d'autres machines, chacune avec sa propre adresse publique, lui sont données, il renvoie par elles, chacune au plus une fois, une requête qu'une de ces sources a refusée pour quota.

## Pourquoi il existe

### OVHcloud refuse tout en-tête `Authorization`

Le point d'accès d'OVHcloud (`https://oai.endpoints.kepler.ai.cloud.ovh.net/v1`, compatible OpenAI) sert des modèles gratuits sans clé, mais seulement dans un cas précis :

| Requête | Réponse d'OVHcloud |
|---|---|
| Aucun en-tête `Authorization` | `200` |
| `Authorization:` présent mais vide | `400`, « invalid HTTP header (authorization) » |
| `Authorization: Bearer <un jeton factice>` | `403` |

LiteLLM ne sait pas ne pas en envoyer. Ce qui a été essayé, avec la version déployée :

| Essai dans LiteLLM | Résultat |
|---|---|
| `extra_headers: {"Authorization": ""}` | `400`, l'en-tête vide part tel quel |
| `extra_headers: {"Authorization": None}` | erreur de validation pydantic, avant tout appel |
| une `api_key` factice seule | `403` |

Chez Kilo Gateway, l'en-tête vide suffit : c'est la forme que le gabarit lui donne, et le relais le transmet tel quel. Chez OVHcloud, rien de ce que LiteLLM sait écrire n'arrive sans en-tête. Un nginx, lui, ne transmet pas un en-tête réglé sur la chaîne vide.

### Les limites gratuites sont comptées par adresse publique

| Source | Limite sans clé | Où elle est lue |
|---|---|---|
| OVHcloud AI Endpoints | 2 requêtes par minute, par adresse IP et par modèle | observée le 2026-11-22, voir [plus bas](#les-limites-dovhcloud-mesurées-et-pourquoi-on-ne-lit-pas-ses-en-têtes) |
| Kilo Gateway | 200 requêtes par heure, par adresse IP | [`docs/PROVIDERS.md`](docs/PROVIDERS.md) |
| OmniRoute, `cfp` (AI Playground de Cloudflare) et `ddgw` (Duck.ai) | non publiées, comptées chez Cloudflare et DuckDuckGo par l'adresse qui les appelle | [`docs/GATEWAY.md`](docs/GATEWAY.md#omniroute----le-repli-gratuit-et-sans-clé) |

Toute la maison sort par l'adresse de la machine qui porte le stack, donc par un seul compteur. Une seconde machine avec une autre adresse publique en offre un second : le relais est l'endroit où une requête refusée par le premier peut être envoyée au second, sans que LiteLLM, ses cascades ou son catalogue n'en sachent rien.

## Comment il fonctionne

```mermaid
flowchart LR
    C["Client<br/>LibreChat, l'agent Claude Code, une clé virtuelle"]
    L["LiteLLM<br/>routeurs et cascades"]
    R["egress_relay<br/>nginx sans privilèges, port 8080"]
    O["OVHcloud AI Endpoints"]
    K["Kilo Gateway"]
    M["omniroute"]
    subgraph N["nœuds de sortie secondaires (facultatifs), chacun essayé au plus une fois<br/>chacun sa propre adresse publique, joints par un réseau privé"]
        NR["egress_relay"]
        NM["omniroute"]
    end
    C -->|"requête et clé virtuelle"| L
    L -->|"http, réseau interne<br/>/ovhcloud/v1, /kilo/api/v1, /omniroute/v1"| R
    R -->|"https, sans Authorization"| O
    R -->|"https"| K
    R -->|"http, réseau interne"| M
    R -.->|"après un 429 : la même requête, d'un nœud à l'autre"| NR
    R -.->|"après un 429 d'OmniRoute"| NM
    NR -->|"https"| O
    NR -->|"https"| K
```

Chaque source est sous un préfixe, que l'`api_base` de ses entrées dans `LiteLLM_config.yaml.j2` nomme :

| Source | `api_base` des entrées | Ce que le relais appelle | `Authorization` |
|---|---|---|---|
| OVHcloud AI Endpoints | `http://egress_relay:8080/ovhcloud/v1` | `https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/...` | **retiré** |
| Kilo Gateway | `http://egress_relay:8080/kilo/api/v1` | `https://ai-gateway.kilo.ai/api/v1/...` | transmis (les entrées l'envoient vide) |
| OmniRoute | `http://egress_relay:8080/omniroute/v1` | `http://omniroute:20128/v1/...` | transmis (le marqueur littéral des entrées) |

Le préfixe est retiré, le reste du chemin et la chaîne de requête partent tels quels, sans rien décoder. Le relais ne regarde pas ce qu'il transmet : conversation, embeddings, transcription, synthèse vocale, images, corps multipart compris, et une réponse binaire ou en flux passe morceau par morceau. Il n'est atteint que par LiteLLM, sous le nom de son service, sur le réseau interne du stack : aucun port publié, aucune étiquette de reverse proxy. Le tableau de bord d'OmniRoute garde son port publié, comme avant ; c'est son API que LiteLLM appelle désormais par le relais.

`check_compose_template.py` refuse une entrée qui nomme encore l'adresse propre d'une des trois sources : passée à côté du relais, elle n'aurait jamais de seconde chance, et OVHcloud la refuserait de toute façon.

### Ce que le relais garde, retire et refuse

| | Ce qu'il en fait |
|---|---|
| Le chemin sous le préfixe et la chaîne de requête | **gardés**, tels quels |
| Le corps de la requête, JSON ou multipart | **gardé**, jusqu'à 64 Mo ; sans sortie secondaire il part à mesure qu'il arrive, avec elles il est lu en entier d'abord (voir plus bas) |
| La réponse, flux compris | **gardée**, morceau par morceau, sans attendre qu'elle soit complète |
| `Authorization` | **retiré** vers OVHcloud, à chaque essai ; transmis vers Kilo et OmniRoute |
| `Host` | celui de l'adresse appelée : le nom d'OVHcloud ou de Kilo, que leur certificat et leur routage attendent |
| `Connection` | **vidé**, pour que la connexion vers la source soit réutilisée |
| Les autres en-têtes de la requête (`Content-Type`, `User-Agent`, etc.) | gardés |
| `X-Forwarded-For` et ses semblables | **jamais ajoutés** : la source ne voit que l'adresse de sortie de la machine |
| `/healthz` | **répondu par le relais lui-même** (`200 ok`), sans appeler aucune source |
| Un préfixe sans barre finale (`/ovhcloud/v1`), un préfixe inconnu, tout autre chemin | **refusés** : `404` |
| Un corps de plus de 64 Mo | **refusé** : `413` |
| Une source injoignable | échec après 10 s, que le routeur de LiteLLM traite comme celui de n'importe quel membre |

## Les adresses de sortie secondaires

### Ce qu'elles font

Avec `Artificial_Intelligence_secondary_egresses` donnée, une liste de nœuds de sortie secondaires, chacun sur une machine qui a sa propre adresse publique, une requête qu'une source refuse pour quota depuis la maison repart par ces nœuds, **chacun au plus une fois**, jusqu'à ce que l'un la serve. Chaque adresse ajoute son propre quota. L'emplacement de chaque source intercepte un `429` de sa source (`proxy_intercept_errors on; error_page 429 = @<source>_egress;`) et envoie **la même requête**, corps compris, à un emplacement nommé, qui la confie à un groupe `upstream` où figure chaque nœud. Le groupe passe d'un nœud au suivant de lui-même, sans nouveau renvoi interne (`proxy_next_upstream error timeout http_429 non_idempotent;`) : une requête ne fait qu'**un** renvoi interne quel que soit le nombre de nœuds, et la liste n'a pas de longueur maximale.

```mermaid
flowchart LR
    S["la source,<br/>depuis la maison"] -->|"429"| G["le groupe des nœuds"]
    G -->|"429, erreur ou délai dépassé :<br/>un autre nœud, pas encore essayé"| G
    S -->|"toute autre réponse"| L["LiteLLM"]
    G -->|"la réponse du nœud qui sert,<br/>ou celle du dernier essayé"| L
```

> [!NOTE]
> **L'ordre des nœuds tourne d'une requête à l'autre.** La maison est toujours essayée la première. Ensuite, un groupe `upstream` prend ses serveurs à tour de rôle (*round-robin*) : la première requête refusée part d'abord par la sortie 1, la suivante d'abord par la sortie 2, et ainsi de suite, chaque requête essayant chaque nœud au plus une fois. L'ordre de la liste est celui des serveurs du groupe, pas un ordre de priorité. Le quota de chaque adresse s'use ainsi à peu près également.

Chaque nœud figure dans deux groupes, à son `address`, sur le port que l'entrée nomme ou, à défaut, sur celui de la variable commune :

| Source | Groupe | Où part la requête refusée |
|---|---|---|
| OVHcloud | `egress_relays` | le relais du nœud, `http://<address>:<relay_port, ou Artificial_Intelligence_secondary_egress_relay_port>/ovhcloud/v1/...`, qui retire à son tour l'en-tête et appelle OVHcloud depuis sa propre adresse |
| Kilo | `egress_relays` | le relais du nœud, `http://<address>:<port du relais>/kilo/api/v1/...` |
| OmniRoute | `egress_omniroutes` | l'OmniRoute du nœud, `http://<address>:<OmniRoute_port, ou Artificial_Intelligence_secondary_egress_OmniRoute_port>/v1/...` |

OVHcloud et Kilo partagent le groupe des relais, puisqu'ils partent vers le même port avec le chemin reçu, préfixe compris, et que le relais du nœud choisit la source par ce préfixe : le tour de rôle est donc commun à ces deux sources.

La réponse du nœud qui sert, ou celle du dernier essayé quand tous refusent, est celle que LiteLLM reçoit. Un `429` du dernier remonte tel quel, et la cascade passe au membre suivant, comme sans sortie secondaire. Seul un `429` de la source fait partir la requête vers les nœuds, et pour OmniRoute un `502` aussi (voir [`cfp` en flux](#cfp-en-flux--un-502-domniroute-part-aussi-au-nœud)) ; d'un nœud à l'autre, ce sont les mêmes codes, plus une erreur de connexion ou un délai dépassé. Un `400`, un `401`, un autre `5xx` arrêtent les essais et sont rendus tels quels, puisqu'une autre adresse n'y changerait rien. **Un nœud injoignable est sauté**, pour les trois sources : un refus de connexion, ou 5 s sans connexion, fait passer au nœud suivant ; si c'était le dernier à essayer, le relais rend `502`. Le relais d'un nœud n'a pas de seconde chance à lui : c'est le relais du stack qui appelle chaque nœud.

`max_fails=0` : un nœud qui vient de refuser une requête, ou d'être injoignable, est essayé de nouveau pour la suivante, puisque c'est le seul moyen de savoir qu'il est revenu. `proxy_next_upstream_tries 0` ne borne pas le nombre d'essais : un groupe n'essaie jamais deux fois le même serveur pour une requête, et s'arrête quand il les a tous essayés. `proxy_next_upstream_timeout` reste à son défaut, sans limite : chaque essai est déjà borné par ses propres délais, et LiteLLM, qui attend moins longtemps que le relais, abandonne de lui-même.

Le nom d'un nœud est résolu **pendant que nginx tourne**, par le DNS intégré de Docker et en IPv4 seulement (`server <nom>:<port> max_fails=0 resolve;`, dans un groupe doté d'une `zone`, ce que demande `resolve`) : un nom qui ne se résout pas n'empêche pas le relais de démarrer, le nœud est seulement sauté jusqu'à ce qu'il se résolve, et un changement d'adresse est suivi sans redémarrer. Sans `resolve`, nginx résoudrait chaque nom une fois, au démarrage, et refuserait de démarrer sur un seul nom inconnu. Un nœud qui n'a qu'une adresse IPv6 se donne par cette adresse. Le DNS intégré de Docker transmet aux résolveurs de l'hôte, mais ne lit pas son `/etc/hosts`.

Rien d'autre ne change : ni le `model_list`, ni les cascades, ni le catalogue, ni les chiffres de `.github/LiteLLM_free_quotas.yaml`. Pour LiteLLM, une source qui avait refusé a simplement répondu. `check_compose_template.py` rend le stack avec et sans sorties secondaires et exige que seul le `tmpfs` du relais diffère ; il rend le relais avec deux nœuds, l'un sur des ports donnés et l'autre sur les défauts, et exige chaque nœud, dans l'ordre et sur son port, dans le groupe de chaque source, un seul `error_page` vers l'emplacement nommé, et cet emplacement sans interception.

### Ce qu'elles coûtent

| | |
|---|---|
| Le corps est lu en entier avant de partir | Sinon il serait consommé par le premier essai et ne pourrait pas être renvoyé. Il est lu une fois, et chaque essai renvoie le même. Jusqu'à 1 Mio il reste en mémoire ; au-delà il est écrit dans `/tmp`, le `tmpfs` du conteneur, que le gabarit passe alors de 16 Mio à 256 Mio (quatre corps de 64 Mo à la fois). Un `tmpfs` ne prend de mémoire que pour ce qui y est écrit. Le premier octet part vers la source une fois le corps reçu : quelques millisecondes sur le réseau interne. |
| Chaque refus coûte un aller-retour de plus | La requête refusée est envoyée de nouveau à travers le réseau privé, puis vers la source depuis le nœud, une fois par nœud essayé. |
| Le relais dépend d'autres machines | Une machine éteinte ne casse rien : elle échoue vite, par un refus de connexion ou après 5 s, et le relais passe au nœud suivant ; un nom qui ne se résout pas est sauté de même. |

### Le nœud de sortie secondaire

C'est ce rôle, appelé sur une autre machine avec `Artificial_Intelligence_secondary_egress_node: true`. Il ne déploie que deux services, sous la pile `Artificial_Intelligence_secondary_egress_node_Docker_stack_name` (par défaut `Artificial_Intelligence_secondary_egress`, avec un réseau `internal` et une configuration `relay_config-<somme>`, courts parce que Swarm refuse un nom de plus de 63 caractères, préfixe de la pile compris), par le même déployeur que le stack complet (Compose par défaut, ou le rôle que nomme `Artificial_Intelligence_Docker_stack_deployment_role_name`) :

| Service | Port publié | Ce qu'il est |
|---|---|---|
| `omniroute` | `Artificial_Intelligence_secondary_egress_OmniRoute_port` (par défaut `20128`), vers `20128` | le même bloc que celui du stack, même image `diegosouzapw/omniroute:latest-web`, même volume de données |
| `egress_relay` | `Artificial_Intelligence_secondary_egress_relay_port` (par défaut `8080`), vers `8080` | le même relais, rendu du même gabarit, avec OVHcloud et Kilo sous les mêmes préfixes, sans emplacement OmniRoute et sans seconde chance |

Le nœud ne génère qu'un secret, le mot de passe du tableau de bord d'OmniRoute (`Artificial_Intelligence_OmniRoute_dashboard_password`), s'il n'est pas donné ; il ne rend aucune configuration de LiteLLM et n'appelle aucune API après le déploiement. Il vérifie ses paramètres avant de rien changer, et refuse un nœud à qui l'on donnerait aussi une liste de sorties secondaires.

> [!IMPORTANT]
> **Les deux ports du nœud ne demandent aucune clé** : le relais transmet ce qu'on lui envoie, et l'OmniRoute du stack tourne avec `REQUIRE_API_KEY=false`. Ils s'ouvrent **à la seule machine du stack**, par le réseau privé qui les relie, jamais à Internet. Un port publié par Docker passe devant un pare-feu d'hôte comme `ufw`, qui ne le voit pas : la restriction se pose dans la chaîne `DOCKER-USER` d'`iptables`, ou dans le pare-feu du fournisseur de la machine. Le port d'OmniRoute sert aussi son tableau de bord, que protège le mot de passe ci-dessus.

### Ce que l'appelant fait

1. Sur chaque autre machine, appeler le rôle avec `Artificial_Intelligence_secondary_egress_node: true` (et, s'il le souhaite, d'autres ports que les défauts).
2. Ouvrir ses deux ports à la machine du stack seule, comme dit plus haut.
3. Sur le stack complet, donner `Artificial_Intelligence_secondary_egresses`, une entrée par nœud : son `address`, l'adresse IP ou le nom auquel la machine du stack le joint, sans schéma, port ni chemin, et, s'il ne publie pas les ports par défaut, son `relay_port` et son `OmniRoute_port`, les mêmes que ceux donnés au nœud. Puis redéployer : la configuration du relais change, son nom de configuration Docker aussi, et le conteneur est remplacé.

```yaml
Artificial_Intelligence_secondary_egresses:
  - address: <adresse de la sortie 1>
  - address: <adresse de la sortie 2>
    relay_port: 18080
    OmniRoute_port: 30128
```

### `cfp` en flux : un `502` d'OmniRoute part aussi au nœud

**Lu, pas exécuté** (code d'OmniRoute au commit `470d49b1c53dc8670a655522e9acef2e5e69854c`, lu le 2026-12-15). Quand le Playground de Cloudflare refuse pour quota, son exécuteur dans OmniRoute en fait :

- **sans flux**, une réponse HTTP `429` dès que le texte de l'erreur parle de débit, de limite ou de quota : le relais la voit et renvoie la requête aux nœuds ;
- **en flux**, un unique morceau SSE d'erreur (`error.code: "HTTP_429"`), sans `choices`. La porte de disponibilité du flux d'OmniRoute (`open-sse/utils/streamReadiness.ts`) ne compte pas ce morceau comme une réponse prête ; le flux finit sans contenu, OmniRoute le classe en `STREAM_EARLY_EOF` et répond **HTTP `502`**, après un seul nouvel essai sur la même connexion, sans mettre la connexion en refroidissement. Le relais voit donc un `502`, et non un `429`. C'est pourquoi, pour OmniRoute seul, **un `502` est renvoyé aux nœuds comme un `429`** : le but est d'épuiser chaque quota gratuit, et un refus de `cfp` en flux en est un. Le prix : une vraie panne d'OmniRoute (un fournisseur en erreur, un flux vide pour une autre raison) est elle aussi essayée de nouveau par chaque nœud, un aller-retour de plus par nœud avant que la cascade passe au membre suivant. Que ce `502` soit bien celui que reçoit le relais pour un refus en flux est **lu, pas exécuté**.

## Les réglages de nginx, un par un

Le gabarit est `templates/egress_relay.conf.j2`, rendu par le rôle et monté sur le `default.conf` de l'image. Le nom de sa configuration Docker porte le début de sa somme SHA-1, de sorte qu'un changement remplace le conteneur.

| Réglage | Pourquoi |
|---|---|
| `proxy_set_header Authorization ""` sur `/ovhcloud/v1/` et `@ovhcloud_egress` | nginx ne transmet pas un en-tête dont la valeur est la chaîne vide : c'est ainsi qu'on en retire un, et c'est ce qu'OVHcloud demande. Posé aussi sur les essais par les nœuds, et le relais du nœud le retire encore. |
| `map $request_uri $source_uri` | Le chemin reçu, préfixe ôté, tel qu'il est arrivé : rien n'est décodé ni recodé, une chaîne de requête `?a=b%2Fc` arrive `?a=b%2Fc`. |
| `proxy_pass <source>$source_uri`, `resolver 127.0.0.11 valid=300s ipv6=off` | Chaque `proxy_pass` vers une source porte une variable : nginx résout alors le nom **à chaque requête**, avec ce délai de validité, et non une fois au démarrage ; les nœuds, eux, sont résolus par le `resolve` de leur groupe, avec le même résolveur. Le relais démarre même quand une source est injoignable (les tâches de CI qui déploient le stack n'ont pas toutes d'Internet), et suit un changement d'adresse sans redémarrer. `127.0.0.11` est le DNS intégré de Docker ; `ipv6=off` parce que le serveur n'écoute qu'en IPv4. |
| `proxy_ssl_verify on`, `proxy_ssl_trusted_certificate /etc/ssl/certs/ca-certificates.crt` | Sans ces deux lignes nginx n'authentifie pas le serveur auquel il parle en TLS. Le fichier est le jeu d'autorités que l'image installe. |
| `proxy_ssl_verify_depth 3` | Le nombre d'intermédiaires que nginx accepte. Son défaut, `1`, refuse la chaîne d'OVHcloud : lue le 2026-12-07, elle passe par deux intermédiaires de Let's Encrypt, `YR1` puis `Root YR` signé par `ISRG Root X1`, et chaque appel répondait `502` (`unable to get local issuer certificate`). `3` laisse la place d'une signature croisée de plus. La chaîne de Kilo n'a pas pu être lue d'ici ; une profondeur plus grande n'affaiblit rien, la chaîne doit toujours finir sur une autorité du jeu. |
| `proxy_ssl_server_name on` | Le nom de la source est envoyé dans la poignée de main TLS (SNI), ce que nginx ne fait pas de lui-même, et c'est contre ce nom que le certificat est vérifié. |
| `proxy_http_version 1.1`, `proxy_set_header Connection ""` | Des connexions persistantes vers la source, et un flux possible. |
| `proxy_buffering off` | Une réponse en flux est transmise morceau par morceau. Gardée, elle n'arriverait qu'à la fin, et le délai d'attente du routeur la couperait avant. |
| `proxy_request_buffering off` (sans sortie secondaire) | Le corps part à mesure qu'il arrive et n'est jamais écrit dans le `/tmp` du conteneur, un `tmpfs` de 16 Mio. |
| `proxy_request_buffering on`, `client_body_buffer_size 1m` (avec des sorties secondaires) | Le corps est lu en entier, pour pouvoir être renvoyé ; au-delà de 1 Mio il attend dans `/tmp`, alors de 256 Mio. |
| `proxy_intercept_errors on`, `error_page 429 = @<source>_egress` (avec des sorties secondaires ; `429 502` pour OmniRoute) | Un `429` de la source n'est pas rendu : la requête part vers l'emplacement nommé, dont la réponse est rendue telle quelle (`=`). Les autres codes passent sans être touchés. Un seul renvoi interne par requête, quel que soit le nombre de nœuds. |
| `upstream egress_relays` et `upstream egress_omniroutes`, `zone <groupe> 1m`, `server <address>:<port> max_fails=0 resolve` | Un serveur par nœud, dans l'ordre de la liste, sur le port de son relais ou de son OmniRoute. `max_fails=0` : un nœud n'est jamais écarté pour ses refus passés. `resolve` : son nom est résolu pendant que nginx tourne, ce qui demande la `zone`, mémoire partagée par les processus de nginx, qui partagent ainsi aussi le tour de rôle. |
| `proxy_pass http://egress_relays$request_uri` (OVHcloud, Kilo), `proxy_pass http://egress_omniroutes$source_uri` (OmniRoute), dans `@<source>_egress` | nginx cherche d'abord un groupe `upstream` du nom que porte un `proxy_pass` à variable : il le trouve, sans passer par le résolveur. Le relais d'un nœud reçoit le chemin préfixe compris, son OmniRoute sans. |
| `proxy_next_upstream error timeout http_429 non_idempotent` (`http_502` en plus pour OmniRoute), `proxy_next_upstream_tries 0`, dans `@<source>_egress` | Le groupe passe au nœud suivant sur une erreur de connexion, un délai dépassé ou les mêmes codes que la source renvoie. `non_idempotent` : sans lui, nginx ne renvoie jamais un `POST` déjà parti, et chaque appel de modèle en est un. `0` : pas d'autre borne que le nombre de nœuds, chacun essayé au plus une fois. |
| `proxy_connect_timeout 5s` dans chaque `@<source>_egress` | Le nœud est une machine du réseau privé de l'appelant : injoignable, il échoue vite, et le suivant est essayé. |
| `client_max_body_size 64m` | Une requête qui porte plusieurs images les porte en base64 dans un seul corps JSON. La limite par défaut de nginx, 1 Mo, répondrait `413` à la première photographie. |
| `proxy_read_timeout 300s` | **Au moins** le `timeout` du routeur de LiteLLM : un relais qui abandonne avant le routeur transforme un modèle lent en erreur que le routeur n'aurait pas levée. |
| `proxy_connect_timeout 10s` | Une source injoignable échoue vite, et la cascade passe au membre suivant. |
| `log_format egress` | Une ligne par requête : adresse, date, requête, code rendu, taille, code de chaque amont appelé (`upstream=429 : 200` pour une requête refusée puis servie par le premier nœud essayé, `upstream=429 : 429, 200` par le deuxième ; ` : ` sépare la source de l'emplacement nommé, `, ` les nœuds d'un même groupe) et durée. Ni en-tête ni corps. |
| `location = /healthz` avec `access_log off` | Ce que la vérification de santé du conteneur appelle. Le relais répond lui-même : une source en panne ou qui répond `429` ne rend pas le relais malsain, et une sonde toutes les trente secondes ne coûte rien du quota gratuit. |
| `location = /<préfixe>` et `location /` en `404` | Le relais ne sert que les préfixes de ses sources. Sans la première, nginx redirigerait `/ovhcloud/v1` vers `/ovhcloud/v1/` (301). |
| `listen 8080` | Le port que l'image sans privilèges écoute déjà, et que l'`api_base` des entrées nomme. IPv4 seulement, d'où `127.0.0.1` dans la vérification de santé. |

## Sécurité

| | |
|---|---|
| Aucun secret | Ni le gabarit ni sa sortie n'en contiennent. `ovh-no-key-needed` et ses semblables sont les marqueurs que LiteLLM exige. |
| Aucun port publié sur le stack | Seule la passerelle atteint le relais, sous son nom de service. `check_compose_template.py` refuse un `ports:`, une étiquette, ou un second réseau. Sur un nœud, le relais publie le seul port que la machine du stack appelle, et l'appelant l'ouvre à elle seule. |
| Un seul réseau | Le réseau interne du stack, ou du nœud. |
| Sans privilèges | L'image est celle que NGINX publie pour tourner sans être root : l'utilisateur est `nginx` (UID 101), le port 8080, le fichier de PID et les fichiers temporaires sous `/tmp`. |
| Système de fichiers en lecture seule | `read_only: true`, avec un `tmpfs` sur `/tmp` sous la forme longue de `volumes`, que Swarm honore. |
| Les certificats sont vérifiés | Ce qui sort vers OVHcloud et Kilo est chiffré et adressé à eux. |
| Ce que le relais ne protège pas | Le corps de chaque requête passe en clair entre LiteLLM et le relais sur le réseau interne, et, après un refus, **entre le relais et le nœud sur le réseau privé de l'appelant** : ce réseau doit être chiffré (un réseau superposé de type WireGuard l'est), ou aucune sortie secondaire n'est à donner. Le relais ne garde le corps nulle part, sauf le temps d'une requête dans son `tmpfs` quand il est lu en entier. Les groupes de données du `model_list` disent ce que chaque source fait des données ; le relais n'y change rien. |
| Les conditions des sources | D'autres adresses pour multiplier une limite comptée par adresse ne sont pas neutres au regard des conditions de chaque source : [`docs/PROVIDERS.md`](docs/PROVIDERS.md#des-adresses-de-sortie-secondaires) dit ce que chacune en écrit. |

L'image est `nginx/nginx-unprivileged`, publiée par NGINX lui-même (dépôt `github.com/nginx/docker-nginx-unprivileged`). Elle remplace `nginxinc/nginx-unprivileged`, son ancienne adresse, archivée. L'étiquette est celle par défaut, la variante Debian de la branche principale, reconstruite chaque semaine ; son Dockerfile installe `ca-certificates` et `curl`, que le relais utilise. Pages lues le 2026-11-24.

## Les limites d'OVHcloud, mesurées, et pourquoi on ne lit pas ses en-têtes

Le relais ne change rien aux limites d'OVHcloud : il les subit, par adresse IP et par modèle, et chaque sortie secondaire en ouvre un compteur de plus. Deux observations, qu'il ne faut pas confondre :

- **Depuis le réseau du mainteneur, le 2026-11-22 :** 2 requêtes par minute, par adresse IP et par modèle. Un appel anonyme à gpt-oss-120b a répondu, un second dans la minute a reçu un `429`. Ce chiffre est une observation, écrite sur aucune page lue.
- **Depuis une adresse de sortie partagée d'un nuage, le 2026-11-24 :** Qwen3.5 397B a répondu 8 appels sur 8 (4 d'un coup, 3 une minute après, 1 deux minutes après), ce que 2 par minute n'explique pas ; gpt-oss-20b a répondu `429` à chaque appel pendant plusieurs minutes.

Chaque réponse d'OVHcloud, `200` comprises, porte `ratelimit-limit: 1` et `x-ratelimit-limit-year: 1`. Les `200` contredisent ces en-têtes : ils ne décrivent pas la limite réellement appliquée, et **aucun chiffre du dépôt n'en est tiré**. Les routeurs qui portent des entrées `-ovh` les traitent comme un dernier recours gratuit, derrière tout membre gratuit et devant les membres payants ([`docs/ROUTING.md`](docs/ROUTING.md) dit où chacune est placée).

## Ce qui est laissé de côté

- **La clé payante d'OVHcloud.** Avec une clé le plafond passe à 400 requêtes par minute, mais une clé exige un moyen de paiement sur un projet Public Cloud et aucun plafond de dépense n'existe : le critère de la carte n'est pas rempli. Le registre des fournisseurs l'a déjà écartée, avec sa raison.
- **Un nœud qui renvoie lui-même au suivant.** Le relais d'un nœud n'a pas de seconde chance à lui : le relais du stack appelle chaque nœud directement, ce qui évite un aller-retour de plus par nœud et laisse chaque nœud ignorer les autres.
- **Un `429` de LiteLLM lui-même** (le budget d'une clé virtuelle) : il ne passe pas par le relais.

## Ce qui a été mesuré

**Vérifié, le 2026-11-24,** sur la configuration d'alors, statique et réservée à OVHcloud : `nginx -t`, puis, contre un serveur local qui répond ce qu'il a reçu, l'en-tête `Authorization` retiré, l'en-tête `Host` d'OVHcloud, aucun `X-Forwarded-For`, un corps de 40 Mo qui passe et un de 70 Mo refusé en `413`, un flux non retenu, et `/healthz` en `200`. Contre OVHcloud, un appel direct avec un jeton factice a répondu `200` (Mistral Small 3.2 : `OK`), et un appel en flux depuis LiteLLM a répondu `200`.

**Vérifié, le 2026-12-16,** sur le gabarit d'alors, à une seule sortie secondaire, rendu dans ses trois formes : `nginx -t` (nginx 1.24) passe sur chacune. Puis, lancé avec un nginx de la distribution, le résolveur de la machine à la place de `127.0.0.11`, des ports d'essai, et des serveurs locaux à la place des trois sources et du nœud :

| Essai | Résultat |
|---|---|
| OVHcloud répond `429`, le relais du nœud `200` | `200` servi par le nœud ; chemin et chaîne de requête (`?a=b%2Fc`) intacts ; `Authorization` absent au nœud ; pas de `X-Forwarded-For` ; journal `upstream=429 : 200` |
| Un corps d'environ 5 Mo, refusé puis renvoyé | arrive entier au nœud |
| Kilo répond `200` | servi par Kilo, sans second essai ; un `Authorization` vide reste vide |
| OmniRoute répond `429`, celui du nœud un flux | le flux arrive par morceaux, une seconde d'écart comme ils sont écrits ; préfixe ôté, jeton transmis |
| Une source répond `500` | `500` rendu, sans second essai |
| Le nœud répond `429` | `429` rendu |
| Le nœud est éteint | `502` rapide |
| Sans seconde adresse, OVHcloud répond `429` | `429` rendu |
| `/healthz` ; `/ovhcloud/v1`, `/v1/...`, `/ovhcloud/x` ; `/omniroute/v1/...` sur le nœud | `200` ; `404` ; `404` |

Ces essais n'appellent aucune vraie source et ne lancent pas le relais dans son conteneur ; la profondeur de la chaîne de certificats de Kilo n'a pas été lue.

**Vérifié, le 2026-12-16,** sur le gabarit actuel, dans le conteneur de l'image `nginx/nginx-unprivileged` (nginx 1.31.11 ce jour-là) : `nginx -t` passe sans sortie secondaire, avec une, avec trois (un nom, une adresse IPv4 et une adresse IPv6) et sur un nœud. Puis le relais lancé dans ce conteneur sur le réseau de la machine, les trois sources remplacées par des serveurs locaux, le résolveur par une adresse où rien ne répond, et des serveurs locaux pour nœuds :

| Essai | Résultat |
|---|---|
| Kilo répond `429`, le nœud A `429`, le nœud B `200`, quatre requêtes | `200` à chaque fois ; journal `upstream=429 : 429, 200` et `upstream=429 : 200` en alternance : le tour de rôle commence tantôt par A, tantôt par B |
| OVHcloud de même, avec un corps de 4 Mio et une chaîne de requête `?x=%2F` | arrive entier à chaque nœud essayé, sans `Authorization`, chemin et chaîne de requête intacts |
| Un nœud sur un port fermé, un nom qui ne se résout pas, puis un nœud qui sert ; Kilo et OVHcloud répondent `429` | le relais démarre ; `200` à chaque requête ; journal `upstream=429 : 502, 200` quand le port fermé passe en premier |
| Quinze nœuds, tous en `429` sauf le dernier ; Kilo répond `429`, OmniRoute `502` | `200` à chaque requête ; jusqu'à quinze essais dans une même requête (`upstream=429 : 429, 429, …, 200`), sans plafond |
| Tous les nœuds répondent `429` (pour OmniRoute, l'un `429` et l'autre `502`) | la réponse du dernier essayé, rendue telle quelle ; journal `upstream=429 : 429, 429` |

Ces essais n'appellent aucune vraie source. Un nœud qui ne répond pas du tout (le délai de connexion de 5 s) n'a pas pu être simulé ici : l'adresse non routable essayée a été refusée sur-le-champ.

## Tester après un déploiement

À lancer sur l'hôte Docker du stack. Elle s'exécute **dans** le conteneur de LiteLLM, d'où la clé maîtresse ne sort pas : elle y est lue dans l'environnement du conteneur et n'est jamais affichée. Elle appelle le relais, puis la passerelle sur une entrée de chaque source par son nom, ce qui ne passe par aucune cascade : un échec est celui de cette entrée seule.

```bash
docker exec -i "$(docker ps -q --filter name=litellm --filter status=running | head -n1)" python - <<'PY'
import json, os, time, urllib.error, urllib.request


def call(url, payload=None, headers=None):
    request = urllib.request.Request(url, data=json.dumps(payload).encode() if payload else None, headers=headers or {})
    started = time.time()
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return response.status, response.read().decode(), time.time() - started
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode(), time.time() - started


status, _, _ = call("http://egress_relay:8080/healthz")
print("relay /healthz           :", status)
for model in ("mistral-small-3-2-ovh", "glm-5-3-kilo", "omniroute-free-auto"):
    status, body, seconds = call(
        "http://localhost:4000/v1/chat/completions",
        {"model": model, "max_tokens": 8, "messages": [{"role": "user", "content": "Reply with the single word OK."}]},
        {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["LITELLM_MASTER_KEY"]},
    )
    try:
        answer = json.loads(body)["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError, ValueError):
        answer = body[:300]
    print("%-24s : %s in %.1f s, answer %r" % (model, status, seconds, answer))
PY
```

Ce qu'il faut lire :

| Sortie | Ce que cela dit |
|---|---|
| `relay /healthz : 200` et `200 … answer 'OK'` pour chaque entrée | Tout marche : la requête est passée par le relais et la source l'a servie, d'une adresse ou de l'autre. |
| `relay /healthz` en erreur de connexion | Le relais ne tourne pas, ou le nom `egress_relay` ne résout pas depuis LiteLLM. |
| `429` d'une entrée | La limite de la source pour cette entrée, depuis la maison **et**, avec des sorties secondaires, depuis chacune. |
| `502` d'une entrée, avec des sorties secondaires | Un nœud est injoignable ou l'a refusé : voir le test des nœuds ci-dessous. |
| `400` ou `403` de `mistral-small-3-2-ovh` | L'en-tête arrive jusqu'à OVHcloud : `check_compose_template.py` l'aurait refusé ; relire le `model_list` rendu. |
| `404` d'une entrée, venu de LiteLLM | Le nom de l'entrée n'existe pas dans la configuration rendue. |

Avec des sorties secondaires, depuis le conteneur du relais, qui lit dans sa propre configuration l'adresse et les ports de chaque nœud et appelle le `/healthz` de son relais et la liste des modèles de son OmniRoute :

```bash
docker exec -i "$(docker ps -q --filter name=egress_relay --filter status=running | head -n1)" sh -s <<'SH'
servers() { sed -n "/^upstream $1 {/,/^}/s/^ *server \([^ ]*\) .*/\1/p" /etc/nginx/conf.d/default.conf; }
for server in $(servers egress_relays); do
  echo "relay     $server/healthz   : $(curl -gs -o /dev/null -w '%{http_code}' --max-time 10 "http://$server/healthz")"
done
for server in $(servers egress_omniroutes); do
  echo "OmniRoute $server/v1/models : $(curl -gs -o /dev/null -w '%{http_code}' --max-time 10 "http://$server/v1/models")"
done
SH
```

Le relais de chaque nœud répond `200` à `/healthz`, son OmniRoute `200` à `/v1/models`. Une erreur de connexion (`000`) dit que le port n'est pas ouvert à la machine du stack, ou que le nœud ne tourne pas.

Pour voir ce que le relais a servi depuis dix minutes, et combien de requêtes les sorties secondaires ont rattrapées :

```bash
docker logs --since 10m "$(docker ps -q --filter name=egress_relay --filter status=running | head -n1)" 2>&1 | sed -n 's/.*" \([0-9]*\) [0-9]* upstream=\(.*\) [0-9.]*$/\1 upstream=\2/p' | sort | uniq -c
```

`200 upstream=200` est une requête servie du premier coup, `200 upstream=429 : 200` une requête refusée pour quota puis servie par le premier nœud essayé, `200 upstream=429 : 429, 200` par le deuxième, `200 upstream=429 : 502, 200` par le deuxième après un premier injoignable, `429 upstream=429 : 429` une requête refusée partout avec un seul nœud. Un `403` ou un `400` d'OVHcloud serait un en-tête qui n'a pas été retiré.
