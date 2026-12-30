"""ERD 이미지(PNG), DDL, 테이블 정의서를 생성한다.
사용법: python tools/build.py   (Chrome 또는 Edge 필요, 추가 패키지 불필요)"""
import html, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from model import T, FK, UQ, CK, IX, PHYSICAL_ONLY

ROOT = Path(__file__).resolve().parent.parent
INK, SUB, LINE = "#1f2937", "#6b7280", "#475569"
BLUE, GREEN, ORANGE, PURPLE, RED = "#2563eb", "#059669", "#d97706", "#7c3aed", "#dc2626"
PALE = {BLUE: "#eff6ff", GREEN: "#ecfdf5", ORANGE: "#fffbeb", PURPLE: "#f5f3ff", RED: "#fef2f2", SUB: "#f3f4f6"}
COLOR = dict(member=BLUE, address=BLUE, category=GREEN, product=GREEN, cart_item=ORANGE,
             orders=PURPLE, order_item=ORANGE, payment=PURPLE, delivery=PURPLE, review=GREEN)

PICS = []

class Pic:
    def __init__(s, name, w, h, title=""):
        s.name, s.w, s.h, s.o = name, w, h, []
        if title: s.text(40, 48, title, 26, INK, True)
    def rect(s, x, y, w, h, fill="#fff", stroke=LINE, r=8, sw=1.5, dash=""):
        s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-dasharray="{dash}"/>')
    def text(s, x, y, t, size=16, fill=INK, bold=False, anchor="start"):
        for i, l in enumerate(str(t).split("\n")):
            s.o.append(f'<text x="{x}" y="{y+i*size*1.5}" font-size="{size}" fill="{fill}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{html.escape(l)}</text>')
    def mid(s, x, y, t, size=16, fill=INK, bold=False): s.text(x, y, t, size, fill, bold, "middle")
    def path(s, pts, color=LINE, sw=2, dash="", arrow=False):
        s.o.append(f'<polyline points="{" ".join(f"{a},{b}" for a,b in pts)}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-dasharray="{dash}"/>')
        if arrow:
            (a, b), (c, d) = pts[-2:]; L = ((c-a)**2+(d-b)**2)**.5; u, v = (c-a)/L, (d-b)/L
            s.o.append(f'<polygon points="{c},{d} {c-12*u-6*v},{d-12*v+6*u} {c-12*u+6*v},{d-12*v-6*u}" fill="{color}"/>')
    def mark(s, p, q, kind, color=LINE):
        """p: 상자에 닿는 점, q: 선의 다음 점. 까마귀발 기호를 그린다."""
        L = ((q[0]-p[0])**2+(q[1]-p[1])**2)**.5; u, v = (q[0]-p[0])/L, (q[1]-p[1])/L
        P = lambda d, n: (p[0]+u*d-v*n, p[1]+v*d+u*n)
        bar = lambda d: s.path([P(d, -9), P(d, 9)], color, 2.2)
        def circ(d):
            c = P(d, 0); s.o.append(f'<circle cx="{c[0]}" cy="{c[1]}" r="6" fill="#fff" stroke="{color}" stroke-width="2.2"/>')
        if "N" in kind:
            s.path([P(0, -9), P(16, 0), P(0, 9)], color, 2.2)
            if kind == "1N": bar(21)
            if kind == "0N": circ(22)
        elif kind == "1": bar(9); bar(16)
        elif kind == "01": bar(9); circ(21)
    def rel(s, pts, a, b, dash="", color=LINE):
        s.path(pts, color, 2, dash); s.mark(pts[0], pts[1], a, color); s.mark(pts[-1], pts[-2], b, color)
    def box(s, x, y, w, h, t, color, size=20, sub=""):
        s.rect(x, y, w, h, PALE[color], color, 10, 2)
        s.mid(x+w/2, y+h/2+(size*.35 if not sub else -2), t, size, INK, True)
        if sub: s.mid(x+w/2, y+h/2+22, sub, 14, SUB)
    def table(s, x, y, w, name, rows, color, rh=27):
        """rows: (키, 이름, 오른쪽글자, 강조여부)"""
        s.rect(x, y, w, 36+rh*len(rows), "#fff", color, 6, 2)
        s.o.append(f'<path d="M{x} {y+36} V{y+6} Q{x} {y} {x+6} {y} H{x+w-6} Q{x+w} {y} {x+w} {y+6} V{y+36} Z" fill="{color}"/>')
        s.text(x+12, y+24, name, 16, "#fff", True)
        for i, (k, n, r, hot) in enumerate(rows):
            yy = y+36+i*rh
            if hot: s.rect(x+1.5, yy, w-3, rh, "#fef3c7", "none", 0, 0)
            elif "PK" in k: s.rect(x+1.5, yy, w-3, rh, PALE[color], "none", 0, 0)
            if i: s.path([(x+1, yy), (x+w-1, yy)], "#e5e7eb", 1)
            kc = ORANGE if "PK" in k else BLUE if "FK" in k else GREEN
            s.text(x+8, yy+18, k, 11, kc, True)
            s.text(x+56, yy+18.5, n, 14, INK, "PK" in k)
            if r: s.text(x+w-10, yy+18.5, r, 12, SUB, False, "end")
        return y+36+rh*len(rows)
    def save(s): PICS.append(s)
    def render(s):
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" font-family="\'Malgun Gothic\',\'Noto Sans KR\',\'Apple SD Gothic Neo\',sans-serif"><rect width="100%" height="100%" fill="#fff"/>{"".join(s.o)}</svg>'
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            f = Path(d)/"p.html"; out = ROOT/"images"/f"{s.name}.png"; out.unlink(missing_ok=True)
            f.write_text(f'<!doctype html><meta charset="utf-8"><style>body{{margin:0;overflow:hidden}}svg{{display:block}}</style>{svg}', encoding="utf-8")
            subprocess.run([browser(), "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={d}/u", "--hide-scrollbars",
                "--force-device-scale-factor=1.5", f"--window-size={s.w},{s.h}", f"--screenshot={out}", f.as_uri()], capture_output=True, timeout=90)
            if not out.exists(): raise RuntimeError(f"이미지 생성 실패: {out.name}")
        print("image", out.name)

