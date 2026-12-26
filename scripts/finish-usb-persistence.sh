#!/usr/bin/env bash
set -Eeuo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
install_log="$project_dir/audit/v1/evidence/install-usb.log"
exec > >(tee -a "$install_log") 2>&1
trap 'status=$?; printf "FALHA: linha %s, comando %s, status %s\n" "$LINENO" "$BASH_COMMAND" "$status" >&2' ERR
printf '\nRetomada da persistência: %s\n' "$(date --iso-8601=seconds)"
[[ "$(id -u)" -eq 0 ]] || { echo "Execute com sudo bash." >&2; exit 2; }

iso="$project_dir/outputs/rescue-os-debian-13.8.0-amd64.iso"
usb_id="/dev/disk/by-id/usb-Kingston_DataTraveler_2.0_SERIAL_LOCAL-0:0"
[[ -b "$usb_id" ]] || { echo "Kingston by-id ausente." >&2; exit 3; }
device="$(readlink -f -- "$usb_id")"
udev="$(udevadm info --query=property --name="$device")"
grep -Fx 'ID_MODEL=DataTraveler_2.0' <<<"$udev"
grep -Fx 'ID_SERIAL=Kingston_DataTraveler_2.0_SERIAL_LOCAL-0:0' <<<"$udev"
[[ "$(lsblk -dn -o TRAN "$device" | xargs)" == usb ]]
[[ "$(lsblk -dn -o RM "$device" | xargs)" == 1 ]]
(cd "$(dirname -- "$iso")" && sha256sum -c "$(basename -- "$iso").sha256")

iso_size="$(stat -c %s "$iso")"
capacity="$(blockdev --getsize64 "$device")"
start_sector=$(( ((iso_size / 512 + 32768 + 2047) / 2048) * 2048 ))
(( capacity / 512 > start_sector + 1048576 ))
for partition in "${device}1" "${device}2" "${device}3"; do
  if findmnt -rn -S "$partition" -o TARGET; then
    echo "Partição montada: $partition" >&2
    exit 4
  fi
done

# The first installation already compared every ISO byte before sgdisk failed.
# Reconfirm those bytes before modifying only the MBR partition-entry area.
cmp -n "$iso_size" "$iso" "$device"
table="$(sfdisk --dump "$device")"
grep -Eq "^${device}1 : start=[[:space:]]*64, size=[[:space:]]*3949376, type=0, bootable$" <<<"$table"
grep -Eq "^${device}2 : start=[[:space:]]*4384, size=[[:space:]]*6656, type=ef$" <<<"$table"
! grep -Eq "^${device}3 :" <<<"$table"
printf 'start=%s, type=83\n' "$start_sector" | sfdisk --append "$device"
udevadm settle
partition="${device}3"
[[ -b "$partition" ]] || { echo "Partição 3 não apareceu." >&2; exit 5; }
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
echo 'PASSOU: boot híbrido preservado, partição RESCUE-PERSIST criada, conteúdo e filesystem verificados.'
