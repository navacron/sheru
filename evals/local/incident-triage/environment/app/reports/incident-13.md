# Incident review 13

This review covers the disruption that customers of the inventory service noticed on the morning of 3 March 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to inventory were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:20 The team ruled out the load balancer after checking its health checks and logs.
- 09:21 A query against the logging system was saved so others could run it as well.
- 09:22 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:23 A second engineer joined the incident channel and started reading recent logs.
- 09:24 Engineers took notes in the shared document so the review would be easier later.
- 09:26 Engineers took notes in the shared document so the review would be easier later.
- 09:28 A status page update went out telling customers the team was investigating.
- 09:30 The team ruled out the load balancer after checking its health checks and logs.
- 09:31 Support was given a short message to send to customers who asked about the problem.
- 09:32 An engineer compared the request logs with those from the same hour last week.
- 09:33 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:36 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:37 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:40 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:43 Support was given a short message to send to customers who asked about the problem.
- 09:45 A second engineer joined the incident channel and started reading recent logs.
- 09:47 Product managers were informed and asked whether any launch was planned that day.
- 09:48 Support was given a short message to send to customers who asked about the problem.
- 09:51 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:54 Engineers took notes in the shared document so the review would be easier later.
- 09:57 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:58 The team ruled out the load balancer after checking its health checks and logs.
- 09:59 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:01 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:02 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:04 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:06 The team ruled out the load balancer after checking its health checks and logs.
- 10:09 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:11 A second engineer joined the incident channel and started reading recent logs.
- 10:13 Engineers took notes in the shared document so the review would be easier later.
- 10:15 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:17 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:18 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:19 Engineers took notes in the shared document so the review would be easier later.
- 10:21 Support was given a short message to send to customers who asked about the problem.
- 10:24 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:26 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:27 A second engineer joined the incident channel and started reading recent logs.
- 10:29 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:32 A query against the logging system was saved so others could run it as well.
- 10:34 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:35 The group discussed whether to roll back, and decided to keep investigating first.
- 10:38 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:40 The group discussed whether to roll back, and decided to keep investigating first.
- 10:43 A status page update went out telling customers the team was investigating.
- 10:45 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:48 A query against the logging system was saved so others could run it as well.
- 10:49 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:51 Product managers were informed and asked whether any launch was planned that day.
- 10:53 Engineers took notes in the shared document so the review would be easier later.
- 10:56 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:57 Support was given a short message to send to customers who asked about the problem.
- 10:59 A status page update went out telling customers the team was investigating.
- 11:00 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:01 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:02 A second engineer joined the incident channel and started reading recent logs.
- 11:04 The incident lead asked for a summary every fifteen minutes until it was resolved.

- 11:05 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:08 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:11 Engineers took notes in the shared document so the review would be easier later.
- 11:12 Support was given a short message to send to customers who asked about the problem.
- 11:14 A status page update went out telling customers the team was investigating.
- 11:17 Support was given a short message to send to customers who asked about the problem.
- 11:18 The team ruled out the load balancer after checking its health checks and logs.
- 11:20 The group discussed whether to roll back, and decided to keep investigating first.
- 11:23 A query against the logging system was saved so others could run it as well.
- 11:26 Support was given a short message to send to customers who asked about the problem.
- 11:29 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:30 Support was given a short message to send to customers who asked about the problem.
- 11:31 A second engineer joined the incident channel and started reading recent logs.
- 11:32 A second engineer joined the incident channel and started reading recent logs.
- 11:35 Engineers took notes in the shared document so the review would be easier later.
- 11:37 Engineers took notes in the shared document so the review would be easier later.
- 11:39 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:41 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:42 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:43 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:45 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:48 Product managers were informed and asked whether any launch was planned that day.
- 11:49 The team ruled out the load balancer after checking its health checks and logs.
- 11:52 Product managers were informed and asked whether any launch was planned that day.
- 11:53 A query against the logging system was saved so others could run it as well.
- 11:54 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:57 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:59 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:02 The group discussed whether to roll back, and decided to keep investigating first.
- 12:05 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:08 The team ruled out the load balancer after checking its health checks and logs.
- 12:09 Product managers were informed and asked whether any launch was planned that day.
- 12:10 A status page update went out telling customers the team was investigating.
- 12:13 A status page update went out telling customers the team was investigating.
- 12:16 The group discussed whether to roll back, and decided to keep investigating first.
- 12:19 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:21 The team ruled out the load balancer after checking its health checks and logs.
- 12:24 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:25 Support was given a short message to send to customers who asked about the problem.
- 12:26 A query against the logging system was saved so others could run it as well.
- 12:28 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:29 An engineer compared the request logs with those from the same hour last week.
- 12:32 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:33 Product managers were informed and asked whether any launch was planned that day.
- 12:35 Product managers were informed and asked whether any launch was planned that day.
- 12:38 A query against the logging system was saved so others could run it as well.
- 12:40 The team ruled out the load balancer after checking its health checks and logs.
- 12:42 The group discussed whether to roll back, and decided to keep investigating first.
- 12:43 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:46 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:48 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:50 An engineer compared the request logs with those from the same hour last week.
- 12:52 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:55 A status page update went out telling customers the team was investigating.
- 12:56 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:59 Someone suggested restarting the service, and the group agreed to wait for more data.
- 13:02 A status page update went out telling customers the team was investigating.
- 13:03 Engineers took notes in the shared document so the review would be easier later.

## What caused it

The disk on the primary database filled up completely: it had been growing by a few percent a week, and nobody had added space. Writes failed once it was full. Attaching a larger volume fixed it, with no change to the program or its settings.

## What we will change

We will review who can make this kind of change, and how it is checked. We will rehearse this scenario at the next game day. Dashboards will show this signal more clearly.
