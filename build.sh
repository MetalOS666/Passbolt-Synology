#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $(uname -s) == Linux && $EUID != 0 ]] || { echo 'Requires Linux, non-root'; exit 1; }
case $(uname -m) in
    aarch64) arch=rtd1619b; loader=/lib/ld-linux-aarch64.so.1; machine=AArch64 ;;
    x86_64) arch=x86_64; loader=/lib64/ld-linux-x86-64.so.2; machine='Advanced Micro Devices X86-64' ;;
    *) echo 'Unsupported CPU'; exit 1 ;;
esac
export LC_ALL=C
mkdir -p build dist
archive=build/passbolt.tar.gz
if [[ ! -f $archive ]]; then
    curl -fLsS https://codeload.github.com/passbolt/passbolt_api/tar.gz/refs/tags/v5.19.0 -o "$archive"
fi
echo "b4a2a0f461f34bad3c0de8b47e39dbae38a4985a329c38b1be29b1eea86649f8  $archive" | sha256sum -c -
stage=$(mktemp -d "$PWD/build/spk.XXXXXX")
p=$stage/files
prefix=/var/packages/PassboltNative/target
mkdir -p "$p"/{app,bin,lib,ext,ini}
cp -R payload/. "$p/"
tar -xzf "$archive" --strip-components=1 -C "$p/app"
composer install --working-dir="$p/app" --no-dev --no-interaction --prefer-dist --optimize-autoloader --no-scripts
composer check-platform-reqs --working-dir="$p/app" --no-dev
python3 prepare.py "$p/app"
cp /etc/nginx/{mime.types,fastcgi_params} "$p/"
cp /etc/ssl/certs/ca-certificates.crt "$p/"
cp /usr/bin/{gpg,gpgconf,gpg-agent,gpgv} /usr/sbin/nginx "$p/bin/"
cp /usr/bin/php8.2 "$p/bin/php"
cp /usr/sbin/php-fpm8.2 "$p/bin/php-fpm"
cp /usr/lib/php/20220829/*.so "$p/ext/"
cp -L /etc/php/8.2/cli/conf.d/*.ini "$p/ini/"
cat > "$p/php.ini" <<INI
extension_dir=$prefix/ext
display_errors=Off
log_errors=On
expose_php=Off
memory_limit=256M
openssl.cafile=$prefix/ca-certificates.crt
curl.cainfo=$prefix/ca-certificates.crt
date.timezone=UTC
pdo_mysql.default_socket=/run/mysqld/mysqld10.sock
INI
cp -L "$loader" "$p/lib/"
for file in "$p"/{bin/*,ext/*.so}; do
    readelf -h "$file" | grep 'Machine:' | grep -F "$machine" >/dev/null
    ldd "$file" | awk '/=> \// { print $3 }' >> "$stage/libs"
done
sort -u "$stage/libs" | while read -r lib; do cp -L "$lib" "$p/lib/"; done
for file in "$p"/bin/*; do
    patchelf --set-interpreter "$prefix/lib/${loader##*/}" --force-rpath --set-rpath "$prefix/lib" "$file"
done
for file in "$p"/ext/*.so; do patchelf --force-rpath --set-rpath "$prefix/lib" "$file"; done
python3 wizard.py
python3 tests/check.py
tar --owner=0 --group=0 -czf "$stage/package.tgz" -C "$p" .
sed "s/^arch=.*/arch=\"$arch\"/" INFO > "$stage/INFO"
printf 'checksum="%s"\n' "$(md5sum "$stage/package.tgz" | cut -d' ' -f1)" >> "$stage/INFO"
out=dist/PassboltNative-5.19.0-0028-$arch.spk
tar --owner=0 --group=0 -cf "$out" scripts conf WIZARD_UIFILES/*.sh WIZARD_UIFILES/uninstall_uifile* PACKAGE_ICON.PNG PACKAGE_ICON_256.PNG -C "$stage" INFO package.tgz
tar -tf "$out"
sha256sum "$out" > "$out.sha256"
