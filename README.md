# 📺 IPTV Web Player — Raspberry Pi 4

Lecteur IPTV web auto-hébergé, accessible depuis **n'importe quel navigateur**
(iPad, Android, PC) sur votre réseau local ou via VPN. **Sans publicité.**

> Agrège plusieurs sources **Xtream Codes** en une interface unifiée.
> Live TV · Films · Séries · Favoris · Reprise de lecture.

---

## 🧰 Prérequis

| Élément | Détail |
|---|---|
| **Matériel** | Raspberry Pi 4 (2GB min) — ou tout PC Linux/Debian |
| **OS** | Raspberry Pi OS 64-bit (Bookworm) — **impératif ARM64** |
| **Logiciels** | Docker + Docker Compose plugin |
| **Réseau** | Pi connecté en Ethernet recommandé (stabilité streaming) |
| **Source** | Identifiants Xtream Codes (URL + user + password) |

---

## 1️⃣ Installer Docker (sur le Raspberry Pi)

```bash
# Script officiel Docker (détecte ARM64 automatiquement)
curl -fsSL https://get.docker.com | sh

# Autoriser votre utilisateur à lancer Docker sans sudo
sudo usermod -aG docker $USER

# ⚠️ Déconnectez-vous / reconnectez-vous pour appliquer le groupe
newgrp docker

# Vérifier
docker --version
docker compose version
```

---

## 2️⃣ Récupérer le projet

```bash
git clone https://github.com/<votre-repo>/iptv-web-player.git
cd iptv-web-player
```

---

## 3️⃣ Configurer les secrets

```bash
# Copier le template
cp .env.example .env

# Générer la clé de signature des sessions (SECRET_KEY)
python3 -c "import secrets; print(secrets.token_urlsafe(48))"

# Générer la clé de chiffrement des credentials (ENCRYPTION_KEY)
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

> 💡 Si `cryptography` n'est pas installé sur le Pi :
> `pip3 install cryptography` ou utilisez un conteneur :
> `docker run --rm python:3.11-slim sh -c "pip install -q cryptography && python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'"`

Ouvrez `.env` et collez les deux clés générées :

```bash
nano .env
```

```ini
SECRET_KEY=<collez la 1ère clé ici>
ENCRYPTION_KEY=<collez la 2ème clé ici>
HTTP_PORT=8080
```

> 🔐 **CRITIQUE** : sauvegardez `ENCRYPTION_KEY` en lieu sûr.
> Si vous la perdez, **les sources Xtream enregistrées deviendront illisibles**
> et devront être ressaisies.

---

## 4️⃣ Préparer le dossier de données

```bash
# Créer le dossier qui contiendra la base SQLite
mkdir -p data

# Donner les droits à l'utilisateur du conteneur (UID 1000)
sudo chown -R 1000:1000 data
```

---

## 5️⃣ Lancer l'application

```bash
# Build + démarrage (la 1ère fois : ~5-10 min sur RPi 4)
docker compose up -d --build

# Suivre le démarrage
docker compose ps
```

Attendez que les deux services soient **`healthy`** :

```
NAME            STATUS
iptv-backend    Up (healthy) ✅
iptv-frontend   Up (healthy) ✅
```

---

## 6️⃣ Premier lancement (configuration)

Ouvrez dans un navigateur :

```
http://<adresse-ip-du-pi>:8080
```

> 💡 Trouver l'IP du Pi : `hostname -I`

1. La page **Configuration initiale** s'affiche.
2. Créez votre compte **administrateur** (nom + code PIN).
3. Ajoutez votre première **source Xtream** (Réglages → Sources) :
   - URL du serveur (ex. `http://exemple.com:8080`)
   - Nom d'utilisateur
   - Mot de passe
4. 🎉 Naviguez dans Live TV / Films / Séries.

---

## 🌐 Accès à distance via VPN

L'application **n'expose volontairement aucun port sur Internet** (sécurité).
Pour y accéder hors du domicile, utilisez un VPN vers votre réseau :

