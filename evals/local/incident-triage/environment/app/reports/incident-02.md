# Incident review 02

This review covers the disruption that customers of the login service noticed on the morning of 20 July 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to login were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:12 The team ruled out the load balancer after checking its health checks and logs.
- 09:13 Product managers were informed and asked whether any launch was planned that day.
- 09:16 A second engineer joined the incident channel and started reading recent logs.
- 09:19 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:20 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:23 Support was given a short message to send to customers who asked about the problem.
- 09:24 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:27 A status page update went out telling customers the team was investigating.
- 09:28 An engineer compared the request logs with those from the same hour last week.
- 09:31 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:33 Engineers took notes in the shared document so the review would be easier later.
- 09:36 Support was given a short message to send to customers who asked about the problem.
- 09:37 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:40 A status page update went out telling customers the team was investigating.
- 09:41 A query against the logging system was saved so others could run it as well.
- 09:44 Support was given a short message to send to customers who asked about the problem.
- 09:45 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:48 The group discussed whether to roll back, and decided to keep investigating first.
- 09:49 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:51 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:54 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:55 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:57 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:59 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:01 An engineer compared the request logs with those from the same hour last week.
- 10:03 A query against the logging system was saved so others could run it as well.
- 10:05 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:07 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:09 A status page update went out telling customers the team was investigating.
- 10:11 An engineer compared the request logs with those from the same hour last week.
- 10:12 A status page update went out telling customers the team was investigating.
- 10:15 A query against the logging system was saved so others could run it as well.
- 10:17 The group discussed whether to roll back, and decided to keep investigating first.
- 10:18 The group discussed whether to roll back, and decided to keep investigating first.
- 10:19 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:20 A second engineer joined the incident channel and started reading recent logs.
- 10:22 Product managers were informed and asked whether any launch was planned that day.
- 10:24 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:27 A query against the logging system was saved so others could run it as well.
- 10:30 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:31 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:32 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:35 Product managers were informed and asked whether any launch was planned that day.
- 10:38 A query against the logging system was saved so others could run it as well.
- 10:41 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:42 The team ruled out the load balancer after checking its health checks and logs.
- 10:45 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:48 A query against the logging system was saved so others could run it as well.
- 10:51 Engineers took notes in the shared document so the review would be easier later.
- 10:52 The team ruled out the load balancer after checking its health checks and logs.
- 10:54 The team ruled out the load balancer after checking its health checks and logs.
- 10:56 Product managers were informed and asked whether any launch was planned that day.
- 10:59 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:00 A query against the logging system was saved so others could run it as well.
- 11:02 A second engineer joined the incident channel and started reading recent logs.
- 11:04 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:05 Product managers were informed and asked whether any launch was planned that day.

- 11:06 A query against the logging system was saved so others could run it as well.
- 11:08 Engineers took notes in the shared document so the review would be easier later.
- 11:09 Product managers were informed and asked whether any launch was planned that day.
- 11:12 A second engineer joined the incident channel and started reading recent logs.
- 11:15 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:17 The team ruled out the load balancer after checking its health checks and logs.
- 11:18 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:20 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:22 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:23 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:25 The group discussed whether to roll back, and decided to keep investigating first.
- 11:27 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:28 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:29 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:30 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:31 A second engineer joined the incident channel and started reading recent logs.
- 11:34 A status page update went out telling customers the team was investigating.
- 11:37 Support was given a short message to send to customers who asked about the problem.
- 11:39 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:41 The team ruled out the load balancer after checking its health checks and logs.
- 11:44 Product managers were informed and asked whether any launch was planned that day.
- 11:47 The team ruled out the load balancer after checking its health checks and logs.
- 11:48 Support was given a short message to send to customers who asked about the problem.
- 11:50 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:53 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:56 An engineer compared the request logs with those from the same hour last week.
- 11:58 Product managers were informed and asked whether any launch was planned that day.
- 11:59 Product managers were informed and asked whether any launch was planned that day.
- 12:01 The group discussed whether to roll back, and decided to keep investigating first.
- 12:04 Product managers were informed and asked whether any launch was planned that day.
- 12:06 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:08 The group discussed whether to roll back, and decided to keep investigating first.
- 12:10 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:13 Engineers took notes in the shared document so the review would be easier later.
- 12:15 Support was given a short message to send to customers who asked about the problem.
- 12:16 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:19 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:21 Engineers took notes in the shared document so the review would be easier later.
- 12:22 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:24 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:27 Support was given a short message to send to customers who asked about the problem.
- 12:28 A status page update went out telling customers the team was investigating.
- 12:30 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:33 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:36 A second engineer joined the incident channel and started reading recent logs.
- 12:37 The team ruled out the load balancer after checking its health checks and logs.
- 12:38 A second engineer joined the incident channel and started reading recent logs.
- 12:39 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:42 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:45 Product managers were informed and asked whether any launch was planned that day.
- 12:48 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:49 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:52 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:54 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:56 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:57 A query against the logging system was saved so others could run it as well.
- 12:59 Product managers were informed and asked whether any launch was planned that day.
- 13:00 A query against the logging system was saved so others could run it as well.

## What caused it

Traffic that morning was about four times the usual peak, after a newsletter went out to every customer at once. Every server was at full CPU, and requests queued until they timed out. Adding twelve more machines to the pool brought response times back to normal.

## What we will change

The runbook will get a section on this kind of problem. We will add an alert that would have fired earlier. We will review who can make this kind of change, and how it is checked.
