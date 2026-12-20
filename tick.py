"""3분마다 도는 자동 DM 고리에 붙은 시계.
깃허브 예약 실행(cron)은 자주 밀리거나 빠지므로, 영상 만들기와 유튜브 첫 댓글·썸네일을
여기서 직접 정해진 시간에 켠다. AUTO_TOKEN(hotitem-auto 저장소 Actions 쓰기 권한)이 있어야 한다.
공개 저장소라 로그에는 시간과 실행 여부만 남긴다."""
import os, json, datetime as dt, urllib.request
REPO="kim-seo-in/hotitem-auto"; KST=dt.timezone(dt.timedelta(hours=9))
DAYS={0,2,4}            # 월·수·금
MAKE_AT=(5,17)          # 새벽 5시 17분에 만들기 시작
YT_FROM,YT_TO=(8,45),(13,0)   # 이 사이에 30분마다 첫 댓글·썸네일 확인(이미 한 영상은 건너뜀)
def api(path,data=None):
    r=urllib.request.Request("https://api.github.com/repos/"+REPO+path,data=json.dumps(data).encode() if data is not None else None,
        headers={"Authorization":"Bearer "+os.environ["AUTO_TOKEN"],"Accept":"application/vnd.github+json"},method="POST" if data is not None else "GET")
    with urllib.request.urlopen(r,timeout=30) as f: b=f.read(); return json.loads(b) if b else {}
def runs(wf,since):
    return [r for r in api(f"/actions/workflows/{wf}/runs?per_page=20")["workflow_runs"] if r["created_at"]>=since]
def iso(t): return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def main(now=None):
    if not os.environ.get("AUTO_TOKEN"): print("시계: AUTO_TOKEN 없음, 건너뜀"); return
    now=now or dt.datetime.now(KST)
    if now.weekday() not in DAYS: return
    hm=(now.hour,now.minute); day0=now.replace(hour=0,minute=0,second=0,microsecond=0)
    if MAKE_AT<=hm<(12,0):
        if not runs("make.yml",iso(day0.replace(hour=5))):
            api("/actions/workflows/make.yml/dispatches",{"ref":"main","inputs":{"mode":"make","upload":True}}); print("시계: 영상 만들기 시작")
    if YT_FROM<=hm<YT_TO:
        if not runs("youtube.yml",iso(now-dt.timedelta(minutes=29))):
            api("/actions/workflows/youtube.yml/dispatches",{"ref":"main","inputs":{"hours":"12"}}); print("시계: 유튜브 첫 댓글·썸네일 확인 시작")
if __name__=="__main__":
    import sys
    if "--check" in sys.argv:
        try:
            if not os.environ.get("AUTO_TOKEN"): print("시계 열쇠: 없음")
            else: api("/actions/workflows/make.yml/runs?per_page=1"); print("시계 열쇠: 확인됨")
        except Exception as e: print("시계 열쇠: 실패", type(e).__name__, getattr(e,"code",""))
        sys.exit(0)
    try: main()
    except Exception as e: print("시계 오류:",type(e).__name__)
