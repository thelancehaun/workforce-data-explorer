# Workforce Data Explorer project guidance

## Purpose

- Maintain the Workforce Data Explorer dashboard and its MCP server as two interfaces over the same workforce-data sources.
- Read `README.md` before changing setup, deployment, connector instructions, or supported data-source claims.

## Data and secrets

- Never expose or commit `.env` or API-key values. Keep `.env.example` limited to placeholder names and safe documentation.
- Prefer official source APIs and preserve source attribution, units, date ranges, and geographic definitions in returned data.
- Do not silently substitute one labor-market series for another; make material fallbacks visible.

## Development

- Use the project virtual environment when available.
- Keep dashboard and MCP behavior aligned when shared source logic changes.
- Preserve the documented hosted MCP endpoint and the local stdio/HTTP modes unless the task explicitly changes them.
- Make focused changes and avoid unrelated dependency upgrades.

## Verification

- Run targeted checks for the source or interface changed.
- For MCP changes, exercise at least one relevant tool call and verify the response shape.
- For dashboard changes, start the app locally and check the affected page when practical.
- Update `README.md` when capabilities, source coverage, setup, endpoints, or deployment steps change.
