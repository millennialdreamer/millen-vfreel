import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import json
import unittest

import voices_check as vc


class VoiceCheckTests(unittest.TestCase):
    def test_fetch_reads_result_mdcontent_without_network(self):
        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return json.dumps({"Result": {"MDContent": "| 名称 | 编号 |\n|帅哥|`BV411_streaming`|"}}).encode()

        content = vc.fetch_doc("https://example.invalid", opener=lambda *a, **k: Response())
        self.assertIn("BV411_streaming", content)

    def test_parse_old_and_new_rows(self):
        markdown = """
| 音色名称 | voice_type |
| --- | --- |
| 影视解说小帅 | `BV411_streaming` |
| 悬疑解说 2.0 | `zh_male_xuanyijieshuo_uranus_bigtts` |
"""
        result = vc.parse_voice_table(markdown)
        self.assertEqual(result["BV411_streaming"], "影视解说小帅")
        self.assertEqual(result["zh_male_xuanyijieshuo_uranus_bigtts"], "悬疑解说 2.0")

    def test_catalog_detects_missing_id_and_name_change(self):
        catalog = {"音色": [
            {"名字": "小帅", "提供方": "volc", "编号": "BV411_streaming", "官方名": "旧名"},
            {"名字": "悬疑", "提供方": "volc", "编号": "zh_male_xuanyijieshuo_uranus_bigtts", "官方名": "悬疑解说 2.0"},
            {"名字": "云希", "提供方": "azure", "编号": "zh-CN-YunxiNeural", "官方名": "Yunxi"},
        ]}
        old = vc.DocResult({"BV411_streaming": "影视解说小帅"})
        new = vc.DocResult({})
        messages, problems = vc.check_catalog(catalog, old, new)
        self.assertEqual(problems, 2)
        self.assertIn("官方名有变化", messages[0])
        self.assertIn("编号不在文档", messages[1])
        self.assertEqual(len(messages), 2)

    def test_unavailable_document_is_not_reported_as_removed(self):
        catalog = {"音色": [{"名字": "小帅", "提供方": "volc", "编号": "BV411_streaming", "官方名": "影视解说小帅"}]}
        messages, problems = vc.check_catalog(catalog, vc.DocResult({}, "offline"), vc.DocResult({}))
        self.assertIn("没核实", messages[0])
        self.assertNotIn("编号不在文档", messages[0])
        self.assertEqual(problems, 1)


if __name__ == "__main__":
    unittest.main()
