import copy
import unittest
from fastapi import HTTPException

from src import app as app_module


class ActivityResultsTests(unittest.TestCase):
    def setUp(self):
        self.activities = copy.deepcopy(app_module.activities)
        self.rules = app_module.point_rules.copy()
        app_module.staff_sessions.clear()
        app_module.activities["Chess Club"]["participants"].append("emma@mergington.edu")
        self.token = "test-token"
        app_module.staff_sessions.add(self.token)

    def tearDown(self):
        app_module.activities.clear()
        app_module.activities.update(self.activities)
        app_module.point_rules.update(self.rules)
        app_module.staff_sessions.clear()

    def test_result_publication_requires_staff(self):
        result = app_module.ActivityResult(
            summary="Chess tournament",
            first_place=["michael@mergington.edu"],
        )
        with self.assertRaises(HTTPException) as error:
            app_module.publish_result("Chess Club", result, None)
        self.assertEqual(error.exception.status_code, 401)

    def test_team_members_receive_configured_points_and_dashboard_rank(self):
        app_module.update_point_rules(
            app_module.PointRules(first=5, second=3, third=2, participation=1),
            "Bearer " + self.token,
        )
        result = app_module.ActivityResult(
            summary="Team chess tournament",
            first_place=["michael@mergington.edu", "daniel@mergington.edu"],
            participation=["emma@mergington.edu"],
        )
        record = app_module.publish_result("Chess Club", result, "Bearer " + self.token)

        self.assertEqual(
            [person["points"] for person in record["participants"]],
            [5, 5, 1],
        )
        michael = app_module.get_student_dashboard("michael@mergington.edu")
        self.assertEqual(michael["points"], 5)
        self.assertEqual(michael["rank"], 1)
        self.assertEqual(michael["recent_results"][0]["summary"], "Team chess tournament")

    def test_result_rejects_participants_not_signed_up(self):
        result = app_module.ActivityResult(
            summary="Chess tournament",
            first_place=["not-signed-up@mergington.edu"],
        )
        with self.assertRaises(HTTPException) as error:
            app_module.publish_result(
                "Chess Club", result, "Bearer " + self.token
            )
        self.assertEqual(error.exception.status_code, 400)

    def test_duplicate_outcomes_are_rejected(self):
        with self.assertRaises(ValueError):
            app_module.ActivityResult(
                summary="Chess tournament",
                first_place=["michael@mergington.edu"],
                second_place=["michael@mergington.edu"],
            )

    def test_staff_reports_are_protected(self):
        with self.assertRaises(HTTPException) as error:
            app_module.report_points(None)
        self.assertEqual(error.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
