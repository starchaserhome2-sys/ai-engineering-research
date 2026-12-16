"""Forward-only authenticated-by-digest journal, with no credential or executable serialisation."""
import os, re, shutil, tempfile, sqlite3
from pathlib import Path
from .repository import sha,encoded,decode
from .nim_connect import require

class Incomplete(Exception):
    pass

def linked(p):
    return p.is_symlink() or getattr(p,"is_junction",lambda:False)()

class Tape:
    """One row in memory. No external dispatch until the reservation has reached durable storage."""
    def __init__(self,path,mode="read",pin=None):
        self.path=Path(path)
        self.mode=mode
        require(mode in ("new","read","continue"))
        require(not any(linked(p) for p in [self.path,*self.path.parents]))
        if mode=="new":self.path.mkdir(parents=True,exist_ok=False)
        self.size=0
        with os.scandir(self.path) as items:
            for entry in items:
                if re.fullmatch(r"\d+\.json",entry.name):
                    require(entry.is_file(follow_symlinks=False) and not linked(Path(entry.path)))
                    self.size+=1
                else:raise Incomplete("unexpected journal entry")
        self.pin=pin
        self.seal=None
        self.n=0
        self.last=None
        self.reservations=self.receipts=0
    def file(self):
        return self.path/f"{self.n:08d}.json"
    def existing(self,kind):
        if self.n>=self.size:
            if self.mode=="read":raise Incomplete("end of evidence")
            if self.mode=="continue" and self.n==self.size:
                require(self.pin and self.seal==self.pin and self.last not in ("reservation","check-start","outcome"))
                self.mode="new"
            return None
        f=self.file()
        require(not linked(f) and f.stat().st_size<=32*1024*1024)
        raw=f.read_bytes()
        row=decode(raw)
        require(encoded(row)==raw and row["kind"]==kind and row["previous"]==self.seal and
                row["sequence"]==self.n and set(row)=={"sequence","previous","kind","detail","seal"})
        proof=row.pop("seal")
        require(sha(row)==proof)
        return row["detail"]
    def add(self,kind,obj):
        old=self.existing(kind)
        require(isinstance(obj,dict))
        row=dict(sequence=self.n,kind=kind,previous=self.seal,detail=obj)
        row["seal"]=sha(row)
        if old is not None:require(encoded(old)==encoded(obj))
        else:
            payload=encoded(row)
            require(self.mode=="new" and len(payload)<=32*1024*1024)
            # Even a partial write is an occupied slot. No automatic overwrite on interruption.
            with self.file().open("xb") as f:
                f.write(payload)
                f.flush()
                os.fsync(f.fileno())
            self.size+=1
        self.seal=row["seal"]
        self.n+=1
        self.last=kind
        self.reservations+=int(kind=="reservation")
        self.receipts+=int(kind=="reply")
    def sample(self,kind,fn):
        row=self.existing(kind)
        if row is None:row=fn()
        self.add(kind,row)
        return row
    def finish(self,summary):
        self.add("outcome",summary)
        require(self.n==self.size and self.receipts==self.reservations)
        return dict(summary,evidence=self.seal,rows=self.n,intact=True)

class Footprints:
    """Temporary disk-backed index. No transcript, source or arbitrary data in the index."""
    def __enter__(self):
        self.conn=sqlite3.connect("")
        self.conn.execute("PRAGMA cache_size=-1024")
        self.conn.execute("CREATE TABLE seen (tag TEXT PRIMARY KEY) WITHOUT ROWID")
        self.warning=None
        self.last_gain=None
        self.cosmetic=False
        self.best_format=0
        return self
    def __exit__(self,*exc):
        self.conn.close()
    def seen(self,tag):
        return self.conn.execute("INSERT OR IGNORE INTO seen VALUES (?)",(sha(tag),)).rowcount==0
    def progress(self,revision,action,outcome,info):
        """A repeated response without a new observation triggers explicit coaching.
        Remaining in that cycle after feedback stops it. New evidence clears the warning.
        """
        kind=action.get("action","invalid")
        ok=outcome.get("ok",False)
        if ok:self.best_format=0
        # A malformed multi-line edit can nevertheless progress from no delimiters to
        # recognisable structure. Give feedback on this transition without applying any text.
        if not ok and outcome.get("error_code")=="format":
            stage=int(outcome.get("valid_headers",0)>0)
            if stage>self.best_format:
                self.best_format=stage
                self.warning=None
        if ok and kind=="patch" and outcome.get("substantive"):
            self.cosmetic=False
        if ok and kind=="patch" and not outcome.get("substantive"):
            self.cosmetic=True
            tag=["cosmetic edit"]
        elif not ok:
            tag=["issue",revision,kind,outcome.get("error_code",info or "invalid")]
        elif kind=="patch":
            tag=["revision",revision]
        elif kind in ("read","search","brief") and outcome.get("redundant"):
            tag=["same source",revision]
        elif kind in ("search","read","inspection","brief","list","diff","check","policy","plan","impact","reflect","explore","remember"):
            # Do not reward query churn returning nothing or cosmetic parameter differences.
            value={k:v for k,v in outcome.items() if k not in
                   ("elapsed_ns","redundant","intervention","action","revision","new_source_bytes","source_bytes","query","text","automatic","key","context_bytes")}
            if kind in ("remember","reflect","plan"):value="recorded"
            tag=[kind,revision,sha(value)]
        else:tag=[kind,revision,ok]
        repeated=self.seen(tag)
        gain=(ok and not repeated and not (kind in ("read","search","brief") and outcome.get("redundant")) and tag!=["cosmetic edit"] and (kind!="search" or bool(outcome.get("matches",outcome.get("hits",[])))))
        # A non-executing probe can be useful information in its own right,
        # but it cannot clear the warning for a cosmetic-only change.
        if self.cosmetic and kind=="check" and not outcome.get("check",{}).get("executed"):
            if repeated:return True,False,True
            return False,False,False
        if gain:
            self.cosmetic=False
            self.warning=None
            self.last_gain=kind
            return False,False,False
        # One fresh but empty lookup may be part of a useful investigation.
        if ok and not repeated and kind=="search" and self.warning is None:
            self.warning="empty search"
            return False,False,False
        if self.warning in ("repeat","malformed","no evidence") and (repeated or tag==["cosmetic edit"] or kind=="search"):
            return repeated,False,True
        self.warning="repeat" if repeated else "malformed" if not ok else "no evidence"
        return repeated,True,False
