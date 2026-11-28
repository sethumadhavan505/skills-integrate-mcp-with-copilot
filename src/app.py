"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

import base64
import binascii
from datetime import date, datetime, timedelta, timezone
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import smtplib
from email.message import EmailMessage
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import RedirectResponse, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBasic, HTTPBasicCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, validator

if __package__:
    from .teacher_auth import verify_teacher_credentials
else:
    from teacher_auth import verify_teacher_credentials

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")
bearer_scheme = HTTPBearer(auto_error=False)
security = HTTPBasic(auto_error=False)
teacher_auth = security


class ComplaintCreate(BaseModel):
    subject: str = Field(min_length=1, max_length=120)
    details: str = Field(min_length=1, max_length=5000)
    activity: str | None = None
    attachment_name: str | None = Field(default=None, max_length=255)
    attachment_content_base64: str | None = None


class ComplaintReply(BaseModel):
    message: str = Field(min_length=1, max_length=5000)


class ComplaintUpdate(BaseModel):
    status: str

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    },
}
complaints = {}


def get_current_user(credentials: HTTPBasicCredentials = Depends(security)):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Basic"},
        )
    try:
        users = json.loads(os.environ.get("SCHOOL_USERS", "{}"))
    except json.JSONDecodeError:
        users = {}
    if not isinstance(users, dict):
        users = {}

    user = users.get(credentials.username)
    if (
        isinstance(user, dict)
        and isinstance(user.get("password"), str)
        and secrets.compare_digest(user["password"], credentials.password)
        and user.get("role") in {"student", "staff", "admin"}
    ):
        return {
            "email": credentials.username,
            "username": credentials.username,
            "role": user["role"],
        }
    if verify_teacher_credentials(credentials.username, credentials.password):
        return {
            "email": credentials.username,
            "username": credentials.username,
            "role": "staff",
        }
    raise HTTPException(
        status_code=401,
        detail="Invalid username or password",
        headers={"WWW-Authenticate": "Basic"},
    )


def public_complaint(complaint):
    return {key: value for key, value in complaint.items() if key != "attachment"}


def find_complaint(complaint_id: int, user):
    complaint = complaints.get(complaint_id)
    if complaint is None:
        raise HTTPException(status_code=404, detail="Complaint not found")
    if user["role"] == "student" and complaint["student"] != user["email"]:
        raise HTTPException(status_code=404, detail="Complaint not found")
    return complaint


@app.post("/complaints")
def create_complaint(request: ComplaintCreate, user=Depends(get_current_user)):
    if user["role"] != "student":
        raise HTTPException(status_code=403, detail="Only students can submit complaints")
    if not request.subject.strip() or not request.details.strip():
        raise HTTPException(status_code=400, detail="Subject and details are required")
    if request.activity is not None and request.activity not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    attachment = None
    if request.attachment_content_base64 is not None:
        if not request.attachment_name:
            raise HTTPException(status_code=400, detail="Attachment name is required")
        if len(request.attachment_content_base64) > 7 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Attachment must be 5 MB or smaller")
        try:
            content = base64.b64decode(request.attachment_content_base64, validate=True)
        except (binascii.Error, ValueError):
            raise HTTPException(status_code=400, detail="Invalid attachment data")
        if len(content) > 5 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Attachment must be 5 MB or smaller")
        safe_name = Path(request.attachment_name.replace("\\", "/")).name
        safe_name = "".join(
            character for character in safe_name
            if character.isascii() and (character.isalnum() or character in " ._-")
        ).strip()
        attachment = {"name": safe_name or "attachment", "content": content}
    elif request.attachment_name:
        raise HTTPException(status_code=400, detail="Attachment data is required")

    complaint_id = max(complaints, default=0) + 1
    complaint = {
        "id": complaint_id,
        "student": user["email"],
        "subject": request.subject.strip(),
        "details": request.details.strip(),
        "activity": request.activity,
        "status": "New",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "replies": [],
        "attachment_name": attachment["name"] if attachment else None,
        "attachment": attachment,
    }
    complaints[complaint_id] = complaint
    return public_complaint(complaint)


