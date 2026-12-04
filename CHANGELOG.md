# Changelog

## Unreleased

### Fixed
- Dashboard: a "No rain" day shows a sun instead of a rain cloud.

### Docs
- README: Home dashboard section with a cartoon and light/dark screenshots.

## v1.6.1 — 2026-12-04

### Changed
- **New dashboard look:** rounded "bubble" cards. The weather card changes colour with the sky (sunny, cloudy, rain, storm, night), with hour-by-hour and day-by-day bubbles. Haze is a coloured ring. Internet status is a small badge next to the clock.
- **News with pictures:** each story is a card with its photo (a coloured tile for sites that send none, like The Star and Bernama). The newest story with a photo is shown big. Buttons on top show all sites mixed, or one site.
- **Prayer times removed.**

### Fixed
- **Home dashboard loads fast.** All sites are fetched at the same time instead of one after another (about 1 s in total instead of waiting on each), and fetching starts within 2 s of turning it on instead of up to 30 s.
- **Ready straight after a restart:** the last weather, news and prayer times are kept on the USB disk and shown at once while fresh data comes in.
- The page asks again every 2 s until everything has arrived, then every minute.

## v1.6.0 — 2026-12-04

### Added
- **Home dashboard** (Settings ➜ Home dashboard, admins). One switch turns on a page for everyone on the home Wi-Fi, on its **own port** (8081 by default, never the NAS's port). It needs no sign-in and shows no files. It shows:
  - **Weather:** now, the next 12 hours with rain chances, and a 4-day forecast from MET Malaysia (translated to English), plus MET warnings for Selangor.
  - **Haze:** PM2.5 and the air-quality index, with a plain warning when it's unhealthy.
  - **Prayer times** for zone SGR01 from JAKIM e-Solat, with the next one highlighted.
  - **Internet status:** online/offline, response time, and how long it's been up or down.
  - **News** from the sources you tick: 17 English, Malay, international and tech sites. The Star and Bernama come through Google News because their own feeds no longer work.
- Data refreshes in the background (internet every minute, news every 15 min, weather every 30 min), and the page updates itself every minute.

### Notes
- Weather, haze and prayer times are set for Subang Jaya.
- To open it by typing a name instead of the IP, add a Local DNS record in Pi-hole (for example `home` ➜ the Pi's IP), then visit `http://home:8081`.

## v1.5.0 — 2026-12-03

### Added
- **Create account** on the sign-in page: username, optional email, password typed twice (with a live "passwords match" check). New accounts **wait for an admin to approve** them. Admins can change this in Settings: approval needed / anyone / nobody.
- **Sign in with username or email.**
- **Forgot password?** It asks the admin, who sets a **temporary password** (an easy-to-read one is suggested). The person **must choose their own** at the next sign-in, and nothing else works until they do.
- **50 GB of storage per person** by default (admins: no limit). Shown in the sidebar and Settings. Uploads that don't fit are refused with a clear message. Shared and Trash don't count.
- **Request more space** (100 GB to 1 TB, with a reason). Admins see it in **Admin ➜ Requests**.
- **Approval checks the disk:** the Requests page shows the disk size, free space, space **promised to people but not used yet**, and the **room left to give**. An approval that would promise more than the disk can hold is blocked, for storage requests, new accounts and limit changes alike.
- Admin ➜ Users: each person's usage bar, a **Limit** button, and "waiting for approval" / "temp password" badges. A red badge on **Admin** shows waiting requests.

### Notes
- Existing members get the 50 GB default once. Admins stay unlimited.
- Limits apply to uploads through the website. Copies made in Windows File Explorer aren't limited yet.

## v1.4.0 — 2026-12-03

### Added
- **Rest mode.** When nobody has used the NAS for 5 minutes it hands unused memory back to the Pi. Measured: 125 → 73 MB and 106 → 51 MB after a 20-person burst. If it's still large after 30 quiet minutes, it restarts small; sessions live in the database, so nobody is signed out. The next visit wakes it instantly. The status shows on **Drives & System**.
- **Fair sharing.** Heavy jobs take turns: at most 2 whole-disk searches and 2 zip downloads at once (thumbnails already 2). Extra requests wait their turn instead of slowing everyone down.
- **Lets the hard disk sleep.** The health check no longer wakes a sleeping disk, and the Drives page shows **💤 Asleep (saving power)**.

### Measured on a Raspberry Pi 5 (2 GB)
| People at once | Requests/s | Typical response | Errors |
|---|---|---|---|
| 10 | 14 | 48 ms | 0 |
| 20 | 15–26 | 101–296 ms | 0 |

Full results, method and charts: see **Tested on a real Raspberry Pi 5** in the README. Reproduce with `tools/loadtest.py`.

## v1.3.4 — 2026-12-02

### Fixed
- **Search results layout**: long locations (e.g. Windows FileHistory backups) squashed file names to one letter and pushed the Size column off the screen. Columns now have fixed widths, names get the most room, and long locations show their **end** ("…/Customer/North") with the full path on hover.
- While searching, the Upload / New folder buttons are replaced by **Clear search**, and the count reads "5 matches" or "Showing the first 300 matches".

## v1.3.3 — 2026-12-02

### Fixed
- The generated first admin password (`admin-password.txt`) is deleted as soon as `admin` changes its password, so installs and updates stop printing an old password.
- Running the installer on an existing install now also downloads the version labels, so the version shows as e.g. `v1.3.3` instead of `v1.3.1-2-g07b81b6`.

## v1.3.2 — 2026-12-02

### Fixed
- The one-line installer stopped to ask for a sudo password even on Pis where sudo needs none (it used `sudo -v`). It now only asks when your sudo really requires a password.

## v1.3.1 — 2026-12-02

### Fixed
- Updating with the **Update now** button failed and rolled back, because one self-test assumed no update was running while it was itself running inside the update. The roll-back worked as designed and the NAS kept running on the old version.

## v1.3 — 2026-12-02

### Added
- **One-line installer**: `curl -fsSL https://raw.githubusercontent.com/dineshpalsingh1989/home-nas/main/get.sh | bash`
  - lists the USB disks and sets the chosen one to mount at start-up (never formats; exFAT, NTFS, FAT32, ext4)
  - asks for the **admin username and password** instead of generating a random one
  - prints the address, port and Windows path when it's done
- **Smart web port**: uses **80** when it's free (no number in the address), otherwise the next free port. The choice is saved in `/etc/home-nas.conf` and kept on updates.
- `python3 app.py create-admin <name>`: create or reset an admin account from the terminal (password on stdin).

### Changed
- Works with **any Linux username and folder**, not just `pi` / `/home/pi`.
- Windows sharing now allows **this Pi's own network** (detected automatically) instead of a fixed 192.168.0.x range.
- Files made through Windows sharing on Linux-formatted disks are group-writable, so the web app can manage them too.

## v1.2 — 2026-12-02

### Added
- **One-click updates from GitHub** (Settings ➜ Updates): shows the current version, checks for a newer one, lists what changed, and updates with one button.
- `update.sh`: the same thing from a terminal. The new version's tests run on the Pi first, and **if they fail it goes back to the previous version automatically**.
- The update runs in its own background service, so it keeps going while the NAS restarts, and the page reloads by itself when it's done.

## v1.1 — 2026-12-02

### Added
- **Photo & video thumbnails** with a new **grid view** (switch with the list/grid buttons). Generated on the Pi with Pillow and ffmpeg, cached on the disk, and phone photos come out the right way up.
- **Folder sizes**: every folder shows its total size and number of files. They're counted in the background, remembered, and updated as soon as files change.
- **Live activity** (Admin): what each person is doing right now ("Uploading IMG_4410.MOV (64%)", "Watching Kids concert.mp4"), plus every Windows File Explorer connection with its open files and encryption.
- **Phone backup** page: one-tap backup that skips photos already on the NAS (sorted by year-month), a QR code to open the NAS on a phone, and step-by-step guides for automatic backup (FolderSync on Android, PhotoSync on iPhone).
- **App icon** and web app manifest, so "Add to Home Screen" gives a real icon.
- Screenshots, MIT license, GitHub Actions tests, this changelog and a security policy.

### Changed
- Admin tabs renamed to **Users · Live activity · History**.
- Thumbnails are excluded from backups and hidden from Windows sharing.

## v1.0 — 2026-12-02

First release: accounts with private and shared folders, drag-and-drop uploads with live speed, previews, share links, zip downloads, 30-day trash, scheduled backups to a second USB drive, drives page, Windows sharing (SMB3), TV streaming (DLNA), 2-step verification, lockouts, strict CSP and a full activity log.
