<?php
declare(strict_types=1);
set_exception_handler(static function (Throwable $e): void {
    if ($e instanceof PDOException) {
        $code = (int)($e->errorInfo[1] ?? 0);
        exit([1045=>41,1049=>42,2002=>43,1044=>44,1007=>48,1396=>49,1819=>50][$code] ?? 45);
    }
    exit($e instanceof JsonException ? 72 : 73);
});
$v = getenv('HOME');
function input(string $key, string $pattern): string {
    $s = getenv("pb_$key");
    if ($s === false || !preg_match($pattern, $s)) {
        exit(['url'=>60,'port'=>61,'database'=>63,'user'=>64,'first'=>66,'last'=>67][$key] ?? 73);
    }
    return $s;
}
function port(string $key): int {
    $p = (int)input($key, '/^[1-9][0-9]{3,4}$/D');
    if ($p < 1024 || $p > 65535) exit(61);
    return $p;
}
// Accept a bare hostname or HTTPS origin, including copied whitespace.
$url = preg_replace('/^[\s\p{Z}\x{FEFF}\x{200B}]+|[\s\p{Z}\x{FEFF}\x{200B}]+$/u', '', (string)getenv('pb_url'));
if (!$url || !preg_match('~^(?:https://)?([a-z0-9.-]+)(?::([1-9][0-9]{0,4}))?/*$~iD', $url, $parts)) exit(60);
if (isset($parts[2]) && (int)$parts[2]>65535) exit(60);
$url = 'https://'.strtolower($parts[1]).(isset($parts[2]) ? ':'.$parts[2] : '');
if (!filter_var($url,FILTER_VALIDATE_URL)) exit(60);
$port = port('port');

$db = input('database','/^[a-zA-Z0-9_]{1,64}$/D');
$user = input('user','/^[a-zA-Z0-9_]{1,32}$/D');
if (strtolower($user)==='root') exit(64);
$admin = (string)getenv('pb_dbadminpass');
$password = (string)getenv('pb_password');
if ($admin === '' && $password === '') exit(51);
if ($password === '') $password = bin2hex(random_bytes(24)).'Aa1!';
if (!filter_var(getenv('pb_email'), FILTER_VALIDATE_EMAIL)) exit(65);
foreach (['first','last'] as $k) input($k,'/^[^\x00-\x1f-][^\x00-\x1f]{0,99}$/uD');
// Keep privileged credentials off TCP, including user-selected ports.
$socket = '/run/mysqld/mysqld10.sock';
if (!file_exists($socket) || filetype($socket) !== 'socket') exit(54);

foreach (['jwt','logs','tmp','body','fastcgi'] as $dir) {
    $path = "$v/$dir";
    if (is_link($path) || (!is_dir($path) && !@mkdir($path,0700)) || !is_writable($path)) exit(69);
    if ($dir === 'jwt' && scandir($path) !== ['.', '..']) exit(70);
}
$origin = $admin === '' ? 'external' : 'package';
if ($admin !== '') {
    if (!preg_match('/^[A-Za-z0-9]{1,64}$/D', $db)) exit(52);
    if (hash_equals($admin, $password)) exit(53);
    $server = new PDO("mysql:unix_socket=$socket;charset=utf8mb4", 'root', $admin,
        [PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION, PDO::MYSQL_ATTR_MULTI_STATEMENTS=>false]);
    unset($admin);

    $check = $server->prepare('SELECT 1 FROM information_schema.SCHEMATA WHERE SCHEMA_NAME = ?');
    $check->execute([$db]);
    if ($check->fetchColumn() !== false) exit(48);
    $check = $server->prepare('SELECT 1 FROM mysql.user WHERE User = ?');
    $check->execute([$user]);
    if ($check->fetchColumn() !== false) exit(49);
    unset($check);
    $account = "'$user'@'localhost'";
    $quoted = $server->quote($password);
    if ($quoted === false) exit(74);
    $server->exec("CREATE DATABASE `$db` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci");
    $server->exec("CREATE USER $account IDENTIFIED BY $quoted");
    $server->exec("GRANT ALL PRIVILEGES ON `$db`.* TO $account");
    unset($server, $quoted);
}
$pdo = new PDO("mysql:unix_socket=$socket;dbname=$db;charset=utf8mb4",$user,$password);
if ($pdo->query('SHOW TABLES')->fetchColumn() !== false) exit(47);
$config = ['APP_FULL_BASE_URL'=>$url,'SECURITY_SALT'=>bin2hex(random_bytes(32)),
'DATASOURCES_DEFAULT_HOST'=>'localhost',
'DATASOURCES_DEFAULT_DATABASE'=>$db,'DATASOURCES_DEFAULT_USERNAME'=>$user,
'DATASOURCES_DEFAULT_PASSWORD'=>$password,'PASSBOLT_SSL_FORCE'=>'true',
'PASSBOLT_GPG_SERVER_KEY_PUBLIC'=>"$v/server.asc",'PASSBOLT_GPG_SERVER_KEY_PRIVATE'=>"$v/private.asc"];
foreach (['db-origin'=>$origin,'settings.json'=>json_encode($config,JSON_THROW_ON_ERROR),'listen.conf'=>"listen 127.0.0.1:$port;\n"] as $file=>$data) {
    $handle = @fopen("$v/$file",'xb');
    if (!$handle || fwrite($handle,$data)!==strlen($data) || !fclose($handle)) exit(71);
}
