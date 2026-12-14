"""Static, offline preflight checks for Rojo project JSON files."""
import argparse
import ipaddress
import subprocess
import tempfile
import shutil
import json
import sys
from pathlib import Path, PureWindowsPath

__version__ = '1.1.0'

def check(project):
    findings = []
    mapped = {}
    def report(code, node, message, severity='error'):
        findings.append(dict(code=code, node=node, message=message, severity=severity))
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                report('duplicate-key', '/', f'Duplicate JSON key: {key}')
            result[key] = value
        return result
    def visit(tree, node, root, depth=0):
        if depth > 100:
            report('depth-limit', node, 'Tree exceeds supported depth'); return
        if not isinstance(tree, dict):
            report('invalid-node', node, 'Expected an object'); return
        for key, typ in {'$className':str, '$properties':dict, '$attributes':dict, '$ignoreUnknownInstances':bool}.items():
            if key in tree and (not isinstance(tree[key], typ) or (typ is str and not tree[key].strip())):
                report('invalid-field', node, f'{key} must be a valid {typ.__name__}')
        for key in tree:
            if key.startswith('$') and key not in {'$className','$properties','$attributes','$ignoreUnknownInstances','$path','$id'}:
                report('unknown-metadata', node, key, 'warning')
        if '$id' in tree and not isinstance(tree['$id'], str):
            report('invalid-field', node, '$id must be a string')
        if '$path' in tree:
            raw = tree['$path']; optional = False
            if isinstance(raw, dict):
                optional = 'optional' in raw
                if set(raw) in ({'optional'}, {'required'}):
                    raw = next(iter(raw.values()))
                else:
                    raw = None
            if not isinstance(raw, str) or not raw.strip() or '\x00' in raw:
                report('invalid-path', node, 'Expected a nonempty string or a required/optional path object')
            else:
                if '\\' in raw or PureWindowsPath(raw).drive or Path(raw).is_absolute():
                    report('nonportable-path', node, raw, 'warning')
                try:
                    target = (root / raw).resolve()
                    if not target.is_relative_to(root):
                        report('outside-root', node, raw, 'warning')
                    if not target.exists() and not optional:
                        report('missing-path', node, raw)
                    if target.exists():
                        if target in mapped:
                            report('duplicate-path', node, 'Also mapped at ' + mapped[target], 'warning')
                        mapped[target] = node
                except (OSError, RuntimeError, ValueError) as exc:
                    report('path-error', node, str(exc))
        for key, value in tree.items():
            if not key.startswith('$'):
                visit(value, node+'/'+key.replace('~','~0').replace('/','~1'), root, depth+1)
    try:
        project = Path(project).resolve()
        data = json.loads(project.read_text(encoding='utf-8-sig'), object_pairs_hook=pairs, parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Invalid JSON constant: '+x)))
        if not isinstance(data, dict) or 'tree' not in data:
            report('invalid-project', '/', 'Missing project tree')
        else:
            if 'name' in data and (not isinstance(data['name'], str) or not data['name'].strip()):
                report('invalid-name', '/', 'name must be a nonempty string')
            known = {'name','tree','$schema','servePort','servePlaceIds','blockedPlaceIds','placeId','gameId','serveAddress','serveAllowedHosts','emitLegacyScripts','globIgnorePaths','syncbackRules','syncRules'}
            validators = {'$schema': lambda v: isinstance(v,str), 'servePort': lambda v: type(v) is int and 0 <= v <= 65535, 'emitLegacyScripts': lambda v: type(v) is bool}
            for key in ('placeId','gameId'):
                validators[key] = lambda v: type(v) is int and 0 <= v < 2**64
            for key in ('servePlaceIds','blockedPlaceIds'):
                validators[key] = lambda v: isinstance(v,list) and all(type(x) is int and 0 <= x < 2**64 for x in v)
            for key in ('globIgnorePaths','serveAllowedHosts'):
                validators[key] = lambda v: isinstance(v,list) and all(isinstance(x,str) for x in v)
            validators['syncRules'] = lambda v: isinstance(v,list) and all(isinstance(x,dict) for x in v)
            validators['syncbackRules'] = lambda v: isinstance(v,dict)
            for key,value in data.items():
                if key not in known:
                    report('unknown-project-field','/',key,'warning')
                elif key in validators and value is not None and not validators[key](value):
                    report('invalid-field','/',f'Invalid {key}')
            if data.get('serveAddress') is not None:
                try:
                    if not isinstance(data['serveAddress'],str): raise ValueError()
                    ipaddress.ip_address(data['serveAddress'])
                except ValueError: report('invalid-field','/','Invalid serveAddress')
            visit(data['tree'], '/tree', project.parent)
    except (OSError, ValueError, RecursionError, RuntimeError) as exc:
        report('read-error', '/', str(exc))
    return findings

def engine_check(project, executable='rojo'):
    """Explicit opt-in build into a temporary directory; never runs Luau."""
    def finding(code, message):
        return [dict(code=code,node='/',message=message,severity='error')]
    exe = shutil.which(executable)
    if not exe:
        return finding('engine-unavailable', 'Rojo executable not found')
    try:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'check.rbxlx'
            result = subprocess.run([exe,'build',str(Path(project).resolve()),'-o',str(output)],capture_output=True,text=True,errors='replace',timeout=60)
            if result.returncode or not output.is_file():
                return finding('engine-build-failed',(result.stderr or result.stdout or 'No build output')[-4000:])
    except (OSError,subprocess.TimeoutExpired) as exc:
        return finding('engine-error',str(exc))
    return []

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('projects', nargs='*', default=['default.project.json'])
    p.add_argument('--json', action='store_true', help='Emit machine-readable reports')
    p.add_argument('--strict', action='store_true', help='Fail on warnings too')
    p.add_argument('--version', action='version', version=__version__)
    p.add_argument('--build', action='store_true', help='Also run installed Rojo (place projects only)')
    a = p.parse_args(argv)
    reports = [{'project': name, 'findings': check(name)} for name in a.projects]
    if a.build:
        for r in reports:
            if not any(f['severity']=='error' for f in r['findings']):
                r['findings'].extend(engine_check(r['project']))
    if a.json:
        print(json.dumps(reports, indent=2))
    else:
        for r in reports:
            print(r['project'])
            for f in r['findings']:
                print(f"  {f['severity']}: {f['code']}: {f['node']}: {f['message']}")
            print(f"  {len(r['findings'])} finding(s)")
    return int(any(f['severity']=='error' or a.strict for r in reports for f in r['findings']))

if __name__ == '__main__':
    sys.exit(main())
