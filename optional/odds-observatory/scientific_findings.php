<?php
declare(strict_types=1);
// Only reached after the existing local database adapter authenticates and begins a transaction.
function findings(PDO $db,string $e,array $r):array {
    $pg=$e==='pg'; $write=$r['op']==='finding_append';
    $table=$pg?'public.scientific_findings':'dbo.scientific_findings';
    if($write){
        if(($r['confirm']??'')!=='append this finding')throw new RuntimeException('confirmation required');
        $body=$r['body']??'';$id=$r['id']??'';
        if(!is_string($body)||strlen($body)>7000||!preg_match('/^[\x20-\x7e]+$/D',$body)||!hash_equals(hash('sha256',$body),$id))throw new RuntimeException('invalid finding');
        $data=json_decode($body,true,16,JSON_THROW_ON_ERROR);
        if(($data['schema']??'')!=='dhr.finding.v1'||!in_array($data['classification']??'',['verified','contradicted','rejected_hypothesis'],true))throw new RuntimeException('invalid finding schema');
        if($pg){
            statement($db,'SELECT pg_advisory_xact_lock(67331593)')->closeCursor();
            if(!statement($db,"SELECT COUNT(*) FROM pg_catalog.pg_tables WHERE schemaname='public' AND tablename='scientific_findings'")->fetchColumn()){
                statement($db,"CREATE TABLE public.scientific_findings(id char(64) PRIMARY KEY, payload text NOT NULL)")->closeCursor();
                statement($db,"CREATE FUNCTION public.dhr_preserve_finding() RETURNS trigger LANGUAGE plpgsql AS 'BEGIN RAISE EXCEPTION ''scientific_findings is append-only''; END'")->closeCursor();
                statement($db,"CREATE TRIGGER dhr_preserve_finding BEFORE UPDATE OR DELETE OR TRUNCATE ON public.scientific_findings FOR EACH STATEMENT EXECUTE FUNCTION public.dhr_preserve_finding()")->closeCursor();
            }
            if(!statement($db,"SELECT COUNT(*) FROM pg_trigger WHERE tgrelid='public.scientific_findings'::regclass AND tgname='dhr_preserve_finding' AND tgenabled IN ('O','A') AND (tgtype & 58)=58")->fetchColumn())throw new RuntimeException('append-only guard unavailable');
        }else{
            statement($db,"DECLARE @n int; EXEC @n=sys.sp_getapplock @Resource='DHR_SCIENTIFIC_FINDINGS',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=8000; IF @n<0 THROW 51000,'lock unavailable',1;")->closeCursor();
            statement($db,"IF OBJECT_ID('dbo.scientific_findings','U') IS NULL CREATE TABLE dbo.scientific_findings(id char(64) PRIMARY KEY, payload varchar(7000) NOT NULL) WITH (LEDGER=ON (APPEND_ONLY=ON))")->closeCursor();
            if(!statement($db,"SELECT COUNT(*) FROM sys.tables WHERE object_id=OBJECT_ID('dbo.scientific_findings') AND ledger_type=3")->fetchColumn())throw new RuntimeException('append-only ledger unavailable');
        }
        $old=statement($db,"SELECT COUNT(*) FROM $table WHERE id=?",[$id])->fetchColumn();
        if(!(int)$old)statement($db,"INSERT INTO $table (id,payload) VALUES (?,?)",[$id,$body])->closeCursor();
        $text=finding_text($db,$table,$id);
        if(!hash_equals($text,$body))throw new RuntimeException('immutable finding differs');
        return ['count'=>(int)statement($db,"SELECT COUNT(*) FROM $table")->fetchColumn(),'id'=>hash('sha256',$text),'inserted'=>!(int)$old];
    }
    $exists=statement($db,$pg?"SELECT COUNT(*) FROM pg_tables WHERE schemaname='public' AND tablename='scientific_findings'":"SELECT COUNT(*) FROM sys.tables WHERE object_id=OBJECT_ID('dbo.scientific_findings')")->fetchColumn();
    if(!$exists)return ['count'=>0,'items'=>[],'table'=>'not initialized'];
    $id=$r['id']??'';
    $after=$r['after']??'';
    foreach([$id,$after] as $hash)if($hash!==''&&!preg_match('/^[0-9a-f]{64}$/D',$hash))throw new RuntimeException('invalid finding hash');
    $list=$id!==''?statement($db,"SELECT id FROM $table WHERE id=?",[$id]):statement($db,'SELECT '.($pg?'':'TOP(25) ')."id FROM $table WHERE id>? ORDER BY id".($pg?' LIMIT 25':''),[$after]);
    $ids=$list->fetchAll(PDO::FETCH_COLUMN);$list->closeCursor();$items=[];
    foreach($ids as $key){$text=finding_text($db,$table,$key);if(!hash_equals($key,hash('sha256',$text)))throw new RuntimeException('finding checksum differs');$items[]=['id'=>$key,'finding'=>json_decode($text,false,16,JSON_THROW_ON_ERROR)];}
    return ['count'=>(int)statement($db,"SELECT COUNT(*) FROM $table")->fetchColumn(),'items'=>$items];
}
function finding_text(PDO $db,string $table,string $id):string {
    $body='';for($i=1;$i<=7000;$i+=1500){
        $q=statement($db,"SELECT CAST(SUBSTRING(payload,CAST(? AS int),1500) AS varchar(1500)) FROM $table WHERE id=?",[$i,$id]);
        $chunk=$q->fetchColumn();$q->closeCursor();if($chunk===false)throw new RuntimeException('missing finding');
        $body.=$chunk;if(strlen($chunk)<1500)break;
    }return $body;
}
