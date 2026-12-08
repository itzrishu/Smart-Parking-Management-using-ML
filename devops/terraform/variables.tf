variable "aws_region" {
  description = "AWS region in which the demonstration servers are created."
  type        = string
  default     = "ap-south-1"
}

variable "admin_cidr" {
  description = "Your public IPv4 address in CIDR notation; restricts SSH and web access."
  type        = string
  default     = "127.0.0.1/32"
}

variable "ssh_key_name" {
  description = "Name of an existing EC2 key pair. Keep the private key outside this repository."
  type        = string
}

variable "app_instance_type" {
  description = "EC2 instance type for the Flask application."
  type        = string
  default     = "t3.small"
}

variable "monitor_instance_type" {
  description = "EC2 instance type for Nagios."
  type        = string
  default     = "t3.micro"
}

variable "subnet_id" {
  description = "Optional subnet ID. When empty, the first subnet in the default VPC is used."
  type        = string
  default     = ""
}

variable "app_volume_size" {
  description = "Encrypted root volume size in GiB for Python and computer-vision dependencies."
  type        = number
  default     = 30
}

variable "app_port" {
  description = "TCP port used by the Flask application."
  type        = number
  default     = 5000
}