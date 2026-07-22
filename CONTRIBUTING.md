# Contributing

Thank you for improving OpenData Compass.

## Development workflow

1. Use Python 3.12 and create an isolated virtual environment.
2. Install with `python -m pip install -e ".[dev]"`.
3. Copy `.env.example` to `.env`; never commit credentials.
4. Run `python manage.py migrate`.
5. Make focused changes with tests.
6. Run `make lint` and `make test` before opening a pull request.

External DataHub and portal calls must be mocked in unit tests. Put tests requiring local DataHub behind the `integration` marker and `RUN_DATAHUB_INTEGRATION=1` opt-in. Any new metadata field must retain provenance, render missing values as “Not provided”, and avoid claims not returned by DataHub.

## Adding a public-data source

- Implement `CatalogueImporter` in `compass/services/importers/`.
- Use the portal’s official API where practical, with the configured timeout.
- Validate malformed responses and raise `PortalUnavailable` without leaking credentials.
- Generate URNs with `stable_dataset_urn(source_portal, source_id)`.
- Add normalization and idempotency tests.
- Document API terms and fixture provenance.

## Pull requests

Explain the user-facing outcome, test evidence, and any DataHub version requirement. Keep unrelated formatting or dependency changes out of the same pull request.
