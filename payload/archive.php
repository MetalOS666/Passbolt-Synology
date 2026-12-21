<?php
declare(strict_types=1);

// PBN1: fixed Argon2id parameters, random salt, secretstream header,
// length-prefixed authenticated records, mandatory final record.
function ensure(bool $condition, int $code=103): void {
    if (!$condition) throw new RuntimeException('PB', $code);
}
function archiveKey(string $password, string $salt): string {
    ensure(strlen($password)>=16,102);
    return sodium_crypto_pwhash(32,$password,$salt,3,67108864,SODIUM_CRYPTO_PWHASH_ALG_ARGON2ID13);
}
function readBytes($file,int $size): string {
    $data=stream_get_contents($file,$size);
    ensure(is_string($data) && strlen($data)===$size);
    return $data;
}
function encryptArchive(string $path,string $password,iterable $records): string {
    $out=fopen($path,'xb');
    ensure((bool)$out);
    $salt=random_bytes(16);
    [$state,$header]=sodium_crypto_secretstream_xchacha20poly1305_init_push(archiveKey($password,$salt));
    $prefix='PBN1'.$salt.$header;
    ensure(fwrite($out,$prefix)===strlen($prefix));
    $hash=hash_init('sha256');
    foreach ($records as $record) {
        $msg=json_encode($record,JSON_THROW_ON_ERROR);
        ensure(strlen($msg)<33554432);
        hash_update($hash,$msg."\n");
        $box=sodium_crypto_secretstream_xchacha20poly1305_push($state,$msg);
        ensure(fwrite($out,pack('N',strlen($box)).$box)===4+strlen($box));
    }
    $digest=hash_final($hash);
    $end=sodium_crypto_secretstream_xchacha20poly1305_push($state,$digest,'',SODIUM_CRYPTO_SECRETSTREAM_XCHACHA20POLY1305_TAG_FINAL);
    ensure(fwrite($out,pack('N',strlen($end)).$end)===4+strlen($end));
    ensure(fflush($out) && fsync($out) && fclose($out));
    return $digest;
}
function decryptArchive(string $path,string $password): Generator {
    ensure(!is_link($path) && is_file($path));
    $in=fopen($path,'rb');
    ensure(readBytes($in,4)==='PBN1');
    $key=archiveKey($password,readBytes($in,16));
    $state=sodium_crypto_secretstream_xchacha20poly1305_init_pull(readBytes($in,24),$key);
    $hash=hash_init('sha256');
    while (true) {
        $size=unpack('N',readBytes($in,4))[1];
        ensure($size>=17 && $size<=33554449);
        $pair=sodium_crypto_secretstream_xchacha20poly1305_pull($state,readBytes($in,$size));
        ensure($pair!==false);
        [$msg,$tag]=$pair;
        if ($tag===SODIUM_CRYPTO_SECRETSTREAM_XCHACHA20POLY1305_TAG_FINAL) {
            ensure(hash_equals(hash_final($hash),$msg) && fgetc($in)===false && feof($in));
            fclose($in);
            return $msg;
        }
        ensure($tag===0);
        hash_update($hash,$msg."\n");
        yield json_decode($msg,true,32,JSON_THROW_ON_ERROR);
    }
}
function verifyArchive(string $path,string $password): string {
    $records=decryptArchive($path,$password);
    foreach ($records as $_) {}
    return $records->getReturn();
}
