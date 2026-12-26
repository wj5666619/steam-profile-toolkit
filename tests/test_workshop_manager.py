"""Desktop integration checks without opening Steam or sending requests."""
import unittest
from unittest.mock import Mock, patch

from selenium.common.exceptions import InvalidSessionIdException, UnexpectedAlertPresentException

from wj5666619.common.paths import workshop_manager_path
from wj5666619.jobs.workshop_manager import WorkshopManagerJob


class WorkshopManagerTests(unittest.TestCase):
    def test_login_injection_prompt_and_close(self):
        job = WorkshopManagerJob("Chrome")
        results = []
        job.done_sig.connect(results.append)
        driver = Mock()
        driver.execute_script.side_effect = [
            True, None, UnexpectedAlertPresentException(), False,
        ]
        with patch.object(job, "_new_driver", return_value=driver) as start:
            job.run()
        start.assert_called_once_with(keep_prompts=True)
        driver.get.assert_called_once_with("https://steamcommunity.com/my/")
        calls = driver.execute_script.call_args_list
        self.assertIn("window.g_rgProfileData?.steamid === window.g_steamID", calls[0].args[0])
        self.assertEqual(calls[1].args[0], workshop_manager_path().read_text(encoding="utf-8"))
        self.assertTrue(calls[1].args[1].startswith("data:image/png;base64,iVBOR"))
        self.assertEqual(calls[2], calls[3])
        self.assertFalse(driver.switch_to.mock_calls)
        driver.quit.assert_called_once()
        self.assertEqual(results, [""])

    def test_close_while_logging_in_stops_before_injection(self):
        job = WorkshopManagerJob("Edge")
        driver = Mock()
        driver.execute_script.side_effect = InvalidSessionIdException()
        results = []
        job.done_sig.connect(results.append)
        with patch.object(job, "_new_driver", return_value=driver):
            job.run()
        self.assertEqual(driver.execute_script.call_count, 1)
        driver.quit.assert_called_once()
        self.assertEqual(results, [""])

    def test_profile_lock_conflicts_then_releases(self):
        job1 = WorkshopManagerJob("Chrome")
        job2 = WorkshopManagerJob("Chrome")
        job1._begin_profile_lock()
        try:
            with self.assertRaises(RuntimeError):
                job2._begin_profile_lock()
        finally:
            job1._end_profile_lock()
        # 第一个任务释放后，第二个可正常获取
        job2._begin_profile_lock()
        job2._end_profile_lock()
        self.assertIsNone(job2._profile_lock)
