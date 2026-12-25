# Incident review 24

This review covers the disruption that customers of the uploads service noticed on the morning of 26 May 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to uploads were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:18 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:19 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:20 A status page update went out telling customers the team was investigating.
- 09:21 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:22 The group discussed whether to roll back, and decided to keep investigating first.
- 09:25 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:28 A status page update went out telling customers the team was investigating.
- 09:29 An engineer compared the request logs with those from the same hour last week.
- 09:32 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:33 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:35 A query against the logging system was saved so others could run it as well.
- 09:38 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:39 The team checked whether any alarms had fired in neighbouring systems; none had.
- 09:42 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:43 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:46 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:49 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:51 Product managers were informed and asked whether any launch was planned that day.
- 09:53 An engineer compared the request logs with those from the same hour last week.
- 09:56 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:59 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:01 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:02 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:05 Product managers were informed and asked whether any launch was planned that day.
- 10:06 The team ruled out the load balancer after checking its health checks and logs.
- 10:09 A query against the logging system was saved so others could run it as well.
- 10:10 A status page update went out telling customers the team was investigating.
- 10:12 A second engineer joined the incident channel and started reading recent logs.
- 10:14 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:16 A second engineer joined the incident channel and started reading recent logs.
- 10:19 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:20 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:22 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:24 Product managers were informed and asked whether any launch was planned that day.
- 10:25 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:27 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:28 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:31 A status page update went out telling customers the team was investigating.
- 10:34 Engineers took notes in the shared document so the review would be easier later.
- 10:36 Support was given a short message to send to customers who asked about the problem.
- 10:37 An engineer compared the request logs with those from the same hour last week.
- 10:40 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:41 A query against the logging system was saved so others could run it as well.
- 10:43 Support was given a short message to send to customers who asked about the problem.
- 10:44 The team ruled out the load balancer after checking its health checks and logs.
- 10:46 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:47 Support was given a short message to send to customers who asked about the problem.
- 10:49 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:51 Customer support reported a rise in tickets mentioning slow or failed pages.
- 10:53 A status page update went out telling customers the team was investigating.
- 10:54 Engineers took notes in the shared document so the review would be easier later.
- 10:56 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:58 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:59 A query against the logging system was saved so others could run it as well.
- 11:01 A query against the logging system was saved so others could run it as well.
- 11:02 A query against the logging system was saved so others could run it as well.
- 11:04 Support was given a short message to send to customers who asked about the problem.

- 11:06 The team ruled out the load balancer after checking its health checks and logs.
- 11:07 A second engineer joined the incident channel and started reading recent logs.
- 11:09 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:12 A query against the logging system was saved so others could run it as well.
- 11:14 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:15 A second engineer joined the incident channel and started reading recent logs.
- 11:16 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:17 A second engineer joined the incident channel and started reading recent logs.
- 11:18 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:20 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:23 The group discussed whether to roll back, and decided to keep investigating first.
- 11:25 A query against the logging system was saved so others could run it as well.
- 11:27 Engineers took notes in the shared document so the review would be easier later.
- 11:30 A query against the logging system was saved so others could run it as well.
- 11:33 Product managers were informed and asked whether any launch was planned that day.
- 11:35 A second engineer joined the incident channel and started reading recent logs.
- 11:38 A second engineer joined the incident channel and started reading recent logs.
- 11:40 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:42 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:43 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:46 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:49 Support was given a short message to send to customers who asked about the problem.
- 11:51 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:52 The team ruled out the load balancer after checking its health checks and logs.
- 11:55 A status page update went out telling customers the team was investigating.
- 11:57 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:59 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:01 Product managers were informed and asked whether any launch was planned that day.
- 12:02 An engineer compared the request logs with those from the same hour last week.
- 12:03 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:04 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:06 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:07 A second engineer joined the incident channel and started reading recent logs.
- 12:08 The team ruled out the load balancer after checking its health checks and logs.
- 12:11 The group discussed whether to roll back, and decided to keep investigating first.
- 12:12 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:13 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:14 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:17 Graphs for memory, network and error rate were shared in the channel for everyone.
- 12:18 A second engineer joined the incident channel and started reading recent logs.
- 12:21 Support was given a short message to send to customers who asked about the problem.
- 12:23 A status page update went out telling customers the team was investigating.
- 12:24 Product managers were informed and asked whether any launch was planned that day.
- 12:25 Support was given a short message to send to customers who asked about the problem.
- 12:27 Product managers were informed and asked whether any launch was planned that day.
- 12:30 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:31 Engineers took notes in the shared document so the review would be easier later.
- 12:34 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:37 The group discussed whether to roll back, and decided to keep investigating first.
- 12:39 Support was given a short message to send to customers who asked about the problem.
- 12:42 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:45 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:48 A query against the logging system was saved so others could run it as well.
- 12:49 An engineer compared the request logs with those from the same hour last week.
- 12:51 Engineers took notes in the shared document so the review would be easier later.
- 12:54 A second engineer joined the incident channel and started reading recent logs.
- 12:55 Support was given a short message to send to customers who asked about the problem.
- 12:57 Customer support reported a rise in tickets mentioning slow or failed pages.

## What caused it

A deploy the previous evening had changed a single value in the service's settings file: the database host pointed at the staging cluster instead of production. Nothing in the program itself had changed. Restoring the previous value of that one line in the settings ended the problem within a minute.

## What we will change

Dashboards will show this signal more clearly. We will rehearse this scenario at the next game day. We will review who can make this kind of change, and how it is checked.
