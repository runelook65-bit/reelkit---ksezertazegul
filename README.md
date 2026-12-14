# reelkit — müzik/konu reel üretim hattı

Sesli, 1080×1920 Instagram Reels üretir: senaryo + sizin seslendirmeniz + şarkı + fotoğraflar → beat'e kilitli kurgu, altyazı, miks, kapak, caption.

## Kurulum
```
./setup.sh                      # ffmpeg, venv, paketler, playwright, Real-ESRGAN ağırlığı
```
(Gereksinimler: Python 3.10+, Node 18+, ffmpeg. `requirements.txt` bakınız.)

## Yeni reel — 5 adım
```
python3 reel.py init projects/ornek --song sarki.mp3 --photos ~/foto   # klasör + örnek script.txt
# 1) script.txt'i yaz (şablon: templates/script.example.txt)   2) vo_a.mp3, vo_b.mp3 kaydını assets/ içine koy
python3 reel.py new  projects/ornek            # script.txt -> project.json (cue'lar, fotoğraf döngüsü, kapak otomatik)
python3 reel.py projects/ornek fast            # align→plan→mix→check→preview (540×960, ~1,5 dk) → preview.mp4
python3 reel.py projects/ornek all             # tam kalite: upscale…render, export, caption, cover
```
`all` çıktıları: `<slug>.mp4`, `<slug>-kucuk.mp4` (~20 MB), `cover.jpg`, `caption.txt`, `subs.srt`, `work/report.json`.
Ek: `formats` → 4:5 ve 1:1 sürümler. `sheet "[3,8,30]"` → o saniyelerden kare kartı.

## Komutlar / adımlar
| adım | ne yapar |
|---|---|
| `upscale` | fotoğrafları yerel Real-ESRGAN ile 2K'ya yükseltir (cache'li) |
| `analyze` | şarkıdan beat/tempo çıkarır |
| `align` | kaydı senaryoya göre cümle/kelime zamanlarına hizalar |
| `lyrics` | şarkı sözü anını bulur (`lyric_source` varsa), `project.json`'a yazar — **öneri**, sheet ile doğrulayın |
| `plan` | cue'ları beat'e yapıştırır → `timeline.json` |
| `mix` | şarkı yatağı, ducking, loudnorm −14 LUFS |
| `check` | kalite raporu: beat uyumu, LUFS/peak, kırpılma, klik, sessizlik, kullanılmayan fotoğraf, altyazı uzunluğu/hızı |
| `render` / `preview` | tam / hızlı önizleme |
| `export` | mp4 + küçük sürüm | `caption` | caption.txt + srt | `cover` | kapak |
| `batch p1 p2 -- adımlar` | birden çok projede aynı adımlar |

## script.txt biçimi
Başlıklar `# anahtar: değer`; her satır bir cümle; `---` yeni ses kaydı; etiketler: `{phone}` `{num=7:47|ETİKET}` `{wave}` `{glitch=start}` `{glitch=end}`; `[lyric search=a-b lang=en] … [/lyric]` ile şarkıdan söz anı eklenir (`İngilizce = Türkçe`, sonuna `!` = büyük).
Elle ince ayar için `project.json`: cue'lar `sN`, `sN.end`, `sN.wK` + `dt` ile bağlanır.

