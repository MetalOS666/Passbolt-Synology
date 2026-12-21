import json
from pathlib import Path

def localized(fr):
    def tr(en, french):
        return french if fr else en
    def field(key, label, default='', secret=False):
        item = dict(key='wizard_pb_'+key, desc=label, validator={'allowBlank':key in ('password','dbadminpass')})
        if default:
            item['defaultValue'] = default
        return dict(type='password' if secret else 'textfield', subitems=[item])
    def page(title, note, *fields):
        return dict(step_title=title,items=[dict(type='description',desc=note),*fields])
    return [
        page(tr('HTTPS access','Accès HTTPS'),
             tr('Example https://passbolt.example.org without a page path. Use the Passbolt address, not the DSM login. The local port is the reverse proxy destination.','Exemple https://passbolt.example.org sans chemin. Utilisez le domaine de Passbolt. Le port local correspond à la destination du proxy inversé.'),
             field('url',tr('Passbolt HTTPS URL','Adresse HTTPS du NAS Synology')),
             field('port',tr('Local port','Port local'),'18080')),
        page('MariaDB 10',tr('JWT retry: keep original values and leave both passwords blank. To create both, enter the MariaDB root password. Leave the service password blank to generate it. For an existing empty database, leave root blank and enter the service password.','Reprise JWT : gardez les mêmes valeurs et laissez les deux mots de passe vides. Pour créer la base et le compte, indiquez le mot de passe root de MariaDB. Laissez le mot de passe du compte vide pour le générer. Pour une base vide existante, laissez root vide et renseignez le mot de passe du compte.'),
             field('database',tr('Database (letters and digits)','Base (lettres et chiffres)'),'passbolt'),
             field('user',tr('Service account','Compte de service'),'passbolt'),
             field('dbadminpass',tr('MariaDB root password (creation only)','Mot de passe root MariaDB (création uniquement)'),secret=True),
             field('password',tr('Service password','Mot de passe du compte de service'),secret=True)),
        page(tr('Administrator','Administrateur'),tr('The activation link will be saved privately in var/activation.log. SMTP is optional on the next page.','Le lien d’activation sera enregistré dans le fichier privé var/activation.log. À la page suivante, configurez les e-mails ou choisissez explicitement de les ignorer.'),
             field('email',tr('Email','Courriel')),field('first',tr('First name','Prénom')),field('last',tr('Last name','Nom')))]
def mail_page(fr):
    def tr(a,b): return a if fr else b
    def field(key,label,default=''):
        item=dict(key='wizard_smtp_'+key,desc=label,validator={'allowBlank':True})
        if default: item['defaultValue']=default
        return dict(type='password' if key=='password' else 'textfield',subitems=[item])
    def select(label,*opts):
        return dict(type='singleselect',desc=label,subitems=[dict(key='wizard_smtp_'+k,desc=v,defaultValue=i==0) for i,(k,v) in enumerate(opts)])
    return dict(step_title='SMTP',items=[
        select('Action',('send',tr('Tester et enregistrer si le test réussit','Test and save on success')),('skip',tr('Installer sans SMTP (laisser les champs vides)','Install without SMTP (leave fields empty)'))),
        select(tr('Fournisseur','Provider'),('custom',tr('Personnalisé','Custom')),('gmail','Gmail · smtp.gmail.com · 587 STARTTLS'),('ovh','OVH MX Plan · ssl0.ovh.net · 465 SSL/TLS')),
        field('from',tr('Adresse d’expédition','Sender email')),field('name',tr('Nom affiché','Sender name'),'Passbolt'),
        field('user',tr('Identifiant (par défaut, adresse d’expédition)','Login (defaults to sender)')),
        field('password',tr('Mot de passe SMTP (Gmail : mot de passe d’application)','SMTP password (Gmail: app password)')),
        field('to',tr('Test à (par défaut, expéditeur)','Test to (defaults to sender)')),
        field('host',tr('Serveur personnalisé uniquement','Custom host only')),
        field('port',tr('Port personnalisé','Custom port'),'587'),
        select(tr('Chiffrement personnalisé','Custom encryption'),('starttls','STARTTLS'),('ssl','SSL/TLS')),
        select(tr('Authentification','Authentication'),('auth','Oui / Yes'),('noauth','Non / No'))])

