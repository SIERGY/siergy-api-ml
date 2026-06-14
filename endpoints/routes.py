from flask import Blueprint, jsonify, request
import joblib
import pandas as pd
import os
import numpy as np

api_bp = Blueprint("api", __name__)

model = joblib.load(os.path.join(os.path.dirname(__file__), '../model/model_klasifikasi_padi.pkl'))
# model = joblib.load(os.path.join(os.path.dirname(__file__), '../../model/model_klasifikasi_padi.pkl'))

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

        pesan = ""
        tips_mitigasi = []

        if len(bulan_rekomendasi) > 0:
            pesan = f"Secara klimatologi alami, fasa tanam PADI terbaik adalah bulan {', '.join(bulan_rekomendasi)}."
        else:
            pesan = "Tidak ada bulan yang ideal secara alami untuk menanam Padi pada rentang waktu ini."

        if len(bulan_tidak) > 0:
            pesan += f" Untuk bulan {', '.join(bulan_tidak)} berstatus Tidak Direkomendasikan oleh model ML."
            
            for iklim in data_iklim:
                if iklim.get('bulan') in bulan_tidak:
                    nama_bulan = iklim.get('bulan')
                    suhu = iklim.get('suhu')
                    lembab = iklim.get('kelembaban')
                    ch_alami = iklim.get('curah_hujan')
                    
                    max_sim_steps = 150
                    
                    arr_rainfall = np.linspace(ch_alami, ch_alami + max_sim_steps, max_sim_steps)
                    arr_N = np.linspace(N, max(40, N - (max_sim_steps * 0.5)), max_sim_steps)
                    
                    matrix_sim = np.zeros((max_sim_steps, 7))
                    matrix_sim[:, 0] = arr_N
                    matrix_sim[:, 1] = P
                    matrix_sim[:, 2] = K
                    matrix_sim[:, 3] = suhu
                    matrix_sim[:, 4] = lembab
                    matrix_sim[:, 5] = ph
                    matrix_sim[:, 6] = arr_rainfall
                    
                    # Konversi ke DataFrame SEKALI SAJA untuk dilempar ke model
                    sim_df = pd.DataFrame(
                        matrix_sim, 
                        columns=['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']
                    )
                    
                    # Tembak model ML untuk memprediksi 150 skenario sekaligus dalam 1 milidetik
                    all_predictions = model.predict(sim_df)
                    
                    # Cari indeks baris pertama yang berhasil diubah statusnya menjadi "DIREKOMENDASIKAN"
                    match_indices = np.where(all_predictions == "Direkomendasikan")[0]
                    
                    if len(match_indices) > 0:
                        best_idx = match_indices[0] # Ambil skenario penambahan paling minimal
                        
                        found_rainfall = arr_rainfall[best_idx]
                        found_N = arr_N[best_idx]
                        
                        defisit_air_mm = found_rainfall - ch_alami
                        pompa_kubik = defisit_air_mm * 10
                        persen_reduksi_urea = round(((N - found_N) / N) * 100) if N > 0 else 0
                        
                        tips_mitigasi.append({
                            "bulan": nama_bulan,
                            "defisit_air_mm": round(defisit_air_mm, 2),
                            "pompa_mandiri_kubik_per_ha": round(pompa_kubik, 2),
                            "reduksi_pupuk_nitrogen_persen": persen_reduksi_urea,
                            "narasi_solusi": (
                                f"Pada bulan {nama_bulan}, model ML menemukan bahwa kondisi cuaca yang awalnya tidak ideal dapat diubah statusnya "
                                f"menjadi LAYAK TANAM PADI jika dilakukan intervensi penambahan irigasi mandiri sebesar {round(defisit_air_mm, 2)} mm "
                                f"(setara ~{round(pompa_kubik, 2)} m³/Ha) untuk melarutkan media tanah, serta membatasi penggunaan "
                                f"pupuk Nitrogen sebesar {persen_reduksi_urea}% dari dosis normal agar mencapai zona aman pertumbuhan."
                            )
                        })
                    else:
                        tips_mitigasi.append({
                            "bulan": nama_bulan,
                            "narasi_solusi": f"Untuk bulan {nama_bulan}, model mendeteksi cuaca terlalu ekstrem sehingga disarankan lahan diistirahatkan."
                        })

        summary = {
            "total_bulan_dicek": len(hasil_prediksi),
            "rekomendasi": bulan_rekomendasi,
            "tidak_direkomendasikan": bulan_tidak,
            "pesan": pesan,
            "solusi_intervensi_padi": tips_mitigasi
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
# import numpy as np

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

#         # LOGIK SUMMARY (KESIMPULAN) 
#         bulan_rekomendasi = [item['bulan'] for item in hasil_prediksi if item['status_padi'] == "DIREKOMENDASIKAN"]
#         bulan_tidak = [item['bulan'] for item in hasil_prediksi if item['status_padi'] == "TIDAK DIREKOMENDASIKAN"]

#         pesan = ""
#         tips_mitigasi = []

#         if len(bulan_rekomendasi) > 0:
#             pesan = f"Secara klimatologi alami, fasa tanam PADI terbaik adalah bulan {', '.join(bulan_rekomendasi)}."
#         else:
#             pesan = "Tidak ada bulan yang ideal secara alami untuk menanam Padi pada rentang waktu ini."

#         if len(bulan_tidak) > 0:
#             pesan += f" Untuk bulan {', '.join(bulan_tidak)} berstatus Tidak Direkomendasikan oleh model ML."
            
#             for iklim in data_iklim:
#                 if iklim.get('bulan') in bulan_tidak:
#                     nama_bulan = iklim.get('bulan')
#                     suhu = iklim.get('suhu')
#                     lembab = iklim.get('kelembaban')
#                     ch_alami = iklim.get('curah_hujan')
                    
#                     max_sim_steps = 150
                    
#                     arr_rainfall = np.linspace(ch_alami, ch_alami + max_sim_steps, max_sim_steps)
#                     arr_N = np.linspace(N, max(40, N - (max_sim_steps * 0.5)), max_sim_steps)
                    
#                     matrix_sim = np.zeros((max_sim_steps, 7))
#                     matrix_sim[:, 0] = arr_N
#                     matrix_sim[:, 1] = P
#                     matrix_sim[:, 2] = K
#                     matrix_sim[:, 3] = suhu
#                     matrix_sim[:, 4] = lembab
#                     matrix_sim[:, 5] = ph
#                     matrix_sim[:, 6] = arr_rainfall
                    
#                     # Konversi ke DataFrame SEKALI SAJA untuk dilempar ke model
#                     sim_df = pd.DataFrame(
#                         matrix_sim, 
#                         columns=['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']
#                     )
                    
#                     # Tembak model ML untuk memprediksi 150 skenario sekaligus dalam 1 milidetik
#                     all_predictions = model.predict(sim_df)
                    
#                     # Cari indeks baris pertama yang berhasil diubah statusnya menjadi "DIREKOMENDASIKAN"
#                     match_indices = np.where(all_predictions == "Direkomendasikan")[0]
                    
#                     if len(match_indices) > 0:
#                         best_idx = match_indices[0] # Ambil skenario penambahan paling minimal
                        
#                         found_rainfall = arr_rainfall[best_idx]
#                         found_N = arr_N[best_idx]
                        
#                         defisit_air_mm = found_rainfall - ch_alami
#                         pompa_kubik = defisit_air_mm * 10
#                         persen_reduksi_urea = round(((N - found_N) / N) * 100) if N > 0 else 0
                        
#                         tips_mitigasi.append({
#                             "bulan": nama_bulan,
#                             "defisit_air_mm": round(defisit_air_mm, 2),
#                             "pompa_mandiri_kubik_per_ha": round(pompa_kubik, 2),
#                             "reduksi_pupuk_nitrogen_persen": persen_reduksi_urea,
#                             "narasi_solusi": (
#                                 f"Pada bulan {nama_bulan}, model ML menemukan bahwa kondisi cuaca yang awalnya tidak ideal dapat diubah statusnya "
#                                 f"menjadi LAYAK TANAM PADI jika dilakukan intervensi penambahan irigasi mandiri sebesar {round(defisit_air_mm, 2)} mm "
#                                 f"(setara ~{round(pompa_kubik, 2)} m³/Ha) untuk melarutkan media tanah, serta membatasi penggunaan "
#                                 f"pupuk Nitrogen sebesar {persen_reduksi_urea}% dari dosis normal agar mencapai zona aman pertumbuhan."
#                             )
#                         })
#                     else:
#                         tips_mitigasi.append({
#                             "bulan": nama_bulan,
#                             "narasi_solusi": f"Untuk bulan {nama_bulan}, model mendeteksi cuaca terlalu ekstrem sehingga disarankan lahan diistirahatkan."
#                         })

#         summary = {
#             "total_bulan_dicek": len(hasil_prediksi),
#             "rekomendasi": bulan_rekomendasi,
#             "tidak_direkomendasikan": bulan_tidak,
#             "pesan": pesan,
#             "solusi_intervensi_padi": tips_mitigasi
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
