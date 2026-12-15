# The bucket comes from the CLI, OpenTofu adds the policy that lets the trail write into it
data "aws_s3_bucket" "trail" {
  bucket = "coe-${var.code}-trail-${local.account}"
}

resource "aws_s3_bucket_policy" "trail" {
  bucket = data.aws_s3_bucket.trail.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "CloudTrailAclCheck"
        Effect    = "Allow"
        Principal = { Service = "cloudtrail.amazonaws.com" }
        Action    = "s3:GetBucketAcl"
        Resource  = data.aws_s3_bucket.trail.arn
        Condition = { StringEquals = { "aws:SourceArn" = local.trail_arn } }
      },
      {
        Sid       = "CloudTrailWrite"
        Effect    = "Allow"
        Principal = { Service = "cloudtrail.amazonaws.com" }
        Action    = "s3:PutObject"
        Resource  = "${data.aws_s3_bucket.trail.arn}/AWSLogs/${local.account}/*"
        Condition = {
          StringEquals = {
            "aws:SourceArn" = local.trail_arn
            "s3:x-amz-acl"  = "bucket-owner-full-control"
          }
        }
      },
    ]
  })
}

# One trail for both regions of the lab, with digest files that show whether a log was changed
resource "aws_cloudtrail" "main" {
  name                       = "coe-${var.code}-trail"
  s3_bucket_name             = data.aws_s3_bucket.trail.id
  kms_key_id                 = data.aws_kms_key.main.arn
  is_multi_region_trail      = true
  enable_log_file_validation = true

  # CloudTrail checks both policies when it creates the trail
  depends_on = [aws_s3_bucket_policy.trail, aws_kms_key_policy.main]
}
