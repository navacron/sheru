# Incident review 09

This review covers the disruption that customers of the inventory service noticed on the morning of 6 March 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to inventory were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:05 A status page update went out telling customers the team was investigating.
- 09:07 Product managers were informed and asked whether any launch was planned that day.
- 09:08 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:10 The team ruled out the load balancer after checking its health checks and logs.
- 09:13 An engineer compared the request logs with those from the same hour last week.
- 09:15 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:16 A query against the logging system was saved so others could run it as well.
- 09:17 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:19 A second engineer joined the incident channel and started reading recent logs.
- 09:22 The team ruled out the load balancer after checking its health checks and logs.
- 09:23 The team ruled out the load balancer after checking its health checks and logs.
- 09:25 A query against the logging system was saved so others could run it as well.
- 09:28 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:31 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:32 Engineers took notes in the shared document so the review would be easier later.
- 09:34 An engineer compared the request logs with those from the same hour last week.
- 09:37 Support was given a short message to send to customers who asked about the problem.
- 09:38 Support was given a short message to send to customers who asked about the problem.
- 09:40 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:42 An engineer compared the request logs with those from the same hour last week.
- 09:44 Support was given a short message to send to customers who asked about the problem.
- 09:47 A second engineer joined the incident channel and started reading recent logs.
- 09:48 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:49 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:52 The group discussed whether to roll back, and decided to keep investigating first.
- 09:54 A second engineer joined the incident channel and started reading recent logs.
- 09:56 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:58 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:59 Engineers took notes in the shared document so the review would be easier later.
- 10:00 Support was given a short message to send to customers who asked about the problem.
- 10:01 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:03 A second engineer joined the incident channel and started reading recent logs.
- 10:04 Product managers were informed and asked whether any launch was planned that day.
- 10:05 Support was given a short message to send to customers who asked about the problem.
- 10:08 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:09 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:10 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:13 The group discussed whether to roll back, and decided to keep investigating first.
- 10:15 A second engineer joined the incident channel and started reading recent logs.
- 10:17 An engineer compared the request logs with those from the same hour last week.
- 10:20 The group discussed whether to roll back, and decided to keep investigating first.
- 10:22 Product managers were informed and asked whether any launch was planned that day.
- 10:24 A status page update went out telling customers the team was investigating.
- 10:27 The team ruled out the load balancer after checking its health checks and logs.
- 10:28 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:30 The group discussed whether to roll back, and decided to keep investigating first.
- 10:33 The team ruled out the load balancer after checking its health checks and logs.
- 10:36 An engineer compared the request logs with those from the same hour last week.
- 10:39 An engineer compared the request logs with those from the same hour last week.
- 10:42 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:43 Product managers were informed and asked whether any launch was planned that day.
- 10:46 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:48 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:51 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:54 Product managers were informed and asked whether any launch was planned that day.
- 10:57 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:59 A status page update went out telling customers the team was investigating.

- 11:00 Product managers were informed and asked whether any launch was planned that day.
- 11:03 Support was given a short message to send to customers who asked about the problem.
- 11:04 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:06 Support was given a short message to send to customers who asked about the problem.
- 11:09 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:12 The team ruled out the load balancer after checking its health checks and logs.
- 11:13 An engineer compared the request logs with those from the same hour last week.
- 11:14 The group discussed whether to roll back, and decided to keep investigating first.
- 11:17 An engineer compared the request logs with those from the same hour last week.
- 11:19 A second engineer joined the incident channel and started reading recent logs.
- 11:22 Support was given a short message to send to customers who asked about the problem.
- 11:25 The group discussed whether to roll back, and decided to keep investigating first.
- 11:27 A second engineer joined the incident channel and started reading recent logs.
- 11:29 A second engineer joined the incident channel and started reading recent logs.
- 11:30 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:31 Product managers were informed and asked whether any launch was planned that day.
- 11:32 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:33 An engineer compared the request logs with those from the same hour last week.
- 11:36 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:37 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:40 A status page update went out telling customers the team was investigating.
- 11:42 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:43 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:46 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:47 Engineers took notes in the shared document so the review would be easier later.
- 11:50 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:51 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:53 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:55 The group discussed whether to roll back, and decided to keep investigating first.
- 11:57 A status page update went out telling customers the team was investigating.
- 11:59 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:00 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:02 The group discussed whether to roll back, and decided to keep investigating first.
- 12:04 The group discussed whether to roll back, and decided to keep investigating first.
- 12:05 The team ruled out the load balancer after checking its health checks and logs.
- 12:08 Engineers took notes in the shared document so the review would be easier later.
- 12:11 The team ruled out the load balancer after checking its health checks and logs.
- 12:14 An engineer compared the request logs with those from the same hour last week.
- 12:16 A query against the logging system was saved so others could run it as well.
- 12:18 Engineers took notes in the shared document so the review would be easier later.
- 12:19 Engineers took notes in the shared document so the review would be easier later.
- 12:22 The group discussed whether to roll back, and decided to keep investigating first.
- 12:24 A status page update went out telling customers the team was investigating.
- 12:25 The group discussed whether to roll back, and decided to keep investigating first.
- 12:26 Engineers took notes in the shared document so the review would be easier later.
- 12:28 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:29 An engineer compared the request logs with those from the same hour last week.
- 12:30 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:33 A query against the logging system was saved so others could run it as well.
- 12:34 Support was given a short message to send to customers who asked about the problem.
- 12:36 The team ruled out the load balancer after checking its health checks and logs.
- 12:38 An engineer compared the request logs with those from the same hour last week.
- 12:40 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:42 The group discussed whether to roll back, and decided to keep investigating first.
- 12:45 Support was given a short message to send to customers who asked about the problem.
- 12:47 Engineers took notes in the shared document so the review would be easier later.
- 12:48 Product managers were informed and asked whether any launch was planned that day.
- 12:49 Someone suggested restarting the service, and the group agreed to wait for more data.

## What caused it

Someone had set the connection timeout to 5 milliseconds instead of 5 seconds while editing the environment variables for the new region. The code was identical to the day before. Correcting the variable and restarting the pods resolved it.

## What we will change

We will review who can make this kind of change, and how it is checked. We will add an alert that would have fired earlier. The runbook will get a section on this kind of problem.
