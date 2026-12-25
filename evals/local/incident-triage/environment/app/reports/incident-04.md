# Incident review 04

This review covers the disruption that customers of the billing service noticed on the morning of 24 August 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to billing were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:21 Engineers took notes in the shared document so the review would be easier later.
- 09:22 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:24 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:25 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:27 The group discussed whether to roll back, and decided to keep investigating first.
- 09:29 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:30 A status page update went out telling customers the team was investigating.
- 09:33 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:34 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:35 A status page update went out telling customers the team was investigating.
- 09:36 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:38 The team ruled out the load balancer after checking its health checks and logs.
- 09:40 Product managers were informed and asked whether any launch was planned that day.
- 09:42 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:43 A status page update went out telling customers the team was investigating.
- 09:46 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:49 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:51 A second engineer joined the incident channel and started reading recent logs.
- 09:54 A query against the logging system was saved so others could run it as well.
- 09:56 Support was given a short message to send to customers who asked about the problem.
- 09:59 The group discussed whether to roll back, and decided to keep investigating first.
- 10:02 The group discussed whether to roll back, and decided to keep investigating first.
- 10:05 A query against the logging system was saved so others could run it as well.
- 10:08 A status page update went out telling customers the team was investigating.
- 10:09 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:11 Product managers were informed and asked whether any launch was planned that day.
- 10:13 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:15 Engineers took notes in the shared document so the review would be easier later.
- 10:16 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:18 A status page update went out telling customers the team was investigating.
- 10:21 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:22 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:25 Product managers were informed and asked whether any launch was planned that day.
- 10:28 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:30 The group discussed whether to roll back, and decided to keep investigating first.
- 10:32 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:33 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:34 Product managers were informed and asked whether any launch was planned that day.
- 10:35 Product managers were informed and asked whether any launch was planned that day.
- 10:37 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:38 A query against the logging system was saved so others could run it as well.
- 10:39 A query against the logging system was saved so others could run it as well.
- 10:41 A status page update went out telling customers the team was investigating.
- 10:43 The team ruled out the load balancer after checking its health checks and logs.
- 10:46 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:47 A status page update went out telling customers the team was investigating.
- 10:50 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:53 A query against the logging system was saved so others could run it as well.
- 10:54 A second engineer joined the incident channel and started reading recent logs.
- 10:55 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:56 An engineer compared the request logs with those from the same hour last week.
- 10:57 The team ruled out the load balancer after checking its health checks and logs.
- 11:00 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:03 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:04 The team ruled out the load balancer after checking its health checks and logs.
- 11:06 Engineers took notes in the shared document so the review would be easier later.
- 11:09 Product managers were informed and asked whether any launch was planned that day.

- 11:12 A status page update went out telling customers the team was investigating.
- 11:13 A second engineer joined the incident channel and started reading recent logs.
- 11:14 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:16 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:17 A status page update went out telling customers the team was investigating.
- 11:20 A status page update went out telling customers the team was investigating.
- 11:21 Support was given a short message to send to customers who asked about the problem.
- 11:23 Product managers were informed and asked whether any launch was planned that day.
- 11:26 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:28 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:30 The team ruled out the load balancer after checking its health checks and logs.
- 11:32 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:34 Support was given a short message to send to customers who asked about the problem.
- 11:36 The group discussed whether to roll back, and decided to keep investigating first.
- 11:38 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:41 An engineer compared the request logs with those from the same hour last week.
- 11:42 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:44 A query against the logging system was saved so others could run it as well.
- 11:46 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:48 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:50 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:53 The group discussed whether to roll back, and decided to keep investigating first.
- 11:56 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:58 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:01 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:03 The group discussed whether to roll back, and decided to keep investigating first.
- 12:04 Engineers took notes in the shared document so the review would be easier later.
- 12:07 Product managers were informed and asked whether any launch was planned that day.
- 12:10 A status page update went out telling customers the team was investigating.
- 12:13 A status page update went out telling customers the team was investigating.
- 12:15 An engineer compared the request logs with those from the same hour last week.
- 12:18 A second engineer joined the incident channel and started reading recent logs.
- 12:21 A status page update went out telling customers the team was investigating.
- 12:24 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:26 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:29 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:31 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:32 A status page update went out telling customers the team was investigating.
- 12:33 A query against the logging system was saved so others could run it as well.
- 12:35 The group discussed whether to roll back, and decided to keep investigating first.
- 12:38 A status page update went out telling customers the team was investigating.
- 12:40 Product managers were informed and asked whether any launch was planned that day.
- 12:41 Support was given a short message to send to customers who asked about the problem.
- 12:44 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:45 An engineer compared the request logs with those from the same hour last week.
- 12:46 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:48 A status page update went out telling customers the team was investigating.
- 12:51 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:54 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:56 A query against the logging system was saved so others could run it as well.
- 12:59 An engineer compared the request logs with those from the same hour last week.
- 13:00 A status page update went out telling customers the team was investigating.
- 13:03 The group discussed whether to roll back, and decided to keep investigating first.
- 13:05 Graphs for memory, network and error rate were shared in the channel for everyone.
- 13:08 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 13:11 The team ruled out the load balancer after checking its health checks and logs.
- 13:14 A status page update went out telling customers the team was investigating.
- 13:15 Customer support reported a rise in tickets mentioning slow or failed pages.

## What caused it

A feature flag had been switched on for all customers instead of the 1% intended, through a typo in the rollout percentage in the flag dashboard. Setting the percentage back to 1 stopped the errors immediately; no program change was needed.

## What we will change

We will rehearse this scenario at the next game day. The runbook will get a section on this kind of problem. We will review who can make this kind of change, and how it is checked.
