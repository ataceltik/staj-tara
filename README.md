# staj-tara

**Claude Code**, **Codex** ve **Antigravity** ile çalışan staj ilanı ve kariyer etkinliği tarama skill'i.

## Ne yapar?
- Youthall, anbean KAMPÜS, Coderspace ve Techcareer'ı yerel Python betiğiyle tarar.
- Toptalent ve LinkedIn staj sayfalarını ajanın tarayıcısıyla okur; Gmail bağlıysa LinkedIn iş uyarılarına da bakar.
- İlanları profiline göre eler, son başvuru tarihine göre sıralar.
- Seçtiklerini takvime ekler (takvim erişimi varsa). **Başvuru göndermez.**

## Kurulum

Gerekenler: Git ve Python 3.9+ (ek paket yok).

Windows (PowerShell):
```powershell
git clone https://github.com/ataceltik/staj-tara.git
cd staj-tara
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

macOS / Linux:
```bash
git clone https://github.com/ataceltik/staj-tara.git
cd staj-tara
bash install.sh
```

Tek araca kurmak için: `-Target claude|codex|antigravity` (PowerShell) ya da `bash install.sh codex`.

| Araç | Kurulduğu klasör |
|---|---|
| Claude Code | `~/.claude/skills/staj-tara` |
| Codex | `~/.agents/skills/staj-tara` |
| Antigravity | `~/.gemini/config/skills/staj-tara` |

## Kullanım
1. `staj kur` — soru-cevapla profilini ve ayarlarını oluşturur.
2. `staj tara` — açık ilan ve etkinlikleri listeler.
3. Listeden numara yazıp "takvime ekle" de.

## Özelleştirme
`staj ayarla` yazarak istediğin zaman değiştirebilirsin: kaynakları aç/kapat, etkinlikleri
dahil et ya da çıkar, grup boyutu, istemediğin şirketler.

Hazır kaynaklar mühendislik ve teknoloji ağırlıklı. Başka bir bölümdeysen kendi alanının
LinkedIn sayfalarını ve kariyer sitelerini ekle.

**İlk toplu tarama:** rutin tarama LinkedIn'de yalnız son birkaç gönderiyi görür. Bu yüzden
kurulumda, onay verirsen, oturumu açık tarayıcında sayfalar bir kez geriye doğru okunur.

Güncelleme: `git pull` ve kurulum komutunu tekrar çalıştır. Profilin silinmez.

## Gizlilik
Profilin ve görülen ilan geçmişin yalnız bilgisayarında, `~/.staj-tara/` altında tutulur; depoya girmez.
Ajanın okuduğu içerik, kullandığın yapay zeka hizmetine gider.

## Not
Siteler yapısını değiştirirse betik uyarı verir. Sitelerin kullanım şartlarına uy; skill kişisel, elle tetiklenen kullanım içindir.
