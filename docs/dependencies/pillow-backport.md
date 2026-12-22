# Expedited Pillow security review, 22 December 2026

## Decision and scope

Require local proof of remediation for [CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
on the hash-locked Linux x86-64 CPython 3.11 Pillow 13.0.0 installation.
The advisory concerns native ImageMath integer division and modulo. The
[maintainer](https://github.com/python-pillow/Pillow/issues/10276#issuecomment-7944031911)
confirmed the correction for 13.1.0. No fixed stable PyPI wheel was available
at review. The development wheel lacked PyPI scan coverage. Whether the
application reaches these operations is immaterial to this decision.

The [upstream change](https://github.com/python-pillow/Pillow/commit/f1d7ae17507a9131ee5f7599dd045a6ef4d40e08)
changes only the affected C file and its tests. The vendored zero-context
[diff](../../security/pillow.patch) applies those same changes to 13.0.0.
The [license](../../security/PILLOW-LICENSE) accompanies it. The upstream
version stays visible in inventory, pip-audit and CycloneDX. Anyone using
only the original wheel still has the affected binary.

## Controls

1. Keep the locked wheel install and all hashes. In a separate build stage
   use Python 3.11 trixie pinned by Docker manifest digest, the verified
   [PyPI source](https://pypi.org/project/pillow/13.0.0/#files) and its
   matching headers. Check SHA-256 for archive, patch, patched source, tests
   and compiled output. See [pins](../../security/pillow_backport.py).
2. Replace only the exact known stock extension and update its installed
   RECORD digest and size. Check the resolved import, RECORD and actual
   binary digest again after copying the application. Production rebuilds
   independently. Preview and pilot reuse the same recipe. No compiler
   ships in the final image.
3. CI runs all 26 patched upstream tests and installs the verified module
   before each release test suite. Runtime and test checks execute in the
   image and test interpreter respectively. A receipt alone cannot satisfy
   either check. Retain both receipts, raw reports and SBOM together.
4. Require complete strict scans with exactly that one finding on Pillow,
   its GHSA alias, no released fix and the expected scanner exit code.
   Require matching runtime CycloneDX components and affected reference.
   Any other finding, omission, unexpected result or failed proof blocks
   release. The ordinary clean scan remains mandatory for tools and deploy.
   The required check, version assignment, backup and deployment rules stay
   in force.

The native cloud build and pinned builder independently produced SHA-256
`4bf90bef91efc0379bc57f6b2690a058a414a9b97124aba610330f6d0f582b36`.
The gate rejected the unmodified wheel against the same runtime report.
The resulting local runtime and test inventories shared all 72 runtime
versions. Local checks complement the required CI build on the exact PR.
The Python SBOM does not describe the OS or attest the live filesystem.

## Retirement

This review expires at 00:00 UTC on 9 January 2027, one week after the
scheduled release. A listed fix or changed advisory blocks eligibility
earlier. Expiration blocks releases, not application startup. On publication,
verify the fixed stable wheel, update the direct requirement and regenerate
both locks per [dependency maintenance](../DEPENDENCIES.md). In the same PR
remove the temporary builder, installer, deployment inputs, policy branch
and special tests. Restore direct strict audit exit handling and verify
clean scans, SBOM, parity and complete release checks. If proof fails,
hold the release. Never ship the stock vulnerable wheel as a fallback.
