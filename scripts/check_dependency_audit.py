"""Reject missing/incomplete audit evidence and mismatched runtime/test packages."""
import argparse
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re


def normalize(name):
    return re.sub(r'[-_.]+', '-', name).lower()


def packages(path):
    result = {}
    for line in Path(path).read_text().splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        match = re.fullmatch(r'([A-Za-z0-9_.-]+)==([^\s]+)', line)
        if not match:
            raise ValueError(f'Non-versioned installed package in {path}')
        name = normalize(match[1])
        if name in result:
            raise ValueError(f'Duplicate installed package {name}')
        result[name] = match[2]
    if not result:
        raise ValueError('Installed dependency inventory is empty')
    return result


def check_report(inventory, report):
    return _check_coverage(inventory, report, require_backport=False)


def _check_coverage(inventory, report, *, require_backport):
    identified = False
    expected = packages(inventory)
    data = json.loads(Path(report).read_text())
    scanned = {}
    for dep in data.get('dependencies', []):
        if 'skip_reason' in dep or not isinstance(dep.get('vulns'), list):
            raise ValueError('Audit skipped a dependency or omitted vulnerability results')
        name = normalize(dep['name'])
        if name in scanned:
            raise ValueError(f'Duplicate audit result for {name}')
        if require_backport and name == 'pillow':
            from security.pillow_backport import CVE
            vulns = dep['vulns']
            if (dep['version'] != '13.0.0' or len(vulns) != 1 or vulns[0]['id'] != CVE
                    or vulns[0]['aliases'] != ['GHSA-rr9w-vmjp-9cg9']
                    or vulns[0]['fix_versions'] != []):
                raise ValueError('Pillow advisory changed, review or retire the backport')
            identified = True
        elif dep['vulns']:
            raise ValueError(f'Unresolved advisories in {name}')
        scanned[name] = dep['version']
    if require_backport and not identified:
        raise ValueError('Missing Pillow finding')
    if scanned != expected:
        raise ValueError('Audit coverage differs from the installed inventory')
    return len(scanned)


def check_backport(inventory, report, status, scope, sbom=None, sbom_status=None):
    """Adjudicate one known finding against the installed bits in this interpreter."""
    from security import pillow_backport as pillow

    if datetime.now(timezone.utc).date() >= date(2027, 1, 9):
        raise ValueError('Expired Pillow remediation policy')
    if scope not in ('runtime', 'test') or status != 1:
        raise ValueError('Unexpected scope or pip-audit status for backport')
    expected = packages(inventory)
    _check_coverage(inventory, report, require_backport=True)
    if scope == 'runtime':
        if sbom_status != 1 or not sbom:
            raise ValueError('Missing runtime SBOM or unexpected scan status')
        data = json.loads(Path(sbom).read_text())
        components = data['components']
        indexed = {normalize(c['name']): c['version'] for c in components}
        refs = [c['bom-ref'] for c in components]
        if (data['bomFormat'] != 'CycloneDX' or indexed != expected or
                len(components) != len(expected) or len(set(refs)) != len(refs)):
            raise ValueError('SBOM coverage differs from the installed inventory')
        ref = next(c['bom-ref'] for c in components if normalize(c['name']) == 'pillow')
        findings = data['vulnerabilities']
        if (len(findings) != 1 or findings[0]['id'] != pillow.CVE
                or findings[0]['affects'] != [{'ref': ref}]):
            raise ValueError('SBOM findings differ from the audit')
    # Never accept a supplied receipt as proof. Recheck the actual import in
    # the image or test venv, even on a deploy reusing PR suite evidence.
    receipt = pillow.verify()
    receipt.update(scope=scope, installed_packages=len(expected),
                   report_sha256=sha256(Path(report).read_bytes()).hexdigest(),
                   inventory_sha256=sha256(Path(inventory).read_bytes()).hexdigest())
    if sbom:
        receipt['sbom_sha256'] = sha256(Path(sbom).read_bytes()).hexdigest()
    return receipt


def check_shared(runtime, tests):
    production = packages(runtime)
    tested = packages(tests)
    mismatches = [name for name, version in production.items() if tested.get(name) != version]
    if mismatches:
        raise ValueError('Runtime/test dependency mismatch: ' + ', '.join(sorted(mismatches)))
    return len(production)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    report = sub.add_parser('report')
    report.add_argument('inventory')
    report.add_argument('audit')
    patched = sub.add_parser('backport')
    patched.add_argument('scope', choices=['runtime', 'test'])
    patched.add_argument('inventory')
    patched.add_argument('audit')
    patched.add_argument('status', type=int)
    patched.add_argument('--sbom')
    patched.add_argument('--sbom-status', type=int)
    shared = sub.add_parser('shared')
    shared.add_argument('runtime')
    shared.add_argument('tests')
    args = parser.parse_args()
    if args.command == 'report':
        count = check_report(args.inventory, args.audit)
        print(f'Audit gate OK: {count} installed packages, complete coverage, no known advisories')
    elif args.command == 'backport':
        print(json.dumps(check_backport(args.inventory, args.audit, args.status, args.scope,
                                        args.sbom, args.sbom_status), indent=2))
    else:
        count = check_shared(args.runtime, args.tests)
        print(f'Dependency parity OK: {count} runtime packages match the test environment')
