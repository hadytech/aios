#!/bin/sh
set -eu
export DEBIAN_FRONTEND=noninteractive DEBFULLNAME=AIOS DEBEMAIL=devel@aios.invalid DEB_BUILD_OPTIONS=nocheck
cd /build2/gnome-control-center-48.4
python3 /gccpatch.py
apt-get build-dep -y -q gnome-control-center >/build2/bd.log 2>&1
rm -f debian/changelog.dch
yes "" | dch --local +aios "About page: AIOS description, social links, support cards." || true
dpkg-buildpackage -b -us -uc -j10 >/build2/log.txt 2>&1
cp ../gnome-control-center_*+aios1_amd64.deb /out/
echo BUILD_OK > /out/status
