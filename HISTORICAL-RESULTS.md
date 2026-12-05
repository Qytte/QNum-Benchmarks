# Historical QNum generated-workload results

Measured on the 100 generated sample files (10 per data type, 181.26 MB) from QNum-Benchmark-100-Files.zip; every file restored byte-for-byte. Samples imitate industry layouts and are not real company feeds.

| Type | v0 vs zstd-19 | **v1 vs zstd-19** | v1 at zstd-3 speed vs zstd-19 |
|---|---|---|---|
| Web access logs | 30.7% | **35.5%** | 20.0% |
| Ad auction bids | 23.2% | **31.2%** | 11.7% |
| Vehicle GPS | 49.2% | **57.3%** | 54.8% |
| IoT sensors | 41.2% | **43.7%** | 35.8% |
| Payment ledger | 39.6% | **50.0%** | 42.9% |
| OHLCV bars | 34.8% | **55.5%** | 53.4% |
| Prometheus metrics | 32.6% | **51.7%** | 49.4% |
| Market ticks | 25.5% | **43.0%** | 30.4% |
| Patient vitals | 50.4% | **59.7%** | 51.2% |
| Cloud flow logs | 32.9% | **37.1%** | 32.0% |
| **All 100 files** | 34.1% | **43.2%** | 33.9% |


Frozen historical stream totals, not complete SDK containers. No new timing claim is made from these figures. The old level-3 percentages compare with ordinary level 19, not level 3. See the current complete-container studies separately.
