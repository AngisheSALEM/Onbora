"""HTTP-only supervisor. External-effect workers are explicit operator processes."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def main():
    processes = []
    stopping = False

    def stop(signum, frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        bootstrap=os.getenv('ONBORA_CORE_BOOTSTRAP_ONLY','False')=='True'
        if bootstrap:
            commands=[[sys.executable,'bootstrap_http.py']]
        else:
            subprocess.run([sys.executable,'manage.py','check_core_runtime'],
                cwd=Path(__file__).resolve().parent,check=True)
            commands=[[sys.executable, "-m", "uvicorn", "onbora.asgi:application", "--host", "0.0.0.0",
                "--port", os.getenv("PORT", "8000"), "--ws-max-size", "4096"]]
        if not bootstrap and os.getenv('ONBORA_CORE_WORKER_ENABLED','False')=='True':
            operator=os.getenv('ONBORA_CORE_WORKER_USER_ID','')
            if not operator.isdecimal() or int(operator)<1:
                raise ValueError('An explicit Core worker operator is required')
            commands.append([sys.executable,'manage.py','run_core_background','--user-id',operator,'--loop'])
        for command in commands:
            processes.append(subprocess.Popen(command, cwd=Path(__file__).resolve().parent))
        while not stopping:
            if any(process.poll() is not None for process in processes):
                return 1  # Let the hosting supervisor restart both processes.
            time.sleep(1)
        return 0
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
        for process in processes:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    raise SystemExit(main())
