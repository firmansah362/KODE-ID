
import os
import sys
import ast
import operator
import re

# ==========================================
# MESIN KODEID V1.3
# NOMOR BARIS DAN STATUS KESALAHAN
# ==========================================

variabel = {}
fungsi = {}
ada_kesalahan = False

OPERASI = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.FloorDiv: operator.floordiv,
}

PERBANDINGAN = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
}


class KodeIDError(Exception):
    pass


class KesalahanBaris(Exception):
    def __init__(self, nomor_baris, pesan):
        self.nomor_baris = nomor_baris
        self.pesan = str(pesan)
        super().__init__(self.pesan)


class Kembali(Exception):
    def __init__(self, nilai):
        self.nilai = nilai


# ==========================================
# INPUT DAN KONVERSI TIPE DATA
# ==========================================

def konversi_input(nilai):
    nilai = nilai.strip()

    if nilai == "":
        return ""

    try:
        return int(nilai)
    except ValueError:
        pass

    try:
        return float(nilai)
    except ValueError:
        pass

    return nilai


def input_kodeid(pesan=""):
    hasil = input(str(pesan))
    return konversi_input(hasil)


def ubah_angka(nilai):
    if isinstance(nilai, bool):
        raise KodeIDError(
            "Nilai benar/salah tidak bisa diubah menjadi angka."
        )

    try:
        if isinstance(nilai, (int, float)):
            return nilai

        teks = str(nilai).strip()

        if teks == "":
            raise ValueError

        return int(teks)

    except ValueError:
        try:
            return float(str(nilai).strip())
        except ValueError:
            raise KodeIDError(
                "Tidak bisa mengubah nilai menjadi angka."
            )


def ubah_teks(nilai):
    return str(nilai)


# ==========================================
# OPERATOR LOGIKA
# ==========================================

def ubah_logika(teks):
    teks = re.sub(r"\bdan\b", "and", teks)
    teks = re.sub(r"\batau\b", "or", teks)
    teks = re.sub(r"\btidak\b", "not", teks)
    return teks


# ==========================================
# MEMBACA EKSPRESI
# ==========================================

def baca_nilai(teks, lingkungan=None):
    if lingkungan is None:
        lingkungan = variabel

    teks = ubah_logika(teks.strip())

    try:
        pohon = ast.parse(teks, mode="eval")
        return evaluasi(pohon.body, lingkungan)

    except KesalahanBaris:
        raise

    except KodeIDError:
        raise

    except Exception as kesalahan:
        raise KodeIDError(str(kesalahan))


def evaluasi(node, lingkungan):

    if isinstance(node, ast.Constant):
        return node.value

    if isinstance(node, ast.Name):
        if node.id in lingkungan:
            return lingkungan[node.id]

        if node.id in variabel:
            return variabel[node.id]

        raise KodeIDError(
            "Variabel tidak ditemukan: " + node.id
        )

    if isinstance(node, ast.List):
        return [
            evaluasi(x, lingkungan)
            for x in node.elts
        ]

    if isinstance(node, ast.Tuple):
        return tuple(
            evaluasi(x, lingkungan)
            for x in node.elts
        )

    if isinstance(node, ast.BinOp):
        jenis = type(node.op)

        if jenis not in OPERASI:
            raise KodeIDError(
                "Operator hitung tidak dikenal."
            )

        kiri = evaluasi(node.left, lingkungan)
        kanan = evaluasi(node.right, lingkungan)

        return OPERASI[jenis](kiri, kanan)

    if isinstance(node, ast.UnaryOp):
        nilai = evaluasi(node.operand, lingkungan)

        if isinstance(node.op, ast.USub):
            return -nilai

        if isinstance(node.op, ast.UAdd):
            return +nilai

        if isinstance(node.op, ast.Not):
            return not nilai

        raise KodeIDError("Operator tidak dikenal.")

    if isinstance(node, ast.BoolOp):
        if isinstance(node.op, ast.And):
            for bagian in node.values:
                if not evaluasi(bagian, lingkungan):
                    return False
            return True

        if isinstance(node.op, ast.Or):
            for bagian in node.values:
                if evaluasi(bagian, lingkungan):
                    return True
            return False

    if isinstance(node, ast.Compare):
        kiri = evaluasi(node.left, lingkungan)

        for jenis, pembanding in zip(
            node.ops, node.comparators
        ):
            kanan = evaluasi(pembanding, lingkungan)
            operasi = PERBANDINGAN.get(type(jenis))

            if operasi is None or not operasi(kiri, kanan):
                return False

            kiri = kanan

        return True

    if isinstance(node, ast.Subscript):
        objek = evaluasi(node.value, lingkungan)
        indeks = evaluasi(node.slice, lingkungan)
        return objek[indeks]

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise KodeIDError(
                "Pemanggilan fungsi tidak valid."
            )

        nama = node.func.id

        argumen = [
            evaluasi(x, lingkungan)
            for x in node.args
        ]

        if nama in fungsi:
            return panggil_fungsi(nama, argumen)

        bawaan = {
            "input": input_kodeid,
            "angka": ubah_angka,
            "teks": ubah_teks,
            "panjang": lambda x: len(x),
            "huruf_besar": lambda x: str(x).upper(),
            "huruf_kecil": lambda x: str(x).lower(),
            "kapital": lambda x: str(x).capitalize(),
            "ganti": lambda x, a, b: str(x).replace(
                str(a), str(b)
            ),
            "potong": lambda x: str(x).strip(),
            "jenis": lambda x: type(x).__name__,
            "tambah": tambah_data,
            "hapus": hapus_data,
            "baca": baca_file,
            "simpan": simpan_file,
        }

        if nama in bawaan:
            return bawaan[nama](*argumen)

        raise KodeIDError(
            "Fungsi tidak ditemukan: " + nama
        )

    raise KodeIDError("Ekspresi tidak didukung.")