def lifecycle_items(fr,remove):
    def tr(a,b): return a if fr else b
    def field(name,label,secret=True):
        return dict(type='password' if secret else 'textfield',subitems=[dict(key='wizard_life_'+name,desc=label,validator={'allowBlank':True})])
    if remove:
        options=[
          ('keep',tr('Retirer l’application et conserver les données','Remove app and keep data')),
          ('backup',tr('Sauvegarder, vérifier puis supprimer les données','Back up, verify and delete data')),
          ('purge',tr('Supprimer sans nouvelle sauvegarde','Delete without a new backup'))]
        note=tr('Arrêtez Passbolt avant suppression. Les deux derniers choix effacent la base dédiée, le compte SQL et les fichiers privés. Les archives restent dans var/backups. Confirmez par DELETE suivi des noms exacts de la base et du compte, séparés par des espaces.',
                'Stop Passbolt before deletion. The last two choices erase the dedicated database, SQL account and private files. Archives remain in var/backups. Type DELETE followed by the exact database and account names, separated by spaces.')
    else:
        options=[
          ('auto',tr('Installer ou réutiliser les données détectées','Install or reuse detected data')),
          ('reuse',tr('Réutiliser les données conservées uniquement','Reuse retained data only')),
          ('restore',tr('Restaurer la dernière sauvegarde chiffrée','Restore latest encrypted backup'))]
        note=tr('Pour réutiliser ou restaurer, choisissez la ligne correspondante. Seule la restauration exige les deux mots de passe ci-dessous. Elle ne remplace aucune base existante.',
                'For reuse or restore, select the corresponding option. Only restore requires both passwords below. It never replaces an existing database.')
    items=[dict(type='singleselect',desc=tr('Action','Action'),subitems=[
       dict(key='wizard_life_'+key,desc=label,defaultValue=i==0) for i,(key,label) in enumerate(options)]),
       dict(type='description',desc=note)]
    if remove: items.append(field('confirm',tr('Confirmation de suppression','Deletion confirmation'),False))
    items.extend([field('root',tr('Mot de passe root MariaDB','MariaDB root password')),
                  field('key',tr('Phrase de sauvegarde (16 caractères min.)','Backup passphrase (min. 16 characters)'))])
    if remove: items.append(field('repeat',tr('Répétez la phrase si sauvegarde','Repeat passphrase for backup')))
    return items

def pages(fr):
    french, english = localized(True), localized(False)
    for page in english:
        for item in page['items']:
            for field in item.get('subitems', []):
                field['key'] = field['key'].replace('wizard_pb_', 'wizard_en_pb_')
    selector = dict(step_title='Langue / Language', items=[dict(
        type='singleselect', desc='Choisissez la langue de Passbolt / Choose the Passbolt setup language',
        subitems=[dict(key='wizard_lang_fr',desc='Français',defaultValue=fr),
                  dict(key='wizard_lang_en',desc='English',defaultValue=not fr)])])
    selector['items'].extend(lifecycle_items(fr,False))
    selector['deactivate_v2'] = """{
        var current = arguments[0], dialog = current.owner;
        if (current.getComponent("wizard_life_reuse").checked || current.getComponent("wizard_life_restore").checked) {
            current.nextId = "applyStep";
            return;
        }
        var title = current.getComponent("wizard_lang_en").checked ? "HTTPS access" : "Accès HTTPS";
        for (var i = 0; i < dialog.customuiIds.length; i++) {
            var step = dialog.getStep(dialog.customuiIds[i]);
            if (step.headline === title) current.nextId = step.itemId;
            if (step.headline === "Administrateur" || step.headline === "Administrator")
                step.nextId = dialog.customuiIds[dialog.customuiIds.length-1];
            if (step.headline === "SMTP")
                step.nextId = "applyStep";
        }
    }"""
    return [selector] + french + english + [mail_page(fr)]

def upgrade(fr):
    page = mail_page(fr)
    page['step_title'] = 'Mise à jour · SMTP facultatif' if fr else 'Update · Optional SMTP'
    options=page['items'][0]['subitems']
    options[0]['defaultValue']=False
    options[1].update(key='wizard_keep',desc='Mise à jour seule, sans envoi' if fr else 'Update only, do not send')
    options.insert(0,dict(key='wizard_smtp_auto',defaultValue=True,
        desc='Tester et enregistrer si les champs sont remplis, sinon conserver' if fr else 'Test and save if fields are filled, otherwise keep settings'))
    return [page]

