
# Flask API - Layanan Prediksi Masa Tanam Padi

Direktori ini berisi kode untuk API (*Application Programming Interface*) berbasis **Flask**. Layanan ini bertindak sebagai *microservice* yang bertugas menerima data kondisi tanah dan iklim bulanan, memprosesnya menggunakan model Machine Learning yang telah dilatih (`model_klasifikasi_padi.pkl`), dan mengembalikan hasil prediksi rekomendasi masa tanam.

## 🚀 Cara Menjalankan Server API

Pastikan Anda sudah berada di dalam direktori `siergy-api-ml` dan telah mengaktifkan *virtual environment* (`venv`).

1. Install dependensi (jika belum):
   ```bash
   pip install -r requirements.txt
   ```
2. Jalankan server Flask:
   ```bash
   python main.py
   # atau jika menggunakan flask run:
   # flask --app main run --debug
   ```
Server akan berjalan secara default di `http://127.0.0.1:5000`.

---

## 📖 Dokumentasi API Endpoint

### 1. Endpoint Prediksi Masa Tanam
Mengevaluasi kondisi tanah (statis) dengan data iklim (dinamis/bulanan) untuk menghasilkan rekomendasi penanaman padi.

* **URL:** `/api/prediksi`
* **Method:** `POST`
* **Content-Type:** `application/json`

#### 📥 Format Request (Body)
API mengharapkan *payload* JSON yang terdiri dari dua objek utama: `tanah` (berisi parameter N, P, K, dan pH) dan `data_iklim` (berisi *array* kondisi cuaca per bulan).

```json
{
  "tanah": {
    "N": 90,
    "P": 42,
    "K": 43,
    "ph": 6.5
  },
  "data_iklim": [
    {
      "bulan": "September",
      "suhu": 28.5,
      "kelembaban": 82.0,
      "curah_hujan": 210.5
    },
    {
      "bulan": "Oktober",
      "suhu": 29.0,
      "kelembaban": 78.5,
      "curah_hujan": 150.0
    }
  ]
}
```

#### 📤 Format Response (Success 200 OK)
Jika berhasil, API akan mengembalikan detail prediksi per bulan beserta objek `summary` yang merangkum kesimpulan akhir (cocok untuk ditampilkan langsung ke UI pengguna).

```json
{
  "status": "success",
  "data": [
    {
      "bulan": "September",
      "curah_hujan": 210.5,
      "kelembaban": 82.0,
      "status_padi": "DIREKOMENDASIKAN",
      "suhu": 28.5
    },
    {
      "bulan": "Oktober",
      "curah_hujan": 150.0,
      "kelembaban": 78.5,
      "status_padi": "TIDAK DIREKOMENDASIKAN",
      "suhu": 29.0
    }
  ],
  "summary": {
    "total_bulan_dicek": 2,
    "rekomendasi": [
      "September"
    ],
    "tidak_direkomendasikan": [
      "Oktober"
    ],
    "pesan": "Masa tanam PADI terbaik pada rentang waktu ini adalah bulan September. Sebaiknya hindari penanaman pada bulan Oktober karena cuaca kurang ideal."
  }
}
```

#### ❌ Format Response (Error 500 Internal Server Error)
Jika terjadi kesalahan pada server atau format data tidak sesuai:

```json
{
  "status": "error",
  "message": "Detail pesan error dari exception..."
}
```

## ⚙️ Integrasi Sistem
API ini didesain untuk menerima *request* secara langsung dari aplikasi *Frontend* (Next.js) atau melalui *Backend* perantara (Golang) yang bertugas menyuplai data dari *database*. Pastikan file `model_klasifikasi_padi.pkl` tersedia di dalam folder `../model/` sebelum API ini di- *hit*.
