"""Smoke test tiap halaman dashboard dengan streamlit.testing (AppTest) dan DB sintetis."""

import shutil
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("pandas")

from streamlit.testing.v1 import AppTest  # noqa: E402

from ceksinyal import db  # noqa: E402
from ceksinyal.dashboard import app as app_mod  # noqa: E402
from ceksinyal.dashboard import data  # noqa: E402
from tests.dashboard_helpers import SERIAL_A, SERIAL_B, SERIAL_C, make_db  # noqa: E402

ENTRY = str(Path(__file__).resolve().parent.parent / "dashboard" / "streamlit_app.py")


@pytest.fixture(scope="module")
def db_path(tmp_path_factory):
    return make_db(tmp_path_factory.mktemp("app") / "sintetis.db")


@pytest.fixture
def run_app(monkeypatch, tmp_path):
    """Jalankan app dari folder kosong (tanpa config.yaml/.env/secrets milik pengembang)."""
    import streamlit as st

    st.cache_data.clear()  # cache_data hidup sepanjang proses: jangan terbawa antar-tes
    monkeypatch.chdir(tmp_path)
    for key in ("CEKSINYAL_CONFIG", "GOOGLE_CREDENTIALS_FILE", "GOOGLE_SPREADSHEET_ID",
                "CEKSINYAL_DASHBOARD_MODE", "CEKSINYAL_DASHBOARD_PUBLIC", "CEKSINYAL_DASHBOARD_DB"):
        monkeypatch.delenv(key, raising=False)

    def run(path, view=app_mod.VIEW_DETAIL, **env):
        """Tampilan awal app adalah Beranda; tes halaman teknis pindah ke "Detail lebih lanjut" dulu."""
        monkeypatch.setenv("CEKSINYAL_DASHBOARD_DB", str(path))
        for key, value in env.items():
            monkeypatch.setenv(key, value)
        at = AppTest.from_file(ENTRY, default_timeout=60)
        at.run()
        toggle = [w for w in at.get("button_group") if w.key == "tampilan"]
        if view != app_mod.VIEW_HOME and toggle:
            toggle[0].set_value(view).run()
        return at

    return run


def text_of(at) -> str:
    """Semua teks yang tampil (markdown, caption, judul, kotak info, isi tabel)."""
    parts = []
    for kind in ("title", "header", "subheader", "markdown", "caption", "info", "warning", "success", "error"):
        parts += [str(el.value) for el in getattr(at, kind)]
    parts += [el.value.to_csv() for el in at.dataframe]
    parts += [f"{m.label}={m.value}" for m in at.metric]
    parts += [str(e.label) for e in at.expander]
    return "\n".join(parts)


def test_all_pages_render_without_exception(run_app, db_path):
    at = run_app(db_path)
    assert not at.exception, at.exception
    assert [t.label for t in at.tabs] == app_mod.TABS and len(at.tabs) == 7
    text = text_of(at)
    for expected in (
        "Kos 1", "Kos 2",                                   # mode publik bawaan: alias otomatis
        "Telkomsel", "Tri", "XL",
        "Alat ukur diam",                                   # data sintetis sudah lama -> peringatan collector diam
        "✅ Baik", "⛔ Buruk", "⚠️ Cukup",                    # kategori dengan ikon + label
        "Interferensi", "Cakupan lemah",                    # diagnosis
        "Rekomendasi operator per kos", "Telkomsel.",       # perbandingan
        "Kecepatan unduh (Mbps)", "Uji yang gagal",         # kecepatan
        "Sinyal putus", "→",                                # kejadian
        "HP terputus dari laptop",                          # gangguan alat ukur tanpa rincian
        "menyembunyikan identitas sel", "Data bolong 1 kali",  # kualitas data
        "Tiga angka sinyal", "Arti tiap diagnosis",         # cara membaca
    ):
        assert expected in text, expected
    # privasi: tidak ada nama kos asli, serial, atau path laptop di mana pun
    assert "IP sumber (IP) tidak ada di laptop" in text
    for secret in ("Garden House", "Kos Melati", SERIAL_A, SERIAL_B, SERIAL_C, "budi", "192.168.", "10.0.0.5"):
        assert secret not in text, secret
    # DB sintetis punya baris lama daily_summary (bot yang sudah dihapus): app tetap terbuka dan baris itu tidak tampil
    assert "daily_summary" not in text and "2026-11-14" not in text


def test_each_tab_has_content(run_app, db_path):
    at = run_app(db_path)
    for tab in at.tabs:
        assert len(tab.children) > 0, tab.label
    charts = at.get("vega_lite_chart")
    # linimasa (2 operator x 3 besaran) + perbandingan + unduh/ping; unggah hanya 1 uji -> angka, bukan grafik
    assert len(charts) == 2 * 3 + 1 + 2
    assert any("Telkomsel" in m.label and m.value == "6,0 Mbps" for m in at.metric)


