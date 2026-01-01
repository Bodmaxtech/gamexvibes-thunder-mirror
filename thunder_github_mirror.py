#!/usr/bin/env python3
"""Thunder GitHub Mirror v3.1 - Secure"""
import os, sys, subprocess, datetime, tarfile, shutil
from pathlib import Path

USERNAME = "Bodmaxtech"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
REPO_NAME = "gamexvibes-thunder-mirror"
WORKSPACE = Path("/workspace")
BACKUP_DIR = WORKSPACE / "github_mirror"
TIMESTAMP = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
GITHUB_REPO = f"https://{USERNAME}:{TOKEN}@github.com/{USERNAME}/{REPO_NAME}.git"

CRITICAL_FILES = [
    "game_factory_v6.py", "game_factory_v3.py", "game_factory_real.py",
    "game_factory_production.py", "setup_factory.sh", "monitor_factory.sh",
    "monitor_ngrok.sh", "thunder_backup.sh", "quick_backup.sh",
    "thunder_backup_advanced.py", "thunder_github_mirror.py",
]

ASSET_DIRS = {"audio": "*.wav", "images": "*.png", "models_3d": "*.glb", "code": "*.*", "games": "*.*"}

def run(cmd):
    display = cmd.replace(TOKEN, "***") if TOKEN else cmd
    print(f"$ {display}")
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.stdout.strip(): print(r.stdout.strip())
    return r.returncode == 0

def setup_repo():
    print("\n[*] Setting up GitHub repo...")
    if not TOKEN:
        print("[!] No GITHUB_TOKEN set, skipping repo check")
        return
    try:
        import requests
        h = {"Authorization": f"token {TOKEN}"}
        r = requests.get(f"https://api.github.com/repos/{USERNAME}/{REPO_NAME}", headers=h, timeout=10)
        if r.status_code == 200:
            print("[+] Repo exists")
            return
        requests.post("https://api.github.com/user/repos", headers=h,
                     json={"name": REPO_NAME, "private": False, "auto_init": True}, timeout=10)
        print("[+] Repo created")
    except: pass

def setup_git():
    print("\n[*] Setting up git...")
    if not TOKEN:
        print("[!] GITHUB_TOKEN not set! Run: export GITHUB_TOKEN=your_token")
        sys.exit(1)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    os.chdir(str(BACKUP_DIR))
    if not (BACKUP_DIR / ".git").exists():
        run(f"git clone {GITHUB_REPO} . 2>/dev/null") or run("git init")
        run(f"git remote add origin {GITHUB_REPO} 2>/dev/null || git remote set-url origin {GITHUB_REPO}")
        run("git branch -M main")
    else:
        run(f"git remote set-url origin {GITHUB_REPO}")
    run(f'git config user.email "{USERNAME}@users.noreply.github.com"')
    run(f'git config user.name "{USERNAME}"')
    run("git pull origin main --allow-unrelated-histories 2>/dev/null || true")

def backup_files():
    print("\n[*] Backing up files...")
    count = 0
    for f in CRITICAL_FILES:
        src, dst = WORKSPACE / f, BACKUP_DIR / f
        if src.exists():
            shutil.copy2(src, dst)
            print(f"  [+] {f}")
            count += 1
    return count

def backup_assets(quick=False):
    print("\n[*] Backing up assets...")
    assets = {}
    for d, p in ASSET_DIRS.items():
        src = WORKSPACE / d
        if not src.exists(): continue
        files = list(src.glob(p))
        if not files: continue
        if quick and d in ["audio", "images", "models_3d"]:
            print(f"  [skip] {d}/")
            continue
        for old in BACKUP_DIR.glob(f"{d}_*.tar.gz"): old.unlink()
        tar_name = f"{d}_{TIMESTAMP}.tar.gz"
        print(f"  [*] {d}/ ({len(files)} files)...")
        with tarfile.open(BACKUP_DIR / tar_name, "w:gz") as tar:
            for f in files: tar.add(f, arcname=f"{d}/{f.name}")
        size = round((BACKUP_DIR / tar_name).stat().st_size / 1024 / 1024, 2)
        print(f"  [+] {tar_name} ({size} MB)")
        assets[d] = {"count": len(files), "size_mb": size}
    return assets

def git_push(assets):
    print("\n[*] Pushing to GitHub...")
    os.chdir(str(BACKUP_DIR))
    run("git add -A")
    ac = assets.get("audio", {}).get("count", 0)
    ic = assets.get("images", {}).get("count", 0)
    r = subprocess.run(f'git commit -m "Backup {TIMESTAMP} | {ac} audio | {ic} images"',
                       shell=True, capture_output=True, text=True)
    if "nothing to commit" in r.stdout + r.stderr:
        print("[!] No changes")
        return True
    if run("git push -u origin main --force"):
        print(f"\n[+] PUSHED: https://github.com/{USERNAME}/{REPO_NAME}")
        return True
    return False

def restore():
    print("\n[*] RESTORING...")
    if not TOKEN:
        print("[!] GITHUB_TOKEN not set!")
        sys.exit(1)
    rd = WORKSPACE / "github_restore"
    if rd.exists(): shutil.rmtree(rd)
    run(f"git clone {GITHUB_REPO} {rd}")
    os.chdir(str(rd))
    for f in CRITICAL_FILES:
        if (rd / f).exists():
            shutil.copy2(rd / f, WORKSPACE / f)
            print(f"  [+] {f}")
    for tar in rd.glob("*.tar.gz"):
        print(f"  [*] {tar.name}")
        with tarfile.open(tar, "r:gz") as t: t.extractall(WORKSPACE)
    shutil.rmtree(rd)
    print("[+] RESTORE COMPLETE")

def main():
    print("=" * 60)
    print("        THUNDER -> GITHUB MIRROR v3.1")
    print("=" * 60)
    if "--restore" in sys.argv:
        return restore()
    quick = "--quick" in sys.argv
    setup_repo()
    setup_git()
    fc = backup_files()
    assets = backup_assets(quick)
    git_push(assets)
    print(f"\n[+] Done! {fc} files backed up")
    print(f"[+] https://github.com/{USERNAME}/{REPO_NAME}")

if __name__ == "__main__":
    main()
