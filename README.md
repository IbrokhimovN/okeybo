# Okeybo — Mobile Backend API

Production-ready Django + DRF backend for a mobile application with phone-based OTP authentication, JWT tokens, and user profile management.

## Tech Stack

| Component        | Technology                          |
|------------------|-------------------------------------|
| Framework        | Django 4.2 + Django REST Framework  |
| Auth             | JWT (SimpleJWT)                     |
| OTP Storage      | Redis                               |
| Database         | PostgreSQL                          |
| SMS              | Twilio (pluggable, with fake mode)  |
| API Docs         | Swagger / ReDoc (drf-spectacular)   |

## Project Structure

```
okeybo/
├── apps/
│   ├── authentication/      # OTP login (send-otp, verify-otp)
│   │   ├── serializers.py
│   │   ├── views.py
│   │   └── urls.py
│   ├── users/               # User model, profile, avatar
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── admin.py
│   └── common/services/     # (reserved for future shared logic)
├── common/
│   ├── exceptions.py        # Domain exceptions + global handler
│   ├── renderers.py         # Uniform {success, data/error} envelope
│   └── phone.py             # E.164 phone normalization
├── services/
│   ├── otp.py               # OTP generation/verification (Redis)
│   └── sms.py               # SMS abstraction (Fake + Twilio)
├── config/
│   ├── settings/
│   │   ├── base.py          # Shared settings
│   │   ├── development.py   # PostgreSQL, DEBUG=True
│   │   └── production.py    # PostgreSQL, security headers
│   ├── urls.py
│   └── wsgi.py
├── media/avatars/            # User avatar uploads
├── manage.py
├── requirements.txt
├── .env.example
└── README.md
```

## Quick Start

### 1. Clone & create virtual environment

```bash
git clone <repo-url> okeybo && cd okeybo
python -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env — at minimum set SECRET_KEY
```

### 4. Start Redis

```bash
# Ubuntu/Debian
sudo apt install redis-server
sudo systemctl start redis

# macOS (Homebrew)
brew install redis && brew services start redis

# Docker
docker run -d -p 6379:6379 redis:7-alpine
```

### 5. Run migrations & start server

```bash
python manage.py migrate
python manage.py runserver
```

### 6. (Optional) Create superuser

```bash
python manage.py createsuperuser
# Enter phone number when prompted
```

## API Endpoints

### Authentication

| Method | Endpoint              | Auth     | Description                        |
|--------|-----------------------|----------|------------------------------------|
| POST   | `/auth/send-otp/`     | No       | Send 6-digit OTP to phone         |
| POST   | `/auth/verify-otp/`   | No       | Verify OTP, get JWT tokens         |
| POST   | `/auth/token/refresh/` | No      | Refresh access token               |

### User Profile

| Method | Endpoint         | Auth     | Description                |
|--------|------------------|----------|----------------------------|
| GET    | `/me/`           | Bearer   | Get current user profile   |
| PUT    | `/me/`           | Bearer   | Update profile fields      |
| POST   | `/me/avatar/`    | Bearer   | Upload/replace avatar      |

### Documentation

| Endpoint     | Description       |
|--------------|-------------------|
| `/docs/`     | Swagger UI        |
| `/redoc/`    | ReDoc             |
| `/schema/`   | OpenAPI 3 schema  |

## API Examples

### Send OTP

```bash
curl -X POST http://localhost:8000/auth/send-otp/ \
  -H "Content-Type: application/json" \
  -d '{"phone": "+998901234567"}'
```

Response:
```json
{
  "success": true,
  "data": {
    "message": "OTP sent"
  }
}
```

### Verify OTP

```bash
curl -X POST http://localhost:8000/auth/verify-otp/ \
  -H "Content-Type: application/json" \
  -d '{"phone": "+998901234567", "code": "123456"}'
```

Response:
```json
{
  "success": true,
  "data": {
    "access": "eyJ...",
    "refresh": "eyJ...",
    "is_new_user": true
  }
}
```

### Get Profile

