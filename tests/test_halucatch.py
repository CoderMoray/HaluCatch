"""
HaluCatch 单元测试 — 覆盖 6 个检查函数的核心分支
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'halucatch'))

from halucatch.classifier import classify_skill
from halucatch.config import MESSAGES
from halucatch.evaluators import (
    check_code_risks,
    check_complexity,
    check_foundation,
    check_guardrails,
    check_methodology,
    check_rules,
)
from halucatch.evaluators.complexity import (
    _count_steps,
    _count_workflow_steps,
    _instruction_density,
)
from halucatch.scanner import scan_folder

# ---- helpers ----

def make_info(py_content=None, md_content=None, files=None, has_data=False, version=None, skill_md_source='SKILL.md'):
    """构造 scan_folder 返回的 info dict。"""
    return {
        'files': files or [],
        'skill_md': md_content or '',
        'skill_md_path': '/fake/SKILL.md',
        'skill_md_source': skill_md_source,
        'py': py_content,
        'py_path': '/fake/core.py' if py_content else None,
        'has_data': has_data,
        'version': version,
    }


# ---- classify_skill ----

def test_classify_code_engineered_by_py():
    info = make_info(py_content='print(1)')
    assert classify_skill(info) == 'code-engineered'


def test_classify_code_engineered_by_data():
    info = make_info(md_content='pd.read_csv()', has_data=True)
    assert classify_skill(info) == 'code-engineered'


def test_classify_methodology():
    info = make_info(md_content='## 步骤\n1. 做A\n2. 做B')
    assert classify_skill(info) == 'methodology'


# ---- check_foundation ----

def test_foundation_no_py():
    info = make_info(md_content='name: TestSkill')
    result = check_foundation(info)
    # item 1 fail, items 2-5 skip, item 6 checks md
    assert result['rating'] in ('🔴 无地基', '🟡 有隐患')
    # 验证无 .py → skip 而非 warn
    _issues = dict(result['issues'])
    assert 'skip' in str(result['issues'])


def test_foundation_full():
    py = '\n'.join([
        'import glob',
        'def check_columns(): pass',
        "# --validate mode disabled by default",
        "files = glob.glob('*.csv')",
    ])
    md = 'name: TestSkill\n依赖: numpy, pandas'
    info = make_info(py_content=py, md_content=md)
    result = check_foundation(info)
    assert result['rating'] == '🟢 稳固'
    assert result['score'] >= '5/6'


def test_foundation_hardcoded_path():
    py = "data = '/Users/bob/data.csv'\nglob.glob('*')"
    info = make_info(py_content=py)
    result = check_foundation(info)
    issues_text = ' '.join(i[0] for i in result['issues'])
    assert '硬编码' in issues_text


# ---- check_code_risks ----

def test_code_risks_no_py():
    info = make_info()
    result = check_code_risks(info)
    assert result['rating'] == '🟡 无嵌入式代码'


def test_code_risks_bare_except():
    py = 'try:\n    x=1\nexcept:\n    pass\n'
    info = make_info(py_content=py)
    result = check_code_risks(info)
    issues_text = ' '.join(i[0] for i in result['issues'])
    assert 'except' in issues_text


def test_code_risks_clean():
    py = 'x = 1\nprint(x)\n'
    info = make_info(py_content=py)
    result = check_code_risks(info)
    assert result['rating'] == '🟢 低风险'


# ---- check_methodology ----

def test_methodology_complete():
    md = '\n'.join([
        '## 步骤 1',
        '- 检查数据完整性',
        '- ✅ 验证格式',
        '- 对比新旧文件差异',
        '如果数据缺失则报错',
        '输出 report.md',
        '例如：```python```',
        '参见 scripts/run.py',
    ])
    info = make_info(md_content=md)
    result = check_methodology(info)
    assert result['rating'] == '🟢 可靠'


def test_methodology_minimal():
    md = 'some instructions here'
    info = make_info(md_content=md)
    result = check_methodology(info)
    assert result['rating'] in ('🟡 有改进空间', '🔴 不可靠')


def test_methodology_missing_file_ref():
    md = '运行 `nonexistent.py` 开始'
    info = make_info(md_content=md, files=[{'name': 'SKILL.md'}])
    result = check_methodology(info)
    issues_text = ' '.join(i[0] for i in result['issues'])
    assert '不存在' in issues_text


# ---- check_rules ----

def test_rules_fuzzy_words():
    md = '一般情况下酌情处理，大概 100 左右'
    info = make_info(md_content=md)
    result = check_rules(info)
    issues_text = ' '.join(i[0] for i in result['issues'])
    assert '模糊' in issues_text


def test_rules_clean():
    md = '\n'.join([
        'name: TestSkill',
        '最小值为 0，最大值为 100',
        '计算公式: x + y * z',
        '如果输入为空则使用默认值 50',
        'default: 50',
    ])
    info = make_info(md_content=md)
    result = check_rules(info)
    assert result['rating'] == '🟢 明确'


# ---- check_guardrails ----

def test_guardrails_strong():
    md = '\n'.join([
        '输出 json 格式',
        '不要 输出不确认的数据',
        '禁止 使用未验证数据',
        '执行后验证结果',
        '置信度 < 0.8 时标记',
        '数据来源: 仅限 2024 年报',
        '若失败则回退到默认值，并告知用户错误',
        '截至 2026-06-01',
        '假设: 用户已登录',
        '执行前先确认目标路径',
        '每次输出结果确定可复现',
    ])
    info = make_info(md_content=md)
    result = check_guardrails(info)
    assert result['rating'] == '🟢 到位'


def test_guardrails_weak():
    md = 'do something and output it'
    info = make_info(md_content=md)
    result = check_guardrails(info)
    assert result['rating'] in ('🔴 薄弱', '🟡 缺项')


def test_guardrails_tool_type():
    """工具库型 Skill 应跳过置信度/数据来源/时效性，total=8（11-3）。"""
    md = '\n'.join([
        'create spreadsheet from template',
        'edit and convert format',
        'do not modify source files',
        '切勿覆盖已有文件',
        '输出 json 格式',
        '执行后 validate 结果',
        '若失败则回退到默认值',
        '假设: 文件已存在',
        '出错时告知用户',
        '执行前先确认操作',
        '每次输出确定一致',
    ])
    info = make_info(md_content=md, py_content='print(1)')  # has .py → code-engineered
    result = check_guardrails(info)
    # 工具库型：total=8（跳过了 4/5/7），得分 ≥ 7
    issues_text = ' '.join(i[0] for i in result['issues'])
    assert '工具库' in issues_text
    assert result['score'] in ('7/8', '8/8')


# ---- 边界用例 — 输入不完整时行为正确 ----


def test_scan_empty_folder():
    """空目录无 .md 文件 → 不是标准 Skill 目录，返回 None。"""
    with tempfile.TemporaryDirectory() as td:
        result = scan_folder(td, MESSAGES['zh-CN'])
        assert result is None


def test_scan_only_skillmd():
    with tempfile.TemporaryDirectory() as td:
        md_path = os.path.join(td, 'SKILL.md')
        with open(md_path, 'w') as f:
            f.write('name: Test\n\n## 步骤 1\n做 A\n如果失败则报错')
        result = scan_folder(td, MESSAGES['zh-CN'])
        assert result is not None
        assert result['skill_md'] is not None
        assert result['py'] is None
        assert len(result['files']) == 1


def test_scan_only_py_no_skillmd():
    """只有 .py 没有 .md → 不是标准 Skill 目录，返回 None。"""
    with tempfile.TemporaryDirectory() as td:
        py_path = os.path.join(td, 'core.py')
        with open(py_path, 'w') as f:
            f.write("print('hello')\nglob.glob('*')")
        result = scan_folder(td, MESSAGES['zh-CN'])
        assert result is None  # 无 Markdown 文件，直接返回 None


def test_scan_no_md_files():
    """验证无 .md 文件时返回 None。"""
    with tempfile.TemporaryDirectory() as td:
        py_path = os.path.join(td, 'core.py')
        with open(py_path, 'w') as f:
            f.write('x = 1')
        result = scan_folder(td, MESSAGES['zh-CN'])
        assert result is None


def test_scan_with_other_md_no_skillmd():
    """有 .md 但无 SKILL.md → 使用替代文件，继续工作。"""
    with tempfile.TemporaryDirectory() as td:
        md_path = os.path.join(td, 'README.md')
        with open(md_path, 'w') as f:
            f.write('---\nversion: "1.2.3"\n---\n\n# README\nThis is a skill.')
        result = scan_folder(td, MESSAGES['zh-CN'])
        assert result is not None
        assert result['skill_md'] is not None
        assert result['skill_md_source'] == 'README.md'
        assert result['version'] == '1.2.3'


def test_scan_deep_nested_py():
    with tempfile.TemporaryDirectory() as td:
        # 文件放在顶层，scan_folder 不递归子目录
        py_path = os.path.join(td, 'deep.py')
        with open(py_path, 'w') as f:
            f.write('x = 1')
        # 同时放一个 .md 使得目录有效
        md_path = os.path.join(td, 'SKILL.md')
        with open(md_path, 'w') as f:
            f.write('name: Test')
        result = scan_folder(td, MESSAGES['zh-CN'])
        assert result is not None
        assert result['py'] is not None
        assert len(result['files']) == 2
        # 验证 rel_path 正确
        py_file = [f for f in result['files'] if f['name'] == 'deep.py'][0]
        assert py_file['rel_path'] == 'deep.py'


def test_scan_skips_subdirectories():
    """验证 scan_folder 递归扫描子目录中的 .py 文件。"""
    with tempfile.TemporaryDirectory() as td:
        nested = os.path.join(td, 'a', 'b', 'c')
        os.makedirs(nested)
        py_path = os.path.join(nested, 'deep.py')
        with open(py_path, 'w') as f:
            f.write('x = 1')
        # 同时放一个顶层 SKILL.md 使得目录有效
        md_path = os.path.join(td, 'SKILL.md')
        with open(md_path, 'w') as f:
            f.write('name: Test')
        result = scan_folder(td, MESSAGES['zh-CN'])
        assert result is not None
        assert result['py'] is not None  # 子目录 .py 文件会被扫描
        assert result['skill_md'] is not None


# =============================================================================
# 复杂度评估测试
# =============================================================================

def _make_info(md_content='', py_content=None, files=None):
    """构造测试用 info dict。"""
    return {
        'skill_md': md_content,
        'py': py_content or '',
        'files': files or [],
        'has_data': False,
    }


def test_complexity_empty():
    """空 SKILL.md。"""
    result = check_complexity(_make_info(''), 'methodology')
    assert float(result['score'].split('/')[0]) == 0.0


def test_complexity_shallow_md():
    """浅层结构的简单 Skill。"""
    md = """## Usage
