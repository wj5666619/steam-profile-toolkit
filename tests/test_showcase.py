"""展柜类型/参数构造/槽位解析离线单测（不发请求）。"""
import unittest

from wj5666619.services.workshop import showcase


class ShowcaseContractTests(unittest.TestCase):
    def test_endpoint_appends_segment(self):
        self.assertEqual(
            showcase.endpoint("https://steamcommunity.com/id/EN54188/"),
            "https://steamcommunity.com/id/EN54188/ajaxsetshowcaseconfig",
        )
        self.assertEqual(
            showcase.endpoint("https://steamcommunity.com/id/EN54188"),
            "https://steamcommunity.com/id/EN54188/ajaxsetshowcaseconfig",
        )

    def test_build_config_carries_workshop_fields(self):
        params = showcase.build_config(
            showcase.SHOWCASE_MY_WORKSHOP, "0", 0, 480, "3768265073", "sid-abc"
        )
        self.assertEqual(
            params,
            {
                "customization_type": "12",
                "purchaseid": "0",
                "slot": "0",
                "sessionid": "sid-abc",
                "appid": "480",
                "publishedfileid": "3768265073",
            },
        )

    def test_build_config_missing_workshop_keys_are_optional(self):
        params = showcase.build_config(2, "0", 1, 440, None, "sid")
        self.assertNotIn("publishedfileid", params)
        self.assertEqual(params["appid"], "440")

    def test_parse_slot_json_tolerates_bad_input(self):
        self.assertEqual(showcase.parse_slot_json(None), {})
        self.assertEqual(showcase.parse_slot_json(""), {})
        self.assertEqual(showcase.parse_slot_json("not-json"), {})
        self.assertEqual(showcase.parse_slot_json("[1,2]"), {})
        data = showcase.parse_slot_json(
            '{"slot":3,"appid":480,"publishedfileid":"123"}'
        )
        self.assertEqual(data["slot"], 3)

    def test_slot_map_and_occupied(self):
        raw = [
            '{"slot":0,"appid":480,"publishedfileid":"111"}',
            '{"slot":1,"appid":480,"publishedfileid":null}',
            '{"slot":2,"appid":781810}',
        ]
        smap = showcase.slot_map(raw)
        self.assertEqual(set(smap), {0, 1, 2})
        self.assertEqual(showcase.occupied_slots(raw), {0: "111"})

    def test_is_success(self):
        self.assertTrue(showcase.is_success({"result": 1}))
        self.assertFalse(showcase.is_success({"result": 0}))
        self.assertFalse(showcase.is_success(None))
        self.assertFalse(showcase.is_success({}))


if __name__ == "__main__":
    unittest.main()
