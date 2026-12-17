import os
import tempfile
import unittest

import events


def write_logs(tmp, first, second):
    a = os.path.join(tmp, "a.log")
    b = os.path.join(tmp, "b.log")
    with open(a, "w", encoding="utf-8") as f:
        f.write("\n".join(first) + "\n")
    with open(b, "w", encoding="utf-8") as f:
        f.write("\n".join(second) + "\n")
    return [a, b]


class EventsTest(unittest.TestCase):
    def test_real_logs_actual_times_and_counts(self):
        ev = events.collect(events.read_lines(["sample.log", "clock.log"]))
        self.assertEqual([(t, c) for t, _, c in ev], [
            (612695, "PHY_TIMEOUT"),
            (735072, "PIPE_DISABLED"),
            (735072, "PIPE_UNPREPARED"),
            (825924, "PHY_TIMEOUT"),
            (825942, "PIPE_DISABLED"),
            (825942, "PIPE_UNPREPARED"),
            (825953, "PHY_TIMEOUT"),
            (989958, "EP0OUT_FAIL"),
            (995322, "PIPE_DISABLED"),
            (995323, "PIPE_UNPREPARED"),
        ])
        counts, first = events.summarize(ev)
        self.assertEqual(counts, {"PHY_TIMEOUT": 3, "PIPE_DISABLED": 3,
                                  "PIPE_UNPREPARED": 3, "EP0OUT_FAIL": 1})
        self.assertEqual(first, 612695)

    def test_real_logs_raw_microsecond_ordering(self):
        ev = events.collect(events.read_lines(["sample.log", "clock.log"]))
        self.assertEqual([(t, us, c) for t, us, c in ev], [
            (612695, 695173, "PHY_TIMEOUT"),
            (735072, 72337, "PIPE_DISABLED"),
            (735072, 72625, "PIPE_UNPREPARED"),
            (825924, 924511, "PHY_TIMEOUT"),
            (825942, 942615, "PIPE_DISABLED"),
            (825942, 942901, "PIPE_UNPREPARED"),
            (825953, 953607, "PHY_TIMEOUT"),
            (989958, 958379, "EP0OUT_FAIL"),
            (995322, 322866, "PIPE_DISABLED"),
            (995323, 323129, "PIPE_UNPREPARED"),
        ])
        # 825.942901 is truncated (not rounded) to 825942 ms, and the raw
        # microsecond ordering within that millisecond is preserved.
        disabled = ev[4]
        unprepared = ev[5]
        self.assertEqual(disabled, (825942, 942615, "PIPE_DISABLED"))
        self.assertEqual(unprepared, (825942, 942901, "PIPE_UNPREPARED"))
        self.assertLess(disabled[1], unprepared[1])

    def test_duplicate_records_collapse_across_logs(self):
        line = "[  735.072337] gcc_usb3_prim_phy_pipe_clk already disabled"
        ev = events.collect([line, line, line + "\n"])
        self.assertEqual(len(ev), 1)

    def test_out_of_order_input_is_sorted_by_kernel_time(self):
        lines = [
            "[  900.000001] gcc_usb3_prim_phy_pipe_clk already unprepared",
            "[  100.500000] qcom-qmp-combo-phy 88e8000.phy: phy initialization timed-out",
            "[  200.000000] gcc_usb3_prim_phy_pipe_clk already disabled",
        ]
        ev = events.collect(lines)
        self.assertEqual([(t, c) for t, _, c in ev], [
            (100500, "PHY_TIMEOUT"),
            (200000, "PIPE_DISABLED"),
            (900000, "PIPE_UNPREPARED"),
        ])

    def test_missing_categories_report_zero_and_none(self):
        ev = events.collect([])
        counts, first = events.summarize(ev)
        self.assertEqual(counts["EP0OUT_FAIL"], 0)
        self.assertEqual(counts["PHY_TIMEOUT"], 0)
        self.assertIsNone(first)
        self.assertIn("first PHY timeout: none", events.format_report(ev))

    def test_noise_and_unrelated_lines_are_ignored(self):
        lines = [
            "[  735.072523] qmp_combo_typec_mux_set+0xcc/0x2a8 [phy_qcom_qmp_combo]",
            "[  612.774623] xhci-hcd xhci-hcd.2.auto: new USB bus registered",
            "garbage without timestamp",
            "[  989.958379] dwc3 a600000.usb: failed to enable ep0out",
        ]
        ev = events.collect(lines)
        self.assertEqual([(t, c) for t, _, c in ev], [(989958, "EP0OUT_FAIL")])

    def test_output_hides_raw_text_and_never_pairs_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = write_logs(tmp, [
                "[  10.000400] dwc3 a600000.usb: failed to enable ep0out",
            ], [
                "[  10.000100] qcom-qmp-combo-phy 88e8000.phy: phy initialization timed-out",
                "[  10.000200] gcc_usb3_prim_phy_pipe_clk already disabled",
            ])
            report = events.format_report(events.collect(events.read_lines(paths)))
        for raw in ("qcom", "88e8000", "gcc_usb3", "dwc3", "already", "timed-out"):
            self.assertNotIn(raw, report)
        self.assertIn("cannot prove causation or pairing", report)
        self.assertEqual(report.count("PHY_TIMEOUT"), 2)  # event line + count line


if __name__ == "__main__":
    unittest.main()
