# RailConnect 🚆

A Railway Reservation Backend API built using **FastAPI, SQLModel, SQLite and Python**. RailConnect provides APIs for user authentication, railway administration, train search, journey management, seat availability, fare calculation and ticket booking.

## Features

### 1. User Authentication
- Passenger registration and login.
- JWT-based authentication.
- Protected user profile.
- Logout with token revocation.
- Forgot password and password reset.
- Password hashing using Argon2.
- Token versioning to invalidate existing access tokens after password reset.

### 2. Railway Administration
Admin-only APIs for:
- Creating, updating and deactivating trains.
- Managing stations.
- Managing train routes and stop timings.
- Creating coaches and seats.
- Managing fare rules.

### 3. Train and Journey Management
- Search trains using source and destination stations.
- View train details and routes.
- Manage journey schedules.
- Check journey seat availability.
- Generate fare quotes.

### 4. Booking Management
- Authenticated passengers can book available seats.
- Unique PNR generation.
- View booking details and booking history.
- Public PNR status lookup.
- Cancel bookings and release seats.
- Prevent overlapping seat bookings.
- Preserve fare snapshots when fare rules change.

### 5. Reliability
- SQLModel-based database models.
- Alembic database migrations.
- Input validation and HTTP error handling.
- Database constraints and triggers for seat-conflict prevention.
- Automated API and business-logic tests.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API framework |
| Uvicorn | ASGI server |
| SQLModel | ORM and database models |
| SQLite | Database |
| Pydantic | Data validation and settings |
| Alembic | Database migrations |
| PyJWT | JWT authentication |
| pwdlib + Argon2 | Password hashing |
| Pytest | Automated testing |
| HTTPX | API testing client |

## Project Structure

```text
RailConnect/
├── alembic/
│   └── versions/
├── app/
│   ├── api/
│   │   ├── dependencies.py
│   │   └── routes/
│   ├── core/
│   │   ├── cancellation.py
│   │   ├── config.py
│   │   ├── security.py
│   │   └── tokens.py
│   ├── db/
│   ├── models/
│   ├── schemas/
│   └── main.py
├── scripts/
│   └── create_admin.py
├── screenshots/
├── tests/
├── .env.example
├── .gitignore
├── alembic.ini
├── requirements.txt
└── README.md
```

## Installation and Setup

### Prerequisites
- Python 3.12 recommended.
- Git.
- Terminal or VS Code.

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd RailConnect
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Generate a secure secret:

```bash
openssl rand -hex 32
```

Add the generated value to `.env` as `SECRET_KEY`.

Example configuration:

```env
APP_NAME=RailConnect
APP_VERSION=0.1.0
DEBUG=false
DATABASE_URL=sqlite:///./railconnect.db
SECRET_KEY=your-generated-secret
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Keep your actual `.env` file private. Never commit it to GitHub.

### 5. Run database migrations

```bash
alembic upgrade head
```

### 6. Create an admin account

```bash
python -m scripts.create_admin
```

Follow the terminal prompts to enter the admin name, email and password.

### 7. Start the development server

```bash
uvicorn app.main:app --reload
```

The API will be available at:

`http://127.0.0.1:8000`

## API Documentation

FastAPI provides interactive API documentation:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

### API Endpoints

#### Authentication and Users

| Method | Endpoint | Description |
|---|---|---|
| POST | `/users/register` | Register passenger |
| POST | `/users/login` | Login |
| GET | `/users/me` | Get current profile |
| POST | `/users/logout` | Logout and revoke token |
| POST | `/users/forgot-password` | Request password reset |
| POST | `/users/reset-password` | Reset password |

#### Trains

| Method | Endpoint | Description |
|---|---|---|
| POST | `/trains/` | Create train (admin) |
| GET | `/trains/` | List trains |
| GET | `/trains/search` | Search trains |
| GET | `/trains/{train_id}` | Get train details |
| PATCH | `/trains/{train_id}` | Update train (admin) |
| PATCH | `/trains/{train_id}/deactivate` | Deactivate train (admin) |

#### Stations

