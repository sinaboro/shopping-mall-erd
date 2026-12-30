r"""build_site.py - GitHub Pages 용 웹 교안을 만든다 (강사용)

    python tools/build_site.py

PDF 와 같은 원고를 같은 변환기(make_pdf.py)로 읽어
  docs/index.html          첫 화면 (과정 소개, 목차, 실습 파일, PDF)
  docs/<책>/ch00.html …    장별 읽기 화면 (왼쪽 목차, 코드 [복사] 단추, 이전/다음)
  docs/images/, docs/*.pdf 웹에서 쓰는 그림과 PDF 의 사본
을 만든다. GitHub Pages 는 main 브랜치의 /docs 폴더를 공개하도록 설정한다.

shopping-mall-erd 와 project-docs-guide 두 저장소에 같은 파일을 넣어 쓴다. 고치면 다른 쪽에도 복사한다.
원고를 고친 뒤 make_pdf.py(PDF)와 이 스크립트를 실행하고 push 하면 사이트가 바뀐다.
"""
import html, re, shutil, sys
from pathlib import Path
from urllib.parse import quote, unquote

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_pdf as M

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
REPO = M.REPO.removeprefix("github.com/")
OWNER, NAME = REPO.split("/")
SITE = f"https://{OWNER}.github.io/{NAME}/"
BLOB = f"https://github.com/{REPO}/blob/main/"
TREE = f"https://github.com/{REPO}/tree/main/"
ZIP = f"https://github.com/{REPO}/archive/refs/heads/main.zip"


# ------------------------------------------------------------------ 저장소마다 다른 것
def shop_chapters():
    """쇼핑몰 교안: 원고 + 테이블 정의서 + 전체 SQL (PDF 와 같은 차례)"""
    split = lambda md: [(m[1], m[2]) for m in re.finditer(r"^# (.+?)\n(.*?)(?=^# |\Z)", md, re.M | re.S)]
    out = [(t, M.convert(x, "w")) for t, x in split((DOCS / "교안.md").read_text(encoding="utf-8"))]
    defs = (DOCS / "테이블정의서.md").read_text(encoding="utf-8")
    out.append(("부록 D. 테이블 정의서", M.convert(defs[defs.index("## "):], "w")))
    h = f'<p>실습할 때는 <a href="{ZIP}">전체 ZIP</a> 안에 있는 <code>sql</code> 폴더의 파일을 MySQL Workbench 에서 여는 것이 편합니다.</p>'
    for f in sorted((ROOT / "sql").glob("0[1-8]_*.sql")):
        h += f'<h2>{f.name}</h2><pre class="sql">{M.sql_html(f.read_text(encoding="utf-8").strip())}</pre>'
    return out + [("부록 E. 전체 SQL", h)]


def docs_books():
    """프로젝트 문서 교안: 최소판과 전체판"""
    got = M.collect()
    return {src: M.chapters_html(src, got) for src, *_ in M.BOOKS}


if NAME == "shopping-mall-erd":
    CFG = dict(
        title="쇼핑몰로 배우는 DB 설계", logo=("쇼핑몰", "DB 설계"), icon="DB", acc="#d9661a", acc2="#1f6096",
        intro="쇼핑몰 하나를 <strong>요구사항 분석부터 ERD, 물리 설계, 테이블 생성까지</strong> 따라가며 설계하는 입문 교안입니다. 데이터베이스 설계를 처음 배우는 학생이 혼자서도 실습할 수 있습니다.",
        sub="ERDCloud · MySQL 8 · MySQL Workbench · 권장 12시간",
        hero="16-physical-erd.png", hero_cap="5장에서 완성하는 쇼핑몰 물리 ERD",
        lead="각 장은 개념 → 따라 하기 → 확인 문제 순서입니다. 풀이는 부록 C에 있습니다. 실행 결과는 모두 MySQL 8.4에서 실제로 실행해서 얻은 것입니다.",
        files=[("sql", "실습용 SQL. 00부터 번호 순서대로 사용", True), ("docs/테이블정의서.md", "테이블 10개의 컬럼과 제약조건", False), ("images", "교안 그림", True)])
    BOOKS = [dict(dir="guide", name="", lead="", pdf=ROOT / "쇼핑몰_DB설계_학습교안.pdf", chapters=shop_chapters())]
