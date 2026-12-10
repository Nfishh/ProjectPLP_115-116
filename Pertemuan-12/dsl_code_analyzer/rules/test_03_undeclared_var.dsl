# Skenario 8: Penggunaan variabel yang belum dideklarasikan (Scope Error -> FAIL)
int a = 5;

# Assignment ke variabel yang belum dideklarasikan
belum_ada = 10;

# Ekspresi menggunakan variabel yang belum dideklarasikan
int hasil = a + variabel_asing;
expect variabel_asing : int;
