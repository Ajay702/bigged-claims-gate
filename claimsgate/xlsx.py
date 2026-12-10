"""Minimal XLSX reader (zipfile + ElementTree). Handles shared strings, inline strings,
rich-text runs and merged cells, which is all the GB register workbooks use."""
from __future__ import annotations

import html
import re
import zipfile
import xml.etree.ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
_T = "{%s}t" % NS["m"]


def col_index(ref: str) -> int:
    """'A' -> 0, 'AB' -> 27."""
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group():
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def split_ref(ref: str) -> tuple[int, int]:
    m = re.match(r"([A-Z]+)(\d+)", ref)
    return int(m.group(2)) - 1, col_index(m.group(1))


def clean(text: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or "")).replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def _sheet_paths(z: zipfile.ZipFile) -> dict[str, str]:
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = {r.get("Id"): r.get("Target") for r in rels}
    out = {}
    for s in wb.find("m:sheets", NS):
        rid = s.get("{%s}id" % NS["r"])
        t = target[rid].lstrip("/")
        out[s.get("name")] = t if t.startswith("xl/") else "xl/" + t
    return out


def read_workbook(path: str) -> dict[str, list[list[str]]]:
    """Return {sheet name: rows}, every row a list of cleaned strings, merged cells filled."""
    with zipfile.ZipFile(path) as z:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            shared = ["".join(t.text or "" for t in si.iter(_T)) for si in root.findall("m:si", NS)]
        books = {}
        for name, part in _sheet_paths(z).items():
            root = ET.fromstring(z.read(part))
            grid: dict[tuple[int, int], str] = {}
            max_r = max_c = -1
            for row in root.iter("{%s}row" % NS["m"]):
                for c in row.findall("m:c", NS):
                    r, k = split_ref(c.get("r"))
                    t = c.get("t")
                    if t == "inlineStr":
                        node = c.find("m:is", NS)
                        val = "".join(x.text or "" for x in node.iter(_T)) if node is not None else ""
                    else:
                        v = c.find("m:v", NS)
                        val = "" if v is None else (shared[int(v.text)] if t == "s" else (v.text or ""))
                    val = clean(val)
                    if val:
                        grid[(r, k)] = val
                        max_r, max_c = max(max_r, r), max(max_c, k)
            for mc in root.iter("{%s}mergeCell" % NS["m"]):
                a, b = mc.get("ref").split(":")
                (r0, c0), (r1, c1) = split_ref(a), split_ref(b)
                top = grid.get((r0, c0), "")
                for rr in range(r0, r1 + 1):
                    for cc in range(c0, c1 + 1):
                        if (rr, cc) != (r0, c0) and top:
                            grid[(rr, cc)] = top
            rows = [[grid.get((r, k), "") for k in range(max_c + 1)] for r in range(max_r + 1)]
            books[name] = rows
        return books
