<?php
require __DIR__.'/../payload/lifecycle.php';
// Exercise actual row serialization and prepared inserts, mapping MariaDB metadata to SQLite.
class Fixture extends PDO {
    function __construct(){parent::__construct('sqlite::memory:');}
    function query(string $query,?int $fetchMode=null,mixed ...$args): PDOStatement|false {
        if ($query==='SHOW FULL TABLES') $query="SELECT name, 'BASE TABLE' FROM sqlite_master WHERE type='table'";
        if (preg_match('/SHOW CREATE TABLE `(\w+)`/',$query,$m)) $query="SELECT name, sql FROM sqlite_master WHERE name='$m[1]'";
        if (preg_match('/SHOW FULL COLUMNS FROM `(\w+)`/',$query,$m)) $query="SELECT name AS Field, '' AS Extra FROM pragma_table_info('$m[1]')";
        return parent::query($query);
    }
    function exec(string $query): int|false {
        if(str_starts_with($query,'SET ')) return 0;
        return parent::exec(str_starts_with($query,'START TRANSACTION')?'BEGIN':$query);
    }
}
$v=sys_get_temp_dir().'/pbn-test-'.bin2hex(random_bytes(6));
mkdir($v,0700);
try {
    mkdir("$v/jwt");
    foreach (array_merge(REQUIRED,OPTIONAL) as $name) file_put_contents("$v/$name",random_bytes(100));
    $from=new Fixture;
    foreach (TABLES_REQUIRED as $t) {
        $from->exec("CREATE TABLE `$t` (id INTEGER PRIMARY KEY, payload BLOB, note TEXT)");
        $stmt=$from->prepare("INSERT INTO `$t` VALUES (?,?,?)");
        $stmt->execute([0,"\0\xff\0",null]);
        $stmt->execute([1,random_bytes(512),"élève ' 🎉"]);
    }
    $password=bin2hex(random_bytes(16));
    putenv("wizard_life_repeat=$password");
    $file="$v/test.pbn";
    $hash=encryptArchive($file,$password,snapshot($from,$v));
    ensure(verifyArchive($file,$password)===$hash);
    try { saveSnapshot($from,$v,$password); throw new LogicException('invalid key accepted'); } catch (RuntimeException|JsonException $error) {}
    ensure(glob("$v/backups/*.pbn")===[]);
    $records=decryptArchive($file,$password);
    foreach ($records->current()[1] as $name=>$data) ensure(base64_decode($data)===file_get_contents("$v/$name"));
    $to=new Fixture;
    loadTables($to,$records);
    foreach (TABLES_REQUIRED as $t) {
        $q="SELECT * FROM `$t` ORDER BY id";
        ensure($from->query($q)->fetchAll()===$to->query($q)->fetchAll());
    }
    echo "OK encrypted snapshot and restore of five SQLite fixture tables and all files\n";
} finally { removeTree($v); }
