"""Fixed read procedure for a single document in a verified historical edition."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from sqlstore import Ms,closing
def install():
    with closing(Ms()) as db:
        db.run("IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID('dbo.gfh_views') AND name='gfh_by_key') CREATE INDEX gfh_by_key ON dbo.gfh_views(id)")
        db.run("IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID('dbo.gfh_members') AND name='gfh_by_content') CREATE INDEX gfh_by_content ON dbo.gfh_members(edition,kind,rid)")
        if not db.run("SELECT OBJECT_ID('dbo.gfh_read_document','P')")[0][0]:
            db.run("""CREATE PROCEDURE dbo.gfh_read_document @edition char(64),@key varchar(200)
            WITH EXECUTE AS 'dhr_odds_reader' AS BEGIN SET NOCOUNT ON;
            DECLARE @s nvarchar(max), @rid char(64);
            SELECT @s=v.doc,@rid=v.rid FROM dbo.gfh_views v
            JOIN dbo.gfh_members m ON m.rid=v.rid AND m.edition=@edition AND m.kind='views'
            JOIN dbo.gfh_ready r ON r.edition=m.edition WHERE v.id=@key;
            IF @s IS NULL RETURN;
            WITH i AS (SELECT 0 AS n UNION ALL SELECT n+1 FROM i WHERE (n+1)*3000<LEN(@s))
            SELECT n,@rid,CAST(SUBSTRING(@s,1+3000*n,3000) AS varchar(3000)) FROM i ORDER BY n OPTION(MAXRECURSION 3000);END""")
if __name__=="__main__":install()
