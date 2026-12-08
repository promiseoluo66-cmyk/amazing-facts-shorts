"""Duplicate topic/script guard for successful script-generation runs."""
import hashlib,json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from script_contract import normalize_topic_key
ROOT=Path(__file__).resolve().parents[1]
HISTORY=ROOT/"data/pipeline/script-history.json"
TOPICS=ROOT/"data/topics.json"
def load_history():
    if not HISTORY.exists():return {"version":1,"records":[]}
    obj=json.loads(HISTORY.read_text(encoding="utf-8"))
    if not isinstance(obj,dict) or not isinstance(obj.get("records"),list):raise ValueError("Script history file is malformed")
    return obj
def known_topic_keys(history,exclude_topic_id=""):
    keys={normalize_topic_key(x.get("topic","")) for x in history["records"] if x.get("topic")}
    if TOPICS.exists():
        try:
            entries=json.loads(TOPICS.read_text(encoding="utf-8"))
            keys.update(normalize_topic_key(x.get("topic","")) for x in entries if x.get("status")=="Used" and x.get("id") != exclude_topic_id)
        except (ValueError,TypeError):pass
    return {x for x in keys if x}
def check(topic,topic_id=""):
    history=load_history();key=normalize_topic_key(topic)
    if not key:raise ValueError("Topic is empty")
    if any(x.get("topic_id")==topic_id and topic_id for x in history["records"]):
        raise ValueError("Topic ID has already produced a script")
    if key in known_topic_keys(history,topic_id):
        raise ValueError("This topic was already used; duplicate script generation blocked")
    return True
def register(script,run_id="",topic_id="",niche="general",slot="manual"):
    history=load_history();topic=str(script.get("topic","")).strip()
    key=normalize_topic_key(topic)
    digest=hashlib.sha256(str(script.get("narration","")).strip().encode()).hexdigest()
    if any(x.get("topic_key")==key or x.get("narration_sha256")==digest for x in history["records"]):
        raise ValueError("Duplicate topic or narration found while recording success")
    record={"topic":topic,"topic_key":key,"topic_id":topic_id,"narration_sha256":digest,
      "run_id":str(run_id),"niche":niche,"slot":slot,"research_digest":script.get("research_digest","")}
    history["records"].append(record)
    HISTORY.parent.mkdir(parents=True,exist_ok=True)
    temp=HISTORY.with_suffix(".json.tmp");temp.write_text(json.dumps(history,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    os.replace(temp,HISTORY)
    return record
if __name__=="__main__":
    action=sys.argv[1] if len(sys.argv)>1 else ""
    try:
        if action=="check":
            check(os.environ.get("TOPIC",""),os.environ.get("TOPIC_ID",""))
            print("SCRIPT_DUPLICATE_CHECK_PASS")
        elif action=="record":
            script=json.loads((ROOT/"output/script.json").read_text(encoding="utf-8"))
            register(script,os.environ.get("GITHUB_RUN_ID",""),os.environ.get("TOPIC_ID",""),
              os.environ.get("NICHE","general"),os.environ.get("SLOT","manual"))
            print("SCRIPT_HISTORY_RECORDED")
        else:raise ValueError("Expected check or record")
    except Exception as exc:
        print("SCRIPT_HISTORY_BLOCKED: "+str(exc),file=sys.stderr);sys.exit(1)
