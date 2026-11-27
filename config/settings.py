
from pydantic import SecretStr, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    BOT_TOKEN: SecretStr

    ADMIN_IDS: list[int] = Field(min_length=1) # фейл якщо запуск без адміна

    DATABASE_URL: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


# Єдиний екземпляр конфігурації
settings = Settings()



#load_dotenv()
#
#BOT_TOKEN = os.getenv("BOT_TOKEN")
#
#if not BOT_TOKEN:
#    raise ValueError("BOT_TOKEN не знайдено у .env")
#