# HaluCatch / 捕幻

<p align="center">
  <a href="README.md">
    <img src="https://img.shields.io/badge/语言-中文-slategray?style=for-the-badge" alt="中文">
  </a>
  <a href="README.en.md">
    <img src="https://img.shields.io/badge/Language-English-blue?style=for-the-badge" alt="English">
  </a>
</p>

AI Skill **execution reliability auditor**. Evaluates whether a Skill produces trustworthy, reproducible, and business-sound results when executed by an AI.

> **Halu** = Hallucination | **Catch** = Detect

---

## Motivation

When AI executes a Skill, the most common failure isn't "can't do" — it's **"thinks it did it but got it wrong"**. Three root causes:

1. **Unstable foundation** — hardcoded data paths, unvalidated formats, no skeleton script
2. **Ambiguous rules** — natural-language business logic open to multiple interpretations
3. **Missing guardrails** — AI confidently delivers wrong conclusions with no way to tell

HaluCatch scans a Skill package and rates it across five dimensions: Foundation, Code, Rules, Guardrails, and Complexity.

---

## Execution Flow

```mermaid
flowchart TD
  A["User invokes HaluCatch"] --> B{"Path exists?"}
  B -->|No| C["Exit with error"]
  B -->|Yes| D{"Mode?"}
  D -->|validate| E["L1: --validate scan"]
  E --> F["File listing → done"]
  D -->|Standard audit| G["L1: Get file listing"]
  G --> H{"Phase 0: Classify"}
  H -->|Code-Engineered| I["L2: Five-dimension audit<br/>(Foundation/Code/Rules/Guardrails/Complexity)"]
  H -->|Methodology| J["L2: Methodology + Guardrails"]
  H -->|Uncertain| K["Ask user"]
  K --> H
  I --> N["Phase 3: Three report versions → file"]
  J --> N
  N --> O{"Phase 4: Fix?"}
  O -->|Yes| P["Generate fix plan"]
  O -->|No| Q["Done"]
  P --> R{"User choice?"}
  R -->|Execute| S["AI applies fix"]
  R -->|Skip| Q
  R -->|Suggest| P
  S -.->|Re-audit| A
```

