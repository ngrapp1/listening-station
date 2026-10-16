# Run Python inside the open Unreal editor (Python remote execution).
#   python unreal/scripts/ue.py "PRELUDE" [script.py]
# Each run gets fresh globals (the editor's Python session is shared).
import os
import sys
import time

sys.path.insert(0, r"C:/Program Files/Epic Games/UE_5.8/Engine/Plugins/Experimental/PythonScriptPlugin/Content/Python")
import remote_execution as rx

pre = sys.argv[1] if len(sys.argv) > 1 else ""
code = "_g = {'__name__': '__main__'}\nexec(%r, _g)\n" % pre
if len(sys.argv) > 2:
    code += "exec(open(r'%s', encoding='utf-8').read(), _g)\n" % os.path.abspath(sys.argv[2])
r = rx.RemoteExecution()
r.start()
for _ in range(60):
    if r.remote_nodes:
        break
    time.sleep(1)
else:
    sys.exit("no editor found")
r.open_command_connection(r.remote_nodes[0]["node_id"])
res = r.run_command(code, unattended=True, exec_mode=rx.MODE_EXEC_FILE)
r.stop()
for o in res.get("output", []):
    print(o.get("output", "").rstrip())
print("ok" if res.get("success") else "FAILED: %s" % res.get("result"))
