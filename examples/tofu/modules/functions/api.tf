data "archive_file" "stats" {
  type        = "zip"
  source_file = "${path.module}/src/stats.py"
  output_path = "${path.module}/build/stats.zip"
}

resource "aws_cloudwatch_log_group" "stats" {
  name              = "/aws/lambda/coe-${var.code}-stats"
  retention_in_days = 7
}

resource "aws_lambda_function" "stats" {
  function_name                  = "coe-${var.code}-stats"
  role                           = data.aws_iam_role.lab.arn
  runtime                        = "python3.14"
  handler                        = "stats.handler"
  filename                       = data.archive_file.stats.output_path
  source_code_hash               = data.archive_file.stats.output_base64sha256
  memory_size                    = 128
  timeout                        = 10
  reserved_concurrent_executions = 3

  environment {
    variables = { TABLE = var.events_table }
  }

  depends_on = [aws_cloudwatch_log_group.stats]
}

resource "aws_apigatewayv2_api" "http" {
  name          = "coe-${var.code}-api"
  protocol_type = "HTTP"

  # Only pages of the portal may read the answers in the browser
  cors_configuration {
    allow_origins = [var.origin]
    allow_methods = ["GET"]
    max_age       = 300
  }
}

resource "aws_apigatewayv2_integration" "stats" {
  api_id                 = aws_apigatewayv2_api.http.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.stats.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "stats" {
  api_id    = aws_apigatewayv2_api.http.id
  route_key = "GET /stats"
  target    = "integrations/${aws_apigatewayv2_integration.stats.id}"
}

# The stage $default publishes every change at once, more than 5 requests per second get the answer 429
resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.http.id
  name        = "$default"
  auto_deploy = true

  default_route_settings {
    throttling_rate_limit  = 5
    throttling_burst_limit = 10
  }
}

# API Gateway may call the function, but only for the route GET /stats of this API
resource "aws_lambda_permission" "api" {
  statement_id  = "api"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.stats.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.http.execution_arn}/*/GET/stats"
}
