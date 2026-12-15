# Every access log line of gunicorn with a status 5xx counts as one server error
resource "aws_cloudwatch_log_metric_filter" "errors" {
  name           = "coe-${var.code}-server-errors"
  log_group_name = var.log_group
  pattern        = "[client, proxy, request, status=5*, size, duration]"

  metric_transformation {
    name          = "ServerErrors"
    namespace     = "CoE/Portal"
    value         = "1"
    default_value = "0"
  }
}

resource "aws_cloudwatch_metric_alarm" "errors" {
  alarm_name          = "coe-${var.code}-errors"
  alarm_description   = "The portal of coe-${var.code} answered with a server error"
  namespace           = "CoE/Portal"
  metric_name         = "ServerErrors"
  statistic           = "Sum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [var.topic_arn]
  ok_actions          = [var.topic_arn]
}
