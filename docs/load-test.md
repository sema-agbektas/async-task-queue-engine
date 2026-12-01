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