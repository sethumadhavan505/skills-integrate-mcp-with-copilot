# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for activities
- Staff can record attendance for registered participants
- Students can check their attendance by activity

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Run the application:

   ```
   python app.py
   ```

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up for an activity                                             |
| POST   | `/staff/login`                                                     | Log in as staff (JSON `username` and `password`)                    |
| GET    | `/activities/{activity_name}/attendance`                          | Get participant statuses and totals (staff only)                    |
| PUT    | `/activities/{activity_name}/attendance`                          | Set `email` and `status` (`present` or `absent`) (staff only)        |
| GET    | `/activities/{activity_name}/attendance/me?email=...`             | Check a participant's attendance status                             |

Add staff accounts to `teachers.json` as a JSON object mapping usernames to
passwords. The file is empty by default, so no default staff account is enabled.
Staff login uses an HTTP-only session cookie; set `COOKIE_SECURE=true` when
serving the app over HTTPS. Attendance, like activity registrations, is stored
in memory and resets when the server restarts.

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.
