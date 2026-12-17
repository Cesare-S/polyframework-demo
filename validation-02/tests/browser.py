from support import *
from contextlib import ExitStack
with ExitStack() as stack:
    for i in range(3):
        log=stack.enter_context(open(f'final/ui{i}.server','w'))
        stack.enter_context(isolated(i,9081+i,log))
    tools=Path(os.environ.get("BROWSER_TOOLS","/tmp/pfb"))
    shutil.copy('tests/private.mjs',tools/'private.mjs')
    subprocess.run(['node',tools/'private.mjs'],check=True)
