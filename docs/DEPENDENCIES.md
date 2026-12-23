# Dependency maintenance — A08, first increment

## Scope and evidence

The application remains FastAPI/Jinja on Python 3.11. This increment locks and
audits Python libraries, release tools and the deployment client, and verifies
the vendored browser PDF.js distribution. It does not change PDF/OCR process
isolation, account setup, login/reset limits, password storage or log privacy.

The earlier default Python 3.12 workspace contained older PDF packages with
reported advisories. That is not a production package inventory. The recorded
Python 3.11 regression environment already used newer PDF packages; a fresh
scan of that recorded set found no known advisories. The candidate pins those
reviewed versions rather than letting subsequent builds choose versions
independently. No advisories are ignored or accepted by this implementation.

Current clean Python 3.11 installation evidence is summarized in
[verification.json](dependencies/verification.json). The complete normal and
shuffled suites and the container dependency gate must pass before promotion.
Manual production workflow testing remains deferred.

## Dependency files

| Inputs | Generated, hash-verified lock | Purpose |
|---|---|---|
| `requirements.in` | `requirements.txt` | Runtime, including pinned pip/setuptools/wheel |
| `requirements-test.in` | `requirements-test.txt` | Same runtime graph plus pytest, PyMuPDF and Playwright |
| `requirements-tools.in` | `requirements-tools.txt` | Isolated uv/pip-audit release tooling |
| `requirements-deploy.in` | `requirements-deploy.txt` | Hugging Face client and its full dependency graph |

`requirements-test.in` constrains shared packages to the runtime lock. Each lock
includes transitive versions and distribution hashes. Resolution retains
platform markers, including Windows-specific packages and the exclusion of
uvloop on Windows. Python 3.11/Linux is the release-tested platform; universal
lock resolution does not establish test coverage for other platforms.

Runtime no longer installs pytest. PyMuPDF/Playwright and their test-only
dependencies are outside the production image. Direct imports such as Pillow,
Starlette and MarkupSafe are explicitly owned in the runtime input.

## Install and update

