#!/usr/bin/env bash
set -Eeuo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
install_log="$project_dir/audit/v1/evidence/install-usb.log"
mkdir -p "$(dirname -- "$install_log")"
exec > >(tee -a "$install_log") 2>&1
trap 'status=$?; printf "FALHA: linha %s, comando %s, status %s\n" "$LINENO" "$BASH_COMMAND" "$status" >&2' ERR
printf '\nInstalação iniciada: %s\n' "$(date --iso-8601=seconds)"
iso="${RESCUE_ISO:-$project_dir/outputs/rescue-os-debian-13.8.0-amd64.iso}"
iso_sum="$iso.sha256"
usb_id="/dev/disk/by-id/usb-Kingston_DataTraveler_2.0_SERIAL_LOCAL-0:0"
expected_model="DataTraveler_2.0"
expected_serial="Kingston_DataTraveler_2.0_SERIAL_LOCAL-0:0"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Use sudo para executar esta etapa local de gravação." >&2
  exit 2
fi
for tool in dd cmp blockdev udevadm lsblk findmnt umount sfdisk mkfs.ext4 e2fsck; do
  command -v "$tool" >/dev/null || { echo "ferramenta ausente: $tool" >&2; exit 2; }
done
[[ -s "$iso" && -s "$iso_sum" ]] || { echo "ISO validada e checksum são necessários." >&2; exit 2; }
(cd "$(dirname -- "$iso")" && sha256sum -c "$(basename -- "$iso_sum")")
[[ -b "$usb_id" ]] || { echo "by-id USB não existe: $usb_id" >&2; exit 3; }
device="$(readlink -f -- "$usb_id")"
udev="$(udevadm info --query=property --name="$device")"
grep -Fx "ID_MODEL=$expected_model" <<<"$udev"
grep -Fx "ID_SERIAL=$expected_serial" <<<"$udev"
[[ "$(lsblk -dn -o TRAN "$device" | xargs)" == usb ]]
[[ "$(lsblk -dn -o RM "$device" | xargs)" == 1 ]]
iso_size="$(stat -c %s "$iso")"
capacity="$(blockdev --getsize64 "$device")"
(( capacity > iso_size + 1073741824 )) || { echo "USB sem espaço de reserva suficiente." >&2; exit 3; }

while read -r partition; do
  [[ "$partition" == "$device" ]] && continue
  mountpoint="$(findmnt -rn -S "$partition" -o TARGET || true)"
  [[ -z "$mountpoint" ]] || umount -- "$partition"
done < <(lsblk -nrpo NAME "$device")

sync
dd if="$iso" of="$device" bs=8M iflag=fullblock conv=fsync status=progress
sync
cmp -n "$iso_size" "$iso" "$device"

# The official ISO is MBR-isohybrid; Linux reads its DOS partition entries.
# Append a third entry after the ISO, preserving both original boot entries.
start_sector=$(( ((iso_size / 512 + 32768 + 2047) / 2048) * 2048 ))
(( capacity / 512 > start_sector + 1048576 )) || { echo "Sem espaço para persistência." >&2; exit 4; }
printf 'start=%s, type=83\n' "$start_sector" | sfdisk --append "$device"
udevadm settle
partition="${device}3"
[[ -b "$partition" ]] || { echo "Não encontrei a partição persistente recém-criada." >&2; exit 5; }
mkfs.ext4 -F -L RESCUE-PERSIST "$partition"
mountpoint="/mnt/rescue-os-persist-$$"
mkdir -p "$mountpoint"
mount "$partition" "$mountpoint"
printf '/ union\n' > "$mountpoint/persistence.conf"
sync
umount "$mountpoint"
rmdir "$mountpoint"
e2fsck -fn "$partition"
cmp -i 512:512 -n "$((iso_size - 512))" "$iso" "$device"
lsblk -o NAME,MODEL,SERIAL,TRAN,RM,SIZE,FSTYPE,LABEL,MOUNTPOINTS "$device"
echo "Gravação, leitura independente, partição e persistence.conf validados."