else:
    CFG = dict(
        title="작은 게시판으로 배우는 프로젝트 문서 작성", logo=("프로젝트", "문서 작성"), icon="문서", acc="#1b8a8f", acc2="#1f6096",
        intro="팀 프로젝트에서 쓰는 문서를 <strong>작은 게시판 예시를 보며 하나씩 채우는</strong> 교안입니다. 빈 양식과 작성 예시가 함께 있습니다.",
        sub="React · FastAPI 또는 Spring Boot · MySQL 기준", hero="B_ERD.png", hero_cap="교안에서 함께 보는 게시판 예시의 ERD",
        lead="최소판과 전체판 중 하나만 골라 봅니다. 예시의 팀, 날짜, 결과는 지어낸 것이고 실제 코드는 들어 있지 않습니다.",
        files=[("최소판", "설계서, README, 발표 자료 3종의 양식과 예시", True), ("양식", "전체판 빈 양식 9종", True),
               ("예시_게시판", "작은 예시 9종", True), ("예시_쇼핑몰", "큰 예시 9종", True)])
    H = docs_books()
    BOOKS = [dict(dir="mini", name="최소판", lead="프로젝트가 처음이거나 기간이 2주 안팎일 때. 문서 3종", pdf=M.BOOKS[1][1], chapters=H[M.BOOKS[1][0]]),
             dict(dir="full", name="전체판", lead="기간이 4주 이상이거나 문서도 평가할 때. 문서 9종", pdf=M.BOOKS[0][1], chapters=H[M.BOOKS[0][0]])]


# ------------------------------------------------------------------ 변환 결과(HTML)를 웹에 맞게 다듬기
USED = {}


def image(m):
    """file:///... 그림을 docs/images 로 복사하고 주소를 바꾼다"""
    src = Path(unquote(m[1].removeprefix("file:///" if re.match(r"file:///[A-Za-z]:", m[1]) else "file://")))
    assert USED.setdefault(src.name, src) == src, f"이름이 같은 그림: {src}"
    return f'src="../images/{quote(src.name)}"'


def pre(m):
    kind, body = m[1].split()[0], m[2]
    if kind == "result":
        body = re.sub(r"^<u>.*?</u>\n", "", body)
        return f'<div class="out">실행 결과</div><pre><code class="language-text">{body}</code></pre>'
    lang = "sql" if kind == "sql" else "text"
    if kind == "sql": body = re.sub(r"</?i>", "", body)      # 주석 색은 highlight.js 가 넣는다
    elif "defineConfig" in body: lang = "javascript"
    cls = "" if lang != "text" else ' class="pre-tree"'
    return f'<pre{cls}><code class="language-{lang}">{body}</code></pre>'


def web(h):
    h = re.sub(r'src="(file:[^"]+)"', image, h)
    h = re.sub(r'<pre class="([^"]+)">(.*?)</pre>', pre, h, flags=re.S)
    h = re.sub(r'<a href="http://localhost[^"]*">(.*?)</a>', r"\1", h)     # 내 컴퓨터 주소에는 링크를 걸지 않는다
    h = h.replace('<div class="doc">', '<div class="doc-ex">')
    h = re.sub(r'<img((?: style="[^"]*")?) src="([^"]+)"><figcaption>\[그림\] (.*?)</figcaption>',
               lambda m: f'<a href="{m[2]}" target="_blank"><img{m[1]} src="{m[2]}" alt="{m[3]}" loading="lazy"></a><figcaption>{m[3]}</figcaption>', h, flags=re.S)
    h = h.replace("<table", '<div class="tbl"><table').replace("</table>", "</table></div>")
    k = iter(range(1, 999))
    h = re.sub(r"<h2(?: class=pg)?>", lambda m: f'<h2 id="s{next(k)}">', h)
    assert "file:" not in h and "{{" not in h
    return h


def web_name(t):
    """'3장. …' → ch03, '부록 A. …' → appA, '부록. …' → app"""
    if m := re.match(r"(\d+)장", t): return f"ch{int(m[1]):02d}"
    return "app" + (re.match(r"부록 ?([A-Z]?)", t)[1])


def load(book):
    chs = []
    for t, h in book["chapters"]:
        h = web(h); img = re.search(r'src="\.\./images/([^"]+)"', h)
        chs.append(dict(title=t, menu=re.sub(r"^(\d+장|부록(?: [A-Z])?)\.\s*", r"\1 ", t), name=web_name(t), html=h, thumb=img and img[1]))
    assert len({c["name"] for c in chs}) == len(chs)
    book["chs"] = chs


