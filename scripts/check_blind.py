"""After-the-fact checks on the blind Claude test: did reports shared within a batch help it?

Usage: uv run scripts/check_blind.py   (from the project folder, after blind_claude.py score)
"""
import json,numpy as np
d='data/interim/'
key=json.load(open(d+'blind_key.json')); b=json.load(open(d+'blind_dev.json')); old=json.load(open(d+'learned_dev.json'))['result']; cases=json.load(open(d+'baseline_dev.json'))
w={c['query']:i for i,c in enumerate(cases)}
for arm in 'FG':
    ks=[(n,k) for n,k in key.items() if k['arm']==arm]; same=set(); cross=set()
    for n,k in ks:
        for m,o in ks:
            if n!=m and k['batch']==o['batch']:
                if cases[w[k['query']]]['group']==cases[w[o['query']]]['group']: same.add(w[k['query']])
                if o['query'] in k['shown'] or k['query'] in o['shown']: cross.add(w[k['query']])
    al={w[k['query']] for _,k in ks}
    for name,s in (('all judged',al),('same cause in batch',same),('report reused as candidate',cross),('neither',al-same-cross)):
        s=sorted(s); 
        if s: print(arm,name,len(s),'claude %.2f control %.2f search %.2f'%tuple(np.mean(np.array(v)[s]) for v in (b['result'][arm],old['control, learned'],old['search'])))
    s=sorted(al-same-cross); g=np.array([cases[i]['group'] for i in s]); dd=np.array(b['result'][arm])[s]-np.array(old['control, learned'])[s]
    u=np.unique(g); G=np.array([dd[g==x].sum() for x in u]); N=np.array([(g==x).sum() for x in u]); p=np.random.default_rng(0).integers(0,len(u),(5000,len(u)))
    print('  clean diff %.3f'%dd.mean(),np.percentile(G[p].sum(1)/N[p].sum(1),[2.5,97.5]).round(3),'causes',len(u))
ans=b['answers']; F=[(n,k) for n,k in key.items() if k['arm']=='F']
hit=lambda n,k,f:k['shown'][int(ans[n][f][1:])-1] in cases[w[k['query']]]['answers']
print('F top two contain match',sum(hit(n,k,'pick') or hit(n,k,'runner_up') for n,k in F),'of',len(F))
for t in (True,False):
    s=[hit(n,k,'pick') for n,k in F if ans[n]['answerable'] is t]; print('answerable',t,len(s),np.mean(s))
for n,k in F:
    if not hit(n,k,'pick') and hit(n,k,'runner_up'): print('  Q:',ans[n]['sure'],ans[n]['answerable'],ans[n]['question'][:200])
