"""AWS Lambda handler module for KYC-API."""

from kyc_api.app.lambda_handler.handler import handler, lambda_handler

__all__ = ["handler", "lambda_handler"]
