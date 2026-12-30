# CONSEILPREV Cyber

Application web (Flask) — point de départ pour le projet **CONSEILPREV Cyber**, prête à déployer sur [Render](https://render.com).

## Stack

- **Python 3.11** · **Flask** · **Gunicorn**
- Déploiement : Render (Blueprint `render.yaml`)

## Développement local

```bash
pip install -r requirements.txt
python app.py
# → http://localhost:5000
```

## Pages

| Route | Fichier | Contenu |
|-------|---------|---------|
| `/` | `index.html` | Accueil (positionnement IT/OT/IIoT, domaines, approche) |
| `/services` | `services.html` | Objectifs, livrables et compétences (IEC 62443…) |
| `/etudes-de-cas` | `etudes-de-cas.html` | Références & missions (EDF, Renault, Atos/SGP, Alstom, GRDF, TechnipEnergies) |
| `/referentiel` | `referentiel.html` | Sommaire de la série IEC 62443 (hub vers les modules) |
| `/analyse-de-risque` | `analyse-de-risque.html` | 62443‑3‑2 : analyse de risque, zones & conduits, SL‑T, CRS (déroulé ZCR 1→7) |
| `/secteurs` | `secteurs.html` | Secteurs (énergie, eau, manufacturing, agro, chimie-pharma, logistique) |
| `/methodologie` | `methodologie.html` | Démarche en 6 phases + concepts IEC 62443‑1‑1 (FR, SL, défense en profondeur) |
| `/exigences-systeme` | `exigences-systeme.html` | 62443‑3‑3 : 7 FR, 51 exigences système (SR), niveaux SL 1‑4 |
| `/exigences-composants` | `exigences-composants.html` | 62443‑4‑2 : exigences composant (CR) par type SAR/EDR/HDR/NDR |
| `/exigences-prestataires` | `exigences-prestataires.html` | 62443‑2‑4 : programme des prestataires IACS, maturité CMMI‑SVC, profils |
| `/developpement-securise` | `developpement-securise.html` | 62443‑4‑1 : cycle de développement sécurisé (8 pratiques SDL), maturité CMMI‑DEV |
| `/technologies-securite` | `technologies-securite.html` | TR 62443‑3‑1 : panorama des technologies de sécurité IACS (6 familles) |
| `/programme-securite` | `programme-securite.html` | 62443‑2‑1 : programme de sécurité / CSMS (3 catégories, 19 éléments) |
| `/gestion-correctifs` | `gestion-correctifs.html` | Module patch management selon IEC 62443‑2‑3 (rôles, modèle d'états, mitigations) |
| `/glossaire-62443` | `glossaire-62443.html` | 62443‑1‑2 : glossaire de la série (17 termes reformulés) |
| `/metriques-62443` | `metriques-62443.html` | 62443‑1‑3 : métriques de conformité (méthodologie, 6 principes) |
| `/demo` | `demo.html` | Cockpit OT : mode **Démo** (données simulées) ⇄ mode **Temps réel** (flux SSE) — KPI, journal, zones, carte réseau, export PDF |
| `/tendances` | `tendances.html` | Tableau de bord de tendances (événements/jour, par zone, par catégorie) sur l'historique |
| `/ressources` | `ressources.html` | Ressources & références (ANSSI, CERT‑FR, ENISA, CISA, IEC, ISO, NIST, NIS2, DORA…) |
| `/faq` | `faq.html` | Questions fréquentes (OT/IACS, 62443, NIS2, zones & conduits, correctifs…) |
| `/about` | `about.html` | À propos (mission, engagements) |
| `/contact` | `contact.html` | Formulaire + coordonnées |
| `/mentions-legales` | `mentions-legales.html` | Mentions légales (société CONSEILPREV, hébergement Render Francfort) |
| `/api/contact` | — | POST — envoi du formulaire via Brevo |
| `/api/stream` | — | GET — flux Server‑Sent Events (instantané d'ouverture + événements) |
| `/api/ingest` | — | POST — ingestion d'un événement OT (protégé par `INGEST_TOKEN`) |
| `/api/state` | — | GET — instantané de l'état courant (inventaire, alertes, événements récents) |
| `/api/trends` | — | GET — agrégats de tendance (par jour, catégorie, zone) — `?days=N` |
| `/api/reset` | — | POST — réinitialise l'état du cockpit (protégé par `INGEST_TOKEN`) |
| `/api/maintenance/purge` | — | POST — purge l'historique (rétention ; protégé par `INGEST_TOKEN`) |
| `/health` | — | Point de santé JSON |

## Structure

| Fichier | Rôle |
|---------|------|
| `app.py` | Application Flask (routes des pages, envoi email, flux SSE `/api/stream` + `/api/ingest`, `/health`) |
| `*.html` | Pages du site (accueil, services, études de cas, référentiel 62443 et ses modules, démo, ressources, FAQ, à propos, contact, mentions légales) |
| `connectors/` | Connecteurs d'ingestion (CSV, syslog, plateforme OT) + mock de test — voir `connectors/README.md` |
| `styles.css` | Feuille de style partagée (thème cyber) |
| `requirements.txt` | Dépendances Python (Flask, Gunicorn, Requests) |
| `Procfile` | Commande de démarrage (`gunicorn app:app`) |
| `runtime.txt` | Version de Python |
| `render.yaml` | Blueprint de déploiement Render |

## Formulaire de contact (email via Brevo)

Le formulaire poste sur `POST /api/contact`, qui envoie un email via l'API transactionnelle
[Brevo](https://www.brevo.com). Configuration :

1. Créer une **clé API** dans Brevo (*SMTP & API → API Keys*).
2. La renseigner dans Render comme variable d'environnement **`BREVO_API_KEY`**
   (déjà déclarée dans `render.yaml` avec `sync:false`).
3. L'expéditeur utilisé est l'expéditeur **vérifié** `CONSEILPREV <christophe.cerf@i-aes.com>` ;
   les messages arrivent sur `christophe.cerf@outlook.com` (visiteur en `reply-to`).

> Tant que `BREVO_API_KEY` n'est pas définie, le formulaire **bascule automatiquement** sur un lien
> `mailto` côté client — le site reste fonctionnel.

## Cockpit de supervision OT (`/demo`)

Le cockpit propose deux modes, commutables par l'interrupteur en haut du tableau de bord :

- **Démo** (par défaut) : le navigateur génère des événements **simulés** (aucune donnée réelle).
- **Temps réel** : la page s'abonne au flux **SSE** `GET /api/stream` et affiche les événements poussés
  par les connecteurs d'ingestion.

Pour alimenter le mode temps réel, un connecteur poste des événements normalisés sur `POST /api/ingest` :

```bash
curl -X POST https://conseilprevcyber.onrender.com/api/ingest \
  -H "content-type: application/json" -H "X-Ingest-Token: $INGEST_TOKEN" \
  -d '{"asset":"Automate S7-1500","zone":"Supervision (SCADA)","type":"discovery","event":"Nouvel actif inventorié","severity":"info"}'
```

- L'ingestion est **protégée** par la variable `INGEST_TOKEN` (en‑tête `X-Ingest-Token`). Sans jeton
  configuré, `/api/ingest` renvoie `503` et le cockpit reste en mode démo.
- Le flux SSE exige un worker **multi‑thread** : le démarrage utilise `gunicorn -k gthread --threads 8`
  (voir `Procfile` / `render.yaml`). Le broker pub/sub est **en mémoire** (mono‑instance, sans persistance) —
  suffisant pour une démo / un pilote. Le cadrage complet (sources, stockage, industrialisation) est dans
  [`docs/integration-donnees-reelles.md`](docs/integration-donnees-reelles.md).
- Le serveur tient un **état courant** (inventaire par zone, alertes actives, score de risque, derniers
  événements). À la connexion, `/api/stream` envoie un **instantané** (`event: snapshot`) : un cockpit
  ouvert en cours de route affiche immédiatement la situation, puis reçoit les nouveautés en flux. L'état
  est aussi lisible via `GET /api/state` et remis à zéro via `POST /api/reset` (jeton requis).

### Alimenter en données réelles (connecteurs)

**L'entrée côté site : `/connecter`** (compte requis, lien « 🔌 Connecter une plateforme » dans le
cockpit) — choix de la plateforme (Nozomi, Claroty, Tenable.ot, Defender for IoT, Dragos, Armis,
Forescout, Cisco CV, syslog/CEF, CSV), commandes pré‑remplies avec l'URL du cockpit, téléchargement
du connecteur en zip (`/telecharger/connecteur.zip`) et test curl. L'administrateur peut y afficher
le jeton d'ingestion (`GET /api/admin/ingest-token`, rôle admin).

**Le guide détaillé : `/guide-integration`** (compte requis, bouton en haut de `/connecter`) —
pas‑à‑pas professionnel en 11 sections : architecture & modèle de sécurité, prérequis, installation,
configuration & premier test, commandes par plateforme, modèle de données, production 24/7 (systemd),
supervision Prometheus, checklist de recette, dépannage, bonnes pratiques. Sommaire collant,
version imprimable (bouton Imprimer/PDF).

Le dossier [`connectors/`](connectors/) fournit des connecteurs prêts à l'emploi (Python standard, sans
dépendance) qui lisent une source et postent sur `/api/ingest` :

```bash
python -m connectors.connector csv --file connectors/samples/events.csv --interval 1   # export CSV
python -m connectors.connector syslog --listen 0.0.0.0:5514                             # syslog UDP
python -m connectors.connector otplatform --url https://plateforme/api/alerts           # plateforme OT (API)
```

Pour tester sans matériel, un mock de plateforme OT est inclus
(`python -m connectors.mock_ot`) — voir [`connectors/README.md`](connectors/README.md).
Des **préréglages par éditeur** (`--preset nozomi|claroty|tenable_ot|defender_iot`) évitent de
saisir le mapping à la main.

### Persistance & instance privée

- **Persistance** — définir `DATABASE_URL` (PostgreSQL) conserve l'inventaire et l'historique dans la
  durée : l'état survit aux redémarrages. Sans cette variable, l'état reste en mémoire. La table
  `events` est une **série temporelle** (horodatage), convertible en hypertable TimescaleDB sans
  changer le code.
- **Comptes (inscription + validation admin + connexion)** — système de comptes complet (voir
  `auth.py`) : inscription avec captcha → confirmation de l'email → **validation par un admin** (lien
  reçu par email) → connexion. Mots de passe hachés (werkzeug), sessions signées, protection
  anti‑bruteforce, emails via Brevo. **Seuls le cockpit temps réel et les tendances** sont protégés
  (`/api/state`, `/api/stream`, `/api/trends`, `/tendances`) ; le contenu public et la **démo simulée**
  restent ouverts. Variables : `FLASK_SECRET_KEY` (signature des sessions), `ADMIN_EMAIL` (destinataire
  des demandes), `PUBLIC_BASE_URL` (liens des emails). Pages : `/inscription`, `/connexion`,
  `/mot-de-passe-oublie`. Nécessite `DATABASE_URL` (table `users`) pour la persistance des comptes.
- **Tableau d'administration** — `/admin/comptes` (rôle `admin` requis) : compteurs (en attente /
  actifs / admins), liste des comptes et actions (approuver, suspendre, promouvoir/rétrograder,
  supprimer). Le compte admin est créé au premier démarrage depuis `ADMIN_EMAIL` + `ADMIN_PASSWORD`
  (déjà vérifié/approuvé) ; suspendre un compte invalide immédiatement sa session.
