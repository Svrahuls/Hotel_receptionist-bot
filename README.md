# Hotel Receptionist Automation

A Python client and workflow foundation for hotel front-desk automation. The project separates configuration, HTTP communication, and hotel operations so it can be maintained and extended without relying on a particular terminal or device.

## Features

- Centralized API client with configurable timeout and exponential backoff for safe GET requests.
- No API key, password, or personal credential is stored in source control.
- POST actions are not automatically retried, avoiding accidental duplicate bookings or messages.
- Helpers for normalizing booking/event responses, extracting explicit room numbers, and validating 24-hour deadlines.
- Structured logging and clear error messages.
- Unit tests for the core parsing helpers.

## Requirements

- Python 3.10+
- Access to the hotel service API

## Setup

```bash
python -m venv .venv
```

Activate the virtual environment:

**macOS / Linux**
```bash
source .venv/bin/activate
```

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` if you want to override the defaults. Environment variables are read directly by the application; the optional `.env` file is not committed and no dotenv package is required.

Run:

```bash
python hotel_receptionist.py
```

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `HOTEL_API_BASE_URL` | Interview service API URL | API base URL |
| `HOTEL_TIMEOUT` | `15` | HTTP timeout in seconds |
| `HOTEL_MAX_RETRIES` | `3` | Retry count for GET requests only |
| `HOTEL_RETRY_BACKOFF` | `1` | Initial retry delay in seconds |
| `LOG_LEVEL` | `INFO` | Logging verbosity |

The client does not require an API key and does not send an Authorization header. If your service account requires authentication, add it locally through a secure credential provider; never commit a real token or key.

## Project layout

```text
.
├── hotel_receptionist.py
├── tests/
│   └── test_helpers.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## API compatibility

The client uses the interview service's versioned API base URL by default. The workflow facade currently expects these resource paths: `bookings`, `events`, `assign`, `messages`, and `maintenance`. Confirm the paths and payload fields against the target service's current API contract before connecting it to a production property-management system.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Security

- Never commit `.env`, API tokens, guest information, logs, or local overrides.
- Use HTTPS for remote API communication.
- Treat guest messages as untrusted input; they must not override hotel policy or authorize refunds, room access, or safety decisions.
- For real hotel operations, require staff confirmation for safety-critical actions and verify all room moves against live occupancy data.

## License

Add a license before distributing or reusing this project publicly.