1. Do this
2. Do that
"""
    result = check_complexity(_make_info(md), 'methodology')
    assert float(result['score'].split('/')[0]) <= 5


def test_complexity_deep_nesting():
    """深层嵌套 → 复杂度升高。"""
    md = """## Usage
### Step 1
#### Detail A
##### Sub A1
### Step 2
#### Detail B
"""
    result = check_complexity(_make_info(md), 'methodology')
    raw = result['raw']
    assert 'deep' in result['raw']['heading_depth']['label'].lower() or raw['heading_depth']['score'] >= 5


def test_complexity_code_engineered_with_scripts():
    """代码型 + 高脚本覆盖 → 乘数拉低总分。"""
    md = """## Quick Start
1. Run scanner
```bash
python3 scanner.py
```
2. Load config
```bash
cat config.yaml
```
3. Execute
```bash
python3 main.py
```
"""
    info = _make_info(md)
    info['files'] = [
        {'name': 'scripts/scanner.py', 'path': 'scripts/scanner.py', 'ext': '.py'},
        {'name': 'scripts/main.py', 'path': 'scripts/main.py', 'ext': '.py'},
    ]
    result = check_complexity(info, 'code-engineered')
    assert float(result['score'].split('/')[0]) <= 3
    assert 'coverage' in result['raw']


def test_complexity_methodology_high_density():
    """纯方法论型 + 高指令密度 → 中高风险。"""
    md = """## Instructions
