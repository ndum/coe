---
title: Ready for operations (assignment 7)
description: Assignment 7 wraps up part 7. Logs with retention, an alarm on server errors, an encrypted trail, your own key for the files and a tested restore, and afterwards you tear everything down.
sidebar:
  label: Assignment 7
  order: 5
---

:::message[Simone Wyss]
"The board will open the portal to the members as soon as you show that it's ready for operations. That means the logs, the trail, the encryption and a restore you have actually done. After that, clean up so that nothing costs money until the project."
:::

Assignment 7 wraps up part 7 and the series of assignments. You combine the exercises of [chapters 7.1](../logs/) to 7.3 into one whole and fill in what the chapters leave open. You work on the assignment alone, but you may talk with others about errors and approaches.

## Path through the core

In the session, you go through these steps in order. Skip whatever belongs to the deep dive. You work through [chapter 7.4](../costs/) on costs at the start of the project.

1. Create the bucket of the trail with its tags ([7.1 A trail](../logs/#a-trail)).
2. Create your key with an alias and rotation ([7.2 Your own key](../kms/#your-own-key)).
3. Create the vault ([7.3 AWS Backup](../backup/#aws-backup)).
4. Copy the module `operations` from `examples/tofu/modules/` in the course repo. Add the output `topic_arn` to the module `service`, the PITR block to the table, the call of the module and `part = "7"` ([7.1 Metric filter and alarm](../logs/#metric-filter-and-alarm), [7.3 PITR for the table](../backup/#pitr-for-the-table)).
5. Build the stack with `tofu init` and a single `tofu apply`. While the build runs, read [chapters 7.1](../logs/) to 7.3 ([7.1 Metric filter and alarm](../logs/#metric-filter-and-alarm)).
6. Confirm the email from AWS, add a member in the portal and upload a file. `head-object` reports `aws:kms` for it ([7.2 Encrypting the files](../kms/#encrypting-the-files)).
7. Delete an item from the table as the exercise "Testing a restore" shows ([7.3 PITR for the table](../backup/#pitr-for-the-table)).
8. Start the backup on demand. It runs in the background while you go on ([7.3 AWS Backup](../backup/#aws-backup)).
9. Count the requests per status with Logs Insights and test the pattern of the filter with `test-metric-filter` ([7.1 Queries with Logs Insights](../logs/#queries-with-logs-insights), [7.1 Metric filter and alarm](../logs/#metric-filter-and-alarm)).
10. Restore the table with PITR and set its tags. The moment before the deletion has to be at least five minutes in the past ([7.3 PITR for the table](../backup/#pitr-for-the-table)).
11. Disable your key, set off the alarm with an upload and enable the key again ([7.2 Disabling and deleting](../kms/#disabling-and-deleting)).
12. Upload a new file and check that the upload works again ([7.2 Encrypting the files](../kms/#encrypting-the-files)).
13. Do the exercise "Searching the event history" ([7.1 CloudTrail](../logs/#cloudtrail)).
14. Run the check and download its report ([Check](#check)).
15. Write `plan.txt` and tear down everything that doesn't have to stay until the project. While `tofu destroy` runs, write your answers. After the check with `--final`, hand in your work ([Hand-in](#hand-in), [Cost and cleanup](#cost-and-cleanup)).

:::assignment
The portal is ready for operations and meets these requirements:

1. The stack from part 6 comes from your code in `tofu/`, extended by the module `operations`. Every resource in the state carries the tags `course=coe`, `owner` and `part=7`. The log groups of the portal and both functions keep their events for at most 30 days. A metric filter counts the responses of the portal with a status 5xx, and the alarm `coe-abc-errors` on this metric notifies your topic. It has gone off at least once.
2. The trail `coe-abc-trail` records both regions, validates its log files and writes into the bucket `coe-abc-trail-<account>`, encrypted with your key. The bucket blocks public access and carries the course tags.
3. Your key `alias/coe-abc` rotates its material automatically and carries the tags `course=coe`, `owner` and `part=7`. The bucket of the files encrypts new files with it, with a bucket key. A file you uploaded through the portal afterwards is encrypted with your key, and the function `coe-abc-files` wrote its checksum into the table.
4. The table `coe-abc-events` has PITR. The plan `coe-abc` backs it up daily into the vault `coe-abc`, which holds a completed recovery point. You restored the table `coe-abc-events-restored` from PITR, and it carries the tags `course=coe` and `owner`.
:::

You won't find two pieces ready-made in the chapters. The module `service` needs the output `topic_arn` for the topic that has lived there since assignment 6. And the table `coe-abc-events-restored` isn't in the state, so you delete it with the CLI during the teardown.

## Check

The check `part7` verifies all four requirements. It writes the costs of your account into the report as a note without a grade. It reads the state and the tags in it, the retention of the log groups and the filters of the portal's group. It tests every filter with one line with status 500 and one with 200. It checks the alarm, its errors and its history of the last 24 hours, your key with rotation and tags, the trail with its bucket and its files, and the encryption of the bucket of the files. Among the newest files, it looks for one encrypted with your key and for its item in the table. Then come PITR, the vault, the plan, the selection, the recovery point and the restored table. CloudTrail has to show that the trail, the metric filter and the key policy come from OpenTofu.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part7
```

Run the check after you have done the exercises of [chapters 7.2](../kms/) and 7.3 and once the trail has been running for at least ten minutes. If you have only just enabled your key again, the trail keeps reporting the error `KMS.DisabledException` for a while. The line on the trail fails then, so run the check again a few minutes later. The check queries Cost Explorer once, and its API bills every request.

## Questions

Answer these questions in your own words, each in a few sentences. The question marked as a deep dive is optional:

1. Determine the RPO and RTO of the portal for the members, the files and the events. For the events, base your answer on the time your restore took. Which part determines the RTO of the whole portal?
2. You can delete a bucket at once, but a key only after at least seven days. Why does KMS make this difference? What do you check before you schedule a key for deletion?
3. Praxis Rosenweg wants to know who read which of its files. Which CloudTrail events do you need for that? What do they cost per month if the practice reads 2,000 files every day? In which case would they get expensive? (deep dive)

## Hand-in

Your hand-in repo contains the folder `tofu/` with your code and the file `.terraform.lock.hcl`, without `.terraform/`, without the state and without the archives in `build/`. The folder `part7/` contains both reports of the check, your answers in `answers.md` and the output of `tofu plan` in `plan.txt`, which shows no changes. Download the reports in CloudShell with "Actions" › "Download file". Their path is at the end of the output of the check. If AI tools helped you, name them at the end of `answers.md` and say what you used them for.

Write the plan while the stack is still running:

```bash
cd ~/coe-abc/tofu
mkdir -p ../part7
tofu plan -no-color > ../part7/plan.txt
```

After the teardown and the second check, hand in your work:

```bash
cd ~/coe-abc
git add tofu part7
git status
git commit -m "Assignment 7"
git tag part7
git push origin main part7
```

Before you commit, use `git status` to make sure that neither `terraform.tfstate` nor the folders `.terraform/` and `build/` are included. If you improve your work before your teacher's deadline, add another tag `part7-2`. The newest tag counts.

## Cost and cleanup

As in part 6, the whole stack costs money by the hour while it runs. Your key is billed by the hour from the moment you create it until you schedule it for deletion. The trail costs nothing as the first copy of the management events, and PITR, backup and restore of the small table cost next to nothing together. If you finish the assignment in one session, it stays cheap.

Once you have downloaded the first report, tear down everything your account doesn't need until the project. First delete the restored table and tear down the stack. Then copy the files onto themselves with SSE-S3, because nobody can read what depends on your key once the waiting period is over. After that, delete the recovery points and the vault, the bucket of the trail and the alias. Finally, schedule the key for deletion with a waiting period of seven days.

```bash
aws dynamodb delete-table --table-name coe-abc-events-restored
cd ~/coe-abc/tofu
tofu destroy
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
aws s3 cp s3://coe-abc-files-$ACCOUNT/uploads/ s3://coe-abc-files-$ACCOUNT/uploads/ --recursive \
  --sse AES256 --metadata-directive REPLACE
for POINT in $(aws backup list-recovery-points-by-backup-vault --backup-vault-name coe-abc \
    --query 'RecoveryPoints[].RecoveryPointArn' --output text); do
  aws backup delete-recovery-point --backup-vault-name coe-abc --recovery-point-arn $POINT
done
aws backup delete-backup-vault --backup-vault-name coe-abc
aws s3 rb s3://coe-abc-trail-$ACCOUNT --force
KEY=$(aws kms describe-key --key-id alias/coe-abc --query KeyMetadata.KeyId --output text)
aws kms delete-alias --alias-name alias/coe-abc
aws kms schedule-key-deletion --key-id $KEY --pending-window-in-days 7
python3 ~/coe/checks/coe_check.py part7 --final
```

If `delete-backup-vault` reports that the vault still contains recovery points, run it again after a few seconds. AWS Backup deletes the points in the background, and in the test one of them was still `DELETING` for a moment.

The check with `--final` verifies that the state is empty and that nothing costs money by the hour in either region. Your key has to be waiting for deletion, and no file under `uploads/` may still need it. The vault, the trail and the restored table have to be gone. It names what remains, with its size. The report is called `part7-final-…`.

The code, the repository, the buckets for the state and the files and the two newest snapshots stay for the project. Delete older snapshots as in [chapter 5.4](../../iac/rebuild/). With `--metadata-directive REPLACE`, the copy also works for files that already use SSE-S3. The older versions of the files from part 7 stay encrypted with your key until the lifecycle rule from [chapter 3.1](../../storage/s3/) deletes them after 30 days. Nobody can read them after the waiting period. In the test, copying four files took two seconds. Afterwards, `aws s3api head-object` showed `AES256` for each of them, with the same size and content type as before. After `tofu destroy`, the bucket encrypts new files with SSE-S3 again, because OpenTofu resets its encryption to the default when it tears the stack down.
