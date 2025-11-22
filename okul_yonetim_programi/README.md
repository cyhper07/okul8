# Okul Yönetim Sistemi V2

Bu proje FastAPI kullanılarak geliştirilmiş bir okul yönetim sistemidir.

## Kurulum ve Çalıştırma

Projeyi çalıştırmak için aşağıdaki adımları takip edebilirsiniz.

### 1. Gereksinimler

- Python 3.8 veya üzeri

### 2. Sanal Ortam Oluşturma (Önerilen)

Komut satırını (CMD veya PowerShell) proje klasöründe açın ve aşağıdaki komutları sırasıyla uygulayın:

```powershell
# Sanal ortam oluştur
python -m venv venv

# Sanal ortamı aktif et (Windows)
.\venv\Scripts\activate
```

### 3. Kütüphanelerin Yüklenmesi

Gerekli kütüphaneleri yüklemek için:

```powershell
pip install -r requirements.txt
```

### 4. Uygulamayı Çalıştırma

Uygulamayı başlatmak için:

```powershell
uvicorn app.main:app --reload
```

Uygulama çalıştıktan sonra tarayıcınızda `http://127.0.0.1:8000` adresine giderek sisteme erişebilirsiniz.
