import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # Snowflake Configuration
    SNOWFLAKE_ACCOUNT = os.getenv("SNOWFLAKE_ACCOUNT", "")
    SNOWFLAKE_USERNAME = os.getenv("SNOWFLAKE_USERNAME", "")
    SNOWFLAKE_PASSWORD = os.getenv("SNOWFLAKE_PASSWORD", "")
    SNOWFLAKE_DATABASE = os.getenv("SNOWFLAKE_DATABASE", "")
    SNOWFLAKE_SCHEMA = os.getenv("SNOWFLAKE_SCHEMA", "")
    SNOWFLAKE_WAREHOUSE = os.getenv("SNOWFLAKE_WAREHOUSE", "")
    SNOWFLAKE_ROLE = os.getenv("SNOWFLAKE_ROLE", "")
    

    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
 
    FIELD_DESCRIPTIONS_CSV = "./knowledge_base/retail_field_descriptions.csv"
    FAISS_INDEX_PATH = "../faiss_index"

settings = Settings()   