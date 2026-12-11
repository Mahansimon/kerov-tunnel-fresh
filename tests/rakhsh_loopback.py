"""Run two unprivileged Rakhsh processes locally. No remote server or systemd."""
from check_rakhsh import ROOT, rk, hashlib, tempfile, subprocess, Path
from contextlib import ExitStack
import secrets, socket, time

def exercise(direction):
    host = "127.0.0.1"
    native = ROOT/"cores/rakhsh/rakhsh-x86_64-unknown-linux-musl"
    if hashlib.sha256(native.read_bytes()).hexdigest() != "87b8ae0b27222d950fd2b9f38abf62d53b7d2d539a3d58fbc856e9ca8e5308e0":
        raise ValueError("Invalid Rakhsh digest")
    with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
        binary = Path(temp)/"rakhsh"
        binary.write_bytes(native.read_bytes())
        binary.chmod(0o700)
        sockets = [stack.enter_context(socket.socket()) for _ in range(3)]
        for s in sockets:
            s.bind((host,0))
        carrier,public,target = [s.getsockname()[1] for s in sockets]
        backend = sockets[2]
        backend.listen()
        backend.settimeout(2)
        cfg = dict(engine="rakhsh",transport="tcp",name="loop",psk=secrets.token_hex(32),
                   iran_ip=host,foreign_ip=host,direction=direction,tunnel_port=carrier,
                   ports=[dict(proto="tcp",bind=public,target=target)])
        sockets[0].close()
        sockets[1].close()
        processes = []
        try:
            order = ["iran","foreign"] if direction=="reverse" else ["foreign","iran"]
            for side in order:
                path = Path(temp)/f"{side}.toml"
                contents = rk.config(cfg,side,local=True,status_socket=Path(temp)/f"{side}.sock")[2]
                path.write_text(contents.replace("0.0.0.0:",host+":"))
                processes.append(subprocess.Popen([binary,"run","-c",path],cwd=temp,env={},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
                time.sleep(.3)
            for attempt in range(5):
                try:
                    with socket.create_connection((host,public),timeout=2) as user:
                        data = secrets.token_bytes(128)
                        user.sendall(data)
                        with backend.accept()[0] as peer:
                            peer.settimeout(2)
                            if peer.recv(len(data),socket.MSG_WAITALL)!=data:
                                raise OSError("incomplete upload")
                            peer.sendall(data[::-1])
                            if user.recv(len(data),socket.MSG_WAITALL)!=data[::-1]:
                                raise OSError("incomplete reply")
                            print(direction,"TCP loopback passed")
                            return
                except OSError:
                    if attempt==4:
                        raise
                    time.sleep(.4)
        finally:
            for proc in processes:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
if __name__=="__main__":
    for direction in ("reverse","direct"):
        exercise(direction)