# ------------------------------------------------------------------ 공통 틀
CSS = """
:root{--ink:#1f2328;--sub:#59636e;--line:#e3e6ea;--bg:#f7f8fa;--card:#fff;--navy:#1f2a37;--acc:ACC;--acc2:ACC2;
--note:#fff7e8;--noteline:#e8890c;--code:#f3f5f7;--out:#fbfbf3;--link:#0969da}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--ink:#e6edf3;--sub:#9da7b3;--line:#30363d;--bg:#0f141a;
--card:#161b22;--navy:#0b1017;--note:#2a2312;--noteline:#c77a12;--code:#1b222b;--out:#1d1f16;--link:#58a6ff;--acc2:ACC}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.75 "Pretendard","Malgun Gothic","Apple SD Gothic Neo",sans-serif;word-break:keep-all}
a{color:var(--link)}img{max-width:100%;height:auto}
header.top{background:var(--navy);color:#fff;position:sticky;top:0;z-index:5}
header.top .in{max-width:1180px;margin:0 auto;padding:10px 16px;display:flex;gap:10px;align-items:center}
header.top a{color:#fff;text-decoration:none}.logo{font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.logo b{color:var(--acc)}
header.top .sp{flex:1}header.top .btn{font-size:14px;border:1px solid #ffffff55;border-radius:8px;padding:4px 10px;white-space:nowrap}
.wrap{max-width:1180px;margin:0 auto;padding:0 16px}
.doc{display:grid;grid-template-columns:250px minmax(0,1fr);gap:32px;padding:24px 16px 60px;max-width:1180px;margin:0 auto}
.side{position:sticky;top:64px;align-self:start;max-height:calc(100vh - 80px);overflow:auto;font-size:14px}
.side a{display:block;padding:5px 10px;border-radius:6px;color:var(--ink);text-decoration:none;line-height:1.45}
.side a.on{background:var(--acc);color:#fff;font-weight:700}.side a:hover:not(.on){background:var(--line)}
.side .pdf{margin-top:14px;border-top:1px solid var(--line);padding-top:10px}
article{min-width:0}
article h1{font-size:28px;line-height:1.35;margin:0 0 20px;padding-bottom:12px;border-bottom:4px solid var(--acc)}
article h2{font-size:22px;margin:40px 0 12px;padding-left:10px;border-left:5px solid var(--acc2)}
article h3{font-size:18px;margin:28px 0 8px}
figure{margin:18px 0;text-align:center}.heroimg img{max-width:760px;width:100%}figure img{border:1px solid var(--line);border-radius:8px;background:#fff}
figcaption{font-size:13px;color:var(--sub);margin-top:6px}
.tbl{overflow-x:auto;margin:14px 0}table{border-collapse:collapse;width:100%;font-size:15px}
th{background:var(--navy);color:#fff;text-align:left}th,td{padding:7px 10px;border:1px solid var(--line);vertical-align:top}
blockquote.note{margin:16px 0;padding:10px 16px;background:var(--note);border-left:5px solid var(--noteline);border-radius:6px}
blockquote.note p{margin:6px 0}
code{background:var(--code);padding:1px 5px;border-radius:4px;font-family:Consolas,"D2Coding",monospace;font-size:.92em}
p.where{margin:18px 0 -8px;font-size:14px;color:var(--sub)}p.where b{color:#1d5fa8;margin-right:6px}p.where b.cmd{color:#374151}
.file,.out{display:flex;justify-content:space-between;gap:10px;align-items:center;margin:18px 0 -6px;padding:6px 12px;
background:var(--navy);color:#dfe6ee;border-radius:8px 8px 0 0;font:13px Consolas,"Malgun Gothic",monospace}
.out{background:#6b6b4e;color:#fff;width:max-content}
.file a{color:var(--acc);font-family:inherit;white-space:nowrap}.file span{overflow-wrap:anywhere}
.file+pre,.out+pre{border-top-left-radius:0;margin-top:6px}.file+pre{border-top-right-radius:0}
.out+pre{background:var(--out)}
pre{position:relative;background:var(--code);padding:34px 14px 12px;border-radius:8px;overflow-x:auto;border:1px solid var(--line)}
pre{line-height:1.55}pre code{display:block;background:none;padding:0;font-size:14px;line-height:1.55}
pre code.hljs{padding:0!important;background:none!important}
.copy{position:absolute;top:6px;right:6px;font-size:12px;padding:3px 9px;border-radius:6px;border:1px solid var(--line);
background:var(--card);color:var(--ink);cursor:pointer;opacity:.85}.copy:hover{opacity:1}.copy.ok{background:#2da44e;color:#fff;border-color:#2da44e}
.pager{display:flex;gap:12px;justify-content:space-between;margin-top:48px;padding-top:20px;border-top:1px solid var(--line)}
.pager a{flex:1;padding:12px 14px;border:1px solid var(--line);border-radius:10px;text-decoration:none;color:var(--ink);background:var(--card)}
.pager a small{display:block;color:var(--sub)}.pager .next{text-align:right}
select.jump{display:none;width:100%;font-size:16px;padding:8px;margin-bottom:12px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink)}
@media (max-width:860px){.doc{display:block;padding-top:16px}.side{display:none}select.jump{display:block}article h1{font-size:23px}
header.top .hide-s{display:none}}
.hero{background:var(--navy);color:#fff;padding:44px 0 36px}
.hero h1{font-size:38px;margin:0 0 10px;line-height:1.25}.hero h1 b{color:var(--acc)}
.hero p{margin:6px 0;color:#c9d4e0;max-width:780px}.hero p strong{color:#fff}.hero .cta{display:flex;flex-wrap:wrap;gap:10px;margin-top:22px}
.cta a{padding:11px 18px;border-radius:10px;text-decoration:none;font-weight:700}
.cta .main{background:var(--acc);color:#fff}.cta .sub{border:1px solid #ffffff66;color:#fff}
section{padding:36px 0 8px}section h2{font-size:24px;margin:0 0 6px}section .lead{color:var(--sub);margin:0 0 18px}
.toc{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:10px}
.toc a{display:flex;gap:12px;align-items:center;padding:8px;border-radius:10px;text-decoration:none;color:var(--ink);
background:var(--card);border:1px solid var(--line)}
.toc a:hover{border-color:var(--acc)}
.toc img{width:96px;height:58px;object-fit:cover;object-position:left top;border:1px solid var(--line);border-radius:6px;background:#fff;flex:none}
.toc .noimg{width:96px;height:58px;border-radius:6px;background:var(--code);flex:none}
.dl{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:10px}
.dl a{display:block;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;text-decoration:none;color:var(--ink)}
.dl a:hover{border-color:var(--acc)}.dl b{font-family:Consolas,monospace}.dl small{display:block;color:var(--sub)}
footer{padding:40px 0 50px;color:var(--sub);font-size:14px;text-align:center}
@media (max-width:600px){.hero h1{font-size:28px}.toc{grid-template-columns:1fr}}

aside{margin:16px 0;padding:10px 16px;border-left:5px solid var(--c);border-radius:6px;background:color-mix(in srgb,var(--c) 11%,var(--card))}
aside p{margin:0}aside span{color:var(--c);font-weight:700;margin-right:4px}
.key{--c:#d97f00}.tip{--c:#1e78c8}.warn{--c:#d9363e}.note{--c:#7a8691}.qa{--c:#2e8b57}
.ex{background:var(--acc2);color:#fff;font-weight:700;font-size:15px;padding:6px 12px;border-radius:8px 8px 0 0;margin:20px 0 0}
.ex+pre{margin-top:0;border-radius:0 0 8px 8px}
.pre-tree,.pre-md{white-space:pre-wrap}
.doc-ex{border:1px solid var(--line);border-left:4px solid var(--acc2);border-radius:0 0 8px 8px;background:var(--card);padding:6px 18px 12px;margin:0 0 22px}
.doc-ex h3{margin-top:16px}article h4{font-size:16px;color:var(--sub);margin:18px 0 6px}
td.lb{background:var(--code);font-weight:700}tr.blank td{height:40px}
.draw{display:grid;place-items:center;height:180px;margin:14px 0;border:2px dashed var(--line);border-radius:8px;color:var(--sub);font-size:14px}
.draw::after{content:"종이나 그림 도구에 그려 보세요"}
li.chk{list-style:none;margin-left:-20px}figure svg{background:#fff;border:1px solid var(--line);border-radius:8px;height:auto}
article h2[id],article h3[id]{scroll-margin-top:70px}.book{margin-top:28px}
.toc .noimg{display:grid;place-items:center;color:var(--sub);font-size:14px;font-weight:700}
.side b{display:block;padding:0 10px 6px;color:var(--sub);font-size:13px}
""".replace("ACC2", CFG["acc2"]).replace("ACC", CFG["acc"])

