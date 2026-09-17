"""Small, dependency-free infrastructure. External data is never executed."""
from __future__ import annotations
import csv
import gzip
import hashlib
import html
import json
import math
import os
import re
import time
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from zoneinfo import ZoneInfo

VERSION = '1.0.0'

class SourceError(RuntimeError):
    pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

class Client:
    def __init__(self, hosts: set[str], interval: float = 1.2, max_requests: int = 400):
        self.hosts, self.interval, self.max_requests = hosts, interval, max_requests
        self.last = 0.0
        self.requests = 0
        self.opener = build_opener(NoRedirect())

    def json(self, url: str, body: Any = None, headers: dict | None = None) -> Any:
        p = urlsplit(url)
        if p.scheme != 'https' or p.hostname not in self.hosts or p.username or p.password or p.port not in (None,443):
            raise SourceError('Unapproved API origin')
        h = {'User-Agent':'Longitudinal-Observatory/1.0 (noncommercial research)', 'Accept':'application/json'}
        h.update(headers or {})
        data = None
        if body is not None:
            h['Content-Type'] = 'application/json'
            data = json.dumps(body, allow_nan=False).encode()
        for attempt in range(3):
            if self.requests >= self.max_requests:
                raise SourceError('Run request budget exhausted; observation is incomplete')
            time.sleep(max(0.0, self.interval - (time.monotonic()-self.last)))
            self.last = time.monotonic()
            self.requests += 1
            try:
                with self.opener.open(Request(url, data=data, headers=h), timeout=45) as r:
                    raw = r.read(30_000_001)
                if len(raw) > 30_000_000:
                    raise SourceError('API response exceeds 30 MB safety limit')
                return json.loads(raw, parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
            except HTTPError as e:
                status = e.code
                if status not in (429,500,502,503,504) or attempt == 2:
                    raise SourceError(f'HTTP {status} from {p.hostname}; body and query not logged') from None
                delay = retry_after(e.headers.get('Retry-After'), status, attempt)
                if delay > 180:
                    raise SourceError(f'HTTP {status}: server cooldown exceeds retry budget; no early retry') from None
                time.sleep(delay)
            except (URLError, TimeoutError, OSError):
                if attempt == 2:
                    raise SourceError(f'Network failure: {p.hostname}') from None
                time.sleep(2**(attempt+1))
            except (ValueError, UnicodeError):
                raise SourceError(f'Invalid JSON: {p.hostname}') from None
        raise SourceError('Request not completed')


def retry_after(value, status, attempt):
    fallback = 60.0 if status == 429 else 2.0**(attempt+1)
    if not value:
        return fallback
    if value.strip().isdigit():
        return float(value.strip())
    try:
        dt = parsedate_to_datetime(value)
        return max(0,dt.timestamp()-time.time()) if dt.tzinfo else fallback
    except (ValueError,TypeError,OverflowError):
        return fallback


def digest(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',',':')).encode()).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def local_day(ts: str) -> str:
    return datetime.fromisoformat(ts).astimezone(ZoneInfo('Europe/Berlin')).date().isoformat()


def number(value, nonnegative=True):
    if value is None or isinstance(value,bool):
        return None
    try:
        n = float(value)
        return n if math.isfinite(n) and (not nonnegative or n>=0) else None
    except (TypeError,ValueError,OverflowError):
        return None


def write_json(path: Path, obj: Any):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)+'\n'
    temp = path.with_suffix(path.suffix+'.tmp')
    temp.write_text(text, encoding='utf-8')
    temp.replace(path)


def write_gzip(path: Path, obj: Any):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(',',':')).encode()
    if path.exists():
        if gzip.decompress(path.read_bytes()) != raw:
            raise ValueError('Refusing to overwrite an immutable observation')
        return
    path.write_bytes(gzip.compress(raw, mtime=0))


def csv_value(value):
    if isinstance(value,(list,dict)):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True)
    if isinstance(value,str) and value.lstrip().startswith(('=','+','-','@','\t','\r')):
        return "'"+value
    return value


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or sorted({k for row in rows for k in row})
    with path.open('w',encoding='utf-8',newline='') as f:
        w = csv.DictWriter(f,fields,extrasaction='ignore')
        w.writeheader()
        for row in rows:
            w.writerow({k:csv_value(v) for k,v in row.items()})


def observation(config):
    ts=now()
    # Hash config AND measurement code. Changes cannot silently join an old series.
    code={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ('tracker.py','common.py')}
    protocol=digest({'config':config,'code':code})[:20]
    return {'schema_version':1,'protocol_id':protocol,'observed_at':ts,'day':local_day(ts),
            'run_id':os.getenv('GITHUB_RUN_ID','local')+'-'+os.getenv('GITHUB_RUN_ATTEMPT','1'),
            'commit':os.getenv('GITHUB_SHA','local'),'synthetic':False,'status':'complete',
            'sources':[],'records':[], 'metrics':{}}


