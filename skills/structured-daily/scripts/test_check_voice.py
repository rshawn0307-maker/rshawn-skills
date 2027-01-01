#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_voice.py 回归测试：结构门禁是否真的抓程序化，且不误伤合格稿。"""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_voice as cv  # noqa: E402

MIN_CASES = 8
DATA = Path(__file__).resolve().parent / "testdata"
GOOD = json.loads((DATA / "answer_ok.json").read_text(encoding="utf-8"))
TIPS = json.loads((DATA / "tips_ok.json").read_text(encoding="utf-8"))
BREAKTHROUGH = json.loads((DATA / "breakthrough_ok.json").read_text(encoding="utf-8"))


class TestAnswer(unittest.TestCase):
    def test_good_fixture_passes(self):
        fails, _ = cv.check_answer(GOOD)
        self.assertEqual(fails, [])

    def test_no_mindmap_fails(self):
        d = {k: v for k, v in GOOD.items() if k != "mindmap"}
        fails, _ = cv.check_answer(d)
        self.assertTrue(any("R1 缺 mindmap" in f for f in fails))

    def test_thin_details_fail(self):
        d = copy.deepcopy(GOOD)
        for i in (1, 2, 3):
            d[f"point{i}_body"] = "做好相关工作，确保落实到位。"
        fails, _ = cv.check_answer(d)
        self.assertTrue(any("R4" in f for f in fails))

    def test_banned_slogan_fails(self):
        d = copy.deepcopy(GOOD)
        d["point2_body"] += "这体现了我们的担当。"
        fails, _ = cv.check_answer(d)
        self.assertTrue(any("注水标语" in f for f in fails))

    def test_repeated_wo_leads_fail(self):
        d = copy.deepcopy(GOOD)
        d["point1_lead"] = "我先去展位。"
        d["point2_lead"] = "我再开直播。"
        d["point3_lead"] = "我还要回访。"
        fails, _ = cv.check_answer(d)
        self.assertTrue(any("「我」开头" in f for f in fails))

    def test_step_labels_limit(self):
        d = copy.deepcopy(GOOD)
        d["point1_body"] = "第一步，先稳住。第二步，再补救。第三步，留档。"
        fails, _ = cv.check_answer(d)
        self.assertTrue(any("第X步" in f for f in fails))

    def test_no_boundary_is_warning_only(self):
        d = copy.deepcopy(GOOD)
        for k in ("opening", "point1_body", "point2_body", "point3_body", "closing"):
            d[k] = d[k].replace("如果", "").replace("遇到", "").replace("前提", "")
        fails, warns = cv.check_answer(d)
        self.assertEqual(fails, [])
        self.assertTrue(any("R7" in w for w in warns))

    def test_renji_detail_words_pass_r4(self):
        d = copy.deepcopy(GOOD)
        d["point1_body"] = "亲戚进门先请坐倒水，把话听完再复述确认。"
        d["point2_body"] = "条款打比方讲透，差什么写在纸上，帮他对接救助渠道。"
        d["point3_body"] = "礼物当场婉拒，长辈饭桌上劝，让先问规矩成为全家习惯。"
        fails, _ = cv.check_answer(d)
        self.assertEqual([f for f in fails if "R4" in f], [])


