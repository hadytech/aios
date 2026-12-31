#!/bin/sh
set -eu
export DEBIAN_FRONTEND=noninteractive DEBFULLNAME=AIOS DEBEMAIL=devel@aios.invalid DEB_BUILD_OPTIONS=nocheck
cd /build/calamares-*/
rm -f "lang/calamares_uz@xorazm.ts"; rm -rf "lang/python/uz@xorazm"
sed -i "s/ uz@xorazm//" CMakeLists.txt
grep -c "xorazm" CMakeLists.txt || true
rm -f debian/changelog.dch
sed -i "s/+aios1/+aios1/" debian/changelog
yes "" | dch --local +aios "Uzbek (new alphabet) and Turkmen only." || true
head -1 debian/changelog
dpkg-buildpackage -b -us -uc -j10 >/build/log2.txt 2>&1
rm -f /out/calamares_*; cp ../calamares_*+aios*_amd64.deb /out/
echo BUILD_OK > /out/status