def save_observation(root: Path, obs: dict, config: dict):
    run = re.sub('[^A-Za-z0-9_-]','_',obs['run_id'])
    stamp=re.sub('[^0-9]','',obs['observed_at'])
    write_json(root/'protocols'/f"{obs['protocol_id']}.json",config)
    write_gzip(root/'observations'/obs['day']/f'{stamp}-{run}.json.gz',obs)


def histories(root: Path):
    result=[]
    for path in sorted((root/'observations').glob('*/*.json.gz')):
        if path.is_symlink():
            raise ValueError('Symlinked state is not accepted')
        obj=json.loads(gzip.decompress(path.read_bytes()))
        if obj.get('schema_version')!=1 or obj.get('synthetic') is not False:
            raise ValueError('Incompatible or synthetic state in live history')
        result.append(obj)
    return result


def daily_best(history):
    # A later failed retry must not replace a successful observation on that day.
    selected={}
    for obs in history:
        key=(obs['day'],obs['protocol_id'])
        rank=(obs['status']=='complete',obs['observed_at'])
        if key not in selected or rank>(selected[key]['status']=='complete',selected[key]['observed_at']):
            selected[key]=obs
    return sorted(selected.values(),key=lambda o:(o['day'],o['protocol_id']))


def comparison(daily, current, days=7):
    target=(date.fromisoformat(current['day'])-timedelta(days=days)).isoformat()
    previous=next((o for o in daily if o['day']==target and o['protocol_id']==current['protocol_id'] and o['status']=='complete'),None)
    if current['status']!='complete' or previous is None:
        return {'status':'insufficient_comparable_history','days':days,'changes':{}}
    changes={}
    for key,value in current['metrics'].items():
        a,b=number(value,False),number(previous['metrics'].get(key),False)
        if a is not None and b is not None:
            changes[key]={'previous':b,'current':a,'absolute_change':a-b}
    return {'status':'comparable_endpoints_not_causal','days':days,'changes':changes}


def report(root, obs, title, explanation):
    history=histories(root)
    daily=daily_best(history)
    best=next(o for o in daily if o['day']==obs['day'] and o['protocol_id']==obs['protocol_id'])
    latest={k:obs[k] for k in ('day','observed_at','run_id','protocol_id','status','synthetic','sources','metrics')}
    latest['daily_selected_run_id']=best['run_id']
    latest['weekly']=comparison(daily,best)
    latest['limitations']=explanation
    dest=root/'reports'
    write_json(dest/'latest.json',latest)
    rows=[{'day':o['day'],'protocol_id':o['protocol_id'],'status':o['status'],'observed_at':o['observed_at'],**o['metrics']} for o in daily]
    write_csv(dest/'daily.csv',rows)
    write_csv(dest/'source_coverage.csv',[{'day':o['day'],'run_id':o['run_id'],'protocol_id':o['protocol_id'],**s} for o in history for s in o['sources']])
    text=f'# {title}\n\nStand: {obs["day"]} · Status: **{obs["status"]}** · Messreihe `{obs["protocol_id"]}`\n\n'
    text+='\n'.join(f'- {k}: {v if v is not None else "nicht verfügbar"}' for k,v in obs['metrics'].items())+'\n\n'
    text+='## Einordnung\n\n'+explanation+'\n\n'
    text+='## Wochenvergleich\n\n'+('Noch keine vollständigen, vergleichbaren Messpunkte im Abstand von sieben Tagen.' if not latest['weekly']['changes'] else '\n'.join(f'- {k}: {v["previous"]} → {v["current"]}' for k,v in latest['weekly']['changes'].items()))+'\n\n'
    text+='[Tageszeitreihe](daily.csv) · [Quellenstatus](source_coverage.csv) · [Maschinenlesbarer Bericht](latest.json)\n'
    (dest/'SUMMARY.md').write_text(text,encoding='utf-8')
    (root/'README.md').write_text(text.replace('(daily.csv)','(reports/daily.csv)').replace('(source_coverage.csv)','(reports/source_coverage.csv)').replace('(latest.json)','(reports/latest.json)'),encoding='utf-8')
    # Self-contained, escaped HTML; no remote scripts, tracking or executable source content.
    (dest/'dashboard.html').write_text('<!doctype html><meta charset="utf-8"><title>'+html.escape(title)+'</title><style>body{font:16px system-ui;max-width:1100px;margin:3rem auto;padding:1rem}pre{white-space:pre-wrap}table{border-collapse:collapse}td,th{padding:.5rem;border-bottom:1px solid #bbb}</style><h1>'+html.escape(title)+'</h1><pre>'+html.escape(text)+'</pre><h2>Tageswerte</h2><table><tr>'+''.join('<th>'+html.escape(k)+'</th>' for k in (list(rows[-1]) if rows else []))+'</tr>'+''.join('<tr>'+''.join('<td>'+html.escape(str(r.get(k,'')))+'</td>' for k in rows[-1])+'</tr>' for r in rows[-90:])+'</table>',encoding='utf-8')
    print(json.dumps(latest,ensure_ascii=True),flush=True)
    return latest
