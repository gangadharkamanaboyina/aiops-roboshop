variable "project" {
  description = "Project identifier used in resource names and tags"
  type        = string
  default     = "aiops-roboshop"
}

variable "env" {
  description = "Deployment environment (e.g. dev, stage, prod)"
  type        = string
  default     = "dev"
}

variable "aws_region" {
  description = "AWS region for provisioning resources"
  type        = string
  default     = "us-east-1"
}

variable "vpc_cidr" {
  description = "CIDR block for the VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidrs" {
  description = "Public subnet CIDR blocks"
  type        = list(string)
  default     = ["10.0.1.0/24", "10.0.2.0/24"]
}

variable "private_subnet_cidrs" {
  description = "Private subnet CIDR blocks for EKS worker nodes"
  type        = list(string)
  default     = ["10.0.11.0/24", "10.0.12.0/24"]
}

variable "db_subnet_cidrs" {
  description = "Private database subnet CIDR blocks"
  type        = list(string)
  default     = ["10.0.21.0/24", "10.0.22.0/24"]
}

variable "cluster_version" {
  description = "Amazon EKS Kubernetes version (standard support)"
  type        = string
  default     = "1.35"
}

variable "node_instance_types" {
  description = "EC2 instance types for the EKS managed node group"
  type        = list(string)
  default     = ["t3.medium"]
}

variable "node_min_size" {
  description = "Minimum number of EKS worker nodes"
  type        = number
  default     = 1
}

variable "node_max_size" {
  description = "Maximum number of EKS worker nodes"
  type        = number
  default     = 4
}

variable "node_desired_size" {
  description = "Desired number of EKS worker nodes"
  type        = number
  default     = 2
}

variable "eks_public_access_cidrs" {
  description = "CIDR blocks permitted to access the EKS public API endpoint (leave empty for private-only)"
  type        = list(string)
  default     = []
}

variable "service_images" {
  description = "ECR repository names to create under <project>/<service>"
  type        = list(string)
  default = [
    "catalogue",
    "user",
    "cart",
    "shipping",
    "payment",
    "frontend",
    "aiops",
    "mongodb",
    "redis",
    "mysql",
    "rabbitmq",
  ]
}

variable "ecr_image_tag_mutability" {
  description = "ECR tag mutability (use IMMUTABLE in production with SHA tags)"
  type        = string
  default     = "MUTABLE"
}

variable "ecr_max_image_count" {
  description = "Number of most recent images to retain per ECR repository"
  type        = number
  default     = 10
}
