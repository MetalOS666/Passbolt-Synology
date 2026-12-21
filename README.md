<img src="PACKAGE_ICON_256.PNG" alt="Passbolt" width="72">

# Passbolt pour Synology · Passbolt for Synology

**Développement du portage natif sur NAS Synology** — Julien ARNOULD

**Native Synology NAS port developed by** — Julien ARNOULD

**Français** — Installer Passbolt CE sur un Synology DS223j sans conteneur. Le paquet inclut un assistant français et anglais pour HTTPS, MariaDB et SMTP.

**English** — Install Passbolt CE on a Synology DS223j without containers. A bilingual wizard configures HTTPS, MariaDB and SMTP.

[Guide français (PDF)](docs/Passbolt-Synology-FR.pdf) · [English guide (PDF)](docs/Passbolt-Synology-EN.pdf) · [Désinstallation](DESINSTALLATION.md)


Passbolt CE 5.19.0 · SPK 0028 · rtd1619b · DS223j · DSM 7.2.2-72806+

## Français

Portage communautaire non officiel. Les tests de structure ne remplacent pas la validation sur un NAS de test. L’identifiant interne PassboltNative est conservé pour les mises à jour.

### Installer le paquet

1. Installer MariaDB 10, préparer un nom DNS dédié et un certificat HTTPS valide.
2. Dans **Releases**, télécharger le fichier SPK et son fichier SHA-256 si la version est publiée. Sinon, compiler le projet ci-dessous.
3. Vérifier l’empreinte, puis ouvrir **Centre de paquets → Installation manuelle** et sélectionner le SPK.
4. Suivre le guide illustré pour le proxy inversé, la messagerie et le premier compte. Sauvegarder la base et les clés avant toute mise à jour.

### Construire sur Mac

Copier tout ce répertoire dans un dossier de travail accessible en écriture. Utiliser macOS avec Python 3 (testé avec Python 3.9), pip, curl, bsdtar et shasum. Prévoir au moins 2 Go libres. Depuis ce répertoire, sans sudo, exécuter dans Terminal

```sh
sh compiler.sh
```

Le script installe LIEF 1.0.0 localement dans build/tools via Internet. Les 111 paquets ARM64 dans build/debs et le code amont dans build/passbolt.tar.gz sont téléchargés à la première compilation. Leurs empreintes SHA-256 sont vérifiées. Les fichiers absents ou altérés sont retéléchargés. Les scripts ne valident pas les signatures d’origine. Le dossier build est ignoré par Git. Conserver une copie du cache pour éviter de dépendre de la disponibilité des anciennes versions.

Le résultat se trouve dans dist/PassboltNative-5.19.0-0028-rtd1619b.spk avec son empreinte. Les horodatages peuvent faire varier le SHA-256 d’une reconstruction. Le SPK est non signé. Utiliser la procédure macOS de ce document pour reproduire le paquet livré. L’ancien build.sh est une voie Linux distincte et n’a pas été validé pour cette livraison.

### Modifier et vérifier

- INFO définit le nom, les descriptions et le développeur. Mettre à jour les contrôles correspondants dans tests/check_spk.py si ces valeurs changent.
- wizard.py génère les formulaires. Modifier ce script puis relancer la construction. Les fichiers WIZARD_UIFILES sont régénérés.
- scripts contient les points d’entrée de DSM. payload contient le service, les réglages PHP et le cycle de vie des données. prepare.py adapte les sources Passbolt lors de la construction.
- Lire DESINSTALLATION.md avant toute opération sur des données.
- Pour les licences de Passbolt et des composants, consulter les fichiers de licence de l’archive amont et les mentions de copyright des paquets Debian. Ce dossier ne confère aucun statut officiel au portage.

## English

This is an unofficial community port. The internal PassboltNative identifier is preserved for upgrades. Test on a separate NAS before using real credentials.

### Install the package

1. Install MariaDB 10, prepare a dedicated DNS hostname and a valid HTTPS certificate.
2. Download the SPK and its SHA-256 file from **Releases** if published, or build from source below.
3. Verify the checksum, then open **Package Center → Manual Install** and select the SPK.
4. Follow the illustrated guide for reverse proxy, email and first account setup. Back up the database and keys before upgrading.

