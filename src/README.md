# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Staff sign-up and unregister controls with teacher authentication

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Configure complaint accounts and run the application:

   ```
   export SCHOOL_USERS='{"student@mergington.edu":{"password":"<student-password>","role":"student"},"staff@mergington.edu":{"password":"<staff-password>","role":"staff"}}'
   cd src
   uvicorn app:app --reload
   ```

   Set `SCHOOL_USERS` to a JSON object mapping school email addresses to
   passwords and roles (`student`, `staff`, or `admin`). There are no default
   accounts. Use securely managed passwords and keep this environment setting
   private.

3. Add a teacher account for activity registration from the `src` directory:

   ```
   python manage_teachers.py add teacher-username
   ```

   The command prompts for a password without echoing it and stores a PBKDF2
   password hash in `teacher_credentials.json`. No teacher account is included
   by default. Keep the credentials file private; it is ignored by Git.

4. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/auth/login`                                                     | Validate a complaint account using HTTP Basic authentication        |
| POST   | `/auth/teacher-login`                                             | Validate a teacher account for activity management                 |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up a student (teacher credentials required)                    |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Unregister a student (teacher credentials required)                 |
| POST   | `/complaints` | Submit a complaint as an authenticated student |
| GET    | `/complaints` | List a student's own complaints or all complaints for staff |
| GET    | `/complaints/{id}` | View an authorized complaint thread |
| PATCH  | `/complaints/{id}` | Update status to `New`, `Processing`, or `Resolved` as staff |
| POST   | `/complaints/{id}/replies` | Add a staff reply |
| GET    | `/complaints/{id}/attachment` | Download an attachment from an authorized complaint |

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

Complaint submissions may include an activity and one supporting document up
to 5 MB. Complaint threads and documents are also stored in memory and are
visible only to their student or to staff and administrators. Complaint API
requests use HTTP Basic authentication over HTTPS in deployed environments.
Teacher registration credentials are also sent using HTTP Basic authentication;
use HTTPS when exposing the application beyond localhost.
