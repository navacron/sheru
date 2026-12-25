# Incident review 08

This review covers the disruption that customers of the login service noticed on the morning of 25 June 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to login were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:04 Support was given a short message to send to customers who asked about the problem.
- 09:07 A second engineer joined the incident channel and started reading recent logs.
- 09:10 A query against the logging system was saved so others could run it as well.
- 09:13 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:15 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:18 The group discussed whether to roll back, and decided to keep investigating first.
- 09:21 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:22 Engineers took notes in the shared document so the review would be easier later.
- 09:25 A status page update went out telling customers the team was investigating.
- 09:26 A status page update went out telling customers the team was investigating.
- 09:28 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:29 A status page update went out telling customers the team was investigating.
- 09:32 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:35 An engineer compared the request logs with those from the same hour last week.
- 09:37 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:40 The group discussed whether to roll back, and decided to keep investigating first.
- 09:42 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:45 Support was given a short message to send to customers who asked about the problem.
- 09:48 The team ruled out the load balancer after checking its health checks and logs.
- 09:50 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:52 The group discussed whether to roll back, and decided to keep investigating first.
- 09:55 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:57 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:58 The group discussed whether to roll back, and decided to keep investigating first.
- 10:01 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:02 Support was given a short message to send to customers who asked about the problem.
- 10:03 The team ruled out the load balancer after checking its health checks and logs.
- 10:06 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:09 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:12 Support was given a short message to send to customers who asked about the problem.
- 10:15 A second engineer joined the incident channel and started reading recent logs.
- 10:18 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:20 Product managers were informed and asked whether any launch was planned that day.
- 10:22 The team ruled out the load balancer after checking its health checks and logs.
- 10:24 The team ruled out the load balancer after checking its health checks and logs.
- 10:26 Product managers were informed and asked whether any launch was planned that day.
- 10:27 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:29 A query against the logging system was saved so others could run it as well.
- 10:32 An engineer compared the request logs with those from the same hour last week.
- 10:35 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:38 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:40 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:42 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:45 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:47 A query against the logging system was saved so others could run it as well.
- 10:49 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:51 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:53 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:56 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:59 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:02 A status page update went out telling customers the team was investigating.
- 11:03 A second engineer joined the incident channel and started reading recent logs.
- 11:05 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:07 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:09 Support was given a short message to send to customers who asked about the problem.
- 11:12 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:13 The team checked whether any alarms had fired in neighbouring systems; none had.

- 11:14 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:15 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:16 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:19 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:22 A status page update went out telling customers the team was investigating.
- 11:24 A second engineer joined the incident channel and started reading recent logs.
- 11:27 The team ruled out the load balancer after checking its health checks and logs.
- 11:30 A status page update went out telling customers the team was investigating.
- 11:33 The team ruled out the load balancer after checking its health checks and logs.
- 11:34 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:35 A second engineer joined the incident channel and started reading recent logs.
- 11:37 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:38 Engineers took notes in the shared document so the review would be easier later.
- 11:39 Support was given a short message to send to customers who asked about the problem.
- 11:40 A query against the logging system was saved so others could run it as well.
- 11:41 The team ruled out the load balancer after checking its health checks and logs.
- 11:44 Engineers took notes in the shared document so the review would be easier later.
- 11:46 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:47 An engineer compared the request logs with those from the same hour last week.
- 11:50 Engineers took notes in the shared document so the review would be easier later.
- 11:51 A query against the logging system was saved so others could run it as well.
- 11:53 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:55 A status page update went out telling customers the team was investigating.
- 11:58 The group discussed whether to roll back, and decided to keep investigating first.
- 12:00 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:01 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:03 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:05 Product managers were informed and asked whether any launch was planned that day.
- 12:08 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:11 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:14 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:15 An engineer compared the request logs with those from the same hour last week.
- 12:18 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:20 An engineer compared the request logs with those from the same hour last week.
- 12:23 Product managers were informed and asked whether any launch was planned that day.
- 12:24 A query against the logging system was saved so others could run it as well.
- 12:25 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:26 A query against the logging system was saved so others could run it as well.
- 12:27 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:28 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:31 An engineer compared the request logs with those from the same hour last week.
- 12:34 The team ruled out the load balancer after checking its health checks and logs.
- 12:35 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:37 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:40 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:41 Support was given a short message to send to customers who asked about the problem.
- 12:42 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:44 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:45 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:47 A second engineer joined the incident channel and started reading recent logs.
- 12:48 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:51 Product managers were informed and asked whether any launch was planned that day.
- 12:52 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:55 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:56 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:58 A second engineer joined the incident channel and started reading recent logs.
- 13:00 A status page update went out telling customers the team was investigating.
- 13:03 A second engineer joined the incident channel and started reading recent logs.

## What caused it

A seasonal sale sent more orders per second than the message queue's workers could keep up with. The backlog grew for two hours. Raising the number of workers from 8 to 32 drained it, and nothing else had to change.

## What we will change

We will add an alert that would have fired earlier. The runbook will get a section on this kind of problem. Dashboards will show this signal more clearly.