### Build on macOS

Copy this entire directory to a writable location. Use macOS with Python 3 (tested with Python 3.9), pip, curl, bsdtar and shasum. Allow at least 2 GB of free space. Open Terminal in this directory and run without sudo

```sh
sh compiler.sh
```

The script downloads LIEF 1.0.0 into build/tools. The 111 ARM64 packages in build/debs and the upstream source in build/passbolt.tar.gz are downloaded on the first build. Missing or modified inputs are downloaded again. SHA-256 checks cover the inputs, but upstream signatures are not checked. Git ignores build, so keep the cache separately for future use.

The unsigned output and its checksum are in dist/PassboltNative-5.19.0-0028-rtd1619b.spk and the adjacent .sha256 file. Timestamps can change the digest between builds. The separate Linux build.sh is historical and was not tested for this release.

Edit INFO for package metadata and update the corresponding tests. Edit wizard.py to change forms. The build regenerates WIZARD_UIFILES. DSM hooks live in scripts, application services and configuration in payload. prepare.py applies the project changes to Passbolt. See the upstream archive and Debian copyright files for component licenses.

### Additional tests / Tests complémentaires

After building, use Node.js and PHP 8.2 CLI with PDO SQLite, OpenSSL and sodium for these optional local checks. SQL administration and GPG import are simulated. Do not run these tests on a production NAS.

```sh
node tests/language.js
node tests/launcher.js
python3 tests/lifecycle.py
python3 tests/reinstall.py
php tests/archive.php
php tests/roundtrip.php
php tests/lifecycle_sim.php
```

### SMTP 0028

Une installation neuve exige un test ou un choix explicite sans SMTP. En mise à jour, les champs vides conservent les réglages. Pour les remplacer, saisir les paramètres et choisir le test. Un refus est remonté à DSM et peut nécessiter de relancer la mise à jour. Le mot de passe n’est pas écrit dans le diagnostic.

A new install requires a test or explicit opt-out. On upgrade, empty fields keep the settings. To replace them, enter the new values and select Test. A failure is reported to DSM and may require retrying the update. The diagnostic omits passwords.

Test local simulé / Local simulation: python3 tests/smtp_wizard.py


## Crédits / Credits

- **Julien ARNOULD** — Développement du portage natif de Passbolt sur NAS Synology, intégration DSM et création du paquet SPK.
- **Julien ARNOULD** — Development of the native Synology NAS port, DSM integration and SPK packaging.
- **[Passbolt Community Edition](https://github.com/passbolt/passbolt_api)** — Projet d’origine / Upstream project.


## Licence / License

Copyright © 2026 Julien ARNOULD — Portage natif pour Synology DSM / Native Synology DSM port

SPDX-License-Identifier: AGPL-3.0-only

Le code original du portage, notamment les scripts de compilation, l’assistant et l’intégration DSM, est distribué sous la [GNU Affero General Public License, version 3 uniquement](LICENSE), sans garantie. Si vous modifiez le logiciel et que des utilisateurs interagissent avec cette version à distance, vous devez leur proposer de manière visible un accès gratuit au code source correspondant, conformément à la section 13.

[Passbolt CE](https://github.com/passbolt/passbolt_api) et les composants tiers conservent leurs licences et mentions d’origine. Cette licence ne confère aucun droit sur les marques ou logos de Passbolt ou de Synology. Ce portage communautaire est indépendant de Passbolt et de Synology.

The original port code, including build scripts, the wizard and DSM integration, is distributed under the [GNU Affero General Public License, version 3 only](LICENSE), without warranty. If you modify the software and users interact with your version remotely over a network, you must prominently offer them access to its Corresponding Source at no charge, as required by section 13.

[Passbolt CE](https://github.com/passbolt/passbolt_api) and third-party components retain their original licenses and notices. This license grants no rights to Passbolt or Synology trademarks or logos. This community port is independent of Passbolt and Synology.
