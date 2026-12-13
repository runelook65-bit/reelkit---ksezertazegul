# reelkit — müzik/konu reel üretim hattı

Bir proje = bir klasör (`projects/<slug>/`):
```
project.json        senaryo, ipuçları (cue), fotoğraf listesi, marka, lirik anı
assets/song.wav     44.1 kHz wav
assets/vo_a.mp3 …   sizin seslendirme kayıtlarınız (işlenmeden yerleştirilir)
assets/photos/      ham görseller  → photos_hd/ (2K, yerel Real-ESRGAN)
work/               ara dosyalar (cache'li)
```
## Komutlar
```
python3 reel.py <proje> all                # upscale→analyze→align→plan→mix→render→export→cover
python3 reel.py <proje> align plan mix     # sadece ses/zamanlama değişince
python3 reel.py <proje> sheet "[3,8,30]"   # saniyelere göre kontrol kontakt kartı (hızlı)
python3 reel.py <proje> render export      # sadece görsel değişince
```
Çıktı: `<slug>.mp4` (tam) + `<slug>-kucuk.mp4` (~24 MB, indirmesi kolay) + `cover.jpg`.
Gereksinim: `requirements.txt`; node için `NODE_PATH=$(npm root -g)` (reel.py kendisi ayarlar).

## Yeni reel akışı
1. Konu + senaryo (cümleler `s0…sN`) → Claude `project.json` taslağını yazar (cue'lar `sN`, `sN.end`, `sN.wK` + `dt` ile cümle/kelimeye bağlanır).
2. Claude cümleleri bölümlere ayırıp metni verir; **siz sesli okuyup** `assets/vo_*.mp3` olarak koyarsınız (parts: `at`/`gap`).
3. `align` → cümle/kelime zamanları (Whisper yalnızca kabaca; metin gerçek kabul edilir, sınırlar sessizlikten).
4. `plan` → timeline (cue'lar en yakın beat'e yapışır) → `mix` (şarkı yatağı, sidechain ducking, loudnorm −14 LUFS) → `render`.
5. `sheet` ile kare kontrolü; ayar → yeniden `plan mix render export`.

## Bilinen sınırlar
- Şarkı sözü kelime zamanı otomatik değil: lirik an `lyric.song_start/dur` ile elle verilir.
- Ses karışımı sayısal olarak (LUFS/peak) doğrulanır; kulakla dinleme sizde.
- Telif: şarkı/fotoğraf sorumluluğu yayıncıdadır.

## Caption şablonu
`<kanca cümlesi>` + 2-3 satır özet + CTA ("Kaydet. Direndiğin biri aklına gelirse gönder.") + 5-8 hashtag.

## Kurulum notu
Real-ESRGAN ağırlığı repoda yok: `models/RealESRGAN_x4plus.pth` dosyasını resmi Real-ESRGAN v0.1.0 release'inden indirin.
`projects/<slug>/assets/` (şarkı, ses, fotoğraf) repoya dahil edilmez; örnek: `projects/tame-impala-let-it-happen/project.json`.
