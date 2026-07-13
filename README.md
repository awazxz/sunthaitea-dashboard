# Sun Thai Tea — Sales Forecasting Dashboard

Aplikasi web forecasting penjualan (SARIMA vs SARIMAX) untuk Sun Thai Tea.
Proyek ini dibagi jadi 2 bagian:

```
Forecasting/
├── backend/     FastAPI + model forecasting (Python)
└── frontend/    Dashboard (HTML/CSS/JS) — sudah ada sebelumnya, sekarang
                 disambungkan ke backend lewat API
```

## 1. Menjalankan Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Setelah jalan, buka `http://localhost:8000/docs` untuk melihat dokumentasi
API interaktif (Swagger UI) — otomatis dibuat oleh FastAPI.

### Endpoint yang tersedia

| Method | Endpoint                | Fungsi                                                              |
|--------|--------------------------|-----------------------------------------------------------------------|
| GET    | `/api/health`            | Cek server hidup                                                    |
| GET    | `/api/data`               | Data historis yang sudah dibersihkan (JSON)                          |
| GET    | `/api/forecast`           | Hasil forecast SARIMA vs SARIMAX (dari cache; hitung sekali jika belum ada) |
| POST   | `/api/forecast/refresh`   | Hitung ulang forecast dari awal & update cache (±30–60 detik)         |

Hasil forecast di-cache ke `backend/data/forecast_cache.json` supaya tidak
perlu menjalankan grid search (proses yang berat) di setiap request.
Panggil `/api/forecast/refresh` (lewat tombol "Refresh Forecast" di halaman
Analytics, atau langsung lewat `/docs`) setiap kali ada data baru.

### Struktur kode backend

```
backend/app/
├── data_processing.py   # load & bersihkan dataset (.xls/.xlsx/.csv)
├── model.py             # grid search SARIMA & SARIMAX (1 loop, 1 kriteria: MAPE)
├── forecast.py          # evaluasi model + forecast ke depan (exogenous musiman)
├── cache.py             # cache hasil forecast ke file JSON
└── main.py              # FastAPI app & routing
```

## 2. Menjalankan Frontend

Frontend adalah file statis biasa (tidak perlu build step). Cara paling
mudah: buka `frontend/index.html` lewat Live Server di VSCode, atau:

```bash
cd frontend
python -m http.server 5500
```

lalu buka `http://localhost:5500`.

**Penting:** pastikan backend (`http://localhost:8000`) sudah jalan
duluan, karena semua halaman sekarang mengambil data lewat API — bukan
lagi membaca file CSV statis di folder `data/`.

Konfigurasi URL API ada di satu tempat: `frontend/script/config.js`.
Untuk deployment, ubah `API_BASE_URL` ke URL backend yang sudah online
(misalnya di Render/Railway).

## 3. Rencana Deployment

- **Backend** → Render / Railway (mendukung Python penuh, tanpa batas timeout ketat)
- **Frontend** → Vercel (static hosting, cukup upload folder `frontend/`)

Setelah backend online, update `API_BASE_URL` di `config.js` ke URL
backend produksi, lalu deploy ulang frontend.

## 4. Apa yang berubah dari versi sebelumnya

- Notebook forecasting dipecah jadi modul Python yang rapi & reusable
  (bukan lagi 1 file besar dengan blok grid search yang diulang-ulang)
- Kriteria pemilihan model SARIMA/SARIMAX disatukan (MAPE test-set),
  sebelumnya di notebook ada 2 kriteria berbeda di 2 sel kode
  yang berbeda
- Nilai variabel eksogen (cuaca, promosi) untuk forecast masa depan
  sekarang diestimasi dari pola musiman per bulan, bukan sekadar
  meniru nilai hari terakhir
- Dashboard sekarang mengambil data lewat API (live), bukan file CSV
  hasil export yang dibekukan — sehingga proses forecasting benar-benar
  bisa "dijalankan ulang" dari web (relevan untuk portfolio BNSP)
