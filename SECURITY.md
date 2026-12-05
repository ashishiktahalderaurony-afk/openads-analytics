# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| `0.1.x` | Yes |

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for suspected security vulnerabilities.

Instead, report vulnerabilities responsibly using **GitHub Private Vulnerability Reporting** (Security tab -> *Report a vulnerability*) with:

- A clear description of the issue and affected component
- Minimal reproduction steps or proof-of-concept using synthetic data
- Potential impact assessment

We aim to acknowledge reports within **72 hours** and coordinate a fix and disclosure timeline with the reporter.

## Security Design Practices

- Strict file size limits (10 MB) and extension validation on CSV/Excel uploads
- Parameterized SQLite queries only
- Host allowlist validation (`https://docs.google.com`) on Google Sheets export URL helpers
- Localhost-restricted default CORS origins
- Zero secrets or real customer datasets committed to source control
