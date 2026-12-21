<?php
$v = '/var/packages/PassboltNative/var';
foreach (json_decode(file_get_contents("$v/settings.json"),true,512,JSON_THROW_ON_ERROR) as $k=>$value) {
    putenv("$k=$value");
}
putenv('PASSBOLT_GPG_SERVER_KEY_FINGERPRINT='.trim(file_get_contents("$v/fingerprint")));
require_once __DIR__.'/smtp-env.php';
if (PHP_SAPI==='cli' && getenv('PB_TEST_STDIN')==='1') {
    putenv('PB_TEST_STDIN');
    smtpEnv(json_decode(stream_get_contents(STDIN),true,512,JSON_THROW_ON_ERROR));
} elseif (is_file("$v/smtp.json")) {
    smtpEnv(json_decode(file_get_contents("$v/smtp.json"),true,512,JSON_THROW_ON_ERROR));
} elseif (is_file("$v/gmail.json")) {
    $smtp = json_decode(file_get_contents("$v/gmail.json"),true,512,JSON_THROW_ON_ERROR);
    putenv('EMAIL_TRANSPORT_DEFAULT_HOST=smtp.gmail.com');
    putenv('EMAIL_TRANSPORT_DEFAULT_PORT=587');
    putenv('EMAIL_TRANSPORT_DEFAULT_TLS=true');
    putenv('EMAIL_TRANSPORT_DEFAULT_USERNAME='.$smtp['email']);
    putenv('EMAIL_TRANSPORT_DEFAULT_PASSWORD='.$smtp['password']);
    putenv('EMAIL_DEFAULT_FROM='.$smtp['email']);
    unset($smtp);
}
