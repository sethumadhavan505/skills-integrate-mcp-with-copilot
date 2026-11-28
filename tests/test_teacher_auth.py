import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import manage_teachers
import teacher_auth
from app import app, require_teacher


class TeacherAuthTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.credentials_file = Path(self.temp_dir.name) / "teachers.json"
        self.original_credentials_file = teacher_auth.CREDENTIALS_FILE
        teacher_auth.CREDENTIALS_FILE = self.credentials_file

    def tearDown(self):
        teacher_auth.CREDENTIALS_FILE = self.original_credentials_file
        self.temp_dir.cleanup()

    def test_only_valid_teacher_credentials_authenticate(self):
        salt, password_hash = teacher_auth.hash_teacher_password("correct horse")
        self.credentials_file.write_text(
            json.dumps(
                {
                    "teachers": [
                        {
                            "username": "staff",
                            "salt": salt,
                            "password_hash": password_hash,
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )

        self.assertTrue(
            teacher_auth.verify_teacher_credentials("staff", "correct horse")
        )
        self.assertFalse(
            teacher_auth.verify_teacher_credentials("staff", "wrong password")
        )
        self.assertFalse(
            teacher_auth.verify_teacher_credentials("student", "correct horse")
        )

    def test_missing_credentials_file_rejects_login(self):
        self.assertFalse(
            teacher_auth.verify_teacher_credentials("staff", "any password")
        )

    def test_teacher_provisioning_stores_only_a_password_hash(self):
        password = "private teacher password"
        with (
            patch("manage_teachers.CREDENTIALS_FILE", self.credentials_file),
            patch(
                "manage_teachers.getpass.getpass",
                side_effect=[password, password],
            ),
        ):
            self.assertEqual(manage_teachers.add_teacher("staff"), 0)

        stored_credentials = self.credentials_file.read_text(encoding="utf-8")
        self.assertNotIn(password, stored_credentials)
        self.assertTrue(
            teacher_auth.verify_teacher_credentials("staff", password)
        )

    def test_mutation_routes_require_teacher_but_activity_listing_does_not(self):
        routes = {route.path: route for route in app.routes}
        for path in (
            "/auth/login",
            "/activities/{activity_name}/signup",
            "/activities/{activity_name}/unregister",
        ):
            dependencies = routes[path].dependant.dependencies
            self.assertTrue(
                any(dependency.call is require_teacher for dependency in dependencies),
                path,
            )

        self.assertFalse(
            routes["/activities"].dependant.dependencies
        )


if __name__ == "__main__":
    unittest.main()
