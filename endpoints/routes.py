from flask import Blueprint, jsonify, request
import joblib
import pandas as pd
import os

api_bp = Blueprint("api", __name__)

model = joblib.load(os.path.join(os.path.dirname(__file__), '../model/model_klasifikasi_padi.pkl'))

@api_bp.post('/api/prediksi')
def prediksi_masa_tanam():
    try:
        data = request.json
        
        tanah = data.get('tanah', {})
        N = tanah.get('N')
        P = tanah.get('P')
        K = tanah.get('K')
        ph = tanah.get('ph')
        
        data_iklim = data.get('data_iklim', [])
        
        hasil_prediksi = []

        for iklim in data_iklim:
            nama_bulan = iklim.get('bulan')
            suhu = iklim.get('suhu')
            lembab = iklim.get('kelembaban')
            curah_hujan = iklim.get('curah_hujan')
            
            input_df = pd.DataFrame(
                [[N, P, K, suhu, lembab, ph, curah_hujan]],
                columns=['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']
            )

            prediksi = model.predict(input_df)[0]

            status = str(prediksi).upper()

            hasil_prediksi.append({
                "bulan": nama_bulan,
                "curah_hujan": curah_hujan,
                "status_padi": status,
                "suhu": suhu,
                "kelembaban": lembab
            })

        # LOGIK SUMMARY (KESIMPULAN)
        bulan_rekomendasi = [item['bulan'] for item in hasil_prediksi if item['status_padi'] == "DIREKOMENDASIKAN"]
        bulan_tidak = [item['bulan'] for item in hasil_prediksi if item['status_padi'] == "TIDAK DIREKOMENDASIKAN"]

        if len(bulan_rekomendasi) > 0:
            pesan = f"Masa tanam PADI terbaik pada rentang waktu ini adalah bulan {', '.join(bulan_rekomendasi)}."
            if len(bulan_tidak) > 0:
                pesan += f" Sebaiknya hindari penanaman pada bulan {', '.join(bulan_tidak)} karena cuaca kurang ideal."
        else:
            pesan = "Tidak ada bulan yang direkomendasikan untuk menanam Padi pada rentang waktu yang Anda pilih. Pertimbangkan untuk rotasi ke tanaman palawija."

        summary = {
            "total_bulan_dicek": len(hasil_prediksi),
            "rekomendasi": bulan_rekomendasi,
            "tidak_direkomendasikan": bulan_tidak,
            "pesan": pesan
        }

        return jsonify({
            "status": "success", 
            "data": hasil_prediksi,
            "summary": summary
        })

    except Exception as e:
        import traceback
        traceback.print_exc() 
        return jsonify({"status": "error", "message": str(e)}), 500


# PRODUCTION-READY VERSION (Dengan caching model dan download dari EdgeStore)
# from flask import Blueprint, jsonify, request
# import joblib
# import pandas as pd
# import requests
# import os
# import tempfile

# api_bp = Blueprint("api", __name__)

# MODEL_URL = "https://files.edgestore.dev/vqmsdhnhq3mhf492/skripsi/_public/model_klasifikasi_padi.pkl"

# _model_cache = None

# import tempfile

# def get_model():
#     global _model_cache
#     if _model_cache is None:
#         print("Downloading model from EdgeStore...")
#         response = requests.get(MODEL_URL, timeout=30)  
#         response.raise_for_status()
        
#         with tempfile.NamedTemporaryFile(delete=False, suffix='.pkl') as tmp_file:
#             tmp_file.write(response.content)
#             temp_path = tmp_file.name
        
#         _model_cache = joblib.load(temp_path)
        
#         os.unlink(temp_path)
        
#         print("Model loaded successfully!")
#     else:
#         print("Model already in cache, using cached version.")
#     return _model_cache

# @api_bp.post('/api/prediksi')
# def prediksi_masa_tanam():
#     try:
#         data = request.json
        
#         # Parsing Data Tanah dari request
#         tanah = data.get('tanah', {})
#         N = tanah.get('N')
#         P = tanah.get('P')
#         K = tanah.get('K')
#         ph = tanah.get('ph')
        
#         data_iklim = data.get('data_iklim', [])
        
#         hasil_prediksi = []
#         model = get_model()

#         # Looping HANYA pada data iklim yang dikirim dari request
#         for iklim in data_iklim:
#             nama_bulan = iklim.get('bulan')
#             suhu = iklim.get('suhu')
#             lembab = iklim.get('kelembaban')
#             curah_hujan = iklim.get('curah_hujan')
            
#             input_df = pd.DataFrame(
#                 [[N, P, K, suhu, lembab, ph, curah_hujan]],
#                 columns=['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']
#             )

#             # Tembak ke Model
#             prediksi = model.predict(input_df)[0]
#             status = str(prediksi).upper()

#             hasil_prediksi.append({
#                 "bulan": nama_bulan,
#                 "curah_hujan": curah_hujan,
#                 "status_padi": status,
#                 "suhu": suhu,
#                 "kelembaban": lembab
#             })

#         # SUMMARY
#         bulan_rekomendasi = [item['bulan'] for item in hasil_prediksi if item['status_padi'] == "DIREKOMENDASIKAN"]
#         bulan_tidak = [item['bulan'] for item in hasil_prediksi if item['status_padi'] == "TIDAK DIREKOMENDASIKAN"]

#         if len(bulan_rekomendasi) > 0:
#             pesan = f"Masa tanam PADI terbaik pada rentang waktu ini adalah bulan {', '.join(bulan_rekomendasi)}."
#             if len(bulan_tidak) > 0:
#                 pesan += f" Sebaiknya hindari penanaman pada bulan {', '.join(bulan_tidak)} karena cuaca kurang ideal."
#         else:
#             pesan = "Tidak ada bulan yang direkomendasikan untuk menanam Padi pada rentang waktu yang Anda pilih. Pertimbangkan untuk rotasi ke tanaman palawija."

#         summary = {
#             "total_bulan_dicek": len(hasil_prediksi),
#             "rekomendasi": bulan_rekomendasi,
#             "tidak_direkomendasikan": bulan_tidak,
#             "pesan": pesan
#         }

#         return jsonify({
#             "status": "success", 
#             "data": hasil_prediksi,
#             "summary": summary
#         })

#     except Exception as e:
#         import traceback
#         traceback.print_exc() # Biar kelihatan di terminal kalau ada error
#         return jsonify({"status": "error", "message": str(e)}), 500

# PRODUCTION-READY VERSION (Dengan caching model dan download dari EdgeStore)
