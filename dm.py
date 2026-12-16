"""인스타 댓글 자동 DM: 최근 7일 게시물에 키워드 댓글이 달리면 그 영상의 상품 링크를 DM(비공개 답장)으로 보낸다.
GitHub Actions가 10분마다 실행. 필요한 비밀값: IG_TOKEN (Meta 앱에서 만든 시스템 사용자 토큰, 또는 인스타 로그인 토큰)
토큰은 7일마다 자동 연장해서 token.enc 에 암호화해 둔다 (열쇠는 IG_TOKEN 비밀값)."""
import datetime as dt,hashlib,random,json,os,pathlib,re,subprocess,sys,time,urllib.error,urllib.parse,urllib.request
R=pathlib.Path(__file__).parent; C=json.loads((R/"dm.json").read_text("utf-8")); ST=R/"state.json"; TK=R/"token.enc"
G=f"https://graph.instagram.com/{C['api_version']}"; FB=f"https://graph.facebook.com/{C['api_version']}"; UTC=dt.timezone.utc
def now(): return dt.datetime.now(UTC)
def secret():
    v=os.environ.get("IG_TOKEN","").strip()
    if not v: print("IG_TOKEN 이 아직 없어 자동 DM은 쉬는 중입니다."); sys.exit(0)
    return v
def ssl(args,data,key):
    return subprocess.run(["openssl","enc","-aes-256-cbc","-pbkdf2","-iter","200000","-a","-A",*args,"-pass","env:K"],input=data,capture_output=True,check=True,env={**os.environ,"K":key}).stdout
def load_token():
    k=hashlib.sha256(secret().encode()).hexdigest()
    if TK.exists():
        try: return ssl(["-d"],TK.read_bytes(),k).decode().strip()
        except subprocess.CalledProcessError: print("저장된 토큰을 못 열어서 비밀값 토큰을 씁니다.")
    return secret()
def save_token(t): TK.write_bytes(ssl([],t.encode(),hashlib.sha256(secret().encode()).hexdigest()))
BASE=[G]
def api(path,tok,params=None,body=None,base=None):
    url=(path if path.startswith("http") else (base or BASE[0])+path)
    if params: url+=("&" if "?" in url else "?")+urllib.parse.urlencode(params)
    h={"Authorization":"Bearer "+tok}
    if body is not None: h["Content-Type"]="application/json"
    for i in range(3):
        try:
            q=urllib.request.Request(url,json.dumps(body).encode() if body is not None else None,h,method="POST" if body is not None else "GET")
            with urllib.request.urlopen(q,timeout=60) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            msg=e.read()[:400].decode("utf-8","replace")
            if e.code>=500 and i<2: time.sleep(5); continue
            raise RuntimeError(f"{e.code} {msg}")
def ig_login(tok): return tok.startswith("IG") # 인스타 로그인 토큰(60일, 연장 필요) / 아니면 시스템 사용자 토큰(만료 없음, graph.facebook.com)
def refresh(tok,st):
    if not ig_login(tok): return tok
    last=st.get("refreshed")
    if last and now()-dt.datetime.fromisoformat(last)<dt.timedelta(days=C["refresh_days"]): return tok
    r=api("https://graph.instagram.com/refresh_access_token",tok,{"grant_type":"ig_refresh_token","access_token":tok})
    t=r.get("access_token") or tok; save_token(t); st["refreshed"]=now().isoformat(); print("토큰 연장, 남은 기간(일):",int(r.get("expires_in",0))//86400); return t
def links():
    f=R/"links.json"; return json.loads(f.read_text("utf-8")) if f.exists() else {}
def number(caption):
    m=re.search(r"상품\s*번호\s*[:：]?\s*(\d+)\s*번",caption or "") or re.search(r"(\d+)\s*번",caption or "")
    return m.group(1) if m else None
def message(no,L):
    page=C["links_page"]
    if no and no in L:
        name,link=L[no]
        return C["message"].format(no=no,name=name[:60],link=link,page=page)
    return C["message_no_item"].format(page=page)
def hit(text):
    t=(text or "").lower().replace(" ","")
    return any(k.lower() in t for k in C["keywords"])
def all_pages(path,tok,params,limit):
    out=[];r=api(path,tok,params)
    while True:
        out+=r.get("data",[])
        nxt=r.get("paging",{}).get("next")
        if not nxt or len(out)>=limit: return out[:limit]
        r=api(nxt,tok)
def run():
    secret(); st=json.loads(ST.read_text("utf-8")) if ST.exists() else {}; done=st.setdefault("done",[]); seen=set(done); before=json.dumps(st)
    tok=refresh(load_token(),st)
    if ig_login(tok): me=api("/me",tok,{"fields":"user_id,username"}); uid=str(me.get("user_id") or me["id"])
    else: BASE[0]=FB; uid=str(C["ig_user_id"])
    L=links(); cut=now()-dt.timedelta(days=7); sent=0
    for m in all_pages(f"/{uid}/media",tok,{"fields":"id,caption,timestamp","limit":25},C["max_media"]):
        if dt.datetime.fromisoformat(m["timestamp"].replace("+0000","+00:00"))<cut: break
        for c in all_pages(f"/{m['id']}/comments",tok,{"fields":"id,text,timestamp,from,replies{from}","limit":50},500):
            h=hashlib.sha256(c["id"].encode()).hexdigest()[:16]
            if h in seen or not hit(c.get("text")) or str((c.get("from") or {}).get("id"))==uid: continue
            if dt.datetime.fromisoformat(c["timestamp"].replace("+0000","+00:00"))<cut: continue
            if any(str((r.get("from") or {}).get("id"))==uid for r in (c.get("replies") or {}).get("data",[])): done.append(h); seen.add(h); continue # 이미 우리가 답한 댓글(예전 도구·직접 답글)
            try:
                api(f"/{uid}/messages",tok,body={"recipient":{"comment_id":c["id"]},"message":{"text":message(number(m.get("caption")),L)}}); sent+=1; print("DM 보냄")
                if C.get("replies"):
                    try: api(f"/{c['id']}/replies",tok,body={"message":random.choice(C["replies"])}); print("공개 답글 달음")
                    except RuntimeError as e: print("답글 실패:",str(e)[:200])
            except RuntimeError as e: print("DM 실패:",str(e)[:200])
            done.append(h); seen.add(h)
            if sent>=C["max_per_run"]: break
        if sent>=C["max_per_run"]: break
    st["done"]=done[-3000:]
    if json.dumps(st)!=before: ST.write_text(json.dumps(st,indent=0),"utf-8") # 바뀐 게 있을 때만 저장(커밋 줄이기)
    print(f"확인 완료, 보낸 DM {sent}개")
def peek():
    """우리 계정이 단 기존 답글 문구만 출력(말투 확인용). 공개 로그라 다른 사람 댓글·이름은 출력하지 않는다."""
    secret(); tok=load_token()
    if ig_login(tok): uid=str(api("/me",tok,{"fields":"user_id"}).get("user_id"))
    else: BASE[0]=FB; uid=str(C["ig_user_id"])
    n=0
    for m in all_pages(f"/{uid}/media",tok,{"fields":"id,timestamp","limit":25},40):
        for c in all_pages(f"/{m['id']}/comments",tok,{"fields":"id,replies{text,from}","limit":50},200):
            for r in (c.get("replies") or {}).get("data",[]):
                if str((r.get("from") or {}).get("id"))==uid: print("우리 답글:",r.get("text","")[:120]); n+=1
    print(f"게시물 확인 끝, 우리 답글 {n}개")
if __name__=="__main__": peek() if "--peek" in sys.argv else run()
