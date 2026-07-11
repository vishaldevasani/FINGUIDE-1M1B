"""
Application-wide configuration.

Every secret is pulled from the environment so that no IBM credential
ever lives in source control. See .env.example for the full list of
variables a deployer needs to set.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Base configuration shared by every environment."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-key-not-for-production")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///finguide.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # IBM watsonx.ai
    WATSONX_API_KEY = os.getenv("WATSONX_API_KEY")
    WATSONX_PROJECT_ID = os.getenv("WATSONX_PROJECT_ID")
    WATSONX_URL = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")
    WATSONX_MODEL_ID = os.getenv("WATSONX_MODEL_ID", "ibm/granite-3-8b-instruct")
    EMBEDDING_MODEL_ID = os.getenv("EMBEDDING_MODEL_ID", "ibm/slate-125m-english-rtrvr")

    # RAG
    FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", "documents/index/faiss_index.bin")
    FAISS_METADATA_PATH = os.getenv("FAISS_METADATA_PATH", "documents/index/metadata.json")
    RAG_TOP_K = int(os.getenv("RAG_TOP_K", 4))

    # watsonx reliability — used by app/services/watsonx_client.py
    WATSONX_TIMEOUT_SECONDS = int(os.getenv("WATSONX_TIMEOUT_SECONDS", 30))
    WATSONX_MAX_RETRIES = int(os.getenv("WATSONX_MAX_RETRIES", 2))
    WATSONX_RETRY_BACKOFF_SECONDS = float(os.getenv("WATSONX_RETRY_BACKOFF_SECONDS", 1.5))

    # CORS — comma-separated origin list; "*" (default) is fine for local/demo use
    # but should be locked down to the real deployed domain in production.
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")

    MAX_CHAT_HISTORY = int(os.getenv("MAX_CHAT_HISTORY", 50))
    MAX_MESSAGE_LENGTH = int(os.getenv("MAX_MESSAGE_LENGTH", 2000))
    DEBUG = os.getenv("DEBUG", "False") == "True"


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
