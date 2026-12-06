<?php
declare(strict_types=1);
function history_doc(PDO $db,string $edition,string $key):array{
    $q=sql($db,'EXEC dbo.gfh_read_document ?,?',[$edition,$key]);
    $doc='';$seq=0;$rid=null;
    while($row=$q->fetch(PDO::FETCH_NUM)){
        if((int)$row[0]!==$seq++ || ($rid!==null&&$row[1]!==$rid))fail(503,'Historical fragment sequence differs');
        $rid=$row[1];$doc.=$row[2];if(strlen($doc)>9000000)fail(413,'Historical view exceeds limit');
    }
    $q->closeCursor();if(!$seq)fail(404,'Historical view unavailable');
    if(!hash_equals($rid,hash('sha256',json_encode([$key,$doc],JSON_UNESCAPED_SLASHES|JSON_THROW_ON_ERROR))))fail(503,'Historical document hash differs');
    return json_decode($doc,true,512,JSON_THROW_ON_ERROR);
}
function history_api(PDO $db,string $base):never{
    $ptr=json_decode(file_get_contents("$base/state/historical/active.json"),true,512,JSON_THROW_ON_ERROR);
    $edition=$ptr['edition'];$key=$_GET['key']??'menu';
    if(!preg_match('/^[a-f0-9]{64}$/D',$edition)||!is_string($key)||!preg_match('/^(menu|sources|research|cohort-[a-f0-9]{24}|team-[a-f0-9]{24}|page-[a-f0-9]{24}-[0-9]{1,5}|fields-[a-f0-9]{64}|raw-[a-f0-9]{64}-[0-9]{1,5}|odds-[a-f0-9]{64}-[0-9]{1,7})$/D',$key))fail(400,'Invalid historical selection');
    if(isset($_GET['edition'])&&$edition!==$_GET['edition'])fail(409,'Edition changed; reload the historical catalogue');
    if(str_starts_with($key,'odds-')){
        [, $sid,$line]=explode('-',$key);$line=(int)$line;if($line<2)fail(400,'Invalid record');
        $fields=history_doc($db,$edition,'fields-'.$sid);$rows=history_doc($db,$edition,'raw-'.$sid.'-'.intdiv($line-2,30));
        $raw=null;foreach($rows as $r)if($r[0]===$line)$raw=$r[2];if($raw===null)fail(404,'Missing observation');
        $groups=[];$other=[];
        foreach($fields['columns'] as $i=>$col){
            $v=$raw[$i]??'';if(($col['market']??null)!=='match_1X2')continue;
            $side=substr(trim($col['name']),-1);if(!in_array($side,['H','D','A'],true))continue;
            $k=$col['source_code'].' / '.$col['price_stage'];$groups[$k][$side]=$v;
        }
        $data=[];foreach($groups as $name=>$g){
            $p=[];foreach(['H','D','A'] as $side){$x=$g[$side]??null;if(is_numeric($x)&&(float)$x>=1&&is_finite((float)$x))$p[$side]=1/(float)$x;}
            if(!$p)continue;$sum=count($p)===3?array_sum($p):null;$normal=$sum?array_map(fn($v)=>$v/$sum,$p):null;
            $data[]=['source'=>$name,'decimal'=>$g,'implied'=>$p,'overround'=>$sum===null?null:$sum-1,'normalized'=>$normal];
        }
        $data=['markets'=>$data,'record'=>$line,'source'=>$fields['paths'],'sha256'=>$fields['sha256'],'columns'=>array_column($fields['columns'],'name'),'raw'=>$raw];
    }else {
        $data=history_doc($db,$edition,$key);
        if(str_starts_with($key,'cohort-')){
            $goals=0;foreach($data['months'] as $m)$goals+=$m[2]+$m[3];
            $baseline=$data['n']?$goals/(2*$data['n']):null;
            $data['strength']=[];foreach($data['teams'] as $t)$data['strength'][$t[4]]=$baseline?[$t[2]/$baseline,$t[3]/$baseline]:[null,null];
        }
    }
    header('Content-Type: application/json; charset=utf-8');header("X-DHR-History: $edition");echo json_encode($data,JSON_THROW_ON_ERROR);exit;
}
