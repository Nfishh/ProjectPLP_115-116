# Skenario 9: Operasi dengan tipe atau target hasil yang tidak sesuai (FAIL)
int qty = 4;
float rate = 0.5;

# Operasi pembagian int / int menghasilkan float, tidak sesuai untuk target int
int rata = qty / 2;

# Operasi campuran (int + float) * int menghasilkan float, tidak sesuai untuk target int
int skor = (qty + rate) * 2;

# Pemeriksaan ekspektasi tipe yang salah
float nilai = 10;
expect nilai : int;

# Pemeriksaan operasi Python pada source code yang terhubung (mis. str + float)
check python operations;
