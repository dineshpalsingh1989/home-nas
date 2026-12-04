<div align="center">

# 🍓 Home NAS

**Your own Google-Drive-style cloud, running on a Raspberry Pi with a USB hard disk.**
Your files stay at home. No subscriptions, no third-party cloud.

<img src="docs/hero.svg" alt="Cartoon of a smiling Raspberry Pi connected to a smiling hard disk, with a laptop, phone and TV sending it files" width="820">

[![tests](https://github.com/dineshpalsingh1989/home-nas/actions/workflows/tests.yml/badge.svg)](https://github.com/dineshpalsingh1989/home-nas/actions/workflows/tests.yml)
[![release](https://img.shields.io/github/v/release/dineshpalsingh1989/home-nas?color=2563eb)](https://github.com/dineshpalsingh1989/home-nas/releases)
[![license](https://img.shields.io/badge/license-MIT-16a34a)](LICENSE)
![platform](https://img.shields.io/badge/Raspberry%20Pi-5-c51a4a)
![python](https://img.shields.io/badge/python-3.11-3776ab)

**[🆕 Home dashboard](#-home-dashboard-v16) · [Screenshots](#-screenshots) · [Accounts & storage](#-accounts--storage-v15) · [Features](#-what-it-does) · [How it works](#%EF%B8%8F-how-it-fits-together) · [Test results](#-tested-on-a-real-raspberry-pi-5) · [Install](#-install-one-line) · [Security](#%EF%B8%8F-security) · [Changelog](CHANGELOG.md)**

</div>

---

## 🏠 Home dashboard <sup>v1.6</sup>

A **start page for the whole house**. Turn it on once in **Settings ➜ Home dashboard**, and every phone, tablet and laptop on your Wi-Fi can open it. No sign-in, no files: just what the family wants to see in the morning.

<p align="center"><img src="docs/dashboard.svg" alt="Cartoon: a smiling Raspberry Pi in a house sends the home dashboard over Wi-Fi to a tablet, a phone and a laptop" width="820"></p>

| | What you see | Where it comes from |
|---|---|---|
| 🌦️ | **Weather now**, the next 12 hours with rain chances, a 4-day forecast, and a "bring an umbrella" tip. The card changes colour with the sky | MET Malaysia (official forecast, translated to English) + Open-Meteo |
| ⚠️ | **Weather warnings** for your state, such as thunderstorms or strong winds | MET Malaysia |
| 😷 | **Haze level**: a coloured ring with the air-quality number, PM2.5, and plain advice ("close windows") | Open-Meteo air quality |
| 📶 | **Internet status**: online or down, response time, and for how long | The Pi checks every minute |
| 📰 | **News cards with pictures**, from the sites you tick (17 to choose from: The Star, Bernama, Malay Mail, Berita Harian, CNA, BBC…). Show all mixed, or one site | The news sites' own feeds |

<table>
<tr>
<td width="50%"><img src="docs/screenshots/dashboard.png" alt="Home dashboard: weather card, haze ring, internet badge and news cards"><br><sub><b>Light mode</b></sub></td>
<td width="50%"><img src="docs/screenshots/dashboard-dark.png" alt="Home dashboard in dark mode"><br><sub><b>Dark mode</b> follows your device</sub></td>
</tr>
</table>

**How it works**
- 🔌 **Its own port** (8081 by default), separate from the NAS. Turn it off and the port closes.
- ⚡ **Fast:** the Pi fetches everything in the background at the same time (about 1 second) and keeps a copy on the disk, so the page opens full straight away, even after a restart.
- 🏷️ **Type a name instead of an IP:** if you run Pi-hole, add a Local DNS record (`home` ➜ the Pi's IP), then open `http://home:8081` and make it the browser's start page.
- 🔒 **Safe to leave open:** the dashboard can't see any files or accounts, and only links to the news sites themselves.

<sub>Screenshots use demo headlines.</sub>

---

## 📸 Screenshots

<p align="center"><img src="docs/screenshots/files-grid.png" alt="Photos folder in grid view with thumbnails" width="900"></p>

<table>
<tr>
<td width="50%"><img src="docs/screenshots/admin-live.png" alt="Live activity: who is uploading, watching and browsing right now, plus Windows connections"><br><sub><b>Live activity</b>: what everyone is doing right now, including Windows File Explorer connections</sub></td>
<td width="50%"><img src="docs/screenshots/files-list.png" alt="List view with folder sizes and file counts"><br><sub><b>List view</b> with folder sizes and file counts</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/drives.png" alt="Drives and system page with two USB drives, health and speed"><br><sub><b>Drives & System</b>: USB 3 / USB 2, health, temperature, speed test</sub></td>
<td><img src="docs/screenshots/phone-backup.png" alt="Phone backup page with QR code and setup guides"><br><sub><b>Phone backup</b>: one tap, or fully automatic</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/files-grid-dark.png" alt="Grid view in dark mode"><br><sub><b>Dark mode</b> follows your device</sub></td>
<td><img src="docs/screenshots/settings-backup.png" alt="Settings with 2-step verification and backup schedule"><br><sub><b>Settings</b>: 2-step verification and scheduled backups</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/admin-users.png" alt="Admin users page"><br><sub><b>Users</b>: roles, 2-step status, storage, failed sign-ins</sub></td>
<td><img src="docs/screenshots/share-links.png" alt="Shared links page"><br><sub><b>Share links</b> with expiry, password and download count</sub></td>
</tr>
</table>

<p align="center">
<img src="docs/screenshots/mobile.png" alt="Phone view" height="520">&nbsp;&nbsp;
<img src="docs/screenshots/login.png" alt="Sign-in page" height="260">&nbsp;&nbsp;
<img src="docs/screenshots/public-link.png" alt="What someone sees when they open a share link" height="260">
</p>

<sub>Screenshots use demo data.</sub>

---

## 👤 Accounts & storage <sup>v1.5</sup>

Family members **sign themselves up**, pick their **own password**, and each gets **50 GB** of private space. You stay in control: you approve new people, reset forgotten passwords, and give out extra space only when the disk can really hold it.

<table>
<tr>
<td width="33%"><img src="docs/screenshots/login.png" alt="Sign-in page with Create account and Forgot password links"><br><sub><b>Sign in</b> with username <i>or</i> email</sub></td>
<td width="33%"><img src="docs/screenshots/register.png" alt="Create account form with a live passwords-match check"><br><sub><b>Create account</b>: password typed twice, with a live ✓ match check</sub></td>
<td width="33%"><img src="docs/screenshots/forgot-password.png" alt="Forgot password form"><br><sub><b>Forgot password</b> asks the admin</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/temp-password.png" alt="Choose a new password screen after signing in with a temporary password"><br><sub><b>Temporary password</b>: must choose your own before anything else</sub></td>
<td><img src="docs/screenshots/member-storage.png" alt="Member settings showing 50 GB storage bar and a pending request"><br><sub><b>Your storage</b>: usage bar, and <i>Request more space</i></sub></td>
<td><img src="docs/screenshots/admin-users.png" alt="Admin users list with storage bars, Limit buttons and approval badges"><br><sub><b>Users</b>: limits, "waiting for approval" and "temp password" badges</sub></td>
</tr>
</table>

<p align="center"><img src="docs/screenshots/admin-requests.png" alt="Admin requests page with disk capacity summary and three waiting requests" width="860"><br>
<sub><b>Admin ➜ Requests</b>: sign-ups, forgotten passwords and storage requests in one place, with the disk's capacity at the top</sub></p>

### 🙋 Joining

```mermaid
sequenceDiagram
  actor P as New person
  participant N as Home NAS
  actor A as Admin
  P->>N: Create account (username, email, password ×2)
  N-->>P: ✓ Created, waiting for approval
  P->>N: Sign in
  N-->>P: ⏳ Not approved yet
  N->>A: 🔴 New request (badge on Admin)
  A->>N: Approve (only if the disk has room for 50 GB)
  P->>N: Sign in
  N-->>P: ✅ Welcome! 50 GB of private space
```

### 🔑 Forgot password

```mermaid
flowchart LR
  F["🤔 Forgot?"] --> R["📨 Request<br/>to admin"]
  R --> T["🔑 Admin gives a<br/>temporary password"]
  T --> L["🔓 Sign in<br/>with it"]
  L --> M["✏️ Choose your<br/>own password"]
  M --> D["✅ Back in"]
```

The page gives the same answer whether the name exists or not, so nobody can use it to guess accounts. Until a new password is chosen, everything else is locked.

### 💾 Asking for more space

<p align="center"><img src="docs/storage-check.svg" alt="Stacked bars: now 336 GB used, 200 GB promised, 395 GB room; after approving Leo's 200 GB, 350 GB promised and 245 GB room" width="860"></p>

```mermaid
flowchart LR
  U["🙋 Member: 'I need 200 GB'"] --> Q["⏳ Request waits<br/>for the admin"]
  Q --> C{"Room to give<br/>stays above 0?"}
  C -- yes --> OK["✅ Approve: new limit 200 GB"]
  C -- no --> NO["⛔ Approve button is disabled<br/>free up space, lower a limit,<br/>or add a bigger disk"]
```

| Who | Default limit | What counts |
|---|---|---|
| Member | **50 GB** (admin can change it, or approve a request) | Files in their **My Files** |
| Admin | No limit | — |

Shared and Trash don't count toward anyone's limit. Sign-up can be set to **needs approval** (default), **anyone**, or **off** in Settings.

---

## ✨ What it does

| | Feature | |
|---|---|---|
| 🔐 | **Sign-in for each family member** | Private *My Files* per person, plus a *Shared* folder for everyone. Sign in with username or email |
| 🙋 | **Create account** | People sign up themselves; an admin approves (or turn sign-up off / open) |
| 🔑 | **Forgot password** | The admin sets a temporary password, and the person must choose their own at the next sign-in |
| 💾 | **50 GB each + requests** | Personal storage limit with a usage bar. "Request more space" goes to the admin, who can only approve what the disk can really hold |
| 🖱️ | **Drag & drop uploads** | Files *and whole folders*, big files sent in 8 MB pieces, live **speed + time left** |
| 🖼️ | **Thumbnails & grid view** | Photo and video thumbnails (Pillow + ffmpeg), cached, phone photos the right way up |
| 📏 | **Folder sizes** | Total size and file count for every folder, counted in the background |
| 👀 | **Preview** | Photos, videos, music, PDFs and text, with ← → to flip through |
| 📱 | **Phone backup** | One tap (skips photos already backed up) or automatic with FolderSync / PhotoSync, plus a QR code to open it |
| 📡 | **Live activity** | See who's uploading, watching or browsing right now, and which files Windows users have open |
| 🔗 | **Share links** | Expiry date, optional password, download counter |
| 🗜️ | **Folder → zip** | Download any folder as a zip, streamed (no temp files) |
| 🗑️ | **Trash** | Deletes are restorable for 30 days |
| 💾 | **Automatic backup** | Daily / weekly mirror to a second USB drive, keeps old versions of changed files |
| 🔌 | **Drives page** | Every USB drive: size, free space, USB 2 / USB 3 speed, health (SMART), eject |
| 🪟 | **Windows network drive** | Open it in File Explorer (SMB3), same username & password |
| 📺 | **Watch on TV** | Smart TVs find it as a DLNA media server |
| 👥 | **Admin panel** | Users, devices and IPs, sign anyone out, full history |
| 💤 | **Rest mode** | Quiet for 5 min: gives memory back (about 50 MB measured). Lets the hard disk sleep. Wakes instantly |
| ⚖️ | **Fair sharing** | Heavy jobs (whole-disk search, zips, thumbnails) take turns, so 20 people at once still get answers in 0.1–0.3 s, with no errors ([test results](#-tested-on-a-real-raspberry-pi-5)) |
| 🛡️ | **Security** | 2-step codes (Google / Microsoft Authenticator), lockouts, strict CSP |
| 🏠 | **Home dashboard** <sup>v1.6</sup> | Turn it on in Settings: a page for everyone on the Wi-Fi (no sign-in, no files) on its **own port** with the weather and MET Malaysia warnings, haze (PM2.5), internet status, and news cards with pictures from news sites you tick (The Star, Bernama, Malay Mail, Berita Harian, CNA and more) |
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

## 📊 Tested on a real Raspberry Pi 5

<p align="center"><img src="docs/load-test.svg" alt="Cartoon Pi surrounded by 20 people. Results: 0 errors in 7 runs, 0.1–0.3 s per click with 20 people, 48 ms with 10" width="860"></p>

### How we tested

We didn't use a benchmark program. We sent **real clicks**, the same requests the website makes, from another PC over Wi-Fi to a **separate test copy** of the NAS on the Pi. The real NAS and its disk weren't touched.

```mermaid
flowchart LR
  subgraph pc["💻 Another PC (on Wi-Fi)"]
    sim["🤖 5 / 10 / 20 simulated people<br/>each clicks every 0.2–1 s"]
  end
  subgraph pi["🍓 Raspberry Pi 5 · 2 GB"]
    test["🧪 Test copy of Home NAS<br/>port 8099 · demo data"]
    real["🏠 Real NAS<br/>(not touched)"]
  end
  data[("📁 Demo files<br/>40 phone-size photos (3000×2000)<br/>200 documents")]
  sim -- "45% browse folders<br/>35% photo thumbnails<br/>15% open a file<br/>5% search" --> test
  test --> data
```

### Results: every run, nothing hidden

| Run | People at once | Photo thumbnails | Clicks / s | Typical click | Slowest 5% | Errors |
|---|---|---|---|---|---|---|
| 1 | 5 | made fresh | 5.7 | 149 ms | 0.8 s | **0** |
| 2 | 10 | already made | 14.1 | **48 ms** | 0.4 s | **0** |
| 3 | 20 | already made | 19.4 | 188 ms | 2.1 s | **0** |
| 4 | 20 | already made | 26.1 | 101 ms | 0.6 s | **0** |
| 5 | 20 | already made | 20.7 | 152 ms | 1.4 s | **0** |
| 6 | 20 | made fresh | 15.2 | 296 ms | 3.6 s | **0** |
| 7 | 20 | made fresh | 23.1 | 174 ms | 0.9 s | **0** |

**What this means:** a family of 2–10 people won't notice any wait. Even 20 people clicking at the same time get answers in a fraction of a second. The slowest moments are when **brand-new photos** are being turned into thumbnails for the first time; after that they're cached and instant.

### 💤 Rest mode: memory before and after

<p align="center"><img src="docs/rest-mode.svg" alt="Cartoon of the Pi asleep in a nightcap. Chart: test 1, 125 MB busy to 73 MB rested; test 2, 106 MB busy to 51 MB rested; a fresh start is about 42 MB" width="860"></p>

| | Busy (20 people) | After resting | Given back |
|---|---|---|---|
| Test 1 | 125 MB | 73 MB | **−52 MB** |
| Test 2 | 106 MB | 51 MB | **−55 MB** |
| Idle, nobody around | — | 37–42 MB | — |

Memory only grows while **new photo thumbnails** are made. With thumbnails already made, 20 people at once stayed at about **44 MB**. On a 2 GB Pi the NAS never comes close to running out.

```mermaid
stateDiagram-v2
  direction LR
  state "⚡ Active" as Active
  state "💤 Resting" as Resting
  state "🔄 Fresh start" as FreshStart
  [*] --> Active
  Active --> Resting: nobody for 5 min, gives memory back
  Resting --> Active: next click, instant
  Resting --> FreshStart: nobody for 30 min and still over 64 MB
  FreshStart --> Active: back in a few seconds at about 42 MB, nobody signed out
  note right of Resting
    The hard disk sleeps on its own,
    and the NAS never wakes it
    just to check on it
  end note
```

### ⚖️ Fair sharing: why one person can't slow everyone down

```mermaid
flowchart LR
  A["👩 browsing"] --> W["🌐 NAS<br/>16 workers"]
  B["👨 searching the whole disk"] --> S{{"🔍 2 search slots"}}
  C["🧒 downloading a big zip"] --> Z{{"🗜️ 2 zip slots"}}
  D["👵 opening new photos"] --> T{{"🖼️ 2 thumbnail slots"}}
  S --> W
  Z --> W
  T --> W
  W --> R["⚡ normal clicks stay fast"]
```

Heavy jobs wait their turn in their own small lane, so browsing and opening files stay quick for everyone else.

### 🧪 Run the test on your own NAS

```bash
# make a member account in Admin (no 2-step), then from any PC with Python 3:
python3 tools/loadtest.py --url http://<pi-address> --user tester 5 10 20
```

It only reads (never changes or deletes anything) and prints the same table as above.

<sub>Fine print: one test PC on 2.4 GHz Wi-Fi sent all the clicks, so "open file" times include that Wi-Fi link. On the real NAS the photos live on a USB hard disk, while the test copy used the SD card. Rest-mode timers were shortened for the test (5 and 30 minutes on the real NAS).</sub>

---

## 🧰 What you need

- **Raspberry Pi 5** (a Pi 4 works too) with Raspberry Pi OS **Bookworm** (any username)
- A **USB hard disk** (exFAT, NTFS, FAT32 or ext4). Plug it into a **blue USB 3 port**, about 4× faster than black USB 2
- *(optional)* a **second USB disk** for backups
- A network cable to the router is best; 5 GHz Wi-Fi is fine

## 🚀 Install: one line

Open a terminal on the Pi (or SSH / PuTTY into it) and paste:

```bash
curl -fsSL https://raw.githubusercontent.com/dineshpalsingh1989/home-nas/main/get.sh | bash
```

It asks you **three simple things**, then does the rest:

```text
🍓 Home NAS installer

1/3  Where should files be stored?
  1) Backup Plus  /dev/sda1 · 932GB · exfat
  0) No USB disk, use the SD card
Choose [1]: 1
Use Backup Plus (932GB, exfat) for the NAS?
Nothing on it is erased. Your existing files stay and show up as "Hard Disk" for admins.
[Y/n]: y
✓ /dev/sda1 is mounted at /mnt/nas and will be every time the Pi starts

2/3  Admin account
Admin username [admin]: alex
Admin password (at least 6 characters): ••••••••
Type it again: ••••••••

3/3  Installing (takes a few minutes the first time)
ALL TESTS PASSED

✅ Home NAS is ready!

   Open in a browser:   http://192.168.1.50
                  or:   http://raspberrypi.local
   Windows Explorer:    \\192.168.1.50
   Port:                80 (the normal web port, so no number needed)
   Sign in as:          alex with the password you chose
```

**Smart choices it makes for you**

| | |
|---|---|
| 🔌 **Web port** | Uses **80** if it's free, so the address needs no number. If something else already uses it (like Pi-hole), it picks the next free port (8080, 8081, …) and shows it. Running the installer again keeps the same port. |
| 💾 **Disk** | Lists your USB disks and **never formats them**. Sets them up to mount every time the Pi starts. Works with exFAT, NTFS, FAT32 and ext4. |
| 🌐 **Network** | Windows sharing is limited to this Pi's own home network, detected automatically. |
| 👤 **User** | Works with any Linux username, not just `pi`. |
| ♻️ **Run it again** | Safe. Keeps your accounts, port, disk and settings, and just updates. |

Then sign in ➜ turn on **2-step verification** (Settings) ➜ add your family (Admin).

<details>
<summary>Install by hand instead</summary>

```bash
# 1. mount your disk at /mnt/nas (exFAT example; uid/gid 33 = www-data, which the NAS runs as)
echo 'UUID=XXXX-XXXX /mnt/nas exfat defaults,nofail,uid=33,gid=33,dmask=0007,fmask=0007,iocharset=utf8,x-systemd.device-timeout=15 0 0' | sudo tee -a /etc/fstab
sudo mkdir -p /mnt/nas && sudo systemctl daemon-reload && sudo mount /mnt/nas
# 2. download and install
git clone https://github.com/dineshpalsingh1989/home-nas.git ~/nas-app
bash ~/nas-app/install.sh                 # prints the address; first admin password is in admin-password.txt
```
</details>

## 🔄 Updating

**Settings ➜ Updates ➜ Check for updates ➜ Update now.** Or from a terminal:

```bash
bash ~/nas-app/update.sh
```

The Pi downloads the newest version from GitHub, **runs the tests on the Pi itself**, and restarts.
If the new version fails its tests, it **goes back to the version you had** automatically. Your accounts, settings and files are never touched.

```mermaid
flowchart LR
  A["🔍 Check GitHub"] --> B{"New version?"}
  B -- no --> Z["✅ Up to date"]
  B -- yes --> C["⬇️ git pull"] --> D["🧪 Run tests on the Pi"]
  D -- pass --> E["🔁 Restart services"] --> F["🎉 Updated"]
  D -- fail --> G["↩️ Go back to the old version"]
```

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
app.py              backend: API, auth, shares, backup, drives, thumbnails (one file)
test_app.py         self-check, runs during install
static/index.html   web app: layout and styles
static/app.js       web app: everything you click
static/share.*      public page for share links
dashboard.py        home dashboard: weather, haze, internet, news (its own port)
static/dash.*       home dashboard page
static/icon*, manifest.json   app icon for "Add to Home Screen"
config/             Samba, MiniDLNA, account-sync helper
nas.service         systemd unit (waits for the disk to be mounted)
get.sh              one-line installer: asks for disk + admin, then runs install.sh
install.sh          sets everything up, picks a free port (safe to run again)
update.sh           update from GitHub, with automatic roll-back
tools/loadtest.py   simulate several people at once and measure speed (read-only)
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

They cover sign-in, CSRF, path traversal, chunked upload, HTML-as-text, rename/move/search, trash and restore, the admin panel, 2-step codes (RFC 6238 test vector), lockout, zips, share links (passwords, escaping a shared folder), the rsync backup engine, thumbnails (photo, transparent PNG, broken file, video), folder sizes, phone-backup dedupe and live activity.
They run on every push with **GitHub Actions**.

## 🤝 Contributing

Issues and pull requests are welcome. Please run `python3 test_app.py` before sending a change.
Found a security problem? See **[SECURITY.md](SECURITY.md)**.

## 📄 License

[MIT](LICENSE)

## 🛣️ Roadmap

- [x] Photo thumbnails and grid view *(v1.1)*
- [x] Phone photo backup *(v1.1)*
- [x] Live activity *(v1.1)*
- [ ] Phone alerts (Telegram) when a backup fails, the disk fills up or someone keeps failing to sign in
- [ ] Storage limits per user
- [ ] Photo timeline (by date taken) and albums

---

<div align="center"><sub>Made with 🍓 on a Raspberry Pi 5</sub></div>
