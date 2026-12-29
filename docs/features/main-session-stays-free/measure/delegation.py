
import json,glob,os,time
from datetime import datetime
ts=lambda s: datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
cut=time.time()-45*86400
root=os.path.expanduser('~/.claude/projects')
T=dict(turns=0,long=0,long_ag=0,busy=0,busy_long=0); tools_main=0; byname={}; mid=0; perproj={}; types={}
subcalls=0; subfiles=0
for f in glob.glob(root+'/*/*.jsonl'):
    if os.path.getmtime(f)<cut: continue
    cur=last=None;n=ag=0;p=os.path.basename(os.path.dirname(f)).split('repos-')[-1]
    def close():
        global tools_main
        if cur and last and cur>cut:
            d=last-cur
            if d>6*3600: return
            T['turns']+=1;T['busy']+=d;tools_main+=n
            q=perproj.setdefault(p,[0,0,0]);q[0]+=1;q[1]+=d
            if d>600: T['long']+=1;T['busy_long']+=d;T['long_ag']+=(ag>0);q[2]+=1
    for l in open(f,errors='replace'):
        try:o=json.loads(l)
        except Exception: continue
        if o.get('type')=='queue-operation': byname['queue:'+str(o.get('operation'))]=byname.get('queue:'+str(o.get('operation')),0)+1
        if o.get('isSidechain') or not o.get('timestamp'): continue
        t=ts(o['timestamp']); c=(o.get('message') or {}).get('content'); k=o.get('type')
        if k=='user' and not o.get('isMeta') and (isinstance(c,str) or (isinstance(c,list) and not any(isinstance(x,dict) and x.get('type')=='tool_result' for x in c))):
            close(); cur=t;last=None;n=ag=0
        elif k=='assistant':
            last=t
            for x in (c if isinstance(c,list) else []):
                if isinstance(x,dict) and x.get('type')=='tool_use':
                    n+=1
                    src=json.dumps(x.get('input') or {})
                    if x.get('name') in('Agent','Task') or 'tools.Agent(' in src: ag+=1
    close()
for f in glob.glob(root+'/*/*/subagents/**/*.jsonl',recursive=True):
    if os.path.getmtime(f)<cut: continue
    subfiles+=1
    for l in open(f,errors='replace'): subcalls+=l.count('"type":"tool_use"')
print(T,'main tool calls',tools_main,'subagent files',subfiles,'subagent tool calls',subcalls)
print('queue ops',byname)
for p,q in sorted(perproj.items(),key=lambda x:-x[1][1])[:12]: print(p,'turns',q[0],'hours',round(q[1]/3600,1),'over10min',q[2])
