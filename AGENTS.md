# FOD documentation project rules

This repository contains public user documentation for FOD. The FOD source
repository is private; this repository must not become a source-code mirror.

## Keeping documentation current

- Update these documents alongside source changes that alter public behavior,
  configuration, defaults, deployment requirements or user-visible limits.
- Check the current FOD release and its source/configuration before describing
  behavior. State which release a guide covers.
- Keep the example INI and its parameter explanations aligned. Every active
  user-facing example key must be described or intentionally identified as an
  implementation-only/testing option and excluded from the example.
- Check precedence, defaults, supported values, disabled values and validation
  limits against the current implementation.
- Keep internal design proposals, test output, host-specific details, private
  identifiers, credentials, raw benchmarks and source material in the private
  FOD repository. Generic example paths such as `/etc/fod` are allowed when
  needed to explain installation or configuration.
- Use placeholder credentials and endpoints in examples. Review the complete
  staged diff for private information before pushing.
- Verify relative Markdown links and consistency across the architecture,
  configuration guide and example INI.

Commit documentation updates on `main`. Documentation-only commits do not
increment the FOD software version; the guide's stated release applicability
must still be updated when it is refreshed for a new FOD release.