- **Haute disponibilité (multi-instance)** — définir `REDIS_URL` diffuse les événements à **toutes les
  instances** via Redis pub/sub (fan-out SSE partagé) ; combiné à `DATABASE_URL` (état partagé), le
  cockpit tient plusieurs instances derrière un load-balancer. Sans `REDIS_URL` : une seule instance.
- **Rétention de l'historique** — `EVENT_RETENTION_DAYS` et/ou `EVENT_MAX_ROWS` déclenchent une **purge
  périodique** (toutes les `MAINTENANCE_INTERVAL_HOURS`, défaut 6 h) ; `EVENT_ARCHIVE_PATH` archive en
  JSONL les événements supprimés. Purge à la demande : `POST /api/maintenance/purge` (jeton).
- **Supervision du connecteur** — l'option `--metrics-port` expose des **métriques Prometheus**
  (`/metrics`) et un `/healthz`. Alerting sur l'échec de scrape (connecteur mort), l'augmentation de
  `conseilprev_connector_events_failed_total`, ou la fraîcheur de `..._last_success_timestamp_seconds`.
- **Tendances** — la page `/tendances` (accessible depuis le cockpit) visualise l'historique persisté :
  volume d'événements par jour, répartition par zone et par catégorie, avec sélecteur de période (7/14/30 j).

