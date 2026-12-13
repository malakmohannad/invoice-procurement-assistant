from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str = ""
    openai_base_url: str = "https://api.groq.com/openai/v1"
    model: str = "openai/gpt-oss-20b"
    database_url: str = "postgresql://invoice:invoice@localhost:5432/invoice"
    qdrant_url: str = "http://localhost:6333"
    data_dir: str = "data/raw"
    images_dir: str = "data/raw/images"
    splits_dir: str = "data/splits"
    policies_dir: str = "policies"
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    embedding_model: str = "nvidia/nemotron-3.5-embed-1b:free"
    embedding_dim: int = 2048
    policy_collection: str = "policies"
    ap_staff_key: str = "ap-staff-demo-key"
    approver_key: str = "approver-demo-key"
    approver_level: str = "finance director"
settings = Settings()