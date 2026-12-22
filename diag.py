"""메타 접속 진단: 어느 단계에서 막히는지 결과 코드만 출력한다(공개 로그라 내용은 출력하지 않음)."""
import json, dm
dm.secret(); tok=dm.load_token(); dm.BASE[0]=dm.FB; uid=str(dm.C["ig_user_id"])
checks=[("토큰 자체(/me)","/me",{"fields":"id"}),
        ("토큰 정보(debug_token)","/debug_token",{"input_token":tok}),
        ("인스타 계정 조회","/"+uid,{"fields":"id"}),
        ("인스타 게시물 목록","/"+uid+"/media",{"fields":"id","limit":1})]
for name,path,p in checks:
    try:
        r=dm.api(path,tok,p)
        extra=""
        if path=="/debug_token":
            d=r.get("data",{}); extra=f" 유효={d.get('is_valid')} 종류={d.get('type')} 만료={d.get('expires_at')} 권한수={len(d.get('scopes',[]))} 오류={json.dumps(d.get('error',{}),ensure_ascii=False)[:200]}"
        print(f"{name}: 정상{extra}")
    except RuntimeError as e:
        s=str(e)
        try: j=json.loads(s.split(" ",1)[1])["error"]; s=f"{j.get('code')}/{j.get('error_subcode')} {j.get('message')} {j.get('error_user_title','')} {j.get('error_user_msg','')}"
        except Exception: s=s[:200]
        print(f"{name}: 막힘 - {s}")