def upgrade_script(fr):
    # No JavaScript navigation on upgrade. Only partial installations need identity fields.
    recovery = localized(fr)[-1]
    recovery['step_title'] = 'Reprise PB09' if fr else 'Resume PB09'
    recovery['items'][0]['desc'] = 'Compte administrateur à créer' if fr else 'Administrator account to create'
    return """#!/bin/sh
set -eu
v=${SYNOPKG_PKGVAR:-/var/packages/PassboltNative/var}
if [ ! -e "$v/ready" ] && [ -s "$v/settings.json" ]; then
cat > "$SYNOPKG_TEMP_LOGFILE" <<'RECOVERY'
%s
RECOVERY
elif [ ! -e "$v/ready" ] && [ ! -s "$v/settings.json" ]; then
cat > "$SYNOPKG_TEMP_LOGFILE" <<'FRESH'
%s
FRESH
else
cat > "$SYNOPKG_TEMP_LOGFILE" <<'UPDATE'
%s
UPDATE
fi
""" % (json.dumps([recovery],ensure_ascii=False),json.dumps(localized(fr)+[mail_page(fr)],ensure_ascii=False),json.dumps(upgrade(fr),ensure_ascii=False))

def install_script(fr):
    def tr(a,b): return a if fr else b
    reuse=[dict(step_title=tr('Installation Passbolt détectée','Passbolt installation detected'),items=[
        dict(type='description',desc=tr('Sélectionnez le volume d’origine. La base, les clés et les paramètres seront vérifiés et réutilisés. Annulez si ce n’est pas votre instance.','Select the original volume. Database, keys and settings will be checked and reused. Cancel if this is not your instance.')),
        dict(type='singleselect',desc='Action',subitems=[dict(key='wizard_life_reuse',desc=tr('Réutiliser les données','Reuse saved data'),defaultValue=True)])])]
    restore=pages(fr)
    restore[0]['step_title']=tr('Sauvegarde détectée','Backup detected')
    choices=restore[0]['items'][1]['subitems']
    choices[0]['defaultValue']=False
    choices[-1]['defaultValue']=True
    restore[0]['items'][2]['desc']=tr('Sélectionnez le volume d’origine. La restauration vérifie la dernière archive et exige les deux mots de passe. Pour une installation neuve, choisissez Installer et laissez ces champs vides.',
       'Select the original volume. Restore verifies the newest backup and requires both passwords. For a fresh installation choose Install and leave these fields empty.')
    return """#!/bin/sh
set -eu
state=NEW
for v in "${SYNOPKG_PKGVAR:-/var/packages/PassboltNative/var}" /volume[0-9]*/@appdata/PassboltNative; do
    if [ -f "$v/ready" ] && [ -s "$v/settings.json" ]; then state=REUSE; break; fi
    if [ ! -e "$v/settings.json" ]; then
        for archive in "$v"/backups/passbolt-*.pbn; do
            if [ -s "$archive" ]; then state=RESTORE; fi
        done
    fi
done
case "$state" in
""" + ''.join(k+") cat > \"$SYNOPKG_TEMP_LOGFILE\" <<'END'\n"+json.dumps(value,ensure_ascii=False)+"\nEND\n;;\n" for k,value in [('REUSE',reuse),('RESTORE',restore),('NEW',pages(fr))])+'esac\n'

if __name__ == '__main__':
    for suffix in ('','_enu','_fre'):
        Path('WIZARD_UIFILES/install_uifile'+suffix).write_text(json.dumps(pages(suffix=='_fre'),ensure_ascii=False,indent=2)+'\n')
        fr=suffix=='_fre'
        dynamic=Path('WIZARD_UIFILES/install_uifile'+suffix+'.sh')
        dynamic.write_text(install_script(fr))
        dynamic.chmod(0o755)
        uninstall=[dict(step_title='Désinstaller Passbolt' if fr else 'Uninstall Passbolt',items=lifecycle_items(fr,True))]
        Path('WIZARD_UIFILES/uninstall_uifile'+suffix).write_text(json.dumps(uninstall,ensure_ascii=False,indent=2)+'\n')
        target=Path('WIZARD_UIFILES/upgrade_uifile'+suffix+'.sh')
        target.write_text(upgrade_script(suffix=='_fre'))
        target.chmod(0o755)
