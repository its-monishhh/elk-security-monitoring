import json

def build():
    panels, refs, objects = [], [], []
    def panel(title, bucket, field, kind, x,y,w,h):
        body = {"size":0,"track_total_hits":True,"query":{"bool":{"filter":[
            {"term":{"event.outcome":"failure"}},{"range":{"@timestamp":{"%timefilter%":True}}}]}}}
        spec={"$schema":"https://vega.github.io/schema/vega-lite/v5.json",
              "data":{"url":{"index":"lab-auth","body":body}}}
        if bucket:
            body["aggs"]={"counts":bucket}
            spec["data"]["format"]={"property":"aggregations.counts.buckets"}
            axis={"field":field,"type":kind,"title":None}
            count={"field":"doc_count","type":"quantitative","title":"Failures"}
            if kind=="nominal":
                axis["sort"]="-x"
                enc={"y":axis,"x":count}
            else:
                enc={"x":axis,"y":count}
            enc["tooltip"]=[{"field":field,"type":kind,"title":"Group"},count]
            spec.update(mark={"type":"bar","color":"#087f88"},encoding=enc)
            if kind=="temporal":
                spec["mark"]["size"]=3
                enc["color"]={"condition":{"test":"datum.doc_count >= 5","value":"#df562d"},"value":"#087f88"}
        else:
            body["aggs"]={"total":{"filters":{"filters":[{"match_all":{}}]}}}
            spec["data"]["format"]={"property":"aggregations.total.buckets"}
            spec.update(mark={"type":"text","fontSize":54,"color":"#09848c"},
                        encoding={"text":{"field":"doc_count","type":"quantitative"}})
        i=str(len(panels)+1)
        ref="panel_"+i
        uid="auth-lab-"+i
        state={"title":title,"type":"vega","params":{"spec":json.dumps(spec)},"aggs":[]}
        objects.append(("visualization",uid,{"title":title,"visState":json.dumps(state),
                         "uiStateJSON":"{}","kibanaSavedObjectMeta":{"searchSourceJSON":'{"query":{"language":"kuery","query":""},"filter":[]}'}}))
        refs.append({"name":ref,"type":"visualization","id":uid})
        panels.append(dict(panelIndex=i,panelRefName=ref,type="visualization",version="8.17.3",
                           gridData=dict(x=x,y=y,w=w,h=h,i=i),embeddableConfig={}))
    panel("Failed logins | selected period",None,None,None,0,0,12,13)
    panel("Failures per 5 min | orange = 5 or more across all IPs",{"date_histogram":{"field":"@timestamp","fixed_interval":"5m","min_doc_count":0}},"key","temporal",12,0,36,13)
    for n,(title,f) in enumerate([("Top source IPs","source.ip"),("Accounts targeted","user.name"),("Login services","service.name")]):
        panel(title,{"terms":{"field":f,"size":10}},"key","nominal",16*n,13,16,14)
    objects.append(("dashboard","auth-lab",dict(title="Authentication monitoring | SOC",timeRestore=True,
        timeFrom="now-24h",timeTo="now",panelsJSON=json.dumps(panels),optionsJSON='{"useMargins":true}',
        kibanaSavedObjectMeta={"searchSourceJSON":'{"query":{"language":"kuery","query":""},"filter":[]}'})))
    return objects,refs
