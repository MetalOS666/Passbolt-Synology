<?php
declare(strict_types=1);
umask(0077);
$dir=getenv('HOME');
$target=__DIR__;
$presets=['gmail'=>['smtp.gmail.com',587,'starttls'],'ovh'=>['ssl0.ovh.net',465,'ssl'],'outlook'=>['smtp-mail.outlook.com',587,'starttls']];
function savePrivate(string $path,string $data): void {
    $temp=tempnam(dirname($path),'.mail-');
    if (!$temp || file_put_contents($temp,$data)!==strlen($data) || !chmod($temp,0600) || !rename($temp,$path)) {
        if ($temp && is_file($temp)) unlink($temp);
        throw new RuntimeException('',95);
    }
}
function testMail(array $input,bool $save): int {
    global $dir,$target,$presets;
    foreach ($input as $value) if (!is_string($value) || preg_match('/[\r\n\x00]/',$value)) return 93;
    $provider=$input['provider']??'custom';
    if ($provider==='outlook') return 99;
    if ($provider!=='custom' && !isset($presets[$provider])) return 93;
    [$host,$port,$mode]=$presets[$provider]??[trim($input['host']??''),(int)($input['port']??0),$input['mode']??''];
    if (!filter_var($host,FILTER_VALIDATE_DOMAIN,FILTER_FLAG_HOSTNAME) || $port<1 || $port>65535 || !in_array($mode,['ssl','starttls'],true)) return 93;
    $from=trim($input['from']??'');
    $name=trim($input['name']??'')?:'Passbolt';
    $to=trim($input['to']??'')?:$from;
    if (!filter_var($from,FILTER_VALIDATE_EMAIL)||!filter_var($to,FILTER_VALIDATE_EMAIL)) return 96;
    $auth=($input['auth']??'yes')!=='no';
    $user=$auth?(trim($input['user']??'')?:$from):'';
    $password=$auth?($input['password']??''):'';
    if ($provider==='gmail' && $auth) {
        $password=preg_replace('/[\s\p{Z}\x{200B}\x{FEFF}]+/u','',$password);
        if (!preg_match('/^[a-zA-Z0-9]{16}$/D',$password)) return 94;
    }
    if ($auth && $password==='') return 94;
    if ($provider==='custom' && !preg_match('/^[0-9]{1,5}$/D',$input['port']??'')) return 93;
    $cfg=compact('provider','host','port','mode','from','name','user','password','to');
    if (configuredInDatabase()) return 91;
    $json=json_encode($cfg,JSON_THROW_ON_ERROR);
    $env=['PATH'=>getenv('PATH'),'HOME'=>$dir,'GNUPGHOME'=>"$dir/gnupg",'PHPRC'=>"$target/php.ini",'PHP_INI_SCAN_DIR'=>"$target/ini",'OPENSSL_CONF'=>"$target/openssl.cnf",'PB_TEST_STDIN'=>'1'];
    $proc=proc_open(["$target/bin/php",'bin/cake.php','passbolt','send_test_email','-r',$to],
        [0=>['pipe','r'],1=>['pipe','w'],2=>['redirect',1]],$pipes,"$target/app",$env);
    if (!$proc) return 92;
    $n=fwrite($pipes[0],$json);
    fclose($pipes[0]);
    // Drain both streams. Never persist the SMTP trace or show it to DSM.
    $tail='';
    while (!feof($pipes[1])) {
        $chunk=fread($pipes[1],8192);
        if ($chunk===false) break;
        $tail=substr($tail.$chunk,-16384);
    }
    fclose($pipes[1]);
    if (proc_close($proc)!==0 || $n!==strlen($json)) {
        if (preg_match('/\b(535|534)\b|authentication (failed|unsuccessful)|invalid credentials/i',$tail)) return 111;
        if (preg_match('/certificate verify failed|TLS handshake|failed to enable crypto|SSL operation failed/i',$tail)) return 113;
        if (preg_match('/getaddrinfo|connection (refused|timed out)|network is unreachable|name resolution/i',$tail)) return 112;
        return 92;
    }
    if ($save) savePrivate("$dir/smtp.json",$json);
    return 0;
}
function attempt(array $in,bool $save): int {
    global $dir;
    try {
        $lock=fopen("$dir/smtp.lock",'c');
        if (!$lock || !flock($lock,LOCK_EX|LOCK_NB)) return 95;
        return testMail($in,$save);
    } catch (Throwable $e) {return 95;}
}
if (($argv[1]??'')==='wizard') {
    $in=[];
    foreach (['from','name','user','password','to','host','port'] as $k) $in[$k]=(string)getenv("wizard_smtp_$k");
    $checked=fn($k)=>in_array(getenv("wizard_smtp_$k"),['1','true','on','yes'],true);
    if (!$checked('send')) exit;
    foreach (['gmail','ovh','outlook','custom'] as $k) if ($checked($k)) $in['provider']=$k;
    if (!isset($in['provider'])) $in['provider']='custom';
    $in['mode']=$checked('ssl')?'ssl':'starttls';
    $in['auth']=$checked('noauth')?'no':'yes';
    $result=attempt($in,true);
    savePrivate("$dir/smtp-result",(string)$result);
    exit($result);
}
function configuredInDatabase(): bool {
    global $dir;
    $base=json_decode(file_get_contents("$dir/settings.json"),true,512,JSON_THROW_ON_ERROR);
    $db=$base['DATASOURCES_DEFAULT_DATABASE'];
    if (!preg_match('/^[a-zA-Z0-9_]+$/D',$db)) throw new RuntimeException();
    $pdo=new PDO("mysql:unix_socket=/run/mysqld/mysqld10.sock;dbname=$db",$base['DATASOURCES_DEFAULT_USERNAME'],$base['DATASOURCES_DEFAULT_PASSWORD']);
    return (bool)$pdo->query("SELECT 1 FROM organization_settings WHERE property='smtp' LIMIT 1")->fetchColumn();
}
if (($argv[1]??'')==='configured') {
    try { exit(configuredInDatabase()?0:1); } catch (Throwable $e) { exit(1); }
}
exit(1);
