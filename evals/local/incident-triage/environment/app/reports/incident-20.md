# Incident review 20

This review covers the disruption that customers of the login service noticed on the morning of 20 August 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to login were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:04 A second engineer joined the incident channel and started reading recent logs.
- 09:06 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:08 A second engineer joined the incident channel and started reading recent logs.
- 09:10 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:11 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:14 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:17 A query against the logging system was saved so others could run it as well.
- 09:20 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:23 The group discussed whether to roll back, and decided to keep investigating first.
- 09:24 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:26 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:29 Engineers took notes in the shared document so the review would be easier later.
- 09:30 Product managers were informed and asked whether any launch was planned that day.
- 09:31 A query against the logging system was saved so others could run it as well.
- 09:32 A second engineer joined the incident channel and started reading recent logs.
- 09:33 The team ruled out the load balancer after checking its health checks and logs.
- 09:34 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:37 Product managers were informed and asked whether any launch was planned that day.
- 09:40 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:42 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:45 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:46 Product managers were informed and asked whether any launch was planned that day.
- 09:49 A second engineer joined the incident channel and started reading recent logs.
- 09:52 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:55 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:58 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:00 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:02 The group discussed whether to roll back, and decided to keep investigating first.
- 10:04 A query against the logging system was saved so others could run it as well.
- 10:05 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:06 The group discussed whether to roll back, and decided to keep investigating first.
- 10:08 The team ruled out the load balancer after checking its health checks and logs.
- 10:11 A query against the logging system was saved so others could run it as well.
- 10:13 Product managers were informed and asked whether any launch was planned that day.
- 10:15 Support was given a short message to send to customers who asked about the problem.
- 10:18 The group discussed whether to roll back, and decided to keep investigating first.
- 10:20 Product managers were informed and asked whether any launch was planned that day.
- 10:23 Engineers took notes in the shared document so the review would be easier later.
- 10:25 The team ruled out the load balancer after checking its health checks and logs.
- 10:28 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:31 A second engineer joined the incident channel and started reading recent logs.
- 10:33 The team ruled out the load balancer after checking its health checks and logs.
- 10:35 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:37 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:38 A second engineer joined the incident channel and started reading recent logs.
- 10:41 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:43 The group discussed whether to roll back, and decided to keep investigating first.
- 10:45 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:48 The group discussed whether to roll back, and decided to keep investigating first.
- 10:50 The group discussed whether to roll back, and decided to keep investigating first.
- 10:52 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:54 Product managers were informed and asked whether any launch was planned that day.
- 10:55 The team ruled out the load balancer after checking its health checks and logs.
- 10:56 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:59 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:00 Support was given a short message to send to customers who asked about the problem.
- 11:01 Someone suggested restarting the service, and the group agreed to wait for more data.

- 11:03 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:06 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:08 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:11 Support was given a short message to send to customers who asked about the problem.
- 11:13 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:14 An engineer compared the request logs with those from the same hour last week.
- 11:16 An engineer compared the request logs with those from the same hour last week.
- 11:17 The team ruled out the load balancer after checking its health checks and logs.
- 11:19 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:20 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:21 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:24 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:27 A second engineer joined the incident channel and started reading recent logs.
- 11:29 The team ruled out the load balancer after checking its health checks and logs.
- 11:31 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:34 Engineers took notes in the shared document so the review would be easier later.
- 11:35 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:36 Engineers took notes in the shared document so the review would be easier later.
- 11:38 Engineers took notes in the shared document so the review would be easier later.
- 11:39 An engineer compared the request logs with those from the same hour last week.
- 11:41 A second engineer joined the incident channel and started reading recent logs.
- 11:42 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:45 Product managers were informed and asked whether any launch was planned that day.
- 11:46 A status page update went out telling customers the team was investigating.
- 11:49 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:51 Product managers were informed and asked whether any launch was planned that day.
- 11:54 The team ruled out the load balancer after checking its health checks and logs.
- 11:55 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:57 The group discussed whether to roll back, and decided to keep investigating first.
- 11:58 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:00 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:02 The group discussed whether to roll back, and decided to keep investigating first.
- 12:03 Product managers were informed and asked whether any launch was planned that day.
- 12:05 A status page update went out telling customers the team was investigating.
- 12:07 Engineers took notes in the shared document so the review would be easier later.
- 12:10 Engineers took notes in the shared document so the review would be easier later.
- 12:12 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:13 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:14 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:15 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:18 A query against the logging system was saved so others could run it as well.
- 12:19 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:21 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:23 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:25 Engineers took notes in the shared document so the review would be easier later.
- 12:26 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:28 Support was given a short message to send to customers who asked about the problem.
- 12:29 Engineers took notes in the shared document so the review would be easier later.
- 12:31 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:32 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:35 Product managers were informed and asked whether any launch was planned that day.
- 12:37 The team ruled out the load balancer after checking its health checks and logs.
- 12:40 The team ruled out the load balancer after checking its health checks and logs.
- 12:43 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:45 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:48 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:50 A status page update went out telling customers the team was investigating.
- 12:51 The team checked whether any alarms had fired in neighbouring systems; none had.

## What caused it

A new function divided by the number of items in the basket without checking for an empty basket, and crashed whenever a customer removed their last item. A two-line patch to the program added the missing check.

## What we will change

Dashboards will show this signal more clearly. We will review who can make this kind of change, and how it is checked. We will rehearse this scenario at the next game day.
