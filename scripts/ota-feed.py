#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Print a ParanoidHub feed for a signed Asteroids OTA. Does not upload files."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile


def properties(data):
    return dict(line.split('=', 1) for line in data.decode().splitlines()
                if '=' in line and not line.startswith('#'))


def entry(ota, url, target, previous):
    parsed = urlsplit(url)
    if (parsed.scheme != 'https' or not parsed.hostname or parsed.username is not None
            or parsed.fragment or any(c.isspace() for c in url)
            or unquote(parsed.path).removesuffix('/download').split('/')[-1] != ota.name):
        raise ValueError('Provide the HTTPS download URL of this exact OTA')
    with ZipFile(ota) as archive:
        meta = properties(archive.read('META-INF/com/android/metadata'))
        archive.getinfo('payload.bin')
        if (meta['ota-type'] != 'AB' or meta['pre-device'] != 'Asteroids'
                or 'pre-build' in meta or 'pre-build-incremental' in meta
                or meta.get('ota-wipe') == 'yes' or meta.get('ota-downgrade') == 'yes'):
            raise ValueError('Expected a full, non-wiping Asteroids A/B update')
    with ZipFile(target) as archive:
        props = properties(archive.read('SYSTEM/build.prop'))
    for key, value in [('ro.aospa.device', 'asteroids'), ('ro.build.type', 'user'),
                       ('ro.build.tags', 'release-keys'),
                       ('ro.build.date.utc', meta['post-timestamp']),
                       ('ro.build.version.incremental', meta['post-build-incremental']),
                       ('ro.build.version.security_patch', meta['post-security-patch-level'])]:
        if props[key] != value:
            raise ValueError(f'Unexpected {key} or mismatched target files')
    if int(meta['post-timestamp']) <= previous:
        raise ValueError('Update is not newer than the specified build')
    sha = hashlib.sha256()
    with ota.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            sha.update(chunk)
    return dict(datetime=meta['post-timestamp'], filename=ota.name, url=url,
                recovery_sha256=sha.hexdigest(), size=str(ota.stat().st_size),
                build_type=props['ro.aospa.build.variant'],
                version=props['ro.aospa.version.major'].capitalize(),
                version_code=props.get('ro.aospa.version.minor') or meta['post-build-incremental'],
                android_spl=meta['post-security-patch-level'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ota', type=Path)
    parser.add_argument('url', help='HTTPS URL including the ZIP filename')
    parser.add_argument('--target-files', type=Path, help='Matching signed target files')
    parser.add_argument('--newer-than', type=int, default=0, help='Previous build timestamp in seconds')
    parser.add_argument('--out-dir', type=Path, default=Path('out'))
    parser.add_argument('--certificate', type=Path, required=True, help='Trusted OTA certificate (.x509.pem)')
    args = parser.parse_args()
    target = args.target_files or args.ota.with_name(args.ota.stem + '-signed-target_files.zip')
    verifier = args.out_dir / 'host/linux-x86/bin/check_ota_package_signature'
    subprocess.run([verifier, args.certificate, args.ota], check=True, stdout=sys.stderr)
    update = entry(args.ota, args.url, target, args.newer_than)
    print(json.dumps({'updates': [update]}, indent=2))


if __name__ == '__main__':
    main()