Guide complet (base Render Postgres, instance privée, presets par éditeur, service systemd) :
[`connectors/deploy/DEPLOY.md`](connectors/deploy/DEPLOY.md).

> Aucune donnée réelle ne doit transiter par la page de démonstration publique — voir la note de cadrage.

### Double authentification et sessions

- Un administrateur l'active sur `/admin/double-authentification` (mot de passe, application TOTP,
  dix codes de secours affichés une seule fois). Le secret est chiffré avec une clé dérivée de
  `FLASK_SECRET_KEY` : **changer cette clé oblige à réactiver** la double authentification.
- `ADMIN_MFA_OBLIGATOIRE=1` l'exige de tous les administrateurs. À poser après avoir activé la sienne.
- Téléphone et codes perdus : un autre administrateur la retire depuis `/admin/comptes`. À défaut,
  poser `ADMIN_MFA_RESET=1` sur Render, redémarrer, se connecter, **puis supprimer la variable**.
- Changer le mot de passe ou le second facteur ferme toutes les sessions ouvertes. Au premier
  déploiement de cette règle, chacun doit se reconnecter une fois.

## Déploiement Render

1. Connecter ce dépôt à Render (dashboard → New → Blueprint).
2. Render lit `render.yaml`, construit et déploie automatiquement.
3. Chaque push sur `main` déclenche un redéploiement.

