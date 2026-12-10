# Aturan DSL default untuk pipeline terintegrasi (Jalur B + Jalur A)
int jumlah_item = 3;
float harga_satuan = 15000.5;
float total_sementara = jumlah_item * harga_satuan;
float rata_rata = jumlah_item / 2;

expect total_sementara : float;
expect rata_rata : float;

# Menjalankan aturan pemeriksaan numerik terhadap program_info dari Tree-sitter CST
check python all;
