# Incident review 23

This review covers the disruption that customers of the billing service noticed on the morning of 3 August 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to billing were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:19 An engineer compared the request logs with those from the same hour last week.
- 09:20 Support was given a short message to send to customers who asked about the problem.
- 09:22 A query against the logging system was saved so others could run it as well.
- 09:23 The group discussed whether to roll back, and decided to keep investigating first.
- 09:26 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:29 The group discussed whether to roll back, and decided to keep investigating first.
- 09:32 Engineers took notes in the shared document so the review would be easier later.
- 09:35 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:38 Product managers were informed and asked whether any launch was planned that day.
- 09:41 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:43 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:44 Product managers were informed and asked whether any launch was planned that day.
- 09:46 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:47 Engineers took notes in the shared document so the review would be easier later.
- 09:49 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:51 An engineer compared the request logs with those from the same hour last week.
- 09:53 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:55 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:58 A second engineer joined the incident channel and started reading recent logs.
- 10:01 Engineers took notes in the shared document so the review would be easier later.
- 10:03 Support was given a short message to send to customers who asked about the problem.
- 10:04 An engineer compared the request logs with those from the same hour last week.
- 10:05 The team ruled out the load balancer after checking its health checks and logs.
- 10:06 The team ruled out the load balancer after checking its health checks and logs.
- 10:07 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:10 A second engineer joined the incident channel and started reading recent logs.
- 10:11 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:12 An engineer compared the request logs with those from the same hour last week.
- 10:13 A query against the logging system was saved so others could run it as well.
- 10:16 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:19 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:21 The group discussed whether to roll back, and decided to keep investigating first.
- 10:23 The group discussed whether to roll back, and decided to keep investigating first.
- 10:26 An engineer compared the request logs with those from the same hour last week.
- 10:27 The team ruled out the load balancer after checking its health checks and logs.
- 10:29 Product managers were informed and asked whether any launch was planned that day.
- 10:31 A status page update went out telling customers the team was investigating.
- 10:32 A second engineer joined the incident channel and started reading recent logs.
- 10:34 The team ruled out the load balancer after checking its health checks and logs.
- 10:37 Engineers took notes in the shared document so the review would be easier later.
- 10:40 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:41 The team ruled out the load balancer after checking its health checks and logs.
- 10:42 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:45 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:46 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:48 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:50 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:51 A status page update went out telling customers the team was investigating.
- 10:53 Product managers were informed and asked whether any launch was planned that day.
- 10:56 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:58 The team ruled out the load balancer after checking its health checks and logs.
- 10:59 A status page update went out telling customers the team was investigating.
- 11:02 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:04 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:05 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:06 A query against the logging system was saved so others could run it as well.
- 11:07 An engineer compared the request logs with those from the same hour last week.

- 11:10 A query against the logging system was saved so others could run it as well.
- 11:12 The team ruled out the load balancer after checking its health checks and logs.
- 11:13 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:14 An engineer compared the request logs with those from the same hour last week.
- 11:15 A second engineer joined the incident channel and started reading recent logs.
- 11:16 An engineer compared the request logs with those from the same hour last week.
- 11:18 Engineers took notes in the shared document so the review would be easier later.
- 11:21 The group discussed whether to roll back, and decided to keep investigating first.
- 11:23 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:25 A query against the logging system was saved so others could run it as well.
- 11:27 A second engineer joined the incident channel and started reading recent logs.
- 11:28 Engineers took notes in the shared document so the review would be easier later.
- 11:29 The team ruled out the load balancer after checking its health checks and logs.
- 11:30 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:33 An engineer compared the request logs with those from the same hour last week.
- 11:36 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:39 A second engineer joined the incident channel and started reading recent logs.
- 11:41 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:43 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:44 A status page update went out telling customers the team was investigating.
- 11:46 The group discussed whether to roll back, and decided to keep investigating first.
- 11:47 Support was given a short message to send to customers who asked about the problem.
- 11:49 A query against the logging system was saved so others could run it as well.
- 11:51 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:54 Engineers took notes in the shared document so the review would be easier later.
- 11:57 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:58 Engineers took notes in the shared document so the review would be easier later.
- 12:01 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:04 Support was given a short message to send to customers who asked about the problem.
- 12:07 Support was given a short message to send to customers who asked about the problem.
- 12:08 Engineers took notes in the shared document so the review would be easier later.
- 12:09 A query against the logging system was saved so others could run it as well.
- 12:12 Product managers were informed and asked whether any launch was planned that day.
- 12:13 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:14 Support was given a short message to send to customers who asked about the problem.
- 12:17 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:19 Support was given a short message to send to customers who asked about the problem.
- 12:21 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:22 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:24 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:27 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:29 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:31 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:32 A query against the logging system was saved so others could run it as well.
- 12:33 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:34 Engineers took notes in the shared document so the review would be easier later.
- 12:36 Product managers were informed and asked whether any launch was planned that day.
- 12:37 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:40 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:41 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:44 A second engineer joined the incident channel and started reading recent logs.
- 12:46 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:48 A query against the logging system was saved so others could run it as well.
- 12:50 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:51 The group discussed whether to roll back, and decided to keep investigating first.
- 12:54 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:57 A status page update went out telling customers the team was investigating.
- 12:58 The team checked whether any alarms had fired in neighbouring systems; none had.

## What caused it

A seasonal sale sent more orders per second than the message queue's workers could keep up with. The backlog grew for two hours. Raising the number of workers from 8 to 32 drained it, and nothing else had to change.

## What we will change

The runbook will get a section on this kind of problem. We will rehearse this scenario at the next game day. Dashboards will show this signal more clearly.