| Method | Endpoint | Description |
|---|---|---|
| POST | `/stations/` | Create station (admin) |
| GET | `/stations/` | List stations |
| GET | `/stations/{station_id}` | Get station details |
| PATCH | `/stations/{station_id}` | Update station (admin) |
| PATCH | `/stations/{station_id}/deactivate` | Deactivate station (admin) |

#### Train Routes and Stops

| Method | Endpoint | Description |
|---|---|---|
| POST | `/trains/{train_id}/stops` | Add train stop (admin) |
| GET | `/trains/{train_id}/stops` | Get train route |
| PATCH | `/trains/{train_id}/stops/{stop_id}` | Update stop (admin) |
| DELETE | `/trains/{train_id}/stops/{stop_id}` | Delete stop (admin) |

#### Coaches and Seats

| Method | Endpoint | Description |
|---|---|---|
| POST | `/trains/{train_id}/coaches` | Create coach (admin) |
| GET | `/trains/{train_id}/coaches` | List coaches |
| POST | `/coaches/{coach_id}/seats` | Create seat (admin) |
| GET | `/coaches/{coach_id}/seats` | List seats |

#### Journeys

| Method | Endpoint | Description |
|---|---|---|
| POST | `/journeys/` | Create journey (admin) |
| GET | `/journeys/` | List journeys |
| GET | `/journeys/{journey_id}` | Get journey details |
| PATCH | `/journeys/{journey_id}/cancel` | Cancel journey (admin) |
| GET | `/journeys/{journey_id}/availability` | Check seat availability |
| GET | `/journeys/{journey_id}/fare-quote` | Get fare quote |

#### Bookings

| Method | Endpoint | Description |
|---|---|---|
| POST | `/bookings/` | Create booking |
| GET | `/bookings/my` | View own bookings |
| GET | `/bookings/{booking_id}` | Get booking details |
| PATCH | `/bookings/{booking_id}/cancel` | Cancel booking |
| GET | `/bookings/pnr/{pnr}` | Look up booking by PNR |

#### Fare Rules

| Method | Endpoint | Description |
|---|---|---|
| POST | `/fare-rules/` | Create fare rule (admin) |
| GET | `/fare-rules/` | List fare rules |
| GET | `/fare-rules/{fare_rule_id}` | Get fare rule |
| PATCH | `/fare-rules/{fare_rule_id}` | Update fare rule (admin) |

#### Health

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Application health check |

**Authorization:** Protected endpoints require a valid Bearer access token. Administrative operations require an ADMIN account.

## Database Migrations

RailConnect uses Alembic to manage database schema changes.

Apply migrations:

```bash
alembic upgrade head
```

Check the current revision:

```bash
alembic current
```

Check whether model changes require a migration:

```bash
alembic check
```

## Running Tests

Run the complete test suite:

```bash
python -m pytest -v
```

The project currently has **75 passing automated tests** covering authentication, train and station management, booking workflows, seat availability, cancellation, fare calculations and database constraints.

## Screenshots

API screenshots will be added in the `screenshots/` directory.

Planned examples:
- Passenger registration and login.
- Unauthorized access and invalid login.
- Forgot password and reset password.
- Admin train and station management.
- Train search and route details.
- Seat availability and fare quote.
- Successful booking and PNR.
- Booking history and cancellation.
- Automated test results.

## Security Notes

- Passwords are stored as Argon2 hashes.
- JWTs have an expiry time and unique token identifiers.
- Logout revokes access tokens.
- Password reset tokens are stored as hashes, expire and can only be used once.
- Password reset increments the user's token version to invalidate previous access tokens.
- Admin privileges are assigned through the dedicated admin creation script, not public registration.
- Environment secrets and local database files are excluded from version control.

## Project Scope and Limitations

RailConnect is an educational railway reservation backend using fictional railway data.

- It does not connect to the official Indian Railways reservation system.
- It does not process real payments or integrate with a payment gateway.
- Password reset currently uses a development-oriented token simulation; production email delivery is not configured.
- SQLite is used for the current development database.

## License

This project is developed for educational and learning purposes.
