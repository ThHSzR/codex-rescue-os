#!/usr/bin/env bash
set -Eeuo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
source_iso="${SOURCE_ISO:-$project_dir/work/debian-live-13.8.0-amd64-standard.iso}"
checksums="${SOURCE_SHA512SUMS:-$project_dir/work/SHA512SUMS}"
stage="$project_dir/work/local-live-stage"
output_dir="$project_dir/outputs"
output_iso="$output_dir/rescue-os-debian-13.8.0-amd64.iso"

for tool in grub-script-check xorriso mksquashfs sha512sum; do
  command -v "$tool" >/dev/null || { echo "ferramenta ausente: $tool" >&2; exit 2; }
done
[[ -s "$source_iso" && -s "$checksums" ]] || {
  echo "ISO Debian e SHA512SUMS são necessários; consulte o README." >&2
  exit 2
}
source_name="$(basename -- "$source_iso")"
grep -E "^[[:xdigit:]]{128}[[:space:]].*${source_name//./\\.}$" "$checksums" | (cd "$(dirname -- "$source_iso")" && sha512sum -c -)

mkdir -p "$stage/root/usr/lib/rescue-os" "$stage/root/usr/local/bin" "$output_dir"
cp -a "$project_dir/src/rescue_os" "$stage/root/usr/lib/rescue-os/"
find "$stage/root/usr/lib/rescue-os" -type d -name __pycache__ -prune -exec rm -rf {} +
cat > "$stage/root/usr/local/bin/rescue-os" <<'EOF'
#!/bin/sh
export PYTHONPATH="/usr/lib/rescue-os${PYTHONPATH:+:$PYTHONPATH}"
exec /usr/bin/python3 -m rescue_os.cli "$@"
EOF
chmod 0755 "$stage/root/usr/local/bin/rescue-os"
mksquashfs "$stage/root" "$stage/rescue-os.squashfs" -noappend -comp xz -b 1M -processors 1 -all-root
printf 'filesystem.squashfs\nrescue-os.squashfs\n' > "$stage/filesystem.module"

xorriso -osirrox on -indev "$source_iso" \
  -extract /boot/grub/grub.cfg "$stage/grub.cfg" \
  -extract /isolinux/live.cfg "$stage/isolinux-live.cfg"
sed -i 's/Live system (amd64)/Lazarus OS (amd64)/; s/boot=live components quiet splash/boot=live components persistence persistence-label=RESCUE-PERSIST keyboard-model=abnt2 keyboard-layouts=br quiet splash/' "$stage/grub.cfg"
sed -i 's/Live system (amd64)/Lazarus OS (amd64)/; s/boot=live components quiet splash/boot=live components persistence persistence-label=RESCUE-PERSIST keyboard-model=abnt2 keyboard-layouts=br quiet splash/' "$stage/isolinux-live.cfg"

chmod u+w "$stage/grub.cfg"
printf "\nset default=0\nset timeout_style=hidden\nset timeout=0\n" >> "$stage/grub.cfg"
grub-script-check "$stage/grub.cfg"
grep -qx "label live-amd64" "$stage/isolinux-live.cfg"
printf "default live-amd64\nprompt 0\ninclude live.cfg\n" > "$stage/isolinux.cfg"

rm -f "$output_iso"
xorriso -indev "$source_iso" -outdev "$output_iso" \
  -boot_image any replay \
  -map "$stage/rescue-os.squashfs" /live/rescue-os.squashfs \
  -map "$stage/filesystem.module" /live/filesystem.module \
  -map "$stage/grub.cfg" /boot/grub/grub.cfg \
  -map "$stage/isolinux-live.cfg" /isolinux/live.cfg \
  -map "$stage/isolinux.cfg" /isolinux/isolinux.cfg \
  -commit -end
xorriso -indev "$output_iso" -report_el_torito plain -report_system_area plain
sha256sum "$output_iso" > "$output_dir/rescue-os-debian-13.8.0-amd64.iso.sha256"
printf 'Imagem pronta: %s\n' "$output_iso"
