"""dummy-data/hangyeol 의 CSV를 시안(index.html)에 붙여 넣을 JS로 바꾼다.
실행: python3 make_mockup_js.py  ->  hangyeol_tx_for_mockup.js"""
import csv
from pathlib import Path
D = Path(__file__).parent.parent / "dummy-data" / "hangyeol"
CAT = {"식사": ("food", "rest"), "카페·디저트": ("cafe", "cafe"), "장보기": ("shop", "mart"),
       "문화·여가": ("culture", "leisure"), "뷰티·생활": ("life", "beauty")}
tx = list(csv.DictReader(open(D / "transactions.csv", encoding="utf-8-sig")))
mer = list(csv.DictReader(open(D / "merchants.csv", encoding="utf-8-sig")))

def rows(fn, pre, ym, upto, pay):
    sel = [r for r in tx if r["approved_at"].startswith(ym) and r["approved_at"][8:10] <= upto]
    out = []
    for i, r in enumerate(sel, 1):
        c, sec = CAT[r["category"]]
        out.append(f"{fn}('{pre}{i}',{int(r['approved_at'][8:10])},'{r['approved_at'][11:16]}','{r['merchant_name']}','{c}',"
                   f"{r['amount']},'{pay}',{r['is_onton_merchant']},'',{round(float(r['cashback_rate'])*100)},'{sec}')")
    return sel, out

dec, d = rows("T", "h", "2026-12", "20", "on")
nov, n = rows("TN", "n", "2026-11", "31", "card")
L = ["// 한결 12월 1~20일 결제 (12/21 시점 시연용). 형식: T(id,일,시각,가게,카테고리,금액,결제수단,가맹점여부,메모,캐시백률%,업종)",
     "const TX0=[" + ",\n".join(d) + "];",
     f"// 건수 {len(dec)}, 합계 {sum(int(r['amount']) for r in dec):,}원, 캐시백 {sum(int(r['cashback_received']) for r in dec):,}원", "",
     "// (참고) 한결 11월 결제: 월간 리포트·놓친 캐시백용. 전부 신용카드",
     "const TX_NOV=[" + ",\n".join(n) + "];",
     f"// 건수 {len(nov)}, 합계 {sum(int(r['amount']) for r in nov):,}원, 놓친 캐시백 {sum(int(r['cashback_missed']) for r in nov):,}원", "",
     "// 가게 위치 (가상 좌표). 비가맹점 단골 가게 근처 가맹점 추천용. m_office: 회사에서 거리(m), m_home: 집에서 거리(m)",
     "const MER_LOC=[" + ",\n".join(
        f"{{id:'{m['merchant_id']}',name:'{m['merchant_name']}',cat:'{CAT[m['category']][0]}',on:{m['is_onton_merchant']},good:{m['is_good_price']},"
        f"price:{m['avg_price']},lat:{m['lat'] or 'null'},lng:{m['lng'] or 'null'},m_office:{m['m_from_office'] or 'null'},m_home:{m['m_from_home'] or 'null'}}}"
        for m in mer) + "];"]
(Path(__file__).parent / "hangyeol_tx_for_mockup.js").write_text("\n".join(L) + "\n", encoding="utf-8")
print(L[2], "|", L[6])
