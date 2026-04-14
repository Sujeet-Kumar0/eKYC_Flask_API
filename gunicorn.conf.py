"""Gunicorn configuration for KYC-API production deployment."""

import multiprocessing
import os

# =============================================================================
# Server Socket
# =============================================================================
bind = f"{os.getenv('HOST', '0.0.0.0')}:{os.getenv('PORT', '8080')}"
backlog = 2048

# =============================================================================
# Worker Processes
# =============================================================================
# Use gthread worker class for thread-based concurrency
worker_class = "gthread"

# Number of worker processes
# For ML workloads, limit workers to avoid memory issues
workers = int(os.getenv("WORKERS", min(multiprocessing.cpu_count(), 4)))

# Threads per worker
threads = int(os.getenv("THREADS", 6))

# Maximum concurrent connections per worker
worker_connections = 1000

# =============================================================================
# Timeouts
# =============================================================================
# Request timeout (seconds)
timeout = int(os.getenv("REQUEST_TIMEOUT", 60))

# Graceful shutdown timeout
graceful_timeout = 30

# Keep-alive connections timeout
keepalive = 5

# =============================================================================
# Process Naming
# =============================================================================
proc_name = "kyc-api"

# =============================================================================
# Logging
# =============================================================================
# Log to stdout/stderr for container environments
accesslog = "-"
errorlog = "-"
loglevel = os.getenv("LOG_LEVEL", "info").lower()

# Access log format
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# =============================================================================
# Server Mechanics
# =============================================================================
# Daemonize the process (False for containers)
daemon = False

# PID file location
pidfile = None

# User/group to run as (handled by Docker USER directive)
user = None
group = None

# Umask for file permissions
umask = 0

# Working directory
# chdir = "/src"

# Temporary file directory
tmp_upload_dir = None

# =============================================================================
# SSL (disabled - handled by load balancer)
# =============================================================================
keyfile = None
certfile = None

# =============================================================================
# Hooks
# =============================================================================


def on_starting(server):
    """Called just before the master process is initialized."""
    pass


def on_reload(server):
    """Called to recycle workers during a reload via SIGHUP."""
    pass


def when_ready(server):
    """Called just after the server is started."""
    pass


def pre_fork(server, worker):
    """Called just before a worker is forked."""
    pass


def post_fork(server, worker):
    """Called just after a worker has been forked."""
    import gc

    gc.collect()


def post_worker_init(worker):
    """Called just after a worker has initialized the application."""
    pass


def worker_int(worker):
    """Called when a worker receives SIGINT or SIGQUIT."""
    pass


def worker_abort(worker):
    """Called when a worker receives SIGABRT."""
    pass


def pre_exec(server):
    """Called just before a new master process is forked."""
    pass


def pre_request(worker, req):
    """Called just before a worker processes the request."""
    worker.log.debug("%s %s", req.method, req.path)


def post_request(worker, req, environ, resp):
    """Called after a worker processes the request."""
    pass


def child_exit(server, worker):
    """Called in the master process after a worker has exited."""
    pass


def worker_exit(server, worker):
    """Called in the worker process just after exiting."""
    pass


def nworkers_changed(server, new_value, old_value):
    """Called when the number of workers has been changed."""
    pass


def on_exit(server):
    """Called just before exiting gunicorn."""
    pass
