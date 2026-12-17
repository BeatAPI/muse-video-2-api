# Security Policy

## API Key Safety
- Always pass `BEATAPI_API_KEY` via environment variables or a secret manager.
- Never hardcode BeatAPI keys in client-side browsers, mobile apps, or committed `.env` files.
- Rotate compromised keys immediately in the [BeatAPI Dashboard](https://beatapi.io/dashboard).

## Reporting a Vulnerability
Please report security issues privately to `eric@beatapi.io` with steps to reproduce. Do not open public GitHub issues for credential leaks or security vulnerabilities.
