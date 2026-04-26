from flask import Flask, jsonify
from endpoints import api_bp
from flask_cors import CORS

app = Flask(__name__)

app.register_blueprint(api_bp)
CORS(app) 

@app.get('/')
def home():
    return jsonify({"message": "Selamat datang di API Rekomendasi Tanaman!"})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
