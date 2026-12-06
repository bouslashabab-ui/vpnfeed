import urllib.request,base64,json,re,socket,time,random,sys,collections,urllib.parse,ipaddress,bisect,os
from concurrent.futures import ThreadPoolExecutor
SRC=['mahdibland/V2RayAggregator/master/sub/sub_merge.txt','barry-far/V2ray-Config/main/All_Configs_Sub.txt','MatinGhanbari/v2ray-configs/main/subscriptions/v2ray/all_sub.txt','Danialsamadi/v2go/main/AllConfigsSub.txt','Pawdroid/Free-servers/main/sub','NiREvil/vless/main/sub/SSTime','ermaozi/get_subscribe/main/subscribe/v2ray.txt']
# wider pool used only to hunt for Egyptian-IP servers
WIDE=['mahdibland/V2RayAggregator/master/Eternity.txt','igareck/vpn-configs-for-russia/main/BLACK_VLESS_RUS.txt','igareck/vpn-configs-for-russia/main/BLACK_SS%2BAll_RUS.txt','0xRadikal/Free-v2ray-Configs/main/all/configs.txt','Hidashimora/free-vpn-anti-rkn/main/configs/1.14.txt','Hidashimora/free-vpn-anti-rkn/main/configs/1.24.txt','Hidashimora/free-vpn-anti-rkn/main/configs/1.21.txt','Hidashimora/free-vpn-anti-rkn/main/configs/1.19.txt']
CAP=12
EGCACHE=os.path.expanduser('~/vpnbot/egranges.json')
def b64(s):
    s=s.strip(); s+='='*(-len(s)%4)
    try: return base64.b64decode(s.replace('-','+').replace('_','/')).decode('utf8','ignore')
    except Exception: return ''
def fetch(p):
    try:
        t=urllib.request.urlopen(urllib.request.Request('https://raw.githubusercontent.com/'+p,headers={'User-Agent':'Mozilla/5.0'}),timeout=40).read().decode('utf8','ignore')
    except Exception as e:
        print('src fail',p,type(e).__name__); return []
    if '://' not in t[:2000]: t=b64(t)
    return [l.strip() for l in t.split('\n')]
def hp(u):
    try:
        if u.startswith('vmess://'):
            j=json.loads(b64(u[8:])); return str(j['add']),int(j['port'])
        if u.startswith('ss://'):
            r=u[5:].split('#')[0].split('?')[0]
            if '@' not in r: r=b64(r)
            h=r.rsplit('@',1)[1]; host,port=h.rsplit(':',1); return host.strip('[]'),int(port.strip('/'))
        if u.startswith('vless://'):
            p=urllib.parse.urlsplit(u); return p.hostname,int(p.port)
    except Exception: return None
def tcp(c):
    u,(h,p)=c
    try:
        ip=socket.gethostbyname(h); t=time.time()
        s=socket.create_connection((ip,p),timeout=4); s.close(); return (u,h,p,ip,time.time()-t)
    except Exception: return None
L=[]
for s in SRC: L+=fetch(s)
cand={}
for u in L:
    if u.startswith(('ss://','vless://','vmess://')) and len(u)<1500:
        k=hp(u)
        if k and k[0] and k not in cand: cand[k]=u
print('candidates',len(cand))
items=[(u,k) for k,u in cand.items()]; random.shuffle(items); items=items[:7000]
with ThreadPoolExecutor(300) as ex: alive=[r for r in ex.map(tcp,items) if r]
print('alive',len(alive))
ips=sorted({a[3] for a in alive}); geo={}
for i in range(0,len(ips),100):
    ch=ips[i:i+100]
    for _ in range(3):
        try:
            r=urllib.request.urlopen(urllib.request.Request('http://ip-api.com/batch?fields=query,countryCode',data=json.dumps(ch).encode(),headers={'Content-Type':'application/json'}),timeout=30).read()
            for x in json.loads(r): geo[x['query']]=x.get('countryCode')
            break
        except Exception as e: time.sleep(10)
    time.sleep(4.5)
by=collections.defaultdict(list)
for u,h,p,ip,rt in sorted(alive,key=lambda a:a[4]):
    c=geo.get(ip)
    if c and len(by[c])<CAP: by[c].append(u)

def eg_pass(by):
    """Egypt pass: Egyptian IP space is almost never in the usual lists, so hunt the
    wider pool for any host inside Egypt's allocated ranges and keep what answers."""
    try:
        ranges=None
        try:
            j=json.load(open(EGCACHE))
            if time.time()-j.get('ts',0) < 7*86400: ranges=j['r']
        except Exception: pass
        if not ranges:
            r=[]
            for u in ('https://ftp.afrinic.net/pub/stats/afrinic/delegated-afrinic-extended-latest','https://ftp.ripe.net/pub/stats/ripencc/delegated-ripencc-extended-latest'):
                try: d=urllib.request.urlopen(u,timeout=120).read().decode('utf8','ignore')
                except Exception as e: print('eg ranges fail',type(e).__name__); continue
                for line in d.split('\n'):
                    f=line.strip().split('|')
                    if len(f)>=7 and f[1]=='EG' and f[2]=='ipv4':
                        n=int(f[4]); a=int(ipaddress.IPv4Address(f[3])); r.append((a,a+n-1))
            if r:
                ranges=r
                try: json.dump({'ts':int(time.time()),'r':r},open(EGCACHE,'w'))
                except Exception: pass
        if not ranges: print('eg ranges unavailable'); return
        ranges.sort(); starts=[x[0] for x in ranges]
        def ineg(v):
            i=bisect.bisect_right(starts,v)-1
            return i>=0 and ranges[i][0]<=v<=ranges[i][1]
        W=[]
        for s in WIDE: W+=fetch(s)
        wc={}
        for u in W:
            if u.startswith(('ss://','vless://','vmess://')) and len(u)<1500:
                k=hp(u)
                if k and k[0] and k not in wc: wc[k]=u
        print('eg pool',len(wc))
        isip=re.compile(r'^\d+\.\d+\.\d+\.\d+$')
        doms=sorted({h for h,p in wc if not isip.match(h)})
        def res(h):
            try: return h,socket.gethostbyname(h)
            except Exception: return h,None
        dm={}
        with ThreadPoolExecutor(250) as ex:
            for h,ip in ex.map(res,doms):
                if ip: dm[h]=ip
        hits=[]
        for (h,p),u in wc.items():
            ip = h if isip.match(h) else dm.get(h)
            if not ip: continue
            try: v=int(ipaddress.IPv4Address('.'.join(str(int(o)) for o in ip.split('.'))))
            except Exception: continue
            if ineg(v): hits.append((u,h,p,ip))
        print('eg hosts',len(hits))
        def probe(x):
            u,h,p,ip=x
            try:
                s=socket.create_connection((ip,p),timeout=5); s.close(); return x
            except Exception: return None
        ok=[]
        if hits:
            with ThreadPoolExecutor(50) as ex: ok=[r for r in ex.map(probe,hits) if r]
        print('eg alive',len(ok))
        for u,h,p,ip in ok:
            if len(by['EG'])<CAP: by['EG'].append(u)
    except Exception as e:
        print('eg pass error',type(e).__name__)

eg_pass(by)
out={'updated':int(time.time()),'countries':dict(by)}
n=sum(len(v) for v in by.values()); print('countries',len(by),'servers',n,'EG' in by)
if len(by)<5 or n<20: print('TOO FEW, not publishing'); sys.exit(2)
json.dump(out,open('vpn.json.new','w'),ensure_ascii=False)
