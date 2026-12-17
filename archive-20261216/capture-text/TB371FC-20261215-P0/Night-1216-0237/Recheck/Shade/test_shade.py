import unittest

import shade


def run(text):
    return shade.render(shade.parse_lines(text))


class ShadeTest(unittest.TestCase):
    def test_same_downtime_cross_display_split(self):
        text = (
            "I/ShadeTouchLog: SceneContainer, type=DOWN, downtime=100, displayId=0, result=true\n"
            "I/ShadeTouchLog: SceneContainer, type=UP, downtime=100, displayId=0, result=true\n"
            "I/ShadeTouchLog: SceneContainer, type=DOWN, downtime=100, displayId=2, result=true\n"
            "I/ShadeTouchLog: SceneContainer, type=UP, downtime=100, displayId=2, result=true\n"
        )
        self.assertEqual(set(shade.parse_lines(text)), {(100, 0), (100, 2)})
        out = run(text)
        self.assertIn("displayId=0", out)
        self.assertIn("displayId=2", out)

    def test_missing_display_separate_from_zero(self):
        text = ("I/ShadeTouchLog: SceneContainer, type=DOWN, downtime=5, displayId=0\n"
                "I/ShadeTouchLog: SceneContainer, type=DOWN, downtime=5\n")
        self.assertEqual(set(shade.parse_lines(text)), {(5, 0), (5, None)})
        out = run(text)
        self.assertIn("displayId=未记录", out)
        self.assertIn("displayId=0", out)

    def test_privacy_extra_fields_not_echoed(self):
        text = (
            "I/ShadeTouchLog: view=SceneContainer, type=MOVE, downtime=9, displayId=0, "
            "result=true, title=SecretTitle, text=123456, pkg=com.tencent.mm, x=2722, y=2\n"
            "I/ShadeTouchLog: view=PhoneStatusBarView, type=DOWN, downtime=9, title=OtherSecret\n"
        )
        out = run(text)
        for secret in ("SecretTitle", "123456", "com.tencent.mm", "2722", "OtherSecret"):
            self.assertNotIn(secret, out)
        for key in ("title=", "type=", "view=", "result", "PhoneStatusBarView"):
            self.assertNotIn(key, out.lower())

    def test_result_true_not_treated_as_expanded(self):
        text = "I/ShadeTouchLog: Touch: view=SceneContainer, type=UP, downtime=7, result=true\n"
        out = run(text)
        for token in ("result", "expanded", "展开"):
            self.assertNotIn(token, out.lower())
        self.assertIn("终止状态: UP", out)

    def test_missing_upstream_detected(self):
        text = ("I/ShadeTouchLog: SceneWindowRootView, type=DOWN, downtime=3\n"
                "I/ShadeTouchLog: SceneContainer, type=MOVE, downtime=3\n")
        out = run(text)
        self.assertIn("实际层次: SceneWindowRootView -> SceneContainer", out)
        self.assertIn("缺失上游: StatusBarRoot(cached), StatusBarRoot", out)
        self.assertIn("终止状态: 未终止", out)

    def test_cancel_and_incomplete_terminals(self):
        text = ("I/ShadeTouchLog: SceneContainer, type=DOWN, downtime=1\n"
                "I/ShadeTouchLog: SceneContainer, type=CANCEL, downtime=1\n"
                "I/ShadeTouchLog: SceneContainer, type=DOWN, downtime=2\n")
        out = run(text)
        self.assertIn("downtime=1 displayId=未记录", out)
        self.assertIn("终止状态: CANCEL", out)
        self.assertEqual(out.count("终止状态: 未终止"), 1)
        self.assertIn("downtime=2 displayId=未记录", out)

    def test_cached_stage_and_canonical_order(self):
        text = ("I/ShadeTouchLog: SceneContainer, type=MOVE, downtime=11\n"
                "Touch: view=StatusBarRoot(cached), type=DOWN, downtime=11\n"
                "I/ShadeTouchLog: SceneContainer, type=DOWN, downtime=11\n")
        out = run(text)
        self.assertIn("实际层次: StatusBarRoot(cached) -> SceneContainer", out)
        self.assertIn("StatusBarRoot(cached)[DOWN]", out)
        self.assertIn("SceneContainer[DOWN,MOVE]", out)
        self.assertIn("缺失上游: StatusBarRoot, SceneWindowRootView", out)

    def test_full_chain_no_missing_upstream(self):
        text = (
            "I/ShadeTouchLog: StatusBarRoot(cached), type=DOWN, downtime=20\n"
            "I/ShadeTouchLog: StatusBarRoot, type=DOWN, downtime=20\n"
            "I/ShadeTouchLog: StatusBarRoot, type=MOVE, downtime=20\n"
            "I/ShadeTouchLog: SceneWindowRootView, type=MOVE, downtime=20\n"
            "I/ShadeTouchLog: SceneContainer, type=MOVE, downtime=20\n"
            "I/ShadeTouchLog: SceneContainer, type=UP, downtime=20\n"
        )
        out = run(text)
        self.assertIn("实际层次: StatusBarRoot(cached) -> StatusBarRoot -> "
                      "SceneWindowRootView -> SceneContainer", out)
        self.assertIn("缺失上游: 无", out)
        self.assertIn("终止状态: UP", out)

    def test_unrelated_and_malformed_lines_ignored(self):
        text = ("I/ShadeTouchLog: SceneContainer, type=DOWN\n"
                "I/Other: SceneContainer, type=DOWN, downtime=1\n"
                "I/ShadeTouchLog: UnknownView, type=DOWN, downtime=1\n")
        self.assertEqual(shade.parse_lines(text), {})
        self.assertIn("未找到匹配", run(text))

    def test_raw_threadtime_prefix_parsed(self):
        text = (
            "12-15 07:02:18.091 D systemui.shade.touch: Touch: view=SceneContainer, "
            "type=MOVE, downtime=1498621, result=true\n"
            "12-15 07:02:18.100 D systemui.shade.touch: Touch: view=StatusBarRoot(cached), "
            "type=DOWN, downtime=1498621, result=true\n"
        )
        groups = shade.parse_lines(text)
        self.assertEqual(set(groups), {(1498621, None)})
        out = run(text)
        self.assertIn("downtime=1498621 displayId=未记录", out)
        self.assertIn("实际层次: StatusBarRoot(cached) -> SceneContainer", out)
        self.assertIn("SceneContainer[MOVE]", out)
        self.assertIn("终止状态: 未终止", out)

    def test_raw_missing_display_not_mixed_with_display(self):
        text = (
            "12-15 07:02:18.091 D systemui.shade.touch: Touch: view=SceneContainer, "
            "type=DOWN, downtime=77, displayId=0, result=true\n"
            "12-15 07:02:18.092 D systemui.shade.touch: Touch: view=SceneContainer, "
            "type=DOWN, downtime=77, result=true\n"
        )
        self.assertEqual(set(shade.parse_lines(text)), {(77, 0), (77, None)})
        out = run(text)
        self.assertIn("downtime=77 displayId=未记录", out)
        self.assertIn("downtime=77 displayId=0", out)
        self.assertEqual(out.count("组 downtime=77"), 2)

    def test_raw_privacy_and_unrelated_text_rejected(self):
        text = (
            "12-15 07:02:18.091 D systemui.shade.touch: Touch: view=SceneContainer, "
            "type=MOVE, downtime=9, result=true, title=SecretTitle, text=123456, "
            "pkg=com.tencent.mm, x=2722, y=2\n"
            "12-15 07:02:18.091 D systemui.other: Touch: view=SceneContainer, "
            "type=DOWN, downtime=8, title=OtherSecret\n"
            "random text view=SceneContainer, type=DOWN, downtime=7, displayId=0\n"
            "12-15 07:02:18.091 D systemui.other: SceneContainer, type=DOWN, downtime=6\n"
            "D systemui.shade.touch: not a touch log for SceneContainer, type=DOWN, downtime=5\n"
        )
        self.assertEqual(set(shade.parse_lines(text)), {(9, None)})
        out = run(text)
        for secret in ("SecretTitle", "123456", "com.tencent.mm", "2722", "OtherSecret",
                       "random text", "not a touch log"):
            self.assertNotIn(secret, out)
        for key in ("title=", "type=", "view=", "result", "downtime=8", "downtime=7",
                    "downtime=6", "downtime=5"):
            self.assertNotIn(key, out.lower())


if __name__ == "__main__":
    unittest.main()
