# -*- coding: utf-8 -*-
"""Excel 训练统计表导入测试：解析、模块映射、写入与命令行输出。"""

import argparse
from datetime import date, timedelta

import pytest
from openpyxl import Workbook

from src import config
from src.database import Database
from src.importer import (
    ImportSheetError,
    import_from_xlsx,
    parse_blocks,
    resolve_module,
)
from src.main import cmd_import

SAMPLE_ROWS = [
    ["言语理解/类别", None, "逻辑填空", "片段阅读", "综合"],
    ["总题数", None, 50, 30, 80],
    ["错题数", None, 10, 6, 16],
    ["数量关系", None, "工程问题", "行程问题", None],
    ["总题数", None, 20, 10, None],
    ["错题数", None, 4, 5, None],
    ["科学推理", None, "全部", None, None],
    ["总题数", None, 40, None, None],
    ["错题数", None, 8, None, None],
]


@pytest.fixture()
def db(tmp_path, monkeypatch):
    """把数据库重定向到临时目录，并写入模块/考点字典。"""
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "import.db")
    database = Database()
    database.init_schema()
    database.seed()
    yield database
    database.close()


@pytest.fixture()
def cli_env(tmp_path, monkeypatch):
    """命令行测试用的数据目录隔离。"""
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "cli.db")
    monkeypatch.setattr(config, "CHART_DIR", tmp_path / "charts")
    monkeypatch.setattr(config, "EXPORT_DIR", tmp_path / "exports")
    monkeypatch.setattr(config, "BACKUP_DIR", tmp_path / "backups")
    return tmp_path


def make_xlsx(path, rows):
    """把二维数据写成 xlsx，返回路径。"""
    workbook = Workbook()
    sheet = workbook.active
    for row in rows:
        sheet.append(row)
    workbook.save(str(path))
    return path


# ---------------------------------------------------------------- 模块映射
def test_resolve_module_recognizes_prefixes():
    assert resolve_module("言语理解/类别") == "言语理解与表达"
    assert resolve_module("判断推理") == "判断推理"
    assert resolve_module("数量关系") == "数量关系"
    assert resolve_module("材料分析") == "资料分析"
    assert resolve_module("资料分析") == "资料分析"
    assert resolve_module("常识/理论") == "常识判断"


def test_resolve_module_returns_empty_for_unknown():
    assert resolve_module("科学推理") == ""
    assert resolve_module("") == ""


# ---------------------------------------------------------------- 表格解析
def test_parse_blocks_reads_three_row_blocks():
    blocks = parse_blocks(SAMPLE_ROWS)
    names = [name for name, _ in blocks]
    assert names == ["言语理解/类别", "数量关系", "科学推理"]

    speech = {name: (total, wrong) for name, total, wrong in blocks[0][1]}
    assert speech["逻辑填空"] == (50, 10)
    assert speech["片段阅读"] == (30, 6)


def test_parse_blocks_keeps_comprehensive_topic():
    """「综合」是综合题的独立考点，不能当作合计列剔除。"""
    items = parse_blocks(SAMPLE_ROWS)[0][1]
    assert ("综合", 80, 16) in items
    assert len(items) == 3


def test_parse_blocks_raises_on_unrecognized_sheet():
    with pytest.raises(ImportSheetError):
        parse_blocks([["随便", "写点", "什么"], [1, 2, 3]])


def test_parse_blocks_ignores_invalid_numbers():
    rows = [
        ["数量关系", None, "工程问题", "行程问题"],
        ["总题数", None, "abc", 20],
        ["错题数", None, 3, 4],
    ]
    items = parse_blocks(rows)[0][1]
    assert items == [("行程问题", 20, 4)]


def test_parse_blocks_skips_zero_total():
    rows = [
        ["数量关系", None, "工程问题"],
        ["总题数", None, 0],
        ["错题数", None, 0],
    ]
    with pytest.raises(ImportSheetError):
        parse_blocks(rows)


# ---------------------------------------------------------------- 写入
def test_import_writes_records_and_counts(db, tmp_path):
    path = make_xlsx(tmp_path / "data.xlsx", SAMPLE_ROWS)
    result = import_from_xlsx(path, db)

    assert result.records == 5
    assert result.total_questions == 190
    assert result.correct_questions == 190 - (10 + 6 + 16 + 4 + 5)
    assert result.skipped == 1
    assert db.count_records() == 5


def test_import_skips_unknown_module(db, tmp_path):
    path = make_xlsx(tmp_path / "data.xlsx", SAMPLE_ROWS)
    import_from_xlsx(path, db)
    topics = db.list_topics(db.get_module_by_name("常识判断").id)
    assert all(topic.name != "全部" for topic in topics)


def test_import_marks_wrong_records(db, tmp_path):
    path = make_xlsx(tmp_path / "data.xlsx", SAMPLE_ROWS)
    import_from_xlsx(path, db)
    assert db.count_wrong_records() == 5


def test_import_dates_spread_by_module(db, tmp_path):
    path = make_xlsx(tmp_path / "data.xlsx", SAMPLE_ROWS)
    base = date(2026, 10, 27)
    import_from_xlsx(path, db, base_date=base)

    records = db.list_records(limit=100)
    dates = {record.record_date for record in records}
    assert (base - timedelta(days=4)).isoformat() in dates
    assert (base - timedelta(days=2)).isoformat() in dates


def test_import_uses_target_seconds_per_question(db, tmp_path):
    path = make_xlsx(tmp_path / "data.xlsx", SAMPLE_ROWS)
    import_from_xlsx(path, db)
    records = db.list_records(limit=100)
    for record in records:
        assert record.duration_seconds == record.total_questions * int(
            config.TARGET_SECONDS_PER_QUESTION
        )


def test_import_uses_custom_note(db, tmp_path):
    path = make_xlsx(tmp_path / "data.xlsx", SAMPLE_ROWS)
    import_from_xlsx(path, db, note="九月汇总")
    assert all(record.note == "九月汇总" for record in db.list_records(limit=100))


# ---------------------------------------------------------------- 命令行
def test_cmd_import_prints_summary(cli_env, tmp_path, capsys):
    path = make_xlsx(tmp_path / "data.xlsx", SAMPLE_ROWS)
    code = cmd_import(argparse.Namespace(file=str(path), note="Excel 导入"))
    output = capsys.readouterr().out
    assert code == 0
    assert "导入完成：5 条记录" in output
    assert "跳过 1 个考点" in output


def test_cmd_import_handles_missing_file(cli_env, tmp_path, capsys):
    code = cmd_import(argparse.Namespace(file=str(tmp_path / "none.xlsx"), note="x"))
    assert code == 1
    assert "文件不存在" in capsys.readouterr().out


def test_cmd_import_handles_bad_sheet(cli_env, tmp_path, capsys):
    path = make_xlsx(tmp_path / "bad.xlsx", [["无结构"], [1], [2]])
    code = cmd_import(argparse.Namespace(file=str(path), note="x"))
    assert code == 1
    assert "导入失败" in capsys.readouterr().out
