# Contributing Guide

[中文](CONTRIBUTING.md) | English

Thanks for helping make this tool safer. Every line of code here can affect someone's device — please be careful.

## Development Environment

- Windows 10/11 + Python 3.10+
- `pip install -r requirements.txt`
- `python -m src.main` to launch
- Provide official stable libimobiledevice binaries in `bin/`

## Submission Workflow

1. Fork the repository and create a branch: `feature/xxx`, `fix/xxx`, or `docs/xxx`.
2. Follow PEP8: 4-space indentation, line length around 120 or less, comments that explain *why*.
3. New features must include: a use case, a safety-impact analysis, and test records from a real device or emulator.
4. Run `python -m compileall -q src` and `flake8 src --max-line-length=120 --extend-ignore=E501,W503` locally.
5. Open a PR describing the scope and how you verified it.

## Untouchable Rules

- Never bypass secondary confirmation in `src/core/safety.py`.
- Never allow non-official, jailbroken, or modified IPSW firmware.
- Never bypass Apple's signature mechanism; no TSS ticket forgery or SHSH bypass.
- No jailbreak, iCloud/activation bypass, ads, telemetry, or closed-source dependencies.
- Never silently upload logs, device info, or firmware to any server.
- Never commit libimobiledevice binaries or modified upstream source to the repository.

## Issue Guidelines

- Bug reports: use the bug template; include model, ProductType, iOS version, flashing mode, and a sanitized error log.
- Feature requests: use the suggestion template, describe a real scenario, and confirm no prohibited feature is involved.
- If a device is bricked, stop flashing immediately and export diagnostics from the **Log** tab.

## Code of Conduct

Respect every contributor. Do not submit patches containing malicious code, ads, telemetry, or closed-source dependencies.

## License

By contributing, you agree to release your work under the MIT License.
