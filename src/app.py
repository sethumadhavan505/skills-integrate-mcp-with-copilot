"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

import hmac
import json
import os
import secrets
import time
from typing import Literal, Optional

from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pathlib import Path

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

with open(current_dir / "teachers.json", encoding="utf-8") as teachers_file:
    staff_credentials = json.load(teachers_file)

staff_sessions = {}
SESSION_DURATION = 12 * 60 * 60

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
    }
}

attendance = {
    name: {email: None for email in activity["participants"]}
    for name, activity in activities.items()
}


class StaffLogin(BaseModel):
    username: str
    password: str


class AttendanceUpdate(BaseModel):
    email: str
    status: Literal["present", "absent"]


def require_staff(session: Optional[str] = Cookie(default=None)):
    expires_at = staff_sessions.get(session)
    if not expires_at or expires_at <= time.time():
        if session:
            staff_sessions.pop(session, None)
        raise HTTPException(status_code=401, detail="Staff login required")


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return activities


@app.post("/staff/login")
def staff_login(credentials: StaffLogin, response: Response):
    expected_password = staff_credentials.get(credentials.username, "")
    if not expected_password or not hmac.compare_digest(
        expected_password, credentials.password
    ):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    session = secrets.token_urlsafe(32)
    staff_sessions[session] = time.time() + SESSION_DURATION
    response.set_cookie(
        "session",
        session,
        httponly=True,
        secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        samesite="strict",
        max_age=SESSION_DURATION,
    )
    return {"message": "Staff login successful"}


@app.post("/staff/logout")
def staff_logout(response: Response, _staff: None = Depends(require_staff),
                 session: Optional[str] = Cookie(default=None)):
    staff_sessions.pop(session, None)
    response.delete_cookie("session")
    return {"message": "Staff logout successful"}


@app.get("/staff/session")
def staff_session(session: Optional[str] = Cookie(default=None)):
    expires_at = staff_sessions.get(session)
    if not expires_at or expires_at <= time.time():
        if session:
            staff_sessions.pop(session, None)
        return {"authenticated": False}
    return {"authenticated": True}


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, email: str):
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
    attendance.setdefault(activity_name, {})[email] = None
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(activity_name: str, email: str):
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
    attendance.get(activity_name, {}).pop(email, None)
    return {"message": f"Unregistered {email} from {activity_name}"}


@app.get("/activities/{activity_name}/attendance/me")
def get_student_attendance(activity_name: str, email: str):
    """Return attendance for a participant in an activity."""
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")
    if email not in activities[activity_name]["participants"]:
        raise HTTPException(status_code=404, detail="Student is not signed up")

    return {
        "activity": activity_name,
        "email": email,
        "status": attendance.get(activity_name, {}).get(email),
    }


@app.get("/activities/{activity_name}/attendance")
def get_activity_attendance(activity_name: str, _staff: None = Depends(require_staff)):
    """Return attendance records and totals for staff."""
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    records = [
        {"email": email, "status": attendance[activity_name].get(email)}
        for email in activities[activity_name]["participants"]
    ]
    return {
        "activity": activity_name,
        "participants": records,
        "summary": {
            "present": sum(record["status"] == "present" for record in records),
            "absent": sum(record["status"] == "absent" for record in records),
            "not_recorded": sum(record["status"] is None for record in records),
        },
    }


@app.put("/activities/{activity_name}/attendance")
def update_attendance(
    activity_name: str,
    update: AttendanceUpdate,
    _staff: None = Depends(require_staff),
):
    """Record a registered participant as present or absent."""
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")
    if update.email not in activities[activity_name]["participants"]:
        raise HTTPException(
            status_code=404, detail="Student is not signed up for this activity"
        )

    attendance.setdefault(activity_name, {})[update.email] = update.status
    return {
        "message": f"Marked {update.email} {update.status} for {activity_name}",
        "email": update.email,
        "status": update.status,
    }
