#!/usr/bin/env python3
import os
import sys
import logging
from gevent import monkey
monkey.patch_all()

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

from app import create_app, socketio

app = create_app()

if __name__ == "__main__":
    host = os.getenv("FLASK_HOST", "0.0.0.0")
    port = int(os.getenv("FLASK_PORT", "5000"))

    logger.info(f"Starting server on {host}:{port}")
    socketio.run(app, host=host, port=port, debug=False)