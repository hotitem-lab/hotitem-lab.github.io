"""확인이 끝난 영상을 정해진 시각에 인스타 릴스로 올린다(인스타 공식 API).
hotitem-auto 의 approve 가 ig-queue 브랜치에 video.mp4 와 post.json(no, due, caption)을 둔다. tick.py 가 10분마다 부른다.
두 번 올라가지 않게: 같은 번호가 이미 있으면 멈추고, 게시 요청은 번호마다 딱 한 번만 보낸다.
공개 저장소라 로그에는 번호와 결과만 남긴다."""
import datetime as dt,json,re,subprocess,time,urllib.error,urllib.request
import dm
LATE=dt.timedelta(hours=12); TRIES=3
def git(*a): return subprocess.run(["git",*a],capture_output=True,check=True,cwd=dm.R).stdout
def queued():
    try: git("fetch","-q","--depth","1","origin","ig-queue"); sha=git("rev-parse","FETCH_HEAD").decode().strip()
    except subprocess.CalledProcessError: return None,None
    return json.loads(git("show",sha+":post.json")),lambda:git("show",sha+":video.mp4")
def load(): return json.loads(dm.ST.read_text("utf-8")) if dm.ST.exists() else {}
def mark(no,**k):
    st=load(); st.setdefault("ig",{}).setdefault(str(no),{}).update(k); st["ig"]=dict(list(st["ig"].items())[-20:]); dm.ST.write_text(json.dumps(st,indent=0),"utf-8")
def has(cap,no): return re.search(rf"(?<!\d){no}번",cap or "") is not None
def exists(uid,tok,no): return any(has(m.get("caption"),no) for m in dm.api(f"/{uid}/media",tok,{"fields":"caption","limit":25})["data"])
def send(url,data,headers):
    with urllib.request.urlopen(urllib.request.Request(url,data,headers),timeout=120) as r: return json.loads(r.read())
def main(now=None):
    q,video=queued()
    if not q: return
    now=now or dm.now(); no=q["no"]; due=dt.datetime.fromisoformat(q["due"].replace("Z","+00:00")); s=load().get("ig",{}).get(str(no),{})
    if now<due or s.get("done") or s.get("sent") or s.get("tries",0)>=TRIES: return
    if now>due+LATE: print(f"인스타 {no}번: 시간이 너무 지나 올리지 않음"); mark(no,done="late"); return
    tok=dm.load_token(); dm.BASE[0]=dm.FB; uid=str(dm.C["ig_user_id"]); auth="OAuth "+tok
    if exists(uid,tok,no): print(f"인스타 {no}번: 이미 올라가 있음"); mark(no,done="exists"); return
    mark(no,tries=s.get("tries",0)+1); v=video()
    c=dm.api(f"/{uid}/media",tok,body={"media_type":"REELS","upload_type":"resumable","caption":q["caption"],"share_to_feed":True,"thumb_offset":200,"is_ai_generated":True})
    send(c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{dm.C['api_version']}/{c['id']}",v,{"Authorization":auth,"offset":"0","file_size":str(len(v)),"Content-Type":"application/octet-stream"})
    for _ in range(48):
        code=dm.api("/"+c["id"],tok,{"fields":"status_code"})["status_code"]
        if code!="IN_PROGRESS": break
        time.sleep(5)
    if code!="FINISHED": print(f"인스타 {no}번: 영상 처리 실패 {code}"); return
    mark(no,sent=now.isoformat()) # 여기부터는 응답이 없어도 다시 보내지 않는다
    try: send(f"{dm.FB}/{uid}/media_publish",json.dumps({"creation_id":c["id"]}).encode(),{"Authorization":auth,"Content-Type":"application/json"})
    except Exception as e: print(f"인스타 {no}번: 게시 응답 오류 {type(e).__name__} {getattr(e,'code','')}")
    time.sleep(5); ok=exists(uid,tok,no); mark(no,done="ok" if ok else "check"); print(f"인스타 {no}번:","올라감" if ok else "올라갔는지 확인 필요")
if __name__=="__main__": main()
