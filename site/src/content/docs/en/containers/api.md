---
title: API Gateway
description: An HTTP API with a route, an integration and a stage, the function stats behind GET /stats, CORS for the pages of the portal, throttling with the answer 429 and the cost per request.
sidebar:
  order: 4
---

:::message[Simone Wyss]
"The board would like to see at a glance what's going on in the portal, how many files came in this week and how big they are. Ideally as an address that a page of the portal can query. Other websites shouldn't be able to do that, though."
:::

:::goals
After this chapter, you can:

- Build an HTTP API with a route, an integration and a stage
- Run a function behind a route
- Set up CORS so that only the pages of the portal can read the answers
- Protect an API from too many requests with throttling
- Work out the cost of a request
:::

## HTTP API

Amazon API Gateway accepts HTTP requests and forwards them to a target, such as a function. It comes in two kinds. A **REST API** offers more, for example keys for customers and caching. An **HTTP API** is simpler and costs less per request. The HTTP API is enough for `/stats`.

An HTTP API has four parts:

| Part | Purpose |
|---|---|
| API | name, protocol and settings such as CORS, with an address of its own under `execute-api.us-east-1.amazonaws.com` |
| Integration | the target of a request, here the function `coe-abc-stats` |
| Route | a method and a path such as `GET /stats` that lead to an integration |
| Stage | a published version of the API with throttling and logs |

## The function stats

::code{file="examples/tofu/modules/functions/src/stats.py"}

The function counts the events of the last seven days by type and adds up the number and size of the files. The table uses the day as its partition key, so one query per day reads exactly one partition. A `scan` would read the whole table instead and cost more with every day. `day`, `type` and `size` are reserved words in DynamoDB, so expressions use placeholders starting with `#`. The paginator fetches more pages if a day holds more than 1 MB of items.

The answer has the format that API Gateway expects with version 2.0, with `statusCode`, `headers` and `body`. `cold` shows whether this invocation needed a new execution environment.

## The API in code

::code{file="examples/tofu/modules/functions/api.tf" lines="12-74"}

An integration of the type `AWS_PROXY` passes the whole request to the function and returns its answer unchanged. The stage `$default` with `auto_deploy` publishes every change right away, and its address doesn't contain a stage name. As with S3, API Gateway needs a permission on the function, and `source_arn` restricts it to the route `GET /stats` of this API.

The root module calls the module `functions` with the bucket, the table and the address of the portal:

```hcl
module "functions" {
  source       = "./modules/functions"
  code         = var.code
  bucket       = module.data.bucket
  events_table = module.data.events_table
  origin       = "http://${module.service.dns_name}"
}
```

Add the output `stats_url` with the value `module.functions.stats_url`. After `tofu init` and `tofu apply`, query the API:

```bash
curl -s $(tofu output -raw stats_url)
```

## CORS

A page in the browser may call addresses of another origin with `fetch`, but it may read the answers only if the server allows it. The origin consists of scheme, host name and port, for example `http://coe-abc-alb-123.us-east-1.elb.amazonaws.com`, and the API has a different one. The browser sends the origin of the page in the header `Origin`, and the answer has to confirm it in `Access-Control-Allow-Origin`. These rules are called CORS (Cross-Origin Resource Sharing).

`cors_configuration` lets API Gateway handle the work. It sets the headers itself when the origin matches. Before some requests, the browser first asks with `OPTIONS` whether they are allowed, and API Gateway answers these preflight requests itself as well, without invoking the function. Only the address of the portal is allowed. With `"*"`, any page on the internet could read the numbers.

In the test, the API confirmed the origin of the portal in the header `access-control-allow-origin`. It answered a preflight request with `204 No Content`, `access-control-allow-methods: GET` and `access-control-max-age: 300`. For `https://example.org`, the header was missing, but the function still delivered its answer. So CORS doesn't protect the API. It keeps another site from reading answers in its visitors' browsers that aren't meant for it. Anyone using `curl` always gets the answer.

::::exercise[CORS in the browser]
Open the portal in the browser and then the console of the developer tools. Call the API with `fetch("<stats_url>").then(r => r.json()).then(console.log)`. Repeat the call on another page, such as `https://example.org`.

:::solution
On the page of the portal, the console prints the answer of the function, with `events`, `files` and `cold`. On `https://example.org`, the console reports that the CORS policy blocked the access because the header `Access-Control-Allow-Origin` is missing, and `fetch` fails with `TypeError: Failed to fetch`. The request still reached the function, but the browser doesn't hand the answer to the page. The browser sends no preflight request here, because a simple `GET` without custom headers doesn't need one.
:::
::::

## Throttling

Without a limit, an HTTP API accepts up to 10,000 requests per second in an account. Each of them invokes the function and costs money. That's why the stage limits the route with `throttling_rate_limit = 5` and `throttling_burst_limit = 10`. API Gateway keeps a bucket of ten tokens for this and refills it with five tokens every second. Every request takes a token. When the bucket is empty, the request gets the answer `429 Too Many Requests`, and the function doesn't run.

In the test with 40 requests at once, only three got through with `200`. API Gateway answered 23 of them with `429` and `{"message":"Too Many Requests"}`, but the remaining 14 with `503` and `{"message":"Service Unavailable"}`. So the stage let more than ten requests through, and its limits hold only roughly. For those requests, Lambda found none of the three environments of the function free and throttled them, which API Gateway reported as 503. A burst of three instead of ten only turned some of the 503 answers into 429 in the test. Over a longer stretch, the stage keeps to its rate well. Five requests per second at about 0.24 seconds each keep barely more than one environment busy on average.

## Cost per request

This section is a deep dive, you don't need it for the assignment. A request to `/stats` is billed by two services. API Gateway bills the request, and Lambda bills the invocation of the function and its run time in gigabyte-seconds. In the test, the warm function ran for a median of 234 milliseconds with 128 MB. With the current prices of API Gateway and Lambda, you can work out from these values what a million requests cost. The requests themselves make up the largest share of that cost. The throttling caps the cost at five requests per second.

::::exercise[Throttling (deep dive)]
Send requests to the API with the load generator for 30 seconds:

```bash
python3 ~/coe/apps/portal/load.py $(tofu output -raw stats_url) --users 20 --minutes 0.5 --interval 10
```

How many requests per second get through? How many invocations of the function does CloudWatch count in that time?

:::solution
In the test, the load generator sent about 27 requests per second and counted 82 percent of them as errors, meaning the answers 429 and 503. Just under five per second got through, the rate of the stage. The log of the function held about 150 `REPORT` lines for those 30 seconds, again just under five per second. The rejected requests never reached the function. Under `copies`, the load generator shows `?`, because the answers of the API carry no header `X-Portal-Instance`.
:::
::::
