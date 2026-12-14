"""Offline checks for Rojo project mappings; never executes source files."""
import argparse, json, sys
from pathlib import Path

def check(project):
    project=Path(project).resolve(); root=project.parent; findings=[]; mapped={}
    def report(code, node, message): findings.append(dict(code=code,node=node,message=message))
    def visit(tree,node):
        if not isinstance(tree,dict):
            report('invalid-node',node,'Expected an object'); return
        if '$path' in tree:
            raw=tree['$path']
            if not isinstance(raw,str) or not raw.strip(): report('invalid-path',node,'Expected a nonempty path')
            else:
                target=(root/raw).resolve()
                if not target.is_relative_to(root): report('outside-root',node,'Mapping leaves project directory; review portability')
                elif not target.exists(): report('missing-path',node,raw)
                else:
                    if target in mapped: report('duplicate-path',node,'Also mapped at '+mapped[target])
                    mapped[target]=node
        for key,value in tree.items():
            if not key.startswith('$'): visit(value,node+'/'+key)
    try:
        data=json.loads(project.read_text(encoding='utf-8'))
        if not isinstance(data,dict) or 'tree' not in data: report('invalid-project','/','Missing project tree')
        else: visit(data['tree'],'tree')
    except (OSError,ValueError,RecursionError) as e: report('read-error','/',str(e))
    return findings

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('project',nargs='?',default='default.project.json'); p.add_argument('--json',action='store_true'); a=p.parse_args(); findings=check(a.project)
    if a.json: print(json.dumps(findings,indent=2))
    else:
        for f in findings: print(f"{f['code']}: {f['node']}: {f['message']}")
        print(f'{len(findings)} finding(s)')
    return int(bool(findings))
if __name__=='__main__': sys.exit(main())
