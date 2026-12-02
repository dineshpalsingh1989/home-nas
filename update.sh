#!/bin/bash
# Update Home NAS from GitHub. If the new version's tests fail, it goes back to the old one.
# Run by hand (bash update.sh) or from Settings → Updates in the web app.
cd "$(dirname "$0")" || exit 1
old=$(git rev-parse HEAD)
echo "Current version: $(git describe --tags --always)"
if ! git fetch -q --tags origin || ! git merge -q --ff-only origin/main; then
  echo "UPDATE FAILED: could not download the new version (no internet, or files were changed on the Pi)"
  exit 1
fi
if [ "$(git rev-parse HEAD)" = "$old" ]; then
  echo "UPDATE OK: already up to date"
  exit 0
fi
echo "New version: $(git describe --tags --always)"
if bash install.sh; then
  echo "UPDATE OK $(git describe --tags --always)"
else
  echo "UPDATE FAILED: the new version did not pass its tests, going back to the previous version"
  git reset -q --hard "$old"
  bash install.sh
  exit 1
fi
