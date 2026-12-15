---
title: DynamoDB
description: Tables, items and keys in DynamoDB, query and scan, on-demand and provisioned capacity, the table for the portal's events, and choosing between RDS and DynamoDB.
sidebar:
  order: 4
---

:::message[Simone Wyss]
"I'd like to see what happens in the portal, who uploads a file and who writes an announcement. A log that grows by itself, without yet another server for us to maintain."
:::

:::goals
After this chapter you can:

- Describe the tables, items and attributes of DynamoDB
- Choose a partition key and a sort key for a query
- Tell a query from a scan
- Compare on-demand and provisioned capacity
- Argue when RDS fits and when DynamoDB does
:::

## Tables and items

DynamoDB is a key-value database for which you choose neither servers nor instance classes. It stores items in tables. An item is a collection of attributes of at most 400 KB. Apart from the key, a table prescribes no columns, and every item may have different attributes. AWS keeps the data in several Availability Zones of a region. Programs talk to DynamoDB through an API, just like S3, with calls such as `PutItem`, `GetItem`, `Query` and `Scan`.

## Keys

Every item has a partition key, and DynamoDB distributes the items across partitions by this key. An optional sort key orders the items within a partition. Together, the two identify an item uniquely.

A `Query` reads the items of a single partition key, optionally only a range of the sort key. It is fast and costs only what it reads. A `Scan`, in contrast, reads the whole table and gets expensive for large tables. So you choose the key by the queries an application needs, not by the shape of the data.

The portal writes every change into the table as an event. The partition key `day` is the date in UTC, like `2027-03-02`, and the sort key `at` is the point in time plus a short random number, so that two events in the same second do not overwrite each other. The home page fetches the day's events with a single `Query`, newest first. Since all events of a day land in the same partition, this key would be too narrow for an application with thousands of writes per second. A partition accepts at most 1,000 write units per second, which is far more than the portal needs.

## Capacity and cost

In on-demand mode, you pay per request. A write unit covers an item of up to 1 KB, and a read unit covers an item of up to 4 KB. A write unit costs more than a read unit. Storage comes on top. In provisioned mode, you set how many units per second the table handles and pay for them by the hour, even when nobody uses them. That pays off for a steady, well-known load. On-demand suits the portal with its few events a day.

## The portal's table

When you create a table, you name only the key attributes and their types, where `S` stands for a string.

```bash
aws dynamodb create-table --table-name coe-abc-events \
  --attribute-definitions AttributeName=day,AttributeType=S AttributeName=at,AttributeType=S \
  --key-schema AttributeName=day,KeyType=HASH AttributeName=at,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=3
aws dynamodb wait table-exists --table-name coe-abc-events
```

With `PORTAL_EVENTS_TABLE`, the portal writes its events into the table. Add the name in the shell on the instance.

```bash
echo "PORTAL_EVENTS_TABLE=coe-abc-events" | sudo tee -a /etc/portal.env
sudo systemctl restart portal
```

This `Query` reads today's events. Since `day` is a reserved word in DynamoDB, the expression uses the placeholder `#d`.

```bash
DAY=$(date -u +%F)
aws dynamodb query --table-name coe-abc-events --key-condition-expression '#d = :d' \
  --expression-attribute-names '{"#d": "day"}' --expression-attribute-values "{\":d\": {\"S\": \"$DAY\"}}" \
  --query 'Items[].[at.S,type.S,detail.S]' --output table
```

## RDS or DynamoDB

| Question | RDS with PostgreSQL | DynamoDB |
|---|---|---|
| What does the data look like? | Tables with fixed columns and relations between them | Items with a key and free attributes |
| How do you query? | With SQL, also across several tables | By key with `Query`, anything else is a `Scan` |
| What runs and costs money? | An instance billed by the hour, even without load | Only the requests and the storage |
| How does the database grow? | With a larger class and read replicas | By itself, without any settings |
| What fits in the portal? | Members and announcements | Events |

::::exercise[The portal's events]
Create the table, add it to the portal's settings and restart the portal. Write an announcement in the portal and upload a file. What does the home page show? Read the events with the `Query` above. How would you read all events of the past week?

:::solution
Under "Events of today", the home page shows the announcement and the upload with their time and instance. The `Query` returns the same events with `at`, `type` and `detail`. A week takes seven queries, one per day, because a `Query` always reads a single partition key. A `Scan` with a filter would work too, but it would read the whole table.
:::
::::

::::exercise[Choosing keys (deep dive)]
Treuhand Aaregg wants to record every booking with customer number, date and amount, and to query all bookings of a customer for one month. Choose the partition key and the sort key. Which choice would be poor, and why?

:::solution
The customer number fits as the partition key, and the date plus a booking number, such as `2027-03-15#0042`, fits as the sort key. A `Query` with `begins_with` on `2027-03` then returns the bookings of a month. The date would be a poor partition key, since you would have to query every single day for one customer or scan the whole table. A booking number as the partition key does not work either, because every query by customer or month would become a `Scan`.
:::
::::
