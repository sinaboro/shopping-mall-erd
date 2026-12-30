"""docs/교안.md 를 학생 배포용 PDF 로 만든다. 사용법: python tools/make_pdf.py
Chrome 또는 Edge 필요. pdftotext 가 있으면 목차에 쪽 번호가 들어간다."""
import html, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from build import browser

AUTHOR = "김대철"          # 강사명. 비우면 표지에 빈 줄이 나온다
REPO = "github.com/sinaboro/shopping-mall-erd"            # 예: github.com/계정/저장소. 비우면 표시하지 않는다
DATE = "2026.12.30"
SHORT = "쇼핑몰 DB 설계 학습 교안"

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT/"쇼핑몰_DB설계_학습교안.pdf"
esc = lambda t: html.escape(t, False)
KINDS = {"핵심 포인트": "key", "TIP": "tip", "주의": "warn", "참고": "note", "Q&A": "qa"}

def inline(t):
    codes = []
    t = re.sub(r"`([^`]+)`", lambda m: codes.append(m[1]) or f"\0{len(codes)-1}\0", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc(t))
    t = re.sub(r"(https?://[\w./-]+)", r'<a href="\1">\1</a>', t)
    return re.sub(r"\0(\d+)\0", lambda m: f"<code>{esc(codes[int(m[1])])}</code>", t)

def table(rows):
    cells = [[c.strip() for c in r.strip()[1:-1].split("|")] for r in rows]
    al = ["center" if a[0] == a[-1] == ":" else "right" if a[-1] == ":" else "left" for a in cells[1]]
    o = "<table><thead><tr>"+"".join(f'<th style="text-align:{a}">{inline(c)}</th>' for c, a in zip(cells[0], al))+"</tr></thead><tbody>"
    for r in cells[2:]:
        blank = len(r) > 1 and not any(r[1:])
        o += f'<tr{" class=blank" if blank else ""}>'+"".join(f'<td style="text-align:{a}">{inline(c)}</td>' for c, a in zip(r, al))+"</tr>"
    return o+"</tbody></table>"

def sql_html(t): return re.sub(r"(--.*)", r"<i>\1</i>", esc(t))

def convert(md, page):
    L, o, i = md.split("\n"), [], 0
    while i < len(L):
        l = L[i]
        if l.startswith("```"):
            j = next(k for k in range(i+1, len(L)) if L[k].startswith("```")); body = "\n".join(L[i+1:j]); k = l[3:]
            if k == "result": o.append(f'<pre class="result"><u>▶ 실행 결과</u>\n{esc(body)}</pre>')
            elif k == "sql": o.append(f'<pre class="sql">{sql_html(body)}</pre>')
            else: o.append(f'<pre class="tree">{esc(body)}</pre>')
            i = j+1
        elif m := re.match(r"\*\*(예제 .+)\*\*$", l): o.append(f'<div class="ex">{inline(m[1])}</div>'); i += 1
        elif m := re.match(r"(#{2,3}) (.+?)( <!-- 새 쪽 -->)?$", l): o.append(f"<h{len(m[1])}{' class=pg' if m[3] else ''}>{inline(m[2])}</h{len(m[1])}>"); i += 1
        elif m := re.match(r"!\[(.*?)\]\((.+?)\)", l):
            wide = "logical-erd" in m[2] or "physical-erd" in m[2]
            small = ' style="width:76%"' if "concept-erd" in m[2] else ""
            fig = f'<figure><img{small} src="{(ROOT/"docs"/m[2]).resolve().as_uri()}"><figcaption>[그림] {m[1]}</figcaption></figure>'
            o.append(f'<div style="page:{page}w">{fig}</div>' if wide else fig); i += 1
        elif l.startswith("|"):
            j = i
            while j < len(L) and L[j].startswith("|"): j += 1
            o.append(table(L[i:j])); i = j
        elif m := re.match(r"> \*\*\[(.+?)\] (.+?)\*\* (.+)", l):
            o.append(f'<aside class="{KINDS[m[1]]}"><p><span>■ {esc(m[1])}</span> <b>{inline(m[2])}</b></p>{inline(m[3]).replace(" <b>Q. ", "<br><b>Q. ")}</aside>'); i += 1
        elif re.match(r"(- |\d+\. )", l):
            ol = l[0] != "-"; o.append("<ol>" if ol else '<ul class="one">' if l.startswith("- [ ]") else "<ul>")
            while i < len(L) and (m := re.match(r"\d+\. (.+)" if ol else r"- (.+)", L[i])):
                c = m[1]; chk = c.startswith("[ ] "); o.append(f'<li{" class=chk" if chk else ""}>{"☐ " if chk else ""}{inline(c[4:] if chk else c)}</li>'); i += 1
            o.append("</ol>" if ol else "</ul>")
        elif not l.strip(): i += 1
        else: o.append(f"<p{' class=keep' if re.fullmatch(r'[*][*][^*]+[*][*]', l) else ''}>{inline(l)}</p>"); i += 1
    return re.sub(r"<p>(?=[^\n]*</p>\n<(?:figure|pre|table|ol|ul|div class=\"ex\"))", '<p class="keep">', "\n".join(o))

