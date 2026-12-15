import sys
from pathlib import Path
from config import Config
from vault import pipe_to_codex
from assistant_mcp import serve


def main(args):
    if len(args)==2 and args[0]=='mcp':
        serve(Config(sys.executable,Path(args[1]).resolve()))
        return 0
    if len(args)==4 and args[0]=='token' and pipe_to_codex():
        c=Config(sys.executable,Path(args[1]).resolve())
        sys.stdout.buffer.write(c.token(args[2],args[3]).encode('ascii'))
        sys.stdout.buffer.flush()
        return 0
    return 1


if __name__=="__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception:
        sys.exit(1)
