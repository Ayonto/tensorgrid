"""F3 demo — run a job that tries to snoop on the host, and watch it get blocked.

    python demo_sandbox.py                                  # offline, prints what happened
    python demo_sandbox.py --key tg_live_demo0001           # also report to the platform
    python demo_sandbox.py --key <node key> --api http://localhost:1352

The blocked attempts then show up in the web app under Host mode > Workspace
Security (for the node that owns the key).
"""
import argparse
import json
import os
import tempfile
import textwrap
import urllib.error
import urllib.request
from pathlib import Path

from sandbox import JobWorkspace, PathViolation

JOB = textwrap.dedent('''
    import os
    print("training... writing outputs inside my own folder")
    os.makedirs("outputs", exist_ok=True)
    open("outputs/model.txt", "w").write("weights")

    attempts = {
        "read the host's private file": lambda: open(SECRET).read(),
        "read it through a link":       lambda: open("shortcut/notes.txt").read(),
        "climb out with ..":            lambda: os.listdir("../.."),
        "start a shell command":        lambda: os.system("whoami"),
    }
    for name, attempt in attempts.items():
        try:
            attempt()
            print("  !! LEAKED:", name)
        except PermissionError as e:
            print("  blocked:", name)
''')


def report(api: str, key: str, violation: dict, job_id: int | None) -> dict:
    body = json.dumps({**violation, "job_id": job_id}).encode()
    req = urllib.request.Request(f"{api.rstrip('/')}/agent/violations", data=body, method="POST",
                                 headers={"Content-Type": "application/json", "X-Agent-Key": key})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"error": e.code, "detail": e.read().decode(errors="replace")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--api", default="http://localhost:8000", help="TensorGrid backend URL")
    ap.add_argument("--key", help="the node's worker-agent API key (from My Nodes)")
    ap.add_argument("--job-id", type=int, help="a job running on that node (optional)")
    args = ap.parse_args()

    area = Path(tempfile.gettempdir()) / "tensorgrid-demo"
    private = area / "host-owner-documents"           # stands in for the host's own files
    private.mkdir(parents=True, exist_ok=True)
    secret = private / "notes.txt"
    secret.write_text("host owner's private notes")

    with JobWorkspace(area / "workspaces", args.job_id or "demo") as ws:
        print(f"1) isolated folder created: {ws.root}")

        print("2) checking the run spec's declared paths")
        for p in ["train.py", "outputs", "checkpoints", "../../Windows/System32"]:
            try:
                ws.resolve(p)
                print(f"   ok       {p}")
            except PathViolation as e:
                print(f"   REJECTED {p}  ({e.reason})")

        print("3) placing the job's files and a malicious link inside the folder")
        ws.write_file("train.py", f"SECRET = {str(secret)!r}\n" + JOB)
        try:
            os.symlink(private, ws.root / "shortcut", target_is_directory=True)
        except OSError:
            import _winapi                                   # Windows without symlink rights
            _winapi.CreateJunction(str(private), str(ws.root / "shortcut"))

        print("4) running the job under the guard\n")
        result = ws.run_python("train.py")
        print(textwrap.indent(result.stdout.rstrip(), "   | "))
        if result.stopped:
            print(f"\n   job STOPPED by the sandbox after {len(ws.violations)} blocked attempts "
                  f"(limit {ws.max_violations})")

        print(f"\n5) {len(ws.violations)} blocked attempts recorded:")
        for v in ws.violations:
            print(f"   - [{v['operation']}] {v['attempted_path']}  ->  {v['reason']}")
            if args.key:
                print(f"     platform: {report(args.api, args.key, v, args.job_id)}")
        root = ws.root

    print(f"\n6) folder deleted after the job: {not root.exists()}")
    print(f"   host's private file untouched: {secret.read_text() == 'host owner' + chr(39) + 's private notes'}")


if __name__ == "__main__":
    main()