def test_private_mode_and_aliases(run_app, db_path, tmp_path):
    (tmp_path / "config.yaml").write_text(
        "dashboard:\n  public: false\n  kos_aliases:\n    Garden House: Kos A\n", encoding="utf-8")
    at = run_app(db_path)
    assert not at.exception
    text = text_of(at)
    assert "Kos A" in text and "Kos Melati" in text and "Garden House" not in text
    assert SERIAL_A not in text  # serial tidak pernah tampil, juga di mode privat
    at2 = run_app(db_path, CEKSINYAL_DASHBOARD_PUBLIC="1")  # lingkungan menimpa config
    text2 = text_of(at2)
    assert "Kos A" in text2 and "Kos Melati" not in text2 and "Kos 1" in text2


def test_filters_change_view(run_app, db_path):
    at = run_app(db_path)
    kos = next(w for w in at.multiselect if w.key == "filter_kos")
    assert kos.options == ["Kos 1", "Kos 2"]
    kos.set_value(["Kos 2"]).run()
    assert not at.exception
    text = text_of(at)
    assert "XL" in text and "Telkomsel" not in text.split("Tiga angka sinyal")[0].split("Rekomendasi")[0]
    operator = next(w for w in at.multiselect if w.key == "filter_operator")
    operator.set_value(["XL"]).run()
    rng = next(w for w in at.selectbox if w.key == "filter_rentang")
    rng.set_value("Semua data").run()
    assert not at.exception
    metric = next(w for w in at.get("button_group") if w.key == "banding_besaran")
    metric.set_value("sinr").run()
    assert not at.exception and "SINR: Baik ≥ 10 dB" in text_of(at)


def test_empty_and_missing_database(run_app, tmp_path):
    empty = tmp_path / "kosong.db"
    db.connect(empty).close()
    at = run_app(empty)
    assert not at.exception and "Belum ada data pengukuran" in text_of(at)
    at = run_app(tmp_path / "tidak-ada.db")
    assert not at.exception and "File database tidak ditemukan" in text_of(at)


def test_database_with_measurements_only(run_app, tmp_path):
    """DB yang baru berisi pengukuran (tanpa diagnosis, speedtest, event) tetap tampil di semua halaman."""
    path = tmp_path / "minimal.db"
    conn = db.connect(path)
    for i in range(30):
        db.insert_measurement(conn, {"ts": f"2026-11-15T08:{i // 6:02d}:{i % 6 * 10:02d}+00:00", "kos": "k",
                                     "device_serial": "S1", "operator": "Tri", "rat": "LTE", "rsrp": -82,
                                     "sinr": 0.0, "raw_ok": 1})
    conn.close()
    at = run_app(path)
    assert not at.exception, at.exception
    text = text_of(at)
    assert "Belum ada diagnosis" in text and "Belum ada uji kecepatan" in text
    assert "SINR selalu persis 0" in text and "Tidak ada kejadian" in text


def test_sheets_mode_without_credentials_shows_clear_error(run_app, db_path, monkeypatch):
    monkeypatch.setenv("CEKSINYAL_DASHBOARD_MODE", "sheets")
    monkeypatch.delenv("CEKSINYAL_DASHBOARD_DB", raising=False)
    at = AppTest.from_file(ENTRY, default_timeout=60)
    at.run()
    assert not at.exception and "ID spreadsheet belum diisi" in text_of(at)
    shutil.rmtree(".streamlit", ignore_errors=True)


def test_home_page_is_simple_level_view(run_app, db_path):
    at = run_app(db_path, view=app_mod.VIEW_HOME)
    assert not at.exception, at.exception
    assert len(at.tabs) == 0  # tab teknis hanya di "Detail lebih lanjut"
    toggle = next(w for w in at.get("button_group") if w.key == "tampilan")
    assert toggle.value == app_mod.VIEW_HOME and list(toggle.options) == app_mod.VIEWS
    text = text_of(at)
    for expected in ("Kos 1", "Kos 2", "Telkomsel", "Tri", "XL", "dari 5", "Arti level 1 sampai 5",
                     "Telkomsel paling jarang bermasalah", "Alat ukur tidak mengirim data"):
        assert expected in text, expected
    assert ":green[" in text or ":orange[" in text or ":red[" in text  # bar sinyal berwarna
    assert "5–4** ✅ baik · **3** ⚠️ cukup" in text  # ringkasan level di atas kartu
    assert "ET4132" not in text.split("Kos 1")[0]  # keterangan tugas besar pindah ke sidebar
    assert any("ET4132" in str(c.value) for c in at.sidebar.caption)
    for technical in ("RSRP", "RSRQ"):  # Beranda tanpa singkatan teknis (nilai dBm/SINR hanya di kalimat penyebab)
        assert technical not in text.split("Arti level")[0], technical
    for secret in ("Garden House", "Kos Melati", SERIAL_A, SERIAL_B, SERIAL_C):
        assert secret not in text, secret


