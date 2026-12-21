<?php
// Isolated test of the packaged hooks' PHP logic. Never connect to a real SQL server.
declare(strict_types=1);
$dir=sys_get_temp_dir().'/pbn-'.bin2hex(random_bytes(6));
mkdir($dir,0700);
$v="$dir/var";
mkdir($v,0700);
$fixture=file_get_contents(__DIR__.'/roundtrip.php');
$fixture=substr($fixture,strpos($fixture,'class Fixture'),strpos($fixture,'$v=sys_')-strpos($fixture,'class Fixture'));
$source=file_get_contents(__DIR__.'/../payload/storage.php');
$source=substr($source,0,strpos($source,'function connection(')).substr($source,strpos($source,'function tableNames('));
$source=substr($source,0,strpos($source,'function dedicated(')).substr($source,strpos($source,'function snapshot('));
copy(__DIR__.'/../payload/archive.php',"$dir/archive.php");
file_put_contents("$dir/storage.php",$source.$fixture);
$code=file_get_contents(__DIR__.'/../payload/lifecycle.php');
$code=substr($code,0,strpos($code,'function importKeys(')).substr($code,strpos($code,'function unpackSettings('));
$code=str_replace("'/var/packages/PassboltNative/var'",var_export($v,true),$code);
$code=preg_replace('/^    ensure\(\(bool\)preg_match\(.*?realpath\(\$v\).*$/m','',$code);
file_put_contents("$dir/lifecycle.php",$code);
require "$dir/lifecycle.php";
class RootFixture extends PDO {
    function __construct(){}
    function quote(string $s,int $type=PDO::PARAM_STR): string|false {return "'mock'";}
    function exec(string $s): int|false {
        global $db;
        if(str_starts_with($s,'DROP DATABASE')) $db=null;
        if(str_starts_with($s,'CREATE DATABASE')) $db=new Fixture;
        return 0;
    }
}
function importKeys(string $stage): void { checkedDir("$stage/gnupg"); }
function connection(array $c,bool $admin=false): PDO { global $db;return $admin?new RootFixture:$db; }
function dedicated(...$args): void {}
function scalar(...$args): int {global $db;return $db===null?0:1;}
function denied($fn): void {try {$fn();}catch(Throwable $e){return;}throw new Exception('expected refusal');}
try {
    $db=new Fixture;
    foreach (TABLES_REQUIRED as $t) {
        $db->exec("CREATE TABLE `$t` (id INTEGER PRIMARY KEY, payload BLOB)");
        $db->exec("INSERT INTO `$t` VALUES (1,'demo')");
    }
    $key=openssl_pkey_new(['private_key_bits'=>2048,'private_key_type'=>OPENSSL_KEYTYPE_RSA,'config'=>__DIR__.'/../payload/openssl.cnf']);
    openssl_pkey_export($key,$pem,null,['config'=>__DIR__.'/../payload/openssl.cnf']);
    mkdir("$v/jwt");
    file_put_contents("$v/jwt/jwt.key",$pem);
    file_put_contents("$v/jwt/jwt.pem",openssl_pkey_get_details($key)['key']);
    file_put_contents("$v/settings.json",json_encode(['APP_FULL_BASE_URL'=>'https://example.org','SECURITY_SALT'=>'demo','DATASOURCES_DEFAULT_HOST'=>'localhost','DATASOURCES_DEFAULT_USERNAME'=>'fixture','DATASOURCES_DEFAULT_PASSWORD'=>'dummy','DATASOURCES_DEFAULT_DATABASE'=>'fixture','PASSBOLT_SSL_FORCE'=>'true']));
    foreach (['ready','server.asc','private.asc','smtp.json'] as $name) file_put_contents("$v/$name",'fixture');
    file_put_contents("$v/fingerprint",str_repeat('A',40));
    file_put_contents("$v/listen.conf","listen 127.0.0.1:18080;\n");
    putenv('SYNOPKG_PKG_STATUS=UPGRADE');
    denied(fn()=>lifecycle('purge',$v));
    putenv('SYNOPKG_PKG_STATUS=UNINSTALL');
    denied(fn()=>lifecycle('purge',$v));
    putenv('wizard_life_confirm=DELETE fixture fixture');
    file_put_contents("$v/db-origin",'external');
    denied(fn()=>lifecycle('purge',$v));
    file_put_contents("$v/db-origin",'package');
    $pw=bin2hex(random_bytes(16));
    putenv("wizard_life_key=$pw");
    denied(fn()=>lifecycle('backup',$v));
    ensure(is_file("$v/ready") && $db!==null);
    putenv("wizard_life_repeat=$pw");
    lifecycle('backup',$v);
    ensure($db===null && !file_exists("$v/ready") && count(glob("$v/backups/*.pbn"))===1);
    putenv('SYNOPKG_PKG_STATUS=INSTALL');
    $db=new Fixture;
    denied(fn()=>lifecycle('restore',$v));
    ensure(!file_exists("$v/settings.json") && $db!==null);
    $db=null;
    lifecycle('restore',$v);
    ensure(file_get_contents("$v/smtp.json")==='fixture' && $db->query('SELECT payload FROM users')->fetchColumn()==='demo');
    lifecycle('reuse',$v);
    putenv('SYNOPKG_PKG_STATUS=UNINSTALL');
    lifecycle('purge',$v);
    ensure($db===null && !file_exists("$v/settings.json") && count(glob("$v/backups/*.pbn"))===1);
    echo "OK simulated backup, conflict refusal, restore, reuse and purge\n";
} finally { removeTree($dir); }
