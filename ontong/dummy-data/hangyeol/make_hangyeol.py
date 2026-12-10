"""챙겼슈? 시연용 더미 결제 데이터: '한결의 3개월' (가상 데이터).

- 인물: 한결 (27세 신입 직장인, 둔산동 자취). 2026-11-01 ~ 2027-01-31 결제 내역.
- 가맹점 이름은 모두 가상이며 실제 업소와 무관합니다.
- 캐시백 기준: 2026년 11~12월 대전시 발표. 일반 13%, 착한가격업소 15%(복지대상자 16%),
  월 한도 70만 원. 한결은 일반 사용자. 1월도 같은 규칙이 이어진다고 가정.
- 숫자는 유스케이스 페이지와 맞춥니다.
  - 한결의 월 지출은 약 70만 원 (월 한도와 같음)
  ① 11월: 카드만 사용, 가맹점 결제 50만 원 -> 놓친 캐시백 65,000원
  ② 12월 1~15일: 받은 캐시백 누적 30,000원 (지난주 결제한 가게 12곳 중 8곳이 가맹점)
  ③ 12월 말: 12월 누적 60,000원 (대형마트 -> 전통시장 반찬가게)
  ④ 1월: 한도 70만 원을 모두 가맹점에서 사용 -> 최대 98,000원
         = 착한가격업소 35만 원 x 15% + 일반 가맹점 35만 원 x 13%
"""
import csv, json, random
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

random.seed(1210)
OUT = Path(__file__).parent
RATE = {0: 0.13, 1: 0.15}        # is_good_price -> 캐시백 요율
LIMIT = 700_000

# id, 이름, 카테고리, 동, 온통대전가맹점, 착한가격업소, 평균금액
M = [
 ("K01","둔산 꼬마김밥","식사","둔산동",1,0,5000),
 ("K02","둔산 한그릇국밥","식사","둔산동",1,0,9000),
 ("K03","둔산 직장인백반","식사","둔산동",1,1,8000),
 ("K04","갈마 손칼국수","식사","갈마동",1,0,8500),
 ("K05","둔산 돈까스공방","식사","둔산동",1,0,11000),
 ("K06","프랜차이즈 버거 둔산점","식사","둔산동",0,0,9500),
 ("K07","배달앱 주문","식사","온라인",0,0,22000),
 ("K08","둔산 착한국수","식사","둔산동",1,1,6000),
 ("C01","회사 1층 카페","카페·디저트","둔산동",1,0,3500),
 ("C02","둔산 로스터리 하루","카페·디저트","둔산동",1,0,5000),
 ("C03","프랜차이즈 카페 둔산점","카페·디저트","둔산동",0,0,5500),
 ("C04","갈마 동네빵집","카페·디저트","갈마동",1,1,4500),
 ("G01","대형마트 둔산점","장보기","둔산동",0,0,36000),
 ("G02","갈마시장 반찬가게","장보기","갈마동",1,1,12500),
 ("G03","편의점 둔산점","장보기","둔산동",1,0,6000),
 ("G04","갈마 동네마트","장보기","갈마동",1,0,15000),
 ("F01","멀티플렉스 영화관","문화·여가","둔산동",0,0,14000),
 ("F02","둔산 동네책방","문화·여가","둔산동",1,0,15000),
 ("F03","둔산 볼링장","문화·여가","둔산동",1,0,12000),
 ("B01","갈마 헤어살롱","뷰티·생활","갈마동",1,1,15000),
 ("B02","둔산 세탁소","뷰티·생활","둔산동",1,1,7000),
 ("B03","드럭스토어 둔산점","뷰티·생활","둔산동",0,0,13000),
]
MI = {m[0]: m for m in M}

def days(a, b):
    d = a
    while d <= b:
        yield d
        d += timedelta(days=1)