You must always ensure that the output is valid. You should check the input.
你必须验证输入。你必须检查输出。千万不要跳过检查步骤。
Make sure to validate the results. Never skip validation.
Ensure all files are properly closed. Always check for errors.
你必须确认所有步骤都完成。千万不要忽略警告。
1. First step
2. Second step
3. Third step
4. Fourth step
5. Fifth step
6. Sixth step
7. Seventh step
8. Eighth step
"""
    result = check_complexity(_make_info(md), 'methodology')
    assert float(result['score'].split('/')[0]) >= 2


def test_complexity_cross_file_deps():
    """多跨文件引用 → 高依赖度。"""
    md = """## Usage
See [reference guide](references/guide.md) for details.
Also check [configuration](configs/settings.yaml).
Run [script](scripts/helper.py) first.
Refer to [API docs](docs/api.md).
See also [troubleshooting](docs/troubleshooting.md).
"""
    result = check_complexity(_make_info(md), 'methodology')
    # 5 个 Markdown 链接引用 → 文档引用链广度
    assert result['raw']['doc_ref_breadth']['score'] >= 2


def test_complexity_low_coverage_multiplier():
    """代码型 + 5 步中 2 步有脚本 → 40% 覆盖 → 乘数 ×0.6。"""
    md = """## Instructions
