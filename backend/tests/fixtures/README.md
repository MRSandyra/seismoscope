# Synthetic fixtures

synthetic-earthquake.geojson is authored contract test data. Tests copy/mutate it to check null/negative/nonfinite fields, ordering, conflict, status, explicit deletion and rollback. It is never included in data/demo. Benchmarks generate separate datasets with synthetic-* IDs on the isolated test DB or browser route. Real deleted-source.geojson under evidence proves provider format only; it is not presented as an observed revision of this demo.
