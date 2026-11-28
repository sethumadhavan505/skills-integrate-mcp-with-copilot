# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for activities using a school email
- Register separate student and staff profiles
- Log in with role-based access to profile views
- Deactivate accounts and recover passwords

## Getting Started

1. From the repository root, install the dependencies:

   ```
   pip install -r requirements.txt
   ```

2. Run the application:

   ```
   uvicorn src.app:app --reload
   ```

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up for an activity                                             |
| POST   | `/students`                                                       | Create a student profile and account                               |
| POST   | `/staff`                                                          | Create a staff profile using the staff registration key             |
| POST   | `/accounts/login`                                                 | Log in and receive a bearer token                                   |
| GET    | `/students`                                                       | List student profiles (staff only)                                  |
| GET    | `/students/{email}`                                               | View your student profile or, as staff, another student's profile   |
| GET    | `/staff`                                                          | List staff profiles (staff only)                                    |
| GET    | `/staff/{email}`                                                  | View a staff profile (staff only)                                   |
| PATCH  | `/accounts/{email}/status`                                        | Activate or deactivate an account (staff only)                      |
| POST   | `/accounts/password-reset`                                        | Request a password reset email                                      |
| POST   | `/accounts/password-reset/confirm`                                | Set a new password with the emailed one-time token                  |

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses school email as identifier:
   - Name, course/class, gender, date of birth, language, elective, and extension activity
   - Active/inactive account status and a salted PBKDF2 password hash
3. **Staff** - Uses school email as identifier:
   - Name, role, department, account status, and a salted PBKDF2 password hash

All profile, session, and activity data is stored in memory and resets when the server restarts.

Set `STAFF_REGISTRATION_KEY` before starting the server to enable staff account creation.
Registered students must use their bearer token to sign themselves up or unregister;
staff can manage registered participants. The legacy email-only activity flow remains
available for addresses without a profile.
To deliver password reset tokens, configure `SMTP_HOST` and optionally `SMTP_PORT`,
`SMTP_FROM`, `SMTP_USERNAME`, and `SMTP_PASSWORD`. Reset requests intentionally return
the same response whether or not an account exists. Authenticated requests use
the standard bearer-token authorization header. Student accounts can only view their own
profile; staff accounts can view profiles and change account status.
