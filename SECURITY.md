# Security policy

## Reporting a vulnerability

Please report security problems privately, never in a public issue or pull request: use the
repository's **Security → Report a vulnerability** form, which only maintainers can read.
Include what is affected, how to reproduce it and what an attacker could do. You should hear
back within a week; once a fix is released, the advisory is published with credit to you, if
you want it.

## Supported versions

This is a hackathon entry with no releases. Fixes go into `main`.

## What is not a vulnerability

- **The demo accounts.** Every seeded account shares one published password
  (`demo-password-1`). They exist only in the disposable demo: `APP_ENV=production` disables the
  seed and refuses to start on a database that holds them. Do not expose a demo instance to the
  internet without something in front of it, such as a Cloudflare Access policy.
- **The demo data.** Every person, project and account in the fixtures is fictional.
- **No lock-out on sign-in.** Failed sign-ins are audited and a burst of them is reported as an
  audit check. The hourly limit on changes (`WRITE_LIMIT_PER_HOUR`, 20 by default) caps sign-in
  attempts per client address, but no account is ever locked. This is a known limitation,
  listed in the architecture page.

Reports about any of these are welcome as ordinary issues.

How the application protects accounts, tenants and personal data is described in
[docs/content/project/security.md](docs/content/project/security.md).