# ==========================================
# DAFTAR
# ==========================================

def tambah_data(daftar, nilai):
    daftar.append(nilai)
    return daftar


def hapus_data(daftar, indeks):
    del daftar[indeks]
    return daftar


# ==========================================
# FILE
# ==========================================

def baca_file(nama):
    with open(str(nama), "r", encoding="utf-8") as file:
        return file.read()


def simpan_file(nama, isi):
    with open(str(nama), "w", encoding="utf-8") as file:
        file.write(str(isi))

    return "File berhasil disimpan!"


# ==========================================
# MEMBACA BLOK
# ==========================================

def teks_baris(baris):
    if isinstance(baris, tuple):
        return baris[1]
    return baris


def ambil_blok(baris, awal):
    hasil = []
    tingkat = 1
    i = awal

    while i < len(baris):
        teks = teks_baris(baris[i]).strip()

        if (
            (teks.startswith("jika ") and teks.endswith(" maka"))
            or (teks.startswith("ulang ") and teks.endswith(" kali"))
            or (teks.startswith("selama ") and teks.endswith(" lakukan"))
            or teks.startswith("fungsi ")
            or teks == "coba"
        ):
            tingkat += 1

        if teks == "selesai":
            tingkat -= 1

            if tingkat == 0:
                return hasil, i + 1

        hasil.append(baris[i])
        i += 1

    raise KodeIDError(
        "Blok belum ditutup dengan selesai."
    )


# ==========================================
# MENJALANKAN PERINTAH
# ==========================================