Use a clean Python 3.11 virtual environment:

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install --require-hashes --only-binary=:all: -r requirements.txt
bash scripts/install_pillow_backport.sh .venv/bin/python
.venv/bin/python -m pip check
```

For the complete test suite, install `requirements-test.txt` instead, followed
by `python -m playwright install --with-deps chromium` and the system Tesseract
packages. The temporary ImageMath backport supports Linux x86-64
CPython 3.11 with Docker. The cloud setup also supports a matching native
compiler when the output hash is identical. A wheel-only installation
remains vulnerable and cannot qualify for release.

To update a direct version, edit the appropriate `.in` file, then regenerate
with the locked tool version in an isolated environment:

```bash
python3.11 -m venv .venv-tools
.venv-tools/bin/python -m pip install --require-hashes --only-binary=:all: -r requirements-tools.txt
PATH="$PWD/.venv-tools/bin:$PATH" python scripts/lock_dependencies.py
python scripts/lock_dependencies.py --check
```

Use `--upgrade` on the regeneration command to deliberately refresh transitive
versions. Review every lock diff, audit the selected packages, and run the full
release checks. Do not hand-edit generated hashes or remove a failing advisory
from the report. A changed input or runtime constraint invalidates the relevant
lock fingerprint. Hashes verify distributions; they do not replace review of
the selected upstream releases or protect against a malicious reviewed update.

Docker, the test matrix, audit tooling and deployment installs require hashes
and binary wheels. Missing wheels, hash mismatches and incompatible metadata
fail installation. The deployment client is pinned to 2.2.0, the client version
used by the verified 7.48 deployment.

## Required release gate

The reusable release workflow now requires:

1. Current lock fingerprints, vendor file integrity and release metadata.
2. A container built from the production Docker recipe, with `pip check` and
   an actual installed-package inventory, including packaging tools. The first container run caught the base image
   supplying an unpinned wheel package; it is now explicitly pinned to 0.48.0.
3. A strict PyPI advisory scan of that inventory, exact report coverage, and a
   CycloneDX **Python dependency** SBOM.
4. Clean test, tooling and deployment installs and complete scans of their
   installed inventories. Every runtime image package must match the test
   environment's installed version; additional test packages are permitted.
5. The full normal/shuffled Python 3.11 suites with Chromium/Tesseract and no
   failed or skipped tests.

Audit service failures, unknown/unscanned packages, empty or incomplete
reports, version mismatches and unresolved advisories fail the gate.
The [temporary Pillow policy](dependencies/pillow-backport.md) requires
binary proof for one upstream fix in the runtime and test environments. The deployment
job depends on this gate and retains the existing backup/version checks.
Audit reports, inventories, image identity, lock/Dockerfile hashes and the SBOM
are retained as GitHub artifacts for 14 days, including after failures where
results exist. Repository-admin enforcement of checks before merge remains
the separately documented [release-gate limitation](RELEASE_GATES.md).

The Python SBOM is not an OS or full application-code SBOM. The container base
tag and system packages are not made bit-for-bit reproducible by these Python
locks. A CI-built image is evidence for the checked recipe and commit; it is not
a claim that a separately built production image has the same image ID.

## Vendored browser PDF.js

PDF.js remains at the already vendored **4.10.38**. All 188 vendored distribution
files were compared with the npm tarball after verifying its registry-provided
SHA-512 integrity. The reviewed source, integrity and per-file SHA-256 hashes
are recorded in [the vendor manifest](dependencies/pdfjs-manifest.json).

The metadata gate rejects changed, missing or added vendor files. The dependency
gate queries npm's bulk advisory service for that exact version and retains the
receipt. This checks the actual vendored distribution, without introducing an
npm application build or installing unused optional npm packages. The library
remains self-hosted; evaluation stays disabled and user documents are not sent
to a CDN. Future vendor updates require repeating the upstream integrity/file
comparison and browser/PDF workflow checks before replacing the manifest.

## Parser and OCR increments

Native PDF extraction now has a separate bounded subprocess in the current
[PDF reader increment](PDF_READER_LIMITS.md). The current [OCR worker increment](OCR_WORKER_LIMITS.md) moves PDFium, image
decoding and Tesseract into a separate bounded process group as well. Clean
advisory scans and these process limits do not establish resistance to every
hostile document or provide a full OS sandbox.

## Release tooling update in candidate 7.59

The mandatory dependency gate reported **PYSEC-2026-4321 / GHSA-hq85-5cpj-mr62**
in uv 0.12.23 during this candidate's verification. Its bundled trust store
included a root associated with compromised intermediate CA keys; the advisory
identifies **0.13.4** as the fix. The isolated tools input now pins that version,
and its hashed lock was regenerated with uv 0.13.4. Other package versions in
that lock, the application/test/deployment locks and the Docker image are
unchanged. A local strict audit of all 32 installed tooling packages passed
with complete coverage and no known reported advisories. Full CI evidence is
recorded on PR #364; the earlier verification.json remains historical 7.50
evidence rather than a current advisory claim.


## pypdf patch in v8.22

The release audit reported CVE-2026-115572, CVE-2026-115585 and CVE-2026-115580 in pypdf 6.21.1. The reviewed [6.21.2 release](https://github.com/py-pdf/pypdf/releases/tag/6.21.2) fixes repeated full-file loads and malformed cross-reference table limits. The runtime pin is now 6.21.2; runtime/test lock hashes were regenerated with the locked uv 0.13.4. All other package selections were retained. No advisory is suppressed. PDF reader, intake and OCR checks plus the full release suites verify compatibility.

## Document workload charts — Apache ECharts

The dashboard vendors the unmodified **ECharts 6.1.0** full browser build locally.
Its declared bundled runtime graph includes **zrender 6.1.0** and **tslib 2.3.0**.
All three npm archives were checked against their published SHA-512 integrity;
[the manifest](dependencies/echarts-manifest.json) records provenance and each
shipped file's SHA-256 hash. Apache-2.0, BSD-3-Clause, 0BSD and upstream bundled
D3 notices are retained beside the asset. No Python requirement changes or CDN
requests are introduced.

The vendor gate checks the complete ECharts file set and dependency provenance.
The npm bulk audit submits all three exact packages, fails on any advisory or
unexpected response, and writes a separate `vendor-audit-echarts.json` receipt.
The CI dependency artifact includes that receipt and the ECharts manifest.
Local audits found no reported advisories in the pinned graph; full release CI
must pass before deployment. See [the dashboard guide](DOCUMENT_WORKLOAD_DASHBOARD.md).

### PptxGenJS / JSZip stock presentation export

The Supplies stock dashboard uses unmodified **PptxGenJS 4.0.1** `dist/pptxgen.min.js` (MIT) with unmodified **JSZip 3.10.1** `dist/jszip.min.js` (MIT option). Both are stored under `static/vendor/pptxgenjs`; their npm archives are SHA-512 verified and runtime/license files are SHA-256 pinned in `docs/dependencies/pptxgenjs-manifest.json`. No CDN or runtime npm installation is used. The separately supplied JSZip distribution is used instead of PptxGenJS's opaque combined bundle.

JSZip's browser distribution embeds **lie 3.3.0**, **immediate 3.0.6**, **pako 1.0.5** and **setimmediate 1.0.5**; those versions, upstream archive integrity and licenses are recorded in the same manifest. All 15 pako source modules in JSZip's unminified distribution matched the pako 1.0.5 archive exactly. JSZip's v3.10.1 upstream lock resolves lie/immediate/setimmediate to these versions; its browser stream module is a shim, excluding Node's readable-stream dependency implementation. Node-only PptxGenJS image-size/https code is not part of the browser distribution. MIT license texts are retained for all packages; pako's upstream MIT license and the zlib source copyright/license notice are both included.

`check_vendor_dependencies.py` verifies the complete runtime file set and dependency provenance, then submits the root package, JSZip and all embedded versions to npm's bulk advisory endpoint. A nonempty or malformed result fails the dependency gate. The reusable release workflow includes this manifest and advisory receipt in dependency artifacts.

### Apprise private-channel pilot

Apprise **2.0.1** (BSD-2-Clause) is installed from PyPI using hashed runtime/test locks. The reviewed wheel SHA-256 is `2a9b0f4fc906227f70998ea4462184dd605e796d3932e6e7ce0fe0f134048610`; the installed distribution retains its license. Additional base dependencies (including Requests, Requests-OAuthlib/OAuthlib and Markdown) are pinned in the same locks; optional all-provider extras are not installed. Existing package versions were retained when regenerating with locked uv 0.13.4. The locked runtime audit found no known vulnerabilities.

The pilot uses only Apprise's Telegram provider with structured, host-secret credentials and a fixed HTTPS endpoint. It does not accept arbitrary user-supplied notification URLs or send business contents. Provider behavior is verified using mocked HTTP, and the standard production-image audit/SBOM covers the full installed graph. See [setup and delivery semantics](APPRISE_TELEGRAM_DIGESTS.md).

## RapidFuzz spelling suggestions (v8.54)

RapidFuzz **3.14.6** is MIT licensed and requires Python >=3.11, matching the production runtime. Source: https://github.com/rapidfuzz/RapidFuzz ; release metadata: https://pypi.org/project/RapidFuzz/3.14.6/ . The reviewed Linux CPython 3.11 wheel `rapidfuzz-3.14.6-cp311-cp311-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl` has SHA-256 **3d5d90bae3c6fb7ea34da968c9f23070e8440edb827a28b242580e0108110b14**, verified against PyPI metadata. Universal runtime/test locks retain all supported distribution hashes; no existing pins were upgraded and no other dependency was added. Locked runtime audit found no known vulnerabilities; the ordinary production-image/SBOM/test/tool/deploy gates still apply.

The pilot uses `rapidfuzz.distance.OSA` locally for conservative word edits. It sends no query or candidate data to an external provider and stores no new index. `search_typo.py` is included in the explicit deployment runtime closure. See [usage, boundaries and verification](TYPO_TOLERANT_SEARCH.md).

### FullCalendar Schedule pilot

FullCalendar **6.1.22 Standard**, the **6.1.22 Luxon3 adapter**, and **Luxon 3.7.2** are MIT licensed and locally vendored. The Standard bundle embeds six FullCalendar 6.1.22 modules and **Preact 10.12.1**, resolved by the upstream release lockfile. The complete ten-package inventory, archive SHA-512 integrity, licenses and runtime SHA-256 receipts are in `docs/dependencies/fullcalendar-manifest.json`. No Premium Scheduler code, CDN request, runtime npm installation or Python dependency is introduced.

`fullcalendar-with-timezone.js` is exactly the three unmodified upstream runtime files joined with newlines. The vendor gate verifies the full file set, complete bundled-package provenance and the exact concatenation, then audits all ten pinned package versions through npm. CI retains the FullCalendar manifest and its separate advisory receipt. The initial audit found no reported advisories.

Both v6.1.22 and v7.1.3 were released October 16, 2026. The maintained v6 line passed the browser/timezone prototype; v7's time-grid header rendering was unsuitable in the tested standalone setup. See [the pilot guide](CALENDAR_SCHEDULE.md) for behavior, limits and verification.

### OAuthLib release-gate repair (9.98)

The November 6, 2026 PR audit reported CVE-2026-49272 /
GHSA-3jp2-3mrg-2vxc in OAuthLib 4.0.0, pulled through requests-oauthlib/Apprise.
Pin OAuthLib 4.0.1, the advisory's fixed version, and regenerate runtime/test
locks using uv 0.13.4 without upgrading unrelated packages. No advisory exclusion
is added. Tooling/deployment locks are unchanged. The device-code token endpoint
is not an Office Connect feature, but the dependency must still pass the complete
audit gate.

## OpenTelemetry API release-gate repair (10.34)

CI 43807788405 reported CVE-2026-126360 / GHSA-mf5v-w3w3-f6cg in
opentelemetry-api 1.45.1, brought in by FastAPI 0.150.0. The advisory describes
quadratic regex processing of crafted trace-context values, including possible
JSON metadata carriers. Pin the advisory's fixed 1.45.2 and regenerate the
runtime/test locks using locked uv 0.13.4 without upgrading unrelated packages.
No advisory exclusion or weakened check is added. Fresh complete CI is required
before release; the prior documentation-only checks do not certify this repair.

## filelock tooling/deploy repair (10.83)

CI 47595486969 reported 30 advisories in filelock 4.2.4, a transitive dependency of the
release tooling (uv, pip-audit) and the deployment client (huggingface-hub). 29 are fixed
only in 4.3.0, so `requirements-tools.in` and `requirements-deploy.in` pin filelock 4.3.0 and
both locks were regenerated with locked uv 0.13.4 without upgrading other packages. Both
locks install with hashes, pass `pip check` and audit clean. The runtime and test locks do
not include filelock. No advisory exclusion or weakened check is added.

## pypdf audit repair (December 22, 2026)

The [runtime audit](https://github.com/jongsky25/css-is/actions/runs/51146112624/job/157954139155)
blocked pypdf 6.21.4. [CVE-2026-150312](https://osv.dev/vulnerability/GHSA-vxwm-8m4v-3m2w)
concerns excessive memory use during PDF processing. The advisory lists
7.2.0 as fixed. The runtime and test locks use 7.4.2, the current stable
release for Python 3.11. Locked uv 0.13.4 regenerated both files without
changing any other package version. Both distribution hashes match PyPI.

The hashed test install passed `pip check`. The strict local inventory
scan reported only the existing Pillow finding, and the repository
verified the backported module. Keep the existing process isolation,
resource limits, Pillow checks and release gates in place.
