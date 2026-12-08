"""Private, repeatable growth review with daily aggregate metrics and read-only adapters."""
from __future__ import annotations
import argparse
import csv
import json
import os
import re
import sqlite3
from collections import defaultdict
from datetime import date, timedelta
from html import escape
from pathlib import Path
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen
from .agent import load_posts, find_post, campaign, ROOT

PRIVATE = ROOT / "marketing-private"
METRICS = {
    "gsc": {"impressions", "clicks"},
    "ga4": {"sessions", "engaged_sessions"},
    "buttondown": {"confirmed_subscribers"},
    "social": {"impressions", "link_clicks"},
    "experiment": {"eligible", "converted"},
}
FIELDS = ("day", "provider", "campaign", "channel", "metric", "value")
LABEL = re.compile(r"^[a-zA-Z0-9_.() /:-]{1,160}$")
def day(s):
    d = date.fromisoformat(s)
    if d.isoformat() != s:
        raise ValueError("Use ISO dates YYYY-MM-DD")
    return d
def integer(v):
    if isinstance(v, bool) or not re.fullmatch(r"[0-9]+(?:\.0+)?", str(v)):
        raise ValueError("Expected nonnegative integral count")
    return int(str(v).split(".")[0])
def normalize(row):
    if set(row) != set(FIELDS):
        raise ValueError("Use exactly these columns (no personal data): " + ",".join(FIELDS))
    d,p,c,h,m,v = (row[k] for k in FIELDS)
    day(d)
    if p not in METRICS or m not in METRICS[p]:
        raise ValueError("Unknown provider or metric")
    if not all(isinstance(x,str) and LABEL.fullmatch(x) for x in (c,h)):
        raise ValueError("Invalid aggregate label")
    return d,p,c,h,m,integer(v)
