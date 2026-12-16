#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate source expansion before drafting or delivering hard-info articles."""

import argparse
import json
import pathlib
import re
import sys


URL_RE = re.compile(r"""https?://[^\s，。；！？、<>,;“”‘’）】》"')\]]+""", re.I)
QUOTED_RE = re.compile(r'''“[^”]*”|‘[^’]*’|「[^」]*」|『[^』]*』|"[^"\n]*"''')
HARD_INFO_RE = re.compile(
    r"(政策|法律|医疗|金融|价格|报名|考试|资格|证书|认证|补贴|费用|时间|截止|开通|更新|版本|榜单|通知|公告|监管|官方|202\d|20\d{2})"
)
TIME_SENSITIVE_RE = re.compile(
    r"(最新|今天|昨日|明天|今年|本月|下半年|上半年|截止|开通|报名|考试|价格|费用|政策|通知|公告|更新|版本|202\d|20\d{2})"
)
SOURCE_FILE_RE = re.compile(r"\.(docx|pdf|md|txt|png|jpe?g|bmp|webp)(?![A-Za-z0-9_])", re.I)
OUTPUT_FILE_RE = re.compile(r"(?:导出|保存|另存|输出|生成|交付|命名|写入|写成|存成)(?:为|成|到)?\s*[\w./~-]*$")
SEED_ONLY_RE = re.compile(
    r"[只仅](?:能)?(?:基于|根据|依据)|"
    r"(?:[只仅](?:能)?(?:依照?|用|按|看|据|参考)|限于)[^，。；！？,\n]{0,8}"
    r"(?:原文|原稿|材料|资料|报道|新闻|来源|链接|附件|文件|素材|文档|这篇|我给|我提供|我(?:上面|刚才)?发的)|"
    r"(?:不(?:要|许|再|用|必|能|允许|需要)?|勿|别|禁止|无需)(?:再|去|额外|使用|网络|另行|自行|继续){0,3}"
    r"(?:联网|上网|补充|补查|外查|检索|查资料|搜)"
)
NEGATED_INTENT_PREFIX_RE = re.compile(r"(?:不是|不想|不要|不能|不许|禁止|拒绝|别|不|勿)\s*(?:再|仅仅|仅|只是|只)?\s*$")


