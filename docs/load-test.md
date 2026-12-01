# Yük Testi Sonuçları

## Kurulum
- 1 worker, task'ları tek tek işliyor
- Her task yaklaşık 2 saniye sürüyor
- Yük `scripts/load_test.py` ile gönderildi (aynı anda en fazla 20 istek)

## Sonuçlar
| Task sayısı | API süresi | API p50 / p95 | Worker throughput |
|---|---|---|---|
| 10  | 0,2 sn | 174 / 175 ms | - |
| 100 | 0,7 sn | 96 / 393 ms | 30 task/dakika |
| 1.000 | 4,3 sn | 84 / 112 ms | 30 task/dakika |
| Task sayısı | API süresi | API p50 / p95 | Worker throughput | Kuyruk boşalma süresi |
|---|---|---|---|---|
| 10    | 0,2 sn | 174 / 175 ms | - | - |
| 100   | 0,7 sn | 96 / 393 ms  | 30 task/dakika | ~3 dk |
| 1.000 | 4,3 sn | 84 / 112 ms  | 30 task/dakika | ~34 dk |
## Bulgu
API 100 task'ı 0,7 saniyede kabul ediyor, ama worker bunları ancak 3,3 dakikada bitiriyor. Sistemi yavaşlatan (darboğaz) worker, çünkü tek worker task'ları tek tek işliyor.

## Eşzamanlılık Testi

1.000 istek, aynı anda gönderilen istek sayısı değiştirilerek ölçüldü.

| Aynı anda | Toplam süre | İstek/sn | p50 | p95 |
|---|---|---|---|---|
| 20  | 4,3 sn  | 232 | 84 ms    | 112 ms   |
| 100 | 4,9 sn  | 205 | 421 ms   | 997 ms   |
| 300 | 12,7 sn | 79  | 3.995 ms | 5.184 ms |

### Bulgu
- Aynı anda gelen istek sayısı arttıkça gecikme çok arttı: p95, 112 ms'den 5 saniyeye çıktı.
- İşlenen istek sayısı artmadı, tersine düştü (232 → 79 istek/sn). Kapasite aşılınca ek yük sadece bekleme yaratıyor.
- Hiç hata çıkmadı, çünkü en uzun bekleme (~5,5 sn) veritabanı bağlantı zaman aşımının (30 sn) altında kaldı.
- Sonuç: Gelen isteklere sınır koymak (aynı anda en fazla 20 gibi) sistemi yavaşlatmaz, tersine hızlandırır.

### Bilinen sınırlar
- Yük scripti API ile aynı container'da çalıştı, ikisi aynı işlemciyi paylaştı. Gerçek bir testte yük ayrı bir makineden gönderilmeli.