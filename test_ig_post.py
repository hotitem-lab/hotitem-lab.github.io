"""인스타 게시 시험: 실제로 올리지 않고 가짜 응답으로 확인."""
import datetime as dt,json,os,pathlib,tempfile
import dm,ig_post as I
os.environ["IG_TOKEN"]="t"; dm.ST=pathlib.Path(tempfile.mkdtemp())/"state.json"; dm.ST.write_text('{"done":["a"]}'); dm.load_token=lambda:"t"; I.time.sleep=lambda s:None
D=dt.datetime(2027,1,1,8,30,tzinfo=dt.timezone(dt.timedelta(hours=9))); H=dt.timedelta(hours=1)
Q={"no":443,"due":"2026-12-31T23:30:00.000Z","caption":"[광고] 상품 번호: 443번"}; posts=[{"caption":"상품 번호: 442번"}]; log=[]; fail=None; code="FINISHED"
def api(path,tok,params=None,body=None):
    if body: log.append("make"); return {"id":"c","uri":"https://u"}
    if path.endswith("/media"): return {"data":posts}
    return {"status_code":code}
def send(url,data,h):
    log.append("publish" if "media_publish" in url else "file")
    if "media_publish" in url:
        if fail!="lost": posts.insert(0,{"caption":Q["caption"]})
        if fail: raise TimeoutError()
    return {"id":"x"}
dm.api=api; I.send=send; I.queued=lambda:(Q,lambda:b"v")
def run(t=D): log.clear(); I.main(t); return list(log)
def reset(p): dm.ST.write_text('{"done":["a"]}'); posts[:]=p
old=[{"caption":"상품 번호: 442번"}]
assert run(D-H)==[]                                   # 시각 전에는 안 올림
assert run()==["make","file","publish"] and run()==[] # 한 번만
assert json.loads(dm.ST.read_text())["done"]==["a"]    # DM 기록은 그대로
reset([{"caption":Q["caption"]}]); assert run()==[] and run()==[] # 이미 있으면 안 올림
reset(old); fail="late"; assert run()[-1]=="publish" and run()==[]  # 응답이 늦어도 다시 안 보냄
reset(old); fail="lost"; assert run()[-1]=="publish" and run()==[]; fail=None
reset(old); code="ERROR"; assert [run() for _ in range(5)].count(["make","file"])==3; code="FINISHED" # 처리 실패는 3번까지만
reset(old); assert run(D+13*H)==[]                    # 너무 늦으면 안 올림
assert not I.has("1443번",443) and I.has("443번",443)
I.queued=lambda:(None,None); assert run()==[]
print("인스타 게시 시험 통과")
