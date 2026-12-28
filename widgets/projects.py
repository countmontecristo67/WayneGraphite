"""Private project inventory. No stored repository list, no fetch or push."""
import os, json, re, subprocess
from pathlib import Path
from urllib.parse import urlparse
HOME = Path.home()
SKIP = {'node_modules','venv','build','target','vendor','dist','__pycache__','cache','Steam','go','Graphite-Handoff'}
def read(cmd,timeout=3):
    return subprocess.check_output(cmd, stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
        env={**os.environ,'GH_PROMPT_DISABLED':'1','GIT_OPTIONAL_LOCKS':'0','GIT_TERMINAL_PROMPT':'0'},
        timeout=timeout,text=True,errors='replace').strip()
def github():
    data=json.loads(read(['gh','repo','list','--limit','200','--json',
        'nameWithOwner,isPrivate,defaultBranchRef,url,isArchived,updatedAt'],12))
    return {r['nameWithOwner'].lower():r for r in data if urlparse(r['url']).netloc=='github.com'}
def local(roots):
    seen=set()
    for root in roots:
        if not root.is_dir(): continue
        for path,dirs,files in os.walk(root):
            p=Path(path)
            is_repo='.git' in dirs or '.git' in files
            dirs[:]=[d for d in dirs if not d.startswith('.') and d not in SKIP]
            if len(p.parts)-len(root.parts)>=5 or is_repo:dirs.clear()
            if not is_repo or p.resolve() in seen:continue
            seen.add(p.resolve())
            def git(*args):
                try:return read(['git','-C',str(p),'-c','core.fsmonitor=false',*args])
                except (OSError,subprocess.SubprocessError):return ''
            origin=git('config','--get','remote.origin.url')
            m=re.search(r'github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$',origin,re.I)
            key=m.group(1).lower() if m else ''
            state=git('status','--porcelain','--untracked-files=normal','--ignore-submodules=all')
            yield dict(name=p.name,path=p,branch=git('branch','--show-current') or git('rev-parse','--short','HEAD') or '—',
                title=git('log','-1','--format=%s')[:120] or 'Без коммитов',count=len(state.splitlines()),key=key,
                time=git('log','-1','--format=%cI'))
def collect(remote,roots):
    found=[]
    for p in local(roots):
        p.update(remote.pop(p['key'],{}))
        found.append(p)
    found.sort(key=lambda i:i['time'],reverse=True)
    for r in sorted(remote.values(),key=lambda i:i['updatedAt'],reverse=True):
        found.append(dict(r,name=r['nameWithOwner'],branch=(r.get('defaultBranchRef') or {}).get('name','—'),
                          title='Архив' if r['isArchived'] else 'GitHub  ·  '+r['updatedAt'][:10]))
    return found
def roots():
    # Include top-level repositories and common project trees only.
    paths=[HOME/d for d in ('Desktop','projects','Projects','Documents/Разработка','src','dev','Code')]
    paths += [p for p in HOME.iterdir() if not p.name.startswith('.') and (p/'.git').exists()]
    return paths
