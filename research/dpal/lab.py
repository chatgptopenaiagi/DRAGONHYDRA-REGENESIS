import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
if __name__=='__main__':
    if len(sys.argv)!=2:sys.exit('specify an action')
    if sys.argv[1]=='issue':
        from issuance import stage
        stage()
    else:
        from scoring import main
        main(sys.argv[1])
