"""Flask application package.

Provides the Flask application factory and all related components.

Requirements: 4.6 - Flask application setup.
"""

from kyc_api.app.flask.app import create_app

__all__ = ["create_app"]
