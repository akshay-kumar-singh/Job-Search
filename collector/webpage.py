"""Reads a web page into a flat list of blocks that are easy to search:

    ("h", 2, "Age Limit as on 31/12/2026")      a heading and its level
    ("li", "Minimum Age : 21 Years")            a list item
    ("p", "Any other text")
    ("table", [["Post Name", "Total"], ...])    a table; cells that span rows or columns are repeated

Tables used only for page layout are opened up, so their contents come out as normal blocks.
Standard library only.
"""
import re
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
SILENT = {"script", "style", "noscript", "svg", "iframe", "template"}
INLINE = {"a", "b", "strong", "span", "em", "i", "u", "small", "sup", "sub", "font", "mark", "label", "abbr", "code"}
# Tags people often leave open: a new one closes the previous one, up to the given parent.
CLOSED_BY = {"li": ({"li"}, {"ul", "ol"}), "tr": ({"tr"}, {"table"}), "td": ({"td", "th"}, {"tr", "table"}),
             "th": ({"td", "th"}, {"tr", "table"}), "p": ({"p"}, {"td", "th", "li", "div", "table", "section", "article"})}


class Node:
    __slots__ = ("tag", "attrs", "kids", "up")

    def __init__(self, tag, attrs=(), up=None):
        self.tag, self.attrs, self.kids, self.up = tag, dict(attrs), [], up

    def walk(self):
        for kid in self.kids:
            if isinstance(kid, Node):
                yield kid
                yield from kid.walk()

    def nodes(self):
        return [k for k in self.kids if isinstance(k, Node)]


class _Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = self.at = Node("root")

    def handle_starttag(self, tag, attrs):
        if tag in CLOSED_BY:
            closes, stop = CLOSED_BY[tag]
            node = self.at
            while node.up and node.tag not in stop:
                if node.tag in closes:
                    self.at = node.up
                    break
                node = node.up
        node = Node(tag, attrs, self.at)
        self.at.kids.append(node)
        if tag not in VOID:
            self.at = node

    def handle_startendtag(self, tag, attrs):
        self.at.kids.append(Node(tag, attrs, self.at))

    def handle_endtag(self, tag):
        node = self.at
        while node.up and node.tag != tag:
            node = node.up
        if node.up:
            self.at = node.up

    def handle_data(self, data):
        self.at.kids.append(data)


def parse(html):
    tree = _Tree()
    tree.feed(html)
    tree.close()
    return tree.root


def short(text, most):
    """The text, cut between two words when it is longer than `most` characters."""
    text = text.strip()
    return text if len(text) <= most else re.sub(r"\W+\w*$", "", text[:most]) + "…"


def text_of(*items):
    """The visible text, one line per block element."""
    out = []

    def go(kids):
        for k in kids:
            if isinstance(k, str):
                out.append(re.sub(r"\s+", " ", k))
            elif k.tag in SILENT:
                continue
            elif k.tag == "br":
                out.append("\n")
            elif k.tag in INLINE:
                go(k.kids)
            else:
                out.append("\n")
                go(k.kids)
                out.append("\n")

    go(items)
    lines = (re.sub(r"[\s\u200b\ufeff]+", " ", line).strip() for line in "".join(out).split("\n"))
    return "\n".join(line for line in lines if line)


def table_rows(table):
    """The table's own rows, not those of tables inside its cells."""
    rows = []

    def go(node):
        for k in node.nodes():
            if k.tag == "tr":
                rows.append(k)
            elif k.tag in ("tbody", "thead", "tfoot"):
                go(k)

    go(table)
    return rows


def _span(cell, name):
    value = cell.attrs.get(name) or "1"
    return max(1, min(100, int(value))) if value.isdigit() else 1


def grid(rows):
    """Rows of cell texts. A cell that covers several rows or columns is repeated in each of them."""
    out, held = [], {}  # held: column -> [rows left, text]
    for tr in rows:
        row = []

        def take_held():
            while len(row) in held:
                left = held[len(row)]
                left[0] -= 1
                if left[0] == 0:
                    del held[len(row)]
                row.append(left[1])

        take_held()
        for cell in (k for k in tr.nodes() if k.tag in ("td", "th")):
            text, down = text_of(cell), _span(cell, "rowspan")
            for _ in range(_span(cell, "colspan")):
                if down > 1:
                    held[len(row)] = [down - 1, text]
                row.append(text)
            take_held()
        if row:
            out.append(row)
    return out


def _is_layout(cell):
    return any(k.tag == "table" or (k.tag in ("h1", "h2", "h3") and text_of(k)) for k in cell.walk())


def blocks(root):
    out = []

    def add_table(rows):
        cells = grid(rows)
        if cells:
            out.append(("table", cells))

    def go(node):
        loose = []

        def flush():
            text = text_of(*loose)
            if text:
                out.append(("p", text))
            loose.clear()

        for k in node.kids:
            if isinstance(k, str) or k.tag in INLINE or k.tag == "br":
                loose.append(k)
                continue
            flush()
            if k.tag in SILENT:
                continue
            if re.fullmatch(r"h[1-6]", k.tag):
                if text_of(k):
                    out.append(("h", int(k.tag[1]), text_of(k).replace("\n", " ")))
            elif k.tag == "li":
                if text_of(k):
                    out.append(("li", text_of(k)))
            elif k.tag == "table":
                plain = []  # consecutive data rows; layout rows in between are opened up
                for tr in table_rows(k):
                    cells = [c for c in tr.nodes() if c.tag in ("td", "th")]
                    if len(cells) > 1 and not any(_is_layout(c) for c in cells):
                        plain.append(tr)
                        continue
                    if plain and len(cells) < 2 and not any(_is_layout(c) for c in cells):
                        plain.append(tr)  # a continuation row whose other cells span down from above
                        continue
                    add_table(plain)
                    plain = []
                    for cell in cells:
                        go(cell)
                add_table(plain)
            else:
                go(k)
        flush()

    go(root)
    return out


def links(root):
    """(row or line label, link text, address) for every link, in page order."""
    out = []
    for a in root.walk():
        if a.tag != "a" or not (a.attrs.get("href") or "").startswith("http"):
            continue
        row = a.up
        while row and row.tag not in ("tr", "li", "p", "div", "root"):
            row = row.up
        label = text_of(row).split("\n")[0] if row and row.tag != "root" else ""
        out.append((label, text_of(a), a.attrs["href"]))
    return out