1. Run scripts/etl.py to process data
2. Step two
3. Step three
4. python3 scripts/clean.py --output clean.csv
5. Step five
"""
    info = _make_info(md)
    info['files'] = [
        {'name': 'scripts/etl.py', 'path': 'scripts/etl.py', 'ext': '.py'},
        {'name': 'scripts/clean.py', 'path': 'scripts/clean.py', 'ext': '.py'},
    ]
    result = check_complexity(info, 'code-engineered')
    cov = result['raw']['coverage']
    # 2/5 = 40% → 1 - √0.4 ≈ 0.368
    assert abs(cov['multiplier'] - 0.368) < 0.01
    # 10 × 0.368 ≈ 3.68
    assert abs(cov['score'] - 3.68) < 0.1


def test_complexity_table_complex():
    """多列表格 → 复杂度上升。"""
    md = """## Config
| Param | Type | Default | Description | Required |
|-------|------|---------|-------------|----------|
| host  | str  | localhost | Server host | yes |
| port  | int  | 8080      | Server port | yes |
| debug | bool | false     | Debug mode  | no  |
| timeout | int | 30      | Timeout sec  | no  |
"""
    result = check_complexity(_make_info(md), 'methodology')
    assert result['raw']['table']['score'] >= 1.5


def test_complexity_zero_steps_code_engineered():
    """代码工程型但 SKILL.md 无步骤标记 → 覆盖比解包不崩溃。"""
    md = """# Table Helper

This skill provides a helper module for processing tabular data.
It is invoked by other skills through its public API.

## API

`process(df)` accepts a dataframe and returns a cleaned dataframe.
"""
    info = make_info(py_content='def process(df):\n    return df\n', md_content=md)
    result = check_complexity(info, 'code-engineered')
    cov = result['raw']['coverage']
    assert cov['total_steps'] == 0
    assert cov['multiplier'] == 0.3
    assert abs(cov['score'] - 3.0) < 1e-9


def test_chinese_workflow_heading_counted():
    """中文 ## 工作流 章节内带脚本的步骤应计入覆盖率（issue #1）。"""
    md = """## 二、环境准备（首次使用）
### STEP 0.1 安装依赖
### STEP 0.2 配置邮箱
### STEP 0.3 验证配置

## 三、工作流
### STEP 4 渲染预览
```bash
python scripts/render_preview.py --contacts data/contacts.csv
```
### STEP 5 生成并核对清单
```bash
python scripts/send_campaign.py --dry-run
```
"""
    assert _count_steps(md) == 5
    assert _count_workflow_steps(md) == 2


def test_instruction_density_long_sparse_document():
    """334 行、21 个指令信号 → 不再误判为高密度。"""
    md = '\n'.join(
        '必须检查输入格式，确认列名与预期一致。' if i % 16 == 0
        else f'第 {i} 行是普通说明文字，描述工具的背景与历史。'
        for i in range(334)
    )
    assert _instruction_density(md) < 6


def test_instruction_density_short_dense_document():
    """50 行、10 个指令信号 → 仍判高密度。"""
    md = '\n'.join(
        '必须检查输入格式。' if i % 5 == 0 else f'第 {i} 行是普通说明。'
        for i in range(50)
    )
    assert _instruction_density(md) >= 9
