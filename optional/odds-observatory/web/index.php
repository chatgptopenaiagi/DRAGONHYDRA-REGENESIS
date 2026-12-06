<?php
declare(strict_types=1);
ini_set('display_errors','0');
$base='C:/xampp/DRAGONHYDRA-REGENESIS/optional/odds-observatory';
function fail(int $n,string $s):never{http_response_code($n);header('Content-Type: application/json');echo json_encode(['error'=>$s]);exit;}
$token=getenv('DHR_WEB_SESSION');
if($_SERVER['REMOTE_ADDR']!=='127.0.0.1'||($_SERVER['HTTP_HOST']??'')!=='127.0.0.1'||!is_string($token)||strlen($token)!==64||!hash_equals($token,$_SERVER['HTTP_X_DHR_SESSION']??''))fail(403,'Private Observatory window required');
if(isset($_SERVER['HTTP_ORIGIN'])&&$_SERVER['HTTP_ORIGIN']!=='http://127.0.0.1')fail(403,'Origin rejected');
header("Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'");
header('Cache-Control: no-store');header('X-Content-Type-Options: nosniff');header('Referrer-Policy: no-referrer');header('X-Frame-Options: DENY');
$route=$_GET['api']??'home';$method=$_SERVER['REQUEST_METHOD'];
if(($route==='import'&&$method!=='POST')||($route!=='import'&&$method!=='GET'))fail(405,'Method not allowed');
if(in_array($route,['home','style','app'],true)){[$type,$file]=['home'=>['text/html','index.html'],'style'=>['text/css','style.css'],'app'=>['application/javascript','app.js']][$route];header("Content-Type: $type; charset=utf-8");readfile("$base/web/$file");exit;}
if(in_array($route,['history-home','history-style','history-app'],true)){[$type,$file]=['history-home'=>['text/html','history.html'],'history-style'=>['text/css','history.css'],'history-app'=>['application/javascript','history.js']][$route];header("Content-Type: $type; charset=utf-8");readfile("$base/web/$file");exit;}
if($route==='risk-history'){
    $dir='C:/xampp/DRAGONHYDRA-REGENESIS/research/dpal/results';
    $pack=[];foreach(['risk-coverage'=>'cc7021f14309f88bf274c53e440a834568987254b601a4ed8efe7896fdc6859e','summary'=>'e489b748e8f3f6a75fc7f2d6137aed316375c5a5c3480d9b303b20f099a5ab3f'] as $n=>$h){
    $b=file_get_contents("$dir/$n.json");if(!hash_equals($h,hash('sha256',$b)))fail(503,'Retrospective receipt differs');$pack[$n]=json_decode($b,true,512,JSON_THROW_ON_ERROR);}
    header('Content-Type: application/json');echo json_encode(['curves'=>$pack['risk-coverage'],'uncertainty'=>$pack['summary']['uncertainty'],'scored'=>$pack['summary']['scored'],'promoted'=>$pack['summary']['promoted']],JSON_THROW_ON_ERROR);exit;}
