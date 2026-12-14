# 论文精读助手

<div align="center">

![header](https://capsule-render.vercel.app/api?type=waving&color=0:0f172a,100:2563eb&height=280&section=header&text=%E8%AE%BA%E6%96%87%E7%B2%BE%E8%AF%BB%E5%8A%A9%E6%89%8B&fontSize=48&fontColor=ffffff&desc=Reviewer-level%20paper%20reading%20reports&descAlignY=68)

[![上游来源](https://img.shields.io/badge/基于-sodalone%2Fpaper--reading--skill-blue.svg)](https://github.com/sodalone/paper-reading-skill)
[![License](https://img.shields.io/badge/license-见来源与许可-orange.svg)](#来源与许可)
[![HTML](https://img.shields.io/badge/output-HTML-0A66C2)](#输出结构)

<p>
  <strong>一个面向多种论文类型的精读、证据审查与验证分析 Skill</strong>
</p>
<p>
  输出 <strong>自包含</strong>、<strong>主线清楚</strong>、<strong>核心内容完整</strong>、<strong>证据可追溯</strong> 的 HTML 论文阅读报告；Markdown 仅作源文件留档
</p>

</div>

> **安装（WorkBuddy）**：项目级 skill，注册名 `paper-reading-skill`；Windows 下 `bootstrap.sh` 与 `run_pipeline.sh` 已兼容虚拟环境 `Scripts/activate`；触发用 `$paper-reading-skill`。

## 来源与许可

**本项目派生自 [sodalone/paper-reading-skill](https://github.com/sodalone/paper-reading-skill)，特此致谢原作者 sodalone。** 上游提供了整套精读工作流、证据审查框架、写作规则、审稿口径、抓取流水线与验证脚本，构成本项目主体基础（按字节计约占三分之二）。

**上游许可状态**：截至本项目创建时，上游仓库根目录不含任何 `LICENSE` 文件，README 亦无许可正文，即上游未授予明确开源许可。本项目尊重原作者权利：若原作者对派生、改名或再发布有异议，请通过 Issue 联系，本项目将按其要求调整或下线。在获得上游明确授权前，本项目**不主张对上游原始内容拥有著作权**，也不声称其为原创。

**本项目新增部分**：详细版逐章精读规范与模板（`references/detailed-report-guidelines.md`、`templates/detailed_report_template.md`）；HTML 交付与公式渲染体系（`scripts/latex_to_mathml.py`、`scripts/validate_html_math.py`，及 SKILL.md 中 HTML 交付、简略版/详细版分层、Zotero 兼容规则）；中文命名适配（报告文件名改为 `{id}_精读报告.md` 等）；`requirements.txt` 中的 `latex2mathml` 依赖。

除上述新增部分外，其余文件沿用上游内容，仅作最小必要改动。本项目公开以学术与非商业分享为目的；商业使用请先自行确认与上游的权利关系。

## 功能

- 输入 arXiv 链接/ID 或本地 PDF，输出自包含 HTML 精读报告（简略版默认，详细版按需另存）。
- 按论文类型选择证据载体；核心 Claim 进入 Claim—Evidence—Verdict 表并在附录独立定位。
- 含公式报告同时产出 Zotero 离线版（MathML，无 JS/网络依赖）。

## 使用

```text
使用 $paper-reading-skill 阅读这篇论文：<arxiv链接或本地PDF>
先出简略版，再给我一份详细版逐章精读报告。
```

## 安装依赖

```bash
bash scripts/bootstrap.sh
```

## 目录结构

```text
├── SKILL.md / README.md / requirements.txt
├── agents/  examples/  references/  templates/
└── scripts/
    ├── run_pipeline.sh  bootstrap.sh  common.py
    ├── fetch_sources.py  extract_images.py  extract_references.py
    ├── prepare_workspace.py  build_report_skeleton.py
    ├── validate_*.py  latex_to_mathml.py  windows_utf8.ps1
```

详细规则见 `SKILL.md`；写作模板见 `references/`；模板见 `templates/`。
