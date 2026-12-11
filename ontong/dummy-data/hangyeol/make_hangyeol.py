"""챙겼슈? 더미 결제 데이터: 한결의 두 달 (2026-11, 2026-12).

무엇이 실제이고 무엇이 만든 값인가
- 실제: 가게. merchants.csv 의 38곳은 모두 팀 Supabase `public.merchants` 표(온통대전 가맹점 공공데이터,
  83,356곳)에 있는 가게이고, merchant_id 는 그 표의 id. 이름·주소·좌표·착한가격업소 여부(is_good_price)·
  프랜차이즈 여부도 표 값 그대로 (2026-12-11 조회).
- 실제: 위치 기준점. 회사 = 대전 서구 대덕대로182 오라클빌딩 (표에 있는 같은 건물 가게 좌표),
  집 기준점 = 도마큰시장 (표의 '도마큰시장협동조합' 좌표). m_from_* 는 이 두 점에서 직선거리(m).
- 만든 값: 결제 내역(날짜·시간·금액). 한결은 가상 인물이라 실제 결제 내역은 있을 수 없음.
  금액은 업종별 가격대를 가정한 값이며 실제 메뉴 가격이 아님 (확인 필요).
- 캐시백 규정: 일반 13%, 착한가격업소 15%, 월 한도 70만 원 (2026년 11~12월 대전시 발표, 팀 자료 기준).

이야기
- 11월: 온통대전을 몰라서 모두 신용카드 -> 가맹점에서 썼는데도 캐시백 0원 (놓친 캐시백 계산).
- 12월: 챙겼슈?를 쓰고 온통대전으로 결제, 점심·커피·저녁·미용을 착한가격업소로 옮김.
  표에서 집·회사 근처 반찬가게·정육점·세탁소 중 착한가격업소는 없어서 이 업종은 13%.
- 참고: 표의 모든 가게가 온통대전 가맹점이라 '비가맹점' 결제는 이 데이터에 없음.
실행: python3 make_hangyeol.py
"""
import csv, json, random
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

random.seed(1211)
OUT = Path(__file__).parent
RATE = {0: 0.13, 1: 0.15}
LIMIT = 700_000
MONTH_TOTAL = 700_000   # 한결의 한 달 동네 생활비 (persona/한결.md)

M = {r["merchant_id"]: r for r in csv.DictReader(open(OUT / "merchants.csv", encoding="utf-8-sig"))}
for r in M.values():
    r["is_good_price"] = int(r["is_good_price"]); r["is_franchise"] = int(r["is_franchise"])

def pick(area, group, good=None, franchise=None):
    c = [k for k, r in M.items() if r["area"] == area and r["group"] == group
         and (good is None or r["is_good_price"] == good)
         and (franchise is None or r["is_franchise"] == franchise)]
    assert c, (area, group, good, franchise)
    return c

# 업종별 1회 결제 금액 범위 (가정값, 원)
PRICE = {"식사": (7000, 11000), "카페": (2000, 5500), "장보기": (8000, 25000), "세탁": (6000, 12000), "미용": (12000, 18000)}
def amount(mid):
    lo, hi = PRICE[M[mid]["group"]]
    if M[mid]["group"] == "카페" and M[mid]["is_franchise"]: lo, hi = 4500, 6000
    if M[mid]["group"] == "식사" and M[mid]["is_good_price"]: lo, hi = 6000, 9000
    return random.randrange(lo, hi + 1, 500)

def at(d, h1, h2):
    return datetime(d.year, d.month, d.day, random.randint(h1, h2 - 1), random.randrange(0, 60, 5))

