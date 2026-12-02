# Installs or updates Home NAS. Run by get.sh, by update.sh, or by hand: bash install.sh
# Safe to run again: it keeps the port, accounts and settings it already has.
set -e
cd "$(dirname "$0")"
APP_DIR=$(pwd)
ME=$(id -un)

sudo apt-get update -qq || true   # one broken third-party source shouldn't stop the install
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
  python3-flask python3-waitress python3-qrcode python3-pil ffmpeg samba minidlna smartmontools rsync >/dev/null

python3 test_app.py

# --- web port: keep the one chosen before; otherwise 80 if free (no port in the address), else the next free one
CONF=/etc/home-nas.conf
port_free() { ! ss -ltnH "( sport = :$1 )" | grep -q .; }
NAS_PORT=
[ -f "$CONF" ] && . "$CONF"
if [ -z "$NAS_PORT" ] && systemctl is-active -q nas; then NAS_PORT=8080; fi  # installs before v1.3 always used 8080
if [ -z "$NAS_PORT" ]; then
  for p in 80 8080 8081 8082 8088 8090 8888 9080; do
    if port_free "$p"; then NAS_PORT=$p; break; fi
  done
fi
[ -n "$NAS_PORT" ] || { echo "No free web port found"; exit 1; }
echo "NAS_PORT=$NAS_PORT" | sudo tee "$CONF" >/dev/null

# --- Windows sharing (Samba), accounts mirrored from the web app
sudo groupadd -f nasusers
sudo groupadd -f nasadmin
sudo usermod -aG www-data "$ME"
sudo install -m 755 config/nas-smbuser /usr/local/sbin/nas-smbuser
[ -f /etc/samba/smb.conf.orig ] || sudo cp /etc/samba/smb.conf /etc/samba/smb.conf.orig
# only this Pi's own networks may connect (skip Docker/VPN bridges)
LAN=$(ip -4 -o route show scope link | awk '$3 !~ /^(docker|br-|veth|tailscale|virbr)/ {print $1}' | sort -u | tr '\n' ' ')
LAN=${LAN:-"192.168.0.0/16 10.0.0.0/8 172.16.0.0/12"}
sed "s#@LAN@#$LAN#" config/smb.conf | sudo tee /etc/samba/smb.conf >/dev/null
testparm -s >/dev/null 2>&1 || { echo "smb.conf invalid"; exit 1; }

# --- TV streaming (DLNA) over the Shared folder
[ -f /etc/minidlna.conf.orig ] || sudo cp /etc/minidlna.conf /etc/minidlna.conf.orig
sudo cp config/minidlna.conf /etc/minidlna.conf
sudo usermod -aG www-data minidlna   # read access to the NAS disk
sudo -u www-data mkdir -p /mnt/nas/NAS/shared/Movies   # www-data owns the NAS disk

# services that use the disk wait for it to be mounted
for s in smbd minidlna; do
  sudo mkdir -p /etc/systemd/system/$s.service.d
  printf '[Unit]\nRequiresMountsFor=/mnt/nas\n' | sudo tee /etc/systemd/system/$s.service.d/nas-disk.conf >/dev/null
done

# --- first admin account (asked for by get.sh); created before the service starts
if [ -n "${NAS_ADMIN_USER:-}" ]; then
  printf '%s\n' "$NAS_ADMIN_PASS" | python3 app.py create-admin "$NAS_ADMIN_USER"
fi

# --- the web app (service file adjusted for this user and folder)
sed -e "s#/home/pi/nas-app#$APP_DIR#g" -e "s#^User=pi\$#User=$ME#" nas.service | sudo tee /etc/systemd/system/nas.service >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable nas smbd minidlna >/dev/null 2>&1
sudo systemctl restart nas smbd minidlna
sleep 3
for s in nas smbd minidlna; do echo "$s: $(systemctl is-active $s)"; done

# --- tell the user where to go
IP=$(hostname -I | awk '{print $1}')
SUFFIX=":$NAS_PORT"; [ "$NAS_PORT" = 80 ] && SUFFIX=""
if curl -fsS -o /dev/null "http://localhost:$NAS_PORT/"; then
  B=$'\e[1m' G=$'\e[32m' D=$'\e[2m' N=$'\e[0m'
  echo ""
  echo "${G}${B}✅ Home NAS is ready!${N}"
  echo ""
  echo "   Open in a browser:   ${B}http://$IP$SUFFIX${N}"
  echo "                  or:   http://$(hostname).local$SUFFIX"
  echo "   Windows Explorer:    \\\\$IP"
  if [ "$NAS_PORT" = 80 ]; then
    echo "   Port:                80 ${D}(the normal web port, so no number needed)${N}"
  else
    echo "   Port:                $NAS_PORT ${D}(port 80 is used by another program on this Pi)${N}"
  fi
  [ -f admin-password.txt ] && echo "   First admin password: $(cat admin-password.txt)  ${D}(user: admin, change it in Settings)${N}"
  [ -n "${NAS_ADMIN_USER:-}" ] && echo "   Sign in as:          ${B}$NAS_ADMIN_USER${N} with the password you chose"
  echo ""
else
  echo "Home NAS didn't answer on port $NAS_PORT. See: sudo journalctl -u nas -n 50"
  exit 1
fi
