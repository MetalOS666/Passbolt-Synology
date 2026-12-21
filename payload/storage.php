<?php
declare(strict_types=1);
require_once __DIR__.'/archive.php';
const SOCKET='/run/mysqld/mysqld10.sock';
const REQUIRED=['settings.json','listen.conf','fingerprint','server.asc','private.asc','jwt/jwt.key','jwt/jwt.pem'];
const OPTIONAL=['smtp.json','gmail.json','mail-enabled','db-origin'];
const TABLES_REQUIRED=['users','resources','secrets','organization_settings','gpgkeys'];
function setting(array $c,string $name): string {
    $value=$c['DATASOURCES_DEFAULT_'.$name]??null;
    ensure(is_string($value) && $value!=='',104);
    return $value;
}
function identity(array $c): array {
    $db=setting($c,'DATABASE');
    $user=setting($c,'USERNAME');
    ensure((bool)preg_match('/^[a-zA-Z0-9_]{1,64}$/D',$db) &&
        (bool)preg_match('/^[a-zA-Z0-9_]{1,32}$/D',$user) &&
        !in_array(strtolower($db),['mysql','sys','information_schema','performance_schema','test'],true)
        && !in_array(strtolower($user),['root','mysql','admin','mariadb','synology'],true)
        && setting($c,'HOST')==='localhost',104);
    return [$db,$user];
}
function connection(array $c,bool $admin=false): PDO {
    [$db,$user]=identity($c);
    $pass=$admin?(string)getenv('wizard_life_root'):setting($c,'PASSWORD');
    ensure($pass!=='' && (!$admin || $pass!==setting($c,'PASSWORD')),105);
    return new PDO('mysql:unix_socket='.SOCKET.';charset=utf8mb4'.($admin?'':";dbname=$db"),
        $admin?'root':$user,$pass,[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,
        PDO::MYSQL_ATTR_MULTI_STATEMENTS=>false,PDO::ATTR_EMULATE_PREPARES=>false]);
}
function scalar(PDO $p,string $query,array $params): mixed {
    $s=$p->prepare($query);
    $s->execute($params);
    return $s->fetchColumn();
}
function tableNames(PDO $p): array {
    $list=$p->query('SHOW FULL TABLES')->fetchAll(PDO::FETCH_KEY_PAIR);
    ensure(!array_diff(TABLES_REQUIRED,array_keys($list)),106);
    foreach ($list as $name=>$type) ensure($type==='BASE TABLE' && (bool)preg_match('/^\w+$/D',$name),106);
    return array_keys($list);
}
function dedicated(PDO $root,PDO $p,array $c): void {
    [$db,$user]=identity($c);
    ensure((bool)preg_match('/^[a-zA-Z0-9]+$/D',$db),106);
    ensure($p->query('SELECT CURRENT_USER()')->fetchColumn()==="$user@localhost",106);
    $grants=$p->query('SHOW GRANTS')->fetchAll(PDO::FETCH_COLUMN);
    $all=false;
    foreach ($grants as $grant) {
        ensure(!str_contains($grant,'WITH GRANT OPTION'),106);
        if (str_starts_with($grant,"GRANT ALL PRIVILEGES ON `$db`.* TO ")) $all=true;
        else ensure(str_starts_with($grant,'GRANT USAGE ON *.* TO '),106);
    }
    ensure($all && (int)scalar($root,'SELECT COUNT(*) FROM mysql.user WHERE User=?',[$user])===1,106);
    ensure((int)scalar($root,'SELECT COUNT(*) FROM mysql.db WHERE Db=? AND (User<>? OR Host<>?)',[$db,$user,'localhost'])===0,106);
    foreach (['TRIGGERS'=>'TRIGGER_SCHEMA','ROUTINES'=>'ROUTINE_SCHEMA','EVENTS'=>'EVENT_SCHEMA'] as $table=>$field)
        ensure(!scalar($root,"SELECT COUNT(*) FROM information_schema.$table WHERE $field=?",[$db]),106);
    ensure(!scalar($root,"SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=? AND (ENGINE IS NULL OR ENGINE<>'InnoDB')",[$db]),106);
    ensure(!scalar($root,'SELECT COUNT(*) FROM information_schema.PROCESSLIST WHERE DB=? AND ID<>?',[$db,$p->query('SELECT CONNECTION_ID()')->fetchColumn()]),107);
}
function snapshot(PDO $p,string $v): Generator {
    $files=[];
    ensure(!is_link("$v/jwt"));
    foreach (array_merge(REQUIRED,OPTIONAL) as $name) {
        $path="$v/$name";
        ensure(!is_link($path));
        if (!file_exists($path) && in_array($name,OPTIONAL,true)) continue;
        ensure(is_file($path) && filesize($path)<2097152);
        $data=file_get_contents($path);
        ensure(is_string($data) && ($name==='mail-enabled'||strlen($data)>0));
        $files[$name]=base64_encode($data);
    }
    yield ['files',$files];
    $p->exec("SET time_zone='+00:00'");
    $p->exec('START TRANSACTION WITH CONSISTENT SNAPSHOT');
    $p->setAttribute(PDO::MYSQL_ATTR_USE_BUFFERED_QUERY,false);
    foreach (tableNames($p) as $name) {
        $ddl=$p->query("SHOW CREATE TABLE `$name`")->fetchAll(PDO::FETCH_NUM)[0][1];
        ensure(str_starts_with($ddl,"CREATE TABLE `$name` ("));
        $columns=[];
        foreach ($p->query("SHOW FULL COLUMNS FROM `$name`") as $col) {
            if (str_contains($col['Extra'],'GENERATED')) continue;
            ensure((bool)preg_match('/^\w+$/D',$col['Field']));
            $columns[]=$col['Field'];
        }
        yield ['table',$name,$ddl,$columns];
        $fields=implode('`,`',$columns);
        $rows=$p->query("SELECT `$fields` FROM `$name`");
        while (($row=$rows->fetch(PDO::FETCH_NUM))!==false)
            yield ['row',array_map(fn($x)=>$x===null?null:base64_encode((string)$x),$row)];
        $rows->closeCursor();
    }
    $p->exec('COMMIT');
    $p->setAttribute(PDO::MYSQL_ATTR_USE_BUFFERED_QUERY,true);
}
function loadTables(PDO $p,Generator $stream): void {
    $p->exec("SET time_zone='+00:00', FOREIGN_KEY_CHECKS=0, SQL_MODE='STRICT_ALL_TABLES,NO_AUTO_VALUE_ON_ZERO'");
    $counts=[];
    $stream->next();
    while ($stream->valid()) {
        $r=$stream->current();
        if ($r[0]==='table') {
            [,$name,$ddl,$columns]=$r;
            ensure((bool)preg_match('/^\w+$/D',$name) && !isset($counts[$name]) && str_starts_with($ddl,"CREATE TABLE `$name` ("));
            foreach ($columns as $col) ensure((bool)preg_match('/^\w+$/D',$col));
            $p->exec($ddl);
            $counts[$name]=0;
            $insert=$p->prepare("INSERT INTO `$name` (`".implode('`,`',$columns)."`) VALUES (".implode(',',array_fill(0,count($columns),'?')).")");
        } else {
            ensure($r[0]==='row' && isset($insert));
            $insert->execute(array_map(fn($x)=>$x===null?null:base64_decode($x,true),$r[1]));
            $counts[$name]++;
        }
        $stream->next();
    }
    $p->exec('SET FOREIGN_KEY_CHECKS=1');
    ensure(!array_diff(TABLES_REQUIRED,array_keys($counts)));
    foreach ($counts as $name=>$count) ensure((int)$p->query("SELECT COUNT(*) FROM `$name`")->fetchColumn()===$count);
}
