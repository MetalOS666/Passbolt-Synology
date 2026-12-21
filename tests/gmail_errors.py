from pathlib import Path
assert not Path('payload/ui/mail.cgi').exists()
assert 'mail.cgi' not in Path('payload/ui/launch.js').read_text()
assert 'smtp-ui)' not in Path('payload/run').read_text()
assert 'type="password"' not in Path('payload/ui/index.html').read_text()
print('OK no DSM CGI or credentials form')
