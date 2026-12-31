import base64,json,secrets,subprocess,time,sys
from pathlib import Path
from datetime import datetime,timezone,timedelta
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from dashboard import build

ES="http://127.0.0.1:9200"
KB="http://127.0.0.1:5601"
rule_id="2044aacf-29c4-4fdb-a384-e831d2bf1438"
rule=dict(name="Repeated login failures by IP",consumer="alerts",rule_type_id=".index-threshold",
          schedule={"interval":"1m"},enabled=True,actions=[],tags=["auth-lab"],
          params=dict(index=["lab-auth"],timeField="@timestamp",aggType="count",groupBy="top",
          termField="source.ip",termSize=100,timeWindowSize=5,timeWindowUnit="m",
          thresholdComparator=">=",threshold=[5],filterKuery='event.outcome: "failure"'))

def logs(now):
    for i in range(144):
        yield line(now,i,600*(i+1)-180,"FAIL" if i%8==0 else "OK","192.0.2."+str(i%7+1))
    for i in range(12):
        yield line(now,144+i,18+6*i,"FAIL","203.0.113.42")
    yield "invalid demo record"

def line(now,i,age,result,ip):
    stamp=(now-timedelta(seconds=age)).strftime("%Y-%m-%dT%H:%M:%SZ")
    service=["vpn","portal","ssh"][i%3]
    return f"{stamp} {service} {result} user=acct{i%4+1} ip={ip} id={i}"

def api(path,data=None,method=None,host=ES):
    headers={"Authorization":"Basic "+token,"kbn-xsrf":"lab","Content-Type":"application/json"}
    req=Request(host+path,None if data is None else json.dumps(data).encode(),headers,method=method)
    try:
        with urlopen(req,timeout=15) as r: return json.loads(r.read() or b'{}')
    except HTTPError as e:
        raise RuntimeError(str(e)+" "+e.read().decode()[:700]) from e

def wait(fn):
    for _ in range(100):
        try:
            if fn(): return
            reason="condition not met"
        except Exception as e: reason=str(e)
        time.sleep(3)
    sys.exit("Timed out: "+reason+"\nCheck docker compose logs --tail 60")

def up(*services):
    subprocess.run(["docker","compose","up","-d",*services],check=True)

def send(row):
    with urlopen(Request("http://127.0.0.1:8088/",row.encode(),{"Content-Type":"text/plain"}),timeout=10) as r:
        return r.status==200

def main():
    global token
    env=Path(".env")
    if not env.exists():
        env.write_text("".join(k+"="+secrets.token_hex(24)+"\n" for k in ["ADMIN","SYSTEM","KEY","SESSION","WRITER"]))
    cfg=dict(s.split("=",1) for s in env.read_text().splitlines())
    token=base64.b64encode(("elastic:"+cfg["ADMIN"]).encode()).decode()
    up("es")
    wait(lambda:api("/_cluster/health?wait_for_status=yellow&timeout=4s")["status"] in ("yellow","green"))
    api("/_security/user/kibana_system/_password",{"password":cfg["SYSTEM"]})
    api("/_security/role/lab_ingest",dict(cluster=["monitor"],indices=[dict(names=["lab-auth","lab-rejects"],privileges=["write","view_index_metadata","manage"])]),"PUT")
    api("/_security/user/lab_writer",dict(password=cfg["WRITER"],roles=["lab_ingest"]),"PUT")
    for index in ["lab-auth","lab-rejects"]:
        if index not in [item["index"] for item in api("/_cat/indices?format=json&h=index&expand_wildcards=open")]:
            props={f:{"type":"keyword"} for f in ["event.action","event.outcome","service.name","user.name","seq"]}
            props.update({"source.ip":{"type":"ip"},"@timestamp":{"type":"date"}})
            api("/"+index,dict(settings={"number_of_replicas":0},mappings={"properties":props}),"PUT")
    up("kibana","logstash")
    print("Waiting for Kibana and Logstash...")
    wait(lambda:api("/api/status",host=KB)["status"]["overall"]["level"]=="available")
    wait(lambda:send("invalid demo record"))
    def kb(path,data=None): return api("/api/"+path,data,host=KB)
    kb("data_views/data_view",{"override":True,"data_view":{"id":"auth-view","title":"lab-auth","timeFieldName":"@timestamp"}})
    objects,refs=build()
    for typ,uid,attrs in objects:
        kb(f"saved_objects/{typ}/{uid}?overwrite=true",dict(attributes=attrs,references=refs if typ=="dashboard" else []))
    path="alerting/rule/"+rule_id
    try: kb(path)
    except RuntimeError as e:
        if "404" not in str(e): raise
        kb(path,rule)
    print("Sending demo events...")
    for row in logs(datetime.now(timezone.utc)): send(row)
    def verify():
        api("/lab-auth,lab-rejects/_refresh", method="POST")
        result=api("/lab-auth/_search",json.loads(Path("check.json").read_text()))
        groups=result["aggregations"]["recent"]["ips"]["buckets"]
        return (result["hits"]["total"]["value"]==30 and api("/lab-auth/_count")["count"]==156
                and api("/lab-rejects/_count")["count"]==1 and groups and
                groups[0]["key"]=="203.0.113.42" and groups[0]["doc_count"]==12)
    wait(verify)
    print("Verified 156 valid, 30 failures, 12 recent from 203.0.113.42, 1 reject.")
    print(KB+"/app/dashboards#/view/auth-lab")
    print(KB+"/app/management/insightsAndAlerting/triggersActions/rule/"+rule_id)
    print("Sign in as elastic with ADMIN from .env. Allow 1-2 minutes for alert evaluation.")
if __name__=="__main__": main()
