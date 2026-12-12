#!/usr/bin/env bash
# Download the data deposit (GitHub release "data-v1") into data/ and check it against data/SHA256SUMS.
#   bash data/get_data.sh
set -euo pipefail
cd "$(dirname "$0")"
REPO="Rengo33/thesis-submission-afd-german-parliaments"
if ! command -v gh >/dev/null || ! gh release download data-v1 -R "$REPO" -p deposit.tar.gz --clobber; then
  curl -fL "https://github.com/$REPO/releases/download/data-v1/deposit.tar.gz" -o deposit.tar.gz
fi
tar -xzf deposit.tar.gz
rm deposit.tar.gz
shasum -a 256 -c SHA256SUMS
