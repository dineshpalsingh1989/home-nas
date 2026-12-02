# Runs on the Pi after files are copied to ~/nas-app. Safe to run again.
set -e
cd ~/nas-app
sudo apt-get update -qq || true   # a dead ntop repo on this Pi errors; Debian repos still refresh
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
  python3-flask python3-waitress python3-qrcode python3-pil ffmpeg samba minidlna smartmontools rsync >/dev/null

python3 test_app.py

# --- Windows sharing (Samba), accounts mirrored from the web app ---
sudo groupadd -f nasusers
sudo groupadd -f nasadmin
sudo install -m 755 config/nas-smbuser /usr/local/sbin/nas-smbuser
[ -f /etc/samba/smb.conf.orig ] || sudo cp /etc/samba/smb.conf /etc/samba/smb.conf.orig
sudo cp config/smb.conf /etc/samba/smb.conf
testparm -s >/dev/null 2>&1 || { echo "smb.conf invalid"; exit 1; }

# --- TV streaming (DLNA) over the Shared folder ---
[ -f /etc/minidlna.conf.orig ] || sudo cp /etc/minidlna.conf /etc/minidlna.conf.orig
sudo cp config/minidlna.conf /etc/minidlna.conf
sudo usermod -aG www-data minidlna   # read access to the exFAT disk
sudo mkdir -p /mnt/nas/NAS/shared/Movies

# services that use the disk wait for it to be mounted
for s in smbd minidlna; do
  sudo mkdir -p /etc/systemd/system/$s.service.d
  printf '[Unit]\nRequiresMountsFor=/mnt/nas\n' | sudo tee /etc/systemd/system/$s.service.d/nas-disk.conf >/dev/null
done

# --- the web app ---
sudo cp nas.service /etc/systemd/system/nas.service
sudo systemctl daemon-reload
sudo systemctl enable nas smbd minidlna >/dev/null 2>&1
sudo systemctl restart nas smbd minidlna
sleep 3
for s in nas smbd minidlna; do echo "$s: $(systemctl is-active $s)"; done
curl -s -o /dev/null -w "web page: HTTP %{http_code}\n" http://localhost:8080/
