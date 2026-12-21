<?php
declare(strict_types=1);
set_exception_handler(static function(Throwable $e): void { exit(85); });
$v = getenv('HOME');
$c = json_decode(file_get_contents("$v/settings.json"),true,512,JSON_THROW_ON_ERROR);
$db = $c['DATASOURCES_DEFAULT_DATABASE'];
$user = $c['DATASOURCES_DEFAULT_USERNAME'];
if (!preg_match('/^[a-zA-Z0-9_]{1,64}$/D',$db)) exit(87);
if (!preg_match('/^[a-zA-Z0-9_]{1,32}$/D',$user) || strtolower($user)==='root') exit(88);
$url = $c['APP_FULL_BASE_URL'];
if (!filter_var($url,FILTER_VALIDATE_URL) || !preg_match('~^https://[a-zA-Z0-9.-]+(:[0-9]{1,5})?$~D',$url)) exit(89);
if (!preg_match('/^listen 127\.0\.0\.1:([1-9][0-9]{3,4});$/D',trim(file_get_contents("$v/listen.conf")),$m)
    || (int)$m[1]<1024 || (int)$m[1]>65535) exit(90);
if (($c['DATASOURCES_DEFAULT_HOST'] ?? '') !== 'localhost') exit(91);
if (!filter_var(getenv('pb_email'),FILTER_VALIDATE_EMAIL)) exit(82);
foreach (['first','last'] as $k) {
    if (!preg_match('/^[^\x00-\x1f-][^\x00-\x1f]{0,99}$/uD',getenv("pb_$k"))) exit(82);
}
$pdo = new PDO("mysql:unix_socket=/run/mysqld/mysqld10.sock;dbname=$db;charset=utf8mb4",
    $user,$c['DATASOURCES_DEFAULT_PASSWORD'],[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
if ($pdo->query('SHOW TABLES')->fetchColumn() !== false) exit(83);
if (is_link("$v/jwt")) exit(84);
$files = scandir("$v/jwt");
if ($files !== ['.', '..'] && $files !== ['.', '..', 'jwt.key', 'jwt.pem']) exit(84);
