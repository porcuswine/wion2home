#!/usr/bin/env python3
"""Review tracked source for accidental kits/credentials and parse Python sources; no network."""
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess

root=Path(__file__).resolve().parents[1]
files=subprocess.check_output(['git','ls-files','-z'],cwd=root).decode().split('\0')
errors=[]
for name in filter(None,files):
    p=root/name
    if p.suffix in ('.bin','.elf','.pcap','.log') or p.name in ('secrets.yaml','profile-private.json','wion_mac.h','bridge_secrets.h'):
        errors.append(name+': private/build artifact must not be tracked')
        continue
    text=p.read_text()
    if p.suffix=='.py':
        try:ast.parse(text,filename=name)
        except SyntaxError as e:errors.append(str(e))
    for label,pattern in [('private credential URL',r'https?://[^\s/]+:[^\s/]+@'),('private key',r'-----BEGIN(?: [A-Z]+)? PRIVATE KEY-----'),('home LAN address',r'192\.168\.(?:[0-3]|[5-9]|[1-9][0-9]+)\.[0-9]+')]:
        if re.search(pattern,text):errors.append(name+': '+label)
receipt=json.loads((root/'docs/build-verification.json').read_text())
for name,expected in receipt['source_sha256'].items():
    if hashlib.sha256((root/name).read_bytes()).hexdigest()!=expected:
        errors.append(name+': build-source hash changed; refresh build verification')
for model in receipt['models']:
    if not all(8192 < image['bytes'] <= model['size_limit'] for image in model['images'].values()):
        errors.append(model['model']+': invalid build size receipt')
if errors:raise SystemExit('\n'.join(errors))
print('PASS: tracked source syntax and private-artifact checks; review the staged diff too.')
