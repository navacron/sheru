# Incident review 01

This review covers the disruption that customers of the inventory service noticed on the morning of 13 April 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to inventory were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:10 Support was given a short message to send to customers who asked about the problem.
- 09:12 A query against the logging system was saved so others could run it as well.
- 09:14 Engineers took notes in the shared document so the review would be easier later.
- 09:17 Product managers were informed and asked whether any launch was planned that day.
- 09:18 Engineers took notes in the shared document so the review would be easier later.
- 09:20 A second engineer joined the incident channel and started reading recent logs.
- 09:23 A status page update went out telling customers the team was investigating.
- 09:25 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:27 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:30 Engineers took notes in the shared document so the review would be easier later.
- 09:33 The team ruled out the load balancer after checking its health checks and logs.
- 09:35 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:38 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:40 An engineer compared the request logs with those from the same hour last week.
- 09:42 A second engineer joined the incident channel and started reading recent logs.
- 09:44 Support was given a short message to send to customers who asked about the problem.
- 09:47 A status page update went out telling customers the team was investigating.
- 09:49 The group discussed whether to roll back, and decided to keep investigating first.
- 09:50 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:53 A query against the logging system was saved so others could run it as well.
- 09:56 Support was given a short message to send to customers who asked about the problem.
- 09:58 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:01 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:03 The team ruled out the load balancer after checking its health checks and logs.
- 10:05 A status page update went out telling customers the team was investigating.
- 10:08 A query against the logging system was saved so others could run it as well.
- 10:09 The team ruled out the load balancer after checking its health checks and logs.
- 10:10 A query against the logging system was saved so others could run it as well.
- 10:11 The group discussed whether to roll back, and decided to keep investigating first.
- 10:12 Engineers took notes in the shared document so the review would be easier later.
- 10:15 Support was given a short message to send to customers who asked about the problem.
- 10:18 A second engineer joined the incident channel and started reading recent logs.
- 10:21 The team ruled out the load balancer after checking its health checks and logs.
- 10:23 An engineer compared the request logs with those from the same hour last week.
- 10:24 An engineer compared the request logs with those from the same hour last week.
- 10:25 The group discussed whether to roll back, and decided to keep investigating first.
- 10:26 Product managers were informed and asked whether any launch was planned that day.
- 10:29 An engineer compared the request logs with those from the same hour last week.
- 10:32 An engineer compared the request logs with those from the same hour last week.
- 10:35 Support was given a short message to send to customers who asked about the problem.
- 10:38 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:41 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:44 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:47 A query against the logging system was saved so others could run it as well.
- 10:50 A status page update went out telling customers the team was investigating.
- 10:53 An engineer compared the request logs with those from the same hour last week.
- 10:55 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:56 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:58 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:59 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:02 Support was given a short message to send to customers who asked about the problem.
- 11:05 An engineer compared the request logs with those from the same hour last week.
- 11:08 Support was given a short message to send to customers who asked about the problem.
- 11:10 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:11 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:14 An engineer compared the request logs with those from the same hour last week.
- 11:16 A status page update went out telling customers the team was investigating.

- 11:18 A query against the logging system was saved so others could run it as well.
- 11:20 A status page update went out telling customers the team was investigating.
- 11:23 Support was given a short message to send to customers who asked about the problem.
- 11:24 The group discussed whether to roll back, and decided to keep investigating first.
- 11:26 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:28 Support was given a short message to send to customers who asked about the problem.
- 11:29 An engineer compared the request logs with those from the same hour last week.
- 11:32 Engineers took notes in the shared document so the review would be easier later.
- 11:35 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:37 Support was given a short message to send to customers who asked about the problem.
- 11:38 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:41 An engineer compared the request logs with those from the same hour last week.
- 11:42 Product managers were informed and asked whether any launch was planned that day.
- 11:44 Support was given a short message to send to customers who asked about the problem.
- 11:46 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:47 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:50 The group discussed whether to roll back, and decided to keep investigating first.
- 11:52 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:54 Support was given a short message to send to customers who asked about the problem.
- 11:55 A second engineer joined the incident channel and started reading recent logs.
- 11:56 An engineer compared the request logs with those from the same hour last week.
- 11:59 A status page update went out telling customers the team was investigating.
- 12:00 The team ruled out the load balancer after checking its health checks and logs.
- 12:01 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:02 The team ruled out the load balancer after checking its health checks and logs.
- 12:03 A query against the logging system was saved so others could run it as well.
- 12:06 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:09 A query against the logging system was saved so others could run it as well.
- 12:12 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:13 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:15 Product managers were informed and asked whether any launch was planned that day.
- 12:18 The team ruled out the load balancer after checking its health checks and logs.
- 12:20 Engineers took notes in the shared document so the review would be easier later.
- 12:23 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:26 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:28 The team ruled out the load balancer after checking its health checks and logs.
- 12:29 The team ruled out the load balancer after checking its health checks and logs.
- 12:32 A status page update went out telling customers the team was investigating.
- 12:34 A second engineer joined the incident channel and started reading recent logs.
- 12:36 Product managers were informed and asked whether any launch was planned that day.
- 12:37 Support was given a short message to send to customers who asked about the problem.
- 12:38 A query against the logging system was saved so others could run it as well.
- 12:41 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:44 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:46 A query against the logging system was saved so others could run it as well.
- 12:47 A status page update went out telling customers the team was investigating.
- 12:48 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:49 A second engineer joined the incident channel and started reading recent logs.
- 12:51 Support was given a short message to send to customers who asked about the problem.
- 12:52 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:54 Product managers were informed and asked whether any launch was planned that day.
- 12:56 Support was given a short message to send to customers who asked about the problem.
- 12:57 The on-call engineer acknowledged the page and opened the main dashboard.
- 13:00 An engineer compared the request logs with those from the same hour last week.
- 13:02 Product managers were informed and asked whether any launch was planned that day.
- 13:04 An engineer compared the request logs with those from the same hour last week.
- 13:06 Support was given a short message to send to customers who asked about the problem.
- 13:07 An engineer compared the request logs with those from the same hour last week.

## What caused it

Someone had set the connection timeout to 5 milliseconds instead of 5 seconds while editing the environment variables for the new region. The code was identical to the day before. Correcting the variable and restarting the pods resolved it.

## What we will change

We will rehearse this scenario at the next game day. The runbook will get a section on this kind of problem. We will add an alert that would have fired earlier.
