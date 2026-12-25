# Incident review 07

This review covers the disruption that customers of the search service noticed on the morning of 8 February 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to search were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:12 A query against the logging system was saved so others could run it as well.
- 09:13 The group discussed whether to roll back, and decided to keep investigating first.
- 09:15 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:17 A query against the logging system was saved so others could run it as well.
- 09:19 Engineers took notes in the shared document so the review would be easier later.
- 09:21 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:23 Engineers took notes in the shared document so the review would be easier later.
- 09:26 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:28 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:30 The group discussed whether to roll back, and decided to keep investigating first.
- 09:31 A second engineer joined the incident channel and started reading recent logs.
- 09:34 A status page update went out telling customers the team was investigating.
- 09:35 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:36 Engineers took notes in the shared document so the review would be easier later.
- 09:38 Engineers took notes in the shared document so the review would be easier later.
- 09:40 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:43 Product managers were informed and asked whether any launch was planned that day.
- 09:45 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:46 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:48 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:51 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:54 A status page update went out telling customers the team was investigating.
- 09:56 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:59 A status page update went out telling customers the team was investigating.
- 10:01 Support was given a short message to send to customers who asked about the problem.
- 10:04 A status page update went out telling customers the team was investigating.
- 10:06 Engineers took notes in the shared document so the review would be easier later.
- 10:08 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:10 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:11 A status page update went out telling customers the team was investigating.
- 10:13 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:16 The team ruled out the load balancer after checking its health checks and logs.
- 10:17 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:18 The group discussed whether to roll back, and decided to keep investigating first.
- 10:20 Product managers were informed and asked whether any launch was planned that day.
- 10:23 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:25 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:28 An engineer compared the request logs with those from the same hour last week.
- 10:31 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:34 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:37 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:40 A status page update went out telling customers the team was investigating.
- 10:42 A status page update went out telling customers the team was investigating.
- 10:44 The group discussed whether to roll back, and decided to keep investigating first.
- 10:46 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:49 Product managers were informed and asked whether any launch was planned that day.
- 10:52 Support was given a short message to send to customers who asked about the problem.
- 10:55 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:58 The group discussed whether to roll back, and decided to keep investigating first.
- 11:01 A status page update went out telling customers the team was investigating.
- 11:03 The group discussed whether to roll back, and decided to keep investigating first.
- 11:05 A query against the logging system was saved so others could run it as well.
- 11:07 A status page update went out telling customers the team was investigating.
- 11:08 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:10 A status page update went out telling customers the team was investigating.
- 11:12 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:15 Support was given a short message to send to customers who asked about the problem.

- 11:17 The group discussed whether to roll back, and decided to keep investigating first.
- 11:18 A status page update went out telling customers the team was investigating.
- 11:21 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:23 The group discussed whether to roll back, and decided to keep investigating first.
- 11:26 The group discussed whether to roll back, and decided to keep investigating first.
- 11:27 A second engineer joined the incident channel and started reading recent logs.
- 11:28 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:29 An engineer compared the request logs with those from the same hour last week.
- 11:32 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:34 The group discussed whether to roll back, and decided to keep investigating first.
- 11:35 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:38 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:40 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:43 A second engineer joined the incident channel and started reading recent logs.
- 11:44 A second engineer joined the incident channel and started reading recent logs.
- 11:45 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:46 An engineer compared the request logs with those from the same hour last week.
- 11:49 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:52 A status page update went out telling customers the team was investigating.
- 11:55 A second engineer joined the incident channel and started reading recent logs.
- 11:57 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:59 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:00 A second engineer joined the incident channel and started reading recent logs.
- 12:01 A query against the logging system was saved so others could run it as well.
- 12:03 Product managers were informed and asked whether any launch was planned that day.
- 12:04 An engineer compared the request logs with those from the same hour last week.
- 12:07 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:08 Product managers were informed and asked whether any launch was planned that day.
- 12:09 The group discussed whether to roll back, and decided to keep investigating first.
- 12:10 The group discussed whether to roll back, and decided to keep investigating first.
- 12:13 The group discussed whether to roll back, and decided to keep investigating first.
- 12:15 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:18 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:19 A second engineer joined the incident channel and started reading recent logs.
- 12:21 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:22 An engineer compared the request logs with those from the same hour last week.
- 12:24 The group discussed whether to roll back, and decided to keep investigating first.
- 12:25 Support was given a short message to send to customers who asked about the problem.
- 12:28 A query against the logging system was saved so others could run it as well.
- 12:30 A query against the logging system was saved so others could run it as well.
- 12:31 A second engineer joined the incident channel and started reading recent logs.
- 12:32 Product managers were informed and asked whether any launch was planned that day.
- 12:34 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:35 An engineer compared the request logs with those from the same hour last week.
- 12:37 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:39 An engineer compared the request logs with those from the same hour last week.
- 12:41 Engineers took notes in the shared document so the review would be easier later.
- 12:42 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:44 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:46 Product managers were informed and asked whether any launch was planned that day.
- 12:47 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:50 A status page update went out telling customers the team was investigating.
- 12:53 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:55 A second engineer joined the incident channel and started reading recent logs.
- 12:57 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:58 The group discussed whether to roll back, and decided to keep investigating first.
- 12:59 The team ruled out the load balancer after checking its health checks and logs.
- 13:02 A query against the logging system was saved so others could run it as well.

## What caused it

Someone had set the connection timeout to 5 milliseconds instead of 5 seconds while editing the environment variables for the new region. The code was identical to the day before. Correcting the variable and restarting the pods resolved it.

## What we will change

We will review who can make this kind of change, and how it is checked. Dashboards will show this signal more clearly. We will add an alert that would have fired earlier.
