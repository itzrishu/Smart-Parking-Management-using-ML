data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
}

data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }

  filter {
    name   = "architecture"
    values = ["x86_64"]
  }
}

resource "aws_security_group" "app" {
  name        = "smartparking-app"
  description = "Restricted access for Smart Parking app and NRPE agent"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    description = "SSH from administrator"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.admin_cidr]
  }

  ingress {
    description = "Flask app from administrator"
    from_port   = var.app_port
    to_port     = var.app_port
    protocol    = "tcp"
    cidr_blocks = [var.admin_cidr]
  }

  ingress {
    description     = "NRPE checks from Nagios server"
    from_port       = 5666
    to_port         = 5666
    protocol        = "tcp"
    security_groups = [aws_security_group.monitor.id]
  }

  ingress {
    description     = "Host availability checks from Nagios server"
    from_port       = -1
    to_port         = -1
    protocol        = "icmp"
    security_groups = [aws_security_group.monitor.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_security_group" "monitor" {
  name        = "smartparking-monitor"
  description = "Restricted SSH and Nagios web access"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    description = "SSH from administrator"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.admin_cidr]
  }

  ingress {
    description = "Nagios web dashboard from administrator"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = [var.admin_cidr]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

module "app_server" {
  source             = "./modules/server"
  name               = "smartparking-app"
  ami_id             = data.aws_ami.ubuntu.id
  instance_type      = var.app_instance_type
  subnet_id          = var.subnet_id != "" ? var.subnet_id : data.aws_subnets.default.ids[0]
  security_group_ids = [aws_security_group.app.id]
  ssh_key_name       = var.ssh_key_name
  root_volume_size   = var.app_volume_size
}

module "monitor_server" {
  source             = "./modules/server"
  name               = "smartparking-monitor"
  ami_id             = data.aws_ami.ubuntu.id
  instance_type      = var.monitor_instance_type
  subnet_id          = var.subnet_id != "" ? var.subnet_id : data.aws_subnets.default.ids[0]
  security_group_ids = [aws_security_group.monitor.id]
  ssh_key_name       = var.ssh_key_name
  root_volume_size   = 12
}