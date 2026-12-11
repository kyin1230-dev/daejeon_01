"""챙겼슈? 시연용 더미 결제 데이터: '한결의 한 달' (가상 데이터).

- 인물: 한결 (27세 학원 신입 직원, 서구 도마동 자취 1인 가구, 회사는 둔산동 오라클빌딩 그린컴퓨터아트학원,
  버스 출퇴근, 온통대전을 모름).
- 월 소비 182만 원(2026년 3분기 1인 가구 평균) 중 이 데이터에는 동네 생활비 70만 원만 담음.
  월세·통신·보험·교통 등 고정비 112만 원은 온통대전 캐시백 대상이 아니라서 제외.
- 11월 동네 생활비 70만 원 = 가맹점 50만 원 + 비가맹점 20만 원(대형마트 10만 8천 원, 배달·프랜차이즈 카페·영화관 등).
  12월에는 AI 챗봇 안내로 비가맹점 20만 원까지 착한가격업소로 옮김.
- 2026-11-01 ~ 2026-12-31 결제 내역. 11월은 앱을 쓰기 전, 12월은 챙겼슈?를 쓴 첫 달.
- 카페·음식점·반찬가게·세탁소 13곳은 팀 Supabase merchants 표(온통대전 가맹점)의 실제 가게 이름으로 바꿈.
  나머지(편의점·마트·헤어·문화·비가맹점)는 가상 이름. 금액·건수는 그대로이고 위치(XY)와 거리는 여전히 가상 값.
  착한가격업소 여부는 REAL 표 참고: 더미에서 착한가격(1)인데 표에는 아닌 곳은 '확인 필요'.
- 캐시백 기준: 2026년 11~12월 대전시 발표. 일반 13%, 착한가격업소 15%(복지대상자 16%),
  월 한도 70만 원. 한결은 일반 사용자.
- 숫자는 유스케이스 페이지와 맞춥니다.
  11월: 카드만 사용. 지출 70만 원 중 가맹점 50만 원 -> 놓친 캐시백 65,000원, 대형마트 10만 8천 원
  12월 누적 캐시백 (12월 70만 원을 모두 착한가격업소에서 사용 -> 월 최대)
   ① 12/1  앱 연결, 11월 내역 분석                         0원
   ② 12/1~7 충전, 착한가격업소부터 (지난주 12곳 중 8곳 가맹점)   21,000원 (14만 원 사용)
   ③ 12/8~20 대형마트 대신 반찬가게(착한가격)                63,000원 (42만 원 사용)
   ④ 12/21~31 남은 한도 28만 원도 착한가격업소에서         105,000원 (70만 원 사용)
  105,000원 = 월 한도 70만 원 x 15%: 일반 사용자가 한 달에 받을 수 있는 최대 캐시백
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
 ("K01","선비꼬마김밥 둔산직영점","식사","둔산동",1,0,5000),
 ("K02","마성소국밥앤족발 둔산시청본점","식사","둔산동",1,0,9000),
 ("K03","황토우렁쌈밥","식사","둔산동",1,1,8000),
 ("K04","도마칼국수","식사","도마동",1,0,8500),
 ("K05","유미카츠 대전시청점","식사","둔산동",1,0,11000),
 ("K06","프랜차이즈 버거 둔산점","식사","둔산동",0,0,9500),
 ("K07","배달앱 주문","식사","온라인",0,0,22000),
 ("K08","면사랑","식사","둔산동",1,1,6000),
 ("K09","나영왕돈까스전문점","식사","도마동",1,1,8000),
 ("C05","커피광장","카페·디저트","둔산동",1,1,2500),
 ("C01","커피부스트","카페·디저트","둔산동",1,0,3500),
 ("C02","피터 커피(PETER COFFEE)","카페·디저트","둔산동",1,0,5000),
 ("C03","프랜차이즈 카페 둔산점","카페·디저트","둔산동",0,0,5500),
 ("C04","동원제과","카페·디저트","도마동",1,1,4500),
 ("G01","대형마트 둔산점","장보기","둔산동",0,0,36000),
 ("G02","도마동반찬전문점","장보기","도마동",1,1,12500),
 ("G03","편의점 도마점","장보기","도마동",1,0,6000),
 ("G04","도마 동네마트","장보기","도마동",1,0,15000),
 ("F01","멀티플렉스 영화관","문화·여가","둔산동",0,0,14000),
 ("F02","둔산 동네책방","문화·여가","둔산동",1,0,15000),
 ("F03","둔산 볼링장","문화·여가","둔산동",1,0,12000),
 ("B01","도마 헤어살롱","뷰티·생활","도마동",1,1,15000),
 ("B02","한솔세탁소","뷰티·생활","도마동",1,1,7000),
 ("B03","드럭스토어 둔산점","뷰티·생활","둔산동",0,0,13000),
]
MI = {m[0]: m for m in M}

# 실제 가맹점 매핑: id -> (Supabase merchants.id, 주소, 표의 착한가격업소 여부)
REAL = {
 "K01":(28855,"대전 서구 둔산중로50, 115호 (둔산동,파이낸스빌딩)",0),
 "K02":(9549,"대전 서구 둔산중로54, 105,106호 (둔산동)",0),
 "K03":(100159,"대전 서구 대덕대로234번길29, 1층 103호 (둔산동)",1),
 "K04":(28759,"대전 서구 사마1길15 (도마동)",0),
 "K05":(86738,"대전 서구 둔산로130, 123호 (둔산동,대덕프라자)",0),
 "K08":(71783,"대전 서구 둔산북로36, 1층 126호 (둔산동,대영프라자)",1),
 "K09":(26554,"대전 서구 배재로91번길57 (도마동)",1),
 "C05":(70332,"대전 서구 계룡로491번길8, 105-1호 (둔산동,갤러리빌4차)",1),
 "C01":(57672,"대전 서구 둔산중로54, 108-1호 (둔산동)",0),
 "C02":(93157,"대전 서구 둔산로123번길21, 1층 (둔산동)",0),
 "C04":(65533,"대전 서구 도화공원길28 (도마동)",0),
 "G02":(49964,"대전 서구 도화공원길28, 1층 (도마동)",0),
 "B02":(44184,"대전 서구 도마6길99, 1층 (도마동)",0),
}
def good_check(mid):
    if mid not in REAL: return ""
    t = REAL[mid][2]
    if t == MI[mid][5]: return "착한가격업소" if t else "아님"
    return "확인 필요"

# 가게 위치 (가상): 한결 회사(둔산동 오라클빌딩)를 (0, 0)으로 둔 동(+)·북(+) 방향 거리(m).
# 위도·경도는 둔산동 부근 기준점에서 계산한 가짜 좌표이며 실제 업소 위치가 아닙니다.
XY = {
 "K01":(120,100), "K02":(-180,140), "K03":(90,-80), "K04":(-3180,-2340), "K05":(260,180),
 "K06":(210,-150), "K07":(None,None), "K08":(-60,-170), "K09":(-3260,-2480),
 "C01":(0,20), "C02":(-250,180), "C03":(60,40), "C04":(-3320,-2360), "C05":(170,-60),
 "G01":(520,-420), "G02":(-3250,-2450), "G03":(-3300,-2370), "G04":(-3350,-2280),
 "F01":(480,-380), "F02":(-120,260), "F03":(380,-300),
 "B01":(-3220,-2300), "B02":(-3340,-2420), "B03":(240,-120),
}
HOME = (-3300, -2400)        # 한결 자취방 (도마동, 회사에서 약 4km)
BASE = (36.3510, 127.3850)   # 기준점 위도·경도 (가상)
def latlng(mid):
    x, y = XY[mid]
    if x is None: return ("", "")
    return (round(BASE[0] + y / 111_000, 6), round(BASE[1] + x / 89_500, 6))
def dist(a, b):
    (x1, y1), (x2, y2) = XY[a], XY[b]
    return round(((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5)
walk = lambda m: max(1, round(m * 1.3 / 67))   # 골목길 1.3배, 분당 67m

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
 ("K06","wd",.12,12,13), ("K07","any",.18,19,22), ("C02","wd",.15,15,17),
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
# 자주 가는 카페: 회사 앞 프랜차이즈 카페(비가맹점), 평일 점심 뒤 9번 + 지난주 토요일 1번 = 10번
for d in (3, 5, 6, 10, 12, 13, 17, 19, 20):
    nov.append([tm(date(2026,11,d),13,14),"C03",5500])
for r in nov:
    if r[1] == "C03": r[2] = 5500
# 대형마트는 11월 10만 8천 원
for d in (7, 15):
    nov.append([tm(date(2026,11,d),11,13),"G01",amt("G01")])
fit(nov, {"G01"}, 108_000, (date(2026,11,1),date(2026,11,22)))
NON = {m[0] for m in M if not m[4]} - {"G01", "C03"}
fit(nov, NON, 92_000 - 55_000, (date(2026,11,1),date(2026,11,22)))   # 11월 총지출 70만 원
fit(nov, ONTON_G, 500_000, (date(2026,11,1),date(2026,11,22)))            # 일반 가맹점 50만 원 -> 놓친 65,000원
for r in nov: r.append("신용카드")

# ---------------- 12월: 챙겼슈?를 쓴 첫 달 (모든 결제를 온통대전 가맹점에서) ----------------
P1 = (date(2026,12,1), date(2026,12,7))    # ② 충전, 자주 가던 가게부터
P2 = (date(2026,12,8), date(2026,12,20))   # ③ 대형마트 -> 반찬가게
P3 = (date(2026,12,21), date(2026,12,31))  # ④ 남은 기간 최대 계획
dec = []
DAILY = {"K03","K08","K09","C05","C04","G02"}   # 식사·카페·장보기
fixed = lambda rows: sum(r[2] for r in rows if r[1] not in DAILY)
lunch = [("K03","wd",.5,12,13), ("K08","wd",.4,12,13), ("K09","wd",.2,12,13)]
p1 = plan(*P1, lunch + [("C05","wd",.8,8,9), ("C04","we",.5,10,12), ("K09","we",.4,18,20)])
p1.append([tm(date(2026,12,5),10,12),"B02",amt("B02")])
fit(p1, DAILY, 140_000 - fixed(p1), P1)              # 21,000
p2 = plan(*P2, lunch + [("C05","wd",.8,8,9), ("C04","we",.5,10,12), ("G02","any",.35,19,20), ("K09","we",.4,18,20)])
p2.append([datetime(2026,12,8,19,20),"G02",amt("G02")])   # ③ 대화 직후 첫 방문
p2.append([tm(date(2026,12,12),11,13),"B01",amt("B01")])
fit(p2, DAILY, 280_000 - fixed(p2), P2)              # 42,000 -> 누적 63,000
p3 = plan(*P3, lunch + [("C05","wd",.8,8,9), ("C04","we",.5,10,12), ("G02","any",.4,19,20), ("K09","we",.4,18,20)])
p3.append([tm(date(2026,12,26),10,12),"B02",amt("B02")])
fit(p3, DAILY, 280_000 - fixed(p3), P3)              # 42,000 -> 12월 105,000
for part in (p1, p2, p3):
    for r in part: r.append("온통대전")
dec = p1 + p2 + p3

# ---------------- 캐시백 계산과 저장 ----------------
stage_of = lambda t: 1 if t < datetime(2026,12,1) else 2 if t < datetime(2026,12,8) else 3 if t < datetime(2026,12,21) else 4
rows = sorted(nov + dec, key=lambda r: r[0])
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
    w.writerow(["merchant_id","merchant_name","category","dong","is_onton_merchant","is_good_price","avg_price","lat","lng","m_from_office","m_from_home","real_merchant_id","real_address","good_price_in_table"])
    for m in M:
        far = lambda p: "" if XY[m[0]][0] is None else round(((XY[m[0]][0]-p[0])**2 + (XY[m[0]][1]-p[1])**2) ** 0.5)
        w.writerow(list(m) + list(latlng(m[0])) + [far((0, 0)), far(HOME)] + ([REAL[m[0]][0], REAL[m[0]][1]] if m[0] in REAL else ["",""]) + [good_check(m[0])])

# 비가맹점 단골 가게 -> 근처(500m 안) 같은 업종 가맹점 추천 (챗봇 답변 근거)
def nearby(mid, radius=500):
    cat = MI[mid][2]
    c = [(o, dist(mid, o)) for o in MI if o != mid and MI[o][2] == cat and MI[o][4] and XY[o][0] is not None and dist(mid, o) <= radius]
    return sorted(c, key=lambda x: (-MI[x[0]][5], x[1]))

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
  person="한결 (27세 학원 신입 직원, 도마동 자취, 둔산동 오라클빌딩 근무, 버스 출퇴근) - 가상 인물",
  assumptions=dict(general_rate=0.13, good_price_rate=0.15, welfare_rate=0.16, monthly_limit=LIMIT, basis="2026년 11~12월 대전시 발표"),
  months={ym: month(ym) for ym in ("2026-11","2026-12")},
  checkpoints={
    "1_nov_missed": s(lambda r: r["approved_at"].startswith("2026-11"), "cashback_missed"),
    "1_nov_onton_merchant_spent": sum(r["amount"] for r in out if r["approved_at"].startswith("2026-11") and r["is_onton_merchant"]),
    "2_lastweek_shops": f"{len(shops)}곳 중 {sum(shops.values())}곳 가맹점",
    "2_cum_by_1207": s(lambda r: "2026-12-01" <= r["approved_at"][:10] <= "2026-12-07", "cashback_received"),
    "3_nov_big_mart": s(lambda r: r["approved_at"].startswith("2026-11") and r["merchant_id"]=="G01", "amount"),
    "3_cum_by_1220": s(lambda r: "2026-12-01" <= r["approved_at"][:10] <= "2026-12-20", "cashback_received"),
    "4_spent_by_1220": sum(r["amount"] for r in out if "2026-12-01" <= r["approved_at"][:10] <= "2026-12-20"),
    "4_dec_good_price_paid": sum(r["amount"] for r in out if r["approved_at"].startswith("2026-12") and r["is_good_price"]),
    "4_dec_general_paid": sum(r["amount"] for r in out if r["approved_at"].startswith("2026-12") and not r["is_good_price"]),
    "3_cafe_habit": (lambda rs: dict(
        merchant=MI["C03"][1], visits=len(rs), spent=sum(r["amount"] for r in rs),
        nearby_onton=[dict(name=MI[o][1], meters=d, walk_min=walk(d), good_price=bool(MI[o][5]),
                           rate=RATE[MI[o][5]], avg_price=MI[o][6],
                           same_visits_cost=MI[o][6]*len(rs), same_visits_cashback=round(MI[o][6]*len(rs)*RATE[MI[o][5]]))
                      for o, d in nearby("C03")]))(
        [r for r in out if r["approved_at"].startswith("2026-11") and r["merchant_id"]=="C03"]),
    "4_dec_cashback": s(lambda r: r["approved_at"].startswith("2026-12"), "cashback_received"),
  })
(OUT/"summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary["checkpoints"], ensure_ascii=False, indent=1))
for ym, v in summary["months"].items(): print(ym, {k: v[k] for k in v if k != "by_category"})
