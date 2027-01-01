#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_voice.py — 内容「反程序化」门禁（结构化三线：answer / tips / breakthrough/破模板化）

检查的不是错别字，是读者能感觉到的模板腔：
  R1 框架密度：answer 必须有 mindmap（≥4 分支、≥12 叶子），叶子要具体
  R2 开篇判断：opening 必须有取舍/定性判断，不能只复述题干
  R3 推进变化：三条 lead 不得同一种开头；「我」开头 ≤1；「第X步」≤1
  R4 现场细节：每个 point body 至少 2 个可核查细节（数字/角色/动作）
  R5 注水标语：体现了/彰显了/标志着/多措并举/高度重视… 一律 0
  R6 句子节奏：平均 ≤32 字、最长 ≤55，短句占比 ≥15%
  R7 边界意识：全篇至少一处说明适用边界（如果/遇到/前提/不适用）

用法：
  python3 check_voice.py --mode answer --final <final.json>
  python3 check_voice.py --mode tips   --final <final.json>
  python3 check_voice.py --mode breakthrough --final <final.json>
exit 0 = 无 FAIL（WARN 会打印但放行）；exit 1 = 有 FAIL。
"""
import argparse
import difflib
import json
import re
import sys

BANNED = ["体现了", "彰显了", "标志着", "生动诠释", "有力推动", "有效提升",
          "多措并举", "综合施策", "高度重视", "加强管理", "持续推进", "全面落实"]
JUDGE = ["我认为", "本质", "核心", "必须", "不能", "关键是", "区别在", "问题在",
         "先", "优先级", "取舍", "宁可", "而不是"]
ROLE = ["保安", "窗口", "社区", "商家", "领导", "同事", "群众", "企业", "部门",
        "村委", "物业", "医院", "学校", "平台", "志愿者", "当事人",
        "亲戚", "亲友", "长辈", "族里", "家里人",
        "基层", "干部", "村居",
        "商户", "顾客", "业态",
        "产业", "园区", "工厂",
        "养老", "照护", "毕业生",
        "科室", "技术员",
        "夜市", "摊位", "求职者",
        "承办人", "诉求人",
        "老人", "农民", "农户", "村里",  # 农业+老人线扩充（tips③⑤缺口回填）
        "跑者", "游客", "民宿", "赞助商", "选手", "市民",  # 赛事文旅线扩充（第013期缺口回填）
        "作者",  # 证据维权线扩充（第015期缺口回填）
        "村民", "妇联", "员工", "家庭"]  # 治理民生线扩充（tips 枫桥经验/移风易俗/安全生产缺口回填）
ACTION = ["打电话", "走访", "登记", "回访", "广播", "公示", "排查", "回访", "约谈",
          "答复", "告知", "上报", "协调", "通报", "公示", "留档", "签收",
          "婉拒", "打比方", "写在纸上", "对接", "复述",
          "直报", "备案", "合并", "打卡", "公开",
          "访谈", "蹲点", "拦访", "归类",
          "攻关", "改造", "培育",
          "职称", "补贴", "挂钩",
          "核实", "反馈", "留痕", "打回", "批注", "解释",
          "试点", "修复", "收集", "记录", "试用",
          "筛选", "跟踪", "写明",
          "疏通",
          "保护", "种粮", "托管", "减损",
          "找出来", "对着看", "摆在一起",  # 复盘线扩充（第012期缺口回填）
          "比对", "查重", "归档", "打印",  # 证据维权线扩充（第015期缺口回填）
          "调解", "受理", "调研", "举报", "整改", "验收",  # 治理民生线扩充（tips 枫桥经验/移风易俗/安全生产缺口回填）
          "整理", "贴", "翻"]  # 自我认知·学习能力线扩充（第016期缺口回填：十笔旧业务/整理问题本/贴办件单/翻这一本）
DETAIL = re.compile(r"\d+\s*(?:个|天|小时|分钟|工作日|元|%|米|人|次|份|户|家|条|张)")
BOUNDARY = re.compile(r"如果|遇到|一旦|前提|不适用|边界|除非|否则")

# 破模板化：旧模板词表——被拆穿的必须是考官听腻的通用空话（不是自造的稻草人）
BREAKTHROUGH_CLICHES = (
    "监管不到位", "监管缺位", "监管缺失", "监管不力", "法规不完善", "法律不完善",
    "法规不健全", "法律不健全", "制度不健全", "制度不完善", "机制不健全", "长效机制不健全",
    "意识不强", "意识淡薄", "宣传不到位", "宣传不够", "宣传引导不够", "重视不够",
    "领导重视", "加强宣传", "完善制度", "完善立法", "提高认识", "加大投入",
    "执法不严", "违法成本低", "违法成本过低", "道德滑坡", "素质不高", "人人有责",
    "齐抓共管", "形成合力", "压实责任", "营造氛围", "久久为功", "诚信缺失",
    "侵犯了群众利益", "危害社会", "对社会有危害", "社会危害", "具有重要意义",
    "大力推广", "加强监管", "广泛宣传",
    # 人际关系类旧模板空话（2027-01 第二期）
    "反思自己", "自我反思", "认真反思", "深刻反思", "深刻反省", "自我批评",
    "主动沟通", "加强沟通", "多沟通", "多交流", "虚心学习", "加强学习",
    "提升能力", "团结同事", "搞好团结", "顾全大局", "换位思考", "端正态度",
    "多请教", "向老同志学习", "相信同事",
)
BT_SLOGANS = ("齐抓共管", "形成合力", "压实责任", "营造氛围", "久久为功", "提高认识",
              "加大投入", "形成良好氛围", "多措并举", "综合施策")
# 破模板化专用：生造词 / 黑话 / 圈内简写（要让第一次看的人也能懂）
BT_PLAIN_BANNED = ("坑老", "没长牙", "失守", "三关", "闭环", "抓手", "底层逻辑", "赋能",
                   "护城河", "组合拳", "颗粒度", "破局", "链路", "心智",
                   "组件", "原因层", "危害层", "对策层", "意义层")
BREAKTHROUGH_MAX = {"why": 140, "trigger": 48, "text": 280, "assembled": 300,
                    "note": 90, "recap": 100}
BREAKTHROUGH_MIN = {"text": 120, "assembled": 120}
BREAKTHROUGH_TOTAL_MAX = 900
BT_STOP_GRAMS = {
    "对此", "怎么", "么看", "你怎", "谈谈", "看法", "理解", "认识", "你的", "这种",
    "这类", "现象", "问题", "请问", "你认", "认为", "如何", "是否", "我们", "应该",
    "什么", "一些", "不少", "存在", "出现", "进行", "近期", "当前", "如今", "年来",
    "日益", "火爆", "成为", "重要", "途径", "然而", "随着", "推动", "促进", "实现",
    "工作", "发展", "进行", "相关", "有关", "一个", "一种", "没有", "可以", "需要",
    "请谈", "谈你", "你对", "对于", "说说", "聊聊", "请你", "你来", "一下",
    "的看", "的理", "的认", "你是", "怎样",
}


def sentences(text):
    return [s.strip() for s in re.split(r"[。！？；]", text) if s.strip()]


def body_of_answer(d):
    keys = ["opening", "point1_body", "point2_body", "point3_body", "closing"]
    return "。".join(str(d.get(k, "")) for k in keys)


def check_answer(d):
    fails, warns = [], []

    # R1 mindmap 密度
    mm = d.get("mindmap") or {}
    branches = mm.get("branches") or []
    if not mm:
        fails.append("R1 缺 mindmap：答一道必须给思维导图，否则框架密度不足")
    else:
        if len(branches) < 4:
            fails.append(f"R1 分支只有 {len(branches)} 条（要求 ≥4）")
        leaves = []
        def walk(n):
            kids = n.get("children") or []
            if not kids:
                leaves.append(n.get("label", ""))
            for k in kids:
                walk(k)
        for b in branches:
            walk(b)
        if len(leaves) < 12:
            fails.append(f"R1 叶子合计 {len(leaves)} 个（要求 ≥12）")
        short = [x for x in leaves if len(x) < 6]
        if short:
            fails.append(f"R1 叶子过短/过抽象（{len(short)} 个 <6 字）：{short[:3]}")

    # R2 开篇判断
    opening = str(d.get("opening", ""))
    if not any(w in opening for w in JUDGE):
        warns.append("R2 开篇未见取舍/定性判断（建议写成「必须是先X后Y，因为…」）")

    # R3 推进变化
    leads = [str(d.get(f"point{i}_lead", "")) for i in (1, 2, 3)]
    heads = [x[:2] for x in leads]
    if len(set(heads)) < 3:
        warns.append(f"R3 三条 lead 开头重复：{heads}")
    if sum(1 for x in leads if x.startswith("我")) > 1:
        fails.append("R3 三条 lead 里「我」开头超过 1 条（模板腔）")
    if sum(body_of_answer(d).count(f"第{x}步") for x in "一二三四五") > 1:
        fails.append("R3 「第X步」出现超过 1 次（把答案写成操作手册）")

    # R4 每点现场细节
    for i in (1, 2, 3):
        body = str(d.get(f"point{i}_body", ""))
        n_num = len(DETAIL.findall(body))
        n_role = sum(1 for w in ROLE if w in body)
        n_act = sum(1 for w in ACTION if w in body)
        score = n_num + min(n_role, 2) + min(n_act, 2)
        if score < 2:
            fails.append(f"R4 point{i}_body 现场细节不足（数字/角色/动作合计 {score} < 2）")

    # R5 注水标语（正文；引文保真区不豁免——本门禁只查新写稿）
    text = body_of_answer(d)
    for w in BANNED:
        if w in text:
            fails.append(f"R5 命中注水标语「{w}」")

    # R6 节奏
    sents = sentences(text)
    if sents:
        avg = sum(len(s) for s in sents) / len(sents)
        mx = max(len(s) for s in sents)
        short_ratio = sum(1 for s in sents if len(s) <= 12) / len(sents)
        if avg > 32:
            warns.append(f"R6 平均句长 {avg:.1f} 字（建议 ≤32）")
        if mx > 55:
            warns.append(f"R6 最长句 {mx} 字（建议 ≤55）")
        if short_ratio < 0.15:
            warns.append(f"R6 短句占比 {short_ratio:.0%}（建议 ≥15%，长短交替）")

    # R7 边界意识
    if not BOUNDARY.search(text):
        warns.append("R7 全篇没有适用边界（加一句「如果…就…」「遇到…则…」）")
    return fails, warns


def check_tips(d):
    fails, warns = [], []
    text_parts = [str(d.get("overview_intro", ""))]
    for t in d.get("tiers", []):
        for p in t.get("points", []):
            text_parts.append(str(p.get("lead", "")) + "。" + str(p.get("body", "")))
    text = "。".join(text_parts)

    for w in BANNED:
        if w in text:
            fails.append(f"R5 命中注水标语「{w}」")
    if sum(text.count(f"第{x}步") for x in "一二三四五") > 1:
        fails.append("R3 「第X步」出现超过 1 次")
    # 每档具体抓手：AIR 整档至少 1 个，Pro/Pro Max 逐点至少 1 个
    for ti, t in enumerate(d.get("tiers", []), 1):
        scores = []
        for p in t.get("points", []):
            body = str(p.get("body", ""))
            s = len(DETAIL.findall(body)) + sum(1 for w in ROLE if w in body) + \
                sum(1 for w in ACTION if w in body)
            scores.append(s)
        if ti == 1:
            if scores and max(scores) == 0:
                fails.append("R4 AIR 档整档缺具体抓手（数字/角色/动作全 0）")
        else:
            for pi, s in enumerate(scores, 1):
                if s < 1:
                    fails.append(f"R4 第 {ti} 档第 {pi} 点缺具体抓手（数字/角色/动作 0）")
    return fails, warns


def _cn_len(s) -> int:
    return len("".join(str(s or "").split()))


def _bigrams(s: str) -> set[str]:
    out = set()
    for run in re.findall(r"[\u4e00-\u9fff]{2,}", s):
        for i in range(len(run) - 1):
            out.add(run[i:i + 2])
    return out


def _squash(s: str) -> str:
    return re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", s)


def _strip_skeleton(s: str, skeleton: list[str]) -> str:
    """去掉三层骨架词后再比相似度（骨架本来就要重复，不能算照搬）。"""
    for k in sorted(skeleton, key=len, reverse=True):
        s = s.replace(k, "")
    return _squash(s)


def _question_overlap(question: str, text: str, assembled: str) -> tuple[set[str], int]:
    """真题示范段回流「题干独有、破模板原文没有」的二字片段。

    短题干可能只有一个独有对象（如「政务」），此时要求回流 1 个即可，避免误杀；
    题干独有片段 ≥2 时要求回流 ≥2 个。返回 (命中的片段集合, 所需数量)。
    """
    q_only = (_bigrams(question) - BT_STOP_GRAMS) - _bigrams(text)
    overlap = q_only & _bigrams(assembled)
    return overlap, min(2, len(q_only))


def check_breakthrough(d):
    """破模板化：拆穿一个真旧模板 → 给一个能直接说的破模板 → 在真题里真的用上。

    B1 旧模板必须命中历史空话；B2 新写的答案里不得再出现该空话；
    B3 三步必须原样落在破模板原文与真题示范里；B4 示范段必须换题干细节（不能复制原文）；
    B5 篇幅红线（一期只留干货）；B6 禁注水标语；B7 禁生造词/黑话/简写（要让小白一看就懂）；
    节奏只 WARN。
    """
    fails, warns = [], []
    ot = d.get("old_template") if isinstance(d.get("old_template"), dict) else {}
    bt = d.get("break_template") if isinstance(d.get("break_template"), dict) else {}
    demo = d.get("demo") if isinstance(d.get("demo"), dict) else {}
    quote = str(ot.get("quote", ""))
    why = str(ot.get("why", ""))
    trigger = str(bt.get("trigger", ""))
    text = str(bt.get("text", ""))
    assembled = str(demo.get("assembled", ""))
    note = str(demo.get("note", ""))
    recap = str(d.get("recap", ""))
    raw_sk = bt.get("skeleton")
    skeleton = ([str(x).strip() for x in raw_sk if str(x).strip()]
                if isinstance(raw_sk, list) else [])

    # B1 旧模板是真实、烂大街的空话
    hits = [w for w in BREAKTHROUGH_CLICHES if w in quote]
    if len(hits) < 2:
        fails.append("B1 旧模板至少命中 2 条约定的通用空话（如 监管不到位＋法规不完善＋意识不强）；"
                     "「破模板化」拆的必须是真模板，不能自造稻草人")
    if _cn_len(quote) > 60:
        fails.append(f"B1 旧模板引用 {_cn_len(quote)} 字，超 60 字（只引那句空话，不写小作文）")

    # B2 新写的答案里不得再退回旧空话（why 允许引用旧模板，故只查答案文本）
    answer_new = text + assembled + recap
    for w in BREAKTHROUGH_CLICHES:
        if w in answer_new:
            fails.append(f"B2 破模板或真题示范里又出现了旧模板原句「{w}」——只换了说法，没换内容")

    # B3 三步说法可跟读、可复用：互不相同、按序出现在破模板原文与真题示范
    if len(skeleton) != 3:
        fails.append("B3 三步必须是 3 条短句")
    elif len(set(skeleton)) != 3:
        fails.append("B3 三步必须互不相同（同义反复不算三步）")
    else:
        for label, hay in (("破模板原文", text), ("真题示范", assembled)):
            pos = []
            for s in skeleton:
                idx = hay.find(s)
                if idx < 0:
                    fails.append(f"B3 三步「{s}」没有出现在{label}里（三步与{label}对不上）")
                else:
                    pos.append(idx)
            if len(pos) == 3 and pos != sorted(pos):
                fails.append(f"B3 三步在{label}里的出现顺序与 skeleton 不一致（按 A→B→C 依次写）")

    # B4 真题示范＝换成这道题的话，不是复制破模板原文
    if text and assembled and len(skeleton) == 3:
        a = _strip_skeleton(text, skeleton)
        b = _strip_skeleton(assembled, skeleton)
        if a and b:
            sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
            blocks = [blk.size for blk in sm.get_matching_blocks() if blk.size >= 6]
            cov = sum(blocks) / len(b)
            if cov > 0.50:
                fails.append(f"B4 去掉三步后，真题示范仍有 {cov:.0%} 逐字来自破模板原文（>50%）：没有换成这道题的话")
            if blocks and max(blocks) > 20:
                fails.append(f"B4 真题示范与破模板原文最长连续相同 {max(blocks)} 字（>20）：整句照搬")
    overlap, need = _question_overlap(str(demo.get("question", "")), text, assembled)
    if need and len(overlap) < need:
        fails.append(f"B4 真题示范没有用上题干里的具体内容（题干独有二字片段命中 {len(overlap)}/{need}），没有落到这道题")

    # B5 篇幅红线：一期只留干货
    fields = {"why": why, "trigger": trigger, "text": text, "assembled": assembled,
              "note": note, "recap": recap}
    for k, limit in (("cover_title", 24), ("cover_line2", 24)):
        n = _cn_len(d.get(k, ""))
        if n > limit:
            fails.append(f"B5 {k} 共 {n} 字，超上限 {limit} 字（封面只放一句钩子）")
    for k, v in fields.items():
        n = _cn_len(v)
        if n > BREAKTHROUGH_MAX[k]:
            fails.append(f"B5 {k} 共 {n} 字，超上限 {BREAKTHROUGH_MAX[k]} 字（先删重复，再留判断）")
        if k in BREAKTHROUGH_MIN and n < BREAKTHROUGH_MIN[k]:
            fails.append(f"B5 {k} 只有 {n} 字，不足 {BREAKTHROUGH_MIN[k]} 字（破模板/示范不能是一句口号）")
    total = sum(_cn_len(v) for v in fields.values())
    if total > BREAKTHROUGH_TOTAL_MAX:
        fails.append(f"B5 六段正文合计 {total} 字，超总上限 {BREAKTHROUGH_TOTAL_MAX} 字（参考帖的毛病就是太长）")

    # B6 注水标语
    check_text = "。".join([trigger, text, assembled, note, recap])
    for w in (*BANNED, *BT_SLOGANS):
        if w in check_text:
            fails.append(f"B6 命中注水标语「{w}」")

    # B7 说人话：禁生造词、黑话、圈内简写（小白要一看就懂）
    # 扫描范围覆盖读者在图上能看到的文字；old_template.quote 与 demo.question 是原话引用，排除。
    plain_fields = [str(d.get(k, "")) for k in ("cover_title", "cover_line2", "recap", "cta")]
    plain_fields += [why, trigger, text, assembled, note]
    plain_text = "。".join(plain_fields)
    for w in BT_PLAIN_BANNED:
        if w in plain_text:
            fails.append(f"B7 出现生造词/黑话/简写「{w}」：换成大白话（例：坑老→骗老人的钱）")

    # 节奏只提示，不阻断
    sents = sentences(check_text)
    if sents:
        avg = sum(len(s) for s in sents) / len(sents)
        mx = max(len(s) for s in sents)
        short_ratio = sum(1 for s in sents if len(s) <= 12) / len(sents)
        if avg > 32:
            warns.append(f"节奏 平均句长 {avg:.1f} 字（建议 ≤32）")
        if mx > 55:
            warns.append(f"节奏 最长句 {mx} 字（建议 ≤55）")
        if short_ratio < 0.15:
            warns.append(f"节奏 短句占比 {short_ratio:.0%}（建议 ≥15%，长短交替）")
    return fails, warns

def main(argv=None):
    ap = argparse.ArgumentParser(description="内容反程序化门禁")
    ap.add_argument("--mode", choices=["answer", "tips", "breakthrough"], required=True)
    ap.add_argument("--final", required=True)
    args = ap.parse_args(argv)
    d = json.loads(open(args.final, encoding="utf-8").read())
    if args.mode == "answer":
        fails, warns = check_answer(d)
    elif args.mode == "breakthrough":
        fails, warns = check_breakthrough(d)
    else:
        fails, warns = check_tips(d)
    for w in warns:
        print(f"[WARN] {w}")
    for f in fails:
        print(f"[FAIL] {f}")
    if fails:
        print(f"共 {len(fails)} 项 FAIL，返工后再跑")
        return 1
    print(f"[PASS] 无 FAIL（{len(warns)} 项 WARN）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