# 코드 색 구분(highlight.js)과 [복사] 단추
SCRIPT = """
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github.min.css" media="(prefers-color-scheme: light)">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github-dark.min.css" media="(prefers-color-scheme: dark)">
<script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js"></script>
<script>
document.querySelectorAll('pre code').forEach(function(el){
  if(window.hljs && !/language-(text|plaintext)/.test(el.className)){ try{ hljs.highlightElement(el); }catch(e){} }
  var b=document.createElement('button'); b.className='copy'; b.textContent='복사';
  b.onclick=function(){                       // 코드 상자의 글자를 그대로 클립보드에 복사
    navigator.clipboard.writeText(el.innerText).then(function(){
      b.textContent='복사됨'; b.classList.add('ok');
      setTimeout(function(){ b.textContent='복사'; b.classList.remove('ok'); },1500);
    });
  };
  el.parentNode.appendChild(b);
});
</script>"""

# 카카오톡 안 브라우저로 열면 바깥 브라우저로 다시 연다 (코드 복사·PDF 가 잘 안 되므로)
KAKAO = """<script>
if(/KAKAOTALK/i.test(navigator.userAgent)){location.href='kakaotalk://web/openExternal?url='+encodeURIComponent(location.href);}
</script>"""


def page(title, body, rel="", code=False, book=None):
    desc = html.escape(re.sub(r"<.*?>", "", CFG["intro"]))
    icon = quote(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'><rect width='24' height='24' rx='5' "
                 f"fill='{CFG['acc']}'/><text x='12' y='16' font-size='10' text-anchor='middle' fill='white' "
                 f"font-family='sans-serif' font-weight='bold'>{CFG['icon']}</text></svg>")
    b = book or BOOKS[0]
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{desc}">
<meta property="og:image" content="{SITE}images/{quote(CFG['hero'])}"><meta property="og:type" content="website">
<link rel="icon" href="data:image/svg+xml,{icon}">
{KAKAO}
<style>{CSS}</style></head><body>
<header class="top"><div class="in">
<a class="logo" href="{rel}index.html"><b>{CFG['logo'][0]}</b> {CFG['logo'][1]}</a><span class="sp"></span>
<a class="btn hide-s" href="{rel}{b['dir']}/ch00.html">처음부터</a>
<a class="btn" href="{rel}index.html#chapters">목차</a>
<a class="btn" href="{rel}{quote(b['pdf'].name)}" target="_blank">PDF</a>
<a class="btn" href="https://github.com/{REPO}" target="_blank">GitHub</a>
</div></header>
{body}
{SCRIPT if code else ""}
</body></html>"""


# ------------------------------------------------------------------ 장별 화면
def build_chapters(book):
    chs = book["chs"]; out = DOCS / book["dir"]; out.mkdir(exist_ok=True)
    full = f"{CFG['title']}{' - ' + book['name'] if book['name'] else ''}"
    for old in out.glob("*.html"): old.unlink()          # 이 스크립트가 만든 장별 화면만 새로 만든다
    for i, ch in enumerate(chs):
        side = f"<b>{book['name']}</b>" if book["name"] else ""
        side += "".join(f'<a href="{c["name"]}.html"{" class=on" if c is ch else ""}>{c["menu"]}</a>' for c in chs)
        side += f'<div class="pdf"><a href="../{quote(book["pdf"].name)}" target="_blank">📕 PDF 교안 (인쇄용)</a></div>'
        for o in BOOKS:
            if o is not book: side += f'<div class="pdf"><a href="../{o["dir"]}/ch00.html">{o["name"]} 교안 보기 →</a></div>'
        jump = "".join(f'<option value="{c["name"]}.html"{" selected" if c is ch else ""}>{c["menu"]}</option>' for c in chs)
        prev, nxt = chs[i - 1] if i else None, chs[i + 1] if i + 1 < len(chs) else None
        pager = f'<a href="{prev["name"]}.html"><small>← 이전</small>{prev["menu"]}</a>' if prev else "<span></span>"
        pager += (f'<a class="next" href="{nxt["name"]}.html"><small>다음 →</small>{nxt["menu"]}</a>' if nxt
                  else '<a class="next" href="../index.html"><small>처음으로 →</small>과정 첫 화면</a>')
        body = f"""<div class="doc">
