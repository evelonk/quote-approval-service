"""Compare image evidence for a Git revision. Run from the repository root."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


def names(packages):
    return {re.sub(r'[-_.]+', '-', name.lower()) for name in packages}


def load(path):
    return json.loads(path.read_text())


def pypi_names(directory):
    components = load(directory / 'image.cdx.json')['components']
    return names(c['name'] for c in components if c.get('purl', '').startswith('pkg:pypi/'))


def image_id(directory):
    return (directory / 'image-id.txt').read_text().split()[0]


def digest(path):
    return 'sha256:' + hashlib.sha256(path.read_bytes()).hexdigest()


def compare_sources(runtime, commit):
    different = []
    for path, expected in runtime['source_sha256'].items():
        source = subprocess.check_output(['git', 'show', f'{commit}:{path}'])
        if hashlib.sha256(source).hexdigest() != expected:
            different.append(path)
    return different


if len(sys.argv) != 2:
    sys.exit('Usage: python3 compare_release.py RELEASE_COMMIT')
evidence = Path('docs/evidence')
s11 = evidence / 's11/release'
s12 = evidence / 's12/retest'
ci = evidence / 's13/ci/components'
stand_s11 = evidence / 's13/stand/s11'
stand_s12 = evidence / 's13/stand/s12'

previous = load(s12 / 'runtime.json')
baseline = load(evidence / 's11/baseline/runtime-package-check.json')
release = load(s11 / 'runtime-package-check.json')
removed = names(baseline['python_packages']) - names(release['python_packages'])
ci_runtime = load(ci / 'runtime-package-check.json')
commit = (ci / 'checked-commit.txt').read_text().strip()
if not re.fullmatch(r'[0-9a-f]{40}', commit) or sys.argv[1] != commit:
    sys.exit('CI component reports belong to another revision')
print('Git candidate:', commit)
print('Historical S12 source files:', len(previous['source_sha256']), 'different:', compare_sources(previous, commit))
print('Historical S11 removed packages:', sorted(removed))
print('Historical S11 image ID:', image_id(s11))
print('Historical S12 image ID:', previous['image'])
print('CI image ID:', image_id(ci))
print('Historical S11 image == S12 image:', image_id(s11) == previous['image'])
print('CI image == historical S12 image:', image_id(ci) == previous['image'])
print('Historical S11 SBOM == S12 runtime == CI SBOM == CI runtime (names):',
      pypi_names(s11) == names(previous['packages']) == pypi_names(ci) == names(ci_runtime['python_packages']))

runtime = load(stand_s12 / 'runtime.json')
package_check = load(stand_s11 / 'runtime-package-check.json')
observed = names(runtime['packages'])
sbom = pypi_names(stand_s11)
scanned_commit = (stand_s11 / 'checked-commit.txt').read_text().strip()
source_differences = compare_sources(runtime, commit)
image_matches = image_id(stand_s11) == runtime['image']
oci = evidence / 's13/stand/oci'
index = load(oci / 'image-index.json')
manifest = load(oci / 'arm64-manifest.json')
trivy_id = load(stand_s11 / 'image-scan.json')['Metadata']['ImageID']
arm64 = [m['digest'] for m in index['manifests'] if m.get('platform') == {'architecture': 'arm64', 'os': 'linux'}]
index_matches = digest(oci / 'image-index.json') == runtime['image']
manifest_matches = arm64 == [digest(oci / 'arm64-manifest.json')]
config_matches = manifest['config']['digest'] == digest(oci / 'arm64-config.json') == trivy_id
packages_match = sbom == names(package_check['python_packages']) == observed
commit_matches = scanned_commit == commit == runtime['commit']
remaining = sorted(removed & observed)
scenario = (stand_s12 / 'scenario.txt').read_text().splitlines()[-1]
print('Candidate source SHA matches S11 and S12:', commit_matches)
print('Candidate S12 source files:', len(runtime['source_sha256']), 'different:', source_differences)
print('Candidate S11 image ID:', image_id(stand_s11))
print('Candidate S12 image ID:', runtime['image'])
print('Candidate S11 image == S12 image:', image_matches)
print('S12 image ID matches saved OCI index:', index_matches)
print('OCI index points to saved ARM64 manifest:', manifest_matches)
print('OCI manifest, saved config and Trivy config ID match:', config_matches)
print('Candidate SBOM / runtime Python packages:', len(sbom), '/', len(observed))
print('Candidate SBOM == S11 runtime == S12 runtime (names):', packages_match)
print('Removed packages present in candidate S12 runtime:', remaining)
print('Candidate test files:', package_check['test_files'])
print('Candidate S12 smoke:', scenario)

checks = {
    'Git revision': commit_matches,
    'source files': bool(runtime['source_sha256']) and not source_differences,
    'image identity': image_matches and index_matches and manifest_matches and config_matches,
    'Python package boundary': bool(observed) and packages_match and not remaining and not package_check['test_only_packages'],
    'test files': not package_check['test_files'],
    'HTTP scenarios': scenario == 'Both HTTP scenarios passed; duplicate decisions and foreign access rejected.',
}
failed = [label for label, passed in checks.items() if not passed]
if failed:
    sys.exit('Candidate checks failed: ' + ', '.join(failed))