@app.get("/complaints")
def get_complaints(user=Depends(get_current_user)):
    results = [
        complaint for complaint in complaints.values()
        if user["role"] != "student" or complaint["student"] == user["email"]
    ]
    return [public_complaint(complaint) for complaint in results]


@app.get("/complaints/{complaint_id}")
def get_complaint(complaint_id: int, user=Depends(get_current_user)):
    return public_complaint(find_complaint(complaint_id, user))


@app.get("/complaints/{complaint_id}/attachment")
def download_complaint_attachment(complaint_id: int, user=Depends(get_current_user)):
    complaint = find_complaint(complaint_id, user)
    attachment = complaint["attachment"]
    if attachment is None:
        raise HTTPException(status_code=404, detail="Attachment not found")
    return Response(
        content=attachment["content"],
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{attachment["name"]}"'
        },
    )


@app.post("/complaints/{complaint_id}/replies")
def reply_to_complaint(
    complaint_id: int, request: ComplaintReply, user=Depends(get_current_user)
):
    if user["role"] not in {"staff", "admin"}:
        raise HTTPException(status_code=403, detail="Staff access required")
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Reply cannot be empty")
    complaint = find_complaint(complaint_id, user)
    reply = {
        "author": user["email"],
        "message": request.message.strip(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    complaint["replies"].append(reply)
    return public_complaint(complaint)


@app.patch("/complaints/{complaint_id}")
def update_complaint(
    complaint_id: int, request: ComplaintUpdate, user=Depends(get_current_user)
):
    if user["role"] not in {"staff", "admin"}:
        raise HTTPException(status_code=403, detail="Staff access required")
    if request.status not in {"New", "Processing", "Resolved"}:
        raise HTTPException(status_code=400, detail="Invalid complaint status")
    complaint = find_complaint(complaint_id, user)
    complaint["status"] = request.status
    return public_complaint(complaint)

students = {}
staff = {}
credentials = {}
sessions = {}
password_reset_tokens = {}
email_verification_tokens = {}
email_verification_resend_after = {}


class ProfileInput(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)

    @validator("name")
    def name_must_not_be_blank(cls, value):
        if not value.strip():
            raise ValueError("Name must not be blank")
        return value.strip()

    @validator("email")
    def school_email_must_be_valid(cls, value):
        value = value.strip().lower()
        local_part, separator, domain = value.partition("@")
        local_part_pattern = r"[a-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[a-z0-9!#$%&'*+/=?^_`{|}~-]+)*"
        if (
            not separator
            or domain != "mergington.edu"
            or re.fullmatch(local_part_pattern, local_part) is None
        ):
            raise ValueError("Email must be a valid @mergington.edu address")
        return value

    class Config:
        extra = "forbid"


class StudentInput(ProfileInput):
    course: str = Field(..., min_length=1, max_length=100)
    gender: str = Field(..., min_length=1, max_length=50)
    date_of_birth: date
    language: str = Field(..., min_length=1, max_length=50)
    elective: str = Field(..., min_length=1, max_length=100)
    extension_activity: str = Field(..., min_length=1, max_length=100)

    @validator("course", "gender", "language", "elective", "extension_activity")
    def values_must_not_be_blank(cls, value):
        if not value.strip():
            raise ValueError("Profile fields must not be blank")
        return value.strip()

    @validator("date_of_birth")
    def date_of_birth_must_be_in_the_past(cls, value):
        if value > date.today():
            raise ValueError("Date of birth cannot be in the future")
        return value


class StaffInput(ProfileInput):
    role: Literal["teacher", "administrator", "counselor", "staff"]
    department: str = Field(..., min_length=1, max_length=100)

    @validator("role", "department")
    def values_must_not_be_blank(cls, value):
        if not value.strip():
            raise ValueError("Profile fields must not be blank")
        return value.strip()


class LoginInput(BaseModel):
    email: str
    password: str


class PasswordResetInput(BaseModel):
    email: str


class EmailVerificationInput(BaseModel):
    email: str
    token: str = Field(..., min_length=1)


class EmailVerificationRequest(BaseModel):
    email: str


class PasswordResetConfirmation(BaseModel):
    email: str
    token: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


class AccountStatusUpdate(BaseModel):
    status: Literal["active", "inactive"]


def _model_data(model):
    if hasattr(model, "model_dump"):
        return model.model_dump()
    return model.dict()


def _password_hash(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return f"{salt.hex()}:{digest.hex()}"


def _password_matches(password, stored_hash):
    salt_hex, digest_hex = stored_hash.split(":", 1)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt_hex), 310_000
    )
    return hmac.compare_digest(digest.hex(), digest_hex)


def _public_profile(profile):
    return {key: value for key, value in profile.items() if key != "password"}


def _get_account(email):
    normalized_email = email.strip().lower()
    if normalized_email in students:
        return "student", students[normalized_email]
    if normalized_email in staff:
        return "staff", staff[normalized_email]
    return None, None


def _current_account(
    credentials_header: HTTPAuthorizationCredentials = Depends(bearer_scheme),
):
    if not credentials_header:
        raise HTTPException(status_code=401, detail="Authentication required")
    email = sessions.get(credentials_header.credentials)
    role, profile = _get_account(email) if email else (None, None)
    if not profile or profile["status"] != "active":
        raise HTTPException(status_code=401, detail="Invalid or inactive account")
    return {"email": email, "role": role, "profile": profile}


def _optional_account(
    credentials_header: HTTPAuthorizationCredentials = Depends(bearer_scheme),
):
    if not credentials_header:
        return None
    return _current_account(credentials_header)


def _require_staff(account=Depends(_current_account)):
    if account["role"] != "staff":
        raise HTTPException(status_code=403, detail="Staff access required")
    return account


def _send_account_token_email(email, subject, purpose, token):
    smtp_host = os.getenv("SMTP_HOST")
    if not smtp_host:
        return False

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = os.getenv("SMTP_FROM", "noreply@mergington.edu")
    message["To"] = email
    message.set_content(
        f"Use this one-time token to {purpose}. "
        "It expires in 30 minutes:\n\n" + token
    )

    with smtplib.SMTP(smtp_host, int(os.getenv("SMTP_PORT", "587"))) as server:
        server.starttls()
        smtp_username = os.getenv("SMTP_USERNAME")
        smtp_password = os.getenv("SMTP_PASSWORD")
        if smtp_username and smtp_password:
            server.login(smtp_username, smtp_password)
        server.send_message(message)
    return True


def _send_password_reset_email(email, token):
    return _send_account_token_email(
        email,
        "Mergington High School password reset",
        "reset your password",
        token,
    )


def _send_student_verification_email(email, token):
    return _send_account_token_email(
        email,
        "Verify your Mergington High School account",
        "verify your email address",
        token,
    )


@app.post("/students", status_code=201)
def create_student(student: StudentInput):
    profile = _model_data(student)
    email = profile.pop("email")
    password = profile.pop("password")
    if email in credentials:
        raise HTTPException(status_code=409, detail="An account already exists")

    profile.update({"email": email, "status": "inactive", "email_verified": False})
    students[email] = profile
    credentials[email] = _password_hash(password)

    token = secrets.token_urlsafe(32)
    email_verification_tokens[email] = {
        "token_hash": hashlib.sha256(token.encode()).hexdigest(),
        "expires_at": datetime.now(timezone.utc) + timedelta(minutes=30),
    }
    try:
        if not _send_student_verification_email(email, token):
            raise RuntimeError("Email verification delivery is not configured")
    except (OSError, RuntimeError, smtplib.SMTPException, ValueError):
        students.pop(email, None)
        credentials.pop(email, None)
        email_verification_tokens.pop(email, None)
        email_verification_resend_after.pop(email, None)
        raise HTTPException(
            status_code=503, detail="Email verification is temporarily unavailable"
        )
    email_verification_resend_after[email] = datetime.now(timezone.utc) + timedelta(
        minutes=1
    )

    return _public_profile(profile)


@app.post("/students/verify")
def verify_student_email(verification: EmailVerificationInput):
    email = verification.email.strip().lower()
    token_record = email_verification_tokens.get(email)
    profile = students.get(email)
    if (
        not profile
        or profile["email_verified"]
        or not token_record
        or token_record["expires_at"] <= datetime.now(timezone.utc)
        or not hmac.compare_digest(
            token_record["token_hash"],
            hashlib.sha256(verification.token.encode()).hexdigest(),
        )
    ):
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")

    profile["email_verified"] = True
    profile["status"] = "active"
    email_verification_tokens.pop(email, None)
    email_verification_resend_after.pop(email, None)
    return {"message": "Email verified successfully", "status": profile["status"]}


@app.post("/students/verification/request")
def request_student_verification(reset_request: EmailVerificationRequest):
    email = reset_request.email.strip().lower()
    profile = students.get(email)
    now = datetime.now(timezone.utc)
    if (
        profile
        and not profile["email_verified"]
        and email_verification_resend_after.get(email, now) <= now
    ):
        token = secrets.token_urlsafe(32)
        try:
            if _send_student_verification_email(email, token):
                email_verification_tokens[email] = {
                    "token_hash": hashlib.sha256(token.encode()).hexdigest(),
                    "expires_at": now + timedelta(minutes=30),
                }
                email_verification_resend_after[email] = now + timedelta(minutes=1)
        except (OSError, smtplib.SMTPException, ValueError):
            pass

    return {"message": "If that account requires verification, instructions were sent"}


@app.post("/staff", status_code=201)
def create_staff(
    staff_member: StaffInput,
    registration_key: str = Header(default="", alias="X-Staff-Registration-Key"),
):
    configured_key = os.getenv("STAFF_REGISTRATION_KEY")
    if not configured_key or not hmac.compare_digest(registration_key, configured_key):
        raise HTTPException(status_code=403, detail="Staff registration is restricted")

    profile = _model_data(staff_member)
    email = profile.pop("email")
    password = profile.pop("password")
    if email in credentials:
        raise HTTPException(status_code=409, detail="An account already exists")

    profile.update({"email": email, "status": "active"})
    staff[email] = profile
    credentials[email] = _password_hash(password)
    return _public_profile(profile)


@app.post("/accounts/login")
def login_profile_account(login_data: LoginInput):
    email = login_data.email.strip().lower()
    role, profile = _get_account(email)
    password_hash = credentials.get(email)
    if (
        not profile
        or profile["status"] != "active"
        or not password_hash
        or not _password_matches(login_data.password, password_hash)
    ):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = secrets.token_urlsafe(32)
    sessions[token] = email
    return {"access_token": token, "token_type": "bearer", "role": role}


@app.post("/accounts/password-reset")
def request_password_reset(reset_request: PasswordResetInput):
    email = reset_request.email.strip().lower()
    role, _ = _get_account(email)
    if role:
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        password_reset_tokens[email] = {
            "token_hash": token_hash,
            "expires_at": datetime.now(timezone.utc) + timedelta(minutes=30),
        }
        try:
            if not _send_password_reset_email(email, token):
                password_reset_tokens.pop(email, None)
        except (OSError, smtplib.SMTPException, ValueError):
            password_reset_tokens.pop(email, None)

    return {"message": "If that account exists, password reset instructions were sent"}


@app.post("/accounts/password-reset/confirm")
def confirm_password_reset(reset_confirmation: PasswordResetConfirmation):
    email = reset_confirmation.email.strip().lower()
    reset = password_reset_tokens.get(email)
    if (
        not reset
        or reset["expires_at"] <= datetime.now(timezone.utc)
        or not hmac.compare_digest(
            reset["token_hash"],
            hashlib.sha256(reset_confirmation.token.encode()).hexdigest(),
        )
    ):
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    credentials[email] = _password_hash(reset_confirmation.new_password)
    password_reset_tokens.pop(email, None)
    for token, session_email in list(sessions.items()):
        if session_email == email:
            sessions.pop(token, None)
    return {"message": "Password reset successfully"}


@app.get("/students")
def get_students(account=Depends(_require_staff)):
    return {email: _public_profile(profile) for email, profile in students.items()}


@app.get("/students/{email}")
def get_student(email: str, account=Depends(_current_account)):
    email = email.strip().lower()
    if account["role"] != "staff" and account["email"] != email:
        raise HTTPException(status_code=403, detail="You may only view your own profile")
    if email not in students:
        raise HTTPException(status_code=404, detail="Student profile not found")
    return _public_profile(students[email])


@app.get("/staff")
def get_staff(account=Depends(_require_staff)):
    return {email: _public_profile(profile) for email, profile in staff.items()}


@app.get("/staff/{email}")
def get_staff_profile(email: str, account=Depends(_require_staff)):
    email = email.strip().lower()
    if email not in staff:
        raise HTTPException(status_code=404, detail="Staff profile not found")
    return _public_profile(staff[email])


@app.patch("/accounts/{email}/status")
def update_account_status(
    email: str,
    status_update: AccountStatusUpdate,
    account=Depends(_require_staff),
):
    email = email.strip().lower()
    role, profile = _get_account(email)
    if not profile:
        raise HTTPException(status_code=404, detail="Account not found")
    if (
        role == "student"
        and not profile["email_verified"]
        and status_update.status == "active"
    ):
        raise HTTPException(status_code=400, detail="Student email must be verified first")
    profile["status"] = status_update.status
    return {"email": email, "role": role, "status": profile["status"]}


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return activities


def require_teacher(
    credentials: HTTPBasicCredentials = Depends(teacher_auth),
):
    if not credentials:
        return None
    return get_current_user(credentials)


@app.post("/auth/login")
def login(user=Depends(require_teacher)):
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Basic"},
        )
    return {
        "username": user["username"],
        "email": user["email"],
        "role": user["role"],
    }


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(
    activity_name: str,
    email: str,
    account=Depends(_optional_account),
    teacher=Depends(require_teacher),
):
    """Sign up a student for an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    normalized_email = email.strip().lower()
    role, profile = _get_account(normalized_email)
    account = account if isinstance(account, dict) else None
    if role == "staff":
        raise HTTPException(status_code=403, detail="Staff accounts cannot sign up")
    if profile and profile["status"] != "active":
        raise HTTPException(status_code=403, detail="Inactive accounts cannot sign up")
    authenticated_teacher = teacher if isinstance(teacher, dict) else None
    staff_access = (
        account is not None and account["role"] == "staff"
    ) or (
        authenticated_teacher is not None
        and authenticated_teacher["role"] in {"staff", "admin"}
    )
    self_access = (
        account is not None
        and account["role"] == "student"
        and account["email"] == normalized_email
    )
    if profile and not (staff_access or self_access):
        raise HTTPException(
            status_code=403 if account or authenticated_teacher else 401,
            detail="You may only sign yourself up",
        )
    if not profile and not staff_access:
        raise HTTPException(status_code=401, detail="Staff authentication required")

    # Validate student is not already signed up
    if normalized_email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    # Add student
    activity["participants"].append(normalized_email)
    return {"message": f"Signed up {normalized_email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(
    activity_name: str,
    email: str,
    account=Depends(_optional_account),
    teacher=Depends(require_teacher),
):
    """Unregister a student from an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    normalized_email = email.strip().lower()
    role, profile = _get_account(normalized_email)
    account = account if isinstance(account, dict) else None
    authenticated_teacher = teacher if isinstance(teacher, dict) else None
    staff_access = (
        account is not None and account["role"] == "staff"
    ) or (
        authenticated_teacher is not None
        and authenticated_teacher["role"] in {"staff", "admin"}
    )
    self_access = (
        account is not None
        and account["role"] == "student"
        and account["email"] == normalized_email
    )
    if profile and not (staff_access or self_access):
        raise HTTPException(
            status_code=403 if account or authenticated_teacher else 401,
            detail="You may only unregister yourself",
        )
    if not profile and not staff_access:
        raise HTTPException(status_code=401, detail="Staff authentication required")

    # Validate student is signed up
    if normalized_email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    # Remove student
    activity["participants"].remove(normalized_email)
    return {"message": f"Unregistered {normalized_email} from {activity_name}"}
