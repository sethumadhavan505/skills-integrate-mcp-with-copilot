"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

from fastapi import FastAPI, HTTPException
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

authorized_staff = {
    "principal@mergington.edu",
    "coach@mergington.edu",
    "staff@mergington.edu",
}

student_names = {
    "michael@mergington.edu": "Michael",
    "daniel@mergington.edu": "Daniel",
    "emma@mergington.edu": "Emma",
    "sophia@mergington.edu": "Sophia",
    "john@mergington.edu": "John",
    "olivia@mergington.edu": "Olivia",
    "liam@mergington.edu": "Liam",
    "noah@mergington.edu": "Noah",
    "ava@mergington.edu": "Ava",
    "mia@mergington.edu": "Mia",
    "amelia@mergington.edu": "Amelia",
    "harper@mergington.edu": "Harper",
    "ella@mergington.edu": "Ella",
    "scarlett@mergington.edu": "Scarlett",
    "james@mergington.edu": "James",
    "benjamin@mergington.edu": "Benjamin",
    "charlotte@mergington.edu": "Charlotte",
    "henry@mergington.edu": "Henry",
}

# Certificate publication is separate from activity signup: certificates do
# not exist for an activity until participation or results are published.
certificate_records = {
    "Chess Club": {
        "date": "2026-05-20",
        "organizing_staff": "Coach Rivera",
        "department": "Mergington High School Athletics",
        "published_participation": True,
        "results": {
            "michael@mergington.edu": "first",
            "daniel@mergington.edu": None,
        },
    },
}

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


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return activities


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


def _student_name(email: str) -> str:
    return student_names.get(email, email.split("@")[0].replace(".", " ").title())


def _is_staff(email: str) -> bool:
    return email in authorized_staff


def _result_text(result: str | None) -> str:
    return {
        "first": "First Place",
        "second": "Second Place",
        "third": "Third Place",
    }.get(result, "Participation")


def _certificate(activity_name: str, record: dict, email: str):
    activity = activities.get(activity_name)
    if not activity or email not in activity["participants"]:
        return None

    result = record["results"].get(email)
    if result:
        status = result
        certificate_type = f"{result.capitalize()} Place"
        achievement_text = f"for earning {result.capitalize()} Place"
    elif record.get("published_participation"):
        status = "participation"
        certificate_type = "Certificate of Participation"
        achievement_text = "for participation"
    else:
        return None

    return {
        "activity": activity_name,
        "student_name": _student_name(email),
        "student_email": email,
        "date": record["date"],
        "organizing_staff": record["organizing_staff"],
        "department": record["department"],
        "status": status,
        "certificate_type": certificate_type,
        "achievement_text": achievement_text,
    }


@app.get("/certificates")
def get_certificates(email: str, staff_email: str | None = None):
    """List certificates available to a student, or to authorized staff."""
    staff_email = staff_email or email
    if staff_email in authorized_staff:
        target_email = email if email not in authorized_staff else None
        eligible = []
        for activity_name, record in certificate_records.items():
            for student_email in activities[activity_name]["participants"]:
                if target_email and student_email != target_email:
                    continue
                certificate = _certificate(activity_name, record, student_email)
                if certificate:
                    eligible.append(certificate)
        return eligible

    certificates = []
    for activity_name, record in certificate_records.items():
        certificate = _certificate(activity_name, record, email)
        if certificate:
            certificates.append(certificate)
    return certificates


@app.get("/certificates/{activity_name}")
def get_certificate(activity_name: str, email: str, student_email: str | None = None):
    """Get a single certificate if the student is eligible and it is published."""
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")
    if activity_name not in certificate_records:
        raise HTTPException(status_code=404, detail="Certificate not available")

    record = certificate_records[activity_name]
    requester = email
    if _is_staff(requester):
        target_email = student_email
        if not target_email:
            raise HTTPException(
                status_code=400,
                detail="Staff must provide a student email to view a certificate",
            )
    else:
        if student_email and student_email != requester:
            raise HTTPException(
                status_code=403,
                detail="Not authorized to view another student's certificate",
            )
        target_email = requester

    is_participant = target_email in activities[activity_name]["participants"]
    if not is_participant:
        raise HTTPException(status_code=403, detail="Not authorized to view this certificate")

    certificate = _certificate(activity_name, record, target_email)
    if not certificate:
        raise HTTPException(status_code=404, detail="Certificate not available")
    return certificate


@app.post("/certificates/{activity_name}/publish")
def publish_certificate(
    activity_name: str,
    staff_email: str,
    published_participation: bool = False,
    student_email: str | None = None,
    result: str | None = None,
):
    """Publish participation or a place for an activity (staff only)."""
    if not _is_staff(staff_email):
        raise HTTPException(status_code=403, detail="Staff authorization required")
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")
    if result not in (None, "first", "second", "third"):
        raise HTTPException(status_code=400, detail="Result must be first, second, or third")

    record = certificate_records.setdefault(
        activity_name,
        {
            "date": "2026-05-20",
            "organizing_staff": _student_name(staff_email),
            "department": "Mergington High School",
            "published_participation": False,
            "results": {},
        },
    )
    record["published_participation"] = (
        record["published_participation"] or published_participation
    )
    if student_email:
        if student_email not in activities[activity_name]["participants"]:
            raise HTTPException(status_code=400, detail="Student did not participate")
        record["results"][student_email] = result

    return {"message": f"Certificate availability published for {activity_name}"}
