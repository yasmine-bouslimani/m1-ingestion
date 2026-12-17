#!/usr/bin/env bash
set -euo pipefail

case $(uname -m) in
  x86_64) arch=amd64; digest=3cb3b788cd8fee3405599af32ac06a47f19d9087b4beed57239befe765f2b7d7 ;;
  aarch64) arch=arm64; digest=b9fc4cc129c76422b05bb78e3604c5e1df6c8ef3611f3a32e9d1f53762f94a1f ;;
  *) echo "Architecture sans archive vérifiée pour cet atelier" >&2; exit 1 ;;
esac
mkdir -p .runtime/seaweedfs
cd .runtime/seaweedfs
archive="linux_$arch.tar.gz"
if [[ ! -f $archive ]]; then
  curl -fSsL "https://github.com/seaweedfs/seaweedfs/releases/download/4.58/$archive" -o "$archive.part"
  mv "$archive.part" "$archive"
fi
printf '%s  %s\n' "$digest" "$archive" | sha256sum -c -
tar -xzf "$archive" weed
./weed version
