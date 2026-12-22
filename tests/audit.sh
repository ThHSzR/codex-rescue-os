#!/usr/bin/env bash
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
printf '%s\n' '#!/bin/sh' 'echo Kingston' > "$d/lsblk"
printf '%s\n' '#!/bin/sh' 'echo 480M' > "$d/lsusb"
chmod +x "$d"/*
run() { PATH="$d" /bin/bash scripts/audit.sh 2>&1; }
out=$(run)
[[ $out == *Kingston*480M* ]]
rm "$d/lsusb"
out=$(run)
[[ $out == *'usbutils ausente'* ]]
printf '%s\n' '#!/bin/sh' 'exit 1' > "$d/lsblk"
if run; then exit 1; fi
echo 'OK: USB, ausência de usbutils e falha de lsblk'
