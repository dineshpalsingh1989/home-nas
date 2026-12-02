#!/bin/bash
# Home NAS one-line installer for Raspberry Pi OS / Debian:
#
#   curl -fsSL https://raw.githubusercontent.com/dineshpalsingh1989/home-nas/main/get.sh | bash
#
# Asks which USB disk to use (never erases it) and for an admin username + password,
# downloads Home NAS, picks a free web port and prints the address to open.
set -euo pipefail

REPO="https://github.com/dineshpalsingh1989/home-nas.git"
BRANCH="${NAS_BRANCH:-main}"
DIR="$HOME/nas-app"
B=$'\e[1m' G=$'\e[32m' Y=$'\e[33m' R=$'\e[31m' D=$'\e[2m' N=$'\e[0m'

say() { printf '%s\n' "$*"; }
die() { say "${R}✗ $*${N}"; exit 1; }
ask() { local v; read -r -p "$1" v </dev/tty; printf '%s' "$v"; }  # stdin is this script, so read the keyboard
human() { numfmt --to=iec --suffix=B "$1" 2>/dev/null || echo "$1 bytes"; }

say ""
say "${B}🍓 Home NAS installer${N}"
say "${D}Your own private cloud on this Raspberry Pi.${N}"
say ""
[ "$(id -u)" -ne 0 ] || die "Run this as your normal user, not as root. It asks for sudo when it needs it."
command -v apt-get >/dev/null || die "This installer needs Raspberry Pi OS or Debian."
[ -r /dev/tty ] || die "Run this in a terminal (it needs to ask you a few questions)."
# "sudo true" (not "sudo -v"): -v asks for a password even when this user's sudo needs none
sudo true || die "Your user needs sudo rights."

# ---------------------------------------------------------------- 1. storage
say "${B}1/3  Where should files be stored?${N}"
use_sd_card() {
  say "${Y}Files will be kept on the SD card. Fine for testing, but a USB disk is faster and safer.${N}"
  sudo mkdir -p /mnt/nas
  sudo chown www-data:www-data /mnt/nas
  sudo chmod 2770 /mnt/nas
}

if mountpoint -q /mnt/nas; then
  say "${G}✓${N} Using the disk already set up at /mnt/nas ($(df -h --output=size /mnt/nas | tail -1 | tr -d ' ') total)"
elif grep -qE '^[^#]\S*\s+/mnt/nas\s' /etc/fstab; then
  sudo mount /mnt/nas 2>/dev/null || die "/mnt/nas is in /etc/fstab but its disk isn't plugged in. Plug it in and run this again."
  say "${G}✓${N} Mounted the disk set up before at /mnt/nas"
