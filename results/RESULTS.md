# Results: determinism and incremental checks (graphify v8 @ b2d70c5)

## Order-differential (`scripts/orderdiff.py`): sorted vs reversed vs shuffled file order

| Corpus | Lang | Nodes | Edges | Differs on v8? |
|---|---|---:|---:|---|
| graphify/ (itself) | Python | 5168 | 11801 | no |
| spf13/cobra | Go | 665 | 3020 | no |
| sindresorhus/ky | TS/JS | 618 | 1600 | no |
| vitejs/vite packages/vite/src | TS | 2950 | 9543 | no |
| BurntSushi/walkdir | Rust | 1195 | 2542 | no |
| rack/rack | Ruby | 1075 | 1715 | no |
| guzzle/guzzle | PHP | 4556 | 13267 | no |
| square/kotlinpoet | Kotlin | 2669 | 7696 | no |
| serilog/serilog | C# | 6976 | 22209 | no |
| Alamofire/Alamofire | Swift | 3531 | 9594 | no |
| tests/fixtures/* (all dirs) | mixed | — | — | no |
| **google/gson** | **Java** | 5181 | 20506 | **yes** |

### gson, wrong `implements`/`inherits`/`references` edges (all `EXTRACTED`)

| Order | v8 | with `java-scoped-type-fqn.patch` |
|---|---:|---:|
| sorted | 27 wrong | 0 |
| reversed | 98 wrong | 0 |
| identical across 3 orders | no | **yes** |

Examples on v8:
- reversed: `GsonBuilder`, `Gson`, `CollectionTypeAdapterFactory`, … `implements/references` → anonymous `new TypeAdapterFactory() {…}` in `GsonTest.testGetAdapter_Concurrency` (L189). The real `TypeAdapterFactory` interface has 0 implementors.
- sorted: `ReflectiveTypeAdapterFactory.RecordAdapter inherits CollectionTypeAdapterFactory.Adapter` (should be its own `ReflectiveTypeAdapterFactory.Adapter`).
- sorted: `JsonAdapterAnnotationOnClassesTest.B inherits CollectionTest.MyEnum.A` (an enum constant).

## Incremental-differential (`scripts/incremental_check.sh`): `graphify update` after editing one file vs a fresh build

| Corpus / edited file | v8 | with `java-incremental-context.patch` |
|---|---|---|
| 2-file Java (`import app.util.B`) / A.java | 1 edge missing | identical |
| gson / Gson.java | +12 phantom nodes, 13 edges differ | 0 phantom nodes, 1 edge differs (static-import residual) |
| cobra / command.go | file node id `command` vs `command_go_command`, 11 edges differ | not patched (finding 4; 2-file repro in README) |
| no-op `update` (all corpora) | identical | identical |

## Test suite
- `uv run pytest tests/ -n auto`: each patch branch has 11 failures, all in `tests/test_skillgen.py`. The same 11 fail on clean v8.
- New regression tests fail on v8 and pass with the patches: `test_java_scoped_type_fqn.py` (3/8 fail on v8), `test_java_incremental_context.py` (1/1), `test_prs_triage_model.py` (2/4).
