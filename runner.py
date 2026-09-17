"""Record an explicit error observation on unexpected collector exceptions."""
import json
import os
import sys
from pathlib import Path
import tracker
from common import observation, save_observation, report

def main():
    cfg=json.loads(Path('config.json').read_text())
    root=Path(os.getenv('DATA_DIR','.data'))
    try:
        return tracker.collect(root,cfg)
    except Exception as exc:
        obs=observation(cfg)
        obs['status']='error'
        # Exception messages can contain credentials or source text; log only its type.
        obs['sources']=[{'source':'collector_runtime','status':'error','error':type(exc).__name__}]
        save_observation(root,obs,cfg)
        report(root,obs,'Abruf fehlgeschlagen', 'Unerwarteter Fehler: '+type(exc).__name__+'. Fehlender Abruf ist kein Nullwert; alte Beobachtungen bleiben erhalten.')
        return 1

if __name__=='__main__':sys.exit(main())
