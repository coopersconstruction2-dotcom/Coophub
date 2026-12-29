#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${HOME}/coop"
CLEAN_DIR="${TMPDIR:-${HOME}/.cache}/coop_clean_push"
BUNDLE_SRC="${TMPDIR:-${HOME}/.cache}/coop_backup.bundle"
REMOTE_DIR="${HOME}/coop-remotes/coop.git"
RELEASE_DIR="${HOME}/coop-releases"
TAG="coop-release-$(date +%Y%m%d)"

mkdir -p "${REMOTE_DIR}" "${RELEASE_DIR}"

if [ ! -d "${REMOTE_DIR}/objects" ]; then
  git init --bare "${REMOTE_DIR}"
fi

if [ -d "${REPO_DIR}/.git" ]; then
  git -C "${REPO_DIR}" bundle create "${BUNDLE_SRC}" --all
fi

git -C "${CLEAN_DIR}" remote remove origin 2>/dev/null || true
git -C "${CLEAN_DIR}" remote add origin "${REMOTE_DIR}"
git -C "${CLEAN_DIR}" push -u --force origin wip/direct-publish

git -C "${CLEAN_DIR}" archive --format=tar.gz --prefix="${TAG}/" wip/direct-publish > "${RELEASE_DIR}/${TAG}.tar.gz"
if [ -f "${BUNDLE_SRC}" ]; then
  cp "${BUNDLE_SRC}" "${RELEASE_DIR}/${TAG}.bundle"
fi

for f in \
  "${TMPDIR:-${HOME}/.cache}/coop_demo_receipt.json" \
  "${TMPDIR:-${HOME}/.cache}/invoice_INV-2026-1224-01.txt" \
  "${TMPDIR:-${HOME}/.cache}/coop_receipt_client_02.json" \
  "${TMPDIR:-${HOME}/.cache}/invoice_INV-2026-1224-02.txt"
do
  [ -f "$f" ] && cp "$f" "${RELEASE_DIR}/"
done

(
  cd "${RELEASE_DIR}"
  rm -f SHA256SUMS.txt
  sha256sum * > SHA256SUMS.txt
  sha256sum -c SHA256SUMS.txt
)

echo "SHIP_LOCAL_OK: ${TAG} -> ${REMOTE_DIR} & ${RELEASE_DIR}"

mkdir -p "/data/data/com.termux/files/home/storage/shared/coop-backups" && cp -a ~/coop-releases ~/coop-remotes/coop.git "/data/data/com.termux/files/home/storage/shared/coop-backups/" && tar -czf "/data/data/com.termux/files/home/storage/shared/coop-backups/coop-vault-20261224.tar.gz" -C ~ coop-releases coop-remotes/coop.git && sha256sum "/data/data/com.termux/files/home/storage/shared/coop-backups/coop-vault-20261224.tar.gz" "/data/data/com.termux/files/home/storage/shared/coop-backups/OUTREACH_PACKET_20261224.txt" > "/data/data/com.termux/files/home/storage/shared/coop-backups/VAULT_SHA256SUMS.txt"
