# Incident review 06

This review covers the disruption that customers of the login service noticed on the morning of 24 July 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to login were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:04 An engineer compared the request logs with those from the same hour last week.
- 09:05 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:06 The group discussed whether to roll back, and decided to keep investigating first.
- 09:09 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:11 A query against the logging system was saved so others could run it as well.
- 09:13 The group discussed whether to roll back, and decided to keep investigating first.
- 09:16 The team ruled out the load balancer after checking its health checks and logs.
- 09:17 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:20 The group discussed whether to roll back, and decided to keep investigating first.
- 09:23 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:26 A second engineer joined the incident channel and started reading recent logs.
- 09:29 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:30 The team ruled out the load balancer after checking its health checks and logs.
- 09:31 A status page update went out telling customers the team was investigating.
- 09:32 An engineer compared the request logs with those from the same hour last week.
- 09:34 A query against the logging system was saved so others could run it as well.
- 09:35 A query against the logging system was saved so others could run it as well.
- 09:36 A query against the logging system was saved so others could run it as well.
- 09:38 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:39 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:40 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:42 A query against the logging system was saved so others could run it as well.
- 09:43 A status page update went out telling customers the team was investigating.
- 09:45 Support was given a short message to send to customers who asked about the problem.
- 09:47 A second engineer joined the incident channel and started reading recent logs.
- 09:49 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:50 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:53 The group discussed whether to roll back, and decided to keep investigating first.
- 09:56 A query against the logging system was saved so others could run it as well.
- 09:59 A status page update went out telling customers the team was investigating.
- 10:00 Support was given a short message to send to customers who asked about the problem.
- 10:02 A status page update went out telling customers the team was investigating.
- 10:05 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:07 Support was given a short message to send to customers who asked about the problem.
- 10:10 An engineer compared the request logs with those from the same hour last week.
- 10:13 Product managers were informed and asked whether any launch was planned that day.
- 10:14 Support was given a short message to send to customers who asked about the problem.
- 10:15 Product managers were informed and asked whether any launch was planned that day.
- 10:18 An engineer compared the request logs with those from the same hour last week.
- 10:19 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:20 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:23 A second engineer joined the incident channel and started reading recent logs.
- 10:25 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:26 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:29 Product managers were informed and asked whether any launch was planned that day.
- 10:30 An engineer compared the request logs with those from the same hour last week.
- 10:32 A second engineer joined the incident channel and started reading recent logs.
- 10:35 Engineers took notes in the shared document so the review would be easier later.
- 10:38 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:41 Product managers were informed and asked whether any launch was planned that day.
- 10:44 The team ruled out the load balancer after checking its health checks and logs.
- 10:47 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:49 The group discussed whether to roll back, and decided to keep investigating first.
- 10:50 A status page update went out telling customers the team was investigating.
- 10:52 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:55 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:57 A second engineer joined the incident channel and started reading recent logs.

- 10:58 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:59 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:01 A status page update went out telling customers the team was investigating.
- 11:02 An engineer compared the request logs with those from the same hour last week.
- 11:05 The team ruled out the load balancer after checking its health checks and logs.
- 11:06 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:07 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:10 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:13 A query against the logging system was saved so others could run it as well.
- 11:15 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:17 Product managers were informed and asked whether any launch was planned that day.
- 11:20 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:22 A second engineer joined the incident channel and started reading recent logs.
- 11:23 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:24 Engineers took notes in the shared document so the review would be easier later.
- 11:25 The team ruled out the load balancer after checking its health checks and logs.
- 11:28 A query against the logging system was saved so others could run it as well.
- 11:29 The group discussed whether to roll back, and decided to keep investigating first.
- 11:31 The group discussed whether to roll back, and decided to keep investigating first.
- 11:34 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:37 A query against the logging system was saved so others could run it as well.
- 11:39 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:41 A status page update went out telling customers the team was investigating.
- 11:42 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:43 The group discussed whether to roll back, and decided to keep investigating first.
- 11:45 A second engineer joined the incident channel and started reading recent logs.
- 11:48 An engineer compared the request logs with those from the same hour last week.
- 11:51 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:54 The team ruled out the load balancer after checking its health checks and logs.
- 11:56 A status page update went out telling customers the team was investigating.
- 11:58 A second engineer joined the incident channel and started reading recent logs.
- 12:01 Product managers were informed and asked whether any launch was planned that day.
- 12:04 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:07 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:08 A second engineer joined the incident channel and started reading recent logs.
- 12:10 Support was given a short message to send to customers who asked about the problem.
- 12:11 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:14 Product managers were informed and asked whether any launch was planned that day.
- 12:17 Product managers were informed and asked whether any launch was planned that day.
- 12:20 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:22 Engineers took notes in the shared document so the review would be easier later.
- 12:25 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:26 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:29 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:32 An engineer compared the request logs with those from the same hour last week.
- 12:35 A second engineer joined the incident channel and started reading recent logs.
- 12:36 Product managers were informed and asked whether any launch was planned that day.
- 12:38 A query against the logging system was saved so others could run it as well.
- 12:39 The team ruled out the load balancer after checking its health checks and logs.
- 12:42 Support was given a short message to send to customers who asked about the problem.
- 12:45 An engineer compared the request logs with those from the same hour last week.
- 12:46 A second engineer joined the incident channel and started reading recent logs.
- 12:47 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:50 A status page update went out telling customers the team was investigating.
- 12:52 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:54 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:55 An engineer compared the request logs with those from the same hour last week.
- 12:58 Someone suggested restarting the service, and the group agreed to wait for more data.

## What caused it

A change merged the day before introduced an off-by-one mistake in the loop that splits orders into pages, so the last item of every page was skipped. Reverting that commit and adding a unit test for the boundary fixed it.

## What we will change

Dashboards will show this signal more clearly. We will add an alert that would have fired earlier. The runbook will get a section on this kind of problem.
