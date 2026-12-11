"""按顺序编码回看 Word 稿内同一来源的条目和所有引用段落，只读。"""

import argparse
from pathlib import Path
import re
from unicodedata import normalize
from xml.etree import ElementTree
from zipfile import ZipFile

WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
GROUP = re.compile(r"\[(\d+(?:\s*[-–—~～]\s*\d+)?(?:\s*[,、;]\s*\d+(?:\s*[-–—~～]\s*\d+)?)*)\]")
ENTRY = re.compile(r"^\s*\[(\d+)\]\s*")
BIBLIOGRAPHY = re.compile(r"^(?:[一二三四五六七八九十\d]+[.、]\s*)?(?:主要)?参考文献[:：]?$")


def includes_number(group, number):
    for part in re.split(r"[,、;]", group):
        ends = re.split(r"[-–—~～]", part, maxsplit=1)
        if int(ends[0]) <= number <= int(ends[-1]):
            return True
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path, help="带有参考文献标题与显式方括号编号的 .docx")
    parser.add_argument("number", type=int, help="需要回查的文献号")
    args = parser.parse_args()
    if args.number < 1:
        parser.error("文献号应为正整数")
    with ZipFile(args.document) as z:
        body = ElementTree.fromstring(z.read("word/document.xml")).find(WORD + "body")
    paragraphs = []
    for paragraph in body.iter(WORD + "p"):
        text = "".join(node.text or "" for node in paragraph.iter(WORD + "t")).strip()
        if text:
            paragraphs.append(text)

    headings = [i for i, text in enumerate(paragraphs)
                if BIBLIOGRAPHY.fullmatch(normalize("NFKC", text).replace(" ", ""))]
    if not headings:
        parser.exit(1, "未定位参考文献标题，请按原稿的栏目、脚注或文献管理器记录手工回查。\n")
    start = headings[-1]
    entries = []
    for text in paragraphs[start + 1:]:
        match = ENTRY.match(normalize("NFKC", text))
        if match and int(match[1]) == args.number:
            entries.append(text)
    for entry in entries:
        print("文末条目", entry)
    if len(entries) != 1:
        print(f"匹配到 {len(entries)} 个条目，请检查编号、自动列表或条目换段。")

    total = 0
    for index, text in enumerate(paragraphs[:start], 1):
        groups = GROUP.finditer(normalize("NFKC", text))
        if any(includes_number(match[1], args.number) for match in groups):
            total += 1
            print(f"正文段落 {index}　{text}")
    print(f"定位到 {total} 个含该显式编号的正文段落。")


if __name__ == "__main__":
    main()
