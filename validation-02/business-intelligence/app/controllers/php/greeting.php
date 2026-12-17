<?php
declare(strict_types=1);

use PolyFramework\Worker;

require getenv('POLY_SDK_ROOT') . '/php/Worker.php';

function greet(array $path): array
{
    return Worker::view('greeting', ['message' => 'Welcome, ' . $path['name'] . '!']);
}

Worker::serve(['greeting.show' => 'greet']);
