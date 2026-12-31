import json,re,ipaddress
from run import logs,build,rule,datetime,timezone
from collections import Counter
now=datetime.now(timezone.utc).replace(microsecond=0)
rows=list(logs(now))
counts=Counter()
recent=Counter()
ids=set()
for row in rows[:-1]:
    stamp,service,result,user,ip,seq=row.split()
    age=(now-datetime.fromisoformat(stamp.replace("Z","+00:00"))).total_seconds()
    assert 0<=age<86400 and seq not in ids
    ids.add(seq)
    addr=str(ipaddress.ip_address(ip[3:]))
    counts[result]+=1
    if age<=300 and result=="FAIL": recent[addr]+=1
assert rows[-1]=="invalid demo record" and counts=={"FAIL":30,"OK":126}
assert recent=={"203.0.113.42":12}
assert rule["params"]["threshold"]==[5]
objects,refs=build()
assert len(refs)==5 and len(objects)==6
for _,_,attrs in objects[:-1]:
    spec=json.loads(json.loads(attrs["visState"])["params"]["spec"])
    assert spec["data"]["url"]["index"]=="lab-auth"
print("Passed offline fixture counts, time ranges, IDs, rule threshold and five panel definitions.")
