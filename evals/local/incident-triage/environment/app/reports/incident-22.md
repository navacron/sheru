# Incident review 22

This review covers the disruption that customers of the login service noticed on the morning of 21 January 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to login were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:19 Support was given a short message to send to customers who asked about the problem.
- 09:21 A second engineer joined the incident channel and started reading recent logs.
- 09:22 A status page update went out telling customers the team was investigating.
- 09:23 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:24 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:26 A query against the logging system was saved so others could run it as well.
- 09:28 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:30 Support was given a short message to send to customers who asked about the problem.
- 09:33 A status page update went out telling customers the team was investigating.
- 09:35 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:37 Support was given a short message to send to customers who asked about the problem.
- 09:38 The team ruled out the load balancer after checking its health checks and logs.
- 09:40 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:42 An engineer compared the request logs with those from the same hour last week.
- 09:45 A query against the logging system was saved so others could run it as well.
- 09:46 A second engineer joined the incident channel and started reading recent logs.
- 09:49 Support was given a short message to send to customers who asked about the problem.
- 09:51 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:52 Engineers took notes in the shared document so the review would be easier later.
- 09:55 Engineers took notes in the shared document so the review would be easier later.
- 09:58 A second engineer joined the incident channel and started reading recent logs.
- 10:00 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:01 Support was given a short message to send to customers who asked about the problem.
- 10:02 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:04 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:06 A second engineer joined the incident channel and started reading recent logs.
- 10:09 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:10 A query against the logging system was saved so others could run it as well.
- 10:11 An engineer compared the request logs with those from the same hour last week.
- 10:14 A query against the logging system was saved so others could run it as well.
- 10:16 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:18 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:20 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:23 The team ruled out the load balancer after checking its health checks and logs.
- 10:24 A query against the logging system was saved so others could run it as well.
- 10:25 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:26 Product managers were informed and asked whether any launch was planned that day.
- 10:27 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:29 A status page update went out telling customers the team was investigating.
- 10:31 The team ruled out the load balancer after checking its health checks and logs.
- 10:34 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:35 Engineers took notes in the shared document so the review would be easier later.
- 10:36 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:38 A second engineer joined the incident channel and started reading recent logs.
- 10:41 The group discussed whether to roll back, and decided to keep investigating first.
- 10:43 An engineer compared the request logs with those from the same hour last week.
- 10:46 The team ruled out the load balancer after checking its health checks and logs.
- 10:48 Product managers were informed and asked whether any launch was planned that day.
- 10:51 The group discussed whether to roll back, and decided to keep investigating first.
- 10:54 Product managers were informed and asked whether any launch was planned that day.
- 10:56 A status page update went out telling customers the team was investigating.
- 10:58 A query against the logging system was saved so others could run it as well.
- 11:00 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:01 A query against the logging system was saved so others could run it as well.
- 11:03 An engineer compared the request logs with those from the same hour last week.
- 11:04 A status page update went out telling customers the team was investigating.
- 11:07 Support was given a short message to send to customers who asked about the problem.

- 11:09 A status page update went out telling customers the team was investigating.
- 11:11 A second engineer joined the incident channel and started reading recent logs.
- 11:14 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:17 The group discussed whether to roll back, and decided to keep investigating first.
- 11:19 The team ruled out the load balancer after checking its health checks and logs.
- 11:21 The team ruled out the load balancer after checking its health checks and logs.
- 11:24 Engineers took notes in the shared document so the review would be easier later.
- 11:25 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:26 An engineer compared the request logs with those from the same hour last week.
- 11:28 A status page update went out telling customers the team was investigating.
- 11:31 The team ruled out the load balancer after checking its health checks and logs.
- 11:32 The team ruled out the load balancer after checking its health checks and logs.
- 11:34 The team ruled out the load balancer after checking its health checks and logs.
- 11:36 A second engineer joined the incident channel and started reading recent logs.
- 11:37 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:40 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:42 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:44 The team ruled out the load balancer after checking its health checks and logs.
- 11:47 A query against the logging system was saved so others could run it as well.
- 11:49 Support was given a short message to send to customers who asked about the problem.
- 11:51 A status page update went out telling customers the team was investigating.
- 11:53 Support was given a short message to send to customers who asked about the problem.
- 11:56 Engineers took notes in the shared document so the review would be easier later.
- 11:58 A second engineer joined the incident channel and started reading recent logs.
- 12:01 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:03 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:05 A status page update went out telling customers the team was investigating.
- 12:06 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:07 An engineer compared the request logs with those from the same hour last week.
- 12:10 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:11 A status page update went out telling customers the team was investigating.
- 12:12 The group discussed whether to roll back, and decided to keep investigating first.
- 12:13 The team ruled out the load balancer after checking its health checks and logs.
- 12:15 Support was given a short message to send to customers who asked about the problem.
- 12:16 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:18 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:21 The team ruled out the load balancer after checking its health checks and logs.
- 12:24 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:25 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:26 Engineers took notes in the shared document so the review would be easier later.
- 12:29 The group discussed whether to roll back, and decided to keep investigating first.
- 12:30 The group discussed whether to roll back, and decided to keep investigating first.
- 12:32 Support was given a short message to send to customers who asked about the problem.
- 12:35 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:38 A second engineer joined the incident channel and started reading recent logs.
- 12:41 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:43 A query against the logging system was saved so others could run it as well.
- 12:44 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:46 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:47 A query against the logging system was saved so others could run it as well.
- 12:50 Engineers took notes in the shared document so the review would be easier later.
- 12:53 The team ruled out the load balancer after checking its health checks and logs.
- 12:54 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:55 The group discussed whether to roll back, and decided to keep investigating first.
- 12:57 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:59 The team ruled out the load balancer after checking its health checks and logs.
- 13:02 The team checked whether any alarms had fired in neighbouring systems; none had.
- 13:04 A query against the logging system was saved so others could run it as well.

## What caused it

The outside payment provider's API returned errors for 40 minutes; their own status page later confirmed an outage on their side. Our service was healthy throughout and recovered by itself as soon as the provider did.

## What we will change

We will rehearse this scenario at the next game day. We will add an alert that would have fired earlier. Dashboards will show this signal more clearly.
