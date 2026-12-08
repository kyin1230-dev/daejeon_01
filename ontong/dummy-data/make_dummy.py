"""온통대전 비서 시연용 더미 결제 데이터 생성기 (가상 데이터).

- 페르소나 3명 (20대 자취생, 소비 성향만 다름) x 2026년 11월 결제 내역
- 가맹점명은 모두 가상의 이름이며 실제 업소와 무관합니다.
- 캐시백 요율은 12월 기준 가정: 일반 가맹점 13%, 착한가격업소 15%.
"""
import csv, json, random
from collections import defaultdict
from pathlib import Path

random.seed(1208)
OUT = Path(__file__).parent
RATE_GENERAL, RATE_GOOD = 0.13, 0.15

# (가맹점ID, 가맹점명, 카테고리, 동, 온통대전가맹점, 착한가격업소, 평균금액)
M = [
 ("M001","궁동 소반식당","식사","궁동",1,1,7500),
 ("M002","충대 앞 김밥천지","식사","궁동",1,1,5000),
 ("M003","유성 순대국집","식사","봉명동",1,0,9500),
 ("M004","둔산 파스타공방","식사","둔산동",1,0,15000),
 ("M005","둔산 한그릇덮밥","식사","둔산동",1,1,8000),
 ("M006","프랜차이즈 버거 둔산점","식사","둔산동",0,0,9000),
 ("M007","치킨마루 봉명점","식사","봉명동",1,0,21000),
 ("M008","배달앱 주문","식사","온라인",0,0,18000),
 ("C001","카페 달빛궁동","카페·디저트","궁동",1,1,3500),
 ("C002","스타카페 궁동점","카페·디저트","궁동",0,0,5500),
 ("C003","궁동 빵굽는집","카페·디저트","궁동",1,0,6000),
 ("C004","둔산 로스터리 하루","카페·디저트","둔산동",1,0,5000),
 ("C005","봉명 작은찻집","카페·디저트","봉명동",1,1,4000),
 ("G001","편의점 궁동점","장보기","궁동",1,0,6500),
 ("G002","유성시장 반찬가게","장보기","봉명동",1,1,12000),
 ("G003","대형마트 둔산점","장보기","둔산동",0,0,35000),
 ("G004","동네마트 둔산","장보기","둔산동",1,0,18000),
 ("F001","궁동 PC존","문화·여가","궁동",1,0,6000),
 ("F002","멀티플렉스 영화관","문화·여가","둔산동",0,0,14000),
 ("F003","봉명 동네책방","문화·여가","봉명동",1,1,15000),
 ("F004","유성 코인노래방","문화·여가","봉명동",1,0,5000),
 ("F005","궁동 원데이공방","문화·여가","궁동",1,0,30000),
 ("B001","궁동 헤어살롱","뷰티·미용","궁동",1,1,15000),
 ("B002","둔산 네일룸","뷰티·미용","둔산동",1,0,40000),
 ("H001","궁동 온누리약국","생활·건강","궁동",1,0,8000),
 ("H002","둔산 코인세탁","생활·건강","둔산동",1,1,5000),
 ("O001","온라인쇼핑몰","기타(추천 대상 아님)","온라인",0,0,25000),
 ("O002","대중교통","기타(추천 대상 아님)","온라인",0,0,1500),
]
MM = {m[0]: m for m in M}

