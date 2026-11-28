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

2. Run the application:

   ```
   uvicorn app:app --reload
   ```

   Run this command from the `src` directory.

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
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
