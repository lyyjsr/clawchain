# Security Policy

## Supported versions

This project is under active development. Security fixes are applied on the latest mainline version.

## Reporting a vulnerability

If you discover a security issue:

1. Do not open a public issue with exploit details.
2. Contact maintainers privately with:
   - impact summary
   - reproduction steps
   - affected files/versions
3. Allow reasonable time for triage and patching before public disclosure.

## Scope

Typical security-sensitive areas:

- secret/config handling (`backend/data/config.json`, `.env`)
- runtime logs/sessions under `backend/data/agents/`
- tool execution and path validation

## Deployment warning

ClawChain is designed as a local-first application. The backend can execute
commands, read and write files, and update runtime configuration. It does not
provide built-in user authentication and must not be exposed directly to the
public internet.

- Keep the default `127.0.0.1` bind address for local use.
- Use `--host 0.0.0.0` only on a trusted network and only when remote access is
  intentional.
- For any remote deployment, add authentication, TLS, network access controls,
  and a hardened reverse proxy.
- Never commit `.env`, `backend/data/config.json`, session data, logs, or local
  databases.
