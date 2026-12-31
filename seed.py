from run import logs,send,datetime,timezone
for row in logs(datetime.now(timezone.utc)):
    send(row)
print("Demo submitted. Verify counts in Kibana.")