function sql(PDO $db,string $query,array $args=[]):PDOStatement{$q=$db->prepare($query);$q->execute($args);return $q;}
try {
    $ptr=json_decode(file_get_contents("$base/state/active-publication.json"),true,512,JSON_THROW_ON_ERROR);$pub=$ptr['publication'];
    if(!preg_match('/^[a-f0-9]{64}$/D',$pub))fail(503,'Publication unavailable');
    $db=new PDO('odbc:Driver={ODBC Driver 18 for SQL Server};Server=lpc:localhost;Database=DragonHydraOdds;Trusted_Connection=Yes;Encrypt=Yes;TrustServerCertificate=Yes;APP=DragonHydraOddsReader',null,null,[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
    // Only this database's contained read-only principal is effective for application queries.
    if(sql($db,"EXEC dbo.dhr_read_identity")->fetchColumn()!=="dhr_odds_reader")fail(503,"Reader unavailable");
    if($route==='history'){require "$base/web/history.php";history_api($db,$base);}
    $meta=sql($db,'EXEC dbo.dhr_read_publication ?',[$pub])->fetch(PDO::FETCH_NUM);
    if(!$meta||$meta[1]!==$ptr['head'])fail(503,'Publication pointer differs');
    if($route==='health'){header('Content-Type: application/json');echo json_encode(['publication'=>$pub,'sql'=>'SQL Server · integrated / contained reader','postgres'=>'Dual-store import verified','cache'=>getenv('DHR_CACHE_MODE')?:'Direct SQL','head'=>$ptr['head']]);exit;}
    $bytes='';$rows=sql($db,'EXEC dbo.dhr_read_chunks ?',[$pub]);$n=0;
    while($r=$rows->fetch(PDO::FETCH_NUM)){if((int)$r[0]!==$n++)fail(503,'Publication chunk order differs');$bytes.=$r[1];}
    $rows->closeCursor();
    if($n!=(int)$meta[0]||!hash_equals($pub,hash('sha256',$bytes)))fail(503,'Publication failed SHA-256 verification');
    if($route==='view'){header('Content-Type: application/json; charset=utf-8');header("X-DHR-Publication: $pub");echo $bytes;exit;}
    if(!in_array($route,['csv','import','audit'],true))fail(404,'Unknown operation');
    $h=$_GET['receipt']??'';if(!preg_match('/^[a-f0-9]{64}$/D',$h))fail(400,'Invalid receipt');
    $view=json_decode($bytes,true,512,JSON_THROW_ON_ERROR);$row=null;foreach($view['rows'] as $f)if($f['receipt']===$h){$row=$f;break;}if(!$row)fail(404,'Unknown fixture');
    if($route==='audit'){
        $q=sql($db,"EXEC dbo.dhr_read_audit ?",[$h]);$id=$q->fetchColumn();$q->closeCursor();$data=null;
        if($id){$s='';for($i=1;$i<100000;$i+=2000){$part=sql($db,'EXEC dbo.dhr_read_fragment ?,?',[$i,$id])->fetchColumn();$s.=$part;if(strlen($part)<2000)break;}
            if(!hash_equals($id,'mcp-'.hash('sha256',$s)))fail(503,'Audit digest differs');$data=json_decode($s,true,512,JSON_THROW_ON_ERROR);}
        header('Content-Type: application/json');$moments=[];foreach($row['models'] as $model=>$m){$grid=$m['diagnostic']['grid']??null;if(!$grid)continue;
        $home=$away=$visible=$outside=0.;foreach($grid as $i=>$r)foreach($r as $j=>$p){$home+=$p*$i;$away+=$p*$j;if($i<=5&&$j<=5)$visible+=$p;else $outside+=$p;}
        $moments[$model]=['home'=>$home,'away'=>$away,'visible'=>$visible,'outside'=>$outside];}
        echo json_encode(['audit'=>$data,'id'=>$id?:null,'moments'=>$moments],JSON_THROW_ON_ERROR);exit;
    }
    // Exact laboratory bytes are sealed in the publication when available.
    $csv=$row['comparison_csv']??null;
    if(!is_string($csv))fail(503,'Sealed CSV unavailable');
    if($route==='csv'){header('Content-Type: text/csv; charset=utf-8');header('Content-Disposition: attachment; filename="comparison.csv"');echo $csv;exit;}
    $candidate=file_get_contents('php://input',false,null,0,131073);
    if(strlen($candidate)>131072||!hash_equals(hash('sha256',$csv),hash('sha256',$candidate)))fail(422,'CSV differs from the sealed fixture projection');
    header('Content-Type: application/json');echo json_encode(['fixture'=>$row['fixture'],'receipt'=>$h,'csv_sha256'=>hash('sha256',$candidate),'rows'=>count($row['models']),'status'=>'validated; operator confirmation required']);
} catch(Throwable $e){fail(503,'Scientific SQL view unavailable or inconsistent');}
