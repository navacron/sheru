# Incident review 18

This review covers the disruption that customers of the search service noticed on the morning of 6 July 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to search were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:06 Engineers took notes in the shared document so the review would be easier later.
- 09:07 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:10 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:11 Product managers were informed and asked whether any launch was planned that day.
- 09:13 A query against the logging system was saved so others could run it as well.
- 09:16 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:18 A status page update went out telling customers the team was investigating.
- 09:21 Engineers took notes in the shared document so the review would be easier later.
- 09:23 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:25 Engineers took notes in the shared document so the review would be easier later.
- 09:27 The team ruled out the load balancer after checking its health checks and logs.
- 09:30 The group discussed whether to roll back, and decided to keep investigating first.
- 09:31 A status page update went out telling customers the team was investigating.
- 09:34 Engineers took notes in the shared document so the review would be easier later.
- 09:37 A query against the logging system was saved so others could run it as well.
- 09:39 Engineers took notes in the shared document so the review would be easier later.
- 09:41 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:42 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:45 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:46 Product managers were informed and asked whether any launch was planned that day.
- 09:48 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:50 A second engineer joined the incident channel and started reading recent logs.
- 09:53 An engineer compared the request logs with those from the same hour last week.
- 09:55 The group discussed whether to roll back, and decided to keep investigating first.
- 09:56 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:57 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:58 A status page update went out telling customers the team was investigating.
- 09:59 A query against the logging system was saved so others could run it as well.
- 10:01 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:02 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:05 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:08 The team ruled out the load balancer after checking its health checks and logs.
- 10:10 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:13 Support was given a short message to send to customers who asked about the problem.
- 10:14 A query against the logging system was saved so others could run it as well.
- 10:17 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:18 A second engineer joined the incident channel and started reading recent logs.
- 10:19 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:22 A second engineer joined the incident channel and started reading recent logs.
- 10:23 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:25 The group discussed whether to roll back, and decided to keep investigating first.
- 10:26 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:28 A status page update went out telling customers the team was investigating.
- 10:30 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:31 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:32 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:33 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:36 The team ruled out the load balancer after checking its health checks and logs.
- 10:38 The group discussed whether to roll back, and decided to keep investigating first.
- 10:41 The group discussed whether to roll back, and decided to keep investigating first.
- 10:44 An engineer compared the request logs with those from the same hour last week.
- 10:46 An engineer compared the request logs with those from the same hour last week.
- 10:48 A status page update went out telling customers the team was investigating.
- 10:51 An engineer compared the request logs with those from the same hour last week.
- 10:54 A second engineer joined the incident channel and started reading recent logs.
- 10:55 Engineers took notes in the shared document so the review would be easier later.
- 10:56 The on-call engineer acknowledged the page and opened the main dashboard.

- 10:59 A second engineer joined the incident channel and started reading recent logs.
- 11:00 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:01 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:02 The team ruled out the load balancer after checking its health checks and logs.
- 11:05 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:06 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:08 A query against the logging system was saved so others could run it as well.
- 11:10 Support was given a short message to send to customers who asked about the problem.
- 11:12 The group discussed whether to roll back, and decided to keep investigating first.
- 11:14 A second engineer joined the incident channel and started reading recent logs.
- 11:15 Support was given a short message to send to customers who asked about the problem.
- 11:16 An engineer compared the request logs with those from the same hour last week.
- 11:18 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:21 Engineers took notes in the shared document so the review would be easier later.
- 11:23 The group discussed whether to roll back, and decided to keep investigating first.
- 11:26 Support was given a short message to send to customers who asked about the problem.
- 11:27 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:30 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:32 The group discussed whether to roll back, and decided to keep investigating first.
- 11:33 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:34 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:35 A status page update went out telling customers the team was investigating.
- 11:38 A second engineer joined the incident channel and started reading recent logs.
- 11:40 A query against the logging system was saved so others could run it as well.
- 11:42 The group discussed whether to roll back, and decided to keep investigating first.
- 11:43 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:45 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:46 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:47 Support was given a short message to send to customers who asked about the problem.
- 11:48 A second engineer joined the incident channel and started reading recent logs.
- 11:49 Product managers were informed and asked whether any launch was planned that day.
- 11:50 Engineers took notes in the shared document so the review would be easier later.
- 11:52 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:54 A second engineer joined the incident channel and started reading recent logs.
- 11:55 The group discussed whether to roll back, and decided to keep investigating first.
- 11:56 Product managers were informed and asked whether any launch was planned that day.
- 11:58 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:01 Product managers were informed and asked whether any launch was planned that day.
- 12:02 Engineers took notes in the shared document so the review would be easier later.
- 12:03 A status page update went out telling customers the team was investigating.
- 12:04 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:05 An engineer compared the request logs with those from the same hour last week.
- 12:08 Engineers took notes in the shared document so the review would be easier later.
- 12:09 A second engineer joined the incident channel and started reading recent logs.
- 12:11 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:13 An engineer compared the request logs with those from the same hour last week.
- 12:15 A second engineer joined the incident channel and started reading recent logs.
- 12:16 Support was given a short message to send to customers who asked about the problem.
- 12:18 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:21 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:23 The team ruled out the load balancer after checking its health checks and logs.
- 12:24 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:27 Product managers were informed and asked whether any launch was planned that day.
- 12:30 A second engineer joined the incident channel and started reading recent logs.
- 12:31 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:34 Engineers took notes in the shared document so the review would be easier later.
- 12:36 Product managers were informed and asked whether any launch was planned that day.
- 12:37 The on-call engineer acknowledged the page and opened the main dashboard.

## What caused it

The outside payment provider's API returned errors for 40 minutes; their own status page later confirmed an outage on their side. Our service was healthy throughout and recovered by itself as soon as the provider did.

## What we will change

The runbook will get a section on this kind of problem. We will review who can make this kind of change, and how it is checked. Dashboards will show this signal more clearly.