def jalankan(
    baris,
    lingkungan=None,
    teruskan_kesalahan=False
):
    global ada_kesalahan

    if lingkungan is None:
        lingkungan = variabel

    if baris and not isinstance(baris[0], tuple):
        baris = [
            (nomor, teks)
            for nomor, teks in enumerate(baris, 1)
        ]

    i = 0

    while i < len(baris):

        nomor_baris, teks_asli = baris[i]
        perintah = teks_asli.strip()
        i += 1

        if not perintah or perintah.startswith("#"):
            continue

        try:

            # KONDISI BEBERAPA BARIS
            if (
                perintah.startswith("jika ")
                and perintah.endswith(" maka")
            ):
                isi, i = ambil_blok(baris, i)
                kondisi = perintah[5:-5].strip()

                bagian_jika = []
                bagian_tidak = []
                tujuan = bagian_jika
                tingkat = 0

                for baris_blok in isi:
                    teks = teks_baris(baris_blok).strip()

                    if teks == "kalau tidak" and tingkat == 0:
                        tujuan = bagian_tidak
                        continue

                    if (
                        (teks.startswith("jika ") and teks.endswith(" maka"))
                        or (teks.startswith("ulang ") and teks.endswith(" kali"))
                        or (teks.startswith("selama ") and teks.endswith(" lakukan"))
                        or teks.startswith("fungsi ")
                        or teks == "coba"
                    ):
                        tingkat += 1

                    if teks == "selesai":
                        tingkat -= 1

                    tujuan.append(baris_blok)

                if baca_nilai(kondisi, lingkungan):
                    jalankan(
                        bagian_jika,
                        lingkungan,
                        teruskan_kesalahan
                    )

                elif bagian_tidak:
                    jalankan(
                        bagian_tidak,
                        lingkungan,
                        teruskan_kesalahan
                    )

                continue

            # PERULANGAN JUMLAH
            if (
                perintah.startswith("ulang ")
                and perintah.endswith(" kali")
            ):
                jumlah = baca_nilai(
                    perintah[6:-5].strip(),
                    lingkungan
                )

                isi, i = ambil_blok(baris, i)

                if not isinstance(jumlah, int) or isinstance(jumlah, bool):
                    raise KodeIDError(
                        "Jumlah ulang harus angka bulat."
                    )

                if jumlah < 0:
                    raise KodeIDError(
                        "Jumlah ulang tidak boleh negatif."
                    )

                if jumlah > 100000:
                    raise KodeIDError(
                        "Jumlah ulang terlalu besar."
                    )

                for _ in range(jumlah):
                    jalankan(
                        isi,
                        lingkungan,
                        teruskan_kesalahan
                    )

                continue

            # PERULANGAN SELAMA
            if (
                perintah.startswith("selama ")
                and perintah.endswith(" lakukan")
            ):
                kondisi = perintah[7:-8].strip()
                isi, i = ambil_blok(baris, i)
                batas = 0

                while baca_nilai(kondisi, lingkungan):
                    jalankan(
                        isi,
                        lingkungan,
                        teruskan_kesalahan
                    )

                    batas += 1

                    if batas >= 100000:
                        raise KodeIDError(
                            "Perulangan terlalu lama."
                        )

                continue

            # MEMBUAT FUNGSI
            if (
                perintah.startswith("fungsi ")
                and perintah.endswith(")")
            ):
                isi, i = ambil_blok(baris, i)

                kepala = perintah[7:].strip()
                nama, parameter = kepala.split("(", 1)

                nama = nama.strip()
                parameter = parameter[:-1].strip()

                daftar_parameter = [
                    x.strip()
                    for x in parameter.split(",")
                    if x.strip()
                ]

                if not nama.isidentifier():
                    raise KodeIDError(
                        "Nama fungsi tidak valid."
                    )

                fungsi[nama] = (daftar_parameter, isi)
                continue

            # KEMBALI
            if perintah.startswith("kembali "):
                raise Kembali(
                    baca_nilai(
                        perintah[8:],
                        lingkungan
                    )
                )

            # KELUAR
            if perintah == "keluar":
                raise SystemExit

            # BERSIHKAN
            if perintah == "bersihkan":
                os.system("clear")
                continue

            # TULIS
            if perintah.startswith("tulis "):
                print(
                    baca_nilai(
                        perintah[6:].strip(),
                        lingkungan
                    )
                )
                continue

            # HITUNG
            if perintah.startswith("hitung "):
                print(
                    baca_nilai(
                        perintah[7:],
                        lingkungan
                    )
                )
                continue

            # KONDISI SATU BARIS
            if (
                perintah.startswith("jika ")
                and " maka " in perintah
            ):
                kondisi, aksi = perintah[5:].split(
                    " maka ", 1
                )

                if baca_nilai(kondisi, lingkungan):
                    jalankan(
                        [(nomor_baris, aksi)],
                        lingkungan,
                        teruskan_kesalahan
                    )

                continue

            # PENANGANAN KESALAHAN
            if perintah == "coba":
                isi, i = ambil_blok(baris, i)

                bagian_coba = []
                bagian_tangkap = []
                tujuan = bagian_coba
                tingkat = 0

                for baris_blok in isi:
                    teks = teks_baris(baris_blok).strip()

                    if teks == "tangkap" and tingkat == 0:
                        tujuan = bagian_tangkap
                        continue

                    if (
                        (teks.startswith("jika ") and teks.endswith(" maka"))
                        or (teks.startswith("ulang ") and teks.endswith(" kali"))
                        or (teks.startswith("selama ") and teks.endswith(" lakukan"))
                        or teks.startswith("fungsi ")
                        or teks == "coba"
                    ):
                        tingkat += 1

                    if teks == "selesai":
                        tingkat -= 1

                    tujuan.append(baris_blok)

                try:
                    jalankan(
                        bagian_coba,
                        lingkungan,
                        True
                    )

                except Kembali:
                    raise

                except Exception:
                    if bagian_tangkap:
                        jalankan(
                            bagian_tangkap,
                            lingkungan,
                            teruskan_kesalahan
                        )

                continue

            # VARIABEL
            if "=" in perintah:
                bagian = perintah.split("=", 1)

                nama = bagian[0].strip()
                nilai = bagian[1].strip()

                if not nama.isidentifier():
                    raise KodeIDError(
                        "Nama variabel tidak valid."
                    )

                lingkungan[nama] = baca_nilai(
                    nilai,
                    lingkungan
                )
                continue

            raise KodeIDError(
                "Perintah tidak dikenal: " + perintah
            )

        except (Kembali, SystemExit):
            raise

        except Exception as kesalahan:

            if teruskan_kesalahan:
                if isinstance(kesalahan, KesalahanBaris):
                    raise

                raise KesalahanBaris(
                    nomor_baris,
                    kesalahan
                ) from kesalahan

            ada_kesalahan = True

            if isinstance(kesalahan, KesalahanBaris):
                print(
                    "Kesalahan pada baris "
                    + str(kesalahan.nomor_baris) + ":"
                )
                print(kesalahan.pesan)

            else:
                print(
                    "Kesalahan pada baris "
                    + str(nomor_baris) + ":"
                )
                print(kesalahan)