## Güvenli alan ve altyazı ayarları (project.json, hepsi opsiyonel)
`caption_size` (vars. 50), `caption_upper` (vars. true, BÜYÜK HARF), `caption_y` (vars. 1233; kare yüksekliğinin %64'ü), `caption_y_phone` (vars. 1360), `brand_gap` (vars. 106, marka-altyazı aralığı). Marka (`brand`) logoyu üst köşede değil, altyazının hemen altında soluk el yazısıyla gösterilir; uzun satırlar kenara taşmaması için otomatik küçülür. Ölçüler: 1080×1920, **30 fps**. `check` altyazı/logo konumunu
Meta reklam güvenli alanına (üst 269, alt 672→y 1248, yan 65 px) ve gevşek organik şablona (üst 220, alt 420→y 1500) göre denetler.
Telefon mockup'ı üst kenarı güvenli alanın altında (`#phone{top:285px}`, engine/engine.html). Kaynaklar resmî değil, üçüncü taraf; gerçek telefonda doğrulayın.

## Stil: `long-hold` (referans reels yapısı)
`script.txt` başlığına `# style: long-hold` yazın. Referans reelsin yapısını uygular: ilk ~3-4 sn **siyah zemin + sadece altyazı** (hook), sonra
beat ızgarasına oturan **uzun kareler** (varsayılan: tüm fotoğraflar sığacak şekilde 4,5–7,2 sn; `# hold_sec: 7` ile elle), kare başına tek fotoğraf (zoom yok),
altyazı küçük (44 px) ve kare yüksekliğinin %64'ünde, marka altında; **lirik an**: önceki fotoğraf üstünde iki siyah kutu, kırmızı kalın yazı
(üstte Türkçe, altta orijinal, tırnak içinde), konuşma susar, müzik tam seviye; **müzik baştan** duyulur, konuşma altında sidechain ile kısılır, sonda kabarır.
Elle: `auto_cues` (`start`, `hold_sec`, `skip`, `crops`), `mix.style: flat`, `lyric_style: bars`, `hero: {first:0,last:0}`.

## Marka logosu
`brand/<marka>.png` (şeffaf PNG, ör. `brand/cicero.png`) varsa altyazının altında yazı yerine logo çizilir (genişlik 170 px; `brand_logo_w`) ve bitiş kartında büyük görünür.
Proje başına `brand_logo: "assets/logo.png"` ile değiştirilir, `brand_logo: false` ile kapatılır. Siyah zeminli logoyu şeffafa çevirme: parlaklık → alfa, bbox'a kırp.

## Kural: overlay kelime varken alt yazı yok
Bir cue'da büyük `overlay` kelime (ör. `{"word":"izin.","size":430}`) ekrandayken küçük alt yazı otomatik gizlenir (aynı kelime iki kez görünmesin diye). Glitch penceresinde overlay çizilmediği için alt yazı geri gelir. Tüm projelerde geçerli.

## Bilinen sınırlar
- Şarkı sözü zamanı **yaklaşık** (başlangıç ~±1 sn): Demucs ağırlıkları indirilebilirse vokal ayrılarak daha iyi olur, yoksa ham miks kullanılır. Kesin zaman için `project.json`'da elle düzeltin.
- `check` sayısal; ses kulakla dinlenmeli. Kelime zamanları Whisper'dan, yaklaşık.
- Otomatik şablon bir **ilk taslaktır**: fotoğraf/kırpma seçimini `project.json`'da elle iyileştirin.
- Telif: şarkı ve görseller yayıncının sorumluluğundadır; ağırlık/şarkı/fotoğraf repoya dahil değildir.

Mimari: `engine/` (HTML canvas + Playwright → ffmpeg), `tools/` (python), `reel.py` (CLI).


## Kesintisiz geçiş

Fotoğraf sahneleri arasında varsayılan olarak 0.45 sn çapraz çözülme (cross-dissolve) uygulanır; beyaz flaş ve punch yoktur. `project.json` içinde `"transition_dur": 0.6` ile süre değiştirilir, `0` ise eski sert kesim + flaş.

## Hibrit imza efektleri (long-hold + bizim tarz)

`project.json`: `"beat_pulse": 0.03` (beat'e kilitli zoom nabzı), `"cut_glitch": true` (geçişte 0.24 sn şerit kayması + RGB ayrışma; çapraz çözülmenin üstüne biner). İkisi de varsayılan kapalı.

## Örnek projeler

`projects/daft-punk-instant-crush/` — kayıtlı en güncel kurgu: sert kesimler + glitch + telefon sahnesi, yeni altyazı sistemi, siyah açılış kancası, flat müzik girişi.
`projects/daft-punk-instant-crush-lh/` — long-hold hibrit sürüm (çapraz geçiş, `beat_pulse`, `cut_glitch`, siyah açılış).
Medya dosyaları (`assets/`, `work/`) repoda tutulmaz; yeniden üretmek için kendi şarkı/foto/ses dosyalarını `assets/` altına koy.

## iMessage sahnesi (CTA öncesi)

`project.json` içine `imsg` eklenirse bitiş kartından önce bir iMessage sohbeti oynar, ardından logo + CTA gelir; video süresi otomatik `dur + 3` sn uzar (`end_hold` verilmemişse).
```json
"imsg": {"art":"p01","contact":"Aklındaki kişi","initial":"A","time":"1:21","dur":8.0,"read_at":3.4,
  "messages":[{"from":"me","t":0.7,"link":{"title":"Instant Crush","sub":"Daft Punk"}},
              {"from":"me","t":1.7,"text":"Bunu duymadan geçme."},
              {"from":"them","t":4.5,"typing":1.3,"text":"…"}]}
```
`t` sahnenin başından saniye, `typing` yazıyor göstergesinin süresi, `from`: `me` (mavi) / `them` (gri).

## Seri desteği (ör. Dune)

`series/<ad>/series.json` seri ön ayarını tutar: tema (renk filtresi: `grad`, `wash`, `soft`, `lift`, `accent`), ortak CTA, hashtag'ler, etiket. Script başlığına `# series: dune` ve `# episode: 3` yazılırsa proje bu ön ayarı alır, köşede "DUNE · 03" etiketi çıkar. Bölüm metinleri `series/dune/ep01.txt` …; görsel prompt'ları `series/dune/gemini_prompts.md`.
Yeni bölüm: fotoğrafları `projects/dune-01/assets/photos/` altına koy, ardından `python3 reel.py new /home/user/projects/dune-01 series/dune/ep01.txt`.
