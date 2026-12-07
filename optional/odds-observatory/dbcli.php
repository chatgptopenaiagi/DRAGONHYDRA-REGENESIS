<?php
declare(strict_types=1);
if (PHP_SAPI !== 'cli') {http_response_code(404);exit;}
ini_set('display_errors','0'); ini_set('log_errors','0');
require __DIR__.'/schema.php';
function statement(PDO $db,string $sql,array $args=[]):PDOStatement {$q=$db->prepare($sql);$q->execute($args);return $q;}
function connect_db(string $engine,bool $system,array $login):PDO {
    if ($engine==='pg') {
        $db=new PDO('pgsql:host=127.0.0.1;port=5432;dbname='.($system?'postgres':'dragonhydra_odds').';sslmode=disable;connect_timeout=4',$login[0],$login[1],[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
    } elseif ($engine==='ms') {
        $db=new PDO('odbc:Driver={ODBC Driver 18 for SQL Server};Server=lpc:localhost;Database='.($system?'master':'DragonHydraOdds').';Trusted_Connection=Yes;Encrypt=Yes;TrustServerCertificate=Yes;APP=DragonHydraOdds',null,null,[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
    } else throw new RuntimeException('invalid engine');
    return $db;
}
function probe(PDO $db,string $e):array {
    if ($e==='pg') return ['exists'=>(bool)statement($db,'SELECT COUNT(*) FROM pg_database WHERE datname=?',['dragonhydra_odds'])->fetchColumn(),'path'=>statement($db,"SELECT current_setting('data_directory')")->fetchColumn(),'extra'=>statement($db,"SELECT pg_tablespace_location(oid) FROM pg_tablespace WHERE pg_tablespace_location(oid)<>''")->fetchAll(PDO::FETCH_COLUMN)];
    return ['exists'=>(bool)statement($db,'SELECT COUNT(*) FROM sys.databases WHERE name=?',['DragonHydraOdds'])->fetchColumn(),'path'=>statement($db,"SELECT CONVERT(varchar(500),SERVERPROPERTY('InstanceDefaultDataPath'))")->fetchColumn(),'extra'=>statement($db,"SELECT CONVERT(varchar(500),SERVERPROPERTY('InstanceDefaultLogPath'))")->fetchAll(PDO::FETCH_COLUMN)];
}
function operation(array $r):array {
    $e=$r['engine'];$op=$r['op'];$login=$r['login']??[];
    if ($op==='probe'||$op==='create') {
        $db=connect_db($e,true,$login);$p=probe($db,$e);
        if ($op==='create'&&!$p['exists']){
            if (($r['confirm']??'')!=='create dedicated database')throw new RuntimeException('confirmation required');
            foreach(array_merge([$p['path']],$p['extra']) as $path)if(!preg_match('~^C:[/\\\\]~i',$path))throw new RuntimeException('unverified storage');
            statement($db,$e==='pg'?'CREATE DATABASE dragonhydra_odds TEMPLATE template0 ENCODING \'UTF8\' TABLESPACE pg_default':'CREATE DATABASE DragonHydraOdds');
            $p['created']=true;
        }
        return $p;
    }
    $db=connect_db($e,false,$login);$db->beginTransaction();
    try {
        if ($e==='pg'){statement($db,"SET LOCAL lock_timeout='8s'");statement($db,"SET LOCAL statement_timeout='120s'");}
        else {statement($db,"SET LOCK_TIMEOUT 8000");statement($db,"SET XACT_ABORT ON");}
        if ($op==='import'||$op==='append'||$op==='audit'){
            if (($r['confirm']??'')!=='append checked rows')throw new RuntimeException('confirmation required');
            if($e==='pg')statement($db,'SELECT pg_advisory_xact_lock(67331592)');
            else { $lock=statement($db,"DECLARE @s int; EXEC @s=sys.sp_getapplock @Resource='DHR_ODDS_IMPORT',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=8000; IF @s<0 THROW 51000,'lock unavailable',1;");$lock->closeCursor();}
            if ($op==='import'){ensure_schema($db,$e);if($e==='ms')ensure_reader($db);}
            $summary=[];
            foreach($r['tables'] as $name=>$rows){
                if($op==='audit'&&!in_array($name,['verification_receipts','contradiction_log'],true))throw new RuntimeException('wrong audit table');
                $summary[$name]=ingest($db,$e,$name,$rows);
            }
            $db->commit();return ['status'=>'verified','rows'=>$summary];
        }
        if ($op==='reader' && $e==='ms'){
            ensure_reader($db);$db->commit();return ['status'=>'ready'];
        }
        if ($op==='publication'){
            $id=$r['id']??'';
            if (!preg_match('/^[a-f0-9]{64}$/D',$id))throw new RuntimeException('invalid publication');
            $q=statement($db,'SELECT total_chunks,head_hash FROM publications WHERE id=?',[$id]);
            $meta=$q->fetch(PDO::FETCH_NUM);$q->closeCursor();
            if(!$meta)throw new RuntimeException('publication missing');
            $q=statement($db,'SELECT ordinal,CAST(chunk_data AS varchar(2500)) FROM publication_chunks WHERE publication=? ORDER BY ordinal',[$id]);
            $text='';$n=0;
            while($row=$q->fetch(PDO::FETCH_NUM)){
                if((int)$row[0]!==$n++)throw new RuntimeException('chunk order differs');
                $text.=$row[1];
            }
            $q->closeCursor();
            if($n!==(int)$meta[0] || !hash_equals($id,hash('sha256',$text)))throw new RuntimeException('publication checksum differs');
            $db->commit();return ['head'=>$meta[1],'bytes'=>base64_encode($text)];
        }
        if ($op==='latest_audit'){
            $h=$r['receipt']??'';
            if (!preg_match('/^[a-f0-9]{64}$/D',$h))throw new RuntimeException('invalid receipt');
            $query="SELECT ".($e==='ms'?'TOP(1) ':'')."id FROM verification_receipts WHERE receipt_hash=? AND engine='MCP/fixture' ORDER BY checked_utc DESC,id DESC".($e==='pg'?' LIMIT 1':'');
            $q=statement($db,$query,[$h]);$id=$q->fetchColumn();$q->closeCursor();$data=null;
            if($id){
                $text='';for($i=1;$i<100000;$i+=2000){
                    $q=statement($db,'SELECT CAST(SUBSTRING(detail,CAST(? AS int),2000) AS varchar(2000)) FROM verification_receipts WHERE id=?',[$i,$id]);
                    $part=$q->fetchColumn();$q->closeCursor();$text.=$part;if(strlen($part)<2000)break;
                }
                if(!hash_equals($id,'mcp-'.hash('sha256',$text)))throw new RuntimeException('audit checksum differs');
                $data=json_decode($text,true,512,JSON_THROW_ON_ERROR);
            }
            $db->commit();return ['id'=>$id?:null,'audit'=>$data];
        }
        if ($op==='scientific_seals'){
            $result=[];
            foreach(['fixtures','model_runs','sealed_forecasts'] as $name){
                $digest=hash_init('sha256');$count=0;
                $q=statement($db,"SELECT * FROM $name ORDER BY id");
                while($row=$q->fetch(PDO::FETCH_NUM)){foreach($row as $value){hash_update($digest,$value===null?"N":("V".strlen((string)$value).":".(string)$value));}hash_update($digest,";");$count++;}
                $q->closeCursor();$result[$name]=['count'=>$count,'sha256'=>hash_final($digest)];
            }
            $db->commit();return $result;
        }
        if ($op==='finding_append' ||$op==='finding_read'){require_once __DIR__.'/scientific_findings.php';$result=findings($db,$e,$r);$db->commit();return $result;}
        if ($op==='inspect'){
            $counts=[];foreach(schema_def() as $name=>$cols)$counts[$name]=(int)statement($db,"SELECT COUNT(*) FROM $name")->fetchColumn();
            $db->commit();return ['counts'=>$counts];
        }
        throw new RuntimeException('unknown operation');
    }catch(Throwable $x){if($db->inTransaction())$db->rollBack();throw $x;}
}
try {$request=json_decode(stream_get_contents(STDIN),true,512,JSON_THROW_ON_ERROR);echo json_encode(operation($request),JSON_THROW_ON_ERROR);}
catch(Throwable $x){$msg=$x->getMessage();$cat=$x instanceof PDOException?'database operation failed':$msg;
if($x instanceof PDOException){foreach(['does not exist','already exists','too long','truncat','permission','syntax','invalid precision','not supported','multi-statement','cannot be executed','must be the only','JSON text is not properly formatted','Conversion failed','Invalid object name','Invalid column name','serialization','preparing','cursor','parameter','data type','no password','authentication','could not connect','not allowed','bound','active transaction','tempdb','expression','not implemented','database is being accessed'] as $v)if(stripos($msg,$v)!==false){$cat=$v;break;}}
echo json_encode(['error'=>$cat,'code'=>(string)$x->getCode(),'stage'=>$GLOBALS['stage']??null]);exit(1);}
