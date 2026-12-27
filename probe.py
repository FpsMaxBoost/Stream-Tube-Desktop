import json,re,sys,urllib.request,urllib.error,http.cookiejar,time,concurrent.futures as cf
VIDS=["dQw4w9WgXcQ","aqz-KE-bpKQ","jNQXAC9IVRw","9bZkp7q19f0","kJQP7kiw5Fk","M7lc1UVf-VE"]
CH="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
SAF="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.5 Safari/605.1.15,gzip(gfe)"
VIS="Mozilla/5.0 (Macintosh; Intel Mac OS X 15_7_3) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Safari/605.1.15"
def req(url,body=None,h={},op=None):
    r=urllib.request.Request(url,data=json.dumps(body).encode() if body is not None else None,headers={"User-Agent":CH,**({"Content-Type":"application/json"} if body is not None else {}),**h})
    try:
        with (op.open if op else urllib.request.urlopen)(r,timeout=20) as x: return x.status,x.read()
    except urllib.error.HTTPError as e: return e.code,e.read()
    except Exception as e: return 0,str(e).encode()
def visitor():
    s,b=req("https://www.youtube.com/youtubei/v1/visitor_id?prettyPrint=false",{"context":{"client":{"clientName":"WEB","clientVersion":"2.20251120.01.00","hl":"en","gl":"US"}}})
    return json.loads(b)["responseContext"]["visitorData"]
C={ # name:(id,clientName,version,ua,extra)
"visionOS":("101","VISIONOS","1.02",VIS,{"deviceMake":"Apple","deviceModel":"RealityDevice17,1","osName":"visionOS","osVersion":"26.5.23O471"}),
"iOS":("5","IOS","20.10.4","com.google.ios.youtube/20.10.4 (iPhone16,2; U; CPU iOS 18_3_2 like Mac OS X;)",{"deviceMake":"Apple","deviceModel":"iPhone16,2","osName":"iPhone","osVersion":"18.3.2.22D82"}),
"AndroidVR":("28","ANDROID_VR","1.65.10","com.google.android.apps.youtube.vr.oculus/1.65.10 (Linux; U; Android 12L; eureka-user Build/SQ3A.220605.009.A1) gzip",{"deviceMake":"Oculus","deviceModel":"Quest 3","androidSdkVersion":32,"osName":"Android","osVersion":"12L"}),
"Android":("3","ANDROID","20.10.38","com.google.android.youtube/20.10.38 (Linux; U; Android 11) gzip",{"androidSdkVersion":30,"osName":"Android","osVersion":"11"}),
"TV":("7","TVHTML5","7.20251120.13.00","Mozilla/5.0 (ChromiumStylePlatform) Cobalt/25.lts.30.1034943-gold (unlike Gecko), Unknown_TV_Unknown_0/Unknown (Unknown, Unknown)",{}),
"TVsimply":("75","TVHTML5_SIMPLY","1.0","Mozilla/5.0 (ChromiumStylePlatform) Cobalt/Version",{}),
"WebEmbedded":("56","WEB_EMBEDDED_PLAYER","1.20260115.01.00",CH,{}),
"MWeb":("2","MWEB","2.20260115.01.00","Mozilla/5.0 (iPad; CPU OS 16_7_10 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1,gzip(gfe)",{}),
"WebSafari":("1","WEB","2.20260114.08.00",SAF,{}),
"Web":("1","WEB","2.20260114.08.00",CH,{}),
}
def media_ok(sd):
    u=sd.get("hlsManifestUrl")
    if u:
        s,b=req(u); t=b.decode(errors="replace"); v=[l for l in t.splitlines() if l.startswith("http")]
        if not v: return f"hls:{s}/no variants"
        s2,b2=req(v[-1]); seg=[l for l in b2.decode(errors="replace").splitlines() if l.startswith("http")]
        if not seg: return f"hls media:{s2}"
        s3,b3=req(seg[min(3,len(seg)-1)]); return f"hls seg:{s3} {len(b3)}B"
    for f in sd.get("adaptiveFormats",[])+sd.get("formats",[]):
        if f.get("url"):
            s,b=req(f["url"],h={"Range":"bytes=0-99999"}); return f"direct:{s} {len(b)}B"
    return "cipher/none" if sd else "no streams"
def player(name,vid,vd,op=None):
    i,n,ver,ua,ex=C[name]; cl={"clientName":n,"clientVersion":ver,"userAgent":ua,"hl":"en","gl":"US",**ex}; h={"User-Agent":ua,"X-YouTube-Client-Name":i,"X-YouTube-Client-Version":ver,"Origin":"https://www.youtube.com"}
    if vd: cl["visitorData"]=vd; h["X-Goog-Visitor-Id"]=vd
    ctx={"client":cl}
    if name=="WebEmbedded": ctx["thirdParty"]={"embedUrl":"https://www.reddit.com/"}
    s,b=req("https://www.youtube.com/youtubei/v1/player?prettyPrint=false",{"videoId":vid,"contentCheckOk":True,"racyCheckOk":True,"context":ctx},h,op)
    try: r=json.loads(b)
    except Exception: return f"http {s}",None
    p=r.get("playabilityStatus",{}); st=p.get("status",f"http {s}")
    return st+("" if st=="OK" else " "+str(p.get("reason"))[:45]), (media_ok(r.get("streamingData",{})) if st=="OK" else None)
print("ip kind:",req("https://www.youtube.com/generate_204")[0])
old=visitor()
def row(a):
    n,mode,v=a; vd={"none":"","shared":old,"fresh":None}[mode]
    if vd is None: vd=visitor()
    return n,mode,v,player(n,v,vd)
jobs=[(n,m,v) for n in C for m in ("none","shared","fresh") for v in VIDS]
from collections import Counter,defaultdict
agg=defaultdict(Counter)
with cf.ThreadPoolExecutor(4) as ex:
    for n,m,v,r in ex.map(row,jobs): agg[n,m][f"{r[0]} | {r[1]}" if r[1] is None or "B" not in r[1] else f"{r[0]} | {r[1].rsplit(' ',1)[0]}"]+=1
for k,c in agg.items(): print(k,dict(c))
# browser-like: watch page with cookies, its own visitor and embedded player response
for v in VIDS[:4]:
    op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    for ua,l in ((CH,"chrome"),(SAF,"safari")):
        s,b=req(f"https://www.youtube.com/watch?v={v}&bpctr=9999999999&has_verified=1",h={"User-Agent":ua,"Accept-Language":"en-US,en;q=0.9"},op=op); t=b.decode(errors="replace")
        m=re.search(r"ytInitialPlayerResponse\s*=\s*(\{.+?\});(?:var|</script>)",t); vd=re.search(r'"visitorData":"([^"]+)"',t)
        r=json.loads(m[1]) if m else {}; p=r.get("playabilityStatus",{})
        print("page",l,v,s,p.get("status"),str(p.get("reason"))[:50],media_ok(r.get("streamingData",{})) if r.get("streamingData") else "")
    vd=vd[1].encode().decode("unicode_escape") if vd else ""
    for n in ("visionOS","iOS","AndroidVR","MWeb"): print("  page session",n,player(n,v,vd,op))
