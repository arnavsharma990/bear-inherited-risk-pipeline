# Security policy

`bearpipe` reports only vulnerabilities that are already public in OSV. It does
not publish new vulnerability details, and the dashboard never shows anything
that is not in the committed dataset.

## Reporting a problem

- **In this prototype's code:** open a private security advisory on the
  repository, or email the maintainer. Do not open a public issue with exploit
  details.
- **In a dependency analysed by the pipeline:** report it to that project's
  maintainers through their security policy, or to the registry/OSV. The
  pipeline's job is to surface public advisories, not to triage them.
- **In an OpenSSF project:** follow that project's `SECURITY.md`.

## Scope

The committed dataset contains only public package names, versions, public
advisory IDs, and public Scorecard results. Low Scorecard scores are hygiene
signals and are not accusations about maintainers.