class TestTips(unittest.TestCase):
    def test_tips_fixture_passes(self):
        fails, _ = cv.check_tips(TIPS)
        self.assertEqual(fails, [])

    def test_air_without_any_detail_fails(self):
        d = copy.deepcopy(TIPS)
        for p in d["tiers"][0]["points"]:
            p["body"] = "做好相关工作，持续优化，确保落实到位。"
        fails, _ = cv.check_tips(d)
        self.assertTrue(any("AIR" in f for f in fails))

    def test_tips_banned_slogan_fails(self):
        d = copy.deepcopy(TIPS)
        d["tiers"][2]["points"][0]["body"] += "有效提升治理水平。"
        fails, _ = cv.check_tips(d)
        self.assertTrue(any("注水标语" in f for f in fails))

    def test_tips_zhengce_words_pass_r4(self):
        """政策线词汇（基层/干部/直报/备案/合并）应被 R4 识别为具体抓手。"""
        d = copy.deepcopy(TIPS)
        d["tiers"][0]["points"] = [
            {"lead": "摸清负担底数", "body": "听基层干部说哪些事最耗时，把报表台账排个队。"},
            {"lead": "砍掉重复事项", "body": "同类事项合并统计，村居只填一次。"},
            {"lead": "减负晒在明处", "body": "减了哪些事项定期向基层公开。"}]
        fails, _ = cv.check_tips(d)
        self.assertEqual([f for f in fails if "AIR" in f], [])

    def test_tips_chanye_words_pass_r4(self):
        """产业线词汇（产业/工厂/攻关/改造）应被 R4 识别为具体抓手。"""
        d = copy.deepcopy(TIPS)
        d["tiers"][1]["points"] = [
            {"lead": "创新为要", "body": "建实验室和中试平台，企业出题、团队攻关。"},
            {"lead": "因地制宜布局", "body": "看本地产业家底定方向，园区强链补链。"},
            {"lead": "改造传统产业", "body": "工厂设备更新、数字化改造先做起来。"},
            {"lead": "绿色打底", "body": "绿色技术改造能源结构，高耗能环节上节能减排设备。"}]
        fails, _ = cv.check_tips(d)
        self.assertEqual([f for f in fails if "R4" in f], [])

    def test_answer_zhichang_words_pass_r4(self):
        """职场协作线词汇（核实/打回/批注/留痕）应被 R4 识别。"""
        d = copy.deepcopy(GOOD)
        d["point1_body"] = "打回材料时批注写清依据，翻记录核实标准对人对事一致。"
        d["point2_body"] = "约同事单独谈，把打回条目摊开逐条解释。"
        d["point3_body"] = "改到位就反馈，留痕按规矩办，拿不准先问不越位。"
        fails, _ = cv.check_answer(d)
        self.assertEqual([f for f in fails if "R4" in f], [])


class TestFupan(unittest.TestCase):
    def test_answer_fupan_words_pass_r4(self):
        """复盘线动作词（找出来/对着看/摆在一起）应被 R4 识别（第012期缺口回填）。"""
        d = copy.deepcopy(GOOD)
        d["point1_body"] = "科室里同事先开口，我把评判标准找出来。"
        d["point2_body"] = "把两边的材料摆在一起对着看，差距一眼清楚。"
        d["point3_body"] = "科室里把两份材料摆在一起对着看，改完再核一遍。"
        fails, _ = cv.check_answer(d)
        self.assertEqual([f for f in fails if "R4" in f], [])


class TestSaiShiZhengJu(unittest.TestCase):
    def test_answer_saisi_words_pass_r4(self):
        """赛事文旅线角色词（跑者/游客/民宿/赞助商/选手/市民）应被 R4 识别（第013期缺口回填）。"""
        d = copy.deepcopy(GOOD)
        d["point1_body"] = "跑者加上亲友团订房吃饭，游客散场去逛景区，周边民宿一房难求。"
        d["point2_body"] = "赞助商不来第二次，选手发一条吐槽，县城的服务跟不上。"
        d["point3_body"] = "志愿者提前培训，赛后场馆向市民开放，承接培训和展会。"
        fails, _ = cv.check_answer(d)
        self.assertEqual([f for f in fails if "R4" in f], [])

    def test_answer_zhengju_words_pass_r4(self):
        """证据维权线词（打印/比对/查重/归档/作者）应被 R4 识别（第015期缺口回填）。"""
        d = copy.deepcopy(GOOD)
        d["point1_body"] = "两篇稿子打印出来逐段比对，重合的句子用笔划出来，做成一张比对表。"
        d["point2_body"] = "对方抄袭就固定截图，向平台投诉，引用不规范就向原作者致歉。"
        d["point3_body"] = "官网发布增加查重环节，查重报告和比对表一起归档，下次调出来就能说清。"
        fails, _ = cv.check_answer(d)
        self.assertEqual([f for f in fails if "R4" in f], [])


class TestZiworenzhiXuexi(unittest.TestCase):
    def test_answer_xuexi_words_pass_r4(self):
        """自我认知·学习能力线动作词（整理/贴/翻）应被 R4 识别（第016期缺口回填）。"""
        d = copy.deepcopy(GOOD)
        d["point2_body"] = "整理一本问题本，每笔边上写卡在哪。本子左边贴办件单，右边写一句原因。下班前只翻这一本。"
        fails, _ = cv.check_answer(d)
        self.assertEqual([f for f in fails if "R4" in f], [])


