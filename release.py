"""Publish the clean main checkout to Buzz Pages. Requires requests, blake3 and PAGES_PROJECT."""
import argparse, uuid
import base64, json, mimetypes, os, subprocess
from pathlib import Path
import blake3
import requests


def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()


def check(response):
    response.raise_for_status()
    result = response.json()
    if not result['success']:
        raise RuntimeError(result['errors'])
    return result.get('result')


if git('branch', '--show-current') != 'main' or git('status', '--porcelain'):
    raise SystemExit('Publish from a clean main checkout')
parser = argparse.ArgumentParser()
parser.add_argument('--shutdown', action='store_true')
closed = parser.parse_args().shutdown
release_id = uuid.uuid4().hex
project = os.environ['PAGES_PROJECT']
build = git('rev-parse', 'HEAD')
html = Path('index.html').read_text()
headers = Path('_headers').read_text()
if 'data-build="dev"' not in html:
    raise SystemExit('Missing build marker')
html = html.replace('data-build="dev"', f'data-build="{release_id}" data-closed="{int(closed)}"')
files = {'version.json': json.dumps({'build': build, 'release': release_id, 'closed': closed}).encode()}
for name in git('ls-files').splitlines():
    path = Path(name)
    if path.suffix not in ('.mp3', '.webp', '.gif', '.css', '.js'):
        continue
    raw = path.read_bytes()
    public = f'{path.stem}.{blake3.blake3(raw).hexdigest()[:16]}{path.suffix}'
    html = html.replace(name, public)
    headers = headers.replace(name, public)
    files[public] = raw
files['index.html'] = html.encode()
assets, manifest = [], {}
for name, raw in files.items():
    data = base64.b64encode(raw).decode()
    key = blake3.blake3((data + Path(name).suffix[1:]).encode()).hexdigest()[:32]
    manifest['/' + name] = key
    assets.append(dict(key=key, value=data, base64=True,
                       metadata=dict(contentType=mimetypes.guess_type(name)[0])))
jwt = check(requests.get(project + '/upload-token', timeout=20))['jwt']
check(requests.post('https://api.cloudflare.com/client/v4/pages/assets/upload',
                    headers={'Authorization': 'Bearer ' + jwt}, json=assets, timeout=90))
release = check(requests.post(project + '/deployments', timeout=90, files={
    'manifest': (None, json.dumps(manifest)), 'branch': (None, 'main'),
    'commit_hash': (None, build), '_headers': ('_headers', headers.encode())}))
print(release['url'], build)
