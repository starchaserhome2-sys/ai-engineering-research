"""Separate offline review boundary for previously unseen revisions.

The witness digest is supplied out of band by the experiment custodian.
There is no automatic witness and no network client. A digest cannot authenticate a human.
"""
import re
from . import judge
from .acceptance import SUCCESS,FAIL,UNVERIFIED,seal,verify
from .catalog import signed,issue
from .repository import sha,engine
from .sessions import audit,load

FIELDS={"protocol","trial","revision","image","receipt","contract","review","independent",
        "reviewer","source_verified","isolation_verified","observations_verified","scope_verified"}


def checked_evidence(r,*,tree=None):
    from .acceptance import VERSION,check_vector
    from .repository import pins,frozen,tree_id
    task=signed(r["task"])
    if (not verify(r) or r["engine"]!=engine() or r["issue"]!=sha(issue(r["task"])) or
        r["contract"]!=judge.CONTRACT or r["requirements"]!=sha(judge.manifest(task)) or
        r["version"]!=VERSION or r["baseline"]!=issue(r["task"])["revision"] or
        r['interrupted'] is not False or len(r["observations"])!=2):
        raise ValueError("Unbound evidence")
    pinned=r['revision'] in pins().values()
    if tree is None and pinned:
        tree=frozen(next(k for k,v in pins().items() if v==r['revision']))
    if tree is None or tree_id(tree)!=r["revision"]:
        raise ValueError("Exact tree needed")
    if r['task']=='L3-09' and any(tree.get(k)!=s for k,s in frozen("weak").items() if k!="tests/test_repair.py"):
        raise ValueError("Scope drift")
    v={k:r[k] for k in ("contract","checks","metrics","interrupted")}
    v.update(task=task,gates={k:r["gates"][k] for k in judge.GATES})
    required=judge.signature(v)
    diag=r['diagnostic']
    if (diag['differences'] or len(diag["workers"])!=2 or diag['phase']!=("complete" if pinned else "witness") or
        any(q['number']!=i or q['status']!='returned' or q['mode']!=r['execution'] or
            type(q['elapsed_ns']) is not int or q['elapsed_ns']<0 or q.get('returncode',0)!=0
            for i,q in enumerate(diag['workers'],1))):
        raise ValueError("Missing execution trace")
    for i,x in enumerate(r["observations"]):
        reading=x["reading"]
        if (not judge.validate(reading,task,tree=tree,host=r["host"] if pinned else None) or
            x["receipt"]!=sha(reading) or x["signature"]!=required or judge.signature(reading)!=required or
            sha(x["checks"])!=sha(check_vector(reading,task)) or
            not i and x["receipt"]!=sha(v)):
            raise ValueError("Unconfirmed measurement")
    result=all(v["gates"].values())
    if pinned and (r['execution']!="packaged replay" or r['image'] is not None or
        r['gates']['E'] is not True or r['eligible'] is not True or r['accepted'] is not result or
        r['correct'] is not result or r['observation']!=(SUCCESS if result else FAIL)):
        raise ValueError("Incorrect decision")
    if not pinned and (r['execution']!="isolated guest" or r['gates']['E'] is not None or
          r["correct"] is not None or r["eligible"] is not False or r["accepted"] is not False or r['observation']!=UNVERIFIED):
        raise ValueError("Improper guest status")
    return result


def resolve(folder,witness,custody):
    """Authority is external. Never pass a model-supplied hash as the custody argument."""
    if (set(witness)!=FIELDS or witness["protocol"]!="relay-witness/1" or
        not re.fullmatch(r"[a-f0-9]{64}",custody) or sha(witness)!=custody or
        not re.fullmatch(r"[a-f0-9]{64}",witness["review"]) or
        not re.fullmatch(r"[A-Za-z0-9_-]{3,60}",witness["reviewer"]) or
        not all(witness[k] is True for k in FIELDS if k.endswith("_verified") or k=="independent")):
        raise ValueError("Incomplete witness or custody mismatch")
    log=audit(folder,return_tree=True)
    if log.get("intact") is not True or log["observation"]!=UNVERIFIED:
        raise ValueError("An intact provisional observation is required")
    rows=load(folder)
    final=rows[-1]["detail"]
    r=rows[-2]["detail"]["final"]
    if (final["state"]!="submitted" or final["kind"]!="offline proposal" or
        r["reason"]!="Untrusted guest measurements require independent witness" or
        r["gates"]["E"] is not None or r["execution"]!="isolated guest" or
        not re.fullmatch(r"sha256:[0-9a-f]{64}",r["image"]) or
        final["isolation"]!=r["image"] or witness["trial"]!=final["trial"] or
        witness["receipt"]!=r["seal"] or any(witness[k]!=r[k] for k in ("revision","image","contract"))):
        raise ValueError("This witness cannot authorise that observation")
    accepted=checked_evidence(r,tree=log["tree"])
    return seal(dict(protocol=witness["protocol"],trial=final["trial"],receipt=r["seal"],custody=custody,
        revision=r["revision"],gates=dict(r["gates"],E=True),accepted=accepted,
        observation=SUCCESS if accepted else FAIL,model_result=False,release_authority=False))