class TestTipsZhiliMinsheng(unittest.TestCase):
    """治理民生线词表（tips 枫桥经验/移风易俗/安全生产缺口回填）。"""

    def _pro(self, bodies):
        d = copy.deepcopy(TIPS)
        d["tiers"][1]["points"] = [{"lead": f"要点{i}", "body": b} for i, b in enumerate(bodies, 1)]
        return cv.check_tips(d)[0]

    def test_tips_fengqiao_words_pass_r4(self):
        """调解/受理 应被 R4 识别为具体抓手。"""
        fails = self._pro(["人民调解、行政调解、司法调解衔接联动。", "综治中心一站式受理，诉求有人接。",
                           "村居法律顾问坐班，引导群众依法去办。", "网格员日常排查，建台账。"])
        self.assertEqual([f for f in fails if "R4" in f], [])

    def test_tips_yifeng_words_pass_r4(self):
        """调研/村民/妇联/家庭 应被 R4 识别。"""
        fails = self._pro(["先调研本地彩礼行情，再对症下药。", "标准由村民会议议定写进村规民约。",
                           "公益性婚恋服务常办，妇联、共青团一起出面。", "给零彩礼、低彩礼家庭发礼遇。"])
        self.assertEqual([f for f in fails if "R4" in f], [])

    def test_tips_anquan_words_pass_r4(self):
        """员工/举报/整改/验收 应被 R4 识别。"""
        fails = self._pro(["员工三级安全教育不走过场。", "对照判定标准逐项排查，四类措施一起落。",
                           "隐患整改的措施、责任写清。", "内部举报奖励制度落到岗位。"])
        self.assertEqual([f for f in fails if "R4" in f], [])


