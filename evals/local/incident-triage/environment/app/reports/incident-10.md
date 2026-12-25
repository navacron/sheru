# Incident review 10

This review covers the disruption that customers of the reporting service noticed on the morning of 11 December 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to reporting were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:14 A second engineer joined the incident channel and started reading recent logs.
- 09:17 Product managers were informed and asked whether any launch was planned that day.
- 09:19 A second engineer joined the incident channel and started reading recent logs.
- 09:22 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:25 The group discussed whether to roll back, and decided to keep investigating first.
- 09:26 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:28 A query against the logging system was saved so others could run it as well.
- 09:31 Support was given a short message to send to customers who asked about the problem.
- 09:33 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:35 The team ruled out the load balancer after checking its health checks and logs.
- 09:38 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:39 Product managers were informed and asked whether any launch was planned that day.
- 09:41 Support was given a short message to send to customers who asked about the problem.
- 09:42 The team ruled out the load balancer after checking its health checks and logs.
- 09:44 A query against the logging system was saved so others could run it as well.
- 09:46 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:48 A status page update went out telling customers the team was investigating.
- 09:51 Engineers took notes in the shared document so the review would be easier later.
- 09:52 A query against the logging system was saved so others could run it as well.
- 09:55 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:57 A query against the logging system was saved so others could run it as well.
- 09:59 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:00 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:02 A second engineer joined the incident channel and started reading recent logs.
- 10:05 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:07 A query against the logging system was saved so others could run it as well.
- 10:10 Engineers took notes in the shared document so the review would be easier later.
- 10:11 Engineers took notes in the shared document so the review would be easier later.
- 10:14 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:15 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:16 Engineers took notes in the shared document so the review would be easier later.
- 10:17 Product managers were informed and asked whether any launch was planned that day.
- 10:19 Product managers were informed and asked whether any launch was planned that day.
- 10:20 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:21 An engineer compared the request logs with those from the same hour last week.
- 10:22 A query against the logging system was saved so others could run it as well.
- 10:23 The team ruled out the load balancer after checking its health checks and logs.
- 10:24 An engineer compared the request logs with those from the same hour last week.
- 10:25 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:28 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:30 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:31 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:33 An engineer compared the request logs with those from the same hour last week.
- 10:34 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:35 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:38 A status page update went out telling customers the team was investigating.
- 10:40 An engineer compared the request logs with those from the same hour last week.
- 10:43 A status page update went out telling customers the team was investigating.
- 10:46 A query against the logging system was saved so others could run it as well.
- 10:47 Support was given a short message to send to customers who asked about the problem.
- 10:49 Engineers took notes in the shared document so the review would be easier later.
- 10:51 The group discussed whether to roll back, and decided to keep investigating first.
- 10:52 Support was given a short message to send to customers who asked about the problem.
- 10:53 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:55 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:57 A second engineer joined the incident channel and started reading recent logs.
- 10:58 The on-call engineer acknowledged the page and opened the main dashboard.

- 10:59 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:00 A status page update went out telling customers the team was investigating.
- 11:01 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:02 The group discussed whether to roll back, and decided to keep investigating first.
- 11:04 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:07 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:08 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:10 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:12 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:14 A second engineer joined the incident channel and started reading recent logs.
- 11:16 An engineer compared the request logs with those from the same hour last week.
- 11:17 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:19 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:22 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:23 A second engineer joined the incident channel and started reading recent logs.
- 11:24 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:26 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:29 Engineers took notes in the shared document so the review would be easier later.
- 11:30 A query against the logging system was saved so others could run it as well.
- 11:31 A query against the logging system was saved so others could run it as well.
- 11:34 The group discussed whether to roll back, and decided to keep investigating first.
- 11:36 An engineer compared the request logs with those from the same hour last week.
- 11:37 The group discussed whether to roll back, and decided to keep investigating first.
- 11:39 A query against the logging system was saved so others could run it as well.
- 11:41 The team ruled out the load balancer after checking its health checks and logs.
- 11:44 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:47 Engineers took notes in the shared document so the review would be easier later.
- 11:50 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:51 The team ruled out the load balancer after checking its health checks and logs.
- 11:54 A second engineer joined the incident channel and started reading recent logs.
- 11:57 Support was given a short message to send to customers who asked about the problem.
- 11:58 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:00 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:01 An engineer compared the request logs with those from the same hour last week.
- 12:04 The group discussed whether to roll back, and decided to keep investigating first.
- 12:05 A status page update went out telling customers the team was investigating.
- 12:07 A second engineer joined the incident channel and started reading recent logs.
- 12:09 A status page update went out telling customers the team was investigating.
- 12:10 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:13 The group discussed whether to roll back, and decided to keep investigating first.
- 12:16 The team ruled out the load balancer after checking its health checks and logs.
- 12:17 Support was given a short message to send to customers who asked about the problem.
- 12:19 An engineer compared the request logs with those from the same hour last week.
- 12:20 Product managers were informed and asked whether any launch was planned that day.
- 12:22 An engineer compared the request logs with those from the same hour last week.
- 12:24 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:26 A status page update went out telling customers the team was investigating.
- 12:28 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:30 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:31 The group discussed whether to roll back, and decided to keep investigating first.
- 12:33 A second engineer joined the incident channel and started reading recent logs.
- 12:35 An engineer compared the request logs with those from the same hour last week.
- 12:37 A query against the logging system was saved so others could run it as well.
- 12:40 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:42 The team ruled out the load balancer after checking its health checks and logs.
- 12:44 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:46 A status page update went out telling customers the team was investigating.
- 12:49 A second engineer joined the incident channel and started reading recent logs.

## What caused it

A deploy the previous evening had changed a single value in the service's settings file: the database host pointed at the staging cluster instead of production. Nothing in the program itself had changed. Restoring the previous value of that one line in the settings ended the problem within a minute.

## What we will change

We will review who can make this kind of change, and how it is checked. We will add an alert that would have fired earlier. The runbook will get a section on this kind of problem.
