#!/bin/sh
# Write the AIOS ISO to a USB stick and add a "persistence" partition, so the live system
# keeps files and settings between boots (choose "AIOS'ni sınaş, özgärişlärni saqlap" in the boot menu).
#   sudo sh make-live-usb.sh aios-1-amd64.hybrid.iso /dev/sdX [--encrypt]
# Everything on /dev/sdX is erased.
set -eu
ISO="$1"; DEV="$2"; ENC="${3:-}"
[ "$(id -u)" -eq 0 ] || { echo "sudo bilän işgä tüşiring"; exit 1; }
[ -b "$DEV" ] || { echo "$DEV qurilma emas"; exit 1; }
lsblk "$DEV"
printf "%s dagı hämmä maʼlumat öçädir. Davam ättiriş üçün AIOS yazıng: " "$DEV"; read -r ok
[ "$ok" = "AIOS" ] || exit 1
dd if="$ISO" of="$DEV" bs=4M status=progress conv=fsync
sync
# new partition after the ISO, using the rest of the stick
END=$(parted -s "$DEV" unit MiB print | awk '/^ *[0-9]/{e=$3} END{gsub("MiB","",e); print int(e)+1}')
parted -s "$DEV" mkpart primary "${END}MiB" 100%
partprobe "$DEV"; sleep 2
P=$(lsblk -lnpo NAME "$DEV" | tail -1)
if [ "$ENC" = "--encrypt" ]; then
  cryptsetup luksFormat --type luks2 "$P"
  cryptsetup open "$P" aios-persist
  mkfs.ext4 -F -L persistence /dev/mapper/aios-persist
  M=$(mktemp -d); mount /dev/mapper/aios-persist "$M"
else
  mkfs.ext4 -F -L persistence "$P"
  M=$(mktemp -d); mount "$P" "$M"
fi
echo "/ union" > "$M/persistence.conf"
umount "$M"; [ "$ENC" = "--encrypt" ] && cryptsetup close aios-persist
echo "Tayyar: $DEV dan AIOS'ni ornatmasdan sınaş va özgärişlärni saqlaş mumkin."
