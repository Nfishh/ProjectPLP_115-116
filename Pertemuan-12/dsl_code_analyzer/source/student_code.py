"""Contoh kode Python mahasiswa untuk uji integrasi pipeline tipe numerik."""


def hitung_total_harga(harga_satuan: float, jumlah: int) -> float:
    subtotal: float = harga_satuan * jumlah
    ongkir: int = 15000
    total = subtotal + ongkir
    return total


def hitung_rata_rata(nilai_a: int, nilai_b: int) -> int:
    # Pembagian / di Python menghasilkan float, tidak cocok dengan anotasi -> int
    rata: int = (nilai_a + nilai_b) / 2
    return rata


def main() -> None:
    hasil_valid = hitung_total_harga(12500.5, 3)
    hasil_invalid = hitung_total_harga("12500", 2)
    print(hasil_valid, hasil_invalid)
