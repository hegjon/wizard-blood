#!/bin/bash
# tools/build-static.sh [ARCH...]: static musl binaries in dist/ (default: x86_64 and aarch64).
# Blood links musl against a Debian-style sysroot; the packages are unpacked into .sysroot/ once.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD/.sysroot
pool=http://deb.debian.org/debian/pool/main

# fetch DIR PATTERN: the newest package in DIR whose name matches, unpacked into the sysroot
fetch() {
  local deb
  deb=$(curl -fsS "$pool/$1/" | grep -oE "$2" | sort -uV | tail -1)
  curl -fsS -o "$root/$deb" "$pool/$1/$deb"
  bsdtar -xOf "$root/$deb" 'data.tar*' | bsdtar -xf - -C "$root"
  rm "$root/$deb"
}

mkdir -p "$root" dist
[[ -f $root/usr/lib/x86_64-linux-musl/crt1.o ]] || fetch m/musl 'musl-dev_[^"<>]*_amd64\.deb'
[[ -f $root/usr/lib/aarch64-linux-musl/crt1.o ]] || fetch m/musl 'musl-dev_[^"<>]*_arm64\.deb'
gcc=$root/usr/lib/gcc/aarch64-linux-gnu/14
[[ -f $gcc/crtend.o ]] || fetch g/gcc-14 'libgcc-14-dev_[^"<>]*_arm64\.deb'
mkdir -p "$root/cc"
printf '#!/bin/sh\nexec %s -B%q -L%q "$@"\n' "$(command -v clang)" "$gcc" "$gcc" >"$root/cc/clang"
chmod +x "$root/cc/clang"

tools/gen-templates.py --check
for arch in "${@:-x86_64 aarch64}"; do
  for a in $arch; do
    cc=(); [[ $a == "$(uname -m)" ]] || cc=(BLOOD_CC="$root/cc/clang")
    env "${cc[@]}" BLOOD_MUSL_SYSROOT="$root" \
      blood build --opt s --lto full --target "$a-unknown-linux-musl" -o "dist/omarchy-wizard-blood-$a"
  done
done
ls -l dist