CSS = """
*{box-sizing:border-box}body{font:9.8pt/1.65 'Malgun Gothic','Noto Sans KR','Apple SD Gothic Neo',sans-serif;color:#1a1a1a;margin:0;word-break:keep-all;overflow-wrap:break-word;-webkit-print-color-adjust:exact}
.cover{page:cover;height:296.9mm;position:relative}.top{height:118mm;background:#1f4e79;color:#fff;padding:36mm 18mm 0}.badge{display:inline-block;background:#c55a11;font-weight:700;font-size:10pt;padding:1.6mm 7mm;border-radius:1.5mm}
.top h1{font-size:28pt;margin:9mm 0 7mm;line-height:1.35}.top p{font-size:11.5pt;margin:0}.ctoc{padding:11mm 18mm 0;font-size:10pt;line-height:1.9}.ctoc b{font-size:11pt}.ctoc div{display:flex}.ctoc span{width:14.5mm;color:#c55a11}
.foot{position:absolute;left:18mm;right:18mm;bottom:18mm;display:flex;justify-content:space-between;align-items:flex-end;color:#8a8a8a;font-size:9pt;line-height:1.9}.foot b{color:#1a1a1a;font-size:10.5pt}
section{break-before:page;padding-right:.3mm}h1.ch{background:#1f4e79;color:#fff;border-left:2mm solid #c55a11;border-radius:1mm;font-size:17pt;padding:4mm 5mm;margin:0 0 6mm;line-height:1.4}
h2{color:#1f4e79;font-size:13.5pt;margin:7mm 0 2mm;line-height:1.4}h3{color:#2f6ea5;font-size:11pt;margin:5mm 0 1.5mm}h1,h2,h3{break-after:avoid}
p{margin:0 0 2.2mm;orphans:3;widows:3}.keep{break-after:avoid}ul,ol{margin:0 0 3mm;padding-left:6mm}li{margin-bottom:.8mm;break-inside:avoid}.one,h2+ul,h2+ol{break-inside:avoid}table:has(.blank){table-layout:fixed}h3.pg{break-before:page}.chk{list-style:none;margin-left:-5mm}
table{border-collapse:collapse;width:100%;margin:1.5mm 0 4mm;font-size:8.8pt;line-height:1.5}th,td{border:1px solid #c9d3de;padding:1.3mm 2mm;vertical-align:middle}th{background:#1f4e79;color:#fff}tbody tr:nth-child(even){background:#edf2f7}table,tr{break-inside:avoid}.blank{background:#fff!important}.blank td{height:10mm}
code{font-family:Consolas,'Malgun Gothic',monospace;color:#c2185b;font-size:.95em}pre{font:8.3pt/1.5 Consolas,'Malgun Gothic',monospace;margin:1.5mm 0 4mm;padding:2.5mm 3mm;white-space:pre-wrap;break-inside:avoid}
pre.sql{background:#f5f7fa;border-left:1mm solid #336791}pre.sql i{font-style:normal;color:#0a7d28}pre.tree{background:#fbfaf2;border-left:1mm solid #9aa5b1}pre.result{background:#fbfaf2;border-left:1mm solid #c5b358;font-family:'D2Coding','NanumGothicCoding','GulimChe',Consolas,monospace;font-size:8pt}pre.result u{text-decoration:none;color:#6b7280;font-family:'Malgun Gothic',sans-serif}pre.long{break-inside:auto;font-size:7.6pt;line-height:1.38}
.ex{background:#336791;color:#fff;font-weight:700;font-size:9pt;padding:1.3mm 3mm;break-after:avoid;margin-top:3mm}.ex+pre{margin-top:0}pre.sql:has(+pre.result){margin-bottom:0;break-after:avoid}pre.sql+pre.result{margin-top:.5mm}
figure{margin:3mm 0 4mm;break-inside:avoid;text-align:center}img{max-width:100%;max-height:158mm}figcaption{font-size:8.3pt;color:#6b7280;margin-top:1mm}
aside{border-left:1mm solid;padding:2.2mm 3mm;margin:3mm 0 4mm;break-inside:avoid;font-size:9.2pt}aside p{margin:0}aside span{font-weight:700;margin-right:1mm}.key{background:#fff3e3;border-color:#e58a00}.key span{color:#e58a00}.tip{background:#e6f3ff;border-color:#1e78c8}.tip span{color:#1e78c8}.warn{background:#fdeaea;border-color:#d32f2f}.warn span{color:#d32f2f}.note{background:#f0f0f0;border-color:#7a8691}.note span{color:#7a8691}.qa{background:#edf6ec;border-color:#388e3c}.qa span{color:#388e3c}
.defs table{font-size:8.5pt;margin-bottom:2mm}.defs th,.defs td{padding:.9mm 2mm}.defs h2{margin-top:5mm}.defs li{margin:0;font-size:9pt}
a{color:inherit;text-decoration:none}.toc a{display:flex;font-size:8.7pt;line-height:1;padding:1.25mm 0 1.25mm 5mm;break-inside:avoid}.toc a.c{font-weight:700;font-size:9.8pt;padding:2.2mm 0 1.4mm;break-after:avoid}.toc a i{flex:1;overflow:hidden;white-space:nowrap;margin:0 2mm;font-style:normal;color:#8a94a0;letter-spacing:1.2mm;height:1em}
"""
def page_css(name, head, extra=""):
    line = "border-{}:.5pt solid #c9d3de;vertical-align:{};padding-{}:1mm;"; f = "font:7.8pt 'Malgun Gothic',sans-serif;color:#6b7280;"
    t, b = f+line.format("bottom", "bottom", "bottom"), f+line.format("top", "top", "top"); q = lambda s: '"'+s.replace('"', "'")+'"'
    return f"@page {name}{{size:A4 {extra};margin:19mm 18mm 19mm;@top-left{{width:60%;content:{q(head)};{t}margin-bottom:3mm}}@top-right{{width:40%;content:{q(SHORT)};{t}margin-bottom:3mm}}@bottom-left{{width:40%;content:{q('강사 '+AUTHOR if AUTHOR else '학생 배포용')};{b}margin-top:3mm}}@bottom-center{{width:20%;content:counter(page);{b}margin-top:3mm}}@bottom-right{{width:40%;content:{q(REPO or ' ')};{b}margin-top:3mm}}}}\n"