```bash
curl http://localhost:8000/me/ \
  -H "Authorization: Bearer <access_token>"
```

### Update Profile

```bash
curl -X PUT http://localhost:8000/me/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"first_name": "Ali", "last_name": "Valiyev"}'
```

### Upload Avatar

```bash
curl -X POST http://localhost:8000/me/avatar/ \
  -H "Authorization: Bearer <access_token>" \
  -F "avatar=@photo.jpg"
```

## Error Response Format

All errors follow this envelope:

```json
{
  "success": false,
  "error": "ERROR_CODE"
}
```

Common error codes:

| Code                   | HTTP | Description                             |
|------------------------|------|-----------------------------------------|
| `INVALID_PHONE_NUMBER` | 400  | Phone number failed E.164 validation    |
| `RATE_LIMIT_EXCEEDED`  | 429  | OTP requested too soon (wait 60s)       |
| `OTP_EXPIRED`          | 400  | OTP not found or expired (120s TTL)     |
| `OTP_INVALID`          | 400  | Wrong OTP code                          |
| `TOO_MANY_ATTEMPTS`    | 429  | More than 3 verification attempts       |
| `FILE_TOO_LARGE`       | 400  | Avatar exceeds 2 MB                     |
| `INVALID_FILE_TYPE`    | 400  | Avatar not JPG/PNG/WEBP                 |

## OTP Flow

```
Client                          Server                         Redis
  │                                │                              │
  │  POST /auth/send-otp/          │                              │
  │  {"phone": "+998..."}          │                              │
  │──────────────────────────────► │                              │
  │                                │  Check rate limit key         │
  │                                │─────────────────────────────►│
  │                                │  Set OTP (120s TTL)          │
  │                                │  Set rate key (60s TTL)      │
  │                                │  Clear attempts counter      │
  │                                │─────────────────────────────►│
  │                                │  Send SMS (or print fake)    │
  │  ◄──────────────────────────── │                              │
  │  {"success": true}             │                              │
  │                                │                              │
  │  POST /auth/verify-otp/        │                              │
  │  {"phone": "+998...",          │                              │
  │   "code": "123456"}            │                              │
  │──────────────────────────────► │                              │
  │                                │  Check attempts < 3          │
  │                                │  Compare OTP code            │
  │                                │─────────────────────────────►│
  │                                │  Delete OTP + attempts       │
  │                                │  Get/create User             │
  │                                │  Issue JWT tokens            │
  │  ◄──────────────────────────── │                              │
  │  {"access": "...",             │                              │
  │   "refresh": "..."}           │                              │
```

## Redis Configuration

Default: `redis://localhost:6379/0`

Set via `.env`:

```ini
REDIS_URL=redis://localhost:6379/0
```

Redis keys used:

| Key Pattern            | TTL  | Purpose                      |
|------------------------|------|------------------------------|
| `otp:code:<phone>`     | 120s | Stores the 6-digit OTP       |
| `otp:rate:<phone>`     | 60s  | Rate limit (1 req/min)       |
| `otp:attempts:<phone>` | 120s | Failed verification counter  |

## Security Notes

- Phone numbers are normalized to E.164 before any operation
- The `/auth/send-otp/` endpoint does not reveal whether a user exists
- OTP codes are deleted after successful verification (single-use)
- Failed attempts are tracked; after 3 failures the OTP is burned
- DRF throttling limits anonymous and authenticated request rates
- JWT access tokens expire in 15 minutes; refresh tokens in 7 days
- Avatar uploads are validated for both file size (2 MB) and format
- Old avatar files are physically deleted from disk on replacement

## Environment Variables

See [`.env.example`](.env.example) for all options:

```ini
SECRET_KEY=change-me-to-a-long-random-string
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_SETTINGS_MODULE=config.settings.development
REDIS_URL=redis://localhost:6379/0
SMS_FAKE_MODE=True
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_FROM_NUMBER=+1234567890
DATABASE_URL=sqlite:///db.sqlite3
```

Set `SMS_FAKE_MODE=True` for local development — OTPs are printed to the console instead of being sent via SMS.