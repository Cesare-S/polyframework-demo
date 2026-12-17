import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen
from contextlib import contextmanager, ExitStack

projects = {"ecommerce":8081, "document-management":8082, "business-intelligence":8083}


@contextmanager
def serve(project):
    port = projects[project]
    env = dict(os.environ, PATH=str(Path(project).resolve()/".venv/bin")+":"+os.environ["PATH"])
    start = time.perf_counter()
    proc = subprocess.Popen(["poly","dev"], cwd=project, env=env, stdout=sys.stderr)
    try:
        for _ in range(200):
            if proc.poll() is not None:
                raise RuntimeError(project)
            try:
                with urlopen(f"http://127.0.0.1:{port}/", timeout=2) as response:
                    response.read()
                break
            except OSError:
                time.sleep(.02)
        else:
            raise TimeoutError(project)
        time.sleep(.02)
        if proc.poll() is not None:
            raise RuntimeError(project)
        print(project, "ready_ms", round(1000*(time.perf_counter()-start),2), flush=True)
        yield proc
    finally:
        if proc.poll() is None:
            proc.terminate()
        print(project, "exit", proc.wait(timeout=10), flush=True)


if __name__ == "__main__":
    with ExitStack() as stack:
        for project in projects:
            stack.enter_context(serve(project))
        subprocess.run(sys.argv[1:],check=True)
