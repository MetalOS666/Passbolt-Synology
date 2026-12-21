# Passbolt Native 5.19.0-0025 sur DSM

## Avant de commencer

Cette version expérimentale doit être validée sur une instance de test. Pour une instance active, conserver une sauvegarde indépendante de MariaDB et du dossier privé, ainsi que les kits de récupération des utilisateurs. La sauvegarde du serveur ne remplace pas ces kits. Copier les sauvegardes hors du NAS sur un support protégé. Conserver la phrase secrète séparément.

Mettre le paquet à jour avec **Mise à jour seule**. Vérifier la connexion, la lecture d’un secret de test et la messagerie. Un remplacement du paquet par DSM ne déclenche pas la purge.

## Désinstaller

Arrêter le paquet, fermer les connexions SQL à sa base puis ouvrir **Centre de paquets → Passbolt → Désinstaller**. Le formulaire suit la langue DSM (français ou anglais).

| Choix | Effet |
|---|---|
| Retirer l’application et conserver les données | Option par défaut. Garde la base, le compte et le dossier privé. Aucun mot de passe demandé pour cette opération. |
| Sauvegarder, vérifier puis supprimer | Crée une archive locale, la déchiffre, contrôle son intégrité, teste les clés serveur, puis supprime les données actives. |
| Supprimer sans nouvelle sauvegarde | Supprime directement les données actives. Les anciennes archives chiffrées restent disponibles. |

Les deux derniers choix effacent les tables et toute la base dédiée, le compte MariaDB local et les fichiers privés actifs, notamment clés, journaux, sessions et secrets SMTP. Ils ne modifient ni MariaDB 10 en tant que paquet, ni les règles du proxy, ni les certificats DSM. Ils n’effacent pas les instantanés, les copies externes ou les archives antérieures.

Saisir le mot de passe **root MariaDB** et confirmer avec `DELETE nom_base nom_compte` en utilisant les deux noms réels et un espace entre les éléments. Pour connaître les noms seuls, utiliser la commande suivante en SSH.

```sh
sudo -u PassboltNative /var/packages/PassboltNative/target/bin/php -n -r '$c=json_decode(file_get_contents("/var/packages/PassboltNative/var/settings.json"),true); echo $c["DATASOURCES_DEFAULT_DATABASE"]," ",$c["DATASOURCES_DEFAULT_USERNAME"],PHP_EOL;'
```

Ne pas confirmer si une autre application utilise cette base ou ce compte. La détection des bases partagées est partielle. Pour les anciennes installations sans marqueur de provenance, le script ne peut pas prouver que le paquet a créé la base. Pour les nouvelles installations utilisant une base externe, la suppression est refusée. Les suppressions SQL et de fichiers ne sont pas atomiques. En cas d’interruption, conserver toute archive et vérifier les éléments restants avant une nouvelle tentative.

## Archivage et restauration

Choisir une phrase secrète longue et unique, au moins 16 caractères, et la saisir deux fois pour créer une archive. Sans elle, la restauration est impossible. Le format PBN1 utilise libsodium, Argon2id et un flux authentifié XChaCha20-Poly1305. Les archives contiennent la structure et les lignes des tables, la configuration, les clés GPG et JWT et les paramètres de messagerie. Les journaux, sessions et fichiers temporaires ne sont pas restaurés.

Emplacement sur le volume 1, à adapter si nécessaire

`/volume1/@appdata/PassboltNative/backups/passbolt-AAAAMMJJ-HHMMSS-identifiant.pbn`

Ce dossier privé est sur le même volume que le paquet. Il ne protège pas contre une panne du NAS. Sur DSM, la conservation de @appdata dépend du maintien des données du paquet. Ne pas demander leur effacement supplémentaire. Une vérification d’intégrité ne garantit pas une réimportation réussie.

Réinstaller sur le même volume avec le même SPK. Si DSM détecte une instance conservée, confirmer la réutilisation. Si seule une archive est détectée, choisir la restauration et saisir le mot de passe root MariaDB et la phrase de sauvegarde. Si la détection initiale échoue, les choix manuels figurent sur la première page. La restauration utilise la dernière archive selon le nom. Elle refuse une base ou un compte homonyme et les conflits de fichiers. L’URL et le port locaux d’origine sont réutilisés. Ne restaurer que des archives de confiance.

Après la restauration, tester la connexion d’un administrateur, la lecture d’un secret fictif, le courrier, puis le redémarrage. Vérifier également l’état du serveur.

```sh
sudo -u PassboltNative /var/packages/PassboltNative/target/run healthcheck
```

## Limites des vérifications locales

Les essais locaux couvrent le chiffrement, les altérations, la restitution des lignes avec SQLite, la navigation et les scripts avec des données fictives. Les opérations d’administration MariaDB et l’import GPG ont été simulés. Le parcours complet sur DS223j, les droits DSM, la durée de traitement des grandes bases et le retour après interruption restent à valider sur une instance jetable. Les bases avec objets spéciaux, vues, tables hors InnoDB ou noms de base non alphanumériques sont refusées pour la purge. Une ligne encodée de 32 Mio ou plus bloque la sauvegarde.
