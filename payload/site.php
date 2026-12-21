<?php
// Publish only the validated HTTPS origin. Read-only DSM targets use manual entry.
$dir=__DIR__.'/ui';
if (!is_writable($dir)) exit;
$base=json_decode(file_get_contents(getenv('HOME').'/settings.json'),true);
$url=$base['APP_FULL_BASE_URL']??'';
if (!is_string($url) || !preg_match('~^https://[a-zA-Z0-9.-]+(:[0-9]{1,5})?/?$~D',$url) || !filter_var($url,FILTER_VALIDATE_URL)) exit;
$file=tempnam($dir,'.site-');
if ($file && file_put_contents($file,json_encode($url)) && chmod($file,0644) && rename($file,$dir.'/site.json')) exit;
if ($file) unlink($file);
