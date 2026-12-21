from pathlib import Path
import sys
import shutil

def prepare(app):
    command = app/'src/Command/InstallCommand.php'
    src = command.read_text()
    cleanup = """        if (!$this->schemaCleanup($args, $io)) {
            return $this->errorCode();
        }
"""
    if src.count(cleanup)!=1:
        raise ValueError('Unexpected installer source')
    command.write_text(src.replace(cleanup,''))
    for entry in [app/'bin/cake.php',app/'webroot/index.php']:
        code = entry.read_text()
        marker = '// Check platform requirements'
        if code.count(marker)!=1:
            raise ValueError('Unexpected entry point')
        entry.write_text(code.replace(marker,"require '/var/packages/PassboltNative/target/env.php';\n"+marker))
    cfg = app/'config'
    shutil.copyfile(cfg/'app.default.php',cfg/'app.php')
    (cfg/'passbolt.php').write_text("<?php return ['Datasources'=>['default'=>['unix_socket'=>'/run/mysqld/mysqld10.sock']]];\n")
    for path in [app/'logs',app/'tmp',cfg/'jwt']:
        if path.exists():
            shutil.rmtree(path)
        path.symlink_to('/var/packages/PassboltNative/var/'+path.name)
if __name__=='__main__':
    prepare(Path(sys.argv[1]))