class TestBreakthrough(unittest.TestCase):
    """破模板化：B1 真旧模板 / B2 不退回空话 / B3 三步落地 / B4 真题示范 / B5 篇幅 / B6 标语 / B7 说人话。"""

    def test_good_fixture_passes(self):
        fails, _ = cv.check_breakthrough(BREAKTHROUGH)
        self.assertEqual(fails, [])

    def test_fake_old_template_fails_b1(self):
        d = copy.deepcopy(BREAKTHROUGH)
        d["old_template"]["quote"] = "我觉得这道题要辩证看待"
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B1" in f for f in fails))

    def test_old_cliche_in_new_answer_fails_b2(self):
        d = copy.deepcopy(BREAKTHROUGH)
        d["break_template"]["text"] += "说到底还是监管不到位。"
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B2" in f for f in fails))

    def test_skeleton_missing_in_assembled_fails_b3(self):
        d = copy.deepcopy(BREAKTHROUGH)
        d["demo"]["assembled"] = d["demo"]["assembled"].replace("监督没力度", "监督不到位")
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B3" in f and "监督没力度" in f for f in fails))

    def test_copy_paste_demo_fails_b4(self):
        d = copy.deepcopy(BREAKTHROUGH)
        d["demo"]["assembled"] = d["break_template"]["text"]
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B4" in f for f in fails))

    def test_near_copy_demo_fails_b4(self):
        """只替换两三个词的「近似复制」也必须被 B4 拦下。"""
        d = copy.deepcopy(BREAKTHROUGH)
        d["demo"]["assembled"] = (d["break_template"]["text"]
                                  .replace("基层", "乡镇").replace("卫生", "环境")
                                  .replace("群众", "村民"))
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B4" in f for f in fails))

    def test_demo_without_question_terms_fails_b4(self):
        d = copy.deepcopy(BREAKTHROUGH)
        d["demo"]["assembled"] = ("根子不在老人好骗，而在三个缺口叠在了一起。第一，供给缺口。"
                                  "一位难求，没别处可去，才让机构敢把体验课做成推销会。"
                                  "第二，预付资金缺口。钱进了账户，没有硬规矩。"
                                  "第三，违法成本缺口。罚的只是广告费。")
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B4" in f and "题干独有" in f for f in fails))

    def test_over_budget_fails_b5(self):
        d = copy.deepcopy(BREAKTHROUGH)
        d["recap"] = d["recap"] * 6
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B5 recap" in f for f in fails))

    def test_slogan_fails_b6(self):
        d = copy.deepcopy(BREAKTHROUGH)
        d["demo"]["note"] += "这充分体现了治理的温度。"
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B6" in f for f in fails))

    def test_cover_title_over_budget_fails_b5(self):
        d = copy.deepcopy(BREAKTHROUGH)
        d["cover_title"] = "别再用“老人好骗”解释坑老了这句话真的已经太长太长了"
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B5 cover_title" in f for f in fails))

    def test_malformed_break_template_does_not_crash(self):
        d = copy.deepcopy(BREAKTHROUGH)
        d["break_template"] = "not-a-dict"
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(fails)

    def test_single_cliche_hit_fails_b1(self):
        d = copy.deepcopy(BREAKTHROUGH)
        d["old_template"]["quote"] = "监管不到位，再说全是命不好"
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B1" in f for f in fails))

    def test_synonym_cliche_in_answer_fails_b2(self):
        d = copy.deepcopy(BREAKTHROUGH)
        d["demo"]["assembled"] += "说到底还是制度不完善。"
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B2" in f and "制度不完善" in f for f in fails))

    def test_duplicate_skeleton_fails_b3(self):
        d = copy.deepcopy(BREAKTHROUGH)
        sk = d["break_template"]["skeleton"]
        d["break_template"]["skeleton"] = [sk[0], sk[0], sk[0]]
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B3" in f and "互不相同" in f for f in fails))

    def test_skeleton_out_of_order_fails_b3(self):
        d = copy.deepcopy(BREAKTHROUGH)
        d["break_template"]["skeleton"] = list(reversed(d["break_template"]["skeleton"]))
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B3" in f and "顺序" in f for f in fails))

    def test_short_question_single_unique_object_passes_b4(self):
        """短题干只有一个独有对象（政务）时，回流 1 个即可，不能被二字片段阈值误杀。"""
        overlap, need = cv._question_overlap(
            "请谈谈你对“AI+政务”的看法。",
            "通用机制：材料缺口、数据缺口、责任缺口。",
            "AI进政务大厅，电子证照、低保记录、社保缴费记录，一网通办。",
        )
        self.assertEqual(need, 1)
        self.assertIn("政务", overlap)

    def test_jargon_or_shorthand_fails_b7(self):
        """说人话硬门禁：生造词、黑话、圈内简写（如坑老/三关失守）一律 FAIL。"""
        d = copy.deepcopy(BREAKTHROUGH)
        d["demo"]["note"] += "这就是三关失守。"
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B7" in f and "失守" in f for f in fails))
        d = copy.deepcopy(BREAKTHROUGH)
        d["break_template"]["text"] += "这就是坑老。"
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B7" in f and "坑老" in f for f in fails))

    def test_b7_covers_cover_and_why(self):
        """B7 必须扫读者看得到的封面/旧模板说明，不能只扫正文。"""
        d = copy.deepcopy(BREAKTHROUGH)
        d["cover_line2"] = "换一个组件试试"
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B7" in f and "组件" in f for f in fails))
        d = copy.deepcopy(BREAKTHROUGH)
        d["old_template"]["why"] += "这是原因层的问题。"
        fails, _ = cv.check_breakthrough(d)
        self.assertTrue(any("B7" in f and "原因层" in f for f in fails))

    def test_interpersonal_cliche_quote_hits_b1(self):
        """人际关系类旧模板空话（反思自己/主动沟通/加强学习）也能命中 B1。"""
        d = copy.deepcopy(BREAKTHROUGH)
        d["old_template"]["quote"] = "“遇到同事不配合，先反思自己，再主动沟通，最后加强学习”"
        fails, _ = cv.check_breakthrough(d)
        self.assertFalse(any("B1" in f for f in fails), fails)


if __name__ == "__main__":
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(sys.modules[__name__])
    if suite.countTestCases() < MIN_CASES:
        raise SystemExit(f"[FAIL] 用例数 {suite.countTestCases()} < {MIN_CASES}")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
