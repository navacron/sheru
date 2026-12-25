# Incident review 11

This review covers the disruption that customers of the billing service noticed on the morning of 9 July 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to billing were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:10 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:12 A query against the logging system was saved so others could run it as well.
- 09:13 A status page update went out telling customers the team was investigating.
- 09:14 The team ruled out the load balancer after checking its health checks and logs.
- 09:15 Product managers were informed and asked whether any launch was planned that day.
- 09:18 A query against the logging system was saved so others could run it as well.
- 09:19 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:22 Engineers took notes in the shared document so the review would be easier later.
- 09:25 Support was given a short message to send to customers who asked about the problem.
- 09:26 Engineers took notes in the shared document so the review would be easier later.
- 09:29 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:30 Product managers were informed and asked whether any launch was planned that day.
- 09:31 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:34 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:35 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:36 A status page update went out telling customers the team was investigating.
- 09:37 An engineer compared the request logs with those from the same hour last week.
- 09:40 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:43 A query against the logging system was saved so others could run it as well.
- 09:46 Product managers were informed and asked whether any launch was planned that day.
- 09:49 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:50 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:51 Support was given a short message to send to customers who asked about the problem.
- 09:54 A second engineer joined the incident channel and started reading recent logs.
- 09:57 A status page update went out telling customers the team was investigating.
- 10:00 Product managers were informed and asked whether any launch was planned that day.
- 10:03 An engineer compared the request logs with those from the same hour last week.
- 10:04 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:05 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:06 An engineer compared the request logs with those from the same hour last week.
- 10:09 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:10 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:11 Engineers took notes in the shared document so the review would be easier later.
- 10:14 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:16 The group discussed whether to roll back, and decided to keep investigating first.
- 10:17 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:20 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:23 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:26 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:29 An engineer compared the request logs with those from the same hour last week.
- 10:32 The group discussed whether to roll back, and decided to keep investigating first.
- 10:33 Support was given a short message to send to customers who asked about the problem.
- 10:35 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:38 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:41 A status page update went out telling customers the team was investigating.
- 10:42 A second engineer joined the incident channel and started reading recent logs.
- 10:45 The group discussed whether to roll back, and decided to keep investigating first.
- 10:48 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:51 A second engineer joined the incident channel and started reading recent logs.
- 10:52 A second engineer joined the incident channel and started reading recent logs.
- 10:53 A status page update went out telling customers the team was investigating.
- 10:55 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:56 An engineer compared the request logs with those from the same hour last week.
- 10:57 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:58 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:59 A status page update went out telling customers the team was investigating.
- 11:01 A query against the logging system was saved so others could run it as well.

- 11:04 The team ruled out the load balancer after checking its health checks and logs.
- 11:06 The team ruled out the load balancer after checking its health checks and logs.
- 11:08 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:10 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:11 An engineer compared the request logs with those from the same hour last week.
- 11:13 A query against the logging system was saved so others could run it as well.
- 11:15 The group discussed whether to roll back, and decided to keep investigating first.
- 11:17 The group discussed whether to roll back, and decided to keep investigating first.
- 11:19 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:20 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:23 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:24 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:27 Engineers took notes in the shared document so the review would be easier later.
- 11:28 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:29 Support was given a short message to send to customers who asked about the problem.
- 11:32 An engineer compared the request logs with those from the same hour last week.
- 11:33 Engineers took notes in the shared document so the review would be easier later.
- 11:36 Support was given a short message to send to customers who asked about the problem.
- 11:38 A second engineer joined the incident channel and started reading recent logs.
- 11:41 A second engineer joined the incident channel and started reading recent logs.
- 11:42 A query against the logging system was saved so others could run it as well.
- 11:44 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:45 Product managers were informed and asked whether any launch was planned that day.
- 11:47 A second engineer joined the incident channel and started reading recent logs.
- 11:49 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:52 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:53 The team ruled out the load balancer after checking its health checks and logs.
- 11:56 Product managers were informed and asked whether any launch was planned that day.
- 11:58 A status page update went out telling customers the team was investigating.
- 11:59 A query against the logging system was saved so others could run it as well.
- 12:00 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:02 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:03 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:04 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:05 Support was given a short message to send to customers who asked about the problem.
- 12:08 Support was given a short message to send to customers who asked about the problem.
- 12:09 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:10 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:11 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:12 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:13 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:15 Engineers took notes in the shared document so the review would be easier later.
- 12:16 A second engineer joined the incident channel and started reading recent logs.
- 12:18 A status page update went out telling customers the team was investigating.
- 12:19 The team ruled out the load balancer after checking its health checks and logs.
- 12:22 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:23 A query against the logging system was saved so others could run it as well.
- 12:26 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:28 A second engineer joined the incident channel and started reading recent logs.
- 12:31 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:34 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:35 A status page update went out telling customers the team was investigating.
- 12:37 Engineers took notes in the shared document so the review would be easier later.
- 12:40 A second engineer joined the incident channel and started reading recent logs.
- 12:41 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:42 Engineers took notes in the shared document so the review would be easier later.
- 12:43 Support was given a short message to send to customers who asked about the problem.
- 12:46 Customer support reported a rise in tickets mentioning slow or failed pages.

## What caused it

A change merged the day before introduced an off-by-one mistake in the loop that splits orders into pages, so the last item of every page was skipped. Reverting that commit and adding a unit test for the boundary fixed it.

## What we will change

The runbook will get a section on this kind of problem. We will rehearse this scenario at the next game day. We will review who can make this kind of change, and how it is checked.
