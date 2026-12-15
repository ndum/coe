output "dns_name" {
  value = aws_lb.portal.dns_name
}

output "cluster" {
  value = aws_ecs_cluster.main.name
}

output "service" {
  value = aws_ecs_service.portal.name
}

output "log_group" {
  value = aws_cloudwatch_log_group.portal.name
}
