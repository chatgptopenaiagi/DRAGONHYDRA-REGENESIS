<?php
declare(strict_types=1);
function schema_def(): array {
 return [
 'fixtures'=>['league'=>'s','home_team'=>'s','away_team'=>'s','kickoff_utc'=>'t','cutoff_utc'=>'t','acquired_utc'=>'t','parent_hash'=>'h'],
 'model_runs'=>['model'=>'s','config_hash'=>'h','dataset_hash'=>'h','implementation_hash'=>'h','seed_text'=>'s','draws'=>'i','cutoff_utc'=>'t','acquired_utc'=>'t'],
 'sealed_forecasts'=>['fixture_id'=>'s','run_id'=>'s','model'=>'s','home_p'=>'f','draw_p'=>'f','away_p'=>'f','entropy_bits'=>'f','decision'=>'s','receipt_hash'=>'h','config_hash'=>'h','cutoff_utc'=>'t','acquired_utc'=>'t'],
 'scoreline_grids'=>['forecast_id'=>'s','home_goals'=>'i','away_goals'=>'i','probability'=>'f','supplement_hash'=>'h','cutoff_utc'=>'t','acquired_utc'=>'t'],
 'verification_receipts'=>['fixture_id'=>'s','engine'=>'s','checked_utc'=>'t','receipt_hash'=>'h','config_hash'=>'h','detail'=>'j','cutoff_utc'=>'t','acquired_utc'=>'t'],
 'contradiction_log'=>['fixture_id'=>'s','observed_utc'=>'t','reason'=>'j','receipt_hash'=>'h','cutoff_utc'=>'t','acquired_utc'=>'t'],
 'cognitive_instrument_results'=>['fixture_id'=>'s','instrument'=>'s','model'=>'s','status'=>'s','detail'=>'j','receipt_hash'=>'h','cutoff_utc'=>'t','acquired_utc'=>'t'],
 'historical_matches'=>['league'=>'s','home_team'=>'s','away_team'=>'s','home_goals'=>'i','away_goals'=>'i','source_hash'=>'h','acquired_utc'=>'t','cutoff_utc'=>'t','clock_kind'=>'s'],
 'cohort_metrics'=>['league'=>'s','model'=>'s','population'=>'s','sample_n'=>'i','detail'=>'j','receipt_hash'=>'h'],
 'odds_snapshots'=>['fixture_id'=>'s','source_id'=>'s','outcome'=>'s','decimal_odds'=>'f','acquired_utc'=>'t','cutoff_utc'=>'t'],
 'publication_chunks'=>['publication'=>'h','ordinal'=>'i','chunk_data'=>'j'],
 'publications'=>['head_hash'=>'h','payload_hash'=>'h','total_chunks'=>'i','as_of_utc'=>'t']
 ];
}
function types(string $e):array{return ['s'=>'varchar(300)','h'=>'char(64)','i'=>'int','f'=>$e==='pg'?'double precision':'float(53)','t'=>$e==='pg'?'timestamptz':'datetimeoffset(6)','j'=>$e==='pg'?'text':'varchar(max)'];}
function ensure_schema(PDO $db,string $e):void {
 $types=types($e);foreach(schema_def() as $name=>$cols){$GLOBALS['stage']="schema/$name";$terms=['id varchar(300) PRIMARY KEY','row_hash char(64) NOT NULL'];foreach($cols as $k=>$t)$terms[]="$k {$types[$t]} NOT NULL";
 $ddl='CREATE TABLE '.($e==='pg'?'IF NOT EXISTS ':'').$name.' ('.implode(',',$terms).')';
 if($e==='ms')$ddl="IF OBJECT_ID(N'dbo.$name',N'U') IS NULL ".$ddl;statement($db,$ddl)->closeCursor();}
 if($e==='ms'){
   statement($db,"IF DATABASE_PRINCIPAL_ID('dhr_odds_reader') IS NULL CREATE USER dhr_odds_reader WITHOUT LOGIN")->closeCursor();
   foreach(['publication_chunks','publications','verification_receipts'] as $table)statement($db,"GRANT SELECT ON dbo.$table TO dhr_odds_reader")->closeCursor();
 }
}
function ingest(PDO $db,string $e,string $name,array $rows):int{
 $def=schema_def();if(!isset($def[$name]))throw new RuntimeException('unregistered table');$cols=['id'=>'s','row_hash'=>'h']+$def[$name];$names=implode(',',array_keys($cols));$t=types($e);
 foreach(array_chunk($rows,500) as $batch){$GLOBALS['stage']="insert/$name";$json=json_encode($batch,JSON_THROW_ON_ERROR|JSON_PRESERVE_ZERO_FRACTION);
 $spec=[];foreach($cols as $col=>$type)$spec[]="$col {$t[$type]}";
 $src=$e==='pg'?'jsonb_to_recordset(CAST(? AS jsonb)) AS s('.implode(',',$spec).')':'OPENJSON(CAST(? AS nvarchar(max))) WITH ('.implode(',',$spec).') s';
 $select=implode(',',array_map(fn($k)=>"s.$k",array_keys($cols)));
 statement($db,"INSERT INTO $name ($names) SELECT $select FROM $src WHERE NOT EXISTS (SELECT 1 FROM $name d WHERE d.id=s.id)",[$json])->closeCursor();
 $GLOBALS['stage']="verify/$name";
 // Compare every typed column after conversion, including every probability and acquisition clock.
 $eq=implode(' AND ',array_map(fn($k)=>"d.$k=s.$k",array_keys($cols)));
 $n=statement($db,"SELECT COUNT(*) FROM $src JOIN $name d ON $eq",[$json])->fetchColumn();
 if((int)$n!==count($batch))throw new RuntimeException('immutable row mismatch');
 }return count($rows);
}

function ensure_reader(PDO $db):void {
 $defs=[
 'dhr_read_publication'=>["@publication char(64)","SELECT total_chunks,head_hash FROM dbo.publications WHERE id=@publication"],
 'dhr_read_chunks'=>["@publication char(64)","SELECT ordinal,CAST(chunk_data AS varchar(2500)) FROM dbo.publication_chunks WHERE publication=@publication ORDER BY ordinal"],
 'dhr_read_audit'=>["@receipt char(64)","SELECT TOP(1) id FROM dbo.verification_receipts WHERE receipt_hash=@receipt AND engine='MCP/fixture' ORDER BY checked_utc DESC,id DESC"],
 'dhr_read_fragment'=>["@pos int,@id varchar(300)","SELECT CAST(SUBSTRING(detail,@pos,2000) AS varchar(2000)) FROM dbo.verification_receipts WHERE id=@id"],
 'dhr_read_identity'=>["","SELECT USER_NAME()"]];
 foreach($defs as $name=>[$params,$body]){
   if(!statement($db,"SELECT COUNT(*) FROM sys.procedures WHERE name=?",[$name])->fetchColumn()){
      statement($db,"CREATE PROCEDURE dbo.$name $params WITH EXECUTE AS 'dhr_odds_reader' AS BEGIN SET NOCOUNT ON; $body; END")->closeCursor();
   }
 }
}
