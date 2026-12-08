"""Persist each exact script-generator run and register successful scripts for deduplication."""
import datetime
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import script_history

run_id=os.environ.get("GITHUB_RUN_ID","").strip()
outcome=os.environ.get("GENERATION_OUTCOME","").strip().lower()
paused=os.environ.get("PAUSED","false").strip().lower()=="true"
if not run_id.isdigit():
    raise SystemExit("GITHUB_RUN_ID is missing or invalid")
status_file="output/script-status.txt"
script_file="output/script.json"
status_text=Path(status_file).read_text(encoding="utf-8").strip() if os.path.isfile(status_file) else ""
if paused:
    state="paused"
    if not status_text:status_text="PAUSED\\nAutomation pause flag is enabled."
elif outcome=="success" and os.path.isfile(script_file) and status_text.startswith("SUCCESS"):
    state="success"
else:
    state="failed"
    if not status_text:status_text="FAILED\\nScript generation did not produce a verified script."
record={
 "run_id":run_id,"status":state,"generation_step_outcome":outcome,
 "recorded_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "detail":status_text[-1500:],"topic":os.environ.get("TOPIC",""),
 "topic_id":os.environ.get("TOPIC_ID",""),"niche":os.environ.get("NICHE","general"),
 "slot":os.environ.get("SLOT","manual")
}
directory=Path("data/pipeline/script-runs")
directory.mkdir(parents=True,exist_ok=True)
target=directory/(run_id+".json")
temp=directory/(run_id+".json.tmp")
temp.write_text(json.dumps(record,indent=2,ensure_ascii=False)+"\\n",encoding="utf-8")
os.replace(temp,target)
if state=="success":
    try:
        script=json.loads(Path(script_file).read_text(encoding="utf-8"))
        script_history.register(script,run_id,record["topic_id"],record["niche"],record["slot"])
    except Exception as exc:
        raise SystemExit("Script history registration failed: "+str(exc))
print("SCRIPT_RUN_STATE: %s (run %s)"%(state,run_id))
with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8") as handle:
    handle.write("state="+state+"\\n")
