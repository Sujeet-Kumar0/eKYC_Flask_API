#!/usr/bin/env python3
"""CDK Application entry point for KYC-API infrastructure."""

import os

import aws_cdk as cdk

from stacks.kyc_api_stack import KycApiStack

app = cdk.App()

# Get environment from context or default to development
environment = app.node.try_get_context("environment") or os.getenv(
    "ENVIRONMENT", "development"
)

# Environment-specific configurations
env_configs = {
    "development": {
        "memory_size": 2048,
        "timeout_seconds": 60,
        "log_retention_days": 3,
    },
    "staging": {
        "memory_size": 3008,
        "timeout_seconds": 60,
        "log_retention_days": 7,
    },
    "production": {
        "memory_size": 3008,
        "timeout_seconds": 60,
        "log_retention_days": 30,
    },
}

config = env_configs.get(environment, env_configs["development"])

# Create the stack
KycApiStack(
    app,
    f"KycApiStack-{environment}",
    environment=environment,
    env=cdk.Environment(
        account=os.getenv("CDK_DEFAULT_ACCOUNT"),
        region=os.getenv("CDK_DEFAULT_REGION", "ap-south-1"),
    ),
    **config,
)

app.synth()
