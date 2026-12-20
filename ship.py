import os, re, subprocess, sys, pathlib

ROOT = pathlib.Path.cwd()
SKIP = ('.venv', 'venv', 'build_pkg', '.aws-sam', 'node_modules', '__pycache__', '.git', 'docs')
TEXT = ('.py', '.js', '.html', '.json', '.yaml', '.yml', '.bat', '.txt', '.md', '.example', '.gitignore')

def run(cmd, capture=False, check=False):
    print(f"  $ {' '.join(cmd) if isinstance(cmd, list) else cmd}")
    r = subprocess.run(cmd, shell=isinstance(cmd, str), text=True,
                       capture_output=capture)
    if capture and r.stdout:
        print(r.stdout.strip())
    if r.returncode and check:
        sys.exit(f"STOPPED: {cmd}")
    return r

print("=== 1/8 .gitignore ===")
ROOT = pathlib.Path('.')
(ROOT / '.gitignore').write_text("\n".join([
    ".env", ".env.local", ".env.*.local", ".venv/", "venv/", "__pycache__/",
    "*.pyc", ".aws-sam/", "build_pkg/", "*.zip", "sam.msi",
    "samconfig.local.toml", "*.log", ".pytest_cache/", "node_modules/", ".DS_Store",
]) + "\n")
print((ROOT / '.gitignore').read_text())

print("=== 2/8 untracking venv and build junk ===")
for p in ('.venv', 'build_pkg', '.aws-sam'):
    run(f'git rm -r --cached {p} >nul 2>&1')

print("=== 3/8 staging ===")
run("git add -A")

print("=== 4/8 secret sweep ===")
pat = re.compile(r'sk-|aiza|ghp_|xoxb-|akia|-----begin|api_key|apikey|token|secret', re.I)
tracked = subprocess.run(['git', 'ls-files'], capture_output=True, text=True).stdout.split()
hits = []
for f in tracked:
    if f.startswith(SKIP) or not f.endswith(TEXT):
        continue
    try:
        for i, line in enumerate(pathlib.Path(f).read_text(errors='ignore').splitlines(), 1):
            if pat.search(line):
                hits.append(f"{f}:{i}: {line.strip()[:120]}")
    except OSError:
        pass
if hits:
    print("\n".join(hits))
    print(f"\n{len(hits)} candidate lines. Read them: anything with a literal value in")
    print("sources.py / web/app.js / template.yaml must move to an env var or SSM.")
    if input("Continue anyway? [y/N] ").lower() != 'y': sys.exit("fix secrets, rerun")
else:
    print("clean")

print("=== 5/8 README + LICENSE ===")
if not pathlib.Path('README.md').exists():
    pathlib.Path('README.md').write_text