def month_plan(y, m, dec):
    days = [date(y, m, 1) + timedelta(i) for i in range(31) if (date(y, m, 1) + timedelta(i)).month == m]
    tx = []
    for d in days:
        wd = d.weekday() < 5
        if wd:
            # 출근길 커피: 11월 = 회사 건물·앞 프랜차이즈 카페, 12월 = 착한가격 카페
            if random.random() < .8:
                c = pick("회사 근처", "카페", good=1) if dec else pick("회사 근처", "카페", good=0)
                tx.append((at(d, 8, 9), random.choice(c)))
            # 점심: 11월 = 회사 바로 앞 일반 식당, 12월 = 착한가격 식당
            if random.random() < .85:
                c = pick("회사 근처", "식사", good=1) if dec else pick("회사 근처", "식사", good=0)
                tx.append((at(d, 12, 13), random.choice(c)))
            if random.random() < .5:
                tx.append((at(d, 19, 21), random.choice(pick("집 근처", "식사"))))
        else:
            if random.random() < .6: tx.append((at(d, 11, 13), random.choice(pick("집 근처", "장보기"))))
            if random.random() < .5: tx.append((at(d, 18, 20), random.choice(pick("집 근처", "식사"))))
            if random.random() < .4:
                c = pick("집 근처", "카페", franchise=0) if dec else pick("집 근처", "카페")
                tx.append((at(d, 14, 17), random.choice(c)))
            if random.random() < .35: tx.append((at(d, 10, 12), random.choice(pick("집 근처", "세탁"))))
    tx.append((at(days[13], 10, 12), random.choice(pick("집 근처", "미용"))))
    tx = sorted((t, mid, amount(mid)) for t, mid in tx)
    # 한 달 합계를 70만 원에 맞춤: 넘치면 마지막 결제부터 빼고, 모자라면 평일 저녁 집 근처 식사를 더함
    while sum(a for *_, a in tx) > MONTH_TOTAL: tx.pop()
    gap = MONTH_TOTAL - sum(a for *_, a in tx)
    # 저녁은 하루 한 번까지: 아직 저녁 결제가 없는 날에만 더함 (없으면 점심 13시대에 더함)
    def has_meal(d, h1, h2):
        return any(t.date() == d and h1 <= t.hour < h2 and M[m]["group"] == "식사" for t, m, _ in tx)
    free = [d for d in days if not has_meal(d, 18, 22)]
    random.shuffle(free)
    # 저녁 자리가 다 차면 퇴근길 시장 장보기를 더함 (장보기도 하루 한 번까지)
    def has_shop(d):
        return any(t.date() == d and M[m]["group"] == "장보기" for t, m, _ in tx)
    while gap > 0:
        if free:
            mid = random.choice(pick("집 근처", "식사")); d = free.pop(); t = at(d, 19, 21)
        else:
            mid = random.choice(pick("집 근처", "장보기")); d = random.choice([d for d in days if not has_shop(d)]); t = at(d, 18, 19)
        a = amount(mid)
        if gap - a < 6000: a = gap
        tx.append((t, mid, a)); gap -= a
    return sorted(tx)

rows = month_plan(2026, 11, False) + month_plan(2026, 12, True)
used = defaultdict(int); out = []
for i, (t, mid, a) in enumerate(rows, 1):
    r = M[mid]; ym = t.strftime("%Y-%m"); dec = ym == "2026-12"
    rate = RATE[r["is_good_price"]]
    got = missed = over = 0
    if dec:
        base = min(a, max(0, LIMIT - used[ym])); got = round(base * rate); over = int(base < a); used[ym] += a
    else:
        missed = round(a * rate)
    out.append(dict(tx_id=f"H{i:04d}", approved_at=t.strftime("%Y-%m-%d %H:%M"), merchant_id=mid,
        merchant_name=r["merchant_name"], group=r["group"], area=r["area"], amount=a,
        pay_method="온통대전" if dec else "신용카드", is_good_price=r["is_good_price"], cashback_rate=rate,
        cashback_received=got, cashback_missed=missed, over_limit=over))

with open(OUT / "transactions.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)

def month(ym):
    rs = [r for r in out if r["approved_at"].startswith(ym)]
    g = defaultdict(int)
    for r in rs: g[r["group"]] += r["amount"]
    return dict(tx_count=len(rs), total_spent=sum(r["amount"] for r in rs),
                good_price_spent=sum(r["amount"] for r in rs if r["is_good_price"]),
                cashback_received=sum(r["cashback_received"] for r in rs),
                cashback_missed=sum(r["cashback_missed"] for r in rs),
                by_group=dict(sorted(g.items(), key=lambda x: -x[1])))
summary = dict(
    person="한결 (가상 인물, 27세, 도마동 자취, 둔산동 오라클빌딩 근무)",
    real_data="가게 38곳은 Supabase public.merchants 실제 행 (merchant_id = 표 id, 2026-12-11 조회)",
    synthetic="결제 날짜·시간·금액은 만든 값 (가상 인물의 결제 내역)",
    rules=dict(general_rate=0.13, good_price_rate=0.15, monthly_limit=LIMIT, basis="2026년 11~12월 대전시 발표"),
    months={ym: month(ym) for ym in ("2026-11", "2026-12")})
(OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary["months"], ensure_ascii=False, indent=1))
