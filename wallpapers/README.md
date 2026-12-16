# Wallpaper per jam

Simpan 48 gambar wallpaper di folder ini sebelum membangun atau memasang OutFera.
Folder ini ikut dibundel bersama aplikasi; pengguna tidak dapat menambah atau
menghapus wallpaper dari panel Settings.

Gunakan dua file untuk setiap jam lokal dengan pola nama berikut:

- `00-a.webp` dan `00-b.webp` untuk pukul 00
- `01-a.webp` dan `01-b.webp` untuk pukul 01
- Lanjutkan pola yang sama sampai `23-a.webp` dan `23-b.webp` untuk pukul 23

Format yang didukung: `.webp`, `.jpg`, `.jpeg`, `.png`, dan `.bmp`. Gunakan hanya
satu file untuk setiap slot; format WebP disarankan agar ukuran paket tetap kecil.
OutFera memilih satu dari dua gambar untuk jam tersebut berdasarkan tanggal dan
jam lokal, lalu menggantinya saat memasuki jam berikutnya.
