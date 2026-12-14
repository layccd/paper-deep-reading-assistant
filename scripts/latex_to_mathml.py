# -*- coding: utf-8 -*-
"""把精读报告 HTML 中的 LaTeX 公式离线转换为 MathML,生成 Zotero 可直接显示的离线版。

背景(强制纪律,见 SKILL.md §6):Zotero 内置 HTML 附件阅读器禁用 JavaScript,
MathJax / KaTeX 均无法运行;MathML 由底层 Firefox 原生支持,可离线渲染。

用法:
    python scripts/latex_to_mathml.py <输入.html> <输出.html>

依赖:
    pip install latex2mathml

退出码:
    0  转换成功且零失败、校验全部通过
    1  存在转换失败项 / 校验不通过 / 参数或依赖错误(此时不得交付)
"""
import argparse
import html as htmlmod
import re
import sys
from pathlib import Path

try:
    from latex2mathml.converter import convert as tex2mathml
except ImportError:
    sys.stderr.write("缺少依赖 latex2mathml,请先运行: pip install latex2mathml\n")
    sys.exit(1)


def normalize(tex: str) -> str:
    """把 latex2mathml 不识别的宏替换为等价形式。"""
    t = htmlmod.unescape(tex).strip()
    t = re.sub(r"\\operatorname\{([^}]*)\}", r"\\mathrm{\1}", t)
    t = re.sub(r"\\text\{([^}]*)\}", r"\\mathrm{\1}", t)
    t = t.replace(r"\,", " ").replace(r"\;", " ").replace(r"\ ", " ")
    return t


def convert_one(tex: str, display: bool, fails: list) -> str:
    t = normalize(tex)
    try:
        mml = tex2mathml(t)
        target = 'display="block"' if display else 'display="inline"'
        mml = mml.replace('display="inline"', target, 1)
        return mml
    except Exception as exc:  # 转换失败必须显式暴露,不得静默降级
        fails.append((tex, repr(exc)))
        return '<code class="math-fallback">%s</code>' % htmlmod.escape(t)


def main() -> int:
    ap = argparse.ArgumentParser(description="LaTeX → MathML(离线,兼容 Zotero 阅读器)")
    ap.add_argument("input", help="输入 HTML 报告")
    ap.add_argument("output", help="输出 HTML 报告(离线版)")
    args = ap.parse_args()

    src, dst = Path(args.input), Path(args.output)
    if not src.is_file():
        sys.stderr.write("输入文件不存在: %s\n" % src)
        return 1

    raw = src.read_text(encoding="utf-8")
    fails: list = []

    # 1) 移除 MathJax 脚本与配置(离线版不得依赖 JS/CDN)
    raw = re.sub(r"<script>\s*window\.MathJax[\s\S]*?</script>\s*", "", raw)
    raw = re.sub(
        r'<script src="https://cdn\.jsdelivr\.net/npm/mathjax@3[^"]*"[^>]*></script>\s*',
        "",
        raw,
    )
    raw = re.sub(
        r'<script[^>]*src="[^"]*(?:mathjax|katex)[^"]*"[^>]*></script>\s*',
        "",
        raw,
        flags=re.I,
    )

    # 2) 块级公式优先,再处理行内公式
    out = re.sub(r"\$\$([\s\S]+?)\$\$", lambda m: convert_one(m.group(1), True, fails), raw)
    out = re.sub(
        r"(?<!\$)\$([^\$\n]+?)\$(?!\$)",
        lambda m: convert_one(m.group(1), False, fails),
        out,
    )

    # 3) MathML 基础样式
    css = (
        "\n/* MathML: Zotero/Firefox 与浏览器通用 */\n"
        "math { font-size: 1.05em; }\n"
        'math[display="block"] { display: block; margin: 12px 0; overflow-x: auto; }\n'
        ".math-fallback { background:#fdf6ec; color:#8a5a00; padding:1px 4px; border-radius:3px; }\n"
    )
    out = out.replace("</style>", css + "</style>", 1)

    # 4) 强制校验
    problems = []
    if chr(36) in out:
        problems.append("存在未转换的 $ 分隔符(数量: %d)" % out.count(chr(36)))
    if re.search(r"mathjax|katex", out, re.I):
        problems.append("仍残留 MathJax/KaTeX 引用")
    if out.count("<math ") != out.count("</math>"):
        problems.append("MathML 标签不成对(%d 开 / %d 闭)" % (out.count("<math "), out.count("</math>")))
    if fails:
        problems.append("转换失败 %d 项" % len(fails))
    for tag in ("details", "summary", "table", "div", "p"):
        opened = len(re.findall(r"<%s[\s>]" % tag, out))
        closed = len(re.findall(r"</%s>" % tag, out))
        if opened != closed:
            problems.append("HTML 标签 <%s> 不成对(%d / %d)" % (tag, opened, closed))

    dst.write_text(out, encoding="utf-8")

    print("输出: %s" % dst)
    print("MathML 公式数: %d" % out.count("<math "))
    print("转换失败数: %d" % len(fails))
    if problems:
        print("校验失败:")
        for p in problems:
            print("  - " + p)
        for tex, err in fails[:40]:
            print("  FAIL: %s -> %s" % (tex[:100], err))
        return 1
    print("校验通过:零残留 $、零 MathJax/KaTeX 引用、MathML 标签成对、HTML 结构完整")
    return 0


if __name__ == "__main__":
    sys.exit(main())
