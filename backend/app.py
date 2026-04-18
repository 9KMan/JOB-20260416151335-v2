import os
import logging
from flask import Flask
from flask_socketio import SocketIO
from flask_cors import CORS
from redis import Redis
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session

from config import config

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

engine = create_engine(config.DATABASE_URL, pool_pre_ping=True, pool_size=10, max_overflow=20)
SessionLocal = scoped_session(sessionmaker(bind=engine))

redis_client = Redis(
    host=config.REDIS_HOST,
    port=config.REDIS_PORT,
    db=config.REDIS_DB,
    decode_responses=True
)

socketio = SocketIO(
    cors_allowed_origins="*",
    async_mode=config.SOCKETIO_ASYNC_MODE,
    message_queue=config.SOCKETIO_MESSAGE_QUEUE
)


def create_app():
    app = Flask(__name__)
    app.config.from_object(config)

    CORS(app, resources={r"/api/*": {"origins": "*"}})

    from routes import api_bp
    app.register_blueprint(api_bp, url_prefix="/api")

    socketio.init_app(app)

    @app.teardown_appcontext
    def shutdown_session(exception=None):
        SessionLocal.remove()

    logger.info("Application initialized successfully")
    return app


from routes import api_bp