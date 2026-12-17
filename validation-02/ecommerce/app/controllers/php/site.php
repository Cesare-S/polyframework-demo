<?php
use PolyFramework\Worker;
require getenv('POLY_SDK_ROOT').'/php/Worker.php';
require __DIR__.'/../../services/php/store.php';

function page($title,$note,$data) {
    return Worker::view('page',compact('title','note')+['data'=>json_encode($data,JSON_THROW_ON_ERROR)]);
}
require __DIR__.'/api.php';
Worker::serve([
    'site.catalog'=>function($path) {
        $term=$path['term']??'';
        if (strlen($term)>100) return page('Search too long','Use at most 100 bytes.',[]);
        $q=store()->prepare('SELECT * FROM products WHERE instr(lower(name),lower(?)) OR instr(lower(category),lower(?))');
        $q->execute([$term,$term]);
        return page('Outdoor essentials',$term ? "Results for $term" : 'Gear for the next trail. Prices in EUR.', $q->fetchAll(PDO::FETCH_ASSOC));
    },
    'site.quote'=>function($path) {
        try {
            $items=[];
            foreach (explode(',',$path['items']) as $pair) {
                if (!preg_match('/^([1-9][0-9]{0,5})x([1-9][0-9]{0,3})$/D',$pair,$m) || isset($items[$m[1]]))
                    throw new InvalidArgumentException();
                $items[$m[1]]=(int)$m[2];
            }
            $lines=basket(store(),$items);
            return page('Demo checkout',sprintf('€%.2f total · Preview only. No payment or order placed.',array_sum(array_column($lines,'cents'))/100),$lines);
        } catch (InvalidArgumentException $e) {
            return page('Invalid basket','Check items and available stock.',[]);
        }
    }
], functions:['site.source'=>'confirmSource','site.confirm'=>fn($args)=>'confirmed'],
    http:['site.api'=>'api'],middleware:['site.guard'=>'guardApi']);
