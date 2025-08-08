# İki Oyunculu Rekabetçi Oyun - Pekiştirmeli Öğrenme

Bu proje, iki oyuncunun birbirine karşı yarıştığı platform oyununun PPO (Proximal Policy Optimization) algoritması ile eğitilmesini sağlar.

## Kurulum

```bash
# Sanal ortam oluştur
python -m venv venv

# Aktif et (Windows)
venv\Scripts\activate

# Aktif et (Mac/Linux)
source venv/bin/activate

# Gereksinimleri yükle
pip install -r requirements.txt
```

## Kullanım

### Eğitim Başlatma

```bash
python train_ppo.py
```

- Her 100 episode'da model kaydedilir (`models/` klasörüne)
- Eğitim logları `logs/` klasörüne JSON formatında kaydedilir
- Eğitim 10,000 episode sürer (train_ppo.py içinde ayarlanabilir)

### Eğitilmiş Modeli İzleme

İki mod mevcuttur:

#### 1. AI vs AI İzleme
```bash
python play_game.py --mode ai --level 1
```

#### 2. Manuel Oynama (İnsan vs AI)
```bash
python play_game.py --mode manual --level 1
```

**Manuel Kontroller:**
- A/D: Sol/Sağ hareket
- W: Zıplama

**Ortak Kontroller:**
- ESC: Çıkış
- R: Seviyeyi yeniden başlat
- 1-6: Seviye değiştir
- SPACE: Duraklat (AI modunda)

### Level Editörü

Yeni seviyeler oluşturmak için:
```bash
python level_editor_game.py
```

## Dosya Yapısı

- `game_core.py`: Oyun mantığı (fizik, çarpışma)
- `game_env.py`: OpenAI Gym ortamı
- `train_ppo.py`: PPO eğitim scripti
- `play_game.py`: Eğitilmiş modeli test etme
- `level_editor_game.py`: Level editörü
- `levels/`: Level JSON dosyaları
- `models/`: Eğitilmiş modeller
- `logs/`: Eğitim logları

## Özellikler

- 6 farklı level
- İki oyunculu rekabetçi gameplay
- PPO ile self-play eğitimi
- Model kaydetme/yükleme
- Görselleştirme desteği
- Manuel vs AI modu