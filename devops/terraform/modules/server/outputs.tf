output "instance_id" {
  value       = aws_instance.this.id
  description = "Created EC2 instance ID."
}

output "public_ip" {
  value       = aws_instance.this.public_ip
  description = "Created EC2 public IPv4 address."
}

output "private_ip" {
  value       = aws_instance.this.private_ip
  description = "Created EC2 private IPv4 address."
}