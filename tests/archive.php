<?php
require __DIR__.'/../payload/lifecycle.php';
function reject(callable $fn): void {
    try { $fn(); } catch(Throwable $e) {return;}
    throw new Exception('accepted invalid input');
}
$tmp=sys_get_temp_dir().'/pbn-test-'.bin2hex(random_bytes(6));
mkdir($tmp,0700);
try {
    $password=bin2hex(random_bytes(18));
    $path="$tmp/archive";
    $rows=[['files',['fixture'=>'DO_NOT_EXPOSE']],['row',[null,'',base64_encode(random_bytes(90000))]]];
    $hash=encryptArchive($path,$password,$rows);
    ensure(iterator_to_array(decryptArchive($path,$password))===$rows);
    ensure(verifyArchive($path,$password)===$hash);
    reject(fn()=>verifyArchive($path,$password.'!'));
    $bytes=file_get_contents($path);
    ensure(!str_contains($bytes,'DO_NOT_EXPOSE'));
    foreach ([substr($bytes,0,-1),$bytes.'x',substr_replace($bytes,$bytes[61]^"\x01",61,1)] as $bad) {
        file_put_contents("$tmp/bad",$bad);
        reject(fn()=>verifyArchive("$tmp/bad",$password));
    }
    $identity=['DATASOURCES_DEFAULT_HOST'=>'localhost','DATASOURCES_DEFAULT_DATABASE'=>'passbolt','DATASOURCES_DEFAULT_USERNAME'=>'passbolt'];
    ensure(identity($identity)===['passbolt','passbolt']);
    foreach (['DATABASE'=>'mysql','USERNAME'=>'root','HOST'=>'remote'] as $k=>$value)
        reject(fn()=>identity(['DATASOURCES_DEFAULT_'.$k=>$value]+$identity));
    reject(fn()=>identity(['DATASOURCES_DEFAULT_DATABASE'=>'a; DROP']+$identity));
    mkdir("$tmp/work");
    symlink($path,"$tmp/work/link");
    removeTree("$tmp/work");
    ensure(is_file($path));
    echo "OK authenticated archive, wrong key, truncation, tamper, trailing bytes, identifiers and symlinks\n";
} finally { removeTree($tmp); }