<nav class="side">{side}</nav>
<article>
<select class="jump" onchange="location.href=this.value" aria-label="장 이동">{jump}</select>
<h1>{ch["title"]}</h1>
{ch["html"]}
<nav class="pager">{pager}</nav>
</article></div>
<footer>{full} · 강사 {M.AUTHOR} · <a href="https://github.com/{REPO}">GitHub</a></footer>"""
        (out / f"{ch['name']}.html").write_text(page(f"{html.unescape(ch['title'])} - {full}", body, "../", True, book), encoding="utf-8", newline="\n")
    print(f"  장별 화면: {book['dir']} {len(chs)}개")


# ------------------------------------------------------------------ 첫 화면
def build_index():
    toc = cta = pdfs = ""
    for b in BOOKS:
        items = "".join(f'<li><a href="{b["dir"]}/{c["name"]}.html">' + (f'<img src="images/{c["thumb"]}" alt="" loading="lazy">' if c["thumb"] else f'<span class="noimg">{re.match(r"[0-9]+장|부록(?: [A-Z])?", c["menu"])[0]}</span>')
                        + f'<span>{c["menu"]}</span></a></li>' for c in b["chs"])
        if b["name"]: toc += f'<h3 class="book" id="{b["dir"]}">{b["name"]}</h3><p class="lead">{b["lead"]}</p>'
        toc += f'<ol class="toc">{items}</ol>'
        cta += f'<a class="main" href="{b["dir"]}/ch00.html">{b["name"] + " 시작" if b["name"] else "0장부터 시작"} →</a>'
        pdfs += f'<a href="{quote(b["pdf"].name)}" target="_blank"><b>{b["pdf"].name}</b><small>{b["name"] or "전체"} (인쇄용)</small></a>'
    files = "".join(f'<a href="{TREE if d else BLOB}{quote(p)}" target="_blank"><b>{p}{"/" if d else ""}</b><small>{t}</small></a>' for p, t, d in CFG["files"])
    title = CFG["title"].replace(CFG["logo"][0], f"<b>{CFG['logo'][0]}</b>", 1)
    body = f"""<div class="hero"><div class="wrap">
