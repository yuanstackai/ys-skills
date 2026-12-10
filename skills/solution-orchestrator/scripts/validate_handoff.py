#!/usr/bin/env python3
"""只读检查技术方案交接回执；不调度 Skill，不签发语义、授权或独立性证明。

实际调用方：solution-orchestrator 的完整文件交付检查、回归测试与独立行为回放。
记录就绪不替代真实角色、来源授权和技术内容的核验。
输入：当前 Markdown、format_contract、作者及独立审查回执 JSON。
输出：JSON 就绪检查；退出码 0=记录满足完整交付条件，1=阻断，2=输入错误。
结构检查实际调用同目录 validate_structure.py --format-contract，不复制其合同规则。
无网络、凭据、写文件、自动修稿或发布副作用。

合同沿用格式交接的五字段。source 用 {kind: central_default/user/project,
reference: 可定位依据}；scope 用 full 或 local:<范围>。作者回执包含 actor_id、
format_contract、structure_check={exit_code, result}、evidence_reference。
审查回执另含 author_id、scope、verdict=passed、coverage=[requirements,
facts, consistency]、issues=[{priority, status, acceptance_reference?}]。
result 是实际 validate_structure.py 的 JSON，不是手填 valid=true。

actor_id 和 evidence_reference 必须来自实际任务/工具记录；脚本只能核对
声明是否一致，无法认证角色身份、核实用户批准或证明审查确已发生。
上述证据仍由编排层核对，不能用合成回执替代独立审查。
"""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def _nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def _full_scope(value):
    return value == "full"


def _current_structure(document, contract_path):
    """只读调用唯一结构 CLI；合同解析、相对路径和例外政策以该入口为准。"""
    script = Path(__file__).with_name("validate_structure.py")
    result = subprocess.run(
        [sys.executable, "-B", str(script), str(document), "--format-contract", str(contract_path)],
        capture_output=True, text=True, encoding="utf-8", timeout=30,
    )
    report = json.loads(result.stdout)
    if result.returncode not in (0, 1):
        raise ValueError("structure_input_invalid:" + ";".join(report.get("errors", [])))
    return report


def _check_receipt(role, receipt, current, contract, errors):
    if not isinstance(receipt, dict):
        errors.append(f"missing_{role}_receipt")
        return
    if not _nonempty(receipt.get("actor_id")):
        errors.append(f"{role}_actor_required")
    if not _nonempty(receipt.get("evidence_reference")):
        errors.append(f"{role}_evidence_reference_required")
    if receipt.get("format_contract") != contract:
        errors.append(f"{role}_contract_mismatch")
    check = receipt.get("structure_check")
    if not isinstance(check, dict) or type(check.get("exit_code")) is not int or check["exit_code"] != 0:
        errors.append(f"{role}_structure_check_failed_or_missing")
        return
    result = check.get("result")
    if not isinstance(result, dict) or result.get("valid") is not True or result.get("errors") != []:
        errors.append(f"{role}_structure_check_failed_or_missing")
        return
    if result.get("document_sha256") != current["document_sha256"]:
        errors.append(f"{role}_stale_structure_check")
    if result.get("document") != current["document"]:
        errors.append(f"{role}_structure_document_mismatch")
    for key in ("scope", "expected_headings", "actual_headings", "title_mode",
                "expected_source", "format_source", "format_scope", "format_contract_sha256"):
        if result.get(key) != current[key]:
            errors.append(f"{role}_structure_contract_mismatch")
            break


def validate_handoff(document, format_contract_file, author=None, review=None):
    """重新读取当前文件并校验同一合同与两类回执；不信任旧成功标记。"""
    path = Path(document).resolve()
    contract_path = Path(format_contract_file).resolve()
    contract_bytes = contract_path.read_bytes()
    format_contract = _read_json(contract_path)
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    current = _current_structure(path, contract_path)
    errors = []
    if (current.get("document_sha256") != before
            or hashlib.sha256(path.read_bytes()).hexdigest() != before):
        errors.append("document_changed_during_check")
    if (current.get("format_contract_sha256") != hashlib.sha256(contract_bytes).hexdigest()
            or contract_path.read_bytes() != contract_bytes):
        errors.append("contract_changed_during_check")
    if not current["valid"]:
        errors.append("document_structure_invalid")
    if not _full_scope(format_contract["scope"]):
        errors.append("format_scope_not_full")
    _check_receipt("author", author, current, format_contract, errors)
    _check_receipt("review", review, current, format_contract, errors)
    if isinstance(author, dict) and isinstance(review, dict):
        author_id = author.get("actor_id")
        reviewer_id = review.get("actor_id")
        if _nonempty(author_id) and _nonempty(reviewer_id) and author_id.strip() == reviewer_id.strip():
            errors.append("reviewer_equals_author")
        if review.get("author_id") != author_id:
            errors.append("review_author_mismatch")
    if isinstance(review, dict):
        if review.get("verdict") != "passed":
            errors.append("review_not_passed")
        if not _full_scope(review.get("scope")):
            errors.append("review_scope_not_full")
        coverage = review.get("coverage")
        if not isinstance(coverage, list) or not all(isinstance(c, str) for c in coverage) or not {
            "requirements", "facts", "consistency"
        }.issubset(coverage):
            errors.append("review_coverage_incomplete")
        issues = review.get("issues")
        if not isinstance(issues, list):
            errors.append("review_issues_invalid")
        else:
            for issue in issues:
                if not isinstance(issue, dict) or issue.get("priority") not in (
                    "P0", "P1", "P2"
                ) or issue.get("status") not in ("open", "resolved", "accepted"):
                    errors.append("review_issues_invalid")
                    continue
                priority, status = issue["priority"], issue["status"]
                if priority == "P0" and status != "resolved":
                    errors.append("unresolved_p0")
                if priority == "P1" and status != "resolved" and not (
                    status == "accepted" and _nonempty(issue.get("acceptance_reference"))
                ):
                    errors.append("unresolved_p1")
    return {
        "ready_for_delivery": not errors,
        "scope": "handoff_records_only",
        "document": str(path),
        "document_sha256": current["document_sha256"],
        "format_contract_sha256": current["format_contract_sha256"],
        "structure_check": current,
        "errors": list(dict.fromkeys(errors)),
        "proves_semantic_accuracy": False,
        "proves_reviewer_independence": False,
        "proves_user_authorization": False,
    }


def _read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate_json_key:{key}")
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("document", type=Path)
    parser.add_argument("--format-contract", type=Path, required=True)
    parser.add_argument("--author", type=Path, help="作者实际回执；缺少时阻断完整交付")
    parser.add_argument("--review", type=Path, help="独立审查实际回执；缺少时阻断完整交付")
    args = parser.parse_args()
    try:
        result = validate_handoff(args.document, args.format_contract,
                                  _read_json(args.author) if args.author else None,
                                  _read_json(args.review) if args.review else None)
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        print(json.dumps({"ready_for_delivery": False, "scope": "handoff_records_only",
                          "errors": [str(error)]}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ready_for_delivery"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