def connect(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    con = sqlite3.connect(path)
    con.execute("""CREATE TABLE IF NOT EXISTS daily (
        day TEXT, provider TEXT, campaign TEXT, channel TEXT, metric TEXT,
        value INTEGER NOT NULL CHECK(value>=0),
        PRIMARY KEY(day,provider,campaign,channel,metric))""")
    con.execute("""CREATE TABLE IF NOT EXISTS experiments (
        id TEXT PRIMARY KEY, hypothesis TEXT NOT NULL, campaign TEXT NOT NULL,
        starts TEXT NOT NULL, ends TEXT NOT NULL, min_per_arm INTEGER NOT NULL,
        state TEXT NOT NULL, decision TEXT NOT NULL)""")
    return con
def ingest(con, rows):
    normalized = [normalize(r) for r in rows]
    if len({r[:5] for r in normalized}) != len(normalized):
        raise ValueError("Duplicate keys within import: aggregate upstream first")
    with con:
        con.executemany("""INSERT INTO daily VALUES(?,?,?,?,?,?)
            ON CONFLICT(day,provider,campaign,channel,metric)
            DO UPDATE SET value=excluded.value""", normalized)
    return len(normalized)
def read_csv(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if len(reader.fieldnames or []) != len(FIELDS) or set(reader.fieldnames or []) != set(FIELDS):
            raise ValueError("CSV must contain exactly " + ",".join(FIELDS))
        return list(reader)
def row(d,p,c,h,m,v):
    return dict(zip(FIELDS,(d,p,c,h,m,v)))
def get_json(url, token, body):
    if not token:
        raise RuntimeError("Read-only Google access token missing")
    req=Request(url, data=json.dumps(body).encode(), headers={
        "Authorization":"Bearer "+token,"Content-Type":"application/json"}, method="POST")
    with urlopen(req,timeout=45) as resp:
        return json.load(resp)
def slug_campaign(slug):
    return "vemo_"+slug.replace("-","_")
def page_campaign(url, posts):
    path=urlsplit(url).path.rstrip("/")
    # Canonical bilingual routes; never classify an unrelated page as a post.
    if not re.fullmatch(r"/blog/(?:en/)?posts/[a-z0-9-]+",path):
        return None
    slug=path.split("/")[-1]
    return slug_campaign(slug) if slug in {p["slug"] for p in posts} else None
def gsc_rows(site,start,end,token,posts,fetch=get_json):
    day(start); day(end)
    if start>end: raise ValueError("Invalid date range")
    url="https://www.googleapis.com/webmasters/v3/sites/"+quote(site,safe="")+"/searchAnalytics/query"
    totals=defaultdict(int)
    offset=0
    while True:
        response=fetch(url,token,{"startDate":start,"endDate":end,"dimensions":["date","page"],
            "type":"web","dataState":"final","rowLimit":25000,"startRow":offset})
        rows=response.get("rows",[])
        for item in rows:
            d,page=item["keys"]
            c=page_campaign(page,posts)
            if c:
                for m in ("clicks","impressions"):
                    totals[d,c,m]+=integer(item[m])
        if len(rows)<25000: break
        offset+=len(rows)
        if offset>=250000: raise RuntimeError("GSC pagination limit; split date range")
    return [row(d,"gsc",c,"google",m,v) for (d,c,m),v in sorted(totals.items())]
def ga4_rows(prop,start,end,token,posts,fetch=get_json):
    day(start); day(end)
    if start>end or not re.fullmatch(r"\d+",prop): raise ValueError("Invalid date range or GA4 property ID")
    url="https://analyticsdata.googleapis.com/v1beta/properties/"+prop+":runReport"
    allowed={slug_campaign(p["slug"]) for p in posts}
    totals=defaultdict(int)
    offset=0
    while True:
        response=fetch(url,token,{"dateRanges":[{"startDate":start,"endDate":end}],
            "dimensions":[{"name":"date"},{"name":"sessionCampaignName"},{"name":"sessionSource"}],
            "metrics":[{"name":"sessions"},{"name":"engagedSessions"}],
            "limit":"10000","offset":str(offset)})
        if response.get("metadata",{}).get("subjectToThresholding") or response.get("metadata",{}).get("dataLossFromOtherRow"):
            raise RuntimeError("GA4 report thresholded or aggregated into other row; do not import")
        rows=response.get("rows",[])
        for item in rows:
            d,c,h=(x["value"] for x in item["dimensionValues"])
            d=date(int(d[:4]),int(d[4:6]),int(d[6:8])).isoformat()
            if c in allowed:
                for m,x in zip(("sessions","engaged_sessions"),item["metricValues"]):
                    totals[d,c,h,m]+=integer(x["value"])
        offset+=len(rows)
        if offset>=int(response.get("rowCount",offset)): break
        if not rows or offset>=250000: raise RuntimeError("GA4 incomplete pagination")
    return [row(d,"ga4",c,h,m,v) for (d,c,h,m),v in sorted(totals.items())]
def register(con, ident, hypothesis, camp, starts, ends, minimum):
    if not LABEL.fullmatch(ident) or not LABEL.fullmatch(camp) or not hypothesis.strip():
        raise ValueError("Invalid experiment")
    if day(starts)>day(ends) or minimum<1: raise ValueError("Invalid window or sample gate")
    with con:
        con.execute("INSERT INTO experiments VALUES(?,?,?,?,?,?,?,?)",
                    (ident,hypothesis,camp,starts,ends,minimum,"planned",""))
def finish(con, ident, decision):
    if not decision.strip(): raise ValueError("Record human decision and rationale")
    with con:
        cur=con.execute("UPDATE experiments SET state='reviewed',decision=? WHERE id=? AND state='planned'",(decision,ident))
        if cur.rowcount!=1: raise ValueError("Unknown or already reviewed experiment")
def series(con,start,end):
    result=defaultdict(dict)
    for d,p,c,h,m,v in con.execute("SELECT * FROM daily WHERE day BETWEEN ? AND ?",(start,end)):
        result[p,c,h,m][d]=v
    return result
def total_complete(values,start,end):
    expected=(day(end)-day(start)).days+1
    return sum(values.values()) if len(values)==expected else None
def ratio(num,den):
    if num is None or den is None or den==0 or num>den: return None
    return num/den
def review(con,end):
    last=day(end)
    start=(last-timedelta(days=6)).isoformat()
    prev_end=(last-timedelta(days=7)).isoformat()
    prev_start=(last-timedelta(days=13)).isoformat()
    cur,prev=series(con,start,end),series(con,prev_start,prev_end)
    report=[]
    for p,c,h,m in sorted(cur.keys()|prev.keys()):
        cv,pv=cur.get((p,c,h,m),{}),prev.get((p,c,h,m),{})
        n,old=total_complete(cv,start,end),total_complete(pv,prev_start,prev_end)
        report.append({"provider":p,"campaign":c,"channel":h,"metric":m,
            "current":n,"previous":old,"observed_partial":sum(cv.values()),
            "coverage":len(cv),"previous_coverage":len(pv),
            "change":n-old if n is not None and old is not None else None})
    values={(r["provider"],r["campaign"],r["channel"],r["metric"]):r["current"] for r in report}
    decisions=[]
    for p,c,h in sorted({k[:3] for k in values}):
        if p=="gsc":
            imp,click=values.get((p,c,h,"impressions")),values.get((p,c,h,"clicks"))
            ctr=ratio(click,imp)
            if ctr is not None and imp>=100 and ctr<0.02:
                decisions.append({"campaign":c,"action":"Inspect search intent and test title/description",
                    "reason":f"{click}/{imp} search clicks ({ctr:.1%}); 2% is a triage heuristic, not a benchmark"})
        if p=="ga4":
            sess,eng=values.get((p,c,h,"sessions")),values.get((p,c,h,"engaged_sessions"))
            rate=ratio(eng,sess)
            if rate is not None and sess>=50 and rate<0.35:
                decisions.append({"campaign":c,"action":"Review landing page and reader intent",
                    "reason":f"{eng}/{sess} engaged sessions ({rate:.1%}); heuristic only"})
    if not decisions:
        decisions.append({"campaign":"all","action":"Collect or validate data before changing strategy",
                          "reason":"No complete series crossed a configured triage threshold"})
    exp=[]
    for ident,hyp,c,begin,stop,minimum,state,decision in con.execute("SELECT * FROM experiments ORDER BY id"):
        data=series(con,begin,min(stop,end)) if begin<=end else {}
        arms={}
        for arm in ("A","B"):
            counts=[total_complete(data.get(("experiment",ident,arm,m),{}),begin,stop)
                    for m in ("eligible","converted")]
            arms[arm]={"eligible":counts[0],"converted":counts[1],"rate":ratio(counts[1],counts[0])}
        ready=end>=stop and all(a["rate"] is not None and a["eligible"]>=minimum for a in arms.values())
        exp.append({"id":ident,"hypothesis":hyp,"campaign":c,"starts":begin,"ends":stop,
                    "arms":arms,"sample_gate":ready,"state":state,"human_decision":decision,
                    "note":"Descriptive only. Verify randomization, power, missing data and uncertainty before conclusions."})
    return {"window":{"start":start,"end":end,"previous_start":prev_start,"previous_end":prev_end},
            "metrics":report,"recommendations":decisions,"experiments":exp,
            "limitations":["Missing days are unknown, not zero. Import explicit zero rows only when verified.",
              "GSC dates use Pacific time; GA4 uses property time zone. No cross-provider conversion rates.",
              "GSC page rows may be incomplete; GA4 campaign dimensions use session attribution.",
              "Buttondown counts must be confirmed opt-ins; do not export personal records.",
              "No recommendation is executed automatically."]}
def render(result,out):
    out.mkdir(parents=True,exist_ok=True)
    (out/"review.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    w=result["window"]
    lines=[f"# Vemo Growth Review | {w['start']} to {w['end']}","",
           "Seven-day comparison. — means incomplete coverage, not zero.","",
           "| Provider | Campaign | Channel | Metric | Current | Previous | Days covered |",
           "|---|---|---|---|---:|---:|---:|"]
    show=lambda x: "—" if x is None else str(x)
    for r in result["metrics"]:
        lines.append("| "+" | ".join([r["provider"],r["campaign"],r["channel"],r["metric"],
                     show(r["current"]),show(r["previous"]),str(r["coverage"])+"/7"])+" |")
    lines+=["","## Proposed next actions",""]
    for r in result["recommendations"]:
        lines.append(f"- **{r['campaign']}**: {r['action']}. Evidence: {r['reason']}.")
    lines+=["","## Experiments",""]
    for e in result["experiments"]:
        lines.append(f"- {e['id']}: {e['state']}; sample gate={e['sample_gate']}; {e['note']} Decision: {e['human_decision']}")
    lines+=["","## Limitations",""]+["- "+x for x in result["limitations"]]
    (out/"review.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    trs="".join("<tr>"+"".join("<td>"+escape(show(r[k]))+"</td>" for k in
        ("provider","campaign","channel","metric","current","previous","coverage"))+"</tr>" for r in result["metrics"])
    actions="".join("<li><strong>"+escape(r["campaign"])+"</strong> — "+escape(r["action"])+
        "<p>"+escape(r["reason"])+"</p></li>" for r in result["recommendations"])
    html='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vemo Growth Review</title><style>body{font:15px system-ui;margin:0 auto;max-width:1100px;padding:32px;color:#243447;background:#f7f8fa}h1{font-size:32px}section{background:white;padding:24px;border:1px solid #ddd;border-radius:12px;margin:20px 0}table{border-collapse:collapse;width:100%;font-size:13px}td,th{padding:10px;border-bottom:1px solid #ddd;text-align:left}p{color:#526174} .scroll{overflow-x:auto}</style>
<h1>Vemo Growth Review</h1><p>'''+escape(w["start"]+" — "+w["end"])+''' · Private aggregate dashboard · missing data is unknown</p>
<section><h2>Proposed next actions</h2><ul>'''+actions+'''</ul></section>
<section><h2>Observed performance</h2><div class="scroll"><table><thead><tr><th>Provider</th><th>Campaign</th><th>Channel</th><th>Metric</th><th>Current</th><th>Previous</th><th>Days / 7</th></tr></thead><tbody>'''+trs+'''</tbody></table></div></section>
<section><h2>Experiment records</h2><pre style="white-space:pre-wrap">'''+escape(json.dumps(result["experiments"],ensure_ascii=False,indent=2))+'''</pre></section>
<section><h2>Data quality and limitations</h2><ul>'''+ "".join("<li>"+escape(x)+"</li>" for x in result["limitations"])+'''</ul></section></html>'''
    (out/"dashboard.html").write_text(html,encoding="utf-8")
def next_campaign(result,out,posts):
    # Decision -> proposed campaign, never external publication.
    known={slug_campaign(p["slug"]):p["slug"] for p in posts}
    rec=next((r for r in result["recommendations"] if r["campaign"] in known),None)
    if rec is None: return None
    slug=known[rec["campaign"]]
    folder=out/"next-campaign"/slug
    if not folder.exists():
        campaign(posts,slug,out/"next-campaign")
    (folder/"optimization.md").write_text(
        "# Proposed experiment\n\n"+rec["action"]+"\n\nEvidence: "+rec["reason"]+
        "\n\nReview one change at a time. No automatic publication.\n",encoding="utf-8")
    return folder
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,default=PRIVATE/"growth.sqlite")
    sub=p.add_subparsers(dest="cmd",required=True)
    i=sub.add_parser("import"); i.add_argument("csv",type=Path)
    for name in ("gsc","ga4"):
        s=sub.add_parser(name); s.add_argument("--start",required=True); s.add_argument("--end",required=True)
        s.add_argument("--site" if name=="gsc" else "--property",required=True)
    r=sub.add_parser("review"); r.add_argument("--end",default=(date.today()-timedelta(days=3)).isoformat())
    r.add_argument("--out",type=Path,default=PRIVATE/"review")
    e=sub.add_parser("experiment"); e.add_argument("--id",required=True); e.add_argument("--hypothesis",required=True)
    e.add_argument("--campaign",required=True); e.add_argument("--start",required=True); e.add_argument("--end",required=True)
    e.add_argument("--min-per-arm",type=int,required=True)
    f=sub.add_parser("decision"); f.add_argument("--id",required=True); f.add_argument("--reason",required=True)
    args=p.parse_args(argv)
    con=connect(args.db)
    try:
        if args.cmd=="import": print("Imported aggregate rows:",ingest(con,read_csv(args.csv)))
        elif args.cmd in ("gsc","ga4"):
            token=os.getenv("GOOGLE_ACCESS_TOKEN","")
            rows=(gsc_rows(args.site,args.start,args.end,token,load_posts()) if args.cmd=="gsc" else
                  ga4_rows(args.property,args.start,args.end,token,load_posts()))
            print("Imported aggregate rows:",ingest(con,rows))
        elif args.cmd=="experiment":
            register(con,args.id,args.hypothesis,args.campaign,args.start,args.end,args.min_per_arm)
        elif args.cmd=="decision": finish(con,args.id,args.reason)
        else:
            result=review(con,args.end)
            render(result,args.out)
            next_campaign(result,args.out,load_posts())
            print(args.out/"dashboard.html")
    finally: con.close()
    return 0
if __name__=="__main__": raise SystemExit(main())
