# Mergington High School API

The FastAPI application serves extracurricular activities, student and staff
profiles, and private complaint workflows.

## Getting Started

From the repository root, install the dependencies and start the application:

```sh
pip install -r requirements.txt
uvicorn src.app:app --reload
```

For activity staff authentication, provision a teacher from the `src` directory:

```sh
cd src
python manage_teachers.py add teacher-username
```

The command prompts for a password and stores only a PBKDF2 hash in
`teacher_credentials.json`. The empty schema is in
`teacher_credentials.example.json`; no teacher account is created by default.
Keep the credentials file private and use HTTPS outside localhost.

Complaint accounts are configured with the `SCHOOL_USERS` environment variable,
a JSON object mapping school emails to passwords and `student`, `staff`, or
`admin` roles. There are no default complaint accounts. Manage this setting
securely and do not expose credentials in client-side code.

## API Endpoints

| Method | Endpoint | Description |
| ------ | -------- | ----------- |
| GET | `/activities` | List activities and participant emails |
| POST | `/activities/{activity_name}/signup?email=student@mergington.edu` | Register a participant (staff or that student's active profile) |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Unregister a participant (staff or that student's active profile) |
| POST | `/auth/login` | Authenticate a `SCHOOL_USERS` account or provisioned teacher with HTTP Basic |
| POST | `/complaints` | Submit a complaint as an authenticated student |
| GET | `/complaints` | List a student's own complaints or all complaints for staff |
| GET | `/complaints/{id}` | View an authorized complaint thread |
| PATCH | `/complaints/{id}` | Update status to `New`, `Processing`, or `Resolved` as staff |
| POST | `/complaints/{id}/replies` | Add a staff reply |
| GET | `/complaints/{id}/attachment` | Download an attachment from an authorized complaint |
| POST | `/students` | Create an inactive student profile and request email verification |
| POST | `/students/verify` | Verify a student's email address |
| POST | `/students/verification/request` | Resend an expired verification token (one-minute cooldown) |
| POST | `/staff` | Create a staff profile using the staff registration key |
| POST | `/accounts/login` | Log in to a profile account and receive a bearer token |
| GET | `/students` | List student profiles (profile staff only) |
| GET | `/students/{email}` | View your student profile or, as profile staff, another student's profile |
| GET | `/staff` | List profile staff accounts (profile staff only) |
| GET | `/staff/{email}` | View a staff profile (profile staff only) |
| PATCH | `/accounts/{email}/status` | Activate or deactivate a profile account (profile staff only) |
| POST | `/accounts/password-reset` | Request a password reset email |
| POST | `/accounts/password-reset/confirm` | Set a new password with the emailed one-time token |

## Profiles and Account Security

Student profiles include name, school email, course/class, gender, date of birth,
language, elective, extension activity, account status, and a salted PBKDF2
password hash. Student email addresses must be verified before an account can
become active. Staff profiles include name, school email, role, department,
account status, and a salted PBKDF2 password hash.

Set `STAFF_REGISTRATION_KEY` to enable profile staff registration. Configure
`SMTP_HOST` and optionally `SMTP_PORT`, `SMTP_FROM`, `SMTP_USERNAME`, and
`SMTP_PASSWORD` to send verification and password-reset tokens. Verification
tokens expire after 30 minutes and can be resent with a one-minute cooldown.
Password-reset requests return the same response whether or not an account
exists. Profile API requests use bearer tokens; students may view and manage
only their own profile and activity signup. Staff can view profiles and manage
account status and activity participants.

Complaint users and profile accounts are separate stores with separate login
methods. Complaint threads and attachments are visible only to their student or
to staff and administrators. Attachments are limited to 5 MB.

All profile, session, complaint, and activity data is stored in memory and resets
when the server restarts.
