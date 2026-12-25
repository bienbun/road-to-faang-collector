"""Per-run counts. Only fixed names and aggregate numbers leave the runner."""
import threading
local=threading.local()
stats={}
def start(src):
    local.row=stats[src]=dict(raw=0,matches=0,kept=0,ok=False,error='incomplete')
def count(n=1):
    if hasattr(local,'row'):local.row['raw']+=n
def finish(rows,error=None):
    local.row.update(matches=len(rows),ok=error is None,error=error or '')
