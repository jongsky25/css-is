"""The only eligible advisory needs matching evidence in the current interpreter."""
from datetime import datetime, timezone
import json
from pathlib import Path

import pytest

from scripts import check_dependency_audit as gate
from security import pillow_backport as pillow


@pytest.fixture
def audit(tmp_path, monkeypatch):
    class ReviewDate:
        @staticmethod
        def now(tz):
            return datetime(2026, 12, 22, tzinfo=tz)

    monkeypatch.setattr(gate, 'datetime', ReviewDate)
    inventory = tmp_path / 'installed.txt'
    inventory.write_text('Pillow==13.0.0\nexample==1\n')
    report = tmp_path / 'scan.json'
    finding = {'id': pillow.CVE, 'aliases': ['GHSA-rr9w-vmjp-9cg9'], 'fix_versions': []}
    report.write_text(json.dumps({'dependencies': [
        {'name': 'pillow', 'version': '13.0.0', 'vulns': [finding]},
        {'name': 'example', 'version': '1', 'vulns': []}]}))
    sbom = tmp_path / 'sbom.json'
    sbom.write_text(json.dumps({'bomFormat': 'CycloneDX', 'components': [
        {'name': 'pillow', 'version': '13.0.0', 'bom-ref': 'p'},
        {'name': 'example', 'version': '1', 'bom-ref': 'e'}],
        'vulnerabilities': [{'id': pillow.CVE, 'affects': [{'ref': 'p'}]}]}))
    return inventory, report, sbom


def test_proof_uses_loaded_module_and_preserves_raw_report(audit):
    inventory, report, sbom = audit
    before = report.read_bytes()
    with pytest.raises(ValueError, match='Unresolved'):
        gate.check_report(inventory, report)
    runtime = gate.check_backport(inventory, report, 1, 'runtime', sbom, 1)
    test = gate.check_backport(inventory, report, 1, 'test')
    assert runtime['loaded_module_sha256'] == test['loaded_module_sha256'] == pillow.BINARY
    assert runtime['fixed'] == pillow.CVE
    assert report.read_bytes() == before


@pytest.mark.parametrize('fault', ['second', 'other', 'renamed', 'missing', 'fixed', 'alias',
                                    'skipped', 'wrong-version', 'scope', 'exit', 'expired'])
def test_changed_findings_and_missing_coverage_fail(audit, fault, monkeypatch):
    inventory, report, _ = audit
    data = json.loads(report.read_text())
    target, other = data['dependencies']
    finding = target['vulns'][0]
    if fault == 'second':
        target['vulns'].append({'id': 'other'})
    if fault == 'other':
        other['vulns'].append(finding)
    if fault == 'renamed':
        finding['id'] = 'other'
    if fault == 'missing':
        target['vulns'].clear()
    if fault == 'fixed':
        finding['fix_versions'] = ['13.1.0']
    if fault == 'alias':
        finding['aliases'] = []
    if fault == 'skipped':
        other['skip_reason'] = 'no metadata'
    if fault == 'wrong-version':
        target['version'] = '13.0.1'
    if fault == 'expired':
        monkeypatch.setattr(gate.datetime, 'now', lambda tz: datetime(2027, 1, 9, tzinfo=timezone.utc))
    report.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        gate.check_backport(inventory, report, 2 if fault == 'exit' else 1,
                            'tools' if fault == 'scope' else 'test')


@pytest.mark.parametrize('fault', ['package', 'coverage', 'status', 'finding', 'missing'])
def test_runtime_requires_matching_sbom(audit, fault):
    inventory, report, sbom = audit
    data = json.loads(sbom.read_text())
    if fault == 'package':
        data['vulnerabilities'][0]['affects'][0]['ref'] = 'e'
    if fault == 'coverage':
        data['components'].pop()
    if fault == 'finding':
        data['vulnerabilities'].clear()
    sbom.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        gate.check_backport(inventory, report, 1, 'runtime',
                            None if fault == 'missing' else sbom, 0 if fault == 'status' else 1)


def test_unverified_or_changed_binary_cannot_qualify(audit, monkeypatch, tmp_path):
    module, record = pillow.installed_paths()
    damaged = tmp_path / module.name
    damaged.write_bytes(module.read_bytes() + b'x')
    monkeypatch.setattr(pillow, 'installed_paths', lambda: (damaged, record))
    with pytest.raises(ValueError, match='SHA256'):
        gate.check_backport(*audit[:2], 1, 'test')
    with pytest.raises(ValueError, match='SHA256'):
        pillow.install(module)
    damaged.write_bytes(module.read_bytes())
    damaged_record = tmp_path / 'RECORD'
    damaged_record.write_text('unrelated,,\n')
    monkeypatch.setattr(pillow, 'installed_paths', lambda: (damaged, damaged_record))
    with pytest.raises(ValueError, match='RECORD'):
        pillow.verify()
    monkeypatch.setattr(pillow, 'installed_paths', lambda: (damaged, record))
    with pytest.raises(ValueError, match='import path'):
        pillow.verify()


def test_production_stages_all_backport_inputs():
    import deploy_hf
    root = Path(deploy_hf.__file__).parent
    for name in ('pillow.patch', 'build_pillow.py', 'pillow_backport.py', 'PILLOW-LICENSE'):
        assert 'security/' + name in deploy_hf.ALLOW
        assert (root / 'security' / name).is_file()
    pillow.require_hash(root / 'security/pillow.patch', pillow.PATCH)
