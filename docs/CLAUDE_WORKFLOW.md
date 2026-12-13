# Claude ile yeni reel (oturum başı kontrol listesi)
1. `./setup.sh` (yeni oturumda venv ve model yoksa).
2. Kullanıcıdan: şarkı (sanatçı–ad + ses dosyası), fotoğraflar, ton. Sanatçı/yıl gibi olguları doğrula; emin olmadığın bilgiyi metne yazma.
3. Retorik senaryo yaz: kanca (≤8 kelime) → merak → şarkı adı → sayı/gerçek → gelişme → lirik an → sonuç → CTA. Cümleler ≤55 karakter. Okuma notları ver; kayıt bölümlerini (vo_a/vo_b) belirt.
4. Kullanıcı kaydeder → `script.txt` → `reel.py new` → `reel.py <p> fast` → `sheet` ile kontrol → ince ayar (`project.json`) → `all`.
5. Teslim: -kucuk.mp4 + caption.txt + cover.jpg. Şarkı/ses dosyalarını repoya koyma.
6. Dürüst raporla: `check` uyarıları, dinlenmemiş ses, yaklaşık zamanlar.
