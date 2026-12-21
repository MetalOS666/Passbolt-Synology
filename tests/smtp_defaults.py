import json
from pathlib import Path
for suffix in ('','_fre','_enu'):
    root=Path('WIZARD_UIFILES')
    install=json.loads((root/('install_uifile'+suffix)).read_text())[-1]
    script=(root/('upgrade_uifile'+suffix+'.sh')).read_text()
    upgrade=json.loads(script.split("<<'UPDATE'\n")[1].split('\nUPDATE')[0])[0]
    for page, action in [(install,'wizard_smtp_send'),(upgrade,'wizard_smtp_auto')]:
        fields={v['key']:v.get('defaultValue') for item in page['items'] for v in item['subitems']}
        assert fields[action] and not fields.get('wizard_smtp_skip') and not fields.get('wizard_keep')
        assert fields['wizard_smtp_custom'] and not fields['wizard_smtp_gmail'] and not fields['wizard_smtp_ovh']
        assert not fields['wizard_smtp_host']
        assert 'posteo' not in json.dumps(page).lower()
assert 'posteo' not in Path('payload/ui/launch.js').read_text().lower()
assert "??'custom'" in Path('payload/smtp.php').read_text()
print('OK SMTP defaults')
