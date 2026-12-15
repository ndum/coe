data "aws_caller_identity" "current" {}

# The functions run with LabRole, the lab allows no roles of your own
data "aws_iam_role" "lab" {
  name = "LabRole"
}

# OpenTofu packs the Python file into a zip archive, every change of the code changes its hash
data "archive_file" "files" {
  type        = "zip"
  source_file = "${path.module}/src/files.py"
  output_path = "${path.module}/build/files.zip"
}

resource "aws_cloudwatch_log_group" "files" {
  name              = "/aws/lambda/coe-${var.code}-files"
  retention_in_days = 7
}

resource "aws_lambda_function" "files" {
  function_name    = "coe-${var.code}-files"
  role             = data.aws_iam_role.lab.arn
  runtime          = "python3.14"
  handler          = "files.handler"
  filename         = data.archive_file.files.output_path
  source_code_hash = data.archive_file.files.output_base64sha256
  memory_size      = 128
  timeout          = 30

  # The lab allows at most 10 environments at the same time, both functions together keep 6 of them
  reserved_concurrent_executions = 3

  environment {
    variables = { TABLE = var.events_table }
  }

  # The log group with its retention must exist before the first call, Lambda would create one without
  depends_on = [aws_cloudwatch_log_group.files]
}

# S3 may call the function, but only for the bucket of the files in this account
resource "aws_lambda_permission" "s3" {
  statement_id   = "s3"
  action         = "lambda:InvokeFunction"
  function_name  = aws_lambda_function.files.function_name
  principal      = "s3.amazonaws.com"
  source_arn     = "arn:aws:s3:::${var.bucket}"
  source_account = data.aws_caller_identity.current.account_id
}

# Every new object under uploads/ calls the function
resource "aws_s3_bucket_notification" "files" {
  bucket = var.bucket

  lambda_function {
    lambda_function_arn = aws_lambda_function.files.arn
    events              = ["s3:ObjectCreated:*"]
    filter_prefix       = "uploads/"
  }

  depends_on = [aws_lambda_permission.s3]
}
