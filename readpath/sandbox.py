"""Run untrusted-input work (parsing and rendering a miner's PDF) in a forked child with a memory cap and a
deadline. A hostile file can crash or hang the child; the validator just records a zero."""

from __future__ import annotations

import multiprocessing as mp
import resource

from . import limits


def _child(conn, fn, args, mem):
    try:
        if mem:
            resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
        conn.send(("ok", fn(*args)))
    except BaseException as exc:  # report every failure to the parent, never raise in the child
        try:
            conn.send(("err", f"{type(exc).__name__}: {exc}"[:300]))
        except Exception:
            pass
    finally:
        conn.close()


def run(fn, *args, timeout: float = limits.SCORE_TIMEOUT_S, mem: int | None = limits.SCORE_MEMORY_BYTES):
    """Return fn(*args) computed in a child process, or raise TimeoutError or RuntimeError."""
    ctx = mp.get_context("fork")
    parent, child = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=_child, args=(child, fn, args, mem), daemon=True)
    proc.start()
    child.close()
    try:
        if not parent.poll(timeout):
            raise TimeoutError("sandbox deadline")
        status, value = parent.recv()
    except EOFError:
        raise RuntimeError("sandbox child died") from None
    finally:
        if proc.is_alive():
            proc.kill()
        proc.join(1)
        parent.close()
    if status != "ok":
        raise RuntimeError(value)
    return value
