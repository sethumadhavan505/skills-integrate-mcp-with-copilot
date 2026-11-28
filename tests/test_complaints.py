import base64
import json
import os
import sys
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.security import HTTPBasicCredentials

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import app


class ComplaintWorkflowTests(unittest.TestCase):
    def setUp(self):
        app.complaints.clear()
        self.users = {
            "student@mergington.edu": {"password": "student-pass", "role": "student"},
            "other@mergington.edu": {"password": "other-pass", "role": "student"},
            "staff@mergington.edu": {"password": "staff-pass", "role": "staff"},
        }
        self.environment = patch.dict(os.environ, {"SCHOOL_USERS": json.dumps(self.users)})
        self.environment.start()
        self.student = self.authenticate("student@mergington.edu", "student-pass")
        self.other_student = self.authenticate("other@mergington.edu", "other-pass")
        self.staff = self.authenticate("staff@mergington.edu", "staff-pass")

    def tearDown(self):
        self.environment.stop()
        app.complaints.clear()

    @staticmethod
    def authenticate(username, password):
        return app.get_current_user(
            HTTPBasicCredentials.model_validate(
                {"username": username, "password": password}
            )
        )

    def test_student_complaint_with_activity_and_attachment_has_private_thread(self):
        data = b"supporting document"
        complaint = app.create_complaint(
            app.ComplaintCreate(
                subject="Issue with activity",
                details="Please help",
                activity="Chess Club",
                attachment_name="../support.txt",
                attachment_content_base64=base64.b64encode(data).decode(),
            ),
            self.student,
        )

        self.assertEqual(complaint["status"], "New")
        self.assertEqual(complaint["activity"], "Chess Club")
        self.assertEqual(complaint["attachment_name"], "support.txt")
        self.assertNotIn("attachment", complaint)
        self.assertEqual(len(app.get_complaints(self.student)), 1)
        self.assertEqual(app.get_complaints(self.other_student), [])
        with self.assertRaises(HTTPException) as error:
            app.get_complaint(complaint["id"], self.other_student)
        self.assertEqual(error.exception.status_code, 404)

        download = app.download_complaint_attachment(complaint["id"], self.student)
        self.assertEqual(download.body, data)

    def test_staff_can_reply_update_status_and_view_all_threads(self):
        complaint = app.create_complaint(
            app.ComplaintCreate(subject="Concern", details="Details"),
            self.student,
        )
        app.reply_to_complaint(
            complaint["id"], app.ComplaintReply(message="We will look into this."),
            self.staff,
        )
        updated = app.update_complaint(
            complaint["id"], app.ComplaintUpdate(status="Processing"), self.staff
        )

        self.assertEqual(updated["status"], "Processing")
        self.assertEqual(updated["replies"][0]["author"], "staff@mergington.edu")
        self.assertEqual(len(app.get_complaints(self.staff)), 1)

    def test_students_cannot_reply_and_invalid_activity_is_rejected(self):
        complaint = app.create_complaint(
            app.ComplaintCreate(subject="Concern", details="Details"),
            self.student,
        )
        with self.assertRaises(HTTPException) as error:
            app.reply_to_complaint(
                complaint["id"], app.ComplaintReply(message="Unauthorized"), self.student
            )
        self.assertEqual(error.exception.status_code, 403)

        with self.assertRaises(HTTPException) as error:
            app.create_complaint(
                app.ComplaintCreate(
                    subject="Concern", details="Details", activity="Unknown activity"
                ),
                self.student,
            )
        self.assertEqual(error.exception.status_code, 404)

    def test_unknown_credentials_are_rejected(self):
        with self.assertRaises(HTTPException) as error:
            self.authenticate("student@mergington.edu", "wrong")
        self.assertEqual(error.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
