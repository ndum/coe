output "url" {
  description = "Address of the portal behind the load balancer"
  value       = "http://${module.app.dns_name}"
}

output "db_host" {
  description = "Endpoint of the database"
  value       = module.data.db_host
}