Point de santé exposé : `GET /health` → `{"status":"ok"}`.

## Paiement — ouvrir un accès en réglant en ligne

Un paiement pose `approved` sur un compte dont l'adresse est déjà confirmée. Un
article, une fois : ni abonnement, ni renouvellement, ni résiliation — la table
des comptes ne porte ni offre, ni palier, ni quota.

**Les trois variables, ou rien.** `paiement.configure()` les exige ensemble.
Tant qu'il en manque une, le bloc « Ouvrir mon accès maintenant » de
`/connexion` reste caché, `/api/paiement/etat` répond `configure: false`, et
tout compte attend la validation manuelle. Le piège n'est pas zéro sur trois,
c'est **deux sur trois** : rien ne s'allume et rien ne prévient. Le panneau
« État des réglages » de `/admin` nomme celles qui manquent.

| Variable | Où la prendre |
|---|---|
| `STRIPE_SECRET_KEY` | Stripe → Développeurs → Clés d'API. Commencer par une clé `sk_test_…` |
| `STRIPE_WEBHOOK_SECRET` | Stripe → Développeurs → Webhooks → **la page de CE webhook** (`whsec_…`), pas la page des clés |
| `STRIPE_PRICE_ACCES` | La fiche du **prix** (`price_…`), pas celle du produit |

Webhook à déclarer : `https://<votre-domaine>/api/stripe/webhook`, événement
**`checkout.session.completed`** seul.

**Recette, en mode test, avant toute clé de production.**

1. Créer le produit et son prix **unique** (pas récurrent), puis le webhook.
2. Poser les trois variables sur Render avec une clé `sk_test_…`.
3. **Dans une fenêtre privée** : créer un compte, confirmer l'adresse par le
   courriel, ne PAS l'approuver à la main. Sur `/connexion`, le bloc de paiement
   doit apparaître. Carte `4242 4242 4242 4242`, date future, CVC quelconque.
4. Le compte doit passer `approved` tout seul et le courriel d'activation
   partir. Le journal d'audit distingue les deux voies (`« par paiement »`).

**Éprouver la chaîne sans rien casser.**

```
python3 outils/recette_paiement.py
```

Onze étapes du parcours réel : refus des consentements manquants, ouverture de la
caisse, notification **réellement signée**, ouverture de l'accès, rejeu,
signatures fausse et périmée, courriels, journal. Avec les trois clés `sk_test_…`
et un réseau qui joint Stripe, la dernière étape ouvre une **vraie caisse** et
imprime l'URL à ouvrir. Sans elles, le SDK est simulé — et le script le dit en
tête et en pied plutôt que de laisser croire à une recette complète. Il refuse de
s'exécuter sur une clé `sk_live_`, et efface le compte de recette qu'il a créé.

> **Deux comptes, deux navigateurs.** Le site n'ouvre qu'une session par
> navigateur : le compte acheteur et le compte administrateur ne peuvent pas
> cohabiter. L'achat se fait en fenêtre privée, la console d'administration
> dans la fenêtre ordinaire. Sans cette précaution, `/admin` répond « Accès
> réservé à l'administrateur » : la page nomme alors le compte connecté,
> propose la déconnexion et ramène où l'on allait.
