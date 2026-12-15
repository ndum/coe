---
title: Encryption with KMS
description: The kinds of keys in AWS, encryption with data keys, a key of your own with alias, rotation and key policy, SSE-KMS with a bucket key for the files and the trail, RDS and DynamoDB, disabling, deletion and cost.
sidebar:
  order: 2
---

:::message[Simone Wyss]
"Praxis Rosenweg keeps contracts and minutes on the portal. Its patient data stays in-house. The practice is asking who can read these files. You told us they're encrypted. But with whose key? And can we lock everyone out at once in an emergency?"
:::

:::goals
After this chapter, you can:

- Tell the kinds of keys in AWS apart
- Explain how KMS encrypts with data keys
- Create a key of your own with an alias and rotation, and keep its key policy as code
- Encrypt new files in the bucket and the logs of the trail with your key
- Explain why RDS encrypts only when a database is created
- Assess disabling, deleting and the cost of a key
:::

:::cc
In CC, you encrypted passwords with Sealed Secrets so they could live in Git, see [Secrets in Git](https://cc.ndum.ch/en/operations/security/#secrets-in-git). The controller in the cluster held the private key, and you backed it up, because without it nobody can open a SealedSecret again. In AWS, KMS holds the keys. Delete a key there, and you lose all the data it protects just the same.
:::

## Keys in AWS

A lot in your account is already encrypted. S3 encrypts every new object with SSE-S3, as [chapter 1.5](../../basics/data-protection/) shows. You created the database in [chapter 3.2](../../storage/rds/) with `--storage-encrypted`, and it uses the key `aws/rds`. DynamoDB encrypts every table and Secrets Manager every secret. AWS has three kinds of keys:

| Kind | Who manages it | What you can set | Cost |
|---|---|---|---|
| AWS owned key | A service, and you don't see it in your account | Nothing | None |
| AWS managed key | A service creates it in your account on first use, with an alias such as `aws/rds` | Nothing, AWS rotates its material every year | No monthly fee, only the requests |
| Customer managed key | You create it | Key policy, rotation, disabling, deletion | A monthly fee plus the requests |

The CLI shows which AWS managed keys already exist in your account:

```bash
aws kms list-aliases --query 'Aliases[?starts_with(AliasName, `alias/aws/`)].AliasName' --output text
```

With SSE-S3, any role with `s3:GetObject` on a bucket can read its files. With a key of your own, the role also needs `kms:Decrypt` on that key, and you decide who gets it. Disable the key, and within a few minutes nobody can read the files it protects anymore. Every use of the key also shows up in CloudTrail. AWS still keeps the key itself in KMS, though. That isn't enough for patient data, as the exercise ["Keys for the practice"](../../basics/data-protection/#a-decision-per-member) in [chapter 1.5](../../basics/data-protection/) shows.

## Data keys

A KMS key never leaves KMS, and KMS encrypts at most 4 KB with it directly. For a file, S3 therefore asks KMS for a **data key** with `GenerateDataKey`. KMS returns it twice, once in plaintext and once encrypted under the KMS key. S3 encrypts the file with the plaintext key, forgets it and stores the encrypted data key next to the file. To read the file, S3 sends the encrypted data key to KMS with `Decrypt`. KMS checks the permissions of the role that reads and only then returns the plaintext data key. This method is called envelope encryption.

Without further settings, S3 calls KMS for every file. With a **bucket key**, S3 gets an intermediate key for the bucket from KMS and derives the data keys of many files from it for a while. According to AWS, this cuts the cost of requests to KMS considerably.

![On the left are the portal, which uploads a file, and the function coe-abc-files, which reads every new file. Both work with LabRole. In the middle is the bucket coe-abc-files in S3 with the default encryption SSE-KMS and a bucket key. When the portal uploads a file with PutObject, S3 gets a data key from KMS with GenerateDataKey. KMS returns it once in plaintext and once encrypted. S3 encrypts the content with the data key and stores the encrypted data key next to the object. S3 forgets the plaintext. When the function reads the file with GetObject, S3 sends the encrypted data key to KMS with Decrypt. KMS checks the permissions and only then returns the data key. On the right is the KMS key alias/coe-abc. It never leaves KMS. Its key policy gives access to the account and to CloudTrail, its material rotates once a year, it is billed by the month, and KMS deletes it only after a waiting period of 7 to 30 days. Notice that the bucket key saves many requests to KMS, because S3 uses one intermediate key for many objects.](../../../../assets/figures/en/p7c2-keys.svg)

## Your own key

Create your key with the CLI, just as you created the repository in part 6. It has to survive every `tofu destroy`, because the files in the bucket stay across all sessions. If the key lived in the stack, every teardown would schedule it for deletion, and nobody could read the files of earlier sessions anymore.

```bash
KEY=$(aws kms create-key --description "Files and trail of coe-abc" \
  --tags TagKey=course,TagValue=coe TagKey=owner,TagValue=abc TagKey=part,TagValue=7 \
  --query KeyMetadata.KeyId --output text)
aws kms create-alias --alias-name alias/coe-abc --target-key-id $KEY
aws kms enable-key-rotation --key-id $KEY
aws kms get-key-rotation-status --key-id $KEY
```

The **alias** `alias/coe-abc` is a name for the key that you use in code and commands instead of its ID. With **rotation**, KMS creates new key material every year. KMS encrypts new data with the new material and keeps the old material for decryption. The ID of the key stays the same, so nothing else has to change.

Who may use a key is set by its **key policy**. It is the one policy that always applies to KMS. Unless it contains a statement that brings in IAM, no IAM permission helps a role. You keep the policy as code in the file `keys.tf` of the module `operations`. The module reads the key itself with a data source:

::code{file="examples/tofu/modules/operations/keys.tf"}

The statement `Account` gives the account full rights on the key and leaves the rest to IAM. In the lab, this gives your role `voclabs` and `LabRole` access. Without this statement, not even you could manage the key anymore, so KMS rejects any policy that would lock you out unless you explicitly turn that safety check off. The two statements for CloudTrail allow the service to get data keys and to describe the key. Their conditions limit this to your trail and to trails of your account. When you tear down the stack, OpenTofu resets the policy to the default, which only contains the statement for the account.

## Encrypting the files

The resource `aws_s3_bucket_server_side_encryption_configuration` at the end of `keys.tf` switches the bucket of the files to SSE-KMS with your key and a bucket key. The setting only applies to files that arrive afterwards. Existing files keep their encryption until you write them again. After `tofu apply`, upload a file through the portal and compare it with an older one:

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
aws s3api list-objects-v2 --bucket coe-abc-files-$ACCOUNT --prefix uploads/ \
  --query 'sort_by(Contents, &LastModified)[].[LastModified,Key]' --output text | tail -3
aws s3api head-object --bucket coe-abc-files-$ACCOUNT --key uploads/minutes.pdf \
  --query '[ServerSideEncryption,SSEKMSKeyId,BucketKeyEnabled]'
```

The new file reports `aws:kms`, the address of your key and `true` for the bucket key, an older one `AES256` for SSE-S3. For the older file, the other two values are missing, and the CLI shows `null`. In the test, the checksum of the new file was in the table a few seconds after the upload.

The portal and the function `coe-abc-files` work with `LabRole`. The function reads every new file to compute its checksum, so it needs `kms:Decrypt`. `LabRole` has it through IAM, and the statement `Account` in the key policy allows that. Downloads keep working too. The portal hands the browser a signed link, and S3 decrypts the file with the permissions of the role that signed the link.

## Encrypting the trail

If you created the trail in [chapter 7.1](../logs/) without a key, switch it to your key now. In `audit.tf`, add the line `kms_key_id` and the entry `aws_kms_key_policy.main` in `depends_on`, as in the file of the course repo. When the trail changes, CloudTrail checks whether the key policy allows it to use the key, so OpenTofu has to set the policy first.

From then on, CloudTrail stores every log file with SSE-KMS under your key. Anyone who wants to read the logs needs `kms:Decrypt` on your key in addition to access to the bucket. The commands of the exercise "Tracks in the bucket" keep working for you, because S3 decrypts the files for your role when you download them.

## Database and table

This section is a deep dive, you don't need it for the assignment. RDS encrypts a database only when it is created. You can't encrypt an existing unencrypted database later, and you can't swap its key either. Snapshots inherit the encryption of the database, and a database restored from a snapshot inherits the encryption of the snapshot. To move to another key, you copy a snapshot with `aws rds copy-db-snapshot` and the option `--kms-key-id` and start the database from the copy. Your database stays with `aws/rds`, because its last snapshot has to stay readable for as long as you need it for the next build.

Without any setting, DynamoDB encrypts every table with an AWS owned key. Unlike with RDS, you can switch the key of a table at any time, including to a key of your own. The table of the portal holds no data that would call for it.

## Disabling and deleting

A disabled key can't be used until you enable it again. That's the emergency switch Simone Wyss asked about. `aws kms disable-key` locks all files under the key, and `aws kms enable-key` releases them again. Both commands need the ID or the address of the key, the alias isn't enough. New uploads fail right away. S3 keeps using a bucket key for a limited time without asking KMS, though. In the test, some downloads still worked during the first three minutes, and after that every one failed. The trail couldn't write any log file during that time either, and `aws cloudtrail get-trail-status` reported `KMS.DisabledException`. The event history still had the calls from that time, including failed `Decrypt` calls from S3 and `GenerateDataKey` calls from CloudTrail, all with `DisabledException`. After the key was enabled again, the trail delivered only part of the gap. Of a window of 15 minutes, a few events from the last seven minutes arrived up to 27 minutes later, and the first eight minutes were missing entirely. For the time with a disabled key, the event history is therefore the reliable source, for 90 days.

Deleting is final. That's why KMS waits 7 to 30 days after `aws kms schedule-key-deletion` before it deletes the key, 30 days if you don't say otherwise. During that time, the key is in the state `PendingDeletion`, and nobody can use it, not even to decrypt. If someone notices that data still depends on it, `aws kms cancel-key-deletion` brings it back in a disabled state. Once the waiting period is over, all data encrypted only under this key is lost for good, and not even AWS can decrypt it. At the end of assignment 7, you schedule your key for deletion.

::::exercise[Disabling the key]
Disable your key and upload a file through the portal. What does the portal show, and what does `/status` report? Starting one minute after the upload, check the state of the alarm `coe-abc-errors` every half minute until it shows `OK` again. Then enable the key again.

```bash
KEY=$(aws kms describe-key --key-id alias/coe-abc --query KeyMetadata.KeyId --output text)
aws kms disable-key --key-id $KEY
aws cloudwatch describe-alarms --alarm-names coe-abc-errors --query 'MetricAlarms[0].StateValue'
aws kms enable-key --key-id $KEY
```

:::solution
After the upload, the portal shows the error page "Internal Server Error". The log shows `KMS.DisabledException` on `PutObject`. `/status` keeps reporting `ok`, because it checks the bucket with `head_bucket` and encrypts nothing. In the tests, the very first upload failed a few seconds after `disable-key`. The alarm went off 65 to 91 seconds after the upload and was back to `OK` a minute later, even with the key still disabled. It counts the errors of each minute, and without another upload no new error came in. The first upload after `enable-key` worked right away.
:::
::::

## Cost

This section is a deep dive, you don't need it for the assignment. A customer managed key costs a monthly fee, prorated by the hour. Each of the first two rotations raises that fee, later rotations are free. KMS bills requests per 10,000. A key waiting for deletion costs nothing. With the bucket key, the requests of the portal add next to nothing per session.
