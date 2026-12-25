# Incident review 16

This review covers the disruption that customers of the reporting service noticed on the morning of 20 February 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to reporting were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:05 A query against the logging system was saved so others could run it as well.
- 09:07 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:09 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:11 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:14 The group discussed whether to roll back, and decided to keep investigating first.
- 09:15 A query against the logging system was saved so others could run it as well.
- 09:17 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:19 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:21 Product managers were informed and asked whether any launch was planned that day.
- 09:23 A second engineer joined the incident channel and started reading recent logs.
- 09:26 Support was given a short message to send to customers who asked about the problem.
- 09:29 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:32 The group discussed whether to roll back, and decided to keep investigating first.
- 09:34 The team ruled out the load balancer after checking its health checks and logs.
- 09:37 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:40 The team ruled out the load balancer after checking its health checks and logs.
- 09:41 The team ruled out the load balancer after checking its health checks and logs.
- 09:44 A second engineer joined the incident channel and started reading recent logs.
- 09:46 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:49 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:52 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:53 Product managers were informed and asked whether any launch was planned that day.
- 09:54 Engineers took notes in the shared document so the review would be easier later.
- 09:57 An engineer compared the request logs with those from the same hour last week.
- 09:58 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:01 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:03 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:04 The group discussed whether to roll back, and decided to keep investigating first.
- 10:06 A status page update went out telling customers the team was investigating.
- 10:07 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:09 A status page update went out telling customers the team was investigating.
- 10:11 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:13 Engineers took notes in the shared document so the review would be easier later.
- 10:14 Product managers were informed and asked whether any launch was planned that day.
- 10:17 A status page update went out telling customers the team was investigating.
- 10:18 A query against the logging system was saved so others could run it as well.
- 10:21 The group discussed whether to roll back, and decided to keep investigating first.
- 10:24 An engineer compared the request logs with those from the same hour last week.
- 10:26 A second engineer joined the incident channel and started reading recent logs.
- 10:27 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:28 The team ruled out the load balancer after checking its health checks and logs.
- 10:31 A query against the logging system was saved so others could run it as well.
- 10:34 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:36 An engineer compared the request logs with those from the same hour last week.
- 10:38 Engineers took notes in the shared document so the review would be easier later.
- 10:39 An engineer compared the request logs with those from the same hour last week.
- 10:40 Engineers took notes in the shared document so the review would be easier later.
- 10:43 An engineer compared the request logs with those from the same hour last week.
- 10:44 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:47 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:50 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:53 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:54 An engineer compared the request logs with those from the same hour last week.
- 10:56 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:57 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:59 The group discussed whether to roll back, and decided to keep investigating first.
- 11:01 Graphs for memory, network and error rate were shared in the channel for everyone.

- 11:02 An engineer compared the request logs with those from the same hour last week.
- 11:04 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:06 Product managers were informed and asked whether any launch was planned that day.
- 11:09 A query against the logging system was saved so others could run it as well.
- 11:10 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:11 A second engineer joined the incident channel and started reading recent logs.
- 11:12 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:15 Engineers took notes in the shared document so the review would be easier later.
- 11:16 An engineer compared the request logs with those from the same hour last week.
- 11:17 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:18 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:21 Product managers were informed and asked whether any launch was planned that day.
- 11:22 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:24 A second engineer joined the incident channel and started reading recent logs.
- 11:26 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:27 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:30 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:32 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:34 Engineers took notes in the shared document so the review would be easier later.
- 11:36 Product managers were informed and asked whether any launch was planned that day.
- 11:37 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:38 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:41 Product managers were informed and asked whether any launch was planned that day.
- 11:44 A second engineer joined the incident channel and started reading recent logs.
- 11:47 Support was given a short message to send to customers who asked about the problem.
- 11:50 Engineers took notes in the shared document so the review would be easier later.
- 11:52 A status page update went out telling customers the team was investigating.
- 11:55 A query against the logging system was saved so others could run it as well.
- 11:56 A status page update went out telling customers the team was investigating.
- 11:57 The group discussed whether to roll back, and decided to keep investigating first.
- 11:58 The team ruled out the load balancer after checking its health checks and logs.
- 12:01 Engineers took notes in the shared document so the review would be easier later.
- 12:02 An engineer compared the request logs with those from the same hour last week.
- 12:04 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:07 A second engineer joined the incident channel and started reading recent logs.
- 12:08 A second engineer joined the incident channel and started reading recent logs.
- 12:10 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:12 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:14 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:15 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:18 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:20 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:22 Support was given a short message to send to customers who asked about the problem.
- 12:24 Support was given a short message to send to customers who asked about the problem.
- 12:26 The team ruled out the load balancer after checking its health checks and logs.
- 12:28 A status page update went out telling customers the team was investigating.
- 12:29 An engineer compared the request logs with those from the same hour last week.
- 12:31 A status page update went out telling customers the team was investigating.
- 12:34 Product managers were informed and asked whether any launch was planned that day.
- 12:35 An engineer compared the request logs with those from the same hour last week.
- 12:38 An engineer compared the request logs with those from the same hour last week.
- 12:41 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:44 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:45 Support was given a short message to send to customers who asked about the problem.
- 12:47 Support was given a short message to send to customers who asked about the problem.
- 12:48 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:50 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:53 The team ruled out the load balancer after checking its health checks and logs.

## What caused it

The third-party email delivery company we rely on rejected every message because of an incident in their data center. Our systems queued the messages and sent them once the vendor's service came back.

## What we will change

Dashboards will show this signal more clearly. We will add an alert that would have fired earlier. We will rehearse this scenario at the next game day.