def _kos_db(path, kos_list):
    conn = db.connect(path)
    for kos, serial, operator in kos_list:
        for i in range(30):
            db.insert_measurement(conn, {"ts": f"2026-11-15T08:{i // 6:02d}:{i % 6 * 10:02d}+00:00", "kos": kos,
                                         "device_serial": serial, "operator": operator, "rat": "LTE",
                                         "rsrp": -90, "sinr": 10.0, "raw_ok": 1})
    conn.close()


def test_new_kos_selected_after_reload(run_app, tmp_path):
    """Kos/operator baru setelah "Muat ulang data" otomatis terpilih; pilihan lama tidak menahannya."""
    path = tmp_path / "bertambah.db"
    _kos_db(path, [("Kos Mawar", "S1", "Tri")])
    at = run_app(path, CEKSINYAL_DASHBOARD_PUBLIC="0")
    assert not at.exception, at.exception
    kos = next(w for w in at.multiselect if w.key == "filter_kos")
    assert kos.options == ["Kos Mawar"] and kos.value == ["Kos Mawar"]

    conn = db.connect(path)
    for i in range(30):
        db.insert_measurement(conn, {"ts": f"2026-11-20T08:{i // 6:02d}:{i % 6 * 10:02d}+00:00", "kos": "Kos Anggrek",
                                     "device_serial": "S2", "operator": "XL", "rat": "LTE", "rsrp": -95,
                                     "sinr": 8.0, "raw_ok": 1})
    conn.close()
    next(b for b in at.button if b.label == "Muat ulang data").click().run()
    assert not at.exception, at.exception
    kos = next(w for w in at.multiselect if w.key == "filter_kos")
    assert kos.options == ["Kos Anggrek", "Kos Mawar"] and kos.value == ["Kos Anggrek", "Kos Mawar"]
    operator = next(w for w in at.multiselect if w.key == "filter_operator")
    assert operator.value == ["Tri", "XL"]
    # Kos Mawar berhenti 5 hari lebih awal, tetap tampil di "24 jam terakhir"
    assert "Kos Mawar" in text_of(at) and "Kos Anggrek" in text_of(at)

    # opsi tidak berubah: pilihan pengguna dipertahankan antar-rerun
    kos.set_value(["Kos Mawar"]).run()
    next(b for b in at.button if b.label == "Muat ulang data").click().run()
    assert next(w for w in at.multiselect if w.key == "filter_kos").value == ["Kos Mawar"]
    assert not at.exception


def _rec(best, tied, share, rsrp):
    return data.Recommendation("k", best, "", tied, share, rsrp)


def test_recommendation_text_tie_and_not_tie():
    tie = app_mod.recommendation_text(_rec("Telkomsel", ["Telkomsel", "Tri"], 1.0, {"Telkomsel": -68.2, "Tri": -81.4}))
    assert tie == ("Telkomsel dan Tri sama-sama jarang bermasalah; sinyal Telkomsel lebih kuat "
                   "(−68 dibanding −81 dBm).")
    assert "paling jarang" not in tie
    equal = app_mod.recommendation_text(_rec("A", ["A", "B"], 0.2, {"A": -90.0, "B": -90.2}))
    assert equal == "A dan B sama-sama sering bermasalah; kekuatan sinyalnya pun setara."
    single = app_mod.recommendation_text(_rec("Telkomsel", ["Telkomsel"], 0.9, {"Telkomsel": -80.0, "Tri": -70.0}))
    assert single == "Dari pengukuran selama ini, Telkomsel paling jarang bermasalah di kos ini."


def test_speed_chart_points_only_for_few_tests():
    import pandas as pd
    from ceksinyal.dashboard import charts

    ts = pd.date_range("2026-11-15 08:00", periods=6, freq="15min")
    tests = pd.DataFrame({"ts": list(ts[:2]) + list(ts), "seri": ["A"] * 2 + ["B"] * 6,
                          "download_mbps": [1.0, 2.0] + [5.0] * 6, "method": "light"})
    spec = charts.speed_chart(tests, "download_mbps", "Unduh", {"A": "#111111", "B": "#222222"}).to_dict()
    marks = [layer["mark"]["type"] for layer in spec["layer"]]
    assert marks.count("line") == 1 and marks.count("point") == 1
    line_data = spec["datasets"][spec["layer"][marks.index("line")]["data"]["name"]]
    assert {row["seri"] for row in line_data} == {"B"}  # seri A (2 uji) tanpa garis
    few = charts.speed_chart(tests[tests["seri"] == "A"], "download_mbps", "Unduh", {"A": "#111111"}).to_dict()
    assert [layer["mark"]["type"] for layer in few["layer"]] == ["point"]
