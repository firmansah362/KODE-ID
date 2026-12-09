import sys
import io
import json
import tempfile
import os
import mesin


def jalankan_kode(kode, jawaban_json):
    keluaran = io.StringIO()
    masukan_lama = sys.stdin
    keluaran_lama = sys.stdout
    error_lama = sys.stderr

    try:
        jawaban = json.loads(jawaban_json)
        if not isinstance(jawaban, list):
            return "Jawaban input tidak valid."

        sys.stdin = io.StringIO(
            "\n".join(str(x) for x in jawaban) + "\n"
        )
        sys.stdout = keluaran
        sys.stderr = keluaran

        mesin.variabel.clear()
        mesin.fungsi.clear()

        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".kid",
            encoding="utf-8",
            delete=False
        ) as file:
            file.write(kode)
            nama_file = file.name

        try:
            mesin.mulai_file(nama_file)
        finally:
            os.remove(nama_file)

        return keluaran.getvalue() or "Program selesai."

    except Exception as error:
        return "Kesalahan penghubung: " + str(error)

    finally:
        sys.stdin = masukan_lama
        sys.stdout = keluaran_lama
        sys.stderr = error_lama
