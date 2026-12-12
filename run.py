from app import create_app
import os

app = create_app()

if __name__ == "__main__":
    app.run(
        debug=os.getenv('DEBUG', 'False').lower() == 'true',
        host=os.getenv('HOST', '0.0.0.0'),
        port=int(os.getenv('d_port', 5000))
    )