else
  mapfile -t PARTS < <(lsblk -J -b -o NAME,PATH,SIZE,FSTYPE,LABEL,UUID,MOUNTPOINT,TRAN,TYPE | python3 -c '
import json, sys
for d in json.load(sys.stdin)["blockdevices"]:
    if d.get("tran") != "usb":
        continue
    for p in d.get("children") or [d]:
        if p.get("fstype") and p.get("uuid"):
            print("|".join(str(p.get(k) or "") for k in ("path", "size", "fstype", "label", "uuid", "mountpoint")))')
  if [ ${#PARTS[@]} -eq 0 ]; then
    say "${Y}No USB disk found.${N} Plug one in and run this again, or continue and keep files on the SD card."
    [[ "$(ask "Continue with the SD card? [y/N]: ")" =~ ^[Yy] ]] || exit 1
    use_sd_card
  else
    i=1
    for line in "${PARTS[@]}"; do
      IFS='|' read -r path size fs label uuid mp <<<"$line"
      say "  ${B}$i)${N} ${label:-Unnamed disk}  ${D}$path · $(human "$size") · $fs${N}"
      i=$((i + 1))
    done
    say "  ${B}0)${N} No USB disk, use the SD card"
    choice=$(ask "Choose [1]: "); choice=${choice:-1}
    [[ "$choice" =~ ^[0-9]+$ ]] && [ "$choice" -le ${#PARTS[@]} ] || die "Not a choice: $choice"
    if [ "$choice" = 0 ]; then
      use_sd_card
    else
      IFS='|' read -r path size fs label uuid mp <<<"${PARTS[$((choice - 1))]}"
      linuxfs=0
      case "$fs" in
        exfat|vfat) type=$fs opts="uid=33,gid=33,dmask=0007,fmask=0007,iocharset=utf8" ;;
        ntfs)       type=ntfs3 opts="uid=33,gid=33,dmask=0007,fmask=0007" ;;
        ext4|ext3|ext2|btrfs|xfs) type=$fs opts="defaults" linuxfs=1 ;;
        *) die "$path is formatted as '$fs', which isn't supported. exFAT, NTFS, FAT32 and ext4 work." ;;
      esac
      say ""
      say "Use ${B}${label:-$path}${N} ($(human "$size"), $fs) for the NAS?"
      say "${D}Nothing on it is erased. Your existing files stay and show up as \"Hard Disk\" for admins.${N}"
      [[ "$(ask "[Y/n]: ")" =~ ^[Nn] ]] && exit 1
      sudo cp -n /etc/fstab /etc/fstab.bak-home-nas
      grep -q "UUID=$uuid" /etc/fstab ||
        echo "UUID=$uuid /mnt/nas $type $opts,nofail,x-systemd.device-timeout=15 0 0" | sudo tee -a /etc/fstab >/dev/null
      sudo findmnt --verify --tab-file /etc/fstab >/dev/null 2>&1 || {
        sudo cp /etc/fstab.bak-home-nas /etc/fstab; die "Couldn't add the disk to /etc/fstab (restored the original)."; }
      [ -n "$mp" ] && sudo umount "$path"
      sudo mkdir -p /mnt/nas
      sudo systemctl daemon-reload
      sudo mount /mnt/nas || die "Couldn't mount $path"
      if [ "$linuxfs" = 1 ]; then  # Linux disks keep real owners: give the NAS its top folder
        sudo chown www-data:www-data /mnt/nas
        sudo chmod 2770 /mnt/nas
      fi
      say "${G}✓${N} $path is mounted at /mnt/nas and will be every time the Pi starts"
    fi
  fi
fi

# ---------------------------------------------------------------- 2. admin account
say ""
say "${B}2/3  Admin account${N}"
has_users() {
  [ -f "$DIR/nas.db" ] && python3 -c 'import sqlite3, sys
sys.exit(0 if sqlite3.connect(sys.argv[1]).execute("SELECT COUNT(*) FROM users").fetchone()[0] else 1)' "$DIR/nas.db" 2>/dev/null
}
if has_users; then
  say "${G}✓${N} Existing accounts found, keeping them"
else
  while :; do
    U=$(ask "Admin username [admin]: "); U=${U:-admin}; U=${U,,}
    [[ "$U" =~ ^[a-z0-9_-]{2,32}$ ]] && break
    say "${Y}Use 2-32 characters: a-z, 0-9, _ or -${N}"
  done
  while :; do
    read -r -s -p "Admin password (at least 6 characters): " P1 </dev/tty; echo
    read -r -s -p "Type it again: " P2 </dev/tty; echo
    [ "$P1" = "$P2" ] && [ ${#P1} -ge 6 ] && break
    say "${Y}The passwords must match and be at least 6 characters.${N}"
  done
  export NAS_ADMIN_USER="$U" NAS_ADMIN_PASS="$P1"
fi

# ---------------------------------------------------------------- 3. download + install
say ""
say "${B}3/3  Installing${N} ${D}(takes a few minutes the first time)${N}"
sudo apt-get update -qq || true   # one broken third-party source shouldn't stop the install
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq git >/dev/null
if [ -d "$DIR/.git" ]; then
  git -C "$DIR" fetch -q --tags origin "$BRANCH"
  git -C "$DIR" checkout -q "$BRANCH"
  git -C "$DIR" merge -q --ff-only "origin/$BRANCH"
elif [ -e "$DIR" ]; then
  die "$DIR already exists but isn't a Home NAS download. Move it away and run this again."
else
  git clone -q -b "$BRANCH" "$REPO" "$DIR"
fi
bash "$DIR/install.sh"
