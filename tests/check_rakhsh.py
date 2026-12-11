"""Run only the bundled amd64 core's offline config checker."""
from test_release import route, ROOT, rk
from pathlib import Path
import hashlib, subprocess, tempfile, platform

def check():
    if platform.machine() not in ("x86_64","amd64"):
        raise SystemExit("Linux amd64 required")
    core = ROOT/"cores/rakhsh/rakhsh-x86_64-unknown-linux-musl"
    if hashlib.sha256(core.read_bytes()).hexdigest() != "87b8ae0b27222d950fd2b9f38abf62d53b7d2d539a3d58fbc856e9ca8e5308e0":
        raise SystemExit("Unexpected core digest")
    count = 0
    failures = []
    with tempfile.TemporaryDirectory() as temp:
        checker = Path(temp)/"checker"
        checker.write_bytes(core.read_bytes())
        checker.chmod(0o700)
        path = Path(temp)/"sample.toml"
        for case in rk.CASES:
            for variant in rk.variants(route(*case)):
                for side in ("iran","foreign"):
                    path.write_text(rk.config(variant,side,status_socket=Path(temp)/"0.sock")[2])
                    result = subprocess.run([checker,"check","-c",path],capture_output=True,timeout=5,cwd=temp,env={})
                    count += 1
                    if result.returncode:
                        failures.append((case,side,result.stderr[:130]))
    print("Checked",count,"failed",len(failures),failures[:3])
    return len(failures)
if __name__=="__main__":
    raise SystemExit(bool(check()))
