# Original assets

The backend loads `random_forest_model.pkl.gz` and `cardekho_imputated.csv` from this directory. The gzip file decompresses byte-for-byte to the original trained forest. `SHA256SUMS` records the digest of the decompressed pickle and the exact CSV. The loader verifies both before serving valuations.

## Dataset attribution

`cardekho_imputated.csv` is a byte-for-byte copy of `cardekho_dataset.csv` from Manish Kumar’s CarDekho Used Car Dataset. The database is made available under the Open Database License 1.0 and its contents under the Database Contents License 1.0. [Original dataset](https://www.kaggle.com/datasets/manishkr1754/cardekho-used-car-data) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) · [DbCL 1.0](https://opendatacommons.org/licenses/dbcl/1-0/)
