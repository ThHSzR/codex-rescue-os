#!/usr/bin/env bash
set -euo pipefail
echo 'Discos e partições (bytes)'
lsblk --bytes --output NAME,TYPE,SIZE,MODEL,TRAN,RM,RO,FSTYPE
echo 'Topologia USB'
if command -v lsusb >/dev/null; then
    lsusb -t || echo 'Topologia indisponível' >&2
else
    echo 'usbutils ausente' >&2
fi
