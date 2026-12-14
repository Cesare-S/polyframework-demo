import time
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError
import subprocess


def call(path):
    try:
        with urlopen("http://127.0.0.1:8097/"+path, timeout=4) as response:
            return response.status
    except HTTPError as error:
        return error.code, error.read()


with TemporaryDirectory() as tmp:
    subprocess.run(["poly","create","loadtest"],cwd=tmp,check=True)
    root=Path(tmp)/"loadtest"
    manifest=root/"poly.toon"
    manifest.write_text(manifest.read_text().replace("8080","8097"))
    php=root/"app/controllers/php/greeting.php"
    php.write_text(php.read_text().replace("return Worker::view", "usleep(300000); return Worker::view"))
    process=subprocess.Popen(["poly","dev"],cwd=root)
    try:
        time.sleep(.6)
        with ThreadPoolExecutor(4) as pool:
            for i in range(3):
                print(list(pool.map(call,["greet/demo"]*4)))
        print("recovery",call("greet/demo"))
    finally:
        process.terminate()
        process.wait(timeout=10)
