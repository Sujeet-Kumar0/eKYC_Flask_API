"""CDK Stack for KYC-API Lambda deployment.

This stack creates:
- Lambda function with Docker container image
- API Gateway REST API
- CloudWatch Log Group with retention
- IAM roles and policies
"""

from __future__ import annotations

from aws_cdk import (
    Duration,
    RemovalPolicy,
    Stack,
    aws_apigateway as apigw,
    aws_ecr_assets as ecr_assets,
    aws_iam as iam,
    aws_lambda as lambda_,
    aws_logs as logs,
)
from constructs import Construct


class KycApiStack(Stack):
    """CDK Stack for KYC-API Lambda deployment."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        environment: str = "production",
        memory_size: int = 3008,
        timeout_seconds: int = 60,
        log_retention_days: int = 7,
        **kwargs,
    ) -> None:
        """Initialize the KYC-API stack.

        Args:
            scope: CDK scope
            construct_id: Stack identifier
            environment: Deployment environment (development, staging, production)
            memory_size: Lambda memory in MB (default 3008 for ML workloads)
            timeout_seconds: Lambda timeout in seconds
            log_retention_days: CloudWatch log retention period
            **kwargs: Additional stack properties
        """
        super().__init__(scope, construct_id, **kwargs)

        # Build Docker image from Lambda-specific Dockerfile
        docker_image = ecr_assets.DockerImageAsset(
            self,
            "KycApiImage",
            directory="..",
            file="docker/Dockerfile.lambda",
            platform=ecr_assets.Platform.LINUX_AMD64,
        )

        # Create CloudWatch Log Group
        log_group = logs.LogGroup(
            self,
            "KycApiLogGroup",
            log_group_name=f"/aws/lambda/kyc-api-{environment}",
            retention=logs.RetentionDays(log_retention_days),
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Create Lambda execution role
        lambda_role = iam.Role(
            self,
            "KycApiLambdaRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            description="Execution role for KYC-API Lambda function",
        )

        # Add basic Lambda execution permissions
        lambda_role.add_managed_policy(
            iam.ManagedPolicy.from_aws_managed_policy_name(
                "service-role/AWSLambdaBasicExecutionRole"
            )
        )

        # Add Rekognition permissions for face matching
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "rekognition:CompareFaces",
                    "rekognition:DetectFaces",
                ],
                resources=["*"],
            )
        )

        # Add Secrets Manager permissions
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "secretsmanager:GetSecretValue",
                ],
                resources=[
                    f"arn:aws:secretsmanager:{self.region}:{self.account}:secret:kyc-api/*"
                ],
            )
        )

        # Create Lambda function
        handler = lambda_.DockerImageFunction(
            self,
            "KycApiHandler",
            function_name=f"kyc-api-{environment}",
            code=lambda_.DockerImageCode.from_ecr(
                repository=docker_image.repository,
                tag_or_digest=docker_image.image_tag,
            ),
            memory_size=memory_size,
            timeout=Duration.seconds(timeout_seconds),
            environment={
                "ENVIRONMENT": environment,
                "LOG_LEVEL": "INFO" if environment == "production" else "DEBUG",
                "AWS_REGION": self.region,
            },
            role=lambda_role,
            log_group=log_group,
            description="KYC-API - Document OCR and Face Matching Service",
        )

        # Create API Gateway REST API
        api = apigw.LambdaRestApi(
            self,
            "KycApi",
            rest_api_name=f"kyc-api-{environment}",
            handler=handler,
            proxy=True,
            deploy_options=apigw.StageOptions(
                stage_name=environment,
                logging_level=apigw.MethodLoggingLevel.INFO,
                data_trace_enabled=environment != "production",
                metrics_enabled=True,
                throttling_rate_limit=100,
                throttling_burst_limit=200,
            ),
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS if environment != "production" else [],
                allow_methods=["GET", "POST", "OPTIONS"],
                allow_headers=["Content-Type", "X-Client-ID", "X-Correlation-ID"],
            ),
        )

        # Output the API endpoint
        from aws_cdk import CfnOutput

        CfnOutput(
            self,
            "ApiEndpoint",
            value=api.url,
            description="KYC-API endpoint URL",
        )

        CfnOutput(
            self,
            "LambdaFunctionArn",
            value=handler.function_arn,
            description="Lambda function ARN",
        )
