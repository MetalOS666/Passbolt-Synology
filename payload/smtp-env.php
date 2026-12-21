<?php
function smtpEnv(array $s): void {
    $tls = $s['mode']==='starttls';
    foreach ([
        'EMAIL_TRANSPORT_DEFAULT_HOST'=>($tls?'':'ssl://').$s['host'],
        'EMAIL_TRANSPORT_DEFAULT_PORT'=>$s['port'],
        'EMAIL_TRANSPORT_DEFAULT_TLS'=>$tls?'1':'0',
        'EMAIL_TRANSPORT_DEFAULT_USERNAME'=>$s['user'],
        'EMAIL_TRANSPORT_DEFAULT_PASSWORD'=>$s['password'],
        'EMAIL_DEFAULT_FROM'=>$s['from'],
        'EMAIL_DEFAULT_FROM_NAME'=>$s['name'],
    ] as $key=>$value) putenv("$key=$value");
}
