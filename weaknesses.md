# Analisis Kelemahan (Project Weaknesses) - Minesweeper CV Solver

Berdasarkan tinjauan teknis pada kode sumber dan arsitektur sistem, berikut adalah titik lemah yang teridentifikasi dalam implementasi project saat ini:

### 1. Keterbatasan Logika Penyelesaian (Logic Engine)
*   **Hanya First-Order Logic:** Solver saat ini hanya mengevaluasi satu sel terhadap tetangga langsungnya. Ini efektif untuk pola sederhana, namun gagal pada pola tingkat tinggi seperti "1-2-1" atau "1-2-2-1" yang membutuhkan perbandingan antara beberapa sel numerik sekaligus untuk menentukan posisi bom.
*   **Strategi Penebakan (Guessing):** Jika tidak ada langkah aman yang tersisa, sistem menggunakan `random.choice`. Tanpa perhitungan probabilitas (misalnya menghitung sel mana yang paling kecil peluangnya menjadi bom), tingkat kegagalan pada level *Expert* (di mana tebakan seringkali diperlukan) akan sangat tinggi.

### 2. Sensitivitas Terhadap Variasi Visual (CV Robustness)
*   **Ketergantungan Template:** Sistem sangat bergantung pada gambar di folder `/templates`. Jika ada perubahan gaya grafis (misalnya: anti-aliasing yang berbeda, perubahan warna tipis, atau pergantian engine game dari Google ke Microsoft), klasifikasi kemungkinan besar akan error.
*   **Static Threshold:** Nilai threshold `0.6` pada `matchTemplate` bersifat statis. Jika rendering grafis atau resolusi berubah drastis, ini bisa menyebabkan *false positive* (salah mengidentifikasi bom/bendera), yang berujung pada kekalahan instan.

### 3. Rigiditas Grid (Spatial Decomposition)
*   **Pilihan ROI Manual:** Sistem mengasumsikan grid terbagi rata sempurna berdasarkan area yang dipilih user. Jika pilihan area meleset 1-2 pixel saja saat pemilihan, pemotongan sel di `grid_split.py` bisa "memotong" angka di tengah-tengah, sehingga klasifikasi warna/template akan berantakan.
*   **Batas Board Statis:** Sekalinya area dipilih, pengguna tidak boleh menggerakkan atau mengubah ukuran window game. Jika window bergeser sedikit saja, koordinat klik `pyautogui` akan salah sasaran dan mengeklik sel yang salah.

### 4. Efisiensi Pemrosesan (Performance)
*   **Full Scanning:** Setiap satu kali langkah (satu klik), sistem mengambil *screenshot* dan memproses **seluruh** papan board lagi dari awal. Untuk papan *Expert* yang memiliki 480 sel (30x16), ini membuang resource. Efisiensi bisa ditingkatkan jika sistem hanya memproses sel yang statusnya berubah (terbuka) setelah klik terakhir.

### 5. Keamanan & Antarmuka (Risk & Interface)
*   **Gagal-Aman (Fail-Safe):** Meskipun ada hotkey `ESC`, jika `pyautogui` sedang dalam rangkaian klik cepat, terkadang input keyboard tertunda. Ini bisa menyulitkan user untuk menghentikan bot secara instan jika bot mulai melakukan kesalahan klik beruntun.
