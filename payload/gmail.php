<?php
declare(strict_types=1);
umask(0077);
$dir = getenv('HOME');
$email = preg_replace('/^[\s\p{Z}\x{FEFF}\x{200B}]+|[\s\p{Z}\x{FEFF}\x{200B}]+$/u', '', (string)getenv('gmail_address'));
$password = preg_replace('/[\s\p{Z}\x{FEFF}\x{200B}]+/u', '', (string)getenv('gmail_secret'));
if ($email === '') exit(96);
if (!$email || !filter_var($email,FILTER_VALIDATE_EMAIL)) exit(93);
if (!preg_match('/@(gmail|googlemail)\.com$/iD',$email)) exit(97);
if ($password === '') exit(98);
if (!$password || !preg_match('/^[a-zA-Z0-9]{16}$/D',$password)) exit(94);
$data = json_encode(['email'=>$email,'password'=>$password],JSON_THROW_ON_ERROR);
$tmp = tempnam($dir, 'smtp-');
if (!$tmp || file_put_contents($tmp,$data)!==strlen($data) || !chmod($tmp,0600) ||
    !rename($tmp,"$dir/gmail.json")) {
    if ($tmp && is_file($tmp)) unlink($tmp);
    exit(95);
}
