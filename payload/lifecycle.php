<?php
declare(strict_types=1);
require_once __DIR__.'/storage.php';
umask(0077);
function checkedDir(string $path): void {
    ensure(!is_link($path) && (is_dir($path)||mkdir($path,0700)) && is_writable($path),108);
}
function removeTree(string $path): void {
    if (!is_link($path) && is_dir($path)) {
        ensure(chmod($path,0700),108);
        foreach (new FilesystemIterator($path) as $entry) removeTree($entry->getPathname());
        ensure(rmdir($path),108);
    } else ensure(unlink($path),108);
}
function configAt(string $v): array {
    foreach (REQUIRED as $name) ensure(!is_link("$v/$name") && is_file("$v/$name") && filesize("$v/$name")>0,104);
    ensure(!is_link("$v/jwt"),104);
    $c=json_decode(file_get_contents("$v/settings.json"),true,32,JSON_THROW_ON_ERROR);
    identity($c);
    ensure((bool)preg_match('~^https://[a-zA-Z0-9.-]+(:[0-9]{1,5})?$~D',$c['APP_FULL_BASE_URL']),104);
    ensure((bool)preg_match('/^listen 127\.0\.0\.1:[0-9]{4,5};$/D',trim(file_get_contents("$v/listen.conf"))),104);
    ensure((bool)preg_match('/^[A-F0-9]{40}$/iD',trim(file_get_contents("$v/fingerprint"))),104);
    return $c;
}
function saveSnapshot(PDO $p,string $v,string $password): void {
    ensure(strlen($password)>=16 && hash_equals($password,(string)getenv('wizard_life_repeat')),102);
    checkedDir("$v/backups");
    $path="$v/backups/passbolt-".gmdate('Ymd-His').'-'.bin2hex(random_bytes(5)).'.pbn';
    $tmp=$path.'.partial';
    try {
        $hash=encryptArchive($tmp,$password,snapshot($p,$v));
        ensure(hash_equals($hash,verifyArchive($tmp,$password)));
        // Validate configuration, JWT pair and GPG import before allowing deletion.
        $test="$v/.verify-".bin2hex(random_bytes(6));
        ensure(mkdir($test,0700));
        try {
            unpackSettings(decryptArchive($tmp,$password)->current(),$test,$v);
        } finally { removeTree($test); }
        ensure(rename($tmp,$path));
    } finally { if (is_file($tmp)) unlink($tmp); }
}
function importKeys(string $stage): void {
    $home="$stage/gnupg";
    checkedDir($home);
    $bin=__DIR__.'/bin';
    file_put_contents("$home/gpg.conf","agent-program $bin/gpg-agent\n");
    $gpg=static function(array $args) use ($bin,$home): string {
        $proc=proc_open(["$bin/gpg",'--homedir',$home,'--batch',...$args],
            [0=>['file','/dev/null','r'],1=>['pipe','w'],2=>['file','/dev/null','w']],$pipes,null,
            ['HOME'=>$home,'GNUPGHOME'=>$home,'PATH'=>"$bin:/usr/bin:/bin"]);
        $result=stream_get_contents($pipes[1]);
        fclose($pipes[1]);
        ensure(proc_close($proc)===0,109);
        return $result;
    };
    try {
        $gpg(['--import',"$stage/private.asc","$stage/server.asc"]);
        $fp=trim(file_get_contents("$stage/fingerprint"));
        ensure(str_contains($gpg(['--with-colons','--list-secret-keys',$fp]),":$fp:"),109);
    } finally {
        $proc=proc_open(["$bin/gpgconf",'--homedir',$home,'--kill','gpg-agent'],[], $pipes,null,
            ['HOME'=>$home,'GNUPGHOME'=>$home,'PATH'=>"$bin:/usr/bin:/bin"]);
        proc_close($proc);
    }
}
function unpackSettings(array $record,string $stage,string $v): array {
    ensure($record[0]==='files' && is_array($record[1]));
    checkedDir("$stage/jwt");
    foreach ($record[1] as $name=>$data) {
        ensure(in_array($name,array_merge(REQUIRED,OPTIONAL),true));
        $bytes=base64_decode($data,true);
        ensure($bytes!==false && file_put_contents("$stage/$name",$bytes)===strlen($bytes));
    }
    $c=configAt($stage);
    ensure(!array_diff(array_keys($c),['APP_FULL_BASE_URL','SECURITY_SALT','DATASOURCES_DEFAULT_HOST','DATASOURCES_DEFAULT_DATABASE','DATASOURCES_DEFAULT_USERNAME','DATASOURCES_DEFAULT_PASSWORD','PASSBOLT_SSL_FORCE','PASSBOLT_GPG_SERVER_KEY_PUBLIC','PASSBOLT_GPG_SERVER_KEY_PRIVATE']));
    ensure(!empty($c['SECURITY_SALT']) && $c['PASSBOLT_SSL_FORCE']==='true');
    $c['PASSBOLT_GPG_SERVER_KEY_PUBLIC']="$v/server.asc";
    $c['PASSBOLT_GPG_SERVER_KEY_PRIVATE']="$v/private.asc";
    ensure(file_put_contents("$stage/settings.json",json_encode($c,JSON_THROW_ON_ERROR))!==false);
    foreach (['jwt.key','jwt.pem'] as $name) ensure(chmod("$stage/jwt/$name",0400));
    foreach (['logs','tmp','body','fastcgi','sessions'] as $dir) checkedDir("$stage/$dir");
    $private=openssl_pkey_get_private(file_get_contents("$stage/jwt/jwt.key"));
    $public=openssl_pkey_get_public(file_get_contents("$stage/jwt/jwt.pem"));
    ensure($private && $public && openssl_pkey_get_details($private)['key']===openssl_pkey_get_details($public)['key'],109);
    importKeys($stage);
    return $c;
}
function restoreBackup(string $v,string $password): void {
    ensure(!is_link("$v/backups") && is_dir("$v/backups"),110);
    $paths=glob("$v/backups/passbolt-*.pbn");
    ensure(!empty($paths),110);
    $path=end($paths);
    $hash=verifyArchive($path,$password);
    $records=decryptArchive($path,$password);
    $stage="$v/.restore-".bin2hex(random_bytes(6));
    ensure(mkdir($stage,0700));
    $createdDb=$createdUser=false;
    $moved=[];
    try {
        $c=unpackSettings($records->current(),$stage,$v);
        foreach (scandir($stage) as $name) {
            if ($name==='.'||$name==='..') continue;
            ensure(!file_exists("$v/$name") && !is_link("$v/$name"),110);
        }
        [$db,$user]=identity($c);
        ensure((bool)preg_match('/^[a-zA-Z0-9]+$/D',$db),104);
        $root=connection($c,true);
        ensure(!scalar($root,'SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=?',[$db])
            && !scalar($root,'SELECT COUNT(*) FROM mysql.user WHERE User=?',[$user]),110);
        $account="'$user'@'localhost'";
        $secret=$root->quote(setting($c,'PASSWORD'));
        ensure($secret!==false);
        $root->exec("CREATE DATABASE `$db` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci");
        $createdDb=true;
        $root->exec("CREATE USER $account IDENTIFIED BY $secret");
        $createdUser=true;
        $root->exec("GRANT ALL PRIVILEGES ON `$db`.* TO $account");
        // Only the restricted service account processes authenticated archive records.
        loadTables(connection($c),$records);
        ensure(hash_equals($hash,$records->getReturn()));
        foreach (scandir($stage) as $name) {
            if ($name==='.'||$name==='..') continue;
            ensure(rename("$stage/$name","$v/$name"),108);
            $moved[]=$name;
        }
        ensure(chmod("$v/jwt",0500),108);
        ensure(touch("$v/ready"),108);
    } catch (Throwable $e) {
        if (in_array('jwt',$moved,true)) chmod("$v/jwt",0700);
        foreach ($moved as $name) rename("$v/$name","$stage/$name");
        if ($createdDb) $root->exec("DROP DATABASE `$db`");
        if ($createdUser) $root->exec("DROP USER $account");
        throw $e;
    } finally { removeTree($stage); }
}
function lifecycle(string $action,string $v): void {
    ensure($v==='/var/packages/PassboltNative/var' && is_dir($v) && is_writable($v),108);
    ensure((bool)preg_match('~^/(?:volume[0-9]+|usr/local/packages)/@appdata/PassboltNative$~D',(string)realpath($v)),108);
    $password=(string)getenv('wizard_life_key');
    if ($action==='restore') {
        ensure(getenv('SYNOPKG_PKG_STATUS')==='INSTALL' && !file_exists("$v/ready") && !is_link("$v/ready"),110);
        restoreBackup($v,$password);
        return;
    }
    ensure(is_file("$v/ready") && !is_link("$v/ready"),104);
    $c=configAt($v);
    [$db,$user]=identity($c);
    if ($action==='reuse') {
        tableNames(connection($c));
        return;
    }
    ensure(getenv('SYNOPKG_PKG_STATUS')==='UNINSTALL' && in_array($action,['backup','purge'],true),101);
    ensure(getenv('wizard_life_confirm')==="DELETE $db $user",101);
    ensure(!is_link("$v/db-origin") && (!file_exists("$v/db-origin") || trim(file_get_contents("$v/db-origin"))==='package'),106);
    $p=connection($c);
    tableNames($p);
    $root=connection($c,true);
    dedicated($root,$p,$c);
    if ($action==='backup') {
        saveSnapshot($p,$v,$password);
        dedicated($root,$p,$c);
    }
    unset($p);
    $root->exec("DROP DATABASE `$db`");
    $root->exec("DROP USER '$user'@'localhost'");
    foreach (new FilesystemIterator($v) as $entry) {
        if ($entry->getFilename()==='backups') continue;
        removeTree($entry->getPathname());
    }
}
if (realpath($_SERVER['SCRIPT_FILENAME'])===__FILE__) {
    set_error_handler(static function(){throw new RuntimeException('IO',108);});
    try { lifecycle($argv[1],getenv('HOME')); }
    catch (Throwable $e) {
        $code=$e instanceof PDOException?105:(int)$e->getCode();
        exit($code>=101 && $code<=110?$code:103);
    }
}
