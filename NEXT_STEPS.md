# Remaining submission steps

## Current blocker

Enable CPU hardware virtualization in BIOS/UEFI (Intel VT-x or AMD-V/SVM), then reboot Windows.
Docker Desktop and WSL 2 are installed, but local DataHub cannot start while Windows reports
`VirtualizationFirmwareEnabled=False`.

## Completed before reboot

- Audited the application against the Devpost requirements and judging criteria.
- Added Devpost-ready copy and judging evidence in `docs/devpost-submission.md`.
- Added a representative static research brief for judges who do not run the stack.
- Expanded the under-three-minute demo storyboard and recording checklist.
- Replaced the README clone placeholder with the public repository URL.
- Added hackathon positioning and the GitHub Actions badge to the README.
- Fixed deterministic intent noise, whole-token keyword matching, UK constituent geography
  matching, topic relevance gating, open-licence validation, and mismatch limitations.
- Confirmed the GitHub repository is public and anonymously readable.
- Confirmed GitHub detects the Apache-2.0 licence.
- Confirmed the current pushed `main` workflow succeeds.
- Checked all 42 fixture source URLs and replaced one retired GOV.UK road-safety link.
- Ran local quality checks: 32 tests passed, one live integration test skipped; Ruff formatting,
  Ruff lint, Django checks, and migration drift checks passed.

## After reboot

1. Confirm Docker Desktop starts successfully.
2. Start DataHub Core:

   ```powershell
   datahub docker quickstart
   ```

3. Wait for DataHub UI at <http://localhost:9002> and GMS at <http://localhost:8080>.
4. Ingest the fixture catalogue:

   ```powershell
   python manage.py ingest_public_datasets --source fixtures
   ```

5. Start the official DataHub MCP server through the HTTP bridge on port 8001 using the command
   in `README.md`.
6. Start Django:

   ```powershell
   python manage.py runserver
   ```

7. Confirm MCP advertises `search`, `get_entities`, and `save_document`.
8. Run all three example searches and test **Save research brief**.
9. Run the opt-in live integration test.
10. Capture screenshots and record the public video under three minutes.
11. Add the video URL to Devpost and complete the final checklist.