PERSONAS = [
 {"id":"P1","name":"김하늘","age":22,"job":"대학생","home":"궁동","type":"카페형",
  "desc":"수업 사이 카페에서 공부, 식사는 학교 앞에서 간단히",
  "onton_share":0.3,
  "plan":{"C001":6,"C002":9,"C003":3,"M001":5,"M002":6,"M008":4,"G001":8,"F001":2,"H001":1,"B001":1,"O001":2,"O002":10}},
 {"id":"P2","name":"이도윤","age":27,"job":"직장인","home":"둔산동","type":"외식·배달형",
  "desc":"점심·저녁 대부분 외식이나 배달, 주말 장보기",
  "onton_share":0.25,
  "plan":{"M004":4,"M005":6,"M006":7,"M007":3,"M008":9,"C004":5,"G003":3,"G004":2,"H002":4,"B002":1,"O001":3,"O002":12}},
 {"id":"P3","name":"박서연","age":25,"job":"대학원생","home":"봉명동","type":"문화생활형",
  "desc":"주말마다 영화·책방·노래방, 시장 반찬 자주 이용",
  "onton_share":0.4,
  "plan":{"F002":4,"F003":2,"F004":5,"F005":1,"C005":4,"C002":3,"M003":4,"M007":2,"G002":4,"G003":2,"H001":1,"O001":2,"O002":8}},
]

HOURS = {"식사":[11,12,12,13,18,19,20],"카페·디저트":[10,13,14,15,16,20],"장보기":[9,18,19,21,22],
         "문화·여가":[14,16,19,20,21],"뷰티·미용":[11,14,17],"생활·건강":[10,18,20],"기타(추천 대상 아님)":[8,9,18,22]}

rows=[]; summary={}
for p in PERSONAS:
    n=0
    for mid,cnt in p["plan"].items():
        mid_,name,cat,dong,onton,good,avg=MM[mid]
        for _ in range(cnt):
            n+=1
            day=random.randint(1,30); h=random.choice(HOURS[cat]); mi=random.randint(0,59)
            amt=int(round(avg*random.uniform(0.8,1.25),-2))
            pay="온통대전" if onton and random.random()<p["onton_share"] else random.choice(["신용카드","체크카드"])
            rate=(RATE_GOOD if good else RATE_GENERAL) if onton else 0
            got=int(amt*rate) if pay=="온통대전" else 0
            missed=int(amt*rate) if (onton and pay!="온통대전") else 0
            rows.append({"persona_id":p["id"],"approved_at":f"2026-11-{day:02d} {h:02d}:{mi:02d}",
                "merchant_id":mid,"merchant_name":name,"category":cat,"dong":dong,"amount":amt,
                "pay_method":pay,"is_onton_merchant":onton,"is_good_price":good,
                "cashback_received":got,"cashback_missed":missed})
rows.sort(key=lambda r:(r["persona_id"],r["approved_at"]))
for i,r in enumerate(rows,1): r["tx_id"]=f"T{i:04d}"

with open(OUT/"transactions.csv","w",newline="",encoding="utf-8-sig") as f:
    cols=["tx_id","persona_id","approved_at","merchant_id","merchant_name","category","dong","amount","pay_method","is_onton_merchant","is_good_price","cashback_received","cashback_missed"]
    w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); [w.writerow({k:r[k] for k in cols}) for r in rows]
with open(OUT/"merchants.csv","w",newline="",encoding="utf-8-sig") as f:
    w=csv.writer(f); w.writerow(["merchant_id","merchant_name","category","dong","is_onton_merchant","is_good_price","avg_price"]); w.writerows(M)

for p in PERSONAS:
    rs=[r for r in rows if r["persona_id"]==p["id"]]
    bycat=defaultdict(lambda:{"amount":0,"count":0,"missed":0})
    for r in rs:
        c=bycat[r["category"]]; c["amount"]+=r["amount"]; c["count"]+=1; c["missed"]+=r["cashback_missed"]
    summary[p["id"]]={**{k:p[k] for k in ["name","age","job","home","type","desc"]},
        "tx_count":len(rs),"total":sum(r["amount"] for r in rs),
        "onton_paid":sum(r["amount"] for r in rs if r["pay_method"]=="온통대전"),
        "received":sum(r["cashback_received"] for r in rs),"missed":sum(r["cashback_missed"] for r in rs),
        "by_category":dict(sorted(bycat.items(),key=lambda x:-x[1]["amount"]))}
json.dump({"personas":summary},open(OUT/"summary.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(json.dumps(summary,ensure_ascii=False,indent=1))
