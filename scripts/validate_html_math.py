#!/usr/bin/env python3
"""Validate the MathJax formula integrity and HTML structure of a generated report.

Usage:
    python3 validate_html_math.py --input "<report.html>"

Exit codes:
    0  all checks passed (or only warnings)
    1  at least one FAIL: the HTML must be regenerated before delivery
"""
import argparse
import re
import sys
from pathlib import Path


def strip_protected(text: str) -> str:
    """Remove script/style/pre/code blocks so their contents are not scanned as formulas."""
    return re.sub(
        r"<(script|style|pre|code)\b[^>]*>.*?</\1>",
        " ",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )


def extract_formulas(body: str):
    """Return (display_formulas, inline_formulas) with their source spans."""
    displays = list(re.finditer(r"\$\$(.*?)\$\$", body, flags=re.DOTALL))
    occupied = [(m.start(), m.end()) for m in displays]

    def in_display(pos: int) -> bool:
        return any(s <= pos < e for s, e in occupied)

    inlines = []
    for m in re.finditer(r"(?<!\$)\$(?!\$)((?:[^$\n]|\\\$)+?)\$(?!\$)", body):
        if not in_display(m.start()):
            inlines.append(m)
    return displays, inlines


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate MathJax formulas in an HTML report.")
    ap.add_argument("--input", required=True, help="Path to the generated HTML report.")
    ap.add_argument("--root", default=None, help="Workspace root for resolving relative image paths.")
    args = ap.parse_args()

    path = Path(args.input)
    if not path.exists():
        print(f"FAIL  file not found: {path}")
        return 1
    raw = path.read_text(encoding="utf-8")
    body = strip_protected(raw)
    fails, warns, passes = [], [], []

    def check(cond: bool, ok: str, bad: str, *, warn_only: bool = False):
        if cond:
            passes.append(ok)
        elif warn_only:
            warns.append(bad)
        else:
            fails.append(bad)

    # --- Engine / renderer presence ---
    check("MathJax" in raw, "MathJax 配置存在", "缺少 MathJax 配置", warn_only=True)
    check(
        bool(re.search(r"mathjax@3|tex-mml-chtml\.js|MathJax-script", raw, re.IGNORECASE)),
        "MathJax 3 脚本已引入",
        "未检测到 MathJax 3 CDN 脚本，公式可能无法渲染",
    )
    check(
        "inlineMath" in raw and "displayMath" in raw,
        "行内/独立公式分隔符已配置",
        "MathJax 未同时配置 inlineMath 与 displayMath",
        warn_only=True,
    )

    # --- Delimiter pairing ---
    n_display = len(re.findall(r"\$\$", body))
    check(n_display % 2 == 0, f"$$ 分隔符成对（{n_display} 个）", f"$$ 分隔符数量为奇数（{n_display}），存在未闭合公式")

    displays, inlines = extract_formulas(body)
    all_formulas = [m.group(1) for m in displays] + [m.group(1) for m in inlines]
    check(
        len(all_formulas) > 0,
        f"检测到公式 {len(all_formulas)} 处（独立 {len(displays)} / 行内 {len(inlines)}）",
        "未检测到任何公式，若论文含公式则疑为分隔符被破坏",
        warn_only=True,
    )

    # Each "$$" contributes two dollar signs, each inline pair contributes two.
    total_dollars = len(re.findall(r"(?<!\\)\$", body))
    stray_dollar = total_dollars - 2 * n_display - 2 * len(inlines)
    check(stray_dollar == 0, "无孤立 $ 符号", f"存在 {stray_dollar} 个未配对的 $ 符号")

    # --- Common compile-failure signatures ---
    for pattern, label in [
        (r"\\\[|\\\]", "混用的 \\[ / \\] 分隔符"),
        (r"\\\(|\\\)", "混用的 \\( / \\) 分隔符"),
        (r"\\tag\s*\{", "公式内出现 \\tag{}（本 skill 禁止）"),
        (r"(?i)mathjax\s*(?:error|not\s*defined)", "MathJax 错误标记"),
        (r"\bNaN\b|\\undefined\b", "NaN / undefined 残留"),
        (r"\{\{[^}]*\}\}", "未替换的 {{...}} 占位符"),
    ]:
        hits = re.findall(pattern, body)
        check(not hits, f"无{label}", f"检测到 {len(hits)} 处{label}: {hits[:3]}")

    # --- Per-formula integrity ---
    broken = []
    for idx, formula in enumerate(all_formulas, 1):
        s = formula.strip()
        if not s:
            broken.append((idx, "空公式"))
            continue
        if re.search(r"&lt;|&gt;|&amp;|&quot;", s):
            broken.append((idx, "公式内出现 HTML 实体，LaTeX 会被破坏"))
            continue
        if re.search(r"<[A-Za-z][^>]*>", s):
            broken.append((idx, "公式内混入 HTML 标签"))
            continue
        if re.search(r"[一-鿿]", s):
            broken.append((idx, "公式内混入中文字符"))
            continue
        begins = len(re.findall(r"\\begin\s*\{", s))
        ends = len(re.findall(r"\\end\s*\{", s))
        if begins != ends:
            broken.append((idx, f"LaTeX 环境未闭合（begin={begins}, end={ends}）"))
            continue
        # Note: "\ " (backslash + space) is a legitimate TeX control-space
        # command, so we do NOT flag it. The high-value corruption signals
        # (HTML entities, HTML tags, Chinese text, broken environments) are
        # checked above; over-strict backslash rules produce false positives.
    check(not broken, "所有公式通过完整性检查", f"{len(broken)} 处公式存在问题: {broken[:5]}")

    # --- Paired structural tags ---
    for tag in ("details", "summary"):
        opens = len(re.findall(rf"<{tag}\b", raw, re.IGNORECASE))
        closes = len(re.findall(rf"</{tag}>", raw, re.IGNORECASE))
        check(opens == closes, f"<{tag}> 标签成对（{opens}）", f"<{tag}> 标签不成对（open={opens}, close={closes}）")

    orig = len(re.findall(r'class="doc-box original"', raw))
    anno = len(re.findall(r'class="doc-box annotated"', raw))
    check(orig == anno, f"原文框与译文框数量一致（{orig} 对）", f"原文框 {orig} 与译文框 {anno} 数量不一致")

    ann_spans = len(re.findall(r'class="anno"', raw))
    check(orig == 0 or ann_spans > 0, f"特殊注解标记存在（{ann_spans}）", "使用对照框但未发现 anno 注解标记")

    # --- Formula reference tooltips ---
    refs = len(re.findall(r'class="[^"]*\bformula-ref\b[^"]*"', raw))
    popups = len(re.findall(r'class="[^"]*\bformula-popup\b[^"]*"', raw))
    check(refs == popups, f"公式引用浮层成对（{refs}）", f"公式引用 {refs} 个、浮层 {popups} 个，数量不一致")
    popup_bodies = re.findall(r'class="[^"]*\bformula-popup\b[^"]*"[^>]*>([\s\S]*?)</span>', raw)
    empty_popups = [i for i, body in enumerate(popup_bodies, 1) if "$" not in body and "<math" not in body]
    check(not empty_popups, f"公式引用浮层均含公式（{len(popup_bodies)}）", f"以下浮层缺少公式: {empty_popups}")

    # --- Image paths ---
    root = Path(args.root) if args.root else path.parent
    imgs = re.findall(r'<img[^>]+src="([^"]+)"', raw, re.IGNORECASE)
    missing = [i for i in imgs if not (root / i).exists() and not i.startswith(("http://", "https://", "data:"))]
    check(not missing, f"图片路径全部可用（{len(imgs)} 幅）", f"图片路径缺失: {missing}")

    # --- Report ---
    print(f"HTML math validation: {path}")
    print(f"  PASS {len(passes)} | WARN {len(warns)} | FAIL {len(fails)}")
    for line in passes:
        print(f"  PASS  {line}")
    for line in warns:
        print(f"  WARN  {line}")
    for line in fails:
        print(f"  FAIL  {line}")
    if fails:
        print("结论：HTML 未通过公式校验，必须修复生成源并重新生成后再交付。")
        return 1
    print("结论：HTML 公式校验通过，可以交付。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
