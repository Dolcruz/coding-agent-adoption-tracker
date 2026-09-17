"""Observe versioned agent-instruction artifacts in a frozen, curated repository panel."""
from __future__ import annotations
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path, PurePosixPath
from urllib.parse import quote
from common import Client, SourceError, digest, observation, report, save_observation, write_csv, histories, daily_best

EXCLUDED={'vendor','vendors','node_modules','third_party','third-party','fixtures','__fixtures__','test','tests','testing','examples','example','templates','template','.git','dist','build'}
LIMITATIONS=('Feste, bewusst ausgewählte Gruppe bekannter Nicht-KI-Projekte; keine Zufallsstichprobe und keine Schätzung für ganz GitHub. '
'Gezählt werden versionierte Konfigurations- und Anweisungsdateien, nicht tatsächliche Agentenaufrufe, Nutzer oder Produktivität. '
'Fehlende, nicht erreichbare oder abgeschnittene Repository-Bäume bleiben unbekannt, nicht negativ. '
'Testdaten, Beispiele, Templates und vendorte Verzeichnisse sind ausgeschlossen. '
'Datei-SHAs zeigen Änderungen zwischen Beobachtungen; first_seen ist nicht das historische Einführungsdatum. '
'Nur Metadaten und Pfade/SHA-Werte werden gelesen; fremder Code und Agentenanweisungen werden nie ausgeführt. '
'Die Hauptquote ist nur bei vollständig beobachtetem Panel verfügbar. Neue Panel- oder Regelversionen bilden neue Messreihen.')


def marker(path):
    parts=PurePosixPath(path).parts
    if not parts or any(p.lower() in EXCLUDED for p in parts[:-1]):
        return None
    name=parts[-1]
    if name in ('AGENTS.md','CLAUDE.md','GEMINI.md'):
        return name[:-3].lower()
    root_rules={'.cursorrules':'cursor','.windsurfrules':'windsurf','.clinerules':'cline','.aider.conf.yml':'aider'}
    if len(parts)==1 and name in root_rules:
        return root_rules[name]
    if path=='.github/copilot-instructions.md' or (path.startswith('.github/instructions/') and path.endswith('.instructions.md')):
        return 'copilot'
    if path.startswith('.cursor/rules/') and path.endswith(('.md','.mdc')):
        return 'cursor'
    if path.startswith('.claude/') and (name=='settings.json' or path.startswith(('.claude/commands/','.claude/agents/')) and name.endswith('.md')):
        return 'claude'
    if path in ('.codex/config.toml','.gemini/settings.json'):
        return 'codex' if '.codex' in path else 'gemini'
    return None


def analyze_tree(tree):
    if not isinstance(tree,dict) or not isinstance(tree.get('tree'),list) or not isinstance(tree.get('truncated'),bool):
        raise SourceError('Git tree schema is incomplete')
    if tree['truncated']:
        raise SourceError('GitHub truncated the recursive tree; absence cannot be inferred')
    if not isinstance(tree.get('sha'),str):
        raise SourceError('Missing immutable tree SHA')
    hits=[]; excluded=0
    for item in tree['tree']:
        if not isinstance(item,dict) or not isinstance(item.get('path'),str):
            raise SourceError('Malformed tree entry')
        if item.get('type')!='blob':
            continue
        family=marker(item['path'])
        if family:
            if not isinstance(item.get('sha'),str):
                raise SourceError('Marker blob SHA missing')
            hits.append({'path':item['path'],'sha':item['sha'],'family':family,'mode':item.get('mode'),
                         'bytes':item.get('size'),'symlink':item.get('mode')=='120000'})
    hits.sort(key=lambda h:h['path'])
    return hits


