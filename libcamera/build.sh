#!/bin/sh
# Cross-build the patched libcamera and soft IPA for aarch64. Run it inside a
# Debian trixie container, with a patched libcamera v0.8.0 tree at /src:
#
#   git clone -b v0.8.0 https://git.libcamera.org/libcamera/libcamera.git src
#   git -C src am "$PWD"/libcamera/*.patch
#   mkdir out && cp libcamera/build.sh out/
#   podman run --rm -v ./src:/src:Z -v ./out:/out:Z docker.io/library/debian:trixie sh /out/build.sh
#
# The prefix must match the target, and the RPATH has to go, or libcamera
# thinks it is running from its build tree and can't find the IPA proxy.
set -e
export DEBIAN_FRONTEND=noninteractive
dpkg --add-architecture arm64
apt-get -qq update
apt-get -qq install -y meson ninja-build pkg-config g++-aarch64-linux-gnu python3-yaml python3-ply python3-jinja2 libyaml-dev:arm64 libssl-dev:arm64 libgnutls28-dev:arm64 libudev-dev:arm64 libevent-dev:arm64 libjpeg62-turbo-dev:arm64 libegl-dev:arm64 libgles-dev:arm64 libgbm-dev:arm64 libdrm-dev:arm64 openssl patchelf >/dev/null
cd /src
cat > /tmp/cross.ini <<X
[binaries]
c = 'aarch64-linux-gnu-gcc'
cpp = 'aarch64-linux-gnu-g++'
strip = 'aarch64-linux-gnu-strip'
pkg-config = 'pkg-config'
[properties]
pkg_config_libdir = '/usr/lib/aarch64-linux-gnu/pkgconfig:/usr/share/pkgconfig'
[host_machine]
system = 'linux'
cpu_family = 'aarch64'
cpu = 'aarch64'
endian = 'little'
X
rm -rf /out/build
meson setup /out/build --buildtype=release --prefix=/usr --libdir=lib/aarch64-linux-gnu --libexecdir=libexec --sysconfdir=/etc --cross-file /tmp/cross.ini -Dpipelines=simple,uvcvideo -Dipas=softisp -Dcam=disabled -Dqcam=disabled -Dgstreamer=disabled -Dv4l2=disabled -Ddocumentation=disabled -Dtest=false -Dlc-compliance=disabled -Dpycamera=disabled -Dtracing=disabled -Dwerror=false >/out/setup.log
ninja -C /out/build src/ipa/softisp/ipa_softisp.so src/libcamera/libcamera.so.0.8.0 >/out/ninja.log || { tail -30 /out/ninja.log; exit 1; }
aarch64-linux-gnu-strip -o /out/libcamera.so.0.8.0 /out/build/src/libcamera/libcamera.so.0.8.0
aarch64-linux-gnu-strip -o /out/ipa_softisp.so /out/build/src/ipa/softisp/ipa_softisp.so
patchelf --remove-rpath /out/libcamera.so.0.8.0; patchelf --remove-rpath /out/ipa_softisp.so
echo BUILT
