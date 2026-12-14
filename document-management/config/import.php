<?php
require 'app/services/php/library.php';
try {
    registerFile(library(),$argv[1]??'',$argv[2]??'');
} catch (InvalidArgumentException $error) {
    fwrite(STDERR,$error->getMessage().PHP_EOL);
    exit(2);
}
