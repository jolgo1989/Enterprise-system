import os

# Tests must never use real credentials: these values override any local .env file.
os.environ["SUPABASE_URL"] = "https://test-project.supabase.co"
os.environ["SUPABASE_SECRET_KEY"] = "sb_secret_test_key_not_real"
