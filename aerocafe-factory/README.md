# AeroCafé Brand Factory

The factory turns a chosen brief into a brand specification, one SVG logo,
style guide and single-page microsite. An explicit CLI run uses the configured
OpenRouter model; importing the module for offline checks does not load `.env`.

## Saved output and retries

Each attempt renders into a fresh `output/.attempts/<slug>-<unique>/` directory.
Automated checks and the AI judge inspect that candidate. A rejection or failed
attempt cannot replace an earlier useful suite; its candidate remains available
for inspection.

After both gates pass, the complete candidate is promoted atomically into a
new `output/<slug>-<unique>/` directory. Existing `output/<slug>/` suites and
earlier accepted runs are retained. The CLI prints the exact new path. No output
folder or AI judgment means that Ryan has approved the design or its facts.

Do not delete or reorganize older output as part of a retry. The factory does
not provide a cross-device backup; preserve chosen results in the ordinary
personal backup.

## Offline preservation checks

With the existing installed Python dependencies, run:

```sh
python -m pytest -q -p no:cacheprovider tests/test_publication.py tests/test_sanitize.py
```

The preservation tests use temporary synthetic briefs, fake model/judge results,
and injected file errors. They make no provider request and do not inspect real
provider configuration. They do not establish design quality, human acceptance,
or current provider availability.
