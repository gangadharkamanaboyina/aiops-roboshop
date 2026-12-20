variable "project" {
  description = "Project identifier used in resource names and tags"
  type        = string
  default     = "aiops-roboshop"
}

variable "env" {
  description = "Environment label"
  type        = string
  default     = "dev"
}

variable "aws_region" {
  description = "AWS region (defaults to us-east-1)"
  type        = string
  default     = "us-east-1"
}

variable "instance_type" {
  description = "EC2 instance type (t3.micro is Free Tier eligible; t3.small/t3.medium use Free Plan credits faster but avoid swap thrashing)"
  type        = string
  default     = "t3.micro"
}

variable "root_volume_gb" {
  description = "Root gp3 EBS volume size in GB (max 30 GB included in AWS Free Tier)"
  type        = number
  default     = 30

  validation {
    condition     = var.root_volume_gb >= 20 && var.root_volume_gb <= 30
    error_message = "Keep root_volume_gb between 20 and 30 GB to stay within the 30 GB AWS Free Tier EBS allowance."
  }
}

variable "swap_size_gb" {
  description = "Swap file size in GB created on boot (recommended 4 GB on t3.micro)"
  type        = number
  default     = 4
}

variable "allowed_cidr" {
  description = "CIDR block allowed to access HTTP (80), AIOps API (8090), and optional Grafana/Prometheus. Pass your IP as x.x.x.x/32."
  type        = string

  validation {
    condition     = can(cidrhost(var.allowed_cidr, 0))
    error_message = "allowed_cidr must be a valid CIDR block (for example 203.0.113.10/32)."
  }
}

variable "enable_ssh" {
  description = "Allow SSH (port 22) from allowed_cidr (SSM Session Manager works without opening port 22)"
  type        = bool
  default     = false
}

variable "key_name" {
  description = "Optional existing EC2 key pair name (only needed if enable_ssh = true)"
  type        = string
  default     = ""
}

variable "repo_url" {
  description = "Git repository URL cloned on the EC2 host during bootstrap"
  type        = string
  default     = "https://github.com/gangadharkamanaboyina/aiops-roboshop.git"
}

variable "repo_ref" {
  description = "Git branch or tag deployed by bootstrap"
  type        = string
  default     = "main"
}

variable "enable_observability" {
  description = "Start Prometheus & Grafana containers too (keep false on t3.micro to avoid OOM; set true on t3.small/t3.medium)"
  type        = bool
  default     = false
}

variable "budget_alert_email" {
  description = "Optional email address to receive AWS Budget alerts at 80% and 100% of monthly_budget_usd (leave empty to skip budget resource)"
  type        = string
  default     = ""
}

variable "monthly_budget_usd" {
  description = "Monthly cost budget threshold in USD for alerting (defaults to $1 to stay within free plan)"
  type        = number
  default     = 1
}
