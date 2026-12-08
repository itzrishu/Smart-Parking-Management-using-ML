output "app_public_ip" {
  description = "Public IP address of the Smart Parking application server."
  value       = module.app_server.public_ip
}

output "monitor_public_ip" {
  description = "Public IP address of the Nagios monitoring server."
  value       = module.monitor_server.public_ip
}

output "app_url" {
  description = "HTTP URL for the application (demo use only; add TLS for real deployment)."
  value       = "http://${module.app_server.public_ip}:${var.app_port}"
}

output "nagios_url" {
  description = "HTTP URL for the Nagios dashboard."
  value       = "http://${module.monitor_server.public_ip}/nagios4"
}

output "app_private_ip" {
  description = "Private VPC address used by Nagios to check the application host."
  value       = module.app_server.private_ip
}

output "monitor_private_ip" {
  description = "Private VPC address used as the NRPE client address."
  value       = module.monitor_server.private_ip
}