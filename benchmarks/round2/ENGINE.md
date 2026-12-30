# Optimized module

Complete result retrieval in Node, milliseconds at median across 30 trials. Each trial checked all values against upstream SQLite. The fixed SQL corpus runs outside the user interface. No UI cache applies. See [environment and SQL](after/engine-env.json), [raw trials](after/wasm.json), [statistics](engine.csv) and [adapter methodology](../../COMPARISON.md).

WASM SHA-256 after unpacking and memory capping is `d6d4efbabddb99cb963194a52e495419937e4724b3fc10da825f37f686c4545a`.

| Query | bsqlite | Official SQLite | sql.js |
|---|---:|---:|---:|
| limit100 | 0.555 | 0.900 | 0.218 |
| limit1000 | 2.061 | 3.285 | 0.444 |
| limit10000 | 18.856 | 31.293 | 2.958 |
| primary | 0.044 | 0.056 | 0.073 |
| random_index | 0.042 | 0.052 | 0.075 |
| random_scan | 1.043 | 0.813 | 0.857 |
| exact | 1.451 | 1.772 | 0.350 |
| prefix | 1.203 | 1.163 | 1.119 |
| contains | 1.483 | 1.043 | 1.036 |
| nocase | 1.072 | 0.879 | 0.921 |
| and | 1.853 | 1.684 | 1.673 |
| or | 2.382 | 1.304 | 1.020 |
| date | 3.445 | 3.025 | 0.698 |
| range | 1.351 | 0.715 | 0.665 |
| null | 2.869 | 3.421 | 0.999 |
| in10 | 0.062 | 0.088 | 0.083 |
| in100 | 0.507 | 0.523 | 0.298 |
| in1000 | 11.765 | 2.561 | 1.451 |
| in10000 | 1174.062 | 27.912 | 10.660 |
| asc | 0.181 | 0.254 | 0.080 |
| desc | 0.181 | 0.259 | 0.083 |
| unindexed | 1.458 | 1.659 | 1.545 |
| multi | 1.316 | 1.925 | 1.989 |
| first | 0.147 | 0.176 | 0.072 |
| deep | 0.395 | 0.287 | 0.182 |
| random_page | 0.380 | 0.272 | 0.167 |
| keyset | 0.154 | 0.183 | 0.074 |
| count | 0.023 | 0.031 | 0.038 |
| sum | 0.319 | 0.605 | 0.730 |
| avg | 0.437 | 0.610 | 0.721 |
| minmax | 0.541 | 1.072 | 1.303 |
| many | 0.844 | 1.804 | 2.115 |
| group | 1.630 | 1.029 | 1.016 |
| having | 1.658 | 1.966 | 1.301 |
| distinct | 3.062 | 0.909 | 0.951 |
| join2 | 2.731 | 0.514 | 0.300 |
| join3 | 5.034 | 0.862 | 0.323 |
| join5 | 8.040 | 0.892 | 0.498 |
| left_join | 3.561 | 7.147 | 7.212 |
| subquery | 0.567 | 0.809 | 0.777 |
| correlated | 1.801 | 0.835 | 0.672 |
| cte | 1.848 | 2.334 | 2.821 |
| window | 9.182 | 8.925 | 9.236 |
| json | 0.247 | 0.405 | 0.165 |
