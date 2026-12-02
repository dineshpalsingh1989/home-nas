<div align="center">

# 🍓 Home NAS v1.0

**Your own Google-Drive-style cloud, running on a Raspberry Pi with a USB hard disk.**
Your files stay at home. No subscriptions, no third-party cloud.

<img src="docs/hero.svg" alt="Cartoon of a smiling Raspberry Pi connected to a smiling hard disk, with a laptop, phone and TV sending it files" width="820">

![version](https://img.shields.io/badge/version-1.0-2563eb)
![platform](https://img.shields.io/badge/Raspberry%20Pi-5-c51a4a)
![python](https://img.shields.io/badge/python-3.11-3776ab)
![tests](https://img.shields.io/badge/tests-passing-16a34a)

</div>

---

## ✨ What it does

| | Feature | |
|---|---|---|
| 🔐 | **Sign-in for each family member** | Private *My Files* per person, plus a *Shared* folder for everyone |
| 🖱️ | **Drag & drop uploads** | Files *and whole folders*, big files sent in 8 MB pieces, live **speed + time left** |
| 👀 | **Preview** | Photos, videos, music, PDFs and text, with ← → to flip through |
| 🔗 | **Share links** | Expiry date, optional password, download counter |
| 🗜️ | **Folder → zip** | Download any folder as a zip, streamed (no temp files) |
| 🗑️ | **Trash** | Deletes are restorable for 30 days |
| 💾 | **Automatic backup** | Daily / weekly mirror to a second USB drive, keeps old versions of changed files |
| 🔌 | **Drives page** | Every USB drive: size, free space, USB 2 / USB 3 speed, health (SMART), eject |
| 🪟 | **Windows network drive** | Open it in File Explorer (SMB3), same username & password |
| 📺 | **Watch on TV** | Smart TVs find it as a DLNA media server |
| 👥 | **Admin panel** | Users, who's online (device, IP), sign anyone out, full activity log |
| 🛡️ | **Security** | 2-step codes (Google / Microsoft Authenticator), lockouts, strict CSP |
| 🌗 | **Looks good everywhere** | Dark mode, works on phones |

---

## 🗺️ How it fits together

```mermaid
flowchart LR
  subgraph home["🏠 Home network"]
    pc["💻 Laptop / PC<br/>browser + File Explorer"]
    phone["📱 Phone<br/>browser"]
    tv["📺 Smart TV"]
  end

  subgraph pi["🍓 Raspberry Pi 5"]
    web["🌐 NAS web app<br/>Flask + Waitress · :8080"]
    smb["🪟 Samba<br/>Windows sharing · SMB3"]
    dlna["🎬 MiniDLNA<br/>TV streaming"]
    db[("🗃️ SQLite<br/>users · sessions · log<br/>links · trash")]
    bk["⏰ Backup job<br/>rsync"]
  end

  disk[("💾 USB disk<br/>/mnt/nas")]
  backup[("💾 Second USB disk<br/>NAS-Backup")]
  remote["🌍 Away from home<br/>(Tailscale, optional)"]

  pc -- "HTTP" --> web
  phone -- "HTTP" --> web
  pc -- "SMB3" --> smb
  tv -- "DLNA" --> dlna
  web --> db
  web --> disk
  web -- "keeps accounts in sync" --> smb
  smb --> disk
  dlna -. "reads Shared only" .-> disk
  disk --> bk -- "mirror + old versions" --> backup
  remote -. "private VPN" .-> web
```

### 📦 Life of a file

```mermaid
stateDiagram-v2
  direction LR
  [*] --> Uploading: drag & drop
  Uploading --> Stored: last 8 MB piece arrives<br/>(.part renamed)
  Stored --> Shared: 🔗 share link
  Shared --> Stored: link expires / removed
  Stored --> Trash: delete
  Trash --> Stored: restore
  Trash --> [*]: 30 days or "delete forever"
  Stored --> BackedUp: nightly backup
  BackedUp --> OldVersions: file changed or deleted
```

### 🔐 Signing in

```mermaid
sequenceDiagram
  actor You
  participant B as Browser
  participant N as NAS
  You->>B: username + password
  B->>N: POST /api/login
  alt too many wrong tries
    N-->>B: 429 locked for 15 min
  else 2-step is on
    N-->>B: need 6-digit code
    You->>B: code from phone
    B->>N: POST /api/login (+ code)
  end
  N-->>B: session cookie (HttpOnly, SameSite=Strict)
  N->>N: sync Samba password · log "login"
```

---

## 🧰 What you need

- **Raspberry Pi 5** (a Pi 4 works too) with Raspberry Pi OS **Bookworm**, user `pi`
- A **USB hard disk**: plug it into a **blue USB 3 port** (about 4× faster than black USB 2)
- *(optional)* a **second USB disk** for backups
- A network cable to the router is best; 5 GHz Wi-Fi is fine

## 🚀 Install

**1. Mount the disk at `/mnt/nas`.** Your existing files stay where they are, nothing gets formatted.

```bash
lsblk -o NAME,SIZE,FSTYPE,LABEL,UUID      # find your disk's UUID
sudo mkdir -p /mnt/nas
# exFAT example; uid/gid 33 = www-data, which the NAS uses to read and write
echo 'UUID=XXXX-XXXX /mnt/nas exfat defaults,nofail,uid=33,gid=33,dmask=0007,fmask=0007,iocharset=utf8,x-systemd.device-timeout=15 0 0' | sudo tee -a /etc/fstab
sudo systemctl daemon-reload && sudo mount /mnt/nas
```

**2. Get the code and install.** This installs the packages, runs the tests, and starts the web app, Samba and MiniDLNA.

```bash
git clone https://github.com/dineshpalsingh1989/home-nas.git ~/nas-app
cd ~/nas-app && bash install.sh
cat ~/nas-app/admin-password.txt          # first admin password
```

**3. Open `http://<pi-address>:8080`**, sign in as `admin`, then:
change the password ➜ turn on **2-step verification** ➜ add your family under **Admin**.

> Port 8080 is used because many Pis already run Pi-hole on port 80.

---

## 📖 Using it

<details>
<summary><b>🪟 Windows File Explorer (network drive)</b></summary>

1. In File Explorer's address bar type `\\<pi-address>` and press Enter
2. Sign in with your **NAS** username and password
3. Right-click **My Files**, **Shared** or **Hard Disk** (admins only) ➜ **Map network drive**

New users can use this after signing in to the website once (that's when their Windows-sharing password gets set).
Files deleted from Explorer go to a hidden `.nas-smb-recycle` folder instead of disappearing.
</details>

<details>
<summary><b>📺 Watching on the TV</b></summary>

Put videos in **Shared ➜ Movies**. On the TV, open its media app (*Media Player*, *Source ➜ Media*, *DLNA*, VLC or Kodi) and choose **Home NAS**.
Only the *Shared* folder is shown to TVs. Nobody's private files appear there.
</details>

<details>
<summary><b>💾 Backups</b></summary>

Plug a second USB drive into the Pi ➜ **Settings ➜ Backup** ➜ choose the drive, what to copy, and *Every day at 02:00*.
- Copies go to `NAS-Backup/` on that drive
- Files that change or get deleted are kept in `NAS-Backup-old-versions/<date>/`, so a mistake can't wipe the backup too
- User accounts are saved as `NAS-Backup-accounts.db`
</details>

<details>
<summary><b>🌍 Using it away from home</b></summary>

Use **[Tailscale](https://tailscale.com)**: `curl -fsSL https://tailscale.com/install.sh | sh && sudo tailscale up`, then install the Tailscale app on your phone or laptop.
It works like being at home, and **nothing is opened on your router**. Please don't forward ports to the NAS.
</details>

---

## 🛡️ Security

| Layer | What it does |
|---|---|
| Passwords | Salted PBKDF2 hashes, never stored in plain text |
| 2-step verification | TOTP codes (RFC 6238); admins can reset a lost phone |
| Brute force | 8 tries / 5 min per device, **10 per account ➜ 15 min lockout** |
| Sessions | Random 256-bit tokens, `HttpOnly` + `SameSite=Strict`, admin can kick any device |
| CSRF | Every change needs a custom `X-NAS` header, which other websites can't send |
| XSS | Strict **Content-Security-Policy** (`script-src 'self'`), uploaded HTML/JS is only ever shown as plain text |
| Paths | Every path is resolved and checked to stay inside its folder; `..` and hidden paths are rejected |
| Share links | Unguessable 128-bit tokens, optional password, expiry, and the creator's access is re-checked on every download |
| Windows sharing | SMB3 only, encryption when supported, home network only, no guest access |
| Data safety | Trash (30 days), Explorer recycle folder, versioned backups |
| Audit | Every sign-in, failed sign-in, upload, delete, share and setting change is logged |

---

## 🗂️ What's in the repo

```
app.py              backend: API, auth, shares, backup, drives (one file, ~1,040 lines)
test_app.py         self-check, runs during install
static/index.html   web app: layout and styles
static/app.js       web app: everything you click
static/share.*      public page for share links
config/             Samba, MiniDLNA, account-sync helper
nas.service         systemd unit (waits for the disk to be mounted)
install.sh          one-shot installer (safe to run again)
```

**Files on the disk**

```
/mnt/nas
├── NAS/users/<name>/   🔒 each person's "My Files"
├── NAS/shared/         👨‍👩‍👧 "Shared" (TVs see this)
│   └── Movies/
├── .nas-trash/         🗑️ trash (30 days)
└── …your existing files 💽 "Hard Disk" (admins only)
```

## 🧪 Tests

```bash
python3 test_app.py      # ➜ ALL TESTS PASSED
```

They cover sign-in, CSRF, path traversal, chunked upload, HTML-as-text, rename/move/search, trash and restore, the admin panel, 2-step codes (RFC 6238 test vector), lockout, zips, share links (passwords, escaping a shared folder) and the rsync backup engine.

## 🛣️ Roadmap

- [ ] Photo thumbnails and grid view
- [ ] Storage limits per user
- [ ] Email alert when a backup fails or a disk reports problems
- [ ] Automatic phone photo backup

---

<div align="center"><sub>v1.0 · Made with 🍓 on a Raspberry Pi 5</sub></div>
