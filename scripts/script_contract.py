"""Offline, shared validation and provenance for generated Shorts scripts."""
import hashlib
import re
from urllib.parse import urlsplit, urlunsplit
SCHEMA_VERSION="1.0"
NICHES={"general","bizarre_history","human_behavior","blended"}
SLOTS={"morning","midday","evening","manual"}
def normalize_topic_key(value):
    return " ".join(re.findall(r"[a-z0-9]+",str(value).casefold()))
def canonical_url(value):
    p=urlsplit(str(value).strip())
    if p.scheme.lower() not in ("http","https") or not p.hostname or p.username or p.password:return None
    host=p.hostname.lower(); port=p.port
    netloc=host if not port or (p.scheme.lower(),port) in (("https",443),("http",80)) else "%s:%s"%(host,port)
    return urlunsplit((p.scheme.lower(),netloc,p.path or "/",p.query,""))
def source_sections(facts):
    items=[]; current=None
    for line in str(facts).splitlines():
        match=re.match(r"^\s*Source:\s*(https?://\S+)\s*$",line,re.I)
        if match:
            url=canonical_url(match.group(1))
            current={"url":url,"text":""} if url and all(x["url"]!=url for x in items) else None
            if current:items.append(current)
        elif current:current["text"]+=line+"\n"
    return [{"url":x["url"],"text":x["text"].strip()} for x in items if x["text"].strip()]
def validate_facts(facts,minimum=300):
    if len(str(facts).strip())<minimum:raise ValueError("Source facts are missing or shorter than %d characters"%minimum)
    sources=source_sections(facts)
    if len(sources)<2:raise ValueError("At least two distinct valid Source: URLs with evidence text are required")
    return sources
def manifest(topic,facts,niche="general",slot="manual"):
    sources=validate_facts(facts); digest=hashlib.sha256(str(facts).strip().encode()).hexdigest()
    return {"schema_version":SCHEMA_VERSION,"topic":str(topic).strip(),"niche":niche if niche in NICHES else "general",
      "slot":slot if slot in SLOTS else "manual","research_digest":digest,"source_count":len(sources),
      "sources":[{"url":s["url"],"evidence_sha256":hashlib.sha256(s["text"].encode()).hexdigest(),
      "evidence_characters":len(s["text"])} for s in sources]}
def attach_contract(script,facts,topic,niche="general",slot="manual",topic_id=""):
    sources=validate_facts(facts); m=manifest(topic,facts,niche,slot)
    narration=str(script.get("narration","")).strip(); scenes=script.get("scenes")
    if not narration or not isinstance(scenes,list):raise ValueError("Script narration and scenes are required")
    if " ".join(str(s.get("text","")).strip() for s in scenes if isinstance(s,dict))!=narration:
        raise ValueError("Scene text must match the approved narration exactly")
    claims=script.get("claims_to_verify")
    if not isinstance(claims,list) or any(not isinstance(c,str) or not c.strip() for c in claims):
        raise ValueError("claims_to_verify must contain non-empty strings")
    used=script.get("used_sources")
    if not isinstance(used,list) or not used or any(not isinstance(s,str) or not s.strip() for s in used):
        raise ValueError("used_sources must contain non-empty source paraphrases")
    words=len(narration.split())
    script.update({"contract_version":SCHEMA_VERSION,"topic":str(topic).strip(),"topic_id":str(topic_id).strip(),
      "niche":niche if niche in NICHES else "general","slot":slot if slot in SLOTS else "manual",
      "target_duration_seconds":45,"estimated_duration_seconds":round(words/2.3,1),
      "source_urls":[s["url"] for s in sources],"research_digest":m["research_digest"],
      "claim_evidence":[{"claim":c,"candidate_source_urls":[s["url"] for s in sources]} for c in claims]})
    return script,m
