#!/usr/bin/env bash
set -Eeuo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
release="${DEBIAN_RELEASE:-stable}"
architecture="${ARCHITECTURE:-amd64}"
build_dir="${BUILD_DIR:-$project_dir/work/live-build}"
output_dir="${OUTPUT_DIR:-$project_dir/outputs}"

for tool in lb xorriso mksquashfs; do
  command -v "$tool" >/dev/null || { echo "ferramenta ausente: $tool" >&2; exit 2; }
done
if [[ "$(id -u)" -eq 0 && "${RESCUE_ALLOW_ROOT_BUILD:-0}" != 1 ]]; then
  echo "Build root exige RESCUE_ALLOW_ROOT_BUILD=1 explicitamente." >&2
  exit 2
fi
if [[ -e "$build_dir" ]]; then
  echo "Diretório de build já existe; use outro BUILD_DIR para preservar o estado: $build_dir" >&2
  exit 2
fi
mkdir -p "$build_dir" "$output_dir"
cp -a "$project_dir/debian/config/." "$build_dir/config/"
cp -a "$project_dir/config/includes.chroot/." "$build_dir/config/includes.chroot/"
chmod 0755 "$build_dir/config/includes.chroot/usr/local/bin/rescue-os"

(
  cd "$build_dir"
  lb config --distribution "$release" --architectures "$architecture" \
    --binary-images iso-hybrid --archive-areas "main contrib non-free-firmware" \
    --bootappend-live "boot=live components persistence persistence-label=RESCUE-PERSIST keyboard-model=abnt2 keyboard-layouts=br"
  lb build
)

iso="$build_dir/live-image-$architecture.hybrid.iso"
[[ -s "$iso" ]] || { echo "ISO esperada não encontrada: $iso" >&2; exit 1; }
install -m 0644 "$iso" "$output_dir/rescue-os-$release-$architecture.iso"
(cd "$output_dir" && sha256sum "rescue-os-$release-$architecture.iso" > SHA256SUMS)
printf 'Imagem gerada: %s\n' "$output_dir/rescue-os-$release-$architecture.iso"