<h1>{title}</h1>
<p>{CFG['intro']}</p><p>{CFG['sub']}</p>
<div class="cta">
{cta}
<a class="sub" href="#chapters">목차</a>
<a class="sub" href="#pdf">PDF 교안</a>
<a class="sub" href="{ZIP}">전체 받기 (ZIP)</a>
</div>
</div></div>
<div class="wrap">
<section><figure class="heroimg"><img src="images/{quote(CFG['hero'])}" alt="{CFG['hero_cap']}" loading="lazy">
<figcaption>{CFG['hero_cap']}</figcaption></figure></section>
<section id="chapters"><h2>과정 목차</h2><p class="lead">{CFG['lead']}</p>
{toc}</section>
<section id="code"><h2>실습 파일</h2><p class="lead">한 번에 받으려면 <a href="{ZIP}">전체 ZIP</a> 이 편합니다.</p>
<div class="dl">{files}</div></section>
<section id="pdf"><h2>PDF 교안</h2><p class="lead">웹 교안과 같은 내용입니다. 인쇄하거나 내려받아 볼 때 쓰세요.</p>
<div class="dl">{pdfs}</div></section>
</div>
<footer>강사 {M.AUTHOR} · <a href="https://github.com/{REPO}">GitHub 저장소</a></footer>"""
    (DOCS / "index.html").write_text(page(f"{CFG['title']} 학습 교안", body), encoding="utf-8", newline="\n")
    print("  첫 화면: index.html")


if __name__ == "__main__":
    for b in BOOKS: load(b)
    assert CFG["hero"] in USED, "첫 화면 그림이 교안에 없다"
    (DOCS / "images").mkdir(exist_ok=True)
    for src in USED.values(): shutil.copyfile(src, DOCS / "images" / src.name)
    for b in BOOKS: build_chapters(b); shutil.copyfile(b["pdf"], DOCS / b["pdf"].name)
    build_index()
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")     # Jekyll 변환 끄기
