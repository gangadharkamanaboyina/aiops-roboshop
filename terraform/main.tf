locals {
  common_tags = {
    Project = var.project
    Env     = var.env
  }
}

module "vpc" {
  source = "git::https://github.com/gangadharkamanaboyina/terraform-module-vpc.git?ref=0cc4ae7"

  project              = var.project
  env                  = var.env
  vpc_cidr             = var.vpc_cidr
  public_subnet_cidrs  = var.public_subnet_cidrs
  private_subnet_cidrs = var.private_subnet_cidrs
  db_subnet_cidrs      = var.db_subnet_cidrs
  tags                 = local.common_tags
}

module "app_sg" {
  source = "git::https://github.com/gangadharkamanaboyina/terraform-module-sg.git?ref=7fe3bb3"

  project             = var.project
  env                 = var.env
  name                = "${var.project}-${var.env}-app-sg"
  vpc_id              = module.vpc.vpc_id
  ingress_ports       = [80, 443, 8080, 8090]
  ingress_cidr_blocks = [var.vpc_cidr]
  egress_ports        = [0]
  egress_cidr_blocks  = ["0.0.0.0/0"]
  tags                = local.common_tags
}

module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 20.24"

  cluster_name    = "${var.project}-${var.env}"
  cluster_version = var.cluster_version

  vpc_id                   = module.vpc.vpc_id
  subnet_ids               = module.vpc.private_subnet_ids
  control_plane_subnet_ids = module.vpc.private_subnet_ids

  cluster_endpoint_private_access      = true
  cluster_endpoint_public_access       = length(var.eks_public_access_cidrs) > 0
  cluster_endpoint_public_access_cidrs = var.eks_public_access_cidrs

  enable_cluster_creator_admin_permissions = true

  eks_managed_node_groups = {
    default = {
      name           = "${var.project}-${var.env}-ng"
      instance_types = var.node_instance_types
      min_size       = 1
      max_size       = 4
      desired_size   = var.node_desired_size
    }
  }

  tags = local.common_tags
}
