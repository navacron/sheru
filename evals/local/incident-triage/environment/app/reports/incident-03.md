# Incident review 03

This review covers the disruption that customers of the reporting service noticed on the morning of 26 May 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to reporting were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:05 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:06 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:09 An engineer compared the request logs with those from the same hour last week.
- 09:11 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:13 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:16 The team ruled out the load balancer after checking its health checks and logs.
- 09:17 The group discussed whether to roll back, and decided to keep investigating first.
- 09:18 A status page update went out telling customers the team was investigating.
- 09:19 Product managers were informed and asked whether any launch was planned that day.
- 09:22 The group discussed whether to roll back, and decided to keep investigating first.
- 09:24 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:27 A status page update went out telling customers the team was investigating.
- 09:30 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:31 Product managers were informed and asked whether any launch was planned that day.
- 09:32 Product managers were informed and asked whether any launch was planned that day.
- 09:33 An engineer compared the request logs with those from the same hour last week.
- 09:34 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:37 A status page update went out telling customers the team was investigating.
- 09:38 Support was given a short message to send to customers who asked about the problem.
- 09:41 Support was given a short message to send to customers who asked about the problem.
- 09:43 Engineers took notes in the shared document so the review would be easier later.
- 09:45 A query against the logging system was saved so others could run it as well.
- 09:46 A status page update went out telling customers the team was investigating.
- 09:48 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:49 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:51 An engineer compared the request logs with those from the same hour last week.
- 09:54 An engineer compared the request logs with those from the same hour last week.
- 09:57 A query against the logging system was saved so others could run it as well.
- 09:59 Support was given a short message to send to customers who asked about the problem.
- 10:02 The team ruled out the load balancer after checking its health checks and logs.
- 10:04 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:05 Product managers were informed and asked whether any launch was planned that day.
- 10:07 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:09 Support was given a short message to send to customers who asked about the problem.
- 10:10 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:13 Engineers took notes in the shared document so the review would be easier later.
- 10:15 A query against the logging system was saved so others could run it as well.
- 10:16 Product managers were informed and asked whether any launch was planned that day.
- 10:17 A second engineer joined the incident channel and started reading recent logs.
- 10:19 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:22 Engineers took notes in the shared document so the review would be easier later.
- 10:24 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:27 Engineers took notes in the shared document so the review would be easier later.
- 10:28 Support was given a short message to send to customers who asked about the problem.
- 10:29 A status page update went out telling customers the team was investigating.
- 10:30 The group discussed whether to roll back, and decided to keep investigating first.
- 10:33 The team ruled out the load balancer after checking its health checks and logs.
- 10:35 The team ruled out the load balancer after checking its health checks and logs.
- 10:36 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:38 A status page update went out telling customers the team was investigating.
- 10:41 A query against the logging system was saved so others could run it as well.
- 10:44 Product managers were informed and asked whether any launch was planned that day.
- 10:45 A status page update went out telling customers the team was investigating.
- 10:46 A second engineer joined the incident channel and started reading recent logs.
- 10:47 Engineers took notes in the shared document so the review would be easier later.
- 10:49 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:52 Someone suggested restarting the service, and the group agreed to wait for more data.

- 10:54 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:57 The team ruled out the load balancer after checking its health checks and logs.
- 11:00 A query against the logging system was saved so others could run it as well.
- 11:01 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:03 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:06 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:08 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:10 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:13 Product managers were informed and asked whether any launch was planned that day.
- 11:14 The group discussed whether to roll back, and decided to keep investigating first.
- 11:17 Product managers were informed and asked whether any launch was planned that day.
- 11:19 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:21 A query against the logging system was saved so others could run it as well.
- 11:24 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:27 A status page update went out telling customers the team was investigating.
- 11:28 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:30 A status page update went out telling customers the team was investigating.
- 11:31 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:32 Support was given a short message to send to customers who asked about the problem.
- 11:33 A status page update went out telling customers the team was investigating.
- 11:36 Support was given a short message to send to customers who asked about the problem.
- 11:39 Product managers were informed and asked whether any launch was planned that day.
- 11:40 The group discussed whether to roll back, and decided to keep investigating first.
- 11:42 A second engineer joined the incident channel and started reading recent logs.
- 11:44 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:45 A status page update went out telling customers the team was investigating.
- 11:46 The team ruled out the load balancer after checking its health checks and logs.
- 11:49 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:50 A second engineer joined the incident channel and started reading recent logs.
- 11:52 An engineer compared the request logs with those from the same hour last week.
- 11:53 The group discussed whether to roll back, and decided to keep investigating first.
- 11:56 A second engineer joined the incident channel and started reading recent logs.
- 11:58 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:01 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:04 A second engineer joined the incident channel and started reading recent logs.
- 12:06 An engineer compared the request logs with those from the same hour last week.
- 12:08 A second engineer joined the incident channel and started reading recent logs.
- 12:11 A status page update went out telling customers the team was investigating.
- 12:12 The group discussed whether to roll back, and decided to keep investigating first.
- 12:14 Product managers were informed and asked whether any launch was planned that day.
- 12:16 Support was given a short message to send to customers who asked about the problem.
- 12:19 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:20 A second engineer joined the incident channel and started reading recent logs.
- 12:21 A query against the logging system was saved so others could run it as well.
- 12:23 A query against the logging system was saved so others could run it as well.
- 12:25 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:28 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:29 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:31 A status page update went out telling customers the team was investigating.
- 12:34 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:36 Support was given a short message to send to customers who asked about the problem.
- 12:39 Product managers were informed and asked whether any launch was planned that day.
- 12:41 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:43 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:44 A query against the logging system was saved so others could run it as well.
- 12:46 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:49 Support was given a short message to send to customers who asked about the problem.
- 12:51 A query against the logging system was saved so others could run it as well.

## What caused it

The disk on the primary database filled up completely: it had been growing by a few percent a week, and nobody had added space. Writes failed once it was full. Attaching a larger volume fixed it, with no change to the program or its settings.

## What we will change

Dashboards will show this signal more clearly. We will rehearse this scenario at the next game day. We will add an alert that would have fired earlier.
