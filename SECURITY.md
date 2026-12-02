# Security policy

Home NAS stores people's private files, so security reports are taken seriously.

## Reporting a problem

Please **don't open a public issue** for a security problem.
Use GitHub's **[private vulnerability report](../../security/advisories/new)** on this repository and include:

- what an attacker could do (read someone's files, sign in without a password, …)
- the steps to reproduce it
- the version (see `CHANGELOG.md`)

You'll get a reply within a week. Once a fix is released, you'll be credited in the changelog unless you'd rather not be.

## Design

- Meant for a **home network**. For access from outside, use a private VPN such as Tailscale. Don't forward ports to it.
- Passwords are salted PBKDF2 hashes. 2-step verification uses TOTP (RFC 6238).
- Every API change needs a custom header (CSRF protection). Pages run under a strict Content-Security-Policy.
- Every file path is checked to stay inside the folder the user is allowed to see.
- See the **Security** table in the README for the full list.
