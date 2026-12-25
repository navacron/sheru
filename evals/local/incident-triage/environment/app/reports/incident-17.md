# Incident review 17

This review covers the disruption that customers of the reporting service noticed on the morning of 18 November 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to reporting were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:09 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:11 Engineers took notes in the shared document so the review would be easier later.
- 09:13 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:14 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:16 An engineer compared the request logs with those from the same hour last week.
- 09:18 Product managers were informed and asked whether any launch was planned that day.
- 09:19 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:22 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:24 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:27 A query against the logging system was saved so others could run it as well.
- 09:28 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:31 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:34 The group discussed whether to roll back, and decided to keep investigating first.
- 09:35 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:37 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:39 A second engineer joined the incident channel and started reading recent logs.
- 09:42 Support was given a short message to send to customers who asked about the problem.
- 09:43 A second engineer joined the incident channel and started reading recent logs.
- 09:46 The group discussed whether to roll back, and decided to keep investigating first.
- 09:47 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:48 An engineer compared the request logs with those from the same hour last week.
- 09:51 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:52 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:54 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:57 Engineers took notes in the shared document so the review would be easier later.
- 10:00 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:03 A second engineer joined the incident channel and started reading recent logs.
- 10:05 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:06 A second engineer joined the incident channel and started reading recent logs.
- 10:08 Product managers were informed and asked whether any launch was planned that day.
- 10:11 An engineer compared the request logs with those from the same hour last week.
- 10:12 An engineer compared the request logs with those from the same hour last week.
- 10:15 Engineers took notes in the shared document so the review would be easier later.
- 10:17 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:20 Product managers were informed and asked whether any launch was planned that day.
- 10:21 The group discussed whether to roll back, and decided to keep investigating first.
- 10:24 Engineers took notes in the shared document so the review would be easier later.
- 10:25 An engineer compared the request logs with those from the same hour last week.
- 10:26 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:28 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:29 A query against the logging system was saved so others could run it as well.
- 10:30 Support was given a short message to send to customers who asked about the problem.
- 10:32 Product managers were informed and asked whether any launch was planned that day.
- 10:33 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:35 Product managers were informed and asked whether any launch was planned that day.
- 10:37 Engineers took notes in the shared document so the review would be easier later.
- 10:40 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:42 A second engineer joined the incident channel and started reading recent logs.
- 10:44 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:46 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:49 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:50 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:51 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:52 Product managers were informed and asked whether any launch was planned that day.
- 10:53 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:55 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:57 The team ruled out the load balancer after checking its health checks and logs.

- 10:59 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:01 An engineer compared the request logs with those from the same hour last week.
- 11:04 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:06 Support was given a short message to send to customers who asked about the problem.
- 11:08 The team ruled out the load balancer after checking its health checks and logs.
- 11:10 A second engineer joined the incident channel and started reading recent logs.
- 11:12 The team ruled out the load balancer after checking its health checks and logs.
- 11:15 An engineer compared the request logs with those from the same hour last week.
- 11:16 A second engineer joined the incident channel and started reading recent logs.
- 11:18 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:21 The team ruled out the load balancer after checking its health checks and logs.
- 11:22 The team ruled out the load balancer after checking its health checks and logs.
- 11:25 Product managers were informed and asked whether any launch was planned that day.
- 11:27 Support was given a short message to send to customers who asked about the problem.
- 11:28 The team ruled out the load balancer after checking its health checks and logs.
- 11:31 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:34 Support was given a short message to send to customers who asked about the problem.
- 11:36 The team ruled out the load balancer after checking its health checks and logs.
- 11:39 Support was given a short message to send to customers who asked about the problem.
- 11:41 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:44 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:45 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:47 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:50 Product managers were informed and asked whether any launch was planned that day.
- 11:53 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:54 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:56 A second engineer joined the incident channel and started reading recent logs.
- 11:59 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:02 The group discussed whether to roll back, and decided to keep investigating first.
- 12:05 Support was given a short message to send to customers who asked about the problem.
- 12:08 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:10 A query against the logging system was saved so others could run it as well.
- 12:13 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:15 A query against the logging system was saved so others could run it as well.
- 12:18 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:20 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:22 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:25 A query against the logging system was saved so others could run it as well.
- 12:27 Support was given a short message to send to customers who asked about the problem.
- 12:29 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:30 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:32 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:33 The team ruled out the load balancer after checking its health checks and logs.
- 12:35 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:37 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:38 A status page update went out telling customers the team was investigating.
- 12:40 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:41 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:42 Engineers took notes in the shared document so the review would be easier later.
- 12:45 Support was given a short message to send to customers who asked about the problem.
- 12:46 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:48 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:51 A query against the logging system was saved so others could run it as well.
- 12:53 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:54 Engineers took notes in the shared document so the review would be easier later.
- 12:55 An engineer compared the request logs with those from the same hour last week.
- 12:57 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:59 A query against the logging system was saved so others could run it as well.

## What caused it

The external maps service we call for addresses started timing out after the vendor moved to new servers. Our requests were unchanged, and the vendor fixed it at their end later that day.

## What we will change

We will rehearse this scenario at the next game day. Dashboards will show this signal more clearly. We will review who can make this kind of change, and how it is checked.
