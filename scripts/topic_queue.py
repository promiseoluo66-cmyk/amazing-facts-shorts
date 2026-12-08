"""Offline niche/slot selection and finite topic-queue refill helpers."""
import difflib, json
from pathlib import Path
from script_contract import normalize_topic_key
CONFIG=Path(__file__).resolve().parents[1]/"stickman_pipeline/config/niches.json"
def load_config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))
def choose_slot(schedule="",requested="",config=None):
    config=config or load_config()
    requested=str(requested).strip().lower()
    if requested in config.get("slot_niches",{}):return requested
    return {"0 8 * * *":"morning","0 14 * * *":"midday","0 19 * * *":"evening"}.get(str(schedule).strip(),"manual")
def niche_for_slot(slot,config=None):
    return (config or load_config()).get("slot_niches",{}).get(slot,{}).get("niche","general")
def duplicate(topic,items,threshold=0.91):
    key=normalize_topic_key(topic)
    if not key:return True
    for item in items:
        old=normalize_topic_key(item.get("topic",""))
        if key==old:return True
        if len(key.split())>=4 and len(old.split())>=4 and difflib.SequenceMatcher(None,key,old).ratio()>=threshold:return True
    return False
def next_topic_id(items):
    numbers=[int(str(x.get("id",""))[1:]) for x in items if str(x.get("id",""))[1:].isdigit()]
    return "T%03d"%((max(numbers) if numbers else 0)+1)
def add_topics(items,candidates,niche="general",slot="manual"):
    if not isinstance(candidates,list):return 0
    added=0
    for entry in candidates:
        if not isinstance(entry,dict):continue
        title=str(entry.get("topic","")).strip();query=str(entry.get("query","")).strip()
        if not title or not query or duplicate(title,items):continue
        items.append({"id":next_topic_id(items),"topic":title,"query":query,"status":"Ready","niche":niche,"slot":slot})
        added+=1
    return added
def refill_from_curated(items,niche,slot,limit=4,config=None):
    candidates=(config or load_config()).get("fallback_topics",[])
    return add_topics(items,[x for x in candidates if x.get("niche")==niche][:limit],niche,slot)
