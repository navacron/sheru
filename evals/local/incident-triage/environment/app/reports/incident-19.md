# Incident review 19

This review covers the disruption that customers of the login service noticed on the morning of 5 November 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to login were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:16 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:19 The group discussed whether to roll back, and decided to keep investigating first.
- 09:20 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:23 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:26 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:27 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:28 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:31 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:34 The team ruled out the load balancer after checking its health checks and logs.
- 09:35 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:37 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:38 Support was given a short message to send to customers who asked about the problem.
- 09:40 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:41 A query against the logging system was saved so others could run it as well.
- 09:42 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:44 Engineers took notes in the shared document so the review would be easier later.
- 09:46 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:47 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:50 The group discussed whether to roll back, and decided to keep investigating first.
- 09:51 Support was given a short message to send to customers who asked about the problem.
- 09:54 A query against the logging system was saved so others could run it as well.
- 09:56 An engineer compared the request logs with those from the same hour last week.
- 09:59 A query against the logging system was saved so others could run it as well.
- 10:02 A query against the logging system was saved so others could run it as well.
- 10:05 The team ruled out the load balancer after checking its health checks and logs.
- 10:07 A second engineer joined the incident channel and started reading recent logs.
- 10:10 The group discussed whether to roll back, and decided to keep investigating first.
- 10:13 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:14 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:17 The group discussed whether to roll back, and decided to keep investigating first.
- 10:19 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:20 A second engineer joined the incident channel and started reading recent logs.
- 10:23 A second engineer joined the incident channel and started reading recent logs.
- 10:24 A query against the logging system was saved so others could run it as well.
- 10:25 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:28 An engineer compared the request logs with those from the same hour last week.
- 10:31 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:34 Product managers were informed and asked whether any launch was planned that day.
- 10:36 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:37 A second engineer joined the incident channel and started reading recent logs.
- 10:40 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:42 An engineer compared the request logs with those from the same hour last week.
- 10:43 A second engineer joined the incident channel and started reading recent logs.
- 10:45 The group discussed whether to roll back, and decided to keep investigating first.
- 10:46 A second engineer joined the incident channel and started reading recent logs.
- 10:47 Product managers were informed and asked whether any launch was planned that day.
- 10:48 A query against the logging system was saved so others could run it as well.
- 10:51 A second engineer joined the incident channel and started reading recent logs.
- 10:53 A status page update went out telling customers the team was investigating.
- 10:55 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:57 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:00 Product managers were informed and asked whether any launch was planned that day.
- 11:03 Support was given a short message to send to customers who asked about the problem.
- 11:05 Product managers were informed and asked whether any launch was planned that day.
- 11:06 The team ruled out the load balancer after checking its health checks and logs.
- 11:08 An engineer compared the request logs with those from the same hour last week.
- 11:09 A status page update went out telling customers the team was investigating.

- 11:10 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:11 The team ruled out the load balancer after checking its health checks and logs.
- 11:14 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:17 Support was given a short message to send to customers who asked about the problem.
- 11:20 The group discussed whether to roll back, and decided to keep investigating first.
- 11:22 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:25 The team ruled out the load balancer after checking its health checks and logs.
- 11:27 Support was given a short message to send to customers who asked about the problem.
- 11:30 A second engineer joined the incident channel and started reading recent logs.
- 11:33 Support was given a short message to send to customers who asked about the problem.
- 11:34 The team ruled out the load balancer after checking its health checks and logs.
- 11:35 An engineer compared the request logs with those from the same hour last week.
- 11:36 A second engineer joined the incident channel and started reading recent logs.
- 11:38 An engineer compared the request logs with those from the same hour last week.
- 11:41 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:44 A query against the logging system was saved so others could run it as well.
- 11:47 Product managers were informed and asked whether any launch was planned that day.
- 11:48 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:50 The group discussed whether to roll back, and decided to keep investigating first.
- 11:51 A query against the logging system was saved so others could run it as well.
- 11:53 Engineers took notes in the shared document so the review would be easier later.
- 11:56 The team ruled out the load balancer after checking its health checks and logs.
- 11:57 A status page update went out telling customers the team was investigating.
- 11:58 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:01 Support was given a short message to send to customers who asked about the problem.
- 12:02 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:05 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:06 The team ruled out the load balancer after checking its health checks and logs.
- 12:07 The group discussed whether to roll back, and decided to keep investigating first.
- 12:10 A query against the logging system was saved so others could run it as well.
- 12:12 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:13 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:14 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:17 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:19 A status page update went out telling customers the team was investigating.
- 12:21 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:22 Support was given a short message to send to customers who asked about the problem.
- 12:23 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:24 A query against the logging system was saved so others could run it as well.
- 12:26 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:28 A second engineer joined the incident channel and started reading recent logs.
- 12:30 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:32 The team ruled out the load balancer after checking its health checks and logs.
- 12:34 The group discussed whether to roll back, and decided to keep investigating first.
- 12:36 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:38 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:39 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:41 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:42 Product managers were informed and asked whether any launch was planned that day.
- 12:45 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:46 A second engineer joined the incident channel and started reading recent logs.
- 12:47 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:50 The group discussed whether to roll back, and decided to keep investigating first.
- 12:52 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:53 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:55 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:58 A query against the logging system was saved so others could run it as well.
- 12:59 Engineers took notes in the shared document so the review would be easier later.

## What caused it

A seasonal sale sent more orders per second than the message queue's workers could keep up with. The backlog grew for two hours. Raising the number of workers from 8 to 32 drained it, and nothing else had to change.

## What we will change

We will add an alert that would have fired earlier. We will review who can make this kind of change, and how it is checked. Dashboards will show this signal more clearly.
