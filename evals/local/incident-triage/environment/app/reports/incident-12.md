# Incident review 12

This review covers the disruption that customers of the reporting service noticed on the morning of 16 April 2026. It follows our usual format: what happened, a timeline, what caused it, and what we will change. It is written without blame.

## What customers saw

For a little over an hour, some requests to reporting were slow or failed. Other services kept working, although a few showed knock-on effects for a short time.

## Timeline

- 09:19 An engineer compared the request logs with those from the same hour last week.
- 09:21 The on-call engineer acknowledged the page and opened the main dashboard.
- 09:23 Engineers took notes in the shared document so the review would be easier later.
- 09:24 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:26 Support was given a short message to send to customers who asked about the problem.
- 09:27 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:29 A status page update went out telling customers the team was investigating.
- 09:32 Graphs for memory, network and error rate were shared in the channel for everyone.
- 09:34 Product managers were informed and asked whether any launch was planned that day.
- 09:35 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:36 A query against the logging system was saved so others could run it as well.
- 09:38 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 09:40 The group discussed whether to roll back, and decided to keep investigating first.
- 09:41 Product managers were informed and asked whether any launch was planned that day.
- 09:44 Customer support reported a rise in tickets mentioning slow or failed pages.
- 09:47 A query against the logging system was saved so others could run it as well.
- 09:50 Support was given a short message to send to customers who asked about the problem.
- 09:52 Someone suggested restarting the service, and the group agreed to wait for more data.
- 09:54 Engineers took notes in the shared document so the review would be easier later.
- 09:57 An engineer compared the request logs with those from the same hour last week.
- 09:59 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:00 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:03 An engineer compared the request logs with those from the same hour last week.
- 10:04 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:07 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:09 Engineers took notes in the shared document so the review would be easier later.
- 10:10 Product managers were informed and asked whether any launch was planned that day.
- 10:12 Graphs for memory, network and error rate were shared in the channel for everyone.
- 10:13 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:16 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:18 An engineer compared the request logs with those from the same hour last week.
- 10:19 The team ruled out the load balancer after checking its health checks and logs.
- 10:21 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:23 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:25 Engineers took notes in the shared document so the review would be easier later.
- 10:26 The team checked whether any alarms had fired in neighbouring systems; none had.
- 10:27 A status page update went out telling customers the team was investigating.
- 10:29 Support was given a short message to send to customers who asked about the problem.
- 10:32 The team ruled out the load balancer after checking its health checks and logs.
- 10:33 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:36 The group discussed whether to roll back, and decided to keep investigating first.
- 10:38 An engineer compared the request logs with those from the same hour last week.
- 10:39 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:42 A query against the logging system was saved so others could run it as well.
- 10:45 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:47 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:49 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 10:52 Someone suggested restarting the service, and the group agreed to wait for more data.
- 10:53 Support was given a short message to send to customers who asked about the problem.
- 10:54 An engineer compared the request logs with those from the same hour last week.
- 10:55 The on-call engineer acknowledged the page and opened the main dashboard.
- 10:57 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:00 The team checked whether any alarms had fired in neighbouring systems; none had.
- 11:01 The group discussed whether to roll back, and decided to keep investigating first.
- 11:03 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:06 Support was given a short message to send to customers who asked about the problem.
- 11:07 An engineer compared the request logs with those from the same hour last week.

- 11:09 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:12 The team ruled out the load balancer after checking its health checks and logs.
- 11:14 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:15 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:18 Someone suggested restarting the service, and the group agreed to wait for more data.
- 11:21 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:23 A status page update went out telling customers the team was investigating.
- 11:26 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:27 Product managers were informed and asked whether any launch was planned that day.
- 11:28 The team ruled out the load balancer after checking its health checks and logs.
- 11:30 Customer support reported a rise in tickets mentioning slow or failed pages.
- 11:31 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:34 Product managers were informed and asked whether any launch was planned that day.
- 11:37 Support was given a short message to send to customers who asked about the problem.
- 11:39 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 11:42 Graphs for memory, network and error rate were shared in the channel for everyone.
- 11:43 Engineers took notes in the shared document so the review would be easier later.
- 11:46 The team ruled out the load balancer after checking its health checks and logs.
- 11:48 A second engineer joined the incident channel and started reading recent logs.
- 11:49 The on-call engineer acknowledged the page and opened the main dashboard.
- 11:50 A query against the logging system was saved so others could run it as well.
- 11:53 A status page update went out telling customers the team was investigating.
- 11:56 A query against the logging system was saved so others could run it as well.
- 11:58 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:01 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:02 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:05 A query against the logging system was saved so others could run it as well.
- 12:06 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:07 The group discussed whether to roll back, and decided to keep investigating first.
- 12:09 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:10 Product managers were informed and asked whether any launch was planned that day.
- 12:12 The team ruled out the load balancer after checking its health checks and logs.
- 12:13 The team ruled out the load balancer after checking its health checks and logs.
- 12:16 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:18 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:20 A status page update went out telling customers the team was investigating.
- 12:21 The on-call engineer acknowledged the page and opened the main dashboard.
- 12:24 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:27 A query against the logging system was saved so others could run it as well.
- 12:28 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:30 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:31 The group discussed whether to roll back, and decided to keep investigating first.
- 12:33 A query against the logging system was saved so others could run it as well.
- 12:35 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:37 Support was given a short message to send to customers who asked about the problem.
- 12:39 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:40 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:43 The team checked whether any alarms had fired in neighbouring systems; none had.
- 12:44 The incident lead asked for a summary every fifteen minutes until it was resolved.
- 12:47 An engineer compared the request logs with those from the same hour last week.
- 12:49 An engineer compared the request logs with those from the same hour last week.
- 12:52 Customer support reported a rise in tickets mentioning slow or failed pages.
- 12:53 Someone suggested restarting the service, and the group agreed to wait for more data.
- 12:54 Engineers took notes in the shared document so the review would be easier later.
- 12:56 The group discussed whether to roll back, and decided to keep investigating first.
- 12:57 The group discussed whether to roll back, and decided to keep investigating first.
- 12:59 Someone suggested restarting the service, and the group agreed to wait for more data.
- 13:01 Product managers were informed and asked whether any launch was planned that day.

## What caused it

A refactoring renamed a field in one module but not in the module that reads it, so a lookup always returned nothing. The fix was a one-word change in the source, shipped with a test covering both modules.

## What we will change

Dashboards will show this signal more clearly. We will rehearse this scenario at the next game day. We will add an alert that would have fired earlier.