def load_state(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise ValueError("任务状态文件不存在: %s" % path)
    except OSError as exc:
        raise ValueError("无法读取任务状态文件: %s" % exc) from exc
    except json.JSONDecodeError as exc:
        raise ValueError("任务状态文件不是合法 JSON: %s" % exc)
    if not isinstance(data, dict):
        raise ValueError("任务状态必须是 JSON object")
    return data


def field_value(state, key):
    value = state.get(key)
    if isinstance(value, dict):
        value = value.get("value")
    return value.strip() if isinstance(value, str) else ""


def task_context(state):
    return " ".join(field_value(state, key) for key in ("original_prompt", "topic", "title", "brief", "source_summary"))


def as_list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return [item for item in value if (isinstance(item, str) and item.strip()) or (isinstance(item, dict) and item)]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def has_truthy(scope, key):
    value = scope.get(key)
    if isinstance(value, dict):
        value = next((value[k] for k in ("checked", "confirmed", "done", "value") if k in value), None)
    return value is True


def prompt_seed_sources(prompt):
    prompt = str(prompt or "")
    sources = URL_RE.findall(prompt)
    for match in SOURCE_FILE_RE.finditer(prompt):
        if not OUTPUT_FILE_RE.search(prompt[:match.start()]):
            sources.append("file")
            break
    return sources


def seed_sources(state, scope):
    sources = []
    for key in ("user_seed_sources", "seed_sources", "user_sources", "provided_sources", "reference_links"):
        sources.extend(as_list(scope.get(key)))
        sources.extend(as_list(state.get(key)))
    sources.extend(prompt_seed_sources(task_context(state)))
    seen = []
    for source in sources:
        if source not in seen:
            seen.append(source)
    return seen


def risk_requires_external_research(state, scope):
    if has_truthy(scope, "requires_external_research"):
        return True
    text = " ".join(
        [
            task_context(state),
            str(scope.get("risk", "")),
            str(scope.get("topic_risk", "")),
            field_value(state, "content_goal"),
            field_value(state, "writing_direction"),
            field_value(state, "platform"),
            str(state.get("genre", "")),
            str(state.get("evidence_density", "")),
        ]
    )
    if "高" in (scope.get("risk"), scope.get("topic_risk"), field_value(state, "evidence_density")):
        return True
    if re.search(r"(high|高风险|高时效|高密度|policy|industry|research|行业新闻|专业报告|SEO|GEO|转化|time_sensitive|hard_info)", text, re.I):
        return True
    return bool(HARD_INFO_RE.search(text))


def validate_source_entities(scope):
    entities = scope.get("source_entities")
    if not isinstance(entities, list) or not entities:
        return ["资料搜集：缺少 source_entities 来源角色台账；必须逐一记录机构名、角色、事实适用范围和读者端可见性，不能只凭机构名单判断权威性。"]

    errors = []
    valid_roles = {"official", "authoritative", "independent", "commercial_interested", "unknown"}
    valid_visibility = {"named", "anonymous", "omit", "internal_only"}
    for index, entity in enumerate(entities, 1):
        if not isinstance(entity, dict):
            errors.append("资料搜集：source_entities 第 %d 项必须是 object。" % index)
            continue
        name = field_value(entity, "name")
        role = str(entity.get("role", "")).strip().lower().replace("-", "_")
        claim_scope = field_value(entity, "claim_scope")
        visibility = str(entity.get("reader_visibility", "")).strip().lower()
        if not name or role not in valid_roles or not claim_scope or visibility not in valid_visibility:
            errors.append("资料搜集：source_entities 第 %d 项缺少有效的 name/role/claim_scope/reader_visibility。" % index)
            continue
        if role in {"commercial_interested", "unknown"} and visibility == "named":
            purpose = str(entity.get("purpose", "")).strip().lower()
            disclosed = entity.get("interest_disclosed") is True
            if purpose not in {"subject", "evaluation", "comparison", "profile"} or not disclosed:
                errors.append("资料搜集：%s 属于商业利益相关或角色未知来源，不能在正文显名；仅当文章以其为评测/介绍对象且披露利益关系时例外。" % name)
        if role in {"official", "authoritative"} and visibility == "named" and entity.get("authority_matched") is not True:
            errors.append("资料搜集：%s 的权威身份与当前事实领域不匹配或尚未确认，不能作为具名权威来源。" % name)
    return errors


def risk_requires_freshness(state, scope):
    text = " ".join(
        [
            task_context(state),
            str(scope.get("risk", "")),
            str(scope.get("topic_risk", "")),
            field_value(state, "writing_direction"),
            str(state.get("genre", "")),
        ]
    )
    return bool(TIME_SENSITIVE_RE.search(text) or "time_sensitive" in text)


def external_sources(scope):
    sources = []
    for key in ("external_sources", "official_sources", "authority_sources", "independent_sources", "crosscheck_sources"):
        sources.extend(as_list(scope.get(key)))
    return sources


def seed_only_request(text):
    """Only an instruction in the request can limit research to supplied material."""
    if not isinstance(text, str):
        return False
    # A URL can be the object of “只用”; its path is not an instruction.
    text = URL_RE.sub(" 链接 ", text)

    def quoted_instruction(match):
        if text[:match.start()].rstrip().endswith(("按", "按照", "遵照", "遵循")):
            return match[0][1:-1]
        return " "

    text = QUOTED_RE.sub(quoted_instruction, text)
    for match in SEED_ONLY_RE.finditer(text):
        if not NEGATED_INTENT_PREFIX_RE.search(text[max(0, match.start() - 12):match.start()]):
            return True
    return False


def explicit_seed_only_authorized(state, scope):
    candidates = [
        state.get("original_prompt", ""),
        state.get("last_user", ""),
        scope.get("user_quote", ""),
        scope.get("authorization_quote", ""),
    ]
    for record in (state.get("source_boundary"), state.get("research_boundary"), scope.get("source_boundary")):
        if isinstance(record, dict):
            if record.get("confirmed") is not True or record.get("source") not in ("user", "user_confirmed"):
                continue
            record = record.get("user_quote") or record.get("authorization_quote")
        candidates.append(record)
    return (any(seed_only_request(text) for text in candidates)
            or has_truthy(scope, "seed_only_confirmed") or has_truthy(scope, "no_external_search_confirmed"))


def validate_research_scope(state, phase="draft"):
    if phase == "task-list":
        return []
    scope = state.get("research_scope")
    if scope is None:
        scope = {}
    if not isinstance(scope, dict):
        return ["资料搜集：research_scope 必须是 JSON object。"]

    hard_info = risk_requires_external_research(state, scope)
    seed_only = explicit_seed_only_authorized(state, scope)
    requires_external = hard_info or (not seed_only and bool(seed_sources(state, scope)))
    requires_freshness = risk_requires_freshness(state, scope)
    errors = []

    if requires_external or scope.get("source_entities"):
        errors.extend(validate_source_entities(scope))

    if seed_only:
        return errors

    if requires_external:
        if not has_truthy(scope, "external_search_done") and not external_sources(scope):
            errors.append("资料搜集：种子资料不是完整资料搜集，不能只解析用户提供的链接/文件；必须继续检索主题相关的最新、权威、最匹配资料。")
        if not has_truthy(scope, "official_sources_checked") and not as_list(scope.get("official_sources")):
            errors.append("资料搜集：缺少官方/权威来源核验记录；高时效或硬信息不能只依据用户提供资料改写。")
        if hard_info and not has_truthy(scope, "independent_crosscheck_checked") and not as_list(scope.get("independent_sources")):
            errors.append("资料搜集：缺少独立交叉核对记录；至少说明除用户资料外还核对了哪些可靠来源。")

    if requires_freshness and not has_truthy(scope, "freshness_checked"):
        errors.append("资料搜集：缺少最新核验或信息截至时间记录；动态信息必须确认当前有效口径。")

    if requires_external and not field_value(scope, "source_mix"):
        errors.append("资料搜集：缺少来源组合说明；需要记录用户种子资料、官方/权威资料和交叉核对资料如何共同支撑正文。")

    return errors


def print_report(errors):
    if not errors:
        print("[通过] 当前阶段的资料范围记录符合校验要求。")
        return
    print("[阻断] 当前不能进入写作、排版或交付。")
    print("缺少或不可信的资料搜集动作：")
    for error in errors:
        print("- %s" % error)
    print("")
    print("执行要求：用户提供的链接、文件或截图只算种子资料；所有智能体和模型都不能只解析用户资料后直接写作。")


def main():
    parser = argparse.ArgumentParser(description="Mr.Li Writer 资料搜集范围硬门禁")
    parser.add_argument("state", help="任务状态 JSON 文件")
    parser.add_argument(
        "--phase",
        default="draft",
        choices=("draft", "layout", "delivery", "task-list"),
        help="即将进入的阶段",
    )
    args = parser.parse_args()

    try:
        state = load_state(pathlib.Path(args.state).expanduser())
    except ValueError as exc:
        print("[阻断] %s" % exc)
        return 2

    errors = validate_research_scope(state, phase=args.phase)
    print_report(errors)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
