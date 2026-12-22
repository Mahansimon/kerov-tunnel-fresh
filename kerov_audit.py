"""Bounded local panel audit trail. Only explicitly named actions are recorded.

Never serialize requests, paths, errors, remote addresses, credentials or job IDs.
"""
from collections import deque
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import json
import logging
import os
import re
import stat

MAX_BYTES = 512 * 1024
MAX_EVENTS = 200
MAX_LINE = 512
ACTOR = re.compile(r"[a-z][a-z0-9_-]{2,31}\Z")
TUNNEL_ACTIONS = frozenset({"start", "stop", "restart", "delete", "logs", "link", "ping", "config", "ports", "edit", "overal-usage", "overal-studio"})
WORKFLOWS = frozenset({"overal-smart", "balance-auto", "balance-join", "create", "coordinator", "peer", "managed", "speed-peer", "watchdog", "mtu", "tune", "backup", "restore", "provision"})
ACTIONS = frozenset({"login", "logout", "password-change", "scope-change", "audit-read", "doctor-read", "backup-download", "direct-change", "tailscale-change", "balance-change", "form-inspect", "provision-start", "workflow-start", "workflow-answer", "workflow-cancel", "unknown-request", "account-change"}) | frozenset("tunnel-" + action for action in TUNNEL_ACTIONS) | frozenset("workflow-" + flow + "-finished" for flow in WORKFLOWS)


def action_for(path, write):
    if write:
        actions = {"/api/login": "login", "/api/logout": "logout", "/api/settings/password": "password-change", "/api/scopes": "scope-change", "/api/direct-multitunnel": "direct-change", "/api/tailscale": "tailscale-change", "/api/balance": "balance-change", "/api/tunnel-form": "form-inspect", "/api/provision": "provision-start", "/api/job": "workflow-start"}
        if path in actions:
            return actions[path]
        if re.fullmatch(r"/api/job/[A-Za-z0-9_-]{1,128}/answer", path):
            return "workflow-answer"
        if re.fullmatch(r"/api/job/[A-Za-z0-9_-]{1,128}/cancel", path):
            return "workflow-cancel"
    else:
        if path == "/api/audit":
            return "audit-read"
        if path == "/api/doctor":
            return "doctor-read"
        if re.fullmatch(r"/api/backup/[0-9-]+\.tar\.gz", path):
            return "backup-download"
    if match := re.fullmatch(r"/api/tunnel/[A-Za-z0-9_-]{1,32}/([a-z-]+)", path):
        if match[1] in TUNNEL_ACTIONS:
            return "tunnel-" + match[1]
    return "unknown-request" if write else None


def _actor(value):
    return value if isinstance(value, str) and ACTOR.fullmatch(value) else "anonymous"


def _event(actor, action, status, outcome):
    if action not in ACTIONS or type(status) is not int or not 100 <= status <= 599:
        raise ValueError("Invalid audit event")
    if outcome is None:
        outcome = "success" if status < 400 else "denied" if status in (401, 403, 429) else "failure"
        if status < 400 and action in {"workflow-start", "provision-start", "workflow-answer", "workflow-cancel"}:
            outcome = "accepted"
    if outcome not in {"success", "failure", "denied", "accepted", "cancelled"}:
        raise ValueError("Invalid audit outcome")
    return {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "actor": _actor(actor), "action": action, "outcome": outcome, "status": status}


def _private_fd(path, flags):
    descriptor = os.open(path, flags | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or info.st_nlink != 1:
            raise PermissionError("Unsafe audit file")
        os.fchmod(descriptor, 0o600)
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


@contextmanager
def _locked(state):
    # The panel state is already root-only. Do not create files in unsafe or
    # missing state directories (e.g. after the administrator removes the panel).
    descriptor = _private_fd(state / ".audit.lock", os.O_RDWR | os.O_CREAT)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield
    finally:
        os.close(descriptor)


def record(state, actor, action, status, *, outcome=None):
    if action is None:
        return
    data = (json.dumps(_event(actor, action, status, outcome), separators=(",", ":")) + "\n").encode("utf-8")
    try:
        with _locked(state):
            path = state / "audit.jsonl"
            fd = _private_fd(path, os.O_APPEND | os.O_WRONLY | os.O_CREAT)
            if os.fstat(fd).st_size + len(data) > MAX_BYTES:
                os.close(fd)
                path.replace(state / "audit.jsonl.1")
                fd = _private_fd(path, os.O_APPEND | os.O_WRONLY | os.O_CREAT)
            try:
                with os.fdopen(fd, "ab") as stream:
                    stream.write(data)
                    stream.flush()
            except BaseException:
                # fdopen owns the descriptor even if writing fails.
                raise
    except (OSError, ValueError):
        # Failure to record one event must not break tunnel operations. The
        # administrator is warned via journal and the audit view's availability.
        logging.warning("Panel audit write failed")


def _valid_event(line):
    if not line.endswith(b"\n") or len(line) > MAX_LINE:
        return None
    try:
        value = json.loads(line)
        if not isinstance(value, dict) or set(value) != {"time", "actor", "action", "outcome", "status"}:
            return None
        timestamp = datetime.fromisoformat(value["time"])
        if timestamp.utcoffset() != timezone.utc.utcoffset(timestamp):
            return None
        event = _event(value["actor"], value["action"], value["status"], value["outcome"])
        event["time"] = timestamp.isoformat(timespec="seconds")
        return event
    except (ValueError, TypeError, KeyError, UnicodeError):
        return None


def recent(state):
    events = deque(maxlen=MAX_EVENTS)
    try:
        with _locked(state):
            for filename in ("audit.jsonl.1", "audit.jsonl"):
                try:
                    descriptor = _private_fd(state / filename, os.O_RDONLY)
                except FileNotFoundError:
                    continue
                with os.fdopen(descriptor, "rb") as stream:
                    # Even a manually enlarged/corrupt log cannot overwhelm RAM.
                    if os.fstat(stream.fileno()).st_size > MAX_BYTES:
                        stream.seek(-MAX_BYTES, os.SEEK_END)
                        stream.readline(MAX_LINE)
                    while line := stream.readline(MAX_LINE + 1):
                        value = _valid_event(line)
                        if value is not None:
                            events.append(value)
        return {"events": list(reversed(events)), "available": True}
    except (OSError, ValueError):
        logging.warning("Panel audit read failed")
        return {"events": [], "available": False}
