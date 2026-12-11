# Aphrodite

![Afrodit yürüyor, oturuyor, esniyor ve uyuyor](docs/afrodit.gif)

Masaüstünüzün alt kenarında kendi kendine yaşayan, küçük bir piksel sanat kedi.

*[English below](#english)*

## Afrodit

Afrodit, üniversite yıllarımda ev arkadaşım olan kedimdi. Onu daha iki yaşındayken kaybettim. Ondan sonra
başka bir kediyi sahiplenmeye cesaret edemedim.

Çok sakin bir kediydi. Belgesel izlemeyi ve benimle uyumayı çok severdi. Az oyuncağı vardı; genelde ipini
ben oynatırdım. Keyfine çok düşkündü. Ne zaman yatağa geçsem yanıma uzanır, benimle birlikte telefonda dizi
film izlerdi.

Bu proje, onu masaüstümde yeniden yaşatmak için yapıldı.

## Neler yapar?

- Ekranın alt kenarında dolaşır, oturur, yatar, uyur; gerinir, esner, patisini yalar.
- Çoğu zaman dinlenir (yaklaşık %70), dikkatinizi dağıtmaz. Ara sıra koşar, hayali bir fareyi kovalar.
- İmleciniz yakında durunca pusuya yatar ve üzerine atılabilir.
- Bazen dönüp size bakar, yavaşça göz kırpar, yoğurur.
- Mama ve su kapları ile kum kabı vardır: acıkır, susar, tuvalete gider. Durum panelinden ve sistem
  tepsisindeki menüden ihtiyaçlarını karşılarsınız.
- Siz bilgisayardan uzaklaşınca o da uyur.
- Tutup ensesinden sürükleyebilirsiniz; tıklamalar kedinin olmadığı yerlerden alttaki pencerelere geçer.

İnternete bağlanmaz, yapay zekâ kullanmaz. Boştayken işlemcinin yaklaşık %1,5'ini kullanır.

## Kurulum

Ubuntu 22.04 (GNOME) üzerinde geliştirildi ve denendi.

```bash
sudo apt install python3.10-venv libxcb-cursor0
```

```bash
git clone https://github.com/ghannalp/aphrodite.git && cd aphrodite
```

```bash
python3 -m venv .venv && .venv/bin/pip install -r app/requirements.txt
```

```bash
./run.sh
```

Sistem tepsisindeki simgeden menüyü açabilir, "Oturum açılınca başlat" ile her açılışta kendiliğinden
başlamasını sağlayabilirsiniz. Tepsi simgesi için GNOME'da AppIndicator eklentisi açık olmalıdır
(Ubuntu'da varsayılan olarak açıktır).

**Wayland notu:** Uygulama XWayland üzerinden çalışır. Wayland'de imlecin konumu yalnızca imleç bir XWayland
penceresinin üzerindeyken okunabildiği için imleçle oyunlar ve kenara gizlenen panel bazen geç tepki verebilir.

## Nasıl yapıldı?

- **Uygulama:** Python 3.10 + PySide6 (`app/`). Kedi, kendi boyunda şeffaf bir pencerede yaşar.
  Davranışı ihtiyaçlara (enerji, açlık, susuzluk…) dayanan küçük bir "beyin" seçer.
- **Çizim:** Tarayıcıda çalışan bir kukla stüdyosu (`studio/`). Kedi bezier eğrili parçalardan ve eklemlerden
  kurulur, her kare 1:1 piksele indirilir. Kareler Afrodit'in fotoğraflarından ölçülerek çizildi; gözleri buz mavisi.
- **Kare biçimi:** [`docs/sprite-format.md`](docs/sprite-format.md).
- **Testler:** `.venv/bin/pip install -r app/requirements-dev.txt` ardından `.venv/bin/python -m pytest`;
  stüdyo için `node --test studio/test`.
- Proje, Claude Code ile birlikte geliştirildi.

## Lisans

- Kod: [MIT](LICENSE)
- Çizimler (`app/assets/` ve `studio/js/cat/`): [CC BY 4.0](LICENSE-ART.md)

---

## English

A small pixel-art cat that lives on its own along the bottom edge of your desktop.

**Afrodit** was my roommate during my university years. I lost her when she was only two, and I haven't had the
heart to adopt another cat since. She was very calm. She loved watching documentaries and sleeping next to me.
She had few toys; usually I played with her using a string. She loved her comfort: whenever I got into bed, she
would lie down beside me and watch shows on my phone with me. This project brings her back to my desktop.

**What she does:** walks, sits, loafs, sleeps, stretches, yawns and grooms; mostly rests (~70% of the time) so
she isn't distracting; sometimes runs or chases an imaginary mouse; stalks and pounces at a resting cursor;
turns to watch you and slow-blinks; eats, drinks and uses her litter box (fill them from the status panel or the
tray menu); sleeps when you're away. You can drag her by the scruff; clicks pass through everywhere else.
No network, no AI. About 1.5% CPU while idle.

**Install** (developed on Ubuntu 22.04, GNOME): run the commands in [Kurulum](#kurulum) above. The app runs
through XWayland; on Wayland the cursor position is only visible over XWayland windows, so cursor games and the
edge-hidden panel may react late.

**License:** code [MIT](LICENSE), artwork [CC BY 4.0](LICENSE-ART.md).