def browser():
    for p in [os.environ.get("CHROME", ""), r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium"]:
        if p and Path(p).exists(): return p
    sys.exit("Chrome/Edge를 찾지 못했습니다. 환경변수 CHROME에 실행 파일 경로를 지정하세요.")

KEY = {"PK": "PK", "FK": "FK", "PF": "PK·FK", "UQ": "UQ", "FU": "FK·UQ", "": ""}
DASH = "7 5"

def erd(name, title, physical):
    W, gap = (345, 95) if physical else (275, 110)
    X = [40+i*(W+gap) for i in range(4)]
    p = Pic(name, X[3]+W+40, 1060, title)
    pos = dict(address=(0, 90), member=(1, 90), orders=(2, 90), payment=(3, 90), cart_item=(1, 500),
               order_item=(2, 500), delivery=(3, 400), category=(0, 780), product=(1, 780), review=(2, 780))
    B = {}
    for t, (c, y) in pos.items():
        kor, cols = T[t]; rows = []
        for col, k, ty, nul, key, _ in cols:
            only = (t, col) in PHYSICAL_ONLY
            if only and not physical: continue
            rows.append((KEY[key], col if physical else k, ty+("" if not nul else "  NULL") if physical else "", only))
        b = p.table(X[c], y, W, f"{t}  ({kor})" if physical else kor, rows, COLOR[t]); B[t] = (X[c], y, X[c]+W, b)
    L, Tp, R, Bt = 0, 1, 2, 3
    cx = lambda t: (B[t][L]+B[t][R])/2
    p.rel([(B["member"][L], 200), (B["address"][R], 200)], "1", "0N", DASH)
    p.rel([(B["member"][R], 200), (B["orders"][L], 200)], "1", "0N", DASH)
    p.rel([(B["orders"][R], 170), (B["payment"][L], 170)], "1", "01", DASH)
    m = B["orders"][R]+gap/2
    p.rel([(B["orders"][R], 330), (m, 330), (m, 500), (B["delivery"][L], 500)], "1", "01", DASH)
    p.rel([(cx("member"), B["member"][Bt]), (cx("member"), 500)], "1", "0N")
    p.rel([(cx("orders"), B["orders"][Bt]), (cx("orders"), 500)], "1", "1N")
    p.rel([(cx("product"), 780), (cx("product"), B["cart_item"][Bt])], "1", "0N")
    m = B["product"][R]+gap/2
    p.rel([(B["product"][R], 860), (m, 860), (m, 590), (B["order_item"][L], 590)], "1", "0N")
    p.rel([(B["category"][R], 850), (B["product"][L], 850)], "1", "0N", DASH)
    p.rel([(cx("order_item"), B["order_item"][Bt]), (cx("review"), 780)], "1", "01", DASH)
    x, y = X[0]+80, B["category"][Bt]
    p.rel([(x, y), (x, y+50), (x+110, y+50), (x+110, y)], "01", "0N", DASH)
    p.text(x+125, y+42, "상위-하위", 13, SUB)
    x = X[3]; y = 780
    p.rect(x, y, W, 215, "#f9fafb", "#d1d5db"); p.text(x+16, y+30, "범례", 16, INK, True)
    p.path([(x+16, y+56), (x+76, y+56)]); p.text(x+90, y+61, "식별 관계 (실선)", 14)
    p.path([(x+16, y+86), (x+76, y+86)], dash=DASH); p.text(x+90, y+91, "비식별 관계 (점선)", 14)
    for i, (k, t) in enumerate([("PK", "기본키"), ("FK", "외래키"), ("UQ", "중복 불가")]):
        p.text(x+16, y+120+i*26, k, 13, [ORANGE, BLUE, GREEN][i], True); p.text(x+90, y+120+i*26, t, 14)
    if physical: p.rect(x+16, y+184, 60, 18, "#fef3c7", "none", 2); p.text(x+90, y+198, "물리 설계에서 추가한 컬럼", 14)
    else: p.text(x+16, y+198, "번호로 끝나는 PK는 인조 식별자", 13, SUB)
    p.save()

def images():
    p = Pic("01-design-flow", 1400, 400, "데이터베이스 설계의 전체 흐름")
    S = [("요구사항 분석", "무엇이 필요한가?", "요구사항 정의서", BLUE), ("개념 설계", "무엇을 관리하는가?", "개념 ERD", GREEN),
         ("논리 설계", "어떤 구조로 나누는가?", "논리 ERD", ORANGE), ("물리 설계", "DBMS에 어떻게 담는가?", "물리 ERD·테이블 정의서", PURPLE), ("구현", "실제로 만든다", "DDL (CREATE TABLE)", RED)]
    for i, (a, b, c, k) in enumerate(S):
        x = 40+i*270; p.box(x, 100, 230, 110, f"{i+1}. {a}", k, 20, b)
        if i < 4: p.path([(x+232, 155), (x+266, 155)], LINE, 3, arrow=True)
        p.path([(x+115, 212), (x+115, 252)], k, 2, "4 4", True); p.rect(x, 256, 230, 52, "#fff", k, 6); p.mid(x+115, 288, c, 16, k, True)
    p.path([(1235, 325), (1235, 360), (155, 360), (155, 316)], SUB, 2, DASH, True); p.mid(700, 384, "요구사항이 바뀌면 앞 단계로 돌아가 함께 수정한다", 15, SUB); p.save()

    p = Pic("02-service-flow", 1400, 330, "쇼핑몰 서비스 흐름과 그때 생기는 데이터")
    S = [("회원 가입", "회원, 배송지", BLUE), ("상품 탐색", "카테고리, 상품", GREEN), ("장바구니", "담은 상품, 수량", ORANGE), ("주문", "주문, 주문상품", PURPLE), ("결제", "결제수단, 금액", PURPLE), ("배송", "운송장, 배송상태", PURPLE), ("리뷰", "별점, 내용", GREEN)]
    for i, (a, b, k) in enumerate(S):
        x = 40+i*192; p.box(x, 95, 155, 70, a, k)
        if i < 6: p.path([(x+158, 130), (x+189, 130)], LINE, 3, arrow=True)
        p.path([(x+77, 168), (x+77, 212)], k, 2, "4 4", True); p.rect(x, 216, 155, 56, "#fff", k, 6); p.mid(x+77, 250, b, 15)
    p.text(40, 306, "위: 사용자의 행동   /   아래: 저장해야 할 데이터", 15, SUB); p.save()

    p = Pic("03-noun-verb", 1200, 440, "요구사항 문장에서 엔터티·속성·관계 찾기")
    p.rect(40, 80, 1120, 86, "#f9fafb", "#d1d5db"); x = 70
    for t, k in [("회원", BLUE), ("은 여러 ", 0), ("상품", BLUE), ("을 ", 0), ("주문한다.", RED), ("  주문할 때 ", 0), ("수령인", GREEN), ("과 ", 0), ("주소", GREEN), ("를 입력한다.", 0)]:
        w = sum(24 if ord(c) > 255 else 9 for c in t)
        if k: p.rect(x-3, 102, w+6, 40, PALE[k], k, 6)
        p.text(x, 131, t, 24, k or INK, bool(k)); x += w+(10 if k else 2)
    for i, (a, b, c, k) in enumerate([("명사 (관리 대상)", "엔터티 후보", "회원, 상품, 주문", BLUE), ("명사 (설명하는 값)", "속성 후보", "수령인, 주소", GREEN), ("동사", "관계 후보", "주문한다", RED)]):
        x = 40+i*385; p.rect(x, 210, 350, 150, PALE[k], k, 10, 2); p.mid(x+175, 246, a, 17, k, True); p.mid(x+175, 288, "→ "+b, 22, INK, True); p.mid(x+175, 330, c, 17, SUB)
    p.text(40, 404, "주문은 동사로도 쓰이지만, 주문번호·주문일시처럼 저장할 정보가 있으므로 엔터티로 관리한다.", 16, SUB); p.save()

    p = Pic("04-erd-elements", 1200, 390, "ERD의 세 가지 구성 요소")
    p.table(60, 100, 280, "회원", [("PK", "회원번호", "", 0), ("", "이메일", "", 0), ("", "이름", "", 0)], BLUE)
    p.table(700, 100, 280, "주문", [("PK", "주문번호", "", 0), ("FK", "회원번호", "", 0), ("", "주문일시", "", 0)], PURPLE)
    p.rel([(340, 160), (700, 160)], "1", "0N", DASH); p.mid(520, 145, "주문한다", 17, RED, True)
    for x, t, d, k in [(60, "① 엔터티 (Entity)", "저장하고 관리할 대상\n테이블이 된다", BLUE), (400, "② 관계 (Relationship)", "엔터티 사이의 연결\nFK가 된다", RED), (760, "③ 속성 (Attribute)", "엔터티가 가진 정보\n컬럼이 된다", GREEN)]:
        p.text(x, 280, t, 19, k, True); p.text(x, 312, d, 16)
    p.path([(870, 262), (870, 222)], GREEN, 2, "", True); p.path([(110, 262), (110, 222)], BLUE, 2, "", True); p.path([(520, 262), (520, 172)], RED, 2, "", True); p.save()

    p = Pic("05-crows-foot", 1200, 500, "까마귀발(Crow's Foot) 표기법 읽기")
    for i, (k, n, d, e) in enumerate([("1", "정확히 1", "반드시 하나", "주문 1건은 반드시 회원 1명의 것이다"), ("01", "0 또는 1", "없거나 하나", "주문에는 결제가 아직 없거나 1건 있다"), ("1N", "1 이상", "하나 또는 여러 개", "주문에는 상품이 1종 이상 있어야 한다"), ("0N", "0 이상", "없거나 여러 개", "회원은 주문을 안 했거나 여러 번 했다")]):
        y = 85+i*92; p.rect(40, y, 1120, 78, "#f9fafb" if i % 2 else "#fff", "#e5e7eb"); p.path([(70, y+39), (240, y+39)]); p.rect(240, y+15, 60, 48, PALE[BLUE], BLUE, 6)
        p.mark((240, y+39), (70, y+39), k); p.text(340, y+46, n, 20, BLUE, True); p.text(480, y+45, d, 17); p.text(720, y+45, e, 17, SUB)
    p.text(40, 482, "기호는 상자 바로 옆의 것을 읽는다. 동그라미 = 0(없을 수 있음), 막대 = 1, 갈라진 발 = 여러 개(N)", 16, INK, True); p.save()

    def concept(name, title, rel):
        p = Pic(name, 1280, 640, title)
        N = {"배송지": (40, 100, BLUE), "회원": (380, 100, BLUE), "주문": (720, 100, PURPLE), "결제": (1060, 100, PURPLE), "리뷰": (40, 300, GREEN), "배송": (1060, 300, PURPLE), "카테고리": (40, 500, GREEN), "상품": (380, 500, GREEN)}
        for t, (x, y, k) in N.items(): p.box(x, y, 180, 80, t, k, 22)
        if rel:
            lab = lambda x, y, t: (p.rect(x-len(t)*8-4, y-15, len(t)*16+8, 22, "#fff", "none", 0, 0), p.mid(x, y+1, t, 15, RED, True))
            p.rel([(380, 140), (220, 140)], "1", "0N"); lab(300, 116, "등록한다")
            p.rel([(560, 140), (720, 140)], "1", "0N"); lab(640, 116, "주문한다")
            p.rel([(900, 125), (1060, 125)], "1", "01"); lab(980, 101, "결제한다")
            p.rel([(900, 160), (980, 160), (980, 340), (1060, 340)], "1", "01"); lab(980, 250, "배송한다")
            p.rel([(410, 180), (410, 325), (220, 325)], "1", "0N"); lab(315, 300, "작성한다")
            p.rel([(410, 500), (410, 360), (220, 360)], "1", "0N"); lab(315, 388, "평가받는다")
            p.rel([(500, 180), (500, 500)], "0N", "0N", color=RED); lab(500, 340, "장바구니에 담는다")
            p.rel([(810, 180), (810, 540), (560, 540)], "0N", "1N", color=RED); lab(810, 400, "포함한다")
            p.rel([(220, 540), (380, 540)], "1", "0N"); lab(300, 516, "분류한다")
            p.rel([(80, 580), (80, 615), (170, 615), (170, 580)], "01", "0N"); p.text(185, 612, "상위-하위", 14, SUB)
            p.text(900, 500, "빨간 선 = M:N 관계", 17, RED, True); p.text(900, 530, "논리 설계에서 풀어야 한다", 15, SUB)
        else: p.mid(700, 330, "아직 선을 긋지 않고\n관리 대상만 늘어놓는다", 18, SUB)
        p.save()
    concept("06-concept-step1", "개념 설계 1단계: 엔터티 배치", False); concept("07-concept-erd", "개념 ERD 완성: 관계와 카디널리티 표시", True)

    p = Pic("08-many-to-many", 1300, 520, "M:N 관계 풀기: 교차 엔터티 추가")
    p.text(40, 98, "변경 전", 18, RED, True); p.box(240, 110, 200, 70, "주문", PURPLE); p.box(860, 110, 200, 70, "상품", GREEN); p.rel([(440, 145), (860, 145)], "0N", "1N", color=RED)
    p.mid(650, 126, "M : N", 20, RED, True); p.mid(650, 182, "수량은 주문에 둘까, 상품에 둘까? 둘 곳이 없다", 16, SUB); p.path([(650, 205), (650, 250)], LINE, 4, "", True)
    p.text(40, 288, "변경 후", 18, GREEN, True)
    p.table(60, 320, 260, "주문", [("PK", "주문번호", "", 0), ("", "주문일시", "", 0)], PURPLE)
    p.table(510, 290, 280, "주문상품 (교차 엔터티)", [("PK·FK", "주문번호", "", 0), ("PK·FK", "상품번호", "", 0), ("", "주문당시단가", "", 0), ("", "주문수량", "", 1)], ORANGE)
    p.table(980, 320, 260, "상품", [("PK", "상품번호", "", 0), ("", "상품명", "", 0)], GREEN)
    p.rel([(320, 365), (510, 365)], "1", "1N"); p.rel([(980, 365), (790, 365)], "1", "0N"); p.mid(415, 340, "1 : N", 17, INK, True); p.mid(885, 340, "N : 1", 17, INK, True)
    p.mid(650, 490, "한 주문에 담긴 상품 한 종류가 한 행이 되고, 수량도 자연스럽게 자리를 찾는다", 17); p.save()

    p = Pic("09-identifying", 1300, 430, "식별 관계와 비식별 관계")
    for x, t, k, c, d, ds in [(40, "식별 관계 (실선)", ("주문", PURPLE, "주문번호"), ("주문상품", ORANGE, [("PK·FK", "주문번호", "", 1), ("PK·FK", "상품번호", "", 0), ("", "주문수량", "", 0)]), "부모의 PK가 자식의 PK에 포함된다\n주문 없이는 주문상품을 구별할 수 없다", ""),
                              (680, "비식별 관계 (점선)", ("회원", BLUE, "회원번호"), ("주문", PURPLE, [("PK", "주문번호", "", 0), ("FK", "회원번호", "", 1), ("", "주문일시", "", 0)]), "부모의 PK가 자식의 일반 FK가 된다\n주문은 주문번호만으로 구별할 수 있다", DASH)]:
        p.rect(x, 80, 580, 320, "#f9fafb", "#e5e7eb"); p.text(x+24, 118, t, 20, INK, True)
        p.table(x+24, 160, 200, k[0], [("PK", k[2], "", 1)], k[1]); p.table(x+350, 150, 206, c[0], c[2], c[1]); p.rel([(x+224, 195), (x+350, 195)], "1", "0N" if ds else "1N", ds); p.text(x+24, 345, d, 17)
    p.save()

    def grid(p, x, y, ws, head, rows, k, hot=()):
        for r, row in enumerate([head]+rows):
            xx = x
            for c, (w, t) in enumerate(zip(ws, row)):
                p.rect(xx, y+r*32, w, 32, k if r == 0 else "#fecaca" if (r, c) in hot else "#fff", "#cbd5e1", 0, 1); p.mid(xx+w/2, y+r*32+21, t, 14, "#fff" if r == 0 else INK, r == 0); xx += w
    p = Pic("10-normal-1nf", 1200, 420, "제1정규형(1NF): 한 칸에는 값 하나만")
    p.text(40, 96, "변경 전: 한 칸에 상품이 여러 개", 17, RED, True); grid(p, 40, 112, [100, 110, 420], ["주문번호", "회원", "주문상품"], [["1001", "김하나", "티셔츠 2개, 청바지 1개"], ["1002", "이두리", "티셔츠 1개"]], SUB, {(1, 2)})
    p.path([(600, 218), (600, 250)], LINE, 3, "", True)
    p.text(40, 262, "변경 후: 상품마다 한 행", 17, GREEN, True); grid(p, 40, 278, [100, 110, 110, 150, 100, 90], ["주문번호", "회원", "상품번호", "상품명", "단가", "수량"], [["1001", "김하나", "P1", "티셔츠", "19000", "2"], ["1001", "김하나", "P2", "청바지", "49000", "1"], ["1002", "이두리", "P1", "티셔츠", "19000", "1"]], GREEN)
    p.text(740, 135, "문제점\n· '청바지'만 검색하기 어렵다\n· 수량을 더할 수 없다", 16); p.text(740, 310, "아직 남은 문제\n· 주문번호 1001의 회원이 반복된다\n· 상품명과 단가가 반복된다", 16); p.save()

    p = Pic("11-normal-2nf", 1200, 420, "제2정규형(2NF): 복합키의 일부에만 달린 값을 분리")
    p.text(40, 96, "변경 전: PK = (주문번호, 상품번호)", 17, RED, True); grid(p, 40, 112, [110, 110, 120, 150, 100, 90], ["주문번호*", "상품번호*", "회원", "상품명", "단가", "수량"], [["1001", "P1", "김하나", "티셔츠", "19000", "2"], ["1001", "P2", "김하나", "청바지", "49000", "1"]], SUB, {(1, 2), (2, 2), (1, 3), (2, 3), (1, 4), (2, 4)})
    p.text(760, 130, "회원 ← 주문번호만으로 결정\n상품명, 단가 ← 상품번호만으로 결정\n수량 ← 둘 다 있어야 결정", 16); p.path([(600, 218), (600, 250)], LINE, 3, "", True)
    p.text(40, 268, "주문", 17, PURPLE, True); grid(p, 40, 282, [110, 120], ["주문번호*", "회원"], [["1001", "김하나"]], PURPLE)
    p.text(340, 268, "주문상품", 17, ORANGE, True); grid(p, 340, 282, [110, 110, 90], ["주문번호*", "상품번호*", "수량"], [["1001", "P1", "2"], ["1001", "P2", "1"]], ORANGE)
    p.text(720, 268, "상품", 17, GREEN, True); grid(p, 720, 282, [110, 150, 100], ["상품번호*", "상품명", "단가"], [["P1", "티셔츠", "19000"], ["P2", "청바지", "49000"]], GREEN); p.text(40, 404, "* = 기본키", 14, SUB); p.save()

    p = Pic("12-normal-3nf", 1200, 400, "제3정규형(3NF): 일반 컬럼에 달린 값을 분리")
    p.text(40, 96, "변경 전", 17, RED, True); grid(p, 40, 112, [110, 150, 130, 150], ["상품번호*", "상품명", "카테고리번호", "카테고리명"], [["P1", "티셔츠", "C1", "의류"], ["P2", "청바지", "C1", "의류"]], SUB, {(1, 3), (2, 3)})
    p.text(640, 130, "상품번호 → 카테고리번호 → 카테고리명\n'의류'를 '패션의류'로 바꾸려면\n모든 상품 행을 고쳐야 한다", 16); p.path([(600, 220), (600, 250)], LINE, 3, "", True)
    p.text(40, 268, "상품", 17, GREEN, True); grid(p, 40, 282, [110, 150, 130], ["상품번호*", "상품명", "카테고리번호"], [["P1", "티셔츠", "C1"], ["P2", "청바지", "C1"]], GREEN)
    p.text(640, 268, "카테고리", 17, BLUE, True); grid(p, 640, 282, [130, 150], ["카테고리번호*", "카테고리명"], [["C1", "의류"]], BLUE); p.save()

    erd("13-logical-erd", "논리 ERD: 쇼핑몰", False)

    p = Pic("14-logical-to-physical", 1200, 420, "논리 모델을 물리 모델로 바꾸기")
    f = lambda t, ph: [(KEY[c[4]], c[0] if ph else c[1], c[2] if ph else "", 0) for c in T[t][1][:7]]
    p.table(40, 100, 300, "상품", f("product", 0), GREEN); p.table(760, 100, 400, "product", f("product", 1), GREEN)
    for i, t in enumerate(["엔터티 → 테이블", "속성 → 컬럼", "식별자 → PRIMARY KEY", "관계 → FOREIGN KEY", "값의 범위 → 데이터 타입"]):
        p.rect(400, 104+i*46, 300, 34, "#f3f4f6", "#d1d5db"); p.mid(550, 127+i*46, t, 16, INK, True)
    p.path([(345, 350), (752, 350)], LINE, 3, "", True); p.mid(550, 380, "MySQL 8 기준으로 구체화", 16, SUB); p.save()

    p = Pic("15-price-snapshot", 1200, 420, "왜 주문상품에 단가를 또 저장할까?")
    p.path([(60, 130), (1140, 130)], LINE, 3, "", True)
    for x, a, b, k in [(180, "3월 1일", "주문: 티셔츠 19,000원", PURPLE), (560, "4월 1일", "상품 가격 인상: 25,000원", RED), (940, "5월 1일", "3월 주문 내역 조회", BLUE)]:
        p.o.append(f'<circle cx="{x}" cy="130" r="9" fill="{k}"/>'); p.mid(x, 108, a, 16, k, True); p.mid(x, 168, b, 16)
    p.rect(40, 210, 540, 170, PALE[RED], RED, 10, 2); p.text(64, 246, "단가를 상품에서만 읽으면", 18, RED, True); p.text(64, 284, "3월 주문이 25,000원으로 보인다\n실제 결제 금액과 맞지 않는다", 17)
    p.rect(620, 210, 540, 170, PALE[GREEN], GREEN, 10, 2); p.text(644, 246, "주문상품에 주문 당시 단가를 저장하면", 18, GREEN, True); p.text(644, 284, "3월 주문은 계속 19,000원으로 보인다\n중복이 아니라 '그때의 사실'을 기록한 것이다", 17); p.save()

    erd("16-physical-erd", "물리 ERD: 쇼핑몰 (MySQL 8)", True)

    p = Pic("17-erdcloud-screen", 1300, 700, "ERDCloud 편집 화면 구성 (설명용 도식)")
    D = "#374151"; p.rect(40, 80, 840, 560, "#e5e7eb", D, 8, 2); p.rect(40, 80, 840, 46, D, D, 8); p.text(64, 110, "ERD 제목", 17, "#fff", True); p.rect(40, 126, 64, 466, "#4b5563", D, 0); p.rect(816, 126, 64, 466, "#4b5563", D, 0); p.rect(40, 592, 840, 48, D, D, 0)
    for i, t in enumerate(["선택", "이동", "엔티티", "메모", "관계", "관계", "관계", "L/P", "L", "P"]): p.rect(46, 134+i*45, 52, 36, "#6b7280", "none", 5); p.mid(72, 157+i*45, t, 13, "#fff", True)
    for i, t in enumerate(["목록", "채팅", "스냅샷", "기록"]): p.rect(822, 134+i*45, 52, 36, "#6b7280", "none", 5); p.mid(848, 157+i*45, t, 13, "#fff", True)
    for i, t in enumerate(["도메인", "가져오기", "내보내기"]): p.rect(120+i*125, 600, 112, 32, "#6b7280", "none", 5); p.mid(176+i*125, 622, t, 15, "#fff", True)
    p.table(150, 200, 230, "회원 / member", [("PK", "member_id", "", 0), ("UQ", "email", "", 0), ("", "name", "", 0)], BLUE); p.table(540, 300, 230, "주문 / orders", [("PK", "order_id", "", 0), ("FK", "member_id", "", 0), ("", "status", "", 0)], PURPLE); p.rel([(380, 260), (460, 260), (460, 360), (540, 360)], "1", "0N", DASH)
    def badge(x, y, n): p.o.append(f'<circle cx="{x}" cy="{y}" r="15" fill="{RED}"/>'); p.mid(x, y+6, n, 16, "#fff", True)
    for x, y, n in [(200, 103, 1), (120, 250, 2), (120, 370, 3), (120, 495, 4), (800, 200, 5), (520, 616, 6)]: badge(x, y, n)
    for i, (t, d) in enumerate([("제목·실행 취소·자동 배치", "위쪽 막대"), ("새로운 엔티티 추가", "단축키 N"), ("관계선 7종", "단축키 1 ~ 7"), ("논리·물리 보기 전환", "둘 다 Q / 논리 W / 물리 E"), ("엔티티 목록·스냅샷·기록", "오른쪽 막대"), ("가져오기·내보내기", "SQL, PNG, Excel 등")]):
        y = 110+i*90; badge(925, y, i+1); p.text(955, y+6, t, 18, INK, True); p.text(955, y+34, d, 15, SUB)
    p.text(40, 676, "2026년 12월 ERDCloud 편집 화면의 버튼 위치를 알아보기 쉽게 다시 그린 그림입니다.", 14, SUB); p.save()

    p = Pic("18-erdcloud-relations", 1200, 470, "ERDCloud 관계선 버튼과 쇼핑몰 적용 예")
    for i, (n, k, t, e) in enumerate([("1", "01N", "없거나 한개 또는 여러개", ""), ("2", "0N", "없거나 여러개", "회원 → 주문"), ("3", "01", "없거나 한개", "주문 → 결제"), ("4", "1N", "한개 또는 여러개", "주문 → 주문상품"), ("5", "1", "오직 한개만", ""), ("6", "N", "여러개", ""), ("7", "one", "한개", "")]):
        y = 80+i*50; hot = bool(e); p.rect(40, y, 1120, 44, PALE[GREEN] if hot else "#fff", GREEN if hot else "#e5e7eb", 6)
        p.rect(56, y+7, 34, 30, "#374151", "none", 5); p.mid(73, y+28, n, 16, "#fff", True); a, b = (260, y+22), (130, y+22); p.path([b, a])
        if k == "01N": p.mark(a, b, "N"); p.path([(239, y+13), (239, y+31)], LINE, 2.2); p.o.append(f'<circle cx="229" cy="{y+22}" r="6" fill="#fff" stroke="{LINE}" stroke-width="2.2"/>')
        elif k == "one": p.path([(250, y+13), (250, y+31)], LINE, 2.2)
        else: p.mark(a, b, k)
        p.text(310, y+29, t, 17, INK, hot); p.text(720, y+29, e, 17, GREEN, True)
    p.text(40, 455, "초록색 세 가지만 알면 이 교안의 ERD를 모두 그릴 수 있다. 왼쪽 숫자는 단축키다.", 15, SUB); p.save()

    p = Pic("19-row-linkage", 1300, 470, "데이터는 이렇게 연결된다: 김하나 회원의 1번 주문")
    for x, t, k, ws, h, r in [(40, "member", BLUE, [100, 80], ["member_id", "name"], [["1", "김하나"]]), (300, "orders", PURPLE, [90, 100, 110], ["order_id", "member_id", "status"], [["1", "1", "DELIVERED"]]),
                              (680, "order_item", ORANGE, [90, 95, 95], ["order_id", "product_id", "quantity"], [["1", "1", "2"], ["1", "2", "1"]]), (1040, "product", GREEN, [100, 120], ["product_id", "name"], [["1", "기본 티셔츠"], ["2", "청바지"]])]:
        p.text(x, 106, t, 18, k, True); grid(p, x, 120, ws, h, r, k)
    p.path([(222, 168), (296, 168)], RED, 2.5, "", True); p.path([(602, 168), (676, 168)], RED, 2.5, "", True)
    p.path([(1036, 168), (964, 168)], RED, 2.5, "", True); p.path([(1036, 200), (964, 200)], RED, 2.5, "", True)
    for i, (a, b) in enumerate([("① 회원 1번이", "주문했다"), ("② 1번 주문에", "상품 2종이 담겼다"), ("③ 상품 1번은", "기본 티셔츠다")]):
        x = 40+i*415; p.rect(x, 270, 390, 100, "#f9fafb", "#d1d5db"); p.mid(x+195, 310, a, 18, INK, True); p.mid(x+195, 342, b, 18)
    p.text(40, 420, "화살표는 부모의 PK 값이 자식의 FK 값으로 쓰인 곳을 가리킨다. JOIN은 이 화살표를 따라 데이터를 모으는 것이다.", 16, SUB); p.save()

    p = Pic("20-workbench-screen", 1300, 600, "MySQL Workbench 화면 구성 (설명용 도식)")
    p.rect(40, 80, 840, 480, "#f3f4f6", D, 8, 2); p.rect(40, 80, 840, 40, D, D, 8); p.text(60, 106, "File   Edit   View   Query", 15, "#fff")
    p.rect(50, 130, 200, 420, "#fff", "#cbd5e1", 4); p.text(64, 158, "SCHEMAS", 15, INK, True)
    for i, t in enumerate(["▼ shop", "   ▼ Tables", "        address", "        cart_item", "        category", "        ..."]): p.text(64, 192+i*28, t.replace(" ", "\u00a0"), 15)
    p.rect(262, 130, 608, 40, "#e5e7eb", "#cbd5e1", 4); p.rect(272, 136, 60, 28, "#fff", "#9ca3af", 4); p.mid(302, 156, "열기", 13); p.rect(342, 136, 60, 28, "#fef3c7", ORANGE, 4)
    p.o.append(f'<polygon points="376,138 362,152 371,152 366,163 382,148 373,148" fill="{ORANGE}"/>')
    p.rect(262, 178, 608, 170, "#fff", "#cbd5e1", 4); p.text(280, 210, "USE shop;", 16, BLUE); p.text(280, 238, "SELECT * FROM member;", 16, BLUE)
    p.rect(262, 356, 608, 100, "#fff", "#cbd5e1", 4); p.text(280, 384, "member_id     email                          name", 14, INK, True); p.text(280, 412, "1                     hana@example.com     김하나", 14)
    p.rect(262, 464, 608, 86, "#fff", "#cbd5e1", 4); p.text(280, 492, "Action Output", 14, INK, True); p.o.append(f'<circle cx="288" cy="520" r="8" fill="{GREEN}"/>'); p.text(306, 525, "SELECT * FROM member          3 row(s) returned", 14)
    for x, y, n in [(230, 152, 1), (422, 150, 2), (846, 200, 3), (846, 380, 4), (846, 488, 5)]: badge(x, y, n)
    for i, (t, d) in enumerate([("데이터베이스와 테이블 목록", "SCHEMAS"), ("번개 버튼", "SQL 실행"), ("편집 창", "SQL을 입력하는 곳"), ("결과 창", "조회한 데이터"), ("실행 기록", "성공 여부와 오류 번호 확인")]):
        y = 130+i*88; badge(925, y, i+1); p.text(955, y+6, t, 18, INK, True); p.text(955, y+34, d, 15, SUB)
    p.text(40, 586, "주요 영역만 단순하게 그린 그림입니다. 버전에 따라 실제 화면과 다를 수 있습니다.", 14, SUB); p.save()

    p = Pic("21-wish-answer", 1200, 310, "찜하기를 추가한 ERD")
    p.table(60, 110, 260, "member (회원)", [("PK", "member_id", "BIGINT", 0), ("", "...", "", 0)], BLUE)
    p.table(470, 95, 280, "wish (찜)", [("PK·FK", "member_id", "BIGINT", 0), ("PK·FK", "product_id", "BIGINT", 0), ("", "created_at", "DATETIME", 0)], ORANGE)
    p.table(900, 110, 260, "product (상품)", [("PK", "product_id", "BIGINT", 0), ("", "...", "", 0)], GREEN)
    p.rel([(320, 160), (470, 160)], "1", "0N"); p.rel([(900, 160), (750, 160)], "1", "0N"); p.mid(610, 270, "둘 다 식별 관계이므로 실선으로 그린다", 16, SUB); p.save()

    p = Pic("22-table-anatomy", 1200, 460, "테이블 살펴보기: 행, 열, 기본키, 외래키")
    p.text(60, 128, "member (회원)", 18, BLUE, True); p.text(690, 128, "orders (주문)", 18, PURPLE, True)
    def sheet(x, ws, head, rows, k, keys):
        for r, row in enumerate([head]+rows):
            xx = x
            for c, (w, v) in enumerate(zip(ws, row)):
                fill = k if r == 0 else "#fef3c7" if c in keys else "#fff"
                p.rect(xx, 145+r*48, w, 48, fill, "#cbd5e1", 0, 1); p.mid(xx+w/2, 175+r*48, v, 16, "#fff" if r == 0 else INK, r == 0 or c in keys); xx += w
    sheet(60, [120, 210, 120], ["member_id", "email", "name"], [["1", "hana@example.com", "김하나"], ["2", "duri@example.com", "이두리"], ["3", "sena@example.com", "박세나"]], BLUE, (0,))
    sheet(690, [130, 140, 160], ["order_id", "member_id", "status"], [["1", "1", "DELIVERED"], ["2", "2", "PAID"], ["3", "1", "PENDING"]], PURPLE, (0, 1))
    p.path([(686, 193), (514, 193)], RED, 2.5, "", True); p.mid(600, 181, "member_id가 1인 회원", 14, RED, True)
    p.path([(120, 400), (120, 342)], ORANGE, 2, "", True); p.mid(120, 422, "기본키(PK): 한 행을 가리킨다", 15, ORANGE, True)
    p.path([(420, 400), (420, 342)], SUB, 2, "", True); p.mid(420, 422, "열(컬럼): 항목 하나", 15, SUB, True)
    p.path([(890, 400), (890, 342)], RED, 2, "", True); p.mid(890, 422, "외래키(FK): 다른 테이블의 PK를 적어 둔 값", 15, RED, True)
    p.text(520, 270, "← 가로 한 줄이 행", 14, SUB); p.save()

    p = Pic("23-key-order", 1200, 500, "새 행은 어디에 저장될까? (기본키 순서대로 저장)")
    def pages(y, title, color, vals, note, hot):
        p.text(50, y, title, 18, color, True)
        for i, pg in enumerate(vals):
            x = 50+i*235; p.rect(x, y+18, 215, 62, PALE[color], color, 6, 1.8)
            for j, v in enumerate(pg):
                h = (i, j) in hot; p.rect(x+10+j*66, y+30, 60, 38, "#fecaca" if h else "#fff", RED if h else "#cbd5e1", 5, 1.5); p.mid(x+40+j*66, y+55, v, 15, RED if h else INK, h)
        p.text(50, y+108, note, 15, SUB)
    pages(105, "순서대로 늘어나는 키 (BIGINT 자동 증가, UUID v7)", GREEN, [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"], ["10"]], "새 행 10은 맨 뒤에 붙는다. 앞의 페이지는 건드리지 않는다.", {(3, 0)})
    pages(280, "무작위 키 (UUID v4)", RED, [["0a", "1c", "3f"], ["52", "5b"], ["6d", "77"], ["9c", "b0", "e4"]], "새 행 5b가 들어갈 페이지가 이미 차 있어 둘로 나누고(52 5b / 6d 77) 끼워 넣는다.", {(1, 1)})
    p.text(50, 455, "상자 하나가 페이지(저장 단위)이다. 이해를 돕기 위해 한 페이지에 3개씩만 그렸다.", 14, SUB); p.save()

    p = Pic("24-key-choice", 1200, 600, "기본키를 고르는 순서")
    qs = [("두 테이블을 잇는\n교차 엔터티인가?", "양쪽 FK를 묶은 복합키", "예: 주문상품, 장바구니상품", ORANGE), ("저장하기 전에 여러 곳에서\n번호를 만들어야 하는가?", "UUID v7, BINARY(16)", "예: 여러 서버, 오프라인 앱", PURPLE), ("번호가 주소창이나\n외부에 보이는가?", "BIGINT + 공개용 UUID 컬럼", "예: 주문 조회 주소", BLUE)]
    for i, (q, a, e, c) in enumerate(qs):
        y = 85+i*130; p.rect(60, y, 400, 84, "#fff", LINE, 10, 2); p.mid(260, y+36, q, 17, INK, True)
        p.path([(460, y+42), (640, y+42)], c, 2.5, "", True); p.mid(550, y+30, "예", 16, c, True); p.box(640, y, 480, 84, a, c, 19, e)
        p.path([(260, y+84), (260, y+130)], LINE, 2.5, "", True); p.text(275, y+113, "아니요", 15, SUB, True)
    p.box(60, 475, 400, 84, "BIGINT 자동 증가", GREEN, 20, "이 교안의 나머지 테이블"); p.text(640, 505, "어느 쪽을 고르든 이메일처럼 중복되면 안 되는\n업무 값에는 UNIQUE를 따로 건다.", 16, INK, True); p.save()

    p = Pic("31-mysql-setup", 1300, 430, "MySQL Configurator 설정 순서")
    for i, (t, d) in enumerate([("Type and\nNetworking", "Development\nPort 3306"), ("Accounts\nand Roles", "root 비밀번호를\n정하고 적어 둔다"), ("Windows\nService", "서비스로 등록\n(기본값 그대로)"), ("Server File\nPermissions", "기본값 그대로"), ("Sample\nDatabases", "선택하지 않아도\n된다"), ("Apply\nConfiguration", "Execute를 누르고\n초록 표시를 확인")]):
        x = 40+i*208; c = GREEN if i == 5 else BLUE; p.rect(x, 90, 176, 250, "#fff", c, 10, 2); p.o.append(f'<circle cx="{x+88}" cy="122" r="18" fill="{c}"/>'); p.mid(x+88, 128, i+1, 17, "#fff", True); p.mid(x+88, 175, t, 18, INK, True); p.path([(x+16, 220), (x+160, 220)], "#e5e7eb", 1); p.mid(x+88, 262, d, 15, SUB)
        if i < 5: p.path([(x+178, 215), (x+206, 215)], LINE, 2.5, "", True)
    p.text(40, 385, "MySQL 8.4 공식 문서의 단계 이름을 따라 그린 도식이다. 버전에 따라 건너뛰거나 추가되는 화면이 있다.\n단계 이름이 같은 화면을 찾아 위의 값만 맞추고 Next를 누른다.", 15, SUB); p.save()

    p = Pic("32-draw-reading", 1200, 300, "2-5 풀이: 작가와 책, 학생과 사물함")
    p.box(40, 90, 180, 70, "작가", BLUE); p.box(400, 90, 180, 70, "책", BLUE); p.rel([(220, 125), (400, 125)], "1", "0N"); p.text(40, 200, "작가 1명은 책을 0권 이상 쓴다.\n책 1권은 반드시 작가 1명이 쓴다.", 16, SUB)
    p.box(640, 90, 180, 70, "학생", GREEN); p.box(980, 90, 180, 70, "사물함", GREEN); p.rel([(820, 125), (980, 125)], "01", "01"); p.text(640, 200, "학생 1명은 사물함을 없거나 하나 쓴다.\n사물함 1개는 쓰는 학생이 없거나 1명이다.", 16, SUB); p.save()

    p = Pic("33-draw-club", 1200, 520, "3-6, 4-10 풀이: 동아리 가입")
    p.text(40, 95, "개념 ERD (3-6)", 18, PURPLE, True)
    p.box(40, 115, 200, 70, "학생", BLUE); p.box(500, 115, 200, 70, "동아리", GREEN); p.box(960, 115, 200, 70, "교사", PURPLE); p.rel([(240, 150), (500, 150)], "0N", "0N"); p.rel([(700, 150), (960, 150)], "0N", "1"); p.mid(370, 135, "가입한다", 15, SUB); p.mid(830, 135, "지도한다", 15, SUB)
    p.path([(600, 205), (600, 235)], LINE, 3, "", True); p.text(40, 250, "논리 ERD (4-10)", 18, PURPLE, True)
    p.table(40, 275, 200, "학생", [("PK", "학생번호", "", 0), ("", "이름", "", 0)], BLUE); p.table(320, 275, 200, "가입", [("PK·FK", "학생번호", "", 1), ("PK·FK", "동아리번호", "", 1), ("", "가입일", "", 0)], ORANGE)
    p.table(620, 275, 220, "동아리", [("PK", "동아리번호", "", 0), ("FK", "교사번호", "", 0), ("", "동아리명", "", 0)], GREEN); p.table(960, 275, 200, "교사", [("PK", "교사번호", "", 0), ("", "이름", "", 0)], PURPLE)
    p.rel([(240, 325), (320, 325)], "1", "0N"); p.rel([(620, 325), (520, 325)], "1", "0N"); p.rel([(960, 325), (840, 325)], "1", "0N", DASH); p.text(40, 440, "학생번호와 동아리번호를 묶어 기본키로 쓰면 같은 동아리에 두 번 가입할 수 없다.\n지도교사는 가리키기만 하면 되므로 동아리의 일반 외래키다(비식별, 점선).", 16, SUB); p.save()

    p = Pic("34-library-answer", 1200, 370, "8-1 풀이: 작은 도서관 ERD")
    p.table(40, 90, 210, "회원 / member", [("PK", "member_id", "", 0), ("", "name", "", 0), ("UQ", "phone", "", 0)], BLUE); p.table(340, 90, 220, "대출 / loan", [("PK", "loan_id", "", 0), ("FK", "member_id", "", 1), ("FK", "copy_id", "", 1), ("", "loan_date", "", 0), ("", "due_date", "", 0), ("", "return_date", "", 0)], PURPLE)
    p.table(650, 90, 220, "소장도서 / book_copy", [("PK", "copy_id", "", 0), ("FK", "book_id", "", 1)], ORANGE); p.table(960, 90, 200, "책 / book", [("PK", "book_id", "", 0), ("", "title", "", 0), ("", "author", "", 0), ("UQ", "isbn", "", 0)], GREEN)
    p.rel([(250, 150), (340, 150)], "1", "0N", DASH); p.rel([(650, 150), (560, 150)], "1", "0N", DASH); p.rel([(960, 150), (870, 150)], "1", "0N", DASH); p.text(40, 330, "모두 비식별 관계다. 대출은 대출번호만으로, 소장도서는 소장번호만으로 구별할 수 있다.", 16, SUB); p.save()

    p = Pic("36-order-item-answer", 1200, 520, "6-5 풀이: 주문상품을 추가한 ERD")
    p.table(60, 90, 300, "회원 / member", [("PK", "member_id", "BIGINT", 0), ("", "email", "VARCHAR(100)", 0), ("", "name", "VARCHAR(50)", 0)], BLUE); p.table(60, 300, 300, "주문 / orders", [("PK", "order_id", "BIGINT", 0), ("", "ordered_at", "DATETIME", 0), ("FK", "member_id", "BIGINT", 0)], PURPLE)
    p.table(740, 90, 320, "상품 / product", [("PK", "product_id", "BIGINT", 0), ("", "name", "VARCHAR(200)", 0)], GREEN); p.table(740, 300, 320, "주문상품 / order_item", [("PK·FK", "order_id", "BIGINT", 1), ("PK·FK", "product_id", "BIGINT", 1), ("", "quantity", "INT", 0)], ORANGE)
    p.rel([(210, 208), (210, 300)], "1", "0N", DASH); p.rel([(360, 350), (740, 350)], "1", "1N"); p.rel([(900, 181), (900, 300)], "1", "0N")
    p.text(230, 262, "2번, 비식별 (6-4)", 15, SUB); p.mid(550, 335, "4번, 식별", 15, RED, True); p.text(920, 250, "2번, 식별", 15, RED, True)
    p.text(60, 455, "노란 줄의 order_id와 product_id는 직접 쓰지 않았다. 식별 관계를 그리면 열쇠와 함께 저절로 생긴다.\nERDCloud에서는 식별 관계가 파란 실선으로 보인다.", 16, SUB); p.save()

def ddl():
    def make(full):
        o = ["-- 쇼핑몰 스키마 (MySQL 8.0.16 이상)" if full else "-- ERDCloud [가져오기] 용 DDL: CHECK와 추가 인덱스를 뺀 간단한 버전", "-- tools/build.py 가 생성한 파일", ""]
        if full: o += ["CREATE DATABASE IF NOT EXISTS shop DEFAULT CHARACTER SET utf8mb4;", "USE shop;", ""]
        for t in ["member", "address", "category", "product", "cart_item", "orders", "order_item", "payment", "delivery", "review"]:
            kor, cols = T[t]; L = []
            for c, k, ty, nul, key, opt in cols: L.append(f"  {c:<15}{ty:<13}{'NULL' if nul else 'NOT NULL':<9}{opt+' ' if opt else ''}COMMENT '{k}'")
            pk = [c[0] for c in cols if c[4] in ("PK", "PF")]; L.append(f"  PRIMARY KEY ({', '.join(pk)})")
            for u in UQ.get(t, []): L.append(f"  CONSTRAINT uq_{t}_{u[0].replace('_id','') if len(u)==1 else 'item'} UNIQUE ({', '.join(u)})")
            for ch, cc, pa, pc, op in FK:
                if ch == t: L.append(f"  CONSTRAINT fk_{t}_{'parent' if pa==t else pa} FOREIGN KEY ({', '.join(cc)})\n    REFERENCES {pa} ({', '.join(pc)}){' '+op if op else ''}")
            if full:
                for n, e in CK.get(t, []): L.append(f"  CONSTRAINT ck_{t}_{n} CHECK ({e})")
            o += [f"CREATE TABLE {t} (", ",\n".join(L), f") COMMENT = '{kor}';", ""]
        if full:
            for n, t, c, why in IX: o += [f"-- {why}", f"CREATE INDEX {n} ON {t} ({c});", ""]
        return "\n".join(o)
    (ROOT/"sql/01_schema.sql").write_text(make(True), encoding="utf-8"); (ROOT/"sql/erdcloud_import.sql").write_text(make(False), encoding="utf-8")
    o = ["# 테이블 정의서", "", "> `tools/build.py`가 생성한 문서입니다. 내용을 바꾸려면 `tools/model.py`를 고친 뒤 다시 실행하세요.", ""]
    for t, (kor, cols) in T.items():
        o += [f"## {t} ({kor})", "", "| No | 컬럼명 | 논리명 | 타입 | NULL | 키 | 기본값·옵션 |", "|---:|---|---|---|:---:|---|---|"]
        o += [f"| {i} | `{c}` | {k} | {ty} | {'Y' if n else 'N'} | {KEY[key]} | {op} |" for i, (c, k, ty, n, key, op) in enumerate(cols, 1)]
        ex = [f"- FK `{', '.join(cc)}` → `{pa}({', '.join(pc)})` {op}".rstrip() for ch, cc, pa, pc, op in FK if ch == t]
        ex += [f"- UNIQUE `{', '.join(u)}`" for u in UQ.get(t, [])]+[f"- CHECK `{e}`" for _, e in CK.get(t, [])]+[f"- INDEX `{n} ({c})`: {why}" for n, tt, c, why in IX if tt == t]
        o += [""]+(ex+[""] if ex else [])
    (ROOT/"docs/테이블정의서.md").write_text("\n".join(o), encoding="utf-8"); print("sql, docs/테이블정의서.md")

if __name__ == "__main__":
    ddl(); images()
    with ThreadPoolExecutor(4) as ex: list(ex.map(Pic.render, PICS))
