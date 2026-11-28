"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

from datetime import datetime, timezone
import hmac
import os
import secrets
from typing import Optional

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field, HttpUrl, root_validator, validator
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import os
from pathlib import Path

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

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
    }
}

point_rules = {"first": 3, "second": 2, "third": 1, "participation": 0}
staff_sessions = set()
participation_history = [
    {
        "email": email,
        "activity": activity_name,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }
    for activity_name, activity in activities.items()
    for email in activity["participants"]
]


class StaffCredentials(BaseModel):
    username: str
    password: str


class PointRules(BaseModel):
    first: int = Field(ge=0)
    second: int = Field(ge=0)
    third: int = Field(ge=0)
    participation: int = Field(ge=0)


class ActivityResult(BaseModel):
    summary: str = Field(min_length=1, max_length=2000)
    attachment_url: Optional[HttpUrl] = None
    first_place: list[str] = Field(default_factory=list)
    second_place: list[str] = Field(default_factory=list)
    third_place: list[str] = Field(default_factory=list)
    participation: list[str] = Field(default_factory=list)

    @validator("summary")
    def summary_must_not_be_blank(cls, value):
        if not value.strip():
            raise ValueError("Summary cannot be blank")
        return value.strip()

    @validator("first_place", "second_place", "third_place", "participation")
    def participants_must_be_unique(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("Each participant may only be listed once")
        return value

    @root_validator(skip_on_failure=True)
    def outcomes_must_be_distinct(cls, values):
        participants = (
            values.get("first_place", [])
            + values.get("second_place", [])
            + values.get("third_place", [])
            + values.get("participation", [])
        )
        if len(participants) != len(set(participants)):
            raise ValueError("A participant cannot have multiple outcomes")
        return values


def require_staff(authorization: Optional[str]):
    token = authorization.removeprefix("Bearer ").strip() if authorization else ""
    if not token or token not in staff_sessions:
        raise HTTPException(status_code=401, detail="Staff login required")


def model_data(model):
    return model.model_dump() if hasattr(model, "model_dump") else model.dict()


def points_by_student():
    totals = {}
    for activity in activities.values():
        for result in activity.get("results", []):
            for entry in result["participants"]:
                email = entry["email"]
                totals[email] = totals.get(email, 0) + entry["points"]
    return totals


def ranked_students():
    totals = points_by_student()
    ordered = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    rankings = []
    current_rank = 0
    previous_points = None
    for index, (email, points) in enumerate(ordered, start=1):
        if points != previous_points:
            current_rank = index
            previous_points = points
        rankings.append({"rank": current_rank, "email": email, "points": points})
    return rankings


def result_participants(result):
    outcomes = (
        ("first_place", "first"),
        ("second_place", "second"),
        ("third_place", "third"),
        ("participation", "participation"),
    )
    return [
        {"email": email, "place": place, "points": point_rules[place]}
        for field, place in outcomes
        for email in result[field]
    ]


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return activities


@app.post("/staff/login")
def staff_login(credentials: StaffCredentials):
    username = os.environ.get("STAFF_USERNAME")
    password = os.environ.get("STAFF_PASSWORD")
    if not username or not password:
        raise HTTPException(status_code=503, detail="Staff credentials are not configured")
    if not (
        hmac.compare_digest(credentials.username, username)
        and hmac.compare_digest(credentials.password, password)
    ):
        raise HTTPException(status_code=401, detail="Invalid staff credentials")
    token = secrets.token_urlsafe(32)
    staff_sessions.add(token)
    return {"access_token": token, "token_type": "bearer"}


@app.post("/staff/logout")
def staff_logout(authorization: Optional[str] = Header(None)):
    require_staff(authorization)
    token = authorization.removeprefix("Bearer ").strip()
    staff_sessions.remove(token)
    return {"message": "Logged out"}


@app.get("/points/config")
def get_point_rules():
    return point_rules


@app.put("/points/config")
def update_point_rules(rules: PointRules, authorization: Optional[str] = Header(None)):
    require_staff(authorization)
    point_rules.update(model_data(rules))
    return point_rules


@app.post("/activities/{activity_name}/results", status_code=201)
def publish_result(
    activity_name: str,
    result: ActivityResult,
    authorization: Optional[str] = Header(None),
):
    require_staff(authorization)
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    placements = (
        ("first_place", "first"),
        ("second_place", "second"),
        ("third_place", "third"),
        ("participation", "participation"),
    )
    result_data = model_data(result)
    entered_emails = [email for field, _ in placements for email in result_data[field]]
    if not entered_emails:
        raise HTTPException(status_code=400, detail="At least one participant is required")
    unknown_emails = set(entered_emails) - set(activities[activity_name]["participants"])
    if unknown_emails:
        raise HTTPException(status_code=400, detail="All result participants must be signed up")

    record = {
        "id": secrets.token_hex(8),
        "published_at": datetime.now(timezone.utc).isoformat(),
        "summary": result.summary,
        "attachment_url": str(result.attachment_url) if result.attachment_url else None,
        "participants": result_participants(result_data),
    }
    activities[activity_name].setdefault("results", []).append(record)
    participation_history.extend(
        {
            "email": person["email"],
            "activity": activity_name,
            "recorded_at": record["published_at"],
        }
        for person in record["participants"]
    )
    return record


@app.get("/rankings")
def get_rankings():
    return ranked_students()


@app.get("/students/{email}/dashboard")
def get_student_dashboard(email: str):
    results = []
    for activity_name, activity in activities.items():
        for result in activity.get("results", []):
            participant_result = next(
                (person for person in result["participants"] if person["email"] == email),
                None,
            )
            if participant_result:
                results.append({
                    "activity": activity_name,
                    "summary": result["summary"],
                    "published_at": result["published_at"],
                    "attachment_url": result["attachment_url"],
                    "place": participant_result["place"],
                    "points": participant_result["points"],
                })
    results.sort(key=lambda result: result["published_at"], reverse=True)
    recent_participation = [
        {
            "activity": item["activity"],
            "recorded_at": item["recorded_at"],
        }
        for item in participation_history
        if item["email"] == email
    ]
    recent_participation.sort(
        key=lambda item: item["recorded_at"] or "",
        reverse=True,
    )
    student_ranking = next(
        (entry for entry in ranked_students() if entry["email"] == email),
        {"rank": None, "email": email, "points": 0},
    )
    return {
        **student_ranking,
        "recent_participation": recent_participation[:5],
        "recent_results": results[:5],
    }


@app.get("/reports/results")
def report_results(authorization: Optional[str] = Header(None)):
    require_staff(authorization)
    return [
        {
            "activity": activity_name,
            "results": activity.get("results", []),
        }
        for activity_name, activity in activities.items()
        if activity.get("results")
    ]


@app.get("/reports/points")
def report_points(authorization: Optional[str] = Header(None)):
    require_staff(authorization)
    return ranked_students()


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
    participation_history.append({
        "email": email,
        "activity": activity_name,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    })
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
    return {"message": f"Unregistered {email} from {activity_name}"}