# ==========================================
# MEMANGGIL FUNGSI
# ==========================================

def panggil_fungsi(nama, argumen):
    parameter, isi = fungsi[nama]

    if len(parameter) != len(argumen):
        raise KodeIDError(
            "Jumlah parameter tidak sesuai."
        )

    lingkungan_lokal = dict(variabel)

    for nama_parameter, nilai in zip(parameter, argumen):
        lingkungan_lokal[nama_parameter] = nilai

    try:
        jalankan(
            isi,
            lingkungan_lokal,
            True
        )

    except Kembali as hasil:
        return hasil.nilai

    return None


# ==========================================
# MENJALANKAN FILE KID
# ==========================================

def mulai_file(nama_file):
    global ada_kesalahan

    ada_kesalahan = False

    try:
        with open(
            nama_file,
            "r",
            encoding="utf-8"
        ) as file:
            jalankan(file.readlines())

        if not ada_kesalahan:
            print("Program KodeID selesai.")

    except SystemExit:
        if not ada_kesalahan:
            print("Program KodeID selesai.")

    except Exception as kesalahan:
        if isinstance(kesalahan, KesalahanBaris):
            print(
                "Kesalahan pada baris "
                + str(kesalahan.nomor_baris) + ":"
            )
            print(kesalahan.pesan)
        else:
            print("Kesalahan program:", kesalahan)


# ==========================================
# MESIN INTERAKTIF
# ==========================================

def mulai_mesin():
    print("=== MESIN KODEID V1.3 ===")
    print("Ketik 'keluar' untuk berhenti.")

    while True:
        try:
            perintah = input("\n> ")
            teks = perintah.strip()

            if teks == "keluar":
                print("Mesin KodeID dihentikan.")
                break

            if (
                (teks.startswith("jika ") and teks.endswith(" maka"))
                or (teks.startswith("ulang ") and teks.endswith(" kali"))
                or (teks.startswith("selama ") and teks.endswith(" lakukan"))
                or teks.startswith("fungsi ")
                or teks == "coba"
            ):
                kumpulan = [perintah]
                tingkat = 1

                while tingkat > 0:
                    baris_baru = input("... ")
                    kumpulan.append(baris_baru)
                    teks_baru = baris_baru.strip()

                    if (
                        (teks_baru.startswith("jika ") and teks_baru.endswith(" maka"))
                        or (teks_baru.startswith("ulang ") and teks_baru.endswith(" kali"))
                        or (teks_baru.startswith("selama ") and teks_baru.endswith(" lakukan"))
                        or teks_baru.startswith("fungsi ")
                        or teks_baru == "coba"
                    ):
                        tingkat += 1

                    if teks_baru == "selesai":
                        tingkat -= 1

                jalankan(kumpulan)

            else:
                jalankan([perintah])

        except SystemExit:
            print("Mesin KodeID dihentikan.")
            break

        except KeyboardInterrupt:
            print(
                "\nGunakan 'keluar' untuk berhenti."
            )

        except Exception as kesalahan:
            print("Kesalahan:", kesalahan)


# ==========================================
# PROGRAM UTAMA
# ==========================================

if __name__ == "__main__":

    if len(sys.argv) > 1:
        mulai_file(sys.argv[1])
    else:
        mulai_mesin()
