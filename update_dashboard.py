"""Run python update_dashboard.py from the repository root after extracting the ZIP."""
from html.parser import HTMLParser
from pathlib import Path

class PanelFinder(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.starts = [0]
        for line in text.splitlines(keepends=True):
            self.starts.append(self.starts[-1] + len(line))
        self.divs = []
        self.target = self.span = None
    def position(self):
        line, column = self.getpos()
        return self.starts[line-1] + column
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div":
            self.divs.append((self.position(), "panel" in attrs.get("class", "").split()))
        if tag == "svg" and attrs.get("id") == "personaOntologySvg":
            self.target = next((n for n, panel in reversed(self.divs) if panel), None)
    def handle_endtag(self, tag):
        if tag == "div" and self.divs:
            start, _ = self.divs.pop()
            if self.target == start:
                self.span = start, self.position() + len("</div>")

path = Path("docs/index.html")
page = path.read_text(encoding="utf-8")
if 'id="evaluatedPersonaGraph"' not in page:
    parser = PanelFinder(page)
    parser.feed(page)
    if not parser.span:
        raise SystemExit("기존 그래프 패널을 찾을 수 없습니다. docs/index.html을 확인하세요.")
    a,b = parser.span
    panel = '<div class="panel"><h2>페르소나 온톨로지 그래프</h2><p><a href="graph.html">독립 그래프 화면에서 크게 보기</a></p><iframe id="evaluatedPersonaGraph" src="graph.html" title="Persona와 Trait의 100개 조합 평가" style="width:100%;height:780px;border:0"></iframe></div>'
    path.write_text(page[:a]+panel+page[b:],encoding="utf-8")
