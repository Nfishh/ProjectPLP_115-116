# Skenario 1, 2, 3, 4, 5, 7: seluruh kasus valid tipe numerik int & float
int a = 10;
int b = 4;
float x = 2.5;
float y = 1.5;

# int + int -> int
int hasil_int = a + b * 2;

# int + float -> float
float hasil_campuran = a + x;

# float + float -> float
float hasil_float = x + y;

# int dimasukkan ke variabel float (widening implisit diperbolehkan)
float konversi = a;
konversi = (a + b) - 1;

# pembagian / selalu menghasilkan float
float bagi = a / b;

# operator unary
int negatif = -a;
float negatif_f = -(x + 1);

expect hasil_int : int;
expect hasil_campuran : float;
expect hasil_float : float;
expect konversi : float;
expect bagi : float;
expect negatif : int;
expect negatif_f : float;
