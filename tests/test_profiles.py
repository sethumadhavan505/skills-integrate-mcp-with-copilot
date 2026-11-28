import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi import HTTPException
from pydantic import ValidationError

from src import app as api


class ProfileApiTests(unittest.TestCase):
    def setUp(self):
        self.activity_participants = {
            name: details["participants"][:]
            for name, details in api.activities.items()
        }
        api.students.clear()
        api.staff.clear()
        api.credentials.clear()
        api.sessions.clear()
        api.password_reset_tokens.clear()
        api.email_verification_tokens.clear()
        api.email_verification_resend_after.clear()
        self.addCleanup(self.restore_activity_participants)
        self.addCleanup(api.students.clear)
        self.addCleanup(api.staff.clear)
        self.addCleanup(api.credentials.clear)
        self.addCleanup(api.sessions.clear)
        self.addCleanup(api.password_reset_tokens.clear)
        self.addCleanup(api.email_verification_tokens.clear)
        self.addCleanup(api.email_verification_resend_after.clear)

    def restore_activity_participants(self):
        for name, participants in self.activity_participants.items():
            api.activities[name]["participants"] = participants

    def student_input(self, **overrides):
        data = {
            "name": "Alex Student",
            "email": "alex@mergington.edu",
            "password": "secure-password",
            "course": "Year 10",
            "gender": "prefer not to say",
            "date_of_birth": "2009-04-15",
            "language": "English",
            "elective": "Art",
            "extension_activity": "Chess Club",
        }
        data.update(overrides)
        return api.StudentInput(**data)

    def staff_input(self, email="sam@mergington.edu", **overrides):
        data = self.student_input().model_dump()
        for field in (
            "course",
            "gender",
            "date_of_birth",
            "language",
            "elective",
            "extension_activity",
        ):
            data.pop(field)
        data.update({
            "name": "Sam Staff",
            "email": email,
            "role": "teacher",
            "department": "Science",
        })
        data.update(overrides)
        return api.StaffInput(**data)

    def create_verified_student(self, student=None):
        student = student or self.student_input()
        with patch.object(api, "_send_student_verification_email", return_value=True) as send:
            profile = api.create_student(student)
        api.verify_student_email(api.EmailVerificationInput(
            email=student.email, token=send.call_args.args[1]
        ))
        return profile

    def test_student_profile_is_validated_and_password_is_hashed(self):
        student = self.student_input()
        with patch.object(api, "_send_student_verification_email", return_value=True) as send:
            profile = api.create_student(student)

        self.assertEqual(profile["course"], "Year 10")
        self.assertEqual(profile["status"], "inactive")
        self.assertFalse(profile["email_verified"])
        self.assertNotIn("password", profile)
        stored_hash = api.credentials["alex@mergington.edu"]
        self.assertNotEqual(stored_hash, student.password)
        self.assertTrue(api._password_matches(student.password, stored_hash))

        result = api.verify_student_email(api.EmailVerificationInput(
            email=student.email, token=send.call_args.args[1]
        ))
        self.assertEqual(result["status"], "active")
        self.assertTrue(api.students[student.email]["email_verified"])

    def test_student_must_verify_email_before_login_or_activity_signup(self):
        student = self.student_input()
        with patch.object(api, "_send_student_verification_email", return_value=True) as send:
            api.create_student(student)

        login_input = api.LoginInput(**student.model_dump(include={"email", "password"}))
        with self.assertRaises(HTTPException):
            api.login_profile_account(login_input)
        with self.assertRaises(HTTPException):
            api.signup_for_activity("Chess Club", student.email, account=None)

        token = send.call_args.args[1]
        api.verify_student_email(api.EmailVerificationInput(
            email=student.email, token=token
        ))
        self.assertEqual(api.login_profile_account(login_input)["role"], "student")

    def test_student_registration_fails_when_verification_email_cannot_be_sent(self):
        with patch.dict("os.environ", {"SMTP_HOST": ""}):
            with self.assertRaises(HTTPException) as error:
                api.create_student(self.student_input())
        self.assertEqual(error.exception.status_code, 503)
        self.assertNotIn("alex@mergington.edu", api.students)
        self.assertNotIn("alex@mergington.edu", api.credentials)

    def test_expired_verification_can_be_resent_after_cooldown(self):
        student = self.student_input()
        with patch.object(api, "_send_student_verification_email", return_value=True) as initial:
            api.create_student(student)
        email = student.email
        original_token = initial.call_args.args[1]
        api.email_verification_tokens[email]["expires_at"] = (
            datetime.now(timezone.utc) - timedelta(seconds=1)
        )
        api.email_verification_resend_after[email] = (
            datetime.now(timezone.utc) - timedelta(seconds=1)
        )

        with patch.object(api, "_send_student_verification_email", return_value=True) as resend:
            api.request_student_verification(
                api.EmailVerificationRequest(email=email)
            )
        replacement_token = resend.call_args.args[1]
        self.assertNotEqual(original_token, replacement_token)

        with patch.object(api, "_send_student_verification_email") as throttled:
            api.request_student_verification(api.EmailVerificationRequest(email=email))
        throttled.assert_not_called()
        api.verify_student_email(api.EmailVerificationInput(
            email=email, token=replacement_token
        ))

    def test_invalid_student_fields_and_duplicate_email_are_rejected(self):
        with self.assertRaises(ValidationError):
            self.student_input(email="alex@example.com")
        for invalid_email in (
            "..@mergington.edu",
            ".alex@mergington.edu",
            "alex.@mergington.edu",
            "alex bob@mergington.edu",
        ):
            with self.subTest(email=invalid_email):
                with self.assertRaises(ValidationError):
                    self.student_input(email=invalid_email)
        with self.assertRaises(ValidationError):
            self.student_input(date_of_birth="2999-01-01")

        self.create_verified_student()
        with self.assertRaises(HTTPException) as error:
            api.create_student(self.student_input())
        self.assertEqual(error.exception.status_code, 409)

    def test_staff_registration_requires_key_and_valid_role(self):
        staff_member = self.staff_input()
        with patch.dict("os.environ", {"STAFF_REGISTRATION_KEY": "registration-secret"}):
            with self.assertRaises(HTTPException) as error:
                api.create_staff(staff_member, "wrong-key")
            self.assertEqual(error.exception.status_code, 403)
            profile = api.create_staff(staff_member, "registration-secret")
        self.assertEqual(profile["role"], "teacher")

        with self.assertRaises(ValidationError):
            self.staff_input(role="student")

    def test_password_reset_token_is_one_time(self):
        self.create_verified_student()
        with patch.object(api, "_send_password_reset_email", return_value=True) as send_reset:
            api.request_password_reset(
                api.PasswordResetInput(email="alex@mergington.edu")
            )
        token = send_reset.call_args.args[1]

        result = api.confirm_password_reset(api.PasswordResetConfirmation(
            email="alex@mergington.edu",
            token=token,
            new_password="new-secure-password",
        ))
        self.assertEqual(result["message"], "Password reset successfully")
        self.assertTrue(api._password_matches(
            "new-secure-password", api.credentials["alex@mergington.edu"]
        ))
        with self.assertRaises(HTTPException):
            api.confirm_password_reset(api.PasswordResetConfirmation(
                email="alex@mergington.edu",
                token=token,
                new_password="another-password",
            ))

    def test_activity_signup_preserves_legacy_flow_and_rejects_staff(self):
        activity = "Chess Club"
        email = "legacy@mergington.edu"
        with self.assertRaises(HTTPException) as error:
            api.signup_for_activity(activity, email)
        self.assertEqual(error.exception.status_code, 401)
        api.signup_for_activity(
            activity, email, teacher={"email": "teacher", "role": "staff"}
        )
        self.assertIn(email, api.activities[activity]["participants"])

        staff_member = self.staff_input()
        with patch.dict("os.environ", {"STAFF_REGISTRATION_KEY": "registration-secret"}):
            api.create_staff(staff_member, "registration-secret")
        with self.assertRaises(HTTPException) as error:
            api.signup_for_activity(activity, "sam@mergington.edu")
        self.assertEqual(error.exception.status_code, 403)

    def test_registered_student_signup_requires_self_and_unregister_normalizes_email(self):
        student = self.student_input()
        self.create_verified_student(student)
        with self.assertRaises(HTTPException) as error:
            api.signup_for_activity("Chess Club", student.email, account=None)
        self.assertEqual(error.exception.status_code, 401)

        own_account = {"role": "student", "email": student.email}
        api.signup_for_activity("Chess Club", student.email, account=own_account)
        with self.assertRaises(HTTPException) as error:
            api.unregister_from_activity(
                "Chess Club", student.email, account={"role": "student", "email": "other@mergington.edu"}
            )
        self.assertEqual(error.exception.status_code, 403)

        api.unregister_from_activity(
            "Chess Club", student.email.upper(), account=own_account
        )
        self.assertNotIn(student.email, api.activities["Chess Club"]["participants"])

    def test_staff_can_change_account_status_and_inactive_accounts_cannot_log_in(self):
        student = self.student_input()
        self.create_verified_student(student)
        staff_member = self.staff_input()
        with patch.dict("os.environ", {"STAFF_REGISTRATION_KEY": "registration-secret"}):
            api.create_staff(staff_member, "registration-secret")
        staff_account = {"role": "staff", "email": staff_member.email}

        updated = api.update_account_status(
            student.email, api.AccountStatusUpdate(status="inactive"), staff_account
        )
        self.assertEqual(updated["status"], "inactive")
        login_input = api.LoginInput(**student.model_dump(include={"email", "password"}))
        with self.assertRaises(HTTPException):
            api.login_profile_account(login_input)
        with self.assertRaises(HTTPException):
            api._require_staff({"role": "student"})


if __name__ == "__main__":
    unittest.main()