| Option | Description |
|---|---|
| **WireGuard** | Léger, idéal RPi. Voir [PiVPN](https://www.pivpn.io/) (`curl -L https://install.pivpn.io \| bash`) |
| **Tailscale** | Le plus simple (zéro config réseau) : `curl -fsSL https://tailscale.com/install.sh \| sh` |
| **Box/routeur** | Certaines box proposent un serveur VPN intégré |

Une fois connecté au VPN, accédez au lecteur via l'IP locale du Pi
(`http://<ip-locale-du-pi>:8080`) comme si vous étiez à la maison.

> ⛔ **Ne faites pas** de redirection de port (port forwarding) du `8080`
> vers Internet : cela exposerait vos identifiants Xtream publiquement.

---

## 🔧 Commandes utiles

```bash
# Voir les logs en direct
docker compose logs -f backend
docker compose logs -f frontend

# Redémarrer
docker compose restart

# Arrêter
docker compose down

# Mettre à jour après un git pull
git pull
docker compose up -d --build

# Sauvegarder la base de données
cp data/iptv.db data/iptv.db.backup
```

---

## 🛠️ Dépannage

<details>
<summary><b>Les services ne passent pas "healthy"</b></summary>

```bash
docker compose logs backend
```
- `ValueError: SECRET_KEY` → clé manquante dans `.env`.
- `Invalid Fernet key` → `ENCRYPTION_KEY` mal générée (doit faire 44 caractères).
</details>

<details>
<summary><b>Erreur 502 Bad Gateway dans le navigateur</b></summary>

Le backend n'est pas encore prêt. Attendez ~15 s, ou vérifiez :
```bash
docker compose ps        # backend doit être "healthy"
docker compose logs backend
```
</details>

<details>
<summary><b>Permission denied sur data/ (SQLite)</b></summary>

```bash
sudo chown -R 1000:1000 data
docker compose restart backend
```
</details>

<details>
<summary><b>Le Live TV ne démarre pas / segments 404</b></summary>

Souvent lié à une redirection de la source (ISSUE-001, gérée par le proxy).
Vérifiez les logs proxy :
```bash
docker compose logs backend | grep proxy_hls
```
Vérifiez aussi que la source Xtream est active (Réglages → Sources).
</details>

<details>
<summary><b>Impossible d'avancer/reculer dans un film (Safari/iPad)</b></summary>

Le seeking dépend du support des en-têtes Range (ISSUE-002, géré).
Les fichiers `.mkv`/`.avi` sont remuxés à la volée (FFmpeg) : le seeking
peut être limité sur ces formats. Les `.mp4` natifs supportent le seeking complet.
</details>

<details>
<summary><b>Le Pi rame / saccades pendant la lecture</b></summary>

Le RPi 4 ne transcode pas la vidéo (volontairement). Si une source impose
un remux audio, le CPU peut monter. Limitez les lectures simultanées
(`MAX_CONCURRENT_STREAMS` dans `.env`) et privilégiez l'Ethernet.
</details>

---

## 🏗️ Architecture (résumé)

```
Navigateur (iPad/PC/Android)
        │  http://<pi>:8080
        ▼
┌─────────────────┐     /api/      ┌──────────────────┐
│  nginx (SPA)    │ ─────────────▶ │  FastAPI backend │
│  frontend:80    │   proxy        │  backend:8000    │
└─────────────────┘                │  + proxy HLS/VOD │
                                   │  + FFmpeg remux  │
                                   └────────┬─────────┘
                                            │
                                   ┌────────▼─────────┐   ┌──────────────┐
                                   │  SQLite (data/)  │   │ Sources      │
                                   │  users/sources/  │   │ Xtream Codes │
                                   │  cache/favoris   │◀──│ (upstream)   │
                                   └──────────────────┘   └──────────────┘
```

- **Réseau local / VPN uniquement** — aucune exposition Internet.
- **Sans transcodage vidéo** — optimisé pour les contraintes du RPi 4.
- **Credentials chiffrés** (AES-256) — PIN haché (bcrypt).

---

## 📜 Licence & avertissement

Ce logiciel est un **lecteur**. Il ne fournit aucun contenu.
L'utilisateur est responsable de la légalité de ses sources Xtream.

---

*Projet généré via le protocole BMAD — Phase 3 Implementation.*
