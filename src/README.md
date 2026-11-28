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

2. Configure accounts and run the application:

   ```
<<<<<<< HEAD
   uvicorn app:app --reload
   ```

   Run this command from the `src` directory.
=======
   export SCHOOL_USERS='{"student@mergington.edu":{"password":"<student-password>","role":"student"},"staff@mergington.edu":{"password":"<staff-password>","role":"staff"}}'
   cd src
   uvicorn app:app --reload
   ```

   Set `SCHOOL_USERS` to a JSON object mapping school email addresses to
   passwords and roles (`student`, `staff`, or `admin`). There are no default
   accounts. Use securely managed passwords and keep this environment setting
   private.
>>>>>>> origin/main

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
<<<<<<< HEAD
| POST   | `/auth/login`                                                     | Validate teacher credentials using HTTP Basic authentication        |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up a student (teacher credentials required)                    |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Unregister a student (teacher credentials required)                 |

Teacher credentials are stored in `teacher_credentials.json` as PBKDF2 password
hashes. The empty schema is in `teacher_credentials.example.json`; no account
is created by default. From the `src` directory, add a teacher with:

```sh
python manage_teachers.py add teacher-username
```

The command prompts for the password without echoing it. Keep
`teacher_credentials.json` private and do not commit it. The browser keeps the
teacher's HTTP Basic credentials in memory only until sign-out or page reload;
use HTTPS when exposing the app beyond localhost.
=======
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up for an activity                                             |
| POST   | `/auth/login` | Validate a configured account using HTTP Basic authentication |
| POST   | `/complaints` | Submit a complaint as an authenticated student |
| GET    | `/complaints` | List a student's own complaints or all complaints for staff |
| GET    | `/complaints/{id}` | View an authorized complaint thread |
| PATCH  | `/complaints/{id}` | Update status to `New`, `Processing`, or `Resolved` as staff |
| POST   | `/complaints/{id}/replies` | Add a staff reply |
| GET    | `/complaints/{id}/attachment` | Download an attachment from an authorized complaint |
>>>>>>> origin/main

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
