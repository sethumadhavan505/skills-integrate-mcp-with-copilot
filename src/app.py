"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

<<<<<<< HEAD
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
=======
import base64
import binascii
import json
>>>>>>> origin/main
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path

<<<<<<< HEAD
if __package__:
    from .teacher_auth import verify_teacher_credentials
else:
    from teacher_auth import verify_teacher_credentials

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")
teacher_auth = HTTPBasic()
=======
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import RedirectResponse, Response
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")
security = HTTPBasic()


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
>>>>>>> origin/main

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
    try:
        users = json.loads(os.environ.get("SCHOOL_USERS", "{}"))
    except json.JSONDecodeError:
        users = {}
    if not isinstance(users, dict):
        users = {}

    user = users.get(credentials.username)
    if (
        not isinstance(user, dict)
        or not isinstance(user.get("password"), str)
        or not secrets.compare_digest(user["password"], credentials.password)
        or user.get("role") not in {"student", "staff", "admin"}
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return {"email": credentials.username, "role": user["role"]}


def public_complaint(complaint):
    return {key: value for key, value in complaint.items() if key != "attachment"}


def find_complaint(complaint_id: int, user):
    complaint = complaints.get(complaint_id)
    if complaint is None:
        raise HTTPException(status_code=404, detail="Complaint not found")
    if user["role"] == "student" and complaint["student"] != user["email"]:
        raise HTTPException(status_code=404, detail="Complaint not found")
    return complaint


@app.post("/auth/login")
def login(user=Depends(get_current_user)):
    return {"email": user["email"], "role": user["role"]}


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


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return activities


def require_teacher(
    credentials: HTTPBasicCredentials = Depends(teacher_auth),
) -> str:
    if not verify_teacher_credentials(
        credentials.username, credentials.password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid teacher credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


@app.post("/auth/login")
def login(username: str = Depends(require_teacher)):
    return {"username": username}


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(
    activity_name: str,
    email: str,
    _: str = Depends(require_teacher),
):
    """Sign up a student for an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is not already signed up
    if email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    # Add student
    activity["participants"].append(email)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(
    activity_name: str,
    email: str,
    _: str = Depends(require_teacher),
):
    """Unregister a student from an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is signed up
    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    # Remove student
    activity["participants"].remove(email)
    return {"message": f"Unregistered {email} from {activity_name}"}
