# Incident review 05

This review covers the disruption that customers of the billing service noticed on the morning of 26 March 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to billing were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:19 A query against the logging system was saved so others could run it as well.
- 09:22 The group discussed whether to roll back, and decided to keep investigating first.
- 09:23 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:25 The group discussed whether to roll back, and decided to keep investigating first.
- 09:26 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:28 A status page update went out telling customers the team was investigating.
- 09:31 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:32 An engineer compared the request logs with those from the same hour last week.
- 09:33 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:36 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:37 Product managers were informed and asked whether any launch was planned that day.
- 09:38 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:41 The team ruled out the load balancer after checking its health checks and logs.
- 09:43 Support was given a short message to send to customers who asked about the problem.
- 09:46 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:48 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:51 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:54 A second engineer joined the incident channel and started reading recent logs.
- 09:56 Product managers were informed and asked whether any launch was planned that day.
- 09:59 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:00 Support was given a short message to send to customers who asked about the problem.
- 10:02 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:05 A status page update went out telling customers the team was investigating.
- 10:06 An engineer compared the request logs with those from the same hour last week.
- 10:07 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:08 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:11 The group discussed whether to roll back, and decided to keep investigating first.
- 10:14 Engineers took notes in the shared document so the review would be easier later.
- 10:16 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:17 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:20 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:21 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:24 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:25 The group discussed whether to roll back, and decided to keep investigating first.
- 10:26 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:27 Product managers were informed and asked whether any launch was planned that day.
- 10:29 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:31 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:34 The group discussed whether to roll back, and decided to keep investigating first.
- 10:36 Engineers took notes in the shared document so the review would be easier later.
- 10:38 An engineer compared the request logs with those from the same hour last week.
- 10:40 Engineers took notes in the shared document so the review would be easier later.
- 10:41 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:44 Engineers took notes in the shared document so the review would be easier later.
- 10:46 Support was given a short message to send to customers who asked about the problem.
- 10:49 The team ruled out the load balancer after checking its health checks and logs.
- 10:51 A second engineer joined the incident channel and started reading recent logs.
- 10:52 Engineers took notes in the shared document so the review would be easier later.
- 10:53 A second engineer joined the incident channel and started reading recent logs.
- 10:54 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:57 Product managers were informed and asked whether any launch was planned that day.
- 11:00 Engineers took notes in the shared document so the review would be easier later.
- 11:01 A second engineer joined the incident channel and started reading recent logs.
- 11:02 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:05 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:06 Support was given a short message to send to customers who asked about the problem.
- 11:08 The on-call engineer acknowledged the page and opened the main dashboard.

- 11:11 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:14 Support was given a short message to send to customers who asked about the problem.
- 11:17 A query against the logging system was saved so others could run it as well.
- 11:19 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:22 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:24 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:26 A status page update went out telling customers the team was investigating.
- 11:28 Support was given a short message to send to customers who asked about the problem.
- 11:30 The group discussed whether to roll back, and decided to keep investigating first.
- 11:32 An engineer compared the request logs with those from the same hour last week.
- 11:33 A second engineer joined the incident channel and started reading recent logs.
- 11:34 A status page update went out telling customers the team was investigating.
- 11:35 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:37 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:40 Product managers were informed and asked whether any launch was planned that day.
- 11:43 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:46 Product managers were informed and asked whether any launch was planned that day.
- 11:49 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:51 Product managers were informed and asked whether any launch was planned that day.
- 11:52 An engineer compared the request logs with those from the same hour last week.
- 11:54 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:57 The group discussed whether to roll back, and decided to keep investigating first.
- 12:00 The group discussed whether to roll back, and decided to keep investigating first.
- 12:03 A second engineer joined the incident channel and started reading recent logs.
- 12:05 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:06 A second engineer joined the incident channel and started reading recent logs.
- 12:09 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:10 A status page update went out telling customers the team was investigating.
- 12:12 The team ruled out the load balancer after checking its health checks and logs.
- 12:13 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:16 A query against the logging system was saved so others could run it as well.
- 12:19 An engineer compared the request logs with those from the same hour last week.
- 12:22 An engineer compared the request logs with those from the same hour last week.
- 12:25 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:26 Support was given a short message to send to customers who asked about the problem.
- 12:28 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:29 A second engineer joined the incident channel and started reading recent logs.
- 12:31 A second engineer joined the incident channel and started reading recent logs.
- 12:32 A status page update went out telling customers the team was investigating.
- 12:34 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:35 Engineers took notes in the shared document so the review would be easier later.
- 12:36 A query against the logging system was saved so others could run it as well.
- 12:39 A status page update went out telling customers the team was investigating.
- 12:40 Engineers took notes in the shared document so the review would be easier later.
- 12:42 Engineers took notes in the shared document so the review would be easier later.
- 12:43 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:45 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:47 Engineers took notes in the shared document so the review would be easier later.
- 12:49 Engineers took notes in the shared document so the review would be easier later.
- 12:50 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:51 A status page update went out telling customers the team was investigating.
- 12:53 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:54 An engineer compared the request logs with those from the same hour last week.
- 12:55 The team ruled out the load balancer after checking its health checks and logs.
- 12:56 An engineer compared the request logs with those from the same hour last week.
- 12:57 A query against the logging system was saved so others could run it as well.
- 12:58 The team ruled out the load balancer after checking its health checks and logs.
- 13:00 The team ruled out the load balancer after checking its health checks and logs.

## What caused it

A new function divided by the number of items in the basket without checking for an empty basket, and crashed whenever a customer removed their last item. A two-line patch to the program added the missing check.

## What we will change

Dashboards will show this signal more clearly. We will add an alert that would have fired earlier. The runbook will get a section on this kind of problem.
