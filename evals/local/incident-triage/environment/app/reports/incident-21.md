# Incident review 21

This review covers the disruption that customers of the login service noticed on the morning of 28 May 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to login were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:06 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:08 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:09 A query against the logging system was saved so others could run it as well.
- 09:12 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:14 The team ruled out the load balancer after checking its health checks and logs.
- 09:16 The group discussed whether to roll back, and decided to keep investigating first.
- 09:19 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:20 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:22 Support was given a short message to send to customers who asked about the problem.
- 09:23 Engineers took notes in the shared document so the review would be easier later.
- 09:26 The team ruled out the load balancer after checking its health checks and logs.
- 09:28 The group discussed whether to roll back, and decided to keep investigating first.
- 09:31 A second engineer joined the incident channel and started reading recent logs.
- 09:32 A second engineer joined the incident channel and started reading recent logs.
- 09:34 A status page update went out telling customers the team was investigating.
- 09:36 Product managers were informed and asked whether any launch was planned that day.
- 09:38 A second engineer joined the incident channel and started reading recent logs.
- 09:39 Support was given a short message to send to customers who asked about the problem.
- 09:41 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:43 The team ruled out the load balancer after checking its health checks and logs.
- 09:44 A status page update went out telling customers the team was investigating.
- 09:47 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:49 A status page update went out telling customers the team was investigating.
- 09:51 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:54 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:57 Product managers were informed and asked whether any launch was planned that day.
- 10:00 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:03 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:04 The team ruled out the load balancer after checking its health checks and logs.
- 10:06 The team ruled out the load balancer after checking its health checks and logs.
- 10:09 The team ruled out the load balancer after checking its health checks and logs.
- 10:10 Support was given a short message to send to customers who asked about the problem.
- 10:13 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:14 Support was given a short message to send to customers who asked about the problem.
- 10:16 The team ruled out the load balancer after checking its health checks and logs.
- 10:17 A second engineer joined the incident channel and started reading recent logs.
- 10:18 The team ruled out the load balancer after checking its health checks and logs.
- 10:20 A second engineer joined the incident channel and started reading recent logs.
- 10:23 A second engineer joined the incident channel and started reading recent logs.
- 10:25 The team ruled out the load balancer after checking its health checks and logs.
- 10:26 Engineers took notes in the shared document so the review would be easier later.
- 10:27 An engineer compared the request logs with those from the same hour last week.
- 10:29 The group discussed whether to roll back, and decided to keep investigating first.
- 10:31 Support was given a short message to send to customers who asked about the problem.
- 10:32 A second engineer joined the incident channel and started reading recent logs.
- 10:34 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:35 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:37 Engineers took notes in the shared document so the review would be easier later.
- 10:39 A second engineer joined the incident channel and started reading recent logs.
- 10:40 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:41 Engineers took notes in the shared document so the review would be easier later.
- 10:44 The group discussed whether to roll back, and decided to keep investigating first.
- 10:47 The group discussed whether to roll back, and decided to keep investigating first.
- 10:50 Engineers took notes in the shared document so the review would be easier later.
- 10:53 The team ruled out the load balancer after checking its health checks and logs.
- 10:56 The group discussed whether to roll back, and decided to keep investigating first.
- 10:59 Graphs for memory, network and error rate were shared in the channel for everyone.

- 11:02 The team ruled out the load balancer after checking its health checks and logs.
- 11:04 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:06 A query against the logging system was saved so others could run it as well.
- 11:09 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:10 Support was given a short message to send to customers who asked about the problem.
- 11:11 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:13 Support was given a short message to send to customers who asked about the problem.
- 11:15 A status page update went out telling customers the team was investigating.
- 11:18 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:21 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:23 Product managers were informed and asked whether any launch was planned that day.
- 11:24 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:25 Product managers were informed and asked whether any launch was planned that day.
- 11:28 A status page update went out telling customers the team was investigating.
- 11:30 A second engineer joined the incident channel and started reading recent logs.
- 11:32 Product managers were informed and asked whether any launch was planned that day.
- 11:33 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:36 The team ruled out the load balancer after checking its health checks and logs.
- 11:38 Engineers took notes in the shared document so the review would be easier later.
- 11:40 Support was given a short message to send to customers who asked about the problem.
- 11:42 Engineers took notes in the shared document so the review would be easier later.
- 11:45 Engineers took notes in the shared document so the review would be easier later.
- 11:47 A query against the logging system was saved so others could run it as well.
- 11:48 Support was given a short message to send to customers who asked about the problem.
- 11:50 Support was given a short message to send to customers who asked about the problem.
- 11:51 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:53 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:56 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:59 A query against the logging system was saved so others could run it as well.
- 12:00 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:03 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:04 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:07 Engineers took notes in the shared document so the review would be easier later.
- 12:09 Engineers took notes in the shared document so the review would be easier later.
- 12:12 The group discussed whether to roll back, and decided to keep investigating first.
- 12:13 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:15 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:16 An engineer compared the request logs with those from the same hour last week.
- 12:17 Product managers were informed and asked whether any launch was planned that day.
- 12:19 The team ruled out the load balancer after checking its health checks and logs.
- 12:21 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:24 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:25 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:28 A status page update went out telling customers the team was investigating.
- 12:29 Product managers were informed and asked whether any launch was planned that day.
- 12:32 A status page update went out telling customers the team was investigating.
- 12:35 A second engineer joined the incident channel and started reading recent logs.
- 12:36 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:38 Product managers were informed and asked whether any launch was planned that day.
- 12:40 A second engineer joined the incident channel and started reading recent logs.
- 12:43 An engineer compared the request logs with those from the same hour last week.
- 12:44 A query against the logging system was saved so others could run it as well.
- 12:45 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:46 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:49 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:51 The team ruled out the load balancer after checking its health checks and logs.
- 12:52 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:54 Graphs for memory, network and error rate were shared in the channel for everyone.

## What caused it

A change merged the day before introduced an off-by-one mistake in the loop that splits orders into pages, so the last item of every page was skipped. Reverting that commit and adding a unit test for the boundary fixed it.

## What we will change

We will review who can make this kind of change, and how it is checked. The runbook will get a section on this kind of problem. We will rehearse this scenario at the next game day.