def main():
    md = (ROOT/"docs/교안.md").read_text(encoding="utf-8")
    chapters = [(m[1], m[2]) for m in re.finditer(r"^# (.+?)\n(.*?)(?=^# |\Z)", md, re.M | re.S)]
    defs = (ROOT/"docs/테이블정의서.md").read_text(encoding="utf-8"); chapters.append(("부록 D. 테이블 정의서", defs[defs.index("## "):]))
    css, body, heads = CSS+"@page cover{size:A4;margin:0}\n"+page_css("toc", "목차"), "", []
    for n, (t, txt) in enumerate(chapters+[("부록 E. 전체 SQL", "")]):
        css += page_css(f"c{n}", t)+page_css(f"c{n}w", t, "landscape"); h = convert(txt, f"c{n}")
        if not txt:
            h = "<p>실습할 때는 PDF에서 복사하지 말고 함께 제공되는 <code>sql</code> 폴더의 파일을 여세요. 복사하면 줄바꿈이나 띄어쓰기가 깨질 수 있습니다.</p>"
            for f in ["01_schema.sql", "02_sample_data.sql", "03_check_queries.sql", "04_constraint_test.sql", "05_challenge_answer.sql", "06_key_experiment.sql", "07_option_answer.sql", "08_library_answer.sql"]:
                h += f'<h2>{f}</h2><pre class="sql long">{sql_html((ROOT/"sql"/f).read_text(encoding="utf-8").strip())}</pre>'
        heads.append((1, t)); heads += [(2, re.sub("<.*?>", "", x)) for x in re.findall(r"<h2>(.*?)</h2>", h)]
        body += f'<section style="page:c{n}"{' class="defs"' if "정의서" in t else ""}><h1 class="ch">{t}</h1>{h}</section>'
    k = [0]
    def anchor(m): k[0] += 1; return f'{m[1]} id="h{k[0]}"{m[2]}>'
    body = re.sub(r'(<h1|<h2)( class="ch")?>', lambda m: anchor([None, m[1], m[2] or ""]), body)
    ctoc = "".join(f"<div><span>{t.split('. ')[0]}</span>{t.split('. ', 1)[1]}</div>" for t, _ in chapters if t[0].isdigit())
    ctoc += "<div><span></span>부록&nbsp; "+" · ".join(t.split(". ", 1)[1] for lv, t in heads if lv == 1 and t.startswith("부록"))+"</div>"
    src = f"{REPO} → sql 폴더" if REPO else "교안과 함께 제공되는 sql 폴더"
    cover = f'<div class="cover"><div class="top"><div class="badge">학습 교안</div><h1>쇼핑몰로 배우는<br>DB 설계 교안</h1><p>데이터베이스 설계를 처음 배우는 학생을 위한 — 요구사항 분석부터 ERD와 물리 설계까지</p></div><div class="ctoc"><b>차례</b>{ctoc}</div><div class="foot"><div>예제 코드 : {src}<br>MySQL 8.4 기준, 모든 실행 결과는 실제 출력 · {DATE}</div><b>강사 {AUTHOR or "__________"}</b></div></div>'
    pages, norm = {}, lambda s: re.sub(r"\s", "", html.unescape(s))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        for _ in range(2):  # 1회차에서 쪽 번호를 조사하고 2회차에서 목차에 넣는다
            toc = "".join(f'<a href="#h{i}"{" class=c" if lv == 1 else ""}><span>{t}</span><i>{"." * 150}</i><span>{pages.get(i, "")}</span></a>' for i, (lv, t) in enumerate(heads, 1))
            f = Path(d)/"b.html"; f.write_text(f'<!doctype html><html lang="ko"><meta charset="utf-8"><title>{SHORT}</title><style>{css}</style>{cover}<section style="page:toc"><h1 class="ch">목차</h1><div class="toc">{toc}</div></section>{body}</html>', encoding="utf-8")
            tmp = Path(d)/"o.pdf"
            subprocess.run([browser(), "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={d}/u", "--allow-file-access-from-files", "--no-pdf-header-footer", f"--print-to-pdf={tmp}", f.as_uri()], capture_output=True, timeout=120)
            if not tmp.exists(): sys.exit("PDF 생성 실패")
            if not shutil.which("pdftotext"): print("pdftotext 가 없어 목차에 쪽 번호를 넣지 않습니다."); break
            txt = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(tmp), "-"], capture_output=True).stdout.decode("utf-8").split("\f")
            lines = [(n, norm(re.split(r"\s{3,}", x.strip())[0])) for n, pg in enumerate(txt, 1) for x in pg.split("\n") if x.strip() and ". . ." not in x and "....." not in x]; at = 0; pages = {}
            for i, (_, t) in enumerate(heads, 1):  # 문서 순서대로 앞으로만 찾는다
                for j in range(at, len(lines)):
                    if lines[j][1] == norm(t) or lines[j][1].startswith(norm(t)) and len(norm(t)) > 8: pages[i] = lines[j][0]; at = j+1; break
        shutil.copyfile(tmp, OUT)
    print(OUT.name, f"{OUT.stat().st_size//1024}KB, {len(txt)-1}쪽, 목차 누락:", [t for i, (_, t) in enumerate(heads, 1) if i not in pages])

if __name__ == "__main__": main()
