# Mergington High School Activities API

A FastAPI application for activity registration, staff-published results, and student points.

## Features

- View all available extracurricular activities
- Sign up for activities
- Staff can publish activity results, including optional attachment links
- Configurable points for first, second, third, and participation outcomes
- Student points, rankings, recent results, and participation dashboard
- Staff-only result and points reports

## Getting Started

1. Install the dependencies from the repository root:

   ```
   pip install -r requirements.txt
   ```

2. Configure staff credentials and run from the repository root:

   ```
   export STAFF_USERNAME=teacher
   export STAFF_PASSWORD='use-a-strong-password'
   uvicorn src.app:app --reload
   ```

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint | Description |
| ------ | -------- | ----------- |
| GET | `/activities` | Get activities and current participants |
| POST | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up for an activity |
| POST | `/staff/login` | Exchange configured staff credentials for a bearer token |
| POST | `/staff/logout` | Revoke the current staff bearer token |
| GET / PUT | `/points/config` | Read or (staff only) update outcome point values |
| POST | `/activities/{activity_name}/results` | Publish a result (staff only) |
| GET | `/rankings` | View the student points leaderboard |
| GET | `/students/{email}/dashboard` | View a student's points, rank, recent results, and registered activities |
| GET | `/reports/results` | Staff-only activity result report |
| GET | `/reports/points` | Staff-only points report |

## Data Model

To publish a result, send a JSON body containing a summary, optional `attachment_url`, and lists of student emails for each outcome. Multiple emails can share a place, which awards the same points to every listed team member. Each listed student must be registered for that activity, and a student can have only one outcome per result. Authenticate staff write/report requests using the bearer token returned by `/staff/login`.

Point values default to 3, 2, 1, and 0 for first, second, third, and participation. Updates apply to results published afterward. Activity data, results, point settings, and staff sessions are held in memory and reset when the server restarts.
