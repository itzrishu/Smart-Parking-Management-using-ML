variable "name" {
  type        = string
  description = "Human-readable instance name."
}

variable "ami_id" {
  type        = string
  description = "Ubuntu Server AMI ID."
}

variable "instance_type" {
  type        = string
  description = "EC2 instance size."
}

variable "subnet_id" {
  type        = string
  description = "Subnet in which to create the instance."
}

variable "security_group_ids" {
  type        = list(string)
  description = "Security groups attached to the instance."
}

variable "ssh_key_name" {
  type        = string
  description = "Existing EC2 key pair name, or empty to disable SSH key attachment."
  default     = ""
}

variable "root_volume_size" {
  type        = number
  description = "Encrypted root volume size in GiB."
}