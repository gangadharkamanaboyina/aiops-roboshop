output "vpc_id" {
  description = "Provisioned VPC ID"
  value       = module.vpc.vpc_id
}

output "private_subnet_ids" {
  description = "Private subnet IDs hosting EKS workloads"
  value       = module.vpc.private_subnet_ids
}

output "db_subnet_ids" {
  description = "Private database subnet IDs"
  value       = module.vpc.db_subnet_ids
}

output "app_security_group_id" {
  description = "Internal application security group ID"
  value       = module.app_sg.sg_id
}

output "eks_cluster_name" {
  description = "Amazon EKS cluster name"
  value       = module.eks.cluster_name
}

output "eks_cluster_endpoint" {
  description = "Amazon EKS cluster API server endpoint"
  value       = module.eks.cluster_endpoint
}
