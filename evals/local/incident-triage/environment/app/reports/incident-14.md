# Incident review 14

This review covers the disruption that customers of the inventory service noticed on the morning of 24 July 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to inventory were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:06 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:09 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:11 A query against the logging system was saved so others could run it as well.
- 09:13 A second engineer joined the incident channel and started reading recent logs.
- 09:16 A query against the logging system was saved so others could run it as well.
- 09:18 Engineers took notes in the shared document so the review would be easier later.
- 09:19 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:20 Product managers were informed and asked whether any launch was planned that day.
- 09:22 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:23 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:25 An engineer compared the request logs with those from the same hour last week.
- 09:27 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:29 The team ruled out the load balancer after checking its health checks and logs.
- 09:32 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:33 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:36 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:39 The team ruled out the load balancer after checking its health checks and logs.
- 09:42 Product managers were informed and asked whether any launch was planned that day.
- 09:43 Product managers were informed and asked whether any launch was planned that day.
- 09:45 Product managers were informed and asked whether any launch was planned that day.
- 09:46 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:47 An engineer compared the request logs with those from the same hour last week.
- 09:50 Support was given a short message to send to customers who asked about the problem.
- 09:51 Support was given a short message to send to customers who asked about the problem.
- 09:53 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:56 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:58 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:00 An engineer compared the request logs with those from the same hour last week.
- 10:02 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:03 Product managers were informed and asked whether any launch was planned that day.
- 10:06 A status page update went out telling customers the team was investigating.
- 10:09 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:12 The team ruled out the load balancer after checking its health checks and logs.
- 10:13 A status page update went out telling customers the team was investigating.
- 10:14 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:17 A query against the logging system was saved so others could run it as well.
- 10:20 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:21 A status page update went out telling customers the team was investigating.
- 10:23 The group discussed whether to roll back, and decided to keep investigating first.
- 10:24 Support was given a short message to send to customers who asked about the problem.
- 10:25 Product managers were informed and asked whether any launch was planned that day.
- 10:28 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:29 Support was given a short message to send to customers who asked about the problem.
- 10:31 The team ruled out the load balancer after checking its health checks and logs.
- 10:34 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:36 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:37 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:38 The group discussed whether to roll back, and decided to keep investigating first.
- 10:41 Product managers were informed and asked whether any launch was planned that day.
- 10:43 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:46 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:47 A status page update went out telling customers the team was investigating.
- 10:48 Engineers took notes in the shared document so the review would be easier later.
- 10:50 Support was given a short message to send to customers who asked about the problem.
- 10:52 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:54 A status page update went out telling customers the team was investigating.
- 10:55 Support was given a short message to send to customers who asked about the problem.

- 10:57 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:00 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:03 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:05 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:06 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:07 Support was given a short message to send to customers who asked about the problem.
- 11:08 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:11 The group discussed whether to roll back, and decided to keep investigating first.
- 11:13 A status page update went out telling customers the team was investigating.
- 11:15 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:18 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:21 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:22 Product managers were informed and asked whether any launch was planned that day.
- 11:24 Support was given a short message to send to customers who asked about the problem.
- 11:27 An engineer compared the request logs with those from the same hour last week.
- 11:30 A query against the logging system was saved so others could run it as well.
- 11:33 An engineer compared the request logs with those from the same hour last week.
- 11:36 A second engineer joined the incident channel and started reading recent logs.
- 11:38 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:41 A status page update went out telling customers the team was investigating.
- 11:43 A status page update went out telling customers the team was investigating.
- 11:45 The team ruled out the load balancer after checking its health checks and logs.
- 11:48 The team ruled out the load balancer after checking its health checks and logs.
- 11:50 A query against the logging system was saved so others could run it as well.
- 11:53 A second engineer joined the incident channel and started reading recent logs.
- 11:55 The team ruled out the load balancer after checking its health checks and logs.
- 11:57 A status page update went out telling customers the team was investigating.
- 12:00 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:02 An engineer compared the request logs with those from the same hour last week.
- 12:04 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:06 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:09 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:11 A query against the logging system was saved so others could run it as well.
- 12:13 Product managers were informed and asked whether any launch was planned that day.
- 12:16 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:19 Support was given a short message to send to customers who asked about the problem.
- 12:22 Engineers took notes in the shared document so the review would be easier later.
- 12:25 Support was given a short message to send to customers who asked about the problem.
- 12:28 Engineers took notes in the shared document so the review would be easier later.
- 12:31 Product managers were informed and asked whether any launch was planned that day.
- 12:33 An engineer compared the request logs with those from the same hour last week.
- 12:34 A status page update went out telling customers the team was investigating.
- 12:37 Engineers took notes in the shared document so the review would be easier later.
- 12:39 A status page update went out telling customers the team was investigating.
- 12:41 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:42 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:43 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:45 Support was given a short message to send to customers who asked about the problem.
- 12:48 An engineer compared the request logs with those from the same hour last week.
- 12:49 An engineer compared the request logs with those from the same hour last week.
- 12:51 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:54 Support was given a short message to send to customers who asked about the problem.
- 12:55 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:58 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:59 The group discussed whether to roll back, and decided to keep investigating first.
- 13:00 Customer support reported a rise in tickets mentioning slow or failed pages.
- 13:01 A second engineer joined the incident channel and started reading recent logs.
- 13:04 A second engineer joined the incident channel and started reading recent logs.

## What caused it

The third-party email delivery company we rely on rejected every message because of an incident in their data center. Our systems queued the messages and sent them once the vendor's service came back.

## What we will change

The runbook will get a section on this kind of problem. We will rehearse this scenario at the next game day. We will review who can make this kind of change, and how it is checked.