> For the full decision tree, see the [online flowchart](https://codermoray.github.io/HaluCatch/decision-flowchart.html) or the [SKILL.md](SKILL.md) appendix.

---

## Quick Start

Two ways to invoke, same engine under the hood:

### In-Conversation (Recommended)

Just tell the AI the target Skill path. It runs the script, performs the audit, and generates reports:

```
Please audit this Skill with HaluCatch: /path/to/target-skill
```

After completion, three reports are written (default directory `halucatch/reports/`, overridable via `--output-dir`):

```
reports/
├── HaluCatch-report-v1.8.8-2026-07-19.md          ← Technical (engineers)
├── HaluCatch-report-v1.8.8-2026-07-19-标准版.md     ← Plain language (business)
└── HaluCatch-report-v1.8.8-2026-07-19-行动版.md     ← Fix guide (next AI session)
```

*The `-标准版` / `-行动版` filename suffixes stay in Chinese regardless of report language.*

| Version | Audience | Content |
|---------|----------|---------|
| Technical | Engineers | Per-item findings + scores + fix suggestions |
| Plain language | Business | Jargon-free paraphrasing |
| Action | Next AI session | Fix instructions + validation checklist |

**Example — auditing a Code-Engineered Skill:**

```
Please audit ~/.workbuddy/skills/xlsx with HaluCatch
```
→ Found: string concatenation for paths, write mode without overwrite warning, unprotected division. Rating: Foundation 🟢 Solid, Code 🟠 Risky, Guardrails 🟡 Gaps.

**Example — auditing a Methodology Skill:**

```
Please audit ~/.workbuddy/skills/find-skills with HaluCatch
```
→ Found: well-structured steps, good branching signals (13 checklist items / 7 icons). Rating: Methodology 🟢 Reliable, Guardrails 🟡 Gaps 3/5.

> `find-skills` is a Skill discovery tool from the ecosystem — see [vercel-labs/skills](https://github.com/vercel-labs/skills).

After the audit, the AI asks whether to apply fixes (Execute / Skip / Suggest) — see the [online flowchart](https://codermoray.github.io/HaluCatch/decision-flowchart.html).

---

## File Structure

```
HaluCatch/
├── README.md / README.en.md    ← Project overview (zh-CN / EN)
├── config.yaml                 ← AI execution config (default language etc.)
├── manifest.json · pyproject.toml · cliff.toml
├── halucatch/                  ← Shippable Skill directory
│   ├── SKILL.md                ← Workflow instructions (AI reads)
│   ├── FAQ.md
│   ├── halucatch_core.py       ← Backward-compatible entry (~20 lines, imports halucatch package)
│   ├── halucatch/              ← Core package (14 .py files, zero dependencies)
│   │   ├── __init__.py         ← Version only
│   │   ├── __main__.py         ← python -m halucatch entry
│   │   ├── .halucatch_config.yaml ← Package-level default language
│   │   ├── config.py           ← MESSAGES (zh-CN/en) + locale detection
│   │   ├── scanner.py          ← File scanning + version extraction
│   │   ├── classifier.py       ← Skill type classification
│   │   ├── evaluators/         ← Five-dimension assessment + methodology
│   │   │   ├── foundation.py   ← Foundation (paths/validation/dependencies)
│   │   │   ├── code_risks.py   ← Code risk scanning (multi-language)
│   │   │   ├── rules.py        ← Rules (definitions/boundaries/fuzzy)
│   │   │   ├── guardrails.py   ← Guardrails (11 items; 8 for tool/methodology)
│   │   │   ├── complexity.py   ← Complexity (11 weighted indicators /10)
│   │   │   └── methodology.py  ← Methodology (used for Methodology-type)
│   │   ├── reporter.py         ← Three-version report generator
│   │   └── cli.py              ← CLI entry + flow orchestration
│   └── reports/                ← Default report output directory
├── scripts/                    ← Release/build scripts
│   ├── release.sh · bump-version.sh · generate-changelog.sh · sync-version.sh
│   ├── build-skillhub.sh · build-clawhub.sh · build-agentskills.sh
│   ├── check-file-size.sh · lint-paths.sh · inject-frontmatter.sh
│   └── build-standalone.py · pre-push
├── docs/                       ← Website source (FAQ / CHANGELOG / flowchart / en / blogs)
├── web/                        ← Website build output (incl. report previews)
├── outputs/                    ← Build outputs
└── tests/
    ├── __init__.py
    └── test_halucatch.py       ← 36 unit tests
```

---

## Multi-Language Support

HaluCatch supports Simplified Chinese and English output, auto-switching based on user language:

```bash
# Auto-detect (default, recommended)
python3 halucatch_core.py --skill-dir /path/to/skill

# Force Chinese output
python3 halucatch_core.py --skill-dir /path/to/skill --lang zh-CN

# Force English output
python3 halucatch_core.py --skill-dir /path/to/skill --lang en
```

**For AI usage**: The AI detects user language from `<response_language>` and automatically passes the `--lang` parameter. No manual configuration needed. See [halucatch/SKILL.md](halucatch/SKILL.md) for the AI Execution Guide.

---

## Five-Dimension Audit Framework

| Dimension | What it checks | Method |
|-----------|---------------|--------|
| 🏗️ **Foundation** | Data pipeline stability (.py / paths / validate) | Script scan |
| 🤖 **Code** | Code quality risks (path joins, silent overwrite, missing timeout, div-by-zero) | Script scan |
| 📝 **Rules** | Business logic ambiguity (mappings, boundaries, defaults) | AI judgment |
| 🛡️ **Guardrails** | Interpretation guardrails (prohibitions, frameworks, self-checks, error reporting, output determinism) | AI judgment + script scan |
| 📐 **Complexity** | Structural maintainability (heading depth / reference chains / redundancy / tables / instruction density; lower = better) | Script scan |

Foundation/Code/Complexity are hard script scans and trustworthy; Rules/Guardrails depend on how well the Skill documents itself — treat AI-judged items as a reference, not a verdict.

> **Language-agnostic design**: Methodology and guardrail checks don't use keyword regex.
> Instead, structural signal density (checklist rows, warning icon count, table count,
> negation-word frequency) evaluates branching coverage and guardrail completeness across
> languages. Both Chinese "如果…则…" and English "REJECT IMMEDIATELY IF" are correctly detected.

> **Tiered guardrails**: Guardrail checks are tiered by Skill type — Analysis-type Code-Engineered
> Skills get all **11 items** (output format / prohibitions / self-check / confidence / data source /
> error fallback / timeliness / assumptions / error reporting / confirmation before action /
> output determinism); Tool-type and Methodology Skills skip confidence / data source / timeliness
> and get **8 core items**. This avoids false positives from checking irrelevant "data source /
> timeliness" criteria on tool-library Skills like xlsx/pptx.

---

## Competitive Landscape

Only four tools exist in the Skill auditing space, each with a different angle:

| | HaluCatch | skill-vetter | SkillGuard | skill-sharpener |
|---|---|---|---|---|
| Focus | **Execution reliability (eng)** | Security audit (red team) | Full lifecycle guard | Copy quality (best practices) |
| What | Data pipeline / code risks / business rules / guardrails | Malicious behavior / permissions / source trust | Pre-install + pre-publish + post-install checks | Trigger quality / structure / conciseness |
| Method | Script baseline + AI semantics | Pure AI per-protocol check | AI + rule engine | Pure AI per-checklist scoring |
| Output | 3 reports + fix plan + loop | SAFE/CAUTION/REJECT verdict | Risk report + auto-fix | Optimization suggestions |
| Language | ✅ CN/EN/JP/spreadsheets | ✅ EN primarily | ✅ CN + EN | 🟡 AI-dependent |
| Fix loop | ✅ Action report + validation checklist | ❌ | ✅ Auto-fix included | ❌ |
| skills.sh | — | **19.6K** | ❌ Not listed | ❌ Not listed |
| Ratings | — | ★3.690 (clawhub) | v4.2.0 (skillhub) | ★3.607 (clawhub) |

**What makes HaluCatch unique**:
1. **Only tool with a skeleton script** — `halucatch_core.py` provides reproducible baseline checks, independent of AI subjectivity
2. **Only tool with a fix loop** — three report versions + Phase 4 fix decisions + validation checklist, forming a complete "find → fix → verify" pipeline
3. **Only language-agnostic tool** — structural signals (checklists, icons, tables, negation density) replace language-specific keyword matching
4. **Only tiered guardrails** — automatically adjusts check scope by Skill type (analysis / tool / methodology), preventing false alarms
5. **Blue ocean** — among skills.sh top 287, skill-vetter is the only Skill auditing tool listed (19.6K). The execution reliability niche has no competition.

---

## Development

```bash
git clone https://github.com/CoderMoray/HaluCatch.git
cd HaluCatch
# Edit SKILL.md or halucatch_core.py
git commit -m "your change"
git push
```

### Engine Debugging

`halucatch_core.py` is the low-level engine — call it directly for debugging:

```bash
# Backward-compatible entry
python3 halucatch_core.py --skill-dir /path/to/skill               # Full audit (auto-detect language)
python3 halucatch_core.py --skill-dir /path/to/skill --validate    # Scan only
python3 halucatch_core.py --skill-dir /path/to/skill --lang en      # Force English output

# Package mode (equivalent)
python3 -m halucatch --skill-dir /path/to/skill
```

> For daily use, invoke via AI Skill — no need to run the script manually.

---

## Testing

```bash
pytest tests/ -v    # 36 tests, all passing
# Or run directly
python3 tests/test_halucatch.py
```

Battle-tested on 10 Skills of different types (guardrail denominators evolve with releases — re-run to confirm current scores):

| Skill | Type |
|-------|------|
| find-skills / agent-browser / edgeone-deploy | Methodology |
| xlsx / pptx | Tool |
| skill-sharpener (ClawHub) / data-validation | Analysis |
| neodata-financial-search / HaluCatch (self-audit) | Code-Engineered |

---

## FAQ

**Q: Does HaluCatch need internet access?**
A: No. Fully offline — it only scans local SKILL.md and .py files.

**Q: My Skill has no .py file. Can I still use HaluCatch?**
A: Yes. HaluCatch automatically classifies it as "Methodology" and skips Foundation/Code checks, evaluating only Methodology and Guardrails.

**Q: The report says "Guardrails Weak" — how do I fix it?**
A: Check the `-action.md` report in the same directory — it contains specific fix instructions and a validation checklist.

**Q: Why do Tool-type Skills score lower on Guardrails than Analysis-type?**
A: Guardrail checks are tiered — Analysis-type Code-Engineered Skills get all 11 items, while Tool-type and Methodology Skills skip confidence/data source/timeliness and get 8 core items. Different denominators mean scores can't be compared directly.

**Q: Can HaluCatch auto-fix the issues it finds?**
A: No. HaluCatch is a diagnostic tool, not an auto-fix tool. The action report provides fix guidance, but fixes must be applied manually (by you or an AI).

**Q: Can I audit multiple Skills at once?**
A: Not supported in the current version. Run them one at a time — batch mode is on the roadmap.

**Q: "It froze on network issues" — is that HaluCatch?**
A: No. HaluCatch is fully local and makes no network requests. If execution hangs, it's likely an AI session timeout or a very large target directory causing slow scanning.

**Q: How do I get started quickly?**
A: 3 steps — 1. Run an audit and check the plain-language report for issues; 2. Open the action report and fix items one by one; 3. Re-audit to verify improvements.

**Q: What if I hit a file encoding error?**
A: HaluCatch reads files as UTF-8. Non-UTF-8 encodings (like GBK) are preserved with escape markers — data is never silently dropped.

**Q: How does the "Phase 4 fix loop" work?**
A: After the audit, choose "Execute fix" to send the plan to AI for implementation, then re-audit. Or choose "I have a better idea" to describe your approach and regenerate the plan.

---

## License

MIT