def inspect_repo(client,entry,headers):
    name=entry['repo']
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',name):
        raise SourceError('Unsafe repository name in panel')
    meta=client.json(f'https://api.github.com/repos/{name}',headers=headers)
    if meta.get('private') is not False:
        raise SourceError('Only public study repositories are eligible')
    if not isinstance(meta.get('id'),int) or not isinstance(meta.get('default_branch'),str):
        raise SourceError('Repository metadata incomplete')
    tree=client.json(f"https://api.github.com/repos/{name}/git/trees/{quote(meta['default_branch'],safe='')}?recursive=1",headers=headers)
    hits=analyze_tree(tree)
    return {'repo':name,'category':entry['category'],'repository_id':meta['id'],'status':'complete',
            'default_branch':meta['default_branch'],'tree_sha':tree['sha'],'tree_entries':len(tree['tree']),
            'archived':meta.get('archived'),'fork':meta.get('fork'),'language':meta.get('language'),
            'stars':meta.get('stargazers_count'),'created_at':meta.get('created_at'),
            'markers':hits,'marker_fingerprint':digest(hits),'has_marker':bool(hits),
            'families':sorted({h['family'] for h in hits})}


def collect(root,cfg,client=None):
    panel=cfg['panel']
    if len({e['repo'].lower() for e in panel})!=len(panel) or not panel:
        raise ValueError('Panel must be nonempty without duplicates')
    client=client or Client({'api.github.com'},interval=1.1,max_requests=200)
    token=os.getenv('GH_READ_TOKEN')
    headers={'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'}
    if token:
        headers['Authorization']='Bearer '+token
    obs=observation(cfg)
    previous=[o for o in daily_best(histories(root)) if o['protocol_id']==obs['protocol_id'] and o['day']<obs['day']]
    prior={r['repo']:r for r in previous[-1]['records']} if previous else {}
    for entry in panel:
        try:
            r=inspect_repo(client,entry,headers)
            old=prior.get(entry['repo'])
            if old and old['status']=='complete' and old['repository_id']!=r['repository_id']:
                raise SourceError('Repository ID changed at fixed panel name; review selection')
            r['marker_change_since_previous_observation']=old['marker_fingerprint']!=r['marker_fingerprint'] if old and old['status']=='complete' else None
        except SourceError as exc:
            r={'repo':entry['repo'],'category':entry['category'],'status':'error','has_marker':None,'error':str(exc)}
            obs['status']='partial'
        obs['records'].append(r)
        obs['sources'].append({'source':entry['repo'],'status':r['status'],'count':len(r.get('markers',[])) if r['status']=='complete' else None,'error':r.get('error')})
        print(json.dumps({'repo':entry['repo'],'status':r['status'],'marker_files':len(r.get('markers',[])) if r['status']=='complete' else None}),flush=True)
    ok=[r for r in obs['records'] if r['status']=='complete']
    count=sum(r['has_marker'] for r in ok)
    obs['metrics']={'panel_repositories':len(panel),'observed_repositories':len(ok),'repositories_with_markers_observed':count,
                    'marker_prevalence_percent':round(100*count/len(panel),4) if len(ok)==len(panel) else None,
                    'marker_files_observed':sum(len(r['markers']) for r in ok)}
    obs['by_category']=[]
    for category in sorted({e['category'] for e in panel}):
        rows=[r for r in obs['records'] if r['category']==category]
        complete=all(r['status']=='complete' for r in rows)
        c=sum(bool(r['has_marker']) for r in rows)
        obs['by_category'].append({'category':category,'panel_n':len(rows),'observed_n':sum(r['status']=='complete' for r in rows),
                                   'with_marker_observed':c,'prevalence_percent':100*c/len(rows) if complete else None})
    save_observation(root,obs,cfg)
    write_csv(root/'reports'/'repositories_latest.csv',obs['records'])
    write_csv(root/'reports'/'categories_latest.csv',obs['by_category'])
    write_csv(root/'reports'/'marker_evidence.csv',[{'repo':r['repo'],'tree_sha':r['tree_sha'],**m} for r in ok for m in r['markers']])
    history=daily_best(histories(root))
    changes=[]
    for o in history:
        for r in o['records']:
            changes.append({'day':o['day'],'protocol_id':o['protocol_id'],'repo':r['repo'],'status':r['status'],
                            'has_marker':r['has_marker'],'fingerprint':r.get('marker_fingerprint'),
                            'changed':r.get('marker_change_since_previous_observation')})
    write_csv(root/'reports'/'repository_history.csv',changes)
    report(root,obs,'Coding-Agenten in Softwareprojekten',LIMITATIONS)
    return 0 if obs['status']=='complete' else 2

if __name__=='__main__':
    sys.exit(collect(Path(os.getenv('DATA_DIR','.data')),json.loads(Path('config.json').read_text())))