def tm(d, h0, h1):
    m = random.randint(h0 * 60, h1 * 60 - 1)
    return datetime(d.year, d.month, d.day, m // 60, m % 60)

def amt(mid):
    return max(1000, round(MI[mid][6] * random.uniform(0.8, 1.2) / 100) * 100)

def plan(start, end, routine):
    """routine: [(merchant_id, 요일조건, 확률, 시작시, 끝시)] -> [(datetime, mid, amount)]"""
    rows = []
    for d in days(start, end):
        wd = d.weekday() < 5
        for mid, when, p, h0, h1 in routine:
            if (when == "wd" and not wd) or (when == "we" and wd):
                continue
            if random.random() < p:
                rows.append([tm(d, h0, h1), mid, amt(mid)])
    return rows

def fit(rows, mids, target, span=None):
    """mids 가게들 결제 합계를 target(원)에 정확히 맞춘다.
    건수가 모자라거나 많으면 span(시작일, 끝일) 안에서 결제를 더하거나 빼고,
    금액을 비율로 맞춘 뒤 100원 단위로 마무리한다."""
    sel = lambda: [r for r in rows if r[1] in mids]
    avg = sum(MI[m][6] for m in mids) / len(mids)
    while sum(r[2] for r in sel()) < target * 0.88:
        mid = random.choice(sorted(mids))
        a, b = span
        d = a + timedelta(days=random.randint(0, (b - a).days))
        rows.append([tm(d, 11, 20), mid, amt(mid)])
    inspan = lambda: [r for r in sel() if span[0] <= r[0].date() <= span[1]]
    while sum(r[2] for r in sel()) > target * 1.12 and len(inspan()) > 1:
        rows.remove(random.choice(inspan()))
    cur = sel()
    k = target / sum(r[2] for r in cur)
    for r in cur:
        r[2] = max(1000, round(r[2] * k / 100) * 100)
    diff = target - sum(r[2] for r in cur)
    step = 100 if diff > 0 else -100
    i = 0
    while diff:
        r = cur[i % len(cur)]
        if r[2] + step >= 1000:
            r[2] += step
            diff -= step
        i += 1

ONTON_G = {m[0] for m in M if m[4] and not m[5]}
ONTON_B = {m[0] for m in M if m[4] and m[5]}

# ---------------- ① 11월: 전부 신용카드 ----------------
nov_routine = [
 ("C01","wd",.6,8,9), ("K01","wd",.55,12,13), ("K02","wd",.25,12,13), ("K05","wd",.12,12,13),
 ("K06","wd",.12,12,13), ("K07","any",.18,19,22), ("C03","we",.5,14,17), ("C02","wd",.15,15,17),
 ("G03","any",.3,21,23), ("G04","we",.35,11,13), ("K04","we",.3,18,20), ("F03","we",.12,15,18),
 ("F02","we",.08,14,17), ("F01","we",.15,19,21), ("B03","any",.05,18,20),
]
nov = plan(date(2026,11,1), date(2026,11,22), nov_routine)
# 지난주(11/23 월 ~ 11/29 일): 12곳 결제, 그중 8곳이 가맹점
wk = [(23,"C01",8),(23,"K01",12),(24,"K02",12),(24,"K07",20),(25,"C01",8),(25,"K05",12),
      (26,"K01",12),(26,"C02",15),(27,"G03",22),(27,"K06",12),(28,"G01",11),(28,"G04",12),
      (28,"C03",15),(29,"K04",19),(29,"G01",17)]
nov += [[tm(date(2026,11,d),h,h+1),mid,amt(mid)] for d,mid,h in wk]
nov += [[tm(date(2026,11,30),12,13),"K01",amt("K01")]]
# 대형마트는 11월 10만 8천 원
for d in (7, 15):
    nov.append([tm(date(2026,11,d),11,13),"G01",amt("G01")])
fit(nov, {"G01"}, 108_000, (date(2026,11,1),date(2026,11,22)))
NON = {m[0] for m in M if not m[4]} - {"G01"}
fit(nov, NON, 92_000, (date(2026,11,1),date(2026,11,22)))   # 11월 총지출 70만 원
fit(nov, ONTON_G, 500_000, (date(2026,11,1),date(2026,11,22)))            # 일반 가맹점 50만 원 -> 놓친 65,000원
for r in nov: r.append("신용카드")

# ---------------- ② 12/1~12/15: 12/2 가입·충전 후 가맹점은 온통대전 ----------------
dec1_routine = [
 ("C01","wd",.6,8,9), ("K01","wd",.5,12,13), ("K03","wd",.35,12,13), ("K02","wd",.15,12,13),
 ("K07","any",.12,19,22), ("C03","we",.3,14,17), ("C02","wd",.15,15,17), ("G03","any",.25,21,23),
 ("G04","we",.35,11,13), ("K04","we",.3,18,20), ("F03","we",.15,15,18),
]
dec1 = plan(date(2026,12,2), date(2026,12,15), dec1_routine)
for d in (5, 12):
    dec1.append([tm(date(2026,12,d),11,13),"G01",amt("G01")])
fit(dec1, {"G01"}, 45_000, (date(2026,12,2),date(2026,12,15)))
fit(dec1, ONTON_G, 150_000, (date(2026,12,2),date(2026,12,15)))            # 150,000 x 13% = 19,500
fit(dec1, ONTON_B, 70_000, (date(2026,12,2),date(2026,12,15)))             #  70,000 x 15% = 10,500  -> 30,000
fit(dec1, NON, 100_000, (date(2026,12,2),date(2026,12,15)))
for r in dec1: r.append("온통대전" if MI[r[1]][4] else "신용카드")
dec1.append([tm(date(2026,12,1),12,13),"K01",5000,"신용카드"])   # 가입 전날

# ---------------- ③ 12/16~12/31: 대형마트 대신 반찬가게, 배달 대신 포장 ----------------
dec2_routine = [
 ("C01","wd",.5,8,9), ("K01","wd",.3,12,13), ("K03","wd",.3,12,13), ("G02","any",.3,19,20),
 ("C04","we",.4,10,12), ("K07","any",.05,19,22), ("C03","we",.2,14,17), ("G03","any",.15,21,23),
 ("F01","we",.2,19,21),
]
dec2 = plan(date(2026,12,16), date(2026,12,31), dec2_routine)
dec2.append([datetime(2026,12,21,19,25),"G02",amt("G02")])   # 퇴근길 질문 직후 첫 방문
dec2.append([tm(date(2026,12,19),11,13),"G01",amt("G01")])   # 질문 전 마지막 대형마트
fit(dec2, {"G01"}, 30_000, (date(2026,12,22),date(2026,12,31)))
fit(dec2, ONTON_G, 120_000, (date(2026,12,22),date(2026,12,31)))            # 15,600
fit(dec2, ONTON_B, 96_000, (date(2026,12,22),date(2026,12,31)))             # 14,400 -> 12월 60,000
fit(dec2, NON, 84_000, (date(2026,12,22),date(2026,12,31)))
for r in dec2: r.append("온통대전" if MI[r[1]][4] else "신용카드")

# ---------------- ④ 1월: 한결의 최대 캐시백 계획 ----------------
JAN = (date(2027,1,1), date(2027,1,31))
jan_routine = [
 ("K03","wd",.6,12,13), ("K08","wd",.5,12,13),               # 점심: 착한가격 식당
 ("G02","any",.35,19,20),                                   # 장보기: 반찬가게
 ("C01","wd",.8,8,9), ("C02","we",.4,14,17),                # 카페(일반)
 ("G03","any",.3,21,23), ("G04","we",.5,11,13),             # 편의점·동네마트(일반)
 ("K04","we",.4,18,20), ("K02","wd",.2,19,20), ("K05","wd",.15,12,13),  # 저녁·외식(일반)
 ("F02","we",.2,14,17), ("F03","we",.25,15,18),             # 여가(일반 가맹점)
]
jan = plan(*JAN, jan_routine)
jan.append([tm(date(2027,1,9),11,13),"B01",amt("B01")])
jan.append([tm(date(2027,1,16),10,12),"B02",amt("B02")])
jan.append([tm(date(2027,1,30),10,12),"B02",amt("B02")])
for mids, target in [({"K03","K08"},200_000), ({"G02"},120_000), ({"B01","B02"},30_000),   # 착한가격 35만
                     ({"C01","C02"},100_000), ({"G03","G04"},100_000),
                     ({"K04","K02","K05"},100_000), ({"F02","F03"},50_000)]:            # 일반 35만
    fit(jan, mids, target, JAN)
for r in jan: r.append("온통대전" if MI[r[1]][4] else "신용카드")

# ---------------- 캐시백 계산과 저장 ----------------
stage_of = lambda t: 1 if t < datetime(2026,12,1) else 2 if t < datetime(2026,12,16) else 3 if t.year == 2026 else 4
rows = sorted(nov + dec1 + dec2 + jan, key=lambda r: r[0])
used = defaultdict(int)
out = []
for i, (t, mid, a, pay) in enumerate(rows, 1):
    _, name, cat, dong, on, good, _ = MI[mid]
    ym = t.strftime("%Y-%m")
    rate = RATE[good] if on else 0
    got = missed = 0
    over = 0
    if pay == "온통대전":
        room = max(0, LIMIT - used[ym])
        base = min(a, room)
        got = round(base * rate)
        over = 1 if base < a else 0
        used[ym] += a
    elif on:
        missed = round(a * rate)
    out.append(dict(tx_id=f"H{i:04d}", approved_at=t.strftime("%Y-%m-%d %H:%M"), stage=stage_of(t),
        merchant_id=mid, merchant_name=name, category=cat, dong=dong, amount=a, pay_method=pay,
        is_onton_merchant=on, is_good_price=good, cashback_rate=rate,
        cashback_received=got, cashback_missed=missed, over_limit=over))

with open(OUT/"transactions.csv","w",newline="",encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
with open(OUT/"merchants.csv","w",newline="",encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["merchant_id","merchant_name","category","dong","is_onton_merchant","is_good_price","avg_price"])
    w.writerows(M)

# ---------------- 요약 (페이지 숫자 검증용) ----------------
def s(cond, key):
    return sum(r[key] for r in out if cond(r))
def month(ym):
    rs = [r for r in out if r["approved_at"].startswith(ym)]
    cats = defaultdict(int)
    for r in rs: cats[r["category"]] += r["amount"]
    return dict(total_spent=sum(r["amount"] for r in rs),
                onton_paid=sum(r["amount"] for r in rs if r["pay_method"]=="온통대전"),
                card_at_onton_merchant=sum(r["amount"] for r in rs if r["pay_method"]=="신용카드" and r["is_onton_merchant"]),
                cashback_received=sum(r["cashback_received"] for r in rs),
                cashback_missed=sum(r["cashback_missed"] for r in rs),
                big_mart=sum(r["amount"] for r in rs if r["merchant_id"]=="G01"),
                by_category=dict(sorted(cats.items(), key=lambda x: -x[1])),
                tx_count=len(rs))
lastweek = [r for r in out if "2026-11-23" <= r["approved_at"][:10] <= "2026-11-29"]
shops = {r["merchant_id"]: r["is_onton_merchant"] for r in lastweek}
upto = lambda d: [r for r in out if r["approved_at"] < d]
summary = dict(
  person="한결 (27세 신입 직장인, 둔산동 자취) - 가상 인물",
  assumptions=dict(general_rate=0.13, good_price_rate=0.15, welfare_rate=0.16, monthly_limit=LIMIT, basis="2026년 11~12월 대전시 발표, 1월도 동일 가정"),
  months={ym: month(ym) for ym in ("2026-11","2026-12","2027-01")},
  checkpoints={
    "1_nov_missed": s(lambda r: r["approved_at"].startswith("2026-11"), "cashback_missed"),
    "2_lastweek_shops": f"{len(shops)}곳 중 {sum(shops.values())}곳 가맹점",
    "2_dec_1to15_cashback": s(lambda r: "2026-12-01" <= r["approved_at"][:10] <= "2026-12-15", "cashback_received"),
    "3_nov_big_mart": s(lambda r: r["approved_at"].startswith("2026-11") and r["merchant_id"]=="G01", "amount"),
    "3_dec_cashback": s(lambda r: r["approved_at"].startswith("2026-12"), "cashback_received"),
    "4_jan_total_spent": sum(r["amount"] for r in out if r["approved_at"].startswith("2027-01")),
    "4_jan_good_price_paid": sum(r["amount"] for r in out if r["approved_at"].startswith("2027-01") and r["pay_method"]=="온통대전" and r["is_good_price"]),
    "4_jan_general_paid": sum(r["amount"] for r in out if r["approved_at"].startswith("2027-01") and r["pay_method"]=="온통대전" and not r["is_good_price"]),
    "4_jan_cashback": s(lambda r: r["approved_at"].startswith("2027-01"), "cashback_received"),
  })
(OUT/"summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary["checkpoints"], ensure_ascii=False, indent=1))
for ym, v in summary["months"].items(): print(ym, {k: v[k] for k in v if k != "by_category"})
