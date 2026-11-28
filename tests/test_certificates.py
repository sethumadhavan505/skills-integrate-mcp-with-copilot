import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from app import (  # noqa: E402
    certificate_records,
    get_certificate,
    get_certificates,
    publish_certificate,
)
from fastapi import HTTPException


class CertificateTests(unittest.TestCase):
    def test_participant_receives_published_certificate(self):
        certificate = get_certificate("Chess Club", "daniel@mergington.edu")
        self.assertEqual(certificate["certificate_type"], "Certificate of Participation")
        self.assertEqual(certificate["student_name"], "Daniel")

    def test_first_place_text_is_in_certificate(self):
        certificate = get_certificate("Chess Club", "michael@mergington.edu")
        self.assertEqual(certificate["status"], "first")
        self.assertEqual(certificate["certificate_type"], "First Place")
        self.assertIn("First Place", certificate["achievement_text"])

    def test_unpublished_activity_has_no_certificate(self):
        with self.assertRaises(HTTPException) as error:
            get_certificate("Math Club", "james@mergington.edu")
        self.assertEqual(error.exception.status_code, 404)

    def test_student_cannot_view_another_students_certificate(self):
        with self.assertRaises(HTTPException) as error:
            get_certificate("Chess Club", "daniel@mergington.edu", "michael@mergington.edu")
        self.assertEqual(
            error.exception.detail,
            "Not authorized to view another student's certificate",
        )

    def test_staff_can_publish_and_view_a_result(self):
        result = publish_certificate(
            "Math Club",
            "coach@mergington.edu",
            student_email="james@mergington.edu",
            result="second",
        )
        self.assertIn("published", result["message"])
        certificate = get_certificate(
            "Math Club",
            "coach@mergington.edu",
            student_email="james@mergington.edu",
        )
        self.assertEqual(certificate["status"], "second")
        certificate_records.pop("Math Club")

    def test_only_student_access_is_restricted_to_participants(self):
        certificates = get_certificates("daniel@mergington.edu")
        self.assertTrue(any(item["activity"] == "Chess Club" for item in certificates))
        certificates = get_certificates("not-a-participant@mergington.edu")
        self.assertEqual(certificates, [])


if __name__ == "__main__":
    unittest.main()
