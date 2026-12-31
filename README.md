# Failed login monitoring with ELK

[Read the report](ELK_Monitoring.pdf) · [View the original Kibana screenshots](screenshots/) · [View the proposed multi-cluster architecture](architecture.png)

I used simulated VPN, SSH and portal logs to check whether I could trace a spike in failed logins back to one source. The local test recorded 30 failures among 156 valid events. One IP accounted for 12 of them in 66 seconds.

![Failed logins over 24 hours](screenshots/01-dashboard-overview.webp)
![Source IPs, accounts and services](screenshots/02-dashboard-breakdown.webp)

## Follow one event through the project

1. Docker Compose starts Elasticsearch, Kibana and Logstash 8.17.3. The local lab uses one Elasticsearch node.
2. The Python generator in run.py submits lines to Logstash over HTTP on port 8088. For example, a simulated line might read `2026-12-31T08:00:00Z vpn FAIL user=acct1 ip=203.0.113.42 id=144`.
3. [Logstash](pipeline/logstash.conf) extracts the fields with Grok and sets @timestamp from the input. FAIL becomes failure and OK becomes success. The invalid sample goes to lab-rejects. Its fixed demo ID prevents the readiness probe from increasing the reject count.
4. Elasticsearch stores valid records in lab-auth. The sequence number acts as the document ID so a replay updates the demo records.
5. [The dashboard](dashboard.py) counts failures, groups them into five-minute intervals and ranks source IPs, accounts and services. The five auth-lab JSON files contain individual Vega-Lite panel definitions.
6. [The scheduled rule](rule.json) counts failures per IP in a rolling five-minute window every minute. It checks the top 100 groups. A count of at least five opens an alert. The chart highlights five or more across all IPs in a fixed interval, so the two indicators can differ.
7. [The verification query](check.json) checks the day total and recent IP counts. The script also checks both indices. Full results appear in the report.

## Reproduce the run
## Run on Windows

Use a fresh folder, Docker Desktop running Linux containers (allow about 6 GB RAM), Python 3.10+ and internet for image downloads. Open PowerShell in the folder containing compose.yaml. Run each command separately.

    docker compose version
    py -3 test_demo.py
    py -3 run.py

Use python in place of py -3 if needed. The first run pulls three pinned images. Keep .env with the local Docker volume. The script creates random credentials, starts Elasticsearch, provisions the Kibana and ingestion users, creates mappings, starts Kibana and Logstash, installs the dashboard and rule and submits the sample. Use only this isolated lab. Ports bind to loopback. HTTP is unencrypted and the demo input has no authentication. Never use real credentials or real logs here. The administrator creates the rule for convenience. Use a restricted rule creator and TLS in production.

## Inspect the results

1. Open http://127.0.0.1:5601/app/dashboards#/view/auth-lab and log in as elastic using the ADMIN value in .env. If hidden, open it with notepad .env. Dismiss any welcome screen. Choose Last 24 hours and Refresh. The panels use the time picker and a fixed failure filter. Use Discover for interactive KQL filters.
2. Capture the complete dashboard. Expected immediately after seeding are 30 failures, 12 from 203.0.113.42, and a recent orange burst. A burst crossing a bucket boundary may produce two bars. Hover over the most recent bars. Save dashboard.png.
3. Open Stack Management > Rules (under Alerts and Insights), select Repeated login failures by IP. Capture the rule settings including the group, condition, time window and interval. Save rule.png. Open Alerts or the rule's Alerts tab after one or two checks. Capture the active instance and IP as active-alert.png. No external notifications are configured. If the alert has recovered, run the script again to refresh timestamps. Existing IDs are overwritten. An existing rule is preserved, so verify its settings after manual edits.
4. Use Windows + Shift + S or optionally run these commands before seeding to install the visible browser helper, then run capture.py after seeding.

       py -3 -m pip install playwright
       py -3 -m playwright install chromium
       py -3 capture.py

5. In Discover select lab-auth and try event.outcome: "failure" and source.ip: "203.0.113.42". Add user.name, service.name, source.ip and message. Expect four accounts across three services. In Dev Tools > Console type GET lab-auth/_search and paste check.json on the following lines. Compare hits.total.value, aggregations.recent.ips.buckets and top_ips with the display. GET lab-rejects/_search shows the invalid sample.

## Recovery

Check docker compose ps and docker compose logs --tail 80 es kibana logstash. If memory is exhausted increase Docker memory. If a port is busy stop the conflicting local service or change its host port in both compose.yaml and run.py. If Kibana is still starting wait and rerun. If the script fails during saved object creation, inspect its API error. The saved object format is version specific. Use the pinned images. For manual recreation use Visualize Library > Create visualization > Custom visualization (Vega). Run py -3 export_specs.py and paste each generated panel JSON into a separate visualization. Save all five to one dashboard with Last 24 hours. If rule creation fails, create an Index threshold rule in Stack Management using the settings in ELK_Monitoring.pdf (page 3) and rule.json. If necessary use py -3 seed.py after the index and pipeline are ready. Check rule execution history for errors.

Stop with docker compose down. This retains the Elasticsearch volume. Keep .env private for restart.

## Multi-cluster design

![Corporate and cloud data clusters with a central SOC](architecture.png)

The diagram is a proposed extension. Corporate and cloud sources keep separate local indices. A central cluster searches both sites. Analysts investigate, engineers maintain rules and SOC leads read dashboards. The editable diagram is in architecture.dot.
