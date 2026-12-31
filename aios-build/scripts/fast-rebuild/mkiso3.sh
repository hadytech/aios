#!/bin/sh
set -eu
T=/root/aios-test
st() { echo "$(date +%T) $*" >> $T/mkiso3.status; }
: > $T/mkiso3.status
rm -f $T/filesystem-new.squashfs
mksquashfs /mnt/fin $T/filesystem-new.squashfs -comp zstd -Xcompression-level 15 -b 131072 -noappend -no-progress -processors 10 -e proc sys run/udev > $T/mksq.log 2>&1
st "squashfs done"
rm -rf $T/cfgv; mkdir $T/cfgv
MAPS=""
for f in boot/grub/grub.cfg boot/grub/loopback.cfg; do
  xorriso -osirrox on -indev $T/aios-new.iso -extract /$f $T/cfgv/$(basename $f) >/dev/null 2>&1 || continue
  sed -i 's/uz_UZ.UTF-8@xorazm/uz_UZ.UTF-8/g' $T/cfgv/$(basename $f)
  MAPS="$MAPS -map $T/cfgv/$(basename $f) /$f"
done
rm -f $T/aios-v4.iso
xorriso -indev $T/aios-new.iso -outdev $T/aios-v4.iso -boot_image any replay -map $T/filesystem-new.squashfs /live/filesystem.squashfs $MAPS -commit > $T/xorriso.log 2>&1
sha256sum $T/aios-v4.iso > $T/aios-v4.iso.sha256
rm -rf $T/cfgd; mkdir $T/cfgd; cp $T/cfgv/grub.cfg $T/cfgd/grub.cfg
sed -i "s#boot=live#boot=live systemd.debug_shell=/dev/ttyS1#g" $T/cfgd/grub.cfg
rm -f $T/aios-v4dbg.iso
xorriso -indev $T/aios-v4.iso -outdev $T/aios-v4dbg.iso -boot_image any replay -map $T/cfgd/grub.cfg /boot/grub/grub.cfg -commit >/dev/null 2>&1
st ALL_DONE
