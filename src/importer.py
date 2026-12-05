# -*- coding: utf-8 -*-
"""业务层：从 Excel 训练统计表批量导入历史练习记录。

对应需求 FR-DATA-03：把按模块 / 考点汇总的训练统计表（xlsx）一次性写入
练习记录，避免逐条手工录入。表格约定为"每个模块一个三行块"：

    第 1 行   模块名 | 空 | 考点 1 | 考点 2 | ...
    第 2 行   总题数 | 空 | 数值   | 数值   | ...
    第 3 行   错题数 | 空 | 数值   | 数值   | ...

无法映射到五大模块的块（例如省考特有的「科学推理」）会被跳过并计入
``ImportResult.skipped``，不会中断整张表的导入。
"""

from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from openpyxl import load_workbook

from . import config
from .database import Database


class ImportSheetError(ValueError):
    """训练统计表格式不符合约定。"""


@dataclass
class ImportResult:
    """一次导入的统计结果。"""

    records: int = 0
    total_questions: int = 0
    correct_questions: int = 0
    skipped: int = 0
    module_counts: Dict[str, int] = field(default_factory=dict)


#: 表格里的模块名前缀 → CEATS 五大模块
MODULE_PREFIXES: Tuple[Tuple[str, str], ...] = (
    ("言语", "言语理解与表达"),
    ("判断", "判断推理"),
    ("数量", "数量关系"),
    ("材料", "资料分析"),
    ("资料", "资料分析"),
    ("常识", "常识判断"),
)

#: 每个模块分配一天（相对基准日的偏移），便于趋势图有多个数据点
DAY_OFFSET = {
    "言语理解与表达": 4,
    "判断推理": 3,
    "数量关系": 2,
    "资料分析": 1,
    "常识判断": 0,
}


def resolve_module(raw: str) -> str:
    """把表格里的模块名映射到 CEATS 五大模块；无法映射时返回空串。"""
    name = (raw or "").strip()
    for prefix, target in MODULE_PREFIXES:
        if name.startswith(prefix):
            return target
    return ""


def parse_blocks(
    rows: Sequence[Sequence[object]],
) -> List[Tuple[str, List[Tuple[str, int, int]]]]:
    """解析出 ``[(模块名, [(考点, 总题数, 错题数), ...]), ...]``。

    :raises ImportSheetError: 表格中找不到任何模块块。
    """
    blocks: List[Tuple[str, List[Tuple[str, int, int]]]] = []
    for index in range(len(rows) - 2):
        title = rows[index][0]
        if not title:
            continue
        if str(rows[index + 1][0]).strip() != "总题数":
            continue
        if str(rows[index + 2][0]).strip() != "错题数":
            continue
        names = list(rows[index][2:])
        totals = list(rows[index + 1][2:])
        wrongs = list(rows[index + 2][2:])
        items: List[Tuple[str, int, int]] = []
        for name, total, wrong in zip(names, totals, wrongs):
            if not name or total in (None, ""):
                continue
            try:
                total_value = int(float(total))
                wrong_value = int(float(wrong or 0))
            except (TypeError, ValueError):
                continue
            if total_value <= 0:
                continue
            items.append((str(name).strip(), total_value, max(0, wrong_value)))
        if items:
            blocks.append((str(title).strip(), items))
    if not blocks:
        raise ImportSheetError(
            "未识别到模块数据，请确认表格包含「模块名 / 总题数 / 错题数」三行结构"
        )
    return blocks


def import_from_xlsx(
    path: Path,
    db: Database,
    base_date: Optional[date] = None,
    note: str = "Excel 导入",
) -> ImportResult:
    """读取 xlsx 并写入练习记录。

    :param path: 训练统计表路径。
    :param db: 已初始化的数据库连接。
    :param base_date: 日期基准（默认今天）；各模块按 ``DAY_OFFSET`` 向前分散。
    :param note: 写入记录的备注标记，便于日后按来源筛选或清除。
    :raises ImportSheetError: 文件为空或格式不符。
    """
    workbook = load_workbook(str(path), data_only=True)
    try:
        if not workbook.worksheets:
            raise ImportSheetError("工作簿中没有工作表")
        worksheet = workbook.worksheets[0]
        rows = [list(row) for row in worksheet.iter_rows(values_only=True)]
    finally:
        workbook.close()

    blocks = parse_blocks(rows)
    today = base_date or date.today()
    result = ImportResult()

    for module_name, items in blocks:
        target = resolve_module(module_name)
        module = db.get_module_by_name(target) if target else None
        if module is None:
            result.skipped += len(items)
            continue
        record_date = (today - timedelta(days=DAY_OFFSET.get(target, 0))).isoformat()
        for topic_name, total, wrong in items:
            wrong = min(wrong, total)
            topic_id = db.add_topic(module.id, topic_name)
            db.add_record(
                record_date=record_date,
                module_id=module.id,
                topic_id=topic_id,
                total_questions=total,
                correct_questions=total - wrong,
                duration_seconds=total * int(config.TARGET_SECONDS_PER_QUESTION),
                note=note,
                is_wrong=wrong > 0,
            )
            result.records += 1
            result.total_questions += total
            result.correct_questions += total - wrong
            result.module_counts[target] = result.module_counts.get(target, 0) + 1

    return result
