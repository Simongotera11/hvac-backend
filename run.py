from app import create_app
import os

app = create_app()


    
if __name__ == "__main__":
    app.run(
        debug=os.getenv('DEBUG', 'False').lower() == 'true',
        host=os.getenv('HOST', '0.0.0.0'),
        port=int(os.getenv('d_port', 5000))
    )

# from sqlalchemy import create_engine
# # from sqlalchemy.pool import NullPool
# from dotenv import load_dotenv
# import os

# # Load environment variables from .env
# load_dotenv()

# # Fetch variables
# USER = os.getenv("user")
# PASSWORD = os.getenv("password")
# HOST = os.getenv("host")
# PORT = os.getenv("port")
# DBNAME = os.getenv("dbname")

# # Construct the SQLAlchemy connection string
# DATABASE_URL = f"postgresql+psycopg2://{USER}:{PASSWORD}@{HOST}:{PORT}/{DBNAME}?sslmode=require"

# # Create the SQLAlchemy engine
# engine = create_engine(DATABASE_URL)
# # If using Transaction Pooler or Session Pooler, we want to ensure we disable SQLAlchemy client side pooling -
# # https://docs.sqlalchemy.org/en/20/core/pooling.html#switching-pool-implementations
# # engine = create_engine(DATABASE_URL, poolclass=NullPool)

# # Test the connection
# try:
#     with engine.connect() as connection:
#         print(HOST)
#         print("Connection successful!")
# except Exception as e:
#     print(f"Failed to connect: {e}")
    
# import psycopg2
# import os
# from dotenv import load_dotenv
# load_dotenv()
# PASSWORD = os.getenv("password")
# DATABASE_URL = f"postgresql://postgres.skpasjtkfzcdejplrhyz:{PASSWORD}@aws-0-us-east-1.pooler.supabase.com:5432/postgres"
# try:
#     print("Trying Session mode (port 5432)...")
#     conn = psycopg2.connect(
#         host="aws-0-us-east-1.pooler.supabase.com",
#         port=5432,
#         database="postgres",
#         user="postgres",
#         password=PASSWORD
#     )
#     print("? Session mode successful!")
#     conn.close()
# except Exception as e:
#     print(f"? Session mode failed: {e}")

# # Transaction mode - uses "postgres.PROJECT_REF" username
# try:
#     print("Trying Transaction mode (port 6543)...")
#     conn = psycopg2.connect(
#         host="aws-0-us-east-1.pooler.supabase.com",
#         port=6543,
#         database="postgres",
#         user="postgres.skpasjtkfzcdejplrhyz",
#         password=PASSWORD
#     )
#     print("? Transaction mode successful!")
#     conn.close()
# except Exception as e:
#     print(f"? Transaction mode failed: {e}")
