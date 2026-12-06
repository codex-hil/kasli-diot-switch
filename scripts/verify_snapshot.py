#!/usr/bin/env python3
"""Check frozen synthesis sources against their recorded SHA-256 manifest."""
import hashlib
import json
import sys
from pathlib import Path

results = []
for directory in map(Path, sys.argv[1:]):
    manifest = json.loads((directory / 'source_manifest.json').read_text())
    errors = []
    for name, expected in manifest['files'].items():
        source = directory / 'source_snapshot' / name
        if not source.is_file():
            errors.append('Missing: ' + name)
        elif hashlib.sha256(source.read_bytes()).hexdigest() != expected:
            errors.append('Hash mismatch: ' + name)
    digest = hashlib.sha256(json.dumps(manifest['files'], sort_keys=True).encode()).hexdigest()
    if digest != manifest['source_digest']:
        errors.append('Manifest digest mismatch')
    results.append({'configuration': directory.name, 'source_digest': digest,
                    'files_checked': len(manifest['files']), 'errors': errors,
                    'snapshot_integrity_pass': not errors})
print(json.dumps(results, indent=2))
raise SystemExit(0 if results and all(not r['errors'] for r in results) else 1)
