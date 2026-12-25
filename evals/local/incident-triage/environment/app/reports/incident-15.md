# Incident review 15

This review covers the disruption that customers of the checkout service noticed on the morning of 25 April 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to checkout were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:12 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:13 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:16 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:18 The group discussed whether to roll back, and decided to keep investigating first.
- 09:20 An engineer compared the request logs with those from the same hour last week.
- 09:23 A query against the logging system was saved so others could run it as well.
- 09:25 Engineers took notes in the shared document so the review would be easier later.
- 09:27 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:29 The team ruled out the load balancer after checking its health checks and logs.
- 09:30 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:31 The group discussed whether to roll back, and decided to keep investigating first.
- 09:33 The team ruled out the load balancer after checking its health checks and logs.
- 09:36 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:39 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:42 Engineers took notes in the shared document so the review would be easier later.
- 09:45 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:46 An engineer compared the request logs with those from the same hour last week.
- 09:47 An engineer compared the request logs with those from the same hour last week.
- 09:49 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:50 Engineers took notes in the shared document so the review would be easier later.
- 09:52 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:54 The group discussed whether to roll back, and decided to keep investigating first.
- 09:55 A second engineer joined the incident channel and started reading recent logs.
- 09:57 The team ruled out the load balancer after checking its health checks and logs.
- 09:58 An engineer compared the request logs with those from the same hour last week.
- 10:01 A status page update went out telling customers the team was investigating.
- 10:03 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:05 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:07 A query against the logging system was saved so others could run it as well.
- 10:10 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:12 A second engineer joined the incident channel and started reading recent logs.
- 10:14 An engineer compared the request logs with those from the same hour last week.
- 10:15 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:16 A second engineer joined the incident channel and started reading recent logs.
- 10:17 A query against the logging system was saved so others could run it as well.
- 10:19 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:20 A query against the logging system was saved so others could run it as well.
- 10:23 Support was given a short message to send to customers who asked about the problem.
- 10:25 An engineer compared the request logs with those from the same hour last week.
- 10:26 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:27 Engineers took notes in the shared document so the review would be easier later.
- 10:29 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:31 The group discussed whether to roll back, and decided to keep investigating first.
- 10:32 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:33 The group discussed whether to roll back, and decided to keep investigating first.
- 10:34 The team ruled out the load balancer after checking its health checks and logs.
- 10:36 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:37 A status page update went out telling customers the team was investigating.
- 10:38 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:39 The group discussed whether to roll back, and decided to keep investigating first.
- 10:40 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:41 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:43 The team ruled out the load balancer after checking its health checks and logs.
- 10:44 Support was given a short message to send to customers who asked about the problem.
- 10:47 Support was given a short message to send to customers who asked about the problem.
- 10:48 Support was given a short message to send to customers who asked about the problem.
- 10:51 A second engineer joined the incident channel and started reading recent logs.

- 10:54 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:57 The team ruled out the load balancer after checking its health checks and logs.
- 10:59 A query against the logging system was saved so others could run it as well.
- 11:01 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:03 A second engineer joined the incident channel and started reading recent logs.
- 11:05 A status page update went out telling customers the team was investigating.
- 11:07 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:08 The group discussed whether to roll back, and decided to keep investigating first.
- 11:11 An engineer compared the request logs with those from the same hour last week.
- 11:12 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:14 Engineers took notes in the shared document so the review would be easier later.
- 11:15 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:18 Engineers took notes in the shared document so the review would be easier later.
- 11:20 Product managers were informed and asked whether any launch was planned that day.
- 11:21 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:23 Support was given a short message to send to customers who asked about the problem.
- 11:24 A second engineer joined the incident channel and started reading recent logs.
- 11:27 Product managers were informed and asked whether any launch was planned that day.
- 11:30 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:31 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:34 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:37 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:39 Support was given a short message to send to customers who asked about the problem.
- 11:42 The team ruled out the load balancer after checking its health checks and logs.
- 11:43 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:45 A query against the logging system was saved so others could run it as well.
- 11:46 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:49 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:50 A status page update went out telling customers the team was investigating.
- 11:52 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:55 The team ruled out the load balancer after checking its health checks and logs.
- 11:57 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:58 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:00 A second engineer joined the incident channel and started reading recent logs.
- 12:03 A status page update went out telling customers the team was investigating.
- 12:04 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:05 The group discussed whether to roll back, and decided to keep investigating first.
- 12:08 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:10 A second engineer joined the incident channel and started reading recent logs.
- 12:12 The group discussed whether to roll back, and decided to keep investigating first.
- 12:14 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:16 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:18 A query against the logging system was saved so others could run it as well.
- 12:19 Engineers took notes in the shared document so the review would be easier later.
- 12:20 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:22 A status page update went out telling customers the team was investigating.
- 12:25 A status page update went out telling customers the team was investigating.
- 12:26 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:27 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:29 Engineers took notes in the shared document so the review would be easier later.
- 12:31 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:34 A query against the logging system was saved so others could run it as well.
- 12:35 A status page update went out telling customers the team was investigating.
- 12:38 A status page update went out telling customers the team was investigating.
- 12:39 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:40 A status page update went out telling customers the team was investigating.
- 12:42 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:43 A query against the logging system was saved so others could run it as well.

## What caused it

The third-party email delivery company we rely on rejected every message because of an incident in their data center. Our systems queued the messages and sent them once the vendor's service came back.

## What we will change

We will rehearse this scenario at the next game day. We will add an alert that would have fired earlier. We will review who can make this kind of change, and how it is checked.
