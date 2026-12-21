#!/bin/sh
# Lecture seule. Aucun contenu de configuration ou de clé affiché.
base=/var/packages/PassboltNative
for f in INFO target/run var var/settings.json var/gnupg var/fingerprint var/server.asc var/private.asc var/jwt/jwt.key var/install.log var/activation.log var/ready; do
    if [ -e "$base/$f" ]; then echo "$f OK"; else echo "$f absent ou inaccessible"; fi
done
for log in /var/log/packages/PassboltNative.log /var/log/synopkg.log /var/log/messages; do
    [ -r "$log" ] || continue
    echo "$log"
    grep -i PassboltNative "$log" | tail -100 | grep -Eo 'PB[0-9]{2}[-a-zA-Z0-9]* [(]code [0-9]+[)]|preupgrade|postupgrade|postinst|preinst|start-stop-status' | tail -10
done
report_pb09() {
    if [ ! -r "$1" ]; then echo "PB09 journal inaccessible"; return; fi
    if [ ! -s "$1" ]; then echo "PB09 journal vide"; return; fi
    echo "PB09 - indices du journal"
    LC_ALL=C grep -Eio 'JWT (private|public) key could not be (created|written|extracted)|openssl_pkey_new|openssl_pkey_export_to_file|fatal error|uncaught exception|permission denied|read-only file system|allowed memory size|SQLSTATE\[[A-Z0-9]+\]|access denied for user|connection refused|no such file or directory|class not found|undefined function|failed opening required|running baseline checks|critical healthchecks are OK|fingerprint|GnuPG|OpenPGP|keyring|public key|private key|fullBaseUrl|database connection|already present in the database|migration|installation success|healthcheck|not writable|not readable|not installed|not loaded|root user|not allowed to execute|not supported' "$1" | tail -20
}
report_pb09 "$base/var/install.log"
